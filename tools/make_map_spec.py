#!/usr/bin/env python3
"""P4 maps: each level's widescreen map painted over its layout sketch.

    python3 tools/layouts.py             (first: the sketches)
    python3 tools/make_map_spec.py wide  -> tools/specs/maps_wide.json   (candidates a-d per level)
    python3 tools/make_map_spec.py bleed -> tools/specs/maps_bleed.json  (the border round each chosen map, a-c;
                                            first: python3 tools/map_bleed.py prep)

Candidates land in art-src/maps/<level>_<letter>.png at 3840 x 1920 (the whole field, margins included). The map
holds the ground, the road, the scenery and Tang Sanzang's terrace; pads and characters are drawn by the game on top.
The model paints over base-<level>.png (the layout in the level's colours) so the shapes stay where they are; the key
frame only sets the look. Every design is our own.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layouts import LAYOUTS  # noqa: E402
from make_concept_spec import EDIT, NEVER, ROOT  # noqa: E402

KEY = {"baigu": "concept/06-key-baigu.png", "huoyan": "concept/07-key-huoyan.png", "pansi": "concept/08-key-pansi.png"}
LETTERS = "abcd"

MAP = ("Paint the finished background map of one level of a tower-defence game, painting directly over the FIRST image. "
       "The first image is the level's exact layout, seen from above at the game's angle and already roughly coloured: keep "
       "every shape exactly where it is and exactly its size, only paint it; move nothing. The pale band is the road: paint "
       "a worn pale flagstone road of exactly that path and width, its bends gently rounded, running off the edge of the "
       "image only where the band does. It is the only road: no other road, path, trail, track, steps or bridge anywhere. "
       "Each of the {n} small dark ovals is a small flat patch of bare open ground with nothing on it (no rocks, no plants, "
       "no carvings, no markings: platforms are placed there later); paint exactly these {n} patches and no others. The "
       "round grey shape at the end of the road is {terrace}. The strip along the top of the image, above the highest "
       "ovals, is the far distance: {far} Everywhere else paint the scenery of this level, as in the SECOND image (a "
       "finished frame of the same level, which sets the look, the light, the colours and the painting style; ignore where "
       "things are in it, the layout comes only from the first image): {scene} Keep the scenery off the road and off the "
       "ovals, and keep the ground near the road quiet and readable. Seen from about 45 degrees above, everything in the "
       "same three-quarter view as the second image; hand-painted, soft ink-wash gradations, mineral pigments, fine "
       "dry-brush texture. The whole image is the map from edge to edge: no border, no frame. No characters, no demons, "
       "no monks, no animals, no platforms, no people anywhere.")

TERRACE = ("Tang Sanzang's terrace: a low round stone terrace with a carved stone balustrade around its rim, a short flight of steps "
           "where the road meets it and a wooden lantern post with a glowing paper lantern beside it; the terrace is empty, nobody "
           "sits on it")

FAR = {
    "baigu": "misty blue-grey peaks and ridges under a full moon, soft and low in contrast.",
    "huoyan": "smoky red ridges and a distant glowing volcano, soft and low in contrast.",
    "pansi": "the dark rock wall of the cave with hanging roots, stalactites and old webs, soft and low in contrast.",
}

SCENES = {
    "baigu": "White Tiger Ridge at night under a full moon: blue-grey misty ground with tufts of dry grass and small white "
             "flowers, scattered bones and skulls, a few old leaning grave stones, gnarled dead trees with a few red leaves, grey "
             "rocky cliffs along the left, right and bottom edges. Where the road runs off the left edge near the top, it comes "
             "out of a cave mouth in the grey rock of that edge, carved like a snarling white tiger's head, two burning torches "
             "beside it; that is the only cave, and the rest of the left edge is plain rock and dry grass.",
    "huoyan": "the Flaming Mountains at night: scorched black-red volcanic ground with glowing lava cracks and small lava pools "
              "(never on the road), smouldering embers, charred dead trees, red rock cliffs along the left, right and bottom "
              "edges. Where the two roads run off the left edge and the top edge they pass between fire-lit rocks with an iron "
              "brazier on each side.",
    "pansi": "the Spider Cave's grove at night: dark damp green-grey mossy ground, clusters of glowing pale mushrooms, huge "
             "spider webs strung between twisted roots and rocks, silk cocoons hanging from dead branches, small steaming green "
             "hot springs, faint fireflies, cave walls along the left, right and bottom edges. Where the two roads run off the "
             "left and right edges near the top they come out of dark cave mouths hung with webs, a lantern beside each.",
}


BLEED = ("The first image is a finished background map of one level of a tower-defence game, with a plain blurred band "
         "all round it. Paint that band (the white part of the mask) so the picture simply carries on outwards: the same "
         "place, seen from the same camera, in exactly the same painting style, light and colours, joining the map's edge "
         "so that no seam shows. Keep the map in the middle exactly as it is. Along the top the far distance carries on: "
         "{far} Along the bottom the near ground carries on: {near} On the left and right: {sides} {roads} The band is "
         "only scenery, calm and lower in contrast than the map, slowly darkening towards the outer edges of the image: "
         "no other road, path or paved ground, no clearings, no platforms, no terrace, no buildings, no characters, no "
         "demons, no animals, no people, and nothing from the map repeated: the map already has its moon, so no second "
         "moon or any other bright disc in the sky. Hand-painted, soft ink-wash gradations, mineral pigments, fine dry-brush "
         "texture, seen from about 45 degrees above like the map.")

NEAR = {
    "baigu": "grey rocky cliffs and boulders, dry grass and a few scattered bones, in deep blue-grey moonlit shadow.",
    "huoyan": "dark red volcanic rock and cooled black lava crust with a few faint glowing cracks.",
    "pansi": "dark damp mossy cave rock with twisted roots, old webs and a few faintly glowing mushrooms.",
}

SIDES = {
    "baigu": "more of the grey rocky cliffs, with gnarled dead trees with a few red leaves.",
    "huoyan": "more of the red rock cliffs, with lava falls and drifting smoke.",
    "pansi": "more of the cave walls, with hanging roots, webs and silk cocoons.",
}

ROADS = {
    "baigu": "The road leaves the map only at the left edge, into the white tiger's cave mouth; past the map's edge the "
             "cave's rock carries on round it, and no road shows outside the map.",
    "huoyan": "The two roads leave the map at the left edge and at the top edge; each carries straight on outwards across "
              "the band, the same pale flagstone road at the same width, and fades into smoke and darkness before the "
              "edge of the image.",
    "pansi": "The two roads leave the map into the dark cave mouths at the left and right edges; past the map's edge the "
             "cave rock carries on round them, and no road shows outside the map.",
}


def bleed():
    from map_bleed import SIZE

    spec = []
    for lid in SCENES:
        far = FAR[lid].replace(" under a full moon", "")  # the moon is in the map already
        prompt = BLEED.format(far=far, near=NEAR[lid], sides=SIDES[lid], roads=ROADS[lid]) + NEVER
        for k in "abc":
            spec.append({"name": f"bleed_{lid}_{k}", "endpoint": EDIT, "out": f"art-src/maps/bleed/{lid}_{k}.png",
                         "input": {"prompt": prompt, "image_urls": [f"@art-src/maps/bleed/in-{lid}.png"],
                                   "mask_url": f"@art-src/maps/bleed/mask-{lid}.png",
                                   "image_size": {"width": SIZE[0], "height": SIZE[1]}, "output_format": "png",
                                   "quality": "high", "background": "opaque", "num_images": 1}})
    return spec


def wide():
    spec = []
    for lid, scene in SCENES.items():
        prompt = MAP.format(n=len(LAYOUTS[lid]["pads"]), terrace=TERRACE, far=FAR[lid], scene=scene) + NEVER
        for k in LETTERS:
            spec.append({"name": f"{lid}_{k}", "endpoint": EDIT, "out": f"art-src/maps/{lid}_{k}.png",
                         "input": {"prompt": prompt, "image_urls": [f"@art-src/maps/base-{lid}.png", "@" + KEY[lid]],
                                   "image_size": {"width": 3840, "height": 1920}, "output_format": "png",
                                   "quality": "high", "num_images": 1}})
    return spec


def main():
    modes = {"wide": wide, "bleed": bleed}
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    if which not in modes:
        raise SystemExit(__doc__)
    spec = modes[which]()
    out = os.path.join(ROOT, "tools", "specs", f"maps_{which}.json")
    with open(out, "w") as f:
        json.dump(spec, f, indent=1, ensure_ascii=False)
    print(f"{len(spec)} jobs -> {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
