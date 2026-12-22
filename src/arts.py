"""Airport-campus arts buildings. Local -Y is the primary elevation.

The caller owns the site transform, paths and reservations. All heights are in
metres, roofs are flat and the geometry uses the shared, static G mesh format.
"""

from math import cos, pi, sin, tau

BRICK = "#A05A49"
DEEP_BRICK = "#965040"
BRICK_JAMB = "#87493D"
CEMENT = "#ACAAA2"
WHITE = "#DEDCD3"
DARK = "#262B2E"
SHADOW = "#2E3436"
DECK = "#A5A197"
GLASS = ("#294155", "#2D4559", "#2A4358", "#304B61")
DANCE_GLASS = ("#21394D", "#263F53", "#2A4258", "#253D50")


def _brick_surface():
    from geo import material, rgba

    tree = material(BRICK).node_tree
    if tree.nodes.get("艺术区红砖"):
        return
    place = tree.nodes.new("ShaderNodeTexCoord")
    coords = tree.nodes.new("ShaderNodeSeparateXYZ")
    along = tree.nodes.new("ShaderNodeMath")
    along.operation = "ADD"
    wall = tree.nodes.new("ShaderNodeCombineXYZ")
    brick = tree.nodes.new("ShaderNodeTexBrick")
    brick.name = "艺术区红砖"
    for slot, val in (
        ("Color1", rgba("#A45D4D")), ("Color2", rgba("#9A5545")), ("Mortar", rgba("#977269")),
        ("Scale", 1.0), ("Brick Width", 0.236), ("Row Height", 0.067),
        ("Mortar Size", 0.0035), ("Mortar Smooth", 0.002),
    ):
        brick.inputs[slot].default_value = val
    bump = tree.nodes.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.004
    bsdf = tree.nodes.get("Principled BSDF")
    # Each wall follows local X or Y, so X+Y spans a metre on either orientation.
    for a, b in (
        (place.outputs["Object"], coords.inputs[0]),
        (coords.outputs["X"], along.inputs[0]), (coords.outputs["Y"], along.inputs[1]),
        (along.outputs[0], wall.inputs["X"]), (coords.outputs["Z"], wall.inputs["Y"]),
        (wall.outputs[0], brick.inputs["Vector"]), (brick.outputs["Color"], bsdf.inputs["Base Color"]),
        (brick.outputs["Fac"], bump.inputs["Height"]), (bump.outputs[0], bsdf.inputs["Normal"]),
    ):
        tree.links.new(a, b)
    for node, x, y in ((place, -880, 90), (coords, -680, 90), (along, -500, 90),
                       (wall, -320, 90), (brick, -130, 120), (bump, 100, -145),
                       (bsdf, 300, 120), (tree.nodes.get("Material Output"), 620, 120)):
        node.location = (x, y)


def _box(g, x0, x1, y0, y1, z0, z1, color):
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
          (x1 - x0, y1 - y0, z1 - z0), color)


def _roof(g, x0, x1, y0, y1, z, rim=0.38):
    g.group("平屋面与压顶")
    lip = 0.18
    _box(g, x0, x1, y0, y1, z, z + 0.11, DECK)
    _box(g, x0, x1, y0, y0 + lip, z + 0.11, z + rim, CEMENT)
    _box(g, x0, x1, y1 - lip, y1, z + 0.11, z + rim, CEMENT)
    for x in (x0, x1 - lip):
        _box(g, x, x + lip, y0 + lip, y1 - lip, z + 0.11, z + rim, CEMENT)


def _pane(g, x0, x1, y, z0, z1, color, ca=1.0, sa=0.0):
    g.mesh([(x * ca - y * sa, x * sa + y * ca, z)
            for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))],
           [(0, 1, 2, 3)], color)


def _glazing(g, x0, x1, y, z0, z1, panes, colors=GLASS, divisions=(), frame=0.06):
    """A south-facing panel, with real mullions and a glass plane behind them."""
    pitch = (x1 - x0) / panes
    for i in range(panes):
        x = x0 + pitch * i
        _pane(g, x, x + pitch, y + frame * 0.35, z0, z1, colors[i % len(colors)])
    for i in range(panes + 1):
        x = x0 + pitch * i
        _box(g, x - frame / 2, x + frame / 2, y, y + frame, z0, z1, DARK)
    for h in (z0, *divisions, z1):
        _box(g, x0, x1, y - 0.004, y + frame, h - frame / 2, h + frame / 2, DARK)


