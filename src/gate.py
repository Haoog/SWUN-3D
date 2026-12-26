"""South gate of SWUN's Hangkonggang Campus, in local metres, street at -Y.

The two vehicle openings remain clear on either side of the name tower.
The photo-based dimensions are estimates. The site supplies the approach
and applies its 0.92 Z scale when placing the assembled gate.
"""

from math import cos, pi, sin, sqrt, tau
from struct import Struct


STONE = "#CBCDC8"
GRANITE = "#747973"
GRANITE_DARK = "#525652"
BRICK = "#975448"
BRICK_DARK = "#82493F"
SILVER = "#A7B5BC"
SILVER_LIGHT = "#BFCACD"
SILVER_DARK = "#778895"
STEEL = "#4C5C66"
SOFFIT = "#2E404C"
STEEL_DARK = "#31383C"
GLASS = "#464E4C"
GLASS_LIGHT = "#677774"
SIGN = "#172021"
GOLD = "#AA9356"
GOLD_LIGHT = "#D9BB78"
GOLD_DARK = "#8E713E"
IVORY = "#DDD9CA"
RED = "#853E42"
GREEN = "#3B4D33"

ARCH_HALF_SPAN = 21.15
ARCH_RISE = 5.12
ARCH_CROWN = 16.19
ARCH_SPRING = 1.15
ARCH_RADIUS = (ARCH_HALF_SPAN ** 2 + ARCH_RISE ** 2) / (2 * ARCH_RISE)
PIER_X = 17.45
_FLOAT_VERTEX = Struct("3f")


def _roof_top(x):
    return ARCH_CROWN - ARCH_RADIUS + sqrt(ARCH_RADIUS ** 2 - x ** 2)


def _roof_depth(x):
    return 1.59 - .23 * (x / ARCH_HALF_SPAN) ** 2


def _roof_width(x):
    return 3.02 - .34 * (x / ARCH_HALF_SPAN) ** 2


def _roof_section(x, seam):
    width = _roof_width(x) - seam
    high = _roof_top(x) - seam
    low = _roof_top(x) - _roof_depth(x) + seam
    underside = [(-width + .26, low)]
    for center in (-width * .47, 0., width * .47):
        underside.extend(((center - .017, low), (center, low + .012), (center + .017, low)))
    underside.append((width - .26, low))
    return underside + [
        (width, low + .15), (width, high - .66),
        (width - .028, high - .645), (width - .028, high - .608),
        (width, high - .588), (width, high - .10),
        (width - .095, high), (-width + .095, high),
        (-width, high - .10), (-width, high - .588),
        (-width + .028, high - .608), (-width + .028, high - .645),
        (-width, high - .66), (-width, low + .15),
    ]


def _canopy(g):
    # Continuous cladding surface with shallow panel joints and a raised lip.
    panel_count = 15
    width = (ARCH_HALF_SPAN - ARCH_SPRING) / panel_count
    soffit_colors = (SOFFIT, "#283844", "#283844") * 3 + (SOFFIT,)
    section_colors = soffit_colors + (
        STEEL, SILVER_DARK, STEEL, STEEL, STEEL, SILVER, SILVER_LIGHT,
        SILVER_DARK, SILVER_LIGHT, SILVER, STEEL, STEEL, STEEL, SILVER_DARK, STEEL,
    )
    for side, label in ((-1, "西"), (1, "东")):
        g.group(label + "翼蓝灰钢拱")
        stations = [(ARCH_SPRING, 0)]
        for i in range(panel_count):
            left = ARCH_SPRING + i * width
            right = left + width
            stations.append(((left + right) / 2, 0))
            if i < panel_count - 1:
                stations.extend(((right - .018, 0), (right, .018), (right + .018, 0)))
        stations.append((ARCH_HALF_SPAN, 0))
        stations = sorted((side * x, seam) for x, seam in stations)
        vertices = [(x, y, z) for x, seam in stations for y, z in _roof_section(x, seam)]
        count = len(section_colors)
        faces = [tuple(reversed(range(count)))]
        colors = [SILVER_DARK]
        for i, ((_, seam0), (_, seam1)) in enumerate(zip(stations, stations[1:])):
            for j, color in enumerate(section_colors):
                a = i * count + j
                b = i * count + (j + 1) % count
                faces.append((a, b, b + count, a + count))
                if seam0 or seam1:
                    if j < len(soffit_colors):
                        color = "#263641"
                    elif color in (SILVER, SILVER_DARK):
                        color = STEEL
                colors.append(color)
        faces.append(tuple(range(len(vertices) - count, len(vertices))))
        colors.append(SILVER_DARK)
        g.mesh(vertices, faces, SILVER)
        # G stores one color per face. Keep the roof a single closed mesh.
        g.c[-len(faces):] = colors


