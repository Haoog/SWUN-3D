"""梦云湖，西南民族大学航空港校区南区。

湖心圆台为局部原点，+x 沿校园东西轴，+y 沿南北轴。单位米。
岸线取自卫星影像并以 2026 春季航拍互校。剖面与标高为模型值。
"""

from math import asin, atan2, ceil, cos, hypot, pi, radians, sin, tau
from random import Random


WATER = "#3B5443"
WATER_Z = 0.11
GRASS = "#89AA65"
STONE = "#CFCDC2"
TRIM = "#C0BBAE"
WOOD = "#7E352A"
WOOD_LIGHT = "#934034"
WOOD_DARK = "#62281F"
PLATFORM_RADIUS = 9.45
PLATFORM_TOP = 1.01
DECK_TOP = 0.99
PATH_TOP = 0.13
PATH_WIDTH = 1.85
MONUMENT_CENTER = (-51.0, 5.8)
MONUMENT_TOP = 19.35
MONUMENT_STAIR_WIDTH = 8.5

# 开口方向、桥总宽。北桥偏西过水，东桥过石岸后再转向校园步道。
BRIDGES = (
    ("南栈桥", radians(-98), 3.05),
    ("北栈桥", radians(93.4), 2.95),
    ("东栈桥", radians(0.6), 2.85),
)
_LANDINGS = ((-4.8, -67.6), (0.1, 59.8), (64.5, 8.85))

# 逆时针。原图东岸局部藏于垂柳下，控制点在可见水缘间平滑插值。
SHORE_CONTROL = (
    (48.7, 0.5), (49.2, 11.1), (46.5, 23.4), (42.8, 33.5),
    (34.2, 38.2), (24.6, 42.6), (16.3, 47.3), (7.3, 50.7),
    (-3.5, 51.4), (-11.2, 45.0), (-17.6, 36.8), (-26.6, 26.1),
    (-28.4, 19.7), (-31.9, 15.5), (-30.1, 11.5), (-27.5, 5.7),
    (-28.3, 0.5), (-34.1, -5.0), (-41.4, -8.0), (-50.4, -11.15),
    (-53.8, -13.9), (-51.4, -21.2), (-46.8, -30.9), (-40.9, -38.4),
    (-31.6, -44.8), (-21.3, -51.0), (-13.7, -54.2), (-6.6, -54.7),
    (3.7, -54.0), (13.1, -51.2), (22.1, -45.0), (29.9, -34.8),
    (34.9, -23.9), (39.1, -13.2), (42.9, -5.8),
)

# 这里只提供树位，树冠与树种模型由共用苗圃提供。
# 东口两侧是临水柳群，北岸留桥口与楼前视廊，碑座东侧以草坪为主。
TREES = [
    (52.2, -3.8, 8.3, "willow"), (50.5, -9.5, 8.7, "willow"),
    (46.1, -16.6, 8.2, "willow"), (40.8, -26.2, 7.8, "willow"),
    (55.4, -18.9, 9.0, "broad"), (49.3, -30.7, 8.9, "broad"),
    (50.8, 9.1, 8.5, "willow"), (50.8, 15.2, 8.9, "willow"),
    (47.8, 24.6, 8.6, "willow"), (45.5, 33.8, 8.0, "willow"),
    (61.5, 16.2, 9.5, "broad"), (58.7, 28.1, 9.2, "broad"),
    (42.4, 42.5, 8.7, "broad"), (33.9, 47.6, 9.2, "broad"),
    (28.1, 52.8, 9.7, "broad"), (16.6, 56.6, 8.3, "broad"),
    (10.0, 58.5, 7.3, "broad"), (-12.2, 54.2, 7.8, "broad"),
    (-18.8, 50.9, 8.6, "broad"), (-24.8, 44.7, 8.3, "willow"),
    (-32.8, 36.9, 8.2, "broad"), (-40.1, 29.8, 7.4, "broad"),
    (-49.1, 24.7, 9.2, "broad"), (-58.3, 17.8, 9.6, "broad"),
    (-65.5, 9.0, 8.8, "broad"), (-62.8, -3.0, 9.0, "broad"),
    (-62.4, -19.8, 8.7, "willow"), (-60.3, -29.9, 9.0, "broad"),
    (-52.1, -39.5, 8.0, "willow"), (-42.2, -48.2, 8.8, "broad"),
    (-32.4, -55.4, 8.2, "willow"), (-22.1, -60.8, 8.7, "broad"),
    (-14.8, -61.2, 7.5, "willow"), (3.2, -60.8, 8.1, "broad"),
    (11.6, -59.0, 7.4, "willow"), (20.6, -54.9, 8.9, "broad"),
    (30.0, -46.8, 8.2, "willow"), (37.1, -39.1, 8.7, "broad"),
]


def _shoreline():
    rim = []
    count = len(SHORE_CONTROL)
    for i in range(count):
        a, b, c, d = (SHORE_CONTROL[j % count] for j in range(i - 1, i + 3))
        for j in range(5):
            t = j / 5
            rim.append(tuple(
                0.5 * (2 * y + (z - x) * t
                       + (2 * x - 5 * y + 4 * z - w) * t**2
                       + (3 * y - x - 3 * z + w) * t**3)
                for x, y, z, w in zip(a, b, c, d)
            ))
    return rim


def _bank_loop(rim, distance):
    """小尺度按岸线法向找坡，草地加宽时沿湖心射线展开。"""
    result = []
    stone_edge = min(distance, 0.92)
    lawn_offset = distance - stone_edge
    for i, (x, y) in enumerate(rim):
        a, b = rim[i - 1], rim[(i + 1) % len(rim)]
        dx, dy = x - a[0], y - a[1]
        ex, ey = b[0] - x, b[1] - y
        p, q = hypot(dx, dy), hypot(ex, ey)
        ux, uy = dy / p, -dx / p
        vx, vy = ey / q, -ex / q
        scale = stone_edge / (1 + ux * vx + uy * vy)
        px, py = x + (ux + vx) * scale, y + (uy + vy) * scale
        radial = 1 + lawn_offset / hypot(px, py)
        result.append((px * radial, py * radial))
    return result


def _path_loop(rim, lane_offset):
    """在碑前凸岸留出成片草坪，东岸柳廊保持较窄的带状步道。"""
    points = []
    for (x, y), (px, py) in zip(rim, _bank_loop(rim, 0.92)):
        angle = atan2(y, x)
        west_nose = max(0.0, cos(angle - radians(165))) ** 16
        north_green = max(0.0, sin(angle)) ** 4
        east_willows = max(0.0, cos(angle)) ** 6
        setback = 4.65 + 6.8 * west_nose + 0.85 * north_green - 1.25 * east_willows
        scale = 1 + (setback + lane_offset - 0.92) / hypot(px, py)
        points.append((px * scale, py * scale))
    return points


