"""The two auditoria and the south administration building at Tengfei Square.

Dimensions use the plan's metre system. The halls face local -Y. The office
arcade faces local +Y. G owns all site translations and rotations. The meshes
contain only local geometry and shared campus palette materials.
"""
from math import atan2, hypot


NAMES = ("群言堂", "同辉堂", "南区行政楼")

CREAM = "#DAD4C7"
CREAM_RETURN = "#CCC5B8"
STONE = "#ABA79E"
BRICK = "#AA5D49"
BRICK_RETURN = "#995241"
COPING = "#B5AEA1"
SASH = "#3E4848"
GLASS = "#526972"
DARK_GLASS = "#3B515D"
GLASS_LIGHT = "#657B81"
SHADOW = "#363535"
STEEL = "#9CA4A4"


def _solid(g, x0, x1, y0, y1, z0, z1, color):
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
          (x1 - x0, y1 - y0, z1 - z0), color)


class _Facade:
    """Coordinates along a wall, with positive offset into the volume."""

    def __init__(self, g, start, end):
        self.g = g
        self.x, self.y = start
        dx, dy = end[0] - self.x, end[1] - self.y
        self.span = hypot(dx, dy)
        self.ux, self.uy = dx / self.span, dy / self.span
        self.angle = atan2(dy, dx)

    def point(self, u, offset, z):
        return (self.x + self.ux * u - self.uy * offset,
                self.y + self.uy * u + self.ux * offset, z)

    def strip(self, u0, u1, z0, z1, offset, thickness, color):
        self.g.box(self.point((u0 + u1) / 2, offset + thickness / 2, (z0 + z1) / 2),
                   (u1 - u0, thickness, z1 - z0), color, self.angle)

    def sheet(self, u0, u1, z0, z1, offset, color):
        self.g.mesh([self.point(u, offset, z) for u, z in
                     ((u0, z0), (u1, z0), (u1, z1), (u0, z1))], [(0, 1, 2, 3)], color)

    def reveal(self, left, right, lo, hi, depth, color):
        exterior = [(left, 0, lo), (right, 0, lo), (right, 0, hi), (left, 0, hi)]
        interior = [(u, depth, z) for u, _, z in exterior]
        vertices = [self.point(*p) for p in exterior + interior]
        self.g.mesh(vertices, [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4)
                               for i in range(4)], color)


def _wall(face, height, openings, color, bottom, depth, *, reveals=None):
    """Build real recessed openings in rows (bottom, top, horizontal gaps)."""
    z = bottom
    for lo, hi, gaps in openings:
        if lo > z:
            face.sheet(0, face.span, z, lo, 0, color)
        u = 0
        for left, right in gaps:
            face.sheet(u, left, lo, hi, 0, color)
            u = right
        face.sheet(u, face.span, lo, hi, 0, color)
        z = hi
    if height > z:
        face.sheet(0, face.span, z, height, 0, color)
    for lo, hi, gaps in openings if reveals is None else reveals:
        for left, right in gaps:
            face.reveal(left, right, lo, hi, depth, color)


def _windows(face, openings, recess, *, panes=2, floor_divider=True):
    for index, (lo, hi, gaps) in enumerate(openings):
        for j, (left, right) in enumerate(gaps):
            if index % 2:
                glass = GLASS if j % 3 else GLASS_LIGHT
            else:
                glass = DARK_GLASS if j % 3 else GLASS
            face.sheet(left, right, lo, hi, recess, SASH)
            frame = min(.048, (right - left) * .08)
            seam = (right - left - 2 * frame) / panes
            for i in range(panes):
                x = left + frame + i * seam
                face.sheet(x, x + seam - frame, lo + frame, hi - frame, recess - .009, glass)
            if floor_divider:
                mid = lo + .68 * (hi - lo)
                face.sheet(left, right, mid - .024, mid + .024, recess - .024, SASH)


