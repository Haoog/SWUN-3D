"""《循光归来 · 随行版》. A new 36-bar score at 96 BPM.

Beat offsets are zero-based within their bar. Melody / response tokens are
offset:pitch:gate[:accent], with an optional velocity accent.
"""
from dataclasses import dataclass
import random

from composition import BEATS_PER_BAR, BPM, HARMONY, Note, nearest_octave
from fetch_samples import midi

CUES = (
    (0, 4, "south_gate"),
    (4, 6, "daylight"),
    (6, 10, "lake"),
    (10, 14, "rain"),
    (14, 18, "track"),
    (18, 20, "north"),
    (20, 24, "ginkgo"),
    (24, 26, "sunset"),
    (26, 29, "blue_hour"),
    (29, 32, "snow"),
    (32, 36, "return"),
)
PICTURE_HITS = {1: (3.68, "under_arch"), 12: (1.60, "rain_gate"), 25: (2.40, "clocktower_apex")}
TURNS = {13: (2.55, "Asus"), 25: (2.40, "Dadd9"), 31: (2.58, "Asus"), 35: (2.84, "Dadd9")}


@dataclass(frozen=True)
class Bar:
    chord: str
    lead: str
    velocity: int
    keys: str
    pads: str
    bow: int
    instrument: str = "piano"


