"""North teaching group, in plan metres, with Y pointing north.

The four Bo Xue / Bo Wen parts keep their original Campus.building origins.
court() owns the two arc bridges and the ground between them.
"""

from math import asin, atan2, cos, hypot, pi, sin, sqrt, tau
from random import Random

from blocks import _Facade, _bays

_STORY = 3.72
_BRICK = "#A86554"
_BRICK_RETURN = "#A15E4D"
_PLINTH = "#C0B8A8"
_STONE = "#D7D2C5"
_WHITE = "#E4E0D5"
_ROOF = "#C9C7BC"
_ROOF_INSET = "#B3B2AA"
_FRAME = "#4F585B"
_GLASS = ("#526D7C", "#627F90", "#5B7689", "#688395")
_PAVER = "#D2D0C8"
_INLAY = "#8C8D85"

_MAIN_WINGS = frozenset(
    f"{name} · {side}" for name in ("博学楼", "博闻楼") for side in ("西", "东")
)
_LABS = frozenset(f"博识楼 · 实验翼 {i}" for i in (1, 2, 3))
_NAMES = _MAIN_WINGS | _LABS | {
    "博才楼", "博识楼", "博识楼 · 纵向连廊", "电子信息学院",
}

_COURT_X, _COURT_Y = 624, 251
_MAIN_Y = (213, 289)
_RETURN_DEPTH = 15.0
_RETURN_WIDTH = 16.4


def matches(name):
    """Select the Campus.building parts owned here, by their plan names."""
    return name in _NAMES


def build(g, name, w, d, f, v):
    """Build one part in its existing local footprint and orientation."""
    if name in _MAIN_WINGS:
        _teaching_wing(g, w, d, name.endswith("西"), name.startswith("博学"))
    elif name == "博才楼":
        _bocai(g, w, d)
    elif name == "博识楼":
        _boshi(g, w, d, f)
    elif name == "博识楼 · 纵向连廊":
        _lab_gallery(g, w, d, f)
    elif name in _LABS or name == "电子信息学院":
        _east_block(g, w, d, f, v, name == "电子信息学院")
    else:
        raise ValueError(f"northteaching has no building named {name!r}")


def _block(g, x, y, w, d, bottom, top, color):
    g.box((x, y, (bottom + top) / 2), (w, d, top - bottom), color)


def _roof(g, x, y, w, d, top, inset=False):
    _block(g, x, y, w + .18, d + .18, top, top + .16, _ROOF)
    for edge in (-1, 1):
        _block(g, x, y + edge * (d / 2 - .10), w, .28, top + .16, top + .61, _STONE)
        _block(g, x + edge * (w / 2 - .10), y, .28, d - .48, top + .16, top + .61, _STONE)
    if inset:
        _block(g, x, y, w - .58, d - .58, top + .16, top + .174, _ROOF_INSET)


