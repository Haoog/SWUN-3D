"""Repeated fixtures and paving on the two south campus avenues.

Lamp geometry based on the southern plaza photograph and campus scenes
16511494 and 16511499. Permanent features rather than festival banners.
"""
from math import pi, sin, cos, tau, hypot, atan2
from geo import G, make_mesh, link, sidefaces
INK='#22292C'; BRONZE='#4B4438'; BRASS='#5D5140'; BASE='#4F5554'
AMBER='#EAE3D1'

# Six legacy crosswalk centres reserved by plan.py EXTERNAL_CROSSWALK_CENTERS.
EXTERNAL_CROSSWALK_X = (398.1, 465., 542.7, 664.52, 679.2, 814.35)

def _flare(g,x,y,z,h,r1,r2,col,n=8):
    vertices=[(x+r*cos(tau*(i+.5)/n),y+r*sin(tau*(i+.5)/n),a)
              for a,r in ((z,r1),(z+h,r2)) for i in range(n)]
    g.mesh(vertices,sidefaces(n),col)

def _crown(g):
    # Stepped cast-iron base and fluted shaft. Opposite rising S arms.
    for z,h,r,col in ((.161,.276,.224,BASE),(.346,.109,.198,INK),
                      (.556,.366,.157,INK),(.739,.089,.169,BRONZE),
                      (2.384,3.26,.081,INK),(3.837,.062,.138,BRASS),
                      (3.948,.162,.119,BRONZE),(4.113,.13,.079,BRASS)):
        g.cyl((0,0,z),r,h,col,10)
    _flare(g,0,0,.766,.19,.136,.091,INK)
    _flare(g,0,0,3.798,.175,.094,.179,BRONZE)
    _flare(g,0,0,4.166,.178,.091,.141,BRASS)
    for s in (-1,1):
        def arc(profile,w):
            p=[(0,s*y,z) for y,z in profile]
            for a,b in zip(p,p[1:]):g.beam(a,b,w,BRONZE,6)
        arc([(.043,4.389),(.21,4.445),(.268,4.392),(.342,4.275),(.453,4.151),
             (.577,4.098),(.663,4.129),(.723,4.235),(.724,4.345)],.036)
        arc([(.056,4.154),(.225,4.256),(.29,4.321),(.355,4.302),(.39,4.23)],.026)
        g.ell((0,s*.562,4.092),(.058,.074,.053),BRASS,7,3)
    for i in (-1,0,1):
        y=.727*i;z=4.307 if i else 4.715
        if not i:g.cyl((0,0,4.467),.065,.49,BRONZE,8)
        k=.88
        def hp(dz):
            return z+dz*k
        def hr(dr):
            return dr*k
        g.cyl((0,y,z),hr(.134),hr(.084),BRONZE,6)
        _flare(g,0,y,hp(.039),hr(.427),hr(.126),hr(.222),AMBER,6)
        for j in range(6):
            a=(j+.5)*tau/6
            g.beam((hr(.126)*cos(a),y+hr(.126)*sin(a),hp(.044)),
                   (hr(.225)*cos(a),y+hr(.225)*sin(a),hp(.469)),
                   hr(.012),BRONZE,5)
        g.cyl((0,y,hp(.47)),hr(.241),hr(.062),BRONZE,6)
        _flare(g,0,y,hp(.50),hr(.165),hr(.263),hr(.061),BASE,6)
        g.cyl((0,y,hp(.664)),hr(.076),hr(.051),BRASS,8)
        g.ell((0,y,hp(.719)),(hr(.043),hr(.043),hr(.063)),BRASS,7,4)

def _bin(g):
    g.box((0,0,.094),(1.10,.543,.153),'#373B3D')
    for s in (-1,1):
        x=s*.254
        g.box((x,0,.466),(.458,.497,.667),'#2B4940')
        g.box((x,0,.995),(.518,.582,.096),'#485450')
        g.box((x,.142,.838),(.256,.097,.249),INK)
        g.box((x,-.251,.653),(.117,.018,.093),'#859C93')
        g.box((x,-.253,.568),(.143,.012,.016),'#8EABA2')
    g.box((0,0,.467),(.062,.52,.722),INK)

