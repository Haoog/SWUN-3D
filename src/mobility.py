"""Origin-centred parked vehicles. The road is at Z=0 and the nose faces +X."""

from math import cos, sin, sqrt, tau


RUBBER = "#2C3336"
TRIM = "#48535A"
METAL = "#ADBABC"


def _mix(p, q, t):
    return tuple(a + (b - a) * t for a, b in zip(p, q))


def _shell(g, layers, color, caps=True, closed=False):
    count = len(layers[0])
    vertices = [p for layer in layers for p in layer]
    limit = len(layers) if closed else len(layers) - 1
    faces = []
    for row in range(limit):
        a, b = row * count, (row + 1) % len(layers) * count
        for i in range(count):
            j = (i + 1) % count
            faces.append((a + i, a + j, b + j, b + i))
    if caps:
        faces.extend((tuple(reversed(range(count))),
                      tuple(range(len(vertices) - count, len(vertices)))))
    g.mesh(vertices, faces, color)


def _wheel_levels(g, x, y, z, profile, color, n=16, closed=False):
    layers = [
        [(x + radius * cos(tau * i / n), y + across, z - radius * sin(tau * i / n))
         for i in range(n)]
        for across, radius in profile
    ]
    _shell(g, layers, color, caps=not closed, closed=closed)


def _chamfer(x0, x1, w, dx, dy, z):
    return [
        (x0 + dx, -w, z), (x1 - dx, -w, z),
        (x1, -w + dy, z), (x1, w - dy, z),
        (x1 - dx, w, z), (x0 + dx, w, z),
        (x0, w - dy, z), (x0, -w + dy, z),
    ]


# The film and atlas identify a wheel solely by its hub-centred position.
_CAR_AXLES = (-1.34, 1.34)
_CAR_TRACK = .799
_CAR_HUB_Z = .322
_CAR_PAINT = ("#E8E9E2", "#6E96AF", "#9DA7AC", "#C6B9A4")
_CAR_FRAME = "#2E373B"
_CAR_OPENING = "#30383B"

# Glass sill and header: rear X, front X, half-width, height.
# Sedan, hatchback, liftback, compact crossover, all in the same envelope.
_CAR_GREENHOUSES = (
    ((-1.53, 1.125, .796, .976), (-.885, .461, .647, 1.427)),
    ((-1.956, 1.008, .801, .973), (-1.383, .368, .680, 1.435)),
    ((-1.862, 1.218, .799, .958), (-.790, .439, .636, 1.427)),
    ((-1.896, 1.126, .809, 1.027), (-1.359, .430, .695, 1.447)),
)


def _car_colored_faces(g, vertices, colored_faces):
    by_color = {}
    for face, color in colored_faces:
        by_color.setdefault(color, []).append(face)
    for color, faces in by_color.items():
        indices = dict.fromkeys(i for face in faces for i in face)
        for new, old in enumerate(indices):
            indices[old] = new
        g.mesh([vertices[i] for i in indices],
               [tuple(indices[i] for i in face) for face in faces], color)


def _car_end_x(y):
    # A flat central bumper and a swept return at the outer lamp.
    return 2.176 - .28 * max(0., abs(y) - .410)


def _car_clip_y(points, edge, keep_upper):
    """Clip a fascia outline at the crease between its two planes."""
    result = []
    for a, b in zip(points[-1:] + points[:-1], points):
        inside_a = (a[0] >= edge) if keep_upper else (a[0] <= edge)
        inside_b = (b[0] >= edge) if keep_upper else (b[0] <= edge)
        if inside_a != inside_b and a[0] != edge and b[0] != edge:
            _, z = _mix(a, b, (edge - a[0]) / (b[0] - a[0]))
            result.append((edge, z))
        if inside_b:
            result.append(b)
    return result


def _car_end_panel(g, direction, outline, offset, color):
    # Y/Z outlines are counterclockwise viewed from the front.
    for low, high in ((-1., -.410), (-.410, .410), (.410, 1.)):
        segment = _car_clip_y(_car_clip_y(outline, low, True), high, False)
        segment = list(dict.fromkeys(segment))
        if len(segment) < 3:
            continue
        vertices = [(direction * (_car_end_x(y) + offset), y, z) for y, z in segment]
        face = tuple(range(len(vertices)))
        g.mesh(vertices, [face if direction == 1 else face[::-1]], color)