def walk_centerline():
    """给离线漫游用的环湖铺装中心线，XY 为湖心局部米制坐标。"""
    return _path_loop(_shoreline(), 0)


def _ring(g, inner, outer, z_inner, z_outer, color, *, accent=None, phase=0):
    n = len(inner)
    vertices = [(x, y, z_inner) for x, y in inner]
    vertices += [(x, y, z_outer) for x, y in outer]
    faces = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    if accent is None:
        g.mesh(vertices, faces, color)
        return
    picked = [(i + phase) % 13 in (2, 4, 8, 9) for i in range(n)]
    g.mesh(vertices, [f for f, alt in zip(faces, picked) if not alt], color)
    g.mesh(vertices, [f for f, alt in zip(faces, picked) if alt], accent)


def _circle(radius, n=96):
    return [_polar(radius, tau * i / n) for i in range(n)]


def _polar(radius, angle):
    return radius * cos(angle), radius * sin(angle)


def _lerp(a, b, t):
    return tuple(u + (v - u) * t for u, v in zip(a, b))


def _shore_distance(rim, angle):
    u, v = cos(angle), sin(angle)
    for a, b in zip(rim, rim[1:] + rim[:1]):
        side_a = u * a[1] - v * a[0]
        side_b = u * b[1] - v * b[0]
        if side_a <= 0 < side_b:
            x, y = _lerp(a, b, side_a / (side_a - side_b))
            radius = x * u + y * v
            if radius > 0:
                return radius
    raise ValueError("Bridge direction misses the shoreline")


class _Bridge:
    """同一中心线用于面层、栏杆、支座、坡道与离线导出。"""

    def __init__(self, spec, landing, rim):
        self.name, self.angle, self.width = spec
        self.axis = cos(self.angle), sin(self.angle)
        u, v = self.axis
        self.start = PLATFORM_RADIUS - 0.24
        self.shore = _shore_distance(rim, self.angle)
        self.end = landing[0] * u + landing[1] * v
        self.end_offset = -landing[0] * v + landing[1] * u
        # The ramps flatten before entering the crossing, not partway across
        # it. Each +distance follows the actual bank width at that abutment.
        setback = {"南栈桥": 3.36, "北栈桥": 4.03, "东栈桥": 1.59}[self.name]
        self.grade_end = self.shore + setback
        self.grade_start = self.grade_end - 10.18
        self.grade_z = PATH_TOP + (0.024 if self.name == "南栈桥" else 0.032)
        self.rail_end = self.shore + 1.2

    def yaw(self, distance):
        t = max(0.0, (distance - self.shore) / (self.end - self.shore))
        slope = self.end_offset * 2 * t / (self.end - self.shore)
        return self.angle + atan2(slope, 1)

    def point(self, distance, normal=0.0):
        u, v = self.axis
        t = max(0.0, (distance - self.shore) / (self.end - self.shore))
        shift = self.end_offset * t**2
        angle = self.yaw(distance)
        x = distance * u - shift * v - sin(angle) * normal
        y = distance * v + shift * u + cos(angle) * normal
        grade = max(0.0, min(1.0, (distance - self.grade_start) /
                             (self.grade_end - self.grade_start)))
        finish = max(0.0, (distance - self.grade_end) / (self.end - self.grade_end))
        end_z = PATH_TOP - 0.084
        return x, y, DECK_TOP - (DECK_TOP - self.grade_z) * grade - (self.grade_z - end_z) * finish

    def stations(self, pitch):
        breaks = (self.start, self.grade_start, self.shore, self.grade_end, self.end)
        stations = [self.start]
        for a, b in zip(breaks, breaks[1:]):
            count = ceil((b - a) / pitch)
            stations.extend(a + (b - a) * i / count for i in range(1, count))
            stations.append(b)
        return stations

    def rail_stations(self):
        count = ceil((self.rail_end - PLATFORM_RADIUS) / 1.65)
        return [PLATFORM_RADIUS + (self.rail_end - PLATFORM_RADIUS) * i / count
                for i in range(count + 1)]


def _bridges(rim):
    return [_Bridge(spec, landing, rim) for spec, landing in zip(BRIDGES, _LANDINGS)]


def bridge_layout():
    """栈桥断面参数可直接 JSON 序列化，按局部米制坐标返回。"""
    layout = []
    for bridge in _bridges(_shoreline()):
        def section(distance):
            return {
                "station": distance,
                "center": bridge.point(distance),
                "deck_edges": [bridge.point(distance, s * bridge.width / 2)
                               for s in (-1, 1)],
                "rail_bases": [bridge.point(distance, s * (bridge.width / 2 - 0.105))
                               for s in (-1, 1)],
            }

        layout.append({
            "name": bridge.name, "bearing_degrees": bridge.angle * 180 / pi,
            "width": bridge.width, "shore_station": bridge.shore,
            "grade_stations": [bridge.grade_start, bridge.grade_end],
            "grade_heights": [DECK_TOP, bridge.grade_z],
            "sections": [section(s) for s in bridge.stations(1.2)],
            "rail_sections": [section(s) for s in bridge.rail_stations()],
        })
    return layout


def _water(g, rim):
    # 外缘进入水下岸脚，保持上向法线及连续边界供三个渲染端共用。
    edge = _bank_loop(rim, 0.19)
    n = len(edge)
    rings = 8
    vertices = [(0, 0, WATER_Z)]
    vertices.extend((x * j / rings, y * j / rings, WATER_Z)
                    for j in range(1, rings + 1) for x, y in edge)
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for j in range(rings - 1):
        base = 1 + j * n
        faces.extend((base + i, base + i + n, base + (i + 1) % n + n,
                      base + (i + 1) % n) for i in range(n))
    g.group("梦云湖水面")
    g.mesh(vertices, faces, WATER)


def _at_landing(bridges, x, y):
    for bridge in bridges:
        u, v = bridge.axis
        if x * u + y * v > 42.0 and abs(x * v - y * u) < 5.3:
            return bridge
    return None


def _landing_cut(bridge, x, y):
    u, v = bridge.axis
    station = x * u + y * v
    px, py, deck = bridge.point(station)
    yaw = bridge.yaw(station)
    offset = abs((y - py) * cos(yaw) - (x - px) * sin(yaw))
    t = max(0.0, min(1.0, (offset - bridge.width / 2 - 0.08) / 0.87))
    return deck - 0.04, t * t * (3 - 2 * t)


