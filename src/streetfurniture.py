"""Shared-mesh street furniture: regulatory signs, P plates, dome CCTV and guard booths.

Prototypes are built once into named meshes and linked as instances so export.py
packs them as InstancedMesh batches. Positions are selected against visible
asphalt quads, path corridors, building OBBs and walker routes.
"""
from math import atan2, cos, hypot, pi, sin

from geo import G, make_mesh, link
import details
import treelayout

SIGN_POLE = '#8C9596'
SIGN_RED = '#C83B31'
SIGN_WHITE = '#F0EFE8'
SIGN_BLUE = '#1D5FA8'
SIGN_BLACK = '#222628'
CCTV_GREY = '#7F8888'
CCTV_WHITE = '#EEF0EC'
BOOTH_WALL = '#ECECE6'
BOOTH_GLASS = '#3C5864'
BOOTH_ROOF = '#2A6EA8'

_MESH_CACHE = {}


def _pole(g, height=2.8, color=SIGN_POLE):
    g.cyl((0, 0, height * .5), .032, height, color, 8)
    g.box((0, .035, height - .32), (.07, .08, .06), color)


def _sign_face(kind, g):
    zc = 2.45
    if kind == 'no_park':
        g.beam((0, -.02, zc), (0, .02, zc), .325, SIGN_RED, 20)
        g.beam((0, -.026, zc), (0, .026, zc), .268, SIGN_BLUE, 20)
        g.beam((-.215, -.032, zc - .215), (.215, -.032, zc + .215), .036, SIGN_RED, 6)
        return
    g.beam((0, -.02, zc), (0, .02, zc), .325, SIGN_RED, 20)
    g.beam((0, -.026, zc), (0, .026, zc), .268, SIGN_WHITE, 20)
    label, size = {'5t': ('5t', .24), '30': ('30', .24), '5': ('5', .30)}[kind]
    g.text(label, (0, -.026, zc), size, SIGN_BLACK, 0)


