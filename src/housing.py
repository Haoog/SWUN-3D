"""Housing envelopes for SWUN's Hangkonggang campus, in local metres.

The lake-side and north-campus field references establish different facade rhythms.
Named profiles follow the current site plan. Openings, roof equipment, and the
north residential footprints are interpreted from the available views.
"""

from math import isfinite

from blocks import _Facade, _entry, _north_dorm, _rows


_BRICK = ("#A46A55", "#A9715D", "#9F614F", "#AD735E")
_NORTH_BRICK = ("#A77163", "#AD7666", "#9F695C", "#B17A69")
_PLAZA_BRICK = ("#9E6555", "#A46E5B", "#9A6454", "#A36A58")
_COURT_BRICK = ("#A87664", "#A37261", "#B17D6B", "#AA7161")
_REVEAL = "#846253"
_FRAME = "#D9D8CA"
_GLAZING = ("#475A60", "#56666C", "#45606F", "#647782")
_RAIL = "#C9CECA"
_SLAB = "#AAA9A1"
_BASE = "#85837A"
_UNIT = "#DBDDD3"
_METAL = "#747C7B"
_STONE = "#CAC9C0"
_STAIR = "#9E9F96"

# Two contrasting wall finishes, a return/elevator tone, balcony fascia, and roof.
_RESIDENTIAL = (
    ("#B6A7A1", "#CEC8BE", "#96918C", "#B4BAC0", "#ABA497"),
    ("#AE9188", "#C9C2B6", "#99918A", "#ABB7BD", "#B2AA9B"),
    ("#A5988C", "#C4C4B9", "#8E8F88", "#AAB5BB", "#A6A49C"),
    ("#B8988C", "#CDC8BD", "#A0958D", "#B9C0C1", "#B7AE9D"),
)


def _area(face, u0, u1, z0, z1, color, offset=0):
    if u1 - u0 > 1e-6 and z1 - z0 > 1e-6:
        face.panel((u0 + u1) / 2, (z0 + z1) / 2, u1 - u0, z1 - z0, offset, color)


def _opening(face, limits, u, z, width, height, depth, wall, *, sill=True):
    """Masonry with a real aperture and four reveals, open to the inset plane."""
    x0, x1, z0, z1 = limits
    l, r = u - width / 2, u + width / 2
    b, t = z - height / 2, z + height / 2
    _area(face, x0, l, z0, z1, wall)
    _area(face, r, x1, z0, z1, wall)
    _area(face, l, r, z0, b, wall)
    _area(face, l, r, t, z1, wall)
    vertices = [face.point(x, h, n)
                for n in (0, -depth) for x, h in ((l, b), (r, b), (r, t), (l, t))]
    direction = -1 if face.ny > 0 or face.nx < 0 else 1
    quads = [(i, (i+1) % 4, (i+1) % 4 + 4, i+4)[::direction] for i in range(0 if sill else 1, 4)]
    face.g.mesh(vertices, quads, _REVEAL)


def _sash(face, u, z, width, height, glass, offset, *, split=True):
    # The trim occupies about 8 cm. Each glass pane has its own seat.
    edge = min(.082, width * .11)
    face.panel(u, z, width, height, offset, _FRAME)
    clear = width - edge * 2
    if split:
        pane = (clear - edge * .75) / 2
        for sign in (-1, 1):
            face.panel(u + sign * (clear - pane) / 2, z, pane, height - edge * 2,
                       offset + .008, glass)
    else:
        face.panel(u, z, clear, height - edge * 2, offset + .008, glass)


def _window(face, cell, u, z, width, height, wall, glass, *, split=True):
    _opening(face, cell, u, z, width, height, .17, wall)
    _sash(face, u, z, width - .018, height - .018, glass, -.16, split=split)


