"""30栋 · 创培空间（敬文园北楼）学生公寓。

Component-local frame: +X is the campus grid long axis, +Y the depth axis.
Main massing stays inside lx[-32,32], ly[-35,35]; the east carport strip sits
outside the envelope on the satellite-verified parking band lx[37.8,44.0].
"""
from math import pi

from promenade import _wall_text

NAME = '30栋 · 创培空间'
CENTER = (113.89, 528.21)
WIDTH = 64.0
DEPTH = 70.0
ANGLE = -0.5778

BRICK = '#A8523B'
BRICK_D = '#8E4232'
ROOF = '#7E8280'
ROOF_D = '#6A6E6C'
FRAME = '#F2F0EA'
GLASS = '#33454F'
STEEL = '#CFD5D8'
AC = '#E4E2DA'
AC_D = '#6C7274'
TOWER = '#B9BAB4'
TOWER_L = '#E5E4DC'
STONE = '#B7B3A6'
PAVE = '#8E8C85'
LAWN = '#5F7D47'
SHRUB = '#4A6E3C'
PATH = '#CFCBBE'
GRID_STEEL = '#D6D3C8'
GRID_GLASS = '#8FA6B0'
CANOPY = '#7C99AC'
CANOPY_D = '#5E7280'


def _wy(g, x, y, z, w=1.5, h=1.7, sign=-1):
    """White-framed window on a facade facing +/-Y."""
    yc = y + sign * .02
    g.box((x, yc, z), (w + .16, .08, h + .16), FRAME)
    g.box((x, yc + sign * .008, z), (w, .10, h), GLASS)
    g.box((x, yc + sign * .014, z), (.06, .13, h), FRAME)
    g.box((x, yc + sign * .014, z + h * .16), (w, .13, .06), FRAME)


def _wx(g, x, y, z, w=1.5, h=1.7, sign=-1):
    """White-framed window on a facade facing +/-X."""
    xc = x + sign * .02
    g.box((xc, y, z), (.08, w + .16, h + .16), FRAME)
    g.box((xc + sign * .008, y, z), (.10, w, h), GLASS)
    g.box((xc + sign * .014, y, z), (.13, .06, h), FRAME)
    g.box((xc + sign * .014, y, z + h * .16), (.13, w, .06), FRAME)


def _acy(g, x, y, z, sign=-1):
    """Wall-mounted air-conditioner condenser on a +/-Y facade."""
    yc = y + sign * .14
    g.box((x, yc, z), (.85, .35, .55), AC)
    g.box((x, y + sign * .08, z - .305), (.92, .42, .05), AC_D)
    g.box((x, yc + sign * .18, z + .10), (.64, .02, .07), '#C9C7BF')


def _acx(g, x, y, z, sign=-1):
    """Wall-mounted air-conditioner condenser on a +/-X facade."""
    xc = x + sign * .14
    g.box((xc, y, z), (.35, .85, .55), AC)
    g.box((x + sign * .08, y, z - .305), (.42, .92, .05), AC_D)
    g.box((xc + sign * .18, y, z + .10), (.02, .64, .07), '#C9C7BF')


def _parapet_rect(g, x0, x1, y0, y1, z0, h=.7, t=.35, color=BRICK_D):
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    zc = z0 + h / 2
    g.box((xc, y0 + t / 2, zc), (x1 - x0, t, h), color)
    g.box((xc, y1 - t / 2, zc), (x1 - x0, t, h), color)
    g.box((x0 + t / 2, yc, zc), (t, y1 - y0 - 2 * t, h), color)
    g.box((x1 - t / 2, yc, zc), (t, y1 - y0 - 2 * t, h), color)


