"""Publish labelled batch previews and ZIPs to explicitly selected temporary hosts.
Used by colab_batch.py. Upload failures never trigger image regeneration.
"""
import hashlib
import json
import mimetypes
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageOps

MAX_UPLOAD = 95_000_000  # Stay below tmpfiles' documented 100 MB limit.


def save_json(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2))
    temp.replace(path)


def upload(path, service, bin_id, expire=21600):
    """Return a public VIEW page, not a guessed or short-lived direct download URL."""
    data = path.read_bytes()
    if len(data) > MAX_UPLOAD:
        raise ValueError('File exceeds the 95 MB sharing limit. Use the smaller chunk ZIPs.')
    if service == 'filebin':
        url = f'https://filebin.net/{bin_id}/{quote(path.name)}'
        req = Request(url, data=data, method='POST', headers={
            'Content-Type': 'application/octet-stream', 'Accept': 'application/json',
            'Content-SHA256': hashlib.sha256(data).hexdigest(), 'User-Agent': 'InfluencerStudio/1.0'})
        with urlopen(req, timeout=60) as response:
            record = json.load(response)
        if record.get('file', {}).get('filename') != path.name:
            raise ValueError('Filebin did not confirm the uploaded filename.')
        return {'url': url, 'folder': f'https://filebin.net/{bin_id}', 'expiry_note': 'Temporary; check the bin expiry.'}
    if service != 'tmpfiles':
        raise ValueError('Unknown sharing service.')
    boundary = uuid.uuid4().hex
    mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="expire"\r\n\r\n{expire}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            f'Content-Type: {mime}\r\n\r\n').encode() + data + f'\r\n--{boundary}--\r\n'.encode()
    req = Request('https://tmpfiles.org/api/v1/upload', data=body, method='POST', headers={
        'Content-Type': f'multipart/form-data; boundary={boundary}', 'User-Agent': 'InfluencerStudio/1.0'})
    with urlopen(req, timeout=60) as response:
        record = json.load(response)
    url = record.get('data', {}).get('url') or record.get('url', '')
    parsed = urlsplit(url)
    if parsed.hostname not in {'tmpfiles.org', 'www.tmpfiles.org'} or not parsed.path.strip('/'):
        raise ValueError('Tmpfiles did not return a valid view URL.')
    return {'url': urlunsplit(('https', parsed.netloc, parsed.path, parsed.query, '')),
            'expiry_note': f'Temporary; requested lifetime {expire // 3600} hours.'}


class Publisher:
    def __init__(self, out, service, fallback=None, expire=21600, republish=False):
        self.out, self.service, self.fallback = Path(out), service, fallback
        self.expire, self.republish = expire, republish
        self.folder = self.out / 'review'
        self.folder.mkdir(exist_ok=True)
        self.path = self.out / 'share-links.json'
        self.state = json.loads(self.path.read_text()) if self.path.exists() else {
            'filebin_id': uuid.uuid4().hex[:20], 'files': {}}
        self.errors = set()

    def share(self, path, label):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        key = f'{self.service}:{self.fallback}:{path.name}:{digest}'
        existing = self.state['files'].get(key)
        # Cache is deliberately shorter than the requested temporary lifetime.
        if existing and not self.republish and time.time() < existing.get('reuse_until', 0):
            self.errors.discard(path.name)
            print(f'SHARE {label}: {existing["url"]} (already uploaded)', flush=True)
            return
        if path.stat().st_size > MAX_UPLOAD:
            print(f'SHARE SKIPPED {label}: larger than 95 MB; use the chunk ZIPs. Local file: {path}', flush=True)
            return
        services = list(dict.fromkeys(s for s in [self.service, self.fallback] if s))
        for service in services:
            for attempt in range(2):
                try:
                    result = upload(path, service, self.state['filebin_id'], self.expire)
                    result.update(service=service, filename=path.name, sha256=digest,
                                  uploaded_at=datetime.now(timezone.utc).isoformat(),
                                  reuse_until=time.time() + min(self.expire, 3600) - 60)
                    self.errors.discard(path.name)
                    self.state['files'][key] = result
                    save_json(self.path, self.state)
                    print(f'SHARE {label}: {result["url"]} [{service}; {result["expiry_note"]}]', flush=True)
                    return
                except (HTTPError, URLError, OSError, ValueError, KeyError) as error:
                    # Log a bounded error without remote response bodies or credentials.
                    detail = f'HTTP {error.code}' if isinstance(error, HTTPError) else type(error).__name__
                    if isinstance(error, HTTPError):
                        error.close()
                    print(f'UPLOAD FAILED {label} on {service}: {detail}', flush=True)
                    retryable = not isinstance(error, HTTPError) or error.code >= 500 or error.code == 429
                    if attempt == 0 and retryable:
                        time.sleep(2)
                        continue
                    break
            if service != services[-1]:
                print(f'SHARE FALLBACK: trying the configured service {services[-1]}', flush=True)
        self.errors.add(path.name)
        print(f'SHARE PENDING {label}: saved at {path}; retry with --publish-only.', flush=True)

    def package(self, jobs, label):
        if not jobs:
            return
        # Hash the actual originals and settings so changed results never reuse old links.
        content = hashlib.sha256()
        for job in jobs:
            for suffix in ('.png', '.json'):
                content.update((self.out / f'{job["id"]}{suffix}').read_bytes())
        prefix = self.folder / f'{label}-{content.hexdigest()[:12]}'
        sheet, archive = prefix.with_suffix('.jpg'), prefix.with_suffix('.zip')
        if not sheet.exists():
            tile, cols = 240, min(5, len(jobs))
            rows = (len(jobs) + cols - 1) // cols
            canvas = Image.new('RGB', (tile * cols, (tile + 24) * rows), '#161b14')
            draw = ImageDraw.Draw(canvas)
            for index, job in enumerate(jobs):
                x, y = index % cols * tile, index // cols * (tile + 24)
                draw.text((x + 8, y + 6), job['id'], fill='white')
                with Image.open(self.out / f'{job["id"]}.png') as original:
                    thumb = ImageOps.contain(original.convert('RGB'), (tile, tile))
                    canvas.paste(thumb, (x + (tile - thumb.width) // 2, y + 24 + (tile - thumb.height) // 2))
            canvas.save(sheet, quality=85)
        if not archive.exists():
            with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as bundle:
                for job in jobs:
                    for suffix in ('.png', '.json'):
                        file = self.out / f'{job["id"]}{suffix}'
                        bundle.write(file, file.name)
                bundle.writestr('prompts.json', json.dumps(jobs, indent=2))
        self.share(sheet, f'{label} preview')
        self.share(archive, f'{label} pictures and settings')

    def publish(self, jobs, every=5, final=False):
        ready = [j for j in jobs if (self.out / f'{j["id"]}.png').exists()
                 and (self.out / f'{j["id"]}.json').exists()]
        for offset in range(0, len(jobs), every):
            group = jobs[offset:offset + every]
            completed = [j for j in group if j in ready]
            if len(completed) == len(group) or final:
                self.package(completed, f'images-{offset + 1:03d}-{offset + len(group):03d}')
        if final and len(ready) > every:
            self.package(ready, 'all-ready-images')
        return len(set(self.errors))
