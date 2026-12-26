"""Paired east entrances on either side of the grade-separated road.

Read from the northeast entrance of the university tour (scene 16528743).
The campus ground elevations, hut dimensions and planting details are estimates.
"""
from math import sin,cos,pi,tau,hypot
from geo import G
from gate import _chamfered

CENTER=836.,122.
STONE='#B2B2AF'; CAP='#C4C5C2'; DARK='#737875'
PINK='#B8AC9F'; RED='#862F29'; METAL='#464F54'
WHITE='#EBE8DE'; GREEN='#66753B'
WALL='#AAA8A3'

def sill(g,y,width,depth,layers):
    z=.013
    for h,over,col in layers:
        g.poly(_chamfered(0,y,width+over*2,depth+over*2,.058),z,z+h,col)
        z+=h
    return z

def badge(g,x,y,z):
    for r,col,i in ((.566,RED,0),(.543,WHITE,1),(.426,RED,2),(.409,STONE,3)):
        g.beam((x+i*.008,y,z),(x+(i+1)*.008,y,z),r,col,40)
    x+=.036
    arch=[(x,y+i*.066,z+.027-.128*(i/4)**2) for i in range(-4,5)]
    for a,b in zip(arch,arch[1:]):g.beam(a,b,.021,RED,6)
    g.beam((x,y,z-.135),(x,y,z+.271),.024,RED,6)
    for s,ink in ((1,'#496055'),(-1,'#A47E44')):
        g.beam((x,y+s*.056,z+.166),(x,y+s*.056,z+.257),.018,ink,6)
    g.text('1951',(x+.011,y,z-.235),.094,RED,pi/2)
    for a in (-1,1):
        for i in range(4):
            ang=a*(.29+i*.234)
            g.box((x,y+.489*sin(ang),z+.489*cos(ang)),(.013,.039,.036),RED)

def post(g,s,hx=-1.05,hy=None):
    y=15.22*s
    g.group('花岗石高门柱')
    top=sill(g,y,1.96,2.28,[(.21,.227,DARK),(.47,.121,'#8E8B84'),
               (.084,.108,STONE),(7.362,0,STONE),(.053,.018,DARK),
               (.05,.055,CAP),(.053,.031,DARK),(.49,.244,STONE),(.096,.266,CAP)])
    for k in range(11):
        g.box((0,y,.845+k*.655),(1.962,2.282,.013),'#909494')
    g.group('圆徽与竖排校名')
    badge(g,.983,y,7.22)
    for i,ch in enumerate('西南民族大学'):
        g.text(ch,(1.014,y,6.156-.906*i),.857,'#6B3B34',pi/2)
    g.group('侧柱 · 叠石压顶')
    y0=s*27.81
    sill(g,y0,1.385,1.53,[(.26,.159,DARK),(2.87,0,PINK),(.11,.12,CAP),
                            (.12,.205,DARK),(.158,.28,STONE),(1.315,.085,WALL),
                            (.118,.21,CAP),(.108,.284,DARK),(.19,.386,CAP)])
    for q in (-1,1):
        g.box((q*.696,y0,1.61),(.023,1.158,2.39),'#909392')
        g.box((q*.713,y0,1.70),(.018,.808,1.287),'#414C55')
        g.box((q*.729,y0,1.91),(.016,.712,.676),'#C2C5BF')
    # Projecting fixtures and folded gate. Keep a vehicle lane and a
    # pedestrian passage clearly legible on the roofs of both approaches.
    g.group('伸缩门与车道栏杆')
    for y1 in (17.57,24.24):
        y1*=s
        g.box((.22,y1,.678),(.51,.423,1.25),DARK)
        g.box((.35,y1,1.312),(.371,.513,.122),'#889497')
        for h in (.739,.994):g.box((.485,y1,h),(.024,.342,.108),'#D69A42')
    for j in range(7):
        a=s*(16.43+.178*j);b=a+s*.176
        g.box((.15,a,.664),(.294,.069,1.25),'#8F9793')
        for q in (-1,1):
            g.beam((.291,a,.701+q*.363),(.291,b,.701-q*.363),.025,'#596368',6)
    for k in range(3):
        y2=s*(24.44+1.24*k)
        g.box((0,y2,.571),(1.694,.217,1.06),'#6C7679')
        g.box((0,y2,1.126),(1.665,.221,.058),METAL)
        for q in (-.63,.63):
            g.box((q,y2,1.158),(.25,.164,.014),'#89B69B')
        if k<2:
            for a in (.51,-.51):g.beam((a,y2,.134),(a,y2,2.54),.034,METAL)
    g.box((0,25.665*s,2.59),(2.556,3.154,.13),'#919B97')
    # Compact stone guard room abutting the outside pier.
    g.group('侧门灰石值班室')
    if hy is None:
        hy = s * 30.19
    xoff = hx + 1.05
    y2 = hy
    g.box((-1.05 + xoff, y2, 1.439), (4.445, 3.185, 2.878), STONE)
    g.box((-1.1 + xoff, y2, 2.89), (4.754, 3.393, .175), '#636767')
    for j in range(2):
        for x in (-2.11,-.08):
            g.box((x + xoff, y2 + s * (1 if j else -1) * 1.598, 1.627), (1.892, .027, 1.348), '#39525A')
    for dx in (1.18,-3.28):
        g.box((dx + xoff, y2, 1.659), (.08, 2.693, 1.308), '#394E54')
        for k in (-1,0,1):
            g.box((dx + xoff + .044, y2 + .681 * k, 1.659), (.033, .047, 1.311), '#797F7D')

