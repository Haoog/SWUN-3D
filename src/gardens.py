"""Public gardens for Campus.plazas(), in the shared campus metre coordinates.

Esri World Imagery fixes the folded crossing and planting masses at Yingyue
Pond. The bridge, pavilion and fountain use the ground panorama proportions.
The campus datum and the west/east bridge approaches use the existing model.
"""
from math import atan2, ceil, cos, hypot, radians, sin, tan, tau
from random import Random

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from geo import G, material, sidefaces


POND_Z = -.52
EAST_WATER_Z = -.30
PATH_Z = .055

# Counterclockwise; preserve the original west tip and the south approach.
POND_SHORE = (
    (427, 207), (443, 205), (456, 208), (473, 215), (481, 222),
    (484, 230), (480, 238), (481, 244), (487, 252), (485, 261),
    (477, 267), (472, 276), (462, 279), (452, 275), (443, 270),
    (438, 263), (440, 255), (444, 248), (450, 240), (450, 235),
    (442, 231), (433, 229), (422, 231), (414, 228), (411, 222),
    (418, 213),
)

# Crossings deliberately keep the two orthogonal changes of heading legible.
POND_BRIDGE = (
    (444, 238.5, PATH_Z), (449.5, 239.0, .33), (461.0, 240.0, .33),
    (460.1, 250.2, .33), (489.6, 252.75, .33), (494.7, 253.2, PATH_Z),
)
POND_BRIDGE_WIDTH = 2.46
POND_PAVILION_HALF = 1.75
POND_COLUMN_OFFSET = 1.51
# Register the circular wake in the 2018 overhead against the two folded turns.
POND_FOUNTAIN = (445.6, 221.4)
POND_PAVING = ('#A39787', '#9F9384', '#A99D8D', '#A59B8D', '#AA9E8F')
POND_JOINT = '#847B70'
POND_GRANITE = '#C0AC89'
POND_WOOD = '#774438'
POND_WOOD_DARK = '#69382E'

EAST_BRIDGE = (
    (799, -154.2, PATH_Z), (803.5, -156.0, .24),
    (812.1, -159.44, .24), (816, -161, PATH_Z),
)

POND_WALKS = (
    ('南岸步道', 2.7, ((478, 193), (469, 196.8), (461, 200), (449, 201.5),
                     (434, 201), (419, 205), (407, 215), (406, 226),
                     (412, 235.5), (428, 236), (440, 236.8), (444, 238.5))),
    ('南岸入口', 2.6, ((469, 196.8), (465, 201), (464, 207.2))),
    ('西北岸步道', 2.55, ((444, 238.5), (437.5, 242), (437, 249),
                       (429, 260), (431, 271), (440, 276.8), (448.5, 276.7), (457, 284),
                       (469, 285), (478.5, 278.3))),
    ('东岸步道', 2.65, ((494.7, 253.2), (495, 243), (490, 232), (489, 220),
                     (483, 210), (475, 205), (470, 201), (464, 196))),
    ('东岸接径', 2.7, ((494.7, 253.2), (496, 256))),
)
# East side only. The southern reach bends under crowns before the existing
# diagonal footpath. North of that path the water is visible again at the bridge.
EAST_REACH = (
    (688, -187, 2.8), (697, -187, 4.1), (707, -192, 4.5),
    (720, -192, 3.9), (735, -188, 3.0), (747, -182, 2.9),
    (760, -179.5, 3.4), (772, -182.5, 4.2), (781.5, -193, 5.9),
    (788, -199.7, 6.6), (798, -200, 5.9), (804, -194, 4.9),
    (806.7, -185, 2.5),
)
EAST_UPPER_SHORE = (
    (805, -171.5), (809, -171.3), (811.8, -166.7), (812.2, -160),
    (812.2, -154.3), (814, -151.1), (812.5, -147.9), (808.9, -148),
    (806, -152), (804.5, -157), (805.8, -163.5), (804.1, -168),
)
SOUTH_WALKS = (
    ('南门西侧', '林下曲径', 2.6,
     ((428.5, -137.35), (437, -149), (450, -154), (463, -149.8),
      (474, -152), (482, -158.5), (483, -169), (496, -165),
      (505, -155), (517, -150), (531, -150.5), (542, -145), (550, -137.67))),
    ('南门东侧', '林下曲径', 2.6,
     ((673.4, -147), (681, -159), (677.7, -169.8), (680, -176.8),
      (691.5, -180.5), (703, -174.5), (716, -176), (732, -178),
      (741, -173), (741, -162), (745, -155.9))),
    ('南门东侧', '沿水步道', 2.35,
     ((741, -169), (751, -172.2), (763, -171), (776, -172.8),
      (790, -174.1), (797.5, -174.8))),
)

GRASS = ('#89AA65', '#85AB64', '#92AF71')
STONE = ('#A7AA96', '#B5B4A4', '#95998A', '#C0BDB0', '#8A9182')
PAVERS = ('#CCC3AF', '#C9C0AB', '#CDC5B4', '#C6BDAA')


def _pairs(points):
    return zip(points, points[1:])


def _ring_pairs(points):
    return zip(points, points[1:] + points[:1])


def _area2(points):
    return sum(a[0] * b[1] - a[1] * b[0] for a, b in _ring_pairs(points))


def _inside(point, ring):
    x, y = point
    return sum(
        (a[1] > y) != (b[1] > y)
        and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        for a, b in _ring_pairs(ring)
    ) % 2 == 1