def _step(g, x0, x1, start, end, low, high, count, color, soffit=None):
    """A closed stair with explicit treads, risers and cheek quads."""
    step_y, step_z = (end - start) / count, (high - low) / count
    run = [start + k * step_y for k in range(count + 1)]
    base = [low if soffit is None else low + k * step_z - soffit
            for k in range(count + 1)]
    section = list(zip(run, base))
    for k in range(count):
        z = low + (k + 1) * step_z
        section.extend(((run[k], z), (run[k + 1], z)))
    size = len(section)
    vertices = [(x, y, z) for x in (x0, x1) for y, z in section]
    faces = []
    for k in range(count):
        tread = count + 1 + 2 * k
        a, b = k, k + 1
        c, d = tread, tread + 1
        previous = d - 2 if k else a
        faces.extend(((c, c + size, d + size, d), (a, b, b + size, a + size),
                      (a, c, d, b), (a + size, b + size, d + size, c + size),
                      (previous, previous + size, c + size, c)))
    faces.append((count, size - 1, 2 * size - 1, count + size))
    if end < start:
        faces = [face[::-1] for face in faces]
    g.mesh(vertices, faces, color)


def _rail(g, a, b, color=STEEL, *, pitch=2.5):
    """Two continuous horizontal/sloped rails on slender stanchions."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    count = max(1, round(hypot(dx, dy) / pitch))
    for height in (.70, 1.03):
        g.beam((a[0], a[1], a[2] + height), (b[0], b[1], b[2] + height),
               .028 if height > 1 else .020, color, n=6)
    for i in range(count + 1):
        x, y, z = [p + (q - p) * i / count for p, q in zip(a, b)]
        g.cyl((x, y, z + .51), .024, 1.02, color, n=6)


def _ramp(g, x0, x1, y0, y1, top):
    lower, upper = .09, top
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    heights = (lower, upper, upper, lower)
    g.mesh([(x, y, .058) for x, y in pts] +
           [(x, y, z) for (x, y), z in zip(pts, heights)],
           [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], STONE)
    for y in (y0 + .12, y1 - .12):
        _rail(g, (x0 + .12, y, lower), (x1 - .12, y, upper))


def _stair_cheek(g, x0, x1, y0, y1, z0, z1):
    profile = [(y0, .067), (y1, .067), (y1, z1), (y0, z0)]
    if y1 < y0:
        profile.reverse()
    g.mesh([(x, y, z) for x in (x0, x1) for y, z in profile],
           [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
            (2, 3, 7, 6), (3, 0, 4, 7)], BRICK_RETURN)


def _lettering(g, centre):
    # The characters are flush-mounted. Only the outward cap is visible.
    # Font tessellation can also emit zero-area faces around glyph holes.
    g.group("金色校名字体")
    g.text("西南民族大学", centre, .53, "#C9A577")
    vertices = g.v
    cap = min(y for _, y, _ in vertices)
    kept = []
    for face in g.f:
        if all(abs(vertices[i][1] - cap) < 1e-5 for i in face):
            area = sum(vertices[a][0] * vertices[b][2] - vertices[b][0] * vertices[a][2]
                       for a, b in zip(face, face[1:] + face[:1]))
            if abs(area) > 1e-6:
                kept.append(face if area > 0 else tuple(reversed(face)))
    indices = sorted({i for face in kept for i in face})
    remap = {i: j for j, i in enumerate(indices)}
    g.v[:] = [g.v[i] for i in indices]
    g.f[:] = [tuple(remap[i] for i in face) for face in kept]
    g.c[:] = g.c[:len(kept)]


def _hall(g, w, d, floors, plaza):
    height = 5.18 * floors
    sill = .51
    # The long walls open from the curved street/plaza facade toward the
    # joining spine. The white frontage caps a single stepped-seat hall.
    front_x = .337 * w
    rear_x = .488 * w
    front_y = -.5 * d + 2.72
    rear_y = .5 * d - .87
    curve = .70
    step_in = .91
    stair_near, stair_far = -.303 * d, -.083 * d
    upper_door_y = stair_near - .56
    tip = .54 * front_x
    jambs = ((-.92, -.66), (.66, .92))
    stops = sorted({-1., -.44, 0., .44, 1., *(t for gap in jambs for t in gap)})
    front = [(front_x * t, front_y + curve * (1 - t * t)) for t in stops]
    rear = [(rear_x, rear_y - .47), (.52 * rear_x, rear_y - .12), (0, rear_y),
            (-.52 * rear_x, rear_y - .12), (-rear_x, rear_y - .47)]
    footprint = front + rear

    g.group("低基座与扇形轮廓")
    g.poly(footprint, .044, sill, STONE)

    for start, end, sign in ((front[-1], rear[0], 1), (rear[-1], front[0], -1)):
        face = _Facade(g, start, end)
        # The exposed south walls read as plaster with a few tall slots,
        # including the vertical openings visible from the plaza approach.
        south_sign = -1 if plaza else 1
        if sign == south_sign:
            cuts = (.16, .28, .40, .52) if plaza else (.48, .63, .76)
            gaps = [(face.span * t - .32, face.span * t + .32) for t in cuts]
            door_u = (upper_door_y - face.y) / face.uy
            door = (door_u - .59, door_u + .59)
            gaps = [gap for gap in gaps if gap[1] < door[0] - .30 or gap[0] > door[1] + .30]
            overlap = sorted([door, *gaps])
            low, high = height * .34, height * .72
            openings = [(3.17, low, [door]), (low, 5.46, overlap), (5.46, high, gaps)]
            glazing = [(3.17, 5.46, [door]), (low, high, gaps)]
        else:
            gaps = [(face.span * t - .33, face.span * t + .33) for t in (.22, .74)]
            openings = [(height * .44, height * .62, gaps)]
            glazing = openings
        g.group("侧墙与竖窗凹口")
        _wall(face, height, openings, CREAM if sign == south_sign else CREAM_RETURN,
              sill, .24, reveals=glazing)
        g.group("侧墙门窗玻璃")
        _windows(face, glazing, .19, panes=1)
    g.group("背墙")
    for a, b in zip(rear, rear[1:]):
        face = _Facade(g, a, b)
        face.strip(0, face.span, sill, height, 0, .24, BRICK_RETURN)

    g.group("米白弧墙与两侧门洞")
    door_top = 3.26
    for a, b in zip(front, front[1:]):
        face = _Facade(g, a, b)
        u = (a[0] + b[0]) / (2 * front_x)
        door = any(lo < u < hi for lo, hi in jambs)
        face.strip(0, face.span, door_top if door else sill, height, 0, .24, CREAM)
        if door:
            face.strip(0, face.span, sill, door_top, step_in, .12, SHADOW)
            for p, q in ((0, .12), (face.span - .12, face.span)):
                face.strip(p, q, sill, door_top, .14, step_in, CREAM_RETURN)
            g.group("入口玻璃")
            _windows(face, [(sill + .04, door_top - .16, [(0, face.span)])],
                     step_in - .013, panes=3, floor_divider=False)
            g.group("米白弧墙与两侧门洞")

    g.group("削角红砖门楼")
    nose_y = -.5 * d + 1.61
    chamfer = .74
    nose = [(-tip, front_y + .64), (-tip, nose_y + chamfer),
            (-tip + chamfer, nose_y), (tip - chamfer, nose_y),
            (tip, nose_y + chamfer), (tip, front_y + .64)]
    nose_top = height * .78
    for a, b in zip(nose[:-1], nose[1:]):
        face = _Facade(g, a, b)
        if a[1] == b[1] == nose_y:
            centers = (.25 * face.span, .5 * face.span, .75 * face.span)
            gaps = [(c - .37, c + .37) for c in centers]
            windows = [(nose_top * .55, nose_top * .55 + .74, gaps)]
            _wall(face, nose_top, windows, BRICK, sill, .23)
            g.group("门楼三方窗")
            _windows(face, windows, .18, panes=1, floor_divider=False)
        elif a[1] == nose_y or b[1] == nose_y:
            gap = [(face.span * .22, face.span * .80)]
            low, high = nose_top * .36, nose_top * .65
            _wall(face, nose_top, [(low, high, gap)], BRICK_RETURN, sill, .20)
            g.group("削角黑百叶")
            lo, hi = gap[0]
            face.strip(lo, hi, low, high, .16, .06, SHADOW)
            for i in range(9):
                z = low + .105 + (high - low - .19) * i / 8
                face.strip(lo, hi, z, z + .045, .09, .11, SASH)
        else:
            face.strip(0, face.span, sill, nose_top, 0, .23, BRICK_RETURN)
        g.group("削角红砖门楼")
    g.poly(nose, nose_top, nose_top + .045, BRICK_RETURN)
    for sign in (-1, 1):
        g.cyl((sign * (tip - chamfer - .19), nose_y - .06,
               (nose_top + sill) / 2), .044, nose_top - sill, "#DAD6CD", n=8)

    g.group("黑底金字标识")
    plaque_z = nose_top - .98
    plaque_w = tip * 1.19
    _solid(g, -plaque_w / 2, plaque_w / 2, nose_y - .094, nose_y - .017,
           plaque_z - .32, plaque_z + .32, "#34322F")
    _lettering(g, (0, nose_y - .112, plaque_z))

    g.group("扇形屋顶")
    roof = "#626A63" if plaza else "#765349"
    g.poly(footprint, height, height + .05, roof)
    for a, b in zip(footprint, footprint[1:] + footprint[:1]):
        edge = _Facade(g, a, b)
        edge.strip(0, edge.span, height - .11, height + .17, -.018, .18, COPING)
    # The coping follows the shallow arc in plan along the white entry.
    g.group("入口三步石阶与平台")
    for index in range(3):
        wall_y = front_y + curve + .04
        outer = -.5 * d + (.30 if plaza else 1.37) + .39 * index
        left, right = -front_x - .15, front_x + .15
        if plaza:
            # The plaza-side corner trims back at the ring approach.
            step = [(left, outer), (right - 3.18, outer),
                    (right, -.5 * d + 2.73), (right, wall_y), (left, wall_y)]
            g.poly(step, .061 + .15 * index, .211 + .15 * index, STONE)
        else:
            _solid(g, left, right, outer, wall_y, .061 + .15 * index, .211 + .15 * index, STONE)
    if not plaza:
        g.group("群言堂横向无障碍坡道")
        # The ramp travels along the facade and shares the upper landing.
        _ramp(g, -front_x - .31, front_x - .59, -.5 * d + .035, -.5 * d + 1.24, sill)
        _solid(g, front_x - .59, front_x + .17, -.5 * d + .035, -.5 * d + 1.58,
               .064, sill, STONE)

    g.group("南侧折梯与红砖护墙")
    # The stairs fold around the shallow south-side landing. Their shared
    # position is south in world space for both opposing hall rotations.
    sign = -1 if plaza else 1
    inner, outer = w * .391, w * .485
    mid = (inner + outer) / 2
    landing = stair_far + .93
    for i, (a, b, ya, yb, lo, hi, cheek) in enumerate((
        (mid + .075, outer, stair_near, stair_far, .07, 1.62, outer),
        (inner, mid - .075, stair_far, stair_near, 1.62, 3.17, mid - .075),
    )):
        x0, x1 = sorted((a * sign, b * sign))
        _step(g, x0, x1, ya, yb, lo, hi, 10, STONE, soffit=.21 if i else None)
        _stair_cheek(g, cheek * sign - .095, cheek * sign + .095, ya, yb, lo + .83, hi + .83)
    x0, x1 = sorted((inner * sign, outer * sign))
    _solid(g, x0, x1, stair_far, landing, .067, 1.48, BRICK_RETURN)
    _solid(g, x0, x1, stair_far, landing, 1.48, 1.62, STONE)
    _solid(g, x0, x1, landing - .16, landing, 1.62, 2.71, BRICK)
    x0, x1 = sorted((w * .348 * sign, (mid - .075) * sign))
    _solid(g, x0, x1, stair_near - 1.29, stair_near, 2.97, 3.17, STONE)
    _rail(g, (x0, stair_near - 1.19, 3.17), (x1, stair_near - 1.19, 3.17))


def _gaps(span, positions, width):
    return [(span * t - width / 2, span * t + width / 2) for t in positions]


def _office(g, w, d, floors):
    h = 3.57
    storeys = floors - 1
    parapet = storeys * h + .51
    z_base = .37
    x0, x1 = -.5 * w + .17, .5 * w - .17
    street, plaza = -.5 * d + 1.43, .5 * d
    rear_arcade = plaza - .43 * d
    south_end, north_end = -.233 * w, .354 * w
    south_front = plaza - 3.55
    north_front = plaza - 5.7
    footprint = [(x0, street), (x1, street), (x1, north_front), (north_end, north_front),
                 (north_end, rear_arcade), (south_end, rear_arcade),
                 (south_end, south_front), (x0, south_front)]
    g.group("凹字形砖楼基座")
    g.poly(footprint, .061, z_base, STONE)
    shell = []
    # Narrower end lights, matching the recessed paired openings in the
    # 2025 gate view. The courtyard walls continue behind the stone screen.
    for index, (a, b) in enumerate(zip(footprint, footprint[1:] + footprint[:1])):
        face = _Facade(g, a, b)
        exposed = index in (0, 1, 7)
        count = min(10, max(1, round(face.span / (4.20 if exposed else 4.85))))
        pos = [(i + .5) / count for i in range(count)]
        if index == 7:
            pos = [p for p in pos if p > .16]  # broad brick pier at the south end
        openings = []
        for i in range(storeys):
            base = i * h
            if index == 0 and i == 0:
                gaps = _gaps(face.span, [.12, .22, .32, .66, .76, .86], 1.76)
                gaps.insert(3, (face.span * .43, face.span * .56))
                openings.append((base + .57, base + 2.96, gaps))
            else:
                tall = index in (3, 4, 5) and i < 4
                gaps = _gaps(face.span, pos, min(face.span * .46, 2.32 if exposed else 2.54))
                openings.append((base + (.52 if tall else .96),
                                 base + (2.93 if tall else 2.68), gaps))
        shell.append((face, openings, BRICK if exposed else BRICK_RETURN))
    g.group("深窗洞红砖墙")
    for face, openings, wall in shell:
        _wall(face, parapet, openings, wall, z_base, .36)
    g.group("行政楼门窗玻璃")
    for face, openings, _ in shell:
        _windows(face, openings, .31)

    g.group("行政楼屋顶与退台")
    g.poly(footprint, parapet, parapet + .09, "#777770")
    top_x0, top_x1 = x0 + .73, x1 - 1.48
    top_y0, top_y1 = street + 1.49, rear_arcade - .77
    top_z = parapet + h - .19
    _solid(g, top_x0, top_x1, top_y0, top_y1, parapet + .09, top_z, BRICK)
    for a, b in (((top_x0, top_y0), (top_x1, top_y0)),
                 ((top_x1, top_y1), (top_x0, top_y1))):
        face = _Facade(g, a, b)
        gaps = _gaps(face.span, (.18, .43, .63, .84), face.span * .125)
        _windows(face, [(parapet + 1.10, parapet + 2.19, gaps)], -.028, panes=3)
    _solid(g, top_x0 - .11, top_x1 + .11, top_y0 - .095, top_y1 + .095,
           top_z - .19, top_z + .09, "#797871")
    # Low parapets leave an exposed roof terrace over both wing returns.
    for a, b in zip(footprint, footprint[1:] + footprint[:1]):
        face = _Facade(g, a, b)
        face.strip(0, face.span, parapet + .09, parapet + .31, .005, .22, BRICK_RETURN)

    g.group("浅石多层框廊")
    # The broad west screen is separated from the brick facade by genuinely
    # open air. Its unequal piers, end slot, and setback read at flag level.
    posts = ((-.487, -.391), (-.354, -.304), (-.182, -.152),
             (-.026, .008), (.171, .223), (.360, .391), (.465, .493))
    screen_y = plaza - .26
    screen_back = screen_y - .76
    frame_bottom = .74
    lintel_bottom, lintel_top = 3.53 * h, 4.04 * h
    for lo, hi in posts:
        _solid(g, w * lo, w * hi, screen_back, screen_y,
               frame_bottom, lintel_bottom, CREAM)
    _solid(g, w * -.487, w * .493, screen_back, screen_y,
           lintel_bottom, lintel_top, CREAM)
    _solid(g, w * -.487, w * .493, screen_back - .025, screen_y + .078,
           lintel_top - .102, lintel_top + .027, COPING)
    _solid(g, w * -.486, w * .492, screen_back - .05, screen_y,
           .37, frame_bottom, STONE)

    g.group("开敞进深与逐层平台")
    inner_run = plaza - 3.52
    for row in range(1, 4):
        z = h * row + .12
        _solid(g, x0, x1, inner_run, screen_y - .03, z - .29, z, CREAM_RETURN)
        _solid(g, south_end, north_end, rear_arcade - .03, rear_arcade + 2.95,
               z - .27, z, "#AFA69A")
        for x in (south_end, north_end - .93):
            _solid(g, x, x + .93, rear_arcade + 2.90, inner_run + .025,
                   z - .29, z, CREAM_RETURN)
    g.group("框廊金属栏杆")
    for row in range(1, 4):
        z = h * row + .12
        for (_, left), (right, _) in zip(posts, posts[1:]):
            _rail(g, (w * left, screen_back - .018, z), (w * right, screen_back - .018, z))
        _rail(g, (x0 + .25, inner_run + .04, z), (x1 - .25, inner_run + .04, z))
        _rail(g, (south_end, rear_arcade + 2.89, z), (north_end, rear_arcade + 2.89, z))
    g.group("东侧入口雨棚与平台")
    _solid(g, -.084 * w, .078 * w, street - 1.16, street + .032,
           3.18, 3.48, "#9EA5A4")
    _solid(g, -.09 * w, .083 * w, street - 1.33, street + .065,
           .065, .34, STONE)


def build(g, name, w, d, f, v):
    """Append the named building using the standard Campus.building arguments."""
    if name == NAMES[2]:
        _office(g, w, d, f)
    elif name in NAMES[:2]:
        _hall(g, w, d, f, plaza=name == NAMES[1])
    else:
        raise ValueError(f"Unknown Tengfei Square building: {name}")


def build_link(g, span, *, deck=4.63, width=2.65):
    """Optional west footbridge. The G origin is its eastern landing at grade.

    The span extends along -X to the teaching side. The short north landing
    and recessed north/south hall spine are static and belong to the link.
    """
    g.group("双堂背部与北端落脚")
    _solid(g, -width * .69, width * .69, -30.5, 2.55, .067, deck - .28, BRICK_RETURN)
    _solid(g, -width * .75, width * .75, -30.65, 2.76,
           deck - .28, deck, "#807D72")
    west, east = -width * .74, width * .74
    _solid(g, east - .21, east, -2.22, 2.64, deck, deck + 2.94, CREAM_RETURN)
    for outer, inner in ((-2.22, -width * .44), (width * .44, 2.64)):
        _solid(g, west, west + .25, outer, inner, deck, deck + 2.94, CREAM_RETURN)
    for y in (-2.22, 2.42):
        _solid(g, west + .25, east - .21, y, y + .22, deck, deck + 2.94, BRICK_RETURN)
    _solid(g, west, west + .25, -width * .44, width * .44,
           deck + 2.34, deck + 2.94, CREAM_RETURN)
    _solid(g, -width * .77, width * .77, -2.35, 2.74,
           deck + 2.87, deck + 3.11, "#79766B")
    g.group("西侧过街连廊")
    _solid(g, -span, -width * .71, -width / 2, width / 2,
           deck - .34, deck, STONE)
    for ratio in (.67, .33):
        x = -span * ratio
        _solid(g, x - .27, x + .27, -.28, .28, .067, deck - .34, CREAM_RETURN)
    for side in (-1, 1):
        y = side * (width / 2 - .14)
        _rail(g, (-span + .12, y, deck), (-width * .71, y, deck), pitch=2.4)
