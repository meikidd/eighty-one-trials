#!/usr/bin/env python3
"""Line a painted map up with its layout when the model drew the whole picture a little shifted or scaled.

    python3 tools/map_fit.py <level>_<letter> [...]   -> art-src/maps/fit/<level>_<letter>.png

Finds the painted road (as tools/map_check.py does), then the scale and offset (x and y each) that best lay it over
the layout's road, and resamples the painting by them. Only a uniform stretch and shift: a picture that is wrong in one
place and right in another is not fixed by this. The map's edges are scenery, so the little lost or filled in there
does not matter: the sides and bottom are filled by mirroring, the top (the hazy far distance, where a sharp mirror
would double the moon) by a mirror blurred into haze. Prints the fit (scale, and offset in metres).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage, optimize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layouts import K, ROOT  # noqa: E402
from map_check import M, S, masks, painted_road  # noqa: E402


def fit(lid, path):
    m = masks(lid)
    img = np.array(Image.open(path).convert("RGB").resize(m["road"].shape[::-1], Image.LANCZOS))
    est = ndimage.gaussian_filter(painted_road(img, m).astype(float), 3)
    lay = ndimage.gaussian_filter((m["road"] | m["terrace"]).astype(float), 3)
    lay = (lay - lay.mean()) / lay.std()
    h, w = lay.shape

    def sample(p):
        sx, sy, tx, ty = p  # painting = (sx * x + tx, sy * y + ty), x and y in layout pixels
        return ndimage.affine_transform(est, [sy, sx], offset=[ty, tx], order=1, mode="nearest")

    def cost(p):
        e = sample(p)
        return -float(((e - e.mean()) / (e.std() + 1e-9) * lay).mean())

    best = min(([sx, sx, tx, ty] for sx in (0.94, 0.97, 1.0, 1.03) for tx in (-20, 0, 20) for ty in (-20, 0, 20)), key=cost)
    step = np.array([0.02, 0.02, 4.0, 4.0])  # a sensible first step for each (the default is tiny for a zero offset)
    simplex = np.array([best] + [np.array(best) + np.eye(4)[i] * step for i in range(4)])
    res = optimize.minimize(cost, best, method="Nelder-Mead",
                            options={"initial_simplex": simplex, "xatol": 1e-3, "fatol": 1e-5, "maxiter": 800})
    return res.x, -res.fun, -cost([1, 1, 0, 0])


def main():
    out = os.path.join(ROOT, "art-src", "maps", "fit")
    os.makedirs(out, exist_ok=True)
    for name in sys.argv[1:]:
        lid = name.split("_")[0]
        src = os.path.join(ROOT, "art-src", "maps", name + ".png")
        (sx, sy, tx, ty), after, before = fit(lid, src)
        im = Image.open(src).convert("RGB")
        # extend the edges outwards first, so a shift never pulls in blank pixels
        pad = 256
        a = np.pad(np.array(im), ((pad, pad), (pad, pad), (0, 0)), mode="reflect")
        haze = np.array(Image.fromarray(a[:pad + 48]).filter(ImageFilter.GaussianBlur(24))).astype(float)
        fade = np.clip((np.arange(pad + 48) - pad) / 48, 0, 1)[:, None, None]  # haze above the edge, then into the picture
        a[:pad + 48] = (haze * (1 - fade) + a[:pad + 48] * fade).astype(np.uint8)
        big = Image.fromarray(a)
        # the fit is in quarter-size pixels; PIL's affine maps output pixels to input pixels
        big.transform(im.size, Image.AFFINE, (sx, 0, tx * S + pad, 0, sy, ty * S + pad), resample=Image.BICUBIC).save(
            os.path.join(out, name + ".png"))
        print(f"{name}: scale {sx:.3f} x {sy:.3f}, offset {tx / M:+.2f} m, {ty / (M * K):+.2f} m "
              f"(match {before:.2f} -> {after:.2f})")


if __name__ == "__main__":
    main()
