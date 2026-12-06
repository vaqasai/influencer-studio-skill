"""Render a batch of Z-Image Turbo pictures with your LoRA(s) through WanGP's Python API. Free Colab T4, no web UI.
Run in a Colab cell (foreground):
  !cd /content/WanGP && PYTHONPATH=/content/WanGP .venv/bin/python /content/colab_batch.py /content/prompts.json \
      --loras alina_zimage_v1.safetensors --weights 1.0
Stacking: --loras alina_zimage_v1.safetensors snapshot.safetensors --weights "1.0 0.4"
A job in the JSON may set its own "loras" (list) and "lora_w" (string), e.g. from make_strength_jobs.py.
LoRA files must be in /content/WanGP/loras/z_image/. Finished pictures are skipped, so you can re-run after a crash.
Tested pattern (Dec 2026, T4): first picture ~8 min (model download), then ~40-60 s each.
"""
import argparse, json, shutil, time
from pathlib import Path
from shared.api import init

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('jobs'); ap.add_argument('--loras', nargs='*', default=[]); ap.add_argument('--weights', default='')
    ap.add_argument('--root', default='/content/WanGP'); ap.add_argument('--out', default='/content/out')
    a = ap.parse_args()
    root, out = Path(a.root), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    jobs = json.loads(Path(a.jobs).read_text())
    missing = {l for j in jobs for l in j.get('loras', a.loras) if not (root / 'loras/z_image' / l).exists()}
    if missing: raise SystemExit(f'Missing in loras/z_image/: {sorted(missing)}')
    results = out / 'results.json'
    rec = json.loads(results.read_text()) if results.exists() else []
    session = init(root=root, config_path=root / 'wgp_config.json', output_dir=out / 'raw', console_output=True,
                   console_isatty=False, cli_args=['--attention', 'sdpa', '--profile', '4'])
    session._ensure_runtime().module.compile = 'disabled'
    for n, j in enumerate(jobs, 1):
        dst = out / f"{j['id']}.png"
        if dst.exists(): continue
        s = session.get_default_settings('z_image')
        s.update(model_type='z_image', prompt=j['prompt'], seed=j.get('seed', 42),
                 resolution=f"{j.get('w', 1024)}x{j.get('h', 1024)}", batch_size=1, multi_prompts_gen_type='FG')
        s['activated_loras'] = j.get('loras', a.loras)
        s['loras_multipliers'] = j.get('lora_w', a.weights)
        t = time.monotonic()
        x = session.submit_task(s).result()
        if not x.success or not x.generated_files:
            rec.append({'id': j['id'], 'error': str(x.errors)}); print('FAILED', j['id'], x.errors, flush=True)
        else:
            shutil.copy(x.generated_files[0], dst)
            rec.append({'id': j['id'], 'seed': s['seed'], 'loras': s['activated_loras'],
                        'lora_w': s['loras_multipliers'], 'sec': round(time.monotonic() - t, 1)})
            print(f'DONE {n}/{len(jobs)} {j["id"]} {rec[-1]["sec"]}s', flush=True)
        results.write_text(json.dumps(rec, indent=1))
    print('BATCH COMPLETE', flush=True)

if __name__ == '__main__':
    main()
