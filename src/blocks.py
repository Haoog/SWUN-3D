"""Procedural campus buildings in metres, with their main entrances facing south.

Parametric approximations are used across all building kinds (including exact
prefix-dispatched profiles for the arts wing and theater, and explicit ``gym``
dispatch for large-span sports halls) without external UV or image assets.
"""

from math import isfinite, pi, sin


_STONE = "#DFDAD0"
_LIGHT_STONE = "#E8E4DA"
_WARM_STONE = "#D4CEC2"
_CONCRETE = "#8E9396"
_ROOF_DECK = "#8A8F92"
_PARAPET = "#B8B9B3"
_BASE = "#8C8B84"
_FRAME = "#363E44"
_GLASS = ("#3F5A6B", "#4A6678", "#557283", "#446072")
_BRICK = ("#B15645", "#A75040", "#B95E4C", "#9F4B3D")
_ARTS_BRICK = ("#B45A4A", "#AC5344", "#BA6251", "#A44E40")
_DORM_BRICK = ("#B87268", "#B06A60", "#BF7A70", "#AA655C")
_DORM_CREAM = "#E3DCC8"
_RESIDENTIAL = ("#ACA79C", "#A4A299", "#B2ACA0", "#A7A59A")
_SASH = "#687477"
_FLIGHT_GLASS = ("#64818F", "#75929F", "#6B8998", "#567280")
_TEACHING_CLAY = ("#AC695F", "#B06F61", "#AE695E", "#A66459")
_NORTH_DORM_BRICK = ("#AC746D", "#A66D66", "#B27C72", "#A76F68")
_NORTH_RESIDENTIAL = ("#B5B1A9", "#B0B0AA", "#BAB5AC", "#B0AFAA")

# Deck, secondary field, joint, edge, coping and stair core. Broad tonal
# differences follow the overhead reference; layout and thickness are estimated.
_MINGDE_ROOF = ("#ACA99D", "#A09E93", "#96948A", "#A9A399", "#C6C0B3", "#BCB0A6")
_HUIZHI_ROOF = ("#777673", "#85817B", "#6D6C68", "#9D9185", "#BDB4A6", "#B9AEA1")
_NORTH_ACADEMIC_ROOF = ("#BDB9AB", "#B1ADA0", "#A7A498", "#AFA89B", "#CFC8B9", "#C1B7A9")
_DORM_ROOFS = (
    ("#BBB6AA", "#AEA99E", "#A59F94", "#AB9C90", "#C6BCAE", "#AF8879"),
    ("#A29D94", "#ADA79B", "#96928A", "#A7988E", "#C4B9AC", "#B18C80"),
)
_RESIDENCE_ROOF = ("#ABAAA3", "#B8B4AA", "#9E9D95", "#A6A59E", "#C9C6BD", "#BBB7AF")


