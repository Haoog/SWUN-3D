"""Offline 90-second score for 《沿路看民大》.

Run with .tools/env/bin/python -B score/walk.py from the project root.
The sampler cache is read-only. Outputs are staged under work/v3/score/.
"""

import argparse
from collections import Counter
import hashlib
import json
from math import pi
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
                 "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
from scipy import signal
import soundfile as sf

from composition import Note
from fetch_samples import BANK, HERE, REPOS, midi
from render import FFMPEG, SR, SECONDS_PER_BEAT, Sampler, filter_at, gain, hall_impulse, peak_guard

BPM = 96
BAR_SECONDS = 4 * 60 / BPM
SHOTS = (
    "南门", "塔楼", "慧智楼", "教学内院", "智远楼", "梦云湖",
    "图书馆北馆", "石榴籽广场", "春晖广场", "博知堂或博识楼", "映月潭",
    "宿舍", "六食堂", "运动场一", "运动场二", "金杏大道秋景",
    "暮色钟塔", "梦云湖灯光",
)
SECONDS = 5 * len(SHOTS)
FRAMES = SECONDS * SR
OUT = HERE.parent / "work" / "v3" / "score"
TARGET_LUFS = -16.0
TARGET_PEAK = -1.8
PREVIEW_START = 59.0

# Each row is one 4/4 bar. Tokens are offset in beats, pitch (middle C = C4),
# gate in beats, and touch (MIDI velocity). Chords are rolled very slightly.
# The right hand begins G#4–B4–F#4–E4 and reshapes that figure at each return.
MELODY = (
    # 00–10 · South gate and tower. First phrase in the middle register.
    ".47:G#4:.94:64 1.61:B4:1.27:69 3.09:F#4:1.01:58",
    ".18:E4:1.65:63 2.46:G#4:.49:53 3.09:B4:.81:60",
    ".34:C#5:1.15:69 1.77:B4:.54:62 2.56:G#4:1.54:64",
    ".55:F#4:1.22:58 2.08:E4:1.88:60",
    # 10–20 · Teaching buildings and courtyard. An answering phrase.
    ".23:A4:1.74:65 2.20:C#5:.66:64 3.06:B4:.79:60",
    ".45:F#4:1.31:59 2.42:E4:.62:54 3.16:F#4:.87:61",
    ".10:G#4:.79:65 1.05:B4:.76:68 2.06:F#5:1.42:67 3.69:E5:.74:58",
    "1.06:C#5:.76:60 2.12:B4:1.57:56",
    # 20–30 · Zhiyuan and lake. Leave room after the low answer.
    ".38:G#4:1.17:64 1.78:E4:.72:57 2.88:C#4:1.48:57",
    "1.51:B3:.56:51 2.31:F#4:1.49:61",
    ".20:B4:1.30:67 1.82:C#5:.63:61 2.75:E5:1.46:68",
    ".79:F#5:.63:60 1.70:E5:1.89:62",
    # 30–40 · North library and square. Bowed response followed by piano.
    "2.34:C#5:1.29:60",
    ".35:G#4:.92:64 1.53:B4:1.03:67 2.86:F#4:1.17:60",
    ".26:E4:1.40:61 1.91:A4:.51:56 2.64:C#5:1.13:66",
    ".18:B4:1.75:62 2.36:F#4:1.14:57",
    # 40–50 · Courtyard and hall. Theme opens out above the strings.
    ".12:G#4:.86:65 1.15:B4:.93:69 2.40:F#5:1.76:70",
    ".94:E5:1.33:65 2.61:D#5:.61:58 3.41:B4:.91:59",
    ".53:C#5:.74:64 1.48:E5:1.52:68 3.30:G#5:.72:69",
    ".23:F#5:1.33:66 1.89:E5:1.65:62",
    # 50–55 · The smaller pond. A near-solo piano recollection.
    ".67:C#5:1.48:58 2.48:A4:.82:54",
    ".37:G#4:1.87:56",
    # 55–65 · Dorms and dining hall. A warmer inner voice.
    ".46:E4:.78:59 1.50:A4:1.25:63 3.02:B4:.85:64",
    ".22:G#4:1.12:61 1.61:F#4:.63:55 2.61:E4:1.26:57",
    ".50:A4:.81:62 1.54:C#5:1.23:67 3.06:E5:.89:64",
    ".17:D#5:1.33:63 1.77:B4:.62:59 2.75:F#4:1.20:57",
    # 65–75 · Fields. Extend the phrase over two shots and relax the attack.
    ".10:G#4:.83:67 1.08:B4:1.01:71 2.32:F#5:1.19:70 3.69:E5:.68:62",
    ".74:D#5:1.14:65 2.20:B4:1.40:61",
    ".32:C#5:.72:66 1.27:E5:1.02:68 2.53:G#5:1.61:70",
    ".63:F#5:.83:65 1.77:E5:1.02:62 3.09:B4:1.10:59",
    # 75–80 · Ginkgo avenue. Let the passing figures slow down.
    ".29:C#5:1.29:64 1.86:A4:.70:59 2.82:F#4:1.32:60",
    ".44:E4:1.96:58 2.89:G#4:1.11:56",
    # 80–85 · Borrowed minor subdominant under the distant clock tower.
    ".57:A4:1.12:60 1.93:C5:.79:56 3.04:B4:.98:57",
    ".69:G#4:1.34:58 2.38:F#4:1.28:54",
    # 85–90 · Lake lights. The motif comes to rest on E with space to decay.
    ".31:G#4:.75:59 1.27:B4:.86:62 2.35:F#4:1.35:56",
    ".43:E4:3.48:60",
)

