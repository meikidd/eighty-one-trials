#!/usr/bin/env python3
"""Contact sheets for picking between candidates.

    python3 tools/review.py art-src/concept       -> art-src/review/<sheet>.jpg and <sheet>_squint.jpg, per sheet

The _squint grid is the same candidates in grey and blurred: the "squint test" for how a picture reads at a glance.

Candidates are files named <sheet>_<letter>.<ext>; each grid shows them side by side, labelled with the letter.
"""
import glob
import os
import re
import sys
from collections import defaultdict

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "art-src", "review")
CELL_W = 1280


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "art-src/concept"
    groups = defaultdict(list)
    for p in sorted(glob.glob(os.path.join(ROOT, src, "*.*"))):
        m = re.match(r"(.+)_([a-z])\.(png|jpg|jpeg|webp|gif)$", os.path.basename(p))
        if m:
            groups[m.group(1)].append((m.group(2), p))
    os.makedirs(OUT, exist_ok=True)
    font = ImageFont.load_default(size=64)
    for sheet, items in groups.items():
        loaded = []
        for letter, p in items:
            im = Image.open(p).convert("RGB")
            loaded.append((letter, im.resize((CELL_W, round(im.height * CELL_W / im.width)), Image.LANCZOS)))
        _grid(sheet, loaded, font)
        # squint test: grey and blurred, as seen at a glance on a phone. Road, pads and characters should still separate.
        squint = []
        for letter, im in loaded:
            g = im.convert("L")
            small = g.resize((g.width // 8, g.height // 8), Image.BILINEAR)
            squint.append((letter, small.resize(g.size, Image.BILINEAR).convert("RGB")))
        _grid(sheet + "_squint", squint, font)


def _grid(sheet, thumbs, font):
    cols = 2 if len(thumbs) > 1 else 1
    rows = (len(thumbs) + cols - 1) // cols
    ch = max(t.height for _, t in thumbs)
    gap = 16
    grid = Image.new("RGB", (cols * CELL_W + (cols + 1) * gap, rows * ch + (rows + 1) * gap), (20, 20, 22))
    d = ImageDraw.Draw(grid)
    for i, (letter, t) in enumerate(thumbs):
        x = gap + (i % cols) * (CELL_W + gap)
        y = gap + (i // cols) * (ch + gap)
        grid.paste(t, (x, y))
        d.rectangle((x, y, x + 96, y + 96), fill=(184, 50, 42))
        d.text((x + 48, y + 48), letter.upper(), fill="white", font=font, anchor="mm")
    out = os.path.join(OUT, f"{sheet}.jpg")
    grid.save(out, quality=85)
    print(os.path.relpath(out, ROOT), f"({len(thumbs)} candidates)")


if __name__ == "__main__":
    main()
