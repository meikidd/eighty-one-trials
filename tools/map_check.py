#!/usr/bin/env python3
"""How well a painted map follows its layout.

    python3 tools/map_check.py [level ...]           -> scores printed, art-src/maps/sheets/<level>.jpg
    python3 tools/map_check.py --top 3 [level ...]   -> only the best three on the sheet, <level>-top.jpg

For every art-src/maps/<level>_<letter>.png: finds the painted road (pixels nearer the road's own colours than the
ground's, both learnt from the layout: inside the road's core, and well away from it), then compares it with the road
of layout-<level>.png:
  - iou: overlap of painted and layout road;
  - edge: mean distance between the two road edges, in metres (the game's walking line is the layout's centre line);
  - extra: painted road-like patches away from the layout road and the clearings (stubs, side paths), in square metres;
If tools/map_fit.py has made a lined-up copy (art-src/maps/fit/) that scores better, that copy is the candidate.
The sheet shows each candidate plain and with the layout's outlines on top, best first.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layouts import FIELD, GREYS, K, LAYOUTS, SKETCH, ROOT  # noqa: E402

S = 4  # work at a quarter of the sketch's size
M = SKETCH / S  # px per metre across at that size
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"


def lab(rgb):
    """sRGB 0-255 -> CIE Lab (enough for colour distances)."""
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def masks(lid):
    lay = np.array(Image.open(os.path.join(ROOT, "art-src", "maps", f"layout-{lid}.png")).convert("RGB"))
    out = {}
    for name in ("road", "clearing", "terrace"):
        m = np.abs(lay.astype(int) - np.array(GREYS[name])).max(axis=2) <= 6
        out[name] = np.array(Image.fromarray(m).resize((lay.shape[1] // S, lay.shape[0] // S)))
    return out


def painted_road(img, m):
    """Pixels whose colour is closer to the road's than to the ground's (each a few colour clusters)."""
    L = lab(img.astype(float))
    core = ndimage.binary_erosion(m["road"], iterations=round(0.3 * M))
    far = ~ndimage.binary_dilation(m["road"] | m["terrace"] | m["clearing"], iterations=round(1.5 * M))

    def centres(px, k=4):
        rng = np.random.default_rng(0)
        c = px[rng.choice(len(px), k, replace=False)]
        for _ in range(12):
            lbl = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1)
            c = np.array([px[lbl == i].mean(0) if (lbl == i).any() else c[i] for i in range(k)])
        return c

    road_c, ground_c = centres(L[core]), centres(L[far], 8)
    d_road = np.sqrt(((L[..., None, :] - road_c) ** 2).sum(-1)).min(-1)
    d_ground = np.sqrt(((L[..., None, :] - ground_c) ** 2).sum(-1)).min(-1)
    est = d_road < d_ground
    est = ndimage.binary_opening(est, iterations=2)
    est = ndimage.binary_closing(est, iterations=2)
    return est


def score(lid, path):
    m = masks(lid)
    img = np.array(Image.open(path).convert("RGB").resize(m["road"].shape[::-1], Image.LANCZOS))
    est = painted_road(img, m)
    road = m["road"]
    near = ndimage.binary_dilation(road | m["terrace"], iterations=round(0.6 * M))
    iou = (est & road).sum() / max(1, (est | road).sum())
    # edge offset: from each layout edge pixel to the nearest painted edge pixel, and back
    def edge(x):
        return x & ~ndimage.binary_erosion(x)
    e_lay, e_est = edge(road), edge(est & near)
    d_to_est = ndimage.distance_transform_edt(~e_est)[e_lay]
    d_to_lay = ndimage.distance_transform_edt(~e_lay)[e_est]
    off = (np.median(d_to_est) + np.median(d_to_lay)) / 2 / M
    # extra road: painted road-like blobs away from the layout road, at least 1 m^2 (the clearings are often painted as
    # pale bare ground too; the pads cover them, so they do not count)
    extra = est & ~ndimage.binary_dilation(road | m["terrace"] | m["clearing"], iterations=round(0.8 * M))
    lab_, n = ndimage.label(extra)
    sizes = ndimage.sum(extra, lab_, range(1, n + 1)) / (M * M * K) if n else np.array([])
    extra_m2 = float(sizes[sizes >= 1.0].sum()) if len(sizes) else 0.0
    return {"iou": iou, "edge": off, "extra": extra_m2, "est": est}


def overlay(lid, path, w):
    im = Image.open(path).convert("RGBA")
    lay = np.array(Image.open(os.path.join(ROOT, "art-src", "maps", f"layout-{lid}.png")).convert("RGB")).astype(int)
    edges = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for name, col in (("road", (0, 255, 255, 255)), ("clearing", (255, 60, 60, 255)), ("terrace", (255, 220, 0, 255))):
        mk = Image.fromarray(((np.abs(lay - np.array(GREYS[name])).max(axis=2) <= 6) * 255).astype(np.uint8))
        e = Image.fromarray(np.array(mk.filter(ImageFilter.MaxFilter(9))) - np.array(mk.filter(ImageFilter.MinFilter(9))))
        edges.paste(Image.new("RGBA", im.size, col), (0, 0), e)
    h = round(w * im.height / im.width)
    return im.convert("RGB").resize((w, h), Image.LANCZOS), Image.alpha_composite(im, edges).convert("RGB").resize((w, h), Image.LANCZOS)


def main():
    args = sys.argv[1:]
    top = None
    if args[:1] == ["--top"]:
        top, args = int(args[1]), args[2:]
    lids = args or list(LAYOUTS)
    os.makedirs(os.path.join(ROOT, "art-src", "maps", "sheets"), exist_ok=True)
    font = ImageFont.truetype(FONT, 34)
    for lid in lids:
        files = sorted(f for f in os.listdir(os.path.join(ROOT, "art-src", "maps")) if f.startswith(lid + "_") and f.endswith(".png"))
        rows = []
        for f in files:
            path = os.path.join(ROOT, "art-src", "maps", f)
            s = score(lid, path)
            s["path"], s["fitted"] = path, False
            fitted = os.path.join(ROOT, "art-src", "maps", "fit", f)
            if os.path.exists(fitted):
                t = score(lid, fitted)
                if t["edge"] < s["edge"]:
                    s = t | {"path": fitted, "fitted": True}
            rows.append((f[:-4], s))
            print(f"{f[:-4]:10s} iou {s['iou']:.2f}  edge {s['edge']:.2f} m  extra road {s['extra']:5.1f} m2"
                  + ("  (lined up)" if s["fitted"] else ""))
        rows.sort(key=lambda r: (-(r[1]["iou"] - 0.02 * r[1]["extra"]), r[1]["edge"]))
        rows = rows[:top]
        w, gap = 1280, 30
        h = round(w * FIELD[1] * K / FIELD[0])
        sheet = Image.new("RGB", (w * 2 + gap, len(rows) * (h + 64)), (30, 28, 26))
        d = ImageDraw.Draw(sheet)
        for i, (name, s) in enumerate(rows):
            plain, lined = overlay(lid, s["path"], w)
            y = i * (h + 64)
            d.text((12, y + 12), f"{name.split('_')[1].upper()}   路面重合 {s['iou']:.0%}   边缘偏差 {s['edge']:.2f} 米   "
                   f"多出的路 {s['extra']:.1f} 平方米" + ("   （已整体对齐）" if s["fitted"] else ""), fill=(240, 230, 200), font=font)
            sheet.paste(plain, (0, y + 64))
            sheet.paste(lined, (w + gap, y + 64))
        sheet.save(os.path.join(ROOT, "art-src", "maps", "sheets", f"{lid}{'-top' if top else ''}.jpg"), quality=86)


if __name__ == "__main__":
    main()
