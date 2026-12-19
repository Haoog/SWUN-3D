"""Render the original score into a 24-bit, sample-accurate stereo WAV."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
from math import gcd
from pathlib import Path
import re
import subprocess

import numpy as np
from scipy import ndimage, signal
import soundfile as sf

from composition import BPM, CUES, write_score
from fetch_samples import BANK, HERE, midi

SR = 48000
SECONDS_PER_BEAT = 60 / BPM
N = 180 * SR
FFMPEG = HERE.parent / ".tools" / "ffmpeg"
OUT = BANK.parent / "music.wav"
TARGET_I = -17.15
MAX_TP = -2.0
BOWED = {"violin", "viola", "cello", "bass"}

# Relative fader and hall send in dB, and high-pass turnover in Hz.
BUS = {
    "lead": (0, -16, 102),
    "piano": (-2.5, -21, 39),
    "detail": (-4, -15, 190),
    "singing": (-5.7, -14, 145),
    "strings": (-8.8, -17.5, 120),
    "short_bow": (-9.8, -17.5, 120),
    "bass": (-7.4, -25, 38),
    "drums": (-4.8, -22, 33),
}

# Voice parameters: release seconds, native stereo width, nominal level,
# high/low cut frequencies. Each sound uses actual waveform dynamics.
VOICE = {
    "piano": (.67, .69, .115, 26, 13500),
    "zither": (.56, .62, .105, 125, 9700),
    "violin": (.30, .56, .123, 147, 9100),
    "viola": (.34, .61, .111, 100, 7900),
    "cello": (.32, .60, .110, 63, 8000),
    "spiccato": (.22, .60, .097, 69, 7750),
    "bass": (.25, .24, .090, 33, 3100),
    "kick": (.18, .15, .099, 33, 3100),
    "snare": (.27, .47, .070, 125, 7900),
    "tom": (.22, .50, .101, 65, 6000),
    "hat": (.11, .35, .027, 2900, 10400),
    "swell": (.67, .80, .037, 550, 10800),
    "cymbal": (.79, .80, .036, 470, 9400),
}


def gain(db):
    return 10 ** (db / 20)


def rms(data):
    return np.sqrt(np.mean(np.square(data), dtype=np.float64))


def level(data):
    return round(float(20 * np.log10(max(rms(data), 1e-12))), 2)


def filter_at(samples, hz, kind, order=2):
    sos = signal.butter(order, hz, btype=kind, fs=SR, output="sos").astype("float32")
    return signal.sosfilt(sos, samples, axis=0)


def duration_frames(beats):
    return round(beats * SECONDS_PER_BEAT * SR)


@dataclass(frozen=True)
class Recording:
    file: str
    instrument: str
    root: int
    layer: int


def detect_tuning(samples, root, bowed):
    """Tune around the verified sample label using a harmonic-spectrum search."""
    start = round(SR * (.25 if bowed else .09))
    mono = samples[start : start + SR // 2].mean(axis=1)
    if len(mono) < SR // 8:
        return 0.0
    fft_size = 2**18
    fft = abs(np.fft.rfft(mono * np.hanning(len(mono)), n=fft_size))
    base = 440 * 2 ** ((root - 69) / 12)
    cent_grid = np.arange(-46, 46.1)
    partials = np.arange(1, 8)[:, None]
    bins = base * (2 ** (cent_grid / 1200)) * partials * fft_size / SR
    harmonics = np.interp(bins.ravel(), np.arange(len(fft)), fft).reshape(bins.shape)
    power = np.sum(harmonics / np.sqrt(partials), axis=0)
    return float(cent_grid[np.argmax(power)])


class Sampler:
    def __init__(self):
        inventory = json.loads((HERE / "sample_manifest.json").read_text())
        self.instruments = defaultdict(list)
        for asset in inventory:
            inst = asset["instrument"]
            if inst not in VOICE:
                continue
            root = midi(asset["label"]) + 12 if "label" in asset else 0
            self.instruments[inst].append(Recording(asset["file"], inst, root, asset.get("layer", 0)))
        self.cache = {}
        self.nearest = {}
        self.usage = defaultdict(int)
        self.banked = defaultdict(list)
        self.tunings = {}

    def select(self, event):
        inst = event.instrument
        takes = self.instruments[inst]
        if inst == "swell":
            return takes[event.variant]
        if not event.pitch:
            if inst == "kick":
                group = min(2, (event.velocity >= 57) + (event.velocity >= 73))
            else:
                group = (event.velocity >= 60) if inst in ("snare", "tom") else (event.velocity >= 50 and inst == "hat")
            first = int(group) * 2 if len(takes) > 2 else 0
            return takes[first + event.variant % 2]

        # Pick the layer after choosing the closest pitch. Where they exist,
        # alternate recorded round robins and let MIDI velocity vary level.
        key = (inst, event.pitch)
        if key not in self.nearest:
            distance = min(abs(take.root - event.pitch) for take in takes)
            # Consistent mapping for shared pitches across dynamics, with upsampling
            # used only if it ties the closest sample above the target key.
            root = min(take.root for take in takes if abs(take.root - event.pitch) == distance)
            self.nearest[key] = [take for take in takes if take.root == root]
        eligible = self.nearest[key]
        layers = sorted(set(take.layer for take in eligible))
        if inst == "piano":
            preferred = 1 if event.velocity < 57 else 2 if event.velocity < 77 else 3
        elif inst == "zither":
            preferred = 1 if event.velocity < 69 else 2
        else:
            preferred = layers[-1] if event.velocity >= (64 if inst in BOWED else 60) else layers[0]
        layer = min(layers, key=lambda item: abs(preferred - item))
        candidates = [take for take in eligible if take.layer == layer]
        return candidates[event.variant % len(candidates)]

    def load(self, take):
        if take in self.cache:
            return self.cache[take]
        inst = take.instrument
        max_seconds = 12 if inst == "swell" else 5.8
        path = BANK / take.file
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path}. Run score/fetch_samples.py first.")
        with sf.SoundFile(path) as handle:
            native = handle.samplerate
            source = handle.read(round(native * max_seconds), dtype="float32", always_2d=True)
        if native != SR:
            step = gcd(native, SR)
            source = signal.resample_poly(source, SR // step, native // step, axis=0, window=("kaiser", 8))
        _, _, _, hp, lp = VOICE[inst]
        centered = filter_at(filter_at(source, hp, "highpass"), lp, "lowpass")
        active = np.max(abs(centered), axis=1)
        # Existing hard edit on the recorded stroke is kept intact, but offsets
        # from the recording session are removed. Swells keep their full lead-in.
        if inst != "swell":
            floor = max(2e-5, np.max(active[:SR // 2]) * (.075 if inst in BOWED else .04))
            onset = int(np.argmax(active > floor))
            before = round(SR * (.022 if inst in BOWED else .002))
            centered = centered[max(0, onset - before):].copy()
        sustain = inst in BOWED
        if sustain:
            cal = centered[round(.30 * SR):round(.92 * SR)]
        elif inst == "swell":
            span = (np.abs(centered[:5 * SR]).max(axis=1)).argmax()
            cal = centered[max(0, span - SR // 5):span + SR // 4]
        else:
            cal = centered[:int(SR * (.32 if inst == "piano" else .19))]
        normalization = max(float(rms(cal)), .00019)
        cents = detect_tuning(centered, take.root, sustain) if take.root and inst != "spiccato" else 0.0
        # Keep a few cents of live variation in the bows.
        correction = .76 if sustain else .90
        tune = max(-34., min(34., correction * cents))
        if take.root:
            self.tunings[take.file] = (take.root, cents, round(tune, 2))
        self.cache[take] = (centered, normalization, tune)
        return self.cache[take]

    def voice(self, event):
        take = self.select(event)
        source, normalization, tuning = self.load(take)
        inst = event.instrument
        release, width, amplitude, _, _ = VOICE[inst]
        self.usage[take.file] += 1
        self.banked[inst].append(abs(take.root - event.pitch))
        if inst in BOWED:
            detune = ((event.variant % 5) - 2) * .75
        else:
            detune = 0
        step = 2 ** ((event.pitch - take.root + (detune - tuning) / 100) / 12)
        played = duration_frames(event.duration)
        full = min(played + round(release * SR), int((len(source) - 1) / step))
        # Cubic interpolation on a band-limited source. Large transpositions
        # are rare because the sound library spans the score's actual register.
        frames = np.arange(full, dtype=np.float64) * step
        idx = frames.astype(np.intp)
        frac = (frames - idx).astype("float32")[:, None]
        a, b = source[idx], source[idx + 1]
        before = source[np.maximum(idx - 1, 0)]
        after = source[np.minimum(idx + 2, len(source) - 1)]
        y = a + .5 * frac * (b - before + frac * (2 * before - 5 * a + 4 * b - after
                             + frac * (3 * (a - b) + after - before)))

        if y.shape[1] == 1:
            y = np.repeat(y, 2, axis=1)
        else:
            middle = y.mean(axis=1)
            side = .5 * (y[:, 0] - y[:, 1]) * width
            y = np.stack((middle + side, middle - side), axis=1)
        attack = round(SR * (.032 if inst in BOWED else .002))
        y[:attack] *= np.sin(np.linspace(0, np.pi / 2, attack, dtype="float32"))[:, None] ** 2
        if inst in BOWED:
            # Maintain bow energy over the note while shaping each phrase.
            t = np.arange(full, dtype="float32") / max(played, 1)
            y *= (0.83 + .16 * np.sin(np.minimum(t, 1) * np.pi * .82) + .055 * t)[:, None]
        release_start = min(played, full - min(full // 2, round(.10 * SR)))
        decay = np.cos(np.linspace(0, np.pi / 2, full - release_start, dtype="float32"))
        y[release_start:] *= (decay ** (2 if inst in BOWED else 3))[:, None]

        angle = (1 + event.pan) * np.pi / 4
        stereo = np.array([np.cos(angle), np.sin(angle)], dtype="float32") * np.sqrt(np.float32(2))
        velocity_db = (event.velocity - 70) * (.37 if inst == "piano" else .29 if inst in BOWED else .33)
        # Partial level calibration retains the quieter and louder acoustic
        # layers and avoids exaggerating single samples with very low levels.
        reference = .031 if inst == "piano" else .03
        correction = normalization**.85 * reference**.15
        y *= stereo * (amplitude * gain(velocity_db) / correction)
        return y


def wrap_add(target, index, wave):
    end = index + len(wave)
    if end <= len(target):
        target[index:end] += wave
    else:
        remain = len(target) - index
        target[index:] += wave[:remain]
        target[:len(wave) - remain] += wave[remain:]


def hall_impulse():
    """A small stereo scoring hall, generated deterministically at 48 kHz."""
    rng = np.random.default_rng(93320)
    size = round(SR * 2.5)
    seconds = np.arange(size, dtype="float32") / SR
    response = np.zeros((size, 2), dtype="float32")
    for channel in range(2):
        diffuse = rng.normal(size=size).astype("float32")
        diffuse = filter_at(filter_at(diffuse, 160, "highpass"), 4800, "lowpass")
        time = np.maximum(0, seconds - .035 - .004 * channel)
        slow = np.minimum(time * 17, 1.0) * np.exp(-time * (6.8 + channel * .13))
        dark = filter_at(diffuse, 1700, "lowpass")
        diffuse = diffuse * np.exp(-time * 9.5) + dark
        response[:, channel] = diffuse * slow
        response[:, channel] *= .52 / np.linalg.norm(response[:, channel])
        for ms, amplitude in [(24, .19), (37, -.16), (52, .13), (67, -.105), (83, .087), (103, -.062)]:
            index = round((ms + channel * (3 + ms / 26)) * SR / 1000)
            shape = signal.firwin(13, 6200, fs=SR).astype("float32")
            response[index:index + len(shape), channel] += shape * amplitude
    return response


def make_room(send):
    impulse = hall_impulse()
    room = np.empty_like(send)
    for side in range(2):
        crossfeed = send[:, side] * .79 + send[:, 1 - side] * .21
        tail = signal.oaconvolve(crossfeed, impulse[:, side], mode="full")
        room[:, side] = tail[:N]
        room[:len(tail) - N, side] += tail[N:]
    return room


def mix(notes):
    sampler = Sampler()
    dry = np.zeros((N, 2), dtype="float32")
    sends = np.zeros_like(dry)
    report = {}
    for part, (db, wet, hp) in BUS.items():
        stem = np.zeros_like(dry)
        events = [note for note in notes if note.part == part]
        for note in events:
            wave = sampler.voice(note)
            wrap_add(stem, duration_frames(note.beat) % N, wave)
        pad = SR // 2
        stem = filter_at(np.concatenate((stem[-pad:], stem), axis=0), hp, "highpass")
        # Room/mix instruments sit behind the lead. Roll a little brightness
        # off their edge to leave space for the picture's own sound design.
        if part in ("drums", "short_bow", "strings"):
            stem = filter_at(stem, 6100 if part == "drums" else 6600, "lowpass", 1)
        stem = stem[pad:]
        stem *= gain(db)
        if part == "lead":
            peak_guard(stem, .57, ratio=1.85)
        dry += stem
        sends += stem * gain(wet)
        cue_levels = [level(stem[start * (N // 72):end * (N // 72)])
                      for start, end, _ in CUES]
        report[part] = dict(events=len(events), whole_rms_dbfs=level(stem), cue_rms_dbfs=cue_levels,
                            peak_dbfs=round(float(20 * np.log10(np.max(abs(stem)))), 2))
        print(f"{part:11} {len(events):4} events {level(stem):7.2f} dBFS  {cue_levels}", flush=True)
    reverb = make_room(sends)
    report["hall"] = {"whole_rms_dbfs": level(reverb)}
    dry += reverb
    # Warm low-frequency clearing only. Circular pre-roll seats the HPF before
    # frame zero, including the outgoing tails from the previous repeat.
    pad = SR // 2
    dry = filter_at(np.concatenate((dry[-pad:], dry), axis=0), 26, "highpass")[pad:].copy()
    report["samples_unique"] = len(sampler.usage)
    report["max_transposition_semitones"] = {inst: max(values) for inst, values in sampler.banked.items()}
    report["recording_tuning_cents"] = sampler.tunings
    return dry, report


def measure(path):
    args = [str(FFMPEG), "-hide_banner", "-nostats", "-i", str(path),
            "-af", "ebur128=peak=true", "-f", "null", "-"]
    result = subprocess.run(args, capture_output=True, text=True, check=True)
    summary = result.stderr.rsplit("Summary:", 1)[1]
    i = float(re.search(r"\bI:\s+(-?[\d.]+) LUFS", summary)[1])
    lra = float(re.search(r"\bLRA:\s+([\d.]+) LU", summary)[1])
    peak = float(re.search(r"\bPeak:\s+(-?[\d.]+) dBFS", summary)[1])
    return dict(lufs_i=i, lra_lu=lra, true_peak_dbtp=peak)


def peak_guard(samples, ceiling, ratio=None):
    """Smooth, short lookahead gain, wrapping over the same loop as the music."""
    length = SR // 400
    magnitudes = np.max(abs(samples).reshape((-1, length, 2)), axis=(1, 2))
    immediate = np.minimum(1.0, ceiling / np.maximum(magnitudes, 1e-9))
    if ratio is not None:
        immediate **= 1 - 1 / ratio
    anticipate = np.minimum.reduce([np.roll(immediate, -i) for i in range(5)])
    gains = np.empty(len(anticipate) + 80, dtype="float32")
    value = 1.0
    for i, wanted in enumerate(np.r_[anticipate[-80:], anticipate]):
        value = min(wanted, value + .024 * (1 - value))
        gains[i] = value
    gains = gains[80:]
    if gains.min() < 1.0:
        x = np.arange(len(samples))
        envelope = np.interp(x, np.arange(len(gains) + 1) * length, np.r_[gains, gains[0]])
        samples *= envelope.astype("float32")[:, None]
    return float(-20 * np.log10(gains.min()))


def master(samples, path):
    preliminary = path.with_name(f".{path.stem}-pre-master.wav")
    try:
        sf.write(preliminary, samples, SR, subtype="FLOAT")
        input_loudness = measure(preliminary)
    finally:
        preliminary.unlink(missing_ok=True)
    print(f"Premaster {input_loudness}", flush=True)
    applied = TARGET_I - input_loudness["lufs_i"]
    samples *= np.float32(gain(applied))
    reduction = peak_guard(samples, gain(MAX_TP - .18))
    rng = np.random.default_rng(911831)
    dither = (rng.random(samples.shape, dtype="float32") - rng.random(samples.shape, dtype="float32")) / 8388608
    samples += dither

    temp = path.with_name(f".{path.stem}-ready.wav")
    try:
        sf.write(temp, samples, SR, subtype="PCM_24")
        final = measure(temp)
        if final["true_peak_dbtp"] > MAX_TP:
            samples *= np.float32(gain(MAX_TP - .12 - final["true_peak_dbtp"]))
            sf.write(temp, samples, SR, subtype="PCM_24")
            final = measure(temp)
        if not (-18.0 <= final["lufs_i"] <= -16.0 and final["true_peak_dbtp"] < -1.7):
            raise RuntimeError(f"Master levels outside requested spec: {final}")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    with path.open("rb") as handle:
        sha256 = hashlib.file_digest(handle, "sha256").hexdigest()
    return {**final, "premaster": input_loudness, "gain_db": round(applied, 2),
            "peak_limiting_max_db": round(reduction, 3), "sha256": sha256}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--render-report", type=Path, help="Optional analysis of the score and mix before mastering.")
    args = parser.parse_args()
    notes = write_score()
    wave, report = mix(notes)
    result = master(wave, args.output)
    if args.render_report:
        args.render_report.write_text(json.dumps({**result, "mix": report}, indent=2) + "\n")
    print(f"{args.output}: {N:,} frames, {SR} Hz, stereo PCM 24. {result}", flush=True)


if __name__ == "__main__":
    main()