def _distance(point, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    x, y = point[0] - a[0], point[1] - a[1]
    t = min(1, max(0, (x * dx + y * dy) / (dx * dx + dy * dy)))
    return hypot(x - t * dx, y - t * dy)


def _smooth(points, step=1.35, closed=False):
    """Catmull-Rom sampling of hand placed controls, keeping every control."""
    count = len(points)
    for i in range(count if closed else count - 1):
        a, b = points[i], points[(i + 1) % count]
        p = points[(i - 1) % count] if closed or i else a
        q = points[(i + 2) % count] if closed or i + 2 < count else b
        sections = max(1, ceil(hypot(b[0] - a[0], b[1] - a[1]) / step))
        for j in range(sections):
            t = j / sections
            yield tuple(
                v + .5 * t * (w - u + t * (2*u - 5*v + 4*w - z
                                            + t * (3*v - u - 3*w + z)))
                for u, v, w, z in zip(p, a, b, q)
            )
    if not closed:
        yield points[-1]


def _left(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    return -dy / length, dx / length


def _offset(points, widths, closed=False):
    normals = [_left(a, b) for a, b in (_ring_pairs(points) if closed else _pairs(points))]
    for i, (point, width) in enumerate(zip(points, widths)):
        incoming = normals[i - 1] if closed or i else normals[0]
        outgoing = normals[i % len(normals)] if closed or i < len(normals) else normals[-1]
        # Miter reaches the true width on both straight legs of a folded deck.
        scale = width / (1 + incoming[0] * outgoing[0] + incoming[1] * outgoing[1])
        yield tuple(point[k] + scale * (incoming[k] + outgoing[k]) for k in range(2))


def _shore(points):
    rim = tuple(_smooth(points, closed=True))
    return rim if _area2(rim) > 0 else rim[::-1]


def _channel_shore():
    sections = tuple(_smooth(EAST_REACH))
    center = tuple((x, y) for x, y, _ in sections)
    widths = tuple(w / 2 for _, _, w in sections)
    left = tuple(_offset(center, widths))
    right = tuple(_offset(center, [-w for w in widths]))
    # The dark reaches end in vegetation. Round the visible caps.
    sample = list(range(0, len(center) - 1, 3)) + [len(center) - 1]
    return _shore(tuple(right[i] for i in sample) + tuple(left[i] for i in reversed(sample)))


def _cut_ground(base, holes):
    """Replace just the grass caps with constrained triangles sharing each bank lip."""
    points, faces, colors = base.parts['南北草坪与中央步行区']
    caps = {}
    for hole in holes:
        for index, face in enumerate(faces):
            if len(face) < 5 or any(points[i][2] != 0 for i in face):
                continue
            outline = tuple(points[i][:2] for i in face)
            if _inside(hole[0], outline):
                break
        else:
            raise ValueError('Cannot locate the unfinished campus grass cap for gardens')
        if not all(_inside(p, outline) for p in hole):
            raise ValueError('A garden bank crosses the campus grass cap')
        caps.setdefault(index, [outline]).append(hole)

    for index, rings in sorted(caps.items(), reverse=True):
        face = faces[index]
        source_points, contours = [], []
        for ring in rings:
            start = len(source_points)
            contours.append(list(range(start, start + len(ring))))
            source_points.extend(ring)
        _, _, triangles, ids, _, origin_faces = delaunay_2d_cdt(
            [Vector(p) for p in source_points], [], contours, 1, .00001,
        )
        indices = []
        for original in ids:
            (source,) = original
            if source < len(face):
                indices.append(face[source])
            else:
                indices.append(len(points))
                points.append((*source_points[source], 0))
        triangles = [tuple(indices[j] for j in tri)
                     for tri, origin in zip(triangles, origin_faces) if origin == [0]]
        color = colors[index]
        faces[index:index + 1] = triangles
        colors[index:index + 1] = [color] * len(triangles)


def _bank(g, water_name, bank_name, rim, water_z, width, rng):
    g.group(water_name)
    g.poly(rim, water_z, water_z, '#54999A')
    # Start below the water. The tiny overlap hides numerical gaps without
    # altering the actual mesh boundary the web viewer uses for navigation.
    profile = ((-.12, water_z - .10), (.27 * width, water_z + .16),
               (.52 * width, -.08), (width, 0.))
    loops = [tuple(_offset(rim, [-d] * len(rim), closed=True)) for d, _ in profile]
    g.group(bank_name)
    for band, ((_, low), (_, high)) in enumerate(_pairs(profile)):
        outer, inner = loops[band + 1], loops[band]
        count = len(rim)
        verts = [(*p, low) for p in inner] + [(*p, high) for p in outer]
        faces = [(i, i + count, (i + 1) % count + count, (i + 1) % count)
                 for i in range(count)]
        palette = STONE if band < 2 else GRASS
        g.mesh(verts, faces, palette[0])
        g.c[-count:] = [rng.choices(palette, [6, 3, 3, 1, 1][:len(palette)])[0]
                        for _ in faces]
    return loops[-1]


def _ribbon(g, grade, width, palette, thickness, rng):
    center = tuple((x, y) for x, y, _ in grade)
    left = tuple(_offset(center, [width / 2] * len(center)))
    right = tuple(_offset(center, [-width / 2] * len(center)))
    verts = [(*p, z - dz) for dz in (0, thickness)
             for a, b, (_, _, z) in zip(left, right, grade) for p in (a, b)]
    bottom = len(grade) * 2
    faces = []
    colors = []
    for i in range(0, bottom - 2, 2):
        a, b, d, e = i, i + 1, i + 2, i + 3
        faces.extend(((a, b, e, d), (d + bottom, e + bottom, b + bottom, a + bottom),
                      (a, d, d + bottom, a + bottom), (b, b + bottom, e + bottom, e)))
        colors.extend((rng.choice(palette), palette[0], palette[-1], palette[-1]))
    faces.extend(((1, 0, bottom, bottom + 1), (bottom - 2, bottom - 1, 2*bottom - 1, 2*bottom - 2)))
    g.mesh(verts, faces, palette[0])
    g.c[-len(faces):] = colors + [palette[-1], palette[-1]]
    return center


def _bridge(g, name, controls, width, water_z, rng):
    g.group(name + '桥面')
    grade = []
    for a, b in _pairs(controls):
        count = ceil(hypot(a[0] - b[0], a[1] - b[1]) / 1.15)
        grade.extend(tuple(x + (y - x) * i / count for x, y in zip(a, b))
                     for i in range(count))
    grade.append(controls[-1])
    _ribbon(g, grade, width, ('#D0C9B6', '#CBC4B3', '#D4CDBD', '#B7B1A3'),
            .22, rng)

    g.group(name + '护栏与桥墩')
    flat = controls[1:-1]
    xy = tuple((x, y) for x, y, _ in flat)
    for side in (-1, 1):
        rail = tuple(_offset(xy, [side * (width / 2 - .09)] * len(xy)))
        for a, b in _pairs(rail):
            count = ceil(hypot(a[0] - b[0], a[1] - b[1]) / 1.68)
            for j in range(count):
                x, y = (u + (v - u) * j / count for u, v in zip(a, b))
                g.box((x, y, flat[0][2] + .46), (.064, .064, .92), '#4F5650')
            for h, radius, color in ((.91, .037, '#74604B'), (.47, .015, '#4F5650'),
                                     (.24, .015, '#4F5650')):
                g.beam((*a, flat[0][2] + h), (*b, flat[0][2] + h), radius, color)
        g.box((*rail[-1], flat[0][2] + .46), (.064, .064, .92), '#4F5650')
    for a, b in _pairs(flat):
        count = ceil(hypot(a[0] - b[0], a[1] - b[1]) / 9)
        angle = atan2(b[1] - a[1], b[0] - a[0])
        for j in range(count):
            f = (j + .5) / count
            x, y = (u + f * (v - u) for u, v in zip(a[:2], b[:2]))
            top, bottom = a[2] - .2, water_z - .38
            g.box((x, y, (top + bottom) / 2), (.58, width * .74, top - bottom),
                  '#898B7F', angle)


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _pond_paving(g, left, right, rng, *, cap_start=False, cap_end=False, south_edge=True):
    """Flush stonework; mortar and stone both support navigation."""
    for index, ((la, lb), (ra, rb)) in enumerate(zip(_pairs(left), _pairs(right))):
        length = (hypot(lb[0]-la[0], lb[1]-la[1]) + hypot(rb[0]-ra[0], rb[1]-ra[1])) / 2
        rows = max(1, round(length / .29))
        joint = .008 / length
        width = (hypot(ra[0]-la[0], ra[1]-la[1]) + hypot(rb[0]-lb[0], rb[1]-lb[1])) / 2
        cross_joint = .007 / width
        for row in range(rows):
            t0, t1 = row / rows, (row + 1) / rows
            a, b = _mix(la, lb, t0 + joint/2), _mix(ra, rb, t0 + joint/2)
            c, d = _mix(la, lb, t1 - joint/2), _mix(ra, rb, t1 - joint/2)
            g.mesh((_mix(la, lb, t0), _mix(ra, rb, t0), b, a), ((0, 1, 2, 3),), POND_JOINT)
            g.mesh((c, d, _mix(ra, rb, t1), _mix(la, lb, t1)), ((0, 1, 2, 3),), POND_JOINT)
            # Stagger cross-joints and keep the long axis of each stone across the bridge.
            seam = .43 if (row + index) % 2 else .86
            edge = 0.
            while seam < width - .24:
                u, v = seam / width - cross_joint/2, seam / width + cross_joint/2
                g.mesh((_mix(a, b, edge), _mix(a, b, u), _mix(c, d, u), _mix(c, d, edge)),
                       ((0, 1, 2, 3),), rng.choice(POND_PAVING))
                g.mesh((_mix(a, b, u), _mix(a, b, v), _mix(c, d, v), _mix(c, d, u)),
                       ((0, 1, 2, 3),), POND_JOINT)
                edge = v
                seam += .86
            g.mesh((_mix(a, b, edge), b, d, _mix(c, d, edge)), ((0, 1, 2, 3),), rng.choice(POND_PAVING))
    # Soffit and exposed edges. At the pavilion the east and south edges
    # are continuations of the neighboring flat legs.
    for (la, lb), (ra, rb) in zip(_pairs(left), _pairs(right)):
        under = [(x, y, z-.19) for x, y, z in (la, ra, rb, lb)]
        faces = [(4, 7, 6, 5), (0, 3, 7, 4)]
        if south_edge:
            faces.append((1, 5, 6, 2))
        g.mesh([la, ra, rb, lb] + under, faces, '#938778')
    for i, cap in ((0,cap_start), (-1,cap_end)):
        if cap:
            a, b = (right[i],left[i]) if i == 0 else (left[i],right[i])
            g.mesh((a,b,(b[0],b[1],b[2]-.19),(a[0],a[1],a[2]-.19)),
                   ((0,1,2,3),), '#938778')


def _pond_timber(g, a, b, width, depth, color):
    a, b = Vector(a), Vector(b)
    direction = (b - a).normalized()
    across = Vector((-direction.y, direction.x, 0)).normalized()
    up = direction.cross(across)
    g.mesh([p + across * x * width/2 + up * y * depth/2
            for p in (a, b) for x, y in ((-1,-1), (1,-1), (1,1), (-1,1))],
           sidefaces(4), color)


def _pond_rail_post(g, point, z, angle):
    x, y = point
    g.box((x,y,z+.487), (.30,.30,.974), POND_GRANITE, angle)
    g.box((x,y,z+1.002), (.34,.34,.066), '#504943', angle)
    # A centred charcoal brick strip faces the walking surface.
    for i in range(4):
        g.box((x-.151*sin(angle), y+.151*cos(angle), z+.157+.205*i),
              (.052,.009,.193), '#4B4540', angle)


def _pond_rail(g, points, z, side, first_is_column=False, last_is_column=False):
    """Paired timber bays between stone posts, with capped posts at turns."""
    for i, (a, b) in enumerate(_pairs(points)):
        length = hypot(b[0]-a[0], b[1]-a[1])
        angle = atan2(b[1]-a[1], b[0]-a[0])
        facing = angle + (tau/2 if side > 0 else 0)
        count = max(1, round(length / 4.5))
        for bay in range(count):
            start, end = bay/count, (bay+1)/count
            if not (i == 0 and bay == 0 and first_is_column):
                _pond_rail_post(g, _mix(a, b, start), z, facing)
            beginning = .15 if i == 0 and bay == 0 and first_is_column else .096
            ending = .15 if i == len(points)-2 and bay == count-1 and last_is_column else .096
            t0, t1 = start + beginning/length, end - ending/length
            middle = (start + end) / 2
            for height, depth, color in ((.91,.085,POND_WOOD), (.745,.07,POND_WOOD_DARK)):
                _pond_timber(g, (*_mix(a,b,t0), z+height), (*_mix(a,b,t1), z+height), .075, depth, color)
            g.box((*_mix(a,b,middle), z+.44), (.083,.083,.88), POND_WOOD_DARK, angle)
            for lo, hi in ((t0,middle-.022/length), (middle+.022/length,t1)):
                x1,y1 = _mix(a,b,lo)
                x2,y2 = _mix(a,b,hi)
                # Offset the paired timbers across the rail so their side faces
                # stay distinct where the two braces lap.
                for h1,h2,lateral,tint in ((.155,.695,.009,POND_WOOD),
                                            (.695,.155,-.009,POND_WOOD_DARK)):
                    dx,dy = -lateral*sin(angle),lateral*cos(angle)
                    _pond_timber(g, (x1+dx,y1+dy,z+h1), (x2+dx,y2+dy,z+h2), .057,.071,tint)
    if not last_is_column:
        _pond_rail_post(g, points[-1], z, facing)


def _pond_pavilion_frame():
    x, y, z = POND_BRIDGE[3]
    xx, yy, _ = POND_BRIDGE[4]
    angle = atan2(yy-y, xx-x)
    u, v = cos(angle), sin(angle)

    def world(a, b, h=0.):
        return x + a*u - b*v, y + a*v + b*u, z + h

    return world, angle


def _pond_pavilion(g, world, angle):
    column = POND_COLUMN_OFFSET
    eave_half = 2.16
    soffit = 2.36
    corners = ((-1,-1), (1,-1), (1,1), (-1,1))
    g.group('映月潭 · 折桥亭石柱与座栏')
    for u, v in corners:
        g.box(world(u*column,v*column,1.176), (.30,.30,2.352), POND_GRANITE, angle)
        g.box(world(u*column,v*column,.035), (.356,.356,.072), '#B5A488', angle)
        g.box(world(u*column,v*column,2.27), (.337,.337,.084), '#B5A488', angle)
    for (u, v), (s, t) in _ring_pairs(corners):
        a, b = (world(u*column,v*column,2.27), world(s*column,t*column,2.27))
        _pond_timber(g, a,b, .135,.18,'#5A3A2C')
    # Two solid bench backs enclose the north and west bays. East and south
    # remain open into the two bridge legs.
    for uv in (((column,column),(-column,column)), ((-column,column),(-column,-column))):
        a, b = (world(*p)[:2] for p in uv)
        _pond_rail(g, (a,b), POND_BRIDGE[3][2], 1, True, True)
    for rotated in (False, True):
        def seat(a, b, h):
            return world(-b, a, h) if rotated else world(a, b, h)
        heading = angle + (tau/4 if rotated else 0)
        for u in (-.66, .68):
            g.box(seat(u,1.23,.216), (.115,.29,.43), POND_WOOD_DARK, heading)
        for v in (1.11,1.25,1.39):
            g.box(seat(.17,v,.45), (2.36,.122,.068), POND_WOOD, heading)

    g.group('映月潭 · 折桥亭暗红金属屋面')
    roof_color = ('#783A32', '#803F35', '#74372F', '#793B33')
    eaves = [world(u*eave_half,v*eave_half,soffit+.075) for u,v in corners]
    underside = [world(u*eave_half,v*eave_half,soffit) for u,v in corners]
    peak = world(0,0,soffit+.075+eave_half*tan(radians(30)))
    g.mesh(underside, ((3,2,1,0),), '#5B4337')
    for i in range(4):
        a,b = eaves[i],eaves[(i+1)%4]
        g.mesh((a,b,peak), ((0,1,2),), roof_color[i])
        g.mesh((underside[i],underside[(i+1)%4],b,a), ((0,1,2,3),), '#60312C')
        g.beam(a,peak,.023,'#65302B',n=6)
        edge_mid = _mix(a,b,.5)
        for t in (.14,.32,.5,.68,.86):
            start = Vector(_mix(a,b,t))
            end = start + (Vector(peak)-Vector(edge_mid)) * (1 - abs(2*t-1) - .027)
            offset = Vector((0,0,.008))
            g.beam(start+offset,end+offset,.010,'#69322C',n=4)


def _pond_bridge_legs(world):
    half = POND_PAVILION_HALF
    # Trim each flat leg at the edge of the turn, and flare only the final metre.
    # The 0.1 degree discrepancy between the two original axes is absorbed here.
    west = POND_BRIDGE[:3] + (world(0,-half-1), world(0,-half))
    east = (world(half,0),world(half+1,0)) + POND_BRIDGE[4:]
    return west,east


def _pond_guard_points(world, west, east, side):
    k = side*(POND_BRIDGE_WIDTH/2-.177)
    a,b,c = _offset(west[1:4], [k]*3)
    d = world(-side*POND_COLUMN_OFFSET,-POND_COLUMN_OFFSET)[:2]
    e = world(POND_COLUMN_OFFSET,side*POND_COLUMN_OFFSET)[:2]
    q = world(POND_PAVILION_HALF+1,k)[:2]
    f = tuple(p+k*n for p,n in zip(east[2][:2],_left(east[1],east[2])))
    return (a,b,c,d),(e,q,f)


def _pond_bridge(g, rng):
    world, angle = _pond_pavilion_frame()
    half = POND_PAVILION_HALF
    west, east = _pond_bridge_legs(world)
    g.group('映月潭 · 折桥桥面')
    for leg, outer in ((west,-1),(east,0)):
        edges = []
        for side in (1,-1):
            edge = [(*p,z) for p,(_,_,z) in zip(_offset(leg, [side*POND_BRIDGE_WIDTH/2]*len(leg)),leg)]
            edge[outer] = world(-side*half,-half) if outer == -1 else world(half,side*half)
            edges.append(edge)
        _pond_paving(g, *edges, rng, cap_start=outer == -1, cap_end=outer == 0)
    _pond_paving(g, (world(-half,half),world(half,half)), (world(-half,-half),world(half,-half)),
                 rng, cap_start=True, south_edge=False)

    g.group('映月潭 · 折桥石柱木栏')
    flat = POND_BRIDGE[1:-1]
    for side in (1,-1):
        west_guard,east_guard = _pond_guard_points(world,west,east,side)
        _pond_rail(g, west_guard, flat[0][2], side, last_is_column=True)
        _pond_rail(g, east_guard, flat[0][2], side, first_is_column=True)

    g.group('映月潭 · 折桥石墩')
    bottom = POND_Z-.37
    top = flat[0][2]-.19
    for a,b in ((flat[0],flat[1]), (flat[2],flat[3])):
        count = ceil(hypot(b[0]-a[0], b[1]-a[1]) / 8.5)
        heading = atan2(b[1]-a[1],b[0]-a[0])
        for i in range(count):
            x,y,_ = _mix(a,b,(i+.5)/count)
            g.box((x,y,(bottom+top)/2), (.57,1.78,top-bottom), '#8B8776', heading)
    g.box(world(0,0,(bottom+top)/2-flat[0][2]), (1.28,1.32,top-bottom), '#8B8776', angle)
    _pond_pavilion(g,world,angle)


def _pond_fountain(g):
    g.group('映月潭 · 双环静置喷嘴')
    x, y = POND_FOUNTAIN
    for radius, count, phase in ((5.,22,0.), (3.,14,.5)):
        for j in range(count):
            a = (j + phase) * tau / count
            px, py = x + radius*cos(a), y + radius*sin(a)
            # Flanged riser and hollow lip above the water. Six sides suffice
            # for this small exposed diameter.
            profile = ((.061,-.016),(.061,.029),(.038,.048),(.046,.122),(.018,.122),(.018,.094))
            colors = ('#666352','#817969','#625D50','#8C8370','#433D33')
            nozzle = [(px+r*cos(k*tau/6),py+r*sin(k*tau/6),POND_Z+h) for r,h in profile for k in range(6)]
            faces = []
            for band in range(len(profile)-1):
                a,b = 6*band,6*(band+1)
                faces.extend((a+k,a+(k+1)%6,b+(k+1)%6,b+k) for k in range(6))
            faces.append(tuple(range(30,36)))
            g.mesh(nozzle, faces, colors[0])
            g.c[-len(faces):] = [tint for tint in colors for _ in range(6)] + [colors[-1]]


def _pond_south_bank(g, rim, rng):
    g.group('映月潭 · 南岸弧形石阶')
    # Fit each tread to the existing shore samples and keep the water polygon intact.
    # The crescent tapers toward the two planting pockets at its sides.
    arc = tuple(p for p in rim if 459.2 < p[0] < 473.5 and p[1] < 218)
    normals = [_left(a,b) for a,b in _pairs(arc)]
    normals.append(normals[-1])
    profile = ((-.35,-.55), (-.35,-.43), (.22,-.43), (.22,-.29),
               (.59,-.29), (.59,-.16), (.91,-.16), (.91,-.038),
               (1.28,-.038), (1.28,.060), (4.57,.060))
    loops = []
    for j,(d,z) in enumerate(profile):
        loop = []
        for i, ((x,y),(u,v)) in enumerate(zip(arc,normals)):
            edge = abs(2*i/(len(arc)-1)-1)
            offset = d*(1-.16*edge**2)+.78*edge**4
            if j == len(profile)-1:
                offset -= 1.24*edge**2
            loop.append((x-offset*u,y-offset*v,z))
        loops.append(loop)
    for band,(front,back) in enumerate(_pairs(loops)):
        for (a,b),(c,d) in zip(_pairs(front),_pairs(back)):
            color = (('#B9B5AB','#B2AEA5','#B8B2A7') if band % 2 else
                     ('#A39E92','#ADA79B','#A9A598'))
            g.mesh((a,c,d,b), ((0,1,2,3),), rng.choice(color))
    for i in (0,-1):
        section = [loop[i] for loop in loops]
        x,y,z = section[-1]
        section.append((x,y,section[0][2]))
        indices = tuple(range(len(section)))
        g.mesh(section, (indices if i == 0 else indices[::-1],), '#A7A498')

    g.group('映月潭 · 南岸石景')
    for x,y,z,w,d,h in ((458.3,208.0,-.11,1.20,.54,.32), (458.7,207.5,.01,.62,.48,.23),
                        (474.15,214.2,-.075,1.38,.59,.27), (475.08,214.72,-.06,.70,.54,.34)):
        g.ell((x,y,z), (w/2,d/2,h/2), rng.choice(('#A6A69C','#ABA79B','#BAB4A4')), n=7, rings=3)
    # Low unlettered marker tucked into the east-side pocket.
    g.ell((475.36,213.9,.23), (.59,.27,.38), '#B6B0A0', n=7, rings=3)


def _pond_materials(objects):
    granite = material(POND_GRANITE)
    rough = granite.copy()
    rough.name = '映月潭 · 米黄粗面花岗岩'
    nodes = rough.node_tree.nodes
    links = rough.node_tree.links
    surface = nodes.get('Principled BSDF')
    surface.inputs['Roughness'].default_value = .9
    coord = nodes.new('ShaderNodeTexCoord')
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 54
    noise.inputs['Detail'].default_value = 2
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .47
    bump.inputs['Distance'].default_value = .011
    links.new(coord.outputs['Object'], noise.inputs['Vector'])
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], surface.inputs['Normal'])
    for obj in objects:
        if obj.name.startswith('映月潭 · 折桥'):
            for i, slot in enumerate(obj.data.materials):
                if slot == granite:
                    obj.data.materials[i] = rough