# Pads are cello / viola / violin. A dash leaves that chair silent.
# Accompaniment continues under many scene boundaries while the melody passes
# between the piano and Đàn tranh. In bars 21–24 the up-fourth motif moves
# from D major to G, with C natural leading into the brightest part of the cue.
BARS = (
    # 00–10. Let the returning pickup ring into the A4, then lift through the arch at 4.8.
    Bar("Dadd9", ".16:A4:.41:-2 .64:D5:.52 1.25:E5:.47 1.92:F#5:1.36:3 3.53:E5:.35:-4", 75, "opening", "- A3 -", 47),
    Bar("A/C#", "0:C#5:1.14 1.35:B4:.51 2.03:A4:.88 3.68:E5:.59:3", 72, "space", "E3 A3 -", 51),
    Bar("Bm7", "0:B4:.75 .93:D5:.54 1.55:F#5:1.18 2.98:E5:.37 3.48:D5:.68", 73, "lift", "F#3 A3 D4", 56),
    Bar("Gmaj9", "0:A4:1.13 1.30:B4:.5 2.11:D5:1.34 3.64:E5:.41", 73, "spread", "D3 B3 F#4", 57),

    # 10–15. Daylight opens the register. The last chord leans onto the lake.
    Bar("D/F#", "0:F#5:1.06 1.32:E5:.58 2.03:A5:1.26:3 3.61:F#5:.36", 77, "spread", "A3 D4 F#4", 62),
    Bar("A13", "0:E5:1.26 1.51:F#5:.52 2.31:C#5:.80 3.31:B4:.51", 72, "tide", "E3 C#4 G4", 55),

    # 15–25. A picked version of the hook follows the water and the birds.
    Bar("Dmaj9", "0:A4:.43 .61:D5:.49 1.22:E5:.39 1.79:F#5:1.06:3 3.16:A5:.63",
        71, "tide", "F#3 A3 -", 48, "zither"),
    Bar("G6", "0:E5:1.04 1.23:D5:.61 2.02:B4:1.34 3.68:A4:.37", 69, "space", "D3 B3 E4", 50, "zither"),
    Bar("Em9", "0:B4:.53 .70:E5:.70 1.61:F#5:.44 2.18:G5:1.13 3.48:D5:.44",
        71, "tide", "G3 B3 F#4", 52, "zither"),
    Bar("A13", "0:F#5:1.27 1.58:E5:.51 2.21:C#5:1.18 3.65:F#4:.58:-4", 69, "space", "E3 B3 G4", 51),

    # 25–35. B-minor shadow, then the tight leading tone under the rain gate.
    Bar("Bm9", ".39:F#4:.42 .96:B4:.69 1.83:C#5:.46 2.50:D5:1.22", 70, "shadow", "F#3 D4 -", 55),
    Bar("Gmaj7", "0:B4:1.28 1.58:A4:.51 2.22:G4:.91 3.33:B4:.55", 67, "shadow", "G3 B3 F#4", 54),
    Bar("F#7b9", "0:C#5:1.23 1.60:A#4:.98:4 2.89:G4:.52 3.51:F#4:.47", 72, "shadow", "C#3 E4 G4", 58),
    Bar("Bm11", "0:B4:.94 1.10:D5:.86 2.52:E5:.55 3.24:C#5:.45 3.77:A4:.36", 69, "turn", "F#3 A3 D4", 56),

    # 35–45. Piano leads the pursuit. Short strings shuffle the subdivisions.
    Bar("Dadd9", "0:D5:.68 .83:E5:.46 1.43:F#5:1.04 2.67:E5:.37 3.17:D5:.68",
        79, "lift", "A3 D4 F#4", 61),
    Bar("A/C#", "0:C#5:.74 .94:B4:.59 1.67:E5:1.24 3.27:A4:.54", 75, "pulse", "E3 A3 C#4", 60),
    Bar("Bm7", "0:B4:.55 .72:D5:.58 1.47:F#5:.80 2.46:A5:1.07:3 3.72:E5:.40", 77, "lift", "F#3 D4 A4", 63),
    Bar("G6", "0:G5:1.05 1.24:E5:.70 2.10:D5:.80 3.15:B4:.64", 76, "pulse", "D3 B3 E4", 59),

    # 45–50. Let the groove breathe as the frame rises. D7/F# points to G.
    Bar("Em9", ".24:E5:.67 1.13:G5:.80 2.22:A5:1.47", 74, "spread", "G3 B3 F#4", 58),
    Bar("D7/F#", "0:F#5:1.20 1.63:E5:.45 2.25:C5:.73 3.22:D5:.66", 73, "tide", "A3 C4 F#4", 61),

    # 50–60. Golden flight. Piano and violin carry the G-major transformation.
    Bar("Gmaj9", "0:D5:.54 .74:G5:.53 1.40:A5:.43 2.00:B5:1.50:4 3.72:A5:.34",
        79, "gold", "D3 B3 F#4", 66),
    Bar("D/F#", "0:F#5:1.23 1.46:E5:.50 2.20:D5:.64 3.01:A5:.88:2", 78, "spread", "A3 D4 E4", 64),
    Bar("Cmaj9", "0:G5:.79 1.03:E5:.46 1.64:G5:.56 2.40:C6:1.47:4", 80, "gold", "G3 C4 E4", 69),
    Bar("G6", "0:B5:1.17 1.42:A5:.53 2.08:G5:.88 3.30:E5:.60", 77, "gold", "G3 B3 E4", 66),

    # 60–65. Second wave of the same phrase. The D6 and D-major arrival at
    # beat 2.40 of bar 26 meet the clocktower at exactly 64.000 seconds.
    Bar("Dadd9", "0:D5:.63 .82:F#5:.73 1.75:E5:.48 2.32:A5:1.45:2", 78, "spread", "A3 E4 F#4", 65),
    Bar("Em9", "0:G5:.65 .90:A5:.46 1.52:B5:.73:2 2.40:D6:1.30:7", 80, "turn", "B3 E4 G4", 68),

    # 65–72.5. Stay in the same room, under the tail of the D6. No beat here.
    Bar("Bm9", "0:D5:1.21:-4 1.69:F#4:.60 2.70:B4:1.14", 63, "hush", "F#3 D4 -", 48),
    Bar("Gmaj7", ".34:A4:.80 1.51:B4:1.13 3.06:F#4:.72", 61, "hush", "D3 B3 -", 46),
    Bar("Bm/D", ".44:F#4:.73 1.48:A4:.69 2.70:B4:.95", 60, "hush", "- A3 -", 46),

    # 72.5–80. Exposed hammer and string attacks with space for the snow.
    Bar("Gmaj9", ".62:D5:.84 2.11:F#5:1.23", 61, "bare", "D3 - -", 45),
    Bar("Bm11", "0:E5:1.28 1.93:D5:.86 3.21:B4:.64", 61, "hush", "E3 D4 -", 47),
    Bar("Em9", ".20:G4:.62 1.12:B4:.64 2.02:D5:.71 3.21:E5:.65", 63, "turn", "G3 B3 E4", 51),

    # 80–90. Wide reprise. Land on a low D before the seam so the last E5
    # can ring over the same harmony that supports the first A4.
    Bar("Dadd9", "0:A4:.51 .67:D5:.55 1.36:E5:.49 2.02:F#5:1.43:3 3.72:E5:.33",
        76, "spread", "F#3 E4 A4", 60),
    Bar("D/F#", "0:F#5:.86 1.07:A5:1.03 2.27:F#5:.58 3.01:E5:.76", 75, "lift", "A3 D4 E4", 60),
    Bar("Gmaj9", "0:D5:1.12 1.33:F#5:.57 2.05:E5:.73 3.00:D5:.86", 72, "space", "D3 D4 B4", 56),
    Bar("Asus", "0:B4:1.07 1.31:D5:.65 2.13:A4:.72 3.58:E5:.76:-5", 67, "turn", "E3 A3 D4", 52),
)

