"""Open-sided north wind court. Geometry uses local axes with the ridge along X."""

from math import ceil, cos, hypot, pi, sin, sqrt

from sports import NORTH_WIND_COURT_DECK, _paint, _profile, _rect


CENTER = (70.5, 467.5)
ANGLE = 1.0 - pi / 2
ROOF_SIZE = (60.10, 43.0)
DECK_LENGTH, DECK_WIDTH, DECK_Z = NORTH_WIND_COURT_DECK
HALF_LENGTH, HALF_WIDTH = (value / 2 for value in ROOF_SIZE)
ROOF_EAVE, ROOF_RISE = 11.80, 5.60
ROOF_RADIUS = (HALF_WIDTH ** 2 + ROOF_RISE ** 2) / (2 * ROOF_RISE)
FRAMES = (-26.0, -15.6, -5.2, 5.2, 15.6, 26.0)
ARCH_STEPS = 24
WHITE_STEEL = "#DFE4DF"
TRUSS = "#ACB6B4"
FLASHING = "#9FAEAC"
ROOF_BLUE = "#6C89A8"
ROOF_SOFFIT = "#765E4D"
SKYLIGHT_OUTER = "#718BA2"
SKYLIGHT_INNER = "#DFE7E1"
SKYLIGHT_FRAME = "#4D5C66"
COURT_BLUE = "#586D85"
COURT_RED = "#B65F54"
COURT_LINE = "#D7DFE1"
HOOPS = "#2E4665"
FENCE_WIRE = "#638078"
FENCE_POST = "#4D6863"

# The overhead image shows six rectangular skylight banks: two banks along the
# 60 m ridge and three banks down the curved roof. The earlier three continuous
# strips matched neither the outside roof nor the interior perspective.
GLAZING_COLUMNS = (-14.15, 14.15)
GLAZING_ROWS = (-11.7, 0.0, 11.7)
GLAZING_SIZE = (18.6, 8.0)

# The covered court is a four-court transverse bank. Keep the complete court
# layout in the parameterized source so the Blender export and the web checker
# share one coordinate system. The 13.80 m playable width leaves a 1.50 m
# service strip at both long edges of the 40 m deck.
COURT_PITCH = 14.30
COURT_CENTERS = tuple((COURT_PITCH * (i - 1.5), 0.0) for i in range(4))
COURT_HALF_WIDTH = 6.90
COURT_HALF_LENGTH = 14.23


def court_local_bounds():
    """Return the authored red apron and blue court bounds in local axes."""
    return (-28.35, 28.35, -17.78, 17.78)


def world(x, y):
    return (CENTER[0] + x * cos(ANGLE) - y * sin(ANGLE),
            CENTER[1] + x * sin(ANGLE) + y * cos(ANGLE))


RAMP_TOE_Y = -24.25
ENTRY_START = world(0, -26.0)
ENTRY_TOE = world(0, RAMP_TOE_Y)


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


def _roof_layer(g, arch, *, top, bottom, color):
    half_x, half_y = GLAZING_SIZE[0] / 2, GLAZING_SIZE[1] / 2
    x_cuts = sorted({-HALF_LENGTH, HALF_LENGTH,
                     *(value for column in GLAZING_COLUMNS
                       for value in (column - half_x, column + half_x))})
    y_cuts = sorted({-HALF_WIDTH, HALF_WIDTH,
                     *(value for row in GLAZING_ROWS
                       for value in (row - half_y, row + half_y))})
    for x0, x1 in zip(x_cuts, x_cuts[1:]):
        mid_x = (x0 + x1) / 2
        glazed_column = any(abs(mid_x - column) < half_x for column in GLAZING_COLUMNS)
        if not glazed_column:
            _curved_panel(g, x0, x1, arch, color, top=top, bottom=bottom)
            continue
        for y0, y1 in zip(y_cuts, y_cuts[1:]):
            mid_y = (y0 + y1) / 2
            if any(abs(mid_y - row) < half_y for row in GLAZING_ROWS):
                continue
            _curved_panel(g, x0, x1, _arch_between(y0, y1), color,
                          top=top, bottom=bottom)