def _walk(g, c, name, controls, width, level, rng):
    g.group(name)
    center = tuple(_smooth(controls, step=2.6))
    _ribbon(g, [(*p, level) for p in center], width, PAVERS, .071, rng)
    c.paths.extend((a, b, width) for a, b in _pairs(center))


def _bend_pad(g, name, controls, rng):
    g.group(name)
    center = tuple(_smooth(controls, closed=True))
    g.poly(center, -.012, .068, rng.choice(PAVERS))


def _bench(g, x, y, angle):
    u, v = cos(angle), sin(angle)
    for k in (-.77, .77):
        g.box((x+k*u, y+k*v, .244), (.12, .37, .38), '#4D5650', angle)
        g.box((x+k*u-.19*v, y+k*v+.19*u, .61), (.084, .086, .53), '#4D5650', angle)
    for d in (-.18, -.064, .052, .168):
        g.box((x-d*v, y+d*u, .47), (2.12, .106, .073), '#89674E', angle)
    for h in (.68, .81):
        g.box((x-.21*v, y+.21*u, h), (2.12, .063, .093), '#8F6D51', angle)


def _beds(g, centers, rng, paths, banks):
    for x, y, rx, ry, scheme in centers:
        # Small drifts of perennials in the grass; keep open space between drifts.
        colors = (('#CE9A87', '#B67A7A', '#E2BBA2', '#DCD0AF') if scheme == 'rose'
                  else ('#BDA16B', '#DBB663', '#D1C8A4', '#A89BA5'))
        for _ in range(ceil(rx * ry * 10)):
            a, t = rng.uniform(0, tau), rng.random() ** .65
            site = (x + t * rx * cos(a), y + t * ry * sin(a))
            if any(_distance(site, a, b) < w/2 + .38 for a, b, w in paths):
                continue
            if any(_inside(site, bank) for bank in banks):
                continue
            h = rng.uniform(.12, .38)
            g.ell((*site, .10), (.18, .15, h*.61), rng.choice(('#567747', '#657D46', '#6C884D')), 5, 3)
            if rng.random() < .54:
                g.ell((*site, h*.88), (.085, .083, .053), rng.choice(colors), 5, 3)


