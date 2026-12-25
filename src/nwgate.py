"""North-west gate, guard house and the low kindergarten behind it.

OSM barrier nodes at (-76, 106) and (-77, 132) fix the gate line across
Minda Road. The kindergarten outline occupies the block immediately north of
the road, where the previous model incorrectly placed six basketball courts.
"""

from math import pi


GATE_CENTER = (-68.0, 151.0)
GATE_BARRIER_X = -76.5
GATE_BARRIER_LOCAL_X = GATE_BARRIER_X - GATE_CENTER[0]
GATE_BARRIER_YS = (-42.8, -29.0, -15.2)

KINDERGARTEN_CENTER = (-88.0, 177.0)
KINDERGARTEN_SIZE = (68.0, 34.0)
KINDERGARTEN_ANGLE = 0.16

PAVING = "#C7C1B4"
PAVING_DARK = "#A9A69B"
BOOTH = "#ECE9E0"
BOOTH_BASE = "#667178"
ROOF = "#526E82"
ROOF_DARK = "#3F586B"
GLASS = "#38525F"
GLASS_LIGHT = "#587581"
MULLION = "#D9DDD7"
SIGN = "#263E4E"
IVORY = "#EEE8D8"
RED = "#B34F43"
WHITE = "#EEEBE1"
AMBER = "#D6A143"
STEEL = "#58666C"
BRICK = "#C9A18C"
BRICK_LIGHT = "#D8B9A5"
TERRACOTTA = "#A85D4C"
TERRACOTTA_DARK = "#87493D"
YARD = "#C5B9A7"
PLAY = "#6E9A86"
LAWN = "#78935D"


def _roof_block(g, center, z, width, depth, color=TERRACOTTA):
    """Shaped hipped roof with a real ridge rather than a flat slab."""
    x, y, base = center
    half_w, half_d = width / 2, depth / 2
    ridge = max(0.25, half_w - depth * 0.48)
    vertices = [
        (x - half_w, y - half_d, base), (x + half_w, y - half_d, base),
        (x + half_w, y + half_d, base), (x - half_w, y + half_d, base),
        (x - ridge, y, z), (x + ridge, y, z),
    ]
    g.mesh(vertices, [
        (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4),
    ], color)
    g.box((x, y, base - 0.10), (width + 0.45, depth + 0.45, 0.18),
          TERRACOTTA_DARK)


def _window_row(g, x0, x1, y, z, count, *, pane="S"):
    width = (x1 - x0) / count
    for i in range(count):
        center = x0 + (i + 0.5) * width
        g.box((center, y, z), (width - 0.34, 0.08, 1.38), GLASS)
        g.box((center, y - 0.045, z), (width - 0.42, 0.025, 1.24), GLASS_LIGHT)
        for dx in (-(width - 0.34) / 2, (width - 0.34) / 2):
            g.box((center + dx, y, z), (0.075, 0.13, 1.52), IVORY)
        g.box((center, y, z + 0.76), (width - 0.20, 0.14, 0.075), IVORY)
        g.box((center, y, z - 0.76), (width - 0.20, 0.16, 0.085), PAVING_DARK)


