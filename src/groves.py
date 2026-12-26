"""Supplementary canopy and understory for the interpreted campus plan.

The Esri satellite reference (work/blocks/ref-satellite.jpg) guides the grove
footprints. The university fly-through (work/film/ref-air.jpg and the stills
in work/green) guides layering and the retained gaps. Coordinates are scene
metres. The reference images are used only for visual interpretation.
"""
from collections import defaultdict
from math import atan2, cos, floor, hypot, sin, sqrt, tau
from random import Random

from mathutils import Matrix
from mathutils.bvhtree import BVHTree

from geo import G, collection, link
from lake import MONUMENT_CENTER, _bank_loop, _shoreline, bridge_layout
from plan import BOUNDARY, GATE, LAKE, _dist2, inside
from square import CENTER as PLAZA


# Grove centre, ellipse radii, maximum tree count. Each ellipse describes a
# pocket of lawn or a courtyard, with the final positions clipped to the site.
GROVES = (
    ('梦云湖两岸', 'shore', (
        (262, -77, 12, 25, 10), (271, -55, 10, 29, 9),
        (272, -18, 15, 16, 8), (282, 7, 19, 13, 8),
        (305, 13, 14, 13, 5), (354, 10, 17, 11, 5),
        (379, 2, 19, 18, 10), (387, -30, 13, 23, 8),
        (380, -79, 21, 21, 11), (354, -103, 18, 9, 7),
        (305, -103, 18, 10, 7), (265, -108, 15, 19, 8),
    )),
    ('南区生活庭院', 'court', (
        (122, -66, 28, 34, 12), (153, -36, 23, 32, 11),
        (211, -57, 21, 24, 11), (218, 8, 17, 24, 9),
        (128, 64, 28, 31, 15), (202, 84, 30, 21, 12),
        (166, -134, 47, 11, 12), (245, -174, 35, 13, 12),
        (295, -132, 32, 10, 9), (342, -174, 25, 12, 8),
        (-154, 9, 32, 68, 16), (-144, -98, 35, 38, 12),
        (853, -52, 29, 30, 12), (870, -120, 32, 40, 13),
        (871, -178, 32, 30, 10),
    )),
    ('北区生活庭院', 'court', (
        (132, 195, 30, 45, 13), (210, 193, 27, 25, 11),
        (204, 249, 29, 28, 14), (154, 284, 35, 37, 15),
        (271, 235, 33, 50, 16), (339, 192, 36, 34, 13),
        (354, 257, 34, 35, 15), (353, 314, 34, 25, 11),
        (334, 365, 36, 20, 12), (329, 416, 35, 36, 16),
        (394, 384, 31, 25, 10), (420, 424, 39, 27, 12),
    )),
    ('教学楼间', 'court', (
        (440, -34, 25, 16, 8), (513, -33, 26, 20, 9),
        (428, -58, 17, 15, 7), (531, -58, 17, 17, 8),
        (580, 245, 25, 23, 9), (659, 251, 25, 23, 9),
        (598, 326, 45, 11, 11), (701, 329, 38, 11, 10),
        (797, 296, 24, 26, 11), (816, 240, 18, 44, 13),
        (767, 141, 56, 13, 12), (785, 88, 29, 16, 10),
        (716, -8, 28, 12, 7), (757, -65, 32, 19, 11),
    )),
    ('两馆与腾飞广场外缘', 'formal', (
        (543, 52, 18, 30, 10), (573, 49, 17, 18, 8),
        (420, 38, 15, 16, 7), (432, 87, 21, 19, 9),
        (529, 70, 17, 21, 8), (673, 79, 21, 17, 9),
        (571, -42, 14, 21, 7), (643, -43, 13, 22, 7),
        (649, -105, 21, 12, 7),
    )),
    ('公园与路堑外缘', 'park', (
        (448, -159, 27, 27, 16), (487, -169, 22, 20, 13),
        (528, -162, 25, 23, 14), (697, -155, 25, 13, 11),
        (745, -163, 29, 20, 15), (780, -176, 24, 24, 13),
        (409, 255, 15, 37, 9), (461, 298, 31, 18, 13),
        (513, 224, 20, 16, 9), (519, 247, 17, 12, 10),
        (512, 276, 17, 18, 8),
        (578, 103, 33, 9, 8), (687, 154, 61, 16, 14),
    )),
)

# These four legacy reservations keep the old random planting pass out of
# composed gardens. Here the real paths, water, banks and hardscape do that.
GARDEN_RESERVES = {
    (252.0, -105.5, 410.0, 13.5),   # 梦云湖
    (401.0, 193.5, 501.0, 294.5),   # 映月潭
    (408.0, -195.0, 556.0, -127.0), # 南门西侧园地
    (668.5, -210.5, 815.5, -135.5), # 南门东侧园地
}