def _rock_and_reeds(g, rim, level, paths, rng):
    normals = [_left(a, b) for a, b in _ring_pairs(rim)]
    count = len(rim)
    for seed in range(4, count - 3, 9):
        size = rng.randint(2, 6)
        for _ in range(size):
            k = (seed + rng.randrange(5)) % count
            x, y = rim[k]
            u, v = normals[k]
            p = (x - .43*u + rng.uniform(-.25, .25), y - .43*v + rng.uniform(-.25, .25))
            if any(_distance(p, a, b) < w / 2 + 1.05 for a, b, w in paths):
                continue
            h = rng.uniform(.15, .42)
            g.ell((*p, level + .12), (h * 1.5, h, h*.70), rng.choice(STONE), 7, 3)
            if rng.random() < .33:
                for _ in range(rng.randint(5, 9)):
                    a, height = rng.uniform(0, tau), rng.uniform(.32, .85)
                    r = rng.uniform(.04, .35)
                    dx, dy = cos(a), sin(a)
                    px, py = p[0] + r * dx, p[1] + r * dy
                    g.mesh([(px - dy*.038, py + dx*.038, level + .05),
                            (px + dy*.038, py - dx*.038, level + .05),
                            (px + dx*height*.41, py + dy*height*.41, level + height)],
                           [(0, 1, 2)], rng.choice(('#546938', '#7B8745', '#677B40')))