# Left hand. Offsets and voicings are written for each bar so there is no
# uninterrupted broken-chord figure. The piano is allowed to ring across breaths.
PIANO = (
    ".14:E2:3.4:55 1.42:B2,E3:2.09:48 3.33:F#3:.88:46",
    ".14:D#3:2.83:51 1.02:F#3,B3:2.59:47 3.27:A3:.68:44",
    ".09:C#3:3.04:54 .40:G#3,B3:2.05:48 2.93:E3:.84:48",
    ".12:A2:3.54:54 .72:E3,G#3:2.76:48 2.93:B3:.87:45",
    ".11:F#2:3.05:54 .71:C#3,E3:2.77:49 2.70:G#3:1.12:46",
    ".23:B2:3.09:53 1.10:F#3,A3:2.48:49 2.86:D#4:.91:44",
    ".06:G#2:3.42:55 .67:B2,E3:2.75:49 2.99:B3:.91:46",
    ".22:A2:2.86:52 1.06:E3,G#3:2.46:47 3.41:C#4:.69:45",
    ".17:C#3:2.78:52 .70:E3,B3:2.81:46",
    ".10:B2:3.45:52 .54:G#3:2.90:46 2.53:D#4:1.04:44",
    ".08:A2:3.39:55 .46:E3,G#3:3.11:49 2.37:B3:1.29:47",
    ".13:G#2:3.1:53 .69:B2,E3:2.66:48 2.44:E4:1.18:45",
    ".06:F#2:3.50:54 .39:C#3,A3:2.69:48 2.96:E4:.72:45",
    ".13:E3:2.97:50 .59:G#3,B3:2.87:47",
    ".09:A2:3.30:54 .42:E3,B3:2.79:49 2.57:C#4:.99:48",
    ".07:B2:3.66:54 .72:F#3,A3:2.85:47 3.24:D#4:.84:46",
    ".06:E2:3.60:57 .48:B2,E3:3.1:51 2.72:G#3,B3:1.43:48",
    ".22:D#3:2.99:54 .83:F#3,B3:2.51:49 2.93:A3:1.12:46",
    ".11:C#3:3.32:55 .67:G#3,B3:2.51:50 2.67:E4:1.22:47",
    ".14:A2:3.57:55 .57:E3,G#3:2.92:50 2.84:C#4:.94:47",
    ".29:F#2:2.64:49 1.13:C#3,A3:2.15:44",
    ".15:G#2:3.19:49 1.14:B3,E4:1.71:43",
    ".06:A2:3.48:53 .62:E3,G#3:2.95:48 2.64:C#4:1.16:45",
    ".18:G#2:3.31:51 .47:B2,E3:2.85:47 3.14:C#4:.78:44",
    ".14:F#2:3.23:54 .74:C#3,E3:2.81:49 2.93:A3:1.13:46",
    ".16:B2:3.50:55 .64:F#3,A3:2.81:50 2.14:D#4:1.53:48",
    ".06:E2:3.56:58 .42:B2,E3:2.97:51 2.66:G#3,B3:1.01:49",
    ".19:D#3:3.20:53 .71:F#3,B3:2.80:49 2.83:A3:.92:45",
    ".09:C#3:3.45:56 .45:G#3,B3:2.71:50 2.49:E4:1.36:47",
    ".12:A2:3.11:54 .66:E3,G#3:2.91:51 2.94:D#4:.91:41",
    ".04:F#2:3.55:53 .78:C#3,E3:2.91:48 2.98:B3:.93:45",
    ".06:A2:3.69:52 1.17:E3,B3:2.40:47 3.30:C#4:.73:44",
    ".22:A2:3.41:50 .69:E3,C4:2.71:47 2.79:F#3:1.03:45",
    ".10:B2:3.42:52 1.01:E3,B3:2.47:46",
    ".11:E2:3.39:52 .72:B2,E3:2.83:49 2.43:C#4:1.23:45",
    ".14:E2:3.5:54 .28:B2:3.47:51 .36:E3,G#3,B3:3.48:49",
)