def _guard(face, u, width, z, inner, outer, color, *, dense=False):
    """Open horizontal rails with side returns and floor-mounted posts."""
    left, right = u - width / 2, u + width / 2
    # Solid front tubes and thin folded returns leave the guard open.
    returns = ((left, inner, outer), (right, outer, inner))
    direction = -1 if face.ny > 0 or face.nx < 0 else 1
    for rise in ((.26, .44, .62, .80, 1.00) if dense else (.37, .68, 1.00)):
        rail = .053 if rise > .9 else .037
        lo, hi = z + rise - rail, z + rise
        for x, d0, d1 in returns:
            v = [face.point(x, lo, d0), face.point(x, lo, d1),
                 face.point(x, hi, d1), face.point(x, hi, d0)]
            face.g.mesh(v, [(0, 1, 2, 3)[::direction]], color)
        # The return geometry closes the tubes at the ends.
        profile = ((lo, outer), (hi, outer), (hi, outer - .035), (lo, outer - .035))
        beam = [face.point(x, h, n) for x in (left, right) for h, n in profile]
        quads = [(i, i+4, (i+1) % 4 + 4, (i+1) % 4)[::direction] for i in range(4)]
        face.g.mesh(beam, quads, color)
    for x in (left + .02, right - .02):
        face.box(x, z + .49, .054, .98, outer - .060, .054, color)


def _loggia(face, cell, u, z0, row_h, width, wall, glass, *, paired, plaza=False):
    # The opening has an actual shadowed landing and a window/door at the rear.
    g = face.g
    floor = z0 + .21
    clear_h = min(row_h - .49, 2.37)
    z = floor + clear_h / 2
    inset = .80 if paired else .68
    outer = .86 if plaza else .60 if paired else .71
    _opening(face, cell, u, z, width, clear_h, inset, wall, sill=False)
    face.panel(u, z, width, clear_h, -inset + .008, "#86786D")
    door_w = width * (.37 if paired else .69)
    positions = (u - width * .245, u + width * .245) if paired else (u,)
    for x in positions:
        _sash(face, x, z - .09, door_w, clear_h - .32, glass, -inset + .018)
    g.group("阳台栏杆与空调")
    face.box(u, floor - .095, width + .16, .19, -inset - .01, outer + inset + .01,
             _SLAB if paired else "#BDB8AB")
    # The slab's pale lip is restricted to the width of this landing.
    face.panel(u, floor - .097, width + .13, .116, outer + .003,
               "#C6CBCA" if paired else "#C9C5B9")
    _guard(face, u, width + .06, floor, -.02, outer - .03, _RAIL, dense=plaza)
    g.group("外立面与入口")


def _fan(face, u, z):
    g = face.g
    g.group("阳台栏杆与空调")
    face.box(u, z, .73, .475, .052, .275, _UNIT)
    face.panel(u, z - .258, .56, .055, .285, _METAL)
    # A shallow octagonal grille is visible in close shots without moving fan parts.
    radius = .145
    unit_circle = ((1, 0), (.707, .707), (0, 1), (-.707, .707),
                   (-1, 0), (-.707, -.707), (0, -1), (.707, -.707))
    vertices = [face.point(u - .129 + x * radius, z + h * radius, .332)
                for x, h in unit_circle]
    direction = -1 if face.ny > 0 or face.nx < 0 else 1
    g.mesh(vertices, [tuple(range(8))[::direction]], "#777E7A")
    shelf = [face.point(u + x, z - .24, d)
             for x, d in ((-.28, .002), (.28, .002), (.28, .285), (-.28, .285))]
    g.mesh(shelf, [(3, 2, 1, 0)[::direction]], _METAL)
    g.group("外立面与入口")


