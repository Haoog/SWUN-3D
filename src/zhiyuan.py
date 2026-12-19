"""智远楼。坐标为米，-Y 临梦云湖。主楼原点为校园 (331, 65)。

南立面按 2025 年校方平视照片与 2026 年校方航拍。屋顶外缘及西侧低楼
按卫星影像估计。西侧低楼由总图独立放置，需预留地块和漫游碰撞。
"""

BRICK = "#BB4C50"
BRICK_ALT = "#BF5153"
BRICK_SHADOW = "#953C41"
STAIR_RED = "#B63840"
STAIR_CAP = "#C0464C"
STONE = "#E0E0DB"
STONE_SHADE = "#C7CBCA"
SOFFIT = "#D0D3D3"
PAVING = "#C4BFB4"
METAL = "#505C60"
DARK = "#39474C"
GLASS = ("#4C7089", "#567B93", "#4F748C")
GLASS_DARK = "#354F65"
GLASS_BRIGHT = "#61829A"
RAIL_GLASS = "#81999F"
ROOF = "#C5C7C3"

WEST, EAST = -43.0, 43.0
SOUTH, NORTH = -17.76, 19.5
OPEN_WEST, OPEN_EAST = -9.25, 12.28
ROOF_LEVEL, PARAPET = 23.2, 23.91
LOW_BRICK = 8.55
ROWS = ((9.03, 12.21), (13.14, 16.40), (17.38, 20.61))
TERRACE_LEVEL = 0.744
ENTRANCE_BACK = -6.55

# 相对主楼的偏移。低楼局部坐标以自己的建筑中心为原点。
WEST_ANNEX_OFFSET = (-59.0, -4.65)
WEST_ANNEX_WIDTH = 29.5
WEST_ANNEX_DEPTH = 23.6
WEST_ANNEX_HEIGHT = 11.12


def _box(g, x0, x1, y0, y1, z0, z1, color):
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
          (x1 - x0, y1 - y0, z1 - z0), color)


def _face(g, side, u0, u1, z0, z1, color, out=0.0, depth=0.25):
    """立面板件。u 沿立面，out 为向外偏移，depth 向内。"""
    if side == "south":
        _box(g, u0, u1, SOUTH - out, SOUTH - out + depth, z0, z1, color)
    elif side == "north":
        _box(g, u0, u1, NORTH + out - depth, NORTH + out, z0, z1, color)
    elif side == "west":
        _box(g, WEST - out, WEST - out + depth, u0, u1, z0, z1, color)
    else:
        _box(g, EAST + out - depth, EAST + out, u0, u1, z0, z1, color)


def _pane(g, side, lo, hi, bottom, top, glass, *, out=-0.34, vent=False):
    frame = 0.049
    _face(g, side, lo, hi, bottom, top, DARK, out, 0.16)
    _face(g, side, lo + frame, hi - frame, bottom + frame, top - frame,
          glass, out + 0.019, 0.032)
    if vent:
        stile = lo + 0.33 * (hi - lo)
        _face(g, side, stile, stile + 0.055, bottom + frame, top - 0.59, METAL,
              out + 0.05, 0.068)
        _face(g, side, lo + frame, hi - frame, top - 0.63, top - 0.57,
              METAL, out + 0.052, 0.072)
        _face(g, side, lo + frame, hi - frame, bottom + frame, bottom + 0.55,
              GLASS_DARK, out + 0.042, 0.059)
        for step in (0.18, 0.39, 0.56):
            _face(g, side, lo + 0.026, hi - 0.026, bottom + step, bottom + step + 0.034,
                  METAL, out + 0.069, 0.072)
    _face(g, side, lo - 0.016, hi + 0.016, bottom - 0.053, bottom - 0.002,
          METAL, out + 0.092, 0.28)