def furniture_mesh(kind):
    if kind not in _MESH_CACHE:
        h = G()
        if kind in ('5t', '30', '5', 'no_park'):
            _pole(h)
            _sign_face(kind, h)
            names = {'5t': '交通圆牌 · 5t限重', '30': '交通圆牌 · 限速30',
                     '5': '交通圆牌 · 限速5', 'no_park': '交通圆牌 · 禁停'}
            name = names[kind]
        elif kind == 'P':
            _pole(h)
            h.box((0, 0, 2.45), (.65, .036, .65), SIGN_WHITE)
            h.box((0, -.020, 2.45), (.53, .008, .53), SIGN_BLUE)
            h.text('P', (0, -.026, 2.45), .46, SIGN_WHITE, 0)
            name = '交通标志 · 蓝底P字牌'
        elif kind == 'cctv':
            h.cyl((0, 0, .18), .13, .36, CCTV_GREY, 8)
            h.cyl((0, 0, 2.8), .06, 5.6, CCTV_GREY, 8)
            h.beam((0, 0, 5.42), (.62, 0, 5.58), .038, CCTV_GREY, 6)
            h.beam((.62, 0, 5.56), (.62, 0, 5.34), .025, CCTV_GREY, 6)
            h.cyl((.62, 0, 5.31), .075, .06, CCTV_GREY, 8)
            h.ell((.62, 0, 5.20), (.16, .16, .15), CCTV_WHITE, 10, 5)
            h.ell((.62, -.13, 5.15), (.045, .04, .045), '#2B3236', 6, 4)
            name = '交通监控 · 白球机立杆'
        elif kind == 'booth':
            h.box((0, 0, .04), (2.72, 2.42, .08), '#B8B7B0')
            h.box((0, 0, 1.225), (2.6, 2.3, 2.45), BOOTH_WALL)
            for s in (-1, 1):
                h.box((0, s * 1.151, 1.55), (2.15, .025, 1.05), BOOTH_GLASS)
                h.box((s * 1.301, 0, 1.55), (.025, 1.85, 1.05), BOOTH_GLASS)
                for dx in (-.36, .36):
                    h.box((dx, s * 1.168, 1.55), (.045, .02, 1.06), '#D8D8D2')
            v = [(-1.65, -1.50, 2.45), (1.65, -1.50, 2.45), (1.65, 1.50, 2.45), (-1.65, 1.50, 2.45),
                 (-.55, 0, 3.02), (.55, 0, 3.02)]
            faces = [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
            h.mesh(v, faces, BOOTH_ROOF)
            name = '保安岗亭 · 蓝顶白身'
        else:
            raise ValueError('Unknown street furniture kind: ' + kind)
        _MESH_CACHE[kind] = (make_mesh(name, h.v, h.f, h.c), name)
    return _MESH_CACHE[kind]


def _seg_intersect(a1, a2, b1, b2):
    dx1, dy1 = a2[0] - a1[0], a2[1] - a1[1]
    dx2, dy2 = b2[0] - b1[0], b2[1] - b1[1]
    den = dx1 * dy2 - dy1 * dx2
    if abs(den) < 1e-6:
        return None
    t = ((b1[0] - a1[0]) * dy2 - (b1[1] - a1[1]) * dx2) / den
    s = ((b1[0] - a1[0]) * dy1 - (b1[1] - a1[1]) * dx1) / den
    if -0.04 <= t <= 1.04 and -0.04 <= s <= 1.04:
        return (a1[0] + t * dx1, a1[1] + t * dy1)
    return None


def find_intersections(patches):
    segs = []
    for p in patches:
        if p['l'] < 14.0 or p['w'] < 4.5:
            continue
        a = (p['cx'] - p['ux'] * p['l'] * .5, p['cy'] - p['uy'] * p['l'] * .5)
        b = (p['cx'] + p['ux'] * p['l'] * .5, p['cy'] + p['uy'] * p['l'] * .5)
        segs.append((a, b, p))
    raw = []
    for i, (a1, b1, p1) in enumerate(segs):
        for a2, b2, p2 in segs[i + 1:]:
            cross = abs(p1['ux'] * p2['uy'] - p1['uy'] * p2['ux'])
            if cross < .35:
                continue
            pt = _seg_intersect(a1, b1, a2, b2)
            if pt is not None and treelayout.dist_to_asphalt(pt[0], pt[1], patches) < 2.5:
                raw.append(pt)
    clusters = []
    for pt in raw:
        found = None
        for cl in clusters:
            if hypot(pt[0] - cl[0], pt[1] - cl[1]) < 10.0:
                found = cl
                break
        if found is None:
            clusters.append([pt[0], pt[1], 1])
        else:
            n = found[2]
            found[0] = (found[0] * n + pt[0]) / (n + 1)
            found[1] = (found[1] * n + pt[1]) / (n + 1)
            found[2] = n + 1
    nodes = []
    for cx, cy, _ in clusters:
        arms = []
        for a, b, p in segs:
            if details._seg_dist(cx, cy, a, b) > 5.0:
                continue
            tn = (cx - a[0]) * p['ux'] + (cy - a[1]) * p['uy']
            # A single long asphalt quad can pass straight through a junction;
            # emit an arm in each direction that actually has >=8m of road.
            for sgn, extent in ((1.0, p['l'] - tn), (-1.0, tn)):
                if extent < 8.0:
                    continue
                ux, uy = p['ux'] * sgn, p['uy'] * sgn
                dup = False
                for arm in arms:
                    if arm[0] * ux + arm[1] * uy > .90:
                        dup = True
                        if p['w'] > arm[2]:
                            arm[2] = p['w']
                        break
                if not dup:
                    arms.append([ux, uy, p['w']])
        if len(arms) >= 2:
            arms.sort(key=lambda u: atan2(u[1], u[0]))
            nodes.append({'xy': (cx, cy), 'arms': [tuple(a) for a in arms]})
    return nodes


def _footpath_clear(c, x, y, own_u=None, pad=.5):
    for a, b, w in c.paths:
        if w > 7.0:
            continue
        if own_u is not None:
            dx, dy = b[0] - a[0], b[1] - a[1]
            l = hypot(dx, dy)
            if l > 1e-6 and abs(dx / l * own_u[1] - dy / l * own_u[0]) < .25:
                if details._seg_dist(x, y, a, b) >= max(0.8, w * .5 - .4):
                    continue
        if details._seg_dist(x, y, a, b) < w * .5 + pad:
            return False
    return True


def _clear_trunks_near(c, x, y, radius, stats):
    removed = []
    for ob in list(treelayout.nursery_objects(c)):
        if '_bush_' in ob.data.name:
            continue
        ox, oy = ob.location.x, ob.location.y
        if hypot(ox - x, oy - y) < radius:
            removed.append((round(ox, 2), round(oy, 2)))
            treelayout._remove_object(c, ob)
    if removed:
        stats.setdefault('cleared_tree_trunks', []).extend(removed)


def _place_item(c, kind, x, y, angle, z, stats_key, stats):
    mesh, name = furniture_mesh(kind)
    link(c.c[12], name, mesh, (x, y, z), angle)
    r = 2.2 if kind == 'booth' else (.5 if kind == 'cctv' else .55)
    spots = list(getattr(c, '_furniture_spots', ()))
    spots.append((x, y, r))
    c._furniture_spots = spots
    stats.setdefault(stats_key, []).append({
        'kind': kind, 'x': round(x, 2), 'y': round(y, 2),
        'angle': round(angle, 3), 'mesh': name,
    })
    clear_r = 2.4 if kind == 'booth' else .75
    _clear_trunks_near(c, x, y, clear_r, stats)


def _avoid_lamps(x, y, c, margin=2.4):
    lamp_pts = [(lx, ly) for lx, ly, _ in getattr(c, '_details_lamp_positions', ())]
    lamp_pts += details._AVENUE_CROWN_XY + details._EASTGATE_LAMPS
    for lx, ly in lamp_pts:
        if hypot(x - lx, y - ly) < margin:
            return False
    return True


def _place_signs_and_cctv(c, patches, obbs, walk_segs, stats):
    from plan import inside
    nodes = find_intersections(patches)
    cw_centers = [(float(it[0]), float(it[1])) for it in getattr(c, 'crosswalks_drawn', ())]
    cw_centers += [(x, -117.0) for x in (398.1, 465., 542.7, 664.52, 679.2, 814.35)]
    hints = [
        ('校医院路口(356,-117)', (356.0, -117.0), ('5t', '30', 'P', 'no_park'), 30.0),
        ('贵阳路路口(170.5,-170.5)', (170.5, -170.5), ('30', 'P', '5', 'no_park'), 25.0),
        ('金杏大道西口(398,-117)', (398.0, -117.0), ('5t', '30', 'P'), 20.0),
        ('金杏大道东口(542,-117)', (542.0, -117.0), ('30', 'no_park', 'P'), 20.0),
        ('西南门路口修正节点(250,197.5)', (250.0, 197.5), ('5t', '5', 'P', 'no_park'), 20.0),
        ('兰州路#65路中节点(104.8,215)', (104.8, 215.0), ('5t', '30', 'P'), 25.0),
        ('兰州路路口#42(105,385)', (105.0, 385.0), ('5t', '30', 'no_park'), 25.0),
    ]
    used_nodes = []
    resolved = []
    for label, (tx, ty), kinds, max_match in hints:
        best = None
        best_d = max_match
        for node in nodes:
            nx, ny = node['xy']
            d = hypot(nx - tx, ny - ty)
            if d < best_d and all(hypot(nx - ux, ny - uy) > 18.0 for ux, uy in used_nodes):
                best = node
                best_d = d
        mode = 'intersection'
        if best is None:
            # Fallback: hint lies on a road corridor without a crossing asphalt
            # junction (e.g. midblock hospital crosswalk or unbuilt spur road).
            best_road = None
            for p in patches:
                if p['l'] < 20.0 or p['w'] < 4.5:
                    continue
                a = (p['cx'] - p['ux'] * p['l'] * .5, p['cy'] - p['uy'] * p['l'] * .5)
                b = (p['cx'] + p['ux'] * p['l'] * .5, p['cy'] + p['uy'] * p['l'] * .5)
                d = details._seg_dist(tx, ty, a, b)
                if d < p['w'] * .5 + 5.0 and (best_road is None or d < best_road[0]):
                    t = max(0.0, min(p['l'], (tx - a[0]) * p['ux'] + (ty - a[1]) * p['uy']))
                    fx, fy = a[0] + p['ux'] * t, a[1] + p['uy'] * t
                    if any(hypot(fx - ux, fy - uy) < 22.0 for ux, uy in used_nodes):
                        continue
                    best_road = (d, fx, fy, p)
            if best_road is not None:
                rd, nx, ny, rp = best_road
                best = {'xy': (nx, ny),
                        'arms': [(rp['ux'], rp['uy'], rp['w']), (-rp['ux'], -rp['uy'], rp['w'])],
                        'roadside': True}
                best_d = hypot(nx - tx, ny - ty)
                mode = 'roadside_corridor'
            else:
                stats.setdefault('unresolved_nodes', []).append({'label': label, 'hint': (tx, ty)})
                continue
        nx, ny = best['xy']
        used_nodes.append((nx, ny))
        resolved.append({'label': label, 'hint': (tx, ty),
                         'node': (round(nx, 2), round(ny, 2)), 'match_dist': round(best_d, 2),
                         'arms': len(best['arms']), 'mode': mode})
        cross_hw = 0.0 if best.get('roadside') else max(a[2] for a in best['arms']) * .5

        def spot_free(x, y, own_u, obb_pad=.8, walk_pad=1.2, furn_pad=2.6):
            if treelayout.dist_to_asphalt(x, y, patches) < .45:
                return False
            for cxw, cyw in cw_centers:
                if hypot(x - cxw, y - cyw) < 3.2:
                    return False
            for obb in obbs:
                if treelayout.obb_dist(x, y, obb) < obb_pad:
                    return False
            for a, b in walk_segs:
                if details._seg_dist(x, y, a, b) < walk_pad:
                    return False
            if not _footpath_clear(c, x, y, own_u, .5):
                return False
            if not _avoid_lamps(x, y, c, 2.3):
                return False
            for fx, fy, fr in c._furniture_spots:
                if hypot(x - fx, y - fy) < furn_pad + fr * .5:
                    return False
            return True

        for kind in kinds:
            found_pos = None
            for arm in best['arms']:
                ux, uy, aw = arm
                ahw = aw * .5
                d_opts = (4.5, 8.5, 12.5, 16.5) if best.get('roadside') else (cross_hw + 6.0, cross_hw + 9.0, cross_hw + 12.0)
                for d_arm in d_opts:
                    lat = ahw + .6
                    x = nx + ux * d_arm + (-uy) * lat
                    y = ny + uy * d_arm + ux * lat
                    if inside(x, y) and hypot(x - tx, y - ty) < 32.0 and spot_free(x, y, (ux, uy)):
                        found_pos = (x, y, atan2(ux, -uy))
                        break
                if found_pos is not None:
                    break
            if found_pos is not None:
                x, y, ang = found_pos
                _place_item(c, kind, x, y, ang, .03, 'signs', stats)

        arms = best['arms']
        cctv_want = 2 if len(arms) >= 2 else 1
        cctv_put = 0
        for i in range(len(arms)):
            for j in range(i + 1, len(arms)):
                u1, u2 = arms[i], arms[j]
                dot = u1[0] * u2[0] + u1[1] * u2[1]
                if dot > -0.35:
                    continue
                for arm in (u1, u2):
                    if cctv_put >= cctv_want:
                        break
                    ux, uy, aw = arm
                    d_cctv = (6.5, 10.5, 14.5) if best.get('roadside') else (cross_hw + 3.5, cross_hw + 6.0, cross_hw + 9.0)
                    for d_arm in d_cctv:
                        lat = aw * .5 + 1.3
                        x = nx + ux * d_arm + (-uy) * lat
                        y = ny + uy * d_arm + ux * lat
                        if not inside(x, y) or hypot(x - tx, y - ty) > 34.0:
                            continue
                        if treelayout.dist_to_asphalt(x, y, patches) < 1.0:
                            continue
                        if not spot_free(x, y, (ux, uy), obb_pad=1.2, walk_pad=1.4, furn_pad=2.2):
                            continue
                        ang = atan2(ny - y, nx - x)
                        _place_item(c, 'cctv', x, y, ang, .03, 'cctv', stats)
                        cctv_put += 1
                        break
    stats['resolved_nodes'] = resolved


def _booth_spot(c, target, patches, obbs, walk_segs):
    from plan import inside
    tx, ty = target
    road_angles = []
    for p in patches:
        if hypot(p['cx'] - tx, p['cy'] - ty) < 35.0:
            road_angles.append(p['angle'] % (pi * .5))
    base_angles = sorted({round(a, 3) for a in road_angles[:6]} | {0.0, round(pi * .5, 4)})
    candidates = [(tx, ty)]
    for rad in (1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5, 12.0, 14.0):
        for k in range(16):
            a = 2 * pi * k / 16
            candidates.append((tx + rad * cos(a), ty + rad * sin(a)))
    for x, y in candidates:
        if treelayout.dist_to_asphalt(x, y, patches) < 1.5:
            continue
        if any(hypot(x - sx, y - sy) < 8.0 for sx, sy in treelayout.SCENIC_STARTS):
            continue
        if any(details._seg_dist(x, y, a, b) < 3.2 for a, b in walk_segs):
            continue
        if not _avoid_lamps(x, y, c, 3.0):
            continue
        bad_spot = False
        for fx, fy, fr in c._furniture_spots:
            if fr >= 2.0 and hypot(x - fx, y - fy) < 5.0:
                bad_spot = True
                break
        if bad_spot:
            continue
        for ang in base_angles:
            ca, sa = cos(ang), sin(ang)
            ok = True
            for lx in (-1.3, 1.3):
                for ly in (-1.15, 1.15):
                    px = x + lx * ca - ly * sa
                    py = y + lx * sa + ly * ca
                    if not inside(px, py):
                        ok = False
                        break
                    if treelayout.dist_to_asphalt(px, py, patches) < 1.5:
                        ok = False
                        break
                    for obb in obbs:
                        if treelayout.obb_dist(px, py, obb) < 1.5:
                            ok = False
                            break
                    if not ok:
                        break
                    for a, b, w in c.paths:
                        if details._seg_dist(px, py, a, b) < w * .5 + 1.5:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if ok:
                return (x, y, ang)
    return None


def build(c):
    if getattr(c, '_streetfurniture_done', False):
        return getattr(c, '_streetfurniture_stats', {})
    patches = treelayout.asphalt_patches(c)
    obbs = details.scene_obbs(c)
    walk_segs = details.walk_polylines()
    stats = {'signs': [], 'cctv': [], 'booths': []}
    _place_signs_and_cctv(c, patches, obbs, walk_segs, stats)

    booth_specs = [
        ('金杏大道转角(612,-108)附近', (612.0, -108.0)),
        ('西南门/兰州路候选一(250,197.5)', (250.0, 197.5)),
        ('西南门/兰州路候选二(104.8,215)', (104.8, 215.0)),
    ]
    chosen_booths = []
    primary = _booth_spot(c, booth_specs[0][1], patches, obbs, walk_segs)
    if primary is not None:
        chosen_booths.append((booth_specs[0][0], primary))
    for label, target in booth_specs[1:]:
        spot = _booth_spot(c, target, patches, obbs, walk_segs)
        if spot is not None and all(hypot(spot[0] - b[1][0], spot[1] - b[1][1]) > 20.0 for b in chosen_booths):
            chosen_booths.append((label, spot))
            break

    for label, (x, y, ang) in chosen_booths:
        _place_item(c, 'booth', x, y, ang, .02, 'booths', stats)
        c.reserve(x, y, 3.4, 3.1)
        stats['booths'][-1]['label'] = label

    c._streetfurniture_done = True
    c._streetfurniture_stats = stats
    return stats
