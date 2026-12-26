"""Outdoor courts and small landscape connections for the two sports precincts."""

from math import ceil, cos, hypot, pi, sin, tau

from geo import G
from planting import Nursery
from sports import WHITE, _arc, _paint, _rect


BASE = 0.063
SURFACE = 0.074
PAINT = 0.081
WIRE = "#2E3C35"
POST = "#33463D"
PAVING = "#A6A99C"
WALK_WARM = "#AFA99A"
COURT_RED = "#C4362A"
OUTDOOR_GREEN = "#284A3B"
# Keep the tennis bank in the clear south-life forecourt. This clears the
# transverse service roads and the nearby dining envelopes.
SOUTH_TENNIS_CENTER = (134.0, -190.0)
SOUTH_TENNIS_XS = (-24.0, -8.0, 8.0, 24.0)
SOUTH_TENNIS_YS = (0.0,)

# 5 x 3 = 15 courts, long axis along Y, col pitch 18 m and row pitch 31 m.
# Local bounds map to the satellite fence rectangle X[-8.5,86.5], Y[162,262].
OUTDOOR_BASKET_CENTER = (39.5, 212.5)
OUTDOOR_BASKET_ANGLE = 0.0
OUTDOOR_BASKET_XS = (-36.0, -18.0, 0.0, 18.0, 36.0)
OUTDOOR_BASKET_YS = (-31.0, 0.0, 31.0)
OUTDOOR_BASKET_BOUNDS = (-48.0, 47.0, -50.5, 49.5)
# Fence openings (world) verified in verified_roads.json.
OUTDOOR_BASKET_SIDE_OPENING_YS = (197.0, 228.0)
OUTDOOR_BASKET_SOUTH_OPENING_X = 39.5
OUTDOOR_BASKET_GATE_HALF = 2.0
OUTDOOR_FENCE_HEIGHT = 5.8
OUTDOOR_FENCE_TOP = "#46544C"
BANKS = (
    ("北区室外篮球场", OUTDOOR_BASKET_CENTER,
     OUTDOOR_BASKET_XS, OUTDOOR_BASKET_YS,
     "basket", ("#C4362A", "#2E875B", "#297A51")),
)


def _bounds(xs, ys, game):
    padding = 8.32 if game == "basket" else 7.04
    return min(xs) - padding, max(xs) + padding, min(ys) - 15.65, max(ys) + 15.65


def _basket_lines(g, x, y, key, z=PAINT, *, half_width=7.5, key_paint=None):
    w, length, radius = half_width, 14.0, min(6.75, half_width * .90)
    key_paint = key_paint or key
    _paint(g, x - w, x + w, y - 0.045, y + 0.045, z)
    for u in (-w, w):
        _paint(g, x + u - 0.045, x + u + 0.045, y - length, y + length, z)
    for end in (-1, 1):
        by = y + end * length
        fy = y + end * 8.20
        y0, y1 = sorted((by, fy))
        _paint(g, x - 2.45, x + 2.45, y0, y1, z - 0.004, key_paint)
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


def _hoop(g, x, y, end, ground=BASE, *, steel=OUTDOOR_GREEN, pad="#355E49"):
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


def _fence(g, a, b, height, *, omit_start=False, omit_end=False, top_color=None):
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
    if top_color is not None:
        g.beam(pt(0, BASE + height), pt(length, BASE + height), 0.055, top_color, n=4)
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


def _fenced_edge(g, a, b, opening_centers, height, half_gap, top_color):
    length = hypot(b[0] - a[0], b[1] - a[1])
    cuts = sorted(max(half_gap, min(length - half_gap, d)) for d in opening_centers)
    intervals = []
    cursor = 0.0
    for center in cuts:
        start, stop = center - half_gap, center + half_gap
        if start - cursor > 0.15:
            intervals.append((cursor, start))
        cursor = max(cursor, stop)
    if length - cursor > 0.15:
        intervals.append((cursor, length))
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    for s0, s1 in intervals:
        p0 = (a[0] + dx * s0, a[1] + dy * s0)
        p1 = (a[0] + dx * s1, a[1] + dy * s1)
        _fence(g, p0, p1, height, top_color=top_color)


def _sign(g, x, y, title, angle=0):
    for u in (-1, 1):
        gx, gy = x + u * 0.97 * cos(angle), y + u * 0.97 * sin(angle)
        g.cyl((gx, gy, BASE + 0.53), 0.040, 1.09, POST, n=8)
    g.box((x, y, BASE + 1.01), (2.49, 0.12, 0.50), "#4D6D6B", angle)
    g.text(title, (x + 0.068 * sin(angle), y - 0.068 * cos(angle), BASE + 1.01),
           0.32, WHITE, angle)


