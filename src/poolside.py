"""South stadium annexes at the Hangkonggang campus.

The pool uses campus coordinates. The gym is centred on its local origin.
Both append static geometry to a geo.G. The caller owns ground pads and finish().
"""

from math import ceil, hypot

from geo import glyph, material


POOL_CENTERS = ((42.0, -133.0), (42.0, -162.0))
POOL_SIZE = (50.0, 22.0)
POOL_ENCLOSURE = (8.8, -175.7, 79.4, -118.9)  # west, south, east, north

COPING = "#E3DDC9"
TILE = "#3F8291"
DRAIN = "#7E8581"
PAD_EDGE = "#B9AE99"
WIRE = "#516257"
POST = "#45544D"
PORCH = "#ECEDE6"
PORCH_METAL = "#9BABA8"
STAINLESS = "#BBCBCC"

WATER = ("#4AA5B6", "#52ABBB", "#60B4C2")
WATER_MARK = "#388EA3"


def _ring(g, center, w, d, border, bottom, top, color):
    """Four sides of a rectangular surround with a clear opening."""
    x, y = center
    for sign in (-1, 1):
        g.box((x, y + sign * (d + border) / 2, (bottom + top) / 2),
              (w + 2 * border, border, top - bottom), color)
        g.box((x + sign * (w + border) / 2, y, (bottom + top) / 2),
              (border, d, top - bottom), color)


def _pool_rim(g, center):
    w, d = POOL_SIZE
    _ring(g, center, w, d, .22, .013, .237, TILE)
    _ring(g, center, w - .04, d - .04, .44, .227, .285, COPING)
    _ring(g, center, w + .84, d + .84, .14, .229, .266, DRAIN)
    _ring(g, center, w + 1.12, d + 1.12, 1.12, .012, .266, "#D3CBB7")
    x, y = center
    for side in (-1, 1):
        yy = y + side * (d / 2 + .49)
        for i in range(-12, 13):
            g.box((x + i * 2, yy, .267), (.018, .13, .003), "#A4A59A")


def _water_materials():
    # The offline viewer and Metal renderer both retain these diffuse swatches.
    for color in (*WATER, WATER_MARK):
        mat = material(color)
        nt = mat.node_tree
        if nt.nodes.get("Pool ripple bump"):
            continue
        surface = nt.nodes.get("Principled BSDF")
        surface.inputs["Roughness"].default_value = .143
        surface.inputs["Metallic"].default_value = 0
        surface.inputs["IOR"].default_value = 1.333
        surface.inputs["Specular IOR Level"].default_value = .5
        coord = nt.nodes.new("ShaderNodeTexCoord")
        coord.location = (-690, 40)
        stretch = nt.nodes.new("ShaderNodeVectorMath")
        stretch.operation = "MULTIPLY"
        stretch.inputs[1].default_value = (1.2, 3.4, 1)
        stretch.location = (-490, 40)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.4
        noise.inputs["Detail"].default_value = 2
        noise.location = (-290, 40)
        drift = nt.nodes.new("ShaderNodeTexNoise")
        drift.inputs["Scale"].default_value = .7
        drift.inputs["Detail"].default_value = 2
        drift.location = (-480, -230)
        color_gain = nt.nodes.new("ShaderNodeMapRange")
        color_gain.inputs["To Min"].default_value = .80
        color_gain.inputs["To Max"].default_value = 1.13
        color_gain.location = (-285, -230)
        tint = nt.nodes.new("ShaderNodeMixRGB")
        tint.blend_type = "MULTIPLY"
        tint.inputs[0].default_value = 1
        tint.inputs[1].default_value = mat.diffuse_color
        tint.location = (-65, -230)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.name = "Pool ripple bump"
        bump.inputs["Strength"].default_value = .31
        bump.inputs["Distance"].default_value = .024
        bump.location = (-65, 40)
        nt.links.new(coord.outputs["Object"], stretch.inputs[0])
        nt.links.new(stretch.outputs["Vector"], noise.inputs["Vector"])
        nt.links.new(coord.outputs["Object"], drift.inputs["Vector"])
        nt.links.new(drift.outputs["Fac"], color_gain.inputs["Value"])
        nt.links.new(color_gain.outputs["Result"], tint.inputs[2])
        nt.links.new(tint.outputs["Color"], surface.inputs["Base Color"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], surface.inputs["Normal"])


