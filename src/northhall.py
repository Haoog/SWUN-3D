"""Covered volleyball and badminton hall south-west of the north wind court.

Surveyed outline from Esri: a sloping west wing plus an east block with a
small clipped top corner, separated by a longitudinal roof seam. 19 white-
framed grey skylights (4 in the west wing, 3x5 in the east wing) and one teal
glazed triangle follow the satellite layout. OUTLINE and feature coordinates
are world coordinates; ``_Local`` re-centres them on CENTER.
"""

from math import atan2, cos, hypot, sin


OUTLINE = ((-17.5, 266.0), (88.5, 266.0), (88.5, 349.0), (63.0, 349.0),
           (44.0, 334.0), (42.0, 305.0), (-17.5, 338.0))
# Exact convex decomposition used by check_site (union == OUTLINE, no overlap).
CONVEX_PARTS = (
    ((-17.5, 266.0), (42.0, 266.0), (42.0, 305.0), (-17.5, 338.0)),
    ((42.0, 266.0), (88.5, 266.0), (88.5, 349.0), (63.0, 349.0),
     (44.0, 334.0), (42.0, 305.0)),
)
CENTER = (35.5, 307.5)
WIDTH = 106.0
DEPTH = 83.0
ANGLE = 0.0

ROOF_Z = 9.10
EAVE_Z = 8.45
ROOF_BLUE = "#8CA5B3"
ROOF_RIB = "#6A8189"
ROOF_FASCIA = "#E3EBEF"
FLOOR = "#AEB8B3"
PLINTH = "#B7B3A8"
STEEL = "#DDE3E3"
STEEL_DARK = "#8B9AA2"
FENCE_POST = "#4C625F"
FENCE_RAIL = "#5D7470"
FENCE_WIRE = "#6D8580"
SKYLIGHT = "#6A747B"
SKYLIGHT_FRAME = "#DCE5EA"
SKYLIGHT_MULLION = "#C9D3D3"
TEAL = "#3FB4A0"
TEAL_FRAME = "#DDE8E5"
VOLLEY_APRON = "#B87358"
VOLLEY_COURT = "#4E8290"
BADMINTON_APRON = "#356C5A"
BADMINTON_COURT = "#42826B"
LINE = "#E4EBE4"
NET = "#D8DEDB"

GROUPS = ("场馆基座与内部场地", "蓝灰金属屋面与檐口",
          "成排矩形采光窗与青色采光区", "白色钢柱、围网与低墙")

# West wing: 4 skylights (8x18). East block: 3 columns x 5 rows (6.5x11).
# Column x=(59, 69.5, 80) keeps the (336±5.5) top-left corners inside the
# (63,349)-(44,334) diagonal with >1 m margin (x=54 would cross the diagonal).
WEST_SKYLIGHTS = tuple((x, 284.0, 8.0, 18.0) for x in (-6.0, 8.5, 23.0, 36.5))
EAST_COLUMNS = (59.0, 69.5, 80.0)
EAST_ROWS = (276.0, 291.0, 306.0, 321.0, 336.0)
EAST_SKYLIGHTS = tuple((x, y, 6.5, 11.0) for x in EAST_COLUMNS for y in EAST_ROWS)
SKYLIGHT_POSITIONS = tuple((x, y, w, d, 0.0) for x, y, w, d in
                           WEST_SKYLIGHTS + EAST_SKYLIGHTS)
SKYLIGHT_COUNT = len(SKYLIGHT_POSITIONS)

TEAL_POLYGON = ((-15.0, 305.0), (22.0, 304.5), (-15.0, 327.0))

VOLLEYBALL = tuple((x, 278.0) for x in (-8.0, 8.0, 24.0, 40.0))
BADMINTON = tuple(
    [(52.0, 296.8), (66.5, 296.8),
     (52.0, 310.0), (66.5, 310.0),
     (52.0, 323.2), (66.5, 323.2),
     (66.5, 336.2),
     (-8.0, 309.5), (7.0, 309.5), (-8.0, 320.0)]
)
BADMINTON_APRON_SIZE = (14.4, 6.9)
BADMINTON_COURT_SIZE = (13.4, 6.1)


