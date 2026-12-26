"""Curated planting belts and late-pass tree clearance.

All coordinates are scene metres. Pure geometry helpers at module level avoid
importing bpy so offline checks can reuse them. Placement functions run after
roads, facilities and commons planting (hooked at the end of groves.enrich and
idempotent if called again by build.py after district/courtyards).
"""
import math
import random
from collections import defaultdict

ASPHALT_HEXES = {
    '#57616A', '#525C62', '#6A7171', '#424D5B', '#586470',
    '#58616A', '#63727A', '#5C6568', '#5B6569',
}

# Verified lakeside outer-ring candidates from /tmp audit plant_proposals.json.
LAKE_RING = (
    (390.0, -23.1), (390.9, -15.9), (391.7, -8.7), (384.6, -7.1), (386.2, 0.4), (377.6, -1.1),
    (368.6, 3.5), (367.1, 10.9), (359.4, 8.2), (351.2, 12.6), (315.2, 9.0), (308.2, 1.6),
    (303.1, -3.5), (297.8, -9.1), (290.2, -9.5), (293.7, -16.7), (285.6, -18.9), (271.2, -58.3),
    (261.9, -61.6), (267.6, -69.7), (264.0, -76.5), (271.7, -78.9), (269.2, -86.8), (276.8, -87.4),
    (275.1, -94.9), (283.3, -94.3), (283.9, -102.1), (292.5, -100.6), (294.6, -109.0), (302.7, -106.8),
    (344.8, -109.7), (353.9, -105.1), (361.0, -107.2), (362.7, -97.5), (370.5, -97.2), (370.4, -87.4),
    (377.8, -86.0), (375.8, -76.7), (383.6, -73.9), (380.5, -65.5), (388.1, -62.5), (385.8, -53.4),
    (394.3, -50.8),
)

KM_PALMS = (
    (396.2, -106), (409.8, -106), (396.2, -94), (409.8, -94), (396.2, -82), (396.2, -70),
    (396.2, -58), (396.2, -46), (409.8, -46), (396.2, -34), (409.8, -34), (396.2, -22),
    (396.2, -10), (396.2, 2), (396.2, 14), (409.8, 14),
)

# Walk starts from atlas places.js plus 720yun camera positions. New trees keep
# clear of these so POI start views and walking arrival tests stay open.
SCENIC_STARTS = (
    (-175.0, -151.0), (-90.0, -35.0), (-60.0, 147.0), (-43.0, -108.0), (-43.0, -92.0), (-43.0, -19.0), (-14.0, 414.0), (4.0, -144.0),
    (10.0, 251.1), (18.0, -178.0), (20.0, -152.0), (27.0, 207.0), (43.0, -19.0), (45.0, 264.0), (54.2, 263.1), (76.0, 465.1),
    (80.0, 250.0), (81.5, 512.0), (90.0, 184.0), (95.0, -185.0), (95.0, -170.0), (95.0, 122.0), (98.0, 340.0), (105.0, 385.0),
    (108.0, 275.0), (110.0, -197.0), (117.0, 505.0), (133.0, -130.0), (133.0, -122.0), (170.0, -168.0), (185.0, 421.0), (204.0, -131.0),
    (204.0, -123.0), (244.0, -15.0), (244.0, 184.0), (244.0, 230.0), (283.0, -130.0), (287.0, 340.0), (297.5, -41.5), (321.0, 141.0),
    (325.2, -87.6), (326.0, -47.0), (326.2, -113.5), (330.0, 20.0), (354.0, 240.0), (356.0, -130.0), (356.0, -122.0), (393.0, 310.0),
    (400.0, -52.0), (405.0, 350.0), (409.0, -159.0), (430.0, 190.0), (431.0, 22.0), (446.0, 235.0), (460.4, 243.0), (470.0, -111.0),
    (470.0, -37.0), (472.3, -40.0), (486.0, 151.0), (495.0, 128.0), (500.0, -117.0), (534.0, -80.0), (534.1, -80.5), (535.0, 122.0),
    (544.0, 122.0), (551.5, 122.0), (557.0, -45.0), (575.0, -107.0), (575.0, 95.0), (591.0, 166.0), (595.8, 65.5), (605.0, -120.0),
    (606.0, -51.0), (606.0, 15.0), (609.0, -80.0), (610.5, -201.0), (611.5, -106.0), (615.0, -117.0), (616.0, -77.0), (622.0, 330.0),
    (623.0, 172.0), (624.0, 217.0), (624.0, 251.0), (650.0, -65.0), (691.0, 238.0), (724.0, 10.0), (728.0, -67.0), (736.0, 12.0),
    (755.0, -135.0), (758.3, 141.4), (779.0, 123.0), (798.0, 123.0), (799.0, -154.2), (828.0, 20.0), (828.0, 34.0), (830.0, -50.0),
    (848.5, 145.1), (850.0, 310.0),
)

STD_BROAD_ZONES = (
    (245.0, 415.0, -122.0, 28.0),     # 梦云湖内外岸
    (382.0, 512.0, 180.0, 305.0),     # 映月潭周边
    (542.0, 668.0, -196.0, 28.0),     # 南门礼仪轴与腾飞广场
    (462.0, 618.0, -42.0, 86.0),      # 南北图书馆近景
    (90.0, 822.0, -132.0, -103.0),    # 金杏大道行道树带
    (240.0, 680.0, 7.0, 37.0),        # 银杏大道行道树带
)

STD_SCENIC_RADIUS = 34.0
NORTH_AUDIT_STARTS = (
    (321.0, 141.0), (486.0, 151.0), (677.0, 140.0),
    (619.5, 238.0), (691.0, 238.0), (27.0, 207.0),
)


def _near_std_scenic(x, y):
    """Keep mature std-LOD crowns around audit/scenic eye points."""
    r2 = STD_SCENIC_RADIUS ** 2
    for sx, sy in SCENIC_STARTS:
        if (x - sx) ** 2 + (y - sy) ** 2 < r2:
            return True
    for sx, sy in NORTH_AUDIT_STARTS:
        if (x - sx) ** 2 + (y - sy) ** 2 < (r2 + 60.0):
            return True
    return False


def seg_dist(x, y, a, b):
    ux, uy = b[0] - a[0], b[1] - a[1]
    l2 = ux * ux + uy * uy
    t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((x - a[0]) * ux + (y - a[1]) * uy) / l2))
    return math.hypot(x - (a[0] + t * ux), y - (a[1] + t * uy))


def pt_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i][0], poly[i][1]
        bx, by = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    return inside


def poly_dist(x, y, poly):
    if pt_in_poly(x, y, poly):
        return 0.0
    return min(seg_dist(x, y, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))


def obb_dist(x, y, obb):
    cx, cy, w, d, angle = obb[:5]
    ca, sa = math.cos(angle), math.sin(angle)
    dx, dy = x - cx, y - cy
    lx = dx * ca + dy * sa
    ly = -dx * sa + dy * ca
    return math.hypot(max(0.0, abs(lx) - w * .5), max(0.0, abs(ly) - d * .5))