# Beat, right-hand voicing index, time held, and accent. Two notes separated
# by ~20 ms represent a deliberately brushed chord.
KEYS = {
    "opening": ((.46, 0, 1.7, -8), (.50, 3, 1.55, -10), (2.70, 1, .91, -6), (3.18, 2, .68, -8)),
    "space": ((.07, 1, 1.95, -4), (.104, 2, 1.87, -8), (2.43, 0, .93, -4), (3.32, 3, .77, -8)),
    "lift": ((.05, 0, .94, -4), (.98, 3, .69, -8), (2.00, 1, 1.21, -5), (2.032, 2, 1.13, -8),
             (3.32, 0, .62, -7)),
    "spread": ((.04, 1, 2.46, -4), (.074, 3, 2.33, -8), (1.52, 0, 1.23, -9), (2.70, 2, 1.02, -7)),
    "tide": ((.025, 0, .94, -4), (.56, 1, .85, -9), (1.25, 2, .77, -7),
             (1.81, 3, .63, -10), (2.51, 1, .81, -6), (3.26, 2, .79, -8)),
    "shadow": ((.04, 0, .9, -4), (.74, 2, .51, -8), (1.56, 1, .59, -7), (2.39, 0, 1.05, -4),
               (3.34, 3, .68, -11)),
    "turn": ((.04, 0, 1.61, -4), (1.26, 1, .75, -5), (1.29, 3, .72, -9)),
    "pulse": ((.045, 2, .68, -6), (1.06, 0, .53, -5), (1.68, 1, .85, -7),
              (2.60, 3, .52, -8), (3.10, 0, .64, -5)),
    "gold": ((.025, 0, 2.18, -6), (.057, 1, 1.94, -6), (.088, 3, 1.61, -7),
             (2.38, 2, 1.41, -4), (2.416, 3, 1.32, -7), (3.57, 1, .58, -9)),
    "hush": ((.11, 0, 2.40, -7), (.21, 2, 1.77, -12), (2.86, 1, .89, -13)),
    "bare": ((.31, 1, 2.01, -10), (1.91, 2, 1.21, -12)),
}