def _water(g, center):
    """Bake submerged lane markings into the surface palette for the viewer."""
    x, y = center
    w, d = POOL_SIZE
    g.group(f"游泳池水面 {y:.0f}")
    lanes = [2.50 * j - 1.25 for j in range(-3, 5)]
    x_edges = {-w / 2, -w / 2 + .45, -23.3, -22.28, -22.12, -20.9,
               20.9, 22.12, 22.28, 23.3, w / 2 - .45, w / 2}
    x_edges.update((-24.1, 24.1))
    y_edges = {-d / 2, -d / 2 + .35, d / 2 - .35, d / 2}
    y_edges.update((-d / 2 + .9, d / 2 - .9))
    for lane in lanes:
        y_edges.update(lane + offset for offset in (-.56, -.085, .085, .56))
    xs, ys = sorted(x_edges), sorted(y_edges)
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            u, v = (x0 + x1) / 2, (y0 + y1) / 2
            dist_to_line = min(abs(v - lane) for lane in lanes)
            if (abs(u) < 22.28 and dist_to_line < .0851
                    or 22.12 < abs(u) < 22.28 and dist_to_line < .56):
                tint = WATER_MARK
            else:
                edge = min(w / 2 - abs(u), d / 2 - abs(v))
                tint = WATER[int(edge < .9) + int(edge < .35)]
            g.poly([(x + x0, y + y0), (x + x1, y + y0),
                    (x + x1, y + y1), (x + x0, y + y1)], .181, .181, tint)


def _pale_field(g, center):
    """Pale parallel bands visible in 2025. The surface material is uncertain."""
    x, y = center
    w, d = POOL_SIZE
    g.group(f"游泳池浅色池面 {y:.0f}")
    colors = ("#EFEEE3", "#EBEADD", "#E8E7DA", "#F0EEE4", "#EDECE0")
    strips = 8
    for lane in range(strips):
        yy = y - d / 2 + (lane + .5) * d / strips
        g.box((x, yy, .166), (w, d / strips, .030), colors[lane % len(colors)])
        if lane:
            g.box((x, yy - d / (2 * strips), .184), (w - .02, .038, .008), "#BDBBAE")
    for side in (-1, 1):
        g.box((x + side * 23.8, y, .183), (.065, d - .02, .008), "#C9C6B6")


def _ladders(g, center):
    x, y = center
    g.group("游泳池 · 扶梯")
    for side, offset in ((-1, -18.6), (-1, 17.4), (1, -19.3), (1, 17.4)):
        xx = x + offset
        rim = y + side * POOL_SIZE[1] / 2
        for dx in (-.255, .255):
            path = [(xx + dx, rim + side * dy, z) for dy, z in (
                (.79, .24), (.79, .84), (.72, 1.02), (.55, 1.08),
                (.31, 1.07), (.08, .96), (-.12, .77), (-.25, .53), (-.25, .135))]
            for a, b in zip(path, path[1:]):
                g.beam(a, b, .032, STAINLESS, 7)
            g.cyl((xx + dx, rim + side * .79, .269), .080, .027, DRAIN, 10)
        for z in (.295, .487):
            g.beam((xx - .255, rim - side * .245, z),
                   (xx + .255, rim - side * .245, z), .021, STAINLESS, 6)


def _fence_run(g, first, last, gate=False):
    x, y = first
    dx, dy = last[0] - x, last[1] - y
    length = hypot(dx, dy)
    bays = ceil(length / 2.85)
    span = length / bays
    tx, ty = dx / length, dy / length
    post_z = 2.02 if gate else 2.13

    def point(distance, z):
        return (x + tx * distance, y + ty * distance, z)

    for bay in range(bays):
        left = span * bay
        for z in (.23, post_z - .04):
            g.beam(point(left, z), point(left + span, z), .025, POST, 6)
        # Thin square mesh in each bay. Closed bars survive export and backface culling.
        wire_divisions = ceil(span / .35)
        for i in range(1, wire_divisions):
            t = left + i * span / wire_divisions
            g.beam(point(t, .26), point(t, post_z - .065), .009, WIRE, 4)
        for z in (.52, .80, 1.08, 1.36, 1.64, 1.92):
            g.beam(point(left, z), point(left + span, z), .009, WIRE, 4)
        g.box(point(left, post_z / 2), (.085, .085, post_z), POST)
    if gate:
        g.box(point(length, post_z / 2), (.08, .08, post_z), POST)


