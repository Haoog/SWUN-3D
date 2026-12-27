"""Air Harbor campus dining halls, in local metres on the z=0 datum.

The six halls keep their plan names and placement transforms. The sixth hall's
front faces local -Y. At the fifth hall the arcade is on -Y and the slit-window
return is on +X. See the dining reference notes for the orientation evidence.
"""

from math import atan2, cos, isfinite, pi, sin


BRICK = "#A75746"
BRICK_RETURN = "#9B5244"
BRICK_WARM = "#AE604B"
SHADOW_BRICK = "#8C4B3F"
STONE = "#B7B6AD"
STONE_LIGHT = "#C7C6BB"
GRANITE = "#AAA9A2"
PLINTH = "#8D8D87"
ROOF = "#8C8C85"
METAL = "#43494D"
BLACK = "#282F33"
GLASS = "#577680"
DOOR_GLASS = "#3F5960"
LOUVRE = "#333737"
SOUTH, EAST, NORTH, WEST = range(4)
# KFC storefront beside the west-front side of Canteen No.6, in hall local metres:
# The KFC & KCOFFEE shopfront is recessed into the ground-floor west elevation
# between u = KFC_U0..KFC_U1 (west-face run metres, south-west corner running
# north). KFC_LOCAL is only the low timber terrace in front of it: centre x,
# centre y, depth x, width y, envelope height. Verified clear of paths/roads.
KFC_U0, KFC_U1, KFC_DOOR_U = 15.25, 22.25, 18.5
KFC_LOCAL = (-31.25, -18.6, 4.5, 8.8, 2.86)
KFC_RED = "#C9181D"


def _block(g, x0, x1, y0, y1, z0, z1, color):
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
          (x1 - x0, y1 - y0, z1 - z0), color)


class _Face:
    """u increases to the observer's right. Offset increases out of the wall."""

    def __init__(self, g, side, w, d):
        self.g = g
        self.side = side
        self.span = w if side in (SOUTH, NORTH) else d
        self.run, self.normal = (
            ((1, 0), (0, -1)), ((0, 1), (1, 0)),
            ((-1, 0), (0, 1)), ((0, -1), (-1, 0)),
        )[side]
        self.distance = (d if side in (SOUTH, NORTH) else w) / 2

    def point(self, u, z, offset=0):
        signed = self.distance + offset
        return (self.run[0] * u + self.normal[0] * signed,
                self.run[1] * u + self.normal[1] * signed, z)

    def solid(self, a, b, bottom, top, inner, outer, color):
        if b <= a or top <= bottom:
            return
        span, depth = b - a, outer - inner
        size = (span, depth) if self.side in (SOUTH, NORTH) else (depth, span)
        self.g.box(self.point((a + b) / 2, (bottom + top) / 2, (inner + outer) / 2),
                   (*size, top - bottom), color)

    def panel(self, a, b, bottom, top, offset, color):
        self.g.mesh([self.point(u, z, offset)
                     for u, z in ((a, bottom), (b, bottom), (b, top), (a, top))],
                    [(0, 1, 2, 3)], color)


def _centres(span, count):
    return [(index + 0.5 - count / 2) * span / count for index in range(count)]


def _u_span(face, x0, x1):
    a, b = x0 * face.run[0], x1 * face.run[0]
    return (a, b) if a <= b else (b, a)


def _u_at(face, lx):
    return lx * face.run[0]


def _wall_band(face, a, b, z0, z1, holes, brick, depth=0.40):
    """Build the piers between rectangular openings. Paired bands form the jambs."""
    edge = a
    for u, width in holes:
        face.solid(edge, u - width / 2, z0, z1, -depth, 0, brick)
        edge = u + width / 2
    face.solid(edge, b, z0, z1, -depth, 0, brick)


def _brick_joints(face, a, b, z0, z1, offset, color):
    # Mesh the close-view course lines as thin colour inlays so they also
    # survive the film and web exporters. Keep the building silhouette flush.
    step = 0.19
    for i in range(int(z0 / step) + 1, int(z1 / step) + 1):
        z = i * step
        if z + 0.012 < z1:
            face.panel(a, b, z, z + 0.012, offset + 0.006, color)


def _glazing(face, a, b, bottom, top, offset, color, divisions=1, trim=0.08,
             frame=BLACK):
    """Sealed glazing cassette with projecting jambs and leaf divisions."""
    face.panel(a, b, bottom, top, offset, color)
    for x in (a, b - trim):
        face.solid(x, x + trim, bottom, top, offset - 0.024, offset + 0.045, frame)
    for z in (bottom, top - trim):
        face.solid(a + trim, b - trim, z, z + trim,
                   offset - 0.024, offset + 0.045, frame)
    for u in _centres(b - a, divisions)[:-1]:
        x = u + (a + b) / 2 + (b - a) / (2 * divisions)
        face.solid(x - trim / 2, x + trim / 2, bottom + trim, top - trim,
                   offset - 0.024, offset + 0.045, frame)


def _louvre(face, a, b, bottom, top, offset):
    face.panel(a, b, bottom, top, offset - 0.092, BLACK)
    pitch = (top - bottom) / 7
    for i in range(7):
        z = bottom + (i + 0.12) * pitch
        face.g.mesh([face.point(u, level, depth) for u, level, depth in (
            (a, z, offset), (b, z, offset),
            (b, z + pitch * 0.47, offset - 0.075),
            (a, z + pitch * 0.47, offset - 0.075),
        )], [(0, 1, 2, 3)], "#515456")


def _steps(g, half, front_y, landing_y):
    """Three low risers and a continuous landing below the recess."""
    tread = min(0.48, -front_y * 0.12)
    riser = 0.135
    approach = front_y - 3 * tread
    for i in range(3):
        y0 = approach + i * tread
        y1 = landing_y if i == 2 else y0 + tread
        _block(g, -half, half, y0, y1, 0, (i + 1) * riser, GRANITE)
    return approach


def _handrails(g, half, approach, front_y):
    for x in (-half + 0.28, half - 0.28):
        p = (x, approach + 0.10, 1.02)
        q = (x, front_y - 0.10, 1.27)
        r = (x, front_y + 0.64, 1.27)
        g.beam(p, q, 0.043, "#AEB6B8")
        g.beam(q, r, 0.043, "#AEB6B8")
        for end, base in ((p, 0.12), (q, 0.40), (r, 0.40)):
            g.beam((end[0], end[1], base), end, 0.037, "#969EA1")