def build(g):
    # ---------------------------------------------------------------- wings
    g.group('北翼七层红砖主楼')
    g.box((0, 26.5, 11.55), (64.0, 17.0, 23.1), BRICK)
    for f in range(1, 7):
        g.box((0, 26.5, f * 3.3), (64.08, 17.08, .10), '#9A4A36')

    g.group('西翼七层红砖楼')
    g.box((-25.0, -8.5, 11.55), (14.0, 53.0, 23.1), BRICK)
    for f in range(1, 7):
        g.box((-25.0, -8.5, f * 3.3), (14.08, 53.08, .10), '#9A4A36')

    g.group('东翼五层红砖楼')
    g.box((27.0, 6.0, 8.25), (10.0, 24.0, 16.5), BRICK)
    for f in range(1, 5):
        g.box((27.0, 6.0, f * 3.3), (10.08, 24.08, .10), '#9A4A36')

    # Pastel grey-white stair tower flushing the south-east corner.
    g.group('灰白竖向楼梯间')
    tx, ty = 29.8, -3.2
    g.box((tx, ty, 9.25), (4.4, 5.4, 18.5), TOWER)
    g.box((tx, ty, .25), (4.52, 5.52, .50), '#A8A9A2')
    for i in range(1, 12):
        g.box((tx, ty, i * 1.5), (4.46, 5.46, .16), TOWER_L)
    for i in range(11):
        zz = 1.05 + i * 1.6
        g.box((32.03, ty, zz), (.07, 1.15, .92), GLASS)
        g.box((32.05, ty, zz - .52), (.09, 1.4, .08), TOWER_L)
    g.box((tx, ty, 18.56), (4.6, 5.6, .16), '#A5A69F')

    # ------------------------------------------------------------ south wing
    g.group('南翼三层灰顶裙房')
    # Recessed ground-floor body (arcade depth 5 m in front of it).
    g.box((2.0, -24.0, 2.25), (40.0, 12.0, 4.5), BRICK)
    # Upper two storeys bridge over the arcade.
    g.box((2.0, -26.5, 8.15), (40.0, 17.0, 5.80), BRICK)
    g.box((2.0, -26.5, 8.15), (40.08, 17.08, .10), '#9A4A36')
    g.box((2.0, -26.5, 11.12), (40.3, 17.3, .14), ROOF)
    _parapet_rect(g, -18.15, 22.15, -35.15, -17.85, 11.19, .21, .35, BRICK_D)

    # ---------------------------------------------------- red-brick arcade
    g.group('南立面红砖柱廊')
    # Deep brick beam over the arcade: ly -35..-30, z 4.50..5.25.
    g.box((2.0, -32.5, 4.875), (40.0, 5.0, .75), BRICK)
    g.box((2.0, -35.02, 4.56), (40.1, .12, .14), BRICK_D)
    cols = [-15.0 + i * 3.8 for i in range(10)]
    for cx in cols:
        g.box((cx, -34.4, 2.25), (1.1, 1.2, 4.50), BRICK)
        g.box((cx, -34.4, .11), (1.3, 1.4, .22), STONE)
    g.box((2.0, -32.5, .028), (40.0, 5.0, .056), PAVE)
    for yy in (-34.0, -32.5, -31.0):
        g.box((2.0, yy, .058), (39.8, .08, .012), '#7C7A74')

    # ---------------------------------------------- dormitory entrance hall
    g.group('学生公寓入口门厅')
    # Two low grey-stone steps (total rise 0.21 m) and stainless handrails.
    g.box((2.0, -31.1, .05), (3.6, 1.0, .10), '#B7B3A6')
    g.box((2.0, -30.32, .105), (3.6, .55, .21), '#C2BEB2')
    for rx in (.25, 3.75):
        g.box((rx, -31.55, .50), (.06, .06, .90), STEEL)
        g.box((rx, -31.08, .42), (.06, .06, .74), STEEL)
        g.box((rx, -30.45, .62), (.06, .06, 1.02), STEEL)
        g.beam((rx, -31.62, 1.02), (rx, -30.28, 1.17), .030, STEEL, 8)
        g.beam((rx, -31.62, .62), (rx, -30.28, .78), .022, STEEL, 6)
        g.beam((rx, -30.28, 1.17), (rx, -30.02, 1.17), .024, STEEL, 6)
    # Recessed wall (ly=-30) white-framed glazed double door with side lights.
    g.box((2.0, -30.0, 2.88), (2.72, .12, .12), FRAME)
    g.box((.68, -30.0, 1.54), (.12, .12, 2.68), FRAME)
    g.box((3.32, -30.0, 1.54), (.12, .12, 2.68), FRAME)
    g.box((2.0, -30.0, .27), (2.60, .14, .06), FRAME)
    g.box((2.0, -30.0, 1.54), (.09, .13, 2.60), FRAME)
    for lx in (1.32, 2.68):
        g.box((lx, -30.03, 1.56), (1.16, .10, 2.40), GLASS)
        g.box((lx, -30.04, 2.28), (1.16, .12, .07), FRAME)
    for hx in (1.86, 2.14):
        g.beam((hx, -30.11, 1.45), (hx, -30.11, 2.05), .030, STEEL, 8)
    # Two restrained notice boards on the west stretch of the recessed wall.
    for bx in (-9.6, -6.4):
        g.box((bx, -30.06, 2.10), (2.4, .10, 1.65), '#4A4F51')
        g.box((bx, -30.115, 2.08), (2.18, .03, 1.43), '#D4D1C6')
        for k in (-.36, .36):
            g.box((bx + k, -30.135, 2.08), (.035, .015, 1.34), '#4A4F51')

    # ------------------------------------------- MAKER CENTER beam lettering
    g.group('门楣 MAKER CENTER 标识')
    g.box((2.0, -35.02, 4.88), (11.5, .08, .78), '#7A2E23')
    _wall_text(g, '创培空间 MAKER CENTER', (2.0, -35.10, 4.88), .46,
               '#F5F3EC', theta=pi, spacing=1.05)
    g.box((4.0, -35.04, 3.35), (1.35, .05, .62), '#23476E')
    _wall_text(g, '30栋', (4.0, -35.095, 3.35), .30,
               '#F5F3EC', theta=pi, spacing=1.06)

    # ------------------------------------------------------- white windows
    g.group('白色窗框与外窗')
    # North wing: courtyard-facing south facade (lx -17..21), north, east, west.
    for f in range(7):
        zc = f * 3.3 + 1.8
        for i, x in enumerate([-16 + 4 * i for i in range(10)]):
            _wy(g, x, 18.0, zc, sign=-1)
        for x in [-30 + 4 * i for i in range(16)]:
            _wy(g, x, 35.0, zc, sign=1)
        for y in [20.2 + 4 * i for i in range(4)]:
            _wx(g, 32.0, y, zc, sign=1)
            _wx(g, -32.0, y, zc, sign=-1)
    # West wing: west and courtyard-east facades plus the south end.
    for f in range(7):
        zc = f * 3.3 + 1.8
        for y in [-33 + 4 * i for i in range(13)]:
            _wx(g, -32.0, y, zc, sign=-1)
        for y in [-16 + 4 * i for i in range(9)]:
            _wx(g, -18.0, y, zc, sign=1)
        for x in (-29.2, -25.6, -22.0):
            _wy(g, x, -35.0, zc, sign=-1)
    # East wing: east, courtyard-west and exposed south facades.
    for f in range(5):
        zc = f * 3.3 + 1.8
        for y in (3.0, 7.0, 11.0, 15.0):
            _wx(g, 32.0, y, zc, sign=1)
        for y in (-4.0, 0.0, 4.0, 8.0, 12.0, 16.0):
            _wx(g, 22.0, y, zc, sign=-1)
        _wy(g, 24.6, -6.0, zc, sign=-1)
    # South wing upper two storeys.
    for zc in (7.05, 9.95):
        for x in [-16 + 4 * i for i in range(10)]:
            _wy(g, x, -35.0, zc, sign=-1)
            _wy(g, x, -18.0, zc, sign=1)
        for y in (-15.0, -11.0):
            _wx(g, 22.0, y, zc, sign=1)
    # Ground-floor windows on the recessed arcade wall (ly=-30).
    for x in (6.6, 10.6, 14.6, 18.6):
        _wy(g, x, -30.0, 1.75, w=2.0, h=1.8, sign=-1)

    # ----------------------------------------------------- air conditioners
    g.group('空调外机')
    for f in range(7):
        zc = f * 3.3 + 1.55
        for i, x in enumerate([-16 + 4 * i for i in range(10)]):
            if (i + f) % 3 == 0:
                _acy(g, x + 1.25, 18.0, zc, sign=-1)
        for i, x in enumerate([-30 + 4 * i for i in range(16)]):
            if (i + f) % 3 == 0:
                _acy(g, x + 1.25, 35.0, zc, sign=1)
        for i, y in enumerate([20.2 + 4 * i for i in range(4)]):
            if (i + f) % 3 == 0:
                _acx(g, 32.0, y + 1.25, zc, sign=1)
                _acx(g, -32.0, y + 1.25, zc, sign=-1)
    for f in range(7):
        zc = f * 3.3 + 1.55
        for i, y in enumerate([-33 + 4 * i for i in range(13)]):
            if (i + f) % 3 == 0:
                _acx(g, -32.0, y + 1.25, zc, sign=-1)
        for i, y in enumerate([-16 + 4 * i for i in range(9)]):
            if (i + f) % 3 == 0:
                _acx(g, -18.0, y + 1.25, zc, sign=1)
        for i, x in enumerate((-29.2, -25.6, -22.0)):
            if (i + f) % 3 == 0:
                _acy(g, x + 1.25, -35.0, zc, sign=-1)
    for f in range(5):
        zc = f * 3.3 + 1.55
        for i, y in enumerate((3.0, 7.0, 11.0, 15.0)):
            if (i + f) % 3 == 0:
                _acx(g, 32.0, y + 1.25, zc, sign=1)
        for i, y in enumerate((-4.0, 0.0, 4.0, 8.0, 12.0, 16.0)):
            if (i + f) % 3 == 0:
                _acx(g, 22.0, y + 1.25, zc, sign=-1)
        if f % 3 == 0:
            _acy(g, 25.85, -6.0, zc, sign=-1)
    for i, zc in enumerate((7.05, 9.95)):
        for j, x in enumerate([-16 + 4 * j for j in range(10)]):
            if (i + j) % 3 == 0:
                _acy(g, x + 1.25, -35.0, zc - 1.22, sign=-1)
                _acy(g, x + 1.25, -18.0, zc - 1.22, sign=1)
        for j, y in enumerate((-15.0, -11.0)):
            if (i + j) % 3 == 0:
                _acx(g, 22.0, y + 1.25, zc - 1.22, sign=1)

    # --------------------------------------------------------- inner courtyard
    g.group('内天井庭院铺装与绿地')
    g.box((2.0, 0.0, .03), (40.0, 36.0, .06), '#C2BFB5')
    g.box((11.0, -2.5, .055), (22.0, 19.0, .07), '#B9B6AC')
    g.box((-9.0, 3.0, .06), (16.0, 24.0, .09), LAWN)
    g.box((-9.0, 2.2, .082), (15.6, 1.8, .05), PATH)
    g.cyl((-9.0, 2.2, .12), 1.9, .07, '#D5D1C4', 24)
    for cx, cy, rr in ((-16.5, 14.5, 1.15), (-10.5, 14.9, 1.0), (-3.2, 14.6, 1.2),
                       (-16.4, -8.0, .95), (-2.6, -8.2, 1.05), (-16.2, 2.2, .85),
                       (-2.4, 2.2, .9), (-9.0, 13.8, .9)):
        g.ell((cx, cy, .95), (rr, rr, .85), SHRUB, 10, 6)
    for tx_, ty_, hh in ((-13.5, 8.6, 5.6), (-5.4, 10.6, 5.2), (-13.2, -5.2, 5.4), (-5.0, -4.6, 5.0)):
        g.cyl((tx_, ty_, 1.45), .17, 2.9, '#5A4A3A', 8)
        g.ell((tx_, ty_, 2.9 + hh * .46), (1.85, 1.85, hh * .34), '#4F7040', 10, 6)
        g.ell((tx_ + .5, ty_ - .4, 2.9 + hh * .60), (1.25, 1.25, hh * .26), '#62864B', 10, 6)

    # -------------------------------------------------- courtyard grille roof
    g.group('内天井格栅采光顶')
    for cx in (0.4, 7.6, 14.8, 21.6):
        for cy in (-11.6, -2.5, 6.6):
            g.box((cx, cy, 4.85), (.34, .34, 9.54), '#B8B6AB')
    for yy in (-12.0, -8.2, -4.4, -0.6, 3.2, 7.0):
        g.box((11.0, yy, 9.76), (22.3, .20, .28), GRID_STEEL)
    for k in range(7):
        xx = 22.0 * k / 6
        g.box((xx, -2.5, 9.78), (.16, 19.3, .26), GRID_STEEL)
    for k in range(6):
        xa, xb = 22.0 * k / 6, 22.0 * (k + 1) / 6
        for j in range(5):
            ya, yb = -12.0 + 19.0 * j / 5, -12.0 + 19.0 * (j + 1) / 5
            g.box(((xa + xb) / 2, (ya + yb) / 2, 9.64), (xb - xa - .26, yb - ya - .26, .08), GRID_GLASS)

    # --------------------------------------------------------- roofs & cores
    g.group('屋面女儿墙与楼梯间')
    # North wing roof.
    g.box((0, 26.5, 23.14), (63.3, 16.3, .08), ROOF)
    _parapet_rect(g, -32.0, 32.0, 18.0, 35.0, 23.1, .70, .35, BRICK_D)
    for hx, hy, hw, hd in ((-16.0, 29.0, 5.2, 4.2), (15.0, 24.2, 4.6, 3.8)):
        g.box((hx, hy, 24.42), (hw, hd, 2.56), '#A09D95')
        g.box((hx, hy, 25.78), (hw + .3, hd + .3, .14), ROOF_D)
    # West wing roof.
    g.box((-25.0, -8.5, 23.14), (13.3, 52.3, .08), ROOF)
    g.box((-31.825, -8.5, 23.45), (.35, 53.0, .70), BRICK_D)
    g.box((-18.175, -8.5, 23.45), (.35, 53.0, .70), BRICK_D)
    g.box((-25.0, -34.825, 23.45), (14.0, .35, .70), BRICK_D)
    g.box((-25.0, 6.0, 24.42), (4.4, 5.0, 2.56), '#A09D95')
    g.box((-25.0, 6.0, 25.78), (4.7, 5.3, .14), ROOF_D)
    # East wing roof.
    g.box((27.0, 6.0, 16.54), (9.3, 23.3, .08), ROOF)
    g.box((31.825, 6.0, 16.8), (.35, 24.0, .60), BRICK_D)
    g.box((22.175, 6.0, 16.8), (.35, 24.0, .60), BRICK_D)
    g.box((27.0, -5.825, 16.8), (10.0, .35, .60), BRICK_D)
    # Low service hatch on the grey south-wing roof.
    g.box((13.0, -24.0, 11.52), (2.6, 2.0, .66), ROOF_D)

    # ------------------------------------------- east carport strip (outside)
    g.group('东侧蓝灰遮阳车棚')
    for x0, x1 in ((37.8, 40.8), (41.0, 44.0)):
        xc = (x0 + x1) / 2
        g.box((xc, 16.2, 2.60), (x1 - x0, 26.4, .10), CANOPY)
        g.box((xc, 16.2, 2.53), (x1 - x0 + .08, 26.46, .08), CANOPY_D)
        for k in range(5):
            yy = 3.4 + k * 6.4
            for xx in (x0 + .22, x1 - .22):
                g.box((xx, yy, 1.28), (.20, .20, 2.56), '#8B9498')
        for xx in (x0 + .22, x1 - .22):
            g.box((xx, 16.2, 2.42), (.14, 26.0, .14), '#8B9498')
