"""《循光归来》 — original 72-bar flight score. Offset and duration are in beats."""
from dataclasses import dataclass
import random

from fetch_samples import midi

BPM = 96
BEATS_PER_BAR = 4

# Voicings from the bass up. The last four entries are the core arpeggio,
# inner chord, and string voicing. The alternate bass complements inversions.
HARMONY = {
    "Dadd9": ("D2", "A2", "A3", "D4", "E4", "F#4"),
    "Dmaj9": ("D2", "A2", "A3", "C#4", "E4", "F#4"),
    "A/C#":  ("C#2", "E2", "A3", "C#4", "E4", "B4"),
    "Bm7":   ("B1", "F#2", "A3", "B3", "D4", "F#4"),
    "Bm9":   ("B1", "F#2", "A3", "C#4", "D4", "F#4"),
    "Bm11":  ("B1", "F#2", "A3", "B3", "D4", "E4"),
    "Gmaj9": ("G2", "D2", "A3", "B3", "D4", "F#4"),
    "G6":    ("G2", "D2", "G3", "B3", "D4", "E4"),
    "Gmaj7": ("G2", "D2", "G3", "B3", "D4", "F#4"),
    "D/F#":  ("F#2", "A2", "A3", "D4", "E4", "F#4"),
    "Em7":   ("E2", "B2", "G3", "B3", "D4", "E4"),
    "Em9":   ("E2", "B2", "G3", "B3", "D4", "F#4"),
    "Asus":  ("A2", "E2", "A3", "D4", "E4", "G4"),
    "A13":   ("A2", "E2", "G3", "B3", "C#4", "F#4"),
    "F#m7":  ("F#2", "C#3", "A3", "C#4", "E4", "F#4"),
    "F#7b9": ("F#2", "C#3", "A#3", "C#4", "E4", "G4"),
    "D/A":   ("A2", "D2", "A3", "D4", "E4", "F#4"),
    "D7/F#": ("F#2", "A2", "A3", "C4", "D4", "F#4"),
    "Cmaj9": ("C2", "G2", "G3", "B3", "D4", "E4"),
    "Am7":   ("A2", "E2", "G3", "A3", "C4", "E4"),
    "Em/G":  ("G2", "E2", "G3", "B3", "D4", "E4"),
    "Bm/D":  ("D2", "F#2", "A3", "B3", "D4", "F#4"),
}