# A second instrument completes phrases as the lead rests.
# These are performed separately from the sustained string voicings.
RESPONSES = {
    2: ("viola", "1.65:A3:.72 2.70:D4:1.09", 55, .18),
    3: ("zither", "2.63:F#5:.65 3.18:B4:.53", 56, -.23),
    4: ("violin", ".39:D4:.83 1.43:E4:.68 2.27:F#4:1.37", 63, -.21),
    5: ("zither", "1.31:C#5:.57 2.59:E5:.68 3.39:F#5:.5", 55, -.19),
    6: ("piano", "1.83:F#4:1.07 3.16:A4:.62", 56, .04),
    7: ("zither", "2.65:D5:.58 3.20:G5:.48", 55, .25),
    8: ("viola", "1.70:B3:1.02 2.90:D4:.95", 56, .20),
    9: ("zither", ".53:A4:.61 1.21:C#5:.59 2.62:E5:.72", 54, -.24),
    10: ("cello", ".12:B3:1.02 1.84:F#3:.64 2.68:D4:1.04", 57, .22),
    12: ("cello", "1.60:A#3:.96 2.74:C#4:.64", 60, .21),
    13: ("cello", ".08:B3:.87 1.15:D4:.84 2.59:E4:1.19", 60, .22),
    14: ("viola", ".55:A3:.61 1.39:D4:.70 2.27:F#4:.85", 59, .19),
    16: ("zither", "1.55:D5:.58 2.51:A5:.63", 62, -.22),
    17: ("violin", ".24:B4:1.07 1.58:A4:.56 2.26:G4:1.12", 58, -.19),
    18: ("violin", "1.19:B4:.87 2.28:D5:1.49", 61, -.19),
    19: ("cello", ".22:D4:1.06 1.74:C4:.65 2.50:A3:1.29", 58, .23),
    20: ("violin", ".84:D5:.56 1.46:E5:.48 2.07:G5:1.54 3.74:F#5:.52", 64, -.24),
    21: ("violin", ".08:A4:1.15 1.50:F#4:.53 2.28:A4:1.22", 64, -.23),
    22: ("violin", ".08:E5:.75 1.13:C5:.49 1.70:E5:.60 2.43:G5:1.51", 68, -.24),
    23: ("cello", ".08:D4:1.27 1.50:E4:1.23 3.04:G3:1.06", 62, .22),
    24: ("violin", ".25:A4:.68 .89:D5:.89 1.80:E5:.55 2.37:F#5:1.55", 67, -.24),
    25: ("violin", ".10:E5:.61 .95:F#5:.48 1.55:G5:.85 2.40:A5:1.46:3", 72, -.23),
    27: ("zither", "2.29:D5:.71 3.53:B4:.62", 53, -.24),
    28: ("zither", ".12:D5:.70 3.01:F#5:.81", 52, .22),
    29: ("zither", ".08:B5:.63 3.16:D5:.74", 53, -.24),
    30: ("zither", "1.13:F#5:.68 3.63:D5:.61", 54, .19),
    31: ("viola", "1.28:G3:1.05 2.57:A3:1.48", 52, .22),
    32: ("violin", "1.33:A4:.60 2.11:D5:1.39", 64, -.22),
    33: ("violin", ".15:D5:.75 1.15:F#5:1.08 2.33:E5:1.06", 62, -.22),
    34: ("zither", "1.44:B4:.64 2.66:A4:.73", 53, -.24),
}