# Radius of the open corridor alongside each approach or sightline.
CLEARINGS = (
    ((GATE[0], GATE[1] - 24), PLAZA, 18),
    (PLAZA, (605, 13), 18),
    ((485, 13), (485, 105), 14),
    ((595.8, 65.5), (564.47, 57.6), 11.5),  # 北馆步行机位与东门门廊两端
    ((95, 122), (565, 122), 15.5),  # 民大路步行轴
    ((563, 122), (850, 122), 15.5), # 东侧敞口
    ((584, 82), (604, 33), 8),
    ((571, -64), (592, PLAZA[1]), 5),  # 双堂连廊至腾飞广场
    ((619, PLAZA[1]), (642, -66), 6),  # 腾飞广场东侧
    ((619, -44), (636, -44), 6),    # 钟塔脚与东侧入口
)


def _lake_clearings():
    def world(xy):
        return (LAKE[0]+xy[0], LAKE[1]+xy[1])

    yield LAKE, world(MONUMENT_CENTER), 7
    approaches = {'南栈桥': ((329, -128), 9),
                  '北栈桥': ((331, 46), 9),
                  '东栈桥': ((412, -37), 5)}
    for bridge in bridge_layout():
        end, radius = approaches[bridge['name']]
        sections = bridge['sections']
        shore = min(sections, key=lambda s: abs(s['station'] - bridge['shore_station']))
        bank = world(shore['center'])
        landing = world(sections[-1]['center'])
        yield LAKE, bank, radius
        yield bank, landing, radius
        yield landing, end, radius

# Height bands for overstory and younger trees. *platanus* is the nursery's
# legacy key for camphor, the evergreen used for most new canopy.
STYLES = {
    'shore': ((9.2, 12.8), (4.4, 6.9), ('platanus', 'platanus', 'platanus', 'broad')),
    'court': ((9.3, 13.3), (4.5, 7.1), ('platanus', 'platanus', 'broad', 'ginkgo')),
    'formal': ((6.8, 9.5), (3.6, 5.8), ('platanus', 'platanus', 'ginkgo', 'broad')),
    'park': ((10.0, 14.0), (4.8, 7.5), ('platanus', 'platanus', 'platanus', 'broad')),
}
TREE_LIMIT = 340
CELL = 12
SHRUBS = ('#2F5134', '#35593A', '#3B5A37', '#41633C')
GROUND = ('#5C7945', '#6C8950', '#7F9756', '#849E60')

# Broken runs along lawns outside the pavement. A gap may also be opened by
# an existing crosswalk, access path, planter or tree pit.
VERGES = (
    ('林荫大道南侧', (414, -129.8), (544, -129.8), 17),
    ('林荫大道北侧', (415, -104.4), (544, -104.4), 15),
    ('明德楼外缘', (410, 11.8), (536, 11.8), 10),
    ('朝向智远楼的湖岸', (267, 15), (392, 15), 10),
    ('北区食堂外庭', (334, 370), (414, 370), 7),
    ('民大路东侧坡顶', (574, 153.7), (817, 153.7), 16),
)


def _hardscape(c):
    """Project real pads, constructed paths and garden features onto the plan."""
    vertices = []
    faces = []

    def add(points, polygons):
        offset = len(vertices)
        vertices.extend((x, y, 0) for x, y, _ in points)
        faces.extend(tuple(i + offset for i in face) for face in polygons)

    for builder in (c.pads, c.street, c.detail, c.garden):
        for points, polygons, _ in builder.parts.values():
            add(points, polygons)

    for coll in (c.c[2], c.c[6], c.c[10], c.plants.coll, c.c[12]):
        for obj in coll.all_objects:
            if obj.type != 'MESH' or obj.data.name.startswith('苗圃_'):
                continue
            if coll == c.c[2] and not obj.name.startswith('梦云湖 ·'):
                continue
            if obj.name.startswith(('行人', '下穿道车辆')):
                continue
            if obj.name in ('梦云湖 · 临水草坡', '梦云湖 · 湖畔草地'):
                continue
            # The Campus builders have not reached their view-layer update.
            mx = Matrix.LocRotScale(obj.location, obj.rotation_euler, obj.scale)
            add((mx @ v.co for v in obj.data.vertices), (p.vertices for p in obj.data.polygons))

    # General Campus.building fronts face local south and may have an offset
    # centre door. Keep their approaches clear past the actual entrance pad.
    for item in c.stats:
        if 'kind' not in item or 'width' not in item or 'depth' not in item or 'orientation' not in item:
            continue
        x, y = item['center']
        angle = item['orientation']
        u, v = cos(angle), sin(angle)
        d = item['depth'] / 2
        w = min(8.0, item['width'] * .45)
        front = ((x + a*u - b*v, y + a*v + b*u, 0)
                 for a, b in ((-w, -d), (w, -d), (w, -d-8), (-w, -d-8)))
        add(front, ((0, 1, 2, 3),))
    return BVHTree.FromPolygons(vertices, faces)