# Each notation triplet is onset:pitch:gate. Bright four-note lift
# A4-D5-E5-F#5 and the falling B4-D5-A4 answer return in different registers.
PHRASES = [
    # 0–10 approach
    ("Dadd9 A/C# Bm7 Gmaj9", (
        ".5:A4:.47 1:D5:.67 1.75:E5:.47 2.25:F#5:1.35",
        ".25:E5:1.10 1.75:C#5:.42 2.25:B4:.68 3.25:A4:.48",
        "0:B4:.9 1:D5:.78 2:F#5:.88 3:D5:.52",
        "0:A4:1.2 1.5:B4:.58 2.25:D5:1.48",
    )),
    # 10–20 pass under the arch, then the view opens
    ("D/F# Em7 Gmaj9 Asus", (
        ".5:A4:.46 1:D5:.67 1.75:E5:.40 2.25:F#5:1.55",
        "0:G5:1.45 1.75:F#5:.37 2.25:E5:.93 3.5:B4:.37",
        "0:D5:.84 1:F#5:.75 2:A5:1.3 3.5:F#5:.37",
        "0:E5:1.45 1.75:D5:1.32 3.5:E5:.35",
    )),
    # 20–30 lake, zither takes the theme
    ("Dmaj9 G6 Em9 A13", (
        ".5:A4:.46 1:D5:.65 1.75:E5:.39 2.25:F#5:1.32 3.75:E5:.52",
        "1:D5:.7 2:B4:.7 3.25:A4:.45",
        "0:B4:.67 .75:D5:.44 1.25:E5:1 2.75:F#5:.54 3.5:G5:.42",
        "0:F#5:1.35 1.75:E5:.9 3:C#5:.84",
    )),
    # 30–40 bridge and flowers, first darker bass motion
    ("Bm7 F#m7 Gmaj9 Asus", (
        "0:D5:1.3 1.75:F#5:.4 2.25:A5:1.3",
        "0:G#5:.82 1:A5:.64 2:E5:1.55",
        ".5:B4:.46 1:D5:.84 2:F#5:.52 2.75:E5:.39 3.25:D5:.61",
        "0:E5:1.6 2:D5:1.3 3.5:C#5:.38",
    )),
    # 40–50 rain, the lift narrows into the middle register
    ("Bm9 Gmaj7 Em7 F#7b9", (
        ".5:F#4:.49 1:B4:.69 1.75:C#5:.42 2.25:D5:1.35",
        ".25:B4:1.17 1.75:A4:.41 2.25:G4:1.18",
        "0:B4:.72 .75:D5:.55 1.5:E5:1.35 3:D5:.75",
        "0:C#5:1.23 1.5:A#4:1.05 3:G4:.35 3.5:F#4:.46",
    )),
    # 50–60 two long arcs under the passing front
    ("Bm11 D/A Gmaj7 Asus", (
        "0:B4:1.27 1.5:D5:1.03 2.75:E5:.52 3.5:F#5:.42",
        "0:A5:1.27 1.5:F#5:.69 2.5:E5:.7 3.5:D5:.34",
        "0:B4:2 2.5:D5:.6 3.25:G5:.5",
        "0:E5:1.12 1.5:D5:1.45 3.5:C#5:.35",
    )),
    # 60–70 sun breaks through, full theme
    ("Dadd9 A/C# Bm7 G6", (
        ".5:A4:.47 1:D5:.68 1.75:E5:.45 2.25:F#5:1.52",
        ".25:E5:1.22 1.75:C#5:.45 2.25:B4:.66 3.25:A4:.5",
        "0:B4:.95 1:D5:.8 2:F#5:.61 3:A5:.83",
        "0:G5:1.12 1.25:E5:.65 2:D5:1.63",
    )),
    # 70–80 athletics and rising string answer
    ("Em9 Gmaj9 D/F# Asus", (
        ".5:E5:.48 1:G5:.66 1.75:A5:.45 2.25:B5:1.44",
        "0:A5:1.11 1.25:F#5:.68 2:G5:.83 3:E5:.58",
        "0:F#5:1.26 1.5:D5:.58 2.25:E5:.53 3:A5:.81",
        "0:G5:1.02 1.25:E5:.54 2:D5:1.67",
    )),
    # 80–90 dormitories and north precinct, cadence opens into G
    ("Bm7 G6 Dadd9 D7/F#", (
        "0:F#5:.76 1:D5:.47 1.5:B4:.84 2.5:D5:.53 3.25:E5:.45",
        "0:G5:1.65 2:E5:.76 3:D5:.65",
        ".5:A4:.48 1:D5:.65 1.75:E5:.42 2.25:F#5:1.22",
        "0:E5:1.22 1.5:D5:.81 2.5:C5:.49 3.25:A4:.55",
    )),
    # 90–100 ginkgo, old theme develops over the new tonic
    ("Gmaj9 D/F# Em9 Cmaj9", (
        ".5:B4:.45 1:D5:.63 1.75:E5:.43 2.25:G5:1.28",
        "0:F#5:1.33 1.75:E5:.42 2.25:D5:1.25",
        "0:B4:.78 1:G4:.81 2:B4:.58 2.75:E5:.91",
        "0:D5:1.25 1.5:C5:.71 2.25:G4:.87 3.5:A4:.36",
    )),
    # 100–110 autumn answer, ending with an anacrusis into sunset
    ("Am7 Em/G Cmaj9 Asus", (
        "0:C5:.85 1:E5:.74 2:G5:1.16 3.5:E5:.39",
        "0:B4:1.2 1.5:D5:.65 2.25:E5:1.32",
        "0:G5:1.43 1.75:E5:.46 2.25:D5:1.4",
        "0:E5:.85 1:D5:1.7 3:A4:.41 3.5:C#5:.44",
    )),
    # 110–120 long sunset fly-through
    ("Dadd9 A/C# Bm7 G6", (
        "0:D5:.77 1:F#5:.65 1.75:E5:.45 2.25:A5:1.5",
        "0:E5:1.14 1.5:B4:.68 2.25:C#5:.7 3.25:E5:.48",
        "0:F#5:1.15 1.5:D5:.74 2.5:F#5:.52 3.25:A5:.5",
        "0:B5:1.35 1.5:A5:.58 2.25:G5:1.48",
    )),
    # 120–130 crest and deceleration
    ("Em9 A13 Bm7 Gmaj9", (
        "0:G5:.88 1:B5:1.19 2.5:A5:.56 3.25:G5:.56",
        "0:F#5:1.29 1.5:E5:.66 2.25:C#5:.73 3.25:E5:.53",
        "0:F#5:.94 1.25:A5:.61 2:B5:1.12 3.5:A5:.36",
        "0:F#5:1.23 1.5:E5:.64 2.25:D5:1.5",
    )),
    # 130–140 blue hour, low piano then a distant plucked reply
    ("Bm9 Gmaj7 D/A F#m7", (
        ".5:F#4:.71 1.5:B4:.69 2.25:C#5:.62 3:D5:.88",
        "0:B4:1.51 2:A4:.54 2.75:F#4:.85",
        ".5:A4:.78 1.5:D5:1.52 3.5:E5:.45",
        "0:C#5:1.7 2.75:A4:.8",
    )),
    # 140–150 windows into first snow
    ("Em9 Bm/D Gmaj9 Asus", (
        "0:G4:1.15 1.5:B4:.63 2.25:D5:1.25",
        ".5:F#4:.75 1.5:A4:.82 2.5:B4:1.12",
        ".5:D5:.58 1.25:F#5:.67 2.25:A5:1.47",
        "0:E5:1.66 2.25:D5:1.3",
    )),
    # 150–160 the meeting, space between notes
    ("Bm11 G6 D/F# Em9", (
        ".75:B4:1.32 2.25:D5:1.23",
        "0:E5:1.42 2:B4:1.28",
        ".5:A4:1.2 2:D5:1.58",
        "0:F#5:1.32 1.5:E5:1.13 3:B4:.74",
    )),
    # 160–170 return in sun, melody opens high again
    ("Dadd9 A/C# Bm7 Gmaj9", (
        ".5:A4:.49 1:D5:.69 1.75:E5:.43 2.25:F#5:1.49",
        ".25:E5:1.19 1.75:C#5:.45 2.25:B4:.62 3.25:A4:.52",
        "0:B4:.9 1:D5:.8 2:F#5:.8 3:A5:.73",
        "0:G5:.86 1:B5:1.2 2.5:A5:.61 3.25:F#5:.54",
    )),
    # 170–180 land at the south gate. A7sus and an E5 pickup re-open D.
    ("Em9 G6 Dadd9 Asus", (
        "0:G5:1.22 1.5:E5:.7 2.25:F#5:.66 3.25:G5:.52",
        "0:B5:1.27 1.5:A5:.64 2.25:G5:.7 3.25:E5:.49",
        "0:F#5:1.31 1.5:E5:.7 2.25:D5:1.54",
        ".25:B4:1.12 1.75:A4:1.21 3.5:E5:.8",
    )),
]

