#!/usr/bin/env python3
"""Level layouts: the one place routes, build pads and fire vents are defined.

    python3 tools/layouts.py   -> src/data/layouts.json + art-src/maps/layout-<level>.png, base-<level>.png

All coordinates are field metres (36 x 24, x to the right, y down the screen). Every route ends at Tang Sanzang's
seat; routes start 1 m off the field (that is where the demons walk in). Pads are listed in the game's pad order.

The field keeps a safe margin round the play area (SAFE): everything a player needs to see stays inside it, so a
tier-3 hero on the topmost pad, mid-swing, still fits on the map, as does a boss on the highest stretch of road.
Only the entry runs cross the margin. The margin is painted as scenery.

The sketch is the map for the painting model to follow, at 3840 x 1920 (the game's projection scaled down: SKETCH px
per metre across, SKETCH * K down): plain ground, the pale road at the game's road width, a darker oval where each pad
goes (the clearing the pad sprite stands on) and the footprint of Tang Sanzang's terrace. layout-<level>.png is it in
fixed greys (what the painted maps are checked against); base-<level>.png the same in the level's own colours (what the
model paints over, so it keeps the shapes where they are).
"""
import json
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIELD = (36, 24)
K = 0.75
SKETCH = 3840 / FIELD[0]  # sketch px per metre
# pad centres stay inside this box (x0, y0, x1, y1): 5 m at the top is a tier-3 hero's swing (4.6 m) plus a little
SAFE = (3.0, 5.0, 33.0, 22.6)
ROAD_HALF = 0.9
CLEARING = 1.0  # radius of a pad's clearing, metres (the pad sprite's top face is 1.15)
TERRACE = 1.7  # radius of Tang Sanzang's terrace, metres
GREYS = {"ground": (118, 114, 104), "road": (233, 225, 204), "clearing": (92, 86, 76), "terrace": (170, 163, 150)}
# each level's colours for the base sketch, picked from its key frame
COLOURS = {
    "baigu": {"ground": (104, 108, 118), "road": (226, 218, 200), "clearing": (84, 80, 74), "terrace": (176, 170, 160)},
    "huoyan": {"ground": (112, 72, 62), "road": (222, 196, 165), "clearing": (76, 50, 42), "terrace": (184, 164, 144)},
    "pansi": {"ground": (74, 82, 84), "road": (214, 212, 196), "clearing": (98, 84, 72), "terrace": (172, 172, 162)},
}

LAYOUTS = {
    "baigu": {
        "paths": [[(-1, 7.5), (10, 7.5), (12.5, 10), (12.5, 14), (9.5, 17), (11, 20.5), (18, 20.5), (20.5, 17.5),
                   (20.5, 11), (23.5, 8), (28, 8), (30, 11), (30, 15.5), (27.5, 19)]],
        "pads": [(12.5, 17.5), (9.5, 10.5), (17.5, 17.5), (26.5, 10.5), (23.5, 11.5), (9.5, 13.5), (27.5, 14.5),
                 (5.5, 5), (24.5, 5.5), (20.5, 7.5), (30.5, 7.5), (5.5, 10), (15, 12)],
    },
    "huoyan": {
        "paths": [[(-1, 9.5), (8, 9.5), (11, 12.5), (16, 12.5), (20, 15.5), (18, 19.5), (23, 21.5), (27, 18.5),
                   (27, 13.5), (30.5, 13.5)],
                  [(14, -1), (14, 7.5), (16, 12.5), (20, 15.5), (18, 19.5), (23, 21.5), (27, 18.5), (27, 13.5),
                   (30.5, 13.5)]],
        "pads": [(12.5, 10), (22, 18.5), (16.5, 16), (29.5, 16.5), (18, 11), (24.5, 17), (6.5, 12), (16.5, 6.5),
                 (13.5, 15), (11.5, 6), (5.5, 7), (27, 21.5), (18, 22), (28, 11)],
        "vents": [(18, 12.5), (19, 20), (27, 16.5)],
    },
    "pansi": {
        "paths": [[(-1, 6.5), (10, 6.5), (12.5, 9.5), (7.5, 12.5), (7.5, 17), (12.5, 17.5), (14.5, 14), (17, 16),
                   (18, 20.5)],
                  [(37, 6.5), (26, 6.5), (23.5, 9.5), (28.5, 12.5), (28.5, 17), (23.5, 17.5), (21.5, 14), (19, 16),
                   (18, 20.5)]],
        "pads": [(8.5, 9), (27.5, 9), (10, 14.5), (26, 14.5), (15, 18), (21, 18), (18, 13.5), (12.5, 12.5),
                 (23.5, 12.5), (13, 6.5), (23, 6.5), (5.5, 9), (30.5, 9), (5, 14)],
    },
}


def px(p):
    return (p[0] * SKETCH, p[1] * SKETCH * K)


def check(lid, lay):
    """Every pad inside the safe box (the entry runs are the only things allowed in the margin)."""
    for x, y in lay["pads"]:
        if not (SAFE[0] <= x <= SAFE[2] and SAFE[1] <= y <= SAFE[3]):
            raise SystemExit(f"{lid}: pad ({x}, {y}) is outside the safe area {SAFE}")


def sketch(lay, c=GREYS):
    w, h = round(FIELD[0] * SKETCH), round(FIELD[1] * SKETCH * K)
    im = Image.new("RGB", (w, h), c["ground"])
    d = ImageDraw.Draw(im)
    road = c["road"]
    width = round(ROAD_HALF * 2 * SKETCH * 0.86)
    for path in lay["paths"]:
        pts = [px(p) for p in path]
        d.line(pts, fill=road, width=width, joint="curve")
        r = width / 2
        for x, y in pts:  # round the ends and the bends
            d.ellipse((x - r, y - r, x + r, y + r), fill=road)
    for p in lay["pads"]:
        x, y = px(p)
        rx, ry = CLEARING * SKETCH, CLEARING * SKETCH * K
        d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=c["clearing"])
    x, y = px(lay["paths"][0][-1])
    rx, ry = TERRACE * SKETCH, TERRACE * SKETCH * K
    d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=c["terrace"], outline=(60, 56, 50), width=10)
    return im


def main():
    for lid, lay in LAYOUTS.items():
        check(lid, lay)
    out = {lid: {"paths": [[list(p) for p in path] for path in lay["paths"]], "pads": [list(p) for p in lay["pads"]],
                 "vents": [list(p) for p in lay.get("vents", [])]} for lid, lay in LAYOUTS.items()}
    with open(os.path.join(ROOT, "src", "data", "layouts.json"), "w") as f:
        json.dump(out, f, separators=(",", ":"))
    os.makedirs(os.path.join(ROOT, "art-src", "maps"), exist_ok=True)
    for lid, lay in LAYOUTS.items():
        sketch(lay).save(os.path.join(ROOT, "art-src", "maps", f"layout-{lid}.png"))
        sketch(lay, COLOURS[lid]).save(os.path.join(ROOT, "art-src", "maps", f"base-{lid}.png"))
    print(f"{len(out)} layouts -> src/data/layouts.json, art-src/maps/layout-*.png, base-*.png")


if __name__ == "__main__":
    main()