def _roof(g, arch):
    g.group("蓝灰金属外屋面")
    _roof_layer(g, arch, top=0.0, bottom=-0.10, color=ROOF_BLUE)

    g.group("深棕金属格栅底面")
    _roof_layer(g, arch, top=-0.105, bottom=-0.150, color=ROOF_SOFFIT)

    g.group("六格矩形采光窗与窗框")
    half_x, half_y = GLAZING_SIZE[0] / 2, GLAZING_SIZE[1] / 2
    for column in GLAZING_COLUMNS:
        for row in GLAZING_ROWS:
            left, right = column - half_x, column + half_x
            low, high = row - half_y, row + half_y
            section = _arch_between(low, high, 8)
            _curved_panel(g, left, right, section, SKYLIGHT_INNER,
                          top=-0.018, bottom=-0.070)
            _curved_panel(g, left, right, section, SKYLIGHT_OUTER,
                          top=0.030, bottom=-0.010)
            for edge in (left, right):
                _curved_panel(g, edge - 0.085, edge + 0.085, section,
                              SKYLIGHT_FRAME, top=0.066, bottom=-0.074)
            for edge in (low, high):
                g.box((column, edge, _height(edge) + 0.012),
                      (2 * half_x + 0.17, 0.17, 0.13), SKYLIGHT_FRAME)
            for i in range(1, 6):
                edge = left + 2 * half_x * i / 6
                _curved_panel(g, edge - 0.026, edge + 0.026, section,
                              SKYLIGHT_FRAME, top=0.074, bottom=0.018)
            for edge in (low + 2 * half_y / 3, high - 2 * half_y / 3):
                g.box((column, edge, _height(edge) + 0.052),
                      (2 * half_x, 0.045, 0.070), SKYLIGHT_FRAME)

    g.group("折边及压条")
    for x in (-HALF_LENGTH + 0.07, *FRAMES, HALF_LENGTH - 0.07):
        _curved_panel(g, x - 0.05, x + 0.05, arch, FLASHING, top=0.078, bottom=-0.016)
    for side in (-1, 1):
        g.box((0, side * (HALF_WIDTH - 0.04), ROOF_EAVE - 0.13),
              (2 * HALF_LENGTH, 0.19, 0.24), "#BCC7C3")


def _structure(g, arch):
    support_y = 19.25
    support_top = _height(support_y) - 0.82
    g.group("白色圆管V形柱与边梁")
    for side in (-1, 1):
        y = side * support_y
        g.box((0, y, support_top), (57.3, 0.35, 0.38), WHITE_STEEL)
        for x in FRAMES:
            g.cyl((x, y, DECK_Z + 0.07), 0.44, 0.14, "#B0B7B1", n=12)
            foot = (x, y, DECK_Z + 0.14)
            for offset in (-1.92, 1.92):
                g.beam(foot, (x + offset, y, support_top), 0.245, WHITE_STEEL, n=12)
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
            y = side * support_y
            g.beam((x, y, support_top - 0.10), (x, y, _height(y) - 0.24), 0.145, TRUSS, n=8)

    g.group("屋面次梁与密排檩条")
    for i in range(-9, 10):
        y = i * 2.10
        z = _height(y) - 0.255
        g.box((0, y, z), (2 * HALF_LENGTH - 0.24, 0.092, 0.14), "#6F5D4D")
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
          -0.015, DECK_Z, "#9EA39D")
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
    for y in (-19.25, 19.25):
        _fence(g, (-28.20, y), (-2.35, y), 3.25)
        _fence(g, (2.35, y), (28.20, y), 3.25)
    for x in (-28.20, 28.20):
        _fence(g, (x, -19.25), (x, 19.25), 2.65)

    g.group("两组木长凳")
    for side in (-1, 1):
        for y in (-2.3, 0, 2.3):
            _bench(g, side * 23.1, y, DECK_Z, pi / 2)

    g.group("风雨球场入口平层步行轴")
    x, y = 1.45, -DECK_WIDTH / 2
    outline = [(-x, RAMP_TOE_Y), (x, RAMP_TOE_Y), (x, y), (-x, y)]
    vertices = [(u, v, -0.014) for u, v in outline]
    vertices.extend((u, v, z) for (u, v), z in zip(outline, (0.041, 0.041, DECK_Z, DECK_Z)))
    g.mesh(vertices, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                      (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "#AAAEA4")


def build(g):
    ys = [HALF_WIDTH * (2 * i / ARCH_STEPS - 1) for i in range(ARCH_STEPS + 1)]
    arch = [(y, _height(y)) for y in ys]
    _interior(g)
    _roof(g, arch)
    _structure(g, arch)