def _enclosure(g):
    west, south, east, north = POOL_ENCLOSURE
    left_gate, right_gate = 11.35, 15.3
    g.group("游泳池 · 低基围网与入口")
    for a, b in (((west, north), (left_gate, north)),
                 ((right_gate, north), (east, north)), ((east, north), (east, south)),
                 ((east, south), (west, south)), ((west, south), (west, north))):
        g.beam((*a, .1), (*b, .1), .134, PAD_EDGE, 4)
        _fence_run(g, a, b)
    for x in (left_gate, right_gate):
        _fence_run(g, (x, north), (x, north - 1.92), gate=True)
        g.box((x, north, 1.19), (.18, .18, 2.38), POST)
        g.box((x, north, .113), (.41, .41, .19), COPING)
    g.box(((left_gate + right_gate) / 2, north - .20, .086),
          (right_gate - left_gate, 1.36, .14), "#C8BEA8")


def _poolside_shelter(g, modern):
    # Narrow east-side strip, derived from the overhead outline.
    # Canopy section and columns are a low, open approximation.
    xmin, xmax = 72.12, 78.34
    lengths = ((-173.65, -121.65),) if modern else ((-170.75, -153.5), (-141.5, -124.75))
    g.group("游泳池 · 东侧挑棚屋面")
    for start, end in lengths:
        count = ceil((end - start) / 5.6)
        z_low = 2.87
        z_high = 3.39
        skin = "#B8C2C0" if modern else PORCH
        top = [(xmin, start, z_high), (xmax, start, z_low),
               (xmax, end, z_low), (xmin, end, z_high)]
        g.mesh([(x, y, z - .12) for x, y, z in top] + top,
               [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], skin)
        for i in range(count + 1):
            yy = start + .45 + i / count * (end - start - .90)
            g.beam((xmin + .02, yy, z_high - .20), (xmax - .08, yy, z_low - .20),
                   .078, PORCH_METAL, 6)
            g.box((xmax - .58, yy, 1.41), (.155, .18, 2.79), PORCH)
            g.beam((xmax - .58, yy, 2.22), (xmax - 2.46, yy, 2.95),
                   .067, PORCH_METAL, 6)
            g.box((xmax - .58, yy, .10), (.29, .30, .18), "#ADB0A2")
        g.beam((xmax - .035, start, z_low - .11), (xmax - .035, end, z_low - .11),
               .070, PORCH_METAL, 6)
        g.box(((xmin + xmax) / 2, (start + end) / 2, .049),
              (xmax - xmin, end - start, .064), "#BFB5A3")

    g.group("游泳池 · 南端低阶梯")
    for index in range(3):
        g.box((44, -174.65 + index * .42, .08 + index * .16),
              (46.0, .41, .16 + index * .32), ("#AFB3AE", "#C0BCAE", "#BBBEAF")[index])


def pool(g, *, state="recent"):
    """Build the site at its fixed coordinates; 'swimming' is the historical look.

    'recent' follows the pale plot visible on 25 May 2025. The pale surface is
    represented without assuming a roof height or the present operation.
    """
    if state not in ("recent", "swimming"):
        raise ValueError("pool state must be 'recent' or 'swimming'")
    swimming = state == "swimming"
    if swimming:
        _water_materials()
    _enclosure(g)
    _poolside_shelter(g, modern=not swimming)
    for center in POOL_CENTERS:
        g.group("游泳池 · 池沿与排水沟")
        _pool_rim(g, center)
        if swimming:
            _water(g, center)
            _ladders(g, center)
        else:
            _pale_field(g, center)


GYM_BRICK = "#9B5044"
GYM_WALL = GYM_BRICK
GYM_PANEL = "#D2D1C8"
GYM_BASE = "#7D5049"
GYM_ALUMINIUM = "#657477"
GYM_RECESS = "#344A50"
GYM_GLASS = ("#385D68", "#456F78", "#547C82")
GYM_ROOF = "#BEC2BD"


def _roof_outline(w, d):
    # Two short returns at the east edge and the west/south corner set-back.
    outline = [(-.37, -.5), (0, -.5), (.41, -.5), (.41, -.37),
               (.5, -.37), (.5, .35), (.39, .35), (.39, .5),
               (0, .5), (-.5, .5), (-.5, -.35), (-.37, -.35)]
    return [(u * w, v * d) for u, v in outline]


def _roof_height(x, w):
    # The 720yun side view reads as a shallow barrel shell, with a red-brick
    # lower wall and a silver crown. Keep the crown below the established
    # 15.04 m landmark height while giving the roof a visible rise.
    ratio = min(1.0, abs(x) / (w / 2))
    return 13.98 + 1.06 * (1 - ratio ** 1.8)