def _disk(rng, patch):
    x, y, width, depth, _ = patch
    angle, t = rng.random() * tau, sqrt(rng.random())
    return x + cos(angle)*width*t, y + sin(angle)*depth*t


def _crown_bounds(mesh):
    return max(hypot(v.co.x, v.co.y) for v in mesh.vertices)


def _mature_avenue(obj, envelope, reserves, paths):
    """Grow the existing staggered avenue into the clear upper verge."""
    x, y, _ = obj.location
    offset = abs(y + 117)
    if '_ginkgo_' not in obj.data.name or not (412 <= x <= 574 and 7.2 < offset < 10.2):
        return
    # Allow broad crowns over the verge, with a clear lane over the film
    # centreline. Preserve the openings formed by crossing roads and pads.
    radius = envelope * max(abs(obj.scale.x), abs(obj.scale.y))
    limit = offset - 2.7
    for west, south, east, north in reserves:
        limit = min(limit, hypot(max(west-x, 0, x-east),
                                 max(south-y, 0, y-north)) - .55)
    for a, b, width in paths:
        if abs(a[1] - b[1]) > abs(a[0] - b[0]) and width >= 2.6:
            limit = min(limit, sqrt(_dist2(x, y, a, b)) - width - .30)
    if limit <= radius:
        return
    size = .5 + .5*cos(x*.052 + (1.9 if y < -117 else 0))
    factor = min(1.16 + .11*size, limit / radius)
    obj.scale.x *= factor
    obj.scale.y *= factor
    obj.scale.z *= 1 + (.075 + .045*size) * min(1, (factor-1)/.16)


def _trim_existing_crown(obj, envelope, footprints):
    """Limit inherited round crowns where the new tips reach a building."""
    if not any(key in obj.data.name for key in ('_broad_', '_platanus_')):
        return
    x, y, _ = obj.location
    radius = envelope * max(abs(obj.scale.x), abs(obj.scale.y))
    margin = .20
    nearby = []
    for _, u, v, w, d in footprints:
        dx, dy = abs(x-u) - w/2, abs(y-v) - d/2
        if dx >= radius + margin or dy >= radius + margin:
            continue
        distance = hypot(max(0., dx), max(0., dy))
        if margin < distance < radius + margin:
            nearby.append((u, v, w/2+margin, d/2+margin, distance))
    if not nearby:
        return
    mx = Matrix.LocRotScale(obj.location, obj.rotation_euler, obj.scale)
    points = [mx @ p.co for p in obj.data.vertices if p.co.z > 2]
    limit = radius
    for u, v, w, d, distance in nearby:
        if any(abs(p.x-u) < w and abs(p.y-v) < d for p in points):
            limit = min(limit, distance - margin)
    if limit < radius:
        factor = max(.75, limit/radius)
        obj.scale.x *= factor
        obj.scale.y *= factor


def _shrub(g, rng, x, y, size, angle, stretch=1.0, z=0, *, fits=None, occupied=None):
    """A joined low bed with a taller interior and a taper at the lawn edge."""
    u, v = cos(angle), sin(angle)
    width = size / stretch
    radius = width*.47
    parts = []
    for longitudinal, transverse, crown in ((-.48, .06, .27), (-.17, -.18, .39),
                                            (.17, .14, .47), (.52, -.04, .31),
                                            (.12, -.33, .18)):
        a = longitudinal * size
        b = (transverse + rng.uniform(-.07, .07)) * width
        parts.append((x + a*u - b*v, y + a*v + b*u, crown))
    # Test the individual lobes of the bed against the hardscape BVH.
    # A circular test around the entire bed would reject narrow green strips.
    if fits is not None and any(not fits(px, py, radius) for px, py, _ in parts):
        return False
    tone = rng.randrange(2)
    for px, py, crown in parts:
        h = width * crown * rng.uniform(.88, 1.07)
        # End caps and the outer foliage are low enough for the lawn to read
        # as one space between beds. No upright barrier around the paths.
        g.ell((px, py, z + .61*h), (width*.43, width*.42, h),
              GROUND[tone] if crown < .24 else SHRUBS[tone + (crown < .33)], 7, 4)
        if occupied is not None:
            occupied(px, py, radius)
    return True


