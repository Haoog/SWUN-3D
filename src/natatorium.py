"""Exterior of the indoor sports centre at the west edge of the north campus.

The 2025 overhead shows an offset silver hall, two unequal flat ends and a
low wing against the courts. Elevations are inferred. G applies site placement.
"""

from math import hypot

from geo import sidefaces


REFERENCE_SIZE = (72.0, 70.0)
ROOF_HEIGHT = 14.08
_EAVE = 11.0
_ROOF_THICKNESS = 0.38
_HALL = (-22.0, 26.8, -8.0, 35.0)
_SOUTH_END = (-36.0, -21.7, -7.8, 34.6)
_NORTH_END = (26.5, 35.5, -11.7, 23.8)
_WING = ((-36.0, -7.6), (-11.1, -34.9), (34.7, -12.0),
         (34.9, -7.35), (-36.0, -7.35))
_PAVING = ((-38.6, -8.0), (-11.7, -38.0), (36.9, -14.4), (38.4, -9.5),
           (38.4, 25.8), (30.0, 25.8), (29.0, 36.5), (-34.8, 36.5),
           (-38.6, 32.6))

_WALL = "#C8BFB1"
_BASE = "#9F988B"
_SILVER = "#9B9B8C"
_EDGE = "#AEB5B7"
_COPING = "#D4C9BC"
_TERRACE = "#BFB9AB"
_FRAME = "#6B7373"
_GLASS = "#4A626C"
_SKYLIGHT = "#52686A"