def build(g):
    """Gatehouse origin; globals above keep the gate line at Minda Road."""
    g.group("门房基座与入口前场")
    g.poly([(-5.8, -15.2), (5.8, -15.2), (6.8, -10.0), (6.8, 4.0),
            (-6.8, 4.0), (-6.8, -10.0)], -0.018, 0.060, PAVING)
    g.poly([(-3.7, -15.2), (3.7, -15.2), (4.2, -11.4), (-4.2, -11.4)],
           -0.012, 0.064, PAVING_DARK)

    g.group("西北门保安亭 · 墙身与通高玻璃")
    g.box((0, 0, 0.14), (6.35, 4.35, 0.28), "#58636A")
    g.box((0, 0, 0.46), (5.08, 3.38, 0.62), BOOTH)
    g.box((0, 1.47, 1.57), (4.78, 0.14, 2.48), BOOTH)
    g.box((0, -1.56, 0.62), (4.78, 0.14, 0.80), BOOTH)
    g.box((0, -1.56, 2.66), (4.78, 0.14, 0.40), BOOTH)
    for side in (-1, 1):
        x = side * 2.39
        g.box((x, 0, 0.62), (0.14, 3.20, 0.80), BOOTH)
        g.box((x, 0, 2.66), (0.14, 3.20, 0.40), BOOTH)
        for y in (-1.52, 1.52):
            g.box((x, y, 1.57), (0.14, 0.19, 1.68), BOOTH)
        g.box((x + side * 0.072, 0, 1.63), (0.035, 2.76, 1.42), GLASS)
        g.box((x + side * 0.094, 0, 1.63), (0.022, 2.58, 1.24), GLASS_LIGHT)
        for dz in (-0.35, 0.35):
            g.box((x + side * 0.105, 0, 1.63 + dz),
                  (0.025, 2.58, 0.045), MULLION)
    for left, right in ((-2.25, -0.78), (-0.70, 0.70), (0.78, 2.25)):
        center = (left + right) / 2
        g.box((center, -1.57, 1.63), (right - left, 0.075, 1.45), GLASS)
        g.box((center, -1.625, 1.63), (right - left - 0.11, 0.025, 1.25), GLASS_LIGHT)
    for x in (-2.29, -0.74, 0.74, 2.29):
        g.box((x, -1.62, 1.63), (0.10, 0.14, 1.58), MULLION)
    for z in (0.90, 2.36):
        g.box((0, -1.62, z), (4.62, 0.14, 0.095), MULLION)

    g.group("保安亭 · 门、雨棚与蓝灰四坡顶")
    g.box((2.445, 0.91, 1.42), (0.055, 1.02, 2.18), "#78909A")
    g.box((2.482, 0.91, 2.48), (0.045, 0.82, 0.07), "#344B59")
    g.box((2.49, 0.91, 1.38), (0.045, 0.055, 0.25), "#D6B768")
    g.box((0, 0, 2.93), (6.30, 4.55, 0.16), MULLION)
    _roof_block(g, (0, 0, 3.03), 3.82, 6.70, 4.82, ROOF)
    g.box((0, 0, 3.10), (5.70, 0.24, 0.16), ROOF_DARK)
    g.box((2.88, -0.35, 1.03), (0.38, 0.92, 0.66), "#B7BDB9")
    for z in (0.86, 0.98, 1.10, 1.22):
        g.box((3.08, -0.35, z), (0.025, 0.72, 0.045), "#747D7D")
    g.box((0, -2.39, 2.92), (2.55, 0.105, 0.57), SIGN)
    g.box((0, -2.452, 3.205), (2.66, 0.035, 0.035), AMBER)
    g.text("西北门", (0, -2.465, 2.92), 0.31, IVORY)

    g.group("跨民大路双车道伸缩栏杆与门柱")
    x = GATE_BARRIER_LOCAL_X
    for y in (GATE_BARRIER_YS[0], GATE_BARRIER_YS[-1]):
        g.box((x, y, 0.43), (0.88, 0.88, 0.78), "#99998E")
        g.box((x, y, 1.25), (0.56, 0.56, 1.32), "#E1DED2")
        g.box((x, y, 1.95), (0.68, 0.68, 0.14), "#6D7778")
        g.cyl((x, y, 2.10), 0.115, 0.20, AMBER, n=12)
    g.box((x, -29.0, 0.30), (1.28, 1.03, 0.48), "#777D79")
    g.box((x, -29.0, 1.02), (0.72, 0.68, 1.16), "#8E4740")
    g.box((x, -29.0, 1.68), (0.80, 0.76, 0.12), "#D9D8CF")
    g.cyl((x - 0.37, -29.0, 1.22), 0.19, 0.12, "#454E52", n=12)
    for direction in (-1, 1):
        start = -29.0 + direction * 0.48
        length = 12.10
        segment = length / 8
        for i in range(8):
            y = start + direction * (i + 0.5) * segment
            color = RED if i % 2 == 0 else WHITE
            g.box((x, y, 1.18), (0.17, segment - 0.025, 0.14), color)
            g.box((x, y, 1.18), (0.19, 0.028, 0.15),
                  WHITE if i % 2 == 0 else RED)
        tip = start + direction * length
        g.box((x, tip + direction * 0.075, 1.18), (0.20, 0.15, 0.17), AMBER)

    g.group("门栏护栏与防撞柱")
    for a, b in (((-5.7, -11.5), (-5.7, -3.7)),
                 ((5.7, -11.5), (5.7, -3.7))):
        for y in (a[1], b[1]):
            g.box((a[0], y, 0.66), (0.10, 0.10, 1.16), STEEL)
        g.box((a[0], (a[1] + b[1]) / 2, 1.02), (0.085, b[1] - a[1], 0.085), STEEL)
        g.box((a[0], (a[1] + b[1]) / 2, 0.56), (0.07, b[1] - a[1], 0.07), STEEL)
        for i in range(1, 7):
            y = a[1] + (b[1] - a[1]) * i / 7
            g.box((a[0], y, 0.79), (0.045, 0.045, 0.46), STEEL)
    for x in (-4.6, -3.3, 3.3, 4.6):
        g.cyl((x, -12.9, 0.47), 0.12, 0.86, STEEL, n=10)
        g.cyl((x, -12.9, 0.79), 0.125, 0.12, AMBER, n=10)