def _car_body(g, paint, variant):
    # Lower shell stations follow both the side profile and the swept wheel arches.
    sections = (
        (-2.176, .821, .822), (-1.935, .877, .887), (-1.77, .896, .912), (-1.62, .906, .930),
        (-1.34, .915, .950), (-.86, .901, .963), (-.20, .883, .965),
        (.44, .889, .964), (1.02, .904, .938), (1.34, .915, .915),
        (1.64, .903, .884), (1.77, .891, .867), (1.93, .878, .847), (2.176, .807, .807),
    )
    height = (
        (0., 0., 0., 0., 0., 0., 0., 0., 0., 0., 0., 0., 0., 0.),
        (.021, .025, .024, .022, .012, .005, 0., 0., -.006, -.012, -.013, -.011, -.010, -.006),
        (.020, .022, .014, .007, -.006, -.009, -.009, -.010, -.013, -.015, -.017, -.016, -.016, -.014),
        (.039, .048, .050, .052, .056, .056, .050, .049, .053, .054, .046, .036, .029, .016),
    )[variant]
    sections = [(x, w, z + dz) for (x, w, z), dz in zip(sections, height)]
    sill = .263
    arch = .368
    # Circle chords remain outside even the yaw-swept tyre (radius < .343 m).
    start = .16
    arch_angles = [start + (tau / 2 - 2 * start) * i / 8 for i in range(9)]
    arch_run = arch * cos(start)
    shoulder_stations = {x for x, _, _ in sections}
    stations = shoulder_stations.copy()
    for axle in _CAR_AXLES:
        for angle in arch_angles:
            x = axle + arch * cos(angle)
            if min(abs(x - k) for k in shoulder_stations) > .005:
                stations.add(x)
        stations.update((axle - .385, axle + .385))
    profiles = []
    for x in sorted(stations):
        for a, b in zip(sections, sections[1:]):
            if a[0] <= x <= b[0]:
                _, width, top = _mix(a, b, (x - a[0]) / (b[0] - a[0]))
                break
        bottom = sill + .072 * max(0., (abs(x) - 1.72) / .456)
        distance = min(abs(x - axle) for axle in _CAR_AXLES)
        if distance <= arch_run + 1.e-9:
            bottom = max(bottom, _CAR_HUB_Z + sqrt(arch * arch - distance * distance))
        # Along the belt the changing slope catches light on the same body paint.
        shoulder = top - .112
        side = [(.410, bottom), (.953 * width, bottom),
                (.980 * width, bottom + .029),
                (.9886 * width, bottom + .029 + .43 * (shoulder - bottom - .029)),
                (width, shoulder), (.978 * width, top - .055),
                (.884 * width, top - .022), (.410, top - .007)]
        profiles.append((x, side, top))
    layers = []
    for x, side, top in profiles:
        cross = side + [(0., top)] + [(-y, z) for y, z in side[::-1]]
        sweep = max(0., (abs(x) - 1.77) / .406)
        layers.append([(x + (1 if x > 0 else -1) * sweep * (_car_end_x(y) - 2.176), y, z)
                       for y, z in cross])
    count = len(layers[0])
    faces = []
    upper_rows = [row for row, (x, _, _) in enumerate(profiles) if x in shoulder_stations]
    # Wheel-cut stations only tessellate the lower flanks. The shoulder
    # and hood follow the same interpolated shape with their own stations.
    for a, b in zip(upper_rows, upper_rows[1:]):
        for i, j in ((4, 5), (5, 6), (6, 7), (7, 9), (9, 10), (10, 11), (11, 12)):
            faces.append(((a * count + i, a * count + j,
                           b * count + j, b * count + i), paint))
    for row, (x, _, _) in enumerate(profiles[:-1]):
        near_wheel = min(abs(x - axle) for axle in _CAR_AXLES) < .38
        for i, j in ((0, 1), (1, 2), (2, 4), (12, 14), (14, 15), (15, 16), (16, 0)):
            color = paint
            if i == count - 1 or (i in (0, 15) and near_wheel):
                color = _CAR_OPENING
            elif i in (1, 14) and variant == 3:
                color = "#515655"
            faces.append(((row * count + i, row * count + j,
                           (row + 1) * count + j, (row + 1) * count + i), color))
    _car_colored_faces(g, [p for ring in layers for p in ring], faces)
    for direction, ring in ((-1, layers[0]), (1, layers[-1])):
        cap = [(y, z) for i, (_, y, z) in enumerate(ring) if i not in (3, 8, 13)]
        _car_end_panel(g, direction, cap, 0., paint)

    # Taper the undertray inboard at each axle, allowing front steering.
    floor = []
    for x, width in ((-1.78, .444), (-.97, .444), (-.81, .598),
                     (.81, .598), (.97, .444), (1.78, .444)):
        floor.append([(x, -width, .2375), (x, width, .2375),
                      (x, width, .3885), (x, -width, .3885)])
    _shell(g, floor, _CAR_OPENING)
    return profiles