def _plant(c, points, water_edges, rng):
    """Fit Nursery crowns to the paths and buildings, starting from the hand-placed groves."""
    from plan import BOUNDARY

    nursery = c.plants
    before = nursery.rng.getstate()
    nursery.rng.seed(80476)
    open_paths = [(a, b, w / 2) for a, b, w in c.paths]
    trees = [(o.location.x, o.location.y, o.scale.z * 4.5) for o in nursery.coll.objects
             if o.name.startswith(('阔叶', '香樟', '银杏', '棕榈', '垂柳'))]
    offsets = [(0., 0.)] + [(r * cos(a * tau / 12), r * sin(a * tau / 12))
                             for r in (1.7, 3.3, 5.2, 7.) for a in range(12)]
    try:
        for x, y, height, kind in points:
            shrub = kind == 'bush'
            rate = {'willow': .49, 'platanus': .48, 'broad': .47,
                    'ginkgo': .43, 'bush': .83}[kind]
            for scale in ((1.,) if shrub else (1., .78)):
                radius = height * scale * rate
                choices = offsets[:13] if shrub else offsets
                for dx, dy in choices:
                    u, v = p = x + dx, y + dy
                    if not _inside(p, BOUNDARY) or any(
                        _distance(p, a, b) < radius * .74 for a, b in _ring_pairs(BOUNDARY)
                    ):
                        continue
                    if any(_distance(p, a, b) < half_width + radius + .22
                           for a, b, half_width in open_paths):
                        continue
                    if any(hypot(max(0., abs(u-a)-w/2), max(0., abs(v-b)-d/2)) < radius + .6
                           for _, a, b, w, d in c.rectangles):
                        continue
                    if any(hypot(u-a, v-b) < (radius + other) * (.76 if not shrub else .43)
                           for a, b, other in trees):
                        continue
                    if any(_inside(p, rim) or any(_distance(p, a, b) < 1.55
                               for a, b in _ring_pairs(rim)) for rim in water_edges):
                        continue
                    nursery.plant(u, v, height * scale * rng.uniform(.94, 1.0), kind)
                    if not shrub:
                        trees.append((u, v, radius))
                    break
                else:
                    continue
                break
    finally:
        nursery.rng.setstate(before)


