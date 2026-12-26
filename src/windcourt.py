"""Open-sided north wind court (风雨球场).

Local axes: the ridge runs along X and the barrel arch spans Y. The exterior
is a warm cream metal vault; six transverse glazed strips follow the arch from
eave to eave, so the same six lines read both from the satellite and from the
panorama under the roof. All geometry is emitted in local coordinates; the
component origin and rotation come from CENTER and ANGLE.
"""

from math import ceil, cos, hypot, pi, sin, sqrt

from sports import _paint, _profile, _rect


CENTER = (69.2, 476.7)
ANGLE = -0.5778
ROOF_SIZE = (68.1, 41.7)
WIDTH, DEPTH = ROOF_SIZE
HALF_LENGTH, HALF_WIDTH = WIDTH / 2, DEPTH / 2

# The deck is defined here so this module stays importable without sports.
DECK_LENGTH, DECK_WIDTH, DECK_Z = 62.0, 38.0, 0.30

ROOF_EAVE, ROOF_RISE = 11.0, 5.0
ROOF_RADIUS = (HALF_WIDTH ** 2 + ROOF_RISE ** 2) / (2 * ROOF_RISE)
ARCH_STEPS = 26

FRAMES = (-25.0, -15.0, -5.0, 5.0, 15.0, 25.0)
STRIP_X = FRAMES
STRIP_WIDTH = 1.9
STRIP_HALF = STRIP_WIDTH / 2

FENCE_X = DECK_LENGTH / 2 - 0.3
FENCE_Y = DECK_WIDTH / 2 - 0.5
SUPPORT_Y = FENCE_Y
FENCE_HEIGHT = 1.4
GATE_HALF = 2.35

ROOF_CREAM = "#DECAB0"
SOFFIT = "#5E4B42"
STRIP_INNER = "#E5EBE4"
STRIP_OUTER = "#AEBAB2"
STRIP_FRAME = "#6D7770"
WHITE_STEEL = "#DFE4DF"
TRUSS = "#ACB6B4"
FLASHING = "#9FAEAC"
PURLIN = "#6F5D4D"
COURT_BLUE = "#536575"
COURT_RED = "#AE5A4A"
COURT_LINE = "#D7DFE1"
HOOPS = "#2E4665"
FENCE_WIRE = "#5C6B52"
FENCE_POST = "#4D6863"
BENCH = "#2D2927"
DECK_BASE = "#9EA39D"
RAMP = "#AAAEA4"

# Four courts across the deck. The 13.0 m playable width leaves a 1.6 m red
# seam between neighbours and a red apron around the whole bank.
COURT_PITCH = 14.6
COURT_CENTERS = tuple((COURT_PITCH * (i - 1.5), 0.0) for i in range(4))
COURT_HALF_WIDTH = 6.5
COURT_HALF_LENGTH = 14.0

GROUPS = (
    "奶油金属外屋面",
    "深棕金属格栅底面",
    "六道横向采光带与窗框",
    "白色圆管V形柱与边梁",
    "六榀弧形主桁架",
    "屋面次梁与密排檩条",
    "双排悬吊圆盘灯",
    "北区风雨球场基座",
    "风雨球场篮球运动面灰蓝底红边",
    "风雨球场浅色划线、红色禁区与深蓝篮架",
    "风雨球场拦球围栏与开敞入口",
    "深色长凳",
    "风雨球场入口平层步行轴",
)


def court_local_bounds():
    """Return the authored red apron bounds in local axes."""
    return (-29.2, 29.2, -17.5, 17.5)


def world(x, y):
    return (CENTER[0] + x * cos(ANGLE) - y * sin(ANGLE),
            CENTER[1] + x * sin(ANGLE) + y * cos(ANGLE))


RAMP_HALF = 1.45
ENTRY_START = world(0.0, FENCE_Y)
ENTRY_TOE = world(0.0, HALF_WIDTH + 6.5)


def _height(y):
    return ROOF_EAVE + sqrt(ROOF_RADIUS ** 2 - y ** 2) - (ROOF_RADIUS - ROOF_RISE)


def _curved_panel(g, left, right, arch, color, *, top=0.0, bottom=-0.16):
    section = [(y, z + top) for y, z in arch]
    section += [(y, z + bottom) for y, z in reversed(arch)]
    _profile(g, left, right, section, 1, color)


def _arch_between(low, high, steps=None):
    steps = steps or max(2, ceil((high - low) / 2.0))
    return [(low + (high - low) * i / steps,
             _height(low + (high - low) * i / steps)) for i in range(steps + 1)]