# These ranges follow the film's cue boundaries to the bar. Accents in the
# score can start before a cut or ring across it.
CUES = (
    (0, 8, "gate"),
    (8, 16, "lake"),
    (16, 24, "rain"),
    (24, 36, "sun"),
    (36, 44, "autumn"),
    (44, 52, "flight"),
    (52, 58, "blue"),
    (58, 64, "snow"),
    (64, 72, "return"),
)

LEAD_VELOCITY = {
    "gate": 73, "lake": 68, "rain": 69, "sun": 78, "autumn": 68,
    "flight": 83, "blue": 63, "snow": 60, "return": 77,
}

# Beat, voicing index, gate, relative accent. Branches below trade these
# hand patterns against moving inner parts instead of extending a single arp.
KEY_PATTERNS = {
    "open": ((0, 0, 1.42, 0), (1.5, 1, .91, -8), (2.5, 3, 1.2, -7), (3.5, 2, .73, -10)),
    "roll": ((0, 0, .97, 0), (.5, 1, .66, -7), (1.25, 2, .76, -5), (1.75, 3, .71, -8),
             (2.5, 1, .75, -4), (3.25, 2, .78, -7)),
    "wide": ((0, 1, 2.62, -3), (.014, 3, 2.59, -7), (2.5, 0, .92, -3), (3.25, 2, .95, -9)),
    "dark": ((0, 0, 1.24, 0), (.75, 2, .53, -9), (1.5, 1, .51, -4), (2.5, 0, .88, -2), (3.5, 3, .67, -11)),
    "lift": ((0, 0, 1.32, 1), (1.25, 2, .63, -7), (2, 1, .95, -2), (2.019, 3, .88, -8), (3.5, 2, .55, -9)),
    "held": ((0, 0, 2.7, -4), (.035, 2, 2.35, -10), (2.75, 1, 1.2, -7)),
    "snow": ((0, 0, 2.7, -7), (.32, 2, 2.35, -12), (2.75, 3, 1.14, -12)),
}