def _landing_bank_strip(g, inner, outer, lower, upper, color, bridges, *, fixed_outer=False):
    inner_vertices, outer_vertices = [], []
    for i in range(len(inner)):
        j = (i + 1) % len(inner)
        # Subdivide only the landing vicinity, preserving the remainder of the band.
        nearby = _at_landing(bridges, *inner[i]) or _at_landing(bridges, *inner[j])
        pieces = 8 if nearby else 1
        for k in range(pieces):
            rings = ((inner, lower, inner_vertices, False), (outer, upper, outer_vertices, fixed_outer))
            for band, z, vertices, fixed in rings:
                x, y = _lerp(band[i], band[j], k / pieces)
                cut, blend = _landing_cut(nearby, x, y) if nearby and not fixed else (z, 1.0)
                vertices.append((x, y, min(cut, z) * (1 - blend) + z * blend))
    n = len(inner_vertices)
    faces = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    g.mesh(inner_vertices + outer_vertices, faces, color)


def _banks(g, rim, rng, bridges):
    _water(g, rim)
    toe, face, cap = (_bank_loop(rim, d) for d in (-0.18, 0.71, 0.92))
    path_inner = _path_loop(rim, -PATH_WIDTH / 2 - 0.13)
    path_left = _path_loop(rim, -PATH_WIDTH / 2)
    path_right = _path_loop(rim, PATH_WIDTH / 2)
    path_outer = _path_loop(rim, PATH_WIDTH / 2 + 0.13)
    lawn_outer = _path_loop(rim, PATH_WIDTH / 2 + 4.1)
    loops = (
        (toe, -0.125, "", ""),
        (face, 0.375, "石砌缓坡", "#B8B4A5"),
        (cap, 0.432, "浅灰压顶", "#CCC9BB"),
        (path_inner, PATH_TOP + 0.024, "临水草坡", GRASS),
        (path_left, PATH_TOP, "步道内缘石", "#B9B5A7"),
        (path_right, PATH_TOP, "红灰环湖步道", "#A28A8B"),
        (path_outer, PATH_TOP + 0.012, "步道外缘石", "#B8B4A6"),
        (lawn_outer, 0.007, "湖畔草地", GRASS),
    )
    for i, ((inner, bottom, _, _), (outer, top, name, color)) in enumerate(zip(loops, loops[1:])):
        g.group(name)
        if i < 3:
            _landing_bank_strip(g, inner, outer, bottom, top, color, bridges, fixed_outer=i == 2)
        else:
            _ring(g, inner, outer, bottom, top, color)

    g.group("驳岸嵌卵石")
    palette = ("#A6A195", "#B3AEA1", "#C2BDAF", "#CEC8B8")
    for i, a in enumerate(toe):
        j = (i + 1) % len(rim)
        b = toe[j]
        # Two staggered courses keep the visible embankment texture while
        # avoiding the former three-course pebble overdraw along every bank
        # segment.
        count = ceil(hypot(b[0] - a[0], b[1] - a[1]) / 0.72)
        for across in (0.58,):
            for k in range(count):
                t = (k + rng.uniform(0.30, 0.70)) / count
                f = across + rng.uniform(-0.034, 0.034)
                along = rng.uniform(0.28, 0.46) / count
                slopewise = rng.uniform(0.074, 0.139)

                def surface(u, v, lift):
                    x, y = _lerp(_lerp(a, b, u), _lerp(face[i], face[j], u), v)
                    return x, y, -0.125 + 0.5 * v + lift

                # Low facets track the embankment's slope so none stand out
                # of the mortar like detached spheres.
                corners = []
                phase = rng.uniform(0, tau)
                for corner in range(5):
                    angle = phase + tau * corner / 5
                    u = max(0.001, min(0.999, t + along * cos(angle)))
                    v = f - slopewise * sin(angle)
                    corners.append(surface(u, v, 0.006))
                x, y, z = center = surface(t, f, rng.uniform(0.020, 0.044))
                color = rng.choice(palette)
                nearby = _at_landing(bridges, x, y)
                if nearby:
                    cut, blend = _landing_cut(nearby, x, y)
                    if blend < 0.999 and cut < z + 0.045:
                        continue
                g.mesh([center, *corners],
                       [(0, corner + 1, (corner + 1) % 5 + 1) for corner in range(5)],
                       color)


def _shift(point, dz):
    return *point[:2], point[2] + dz


def _rect_rail(g, a, b, width, height, color):
    x, y, _ = a
    dx, dy = b[0] - x, b[1] - y
    length = hypot(dx, dy)
    ox, oy = -dy / length * width / 2, dx / length * width / 2
    loop = [(x + side * ox, y + side * oy, z + lift * height / 2)
            for x, y, z in (a, b) for side, lift in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g.mesh(loop, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], color)


def _deck(g, bridge):
    stations = bridge.stations(1.2)
    half = bridge.width / 2
    curb = 0.11
    for i, (a, b) in enumerate(zip(stations, stations[1:])):
        p, q = bridge.point(a, -half), bridge.point(a, half)
        r, s = bridge.point(b, -half), bridge.point(b, half)
        verts = [p, r, s, q, *(_shift(pt, -0.24) for pt in (p, r, s, q))]
        # Continuous geometry beneath the paving, with no intermediate end faces.
        sides = [(0, 4, 5, 1), (3, 2, 6, 7), (4, 7, 6, 5)]
        if i == 0:
            sides.append((0, 3, 7, 4))
        if i == len(stations) - 2:
            sides.append((1, 5, 6, 2))
        g.mesh(verts, sides, "#A9A599")
        for side in (-1, 1):
            lo, hi = sorted((side * half, side * (half - curb)))
            g.mesh([bridge.point(a, lo), bridge.point(b, lo),
                    bridge.point(b, hi), bridge.point(a, hi)], [(0, 1, 2, 3)], TRIM)

        # Narrow courses run across the bridge. The staggered joints are exposed
        # mortar, cut into the same planar surface as the stone.
        slab = ("#BBB9AF", "#B5B3AA", "#C1BEB5", "#B9B7AE", "#C4C0B7")
        inside = half - curb
        rows = ceil((b - a) / 0.215)
        is_apron = a >= bridge.shore + 0.15
        for row in range(rows):
            v0 = a + (b - a) * row / rows
            v1 = a + (b - a) * (row + 1) / rows
            if is_apron:
                columns = [-inside, -inside / 3, inside / 3, inside]
            elif (row + i) % 2:
                columns = [-inside, -inside * 0.60, -inside * 0.20,
                           inside * 0.20, inside * 0.60, inside]
            else:
                columns = [-inside, -inside * 0.80, -inside * 0.40,
                           0.0, inside * 0.40, inside * 0.80, inside]
            # Keep a continuous mesh for collision and add joints below finish
            # level to avoid false walking-surface seams.
            g.mesh([_shift(bridge.point(v0, -inside), -0.010),
                    _shift(bridge.point(v1, -inside), -0.010),
                    _shift(bridge.point(v1, inside), -0.010),
                    _shift(bridge.point(v0, inside), -0.010)],
                   [(0, 1, 2, 3)], "#969387")
            for col, (lo, hi) in enumerate(zip(columns, columns[1:])):
                g.mesh([bridge.point(v0 + 0.005, lo + 0.005), bridge.point(v1 - 0.005, lo + 0.005),
                        bridge.point(v1 - 0.005, hi - 0.005), bridge.point(v0 + 0.005, hi - 0.005)],
                       [(0, 1, 2, 3)], slab[(i + row * 2 + col * 3) % len(slab)])