def _gym_roof(g, w, d):
    outline = _roof_outline(w, d)
    thickness = .44
    g.group("南区体育馆 · 银灰弧形包壳")
    top = [(x, y, _roof_height(x, w)) for x, y in outline]
    vertices = top + [(x, y, z - thickness) for x, y, z in top]
    count = len(top)
    east = tuple(range(1, 9))
    west = tuple(range(8, count)) + (0, 1)
    faces = [east, west]
    faces.extend(tuple(j + count for j in reversed(half)) for half in (east, west))
    for i in range(count):
        j = (i + 1) % count
        faces.append((j, i, i + count, j + count))
    g.mesh(vertices, faces, GYM_ROOF)
    # Add a low-cost sampled shell over the long span. The previous polygonal
    # cap looked like a flat cardboard box in the web export because only its
    # outline carried the height change. These strips make the curvature read
    # from both the stadium and pool approaches without a dense surface.
    samples = 18
    shell_x = [-w / 2 + w * i / samples for i in range(samples + 1)]
    for y in (-d * .46, 0.0, d * .46):
        for left, right in zip(shell_x, shell_x[1:]):
            za, zb = _roof_height(left, w) + .016, _roof_height(right, w) + .016
            g.mesh([(left, y - .34, za), (right, y - .34, zb),
                    (right, y + .34, zb), (left, y + .34, za)],
                   [(0, 1, 2, 3)], GYM_ROOF)
    g.group("南区体育馆 · 屋面檐口")
    for (xa, ya, za), (xb, yb, zb) in zip(top, top[1:] + top[:1]):
        g.beam((xa, ya, za - .13), (xb, yb, zb - .13), .079, "#E5DECB", 6)

    g.group("南区体育馆 · 三排屋面带")
    for yy in (-.145 * d, 0, .145 * d):
        for index in range(-14, 15):
            xx = index * w * .018
            half = w * .0065
            za, zb = _roof_height(xx - half, w), _roof_height(xx + half, w)
            g.mesh([(xx - half, yy - .46, za + .022), (xx + half, yy - .46, zb + .022),
                    (xx + half, yy + .46, zb + .022), (xx - half, yy + .46, za + .022)],
                   [(0, 1, 2, 3)], "#686E6A")
        for dx in (-1, 1):
            g.box((dx * w * .264, yy, _roof_height(dx * w * .264, w) + .015),
                  (w * .010, 1.08, .081), "#D9DBD1")
    g.box((0, 0, 15.012), (.39, d * .365, .048), "#E7E0CE")


def _gym_roof_support(g, footprint, w):
    """Close the shallow gable, including the returns under the roof overhang."""
    g.group("南区体育馆 · 连续檐下封板")
    contour = []
    for a, b in zip(footprint, footprint[1:] + footprint[:1]):
        contour.append(a)
        if a[0] * b[0] < 0:
            t = -a[0] / (b[0] - a[0])
            contour.append((0, a[1] + t * (b[1] - a[1])))
    for (xa, ya), (xb, yb) in zip(contour, contour[1:] + contour[:1]):
        # Embed the upper edge in the cap even at the low eaves.
        g.mesh([(xa, ya, 13.953), (xb, yb, 13.953),
                (xb, yb, _roof_height(xb, w) - .34),
                (xa, ya, _roof_height(xa, w) - .34)],
               [(0, 1, 2, 3)], GYM_PANEL)