POND_TREES = (
    (416, 207, 9.8, 'platanus'), (424, 200, 8.3, 'broad'),
    (434, 195, 8.4, 'ginkgo'), (443, 198, 7.6, 'broad'),
    (450, 192, 8.2, 'ginkgo'), (458, 198, 6.1, 'willow'),
    (472, 208, 6.7, 'willow'), (467, 200, 6.4, 'broad'),
    (488, 213, 8.0, 'platanus'), (490, 221, 6.8, 'willow'),
    (488, 232, 6.7, 'willow'), (502, 232, 7.6, 'platanus'),
    (501, 247, 8.2, 'broad'), (491, 261, 8.2, 'willow'),
    (480, 271, 6.9, 'willow'), (474, 276, 6.6, 'willow'),
    (464, 292, 7.7, 'ginkgo'), (456, 289, 6.2, 'broad'),
    (465, 282, 5.9, 'willow'), (448, 274, 7.4, 'willow'),
    (439, 268, 6.7, 'willow'), (420, 264, 9.1, 'broad'),
    (417, 251, 8.3, 'platanus'), (431, 247, 6.3, 'willow'),
    (432, 239, 5.3, 'willow'), (411, 241, 8.1, 'broad'),
    (402, 231, 8.6, 'broad'), (424, 209, 5.3, 'willow'),
    (409, 213, 1.1, 'bush'), (417, 208, 1.3, 'bush'),
    (406, 237, 1.1, 'bush'), (419, 243, 1.15, 'bush'),
    (436, 242, 1.2, 'bush'), (449, 231.5, 1.22, 'bush'),
    (432, 271, .95, 'bush'), (449, 282, .9, 'bush'),
    (485, 268, 1.02, 'bush'), (488, 210, 1.02, 'bush'),
)
# Staggered willow and evergreen stands, with clear approaches and south steps.
POND_GROVE = (
    (419.8,210.0,10.6,'platanus'), (425.5,205.0,9.6,'willow'),
    (432.4,203.1,12.4,'platanus'), (438.9,203.2,10.9,'platanus'),
    (445.6,202.4,11.7,'willow'), (451.7,204.2,10.8,'willow'),
    (456.3,203.9,10.6,'platanus'), (474.0,204.6,12.3,'platanus'),
    (479.6,209.2,10.4,'willow'), (485.2,217.4,11.4,'platanus'),
    (487.2,226.4,10.0,'willow'), (493.5,239.6,10.4,'platanus'),
    (487.3,245.3,10.3,'willow'), (492.2,266.2,10.5,'platanus'),
    (480.4,276.7,10.1,'platanus'), (475.4,282.4,10.6,'willow'),
    (466.7,283.5,12.3,'platanus'), (459.8,281.3,10.3,'willow'),
    (451.9,280.1,11.6,'platanus'), (442.2,274.5,11.4,'platanus'),
    (435.0,264.4,10.7,'willow'), (432.2,255.4,12.7,'platanus'),
    (424.1,251.4,12.2,'platanus'), (419.6,244.7,10.7,'platanus'),
    (422.1,234.7,10.4,'willow'), (414.6,233.5,11.8,'platanus'),
    (407.7,227.5,11.5,'willow'), (409.5,219.3,10.2,'platanus'),
    (408.2,241.7,9.4,'platanus'), (413.3,243.5,10.5,'platanus'),
    (420.8,241.0,11.3,'willow'), (425.0,244.4,9.7,'platanus'),
    (431.4,244.4,11.0,'platanus'), (435.1,239.7,10.4,'willow'),
    (426.3,255.3,9.5,'willow'), (421.9,254.6,11.9,'platanus'),
    (416.5,253.8,10.1,'platanus'), (410.2,254.7,10.8,'platanus'),
    (417.5,268.5,11.9,'platanus'), (425.3,267.5,10.7,'willow'),
    (447.5,273.4,9.8,'willow'), (468.7,279.3,12.1,'platanus'),
)