def _inside(x, y, margin=1.0):
    """True when the point is inside OUTLINE and at least ``margin`` from it."""
    count = len(OUTLINE)
    inside = False
    for i in range(count):
        (ax, ay), (bx, by) = OUTLINE[i], OUTLINE[(i + 1) % count]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    if not inside:
        return False
    for i in range(count):
        (ax, ay), (bx, by) = OUTLINE[i], OUTLINE[(i + 1) % count]
        dx, dy = bx - ax, by - ay
        span = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / span))
        if hypot(x - (ax + t * dx), y - (ay + t * dy)) < margin:
            return False
    return True


def _assert_inside(points, margin, label):
    for x, y in points:
        assert _inside(x, y, margin), f"{label} 越出场馆轮廓: ({x:.2f}, {y:.2f})"


def _corners(cx, cy, w, d):
    return [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2),
            (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]


def _x_spans(y, margin=0.6):
    """Interior x intervals of OUTLINE along the scan line at height y."""
    cuts = []
    count = len(OUTLINE)
    for i in range(count):
        (ax, ay), (bx, by) = OUTLINE[i], OUTLINE[(i + 1) % count]
        if (ay > y) != (by > y):
            cuts.append(ax + (bx - ax) * (y - ay) / (by - ay))
    cuts.sort()
    return [(a + margin, b - margin) for a, b in zip(cuts[::2], cuts[1::2])
            if b - a > 2 * margin + 0.5]


# Every skylight, the teal bay and every court must stay inside the outline.
for _cx, _cy, _w, _d, _angle in SKYLIGHT_POSITIONS:
    _assert_inside(_corners(_cx, _cy, _w, _d), 1.0, "采光窗")
_assert_inside(TEAL_POLYGON, 1.0, "青色采光区")
for _cx, _cy in VOLLEYBALL:
    _assert_inside(_corners(_cx, _cy, 13.2, 22.0), 0.5, "排球场")
for _cx, _cy in BADMINTON:
    _assert_inside(_corners(_cx, _cy, *BADMINTON_APRON_SIZE), 0.5, "羽毛球场")


def _rect(g, cx, cy, w, d, z0, z1, color):
    g.poly([(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2),
            (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)], z0, z1, color)


def _line(g, x0, x1, y0, y1, z, color=LINE, thick=0.075):
    if x1 - x0 >= y1 - y0:
        _rect(g, (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, thick), thick, z, z + 0.010, color)
    else:
        _rect(g, (x0 + x1) / 2, (y0 + y1) / 2, thick, max(y1 - y0, thick), z, z + 0.010, color)


def _frame_rect(g, cx, cy, w, d, z, color=LINE, thick=0.08):
    _line(g, cx - w / 2, cx + w / 2, cy - d / 2, cy - d / 2, z, color, thick)
    _line(g, cx - w / 2, cx + w / 2, cy + d / 2, cy + d / 2, z, color, thick)
    _line(g, cx - w / 2, cx - w / 2, cy - d / 2, cy + d / 2, z, color, thick)
    _line(g, cx + w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z, color, thick)


def _skylight(g, cx, cy, w, d, z):
    _rect(g, cx, cy, w, d, z, z + 0.045, SKYLIGHT)
    fz = z + 0.075
    for dy in (-d / 2, d / 2):
        g.box((cx, cy + dy, fz), (w + 0.28, 0.22, 0.075), SKYLIGHT_FRAME)
    for dx in (-w / 2, w / 2):
        g.box((cx + dx, cy, fz), (0.22, d + 0.28, 0.075), SKYLIGHT_FRAME)
    for dx in (-w / 6, w / 6):
        g.box((cx + dx, cy, z + 0.085), (0.085, d, 0.03), SKYLIGHT_MULLION)
    g.box((cx, cy, z + 0.085), (w, 0.085, 0.03), SKYLIGHT_MULLION)