def _chamfered(cx, cy, width, depth, cut):
    x, y = width / 2, depth / 2
    return [(cx + dx, cy + dy) for dx, dy in (
        (-x + cut, -y), (x - cut, -y), (x, -y + cut), (x, y - cut),
        (x - cut, y), (-x + cut, y), (-x, y - cut), (-x, -y + cut),
    )]


def _sign_text(g, text, center, size, color, angle=0, edge_color=None, letterform=None):
    first_face, first_vertex = len(g.f), len(g.v)
    g.text(text, center, size, color, angle=angle)
    if letterform:
        points = g.v[first_vertex:]
        xs, _, zs = zip(*points)
        width, height, shear = letterform
        fit_x = width / (max(xs) - min(xs))
        fit_z = height / (max(zs) - min(zs))
        facing = cos(angle)
        cx, _, cz = center
        g.v[first_vertex:] = [
            (cx + (x - cx) * fit_x + facing * shear * (z - cz), y, cz + (z - cz) * fit_z)
            for x, y, z in points
        ]
    # A local font can tessellate a flat stroke into collinear triangles.
    # Check the float32 coordinates that Blender will use for the mesh.
    vertices = [_FLOAT_VERTEX.unpack(_FLOAT_VERTEX.pack(*p)) for p in g.v[first_vertex:]]
    valid, colors = [], []
    for face in g.f[first_face:]:
        points = [vertices[i - first_vertex] for i in face]
        if len(face) == 3:
            a, b, c = points
            u = [b[i] - a[i] for i in range(3)]
            v = [c[i] - a[i] for i in range(3)]
            if not any(abs(u[i - 1] * v[i] - u[i] * v[i - 1]) > 2e-12 for i in range(3)):
                continue
        valid.append(face)
        y = [p[1] for p in points]
        colors.append(edge_color if edge_color and max(y) - min(y) > .008 else color)
    g.f[first_face:] = valid
    g.c[first_face:] = colors