def _rectangle(extents):
    x0, x1, y0, y1 = extents
    return ((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def _roof_profile(left, right, steps=16):
    peak = ROOF_HEIGHT - _ROOF_THICKNESS
    return [(left + (right - left) * i / steps,
             _EAVE + (peak - _EAVE) * (1 - (2 * i / steps - 1) ** 2))
            for i in range(steps + 1)]


def _edge_band(start, end, t0, t1, near, far):
    ax, ay = start
    dx, dy = end[0] - ax, end[1] - ay
    length = hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    return [(ax + dx * t + nx * offset, ay + dy * t + ny * offset)
            for t, offset in ((t0, near), (t1, near), (t1, far), (t0, far))]


def build(g, w, d):
    """Build the static shell at G's local origin, with +X along the hall."""
    sx, sy = w / REFERENCE_SIZE[0], d / REFERENCE_SIZE[1]

    def poly(points, low, high, color):
        g.poly([(x * sx, y * sy) for x, y in points], low, high, color)

    def box(extents, low, high, color):
        poly(_rectangle(extents), low, high, color)

    def profile_solid(x0, x1, profile, color):
        vertices = [(x * sx, y * sy, z) for x in (x0, x1) for y, z in profile]
        g.mesh(vertices, sidefaces(len(profile)), color)

    x0, x1, y0, y1 = _HALL
    g.group("折角铺地")
    poly(_PAVING, -0.035, 0.045, "#A9786C")

    g.group("主馆与山墙")
    box((x0 + 0.34, x1 - 0.34, y0 + 0.31, y1 - 0.31), 0.04, 0.68, _BASE)
    # The closed gable follows the same arch as the eave above it.
    wall_y0, wall_y1 = y0 + 0.29, y1 - 0.29
    wall_top = [(y, z - 0.07) for y, z in _roof_profile(y0, y1)
                if wall_y0 < y < wall_y1]
    profile_solid(x0 + 0.34, x1 - 0.34,
                  [(wall_y0, 0.68), (wall_y1, 0.68), (wall_y1, _EAVE - 0.02),
                   *reversed(wall_top), (wall_y0, _EAVE - 0.02)], _WALL)

    g.group("银灰浅拱屋面")
    arch = _roof_profile(y0, y1)
    profile_solid(x0, x1, arch + [(y, z + _ROOF_THICKNESS) for y, z in reversed(arch)],
                  _SILVER)
    # The court-side quarter reads as a lighter strip in the overhead images.
    court_slope = arch[:5]
    profile_solid(x0 + 0.12, x1 - 0.12,
                  [(y, z + _ROOF_THICKNESS - 0.015) for y, z in court_slope]
                  + [(y, z + _ROOF_THICKNESS + 0.028) for y, z in reversed(court_slope)],
                  "#D8DADB")
    for edge, slope in ((y0, 1), (y1, -1)):
        ya, yb = sorted((edge + slope * 0.02, edge + slope * 0.17))
        box((x0 + 0.03, x1 - 0.03, ya, yb), _EAVE - 0.11, _EAVE + 0.12, _EDGE)

    g.group("南端矮体与浅色屋面")
    box(_SOUTH_END, 0.045, 6.15, "#B6A89D")
    box(_SOUTH_END, 6.15, 6.55, "#C8AEA4")
    box((-35.75, -22.02, 33.75, 34.4), 6.55, 6.92, "#A4968B")

    g.group("北端退台")
    box(_NORTH_END, 0.045, 7.29, "#B1A699")
    box(_NORTH_END, 7.29, 7.58, "#A7A298")
    box((34.97, 35.5, -11.7, 23.8), 7.58, 8.01, _COPING)
    box((26.8, 34.97, 23.19, 23.8), 7.58, 8.01, _COPING)
    box((28.21, 32.61, -6.5, 20.5), 7.58, 7.68, "#929088")

    g.group("山墙高窗")
    # The activity photograph shows a high horizontal row of framed panes.
    band_y0, band_y1 = -4.05, 28.65
    box((x1 - 0.37, x1 - 0.255, band_y0, band_y1), 8.19, 9.78, _FRAME)
    pitch = (band_y1 - band_y0) / 16
    for i in range(16):
        y = band_y0 + i * pitch
        box((x1 - 0.255, x1 - 0.224, y + 0.08, y + pitch - 0.08), 8.28, 9.69, _GLASS)
    g.group("主馆侧面 · 深色玻璃采光带")
    box((x1 + .015, x1 + .075, -1.4, 24.8), 2.05, 4.85, _SKYLIGHT)
    for y in (-.2, 4.3, 8.8, 13.3, 17.8, 22.3):
        box((x1 + .075, x1 + .12, y - 1.52, y - 1.38), 2.18, 4.96, _FRAME)

    g.group("临场折角低翼")
    # Recess a short length of the lower wall under the pale forecourt strip.
    start, end = _WING[1:3]
    opening = _edge_band(start, end, 0.38, 0.72, 0, 0.97)
    low_wing = (_WING[0], start, opening[0], opening[3], opening[2], opening[1],
                *_WING[2:])
    poly(low_wing, 0.045, 3.10, "#B3A798")
    poly(_WING, 3.10, 5.92, "#B9AFA0")
    poly(_WING, 5.92, 6.22, _TERRACE)
    for a, b in zip(_WING[:2], _WING[1:3]):
        poly(_edge_band(a, b, 0, 1, 0, 0.28), 6.22, 6.58, _COPING)

    g.group("临场入口与挑檐")
    poly(_edge_band(start, end, 0.38, 0.72, -1.68, 0.98), 3.10, 3.42, "#D5C3AD")
    poly(_edge_band(start, end, 0.38, 0.72, -1.97, 0.97), 0.045, 0.12, "#C8BBA9")
    poly(_edge_band(start, end, 0.38, 0.72, 0.87, 0.98), 0.12, 3.06, _FRAME)
    for i in range(7):
        t = 0.38 + 0.34 * i / 7
        poly(_edge_band(start, end, t + 0.0017, t + 0.34 / 7 - 0.0017, 0.84, 0.87),
             0.18, 3.00, _GLASS)

    g.group("低翼深色采光顶")
    # The grid lies on a shallow rise where the low wing meets the high hall.
    glazing = ((-13.7, -7.68), (-9.8, -15.75), (-4.15, -17.1),
               (2.5, -16.35), (6.15, -14.35), (7.6, -7.68))

    def glass_height(y):
        return 7.56 + (y + 7.68) * 0.105

    n = len(glazing)
    glass_base = [(x * sx, y * sy, 6.19) for x, y in glazing]
    glass_top = [(x * sx, y * sy, glass_height(y)) for x, y in glazing]
    g.mesh(glass_base + glass_top, sidefaces(n), _SKYLIGHT)
    for x, tip in ((-9.6, -15.74), (-5.4, -16.76), (-1.0, -16.72), (3.45, -15.81)):
        g.beam((x * sx, -7.68 * sy, glass_height(-7.68) + 0.032),
               (x * sx, tip * sy, glass_height(tip) + 0.032), 0.045, _FRAME, n=4)