def _bridge_rails(g, bridge):
    for side in (-1, 1):
        lateral = side * (bridge.width / 2 - 0.105)
        points = [bridge.point(station, lateral) for station in bridge.rail_stations()]
        for point in points:
            g.box(_shift(point, 0.49), (0.123, 0.123, 0.98), WOOD, bridge.angle)
            g.box(_shift(point, 0.966), (0.140, 0.140, 0.035), WOOD_DARK, bridge.angle)
            g.box(_shift(point, 1.018), (0.113, 0.113, 0.074), WOOD_LIGHT, bridge.angle)
        for index, (a, b) in enumerate(zip(points, points[1:])):
            for height, width, depth, color in (
                (0.903, 0.115, 0.089, WOOD_LIGHT),
                (0.797, 0.076, 0.070, WOOD),
                (0.183, 0.075, 0.075, WOOD_DARK),
            ):
                _rect_rail(g, _shift(a, height), _shift(b, height), width, depth, color)
            angle = atan2(b[1] - a[1], b[0] - a[0])
            u, v = cos(angle), sin(angle)
            for j in range(1, 11):
                x, y, z = _lerp(a, b, j / 11)
                corners = [(x + p * u - q * v, y + p * v + q * u)
                           for p, q in ((-0.023, -0.027), (0.023, -0.027),
                                        (0.023, 0.027), (-0.023, 0.027))]
                # End grain is buried in the two horizontal rails.
                g.mesh([(*pt, z + h) for h in (0.172, 0.818) for pt in corners],
                       [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], WOOD)

            # Terracotta flower troughs perched on the rail, as in the lake
            # bridge panoramas: warm tan boxes with mixed yellow/pink blooms.
            span_length = hypot(b[0] - a[0], b[1] - a[1])
            if span_length > 0.9:
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                length = min(1.12, span_length * 0.62)
                g.box((mx, my, 1.075), (length, 0.30, 0.21), "#B87B5E", angle)
                g.box((mx, my, 1.185), (length - 0.10, 0.22, 0.025), "#5B4437", angle)
                petals = ("#D9B24A", "#D57E8F", "#C95B4E", "#E2C66F", "#D995A2")
                for k in range(5):
                    t = (k + 0.5) / 5
                    fx = a[0] + (b[0] - a[0]) * t
                    fy = a[1] + (b[1] - a[1]) * t
                    g.ell((fx, fy, 1.265), (.17, .13, .10), "#5F7E4B", n=6, rings=3)
                    g.ell((fx, fy, 1.345), (.105, .09, .068),
                          petals[(index * 2 + k + side) % len(petals)], n=6, rings=3)

        opening = _opening(bridge.width)
        a = (*_polar(PLATFORM_RADIUS - 0.16, bridge.angle + side * opening), PLATFORM_TOP)
        b = points[0]
        for height, width in ((0.903, 0.101), (0.183, 0.071)):
            _rect_rail(g, _shift(a, height), _shift(b, height), width, 0.078, WOOD)


def _bridge(g, bridge):
    g.group(bridge.name + "桥墩与承梁")
    span = bridge.shore - bridge.start
    count = round(span / 4.9)
    for i in range(count):
        station = bridge.start + span * (i + 0.58) / count
        x, y, z = bridge.point(station)
        g.box((x, y, z - 0.30), (0.48, bridge.width - 0.24, 0.14), TRIM, bridge.yaw(station))
        for w in (-bridge.width * 0.30, bridge.width * 0.30):
            px, py, _ = bridge.point(station, w)
            top = z - 0.31
            g.box((px, py, (top - 0.32) / 2), (0.275, 0.30, top + 0.32),
                  "#C3C0B2", bridge.yaw(station))
    g.group(bridge.name + "灰色桥面与岸坡")
    _deck(g, bridge)
    g.group(bridge.name + "红色仿木栏杆")
    _bridge_rails(g, bridge)


def _opening(width):
    return asin((width / 2 + 0.14) / (PLATFORM_RADIUS - 0.16))


def _platform_base(g):
    # 台壁是略有斜率的砌体，只有最上面一条外挑压顶。
    r = PLATFORM_RADIUS
    va = [(r - 0.25, -0.20), (r - 0.17, 0.25), (r - 0.11, 0.53),
          (r - 0.068, 0.829), (r, 0.861), (r, PLATFORM_TOP)]
    masonry = ("#A8A89B", "#C1BDAF", "#CBC6B9", "#B7B3A7", "#C7C3B7")
    for i, ((ra, za), (rb, zb)) in enumerate(zip(va, va[1:])):
        _ring(g, _circle(rb), _circle(ra), zb, za, masonry[i],
              accent="#B7B3A7" if i in (0, 1, 2) else None, phase=i * 5)
    g.group("圆台砌体石缝")
    # 两条低对比水平灰缝，交错竖缝沿三层台壁展开。
    for (ra, za), (rb, zb) in zip(va[0:3], va[1:4]):
        radius = (ra + rb) / 2 + 0.012
        z = (za + zb) / 2
        _ring(g, _circle(radius + 0.002), _circle(radius - 0.002),
              z + 0.009, z - 0.009, "#9E9D91")
    for row, ((ra, za), (rb, zb)) in enumerate(zip(va[:3], va[1:4])):
        for i in range(48):
            angle = tau * (i + (row % 2) * 0.5) / 48
            a0, a1 = angle - 0.0008, angle + 0.0008
            g.mesh([(*_polar(ra + 0.009, a0), za), (*_polar(ra + 0.009, a1), za),
                    (*_polar(rb + 0.009, a1), zb), (*_polar(rb + 0.009, a0), zb)],
                   [(0, 1, 2, 3)], "#A5A397")


def _meander(g):
    # 近景可见的环形回纹。折线在极坐标小格上铺成同一条暗灰石嵌条。
    z = PLATFORM_TOP + 0.004
    pattern = ((0, 0), (5, 0), (5, 3), (2, 3),
               (2, 1), (3, 1), (3, 2), (1, 2), (1, 4), (6, 4), (6, 0))
    for sector in range(24):
        def point(p):
            x, y = p
            return *_polar(1.85 + y * 0.102, tau * (sector + x / 6) / 24), z

        half_width = 0.027
        for a, b in zip(pattern, pattern[1:]):
            x, y, _ = p = point(a)
            u, v, _ = q = point(b)
            length = hypot(u - x, v - y)
            ox, oy = (y - v) / length * half_width, (u - x) / length * half_width
            g.mesh([(x + ox, y + oy, z), (x - ox, y - oy, z),
                    (u - ox, v - oy, z), (u + ox, v + oy, z)], [(0, 1, 2, 3)],
                   "#777874")
            g.poly([(p[0] - half_width, p[1] - half_width),
                    (p[0] + half_width, p[1] - half_width),
                    (p[0] + half_width, p[1] + half_width),
                    (p[0] - half_width, p[1] + half_width)], z, z, "#777874")


