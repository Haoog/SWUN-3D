"""Aviation Campus library exteriors in local metres (+X east, +Y north).

Library guide (identities and levels):
https://lib.swun.edu.cn/_mediafile/tsg/2019/07/07/3qkuldgkmp.pdf
Ground photographs of both entrances:
https://www.sohu.com/a/201653653_120237
South entrance, courtyard, clock and plaza:
https://lib.swun.edu.cn/images/banner726.png
https://www.vrqjcs.com/p/c761f3b65fdac266
https://www.sohu.com/a/941033761_121404568 (October 2025)
North curved entrance, wings and the campus road:
https://www.bilibili.com/video/BV1jnAFzSEMg/ (48 s)
Roof footprints and library-to-library link:
https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9

Relative roof outlines follow the satellite. Dimensions are fitted to the
campus plan, with photo-based elevations and a schematic window schedule.
"""

from math import cos, hypot, pi, radians, sin, tau


BRICK = "#8D4639"
BRICK_SIDE = "#89483B"
BRICK_SOUTH = "#A05745"
STONE = "#D9D7D1"
CAP = "#E8E5DA"
BASE = "#B8B6B0"
ROOF = "#949497"
FRAME = "#394D55"
REVEAL = "#69564D"
GLASS = "#425D69"
GLASS_LIGHT = "#718C98"
GLASS_CURVE = "#607E8B"
SPANDREL = "#8D9EA1"
GOLD = "#DDB46F"
DIAL = "#E6DBBD"

# The south and west faces are visible in the courtyard photographs.
CLOCK_CENTER = (17.62, -38.5, 28.90)
CLOCK_HALF = 2.02
CLOCK_FACES = ("south", "west")


def _solid(g, x0, x1, y0, y1, z0, z1, color):
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
          (x1 - x0, y1 - y0, z1 - z0), color)


def _normal(side):
    return 1 if side in ("north", "east") else -1


def _point(side, u, line, z):
    return (u, line, z) if side in ("south", "north") else (line, u, z)


def _panel(g, side, line, u0, u1, z0, z1, depth, color):
    dimensions = (u1 - u0, depth, z1 - z0)
    if side in ("east", "west"):
        dimensions = (depth, u1 - u0, z1 - z0)
    g.box(_point(side, (u0 + u1) / 2, line, (z0 + z1) / 2), dimensions, color)


