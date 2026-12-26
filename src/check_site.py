"""Check nominal building envelopes, paths and infrastructure corridors.

No Blender runtime required. Run after src/build.py refreshes work/report.json.
"""
import itertools
import json
import math
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'src'))
import northhall
import northroads
import windcourt


def rect(x, y, w, d, a=0.0):
    return [(x + i * w * .5 * math.cos(a) - j * d * .5 * math.sin(a),
             y + i * w * .5 * math.sin(a) + j * d * .5 * math.cos(a))
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def pen(p, q):
    gap = 1e6
    for shape in (p, q):
        for (x, y), (u, v) in zip(shape, shape[1:] + shape[:1]):
            d = math.hypot(x - u, y - v)
            if not d:
                continue

            def proj(r):
                return [(i * (y - v) + j * (u - x)) / d for i, j in r]

            m, n = proj(p), proj(q)
            gap = min(gap, max(m) - min(n), max(n) - min(m))
            if gap < 0:
                return gap
    return gap


def _signed_area(poly):
    return sum(x * v - u * y for (x, y), (u, v) in zip(poly, poly[1:] + poly[:1])) / 2.0


def _ccw(poly):
    return list(poly) if _signed_area(poly) >= 0 else list(reversed(poly))


def _clip(subject, clipper):
    out = _ccw(subject)
    clipper = _ccw(clipper)
    for (ax, ay), (bx, by) in zip(clipper, clipper[1:] + clipper[:1]):
        if not out:
            return []
        inp = out
        out = []
        for p, q in zip(inp[-1:] + inp[:-1], inp):
            dx, dy = bx - ax, by - ay
            dp = dx * (p[1] - ay) - dy * (p[0] - ax)
            dq = dx * (q[1] - ay) - dy * (q[0] - ax)
            if dp >= -1e-9:
                out.append(p)
            if (dp >= -1e-9) != (dq >= -1e-9):
                t = dp / (dp - dq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def overlap_area(p, q):
    """Exact intersection area (m^2) of two convex polygons."""
    out = _clip(p, q)
    return abs(_signed_area(out)) if len(out) >= 3 else 0.0


def seg_convex_length(a, b, poly):
    """Length of segment a->b inside convex polygon (Cyrus-Beck)."""
    pts = _ccw(poly)
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        ex, ey = x2 - x1, y2 - y1
        f0 = (-ey) * (a[0] - x1) + ex * (a[1] - y1)
        df = (-ey) * dx + ex * dy
        if abs(df) < 1e-12:
            if f0 < 0:
                return 0.0
            continue
        t = -f0 / df
        if df > 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return 0.0
    return math.hypot(dx, dy) * max(0.0, t1 - t0)


def _local_to_world(lx, ly, ox, oy, a):
    return (ox + lx * math.cos(a) - ly * math.sin(a),
            oy + lx * math.sin(a) + ly * math.cos(a))


def build_envelopes(report):
    items = report['components']
    envelopes = [(b['name'], rect(*b['center'], b['width'], b['depth'], b.get('orientation', 0)))
                 for b in items
                 if 'width' in b and 'depth' in b
                 and b['name'] not in ('北区排球·羽毛球场馆', '风雨球场')]
    # northhall.OUTLINE is concave; SAT and convex clipping need its convex decomposition.
    for part in northhall.CONVEX_PARTS:
        envelopes.append(('北区排球·羽毛球场馆', list(part)))
    for name, x, y, w, d in report['footprints']:
        if name in ('智远楼', '南馆', '北馆', '南大门'):
            envelopes.append((name, rect(x, y, w, d)))
    # North track envelope and its background teaching/stair block in sports.py local coords.
    trk_local = ((-89, -47), (89, -47), (89, 47), (62, 66), (-62, 66), (-89, 47))
    bg_local = ((-46, 66.3), (32, 66.3), (32, 74), (-46, 74))
    trk_poly = [_local_to_world(x, y, 190, 442, 1.0) for x, y in trk_local]
    bg_poly = [_local_to_world(x, y, 190, 442, 1.0) for x, y in bg_local]
    envelopes.extend([
        ('南区田径场', rect(-8, 0, 119, 186)),
        ('北区田径场', trk_poly),
        ('北区田径场背景楼', bg_poly),
        ('游泳池', rect(44, -148, 74, 63)),
        ('体育馆', rect(-43, -152, 75, 52)),
        ('风雨球场', rect(*windcourt.CENTER, windcourt.WIDTH, windcourt.DEPTH, windcourt.ANGLE)),
    ])
    for b in items:
        if b.get('volumes'):
            envelopes.extend((b['name'], rect(*v[:5])) for v in b['volumes'])
        if 'court_bounds' in b and 'width' not in b:
            a, t, x, y = b['court_bounds']
            angle = b.get('court_angle', 0)
            u, v = .5 * (a + x), .5 * (t + y)
            cx = b['center'][0] + u * math.cos(angle) - v * math.sin(angle)
            cy = b['center'][1] + u * math.sin(angle) + v * math.cos(angle)
            envelopes.append((b['name'], rect(cx, cy, x - a, y - t, angle)))
        elif b['name'] in ('篮球场', '网球场'):
            x, y = b['center']
            envelopes.append((b['name'] + str((x, y)),
                              rect(x, y, 17 if b['name'] == '篮球场' else 14, 30)))
    return envelopes


def envelope_errors(envelopes):
    errors = []
    for (n, p), (m, q) in itertools.combinations(envelopes, 2):
        if n == m and n in ('室内运动中心', 'Maker Center'):
            continue  # components/volumes of a single joined building
        overlap = pen(p, q)
        if overlap > .1:
            errors.append(('collision', n, m, round(overlap, 2)))
    return errors


def path_errors(report, envelopes):
    errors = []
    # Keep min(w,5)口径: paths carry width+2*side, and curbs/canopies graze wider strips.
    for i, (a, b, w) in enumerate(report['paths']):
        dx, dy = b[0] - a[0], b[1] - a[1]
        pavement = rect((a[0] + b[0]) / 2, (a[1] + b[1]) / 2,
                        math.hypot(dx, dy), min(w, 5), math.atan2(dy, dx))
        for n, p in envelopes:
            if n == '南大门':
                continue
            overlap = pen(p, pavement)
            if overlap > .25:
                errors.append(('path', i, a, b, n, round(overlap, 2)))
    return errors


# Explicit, evidence-backed allowlists for 2D-envelope / asphalt overlaps.
# Key: (envelope name, rounded road segment endpoints). New overlaps fail.
ASPHALT_ALLOWLIST = {
    # 大件路文星段北半幅伸入南区网球场南半部（Wave 1/2 既有路/场冲突，Boss 裁决本轮不盲改，
    # 留独立验收者 R 用 #36/#37/#38 与高空机位实拍确认严重度后下轮专项处理）。
    ('南区网球场', (96.0, -212.0, 377.0, -209.0)):
        '既有文星段 w23 沥青与南区网球场南半部重叠，待 R 实拍裁决后专项整改',
    # 架空连廊跨越车行道：3D 实测 y[182,190] 沥青带内 0 顶点低于 2m，连廊净高 3.47m，
    # 立柱不落在沥青上（check_site 2D 包络不区分标高）。
    ('博识楼 · 纵向连廊', (536.0, 186.0, 826.0, 186.0)):
        '实验区架空纵廊跨越 y=186 道路，实测跨沥青净高 3.47m、无立柱落沥青',
}

CORRIDOR_ALLOWLIST = {}
RESERVE_ALLOWLIST = {}


def _road_entries(report):
    roads = []
    seen = set()
    for a, b, w in report.get('road_surfaces', []):
        key = (round(a[0], 1), round(a[1], 1), round(b[0], 1), round(b[1], 1), round(w, 2))
        if key not in seen:
            seen.add(key)
            roads.append((a, b, w))
    for a, b, w in northroads.CAR_ROADS:
        key = (round(a[0], 1), round(a[1], 1), round(b[0], 1), round(b[1], 1), round(w, 2))
        if key not in seen:
            seen.add(key)
            roads.append((a, b, w))
    return roads


def asphalt_errors(report, envelopes):
    errors = []
    for a, b, w in _road_entries(report):
        road = rect((a[0] + b[0]) / 2, (a[1] + b[1]) / 2,
                    math.hypot(b[0] - a[0], b[1] - a[1]), w, math.atan2(b[1] - a[1], b[0] - a[0]))
        road_key = (round(a[0], 1), round(a[1], 1), round(b[0], 1), round(b[1], 1))
        for n, p in envelopes:
            if n == '南大门':
                continue  # 南大门门楼横跨入校车道（架空门洞）
            area = overlap_area(p, road)
            if area > 0.25 and (n, road_key) not in ASPHALT_ALLOWLIST:
                errors.append(('asphalt', n, (a, b, w), round(area, 2)))
    return errors


# 民大路走廊 reserve(337,122,1055,28) → X[-190.5,864.5], Y[108,136]
MINDA_CORRIDOR_RECT = rect(337, 122, 1055, 28)


def corridor_errors(envelopes):
    errors = []
    for n, p in envelopes:
        if n == '南大门':
            continue
        area = overlap_area(p, MINDA_CORRIDOR_RECT)
        if area > 0.25 and n not in CORRIDOR_ALLOWLIST:
            errors.append(('corridor', n, round(area, 2)))
    return errors


def reserve_errors(report, envelopes):
    errors = []
    bands = report.get('right_of_way_reserves', [])
    band_rects = [rect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0) for x0, y0, x1, y1 in bands]
    for n, p in envelopes:
        if n == '南大门':
            continue
        for (x0, y0, x1, y1), band in zip(bands, band_rects):
            area = overlap_area(p, band)
            key = (n, (round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)))
            if area > 0.25 and key not in RESERVE_ALLOWLIST:
                errors.append(('reserve', n, (x0, y0, x1, y1), round(area, 2)))
    return errors