def _finish_understory(g):
    for obj in g.finish():
        faces = obj.data.polygons
        faces.foreach_set('use_smooth', [True] * len(faces))
        obj.data.update()


def _turf(g, rng, x, y, size):
    # A low leaf fan in small groups under and between the shrub masses.
    for _ in range(3):
        a = rng.random() * tau
        px, py = x + size*.40*cos(a), y + size*.40*sin(a)
        for i in range(4):
            t = a + i*tau/4 + rng.uniform(-.35, .35)
            u, v = cos(t), sin(t)
            width, height = rng.uniform(.05, .09), rng.uniform(.13, .27)
            reach = size * rng.uniform(.22, .47)
            g.mesh(((px+width*v, py-width*u, -.012),
                    (px-width*v, py+width*u, -.012),
                    (px+reach*.40*u-width*.55*v, py+reach*.40*v+width*.55*u, height*.77),
                    (px+reach*.40*u+width*.55*v, py+reach*.40*v-width*.55*u, height*.77),
                    (px+reach*u, py+reach*v, height)), ((0, 1, 2, 3), (3, 2, 4)),
                   rng.choice(GROUND))


def _lake_margin(c, g, rng, low_fits, occupied):
    """Small shrub groups embedded in the graded lawn inside the lake walk."""
    lawn = c.c[2].all_objects.get('梦云湖 · 临水草坡')
    if lawn is None:
        return
    mx = Matrix.LocRotScale(lawn.location, lawn.rotation_euler, lawn.scale)
    ground = BVHTree.FromPolygons([mx @ v.co for v in lawn.data.vertices],
                                  [p.vertices for p in lawn.data.polygons])
    shelf = _bank_loop(_shoreline(), 2.95)
    g.group('环湖步道内侧')
    # The campus fly-through shows small lobes in discrete lawn pockets.
    # Preserve the open area in front of the monument and the bridge axes.
    for i in range(2, len(shelf), 5):
        u, v = shelf[i]
        if u < -42 and -18 < v < 16:
            continue
        x, y = LAKE[0] + u, LAKE[1] + v
        size = rng.uniform(.74, 1.16)
        if not low_fits(x, y, size):
            continue
        hit, *_ = ground.ray_cast((x, y, 1), (0, 0, -1), 1)
        if hit is not None:
            next_u, next_v = shelf[(i+1) % len(shelf)]
            _shrub(g, rng, x, y, size, atan2(next_v-v, next_u-u), 1.15, hit.z - .016)
            occupied(x, y, size)


