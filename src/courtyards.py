"""Ground-level seams between the Hangkonggang living blocks and existing walks."""

from dataclasses import dataclass
from math import ceil, cos, floor, hypot, sin

from geo import G


PAVERS = ("#B7B5AA", "#B9B7AC", "#BCB9AF", "#BFBCB1")
WARM_PAVERS = ("#B6B2A6", "#BAB6AA", "#BDB8AD", "#C0BBAE")
JOINT = "#A6A498"
EDGE = "#B5B2A4"
TOP = .030


@dataclass(frozen=True)
class Front:
    x: float
    y: float
    angle: float
    width: float
    depth: float

    @classmethod
    def from_component(cls, component):
        return cls(*component["center"], component["orientation"],
                   component["width"], component["depth"])

    @property
    def pad_edge(self):
        # Campus.building pads extend 2.60 m past the modelled face and both treads.
        return -self.depth / 2 - 2.6

    def world(self, u, v):
        c, s = cos(self.angle), sin(self.angle)
        return self.x + c*u - s*v, self.y + s*u + c*v

    def local(self, x, y):
        c, s = cos(self.angle), sin(self.angle)
        x, y = x - self.x, y - self.y
        return c*x + s*y, -s*x + c*y


@dataclass(frozen=True)
class Pavement:
    name: str
    outline: tuple
    frame: Front
    large_slabs: bool = False
    shaded: bool = False