def _gym_front(g, w, d):
    face = d * .5 - 2.15
    depth = 1.08
    opening = w * .235
    left = -w * .335
    right = left + opening
    sill = .32
    head = 3.84
    wall_left, wall_right = -.485 * w, .376 * w
    g.group("南区体育馆 · 主立面凹廊")
    for a, b in ((wall_left, left), (right, wall_right)):
        g.box(((a + b) / 2, face - depth / 2, head / 2),
              (b - a, depth, head), GYM_WALL)
    g.box(((wall_left + wall_right) / 2, face - depth / 2, (head + 13.96) / 2),
          (wall_right - wall_left, depth, 13.96 - head), GYM_PANEL)

    g.group("南区体育馆 · 北侧石材分格、窗格与馆名")
    for i in range(1, 12):
        x = wall_left + (wall_right - wall_left) * i / 12
        g.box((x, face + .012, (head + 13.96) / 2),
              (.040, .025, 13.96 - head), "#B4B5AC")
    for i in range(1, 4):
        z = head + (13.96 - head) * i / 4
        g.box(((wall_left + wall_right) / 2, face + .012, z),
              (wall_right - wall_left, .025, .045), "#B4B5AC")
    window_xs = (-31.2, -27.0, -4.0, 8.8, 12.8, 20.8, 24.4)
    for index, x in enumerate(window_xs):
        for z in (6.15, 12.05):
            g.box((x, face + .030, z), (.92, .070, .92), "#50656C")
            g.box((x, face + .045, z), (.68, .085, .68),
                  "#7897A0" if (index + int(z)) % 2 else "#688891")
            g.box((x, face + .080, z), (.045, .06, .70), "#B4BBB6")
            g.box((x, face + .080, z), (.70, .06, .045), "#B4BBB6")
    _north_wall_text(g, "体育馆", (8.2, face + .070, 10.25), 2.05, "#A83F35", 1.32)

    g.box(((wall_left + wall_right) / 2, face + .68, 4.52),
          (wall_right - wall_left - .32, 2.55, .47), "#A8A59A")
    g.box((left + opening / 2, face - .56, (head + sill) / 2),
          (opening, .105, head - sill), GYM_RECESS)
    for x in (wall_left + 1.75, left + .21, right - .21, wall_right - 1.56):
        g.box((x, face + .98, 2.22), (.39, .47, 4.44), "#C6C3B6")

    g.group("南区体育馆 · 北侧入口玻璃及台阶")
    bay = opening / 5
    for index in range(5):
        x = left + (index + .5) * bay
        g.box((x, face - .475, (head + sill) / 2 - .08),
              (bay - .19, .06, head - sill - .27), GYM_GLASS[index % 3])
        for dx in (-1, 0, 1):
            g.box((x + dx * (bay - .17) / 2, face - .428, 1.97),
                  (.065, .09, 3.34), GYM_ALUMINIUM)
        for z in (sill + .015, 2.76, 3.61):
            g.box((x, face - .42, z), (bay - .19, .09, .067), GYM_ALUMINIUM)
        for dx in (-.11, .11):
            g.box((x + dx, face - .357, 1.37), (.043, .05, .37), STAINLESS)
    g.box((left + opening / 2, face + .19, .075), (opening + 2.15, 3.6, .15), GYM_BASE)
    g.box((left + opening / 2, face + .02, .15), (opening + 1.60, 2.9, .30), COPING)


def _north_wall_text(g, text, centre, size, color, spacing):
    """Place raised glyphs on the north elevation facing the stadium."""
    cx, cy, cz = centre
    x = cx + (len(text) - 1) * size * spacing / 2
    for char in text:
        verts, faces = glyph(char)
        start = len(g.v)
        g.v.extend((x - a * size, cy - r * size, cz + b * size)
                   for a, b, r in verts)
        g.f.extend(tuple(start + i for i in face) for face in faces)
        g.c.extend([color.upper()] * len(faces))
        x -= size * spacing


def gym(g, w, d):
    """Add the south gym at local (0, 0). Use Campus.put for its site transform."""
    g.group("南区体育馆 · 错角实体及基座")
    # Solid volume behind the recessed north elevation. Keep the stepbacks
    # legible from the north road and south-west service apron.
    shell = [(-.365, -.484), (.397, -.484), (.397, -.356),
             (.489, -.356), (.489, .334), (.376, .334),
             (.376, .5 - 3.22 / d), (-.485, .5 - 3.22 / d),
             (-.485, -.340), (-.365, -.340)]
    footprint = [(x * w, y * d) for x, y in shell]
    g.poly(footprint, .36, 3.25, GYM_BRICK)
    g.poly(footprint, 3.25, 13.96, GYM_PANEL)
    g.poly(footprint, -.015, .395, GYM_BASE)

    g.group("南区体育馆 · 墙面分缝与西侧低翼")
    for side in (-1, 1):
        x = (.489 if side == 1 else -.485) * w
        y_min, y_max = (-.345 * d, .326 * d) if side == 1 else (-.33 * d, .40 * d)
        for j in range(1, 8):
            y = y_min + j * (y_max - y_min) / 8
            g.box((x, y, 8.96), (.035, .026, 8.4), "#ADA797")
        g.box((x, (y_min + y_max) / 2, 4.36),
              (.072, y_max - y_min, .16), "#AFA798")
    g.box((-.426 * w, -.418 * d, 1.65), (.119 * w, .134 * d, 3.30), "#CCC1AF")
    g.box((-.426 * w, -.419 * d, 3.38), (.125 * w, .146 * d, .24), "#DECFB6")
    g.group("南区体育馆 · 红砖裙房与竖向银灰窗带")
    for y in (-.315 * d, .18 * d):
        g.box((0, y, 3.38), (.58 * w, .10, .18), "#8F4A40")
    for x in (-.34 * w, -.17 * w, 0, .17 * w, .34 * w):
        g.box((x, -.5 * d + .03, 8.5), (.075, .045, 9.7), GYM_ALUMINIUM)
    _gym_roof_support(g, footprint, w)
    _gym_front(g, w, d)
    _gym_roof(g, w, d)