def _grid(face, center, spacing, rows, *, width=0.57, height=2.05, variant=0):
    bays, pitch = _bays(face.span, spacing, 26, .86)
    for row in rows:
        for i, u in enumerate(bays):
            face.window(center + u, row * _STORY + 2.01, pitch * width, height,
                        _GLASS[(i // 2 + row + variant) % len(_GLASS)], split=pitch * width > 2.2)


def _ribbon_windows(g, face, center, span, rows, frame="#E0DDD4", glass="#3F525B"):
    u0, u1 = center - span / 2 + .45, center + span / 2 - .45
    width = u1 - u0
    if width < 1.5:
        return
    um = (u0 + u1) / 2
    mullions = max(1, round(width / 2.8))
    for row in rows:
        zc = row * _STORY + 1.92
        wh = 1.88
        face.panel(um, zc, width, wh, .012, frame)
        face.panel(um, zc, width - .22, wh - .20, .024, glass)
        face.box(um, zc + wh * .16, width - .22, .055, .024, .018, frame)
        for k in range(1, mullions):
            u = u0 + width * k / mullions
            face.box(u, zc, .095, wh - .20, .024, .018, frame)


def _teaching_wing(g, w, d, west, south):
    """Six-floor bar and a five-floor court return, mirrored about both axes."""
    outer = -1 if west else 1
    toward = 1 if south else -1
    height = 6 * _STORY
    g.group("六层红砖翼")
    _block(g, 0, 0, w, d, 0, .46, _PLINTH)
    _block(g, 0, -toward * .13, w, d - .26, .46, height, _BRICK)
    _roof(g, 0, 0, w, d, height, inset=True)
    # The long raised roof strip is visible on the satellite view.
    _block(g, 0, -toward * d * .26, w - .7, d * .39,
           height + .174, height + .33, _ROOF)
    _block(g, 0, -toward * d * .067, w - .7, .16,
           height + .174, height + .37, _ROOF_INSET)

    g.group("教室与楼梯窗")
    rear = _Facade(g, 0, -toward, d / 2, w)
    _grid(rear, 0, 4.4, range(6), width=.61, variant=int(south))
    for side in (-1, 1):
        end = _Facade(g, side, 0, w / 2, d)
        _grid(end, 0, 5.25, range(6), width=.37, height=2.14, variant=int(west))

    # From the central bridge outward: square / slit pairs, a middle window,
    # two wide classroom windows with AC units, and a final middle window.
    visible = w - _RETURN_WIDTH
    court_face = _Facade(g, 0, toward, d / 2, w)
    inner_to_outer = ((.061, 1.52, 1.83), (.126, .41, 2.03),
                      (.196, 1.52, 1.83), (.259, .41, 2.03),
                      (.346, 2.27, 1.81), (.514, 4.96, 1.74),
                      (.720, 4.96, 1.74), (.923, 2.13, 1.82))
    for row in range(6):
        for i, (fraction, span, h) in enumerate(inner_to_outer):
            u = outer * (visible * fraction - w / 2)
            z = row * _STORY + 2.0
            width = span * visible / 33.6
            glass = _GLASS[(i // 2 + row + int(west)) % len(_GLASS)]
            court_face.reveal_window(u, z, width, h, glass, _BRICK,
                                     projection=.145, split=i in (4, 5, 6, 7))
            if i in (5, 6) and row > 0:
                air_con = u + outer * (width / 2 + .54)
                court_face.box(air_con, z - .60, .78, .52, .055, .34, "#BABAB0")
                court_face.panel(air_con, z - .60, .55, .33, .398, "#858A83")

    _return_wing(g, w, d, outer, toward)


def _return_wing(g, w, d, outer, toward):
    g.group("五层折翼 · 白色首层与转角窗")
    x = outer * (w - _RETURN_WIDTH) / 2
    depth_center = d / 2 + _RETURN_DEPTH / 2
    y = toward * depth_center
    top = 5 * _STORY
    # The overlap closes the seam between bar and return without a second wall.
    _block(g, x, y - toward * .045, _RETURN_WIDTH, _RETURN_DEPTH + .09, 0, _STORY, _WHITE)
    _block(g, x, y - toward * .045, _RETURN_WIDTH, _RETURN_DEPTH + .09, _STORY, top, _BRICK_RETURN)
    _roof(g, x, y, _RETURN_WIDTH, _RETURN_DEPTH, top)
    end = _Facade(g, 0, toward, d / 2 + _RETURN_DEPTH, _RETURN_WIDTH)
    outer_wall = _Facade(g, outer, 0, w / 2, _RETURN_DEPTH)
    inner_wall = _Facade(g, -outer, 0, -(w / 2 - _RETURN_WIDTH), _RETURN_DEPTH)
    corner_x = outer * w / 2
    corner_y = toward * (d / 2 + _RETURN_DEPTH)
    for row in range(5):
        glass = _GLASS[row % len(_GLASS)]
        z = row * _STORY + 2.04
        # Two perpendicular window runs meet at a slim corner jamb.
        corner_width = 3.04
        end.window(corner_x - outer * (corner_width / 2 + .09), z, corner_width, 2.42, glass, split=True)
        outer_wall.window(corner_y - toward * (corner_width / 2 + .09), z, corner_width, 2.42, glass, split=True)
        g.box((corner_x, corner_y, z), (.19, .19, 2.47), _FRAME)
        end.window(x - outer * 1.56, z, 3.5, 2.03, glass, split=True)
        outer_wall.window(y - toward * 2.5, z, 3.08, 2.03, glass, split=True)
        inner_wall.window(y, z, 4.27, 2.03, glass, split=True)
        inner_wall.window(y - toward * 4.6, z, 2.86, 2.03, glass)


def _wall_strip(g, points, z0, z1, color, outward=1):
    verts = [(x, y, z) for z in (z0, z1) for x, y in points]
    n = len(points)
    faces = [(i, i + 1, n + i + 1, n + i)[::outward] for i in range(n - 1)]
    g.mesh(verts, faces, color)


def _arc_entrance_porch(g, slogan):
    chord_a, sag = 10.0, 2.4
    radius = (chord_a * chord_a + sag * sag) / (2 * sag)
    yc = 15.6 + sag - radius
    th_max = asin(chord_a / radius)
    glass = "#4D8BA8"
    frame = "#355D72"

    def arc_pts(dr, count=24, span=1.0):
        return [
            ((radius + dr) * sin(th), yc + (radius + dr) * cos(th))
            for th in (-th_max * span + 2 * th_max * span * i / (count - 1)
                       for i in range(count))
        ]

    g.group("春晖对景 · 弧形蓝玻璃门厅")
    _wall_strip(g, arc_pts(0.0), 3.6, 15.0, glass, -1)
    for za, zb in ((3.60, 3.94), (7.20, 7.42), (10.80, 11.02), (14.80, 15.04)):
        _wall_strip(g, arc_pts(.055), za, zb, frame, -1)
    for i in range(25):
        th = -th_max + 2 * th_max * i / 24
        r = radius + .06
        g.box((r * sin(th), yc + r * cos(th), (3.6 + 15.0) / 2),
              (.10, .10, 11.4), frame, -th)
    _wall_strip(g, arc_pts(-1.3), .12, 3.60, "#2E4852", -1)
    _wall_strip(g, arc_pts(-1.24), 3.42, 3.60, frame, -1)
    for i in range(13):
        th = -th_max * .92 + 2 * th_max * .92 * i / 12
        r = radius - 1.22
        g.box((r * sin(th), yc + r * cos(th), 1.86), (.09, .09, 3.48), frame, -th)

    for i in range(5):
        th = (i - 2) / 2 * (th_max * .80)
        r = radius + 1.9
        g.box((r * sin(th), yc + r * cos(th), 1.90), (.65, .65, 3.8), "#E6E2D6")
    canopy_ring = arc_pts(2.35, 25, .98) + arc_pts(-1.55, 25, .98)[::-1]
    g.poly(canopy_ring, 3.80, 4.12, "#D8D4CA")
    _wall_strip(g, arc_pts(2.35, 25, .98), 3.80, 4.16, "#B9B6AC", -1)

    banner_ring = arc_pts(.19, 25, .84) + arc_pts(.10, 25, .84)[::-1]
    g.poly(banner_ring, 4.62, 5.42, "#B5382E")
    n = len(slogan)
    for idx, ch in enumerate(slogan):
        th = (.5 - (idx + .5) / n) * 2 * th_max * .60
        r = radius + .205
        angle = atan2(sin(th), -cos(th))
        g.text(ch, (r * sin(th), yc + r * cos(th), 5.02), .56, "#F2E6C4", angle)


def _arc_bridge(g, slogan="满怀信心沉着应考"):
    half, edge_y, rise = 9.04, 11.9, 4.75
    radius = (half * half + rise * rise) / (2 * rise)
    rear_y = -10.65
    lower = 2 * _STORY
    upper = lower + 3.2 * _STORY

    def curve(x):
        return edge_y + sqrt(radius * radius - x * x) - (radius - rise)

    xs = [half * (2 * i / 14 - 1) for i in range(15)]
    front = [(x, curve(x)) for x in xs]
    back = [(x, rear_y) for x, _ in front]
    outline = back[0:1] + back[-1:] + list(reversed(front))
    g.group("双层架空 · 四根弧列矩柱")
    for x in (-7.14, -3.04, 3.04, 7.14):
        y = curve(x) - .71
        angle = atan2(-x, sqrt(radius * radius - x * x))
        g.box((x, y, (lower - .37) / 2), (.84, 1.04, lower - .37), _WHITE, angle)
    g.group("凸弧蓝玻璃与灰白楼板")
    g.poly(outline, lower - .42, lower + .25, _STONE)
    g.poly(outline, upper - .23, upper + .34, _ROOF)
    for row in range(3):
        bottom = lower + .25 + row * 3.73
        top = upper - .23 if row == 2 else bottom + 3.73
        for points, facing in ((front, -1), (back, 1)):
            _wall_strip(g, points, bottom, bottom + .40, _FRAME, facing)
            for i, (a, b) in enumerate(zip(points, points[1:])):
                _wall_strip(g, (a, b), bottom + .40, top, _GLASS[(i // 2 + row) % 4], facing)
                x, y = a
                angle = atan2(b[1] - y, b[0] - x)
                g.box((x, y, (bottom + top) / 2), (.111, .148, top - bottom), _FRAME, angle)
                if i+1==len(points)-1:
                    g.box((*b, (bottom+top)/2), (.111, .148, top-bottom), _FRAME, angle)
                for h in (.34,.71):
                    z=bottom+(top-bottom)*h
                    g.box(((a[0]+b[0])/2,(a[1]+b[1])/2,z),
                          (hypot(b[0]-a[0],b[1]-a[1])+.015,.123,.047),'#353D43',angle)
    _arc_entrance_porch(g, slogan)


def _bocai(g, w, d):
    """Red ends and the recessed white classroom bridge. Local +X is north."""
    g.group("红砖教学端部")
    height = 6 * _STORY
    south_end, north_start = -10.6, 23.15
    for start, end, lateral_shift, depth in (
        (-w / 2, south_end, 0, d),
        (north_start, north_start + 10.6, -1.1, d + 4.6),
        (north_start + 10.6, w / 2, 0, d),
    ):
        center = (start + end) / 2
        span = end - start
        _block(g, center, lateral_shift, span, depth, 0, .40, _PLINTH)
        _block(g, center, lateral_shift, span, depth, .40, height, _BRICK)
        _roof(g, center, lateral_shift, span, depth, height)
    g.group("博才楼 · 白框横向玻璃窗带")
    for start, end, lateral_shift, depth in (
        (-w / 2, south_end, 0, d),
        (north_start, north_start + 10.6, -1.1, d + 4.6),
        (north_start + 10.6, w / 2, 0, d),
    ):
        center = (start + end) / 2
        span = end - start
        for side in (-1, 1):
            _ribbon_windows(g, _Facade(g, 0, side, depth / 2 + side * lateral_shift, span),
                            center, span, range(6))
    _ribbon_windows(g, _Facade(g, 1, 0, w / 2, d), 0, d, range(6))
    _ribbon_windows(g, _Facade(g, -1, 0, w / 2, d), 0, d, range(6))
    g.group("博才楼 · 白色首层柱廊与入口雨棚")
    front = -d / 2 - .12
    for x in (-16.5, -10.5, -4.5, 1.5, 7.5, 13.5):
        g.box((x, front + .34, 1.82), (.54, .55, 3.42), _WHITE)
    g.box((-1.5, front - .28, 3.62), (35.0, 1.25, .24), _STONE)
    g.box((-1.5, front - .34, 3.48), (33.8, .16, .10), _FRAME)

    g.group("白色架空方窗楼 · 二层玻璃栏板")
    span = north_start - south_end
    shift = -1.7
    width = d * .80
    top = height - .59
    center = (north_start + south_end) / 2
    for y in (-width / 2 + shift + .64, width / 2 + shift - .64):
        for x in (-8.2, -2.2, 3.8, 9.8, 15.8, 21.8):
            _block(g, x, y, .72, .72, 0, 2 * _STORY, _WHITE)
    for side in (-1, 1):
        _block(g, center, shift + side * (width / 2 - 1.14), span, 2.28,
               _STORY - .24, _STORY + .04, _STONE)
    _block(g, center, shift, span, width, 2 * _STORY, top, _WHITE)
    _roof(g, center, shift, span, width, top)
    outside = width / 2
    for side in (-1, 1):
        face = _Facade(g, 0, side, outside + side * shift, span)
        face.panel(center, _STORY + .55, span - .17, 1.02, .009, "#91A7AC")
        face.box(center, _STORY + 1.08, span - .14, .077, .02, .078, _FRAME)
        inner = _Facade(g, 0, -side, -outside + 2.28 - side * shift, span)
        inner.panel(center, _STORY + .55, span - .17, 1.02, .009, "#91A7AC")
        inner.box(center, _STORY + 1.08, span - .14, .077, .02, .078, _FRAME)
        # The bridge is read at close range from the north teaching court.
        # Three-metre mullion spacing gives the glazing a believable rhythm
        # while keeping the bridge envelope and passage completely unchanged.
        for x in range(-7, 22, 3):
            face.box(x, _STORY + .53, .052, 1.08, .016, .06, _FRAME)
        for row in range(2, 6):
            z = row * _STORY + 1.82
            for i, x in enumerate((-7.9, -2.3, 3.3, 8.9, 14.5, 20.1)):
                face.window(x, z, 4.48, 2.83, _GLASS[(i + row) % 4])
                face.panel(x + 1.52, z, .076, 2.66, .038, _FRAME)
                face.panel(x + 1.94, z, .052, 2.66, .038, _FRAME)
                face.box(x, z - .31, 4.46, .055, .077, .055, _FRAME)
                for baluster in range(-5, 6):
                    face.box(x + baluster * .39, z - .85, .028, 1.06, .089, .038, _FRAME)


def _boshi(g, w, d, f):
    gap = 20.0
    height = f * _STORY
    wing = (w - gap) / 2
    g.group("红砖双翼")
    for side in (-1, 1):
        cx = side * (gap + wing) / 2
        _block(g, cx, 0, wing, d, 0, .42, _PLINTH)
        _block(g, cx, 0, wing, d, .42, height, _BRICK)
        _roof(g, cx, 0, wing, d, height, inset=True)
        for facing in (-1, 1):
            _grid(_Facade(g, 0, facing, d / 2, wing), cx, 4.15, range(f), width=.65)
        _grid(_Facade(g, side, 0, w / 2, d), 0, 4.9, range(f), width=.48)

    g.group("二层挑高柱廊与平直双层玻璃桥")
    front = -d / 2
    platform = 2 * _STORY
    rear = front + 10
    for x in (-8.85, -4.55, 4.55, 8.85):
        _block(g, x, front + .88, .85, .86, 0, platform, _STONE)
    _block(g, 0, (front + rear) / 2, gap + .08, 10, platform - .31, platform + .22, _STONE)
    _block(g, 0, (front + rear) / 2, gap + .08, 10, platform + 2 * _STORY - .14,
           platform + 2 * _STORY + .22, _ROOF)
    _block(g, 0, rear - .60, gap + .08, .80, platform - .79, platform - .20, _BRICK)
    for y, sign in ((front, -1), (rear, 1)):
        face = _Facade(g, 0, sign, sign * y, gap)
        face.box(0, platform + _STORY + .08, gap, .31, -.03, .23, _BRICK)
        for i in range(10):
            for row in range(2, 4):
                face.window(2 * i - 9, row * _STORY + 1.90, 1.96, 3.27,
                            _GLASS[(i // 2 + row) % 4], split=True)
    g.group("博识楼 · 红色入口横幅与白色门厅")
    for y in (front - .10, rear + .10):
        g.box((0, y, 6.48), (11.6, .14, .72), "#A93432")
        g.box((0, y + (-.12 if y < 0 else .12), 4.34), (13.8, .10, .14), _STONE)


def _lab_gallery(g, w, d, f):
    """Light ground-passage gallery along the existing laboratory wing axis."""
    g.group("实验区架空纵廊")
    depth = .83 * d
    bottom = _STORY
    top = f * _STORY
    for x in range(-42, 43, 8):
        for side in (-1, 1):
            _block(g, x, side * (depth / 2 - .68), .57, .61, 0, bottom, _STONE)
    _block(g, 0, 0, w, depth, bottom - .25, bottom + .19, _STONE)
    _block(g, 0, 0, w, depth, bottom + .19, top, "#B7B5AC")
    _roof(g, 0, 0, w, depth, top)
    for side in (-1, 1):
        face = _Facade(g, 0, side, depth / 2, w)
        _grid(face, 0, 4.5, range(1, f), width=.91, height=2.72)


def _east_block(g, w, d, f, v, college):
    """Retain the mapped east-side masses where ground photo coverage is thin."""
    height = f * _STORY
    g.group("砖墙、浅灰基座与平屋面")
    _block(g, 0, 0, w, d, 0, .55, _PLINTH)
    _block(g, 0, 0, w, d, .55, height, _BRICK_RETURN if college else _BRICK)
    _roof(g, 0, 0, w, d, height, inset=True)
    g.group("窗列")
    for side in (-1, 1):
        front = _Facade(g, 0, side, d / 2, w)
        _grid(front, 0, 3.6 if college else 4.5, range(f), width=.62, variant=v)
        end = _Facade(g, side, 0, w / 2, d)
        _grid(end, 0, 5.4, range(f), width=.42, variant=v)
        if college:
            for u in (-w / 2 + .66, w / 2 - .66):
                front.box(u, height / 2, .80, height - .18, -.01, .17, _BRICK)


def _ribbon(g, points, width, z, color):
    """Mitred edges keep the stone inlay continuous through right-angle bends."""
    normals = []
    for (x, y), (xx, yy) in zip(points, points[1:]):
        length = hypot(xx - x, yy - y)
        normals.append((-(yy - y) / length, (xx - x) / length))
    verts = []
    for i, (x, y) in enumerate(points):
        ax, ay = normals[max(i - 1, 0)]
        bx, by = normals[min(i, len(normals) - 1)]
        distance = width / (2 * (1 + ax * bx + ay * by))
        dx, dy = (ax + bx) * distance, (ay + by) * distance
        verts.extend(((x + dx, y + dy, z), (x - dx, y - dy, z)))
    faces = [(i + 1, i + 3, i + 2, i) for i in range(0, len(verts) - 2, 2)]
    g.mesh(verts, faces, color)


def _hedge(g, a, b, width, ground, height, palette):
    """A clipped strip with eased shoulders and slight variation in the top."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    ux, uy = dx / length, dy / length
    for i in range(3):
        start = -length / 2 + length * i / 3 + .03
        end = -length / 2 + length * (i + 1) / 3 - .03
        color = palette[i % len(palette)]
        half = width / 2
        bevel = .15
        corners = ((start + bevel, -half), (end - bevel, -half),
                   (end, -half + bevel), (end, half - bevel),
                   (end - bevel, half), (start + bevel, half),
                   (start, half - bevel), (start, -half + bevel))
        squared = [(x + u * ux - v * uy, y + v * ux + u * uy) for u, v in corners]
        g.poly(squared, ground, ground + height - .11, color)
        inset = .82
        top = [(x + u * ux - inset * v * uy, y + inset * v * ux + u * uy)
               for u, v in corners]
        verts = [(px, py, ground + height - .11) for px, py in squared]
        verts += [(px, py, ground + height) for px, py in top]
        faces = [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)]
        g.mesh(verts, faces + [tuple(range(8, 16))], color)


def _sandstone(g):
    g.group("中轴绿岛与红砂石")
    # The small island is on the N/S axis and has two walkable sides.
    g.poly([(-1.98, 8.28), (-1.57, 7.87), (1.59, 7.87), (1.98, 8.28),
            (1.98, 11.20), (1.59, 11.61), (-1.57, 11.61), (-1.98, 11.20)],
           .074, .20, "#A3A297")
    g.box((0, 9.74, .229), (3.18, 2.73, .057), "#7E9D60")
    theta = -.27
    u, v = cos(theta), sin(theta)
    profile = [(-1.38, .28), (1.10, .28), (1.37, .57), (1.06, 1.21),
               (.39, 1.36), (-.53, 1.28), (-1.34, .83)]
    face_y = -.41
    verts = [(x * u - y * v, 9.74 + x * v + y * u, z)
             for y, contour_scale in ((face_y, 1.), (.47, .91))
             for px, pz in profile
             for x, z in ((px * contour_scale, .28 + (pz - .28) * contour_scale),)]
    n = len(profile)
    faces = [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
    faces.extend(((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n))
    g.mesh(verts, faces, "#9A6252")
    g.group("砂石题字")
    g.text("春晖广场", (v * .423, 9.74 - u * .423, .85), .32, "#D8B469", theta)


def _court_ground(g):
    g.group("灰白石板铺装")
    # Keep both ends of the east/west path open to the site roads.
    g.poly([(-83, -4.3), (-48, -7.8), (-41.9, -22.6), (41.9, -22.6),
            (48, -7.8), (70, -4.3), (70, 4.3), (48, 7.8), (41.9, 22.6),
            (-41.9, 22.6), (-48, 7.8), (-83, 4.3)], 0, .074, _PAVER)
    # Each portal has a full-width stone threshold and a narrower approach.
    for side in (-1, 1):
        _block(g, 0, side * 41.9, 7.8, 38.6, 0, .070, "#CCCCC3")
        _block(g, 0, side * 35.65, 17.96, 26.22, 0, .072, _PAVER)
        _block(g, 0, side * 15.0, 16.7, 15.1, .073, .075, "#D8D6CD")
        for x in (-6.86, 6.86):
            # Weathered transverse joints in the wider stone apron.
            for y in (8.94, 11.17, 13.40, 15.63, 17.86, 20.09):
                g.box((x, side * y, .075), (2.35, .046, .004), "#C0BFB6")

    g.group("深灰回纹石板铺装")
    for sx in (-1, 1):
        for sy in (-1, 1):
            # Open ends and offset inner returns keep the continuous angles visible.
            run = [(8.0, 21.4), (8.0, 13.0), (10.0, 13.0), (10.0, 19.4),
                   (11.9, 19.4), (11.9, 6.3), (37.8, 6.3), (37.8, 4.4),
                   (33.5, 4.4), (33.5, 2.7), (52.9, 2.7), (52.9, 3.7),
                   (67.2, 3.7)]
            _ribbon(g, [(sx * x, sy * y) for x, y in run], .20, .082, _INLAY)

    g.group("春晖广场 · 浅灰低对比方形回纹铺装")
    lw, line_z = .16, .084
    island = (-2.05, 2.05, 7.80, 11.68)
    for origin_y in ((244.0 - _COURT_Y), (268.0 - _COURT_Y)):
        for ox in (-4.6, 0.0, 4.6):
            for oy in (-4.6, 0.0, 4.6):
                cx, cy = ox, origin_y + oy
                for side in (3.2, 1.8):
                    h1, h2 = side / 2 + lw / 2, side / 2 - lw / 2
                    bars = (
                        (cx - h1, cx + h1, cy - h1, cy - h2),
                        (cx - h1, cx + h1, cy + h2, cy + h1),
                        (cx - h1, cx - h2, cy - h2, cy + h2),
                        (cx + h2, cx + h1, cy - h2, cy + h2),
                    )
                    for bx0, bx1, by0, by1 in bars:
                        if (bx0 < island[1] and bx1 > island[0]
                                and by0 < island[3] and by1 > island[2]):
                            continue
                        g.mesh([(bx0, by0, line_z), (bx1, by0, line_z),
                                (bx1, by1, line_z), (bx0, by1, line_z)],
                               [(0, 1, 2, 3)], "#B5B3AA")

    g.group("春晖广场 · 门廊前绿篱")
    hedge_palette = ("#2E4F32", "#29482D", "#2E4F32")
    for sy in (-1, 1):
        for x0, x1 in ((-9.8, -5.4), (5.4, 9.8)):
            _hedge(g, (x0, sy * 15.7), (x1, sy * 15.7), .46, .074, .36, hedge_palette)

    g.group("四块绿地 · 酒红与黄绿双层绿篱")
    dark = ("#693B43", "#704049", "#673E48")
    light = ("#7A8B43", "#829249", "#778945")
    for sx in (-1, 1):
        for sy in (-1, 1):
            outline = [(sx * x, sy * y) for x, y in
                       ((12.85, 19.9), (18.6, 9.4), (40.9, 9.4), (40.9, 21.6), (15.6, 21.6))]
            turf = [(sx * x, sy * y) for x, y in
                    ((13.22, 19.91), (18.8, 9.65), (40.63, 9.65),
                     (40.63, 21.32), (15.7, 21.32))]
            g.poly(outline, .074, .225, "#A6A499")
            g.poly(turf, .225, .265, "#7E9D60")
            _hedge(g, (sx * 18.95, sy * 10.10), (sx * 40.31, sy * 10.10), .87, .266, .47, dark)
            _hedge(g, (sx * 19.45, sy * 11.04), (sx * 40.06, sy * 11.04), .94, .266, .76, light)
            _hedge(g, (sx * 13.93, sy * 19.39), (sx * 18.67, sy * 10.61), .8, .266, .45, dark)
            _hedge(g, (sx * 15.03, sy * 19.52), (sx * 19.31, sy * 11.58), .88, .266, .73, light)
    _sandstone(g)
    g.group("春晖广场 · 红色入口横幅与对景标识")
    for x, y in ((-31.8, -21.9), (31.8, 21.9)):
        g.box((x, y, 3.10), (7.8, .16, .62), "#A93432")
        g.box((x, y + (.18 if y < 0 else -.18), 2.67), (8.5, .09, .10), _STONE)


def _boshi_forecourt(g):
    g.group("入口灰石铺面")
    _block(g, 0, 0, 38.0, 5.55, 0, .068, _PAVER)
    g.group("博识楼前庭 · 深灰石狮与石基座")
    _block(g, 0, 0, 3.2, 1.8, 0, 1.0, "#4B4D4B")
    _block(g, 0, .12, 1.34, 1.04, 1.0, 1.92, "#5E615E")
    _block(g, 0, -.10, 1.08, .90, 1.86, 2.14, "#5E615E")
    _block(g, 0, -.28, .84, .70, 2.06, 2.54, "#5E615E")
    _block(g, 0, -.65, .54, .26, 2.08, 2.36, "#5E615E")
    _block(g, 0, -.24, .62, .50, 2.53, 2.60, "#5E615E")
    for side in (-1, 1):
        _block(g, side * .43, -.60, .30, .48, 1.0, 1.28, "#5E615E")
        _block(g, side * .46, .30, .34, .42, 1.0, 1.46, "#5E615E")
        _block(g, side * .40, -.24, .22, .24, 2.40, 2.60, "#555856")
        _block(g, side * .43, -.28, .16, .22, 2.12, 2.48, "#555856")

    g.group("博识楼前庭 · 四只石花钵与深绿灌")
    for x in (-4.4, -2.8, 2.8, 4.4):
        g.cyl((x, .05, .32), .37, .64, "#CFC8BA", n=12)
        g.cyl((x, .05, .71), .45, .18, "#CFC8BA", n=12)
        g.ell((x, .05, .88), (.39, .39, .30), "#385C39", n=10, rings=5)


def _palm_planter(g):
    g.group("博才楼 · 圆形石砌花坛")
    n, ro, ri = 24, 3.2, 2.82
    ob = [(ro * cos(tau * i / n), ro * sin(tau * i / n), 0.0) for i in range(n)]
    ot = [(x, y, .45) for x, y, _ in ob]
    it = [(ri * cos(tau * i / n), ri * sin(tau * i / n), .45) for i in range(n)]
    ib = [(x, y, 0.0) for x, y, _ in it]
    outer_sides = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    top_sides = [(i + n, (i + 1) % n + n, (i + 1) % n + 2 * n, i + 2 * n)
                 for i in range(n)]
    inner_sides = [(i + 2 * n, (i + 1) % n + 2 * n, (i + 1) % n + 3 * n, i + 3 * n)
                   for i in range(n)]
    g.mesh(ob + ot + it + ib, outer_sides + top_sides + inner_sides, "#B9B2A2")
    soil = [(2.80 * cos(tau * i / n), 2.80 * sin(tau * i / n)) for i in range(n)]
    g.poly(soil, .36, .40, "#4B3B30")


def _bocai_plaza(g):
    """Light-grey stone-paved forecourt from the west walk to the colonnade."""
    g.group("浅灰砖石广场与分缝")
    w, d = 27.7, 34.0
    g.box((0, 0, .026), (w, d, .052), "#ABA89F")
    nx, ny = 19, 28
    dx, dy = w / nx, d / ny
    tones = ("#CDD0C8", "#C7C4BB", "#CFCCC2", "#C3C0B7")
    for i in range(nx):
        for j in range(ny):
            cx = -w / 2 + (i + .5) * dx
            cy = -d / 2 + (j + .5) * dy
            border = i in (0, nx - 1) or j in (0, ny - 1)
            color = "#B9B6AD" if border else tones[(i * 3 + j * 5) % 4]
            g.box((cx, cy, .056), (dx - .018, dy - .018, .012), color)


def court(campus):
    """Install the new pair of arc bridges, the two axes and the Bóshí forecourt."""
    for name, y in zip(("博学楼", "博闻楼"), _MAIN_Y):
        north = y > _COURT_Y
        slogan = "考风考纪严明公正诚信" if north else "满怀信心沉着应考"
        campus.put(8, f"{name} · 架空弧廊", (_COURT_X, y),
                   lambda g, s=slogan: _arc_bridge(g, s), pi if north else 0)
        campus.reserve(_COURT_X, y, 18.7, 35.0)
        fold_y = y + (-1 if north else 1) * (14.5 + _RETURN_DEPTH / 2)
        for side, x in (("西", 565 + _RETURN_WIDTH / 2), ("东", 683 - _RETURN_WIDTH / 2)):
            campus.reserve(x, fold_y, _RETURN_WIDTH + 1.7, _RETURN_DEPTH + 1.5)
            campus.rectangles.append((f"{name} · {side}折翼", x, fold_y,
                                      _RETURN_WIDTH, _RETURN_DEPTH))
    campus.put(8, "春晖广场", (_COURT_X, _COURT_Y), _court_ground)
    campus.reserve(_COURT_X, _COURT_Y, 85.5, 45.5)
    campus.paths.extend((((541, 251), (694, 251), 8.6), ((624, 190), (624, 256), 7.8),
                         ((624, 265), (624, 312), 7.8)))
    for x in (621.1, 626.9):
        route = ((624, 256), (x, 257.5), (x, 263.4), (624, 265))
        campus.paths.extend((a, b, 2.9) for a, b in zip(route, route[1:]))
    # Use the site's existing instanced camphors, also used by the film foliage pass.
    rng = Random(16528748)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for x, y, h in ((20.2, 17.9, 9.3), (24.9, 14.25, 9.35), (29.1, 19.15, 10.8),
                            (34.6, 14.35, 9.95), (37.7, 18.83, 9.4)):
                campus.plants.plant(_COURT_X + sx * x + rng.uniform(-.42, .42),
                                    _COURT_Y + sy * y + rng.uniform(-.40, .40),
                                    h + rng.uniform(-.59, .59), "platanus", z=.265)

    campus.put(8, "博识楼 · 入口前庭", (761, 152.27), _boshi_forecourt)
    campus.reserve(761, 152.27, 39.4, 5.65)
    for x in (745.4, 776.6):
        campus.plants.plant(x, 152.65, 7.6, "platanus", z=.069)

    px, py = 702.2, 235.0
    campus.put(8, "博才楼西侧棕榈花坛", (px, py), _palm_planter)
    campus.reserve(px, py, 7.2, 7.2)
    campus.put(8, "博才楼西侧砖石广场", (706.65, 237.0), _bocai_plaza)
    campus.reserve(706.65, 237.0, 27.7, 34.0)
    campus.plants.plant(px - .85, py - .55, 7.5, "palm", z=.40)
    campus.plants.plant(px + .75, py + .65, 9.0, "palm", z=.40)
