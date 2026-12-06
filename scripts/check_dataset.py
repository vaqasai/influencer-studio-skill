"""Check a LoRA dataset folder before training. Runs on your own computer.
Usage: python check_dataset.py lora/dataset --trigger zz_alina
Needs: pip install pillow
"""
import argparse, collections, re, sys
from pathlib import Path
from PIL import Image

TRAITS = re.compile(r'\b(hair|haired|blonde|brunette|redhead|ginger|eyes?|eyed|freckles?|skin|face|lips|nose|'
                    r'curvy|slim|skinny|petite|tall|short|busty|athletic|body|tattoos?|beautiful|pretty|young|old)\b', re.I)
EXT = {'.png', '.jpg', '.jpeg', '.webp'}

def dhash(path, size=8):
    im = Image.open(path).convert('L').resize((size + 1, size))
    px = list(im.tobytes())
    return sum(1 << i for i in range(size * size) if px[(i // size) * (size + 1) + i % size] > px[(i // size) * (size + 1) + i % size + 1])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder'); ap.add_argument('--trigger', required=True)
    ap.add_argument('--min-side', type=int, default=1024)
    a = ap.parse_args()
    root = Path(a.folder)
    images = sorted(p for p in root.iterdir() if p.suffix.lower() in EXT)
    problems, warnings, outfits, places, hashes = [], [], collections.Counter(), collections.Counter(), {}
    for p in images:
        w, h = Image.open(p).size
        if min(w, h) < a.min_side:
            problems.append(f'{p.name}: small ({w}x{h}), short side under {a.min_side}')
        cap = p.with_suffix('.txt')
        if not cap.exists():
            problems.append(f'{p.name}: no caption file {cap.name}'); continue
        text = cap.read_text(encoding='utf-8').strip()
        if not text.startswith(a.trigger):
            problems.append(f'{cap.name}: does not start with the trigger word "{a.trigger}"')
        found = sorted({m.group(0).lower() for m in TRAITS.finditer(text)})
        if found:
            warnings.append(f'{cap.name}: mentions {found}. Remove it if it describes her look (an action like "pushing her hair back" is fine)')
        if len(text.split()) > 60:
            problems.append(f'{cap.name}: {len(text.split())} words, keep under 60')
        m = re.search(r'wearing ([^,]+)', text)
        if m: outfits[m.group(1).strip().lower()] += 1
        parts = [s.strip().lower() for s in text.split(',')]
        if len(parts) > 3: places[parts[-3]] += 1
        hashes[p.name] = dhash(p)
    orphans = [t.name for t in root.glob('*.txt') if not any(t.with_suffix(e).exists() for e in EXT)]
    problems += [f'{n}: caption without a picture' for n in orphans]
    names = list(hashes)
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            if bin(hashes[x] ^ hashes[y]).count('1') <= 5:
                warnings.append(f'{x} and {y}: look very similar, check by eye and keep one if they are near-duplicates')
    n = len(images)
    print(f'Pictures: {n} (aim for 20 to 50)')
    if not 20 <= n <= 50: problems.append(f'{n} pictures: aim for 20 to 50')
    for label, counter in (('outfit', outfits), ('place/setting', places)):
        for item, c in counter.most_common(3):
            flag = '  <-- in more than a quarter of the set, add variety' if n and c > n / 4 else ''
            print(f'Most common {label}: "{item}" x{c}{flag}')
            if flag: warnings.append(f'{label} "{item}" appears {c} times out of {n}')
    print('\nPROBLEMS (fix before training):' if problems else '\nNo blocking problems.')
    for x in problems: print(' -', x)
    if warnings: print('\nCHECK BY EYE:')
    for x in warnings: print(' -', x)
    sys.exit(1 if problems else 0)

if __name__ == '__main__':
    main()
