#!/usr/bin/env python3
"""P3 static art: build pads, spell and tower icons, boss portraits, UI parts.

    python3 tools/make_static_spec.py styles   -> tools/specs/static_styles.json  (style candidates: pads, spell icons)
    python3 tools/make_static_spec.py round2   -> tools/specs/static_round2.json  (pads for the other two levels, the redrawn dew icon)
    python3 tools/make_static_spec.py dew      -> tools/specs/static_dew.json     (dew icon A with the willow set in the vase mouth)
    python3 tools/make_static_spec.py round3   -> tools/specs/static_round3.json  (tower build icons in the spell-icon style, boss portrait styles)
    python3 tools/make_static_spec.py round4   -> tools/specs/static_round4.json  (Sha Seng icon with his tier-1 staff, a portrait per boss form)
    python3 tools/make_static_spec.py ui       -> tools/specs/static_ui.json      (UI part style candidates: panel, button, zen and gold icons)
    python3 tools/make_static_spec.py stat     -> tools/specs/static_stat.json    (the zen lamp and the coin without a frame, for the top bar)
    python3 tools/make_static_spec.py aim      -> tools/specs/static_aim.json     (the aiming ring of each ground-targeted spell, hollow, seen from above)
    python3 tools/make_static_spec.py call     -> tools/specs/static_call.json    (the call-the-next-wave icon by the demons' entrances, three ideas)
    python3 tools/make_static_spec.py rings    -> tools/specs/static_rings.json   (a tower's attack-range ring and the gold ring on a selected pad, three ideas each)
    python3 tools/make_static_spec.py vent     -> tools/specs/static_vent.json    (the fire vents in the Flaming Mountains road, three ideas)
    python3 tools/make_static_spec.py timer    -> tools/specs/static_timer.json   (painted textures for the call button's countdown ring, four ideas)
    python3 tools/make_static_spec.py camp     -> tools/specs/static_camp.json    (what stands on Bajie's platform while he is down on the road, four ideas)
    python3 tools/make_static_spec.py post     -> tools/specs/static_post.json    (the picked banner, camp-banner_a, redrawn humbler for tiers 1 and 2)
    python3 tools/make_static_spec.py bossbar  -> tools/specs/static_bossbar.json (painted boss health bars, four ideas)
    python3 tools/make_static_spec.py brush    -> tools/specs/static_brush.json   (the dry ink brush stroke behind the game's name, four ideas)
    python3 tools/make_static_spec.py status   -> tools/specs/static_status.json  (marks on a demon: in disguise, slowed by water, slowed by the chant)

Candidates land in art-src/static/<name>_<letter>.png. Every design is our own; no prompt names or imitates an existing work.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_concept_spec import EDIT, NEVER, ROOT  # noqa: E402

STYLE = "concept/06-key-baigu.png"
TIERS = "concept/01-team-tiers.png"
FAN = "art-src/static/ref-fan.png"

PAINT = ("Drawn exactly in the painting style of the FIRST reference image (a finished level of the same game): hand-inked gongbi cel, "
         "confident tapered ink outlines, flat opaque mineral-pigment colours with one crisp shadow tone, warm light from the upper left.")


def still(name, letter, prompt, refs, size):
    return {"name": f"{name}_{letter}", "endpoint": EDIT, "out": f"art-src/static/{name}_{letter}.png",
            "input": {"prompt": prompt + NEVER, "image_urls": ["@" + r for r in refs], "image_size": size,
                      "background": "transparent", "output_format": "png", "quality": "high", "num_images": 1}}


# ---------------------------------------------------------------- pads: one empty build pad for White Tiger Ridge, four styles
PAD = ("An empty round platform where a hero will stand in a tower-defence game, seen from about 45 degrees above like the platforms in the "
       "SECOND reference image, so its round top looks like a wide ellipse. Nothing stands on it. It is alone, centred, filling most of the image "
       "width, on a fully transparent background: no ground around it, no cast shadow beyond its own base, no scenery. " + PAINT + " The platform: ")
PADS = {
    "a": "a low, thick disc of weathered grey stone with rough chipped edges and a few cracks, like the simplest platform in the second reference",
    "b": "a round pale stone dais, its side carved with a band of auspicious cloud scrolls, a thin inlaid gold ring around the edge of its flat top",
    "c": "a low round platform of white marble with a short carved balustrade of small round-topped posts around its rim, an opening at the front",
    "d": "a flat round stone slab half sunk in dusty earth, edged with a ring of small rocks and a few tufts of dry grass, a faint carved lotus "
         "outline worn into the middle of its top",
}

# ---------------------------------------------------------------- spell icons: the five spells on one sheet, four styles
SPELLS = ("1 Guanyin's sweet dew: a small white jade vase with a willow sprig, pouring a stream of glittering golden dew; "
          "2 monkey-hair clones: a single glowing golden hair blown off a palm, bursting into a puff of white cloud with three tiny golden monkey silhouettes leaping out; "
          "3 the immobilising spell: a hand making a two-finger pointing gesture inside a ring of golden binding light; "
          "4 the magic plantain-leaf fan exactly as in the SECOND reference image (one broad deep-green leaf with golden veins and an orange-red rim, a red handle with a jade ring and a gold tassel), with a small white whirlwind beside it; "
          "5 the monk's chant: two hands pressed together in prayer holding a string of wooden prayer beads, a soft golden lotus halo behind them")
ICONS = ("Five square game ability icons side by side in one row, evenly spaced with a clear gap between them, all the same size and in exactly the same "
         "style, each a self-contained emblem readable at a small size, on a fully transparent background. " + PAINT + " The style of every icon: {style}. "
         "From left to right the five icons show: " + SPELLS + ".")
ICON_STYLES = {
    "a": "a round medallion: the picture painted inside a circular rim of aged bronze with small gold studs, a dark ink-blue background inside the rim",
    "b": "a small square painting on aged rice paper with slightly rounded corners and a thin dark ink border, the picture in rich mineral colours, like an album leaf",
    "c": "a bold brush-and-ink emblem: the picture drawn in confident black ink strokes with only one or two accent colours, on a pale cream round paper disc with a soft torn edge",
    "d": "a carved plaque: the picture in colour on a pale jade-green octagonal tablet with a gold rim and a faint inner bevel",
}


def styles():
    spec = [still("pad-baigu", k, PAD + t, [STYLE, TIERS], {"width": 1024, "height": 768}) for k, t in PADS.items()]
    spec += [still("icons-spells", k, ICONS.format(style=t), [STYLE, FAN], {"width": 2304, "height": 768}) for k, t in ICON_STYLES.items()]
    return spec


# ---------------------------------------------------------------- round 2: pad A for the other levels, the dew icon redrawn
PAD_A = "art-src/static/pad-baigu_a.png"
LEVEL_PAD = ("The FIRST reference image is the finished build platform of one level. Repaint the very same platform for another level, shown in the "
             "SECOND reference image: keep its shape, proportions, thickness, camera angle, the cloud-scroll carvings round its side, its chips and "
             "cracks and the inlaid gold ring on its top exactly as they are, change only the stone and its weathering. Nothing stands on it. It is "
             "alone, centred, at the same size as in the first reference, on a fully transparent background: no ground around it, no cast shadow "
             "beyond its own base, no scenery. " + PAINT + " The stone: ")
LEVEL_PADS = {
    ("pad-huoyan", "a", "concept/07-key-huoyan.png"):
        "the same pale stone as the first reference, only warmed to a sandy ochre, its base and the lower carvings blackened with soot and a "
        "dusting of red volcanic grit in the cracks; its top stays light so it stands out on dark ground",
    ("pad-huoyan", "b", "concept/07-key-huoyan.png"):
        "dark reddish-brown scorched volcanic rock, soot-stained, with a few thin cracks glowing with orange embers near its base; its top is a "
        "little lighter, dusty and heat-bleached, so it still stands out on dark ground",
    ("pad-pansi", "a", "concept/08-key-pansi.png"):
        "the same pale stone as the first reference, only cooled to a soft blue-grey, small patches of dark green moss in the carvings and along "
        "the base; its top stays light so it stands out on dark ground",
    ("pad-pansi", "b", "concept/08-key-pansi.png"):
        "damp grey-green cave stone with thick patches of dark moss on its side and base and a few thin strands of white spider silk draped over "
        "its rim; its top is a little lighter so it still stands out on dark ground",
}
DEW = ("The FIRST reference image is one round game ability icon. Repaint it keeping its frame exactly: the same circular rim of aged bronze with "
       "small gold studs at the same places, the same dark ink-blue background inside the rim, the same size and position. Replace only the "
       "picture inside with the vase and willow from the SECOND reference image: a small pale celadon vase with a rounded body, a short neck and "
       "a cloud motif, tilted so its mouth points down to the right, pouring a stream of glittering golden dew that splashes into a small pool "
       "with droplets; a long slender willow sprig rises from the vase mouth and arches over, its narrow green leaves hanging down. " + PAINT +
       " One single icon, centred, on a fully transparent background outside the rim, readable at a small size.")


def round2():
    spec = [still(name, k, LEVEL_PAD + t, [PAD_A, key], {"width": 1024, "height": 768}) for (name, k, key), t in LEVEL_PADS.items()]
    spec += [still("icon-dew", k, DEW, ["art-src/static/ref-icon-a1.png", "art-src/static/ref-icon-b1.png"], {"width": 1024, "height": 1024})
             for k in "ab"]
    return spec


WILLOW = ("Repaint this round game ability icon keeping everything exactly as it is (the bronze rim with gold studs, the dark ink-blue "
          "background, the celadon vase, its angle and the golden dew pouring from it) except the willow sprig. Now the willow sprig is set "
          "inside the vase, the way a willow sprig stands in a holy water vase: the lower end of its stem goes into the vase mouth and is held "
          "in the neck, and from there it rises up out of the mouth and arches over, its narrow green leaves hanging down. Nothing of the willow "
          "lies outside or behind the vase body. The golden dew still pours out of the same mouth, flowing past the base of the stem. " + PAINT +
          " One single icon, centred, on a fully transparent background outside the rim, readable at a small size.")


def dew():
    return [still("icon-dew2", k, WILLOW, ["art-src/static/icon-dew_a.png"], {"width": 1024, "height": 1024}) for k in "ab"]


# ---------------------------------------------------------------- round 3: tower build icons (spell-icon style A), boss portrait styles
ICON_A = "art-src/static/icons-spells_a.png"
HEROES = ("1 the monkey hero: golden-brown fur, a gold headband, a tiger-skin kilt, an iron staff with gold bands at both ends; "
          "2 the pig-faced monk: a round pink pig face with big ears, a black monk's robe with a yellow sash, a nine-tooth iron rake; "
          "3 the tall bearded monk: dark skin, a red-brown beard, a necklace of large prayer beads, a staff with a crescent blade and a spade at its ends; "
          "4 the white dragon horse: a pure white horse with a flowing white mane and a red saddle cloth")
TOWER = ("Four round game icons side by side in one row, evenly spaced with a clear gap between them, all the same size, on a fully "
         "transparent background, drawn in exactly the style of the FIRST reference image: the same round medallion with the same aged "
         "bronze rim and small gold studs and the same dark ink-blue background inside the rim, the same painting style. " + PAINT +
         " Each icon shows one of the four heroes exactly as designed in the LEFT column (first tier) of the SECOND reference image, {how}. "
         "From left to right: " + HEROES + ".")
TOWER_HOW = {
    "a": "as a head-and-shoulders portrait turned three quarters towards the viewer, the face large and clear, the weapon's tip showing beside the shoulder (for the horse, its head and neck)",
    "b": "as a small full figure in a lively fighting stance with the weapon, filling the circle (for the horse, rearing up)",
    "c": "as the hero's signature weapon alone, large and diagonal across the circle, with a small swirl of auspicious cloud (for the horse, a glowing white pearl wrapped in a curling white mane)",
}
BOSS = ("A portrait for a boss health bar in a tower-defence game: the White Bone Lady demon in her true form, exactly as the large figure at "
        "the bottom right of the SECOND reference image: a pale skeletal woman's face with hollow cheeks and glowing pale-blue eyes, an ornate "
        "gold-and-jade headdress, long black hair, tattered flowing white robes. A head-and-shoulders portrait turned three quarters, menacing, "
        "readable at a small size. Matching the round ability icons in the THIRD reference image. " + PAINT + " The portrait: {style}. "
        "Alone, centred, on a fully transparent background.")
BOSS_STYLES = {
    "a": "inside the same round medallion as the third reference (aged bronze rim with small gold studs), but with a deep crimson-black background inside the rim",
    "b": "inside a heavier round frame of dark blackened bronze whose rim is cast as curling flames and small horn-like spikes, a cinnabar-red background inside",
    "c": "a small upright hanging-scroll painting: the portrait on aged silk inside a dark brocade mounting with a thin gold edge, wooden rollers at top and bottom",
    "d": "no frame: the bust dissolves at its edges and bottom into swirling dark ink-wash smoke with a cold blue glow, like a ghost rising out of ink",
}


def round3():
    spec = [still("icons-towers", k, TOWER.format(how=t), [ICON_A, TIERS], {"width": 2304, "height": 768}) for k, t in TOWER_HOW.items()]
    spec += [still("boss-baigu", k, BOSS.format(style=t), [STYLE, "concept/03-cast-baigu.png", ICON_A],
                   {"width": 768 if k == "c" else 1024, "height": 1024}) for k, t in BOSS_STYLES.items()]
    return spec


# ---------------------------------------------------------------- round 4: Sha Seng's staff fixed, the other boss forms in portrait style A
SHA = ("Repaint this round game icon (FIRST reference) keeping everything exactly as it is (the bronze rim with gold studs, the dark "
       "ink-blue background, the bearded monk's face, pose, skull necklace and robe, the painting style) except the staff he holds. His staff "
       "must be the one in the SECOND reference image: a dark wooden pole topped with an ornate round golden head set with red and blue gems, "
       "a red ribbon tied below the head. No crescent blade, no spade. " + PAINT + " One single icon, centred, on a fully transparent "
       "background outside the rim, readable at a small size.")
PORTRAIT = ("The FIRST reference image is a boss portrait for a tower-defence game. Paint another boss portrait for the same set: keep its frame "
            "exactly (the same circular rim of aged bronze with small gold studs at the same places), the same deep crimson-black background "
            "inside the rim, the same size, the same head-and-shoulders composition turned three quarters, the same painting style. " + PAINT +
            " The portrait now shows {who}, exactly as designed in the SECOND reference image (the same face, hair, headwear, colours and "
            "clothes). Readable at a small size. One single portrait, centred, on a fully transparent background outside the rim.")
FORMS = {
    "baigu1": ("concept/03-cast-baigu.png", "the White Bone Lady disguised as a young village girl: a sweet smiling round face, black hair in a bun "
               "with a small white flower and a red ribbon, a mauve jacket with a cream apron, a basket of greens on her arm"),
    "baigu2": ("concept/03-cast-baigu.png", "the White Bone Lady disguised as a hunched old woman: a pale wrinkled face with a sly toothy grin and "
               "pale eyes, wild grey hair in a loose bun, ragged purple robes, both hands on a gnarled wooden cane"),
    "baigu3": ("concept/03-cast-baigu.png", "the White Bone Lady disguised as a stooped old man: a pale wrinkled face, a long thin white beard, a "
               "pointed brown cloth hat, a ragged blue-grey robe, a string of brown prayer beads in his hands"),
    "ironFan": ("concept/04-cast-huoyan.png", "the Iron Fan Princess: a proud, stern, beautiful woman with an ornate gold headdress and a red "
                "flower, black hair, rich orange-red silk robes with flowing ribbons, her giant green plantain-leaf fan held over her shoulder"),
    "bull": ("concept/04-cast-huoyan.png", "the Bull Demon King: a bull-headed giant with huge curved horns capped in gold, fierce glaring eyes, "
             "heavy dark iron armour trimmed with gold and a gold lion-face pauldron, a red cape, the end of his spiked iron club over his shoulder"),
    "whiteBull": ("concept/04-cast-huoyan.png", "the Bull Demon King transformed into a huge white bull: a snarling white bull's head with massive "
                  "gold-capped curved horns, glaring amber eyes, steam snorting from its nostrils, a shaggy white mane, a red and gold harness"),
    "centipede": ("concept/05-cast-pansi.png", "the Hundred-Eyed Demon Lord: a gaunt, sinister old sage with a long narrow face, a thin white "
                  "beard, a tall black official's cap with yellow streamers, an ochre-gold robe whose open front shows rows of glowing golden "
                  "eyes, long clawed hands raised"),
}


def round4():
    spec = [still("icon-shaseng", k, SHA, ["art-src/static/ref-tower-shaseng.png", "art-src/static/ref-shaseng-t1.png"],
                  {"width": 1024, "height": 1024}) for k in "ab"]
    spec += [still(f"boss-{form}", "a", PORTRAIT.format(who=who), ["art-src/static/boss-baigu_a.png", f"art-src/static/ref-sprite-{form}.png", cast],
                   {"width": 1024, "height": 1024}) for form, (cast, who) in FORMS.items()]
    return spec


# ---------------------------------------------------------------- UI parts: one sheet per style
UI = ("A set of user-interface parts for a Chinese-mythology tower-defence game, laid out on one sheet on a fully transparent background, "
      "every part in one consistent style: {style}. " + PAINT + " Left half of the sheet: one long empty horizontal panel, about four times as "
      "wide as it is tall, for a top bar or a button: ornate ends and corners, and a plain, evenly textured middle that can be stretched. "
      "Right half, side by side with clear gaps: one small empty square button in the same style; an icon for the hero's calm of mind: a "
      "small lotus-shaped oil lamp with a warm golden flame; an icon for money: a round golden coin with a square hole in the middle and a "
      "plain raised rim. The parts sit in the same visual family as the round ability icons in the SECOND reference image.")
UI_STYLES = {
    "a": "paper scroll: aged cream rice paper mounted like a horizontal hand scroll, dark wooden rollers with small gold caps at the left and right ends, a thin ink-line border",
    "b": "wooden plaque: dark brown lacquered wood with carved cloud-scroll corners and a thin inlaid gold edge",
    "c": "bronze frame: a dark ink-blue panel inside a narrow aged-bronze frame with small gold studs at the corners, like the rims of the round icons",
    "d": "cinnabar lacquer: a deep red lacquered panel with a fine gold-line fret border, like a temple placard",
}


def ui():
    return [still("ui", k, UI.format(style=t), [STYLE, ICON_A], {"width": 2304, "height": 768}) for k, t in UI_STYLES.items()]


STAT = ("Two small game interface icons side by side with a wide clear gap between them, on a fully transparent background, each a bare "
        "object with no frame, no disc, no background shape behind it, readable at a very small size, drawn like the lamp and the coin in "
        "the FIRST reference image but without their round frames. " + PAINT + " Left: a small lotus-shaped oil lamp, pale pink lotus "
        "petals around a gold cup on a short gold foot, a warm golden flame with a soft glow. Right: a round golden coin with a square hole "
        "in the middle and a plain raised rim, seen face on, slightly worn.")


def stat():
    return [still("ui-stat", k, STAT, ["art-src/static/ui_a.png"], {"width": 1536, "height": 768}) for k in "ab"]


# ---------------------------------------------------------------- aiming rings: one per ground-targeted spell, hollow, from directly above
FX_GROUND = "art-src/static/ref-fx-ground.png"
AIM = ("A targeting ring for a spell in a tower-defence game: the circle the player moves over the ground to choose where the spell "
       "lands. Seen from DIRECTLY ABOVE, so it is a perfect circle (not an ellipse), centred in the square image, its outer edge almost "
       "touching the image edges. Only a ring: a band about one eighth of the radius wide; everything inside the band (the whole middle) and "
       "everything outside it is fully transparent, so the ground and the demons inside it show through. Painted as a glowing spell effect of "
       "the same game, in exactly the style of the SECOND reference image (its lotus disc, golden seal and lotus-petal halo): soft "
       "hand-painted light, fine gold ink line work, pale luminous colours that read clearly over a dark night map, with the light and "
       "painting style of the FIRST reference image. Evenly balanced all the way round, no front or back. The ring: {motif}")
AIMS = {
    "ganlu": "Guanyin's sweet dew: a slender green willow branch with small narrow leaves bent round into a circle, glittering drops of "
             "golden-white dew strung along it like pearls, a faint white-jade glow along the band",
    "clones": "the monkey-hair clones: golden monkey hairs swirling round in a circle like curling wisps of flame, with three small puffs of "
              "white cloud spaced evenly around it, a warm golden glow along the band",
    "freeze": "the immobilising spell: golden binding light, two thin concentric gold circles with a band of abstract talisman scrollwork "
              "between them (geometric cloud-and-thunder patterns only, no writing of any kind), four small golden knots at the quarters, a "
              "pale gold glow along the band",
}


def aim():
    return [still(f"aim-{sid}", k, AIM.format(motif=m), [STYLE, FX_GROUND], {"width": 1024, "height": 1024})
            for sid, m in AIMS.items() for k in "abc"]


# the willow ring did not match Guanyin's dew on the ground: round two takes the lotus of its own effect
LOTUS = ("Guanyin's sweet dew, matching the spell's own ground effect, the FIRST effect in the SECOND reference image (the pale white-jade "
         "lotus disc with fine gold outlines): a ring of pale white-jade lotus petals with fine gold outlines, laid flat round the circle and "
         "opening outwards like a lotus in bloom seen from above, small glittering drops of golden-white dew between the petals, a soft "
         "white-jade glow along the band")


def lotus():
    return [still("aim-lotus", k, AIM.format(motif=LOTUS), [STYLE, FX_GROUND], {"width": 1024, "height": 1024}) for k in "abc"]


# ---------------------------------------------------------------- call icon: by each entrance, click to bring the next wave on early
CALL = ("A small clickable game icon that stands on the map beside the cave mouth the demons come out of, in a Chinese-mythology "
        "tower-defence game: clicking it brings the next wave of demons on early. It must read at a glance as 'the demons are coming, "
        "start them now', at a small size (about 60 pixels across), with a bold clear silhouette. Alone, centred, filling most of the "
        "square image, on a fully transparent background: no ground under it, no scenery. " + PAINT + " The icon: {idea}")
CALLS = {
    "gong": "a round bronze gong hanging from a small dark wooden frame with up-curled ends, a padded red-wrapped beater leaning against "
            "it, the gong face glinting with warm light, a faint ring of sound ripples round it",
    "token": "a round medallion exactly like the icons in the THIRD reference image (the same aged bronze rim with small gold studs), with "
             "a snarling horned demon mask with glowing eyes painted inside it on a deep crimson-black ground",
    "banner": "a small black war banner with a cinnabar-red cloud-pattern border and a red flame-shaped tail, on a short dark pole with a "
              "gilded spear tip, planted upright, snapping in the wind",
}


def call():
    return [still(f"call-{cid}", k, CALL.format(idea=idea), [STYLE] + ([ICON_A] if cid == "token" else []), {"width": 1024, "height": 1024})
            for cid, idea in CALLS.items() for k in "ab"]


# ---------------------------------------------------------------- tap hint: a hand tapping the call banner before a level's first wave
TAP = ("A tap hint for a touch-screen game: a hand pointing with its index finger, the finger aimed up and to the left at about 45 degrees "
       "(the fingertip at the top-left, the wrist at the bottom-right), as if about to tap a button just above and to the left of it. The "
       "other fingers are curled in; only the hand and the start of the sleeve, nothing else. Alone, filling most of the square image, on a "
       "fully transparent background. It must read at a glance at a small size (about 50 pixels across) over a dark night map: a bold clear "
       "silhouette, a thin dark ink outline and a soft pale glow round it. " + PAINT + " The hand: {idea}")
TAPS = {
    "a": "a plain pale hand with a clean simple shape, like the pointing hand of a game tutorial, with a cuff of plain white cloth",
    "b": "a pale hand coming out of the wide saffron-and-red sleeve of a Buddhist monk's robe",
    "c": "a hand of warm translucent golden light, like a Buddha's hand made of glow, with fine gold ink outlines",
}


def tap():
    return [still("tap", k, TAP.format(idea=idea), [STYLE], {"width": 1024, "height": 1024}) for k, idea in TAPS.items()]


# ---------------------------------------------------------------- range and selection rings: in the aiming rings' style, quieter
RING = ("A ring drawn on the ground in a tower-defence game: {role}. Seen from DIRECTLY ABOVE, so it is a perfect circle (not an ellipse), "
        "centred in the square image, its outer edge almost touching the image edges. Only a thin ring: a band about one twelfth of the "
        "radius wide; everything inside the band (the whole middle) and everything outside it is fully transparent. Painted in exactly the "
        "style of the SECOND reference image (its lotus disc, golden seal and lotus-petal halo): soft hand-painted light, fine ink line work, "
        "with the light and painting style of the FIRST reference image. Evenly balanced all the way round, no front or back. The ring: {motif}")
RANGE_ROLE = ("how far a hero can reach, shown while the player picks a hero. It must stay quiet and delicate so it never competes with the "
              "heroes or the spell rings: pale silver-white, translucent, thin")
RANGES = {
    "a": "a dotted circle made of small auspicious cloud scrolls drawn in fine pale silver-white lines, evenly spaced with a clear gap "
         "between each, like a dashed line",
    "b": "two hairline concentric circles of pale silver-white light with a narrow band of fine repeating fret (key) pattern between them",
    "c": "a single soft brush stroke of pale white light round the circle, with eight small lotus-petal marks pointing outwards at even "
         "intervals round it",
}
SELECT_ROLE = ("the mark round the selected hero's round stone platform: it lies on the platform's flat top, so the hero stands in the "
               "middle of it. Warm glowing gold, clear but not heavy")
SELECTS = {
    "a": "a narrow band of fine golden fret (key) pattern between two thin gold lines, softly glowing",
    "b": "a ring of small golden lotus petals laid flat round the circle, opening outwards, with a thin gold line along their inner edge",
    "c": "two thin gold lines with four golden ruyi cloud-heads at the quarters, a warm golden glow along the band",
}


def rings():
    spec = [still("ring-range", k, RING.format(role=RANGE_ROLE, motif=m), [STYLE, FX_GROUND], {"width": 1024, "height": 1024}) for k, m in RANGES.items()]
    spec += [still("ring-select", k, RING.format(role=SELECT_ROLE, motif=m), [STYLE, FX_GROUND], {"width": 1024, "height": 1024}) for k, m in SELECTS.items()]
    return spec


# ---------------------------------------------------------------- fire vents: lie in the Flaming Mountains road; the fan puts them out
HUOYAN = "concept/07-key-huoyan.png"
ROAD = "art-src/static/ref-huoyan-road.png"
VENT = ("A fire vent in the road of the volcanic level of a tower-defence game, the spot that bursts into a column of flame every few "
        "seconds. It will be laid over the pale cracked stone-flag road of the SECOND reference image (a crop of the real level map), so "
        "it must match that road's stone, colours and painting exactly. Seen from about 45 degrees above like the SECOND reference, so its "
        "round shape looks like a wide ellipse, about one and a half times as wide as it is tall. Alone, centred, filling most of the image "
        "width, on a fully transparent background: only the vent and the scorched stone right round it, whose outer edge breaks up into "
        "a few loose blackened flag fragments and soot so it blends into the road; no other road, no scenery, no flames standing up out "
        "of it (the eruption is drawn separately). " + PAINT + " The vent: {idea}")
VENTS = {
    "a": "the stone flags split open in a jagged star-shaped fissure, molten orange-red lava glowing deep in the cracks, the broken flag "
         "edges round the cracks scorched black and glowing faintly at their rims, a few embers on the stone",
    "b": "a small round crater of charred black volcanic rock rising a little above the road, a pool of molten lava inside under a thin "
         "dark crust cracked into glowing plates, a faint heat haze",
    "c": "a round hole burnt down through the road, its rim of broken flags blackened, a dark pit glowing orange-red at the bottom with "
         "small flickering tongues of flame low inside it, a few sparks",
}


def vent():
    return [still("vent", k, VENT.format(idea=idea), [HUOYAN, ROAD], {"width": 1024, "height": 768}) for k, idea in VENTS.items()]


# ---------------------------------------------------------------- countdown ring: a painted band the game reveals as the time runs down
TIMER = ("A narrow painted ring for a small round countdown dial in a game interface: the game shows part of it as time runs down and "
         "dims the rest. Seen face-on, a perfect circle centred in the square image, its outer edge almost touching the image edges; "
         "only the ring, a band about one sixth of the radius wide; the whole middle and everything outside the band are fully "
         "transparent. It is shown very small (about 90 pixels across), so it needs a bold, even, rich texture all the way round rather "
         "than fine detail, and must stay readable over a dark night map. " + PAINT + " Evenly balanced all the way round, no start or "
         "end, no front or back. The ring: {idea}")
TIMERS = {
    "a": "a coil of temple incense bent into a perfect circle: a smooth dark red-brown incense stick with a fine powdery texture and "
         "faint gold flecks, no ember, no smoke",
    "b": "a band of gilded bronze cast with a row of embossed auspicious cloud scrolls, warm gold highlights and dark bronze "
         "recesses, like the rim of a temple bell",
    "c": "a single confident stroke of gold ink brushed round the circle, dry-brush streaks and fibrous edges, rich gold with a "
         "deeper amber where the ink pooled",
    "d": "a ring of small stylised flames in cinnabar red and gold, the curling cloud-like flames of temple paintings, all leaning "
         "the same way round the circle",
}


def timer():
    return [still("timer", k, TIMER.format(idea=idea), [STYLE, FX_GROUND], {"width": 1024, "height": 1024}) for k, idea in TIMERS.items()]


# ---------------------------------------------------------------- Bajie's platform: he fights down on the road, so it needs its own piece
CAMP = ("The marker that stands on the round stone platform of a hero in a tower-defence game while the hero himself is down on the "
        "road fighting: it belongs to Zhu Bajie, the pig-headed former Marshal Tianpeng of the Heavenly River navy, whose looks are in the "
        "SECOND reference image (second row; the third one holds his marshal's banner: deep blue silk with white cloud-and-wave patterns "
        "and red-orange streamers). It must read at a glance, at a small size, as 'this is Bajie's post, his soldiers muster here'. Seen "
        "from about 45 degrees above like the platforms in the second reference. Alone, centred, standing on nothing: no platform, no "
        "ground, no cast shadow beyond its own foot, on a fully transparent background; its foot is small (about a third of the image "
        "width) so it fits on the middle of the platform the game draws under it. " + PAINT + " The marker: {idea}")
CAMPS = {
    "banner": "Marshal Tianpeng's banner: a tall dark wooden pole with a gilded spear tip, planted in a small round iron-bound stone "
              "socket, flying a long vertical banner of deep blue silk with a white cloud-and-wave pattern and a gold-trimmed edge, red-orange "
              "streamers and a tassel blowing in the wind",
    "rack": "a sturdy wooden weapon rack: Bajie's nine-toothed iron rake standing in it with two spears of his soldiers, a small round "
            "bronze shield with a wave pattern leaning against its foot, and a small deep blue pennant with a white wave pattern on top",
    "tent": "a small round army tent of deep blue cloth with a white cloud-and-wave valance, its door flap tied open, a gilded finial on "
            "its peak flying a small red-orange pennant",
    "drum": "a round war drum with a red body and brass studs on a low wooden stand, two drumsticks resting on it, and beside it a short "
            "pole flying a deep blue banner with a white cloud-and-wave pattern and red-orange streamers",
}


def camp():
    return [still(f"camp-{cid}", k, CAMP.format(idea=idea), [STYLE, TIERS], {"width": 1024, "height": 1024})
            for cid, idea in CAMPS.items() for k in "ab"]


# ---------------------------------------------------------------- Bajie's banner per tier: the picked one is tier 3, the others step down
BANNER = "art-src/static/camp-banner_a.png"
POST = ("The FIRST reference image is the marshal's banner that stands on Zhu Bajie's platform in a tower-defence game once he is fully "
        "upgraded. Draw the version that stands there at an earlier level, to match how Bajie himself looks then (the SECOND reference "
        "image, second row, left to right: plain monk's robe; his old battered armour; full armour). Keep the same kind of object, the "
        "same camera angle, the same deep blue silk with a white cloud-and-wave pattern and red-orange accents, so the three read as one "
        "banner growing grander; change only what the level says. Alone, centred, standing on nothing, on a fully transparent background, "
        "no shadow beyond its own foot, its foot small and at the bottom like the first reference. " + PAINT + " This level: {idea}")
POSTS = {
    "1": "the humblest: a plain dark wooden pole with a simple iron spear tip, planted in a rough grey stone, flying a short, plain, "
         "slightly faded deep blue cloth pennant with a single white wave stripe along its lower edge and no gold, one red ribbon; "
         "noticeably shorter and simpler than the first reference",
    "2": "a soldier's banner: a dark wooden pole bound with iron bands and an iron spear tip, planted in a stone socket bound with iron, "
         "flying a blue silk banner with the white cloud-and-wave pattern, its edge worn and a little frayed, plain dark trim instead of "
         "gold, two red-orange streamers; a little shorter and plainer than the first reference",
}


def post():
    return [still(f"post-{n}", k, POST.format(idea=idea), [BANNER, TIERS], {"width": 1024, "height": 1024}) for n, idea in POSTS.items() for k in "ab"]


# ---------------------------------------------------------------- the boss's health bar under its name at the top of the screen
BOSSBAR = ("A long, thin painted health bar for the boss of a level in a Chinese-mythology tower-defence game, seen face-on, lying level "
           "across the middle of the wide image and filling almost its whole width, about one tenth as tall as it is long. It shows FULL "
           "health: the channel inside the frame is filled from end to end. The fill must look clearly different from the frame (the game "
           "empties it from the right as the boss is hurt), and it must keep the same texture all along its length. It sits at the top of "
           "the screen next to a round portrait of the boss, over a dark night map, and is shown small (about 520 by 40 pixels), so it "
           "needs bold clear shapes and rich even texture rather than fine detail. It should belong with the interface parts in the "
           "SECOND reference image (paper scrolls on dark wooden rollers with gold caps, cloud corners, ink borders). " + PAINT + " Only "
           "the bar: everything around it fully transparent, no shadow beyond its own edges, no text, no numbers, no portrait, no icons. "
           "The bar: {idea}")
BOSSBARS = {
    "a": "a thin scroll: a slim channel framed in dark ink lines, held between two small dark wooden rollers with gold end caps like the "
         "second reference; the fill is glossy cinnabar-red lacquer with a faint darker cloud pattern",
    "b": "a slim frame of gilded bronze cast with a row of small embossed cloud scrolls, each end finished with a curling cloud-shaped "
         "bronze finial; the fill is deep crimson with a soft lighter band along its top edge",
    "c": "a single bold stroke of cinnabar-red ink brushed from left to right, dry-brush streaks and fibrous edges, laid inside a thin "
         "frame of dark ink lines with small ink-blot ends",
    "d": "a dark wrought-iron frame with a small curved demon horn at each end and wisps of purple-black demon smoke curling round "
         "it; the fill is blood-red with a dim ember glow and darker veins",
}


def bossbar():
    return [still("bossbar", k, BOSSBAR.format(idea=idea), [STYLE, "art-src/static/ui_a.png"], {"width": 2304, "height": 768}) for k, idea in BOSSBARS.items()]


BRUSH = ("One single horizontal stroke of black Chinese ink made with a big brush on rice paper, seen flat, lying across the middle of "
         "the wide image and filling almost its whole width, about a quarter as tall as it is long. It is the backdrop for a game's name "
         "written over it in cream letters (left out here), on the title screen of a Chinese-mythology game whose night painting is the "
         "reference image, so it must be dark and solid enough in its middle for light writing to read on it. Real ink and real brush "
         "hairs: the ink is deep warm black, denser where the brush pressed and greyer where it ran dry, and where the brush ran dry the "
         "stroke breaks into fine parallel bristle streaks with paper showing between them (flying white). Only the ink: no paper, no "
         "texture or colour around it; everything that is not ink is fully transparent, and the gaps of the flying white are transparent "
         "too. No other marks, no frame. The stroke: {idea}")
BRUSHES = {
    "a": "starts heavy and wet at the left with a rounded pressed head, runs level and full, and thins at the right into a long dry tail "
         "of separate bristle streaks",
    "b": "broad and flat all along, its top and bottom edges ragged and frayed by dry bristles, with a few small ink spatters off both ends",
    "c": "rises gently to the right, pressed hard into a squarish head at the left, and flicks off at the right end, splitting into "
         "fanned bristle streaks",
    "d": "dense and solid in its middle, its edges bleeding a little into the paper in soft grey halos, with flying-white streaks breaking "
         "through its upper edge and a dry ragged tail at the right",
}


def brush():
    return [still("brush", k, BRUSH.format(idea=idea), ["concept/09-title.png"], {"width": 2304, "height": 768}) for k, idea in BRUSHES.items()]


# ---------------------------------------------------------------- status marks on a demon: each its own look, none a plain ring
# in disguise (demon qi: cold, eerie, rising), slowed by the White Dragon Horse (water at its feet), slowed by Tang's chant (holy gold)
STATUS = ("A small effect a tower-defence game draws on a demon to show {role}. The demons are small on screen (about a tenth of the "
          "screen tall), so it must read at a tiny size: a simple, bold shape with a clear silhouette and few details. Alone on a fully "
          "transparent background: no demon, no ground, no scenery. Painted as a spell effect of the same game, in exactly the style of "
          "the SECOND reference image (its glowing ground effects): soft hand-painted light and fine ink line work, with the light and "
          "painting style of the FIRST reference image. The effect: {idea}")
ABOVE = ("seen from DIRECTLY ABOVE, so it is a perfect circle (not an ellipse) centred in the square image, its outer edge almost "
         "touching the image edges, the whole middle fully transparent")
DISGUISE_ROLE = ("that it is a demon in disguise: it looks like a harmless villager, and only the Monkey King's fiery golden eyes can see "
                 "through it. The effect must feel cold, eerie and demonic, in cold blue-black and bone-white, never warm and never gold")
WATER_ROLE = ("that the White Dragon Horse's water has slowed it: wet, heavy, dragged down. Clear cool water blues and white foam, plainly "
              "water and nothing like the eerie blue-black smoke of demon qi")
CHANT_ROLE = "that the Tang monk's holy chant has slowed it: gentle, holy, calming. Warm pale gold light"
DISGUISES = {
    "a": "a single wisp of demon qi rising: a narrow column of dark blue-black smoke with a pale bone-white edge, curling and twisting "
         "upward and thinning to a point at its top, eerie and slow; it stands upright in the middle of the image, tall and narrow, about "
         "a quarter as wide as it is tall",
    "b": "the demon's true shape as its shadow on the ground: a flat, soft-edged, translucent blue-black silhouette of a hunched skeletal "
         "demon with small horns and a long bony arm reaching forward with hooked claws, lying flat on the ground as a shadow seen from "
         "about 45 degrees above, so it is squashed low and wide; only the flat shadow, nothing standing up, filling most of the image width",
    "c": "one ghostly will-o'-the-wisp: a small floating fox-fire flame of cold pale blue light with a white core and a short flickering "
         "tail curling up behind it, softly glowing, two or three faint sparks; it fills only the middle third of the image",
    "d": "a ghostly apparition of the demon's true face: a translucent bone-white skull-like demon face with hollow eye sockets glowing "
         "cold blue, two small horns and bared fangs, its edges dissolving into wisps of blue-black smoke, eerie and see-through; it fills "
         "the middle half of the image",
}
WATERS = {
    "a": "ripples on water: three thin concentric rings of ripples in clear water, soft ink-wash lines in pale aqua-blue and white, each "
         "ring broken and uneven like real ripples, with tiny white glints; " + ABOVE + " between and outside the rings as well",
    "b": "dripping water: five or six clear blue water drops of different sizes falling in a loose vertical line, and a small "
         "crown-shaped splash with flying droplets at the bottom, seen from the side; all in a narrow upright strip in the middle of the image",
    "c": "a ribbon of swirling water: a thin band of clear flowing blue water with white foam crests coiling round in a circle like a "
         "tiny whirlpool current, its two ends tapering as they overlap; " + ABOVE,
    "d": "a small shallow puddle of clear blue water with a soft white rim of foam and a few small ripples and glints in it, an "
         "irregular rounded shape, seen from about 45 degrees above so it is a wide flat ellipse about twice as wide as it is tall, "
         "filling most of the image width",
}
CHANTS = {
    "a": "a lotus of holy light: a softly glowing, translucent pale gold lotus in full bloom, its layered petals open wide and outlined "
         "in fine gold ink, seen from about 45 degrees above so the flower is a wide low shape filling most of the image width, a faint "
         "golden glow round it",
    "b": "motes of holy light: five small softly glowing pale gold lotus blossoms of light, each with a white-hot centre and a soft halo, "
         "evenly spaced round a circle with nothing joining them; " + ABOVE,
    "c": "a ring of holy prayer beads: a circle of about eighteen round translucent pale gold beads strung on a fine thread of golden "
         "light, one slightly larger bead with a small golden tassel, softly glowing; " + ABOVE,
}


def status():
    groups = [("tell-disguise", DISGUISE_ROLE, DISGUISES), ("slow-water", WATER_ROLE, WATERS), ("slow-chant", CHANT_ROLE, CHANTS)]
    return [still(name, k, STATUS.format(role=role, idea=idea), [STYLE, FX_GROUND], {"width": 1024, "height": 1024})
            for name, role, ideas in groups for k, idea in ideas.items()]


def main():
    modes = {"styles": styles, "round2": round2, "dew": dew, "round3": round3, "round4": round4, "ui": ui, "stat": stat, "aim": aim, "lotus": lotus, "call": call, "tap": tap, "rings": rings, "vent": vent, "timer": timer, "camp": camp, "post": post, "bossbar": bossbar, "brush": brush, "status": status}
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    if which not in modes:
        raise SystemExit(__doc__)
    spec = modes[which]()
    out = os.path.join(ROOT, "tools", "specs", f"static_{which}.json")
    with open(out, "w") as f:
        json.dump(spec, f, indent=1, ensure_ascii=False)
    print(f"{len(spec)} jobs -> {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