def _pond_grove(c, original_trees, rim):
    nursery = c.plants
    bridges = tuple(_pairs(POND_BRIDGE))
    approaches = [(a,b,w/2) for a,b,w in c.paths if
                  max(a[0],b[0]) > 390 and min(a[0],b[0]) < 516 and
                  max(a[1],b[1]) > 183 and min(a[1],b[1]) < 300]
    positions = [(o.location.x,o.location.y) for o in nursery.coll.objects
                 if o.name.startswith(('垂柳','香樟','阔叶','银杏')) and
                 390 < o.location.x < 516 and 183 < o.location.y < 300]

    def clearances(p):
        x,y = p
        walk = min(_distance(p,a,b)-w for a,b,w in approaches)
        span = min(_distance(p,a,b) for a,b in bridges) - 1.75
        pavilion = hypot(x-POND_BRIDGE[3][0],y-POND_BRIDGE[3][1]) - 3.30
        # The fixed elevated composition in film/landmarks.py needs its own clearance.
        film = hypot(x-483,y-272) - 1.25
        building = min((hypot(max(0.,abs(x-a)-w/2),max(0.,abs(y-b)-d/2))
                        for _,a,b,w,d in c.rectangles),default=100.) - .43
        return walk, min(span,pavilion,film,building)

    def fit(obj, vertical, horizontal, walk, crown):
        radius = 0.
        low = 0.
        for v in obj.data.vertices:
            r = hypot(v.co.x,v.co.y)
            radius = max(radius,r)
            if obj.location.z + v.co.z*vertical < 2.65:
                low = max(low,r)
        # High leaves can project across ordinary paths, with clearance below.
        scale = min(horizontal, crown/radius, max(.05,walk-.16)/max(.01,low))
        obj.scale = (scale,scale,vertical)

    for obj in original_trees:
        if obj.location.y < 0 or not obj.name.startswith(('垂柳','香樟','阔叶','银杏')):
            continue
        walk,crown = clearances(obj.location.xy)
        willow = obj.name.startswith('垂柳')
        vertical = max(obj.scale.z*1.24, .97 if willow else 1.04)
        if crown > .75:
            fit(obj,vertical,max(obj.scale.x*1.22,.89 if willow else .96),walk,crown)

    before = nursery.rng.getstate()
    nursery.rng.seed(26378)
    try:
        for x,y,height,kind in POND_GROVE:
            p = (x,y)
            if (_inside(p,rim) or min(_distance(p,a,b) for a,b in _ring_pairs(rim)) < 1.56
                    or any(hypot(x-u,y-v) < 2.85 for u,v in positions)):
                continue
            walk,crown = clearances(p)
            if walk < .72 or crown < height*.25:
                continue
            nursery.plant(x,y,height,kind)
            obj = nursery.coll.objects[-1]
            fit(obj,obj.scale.z,obj.scale.x,walk,crown)
            positions.append(p)
    finally:
        nursery.rng.setstate(before)