# The bow line begins with a delayed breath and gives the keys rests. Each
# tuple contains a 1-based bar number and one or two sustained gestures.
VIOLA = (
    (1, "1.80:B3:2.42:40"), (2, ".31:F#3:3.49:44"),
    (3, ".20:G#3:3.61:47"), (4, ".17:E3:3.58:44"),
    (5, ".26:A3:3.42:45"), (6, ".29:A3:1.70:43 2.43:F#3:1.63:44"),
    (7, ".21:G#3:3.22:47"), (8, ".61:B3:3.09:44"),
    (9, ".27:E4:3.28:46"), (10, ".20:D#4:3.57:46"),
    (11, ".30:C#4:3.74:48"), (12, ".42:B3:3.04:45"),
    (13, ".05:A3:1.43:51 1.53:C#4:2.28:49"), (14, ".09:B3:3.02:48"),
    (15, ".14:E4:3.38:47"), (16, ".14:F#4:2.23:48 2.53:D#4:1.24:44"),
    (17, ".16:E4:3.54:52"), (18, ".28:D#4:3.29:49"),
    (19, ".12:E4:1.89:51 2.06:G#4:1.90:50"), (20, ".19:E4:3.44:49"),
    (21, ".40:C#4:2.81:41"),
    (23, "1.21:C#4:2.86:45"), (24, ".20:B3:3.52:46"),
    (25, ".06:C#4:3.57:48"), (26, ".24:A3:3.28:48"),
    (27, ".15:G#3:1.43:52 1.57:B3:2.14:52"),
    (28, ".12:F#4:1.86:53 2.02:D#4:1.68:49"),
    (29, ".15:E4:3.56:53"), (30, ".07:C#4:3.52:50"),
    (31, ".20:A3:3.44:47"), (32, ".21:E4:3.16:47"),
    (33, ".29:C4:3.19:46"), (34, ".16:B3:3.42:46"),
    (35, ".13:G#3:3.52:44"), (36, ".11:G#3:1.98:40"),
)

CELLO = (
    (2, "1.26:B2:2.69:45"), (3, ".19:C#3:3.36:48"), (4, ".21:A2:3.30:47"),
    (5, ".27:C#3:3.29:49"), (6, ".18:B2:3.66:46"),
    (7, ".38:E3:2.04:48 2.64:B2:1.08:45"), (8, ".40:A2:3.26:47"),
    (9, ".23:G#2:3.36:46"), (10, ".26:B2:3.05:45"),
    (11, ".49:E3:3.43:48"), (12, ".16:G#3:3.12:46"),
    (13, ".21:F#3:1.25:53 1.47:E3:2.28:53"), (14, ".10:G#3:3.77:50"),
    (15, ".16:A2:3.17:47"), (16, ".33:B2:3.42:48"),
    (17, ".09:E3:3.06:52"), (18, ".18:F#3:2.42:50 2.81:B2:1.21:47"),
    (19, ".15:C#3:3.54:53"), (20, ".22:A2:3.16:48"),
    (21, ".39:F#3:2.00:41"),
    (23, ".45:E3:3.48:48"), (24, ".29:G#2:3.37:47"),
    (25, ".24:A2:3.27:48"), (26, ".18:B2:3.61:49"),
    (27, ".17:E3:2.20:53 2.44:G#3:1.49:53"),
    (28, ".18:F#3:3.49:52"), (29, ".14:C#3:3.44:53"), (30, ".12:A2:3.74:51"),
    (31, ".37:E3:3.40:47"), (32, ".22:A2:2.20:46 2.50:B2:1.23:44"),
    (33, ".16:A2:3.49:46"), (34, ".21:B2:3.61:46"),
    (35, ".18:E3:3.40:45"), (36, ".23:E3:1.80:42"),
)