def _platform_paving(g):
    g.group("圆台石砌台基与同心水磨石铺地")
    g.poly(_circle(1.14), PLATFORM_TOP, PLATFORM_TOP, "#B6B2A9")
    r = PLATFORM_RADIUS
    zones = (
        (1.32, "#A09E96", None), (1.74, "#BEBAB0", "#B8B5AB"),
        (1.83, "#868783", None), (2.31, "#A6A49D", None), (2.38, "#848582", None),
        (2.47, "#C5C0B4", None), (3.31, "#C8C4BA", "#CFCCC2"),
        (4.71, "#C6C4B9", "#CEC9BF"), (5.07, "#996B7D", None),
        (5.14, "#AE8790", None), (6.07, "#CBC8BE", "#D0CDC3"),
        (7.35, "#C9C5BB", "#D0CBC1"), (7.84, "#C3C0B5", "#CDC9C0"),
        (r - 0.25, "#8F8586", "#9A8E8E"), (r, "#CBC6B8", None),
    )
    previous = 1.14
    for i, (radius, color, accent) in enumerate(zones):
        _ring(g, _circle(previous), _circle(radius), PLATFORM_TOP, PLATFORM_TOP,
              color, accent=accent, phase=i * 4)
        previous = radius
    g.group("圆台浅灰砖缝与回纹嵌条")
    _meander(g)
    # Radial grout joints are confined to the light tiled fields.
    for low, high, count, phase in ((2.52, 4.69, 48, 0.2), (5.19, 6.08, 64, 0.1),
                                    (6.09, 7.78, 64, 0.55)):
        z = PLATFORM_TOP + 0.003
        for i in range(count):
            angle = tau * (i + phase) / count
            g.mesh([(*_polar(low, angle - 0.0009), z), (*_polar(high, angle - 0.0006), z),
                    (*_polar(high, angle + 0.0006), z), (*_polar(low, angle + 0.0009), z)],
                   [(0, 1, 2, 3)], "#B9B6AC")


def _branch(g, a, b, height_a, height_b, widths, color, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]
    p = _shift(a, height_a)
    q = _shift(b, height_b)
    knee = _lerp(p, q, 0.58)
    knee = knee[0] - dy * 0.022, knee[1] + dx * 0.022, knee[2] + bend
    g.beam(p, knee, widths[0], color, n=7)
    g.beam(knee, q, widths[1], color, n=7)
    return knee


def _platform_rail(g, points):
    for point in points:
        g.cyl(_shift(point, 0.454), 0.088, 0.94, WOOD, n=8)
        g.cyl(_shift(point, 0.934), 0.080, 0.023, WOOD_LIGHT, n=8)
    for i, (a, b) in enumerate(zip(points, points[1:])):
        g.beam(_shift(a, 0.903), _shift(b, 0.903), 0.054, WOOD_LIGHT, n=8)
        g.beam(_shift(a, 0.183), _shift(b, 0.183), 0.042, WOOD_DARK, n=7)
        if i % 2:
            a, b = b, a
        knee = _branch(g, a, b, 0.20, 0.877, (0.052, 0.044), WOOD, -0.10)
        g.beam(_shift(b, 0.194), knee, 0.039, WOOD, n=7)
        tip = _shift(_lerp(a, b, 0.20), 0.82)
        g.beam(knee, tip, 0.032, WOOD_LIGHT, n=7)


def _flowerbed(g, center, half, index, rng):
    r = PLATFORM_RADIUS
    angles = [center + half * k / 4 for k in range(-4, 5)]
    outer = [_polar(r - 0.40, a) for a in angles]
    inner = [_polar(r - 1.55, a) for a in angles]
    soil_angles = [center + half * 0.90 * k / 4 for k in range(-4, 5)]
    soil_outer = [_polar(r - 0.50, a) for a in soil_angles]
    soil_inner = [_polar(r - 1.45, a) for a in soil_angles]
    z = PLATFORM_TOP
    soil = soil_outer + list(reversed(soil_inner))
    wall = outer + list(reversed(inner))
    # 矮石花箱采用有下沉种植面的连续箱壁，端部连成一体。
    points = [(*p, z + height) for loop, height in ((wall, -0.014), (wall, 0.22),
              (soil, 0.22), (soil, 0.126)) for p in loop]
    n = len(wall)
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.extend(((i, j, n + j, n + i), (n + i, n + j, 2*n + j, 2*n + i),
                      (2*n + j, 2*n + i, 3*n + i, 3*n + j)))
    g.mesh(points, faces, "#C9BDA3")
    g.poly(soil, z + 0.126, z + 0.126, "#686049")

    color = ("#CC9B39", "#B85372")[index % 2]
    for i in range(13):
        angle = center + rng.uniform(-0.79, 0.79) * half
        x, y = _polar(rng.uniform(r - 1.23, r - 0.70), angle)
        g.ell((x, y, z + 0.188), (0.22, 0.17, rng.uniform(0.075, 0.126)),
              rng.choice(("#646E3A", "#788344", "#819252")), n=7, rings=3)
        for a in (-0.080, 0.03, 0.10):
            g.ell((x + a, y + rng.uniform(-0.095, 0.095), z + rng.uniform(0.29, 0.35)),
                  (0.055, 0.047, 0.035), color, n=5, rings=2)


def _platform(g, rng):
    g.group("圆台石砌台基与同心水磨石铺地")
    _platform_base(g)
    _platform_paving(g)

    openings = sorted((angle % tau, _opening(width)) for _, angle, width in BRIDGES)
    radius = PLATFORM_RADIUS - 0.16
    flower_index = 0
    for (angle, gap), (next_angle, next_gap) in zip(
        openings, openings[1:] + [(openings[0][0] + tau, openings[0][1])]
    ):
        a, b = angle + gap, next_angle - next_gap
        count = ceil((b - a) * radius / 1.63)
        points = [(*_polar(radius, a + (b - a) * i / count), PLATFORM_TOP)
                  for i in range(count + 1)]
        g.group("圆台外围枝形栏杆")
        _platform_rail(g, points)

        g.group("圆台米黄石花箱")
        planters = round((b - a) * radius / 4.15)
        for i in range(planters):
            center = a + (b - a) * (i + 0.5) / planters
            half = min(0.184, (b - a) / planters * 0.36)
            _flowerbed(g, center, half, flower_index, rng)
            flower_index += 1

    g.group("圆台临水双头灯")
    x, y = _polar(PLATFORM_RADIUS - 0.64, radians(161))
    g.cyl((x, y, PLATFORM_TOP + 0.89), 0.041, 1.82, "#A8AFAC", n=8)
    for dy in (-0.16, 0.16):
        g.beam((x, y, PLATFORM_TOP + 1.66), (x, y + dy, PLATFORM_TOP + 1.76),
               0.03, "#A8AFAC")
        g.cyl((x, y + dy, PLATFORM_TOP + 1.80), 0.068, 0.131, "#E6DFCC", n=10)
        g.cyl((x, y + dy, PLATFORM_TOP + 1.869), 0.076, 0.041, "#A8AFAC", n=10)


