"""北区乒乓球场 — open-air table-tennis courts (D1 reality correction).

Local coordinates centred on (0, 0); CENTER and ANGLE place the component
beside the wind court. Blue acrylic apron and playing zones, table-tennis
tables with nets, open perimeter fencing and light poles; no hall or roof.
"""

from math import atan2, hypot


NAME = "北区乒乓球场"
CENTER = (46.4, 426.2)
ANGLE = -0.5778
WIDTH = 52.0
DEPTH = 38.0

HALF_X, HALF_Y = WIDTH / 2, DEPTH / 2
FLOOR_TOP = 0.20
FENCE_HEIGHT = 2.8
LAMP_HEIGHT = 8.0

APRON = "#6D9CC4"
COURT_BLUE = "#3A78B8"
LINE = "#EDF3F7"
TABLE_TOP = "#1B4780"
TABLE_EDGE = "#F0F4F8"
TABLE_LEG = "#2D3742"
NET = "#DCE6EE"
FENCE_POST = "#335249"
FENCE_RAIL = "#4A6E62"
FENCE_WIRE = "#6E8E83"
POLE = "#D6DCD8"
LAMP = "#F4F1DE"

TABLE_XS = (-18.0, -6.0, 6.0, 18.0)
TABLE_YS = (-12.0, -4.0, 4.0, 12.0)
TABLE_POSITIONS = tuple((x, y) for x in TABLE_XS for y in TABLE_YS)
TABLE_SIZE = (2.74, 1.525)

GROUPS = ("露天场地与划线", "乒乓球台与球网", "周边围网与灯杆")


def _rect(g, cx, cy, w, d, z0, z1, color, angle=0.0):
    g.box((cx, cy, (z0 + z1) / 2), (w, d, z1 - z0), color, angle)


def _frame(g, cx, cy, w, d, z, color=LINE, thick=0.08):
    _rect(g, cx, cy - d / 2, w, thick, z, z + 0.012, color)
    _rect(g, cx, cy + d / 2, w, thick, z, z + 0.012, color)
    _rect(g, cx - w / 2, cy, thick, d, z, z + 0.012, color)
    _rect(g, cx + w / 2, cy, thick, d, z, z + 0.012, color)


def _fence_run(g, x0, y0, x1, y1, skip=None):
    dx, dy = x1 - x0, y1 - y0
    length = hypot(dx, dy)
    if length < 0.5:
        return
    angle = atan2(dy, dx)
    panels = max(1, round(length / 3.4))
    step = length / panels
    for i in range(panels):
        t0, t1 = i / panels, (i + 1) / panels
        tm = (t0 + t1) / 2
        mx, my = x0 + dx * tm, y0 + dy * tm
        if skip and hypot(mx - skip[0], my - skip[1]) < skip[2]:
            continue
        px, py = x0 + dx * t0, y0 + dy * t0
        seg_len = step - 0.06
        cx, cy = x0 + dx * (t0 + t1) / 2, y0 + dy * (t0 + t1) / 2
        g.box((px, py, FLOOR_TOP + FENCE_HEIGHT / 2),
              (0.13, 0.13, FENCE_HEIGHT), FENCE_POST)
        for z in (FLOOR_TOP + 0.45, FLOOR_TOP + FENCE_HEIGHT * 0.55,
                  FLOOR_TOP + FENCE_HEIGHT - 0.08):
            g.box((cx, cy, z), (seg_len, 0.06, 0.06), FENCE_RAIL, angle)
        wires = max(1, int(seg_len / 1.2))
        for k in range(1, wires):
            wt = (i + k / wires) / panels
            wx, wy = x0 + dx * wt, y0 + dy * wt
            g.box((wx, wy, FLOOR_TOP + FENCE_HEIGHT * 0.52),
                  (0.022, 0.022, FENCE_HEIGHT - 0.25), FENCE_WIRE)
    g.box((x1, y1, FLOOR_TOP + FENCE_HEIGHT / 2),
          (0.13, 0.13, FENCE_HEIGHT), FENCE_POST)


def _lamp(g, x, y):
    g.box((x, y, FLOOR_TOP + LAMP_HEIGHT / 2),
          (0.18, 0.18, LAMP_HEIGHT), POLE)
    g.box((x, y, FLOOR_TOP + LAMP_HEIGHT), (1.5, 0.12, 0.12), POLE)
    for dx in (-0.58, 0.58):
        g.box((x + dx, y, FLOOR_TOP + LAMP_HEIGHT - 0.12),
              (0.44, 0.34, 0.16), LAMP)


def _table(g, cx, cy):
    z0 = FLOOR_TOP
    tw, td = TABLE_SIZE
    for dx in (-tw / 2 + 0.28, tw / 2 - 0.28):
        for dy in (-td / 2 + 0.18, td / 2 - 0.18):
            g.box((cx + dx, cy + dy, z0 + 0.35), (0.07, 0.07, 0.70), TABLE_LEG)
    _rect(g, cx, cy, tw, td, z0 + 0.70, z0 + 0.76, TABLE_TOP)
    z = z0 + 0.76
    for dy in (-td / 2 + 0.035, td / 2 - 0.035):
        _rect(g, cx, cy + dy, tw, 0.07, z, z + 0.008, TABLE_EDGE)
    for dx in (-tw / 2 + 0.035, tw / 2 - 0.035):
        _rect(g, cx + dx, cy, 0.07, td, z, z + 0.008, TABLE_EDGE)
    _rect(g, cx, cy, 0.025, td, z, z + 0.008, TABLE_EDGE)
    for dy in (-td / 2 - 0.08, td / 2 + 0.08):
        g.box((cx, cy + dy, z + 0.08), (0.04, 0.04, 0.17), TABLE_LEG)
    g.box((cx, cy, z + 0.09), (0.025, td + 0.16, 0.15), NET)


def build(g):
    g.group("露天场地与划线")
    _rect(g, 0, 0, WIDTH, DEPTH, -0.02, FLOOR_TOP, APRON)
    for cx, cy in TABLE_POSITIONS:
        _rect(g, cx, cy, 10.4, 6.6, FLOOR_TOP, FLOOR_TOP + 0.012, COURT_BLUE)
        _frame(g, cx, cy, 10.4, 6.6, FLOOR_TOP + 0.012)

    g.group("乒乓球台与球网")
    for cx, cy in TABLE_POSITIONS:
        _table(g, cx, cy)

    g.group("周边围网与灯杆")
    hx, hy = HALF_X - 0.4, HALF_Y - 0.4
    _fence_run(g, -hx, -hy, hx, -hy, skip=(0.0, -hy, 3.4))
    _fence_run(g, hx, -hy, hx, hy)
    _fence_run(g, hx, hy, -hx, hy)
    _fence_run(g, -hx, hy, -hx, -hy)
    for x, y in ((-24.6, -17.8), (24.6, -17.8), (-24.6, 17.8),
                 (24.6, 17.8), (-24.6, 0.0), (24.6, 0.0)):
        _lamp(g, x, y)