def wall_court_errors(report, envelopes):
    errors = []
    court_names = ('南区田径场', '北区田径场', '北区室外篮球场', '风雨球场')
    courts = [(n, p) for n, p in envelopes if n in court_names]
    for b in report['components']:
        if b['name'] == '南区网球场' and 'court_bounds' in b:
            x0, y0, x1, y1 = b['court_bounds']
            a, t, r, bb = x0 + b['center'][0], y0 + b['center'][1], x1 + b['center'][0], y1 + b['center'][1]
            courts.append(('南区网球场', rect((a + r) / 2, (t + bb) / 2, r - a, bb - t)))
    wall_segments = report.get('wall_segments', [])
    for n, p in courts:
        length = sum(seg_convex_length(seg[0], seg[1], p) for seg in wall_segments)
        if length > 0.1:
            errors.append(('wall-court', n, round(length, 3)))
    # Explicit south tennis fence cage check (X[102.91,165.09], Y[-205.70,-174.30]).
    fence = rect((102.91 + 165.09) / 2, (-205.70 - 174.30) / 2, 165.09 - 102.91, 205.70 - 174.30)
    fence_length = sum(seg_convex_length(seg[0], seg[1], fence) for seg in wall_segments)
    if fence_length > 0.1:
        errors.append(('wall-court', '南区网球场围网', round(fence_length, 3)))
    return errors


