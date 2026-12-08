#!/usr/bin/env python3
"""Rough cost estimates for fal jobs, used by gen.py to report and gate a batch before it runs.

Numbers are from fal's model pages as read on 2026-12-06. Estimates marked GUESS have no published per-unit price
and are set deliberately high; replace them once real invoices are seen.
"""
import math

# gpt-image-2.6 sunburst: estimated image-output cost of one SQUARE image, by quality, at (megapixels, USD).
# Non-square sizes are cheaper on fal's table, so looking them up by area overestimates a little (on purpose).
_GPT_OUT = {
    "low": [(1.05, 0.02469), (2.36, 0.03516), (4.19, 0.05001), (8.29, 0.08304)],
    "medium": [(1.05, 0.04347), (2.36, 0.06216), (4.19, 0.08832), (8.29, 0.14682)],
    "high": [(1.05, 0.05268), (2.36, 0.07533), (4.19, 0.10704), (8.29, 0.17790)],
}
_REF_IMAGE = 0.015  # input tokens of one reference image (~1.5k tokens at $8/M, rounded up)
_PROMPT = 0.005  # text input
_SAM3 = 0.02  # GUESS
_SFX_PER_S = 0.002  # elevenlabs sound-effects v3 on fal
_MUSIC_PER_S = 0.01  # GUESS
_KLING4_PER_S = 0.157  # kling/v4/image-to-video, from fal's pricing API 2026-12-06


def _interp(points, mp):
    xs = [math.log(p[0]) for p in points]
    ys = [math.log(p[1]) for p in points]
    x = math.log(max(mp, 0.05))
    if x <= xs[0]:
        i = 0
    elif x >= xs[-1]:
        i = len(xs) - 2
    else:
        i = next(j for j in range(len(xs) - 1) if xs[j] <= x <= xs[j + 1])
    t = (x - xs[i]) / (xs[i + 1] - xs[i])
    return math.exp(ys[i] + t * (ys[i + 1] - ys[i]))


def _size_mp(inp):
    s = inp.get("image_size")
    if isinstance(s, dict):
        return s.get("width", 1024) * s.get("height", 1024) / 1e6
    return 1.05


def estimate(endpoint, inp):
    """Estimated USD for one job."""
    if endpoint.startswith("openai/gpt-image"):
        q = inp.get("quality", "high")  # fal's default quality is high
        per = _interp(_GPT_OUT.get(q, _GPT_OUT["high"]), _size_mp(inp))
        refs = len(inp.get("image_urls", []) or [])
        if inp.get("output_format") == "gif":
            # GIF frames are generated as one sheet (columns x rows of image_size), priced as one image of that area
            frames = int(inp.get("frame_count", 9) or 9)
            cols = math.ceil(math.sqrt(frames * 2)) if frames > 1 else 1
            cols = min(cols, frames)
            rows = math.ceil(frames / cols)
            per = _interp(_GPT_OUT.get(q, _GPT_OUT["high"]), _size_mp(inp) * cols * rows)
        return per + refs * _REF_IMAGE + _PROMPT
    if endpoint.startswith("fal-ai/sam-3"):
        return _SAM3
    if endpoint.startswith("elevenlabs/sound-effects"):
        return _SFX_PER_S * float(inp.get("duration_seconds", 5))
    if endpoint.startswith("kling/v4/image-to-video"):
        return _KLING4_PER_S * float(inp.get("duration", 5))
    if endpoint.startswith("elevenlabs/music"):
        return _MUSIC_PER_S * float(inp.get("music_length_ms", 60000)) / 1000
    return 0.10  # unknown endpoint: GUESS
