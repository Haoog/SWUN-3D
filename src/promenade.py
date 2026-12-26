"""Minda Road and the two north-bank buildings, in the plan.Campus frame."""
from math import ceil, cos, hypot, pi, sin, tau
from random import Random

from geo import G, circle, collection, glyph, link, make_mesh
import corridor


AXIS_Y = 122
DECK_WEST = 112.5
DECK_EAST = 562.35
DECK_Z = .052
BRIDGE_RAIL_WOOD = '#7E352A'
STONE = '#C4C0B3'
CURB = '#A8A798'
STEEL = '#515B54'
LEAVES = ('#687F42', '#7C944D', '#8A9C51', '#536F40')
BRICK = '#A15548'
BRICK_SHADOW = '#87493E'
BRICK_EDGE = '#AC6251'
FRAME = '#343D42'
GLASS = ('#425862', '#4D6370', '#506A77', '#536D77', '#3C525E')
GRANITE = '#453F3C'
GOLD = '#E3BD6A'
BRIDGE_DECK = 4.15
BRIDGE_WIDTH = 3.30
BRIDGE_TOP = 7.48
APRON_Z = .057
SOUTH_ENTRY_X = -5.0


def _wall_text(g, text, center, size, color, theta=0.0, spacing=1.12):
    """Raised vertical-plane glyphs facing outward normal (sin(theta), cos(theta))."""
    cx, cy, cz = center
    rx, ry = -cos(theta), sin(theta)
    nx, ny = sin(theta), cos(theta)
    count = len(text)
    for i, char in enumerate(text):
        verts, faces = glyph(char)
        offset = (i - (count - 1) / 2) * size * spacing
        ox, oy = cx + offset * rx, cy + offset * ry
        start = len(g.v)
        g.v.extend((ox + a * size * rx + r * size * nx,
                    oy + a * size * ry + r * size * ny,
                    cz + b * size) for a, b, r in verts)
        g.f.extend(tuple(start + k for k in face) for face in faces)
        g.c.extend([color.upper()] * len(faces))


def _office_canopy(g, entry, half_d, side=1):
    """North 16 m glass canopy or restrained south 13.2 x 3.6 m solid roof."""
    label = '北门' if side > 0 else '南入口'
    y_wall = side * half_d
    y_back = y_wall - side * .02
    if side < 0:
        # Restrained light solid flat roof, 13.2 m wide x 3.6 m projection,
        # slim R0.18 steel columns and gold lettering above the roof sightline.
        y_front = y_back - 3.6
        mid_y = (y_back + y_front) / 2
        g.group('南入口 · 玻璃门斗与雨棚玻璃')
        g.box((entry, side * (half_d - .30), 1.80), (7.64, .96, 3.60), '#334952')
        g.box((entry, side * (half_d - .24), 3.62), (7.84, .22, .12), '#D9DCD9')

        g.group('南入口 · 浅色实体平顶雨棚')
        g.box((entry, mid_y, 4.68), (13.2, 3.6, .36), '#D8D4CA')
        g.box((entry, y_front + .035, 4.68), (13.24, .07, .38), '#E3E0D7')
        g.box((entry, mid_y, 4.51), (12.9, 3.45, .04), '#C9C4B8')

        g.group('南入口 · 白钢框拉杆与银灰钢柱')
        for s in (-1, 1):
            cx, cy = entry + s * 4.9, y_front + .55
            g.cyl((cx, cy, 2.25), .18, 4.50, '#BFC6C8', n=20)
            g.cyl((cx, cy, .09), .26, .18, '#9EA6A8', n=20)
            g.box((entry + s * 6.52, mid_y, 4.50), (.12, 3.5, .14), '#D9DCD9')
        g.box((entry, y_front + .10, 4.48), (13.0, .12, .14), '#D9DCD9')
        for dx in (-4.9, 4.9):
            g.box((entry + dx, mid_y, 4.46), (.10, 3.3, .10), '#D9DCD9')

        bar_y = y_front + .30
        g.group('南入口 · 棚上金字题字')
        g.box((entry, bar_y + .02, 5.35), (4.6, .08, 1.50), '#3B454B')
        for dx in (-1.7, 1.7):
            g.box((entry + dx, bar_y + .06, 4.90), (.12, .12, .24), '#4A555C')
        g.text('行政楼', (entry, bar_y - .04, 5.62), .80, '#C9A24E', 0.0)
        return
    y_front = y_back + side * 5.5
    mid_y = (y_back + y_front) / 2

    g.group(f'{label} · 玻璃门斗与雨棚玻璃')
    if side > 0:
        g.box((entry, half_d - .48, 2.35), (7.6, 1.05, 4.4), '#334952')
    else:
        g.box((entry, side * (half_d - .30), 1.80), (7.64, .96, 3.60), '#334952')
    g.box((entry, mid_y, 5.15), (16.0, 5.5, .10), '#B7C5C8')

    g.group(f'{label} · 白钢框拉杆与银灰钢柱')
    if side > 0:
        for dx in (-2.4, -1.2, 0.0, 1.2, 2.4):
            g.box((entry + dx, half_d + .06, 2.35), (.08, .05, 4.2), '#D9DCD9')
        g.box((entry, half_d + .06, 4.48), (7.7, .06, .10), '#D9DCD9')
        g.box((entry, y_back + .06, 5.10), (16.0, .12, .18), '#D9DCD9')
    else:
        door_front = side * (half_d - .30) + side * .48
        mullion_y = door_front + side * .02
        for dx in (-3.0, -1.5, 0.0, 1.5, 3.0):
            g.box((entry + dx, mullion_y, 1.80), (.075, .06, 3.58), '#D9DCD9')
        for z in (.08, 3.55):
            g.box((entry, mullion_y, z), (7.7, .06, .08), '#D9DCD9')
        g.box((entry, side * (half_d - .25), 3.63), (7.8, .30, .12), '#D9DCD9')
        g.box((entry, side * (half_d - .10), 5.10), (16.0, .26, .18), '#D9DCD9')
    g.box((entry, y_front - side * .06, 5.10), (16.2, .16, .18), '#D9DCD9')
    for s in (-1, 1):
        g.box((entry + s * 7.95, mid_y, 5.10), (.14, 5.5, .18), '#D9DCD9')
    for i in range(9):
        x = entry - 7.2 + i * 1.8
        g.box((x, mid_y, 5.06), (.09, 5.5, .08), '#D9DCD9')
    for dx in (-6.2, -2.1, 2.1, 6.2):
        rod_y = y_back if side > 0 else side * (half_d - .12)
        g.beam((entry + dx, rod_y, 6.95),
               (entry + dx, y_front - side * .25, 5.22), .035, '#D9DCD9', n=8)
        plate_y = half_d + .02 if side > 0 else rod_y
        g.box((entry + dx, plate_y, 6.95), (.26, .08 if side > 0 else .10, .26), '#D9DCD9')
    for s in (-1, 1):
        cx, cy = entry + s * 6.6, y_front - side * .70
        g.cyl((cx, cy, 2.55), .32, 5.10, '#BFC6C8', n=20)
        g.cyl((cx, cy, .12), .42, .24, '#9EA6A8', n=20)
    if side > 0:
        bar_y = y_front - side * .55
        g.box((entry, bar_y, 5.25), (5.4, .08, .10), '#D9DCD9')
        for dx in (-1.1, 0.0, 1.1):
            g.box((entry + dx, bar_y, 5.34), (.06, .06, .28), '#D9DCD9')
        g.group('行政楼 · 棚上金字题字')
        _wall_text(g, '行政楼', (entry, bar_y, 5.66), .85, '#C9A24E', theta=0.0)
    else:
        # Raised clear of the front fascia sightline from the y=151 720° anchor.
        bar_y = y_front - side * .30
        g.group('南入口 · 棚上金字题字')
        g.box((entry, bar_y - side * .045, 5.70), (4.4, .05, 1.04), '#3B454B')
        g.text('行政楼', (entry, bar_y, 5.78), .86, '#C9A24E', 0.0)


