"""Athletics grounds for the north and south campuses, in local metres."""

from functools import partial
from math import acos, atan2, ceil, cos, hypot, pi, sin, tau


HALF_STRAIGHT = 42.195
INNER_RADIUS = 36.50
LANE_WIDTH = 1.22
LANES = 8
OUTER_RADIUS = INNER_RADIUS + LANES * LANE_WIDTH
TRACK_Z = 0.087
FIELD_Z = 0.105
WHITE = "#FAF5E9"
CONCRETE = "#A9ADA4"
STEEL = "#687A80"
DARK_STEEL = "#485B63"
VERGE = "#788665"
WALK = "#ABA99B"
TRACK_RED = "#A84D3E"
INFIELD = "#4E6B3E"
STAND_WHITE = "#E5E1D5"
NORTH_SMALL_PITCH_SIZE = (32.0, 18.0)  # Playable length and width, in metres.
NORTH_WIND_COURT_DECK = (57.0, 40.0, 0.315)


def _oval(radius):
    return [
        (center + radius * cos(theta), radius * sin(theta))
        for center, start in ((HALF_STRAIGHT, -pi / 2), (-HALF_STRAIGHT, pi / 2))
        for theta in (start + pi * i / 48 for i in range(49))
    ]


def _ring(g, inner, outer, z, color):
    count = len(inner)
    vertices = [(x, y, z) for x, y in inner + outer]
    faces = [
        (i + count, (i + 1) % count + count, (i + 1) % count, i)
        for i in range(count)
    ]
    g.mesh(vertices, faces, color)


def _rect(g, x0, x1, y0, y1, base, top, color):
    g.box(
        ((x0 + x1) / 2, (y0 + y1) / 2, (base + top) / 2),
        (x1 - x0, y1 - y0, top - base), color,
    )