ZITHER = (
    (4, "2.69:B4:.89:54"), (8, ".23:E5:.65:55 3.04:C#5:.73:51"),
    (10, "3.46:B4:.68:52"), (11, "1.04:F#5:.67:55"),
    (12, "2.32:B4:1.28:54 3.30:G#4:.94:49"),
    (16, "1.64:D#5:.61:50"), (20, "3.24:C#5:.93:54"),
    (21, "1.78:E5:.93:50"), (22, "2.18:B4:.85:50"),
    (24, "3.25:B4:.76:54"), (29, "1.89:B4:.87:54"),
    (31, "2.03:E5:.70:55"), (32, "1.85:B4:.90:53 3.40:C#5:.67:52"),
    (35, "1.80:E5:1.11:50"),
)

# (dry dB, room send dB, high-pass Hz, low-pass Hz, pan center)
MIX = {
    "melody": (-1.0, -16.0, 65, 11200, .015),
    "keys": (-3.0, -18.0, 39, 8450, -.07),
    "viola": (-6.6, -11.5, 122, 5150, -.27),
    "cello": (-6.1, -13.5, 73, 4650, .26),
    "zither": (-7.0, -11.2, 151, 7200, .18),
}


def notation(part, instrument, bars, rng):
    """Use small correlated timing offsets, with a lighter second chord tone."""
    center = MIX[part][-1]
    for bar, pattern in bars:
        for token in pattern.split():
            offset, chord, gate, touch = token.split(":")
            first = (bar - 1) * 4 + float(offset) + rng.uniform(-.024, .029)
            for index, note in enumerate(chord.split(",")):
                delay = .028 * index
                yield Note(instrument, part, first + delay, midi(note),
                           float(gate) - delay, int(touch) - 3 * index,
                           int(rng.integers(20)), center + rng.uniform(-.048, .048))


def arrange():
    if not (len(MELODY) == len(PIANO) == SECONDS / BAR_SECONDS and
            SECONDS_PER_BEAT == 60 / BPM):
        raise ValueError("The notated bars must match the cue sheet and sampler tempo.")
    rng = np.random.default_rng(365162)
    return {
        "melody": list(notation("melody", "piano", enumerate(MELODY, 1), rng)),
        "keys": list(notation("keys", "piano", enumerate(PIANO, 1), rng)),
        "viola": list(notation("viola", "viola", VIOLA, rng)),
        "cello": list(notation("cello", "cello", CELLO, rng)),
        "zither": list(notation("zither", "zither", ZITHER, rng)),
    }


def add(target, when, sound):
    """Place audio on the linear picture timeline, with no wrap at the end."""
    start = round(when * SR)
    if not 0 <= start < len(target):
        raise ValueError(f"Cue at {when} seconds is outside the picture.")
    size = min(len(sound), len(target) - start)
    target[start:start + size] += sound[:size]


def music_performance():
    dry = np.zeros((FRAMES, 2), dtype=np.float32)
    room_send = np.zeros_like(dry)
    sampler = Sampler()
    score = arrange()
    for part, notes in score.items():
        fader, wet, low, high, _ = MIX[part]
        track = np.zeros_like(dry)
        for note in notes:
            voice = sampler.voice(note)
            if part in ("cello", "viola"):
                # Rounded bow attacks let the sampled vibrato gather naturally.
                attack = min(len(voice), round(SR * (.24 if note.duration > 2 else .14)))
                voice[:attack] *= np.sin(np.linspace(0, pi / 2, attack, dtype=np.float32))[:, None]
            add(track, note.beat * SECONDS_PER_BEAT, voice)
            if len(sampler.cache) > 28:
                del sampler.cache[next(iter(sampler.cache))]
        track = filter_at(filter_at(track, low, "highpass"), high, "lowpass", 1)
        track *= np.float32(gain(fader))
        dry += track
        room_send += track * np.float32(gain(wet))
    del track
    sampler.cache.clear()
    room = hall_impulse()
    for side in range(2):
        feed = room_send[:, side] * .79 + room_send[:, 1 - side] * .21
        dry[:, side] += signal.oaconvolve(feed, room[:, side])[:FRAMES]
    return filter_at(dry, 24, "highpass"), sampler, score


