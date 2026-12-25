"""Covered volleyball and badminton halls south-west of the north wind court.

Current overhead imagery and the Amap campus labels place a large L-shaped
pale-blue metal canopy between the wind court and the ten outdoor basketball
courts: the west wing is 北区排球场 and the long east wing is 北区羽毛球场.
Rows of rectangular skylights and a teal translucent bay break up the roof.
The older open-air tennis and mini-football layout from early panoramas was
replaced by this canopy and is no longer exported.
"""

from math import atan2, cos, hypot, sin


OUTLINE = ((-29.0, 344.0), (29.5, 306.0), (57.0, 355.5), (82.0, 355.5),
           (83.0, 268.0), (31.0, 268.0), (-29.0, 272.0))
CENTER = (27.0, 312.0)
WIDTH = 112.0
DEPTH = 88.0

ROOF_Z = 9.10
EAVE_Z = 8.45
ROOF_BLUE = "#7C9DBB"
ROOF_RIB = "#6A8AA8"
ROOF_FASCIA = "#D6DEE1"
FLOOR = "#AEB8B3"
PLINTH = "#B7B3A8"
STEEL = "#DDE3E3"
STEEL_DARK = "#8B9AA2"
FENCE_POST = "#4C625F"
FENCE_RAIL = "#5D7470"
FENCE_WIRE = "#6D8580"
SKYLIGHT = "#B5A58B"
SKYLIGHT_FRAME = "#566773"
SKYLIGHT_MULLION = "#C9D3D3"
TEAL = "#4B9B94"
TEAL_FRAME = "#DDE8E5"
VOLLEY_APRON = "#B87358"
VOLLEY_COURT = "#4E8290"
BADMINTON_APRON = "#356C5A"
BADMINTON_COURT = "#42826B"
LINE = "#E4EBE4"
NET = "#D8DEDB"

# Wing axes digitised from the 19-level overhead: the east wing is a long
# parallelogram running north-north-east, the west wing opens to the west.
_F = (31.0, 268.0)
_C = (57.0, 355.5)
_U_LEN = hypot(_C[0] - _F[0], _C[1] - _F[1])
_UX = (_C[0] - _F[0]) / _U_LEN
_UY = (_C[1] - _F[1]) / _U_LEN
_VX, _VY = _UY, -_UX
_THETA = atan2(_UY, _UX)


def _wing(u, v):
    return (_F[0] + u * _UX + v * _VX, _F[1] + u * _UY + v * _VY)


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


def _skylight_rotated(g, u0, v0, along_u, along_v, z):
    cx, cy = _wing(u0, v0)
    corners = [
        _wing(u0 - along_u / 2, v0 - along_v / 2),
        _wing(u0 + along_u / 2, v0 - along_v / 2),
        _wing(u0 + along_u / 2, v0 + along_v / 2),
        _wing(u0 - along_u / 2, v0 + along_v / 2),
    ]
    g.poly(corners, z, z + 0.045, SKYLIGHT)
    frame_z = z + 0.075
    for sign in (-1, 1):
        a = _wing(u0, v0 + sign * along_v / 2)
        g.box((a[0], a[1], frame_z), (along_u + 0.28, 0.22, 0.075), SKYLIGHT_FRAME, _THETA)
        b = _wing(u0 + sign * along_u / 2, v0)
        g.box((b[0], b[1], frame_z), (along_v + 0.28, 0.22, 0.075), SKYLIGHT_FRAME, _THETA + 1.5707963)
    for split in (-along_v / 6, along_v / 6):
        a = _wing(u0, v0 + split)
        g.box((a[0], a[1], z + 0.085), (along_u, 0.085, 0.03), SKYLIGHT_MULLION, _THETA)
    a = _wing(u0, v0)
    g.box((a[0], a[1], z + 0.085), (along_v, 0.085, 0.03), SKYLIGHT_MULLION, _THETA + 1.5707963)


def _wline(g, u0, v0, du, dv, z, color=LINE, thick=0.075):
    if du >= dv:
        _wrect(g, u0, v0, max(du, thick), thick, z, z + 0.010, color)
    else:
        _wrect(g, u0, v0, thick, max(dv, thick), z, z + 0.010, color)


def _wrect(g, u0, v0, du, dv, z0, z1, color):
    g.poly([_wing(u0 - du / 2, v0 - dv / 2), _wing(u0 + du / 2, v0 - dv / 2),
            _wing(u0 + du / 2, v0 + dv / 2), _wing(u0 - du / 2, v0 + dv / 2)],
           z0, z1, color)


def _skylight_axis(g, cx, cy, w, d, z):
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
    y = cy
    _rect(g, cx, y, 13.2, 22.0, 0.22, 0.245, VOLLEY_APRON)
    _rect(g, cx, y, 9.0, 18.0, 0.245, 0.262, VOLLEY_COURT)
    z = 0.268
    _frame_rect(g, cx, y, 9.0, 18.0, z)
    _line(g, cx - 4.5, cx + 4.5, y, y, z)
    for dy in (-3.0, 3.0):
        _line(g, cx - 4.5, cx + 4.5, y + dy, y + dy, z)
    for dx in (-4.75, 4.75):
        g.beam((cx + dx, y, 0.26), (cx + dx, y, 2.45), 0.055, STEEL_DARK, n=6)
    g.box((cx, y, 2.27), (9.3, 0.045, 0.82), NET)
    g.box((cx, y, 2.70), (9.3, 0.08, 0.075), "#F0F2EF")


