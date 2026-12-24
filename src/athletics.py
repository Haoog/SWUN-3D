"""Outdoor courts and small landscape connections for the two sports precincts."""

from math import ceil, cos, hypot, pi, sin, tau

from geo import G
from planting import Nursery
from sports import NORTH_SMALL_PITCH_SIZE, WHITE, _arc, _paint, _rect, build_north_small_pitch
from windcourt import ENTRY_TOE, world as windcourt_xy


BASE = 0.063
SURFACE = 0.074
PAINT = 0.081
WIRE = "#638078"
POST = "#4D6863"
PAVING = "#A6A99C"
WALK_WARM = "#AFA99A"
COURT_RED = "#A36559"
OUTDOOR_GREEN = "#397355"
FOOTBALL_LOWER_Y = 285.1
FOOTBALL_CENTERS = ((9.0, FOOTBALL_LOWER_Y), (33.0, FOOTBALL_LOWER_Y),
                    (57.0, FOOTBALL_LOWER_Y), (70.0, 322.0))
FOOTBALL_EDGES = ((-4.5, 266.4), (82.0, 266.4), (82.0, 339.9),
                  (57.0, 339.9), (57.0, 306.0), (-4.5, 306.0))
FOOTBALL_GATES = ((45.0, 266.4), (82.0, FOOTBALL_LOWER_Y), (82.0, 322.0),
                  (57.0, 322.0), (-4.5, FOOTBALL_LOWER_Y))
# Keep the tennis bank in the clear south-life forecourt. This clears the
# transverse service roads and the nearby dining envelopes.
SOUTH_TENNIS_CENTER = (134.0, -190.0)
SOUTH_TENNIS_XS = (-24.0, -8.0, 8.0, 24.0)
SOUTH_TENNIS_YS = (0.0,)

# Each bank has its own entrances and keeps off the transverse campus walk at Y=191.
# The outdoor basketball cells and rim centres are also used by training animation.
BANKS = (
    ("北区室外篮球场 · 西", (-76.5, 167), (-47.5, -28.5, -9.5, 9.5, 28.5, 47.5),
     (0,), "basket", (COURT_RED, "#55816B", "#4A715D")),
    ("北区室外篮球场 · 南", (36, 168), (-38, -19, 0, 19, 38), (0,),
     "basket", (COURT_RED, "#507D65", "#446F56")),
    ("北区室外篮球场 · 中", (36, 228), (-38, -19, 0, 19, 38), (-17, 17),
     "basket", (COURT_RED, "#4D7B62", "#426B54")),
    ("北区网球场 · 中段", (37.0, 322.0), (-8.0, 8.0), (0,),
     "tennis", ("#778F89", "#58736C", "#81948D")),
    ("北区网球场 · 风雨球场南侧", (44.0, 372.95), (-15, 0, 15), (-16.5, 16.5),
     "tennis", ("#666E8F", "#535B7C", "#6D7692")),
)


def _bounds(xs, ys, game):
    padding = 8.32 if game == "basket" else 7.04
    return min(xs) - padding, max(xs) + padding, min(ys) - 15.65, max(ys) + 15.65


def _basket_lines(g, x, y, key, z=PAINT, *, half_width=7.5):
    w, length, radius = half_width, 14.0, min(6.75, half_width * .90)
    _paint(g, x - w, x + w, y - 0.045, y + 0.045, z)
    for u in (-w, w):
        _paint(g, x + u - 0.045, x + u + 0.045, y - length, y + length, z)
    for end in (-1, 1):
        by = y + end * length
        fy = y + end * 8.20
        y0, y1 = sorted((by, fy))
        _paint(g, x - 2.45, x + 2.45, y0, y1, z - 0.004, key)
        _paint(g, x - w, x + w, by - 0.045, by + 0.045, z + 0.001)
        _paint(g, x - 2.45, x + 2.45, fy - 0.045, fy + 0.045, z + 0.001)
        for u in (-2.45, 2.45):
            _paint(g, x + u - 0.045, x + u + 0.045, y0, y1, z + 0.002)
        angle = 0 if end < 0 else pi
        _arc(g, x, fy, 1.8, angle, angle + pi, 0.09, z + 0.003)
        center = y + end * 12.425
        arc_lo = angle - 0.067
        arc_hi = angle + pi + 0.067
        _arc(g, x, center, radius, arc_lo, arc_hi, 0.095, z, 38)
        limit = radius * cos(0.067)
        sy = center + end * radius * sin(0.067)
        for u in (-limit, limit):
            lo, hi = sorted((sy, by))
            _paint(g, x + u - 0.045, x + u + 0.045, lo, hi, z + 0.001)
    _arc(g, x, y, 1.8, 0, tau, 0.09, z + 0.002, 44)


