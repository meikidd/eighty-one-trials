#!/usr/bin/env python3
"""Pack the sprite GIFs into the texture sheets the game loads.

    python3 tools/pack.py        -> public/assets/sprites-<n>.webp + src/data/atlas.json

Every `art-src/sprites/<char>-<action>_<letter>.gif` (or `.webp`: animations cut from videos by
tools/video_sprite.py, with full alpha) is an animation. The candidate used is the letter in
tools/sprite_picks.json "picks" (default "a"; "skip" leaves it out).

Each character is scaled so its reference pose (idle, else walk, else its first action) stands `heights[char]` metres
tall, at SCALE atlas pixels per map pixel (128 map px per metre). The model draws the character at a different size in
each GIF, so every other animation is rescaled until its first frame has the same body size (square root of the opaque
pixel count, which a swinging weapon barely changes) as the reference pose's first frame, within BODY_CLAMP (not for
video cuts, letter v, whose first frame is a ready pose copied from a GIF at an arbitrary size, so the ratio is exact).
Animations listed in "mirror" are flipped horizontally (all art faces right). Frames share one box per animation (so they stay aligned) with the anchor at
the feet of the first frame, then each frame is trimmed to its own opaque pixels and shelf-packed, tallest first,
into up to 8 lossy WebP sheets of SHEET x SHEET.

Still images join as one-frame animations: each level's build pad (`pad-<level>`, the art named in
tools/static_picks.json "pads", in art-src/static/), scaled so its top face is "pad_width" metres across, anchored at
the centre of that top face, with `top` = the top face's two radii; and each ground-targeted spell's aiming ring
(`aim-<spell>`, "aims"), painted from straight above, trimmed to the ring and "aim_size" atlas px across, anchored at its
centre, with `tint` = its mean colour made a richer gold (saturation at least TINT_SAT; #rrggbb, what the game washes the
inside with, which in the ring's own pale colour would not show on the pale road); the game squashes it onto the ground.
The other flat rings (`ring-<name>`, "rings": a tower's attack range, the ring on a selected pad) are packed the same
way at "ring_sizes"[name] px, without a tint. The marks the game draws on a demon (`mark-<name>`, "marks": the ghost fire
that circles a disguised demon, the puddle at the feet of one the White Dragon Horse has slowed, the gold lotus under one
the chant has slowed) are trimmed to their opaque box, "mark_sizes"[name] px on their long side, anchored at their
centre; the game sizes them in metres. A mark in "mark_tints" ([r, g, b, share]) is dyed that colour by multiplying,
that share of the way (the chant's pale lotus would vanish on the pale cream roads otherwise). Each level's fire vent (`vent-<level>`, "vents", painted at the map's
45 degrees) is "vent_width" metres across, anchored at its centre, and made to sit in the road rather than on it: the
painted stone round the pit fades out over "vent_fade" (inner and outer, as a share of its half-width and
half-height) along a ragged edge ("vent_wobble"), its colour is pulled to the road's own (sampled from the level map
round the vents) the further out it is, and the stone at the pit's lip is charred darker ("vent_char");
`vent-<level>-out` is the same picture put out: its glowing lava and flames turned to dark ash, the pit greyed.
Bajie's platform keeps his banner while he fights on the road, grander each tier (`bajie-<n>-post`, "posts" in tier
order): "post_heights"[n-1] metres tall, anchored like the characters at its foot (the middle of its lowest tenth, its
lowest pixel). It waves in the wind ("post_wave"): a wave runs out along the cloth and ribbons from the pole, each column
moved up or down by it, more the further from the pole (the pole, its finial and its base stay still), and lit brighter
on its crests; "frames" frames make one loop.

atlas.json: { scale, sheets: [{image, width, height}], anims: { name: { fps, w, h, ax, ay,
frames: [[sheet, x, y, w, h, ox, oy]], hit?, mouth?, top?, tint? } } }, where mouth (from "mouth" in the picks file, source px of
the hit frame) is where a spat projectile leaves, in the box; hit (attacks: the towers', and Bajie's, his soldiers' and the
clones' on the road; from "hit_anim" or else "hit" in the picks file) is the frame
in which the blow lands, and w/h/ax/ay are the animation box and its anchor and (ox, oy)
places a trimmed frame inside that box, all in atlas pixels.
"""
import colorsys
import glob
import json
import os
import re