def _teaching_windows(g, span, wall, floors, story, bays, ratio, *, angle=0.0,
                      aircon=False, first_floor=0):
    """Quiet brick ribbon-window bays for the elevations with limited coverage."""
    ca, sa = cos(angle), sin(angle)
    pitch = span / bays
    width = pitch * ratio

    def row_box(x, y, z, size, color):
        g.box((x * ca - y * sa, x * sa + y * ca, z), size, color, angle)

    g.group("横窗与细窗框")
    for level in range(first_floor, floors):
        z = (level + 0.57) * story
        for bay in range(bays):
            x = (bay + 0.5) * pitch - span / 2
            row_box(x, wall - 0.027, z, (width + 0.14, 0.083, 1.52), DARK)
            for i in (0, 1):
                a = x + (i - 1) * width / 2 + 0.0175
                _pane(g, a, a + width / 2 - 0.035, wall - 0.082, z - 0.685, z + 0.685,
                      GLASS[(level + bay // 2 + i) % len(GLASS)], ca, sa)
            row_box(x, wall - 0.065, z - 0.80, (width + 0.28, 0.15, 0.09), CEMENT)
    if aircon:
        g.group("沿墙空调外机")
        for level in range(first_floor, floors):
            for bay in range(1, bays, 2):
                x = (bay + 0.65) * pitch - span / 2
                z = level * story + 0.52
                row_box(x, wall - 0.18, z, (0.79, 0.34, 0.53), "#BDB9AB")
                row_box(x - 0.10, wall - 0.358, z, (0.39, 0.024, 0.34), "#65696A")


def _recessed_brick(g, w, d, h, brick):
    # The body is set back from its forward ground-floor columns by the gallery depth.
    front = -d / 2
    _box(g, -w / 2, w / 2, front, d / 2, 0, 0.29, CEMENT)
    _box(g, -w / 2, w / 2, front + 1.68, d / 2, 0.29, h, brick)


def _qin(g, w, d, f):
    w *= 0.97
    d *= 0.97
    floors = min(f, 4)
    story = 3.58
    h = floors * story
    g.group("红砖长条教学楼")
    _box(g, -w / 2, w / 2, -d / 2, d / 2, 0, 0.39, CEMENT)
    _box(g, -w / 2, w / 2, -d / 2, d / 2, 0.39, h, BRICK)
    for angle, wall in ((0, -d / 2), (pi, -d / 2)):
        _teaching_windows(g, w - 2.4, wall, floors, story, 11, 0.69, angle=angle)
    # The south end is visible from Jinxing Avenue after the caller's +90° rotation.
    _teaching_windows(g, d - 1.6, -w / 2, floors, story, 3, 0.77, angle=-pi / 2,
                      aircon=True)
    _teaching_windows(g, d - 1.8, -w / 2, floors, story, 3, 0.62, angle=pi / 2)
    _roof(g, -w / 2, w / 2, -d / 2, d / 2, h)
    # Southern roof strip picked out by the oblique roof image.
    _box(g, -w * 0.44, -w * 0.17, -d * 0.34, d * 0.32,
         h + 0.11, h + 0.27, "#97958D")


def _xin(g, w, d, f):
    # The northern block is much shorter than the two long courtyard wings.
    w *= 0.82
    d *= 0.88
    floors = min(f, 4)
    story = 3.62
    gallery = 3.28
    h = floors * story
    front = -d / 2
    g.group("红砖展厅与教室主体")
    _recessed_brick(g, w, d, h, BRICK)

    # 2017 exhibition photo: an open porch with pale square piers and a brick fascia.
    g.group("展厅浅色柱廊与砖檐")
    _box(g, -w / 2, w / 2, front, front + 1.68, gallery - 0.26, gallery, WHITE)
    _box(g, -w / 2, w / 2, front, front + 0.28, gallery, story + 0.02, DEEP_BRICK)
    _box(g, -w / 2, w / 2, front, front + 1.68, story + 0.02, story + 0.10, CEMENT)
    for i in range(7):
        x = (i / 6 - 0.5) * (w - 0.8)
        _box(g, x - 0.22, x + 0.22, front + 0.24, front + 0.74,
             0.29, gallery - 0.26, WHITE)
        _box(g, x - 0.26, x + 0.26, front + 0.20, front + 0.78, 0.29, 0.51, CEMENT)
    g.group("退进展厅门窗")
    _glazing(g, -w * 0.24, w * 0.24, front + 1.55, 0.30, 2.68, 8, divisions=(2.23,))
    _teaching_windows(g, w - 2, front + 1.68, floors, story, 9, 0.65, first_floor=1)
    _teaching_windows(g, w - 2, front, floors, story, 9, 0.58, angle=pi)
    _teaching_windows(g, d - 2, -w / 2, floors, story, 3, 0.62, angle=pi / 2)
    _teaching_windows(g, d - 2, -w / 2, floors, story, 3, 0.62, angle=-pi / 2)
    g.group("心韵楼 · 深色玻璃大厅与白色结构框")
    _box(g, -w * .22, w * .22, front - .035, front + .035,
         .42, gallery + .08, DARK)
    for x in (-w * .25, w * .25):
        _box(g, x - .18, x + .18, front - .14, front + .14,
             .30, gallery + .18, WHITE)
    _box(g, -w * .28, w * .28, front - .18, front + .10,
         gallery + .16, gallery + .34, WHITE)
    _roof(g, -w / 2, w / 2, front + 1.68, d / 2, h)


def _shen(g, w, d, f):
    # The pale linear roof along the outside edge is visible from overhead.
    w *= 0.99
    front = -d / 2
    face = front + d * 0.24
    back = d * 0.47
    floors = min(f, 4)
    story = 3.67
    h = floors * story
    g.group("红砖教学主体")
    _box(g, -w / 2, w / 2, face, back, 0, 0.37, CEMENT)
    _box(g, -w / 2, w / 2, face, back, 0.37, h, BRICK)
    _teaching_windows(g, w - 2.4, face, floors, story, 10, 0.64)
    _teaching_windows(g, w - 2.4, -back, floors, story, 10, 0.70, angle=pi)
    _roof(g, -w / 2, w / 2, face, back, h)
    g.group("屋面成对浅色小凸台")
    for x in (-w * 0.10, w * 0.01, w * 0.12):
        for y in (face + d * 0.15, back - d * 0.15):
            _box(g, x - 0.67, x + 0.67, y - 0.45, y + 0.45,
                 h + 0.11, h + 0.32, "#BDBBB1")
    g.group("东侧浅色窄廊屋面")
    x0, x1 = -w * 0.36, w * 0.24
    _box(g, x0, x1, front, face, 0.035, 0.18, CEMENT)
    _box(g, x0, x1, front, face + 0.04, 3.40, 3.62, WHITE)
    for i in range(7):
        x = x0 + 0.28 + i * (x1 - x0 - 0.56) / 6
        _box(g, x - 0.15, x + 0.15, front + 0.24, front + 0.56, 0.18, 3.40, CEMENT)
    g.group("神韵楼 · 白色竖向遮阳板与深色玻璃厅")
    _box(g, -w * .24, w * .24, front - .05, front + .06,
         .42, min(3.30, h - .22), DARK)
    for x in (-w * .35, -w * .18, 0, w * .18, w * .35):
        _box(g, x - .09, x + .09, front - .18, front + .04,
             .34, min(h - .14, 3.52), WHITE)
    _box(g, -w * .29, w * .29, front - .20, front + .08,
         3.52, 3.70, WHITE)


def _wu(g, w, d, f):
    w *= 0.88
    front = -d / 2
    back = d / 2 - 0.05
    gallery = min(2.26, d * 0.23)
    glass_width = w - 1.62
    left, right = -glass_width / 2, glass_width / 2
    plinth = 0.23
    fascia = 3.41
    upper = 3.57
    story = 3.66
    # The reference shows three glazed levels above the recessed ground floor.
    h = upper + 3 * story + 0.24

    g.group("柱廊后的砖体与侧墙")
    _box(g, -w / 2, w / 2, front, back, 0, plinth, CEMENT)
    _box(g, -w / 2, w / 2, front + gallery, back, plinth, h, BRICK)
    for a, b in ((-w / 2, left), (right, w / 2)):
        _box(g, a, b, front, front + gallery, plinth, h, BRICK)
    _box(g, left, right, front, front + gallery, fascia - 0.31, upper, WHITE)
    _box(g, left, right, front, front + gallery, h - 0.24, h, DARK)

    g.group("首层白柱与退进门窗")
    bays = 8
    pitch = glass_width / bays
    for i in range(1, bays):
        x = left + pitch * i
        _box(g, x - 0.19, x + 0.19, front + 0.13, front + 0.53, plinth, fascia - 0.31, WHITE)
    floor_glass = ("#263642", "#2C3C49", "#293945")
    for i in range(bays):
        x = left + pitch * i
        bottom = plinth if i in (2, 3, 4, 5) else 0.51
        _glazing(g, x + 0.16, x + pitch - 0.16, front + gallery - 0.13, bottom, 2.86, 4,
                 colors=floor_glass, divisions=(2.27,))

    g.group("三层连续深蓝幕墙玻璃")
    for level in range(3):
        sill = upper + level * story
        _glazing(g, left, right, front + 0.034, sill + 0.17, sill + story - 0.08, 24,
                 colors=DANCE_GLASS, divisions=(sill + story * 0.76,), frame=0.054)
        _box(g, left, right, front + 0.04, front + 0.17, sill - 0.025, sill + 0.16, SHADOW)

    g.group("廊内墙边空调外机")
    for i in (0, 1, 6, 7):
        x = left + pitch * (i + 0.73)
        y = front + gallery - 0.49
        _box(g, x - 0.42, x + 0.42, y - 0.06, y + 0.31, 0.43, 1.01, "#B8B5AB")
        _box(g, x - 0.28, x + 0.14, y - 0.079, y - 0.06, 0.51, 0.92, "#666C6C")

    _teaching_windows(g, w - 2.5, -back, min(f, 4), story, 10, 0.60, angle=pi)
    _roof(g, -w / 2, w / 2, front, back, h)


def _stairs(g, x0, x1, y0, tread, riser, count, landing, color):
    """Closed stair solid, rising toward +Y, with a top landing."""
    slope = [(y0, 0.0)]
    for i in range(count):
        y = y0 + i * tread
        z = 0.03 + (i + 1) * riser
        slope.extend(((y, z), (y + (tread if i < count - 1 else landing), z)))
    slope.append((slope[-1][0], 0.0))
    n = len(slope)
    g.mesh([(x, y, z) for x in (x0, x1) for y, z in slope],
           [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] +
           [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], color)


def _sloped_cap(g, x0, x1, y0, y1, z0, z1, depth, color):
    edge = ((x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1))
    g.mesh([*edge, *((x, y, z + depth) for x, y, z in edge)],
           [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], color)


def _sign(g, y, z, size, pitch):
    """Solid cream-edged signs from the project's local Chinese font."""
    import bpy
    from geo import font

    sign_font = font()
    for i, char in enumerate("新星剧场"):
        x = (i - 1.5) * pitch
        curve = bpy.data.curves.new("剧场题字轮廓", "FONT")
        curve.body = char
        curve.font = sign_font
        curve.size = 1.0
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.resolution_u = 3
        obj = bpy.data.objects.new("剧场题字轮廓", curve)
        bpy.context.scene.collection.objects.link(obj)
        center = None
        g.group("悬空题字")
        try:
            for offset, extrude, advance, fill, color in (
                (0.018, 0.023, 0.0, "BOTH", "#E0D1B3"),
                (0.0, 0.0, 0.032, "FRONT", "#B93230"),
            ):
                curve.offset = offset
                curve.extrude = extrude
                curve.fill_mode = fill
                ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
                mesh = ev.to_mesh()
                try:
                    points = [tuple(p.co) for p in mesh.vertices]
                    if len(points) < 45:
                        raise ValueError("剧场题字字体缺字 " + char)
                    if center is None:
                        center = [(min(p[k] for p in points) + max(p[k] for p in points)) / 2
                                  for k in range(2)]
                    u, v = center
                    g.mesh([(x + (px - u) * size, y - (q + advance) * size, z + (py - v) * size)
                            for px, py, q in points],
                           [tuple(p.vertices) for p in mesh.polygons if p.area > 1e-8], color)
                finally:
                    ev.to_mesh_clear()
        finally:
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.curves.remove(curve)

        g.group("题字承托金属件")
        _box(g, x - 0.026, x + 0.026, y + 0.03, y + 0.10,
             z - size * 0.56, z - size * 0.06, DARK)


def _theatre(g, w, d, f):
    x0, x1 = -w / 2 + 2.56, w / 2 - 0.15
    front = -d / 2 + 1.34
    back = d / 2 - 0.15
    h = 9.62
    sill = 0.78
    head = 6.55
    span = w * 0.57
    # Leave the front foyer open; the brick acoustic enclosure starts behind it.
    g.group("矩形红砖剧场与门厅")
    _box(g, x0, x1, front + 1.48, back, 0, h, BRICK)
    _box(g, x0, x1, front, front + 1.48, head, h, BRICK)
    for a, b in ((x0, -span / 2), (span / 2, x1)):
        _box(g, a, b, front, front + 1.48, 0, head, BRICK)
    _box(g, -span / 2, span / 2, front, front + 1.48, 0, sill, CEMENT)

    g.group("三开间通高玻璃与中门")
    bay = span / 3
    for i in range(3):
        a = (i - 1.5) * bay + 0.23
        b = a + bay - 0.46
        if i != 1:
            _glazing(g, a, b, front + 0.14, sill, head, 6, divisions=(3.14, 4.86), frame=0.10)
            continue
        door = min(2.53, bay * 0.28)
        _glazing(g, a, b, front + 0.14, 3.14, head, 6, divisions=(4.86,), frame=0.10)
        for u, v in ((a, -door), (door, b)):
            _glazing(g, u, v, front + 0.14, sill, 3.14, 2, frame=0.086)
        _glazing(g, -door, door, front + 0.12, sill, 3.14, 4, frame=0.10)
        _box(g, -door, door, front + 0.106, front + 0.219, sill + 0.035, sill + 0.14, DARK)
        for x in (-door / 2 - 0.13, -door / 2 + 0.13, door / 2 - 0.13, door / 2 + 0.13):
            _box(g, x - 0.018, x + 0.018, front + 0.061, front + 0.14, 1.64, 1.99, CEMENT)
        portal_w = door * 2 + 0.44
        portal_y0, portal_y1 = front + 0.08, front + 0.25
        portal_t = 0.16
        g.group("中央入口浅色门框")
        _box(g, -portal_w / 2, -portal_w / 2 + portal_t,
             portal_y0, portal_y1, sill, 3.14, CEMENT)
        _box(g, portal_w / 2 - portal_t, portal_w / 2,
             portal_y0, portal_y1, sill, 3.14, CEMENT)
        _box(g, -portal_w / 2, portal_w / 2,
             portal_y0, portal_y1, 3.14, 3.32, CEMENT)
    for x in (-bay / 2, bay / 2):
        _box(g, x - 0.23, x + 0.23, front, front + 0.95, sill, head, BRICK_JAMB)

    g.group("入口五级灰石台阶")
    _stairs(g, -span / 2 - 0.22, span / 2 + 0.22, front - 2.24,
            0.325, 0.15, 5, 0.94, "#929390")

    half_awning = bay * 0.49
    edge = front - 1.78
    inside = front + 0.19
    awning_z = 3.68
    g.group("中央入口黑钢雨棚")
    for i in range(7):
        x = (i / 6 * 2 - 1) * half_awning
        _sloped_cap(g, x - 0.034, x + 0.034, edge, inside, awning_z, awning_z + 0.06, 0.10, DARK)
    _box(g, -half_awning, half_awning, edge - 0.02, edge + 0.10,
         awning_z - 0.03, awning_z + 0.18, DARK)
    for x in (-half_awning * 0.81, half_awning * 0.81):
        g.beam((x, edge + 0.11, awning_z + 0.115), (x, front + 0.20, 4.94), 0.026, DARK, n=6)
    g.group("入口棚顶玻璃")
    _sloped_cap(g, -half_awning, half_awning, edge + 0.029, inside,
                awning_z + 0.091, awning_z + 0.15, 0.019, "#496272")
    sign_size = min(1.66, half_awning * 0.38)
    _sign(g, edge + 0.16, awning_z + 0.105 + sign_size * 0.56, sign_size, sign_size * 1.14)

    g.group("西侧室外阶梯与白色斜压顶")
    stair_start = front + 1.7
    tread, riser, count = 0.30, 0.157, 21
    landing = 1.58
    stair_top = 0.03 + count * riser
    upper_y = stair_start + tread * (count - 1)
    outer = x0 - 2.38
    _stairs(g, outer, x0, stair_start, tread, riser, count, landing, "#93938D")
    _sloped_cap(g, outer - 0.12, outer + 0.21, stair_start, upper_y,
                0.15, stair_top - 0.02, 0.84, DEEP_BRICK)
    _sloped_cap(g, outer - 0.15, outer + 0.24, stair_start, upper_y,
                0.99, stair_top + 0.82, 0.12, WHITE)
    _box(g, outer - 0.12, outer + 0.21, upper_y, upper_y + landing,
         stair_top, stair_top + 0.82, DEEP_BRICK)
    _box(g, outer - 0.15, outer + 0.24, upper_y, upper_y + landing,
         stair_top + 0.82, stair_top + 0.94, WHITE)
    # Flush upper access door opening at the side landing.
    g.group("西侧上层侧门")
    g.box((x0 - 0.029, upper_y + landing / 2, stair_top + 0.99),
          (0.062, 1.17, 1.98), DARK)
    _roof(g, x0, x1, front, back, h, rim=0.40)


_PROFILES = {"琴韵楼": _qin, "心韵楼": _xin, "神韵楼": _shen,
             "舞韵楼": _wu, "新星剧场": _theatre}
NAMES = frozenset(_PROFILES)


def build(g, name, w, d, f, v):
    """Build one arts component inside its existing site allocation."""
    profile = _PROFILES[name]
    if w < 20 or d < 13:
        # A reduced proxy cannot fit the reference steps and window bays.
        import blocks
        blocks.build(g, "hall" if name == "新星剧场" else "academic", w, d, f, v)
        return
    _brick_surface()
    profile(g, w, d, f)


def _ellipse_rim(g, cx, cy, rx, ry, z0, z1, width, color):
    n = 32
    ring = [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]
    points = [(cx + a * x, cy + b * y, z)
              for a, b in ((rx, ry), (rx - width, ry - width))
              for z in (z0, z1) for x, y in ring]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.extend(((i, j, j + n, i + n),
                      (i + n, j + n, j + 3 * n, i + 3 * n),
                      (i + 3 * n, j + 3 * n, j + 2 * n, i + 2 * n),
                      (i + 2 * n, j + 2 * n, j, i)))
    g.mesh(points, faces, color)


def wuyun_forecourt(g, w, d):
    """Optional south forecourt. Use the same local transform as the building."""
    front = -d / 2
    # At the supplied 61 × 20 m allocation the paving ends at world Y=-110.54,
    # leaving half a metre to the northern edge of the sidewalk on Jinxing Avenue.
    depth = 5.54
    width = 0.80 * w
    nx, ny = 32, 4
    tx, ty = width / nx, depth / ny
    g.group("舞韵楼前灰框石板铺装")
    _box(g, -width / 2, width / 2, front - depth, front, 0.017, 0.052, "#5C605F")
    colors = ("#A1A19A", "#AAA9A2", "#B1AFA5", "#9C9D98")
    for j in range(ny):
        for i in range(nx):
            x = -width / 2 + i * tx
            y = front - (j + 1) * ty
            _box(g, x + 0.036, x + tx - 0.036, y + 0.036, y + ty - 0.036,
                 0.052, 0.061, colors[(i * 3 + j * 7 + (j + i) // 5) % len(colors)])

    g.group("低椭圆砖花池")
    cx, cy = w * 0.23, front - depth * 0.52
    rx, ry = 2.73, 1.14
    _ellipse_rim(g, cx, cy, rx, ry, 0.061, 0.40, 0.22, "#9A5548")
    _ellipse_rim(g, cx, cy, rx + 0.045, ry + 0.045, 0.40, 0.47, 0.29, "#AD7765")
    g.poly([(cx + (rx - 0.221) * cos(tau * i / 32), cy + (ry - 0.221) * sin(tau * i / 32))
            for i in range(32)], 0.061, 0.417, "#77715A")