class _Facade:
    """Horizontal distance u runs along X on north/south faces and Y on the ends."""

    def __init__(self, g, nx, ny, distance, span):
        self.g = g
        self.nx = nx
        self.ny = ny
        self.distance = distance
        self.span = span

    def point(self, u, z, offset):
        surface = self.distance + offset
        return (self.nx * surface + abs(self.ny) * u,
                self.ny * surface + abs(self.nx) * u, z)

    def box(self, u, z, width, height, offset, depth, color):
        """Offset locates the inner face, measured outward from the masonry."""
        size = (width, depth, height) if self.ny else (depth, width, height)
        self.g.box(self.point(u, z, offset + depth / 2), size, color)

    def panel(self, u, z, width, height, offset, color):
        """Outward-facing finish applied to the wall or to a projecting part."""
        l, r = u - width / 2, u + width / 2
        b, t = z - height / 2, z + height / 2
        vertices = [self.point(l, b, offset), self.point(r, b, offset),
                    self.point(r, t, offset), self.point(l, t, offset)]
        face = (3, 2, 1, 0) if self.ny > 0 or self.nx < 0 else (0, 1, 2, 3)
        self.g.mesh(vertices, [face], color)

    def window(self, u, z, width, height, glass, *, offset=0, split=False,
               frame=_FRAME):
        self.panel(u, z, width, height, offset + 0.014, frame)
        edge = min(0.08, width * 0.09, height * 0.10)
        pane_w, pane_h = width - 2 * edge, height - 2 * edge
        if split:
            pane_w = (pane_w - edge * 0.65) / 2
            shift = (pane_w + edge * 0.65) / 2
            self.panel(u - shift, z, pane_w, pane_h, offset + 0.028, glass)
            self.panel(u + shift, z, pane_w, pane_h, offset + 0.028, glass)
        else:
            self.panel(u, z, pane_w, pane_h, offset + 0.028, glass)

    def reveal_window(self, u, z, width, height, glass, masonry, *,
                      offset=0, projection=0.17, split=False, sill=_SASH):
        """Two rings of four quads lead from the wall to a recessed sash."""
        margin = min(0.13, width * 0.10, height * 0.10)
        sash = min(0.066, width * 0.08, height * 0.09)
        seat = offset + 0.014
        vertices = [
            self.point(u + i * (width / 2 + inset), z + j * (height / 2 + inset), depth)
            for inset, depth in ((margin, offset - 0.017), (0, offset + projection),
                                 (-sash, seat))
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        wind = -1 if self.ny > 0 or self.nx < 0 else 1
        sides = []
        for start in (0, 4):
            for i in range(4):
                a, b = start + i, start + (i + 1) % 4
                sides.append((a, b, b + 4, a + 4)[::wind])
        self.g.mesh(vertices[:8], sides[:4], masonry)
        self.g.mesh(vertices[4:], [tuple(i - 4 for i in side) for side in sides[5:]], _SASH)
        self.g.mesh([vertices[i] for i in (4, 5, 9, 8)], [(0, 1, 2, 3)[::wind]], sill)
        pane_w, pane_h = width - 2 * sash, height - 2 * sash
        if split:
            pane_w = (pane_w - sash) / 2
            shift = (pane_w + sash) / 2
            self.panel(u - shift, z, pane_w, pane_h, seat, glass)
            self.panel(u, z, sash, pane_h, seat, _SASH)
            self.panel(u + shift, z, pane_w, pane_h, seat, glass)
        else:
            self.panel(u, z, pane_w, pane_h, seat, glass)


def _facades(g, w, d):
    return (_Facade(g, 0, -1, d / 2, w), _Facade(g, 0, 1, d / 2, w),
            _Facade(g, -1, 0, w / 2, d), _Facade(g, 1, 0, w / 2, d))


def _bays(span, spacing, maximum, margin):
    usable = span - 2 * min(margin, span * 0.16)
    count = max(2, min(maximum, round(usable / spacing)))
    pitch = usable / count
    return [(i - (count - 1) / 2) * pitch for i in range(count)], pitch


def _rows(floors, story, limit):
    """Merge window courses at exceptional heights to keep scene complexity bounded."""
    step = (floors + limit - 1) // limit
    for bottom in range(0, floors, step):
        yield bottom, bottom * story, min(step, floors - bottom) * story


def _body(g, w, d, height, wall, base=0.38):
    g.group("主体与基座")
    g.box((0, 0, base / 2), (w + 0.12, d + 0.12, base), _BASE)
    g.box((0, 0, (base + height) / 2), (w, d, height - base), wall)
    g.group("外立面与入口")


def _entry(south, u, width, door_h, *, canopy=1.50, stone=_STONE, portal=True):
    # Threshold steps embedded into body/plinth and into each other.
    south.box(u, 0.085, width + 0.70, 0.17, -0.02, 1.72, _BASE)
    south.box(u, 0.215, width + 0.52, 0.13, -0.02, 1.25, _PARAPET)
    if portal:
        # Anchored jambs & lintel framing the recessed door on the wall plane.
        jamb_top = 0.27 + door_h + 0.24
        jamb_h = jamb_top - 0.25
        jamb_z = (0.25 + jamb_top) / 2
        for sign in (-1, 1):
            south.box(u + sign * (width / 2 + 0.11), jamb_z, 0.22, jamb_h,
                      -0.02, 0.20, stone)
        south.box(u, 0.27 + door_h + 0.11, width + 0.44, 0.26, -0.02, 0.20, stone)
    south.window(u, 0.27 + door_h / 2, width, door_h, _GLASS[1],
                 offset=0.0, split=True)
    south.box(u, door_h + 0.54, width + 0.86, 0.24, -0.02, canopy, stone)


def _flat_roof(g, w, d, height, variant, *, rim=0.42, tone=_PARAPET, family=0):
    g.group("屋顶与设备")
    outer_w, outer_d = w + 0.48, d + 0.48
    deck_top = height + 0.24
    g.box((0, 0, height + 0.105), (outer_w, outer_d, 0.27), _ROOF_DECK)
    wall_t = 0.22
    for s in (-1, 1):
        g.box((0, s * (outer_d - wall_t) / 2, deck_top + rim / 2 - 0.01),
              (outer_w, wall_t, rim + 0.02), tone)
        g.box((s * (outer_w - wall_t) / 2, 0, deck_top + rim / 2 - 0.01),
              (wall_t, outer_d - 2 * wall_t, rim + 0.02), tone)

    style = (variant + family) % 4
    sx = -1 if variant % 2 == 0 else 1
    sy = 1 if variant < 2 else -1
    if w < 10 or d < 8:
        # Compact roof hatch only on narrow/small footprints.
        g.box((0, 0, deck_top + 0.44), (min(w * 0.34, 2.2), min(d * 0.34, 2.0), 0.92), tone)
        return

    hut_w, hut_d = min(w * 0.16, 4.8), min(d * 0.28, 3.8)
    hx, hy = sx * min(w * 0.22, w / 2 - hut_w / 2 - 0.8), sy * min(d * 0.17, d / 2 - hut_d / 2 - 0.8)
    if style == 0:
        # Stair core + screened louver bank.
        g.box((hx, hy, deck_top + 0.77), (hut_w, hut_d, 1.58), tone)
        g.box((hx, hy, deck_top + 1.63), (hut_w + 0.22, hut_d + 0.20, 0.16), _CONCRETE)
        scr_w, scr_d = min(w * 0.22, 5.4), min(d * 0.22, 2.4)
        g.box((-hx * 0.7, -hy * 0.5, deck_top + 0.47), (scr_w, scr_d, 0.98), "#9EA3A5")
    elif style == 1:
        # Twin low service penthouses.
        for sign in (-1, 1):
            px = sign * min(w * 0.20, w / 2 - hut_w / 2 - 0.8)
            g.box((px, hy * 0.6, deck_top + 0.67), (hut_w * 0.85, hut_d * 0.85, 1.38), tone)
            g.box((px, hy * 0.6, deck_top + 1.42), (hut_w * 0.85 + 0.18, hut_d * 0.85 + 0.18, 0.14), _CONCRETE)
    elif style == 2:
        # Central/offset stair core + compact water tank.
        g.box((hx * 0.5, hy, deck_top + 0.79), (hut_w, hut_d, 1.62), tone)
        g.box((hx * 0.5, hy, deck_top + 1.67), (hut_w + 0.20, hut_d + 0.20, 0.16), _CONCRETE)
        tank_r = min(d * 0.065, 0.68)
        g.cyl((-hx * 0.8, -hy * 0.6, deck_top + 0.47), tank_r, 0.98, "#B3B9BC", n=12)
    else:
        # Quiet roof with a single low stair/access core.
        g.box((hx, 0, deck_top + 0.64), (hut_w * 0.92, hut_d * 0.92, 1.32), tone)
        g.box((hx, 0, deck_top + 1.3625), (hut_w * 0.92 + 0.18, hut_d * 0.92 + 0.18, 0.155), _CONCRETE)


def _roof_rectangle(w, d, z):
    return [(sx * w / 2, sy * d / 2, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _roof_paving(g, w, d, z, deck, strip, joint):
    # Coplanar, non-overlapping fields. A few construction joints read from the
    # air while the main surface stays quiet at campus scale.
    count = max(2, min(6, round(w / 10)))
    cuts = [-w / 2]
    for i in range(1, count):
        x = (i / count - 0.5) * w
        cuts.extend((x - 0.045, x + 0.045))
    cuts.append(w / 2)
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        for low, high, color in ((-d / 2, d * 0.22, deck),
                                 (d * 0.22, d * 0.22 + 0.09, joint),
                                 (d * 0.22 + 0.09, d / 2, strip)):
            g.mesh([(a, low, z), (b, low, z), (b, high, z), (a, high, z)],
                   [(0, 1, 2, 3)], joint if i % 2 else color)


def _roof_stair(g, x, y, w, d, deck, rise, wall, cap):
    lintel = deck + rise - 0.12
    g.box((x, y, (deck - 0.025 + lintel) / 2), (w, d, lintel - deck + 0.025), wall)
    g.box((x, y, lintel + 0.055), (w + 0.19, d + 0.16, 0.13), cap)
    access = _Facade(g, 0, -1, d / 2 - y, w)
    door_h = (rise - 0.14) * 0.80
    access.box(x + w * 0.18, deck + 0.035 + door_h / 2, min(w * 0.34, 0.82),
               door_h, -0.012, 0.033, "#777C79")


def _detailed_flat_roof(g, w, d, height, variant, *, rim, family, palette, stairs):
    """Flat roof with one continuous parapet section and low access volumes."""
    g.group("屋顶与设备")
    deck, strip, joint, edge, cap, wall = palette
    ow, od = w + 0.48, d + 0.48
    deck_z = height + 0.24
    rim_z = deck_z + rim
    # Step the coping in section while retaining the original roof's outer edge.
    profile = ((0, height - 0.03, edge), (0, deck_z, edge),
               (0.034, deck_z, edge), (0.034, rim_z - 0.10, cap),
               (0, rim_z - 0.10, cap), (0, rim_z, cap),
               (0.265, rim_z, cap), (0.265, rim_z - 0.10, cap),
               (0.22, rim_z - 0.10, edge), (0.22, deck_z, None))
    g.mesh(_roof_rectangle(ow, od, profile[0][1]), [(3, 2, 1, 0)], edge)
    for (a, z0, color), (b, z1, _) in zip(profile, profile[1:]):
        rings = _roof_rectangle(ow - 2 * a, od - 2 * a, z0)
        rings += _roof_rectangle(ow - 2 * b, od - 2 * b, z1)
        g.mesh(rings, [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)], color)
    _roof_paving(g, ow - 0.44, od - 0.44, deck_z, deck, strip, joint)

    # Keep each profile's highest point at the level of the former service core.
    rise = (1.71, 1.49, 1.75, 1.44)[(variant + family) % 4]
    direction = -1 if variant % 2 == 0 else 1
    for i in range(stairs):
        x = direction * w * (0.21 - i * 0.53 / max(stairs - 1, 1))
        y = d * (0.19 if i % 2 == 0 else -0.07)
        stair_w = min(w * 0.16, 4.8) * (1 if i == 0 else 0.78)
        stair_d = min(d * 0.28, 3.8) * (1 if i == 0 else 0.75)
        _roof_stair(g, x, y, stair_w, stair_d, deck_z,
                    rise if i == 0 else rise * 0.68, wall, cap)


def _north_dorm(prefix):
    number = prefix[:2]
    return ((len(number) == 2 and number.isascii() and number.isdecimal()
             and 15 <= int(number) <= 30 and prefix[2:3] == "栋")
            or prefix == "敬文园北楼横翼")


def _dorm(g, w, d, floors, variant):
    """Dormitories with cream horizontal balcony bands on muted red frames and blank ends."""
    story = 3.15
    height = story * floors
    prefix = getattr(g, "prefix", "")
    north = w >= 10 and d >= 8 and _north_dorm(prefix)
    brick = (_NORTH_DORM_BRICK if north else _DORM_BRICK)[variant]
    glasses = _FLIGHT_GLASS if north else _GLASS
    _body(g, w, d, height, brick, 0.40)
    front, back, west, east = _facades(g, w, d)

    # Front (south): continuous recessed balcony groups + sheltered central/offset entry bay.
    bays, pitch = _bays(front.span, 4.9, 10, 1.35)
    door_idx = len(bays) // 2 - variant % 2
    door = bays[door_idx]

    # Group non-entry bays into 1-2 continuous horizontal balcony bands on each side of the core.
    left_bays = [u for i, u in enumerate(bays) if i < door_idx]
    right_bays = [u for i, u in enumerate(bays) if i > door_idx]
    groups = [grp for grp in (left_bays, right_bays) if grp]

    # End corner pilasters and stair-core frame on front.
    for u in (bays[0] - pitch * 0.54, bays[-1] + pitch * 0.54):
        front.box(u, height / 2, 0.34, height - 0.32, -0.02, 0.18, _WARM_STONE)
    if floors > 1:
        front.box(door, (story + height) / 2, min(pitch * 0.86, 3.8),
                  height - story, -0.015, 0.16, _DORM_CREAM)

    for row, z0, row_h in _rows(floors, story, 8):
        glass = glasses[(row + variant) % len(glasses)]
        # Stair-core upper windows above entry.
        if row > 0:
            front.window(door, z0 + row_h * 0.54, min(pitch * 0.50, 2.2),
                         min(row_h * 0.62, 1.95), glass, offset=0.145, split=north,
                         frame=_SASH if north else _FRAME)
        for grp in groups:
            g_center = (grp[0] + grp[-1]) / 2
            g_span = (grp[-1] - grp[0]) + pitch * 0.82
            if row == 0:
                for u in grp:
                    front.window(u, z0 + row_h * 0.54, pitch * 0.58,
                                 min(row_h * 0.54, 1.65), glass, split=True)
            else:
                # Continuous recessed loggia glazing + projecting cream horizontal balcony band.
                for u in grp:
                    front.window(u, z0 + 1.44, pitch * 0.72, 2.08, glass,
                                 split=north, frame=_SASH if north else _FRAME)
                # Cream slab & continuous parapet band across the group.
                front.box(g_center, z0 + 0.22, g_span, 0.20, -0.015, 0.96, _DORM_CREAM)
                front.box(g_center, z0 + 0.64, g_span - 0.06, 0.64, 0.82, 0.13, _DORM_CREAM)
                front.panel(g_center, z0 + 0.89, g_span - 0.10, 0.07, 0.952, "#9A918B")
                # Stacked party walls break the long loggia into pairs of bays.
                divisions = [grp[0] - pitch * 0.41, grp[-1] + pitch * 0.41]
                if north:
                    divisions.extend(grp[i] - pitch / 2 for i in range(2, len(grp), 2))
                for div_u in divisions:
                    front.box(div_u, z0 + 1.55, 0.28, row_h - 0.12, -0.02, 0.90, brick)
    _entry(front, door, min(pitch * 0.65, 3.0), 2.35, stone=_WARM_STONE)

    # Back (north): distinct rear cadence with smaller corridor windows + vertical stair shaft.
    b_bays, b_pitch = _bays(back.span, 4.9, 10, 1.35)
    shaft = b_bays[len(b_bays) // 2 + (1 if variant % 2 == 0 and len(b_bays) > 2 else 0)]
    shaft_face = 0.15 if north else 0.10
    back.box(shaft, height / 2 + 0.05, b_pitch * 0.66, height - 0.30,
             -0.02, shaft_face + 0.02, _DORM_CREAM)
    for row, z0, row_h in _rows(floors, story, 8):
        for i, u in enumerate(b_bays):
            glass = glasses[(i + row + variant + 1) % len(glasses)]
            if north and u == shaft:
                back.reveal_window(u, z0 + row_h * 0.58, b_pitch * 0.34,
                                   min(row_h * 0.64, 2.05), glass, _DORM_CREAM,
                                   offset=shaft_face, projection=0.078, sill=_WARM_STONE)
            elif north:
                back.reveal_window(u, z0 + row_h * 0.56, b_pitch * 0.52,
                                   min(row_h * 0.46, 1.38), glass, brick,
                                   projection=0.12, split=True, sill="#A8A398")
            elif u == shaft:
                back.window(u, z0 + row_h * 0.58, b_pitch * 0.34,
                            min(row_h * 0.64, 2.05), glass, offset=shaft_face, split=False)
            else:
                back.window(u, z0 + row_h * 0.56, b_pitch * 0.52,
                            min(row_h * 0.46, 1.38), glass, split=False)

    # Short ends (west/east): predominantly blank masonry ends with subtle plinth/corner reveal.
    for end_face in (west, east):
        for sign in (-1, 1):
            end_face.box(sign * (end_face.span / 2 - 0.32), height / 2,
                         0.28, height - 0.35, -0.015, 0.10, _WARM_STONE)
        if end_face.span > 14.5:
            # Tall wing ends get a single restrained corridor slit.
            for row, z0, row_h in _rows(floors, story, 8):
                if row > 0:
                    end_face.window(0, z0 + row_h * 0.56, 1.25, min(row_h * 0.50, 1.55),
                                    _GLASS[(row + variant) % len(_GLASS)], split=False)

    if north:
        roof_index = int(prefix[:2]) % 5 == 1 if prefix[2:3] == "栋" else False
        _detailed_flat_roof(g, w, d, height, variant, rim=0.45, family=1,
                            palette=_DORM_ROOFS[roof_index], stairs=2 if w >= 40 else 1)
    else:
        _flat_roof(g, w, d, height, variant, rim=0.45, tone=_PARAPET, family=1)


def _academic_group(prefix, variant):
    """Map building prefix to coherent campus wing profile (0=south, 1=north, 2=arch)."""
    if prefix.startswith("建筑学院"):
        return 2
    if any(prefix.startswith(name) for name in ("明德楼", "慧智楼", "校医院")):
        return 0
    if any(prefix.startswith(name) for name in ("博学楼", "博闻楼", "博才楼", "博识楼")):
        return 1
    return variant % 2


_ARTS_NAMES = {"琴韵楼": 0, "心韵楼": 1, "神韵楼": 2, "舞韵楼": 3}


def _academic_arts(g, w, d, floors, arts_idx):
    """Arts wing buildings: campus brick/neutral base with restrained studio & entry cues."""
    story = 3.9
    height = story * floors
    brick = _ARTS_BRICK[arts_idx]
    _body(g, w, d, height, brick, 0.44)

    for face_id, face in enumerate(_facades(g, w, d)):
        long_wall = face_id < 2
        bays, pitch = _bays(face.span, 4.6, 11 if long_wall else 4, 1.45)
        entry_u = bays[len(bays) // 2 - arts_idx % 2]
        # Ground-floor neutral stone plinth band (multi-story only) + subtle top cornice.
        if floors >= 2:
            face.box(0, story * 0.96, face.span - 0.30, 0.20, -0.01, 0.14, _WARM_STONE)
        face.box(0, height - 0.18, face.span - 0.26, 0.24, -0.01, 0.18, _PARAPET)

        for row, z0, row_h in _rows(floors, story, 8):
            for i, u in enumerate(bays):
                if face_id == 0 and row == 0 and abs(u - entry_u) < pitch * 0.25:
                    continue
                if not long_wall and i in (0, len(bays) - 1) and len(bays) >= 3:
                    continue
                glass = _GLASS[(i + row + arts_idx + face_id) % len(_GLASS)]
                # Studio bays on upper floors get slightly taller/wider paired glazing.
                is_studio = long_wall and row >= 1 and (i + arts_idx) % 3 == 1
                win_w = pitch * (0.64 if is_studio else 0.48)
                win_h = min(row_h * (0.74 if is_studio else 0.62), 2.85 if is_studio else 2.35)
                face.window(u, z0 + min(row_h * 0.54, 2.25), win_w, win_h,
                            glass, split=is_studio)

        if face_id == 0:
            # Restrained sheltered studio entrance with exposed glazed doors.
            _entry(face, entry_u, min(pitch * 0.72, 3.9), 2.75,
                   canopy=1.77, stone=_WARM_STONE, portal=True)

    _flat_roof(g, w, d, height, arts_idx, rim=0.56, tone=_PARAPET, family=2)


def _hospital(g, w, d, floors, variant):
    """Red-and-white clinic profile with a visible stair and glazed entrance."""
    story = 3.55
    height = story * floors
    brick = _BRICK[(variant + 1) % len(_BRICK)]
    _body(g, w, d, height, brick, 0.42)
    for face_id, face in enumerate(_facades(g, w, d)):
        bays, pitch = _bays(face.span, 4.6, 9 if face_id < 2 else 4, 1.30)
        entry = bays[len(bays) // 2]
        for row, z0, row_h in _rows(floors, story, 6):
            for i, u in enumerate(bays):
                if face_id == 0 and row == 0 and abs(u - entry) < pitch * .28:
                    continue
                glass = _FLIGHT_GLASS[(i + row + face_id) % len(_FLIGHT_GLASS)]
                face.window(u, z0 + row_h * .55, pitch * .52,
                            min(row_h * .60, 2.10), glass, split=True)
        face.box(0, .83, face.span - .36, .28, -.02, 1.0, _LIGHT_STONE)
        face.box(0, height - .44, face.span - .28, .26, -.02, .32, _WARM_STONE)
        if face_id == 0:
            _entry(face, entry, min(pitch * .78, 4.0), 2.72,
                   canopy=1.52, stone=_LIGHT_STONE, portal=True)
        if face_id == 2:
            face.box(0, height * .53, .34, height * .66, -.04, .16, _LIGHT_STONE)
    g.group("校医院 · 外置白色楼梯与红白入口")
    x = -w / 2 + min(5.0, w * .14)
    g.box((x, d / 2 + .38, height * .50), (4.35, .38, height * .78), _LIGHT_STONE)
    for level in range(max(2, floors - 1)):
        z = .42 + level * story
        g.box((x, d / 2 + .72, z), (4.75, 1.45, .13), _LIGHT_STONE)
        g.beam((x - 1.86, d / 2 + .38, z + .11),
               (x - 1.86, d / 2 + 1.05, z + story - .16), .045, _FRAME, n=6)
        g.beam((x + 1.86, d / 2 + .38, z + .11),
               (x + 1.86, d / 2 + 1.05, z + story - .16), .045, _FRAME, n=6)
    g.box((x, d / 2 + .94, height + .12), (5.0, 1.85, .16), _LIGHT_STONE)
    _flat_roof(g, w, d, height, variant, rim=.56, tone=_PARAPET, family=0)


def _academic(g, w, d, floors, variant):
    prefix = getattr(g, "prefix", "")
    if prefix in _ARTS_NAMES:
        _academic_arts(g, w, d, floors, _ARTS_NAMES[prefix])
        return
    if prefix.startswith("校医院"):
        _hospital(g, w, d, floors, variant)
        return

    story = 3.9
    height = story * floors
    group_id = _academic_group(prefix, variant)
    is_mingde = prefix.startswith("明德楼")
    is_huizhi = prefix.startswith("慧智楼")
    detailed = (w >= 40 and d >= 14 and "连廊" not in prefix
                and prefix.startswith(("明德楼", "慧智楼", "博学楼", "博闻楼", "博才楼", "博识楼")))
    style_var = 0 if is_mingde else (1 if is_huizhi else variant)
    if detailed:
        brick = _TEACHING_CLAY[group_id * 2 + style_var % 2]
    elif group_id == 2:
        brick = _ARTS_BRICK[variant % len(_ARTS_BRICK)]
    else:
        brick = _BRICK[group_id * 2 + (style_var % 2)]
    _body(g, w, d, height, brick, 0.42)

    for face_id, face in enumerate(_facades(g, w, d)):
        long_wall = face_id < 2
        bays, pitch = _bays(face.span, 4.3, 12 if long_wall else 4, 1.55)
        entry_u = bays[len(bays) // 2 - style_var % 2]
        core_idx = len(bays) // 2

        # Ground-floor transition and roof cornice.
        if floors >= 2:
            face.box(0, story - 0.08, face.span - 0.34, 0.16, -0.01, 0.14, _WARM_STONE)
        face.box(0, height - 0.16, face.span - 0.30, 0.22, -0.01, 0.16, _PARAPET)

        has_core = long_wall and len(bays) >= 5
        if has_core:
            core_u = bays[core_idx]
            core_col = _WARM_STONE if (group_id != 0 or is_huizhi) else "#9A4A3C"
            core_bot = story if (face_id == 0 and style_var % 2 == 0) else 0.275
            core_top = height - 0.075
            if core_top > core_bot:
                face.box(core_u, (core_bot + core_top) / 2, pitch * 1.18,
                         core_top - core_bot, -0.015, 0.16, core_col)

        if detailed and long_wall and floors >= 2:
            # The shallow masonry piers carry the rhythm through the spandrels.
            # End fields and the central stair face keep their own wall planes.
            for i in range(2, len(bays) - 1, 2 if group_id else 3):
                if has_core and i in (core_idx, core_idx + 1):
                    continue
                low, high = story + 0.02, height - 0.28
                face.box(bays[i] - pitch / 2, (low + high) / 2, 0.31, high - low,
                         -0.025, 0.245, brick)

        glasses = _FLIGHT_GLASS if detailed else _GLASS
        for row, z0, row_h in _rows(floors, story, 8):
            for i, u in enumerate(bays):
                if face_id == 0 and row == 0 and abs(u - entry_u) < pitch * 0.25:
                    continue
                # Break building-wide uniform windows at blank brick ends.
                if long_wall and len(bays) >= 6 and i in (0, len(bays) - 1) and (style_var + i) % 2 == 0:
                    continue
                if not long_wall and len(bays) >= 3 and i in (0, len(bays) - 1):
                    continue

                glass = glasses[(i + row // 2 + group_id + face_id) % len(glasses)]
                is_core = has_core and i == core_idx
                cz = z0 + min(row_h * 0.53, 2.22)
                if is_core:
                    cz = z0 + row_h * 0.54
                    width, wh, paired = pitch * 0.72, min(row_h * 0.76, 2.90), True
                elif group_id == 0 and not is_huizhi:
                    width, wh, paired = pitch * 0.44, min(row_h * 0.66, 2.55), False
                elif is_huizhi:
                    paired = i % 2 == 0
                    width, wh = pitch * (0.56 if paired else 0.44), min(row_h * 0.66, 2.55)
                else:
                    paired = (i + row) % 3 == 0 if group_id == 1 else (i + row) % 2 == 0
                    width, wh = pitch * (0.58 if paired else 0.46), min(row_h * 0.68, 2.62)
                offset = 0.145 if is_core else 0
                if detailed:
                    face.reveal_window(u, cz, width, wh, glass, core_col if is_core else brick,
                                       offset=offset, projection=0.073 if is_core else 0.17,
                                       split=paired or width >= 1.65,
                                       sill="#AFA296" if is_core else "#A18E82")
                else:
                    face.window(u, cz, width, wh, glass, offset=offset, split=paired)

        if face_id == 0:
            _entry(face, entry_u, min(pitch * 0.68, 4.0), 2.75, canopy=1.78, stone=_WARM_STONE)

    if detailed:
        palette = _MINGDE_ROOF if is_mingde else _HUIZHI_ROOF if is_huizhi else _NORTH_ACADEMIC_ROOF
        _detailed_flat_roof(g, w, d, height, style_var, rim=0.58, family=group_id,
                            palette=palette, stairs=3 if is_mingde or w >= 72 else 2)
    else:
        _flat_roof(g, w, d, height, style_var, rim=0.58, tone=_PARAPET, family=group_id)


def _canteen(g, w, d, floors, variant):
    story = 4.32
    height = story * floors
    _body(g, w, d, height, _STONE, 0.30)
    for face_id, face in enumerate(_facades(g, w, d)):
        bays, pitch = _bays(face.span, 5.5, 10 if face_id < 2 else 4, 1.16)
        entry_u = bays[len(bays) // 2 - variant % 2]
        back = face_id == 1
        for row, z0, row_h in _rows(floors, story, 6):
            band_z = z0 + min(row_h * 0.80, 3.54)
            face.box(0, band_z, face.span - 0.31, 0.56, -0.015, 0.24, _BRICK[variant % 2])
            for i, u in enumerate(bays):
                if face_id == 0 and row == 0 and u == entry_u:
                    continue
                glass = _GLASS[(variant + i // 2 + row + face_id) % 4]
                width, wh, cz = pitch * 0.86, 2.35, z0 + 1.93
                if back and row == 0:
                    width, wh, cz = pitch * 0.58, 0.78, z0 + 2.60
                face.window(u, cz, width, wh, glass, split=True)
        if face_id == 0:
            width = min(w * 0.68, pitch * 3.37, (w / 2 - abs(entry_u)) * 1.87)
            face.box(entry_u, 3.27, width, 0.29, 0.04, 2.05, "#829096")
            face.box(entry_u, 3.26, width + 0.14, 0.16, 2.04, 0.105, _STONE)
            for sign in (-1, 1):
                face.box(entry_u + sign * width * 0.44, 1.64,
                         0.23, 3.28, 1.72, 0.25, "#A2AAA8")
            _entry(face, entry_u, min(pitch * 0.78, 4.3), 2.70,
                   canopy=1.14, portal=False)
        elif back:
            _entry(face, entry_u, min(pitch * 0.68, 2.6), 1.87, canopy=1.16)
    _flat_roof(g, w, d, height, variant, rim=0.55, tone=_PARAPET, family=3)


def _south_office(g, w, d, floors, variant):
    """Brick corner block and the pale, open-faced bays toward Tengfei Plaza."""
    story = 3.75
    height = story * floors
    brick, trim = "#AA675C", "#DFD9CF"
    gallery_top = story * 3
    edge = w * 0.36
    recess = 0.71
    g.group("主体与基座")
    g.box((0, 0, 0.24), (w + 0.12, d + 0.12, 0.48), _BASE)
    # Local +Y faces west toward the plaza after the plan's quarter turn.
    g.poly([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2),
            (edge, d / 2), (edge, d / 2 - recess), (-edge, d / 2 - recess),
            (-edge, d / 2), (-w / 2, d / 2)], 0.48, gallery_top, brick)
    g.box((0, 0, (gallery_top + height) / 2), (w, d, height - gallery_top), brick)

    g.group("外立面与入口")
    for face_id, face in enumerate(_facades(g, w, d)):
        plaza = face_id == 1
        bays, pitch = _bays(face.span, 4.4, 11 if face_id < 2 else 5, 1.45)
        door = bays[len(bays) // 2 - variant % 2]
        for row, z0, row_h in _rows(floors, story, 16):
            for i, u in enumerate(bays):
                if face_id == 0 and row == 0 and u == door:
                    continue
                offset = -recess if plaza and z0 < gallery_top and abs(u) < edge else 0
                width = pitch * (0.48 if face_id == 2 else 0.54)
                if plaza and z0 < gallery_top:
                    width = min(width, 1.8 * abs(edge - abs(u)))
                    if width < 0.16:
                        continue
                glass = _FLIGHT_GLASS[(i + row // 2 + face_id) % len(_FLIGHT_GLASS)]
                face.reveal_window(u, z0 + 0.53 * row_h, width, 1.82, glass, brick,
                                   offset=offset, projection=0.15, split=True, sill="#A2988E")
        face.box(0, height - 0.82, face.span - 0.34, 0.28, 0.025, 0.36, brick)
        if face_id == 0:
            _entry(face, door, min(pitch * 0.67, 3.8), 2.63, canopy=1.738, stone=trim)
        if plaza:
            head = gallery_top - 0.16
            face.box(0, head, 2 * edge + 0.80, 0.67, -0.35, 0.582, trim)
            post_top = head - 0.315
            for i in range(6):
                u = (i / 5 - 0.5) * 2 * edge
                face.box(u, (post_top + 0.46) / 2, 0.42 if i in (0, 5) else 0.29,
                         post_top - 0.46, -0.30, 0.51, trim)
            pitch = 2 * edge / 5
            for row in (1, 2):
                z = row * story
                face.box(0, z + 0.05, 2 * edge, 0.24, -recess - 0.02, recess + 0.16, trim)
                for i in range(5):
                    for railing_z in (z + 0.55, z + 0.93):
                        face.box((i - 2) * pitch, railing_z, pitch - 0.10, 0.045,
                                 -0.16, 0.07, "#8C908B")

    _flat_roof(g, w, d, height, variant, rim=0.72, tone="#C2C3BC", family=0)


def _office(g, w, d, floors, variant):
    if getattr(g, "prefix", "") == "南区行政楼" and w >= 32 and d >= 13 and floors == 5:
        _south_office(g, w, d, floors, variant)
        return

    story = 3.75
    height = story * floors
    _body(g, w, d, height, "#CFCBC2", 0.48)
    for face_id, face in enumerate(_facades(g, w, d)):
        bays, pitch = _bays(face.span, 4.4, 12 if face_id < 2 else 5, 1.45)
        entry_u = bays[len(bays) // 2 - variant % 2]
        center_n = max(2, len(bays) // 2)
        first = min((len(bays) - center_n + variant % 2) // 2, len(bays) - center_n)
        court = bays[first:first + center_n]
        curtain_mid = (court[0] + court[-1]) / 2
        face.box(curtain_mid, (height + 0.82) / 2, pitch * (center_n - 0.17),
                 height - 1.0, -0.01, 0.24, "#4C606B")
        for i, u in enumerate(bays):
            if i < len(bays) - 1:
                face.box(u + pitch / 2, (height + 0.57) / 2, 0.14,
                         height - 0.64, 0.014, 0.34, _PARAPET)
            for row, z0, row_h in _rows(floors, story, 20):
                if face_id == 0 and row == 0 and u == entry_u:
                    continue
                in_curtain = u in court and not (face_id == 0 and row == 0)
                glass = _GLASS[(variant + (i % 3) + (row // 3) % 2) % 4]
                if in_curtain:
                    face.window(u, z0 + 0.56 * row_h, pitch * 0.92, row_h * 0.80,
                                glass, offset=0.23, frame="#455762")
                else:
                    offset = 0.234 if u in court else 0
                    face.window(u, z0 + 0.57 * row_h, pitch * 0.58,
                                min(1.68, row_h * 0.46), glass, offset=offset, split=True)
        face.box(0, height - min(0.82, height * 0.18), face.span - 0.34,
                 0.28, 0.025, 0.36, "#B2B8B8")
        if face_id == 0:
            face.box(entry_u, 1.70, min(pitch * 0.86, 4.6), 2.98, 0.22, 0.40, _STONE)
            face.window(entry_u, 1.67, min(pitch * 0.64, 3.8), 2.63, _GLASS[0],
                        offset=0.62, split=True)
            face.box(entry_u, 3.23, min(pitch + 0.67, 5.65), 0.30,
                     -0.02, 1.64, _STONE)
            face.box(entry_u, 0.09, min(pitch * 0.95, 4.9), 0.18,
                     -0.02, 1.738, _BASE)
    _flat_roof(g, w, d, height, variant, rim=0.72, tone="#C2C3BC", family=0)


def _balcony_guard(face, u, z, width, inner, outer):
    """Single U-shaped guard with both returns attached to the slab and bay."""
    left, right = u - width / 2, u + width / 2
    thick = 0.105
    outline = [(left, inner), (left + thick, inner), (left + thick, outer - thick),
               (right - thick, outer - thick), (right - thick, inner),
               (right, inner), (right, outer), (left, outer)]
    face.g.poly([face.point(x, z, y)[:2] for x, y in outline], z, z + 0.62, "#9B9E96")


def _residence(g, w, d, floors, variant):
    story = 3.04
    height = story * floors
    detailed = (w >= 30 and d >= 12 and floors >= 3
                and getattr(g, "prefix", "").startswith("北侧住宅 "))
    wall = (_NORTH_RESIDENTIAL if detailed else _RESIDENTIAL)[variant]
    glasses = _FLIGHT_GLASS if detailed else _GLASS
    _body(g, w, d, height, wall, 0.57)
    for face_id, face in enumerate(_facades(g, w, d)):
        long_wall = face_id < 2
        bays, pitch = _bays(face.span, 4.55 if long_wall else 3.55,
                            9 if long_wall else 4, 1.20)
        door = bays[len(bays) // 2 - variant % 2]
        columns = {0, len(bays) - 1} if variant % 2 == 0 else {1, len(bays) - 2}
        for i, u in enumerate(bays):
            balcony = long_wall and i in columns
            spine = detailed and i == len(bays) // 2
            spine_base = story + 0.02 if face_id == 0 and door == u else 0.86
            bay_color = "#C8C4BA" if detailed else "#C0BFB5"
            if balcony:
                face.box(u, (height + 0.53) / 2, pitch * 0.90, height - 0.66,
                         -0.018, 0.24, bay_color)
                if detailed:
                    # Vertical shoulders continue between the stacked balcony landings.
                    for sign in (-1, 1):
                        face.box(u + sign * pitch * 0.437, (height + 0.22) / 2,
                                 0.19, height - 1.04, -0.022, 0.44, "#C7C4BA")
            if spine:
                spine_top = height - 0.39
                face.box(u, (spine_top + spine_base) / 2, pitch * 0.81, spine_top - spine_base,
                         -0.018, 0.143, "#A39F99")
            for row, z0, row_h in _rows(floors, story, 16):
                if face_id == 0 and row == 0 and u == door:
                    continue
                glass = glasses[(variant + face_id + i + row // 2) % 4]
                zh = z0 + min(1.78, row_h * 0.59)
                width, wh = pitch * (0.64 if balcony else 0.54), 2.12 if balcony else 1.40
                if detailed and (balcony or spine):
                    offset = 0.222 if balcony else 0.125 if spine else 0
                    surround = bay_color if balcony else "#A39F99" if spine else wall
                    face.reveal_window(u, zh, width, wh, glass, surround,
                                       offset=offset, projection=0.09 if balcony else 0.115,
                                       split=balcony or width >= 1.55, sill="#A39E95")
                elif detailed:
                    face.window(u, zh, width, wh, glass, split=width >= 1.55, frame=_SASH)
                else:
                    face.window(u, zh, width, wh, glass, offset=0.234 if balcony else 0,
                                split=balcony)
                if balcony and row > 0:
                    projection = 0.94 if face_id == 0 else 0.65
                    bw = pitch * 0.80
                    face.box(u, z0 + 0.26, bw, 0.19, 0.18, projection, "#B4B6AE")
                    if detailed:
                        _balcony_guard(face, u, z0 + 0.345, bw - 0.11, 0.205, projection + 0.153)
                    else:
                        face.box(u, z0 + 0.67, bw - 0.11, 0.64, projection + 0.075,
                                 0.078, "#72858A")
        if face.span > 8:
            for sign in (-1, 1):
                face.box(sign * (face.span / 2 - 0.45), height / 2,
                         0.50, height - 0.92, 0.025, 0.20, "#C7C3B8")
        face.box(0, height - 0.27, face.span - 0.36, 0.28, 0.005, 0.44, "#C7C3B8")
        if face_id == 0:
            _entry(face, door, min(pitch * 0.67, 2.88), 2.38, canopy=1.33)
    if detailed:
        _detailed_flat_roof(g, w, d, height, variant, rim=0.65, family=2,
                            palette=_RESIDENCE_ROOF, stairs=3 if w >= 60 else 2)
    else:
        _flat_roof(g, w, d, height, variant, rim=0.65, tone="#C2C1B7", family=2)


def _clipped_rectangle(w, d, x_cut, y_cut):
    x, y = w / 2, d / 2
    return [(-x + x_cut, -y), (x - x_cut, -y), (x, -y + y_cut),
            (x, y - y_cut), (x - x_cut, y), (-x + x_cut, y),
            (-x, y - y_cut), (-x, -y + y_cut)]


def _hall_roof(g, w, d, height, cuts, variant):
    """Four rings approximate the continuous slope of a shallow folded shell roof."""
    x_cut, y_cut = cuts
    outline = _clipped_rectangle(w + 0.77, d + 0.84, x_cut + 0.12, y_cut + 0.12)
    rise = min(3.15, d * 0.15)
    offset_y = (0.045 if variant % 2 == 0 else -0.045) * d
    ring_specs = ((1.0, 1.0, height - 0.10, 0), (1.0, 1.0, height + 0.17, 0),
                  (0.88, 0.74, height + rise * 0.65 + 0.17, offset_y * 0.43),
                  (0.64, 0.36, height + rise + 0.17, offset_y))
    n = len(outline)
    vertices = [(x * sx, y * sy + y_offset, z)
                for sx, sy, z, y_offset in ring_specs for x, y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(3 * n, 4 * n))]
    for ring in range(3):
        for i in range(n):
            j = (i + 1) % n
            faces.append((ring * n + i, ring * n + j,
                          (ring + 1) * n + j, (ring + 1) * n + i))
    g.mesh(vertices, faces, ("#C7CCCB", "#BFC6C7", "#CED2CE", "#C6CBC9")[variant])
    g.box((0, offset_y, height + rise + 0.28),
          (w * 0.44, d * 0.105, 0.26), "#7E8C92")


def _theater(g, w, d, floors, variant):
    """Asymmetric performance hall (新星剧场): long low foyer glazing & solid acoustic sides."""
    height = 4.55 + min(floors, 3) * 1.10
    cuts = (min(w * 0.16, 5.8), min(d * 0.205, 4.5))
    g.group("主体与基座")
    g.poly(_clipped_rectangle(w + 0.20, d + 0.20, *cuts), 0, 0.42, _BASE)
    g.poly(_clipped_rectangle(w, d, *cuts), 0.42, height, _WARM_STONE)

    g.group("外立面与入口")
    for face_id, face in enumerate(_facades(g, w, d)):
        length = face.span - 2 * cuts[face_id // 2]
        face.box(0, height - 0.32, length - 0.24, 0.24, -0.01, 0.20, "#B8BEBE")
        if face_id == 0:
            # Long low foyer glazing with discrete central taller door group & sheltered canopy.
            foyer_w = length * 0.78
            bays, pitch = _bays(foyer_w, 4.8, 10, 0.2)
            for i, u in enumerate(bays):
                is_door = abs(u) < pitch * 0.6
                if is_door:
                    door_top = height * 0.64
                    face.window(u, (0.27 + door_top) / 2, pitch * 0.88,
                                door_top - 0.27, _GLASS[1], split=True, frame="#262D32")
                    face.box(u, door_top + 0.09, pitch * 0.92, 0.18, -0.01, 0.22, _STONE)
                else:
                    face.window(u, height * 0.39, pitch * 0.88, height * 0.54,
                                _GLASS[(variant + i) % len(_GLASS)], split=True)
                if i:
                    face.box(u - pitch / 2, height * 0.39, 0.22, height * 0.58,
                             -0.01, 0.28, _STONE)
            canopy_w = length * 0.62
            canopy_z = height * 0.68
            face.box(0, canopy_z, canopy_w, 0.28, -0.02, 1.91, "#B8C0C0")
            face.box(0, 0.095, canopy_w, 0.19, 0.08, 1.74, _BASE)
            face.box(0, 0.23, canopy_w * 0.96, 0.12, 0.08, 1.38, _PARAPET)
            col_bot = 0.17
            col_h = canopy_z - col_bot
            for sign in (-1, 1):
                face.box(sign * canopy_w * 0.44, (col_bot + canopy_z) / 2, 0.24,
                         col_h, 1.48, 0.26, _STONE)
        else:
            # Solid acoustic side/rear envelope with sparse high clerestory slots.
            bays, pitch = _bays(length, 6.2, 6 if face_id == 1 else 3, 1.8)
            for i, u in enumerate(bays):
                if i % 2 == 0:
                    face.window(u, height * 0.76, pitch * 0.42, height * 0.16,
                                _GLASS[(variant + face_id) % len(_GLASS)], split=False)
                if i:
                    face.box(u - pitch / 2, height * 0.50, 0.20, height - 0.90,
                             -0.01, 0.14, "#C4BEB2")

    g.group("屋顶与设备")
    _hall_roof(g, w, d, height, cuts, variant)


def _hall(g, w, d, floors, variant):
    if getattr(g, "prefix", "") == "新星剧场":
        _theater(g, w, d, floors, variant)
        return

    height = 4.55 + min(floors, 3) * 1.10
    cuts = (min(w * 0.16, 5.8), min(d * 0.205, 4.5))
    g.group("主体与基座")
    g.poly(_clipped_rectangle(w + 0.18, d + 0.18, *cuts), 0, 0.41, _BASE)
    g.poly(_clipped_rectangle(w, d, *cuts), 0.41, height, _STONE)
    g.group("外立面与入口")
    for face_id, face in enumerate(_facades(g, w, d)):
        length = face.span - 2 * cuts[face_id // 2]
        bays, pitch = _bays(length, 4.5, 10 if face_id < 2 else 4, 0.47)
        face.box(0, height * 0.79, length - 0.24, 0.22,
                 -0.01, 0.26, "#B9C0BF")
        for i, u in enumerate(bays):
            if face_id == 0 and abs(u) < length * 0.25:
                zh, wh = height * 0.44, height * 0.68
            else:
                zh, wh = height * 0.51, height * 0.38
            face.window(u, zh, pitch * 0.82, wh,
                        _GLASS[(variant + face_id + i // 2) % 4], split=True)
            if i:
                face.box(u - pitch / 2, zh, 0.18, wh + 0.20,
                         -0.015, 0.30, _PARAPET)
        if face_id == 0:
            span = length * 0.60
            canopy_z = height * 0.75
            face.box(0, canopy_z, span, 0.28, -0.02, 1.90, "#B9C0C0")
            face.box(0, 0.095, span, 0.19, 0.08, 1.72, _BASE)
            face.box(0, 0.23, span * 0.96, 0.12, 0.08, 1.37, _PARAPET)
            col_bot = 0.17
            col_h = canopy_z - col_bot
            for sign in (-1, 1):
                face.box(sign * span * 0.45, (col_bot + canopy_z) / 2, 0.22,
                         col_h, 1.48, 0.26, _STONE)
    g.group("屋顶与设备")
    _hall_roof(g, w, d, height, cuts, variant)


def _arched_solid(g, cx, half_w, y_pts, z_bot_pts, z_top_pts, color):
    """Build a closed, outward-wound extruded arch solid along Y."""
    n = len(y_pts)
    segs = n - 1
    x0, x1 = cx - half_w, cx + half_w
    vertices = (
        [(x0, y_pts[i], z_bot_pts[i]) for i in range(n)]
        + [(x1, y_pts[i], z_bot_pts[i]) for i in range(n)]
        + [(x0, y_pts[i], z_top_pts[i]) for i in range(n)]
        + [(x1, y_pts[i], z_top_pts[i]) for i in range(n)]
    )
    faces = []
    for i in range(segs):
        faces.append((2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1))
        faces.append((i, i + 1, n + i + 1, n + i))
        faces.append((i, 2 * n + i, 2 * n + i + 1, i + 1))
        faces.append((n + i, n + i + 1, 3 * n + i + 1, 3 * n + i))
    faces.append((0, n, 3 * n, 2 * n))
    faces.append((segs, 2 * n + segs, 3 * n + segs, n + segs))
    g.mesh(vertices, faces, color)


def _gym(g, w, d, floors, variant):
    """Large-span sports hall: variant=0 south gym profile, variant=1 sober indoor center."""
    is_main = variant == 0
    eave_h = 11.8 if is_main else 10.6
    arch_rise = min(1.4, max(1.0, d * 0.032)) if is_main else min(3.8, d * 0.08)
    roof_thick = 0.44
    wall_col = "#C8C6BE" if is_main else "#BEBDB5"
    cassette_col = "#B7BAB6" if is_main else "#ADAFA9"
    roof_col = "#CBC7BE" if is_main else "#D4D9DC"

    g.group("主体与基座")
    g.box((0, 0, 0.25), (w + 0.24, d + 0.24, 0.50), _BASE)
    g.box((0, 0, (0.50 + eave_h) / 2), (w, d, eave_h - 0.50), wall_col)

    g.group("外立面与入口")
    for face_id, face in enumerate(_facades(g, w, d)):
        long_wall = face_id < 2
        # Upper eave band & sparse corner pilasters, preserving broad blank wall sectors.
        face.box(0, eave_h - 0.55, face.span - 0.20, 0.90, -0.01, 0.24, cassette_col)
        for sign in (-1, 1):
            face.box(sign * (face.span / 2 - 0.45), (eave_h + 0.30) / 2,
                     0.34, eave_h - 0.80, -0.01, 0.18, cassette_col)

        if long_wall:
            # Mid horizontal dark glazing ribbon across central sector.
            ribbon_w = face.span * (0.62 if is_main else 0.48)
            ribbon_h = 2.50 if is_main else 1.85
            face.window(0, eave_h * (0.58 if is_main else 0.54), ribbon_w, ribbon_h,
                        _GLASS[0], offset=0.0, split=True, frame="#2F3A42")
        elif is_main:
            face.window(0, eave_h * 0.56, min(face.span * 0.44, 14.0), 2.80,
                        _GLASS[0], offset=0.0, split=True, frame="#2F3A42")

        if face_id == 0:
            # Distinct glazed entrance doors seated on threshold under supported canopy.
            door_span = min(face.span * (0.34 if is_main else 0.24),
                            16.0 if is_main else 10.0)
            door_h = 3.40 if is_main else 2.85
            door_count = max(2, min(4, int(door_span // 3.4)))
            door_pitch = door_span / door_count
            face.box(0, 0.25, door_span + 0.60, 0.12, -0.02, 1.40, _PARAPET)
            for j in range(door_count):
                du = (j - (door_count - 1) / 2) * door_pitch
                face.window(du, 0.26 + door_h / 2, door_pitch * 0.84, door_h,
                            _GLASS[2], offset=0.0, split=True, frame="#262D32")

            canopy_w = min(face.span * (0.52 if is_main else 0.36),
                           32.0 if is_main else 18.0)
            canopy_z = 5.45 if is_main else 4.65
            face.box(0, canopy_z, canopy_w, 0.34, -0.15, 2.95, cassette_col)
            face.box(0, 0.11, canopy_w * 0.96, 0.22, -0.02, 2.22, _BASE)
            col_bot = 0.20
            col_h = canopy_z - col_bot
            for sign in (-1, 1):
                face.box(sign * canopy_w * 0.42, (col_bot + canopy_z) / 2,
                         0.32, col_h, 1.75, 0.30, cassette_col)

    # Closed wall-aligned gable arch + outward-wound roof cap + shallow roof details.
    g.group("屋顶与设备")
    segs = 14
    n = segs + 1
    rw = w + 1.2
    arch_y = [((i / segs) - 0.5) * d for i in range(n)]
    arch_z = [eave_h + arch_rise * sin((i / segs) * pi) for i in range(n)]
    gable_z_bot = [eave_h - 0.06] * n
    _arched_solid(g, 0.0, (w - 0.04) / 2, arch_y, gable_z_bot, arch_z, wall_col)

    cap_z_bot = [z - 0.025 for z in arch_z]
    cap_z_top = [z + roof_thick for z in cap_z_bot]
    _arched_solid(g, 0.0, rw / 2, arch_y, cap_z_bot, cap_z_top, roof_col)

    if is_main:
        band_col = "#5F6366"
        if w >= d:
            step_y = min(1.8, d * 0.06)
            for k in (-1, 0, 1):
                by = k * step_y
                idx = max(0, min(segs - 1, int((by / d + 0.5) * segs)))
                t = (by - arch_y[idx]) / (arch_y[idx + 1] - arch_y[idx])
                z_surf = cap_z_top[idx] + t * (cap_z_top[idx + 1] - cap_z_top[idx])
                for sign in (-1, 1):
                    g.box((sign * w * 0.14, by, z_surf + 0.03),
                          (w * 0.22, 0.42, 0.10), band_col)
        else:
            step_x = min(1.8, w * 0.06)
            for k in (-1, 0, 1):
                for a, b in ((2, 7), (8, 13)):
                    _arched_solid(g, k * step_x, 0.21, arch_y[a:b],
                                  [z - 0.02 for z in cap_z_top[a:b]],
                                  [z + 0.08 for z in cap_z_top[a:b]], band_col)
    else:
        for k in range(3):
            sx = (k / 2 - 0.5) * (rw - 2.4)
            _arched_solid(g, sx, 0.08, arch_y[1:-1],
                          [z - 0.02 for z in cap_z_top[1:-1]],
                          [z + 0.06 for z in cap_z_top[1:-1]], "#B8BFC2")


_BUILDERS = {
    "dorm": _dorm,
    "academic": _academic,
    "canteen": _canteen,
    "office": _office,
    "residence": _residence,
    "hall": _hall,
    "gym": _gym,
}


def build(g, kind, w, d, floors, variant=0):
    """Build one editable model centered at (0, 0) on a z=0 base.

    Width runs east-west (w >= 6 m), depth south-north (d >= 5 m), floors >= 1,
    and variant is an integer in 0..3. Most kinds keep the same envelope across
    variants; ``gym`` uses variant=0 (eave 11.8 m, arch up to 1.4 m) vs
    variant!=0 (eave 10.6 m, arch up to 3.8 m). Optional ``g.prefix`` overrides
    dispatch arts wings (琴韵/心韵/神韵/舞韵), ``新星剧场``, and named
    academic wing groups.
    """
    if kind not in _BUILDERS:
        raise ValueError("unknown building kind: " + str(kind))
    if not (isfinite(w) and isfinite(d) and w >= 6 and d >= 5):
        raise ValueError("building dimensions must be finite, with w >= 6 m and d >= 5 m")
    if not isinstance(floors, int) or isinstance(floors, bool) or floors < 1:
        raise ValueError("floors must be a positive integer")
    if not isinstance(variant, int) or not 0 <= variant <= 3:
        raise ValueError("variant must be an integer between 0 and 3")
    _BUILDERS[kind](g, w, d, floors, variant)