def _badminton(g, u0, v0):
    _wrect(g, u0, v0, 14.8, 7.0, 0.22, 0.245, BADMINTON_APRON)
    _wrect(g, u0, v0, 13.4, 6.1, 0.245, 0.262, BADMINTON_COURT)
    z = 0.268
    for du in (-6.7, 6.7):
        _wline(g, u0 + du, v0, 0.0, 6.1, z, thick=0.065)
    for dv in (-3.05, 3.05):
        _wline(g, u0, v0 + dv, 13.4, 0.0, z, thick=0.065)
    for dv in (-2.59, 2.59):
        _wline(g, u0, v0 + dv, 13.4, 0.0, z, thick=0.06)
    for du in (-1.98, 1.98):
        _wline(g, u0 + du, v0, 0.0, 6.1, z, thick=0.06)
    for du in (-5.94, 5.94):
        _wline(g, u0 + du, v0, 0.0, 6.1, z, thick=0.06)
    _wline(g, u0, v0, 3.96, 0.0, z, thick=0.06)
    for dv in (-3.3, 3.3):
        px, py = _wing(u0, v0 + dv)
        g.beam((px, py, 0.26), (px, py, 1.78), 0.045, STEEL_DARK, n=6)
    px, py = _wing(u0, v0)
    g.box((px, py, 1.66), (0.045, 6.35, 0.75), NET, _THETA)
    g.box((px, py, 2.04), (0.075, 6.65, 0.065), "#F0F2EF", _THETA)


def _perimeter(g):
    for index, a in enumerate(OUTLINE):
        b = OUTLINE[(index + 1) % len(OUTLINE)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        angle = atan2(dy, dx)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        g.box((mx, my, 0.70), (length, 0.32, 1.06), PLINTH, angle)
        for z in (1.42, 2.74, 4.06):
            g.box((mx, my, z), (length, 0.075, 0.09), FENCE_RAIL, angle)
        panels = max(2, round(length / 8.4))
        for i in range(panels):
            t = (i + 0.5) / panels
            x, y = a[0] + dx * t, a[1] + dy * t
            g.box((x, y, 4.55), (0.34, 0.34, 8.2), STEEL)
        mesh_panels = max(2, round(length / 2.6))
        for i in range(mesh_panels + 1):
            t = i / mesh_panels
            x, y = a[0] + dx * t, a[1] + dy * t
            g.beam((x, y, 1.24), (x, y, 4.12), 0.045, FENCE_POST, n=6)
        wires = int(length / 0.62)
        for i in range(1, wires):
            t = i / wires
            x, y = a[0] + dx * t, a[1] + dy * t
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
    for cx in (-21.0, -6.0, 9.0, 24.0):
        _volleyball(g, cx, 290.0)
    for i in range(5):
        for v0 in (5.4, 14.6, 23.8):
            _badminton(g, 15.6 + i * 15.0, v0)

    g.group("蓝灰金属屋面与檐口")
    g.poly(OUTLINE, ROOF_Z - 0.30, ROOF_Z, ROOF_BLUE)
    for v in (2.0, 10.0, 18.0, 26.0):
        cx, cy = _wing(50.0, v)
        g.box((cx, cy, ROOF_Z + 0.025), (72.0, 0.16, 0.05), ROOF_RIB, _THETA)
    for u in (24.0, 40.0, 56.0, 72.0):
        cx, cy = _wing(u, 12.0)
        g.box((cx, cy, ROOF_Z + 0.025), (0.14, 24.0, 0.05), ROOF_RIB, _THETA)
    for index, a in enumerate(OUTLINE):
        b = OUTLINE[(index + 1) % len(OUTLINE)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        g.box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, ROOF_Z - 0.17),
              (length + 0.30, 0.36, 0.52), ROOF_FASCIA, atan2(dy, dx))

    g.group("成排矩形采光窗与青色采光区")
    for cx in (-21.0, -5.5, 10.0, 24.5):
        _skylight_axis(g, cx, 288.0, 9.4, 10.8, ROOF_Z + 0.03)
    teal = [(-6.0, 322.5), (22.0, 310.0), (25.0, 301.5), (-4.0, 300.0)]
    g.poly(teal, ROOF_Z + 0.03, ROOF_Z + 0.075, TEAL)
    for i, a in enumerate(teal):
        b = teal[(i + 1) % len(teal)]
        g.beam((a[0], a[1], ROOF_Z + 0.10), (b[0], b[1], ROOF_Z + 0.10),
               0.085, TEAL_FRAME, n=6)
    for t in (0.34, 0.68):
        a = (teal[0][0] + (teal[3][0] - teal[0][0]) * t,
             teal[0][1] + (teal[3][1] - teal[0][1]) * t)
        b = (teal[1][0] + (teal[2][0] - teal[1][0]) * t,
             teal[1][1] + (teal[2][1] - teal[1][1]) * t)
        g.beam((a[0], a[1], ROOF_Z + 0.105), (b[0], b[1], ROOF_Z + 0.105),
               0.055, TEAL_FRAME, n=6)
    for u0, columns in ((11.0, 4), (18.9, 4), (26.8, 4), (34.7, 4),
                        (42.6, 4), (50.5, 4), (58.6, 4), (74.0, 3), (89.3, 3)):
        vs = (3.2, 10.2, 18.5, 26.8) if columns == 4 else (6.5, 16.5, 26.0)
        for v0 in vs:
            _skylight_rotated(g, u0, v0, 5.6, 5.2, ROOF_Z + 0.03)

    g.group("白色钢柱、围网与低墙")
    _perimeter(g)
