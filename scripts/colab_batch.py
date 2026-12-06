"""Render resumable Z-Image Turbo batches and optionally share reviews every N jobs.
Run in WanGP's venv on Colab. Stop the Gradio Python app first to free GPU memory.
  colab_batch.py prompts.json --loras maya.safetensors style.safetensors --weights "1.0 0.3" \
      --out /content/batches/maya-01 --share tmpfiles --fallback filebin --share-every 5
Validate without GPU: --validate-only. Pilot: --limit 5. Retry uploads: --publish-only.
Uploads are off unless --share is explicitly selected. Keep originals and JSON locally.
"""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path

from PIL import Image


def save_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2))
    temporary.replace(path)


def normalized_jobs(raw, loras, weights):
    if not isinstance(raw, list) or not raw:
        raise ValueError('The jobs file must contain a non-empty JSON list.')
    seen, jobs = set(), []
    for row in raw:
        if not isinstance(row, dict):
            raise ValueError('Each job must be an object with an id and prompt.')
        job = dict(row)
        identity = job.get('id', '')
        if not isinstance(identity, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', identity):
            raise ValueError('Use simple job IDs such as p01; no paths or spaces.')
        if identity in seen:
            raise ValueError(f'Duplicate job ID: {identity}')
        seen.add(identity)
        if not isinstance(job.get('prompt'), str) or not job['prompt'].strip():
            raise ValueError(f'{identity}: write a non-empty prompt.')
        job['prompt'] = job['prompt'].strip()
        job['seed'] = job.get('seed', 42)
        if type(job['seed']) is not int or not 0 <= job['seed'] <= 2**31 - 1:
            raise ValueError(f'{identity}: seed must be an integer from 0 to 2147483647.')
        for dimension in ['w', 'h']:
            job[dimension] = job.get(dimension, 512)
            if type(job[dimension]) is not int or not 256 <= job[dimension] <= 2048 or job[dimension] % 16:
                raise ValueError(f'{identity}: image dimensions must be multiples of 16, from 256 to 2048.')
        job['loras'] = job.get('loras', loras)
        if not isinstance(job['loras'], list) or any(not isinstance(l, str) or Path(l).name != l
                                                    or not l.endswith('.safetensors') for l in job['loras']):
            raise ValueError(f'{identity}: LoRAs must be .safetensors basenames.')
        if len(set(job['loras'])) != len(job['loras']):
            raise ValueError(f'{identity}: do not use a LoRA twice.')
        values = str(job.get('lora_w', weights)).split()
        if len(values) != len(job['loras']):
            raise ValueError(f'{identity}: give exactly one strength for each LoRA.')
        values = [float(v) for v in values]
        if any(not 0 <= v <= 2 for v in values):
            raise ValueError(f'{identity}: LoRA strengths must be between 0 and 2.')
        job['lora_w'] = ' '.join(f'{v:g}' for v in values)
        jobs.append(job)
    return jobs


def fingerprint(job):
    # Rendering settings only. Notes or scene labels do not invalidate a result.
    settings = {key: job[key] for key in ['id', 'prompt', 'seed', 'w', 'h', 'loras', 'lora_w']}
    return hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jobs')
    parser.add_argument('--loras', nargs='*', default=[])
    parser.add_argument('--weights', default='')
    parser.add_argument('--root', default='/content/WanGP')
    parser.add_argument('--out', default='/content/out')
    parser.add_argument('--limit', type=int, help='Render only the first N approved jobs, e.g. a five-picture pilot.')
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--share', choices=['tmpfiles', 'filebin'])
    parser.add_argument('--fallback', choices=['tmpfiles', 'filebin'])
    parser.add_argument('--share-every', type=int, default=5)
    parser.add_argument('--expire', type=int, default=21600, help='Requested tmpfiles lifetime in seconds (default six hours).')
    parser.add_argument('--publish-only', action='store_true', help='Share saved results without loading a model.')
    parser.add_argument('--republish', action='store_true', help='Refresh temporary links even when locally cached.')
    args = parser.parse_args(argv)
    if args.share_every < 1 or args.limit is not None and args.limit < 1:
        parser.error('--share-every and --limit must be positive.')
    if not 60 <= args.expire <= 172800:
        parser.error('--expire must be from 60 to 172800 seconds.')
    if (args.publish_only or args.fallback or args.republish) and not args.share:
        parser.error('Select --share for publishing options.')
    try:
        jobs = normalized_jobs(json.loads(Path(args.jobs).read_text()), args.loras, args.weights)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    if args.validate_only:
        print(f'VALID: {len(jobs)} unique jobs. No GPU started and no files uploaded.')
        return 0
    jobs = jobs[:args.limit] if args.limit else jobs
    root, out = Path(args.root), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    completed = set()
    # Refuse ID collisions rather than silently skipping a changed prompt or overwriting it.
    for job in jobs:
        image, metadata = out / f'{job["id"]}.png', out / f'{job["id"]}.json'
        if metadata.exists():
            existing = json.loads(metadata.read_text())
            if existing.get('job_hash') != fingerprint(job):
                parser.error(f'{job["id"]}: settings changed. Use a new job ID or output directory; existing files were preserved.')
            if image.exists():
                with Image.open(image) as saved:
                    saved.verify()
                completed.add(job['id'])
        elif image.exists():
            parser.error(f'{job["id"]}: existing image has no matching settings; use a new output directory.')
    save_json(out / 'batch-jobs.json', jobs)
    publisher = None
    if args.share:
        from batch_review import Publisher
        publisher = Publisher(out, args.share, args.fallback, args.expire, args.republish)
    if args.publish_only:
        pending = publisher.publish(jobs, args.share_every, final=True)
        print(f'UPLOAD REVIEW: {len(completed)}/{len(jobs)} saved pictures; {pending} pending uploads. No model loaded.')
        return 1 if pending else 0
    missing = {l for job in jobs for l in job['loras'] if not (root / 'loras/z_image' / l).is_file()}
    if missing:
        parser.error(f'Missing in loras/z_image/: {sorted(missing)}')
    session = None
    if len(completed) < len(jobs):
        from shared.api import init
        session = init(root=root, config_path=root / 'wgp_config.json', output_dir=out / 'raw',
                       console_output=True, console_isatty=False,
                       cli_args=['--attention', 'sdpa', '--profile', '4'])
        session._ensure_runtime().module.compile = 'disabled'
    result_path = out / 'results.json'
    records = json.loads(result_path.read_text()) if result_path.exists() else []
    failed = []
    for index, job in enumerate(jobs, 1):
        if job['id'] in completed:
            print(f'SKIP {index}/{len(jobs)} {job["id"]}: saved with matching settings', flush=True)
        else:
            started = time.monotonic()
            try:
                settings = session.get_default_settings('z_image')
                settings.update(model_type='z_image', prompt=job['prompt'], seed=job['seed'],
                                resolution=f'{job["w"]}x{job["h"]}', batch_size=1, multi_prompts_gen_type='FG',
                                activated_loras=job['loras'], loras_multipliers=job['lora_w'])
                result = session.submit_task(settings).result()
                if not result.success or not result.generated_files:
                    raise RuntimeError(str(result.errors))
                target = out / f'{job["id"]}.png'
                temporary = target.with_suffix('.part')
                with Image.open(result.generated_files[0]) as original:
                    original.save(temporary, format='PNG')
                record = dict(job, job_hash=fingerprint(job), model='z_image',
                              sec=round(time.monotonic() - started, 1))
                save_json(target.with_suffix('.json'), record)
                temporary.replace(target)
                completed.add(job['id'])
                records.append(record)
                print(f'DONE {index}/{len(jobs)} {job["id"]} {record["sec"]}s', flush=True)
            except Exception as error:
                failed.append(job['id'])
                records.append({'id': job['id'], 'error': str(error)})
                print(f'FAILED {index}/{len(jobs)} {job["id"]}: {error}', flush=True)
            save_json(result_path, records)
        save_json(out / 'progress.json', {'total': len(jobs), 'completed': len(completed), 'failed': failed,
                                         'last_id': job['id']})
        if publisher and index % args.share_every == 0 and index != len(jobs):
            publisher.publish(jobs[:index], args.share_every)
    pending = publisher.publish(jobs, args.share_every, final=True) if publisher else 0
    print(f'BATCH FINISHED: {len(completed)}/{len(jobs)} saved; {len(failed)} failed; {pending} pending uploads.', flush=True)
    print(f'FILES: {out} (keep PNGs, JSON settings and share-links.json before stopping Colab)', flush=True)
    return 1 if failed or pending else 0


if __name__ == '__main__':
    raise SystemExit(main())