def _square(x, y, h):
    bevel = min(0.065, h * 0.042)
    return [(x + u, y + v) for u, v in (
        (-h + bevel, -h), (h - bevel, -h), (h, -h + bevel), (h, h - bevel),
        (h - bevel, h), (-h + bevel, h), (-h, h - bevel), (-h, -h + bevel))]


def _monument(g):
    x, y = MONUMENT_CENTER
    g.group("民族团结碑广场与连接步道")
    g.poly([(x + u, y + v) for u, v in (
        (-6.3, -4.6), (-5.1, -6.0), (4.75, -6.0), (6.0, -4.2),
        (9.8, -3.55), (15.6, -2.75), (15.6, -0.22), (9.0, 0.15),
        (6.1, 2.8), (5.6, 5.0), (-4.9, 5.0), (-6.3, 3.8))],
           -0.018, 0.168, "#BDB9AD")
    g.group("民族团结碑石阶与碑身")
    g.poly(_square(x, y, MONUMENT_STAIR_WIDTH / 2 + 0.32), 0.165, 0.258, "#BBB8AC")
    for i, width in enumerate((MONUMENT_STAIR_WIDTH, 7.73, 6.98, 6.25, 5.55)):
        z = 0.258 + 0.147 * i
        g.poly(_square(x, y, width / 2), z, z + 0.147,
               ("#AAA79B", "#B6B2A7", "#B0ADA2")[i % 3])

    # 方柱轮廓：浅灰低阶、暗灰花岗石厚座、薄出檐、长收分碑身、短四棱尖。
    shoulder = 5.62
    shaft_top = 18.17
    base = ((2.32, 0.993), (2.32, 1.10), (2.05, 1.22), (1.88, 1.38),
            (1.88, 1.56), (1.68, 1.67), (1.60, 5.25),
            (1.74, 5.33), (1.74, 5.48), (1.49, shoulder))
    for i, ((ra, a), (rb, b)) in enumerate(zip(base, base[1:])):
        _ring(g, _square(x, y, rb), _square(x, y, ra), b, a,
              "#858177" if i in (0, 2, 6, 8) else "#77746B")

    def shaft_half(z):
        return 1.49 + (1.00 - 1.49) * (z - shoulder) / (shaft_top - shoulder)

    shaft_levels = (shoulder, 6.65, 7.65, 9.32, 10.64, 11.96, 13.66,
                    14.78, 16.34, 17.28, shaft_top)
    for i, (a, b) in enumerate(zip(shaft_levels, shaft_levels[1:])):
        half_a, half_b = shaft_half(a), shaft_half(b)
        _ring(g, _square(x, y, half_b), _square(x, y, half_a), b, a,
              ("#969186", "#9E998F", "#8D887F", "#969186")[i % 4])
        if i:
            _ring(g, _square(x, y, half_a + 0.004), _square(x, y, half_a + 0.004),
                  a + 0.004, a - 0.004, "#625F58")
    cap = _square(x, y, 1.00)
    g.mesh([(*pt, shaft_top) for pt in cap] + [(x, y, MONUMENT_TOP)],
           [(i, (i + 1) % len(cap), len(cap)) for i in range(len(cap))], "#969186")
    g.cyl((x, y, MONUMENT_TOP + 0.21), 0.014, 0.42, "#A5A398", n=6)

    g.group("民族团结碑座嵌板与描金竖铭")
    # 湖面朝西望向碑的正立面。资料亦见侧面和底座文字，清晰度不足。
    for lower, upper, half, out, color in (
        (2.02, 4.80, 1.04, 0.042, "#726F66"),
        (2.10, 4.73, 0.945, 0.049, "#605E56"),
    ):
        a = x + 1.68 - 0.08 * (lower - 1.67) / (5.25 - 1.67) + out
        b = x + 1.68 - 0.08 * (upper - 1.67) / (5.25 - 1.67) + out
        g.mesh([(a, y - half, lower), (a, y + half, lower),
                (b, y + half, upper), (b, y - half, upper)], [(0, 1, 2, 3)], color)
    for i, char in enumerate("民族团结碑"):
        z = 16.35 - i * 2.11
        g.text(char, (x + shaft_half(z) + 0.026, y, z),
               1.03 if i < 4 else 1.12, "#B99B59", angle=pi / 2)

    g.group("碑前修剪球形冬青")
    for u, v, size in ((7.4, -6.1, 0.76), (11.4, -6.2, 0.92), (14.6, 3.1, 0.89)):
        g.ell((x + u, y + v, 0.36 + size * 0.52), (size, size * 0.88, size * 0.64),
              "#527546", n=16, rings=8)


def _path_lamps(g, rim):
    g.group("岸边长椅与步道灯")
    loop = _path_loop(rim, PATH_WIDTH / 2 + 0.57)
    for degrees in (44, 69, 120, 154, 218, 249, 295, 330):
        angle = radians(degrees)
        x, y = _polar(_shore_distance(loop, angle), angle)
        g.cyl((x, y, 0.23), 0.075, 0.25, "#A3A69F", n=8)
        g.cyl((x, y, 1.53), 0.035, 2.71, "#B1B6AE", n=8)
        g.cyl((x, y, 2.912), 0.078, 0.128, "#E6DFCC", n=8)
        g.cyl((x, y, 2.994), 0.090, 0.038, "#A8AFAC", n=8)


def _fountain(g):
    g.group("湖中喷泉喷头")
    # 保留航拍可辨的东南弧列与西南小环，间距为近似。
    for x, y, radius, a, b in (
        (0, 0, 19.3, -77, -9), (0, 0, 24.7, -77, -9),
        (0, 0, 30.1, -77, -9), (-25.7, -25.7, 2.55, 0, 345),
    ):
        count = ceil(radius * radians(b - a) / 1.48)
        for j in range(count + 1):
            dx, dy = _polar(radius, radians(a + (b - a) * j / count))
            g.cyl((x + dx, y + dy, WATER_Z + 0.031), 0.042, 0.095, TRIM, n=6)


