#!/usr/bin/env python3
"""The chosen map of each level, into the game.

    python3 tools/maps.py   -> public/assets/maps/<level>.webp + src/data/maps.json

PICKS names the candidate chosen for each level (art-src/maps/<level>_<letter>.png). Where tools/map_fit.py made a
lined-up copy that tools/map_check.py scores better, that copy goes in instead. The map is kept at its painted size
(3840 x 1920) and stretched by the game over the whole field; levels left out of PICKS keep the greybox ground.

BORDERS names the chosen painted border for a level (tools/map_bleed.py: art-src/maps/bleed/joined/<level>_<letter>.png,
the map with scenery round it): that goes in instead, with its extent in field metres, which the game lays it over.

SEATS is where Tang Sanzang is drawn on each painting, in field metres: the middle of the painted terrace (halfway
between the feet of its back and front balustrades), which the model rarely puts exactly on the end of the road. Only
the drawing moves there; the road still ends where the layout says.
"""
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layouts import ROOT  # noqa: E402
from map_check import score  # noqa: E402

PICKS = {"baigu": "c", "huoyan": "b", "pansi": "d"}
SEATS = {"baigu": (27.5, 19.4), "huoyan": (31.0, 13.9), "pansi": (18.0, 20.7)}
BORDERS = {"baigu": "b", "huoyan": "b", "pansi": "b"}  # TEMP: placeholder for testing, until the picks


def source(lid):
    """The chosen painting of a level: the lined-up copy where that follows the layout better."""
    k = PICKS[lid]
    src = os.path.join(ROOT, "art-src", "maps", f"{lid}_{k}.png")
    fitted = os.path.join(ROOT, "art-src", "maps", "fit", f"{lid}_{k}.png")
    if os.path.exists(fitted) and score(lid, fitted)["edge"] < score(lid, src)["edge"]:
        return fitted
    return src


def main():
    out_dir = os.path.join(ROOT, "public", "assets", "maps")
    os.makedirs(out_dir, exist_ok=True)
    out = {}
    for lid in PICKS:
        src = source(lid)
        out[lid] = {"image": f"assets/maps/{lid}.webp", "seat": list(SEATS[lid])}
        if lid in BORDERS:
            from layouts import FIELD
            from map_bleed import BLEED_M

            src = os.path.join(ROOT, "art-src", "maps", "bleed", "joined", f"{lid}_{BORDERS[lid]}.png")
            out[lid]["extent"] = [round(v, 4) for v in (-BLEED_M["side"], -BLEED_M["top"], FIELD[0] + BLEED_M["side"],
                                                         FIELD[1] + BLEED_M["bottom"])]
        Image.open(src).convert("RGB").save(os.path.join(out_dir, f"{lid}.webp"), "WEBP", quality=86, method=6)
        print(f"{lid}: {os.path.relpath(src, ROOT)} -> public/{out[lid]['image']}")
    with open(os.path.join(ROOT, "src", "data", "maps.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
