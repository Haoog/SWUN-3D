"""Small-scale activity, perimeter footpaths, lighting and shadow-casting details."""
import math,random
import math
from math import pi, sin, cos, tau, hypot, atan2
from geo import G, make_mesh, link, collection
import mobility
import corridor
import treelayout

from students import people

LAMP_METAL = '#2E373B'
LAMP_BASE = '#3A4245'
LAMP_GLOW = '#EAE6D6'
MAGNOLIA_POLE = '#B8BEBF'
MAGNOLIA_BASE = '#545B5E'
MAGNOLIA_SHADE = '#F1EDE2'


def _frustum(g, x, y, z0, h, r0, r1, col, n=10):
    vertices = [(x + r * cos(tau * (i + .5) / n), y + r * sin(tau * (i + .5) / n), z)
                for z, r in ((z0, r0), (z0 + h, r1)) for i in range(n)]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    g.mesh(vertices, faces, col)


def lamp(g,variant):
    post='#52605C'
    if variant==1:
        g.cyl((0,0,.29),.13,.56,'#717372',8)
        g.cyl((0,0,2.36),.066,4.42,post,8)
        for i in (-1,1):
            g.beam((0,0,3.9),(.21*i,0,4.2),.05,post)
            g.cyl((.21*i,0,4.4),.111,.42,'#F8ECD1',8)
            g.cyl((.21*i,0,4.63),.149,.078,post,8)
        g.ell((0,0,4.75),(.12,.12,.24),'#F6E6C5')
    elif variant==0:
        g.cyl((0,0,3.27),.075,6.54,post,9)
        g.cyl((0,0,.31),.169,.59,'#A9A598',8)
        g.beam((0,0,6.09),(1.3,0,6.87),.059,post)
        g.box((1.38,0,6.85),(.71,.3,.12),post)
        g.box((1.39,0,6.765),(.65,.27,.06),'#F3EBD5')
    if variant==2:
        g.cyl((0,0,.175),.19,.35,LAMP_BASE,8)
        g.beam((0,0,.35),(0,0,2.45),.095,LAMP_METAL,6)
        g.beam((0,0,2.45),(0,0,4.55),.080,LAMP_METAL,6)
        g.beam((0,0,4.55),(0,0,6.6),.065,LAMP_METAL,6)
        arm=[(0,0,6.6),(.25,0,7.05),(.55,0,7.24),(.85,0,7.35),(1.2,0,7.39),(1.55,0,7.42)]
        for a,b in zip(arm,arm[1:]):
            g.beam(a,b,.044,LAMP_METAL,6)
        g.box((1.58,0,7.40),(.72,.28,.11),LAMP_METAL)
        g.box((1.58,0,7.333),(.64,.24,.018),LAMP_GLOW)
    elif variant==3:
        g.cyl((0,0,.35),.34,.70,MAGNOLIA_BASE,10)
        g.cyl((0,0,.78),.26,.16,MAGNOLIA_BASE,10)
        g.beam((0,0,.86),(0,0,4.6),.14,MAGNOLIA_POLE,10)
        g.beam((0,0,4.6),(0,0,8.1),.10,MAGNOLIA_POLE,10)
        g.beam((0,0,7.3),(0,0,8.45),.075,MAGNOLIA_POLE,8)
        for k in range(5):
            a=tau*k/5+.3
            p0=(.10*cos(a),.10*sin(a),7.55)
            p1=(.58*cos(a),.58*sin(a),8.85)
            p2=(1.02*cos(a),1.02*sin(a),9.62)
            g.beam(p0,p1,.055,MAGNOLIA_POLE,6)
            g.beam(p1,p2,.042,MAGNOLIA_POLE,6)
            _frustum(g,p2[0],p2[1],9.56,.09,.12,.22,MAGNOLIA_BASE,8)
            _frustum(g,p2[0],p2[1],9.62,.85,.22,.48,MAGNOLIA_SHADE,10)


_LAMP_MESH_CACHE = {}


