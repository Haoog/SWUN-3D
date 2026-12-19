"""Local-metre roof finishes for the south flyover and the Zhiyuan pass."""

from collections import defaultdict
from itertools import pairwise
from math import pi


_DECK = .052
_PAVING = .076
_DRAIN = .023
_JOINT = .044


def _finish(g, bounds, z, color, patches, *, omit=()):
    """Tile the exposed wearing course once, including faces at level changes.

    Rectangles in patches are ordered from the widest tint fields to the
    narrowest detail. Cutouts terminate the finish against existing fixtures.
    The original waterproof slab stays underneath this thin protective course.
    """
    zones = [(bounds, color, _DECK), *patches, *((r, color, 0.) for r in omit)]
    x0, x1, y0, y1 = bounds
    xs = sorted({x0, x1, *(round(x, 6) for (a, b, _, _), _, _ in zones[1:]
                           for x in (a, b) if x0 + 1e-6 < x < x1 - 1e-6)})
    ys = sorted({y0, y1, *(round(y, 6) for (_, _, a, b), _, _ in zones[1:]
                           for y in (a, b) if y0 + 1e-6 < y < y1 - 1e-6)})
    cells = {}
    for i, (left, right) in enumerate(pairwise(xs)):
        for j, (back, front) in enumerate(pairwise(ys)):
            x, y = (left + right) / 2, (back + front) / 2
            cells[i, j] = next((tint, level) for (a, b, c, d), tint, level in reversed(zones)
                               if a < x < b and c < y < d)

    by_color = defaultdict(lambda: ([], [], {}))

    def face(tint, points):
        vertices, polygons, indices = by_color[tint]
        polygon = []
        for point in points:
            if point not in indices:
                indices[point] = len(vertices)
                vertices.append(point)
            polygon.append(indices[point])
        polygons.append(polygon)

    for (i, j), (tint, level) in cells.items():
        if not level:
            continue
        corners = ((xs[i], ys[j]), (xs[i + 1], ys[j]),
                   (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1]))
        top = z + level
        face(tint, [(x, y, top) for x, y in corners])
        neighbors = ((i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j))
        for (a, b), adjacent in zip(pairwise((*corners, corners[0])), neighbors):
            lower = cells.get(adjacent, (None, 0.))[1]
            if lower < level:
                face(tint, [(*a, z + lower), (*b, z + lower), (*b, top), (*a, top)])

    for tint, (vertices, polygons, _) in by_color.items():
        g.mesh(vertices, polygons, tint)


def _seams(bounds, color, *, xs=(), ys=(), width=.056):
    left, right, back, front = bounds
    half = width / 2
    return [*(((x - half, x + half, back, front), color, _JOINT) for x in xs),
            *(((left, right, y - half, y + half), color, _JOINT) for y in ys)]


def _drain(x, y, color, grate):
    """A flush rectangular inlet set into the grey channel lining."""
    return [((x - .19, x + .19, y - .13, y + .13), color, _DRAIN),
            *(((x + dx - .016, x + dx + .016, y - .09, y + .09), grate, _DRAIN)
              for dx in (-.11, 0., .11))]