# Played dynamics, gate lengths, and occasional extra strokes keep the drum
# phrasing distinct from the even eighth notes in the dry string book.
DRUM_GATES = {"kick": .83, "snare": .56, "hat": .25, "tom": .71, "cymbal": 2.1}
DRUM_PATTERNS = {
    "walk": (("kick", 0, 57), ("hat", 1.54, 40), ("tom", 2.85, 47)),
    "open": (("kick", 0, 62), ("cymbal", .065, 43), ("hat", 1.57, 43), ("hat", 3.50, 40)),
    "rain1": (("kick", 0, 55), ("tom", 2.66, 49), ("hat", 3.54, 41)),
    "rain2": (("tom", .0, 54), ("hat", .79, 42), ("snare", 2.05, 46), ("tom", 3.54, 51)),
    "run1": (("kick", 0, 69), ("hat", .54, 48), ("hat", 1.57, 50), ("snare", 2.04, 60),
             ("kick", 2.52, 62), ("hat", 2.98, 48), ("hat", 3.54, 49)),
    "run2": (("kick", 0, 63), ("hat", .52, 47), ("kick", 1.67, 57), ("hat", 1.54, 48),
             ("snare", 2.04, 62), ("hat", 2.56, 49), ("tom", 3.27, 54), ("hat", 3.63, 46)),
    "lift": (("kick", 0, 61), ("hat", .55, 47), ("tom", 1.57, 49), ("hat", 2.55, 45)),
    "gold1": (("kick", 0, 69), ("hat", .54, 45), ("snare", 2.05, 56),
              ("kick", 2.61, 63), ("hat", 3.53, 46)),
    "gold2": (("kick", 0, 64), ("hat", .56, 46), ("tom", 1.71, 57), ("snare", 2.12, 57),
              ("hat", 2.62, 45), ("tom", 3.53, 61)),
    "home": (("kick", 0, 61), ("hat", .56, 47), ("snare", 2.06, 53), ("hat", 3.53, 44)),
}
DRUM_BARS = {
    2: ("walk", 0), 3: ("walk", -3), 4: ("open", 0),
    8: ("walk", -13), 10: ("rain1", 0), 11: ("rain2", 0), 12: ("rain1", 1),
    13: ("rain2", 3),
    14: ("run1", 1), 15: ("run2", 0), 16: ("run1", 0), 17: ("run2", -2),
    18: ("lift", 0), 19: ("lift", -1),
    20: ("gold1", 2), 21: ("gold2", 0), 22: ("gold1", 3), 23: ("gold2", 2),
    24: ("gold1", -2), 25: ("lift", 1),
    32: ("home", 2), 33: ("home", 0), 34: ("walk", -6),
}
TIMED_DRUMS = (
    (1, 3.68, "tom", .65, 50),
    (12, 1.60, "tom", .71, 61),
    (19, 3.56, "tom", .58, 53),
    (20, 0, "cymbal", 2.8, 47),
    (25, 2.40, "kick", 1.07, 77),
    (25, 2.41, "tom", .98, 67),
    (25, 2.45, "cymbal", 2.9, 49),
)
# Time of image accent, sampled roll duration, and dynamics.
CYMBAL_ROLLS = ((4.8, 1.5, 35), (10.0, 1.5, 39), (34.99, 2, 41),
                (50.0, 2, 46), (64.0, 4, 53), (80.0, 2, 39))

SHORT_BOWS = {
    10: (0.0, .76, 1.55, 2.61, 3.37), 11: (.53, 1.23, 2.0, 2.79, 3.55),
    12: (.07, .82, 1.60, 2.51, 3.33), 13: (0.0, 1.04, 1.74, 2.55, 3.5),
    14: (.47, 1.16, 1.71, 2.60, 3.33), 15: (.13, .82, 2.14, 2.78, 3.48),
    16: (0.0, .76, 1.49, 2.49, 3.28), 17: (.49, 1.24, 2.42, 3.21),
    18: (.51, 1.83, 3.17), 19: (2.11, 2.81, 3.54),
    20: (.46, 1.43, 2.65, 3.35), 21: (.11, .75, 1.62, 2.57, 3.54),
    22: (.46, 1.46, 2.38, 2.97, 3.56), 23: (.59, 1.82, 2.69, 3.37),
    24: (.51, 1.47, 2.65, 3.36), 25: (.40, 1.32, 1.95, 2.40),
    32: (.55, 1.56, 2.63), 33: (.57, 1.59, 2.63),
}

BASS_BARS = {1, *range(2, 26), 31, 32, 33, 34, 35}
PANS = {"violin": -.24, "viola": .085, "cello": .22, "bass": .02,
        "kick": 0, "tom": -.13, "hat": .25, "snare": .055, "cymbal": -.17}