LAKE_ORIGIN = (331.0, -46.0)


def _seg_d(x, y, a, b):
    ux, uy = b[0] - a[0], b[1] - a[1]
    l2 = ux * ux + uy * uy
    t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((x - a[0]) * ux + (y - a[1]) * uy) / l2))
    return hypot(x - (a[0] + t * ux), y - (a[1] + t * uy))


def _obb_corners(cx, cy, w, d, ang):
    ca, sa = cos(ang), sin(ang)
    return [(cx + i * w * .5 * ca - j * d * .5 * sa, cy + i * w * .5 * sa + j * d * .5 * ca)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _orient2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _seg_hit(a, b, c, d):
    return (_orient2(a, b, c) * _orient2(a, b, d) <= 1e-9 and
            _orient2(c, d, a) * _orient2(c, d, b) <= 1e-9)


def _seg_seg_dist(a, b, c, d):
    if _seg_hit(a, b, c, d):
        return 0.0
    return min(_seg_d(a[0], a[1], c, d), _seg_d(b[0], b[1], c, d),
               _seg_d(c[0], c[1], a, b), _seg_d(d[0], d[1], a, b))


def _pt_in_rect(x, y, rect):
    return rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]


def _obb_rect_dist(cx, cy, w, d, ang, rect):
    corners = _obb_corners(cx, cy, w, d, ang)
    for px, py in corners:
        if _pt_in_rect(px, py, rect):
            return 0.0
    for rx, ry in ((rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]), (rect[0], rect[3])):
        # Check rect corner inside OBB via local transform.
        ca, sa = cos(ang), sin(ang)
        dx, dy = rx - cx, ry - cy
        lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca
        if abs(lx) <= w * .5 and abs(ly) <= d * .5:
            return 0.0
    redges = [((rect[0], rect[1]), (rect[2], rect[1])), ((rect[2], rect[1]), (rect[2], rect[3])),
              ((rect[2], rect[3]), (rect[0], rect[3])), ((rect[0], rect[3]), (rect[0], rect[1]))]
    best = 1e9
    for i in range(4):
        a0, a1 = corners[i], corners[(i + 1) % 4]
        for b0, b1 in redges:
            best = min(best, _seg_seg_dist(a0, a1, b0, b1))
    return best


def _obb_seg_dist(cx, cy, w, d, ang, a, b):
    ca, sa = cos(ang), sin(ang)
    # Transform segment into OBB local frame.
    pts = []
    for px, py in (a, b):
        dx, dy = px - cx, py - cy
        pts.append((dx * ca + dy * sa, -dx * sa + dy * ca))
    hw, hd = w * .5, d * .5
    # Sample endpoints + 16 interior points plus edge/corner exact distances.
    best = min(hypot(max(0.0, abs(px) - hw), max(0.0, abs(py) - hd)) for px, py in pts)
    for i in range(17):
        t = i / 16.0
        px = pts[0][0] + (pts[1][0] - pts[0][0]) * t
        py = pts[0][1] + (pts[1][1] - pts[0][1]) * t
        best = min(best, hypot(max(0.0, abs(px) - hw), max(0.0, abs(py) - hd)))
        if abs(px) <= hw and abs(py) <= hd:
            return 0.0
    corners_local = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    for i in range(4):
        c0, c1 = corners_local[i], corners_local[(i + 1) % 4]
        if _seg_hit(c0, c1, pts[0], pts[1]):
            return 0.0
        # corner to segment in local frame
        ux, uy = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
        l2 = ux * ux + uy * uy
        for qx, qy in (c0, c1):
            t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((qx - pts[0][0]) * ux + (qy - pts[0][1]) * uy) / l2))
            best = min(best, hypot(qx - (pts[0][0] + t * ux), qy - (pts[0][1] + t * uy)))
    return best


def _clip_poly_y(poly, y_min):
    """Sutherland-Hodgman clip to half-plane y >= y_min."""
    if not poly:
        return []
    out = []
    for i, cur in enumerate(poly):
        prv = poly[i - 1]
        cur_in = cur[1] >= y_min - 1e-9
        prv_in = prv[1] >= y_min - 1e-9
        if cur_in != prv_in:
            t = (y_min - prv[1]) / (cur[1] - prv[1])
            out.append((prv[0] + (cur[0] - prv[0]) * t, y_min))
        if cur_in:
            out.append(cur)
    return out


def _wing_band(r_in, r_out, lat_min, max_deg=52.0, steps=12):
    """Simple (non-self-intersecting) fan wing in (along, lateral) coords."""
    a_max = radians(max_deg)
    tan_max = sin(a_max) / cos(a_max)
    a_out0 = asin(min(.99, lat_min / r_out))
    outer = []
    for i in range(steps + 1):
        a = a_out0 + (a_max - a_out0) * i / steps
        outer.append((r_out * cos(a), r_out * sin(a)))
    p_left = (lat_min / tan_max, lat_min)
    if r_in <= 1e-6:
        return [p_left] + outer
    a_in0 = asin(min(.99, lat_min / r_in))
    inner = []
    for i in range(steps + 1):
        a = a_in0 + (a_max - a_in0) * i / steps
        inner.append((r_in * cos(a), r_in * sin(a)))
    return outer + list(reversed(inner))


def _bridgehead_flowerbed(g, center, angle, rng):
    w, d, h = 3.6, 1.2, .45
    ca, sa = cos(angle), sin(angle)
    def world_xy(lx, ly):
        return (center[0] + lx * ca - ly * sa, center[1] + lx * sa + ly * ca)
    # Four stone curb walls + dark soil + foliage/bloom clusters.
    for lx, ly, sw, sd in ((0, d/2 - .07, w, .14), (0, -d/2 + .07, w, .14),
                           (w/2 - .07, 0, .14, d - .28), (-w/2 + .07, 0, .14, d - .28)):
        px, py = world_xy(lx, ly)
        g.box((px, py, h * .5), (sw, sd, h), '#C8C2B4', angle)
    g.box((center[0], center[1], .18), (w - .26, d - .26, .34), '#4E3C31', angle)
    blooms = ('#D96F8C', '#D96F8C', '#D96F8C', '#D96F8C', '#D96F8C', '#D96F8C', '#D96F8C', '#D96F8C',
              '#E6BE48', '#E6BE48', '#E6BE48', '#E6BE48', '#E6BE48', '#E6BE48', '#E6BE48',
              '#D05858', '#D05858', '#D05858', '#D05858', '#D05858')
    for i in range(20):
        lx = -1.38 + (i % 10) * .307 + rng.uniform(-.04, .04)
        ly = (-.23 if i < 10 else .23) + rng.uniform(-.05, .05)
        px, py = world_xy(lx, ly)
        g.ell((px, py, .39), (.21, .20, .14), '#3D613B', n=6, rings=3)
        g.ell((px, py, .47 + rng.uniform(-.02, .03)), (.13, .12, .09), blooms[i], n=6, rings=3)