def _tower(g):
    g.group("主塔花岗岩台基")
    g.poly(_chamfered(0, 0, 3.69, 6.05, .24), .23, .66, GRANITE_DARK)
    g.poly(_chamfered(0, 0, 3.36, 5.92, .18), .655, 2.79, GRANITE)
    g.poly(_chamfered(0, 0, 3.41, 5.96, .18), 2.79, 2.98, GRANITE)
    for side in (-1, 1):
        for z in (1.20, 1.78, 2.36):
            g.box((0, side * 2.962, z), (3.00, .026, .019), GRANITE_DARK)
            g.box((side * 1.681, 0, z), (.028, 5.54, .019), GRANITE_DARK)
        for x, z in ((-.50, .93), (.49, .93), (0, 1.49), (-.50, 2.07), (.49, 2.07)):
            g.box((x, side * 2.963, z), (.021, .024, .55), GRANITE_DARK)
        for x in (-1.11, 0, 1.11):
            g.box((x, side * 2.986, 2.64), (.142, .091, .155), GRANITE_DARK)

    g.group("主塔双片浅灰包板")
    for x in (-.995, .995):
        g.box((x, 0, 12.76), (.55, 5.66, 19.60), SILVER_DARK)
        for i in range(21):
            course = 19.60 / 21
            z = 2.96 + (i + .5) * course
            color = STONE if i % 7 == 4 else SILVER
            g.box((x, 0, z), (.62, 5.80, course - .019), color)
        for y in (-1.44, 0, 1.44):
            for side in (-1, 1):
                g.box((x + side * .311, y, 12.76), (.017, .022, 19.58), SILVER_DARK)
    g.beam((-.72, -2.49, 22.22), (.72, -2.49, 22.22), .037, SILVER_DARK, n=8)

    g.group("双面竖排金字校名")
    sign_face = 2.69
    g.box((0, 0, 12.10), (1.38, 2 * sign_face, 18.24), SIGN)
    stripe_rows = (
        (4.09, .28, GOLD_DARK), (4.87, .40, RED), (5.57, .26, "#6E3640"),
        (17.83, .26, "#294E5F"), (18.21, .23, GOLD_DARK),
        (20.31, .31, RED), (20.72, .23, "#6E3640"),
    )
    letter_rows = (16.47, 14.73, 12.92, 11.07, 9.20, 7.45)
    letterforms = (
        (1.12, .79, .12), (1.04, 1.19, .035), (1.06, 1.04, .065),
        (1.18, 1.17, .045), (1.12, 1.08, .025), (1.22, 1.14, .08),
    )
    for side in (-1, 1):
        angle = 0 if side < 0 else pi
        for z, height, color in stripe_rows:
            g.box((0, side * (sign_face + .012), z), (1.30, .038, height), color)
        for character, z, letterform in zip("西南民族大學", letter_rows, letterforms):
            _sign_text(g, character, (0, side * (sign_face + .044), z),
                       1.43, GOLD_LIGHT, angle, GOLD_DARK, letterform)

    g.group("双面圆形校徽")
    crest_z = 19.36
    for side in (-1, 1):
        for radius, near, far, color in (
            (.60, 2.682, 2.746, IVORY), (.552, 2.737, 2.776, RED),
            (.474, 2.766, 2.794, IVORY),
        ):
            g.beam((0, side * near, crest_z), (0, side * far, crest_z), radius, color, n=32)
        y = side * 2.797
        bow = [(.28 * j / 4, y, crest_z + .059 - .138 * (j / 4) ** 2)
               for j in range(-4, 5)]
        for a, b in zip(bow, bow[1:]):
            g.beam(a, b, .021, RED, n=6)
        g.beam((0, y, crest_z - .10), (0, y, crest_z + .254), .023, RED, n=6)
        for x, color in ((-.056, "#34766C"), (.056, GOLD_DARK)):
            g.beam((x, y, crest_z + .162), (x, y, crest_z + .248), .019, color, n=6)
        _sign_text(g, "1951", (0, y, crest_z - .235), .104, RED, 0 if side < 0 else pi)


def _column_and_braces(g, side, label):
    x = side * PIER_X
    roof_base = _roof_top(PIER_X) - _roof_depth(PIER_X)
    shaft_top = roof_base - .26
    g.group(label + "侧金纹饰柱")
    g.poly(_chamfered(x, 0, 1.56, 1.68, .16), -.04, .32, GRANITE_DARK)
    g.poly(_chamfered(x, 0, 1.41, 1.55, .14), .30, 1.12, GRANITE_DARK)
    g.poly(_chamfered(x, 0, 1.23, 1.33, .16), 1.10, shaft_top, GOLD)
    g.poly(_chamfered(x, 0, 1.42, 1.44, .16), shaft_top - .02, roof_base + .05, SILVER_DARK)
    for front in (-1, 1):
        y = front * .664
        z = 1.34
        while z < shaft_top - .28:
            g.box((x, y, z), (.88, .024, .062), GOLD_DARK)
            g.box((x, y, z + .065), (.86, .038, .042), GOLD_LIGHT)
            z += .72
        for dx in (-.45, .45):
            g.box((x + dx, y, (1.34 + shaft_top) / 2),
                  (.042, .067, shaft_top - 1.42), GOLD_DARK)

    g.group(label + "翼弧梁承托柱帽")
    g.box((x, 0, roof_base - .16), (1.74, 1.68, .30), SILVER_DARK)
    g.box((x, 0, roof_base + .035), (2.34, 2.18, .18), SOFFIT)
    for front in (-1, 1):
        g.box((x, front * .72, roof_base - .18), (.94, .16, .34), SILVER)


