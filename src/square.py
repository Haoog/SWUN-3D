"""Tengfei Square in local metres, with the South Library at +Y."""

from math import cos, floor, pi, sin, sqrt, tau


CENTER = (605, -62)
PAVING_CENTER = (605, -71.5)
FOOTPRINT = (52, 78)
PAVING_Z = .067
# Keep every graphic detail on a stable offset plane. Sub-millimetre offsets
# were enough to flicker in low-angle WebGL views.
DETAIL_Z = PAVING_Z + .014

STONE = "#C2C0B9"
STONE_LIGHT = "#C9C7BF"
STONE_DARK = "#B6B3AC"
JOINT = "#A6A098"
ROSE = "#A68275"
ROSE_LIGHT = "#AD8C7E"
ROSE_DARK = "#967268"
INSET_GREEN = "#6D7771"
SILVER = "#A6AFB2"
SILVER_LIGHT = "#CCD2D1"
SILVER_DARK = "#677479"
GOLD = "#B0974D"
GOLD_LIGHT = "#C8AD60"
GOLD_DARK = "#8E743C"

_RINGS = (2.21, 2.38, 6.51, 6.69, 9.62, 10.91, 14.69, 14.76)


def _paving(g):
    """Share edges between the granite slabs, rose bands and inlaid squares."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    half_width, half_depth = (extent * .5 for extent in FOOTPRINT)
    offset = PAVING_CENTER[1] - CENTER[1]
    south, north = offset - half_depth, offset + half_depth
    controls, edges, rings = [], [], []

    def line(a, b):
        edges.append((len(controls), len(controls) + 1))
        controls.extend((a, b))

    def ring(points):
        start = len(controls)
        controls.extend(points)
        rings.append(list(range(start, len(controls))))

    ring([(-half_width, south), (half_width, south), (half_width, north),
          (-half_width, north)])
    for radius in _RINGS:
        segments = 64 if radius < 3 else 96
        ring([(radius * cos(i * tau / segments), radius * sin(i * tau / segments))
              for i in range(segments)])

    # Granite joints run straight across the paving. The wider warm-gray
    # bands outside the circle form the square grid visible from above.
    pitch, origin = 3.30, .825
    for index in range(-16, 13):
        center = origin + index * pitch
        for coordinate in (center - .115, center + .115):
            if abs(coordinate) < half_width:
                line((coordinate, south), (coordinate, north))
            if south < coordinate < north:
                line((-half_width, coordinate), (half_width, coordinate))
    for i in range(-9, 10, 2):
        coordinate = origin + i * 1.65
        if abs(coordinate) >= 14.80:
            continue
        reach = sqrt(14.80 ** 2 - coordinate ** 2)
        line((coordinate, -reach), (coordinate, reach))
        line((-reach, coordinate), (reach, coordinate))

    # Central approach from the stone circle to the flag plinth.
    for x in (-4.84, -4.37, -1.59, 1.59, 4.37, 4.84):
        line((x, south), (x, -sqrt(14.69 ** 2 - x ** 2)))

    # The square insets sit flush. Their dark centers read from overhead
    # without representing an unverified operating fountain.
    for radius, count, width, shift in ((4.82, 6, .75, pi / 6), (8.12, 10, .98, pi / 10)):
        for i in range(count):
            a = shift + tau * i / count
            ring([(radius * cos(a) + width * cos(a + (j + .5) * pi / 2),
                   radius * sin(a) + width * sin(a + (j + .5) * pi / 2))
                  for j in range(4)])

    vertices, _, faces, _, _, ids = delaunay_2d_cdt(
        [Vector(p) for p in controls], edges, rings, 1, .00005,
    )
    xyz = [(v.x, v.y, PAVING_Z) for v in vertices]
    paving_faces, colors = [], []
    stone_tiles = (STONE, STONE, STONE, "#C5C2BA", "#C0BEB7", STONE_LIGHT, STONE_DARK)
    rose_tiles = (ROSE, ROSE_LIGHT, ROSE, "#AA8679", "#9F7E73", ROSE, ROSE_DARK)
    for face, sources in zip(faces, ids):
        if 0 not in sources:
            continue
        x, y = (sum(vertices[j][axis] for j in face) / len(face) for axis in (0, 1))
        zone = min((index for index in sources if index), default=None)
        tile_pitch = 1.65 if zone is not None else pitch
        tile_x, tile_y = (floor((value - origin) / tile_pitch) for value in (x, y))
        tile = (13 * tile_x + 11 * tile_y + 3 * tile_x * tile_y) % 7
        inset = max(sources)
        if inset > len(_RINGS):
            color = INSET_GREEN if inset % 4 else ROSE_DARK
        elif zone in (1, 6):
            color = rose_tiles[tile]
        elif zone in (2, 4, 8):
            color = JOINT if zone != 8 else STONE_DARK
        elif zone is not None:
            color = stone_tiles[tile]
        else:
            grid_x, grid_y = (abs((value - origin + pitch * .5) % pitch - pitch * .5)
                              for value in (x, y))
            if y < 0 and abs(x) < 4.84:
                if abs(x) > 4.37:
                    color = ROSE_LIGHT
                else:
                    color = JOINT if grid_y < .115 else stone_tiles[tile]
            else:
                color = "#AC9E92" if min(grid_x, grid_y) < .115 else stone_tiles[tile]
        paving_faces.append(face)
        colors.append(color)

    g.group("灰石场地 · 平层步行轴与石板铺装")
    g.mesh(xyz, paving_faces, STONE)
    g.c[-len(colors):] = colors


def _terrace(g):
    """Give the north risers a continuous landing with a level paved outlet."""
    low = PAVING_Z
    risers = (15.78, 16.21, 16.64, 17.07)
    profile = [(r, low + .09 * (i + offset))
               for i, r in enumerate(risers) for offset in (0, 1)]
    profile.append((17.60, low + .36))
    samples = 36
    vertices, faces, colors = [], [], []
    for i in range(samples + 1):
        # The west walking route passes outside the cheek of the stair.
        x = -10.43 + (13.42 + 10.43) * i / samples
        vertices.extend((x, sqrt(r ** 2 - x ** 2), z) for r, z in profile)
        vertices.extend(((x, 21.32, low + .36), (x, 24.52, low)))

    stride = len(profile) + 2
    for i in range(samples):
        for j in range(stride - 1):
            a = i * stride + j
            faces.append((a, a + stride, a + stride + 1, a + 1))
            colors.append(JOINT if j in (0, 2, 4, 6) else STONE_LIGHT if j == 8 else STONE)
    for side, base in ((-1, 0), (1, samples * stride)):
        for j in (1, 3, 5, 7, 8, 9):
            a, b = vertices[base + j:base + j + 2]
            start = len(vertices)
            vertices.extend((a, b, (a[0], a[1], low)))
            if b[2] == low:
                face = (start, start + 1, start + 2)
            else:
                vertices.append((b[0], b[1], low))
                face = (start, start + 1, start + 3, start + 2)
            faces.append(face if side < 0 else face[::-1])
            colors.append(JOINT)
    g.group("北侧浅弧阶 · 平层步行轴")
    g.mesh(vertices, faces, STONE)
    g.c[-len(colors):] = colors


def _plate(g, profile, center_y, depth, color, edge_color):
    """Extrude an XZ silhouette and keep the thinner cut edge visible."""
    area = sum(x * v - u * z for (x, z), (u, v) in zip(profile, profile[1:] + profile[:1]))
    if area < 0:
        profile = profile[::-1]
    count = len(profile)
    vertices = [(x, y, z) for y in (center_y - depth / 2, center_y + depth / 2)
                for x, z in profile]
    faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, i + count, j + count, j))
    g.mesh(vertices, faces, color)
    g.c[-count:] = [edge_color] * count


def _steel_post(g, foot, top, radius, *, n=20):
    """Broad highlights and narrow shaded bands on the cylinder facets."""
    vertices = [(x + radius * cos(i * tau / n), y + radius * sin(i * tau / n), z)
                for x, y, z in (foot, top) for i in range(n)]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    colors = [SILVER_DARK, SILVER]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
        colors.append(SILVER_LIGHT if i in (2, 3, 13, 14)
                      else SILVER_DARK if i in (5, 6, 10, 11, 15, 16)
                      else SILVER)
    g.mesh(vertices, faces, SILVER)
    g.c[-len(colors):] = colors


def _stone_post(g, foot, top, radius):
    """Segmented granite support used beneath the ceremonial gold ribbons."""
    tones = ("#817D74", "#928D82", "#77746C", "#9A958A", "#858178")
    segments = 7
    for i in range(segments):
        a, b = i / segments, (i + 1) / segments
        p = tuple(foot[k] + (top[k] - foot[k]) * a for k in range(3))
        q = tuple(foot[k] + (top[k] - foot[k]) * b for k in range(3))
        center = tuple((p[k] + q[k]) / 2 for k in range(3))
        taper = radius * (1 - .035 * i)
        g.cyl(center, taper, max(.08, (q[2] - p[2]) - .035), tones[i % len(tones)], n=16)
        g.cyl((q[0], q[1], q[2] - .018), taper * 1.09, .045, GOLD_DARK, n=16)


def _eagles(g):
    g.group("双鹰 · 不锈钢圆柱与翼片")
    body = (
        (.72, 9.96), (.47, 10.31), (.35, 10.56), (.39, 10.89),
        (.26, 11.10), (.03, 11.14), (.03, 11.32), (.50, 11.30),
        (.72, 11.16), (.81, 11.46), (1.04, 11.35), (1.35, 10.70),
        (1.52, 10.37), (2.63, 9.90), (2.56, 9.72), (1.31, 10.09),
        (.95, 10.13), (.82, 9.96),
    )
    tips = (
        (2.37, 14.08), (2.55, 13.75), (2.68, 13.43), (2.79, 13.05),
        (2.87, 12.68), (2.94, 12.31), (2.96, 11.94), (2.94, 11.65),
        (2.89, 11.38), (2.82, 11.12), (2.73, 10.87),
    )
    for side in (-1, 1):
        x = .87 * side
        g.cyl((x, 0, PAVING_Z + .055), .345, .12, SILVER_DARK, n=24)
        _steel_post(g, (x, 0, PAVING_Z + .095), (x, 0, 10.27), .263, n=20)
        _plate(g, [(side * u, z) for u, z in body], -.027, .35, SILVER_LIGHT, SILVER_DARK)
        for i, (tip_x, tip_z) in enumerate(tips):
            root_x = .79 + i * .054
            root_z = 11.20 - i * .085
            feather = ((root_x, root_z - .09), (tip_x - .034, tip_z - .125),
                       (tip_x, tip_z), (tip_x - .085, tip_z - .035),
                       (root_x + .13, root_z + .18))
            blade_color = "#839094" if i < 4 else SILVER if i < 8 else SILVER_LIGHT
            _plate(g, [(side * u, z) for u, z in feather],
                   -.065 + .011 * i, .102, blade_color, SILVER_DARK)

    g.box((0, -.027, 11.22), (.18, .35, .176), SILVER_LIGHT)
    g.group("金色日轮与细放射芒")
    sun_z = 13.09
    g.ell((0, -.012, sun_z), (.355, .28, .355), GOLD_LIGHT, n=24, rings=12)
    for i in range(16):
        a = i * tau / 16
        reach = 1.08 if i % 2 == 0 else .93
        g.beam((.29 * cos(a), -.012, sun_z + .29 * sin(a)),
               (reach * cos(a), -.012, sun_z + reach * sin(a)), .019, GOLD_LIGHT, n=6)
    for side in (-1, 1):
        g.beam((side * 1.40, .12, 12.23), (side * .12, .144, sun_z - .03),
               .026, GOLD_DARK, n=6)


def _screen_point(t):
    x = 1.85 + 6.99 * t
    y = 1.95 - 3.17 * t ** 2
    z = 3.57 + .24 * t + .91 * t ** 4
    height = 1.16 + .15 * t + .69 * t ** 6
    return x, y, z, height


def _ribbon(g, side, x0, x1, y0, y1, z0, z1, height, twist, color, edge):
    """Closed tapering ribbon with a shallow twist and bright rolled edges."""
    sections = 30
    half_thick = .075
    vertices = []
    faces, colors = [], []
    for i in range(sections + 1):
        t = i / sections
        x = side * (x0 + (x1 - x0) * t)
        y = y0 + (y1 - y0) * t + .18 * sin(pi * t)
        z = z0 + (z1 - z0) * t + .32 * sin(pi * t)
        angle = twist * (t - .5)
        ca, sa = cos(angle), sin(angle)
        for dy, dz in ((-half_thick, -height), (half_thick, -height),
                       (half_thick, height), (-half_thick, height)):
            vertices.append((x, y + dy * ca - dz * sa, z + dy * sa + dz * ca))
    for i in range(sections):
        for j in range(4):
            a = i * 4 + j
            b = i * 4 + (j + 1) % 4
            faces.append((a, b, b + 4, a + 4))
            colors.append(edge if j in (0, 2) else
                          GOLD_LIGHT if j == 1 and i % 5 < 2 else color)
    faces.append((0, 1, 2, 3))
    colors.append(edge)
    end = sections * 4
    faces.append((end + 3, end + 2, end + 1, end))
    colors.append(edge)
    g.mesh(vertices, faces, color)
    g.c[-len(colors):] = colors


def _screens(g):
    g.group("两幅浮雕屏之间的横向银杆")
    x, y, z, height = _screen_point(0)
    for i in range(7):
        level = z + height * (i + .75) / 7.5
        g.beam((-x - .038, y, level), (x + .038, y, level), .031, SILVER_LIGHT, n=8)

    g.group("多层螺旋金带与叠压收边")
    for side in (-1, 1):
        for x0, x1, y0, y1, z0, z1, height, twist, color, edge in (
            (1.38, 8.72, 2.22, -1.42, 2.98, 4.02, 1.08, -.62, GOLD_LIGHT, GOLD_DARK),
            (1.64, 8.93, 1.96, -1.18, 3.62, 4.66, 1.16, -.28, GOLD, GOLD_LIGHT),
            (1.92, 8.58, 1.68, -1.02, 4.26, 5.22, .98, .36, "#C2A455", GOLD_DARK),
        ):
            _ribbon(g, side, x0, x1, y0, y1, z0, z1, height, twist, color, edge)

    for side, label in ((-1, "西"), (1, "东")):
        g.group(label + "侧金色弧形浮雕屏")
        vertices = []
        sections = 32
        profile = (
            (-.15, 0), (.15, 0), (.195, .045), (.204, .33), (.185, .66),
            (.195, .955), (.15, 1), (-.15, 1), (-.195, .955),
            (-.208, .69), (-.201, .36), (-.195, .045),
        )
        for i in range(sections + 1):
            x, y, z, height = _screen_point(i / sections)
            vertices.extend((side * x, y + dy, z + dz * height) for dy, dz in profile)
        stride = len(profile)
        faces = [tuple(reversed(range(stride)))]
        colors = [GOLD_DARK]
        relief_tones = (GOLD, "#AF984F", "#B39B52", "#AE964D", GOLD, "#AB954E")
        for i in range(sections):
            for j in range(stride):
                a = i * stride + j
                b = i * stride + (j + 1) % stride
                faces.append((a, b, b + stride, a + stride))
                if j in (0, 1, 11):
                    colors.append(GOLD_DARK)
                elif j in (5, 6, 7):
                    colors.append(GOLD_LIGHT)
                else:
                    colors.append(relief_tones[(i // 4 + j // 2) % len(relief_tones)])
        end = sections * stride
        faces.append(tuple(range(end, end + stride)))
        colors.append(GOLD_DARK)
        if side < 0:
            faces = [face[::-1] for face in faces]
        g.mesh(vertices, faces, GOLD)
        g.c[-len(colors):] = colors

        # Hardware at the ends and a pair of silver posts under each curved panel.
        for t in (.02, .98):
            x, y, z, height = _screen_point(t)
            for fraction in (.24, .74):
                g.box((side * x, y - .196, z + height * fraction),
                      (.154, .072, .19), GOLD_LIGHT, angle=-side * .53 * t)
        for t in (.45, .94):
            x, y, z, _ = _screen_point(t)
            foot = (side * (x + .11 * t), y - .070 * t, DETAIL_Z)
            head = (side * x, y, z + .054)
            g.cyl((foot[0], foot[1], DETAIL_Z + .024), .227, .098, SILVER_DARK, n=16)
            _stone_post(g, foot, head, .171)
            for fraction in (.26, .62, .91):
                p = tuple(a + fraction * (b - a) for a, b in zip(foot, head))
                g.cyl(p, .185, .063, SILVER_LIGHT, n=16)


def build(g):
    """Assemble the paving and fixed sculpture at CENTER."""
    _paving(g)
    _terrace(g)
    _eagles(g)
    _screens(g)