def _solid_bands():
    """Roof bands in X between the six transverse skylight strips."""
    cuts = [-HALF_LENGTH]
    for x in STRIP_X:
        cuts += [x - STRIP_HALF, x + STRIP_HALF]
    cuts.append(HALF_LENGTH)
    return list(zip(cuts[::2], cuts[1::2]))


def _wire(g, a, b, width, color):
    dx, dy, dz = (b[k] - a[k] for k in range(3))
    run = hypot(dx, dy)
    if run < 1e-7:
        return
    scale = width / (2 * hypot(run, dz))
    off = (dx / run * -dz * scale, dy / run * -dz * scale, run * scale)
    verts = [tuple(p[k] + s * off[k] for k in range(3)) for p, s in
             ((a, -1), (b, -1), (b, 1), (a, 1))]
    g.mesh(verts, [(0, 1, 2, 3)], color)


def _fence(g, a, b, height, *, omit_start=False, omit_end=False):
    """Build a light perimeter fence at the wind-court deck height."""
    length = hypot(b[0] - a[0], b[1] - a[1])
    if length < 0.12:
        return
    panels = ceil(length / 3.1)

    def point(distance, z):
        t = distance / length
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), z)

    lo, hi = DECK_Z + 0.09, DECK_Z + height - 0.05
    for i in range(int(omit_start), panels + 1 - int(omit_end)):
        u = length * i / panels
        g.beam(point(u, DECK_Z - 0.013), point(u, DECK_Z + height), 0.047, FENCE_POST, n=8)
    for z in (lo, hi):
        g.beam(point(0, z), point(length, z), 0.026, FENCE_POST, n=8)
    span = hi - lo
    pitch = 0.30
    for i in range(ceil((length + span) / pitch)):
        offset = i * pitch - span
        left, right = max(0, offset), min(length, offset + span)
        if right - left > 0.001:
            _wire(g, point(left, lo + (left - offset)),
                  point(right, lo + (right - offset)), 0.029, FENCE_WIRE)
            _wire(g, point(left, hi - (left - offset)),
                  point(right, hi - (right - offset)), 0.029, FENCE_WIRE)


def _roof(g, arch):
    g.group("奶油金属外屋面")
    for x0, x1 in _solid_bands():
        _curved_panel(g, x0, x1, arch, ROOF_CREAM, top=0.0, bottom=-0.10)

    g.group("深棕金属格栅底面")
    for x0, x1 in _solid_bands():
        _curved_panel(g, x0, x1, arch, SOFFIT, top=-0.105, bottom=-0.150)

    g.group("六道横向采光带与窗框")
    for x in STRIP_X:
        left, right = x - STRIP_HALF, x + STRIP_HALF
        _curved_panel(g, left, right, arch, STRIP_INNER, top=-0.018, bottom=-0.070)
        _curved_panel(g, left, right, arch, STRIP_OUTER, top=0.030, bottom=-0.010)
        for edge in (left, right):
            _curved_panel(g, edge - 0.085, edge + 0.085, arch,
                          STRIP_FRAME, top=0.066, bottom=-0.074)
        # Cross mullions every arch step read as a glazed ladder from below.
        for y, z in arch[1:-1]:
            g.box((x, y, z + 0.052), (STRIP_WIDTH, 0.045, 0.070), STRIP_FRAME)
        for y in (-HALF_WIDTH, HALF_WIDTH):
            g.box((x, y, _height(y) + 0.012), (STRIP_WIDTH + 0.17, 0.17, 0.13), STRIP_FRAME)