def _gatehouse(g, side, label):
    # The glazed guard bay is recessed from the blind outer masonry.
    x, inner_x = side * 28.14, side * 23.08
    g.group(label + "侧门房清水红砖与灰石墙脚")
    g.box((side * 28.02, .09, .12), (10.14, 5.95, .32), GRANITE_DARK)
    g.box((x, -.11, 2.41), (9.38, 5.44, 4.36), BRICK)
    g.box((x, -2.84, .47), (9.38, .14, .38), GRANITE)
    for i in range(1, 22):
        z = .68 + i * .17
        g.box((x, -2.834, z), (9.35, .024, .016), BRICK_DARK)
    g.box((side * 23.61, .05, 2.28), (1.05, 4.85, 3.98), STEEL_DARK)

    g.group(label + "侧门房内凹转角窗与执勤门")
    for i, py in enumerate((-1.89, -.94, .03, 1.03, 1.94)):
        width = .87 if i != 2 else .80
        g.box((inner_x - side * .012, py, 2.18), (.055, width, 1.81),
              GLASS_LIGHT if i in (0, 3) else GLASS)
        g.box((inner_x - side * .025, py, 2.37), (.070, width, .071), STEEL_DARK)
    g.box((inner_x - side * .084, .23, 1.41), (.062, .064, .17), SILVER_LIGHT)
    for front in (-1, 1):
        g.box((side * 23.48, front * 2.465, 2.13), (.66, .067, 1.88), GLASS)
    for i in range(3):
        g.box((side * (25.65 + 1.28 * i), 2.616, 2.18), (1.16, .09, 1.46), GLASS)

    g.group(label + "侧门房带窗挑檐")
    wing = side * 24.93
    g.box((wing, 0, 4.69), (15.78, 6.20, .32), SOFFIT)
    g.box((wing, 0, 4.97), (15.82, 6.57, .32), STONE)
    g.box((wing, 0, 5.58), (15.50, 5.92, .91), STEEL_DARK)
    for front in (-1, 1):
        for i in range(13):
            px = wing + (i - 6) * 1.188
            g.box((px, front * 2.965, 5.58), (1.131, .053, .74),
                  GLASS_LIGHT if i % 5 == 1 else GLASS)
        g.box((side * 17.16, front * 1.42, 5.58), (.067, 2.61, .72), GLASS)
    g.box((wing, 0, 6.06), (16.06, 6.83, .15), SOFFIT)
    g.box((wing, 0, 6.36), (16.19, 6.96, .46), SILVER_DARK)
    g.box((wing, 0, 6.64), (16.13, 6.90, .17), SILVER)
    for front in (-1, 1):
        for i in range(1, 13):
            px = wing + (i - 6.5) * 1.24
            g.box((px, front * 3.489, 6.38), (.026, .025, .46), STEEL)
    # The wing is open under the inner canopy, with a slim rear support.
    g.box((side * 18.73, 2.60, 2.35), (.40, .46, 4.67), SILVER_DARK)
    g.box((side * 18.73, 2.60, .20), (.59, .59, .43), GRANITE_DARK)


def _access(g, side, label):
    g.group(label + "侧机动车伸缩门与收杆")
    # Retracted against the shoulder. The visible metal leaves run across X,
    # following their real travel direction, and leave both drives open.
    x, y = side * 13.61, .48
    g.poly(_chamfered(x, y + .19, 1.08, 3.18, .18), -.016, .151, GRANITE)
    g.box((x, y - .69, .68), (.47, .54, 1.07), STEEL_DARK)
    g.box((x, y - .69, 1.15), (.50, .571, .19), STEEL)
    g.box((x, y - .69, 2.09), (.078, .094, 2.05), IVORY)
    for i in range(5):
        g.box((x, y - .69, 1.34 + i * .39), (.088, .104, .176), RED)
    for i in range(8):
        u = side * (13.49 + i * .452)
        for front in (-1, 1):
            v = y + front * .23
            g.box((u, v, .71), (.057, .057, 1.17), STEEL_DARK)
            if i < 7:
                g.beam((u, v, .34), (u + side * .452, v, 1.16), .025, SILVER_DARK, n=5)
                g.beam((u, v + .048, 1.16),
                       (u + side * .452, v + .048, .34), .025, SILVER_DARK, n=5)
        g.box((u, y, .262), (.078, .58, .082), STEEL_DARK)
        g.beam((u, y - .298, .167), (u, y + .298, .167), .092, STEEL_DARK, n=8)

    g.group(label + "侧门房人行门禁")
    x = side * 22.61
    g.box((x + side * .13, -.50, .096), (.77, 2.61, .192), GRANITE)
    for py in (-1.60, .79):
        g.box((x, py, .70), (.13, .13, 1.40), STEEL_DARK)
    for z in (.22, 1.18):
        g.box((x, -.405, z), (.072, 2.35, .059), STEEL_DARK)
    for i in range(12):
        g.box((x, -.405 + (i - 5.5) * .187, .70), (.044, .043, .94), STEEL)
    g.box((x + side * .01, -.97, 1.15), (.22, .37, .35), STEEL_DARK)