def seconds_axis(duration):
    return np.arange(round(duration * SR), dtype=np.float32) / SR


def envelope(t, attack, release):
    rising = np.sin(np.clip(t / attack, 0, 1) * (pi / 2))
    falling = np.sin(np.clip((t[-1] - t) / release, 0, 1) * (pi / 2))
    return (rising * falling) ** 2


def band_noise(rng, size, low, high):
    noise = rng.standard_normal(size, dtype=np.float32)
    return filter_at(filter_at(noise, low, "highpass"), high, "lowpass")


def sway(t, rng, mean, depth, spacing):
    controls = np.arange(0, t[-1] + spacing, spacing, dtype=np.float32)
    values = rng.uniform(mean - depth, mean + depth, len(controls))
    return np.interp(t, controls, values).astype(np.float32)


def stereo(mono, pan):
    angle = (pan + 1) * pi / 4
    return mono[:, None] * np.array([np.cos(angle), np.sin(angle)], dtype=np.float32)


def breeze(rng, duration, db, pan):
    t = seconds_axis(duration)
    low = band_noise(rng, len(t), 180, 730)
    highs = band_noise(rng, len(t), 1380, 3700)
    motion = sway(t, rng, .67, .32, 1.17)
    shape = envelope(t, min(2.1, duration / 3), min(2.7, duration / 3))
    center = stereo((low * .79 + highs * .22) * motion, pan)
    for side in (0, 1):
        center[:, side] += .27 * band_noise(rng, len(t), 420, 2600) * sway(t, rng, .58, .31, .83)
    return center * (shape * gain(db))[:, None]


def shoreline(rng, duration, db, pan):
    t = seconds_axis(duration)
    ripple = stereo(band_noise(rng, len(t), 580, 1680) * sway(t, rng, .43, .24, .36), pan)
    start = rng.uniform(.08, .31)
    while start < duration - .45:
        size = rng.uniform(.057, .29)
        x = seconds_axis(size)
        shape = envelope(x, rng.uniform(.022, .043), size * .62)
        splash = band_noise(rng, len(x), rng.uniform(610, 1320), rng.uniform(2200, 4430))
        splash *= shape * rng.uniform(.17, .64)
        add(ripple, start, stereo(splash, np.clip(pan + rng.uniform(-.31, .31), -.7, .7)))
        start += rng.uniform(.095, .57)
    return ripple * (envelope(t, 1.05, 1.4) * gain(db))[:, None]