def _paint(g, x0, x1, y0, y1, z, color=WHITE):
    g.mesh(
        [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
        [(0, 1, 2, 3)], color,
    )


def _stroke(g, p, q, width, z, color=WHITE):
    dx, dy = q[0] - p[0], q[1] - p[1]
    factor = width / (2 * hypot(dx, dy))
    nx, ny = -dy * factor, dx * factor
    g.mesh(
        [
            (p[0] - nx, p[1] - ny, z), (q[0] - nx, q[1] - ny, z),
            (q[0] + nx, q[1] + ny, z), (p[0] + nx, p[1] + ny, z),
        ],
        [(0, 1, 2, 3)], color,
    )


def _arc(g, x, y, radius, a, b, width, z, segments=32):
    inner, outer = radius - width / 2, radius + width / 2
    angles = [a + (b - a) * i / segments for i in range(segments + 1)]
    points = [(x + r * cos(t), y + r * sin(t), z) for r in (inner, outer) for t in angles]
    stride = segments + 1
    g.mesh(points, [(i + stride, i + 1 + stride, i + 1, i) for i in range(segments)], WHITE)


def _lane_numbers(g, finish_x, z):
    digits = ("bc", "abged", "abgcd", "fgbc", "afgcd", "afgecd", "abc", "abcdefg")
    segments = {
        "a": (-0.20, 0.20, 0.33, 0.40), "g": (-0.20, 0.20, -0.035, 0.035),
        "d": (-0.20, 0.20, -0.40, -0.33), "f": (-0.27, -0.20, 0.035, 0.33),
        "b": (0.20, 0.27, 0.035, 0.33), "e": (-0.27, -0.20, -0.33, -0.035),
        "c": (0.20, 0.27, -0.33, -0.035),
    }
    for lane, digit in enumerate(digits):
        y = -INNER_RADIUS - (lane + 0.5) * LANE_WIDTH
        for segment in digit:
            a, b, c, d = segments[segment]
            _paint(g, finish_x + a, finish_x + b, y + c, y + d, z)


def _track(g):
    g.group("田径场基层与环形通道")
    g.poly(_oval(50.65), 0.0, 0.071, VERGE)
    _ring(g, _oval(OUTER_RADIUS + 0.39), _oval(OUTER_RADIUS + 0.53), 0.077, "#626D63")
    g.poly(_oval(INNER_RADIUS - 0.12), 0.062, 0.082, INFIELD)

    g.group("八道塑胶跑道")
    lane_colors = (TRACK_RED,) * LANES
    for i, color in enumerate(lane_colors):
        radius = INNER_RADIUS + i * LANE_WIDTH
        _ring(g, _oval(radius), _oval(radius + LANE_WIDTH), TRACK_Z, color)
    _ring(g, _oval(INNER_RADIUS - 0.12), _oval(INNER_RADIUS), TRACK_Z + 0.003, "#D5D7CB")
    _ring(g, _oval(OUTER_RADIUS), _oval(OUTER_RADIUS + 0.18), TRACK_Z - 0.004, "#955A51")

    g.group("跑道分道线与起终点")
    for i in range(LANES + 1):
        radius = INNER_RADIUS + LANE_WIDTH * i
        _ring(g, _oval(radius - 0.03), _oval(radius + 0.03), TRACK_Z + 0.009, WHITE)
    finish = 37.20
    _paint(g, finish - 0.05, finish + 0.05, -OUTER_RADIUS, -INNER_RADIUS, TRACK_Z + 0.016)
    _lane_numbers(g, finish - 2.05, TRACK_Z + 0.013)
    for lane in range(1, LANES):
        inner = INNER_RADIUS + lane * LANE_WIDTH + 0.11
        outer = inner + LANE_WIDTH - 0.22
        r = INNER_RADIUS + lane * LANE_WIDTH + 0.20
        stagger = tau * (r - (INNER_RADIUS + 0.30)) - (HALF_STRAIGHT - finish)
        theta = -pi / 2 + stagger / r
        _stroke(
            g, (HALF_STRAIGHT + inner * cos(theta), inner * sin(theta)),
            (HALF_STRAIGHT + outer * cos(theta), outer * sin(theta)),
            0.080, TRACK_Z + 0.013,
        )


def _apron(g, south):
    def outline(offset):
        return [
            (center + (50.65 + offset * (sin(t) ** 2 if south else 1)) * cos(t),
             (50.65 + offset) * sin(t))
            for center, start in ((HALF_STRAIGHT, -pi / 2), (-HALF_STRAIGHT, pi / 2))
            for t in (start + pi * i / 48 for i in range(49))
        ]

    # The south ends meet existing streets. Widen the flanks inside that limit.
    g.group("场外绿灰缓冲带与步行环")
    offsets = (0, 3.25, 3.42, 6.20, 6.37)
    borders = [outline(d) for d in offsets]
    for inner, outer, color in zip(borders, borders[1:], (VERGE, "#96988A", WALK, "#858C7C")):
        _ring(g, inner, outer, 0.048, color)

    g.group("环沟盖板")
    for index in range(0, len(borders[2]) - 1, 4):
        x0, y0 = borders[2][index]
        x1, y1 = borders[2][index + 1]
        angle = atan2(y1 - y0, x1 - x0)
        g.box((x0 + 0.17 * cos(angle), y0 + 0.17 * sin(angle), 0.052),
              (0.34, 0.27, 0.014), "#646F64", angle)
    for y in (-54.12, 54.12):
        for x in range(-38, 41, 10):
            g.box((x, y, 0.052), (0.45, 0.26, 0.014), "#646F64")

    g.group("场外分段护栏")
    # Leave both end approaches and the straight-side entrances open.
    fence = outline(2.8)
    for start, end in ((5, 17), (31, 43), (54, 66), (80, 92)):
        points = fence[start:end + 1:2]
        for x, y in points:
            g.beam((x, y, 0.04), (x, y, 1.27), 0.042, "#526D5D", n=8)
        for a, b in zip(points, points[1:]):
            for z, radius in ((0.21, 0.021), (1.22, 0.030)):
                g.beam((*a, z), (*b, z), radius, "#526D5D", n=6)
            for i in range(1, 12):
                f = i / 12
                x, y = (a[k] + f * (b[k] - a[k]) for k in (0, 1))
                g.beam((x, y, 0.21), (x, y, 1.22), 0.014, "#657966", n=4)


def _precinct_base(g, south):
    g.group("球场用地与入口铺地")
    # Regrade the old pale pads at the model datum. At the south ends stop
    # below the existing north sidewalk, and leave the south approach open.
    x0, x1, y0, y1 = (-92.93, 96, -75.5, 59.5) if south else (-89.0, 89.0, -49.5, 58.0)
    _rect(g, x0, x1, y0, y1, -0.012, 0.023, "#89AA65")
    if south:
        # The southern approach keeps paved shoulders around the curved grass belt.
        entries = (
            [(67, -75), (90.3, -75), (95.1, -70), (95.1, -30), (90.5, -28.5),
             (84.3, -36), (78.6, -44.1), (66, -53.5)],
            [(68, 55.9), (80.4, 42.4), (91.5, 29.2), (95.1, 28.8), (95.1, 59.5),
             (70.5, 59.5)],
        )
    else:
        # The north ground opens onto a fan-shaped paved landing on its southwest bend.
        entries = (
            [(-96.4, -3.0), (-94.1, -6.5), (-85.0, 5.2), (-79.5, 21.6),
             (-67.2, 44.7), (-57.5, 53.6), (-63.9, 63.8), (-79.2, 56.9),
             (-96.4, 30.4)],
        )
    for polygon in entries:
        g.poly(polygon, 0.023, 0.035, WALK)

    g.group("入口铺地接缝")
    if south:
        for x in (74.5, 80.5, 86.5, 92.5):
            a = -74.4 if x < 90.3 else -71.2
            b = -50.0 + (x - 74.5) * 1.06
            _stroke(g, (x, a), (x, b), 0.070, 0.037, "#989B8D")
    else:
        for a, b in (((-95.8, 16.8), (-89.2, 6.2)), ((-95.4, 30.4), (-84.6, 18.1)),
                     ((-86.8, 44.7), (-77.4, 29.4)), ((-74.7, 55.6), (-68.8, 43.2))):
            _stroke(g, a, b, 0.073, 0.037, "#989B8D")


def _event_aprons(g, south):
    g.group("半圆区塑胶缓冲与草地")
    radius = INNER_RADIUS - 0.22
    cutoff = 55.0
    start = acos((cutoff - HALF_STRAIGHT) / radius)
    for end in (-1, 1):
        arc = [
            (end * (HALF_STRAIGHT + radius * cos(t)), radius * sin(t))
            for t in (-start + 2 * start * i / 48 for i in range(49))
        ]
        g.poly(arc, 0.083, 0.085, "#8D5149")
    # Retain the two grassy pockets visible at the far bend in each aerial.
    end = -1 if south else 1
    for side in (-1, 1):
        g.poly([(end * x, side * y) for x, y in
                ((55.25, 3.2), (69.4, 3.2), (76.2, 7.1), (74.4, 13.8),
                 (70.7, 19.6), (55.25, 26.2))], 0.086, 0.088, "#487C55")


def _turf(g):
    g.group("足球场条纹草坪")
    # Small coherent value changes are baked into the mesh palette for the RGB exporters.
    # The channel videos show worn, grey-green grass rather than vivid lime.
    # Keep the mowing bands but compress their contrast to a few RGB levels.
    palettes = (
        ("#3F5F44", "#406045", "#416146", "#426247", "#436348"),
        ("#47674A", "#48684B", "#49694C", "#4A6A4D", "#4B6B4E"),
    )
    columns, rows = 4, 29
    for band in range(14):
        x0 = -52.5 + band * 7.5
        vertices = []
        for j in range(rows + 1):
            for i in range(columns + 1):
                x, y = x0 + 7.5 * i / columns, -34 + 68 * j / rows
                if 0 < i < columns:
                    x += 0.48 * sin(2.51 * i + 1.67 * j + 0.83 * band)
                if 0 < j < rows:
                    y += 0.56 * sin(1.12 * (band * columns + i) + 2.73 * j)
                vertices.append((x, y, FIELD_Z))
        faces = [[], [], [], [], []]
        for j in range(rows):
            for i in range(columns):
                index = j * (columns + 1) + i
                quad = (index, index + 1, index + columns + 2, index + columns + 1)
                x, y, _ = vertices[index]
                tone = (0.98 * sin(0.31 * x + 0.47 * y) * sin(0.62 * y - 0.18 * x)
                        + 0.55 * cos(0.86 * x - 0.66 * y) + 0.45 * sin(1.79 * x + 0.72 * y))
                faces[max(0, min(4, round(2 + tone)))].append(quad)
        for color, quads in zip(palettes[band % 2], faces):
            if quads:
                indices = sorted({i for quad in quads for i in quad})
                remap = {old: i for i, old in enumerate(indices)}
                g.mesh([vertices[i] for i in indices], [tuple(remap[i] for i in quad) for quad in quads], color)


def _pitch(g):
    _turf(g)
    g.group("足球场标准划线")
    # Pitch dimensions are measured to the outside of the touch and goal lines.
    z = FIELD_Z + 0.010
    for y0 in (-34.0, 33.88):
        _paint(g, -52.5, 52.5, y0, y0 + 0.12, z)
    for x0 in (-52.5, 52.38):
        _paint(g, x0, x0 + 0.12, -33.88, 33.88, z)
    _paint(g, -0.06, 0.06, -33.88, 33.88, z)
    circle = [(cos(tau * i / 64), sin(tau * i / 64)) for i in range(64)]
    _ring(
        g, [(x * 9.09, y * 9.09) for x, y in circle],
        [(x * 9.21, y * 9.21) for x, y in circle], z + 0.006, WHITE,
    )
    arc_angle = acos(5.50 / 9.15)
    for end in (-1, 1):
        for depth, half_width in ((16.5, 20.16), (5.5, 9.16)):
            front = 52.50 - depth
            for y0 in (-half_width, half_width - 0.12):
                x0, x1 = sorted((end * front, end * 52.38))
                _paint(g, x0, x1, y0, y0 + 0.12, z)
            x0, x1 = sorted((end * front, end * (front + 0.12)))
            _paint(g, x0, x1, 0.12 - half_width, half_width - 0.12, z)
        center_angle = pi if end == 1 else 0.0
        _arc(g, end * 41.5, 0.0, 9.15,
             center_angle - arc_angle, center_angle + arc_angle, 0.12, z + 0.006)
        g.cyl((end * 41.50, 0, z), 0.11, 0.016, WHITE, n=16)
    g.cyl((0, 0, z + 0.003), 0.11, 0.019, WHITE, n=16)
    for x, y, start in ((52.44, 33.94, pi), (-52.44, 33.94, -pi / 2),
                        (-52.44, -33.94, 0.0), (52.44, -33.94, pi / 2)):
        _arc(g, x, y, 1.0, start, start + pi / 2, 0.12, z + 0.006, 12)

    g.group("四角旗")
    for x in (-52.46, 52.46):
        for y in (-33.96, 33.96):
            g.cyl((x, y, 0.89), 0.038, 1.59, WHITE, n=8)
            tip = x + (0.49 if x < 0 else -0.49)
            g.mesh(
                [(x, y - 0.01, 1.68), (tip, y + 0.08, 1.47), (x, y - 0.01, 1.27)],
                [(0, 1, 2)], "#DFA63F",
            )


def _goals(g):
    for end, name in ((-1, "西侧球门及球网"), (1, "东侧球门及球网")):
        g.group(name)

        def point(depth, y, height):
            return (end * (52.44 + depth), y, FIELD_Z + height)

        half = 3.72
        net = "#D3DCCA"
        for y in (-half, half):
            g.beam(point(0, y, 0), point(0, y, 2.50), 0.061, WHITE, n=10)
            g.beam(point(0, y, 2.50), point(0.91, y, 2.50), 0.035, WHITE, n=6)
            g.beam(point(0.91, y, 2.50), point(2.15, y, 0.04), 0.038, WHITE, n=6)
            g.beam(point(2.15, y, 0.04), point(0, y, 0.04), 0.040, WHITE, n=6)
        g.beam(point(0, -half, 2.50), point(0, half, 2.50), 0.061, WHITE, n=10)
        g.beam(point(2.15, -half, 0.04), point(2.15, half, 0.04), 0.041, WHITE, n=6)
        g.beam(point(0.91, -half, 2.50), point(0.91, half, 2.50), 0.032, WHITE, n=6)
        for i in range(1, 23):
            y = -half + 2 * half * i / 23
            g.beam(point(0.04, y, 2.49), point(0.91, y, 2.49), 0.012, net, n=4)
            g.beam(point(0.91, y, 2.49), point(2.15, y, 0.07), 0.012, net, n=4)
        for i in range(1, 8):
            t = i / 8
            z = 0.07 + 2.42 * t
            back = 2.15 - 1.24 * t
            g.beam(point(back, -half, z), point(back, half, z), 0.012, net, n=4)
            for y in (-half, half):
                g.beam(point(0.024, y, z), point(back, y, z), 0.011, net, n=4)
        for i in range(1, 4):
            depth = 0.91 * i / 4
            g.beam(point(depth, -half, 2.49), point(depth, half, 2.49), 0.012, net, n=4)
        for y in (-half, half):
            for t in (0.25, 0.50, 0.75):
                g.beam(point(0.91 * t, y, 2.49), point(2.15 * t, y, 0.07), 0.011, net, n=4)


def _jump(g, side):
    g.group("跳远助跑道与起跳板")
    x = 62.0 * side
    _rect(g, x - 0.78, x + 0.78, -23.2, 18.85, 0.082, 0.103, "#A8675D")
    for edge in (x - 0.64, x + 0.59):
        _paint(g, edge, edge + 0.05, -23.2, 18.85, 0.111)
    for y in (16.83, 17.84):
        _rect(g, x - 0.59, x + 0.59, y, y + 0.20, 0.102, 0.118, WHITE)

    g.group("跳远沙坑与围边")
    _rect(g, x - 1.42, x + 1.42, 19.55, 27.76, 0.083, 0.115, "#CDAE7D")
    for edge in (x - 1.58, x + 1.42):
        _rect(g, edge, edge + 0.16, 19.39, 27.92, 0.083, 0.153, CONCRETE)
    for y in (19.39, 27.76):
        _rect(g, x - 1.42, x + 1.42, y, y + 0.16, 0.083, 0.153, CONCRETE)
    for i in range(9):
        y = 19.95 + i * 0.84
        _stroke(g, (x - 1.24, y), (x + 1.24, y + 0.06), 0.027, 0.117, "#CCAB71")


def _lighting(g):
    g.group("四角照明灯塔")
    for x in (-74.0, 74.0):
        for y in (-36.55, 36.55):
            g.box((x, y, 0.19), (1.45, 1.45, 0.38), CONCRETE)
            g.cyl((x, y, 0.43), 0.40, 0.13, STEEL, n=12)
            for z0, z1, radius in ((0.46, 8.0, 0.21), (8.0, 15.6, 0.165), (15.6, 21.8, 0.125)):
                g.cyl((x, y, (z0 + z1) / 2), radius, z1 - z0, "#AEB7B6", n=12)
            for z in (7.98, 15.57):
                g.cyl((x, y, z), 0.23 if z < 10 else 0.18, 0.18, STEEL, n=12)
            # The lamp bar is perpendicular to the horizontal aiming direction.
            length = hypot(x, y)
            fx, fy = -x / length, -y / length
            tx, ty = -fy, fx
            angle = atan2(ty, tx)
            g.beam((x - tx * 1.69, y - ty * 1.69, 21.52),
                   (x + tx * 1.69, y + ty * 1.69, 21.52), 0.083, STEEL, n=8)
            for offset in (-1.35, -0.67, 0.0, 0.67, 1.35):
                for row in (0, 1):
                    px = x + tx * offset + fx * (0.19 + row * 0.18)
                    py = y + ty * offset + fy * (0.19 + row * 0.18)
                    pz = 21.67 + row * 0.47
                    g.box((px, py, pz), (0.56, 0.32, 0.37), DARK_STEEL, angle)
                    g.box((px + fx * 0.17, py + fy * 0.17, pz - 0.033),
                          (0.45, 0.055, 0.25), "#F3EBDD", angle)
                g.beam((x + tx * offset, y + ty * offset, 21.53),
                       (x + tx * offset + fx * 0.31, y + ty * offset + fy * 0.31, 22.15),
                       0.039, STEEL, n=6)


def _profile(g, x0, x1, cross_section, side, color):
    polygon = [(side * d, z) for d, z in cross_section]
    area = sum(
        y0 * z1 - z0 * y1
        for (y0, z0), (y1, z1) in zip(polygon, polygon[1:] + polygon[:1])
    )
    if area < 0:
        polygon.reverse()
    count = len(polygon)
    v = [(x, y, z) for x in (x0, x1) for y, z in polygon]
    f = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    for i in range(count):
        j = (i + 1) % count
        f.append((i, j, j + count, i + count))
    g.mesh(v, f, color)


def _seat(g, x, d, z, side, color):
    # A continuous shell with a turned front edge and backrest lip.
    contour = (
        (d - 0.23, z + 0.354), (d - 0.24, z + 0.427), (d + 0.089, z + 0.423),
        (d + 0.167, z + 0.709), (d + 0.221, z + 0.665),
    )
    vertices = [(xx, side * yy, zz) for xx in (x - 0.246, x + 0.246) for yy, zz in contour]
    faces = [(i, i + 5, i + 6, i + 1) for i in range(4)]
    if side < 0:
        faces = [face[::-1] for face in faces]
    g.mesh(vertices, faces, color)


def _stand_box(g, side, x0, x1, d0, d1, z0, z1, color):
    y0, y1 = sorted((side * d0, side * d1))
    _rect(g, x0, x1, y0, y1, z0, z1, color)


def _stand_beam(g, side, a, b, radius, color, n=6):
    g.beam((a[0], side * a[1], a[2]), (b[0], side * b[1], b[2]), radius, color, n=n)


def _steps(g, side, x0, x1, front, base, rows, tread, rise, color):
    contour = [(front, base), (front + rows * tread, base)]
    for i in reversed(range(rows)):
        z = base + (i + 1) * rise
        contour.extend(((front + (i + 1) * tread, z), (front + i * tread, z)))
    _profile(g, x0, x1, contour, side, color)


def _seating(g, side, x0, x1, front, base, rows, tread, rise, color, pitch):
    box = partial(_stand_box, g, side)
    count = int((x1 - x0 - 0.18) / pitch)
    for row in range(rows):
        d = front + (row + 0.56) * tread
        z = base + (row + 1) * rise
        box(x0 + 0.35, x1 - 0.35, d - 0.028, d + 0.092, z + 0.22, z + 0.414, DARK_STEEL)
        for x in range(1, count, 6):
            px = x0 + (x1 - x0) * x / count
            box(px - 0.042, px + 0.042, d - 0.023, d + 0.072, z, z + 0.22, DARK_STEEL)
        for i in range(count):
            x = x0 + (x1 - x0) * (i + 0.5) / count
            _seat(g, x, d, z, side, color)


def _level_rail(g, side, x0, x1, d, base, color, spacing=2.55):
    beam = partial(_stand_beam, g, side)
    segments = ceil((x1 - x0) / spacing)
    for i in range(segments + 1):
        x = x0 + (x1 - x0) * i / segments
        beam((x, d, base), (x, d, base + 0.97), 0.038, color)
    for h, radius in ((0.47, 0.025), (0.96, 0.043)):
        beam((x0, d, base + h), (x1, d, base + h), radius, color)


def _rake_rail(g, side, x, front, base, rows, tread, rise, color):
    beam = partial(_stand_beam, g, side)
    steps = sorted({0, rows, *range(3, rows, 3)})
    posts = [(x, front + i * tread, base + i * rise) for i in steps]
    for px, d, z in posts:
        beam((px, d, z), (px, d, z + 0.93), 0.032, color)
    _, last, top = posts[-1]
    beam((x, front, base + 0.93), (x, last, top + 0.93), 0.039, color)


def _south_membrane(g):
    side = -1
    beam = partial(_stand_beam, g, side)
    box = partial(_stand_box, g, side)
    left, span = -45.6, 91.2
    front, rear = 52.45, 73.15
    per_bay, depth_steps = 10, 10
    columns = 6 * per_bay

    def roof_point(i, j):
        bay = i / per_bay
        t = j / depth_steps
        wave = abs(sin(pi * bay))
        x = left + span * i / columns
        d = front + (rear - front) * t + 0.59 * wave * (2 * t - 1)
        z = (8.72 + 0.48 * t + 0.30 * sin(pi * t)
             + wave * (1.35 + 0.24 * (1 - t) - 0.56 * sin(pi * t)))
        return x, side * d, z

    g.group("南区六跨张拉膜屋面")
    points = [roof_point(i, j) for i in range(columns + 1) for j in range(depth_steps + 1)]
    count, stride = len(points), depth_steps + 1
    shell = points + [(x, y, z - 0.11) for x, y, z in points]
    top = [(i * stride + j, i * stride + j + 1,
            (i + 1) * stride + j + 1, (i + 1) * stride + j)
           for i in range(columns) for j in range(depth_steps)]
    rim = ([i * stride for i in range(columns + 1)]
           + [columns * stride + j for j in range(1, depth_steps + 1)]
           + [i * stride + depth_steps for i in reversed(range(columns))]
           + list(reversed(range(1, depth_steps))))
    faces = top + [tuple(i + count for i in reversed(face)) for face in top]
    faces += [(a, b, b + count, a + count) for a, b in zip(rim, rim[1:] + rim[:1])]
    g.mesh(shell, faces, "#D9D3C2")
    # The footage looks up at a deep, dark timber/steel soffit; the pale top
    # alone vanished against the sky at street distance and hid the canopy.
    soffit = ([(x, y, z - 0.115) for x, y, z in points]
              + [(x, y, z - 0.155) for x, y, z in points])
    g.mesh(soffit, top + [tuple(i + count for i in reversed(face)) for face in top],
           "#3B4043")

    g.group("南区膜边压索与七道挑檐桁架")
    steel, glint = "#454C50", "#5B6060"
    for edge in (0, depth_steps):
        edge_points = [roof_point(i, edge) for i in range(columns + 1)]
        for a, b in zip(edge_points, edge_points[1:]):
            g.beam(a, b, 0.085, "#BDB5A2", n=6)
    for i in range(7):
        x = left + span * i / 6
        line = [(x, -y, z - 0.14) for x, y, z in
                (roof_point(i * per_bay, j) for j in range(depth_steps + 1))]
        # A deep root section tapers along the exposed triangular cantilever.
        lower = [(x, d, 8.43 - 1.66 * (d - front) / (rear - front)) for _, d, _ in line]
        for a, b in zip(line, line[1:]):
            beam(a, b, 0.124, steel, 8)
        beam(lower[0], lower[-1], 0.115, steel, 8)
        for j in range(0, depth_steps, 2):
            beam(line[j], lower[j], 0.065, glint)
            beam(lower[j], line[j + 2], 0.077, steel)
        beam(line[-1], lower[-1], 0.088, steel)
        d = rear - 0.40
        box(x - 0.37, x + 0.37, d - 0.34, d + 0.34, 0.026, 0.60, "#C4BEB0")
        beam((x, d, 0.60), (x, d, 8.98), 0.196, steel, 10)
        beam((x, d, 5.72), (x, d - 2.85, 7.06), 0.10, steel)

    g.group("南区长向联结桁架")
    d = rear - 2.97
    for z, radius in ((8.99, 0.098), (7.06, 0.092)):
        beam((left, d, z), (-left, d, z), radius, steel, 8)
    for i in range(24):
        a = left + span * i / 24
        b = left + span * (i + 1) / 24
        low, high = 7.06, 8.99
        az, bz = (low, high) if i % 2 == 0 else (high, low)
        beam((a, d, az), (b, d, bz), 0.061, glint)
    for i in range(7):
        x = left + span * i / 6
        beam((x, d, 7.06), (x, d, 8.99), 0.063, steel)


def _south_dugouts(g):
    g.group("南区一对蓝色替补席")
    side = -1
    box = partial(_stand_box, g, side)
    beam = partial(_stand_beam, g, side)
    # The exposed entrance and end frames keep the bench visible in RGB exports.
    profile = [(48.04 + 2.14 * sin(pi * i / 16),
                0.29 + 2.12 * cos(pi * i / 16)) for i in range(9)]
    panel, frame = "#7B939C", "#536C7E"
    for cx in (-22.8, 22.8):
        box(cx - 3.44, cx + 3.44, 47.94, 50.32, 0.048, 0.22, "#BCBEB3")
        _profile(g, cx - 3.22, cx + 3.22,
                 profile + [(d, z - 0.033) for d, z in reversed(profile)], side, panel)
        for x in (cx - 3.22, cx - 1.61, cx, cx + 1.61, cx + 3.22):
            for (a, za), (b, zb) in zip(profile, profile[1:]):
                beam((x, a, za - 0.044), (x, b, zb - 0.044), 0.038, frame)
        for d, z in (profile[0], profile[-1]):
            beam((cx - 3.24, d, z), (cx + 3.24, d, z), 0.045, frame)
        for offset in (-2.56, -1.92, -1.28, -0.64, 0, 0.64, 1.28, 1.92, 2.56):
            _seat(g, cx + offset, 49.23, 0.22, side, "#465D6B")
        box(cx - 2.91, cx + 2.91, 49.25, 49.36, 0.48, 0.65, frame)
        for x in (cx - 2.70, cx, cx + 2.70):
            box(x - 0.044, x + 0.044, 49.27, 49.35, 0.20, 0.49, frame)


def _south_stand(g):
    side = -1
    box = partial(_stand_box, g, side)
    deck, front, tread, rise, rows = 2.14, 53.38, 1.08, 0.40, 8
    last, top = front + tread * rows, deck + rise * rows
    extent = 44.9
    aisles = ((-32.9, -31.2), (-14.9, -13.15), (13.15, 14.9), (31.2, 32.9))
    edges = (-extent, *(a for gap in aisles for a in gap), extent)
    bays = list(zip(edges[::2], edges[1::2]))
    doors = ((-12.55, -9.75), (9.75, 12.55))
    walls = (-extent, *(a for door in doors for a in door), extent)

    g.group("南区看台白色基座与暗门洞")
    box(-48.2, 48.2, 51.18, 69.85, 0.021, 0.24, "#BDBAA9")
    box(-extent, extent, 54.31, 61.95, 2.01, deck, "#D1CBBE")
    for a, b in zip(walls[::2], walls[1::2]):
        box(a, b, 53.46, 54.46, 0.24, 2.02, STAND_WHITE)
    box(-extent, extent, 53.43, 54.47, 2.00, deck, "#EAE7DA")
    for a, b in doors:
        box(a, b, 56.11, 56.30, 0.24, 2.02, "#444646")
        for x in (a + 0.04, b - 0.04):
            box(x - 0.043, x + 0.043, 53.44, 54.08, 0.24, 2.02, "#8D8B80")
    for a, b in ((-extent, -extent + 0.27), (extent - 0.27, extent)):
        box(a, b, 54.46, 62.35, 0.24, deck, "#D1CDC0")
    box(-extent, extent, last, 64.25, 0.24, top, "#D4D0C2")
    box(-extent, extent, 64.07, 64.27, top, top + 0.83, STAND_WHITE)

    g.group("南区看台阶梯及入口")
    for a, b in bays:
        _steps(g, side, a, b, front, deck, rows, tread, rise, "#C8C7BA")
    for a, b in aisles:
        _steps(g, side, a, b, front, deck, rows * 2, tread / 2, rise / 2, "#D5D2C7")
        _steps(g, side, a, b, 50.04, 0.24, 10, (front - 50.04) / 10, (deck - 0.24) / 10,
               "#D5D2C7")
        x = (a + b) / 2
        _rake_rail(g, side, x, 50.04, 0.24, 10, (front - 50.04) / 10, (deck - 0.24) / 10, STEEL)
        _rake_rail(g, side, x, front, deck, rows, tread, rise, STEEL)
    for a, b in bays:
        _level_rail(g, side, a + 0.22, b - 0.22, front + 0.09, deck + 0.14, "#8F9893")

    g.group("南区绿橙分区阶梯座席")
    for bay, (a, b) in enumerate(bays):
        color = "#983C2C" if bay in (0, 4) else "#A44330"
        _seating(g, side, a, b, front, deck, rows, tread, rise, color, 0.60)

    g.group("南区中央白色主席台和蓝座")
    d = front + 5 * tread
    platform = top + 0.12
    box(-6.10, 6.10, d, last + 0.18, deck + 5 * rise, platform, "#C6C3B7")
    box(-6.11, 6.11, d - 0.16, d + 0.14, deck + 5 * rise - 0.01, platform + 0.30, "#F0EDE2")
    box(-6.14, 6.14, d - 0.21, d + 0.19, platform + 0.28, platform + 0.36, "#DFDCD1")
    _seating(g, side, -5.15, 5.15, d + 1.25, platform, 1, 1.0, 0, "#538BB8", 0.71)

    _south_membrane(g)
    _south_dugouts(g)


def _north_crest(g, y):
    g.group("北区看台中央校徽")
    red, white = "#A04440", "#F5F0E4"
    z = 3.68
    for r, a, b, color in ((0.92, y, y + 0.081, white), (0.83, y - 0.025, y + 0.004, red),
                           (0.713, y - 0.048, y - 0.020, white)):
        g.beam((0, a, z), (0, b, z), r, color, n=32)
    face = y - 0.051
    curve = [(0.46 * i / 6, face, z + 0.085 - 0.19 * (i / 6) ** 2) for i in range(-6, 7)]
    for a, b in zip(curve, curve[1:]):
        g.beam(a, b, 0.035, red, n=6)
    g.beam((0, face, z - 0.14), (0, face, z + 0.44), 0.044, red, n=6)
    for x, color in ((-0.104, "#3C7867"), (0.104, "#BA9145")):
        g.beam((x, face, z + 0.235), (x, face, z + 0.404), 0.033, color, n=6)
    g.text("1951", (0, face - 0.032, z - 0.40), 0.25, red)


def _north_stand(g):
    white, brick, steel = "#E8E5DA", "#976153", "#555B5E"
    front, tread, rise, rows, base = 52.76, 1.05, 0.45, 7, 0.23
    rear, top = front + rows * tread, base + rows * rise
    scale = 62.0 / 70.45
    sr = lambda a, b: (a * scale, b * scale)

    g.group("北区露天翼席与白色楼梯")
    _rect(g, -62.0, 62.0, 51.30, 66.00, 0.021, base, "#BBB9AC")
    seat_ranges = tuple(sr(*pair) for pair in
                        ((-68.65, -54.9), (-53.31, -36.45), (-34.85, -19.65),
                         (19.65, 34.85), (36.45, 53.31), (54.9, 68.65)))
    aisles = tuple(sr(*pair) for pair in
                   ((-54.9, -53.31), (-36.45, -34.85), (34.85, 36.45), (53.31, 54.9)))
    for x0, x1 in seat_ranges:
        _steps(g, 1, x0, x1, front, base, rows, tread, rise, "#C5C7BE")
    for x0, x1 in aisles:
        _steps(g, 1, x0, x1, front, base, 2 * rows, tread / 2, rise / 2, white)
    for x0, x1 in (sr(-68.65, -19.65), sr(19.65, 68.65)):
        _rect(g, x0, x1, rear, 62.80, base, top, "#C9C7BC")
    for x0, x1 in (sr(-70.35, -68.65), sr(-19.65, -18.01),
                   sr(18.01, 19.65), sr(68.65, 70.35)):
        _steps(g, 1, x0, x1, front, base, 2 * rows, tread / 2, rise / 2, white)
        _rake_rail(g, 1, (x0 + x1) / 2, front, base, rows, tread, rise, white)

    g.group("北区蓝橙蓝分区座席与白栏杆")
    palette = ("#4E82B5", "#C97836", "#5D87B2", "#5D87B2", "#C97836", "#4E82B5")
    for (x0, x1), color in zip(seat_ranges, palette):
        _seating(g, 1, x0, x1, front, base, rows, tread, rise, color, 0.62)
        _level_rail(g, 1, x0 + 0.10, x1 - 0.10, front - 0.21, base, white)
    for x0, x1 in aisles:
        _rake_rail(g, 1, (x0 + x1) / 2, front, base, rows, tread, rise, white)
    for a, b in (sr(-70.35, -18.01), sr(18.01, 70.35)):
        _level_rail(g, 1, a, b, 62.62, top, white)

    g.group("北区米白主席台立面与砖边")
    _rect(g, -18.01, 18.01, 60.90, 65.98, 0.021, base, "#BBB9AC")
    _rect(g, -18.01, 18.01, 60.93, 65.96, base, 6.41, "#C8BEB0")
    _rect(g, -15.55, 15.55, 60.87, 61.02, 0.63, 5.98, "#DED5C0")
    for x0, x1 in ((-17.99, -15.55), (15.55, 17.99)):
        _rect(g, x0, x1, 60.81, 61.61, base, 6.27, brick)
    _rect(g, -17.99, 17.99, 60.79, 61.62, 5.98, 6.29, brick)
    _rect(g, -17.99, 17.99, 60.73, 62.93, 0.29, 0.80, "#DAD7CC")
    _steps(g, 1, -16.26, 16.26, 58.79, base, 4, 0.51, (0.80 - base) / 4, white)
    for x in (-9.54, 9.54):
        _rect(g, x - 0.88, x + 0.88, 60.788, 60.88, 0.80, 3.01, "#9B9C94")
        _rect(g, x - 0.76, x + 0.76, 60.759, 60.79, 0.80, 2.90, "#777E7C")
        _rect(g, x - 0.022, x + 0.022, 60.752, 60.76, 0.80, 2.88, "#5E6867")
    _north_crest(g, 60.79)

    g.group("北区中央平钢棚与出挑梁")
    _rect(g, -23.0, 23.0, 50.60, 66.20, 10.34, 10.54, "#D8D6CE")
    _rect(g, -22.85, 22.85, 50.75, 66.10, 10.26, 10.34, "#B8B5AC")
    _rect(g, -23.05, 23.05, 50.56, 50.72, 10.18, 10.58, "#F4F2EC")
    for side in (-1, 1):
        x0, x1 = sorted((side * 22.95, side * 23.05))
        _rect(g, x0, x1, 50.60, 66.10, 10.22, 10.56, "#ECEAE4")
    for x in (-20.0, -12.0, -4.0, 4.0, 12.0, 20.0):
        g.beam((x, 64.80, 3.30), (x, 64.80, 10.25), 0.14, "#687A80", n=8)
        g.beam((x, 64.80, 6.20), (x, 51.20, 10.24), 0.11, "#687A80", n=8)
        g.beam((x, 50.70, 10.24), (x, 65.80, 10.24), 0.08, "#687A80", n=6)

    # Background teaching/stair complex (local x[-46,32], y[66.3,74]) sits behind
    # the canopy rear edge and clears Maker Center and PED routes by metres.
    g.group("北区看台背景楼与红砖塔楼")
    _rect(g, -46.0, 32.0, 66.30, 74.00, 0.23, 24.20, "#CFCAC0")
    _rect(g, -46.0, 32.0, 66.30, 66.48, 0.23, 3.20, "#A95745")
    pilasters = [-44.0 + 5.0 * i for i in range(16)]
    for x in pilasters:
        _rect(g, x - 0.50, x + 0.50, 66.30, 66.52, 0.23, 24.50, "#A95745")
    for x in pilasters[:-1]:
        bx = x + 2.5
        for z in (3.9, 6.5, 9.1, 11.9, 14.5, 17.1, 19.7, 22.1):
            _rect(g, bx - 0.55, bx + 0.55, 66.30, 66.38, z, z + 1.80, "#3E545E")
    _rect(g, -46.0, 32.0, 66.30, 74.00, 24.20, 24.65, "#D8D4CA")
    _rect(g, -46.0, 32.0, 66.30, 74.00, 24.65, 24.80, "#4A4F50")

    _rect(g, -41.0, -28.0, 66.30, 74.00, 12.0, 28.00, "#A8503E")
    for z in (14.0, 16.6, 19.2, 21.8, 24.4):
        _rect(g, -39.6, -29.4, 66.30, 66.36, z, z + 0.45, "#D9D5C9")
    _rect(g, -41.0, -28.0, 66.30, 74.00, 28.00, 28.35, "#4A4F50")

    _rect(g, -28.0, -21.0, 66.30, 74.00, 10.0, 26.40, "#B9BAB4")
    for i in range(7):
        z = 12.0 + i * 2.1
        _rect(g, -27.8, -21.2, 66.30, 66.34, z, z + 0.28, "#E5E4DC")

    _rect(g, 14.0, 27.0, 66.30, 74.00, 12.0, 27.20, "#A8503E")
    for z in (14.0, 16.5, 19.0, 21.5, 24.0):
        _rect(g, 15.4, 25.6, 66.30, 66.36, z, z + 0.42, "#D9D5C9")
    _rect(g, 14.0, 27.0, 66.30, 74.00, 27.20, 27.55, "#4A4F50")
    # Sloped red-brick stair cheek block on the east shoulder (x 27..32, y 66.3..74).
    verts = [(27.0, 66.30, 10.0), (32.0, 66.30, 10.0),
             (32.0, 66.30, 18.0), (27.0, 66.30, 26.8),
             (27.0, 74.00, 10.0), (32.0, 74.00, 10.0),
             (32.0, 74.00, 18.0), (27.0, 74.00, 26.8)]
    g.mesh(verts, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                   (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "#A8503E")

    # Large school crest disc above canopy sightline (min local y == 66.30).
    g.beam((-7.0, 66.60, 17.8), (-7.0, 66.32, 17.8), 2.25, "#E5E1D5", n=32)
    g.beam((-7.0, 66.32, 17.8), (-7.0, 66.30, 17.8), 1.85, "#A95745", n=32)


def _south_open_stand(g):
    g.group("南区东侧露天看台")
    front, tread, rise = 55.20, 1.00, 0.43
    start, end = -43.0, 43.0
    rows = 11
    base = 0.15
    _rect(g, start - 4.0, end + 4.0, front - 1.15, 68.00, 0, base, "#A9AE9E")
    aisles = ((-23.4, -21.6), (-0.9, 0.9), (21.6, 23.4))
    rails = (start, *[edge for aisle in aisles for edge in aisle], end)
    for row in range(rows):
        y = front + row * tread
        z = base + row * rise
        for bay, (x0, x1) in enumerate(zip(rails[::2], rails[1::2])):
            _rect(g, x0, x1, y, y + tread, base, z + rise, "#B6B6A9")
            seat_z = z + rise
            seat_color = ("#3C7769" if bay in (0, 3) else
                          ("#B2563B" if row < 5 else "#A34B33"))
            _profile(g, x0 + 0.16, x1 - 0.16,
                     [(y + 0.35, seat_z + 0.10), (y + 0.67, seat_z + 0.10),
                      (y + 0.75, seat_z + 0.26), (y + 0.70, seat_z + 0.30),
                      (y + 0.60, seat_z + 0.15), (y + 0.35, seat_z + 0.15)],
                     1, seat_color)
            for x in (x0 + 0.40, (x0 + x1) / 2, x1 - 0.40):
                _rect(g, x - 0.05, x + 0.05, y + 0.51, y + 0.57, seat_z, seat_z + 0.12, "#773F31")
        for x0, x1 in aisles:
            _rect(g, x0, x1, y, y + tread / 2, base, z + rise / 2, "#AAB0A6")
            _rect(g, x0, x1, y + tread / 2, y + tread, base, z + rise - 0.006, "#AAB0A6")
    top, rear = base + rows * rise, front + rows * tread
    _rect(g, start, end, rear, 67.60, base, top, "#A8AC9E")
    for x0, x1 in zip(rails[::2], rails[1::2]):
        for y, z in ((front - 0.32, base), (67.30, top)):
            _level_rail(g, 1, x0 + 0.08, x1 - 0.08, y, z, "#DBDED6")
    for h in (0.22, 0.66, 0.81):
        g.beam((start + 0.08, 67.30, top + h), (end - 0.08, 67.30, top + h),
               0.022, "#DBDED6", n=6)
    for x0, x1 in aisles:
        x = (x0 + x1) / 2
        for step in (0, 2, 4, 6, 8, 10):
            y = front + step * tread
            z = base + step * rise
            g.beam((x, y, z), (x, y, z + 0.90), 0.031, STEEL, n=6)
        g.beam((x, front, base + 0.9), (x, rear, top + 0.9), 0.034, STEEL, n=6)

    g.group("南区东看台三座浅灰门楼")
    for cx in (-27.0, 0.0, 27.0):
        _rect(g, cx - 2.6, cx + 2.6, 63.80, 67.40, 4.40, 7.60, "#DDD8CC")
        _rect(g, cx - 1.05, cx + 1.05, 63.76, 63.84, 4.40, 6.55, "#434849")
        _rect(g, cx - 2.70, cx + 2.70, 63.76, 67.44, 7.60, 7.84, "#B9B7AF")


def build(g):
    """North ground. The grandstand opens toward the field and the south."""
    _precinct_base(g, south=False)
    _track(g)
    _apron(g, south=False)
    _event_aprons(g, south=False)
    _pitch(g)
    _goals(g)
    _jump(g, 1)
    _lighting(g)
    _north_stand(g)


def build_south(g):
    """South ground. The lower grandstand opens toward the field and the north."""
    _precinct_base(g, south=True)
    _track(g)
    _apron(g, south=True)
    _event_aprons(g, south=True)
    _pitch(g)
    _goals(g)
    _jump(g, -1)
    _lighting(g)
    _south_stand(g)
    _south_open_stand(g)


def build_north_small_pitch(g):
    """Standalone court insert. Place at the confirmed blue-court cell, with +X along its length."""
    length, width = NORTH_SMALL_PITCH_SIZE
    hx, hy = length / 2, width / 2
    surface, line = 0.085, 0.094
    g.group("北区小足球场蓝底红边")
    _rect(g, -hx - 2.05, hx + 2.05, -hy - 1.50, hy + 1.50,
          -0.010, surface - 0.004, "#A95F56")
    _paint(g, -hx - 0.18, hx + 0.18, -hy - 0.18, hy + 0.18, surface, "#555D9A")

    g.group("北区小足球场白线")
    for edge in (-hy, hy):
        _paint(g, -hx, hx, edge - 0.04, edge + 0.04, line)
    for edge in (-hx, 0, hx):
        _paint(g, edge - 0.04, edge + 0.04, -hy + 0.04, hy - 0.04, line)
    _arc(g, 0, 0, 2.5, 0, tau, 0.08, line + 0.002, 40)
    g.cyl((0, 0, line), 0.085, 0.009, WHITE, n=12)

    for sign, name in ((-1, "负向"), (1, "正向")):
        g.group("北区小足球场白线")
        end = sign * hx
        # Compact boxes leave wide clearance between the marks and the touchlines.
        inner = end - sign * 3.5
        x0, x1 = sorted((inner, end - sign * 0.04))
        for y in (-4.25, 4.25):
            _paint(g, x0, x1, y - 0.04, y + 0.04, line)
        _paint(g, inner - 0.04, inner + 0.04, -4.21, 4.21, line)
        g.cyl((end - sign * 4.75, 0, line), 0.085, 0.009, WHITE, n=12)

        g.group("北区小足球场球门 · " + name)
        for y in (-1.50, 1.50):
            g.beam((end, y, surface), (end, y, 2.08), 0.044, WHITE, n=8)
            g.beam((end, y, 2.08), (end + sign * 0.43, y, 2.08), 0.033, WHITE, n=6)
            g.beam((end + sign * 0.43, y, 2.08),
                   (end + sign * 1.18, y, surface), 0.033, WHITE, n=6)
            g.beam((end + sign * 1.18, y, surface), (end, y, surface), 0.032, WHITE, n=6)
        for x, z in ((end, 2.08), (end + sign * 0.43, 2.08), (end + sign * 1.18, surface)):
            g.beam((x, -1.50, z), (x, 1.50, z), 0.039, WHITE, n=6)
        net = "#C7CED1"
        for y in (-1.2, -0.9, -0.6, -0.3, 0, 0.3, 0.6, 0.9, 1.2):
            g.beam((end + sign * 0.04, y, 2.075), (end + sign * 0.43, y, 2.075), 0.009, net, n=4)
            g.beam((end + sign * 0.43, y, 2.075), (end + sign * 1.18, y, surface), 0.009, net, n=4)
        for i in range(1, 7):
            t = i / 7
            x = end + sign * (0.43 + 0.75 * t)
            z = 2.08 + (surface - 2.08) * t
            g.beam((x, -1.50, z), (x, 1.50, z), 0.009, net, n=4)
            for y in (-1.50, 1.50):
                g.beam((end + sign * 0.035, y, z), (x, y, z), 0.009, net, n=4)


def build_north_wind_court(g):
    """Build the north wind court, including the two playable interior courts."""
    from windcourt import build

    build(g)