def lamp_mesh(variant):
    if variant not in _LAMP_MESH_CACHE:
        h = G()
        lamp(h, variant)
        mesh_name = '入口枝形路灯_3' if variant == 3 else '校园路灯_' + str(variant)
        _LAMP_MESH_CACHE[variant] = make_mesh(mesh_name, h.v, h.f, h.c)
    return _LAMP_MESH_CACHE[variant]


def _register_spot(c, x, y, r):
    spots = list(getattr(c, '_furniture_spots', ()))
    if not any(hypot(x - sx, y - sy) < .5 for sx, sy, _ in spots):
        spots.append((x, y, r))
    c._furniture_spots = spots


def place_lamp(c, variant, x, y, angle=0.0, z=.03):
    ob = link(c.c[12], '校园路灯', lamp_mesh(variant), (x, y, z), angle)
    _register_spot(c, x, y, .6 if variant != 3 else .9)
    pts = list(getattr(c, '_details_lamp_positions', ()))
    pts.append((round(x, 3), round(y, 3), variant))
    c._details_lamp_positions = pts
    return ob


def _seg_dist(x, y, a, b):
    ux, uy = b[0] - a[0], b[1] - a[1]
    l2 = ux * ux + uy * uy
    t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((x - a[0]) * ux + (y - a[1]) * uy) / l2))
    return hypot(x - (a[0] + t * ux), y - (a[1] + t * uy))


def _sidewalk_loop(x, south, north, radius):
    pts = []
    for y, angle, nxt in ((north, 0.0, south), (south, pi, north)):
        for j in range(7):
            a = angle + j * pi / 6
            pts.append((x + radius * cos(a), y + radius * sin(a)))
        steps = int(math.ceil(abs(nxt - y) / 2.5))
        for j in range(1, steps):
            pts.append((x - radius * cos(angle), y + (nxt - y) * j / steps))
    return pts


def walk_polylines():
    """Centreline polylines matching atlas/src/walkers.js routes for body-ray clearance."""
    import lake
    polys = [
        [(410.3, 121.3), (412, 117.74), (427, 117.52), (452, 117.50), (478, 117.85), (501, 117.76),
         (510, 119.04), (518, 119.35), (526, 118.31), (540, 117.52), (546.00, 118.21), (547.55, 122.25),
         (544.75, 126.05), (531, 126.51), (521, 124.83), (513, 124.86), (500, 126.37), (484, 126.62),
         (462, 126.55), (437, 126.21), (416, 126.27), (411.8, 125.18)],
        _sidewalk_loop(596.4, -96.1, -73.1, 1.02),
        _sidewalk_loop(620.65, -95.55, -70.8, 1.12),
        _sidewalk_loop(586.47, -170.4, -150.1, 1.08),
        _sidewalk_loop(623.92, -171.8, -149.5, 1.06),
        [(px + lake.LAKE_ORIGIN[0], py + lake.LAKE_ORIGIN[1]) for px, py in lake.walk_centerline()],
    ]
    segs = []
    for poly in polys:
        n = len(poly)
        for i in range(n):
            segs.append((poly[i], poly[(i + 1) % n]))
    return segs


def scene_obbs(c):
    obbs = []
    for b in c.stats:
        if 'width' in b and 'depth' in b and 'orientation' in b:
            if b['name'] in ('南大门', '梦云湖'):
                continue
            obbs.append((b['center'][0], b['center'][1], b['width'], b['depth'], b['orientation']))
    for item in c.rectangles:
        name, x, y, w, d = item[:5]
        obbs.append((x, y, w, d, 0.0))
    return obbs


_BIKE_ANCHORS = [(300, 100), (363, 100), (262, 97), (121, 105), (231, 98),
                 (366, -110), (341, 28.3), (722, 192), (658, 12), (731, 35)]
_EASTGATE_LAMPS = [(836 + dx, 122 + (dy if dx != 8 else dy * 27.17 / 27.49)) for dx in (-23, -9, 8) for dy in (27.49, -27.49)]
_AVENUE_CROWN_XY = ([(x, -117 + side) for side in (-5.29, 6.02)
                     for x in list(range(99, 237, 28)) + list(range(263, 401, 28)) + [419, 450, 478, 517, 549, 570, 587, 623, 646, 686, 725, 752, 797]]
                    + [(x, 22 + side) for side in (-6.4, 5.77) for x in (260, 283, 307, 353, 377, 412, 442, 472, 502, 523, 580, 610, 644)])