def rect_poly(cx, cy, w, d, angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)
    return [(cx + i * w * .5 * ca - j * d * .5 * sa, cy + i * w * .5 * sa + j * d * .5 * ca)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def wall_segment_active(u, v):
    """Match Campus.plazas boundary-wall gate openings."""
    if abs(u[1] - v[1]) == 28:
        return False
    mx, my = (u[0] + v[0]) * .5, (u[1] + v[1]) * .5
    if 557 < mx < 648 and my < -185:
        return False
    if 86 < my < 151 and (mx < 0 or mx > 820):
        return False
    return True


def asphalt_patches(c):
    """Extract visible asphalt surface quads directly from street/base builder faces.

    Uses the asphalt material hex rather than report.paths width (which includes
    sidewalks), and excludes carriageway quads buried below the Minda Road
    pedestrian deck. Works before G.finish() while parts are still populated.
    """
    items = []
    for builder_name in ('street', 'base'):
        builder = getattr(c, builder_name, None)
        parts = getattr(builder, 'parts', None)
        if not parts:
            continue
        for gname, part in parts.items():
            if not part or len(part) < 3:
                continue
            v, f, cols = part
            for fi, face in enumerate(f):
                if len(face) != 4 or fi >= len(cols) or cols[fi].upper() not in ASPHALT_HEXES:
                    continue
                pts = [v[i] for i in face]
                ux, uy, uz = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
                vx, vy, vz = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
                nx = uy * vz - uz * vy
                ny = uz * vx - ux * vz
                nz = ux * vy - uy * vx
                nl = math.hypot(nx, ny, nz)
                if nl < 1e-6 or abs(nz) / nl < 0.9 or nl * .5 < 2.0:
                    continue
                cx = sum(p[0] for p in pts) / 4
                cy = sum(p[1] for p in pts) / 4
                zmean = sum(p[2] for p in pts) / 4
                if 95.65 < cx < 562.35 and 108.72 < cy < 135.28 and zmean < 0.15:
                    continue
                e01 = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
                e12 = math.hypot(pts[2][0] - pts[1][0], pts[2][1] - pts[1][1])
                if e01 >= e12:
                    length, width = e01, e12
                    dx, dy = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
                else:
                    length, width = e12, e01
                    dx, dy = pts[2][0] - pts[1][0], pts[2][1] - pts[1][1]
                ang = math.atan2(dy, dx)
                items.append({
                    'poly': [(p[0], p[1]) for p in pts],
                    'cx': cx, 'cy': cy, 'z': zmean,
                    'l': length, 'w': width, 'angle': ang,
                    'ux': math.cos(ang), 'uy': math.sin(ang),
                })
    # Include already-finished dedicated forecourt asphalt meshes so late-pass
    # clearance and tree avoidance also treat them as visible car asphalt.
    try:
        import bpy
        for ob in bpy.data.objects:
            me = getattr(ob, 'data', None)
            if me is None or '深沥青停车场' not in getattr(me, 'name', ''):
                continue
            best_face = None
            best_z = -1e9
            for poly in me.polygons:
                vs = [me.vertices[vi].co for vi in poly.vertices]
                zs = [v[2] for v in vs]
                if max(zs) - min(zs) < 1e-4 and sum(zs) / len(zs) > best_z:
                    best_z = sum(zs) / len(zs)
                    best_face = vs
            if not best_face or len(best_face) < 3:
                continue
            lx, ly, lz = ob.location.x, ob.location.y, ob.location.z
            pts = [(lx + v[0], ly + v[1]) for v in best_face]
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            best_edge = None
            best_el = -1.0
            for i in range(len(pts)):
                dx, dy = pts[(i + 1) % len(pts)][0] - pts[i][0], pts[(i + 1) % len(pts)][1] - pts[i][1]
                el = math.hypot(dx, dy)
                if el > best_el:
                    best_el = el
                    best_edge = (dx, dy)
            dx, dy = best_edge
            ang = math.atan2(dy, dx)
            ux, uy = dx / best_el, dy / best_el
            nx, ny = -uy, ux
            us = [(px - cx) * ux + (py - cy) * uy for px, py in pts]
            vs_n = [(px - cx) * nx + (py - cy) * ny for px, py in pts]
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            lval = max(max(us) - min(us), max(xs) - min(xs), max(ys) - min(ys))
            items.append({
                'poly': pts, 'cx': cx, 'cy': cy, 'z': best_z + lz,
                'l': lval, 'w': max(vs_n) - min(vs_n), 'angle': ang,
                'ux': ux, 'uy': uy,
            })
    except Exception:
        pass
    seen = {}
    for it in items:
        key = (round(it['cx'], 1), round(it['cy'], 1), round(it['w'], 1), round(it['angle'], 2))
        if key not in seen or it['z'] > seen[key]['z']:
            seen[key] = it
    return list(seen.values())


def dist_to_asphalt(x, y, patches):
    best = 1e9
    for it in patches:
        span = it['l'] * .5 + max(best, 40.0)
        if abs(x - it['cx']) > span + 4 or abs(y - it['cy']) > span + 4:
            continue
        d = poly_dist(x, y, it['poly'])
        if d < best:
            best = d
    return best


def nursery_objects(c):
    return [o for o in c.plants.coll.all_objects
            if getattr(o, 'type', 'MESH') == 'MESH' and o.data is not None
            and o.data.name.startswith('苗圃_')]


def kind_of(obj):
    parts = obj.data.name.split('_')
    return parts[1] if len(parts) >= 2 else 'broad'


def _remove_object(c, obj, stats=None):
    import bpy
    bpy.data.objects.remove(obj, do_unlink=True)
    c.plants.n = max(0, c.plants.n - 1)
    if stats is not None:
        stats['removed'] = stats.get('removed', 0) + 1


def _court_polygons(c):
    courts = []
    for b in c.stats:
        if 'court_bounds' in b:
            a0, t0, x1, y1 = b['court_bounds']
            ang = b.get('court_angle', 0.0)
            u, v = .5 * (a0 + x1), .5 * (t0 + y1)
            cx = b['center'][0] + u * math.cos(ang) - v * math.sin(ang)
            cy = b['center'][1] + u * math.sin(ang) + v * math.cos(ang)
            courts.append((b['name'], rect_poly(cx, cy, x1 - a0, y1 - t0, ang)))
        elif b['name'] in ('篮球场', '网球场') and 'width' not in b:
            courts.append((b['name'], rect_poly(b['center'][0], b['center'][1],
                                               17 if b['name'] == '篮球场' else 14, 30)))
    return courts


class SiteFilter:
    def __init__(self, c, hardscape=None):
        from plan import BOUNDARY, LAKE, inside
        from lake import _shoreline, _path_loop, PATH_WIDTH
        from groves import _hardscape, CLEARINGS, _lake_clearings, GARDEN_RESERVES
        import gardens

        self.c = c
        self.inside = inside
        self.boundary = list(zip(BOUNDARY, BOUNDARY[1:] + BOUNDARY[:1]))
        self.asphalt = asphalt_patches(c)
        self.paths = list(c.paths)
        self.obbs = []
        for b in c.stats:
            if 'width' in b and 'depth' in b and 'orientation' in b and 'kind' in b:
                if b['name'] in ('南大门', '梦云湖'):
                    continue
                self.obbs.append((b['center'][0], b['center'][1], b['width'], b['depth'], b['orientation']))
        for name, x, y, w, d in c.rectangles:
            self.obbs.append((x, y, w, d, 0.0))
        self.courts = _court_polygons(c)
        rim = _shoreline()
        self.lake_water = [(LAKE[0] + x, LAKE[1] + y) for x, y in rim]
        self.lake_walk = [(LAKE[0] + x, LAKE[1] + y) for x, y in _path_loop(rim, 0)]
        self.pond_waters = [
            gardens._shore(gardens.POND_SHORE),
            gardens._channel_shore(),
            gardens._shore(gardens.EAST_UPPER_SHORE),
        ]
        self.pond_shores = [
            list(zip(p, p[1:] + p[:1])) for p in self.pond_waters
        ]
        self.clearings = list(CLEARINGS) + list(_lake_clearings())
        self.hardscape = hardscape if hardscape is not None else _hardscape(c)
        self.furniture = list(getattr(c, '_furniture_spots', ()))
        self.border_edges = [(u, v) for u, v in self.boundary if wall_segment_active(u, v)]
        self.grid = {}
        self.cell = 12.0
        self.new_positions = set()
        self.rebuild_trees()

    def _key(self, x, y):
        return (int(math.floor(x / self.cell)), int(math.floor(y / self.cell)))

    def rebuild_trees(self):
        self.grid = defaultdict(list)
        self.tree_points = []
        for o in nursery_objects(self.c):
            x, y = o.location.x, o.location.y
            bush = '_bush_' in o.data.name
            info = self.c.plants.info(o.data)
            r = info.get('crown_r', 3.5) * max(abs(o.scale.x), abs(o.scale.y))
            item = (o, x, y, bush)
            self.grid[self._key(x, y)].append(item)
            self.tree_points.append(item)

    def register(self, obj, x, y, bush=False):
        item = (obj, x, y, bush)
        self.grid[self._key(x, y)].append(item)
        self.tree_points.append(item)
        self.new_positions.add((round(x, 2), round(y, 2)))

    def _near_tree_pts(self, x, y):
        ix, iy = self._key(x, y)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for item in self.grid.get((ix + dx, iy + dy), ()):
                    yield item

    def lake_walk_dist(self, x, y):
        loop = self.lake_walk
        best = 1e9
        n = len(loop)
        for i in range(n):
            a, b = loop[i], loop[(i + 1) % n]
            if abs(x - (a[0] + b[0]) * .5) > 6.5 or abs(y - (a[1] + b[1]) * .5) > 6.5:
                continue
            d = seg_dist(x, y, a, b)
            if d < best:
                best = d
        return best

    def _protected_obj(self, obj, x, y):
        if (round(x, 2), round(y, 2)) in getattr(self.c, '_extra_protected_trees', ()):
            return True
        if (round(x, 2), round(y, 2)) in self.new_positions:
            return True
        if kind_of(obj) == 'ginkgo':
            # Keep formal avenue ginkgo rows and theatre rows intact.
            if (abs(y + 117) < 13.0 and 90 < x < 820) or (abs(y - 22) < 12.0 and 240 < x < 675):
                return True
        if abs(obj.location.z - .276) < .02:
            return True
        return False

    def remove_trees(self, objs):
        doomed = {id(o) for o in objs}
        for o in objs:
            _remove_object(self.c, o)
        for key, items in list(self.grid.items()):
            self.grid[key] = [it for it in items if id(it[0]) not in doomed]

    def fits(self, x, y, kind='platanus', min_spacing=6.4, existing_spacing=4.6,
             start_clear=6.5, path_margin=0.6, obb_margin=1.6, hard_margin=0.22,
             road_clear=1.25, ignore_existing_spacing=False, ignore_bushes=False,
             lake_walk_clear=2.8, palm_new_gap=None):
        bush = kind == 'bush'
        if not self.inside(x, y):
            return False
        if 555 < x < 657 and y < -123:
            return False
        for u, v in self.border_edges:
            if seg_dist(x, y, u, v) < (1.4 if bush else 2.2):
                return False
        if dist_to_asphalt(x, y, self.asphalt) < (0.8 if bush else road_clear):
            return False
        for a, b, w in self.paths:
            if seg_dist(x, y, a, b) < w * .5 + (0.45 if bush else path_margin):
                return False
        for obb in self.obbs:
            if obb_dist(x, y, obb) < (0.7 if bush else obb_margin):
                return False
        for name, cp in self.courts:
            if poly_dist(x, y, cp) < (0.8 if bush else 1.2):
                return False
        if pt_in_poly(x, y, self.lake_water) or poly_dist(x, y, self.lake_water) < 2.2:
            return False
        if self.lake_walk_dist(x, y) < (1.8 if bush else lake_walk_clear):
            return False
        for pw in self.pond_waters:
            if pt_in_poly(x, y, pw) or poly_dist(x, y, pw) < (1.3 if bush else 2.4):
                return False
        for a, b, r in self.clearings:
            r_eff = r * .4 if kind == 'palm' else r
            if seg_dist(x, y, a, b) < r_eff + (.2 if bush else .4):
                return False
        for fx, fy, fr in self.furniture:
            if math.hypot(x - fx, y - fy) < fr + (.8 if bush else 1.5):
                return False
        if start_clear and not bush:
            for sx, sy in SCENIC_STARTS:
                if (x - sx) ** 2 + (y - sy) ** 2 < start_clear ** 2:
                    return False
        if hard_margin > 0 and self.hardscape is not None:
            if self.hardscape.find_nearest((x, y, 0), hard_margin)[0] is not None:
                return False
        if not bush and not (ignore_existing_spacing and existing_spacing <= 0):
            for obj, tx, ty, tbush in self._near_tree_pts(x, y):
                if tbush:
                    if not ignore_bushes and math.hypot(x - tx, y - ty) < 1.2:
                        return False
                    continue
                is_new = (round(tx, 2), round(ty, 2)) in self.new_positions
                if not is_new and ignore_existing_spacing:
                    continue
                gap = min_spacing if is_new else existing_spacing
                if kind == 'palm':
                    gap = (6.8 if palm_new_gap is None else palm_new_gap) if is_new else existing_spacing
                if kind == 'redbud':
                    gap = max(4.8, min_spacing * .75) if is_new else 4.8
                if math.hypot(x - tx, y - ty) < gap:
                    return False
        return True

    def claim_fit(self, x, y, kind='platanus', max_clear=4, **kw):
        """Return (ok, blockers_to_remove) so curated belts take precedence over random trees."""
        if self.fits(x, y, kind, **kw):
            return True, []
        if kind == 'bush':
            return False, []
        existing_spacing = kw.get('existing_spacing', 4.6)
        blockers = []
        for obj, tx, ty, tbush in list(self._near_tree_pts(x, y)):
            if math.hypot(x - tx, y - ty) >= max(existing_spacing, 4.8) + .1:
                continue
            if self._protected_obj(obj, tx, ty):
                continue
            blockers.append(obj)
        trees_only = [b for b in blockers if '_bush_' not in b.data.name]
        if len(trees_only) > max_clear:
            return False, []
        if not self.fits(x, y, kind, ignore_existing_spacing=True, ignore_bushes=True, **kw):
            return False, []
        return True, blockers

    def place(self, x, y, kind, h, lod='std', R=None, z=.01):
        ob = self.c.plants.plant(x, y, h, kind=kind, z=z, lod=lod, spread=R)
        self.register(ob, x, y, kind == 'bush')
        return ob


def _place_claimed(site, x, y, kind, h, lod='std', R=None, max_clear=4, **kw):
    ok, blockers = site.claim_fit(x, y, kind, max_clear=max_clear, **kw)
    if not ok:
        return None
    if blockers:
        site.remove_trees(blockers)
    return site.place(x, y, kind, h, lod=lod, R=R)


def _relocatable(c, site, x, y, kind, h, stats, preferred=()):
    """Move an object to a validated spot near (x, y), or return None to delete."""
    candidates = list(preferred)
    for rad in (3.0, 5.0, 8.0, 12.0, 16.0):
        for k in range(12):
            a = math.tau * k / 12.0 + .17
            candidates.append((x + rad * math.cos(a), y + rad * math.sin(a)))
    for tx, ty in candidates:
        if site.fits(tx, ty, kind, min_spacing=5.2, existing_spacing=4.4,
                    start_clear=7.5, path_margin=0.8, obb_margin=1.8,
                    hard_margin=0.45, road_clear=1.3):
            return tx, ty
    return None


def _in_box(x, y, x0, x1, y0, y1):
    return x0 <= x <= x1 and y0 <= y <= y1


def _clean_existing(c, stats):
    site = SiteFilter(c)
    asphalt = site.asphalt
    trees = list(nursery_objects(c))

    pre_pits = {(round(px, 2), round(py, 2)) for px, py in getattr(c, 'tree_pits', ())}
    tree_pits = sorted(pre_pits | {(round(o.location.x, 2), round(o.location.y, 2))
                                   for o in trees if abs(o.location.z - .276) < .02})
    c.tree_pits = sorted(set(tree_pits))
    pit_set = set(c.tree_pits)
    active_border = site.border_edges

    to_remove = []
    reloc_requests = []
    for o in trees:
        x, y = o.location.x, o.location.y
        key = (round(x, 2), round(y, 2))
        is_pit = key in pit_set
        kind = kind_of(o)
        bush = kind == 'bush'
        action = None

        if kind == 'bush':
            if dist_to_asphalt(x, y, asphalt) < 0.65:
                action = 'drop' if (math.hypot(x - 406.0, y - 237.0) < 1.5
                                    or dist_to_asphalt(x, y, asphalt) < 0.25) else ('reloc', ())
        elif not is_pit:
            wall_pair = any(math.hypot(x - px, y - py) < 1.1
                            for px, py in ((118.02, -173.61), (163.47, -172.15)))
            if wall_pair:
                action = ('reloc', ((97.0, -158.0), (94.5, -156.0), (99.0, -155.0)))
            elif math.hypot(x - 688.34, y - 237.45) < 1.8:
                action = ('reloc', ((685.5, 252.0), (684.0, 250.0), (683.5, 254.5)))
            elif _in_box(x, y, 119.0, 150.0, -136.0, -125.0):
                regular = (abs(y + 124.75) < .2 or abs(y + 107.5) < .2 or abs(y + 126.4) < .2)
                action = None if regular else 'drop'
            elif _in_box(x, y, 718.0, 756.0, 13.0, 34.0):
                action = 'drop'
            elif _in_box(x, y, 575.0, 592.0, 152.0, 168.0):
                action = 'drop'
            elif dist_to_asphalt(x, y, asphalt) < 0.85:
                pref = ()
                if math.hypot(x - 417.0, y - 251.0) < 1.0:
                    pref = ((417.0, 257.0), (417.5, 259.0), (414.5, 258.0))
                elif math.hypot(x - 424.1, y - 251.4) < 1.0:
                    pref = ((424.0, 257.5), (425.0, 259.5), (421.5, 258.5))
                elif math.hypot(x - 431.0, y - 247.0) < 1.0:
                    pref = ((434.0, 255.0), (436.0, 257.0), (435.5, 252.0))
                elif math.hypot(x - 402.0, y - 232.7) < 1.0:
                    pref = ((397.0, 233.0), (395.5, 234.5), (396.5, 230.5))
                action = ('reloc', pref)
            elif any(pt_in_poly(x, y, cp) for _, cp in site.courts):
                action = 'drop'
            elif any(obb_dist(x, y, obb) < 0.2 for obb in site.obbs):
                action = ('reloc', ())
            elif not (555 < x < 657 and y < -123) and any(seg_dist(x, y, u, v) < 0.52 for u, v in active_border):
                action = 'drop'

        if action == 'drop':
            to_remove.append(o)
        elif isinstance(action, tuple):
            reloc_requests.append((o, action[1]))

    for o in to_remove:
        _remove_object(c, o, stats)

    # Rebuild spatial filter after removals so deleted trunks do not block targets.
    site = SiteFilter(c, hardscape=site.hardscape)
    moved_ids = set()
    for o, pref in reloc_requests:
        if id(o) in moved_ids:
            continue
        moved_ids.add(id(o))
        x, y = o.location.x, o.location.y
        kind = kind_of(o)
        target = _relocatable(c, site, x, y, kind, 10.0, stats, pref)
        if target is not None:
            o.location.x, o.location.y = target[0], target[1]
            stats['relocated'] = stats.get('relocated', 0) + 1
            stats.setdefault('relocations_detail', []).append(
                (round(x, 2), round(y, 2), round(target[0], 2), round(target[1], 2)))
            site.register(o, target[0], target[1], False)
        else:
            _remove_object(c, o, stats)

    # Second deterministic pass catches any stragglers on visible asphalt.
    for o in list(nursery_objects(c)):
        x, y = o.location.x, o.location.y
        key = (round(x, 2), round(y, 2))
        if key in pit_set and dist_to_asphalt(x, y, asphalt) > 0.05:
            continue
        kind = kind_of(o)
        bush = kind == 'bush'
        lim = 0.65 if bush else 0.85
        if dist_to_asphalt(x, y, asphalt) < lim:
            target = _relocatable(c, site, x, y, kind, 10.0, stats)
            if target is not None and not bush:
                o.location.x, o.location.y = target[0], target[1]
                stats['relocated'] = stats.get('relocated', 0) + 1
            else:
                _remove_object(c, o, stats)


def _convert_peripheral_broad(c, target_count=1180):
    candidates = []
    for o in nursery_objects(c):
        var_text = o.data.name.split('_')[2].split('.')[0]
        if kind_of(o) != 'broad' or (var_text.isdigit() and int(var_text) >= 100):
            continue
        x, y = o.location.x, o.location.y
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in STD_BROAD_ZONES):
            continue
        if _near_std_scenic(x, y):
            continue
        # Prefer outer/boundary/random woodland first.
        edge_dist = min(abs(x - (-236)), abs(x - 920), abs(y - (-200)), abs(y - 600))
        priority = (0 if edge_dist < 45 else (1 if y > 145 or y < -140 or x < -80 or x > 760 else 2), round(x, 2), round(y, 2))
        candidates.append((priority, o))
    candidates.sort(key=lambda t: t[0])
    converted = 0
    for _, o in candidates:
        if converted >= target_count:
            break
        if c.plants.convert_lod(o, 'lite'):
            converted += 1
    return converted