def _box_ok(c, x, y, hw, hd, patches, obbs, asphalt_pad=.5, path_pad=.4, obb_pad=.8):
    import treelayout
    for dx in (-hw, hw):
        for dy in (-hd, hd):
            if treelayout.dist_to_asphalt(x + dx, y + dy, patches) < asphalt_pad:
                return False
    if treelayout.dist_to_asphalt(x, y, patches) < asphalt_pad + .3:
        return False
    for a, b, w in c.paths:
        ux, uy = b[0] - a[0], b[1] - a[1]
        l2 = ux * ux + uy * uy
        t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((x - a[0]) * ux + (y - a[1]) * uy) / l2))
        if ((x - (a[0] + t * ux)) ** 2 + (y - (a[1] + t * uy)) ** 2) ** .5 < w * .5 + path_pad:
            return False
    for obb in obbs:
        if treelayout.obb_dist(x, y, obb) < obb_pad:
            return False
    return True


def _scene_obbs(c):
    obbs = []
    for b in c.stats:
        if 'width' in b and 'depth' in b and 'orientation' in b and b['name'] not in ('南大门', '梦云湖'):
            obbs.append((b['center'][0], b['center'][1], b['width'], b['depth'], b['orientation']))
    for item in c.rectangles:
        _, x, y, w, d = item[:5]
        obbs.append((x, y, w, d, 0.0))
    return obbs


def _brick_bed_local(g, lx, ly, length, angle=0.0):
    """Red-brick low planter strip .9m wide x .55m high with clipped shrub domes."""
    ca, sa = cos(angle), sin(angle)
    def pos(u, v):
        return (lx + u * ca - v * sa, ly + u * sa + v * ca)
    bx, by = pos(0.0, 0.0)
    g.box((bx, by, .275), (length, .90, .55), '#A74635', angle)
    g.box((bx, by, .545), (length - .18, .72, .03), '#4B3E32', angle)
    n = max(2, int(length / 1.15))
    for i in range(n):
        u = -length * .42 + length * .84 * i / max(1, n - 1)
        px, py = pos(u, 0.0)
        r = .50 + .05 * ((i % 3) - 1)  # diameter ~.9-1.1m, within .9-1.2m
        g.ell((px, py, .62), (r, r * .96, .32), '#345C38', 8, 4)


def median(g, s, c=None):
    g.group('红砖花箱与剪形绿篱')
    patches = None
    obbs = None
    if c is not None:
        import treelayout
        patches = treelayout.asphalt_patches(c)
        obbs = _scene_obbs(c)
    for j in range(5):
        x=1.97+j*2.304; y=s*18.984
        if c is not None:
            wx, wy = CENTER[0] + x, CENTER[1] + y
            ok = _box_ok(c, wx, wy, 1.14, .45, patches, obbs)
            if not ok:
                for ny in (y + s * 2.0, y + s * 3.5, y - s * 2.0):
                    if _box_ok(c, wx, CENTER[1] + ny, 1.14, .45, patches, obbs):
                        y = ny
                        ok = True
                        break
            if not ok:
                continue
        g.box((x,y,.275),(2.284,.90,.55),'#A74635')
        g.box((x,y,.55),(2.10,.70,.03),'#4B3E32')
        for k in (-.62, .62):
            g.ell((x+k,y,.64),(.46,.44,.30),'#345C38',8,4)
    # A line of short rails, open at the side gate.
    g.group('入口护栏')
    for j in range(13):
        x=-2-j*2.07
        g.box((x,s*18.355,.569),(.081,.078,.962),METAL)
        for h in (.306,.945):g.box((x-1.034,s*18.355,h),(2.069,.043,.052),'#9FACA9')
        for k in range(8):
            g.box((x-.146-k*.259,s*18.355,.637),(.022,.028,.593),'#C4C9C1')