def _face(g, side, line, u0, u1, z0, z1, color):
    verts = [_point(side, u, line, z)
             for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
    face = (0, 1, 2, 3) if side in ("south", "east") else (3, 2, 1, 0)
    g.mesh(verts, [face], color)


def _jamb(g, side, front, back, opening, color):
    u0, u1, z0, z1 = opening
    corners = ((u0, z0), (u1, z0), (u1, z1), (u0, z1))
    vertices = [_point(side, u, d, z) for d in (front, back) for u, z in corners]
    faces = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    if side in ("north", "west"):
        faces = [face[::-1] for face in faces]
    g.mesh(vertices, faces, color)


def _wall_face(g, side, line, bounds, openings, color):
    """Tile the masonry around clear rectangular apertures."""
    u0, u1, z0, z1 = bounds
    heights = sorted({z0, z1, *(z for _, _, a, b in openings for z in (a, b))})
    for low, high in zip(heights, heights[1:]):
        cursor = u0
        for a, b, _, _ in sorted(o for o in openings if o[2] <= low < o[3]):
            if a > cursor:
                _face(g, side, line, cursor, a, low, high, color)
            cursor = b
        if cursor < u1:
            _face(g, side, line, cursor, u1, low, high, color)


def _glazing(g, side, line, opening, columns, rows, *, doors=False, awnings=False):
    """A dark grid and fitted opaque glass. The model is exterior-only."""
    u0, u1, z0, z1 = opening
    step = (u1 - u0) / columns
    gap = 0.048
    outward = _normal(side)
    heights = [z0 + (z1 - z0) * row for row in rows]
    _face(g, side, line - outward * 0.026, *opening, FRAME)
    for i in range(columns):
        a, b = u0 + step * i + gap, u0 + step * (i + 1) - gap
        for row, (lo, hi) in enumerate(zip(heights, heights[1:])):
            tone = GLASS_CURVE if (i // 2 + row * 3) % 7 in (1, 4) else GLASS
            if len(rows) > 5 and row % 3 == 2:
                tone = SPANDREL
            if awnings and row % 3 == 0 and i % 4 == 1:
                verts = [_point(side, u, line + outward * d, z)
                         for u, d, z in ((a, .24, lo + gap), (b, .24, lo + gap),
                                         (b, -.028, hi - gap), (a, -.028, hi - gap))]
                face = (0, 1, 2, 3) if side in ("south", "east") else (3, 2, 1, 0)
                g.mesh(verts, [face], GLASS_LIGHT)
            else:
                _face(g, side, line, a, b, lo + gap, hi - gap, tone)
        if doors and i % 3 in (1, 2):
            h = b - .13 if i % 3 == 1 else a + .13
            _panel(g, side, line + outward * .042, h - .019, h + .019,
                   z0 + .86, z0 + 1.20, .09, STONE)


def _wall(g, side, line, bounds, windows, color, *, holes=()):
    # Window coordinates refer to the outside edge of each masonry opening.
    _wall_face(g, side, line, bounds, [*holes, *(window[0] for window in windows)], color)
    for opening, columns, rows, awnings in windows:
        inset = line - _normal(side) * .25
        _jamb(g, side, line, inset, opening, REVEAL)
        _glazing(g, side, inset, opening, columns, rows, awnings=awnings)


def _roof_rect(g, x0, x1, y0, y1, z, edge_color=BRICK):
    _solid(g, x0 - .10, x1 + .10, y0 - .10, y1 + .10, z - .18, z + .17, ROOF)
    for side, axis, u0, u1 in (("south", y0, x0, x1), ("north", y1, x0, x1)):
        _panel(g, side, axis, u0 - .12, u1 + .12, z + .10, z + .54, .25, edge_color)
    for side, axis, u0, u1 in (("west", x0, y0, y1), ("east", x1, y0, y1)):
        _panel(g, side, axis, u0 + .12, u1 - .12, z + .10, z + .54, .25, edge_color)
    if edge_color == BRICK_WARM:
        from rooftops import south_library

        south_library(g, (x0, x1, y0, y1), z + .17)


def _stairs(g, side, line, u0, u1, top, steps):
    outward = _normal(side)
    for index in range(steps):
        a = line + outward * index * .38
        _panel(g, side, a + outward * .19, u0, u1, 0,
               top * (steps - index) / (steps + 1), .38, BASE)


def _roof_ramp(g, x0, x1, y0, y1, z, left, right, color):
    xy = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    verts = [(x, y, z) for x, y in xy]
    verts.extend((x, y, h) for (x, y), h in zip(xy, (left, right, right, left)))
    g.mesh(verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                   (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], color)


# Dock points use the existing, independent origins in plan.Campus.
# Elevation is the finished upper-level floor, in metres.
SOUTH_WEST_DOCK = (-61.0, 3.0, 5.20)
SOUTH_NORTH_DOCK = (-46.0, 22.0, 5.20)
NORTH_SOUTH_DOCK = (74.0, -20.5, 5.20)
LINK_WIDTH = 7.4
LINK_ROOF_Z = 9.78

SOUTH_FRONT = -18.0
SOUTH_REAR = SOUTH_NORTH_DOCK[1]
SOUTH_MAIN = (-31.6, 12.1)
BRICK_WARM = "#B86A50"
BRICK_RECESS = "#8F574D"
GLASS_SHADE = "#3D525C"
SOFFIT = "#CDCBC1"
SIGN_STONE = "#89919A"


def _bands(u0, u1, levels, count, *, margin=1.0, fill=.72, panes=2):
    """Repeat the structural bay module with margin at the building corners."""
    pitch = (u1 - u0 - 2 * margin) / count
    return [((u0 + margin + (i + (1 - fill) / 2) * pitch,
              u0 + margin + (i + (1 + fill) / 2) * pitch, lo, hi),
             panes, (0, .24, 1), False)
            for lo, hi in levels for i in range(count)]


def _dock_portal(g, side, line, center, width, floor, height):
    """A recessed pass-through at the face of a building-side landing."""
    u0, u1 = center - width / 2, center + width / 2
    outward = _normal(side)
    opening = (u0, u1, floor, floor + height)
    _jamb(g, side, line, line - outward * .82, opening, SOFFIT)
    _panel(g, side, line - outward * .38, u0, u1, floor - .24, floor, .87, BASE)
    return opening


def _south_entrance(g):
    x0, x1 = SOUTH_MAIN
    front = SOUTH_FRONT
    g.group("南馆广场入口 · 白色圆柱、台阶与退入玻璃门")
    _solid(g, x0, x1, front - .91, front + 4.83, 0, .60, BASE)
    _stairs(g, "south", front - .91, x0 + .05, x1 - .08, .60, 4)
    _glazing(g, "south", front + 3.12, (x0 + .34, x1 - .32, .60, 4.68),
             19, (0, .72, 1), doors=True)
    for side, axis in (("west", x0), ("east", x1)):
        _panel(g, side, axis, front, front + 4.84, 0, 4.77, .41, BRICK_SIDE)
    for x in (-29.1, -22.6, -16.1, -9.6, -3.1, 3.4, 9.9):
        g.cyl((x, front + .33, 2.64), .42, 4.08, STONE, n=16)
        g.cyl((x, front + .33, .645), .445, .09, BASE, n=16)
        g.cyl((x, front + .33, 1.27), .425, .15, SOFFIT, n=16)
    _solid(g, x0, x1, front - .02, front + 4.83, 4.66, 5.02, SOFFIT)
    g.group("南馆正面 · 灰石楣板分缝")
    sign_start, sign_end = -15.4, 7.4
    _panel(g, "south", front - .038, sign_start, sign_end, 4.92, 6.24, .11, SIGN_STONE)
    for level in (5.28, 5.76):
        _face(g, "south", front - .098, sign_start, sign_end, level, level + .018, FRAME)
    for index in range(10):
        x = sign_start + (sign_end - sign_start) * (index + 1) / 11
        _face(g, "south", front - .10, x, x + .016, 4.92, 6.24, FRAME)
    g.group("南馆正面 · 圖書館题字")
    for x, char in zip((-8.0, -4.76, -1.52), "圖書館"):
        g.text(char, (x, front - .128, 5.64), 1.05, GOLD)
    g.text("趙樸初題", (1.49, front - .126, 5.35), .35, GOLD)


def _south_centre(g):
    x0, x1 = SOUTH_MAIN
    front = SOUTH_FRONT
    g.group("南馆主楼 · 红砖与横向分层幕墙")
    windows = [
        ((-13.8, 7.65, 6.56, 18.50), 13,
         (0, .12, .24, .33, .45, .56, .65, .77, .89, 1), True),
    ]
    for z in (6.84, 10.92, 15.00):
        for left, right in ((-30.25, -22.96), (-21.61, -15.20)):
            windows.append(((left, right, z, z + 2.68), 5, (0, .47, 1), True))
    for z in (7.10, 11.14, 15.19, 19.88):
        windows.append(((8.78, 11.00, z, z + 1.08), 2, (0, 1), False))
    levels = ((19.63, 21.56),)
    windows.extend(_bands(-31.0, 8.13, levels, 5, margin=.45, fill=.966, panes=5))
    _wall(g, "south", front, (x0, x1, 4.88, 22.40), windows, BRICK_WARM)
    for i in range(1, 5):
        x = -30.55 + i * (39.13 - .9) / 5
        _panel(g, "south", front + .08, x - .12, x + .12, 19.63, 21.56, .20, STONE)
    # The horizontal cladding courses are visible behind the returned bays.
    for z in (6.38, 10.55, 14.65, 18.83):
        _face(g, "south", front - .006, x0, -14.45, z, z + .024, BRICK_SOUTH)
    _wall(g, "north", SOUTH_REAR, (x0, x1, .08, 22.40),
          _bands(x0, x1, ((1.1, 3.91), (5.38, 8.31), (9.84, 12.43),
                         (13.94, 16.53), (18.42, 21.0)), 7, fill=.78, panes=3),
          BRICK)
    _face(g, "west", x0, -18.0, -15.8, 20.48, 22.40, BRICK_SIDE)
    _face(g, "east", x1, front, -11.3, .08, 22.40, BRICK_SIDE)
    _face(g, "east", x1, -11.3, 19.2, 20.61, 22.40, BRICK_SIDE)
    _face(g, "east", x1, 19.2, SOUTH_REAR, .08, 22.40, BRICK_SIDE)
    g.group("南馆主楼屋顶 · 斜升女儿墙与后退屋脊")
    _roof_rect(g, x0, x1, front, SOUTH_REAR, 22.40, BRICK_WARM)
    # The 2017 plaza and 2025 October views show the red wedge along the front.
    _roof_ramp(g, -15.8, 8.0, -12.4, -10.76, 22.46, 22.78, 26.30, BRICK_WARM)
    _solid(g, -16.0, 8.4, -3.9, 7.7, 22.40, 23.25, ROOF)
    _solid(g, -5.9, 8.39, -3.88, 7.73, 23.25, 23.71, SOFFIT)
    _solid(g, -15.94, 8.56, 7.63, 7.94, 22.73, 24.04, BRICK_SIDE)


def _south_west(g):
    x0, x1 = SOUTH_WEST_DOCK[0], SOUTH_MAIN[0]
    y0, y1, height = -19.2, SOUTH_REAR, 20.55
    g.group("南馆西翼 · 进深错落与明德楼侧廊桥门洞")
    levels = ((1.0, 3.75), (5.25, 7.84), (9.29, 11.95), (13.39, 15.98), (17.5, 19.49))
    _wall(g, "south", y0, (x0, x1, .07, height),
          _bands(x0, x1, levels, 5, fill=.66, panes=3), BRICK_WARM)
    _wall(g, "east", x1, (y0, SOUTH_FRONT, .07, height), [], BRICK_SIDE)
    dock = _dock_portal(g, "west", x0, SOUTH_WEST_DOCK[1], 5.4, SOUTH_WEST_DOCK[2], 3.53)
    g.group("南馆西翼 · 校园路立面与二层落点")
    west = _bands(y0, y1, levels, 7, fill=.59, panes=3)
    west = [w for w in west if not (w[0][2] < dock[3] and w[0][3] > dock[2]
                                   and w[0][0] < dock[1] and w[0][1] > dock[0])]
    _wall(g, "west", x0, (y0, y1, .07, height), west, BRICK_SIDE, holes=(dock,))
    _glazing(g, "west", x0 + 1.14, dock, 4, (0, .76, 1), doors=True)

    g.group("南馆西翼 · 北面馆间廊桥内接")
    dock = _dock_portal(g, "north", y1, SOUTH_NORTH_DOCK[0], LINK_WIDTH, SOUTH_NORTH_DOCK[2], 3.61)
    windows = _bands(x0, x1, (levels[0], *levels[2:]), 5, fill=.74, panes=3)
    _wall(g, "north", y1, (x0, x1, .07, height), windows, BRICK, holes=(dock,))
    _glazing(g, "north", y1 - 1.13, dock, 5, (0, .73, 1), doors=True)
    _solid(g, x0, x1, y0 + .45, y1 - .42, 0, .35, BASE)
    g.group("南馆西翼屋顶 · 高低两段与后退楼梯间")
    _roof_rect(g, x0 + .15, x1, y0, y1 - .12, height, BRICK_WARM)
    _solid(g, -43.4, -36.94, -17.78, -10.84, 20.55, 23.7, STONE)

    g.group("南馆西前翼 · 低出檐、砖墙与入口柱廊")
    x0, x1, y0, y1, height = -60.62, -36.3, -26.3, -19.12, 13.42
    _wall(g, "south", y0, (x0, x1, 4.47, height),
          _bands(x0, x1, ((5.28, 7.89), (9.34, 12.02)), 4, fill=.67, panes=3), BRICK_WARM)
    for side, x in (("west", x0), ("east", x1)):
        _wall(g, side, x, (y0, y1, 4.47, height),
              _bands(y0, y1, ((5.27, 7.88), (9.34, 12.01)), 1, margin=1.19, panes=2), BRICK_SIDE)
    _solid(g, x0, x1, y0 - .66, y1, 0, .48, BASE)
    _stairs(g, "south", y0 - .66, x0 + .23, x1 - .19, .47, 3)
    _glazing(g, "south", y0 + 2.77, (x0 + .27, x1 - .23, .48, 4.52),
             11, (0, .72, 1), doors=True)
    _solid(g, x0, x1, y0, y0 + 3.02, 4.43, 4.69, SOFFIT)
    for x in (-60.12, -54.22, -48.3, -42.39, -36.54):
        g.cyl((x, y0 + .42, 2.48), .33, 4.04, STONE, n=14)
    for side, x in (("west", x0), ("east", x1)):
        _glazing(g, side, x, (y0 + 2.76, y1, .48, 4.46), 4, (0, .74, 1))
    g.group("南馆西翼屋顶 · 广场侧低出挑")
    _roof_rect(g, x0, x1, y0, y1, height, BRICK_WARM)


def _south_east(g):
    x0, split0, split1, x1 = 23.9, 29.2, 43.6, 58.82
    y0, court0, court1, y1 = -16.85, -6.45, 7.06, SOUTH_REAR - .19
    g.group("南馆东翼屋顶 · 围合中庭与错层")
    for a, b, c, d, roof in ((x0, x1, y0, court0, 20.45),
                             (x0, split0, court0, court1, 20.14),
                             (split1, x1, court0, court1, 21.02),
                             (x0, x1, court1, y1, 21.18)):
        _roof_rect(g, a, b, c, d, roof, BRICK_WARM)
    g.group("南馆东翼 · 红砖外墙与进深转折")
    outside = ((1.01, 3.78), (5.41, 7.97), (9.61, 12.24),
               (13.79, 16.44), (18.42, 19.53))
    for side, line, u0, u1, end, count in (
        ("south", y0, x0, x1, 20.45, 6),
        ("north", y1, x0, x1, 21.18, 6),
        ("east", x1, y0, court0, 20.45, 2),
        ("east", x1, court0, court1, 21.02, 3),
        ("east", x1, court1, y1, 21.18, 3),
        ("west", x0, y0, -11.33, 20.45, 1),
        ("west", x0, -11.33, court1, 20.45, 0),
        ("west", x0, court1, 19.3, 21.18, 0),
        ("west", x0, 19.3, y1, 21.18, 0),
    ):
        windows = _bands(u0, u1, outside, count, margin=.60, fill=.62, panes=2) if count else []
        _wall(g, side, line, (u0, u1, .08, end), windows, BRICK_WARM if side == "south" else BRICK)
    g.group("南馆东翼 · 开敞采光中庭和内廊")
    inner_levels = ((5.36, 8.01), (9.94, 12.60), (14.06, 16.74), (18.04, 19.55))
    _solid(g, split0, split1, court0, court1, 0, 4.81, BASE)
    for side, line, a, b, height in (
        ("north", court0, split0, split1, 20.45),
        ("south", court1, split0, split1, 21.18),
        ("east", split0, court0, court1, 20.14),
        ("west", split1, court0, court1, 21.02),
    ):
        _wall(g, side, line, (a, b, 4.81, height),
              _bands(a, b, inner_levels, 3, margin=.65, fill=.72, panes=2), BRICK_RECESS)
        _panel(g, side, line + _normal(side) * .11, a + .21, b - .21, 4.81, 4.93, .26, BASE)

    g.group("南馆连廊 · 玻璃退台及白石柱梁")
    x0, x1, z0, z1 = SOUTH_MAIN[1], x0, 4.57, 20.62
    _glazing(g, "south", -11.25, (x0, x1, z0, z1), 7,
             (0, .14, .27, .39, .50, .63, .75, .87, 1))
    for z in (4.50, 8.60, 12.62, 16.62, 20.62):
        _panel(g, "south", -11.48, x0, x1, z, z + .33, .65, STONE)
    _solid(g, x0, x1, -13.39, -7.82, 4.38, 4.73, SOFFIT)
    _solid(g, x0, x1, -14.36, -8.00, 0, .50, BASE)
    _stairs(g, "south", -14.36, x0 + .15, x1 - .17, .50, 3)
    _glazing(g, "south", -8.12, (x0, x1, .50, 4.43), 6, (0, .72, 1), doors=True)
    for x in (x0 + .38, (x0 + x1) / 2, x1 - .37):
        g.box((x, -12.47, 2.46), (.68, .71, 3.94), CAP)
    _wall(g, "north", 19.3, (x0, x1, .08, z1),
          _bands(x0, x1, ((1.1, 3.74), *inner_levels), 2, margin=.35, fill=.87, panes=3), BRICK_SIDE)
    g.group("南馆连廊屋顶")
    _roof_rect(g, x0, x1, -11.51, 19.3, z1, SOFFIT)


def _library_link(g):
    # The street here is the internal east-west road at world Y=22.
    # plan.SOUTH + (-46, 57.5) == plan.NORTH + (74, -20.5).
    x, start, floor = SOUTH_NORTH_DOCK
    end = 57.5
    x0, x1 = x - LINK_WIDTH / 2, x + LINK_WIDTH / 2
    head = LINK_ROOF_Z
    g.group("南北图书馆 · 校园路架空连廊")
    _solid(g, x0 - .13, x1 + .13, start - .08, end + .08, floor - .43, floor, SOFFIT)
    for side, line in (("west", x0), ("east", x1)):
        windows = _bands(start, end, ((6.02, 8.62),), 14, margin=1.04, fill=.44, panes=1)
        _wall(g, side, line, (start, end, floor, head - .21), windows, BRICK_WARM)
        for z in (5.28, 8.95):
            _panel(g, side, line + .04 * _normal(side), start, end, z, z + .105, .11, BRICK_SOUTH)
    g.group("南北图书馆 · 连廊浅色条形屋面")
    _solid(g, x0 - .22, x1 + .22, start - .15, end + .16, head - .23, head + .06, SOFFIT)
    _solid(g, x0 - .03, x - .68, start + .04, end - .04, head, head + .18, CAP)
    _solid(g, x + .29, x1 + .03, start + .04, end - .04, head, head + .18, CAP)
    for u in (x - .69, x + .29):
        _solid(g, u - .06, u + .06, start + .08, end - .08, head + .06, head + .24, BASE)


def clock_axis(side):
    """Return the facade pivot and outward rotation axis in South Library local metres."""
    if side not in CLOCK_FACES:
        raise ValueError(f"Clock face is only modeled on {CLOCK_FACES}")
    x, y, z = CLOCK_CENTER
    if side == "south":
        return (x, y - CLOCK_HALF - .075, z), (0, -1, 0)
    return (x - CLOCK_HALF - .075, y, z), (-1, 0, 0)


def _clock(g, side, hours, minutes):
    label = {"south": "南", "west": "西"}[side]
    (x, y, z), axis = clock_axis(side)
    right = (1, 0) if side == "south" else (0, -1)

    def at(u, v, d=0):
        return x + right[0] * u + axis[0] * d, y + right[1] * u + axis[1] * d, z + v

    g.group(f"南馆钟塔 · {label}面刻度与轴帽")
    for index in range(12):
        angle = index * tau / 12
        u, v = sin(angle), cos(angle)
        a = .98 if index % 3 == 0 else 1.04
        g.beam(at(a * u, a * v, -.047), at(1.29 * u, 1.29 * v, -.047),
               .064 if index % 3 == 0 else .050, DIAL, n=6)
    g.beam(at(0, 0, -.082), at(0, 0, .20), .102, DIAL, n=12)

    # Point to 12 at zero, then clockwise when looking directly at the dial.
    for name, angle, reach, width, d in (
        ("时针", (hours + minutes / 60) * tau / 12, .77, .088, .055),
        ("分针", minutes * tau / 60, 1.03, .056, .139),
    ):
        u, v = sin(angle), cos(angle)
        g.group(f"南馆钟塔 · {label}面{name}")
        g.beam(at(-.15 * u, -.15 * v, d), at(reach * u, reach * v, d), width, DIAL, n=8)


def _tower_wall(g, side, line, low, high, brick):
    """Masonry ring with unglazed apertures and a visible inside return."""
    x, y, _ = CLOCK_CENTER
    half = 1.88
    center = x if side in ("south", "north") else y
    depth = .38
    start = center - half
    finish = center + half
    # The east and west walls fit between the continuous front and back piers.
    if side in ("east", "west"):
        start += depth
        finish -= depth
    sill, lintel = 32.05, 33.94
    opening = (center - 1.04, center + 1.04)
    for z0, z1 in ((low, sill), (lintel, high)):
        _panel(g, side, line, start, finish, z0, z1, depth, brick)
    for a, b in ((start, opening[0]), (opening[1], finish)):
        _panel(g, side, line, a, b, sill, lintel, depth, brick)
    _panel(g, side, line, *opening, sill - .064, sill + .012, depth + .13, STONE)
    for z in (32.21, 32.40, 32.60):
        _panel(g, side, line - _normal(side) * .15, *opening, z, z + .031, .034, FRAME)


def _south_tower(g, hours, minutes):
    x, y, _ = CLOCK_CENTER
    a = CLOCK_HALF
    x0, x1, y0, y1 = x - a, x + a, y - a, y + a
    g.group("南馆钟塔 · 实心砖竖井与西侧竖缝")
    _solid(g, x0 - .12, x1 + .12, y0 - .12, y1 + .12, 0, .17, BASE)
    _solid(g, x0 + .34, x1, y0, y1, .14, 27.34, BRICK_WARM)
    slit = [((y - .25, y + .19, base, base + .87), 1, (0, 1), False)
            for base in (3.42, 4.52, 5.62, 6.72, 7.82, 8.92, 10.02, 11.12,
                         12.22, 13.32, 14.42, 15.52, 16.62, 17.72, 18.82, 19.92)]
    _wall(g, "west", x0, (y0, y1, .14, 27.34), slit, BRICK_SIDE)
    for side, line in (("south", y0), ("north", y1)):
        _face(g, side, line, x0, x0 + .34, .14, 27.34, BRICK_WARM)
    _face(g, "south", y0 - .008, x0 + .23, x0 + .27, .21, 27.32, BRICK_SOUTH)
    for z_joint in (8.12, 16.28, 24.46):
        _face(g, "south", y0 - .006, x0 + .34, x1, z_joint, z_joint + .021, BRICK_SOUTH)

    g.group("南馆钟塔 · 砖钟面与上下浅石压线")
    # All clock surfaces remain behind the original animation pivot planes.
    _solid(g, x0, x1, y0, y1, 27.34, 30.62, BRICK_SOUTH)
    for height in (27.37, 30.54):
        _solid(g, x0 - .11, x1 + .11, y0 - .11, y1 + .11,
               height - .088, height + .088, CAP)
        _solid(g, x0 - .145, x1 + .145, y0 - .145, y1 + .145,
               height + .045, height + .088, STONE)

    g.group("南馆钟塔 · 通透钟室、内侧横栏和单坡砖冠")
    half, depth, crown = 1.88, .38, 34.91
    for side, center in (("south", y), ("north", y), ("east", x), ("west", x)):
        line = center + _normal(side) * (half - depth / 2)
        _tower_wall(g, side, line, 30.61, crown, BRICK_WARM if side != "west" else BRICK_SIDE)
    _roof_ramp(g, x - half, x + half, y - half, y + half,
               crown, 36.70, 35.20, BRICK_WARM)
    for side in CLOCK_FACES:
        _clock(g, side, hours, minutes)


def build_south(g, *, clock_hours=10, clock_minutes=10):
    """Build the South Library, clock tower, and the link over the internal road."""
    _south_centre(g)
    _south_west(g)
    _south_east(g)
    _south_entrance(g)
    _south_tower(g, clock_hours, clock_minutes)
    _library_link(g)


def _arc(cx, cy, radius, start, end, segments):
    return [(cx + radius * cos(start + (end - start) * i / segments),
             cy + radius * sin(start + (end - start) * i / segments))
            for i in range(segments + 1)]


def _north_outline(x0, x1, y0, y1, radius):
    return [(x0, y0), (x1, y0),
            *_arc(x1 - radius, y1 - radius, radius, 0, pi / 2, 16),
            (x0, y1)]


def _north_path(x0, x1, y0, y1, radius, bays_north, bays_east):
    cx, cy = x1 - radius, y1 - radius
    north = [(x0 + (cx - x0) * i / bays_north, y1) for i in range(bays_north)]
    corner = _arc(cx, cy, radius, pi / 2, 0, 16)
    east = [(x1, cy + (y0 - cy) * i / bays_east) for i in range(1, bays_east + 1)]
    return [*north, *corner, *east]


def _north_glass(g, path, levels, *, opening=False):
    # Clockwise path. The left normal is outwards.
    for index, (a, b) in enumerate(zip(path, path[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        ux, uy = dx / length, dy / length
        left = (a[0] + ux * .039, a[1] + uy * .039)
        right = (b[0] - ux * .039, b[1] - uy * .039)
        for row, (lo, hi) in enumerate(zip(levels, levels[1:])):
            opened = opening and (index % 9 in (2, 3)) and row in (2, 6)
            bottom, top = (.27, .022) if opened else (.045, .045)
            tone = GLASS_CURVE if row % 3 == 1 else GLASS
            if index % 13 in (5, 6, 7) and row % 4 != 1:
                tone = GLASS_SHADE
            if opened:
                tone = GLASS_LIGHT
            corners = ((left, lo + .031, bottom), (left, hi - .031, top),
                       (right, hi - .031, top), (right, lo + .031, bottom))
            g.mesh([(x - uy * d, y + ux * d, z) for (x, y), z, d in corners],
                   [(0, 1, 2, 3)], tone)


def _north_pavilion(g):
    x0, x1, y0, y1, radius = 26.20, 82.92, NORTH_SOUTH_DOCK[1], 19.91, 14.96
    g.group("北馆东端 · 转角连续玻璃幕墙")
    g.poly(_north_outline(x0, x1, y0 + 1.41, y1, radius), 5.49, 23.62, FRAME)
    # Match the glass and backing arc. The white ledges project beyond both.
    path = _north_path(x0 + .81, x1, y0 + 1.24, y1, radius, 16, 13)
    _north_glass(g, path, (5.89, 7.31, 8.80, 10.50, 12.19, 14.09,
                           15.78, 17.66, 19.54, 21.39, 23.43), opening=True)

    g.group("北馆曲面白边 · 悬挑顶檐与连续裙梁")
    edge = _north_outline(x0 - .55, x1 + .81, y0 - .44, y1 + .81, radius + .81)
    g.poly(edge, 23.47, 24.86, CAP)
    g.poly(_north_outline(x0 - .44, x1 + .69, y0 - .34, y1 + .69, radius + .69),
           23.38, 23.52, SOFFIT)
    g.poly(_north_outline(x0 - .55, x1 + .81, y0 + 1.38, y1 + .81, radius + .81),
           4.93, 5.98, STONE)
    _solid(g, x0 - .44, x0 + .74, y1 - .55, y1 + .69, 5.87, 23.51, CAP)
    _solid(g, x1 - .53, x1 + .69, y0 - .33, y0 + 1.24, 5.87, 23.51, CAP)

    g.group("北馆东端 · 外凸白框阅览窗")
    u0, u1, z0, z1 = -15.0, -1.55, 10.19, 17.31
    front = x1 + 1.38
    opening = (u0 + .95, u1 - .95, z0 + .95, z1 - 1.02)
    _wall_face(g, "east", front, (u0, u1, z0, z1), [opening], CAP)
    _jamb(g, "east", front, front - .45, opening, STONE)
    _glazing(g, "east", front - .45, opening, 6, (0, .22, .72, 1))
    _jamb(g, "east", x1, front, (u0, u1, z0, z1), SOFFIT)
    for z in (11.32, 11.52, 11.72):
        _face(g, "east", front - .38, opening[0] + .03, opening[1] - .03, z, z + .031, BASE)
    _panel(g, "east", front - .36, u0, u1, z0 - .055, z0 + .021, .82, SOFFIT)

    g.group("北馆东门 · 转角架空柱列与连续后退门面")
    ground = _north_outline(x0 - .43, x1 + .74, y0 - .35, y1 + .70, radius + .75)
    g.poly(ground, 0, .43, BASE)
    _stairs(g, "east", x1 + .73, y0 + .38, 3.76, .43, 3)
    # Structurally the entrance is behind the edge of the upper-floor slab.
    inset = (x0 + .27, x1 - 3.26, y0 + .33, y1 - 3.26, radius - 1.45)
    g.poly(_north_outline(*inset), .43, 4.93, FRAME)
    lobby = _north_path(*inset, 15, 12)
    _north_glass(g, lobby, (.43, 3.62, 4.90))
    for y in (-18.60, -12.20, -5.62, 1.43, 6.32):
        g.box((x1 - 1.14, y, 2.73), (.85, .81, 4.61), CAP)
    corner = _arc(x1 - radius, y1 - radius, radius - 1.26, .42, 1.48, 3)
    for x, y in (*corner, (62.2, 18.64), (54.4, 18.64), (46.6, 18.64),
                 (38.8, 18.64), (30.9, 18.64)):
        g.box((x, y, 2.73), (.77, .82, 4.61), CAP)
    for y in (-10.5, -9.37, -4.01, -2.88):
        _panel(g, "east", x1 - 3.14, y - .02, y + .02, 1.28, 1.61, .085, STONE)

    g.group("北馆南面 · 砖侧翼与二层馆间廊桥内接")
    dock = _dock_portal(g, "south", y0, NORTH_SOUTH_DOCK[0], LINK_WIDTH,
                        NORTH_SOUTH_DOCK[2], 3.61)
    wings = _bands(x0, x1, ((6.0, 8.68),), 10, fill=.62, panes=2)
    openings = [w for w in wings if w[0][1] <= dock[0] or w[0][0] >= dock[1]]
    openings.extend(_bands(x0, x1, ((1.05, 3.57), (10.88, 13.48), (15.4, 17.84),
                                     (19.47, 21.65)), 10, fill=.60, panes=2))
    _wall(g, "south", y0, (x0, x1, .43, 23.51), openings, BRICK, holes=(dock,))
    _glazing(g, "south", y0 + 1.11, dock, 5, (0, .73, 1), doors=True)
    _north_stele(g, 86.0, -6.0)
    _north_arc_bed(g, 86.0, -6.0)

    g.group("北馆弧面屋顶 · 弧檐后的设备列")
    g.poly(_north_outline(x0 + .27, x1 - .32, y0 + .25, y1 - .32, radius - .32),
           24.84, 24.99, ROOF)
    for i in range(7):
        y = -13.1 + i * 3.82
        _solid(g, 63.8, 67.05, y - .53, y + .53, 24.99, 25.60, BASE)
        _face(g, "east", 67.057, y - .37, y + .37, 25.13, 25.36, FRAME)


def _north_stele(g, x, y):
    g.group("北馆东门 · 镌字立石")
    # Irregular natural boulder: 1.4m thick along X, 3.4m wide along Y, 2.5m high.
    # East inscription face stays planar at x + .70 facing the approach viewer.
    base_xy = [(x + .70, y - 1.45), (x + .70, y + 1.45), (x + .35, y + 1.70),
               (x - .55, y + 1.66), (x - .70, y + .20), (x - .62, y - 1.62)]
    mid_scale = (.96, .98, 1.01, .99, .96, .98)
    top_z = (2.42, 2.50, 2.46, 2.34, 2.28, 2.38)
    mid_xy = [(x + (px - x) * mid_scale[i], y + (py - y) * mid_scale[i])
              for i, (px, py) in enumerate(base_xy)]
    top_xy = [(x + .70, y - 1.42), (x + .70, y + 1.40), (x + .28, y + 1.62),
              (x - .48, y + 1.54), (x - .62, y + .18), (x - .54, y - 1.50)]
    vertices = ([(px, py, 0.0) for px, py in base_xy]
                + [(px, py, 1.72) for px, py in mid_xy]
                + [(px, py, zz) for (px, py), zz in zip(top_xy, top_z)])
    faces = [(5, 4, 3, 2, 1, 0), (12, 13, 14, 15, 16, 17)]
    for start in (0, 6):
        for i in range(6):
            j = (i + 1) % 6
            faces.append((start + i, start + j, start + j + 6, start + i + 6))
    g.mesh(vertices, faces, "#A8A397")
    face_x = x + .702
    for char, zc in (("圖", 1.95), ("書", 1.26), ("館", .57)):
        g.text(char, (face_x, y, zc), .56, "#6E4338", angle=pi / 2)


def _north_arc_bed(g, x, y):
    """Curved low shrub bed around the east side of the library stele."""
    g.group("北馆东门 · 立石弧形矮花坛")
    r_in, r_out, h = 4.9, 6.1, .45
    a0, a1 = radians(-82.0), radians(82.0)
    steps = 56

    def ring_strip(ra, rb, za, zb, color):
        for i in range(steps):
            t0 = a0 + (a1 - a0) * i / steps
            t1 = a0 + (a1 - a0) * (i + 1) / steps
            pts = [(x + ra * cos(t0), y + ra * sin(t0)),
                   (x + rb * cos(t0), y + rb * sin(t0)),
                   (x + rb * cos(t1), y + rb * sin(t1)),
                   (x + ra * cos(t1), y + ra * sin(t1))]
            g.poly(pts, za, zb, color)

    # Outer and inner stone curbs with raised coping, dark soil, and clipped hedge.
    ring_strip(r_out - .14, r_out, 0.0, h, "#C6C1B5")
    ring_strip(r_in, r_in + .14, 0.0, h, "#C6C1B5")
    ring_strip(r_in + .14, r_out - .14, 0.0, .28, "#4B3E32")
    ring_strip(r_in + .15, r_out - .15, .28, .42, "#345B37")
    for t in (a0, a1):
        ux, uy = cos(t), sin(t)
        nx, ny = -uy * .07, ux * .07
        p0 = (x + r_in * ux, y + r_in * uy)
        p1 = (x + r_out * ux, y + r_out * uy)
        quad = [(p0[0] - nx, p0[1] - ny), (p1[0] - nx, p1[1] - ny),
                (p1[0] + nx, p1[1] + ny), (p0[0] + nx, p0[1] + ny)]
        g.poly(quad, 0.0, h, "#C6C1B5")
    for i in range(57):
        t = a0 + (a1 - a0) * i / 56
        rm = (r_in + r_out) * .5
        g.ell((x + rm * cos(t), y + rm * sin(t), .42), (.24, .24, .09), "#345B37", 6, 3)


def _north_brick(g):
    # The west slab and the eastern brick body are separated by a shallow joint.
    wings = ((-82.8, -32.20, -17.05, 18.23, 22.42, 10),
             (-25.33, 26.22, -18.8, 18.77, 23.68, 10))
    for index, (x0, x1, y0, y1, roof, bays) in enumerate(wings):
        g.group("北馆西砖翼 · 南北窗带" if index == 0 else "北馆中段砖翼 · 南北窗带")
        floors = ((1.05, 3.64), (5.22, 7.71), (9.40, 12.01),
                  (13.40, 16.04), (17.66, 20.52))
        _solid(g, x0 + .1, x1, y0 + .10, y1 - .10, 0, .43, BASE)
        _wall(g, "south", y0, (x0, x1, .43, roof),
              _bands(x0, x1, floors, bays, fill=.72, panes=2), BRICK)
        _wall(g, "north", y1, (x0, x1, .43, roof),
              _bands(x0, x1, floors, bays, fill=.67, panes=3), BRICK_WARM)
        _wall(g, "west", x0, (y0, y1, .43, roof),
              _bands(y0, y1, floors, 6, fill=.62, panes=2), BRICK_SIDE)
        _wall(g, "east", x1, (y0, y1, .43, roof),
              _bands(y0, y1, floors, 6, fill=.60, panes=2) if index == 0 else [], BRICK_SIDE)
        g.group("北馆砖翼屋顶 · 错落长条和设备台")
        _roof_rect(g, x0, x1, y0, y1, roof)
        # Roof rectangles and their alternating setbacks follow the satellite.
        for a, b, offset in ((x0 + .72, x0 + 20.0, 0), (x0 + 23.28, x1 - .81, -.30)):
            _solid(g, a, b, y1 - 6.42 + offset, y1 - .66 + offset,
                   roof + .14, roof + 1.31, BRICK_WARM)
            _solid(g, a - .13, b + .12, y1 - 6.53 + offset, y1 - .54 + offset,
                   roof + 1.28, roof + 1.48, ROOF)
    g.group("北馆西翼与中段 · 退台狭缝连接")
    for side, line in (("south", -12.71), ("north", 13.32)):
        _wall(g, side, line, (-32.20, -25.33, .12, 21.32),
              _bands(-32.20, -25.33, ((1.0, 4.13), (5.31, 8.66), (9.51, 12.87),
                                       (13.73, 16.99), (17.98, 20.26)),
                     1, margin=.35, fill=.94, panes=3), BRICK_RECESS)
    _roof_rect(g, -32.20, -25.33, -12.71, 13.32, 21.32, SOFFIT)
    _solid(g, -32.19, -25.32, -12.70, 13.31, 0, .42, BASE)


def build_north(g):
    """Build the two brick wings and North Library's curved east entrance."""
    _north_brick(g)
    _north_pavilion(g)