def phrase(text):
    for token in text.split():
        onset, name, gate, *accent = token.split(":")
        yield float(onset), midi(name), float(gate), int(accent[0]) if accent else 0


def chord_at(bar, offset):
    change = TURNS.get(bar)
    chord = change[1] if change and offset >= change[0] else BARS[bar].chord
    return tuple(midi(note) for note in HARMONY[chord])


def section_at(bar):
    return next(cue for start, stop, cue in CUES if start <= bar < stop)


def compose():
    notes = []
    timed_drums = {bar: [] for bar, *_ in TIMED_DRUMS}
    for bar, at, inst, gate, vel in TIMED_DRUMS:
        timed_drums[bar].append((at, inst, gate, vel))
    for seconds, length, velocity in CYMBAL_ROLLS:
        beat = (seconds - length) * BPM / 60
        notes.append(Note("swell", "drums", beat, 0, length * BPM / 60 + 2.3, velocity,
                          {1.5: 0, 2: 1, 4: 2}[length], .18))

    for i, row in enumerate(BARS):
        rng = random.Random(926541 + i * 10007)
        start = BEATS_PER_BAR * i
        cue = section_at(i)
        root, fifth, *voices = chord_at(i, 0)
        turn = TURNS.get(i)
        landmark = PICTURE_HITS.get(i)

        def add(inst, part, beat, pitch, gate, velocity, pan=None, exact=False):
            if isinstance(pitch, str):
                pitch = midi(pitch)
            drift = 0.0 if exact else rng.uniform(-.0135, .0135)
            accent = rng.uniform(-1.8, 1.8)
            v = min(106, max(20, round(velocity + accent)))
            stereo = PANS.get(inst, 0.0) if pan is None else pan
            take = rng.randrange(1000)
            notes.append(Note(inst, part, max(0.0, start + beat + drift), pitch, gate, v, take, stereo))

        for beat, pitch, gate, accent in phrase(row.lead):
            fixed = (i == 0 and beat == .16) or (landmark is not None and beat == landmark[0])
            add(row.instrument, "lead", beat, pitch, gate, row.velocity + accent,
                -.11 if row.instrument == "zither" else .015, exact=fixed)
            if i in (20, 21, 22, 24, 32) and gate >= .95:
                # The octave is a soft piano underlay, not another high attack.
                add("piano", "keys", beat + .036, pitch - 12, gate * .93, row.velocity - 24, -.09)

        if i in RESPONSES:
            inst, line, vel, pan = RESPONSES[i]
            part = {"piano": "keys", "zither": "plucks"}.get(inst, "counter")
            for beat, pitch, gate, accent in phrase(line):
                add(inst, part, beat, pitch, gate, vel + accent, pan, exact=i == 25 and beat == 2.4)

        keys = row.velocity - (20 if cue in ("blue_hour", "snow") else 18)
        if i != 0:
            downbeat = .14 if cue in ("blue_hour", "snow") else .012
            gate = 1.97 if cue in ("track", "ginkgo", "sunset") else 2.64
            if turn:
                gate = min(gate, turn[0] - .30)
            add("piano", "keys", downbeat, root, gate, keys + (2 if i < 26 else 0), -.10)
        if cue in ("daylight", "track", "ginkgo", "sunset", "return") and not turn:
            add("piano", "keys", 2.31, fifth, .89 if cue == "track" else 1.25, keys - 5, -.07)
        for beat, slot, gate, accent in KEYS[row.keys]:
            add("piano", "keys", beat, voices[slot], gate, keys + accent, -.035)
        if turn and i != 25:
            beat, _ = turn
            home, _, left, _, upper, _ = chord_at(i, beat)
            long_gate = 2.70 if i == 35 else .91
            add("piano", "keys", beat, home, long_gate, keys + 1, -.10, exact=True)
            add("piano", "keys", beat + .055, left, long_gate * .91, keys - 5, -.07)
            add("piano", "keys", beat + .102, upper, long_gate * .86, keys - 9, .03)

        for chair, pitch, delay in zip(("cello", "viola", "violin"), row.pads.split(), (.036, .115, .23), strict=True):
            if pitch == "-":
                continue
            offset = 1.88 if i == 0 else .55 if i in (26, 29) else delay
            finish = 3.94 if i % 2 else 4.13
            if turn:
                finish = turn[0] - .19
            gate = finish - offset
            strength = row.bow - {"cello": 0, "viola": 3, "violin": 5}[chair]
            add(chair, "bed", offset, pitch, gate, strength)

        if i in BASS_BARS:
            ground = root - 12 if root >= midi("G2") else root
            if turn:
                gate = turn[0] - .36
            else:
                gate = 2.82 if cue in ("track", "ginkgo", "sunset") else 3.28
            add("bass", "bass", .37 if i == 1 else .050, ground, gate, row.bow - 3)
            if i in (14, 15, 16, 18, 20, 22, 24, 32, 33):
                add("bass", "bass", 3.10, nearest_octave(fifth, ground + 2), .77, row.bow - 8)
        if i in SHORT_BOWS:
            for index, beat in enumerate(SHORT_BOWS[i]):
                base, fifth, *voicing = chord_at(i, beat)
                pitch = nearest_octave((base, fifth, voicing[1], fifth)[index % 4], 51)
                add("spiccato", "short_bow", beat, pitch, .36 if index % 3 == 0 else .27,
                    row.bow + (2, -5, -1, -5)[index % 4])

        if i in DRUM_BARS:
            pattern, shift = DRUM_BARS[i]
            for inst, beat, velocity in DRUM_PATTERNS[pattern]:
                # Leave the last half of the apex bar to the separately voiced hit.
                if i != 25 or beat < 2.10:
                    add(inst, "drums", beat, 0, DRUM_GATES[inst], velocity + shift)
        for beat, inst, gate, vel in timed_drums.get(i, ()):
            add(inst, "drums", beat, 0, gate, vel, exact=True)

        if i == 1:
            add("violin", "counter", 3.65, "A4", 1.42, 59, -.23, exact=True)
        if i == 2:
            add("viola", "bed", 1.37, "F#4", 2.40, 55)
        if i == 13:
            add("viola", "bed", 2.56, "E4", 1.70, 54)
        if i == 22:
            add("cello", "counter", 2.37, "C4", 1.49, 65, .23)
        if i == 25:
            # Stagger attacks around the frame-locked top note. The weight of
            # the chord continues into blue hour on D and F sharp.
            add("piano", "keys", 2.40, "D2", 1.42, 72, -.10, exact=True)
            add("piano", "keys", 2.43, "D5", 1.38, 73, .035, exact=True)
            add("piano", "keys", 2.46, "F#4", 1.38, 71, -.035, exact=True)
            add("piano", "keys", 2.48, "A3", 1.4, 69, -.09, exact=True)
            add("bass", "bass", 2.40, "D2", 1.59, 74, exact=True)
            add("cello", "bed", 2.39, "D3", 1.74, 74, exact=True)
            add("viola", "bed", 2.36, "F#4", 1.80, 72, exact=True)
            add("violin", "counter", 2.42, "D5", 1.68, 73, -.21, exact=True)
            add("zither", "plucks", 2.47, "A5", .82, 65, .19, exact=True)
        if i == 29:
            add("violin", "bed", 2.63, "F#4", 1.43, 45)
        if i == 31:
            add("violin", "counter", 3.01, "E4", 1.38, 52, -.23)
        if i == 35:
            add("cello", "bed", 2.88, "D3", 2.89, 48)
            add("viola", "bed", 2.98, "F#4", 2.66, 46)
            add("bass", "bass", 2.91, "D2", 2.60, 43)

    return sorted(notes, key=lambda note: note.beat)
