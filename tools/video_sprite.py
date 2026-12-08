#!/usr/bin/env python3
"""Cut sprite animations out of generated videos.

Image models draw each frame of a GIF on its own, so fast motion (a staff swing) comes out as poses that do not
follow from each other. A video model animates continuous motion; we generate the move as a short video on a flat
green screen, key the green out, and pick the frames we want.

    python3 tools/video_sprite.py prep <sprite.gif> <frame> <out.png> [--x 0.5] [--y 0.62] [--size 0.5]
        The sprite frame (the ready pose) on a green-screen square, for the video's first and last frame: centred at
        (x, y) and size tall, as fractions of the square (leave room on the side the weapon swings to).
    python3 tools/video_sprite.py extract <video.mp4> <dir>
        Every frame keyed to RGBA PNG in <dir>, plus <dir>/sheet.jpg: numbered thumbnails with a motion graph.
    python3 tools/video_sprite.py build <dir> <frames> <out.webp> [--fps 14]
        The listed frames (e.g. "3,8,12-15,20") as an animated lossless WebP with alpha, cropped to their union box.

Keying: distance from the screen colour (sampled from the first frame's border) sets alpha with a soft ramp, capped
by how much greener than red and blue a pixel is (motion-blurred smears are part screen); the screen's share is then
taken back out of semi-transparent pixels and any green spill left is clamped.
"""
import glob
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageSequence

SCREEN = (0, 177, 64)  # chroma green
CANVAS = 1280
KEY_LO, KEY_HI = 60.0, 120.0  # RGB distance from the screen colour: fully transparent below LO, opaque above HI


def prep(gif, index, out, x=0.5, y=0.62, size=0.5):
    frames = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(gif))]
    f = frames[int(index)]
    box = f.getbbox()
    f = f.crop(box)
    # the character takes `size` of the height, centred at (x, y), leaving room for the weapon to swing out
    s = CANVAS * size / f.height
    f = f.resize((round(f.width * s), round(f.height * s)), Image.LANCZOS)
    bg = Image.new("RGBA", (CANVAS, CANVAS), SCREEN + (255,))
    bg.alpha_composite(f, (int(CANVAS * x) - f.width // 2, int(CANVAS * y) - f.height // 2))
    bg.convert("RGB").save(out)
    print(out, bg.size)


def key(rgb, screen):
    c = rgb.astype(np.float32)
    S = np.array(screen, np.float32)
    d = np.sqrt(((c - S) ** 2).sum(axis=2))
    a = np.clip((d - KEY_LO) / (KEY_HI - KEY_LO), 0, 1)
    # motion blur mixes the screen into the colour: green beyond the larger of red and blue measures how much
    excess = c[..., 1] - np.maximum(c[..., 0], c[..., 2])
    full = max(1.0, S[1] - max(S[0], S[2]))
    a = np.minimum(a, np.clip(1 - excess / full, 0, 1))
    # unmix: take the screen's share back out of semi-transparent pixels
    k = np.maximum(a, 0.05)[..., None]
    fg = (c - (1 - k) * S) / k
    fg = np.where(a[..., None] >= 0.999, c, fg).clip(0, 255)
    r, g, b = fg[..., 0], fg[..., 1], fg[..., 2]
    g = np.minimum(g, np.maximum(r, b))  # despill what is left
    return np.dstack([r, g, b, a * 255]).clip(0, 255).astype(np.uint8)


def extract(video, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_dir, "f*.png")):
        os.remove(old)
    raw = os.path.join(out_dir, "raw")
    os.makedirs(raw, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video, os.path.join(raw, "%04d.png")], check=True)
    files = sorted(glob.glob(os.path.join(raw, "*.png")))
    first = np.array(Image.open(files[0]).convert("RGB"))
    border = np.concatenate([first[:8].reshape(-1, 3), first[-8:].reshape(-1, 3), first[:, :8].reshape(-1, 3), first[:, -8:].reshape(-1, 3)])
    screen = tuple(int(v) for v in np.median(border, axis=0))
    keyed = []
    for i, p in enumerate(files):
        k = key(np.array(Image.open(p).convert("RGB")), screen)
        Image.fromarray(k).save(os.path.join(out_dir, f"f{i:03d}.png"))
        keyed.append(k)
    # contact sheet: thumbnails on grey with their numbers, and how much each frame moved from the previous one
    n = len(keyed)
    tw = 160
    th = round(tw * keyed[0].shape[0] / keyed[0].shape[1])
    cols = 12
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 16) + 80), (40, 42, 48))
    dr = ImageDraw.Draw(sheet)
    motion = [0.0]
    for i in range(1, n):
        motion.append(float(np.abs(keyed[i][..., 3].astype(np.int16) - keyed[i - 1][..., 3]).mean()))
    for i, k in enumerate(keyed):
        im = Image.fromarray(k).resize((tw, th), Image.LANCZOS)
        cell = Image.new("RGBA", (tw, th), (120, 120, 120, 255))
        cell.alpha_composite(im)
        x, y = (i % cols) * tw, (i // cols) * (th + 16)
        sheet.paste(cell.convert("RGB"), (x, y))
        dr.text((x + 4, y + th + 2), str(i), fill=(230, 230, 230))
    top = rows * (th + 16) + 70
    mx = max(motion) or 1
    for i, m in enumerate(motion):
        x = int(i / max(1, n - 1) * (cols * tw - 1))
        dr.line([(x, top), (x, top - int(m / mx * 60))], fill=(255, 200, 80), width=2)
    sheet.save(os.path.join(out_dir, "sheet.jpg"), quality=85)
    print(f"{n} frames keyed (screen {screen}) -> {out_dir}/f###.png, sheet.jpg")


def parse_list(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def build(src_dir, spec, out, fps=14):
    frames = [Image.open(os.path.join(src_dir, f"f{i:03d}.png")).convert("RGBA") for i in parse_list(spec)]
    box = None
    for f in frames:
        a = np.array(f)[..., 3]
        ys, xs = np.nonzero(a >= 24)
        if len(xs):
            b = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    pad = 8
    box = (max(0, box[0] - pad), max(0, box[1] - pad), box[2] + pad, box[3] + pad)
    frames = [f.crop(box) for f in frames]
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=round(1000 / fps), loop=0, lossless=True)
    print(f"{len(frames)} frames {frames[0].size} -> {out}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    def opt(name, default):
        return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

    if cmd == "prep":
        prep(sys.argv[2], sys.argv[3], sys.argv[4], opt("--x", 0.5), opt("--y", 0.62), opt("--size", 0.5))
    elif cmd == "extract":
        extract(sys.argv[2], sys.argv[3])
    elif cmd == "build":
        build(sys.argv[2], sys.argv[3], sys.argv[4], int(opt("--fps", 14)))
    else:
        raise SystemExit(__doc__)
