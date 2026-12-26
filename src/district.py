"""Shuangliu beyond the campus boundary, in the campus plan's metre datum.

The adjacent road bends, wooded strips and shed compounds follow the spatial
relationships in the local aerial references. The outer plain is interpreted
from regional land-use patterns. Footprints there have no facility identity.
"""
from math import atan2, cos, floor, hypot, sin, tau
import random

from geo import G, collection, link, make_mesh
from plan import BOUNDARY, S, inside
import corridor


TUNNEL = (-181, 850, 108, 136)
WATER_CUTS = ((680, 827, -218, -90), (399, 501, 194, 293))
CAMPUS_EDGES = tuple(zip(BOUNDARY, BOUNDARY[1:] + BOUNDARY[:1]))
FARMLAND = ('#78854F', '#708151', '#84935A', '#89905D', '#747D52',
            '#899666', '#6F805D', '#938B64', '#7F8959', '#9B926E')
ROOF_COLORS = ('#A7B1B6', '#AF8271', '#B4B5A8', '#929792', '#9DA9A9', '#768E9D')


def _base(sc):
    ground = G(sc, '远景地')

    def panel(x0, x1, y0, y1):
        ground.box(((x0+x1)/2, (y0+y1)/2, -.75), (x1-x0, y1-y0, 1.301), '#819965')

    # Keep the existing backing panels, including the three sunken water
    # surfaces and the two open approaches to the Minda Road underpass.
    for (south, north), (x0, x1, y0, y1) in zip(((-6108, 108), (136, 6264)), WATER_CUTS):
        panel(-6250, 6250, south, y0)
        panel(-6250, 6250, y1, north)
        panel(-6250, x0, y0, y1)
        panel(x1, 6250, y0, y1)
    x0, x1, y0, y1 = TUNNEL
    panel(-6250, x0, y0, y1)
    panel(x1, 6250, y0, y1)
    ground.box((0, 100, -20), (27000, 27000, .5), '#778C69')
    ground.finish()


def _distance_to_segment(x, y, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = min(1, max(0, ((x-a[0])*dx + (y-a[1])*dy)/(dx*dx + dy*dy)))
    return hypot(x-a[0]-t*dx, y-a[1]-t*dy)


def _outside(x, y, radius):
    if inside(x, y):
        return False
    for xa, xb, ya, yb in (TUNNEL, *WATER_CUTS):
        if xa-radius < x < xb+radius and ya-radius < y < yb+radius:
            return False
    return all(_distance_to_segment(x, y, a, b) > radius for a, b in CAMPUS_EDGES)


def _ribbon(g, points, width, z, color, offset=0):
    normals = []
    for (x, y), (xx, yy) in zip(points, points[1:]):
        length = hypot(xx-x, yy-y)
        normals.append(((y-yy)/length, (xx-x)/length))
    vertices = []
    for (x, y), p, q in zip(points, [normals[0]]+normals, normals+[normals[-1]]):
        # Intersect the offset edges at bends so the carriageway stays joined.
        miter = max(.85, 1+p[0]*q[0]+p[1]*q[1])
        nx, ny = (p[0]+q[0])/miter, (p[1]+q[1])/miter
        for d in (offset-width/2, offset+width/2):
            vertices.append((x+nx*d, y+ny*d, z))
    g.mesh(vertices, [(i, i+2, i+3, i+1) for i in range(0, len(vertices)-2, 2)], color)


def _local(x, y, angle, u, v):
    return x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle)


def _lots_overlap(a, b):
    x, y, w, d, angle = a
    bx, by, bw, bd, heading = b
    if hypot(x-bx, y-by) > (hypot(w, d)+hypot(bw, bd))/2:
        return False
    for axis in (angle, angle+tau/4, heading, heading+tau/4):
        reach = (w*abs(cos(angle-axis))+d*abs(sin(angle-axis))
                 + bw*abs(cos(heading-axis))+bd*abs(sin(heading-axis)))/2
        if abs((bx-x)*cos(axis)+(by-y)*sin(axis)) >= reach:
            return False
    return True