def _car_cabin_ring(section):
    rear, front, half, z = section
    # The front and rear screens bow across their width. The side cutout
    # columns correspond to the A, B and C pillars and the rear quarter light.
    side_breaks = (0., .046, .164, .193, .535, .568, .947, 1.)
    side_start = rear + .136
    side_end = front - .184
    side = [(side_start + t * (side_end - side_start),
             -half * (1. - .025 * (2 * t - 1)**2), z) for t in side_breaks]
    front_screen = [(front - .049 * t*t, t * (half - .114), z - .013*t*t)
                    for t in (-1., -.932, -.52, 0., .52, .932, 1.)]
    rear_screen = [(rear + .054 * t*t, t * (half - .111), z - .014*t*t)
                   for t in (1., .925, .5, 0., -.5, -.925, -1.)]
    return side + front_screen + [(x, -y, h) for x, y, h in side[::-1]] + rear_screen


def _car_cabin(g, paint, variant):
    sill, header = _CAR_GREENHOUSES[variant]
    rear, front, width, z = sill
    # A foot buried in the lower shell, then a gasket, curved glazing and
    # two low roof-crown bands. Rings share the same boundary vertices.
    foot = (rear + .013, front + .032, width + .007, z - .099)
    crown = (header[0] + .072, header[1] - .062, header[2] - .058, 1.477)
    ridge = (crown[0] + .121, crown[1] - .106, crown[2] - .108,
             1.501 if variant == 1 else 1.5)
    sections = [foot, sill]
    for t, bow in ((.045, .013), (.69, .031), (.951, .007)):
        lo, hi, half, h = _mix(sill, header, t)
        sections.append((lo - bow, hi + bow, half + bow * .57, h))
    sections.extend((header, crown, ridge))
    layers = [_car_cabin_ring(s) for s in sections]
    count = len(layers[0])
    # Lower, upper and side tint stay close in value for overcast campus shots.
    glass = {
        "side": ("#3C4E57", "#52636B"),
        "front": ("#465A62", "#60717A"),
        "back": ("#405259", "#536770"),
    }
    side_panels = (3, 5, 16, 18)
    faces = []
    for row in range(len(layers) - 1):
        for i in range(count):
            j = (i + 1) % count
            color = paint
            if 1 <= row <= 4:
                color = _CAR_FRAME
                if row in (2, 3):
                    if i in side_panels or i in (1, 20):
                        color = glass["side"][row - 2]
                    elif 9 <= i <= 12:
                        color = glass["front"][row - 2]
                    elif 24 <= i <= 27:
                        color = glass["back"][row - 2]
            faces.append(((row * count + i, row * count + j,
                           (row + 1) * count + j, (row + 1) * count + i), color))
    roof = tuple(range((len(layers) - 1) * count, len(layers) * count))
    # This upper patch is planar. Flatten its tiny screen-edge drop.
    layers[-1] = [(x, y, ridge[-1]) for x, y, _ in layers[-1]]
    faces.append((roof, paint))
    _car_colored_faces(g, [p for ring in layers for p in ring], faces)
    return sill


def _car_side_point(profiles, x, level, side, offset):
    for a, b in zip(profiles, profiles[1:]):
        if a[0] <= x <= b[0]:
            y, z = _mix(a[1][level], b[1][level], (x - a[0]) / (b[0] - a[0]))
            return x, side * (y + offset), z
    raise ValueError("Door panel lies outside the car body")


