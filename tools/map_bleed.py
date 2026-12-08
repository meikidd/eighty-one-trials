#!/usr/bin/env python3
"""A border of plain scenery round each chosen map, so the map fills the window and the HUD floats over painting.

    python3 tools/map_bleed.py prep [level...]   -> art-src/maps/bleed/in-<level>.png, mask-<level>.png
    python3 tools/make_map_spec.py bleed && python3 tools/gen.py tools/specs/maps_bleed.json
    python3 tools/map_bleed.py join [level...]   -> art-src/maps/bleed/joined/<level>_<letter>.png, sheets/bleed-<level>.jpg

The window is rarely 2:1 and the HUD bars take some of its height, so round the field there is always some screen
left over. The model paints that border (the mask) round the finished map, which it keeps, and a band just inside the
map's edge (with the hazy strip tools/map_fit.py left along some tops, which is blanked first, or the model only
copies it). Its picture is lined up with the canvas, then the original map goes back in pixel for pixel inside a cut
that runs, on each side, where the two agree best (never as far in as the pads), blended across it by a Laplacian
pyramid so the detail switches at the cut and any difference in tone fades out over a wide band.

The border is BLEED image pixels on each side (left and right, top, bottom); in field metres that is BLEED_M. The
game lays the joined image over (-left, -top) to (36 + right, 24 + bottom) metres.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layouts import FIELD, ROOT  # noqa: E402

MAP = (3840, 1920)  # the painted map's size
PX, PY = MAP[0] / FIELD[0], MAP[1] / FIELD[1]  # image px per field metre, across and down
BLEED = {"side": 592, "top": 240, "bottom": 400}  # image px; the canvas is then 5024 x 2560
BLEED_M = {"side": BLEED["side"] / PX, "top": BLEED["top"] / PY, "bottom": BLEED["bottom"] / PY}
SIZE = (MAP[0] + 2 * BLEED["side"], MAP[1] + BLEED["top"] + BLEED["bottom"])
# how far inside the map's own edge the model may repaint, px (at the top, this far past the hazy strip)
INNER = {"side": 48, "top": 24, "bottom": 48}
DIR = os.path.join(ROOT, "art-src", "maps", "bleed")


def haze(im):
    """Rows of hazy strip along the top of a lined-up map (tools/map_fit.py fills what a shift down left empty with
    a blurred mirror): the first row whose detail is near the map's usual."""
    from scipy import ndimage

    lap = np.abs(ndimage.laplace(np.asarray(Image.fromarray(im).convert("L"), float)))
    rows = ndimage.uniform_filter1d(lap[:400].mean(1), 9)
    return int(np.argmax(rows > 0.8 * np.median(lap[400:800].mean(1))))


