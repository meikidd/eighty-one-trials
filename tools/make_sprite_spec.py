#!/usr/bin/env python3
"""P3 character animation: one 8-frame GIF per character, tier and action, drawn against the P1 concept sheets.

    python3 tools/make_sprite_spec.py pilot    -> tools/specs/sprites_pilot.json   (Wukong tier I idle/attack, skeleton walk/die, 2 candidates each)
    python3 tools/make_sprite_spec.py full     -> tools/specs/sprites_full.json    (every animation in the game, 1 candidate each; also writes
                                                                                    the heights in tools/sprite_picks.json)

Each job edits from two references: the concept sheet with the character's design, and the White Tiger Ridge key frame
for the painting style and the 45-degree camera. Candidates land in art-src/sprites/<name>_<a|b>.gif.
Every character is our own design (see make_concept_spec.py); no prompt names or imitates an existing work.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_concept_spec import BAJIE, DRAGON, EDIT, NEVER, ROOT, SHASENG, WUKONG  # noqa: E402

STYLE = "concept/06-key-baigu.png"
TEAM = "concept/01-team-tiers.png"
BAIGU = "concept/03-cast-baigu.png"

FRAMES = 8
# image_size is ONE frame; fal lays the frames out as a sheet (8 frames: 4 x 2) that must fit 3840 px on its long edge.
SIZE = {"width": 960, "height": 960}

SPRITE = ("Draw it exactly in the painting style of the SECOND reference image (a finished level of the same game): hand-inked gongbi cel, "
          "confident tapered ink outlines, flat opaque mineral-pigment colours with one crisp shadow tone, warm light from the upper left. "
          "Seen from about 45 degrees above, like the characters in that picture. "
          "The character alone on a fully transparent background: no ground, no platform, no cast shadow, no scenery, no frame. "
          "The whole character fits inside the image with a clear margin on every side; it is centred and its feet are near the bottom.")
ANIM = ("This is an {n}-frame animation for a game sprite. Every frame shows the SAME character with an identical design, colours, size and "
        "position, only the motion changes; the feet stay planted on the same spot unless the motion moves them; the camera never moves. "
        "{motion}")


def job(name, motion, design_ref, design_text, letter, effect=False):
    if effect:
        prompt = ("A visual effect for the same game, drawn in the painting style of the reference image (a finished level): hand-painted, "
                  "ink-and-mineral-colour, soft glowing light where it is light. Seen from about 45 degrees above. Alone on a fully transparent "
                  f"background, centred, with a clear margin on every side. {design_text}. " + ANIM.format(n=FRAMES, motion=motion).replace(
                      "Every frame shows the SAME character with an identical design, colours, size and position, only the motion changes; the feet stay "
                      "planted on the same spot unless the motion moves them; the camera never moves.", "The camera never moves.") + NEVER)
        refs = ["@" + STYLE]
    else:
        prompt = (f"Using the FIRST reference image only for the character's design: {design_text}. " + SPRITE + " " +
                  ANIM.format(n=FRAMES, motion=motion) + NEVER)
        refs = ["@" + design_ref, "@" + STYLE]
    return {
        "name": f"{name}_{letter}",
        "endpoint": EDIT,
        "out": f"art-src/sprites/{name}_{letter}.gif",
        "input": {"prompt": prompt, "image_urls": refs, "image_size": SIZE, "background": "transparent",
                  "output_format": "gif", "frame_count": FRAMES, "quality": "high", "num_images": 1},
    }


WUKONG_T1 = "the tier I version of " + WUKONG.split(". Tier II")[0] + " (just the scrappy young stone monkey, nothing from the higher tiers)"
SKELETON = ("the SKELETON IMP from the White Tiger Ridge model sheet: small and rattly, bone-white, in tattered rags, cold glowing pin-point eyes; "
            "menacing but charming in a storybook way, never gory")

PILOT = [
    ("wukong-1-idle", "A seamless idle loop facing the viewer and slightly to the right: he breathes, shifts his weight, twirls the iron staff once "
     "in one hand and settles back, alert and cocky.", TEAM, WUKONG_T1),
    ("wukong-1-attack", "An attack facing the viewer and slightly to the right: he plants his feet, thrusts the iron staff forward and down to the "
     "lower right so it shoots out much longer for an instant, then snaps it back to the ready pose of frame one.", TEAM, WUKONG_T1),
    ("skeleton-walk", "A seamless walk cycle in three-quarter view, walking toward the lower right of the image at a steady pace, arms swinging, "
     "rags fluttering, staying in place (walking on the spot).", BAIGU, SKELETON),
    ("skeleton-die", "A death: hit hard, it staggers, falls apart into a heap of loose bones that crumbles into pale dust, and the last frame is "
     "an empty transparent image.", BAIGU, SKELETON),
]


def pilot():
    return [job(name, motion, ref, text, letter) for name, motion, ref, text in PILOT for letter in "ab"]


# --------------------------------------------------------------------------------------------- full manifest
SUPPORT = "concept/02-support.png"
CASTS = {"baigu": "concept/03-cast-baigu.png", "huoyan": "concept/04-cast-huoyan.png", "pansi": "concept/05-cast-pansi.png"}

FRONT = "facing the viewer and slightly to the right (toward the lower right of the image)"
BACK = "seen from behind, facing away from the viewer toward the upper right of the image (we see the character's back)"
WALK = "A seamless walk cycle, {facing}, walking at a steady pace on the spot (no travel across the image), {extra}"
WALK_FRONT = WALK.replace("{facing}", "walking toward the lower right, " + FRONT)
WALK_BACK = WALK.replace("{facing}", "walking away toward the upper right, " + BACK)
FLY_FRONT = "A seamless flying loop, flying toward the lower right, " + FRONT + ", wings beating, hovering on the spot, {extra}"
FLY_BACK = "A seamless flying loop, flying away toward the upper right, " + BACK + ", wings beating, hovering on the spot, {extra}"
MELEE = "A melee attack, " + FRONT + ": {extra}, then back to the pose of frame one."
DIE = "A death, " + FRONT + ": hit hard, {extra}; the last frame is an empty transparent image."

def tier(desc, n):
    """One tier of a hero description from make_concept_spec (the text before 'Tier I' plus that tier's sentence)."""
    head, rest = desc.split(" Tier I:", 1)
    parts = ("Tier I:" + rest).replace(" Tier II:", "|Tier II:").replace(" Tier III:", "|Tier III:").split("|")
    return f"{head} {parts[n - 1]} (only this tier: nothing from the other tiers)"

DISGUISE_TELL = ("It is a demon in disguise, so give it the subtle tells: a faintly bluish-pale skin, a cold blue glint in the eyes, and thin "
                 "bone-white wisps curling from the hem of its clothes")

# (character, design reference, design text, height in metres of its first animation, [(action, motion)])
def manifest():
    m = []
    tw = [("wukong", WUKONG, [1.75, 1.68, 2.16], "does one big two-handed overhead chop with the iron staff toward {dir}. Frame by frame: 1-2 crouched and ready; 3 wind-up, he rises and swings the staff up and back over his head, body coiled; 4 the staff whips over the top in a wide arc; 5 IMPACT: the staff slams down toward {dir}, stretched much longer than normal, with a bright golden crescent-shaped motion smear tracing the arc behind it and a small burst of light where its tip lands; 6 follow-through, the staff still low, the smear fading; 7-8 he pulls the staff back to the ready pose. The staff stays in front of his body and is clearly visible in every frame"),
          ("shaseng", SHASENG, [1.9, 1.87, 2.14], "raises the staff high in both hands and slams its butt down onto the ground in front of him toward {dir}, sending up a puff of dust"),
          ("dragon", DRAGON, [1.6, 1.9, 1.9], "rears its head and breathes a bright bolt of pale blue water toward {dir}")]
    for kind, desc, hs, atk in tw:
        for t in (1, 2, 3):
            text = tier(desc, t)
            if kind == "wukong" and t == 3:
                text += ("; the two long pheasant-tail plumes on his helmet sweep up and BACK, trailing behind his head and shoulders, "
                         "never hanging down in front of his face or body")
            m.append((f"{kind}-{t}", TEAM, text, hs[t - 1], [
                ("idle", "A seamless idle loop, " + FRONT + ": breathing, small natural movements, alert and ready, settling back to frame one."),
                ("attack", "An attack, " + FRONT + ": " + atk.format(dir="the lower right") + ", ending back in the pose of frame one."),
                ("attack-back", "An attack, " + BACK + ": " + atk.format(dir="the upper right, away from the viewer") + ", ending back in the pose of frame one."),
            ]))
    for t, h in ((1, 1.8), (2, 1.9), (3, 2.0)):
        m.append((f"bajie-{t}", TEAM, tier(BAJIE, t), h, [
            ("walk", WALK_FRONT.format(extra="belly bouncing, the rake over his shoulder")),
            ("attack", MELEE.format(extra="he swings the nine-toothed rake down hard in front of him to the lower right")),
            ("die", DIE.format(extra="he topples onto his back with a comic groan and vanishes in a puff of cloud")),
        ]))
    supp = [("soldier", "the HEAVENLY RIVER MARINE from the supporting cast sheet: a stout soldier in blue lacquered armour with wave patterns, a round shield and a trident", 1.45,
             "he lunges and jabs the trident forward to the lower right behind his shield", "he drops his trident and vanishes in a splash of water"),
            ("clone", "one of the tiny CLONE MONKEYS made from Wukong's hairs: golden, mischievous, with a little stick", 0.95,
             "it whacks the little stick down in front of it to the lower right", "it pops back into a single golden hair that drifts away")]
    for name, text, h, atk, die in supp:
        m.append((name, SUPPORT, text, h, [("walk", WALK_FRONT.format(extra="eager and quick")), ("attack", MELEE.format(extra=atk)), ("die", DIE.format(extra=die))]))
    m.append(("tang", SUPPORT, "TANG SANZANG the gentle young monk in a cinnabar-and-gold kasaya and a five-lobed crown, sitting cross-legged on a prayer mat", 1.35, [
        ("meditate", "A seamless loop: he meditates serenely, " + FRONT + ", palms together, breathing slowly, prayer beads moving a little."),
        ("startled", "A loop: he is startled, " + FRONT + ", eyes wide, half rising from the mat and looking around anxiously, then settles a little."),
    ]))
    E = []  # (id, cast, text, height, kind) kind: walker | flyer
    E += [("skeleton", "baigu", "the SKELETON IMP: small and rattly, bone-white, in tattered rags, cold glowing pin-point eyes", 1.3, "walker"),
          ("wolf", "baigu", "the lean grey MOUNTAIN WOLF DEMON running on all fours with a ragged mane", 1.0, "walker"),
          ("corpse", "baigu", "the huge ARMOURED CORPSE GENERAL in rusted lamellar armour with a broken sabre", 1.9, "walker"),
          ("bonecrow", "baigu", "the BONE CROW, a skeletal black crow with tattered wings", 0.9, "flyer"),
          ("disguised", "baigu", "the DISGUISED DEMON that looks like a humble village woman with a basket. " + DISGUISE_TELL, 1.5, "walker"),
          ("baigu1", "baigu", "the WHITE BONE LADY in her first disguise: a pretty young village girl carrying a basket. " + DISGUISE_TELL, 1.6, "boss"),
          ("baigu2", "baigu", "the WHITE BONE LADY in her second disguise: a frail old woman with a cane. " + DISGUISE_TELL, 1.5, "boss"),
          ("baigu3", "baigu", "the WHITE BONE LADY in her third disguise: an old man with prayer beads. " + DISGUISE_TELL, 1.6, "boss"),
          ("baiguTrue", "baigu", "the WHITE BONE LADY's true form: a tall elegant skeletal demon queen in long tattered white silks with cold blue fire in her eye sockets", 2.4, "boss"),
          ("lavaImp", "huoyan", "the squat LAVA IMP of cracked black rock with molten orange seams", 1.2, "walker"),
          ("fox", "huoyan", "the sly FOX DEMON in a red jacket with a bushy tail", 1.3, "walker"),
          ("oxBrute", "huoyan", "the hulking OX-HEADED BRUTE in iron armour with a club", 2.0, "walker"),
          ("firecrow", "huoyan", "the FIRE CROW trailing sparks", 0.9, "flyer"),
          ("potThrower", "huoyan", "the FIRE-POT THROWER, a wiry imp in a scorched leather apron with a sling bag of small clay pots", 1.4, "walker"),
          ("ironFan", "huoyan", "PRINCESS IRON FAN, proud and fierce, in rich red-and-gold robes holding a huge palm-leaf fan", 1.9, "boss"),
          ("bull", "huoyan", "the BULL DEMON KING as a towering bull-horned warlord in black-and-gold armour with an iron cudgel", 2.6, "boss"),
          ("whiteBull", "huoyan", "the BULL DEMON KING transformed into a gigantic charging white bull", 2.4, "boss"),
          ("acolyte", "pansi", "the YELLOW FLOWER TEMPLE ACOLYTE, a small sallow novice Taoist with a topknot, a mustard-yellow robe and a horsetail whisk", 1.3, "walker"),
          ("spiderling", "pansi", "one small round SPIDERLING", 0.55, "walker"),
          ("bug-bee", "pansi", "the BEE insect demon with a little goblin face", 0.8, "flyer"),
          ("bug-dragonfly", "pansi", "the DRAGONFLY insect demon with a little goblin face", 0.8, "flyer"),
          ("bug-beetle", "pansi", "the flying BLISTER BEETLE insect demon (a beetle, NOT a bee: no stripes, no fur): rust-red hard wing cases with dark spots held open, thin membranous wings whirring beneath, a long segmented body and a little goblin face", 0.8, "flyer"),
          ("beetle", "pansi", "the heavy BEETLE DEMON with a thick glossy shell like armour", 1.6, "walker"),
          ("sister", "pansi", "a SPIDER SISTER, an eerie pale woman fully clothed in layered grey-violet silk robes with a spider-leg pattern, silk threads trailing from her sleeves", 1.8, "walker"),
          ("centipede", "pansi", "the HUNDRED-EYED DEMON LORD, a gaunt Taoist priest in a dark yellow robe whose sides open to show rows of glowing golden eyes and segmented centipede legs", 2.8, "boss")]
    attack = {"wolf": "it lunges and snaps its jaws", "corpse": "it hacks down with the broken sabre", "skeleton": "it claws and bites in a frenzy",
              "disguised": "it swings the basket and claws with a sudden demonic snarl", "lavaImp": "it punches down with molten fists, sparks flying",
              "fox": "it slashes quickly with its claws", "oxBrute": "it swings the club down in a huge overhead blow", "potThrower": "it hurls a lit clay fire pot to the lower right",
              "acolyte": "it lashes with the horsetail whisk", "spiderling": "it pounces and bites", "beetle": "it rams forward with its horned head",
              "sister": "it lashes out with streams of sticky silk from its sleeves", "ironFan": "she sweeps the giant palm-leaf fan in a wide arc, raising a gust",
              "bull": "he smashes the iron cudgel down", "whiteBull": "it lowers its huge horns and charges forward a step", "centipede": "the eyes along his sides blaze with golden light as he flings out his arms",
              "baigu1": "she lashes out with suddenly long bony fingers", "baigu2": "she strikes with her cane, her face flickering skull-like for an instant",
              "baigu3": "he whips the prayer beads like a flail", "baiguTrue": "she sweeps her bony arms and cold blue fire flares from her eyes"}
    dies = {"acolyte": "a puff of yellow smoke swallows it and it vanishes like a spent paper talisman, the whisk dropping and fading too", "baigu1": "her disguise bursts into a swirl of white mist and bone dust", "baigu2": "her disguise bursts into a swirl of white mist and bone dust",
            "baigu3": "his disguise bursts into a swirl of white mist and bone dust", "lavaImp": "it cracks apart and collapses into a glowing heap that cools to ash",
            "skeleton": "it falls apart into loose bones that crumble into pale dust", "corpse": "the armour clatters down empty and dust pours out",
            "spiderling": "it curls up and fades away", "whiteBull": "it crashes down and dissolves into black smoke"}
    for eid, lvl, text, h, kind in E:
        anims = []
        if kind == "flyer":
            anims = [("walk", FLY_FRONT.format(extra="menacing")), ("walk-back", FLY_BACK.format(extra="menacing")),
                     ("die", DIE.format(extra="it tumbles out of the air and bursts into feathers or fragments that fade"))]
        else:
            anims = [("walk", WALK_FRONT.format(extra="menacing")), ("walk-back", WALK_BACK.format(extra="menacing")),
                     ("attack", MELEE.format(extra=attack[eid])),
                     ("die", DIE.format(extra=dies.get(eid, "it staggers, collapses and fades into smoke")))]
        if eid == "bull":
            anims = anims[:3]  # at half health he becomes the white bull instead of dying
        m.append((eid, CASTS[lvl], text, h, anims))
    return m

EFFECTS = [
    ("fx-boom", 2.0, "a heavy staff-strike shockwave on the ground: a ring of dust and small stones bursting outward from the centre, then settling", "fast burst then fade to empty"),
    ("fx-sand", 1.6, "a patch of swirling quicksand on the ground, sandy ochre, slowly turning", "a seamless loop"),
    ("fx-splash", 1.4, "a burst of pale blue water droplets and spray from a water bolt hitting something", "fast burst then fade to empty"),
    ("fx-spark", 1.0, "a golden impact flash with a few streaks, from a staff hit", "very fast flash then fade to empty"),
    ("fx-coin", 0.5, "a single old round Chinese copper coin with a square hole, spinning", "a seamless spin loop"),
    ("fx-vase", 1.4, "Guanyin's small white jade vase with a slender green willow sprig in its mouth, floating in the air, crisply outlined, with NO halo, NO haze and NO clouds around it; everything else fully transparent",
     "frame by frame: 1 the vase fades in upright, centred in the upper half of the image; 2-3 a small bright golden-white light gathers at the vase's mouth and grows brighter; 4 the vase tilts and the willow sprig flicks; 5-6 a thick stream of glittering golden dew pours from the mouth straight down out of the bottom of the image; 7 the stream thins; 8 the vase fades away"),
    ("fx-lotus", 4.4, "a faint magic circle lying flat on the ground seen from about 45 degrees above: a large ellipse twice as wide as it is tall filling the image width, made of thin glowing pale-gold and jade-green lines in the shape of an open lotus flower with eight petals inside a double ring, with small dots of light; translucent and delicate; no text, no letters, no characters, no symbols; everything else fully transparent",
     "the circle draws itself in from the centre, glows softly and turns slowly, then fades to empty"),
    ("fx-ganlu", 2.6, "Guanyin's sweet dew falling from the sky: at the very TOP of the image, high in the air, a SMALL white jade vase with a slender green willow sprig (together no wider than a quarter of the image), crisply outlined with NO glow, NO haze and NO mist around it; below it, the whole height of the image is empty, fully transparent air that crisp, clearly outlined golden dew drops fall through; at the very BOTTOM, where they land, thin crisp rings of pale green-gold light on the ground. Everything that is not the vase, the sprig, a drop or a ring is fully transparent: no white background, no clouds, no fog, no soft light anywhere", "frame by frame: 1 the vase and sprig appear at the top; 2 the sprig flicks and the first drops leave it; 3-4 a shower of drops falls down through the middle of the image; 5 the drops reach the bottom and splash into rings of light; 6 the rings spread wide and glow; 7 the vase fades away and the rings fade; 8 empty"),
    ("fx-smoke", 1.2, "a small puff of white cloud-smoke, like a magic transformation puff", "puffs out then fades to empty"),
    ("fx-freeze", 2.6, "immobilising magic: a circle of golden light with faint golden characters-free rune lines (no text) rising from the ground", "flares up, holds, then fades to empty"),
    ("fx-wind", 3.0, "a great gust of wind from a magic palm-leaf fan, swirling streaks carrying sparks and embers sweeping across", "sweeps across then fades to empty"),
    ("fx-waterjet", 0.5, "a straight horizontal jet of clear pale-blue water shooting from the left edge to the right edge of the image, long and thin (about seven times as long as it is thick), centred vertically, with a few small droplets around it and slightly frothy at the right end; everything else fully transparent",
     "a seamless flowing loop: the water streams to the right"),
    ("fx-chant", 3.0, "a flat ring of soft golden Buddha light lying on the ground seen from about 45 degrees above, an ellipse twice as wide as it is tall filling the image width, with faint lotus-petal shapes of light along the ring and tiny golden motes rising from it; no text, no symbols, no characters; the middle of the ring and everything else fully transparent",
     "the ring flares up bright, pulses once, then fades to empty"),
    ("fx-web", 1.8, "a thick sticky white spider web wrapped around and over something, hanging strands", "a gentle seamless sway loop"),
    ("fx-goldlight", 3.0, "a blinding fan-shaped beam of golden light spreading forward to the lower right", "flares out then fades to empty"),
    ("fx-fire", 1.4, "a burning patch of flames on the ground, flickering orange and red", "a seamless flicker loop"),
    ("fx-vent", 1.6, "a jet of fire erupting straight up from a crack in the ground", "erupts, roars, then dies back to empty"),
]


def full():
    spec = []
    heights = {}
    for char, ref, text, h, anims in manifest():
        heights[char] = h
        for action, motion in anims:
            spec.append(job(f"{char}-{action}", motion, ref, text, "a"))
    for name, h, text, motion in EFFECTS:
        heights[name] = h
        spec.append(job(f"{name}-play", "The animation: " + motion + ".", None, text, "a", effect=True))
    picks_path = os.path.join(ROOT, "tools", "sprite_picks.json")
    picks = json.load(open(picks_path))
    picks["heights"].update(heights)
    with open(picks_path, "w") as f:
        json.dump(picks, f, indent=2, ensure_ascii=False)
    return spec


def main():
    modes = {"pilot": pilot, "full": full}
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    if which not in modes:
        raise SystemExit(__doc__)
    spec = modes[which]()
    out = os.path.join(ROOT, "tools", "specs", f"sprites_{which}.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(spec, f, indent=1, ensure_ascii=False)
    print(f"{len(spec)} jobs -> {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