# Swell end points in bars. Long crescendi enter before a handoff, including
# the pickup through the arch, rain break and the push back to the south gate.
SWELLS = ((3, 1.5, 39), (8, 2, 36), (16, 1.5, 34), (24, 4, 54),
          (32, 1.5, 38), (44, 2, 51), (48, 1.5, 42), (52, 2, 41), (64, 4, 45))


@dataclass(frozen=True)
class Note:
    instrument: str
    part: str
    beat: float
    pitch: int
    duration: float
    velocity: int
    variant: int = 0
    pan: float = 0.0


def words(phrase):
    for token in phrase.split():
        offset, note, gate = token.split(":")
        yield float(offset), midi(note), float(gate)


def nearest_octave(note, target):
    return min((note - 24, note - 12, note, note + 12, note + 24), key=lambda value: abs(value - target))


def write_score():
    bars = [(chord, melody) for progression, phrase in PHRASES
            for chord, melody in zip(progression.split(), phrase, strict=True)]
    assert len(bars) == 72 and CUES[-1][1] == len(bars)
    rng = random.Random(960412)
    notes = []
    for end_bar, seconds, velocity in SWELLS:
        rise = seconds / (60 / BPM)
        notes.append(Note("swell", "drums", end_bar * 4 - rise, 0, rise + 2.2, velocity,
                          {1.5: 0, 2: 1, 4: 2}[seconds], .16))

    for bar, (chord, phrase) in enumerate(bars):
        cue = next(cue for start, end, cue in CUES if start <= bar < end)
        bass, alt, *voicing = (midi(note) for note in HARMONY[chord])
        root, *next_voice = (midi(note) for note in HARMONY[bars[(bar + 1) % len(bars)][0]])
        pos = bar % 4

        def add(inst, track, offset, note, duration, vel, variant=0, pan=0, timing=.014):
            jitter = rng.uniform(-timing, timing)
            # Anchor the opening chord to the cut. These are tiny expressive
            # offsets on a fixed 96-BPM transport, without drift between bars.
            at = max(0.0, bar * 4 + offset + jitter)
            velocity = max(22, min(108, round(vel + rng.uniform(-2.6, 2.6))))
            notes.append(Note(inst, track, at, note, duration, velocity, variant, pan))

        # Right-hand lead and orchestrated doublings.
        wind = cue in ("sun", "flight", "return")
        open_lead = cue == "lake" and bar not in (11, 14)
        lead = "zither" if open_lead else "piano"
        melody = list(words(phrase))
        for index, (beat, pitch, length) in enumerate(melody):
            arc = min(index, len(melody) - index - 1) * 1.5
            emphasis = 4 if length > 1.2 else -2 if length < .5 else 0
            level = LEAD_VELOCITY[cue] + arc + emphasis
            if bar in (6, 30, 48, 66):
                level += 3
            if bar == 44 and beat == 0:
                level -= 6
            high_answer = bar in (26, 30) and pitch == midi("A5")
            if high_answer:
                level += 3
            if bar >= 70:
                level -= (bar - 69) * 3
            add(lead, "lead", beat, pitch, length, level, index, -.12 if open_lead else .015, timing=.020)
            if high_answer:
                add("zither", "detail", beat + .018, pitch, .64, level - 5, index, -.25)
            if wind and bar < 70 and (length >= .72 or cue == "flight"):
                add("violin", "singing", beat + (.04 if high_answer else .065), pitch, length * 1.12,
                    level - (13 if cue == "flight" else 18), index, -.20)
            if bar in (2, 6, 24, 27, 30, 33, 44, 47, 48, 64, 67, 69) and length > 1.04:
                add("piano", "piano", beat + .018, pitch - 12, length, level - 23, index, -.06)
            if open_lead and length > 1.0:
                add("piano", "piano", beat + .025, pitch, length * .86, level - 19, index, .09)
            if cue == "rain" and bar >= 20 and length > .9:
                add("cello", "singing", beat + .08, pitch - 12, length * 1.04, level - 15, index, .19)
            if bar in (38, 40, 55, 59, 61, 65) and length > 1:
                add("zither", "detail", beat + .062, pitch, length * .92, level - 10, index, -.26)
        if bar in (1, 3, 7, 9, 11, 13, 29, 35, 37, 39, 42, 54, 57, 60, 62, 70):
            # Quiet discrete answer. Lake and snow keep the sound of individual strings.
            answer = (voicing[2], voicing[0]) if cue in ("blue", "snow") else (voicing[1] + 12, voicing[0] + 12)
            for idx, pitch in enumerate(answer):
                add("zither", "detail", (2.82, 3.53)[idx], pitch, (.83, .60)[idx],
                    (61 if bar < 64 else 57) - idx * 5, idx, -.32, timing=.023)

        # Left hand, cross-hand voicings, and a little pedal overlap.
        choices = {
            "gate": ("open", "roll", "open", "wide"), "lake": ("roll", "wide", "roll", "open"),
            "rain": ("dark", "held", "dark", "wide"), "sun": ("lift", "roll", "wide", "lift"),
            "autumn": ("wide", "roll", "open", "held"), "flight": ("lift", "dark", "roll", "wide"),
            "blue": ("held", "open", "held", "wide"), "snow": ("snow", "held", "snow", "held"),
            "return": ("lift", "roll", "wide", "open"),
        }
        # Low piano alternates open octaves and a quiet fifth, particularly in the lake passage.
        accompaniment = LEAD_VELOCITY[cue] - 19
        shape = choices[cue][pos]
        if bar == 0:
            shape = "held"
        if bar in (23, 57, 71):
            shape = "held"
        level = accompaniment - (3 if bar >= 70 else 0)
        add("piano", "piano", 0.0, bass, 2.82 if not wind else 1.4, level + 1, pos, -.10,
            timing=0.0 if bar == 0 else .006)
        if wind and pos != 3:
            add("piano", "piano", 2.35 if cue == "flight" else 2.55, alt, .92, level - 5, pos, -.12)
        for offset, voice, length, accent in KEY_PATTERNS[shape]:
            add("piano", "piano", offset + .011, voicing[voice], length, level + accent, voice, .015)
        if cue in ("gate", "lake", "autumn", "blue", "snow", "return") and pos in (0, 2):
            add("piano", "piano", 1.27 if cue != "snow" else 1.8, voicing[1] - 12, 1.05, level - 8, pos, -.09)

        # Orchestral inner voices. Ties and fractional pickups keep the bow
        # entrances separate from the piano and aligned across the picture cuts.
        strings = {"gate": 51, "lake": 45, "rain": 57, "sun": 63, "autumn": 55,
                   "flight": 67, "blue": 46, "snow": 42, "return": 60}[cue]
        if bar < 2:
            strings -= 7
        if bar in (7, 14, 23, 42, 51, 63):
            strings += 4
        if bar >= 69:
            strings -= (bar - 68) * 4
        cello_line = nearest_octave(voicing[1] if pos in (1, 3) else alt, 50)
        viola_line = nearest_octave(voicing[2] if pos != 1 else voicing[0], 58)
        upper_line = nearest_octave(voicing[3] if pos != 3 else voicing[1], 66)
        if bar != 0 and bar not in (53, 60):
            add("cello", "strings", .0 if pos != 2 else .27, cello_line, 4.09 if pos != 2 else 3.70,
                strings, pos, .21)
        if bar >= 2 and bar not in (17, 52, 58, 60, 61):
            add("viola", "strings", .11 if pos != 3 else .25, viola_line, 3.83, strings - 3, pos, .04)
        if (bar >= 4 and cue not in ("rain", "blue", "snow")) or bar in (22, 55, 59, 63):
            add("violin", "strings", .41 if pos % 2 else .21, upper_line, 3.63, strings - 7, pos, -.25)
        if bar in (5, 10, 15, 21, 26, 33, 37, 41, 49, 50, 62, 68):
            answer = nearest_octave(voicing[3], 62)
            add("viola", "singing", 2.36, answer, 1.78, strings + 3, pos, .14)
        if bar in (7, 14, 22, 34, 43, 50, 56, 62, 69):
            # An anticipatory bass pickup supports the camera's movement.
            add("cello", "strings", 3.5, nearest_octave(next_voice[1], 52), .72, strings - 2, pos, .28)

        # Low strings and short bows. The short-bow ostinato has an altered
        # accent on successive bars and drops out completely at blue hour.
        if 2 <= bar <= 51 or 62 <= bar <= 71:
            low_dynamics = strings + (1 if cue == "rain" else 0)
            bass_root = bass - 12 if bass >= 44 and (wind or cue == "rain") else bass
            add("bass", "bass", .035, bass_root, 3.8 if pos != 2 else 2.44, low_dynamics, pos, .04)
            if (wind or cue == "rain") and bar not in (23, 51, 69, 70, 71):
                direction = 1 if root > bass else -1
                pickup = bass + direction * 2 if abs(root - bass) in (3, 4) else nearest_octave(alt, bass)
                add("bass", "bass", 3.17, pickup, .91, low_dynamics - 7, pos + 1, .06)
        if bar == 43:
            for index, offset in enumerate((2.5, 3.07, 3.53)):
                add("spiccato", "short_bow", offset, nearest_octave((bass, alt, voicing[0])[index], 51),
                    .32, 44 + index * 4, index, .22)
        if cue in ("rain", "flight") or (cue in ("sun", "return") and bar in (25, 27, 29, 30, 32, 65, 67)):
            attacks = ((.5, 1.5, 2.5, 3.25), (0, .75, 2, 2.75, 3.5),
                       (.5, 1.25, 2.25, 3), (0, 1.5, 2.5))[pos]
            for index, at in enumerate(attacks):
                pic_pitch = nearest_octave((bass, alt, voicing[1], alt)[index % 4], 50)
                add("spiccato", "short_bow", at, pic_pitch, .37 if index % 3 == 0 else .27,
                    strings + (3 if index % 2 == 0 else -5), index + bar, .23, timing=.017)

        # Acoustic skin/metal samples. A loose half-time backbeat becomes
        # more agile over sunset, never turning the cues into separate loops.
        if 4 <= bar <= 51 or 64 <= bar <= 69:
            drums = {"gate": 44, "lake": 41, "rain": 49, "sun": 64, "autumn": 43,
                     "flight": 67, "return": 59}[cue]
            for i, at in enumerate((0, 2.6 if pos % 2 else 2.5) if wind else ((0, 2.75) if pos % 2 else (0,))):
                add("kick", "drums", at, 0, .93, drums + 8 - i * 8, bar + i, .0, timing=.009)
            if wind or (cue == "rain" and pos in (1, 3)):
                backbeats = (1.03, 3.02) if cue == "flight" else (2.02,)
                for i, at in enumerate(backbeats):
                    add("snare", "drums", at, 0, .67, drums - 4 - i * 2, bar + i, .04)
            hats = (.5, 1.53, 2.5, 3.53)
            if wind and pos != 3:
                hats = (.5, 1.02, 1.53, 2.5, 3.02, 3.53)
            if cue in ("gate", "lake", "autumn") and pos != 2:
                hats = (1.53, 3.53)
            for i, at in enumerate(hats):
                add("hat", "drums", at, 0, .23, drums - 11 + (i % 3) * 3, bar + i, .32, timing=.023)
            if bar in (6, 15, 19, 23, 27, 31, 43, 47, 50, 67):
                for i, at in enumerate((2.75, 3.20, 3.67)):
                    add("tom", "drums", at, 0, .64, drums + i * 4, bar + i, -.15 + i * .17)
        if bar in (3, 24, 44, 48, 64):
            add("cymbal", "drums", 0, 0, 3.4, 44 if bar != 48 else 50, bar, -.16)

    return sorted(notes, key=lambda note: note.beat)