def _sheet_y(g, x, y, z, w, h, side, color):
    """A thin panel on the window plane. The masonry provides the reveal."""
    vertices = [(x + sx * w / 2, y, z + sz * h / 2)
                for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g.mesh(vertices, [(3, 2, 1, 0) if side > 0 else (0, 1, 2, 3)], color)


def _window(g, x, y, z, width, height, side, tone, vents=False):
    """A recessed assembly, seated behind the edges of the masonry opening."""
    _sheet_y(g, x, y, z, width, height, side, FRAME)
    pane_bottom, pane_top = z - height / 2 + .12, z + height / 2 - .09
    bar = .068
    for i in range(3):
        pane = (width - .22) / 3
        xx = x + (i - 1) * pane
        pane_z0 = pane_bottom + (.44 if vents and i != 1 else 0)
        _sheet_y(g, xx, y + side * .038, (pane_z0 + pane_top) / 2,
                 pane - bar, pane_top - pane_z0, side, GLASS[(tone + (i == 1)) % len(GLASS)])
        if vents and i != 1:
            _sheet_y(g, xx, y + side * .039, pane_bottom + .20,
                     pane - bar, .40, side, '#595A55')
            for j in range(4):
                _sheet_y(g, xx, y + side * .058, pane_bottom + .073 + .087 * j,
                         pane - .13, .031, side, '#858580')
    _sheet_y(g, x, y + side * .067, pane_top - .30, width - .20, .056, side, '#526064')


def _office_face(g, x0, x1, half_d, f, v, side):
    north = side > 0
    story = 3.65
    h = f * story
    z_base = .13
    pitch = (x1 - x0) / 11
    portal = (x0 + pitch * 8.06, x0 + pitch * 9.94)
    plane, back = side * (half_d - .12), side * (half_d - .84)

    def masonry(a, b, bottom, top, color=BRICK):
        g.box(((a + b) / 2, (plane + back) / 2, (bottom + top) / 2),
              (b - a, abs(plane - back), top - bottom), color)

    g.group('北立面 · 红砖深窗' if north else '南立面 · 红砖大窗格')
    for i in range(11):
        x = x0 + (i + .5) * pitch
        a, b = x - pitch / 2, x + pitch / 2
        width = pitch * (.73 if north else .77)
        for row in range(f):
            low = max(z_base, row * story)
            high = (row + 1) * story
            if not north and row == 0:
                portal_l, portal_r = SOUTH_ENTRY_X - 3.8, SOUTH_ENTRY_X + 3.8
                if b > portal_l and a < portal_r:
                    if a < portal_l:
                        masonry(a, portal_l, low, high, BRICK_SHADOW)
                    if portal_r < b:
                        masonry(portal_r, b, low, high, BRICK_SHADOW)
                    continue
            if north and i in (8, 9) and row < 2:
                if i == 8:
                    masonry(a, portal[0], low, high, BRICK_SHADOW)
                else:
                    masonry(portal[1], b, low, high, BRICK_SHADOW)
                continue
            sill, head = (low + .66, high - .64) if north else (low + .65, high - .46)
            if row == 0:
                sill, head = 1.03 if north else .80, high - .35
            if not north and row == f - 1:
                # The top storey is one ribbon with a slimmer central transom.
                sill, head, width = low + .76, high - .89, pitch
            wl, wr = x - width / 2, x + width / 2
            masonry(a, b, low, sill)
            masonry(a, b, head, high, BRICK_EDGE if row == f - 1 else BRICK)
            if width < pitch:
                masonry(a, wl, sill, head, BRICK_EDGE)
                masonry(wr, b, sill, head, BRICK_EDGE)
            sash_y = side * (half_d - (.69 if north else .47))
            _window(g, x, sash_y, (sill + head) / 2, width, head - sill, side,
                    (v + row // 3 + i // 4) % len(GLASS), vents=north and row < f - 1)
            g.box((x, plane - side * .09, sill + .035),
                  (width + (.13 if width < pitch else 0), .28, .095), '#C4B4A3')
            if width < pitch:
                # Pale stone at the back of each cheek leaves the outside brick piers readable.
                trim = '#AC9A89' if north else '#BBA793'
                for xx in (wl + .026, wr - .026):
                    g.box((xx, sash_y + side * .067, (sill + head) / 2),
                          (.052, .22, head - sill), trim)

    if north:
        g.group('北门 · 挑空玻璃、黑石柱与金字雨篷')
        a, b = portal
        entry, width = (a + b) / 2, b - a
        face = half_d - 1.00
        g.box((entry, face - .09, 3.66), (width, .17, 7.06), '#282F34')
        for i in range(6):
            bay = width / 6
            x = a + (i + .5) * bay
            g.box((x, face, 1.56), (bay - .105, .09, 2.84), GLASS[(i // 2) % 3])
            g.box((x, face, 5.04), (bay - .105, .09, 3.69), GLASS[2 + i % 2])
            if i in (1, 2, 3, 4):
                for dx in (-.092, .092):
                    g.box((x + dx, face + .086, 1.21), (.049, .055, .38), '#ABA9A0')
        for z in (3.03, 3.27, 6.92):
            g.box((entry, face + .046, z), (width, .13, .102), FRAME)
        g.box((entry, half_d - .46, .087), (width, 1.47, .172), '#8E8880')

        _office_canopy(g, entry, half_d, side=1)
    else:
        _office_canopy(g, SOUTH_ENTRY_X, half_d, side=-1)


def _office_east(g, half_w, half_d, wrap, h, f):
    """East end has a recessed curtain wall in the brick frame and a bridge door."""
    story = 3.65
    wall_x = half_w - .04
    back = half_w - wrap
    a, b = -half_d * .46, half_d * .36
    shoulder_top = h - 1.84
    y_bridge = _bridge_axis(0, 2 * half_d)
    inner, outer = y_bridge - BRIDGE_WIDTH / 2, y_bridge + BRIDGE_WIDTH / 2
    g.group('东端 · 红砖框与玻璃幕墙')
    for y0, y1, bottom, top in (
        (-half_d, a, 0, h + .29), (b, inner, 0, shoulder_top),
        (outer, half_d, 0, shoulder_top), (inner, outer, 0, BRIDGE_DECK),
        (inner, outer, BRIDGE_TOP - .06, shoulder_top),
    ):
        edge = wall_x if y0 < b else wall_x - .17
        g.box(((back + edge) / 2, (y0 + y1) / 2, (bottom + top) / 2),
              (edge - back, y1 - y0, top - bottom), BRICK)
    g.box(((back + wall_x - .17) / 2, (b + half_d) / 2, shoulder_top + .055),
          (wall_x - .17 - back, half_d - b, .16), '#BDAB9B')
    g.box((wall_x - .32, (b + half_d) / 2, shoulder_top + .17),
          (.25, half_d - b, .33), BRICK_EDGE)
    g.box((back - .085, (b + half_d - .11) / 2, (shoulder_top + h) / 2),
          (.21, half_d - b - .11, h - shoulder_top), BRICK_SHADOW)
    g.box((wall_x - .53, y_bridge, (BRIDGE_DECK + BRIDGE_TOP) / 2),
          (.1, BRIDGE_WIDTH - .20, BRIDGE_TOP - BRIDGE_DECK - .09), GLASS[0])
    g.box(((back + wall_x) / 2, (a + b) / 2, h - .31),
          (wall_x - back, b - a, 1.20), BRICK_EDGE)
    g.box(((back + wall_x) / 2, (a + b) / 2, .31),
          (wall_x - back, b - a, .62), GRANITE)

    px = half_w - .67
    g.box((px - .08, (a + b) / 2, h / 2), (.14, b - a, h - 1.28), '#2E3940')
    pane_w = (b - a) / 4
    for row in range(f):
        z0, z1 = max(.64, row * story + .15), min(h - .92, (row + 1) * story - .15)
        for i in range(4):
            y = a + (i + .5) * pane_w
            g.box((px, y, (z0 + z1) / 2), (.11, pane_w - .095, z1 - z0),
                  GLASS[(row // 3 + i // 2) % len(GLASS)])
            if (row, i) in ((2, 1), (4, 2), (6, 1), (7, 3), (8, 0)):
                # Top-hinged outward-opening sashes project a real oblique silhouette.
                low, high = z0 + .36, z0 + 1.52
                ya, yb = y - .39 * pane_w, y + .39 * pane_w
                xb, xt = px + .37, px + .079
                g.mesh([(xb, ya, low), (xb, yb, low), (xt, yb, high), (xt, ya, high)],
                       [(0, 1, 2, 3)], '#638090')
                g.box((xb, y, low), (.079, yb - ya, .077), FRAME)
                for yy in (ya, yb):
                    g.beam((xb, yy, low), (xt, yy, high), .031, FRAME, 4)
        if row:
            g.box((px + .082, (a + b) / 2, row * story), (.16, b - a, .31), '#4B5559')
    for i in range(5):
        g.box((px + .096, a + i * pane_w, (h - .27) / 2),
              (.15, .092, h - 1.52), FRAME)
    for y in (a, b):
        g.box((wall_x - .31, y, h / 2), (.54, .22, h - .70), BRICK_SHADOW)
    return b


def _parapet(g, outline, z):
    # The roof turns inward above the lower east shoulder. Miter the returns.
    normals = []
    for (x, y), (xx, yy) in zip(outline, outline[1:] + outline[:1]):
        length = hypot(xx - x, yy - y)
        normals.append(((yy - y) / length, (x - xx) / length))
    n = len(outline)
    rings = []
    for setback, height in ((.16, 0), (.16, .43), (.185, .43), (.185, .495),
                            (-.185, .495), (-.185, .43), (-.16, .43), (-.16, 0)):
        rings.append([(x + setback * (normals[i - 1][0] + normals[i][0]),
                       y + setback * (normals[i - 1][1] + normals[i][1]), z + height)
                      for i, (x, y) in enumerate(outline)])
    for row in range(len(rings)):
        g.mesh(rings[row] + rings[(row + 1) % len(rings)],
               [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
               '#C9B8A7' if 1 <= row < 6 else BRICK_EDGE)


def office(g, w, d, f, v):
    """North administration building, with local +X east and +Y north."""
    half_w, half_d = w / 2, d / 2
    h = f * 3.65
    wrap = w * .082
    x0, x1 = -half_w + .48, half_w - wrap
    g.group('红砖楼体与石基')
    g.box(((x0 + x1) / 2, -.45, h / 2), (x1 - x0, d - 2.62, h), BRICK_SHADOW)
    g.box(((x0 + x1) / 2, 0, .22), (x1 - x0, d - .31, .44), GRANITE)
    g.box((-half_w + .24, 0, h / 2), (.48, d - .24, h), BRICK)
    for row in range(f):
        for side in (-1, 1):
            g.box((-half_w + .012, side * d * .223, row * 3.65 + 1.95),
                  (.044, d * .118, 1.89), GLASS[(row // 3 + v) % len(GLASS)])
    for side in (-1, 1):
        _office_face(g, x0, x1, half_d, f, v, side)
    east_north = _office_east(g, half_w, half_d, wrap, h, f)
    _office_west_glass_tower(g, half_d, h)

    g.group('行政楼屋面与压顶')
    south, north, west, east = -half_d + .20, half_d - .20, -half_w + .21, half_w - .21
    outline = [(west, south), (east, south), (east, east_north), (x1, east_north),
               (x1, north), (west, north)]
    g.poly(outline, h - .08, h + .13, '#B3AA9E')
    _parapet(g, outline, h + .102)
    g.box((-w * .27, .64, h + .62), (w * .113, d * .29, .99), '#B2A59B')


def _office_west_glass_tower(g, half_d, h):
    """Dark vertical curtain-wall tower west of the south entry plus glass link."""
    g.group('西侧深色玻璃竖塔与玻璃连廊')
    cx, tw = -12.4, 6.2
    x0, x1 = cx - tw / 2, cx + tw / 2
    y_front, y_back = -half_d - 1.32, -half_d - .16
    y_mid = (y_front + y_back) / 2
    g.box((cx, y_mid, h / 2), (tw, y_back - y_front, h), '#222D35')
    g.box((cx, y_mid, .34), (tw + .16, y_back - y_front + .12, .68), '#3C3E40')
    pane_w = (tw - .56) / 3
    for row in range(int(h / 3.65)):
        z0 = max(.70, row * 3.65 + .34)
        z1 = min(h - .38, (row + 1) * 3.65 - .28)
        if z1 <= z0:
            continue
        for i in range(3):
            px = x0 + .28 + (i + .5) * pane_w
            tone = ('#1F2D37', '#253844', '#1B2831')[(row + i) % 3]
            g.box((px, y_front - .02, (z0 + z1) / 2),
                  (pane_w - .075, .05, z1 - z0), tone)
        if row:
            g.box((cx, y_front - .035, row * 3.65), (tw - .12, .06, .16), '#3A464E')
    for i in range(4):
        px = x0 + .24 + i * pane_w
        g.box((px, y_front - .045, h / 2), (.085, .08, h - .9), '#3E4B53')
    for side_x in (x0 - .06, x1 + .06):
        g.box((side_x, y_mid - .04, h / 2), (.20, y_back - y_front + .06, h), '#2B373F')
    for row in range(1, int(h / 3.65)):
        for k in range(2):
            z0, z1 = row * 3.65 + .4, min(h - .4, (row + 1) * 3.65 - .3)
            g.box((x0 - .175, y_front + .28 + k * .42, (z0 + z1) / 2),
                  (.04, .34, z1 - z0), '#314754')

    gx0, gx1 = -22.8, x0 - .04
    gc = (gx0 + gx1) / 2
    gy_front, gy_back = -half_d - 1.18, -half_d - .22
    gy_mid = (gy_front + gy_back) / 2
    g.box((gc, gy_mid, 4.70), (gx1 - gx0, gy_back - gy_front, .16), '#D5D1C6')
    g.box((gc, gy_mid, 8.18), (gx1 - gx0, gy_back - gy_front + .08, .18), '#DDD9CF')
    bays = 6
    bw = (gx1 - gx0) / bays
    for i in range(bays):
        bx = gx0 + (i + .5) * bw
        g.box((bx, gy_front, 6.44), (bw - .075, .05, 3.26),
              ('#506E79', '#5B7A85', '#4B6873')[i % 3])
        g.box((bx, gy_back, 6.44), (bw - .075, .05, 3.26), '#587680')
    for i in range(bays + 1):
        bx = gx0 + i * bw
        g.box((bx, gy_front - .03, 6.44), (.075, .08, 3.34), '#C7C4BA')
    for zz in (4.84, 8.06):
        g.box((gc, gy_front - .03, zz), (gx1 - gx0, .09, .10), '#C7C4BA')
    for px in (gx0 + .45, gc, gx1 - .45):
        py = gy_front + .16
        g.cyl((px, py, 2.32), .13, 4.64, '#D6D8D4', n=14)


def _arc(g, point, a, b, z0, z1, color, inset=0):
    if b - a < 1e-7 or z1 - z0 < 1e-7:
        return
    n = max(1, ceil((b - a) / .065))
    xy = [point(a + (b - a) * i / n, inset) for i in range(n + 1)]
    g.mesh([(*p, z) for z in (z0, z1) for p in xy],
           [(i, i + 1, n + i + 2, n + i + 1) for i in range(n)], color)


def _hall_round(g, point, theta, z, radius, speed, v):
    """Masonry square around an actual recessed, white-trimmed porthole."""
    rim = radius + .15
    width = rim / speed
    points = circle(24)
    for j, p in enumerate(points):
        corners = []
        glass = []
        for x, y in (p, points[(j + 1) % len(points)]):
            k = 1 / max(abs(x), abs(y))
            for r, inset in ((rim * k, 0), (rim, -.036), (radius, -.027), (radius, .20)):
                angle = theta + r * x / speed
                corners.append((*point(angle, inset), z + r * y))
            glass.append(corners[-1])
        for k, color in enumerate((BRICK, '#DDDBCF', '#BCB8AC')):
            g.mesh(corners, [(k, k + 4, k + 5, k + 1)], color)
        g.mesh([(*point(theta, .201), z), *glass], [(0, 1, 2)], GLASS[v % len(GLASS)])
    return width, rim


def _hall_slots(g, point, a, b, bottom, top, v):
    _arc(g, point, a, b, bottom, top, GLASS[v % len(GLASS)], .24)
    for theta, direction in ((a, 1), (b, -1)):
        p, q = point(theta, 0), point(theta, .24)
        vertices = [(*p, bottom), (*q, bottom), (*q, top), (*p, top)]
        g.mesh(vertices, [(0, 1, 2, 3) if direction == 1 else (3, 2, 1, 0)], BRICK_SHADOW)
    for z, direction in ((bottom, 1), (top, -1)):
        vertices = [(*point(theta, inset), z) for inset in (0, .24) for theta in (a, b)]
        g.mesh(vertices, [(0, 1, 3, 2) if direction == 1 else (2, 3, 1, 0)], BRICK_SHADOW)


def _hall_roof(g, point, start, h):
    angles = [start + (tau - 2 * start) * i / 92 for i in range(93)]
    profile = ((.045, h - .39), (-.19, h - .30), (-.19, h + .026),
               (-.12, h + .10), (.12, h + .10), (.26, h - .035))
    contours = [[point(a, inset) for a in angles] for inset, _ in profile]
    n = len(angles)
    vertices = [(*xy, z) for contour, (_, z) in zip(contours, profile) for xy in contour]
    for j in range(len(profile) - 1):
        g.mesh(vertices[j * n:(j + 2) * n],
               [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
               '#B1AB9F' if j == 0 else '#D5D1C4')
    g.poly(contours[-1], h - .035, h - .035, '#BBB8AC')


RIBBON_GLASS = '#364A54'
RIBBON_FRAME = '#DDD8CC'


def _hall_ribbon(g, point, a, b, bottom, top, speed):
    """Curved white-framed horizontal ribbon window on the arc wall."""
    _arc(g, point, a, b, bottom, top, RIBBON_GLASS, .24)
    for theta, direction in ((a, 1), (b, -1)):
        p, q = point(theta, .212), point(theta, .24)
        vertices = [(*p, bottom), (*q, bottom), (*q, top), (*p, top)]
        g.mesh(vertices, [(0, 1, 2, 3) if direction == 1 else (3, 2, 1, 0)], RIBBON_FRAME)
    _arc(g, point, a, b, bottom, bottom + .10, RIBBON_FRAME, .212)
    _arc(g, point, a, b, top - .10, top, RIBBON_FRAME, .212)
    mid = (bottom + top) * .5
    _arc(g, point, a, b, mid - .0275, mid + .0275, RIBBON_FRAME, .218)
    panes = max(2, round((b - a) * speed / 1.30))
    half_da = .04 / speed
    for i in range(1, panes):
        am = a + (b - a) * i / panes
        _arc(g, point, am - half_da, am + half_da, bottom, top, RIBBON_FRAME, .222)


def _hall_ribbon_flat(g, x_center, y, length, bottom, top, side):
    """Surface-mounted flat ribbon window on a straight annex wall."""
    height = top - bottom
    z_mid = (bottom + top) * .5
    _sheet_y(g, x_center, y + side * .025, z_mid, length, height, side, RIBBON_GLASS)
    _sheet_y(g, x_center, y + side * .048, bottom + .05, length, .10, side, RIBBON_FRAME)
    _sheet_y(g, x_center, y + side * .048, top - .05, length, .10, side, RIBBON_FRAME)
    for end in (-1, 1):
        xx = x_center + end * (length / 2 - .04)
        _sheet_y(g, xx, y + side * .048, z_mid, .08, height, side, RIBBON_FRAME)
    _sheet_y(g, x_center, y + side * .038, z_mid, length - .16, .055, side, RIBBON_FRAME)
    for i in (1, 2, 3):
        xx = x_center - length / 2 + length * i / 4
        _sheet_y(g, xx, y + side * .042, z_mid, .07, height, side, RIBBON_FRAME)


def _hall_entry(g, x, y, h, v):
    """East chord with a stone stair and returning metal guardrail."""
    step = .155
    landing = APRON_Z + 6 * step
    g.group('东门 · 六级石阶与弧形金属栏杆')
    for i in range(6):
        z0 = APRON_Z + i * step
        z1 = z0 + step
        end = x + 2.96 - .345 * i
        width = 2 * y + .98 - .082 * i
        g.box(((x - .03 + end) / 2, 0, (z0 + z1) / 2),
              (end - x + .03, width, step), '#A39F95')
        g.box((end - .049, 0, z1 - .021), (.114, width + .043, .052), '#C4BEB0')
    for side in (-1, 1):
        rail = []
        for j in range(13):
            t = j / 12
            # The straight run blends into a curled, splayed bottom terminal.
            xx = x + .28 + 2.64 * t
            yy = side * (y - .145 + .56 * t ** 3)
            zz = landing - .90 * max(0, t - .21) + .92
            rail.append((xx, yy, zz))
        for a, b in zip(rail, rail[1:]):
            g.beam(a, b, .043, '#C9CECE', 7)
            g.beam((a[0], a[1], a[2] - .35), (b[0], b[1], b[2] - .35),
                   .021, '#C9CECE', 6)
        for j in (0, 3, 6, 9, 12):
            xx, yy, zz = rail[j]
            riser = min(5, max(0, int((x + 2.96 - xx) / .345)))
            g.beam((xx, yy, APRON_Z + step * (riser + 1)), (xx, yy, zz),
                   .036, '#C9CECE', 7)

    rx0, rx1 = x + .25, x + 2.35
    ry0, ry1 = y + .42, y + 9.3
    zb = APRON_Z - .06
    top_pts = [(rx0, ry0, landing), (rx1, ry0, landing),
               (rx1, ry1, APRON_Z), (rx0, ry1, APRON_Z)]
    bot_pts = [(px, py, zb) for px, py, _ in top_pts]
    g.group('东门 · 无障碍坡道与浅灰扶手')
    g.mesh(bot_pts + top_pts,
           [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], '#BEB9AE')
    for xx in (rx0, rx1):
        for lift, thick in ((.90, .042), (.50, .026)):
            g.beam((xx, ry0, landing + lift), (xx, ry1, APRON_Z + lift),
                   thick, '#C9CECE', 8)
        for k in range(7):
            t = k / 6
            yy = ry0 + (ry1 - ry0) * t
            zz = landing + (APRON_Z - landing) * t
            g.beam((xx, yy, zz - .03), (xx, yy, zz + .90), .028, '#C9CECE', 7)

    g.group('东门 · 暗色门厅与博知堂金字')
    width = 2 * y - 1.24
    door_top = 3.47
    ceiling = 4.40
    g.box((x - .48, 0, landing / 2), (.98, 2 * y, landing), GRANITE)
    for side in (-1, 1):
        g.box((x - .31, side * (width / 2 + .31), (ceiling + landing) / 2),
              (.62, .62, ceiling - landing), BRICK)
    g.box((x - .21, 0, (h - .38 + ceiling) / 2),
          (.42, 2 * y, h - .38 - ceiling), BRICK)
    g.box((x - .41, 0, (door_top + landing) / 2),
          (.12, width, door_top - landing), '#323434')
    for i in range(4):
        bay = width / 4
        yy = (i - 1.5) * bay
        g.box((x - .328, yy, (door_top + landing) / 2), (.056, bay - .083, door_top - landing - .14),
              GLASS[(v + i // 2 + 3) % len(GLASS)])
        g.box((x - .285, yy + .15, 1.88), (.065, .042, .37), '#A39E89')
    g.box((x + .034, 0, (door_top + ceiling) / 2), (.23, width + .89, ceiling - door_top), '#30312F')
    g.group('博知堂 · 金字题字')
    for i, char in enumerate('博知堂'):
        g.text(char, (x + .162, (i - 1) * .81, 3.98), .74, GOLD, pi / 2)


def _hall_annex(g, w, d, h, v):
    # The lower west volume seats the bridge, leaving the circular roof legible.
    left, join = -w / 2, -w * .175
    a, b = -d * .260, d * .482
    wing_h = h * .807
    g.group('博知堂西附楼 · 低楼与二层桥口')
    g.box(((left + join) / 2, (a + b) / 2, wing_h / 2),
          (join - left, b - a - .84, wing_h), BRICK)
    g.box(((left + join) / 2, (a + b) / 2, wing_h + .026),
          (join - left + .06, b - a + .02, .24), '#ABA79C')
    g.box(((left + join) / 2, (a + b) / 2, .37),
          (join - left, b - a - .16, .74), '#89776A')

    def wall(x0, x1, y, side, z0, z1):
        g.box(((x0 + x1) / 2, y - side * .207, (z0 + z1) / 2),
              (x1 - x0, .427, z1 - z0), BRICK)

    for side in (-1, 1):
        y = a if side < 0 else b
        wall(left, join, y, side, .0, wing_h)
        for xc in (left + 2.9, join - 2.9):
            for bottom, top in ((1.35, 3.15), (4.45, 6.25)):
                _hall_ribbon_flat(g, xc, y + side * .0065, 4.5, bottom, top, side)
    # Shadowed flush doorway sealing the exterior model at the bridge threshold.
    g.box((left + .019, d * .395, (BRIDGE_DECK + BRIDGE_TOP) / 2),
          (.066, BRIDGE_WIDTH + .015, BRIDGE_TOP - BRIDGE_DECK), FRAME)
    g.box((left - .027, d * .395, (BRIDGE_DECK + BRIDGE_TOP) / 2 + .04),
          (.034, BRIDGE_WIDTH - .20, BRIDGE_TOP - BRIDGE_DECK - .26), GLASS[0])


def hall(g, w, d, f, v):
    """Bozhitang: a curved red-brick hall with a clipped east entrance and west wing."""
    h = f * 3.28
    cx, rx, ry = w * .068, w * .421, d * .494
    start = .315

    def point(a, inset=0):
        return (cx + (rx - inset) * cos(a), (ry - inset) * sin(a))

    angles = [start + (tau - 2 * start) * i / 92 for i in range(93)]
    g.group('博知堂 · 弧形红砖墙与石基')
    g.poly([point(a, .005) for a in angles], -.011, .63, '#928479')
    g.poly([point(a, .34) for a in angles], .50, h - .35, BRICK_SHADOW)
    openings = []
    for a, bottom, top, tall in (
            (.46, 1.37, h - .82, True), (.67, 1.28, h - .98, True),
            (tau - .67, 1.28, h - .98, True), (tau - .46, 1.37, h - .82, True)):
        width = .033 if tall else .028
        openings.append((a - width, a + width, [(bottom, top, 'slot', None)]))
    for theta in (1.08, 1.66, 2.24, 2.82, 3.40, 3.98, 4.56, 5.14):
        speed = hypot(rx * sin(theta), ry * cos(theta))
        half_a = 2.7 / speed
        bands = [(low, high, 'ribbon', speed) for low, high in ((1.35, 3.15), (4.55, 6.35))]
        openings.append((theta - half_a, theta + half_a, bands))
    openings.sort(key=lambda item: item[0])
    end = start
    for a, b, items in openings:
        assert a > end + 1e-6, f'hall opening overlap: {a} <= {end}'
        _arc(g, point, end, a, .62, h - .35, BRICK)
        cur_z = .62
        for low, high, style, speed in sorted(items, key=lambda it: it[0]):
            _arc(g, point, a, b, cur_z, low, BRICK)
            g.group('博知堂 · 弧形红砖墙与石基')
            if style == 'slot':
                _hall_slots(g, point, a, b, low, high, v)
            else:
                g.group('博知堂 · 横向成组白框玻璃带窗')
                _hall_ribbon(g, point, a, b, low, high, speed)
            cur_z = high
        g.group('博知堂 · 弧形红砖墙与石基')
        _arc(g, point, a, b, cur_z, h - .35, BRICK)
        end = b
    assert end < tau - start
    _arc(g, point, end, tau - start, .62, h - .35, BRICK)
    _arc(g, point, start, tau - start, .63, .74, '#B58672', -.036)
    g.group('博知堂 · 弧形挑檐与浅色屋面')
    _hall_roof(g, point, start, h)
    _hall_annex(g, w, d, h, v)
    _hall_entry(g, *point(start), h, v)


def _bridge_axis(y, depth):
    return y + depth * .26


def _north_bridge(g, office_plot, hall_plot):
    ox, oy, ow, od = office_plot
    hx, _, hw, _ = hall_plot
    left, right = ox + ow / 2 - .16, hx - hw / 2 + .13
    y = _bridge_axis(oy, od)
    length, middle = right - left, (left + right) / 2
    half = BRIDGE_WIDTH / 2
    g.group('黑框玻璃与梁板')
    g.box((middle, y, BRIDGE_DECK - .23), (length, BRIDGE_WIDTH, .46), '#454645')
    g.box((middle, y, BRIDGE_TOP - .14), (length, BRIDGE_WIDTH + .17, .28), '#545758')
    g.box((middle, y, BRIDGE_TOP - .016), (length - .10, BRIDGE_WIDTH - .08, .051), '#99988E')
    count = max(1, round(length / 2.38))
    bay = length / count
    for side in (-1, 1):
        yy = y + side * (half - .085)
        for i in range(count):
            x = left + (i + .5) * bay
            g.box((x, yy, BRIDGE_DECK + 1.81), (bay - .12, .075, 2.35),
                  GLASS[(i // 2 + 1 + (side > 0)) % len(GLASS)])
            g.box((x, yy, BRIDGE_DECK + .326), (bay - .12, .089, .54), '#566166')
        for i in range(count + 1):
            g.box((left + i * bay, yy, BRIDGE_DECK + 1.51),
                  (.127, .17, 3.04), '#323638')
        for z in (BRIDGE_DECK + .04, BRIDGE_DECK + .63, BRIDGE_TOP - .24):
            g.box((middle, yy, z), (length, .145, .112), FRAME)

    g.group('桥下黑石柱')
    for x in (left + 2.36, right - 2.36):
        for side in (-1, 1):
            g.box((x, y + side * 1.245, (BRIDGE_DECK - .44) / 2),
                  (.47, .48, BRIDGE_DECK - .44), '#373636')


def _apron(g, x0, x1, y0, y1, module, stone):
    width, depth = x1 - x0, y1 - y0
    nx, ny = max(1, round(width / module[0])), max(1, round(depth / module[1]))
    dx, dy = width / nx, depth / ny
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, .025), (width, depth, .058), '#A7A49D')
    for j in range(ny):
        a, b = y0 + j * dy + .009, y0 + (j + 1) * dy - .009
        offset = .5 * dx if j % 2 and nx > 1 else 0
        edges = [x0, *(x0 + i * dx - offset for i in range(1, nx)), x1]
        for i, (left, right) in enumerate(zip(edges, edges[1:])):
            l, r = left + .010, right - .010
            g.poly([(l, a), (r, a), (r, b), (l, b)], APRON_Z, APRON_Z,
                   stone[(i * 5 + j * 7 + i // 4) % len(stone)])


def _north_frontages(c, g):
    plots = {name: (x, y, w, d) for name, x, y, w, d in c.rectangles}
    office_plot = plots.get('北区行政楼')
    hall_plot = plots.get('北区学术报告厅')
    if office_plot is None or hall_plot is None:
        return
    bridge = G(g.coll, '北区两楼连廊')
    _north_bridge(bridge, office_plot, hall_plot)
    bridge.finish()
    ox, oy, ow, od = office_plot
    hx, hy, hw, hd = hall_plot
    g.group('两楼前庭 · 浅灰石板铺装与素色收边')
    palette = ('#B9B6AE', '#C8C4B9', '#C1BDB2', '#C4C0B7', '#BCB8AF')
    for x0, x1, y0, y1, module in (
        (ox + ow * .105, ox + ow * .498, oy + od * .48, oy + od * .923, (1.54, 1.14)),
        (ox - ow * .495, ox + ow * .495, oy - od * .744, oy - od * .48, (1.72, 1.12)),
        (hx - hw * .49, hx + hw * .492, hy - hd * .593, hy - hd * .475, (1.49, .98)),
        (hx + hw * .458, hx + hw * .593, hy - hd * .234, hy + hd * .228, (1.08, 1.20)),
    ):
        _apron(g, x0, x1, y0, y1, module, palette)
        c.reserve((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)

    g.group('连廊下横路 · 灰色面层')
    cx = ox + ow / 2 + (hx - hw / 2 - ox - ow / 2) * .57
    y0, y1 = max(157.5, hy - hd * .55), oy + od * .62
    _apron(g, cx - 3.89, cx + 3.89, y0, y1, (2.7, 2.1),
           ('#A2A09B', '#A9A7A0', '#AAA8A2'))
    c.reserve(cx, (y0 + y1) / 2, 8.7, y1 - y0)


def _paving_bay(length, phase):
    g = G()
    bands = (108.72, 111.8, 114.9, 115.12, 117.42, 119.72, 122, 124.28,
             126.58, 128.88, 129.10, 132.2, 135.28)
    tones = ('#CEC9BE', '#C9C5BA', '#C5C1B6', '#CBC7BC', '#D0CCC2')
    for j, (y0, y1) in enumerate(zip(bands, bands[1:])):
        first_joint = (j % 2) * 1.5
        joints = [0] + [t for i in range(5) if .22 < (t := first_joint + 3*i) < length - .22]
        joints.append(length)
        band = y1 - y0 < .3
        for i, (x0, x1) in enumerate(zip(joints, joints[1:])):
            left, right = x0 + .011, x1 - .011
            bottom, top = y0 + .013, y1 - .013
            color = '#A7A79E' if band else tones[(phase + i * 2 + j * 3) % len(tones)]
            g.poly([(left, bottom), (right, bottom), (right, top), (left, top)],
                   DECK_Z, DECK_Z, color)
    return make_mesh(f'民大路 · 石板铺装 {phase}', g.v, g.f, g.c)


def _paving(c, g, coll):
    g.group('平层步行轴 · 浅灰石铺装')
    # Crossings connect into the original two campus banks and the west loop.
    crossings = tuple(x for x in (103, 156, 203, 248, 304, 343, 396, 423, 465, 499, 541, 548)
                      if DECK_WEST + 4 <= x <= DECK_EAST - 4)
    for x in crossings:
        width = 6.4 if x >= 396 else 4.5
        y0, y1 = (101.4, 145.4) if x >= 396 else (111.5, 140.1)
        y0, y1 = max(109.8, y0), min(134.2, y1)
        g.box((x, (y0 + y1) / 2, .021), (width, y1 - y0, .059), '#C6C3B8')
        for y in (y0 + .31, y1 - .31):
            g.box((x, y, .052), (width -.16, .32, .012), '#B1A89A')
        # The southern road already ties into the plaza at Y=114 west of 396.
        c.paths.append(((x, y0), (x, y1), width))
    # Mortar bed under the instanced stone rectangles. Main surface Z=.052.
    g.box(((DECK_WEST + DECK_EAST) / 2, AXIS_Y, .020),
          (DECK_EAST - DECK_WEST, 26.56, .060), '#B5B2A9')
    templates = [_paving_bay(12.0, i) for i in range(5)]
    count = int((DECK_EAST - DECK_WEST) // 12)
    for i in range(count):
        link(coll, '民大路 · 石板铺装', templates[i % 5], (DECK_WEST + i * 12, 0, 0))
    x = DECK_WEST + count * 12
    link(coll, '民大路 · 石板铺装 收边', _paving_bay(DECK_EAST - x, 2), (x, 0, 0))
    for y in (108.63, 135.37):
        g.box(((DECK_WEST + DECK_EAST) / 2, y, .043),
              (DECK_EAST - DECK_WEST, .18, .024), '#A9A79A')
        for x in crossings:
            g.box((x, y, .058), (3.9, .235, .01), '#C4B8A3')


def _beds(c, g):
    # Each strip gives the center, bank, length, width, and tree heights.
    # Banks are staggered to keep existing north–south desire lines open.
    beds = (
        (123, -1, 23, 4.1, (7.0, 5.8)), (137, 1, 22, 4.9, (8.0, 6.5)),
        (176, 1, 25, 4.4, (6.9, 7.4)), (181, -1, 21, 4.3, (7.4,)),
        (223, -1, 25, 4.5, (7.4, 6.2)), (225, 1, 21, 4.6, (7.5,)),
        (271, -1, 31, 4.7, (6.8, 7.9)), (268, 1, 27, 4.4, (7.5, 6.5)),
        (293, 1, 12, 3.7, (4.6,)), (322, -1, 24, 4.5, (6.7, 7.3)),
        (323, 1, 25, 4.7, (7.4, 6.9)), (362, 1, 24, 4.8, (7.6, 6.1)),
        (370, -1, 32, 4.9, (7.5, 6.9)), (386, 1, 10, 3.5, (5.4,)),
        (410, -1, 15, 5.0, (7.8,)), (409, 1, 15, 4.5, (8.1,)),
        (440, -1, 23, 5.0, (8.2, 6.6)), (445, 1, 25, 5.3, (7.5, 8.1)),
        (480, -1, 19, 5.0, (7.6,)), (481, 1, 19, 5.5, (8.1,)),
        (509, 1, 10, 3.0, ()), (529, -1, 12, 3.0, ()),
        (532, 1, 10, 3.0, ()),
        (557.4, -1, 8.5, 8.5, (5.8,)), (557.4, 1, 8.5, 8.5, (6.4,)),
    )
    sq_x0, sq_y0, sq_x1, sq_y1 = 466.0, 135.0, 518.0, 155.0

    def hits_sq(ax0, ay0, ax1, ay1):
        return ax1 > sq_x0 and ax0 < sq_x1 and ay1 > sq_y0 and ay0 < sq_y1

    g.group('门前外缘 · 低花坛')
    for x, y, w in ((438, 103.5, 19), (453, 142.0, 15), (481, 103.5, 18),
                    (479, 142.0, 13), (520, 103.5, 21), (522, 142.0, 19)):
        if hits_sq(x - w / 2, y - 1.8, x + w / 2, y + 1.8):
            continue
        for inset, z0, z1, color in ((0, .025, .21, CURB), (.26, .20, .28, '#849754')):
            a, b = w/2 - inset, 1.7 - inset
            points = [(x-a+1.2, y-b), (x+a-1.1, y-b), (x+a, y-b*.2),
                      (x+a-.85, y+b), (x-a+1.0, y+b), (x-a, y+b*.2)]
            g.poly(points, z0, z1, color)
        for i in range(-int(w/2) + 2, int(w/2) - 1, 2):
            g.ell((x+i, y-.55, .46), (1.0, .63, .31), LEAVES[(i//2) % 4], 9, 5)
            if i % 4 == 0:
                g.ell((x+i, y+.32, .40), (.62, .29, .18), '#A76B68', 8, 4)

    plant_rng = Random(122)
    for i, (x, bank, length, depth, trees) in enumerate(beds):
        if 155 < x < 494:
            depth += (1.7, .6, 1.1)[i % 3]
        offset = 9.0 if x > 550 else 10.72 if x >= 500 else 10.49
        half_l = length / 2
        x = min(max(x, DECK_WEST + half_l + .5), DECK_EAST - half_l - .5)
        y = AXIS_Y + bank * offset
        if hits_sq(x - half_l - .25, y - depth / 2 - .25,
                   x + half_l + .25, y + depth / 2 + .25):
            if bank > 0:
                y = (sq_y0 - .25) - (depth / 2 + .25)
        g.group('树池 · 石缘与草地')
        for inset, z0, z1, color in ((0, .027, .21, CURB), (.13, .19, .27, STONE),
                                     (.29, .25, .294, '#7C904C')):
            a, b = length/2 - inset, depth/2 - inset
            corner = min(1.7, a * .29)
            pts = [(x-a+corner, y-b), (x+a-corner*.6, y-b), (x+a, y-b*.48),
                   (x+a, y+b*.34), (x+a-corner*1.40, y+b),
                   (x-a+corner*.74, y+b), (x-a, y+b*.48), (x-a, y-b*.08)]
            g.poly(pts, z0, z1, color)
        for j, height in enumerate(trees):
            dx = (j - (len(trees) - 1) / 2) * length * .52
            kind = 'ginkgo' if (i + j*2) % 5 == 1 else 'platanus'
            c.plants.plant(x + dx, y + bank*.22, height, kind, .276)
        g.group('树池 · 绿篱与花带')
        for j in range(max(4, int(length * .83))):
            dx = (j / max(3, int(length*.83)-1) - .5) * (length - 2.6)
            dy = -bank * (depth * .29 + plant_rng.uniform(-.15, .21))
            if i % 4 != 3 or j % 4 != 1:
                size = plant_rng.uniform(.41, .65)
                g.ell((x+dx, y+dy, .40), (size, .36, size*.42),
                      plant_rng.choice(LEAVES), 7, 4)
            if i % 3 != 1 and j % 3 == 0:
                for k in (-1, 1):
                    g.ell((x+dx+k*.24, y+dy-bank*.20, .49), (.20, .18, .14),
                          '#9D555B' if i % 2 == 0 else '#BDA669', 6, 4)


def _lamp(g):
    g.cyl((0, 0, .16), .17, .32, '#929488', 12)
    g.cyl((0, 0, 1.99), .068, 3.65, STEEL, 12)
    for side in (-1, 1):
        g.beam((0, 0, 3.52), (0, .36*side, 3.82), .040, STEEL)
        g.cyl((0, .37*side, 3.94), .108, .25, '#EBE3C9', 8)
        g.cyl((0, .37*side, 4.09), .14, .072, STEEL, 8)
    g.cyl((0, 0, 3.60), .098, .19, '#90694D', 8)


def _seat(g):
    for x in (-.71, .71):
        g.box((x, 0, .21), (.15, .49, .42), '#929084')
    for j in (-1, 0, 1):
        g.box((0, j*.15, .445), (1.86, .141, .075), '#927255')
    g.box((0, .27, .68), (1.84, .095, .29), '#8A6A50')
    for x in (-.71, .71):
        g.box((x, .23, .58), (.08, .09, .35), STEEL)


def _furniture(g, coll):
    h = G()
    _lamp(h)
    lamp = make_mesh('民大路 · 双头步行灯', h.v, h.f, h.c)
    h = G()
    _seat(h)
    seat = make_mesh('民大路 · 石脚木座椅', h.v, h.f, h.c)
    for x, bank in ((117,-1), (148,1), (171,-1), (194,1), (217,-1), (239,1),
                    (264,-1), (285,1), (318,-1), (339,1), (357,-1), (380,1),
                    (416,-1), (437,1), (457,-1), (487,1), (503,-1), (530,1),
                    (552,-1)):
        if not DECK_WEST + 2 <= x <= DECK_EAST - 2:
            continue
        y = AXIS_Y + bank * 13.01
        link(coll, '民大路 · 双头步行灯', lamp, (x, y, DECK_Z))
    for x, bank in ((127,-1), (136,1), (174,1), (182,-1), (225,-1), (268,1),
                    (325,1), (369,-1), (413,1), (443,-1), (478,-1), (481,1)):
        y = AXIS_Y + bank * 6.42
        link(coll, '民大路 · 石脚木座椅', seat, (x, y, DECK_Z), 0 if bank > 0 else tau/2)
    g.group('广场 · 排水格栅与低灯')
    for x in (116, 153, 199, 243, 300, 346, 393, 418, 462, 495, 545):
        if not DECK_WEST + 2 <= x <= DECK_EAST - 2:
            continue
        for bank in (-1, 1):
            y = AXIS_Y + bank * 11.96
            g.box((x, y, .058), (.76, .30, .025), '#65665E')
            for i in range(8):
                g.box((x-.336+i*.096, y, .074), (.035, .265, .013), '#99978D')
    for x, bank in ((552,-1), (552,1), (507,1), (533,-1), (539,1)):
        y = AXIS_Y + bank * 10.8
        g.cyl((x, y, .35), .105, .60, STEEL, 10)
        g.cyl((x, y, .58), .107, .14, '#E8DDC2', 10)
        g.cyl((x, y, .66), .12, .039, STEEL, 10)


def _hedge():
    g = G()
    # One five-metre section, instanced along the open retaining walls.
    for i in range(13):
        x = (i - 6) * .385
        g.ell((x, .085*sin(i*2.56), .27 + .055*sin(i*1.83)),
              (.35, .48 + .07*cos(i), .30), LEAVES[i % 4], 9, 5)
    return make_mesh('民大路 · 坡道顶绿篱', g.v, g.f, g.c)


def _portals(c, g, coll):
    # West ground corridor edge strips between C15 asphalt (Y=111..131) and
    # the flanking side strips; they stop before C24's X=98 side strip.
    g.group('民大路西地面段 · 平层边石带')
    wx0, wx1 = -204.0, corridor.WEST_RAMP_START
    wlen, wmid = wx1 - wx0, (wx0 + wx1) / 2
    for y in (109.2, 132.5):
        g.box((wmid, y, .012), (wlen, 2.6, .072), '#BFBEB2')
        for x in range(-200, int(wx1) - 2, 5):
            g.box((x, y, .051), (.028, 2.5, .01), '#A7A79C')

    # East flat ground stretches outside the open-cut ramp (646..660) and
    # clear of C19 (X=717..729).
    g.group('民大路东地面段 · 平层边石带')
    for x0, x1 in ((DECK_EAST, corridor.EAST_RAMP_START), (corridor.EAST_RAMP_END, 714.0)):
        length, mid = x1 - x0, (x0 + x1) / 2
        for y in (113.0, 133.0):
            g.box((mid, y, .012), (length, 2.8, .072), '#BFBEB2')
            g.box((mid, y + (1.32 if y > 123 else -1.32), .050),
                  (length, .11, .064), '#A6A89B')

    # Only the eastern open-cut ramp gets side posts, horizontal rails and
    # a grade-following drain. Nothing spans across any carriageway.
    g.group('东明挖坡道 · 侧柱横杆与排水沟')
    x0, x1 = corridor.EAST_RAMP_START, corridor.EAST_RAMP_END
    z0, z1 = corridor.DEPTH_Z, corridor.SURFACE_Z
    length = x1 - x0
    for bank in (-1, 1):
        wall_y = AXIS_Y + bank * 13.35
        for z in (.58, 1.04):
            g.box(((x0 + x1) / 2, wall_y, z), (length, .065, .06), STEEL)
        count = max(2, round(length / 2.4))
        for i in range(count + 1):
            xx = x0 + length * i / count
            g.box((xx, wall_y, .54), (.075, .075, 1.08), STEEL)
        drain_y = AXIS_Y + bank * 12.38
        drain = [(x0, drain_y - .10, z0 + .035), (x1, drain_y - .10, z1 + .035),
                 (x1, drain_y + .10, z1 + .035), (x0, drain_y + .10, z0 + .035)]
        g.mesh(drain, [(0, 1, 2, 3)], '#656B6A')
        for x in range(int(x0 + 2), int(x1 - 1), 4):
            road_z = z0 + (z1 - z0) * (x - x0) / length
            g.box((x, AXIS_Y + bank * 12.72, road_z + .48), (.24, .07, .16), '#F0E5C6')
    for x in range(int(x0 + 2), int(x1 - 1), 3):
        z = z0 + (z1 - z0) * (x - x0) / length
        g.box((x, AXIS_Y, z + .735), (.14, .094, .09), '#E2D4A1')

    g.group('东侧辅路 · 沿线种植')
    # Keep clear of C19/C20, the X=578 cross routes and the new supermarket
    # footprint X[660,694], Y[152.2,164.2].
    groves = (
        (87.8, (587, 598, 610, 621, 633, 645, 678, 687, 697, 709, 721,
                732, 742, 752, 764, 775, 786)),
        (80.2, (594, 608, 622, 638, 681, 699, 715, 732, 746, 762, 780)),
        (153.3, (591, 600, 611, 622, 634, 644, 655)),
    )
    for row, (y, positions) in enumerate(groves):
        for i, x in enumerate(positions):
            height = (8.7, 10.3, 6.7, 9.1, 8.2)[i % 5]
            yy = y + ((i * 3) % 5 - 2) * .54
            c.reserve(x, yy, 5.5, 5.0)
            c.plants.plant(x, yy, height, 'ginkgo' if i % 5 == 2 else 'platanus')
            g.ell((x+2.15, yy-.46, .42), (1.44, 1.03, .59), LEAVES[i % 4], 10, 5)
            if row != 1:
                g.ell((x-2.9, yy+.56, .37), (1.37, .86, .51), LEAVES[(i+2) % 4], 10, 5)

    # A narrow run of green on the far north approach, below the teaching wing.
    for x in range(706, 797, 11):
        if 744 < x < 778: continue  # Stone sculpture court and existing wing trees.
        c.reserve(x, 151.45, 3.8, 2.2)
        c.plants.plant(x, 151.45, 4.2, 'ginkgo')
        for dx in (-1.65, 1.65):
            g.ell((x+dx, 151.35, .36), (.90, .64, .48), LEAVES[x % 4], 9, 5)


def _office_south_square(g, c):
    """Continuous granite forecourt south of the administration building."""
    x0, x1, y0, y1 = 466.0, 518.0, 135.0, 155.0
    g.group('行政楼南广场 · 花岗岩铺装')
    g.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .016, .060, '#C8C5BC')
    g.group('行政楼南广场 · 草带与红褐窄带')
    for y in (138.0, 152.0):
        gx0, gx1 = 469.0, 515.0
        g.poly([(gx0, y - 1.05), (gx1, y - 1.05), (gx1, y + 1.05), (gx0, y + 1.05)],
               .060, .075, '#B9B6AC')
        g.poly([(gx0, y - .90), (gx1, y - .90), (gx1, y + .90), (gx0, y + .90)],
               .075, .082, '#567B45')
    for y in (141.0, 149.0):
        g.poly([(469.0, y - .175), (515.0, y - .175), (515.0, y + .175), (469.0, y + .175)],
               .060, .064, '#A87566')
    c.reserve((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + 2, y1 - y0 + 2)


def build(c):
    """Add the deck and portal details to Campus before automatic landscaping."""
    coll = collection('民大路 · 步行广场与隧道口', c.c[10])
    g = G(coll, '民大路细化')
    _paving(c, g, coll)
    _beds(c, g)
    _furniture(g, coll)
    _portals(c, g, coll)
    _north_frontages(c, g)
    _office_south_square(g, c)
    g.finish()
