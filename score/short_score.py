"""Render and verify the standalone 90-second 《循光归来 · 随行版》.

Run from the project with .tools/env/bin/python -B score/short_score.py.
This uses the existing sample cache read-only, and only writes work/short-score/.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

# Set these before loading NumPy, SciPy or the original sampler. One numeric
# worker leaves headroom for the concurrent video render. FFmpeg also runs
# with one audio/filter worker and an explicit two-CPU budget.
sys.dont_write_bytecode = True
for variable in (
    "OMP_NUM_THREADS", "OMP_THREAD_LIMIT", "VECLIB_MAXIMUM_THREADS",
    "OPENBLAS_NUM_THREADS", "BLIS_NUM_THREADS", "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ[variable] = "1"

import numpy as np
from scipy import signal
import soundfile as sf

from check_audio import check_cut, peak_db, stereo_correlation
from render import (
    BANK, FFMPEG, HERE, SR, Sampler, duration_frames, filter_at,
    gain, hall_impulse, level, peak_guard, wrap_add,
)
from short_parts import BEATS_PER_BAR, BPM, BARS, CUES, PICTURE_HITS, compose

OUT = HERE.parent / "work" / "short-score"
MUSIC = OUT / "music.wav"
BEAT_FRAMES = SR * 60 // BPM
FRAMES = len(BARS) * BEAT_FRAMES * BEATS_PER_BAR
TARGET_LUFS = -17.05
MAX_TRUE_PEAK = -2.0
CACHE_LIMIT = 40
PAD = SR // 2

# Dry fader and room-send level in dB, low/high filter turnovers, stereo
# multiplier for side information. Keep the hook readable on a phone.
BUSES = {
    "lead": (0.0, -17.2, 97, 12300, .79),
    "keys": (-3.0, -20.0, 36, 11300, .86),
    "plucks": (-5.0, -15.0, 175, 8800, .92),
    "counter": (-5.0, -15.0, 117, 8200, .90),
    "bed": (-8.4, -17.2, 112, 6850, .96),
    "short_bow": (-9.3, -20.5, 130, 6700, .94),
    "bass": (-7.8, -26.0, 36, 3050, .58),
    "drums": (-5.6, -23.5, 35, 7050, .90),
}


def periodic_filter(wave, lo, hi=None):
    x = np.concatenate((wave[-PAD:], wave), axis=0)
    x = filter_at(x, lo, "highpass")
    if hi is not None:
        x = filter_at(x, hi, "lowpass", 1)
    return x[PAD:]


def room_signal(sends):
    impulse = hall_impulse()
    room = np.empty_like(sends)
    # Fold the overlap at frame FRAMES onto frame zero for an exact period.
    for side in (0, 1):
        feed = sends[:, side] * .81 + sends[:, 1 - side] * .19
        wet = signal.oaconvolve(feed, impulse[:, side], mode="full")
        room[:, side] = wet[:FRAMES]
        room[:len(wet) - FRAMES, side] += wet[FRAMES:]
    return room


def cue_audio(wave, start, end):
    return wave[start * BEAT_FRAMES * BEATS_PER_BAR:end * BEAT_FRAMES * BEATS_PER_BAR]


def mix(notes):
    sampler = Sampler()
    dry = np.zeros((FRAMES, 2), dtype="float32")
    sends = np.zeros_like(dry)
    analytics = {}

    for part, (fader, send_level, hp, lp, width) in BUSES.items():
        stem = np.zeros_like(dry)
        events = [note for note in notes if note.part == part]
        for note in events:
            wrap_add(stem, duration_frames(note.beat) % FRAMES, sampler.voice(note))
            if len(sampler.cache) > CACHE_LIMIT:
                del sampler.cache[next(iter(sampler.cache))]
        stem = periodic_filter(stem, hp, lp)
        mid = stem.mean(axis=1)
        stem *= np.float32(width)
        stem += mid[:, None] * np.float32(1.0 - width)
        stem *= np.float32(gain(fader))
        if part == "lead":
            peak_guard(stem, .56, ratio=1.86)
        dry += stem
        sends += stem * np.float32(gain(send_level))
        analytics[part] = {
            "events": len(events),
            "rms_dbfs": level(stem),
            "peak_dbfs": peak_db(np.max(abs(stem))),
            "rms_by_cue_dbfs": {cue: level(cue_audio(stem, start, end))
                               for start, end, cue in CUES},
        }
        print(f"{part:10} {len(events):3} notes  {level(stem):6.2f} dBFS RMS", flush=True)
    sampler.cache.clear()
    wet = room_signal(sends)
    analytics["room"] = {"rms_dbfs": level(wet)}
    dry += wet
    return periodic_filter(dry, 25), analytics, sampler


def verify_bank(sampler):
    """Compare the recordings actually used against the cached upstream manifest."""
    manifest = json.loads((HERE / "sample_manifest.json").read_text())
    indexed = {record["file"]: record for record in manifest}
    used = set(sampler.usage)
    licenses = [record for record in manifest if record["instrument"] == "license"]
    assert len(licenses) == 2
    used.update(record["file"] for record in licenses)
    counts = {}
    for file in sorted(used):
        record = indexed[file]
        path = BANK / file
        digest = hashlib.sha1(f"blob {path.stat().st_size}\0".encode(), usedforsecurity=False)
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != record["blob"]:
            raise ValueError(f"Cached sample differs from the licensed inventory: {file}")
        if record["instrument"] != "license":
            source = record["source"]
            counts[source] = counts.get(source, 0) + 1
    return counts


def meter(path):
    command = [
        str(FFMPEG), "-hide_banner", "-nostats", "-nostdin", "-cpucount", "2",
        "-filter_threads", "1", "-filter_complex_threads", "1",
        "-threads", "1", "-hwaccel", "none", "-i", str(path),
        "-af", "loudnorm=I=-17:TP=-2:LRA=11:print_format=json",
        "-threads", "1", "-f", "null", "-",
    ]
    process = subprocess.run(command, capture_output=True, text=True, check=True)
    found = re.search(r'\{\s*"input_i".+?\}', process.stderr, re.S)
    if not found:
        raise RuntimeError(f"Could not read FFmpeg loudness results: {process.stderr[-1500:]}")
    result = json.loads(found[0])
    return {
        "integrated_lufs": float(result["input_i"]),
        "true_peak_dbtp": float(result["input_tp"]),
        "loudness_range_lu": float(result["input_lra"]),
    }


def write_pcm(path, wave, attenuation=0.0):
    rng = np.random.default_rng(649031)
    scalar = np.float32(gain(attenuation))
    with sf.SoundFile(path, "w", SR, 2, subtype="PCM_24", format="WAV") as file:
        for start in range(0, len(wave), SR):
            block = wave[start:start + SR]
            a = rng.random(block.shape, dtype="float32")
            b = rng.random(block.shape, dtype="float32")
            file.write(block * scalar + (a - b) / np.float32(8388608))


def master(wave, scratch):
    premaster = scratch / "premaster.wav"
    ready = scratch / "master.wav"
    sf.write(premaster, wave, SR, subtype="FLOAT")
    initial = meter(premaster)
    premaster.unlink()
    adjustment = TARGET_LUFS - initial["integrated_lufs"]
    wave *= np.float32(gain(adjustment))
    limited_db = peak_guard(wave, gain(MAX_TRUE_PEAK - .16))
    write_pcm(ready, wave)
    measured = meter(ready)
    safety_trim = min(0.0, MAX_TRUE_PEAK - .03 - measured["true_peak_dbtp"])
    if safety_trim < 0:
        write_pcm(ready, wave, safety_trim)
        measured = meter(ready)
    return ready, measured, {
        "input": initial, "gain_db": round(adjustment, 2),
        "peak_guard_max_reduction_db": round(limited_db, 2), "true_peak_trim_db": round(safety_trim, 2),
    }


def pitch_margin(mono, note):
    start = duration_frames(note.beat) + round(SR * .035)
    size = min(round(.235 * SR), duration_frames(note.duration) - SR // 12)
    clip = mono[(start + np.arange(size)) % FRAMES]
    fft_size = 32768
    spectrum = abs(np.fft.rfft(clip * np.hanning(len(clip)), n=fft_size))
    fundamental = 440 * 2 ** ((note.pitch - 69) / 12)
    salience = []
    for semitone in (-1, 0, 1):
        slots = fundamental * 2 ** (semitone / 12) / SR * fft_size * np.arange(1, 5)
        peaks = [spectrum[max(1, round(slot * .984)):round(slot * 1.016) + 1].max()
                 for slot in slots]
        salience.append(float(np.dot(peaks, (1, .46, .29, .18))))
    return round(float(20 * np.log10(max(1e-12, salience[1]) / max(1e-12, salience[0], salience[2]))), 2)


def rms_steps(wave):
    """Find the loudest 300-ms region in sliding 50-ms steps."""
    block = SR // 20
    energy = np.square(wave.reshape(-1, block, 2)).mean(axis=(1, 2), dtype="float64")
    windows = np.convolve(energy, np.full(6, 1 / 6), "valid")
    rms_dbfs = 10 * np.log10(np.maximum(windows, 1e-20))
    center = (np.arange(len(windows)) + 3) / 20
    return center, rms_dbfs


def picture_sync(wave, notes, center, envelope):
    markers = {}
    for bar, (beat, name) in PICTURE_HITS.items():
        offset = bar * BEATS_PER_BAR + beat
        frame = duration_frames(offset)
        position = frame / SR
        lead = next((note for note in notes if note.part == "lead" and abs(note.beat - offset) < 1e-9), None)
        assert lead is not None, f"No lead marker at {name}"
        window = (center >= position - .08) & (center <= position + .40)
        nearby = envelope[window]
        maximum = int(nearby.argmax())
        before = wave[frame - SR // 5:frame]
        after = wave[frame:frame + SR // 5]
        markers[name] = {
            "planned_seconds": position, "lead_pitch_midi": lead.pitch,
            "first_200ms_rms_dbfs": level(after), "preceding_200ms_rms_dbfs": level(before),
            "local_300ms_peak_rms_dbfs": round(float(nearby[maximum]), 2),
            "local_300ms_peak_center_seconds": float(center[window][maximum]),
        }
    return markers


def seam_check(wave):
    result = check_cut(wave, FRAMES)
    quarter_second = SR // 4
    doubled = np.concatenate((wave[-quarter_second:], wave[:quarter_second]), axis=0)
    upsampled = signal.resample_poly(doubled, 4, 1, axis=0, window=("kaiser", 9))
    vicinity = SR // 40 * 4
    seam_index = quarter_second * 4
    result["oversampled_peak_near_seam_dbtp"] = peak_db(
        np.max(np.abs(upsampled[seam_index - vicinity:seam_index + vicinity]))
    )
    assert result["step_ratio"] < 1.20, f"Unusual sample-edge step: {result}"
    assert abs(result["before_50ms_rms_dbfs"] - result["after_50ms_rms_dbfs"]) < 7, result
    assert result["oversampled_peak_near_seam_dbtp"] < -2.0, result
    return result


def verify(path, notes, measured=None):
    info = sf.info(path)
    assert (info.format, info.subtype, info.samplerate, info.channels, info.frames) == (
        "WAV", "PCM_24", 48000, 2, 4320000
    ), info
    wave, _ = sf.read(path, dtype="float32", always_2d=True)
    assert np.isfinite(wave).all() and np.max(np.abs(wave)) < 1.0, "Invalid samples"
    measured = meter(path) if measured is None else measured
    assert abs(TARGET_LUFS - measured["integrated_lufs"]) <= .5, measured
    assert measured["true_peak_dbtp"] <= MAX_TRUE_PEAK, measured

    mono = wave.mean(axis=1)
    mono_loss = round(level(mono) - level(wave), 2)
    assert mono_loss > -3.0, f"Unexpected loss in mono: {mono_loss} dB"
    seam = seam_check(wave)
    seconds = [level(block) for block in wave.reshape(-1, SR, 2)]
    assert min(seconds) > -48.0, "Unintended silence or an incomplete render"

    lead = [note for note in notes if note.part == "lead"]
    hook = [pitch_margin(mono, note) for note in lead[:4]]
    assert [note.pitch for note in lead[:4]] == [69, 74, 76, 78] and duration_frames(lead[0].beat) == 4800
    center, envelope = rms_steps(wave)
    sections = []
    for start, end, cue in CUES:
        section = cue_audio(wave, start, end)
        begin_sec, end_sec = start * 240 / BPM, end * 240 / BPM
        eligible = [n for n in lead if start * 4 <= n.beat < end * 4 and n.duration >= .54]
        margins = [pitch_margin(mono, n) for n in eligible]
        edge = check_cut(wave, start * BEAT_FRAMES * BEATS_PER_BAR) if start else None
        sections.append({
            "cue": cue, "bars": [start + 1, end], "seconds": [begin_sec, end_sec],
            "rms_dbfs": level(section), "peak_dbfs": peak_db(np.max(abs(section))),
            "stereo_correlation": stereo_correlation(section),
            "lead_pitch_count": len(eligible), "dominant_expected_pitch": sum(m >= 0 for m in margins),
            "median_margin_to_adjacent_semitones_db": round(float(np.median(margins)), 2),
            "close_pitch_windows": [{"seconds": round(n.beat * 60 / BPM, 4), "midi": n.pitch, "margin_db": m}
                                    for n, m in zip(eligible, margins, strict=True) if m < 0],
            "incoming_picture_edge": edge,
        })

    hz, energy = signal.welch(mono, fs=SR, nperseg=8192)
    bands = {"30-80": (30, 80), "80-250": (80, 250), "250-2000": (250, 2000),
             "2000-5000": (2000, 5000), "5000-16000": (5000, 16000)}
    spectrum = {name: round(100 * float(energy[(hz >= lo) & (hz < hi)].sum() / energy.sum()), 2)
                for name, (lo, hi) in bands.items()}
    markers = picture_sync(wave, notes, center, envelope)
    high = envelope.argmax()
    with path.open("rb") as audio_file:
        digest = hashlib.file_digest(audio_file, "sha256").hexdigest()
    return {
        "title": "循光归来 · 随行版", "sha256": digest, "format": "WAV PCM_24",
        "channels": info.channels, "sample_rate_hz": info.samplerate, "sample_frames": info.frames,
        "duration_seconds": info.duration, "tempo_bpm": BPM, "meter": "4/4", "bars": len(BARS),
        "samples_per_beat": BEAT_FRAMES, **measured, "sample_peak_dbfs": peak_db(np.max(abs(wave))),
        "mono_fold_rms_change_db": mono_loss, "stereo_correlation": stereo_correlation(wave),
        "rms_per_second_range_dbfs": [min(seconds), max(seconds)],
        "first_theme_note_seconds": duration_frames(lead[0].beat) / SR,
        "first_motif_pitch_margin_db": hook, "mono_band_energy_percent_hz": spectrum,
        "loudest_300ms": {"center_sec": float(center[high]), "rms_dbfs": round(float(envelope[high]), 2)},
        "picture_hits": markers, "sections": sections, "loop_join": seam,
    }


def print_checks(report):
    print(f'{report["duration_seconds"]:.3f}s | {report["integrated_lufs"]:.2f} LUFS-I | '
          f'{report["true_peak_dbtp"]:.2f} dBTP | {report["loudness_range_lu"]:.2f} LU LRA | '
          f'mono {report["mono_fold_rms_change_db"]:+.2f} dB')
    for section in report["sections"]:
        print(f'{section["cue"]:>12} {str(section["seconds"]):>14} '
              f'{section["rms_dbfs"]:6.2f} dBFS RMS  pitch '
              f'{section["dominant_expected_pitch"]}/{section["lead_pitch_count"]}')
    print("Picture accents", report["picture_hits"])
    print("Loudest 300 ms", report["loudest_300ms"])
    print("Loop join", report["loop_join"])
    print("SHA-256", report["sha256"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Check the existing WAV without writing anything.")
    args = parser.parse_args()
    assert FRAMES == 4320000 and len(BARS) == 36 and BPM == 96
    notes = compose()
    assert all(0 <= event.beat < 144 and event.duration > 0 for event in notes)
    if args.verify:
        print_checks(verify(MUSIC, notes))
        return

    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".short-score-", dir=OUT) as directory:
        scratch = Path(directory)
        wave, buses, sampler = mix(notes)
        sources = verify_bank(sampler)
        staged_wave, metered, processing = master(wave, scratch)
        del wave
        report = verify(staged_wave, notes, metered)
        report["mastering"] = processing
        report["mix_buses"] = buses
        report["used_recordings_by_source"] = sources
        report["max_transposition_semitones"] = {inst: max(steps) for inst, steps in sampler.banked.items()}
        staged_report = scratch / "qa.json"
        staged_report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        staged_wave.replace(MUSIC)
        staged_report.replace(OUT / "qa.json")
    print_checks(report)
    print(MUSIC, flush=True)


if __name__ == "__main__":
    main()
