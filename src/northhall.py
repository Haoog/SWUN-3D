"""北区露天羽毛球/排球球场群 south-west of the north wind court (D1).

Satellite z19 confirms the former L-shaped hall footprint is an open-air
light-blue court cluster plus a ground-level teal triangular playing area.
No roof, skylights or enclosing walls: open mesh fencing and light poles only.
OUTLINE and court coordinates are world coordinates; ``_Local`` re-centres
them on CENTER.
"""

from math import atan2, hypot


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

FLOOR_Z = 0.22
FENCE_HEIGHT = 3.6
LAMP_HEIGHT = 8.0

FLOOR = "#8FB5D2"
STEEL_DARK = "#3F5E63"
FENCE_POST = "#36584D"
FENCE_RAIL = "#56766B"
FENCE_WIRE = "#7A968D"
POLE = "#D6DCD8"
LAMP = "#F4F1DE"
TEAL = "#3FB4A0"
VOLLEY_APRON = "#76A5CC"
VOLLEY_COURT = "#4688C0"
BADMINTON_APRON = "#7FADD0"
BADMINTON_COURT = "#5494C8"
LINE = "#EDF4F8"
NET = "#E1EAF0"

GROUPS = ("露天球场地面划线与球网", "周边围网与灯杆")

SKYLIGHT_POSITIONS = ()
SKYLIGHT_COUNT = 0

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

LAMP_POSITIONS = ((-14.5, 270.0), (14.0, 270.0), (44.0, 270.0), (83.5, 270.0),
                  (-14.0, 331.0), (36.0, 300.0), (82.0, 343.0), (61.0, 344.5))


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
        assert _inside(x, y, margin), f"{label} 越出露天球场轮廓: ({x:.2f}, {y:.2f})"


def _corners(cx, cy, w, d):
    return [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2),
            (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]


_assert_inside(TEAL_POLYGON, 0.5, "青色三角场地")
for _cx, _cy in VOLLEYBALL:
    _assert_inside(_corners(_cx, _cy, 13.2, 22.0), 0.5, "排球场")
for _cx, _cy in BADMINTON:
    _assert_inside(_corners(_cx, _cy, *BADMINTON_APRON_SIZE), 0.5, "羽毛球场")
for _lx, _ly in LAMP_POSITIONS:
    assert _inside(_lx, _ly, 1.0), f"灯杆越界: ({_lx}, {_ly})"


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


def _volleyball(g, cx, cy):
    _rect(g, cx, cy, 13.2, 22.0, FLOOR_Z, 0.245, VOLLEY_APRON)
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
    _rect(g, cx, cy, aw, ad, FLOOR_Z, 0.245, BADMINTON_APRON)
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


def _inset_edges(inset=0.55, trim=0.45):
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


def _fence_run(g, a, b, angle, skip=None):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    if length < 0.5:
        return
    panels = max(1, round(length / 4.0))
    step = length / panels
    for i in range(panels):
        t0, t1 = i / panels, (i + 1) / panels
        tm = (t0 + t1) / 2
        mx, my = a[0] + dx * tm, a[1] + dy * tm
        if skip and hypot(mx - skip[0], my - skip[1]) < skip[2]:
            continue
        seg_len = step - 0.08
        cx, cy = a[0] + dx * (t0 + t1) / 2, a[1] + dy * (t0 + t1) / 2
        px, py = a[0] + dx * t0, a[1] + dy * t0
        g.box((px, py, FLOOR_Z + FENCE_HEIGHT / 2),
              (0.14, 0.14, FENCE_HEIGHT), FENCE_POST, angle)
        for z in (FLOOR_Z + 0.55, FLOOR_Z + FENCE_HEIGHT * 0.55,
                  FLOOR_Z + FENCE_HEIGHT - 0.08):
            g.box((cx, cy, z), (seg_len, 0.065, 0.065), FENCE_RAIL, angle)
        wires = max(1, int(seg_len / 1.5))
        for k in range(1, wires):
            wt = (i + k / wires) / panels
            wx, wy = a[0] + dx * wt, a[1] + dy * wt
            g.box((wx, wy, FLOOR_Z + FENCE_HEIGHT * 0.52),
                  (0.024, 0.024, FENCE_HEIGHT - 0.25), FENCE_WIRE, angle)


def _perimeter(g):
    for a, b, _length, angle in _inset_edges():
        skip = (88.5, 332.0, 4.0) if abs(a[0] - b[0]) < 0.5 and a[0] > 80 else None
        _fence_run(g, a, b, angle, skip=skip)


def _lamp(g, x, y):
    g.box((x, y, FLOOR_Z + LAMP_HEIGHT / 2), (0.2, 0.2, LAMP_HEIGHT), POLE)
    g.box((x, y, FLOOR_Z + LAMP_HEIGHT), (1.8, 0.14, 0.14), POLE)
    for dx in (-0.7, 0.7):
        g.box((x + dx, y, FLOOR_Z + LAMP_HEIGHT - 0.14), (0.5, 0.38, 0.18), LAMP)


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
    g.group("露天球场地面划线与球网")
    g.poly(OUTLINE, -0.02, FLOOR_Z, FLOOR)
    g.poly(list(TEAL_POLYGON), FLOOR_Z + 0.005, FLOOR_Z + 0.03, TEAL)
    for cx, cy in VOLLEYBALL:
        _volleyball(g, cx, cy)
    for cx, cy in BADMINTON:
        _badminton(g, cx, cy)

    g.group("周边围网与灯杆")
    _perimeter(g)
    for lx, ly in LAMP_POSITIONS:
        _lamp(g, lx, ly)