def _volleyball(g, cx, cy):
    _rect(g, cx, cy, 13.2, 22.0, 0.22, 0.245, VOLLEY_APRON)
    _rect(g, cx, cy, 9.0, 18.0, 0.245, 0.262, VOLLEY_COURT)
    z = 0.268
    _frame_rect(g, cx, cy, 9.0, 18.0, z)
    _line(g, cx - 4.5, cx + 4.5, cy, cy, z)
    for dy in (-3.0, 3.0):
        _line(g, cx - 4.5, cx + 4.5, cy + dy, cy + dy, z)
    for dx in (-4.75, 4.75):
        g.beam((cx + dx, cy, 0.26), (cx + dx, cy, 2.45), 0.055, STEEL_DARK, n=6)
    g.box((cx, cy, 2.27), (9.3, 0.045, 0.82), NET)
    g.box((cx, cy, 2.70), (9.3, 0.08, 0.075), "#F0F2EF")


def _badminton(g, cx, cy):
    aw, ad = BADMINTON_APRON_SIZE
    cw, cd = BADMINTON_COURT_SIZE
    _rect(g, cx, cy, aw, ad, 0.22, 0.245, BADMINTON_APRON)
    _rect(g, cx, cy, cw, cd, 0.245, 0.262, BADMINTON_COURT)
    z = 0.268
    for dx in (-cw / 2, cw / 2):
        _line(g, cx + dx, cx + dx, cy - cd / 2, cy + cd / 2, z, thick=0.065)
    for dy in (-cd / 2, cd / 2):
        _line(g, cx - cw / 2, cx + cw / 2, cy + dy, cy + dy, z, thick=0.065)
    for dy in (-2.59, 2.59):
        _line(g, cx - cw / 2, cx + cw / 2, cy + dy, cy + dy, z, thick=0.06)
    for dx in (-1.98, 1.98):
        _line(g, cx + dx, cx + dx, cy - cd / 2, cy + cd / 2, z, thick=0.06)
    for dx in (-5.94, 5.94):
        _line(g, cx + dx, cx + dx, cy - cd / 2, cy + cd / 2, z, thick=0.06)
    _line(g, cx - 1.98, cx + 1.98, cy, cy, z, thick=0.06)
    for dx in (-1.98, 1.98):
        g.beam((cx + dx, cy, 0.26), (cx + dx, cy, 1.78), 0.045, STEEL_DARK, n=6)
    g.box((cx, cy, 1.66), (3.96, 0.045, 0.75), NET)
    g.box((cx, cy, 2.04), (4.26, 0.075, 0.065), "#F0F2EF")


def _inset_edges(inset=0.35, trim=0.45):
    """Outline edges moved inside the footprint so nothing leaves OUTLINE."""
    count = len(OUTLINE)
    for i in range(count):
        (ax, ay), (bx, by) = OUTLINE[i], OUTLINE[(i + 1) % count]
        dx, dy = bx - ax, by - ay
        length = hypot(dx, dy)
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux
        a = (ax + nx * inset + ux * trim, ay + ny * inset + uy * trim)
        b = (bx + nx * inset - ux * trim, by + ny * inset - uy * trim)
        yield a, b, length - 2 * trim, atan2(dy, dx)