SOUTH_TREES = (
    (416, -155, 10.8, 'platanus'), (424, -162, 7.6, 'broad'),
    (417, -173, 10.6, 'platanus'), (431, -168, 9.1, 'broad'),
    (448, -163, 7.9, 'broad'), (460, -158.4, 8.7, 'platanus'),
    (461, -174, 8.6, 'broad'), (443, -181, 10.4, 'platanus'),
    (475, -178, 9.0, 'platanus'), (484, -184, 11.4, 'broad'),
    (506, -189, 10.3, 'platanus'), (522, -186, 11.0, 'platanus'),
    (544, -187, 10.1, 'broad'), (536, -162, 10.3, 'platanus'),
    (551, -158.5, 8.7, 'broad'), (482, -146, 7.3, 'ginkgo'),
    (499, -142, 6.9, 'ginkgo'), (426, -184, 8.7, 'broad'),
    (468, -160, 1.35, 'bush'), (437, -156, 1.15, 'bush'),
    (490, -151, 1.16, 'bush'), (514, -159, 1.22, 'bush'),
    (529, -156, 1.38, 'bush'), (543, -150, 1.02, 'bush'),
    (668, -183, 8.8, 'platanus'), (676, -189, 10.4, 'broad'),
    (690, -193, 10.8, 'platanus'), (697, -186, 8.8, 'willow'),
    (705, -198, 11.2, 'platanus'), (715, -184, 6.8, 'willow'),
    (724, -199, 10.6, 'platanus'), (733, -193, 8.8, 'broad'),
    (746, -191, 9.2, 'willow'), (761, -189, 8.5, 'willow'),
    (767, -199, 10.8, 'platanus'), (775, -204, 8.9, 'broad'),
    (789, -207.3, 10.6, 'broad'), (802, -206, 9.5, 'platanus'),
    (811, -202, 7.6, 'broad'), (814, -191, 8.3, 'willow'),
    (802, -168.3, 6.5, 'willow'), (799, -160, 7.1, 'willow'),
    (812, -143, 8.0, 'broad'), (787, -162.5, 9.2, 'platanus'),
    (767, -148, 8.8, 'broad'), (753, -152, 7.9, 'platanus'),
    (730, -138, 8.8, 'ginkgo'), (741, -144.5, 7.0, 'broad'),
    (709, -149, 7.2, 'broad'), (715, -162.5, 1.4, 'bush'),
    (692, -153, 1.3, 'bush'), (704, -164, 1.45, 'bush'),
    (679, -182, 1.1, 'bush'), (766, -176, 1.3, 'bush'),
)


def build(c):
    """Call once in Campus.plazas after ground and before landscape / G.finish."""
    rng = Random(451026)
    g = G(c.c[11])
    pond = _shore(POND_SHORE)
    east_lower = _channel_shore()
    east_upper = _shore(EAST_UPPER_SHORE)
    banks = (
        _bank(g, '映月潭 · 水面', '映月潭 · 自然石岸与草坡', pond, POND_Z, 1.8, rng),
        _bank(g, '南门东侧 · 曲水下段水面', '南门东侧 · 曲水下段草岸', east_lower, EAST_WATER_Z, .95, rng),
        _bank(g, '南门东侧 · 曲水桥下水面', '南门东侧 · 曲水桥下草岸', east_upper, EAST_WATER_Z, .85, rng),
    )
    # Both south holes touch the same source cap. Cut them as one operation.
    _cut_ground(c.base, banks)

    for i, (name, width, controls) in enumerate(POND_WALKS):
        _walk(g, c, '映月潭 · ' + name + '石板铺装', controls, width, .047 + .003*i, rng)
    for i, (zone, name, width, controls) in enumerate(SOUTH_WALKS):
        _walk(g, c, zone + ' · ' + name + '石板铺装', controls, width, .047 + .004*i, rng)
    _pond_bridge(g, Random(16528746))
    _pond_fountain(g)
    _pond_south_bank(g, pond, Random(16528747))
    # Bridge paving used to draw one color per 1.15 m slice from this shared
    # sequence. Preserve the sequence for the separate south gardens.
    for a,b in _pairs(POND_BRIDGE):
        for _ in range(ceil(hypot(b[0]-a[0], b[1]-a[1])/1.15)):
            rng.randrange(4)
    _bridge(g, '南门东侧 · 小桥', EAST_BRIDGE, 3.60, EAST_WATER_Z, rng)
    # Keep the 2.60 m planting easement on path records. Atlas walks on the mesh.
    for controls, width in ((POND_BRIDGE, 2.60), (EAST_BRIDGE, 3.60)):
        c.paths.extend((a[:2], b[:2], width) for a, b in _pairs(controls))

    _bend_pad(g, '映月潭 · 西岸驿台石板铺装',
              ((438.7, 233.5), (443.1, 233.8), (445, 235.2), (444.6, 238.6),
               (441.4, 239.3), (437.2, 236.8)), rng)
    _bend_pad(g, '南门东侧 · 小圆坪石板铺装',
              ((677, -176.8), (680.3, -174.3), (684.2, -175.5), (685, -179.2),
               (682.6, -182), (678.5, -181.4)), rng)
    g.group('映月潭 · 岸边长椅')
    for x, y, angle in ((440.5, 234.45, -.05), (414.8, 237.8, -.16), (488.6, 227.4, 1.34)):
        _bench(g, x, y, angle)
    g.group('南门两侧 · 林下长椅')
    for x, y, angle in ((451, -151.72, -.07), (520, -147.55, .07), (680.7, -180.3, -.10)):
        _bench(g, x, y, angle)

    for name, rim, z in (('映月潭', pond, POND_Z), ('南门东侧', east_lower, EAST_WATER_Z),
                         ('南门东侧', east_upper, EAST_WATER_Z)):
        g.group(name + ' · 花石与湿地草')
        _rock_and_reeds(g, rim, z, c.paths, rng)
    g.group('映月潭 · 岸畔花地')
    _beds(g, ((411, 238, 2.6, 1.3, 'rose'), (426, 240, 3.5, 2.1, 'cream'),
              (447, 229.5, 2.8, 1.37, 'rose'), (445, 283.8, 2.5, 1.4, 'cream'),
              (482, 274, 2.15, 1.55, 'rose'), (488.3, 215, 1.25, 3.1, 'cream')),
          rng, c.paths, banks)
    g.group('南门两侧 · 林缘花地')
    _beds(g, ((428, -155, 3.3, 1.65, 'cream'), (464, -156, 4.3, 2.0, 'rose'),
              (490, -155, 2.0, 3.2, 'cream'), (529, -154.5, 4.4, 1.43, 'rose'),
              (679, -174, 1.7, 2.3, 'rose'), (700, -179, 3.15, 1.5, 'cream'),
              (737, -176.8, 3.6, 1.65, 'rose'), (768, -175.7, 3.4, 1.35, 'cream')),
          rng, c.paths, banks)

    # Keep Campus.landscape and commons.enrich out of the hand-placed groves.
    c.reserve(451, 244, 100, 101)
    c.reserve(482, -161, 148, 68)
    c.reserve(742, -173, 147, 75)
    before = set(c.plants.coll.objects)
    _plant(c, POND_TREES + SOUTH_TREES, (pond, east_lower, east_upper), rng)
    _pond_grove(c, [obj for obj in c.plants.coll.objects if obj not in before], pond)
    _pond_materials(g.finish())