def _guard_room_site(c, s, patches, obbs):
    import treelayout
    from plan import inside
    tx, ty = CENTER[0] - 1.05, CENTER[1] + s * 36.0
    lamps = [(CENTER[0] + dx, CENTER[1] + yl) for dx in (-23, -9, 8) for yl in (27.49, -27.49)]
    best = None
    for rad in [k * .6 for k in range(0, 31)]:
        ring = [(tx, ty)] if rad == 0 else [(tx + rad * cos(2 * pi * k / 24), ty + rad * sin(2 * pi * k / 24)) for k in range(24)]
        for wx, wy in ring:
            corners = [(wx + dx, wy + dy) for dx in (-2.45, 2.45) for dy in (-1.78, 1.78)]
            if not all(inside(px, py) for px, py in corners):
                continue
            min_da = min(treelayout.dist_to_asphalt(px, py, patches) for px, py in corners)
            if min_da < 2.55:
                continue
            ok = True
            min_pe = 1e9
            for px, py in corners + [(wx, wy)]:
                for a, b, w in c.paths:
                    ux, uy = b[0] - a[0], b[1] - a[1]
                    l2 = ux * ux + uy * uy
                    t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((px - a[0]) * ux + (py - a[1]) * uy) / l2))
                    pe = ((px - (a[0] + t * ux)) ** 2 + (py - (a[1] + t * uy)) ** 2) ** .5 - w * .5
                    min_pe = min(min_pe, pe)
                    if pe < .4:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            for obb in obbs:
                if min(treelayout.obb_dist(px, py, obb) for px, py in corners) < 1.0:
                    ok = False
                    break
            if not ok:
                continue
            if any(hypot(wx - lx, wy - ly) < 3.5 for lx, ly in lamps):
                continue
            return (round(wx, 2), round(wy, 2), round(min_da, 2), round(min_pe, 2))
    return None