def gate_self_test(report, envelopes):
    """Mutation self-test: prove the new gates catch known historical encroachments."""
    failures = []
    # 1. Old supermarket at (758,123,42,16) must trigger corridor AND reserve errors.
    old_supermarket = ('后勤服务大厅 · 民大超市', rect(758, 123, 42, 16))
    injected = envelopes + [old_supermarket]
    if not any(row[0] == 'corridor' and row[1] == old_supermarket[0] for row in corridor_errors(injected)):
        failures.append('旧超市 (758,123,42,16) 注入未触发民大路走廊报错')
    if not any(row[0] == 'reserve' and row[1] == old_supermarket[0] for row in reserve_errors(report, injected)):
        failures.append('旧超市 (758,123,42,16) 注入未触发基础设施 reserve 报错')
    # 2. Synthetic 10x10 building placed on C28 asphalt centerline must trigger asphalt error.
    fake_road_blocker = ('自检注入压路建筑', rect(170.0, 197.5, 10, 10))
    injected_road = envelopes + [fake_road_blocker]
    if not any(row[0] == 'asphalt' and row[1] == fake_road_blocker[0] for row in asphalt_errors(report, injected_road)):
        failures.append('注入路面建筑 (170,197.5,10,10) 未触发压沥青报错')
    # 3. Synthetic wall segment cutting through south tennis cage must trigger wall-court error.
    saved = report.get('wall_segments', [])
    try:
        report['wall_segments'] = saved + [[[134.0, -210.0], [134.0, -170.0]]]
        if not any(row[0] == 'wall-court' for row in wall_court_errors(report, envelopes)):
            failures.append('注入穿南网球场围墙线段未触发围墙穿场报错')
    finally:
        report['wall_segments'] = saved
    return failures


def main():
    report = json.loads((root / 'work' / 'report.json').read_text())
    envelopes = build_envelopes(report)
    errors = (envelope_errors(envelopes)
              + path_errors(report, envelopes)
              + asphalt_errors(report, envelopes)
              + corridor_errors(envelopes)
              + reserve_errors(report, envelopes)
              + wall_court_errors(report, envelopes))
    self_test_failures = gate_self_test(report, envelopes)
    print(f"{len(envelopes)} envelopes, {len(report['paths'])} path segments, {len(errors)} warnings")
    for row in errors:
        print(*row)
    if self_test_failures:
        for failure in self_test_failures:
            print('SELF-TEST FAIL:', failure)
        raise SystemExit(1)
    if errors:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
