"""Inspect the rendered master locally with no playback or external service."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np
from scipy import signal
import soundfile as sf

from composition import BPM, CUES, write_score
from render import FFMPEG, N, OUT, SR, duration_frames, level, rms

CUTS = (0, 20, 40, 60, 90, 110, 130, 145, 160, 180)
BANDS = ((26, 80), (80, 250), (250, 2000), (2000, 5000), (5000, 16000))
FFT_SIZE = 32768


def loudness(path):
    result = subprocess.run(
        [str(FFMPEG), "-hide_banner", "-nostats", "-i", str(path), "-af",
         "loudnorm=I=-17:TP=-2:LRA=10:print_format=json", "-f", "null", "-"],
        text=True, capture_output=True, check=True,
    )
    raw = json.loads(re.search(r'\{\s*"input_i".+?\}', result.stderr, re.S)[0])
    return {"integrated_lufs": float(raw["input_i"]), "true_peak_dbtp": float(raw["input_tp"]),
            "loudness_range_lu": float(raw["input_lra"])}


def stereo_correlation(samples):
    left, right = samples.T
    cross = np.mean(left * right, dtype="float64")
    return round(float(cross / (rms(left) * rms(right))), 3)


def peak_db(value):
    return round(float(20 * np.log10(max(1e-12, value))), 2)


def check_cut(wave, boundary):
    window, edge = SR // 20, SR // 200
    context = wave[(np.arange(-window, window) + boundary) % len(wave)]
    slopes = np.max(abs(np.diff(context, axis=0)), axis=1)
    step = float(slopes[window - 1])
    neighborhoods = np.r_[slopes[window - edge:window - 1], slopes[window:window + edge]]
    local_percentile = float(np.percentile(neighborhoods, 99))
    return dict(
        time_sec=boundary / SR, before_50ms_rms_dbfs=level(context[:window]),
        after_50ms_rms_dbfs=level(context[window:]), boundary_step_dbfs=peak_db(step),
        nearby_step_99th_dbfs=peak_db(local_percentile),
        step_ratio=round(step / max(local_percentile, 1e-12), 3),
    )


def lead_pitch_checks(wave):
    audio = wave.mean(axis=1)
    checks = {}
    for start, end, cue in CUES:
        notes = [note for note in write_score()
                 if note.part == "lead" and start * 4 <= note.beat < end * 4 and note.duration >= .6]
        margins = []
        detail = []
        for note in notes:
            entry = duration_frames(note.beat) + round(SR * .045)
            frames = min(duration_frames(note.duration) - SR // 12, SR // 4)
            x = audio[(entry + np.arange(frames)) % len(audio)]
            spectrum = abs(np.fft.rfft(x * np.hanning(len(x)), n=FFT_SIZE))
            f0 = 440 * 2 ** ((note.pitch - 69) / 12)
            salience = []
            for neighbor in (-1, 0, 1):
                bins = f0 * 2 ** (neighbor / 12) * FFT_SIZE / SR * np.arange(1, 5)
                scores = [np.max(spectrum[max(1, round(bin_ * .983)):round(bin_ * 1.017) + 1])
                          for bin_ in bins]
                salience.append(np.dot(scores, [1., .48, .32, .2]))
            margin = 20 * np.log10(max(1e-12, salience[1]) / max(1e-12, salience[0], salience[2]))
            margins.append(margin)
            if margin < 0:
                detail.append([round(note.beat * 60 / BPM, 3), note.pitch, round(float(margin), 2)])
        checks[cue] = {"checked": len(margins), "pitch_dominant": sum(float(margin) >= 0 for margin in margins),
                       "median_margin_db": round(float(np.median(margins)), 2), "weaker_pitches": detail}
    return checks


def check(path):
    info = sf.info(path)
    assert (info.frames, info.samplerate, info.channels, info.subtype) == (N, SR, 2, "PCM_24"), info
    wave, _ = sf.read(path, dtype="float32", always_2d=True)
    assert np.isfinite(wave).all() and np.max(abs(wave)) < 1.0
    one_second = [level(x) for x in wave.reshape((-1, SR, 2))]
    assert min(one_second) > -65, "An unintended silent or near-silent second"
    metered = loudness(path)
    assert -18 <= metered["integrated_lufs"] <= -16 and metered["true_peak_dbtp"] < -1.7, metered
    gain_in_mono = round(level(wave.mean(axis=1)) - level(wave), 2)
    assert gain_in_mono > -3, "Potential phase loss when folded to mono"
    loop = check_cut(wave, len(wave))
    assert loop["step_ratio"] <= 1.15, "Loop discontinuity exceeds normal local sample variation"
    assert abs(loop["before_50ms_rms_dbfs"] - loop["after_50ms_rms_dbfs"]) < 12
    keys = lead_pitch_checks(wave)
    freqs, energy = signal.welch(wave, fs=SR, nperseg=16384, axis=0)
    power = energy.mean(axis=1)
    band_energy = {f"{lo}-{hi} Hz": round(float(np.sum(power[(freqs >= lo) & (freqs < hi)]) / np.sum(power)) * 100, 2)
                   for lo, hi in BANDS}
    cues = []
    for (start, end), (_, _, cue) in zip(zip(CUTS[:-1], CUTS[1:]), CUES, strict=True):
        region = wave[start * SR:end * SR]
        cues.append(dict(cue=cue, range_seconds=[start, end], rms_dbfs=level(region),
                         peak_dbfs=peak_db(np.max(abs(region))), stereo_corr=stereo_correlation(region),
                         lead_pitch_checks=keys[cue]))
    with path.open("rb") as handle:
        sha = hashlib.file_digest(handle, "sha256").hexdigest()
    return dict(
        sha256=sha, format=f"{info.format} / {info.subtype}", frames=info.frames,
        duration_seconds=info.frames / info.samplerate, sample_rate_hz=SR, channels=2, bpm=BPM, meter="4/4",
        bars=72, samples_per_bar=120000, **metered, sample_peak_dbfs=peak_db(np.max(abs(wave))),
        min_1s_rms_dbfs=min(one_second), max_1s_rms_dbfs=max(one_second),
        stereo_correlation=stereo_correlation(wave), mono_fold_change_db=gain_in_mono,
        channel_dc_mean=wave.mean(axis=0, dtype="float64").tolist(),
        spectrum_energy_pct=band_energy, cues=cues,
        picture_cut_checks=[check_cut(wave, point * SR) for point in CUTS[1:-1]],
        loop_join=loop,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, nargs="?", default=OUT)
    parser.add_argument("--json", type=Path, help="Write the full QA report to this file.")
    args = parser.parse_args()
    report = check(args.audio)
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    print(f'{report["duration_seconds"]:.3f} s, {report["sample_rate_hz"]} Hz, '
          f'{report["integrated_lufs"]:.2f} LUFS, {report["true_peak_dbtp"]:.2f} dBTP, '
          f'{report["loudness_range_lu"]:.2f} LU LRA, mono fold {report["mono_fold_change_db"]:+.2f} dB')
    for cue in report["cues"]:
        pitch = cue["lead_pitch_checks"]
        print(f'{cue["cue"]:>7} {str(cue["range_seconds"]):>11} {cue["rms_dbfs"]:>6.2f} dBFS RMS '
              f'| {pitch["pitch_dominant"]}/{pitch["checked"]} expected lead pitches '
              f'({pitch["median_margin_db"]:+.1f} dB median vs adjacent semitones)')
    print(f'Loop seam: {report["loop_join"]}')
    print(f'SHA256 {report["sha256"]}')


if __name__ == "__main__":
    main()