def build(c):
    import treelayout
    from plan import inside
    pre_patches = treelayout.asphalt_patches(c)
    pre_obbs = _scene_obbs(c)
    guard_sites = {}
    for s in (1, -1):
        site = _guard_room_site(c, s, pre_patches, pre_obbs)
        guard_sites[s] = site

    g=G(c.c[10],'民大路东口 · 东北门与东南侧入口',(*CENTER,0.))
    for s in (-1,1):
        site = guard_sites[s]
        if site is not None:
            hx, hy = site[0] - CENTER[0], site[1] - CENTER[1]
            post(g, s, hx=hx, hy=hy)
            c.reserve(site[0], site[1], 6.0, 4.6)
        else:
            post(g, s, hx=-1.05, hy=s * 36.0)
        median(g,s,c)
        g.group('入口路灯')
        for x in (-23,-9,8):
            y=s*(27.49 if x!=8 else 27.17)
            g.cyl((x,y,3.669),.076,7.19,METAL,9)
            g.cyl((x,y,.34),.12,.64,DARK,9)
            g.beam((x,y,6.86),(x,y-s*1.99,7.13),.061,METAL)
            g.ell((x,y-s*2.13,7.121),(.18,.484,.121),METAL,10,4)
            g.ell((x,y-s*2.13,7.039),(.14,.414,.059),'#F6E9C9',8,4)
        c.reserve(834,122+s*22,33,21.3)

    patches = treelayout.asphalt_patches(c)
    obbs = _scene_obbs(c)
    guard_xy = [(guard_sites[s][0], guard_sites[s][1]) for s in (1, -1) if guard_sites[s] is not None]
    if len(guard_xy) < 2:
        guard_xy += [(CENTER[0] - 1.05, CENTER[1] + s * 36.0) for s in (1, -1)]

    # Black square tree pits (1.8x1.8m, frame #2A3031 h .12m, soil #4B3E32) with
    # H 12-14m std platanus along verified roadside verge positions.
    g.group('人行道黑方树池')
    pit_pts = []
    north_cands = [(748.0 + k * 9.2, y_try) for y_try in (152.6, 153.3) for k in range(10)]
    south_cands = [(748.0 + k * 9.2, y_try) for y_try in (89.4, 88.7) for k in range(10)]
    for cand_xy in (north_cands, south_cands):
        side_added = 0
        for wx, wy in cand_xy:
            if side_added >= 5:
                break
            if not inside(wx, wy):
                continue
            if treelayout.dist_to_asphalt(wx, wy, patches) < 1.3:
                continue
            if not _box_ok(c, wx, wy, .90, .90, patches, obbs, asphalt_pad=1.2, path_pad=1.45, obb_pad=1.5):
                continue
            if any((wx - gx) ** 2 + (wy - gy) ** 2 < 4.2 ** 2 for gx, gy in guard_xy):
                continue
            if any((wx - px) ** 2 + (wy - py) ** 2 < 5.8 ** 2 for px, py in pit_pts):
                continue
            if any((wx - sx) ** 2 + (wy - sy) ** 2 < 6.0 ** 2 for sx, sy in treelayout.SCENIC_STARTS):
                continue
            pit_pts.append((round(wx, 2), round(wy, 2)))
            side_added += 1

    for idx, (wx, wy) in enumerate(pit_pts):
        lx, ly = wx - CENTER[0], wy - CENTER[1]
        g.box((lx, ly - .85, .09), (1.8, .10, .12), '#2A3031')
        g.box((lx, ly + .85, .09), (1.8, .10, .12), '#2A3031')
        g.box((lx - .85, ly, .09), (.10, 1.6, .12), '#2A3031')
        g.box((lx + .85, ly, .09), (.10, 1.6, .12), '#2A3031')
        g.box((lx, ly, .085), (1.6, 1.6, .10), '#4B3E32')
        h = 12.2 + (idx % 5) * .38
        c.plants.plant(wx, wy, h, kind='platanus', z=.11, lod='std')
        c.reserve(wx, wy, 2.4, 2.4)

    tree_pits = list(getattr(c, 'tree_pits', ()))
    tree_pits.extend((round(x, 2), round(y, 2)) for x, y in pit_pts)
    c.tree_pits = sorted(set(tree_pits))
    extra_prot = set(getattr(c, '_extra_protected_trees', ()))
    extra_prot.update((round(x, 2), round(y, 2)) for x, y in pit_pts)
    c._extra_protected_trees = extra_prot
    spots = list(getattr(c, '_furniture_spots', ()))
    for x, y in pit_pts:
        spots.append((x, y, 1.3))
    c._furniture_spots = spots

    # Roadside segmented red-brick low planter beds (8-14m long pieces) on
    # verified non-asphalt verge bands, avoiding tree pits and guard rooms.
    g.group('路侧红砖低花池带')
    strip_specs = []
    strip_cands = []
    for L in (12.0, 10.0):
        for y_try in (152.3, 153.1):
            for x0 in (812.0, 824.0, 706.0, 720.0, 732.0, 840.0):
                strip_cands.append((x0, y_try, L))
        for y_try in (89.6, 90.3):
            for x0 in (812.0, 824.0, 706.0, 720.0, 732.0, 840.0):
                strip_cands.append((x0, y_try, L))
    for wx, wy, L in strip_cands:
        if len(strip_specs) >= 6:
            break
        if not inside(wx, wy):
            continue
        if treelayout.dist_to_asphalt(wx, wy, patches) < 1.0:
            continue
        # Sample along strip so neither ends nor middle touch asphalt/paths/OBBs.
        clear = True
        for u in (-L * .5, -L * .25, 0.0, L * .25, L * .5):
            sx, sy = wx + u, wy
            if not _box_ok(c, sx, sy, .2, .45, patches, obbs, asphalt_pad=.55, path_pad=.35, obb_pad=.8):
                clear = False
                break
            for px, py in pit_pts:
                if abs(sx - px) < 1.6 and abs(sy - py) < 1.6:
                    clear = False
                    break
            if not clear:
                break
        if not clear:
            continue
        if any(abs(wx - bx) < (L + bL) * .5 + .6 and abs(wy - by) < 1.6 for bx, by, bL in strip_specs):
            continue
        if any((wx - gx) ** 2 + (wy - gy) ** 2 < 5.0 ** 2 for gx, gy in guard_xy):
            continue
        strip_specs.append((round(wx, 2), round(wy, 2), L))

    for wx, wy, L in strip_specs:
        _brick_bed_local(g, wx - CENTER[0], wy - CENTER[1], L, 0.0)
        c.reserve(wx, wy, L + .4, 1.4)
        spots = list(getattr(c, '_furniture_spots', ()))
        for u in (-L * .4, 0.0, L * .4):
            spots.append((wx + u, wy, .9))
        c._furniture_spots = spots

    c._eastgate_stats = {
        'guard_rooms_world_xy': [(guard_sites[s][0], guard_sites[s][1]) for s in (1, -1) if guard_sites[s] is not None],
        'guard_room_clearance': [list(guard_sites[s]) for s in (1, -1) if guard_sites[s] is not None],
        'tree_pit_count': len(pit_pts),
        'tree_pit_positions': pit_pts,
        'tree_pit_species': 'platanus',
        'tree_pit_lod': 'std',
        'planter_strip_count': len(strip_specs),
        'planter_strips': strip_specs,
    }
    g.finish()