def _north_edge(a, b, width, x):
    """Upper straight edge of a detail.promenades strip, away from its join disk."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    return x, a[1] + (x-a[0])*dy/dx + width*hypot(dx, dy)/(2*dx)


def _dorm_strip(name, x, low, high, width=2.9):
    return Pavement(name, ((x-width/2, low), (x+width/2, low),
                            (x+width/2, high), (x-width/2, high)),
                    Front(x, low, 0, width, high-low))


def _layout(campus):
    sites = {part["name"]: part for part in campus.stats}
    six = Front.from_component(sites["六食堂"])
    five = Front.from_component(sites["五食堂"])
    s, f = six.pad_edge, five.pad_edge
    # The existing paved aprons extend precisely to v=s and v=f; the added
    # stones start there and taper towards the transverse campus walk.
    def local(name, frame, points, shaded=False):
        return Pavement(name, tuple(frame.world(*p) for p in points),
                        frame, large_slabs=True, shaded=shaded)

    six_u = six.width*.364 + 1.95
    five_u = five.width/2 - 1.90
    return six, five, (
        local("六食堂前庭", six, ((-six_u, s), (-six_u+.83, s-2.95),
              (-8.0, s-5.60), (11.0, s-5.60), (six_u-.8, s-4.0), (six_u, s))),
        Pavement("六食堂前庭", ((289.4, 352.5), (298.0, 352.5),
                               six.world(8.0, s-5.60), six.world(-4.0, s-5.60)),
                 six, large_slabs=True),
        local("五食堂沿街步行带", five, ((-five_u, f), (-five_u+.8, f-4.15),
              (five_u-.8, f-4.15), (five_u, f)), shaded=True),
        Pavement("五食堂沿街步行带", (
            _north_edge((335, 334), (354, 333), 5.0, 345.95),
            _north_edge((335, 334), (354, 333), 5.0, 350.65),
            five.world(-15.90, f-4.15), five.world(-21.20, f-4.15)
        ), five, large_slabs=True, shaded=True),
        Pavement("五食堂沿街步行带", ((391.12, 324.02), (394.22, 325.38),
                                    five.world(21.10, f-4.15), five.world(16.45, f-4.15)),
                 five, large_slabs=True, shaded=True),
        Pavement("五食堂沿街步行带", ((396.50, 313.0), (399.50, 313.0),
                                    (394.22, 325.38), (391.12, 324.02)),
                 five, large_slabs=True, shaded=True),
        # Continuation of the X=321 cross-court axis to the east end of the
        # established spectator-side promenade, within the dormitory gap.
        _dorm_strip("北区舍间步行轴", 321.0, 315.0, 347.5, 3.5),
        # Gate landings are already part of the building pads. These strips
        # run only from the pad edge to the established walk or sidewalk.
        _dorm_strip("南区宿舍入口", 143.0, -99.5, -94.6),
        _dorm_strip("南区宿舍入口", 191.0, -99.5, -94.6),
        Pavement("南区宿舍入口", ((181.40, -31.9), (183.00, -31.9),
                                (183.00, -29.3), (181.40, -29.3)),
                 Front(183, -31.9, 0, 2.6, 1.6)),
        *(_dorm_strip("北区宿舍入口", x, 141.9, 151.4)
          for x in (146.9231, 211.9231, 286.9231, 357.9231)),
        _dorm_strip("北区宿舍入口", 283.0, 189.4, 201.4),
        Pavement("北区宿舍入口", ((310.5, 304.7), (316.1, 304.7),
                                (316.1, 307.6), (310.5, 307.6)),
                 Front(310.5, 304.7, 0, 2.9, 5.6)),
        # North side of the south gym, seated against the existing outer tread.
        Pavement("体育馆北侧入口", ((-73.6, -127.16), (-31.4, -127.16),
                                  (-30.7, -122.3), (-72.9, -122.3)),
                 Front(-58.44, -127.16, 0, 42.2, 4.86), large_slabs=True, shaded=True),
        Pavement("体育馆北侧入口", ((-65.9, -122.3), (-51.0, -122.3),
                                  (-52.7, -114.9), (-64.2, -114.9)),
                 Front(-58.44, -127.16, 0, 42.2, 4.86), large_slabs=True, shaded=True),
    )


def _cut(polygon, index, limit, direction):
    """Clip a tile against an axis-aligned cut in paving coordinates."""
    result = []
    for a, b in zip(polygon[-1:] + polygon[:-1], polygon):
        da = (a[index]-limit)*direction
        db = (b[index]-limit)*direction
        if (da > 0) != (db > 0):
            fraction = da/(da-db)
            result.append(tuple(x + (y-x)*fraction for x, y in zip(a, b)))
        if db > 0:
            result.append(b)
    return result


def _area(polygon):
    return .5*sum(x*v-u*y for (x, y), (u, v) in
                  zip(polygon, polygon[1:]+polygon[:1]))


def _slabs(g, paving):
    frame = paving.frame
    poly = [frame.local(*p) for p in paving.outline]
    if _area(poly) < 0:
        poly.reverse()
    # Include the seated edge, with the upper surfaces split by shallow 8 mm joints.
    g.poly(paving.outline, -.032, TOP-.005, JOINT)
    u0, u1 = min(p[0] for p in poly), max(p[0] for p in poly)
    v0, v1 = min(p[1] for p in poly), max(p[1] for p in poly)
    du, dv = (1.19, .79) if paving.large_slabs else (.78, .54)
    tint = WARM_PAVERS if paving.shaded else PAVERS
    for j in range(floor(v0/dv), ceil(v1/dv)):
        row = _cut(poly, 1, j*dv+.004, 1)
        row = _cut(row, 1, (j+1)*dv-.004, -1)
        offset = .5*(j % 2)
        for i in range(floor(u0/du-offset), ceil(u1/du-offset)):
            tile = _cut(row, 0, (i+offset)*du+.004, 1)
            tile = _cut(tile, 0, (i+offset+1)*du-.004, -1)
            if _area(tile) > .00005:
                g.poly([frame.world(*p) for p in tile], TOP, TOP,
                       tint[(13*i + 11*j + i*j) % len(tint)])


def _margin(g, frame, a, b, width):
    """Dress the free paving edge with a flush stone border, outside the walking slab."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = hypot(dx, dy)
    shift = (width*dy/length, -width*dx/length)
    count = ceil(length/.85)
    for i in range(count):
        start = (i+.006)/count
        end = (i+1-.006)/count
        x, y = a[0]+dx*start, a[1]+dy*start
        u, v = a[0]+dx*end, a[1]+dy*end
        g.poly([frame.world(px, py) for px, py in
                ((x, y), (u, v), (u+shift[0], v+shift[1]), (x+shift[0], y+shift[1]))],
               -.022, TOP+.006, EDGE if i % 6 else "#BFB39D")