def _enforce_nursery_budget(c, budget=1280000):
    current = sum(len(o.data.polygons) for o in nursery_objects(c))
    if current <= budget:
        return 0
    extra = 0
    for o in list(nursery_objects(c)):
        if current <= budget * .985:
            break
        nm = o.data.name
        kind = kind_of(o)
        if kind not in ('broad', 'platanus') or int(nm.split('_')[2].split('.')[0]) >= 100:
            continue
        x, y = o.location.x, o.location.y
        if kind == 'platanus' and any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in STD_BROAD_ZONES):
            continue
        if _near_std_scenic(x, y):
            continue
        before = len(o.data.polygons)
        if c.plants.convert_lod(o, 'lite'):
            current -= before - len(o.data.polygons)
            extra += 1
    return extra


def _boundary_inward(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    from plan import BOUNDARY
    area = 0.0
    pts = BOUNDARY
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        area += x1 * y2 - x2 * y1
    sign = 1.0 if area > 0 else -1.0
    return (-uy * sign, ux * sign)


def _sample_line_slots(a, b, count, offsets=(0.0, 1.8, -1.8, 3.6, -3.6, 5.4, -5.4)):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    out = []
    for i in range(count):
        t = (i + .5) / count
        cx, cy = a[0] + dx * t, a[1] + dy * t
        slot_opts = [(cx + nx * off, cy + ny * off) for off in offsets]
        out.append(slot_opts)
    return out


def _plant_line_belt(c, site, label, lines, kind_weights, h_range, r_range, lod,
                     min_spacing=6.4, existing_spacing=4.4, obb_margin=1.6, max_clear=3):
    rng = random.Random(195106 + sum(ord(ch) for ch in label))
    placed = []
    for a, b, target in lines:
        slots = _sample_line_slots(a, b, target)
        for opts in slots:
            kind = rng.choice(kind_weights)
            h = rng.uniform(*h_range)
            R = rng.uniform(*r_range)
            for x, y in opts:
                ob = _place_claimed(site, x, y, kind, h, lod=lod, R=R, max_clear=max_clear,
                                    min_spacing=min_spacing, existing_spacing=existing_spacing,
                                    obb_margin=obb_margin)
                if ob is not None:
                    placed.append((kind, lod, round(x, 2), round(y, 2)))
                    break
    return placed


def _preclean_once(campus):
    if getattr(campus, '_treelayout_preclean_done', False):
        return
    stats = {}
    _clean_existing(campus, stats)
    converted = _convert_peripheral_broad(campus, 1180)
    stats['broad_to_lite_initial'] = converted
    campus._treelayout_clean_stats = stats
    campus._treelayout_preclean_done = True


def add_curated_belts(campus):
    """Plant evidence-backed belts once. Safe to call again (no-op via flag)."""
    if getattr(campus, '_treelayout_belts_done', False):
        return getattr(campus, '_treelayout_belt_summary', {})
    _preclean_once(campus)

    c = campus
    rng = random.Random(20261226)
    site = SiteFilter(c)
    summary = {}

    # 1. North basketball outer tree belts (34 target). The audit's north line
    # y=267..270 now intersects 北区排球·羽毛球场馆 (Y>=266) and its south walk
    # y=265, so those trees are redistributed to west triple-row and east row.
    court_belts = [
        ((-12, 164), (-12, 256), 14),
        ((-19.5, 166), (-19.5, 252), 6),
        ((-26.5, 168), (-26.5, 250), 6),
        ((99, 165), (99, 255), 9),
    ]
    court_placed = _plant_line_belt(
        c, site, '北区篮球场四外圈', court_belts,
        ('platanus', 'platanus', 'broad'), (12.0, 15.0), (4.5, 5.6), 'lite',
        min_spacing=5.8, existing_spacing=4.0, max_clear=4)
    summary['court_belts'] = court_placed

    # 1b. 慧智/明德 open court side rows: high-crown green ginkgo/platanus,
    # H 10-12m, std LOD, validated in this late pass against full c.paths,
    # asphalt, building OBBs, gallery hardscape BVH and POI walk starts.
    court_rows = [
        ((424.0, -54.0), (424.0, -30.0), 4),
        ((516.0, -54.0), (516.0, -30.0), 4),
        ((418.0, -52.5), (522.0, -52.5), 10),
        ((418.0, -31.5), (522.0, -31.5), 10),
    ]
    parterre_placed = []
    rng_p = random.Random(72016401762)
    for a, b, target in court_rows:
        for opts in _sample_line_slots(a, b, target, offsets=(0.0, 1.5, -1.5, 3.0, -3.0)):
            kind = 'ginkgo' if len(parterre_placed) % 3 == 0 else 'platanus'
            h = rng_p.uniform(10.2, 11.9)
            R = rng_p.uniform(3.0, 3.5) if kind == 'ginkgo' else rng_p.uniform(4.0, 4.8)
            placed_one = False
            for x, y in opts:
                if min(math.hypot(x - 470.0, y + 111.0), math.hypot(x - 472.3, y + 40.0)) < 7.5:
                    continue
                ob = _place_claimed(
                    site, x, y, kind, h, lod='std', R=R, max_clear=3,
                    min_spacing=9.0, existing_spacing=4.6, obb_margin=2.2,
                    path_margin=1.5, road_clear=2.0, start_clear=7.0, hard_margin=1.2)
                if ob is not None:
                    parterre_placed.append((kind, round(x, 2), round(y, 2), round(h, 2)))
                    placed_one = True
                    break
    summary['parterre_trees'] = parterre_placed

    # 2. Lake outer ring (43 verified candidates, std near scenic lake).
    lake_ring = []
    lake_rejected = []
    pattern = tuple('platanus' if i < 11 else ('broad' if i < 17 else 'willow') for i in range(20))
    for idx, (px, py) in enumerate(LAKE_RING):
        kind = pattern[idx % 20]
        opts = [(px, py), (px + 1.5, py), (px - 1.5, py), (px, py + 1.5), (px, py - 1.5),
                (px + 3.0, py), (px - 3.0, py), (px, py + 3.0), (px, py - 3.0),
                (px + 3.0, py + 2.5), (px - 3.0, py - 2.5), (px + 4.5, py), (px - 4.5, py)]
        ok = False
        for x, y in opts:
            h = rng.uniform(11.5, 14.0)
            R = rng.uniform(4.3, 5.3)
            ob = _place_claimed(site, x, y, kind, h, lod='std', R=R, max_clear=4,
                                min_spacing=6.0, existing_spacing=4.2,
                                obb_margin=1.5, path_margin=0.6, lake_walk_clear=2.6)
            if ob is not None:
                lake_ring.append((kind, round(x, 2), round(y, 2)))
                ok = True
                break
        if not ok:
            lake_rejected.append((px, py))
    summary['lake_ring'] = {'placed': lake_ring, 'rejected': lake_rejected}

    # 3. Kunming Road palms (16) and curb dark-green hedge strips.
    palms = []
    palm_rejected = []
    for idx, (px, py) in enumerate(KM_PALMS):
        placed_one = False
        for dx, dy in ((0, 0), (.7, 0), (-.7, 0), (0, 1.5), (0, -1.5), (-1.4, 0), (-2.2, 0),
                       (.7, 1.5), (-.7, -1.5), (0, 3.0), (0, -3.0), (-2.2, 1.5), (-2.2, -1.5)):
            x, y = px + dx, py + dy
            h = 7.5 + (idx % 5) * .5
            ob = _place_claimed(site, x, y, 'palm', h, lod='std', max_clear=4,
                                min_spacing=9.0, existing_spacing=4.4,
                                obb_margin=1.4, start_clear=5.0, lake_walk_clear=2.4)
            if ob is not None:
                palms.append((round(x, 2), round(y, 2)))
                placed_one = True
                break
        if not placed_one:
            palm_rejected.append((px, py))
    summary['km_palms'] = palms
    summary['km_palms_rejected'] = palm_rejected

    from geo import G, make_mesh, link as _link

    def hedge_slot_ok(hx, ym):
        if not site.inside(hx, ym):
            return False
        if dist_to_asphalt(hx, ym, site.asphalt) < 1.15:
            return False
        if site.hardscape is not None and site.hardscape.find_nearest((hx, ym, 0), .58)[0] is not None:
            return False
        for a, b, w in site.paths:
            if abs(a[0] - b[0]) <= 1.0 and abs(a[0] - 403.0) < 2.5:
                continue
            transverse = abs(b[0] - a[0]) > abs(b[1] - a[1])
            clearance = w * .5 + (1.1 if transverse else .4)
            if seg_dist(hx, ym, a, b) < clearance:
                return False
        if pt_in_poly(hx, ym, site.lake_water) or site.lake_walk_dist(hx, ym) < 2.8:
            return False
        if any(math.hypot(hx - fx, ym - fy) < fr + .55 for fx, fy, fr in site.furniture):
            return False
        if any(not tb and math.hypot(hx - tx, ym - ty) < 1.3 for _, tx, ty, tb in site._near_tree_pts(hx, ym)):
            return False
        if any((hx - sx) ** 2 + (ym - sy) ** 2 < 49.0 for sx, sy in SCENIC_STARTS):
            return False
        return True

    yms = [-106.0 + k * 3.0 + 1.3 for k in range(40)]
    yms = [ym for ym in yms if ym + 1.3 <= 14.0]

    def pick_hedge_x(x_ref, x_lo, x_hi):
        steps = int(round((x_hi - x_lo) / .25)) + 1
        best = None
        for i in range(steps):
            hx = round(x_lo + i * .25, 2)
            valid = [ym for ym in yms if hedge_slot_ok(hx, ym)]
            key = (-len(valid), abs(hx - x_ref))
            if best is None or key < best[0]:
                best = (key, hx, valid)
        return best[1], best[2]

    wx_line, west_yms = pick_hedge_x(397.2, 390.5, 397.8)
    ex_line, east_yms = pick_hedge_x(408.8, 409.0, 416.5)
    hh = G()
    hh.box((0, 0, .36), (.8, 2.6, .72), '#355938')
    for m, off in enumerate((-.78, 0.0, .78)):
        hh.ell((0, off, .72), (.38, .44, .18), '#2F5134' if m == 1 else '#355938', 7, 3)
    hedge_mesh = make_mesh('昆明路 · 路缘深绿绿篱', hh.v, hh.f, hh.c)
    for hx, ylist in ((wx_line, west_yms), (ex_line, east_yms)):
        for ym in ylist:
            _link(c.c[12], '昆明路路缘绿篱', hedge_mesh, (hx, ym, .02), 0.0)
    hedge_segments = len(west_yms) + len(east_yms)
    summary['km_hedges'] = {'segments': hedge_segments, 'west_x': wx_line, 'east_x': ex_line,
                            'west_segments': len(west_yms), 'east_segments': len(east_yms)}

    # 4. Monument grey-brown engraved stone (report 3.7) after path check.
    stone_done = _place_monument_stone(c, site)
    summary['monument_stone'] = stone_done

    # 5. Redbud expansion to 75-100 total (target ~88).
    current_redbud = sum(1 for o in nursery_objects(c) if kind_of(o) == 'redbud')
    target_redbud = 88
    need = max(0, target_redbud - current_redbud)
    redbud_new = []
    # Monument west/north/south lawn candidates.
    mcx, mcy = 280.0, -40.2
    ring_cands = []
    for rad, n in ((15.5, 14), (19.5, 18), (23.5, 22)):
        for k in range(n):
            a = math.tau * k / n + rad * .03
            ring_cands.append((mcx + rad * math.cos(a), mcy + rad * math.sin(a)))
    ring_cands += [(265.2, -25.4), (267.0, -32.7), (259.7, -34.8), (265.0, -40.2),
                   (259.7, -45.6), (267.0, -47.7), (265.2, -55.0), (272.5, -53.2),
                   (274.6, -60.5), (280.0, -55.2)]
    for x, y in ring_cands:
        if len(redbud_new) >= min(24, need):
            break
        if math.hypot(x - 297.5, y + 41.5) < 10.0:
            continue
        if math.hypot(x - mcx, y - mcy) < 12.5:
            continue
        h = rng.uniform(4.8, 6.2)
        R = rng.uniform(2.2, 2.8)
        sc = 10.0 if math.hypot(x - 297.5, y + 41.5) < 25 else 6.5
        ob = _place_claimed(site, x, y, 'redbud', h, lod='std', R=R, max_clear=2,
                            min_spacing=5.2, existing_spacing=4.4,
                            obb_margin=1.4, start_clear=sc)
        if ob is not None:
            redbud_new.append((round(x, 2), round(y, 2)))

    living_boxes = (
        (112.0, 236.0, -98.0, 102.0),
        (122.0, 375.0, 142.0, 340.0),
        (688.0, 810.0, -178.0, 12.0),
        (-180.0, -105.0, -110.0, 110.0),
        (255.0, 385.0, -102.0, -56.0),
    )
    candidates_by_box = []
    for bi, (x0, x1, y0, y1) in enumerate(living_boxes):
        pts = []
        nx = int((x1 - x0) / 15.0) + 1
        ny = int((y1 - y0) / 15.0) + 1
        for ix in range(nx):
            for iy in range(ny):
                px = x0 + (ix + .5 + rng.uniform(-.25, .25)) * (x1 - x0) / nx
                py = y0 + (iy + .5 + rng.uniform(-.25, .25)) * (y1 - y0) / ny
                pts.append((px, py))
        candidates_by_box.append(pts)
    round_idx = 0
    while len(redbud_new) < need and round_idx < 40:
        progressed = False
        for pts in candidates_by_box:
            while pts:
                x, y = pts.pop(0)
                if 708.0 < x < 766.0 and -4.0 < y < 34.0:
                    continue  # leave theatre ginkgo flank corridors clear
                if math.hypot(x - 297.5, y + 41.5) < 10.0:
                    continue
                h = rng.uniform(4.8, 6.2)
                R = rng.uniform(2.2, 2.8)
                ob = _place_claimed(site, x, y, 'redbud', h, lod='std', R=R, max_clear=2,
                                    min_spacing=5.4, existing_spacing=4.6,
                                    obb_margin=1.6, start_clear=7.0)
                if ob is not None:
                    redbud_new.append((round(x, 2), round(y, 2)))
                    progressed = True
                    break
            if len(redbud_new) >= need:
                break
        round_idx += 1
        if not progressed and round_idx > 6:
            break
    summary['redbud_added'] = len(redbud_new)
    summary['redbud_total'] = sum(1 for o in nursery_objects(c) if kind_of(o) == 'redbud')

    # 6. Yingyue Pond deep-green shore belt (H 11-14m) and natural shrub clusters.
    pond_prior = [(399.0, 214.0), (398.0, 221.3), (397.0, 228.7), (396.0, 236.0)]
    from gardens import POND_SHORE, _shore, _ring_pairs
    rim = _shore(POND_SHORE)
    pond_cands = list(pond_prior)
    for i in range(0, len(rim), 2):
        x, y = rim[i]
        dx, dy = x - 448.0, y - 240.0
        L = max(1e-3, math.hypot(dx, dy))
        for off in (6.5, 10.5):
            pond_cands.append((x + dx / L * off, y + dy / L * off))
    pond_trees = []
    for idx, (x, y) in enumerate(pond_cands):
        if len(pond_trees) >= 28:
            break
        kind = 'willow' if idx % 9 in (0, 4, 6, 7) else 'platanus'
        opts = [(x, y), (x + 1.8, y + 1.0), (x - 1.8, y - 1.0)]
        for tx, ty in opts:
            h = rng.uniform(11.0, 13.6) if kind == 'willow' else rng.uniform(11.2, 14.0)
            R = rng.uniform(4.2, 5.2)
            ob = _place_claimed(site, tx, ty, kind, h, lod='std', R=R, max_clear=2,
                                min_spacing=6.2, existing_spacing=4.5,
                                obb_margin=1.6, start_clear=7.0)
            if ob is not None:
                pond_trees.append((kind, round(tx, 2), round(ty, 2)))
                break
    summary['pond_trees_added'] = pond_trees

    from groves import _shrub
    shrub_rng = random.Random(918273)
    sg = c.garden
    sg.group('映月潭 · 自然成簇灌丛')
    shrub_beds = 0
    for i in range(0, len(rim), 3):
        x, y = rim[i]
        dx, dy = x - 448.0, y - 240.0
        L = max(1e-3, math.hypot(dx, dy))
        for off in (3.4, 5.8):
            px, py = x + dx / L * off, y + dy / L * off
            size = shrub_rng.uniform(1.8, 2.9)
            fits_low = lambda qx, qy, rr: site.fits(qx, qy, 'bush', hard_margin=.35, path_margin=.5)
            if site.fits(px, py, 'bush', hard_margin=.35, path_margin=.5) and _shrub(
                    sg, shrub_rng, px, py, size, shrub_rng.random() * math.tau,
                    stretch=shrub_rng.uniform(1.1, 1.5), fits=fits_low):
                shrub_beds += 1
                break
    summary['pond_shrub_beds'] = shrub_beds

    # 7. Theatre ginkgo flank rows at x=715 / 758 with 9m spacing. Avoid y=28
    # carriageway and y=2 walkway by searching best valid 9m-pitch sequences.
    theatre_ginkgo = []
    for gx in (715.0, 758.0):
        chosen = []
        for pair in ((12.5, 21.5), (14.5, 5.5), (13.0, 22.0), (11.5, 20.5), (5.5, 14.5)):
            ok_all = True
            for gy in pair:
                ok, _ = site.claim_fit(gx, gy, 'ginkgo', max_clear=3, min_spacing=6.5,
                                       existing_spacing=4.6, obb_margin=1.4, start_clear=5.0)
                if not ok:
                    ok_all = False
                    break
            if ok_all:
                chosen = list(pair)
                break
        for gy in chosen:
            if any(math.hypot(gx - o.location.x, gy - o.location.y) < 4.0
                   for o in nursery_objects(c) if kind_of(o) == 'ginkgo'):
                continue
            ob = _place_claimed(site, gx, gy, 'ginkgo', 10.4 + (int(gy) % 3) * .4,
                                lod='std', max_clear=3, min_spacing=6.5,
                                existing_spacing=4.6, obb_margin=1.4, start_clear=5.0)
            if ob is not None:
                theatre_ginkgo.append((gx, gy))
    summary['theatre_ginkgo'] = theatre_ginkgo

    # 8. Library north stele old camphors (H 14-16m, R 6.0-6.8m), avoiding portal sightlines.
    lib_trees = []
    anchors = ((583.0, 43.0), (610.0, 98.0), (626.0, 96.0))
    for ax, ay in anchors:
        local_opts = []
        for dx in range(-18, 19, 3):
            for dy in range(-18, 19, 3):
                px, py = ax + dx, ay + dy
                if 564.0 <= px <= 598.0 and 53.0 <= py <= 71.0:
                    continue  # north-lib portal ray cone
                local_opts.append((math.hypot(dx, dy), px, py))
        local_opts.sort(key=lambda t: t[0])
        for _, px, py in local_opts:
            ob = _place_claimed(site, px, py, 'platanus', rng.uniform(14.0, 16.0),
                                lod='std', R=rng.uniform(6.0, 6.6), max_clear=4,
                                min_spacing=14.0, existing_spacing=5.0,
                                obb_margin=2.0, start_clear=8.5, path_margin=.8,
                                hard_margin=.30)
            if ob is not None:
                lib_trees.append((round(px, 2), round(py, 2)))
                break
    summary['library_old_trees'] = lib_trees

    # 9. Named boundary belt lines from report 1.4 (lite).
    named_lines = [
        ((-186, 102), (-204, -30), 13),
        ((-207, -40), (-214, -150), 7),
        ((60, 552), (138, 632), 8),
        ((405, -193), (475, -198), 9),
        ((673, -206), (713, -209), 5),
        ((0, 431), (50, 515), 8),
        ((118, 328), (175, 314), 5),
    ]
    named_placed = _plant_line_belt(
        c, site, '报告围墙与运动场线带', named_lines,
        ('platanus', 'platanus', 'broad', 'platanus'), (10.5, 13.8), (4.2, 5.2), 'lite',
        min_spacing=6.4, existing_spacing=4.4)
    summary['named_belts'] = named_placed

    # 10. North sports field outer tree wall around NFIELD (report 45-60 ring target).
    field_cands = []
    ca, sa = math.cos(1.0), math.sin(1.0)
    for k in range(96):
        a = math.tau * k / 96
        for scale in (1.0, 1.10):
            lx, ly = 108.0 * scale * math.cos(a), 122.0 * scale * math.sin(a)
            wx = 190.0 + lx * ca - ly * sa
            wy = 442.0 + lx * sa + ly * ca
            field_cands.append((wx, wy))
    field_ring = []
    last_pt = None
    for x, y in field_cands:
        if len(field_ring) >= 50:
            break
        if last_pt and math.hypot(x - last_pt[0], y - last_pt[1]) < 6.2:
            continue
        ob = _place_claimed(site, x, y, 'platanus' if len(field_ring) % 3 else 'broad',
                            rng.uniform(11.0, 14.5), lod='lite', R=rng.uniform(4.2, 5.4),
                            max_clear=2, min_spacing=6.4, existing_spacing=4.4, obb_margin=1.8)
        if ob is not None:
            field_ring.append((round(x, 2), round(y, 2)))
            last_pt = (x, y)
    summary['north_field_ring'] = field_ring

    # 11. General BOUNDARY inner double-row lite belts (gate openings excluded).
    from plan import BOUNDARY
    b_edges = list(zip(BOUNDARY, BOUNDARY[1:] + BOUNDARY[:1]))
    wall_belts = []
    for row_idx, inward_off in enumerate((6.2, 11.4)):
        for u, v in b_edges:
            if not wall_segment_active(u, v):
                continue
            # Skip ceremonial south opening neighbourhood explicitly.
            dx, dy = v[0] - u[0], v[1] - u[1]
            L = math.hypot(dx, dy)
            if L < 1.0:
                continue
            nx, ny = _boundary_inward(u, v)
            pitch = 8.2
            n = max(1, int(L / pitch))
            for k in range(n):
                t = (k + .5 + (.5 if row_idx == 1 else 0.0)) / n
                if t >= .99:
                    continue
                px = u[0] + dx * t + nx * (inward_off + (k % 2) * .8)
                py = u[1] + dy * t + ny * (inward_off + (k % 2) * .8)
                if 555 < px < 657 and py < -123:
                    continue
                opts = [(px, py), (px + nx * 2.5, py + ny * 2.5), (px - nx * 2.5, py - ny * 2.5)]
                for tx, ty in opts:
                    h = rng.uniform(10.5, 13.5)
                    kind = 'platanus' if rng.random() < .65 else 'broad'
                    ob = _place_claimed(site, tx, ty, kind, h, lod='lite',
                                        R=rng.uniform(4.2, 5.2), max_clear=1,
                                        min_spacing=6.0, existing_spacing=4.2,
                                        obb_margin=1.6, start_clear=5.5)
                    if ob is not None:
                        wall_belts.append((round(tx, 2), round(ty, 2)))
                        break
    summary['boundary_belt_trees'] = len(wall_belts)

    # 12. Boundary 10m-canopy deficit top-up on active wall segments. Every point
    # still passes SiteFilter hard gates and caps at 160 extra lite trees.
    b_fill = []
    for _sweep in range(2):
        for u, v in b_edges:
            if len(b_fill) >= 160:
                break
            if not wall_segment_active(u, v):
                continue
            dx, dy = v[0] - u[0], v[1] - u[1]
            L = math.hypot(dx, dy)
            if L < 8.0:
                continue
            nx, ny = _boundary_inward(u, v)
            steps = max(1, int(L // 10))
            for k in range(steps):
                if len(b_fill) >= 160:
                    break
                t = (k + .5) / steps
                sx, sy = u[0] + dx * t, u[1] + dy * t
                if 557 < sx < 648 and sy < -185:
                    continue
                cnt = 0
                for obj, tx0, ty0, tb in site._near_tree_pts(sx, sy):
                    if not tb and (sx - tx0) ** 2 + (sy - ty0) ** 2 <= 100.0:
                        cnt += 1
                if cnt >= 2:
                    continue
                placed_gap = False
                for d_in in (7.5, 10.5, 13.5, 5.2, 16.5):
                    for lat in (0.0, 3.5, -3.5):
                        px = sx + nx * d_in - ny * lat
                        py = sy + ny * d_in + nx * lat
                        kind = 'platanus' if len(b_fill) % 3 else 'broad'
                        ob = _place_claimed(
                            site, px, py, kind, rng.uniform(11.0, 13.5), lod='lite',
                            R=rng.uniform(4.2, 5.0), max_clear=2,
                            min_spacing=5.8, existing_spacing=4.2, obb_margin=1.6,
                            start_clear=6.5, road_clear=1.3, path_margin=0.6, hard_margin=0.25)
                        if ob is not None:
                            b_fill.append((round(px, 2), round(py, 2)))
                            placed_gap = True
                            break
                    if placed_gap:
                        break
        if len(b_fill) >= 160:
            break
    summary['boundary_gap_fill'] = b_fill

    # Late retry for any KM palm blocked by dense random scatter early in the pass.
    palm_rej = list(summary.get('km_palms_rejected', []))
    if palm_rej:
        site.rebuild_trees()
        still_rej = []
        for px, py in palm_rej:
            ok_one = False
            for dx, dy in ((0, 5.5), (0, -5.5), (0, 0), (.7, 0), (-.7, 0),
                           (0, 1.5), (0, -1.5), (1.0, 5.5), (-1.0, 5.5), (0, 7.0)):
                tx, ty = px + dx, py + dy
                ob = _place_claimed(
                    site, tx, ty, 'palm', 8.5, lod='std', max_clear=6,
                    min_spacing=6.0, existing_spacing=4.4, obb_margin=1.4,
                    start_clear=5.0, lake_walk_clear=2.4, road_clear=1.1,
                    palm_new_gap=6.1)
                if ob is not None:
                    summary['km_palms'].append((round(tx, 2), round(ty, 2)))
                    ok_one = True
                    break
            if not ok_one:
                still_rej.append((px, py))
        summary['km_palms_rejected'] = still_rej

    c._treelayout_belt_summary = summary
    c._treelayout_belts_done = True
    return summary


def _place_monument_stone(c, site):
    """Grey-brown inscribed rock near (268.5,-29.0) only if off paths and water."""
    x, y = 268.5, -29.0
    if not site.fits(x, y, 'bush', hard_margin=.6, path_margin=.6, start_clear=0):
        # Search small local lawn offsets without touching lake water/paths.
        found = None
        for rad in (2.5, 4.5, 6.5):
            for k in range(12):
                a = math.tau * k / 12
                tx, ty = x + rad * math.cos(a), y + rad * math.sin(a)
                if math.hypot(tx - 297.5, ty + 41.5) < 8.0:
                    continue
                if site.fits(tx, ty, 'bush', hard_margin=.6, path_margin=.6, start_clear=0):
                    found = (tx, ty)
                    break
            if found:
                x, y = found
                break
        else:
            return False
    g = c.garden
    g.group('民族团结碑 · 草坪刻字景观石')
    pts = [(-1.7, -.75), (1.45, -.80), (1.72, -.25), (1.55, .68),
           (-.85, .80), (-1.65, .52)]
    ring_b = [(x + px, y + py) for px, py in pts]
    ring_t = [(x + px * .78 - .12, y + py * .78) for px, py in pts]
    v = [(px, py, .02) for px, py in ring_b] + [(px, py, 2.1) for px, py in ring_t]
    f = [(0, 5, 4, 3, 2, 1), (6, 7, 8, 9, 10, 11)] + [
        (i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)]
    g.mesh(v, f, '#7E7C75')
    g.box((x + .06, y - .66, 1.32), (1.45, .05, 1.05), '#8E3B32')
    return (round(x, 2), round(y, 2))


def _nursery_polygons(c):
    return sum(len(o.data.polygons) for o in nursery_objects(c))


def enforce_clearance(campus):
    """Idempotent late clearance for visible asphalt, courts and trunks in OBBs.

    Safe for build.py to call once more after courtyards.clear_obstructions(p).
    """
    _preclean_once(campus)
    c = campus
    asphalt = asphalt_patches(c)
    pit_set = set(getattr(c, 'tree_pits', ()))
    removed = 0
    moved = 0
    site = None
    for o in list(nursery_objects(c)):
        x, y = o.location.x, o.location.y
        kind = kind_of(o)
        bush = kind == 'bush'
        key = (round(x, 2), round(y, 2))
        is_pit = key in pit_set
        d_road = dist_to_asphalt(x, y, asphalt)
        limit = 0.65 if bush else 0.85
        bad = (not is_pit and d_road < limit)
        if not bush and not bad:
            for name, rx, ry, rw, rd in c.rectangles:
                if abs(x - rx) < rw * .5 + .1 and abs(y - ry) < rd * .5 + .1:
                    bad = True
                    break
        if bad:
            if site is None:
                site = SiteFilter(c)
            if bush:
                _remove_object(c, o)
                removed += 1
            else:
                target = _relocatable(c, site, x, y, kind, 10.0, None)
                if target is not None:
                    o.location.x, o.location.y = target[0], target[1]
                    moved += 1
                else:
                    _remove_object(c, o)
                    removed += 1

    # Ensure no new belts pushed nursery polygon budget above 1.28M target.
    extra_lite = _enforce_nursery_budget(c, 1280000)
    campus._treelayout_final = {
        'post_removed': removed,
        'post_moved': moved,
        'extra_budget_lite': extra_lite,
        'nursery_polygons': _nursery_polygons(c),
    }
    return campus._treelayout_final