import numpy as np
from PIL import Image, ImageSequence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PPU = 128
SCALE = 0.6
SHEET = 2048
MAX_SHEETS = 8
FX_DENSITY = 0.5
BODY_CLAMP = (0.75, 1.33)
PAD = 2
TINT_SAT = 0.6
ALPHA_MIN = 24  # GIF edges are 1-bit; ignore stray specks below this when measuring
ACTIONS = ["attack-back", "walk-back", "idle", "attack", "walk", "die", "meditate", "startled", "play"]
REF_ORDER = ["idle", "walk", "meditate", "play", "attack", "die", "startled", "walk-back", "attack-back"]


def waving(im, pole, wind):
    """Bajie's banner `im` (its pole at column `pole`) waving in `wind` (see the docstring): its frames, each `m` pixels
    taller than it above and below, and `m`."""
    a = np.asarray(im).astype(float)
    a[..., :3] *= a[..., 3:4] / 255  # premultiplied, so the edges blend clean
    h, w = a.shape[:2]
    x0 = pole + 0.04 * w  # the cloth is tied on just right of the pole
    xs = np.arange(w)
    d = np.clip((xs - x0) / (w - x0), 0, 1)
    m = int(np.ceil(wind["amp"] * h)) + 2
    ys = np.arange(h + 2 * m)[:, None]

    def rows(yi):
        v = a[np.clip(yi, 0, h - 1), xs[None, :]]
        v[(yi < 0) | (yi >= h)] = 0
        return v

    frames = []
    for f in range(wind["frames"]):
        phase = 2 * np.pi * ((xs - x0) / (wind["wave"] * (w - x0)) - f / wind["frames"])
        sy = ys - m - (wind["amp"] * h * d ** 1.3 * np.sin(phase))[None, :]
        y0 = np.floor(sy).astype(int)
        t = (sy - y0)[..., None]
        px = rows(y0) * (1 - t) + rows(y0 + 1) * t
        px[..., :3] *= (1 + wind["shade"] * d ** 0.8 * np.cos(phase))[None, :, None]
        al = px[..., 3:4]
        px[..., :3] = np.where(al > 0, px[..., :3] * 255 / np.maximum(al, 1e-6), 0)
        frames.append(Image.fromarray(px.clip(0, 255).astype(np.uint8), "RGBA"))
    return frames, m


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def value_noise(h, w, cells, seed):
    """Smooth noise in -0.5..0.5: a cells x cells grid of random values, scaled up bicubically."""
    g = (np.random.default_rng(seed).random((cells, cells)) * 255).astype(np.uint8)
    return np.array(Image.fromarray(g).resize((w, h), Image.BICUBIC)).astype(float) / 255 - 0.5


def road_colour(level):
    """Mean colour of the road flags (not the dark joints) round a level's vents, read off its painted map."""
    entry = json.load(open(os.path.join(ROOT, "src", "data", "maps.json")))[level]
    vents = json.load(open(os.path.join(ROOT, "src", "data", "layouts.json")))[level]["vents"]
    im = np.array(Image.open(os.path.join(ROOT, "public", entry["image"])).convert("RGB")).astype(float)
    left, top, right, _ = entry["extent"]
    ppm = im.shape[1] / (right - left)
    out = []
    for x, y in vents:
        px, py, r = (x - left) * ppm, (y - top) * 0.75 * ppm, 0.9 * ppm
        patch = im[int(py - 0.75 * r):int(py + 0.75 * r), int(px - r):int(px + r)].reshape(-1, 3)
        lum = patch.mean(axis=1)
        out.append(patch[lum > np.percentile(lum, 30)].mean(axis=0))
    return np.mean(out, axis=0)