def south_bridgehead_plan():
    """Pure-geometry layout of bridgehead beds/fans for offline validation."""
    rim = _shoreline()
    bridges = _bridges(rim)
    b = bridges[0]
    stations = [s for s in b.stations(.8) if b.shore - .4 <= s <= b.end + .3]
    bpts = [(b.point(s)[0], b.point(s)[1]) for s in stations]
    walk = _path_loop(rim, 0)
    # Inner & outer pairs from report 3.6 converted to local coords.
    inner_world = ((320.96, -109.83), (328.34, -110.87))
    outer_world = ((322.51, -113.08), (329.89, -114.12))
    approach_a = (-4.8, -71.0)   # world (326.2,-117) - LAKE_ORIGIN
    approach_b = (-4.8, -67.6)
    # 金杏大道 y=-117, asphalt width 9m -> Y [-121.5, -112.5].
    # Stored in bridge-local coordinates (world minus LAKE_ORIGIN (331, -46)).
    avenue_asphalt = (
        90.0 - LAKE_ORIGIN[0], -121.5 - LAKE_ORIGIN[1],
        669.0 - LAKE_ORIGIN[0], -112.5 - LAKE_ORIGIN[1],
    )

    def nearest_station_ang(cx, cy):
        best_s = min(stations, key=lambda s: hypot(b.point(s)[0] - cx, b.point(s)[1] - cy))
        return b.yaw(best_s)

    def bed_ok(cx, cy, ang):
        if _obb_rect_dist(cx, cy, 3.6, 1.2, ang, avenue_asphalt) < .55:
            return False
        for i in range(len(bpts) - 1):
            if _obb_seg_dist(cx, cy, 3.6, 1.2, ang, bpts[i], bpts[i + 1]) < b.width * .5 + .25:
                return False
        for i in range(0, len(walk), 2):
            a, c = walk[i], walk[(i + 1) % len(walk)]
            if _obb_seg_dist(cx, cy, 3.6, 1.2, ang, a, c) < PATH_WIDTH * .5 + .35:
                return False
        if _obb_seg_dist(cx, cy, 3.6, 1.2, ang, approach_a, approach_b) < 2.0 + .25:
            return False
        return True

    beds = []
    for pair, label in ((inner_world, 'inner'), (outer_world, 'outer')):
        for wx, wy in pair:
            found = None
            # Inner pair gets a tiny northward nudge (<0.9m) to stay off the avenue asphalt;
            # outer pair is kept at report coordinates and dropped if on asphalt.
            nudges = (0.0, .45, .85, 1.2) if label == 'inner' else (0.0,)
            for dy in nudges:
                cx, cy = wx - LAKE_ORIGIN[0], wy + dy - LAKE_ORIGIN[1]
                ang = nearest_station_ang(cx, cy)
                if bed_ok(cx, cy, ang):
                    found = {'label': label, 'local': (cx, cy), 'angle': ang, 'kept': True, 'nudge_y': dy}
                    break
            if found is None:
                cx, cy = wx - LAKE_ORIGIN[0], wy - LAKE_ORIGIN[1]
                beds.append({'label': label, 'local': (cx, cy),
                             'angle': nearest_station_ang(cx, cy), 'kept': False, 'nudge_y': 0.0})
            else:
                beds.append(found)
    return {'beds': beds, 'bridge_yaw_grade': b.yaw(b.grade_end), 'bridge_yaw_end': b.yaw(b.end)}


def _south_bridgehead(g, rng):
    plan = south_bridgehead_plan()
    # 1. Inner-bank fan paving wings flanking the bridge walkway. The report's outer
    # fan centre (326.2,-114.5) lies on the y=-117 avenue carriageway/sidewalk band, so
    # only the inner bank fan is built and its throat is clipped off asphalt (Y=-112.5).
    avenue_curb_y = (-112.2) - LAKE_ORIGIN[1]   # world y >= -112.2, 0.3m north of asphalt
    fans = (((-7.8, -58.1), plan['bridge_yaw_grade']),)
    for center, axis_ang in fans:
        g.group("梦云湖南栈桥 · 扇形桥头铺装")
        for side_sign in (-1, 1):
            base = _wing_band(0.0, 8.2, 2.05, 52.0, steps=12)
            # Transform to local xy then clip against avenue curb before drawing.
            ca, sa = cos(axis_ang), sin(axis_ang)
            def to_xy(poly):
                out = []
                for along, lat in poly:
                    l = lat * side_sign
                    out.append((center[0] + along * ca - l * sa, center[1] + along * sa + l * ca))
                return out
            base_xy = _clip_poly_y(to_xy(base), avenue_curb_y)
            if len(base_xy) >= 3:
                g.poly(base_xy, .022, .052, '#C5C0B5')
            ring_poly = _wing_band(7.15, 8.2, 2.05, 52.0, steps=12)
            ring_xy = _clip_poly_y(to_xy(ring_poly), avenue_curb_y)
            if len(ring_xy) >= 3:
                g.poly(ring_xy, .052, .054, '#A65747')
            # Three radial accent bands per wing.
            for deg in (26.0, 36.0, 46.0):
                a = radians(deg)
                r0 = max(2.05 / sin(a), 2.4)
                r1 = 7.12
                hw = .11
                quad = [(r0 * cos(a) - hw * sin(a), r0 * sin(a) + hw * cos(a)),
                        (r1 * cos(a) - hw * sin(a), r1 * sin(a) + hw * cos(a)),
                        (r1 * cos(a) + hw * sin(a), r1 * sin(a) - hw * cos(a)),
                        (r0 * cos(a) + hw * sin(a), r0 * sin(a) - hw * cos(a))]
                qxy = _clip_poly_y(to_xy(quad), avenue_curb_y)
                if len(qxy) >= 3:
                    g.poly(qxy, .052, .054, '#A65747')

    # 2. Rectangular landing flowerbeds (inner pair guaranteed, outer pair path-filtered).
    g.group("梦云湖南栈桥 · 桥头长方形花坛")
    bed_rng = Random(16401761)
    for item in plan['beds']:
        if item['kept']:
            _bridgehead_flowerbed(g, item['local'], item['angle'], bed_rng)


def build(g):
    """构建同一坐标系下可独立编辑的湖区模型。"""
    rng = Random(231)
    rim = _shoreline()
    bridges = _bridges(rim)
    _banks(g, rim, rng, bridges)
    for bridge in bridges:
        _bridge(g, bridge)
    _platform(g, rng)
    _monument(g)
    _path_lamps(g, rim)
    _fountain(g)
    _south_bridgehead(g, rng)
