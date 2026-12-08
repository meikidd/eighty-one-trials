#!/usr/bin/env python3
"""Frame strips for picking sprite candidates.

    python3 tools/review_sprites.py [art-src/sprites] [filter]   -> art-src/review/sprites-<filter or all>.jpg

One row per GIF: its frames left to right on a mid-grey ground (so both light and dark edges show), with a red line
at the lowest opaque pixel of frame 1, which makes feet that drift up or down between frames easy to spot.
"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageSequence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CELL = 220


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "art-src/sprites"
    flt = sys.argv[2] if len(sys.argv) > 2 else ""
    files = [p for p in sorted(glob.glob(os.path.join(ROOT, src, "*.gif")) + glob.glob(os.path.join(ROOT, src, "*.webp"))) if flt in os.path.basename(p)]
    if not files:
        raise SystemExit("no gifs")
    rows = []
    for p in files:
        frames = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(p))]
        rows.append((os.path.splitext(os.path.basename(p))[0], frames))
    ncol = max(len(f) for _, f in rows)
    label_w = 260
    sheet = Image.new("RGB", (label_w + ncol * CELL, len(rows) * CELL), (40, 42, 46))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=22)
    for r, (name, frames) in enumerate(rows):
        y0 = r * CELL
        d.text((10, y0 + CELL // 2), name, fill="white", font=font, anchor="lm")
        foot = frames[0].getchannel("A").getbbox()
        for c, f in enumerate(frames):
            x0 = label_w + c * CELL
            bg = Image.new("RGBA", f.size, (128, 128, 128, 255))
            bg.alpha_composite(f)
            sheet.paste(bg.convert("RGB").resize((CELL - 6, CELL - 6), Image.LANCZOS), (x0 + 3, y0 + 3))
            if foot:
                fy = y0 + 3 + foot[3] * (CELL - 6) / f.size[1]
                d.line((x0 + 3, fy, x0 + CELL - 3, fy), fill=(220, 40, 40), width=1)
    out = os.path.join(ROOT, "art-src", "review", f"sprites-{flt or 'all'}.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out, quality=88)
    print(os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