def _cone(g):
    g.box((0,0,.069),(.392,.384,.068),INK)
    for k in range(6):
        _flare(g,0,0,.102+k*.092,.094,.146-k*.019,.127-k*.019,
               '#D66D39' if k in (0,2,3,5) else '#F4E7D4',8)
    g.cyl((0,0,.665),.045,.039,'#434846',8)

def _markings(g, c=None):
    avenue_top = .07
    if c is not None:
        import treelayout
        for p in treelayout.asphalt_patches(c):
            if abs(p['cy'] + 117) < .5 and abs(p['uy']) < .05 and p['l'] > 100:
                avenue_top = p['z']
                break
    g.group('斑马线')
    state = {'grid': {}, 'accepted': []}
    existing = _existing_crosswalk_centers(c) if c is not None else []
    for x, y in existing:
        state['grid'].setdefault((int(x // 4), int(y // 4)), []).append((x, y))
    cw_drawn = []
    for x in EXTERNAL_CROSSWALK_X:
        if crosswalk(g, x, -117.0, 0.0, 7.5, 3.0, avenue_top, state):
            cw_drawn.append((round(x, 2), -117.0))
    g.group('金杏大道 · 路口标线')
    arrow_local = ((-2.1, -.16), (.55, -.16), (.55, -.55), (2.1, 0),
                   (.55, .55), (.55, .16), (-2.1, .16))
    for s in (-1, 1):
        lane_y = -117 + s * 2.0
        tx = -s
        x_stop = 662.3 if s == -1 else 681.55
        x_arr = 656.5 if s == -1 else 687.35
        g.box((x_stop, lane_y, avenue_top + .005), (.24, 3.6, .012), '#EAE8DF')
        ca, sa = tx, 0.0
        pts = [(x_arr + a * ca - b * sa, lane_y + a * sa + b * ca) for a, b in arrow_local]
        g.poly(pts, avenue_top + .001, avenue_top + .012, '#EAE8DF')
    g.box((671.5, -117, avenue_top + .005), (3.0, .14, .012), '#E5C76B')
    # Granite sidewalks have narrow brick-coloured cross joints at tree spacing.
    g.group('林荫道 · 石板铺装与砖红分缝')
    for y,x0,x1,d in ((-117,100,818,4.5),(22,256,665,5)):
        for x in range(x0,x1,6):
            if (y==-117 and (abs(x-605)<28 or abs(x-672)<13 or abs(x-403)<8 or abs(x-537)<8)
                or y==22 and (abs(x-331)<11 or abs(x-559)<8 or abs(x-395)<9 or abs(x-537)<7)):
                continue
            for s in (-1,1):
                g.box((x,y+s*(d+.98),.05),(.198,1.66,.014),'#986550')

    return cw_drawn, len(existing)

def _bench(g):
    """Deep walnut slat bench with dark cast-iron frame (1.8 x .55 x .82m)."""
    wood='#6E4E38'; iron='#2F3637'
    for j in (-1,0,1):
        g.box((0,j*.16,.44),(1.80,.13,.035),wood)
    for k in range(3):
        g.box((0,-.245,.56+k*.11),(1.80,.032,.085),wood)
    for x in (-.78,.78):
        g.box((x,.19,.21),(.05,.05,.42),iron)
        g.box((x,-.22,.36),(.05,.05,.72),iron)
        g.box((x,0,.39),(.05,.48,.04),iron)
        g.box((x,-.02,.64),(.05,.46,.035),iron)
        g.box((x,.18,.53),(.04,.04,.22),iron)


def _seg_dist(x, y, a, b):
    ux, uy = b[0] - a[0], b[1] - a[1]
    l2 = ux * ux + uy * uy
    t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((x - a[0]) * ux + (y - a[1]) * uy) / l2))
    return hypot(x - (a[0] + t * ux), y - (a[1] + t * uy))


def _existing_crosswalk_centers(c):
    centers = [(float(it[0]), float(it[1])) for it in getattr(c, 'crosswalks_drawn', ())]
    for gname, part in c.street.parts.items():
        if '斑马线' not in gname or not part:
            continue
        v, f = part[0], part[1]
        for face in f:
            if len(face) != 4:
                continue
            pts = [v[i] for i in face]
            if abs(pts[0][2] - pts[1][2]) < 1e-6 and abs(pts[1][2] - pts[2][2]) < 1e-6:
                cx = sum(p[0] for p in pts) * .25
                cy = sum(p[1] for p in pts) * .25
                if not any(hypot(cx - ox, cy - oy) < .3 for ox, oy in centers):
                    centers.append((cx, cy))
    return centers


def crosswalk(g, cx, cy, road_angle, span, width=3.0, top_z=.07, _state=None):
    """Unified crosswalk matching plan.py spec with 4m hash + <6m centre dedup.

    Stripe length `width` (3.0m) along road direction u=(cos a, sin a), thickness
    .45m along cross-road normal, 1.0m centres over `span`, top at road top+.012m.
    """
    if _state is None:
        _state = {'grid': {}, 'accepted': []}
    cell = (int(cx // 4), int(cy // 4))
    for gx in range(cell[0] - 1, cell[0] + 2):
        for gy in range(cell[1] - 1, cell[1] + 2):
            for ox, oy in _state['grid'].get((gx, gy), ()):
                if hypot(cx - ox, cy - oy) < 6.0:
                    return False
    count = max(1, int((span - .45) // 1.0) + 1)
    sa, ca = sin(road_angle), cos(road_angle)
    for i in range(count):
        off = (i - (count - 1) * .5) * 1.0
        px, py = cx - sa * off, cy + ca * off
        g.box((px, py, top_z + .005), (width, .45, .014), '#EAE8DF', road_angle)
    _state['grid'].setdefault(cell, []).append((cx, cy))
    _state['accepted'].append((round(cx, 2), round(cy, 2)))
    return True


def _curb_furniture(c, existing_bins):
    """Add bins on road-curb outer .5m bands and walnut benches on avenue sidewalks."""
    import treelayout, details, lake
    from plan import inside
    patches = treelayout.asphalt_patches(c)
    obbs = []
    for b in c.stats:
        if 'width' in b and 'depth' in b and 'orientation' in b and b['name'] not in ('南大门', '梦云湖'):
            obbs.append((b['center'][0], b['center'][1], b['width'], b['depth'], b['orientation']))
    for item in c.rectangles:
        _, x, y, w, d = item[:5]
        obbs.append((x, y, w, d, 0.0))
    walk_segs = details.walk_polylines()
    lamps = [(lx, ly) for lx, ly, _ in getattr(c, '_details_lamp_positions', ())]
    lamps += list(details._AVENUE_CROWN_XY) + list(details._EASTGATE_LAMPS)
    tree_pts = [(o.location.x, o.location.y) for o in treelayout.nursery_objects(c)
                if '_bush_' not in o.data.name]
    cw_pts = _existing_crosswalk_centers(c)
    rim = lake._shoreline()
    water = [(x + lake.LAKE_ORIGIN[0], y + lake.LAKE_ORIGIN[1]) for x, y in rim]
    bridge_segs = []
    for b in lake._bridges(rim):
        pts = [b.point(s)[:2] for s in b.stations(1.0)]
        for p0, p1 in zip(pts, pts[1:]):
            bridge_segs.append((p0, p1, b.width))

    bins_new = []
    benches = []
    all_bins = [(float(x), float(y)) for x, y in existing_bins]

    def base_ok(x, y, for_bench=False):
        if not inside(x, y):
            return False
        if treelayout.dist_to_asphalt(x, y, patches) < 0.35:
            return False
        for obb in obbs:
            if treelayout.obb_dist(x, y, obb) < 1.0:
                return False
        for lx, ly in lamps:
            if hypot(x - lx, y - ly) < 2.3:
                return False
        for tx, ty in tree_pts:
            if (x - tx) ** 2 + (y - ty) ** 2 < 1.6 ** 2:
                return False
        for cx, cy in cw_pts:
            if hypot(x - cx, y - cy) < 4.5:
                return False
        for sx, sy in treelayout.SCENIC_STARTS:
            if (x - sx) ** 2 + (y - sy) ** 2 < 6.0 ** 2:
                return False
        for a, b in walk_segs:
            if _seg_dist(x, y, a, b) < (1.6 if for_bench else 1.4):
                return False
        for fx, fy, fr in getattr(c, '_furniture_spots', ()):
            if hypot(x - fx, y - fy) < fr + (1.0 if for_bench else .8):
                return False
        for bx, by in all_bins:
            if hypot(x - bx, y - by) < 2.6:
                return False
        for bx, by, _ in benches:
            if hypot(x - bx, y - by) < 4.0:
                return False
        return True

    def add_bin(x, y, angle):
        if not base_ok(x, y, False):
            return False
        item = (round(x, 2), round(y, 2), round(angle, 4))
        bins_new.append(item)
        all_bins.append((x, y))
        return True

    # 1. 金杏大道 and 银杏大道 curb bands (asphalt half-width + .5m).
    for y_t, hw, side_quota, step, x_start, x_end in (
        (-117.0, 4.5, 8, 52.0, 116.0, 806.0),
        (22.0, 5.0, 6, 46.0, 264.0, 652.0),
    ):
        for side in (1, -1):
            placed_side = 0
            ang = atan2(side * 0.0, side * 1.0)
            x = x_start + (step * .5 if side < 0 else 0.0)
            while x <= x_end:
                skip = (y_t == -117.0 and 560 < x < 650) or (y_t == 22.0 and abs(x - 331) < 12)
                if not skip and placed_side < side_quota:
                    if add_bin(x, y_t + side * (hw + .5), ang):
                        placed_side += 1
                x += step

    # 2. 昆明路 x=403 curb-side bins.
    km_hw = 3.5
    for p in patches:
        if abs(p['ux']) < .1 and abs(p['cx'] - 403.0) < 1.2:
            km_hw = max(km_hw, p['w'] * .5)
    for side in (1, -1):
        cnt = 0
        ang = atan2(0.0, side * -1.0)
        for k in range(10):
            if cnt >= 4:
                break
            y = -104.0 + k * 14.0 + (7.0 if side < 0 else 0.0)
            if add_bin(403.0 + side * (km_hw + .5), y, ang):
                cnt += 1

    # 3. 博识楼南路 corridors (y=142 west and y=143 south approach).
    for y_c, xs in ((142.0, (112.0, 166.0, 214.0)), (143.0, (708.0, 756.0, 798.0))):
        hw = 4.0
        for p in patches:
            if abs(p['uy']) < .1 and abs(p['cy'] - y_c) < .8 and p['l'] > 40:
                hw = p['w'] * .5
                break
        for k, x in enumerate(xs):
            side = 1 if k % 2 == 0 else -1
            add_bin(x, y_c + side * (hw + .5), atan2(side * 0.0, side * 1.0))

    # 4. 湖畔步道外缘 bins (radially outside lake walk loop, clear of bridges/water).
    loop = lake.walk_centerline()
    lake_added = 0
    for i in range(0, len(loop), 2):
        lx, ly = loop[i]
        rad = hypot(lx, ly)
        if rad < 1e-6:
            continue
        dx, dy = lx / rad, ly / rad
        nx_loop, ny_loop = loop[(i + 1) % len(loop)]
        t_ang = atan2(ny_loop - ly, nx_loop - lx)
        for dist in (3.6, 4.6, 5.6):
            wx = lx + lake.LAKE_ORIGIN[0] + dx * dist
            wy = ly + lake.LAKE_ORIGIN[1] + dy * dist
            if treelayout.pt_in_poly(wx, wy, water) or treelayout.poly_dist(wx, wy, water) < 2.5:
                continue
            if any(_seg_dist(wx, wy, a, b) < w * .5 + 1.8 for a, b, w in bridge_segs):
                continue
            if treelayout.dist_to_asphalt(wx, wy, patches) < 1.2:
                continue
            if add_bin(wx, wy, t_ang):
                lake_added += 1
                break
        if lake_added >= 10:
            break

    # Cap additions to <=44 (total bins <=55, within 46-61) via even thinning.
    if len(bins_new) > 44:
        keep_idx = sorted({round(i * (len(bins_new) - 1) / 43.0) for i in range(44)})
        bins_new = [bins_new[i] for i in keep_idx]
        all_bins = [(float(x), float(y)) for x, y in existing_bins] + [(x, y) for x, y, _ in bins_new]

    # Benches on 金杏 / 银杏大道 sidewalks at 35-45m spacing, seat front facing road.
    for y_t, hw, step, x0, x1 in ((-117.0, 4.5, 39.0, 130.0, 800.0), (22.0, 5.0, 43.0, 270.0, 650.0)):
        for side in (1, -1):
            phase = 0.0 if side == 1 else step * .5
            x = x0 + phase
            while x < x1:
                skip = (y_t == -117.0 and 558 < x < 652) or (y_t == 22.0 and abs(x - 331) < 11)
                if not skip:
                    y = y_t + side * (hw + 1.6)
                    ang = atan2(0.0, -side)
                    if base_ok(x, y, True):
                        benches.append((round(x, 2), round(y, 2), round(ang, 4)))
                x += step

    spots = list(getattr(c, '_furniture_spots', ()))
    for x, y, _ in bins_new:
        spots.append((x, y, .8))
    for x, y, _ in benches:
        spots.append((x, y, .8))
    c._furniture_spots = spots
    c._avenue_fixture_stats = {
        'existing_bins': len(existing_bins),
        'new_bins': len(bins_new),
        'new_bin_positions': bins_new,
        'total_bins': len(existing_bins) + len(bins_new),
        'benches': len(benches),
        'bench_positions': benches,
        'lake_bins_added': lake_added,
    }
    return bins_new, benches


def build(c):
    existing_bins = [(326.41, 15.76, pi), (366, 15.73, pi),
                     (556, -111.41, 0), (451, -111.48, 0), (467, -122.33, pi), (645, -111.45, 0), (682, -111.95, 0),
                     (387, 28.1, 0), (704, -111.42, 0), (528, 28.25, 0), (182, -111.76, 0)]
    extra_bins, benches = _curb_furniture(c, [(x, y) for x, y, _ in existing_bins])
    all_bins = [(x, y, a) for x, y, a in existing_bins] + list(extra_bins)
    for name,builder,points in (
        ('金杏大道 · 三枝庭灯',_crown,[(x,-117+side,0) for side in (-5.29,6.02)
         for x in list(range(99,237,28))+list(range(263,401,28))+[419,450,478,517,549,570,587,623,646,686,725,752,797]]),
        ('银杏大道 · 三枝庭灯',_crown,[(x,22+side,0) for side in (-6.4,5.77)
         for x in [260,283,307,353,377,412,442,472,502,523,580,610,644]]),
        ('校园 · 双斗果皮箱',_bin,all_bins),
        ('校园 · 深胡桃木长椅',_bench,list(benches)),
        ('金杏大道 · 南缘路锥',_cone,[(x,-120.86,.163*(j%4)) for j,x in enumerate(
         (654.21,658.56,662.86,665.17,668.27,671.21,674.05,677.16,680.31,683.34,686.33,689.44))])):
        h=G();builder(h)
        mesh=make_mesh(name,h.v,h.f,h.c)
        for x,y,turn in points:link(c.c[12],name,mesh,(x,y,.025),turn)
    cw_drawn, existing_n = _markings(c.street, c)
    c._avenue_fixture_stats['crosswalks_drawn_by_avenues'] = cw_drawn
    c._avenue_fixture_stats['existing_crosswalk_centers_seen'] = existing_n