def street_lamp_ok(c, x, y, patches, obbs, walk_segs, own_patch=None, avoid_crown=True):
    if treelayout.dist_to_asphalt(x, y, patches) < .55:
        return False
    for a, b in walk_segs:
        if _seg_dist(x, y, a, b) < 1.55:
            return False
    for obb in obbs:
        if treelayout.obb_dist(x, y, obb) < 1.0:
            return False
    ux0, uy0 = (own_patch['ux'], own_patch['uy']) if own_patch else (1.0, 0.0)
    for p in patches:
        a = (p['cx'] - p['ux'] * p['l'] * .5, p['cy'] - p['uy'] * p['l'] * .5)
        b = (p['cx'] + p['ux'] * p['l'] * .5, p['cy'] + p['uy'] * p['l'] * .5)
        cross = abs(ux0 * p['uy'] - uy0 * p['ux'])
        if cross > .22:
            if _seg_dist(x, y, a, b) < p['w'] * .5 + 6.0:
                return False
        elif own_patch is None or p is not own_patch:
            # Parallel nearby carriageway curb within 1m of pole.
            if _seg_dist(x, y, a, b) < p['w'] * .5 + .45:
                return False
    for a, b, w in c.paths:
        pad = .3 if w <= 7.0 else -2.2
        if _seg_dist(x, y, a, b) < w * .5 + pad:
            return False
    for bx, by in _BIKE_ANCHORS:
        if abs(x - (bx + 3.1)) < 5.2 and abs(y - by) < 1.9:
            return False
    for fx, fy in _EASTGATE_LAMPS + (list(_AVENUE_CROWN_XY) if avoid_crown else []):
        if hypot(x - fx, y - fy) < 2.6:
            return False
    return True


def _place_general_lamps(c, obbs, walk_segs):
    patches = treelayout.asphalt_patches(c)
    placed_xy = []
    placed = []
    eligible = []
    for p in patches:
        if p['w'] < 4.5 or p['l'] < 30.0:
            continue
        cx, cy = p['cx'], p['cy']
        if abs(cx - 329) < 236 and abs(cy - 122) < 15:
            continue
        # Ceremonial avenues y=-117 and y=22 already carry three-branch crown lamps.
        if abs(p['uy']) < .25 and (abs(cy + 117) < 2.5 or abs(cy - 22) < 2.5):
            continue
        if abs(cy - 22) < 15 and abs(p['ux']) < .25 and 230 < cx < 690:
            # Keep crossings along y=22 corridor light rather than doubled rows.
            pass
        eligible.append(p)
    eligible.sort(key=lambda p: (round(p['cx'], 1), round(p['cy'], 1), round(p['angle'], 2)))
    for idx, p in enumerate(eligible):
        cx, cy, ux, uy = p['cx'], p['cy'], p['ux'], p['uy']
        hl, hw = p['l'] * .5, p['w'] * .5
        end_margin = max(15.0, hw + 6.0)
        s = -hl + end_margin + (idx % 3) * 4.0
        j = 0
        while s <= hl - end_margin:
            side = 1 if (j + idx) % 2 == 0 else -1
            nx, ny = -uy * side, ux * side
            x = cx + ux * s + nx * (hw + 1.0)
            y = cy + uy * s + ny * (hw + 1.0)
            if street_lamp_ok(c, x, y, patches, obbs, walk_segs, own_patch=p):
                if all(hypot(x - lx, y - ly) >= 12.0 for lx, ly in placed_xy):
                    ang = atan2(-ny, -nx)
                    place_lamp(c, 2, x, y, ang, .03)
                    placed_xy.append((x, y))
                    placed.append((round(x, 2), round(y, 2), round(ang, 3)))
            j += 1
            s += 28 + (j + idx) % 5
    # A few node lamps on the ceremonial square (not rows of variant 1 globes).
    plaza_nodes = []
    for x, y in ((588.0, -112.0), (622.0, -112.0), (588.0, -64.0), (622.0, -64.0),
                 (556.0, -52.0), (654.0, -52.0), (562.0, -112.0), (648.0, -112.0),
                 (574.0, -52.0), (636.0, -52.0)):
        if street_lamp_ok(c, x, y, patches, obbs, walk_segs) and all(hypot(x - lx, y - ly) >= 10.0 for lx, ly in placed_xy):
            # Point arm away from square centre (605, -85) roughly along square edge.
            ang = 0.0 if x < 605 else pi
            place_lamp(c, 2, x, y, ang, .03)
            placed_xy.append((x, y))
            plaza_nodes.append((x, y))
    return placed, plaza_nodes