def _soffit(g, half, y0, y1, z):
    """Flat grey soffit around eight shallow downlight recesses."""
    cy = (y0 + y1) / 2
    border = min(0.32, (y1 - y0) * 0.23)
    radius = min(0.18, border * 0.64, half * 0.055)
    n = 12
    for lo, hi in ((y0, cy - border), (cy + border, y1)):
        g.mesh([(-half, lo, z), (-half, hi, z), (half, hi, z), (half, lo, z)],
               [(0, 1, 2, 3)], STONE)
    for x in _centres(half * 2, 8):
        left, right = x - half / 8, x + half / 8
        # Walk the rectangular cell boundary counterclockwise.
        rim = [(right, cy + border * t, z) for t in (0, 0.5, 1)] + [
            (x + (right - x) * t, cy + border, z) for t in (0, -0.5, -1)
        ] + [(left, cy + border * t, z) for t in (0, -0.5, -1)] + [
            (x + (right - x) * t, cy - border, z) for t in (0, 0.5, 1)
        ]
        # Match circle angles to the CCW order of the cell boundary.
        angles = (0, 27, 45, 90, 117, 135, 180, 207, 225, 270, 297, 315)
        circle = [(x + radius * cos(deg * pi / 180),
                   cy + radius * sin(deg * pi / 180), z) for deg in angles]
        rings = [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        g.mesh(rim + circle, rings, STONE)
        inset = [(x0, y0, z + 0.048) for x0, y0, _ in circle]
        g.mesh(circle + inset, rings, "#75756F")
        g.mesh(inset, [tuple(reversed(range(n)))], "#EEDBB2")


def _curtain(face, half, z0, z1, offset):
    g = face.g
    modules = 8
    pitch = 2 * half / modules
    floors = (z1 - z0) / 2
    blues = ("#559AC8", "#599FCA", "#5299C8", "#4C91BE",
             "#589DCC", "#5AA2CA", "#579BC6", "#4F93C1")
    g.group("二三层亮蓝幕墙")
    face.solid(-half, half, z0, z1, offset - 0.14, offset - 0.03, "#32566A")
    for u in (-half, half):
        face.solid(u - 0.035, u + 0.035, z0, z1,
                   offset - 0.52, offset + 0.032, METAL)
    for row in range(2):
        bottom = z0 + row * floors
        top = bottom + floors
        sash_bottom = bottom + floors * 0.34
        sash_top = bottom + floors * 0.56
        for i, u in enumerate(_centres(half * 2, modules)):
            a, b = u - pitch / 2, u + pitch / 2
            glass = blues[(i + row) % len(blues)]
            # A few awning lights stand open on each floor. The fixed frame
            # stays in the curtain-wall plane and the sash hinges at its top.
            if i in ((2, 4, 6) if row == 0 else (1, 3, 6)):
                face.panel(a + 0.035, b - 0.035, bottom, sash_bottom, offset, glass)
                face.panel(a + 0.035, b - 0.035, sash_top, top, offset, glass)
                face.panel(a + 0.035, b - 0.035, sash_bottom, sash_top,
                           offset - 0.022, "#233944")
                lean = pi / 6
                end = sash_top - (sash_top - sash_bottom) * cos(lean)
                projection = (sash_top - sash_bottom) * sin(lean)
                for color, inset, depth in ((METAL, 0.07, 0.012),
                                            ("#365765", 0.12, 0.019)):
                    t = inset - 0.07
                    vertices = [
                        face.point(x, z, offset + p + depth)
                        for x, z, p in (
                            (a + inset, end + t, projection - t * 0.58),
                            (b - inset, end + t, projection - t * 0.58),
                            (b - inset, sash_top - t, t * 0.58),
                            (a + inset, sash_top - t, t * 0.58),
                        )
                    ]
                    g.mesh(vertices, [(0, 1, 2, 3)], color)
                face.solid(u - 0.028, u + 0.028, bottom, sash_bottom,
                           offset - 0.02, offset + 0.032, METAL)
                face.solid(u - 0.028, u + 0.028, sash_top, top,
                           offset - 0.02, offset + 0.032, METAL)
                g.mesh([face.point(x, z, offset + dep + 0.025)
                        for x, z, dep in ((u - 0.027, end, projection),
                                          (u + 0.027, end, projection),
                                          (u + 0.027, sash_top, 0),
                                          (u - 0.027, sash_top, 0))],
                       [(0, 1, 2, 3)], METAL)
            else:
                face.panel(a + 0.035, b - 0.035, bottom, top, offset, glass)
                if row == 0 or i != 0:  # Keep the upper inscription bay continuous.
                    face.solid(u - 0.028, u + 0.028, bottom, top,
                               offset - 0.02, offset + 0.032, METAL)
            if i:
                face.solid(a - 0.036, a + 0.036, bottom, top,
                           offset - 0.018, offset + 0.052, METAL)
        face.solid(-half, half, bottom, bottom + (0.14 if row else 0.10),
                   offset - 0.055, offset + 0.052, METAL)
    g.group("学生生活广场 · 金属题字")
    left_bay = -half + pitch / 2
    g.text("学生生活广场", face.point(left_bay, z1 - floors * 0.25, offset + 0.047),
           min(pitch * 0.123, 0.69), "#DCC287")
    g.text("Students' Recreation Center",
           face.point(left_bay, z1 - floors * 0.40, offset + 0.047),
           min(pitch * 0.067, 0.35), "#DCC287")


def _six(g, w, d, f, v):
    front = -d / 2
    recess = min(2.0, d * 0.27)
    set_back = min(0.58, d * 0.07)
    half = w / 2
    portal = w * 0.364
    glazed = half - min(2.05, w * 0.065)
    eaves = 4.14
    top = 12.82
    cut = -d * 0.08
    lining = min(0.38, (half - portal) * 0.30)
    south = _Face(g, SOUTH, w, d)

    g.group("红砖两翼与后座")
    _block(g, -half + lining, -portal, front + set_back, front + recess, 0, eaves, BRICK)
    _block(g, portal, half - lining, front + set_back, front + recess, 0, eaves, BRICK)
    _block(g, -half + lining, half - lining, front + recess + 0.07, cut,
           0, top - 0.15, BRICK)
    _block(g, -half, half, cut, d / 2, 0, top - 0.54, BRICK_RETURN)
    # On both sides the brick face sits behind the blue glass's outside plane.
    for a, b in ((-half, -glazed), (glazed, half)):
        south.solid(a, b, eaves, top - 0.15, -recess - 0.07, -set_back, BRICK)
        _brick_joints(south, a, b, eaves, top - 0.15, -set_back, "#A05C4D")
    for a, b in ((-half, -portal), (portal, half)):
        _brick_joints(south, a, b, 0, eaves, -set_back, "#A05C4D")
    g.group("首层红砖长百叶")
    for side in (EAST, WEST):
        face = _Face(g, side, w, d)
        a, b = (front + set_back, cut) if side == EAST else (-cut, -front - set_back)
        lo, hi = 2.08, 2.84
        end = KFC_U0 if side == WEST else b
        centre = (a + end) / 2
        width = min(4.9, (end - a) * 0.65)
        for bottom, top_edge in ((0, lo), (hi, eaves)):
            face.solid(a, end, bottom, top_edge, -lining, 0, BRICK)
            _brick_joints(face, a, end, bottom, top_edge, 0, "#A05C4D")
        _wall_band(face, a, end, lo, hi, [(centre, width)], BRICK, lining)
        upper_edge = front + recess + 0.07
        if side == EAST:
            face.solid(upper_edge, b, eaves, top - 0.15, -lining, 0, BRICK)
        else:
            # Brick return south of the shopfront up to the eaves, plus the
            # upper wall above the recessed shop (same brick as before).
            face.solid(KFC_U1, b, 0, eaves, -lining, 0, BRICK)
            _brick_joints(face, KFC_U1, b, 0, eaves, 0, "#A05C4D")
            face.solid(a, b, eaves, top - 0.15, -lining, 0, BRICK)
            _brick_joints(face, a, b, eaves, top - 0.15, 0, "#A05C4D")
        _louvre(face, centre - width / 2, centre + width / 2, lo, hi, -lining * 0.45)

    g.group("平顶与深灰金属压边")
    _block(g, -half, half, front + set_back, cut, top - 0.15, top, ROOF)
    _block(g, -glazed, glazed, front - 0.035, front + set_back,
           top - 0.15, top, METAL)
    _block(g, -half, half, cut, d / 2, top - 0.54, top - 0.41, "#96948B")
    _block(g, -half, half, front + set_back, front + set_back + 0.10,
           top - 0.14, top + 0.008, METAL)
    # Two low roof fields are distinguishable in the aerial image.
    for y, z in ((-d * 0.26, top), (d * 0.23, top - 0.41)):
        _block(g, -w * 0.12, w * 0.12, y - d * 0.045, y + d * 0.045,
               z, z + 0.12, "#717F83")

    g.group("灰石雨棚与嵌灯")
    _soffit(g, portal, front, front + recess, eaves - 0.26)
    _block(g, -portal, portal, front, front + recess + 0.07,
           eaves - 0.208, eaves + 0.06, STONE)
    south.solid(-glazed, glazed, eaves - 0.19, eaves + 0.09, -set_back,
                0.028, "#A5A8A6")
    _curtain(south, glazed, eaves + 0.09, top - 0.15, 0.0)

    g.group("入口灰石台阶与不锈钢栏杆")
    approach = _steps(g, portal, front, front + recess + 0.07)
    _handrails(g, portal, approach, front)

    g.group("三组门窗与暖色高窗楣")
    # Fill the door plane between cassettes without filling the arcade volume.
    column_pitch = (2 * portal - 0.84) / 3
    half_door = column_pitch * 0.438
    bays = _centres(3 * column_pitch, 3)
    openings = [(x, 2 * half_door) for x in bays]
    for x in bays:
        a, b = x - half_door, x + half_door
        _glazing(south, a, b, 0.404, 2.82, -recess, DOOR_GLASS,
                 divisions=6, trim=0.10)
        _glazing(south, a, b, 2.82, 3.58, -recess, "#B09A6D",
                 divisions=6, trim=0.09)
    for level0, level1 in ((0.405, 3.58), (3.58, eaves)):
        edge = -portal
        holes = openings if level0 < 1 else ()
        for x, width in holes:
            south.solid(edge, x - width / 2, level0, level1,
                        -recess - 0.073, -recess, "#9A9B93")
            edge = x + width / 2
        south.solid(edge, portal, level0, level1,
                    -recess - 0.073, -recess, "#9A9B93")

    g.group("四根花岗石方柱")
    for fact in (-1.5, -0.5, 0.5, 1.5):
        x = fact * column_pitch
        pier = min(0.84, column_pitch * 0.25)
        _block(g, x - pier / 2, x + pier / 2, front + 0.23, front + 0.23 + pier,
               0.405, eaves - 0.24, STONE_LIGHT)
        _block(g, x - pier * 0.53, x + pier * 0.53, front + 0.21, front + 0.26 + pier,
               0.404, 0.60, GRANITE)

    _kfc_storefront(g, _Face(g, WEST, w, d))


def _kfc_storefront(g, face):
    """KFC & KCOFFEE frontage recessed into the west ground floor of Canteen No.6.

    The glass door, two side lights and stacked ad light boxes sit flush in the
    existing brick elevation (one storey, under the 4.14 m eaves). A low timber
    terrace with KCOFFEE planters, red/white umbrellas and metal tables stands
    directly in front; there is no separate red KFC box volume.
    """
    u0, u1, du = KFC_U0, KFC_U1, KFC_DOOR_U
    white, glass, dark = "#ECEBE4", "#B8A78C", "#1E2225"

    g.group("肯悦咖啡门店 · 白框玻璃门面")
    face.solid(u0, u1, 0.0, 0.16, -0.22, 0.03, GRANITE)
    face.solid(u0, u1, 3.86, 4.14, -0.20, 0.03, white)
    for a, b in ((u0, u0 + 0.12), (u1 - 0.12, u1), (17.44, 17.56), (19.44, 19.56),
                 (du - 0.05, du + 0.05), (20.84, 20.96)):
        face.solid(a, b, 0.16, 3.86, -0.20, 0.03, white)
    face.solid(17.56, 19.44, 2.80, 2.90, -0.19, 0.02, white)
    for a, b in ((u0 + 0.12, 17.44), (17.56, du - 0.05), (du + 0.05, 19.44),
                 (19.56, 20.84)):
        face.solid(a, b, 0.16, 3.86, -0.15, -0.11, glass)
    # Warm interior cues: ceiling lights, counter, timber floor, glimpse of stairs.
    for a, b in ((u0 + 0.2, 17.4), (17.6, 20.8)):
        face.solid(a, b, 3.40, 3.72, -0.108, -0.098, "#EFE3C5")
    face.solid(u0 + 0.2, 17.4, 0.72, 1.12, -0.108, -0.098, "#B56541")
    face.solid(u0 + 0.2, 17.4, 0.16, 0.44, -0.108, -0.098, "#A2794F")
    face.solid(19.6, 20.8, 0.16, 0.50, -0.108, -0.098, "#A2794F")
    face.solid(19.6, 20.8, 1.02, 1.96, -0.108, -0.098, "#6C8388")
    for a, b in ((du - 0.17, du - 0.12), (du + 0.12, du + 0.17)):
        face.solid(a, b, 0.92, 1.48, -0.03, 0.07, "#BFC2BE")
    for u in (18.0, 19.0):
        face.solid(u - 0.17, u + 0.17, 0.78, 2.42, -0.10, -0.07, dark)
        for i, ch in enumerate("KCOFFEE"):
            g.text(ch, face.point(u, 2.27 - i * 0.225, -0.068), 0.17, "#FFFFFF", -pi / 2)

    g.group("肯悦咖啡门店 · 竖向广告灯箱")
    lb0 = 20.96
    face.solid(lb0, u1 - 0.12, 0.16, 3.86, -0.08, 0.02, "#EDE7DA")
    for col, z0, z1 in (("#C8282C", 3.20, 3.78), ("#E8BEAC", 2.56, 3.10),
                        ("#F3EEE2", 1.92, 2.46), ("#C8282C", 1.26, 1.82),
                        ("#F0D9C6", 0.24, 1.16)):
        face.solid(lb0 + 0.08, u1 - 0.20, z0, z1, -0.06, 0.04, col)
    g.text("KFC", face.point((lb0 + u1 - 0.12) / 2, 3.50, 0.052), 0.20, "#FFFFFF", -pi / 2)

    g.group("肯悦咖啡门店 · 木平台与灰石台阶")
    tx0, tx1, ty0, ty1 = -32.92, -29.0, -23.0, -14.2
    _block(g, tx0 - 0.05, tx1, ty0 - 0.04, ty1 + 0.04, 0, 0.22, "#6A4A30")
    _block(g, tx0, tx1, ty0, ty1, 0.22, 0.29, "#9A6B42")
    for gy in (-22.3, -21.7, -21.1, -20.5, -18.9, -18.3, -17.7, -17.1, -16.5, -15.9, -15.3, -14.7):
        _block(g, tx0 + 0.04, tx1 - 0.04, gy - 0.012, gy + 0.012, 0.29, 0.294, "#7D5634")
    _block(g, -33.48, -33.20, -19.9, -17.1, 0, 0.10, GRANITE)
    _block(g, -33.20, -32.92, -19.9, -17.1, 0, 0.20, GRANITE)
    _block(g, -32.92, -31.40, -20.0, -17.0, 0.29, 0.325, STONE_LIGHT)

    g.group("肯悦咖啡门店 · KCOFFEE 花箱与绿植")
    greens = ("#4F7A3E", "#5C8A46", "#3F6A36")

    def planter(cx, cy, sx, sy, facing):
        _block(g, cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, 0.29, 0.88, "#23272A")
        _block(g, cx - sx / 2 - 0.02, cx + sx / 2 + 0.02, cy - sy / 2 - 0.02,
               cy + sy / 2 + 0.02, 0.84, 0.89, "#33383C")
        if facing == "x-":
            g.text("KCOFFEE", (cx - sx / 2 - 0.012, cy, 0.585), 0.155, "#F4F3EE", -pi / 2)
        elif facing == "y+":
            g.text("KCOFFEE", (cx, cy + sy / 2 + 0.012, 0.585), 0.155, "#F4F3EE", pi)
        elif facing == "y-":
            g.text("KCOFFEE", (cx, cy - sy / 2 - 0.012, 0.585), 0.155, "#F4F3EE", 0)
        for i in range(3):
            off = (i - 1) * 0.58
            if sx > sy:
                px, py = cx + off * sx, cy
            else:
                px, py = cx, cy + off * sy
            g.ell((px, py, 1.02 + 0.04 * (i % 2)),
                  (min(0.30, sx * 0.42), min(0.30, sy * 0.42), 0.22),
                  greens[i % 3], n=8, rings=4)

    planter(-32.62, -22.05, 0.44, 1.50, "x-")
    planter(-32.62, -15.15, 0.44, 1.50, "x-")
    planter(-31.75, -22.68, 1.50, 0.44, "y-")
    planter(-31.75, -14.52, 1.50, 0.44, "y+")
    planter(-31.20, -16.40, 1.20, 0.42, "y+")

    g.group("肯悦咖啡门店 · 红白条纹遮阳伞")
    spots = ((-31.45, -22.0, 0.85), (-31.45, -20.35, 0.85), (-31.35, -15.55, 0.95))
    for cx, cy, half in spots:
        _block(g, cx - 0.035, cx + 0.035, cy - 0.035, cy + 0.035, 0.29, 2.62, "#23272A")
        eave, apex = 2.26, 2.80
        corners = ((cx - half, cy - half), (cx + half, cy - half),
                   (cx + half, cy + half), (cx - half, cy + half))
        for side in range(4):
            ax, ay = corners[side]
            bx, by = corners[(side + 1) % 4]
            for k in range(4):
                t0, t1 = k / 4, (k + 1) / 4
                col = KFC_RED if k % 2 == 0 else "#F2EFE8"
                g.mesh([(ax + (bx - ax) * t0, ay + (by - ay) * t0, eave),
                        (ax + (bx - ax) * t1, ay + (by - ay) * t1, eave),
                        (cx, cy, apex)], [(0, 1, 2)], col)

    g.group("肯悦咖啡门店 · 金属桌椅与红色立桶")
    for cx, cy, _half in spots:
        g.cyl((cx, cy, 1.03), 0.36, 0.035, "#ECEAE2", n=12)
        g.cyl((cx, cy, 0.67), 0.035, 0.70, "#3B4043", n=6)
        g.cyl((cx, cy, 0.32), 0.20, 0.03, "#3B4043", n=10)
        for dx in (-0.62, 0.62):
            sx, sy = cx + dx, cy
            _block(g, sx - 0.19, sx + 0.19, sy - 0.19, sy + 0.19, 0.70, 0.74, "#D3D5D1")
            _block(g, sx - 0.17, sx + 0.17, sy - 0.17, sy + 0.17, 0.32, 0.70, "#8E9492")
            bx = sx + (0.19 if dx > 0 else -0.19)
            _block(g, bx - 0.025, bx + 0.025, sy - 0.19, sy + 0.19, 0.74, 1.10, "#C6CAC7")
    g.cyl((-29.62, -14.72, 0.66), 0.24, 0.74, KFC_RED, n=14)
    g.cyl((-29.62, -14.72, 1.05), 0.25, 0.06, "#F2EFE8", n=14)
    g.text("KFC", (-29.62 - 0.236, -14.72, 0.68), 0.15, "#FFFFFF", -pi / 2)


def _five_road_wall(g, face, base, roof):
    """Solid red brick, two true strip-window courses, then open roof screens."""
    half = face.span / 2
    count = max(2, round(face.span / 4.5))
    u_values = _centres(face.span * 0.95, count)
    width = min(3.0, face.span * 0.79 / count)
    vents = {u_values[0], u_values[-1]}
    g.group("乌鲁木齐路侧 · 砖墙与横向带窗")
    edge = base
    for z in (2.40, 6.25):
        lo, hi = z - 0.38, z + 0.38
        face.solid(-half, half, edge, lo, -0.39, 0, BRICK_RETURN)
        _brick_joints(face, -half, half, edge, lo, 0, "#96564A")
        _wall_band(face, -half, half, lo, hi,
                   [(u, width) for u in u_values], BRICK_RETURN)
        for u in u_values:
            a, b = u - width / 2, u + width / 2
            if u in vents:
                _louvre(face, a, b, lo, hi, -0.15)
            else:
                _glazing(face, a, b, lo, hi, -0.23, GLASS, divisions=2, trim=0.06)
        edge = hi
    face.solid(-half, half, edge, roof, -0.39, 0, BRICK_RETURN)
    _brick_joints(face, -half, half, edge, roof, 0, "#96564A")

    g.group("乌鲁木齐路侧 · 开敞女儿墙")
    # An open parapet with a continuous lintel. The deck lies below the
    # apertures, so neither the room shell nor a backing panel closes the band.
    count = max(1, int((face.span - 0.7) / 6.15))
    width = min(5.0, face.span * 0.85 / count)
    clear_bottom = roof + 0.37
    clear_top = clear_bottom + 1.30
    face.solid(-half, half, roof, clear_bottom, -0.36, 0, BRICK_RETURN)
    _wall_band(face, -half, half, clear_bottom, clear_top,
               [(u, width) for u in _centres(face.span, count)], BRICK_RETURN, 0.36)
    face.solid(-half, half, clear_top, clear_top + 0.32, -0.36, 0, BRICK_RETURN)
    face.solid(-half, half, clear_top + 0.32, clear_top + 0.41, -0.41, 0.03, "#646968")


def _five(g, w, d, f, v):
    a, b, front, back = -w / 2, w / 2, -d / 2, d / 2
    arcade_depth = min(3.25, d * 0.23)
    arcade_back = front + arcade_depth
    eaves, roof, base = 3.38, 10.55, 0.23
    ends = min(w * 0.13, 3.40)
    south, east, north, west = (_Face(g, side, w, d) for side in range(4))
    wall_in = 0.39

    g.group("砖石基座与柱廊铺地")
    _block(g, a, b, front, back, 0, base, PLINTH)
    _block(g, a + ends, b - ends, front - 0.34, front, 0, 0.11, GRANITE)
    _block(g, a + ends, b - ends, front, arcade_back, base, base + 0.045, GRANITE)
    g.group("青春大道侧 · 直通灰石柱廊")
    pier = min(0.78, w * 0.065)
    for u in _centres(w - 2 * ends, 8):
        south.solid(u - pier / 2, u + pier / 2, base + 0.045, eaves,
                    -0.29 - pier, -0.29, STONE)
    _block(g, a + wall_in, b - wall_in, front, arcade_back, eaves,
           eaves + 0.28, STONE_LIGHT)
    # The back of the covered walk has broad, quiet doors, out of the
    # primary street-wall plane. The west end opens around the corner.
    g.group("柱廊内侧门窗")
    span = w - 2 * ends
    door_pitch = span / 8
    for u in _centres(span, 8):
        south.solid(u - door_pitch / 2, u - door_pitch * 0.38, base, eaves,
                    -arcade_depth - 0.35, -arcade_depth, SHADOW_BRICK)
        south.solid(u + door_pitch * 0.38, u + door_pitch / 2, base, eaves,
                    -arcade_depth - 0.35, -arcade_depth, SHADOW_BRICK)
        _glazing(south, u - door_pitch * 0.38, u + door_pitch * 0.38, base, eaves,
                 -arcade_depth, DOOR_GLASS, divisions=3)
    for x0, x1 in ((a + wall_in, a + ends), (b - ends, b - wall_in)):
        _block(g, x0, x1, arcade_back, arcade_back + 0.34, base, eaves, BRICK_RETURN)

    g.group("青春大道侧 · 橘红砖楼")
    for z0, z1 in ((eaves + 0.28, 4.68), (6.91, roof)):
        south.solid(a + wall_in, b - wall_in, z0, z1, -0.36, 0, BRICK_WARM)
        _brick_joints(south, a + wall_in, b - wall_in, z0, z1, 0, "#A96250")
    pitch = (w - 2 * ends) / 8
    windows = [(u, pitch * 0.79) for u in _centres(w - 2 * ends, 8)]
    _wall_band(south, a + wall_in, b - wall_in, 4.68, 6.91, windows, BRICK_WARM)
    for u, width in windows:
        _glazing(south, u - width / 2, u + width / 2, 4.68, 6.91,
                 -0.21, GLASS, divisions=2)
    g.group("西侧与后场素砖")
    north.solid(a + wall_in, b - wall_in, base, roof, -0.38, 0, BRICK_RETURN)
    # Open on the west at ground level, letting the colonnade turn the corner.
    west.solid(-d / 2, d / 2 - arcade_depth, base, eaves, -0.39, 0, BRICK_RETURN)
    west.solid(-d / 2, d / 2, eaves, roof, -0.39, 0, BRICK_RETURN)
    _five_road_wall(g, east, base, roof)

    g.group("平顶与背侧收边")
    _block(g, a + 0.20, b - 0.20, front + 0.20, back - 0.20,
           roof - 0.15, roof, "#94938A")
    for face in (south, north, west):
        half = face.span / 2 - (0.36 if face.side != WEST else 0)
        face.solid(-half, half, roof, roof + 0.46, -0.24, 0, BRICK_RETURN)
        face.solid(-half, half, roof + 0.46, roof + 0.53, -0.29, 0.03, "#777973")


def _one(g, w, d, f, v):
    """Small west building with a compact grey roof and set-back north bay."""
    half_w, half_d = w / 2, d / 2
    height = f * 3.82
    bay = w * 0.31
    stop = half_d - d * 0.10
    g.group("紧凑低层体量")
    _block(g, -half_w, half_w, -half_d, half_d, 0, 0.27, PLINTH)
    _block(g, -half_w, half_w, -half_d, stop, 0.27, height, BRICK_RETURN)
    for a, b in ((-half_w, -bay), (bay, half_w)):
        _block(g, a, b, stop, half_d, 0.27, height, BRICK)
    _block(g, -bay, bay, stop, half_d, 3.05, height, BRICK)
    g.group("面向舍区的北侧窗与入口")
    north = _Face(g, NORTH, w, d)
    north.solid(-bay, bay, 2.88, 3.13, stop - half_d, 0.026, GRANITE)
    if f > 1:
        for u in _centres(bay * 2, 6):
            width = bay * 0.23
            _glazing(north, u - width / 2, u + width / 2, 4.39, 5.87,
                     0.018, GLASS, trim=0.07)
    g.group("平顶中央低矮屋面构件")
    _block(g, -half_w, half_w, -half_d, half_d, height, height + 0.18, "#777972")
    _block(g, -w * 0.14, w * 0.10, -d * 0.12, d * 0.11, height + 0.18,
           height + 0.34, "#8C9798")
    g.group("一食堂 · 红砖柱深灰挑檐与玻璃店面")
    shop_c = -w * .09
    shop_half = w * .165
    sa, sb = shop_c - shop_half, shop_c + shop_half
    glass_off = stop - half_d + .04
    _glazing(north, sa + .25, sb - .25, .32, 3.06, glass_off,
             "#38535C", divisions=6, trim=.10, frame="#252E32")
    piers = 5
    col_c = 1.25
    for i in range(piers + 1):
        u = sa + (sb - sa) * i / piers
        pier = .62 if i in (0, piers) else .52
        north.solid(u - pier / 2, u + pier / 2, .27, 3.46,
                    col_c - pier / 2, col_c + pier / 2, BRICK)
        north.solid(u - pier * .56, u + pier * .56, .27, .56,
                    col_c - pier * .56, col_c + pier * .56, GRANITE)
    north.solid(sa - .35, sb + .35, 3.12, 3.46,
                stop - half_d - .06, col_c + .31, "#3C4245")
    north.solid(sa - .65, sb + .65, 3.46, 3.84,
                stop - half_d - .06, 2.20, "#3C4245")
    north.solid(sa - .68, sb + .68, 3.40, 3.48,
                2.10, 2.22, "#262B2E")
    for step_x in (shop_c - shop_half * .52, shop_c + shop_half * .48):
        _block(g, step_x - 2.1, step_x + 2.1, half_d + .05, half_d + 1.35,
               0, .27, GRANITE)

    g.group("一食堂 · 侧山墙外挂银灰钢梯")
    stair_x0, stair_x1 = -half_w - 2.32, -half_w - .10
    mid_x = (stair_x0 + stair_x1) / 2
    ya, ym, yb = -5.4, .6, 8.4
    z0, zm, z1 = .27, 2.22, 4.17
    steel = "#C9CFD0"
    rail = "#B9C1C3"
    _block(g, stair_x0, stair_x1, ym - .6, ym + .6, zm - .09, zm, steel)
    _block(g, stair_x0, stair_x1, yb - .2, yb + 1.3, z1 - .09, z1, steel)
    lanes = (
        (stair_x0, mid_x - .06, ya, z0, ym - .6, zm),
        (mid_x + .06, stair_x1, ym + .6, zm, yb - .2, z1),
    )
    for lx0, lx1, a_y, a_z, b_y, b_z in lanes:
        run = b_y - a_y
        rise = b_z - a_z
        count = 11
        for k in range(count):
            t0 = k / count
            ty0 = a_y + run * t0
            tz = a_z + rise * (k + 1) / count
            _block(g, lx0 + .03, lx1 - .03, min(ty0, ty0 + run / count),
                   max(ty0, ty0 + run / count) + .03,
                   tz - .05, tz, "#D4D8D8")
        for x in (lx0 + .05, lx1 - .05):
            g.beam((x, a_y, a_z - .06), (x, b_y, b_z - .06), .055, steel, 6)
            g.beam((x, a_y, a_z + .92), (x, b_y, b_z + .92), .035, rail, 6)
            for k in range(0, count + 1, 2):
                t = k / count
                py, pz = a_y + run * t, a_z + rise * t
                g.beam((x, py, pz), (x, py, pz + .92), .026, rail, 6)
    for x in (stair_x0 + .05, stair_x1 - .05):
        for py, pz in ((ya, z0), (ym - .55, zm), (ym + .55, zm), (yb + 1.2, z1)):
            g.beam((x, py, 0), (x, py, pz + .92), .03, rail, 6)
        g.beam((x, ya, z0 + .92), (x, ym - .55, zm + .92), .035, rail, 6)
        g.beam((x, ym + .55, zm + .92), (x, yb + 1.2, z1 + .92), .035, rail, 6)
    for py, z_hi in ((ym - .55, zm + .92), (yb + 1.2, z1 + .92)):
        g.beam((stair_x0 + .05, py, z_hi), (stair_x1 - .05, py, z_hi), .035, rail, 6)
    g.box((-half_w + .03, yb + .5, z1 + 1.0), (.06, 1.2, 2.0), DOOR_GLASS)


def _two(g, w, d, f, v):
    """Dark middle roof, rounded north-west corner and a pale north roof strip."""
    half_w, half_d = w / 2, d / 2
    top = f * 4.23
    rx, ry = w * 0.24, d * 0.24
    cross = -half_w + rx
    arc = [(cross - rx * cos(i * pi / 16), half_d - ry + ry * sin(i * pi / 16))
           for i in range(9)]
    outline = [(-half_w, -half_d), (half_w, -half_d), (half_w, half_d)] + arc[::-1]
    g.group("饮食广场主楼与西北圆角")
    g.poly(outline, 0, 0.32, PLINTH)
    g.poly(outline, 0.32, top, "#AB6454")
    g.group("北侧浅色挑檐与入口")
    start_lx, end_lx = -w * 0.155, w * 0.115
    north = _Face(g, NORTH, w, d)
    start, end = _u_span(north, start_lx, end_lx)
    span = end - start
    for i in range(6):
        u = start + span * (i + 0.5) / 6
        width = span * 0.118
        bottom = 0.32 if 1 <= i <= 4 else 0.98
        _glazing(north, u - width / 2, u + width / 2, bottom, 3.20,
                 0.016, DOOR_GLASS, divisions=2)
    if f > 1:
        north.solid(start, end, 4.41, 4.61, -0.006, 0.10, "#ABA89C")
        for u in (start + span * (i + 0.5) / 4 for i in range(4)):
            width = span * 0.222
            _glazing(north, u - width / 2, u + width / 2, 4.61, 7.47,
                     0.016, GLASS, divisions=3, trim=0.06)
    g.group("深灰屋面与北侧浅灰长带")
    g.poly(outline, top, top + 0.17, "#777974")
    _block(g, cross, half_w, half_d - ry * 0.75, half_d, top + 0.17,
           top + 0.37, "#C3C3B8")
    for u in _centres(w * 0.32, 3):
        _block(g, u + w * 0.05 - w * 0.038, u + w * 0.05 + w * 0.038,
               -d * 0.10, d * 0.13, top + 0.17, top + 0.30, "#636862")
    g.group("二食堂 · 红砖柱店面窗格与白砖带")
    north.solid(start - .3, end + .3, .30, .58, -.04, .20, STONE)
    win_w = span / 6 * .80
    for u0 in (start, end):
        north.solid(u0 - .26, u0 + .26, .30, 3.16, -.04, .24, BRICK)
    for i in range(1, 6):
        pu = start + span * i / 6
        north.solid(pu - .27, pu + .27, .32, 3.16, -.04, .24, BRICK)
    for i in range(6):
        u = start + span * (i + 0.5) / 6
        _glazing(north, u - win_w / 2, u + win_w / 2, .58, 3.12,
                 .05, "#38535C", divisions=3, trim=.08, frame="#252E32")
    north.solid(start - .45, end + .45, 3.14, 3.32, -.04, .62, "#3C4245")
    north.solid(start - .2, end + .2, 3.32, 4.32, -.04, .12, STONE_LIGHT)
    text_angle = atan2(north.run[1], north.run[0])
    span_lx = end_lx - start_lx
    g.text("Students", north.point(_u_at(north, start_lx + span_lx * .24), 3.82, .14),
           .48, "#C7A254", text_angle)
    g.text("Food", north.point(_u_at(north, start_lx + span_lx * .70), 3.82, .14),
           .48, "#C7A254", text_angle)


def _three(g, w, d, f, v):
    """Offset light and dark roof volumes with a notch on the dormitory side."""
    half_w, half_d = w / 2, d / 2
    top = f * 3.94
    inner_x, inner_y = -w * 0.10, d * 0.04
    # Two asymmetric masses follow the bright transverse roof and darker
    # eastern bay. The northwest notch is left open to the approach.
    g.group("错落主楼与西北内退")
    _block(g, -half_w, inner_x, -half_d, inner_y, 0, top - 0.41, "#A45B4A")
    _block(g, inner_x, half_w, -d * 0.37, half_d, 0, top, BRICK_RETURN)
    g.group("浅色横屋面与东翼屋面")
    _block(g, -half_w, inner_x, -half_d, inner_y, top - 0.41,
           top - 0.20, "#BBB7A9")
    _block(g, inner_x, half_w, -d * 0.37, half_d, top, top + 0.18, "#99978E")
    g.group("凹角一侧门窗")
    front = _Face(g, NORTH, w, d)
    left, right = -inner_x + w * 0.075, half_w - w * 0.07
    _glazing(front, left, right, 0.35, 2.99,
             inner_y - half_d + 0.022, DOOR_GLASS, divisions=4, trim=0.10)
    front.solid(left - 0.12, right + 0.12, 2.99, 3.24,
                inner_y - half_d, inner_y - half_d + 0.39, STONE)
    if f > 1:
        for u in _centres((half_w - inner_x) * 0.80, 3):
            u -= (half_w + inner_x) / 2
            width = min(4.30, (half_w - inner_x) * 0.25)
            _glazing(front, u - width / 2, u + width / 2, 4.36, 6.51,
                     0.018, GLASS, divisions=2, trim=0.07)
    g.group("北侧浅灰马赛克外壳与尖山墙门厅")
    shell_top = top - .20
    shell_a, shell_b = -w * .02, w * .19
    _block(g, shell_a, shell_b, half_d - .02, half_d + .10,
           .34, shell_top, "#D4D5CF")
    for i in range(1, 9):
        x = shell_a + (shell_b - shell_a) * i / 9
        g.box((x, half_d + .105, (shell_top + .34) / 2),
              (.023, .016, shell_top - .34), "#BDC1BD")
    for z in (.34 + (shell_top - .34) * i / 14 for i in range(1, 14)):
        g.box(((shell_a + shell_b) / 2, half_d + .106, z),
              (shell_b - shell_a, .016, .023), "#BDC1BD")

    portal_x = w * .055
    portal_half = 2.50
    eave_z, ridge_z = 4.86, 7.10
    half_span = portal_half + .45
    wall_y = half_d
    eave_y = wall_y + 3.2

    g.group("三食堂 · 双坡挑檐门厅")
    g.box((portal_x, wall_y + .14, 1.62), (3.72, .16, 3.24), "#BA744E")
    g.box((portal_x, wall_y + .24, 1.55), (3.24, .10, 2.86), "#334B50")
    for dx in (-1.08, 0, 1.08):
        g.box((portal_x + dx, wall_y + .30, 1.52), (.10, .08, 2.70), "#C68158")
    g.box((portal_x, wall_y + .30, 2.58), (3.16, .08, .10), "#C68158")
    for side in (-1, 1):
        xb = portal_x + side * half_span
        if side < 0:
            lo_x, hi_x = xb, portal_x
            z_lo, z_hi = eave_z, ridge_z
        else:
            lo_x, hi_x = portal_x, xb
            z_lo, z_hi = ridge_z, eave_z
        thick = .17
        bv = [(lo_x, wall_y, z_lo - thick), (hi_x, wall_y, z_hi - thick),
              (hi_x, eave_y, z_hi - thick), (lo_x, eave_y, z_lo - thick)]
        tv = [(lo_x, wall_y, z_lo), (hi_x, wall_y, z_hi),
              (hi_x, eave_y, z_hi), (lo_x, eave_y, z_lo)]
        faces = [tuple(reversed(range(4))), tuple(range(4, 8))]
        faces += [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
        g.mesh(bv + tv, faces, "#626661")
    g.mesh([
        (portal_x + half_span - .45, eave_y - .12, eave_z),
        (portal_x - half_span + .45, eave_y - .12, eave_z),
        (portal_x, eave_y - .12, ridge_z - .18),
    ], [(0, 1, 2)], "#D9DAD4")
    for side in (-1, 1):
        g.beam((portal_x + side * half_span, eave_y + .02, eave_z - .06),
               (portal_x, eave_y + .02, ridge_z + .04), .105, "#7A4E31", 4)
    g.beam((portal_x - half_span, eave_y + .02, eave_z - .06),
           (portal_x + half_span, eave_y + .02, eave_z - .06), .10, "#7A4E31", 4)
    g.beam((portal_x, wall_y, ridge_z - .16),
           (portal_x, eave_y, ridge_z - .16), .09, "#7A4E31", 4)
    for side in (-1, 1):
        cx = portal_x + side * (portal_half - .36)
        cy = eave_y - .52
        _block(g, cx - .22, cx + .22, cy - .22, cy + .22, 0, .20, GRANITE)
        _block(g, cx - .16, cx + .16, cy - .16, cy + .16, .20, eave_z - .06, "#E4E0D5")
    _block(g, portal_x - portal_half - .1, portal_x + portal_half + .1,
           wall_y + .05, eave_y - .25, 0, .16, GRANITE)

    g.group("三食堂 · 北立面星月斋题字与庭前小品")
    for i, char in enumerate("星月斋"):
        g.text(char, (portal_x + 4.8, half_d + .165, 6.20 - i * 1.10),
               .80, "#D5B062", pi)
    g.cyl((-half_w * .68, half_d + .40, 1.02), .15, 2.04, "#6B4C39", n=8)
    g.ell((-half_w * .68, half_d + .40, 2.72), (.62, .62, .74), "#527946", n=8, rings=4)
    for i, x in enumerate((-w * .34, -w * .20, -w * .04, w * .18, w * .38)):
        y = half_d + 2.55 + .22 * sin(i * 1.4)
        g.cyl((x, y, .07), .49, .14, "#8F9089", n=16)
        g.ell((x, y, .49), (.46, .46, .43), "#AAA9A0", n=16, rings=8)

    g.group("三食堂 · 前坪景观石")
    stone_cx, stone_cy = -8.0, half_d + 10.0
    base = [(-1.40, -.55), (-.85, -.90), (.55, -.88), (1.40, -.42),
            (1.32, .52), (.62, .90), (-.68, .86), (-1.38, .38)]
    bottom = [(stone_cx + u, stone_cy + v, 0.0) for u, v in base]
    top_ring = [(stone_cx + u * .78 + .08, stone_cy + v * .76 - .04, 1.90) for u, v in base]
    n = len(base)
    bfaces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    g.mesh(bottom + top_ring, bfaces + [tuple(range(n, 2 * n))], "#686963")


def _four(g, w, d, f, v):
    """Masonry on the northeast gate side, with a cutback towards the dorms."""
    half_w, half_d = w / 2, d / 2
    cut_x, cut_y = -w * 0.13, -d * 0.12
    top = f * 4.16
    outline = [(cut_x, -half_d), (half_w, -half_d), (half_w, half_d),
               (-half_w, half_d), (-half_w, cut_y), (cut_x, cut_y)]
    g.group("东北门侧红砖实体墙")
    g.poly(outline, 0, 0.41, PLINTH)
    g.poly(outline, 0.41, top, BRICK_RETURN)
    g.group("舍区侧凹角")
    south = _Face(g, SOUTH, w, d)
    # Close-range views of the fourth hall benefit from the same restrained
    # brick-course treatment used on the other dining façades. Keep the joints
    # between the existing doors so they never cover glazing or alter the wall.
    door_width = min(4.40, w * 0.14)
    door_u = (w * 0.05, w * 0.27)
    for a, b in ((cut_x, door_u[0] - door_width / 2),
                 (door_u[0] + door_width / 2, door_u[1] - door_width / 2),
                 (door_u[1] + door_width / 2, half_w)):
        _brick_joints(south, a, b, 0.41, top, 0.0, "#96564A")
    for u in (w * 0.05, w * 0.27):
        width = min(4.40, w * 0.14)
        _glazing(south, u - width / 2, u + width / 2,
                 0.41, 2.90, 0.025, DOOR_GLASS, divisions=2)
        if f > 1:
            _glazing(south, u - width / 2, u + width / 2,
                     4.65, 5.58, 0.025, GLASS, divisions=2)
    g.group("平屋面")
    g.poly(outline, top, top + 0.16, "#848680")
    _block(g, -half_w, half_w, half_d - 0.18, half_d,
           top + 0.16, top + 0.43, BRICK_RETURN)
    _block(g, half_w - 0.18, half_w, -half_d, half_d - 0.18,
           top + 0.16, top + 0.43, BRICK_RETURN)
    for u, y in ((-0.18, 0.19), (0.09, 0.23), (0.29, -0.12)):
        _block(g, w * (u - 0.035), w * (u + 0.035), d * (y - 0.05),
               d * (y + 0.05), top + 0.16, top + 0.40, "#797D77")
    g.group("四食堂 · 白色首层玻璃带与入口雨棚")
    _block(g, cut_x + .12, half_w - .12, -half_d - .08, -half_d + .20,
           .43, 3.12, STONE_LIGHT)
    _glazing(south, cut_x + .28, half_w - .28, .48, 3.02,
             -.14, "#3C5C63", divisions=7, trim=.08)
    _block(g, w * .02, w * .34, -half_d - .78, -half_d - .05,
           3.08, 3.35, BLACK)


def _service_hall(g, w, d, f, v):
    """Minda supermarket with brick plinth, ad windows and grey fascia."""
    half_w, half_d = w / 2, d / 2
    top = max(7.70, f * 3.85)
    south = _Face(g, SOUTH, w, d)
    east = _Face(g, EAST, w, d)
    west = _Face(g, WEST, w, d)
    north = _Face(g, NORTH, w, d)
    g.group("后勤服务大厅 · 红砖墙裙与商业体量")
    _block(g, -half_w, half_w, -half_d, half_d, 0, top, "#A85545")
    for face in (south, east, west, north):
        half_span = face.span / 2
        face.solid(-half_span, half_span, 0, 1.0, -.04, .06, "#A64F3E")
        face.solid(-half_span, half_span, 1.0, 1.08, -.04, .08, "#8E3E32")
    _block(g, -half_w, half_w, -half_d, half_d, top, top + .24, "#3E4245")

    g.group("后勤服务大厅 · 彩色玻璃橱窗与广告")
    span = w - 1.8
    bays = _centres(span, 12)
    poster_palettes = (
        ("#4D93B8", "#E9B84B", "#F2EDE0"),
        ("#6BAE63", "#E0714F", "#F5E7C6"),
        ("#E39A3E", "#4E9C95", "#F4F0E4"),
        ("#D86350", "#7DB56A", "#F3EBD6"),
        ("#5B9DC4", "#DDAE44", "#EDF1EA"),
    )
    _glazing(south, -span / 2, span / 2, 1.08, 3.92, .04,
             "#6B939C", divisions=12, trim=.09, frame="#263538")
    for i, u in enumerate(bays):
        pal = poster_palettes[i % len(poster_palettes)]
        pw = min(1.95, span / 12 * .74)
        z0, z1 = 1.24 + .12 * (i % 2), 3.66 - .10 * (i % 3)
        south.panel(u - pw / 2, u + pw / 2, z0, z1, .086, pal[2])
        south.panel(u - pw / 2 + .05, u + pw / 2 - .05, z0 + (z1 - z0) * .44, z1 - .05, .088, pal[0])
        south.panel(u - pw / 2 + .05, u - pw * .06, z0 + .16, z0 + (z1 - z0) * .46, .089, pal[1])
    for face in (east, west):
        side_span = d - 2.6
        _glazing(face, -side_span / 2, side_span / 2, 1.08, 3.60, .04,
                 "#6B939C", divisions=4, trim=.08, frame="#263538")
        for i, u in enumerate(_centres(side_span, 4)):
            pal = poster_palettes[(i + (1 if face.side == WEST else 0)) % len(poster_palettes)]
            face.panel(u - .66, u + .66, 1.25, 3.28, .086, pal[2])
            face.panel(u - .60, u + .60, 2.05, 3.20, .088, pal[0])
            face.panel(u - .60, u - .05, 1.32, 2.02, .089, pal[1])

    g.group("后勤服务大厅 · 深灰楣板与白色店名")
    for face in (south, east, west):
        half_span = face.span / 2
        face.solid(-half_span, half_span, 4.02, 5.12, -.05, .30, "#3E4245")
    face_angle = atan2(south.run[1], south.run[0])
    cn_u = -w * .14
    g.text("民大超市", south.point(cn_u, 4.57, .348), .76, "#F5F3EA", face_angle)
    g.text("Minda", south.point(cn_u + 4.0, 4.57, .348), .66, "#F5F3EA", face_angle)
    g.group("后勤服务大厅 · 上层玻璃幕墙与彩色海报贴画")
    _glazing(south, -span / 2, span / 2, 5.34, min(7.24, top - .30), .04,
             "#6E96A1", divisions=12, trim=.08, frame="#2A3B40")
    upper_top = min(7.10, top - .42)
    for i, u in enumerate(bays):
        pal = poster_palettes[(i * 2 + 1) % len(poster_palettes)]
        pw = min(2.05, span / 12 * .78)
        b0 = 5.46 + .12 * (i % 3)
        b1 = max(b0 + .8, upper_top - .10 * ((i + 1) % 3))
        south.panel(u - pw / 2, u + pw / 2, b0, b1, .092, pal[2])
        south.panel(u - pw / 2 + .06, u + pw / 2 - .06, b0 + (b1 - b0) * .38, b1 - .07, .096, pal[0])
        south.panel(u - pw / 2 + .06, u + pw * .10, b0 + .07, b0 + (b1 - b0) * .40, .098, pal[1])
    for face in (east, west, north):
        side_span = face.span - (2.4 if face is north else 2.6)
        _glazing(face, -side_span / 2, side_span / 2, 5.34, min(7.24, top - .30), .04,
                 "#6E96A1", divisions=max(3, int(side_span / 3.4)), trim=.08, frame="#2A3B40")

    g.group("后勤服务大厅 · 超市出入口绿匾与红踏步")
    ent_u = w * .22
    ent_w = min(8.6, w * .26)
    south.solid(ent_u - ent_w / 2, ent_u + ent_w / 2, .36, 3.20, .12, .18, "#2B4A4D")
    south.solid(ent_u - .05, ent_u + .05, .38, 3.18, .17, .21, "#1D3335")
    for edge_u in (ent_u - ent_w / 2, ent_u + ent_w / 2):
        south.solid(edge_u - .06, edge_u + .06, .36, 3.22, .14, .24, "#D8DCD4")
    south.solid(ent_u - ent_w / 2, ent_u + ent_w / 2, 3.22, 3.98, .04, .40, "#2F8B67")
    g.text("超市出入口", south.point(ent_u, 3.60, .435), .48, "#F2F0E4", face_angle)
    step_half = ent_w * .44
    for i in range(3):
        y1 = -half_d - i * .50
        y0 = y1 - .52
        _block(g, ent_u - step_half, ent_u + step_half, y0, y1,
               0, .36 - i * .12, "#9D4B40")


_BUILDERS = {
    "一食堂": _one,
    "二食堂": _two,
    "三食堂": _three,
    "四食堂": _four,
    "五食堂": _five,
    "六食堂": _six,
    "后勤服务大厅 · 民大超市": _service_hall,
}
NAMES = frozenset(_BUILDERS)


def build(g, name, w, d, f, v):
    """Emit named static meshes through the same geometry writer as blocks.py."""
    if name not in NAMES:
        raise ValueError(f"unknown dining hall: {name!r}")
    if not (isfinite(w) and isfinite(d) and w >= 6 and d >= 5):
        raise ValueError("dining hall dimensions must be finite and at least 6 x 5 m")
    if not isinstance(f, int) or isinstance(f, bool) or f < 1:
        raise ValueError("dining hall floors must be a positive integer")
    if not isinstance(v, int) or not 0 <= v <= 3:
        raise ValueError("dining hall variant must be an integer between 0 and 3")
    _BUILDERS[name](g, w, d, f, v)