def _car_doors(g, profiles, sill, variant, paint):
    rear, front, _, _ = sill
    pillar = (rear + .136) + .552 * (front - .184 - rear - .136)
    seam = ("#929690", "#526E7C", "#727E83", "#8C8171")[variant]
    for side in (-1, 1):
        # From the roof pillar through the shoulder to the rocker. The rear
        # door shuts ahead of the tyre and flares above its wheel cut.
        for xs in ((-.012, -.014, -.013, -.008, .012, .040),
                   (.894, .945, .951, .888, .819, .767),
                   (-1.220, -1.205, -1.144, -.975, -.879, -.855)):
            xs = [x + pillar if abs(x) < .05 else x for x in xs]
            vertices = []
            for x, level in zip(xs, (7, 6, 5, 4, 3, 2)):
                for d in (-.0045, .0045):
                    p = _car_side_point(profiles, x + d, level, side, .004)
                    if level == 7:
                        p = _mix(_car_side_point(profiles, x + d, 6, side, .004), p, .12)
                    vertices.append(p)
            faces = [(a, a + 1, a + 3, a + 2) for a in range(0, len(vertices) - 2, 2)]
            g.mesh(vertices, [f[::-1] for f in faces] if side == -1 else faces, seam)
        for x in (pillar + .146, -.692):
            _, y, z = _car_side_point(profiles, x, 5, side, .007)
            g.ell((x, y, z - .015), (.064, .010, .010), paint, n=8, rings=2)
            # The grip opens below the body-colour pull, leaving a fine shadow.
            g.ell((x, y, z - .025), (.052, .006, .004), seam, n=8, rings=2)


def _car_mirrors(g, paint, sill):
    front = sill[1]
    for side in (-1, 1):
        x = front - .184
        z = sill[-1] + .063
        g.beam((x - .085, side * (sill[2] - .026), z - .045),
               (x - .018, side * .856, z - .024), .020, _CAR_FRAME, n=5)
        # Three latitude bands sample a maximum of sqrt(3)/2 of the equator.
        g.ell((x, side * .855, z), (.089, .118 / sqrt(3), .043), paint, n=8, rings=3)
        glass_y = side * .854
        glass = [(x - .074, glass_y + y, z + h)
                 for y, h in ((-.036, -.014), (.031, -.014),
                              (.043, .005), (.027, .023), (-.028, .021))]
        g.mesh(glass, [(4, 3, 2, 1, 0)], "#657C84")


def _car_bumpers(g, variant):
    intake_width = (.420, .419, .379, .418)[variant]
    intake_z = (.487, .473, .483, .497)[variant]
    lower_intake = [(-intake_width + .051, intake_z - .060),
                    (intake_width - .051, intake_z - .060),
                    (intake_width, intake_z + .047),
                    (-intake_width, intake_z + .047)]
    _car_end_panel(g, 1, lower_intake, .002, _CAR_OPENING)
    for h, span in ((-.037, .925), (-.012, .955), (.013, .983)):
        y = intake_width * span - .029
        _car_end_panel(g, 1, [(-y, intake_z + h), (y, intake_z + h),
                              (y, intake_z + h + .009), (-y, intake_z + h + .009)],
                       .004, "#4F595B")
    nose_z = (.664, .640, .654, .658)[variant]
    grille_w = (.389, .334, .330, .386)[variant]
    grille_h = (.054, .038, .024, .085)[variant]
    upper = [(-grille_w + .033, nose_z - grille_h), (grille_w - .033, nose_z - grille_h),
             (grille_w, nose_z), (-grille_w, nose_z)]
    _car_end_panel(g, 1, upper, .002, _CAR_FRAME)
    _car_end_panel(g, 1, [(-grille_w + .038, nose_z - .012), (grille_w - .038, nose_z - .012),
                          (grille_w - .028, nose_z - .005), (-grille_w + .028, nose_z - .005)],
                   .004, "#7F8C8E")
    rear_inset = [(-.577, .413), (.577, .413), (.622, .456), (-.622, .456)]
    _car_end_panel(g, -1, rear_inset, .002, "#515A5C")

    # Slim light housings follow the bumper sweep. Only the two emitting
    # facets carry the reserved RGB, so the lens surrounds stay dark at night.
    head_inner = (.414, .419, .430, .417)[variant]
    head_outer = (.728, .737, .720, .738)[variant]
    head_z = (.678, .665, .668, .691)[variant]
    tail_inner = (.449, .473, .416, .437)[variant]
    tail_outer = (.754, .755, .744, .753)[variant]
    tail_z = (.694, .711, .711, .728)[variant]
    for side in (-1, 1):
        def panel(direction, shape, offset, color):
            outline = [(side * y, z) for y, z in shape]
            _car_end_panel(g, direction, outline if side == 1 else outline[::-1], offset, color)

        a, b, z = head_inner, head_outer, head_z
        rise = (.039, .019, .036, .024)[variant]
        panel(1, [(a, z - .034), (b - .039, z - .035 + rise),
                  (b, z + rise), (b - .052, z + .027 + rise),
                  (a + .033, z + .012)], .003, "#3D4A50")
        panel(1, [(a + .045, z - .010), (b - .047, z + rise - .017),
                  (b - .031, z + rise - .002), (a + .065, z + .011)],
              .007, "#F4F2DC")
        panel(1, [(b - .124, z + rise - .027), (b - .064, z + rise - .027),
                  (b - .052, z + rise - .019), (b - .133, z + rise - .020)],
              .006, "#A5ADB0")

        a, b, z = tail_inner, tail_outer, tail_z
        rise = (.026, .048, .009, .034)[variant]
        panel(-1, [(a, z - .028), (b - .038, z + rise - .053),
                   (b, z + rise - .018), (b - .026, z + rise + .011),
                   (a + .031, z + .020)], .003, "#8C4948")
        panel(-1, [(a + .029, z - .003), (b - .047, z + rise - .017),
                   (b - .032, z + rise - .006), (a + .047, z + .009)],
              .007, "#CF7468")
        panel(-1, [(a + .078, z - .025), (b - .070, z + rise - .033),
                   (b - .066, z + rise - .025), (a + .086, z - .018)],
              .006, "#BCA8A0")

    plate_color = "#769785" if variant in (2, 3) else "#3E607C"
    for direction, z in ((1, .555), (-1, .559 if variant != 1 else .602)):
        g.box((direction * 2.186, 0., z), (.026, .341, .084), _CAR_FRAME)
        _car_end_panel(g, direction, [(-.156, z - .034), (.156, z - .034),
                                      (.156, z + .034), (-.156, z + .034)],
                       2.200274 - 2.176, plate_color)


