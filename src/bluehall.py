"""北区乒乓球场 — closed table-tennis hall with a steel-blue metal roof.

Geometry is emitted in local coordinates centred on (0, 0); the component
origin and rotation come from CENTER and ANGLE. Pure python: only math.
"""

from math import cos, sin


NAME = "北区乒乓球场"
CENTER = (46.4, 426.2)
ANGLE = -0.5778
WIDTH = 75.0
DEPTH = 57.0

EAVE = 11.5
ROOF_TOP = 13.0
PLINTH_TOP = 0.30

ROOF = "#5E7898"
ROOF_RIB = "#4F6885"
ROOF_RIDGE = "#4A6380"
FASCIA = "#E2E5E0"
TRIM = "#CBD2D4"
WALL = "#D2D7DA"
WALL_DARK = "#9FAAB3"
GLASS = "#425766"
FRAME = "#3F4E58"
DOOR = "#35434C"
PLINTH = "#A8A79D"
PLATFORM = "#BDBBB0"
SKYLIGHT_GLASS = "#5E707E"
SKYLIGHT_FRAME = "#DDE4E8"
SKYLIGHT_MULLION = "#CBD5DA"

HALF_X, HALF_Y = WIDTH / 2, DEPTH / 2
WALL_INSET = 0.5
SKYLIGHT_XS = (-15.0, 15.0)
SKYLIGHT_YS = (-18.0, 0.0, 18.0)
SKYLIGHT_SIZE = (14.0, 8.0)
RIB_XS = tuple(-32.5 + 6.5 * i for i in range(11))

GROUPS = ("屋面与采光天窗", "外墙窗带与入口", "基座与入口平台")


def _rect(g, x0, x1, y0, y1, base, top, color):
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, (base + top) / 2),
          (x1 - x0, y1 - y0, top - base), color)


def _wall(g, x0, x1, y0, y1):
    """One wall slab with two horizontal window bands and mullions."""
    _rect(g, x0, x1, y0, y1, PLINTH_TOP, EAVE, WALL)
    along_x = abs(x1 - x0) > abs(y1 - y0)
    length = abs(x1 - x0) if along_x else abs(y1 - y0)
    count = max(2, round(length / 6.6))
    for z in (4.4, 8.4):
        if along_x:
            _rect(g, x0 + 0.4, x1 - 0.4, y0 - 0.06, y1 + 0.06, z - 0.85, z + 0.85, GLASS)
        else:
            _rect(g, x0 - 0.06, x1 + 0.06, y0 + 0.4, y1 - 0.4, z - 0.85, z + 0.85, GLASS)
        for i in range(count + 1):
            t = (i + 0.0) / count
            if along_x:
                x = x0 + 0.4 + (length - 0.8) * t
                g.box((x, (y0 + y1) / 2, z), (0.16, abs(y1 - y0) + 0.16, 1.78), FRAME)
            else:
                y = y0 + 0.4 + (length - 0.8) * t
                g.box(((x0 + x1) / 2, y, z), (abs(x1 - x0) + 0.16, 0.16, 1.78), FRAME)


def _door(g, x, y, *, along_x, width=4.2, height=3.4):
    if along_x:
        g.box((x, y, PLINTH_TOP + height / 2), (width, 0.34, height), DOOR)
        g.box((x, y, PLINTH_TOP + height / 2), (width - 0.5, 0.40, height - 0.5), GLASS)
        g.box((x, y, PLINTH_TOP + height + 0.16), (width + 0.6, 0.50, 0.30), FRAME)
    else:
        g.box((x, y, PLINTH_TOP + height / 2), (0.34, width, height), DOOR)
        g.box((x, y, PLINTH_TOP + height / 2), (0.40, width - 0.5, height - 0.5), GLASS)
        g.box((x, y, PLINTH_TOP + height + 0.16), (0.50, width + 0.6, 0.30), FRAME)


def _roof(g):
    g.group("屋面与采光天窗")
    _rect(g, -HALF_X, HALF_X, -HALF_Y, HALF_Y, EAVE, ROOF_TOP - 0.30, TRIM)
    _rect(g, -HALF_X, HALF_X, -HALF_Y, HALF_Y, ROOF_TOP - 0.30, ROOF_TOP, ROOF)
    g.box((0, 0, ROOF_TOP + 0.025), (WIDTH - 1.0, 0.32, 0.05), ROOF_RIDGE)
    for x in RIB_XS:
        g.box((x, 0, ROOF_TOP + 0.025), (0.16, DEPTH - 0.6, 0.05), ROOF_RIB)
    # The pale fascia marks the street side seen in the satellite.
    _rect(g, -HALF_X, HALF_X, -HALF_Y, -HALF_Y + 0.45, EAVE - 0.35, ROOF_TOP + 0.12, FASCIA)
    for y in (-HALF_Y + 0.22, HALF_Y - 0.22):
        _rect(g, -HALF_X, HALF_X, y - 0.22, y + 0.22, EAVE - 0.20, ROOF_TOP + 0.12,
              FASCIA if y < 0 else TRIM)
    for x in (-HALF_X + 0.22, HALF_X - 0.22):
        _rect(g, x - 0.22, x + 0.22, -HALF_Y, HALF_Y, EAVE - 0.20, ROOF_TOP + 0.12, TRIM)

    w, d = SKYLIGHT_SIZE
    for x in SKYLIGHT_XS:
        for y in SKYLIGHT_YS:
            _rect(g, x - w / 2, x + w / 2, y - d / 2, y + d / 2,
                  ROOF_TOP + 0.05, ROOF_TOP + 0.21, SKYLIGHT_GLASS)
            for dy in (-d / 2, d / 2):
                g.box((x, y + dy, ROOF_TOP + 0.23), (w + 0.36, 0.26, 0.20), SKYLIGHT_FRAME)
            for dx in (-w / 2, w / 2):
                g.box((x + dx, y, ROOF_TOP + 0.23), (0.26, d + 0.36, 0.20), SKYLIGHT_FRAME)
            for dx in (-w / 4, 0.0, w / 4):
                g.box((x + dx, y, ROOF_TOP + 0.25), (0.10, d, 0.10), SKYLIGHT_MULLION)
            for dy in (-d / 4, d / 4):
                g.box((x, y + dy, ROOF_TOP + 0.25), (w, 0.10, 0.10), SKYLIGHT_MULLION)


def _walls(g):
    g.group("外墙窗带与入口")
    x, y = HALF_X - WALL_INSET, HALF_Y - WALL_INSET
    _wall(g, -x, x, -y, -y + 0.5)
    _wall(g, -x, x, y - 0.5, y)
    _wall(g, -x, -x + 0.5, -y + 0.5, y - 0.5)
    _wall(g, x - 0.5, x, -y + 0.5, y - 0.5)
    for cx in (-22.0, 0.0, 22.0):
        _door(g, cx, -y - 0.02, along_x=True)
    for cx in (-x - 0.02, x + 0.02):
        _door(g, cx, 0.0, along_x=False)


def _base(g):
    g.group("基座与入口平台")
    _rect(g, -HALF_X, HALF_X, -HALF_Y, HALF_Y, -0.02, PLINTH_TOP, PLINTH)
    # Raised entrance landing along the south-west long side, kept inside the
    # component envelope so it never touches a neighbouring footprint.
    _rect(g, -HALF_X + 0.4, HALF_X - 0.4, -HALF_Y + 0.2, -HALF_Y + 3.2,
          PLINTH_TOP, PLINTH_TOP + 0.12, PLATFORM)


def build(g):
    _base(g)
    _walls(g)
    _roof(g)