def _structure(g, arch):
    support_top = _height(SUPPORT_Y) - 0.82
    g.group("白色圆管V形柱与边梁")
    for side in (-1, 1):
        y = side * SUPPORT_Y
        g.box((0, y, support_top), (2 * HALF_LENGTH - 2.4, 0.35, 0.38), WHITE_STEEL)
        for x in FRAMES:
            g.cyl((x, y, DECK_Z + 0.07), 0.44, 0.14, "#B0B7B1", n=12)
            foot = (x, y, DECK_Z + 0.14)
            for offset in (-1.2, 1.2):
                g.beam(foot, (x + offset, y, support_top), 0.15, WHITE_STEEL, n=12)
            g.cyl((x, y, DECK_Z + 0.26), 0.29, 0.30, WHITE_STEEL, n=12)

    g.group("六榀弧形主桁架")
    for x in FRAMES:
        upper = [(x, y, z - 0.24) for y, z in arch]
        lower = [(x, y, z - 0.93) for y, z in arch]
        for i in range(len(arch) - 1):
            g.beam(upper[i], upper[i + 1], 0.117, TRUSS, n=6)
            g.beam(lower[i], lower[i + 1], 0.092, TRUSS, n=6)
            a, b = (upper, lower) if i % 2 == 0 else (lower, upper)
            g.beam(a[i], b[i + 1], 0.034, TRUSS, n=6)
        for side in (-1, 1):
            y = side * SUPPORT_Y
            g.beam((x, y, support_top - 0.10), (x, y, _height(y) - 0.24), 0.145, TRUSS, n=8)

    g.group("屋面次梁与密排檩条")
    bands = _solid_bands()
    for i in range(-14, 15):
        y = i * 1.40
        z = _height(y) - 0.255
        for x0, x1 in bands:
            g.box(((x0 + x1) / 2, y, z), (x1 - x0 - 0.06, 0.092, 0.14), PURLIN)
    for x in (a + 0.5 * (b - a) for a, b in zip(FRAMES, FRAMES[1:])):
        for (a, za), (b, zb) in zip(arch, arch[1:]):
            g.beam((x, a, za - 0.192), (x, b, zb - 0.192), 0.041, "#7C6A58", n=6)

    g.group("双排悬吊圆盘灯")
    for x in FRAMES:
        for y in (-9.45, 9.45):
            hanger = _height(y) - 0.90
            g.beam((x, y, hanger + 0.11), (x, y, hanger - 0.72), 0.025, FLASHING, n=6)
            g.cyl((x, y, hanger - 0.70), 0.265, 0.11, "#768682", n=12)
            g.cyl((x, y, hanger - 0.769), 0.218, 0.040, "#F3EEE0", n=12)


def _interior(g):
    # Imported when built so athletics can share this module's entry coordinates.
    from athletics import _basket_lines, _bench, _hoop

    g.group("北区风雨球场基座")
    _rect(g, -DECK_LENGTH / 2, DECK_LENGTH / 2, -DECK_WIDTH / 2, DECK_WIDTH / 2,
          -0.015, DECK_Z, DECK_BASE)

    g.group("风雨球场篮球运动面灰蓝底红边")
    apron_x0, apron_x1, apron_y0, apron_y1 = court_local_bounds()
    _paint(g, apron_x0, apron_x1, apron_y0, apron_y1, DECK_Z + 0.005, COURT_RED)
    for x, y in COURT_CENTERS:
        _paint(g, x - COURT_HALF_WIDTH, x + COURT_HALF_WIDTH,
               y - COURT_HALF_LENGTH, y + COURT_HALF_LENGTH,
               DECK_Z + 0.010, COURT_BLUE)

    g.group("风雨球场浅色划线、红色禁区与深蓝篮架")
    for x, y in COURT_CENTERS:
        _basket_lines(g, x, y, COURT_LINE, z=DECK_Z + 0.018,
                      half_width=COURT_HALF_WIDTH, key_paint=COURT_RED)
        for end in (-1, 1):
            _hoop(g, x, y, end, ground=DECK_Z, steel=HOOPS, pad="#3D5877")

    g.group("风雨球场拦球围栏与开敞入口")
    # The north-east long side and both short ends stay open; the south-west
    # side facing the table-tennis hall keeps a continuous run.
    _fence(g, (-FENCE_X, FENCE_Y), (-GATE_HALF, FENCE_Y), FENCE_HEIGHT)
    _fence(g, (GATE_HALF, FENCE_Y), (FENCE_X, FENCE_Y), FENCE_HEIGHT)
    _fence(g, (-FENCE_X, -FENCE_Y), (FENCE_X, -FENCE_Y), FENCE_HEIGHT)
    for x in (-FENCE_X, FENCE_X):
        _fence(g, (x, -FENCE_Y), (x, -GATE_HALF), FENCE_HEIGHT, omit_start=True)
        _fence(g, (x, GATE_HALF), (x, FENCE_Y), FENCE_HEIGHT, omit_end=True)

    g.group("深色长凳")
    for x in (-14.6, 14.6):
        for y in (-16.5, 16.5):
            _bench(g, x, y, DECK_Z, 0.0, length=4.5, color=BENCH)

    g.group("风雨球场入口平层步行轴")
    x = RAMP_HALF
    y0, y1 = DECK_WIDTH / 2, HALF_WIDTH + 6.5
    outline = [(-x, y1), (x, y1), (x, y0), (-x, y0)]
    vertices = [(u, v, -0.014) for u, v in outline]
    vertices.extend((u, v, z) for (u, v), z in zip(outline, (0.041, 0.041, DECK_Z, DECK_Z)))
    g.mesh(vertices, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                      (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], RAMP)


def build(g):
    ys = [HALF_WIDTH * (2 * i / ARCH_STEPS - 1) for i in range(ARCH_STEPS + 1)]
    arch = [(y, _height(y)) for y in ys]
    _interior(g)
    _roof(g, arch)
    _structure(g, arch)
