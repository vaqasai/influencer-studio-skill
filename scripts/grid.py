"""Make one labelled contact sheet from a folder of pictures (any machine with Pillow).
Usage: python grid.py out/ --cols 5 --out grid.jpg [--match "p01_"]
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder'); ap.add_argument('--out', default='grid.jpg')
    ap.add_argument('--cols', type=int, default=5); ap.add_argument('--tile', type=int, default=320)
    ap.add_argument('--match', default='')
    a = ap.parse_args()
    files = sorted(p for p in Path(a.folder).iterdir() if p.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp'}
                   and a.match in p.name and p.name != Path(a.out).name)
    if not files: raise SystemExit('No pictures found')
    T, rows = a.tile, (len(files) + a.cols - 1) // a.cols
    sheet = Image.new('RGB', (T * a.cols, (T + 22) * rows), 'black'); draw = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(f).convert('RGB'); im.thumbnail((T, T))
        x, y = (i % a.cols) * T, (i // a.cols) * (T + 22)
        sheet.paste(im, (x + (T - im.width) // 2, y + 22)); draw.text((x + 4, y + 4), f.stem, fill='yellow')
    sheet.save(a.out, quality=88); print('Wrote', a.out, len(files), 'pictures')

if __name__ == '__main__':
    main()