def build_kindergarten(g):
    """Low U-shaped kindergarten matching the OSM block north of the gate."""
    g.group("幼儿园前场、活动区与绿带")
    g.poly([(-34.0, -17.0), (34.0, -17.0), (34.0, 17.0), (-34.0, 17.0)],
           -0.020, 0.050, YARD)
    g.poly([(-12.5, -15.4), (12.5, -15.4), (12.5, -3.0), (-12.5, -3.0)],
           -0.012, 0.058, PLAY)
    g.poly([(-29.0, -15.4), (-15.5, -15.4), (-15.5, -8.0), (-29.0, -8.0)],
           -0.012, 0.055, LAWN)
    g.poly([(15.5, -15.4), (29.0, -15.4), (29.0, -8.0), (15.5, -8.0)],
           -0.012, 0.055, LAWN)
    for x, y, r, color in ((-21, -11.6, 1.45, "#A8C478"), (21, -11.6, 1.45, "#A8C478"),
                           (-2.2, -10.4, 1.1, "#D8B267"), (2.5, -12.1, 0.95, "#D87A68")):
        g.ell((x, y, 0.44), (r, r * .72, 0.27), color, 12, 5)

    g.group("幼儿园 · 暖红砖低层教学楼")
    g.box((0, 9.3, 3.88), (61.0, 13.4, 7.76), BRICK_LIGHT)
    g.box((0, 9.3, 0.58), (61.5, 13.8, 1.12), "#A88E82")
    g.box((0, 9.3, 4.12), (61.5, 13.8, 0.18), IVORY)
    for side in (-1, 1):
        x = side * 22.5
        g.box((x, 0.1, 3.42), (14.2, 12.6, 6.84), BRICK)
        g.box((x, 0.1, 0.54), (14.6, 13.0, 1.04), "#9E867B")
        g.box((x, 0.1, 3.66), (14.6, 13.0, 0.16), IVORY)
        _roof_block(g, (x, 0.1, 6.84), 8.85, 15.2, 13.6, TERRACOTTA)
    _roof_block(g, (0, 9.3, 7.76), 10.20, 62.2, 14.6, TERRACOTTA)

    g.group("幼儿园 · 成排高窗与入口")
    _window_row(g, -27.5, -16.5, -5.94, 2.15, 5)
    _window_row(g, 16.5, 27.5, -5.94, 2.15, 5)
    _window_row(g, -27.5, -16.5, -5.94, 5.18, 5)
    _window_row(g, 16.5, 27.5, -5.94, 5.18, 5)
    _window_row(g, -26.5, 26.5, 2.53, 2.22, 13)
    _window_row(g, -26.5, 26.5, 2.53, 5.22, 13)
    g.box((0, 2.48, 1.40), (4.8, 0.22, 2.72), "#934C43")
    g.box((0, 2.32, 1.43), (4.0, 0.07, 2.46), GLASS)
    for x in (-1.98, -0.66, 0.66, 1.98):
        g.box((x, 2.25, 1.43), (0.075, 0.10, 2.46), IVORY)
    g.box((0, 1.72, 2.92), (5.55, 1.25, 0.15), "#704C43")
    g.box((0, 1.72, 2.84), (5.35, 1.05, 0.085), IVORY)

    g.group("幼儿园 · 低围栏与树列")
    for y in (-18.5, 18.5):
        for i in range(13):
            x = -33.0 + i * 5.5
            if y < 0 and abs(x) < 4.4:
                continue
            g.box((x, y, 0.73), (0.11, 0.11, 1.30), STEEL)
            if i < 12:
                g.box((x + 2.75, y, 1.18), (5.35, 0.075, 0.075), STEEL)
                g.box((x + 2.75, y, 0.65), (5.35, 0.065, 0.065), STEEL)
    for x in (-34.8, 34.8):
        g.box((x, 0, 1.18), (0.08, 37.0, 0.08), STEEL)
        g.box((x, 0, 0.65), (0.07, 37.0, 0.07), STEEL)
        for y in (-18.5, -9.2, 0, 9.2, 18.5):
            g.box((x, y, 0.73), (0.11, 0.11, 1.30), STEEL)