def _low_vent(g, x, y, base, width, depth, tint):
    """One squat, curbed air outlet with a dark neck and rain cap."""
    vertices = []
    faces = []
    rings = ((1., base), (1., base + .09), (.65, base + .105),
             (.65, base + .18), (.89, base + .198), (.89, base + .255))
    for scale, z in rings:
        vertices.extend((x + u * width * scale / 2, y + v * depth * scale / 2, z)
                        for u, v in ((-1., -1.), (1., -1.), (1., 1.), (-1., 1.)))
    for ring in range(len(rings) - 1):
        for corner in range(4):
            a, b = ring * 4 + corner, ring * 4 + (corner + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    g.mesh(vertices[:12], faces[:8], tint)
    g.mesh(vertices[8:20], [tuple(i - 8 for i in face) for face in faces[8:16]], "#777970")
    g.mesh(vertices[16:], [tuple(i - 16 for i in face) for face in faces[16:]], tint)
    g.mesh(vertices[20:], [(0, 1, 2, 3)], tint)


def _louver(g, center, width, height, facing, *, door=False):
    """Panel seated on an existing enclosure; the outer slats are widely spaced."""
    x, y, z = center
    dx, dy = facing
    angle = pi / 2 if dx else 0.
    g.box((x + dx * .019, y + dy * .019, z), (width, .038, height), "#8A8C84", angle)
    line_width = width - .18
    count = 5 if door else 2
    for k in range(count):
        level = z + height * (.64 * (k + .5) / count - .32)
        g.box((x + dx * .043, y + dy * .043, level),
              (line_width, .011, .063 if door else .045), "#646963", angle)
    if door:
        pull = width * .46
        g.box((x + dx * .051 + dy * pull, y + dy * .051 - dx * pull, z - .19),
              (.045, .026, .13), "#A7A79C", angle)


def south_library(g, rectangle, z):
    """The pale west bay and the darker centre/east fields of the South Library."""
    part = g.name
    x0, x1, y0, y1 = rectangle
    bounds = left, right, back, front = x0 + .15, x1 - .15, y0 + .15, y1 - .15
    depth = y1 - y0
    patches = []
    omit = ()
    vents = ()
    g.group("南馆屋面 · 保护层与排水")

    if x0 < -40. and depth > 30.:
        color = "#A5A397"
        patches.extend([((left, right, back, -7.7), "#ADAA9E", _DECK),
                        ((-46.7, right, 8.4, front), "#A19F94", _DECK)])
        patches.extend(_seams(bounds, "#99978D", xs=(-51.55, -41.2), ys=(-7.7, 8.4)))
        patches.append(((-36.91, right, -15.2, -13.52), "#B6B0A2", _PAVING))
        omit = ((-43.43, -36.91, -17.81, -10.81),)
        vents = ((-54.5, 7.86, .84, .61), (-53.34, 8.95, .66, .58))
        g.group("南馆屋面 · 西翼检修门")
        _louver(g, (-36.94, -14.36, z + .92), 1.06, 1.66, (1, 0), door=True)
        _louver(g, (-36.94, -16.22, z + 1.92), .78, .68, (1, 0))
        g.group("南馆屋面 · 保护层与排水")
    elif x0 < 0. and depth > 30.:
        color = "#8C8D85"
        patches.extend([((left, -17.9, back, front), "#969489", _DECK),
                        ((-17.9, right, 12.7, front), "#919086", _DECK)])
        patches.extend(_seams(bounds, "#808279", xs=(-17.9, -4.2, 6.11), ys=(-7.3, 12.7)))
        patches.append(((-17.75, -16.08, -9.17, 8.12), "#A4A094", _PAVING))
        omit = ((-15.83, 8.03, -12.43, -10.73), (-16.04, 8.60, -3.94, 7.98))
    else:
        color = "#94958B" if x0 > 0. else "#9B9688"
        if x1 - x0 > 20.:
            split = x0 + (x1 - x0) * (.56 if y0 < 0. else .64)
            patches.extend([((split, right, back, front), "#8D8F86", _DECK),
                            *_seams(bounds, "#82857D", xs=(split,))])
        if x0 > 0. and depth > 14. and x1 - x0 > 30.:
            vents = ((48.3, 16.6, .68, .66),)

    drain = "#7C7E76" if x0 > -40. else "#85867D"
    patches.extend([((left, right, front - .46, front), drain, _DRAIN),
                    ((left, right, back, back + .19), "#9B9A8E", _DRAIN)])
    if depth > 14. and x1 - x0 > 20.:
        patches.extend(_drain(right - 1.22, front - .24, "#8C8E83", "#72756D"))
    _finish(g, bounds, z, color, patches, omit=omit)

    if vents:
        g.group("南馆屋面 · 矮通风帽")
        for x, y, w, d in vents:
            _low_vent(g, x, y, z + _DECK, w, d, "#BEBAAA")
    g.group(part)


def teaching_wing(g, a, b, top, court, east):
    """Finish the four existing Mingde/Huizhi teaching wings around their plant."""
    part = g.name
    # The slab top is 4.5 mm above the existing roof-section datum.
    z = top + .0045
    outer, inner = -court * (b - .10), court * (b - 3.69)
    back, front = sorted((outer, inner))
    bounds = left, right, back, front = -a + .17, a - .17, back + .125, front - .125
    south_block = court > 0
    color = "#929188" if south_block else "#ABA89D"
    shift = 1.1 * east
    edge = left if east < 0 else right
    bay = (min(edge, shift + 4.8 * east), max(edge, shift + 4.8 * east), back, front)
    niche = (left, right, back, back + 7.5) if south_block else (left, right, front - 8.7, front)
    patches = [(bay, "#898B82" if south_block else "#A4A197", _DECK),
               (niche, "#98978D" if south_block else "#B1ADA1", _DECK)]
    seam_color = "#86887F" if south_block else "#9C9A90"
    grid_x = (-13.4 + shift, 3.2 + shift, 14.65 + shift) if south_block else (-12.2 - shift, 6.4 + shift)
    grid_y = (-2.0,) if south_block else (court * 2.7,)
    patches.extend(_seams(bounds, seam_color, xs=grid_x, ys=grid_y))

    house_x, house_y = east * (a - 9.2), -court * (b - 4.4)
    door_y = house_y + court * 2.75
    door_x = house_x - east * 1.28
    access = sorted((door_y, door_y + court * (4.8 if south_block else 6.8)))
    apron = sorted((door_y + court * .60, door_y + court * 2.15))
    patches.extend([((door_x - .82, door_x + .82, *access), "#B9B2A3", _PAVING),
                    ((door_x - 2.22, door_x + 2.22, *apron), "#B9B2A3", _PAVING)])
    drain_edge = (back, back + .47) if south_block else (front - .47, front)
    patches.extend([((left, right, *drain_edge), "#84867E" if south_block else "#96978E", _DRAIN),
                    ((right - .22, right, back, front), "#A29E93", _DRAIN)])
    drain_y = sum(drain_edge) / 2
    patches.extend(_drain(-.86 * east, drain_y, "#A2A198", "#797B72"))

    units = [-east * (a - 6.1 - 2.35 * k) for k in range(4)]
    unit_y = -court * 2.2
    omit = [(x - .66, x + .66, unit_y - .65, unit_y + .65) for x in units]
    omit.append((house_x - 3.89, house_x + 3.89, house_y - 2.93, house_y + 2.93))
    for x in (-a + 6.7, a - 6.7):
        y = -court * (b - 2.91)
        omit.append((x - 6.18, x + 6.18, y - 2.685, y + 2.685))
    g.group("屋面 · 保护层与排水")
    _finish(g, bounds, z, color, patches, omit=omit)

    g.group("屋面 · 机房检修门和百叶")
    _louver(g, (door_x, door_y, z + 1.03), 1.13, 1.79, (0, court), door=True)
    _louver(g, (house_x + east * 1.52, door_y, z + 1.40), 1.51, .69, (0, court))
    for x in units:
        _louver(g, (x, unit_y + court * .615, top + .50), .89, .39, (0, court))
    g.group(part)


def zhiyuan(g, rectangle, z, equipment):
    """Set out the pale roof protection slabs around the three existing bodies."""
    part = g.name
    x0, x1, y0, y1 = rectangle
    # The upper brick bands also extend .81 m behind the narrow parapet.
    bounds = left, right, back, front = x0 + .835, x1 - .835, y0 + .835, y1 - .835
    patches = [((left, -31.25, back, front), "#B5B4AA", _DECK),
               ((-31.25, 31.7, 7.1, front), "#BAB9AE", _DECK),
               ((31.7, right, back, front), "#B7B7AC", _DECK)]
    patches.extend(_seams(bounds, "#ABA99E", xs=(-31.25, -21.05, -11.4, .8, 10.6, 21.75, 31.7),
                          ys=(-9.6, -1.95, 7.1, 13.25), width=.061))
    # Service strips end at existing enclosures; the centre unit sits farther back.
    patches.extend([((-28.85, 27.65, -4.30, -2.82), "#C7C5B8", _PAVING),
                    ((-23.6, -21.8, -2.82, -2.27), "#C7C5B8", _PAVING),
                    ((-.95, 1.05, -2.82, -.25), "#C7C5B8", _PAVING),
                    ((19.6, 21.54, -2.82, .25), "#C7C5B8", _PAVING),
                    ((left, right, back, back + .49), "#A0A39C", _DRAIN),
                    ((left, right, front - .37, front), "#A7A9A1", _DRAIN),
                    ((left, left + .26, back, front), "#A5A79F", _DRAIN)])
    for x in (-32.65, 30.25):
        patches.extend(_drain(x, back + .24, "#AEAEA2", "#84877F"))
    g.group("屋面 · 分缝铺装与沿边排水")
    _finish(g, bounds, z, "#C0BFB3", patches, omit=equipment)
    g.group(part)
