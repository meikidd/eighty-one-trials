#!/usr/bin/env python3
"""Cut the HUD icons, boss portraits and paper-scroll UI parts out of the generated art.

    python3 tools/cut_icons.py   -> public/assets/icons/<group>-<id>.webp, src/ui/art/*.webp

Each group in tools/static_picks.json "icons" takes its pictures either from one sheet of round medallions in a row
("sheet", ids in "order") or from one file each ("files"). A picture listed in "redrawn" replaces that sheet icon.
Every icon of a group is then set into one shared bronze rim ("rim": an icon id of this group, or "<group>:<id>" of a
group cut earlier): only the picture inside "rim_inner" of the radius is kept, so all frames are identical. Icons are
trimmed to their circle and saved "icon_size" pixels square.

"ui": the parts the stylesheet draws with (src/ui/art/, bundled with the CSS): from "sheet" (parts in a row) the long
scroll panel and the square scroll, in full size, for border-image, and the long one again with its middle field of
paper dyed "primary_paper" (for the main button among several: its rollers, cloud corners and margin unchanged); the tall scroll for panels taller than they are
wide (the square one with its two side clouds painted out, so its sides can stretch) and the two clouds on their own
(the stylesheet sets them back halfway down each side, unstretched); from "stat_sheet" the zen lamp and the coin,
trimmed and "stat_size" pixels tall; and the pictures the HUD sets on the map, each trimmed to its own opaque box and
"<part>_size" pixels on its long side: "call" (the call-wave banner by each entrance; padded with transparency so the
middle of the picture is its weight, not its box, since the stylesheet centres it in a ring and the pole and banner sit
low and left of the box's middle), when picked; and
"timer" (the countdown ring round the banner between waves), trimmed to its circle, its band narrowed to "timer_band" of
its painted width by squeezing it towards the outer edge (the painted ring is too heavy at the button's size), saved
"timer_size" pixels square with the ring's outer edge on the image's edges; and "boss_fill" (the texture inside the boss's
health bar), cut from the red fill of a painted bar: its middle stretch, the pattern drawn "boss_fill_zoom" times the
strip's height and its middle rows kept, "boss_fill_height" pixels tall, followed by its own mirror image so it tiles
without a seam.

"menu": the level select's pictures, into src/ui/art/ as well: the title art ("art", a path from the project root)
"art_width" pixels wide as title.webp, and for each level in "thumbs" a thumbnail of its shipped map
(public/assets/maps/<level>.webp), its full height and the middle of its width, "thumb_size" pixels, as thumb-<level>.webp.
The game's name and the seal's four characters are pictures too, so they look the same on every device without shipping a
font: "name" writes its "text" in its "font" (a path from the project root) at "px" pixels with "spacing" ems between the
characters, trimmed to the ink, as title-name.webp; "seal" sets its four characters in two columns read right column first,
each centred on its own ink in its quarter of a "size"-pixel square, all scaled alike so the largest fills "fill" of its
quarter, as title-seal.webp. Both are drawn in "colour" on transparency. "stroke" is the ink brush stroke behind them, from
a painted one ("from", in art-src/static/) made solid: its outline only (coverage over "threshold"), specks under
"min_area" pixels dropped, the edge smoothed over "smooth" pixels and kept crisp, filled with a flat ink that darkens
from "colour" at the top to "colour_bottom", trimmed and "width" pixels wide, as title-stroke.webp. The painted ink's grey
mottling, halo and spatters read as dirt on the night sky, so only its shape is kept.
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "art-src", "static")
MARGIN = 1.04  # square side = circle diameter x this, so studs poking out above and below are kept


def load(name):
    return Image.open(os.path.join(STATIC, name + ".png")).convert("RGBA")


def runs(mask):
    """Column runs of opaque pixels: one per icon on a sheet."""
    xs = np.nonzero(mask.any(axis=0))[0]
    out, start = [], xs[0]
    for a, b in zip(xs, xs[1:]):
        if b > a + 5:
            out.append((start, a + 1))
            start = b
    out.append((start, xs[-1] + 1))
    return out


def square(im):
    """Trim to the medallion: a square on its circle (the width is the circle's diameter)."""
    bb = im.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox()
    cx, cy, r = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, (bb[2] - bb[0]) / 2 * MARGIN
    return im.crop((round(cx - r), round(cy - r), round(cx + r), round(cy + r)))


def set_in_rim(pic, rim, inner):
    pic = pic.resize(rim.size, Image.LANCZOS)
    n = rim.width
    r = n / 2 / MARGIN * inner
    mask = Image.new("L", rim.size, 0)
    ImageDraw.Draw(mask).ellipse((n / 2 - r, n / 2 - r, n / 2 + r, n / 2 + r), fill=255)
    return Image.composite(pic, rim, mask.filter(ImageFilter.GaussianBlur(1.5)))


def tall_scroll(square, plain=(195, 215), span=(96, 200)):
    """The square scroll with the cloud on each side painted out, and the two clouds cut out.

    plain: rows where both sides are just the roller and the blue band (the reference the clouds are found against);
    span: the rows the clouds lie in. Each cloud is painted out column by column, blending the pixel just above it
    into the one just below. Returns (tall scroll, [(cloud, box)] left then right, box in the square's pixels).
    """
    a = np.array(square).astype(float)
    w = a.shape[1]
    ref = a[plain[0]:plain[1]].mean(axis=0)
    y0, y1 = span
    diff = np.abs(a[y0:y1, :, :3] - ref[None, :, :3]).max(axis=2)
    out = a.copy()
    clouds = []
    for x0, x1 in ((0, 90), (w - 90, w)):
        m = ndimage.binary_closing(diff[:, x0:x1] > 40, iterations=3)
        m = ndimage.binary_opening(ndimage.binary_fill_holes(m), iterations=2)
        lab, n = ndimage.label(m)
        m = lab == 1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1))))  # the cloud: the biggest blob
        m = ndimage.binary_dilation(m, iterations=2)
        for cx in range(m.shape[1]):
            rows = np.nonzero(m[:, cx])[0]
            if not len(rows):
                continue
            ra, rb = y0 + rows[0] - 1, y0 + rows[-1] + 1
            t = ((np.arange(ra + 1, rb) - ra) / (rb - ra))[:, None]
            out[ra + 1:rb, x0 + cx] = a[ra, x0 + cx] * (1 - t) + a[rb, x0 + cx] * t
        alpha = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1)))
        piece = a[y0:y1, x0:x1].copy()
        piece[..., 3] = np.minimum(piece[..., 3], alpha)
        ys, xs = np.nonzero(m)
        box = (x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()) + 1, y0 + int(ys.max()) + 1)
        cut = piece[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        clouds.append((Image.fromarray(cut.astype(np.uint8)), box))
    return Image.fromarray(out.astype(np.uint8)), clouds


def optical_centre(im):
    """Pad a picture with transparency so its alpha-weighted centre is the middle of the image."""
    a = np.array(im.getchannel("A")).astype(float)
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    cx, cy = (a * xs).sum() / a.sum() + 0.5, (a * ys).sum() / a.sum() + 0.5
    w, h = im.size
    left, right = max(0, round(w - 2 * cx)), max(0, round(2 * cx - w))
    top, bottom = max(0, round(h - 2 * cy)), max(0, round(2 * cy - h))
    out = Image.new("RGBA", (w + left + right, h + top + bottom), (0, 0, 0, 0))
    out.paste(im, (left, top))
    return out


def boss_fill(im, zoom, height):
    """The red fill of a painted health bar as a strip that tiles sideways (see the docstring)."""
    a = np.asarray(im).astype(float) / 255
    rgb = a[..., :3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    red = (rgb[..., 0] == mx) & (rgb[..., 0] - rgb[..., 1] > 0.18) & (sat > 0.4) & (a[..., 3] > 0.5)
    rows = np.nonzero(red.mean(1) > 0.5)[0]
    cols = np.nonzero(red.mean(0) > 0.05)[0]
    pad = (rows[-1] - rows[0]) // 10
    span = cols[-1] - cols[0]
    strip = im.crop((cols[0] + span // 8, rows[0] + pad, cols[-1] - span // 8, rows[-1] - pad)).convert("RGB")
    strip = strip.resize((round(strip.width * height * zoom / strip.height), round(height * zoom)), Image.LANCZOS)
    top = (strip.height - height) // 2
    strip = strip.crop((0, top, strip.width, top + height))
    tile = Image.new("RGB", (strip.width * 2, height))
    tile.paste(strip, (0, 0))
    tile.paste(strip.transpose(Image.FLIP_LEFT_RIGHT), (strip.width, 0))
    return tile


def dyed_paper(im, colour):
    """The scroll `im` with the paper inside its ink border (the largest field of pale, unsaturated paper) dyed `colour`,
    keeping the paper's grain; the rollers, cloud corners and the margin outside the border stay as they are."""
    a = np.asarray(im).astype(float)
    rgb = a[..., :3] / 255
    mx, mn = rgb.max(-1), rgb.min(-1)
    lum = rgb @ [0.299, 0.587, 0.114]
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    paper = (lum > 0.66) & (sat < 0.35)
    lab, n = ndimage.label(paper)
    field = lab == 1 + int(np.argmax(ndimage.sum(paper, lab, range(1, n + 1))))
    field = ndimage.binary_fill_holes(ndimage.binary_closing(field, iterations=3))
    soft = np.asarray(Image.fromarray((field * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(float)[..., None] / 255
    grain = np.clip(lum / np.median(lum[field]), 0.75, 1.15)[..., None]
    out = rgb * (1 - soft) + np.array(colour) / 255 * grain * soft
    return Image.fromarray(np.dstack([out.clip(0, 1) * 255, a[..., 3]]).astype(np.uint8))


def thin_ring(im, keep):
    """A ring painted round the middle of a square image, trimmed to its circle, its band squeezed radially to `keep` of
    its width towards the outer edge (each angle sampled at the same angle further in); haze outside the band is cut."""
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v >= 160 else 0).getbbox())
    s = max(im.size)
    sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    a = np.array(sq).astype(float)
    a[..., :3] *= a[..., 3:4] / 255  # premultiply, so the squeeze does not drag dark fringes in
    c = (s - 1) / 2
    ys, xs = np.mgrid[0:s, 0:s]
    r = np.hypot(xs - c, ys - c)
    ang = ((np.arctan2(ys - c, xs - c) + np.pi) / (2 * np.pi) * 180).astype(int) % 180
    solid = a[..., 3] > 128
    spans = [(r[m].min(), r[m].max()) for m in (solid & (ang == b) for b in range(180)) if m.any()]
    r_in, r_out = float(np.median([p[0] for p in spans])), float(np.median([p[1] for p in spans]))
    k = (r_out - (r_out - r) / keep) / np.maximum(r, 1e-6)
    out = np.stack([ndimage.map_coordinates(a[..., ch], [c + (ys - c) * k, c + (xs - c) * k], order=1) for ch in range(4)], -1)
    out[(r < r_out - keep * (r_out - r_in) - 1.5) | (r > r_out + 1.5)] = 0
    rgb = np.where(out[..., 3:4] > 0, out[..., :3] * 255 / np.maximum(out[..., 3:4], 1e-6), 0)
    out = Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), out[..., 3:4]], -1).astype(np.uint8))
    m = round(c - r_out - 1)
    return out.crop((m, m, s - m, s - m))


def inked(mask, colour):
    """A greyscale coverage mask as that colour on transparency."""
    im = Image.new("RGBA", mask.size, tuple(colour) + (0,))
    im.putalpha(mask)
    return im


def written(cfg):
    """The game's name in its font, the characters spaced by "spacing" ems, trimmed to the ink."""
    px = cfg["px"]
    font = ImageFont.truetype(os.path.join(ROOT, cfg["font"]), px)
    text = cfg["text"]
    width = sum(font.getlength(c) for c in text) + cfg["spacing"] * px * (len(text) - 1)
    mask = Image.new("L", (round(width + 2 * px), 3 * px), 0)
    draw = ImageDraw.Draw(mask)
    x = px
    for c in text:
        draw.text((x, 2 * px), c, font=font, fill=255, anchor="ls")
        x += font.getlength(c) + cfg["spacing"] * px
    return inked(mask.crop(mask.getbbox()), cfg["colour"])


def seal_text(cfg):
    """Four characters in a square: right column top and bottom, then left column; each centred on its own ink."""
    big = 400
    font = ImageFont.truetype(os.path.join(ROOT, cfg["font"]), big)
    glyphs = []
    for c in cfg["text"]:
        m = Image.new("L", (2 * big, 2 * big), 0)
        ImageDraw.Draw(m).text((big, big), c, font=font, fill=255, anchor="mm")
        glyphs.append(m.crop(m.getbbox()))
    size = cfg["size"]
    cell = size // 2
    k = cfg["fill"] * cell / max(max(g.size) for g in glyphs)
    mask = Image.new("L", (size, size), 0)
    for g, (cx, cy) in zip(glyphs, [(1, 0), (1, 1), (0, 0), (0, 1)]):
        g = g.resize((round(g.width * k), round(g.height * k)), Image.LANCZOS)
        mask.paste(g, (cx * cell + (cell - g.width) // 2, cy * cell + (cell - g.height) // 2))
    return inked(mask, cfg["colour"])


def clean_ink(cfg):
    """A painted brush stroke as one solid, crisp-edged shape in a flat ink (see "stroke" in the docstring)."""
    solid = np.asarray(load(cfg["from"]))[..., 3] > cfg["threshold"]
    lab, n = ndimage.label(solid)
    sizes = ndimage.sum(solid, lab, range(1, n + 1))
    solid = np.isin(lab, 1 + np.flatnonzero(sizes >= cfg["min_area"]))
    mask = Image.fromarray((solid * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(cfg["smooth"]))
    mask = mask.point(lambda v: 255 if v > 127 else 0).filter(ImageFilter.GaussianBlur(0.8))
    mask = mask.crop(mask.getbbox())
    w = cfg["width"]
    mask = mask.resize((w, round(mask.height * w / mask.width)), Image.LANCZOS)
    t = np.linspace(0, 1, mask.height)[:, None, None]
    rgb = np.array(cfg["colour"]) * (1 - t) + np.array(cfg["colour_bottom"]) * t
    im = Image.fromarray(np.repeat(rgb, mask.width, 1).round().astype(np.uint8), "RGB").convert("RGBA")
    im.putalpha(mask)
    return im


def main():
    cfg = json.load(open(os.path.join(ROOT, "tools", "static_picks.json")))
    out = os.path.join(ROOT, "public", "assets", "icons")
    os.makedirs(out, exist_ok=True)
    raw = {}  # "group:id" -> trimmed picture before it is set in the shared rim
    count = 0
    for group, g in cfg["icons"].items():
        pics = {}
        if "sheet" in g:
            sheet = load(g["sheet"])
            cols = runs(np.array(sheet.getchannel("A")) >= 128)
            if len(cols) != len(g["order"]):
                raise SystemExit(f"{group}: {len(cols)} icons on {g['sheet']}, expected {len(g['order'])}")
            pics = {i: square(sheet.crop((x0, 0, x1, sheet.height))) for i, (x0, x1) in zip(g["order"], cols)}
        for i, name in {**g.get("files", {}), **g.get("redrawn", {})}.items():
            pics[i] = square(load(name))
        for i, im in pics.items():
            raw[f"{group}:{i}"] = im
        rim = raw[g["rim"] if ":" in g["rim"] else f"{group}:{g['rim']}"]
        size = g.get("icon_size", cfg.get("icon_size", 160))
        for i, im in pics.items():
            set_in_rim(im, rim, g["rim_inner"]).resize((size, size), Image.LANCZOS).save(
                os.path.join(out, f"{group}-{i}.webp"), "WEBP", quality=90, method=6)
            count += 1
    print(f"{count} icons -> {os.path.relpath(out, ROOT)}")

    ui = cfg["ui"]
    art = os.path.join(ROOT, "src", "ui", "art")
    os.makedirs(art, exist_ok=True)

    def parts(name):
        im = load(name)
        alpha = np.array(im.getchannel("A")) >= 16  # keep soft edges and the flame's glow
        boxes = []
        for x0, x1 in runs(alpha):
            ys = np.nonzero(alpha[:, x0:x1].any(axis=1))[0]
            boxes.append(im.crop((int(x0), int(ys[0]), int(x1), int(ys[-1]) + 1)))
        return boxes

    sheet = parts(ui["sheet"])
    for name, im in zip(["scroll", "scroll-square"], sheet):
        im.save(os.path.join(art, f"{name}.webp"), "WEBP", quality=88, method=6)
    if "primary_paper" in ui:
        dyed_paper(sheet[0], ui["primary_paper"]).save(os.path.join(art, "scroll-primary.webp"), "WEBP", quality=88, method=6)
    tall, clouds = tall_scroll(sheet[1])
    tall.save(os.path.join(art, "scroll-tall.webp"), "WEBP", quality=88, method=6)
    for side, (im, box) in zip("lr", clouds):
        im.save(os.path.join(art, f"cloud-{side}.webp"), "WEBP", quality=90, method=6)
        print(f"cloud-{side}: box {box} in the square scroll {sheet[1].size}")
    stat = parts(ui["stat_sheet"])
    h = ui["stat_size"]
    for name, im in zip(["zen", "gold"], stat):
        im.resize((round(im.width * h / im.height), h), Image.LANCZOS).save(os.path.join(art, f"{name}.webp"), "WEBP", quality=90, method=6)
    print(f"scroll {sheet[0].size}, square {sheet[1].size}, {len(stat)} stat icons -> {os.path.relpath(art, ROOT)}")
    for part in ("call",):
        if part not in ui:
            continue
        im = load(ui[part])
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v >= 16 else 0).getbbox())
        if part == "call":
            im = optical_centre(im)
        k = ui[f"{part}_size"] / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        im.save(os.path.join(art, f"{part}.webp"), "WEBP", quality=90, method=6)
        print(f"{part}: {ui[part]} {im.size} -> {os.path.relpath(art, ROOT)}")
    if "timer" in ui:
        im = thin_ring(load(ui["timer"]), ui["timer_band"]).resize((ui["timer_size"],) * 2, Image.LANCZOS)
        im.save(os.path.join(art, "timer.webp"), "WEBP", quality=90, method=6)
        print(f"timer: {ui['timer']} band x{ui['timer_band']} {im.size} -> {os.path.relpath(art, ROOT)}")
    if "boss_fill" in ui:
        im = boss_fill(load(ui["boss_fill"]), ui["boss_fill_zoom"], ui["boss_fill_height"])
        im.save(os.path.join(art, "boss-fill.webp"), "WEBP", quality=90, method=6)
        print(f"boss fill: {ui['boss_fill']} x{ui['boss_fill_zoom']} {im.size} -> {os.path.relpath(art, ROOT)}")

    menu = cfg.get("menu")
    if menu:
        im = Image.open(os.path.join(ROOT, menu["art"])).convert("RGB")
        w = menu["art_width"]
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        im.save(os.path.join(art, "title.webp"), "WEBP", quality=82, method=6)
        tw, th = menu["thumb_size"]
        for level in menu["thumbs"]:
            m = Image.open(os.path.join(ROOT, "public", "assets", "maps", f"{level}.webp")).convert("RGB")
            cw = round(m.height * tw / th)
            x0 = (m.width - cw) // 2
            m.crop((x0, 0, x0 + cw, m.height)).resize((tw, th), Image.LANCZOS).save(
                os.path.join(art, f"thumb-{level}.webp"), "WEBP", quality=85, method=6)
        print(f"menu: title {im.size}, {len(menu['thumbs'])} thumbnails {tw}x{th} -> {os.path.relpath(art, ROOT)}")
        if "name" in menu:
            im = written(menu["name"])
            im.save(os.path.join(art, "title-name.webp"), "WEBP", quality=90, method=6)
            print(f"menu: name {menu['name']['text']} {im.size}")
        if "seal" in menu:
            im = seal_text(menu["seal"])
            im.save(os.path.join(art, "title-seal.webp"), "WEBP", quality=90, method=6)
            print(f"menu: seal {menu['seal']['text']} {im.size}")
        if "stroke" in menu:
            im = clean_ink(menu["stroke"])
            im.save(os.path.join(art, "title-stroke.webp"), "WEBP", quality=90, method=6)
            print(f"menu: stroke {menu['stroke']['from']} {im.size}")


if __name__ == "__main__":
    main()