def _bank(g, xs, ys, game, colors, bounds=None):
    x0, x1, y0, y1 = bounds if bounds is not None else _bounds(xs, ys, game)
    basketball = game == "basket"
    g.group("球场基层与分色面层")
    if basketball:
        red, court, outer = colors
        fx, fy = (x0 + x1) / 2, (y0 + y1) / 2
        _rect(g, x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, -0.018, BASE, outer)
        _paint(g, fx - 45.5, fx + 45.5, fy - 47.5, fy + 47.5, BASE + 0.004, red)
        for x in xs:
            for y in ys:
                _paint(g, x - 7.5, x + 7.5, y - 14.0, y + 14.0, SURFACE, court)
    else:
        surround, court, accent = colors
        _rect(g, x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, -0.018, BASE, surround)
        for x in xs:
            for y in ys:
                _paint(g, x - 6.28, x + 6.28, y - 12.55, y + 12.55, SURFACE, court)
        for x in ((a + b) / 2 for a, b in zip(xs, xs[1:])):
            _paint(g, x - 0.046, x + 0.046, y0 + 0.12, y1 - 0.12, BASE + 0.004, accent)
        for y in ((a + b) / 2 for a, b in zip(ys, ys[1:])):
            _paint(g, x0 + 0.14, x1 - 0.14, y - 0.18, y + 0.18, BASE + 0.004, accent)
    g.group("标准球场划线")
    for x in xs:
        for y in ys:
            if basketball:
                _basket_lines(g, x, y, red)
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
    if basketball:
        side_dist = [wy - OUTDOOR_BASKET_CENTER[1] - y0
                     for wy in OUTDOOR_BASKET_SIDE_OPENING_YS]
        for x in (x0, x1):
            _fenced_edge(g, (x, y0), (x, y1), side_dist,
                         OUTDOOR_FENCE_HEIGHT, OUTDOOR_BASKET_GATE_HALF,
                         OUTDOOR_FENCE_TOP)
        south_dist = [OUTDOOR_BASKET_SOUTH_OPENING_X - OUTDOOR_BASKET_CENTER[0] - x0]
        _fenced_edge(g, (x0, y0), (x1, y0), south_dist,
                     OUTDOOR_FENCE_HEIGHT, OUTDOOR_BASKET_GATE_HALF,
                     OUTDOOR_FENCE_TOP)
        _fence(g, (x0, y1), (x1, y1), OUTDOOR_FENCE_HEIGHT,
               top_color=OUTDOOR_FENCE_TOP)

        g.group("球场高杆照明灯")
        pole_sites = (
            (-45.8, -47.2), (44.8, -47.2), (-45.8, 46.2), (44.8, 46.2),
            (-45.8, -15.5), (-45.8, 15.5), (44.8, -15.5), (44.8, 15.5),
        )
        for px, py in pole_sites:
            _court_high_mast(g, px, py)

        g.group("入口场名牌")
        _sign(g, south_dist[0] + x0 - 4.8, y0 - 0.04, "篮球场")
    else:
        high, side = 3.40, 2.90
        end_gaps = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
        gaps = (end_gaps[len(end_gaps) // 2],)
        for y in (y0, y1):
            left = x0
            for entry in gaps:
                _fence(g, (left, y), (entry - 1.15, y), high)
                left = entry + 1.15
            _fence(g, (left, y), (x1, y), high)
        row_gaps = [(a + b) / 2 for a, b in zip(ys, ys[1:])]
        edges = [y0, *(value for gap in row_gaps for value in (gap - 1.40, gap + 1.40)), y1]
        runs = list(zip(edges[::2], edges[1::2]))
        for x in (x0, x1):
            for index, (a, b) in enumerate(runs):
                _fence(g, (x, a), (x, b), side,
                       omit_start=index == 0, omit_end=index == len(runs) - 1)
        g.group("入口场名牌")
        _sign(g, gaps[0] - 2.65, y0 - 0.04, "网球场")


def _court_high_mast(g, x, y, height=15.6):
    """Tapered 15.6 m floodlight mast with twin-row LED lamp array."""
    fx, fy = -x, -y
    length = hypot(fx, fy)
    fx, fy = fx / length, fy / length
    tx, ty = -fy, fx
    g.box((x, y, .19), (.85, .85, .38), PAVING)
    for z0, z1, r in ((.36, 6.2, .20), (6.2, 11.2, .16), (11.2, height, .12)):
        g.cyl((x, y, (z0 + z1) / 2), r, z1 - z0, "#B4BCBE", n=12)
    for row in (0, 1):
        z = height - .18 + row * .42
        arm = 1.35 - row * .12
        g.beam((x - tx * arm + fx * row * .24, y - ty * arm + fy * row * .24, z),
               (x + tx * arm + fx * row * .24, y + ty * arm + fy * row * .24, z), .055, POST, n=8)
        for off in (-1.05, -.35, .35, 1.05):
            lx = x + tx * off + fx * (.08 + row * .24)
            ly = y + ty * off + fy * (.08 + row * .24)
            g.box((lx, ly, z + .10), (.42, .30, .24), "#3A454A")
            g.box((lx + fx * .10, ly + fy * .10, z + .10), (.32, .32, .17), "#F0F1E4")


def _bench(g, x, y, z, angle=0, *, length=2.12, color="#95785B"):
    for u in (-length * 0.34, length * 0.34):
        dx, dy = u * cos(angle), u * sin(angle)
        g.box((x + dx, y + dy, z + 0.19), (0.12, 0.39, 0.38), POST, angle)
    for v in (-0.15, 0, 0.15):
        g.box((x - v * sin(angle), y + v * cos(angle), z + 0.414),
              (length, 0.131, 0.080), color, angle)


def _south_tennis(g):
    """Four red/green courts in the south-life sports forecourt.

    The 38 panorama shows a continuous tennis bank, a tall perimeter fence and
    an orange service wall. Keep the bank clear of the dining envelopes and
    transverse service roads.
    """
    _bank(g, SOUTH_TENNIS_XS, SOUTH_TENNIS_YS, "tennis",
          ("#586C42", "#B24735", "#BD4D39"))
    g.group("南区网球场 · 红棕挡墙与入口长椅")
    g.box((5.0, 16.15, 2.10), (38.0, .46, 4.20), "#B5503D")
    g.box((5.0, 16.15, 4.25), (38.3, .62, .18), "#D8D2C4")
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
    _rect(g, 68.2, 69.8, -47, 47, -0.014, 0.040, WALK_WARM)
    _strip(g, (-72.1, -51.9), (-72.1, -73.0), 2.55, WALK_WARM)
    _strip(g, (-47.6, -73.0), (-55.0, -77.0), 2.55, WALK_WARM)
    _strip(g, (64.3, -46.9), (64.3, -66.2), 2.08, WALK_WARM)
    _strip(g, (64.3, -66.1), (59.0, -74.5), 2.08, WALK_WARM)
    _strip(g, (40.5, -79.5), (49.0, -83.0), 2.55, WALK_WARM)
    _strip(g, (0.0, -99.45), (0.0, -92.35), 6.4)
    _strip(g, (0.0, 92.35), (0.0, 92.93), 6.4)
    _strip(g, (-1.2, -175.5), (-1.2, -116.4), 2.15)
    c.reserve(59.5, 0, 21.0, 136.0)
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

    # Wind-court approaches are handled by northroads P18-P23 only; the old
    # isolated (78,528)->ENTRY_TOE spur crossed unbuilt lawn/skirt space.

    g.group("树带与外侧候场座凳")
    for x, y, h in ((111.3, 355.2, 5.3), (122.5, 355.0, 5.6)):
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
    c.stats[-1].update(kind="field", width=63.08, depth=32.90, floors=0, courts=4,
                       court_bounds=[-31.04, -15.65, 31.04, 15.65])
    c.reserve(*SOUTH_TENNIS_CENTER, 63.08, 33.60)
    for name, center, xs, ys, game, colors in BANKS:
        angle = OUTDOOR_BASKET_ANGLE if name == "北区室外篮球场" else 0
        bounds = OUTDOOR_BASKET_BOUNDS if name == "北区室外篮球场" else None
        c.put(6, name, center,
              lambda g, xs=xs, ys=ys, game=game, colors=colors, bounds=bounds:
              _bank(g, xs, ys, game, colors, bounds), angle)
        x0, x1, y0, y1 = bounds if bounds is not None else _bounds(xs, ys, game)
        c.stats[-1].update(courts=len(xs)*len(ys),
                           court_bounds=[x0-.12,y0-.12,x1+.12,y1+.12],
                           court_angle=angle)
        c.reserve(*center, x1 - x0 + 0.50, y1 - y0 + 0.50)
    _landings(c)