def _dorm_long(face, x0, x1, floors, wall, profile, north_side, variant):
    story = 3.15
    span = x1 - x0
    paired = profile in ("paired", "plaza")
    plaza = profile == "plaza" and not north_side
    count = min(15, max(2, round(span / (3.82 if paired else 4.05))))
    pitch = span / count
    centers = [x0 + (i + .5) * pitch for i in range(count)]
    entry = count // 2
    if profile == "lake" and count > 6:
        entry = count - 2 if north_side else 1
    if plaza:
        balcony = set(range(2, count - 1, 4))
        entry = count // 2 + 1 if count > 4 else count // 2
    elif paired:
        balcony = {i for i in range(1, count - 1) if i % 2 == int(north_side)}
        if north_side:
            balcony = {i for i in balcony if (i + 1) % 3 != 0}
    elif profile == "lake" and count >= 7:
        balcony = {max(1, count // 4), min(count - 2, count * 3 // 4)}
    elif profile == "court":
        balcony = {max(0, count // 3), min(count - 1, count * 2 // 3)}
    else:
        balcony = {count // 2} if count <= 3 else {1, count - 2}
    if not north_side:
        balcony.discard(entry)
    elif paired or profile == "lake":
        balcony.discard(entry)
    pale_bays = {i + 1 for i in balcony} if plaza else set()

    fan_bays = {i for i in range(count)
                if i not in balcony | pale_bays and i != entry
                and (plaza or (i + variant) % (3 if count > 5 else 2) == 0)}
    base = .39
    for i in fan_bays:
        side = 1 if (variant + int(north_side)) % 2 == 0 else -1
        pipe = centers[i] + side * min(pitch * .39, 1.61)
        face.g.group("阳台栏杆与空调")
        face.box(pipe, (story * floors + .38) / 2, .083, story * floors - .38,
                 .026, .085, "#A39787")
        face.g.group("外立面与入口")

    for row, base_z, row_h in _rows(floors, story, 8):
        lower = base if row == 0 else base_z
        for i, u in enumerate(centers):
            cell = (x0 + i * pitch, x0 + (i + 1) * pitch, lower, base_z + row_h)
            glass = _GLAZING[(i // 2 + row // 2 + variant + int(north_side)) % 4]
            if i == entry and row == 0 and not north_side:
                # Block sill and lintel around the existing approach position.
                door_w = min(pitch * .62, 2.28)
                _area(face, cell[0], cell[1], lower, cell[3], wall)
                _entry(face, u, door_w, min(2.26, row_h - .88), canopy=1.31,
                       stone="#B7B2A6", portal=False)
            elif i in balcony and row > 0:
                width = min(pitch * (.86 if plaza else .79), 3.82 if paired else 2.92)
                _loggia(face, cell, u, base_z, row_h, width, wall, glass,
                        paired=paired, plaza=plaza)
                if plaza and base_z + row_h >= floors * story - .01:
                    face.box(u, base_z + row_h - .26, width + .17, .17,
                             -.018, .97, "#C4C4BB")
            elif i in pale_bays:
                # In the April 2026 square photo the white balconies abut gray
                # window stacks rather than a continuous white band between floors.
                band = min(pitch * .69, 2.45) / 2
                _area(face, cell[0], u-band, lower, cell[3], wall)
                _area(face, u+band, cell[1], lower, cell[3], wall)
                _window(face, (u-band, u+band, lower, cell[3]), u, base_z + 1.70,
                        band * 1.55, 1.66, "#BCBAB1", glass)
            else:
                stair = i == entry and (not north_side or paired)
                win_w = min(pitch * (.47 if stair else .43),
                            1.38 if plaza else 1.64 if paired else 1.45)
                win_h = 1.87 if stair else (1.72 if north_side else 1.66)
                z = base_z + (1.58 if stair else 1.63)
                _window(face, cell, u, z, win_w, win_h, wall, glass,
                        split=win_w > 1.12 and not stair)
                if i in fan_bays and row > 0 and pitch >= 3.20:
                    side = 1 if (variant + int(north_side)) % 2 == 0 else -1
                    _fan(face, u + side * min(pitch * .33, 1.34), base_z + .78)
    return centers[entry]


def _dorm_end(face, floors, wall, *, exposed):
    height = floors * 3.15
    l, r = -face.span / 2, face.span / 2
    if not exposed:
        _area(face, l, r, .39, height, wall)
        return
    # The lake photograph shows a single small shaft window line on the exposed end.
    u = -.12 * face.span
    for row, z0, h in _rows(floors, 3.15, 8):
        cell = (l, r, .39 if row == 0 else z0, z0 + h)
        _window(face, cell, u, z0 + 1.61, min(1.08, face.span * .17), 1.43,
                wall, _GLAZING[row % 4], split=False)
        if row > 0:
            face.box(u, z0 + .85, 1.19, .085, -.13, .31, _SLAB)
    face.box(u - .83, height / 2 + .12, .075, height - .52, .018, .074, "#A99D8F")


def _stair_flight(g, x, y0, y1, z, rise, width):
    """One folded stair on the open side, with real treads and a closed stringer."""
    step_count = 8
    direction = 1 if y1 > y0 else -1
    step = (y1 - y0) / step_count
    riser = rise / step_count
    left, right = x - width / 2, x + width / 2
    quads = []
    for i in range(step_count):
        a, b = y0 + i * step, y0 + (i + 1) * step
        low, high = z + i * riser, z + (i + 1) * riser
        bottom_a, bottom_b = low - .18, high - .18
        start = low if i else bottom_a
        quads.extend((
            ((left, a, start), (right, a, start), (right, a, high), (left, a, high)),
            ((left, a, high), (right, a, high), (right, b, high), (left, b, high)),
            ((left, a, bottom_a), (left, a, high), (left, b, high), (left, b, bottom_b)),
            ((right, a, bottom_a), (right, b, bottom_b), (right, b, high), (right, a, high)),
        ))
    quads.extend((
        ((left, y0, z-.18), (left, y1, z+rise-.18), (right, y1, z+rise-.18), (right, y0, z-.18)),
        ((left, y1, z+rise-.18), (left, y1, z+rise), (right, y1, z+rise), (right, y1, z+rise-.18)),
    ))
    vertices = [point for quad in quads for point in quad]
    faces = [tuple(range(i, i+4))[::direction] for i in range(0, len(vertices), 4)]
    g.mesh(vertices, faces, _STAIR)
    for rail_x in (left + .06, right - .06):
        g.beam((rail_x, y0, z + 1.09), (rail_x, y1, z + rise + 1.09), .030, _METAL, n=4)
        for t in (.16, .51, .85):
            y = y0 + (y1 - y0) * t
            rail_z = z + rise * t + 1.09
            g.box((rail_x, y, rail_z - .485), (.038, .038, .97), _METAL)


def _tall_stairs(g, x0, x1, d, floors):
    g.group("敬文园镂空楼梯间")
    story = 3.15
    width = x1 - x0
    x = (x0 + x1) / 2
    height = story * floors
    for px, pier in ((x0 + .25, .50), (x1 - .39, .78)):
        for py in (-d / 2 + .26, d / 2 - .26):
            g.box((px, py, (height + .39) / 2), (pier, .52, height - .39), _STONE)
    end = _Facade(g, -1, 0, -x0, d)
    for row, z0, h in _rows(floors, story, 8):
        deck = z0 + (.49 if row == 0 else .18)
        for py in (-d * .36, d * .36):
            g.box((x, py, deck - .10), (width - .12, d * .28 - .10, .20), _SLAB)
        mid = deck + h / 2
        if z0 + h < height - .01:
            g.box((x, d * .36, mid - .10), (width - .30, d * .28, .20), _SLAB)
            _stair_flight(g, x0 + width * .27, -d * .22, d * .22, deck, h / 2, width * .38)
            _stair_flight(g, x0 + width * .73, d * .22, -d * .22, mid, h / 2, width * .38)
        _guard(end, -d * .36, d * .26, deck, -.45, -.19, _METAL)
        if z0 + h < height - .01:
            _guard(end, d * .36, d * .26, mid, -.45, -.19, _METAL)
        # Story beams leave the exterior facing the pitch substantially open.
        g.box((x, -d / 2 + .25, z0 + h - .15), (width - .16, .33, .30), _STONE)
        g.box((x0 + .29, 0, z0 + h - .16), (.30, d - .91, .32), _STONE)


def _dorm_roof(g, w, d, h, wall, profile, core, v, stair_width):
    g.group("屋顶与设备")
    roof = ("#A7A197", "#B3AB9F", "#A8A79E", "#B0AAA0")[v]
    if profile == "court":
        roof = ("#777D7E", "#8D8E87", "#878983", "#92918A")[v]
    g.box((0, 0, h + .09), (w + .17, d + .17, .22), roof)
    deck = h + .20
    rim = .37 if profile == "lake" else .47
    ow, od = w + .15, d + .15
    for z, rise, thick, color in ((deck + rim / 2, rim, .20, wall),
                                  (deck + rim + .032, .064, .24, "#B1ABA0")):
        for sign in (-1, 1):
            y = sign * (od - thick) / 2
            shaft_color = _STONE if stair_width and color == wall else color
            g.box((stair_width / 2, y, z), (ow - stair_width, thick, rise), color)
            if stair_width:
                g.box(((stair_width - ow) / 2, y, z), (stair_width, thick, rise), shaft_color)
            g.box((sign * (ow - thick) / 2, 0, z), (thick, od - 2 * thick, rise),
                  shaft_color if sign < 0 else color)
    centers = (core,)
    if w >= 38:
        other_core = (-1 if core >= 0 else 1) * w * .25
        centers = (core, other_core)
    for i, u in enumerate(centers):
        length, depth = min(w * .15, 3.50), min(d * .30, 3.05)
        y = d * (-.16 if i == 0 else .16)
        rise = 1.35 if i == 0 else 1.03
        tone = "#A4988D" if profile == "lake" else "#B0A196"
        g.box((u, y, deck + rise / 2), (length, depth, rise), tone)
        g.box((u, y, deck + rise + .066), (length + .22, depth + .20, .132), roof)
        service = _Facade(g, 0, -1, depth / 2 - y, length)
        service.panel(u, deck + .66, min(.66, length * .37), 1.07 if i == 0 else .79,
                      .009, "#777F7C")

    vents = max(1, min(6, round(w / 8)))
    for i in range(vents):
        x = ((i + .5) / vents - .5) * w * .87
        y = d * (.28 if (i + v) % 2 == 0 else -.29)
        if any(abs(x - u) < 2.0 for u in centers):
            continue
        g.box((x, y, deck + .14), (.56, .53, .28), "#A8A79C")
        g.box((x, y, deck + .302), (.71, .65, .075), "#B9B4A8")
        vent = _Facade(g, 0, -1, .265 - y, .56)
        vent.panel(x, deck + .209, .41, .086, .009, "#747872")


def _dorm(g, w, d, floors, v):
    name = getattr(g, "prefix", "")
    north = _north_dorm(name)
    lake = name.startswith(("02栋", "03栋", "04栋", "05栋", "06栋", "09栋"))
    court = name.startswith(("13、14栋", "敬文园南楼"))
    plaza = name.startswith(("15栋", "16栋", "22栋", "23栋")) and w >= 35
    if plaza:
        profile, colors = "plaza", _PLAZA_BRICK
    elif court:
        profile, colors = "court", _COURT_BRICK
    elif lake:
        profile, colors = "lake", _BRICK
    else:
        profile, colors = "paired", _NORTH_BRICK if north else _BRICK
    wall = colors[v]

    # The two 30栋 wings share a name in plan.py. The eastern wing gives the
    # pitch-facing stair mass in the approximate site alignment.
    origin = getattr(g, "origin", (0, 0, 0))
    tall = (name.startswith("30栋") and w >= 35 and d >= 10
            and (origin[0] >= 117 or tuple(origin[:2]) == (0, 0)))
    x0 = -w / 2
    stair_width = min(5.4, w * .13) if tall else 0
    body_west = x0 + stair_width
    height = floors * 3.15
    g.group("主体与基座")
    g.box((0, 0, .195), (w, d, .39), _BASE)
    g.group("外立面与入口")
    front = _Facade(g, 0, -1, d / 2, w)
    rear = _Facade(g, 0, 1, d / 2, w)
    core = _dorm_long(front, body_west, w / 2, floors, wall, profile, False, v)
    _dorm_long(rear, body_west, w / 2, floors, wall, profile, True, v)
    _dorm_end(_Facade(g, -1, 0, -body_west, d), floors, wall, exposed=plaza)
    _dorm_end(_Facade(g, 1, 0, w / 2, d), floors, wall,
              exposed=lake and w >= 35 and not name.endswith("侧楼"))
    if tall:
        _tall_stairs(g, x0, body_west, d, floors)
    if name.startswith("30栋") or name.startswith("敬文园北楼横翼"):
        # The panorama shows a dark entrance canopy, a low brick annex and a
        # maker-centre style sign at the court-facing edge of the north block.
        g.group("敬文园北楼 · 深入口雨棚与 Maker Center 门厅")
        front_y = -d / 2 - .72
        canopy_w = min(w * .58, 25.0)
        g.box((0, front_y, 3.42), (canopy_w, 1.52, .18), "#28363A")
        g.box((0, front_y + .52, 3.29), (canopy_w + .18, .12, .12), "#A8B0AC")
        for u in (-canopy_w * .43, canopy_w * .43):
            g.box((u, front_y, 1.84), (.15, .15, 3.00), _STONE)
        g.box((0, front_y + .06, 4.18), (min(canopy_w * .58, 13.0), .08, .62), "#3F626A")
        # A light sign bar preserves the Maker Center identification at aerial
        # scale without creating a separate high-poly text mesh per wing.
        g.box((0, front_y - .055, 4.18), (min(canopy_w * .42, 9.4), .026, .11), _STONE)
        if name.startswith("敬文园北楼横翼"):
            annex_w = min(w * .72, 23.0)
            g.group("敬文园北楼 · 低层砖红附属体与钢棚")
            g.box((-w * .28, d / 2 + 1.16, 1.72), (annex_w, 2.26, 3.44), wall)
            g.box((-w * .28, d / 2 + 1.16, 3.56), (annex_w + .22, 2.42, .16), "#79817E")
            for u in (-w * .28 - annex_w * .34, -w * .28, -w * .28 + annex_w * .34):
                g.beam((u, d / 2 + .18, 3.63), (u, d / 2 + 2.1, 3.63), .042, "#566465", n=6)
    _dorm_roof(g, w, d, height, wall, profile, core, v, stair_width)


def _res_bays(w, d, sign, units, variant):
    """Facade segments of a wing, ordered west to east as (edges, depth, use)."""
    u0 = -w / 2
    step = min(d * .13, 1.7)
    unit = w / units
    for i in range(units):
        x0 = u0 + i * unit
        if sign < 0:
            order = ("room", "balcony", "service", "room")
            ratios = (.26, .31, .17, .26)
        else:
            order = ("room", "service", "room", "bay")
            ratios = (.27, .17, .29, .27)
        if (i + variant) % 2:
            order, ratios = order[::-1], ratios[::-1]
        for label, ratio in zip(order, ratios):
            offset = {"service": -.80, "room": -.34, "bay": .22, "balcony": .40}[label]
            x1 = x0 + ratio * unit
            yield x0, x1, d / 2 + offset * step, label
            x0 = x1


def _residence(g, w, d, floors, v):
    story = 3.04
    height = floors * story
    w0, d0 = w / 2, d / 2
    clay, pale, reveal, sill, roof = _RESIDENTIAL[v]
    units = max(1, min(4, round(w / 18)))
    faces = {s: list(_res_bays(w, d, s, units, v)) for s in (-1, 1)}
    outline = []
    for s in (-1, 1):
        sequence = faces[s] if s < 0 else reversed(faces[s])
        for l, r, distance, _ in sequence:
            points = ((l, s * distance), (r, s * distance))
            for point in (points if s < 0 else reversed(points)):
                if not outline or abs(outline[-1][0] - point[0]) + abs(outline[-1][1] - point[1]) > 1e-6:
                    outline.append(point)

    g.group("主体与基座")
    g.poly(outline, 0, .48, "#8B877F")
    g.group("外立面与入口")
    for s, segments in faces.items():
        for i, (l, r, distance, typ) in enumerate(segments):
            face = _Facade(g, 0, s, distance, r - l)
            u = (l + r) / 2
            width = r - l
            field = clay if typ == "room" else reveal if typ == "service" else pale
            _area(face, l, r, .48, height, field)
            if i + 1 < len(segments):
                next_distance = segments[i + 1][2]
                if abs(distance - next_distance) > 1e-6:
                    ret = _Facade(g, 1 if distance > next_distance else -1, 0,
                                  r if distance > next_distance else -r, d0)
                    yl, yr = sorted((s * distance, s * next_distance))
                    _area(ret, yl, yr, .48, height, reveal)
            for row, z0, h in _rows(floors, story, 17):
                if row == 0 and typ == "service" and s < 0:
                    _entry(face, u, min(width * .71, 2.22), 2.19, canopy=1.02,
                           stone=pale, portal=False)
                    continue
                glass = _GLAZING[(i + row // 3 + v) % 4]
                if typ in ("balcony", "bay"):
                    # Continuous vertical loggia stack, with dark glazing and subdued local fascia.
                    face.window(u, z0 + 1.78, min(width * .82, 3.73), 1.92, glass,
                                split=True, frame=pale)
                    face.box(u, z0 + .78, min(width * .86, 3.84), .38, -.01, .17, sill)
                else:
                    face.window(u, z0 + 1.68, min(width * .65, 2.30),
                                1.54 if typ == "room" else 1.44, glass,
                                split=typ == "room", frame=pale)
    for side, i in ((-1, 0), (1, -1)):
        a, b = faces[-1][i][2], faces[1][i][2]
        face = _Facade(g, side, 0, w0, a + b)
        _area(face, -a, b, .48, height, clay)
        for row, z0, h in _rows(floors, story, 17):
            for u in (-a * .43, b * .43):
                face.window(u, z0 + 1.68, min(1.46, d * .22), 1.47,
                            _GLAZING[(row // 3 + v + side) % 4], split=False, frame=pale)

    g.group("屋顶与设备")
    g.poly(outline, height, height + .22, roof)
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        span = abs(x1 - x0) + abs(y1 - y0)
        if span < 1e-6:
            continue
        size = (span + .01, .15, .42) if abs(x1 - x0) > 1e-6 else (.15, span + .01, .42)
        g.box(((x0 + x1) / 2, (y0 + y1) / 2, height + .421), size, pale)
    for u0, u1, _, typ in faces[-1]:
        if typ != "service":
            continue
        u = (u0 + u1) / 2
        width = min(u1 - u0, 3.50)
        depth = min(d * .41, 3.80)
        g.box((u, -.11*d, height + .91), (width, depth, 1.41), pale)
        g.box((u, -.11*d, height + 1.67), (width + .19, depth + .18, .14), clay)


def build(g, kind, w, d, f, v=0):
    """Build a static, centered dormitory or residence using the existing G API."""
    if kind not in ("dorm", "residence"):
        raise ValueError(f"unknown housing kind: {kind}")
    if not (isfinite(w) and isfinite(d) and w >= 6 and d >= 5):
        raise ValueError("housing dimensions must be finite, with w >= 6 m and d >= 5 m")
    if not isinstance(f, int) or isinstance(f, bool) or f < 1:
        raise ValueError("floors must be a positive integer")
    if not isinstance(v, int) or not 0 <= v <= 3:
        raise ValueError("variant must be an integer between 0 and 3")
    if kind == "dorm":
        _dorm(g, w, d, f, v)
    else:
        _residence(g, w, d, f, v)