def _hoop(g, x, y, end, ground=BASE, *, steel=OUTDOOR_GREEN, pad="#49745E"):
    # The cantilever starts behind the baseline and meets the rear of the board.
    stand = y + end * 15.22
    elbow = y + end * 14.57
    board = y + end * 12.80
    ring_y = y + end * 12.44
    rim_z = ground + 3.05
    g.box((x, stand, ground + 0.060), (0.43, 0.55, 0.14), "#A4A699")
    g.box((x, stand, ground + 0.73), (0.25, 0.25, 1.27), pad)
    g.beam((x, stand, ground + 0.08), (x, stand, ground + 2.60), 0.093, steel, n=8)
    g.beam((x, stand, ground + 2.52), (x, elbow, ground + 3.40), 0.092, steel, n=8)
    g.beam((x, elbow, ground + 3.40), (x, board + end * 0.026, ground + 3.40),
           0.084, steel, n=8)
    # Leave the glazing field visually open in the RGB export and retain the
    # board frame, mounting point and regulation target at their full size.
    frame, target = "#C3CFCA", "#DDE5DF"
    for u in (-0.875, 0.875):
        g.box((x + u, board, ground + 3.39), (0.050, 0.058, 1.05), frame)
    for z in (ground + 2.887, ground + 3.893):
        g.box((x, board, z), (1.70, 0.058, 0.044), frame)
    face = board - end * 0.047
    for u in (-0.295, 0.295):
        g.box((x + u, face, rim_z + 0.225), (0.033, 0.015, 0.45), target)
    for h in (0, 0.45):
        g.box((x, face, rim_z + h), (0.59, 0.015, 0.038), target)
    # A slim rear brace connects the target's mounting plate to the perimeter.
    for u in (-1, 1):
        g.beam((x, board + end * 0.035, ground + 3.40),
               (x + u * 0.848, board + end * 0.035, ground + 2.91), 0.022, steel, n=6)
    g.box((x, board, rim_z), (0.15, 0.11, 0.12), steel)
    rim = "#BB5532"
    g.beam((x, face + end * 0.015, rim_z), (x, ring_y + end * 0.222, rim_z),
           0.028, rim, n=8)
    rim_points = [(x + 0.229 * cos(tau * i / 24), ring_y + 0.229 * sin(tau * i / 24), rim_z)
                  for i in range(24)]
    net_points = [(x + 0.127 * cos(tau * (i + 0.5) / 12),
                   ring_y + 0.127 * sin(tau * (i + 0.5) / 12), rim_z - 0.40)
                  for i in range(12)]
    for i, point in enumerate(rim_points):
        g.beam(point, rim_points[(i + 1) % 24], 0.017, rim, n=6)
    for i, point in enumerate(net_points):
        for j in (2 * i, 2 * i + 1):
            g.beam(point, rim_points[j], 0.007, WHITE, n=4)
        g.beam(point, net_points[(i + 1) % 12], 0.007, WHITE, n=4)


def _tennis_lines(g, x, y):
    for half in (4.115, 5.485):
        for s in (-1, 1):
            u = x + s * half
            _paint(g, u - 0.036, u + 0.036, y - 11.885, y + 11.885, PAINT)
    for s in (-1, 1):
        v = y + s * 11.885
        _paint(g, x - 5.485, x + 5.485, v - 0.045, v + 0.045, PAINT + 0.001)
        v = y + s * 6.40
        _paint(g, x - 4.115, x + 4.115, v - 0.038, v + 0.038, PAINT + 0.001)
        a, b = sorted((y + s * 11.66, y + s * 11.86))
        _paint(g, x - 0.037, x + 0.037, a, b, PAINT)
    _paint(g, x - 0.037, x + 0.037, y - 6.40, y + 6.40, PAINT + 0.002)