def prep(only=None):
    from maps import PICKS, source  # map_check (through maps) is slow to import; only needed here

    os.makedirs(DIR, exist_ok=True)
    s, t, b = BLEED["side"], BLEED["top"], BLEED["bottom"]
    for lid in PICKS:
        if only and lid not in only:
            continue
        src = source(lid)
        im = np.array(Image.open(src).convert("RGB"))
        h = haze(im)
        # the border starts as the map's edge colour, a little of the nearest edge mixed in, blurred and darkened
        # outwards: a hint of colour but no shapes (smeared edges make stripes the model then paints)
        ring = np.concatenate([im[:64].reshape(-1, 3), im[-64:].reshape(-1, 3), im[:, :64].reshape(-1, 3), im[:, -64:].reshape(-1, 3)])
        a = 0.3 * np.pad(im, ((t, b), (s, s), (0, 0)), mode="edge").astype(float) + 0.7 * ring.mean(0)
        a = np.array(Image.fromarray(a.astype(np.uint8)).resize((SIZE[0] // 16, SIZE[1] // 16), Image.BILINEAR)
                     .filter(ImageFilter.GaussianBlur(6)).resize(SIZE, Image.BICUBIC)).astype(float)
        yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]]
        out = np.maximum.reduce([np.clip((s - xx) / s, 0, 1), np.clip((xx - (SIZE[0] - s)) / s, 0, 1),
                                 np.clip((t - yy) / t, 0, 1), np.clip((yy - (SIZE[1] - b)) / b, 0, 1)])
        a *= (1 - 0.35 * out)[..., None]
        # the hazy strip is left as plain border too: given the haze, the model only copies it
        a[t + h:t + MAP[1], s:s + MAP[0]] = im[h:]
        Image.fromarray(a.astype(np.uint8)).save(os.path.join(DIR, f"in-{lid}.png"))
        mask = np.full((SIZE[1], SIZE[0]), 255, np.uint8)
        mask[t + h + INNER["top"]:t + MAP[1] - INNER["bottom"], s + INNER["side"]:s + MAP[0] - INNER["side"]] = 0
        Image.fromarray(mask).convert("RGB").save(os.path.join(DIR, f"mask-{lid}.png"))
        print(f"{lid}: {os.path.relpath(src, ROOT)} -> {SIZE[0]} x {SIZE[1]} canvas and mask (top {h} px hazy)")


BG = (14, 17, 22)  # the page behind the map (the renderer's clear colour)