def vent_pictures(level, art, stills):
    """The vent worked into its road (see the docstring), and the same put out; both at atlas size."""
    im = Image.open(os.path.join(ROOT, "art-src", "static", art + ".png")).convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v >= ALPHA_MIN else 0).getbbox())
    a = np.array(im).astype(float)
    h, w = a.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    r = np.hypot((xs - w / 2) / (w / 2), (ys - h / 2) / (h / 2))
    wob = stills["vent_wobble"]
    n = value_noise(h, w, 7, 3) * 2 * wob + value_noise(h, w, 19, 4) * wob
    inner, outer = stills["vent_fade"]
    # what glows (saturated, bright, red over blue), measured before anything is changed
    hi, lo = a[..., :3].max(axis=-1), a[..., :3].min(axis=-1)
    sat = (hi - lo) / np.maximum(hi, 1)
    glow = smoothstep(0.45, 0.7, sat) * smoothstep(110, 190, hi) * smoothstep(30, 90, a[..., 0] - a[..., 2])
    stone = (r > 0.55) & (r < 0.9) & (a[..., 3] > 128)
    gain = road_colour(level) / a[stone][:, :3].mean(axis=0)
    k = smoothstep(0.35, 0.7, r)[..., None]
    a[..., :3] = np.clip(a[..., :3] * (1 - k + k * gain), 0, 255)
    lip = smoothstep(0.38, 0.46, r) * (1 - smoothstep(0.46, 0.75, r + n))  # the stone round the pit's mouth
    a[..., :3] *= (1 - stills["vent_char"] * lip)[..., None]
    a[..., 3] *= 1 - smoothstep(inner, outer, r + n)
    # put out: the glow goes to dark ash
    ash = np.array([58, 50, 47], float)
    out = a.copy()
    out[..., :3] = a[..., :3] * (1 - glow[..., None]) + ash * glow[..., None]
    pit = (1 - smoothstep(0.40, 0.48, r))[..., None] * 0.85  # and the pit's dull red cools to grey
    out[..., :3] = out[..., :3] * (1 - pit) + out[..., :3].mean(axis=-1, keepdims=True) * 0.7 * pit
    out[..., :3] *= 0.88
    size_w = round(stills["vent_width"] * PPU * SCALE)
    size_h = round(h * size_w / w)
    return [Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)).resize((size_w, size_h), Image.LANCZOS) for p in (a, out)]


def split(base):
    for a in ACTIONS:
        if base.endswith("-" + a):
            return base[: -len(a) - 1], a
    raise ValueError(f"unknown action in {base}")


def frames_of(path):
    return [np.array(f.convert("RGBA")) for f in ImageSequence.Iterator(Image.open(path))]


def opaque_box(frames):
    box = None
    for f in frames:
        ys, xs = np.nonzero(f[:, :, 3] >= ALPHA_MIN)
        if len(xs) == 0:
            continue
        b = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    return box