def _gable(g, w, d, eave, rise, wall, roof):
    g.box((0, 0, eave/2), (w, d, eave), wall)
    for x, face in ((-w/2, (0, 2, 1)), (w/2, (0, 1, 2))):
        g.mesh([(x, -d/2, eave), (x, d/2, eave), (x, 0, eave+rise)], [face], wall)

    def slope(x0, x1, y0, y1, lift, material):
        vertices = [(x, y, eave+rise*(1-abs(2*y/d))+lift)
                    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        g.mesh(vertices, [(0, 1, 2, 3)], material)

    slope(-w/2-.45, w/2+.45, -d/2-.55, 0, .08, roof)
    slope(-w/2-.45, w/2+.45, 0, d/2+.55, .08, roof)
    return slope


def _prototype(kind, variant):
    g = G()
    wall = ('#AEADA0', '#C2B6A6', '#B7B7AC', '#BAB5AB', '#A8ADAA', '#ACB4B6')[variant]
    roof = ROOF_COLORS[variant]
    if kind in ('shed', 'workshop', 'village'):
        w, d, h = {'shed': (62, 34, 11), 'workshop': (38, 19, 7), 'village': (18, 11, 6)}[kind]
        rise = {'shed': 1.65, 'workshop': 1.4, 'village': 2.1}[kind]
        slope = _gable(g, w, d, h-rise, rise, wall, roof)
        if kind == 'shed':
            for k in range(1 + variant % 3):
                y = 4.4 + k*3.1
                slope(-w*.39+k*2.4, w*.37-k*1.6, y, y+.65, .15, '#74838C')
            for x in (-18.9, -10.2, -1.5, 7.2, 15.9):
                g.box((x, -d/2-.10, 2.05), (4.7, .23, 4.1), '#717C80')
            g.box((-2, -d/2-1.15, 4.6), (49, 2.7, .28), '#7D888B')
        elif kind == 'workshop':
            g.box((2, -d/2-.095, 4.2), (w*.73, .21, .85), '#74858D')
            g.box((-w*.23, -d/2-.12, 1.48), (3.8, .27, 2.94), '#7E8582')
        else:
            g.box((0, -d/2-.05, 2.9), (w*.62, .12, .9), '#777E7A')
    else:
        w, d, h, floors = {'court': (46, 17, 16, 5), 'housing': (45, 16, 27, 8),
                            'point': (24, 19, 34, 10)}[kind]
        g.box((0, 0, h/2), (w, d, h), wall)
        g.box((0, 0, h+.18), (w+.32, d+.32, .42), '#929792')
        g.box((w*(.19 if variant%2 else -.16), d*.13, h+.81), (w*.24, d*.38, 1.4), '#A1A29B')
        g.box((0, 0, .9), (w+.8, d+.8, 1.8), '#989990')
        pitch = h/floors
        for side in (-1, 1):
            y = side*(d/2+.06)
            for k in range(floors):
                z = (k+.54)*pitch
                for a, b in ((-.44, -.23), (-.16, .10), (.18, .41)):
                    left, right, low, high = a*w, b*w, z-.19*pitch, z+.19*pitch
                    g.mesh([(left, y, low), (right, y, low), (right, y, high), (left, y, high)],
                           [(0, 1, 2, 3) if side < 0 else (3, 2, 1, 0)], '#61727C')
                if kind != 'court' and k < floors-1:
                    g.box((w*.295, y, z-.24*pitch), (w*.24, 1.0, .21), wall)
    return make_mesh(f'远景楼_{kind}_{variant}', g.v, g.f, g.c), (w, d, h)


class _District:
    def __init__(self, sc):
        self.sc = sc
        self.rng = random.Random(742)
        self.roads = G(sc, '远景路')
        self.yards = G(sc, '远景场坪')
        self.fields = G(sc, '远景田')
        self.tracks = G(sc, '远景田埂')
        dajian = [(x, y-16) for x, y in S[6:14]]
        self.segments = [(a, b, 14.5) for a, b in zip(dajian, dajian[1:])]
        self.tree_sites = []
        self.prototypes = {}
        self.buildings = []

    def road(self, points, width, *, trees=False, lanes=True, rural=False):
        z = -.026 + width*.0021
        if rural:
            _ribbon(self.roads, points, width, z, '#85887A')
        else:
            _ribbon(self.roads, points, width+2.9, z-.021, '#A8AAA1')
            _ribbon(self.roads, points, width, z, '#596166' if width>=10 else '#667072')
        for a, b in zip(points, points[1:]):
            self.segments.append((a, b, width/2+1.45))
            length = hypot(b[0]-a[0], b[1]-a[1])
            heading = atan2(b[1]-a[1], b[0]-a[0])
            if width >= 15:
                _ribbon(self.roads, (a, b), 1.25, z+.024, '#919888')
            if lanes and width>=10:
                for side in (-1, 1):
                    _ribbon(self.roads, (a, b), .14, z+.009, '#B6B8AD', side*(width/2-.55))
                for t in range(8, int(length)-10, 15):
                    p = _local(*a, heading, t, 0)
                    q = _local(*a, heading, t+5, 0)
                    for k in (-1, 1) if width>=15 else (0,):
                        _ribbon(self.roads, (p, q), .17, z+.011, '#C3C0AA', k*width*.25)
            if trees:
                self.belt(a, b, width=6, step=14, height=(6.1, 11.8), offset=width/2+6)
                self.belt(a, b, width=6, step=17, height=(5.4, 10.7), offset=-width/2-6)

    def over_road(self, x, y, radius):
        return any(min(a[0], b[0])-w-radius <= x <= max(a[0], b[0])+w+radius
                   and min(a[1], b[1])-w-radius <= y <= max(a[1], b[1])+w+radius
                   and _distance_to_segment(x, y, a, b) < w+radius for a, b, w in self.segments)

    def block(self, x, y, w, d, h, kind, variant, angle):
        key = kind, variant
        if key not in self.prototypes:
            self.prototypes[key] = _prototype(*key)
        mesh, (pw, pd, ph) = self.prototypes[key]
        link(self.sc, '校外轮廓', mesh, (x, y, -.106), angle, (w/pw, d/pd, h/ph))
        self.buildings.append((x, y, w, d, angle))

    def can_build(self, x, y, w, d, angle):
        radius = hypot(w+7, d+9)/2
        if not _outside(x, y, radius+2) or self.over_road(x, y, radius):
            return False
        lot = (x, y, w+5, d*1.10+5, angle)
        return not any(_lots_overlap(lot, (bx, by, bw+4, bd*1.10+4, bearing))
                       for bx, by, bw, bd, bearing in self.buildings)

    def yard(self, x, y, w, d, angle, color='#A3A39A', z=-.041):
        corners = [_local(x, y, angle, u*w/2, v*d/2) for u, v in
                   ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.yards.poly(corners, z, z, color)

    def loading_court(self, x, y, w, d, angle, busy):
        # Local loading and passenger spaces create a readable yard scale
        # at the south-gate camera. These surfaces share one material batch.
        for i in range(-3, 4):
            u = i*4.1-w*.12
            p = _local(x, y, angle, u, -d/2-12.5)
            q = _local(x, y, angle, u, -d/2-5.9)
            _ribbon(self.yards, (p, q), .14, -.021, '#C6C4AD')
        if busy:
            for i, color in ((-2, '#B3B8B4'), (1, '#8A9DA2')):
                xx, yy = _local(x, y, angle, i*4.1+2.0-w*.12, -d/2-10.0)
                self.yards.box((xx, yy, 1.7), (2.44, 5.8, 2.4), color, angle)
                cab = _local(xx, yy, angle, 0, -3.8)
                self.yards.box((*cab, 1.22), (2.4, 1.9, 1.9), '#B0B5AB', angle)
                front = _local(*cab, angle, 0, -.964)
                self.yards.box((*front, 1.64), (1.98, .045, .53), '#637078', angle)
                for lx in (-1.02, 1.02):
                    for ly in (-2.0, 1.95, -4.12):
                        wheel = _local(xx, yy, angle, lx, ly)
                        self.yards.box((*wheel, .32), (.42, .75, .70), '#565A56', angle)

    def belt(self, a, b, *, width, step, height, offset=0):
        rng = self.rng
        heading = atan2(b[1]-a[1], b[0]-a[0])
        length = hypot(b[0]-a[0], b[1]-a[1])
        t = step*.5
        while t < length-step*.5:
            density = .58+.30*sin(6.1*t/length+heading)
            if rng.random() < density or width<8:
                x, y = _local(*a, heading, t, offset+rng.uniform(-width*.5, width*.5))
                self.tree_sites.append((x, y, rng.uniform(*height)))
            t += step*rng.uniform(.64, 1.39)

    def grove(self, x, y, rx, ry, count, height):
        rng = self.rng
        for _ in range(count):
            theta, radius = rng.random()*tau, rng.random()**.52
            self.tree_sites.append((x+radius*rx*cos(theta), y+radius*ry*sin(theta), rng.uniform(*height)))

    def plant(self):
        rng = self.rng
        palettes = (('#3C5741', '#456849', '#638150'), ('#466140', '#596F46', '#718654'))
        trees = []
        for i, (shade, mid, tip) in enumerate(palettes):
            g = G()
            g.cyl((0, 0, 2.26), .241, 4.55, '#655B4A', 5)
            g.ell((-.88, .14, 5.35), (2.81, 2.29, 3.12), shade, 7, 4)
            g.ell((1.08, -.56, 6.37), (2.47, 2.17, 2.74-i*.14), mid, 7, 4)
            g.ell((.12, 1.23, 7.41), (2.18, 2.28, 2.76), tip, 7, 4)
            trees.append(make_mesh(f'远景林_{i}', g.v, g.f, g.c))
        g = G()
        g.cyl((0, 0, 2.4), .29, 4.8, '#655B4A', 4)
        g.ell((-.71, 0, 5.4), (2.85, 2.46, 3.23), '#536D49', 6, 3)
        g.ell((.92, .46, 7.09), (2.46, 2.29, 2.93), '#668258', 6, 3)
        distant_tree = make_mesh('远景林_远处', g.v, g.f, g.c)
        g = G()
        g.cyl((0, 0, 2.15), .22, 4.4, '#655B4A', 7)
        for center, radii, color in (
            ((-1.36,.07,5.35),(2.55,2.62,2.51),'#436147'),
            ((.94,-1.11,5.77),(2.53,2.49,2.61),'#52704D'),
            ((1.24,1.24,6.46),(2.24,2.28,2.56),'#5A7852'),
            ((-.49,1.26,7.68),(2.08,2.11,2.40),'#658458'),
            ((-.20,-1.25,7.14),(2.30,1.92,2.08),'#597750'),
        ):
            g.ell(center, radii, color, 9, 5)
        gate_tree = make_mesh('远景林_南门对景', g.v, g.f, g.c)
        cells = {}
        for x, y, height in sorted(self.tree_sites, key=lambda site: -site[2]):
            distance = hypot(x-305, .95*(y-159))
            gap = 6.9 if distance<635 else 11.5 if distance<1110 else 18.6
            cx, cy = floor(x/12), floor(y/12)
            if any(hypot(x-a,y-b) < max(gap, pitch)
                   for u in range(cx-2, cx+3) for v in range(cy-2, cy+3)
                   for a,b,pitch in cells.get((u,v), ())):
                continue
            # Check a crown envelope, not only the trunk. Sites within the
            # bounding boxes of sheds are also discarded at courtyard edges.
            spread = height/10*3.2
            if not _outside(x, y, spread+1) or self.over_road(x, y, spread*.8):
                continue
            for bx, by, w, d, angle in self.buildings:
                if abs(bx-x)>w+d or abs(by-y)>w+d:
                    continue
                u, v = _local(0, 0, -angle, x-bx, y-by)
                if abs(u)<w/2+spread and abs(v)<d/2+spread:
                    break
            else:
                s = height/10
                if 430<x<798 and -366<y<-226:
                    model = gate_tree
                elif distance<850:
                    model = trees[(floor(x/310)+floor(y/290))%2]
                else:
                    model = distant_tree
                link(self.sc, '街区树木', model, (x, y, -.108), rng.random()*tau,
                     (s*rng.uniform(.81, 1.05), s*rng.uniform(.76, 1.05), s))
                cells.setdefault((cx,cy), []).append((x,y,gap))

    def finish(self):
        self.plant()
        for g in (self.roads, self.yards, self.fields, self.tracks):
            g.finish()


def _streets(district):
    road = district.road
    # The ends of the two approach ramps, plus the west and east bypasses,
    # stay at the coordinates in the interpreted site plan.
    # Close the two-metre joints between modeled ramp decks and city streets.
    # Lateral drives at the paired east gates reach the next intersection.
    for start,finish in ((-179.,-181.),(corridor.EAST_RAMP_END,850.)):
        g=district.roads
        points=[(start,108.),(finish,108.),(finish,136.),(start,136.)]
        g.mesh([(x,y,.04 if x==start else .0244) for x,y in points],
               [(0,1,2,3) if start>0 else (3,2,1,0)],'#424D5B')
        for y in (110.,115.5,120.6,123.4,128.5,134.):
            _ribbon(g,((start,y),(finish,y)),.143,.056,'#D5D5C6')
        _ribbon(g,((start,122),(finish,122)),1.16,.065,'#A7AD9E')
    for y,x in ((145,894.),(97,905.)):
        mid=(x+850.9)/2
        left=850.9
        for base,w,col,z in ((0,11.3,'#B2B4AC',.027),(0,8.,'#57616A',.043),
                              (-3.64,.13,'#DBE0D9',.057),(3.64,.13,'#DBE0D9',.057)):
            g.box((mid,y+base,z-.029),(x-left,w,.058),col)
        for i in range(4):
            g.box((855.1+8*i,y,.058),(3.,.13,.008),'#E5D586')
        district.segments.append(((843.,y),(x,y),6.6))
    for y in (108,136):
        g.box((866.,y,.027),(35.96,3.72,.092),'#AFB0A9')
        for i in range(11):
            g.box((849.13+i*3.28,y,.19),(3.16,.679,.324),'#9F9587')
            g.ell((849.13+i*3.28,y,.55),(1.77,.561,.429),'#5B7241',9,4)
    road(((-181,122),(-540,122),(-895,122),(-1280,115),(-1531,103)), 24, trees=True)
    road(((-1531,103),(-1690,90),(-2140,36),(-2520,-11)), 14, trees=True)
    road(((850,122),(2260,122),(2510,104)), 24, trees=True)
    # The west bypass now stops at the dual-carriageway south junction; the
    # real 团结路/机场南四路 carriageways through the campus west edge are
    # drawn by plan/northroads. Resume the arterial north of their endpoints.
    road(((-262,-670),(-265,-45),(-207,124),(-205,118)), 21, trees=True)
    road(((108,626),(147,686),(336,984),(240,1300),(49,1810)), 16, trees=True)
    road(((978,-580),(958,-169),(900,120),(815,459),(647,762),(666,1470),(670,1840)), 30, trees=True)
    road(((-106,702),(45,700),(668,686),(1344,526),(1915,510)), 18, trees=True)
    road(((585,465),(805,476)), 12, trees=True)
    road(((589,479),(587,552),(616,586),(617,622),(583,742)), 11, trees=True)
    road(((-375,-693),(-351,-260),(-347,90),(-322,327),(-101,788),(5,1386)), 19, trees=True)
    # Dajian Road's campus frontage is built by plan.py. Join its two ends.
    road(((-1055,-342),(-572,-309),(-375,-286),(-263,-258),(-223,-244)), 23, trees=True)
    road(((905,-239),(958,-251),(1110,-282),(1466,-362),(1920,-419)), 23, trees=True)
    # Service spine behind the loading courts, and several transverse streets.
    road(((-572,-309),(-239,-277),(-46,-263),(391,-259),(640,-272),(965,-286),(1110,-282)), 10, trees=True)
    road(((401,-525),(401,-258)), 9)
    road(((620,-515),(620,-272)), 8)
    road(((819,-516),(819,-291)), 8)
    road(((-1824,-616),(-962,-525),(-580,-523),(-250,-518),(425,-519),(970,-512),(1553,-510),(1980,-567)), 18, trees=True)
    road(((24,-1780),(19,-1136),(17,-812),(20,-518)), 18, trees=True)
    road(((-589,-1055),(-580,-523),(-550,-129),(-540,122),(-520,380),(-411,718),(-345,1097),(-290,1512)), 15, trees=True)
    road(((-962,-525),(-935,-167),(-895,122),(-873,428),(-801,771),(-686,1104),(-653,1530)), 12, trees=True)
    road(((-1685,-823),(-1602,-476),(-1527,-57),(-1531,103),(-1535,285),(-1502,573),(-1370,981),(-1304,1380)), 10, lanes=False)
    road(((-2420,-734),(-2050,-660),(-1824,-616)), 11, lanes=False)
    road(((-1933,426),(-1502,573),(-873,428),(-520,380),(-322,327)), 8, trees=True, lanes=False)
    road(((-2150,732),(-1738,802),(-1370,981),(-686,1104),(-345,1097)), 7, lanes=False, rural=True)
    road(((-3370,-57),(-2910,-9),(-2520,-11),(-2398,416),(-2150,732),(-2080,1180),(-1920,1600)), 8, lanes=False, rural=True)
    road(((-2520,-11),(-2754,-465),(-2820,-713),(-3020,-1120)), 7, lanes=False, rural=True)
    road(((-1920,1600),(-1758,1405),(-1368,1392),(-1050,1470),(-686,1519),(-290,1512)), 6, lanes=False, rural=True)
    road(((-3018,-1115),(-2710,-1026),(-2441,-842),(-2420,-734)), 7, lanes=False, rural=True)
    road(((-683,-1126),(-219,-1144),(19,-1136),(570,-1122),(1244,-1025),(1710,-1155)), 12, trees=True)
    road(((-940,-831),(-591,-822),(17,-812),(429,-821),(878,-796),(1180,-820)), 9, lanes=False)
    road(((938,1020),(1470,1030),(1810,985),(2190,1005)), 10, trees=True)
    road(((1256,-686),(1311,-273),(1368,117),(1397,405),(1470,1030),(1498,1634)), 13, trees=True)
    road(((1868,-718),(1810,-105),(1843,226),(1915,510),(1810,985),(1832,1677)), 12, trees=True)
    road(((433,1865),(670,1840),(1011,1758),(1498,1634),(1832,1677),(2131,1682)), 12)


def _edge_compounds(district):
    shed, yard, belt = district.block, district.yard, district.belt
    # Long roofs, smaller annexes and separate courts across the southern
    # frontage. Centres follow the existing site model around the gate.
    south = (
        (241,-350,61,120,10.7,0,-.059), (352,-344,53,91,10.1,4,-.07),
        (511,-321,107,55,11.5,1,-.059), (498,-412,112,63,12.8,1,-.059),
        (687,-367,91,143,13.3,2,-.059), (769,-376,66,141,11.1,3,-.059),
        (879,-371,65,103,10.1,5,-.059)
    )
    for x, y, w, d, h, variant, angle in south:
        shed(x, y, w, d, h, 'shed', variant, angle)
        # Loading aprons lie on the south/front side of these roofs.
        xx, yy = _local(x, y, angle, 0, -5)
        yard(xx, yy, w+9, d+28, angle, '#AFADA2' if variant%2 else '#A0A397')
        district.loading_court(x, y, w, d, angle, variant in (1, 2, 3))
    for x,y,w,depth,h,i,a in ((173,-303,47,21,7.3,3,-.08),(176,-358,35,19,7,1,-.07),
                             (295,-417,38,24,7.9,5,-.07),(581,-411,28,42,8.6,0,-.06),
                             (907,-465,46,18,6.7,3,-.06)):
        shed(x,y,w,depth,h,'workshop',i,a)
        yard(x,y,w+8,depth+13,a)
    for a, b in (((-213,-270),(76,-243)), ((94,-246),(385,-239)),
                 ((404,-238),(550,-247)), ((653,-249),(904,-266))):
        belt(a, b, width=9, step=5, height=(6.4, 12.7))
    district.grove(535, -247, 43, 7, 22, (6.1, 10.8))
    district.grove(687, -253, 52, 8, 26, (5.8, 11.5))
    # Retain the near eastern workshop and northeastern shed locations.
    for side in (-1, 1):
        for j in range(6):
            x,y=1030+side*41-j*8,178+j*37
            shed(x,y,64,26,11+(j%2)*2,'shed',3+j%3,.23)
    for j in range(9):
        for k in range(2):
            x,y=564+j*27,509+k*64
            if 607<=x<=769-24*k:
                shed(x,y,52,19,9,'shed',5 if j%3 else 0,-.11+tau/4)

    # Two low compounds in the wedge between the northbound road bend and
    # the next street west. The pale surfaces are their courts, with a narrow
    # planted setback before the footway.
    for x, y, w, d, h, col, angle in (
        (-100,457,57,67,10.7,3,-.47), (-69,540,30,22,7.3,1,-.47),
        (-48,591,83,47,9.8,2,1.08), (-108,636,45,21,7.1,5,1.08),
        (-212,-397,42,62,8.2,0,-.18), (92,-353,39,62,8.4,5,-.09),
        (141,-423,47,30,8.1,3,-.09),
    ):
        shed(x,y,w,d,h,'shed' if max(w,d)>60 else 'workshop',col,angle)
        yard(x,y,w+10,d+17,angle,'#A6A497')
    for a, b, width in (((-140,402),(-91,497),16), ((-115,520),(-52,650),18),
                         ((-227,-459),(-208,-356),22), ((75,-420),(138,-472),22)):
        belt(a,b,width=width,step=5.8,height=(5.8,11.9))
    for points in (
        ((-84,428),(-60,434),(-41,439)),
        ((-9,583),(12,586),(40,591)),
        ((177,-320),(182,-296),(184,-263)),
        ((560,-318),(569,-299),(570,-268)),
        ((740,-310),(745,-289),(746,-276)),
    ):
        _ribbon(district.yards, points, 5.1, -.024, '#98998E')

    # West of the wall, workshops flank a court and its service entrance.
    # More open properties with mixed roof directions follow the outer road.
    compounds = (
        (-300,-145,.02, ((0,26,38,37,8.9,4),(0,-29,37,26,6.9,0))),
        (-308,48,-.11, ((0,0,41,62,9.5,3),(-9,-41,25,13,5.5,1))),
        (-274,214,.20, ((0,38,55,51,11.2,2),(26,-22,25,45,7.5,5),(-26,-17,27,33,7.8,3))),
        (-201,366,-.46, ((-24,22,56,29,9.5,3),(10,-29,62,34,11.6,2),(33,17,30,18,7.1,4))),
        (-135,509,-.43, ((-25,14,48,42,8.4,0),(32,-20,49,32,8.9,1))),
        (-453,-153,-.13, ((4,36,103,50,12.3,0),(-29,-34,55,25,8.4,5),(24,-34,40,23,6.7,3))),
        (-444,39,.04, ((-18,20,58,42,10.4,5),(25,-38,68,24,7.6,3))),
        (-434,253,.06, ((6,39,103,47,10.4,2),(22,-21,61,31,10.6,0),(-28,-56,40,21,6.8,4))),
        (-412,490,-.18, ((-25,20,68,53,9.9,5),(29,-36,51,21,8.7,0))),
        (-739,-331,-.06, ((27,-38,108,42,10.9,5),(-40,5,99,27,8.4,0),(55,26,64,29,8.2,3))),
        (-739,19,.10, ((25,29,125,37,11.1,4),(-33,-46,82,38,10.2,3))),
        (-696,273,.17, ((18,18,111,62,12.4,5),(-41,-36,47,22,7.7,4))),
        (-638,538,-.15, ((-11,23,79,32,9.4,5),(23,-31,88,22,8.2,3))),
        (-1113,78,.07, ((8,-6,92,34,10.1,4),(-62,-26,40,26,7.3,5))),
        (-1156,334,.24, ((-14,6,90,34,10.4,3),(25,61,57,25,6.9,1))),
        (-993,762,-.26, ((-29,16,66,36,9.2,0),(41,-31,43,21,7.1,3))),
        (-135,-390,-.18, ((14,-45,61,26,8.1,1),(-48,23,44,24,7.5,4),(49,14,34,47,10.4,3))),
    )
    for x, y, angle, roofs in compounds:
        for u, v, w, depth, h, i in roofs:
            xx, yy = _local(x, y, angle, u, v)
            if district.can_build(xx, yy, w, depth, angle):
                shed(xx, yy, w, depth, h, 'shed' if w>58 or depth>38 else 'workshop', i, angle)
                yard(xx, yy, w+7, depth+9, angle, '#9F9E90')
        ox, oy = _local(x, y, angle, -48, -58)
        district.grove(ox, oy, 24, 49, 15, (5.2, 11.8))


def _neighborhoods(district):
    rng = district.rng
    # Courtyard blocks change size, orientation and density with the street
    # network. Low villages near the plain give way to mid-rise housing.
    clusters = (
        (-202,-647,-.12,0), (192,-652,.10,1), (467,-651,-.09,0), (719,-676,.12,1),
        (1002,-680,-.14,1), (478,-954,.12,0), (144,-987,-.03,0), (1038,-975,-.09,1),
        (-342,-1000,.22,0), (-492,-654,.07,0), (-759,-979,.08,0),
        (1146,-404,-.16,1), (1130,-76,.16,1), (1569,-293,-.28,2),
        (1495,-57,-.09,2), (1659,227,.08,2), (1947,-287,-.19,1), (2118,-74,.18,2),
        (1012,449,-.24,2), (924,571,-.29,2), (1105,655,-.15,2), (1191,827,.08,2),
        (1518,651,-.28,2), (1691,765,.12,2), (2071,668,-.09,2), (2195,883,.16,1),
        (254,833,-.50,1), (391,970,-.24,2), (561,877,-.28,2), (781,938,.18,2),
        (127,1109,-.08,1), (339,1251,-.25,2), (521,1120,-.10,2), (857,1174,-.21,2),
        (1049,1343,.12,2), (1660,1334,-.21,2), (2098,1297,-.07,2),
        (-164,906,.21,1), (-467,803,.06,0), (-660,917,.28,0),
        (-275,660,-.39,0), (-697,658,.18,0), (-980,570,.12,0), (-836,-659,-.12,0),
        (-1104,433,-.14,0), (-1210,-180,.07,0), (-1122,-569,-.16,0),
        (-1495,-779,.20,0), (-1851,245,-.23,0), (-2237,-306,.03,0),
    )
    for x, y, angle, density in clusters:
        district.grove(x, y, 59, 52, 12 if density else 17, (5.8, 11.4))
        layout = [(-47,-37,False),(15,-41,False),(50,-4,True),(-50,19,True),
                  (-6,34,False),(37,41,False),(-4,1,False)]
        for j, (u, v, turn) in enumerate(layout):
            if rng.random()<(.22 if density else .13):
                continue
            xx, yy = _local(x, y, angle, u+rng.uniform(-6, 6), v+rng.uniform(-4, 4))
            if density==0:
                kind, w, depth, h = 'village', rng.uniform(19,32), rng.uniform(10,18), rng.uniform(5.5,8.6)
            elif density==2 and j in (1, 3, 5):
                kind = 'point' if j==3 else 'housing'
                w, depth, h = (rng.uniform(23,29) if j==3 else rng.uniform(35,51)), rng.uniform(13,18), rng.uniform(21,36)
            else:
                kind, w, depth, h = 'court', rng.uniform(31,47), rng.uniform(11,17), rng.uniform(10,18)
            a = angle+turn*tau/4+rng.uniform(-.044, .044)
            if district.can_build(xx, yy, w, depth, a):
                variant = rng.choice((0, 1, 3))
                district.block(xx, yy, w, depth, h, kind, variant, a)
                if density > 0:
                    district.yard(xx, yy, w+5, depth+7, a, '#A2A398')


def _field_block(district, corners, count, bands):
    """Subdivide one coherent block into skewed parcels and narrow field paths."""
    a, b, c, d = corners
    rng = district.rng

    def point(u, v):
        return tuple((1-v)*((1-u)*p+u*q)+v*((1-u)*s+u*r) for p,q,r,s in zip(a,b,c,d))

    def tile(lo, hi, bottom, top, z, color, group):
        group.poly((point(lo, bottom), point(hi, bottom), point(hi, top), point(lo, top)), z, z, color)

    tile(0, 1, 0, 1, -.079, rng.choice(('#727F58','#839263','#7C8A60')), district.fields)
    previous = 0
    for j in range(1, bands+1):
        end = j/bands+rng.uniform(-.10, .09)/bands if j<bands else .993
        start = previous
        previous = end
        left = rng.uniform(.006, .022)
        cuts = sorted([0, 1]+[(k+rng.uniform(-.29, .29))/count for k in range(1,count)])
        for u0, u1 in zip(cuts, cuts[1:]):
            lo, hi = u0+left, u1-rng.uniform(.008, .023)
            y0, y1 = start+.010, end-.010
            color = rng.choice(FARMLAND)
            tile(lo, hi, y0, y1, -.058, color, district.fields)
            if rng.random()<.66:
                # Broad crop rows survive the closing camera's oblique angle.
                rows = rng.randrange(4,9)
                for k in range(1, rows):
                    row = y0+(y1-y0)*k/rows
                    tile(lo+.002, hi-.002, row, row+(y1-y0)*.19/rows, -.048,
                         '#737E54' if color in FARMLAND[2:4] else '#818C61', district.tracks)
        if j<bands:
            tile(.006, .995, end-.004, end+.004, -.052, '#95937B', district.tracks)


def _plain(district):
    for quad, cols, rows in (
        (((-951,-536),(-590,-536),(-600,-102),(-910,-105)),4,3),
        (((-864,442),(-521,392),(-424,700),(-788,759)),4,3),
        (((-570,739),(-427,737),(-381,944),(-526,1007)),3,2),
        (((-1489,-487),(-968,-530),(-943,-171),(-1500,-38)),4,4),
        (((-1521,-20),(-923,-103),(-899,109),(-1526,286)),5,3),
        (((-1507,311),(-918,135),(-889,426),(-1459,549)),5,3),
        (((-1451,585),(-882,450),(-802,776),(-1365,965)),5,4),
        (((-1361,991),(-797,794),(-697,1091),(-1293,1349)),5,3),
        (((-2356,-160),(-1641,-388),(-1560,-59),(-2183,230)),5,4),
        (((-2328,425),(-1841,215),(-1556,310),(-1519,550)),5,3),
        (((-2343,468),(-1546,579),(-1400,946),(-2140,715)),6,4),
        (((-2135,757),(-1715,844),(-1444,1002),(-1395,1428)),5,4),
        (((-2916,-49),(-2574,-31),(-2415,402),(-2830,568)),5,5),
        (((-3408,13),(-2937,31),(-2842,562),(-3221,629)),5,4),
        (((-2568,743),(-2176,750),(-2092,1197),(-2379,1361)),5,4),
        (((-1996,-713),(-1517,-632),(-1670,-857),(-2016,-1038)),4,4),
        (((-1489,-1001),(-961,-874),(-980,-540),(-1368,-571)),5,4),
        (((-952,-1085),(-602,-1053),(-596,-837),(-940,-847)),4,3),
        (((-583,-1142),(-224,-1155),(-219,-834),(-579,-837)),4,4),
        (((33,-1475),(537,-1451),(553,-1138),(32,-1149)),5,3),
        (((563,-1444),(1199,-1346),(1223,-1074),(563,-1144)),5,3),
        (((512,-1099),(966,-1043),(1080,-827),(529,-842)),5,3),
        (((-575,1207),(-363,1139),(-313,1443),(-587,1642)),3,3),
        (((-1298,1365),(-681,1127),(-565,1529),(-1119,1739)),5,4),
    ):
        _field_block(district, quad, cols, rows)
    for a, b, width, step in (
        ((-410,-498),(-407,-331),24,7), ((-387,-237),(-400,105),21,8),
        ((-285,312),(-168,557),29,9), ((-561,-475),(-523,-357),26,8),
        ((-882,-121),(-573,-159),26,10), ((-873,431),(-534,385),31,10),
        ((-1028,686),(-911,1049),34,12), ((-1478,-425),(-974,-496),37,11),
        ((-1334,979),(-805,771),37,14), ((-2183,251),(-1584,42),33,13),
        ((-2328,414),(-1820,214),34,14), ((-2599,-30),(-2950,-66),25,17),
        ((-870,-554),(-681,-560),23,8), ((-174,-491),(258,-490),22,9),
        ((272,-484),(909,-483),24,11), ((-211,-793),(418,-800),29,11),
        ((43,-1147),(521,-1151),24,13), ((-703,1145),(-352,1119),36,11),
    ):
        district.belt(a, b, width=width, step=step, height=(5.9, 12.6))
    # Irregular ground cover breaks up the broad verge behind the south gate
    # and gives the near woodland a lower layer where crowns separate.
    for points, width in (
        (((421,-230),(454,-234),(492,-231),(521,-238),(549,-239)), 8),
        (((658,-242),(694,-247),(719,-245),(755,-256)), 10),
        (((-226,-460),(-219,-427),(-222,-398),(-211,-365)), 10),
        (((-211,294),(-197,330),(-174,359),(-157,405)), 12),
        (((-157,421),(-131,458),(-119,488),(-103,518)), 8),
    ):
        _ribbon(district.fields, points, width, -.052, '#727F56')
    for x, y, rx, ry, count in (
        (-305,-438,35,58,26), (-451,-282,45,27,25), (-292,30,21,47,25),
        (-204,274,26,46,27), (-132,421,38,77,34), (-546,592,34,122,44),
        (-753,-236,78,40,40), (-705,106,72,26,35), (-663,611,64,37,32),
        (-1065,-94,96,43,42), (-1126,204,78,54,39), (-1332,813,62,78,25),
        (-1688,92,78,75,30), (-1885,630,66,89,28), (-2196,556,73,90,24),
        (228,-459,124,34,43), (333,-573,72,30,31), (797,-589,61,48,32),
        (1096,-562,98,38,39), (150,-752,100,35,28), (-169,-882,89,47,32),
        (167,812,89,42,28), (756,818,76,59,33), (1045,746,95,58,33),
    ):
        district.grove(x, y, rx, ry, count, (5.4, 12.8))


def build(c):
    sc = collection('15 · 校外环境（示意）')
    sc['说明'] = '近校区沿用道路与建筑位置，西南补充厂院、林带及田块。远处为双流平原景观示意。'
    _base(sc)
    district = _District(sc)
    _streets(district)
    _edge_compounds(district)
    _neighborhoods(district)
    _plain(district)
    district.finish()