def _cover(g, x, y):
    """Flush maintenance cover, represented in the six-canteen service area."""
    g.cyl((x, y, TOP+.0005), .32, .004, "#797971", 24)
    g.cyl((x, y, TOP+.0032), .278, .002, "#888880", 24)
    for offset in (-.12, 0, .12):
        g.box((x, y+offset, TOP+.0048), (.27, .012, .003), "#78786F")


def _groundcover(g, frame, positions):
    for u, v in positions:
        x, y = frame.world(u, v)
        for dx, dy, h in ((-.20, .06, .22), (.18, -.12, .18), (.30, .17, .26)):
            g.ell((x+dx, y+dy, h*.34), (.31, .29, h*.68),
                  "#627750" if dx < 0 else "#6D8157", n=7, rings=4)


def build(campus):
    """Add surface geometry using the established world datum and static mesh writer."""
    six, five, patches = _layout(campus)
    g = G(campus.c[10], "生活区步行接缝")
    for paving in patches:
        g.group(paving.name)
        _slabs(g, paving)

    s, f = six.pad_edge, five.pad_edge
    six_u = six.width*.364 + 1.95
    g.group("食堂前铺地收边")
    for a, b in (((-six_u+.83, s-2.95), (-8.0, s-5.60)),
                 ((-8.0, s-5.60), (-4.0, s-5.60)),
                 ((8.0, s-5.60), (11.0, s-5.60)),
                 ((11.0, s-5.60), (six_u-.8, s-4.0))):
        _margin(g, six, a, b, .14)
    _margin(g, five, (-15.75, f-4.15), (16.30, f-4.15), .13)
    _cover(g, *six.world(12.8, s-3.06))

    g.group("食堂墙脚低地被")
    _groundcover(g, six, ((-six_u-1.8, s-.55), (-six_u-2.9, s-1.12)))
    _groundcover(g, five, ((five.width/2+2.7, f-1.0),))
    return g.finish()


def _edge_distance(x, y, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = min(1., max(0., ((x-a[0])*dx + (y-a[1])*dy)/(dx*dx+dy*dy)))
    return hypot(x-a[0]-t*dx, y-a[1]-t*dy)


def _within_clearance(x, y, polygon, distance):
    inside = False
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        if _edge_distance(x, y, a, b) < distance:
            return True
        if (a[1] > y) != (b[1] > y):
            if x < a[0] + (b[0]-a[0])*(y-a[1])/(b[1]-a[1]):
                inside = not inside
    return inside


def clear_obstructions(campus):
    """After planting, clear generated vegetation from new paving and the six hall sightline."""
    import bpy

    six, _, patches = _layout(campus)
    zones = [p.outline for p in patches]
    # The public path offers a full view of the door groups from 1.65 m height.
    # Clear the approach fan immediately in front while retaining its flanking trees.
    zones.append((six.world(-21, six.pad_edge), six.world(20, six.pad_edge),
                  (302.3, 351.0), (280.6, 350.4)))
    bounds = [(min(p[0] for p in zone), min(p[1] for p in zone),
               max(p[0] for p in zone), max(p[1] for p in zone)) for zone in zones]
    own_meshes = set(campus.plants.cache.values())
    removed = []
    for obj in tuple(campus.c[11].objects):
        if obj.type != "MESH" or not obj.data.name.startswith("苗圃_"):
            continue
        x, y, _ = obj.location
        margin = .38 if "_bush_" in obj.data.name else 1.25
        for zone, (x0, y0, x1, y1) in zip(zones, bounds):
            if not (x0-margin < x < x1+margin and y0-margin < y < y1+margin):
                continue
            if _within_clearance(x, y, zone, margin):
                if obj.data in own_meshes:
                    campus.plants.n -= 1
                removed.append(obj.name)
                bpy.data.objects.remove(obj, do_unlink=True)
                break
    return removed