def _dajian_y(x):
    from plan import S
    verge = [(px, py) for px, py in S[6:14]]
    for (x0, y0), (x1, y1) in zip(verge, verge[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return y0 + (y1 - y0) * t
    return None


def _place_magnolia_lamps(c, obbs, walk_segs):
    patches = treelayout.asphalt_patches(c)
    placed_xy = []
    placed = []

    def try_one(x, y, on_apron=False):
        if any(hypot(x - lx, y - ly) < 7.0 for lx, ly in placed_xy):
            return False
        if not on_apron:
            if treelayout.dist_to_asphalt(x, y, patches) < .8:
                return False
        else:
            # On paved forecourt apron, never on adjacent y=-117 or Dajian asphalt.
            if treelayout.dist_to_asphalt(x, y, [p for p in patches if not (567 < p['cx'] < 643 and -208 < p['cy'] < -180)]) < .8:
                return False
        for a, b in walk_segs:
            if _seg_dist(x, y, a, b) < 2.0:
                return False
        for obb in obbs:
            if treelayout.obb_dist(x, y, obb) < 1.2:
                return False
        for a, b, w in c.paths:
            if w <= 7.0 and _seg_dist(x, y, a, b) < w * .5 + .6:
                return False
        place_lamp(c, 3, x, y, 0.0, .05)
        placed_xy.append((x, y))
        placed.append((round(x, 2), round(y, 2)))
        return True

    # 1. South gate forecourt flanks (strictly outside main passage x in [596, 614]).
    # Leave iron-horse boxes (x in [578,596] and [614,632], y in [-206,-195]) clear.
    forecourt_candidates = [
        (570.5, -188.0), (639.5, -188.0), (569.5, -196.5), (640.5, -196.5),
        (572.5, -203.0), (637.5, -203.0), (581.0, -189.5), (629.0, -189.5),
    ]
    for x, y in forecourt_candidates:
        if abs(x - 605) < 19:
            continue
        if 578.0 <= x <= 596.0 and -206.5 <= y <= -195.0:
            continue
        if 614.0 <= x <= 632.0 and -206.5 <= y <= -195.0:
            continue
        try_one(x, y, on_apron=(y > -207.5))

    # 2. Dajian Road landscape verge (between carriageway asphalt and cityline).
    for x in (-150, -115, -40, 0, 40, 130, 170, 210, 250, 290, 330, 420, 460, 500, 680, 720, 760):
        ys = _dajian_y(x)
        if ys is None:
            continue
        y = ys - 29.0
        # Check asphalt of other roads/paths and buildings via generic guard.
        if treelayout.dist_to_asphalt(x, y, patches) < 1.0:
            continue
        if any(_seg_dist(x, y, a, b) < 1.5 for a, b in walk_segs):
            continue
        if any(treelayout.obb_dist(x, y, obb) < 1.2 for obb in obbs):
            continue
        try_one(x, y, on_apron=False)
    return placed


def decorate(c):
    r=random.Random(284)
    assets={}
    def place(fn,label,x,y,angle,variant,z=.07,scale=1.):
        key=(fn,variant)
        if key not in assets:
            h=G()
            fn(h,variant)
            assets[key]=make_mesh(label+'_'+str(variant),h.v,h.f,h.c)
        return link(c.c[12],label,assets[key],(x,y,z),angle,(scale,)*3)
    def walk(x,y,z,angle=None,v=None):
        return place(people,'行人',x,y,angle if angle is not None else r.random()*tau,v if v is not None else r.randrange(8),z,r.uniform(.92,1.06))
    for x,y in [(328,-45),(328.9,-45.5),(337,-47),(334.2,-41.9),(335,-42),(330.08,-29),(353,-45.8),(372,-45.63),(328.3,-65),(327.12,-72.3),(327.76,-72.1)]:
        walk(x,y,1.005)
    for x,y in [(589,-190),(588,-191),(620,-189),(621,-188),(619,-194),(616.8,-195),(619.1,-191),(590,-199),(591,-200),(586,-193),(588.2,-175.05),(589,-175.1),(619,-164),(619.5,-165),(620,-155),(589,-196.3),(619,-198.1),(590,-199.7)]:
        walk(x,y,.037)
    for _ in range(25):
        x=r.uniform(595,624); y=r.uniform(-98,-39)
        if -99<y<-67 and (abs(x-596.4)<2.66 or abs(x-620.65)<2.78): continue
        if hypot(x-605,y+62)>7 and not(abs(x-605)<12 and -70<y<-53) and hypot(x-622.6,y+53.5)>4.2:walk(x,y,.072)
    for i in range(24):
        x=r.uniform(283,378)
        if abs(x-331)>3:walk(x, r.uniform(29,33),.024)
    for i in range(14):
        walk(r.uniform(292,370),r.uniform(42.5,45.5),.75)
    for i in range(39):
        x,y=r.uniform(407,556),r.uniform(118.85,125.15)
        walk(x,y,.057+.375*min(1,max(0,(5.24-abs(x-517))/3.2)))
    for i in range(26):
        walk(r.uniform(111,389),r.choice((118,126,184)),.07)
    for x,y in [(300,100),(363,100),(262,97),(121,105),(231,98),(366,-110),(341,28.3),(722,192),(658,12),(731,35)]:
        for j in range(9):
            place(mobility.bike,'共享单车',x+j*.78,y,pi*.54+r.uniform(-.074,.074),j%4,.06)
    for a,b,w in c.paths:
        if w<10 or w>21:continue
        dx=b[0]-a[0];dy=b[1]-a[1];length=hypot(dx,dy)
        u=dx/length;v=dy/length
        for j in range(14,int(length)-10,37):
            x=a[0]+u*j+v*(w*.5-1.6);y=a[1]+v*j-u*(w*.5-1.6)
            if abs(y-122)<15:continue
            walk(x,y,.041,atan2(dy,dx))
    for x,y,a in [(613.2,-159,pi/2),(596.7,-133,-pi/2),(636,-225,0),(569,-215,pi),(731,98,0),(735,143,pi),
                  (305,19.7,0),(359,24.3,pi),(404.9,-78,pi/2),(401.1,8,-pi/2),(544,-119,0),
                  (480,-114.8,pi),(696,-119,0),(558,-215,pi),(670,-223,0),(510,-217,0),
                  (152,-115,pi),(87.9,-64,-pi/2),(167,138.2,pi),(291,182.3,0),
                  (673.8,-83,pi/2),(734,184,0),(23,97,0),(-113,147,pi),(335,-212,0)]:
        place(mobility.car,'小汽车',x,y,a,r.randrange(4),.048)
    for x,y in ((601,115),(625,125),(723,131),(832,118),(-58,125),(18,115)):
        z=corridor.height(x)
        place(mobility.car,'下穿道车辆',x,y,pi if y>122 else 0,r.randrange(4),z+.023)
    # Scene-specific street lighting: dark single-arm lamps on general roads,
    # magnolia lamps outside the south gate and on the Dajian landscape belt.
    obbs = scene_obbs(c)
    walk_segs = walk_polylines()
    general_lamps, plaza_lamps = _place_general_lamps(c, obbs, walk_segs)
    magnolia_lamps = _place_magnolia_lamps(c, obbs, walk_segs)
    c._details_lamp_stats = {
        'variant2_general': general_lamps,
        'variant2_plaza_nodes': plaza_lamps,
        'variant3_magnolia': magnolia_lamps,
        'variant1_placed': 0,
    }
    g=c.detail;g.group('入口街景')
    # Main drive leads up to the open campus square.
    for x in (590,620):
        for y in (-168,-156,-144,-133):
            g.cyl((x,y,.31),.42,.57,'#A89C8A',10)
            g.ell((x,y,.87),(.56,.56,.47),'#527D3A')
    for x in (584,627):
        for y in (-128,-121):
            g.cyl((x,y,.29),.34,.56,'#C3A67C')
            g.ell((x,y,.67),(.45,.45,.34),'#AA4257')
    import streetfurniture
    streetfurniture.build(c)

def _distance(x,y,a,b):
    u=b[0]-a[0];v=b[1]-a[1]
    t=min(1,max(0,((x-a[0])*u+(y-a[1])*v)/(u*u+v*v)))
    return hypot(x-a[0]-t*u,y-a[1]-t*v)

def promenades(c):
    """Unmeasured secondary routes fill the residential groups and the entrance gardens."""
    from plan import strip
    g=c.street;g.group('步道 · 推算')
    def path(pts,w=3.0,color='#CBC5B4'):
        for a,b in zip(pts,pts[1:]):
            strip(g,a,b,w,.029+.000007*len(c.paths),color,.06)
            c.paths.append((a,b,w))
            g.cyl((*b,-.002),w*.50,.067,color,12)
    path([(-90,-144),(-99,-117),(-99,95),(88,95)],4)
    for y in (-137,-65,9,80):path([(-202,y),(-99,y)])
    path([(-206,-148),(-208,-57),(-198,57),(-193,73),(-142,84)],4)
    path([(-90,-100),(-60,-100),(67,-100),(90,-100)])
    path([(67,-100),(67,90)])
    path([(-77,-100),(-77,72),(-72,95)])
    path([(97,-101),(244,-101)])
    path([(90,-33),(173,-33)])
    path([(177,4),(243,4)])
    path([(91,37),(237,37)])
    path([(412,-102),(549,-102),(578,-100)])
    path([(417,-117),(430,-140),(469,-143),(515,-137),(567,-138)],2.8)
    path([(420,-179),(483,-169),(510,-177),(556,-176)],2.1)
    path([(661,-137),(692,-162),(742,-142),(786,-149),(816,-161)],3.3)
    path([(679,-117),(710,-137),(760,-164),(812,-179)],2.8)
    path([(679,-116),(679,28),(672,28)],3)
    path([(324,350),(335,334),(354,333)],5)
    path([(275,419),(315,449),(345,469),(386,469),(392,442),(401,416),(401,382),(476,320),(526,317)],4.3)
    path([(277,417),(271,442),(312,460),(321,450),(388,419),(429,345)],3)
    # Former (398,313)-(398,288)-(389,248) estimate is superseded by C36/C37 asphalt lanes with sidewalks.
    path([(177,314),(180,333),(230,334),(249,337)],3.5)
    path([(-139,190),(-136,163),(-130,153),(-100,151),(-78,151)],4)
    path([(8,445),(12,453),(28,492),(44,510)],3.5)
    path([(55,514),(62,516)],3.5)
    path([(72,504),(58.28,514.33),(71.35,538.04),(78,563),(102,587),(126,587),(164,571)],4)
    path([(165,575),(195,562),(216,583)],3)
    path([(300,452),(285,446),(274,423),(260,402)],3)
    path([(175,633),(226,590),(249,552),(276,548),(310,511),(329,500),(345,478)],3.6)
    path([(283,546),(311,567),(350,570),(389,531),(385,515),(386,493),(386,469)],4)
    path([(345,567),(376,580),(409,573),(443,557),(451,518),(446,478),(445,441),(438,404),(466,353),(499,324)],3.6)
    path([(417,576),(445,584),(462,618),(516,605),(544,575),(539,528),(548,455),(515,408),(537,380),(737,380),(758,348)],3)
    path([(441,396),(501,400),(540,381)])
    path([(544,319),(522,320),(499,324),(466,319),(460,300),(489,266),(532,251)])
    path([(540,316),(568,318),(684,318),(733,321)])
    path([(540,260),(517,270),(498,267),(503,226),(499,208),(531,190)],3.1)
    path([(391,206),(417,199),(477,199),(514,200),(538,185)])
    path([(841,113-23),(861,73),(869,29)],3)