def _tennis_net(g, x, y):
    half = 6.399

    def node(i, vertical):
        u = -1.0 + 2.0 * i / 24
        return (x + half * u, y, SURFACE + 0.045 + (0.87 + 0.15 * u * u) * vertical)

    for u in (x - half, x + half):
        g.cyl((u, y, BASE + 0.545), 0.046, 1.10, POST, n=8)
        g.cyl((u, y, BASE + 0.023), 0.098, 0.045, "#798A83", n=8)
    for i in range(24):
        g.beam(node(i, 1), node(i + 1, 1), 0.025, WHITE, n=6)
        g.beam(node(i, 0.02), node(i + 1, 0.02), 0.011, POST, n=4)
        g.beam(node(i + 1, 0.02), node(i + 1, 1), 0.010, POST, n=4)
        for v in (0.24, 0.50, 0.76):
            _wire(g, node(i, v), node(i + 1, v), 0.016, POST)


def _wire(g, a, b, width, color):
    # The offline viewer renders both sides of these planar wires.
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
    length = hypot(b[0] - a[0], b[1] - a[1])
    if length < 0.12:
        return
    panels = ceil(length / 3.1)

    def pt(distance, z):
        t = distance / length
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), z)

    lo, hi = BASE + 0.09, BASE + height - 0.05
    for i in range(int(omit_start), panels + 1 - int(omit_end)):
        u = length * i / panels
        g.beam(pt(u, BASE - 0.013), pt(u, BASE + height), 0.047, POST, n=8)
    for z in (lo, hi):
        g.beam(pt(0, z), pt(length, z), 0.026, POST, n=8)
    # Clip both families of diagonals to the rectangle. The knit is intentionally
    # coarser than close-up wire mesh so it stays readable in the flyover.
    span = hi - lo
    pitch = 0.40
    for i in range(ceil((length + span) / pitch)):
        offset = i * pitch - span
        left, right = max(0, offset), min(length, offset + span)
        for sign in (-1, 1):
            level = lo if sign > 0 else hi
            if right - left > 0.001:
                _wire(g, pt(left, level + sign * (left - offset)),
                      pt(right, level + sign * (right - offset)), 0.029, WIRE)


def _sign(g, x, y, title, angle=0):
    for u in (-1, 1):
        gx, gy = x + u * 0.97 * cos(angle), y + u * 0.97 * sin(angle)
        g.cyl((gx, gy, BASE + 0.53), 0.040, 1.09, POST, n=8)
    g.box((x, y, BASE + 1.01), (2.49, 0.12, 0.50), "#4D6D6B", angle)
    g.text(title, (x + 0.068 * sin(angle), y - 0.068 * cos(angle), BASE + 1.01),
           0.32, WHITE, angle)