def _perimeter(g):
    for a, b, length, angle in _inset_edges():
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        g.box((mx, my, 0.70), (length, 0.32, 1.06), PLINTH, angle)
        for z in (1.42, 2.74, 4.06):
            g.box((mx, my, z), (length, 0.075, 0.09), FENCE_RAIL, angle)
        panels = max(2, round(length / 8.4))
        for i in range(panels):
            t = (i + 0.5) / panels
            g.box((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 4.55),
                  (0.34, 0.34, 8.2), STEEL, angle)
        mesh_panels = max(2, round(length / 2.6))
        for i in range(mesh_panels + 1):
            t = i / mesh_panels
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            g.beam((x, y, 1.24), (x, y, 4.12), 0.045, FENCE_POST, n=6)
        wires = int(length / 0.62)
        for i in range(1, wires):
            t = i / wires
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            g.beam((x, y, 1.44), (x, y, 4.04), 0.018, FENCE_WIRE, n=4)


class _Local:
    """Emit absolute surveyed coordinates relative to the component origin."""

    def __init__(self, g):
        self._g = g

    def __getattr__(self, name):
        return getattr(self._g, name)

    def poly(self, pts, low, high, color):
        self._g.poly([(x - CENTER[0], y - CENTER[1]) for x, y in pts], low, high, color)

    def box(self, center, size, color, angle=0):
        self._g.box((center[0] - CENTER[0], center[1] - CENTER[1], center[2]), size, color, angle)

    def beam(self, p1, p2, radius, color, n=8):
        self._g.beam((p1[0] - CENTER[0], p1[1] - CENTER[1], p1[2]),
                     (p2[0] - CENTER[0], p2[1] - CENTER[1], p2[2]), radius, color, n)


def build(g):
    g = _Local(g)
    g.group("场馆基座与内部场地")
    g.poly(OUTLINE, -0.02, 0.22, FLOOR)
    for cx, cy in VOLLEYBALL:
        _volleyball(g, cx, cy)
    for cx, cy in BADMINTON:
        _badminton(g, cx, cy)

    g.group("蓝灰金属屋面与檐口")
    g.poly(OUTLINE, ROOF_Z - 0.30, ROOF_Z, ROOF_BLUE)
    for y in (271.0, 298.0, 315.0, 332.0, 344.0):
        for x0, x1 in _x_spans(y):
            g.box(((x0 + x1) / 2, y, ROOF_Z + 0.020), (x1 - x0, 0.16, 0.040), ROOF_RIB)
    g.box((42.0, 285.5, ROOF_Z + 0.016), (0.28, 37.0, 0.032), ROOF_RIB)
    count = len(OUTLINE)
    for i in range(count):
        (ax, ay), (bx, by) = OUTLINE[i], OUTLINE[(i + 1) % count]
        dx, dy = bx - ax, by - ay
        length = hypot(dx, dy)
        g.box(((ax + bx) / 2 - 0.18 * dy / length, (ay + by) / 2 + 0.18 * dx / length,
               ROOF_Z - 0.17), (length, 0.36, 0.52), ROOF_FASCIA, atan2(dy, dx))

    g.group("成排矩形采光窗与青色采光区")
    for cx, cy, w, d in WEST_SKYLIGHTS + EAST_SKYLIGHTS:
        _skylight(g, cx, cy, w, d, ROOF_Z + 0.03)
    teal = list(TEAL_POLYGON)
    g.poly(teal, ROOF_Z + 0.05, ROOF_Z + 0.095, TEAL)
    for i, a in enumerate(teal):
        b = teal[(i + 1) % len(teal)]
        g.beam((a[0], a[1], ROOF_Z + 0.12), (b[0], b[1], ROOF_Z + 0.12),
               0.085, TEAL_FRAME, n=6)
    for t in (0.34, 0.68):
        a = (teal[0][0] + (teal[2][0] - teal[0][0]) * t,
             teal[0][1] + (teal[2][1] - teal[0][1]) * t)
        b = (teal[1][0] + (teal[2][0] - teal[1][0]) * t,
             teal[1][1] + (teal[2][1] - teal[1][1]) * t)
        g.beam((a[0], a[1], ROOF_Z + 0.125), (b[0], b[1], ROOF_Z + 0.125),
               0.055, TEAL_FRAME, n=6)

    g.group("白色钢柱、围网与低墙")
    _perimeter(g)