def _car_wheels(g):
    tire = [(-.108, .282), (-.101, .306), (-.080, .322),
            (.080, .322), (.101, .306), (.108, .282)]
    for axle in _CAR_AXLES:
        for side in (-1, 1):
            y = side * _CAR_TRACK
            _wheel_levels(g, axle, y, _CAR_HUB_Z, tire, RUBBER)

            def point(offset, radius, angle):
                return (axle + radius * cos(angle), y + side * offset,
                        _CAR_HUB_Z + radius * sin(angle))

            def face(points, color):
                indices = tuple(range(len(points)))
                g.mesh(points, [indices[::-1] if side == 1 else indices], color)

            angles = [tau * i / 12 for i in range(12)]
            face([point(.109, .207, angle) for angle in angles], "#485357")
            rim = ([point(.109, .221, angle) for angle in angles] +
                   [point(.114, .202, angle) for angle in angles])
            rings = [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)]
            g.mesh(rim, [f[::-1] for f in rings] if side == 1 else rings, METAL)
            for i in range(5):
                angle = tau * i / 5
                # Tapered machined spokes with a darker chamfer along the trailing edge.
                points = [point(d, r, angle + side * a) for d, r, a in
                          ((.114, .045, -.41), (.114, .192, -.120), (.112, .211, .058),
                           (.113, .054, .28), (.1095, .054, .52), (.1095, .199, .12))]
                top, bevel = (0, 1, 2, 3), (3, 2, 5, 4)
                g.mesh(points, [top[::-1]], "#BFC8C8")
                g.mesh(points, [bevel[::-1]], "#788688")
            face([point(.115, .059, tau * i / 8) for i in range(8)], "#A3AFAE")


def car(g, variant=0):
    """Build one of four unbadged compacts at the common animation origin."""
    variant %= len(_CAR_PAINT)
    paint = _CAR_PAINT[variant]
    profiles = _car_body(g, paint, variant)
    sill = _car_cabin(g, paint, variant)
    _car_doors(g, profiles, sill, variant, paint)
    _car_mirrors(g, paint, sill)
    _car_bumpers(g, variant)
    _car_wheels(g)


def _bike_wheel(g, x):
    z = .305
    tyre = [(-.021, .277), (-.023, .293), (-.014, .305), (.014, .305),
            (.023, .293), (.021, .277), (.012, .273), (-.012, .273)]
    rim = [(-.014, .262), (-.014, .277), (.014, .277), (.014, .262)]
    _wheel_levels(g, x, 0, z, tyre, RUBBER, 20, closed=True)
    _wheel_levels(g, x, 0, z, rim, METAL, 20, closed=True)
    for i in range(16):
        t = tau * i / 16
        y = .023 if i % 2 else -.023
        g.beam((x + .030 * cos(t + .4), y, z + .030 * sin(t + .4)),
               (x + .266 * cos(t), 0, z + .266 * sin(t)), .0046, METAL, n=4)
    g.beam((x, -.041, z), (x, .041, z), .029, TRIM, n=8)