def _bank(g, xs, ys, game, colors):
    surround, court, accent = colors
    x0, x1, y0, y1 = _bounds(xs, ys, game)
    basketball = game == "basket"
    g.group("球场基层与分色面层")
    _rect(g, x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, -0.018, BASE, surround)
    for x in xs:
        for y in ys:
            w, d = (7.58, 14.10) if basketball else (6.28, 12.55)
            _paint(g, x - w, x + w, y - d, y + d, SURFACE, court)
    divider = "#B4786A" if basketball else accent
    for x in ((a + b) / 2 for a, b in zip(xs, xs[1:])):
        _paint(g, x - 0.046, x + 0.046, y0 + 0.12, y1 - 0.12, BASE + 0.004, divider)
    if len(ys) == 2:
        _paint(g, x0 + 0.14, x1 - 0.14, -0.18, 0.18, BASE + 0.004, divider)
    g.group("标准球场划线")
    for x in xs:
        for y in ys:
            if basketball:
                _basket_lines(g, x, y, accent)
            else:
                _tennis_lines(g, x, y)

    g.group("篮架篮筐及球网" if basketball else "网柱张紧索及球网")
    for x in xs:
        for y in ys:
            if basketball:
                for end in (-1, 1):
                    _hoop(g, x, y, end)
            else:
                _tennis_net(g, x, y)

    g.group("拦球围网与开敞入口")
    high = 3.25 if basketball else 3.40
    side = 2.18 if basketball else 2.90
    end_gaps = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
    gaps = (end_gaps[len(end_gaps) // 2],)
    for y in (y0, y1):
        left = x0
        for entry in gaps:
            _fence(g, (left, y), (entry - 1.15, y), high)
            left = entry + 1.15
        _fence(g, (left, y), (x1, y), high)
    for x in (x0, x1):
        _fence(g, (x, y0), (x, -1.40), side, omit_start=True)
        _fence(g, (x, 1.40), (x, y1), side, omit_end=True)

    g.group("入口场名牌")
    _sign(g, gaps[0] - 2.65, y0 - 0.04, "篮球场" if basketball else "网球场")


def _bench(g, x, y, z, angle=0):
    for u in (-0.72, 0.72):
        dx, dy = u * cos(angle), u * sin(angle)
        g.box((x + dx, y + dy, z + 0.19), (0.12, 0.39, 0.38), POST, angle)
    for v in (-0.15, 0, 0.15):
        g.box((x - v * sin(angle), y + v * cos(angle), z + 0.414),
              (2.12, 0.131, 0.080), "#95785B", angle)


def _football_apron(g):
    g.group("L形基层与走道")
    g.poly(FOOTBALL_EDGES, -0.016, 0.050, "#929993")
    g.group("围网与五处入口")
    edges = FOOTBALL_EDGES + (FOOTBALL_EDGES[0],)
    for start, stop in zip(edges, edges[1:]):
        dx, dy = stop[0] - start[0], stop[1] - start[1]
        length = hypot(dx, dy)
        ux, uy = dx / length, dy / length
        gates = sorted((x - start[0]) * ux + (y - start[1]) * uy
                       for x, y in FOOTBALL_GATES
                       if min(start[0], stop[0]) <= x <= max(start[0], stop[0])
                       and min(start[1], stop[1]) <= y <= max(start[1], stop[1]))
        left = 0
        for right, after in [(d - 1.15, d + 1.15) for d in gates] + [(length, length)]:
            a = (start[0] + left * ux, start[1] + left * uy)
            b = (start[0] + right * ux, start[1] + right * uy)
            _fence(g, a, b, 2.45 if dy else 3.10, omit_start=(left == 0))
            left = after


def _fitness(g):
    g.group("绿色面层")
    _rect(g, -8.0, 12.8, 307.2, 325.1, -0.015, 0.044, "#658B67")
    g.group("单双杠")
    for x, y, heights in ((-2.6, 315.0, (2.20, 1.80)), (4.8, 317.8, (2.05, 1.65))):
        for i, height in enumerate(heights):
            x0 = x + 2 * i
            g.beam((x0, y, height), (x0 + 2, y, height), 0.031, "#ADBAB1", n=8)
        for i, height in enumerate((heights[0], max(heights), heights[1])):
            g.beam((x + 2 * i, y, 0.04), (x + 2 * i, y, height + 0.07), 0.057, OUTDOOR_GREEN, n=8)
    for y in (321.1, 321.68):
        g.beam((0.0, y, 1.52), (2.8, y, 1.52), 0.034, "#ADBAB1", n=8)
        for x in (0.14, 2.66):
            g.cyl((x, y, 0.76), 0.052, 1.48, OUTDOOR_GREEN, n=8)


def _north_small_pitches(c):
    c.put(6, "北区小足球场", (0, 0), _football_apron)
    c.reserve(38.75, 286.2, 87.0, 40.1)
    c.reserve(69.5, 322.9, 25.5, 34.4)
    length, width = NORTH_SMALL_PITCH_SIZE
    half_width, half_length = width / 2 + 1.50, length / 2 + 2.05
    for i, center in enumerate(FOOTBALL_CENTERS, 1):
        c.put(6, f"北区小足球场 · 第{i}场", center, build_north_small_pitch, pi / 2)
        # check_site interprets these bounds as XY offsets from center.
        c.stats[-1].update(courts=1, court_bounds=[-half_width, -half_length, half_width, half_length])
    c.put(6, "北区小足球场旁单杠区", (0, 0), _fitness)
    c.reserve(2.4, 316.15, 21.6, 18.7)


def _south_tennis(g):
    """Four red/green courts in the south-life sports forecourt.

    The 38 panorama shows a continuous tennis bank, a tall perimeter fence and
    an orange service wall. Keep the bank clear of the dining envelopes and
    transverse service roads.
    """
    _bank(g, SOUTH_TENNIS_XS, SOUTH_TENNIS_YS, "tennis",
          ("#4D806B", "#A65D52", "#B4786A"))
    g.group("南区网球场 · 橙红挡墙与入口长椅")
    g.box((0, 14.95, 2.42), (59.0, .46, 4.72), "#B45F49")
    g.box((0, 15.21, 4.88), (59.2, .08, .10), "#D0B09A")
    for x in (-25.0, -8.4, 8.4, 25.0):
        g.beam((x, 15.10, .20), (x, 15.10, 5.42), .036, "#4B5D5B", n=6)
    for x in (-24.0, 0.0, 24.0):
        _bench(g, x, -15.95, BASE, pi / 2)


def _strip(g, a, b, width, top=PAVING, z=0.036):
    length = hypot(b[0] - a[0], b[1] - a[1])
    nx = -width * (b[1] - a[1]) / (2 * length)
    ny = width * (b[0] - a[0]) / (2 * length)
    g.poly([(a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny),
            (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)], -0.018, z, top)


def _joined_strip(g, a, b, c, width):
    def normal(start, stop):
        dx, dy = stop[0] - start[0], stop[1] - start[1]
        length = hypot(dx, dy)
        return -dy / length, dx / length

    n0, n1 = normal(a, b), normal(b, c)
    scale = 1 / (1 + n0[0] * n1[0] + n0[1] * n1[1])
    mid = ((n0[0] + n1[0]) * scale, (n0[1] + n1[1]) * scale)
    edges = list(zip((a, b, c), (n0, mid, n1)))
    g.poly([(x + sign * width / 2 * u, y + sign * width / 2 * v)
            for sign, side in ((1, edges), (-1, reversed(edges)))
            for (x, y), (u, v) in side], -0.018, 0.041, PAVING)


def _landings(c):
    g = G(c.c[6], "体育场间步行与绿化")
    nursery = Nursery(c.c[11])

    def bed(x, y, w, d, trees):
        _rect(g, x - w / 2, x + w / 2, y - d / 2, y + d / 2, -0.010, 0.046, "#72865B")
        c.reserve(x, y, w + 1.0, d + 1.0)
        for tx, ty, height, kind in trees:
            nursery.plant(tx, ty, height, kind, z=0.040)

    g.group("南区看台后廊与两端入口铺地")
    _rect(g, -75.15, -66.62, -52, 51, -0.014, 0.039, PAVING)
    _rect(g, 63.25, 65.36, -47, 47, -0.014, 0.040, WALK_WARM)
    _strip(g, (-72.1, -51.9), (-72.1, -73.0), 2.55, WALK_WARM)
    _strip(g, (-47.6, -73.0), (-55.0, -77.0), 2.55, WALK_WARM)
    _strip(g, (64.3, -46.9), (64.3, -66.2), 2.08, WALK_WARM)
    _strip(g, (64.3, -66.1), (59.0, -74.5), 2.08, WALK_WARM)
    _strip(g, (40.5, -79.5), (49.0, -83.0), 2.55, WALK_WARM)
    _strip(g, (0.0, -99.45), (0.0, -92.35), 6.4)
    _strip(g, (0.0, 92.35), (0.0, 92.93), 6.4)
    _strip(g, (-1.2, -175.5), (-1.2, -116.4), 2.15)
    c.reserve(57.75, 0, 16.50, 128.0)
    c.reserve(-71.0, -0.5, 9.0, 104.0)
    c.reserve(-72.1, -62.5, 3.6, 22.0)
    c.reserve(-51.3, -75.0, 9.0, 6.0)
    c.reserve(63.3, -59.7, 4.0, 27.8)
    c.reserve(45.0, -81.3, 10.4, 5.4)
    c.reserve(0, -96.1, 7, 7.8)
    c.reserve(-1.2, -146.0, 3.8, 60.8)

    g.group("南区体育馆与泳场之间的树池")
    bed(2.0, -147.6, 2.70, 47.0, tuple(
        (2.1, y, h, "broad") for y, h in ((-166.2, 4.1), (-151.6, 4.4), (-137.7, 4.1), (-129.5, 3.9))
    ))
    for x, y, w in ((-68.2, -62.3, 4.4), (-70.8, 61.5, 5.4),
                    (60.1, -57.9, 5.4), (62.0, 57.3, 5.4)):
        bed(x, y, w, 12.2, ((x, y - 2.25, 5.1, "broad"), (x + 0.35, y + 2.65, 1.05, "bush")))

    g.group("北区半圆入口及球场间步行带")
    g.poly([(90, 358.7), (108, 362.3), (141, 364.0), (144, 372.5), (107, 366.4), (89.2, 362.5)],
           -0.012, 0.035, PAVING)
    c.reserve(117.5, 366.0, 47.0, 14.5)

    g.group("北区球场入口平层步行轴")
    for a, b, width in (
        ((45.5, 260.65), (45.0, 266.4), 2.25),
        ((82.0, FOOTBALL_LOWER_Y), (86.1, FOOTBALL_LOWER_Y), 2.25),
        ((82.0, 322.0), (86.1, 322.0), 2.25),
        ((-13.31, FOOTBALL_LOWER_Y), (-4.5, FOOTBALL_LOWER_Y), 2.25),
        ((-11.9, 316.15), (-7.7, 316.15), 2.25),
        ((12.8, 322.0), (21.96, 322.0), 2.25),
        ((52.04, 322.0), (57.0, 322.0), 2.25),
    ):
        _strip(g, a, b, width, PAVING, z=0.041)
        c.reserve((a[0] + b[0]) / 2, (a[1] + b[1]) / 2,
                  abs(a[0] - b[0]) + width + 0.5, abs(a[1] - b[1]) + width + 0.5)
    _joined_strip(g, (54.7, 323.125), (54.7, 338.3), (51.5, 340.81), 2.12)
    c.reserve(53.25, 332.1, 6.4, 21.5)
    windcourt_mid = windcourt_xy(0, -30.0)
    _joined_strip(g, (65.0, 410.0), windcourt_mid, ENTRY_TOE, 2.90)
    # Keep both bends in the authored path graph. The visible strip existed
    # before the report recorded it, which made the map and walking audit stop
    # at the tennis courts.
    c.paths.extend([
        ((65.0, 410.0), windcourt_mid, 2.10),
        (windcourt_mid, ENTRY_TOE, 2.10),
    ])
    _strip(g, (44.0, 408.0), (65.0, 410.0), 3.20, PAVING, z=0.041)
    c.paths.append(((44.0, 408.0), (65.0, 410.0), 3.20))
    c.reserve(59.5, 424.4, 15.8, 32.0)

    g.group("树带与外侧候场座凳")
    for x, y, h in ((-8.6, 276, 3.8), (-8.1, 299, 4.2),
                    (16.5, 334.5, 4.6), (111.3, 355.2, 5.3), (122.5, 355.0, 5.6)):
        bed(x, y, 3.4, 3.8, ((x, y, h, "broad"), (x + 0.68, y + 0.91, 0.62, "bush")))
    for x, y, h in ((220.0, 371.3, 4.3), (233.8, 390.1, 4.9),
                    (246.0, 409.2, 4.2), (259.3, 430.0, 5.0)):
        bed(x, y, 3.6, 4.0, ((x, y, h, "broad"), (x + 0.84, y - 0.68, 0.82, "bush")))
    for x, y in ((-72.45, -39), (-72.45, 32)):
        _bench(g, x, y, 0.039, pi / 2)
    for y in (282.5, 291.0):
        _rect(g, -8.00, -6.70, y - 1.37, y + 1.37, -0.012, 0.035, WALK_WARM)
        _bench(g, -7.35, y, 0.035, pi / 2)
    g.finish()
    c.plants.n += nursery.n


def build(c):
    """Replace the legacy outdoor court loops. Call after facilities, before landscape."""
    c.put(6, "南区网球场", SOUTH_TENNIS_CENTER, _south_tennis)
    c.stats[-1].update(kind="field", width=63.08, depth=31.30, floors=0, courts=4,
                       court_bounds=[-31.04, -15.65, 31.04, 15.65])
    c.reserve(*SOUTH_TENNIS_CENTER, 63.08, 31.30)
    for name, center, xs, ys, game, colors in BANKS:
        c.put(6, name, center, lambda g: _bank(g, xs, ys, game, colors))
        x0, x1, y0, y1 = _bounds(xs, ys, game)
        c.stats[-1].update(courts=len(xs)*len(ys), court_bounds=[x0-.12,y0-.12,x1+.12,y1+.12])
        c.reserve(*center, x1 - x0 + 0.50, y1 - y0 + 0.50)
    _north_small_pitches(c)
    _landings(c)