def bird(rng, duration, start_hz, sweep, db, pan):
    t = seconds_axis(duration)
    x = t / t[-1]
    hz = start_hz + sweep * (np.maximum(np.sin(pi * x), 0) ** 1.1 - .60 * x)
    hz += 56 * np.sin(2 * pi * (17 * t + 21 * t * t))
    phase = (2 * pi / SR) * np.cumsum(hz, dtype=np.float64)
    tone = (.77 * np.sin(phase) + .19 * np.sin(2.0 * phase + .16 * np.sin(93 * t))
            + .12 * band_noise(rng, len(t), 1700, 4800))
    mono = tone.astype(np.float32) * envelope(t, duration * .24, duration * .56) * gain(db)
    sound = stereo(mono, pan)
    echo = np.zeros((len(t) + SR // 20, 2), dtype=np.float32)
    echo[:len(t)] = sound
    echo[-len(t):] += sound[:, ::-1] * .16
    return echo


def bell(rng, db, pan, length):
    # An imagined air-softened bronze body from detuned modes, plus outdoor
    # reflections. The picture alone does not establish that this clock rings.
    t = seconds_axis(length)
    ring = np.zeros_like(t)
    for hz, strength, decay in (
        (164.20, .30, 1.36), (329.71, .33, 1.11), (391.85, .245, .86),
        (492.82, .14, .94), (651.40, .080, .53), (1047.31, .044, .29),
        (1278.65, .022, .19),
    ):
        phase = rng.uniform(-pi, pi)
        tone = np.sin(2 * pi * hz * t + phase) + .20 * np.sin(2 * pi * (hz + .81) * t - phase)
        ring += strength * tone * np.exp(-t / decay)
    shape = envelope(t, .061, min(1.22, length / 3))
    softly = filter_at(ring * shape, 1130, "lowpass")
    result = stereo(softly, pan)
    for delay, amount, echo_pan in ((.104, .29, .29), (.176, .18, -.40), (.288, .10, .52)):
        offset = round(delay * SR)
        result[offset:] += stereo(softly[:-offset], echo_pan) * amount
    return result * np.float32(gain(db))


def soundscape():
    rng = np.random.default_rng(598071)
    layer = np.zeros((FRAMES, 2), dtype=np.float32)
    for start, end, db, pan in (
        (.0, 12.1, -31, -.12), (12.0, 20.6, -34, .25), (28.9, 49.6, -35, -.28),
        (54.4, 65.6, -33, .10), (64.1, 76.3, -28, -.10), (73.9, 81.5, -29, .19),
        (81.5, 90.0, -36, .12),
    ):
        add(layer, start, breeze(rng, end - start, db, pan))
    for start, end, db, pan in ((23.2, 31.4, -26, .32), (49.2, 55.8, -26, -.32),
                                (84.15, 90.0, -27, .27)):
        add(layer, start, shoreline(rng, end - start, db, pan))
    for start, duration, hz, sweep, db, pan in (
        (13.37, .134, 2200, -500, -36.5, -.47), (13.59, .186, 2350, 730, -39, -.42),
        (67.19, .129, 2570, -400, -37.5, .53), (67.36, .097, 2970, 840, -40, .48),
        (67.58, .177, 2270, 510, -40, .53),
    ):
        add(layer, start, bird(rng, duration, hz, sweep, db, pan))
    add(layer, 80.86, bell(rng, -32.8, -.15, 4.4))
    add(layer, 83.37, bell(rng, -34.8, -.13, 4.47))
    return filter_at(layer, 98, "highpass")


def fade_edges(wave, end_seconds):
    # Preserve the final chord's natural decay before tapering the remaining room.
    head = round(.045 * SR)
    tail = round(end_seconds * SR)
    wave[:head] *= np.sin(np.linspace(0, pi / 2, head, dtype=np.float32))[:, None] ** 2
    wave[-tail:] *= np.cos(np.linspace(0, pi / 2, tail, dtype=np.float32))[:, None] ** 2


def sample_sources(sampler):
    """Check the cached takes and both pinned license texts against the manifest."""
    inventory = json.loads((HERE / "sample_manifest.json").read_text())
    checks = sorted((entry for entry in inventory
                     if entry["file"] in sampler.usage or entry["instrument"] == "license"),
                    key=lambda entry: entry["file"])
    if {item["file"] for item in checks if item["instrument"] != "license"} != set(sampler.usage):
        raise ValueError("The sampler used a take outside the pinned manifest.")
    if {item["source"] for item in checks if item["instrument"] == "license"} != set(REPOS):
        raise ValueError("A license file is absent from the pinned manifest.")
    for entry in checks:
        path = BANK / entry["file"]
        blob = hashlib.sha1(f"blob {path.stat().st_size}\0".encode(), usedforsecurity=False)
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                blob.update(chunk)
        if blob.hexdigest() != entry["blob"]:
            raise ValueError(f"Sample or license checksum mismatch for {path}.")
    return {
        "verified_takes_by_instrument": dict(Counter(e["instrument"] for e in checks if e["instrument"] != "license")),
        "license_urls": [f"https://github.com/{repo}/blob/{version}/LICENSE" for repo, version in REPOS.values()],
        "takes": [e["file"] for e in checks],
    }


def ffmpeg(*args):
    return subprocess.run(
        [str(FFMPEG), "-hide_banner", "-nostdin", "-nostats", "-cpucount", "2",
         "-threads", "1", "-filter_threads", "1", *map(str, args)],
        capture_output=True, check=True,
    )


def meter(path):
    result = ffmpeg("-i", path, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                    "-f", "null", "-")
    raw = json.loads(re.search(r'\{\s*"input_i".+?\}', result.stderr.decode(), re.S)[0])
    return {name: float(raw[key]) for name, key in (("lufs_i", "input_i"),
            ("dbtp", "input_tp"), ("lra_lu", "input_lra"))}


def write_wavs(folder, music, environment, scalar):
    # Dither each stem at 24-bit precision. The integer sum is written directly
    # as mix.wav, so adding the distributed stems reconstructs every sample.
    rng = np.random.default_rng(64179)
    scale = np.float32(2 ** 23)
    with (sf.SoundFile(folder / "music.wav", "w", SR, 2, "PCM_24") as notes,
          sf.SoundFile(folder / "environment.wav", "w", SR, 2, "PCM_24") as air,
          sf.SoundFile(folder / "mix.wav", "w", SR, 2, "PCM_24") as mix):
        for start in range(0, FRAMES, SR):
            region = slice(start, start + SR)
            weights = scalar[region] * scale
            quantized = []
            for wave, handle in ((music, notes), (environment, air)):
                block = wave[region] * weights
                dither = rng.random(block.shape, dtype=np.float32) - rng.random(block.shape, dtype=np.float32)
                stem = np.rint(block + dither).astype(np.int32)
                if np.max(np.abs(stem)) >= scale:
                    raise ValueError("A 24-bit stem would clip.")
                handle.write(stem << 8)
                quantized.append(stem)
            combined = quantized[0] + quantized[1]
            if np.max(np.abs(combined)) >= scale:
                raise ValueError("The 24-bit sum would clip.")
            mix.write(combined << 8)


def mastering(folder, music, environment):
    mix = music + environment
    premix = folder / "meter-input.wav"
    sf.write(premix, mix, SR, subtype="FLOAT")
    initial = meter(premix)
    adjustment = TARGET_LUFS - initial["lufs_i"]
    mix *= np.float32(gain(adjustment))
    unguarded = mix.copy()
    guard_db = peak_guard(mix, gain(TARGET_PEAK - .15))
    # Recover the linked gain curve from whichever channel has the larger
    # magnitude. Both channels and both stems receive exactly the same gain.
    dominant = (np.abs(unguarded[:, 1]) > np.abs(unguarded[:, 0])).astype(np.intp)
    frames = np.arange(FRAMES)
    old = unguarded[frames, dominant]
    curve = np.divide(mix[frames, dominant], old, out=np.ones_like(old), where=old != 0)
    scalar = curve[:, None] * np.float32(gain(adjustment))
    write_wavs(folder, music, environment, scalar)
    true_peak = meter(folder / "mix.wav")["dbtp"]
    safety_trim = min(0.0, TARGET_PEAK - true_peak - .05)
    if safety_trim < 0:
        write_wavs(folder, music, environment, scalar * np.float32(gain(safety_trim)))
    premix.unlink()
    return {"raw_mix": initial, "gain_db": round(adjustment, 2),
            "max_linked_peak_reduction_db": round(guard_db, 2), "true_peak_trim_db": round(safety_trim, 2)}


def dbfs(value):
    return round(float(20 * np.log10(max(1e-12, value))), 2)


def rms(value):
    return float(np.sqrt(np.mean(value ** 2, dtype=np.float64)))


def verify(folder):
    files = {name: folder / f"{name}.wav" for name in ("music", "environment", "mix")}
    measurements = {}
    for name, path in files.items():
        info = sf.info(path)
        fmt = (info.frames, info.samplerate, info.channels, info.subtype)
        if fmt != (FRAMES, SR, 2, "PCM_24"):
            raise ValueError(f"{name}: unexpected audio format {fmt}.")
        measured = meter(path)
        if measured["dbtp"] > -1.5 or not np.isfinite(list(measured.values())).all():
            raise ValueError(f"{name}: unsafe or invalid meter {measured}.")
        measurements[name] = measured
    if abs(measurements["mix"]["lufs_i"] - TARGET_LUFS) > .4:
        raise ValueError(f"Out-of-range integrated loudness: {measurements['mix']}.")

    blend, _ = sf.read(files["mix"], dtype="int32")
    music, _ = sf.read(files["music"], dtype="int32")
    environment, _ = sf.read(files["environment"], dtype="int32")
    if not np.array_equal((music >> 8) + (environment >> 8), blend >> 8):
        raise ValueError("The separately encoded stems do not reconstruct the mix.")
    fact = np.float32(2 ** -31)
    audio = blend.astype(np.float32) * fact
    one_second = tuple(map(rms, audio.reshape(-1, SR, 2)))
    mono_loss = dbfs(rms(audio.mean(axis=1))) - dbfs(rms(audio))
    if min(one_second[:-1]) < gain(-51) or mono_loss < -2.8:
        raise ValueError("Unexpected silence or excessive mono-fold reduction.")
    peak = dbfs(float(np.max(np.abs(audio))))
    final = dbfs(rms(audio[-SR // 40:]))
    if peak >= 0 or final > -65:
        raise ValueError(f"Unexpected sample peak or audible end boundary: {peak}, {final}.")

    cuts = []
    for index, shot in enumerate(SHOTS):
        start, stop = index * 5 * SR, (index + 1) * 5 * SR
        item = {"time_sec": [index * 5, (index + 1) * 5], "picture": shot,
                "mix_rms_dbfs": dbfs(rms(audio[start:stop])),
                "environment_rms_dbfs": dbfs(rms(environment[start:stop].astype(np.float32) * fact))}
        if not start:
            cuts.append(item)
            continue
        delta = np.max(np.abs(np.diff(audio[start - 240:start + 240], axis=0)), axis=1)
        edge = delta[239]
        nearby = np.r_[delta[:239], delta[240:]]
        if edge > max(.0012, 1.6 * np.percentile(nearby, 99)):
            raise ValueError(f"Possible click at the {start / SR:g}-second picture cut.")
        cuts.append(item)
    return dict(seconds=SECONDS, sample_rate=SR, channels=2, subtype="PCM_24", frames=FRAMES,
                stems_reconstruct_exactly=True, mix_sample_peak_dbfs=peak, mono_fold_db=round(mono_loss, 2),
                end_25ms_rms_dbfs=final, loudness=measurements, picture_cues=cuts)


def preview(folder):
    duration = SECONDS - PREVIEW_START
    destination = folder / "preview.mp3"
    ffmpeg("-y", "-ss", PREVIEW_START, "-i", folder / "mix.wav", "-t", duration,
           "-af", "afade=in:d=0.38,volume=-0.65dB", "-codec:a", "libmp3lame", "-q:a", "2",
           "-metadata", "title=沿路看民大 · 试听", destination)
    pcm = ffmpeg("-i", destination, "-acodec", "pcm_s24le", "-f", "s24le", "-").stdout
    if len(pcm) != round(duration * SR) * 2 * 3:
        raise ValueError("The MP3 preview did not decode to the intended duration.")
    metrics = meter(destination)
    if metrics["dbtp"] > -1.5:
        raise ValueError("The encoded MP3 exceeded the true-peak ceiling.")
    return {"source_range_sec": [PREVIEW_START, SECONDS], "decoded_seconds": duration, **metrics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Re-check delivered WAVs without rendering.")
    args = parser.parse_args()
    if args.verify:
        print(json.dumps(verify(OUT), ensure_ascii=False, indent=2))
        return
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".render-", dir=OUT) as staging:
        folder = Path(staging)
        music, sampler, score = music_performance()
        sources = sample_sources(sampler)
        environment = soundscape() * np.float32(gain(-1.0))
        fade_edges(music, 1.19)
        fade_edges(environment, .96)
        processing = mastering(folder, music, environment)
        report = verify(folder)
        report["preview"] = preview(folder)
        report["mastering"] = processing
        report["sample_sources"] = sources
        report["score"] = {"bpm": BPM, "meter": "4/4", "bars": len(MELODY),
                           "played_events": {part: len(notes) for part, notes in score.items()}}
        (folder / "qa.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
        for name in ("music.wav", "environment.wav", "mix.wav", "preview.mp3", "qa.json"):
            (folder / name).replace(OUT / name)
    print(json.dumps(report["loudness"], indent=2), flush=True)


if __name__ == "__main__":
    main()