def enrich(c):
    """Add instanced canopy and batched low planting after commons.enrich."""
    rng = Random(20261218)
    mesh_bounds = {m: _crown_bounds(m) for m in c.plants.cache.values()}
    trees = defaultdict(list)
    shrubs = defaultdict(list)
    reserves = [b for b in c.reserved if b not in GARDEN_RESERVES]
    border = list(zip(BOUNDARY, BOUNDARY[1:] + BOUNDARY[:1]))
    paths = [(a, b, w / 2 + .55) for a, b, w in c.paths]
    paths.extend(CLEARINGS)
    paths.extend(_lake_clearings())

    def cell(x, y):
        return floor(x / CELL), floor(y / CELL)

    def neighbours(grid, x, y):
        i, j = cell(x, y)
        for a in range(i-2, i+3):
            for b in range(j-2, j+3):
                yield from grid.get((a, b), ())

    for obj in c.plants.coll.all_objects:
        if obj.type == 'MESH' and obj.data.name.startswith('苗圃_'):
            x, y, _ = obj.location
            if obj.data not in mesh_bounds:
                mesh_bounds[obj.data] = _crown_bounds(obj.data)
            envelope = mesh_bounds[obj.data]
            _mature_avenue(obj, envelope, reserves, paths)
            _trim_existing_crown(obj, envelope, c.rectangles)
            r = envelope * max(abs(obj.scale.x), abs(obj.scale.y))
            grid = shrubs if '_bush_' in obj.data.name else trees
            grid[cell(x, y)].append((x, y, r))

    hardscape = _hardscape(c)
    # Keep the three lake landings and their open lawns. The projected ring
    # protects the actual waterfront geometry as well as paths within parks.
    variants = {'std': defaultdict(list), 'lite': defaultdict(list)}
    for kind in ('platanus', 'broad', 'ginkgo'):
        variants['std'][kind] = [c.plants.mesh_for(kind, v, 'std')
                                 for v in range(4 if kind == 'ginkgo' else 6)]
        variants['lite'][kind] = [c.plants.mesh_for(kind, v, 'lite') for v in range(6)]
    for pool in variants.values():
        for meshes in pool.values():
            for mesh in meshes:
                if mesh not in mesh_bounds:
                    mesh_bounds[mesh] = _crown_bounds(mesh)

    def fits(x, y, radius):
        if not inside(x, y):
            return False
        if any(_dist2(x, y, a, b) <= (radius + .6)**2 for a, b in border):
            return False
        if any(hypot(max(a-x, 0, x-b), max(s-y, 0, y-t)) <= radius + .40
               for a, s, b, t in reserves):
            return False
        if any(_dist2(x, y, a, b) <= (w + radius)**2 for a, b, w in paths):
            return False
        return hardscape.find_nearest((x, y, 0), radius + .45)[0] is None

    def low_fits(x, y, radius):
        return (fits(x, y, radius)
                and all(hypot(x-a, y-b) >= radius + .75 for a, b, _ in neighbours(trees, x, y))
                and all(hypot(x-a, y-b) >= radius + r + .55 for a, b, r in neighbours(shrubs, x, y)))

    def occupied(x, y, radius):
        shrubs[cell(x, y)].append((x, y, radius))

    grove_collection = collection('林荫补植', c.plants.coll)
    added = 0
    for zone, style, patches in GROVES:
        low = G(grove_collection, f'绿地 · {zone}')
        low.group('灌木与草坪边缘')
        tall, young, kinds = STYLES[style]
        pool = variants['lite' if style in ('court', 'park') else 'std']
        mature_fraction = .63 if style == 'formal' else .78
        for patch in patches:
            _, _, _, _, target = patch
            count = 0
            for _ in range(target * 13):
                if count >= target or added >= TREE_LIMIT:
                    break
                x, y = _disk(rng, patch)
                height = rng.uniform(*(tall if rng.random() < mature_fraction else young))
                meshes = pool[kinds[rng.randrange(len(kinds))]]
                if not meshes:
                    continue
                mesh = meshes[rng.randrange(len(meshes))]
                vz = height / 9.9
                xy = vz * rng.uniform(.92, 1.12)
                radius = mesh_bounds[mesh] * xy
                if not fits(x, y, radius + .52):
                    continue
                if any(hypot(x-a, y-b) < max(3.2, .69*(r+radius))
                       for a, b, r in neighbours(trees, x, y)):
                    continue
                if any(hypot(x-a, y-b) < r + .55 for a, b, r in neighbours(shrubs, x, y)):
                    continue
                link(grove_collection, f'乔木 · {zone}', mesh, (x, y, .01),
                     rng.random() * tau, (xy, xy, vz))
                trees[cell(x, y)].append((x, y, radius))
                count += 1
                added += 1

            # Keep the low layer in discrete pockets, with mown grass between
            # them. A pocket's full envelope must fit the walkable scene.
            count = 0
            pockets = max(2, target // 3)
            for _ in range(pockets * 15):
                if count == pockets:
                    break
                x, y = _disk(rng, patch)
                shape = rng.random()
                long_bed = shape < .30 and style in ('court', 'formal')
                size = rng.uniform(1.52, 2.22) if long_bed else rng.uniform(.90, 1.60)
                radius = size + .08
                if not low_fits(x, y, radius):
                    continue
                if shape < .84:
                    angle = rng.choice((0, tau/4)) if long_bed else rng.random()*tau
                    _shrub(low, rng, x, y, size, angle, 1.4 if long_bed else 1)
                else:
                    _turf(low, rng, x, y, size)
                occupied(x, y, radius)
                count += 1
        _finish_understory(low)

    edges = G(grove_collection, '绿地')
    for label, (ax, ay), (bx, by), count in VERGES:
        edges.group(label)
        angle = atan2(by-ay, bx-ax)
        nx, ny = -sin(angle), cos(angle)
        for j in range(count):
            t = (j + rng.uniform(.25, .75)) / count
            centre = (ax + (bx-ax)*t, ay + (by-ay)*t)
            size = rng.uniform(2.05, 3.12)
            for offset in (0, 1.4, -1.4, 2.65, -2.65):
                x, y = centre[0] + nx*offset, centre[1] + ny*offset
                if _shrub(edges, rng, x, y, size, angle + rng.uniform(-.22, .22), 1.55,
                          fits=low_fits, occupied=occupied):
                    break
    _lake_margin(c, edges, rng, low_fits, occupied)
    _finish_understory(edges)

    c.plants.n += added

    import treelayout
    treelayout.add_curated_belts(c)
    treelayout.enforce_clearance(c)
