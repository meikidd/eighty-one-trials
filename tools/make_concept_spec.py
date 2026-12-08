#!/usr/bin/env python3
"""P1 concept art: the style anchors every later generation is made against.

    python3 tools/make_concept_spec.py round1   -> tools/specs/concept_r1.json
    python3 tools/make_concept_spec.py round2   -> tools/specs/concept_r2.json   (needs concept/06-key-baigu.png and concept/01-team-tiers-r1.png)
    python3 tools/make_concept_spec.py style3   -> tools/specs/concept_s3.json   (flat-illustration style test, readability-first)
    python3 tools/make_concept_spec.py style4   -> tools/specs/concept_s4.json   (round 1's ink painting with the readability rules)
    python3 tools/make_concept_spec.py decor    -> tools/specs/concept_s4d.json  (light ground decor painted over the picked key frame)
    python3 tools/make_concept_spec.py dense    -> tools/specs/concept_dense.json (denser themed decor on all three level key frames)

Round 1 and styles 3 and 4 explored the look with no references (team sheet 01, White Tiger Ridge key frame 06).
Round 1's team sheet A is kept as concept/01-team-tiers-r1.png for the heroes' designs. The pick is style 4 (round 1's ink painting plus the readability rules), key frame D,
with a light ground-decor pass. Round 2 draws the remaining sheets in that look, 3 candidates each.
Candidates land in art-src/concept/<sheet>_<a|b|c|d>.png.

Every character here is our own design, drawn from the novel's descriptions; no prompt names or imitates any
existing film, series, animation or game.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T2I = "openai/gpt-image-2.6/sunburst/text-to-image"
EDIT = "openai/gpt-image-2.6/sunburst/edit"
WIDE = {"width": 2560, "height": 1440}
LETTERS = "abcd"

NEVER = (" Absolutely no text, letters, captions, labels, numbers, seal stamps, signatures or watermarks anywhere in the image. "
         "Not a 3D render, not glossy, not vector or flat-design clip art, no neon or oversaturated colours.")

CEL = ("Drawn as hand-inked animation cels in the manner of traditional Chinese gongbi painting: confident tapered ink outlines in warm ink-black, "
       "flat opaque mineral-pigment colours (azurite blue, malachite green, cinnabar red, ochre, gamboge yellow, lead white) with one crisp shadow tone, "
       "a warm key light from the upper left and a cool blue-grey shadow side, the feel of a lovingly hand-drawn animated feature film.")

SCROLL = ("Painted like a Chinese silk-scroll landscape made into the background of a hand-drawn animated feature film: soft ink-wash gradations, "
          "layered drifting mist, mineral blue-green on the rocks, fine dry-brush texture, visible silk grain. The characters on it are hand-inked cels "
          "with crisp ink outlines and flat mineral colours, clearly drawn by hand.")

NIGHT = ("It is night. Light is the star: warm fire and lamplight throw soft pools of amber light, and everything the light does not reach falls into "
         "deep blue-grey shadow with a faint cold moonlit ambient, so every road, rock and creature still reads clearly. Dark and atmospheric, never murky.")

# --------------------------------------------------------------------------------------------- the heroes
WUKONG = ("SUN WUKONG the Monkey King, a lean agile monkey with golden-brown fur, a heart-shaped pale face, fiery golden eyes and a thin golden fillet "
          "around his head. Tier I: a scrappy young stone monkey in a tiger-skin kilt, barefoot, gripping a plain black iron staff. "
          "Tier II: the handsome Monkey King in a short chain-mail shirt, a cinnabar-red cape and a tiger-skin kilt, twirling a gold-capped iron staff. "
          "Tier III: the Great Sage Equal to Heaven in gleaming golden scale armour, a phoenix-wing golden cap with two very long sweeping pheasant plumes, "
          "red cloud-stepping boots, holding a long gold-banded staff, proud and heroic")
BAJIE = ("ZHU BAJIE, a big round jolly pig-headed monk with huge floppy ears, a long snout, a broad belly and small clever eyes. "
         "Tier I: a dusty black monk's robe, a nine-toothed iron rake over his shoulder. "
         "Tier II: an old dented heavenly breastplate strapped on over the robe, the rake held ready. "
         "Tier III: the full armour of Marshal Tianpeng of the Heavenly River, blue-and-silver plates with wave patterns, a marshal's flag on his back, "
         "rake raised")
SHASENG = ("SHA WUJING, a tall broad solemn monk with a bald head, a bushy dark-red beard, deep-set eyes and a necklace of nine small carved skulls. "
           "Tier I: a plain ochre monk's robe and a long jewelled demon-subduing staff. "
           "Tier II: the old armour of the Curtain-Raising General over the robe, the staff wrapped with cloth. "
           "Tier III: full ornate general's armour, the staff now topped with a gleaming crescent-moon blade")
DRAGON = ("the WHITE DRAGON HORSE. Tier I: a noble white horse with a silver saddle, a red bridle hung with small bells, a flowing white mane. "
          "Tier II: half horse, half dragon: small branching antlers, pearly scales on the legs and neck, a mane that flows like water. "
          "Tier III: a full white Chinese dragon, long and serpentine, coiled around its platform on swirling clouds, whiskers and pearly scales, "
          "pale blue water-light in its eyes")
PLATFORMS = ("Each hero stands on a round platform that also upgrades with the tier: tier I a rough grey stone dais carved with auspicious clouds, "
             "tier II a carved white-marble dais with a low railing, tier III a golden lotus dais with soft light rising from it.")

TEAM = ("A character model sheet for a tower defense game based on Journey to the West: four rows, one per hero, each row showing the same hero "
        "at three upgrade tiers from left to right, all at the same scale, in a three-quarter top-down view from about 30 degrees above. "
        f"Row 1: {WUKONG}. Row 2: {BAJIE}. Row 3: {SHASENG}. Row 4: {DRAGON}. {PLATFORMS} "
        "Every figure is clearly separated with generous space around it, on a plain warm aged-paper background with no scenery. "
        "Characterful, appealing, expressive faces, strong readable silhouettes. " + CEL + NEVER)

# --------------------------------------------------------------------------------------------- the support cast
SUPPORT = ("A character model sheet for the same tower defense game, the supporting cast, all at the same scale, three-quarter view from about 30 degrees above, "
           "each figure clearly separated on a plain warm aged-paper background with no scenery: "
           "TANG SANZANG the gentle young monk in a cinnabar-and-gold kasaya and a five-lobed Vairocana crown, shown three times: meditating serenely on a "
           "prayer mat beside a small oil lamp; startled, eyes wide, half rising; and bound with rope, wailing. "
           "GUANYIN, serene and compassionate, in flowing white robes, standing on a small cloud, holding a willow sprig and a slender white porcelain vase. "
           "A HEAVENLY RIVER MARINE, a stout soldier in blue lacquered armour with wave patterns, a round shield and a trident. "
           "Three tiny CLONE MONKEYS made from Wukong's hairs, golden and mischievous, with little sticks. "
           "A fierce golden-brown HAWK with spread wings. " + CEL + NEVER)

# --------------------------------------------------------------------------------------------- the demons
CREEPY = ("The demons are menacing but charming in a storybook way, never gory: readable shapes, small glowing eyes, characterful faces.")
CASTS = {
    "03-cast-baigu": ("the demons of WHITE TIGER RIDGE (the White Bone Demon): a SKELETON IMP, small and rattly in rags, some carrying a smoking torch; "
                      "a lean grey MOUNTAIN WOLF DEMON running on all fours with a ragged mane; an ARMOURED CORPSE GENERAL, huge, in rusted lamellar armour "
                      "with a broken sabre; a BONE CROW, a skeletal black crow with tattered wings in flight; a DISGUISED DEMON that looks like a humble "
                      "village woman with a basket, only a faint bluish pallor and a too-wide smile betraying it. And the boss, the WHITE BONE LADY, "
                      "shown in four forms side by side: a pretty young village girl carrying a basket, a frail old woman with a cane, an old man with prayer "
                      "beads, and her true form, a tall elegant skeletal demon queen in long tattered white silks with cold blue fire in her eye sockets"),
    "04-cast-huoyan": ("the demons of the FLAMING MOUNTAINS: a squat LAVA IMP of cracked black rock with molten orange seams; a sly FOX DEMON in a red "
                       "jacket running fast, bushy tail; a hulking OX-HEADED BRUTE in iron armour with a club; a FIRE CROW trailing sparks, in flight; a FIRE-POT THROWER, a wiry imp in a scorched leather apron with a sling bag of small clay pots, one lit pot raised to throw; "
                       "PRINCESS IRON FAN, proud and fierce, in rich red-and-gold robes holding a huge palm-leaf fan; and the boss, the BULL DEMON KING, "
                       "shown twice: as a towering bull-horned warlord in black-and-gold armour with an iron cudgel, and as a gigantic charging white bull"),
    "05-cast-pansi": ("the demons of SILK-WEB CAVE: a YELLOW FLOWER TEMPLE ACOLYTE, a small sallow novice Taoist with a sly face, a topknot, a mustard-yellow robe and a horsetail whisk, one of them carrying a paper lantern; a swarm of small round SPIDERLINGS; a SPIDER SISTER, an eerie pale woman fully clothed in layered grey-violet "
                      "silk robes with a spider-leg pattern, long silk threads trailing from her sleeves; three INSECT DEMONS in flight (a bee, a dragonfly "
                      "and a blister beetle, each with a little goblin face); a heavy BEETLE DEMON with a thick glossy shell like armour; and the boss, the "
                      "HUNDRED-EYED DEMON LORD, a gaunt Taoist priest in a dark yellow robe whose sides open to show rows of glowing golden eyes and "
                      "segmented centipede legs"),
}


# --------------------------------------------------------------------------------------------- the levels
DIORAMA = ("A key frame of the game being played, seen from about 30 degrees above with the ground foreshortened, like a living hand-painted miniature. "
           "A winding road runs from where the demons come in to TANG SANZANG meditating on a small stone terrace under a warm lamp at the far end. "
           "Beside the road are round raised stone build platforms; three of them hold heroes (the Monkey King striking with his staff, the pig-headed "
           "monk with his rake, the white dragon horse breathing a cold blue water bolt), the rest are empty. A column of demons marches along the road. "
           "No interface, no health bars.")
KEYS = {
    "06-key-baigu": ("The level is WHITE TIGER RIDGE: a desolate late-autumn mountain ridge, dead twisted trees, grave mounds and scattered white bones, "
                     "a dark cave mouth where skeleton imps pour out, a crumbling stone path, low mist in the hollows under a cold moon. Palette: bone white "
                     "and cool blue-grey, with the warm amber of torches and of Tang Sanzang's lamp as the only warmth."),
    "07-key-huoyan": ("The level is the FLAMING MOUNTAINS: red volcanic slopes, rivers of glowing lava, charred trees, cracked black basalt, heat shimmer "
                      "and drifting grey-green smoke; lava imps and ox-headed brutes march on the road and fire crows fly overhead. Palette: scorched black "
                      "and cinnabar red, with molten orange light."),
    "08-key-pansi": ("The level is SILK-WEB CAVE: a vast grotto hung with huge silver spider webs, a steaming hot spring, glowing moss and fireflies, "
                     "twisted roots; spiderlings and spider sisters crawl along the road and insect demons fly overhead. Palette: deep green and violet, "
                     "with pale yellow-green firefly light and warm lamp light."),
}


def key_prompt(text, first):
    ref = ("" if first else "Using the FIRST reference image (the heroes' model sheet) for the characters' design and drawing style, and the SECOND "
           "(another level of the same game) for the painting technique, amount of detail and camera angle, but NOT its setting or colours: ")
    return ref + DIORAMA + " " + text + " " + SCROLL + " " + NIGHT + NEVER


TITLE = ("Using the FIRST reference image (a finished level) for the painting style and the SECOND only for the heroes' designs: the title screen art of the game, with no text. "
         "Night on a high cliff above a sea of moonlit clouds. TANG SANZANG meditates under a single warm lamp at the centre; around him stand his four "
         "protectors, the Monkey King on a rock with his staff, the pig-headed monk, the bearded monk with his staff and the white dragon horse, lit by "
         "the lamp. In the dark mist below, dozens of small glowing demon eyes. A large calm empty area of night sky across the upper third for the title. "
         + SCROLL + " " + NIGHT + NEVER)


# --------------------------------------------------------------------------------------------- style 3: flat illustration
# Round 1's painterly look read as clutter: road, pads, heroes and demons had the same value, saturation and detail.
# This style test bakes the readability rules into the prompt.
FLAT = ("Modern Chinese-style flat illustration for a mobile strategy game: bold clean dark outlines of even weight, flat colour fills with at most "
        "one hard-edged shadow tone, a limited harmonious palette, simple confident graphic shapes, minimal texture. Not painterly: no ink-wash "
        "gradients, no paper or silk grain, no brush texture, no photorealism.")

READABLE = ("Designed first of all for gameplay readability, so the game can be read at a glance on a phone. "
            "The camera looks down from about 45 degrees above. The ground is simple, flat-shaded, low in detail and low in contrast. "
            "THE ROAD is one wide, smooth, continuous path winding in a clear S from a dark cave mouth at the lower left to Tang Sanzang's lit terrace at "
            "the upper right; it is the brightest and plainest band in the whole image, with a crisp clean edge against the ground. "
            "Exactly EIGHT BUILD PLATFORMS sit on open ground beside the road: identical round raised stone discs with a bright gold rim, never "
            "covered by anything. THREE of them hold heroes, the most saturated things in the image, in warm gold and cinnabar with a thin light rim: "
            "the Monkey King striking with his staff, the pig-headed monk swinging his rake, the white dragon horse breathing a cold blue water bolt. "
            "THE DEMONS are a short, tidy, evenly spaced column of about eight on the road, in cool violet and sickly green with small glowing eyes, "
            "each one a clear separate silhouette. TANG SANZANG meditates on a small stone terrace under a warm lamp at the road's end. "
            "Scenery is sparse, small and pushed to the edges of the frame; it never overlaps the road or the platforms. Large calm areas. "
            "It is night: a soft moonlit blue ambient over everything, warm pools of lamp and torch light, clear value separation between road, "
            "ground, platforms and characters. No interface, no health bars.")

BAIGU_FLAT = ("The level is WHITE TIGER RIDGE: a bleak late-autumn mountain ridge, a cave mouth carved like a snarling white tiger's head, a few "
              "dead twisted trees, grave mounds and scattered white bones at the edges, a cold moon. Palette: muted blue-grey ground, a pale bone-white "
              "road, warm amber lamp and torch light.")

TEAM_FLAT = ("A character model sheet for a tower defense game based on Journey to the West: four rows, one per hero, each row showing the same hero "
             "at three upgrade tiers from left to right, all at the same scale, seen from about 45 degrees above. "
             f"Row 1: {WUKONG}. Row 2: {BAJIE}. Row 3: {SHASENG}. Row 4: {DRAGON}. {PLATFORMS} "
             "Strong, simple, instantly readable silhouettes, appealing expressive faces, warm saturated hero colours. Every figure clearly separated "
             "with generous space, on a plain flat light-grey background with no scenery. " + FLAT + NEVER)


def style3():
    spec = []
    for c in LETTERS:
        spec.append(job(f"06-key-baigu-s3_{c}", T2I, READABLE + " " + BAIGU_FLAT + " " + FLAT + NEVER))
    for c in LETTERS[:2]:
        spec.append(job(f"01-team-tiers-s3_{c}", T2I, TEAM_FLAT))
    return spec


# --------------------------------------------------------------------------------------------- style 4: readable ink painting
# Round 1's Chinese-painting look, with the three readability rules: a quiet background, characters that pop, a higher camera.
INK_QUIET = ("Painted in the manner of a Chinese silk-scroll landscape made into the background of a hand-drawn animated feature film, but RESTRAINED: "
             "the playing ground is large calm areas of soft, smooth, low-contrast ink wash with very little texture, like quiet empty space in a scroll "
             "painting; mineral blue-green, fine dry-brush detail, mist and silk grain appear only at the edges of the frame, around the border. "
             "The characters are hand-inked gongbi cels: confident tapered ink outlines and flat opaque mineral-pigment colours, clearly drawn by hand.")

READABLE_INK = ("Designed first of all for gameplay readability, so the game reads at a glance on a phone, as three clear layers: a quiet ground, a bright "
                "road with its platforms, and vivid characters on top. The camera looks down from about 45 degrees above. "
                "THE ROAD is one wide, smooth, continuous path of pale worn flagstones winding in a clear S from a dark cave mouth at the lower left to "
                "Tang Sanzang's lit terrace at the upper right; it is the lightest and plainest band in the whole picture, with a crisp clean edge against "
                "the darker ground, and nothing grows over it. "
                "Exactly EIGHT BUILD PLATFORMS sit on open ground beside the road: identical round raised stone discs with a pale carved rim and a thin "
                "gold inlay, never covered by anything. THREE of them hold heroes, the most saturated things in the picture, in warm gold and cinnabar "
                "with a thin warm rim of lamplight along their outlines: the Monkey King striking with his staff, the pig-headed monk swinging his rake, "
                "the white dragon horse breathing a cold blue water bolt. "
                "THE DEMONS are a short, tidy, evenly spaced column of about eight on the road, in cool violet and sickly green with small glowing eyes, "
                "each one a clear separate silhouette against the pale road. TANG SANZANG meditates on a small stone terrace under a warm lamp at the "
                "road's end. Tall things (trees, rocks, gravestones, the moon) stay small and at the edges of the frame and never overlap the road, the "
                "platforms or the characters. "
                "It is night: a soft moonlit blue ambient over everything, warm pools of lamp and torch light, and clear value separation between ground, "
                "road, platforms and characters. No interface, no health bars.")

BAIGU_INK = ("The level is WHITE TIGER RIDGE: a bleak late-autumn mountain ridge, a cave mouth carved like a snarling white tiger's head, a few dead "
             "twisted trees, grave mounds and scattered white bones at the edges, distant misty peaks along the top border, a cold moon. Palette: muted "
             "blue-grey ink-wash ground, a pale bone-white road, warm amber lamp and torch light.")


def style4():
    return [job(f"06-key-baigu-s4_{c}", T2I, READABLE_INK + " " + BAIGU_INK + " " + INK_QUIET + NEVER) for c in LETTERS]


def job(name, endpoint, prompt, refs=None):
    inp = {"prompt": prompt, "image_size": WIDE, "background": "opaque", "output_format": "png", "quality": "high"}
    if refs:
        inp["image_urls"] = refs
    return {"name": name, "endpoint": endpoint, "out": f"art-src/concept/{name}.png", "input": inp}


def round1():
    spec = []
    for c in LETTERS:
        spec.append(job(f"01-team-tiers_{c}", T2I, TEAM))
        spec.append(job(f"06-key-baigu_{c}", T2I, key_prompt(KEYS["06-key-baigu"], True)))
    return spec


# --------------------------------------------------------------------------------------------- picked look: decor and round 2
# The pick is style 4, candidate D. Its open ground read a little bare, so a light pass of ground decor is painted over it.
KEY_PICK = "art-src/concept/06-key-baigu-s4_d.png"
ANCHOR = "concept/06-key-baigu.png"  # the decorated key frame, once picked
TEAM_R1 = "concept/01-team-tiers-r1.png"  # round 1 team sheet A: character designs only (it is drawn at 30 degrees)

DECOR = ("Keep this exact picture: the same composition, road, build platforms, characters, cave, terrace, lighting, palette and camera, unchanged. "
         "Only enrich the open ground between the road and the platforms with a few small, subtle decorative details: tufts of dry autumn grass "
         "and a few tiny pale wild flowers, two or three small shallow marshy puddles with reeds that catch a little moonlight, one fallen dead log, a "
         "couple of half-buried bones and a skull, a scatter of fallen red leaves. Keep them SPARSE (about a dozen small accents across the whole "
         "picture), small, low in contrast and slightly desaturated, painted in the same soft ink wash, so the ground feels lived-in without drawing "
         "the eye. Nothing on the road or the platforms, nothing touching the characters, and the road stays the lightest, plainest band." + NEVER)


def decor():
    return [job(f"06-key-baigu-s4d_{c}", EDIT, DECOR, ["@" + KEY_PICK]) for c in LETTERS[:3]]


# Second decor pass, denser and themed per level, painted over each level's picked key frame.
DENSE = ("Keep this exact picture: the same composition, road, build platforms, characters, terrace, lighting, palette and camera, unchanged. "
         "The open ground between the road and the platforms still feels too empty: fill it with MORE small themed details, spread evenly across "
         "all the open ground, about thirty small accents in all: {items}. Each one is small (smaller than a build platform), painted in the same "
         "soft ink wash, and a little lower in contrast than the characters, so the ground feels rich and alive but the eye still goes first to "
         "the road, the platforms and the characters. Nothing on the road or the platforms, nothing touching the characters, and the road stays "
         "the lightest, plainest band." + NEVER)
DENSE_ITEMS = {
    "06-key-baigu": ("art-src/concept/06-key-baigu-s4d_a.png",
                     "clumps of dry autumn grass and reeds, small pale wild flowers, a few more small marshy puddles catching moonlight, small grave "
                     "mounds with leaning stone markers, half-buried bones, skulls and ribcages, a broken cart wheel, fallen dead branches, drifts of red "
                     "and ochre fallen leaves, a few wisps of low ground mist"),
    "07-key-huoyan": ("art-src/concept/07-key-huoyan_b.png",
                      "small flickering flames licking up from cracks in the ground, little pools and thin glowing rivulets of molten lava, small fire "
                      "vents puffing smoke, scorched black boulders with glowing seams, charred stumps, drifting embers and sparks, patches of cinders "
                      "and ash"),
    "08-key-pansi": ("art-src/concept/08-key-pansi_a.png",
                     "many small spiders crawling on the ground and on rocks, little webs strung between stones and roots, silk-wrapped cocoons, "
                     "clusters of softly glowing mushrooms, tiny fireflies, small steaming pools, mossy roots, wisps of silk drifting in the air"),
}


def dense():
    return [job(f"{name}-dense_{c}", EDIT, DENSE.format(items=items), ["@" + src])
            for name, (src, items) in DENSE_ITEMS.items() for c in LETTERS[:3]]


def readable_level(entrance, terrace, road, demons, decor_text):
    return ("A key frame of the game being played. Designed first of all for gameplay readability, so the game reads at a glance on a phone, "
            "as three clear layers: a quiet ground, a bright road with its platforms, and vivid characters on top. The camera looks down from about "
            f"45 degrees above. THE ROAD is one wide, smooth, continuous path of {road} winding in a clear S from {entrance} at the lower left to "
            f"{terrace} at the upper right, where TANG SANZANG meditates under a warm lamp; it is the lightest and plainest band in the whole "
            "picture, with a crisp clean edge against the darker ground, and nothing grows over it. Exactly EIGHT BUILD PLATFORMS sit on open ground "
            "beside the road: identical round raised stone discs with a pale carved rim and a thin gold inlay, never covered by anything. THREE of "
            "them hold heroes, the most saturated things in the picture, in warm gold and cinnabar with a thin warm rim of lamplight along their "
            "outlines: the Monkey King striking with his staff, the pig-headed monk swinging his rake, the white dragon horse breathing a cold blue "
            f"water bolt. THE DEMONS are a short, tidy, evenly spaced column of about eight on the road, {demons}, with small glowing eyes, each one a "
            "clear separate silhouette against the pale road. Tall things stay small and at the edges of the frame and never overlap the road, the "
            f"platforms or the characters. On the open ground, a few small subtle details, sparse and low in contrast: {decor_text}. "
            "Night: a soft moonlit ambient over everything, warm pools of lamp light, clear value separation between ground, road, platforms and "
            "characters. No interface, no health bars.")


LEVELS_INK = {
    "07-key-huoyan": readable_level(
        "a glowing crack in a cliff of black basalt", "a small scorched stone terrace", "pale ash-grey flagstones",
        "lava imps of black rock with orange seams, sly fox demons and ox-headed brutes, with two fire crows flying above",
        "charred stumps, small cooling lava cracks, scattered cinders, dry burnt grass") + (
        " The level is the FLAMING MOUNTAINS: red volcanic slopes along the borders, a river of glowing lava along one edge, heat shimmer and "
        "drifting grey-green smoke at the edges. Palette: scorched dark red-brown ground in calm wash, a pale ash-grey road, molten orange light."),
    "08-key-pansi": readable_level(
        "a dark grotto mouth veiled in spider silk", "a small mossy stone terrace", "pale silvery flagstones",
        "small spiderlings, pale spider sisters in grey-violet silk robes and a heavy beetle demon, with two insect demons flying above",
        "a few glowing mushrooms, small silk threads between stones, tiny fireflies, a steaming little pool") + (
        " The level is SILK-WEB CAVE: a vast grotto whose walls along the borders are hung with huge silver webs, twisted roots and a steaming hot "
        "spring at the edges. Palette: deep green and violet ground in calm wash, a pale silvery road, pale yellow-green firefly light."),
}

STYLE_REF = ("Using the FIRST reference image (a finished level of the same game) for the painting technique, line quality, colouring, amount of "
             "detail and the 45-degree camera")
DESIGN_REF = " and the SECOND (an earlier model sheet) only for the heroes' character designs"
PAPER = " Each figure clearly separated with generous space, on a plain warm aged-paper background with no scenery."

TEAM_INK = (STYLE_REF + DESIGN_REF + ": a character model sheet for a tower defense game based on Journey to the West, four rows, one per hero, "
            "each row showing the same hero at three upgrade tiers from left to right, all at the same scale, seen from about 45 degrees above. "
            f"Row 1: {WUKONG}. Row 2: {BAJIE}. Row 3: {SHASENG}. Row 4: {DRAGON}. {PLATFORMS} Strong, simple, instantly readable silhouettes, "
            "warm saturated hero colours, appealing expressive faces." + PAPER + " " + CEL + NEVER)


def round2():
    for p in (ANCHOR, TEAM_R1):
        if not os.path.exists(os.path.join(ROOT, p)):
            raise SystemExit(f"{p} missing: copy the picked image there first")
    both = ["@" + ANCHOR, "@" + TEAM_R1]
    spec = []
    for c in LETTERS[:3]:
        spec.append(job(f"01-team-tiers-ink_{c}", EDIT, TEAM_INK, both))
        spec.append(job(f"02-support_{c}", EDIT, STYLE_REF + DESIGN_REF + ": " + SUPPORT.replace("about 30 degrees", "about 45 degrees"), both))
        for name, desc in CASTS.items():
            spec.append(job(f"{name}_{c}", EDIT, STYLE_REF + ", draw a model sheet of " + desc + ". All at the same scale with the boss noticeably "
                            "larger, seen from about 45 degrees above." + PAPER + " " + CREEPY + " " + CEL + NEVER, ["@" + ANCHOR]))
        for name, text in LEVELS_INK.items():
            spec.append(job(f"{name}_{c}", EDIT, STYLE_REF + ", but NOT its setting or colours: " + text + " " + INK_QUIET + NEVER, ["@" + ANCHOR]))
        spec.append(job(f"09-title_{c}", EDIT, TITLE, both))
    return spec


def casts2():
    """Recast 04 and 05 after each level got the same five regular enemy roles (P1, round 2 follow-up)."""
    spec = []
    for c in LETTERS[:3]:
        for name in ("04-cast-huoyan", "05-cast-pansi"):
            spec.append(job(f"{name}-v2_{c}", EDIT, STYLE_REF + ", draw a model sheet of " + CASTS[name] + ". All at the same scale with the boss "
                            "noticeably larger, seen from about 45 degrees above." + PAPER + " " + CREEPY + " " + CEL + NEVER, ["@" + ANCHOR]))
    return spec


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    rounds = {"round1": ("r1", round1), "round2": ("r2", round2), "style3": ("s3", style3), "style4": ("s4", style4), "decor": ("s4d", decor), "dense": ("dense", dense), "casts2": ("casts2", casts2)}
    if which not in rounds:
        raise SystemExit(__doc__)
    tag, make = rounds[which]
    spec = make()
    out = os.path.join(ROOT, "tools", "specs", f"concept_{tag}.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(spec, f, indent=1, ensure_ascii=False)
    print(f"{len(spec)} jobs -> {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