def _planting(g):
    g.group("主塔灰石缘与低绿篱")
    outline = [(3.88 * cos(i * tau / 56), 3.91 * sin(i * tau / 56)) for i in range(56)]
    g.poly(outline, -.055, .224, GRANITE)
    g.poly([(x * .995, y * .995) for x, y in outline], .224, .298, STONE)
    g.poly([(x * .963, y * .961) for x, y in outline], .298, .331, GREEN)
    for i in range(36):
        angle = i * tau / 36
        x, y = 3.43 * cos(angle), 3.50 * sin(angle)
        g.ell((x, y, .372), (.43, .365, .22 + .045 * cos(i * 2.13)),
              GREEN if i % 5 else "#45593A", n=8, rings=4)


def _forecourt_marker(g):
    # The October 2025 view resolves a light panel on a blue-green masonry
    # base. The inscription and exact as-built offset are unresolved.
    g.group("主塔前独立石牌及青灰台座")
    x, y = .25, -7.10
    g.poly(_chamfered(x, y, 3.52, 1.15, .12), -.028, .21, "#546D68")
    g.poly(_chamfered(x, y, 3.24, .95, .11), .21, .54, "#647D76")
    g.poly(_chamfered(x, y, 3.35, .97, .08), .54, .72, "#556F6B")
    g.box((x, y, 1.48), (2.97, .43, 1.56), STONE)
    g.box((x, y - .213, 1.52), (2.77, .038, 1.37), GOLD_DARK)
    g.box((x, y - .225, 1.52), (2.69, .038, 1.29), IVORY)

    # The same oblique view shows a narrow stone return around the light panel.
    # Keep the four pieces inside the existing 3.52 x 1.15 m marker footprint
    # and on its front face so the refinement adds depth without changing any
    # vehicle or pedestrian clearance.
    g.group("石牌面板 · 石材收口与凹缝")
    frame_y = y - .252
    for z in (.84, 2.20):
        g.box((x, frame_y, z), (2.86, .032, .055), GRANITE)
    for xx in (x - 1.40, x + 1.40):
        g.box((xx, frame_y, 1.52), (.055, .032, 1.31), GRANITE)


def _forecourt_furniture(g):
    """Low traffic-control furniture visible in the gate foreground panoramas."""
    g.group("校门外红白锥桶与黑黄活动铁马")
    for i in range(11):
        x, y = -26.0 + i * 5.2, -25.5 + .28 * sin(i * 1.7)
        if abs(x) < 9.0:
            continue
        g.box((x, y, .075), (.52, .52, .15), "#2B3032")
        g.cyl((x, y, .39), .17, .50, "#B63E32", n=12)
        g.cyl((x, y, .43), .145, .12, "#F0EDE4", n=12)
        g.cyl((x, y, .61), .070, .10, "#B63E32", n=10)
    for side in (-1, 1):
        for k in range(4):
            x = side * (13.8 + k * 4.55)
            y = -23.65
            for dx in (-1.65, 1.65):
                g.box((x + dx, y, .69), (.13, .13, 1.24), "#252B2E")
                g.box((x + dx, y - .16, .09), (.42, .58, .17), "#D4AE3B")
                g.box((x + dx, y - .16, .185), (.34, .48, .04), "#2B3032")
            for z in (.48, 1.04):
                g.box((x, y - .07, z), (3.52, .10, .16), "#252B2E")
            for dx in (-1.08, -.36, .36, 1.08):
                g.box((x + dx, y - .13, 1.04), (.52, .022, .105), "#D4AE3B")
                g.box((x + dx, y - .13, .48), (.52, .022, .105), "#D4AE3B")


def build(g):
    """Build in the existing Campus.core south-gate slot."""
    _forecourt_furniture(g)
    _planting(g)
    _tower(g)
    _forecourt_marker(g)
    _canopy(g)
    for side, label in ((-1, "西"), (1, "东")):
        _column_and_braces(g, side, label)
        _gatehouse(g, side, label)
        _access(g, side, label)