def _brick_row(g, side, a, b, z0, z1, count, row):
    pitch = (b - a) / count
    inset = 0.127 * pitch
    end = a
    for i in range(count):
        left = a + i * pitch + inset
        right = a + (i + 1) * pitch - inset
        tone = BRICK_ALT if (i + row * 2) % 7 == 4 else BRICK
        _face(g, side, end, left, z0, z1, tone, depth=0.81)
        glass = GLASS[(i // 4 + row) % len(GLASS)]
        if side == "south" and (i + 5 * row) % 11 == 6:
            glass = GLASS_DARK
        _pane(g, side, left, right, z0, z1, glass, vent=side == "south")
        end = right
    _face(g, side, end, b, z0, z1, BRICK, depth=0.81)


def _brick_bands(g, side, a, b):
    start = LOW_BRICK
    for bottom, top in ROWS:
        _face(g, side, a, b, start, bottom, BRICK, depth=0.81)
        start = top
    _face(g, side, a, b, start, ROOF_LEVEL + 0.24, BRICK, depth=0.81)


def _oriel(g, a, b, levels, count, blank_left, blank_right):
    """实拍可辨的三个不对称白框。内部深灰窗槛按照片可见形态处理。"""
    low, high = a + blank_left, b - blank_right
    bottom, top = levels[0][0], levels[-1][1]
    for u0, u1 in ((a, low), (high, b)):
        _face(g, "south", u0, u1, bottom, top, STONE, 0.53, 1.32)
    for z0, z1 in ((bottom, bottom + 0.11), (top - 0.14, top)):
        _face(g, "south", low, high, z0, z1, STONE, 0.543, 1.33)
    for row, (z0, z1) in enumerate(levels):
        _face(g, "south", low, high, z0 + 0.11, z0 + 0.60, METAL, 0.156, 0.58)
        if row:
            _face(g, "south", low, high, levels[row - 1][1], z0 + 0.11,
                  METAL, 0.174, 0.63)
        for i in range(count):
            pitch = (high - low) / count
            left = low + i * pitch
            _pane(g, "south", left + 0.014, left + pitch - 0.014,
                  z0 + 0.60, z1 - 0.13, GLASS[(i // 2 + row) % len(GLASS)], out=0.12)


def _south_brick(g):
    g.group("湖面西翼砖柱与深格窗")
    _brick_bands(g, "south", WEST - 0.01, OPEN_WEST)
    for row, (z0, z1) in enumerate(ROWS):
        spans = ((-40.90, -11.15, 21),)
        if row == 1:
            spans = ((-40.90, -37.49, 2), (-23.08, -11.15, 9))
        for a, b, count in spans:
            _brick_row(g, "south", a, b, z0, z1, count, row)
        for a, b in ((WEST - 0.01, -40.90), (-11.15, OPEN_WEST)):
            _face(g, "south", a, b, z0, z1, BRICK, depth=0.81)
    g.group("西翼白框横窗")
    _oriel(g, -37.50, -23.07, ((13.04, 16.51),), 7, 3.04, 0.19)

    g.group("湖面东翼砖柱与深格窗")
    _brick_bands(g, "south", OPEN_EAST, EAST + 0.01)
    for row, (z0, z1) in enumerate(ROWS):
        start, count = (21.76, 7) if row == 0 else (13.99, 13)
        _brick_row(g, "south", start, 32.26, z0, z1, count, row + 1)
        _brick_row(g, "south", 39.42, 41.22, z0, z1, 2, row + 1)
        _face(g, "south", 41.22, EAST + 0.01, z0, z1, BRICK, depth=0.81)
        if row:
            _face(g, "south", OPEN_EAST, start, z0, z1, BRICK, depth=0.81)
    g.group("东翼白框凸窗")
    _oriel(g, 32.24, 39.44, ((8.92, 12.13), (12.98, 16.27), (17.19, 20.76)),
           3, 0.30, 2.65)
    _oriel(g, 12.17, 21.78, ((8.77, 12.32),), 5, 0.17, 2.28)


def _rail(g, x0, x1, y, z, sections, *, screened=False):
    pitch = (x1 - x0) / sections
    _box(g, x0, x1, y - 0.032, y + 0.032, z + 1.021, z + 1.076, METAL)
    if screened:
        _box(g, x0, x1, y - 0.025, y + 0.025, z + 0.06, z + 0.955, RAIL_GLASS)
    else:
        _box(g, x0, x1, y - 0.021, y + 0.021, z + 0.18, z + 0.222, METAL)
    for i in range(sections + 1):
        x = x0 + pitch * i
        _box(g, x - 0.031, x + 0.031, y - 0.03, y + 0.03, z, z + 1.052, METAL)


def _terrace(g):
    g.group("南广场与建筑基座")
    # 保持 V2 人物所在的台面标高和东西落脚范围，建筑围护独立收窄。
    west, east = -54.36, 54.36
    plinth = "#B7B2A8"
    _box(g, west, east, -25.08, SOUTH, -0.017, 0.716, plinth)
    _box(g, WEST - 0.33, EAST + 0.33, SOUTH, 20.21, -0.017, TERRACE_LEVEL, PAVING)
    edges = (-25.08, -22.64, -20.25, SOUTH)
    for y0, y1 in zip(edges, edges[1:]):
        for i in range(27):
            pitch = (east - west) / 27
            x = west + i * pitch
            _box(g, x + 0.012, x + pitch - 0.012, y0 + 0.012, y1 - 0.012,
                 0.712, TERRACE_LEVEL, PAVING)
    g.group("台基端墙与石阶")
    for a, b in ((-54.34, -42.0), (-33.1, -15.05), (15.05, 33.1), (42, 54.34)):
        _box(g, a, b, -25.19, -24.88, -0.01, 0.63, STONE_SHADE)
        _box(g, a, b, -25.21, -24.86, 0.63, 0.774, STONE)
    for a, b in ((-42.0, -33.1), (-15.05, 15.05), (33.1, 42.0)):
        for i in range(5):
            y = -27.78 + 0.54 * i
            top = TERRACE_LEVEL * (i + 1) / 5
            _box(g, a, b, y, y + 0.54, -0.01, top, PAVING)
            _box(g, a, b, y - 0.016, y + 0.043, top - 0.043, top - 0.007, STONE)
    for x in (-40.8, -13.8, 13.8, 40.8):
        g.beam((x, -27.65, 0.99), (x, -25.02, 1.596), 0.035, METAL)
        for y, z in ((-27.57, 0.149), (-26.48, 0.447), (-25.19, TERRACE_LEVEL)):
            _box(g, x - 0.022, x + 0.022, y - 0.022, y + 0.022, z, z + 0.84, METAL)


def _base_wing(g, side, lo, hi, count):
    """落地玻璃置于石柱之后，二层玻璃带再退一层。"""
    pitch = (hi - lo) / count
    _face(g, side, lo, hi, 0.744, 0.96, STONE_SHADE, -0.79, 1.40)
    _face(g, side, lo, hi, 4.03, 5.04, STONE, -0.68, 1.80)
    _face(g, side, lo, hi, 7.82, LOW_BRICK, SOFFIT, -0.54, 2.2)
    _face(g, side, lo, hi, 4.99, 5.15, DARK, -1.91, 0.99)
    for i in range(count):
        start = lo + i * pitch
        end = start + pitch
        _face(g, side, start, start + 0.43, 0.96, 4.03, STONE, -0.69, 1.58)
        mid = (start + 0.43 + end) / 2
        _pane(g, side, start + 0.445, mid - 0.016, 0.97, 3.99,
              GLASS[(i // 3) % len(GLASS)], out=-1.78)
        _pane(g, side, mid + 0.016, end - 0.023, 0.97, 3.99, GLASS_BRIGHT, out=-1.78)
        _pane(g, side, start + 0.065, end - 0.021, 5.15, 7.82,
              GLASS[(i // 3 + 1) % len(GLASS)], out=-2.28)
    _face(g, side, hi - 0.03, hi + 0.28, 0.96, 4.03, STONE, -0.69, 1.58)


def _entrance(g):
    g.group("入口中廊与石柱")
    _box(g, -10.72, 10.65, -16.95, 0.7, 4.04, 4.86, STONE)
    _box(g, -10.69, 10.65, -17.07, -16.81, 4.04, 4.86, STONE)
    for x in (-10.17, 10.05):
        _box(g, x - 0.43, x + 0.43, -16.94, -15.99, 0.741, 4.08, STONE)
    for x in (-7.60, 7.78):
        g.cyl((x, -13.54, 2.39), 0.325, 3.32, STONE, n=16)
    for x in (-9.62, 9.42):
        _box(g, x - 0.32, x + 0.32, -16.82, -16.01, 4.86, 8.35, STONE_SHADE)
    _rail(g, -9.27, 9.09, -16.73, 4.9, 12)

    g.group("门厅退进玻璃门与侧墙")
    for a, b in ((-11.9, -10.48), (10.25, 12.85)):
        _box(g, a, b, -14.23, 1.48, 0.736, 4.03, SOFFIT)
    _box(g, -10.49, 10.25, ENTRANCE_BACK - 0.06, ENTRANCE_BACK + 0.32, 3.29, 4.04, SOFFIT)
    for i in range(12):
        a = -10.45 + 1.72 * i
        b = a + 1.72
        _box(g, a, a + 0.079, ENTRANCE_BACK - 0.08, ENTRANCE_BACK + 0.17,
             0.746, 3.29, METAL)
        _box(g, a + 0.077, b, ENTRANCE_BACK, ENTRANCE_BACK + 0.083,
             2.70, 3.24, GLASS_BRIGHT)
        _box(g, a, b, ENTRANCE_BACK - 0.08, ENTRANCE_BACK + 0.17,
             2.66, 2.75, METAL)
        if i not in (5, 6):
            _box(g, a + 0.081, b, ENTRANCE_BACK, ENTRANCE_BACK + 0.083,
                 0.766, 2.67, GLASS[i // 4 % len(GLASS)])
        if i in (4, 7):
            _box(g, a + 0.87, a + 0.92, ENTRANCE_BACK - 0.105, ENTRANCE_BACK - 0.015,
                 0.99, 1.33, STONE_SHADE)
    _box(g, 10.19, 10.27, ENTRANCE_BACK - 0.08, ENTRANCE_BACK + 0.17,
         0.746, 3.29, METAL)
    # 门后地面和顶棚延伸一段，让低视点看到前厅进深。
    _box(g, -10.44, 10.22, -5.98, 1.52, 3.62, 4.058, SOFFIT)
    _box(g, -10.46, 10.25, 1.28, 1.71, 0.742, 4.04, DARK)


def _sloping_prism(g, x0, x1, y0, y1, z0, z1, bottom, top, color):
    vertices = [(x0, y0, z0 + bottom), (x1, y0, z1 + bottom),
                (x1, y0, z1 + top), (x0, y0, z0 + top),
                (x0, y1, z0 + bottom), (x1, y1, z1 + bottom),
                (x1, y1, z1 + top), (x0, y1, z0 + top)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    g.mesh(vertices, faces, color)


def _flight(g, x0, x1, y0, y1, west_z, east_z, *, solid):
    _sloping_prism(g, x0, x1, y0, y1, west_z, east_z, -0.35, -0.12, BRICK_SHADOW)
    if solid:
        _sloping_prism(g, x0, x1, y0 - 0.12, y0 + 0.039, west_z, east_z,
                       -0.36, 1.068, STAIR_RED)
        _sloping_prism(g, x0, x1, y0 - 0.136, y0 + 0.052, west_z, east_z,
                       1.053, 1.101, STAIR_CAP)
    else:
        g.beam((x0, y0 + 0.034, west_z + 1.05), (x1, y0 + 0.034, east_z + 1.05),
               0.032, METAL, n=4)
    for i in range(14):
        lo, hi = i / 14, (i + 1) / 14
        a, b = x0 + (x1 - x0) * lo, x0 + (x1 - x0) * hi
        za, zb = west_z + (east_z - west_z) * lo, west_z + (east_z - west_z) * hi
        _box(g, a, b, y0 + 0.04, y1, min(za, zb) - 0.13, max(za, zb), PAVING)
    g.beam((x0, y1 - 0.055, west_z + 1.055), (x1, y1 - 0.055, east_z + 1.055),
           0.035, METAL, n=4)
    for i in range(7):
        u = i / 6
        x, z = x0 + (x1 - x0) * u, west_z + (east_z - west_z) * u
        _box(g, x - 0.022, x + 0.022, y1 - 0.078, y1 - 0.024,
             z - 0.04, z + 1.06, METAL)
        if not solid:
            _box(g, x - 0.022, x + 0.022, y0 + 0.01, y0 + 0.058, z - 0.04, z + 1.05, METAL)


def _gallery(g, front, level, screened):
    right, left = OPEN_EAST - 0.11, -1.47
    _box(g, left, right, front, -11.05, level - 0.48, level, SOFFIT)
    _box(g, left, right, front - 0.045, front + 0.070, level - 0.49, level - 0.035,
         STONE_SHADE)
    _rail(g, left, right, front + 0.096, level, 10, screened=screened)
    _rail(g, left, right - 1.75, -11.16, level, 8)
    _box(g, right - 1.78, right + 0.18, -11.1, -3.61, level - 0.38, level, SOFFIT)
    g.beam((right - 1.75, -11.06, level + 1.07),
           (right - 1.75, -3.63, level + 1.07), 0.033, METAL, n=4)
    for y in (-11.1, -9.21, -7.32, -5.43, -3.63):
        _box(g, right - 1.782, right - 1.719, y - 0.033, y + 0.033,
             level, level + 1.07, METAL)


def _court(g):
    g.group("中庭白色洞口与红色底缘")
    _box(g, OPEN_WEST, OPEN_EAST, SOUTH, -3.64, 21.66, ROOF_LEVEL - 0.28, BRICK)
    _face(g, "south", OPEN_WEST, OPEN_EAST, ROOF_LEVEL - 0.28, ROOF_LEVEL + 0.25,
          BRICK, depth=0.65)
    _box(g, OPEN_WEST - 0.09, OPEN_EAST + 0.11, SOUTH - 0.09, -3.64,
         21.52, 21.67, SOFFIT)
    _box(g, OPEN_EAST - 0.082, OPEN_EAST + 0.116, SOUTH - 0.09, -3.63,
         8.55, 21.58, STONE)
    _box(g, OPEN_WEST - 0.082, OPEN_WEST + 0.116, -11.52, -3.63,
         8.55, 21.58, STONE)
    _box(g, OPEN_WEST - 0.082, OPEN_WEST + 0.116, SOUTH - 0.09, -17.09,
         8.55, 21.58, STONE)
    _box(g, OPEN_WEST - 1.79, OPEN_WEST - 1.69, -17.10, -11.52,
         8.55, 21.58, SOFFIT)
    _box(g, OPEN_WEST - 0.12, 21.78, SOUTH - 0.062, -10.91, 8.53, 8.77, STONE)
    _box(g, OPEN_WEST, 21.78, SOUTH - 0.022, -12.3, 8.04, 8.55, BRICK)
    _box(g, 10.58, OPEN_EAST - 0.085, -10.93, -3.61, 8.40, 8.73, SOFFIT)

    z_levels = (8.73, 12.94, 17.17)
    g.group("外廊内侧幕墙与层间梁")
    rear = -3.64
    for low, high in ((5.07, 7.98), (8.76, 12.45), (12.96, 16.69), (17.20, 20.52)):
        pitch = (OPEN_EAST - OPEN_WEST) / 12
        for i in range(12):
            x = OPEN_WEST + i * pitch
            _box(g, x + 0.042, x + pitch - 0.030, rear, rear + 0.098,
                 low + 0.048, high - 0.047, GLASS[(i // 4) % len(GLASS)])
            _box(g, x - 0.02, x + 0.031, rear - 0.04, rear + 0.099, low, high, METAL)
        for z in (low, high - 0.06):
            _box(g, OPEN_WEST, OPEN_EAST, rear - 0.047, rear + 0.12, z, z + 0.06, METAL)
        _box(g, OPEN_WEST, OPEN_EAST, rear - 0.052, rear + 0.122,
             high - 0.78, high - 0.726, METAL)
    for low, high, color in ((7.98, 8.76, SOFFIT), (12.45, 12.96, STONE_SHADE),
                             (16.69, 17.20, STONE_SHADE), (20.52, 21.56, BRICK)):
        _box(g, OPEN_WEST, OPEN_EAST, rear - 0.19, rear + 0.22, low, high, color)
    for x in (OPEN_WEST + 1.55, OPEN_EAST - 1.82):
        _box(g, x - 0.21, x + 0.21, rear - 0.63, rear + 0.11, 4.83, 21.54, SOFFIT)

    # 临湖可见两道完整的红色前跑。底部只保留退进的梯段和细护栏。
    x0, x1 = -8.85, -3.92
    for i, level in enumerate(z_levels):
        front = -15.89 if i == 0 else -16.56
        mid = (level + z_levels[i + 1]) / 2 if i < 2 else 19.24
        g.group(f"红色折梯与平台 · {i + 1}")
        _flight(g, x0, x1, front, -14.16, mid, level, solid=i > 0)
        _box(g, x1, -1.47, front - 0.11, -11.46, level - 0.31, level, PAVING)
        _box(g, OPEN_WEST - 1.71, x0, front, -11.48, mid - 0.35, mid, SOFFIT)
        if i == 0:
            _rail(g, x1, -1.47, front + 0.029, level, 2)
            _rail(g, OPEN_WEST - 1.71, x0, front + 0.029, mid, 2)
        else:
            _box(g, x1, -1.47, front - 0.116, front + 0.043,
                 level - 0.35, level + 1.075, STAIR_RED)
            _box(g, OPEN_WEST - 1.71, x0, front - 0.11, front + 0.043,
                 mid - 0.35, mid + 1.07, STAIR_RED)
        if i < len(z_levels) - 1:
            upper = z_levels[i + 1]
            _flight(g, x0, x1, -14.06, -11.47, mid, upper, solid=False)
        else:
            # 顶部平台从西侧返入砖翼，留出 2.28 米顶下净高。
            _box(g, OPEN_WEST - 1.678, OPEN_WEST - 1.659, -15.38, -12.22,
                 mid, 21.44, DARK)
        g.group(f"中庭水平连廊 · {i + 1}")
        _gallery(g, front + 0.86, level, screened=i > 0)


def _side_and_rear(g):
    for side, label, start, end, count in (
        ("west", "西侧", SOUTH + 0.02, NORTH - 0.02, 16),
        ("east", "东侧", SOUTH + 0.02, NORTH - 0.02, 16),
        ("north", "北面", WEST + 0.01, EAST - 0.01, 42),
    ):
        g.group(label + "红砖与竖窗")
        _brick_bands(g, side, start, end)
        for i, (lo, hi) in enumerate(ROWS):
            _brick_row(g, side, start + 0.82, end - 0.84, lo, hi, count, i)
            for a, b in ((start, start + 0.83), (end - 0.85, end)):
                _face(g, side, a, b, lo, hi, BRICK, depth=0.81)
        g.group(label + "石基与玻璃窗")
        _base_wing(g, side, start + 0.68, end - 0.92, 25 if side == "north" else 10)
        for a, b in ((start + 0.51, start + 0.70), (end - 0.9, end - 0.51)):
            _face(g, side, a, b, 0.745, LOW_BRICK, STONE, -0.67, 1.62)


def _roof(g):
    from rooftops import zhiyuan as finish_roof

    g.group("浅灰平屋面与女儿墙")
    _box(g, WEST + 0.02, EAST - 0.02, SOUTH + 0.02, NORTH - 0.02,
         ROOF_LEVEL - 0.34, ROOF_LEVEL, ROOF)
    for y in (SOUTH + 0.08, NORTH - 0.08):
        _box(g, WEST - 0.011, EAST + 0.011, y - 0.092, y + 0.21,
             ROOF_LEVEL, PARAPET - 0.064, BRICK)
        _box(g, WEST - 0.027, EAST + 0.027, y - 0.112, y + 0.22,
             PARAPET - 0.064, PARAPET, "#C3C4C0")
    for a, b in ((WEST - 0.012, WEST + 0.28), (EAST - 0.28, EAST + 0.012)):
        _box(g, a, b, SOUTH + 0.272, NORTH - 0.019,
             ROOF_LEVEL, PARAPET - 0.064, BRICK)
        _box(g, a - 0.014, b + 0.014, SOUTH + 0.31, NORTH - 0.011,
             PARAPET - 0.064, PARAPET, "#C3C4C0")

    g.group("三处低矮屋面突出体")
    equipment = []
    for x, y, w, d, height, vents in (
        (-20.15, 0.8, 16.7, 6.1, 2.31, ((-3.6, 4.2), (4.9, 2.35))),
        (0.1, 3.2, 8.6, 6.8, 2.93, ()),
        (21.0, 3.15, 10.9, 5.7, 2.33, ((0, 8.1),)),
    ):
        a, b = y - d / 2, y + d / 2
        top = ROOF_LEVEL + height
        equipment.append((x - w / 2 - .075, x + w / 2 + .075, a - .075, b + .075))
        _box(g, x - w / 2, x + w / 2, a, b, ROOF_LEVEL - 0.08, top, STONE)
        _box(g, x - w / 2 - 0.06, x + w / 2 + 0.06, a - 0.06, b + 0.06,
             top, top + 0.10, STONE_SHADE)
        for u, length in vents:
            l, r = x + u - length / 2, x + u + length / 2
            _box(g, l, r, a - 0.056, a + 0.012, top - 1.37, top - 0.54, "#838D8F")
            for i in range(4):
                z = top - 1.32 + 0.204 * i
                _box(g, l + 0.035, r - 0.035, a - 0.068, a - 0.039, z, z + 0.046,
                     STONE_SHADE)
    finish_roof(g, (WEST, EAST, SOUTH, NORTH), ROOF_LEVEL, equipment)


def _name(g):
    """以当地现有的粗黑体邻近照片字形，转静态网格后释放字体对象。"""
    from pathlib import Path

    import bpy
    from geo import font

    candidate = Path.home() / "Library" / "Fonts" / "SarasaUiSC-Bold.ttf"
    owned_font = bpy.data.fonts.load(str(candidate)) if candidate.is_file() else None
    g.group("正立面灰色楼名")
    try:
        for x, character in zip((-0.73, 1.50, 3.73), "智远楼"):
            curve = bpy.data.curves.new("智远楼铭文临时轮廓", "FONT")
            curve.font = owned_font or font()
            curve.body = character
            curve.size = 1.0
            curve.extrude = 0.018
            curve.resolution_u = 3
            obj = bpy.data.objects.new("智远楼铭文临时轮廓", curve)
            bpy.context.scene.collection.objects.link(obj)
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            try:
                positions = [tuple(v.co) for v in mesh.vertices]
                if len(positions) < 45:
                    raise ValueError("楼名字体缺字：" + character)
                faces = [tuple(p.vertices) for p in mesh.polygons if p.area > 1e-7]
                left, right = min(p[0] for p in positions), max(p[0] for p in positions)
                low, high = min(p[1] for p in positions), max(p[1] for p in positions)
                mid_x, mid_y = (left + right) / 2, (low + high) / 2
                size = 1.39 / (high - low)
                g.mesh([(x + (u - mid_x) * size, SOUTH - 0.027 - depth,
                         22.77 + (v - mid_y) * size) for u, v, depth in positions],
                       faces, "#ADB2B5")
            finally:
                evaluated.to_mesh_clear()
                bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.curves.remove(curve)
    finally:
        if owned_font:
            bpy.data.fonts.remove(owned_font)


def build(g):
    _terrace(g)
    g.group("东西翼围护结构")
    for a, b in ((WEST + 2.53, -10.58), (10.70, EAST - 2.53)):
        _box(g, a, b, -15.17, 16.93, 0.739, LOW_BRICK, STONE_SHADE)
    for a, b in ((WEST + 0.77, OPEN_WEST - 1.78), (OPEN_EAST + 0.09, EAST - 0.77)):
        _box(g, a, b, -16.88, 18.66, LOW_BRICK, ROOF_LEVEL - 0.18, BRICK_SHADOW)
    _box(g, OPEN_WEST - 1.78, OPEN_WEST - 0.10, -11.48, 18.66,
         LOW_BRICK, ROOF_LEVEL - 0.18, BRICK_SHADOW)
    _box(g, OPEN_WEST + 0.069, OPEN_EAST - 0.08, -3.21, 18.67, 4.84,
         ROOF_LEVEL - 0.07, "#B4B6B2")
    _box(g, -10.75, 10.75, 1.42, 17.53, TERRACE_LEVEL, 4.86, STONE_SHADE)

    _south_brick(g)
    g.group("下层落地窗与退进柱列")
    _base_wing(g, "south", WEST + 0.66, -10.99, 13)
    _base_wing(g, "south", 10.73, EAST - 0.90, 13)
    _entrance(g)
    _court(g)
    _side_and_rear(g)
    _roof(g)
    _name(g)


def build_west_annex(g):
    """浅色低楼，原点为低楼中心。用于清理场地后由总图独立放置。"""
    x = WEST_ANNEX_WIDTH / 2
    y = WEST_ANNEX_DEPTH / 2
    g.group("浅石墙身与退进基座")
    _box(g, -x + 0.52, x - 0.52, -y + 1.66, y - 0.56, -0.04, 5.48, "#D5D7D3")
    _box(g, -x, -x + 0.58, -y, y, 4.52, 10.56, STONE)
    _box(g, x - 0.57, x, -y, y, 3.33, 10.56, SOFFIT)
    _box(g, -x + 0.57, x - 0.56, y - 0.46, y, 0.06, 10.56, STONE)
    _box(g, -x + 0.57, x - 0.56, -y + 1.64, y - 0.45, 5.05, 10.36, STONE)
    # 南墙下缘有斜线，顶缘与平屋面相接。
    wall = [(-x + 0.58, -y, 4.52), (x - 0.57, -y, 3.33),
            (x - 0.57, -y, 10.56), (-x + 0.58, -y, 10.56)]
    g.mesh(wall + [(a, b + 0.62, z) for a, b, z in wall],
           [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2),
            (2, 6, 7, 3), (3, 7, 4, 0)], STONE)

    g.group("低楼沿湖深色窗带")
    for i in range(12):
        a = -x + 0.74 + i * 2.32
        b = a + 2.28
        _box(g, a, b, -y + 1.37, -y + 1.67, 2.37, 5.14, GLASS[(i // 3) % len(GLASS)])
        _box(g, a - 0.02, a + 0.038, -y + 1.32, -y + 1.68, 2.33, 5.18, METAL)
    _box(g, -x + 0.53, x - 0.53, -y + 0.77, -y + 1.73, 2.14, 2.41, SOFFIT)
    for xx in (-x + 0.95, 0.2, x - 0.98):
        _box(g, xx - 0.20, xx + 0.20, -y + 1.19, -y + 1.68, -0.03, 5.28, STONE_SHADE)

    g.group("低楼平屋面与矮女儿墙")
    _box(g, -x + 0.015, x - 0.015, -y + 0.015, y - 0.015, 10.32, 10.56, ROOF)
    for a, b in ((-y - 0.022, -y + 0.22), (y - 0.22, y + 0.022)):
        _box(g, -x - 0.018, x + 0.018, a, b,
             10.55, WEST_ANNEX_HEIGHT, SOFFIT)
    for a, b in ((-x - 0.022, -x + 0.19), (x - 0.19, x + 0.022)):
        _box(g, a, b, -y + 0.22, y - 0.22,
             10.55, WEST_ANNEX_HEIGHT, SOFFIT)