def _basket(g, color):
    bottom = (.398, .661, .116, .726)
    top = (.373, .718, .156, .921)
    g.box((.5295, 0, .729), (.263, .232, .019), TRIM)
    for x0, x1, w, z in (bottom, top):
        ring = [(x0, -w, z), (x1, -w, z), (x1, w, z), (x0, w, z)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            g.beam(a, b, .011 if z > .8 else .008, color, n=5)
    for side in (-1, 1):
        for i in range(7):
            t = i / 6
            g.beam((bottom[0] + t * (bottom[1] - bottom[0]), side * bottom[2], bottom[3]),
                   (top[0] + t * (top[1] - top[0]), side * top[2], top[3]),
                   .0052, color, n=4)
        for i in range(1, 5):
            t = -1 + 2 * i / 5
            k = 0 if side < 0 else 1
            g.beam((bottom[k], t * bottom[2], bottom[3]), (top[k], t * top[2], top[3]),
                   .0052, color, n=4)
    g.beam((.312, 0, .707), (.518, 0, .737), .020, TRIM, n=6)


def bike(g, variant=0):
    """Four low-step bicycle colours with wire baskets and deployed kickstands."""
    color = ("#398E95", "#4C889D", "#489489", "#6D9DB0")[variant % 4]
    for x in (-.52, .52):
        _bike_wheel(g, x)
    crank = (-.128, 0, .358)
    seat = (-.239, 0, .764)
    head = (.284, 0, .796)
    joint = (.344, 0, .616)
    for a, b, r in (
        (crank, seat, .031), (crank, (.056, 0, .441), .037),
        ((.056, 0, .441), joint, .041), (joint, head, .038),
        ((-.134, 0, .448), (.244, 0, .650), .022),
    ):
        g.beam(a, b, r, color, n=9)
    for side in (-1, 1):
        rear = (-.52, side * .041, .305)
        g.beam(rear, (-.150, side * .037, .355), .014, color, n=7)
        g.beam(rear, (-.248, side * .037, .712), .014, color, n=7)
        g.beam((.52, side * .041, .305), (.438, side * .043, .517), .018, color, n=7)
        g.beam((.438, side * .043, .517), (.344, side * .041, .633), .022, color, n=7)

    g.beam(seat, (-.275, 0, .893), .017, METAL, n=8)
    _shell(g, [
        _chamfer(-.385, -.153, .052, .049, .020, .891),
        _chamfer(-.406, -.130, .077, .050, .026, .916),
        _chamfer(-.382, -.157, .066, .050, .027, .944),
    ], TRIM)
    g.beam(head, (.250, 0, .992), .022, METAL, n=8)
    for side in (-1, 1):
        g.beam((.25, 0, .992), (.244, side * .106, .999), .016, METAL, n=7)
        g.beam((.244, side * .106, .999), (.190, side * .184, 1.028), .015, METAL, n=7)
        g.beam((.190, side * .184, 1.028), (.174, side * .247, 1.029), .022, TRIM, n=8)
        g.beam((.198, side * .174, 1.026), (.242, side * .238, 1.012), .008, METAL, n=5)

    g.beam((-.128, -.079, .358), (-.128, .079, .358), .023, TRIM, n=8)
    for x, z, radius in ((-.128, .358, .079), (-.52, .305, .039)):
        g.beam((x, -.043, z), (x, -.061, z), radius, METAL, n=12)
    for a, b in (((-.52, -.052, .344), (-.128, -.052, .437)),
                 ((-.52, -.052, .266), (-.128, -.052, .279))):
        g.beam(a, b, .008, RUBBER, n=5)
    for side in (-1, 1):
        px, pz = -.128 + side * .11, .358 - side * .074
        g.beam((-.128, side * .066, .358), (px, side * .097, pz), .012, METAL, n=6)
        g.box((px, side * .124, pz), (.089, .089, .026), TRIM)
        g.box((px + .044, side * .130, pz), (.006, .061, .014), "#BD9257")
    g.beam((-.228, -.024, .344), (-.359, -.144, .008), .012, TRIM, n=6)
    g.box((-.362, -.145, .009), (.045, .029, .018), TRIM)
    _basket(g, color)
    g.box((.730, 0, .840), (.027, .067, .055), "#D2DED4")
    g.box((-.365, 0, .792), (.036, .052, .032), "#AD544C")
    g.beam((-.365, 0, .792), (-.265, 0, .857), .014, TRIM, n=6)
