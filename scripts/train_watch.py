"""Run ai-toolkit training INSIDE a molab notebook cell (foreground, no detached jobs) and back up every
saved copy to a PRIVATE Hugging Face repo as it appears, so a dead session loses nothing.
Usage (in a molab cell):
  subprocess.run([sys.executable, "/root/lora/train_watch.py", "--config", "/root/lora/train.yaml",
                  "--name", "alina_zimage_v1", "--hf-repo", "YOURNAME/alina-lora-private"])
HF_TOKEN comes from molab's Secrets panel (environment or a .env file). Never type it into a cell.
"""
import argparse, os, subprocess, sys, threading, time
from pathlib import Path

def token():
    if os.getenv('HF_TOKEN'):
        return os.environ['HF_TOKEN']
    for env in (Path.cwd() / '.env', Path.home() / '.env', Path('/root/.env')):
        if env.exists():
            for line in env.read_text().splitlines():
                if line.strip().startswith('HF_TOKEN='):
                    return line.split('=', 1)[1].strip().strip('"\'')
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', required=True); ap.add_argument('--name', required=True)
    ap.add_argument('--toolkit', default='/root/lora/ai-toolkit'); ap.add_argument('--output', default='/root/lora/output')
    ap.add_argument('--hf-repo', help='private model repo for backups, e.g. yourname/alina-lora-private')
    ap.add_argument('--every', type=int, default=60)
    a = ap.parse_args()
    run_dir = Path(a.output) / a.name
    api = None
    if a.hf_repo:
        from huggingface_hub import HfApi
        t = token()
        if not t: sys.exit('HF_TOKEN not found. Add it in molab Secrets, or run without --hf-repo and download by hand.')
        api = HfApi(token=t); api.create_repo(a.hf_repo, private=True, exist_ok=True)
        print('Backing up to private repo', a.hf_repo, flush=True)
    done_file = run_dir.parent / f'{a.name}.uploaded.txt'
    done = set(done_file.read_text().split()) if done_file.exists() else set()
    log = open(Path(a.output).parent / f'{a.name}.log', 'a')

    def backup():
        if not api or not run_dir.exists(): return
        files = sorted(run_dir.glob('*.safetensors')) + sorted((run_dir / 'samples').glob('*.jpg'))
        for f in files:
            key = str(f.relative_to(run_dir))
            if key in done or time.time() - f.stat().st_mtime < 20: continue
            try:
                api.upload_file(path_or_fileobj=str(f), path_in_repo=key, repo_id=a.hf_repo)
                done.add(key); done_file.write_text('\n'.join(sorted(done)))
                if f.suffix == '.safetensors': print('BACKED UP', key, flush=True)
            except Exception as e:
                print('backup failed, will retry:', e, flush=True)
        opt = run_dir / 'optimizer.pt'
        ckpts = sorted(run_dir.glob(f'{a.name}_*.safetensors'))
        if opt.exists() and ckpts and time.time() - opt.stat().st_mtime > 20:
            key = f'optimizer_{ckpts[-1].stem.split("_")[-1]}.pt'
            if key not in done:
                try:
                    api.upload_file(path_or_fileobj=str(opt), path_in_repo=key, repo_id=a.hf_repo)
                    done.add(key); done_file.write_text('\n'.join(sorted(done)))
                except Exception as e:
                    print('optimizer backup failed, will retry:', e, flush=True)

    proc = subprocess.Popen([str(Path(a.toolkit) / '.venv/bin/python'), 'run.py', a.config], cwd=a.toolkit,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    oom = []
    def pump():
        last = 0.0
        for line in proc.stdout:
            log.write(line); log.flush()
            if 'out of memory' in line.lower(): oom.append(line)
            # progress bars print very often: show at most one line every 20 s
            if '\r' in line or 'it/s' in line or 's/it' in line:
                if time.time() - last < 20: continue
                last = time.time()
            print(line.rstrip()[-300:], flush=True)
    th = threading.Thread(target=pump, daemon=True); th.start()
    while proc.poll() is None:
        time.sleep(a.every); backup()
    th.join(timeout=10); backup()
    print('EXIT', proc.returncode, flush=True)
    if oom:
        print('OUT OF MEMORY. Make train.yaml again with --gradient-checkpointing (or --batch 1) and run this cell again.'
              ' Training continues from the last saved copy.', flush=True)
    sys.exit(proc.returncode)

if __name__ == '__main__':
    main()
