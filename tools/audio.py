#!/usr/bin/env python3
"""P5 audio: trim the generated sound effects, close the background tune into a loop, even out their loudness.

    python3 tools/audio.py norm [id ...]   art-src/audio/raw/*.mp3 -> art-src/audio/norm/*.mp3 + norm/manifest.json
                                           (with ids, only those sounds are redone; the rest of the manifest stays)
    python3 tools/audio.py publish         the take picked for each sound (tools/audio_picks.json) ->
                                           public/assets/audio/<id>.mp3 + src/data/sounds.json

For each take listed in art-src/audio/sfx.json (written by make_sfx_spec.py):
- one-shots lose the silence the model leaves before and after the sound (the attack keeps 5 ms of lead-in, the tail
  ends in a 30 ms fade) and are mixed down to mono; the ambience loops are left whole, in stereo, so their seam holds;
- the background tune is closed into a loop (the music model has no loop switch): before any fade-out at its end, the
  point e is found where the 8 s from e - 4 s on best match the tune's first 8 s in beat and in timbre and harmony
  (each band measured against its own average over the tune); the last 4 s before e are crossfaded (equal power) into
  the opening, so the file played over and over runs on without a seam. The good points fall on the bar lines (2 bars
  apart at 90 BPM); of those within 0.03 of the best, the latest is taken, so the least music is lost. The cut and its
  match (1 = identical) go into the manifest;
- the integrated loudness (ITU BS.1770, measured by ffmpeg's ebur128 filter) is brought to the group's target and a
  look-ahead limiter keeps the peaks under -1 dBFS; it may take at most 6 dB off a peak, past that the gain is held
  back instead, so a sharp hit keeps its snap and ends up a little under target;
- the result is written as mp3 (one-shots mono 96 kbps, loops stereo 128 kbps, the tune stereo 160 kbps).
A take the catalogue marks as derived is made from other raw files before the steps above: the second round's "B
slowed by 15%" is another take stretched in time without a change of pitch (ffmpeg's atempo); the third round's clones
are a mix, the first round's puff with a monkey's squeak laid over it three times, each at its own pitch, place and
time (stereo, so the three monkeys stand apart); the fifth round's deeper Wukong hits are the fourth round's E played
slower, lower and a little longer together (rate, as a tape run slow).
manifest.json records each take's length, loudness before and after, peak and the gain applied, for the review page.
publish copies the picked takes into the game under the sound's own name and writes sounds.json: each sound's group,
whether it loops and its exact length in samples (the game sets a loop's ends from it, in case a browser's mp3
decoder keeps the encoder's padding).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "art-src", "audio", "raw")
NORM = os.path.join(ROOT, "art-src", "audio", "norm")
CATALOGUE = os.path.join(ROOT, "art-src", "audio", "sfx.json")
PICKS = os.path.join(ROOT, "tools", "audio_picks.json")
GAME_AUDIO = os.path.join(ROOT, "public", "assets", "audio")
SOUNDS_JSON = os.path.join(ROOT, "src", "data", "sounds.json")
RATE = 44100
# integrated loudness each group is brought to, LUFS; the game's mixer sets the final balance on top
TARGET = {"music": -22, "towers": -18, "enemies": -18, "bosses": -17, "spells": -17, "economy": -19, "ui": -22, "ending": -17,
          "ambience": -26}
CEILING_DB = -1.0
SQUASH_DB = 6.0  # the most the limiter may take off a peak
HEAD_DB, TAIL_DB = -50.0, -58.0  # what counts as silence before and after a one-shot
LEAD_S, FADE_S = 0.005, 0.03
HOP = RATE // 100  # analysis frames for the tune's loop search, 10 ms
XFADE_S = 4.0  # the crossfade that closes the tune's loop
MATCH_S = 8.0  # how much music around the seam is compared
SEARCH_S = 45.0  # how far back from the end of the full-volume music the loop's end is looked for
MIX_REF = -20.0  # the loudness every part of a mixed take is brought to before its own gain


def decode(path, channels):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(channels), "-ar", str(RATE), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(out, dtype=np.float32).reshape(-1, channels).copy()


def encode(x, path, kbps):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", str(x.shape[1]), "-ar", str(RATE), "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", f"{kbps}k", path], input=x.astype(np.float32).tobytes(), check=True)


def lufs(x):
    """Integrated loudness; a second of silence is padded on so a clip shorter than one 400 ms block still measures."""
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        encode_wav(x, f.name)
        err = subprocess.run(["ffmpeg", "-nostats", "-i", f.name, "-af", "apad=pad_dur=1,ebur128=framelog=quiet",
                              "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    return float(m[-1]) if m else -70.0


def encode_wav(x, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", str(x.shape[1]), "-ar", str(RATE), "-i", "-",
                    "-c:a", "pcm_f32le", path], input=x.astype(np.float32).tobytes(), check=True)


def stretch(x, tempo):
    """Slower (tempo < 1) or faster without a change of pitch."""
    out = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ac", str(x.shape[1]), "-ar", str(RATE), "-i", "-",
                          "-af", f"atempo={tempo}", "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), check=True,
                         capture_output=True).stdout
    return np.frombuffer(out, dtype=np.float32).reshape(-1, x.shape[1]).copy()


def repitch(x, rate):
    """Faster and higher together (rate > 1), as a tape run fast: resampled, so pitch and length change as one."""
    if rate == 1:
        return x
    t = np.arange(int(round(len(x) / rate))) * rate
    return np.stack([np.interp(t, np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], axis=1).astype(np.float32)


def mix(parts):
    """A take built from raw files: each part trimmed, brought to the same loudness (MIX_REF; raw files differ by 20 dB
    and more), sped up or slowed (rate), lowered (gain_db), panned (-1 to 1, equal power) and laid in at `at` seconds."""
    voices = []
    for part in parts:
        x = trim(decode(os.path.join(RAW, part["src"] + ".mp3"), 1))
        x = x * 10 ** ((MIX_REF - lufs(x)) / 20)
        x = repitch(x, part.get("rate", 1.0)) * 10 ** (part.get("gain_db", 0) / 20)
        a = (part.get("pan", 0) + 1) * np.pi / 4
        voices.append((int(part.get("at", 0) * RATE), np.concatenate([x * np.cos(a), x * np.sin(a)], axis=1)))
    y = np.zeros((max(at + len(v) for at, v in voices), 2), np.float32)
    for at, v in voices:
        y[at:at + len(v)] += v
    return y


def limit(x, gain_db):
    """Apply the gain, then the look-ahead limiter (delay compensated, so the attack stays where it was)."""
    ceiling = 10 ** (CEILING_DB / 20)
    out = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ac", str(x.shape[1]), "-ar", str(RATE), "-i", "-",
                          "-af", f"volume={gain_db:.2f}dB,alimiter=limit={ceiling:.4f}:attack=3:release=60:level=false:latency=true",
                          "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), check=True, capture_output=True).stdout
    y = np.frombuffer(out, dtype=np.float32).reshape(-1, x.shape[1])[:len(x)].copy()
    return np.clip(y, -ceiling, ceiling)


def trim(x):
    level = np.abs(x).max(axis=1)
    loud = np.flatnonzero(level > 10 ** (HEAD_DB / 20))
    if not len(loud):
        return x
    start = max(0, loud[0] - int(LEAD_S * RATE))
    tail = np.flatnonzero(level > 10 ** (TAIL_DB / 20))
    end = min(len(x), tail[-1] + int(FADE_S * RATE))
    y = x[start:end].copy()
    n = min(int(FADE_S * RATE), len(y))
    y[-n:] *= np.linspace(1, 0, n)[:, None]
    return y


def features(mono):
    """Per 10 ms frame: log energy in 24 bands from 60 Hz to 8 kHz, each against its own mean and spread over the whole
    tune (timbre and harmony, without the tilt every stretch of music shares), and spectral flux (the beat)."""
    from scipy.signal import stft
    f, _, z = stft(mono, fs=RATE, nperseg=2048, noverlap=2048 - HOP, boundary=None, padded=False)
    mag = np.abs(z)
    edges = np.geomspace(60, 8000, 25)
    bands = np.log1p(1e3 * np.stack([mag[(f >= lo) & (f < hi)].sum(axis=0) for lo, hi in zip(edges[:-1], edges[1:])]))
    flux = np.maximum(0, np.diff(bands, axis=1, prepend=bands[:, :1])).sum(axis=0)
    level = bands.mean(axis=0)
    bands = (bands - bands.mean(axis=1, keepdims=True)) / (bands.std(axis=1, keepdims=True) + 1e-9)
    return bands, flux, level


def corr(a, b):
    a, b = a.ravel() - a.mean(), b.ravel() - b.mean()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def close_loop(x):
    """Cut the tune so that played on repeat it never seams; returns the loop and what was done."""
    level = np.abs(x).max(axis=1)
    x = x[np.flatnonzero(level > 10 ** (HEAD_DB / 20))[0]:]
    bands, flux, level = features(x.mean(axis=1))
    n, c, m = bands.shape[1], int(XFADE_S * RATE / HOP), int(MATCH_S * RATE / HOP)
    # where the music is still at full strength: a fade-out or a final held note is left out of the loop
    energy = np.convolve(level, np.ones(100) / 100, mode="same")
    body = np.median(energy[: n * 3 // 4])
    last = int(np.flatnonzero(energy >= body - 0.7)[-1])
    hi = min(last, n - (m - c))
    lo = max(c + int(90 * RATE / HOP), hi - int(SEARCH_S * RATE / HOP))
    scores = np.array([corr(flux[e - c:e - c + m], flux[:m]) + corr(bands[:, e - c:e - c + m], bands[:, :m])
                       for e in range(lo, hi + 1)]) / 2
    e = lo + int(np.flatnonzero(scores >= scores.max() - 0.03)[-1])
    score = scores[e - lo]
    end, fade = e * HOP, c * HOP
    y = x[:end - fade].copy()
    u = np.linspace(0, 1, fade, endpoint=False)[:, None]
    y[:fade] = x[:fade] * np.sin(u * np.pi / 2) + x[end - fade:end] * np.cos(u * np.pi / 2)
    return y, {"cut_at_s": round(end / RATE, 2), "seam_score": round(float(score), 3), "loop_s": round(len(y) / RATE, 2)}


def norm(only=()):
    with open(CATALOGUE) as f:
        cat = json.load(f)
    os.makedirs(NORM, exist_ok=True)
    path = os.path.join(NORM, "manifest.json")
    manifest, missing = {}, []
    if only and os.path.exists(path):
        with open(path) as f:
            manifest = json.load(f)
    for s in cat["sounds"]:
        if only and s["id"] not in only:
            continue
        for k in s["takes"]:
            key = f"{s['id']}_{k}"
            derived = s.get("derive", {}).get(k) or {}
            if "mix" in derived:
                srcs = [os.path.join(RAW, part["src"] + ".mp3") for part in derived["mix"]]
            else:
                srcs = [os.path.join(RAW, f"{s['id']}_{derived.get('from', k)}.mp3")]
            if not all(os.path.exists(src) for src in srcs):
                missing.append(key)
                continue
            loop = s["loop"]
            x = mix(derived["mix"]) if "mix" in derived else decode(srcs[0], 2 if loop else 1)
            if "tempo" in derived:
                x = stretch(x, derived["tempo"])
            if "rate" in derived:
                x = repitch(x, derived["rate"])
            raw_s = len(x) / RATE
            seam = {}
            if s["group"] == "music":
                x, seam = close_loop(x)
            elif not loop:
                x = trim(x)
            before = lufs(x)
            gain_db = TARGET[s["group"]] - before
            peak = float(np.abs(x).max()) or 1e-9
            gain_db = min(gain_db, CEILING_DB + SQUASH_DB - 20 * np.log10(peak))
            x = limit(x, gain_db)
            encode(x, os.path.join(NORM, key + ".mp3"), 160 if seam else 128 if loop or x.shape[1] == 2 else 96)
            manifest[key] = {"raw_s": round(raw_s, 2), "s": round(len(x) / RATE, 2), "lufs_in": round(before, 1),
                             "lufs": round(lufs(x), 1), "peak_db": round(float(20 * np.log10(np.abs(x).max())), 1),
                             "gain_db": round(float(gain_db), 1), **seam}
            print(f"{key:24s} {raw_s:5.2f}s -> {manifest[key]['s']:5.2f}s  {before:6.1f} -> {manifest[key]['lufs']:6.1f} LUFS"
                  + (f"  loop cut at {seam['cut_at_s']}s, seam match {seam['seam_score']}" if seam else ""), flush=True)
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"{len(manifest)} takes in the manifest" + (f", missing: {', '.join(missing)}" if missing else ""))


def publish():
    with open(CATALOGUE) as f:
        cat = {s["id"]: s for s in json.load(f)["sounds"]}
    with open(PICKS) as f:
        picks = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    unknown = set(picks) - set(cat)
    if unknown:
        raise SystemExit(f"picks for sounds not in the catalogue: {sorted(unknown)}")
    os.makedirs(GAME_AUDIO, exist_ok=True)
    sounds, waiting = {}, []
    for sid, s in cat.items():
        k = picks.get(sid)
        if not k:
            waiting.append(sid)
            continue
        src = os.path.join(NORM, f"{sid}_{k}.mp3")
        if not os.path.exists(src):
            raise SystemExit(f"{sid}: picked take {k} has no normalised file ({os.path.relpath(src, ROOT)}); run norm")
        shutil.copyfile(src, os.path.join(GAME_AUDIO, sid + ".mp3"))
        sounds[sid] = {"group": s["group"], "loop": s["loop"], "samples": len(decode(src, 1))}
    for f in os.listdir(GAME_AUDIO):  # a sound whose pick was withdrawn leaves the game too
        if f.endswith(".mp3") and f[:-4] not in sounds:
            os.remove(os.path.join(GAME_AUDIO, f))
    with open(SOUNDS_JSON, "w") as f:
        json.dump({"rate": RATE, "sounds": sounds}, f, indent=1)
    size = sum(os.path.getsize(os.path.join(GAME_AUDIO, i + ".mp3")) for i in sounds) / 1e6
    print(f"{len(sounds)} sounds -> {os.path.relpath(GAME_AUDIO, ROOT)} ({size:.1f} MB), {os.path.relpath(SOUNDS_JSON, ROOT)}"
          + (f"; no pick yet: {', '.join(waiting)}" if waiting else ""))


if __name__ == "__main__":
    if sys.argv[1:2] == ["norm"]:
        norm(set(sys.argv[2:]))
    elif sys.argv[1:] == ["publish"]:
        publish()
    else:
        raise SystemExit(__doc__)