def main():
    cfg = json.load(open(os.path.join(ROOT, "tools", "sprite_picks.json")))
    picks = cfg.get("picks", {})
    # discover animations
    found = {}
    ext = {}
    for p in glob.glob(os.path.join(ROOT, "art-src", "sprites", "*.*")):
        m = re.match(r"(.+)_([a-z])\.(gif|webp)$", os.path.basename(p))
        if m:
            found.setdefault(m.group(1), set()).add(m.group(2))
            ext[(m.group(1), m.group(2))] = m.group(3)
    chosen = {}
    for base, letters in sorted(found.items()):
        letter = picks.get(base, "a")
        if letter == "skip":
            continue
        if letter not in letters:
            print(f"  ! {base}: candidate {letter} missing, have {sorted(letters)}")
            continue
        chosen[base] = letter
    by_char = {}
    for base in chosen:
        char, action = split(base)
        by_char.setdefault(char, []).append(action)

    anims = {}
    pieces = []  # (anim name, frame index, image)
    for char, actions in sorted(by_char.items()):
        if char not in cfg["heights"]:
            print(f"  ! {char}: no height in sprite_picks.json, skipped")
            continue
        actions.sort(key=REF_ORDER.index)
        scale = None
        ref_body = None
        for action in actions:
            name = f"{char}-{action}"
            frames = frames_of(os.path.join(ROOT, "art-src", "sprites", f"{name}_{chosen[name]}.{ext[(name, chosen[name])]}"))
            if name in cfg.get("mirror", []):
                frames = [f[:, ::-1].copy() for f in frames]
            body = float(np.sqrt((frames[0][:, :, 3] >= ALPHA_MIN).sum()))
            box = opaque_box(frames)
            ref = opaque_box(frames[:1]) or box
            if box is None:
                print(f"  ! {name}: empty")
                continue
            if scale is None:
                scale = cfg["heights"][char] * PPU * SCALE / (ref[3] - ref[1])
                if char.startswith("fx-"):
                    scale *= FX_DENSITY  # soft washes, drawn at a width in metres, so resolution is all they lose
                base, ref_body = scale, body
            elif chosen[name] == "v":
                scale = base * ref_body / body  # cut from a video that starts on a known pose: the ratio is exact
            elif not char.startswith("fx-"):
                scale = base * min(BODY_CLAMP[1], max(BODY_CLAMP[0], ref_body / body))
            # feet: centre of the opaque pixels in the bottom tenth of the first frame
            band = frames[0][int(ref[3] - (ref[3] - ref[1]) * 0.1) : ref[3], :, 3] >= ALPHA_MIN
            xs = np.nonzero(band.any(axis=0))[0]
            fx = (xs.min() + xs.max() + 1) / 2 if len(xs) else (ref[0] + ref[2]) / 2
            fy = ref[3]
            crop = tuple(int(v) for v in box)
            w = max(1, round((crop[2] - crop[0]) * scale))
            h = max(1, round((crop[3] - crop[1]) * scale))
            fps = cfg["fps"].get(action, cfg["fps"].get(action.split("-")[0], 10))
            fps = cfg.get("fps_anim", {}).get(name, fps)
            anims[name] = {"fps": fps, "w": w, "h": h, "ax": round((fx - crop[0]) * scale, 1), "ay": round((fy - crop[1]) * scale, 1), "frames": [None] * len(frames)}
            if action in ("attack", "attack-back"):
                hit = cfg.get("hit_anim", {}).get(name, next((v for k, v in cfg.get("hit", {}).items() if char.startswith(k)), None))
                if hit is not None:
                    anims[name]["hit"] = hit
            mouth = cfg.get("mouth", {}).get(name)
            if mouth:  # where a spat projectile leaves, in the hit frame, source px -> atlas px in the box
                mx = frames[0].shape[1] - 1 - mouth[0] if name in cfg.get("mirror", []) else mouth[0]
                anims[name]["mouth"] = [round((mx - crop[0]) * scale, 1), round((mouth[1] - crop[1]) * scale, 1)]
            for i, f in enumerate(frames):
                im = Image.fromarray(f).crop(crop).resize((w, h), Image.LANCZOS)
                bb = im.getchannel("A").point(lambda v: 255 if v >= ALPHA_MIN else 0).getbbox()
                if bb is None:
                    bb = (0, 0, 1, 1)
                pieces.append((name, i, im.crop(bb), bb[0], bb[1]))

    # build pads: the top face is the widest part of the silhouette's upper half (below it hang the pad's sides)
    stills = json.load(open(os.path.join(ROOT, "tools", "static_picks.json")))
    for level, art in stills["pads"].items():
        im = Image.open(os.path.join(ROOT, "art-src", "static", art + ".png")).convert("RGBA")
        solid = np.array(im.getchannel("A")) >= 128
        rows = np.nonzero(solid.any(axis=1))[0]
        cols = np.nonzero(solid.any(axis=0))[0]
        widths = np.array([(np.nonzero(r)[0][-1] - np.nonzero(r)[0][0] + 1) if r.any() else 0 for r in solid])
        mid = int(np.argmax(widths >= 0.985 * widths.max()))  # first row as wide as the face: its centre line
        cx = (cols[0] + cols[-1] + 1) / 2
        half = (cols[-1] + 1 - cols[0]) / 2
        scale = stills["pad_width"] * PPU * SCALE / (2 * half)
        crop = im.crop((int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1))
        w, h = max(1, round(crop.width * scale)), max(1, round(crop.height * scale))
        name = f"pad-{level}"
        anims[name] = {"fps": 1, "w": w, "h": h, "ax": round((cx - cols[0]) * scale, 1), "ay": round((mid - rows[0]) * scale, 1),
                       "top": [round(half * scale, 1), round((mid - rows[0]) * scale, 1)], "frames": [None]}
        pieces.append((name, 0, crop.resize((w, h), Image.LANCZOS), 0, 0))

    # aiming rings: the ring's opaque box, squared, at aim_size; its colour, weighted by alpha, for the fill inside
    for spell, art in stills.get("aims", {}).items():
        im = Image.open(os.path.join(ROOT, "art-src", "static", art + ".png")).convert("RGBA")
        a = np.array(im)
        box = im.getchannel("A").point(lambda v: 255 if v >= ALPHA_MIN else 0).getbbox()
        crop = im.crop(box)
        size = stills["aim_size"]
        wgt = a[..., 3:4].astype(float)
        mean = (a[..., :3] * wgt).sum(axis=(0, 1)) / wgt.sum() / 255
        hue, sat, val = colorsys.rgb_to_hsv(*mean)
        mean = np.array(colorsys.hsv_to_rgb(hue, max(sat, TINT_SAT), val)) * 255
        name = f"aim-{spell}"
        anims[name] = {"fps": 1, "w": size, "h": size, "ax": size / 2, "ay": size / 2, "frames": [None],
                       "tint": "#" + "".join(f"{round(c):02x}" for c in mean)}
        pieces.append((name, 0, crop.resize((size, size), Image.LANCZOS), 0, 0))

    # flat rings: the opaque circle (glow round it cut off), square, centred
    for ring, art in stills.get("rings", {}).items():
        im = Image.open(os.path.join(ROOT, "art-src", "static", art + ".png")).convert("RGBA")
        x0, y0, x1, y1 = im.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox()
        half = max(x1 - x0, y1 - y0) / 2
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        size = stills["ring_sizes"][ring]
        crop = im.crop((round(cx - half), round(cy - half), round(cx + half), round(cy + half))).resize((size, size), Image.LANCZOS)
        anims[f"ring-{ring}"] = {"fps": 1, "w": size, "h": size, "ax": size / 2, "ay": size / 2, "frames": [None]}
        pieces.append((f"ring-{ring}", 0, crop, 0, 0))

    # marks on a demon: trimmed, long side at its size, centred
    for mark, art in stills.get("marks", {}).items():
        im = Image.open(os.path.join(ROOT, "art-src", "static", art + ".png")).convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v >= ALPHA_MIN else 0).getbbox())
        tint = stills.get("mark_tints", {}).get(mark)
        if tint:
            a = np.array(im).astype(float)
            a[..., :3] *= 1 - tint[3] + tint[3] * np.array(tint[:3]) / 255
            im = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")
        k = stills["mark_sizes"][mark] / max(im.size)
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        anims[f"mark-{mark}"] = {"fps": 1, "w": im.width, "h": im.height, "ax": im.width / 2, "ay": im.height / 2, "frames": [None]}
        pieces.append((f"mark-{mark}", 0, im, 0, 0))

    # fire vents, worked into the road; and their put-out twin
    for level, art in stills.get("vents", {}).items():
        for name, im in zip((f"vent-{level}", f"vent-{level}-out"), vent_pictures(level, art, stills)):
            anims[name] = {"fps": 1, "w": im.width, "h": im.height, "ax": im.width / 2, "ay": im.height / 2, "frames": [None]}
            pieces.append((name, 0, im, 0, 0))

    # Bajie's banner per tier, anchored at its foot, waving
    wind = stills.get("post_wave", {"frames": 1, "fps": 1, "amp": 0, "wave": 1, "shade": 0})
    for n, (art, height) in enumerate(zip(stills.get("posts", []), stills.get("post_heights", [])), 1):
        im = Image.open(os.path.join(ROOT, "art-src", "static", art + ".png")).convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v >= ALPHA_MIN else 0).getbbox())
        k = height * PPU * SCALE / im.height
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        a = np.array(im.getchannel("A")).astype(float)
        a[: int(a.shape[0] * 0.9)] = 0
        ax = float((a * np.arange(a.shape[1])[None, :]).sum() / a.sum())
        frames, m = waving(im, ax, wind)
        name = f"bajie-{n}-post"
        anims[name] = {"fps": wind["fps"], "w": im.width, "h": im.height + 2 * m, "ax": round(ax, 1), "ay": im.height + m, "frames": [None] * len(frames)}
        for i, fr in enumerate(frames):
            bb = fr.getchannel("A").point(lambda v: 255 if v >= ALPHA_MIN else 0).getbbox()
            pieces.append((name, i, fr.crop(bb), bb[0], bb[1]))

    # shelf packing over several sheets, tallest first; the space left at the right end of each closed shelf is kept
    # and filled first by the smaller pieces that come later
    order = sorted(range(len(pieces)), key=lambda i: -pieces[i][2].height)
    sheets = [Image.new("RGBA", (SHEET, SHEET), (0, 0, 0, 0))]
    x = y = shelf = 0
    used = [0]
    gaps = []  # [sheet, x, y, w, h]

    def close_shelf():
        if shelf and SHEET - x > PAD:
            gaps.append([len(sheets) - 1, x, y, SHEET - x, shelf])

    for i in order:
        name, fi, im, ox, oy = pieces[i]
        gap = next((g for g in gaps if im.width + PAD <= g[3] and im.height <= g[4]), None)
        if gap:
            s, px, py = gap[0], gap[1], gap[2]
            gap[1] += im.width + PAD
            gap[3] -= im.width + PAD
        else:
            if x + im.width + PAD > SHEET:
                close_shelf()
                x, y, shelf = 0, y + shelf + PAD, 0
            if y + im.height > SHEET:
                close_shelf()
                sheets.append(Image.new("RGBA", (SHEET, SHEET), (0, 0, 0, 0)))
                used.append(0)
                x = y = shelf = 0
            s, px, py = len(sheets) - 1, x, y
            x += im.width + PAD
            shelf = max(shelf, im.height)
        sheets[s].paste(im, (px, py))
        anims[name]["frames"][fi] = [s, px, py, im.width, im.height, ox, oy]
        used[s] = max(used[s], py + im.height)
    if len(sheets) > MAX_SHEETS:
        raise SystemExit(f"{len(sheets)} sheets needed, the renderer binds {MAX_SHEETS}: lower SCALE")

    out_dir = os.path.join(ROOT, "public", "assets")
    os.makedirs(out_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_dir, "sprites*.webp")):
        os.remove(old)
    meta_sheets = []
    total = 0
    for s, im in enumerate(sheets):
        height = 1
        while height < used[s]:
            height *= 2
        im = im.crop((0, 0, SHEET, height))
        path = os.path.join(out_dir, f"sprites-{s}.webp")
        im.save(path, "WEBP", quality=88, method=6, exact=False)
        total += os.path.getsize(path)
        meta_sheets.append({"image": f"assets/sprites-{s}.webp", "width": SHEET, "height": height})
    meta = {"scale": SCALE, "sheets": meta_sheets, "anims": anims}
    with open(os.path.join(ROOT, "src", "data", "atlas.json"), "w") as f:
        json.dump(meta, f, separators=(",", ":"))
    print(f"{len(anims)} animations, {len(pieces)} frames -> {len(sheets)} sheets ({', '.join(str(s['height']) for s in meta_sheets)} tall), {total // 1024} KB")


if __name__ == "__main__":
    main()