def align(inp, out, keep):
    """Scale and offset (sx, sy, tx, ty, in canvas px) that lay the model's picture over the canvas it was given,
    found on the kept middle (the model sometimes draws the whole picture a little shifted or scaled)."""
    from scipy import ndimage, optimize

    def grey(a, d):
        g = np.array(Image.fromarray(a).convert("L").resize((SIZE[0] // d, SIZE[1] // d), Image.BILINEAR)).astype(float)
        return ndimage.gaussian_gradient_magnitude(g, 1.0)

    p = np.array([1.0, 1.0, 0.0, 0.0])
    for d in (8, 2):
        a, b = grey(inp, d), grey(out, d)
        k = np.array(Image.fromarray(keep).resize(a.shape[::-1], Image.NEAREST)) > 0
        a = (a - a[k].mean()) / a[k].std()

        def cost(q):
            e = ndimage.affine_transform(b, [q[1], q[0]], offset=[q[3] / d, q[2] / d], order=1, mode="nearest")
            e = e[k]
            return -float(((e - e.mean()) / (e.std() + 1e-9) * a[k]).mean())

        step = np.array([0.004, 0.004, 2.0 * d, 2.0 * d])
        res = optimize.minimize(cost, p, method="Nelder-Mead",
                                options={"initial_simplex": np.array([p] + [p + np.eye(4)[i] * step for i in range(4)]),
                                         "xatol": 0.05, "fatol": 1e-5, "maxiter": 400})
        p = res.x
    return p


# where, inside the map's edge, the cut from the model's picture to the original may run, px from that edge. With
# HOLD after it, the original is exact from 316 px in at the sides and 396 at the top, short of the pads (the safe area
# starts 320 and 400 px in); at the bottom, where the lowest pads come within 112 px, from 176 px in: the cut keeps
# to the outer 80 px, and between it and the pads only the tone may ease a little
SEAM = {"side": (8, 220), "top": (8, 300), "bottom": (8, 80)}


def seam(cost, lo, hi):
    """Cheapest path down the rows of cost (rows x cols), one column per row, moving at most one column a row,
    kept to columns lo..hi-1. Returns the column of each row."""
    c = cost[:, lo:hi].astype(float)
    n, m = c.shape
    acc = c.copy()
    back = np.zeros((n, m), np.int8)
    for i in range(1, n):
        prev = acc[i - 1]
        options = np.stack([np.r_[np.inf, prev[:-1]], prev, np.r_[prev[1:], np.inf]])
        k = options.argmin(0)
        acc[i] += options[k, np.arange(m)]
        back[i] = k - 1
    path = np.zeros(n, int)
    path[-1] = acc[-1].argmin()
    for i in range(n - 1, 0, -1):
        path[i - 1] = path[i] + back[i, path[i]]
    return path + lo


def cut(lined, orig, hazy=0):
    """Which canvas pixels keep the original: inside a ring of four cuts, one per side, each run where the model's
    picture and the original agree best (the original's own edge, or a band the model was asked to repaint, cost
    nothing to leave; a cut further in costs a little, so the original is kept wherever it joins well)."""
    from scipy import ndimage

    s, t = BLEED["side"], BLEED["top"]
    diff = np.abs(lined.astype(float) - orig).sum(2)
    gl = ndimage.gaussian_gradient_magnitude(lined.astype(float).mean(2), 2)
    go = ndimage.gaussian_gradient_magnitude(orig.mean(2), 2)
    cost = ndimage.gaussian_filter(diff + 2 * np.abs(gl - go), 3)[t:t + MAP[1], s:s + MAP[0]]
    h, w = cost.shape
    yy, xx = np.mgrid[0:h, 0:w]
    inside = np.ones((h, w), bool)

    def side(c, rng):  # c: rows along the edge, columns going inwards from it
        lo, hi = rng
        return seam(c + 0.4 * np.arange(c.shape[1])[None, :], lo, hi)

    left = side(cost, SEAM["side"])
    right = side(cost[:, ::-1], SEAM["side"])
    top = side(cost.T, (max(SEAM["top"][0], hazy + 8), SEAM["top"][1]))
    bottom = side(cost.T[:, ::-1], SEAM["bottom"])
    inside &= xx >= left[:, None]
    inside &= xx <= w - 1 - right[:, None]
    inside &= yy >= top[None, :]
    inside &= yy <= h - 1 - bottom[None, :]
    full = np.zeros(lined.shape[:2], bool)
    full[t:t + h, s:s + w] = inside
    return full


def blend(a, b, m, levels=6):
    """Laplacian-pyramid blend of b over a where m is 1: the fine detail switches at the cut, the colour and
    light over a wide band, so a slightly different tone either side never shows as a line."""
    from scipy import ndimage

    def down(x):
        return ndimage.gaussian_filter(x, (1, 1, 0) if x.ndim == 3 else 1)[::2, ::2]

    def up(x, shape):
        z = ndimage.zoom(x, (shape[0] / x.shape[0], shape[1] / x.shape[1]) + ((1,) if x.ndim == 3 else ()), order=1)
        return z[:shape[0], :shape[1]]

    ga, gb, gm = [a.astype(np.float32)], [b.astype(np.float32)], [m.astype(np.float32)]
    for _ in range(levels):
        ga.append(down(ga[-1]))
        gb.append(down(gb[-1]))
        gm.append(down(gm[-1]))
    out = ga[-1] * (1 - gm[-1][..., None]) + gb[-1] * gm[-1][..., None]
    for i in range(levels - 1, -1, -1):
        la = ga[i] - up(ga[i + 1], ga[i].shape)
        lb = gb[i] - up(gb[i + 1], gb[i].shape)
        mi = gm[i][..., None]
        out = up(out, ga[i].shape) + la * (1 - mi) + lb * mi
    return out


def shift(a, sx, sy, tx, ty):
    """Resample a so that canvas pixel (x, y) takes a's (sx x + tx, sy y + ty); past a's edges, its edge pixels."""
    from scipy import ndimage

    return np.stack([ndimage.affine_transform(a[..., c].astype(np.float32), [sy, sx], offset=[ty, tx], order=3, mode="nearest")
                     for c in range(3)], -1).clip(0, 255)


HOLD = 96  # px inside the cut from which the map is the original pixel for pixel


def join(only=None):
    from scipy import ndimage

    from maps import PICKS, source

    s, t = BLEED["side"], BLEED["top"]
    os.makedirs(os.path.join(DIR, "joined"), exist_ok=True)
    for lid in PICKS:
        if only and lid not in only:
            continue
        inp = np.array(Image.open(os.path.join(DIR, f"in-{lid}.png")).convert("RGB"))
        keep = 255 - np.array(Image.open(os.path.join(DIR, f"mask-{lid}.png")).convert("L"))
        orig = np.zeros_like(inp, dtype=float)
        orig[t:t + MAP[1], s:s + MAP[0]] = np.array(Image.open(source(lid)).convert("RGB"))
        hazy = haze(orig[t:t + MAP[1], s:s + MAP[0]].astype(np.uint8))
        for f in sorted(os.listdir(DIR)):
            if not (f.startswith(lid + "_") and f.endswith(".png")):
                continue
            im = Image.open(os.path.join(DIR, f))
            if im.mode == "RGBA":  # some come back with a vignette in the alpha: lay it over the page colour
                im = Image.alpha_composite(Image.new("RGBA", im.size, BG + (255,)), im)
            out = np.array(im.convert("RGB").resize(SIZE, Image.LANCZOS))
            sx, sy, tx, ty = align(inp, out, keep)
            lined = shift(out, sx, sy, tx, ty)
            m = cut(lined, orig, hazy)
            # outside the map the original has nothing: give the pyramid the model's picture there
            o = np.where(m[..., None], orig, lined)
            final = blend(lined, o, m)
            # the pyramid's widest band reaches a little way inside the cut; past HOLD px in, the original exactly
            # (easing from the blend to it over the last half of that, so there is no step)
            d = ndimage.distance_transform_edt(m)
            u = np.clip((d - HOLD / 2) / (HOLD / 2), 0, 1)[..., None]
            final = final * (1 - u) + orig * u
            Image.fromarray(np.clip(final, 0, 255).round().astype(np.uint8)).save(os.path.join(DIR, "joined", f))
            Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(DIR, "joined", f"cut-{f}"))
            print(f"{f[:-4]}: scale {sx:.4f} x {sy:.4f}, offset {tx:+.1f}, {ty:+.1f} px")
    sheets()


def sheets():
    from PIL import ImageDraw, ImageFont

    from maps import PICKS

    font = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 30)
    s, t = BLEED["side"], BLEED["top"]
    for lid in PICKS:
        files = sorted(f for f in os.listdir(os.path.join(DIR, "joined")) if f.startswith(lid + "_") and f.endswith(".png"))
        if not files:
            continue
        width = 1800
        k = width / SIZE[0]
        h = round(SIZE[1] * k)
        sheet = Image.new("RGB", (width, len(files) * (h + 56)), (30, 28, 26))
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(files):
            im = Image.open(os.path.join(DIR, "joined", f)).resize((width, h), Image.LANCZOS)
            y = i * (h + 56)
            d.text((12, y + 10), f[:-4].split("_")[1].upper(), fill=(240, 230, 200), font=font)
            sheet.paste(im, (0, y + 56))
            x0, y0, x1, y1 = s * k, y + 56 + t * k, (s + MAP[0]) * k, y + 56 + (t + MAP[1]) * k
            for x in range(int(x0), int(x1), 24):  # the original map's edge, dashed
                d.line([(x, y0), (x + 12, y0)], fill=(255, 220, 80), width=2)
                d.line([(x, y1), (x + 12, y1)], fill=(255, 220, 80), width=2)
            for yv in range(int(y0), int(y1), 24):
                d.line([(x0, yv), (x0, yv + 12)], fill=(255, 220, 80), width=2)
                d.line([(x1, yv), (x1, yv + 12)], fill=(255, 220, 80), width=2)
        sheet.save(os.path.join(ROOT, "art-src", "maps", "sheets", f"bleed-{lid}.jpg"), quality=86)


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    if which == "prep":
        prep(sys.argv[2:])
    elif which == "join":
        join(sys.argv[2:])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
