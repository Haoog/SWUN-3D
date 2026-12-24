"""Seeded tree nursery. Tree and shrub meshes are shared, never duplicated.

Note: `platanus` is retained as the historical key alias for 香樟 (Cinnamomum
camphora) so existing placement tables and cache keys remain unchanged.
"""
from math import cos, pi, sin, tau
import random
from mathutils import Vector
from geo import G, ball, link, make_mesh

# Restrained late-spring / early-summer campus palette (dark interior -> warm tips)
LEAVES = [
    ['#2A543B', '#3A6E42', '#4D8348', '#689A4B', '#82AD58'],  # broad / mixed green
    ['#315737', '#4B723B', '#64883E', '#7FA04A', '#97B158'],  # warm olive-green
    ['#21493B', '#2E6047', '#417447', '#548750', '#6B9658'],  # deep evergreen / palm
    ['#456933', '#5E8438', '#709440', '#8FB04B', '#A6C45C'],  # ginkgo spring-green + warm tips
    ['#30533D', '#426B40', '#587E47', '#75964C', '#8DAF54'],  # willow soft green
    ['#38643D', '#527E43', '#6A9442', '#84AD4A', '#A3C25D'],  # bright spring canopy
    ['#3B2431', '#512C3D', '#683747', '#7A4050', '#8D4B59'],  # purple-leaf plum
]
TRUNKS = ['#54483B', '#61513E', '#6F5B48', '#7B634E']
WHITEWASH = '#E6E3CE'
PALM_BARK = '#75664C'

_LEAF_HEXES = frozenset({c.upper() for pal in LEAVES for c in pal})
_BARK_HEXES = frozenset({c.upper() for c in TRUNKS} | {PALM_BARK.upper()})


def _apply_film_bump(mesh):
    """Attach subtle object-local procedural bump and foliage color noise."""
    for mat in mesh.materials:
        if mat is None:
            continue
        mname = mat.name.upper()
        is_leaf = mname in _LEAF_HEXES
        is_bark = mname in _BARK_HEXES
        if not (is_leaf or is_bark):
            continue
        if not mat.use_nodes or mat.node_tree is None:
            continue
        nt = mat.node_tree
        bsdf = nt.nodes.get('Principled BSDF')
        if bsdf is None:
            continue

        tc = None
        if not bsdf.inputs['Normal'].is_linked:
            tc = nt.nodes.new('ShaderNodeTexCoord')
            tc.location = (-780, -180)
            vec_out = tc.outputs['Object']
            if is_bark:
                # Vertical anisotropic coordinates for bark grain
                aniso = nt.nodes.new('ShaderNodeVectorMath')
                aniso.operation = 'MULTIPLY'
                aniso.location = (-600, -180)
                aniso.inputs[1].default_value = (3.5, 3.5, 0.45)
                nt.links.new(vec_out, aniso.inputs[0])
                vec_out = aniso.outputs[0]
            noise = nt.nodes.new('ShaderNodeTexNoise')
            noise.location = (-440, -180)
            noise.inputs['Scale'].default_value = 13.5 if is_leaf else 16.0
            noise.inputs['Detail'].default_value = 2.0 if is_leaf else 3.0
            noise.inputs['Roughness'].default_value = 0.65
            bump = nt.nodes.new('ShaderNodeBump')
            bump.location = (-240, -180)
            bump.inputs['Strength'].default_value = 0.23 if is_leaf else 0.14
            bump.inputs['Distance'].default_value = 0.035 if is_leaf else 0.03
            nt.links.new(vec_out, noise.inputs['Vector'])
            nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
            nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

        if is_leaf and not bsdf.inputs['Base Color'].is_linked:
            if tc is None:
                tc = nt.nodes.new('ShaderNodeTexCoord')
                tc.location = (-780, 140)
            c_noise = nt.nodes.new('ShaderNodeTexNoise')
            c_noise.location = (-580, 140)
            c_noise.inputs['Scale'].default_value = 10.5
            c_noise.inputs['Detail'].default_value = 3.0
            c_noise.inputs['Roughness'].default_value = 0.60
            ramp = nt.nodes.new('ShaderNodeValToRGB')
            ramp.location = (-380, 140)
            ramp.color_ramp.elements[0].position = 0.29
            ramp.color_ramp.elements[0].color = (0.55, 0.60, 0.58, 1.0)
            ramp.color_ramp.elements[1].position = 0.72
            ramp.color_ramp.elements[1].color = (1.07, 1.11, 1.00, 1.0)
            mix = nt.nodes.new('ShaderNodeMixRGB')
            mix.blend_type = 'MULTIPLY'
            mix.location = (-160, 140)
            mix.inputs[0].default_value = 1.0
            mix.inputs[1].default_value = tuple(bsdf.inputs['Base Color'].default_value)
            nt.links.new(tc.outputs['Object'], c_noise.inputs['Vector'])
            nt.links.new(c_noise.outputs['Fac'], ramp.inputs[0])
            nt.links.new(ramp.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], bsdf.inputs['Base Color'])


def _loft_tube(g, pts, radii, seg_colors, sides=6):
    """Closed, outward-wound low-sided tapered ring loft sharing rings along a path."""
    m = len(pts)
    if m < 2:
        return
    pvecs = [Vector(p) for p in pts]
    if isinstance(seg_colors, str):
        seg_colors = [seg_colors] * (m - 1)

    pointed_tip = radii[-1] <= 1e-5
    ring_count = m - 1 if pointed_tip else m

    tangents = []
    for i in range(m):
        if i == 0:
            t = pvecs[1] - pvecs[0]
        elif i == m - 1:
            t = pvecs[-1] - pvecs[-2]
        else:
            d1 = pvecs[i] - pvecs[i - 1]
            d2 = pvecs[i + 1] - pvecs[i]
            t = (d1.normalized() if d1.length > 1e-6 else Vector((0, 0, 1))) + (
                d2.normalized() if d2.length > 1e-6 else Vector((0, 0, 1))
            )
            if t.length < 1e-6:
                t = pvecs[i + 1] - pvecs[i - 1]
        tangents.append(t.normalized() if t.length > 1e-6 else Vector((0, 0, 1)))

    start_idx = len(g.v)
    u = None
    for i in range(ring_count):
        t = tangents[i]
        if u is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            u = t.cross(ref).normalized()
        else:
            u = u - t * u.dot(t)
            if u.length < 1e-6:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                u = t.cross(ref).normalized()
            else:
                u.normalize()
        v = t.cross(u).normalized()
        r = radii[i]
        c = pvecs[i]
        for k in range(sides):
            ang = tau * k / sides
            pt = c + r * (cos(ang) * u + sin(ang) * v)
            g.v.append((pt.x, pt.y, pt.z))

    if pointed_tip:
        tip_idx = start_idx + ring_count * sides
        pt = pvecs[-1]
        g.v.append((pt.x, pt.y, pt.z))

    g.f.append(tuple(start_idx + k for k in reversed(range(sides))))
    g.c.append(seg_colors[0].upper())

    for i in range(ring_count - 1):
        a = start_idx + i * sides
        b = a + sides
        col = seg_colors[i].upper()
        for k in range(sides):
            kn = (k + 1) % sides
            g.f.append((a + k, a + kn, b + kn, b + k))
            g.c.append(col)

    if pointed_tip:
        a = start_idx + (ring_count - 1) * sides
        col = seg_colors[-1].upper()
        for k in range(sides):
            kn = (k + 1) % sides
            g.f.append((a + k, a + kn, tip_idx))
            g.c.append(col)
    else:
        last = start_idx + (ring_count - 1) * sides
        g.f.append(tuple(last + k for k in range(sides)))
        g.c.append(seg_colors[-1].upper())


def _lobe(g, pos, radii, color, rand, n=7, rings=4, rough=0.16, flat_bot=0.80,
          heading=None, rise=0):
    """Closed asymmetric foliage lobe with smooth low-frequency organic deformation."""
    x, y, z = pos
    rx, ry, rz = radii
    vs, fs = ball(n, rings)
    ph1 = rand.uniform(0, tau)
    ph2 = rand.uniform(0, tau)
    rot = rand.uniform(0, tau)
    if heading is not None:
        rot = heading
    cr, sr = cos(rot), sin(rot)
    pts = []
    for vx, vy, vz in vs:
        # Smooth harmonic asymmetry + mild seeded jitter (avoids egg uniformity and spiky confetti)
        ang = ph1 + 2.0 * (vx * 1.3 + vy * 0.9)
        harm = 1.0 + 0.11 * sin(ang) + 0.08 * cos(ph2 + 3.0 * vz + vx)
        jit = rand.uniform(1.0 - rough, 1.0 + rough)
        s = harm * jit
        lx = vx * rx * s
        ly = vy * ry * s
        lz = vz * rz * s * (flat_bot if vz < 0 else 1.0)
        pts.append((x + lx * cr - ly * sr, y + lx * sr + ly * cr, z + lz + lx * rise))
    g.mesh(pts, fs, color)


def _closed_spray(g, top, out_dir, drop_h, spread, width, color, rand, with_offshoot=False):
    """Closed bowed/tapered drooping willow spray with irregular profile and optional offshoot tail."""
    ux, uy = out_dir
    pts = []
    radii = []
    steps = 5
    wobble_x = rand.uniform(-0.18, 0.18)
    wobble_y = rand.uniform(-0.18, 0.18)
    bow = rand.uniform(0.8, 1.35)
    for k in range(steps):
        t = k / (steps - 1)
        # Bowed arch outward near top, then hang and sway gently
        s_out = spread * (1.0 - (1.0 - t) ** 2.2) + 0.08 * bow * sin(t * pi)
        px = top[0] + ux * s_out + wobble_x * sin(t * pi * 1.1)
        py = top[1] + uy * s_out + wobble_y * sin(t * pi * 1.1)
        pz = top[2] - drop_h * (t ** 1.12)
        pts.append((px, py, pz))
        if k == 0:
            radii.append(width * 0.85)
        elif k == 1:
            radii.append(width * rand.uniform(0.95, 1.18))
        elif k == 2:
            radii.append(width * rand.uniform(0.62, 0.85))
        elif k == 3:
            radii.append(width * rand.uniform(0.28, 0.48))
        else:
            radii.append(0.0)
    _loft_tube(g, pts, radii, color, sides=3)

    if with_offshoot:
        # Alternating smaller offshoot tail rooted inside upper-mid spray body
        anchor = pts[1]
        side_ang = rand.choice((-1.0, 1.0)) * rand.uniform(0.55, 1.05)
        ca, sa = cos(side_ang), sin(side_ang)
        ox = ux * ca - uy * sa
        oy = ux * sa + uy * ca
        off_drop = drop_h * rand.uniform(0.42, 0.65)
        off_spread = rand.uniform(0.18, 0.38)
        off_w = width * rand.uniform(0.55, 0.72)
        off_pts = [
            anchor,
            (anchor[0] + ox * off_spread * 0.65, anchor[1] + oy * off_spread * 0.65, anchor[2] - off_drop * 0.45),
            (anchor[0] + ox * off_spread, anchor[1] + oy * off_spread, anchor[2] - off_drop),
        ]
        _loft_tube(g, off_pts, [off_w, off_w * 0.55, 0.0], color, sides=3)


def _closed_palm_blade(g, origin, azim, slope, drop, length, half_w, thick, color):
    """Closed 4-sided diamond-sectioned folded palm leaflet/blade tapering to tip."""
    ca, sa = cos(azim), sin(azim)
    # Transverse horizontal vector (right-hand side of +azim so 0->1->2->3 is outward)
    tx, ty = sa, -ca
    steps = 4
    start = len(g.v)
    for k in range(steps - 1):
        t = k / (steps - 1)
        d = t * length
        h = origin[2] + slope * t - drop * (t * t)
        cx = origin[0] + d * ca
        cy = origin[1] + d * sa
        w = half_w * (0.45 + 0.55 * sin(t * pi * 0.85))
        th = thick * (1.0 - 0.55 * t)
        # Diamond cross-section: top ridge, right edge, bottom keel, left edge
        fold = w * 0.28
        g.v.extend([
            (cx, cy, h + th * 0.6),
            (cx + tx * w, cy + ty * w, h - fold),
            (cx, cy, h - th * 0.6 - fold * 0.3),
            (cx - tx * w, cy - ty * w, h - fold),
        ])
    # Tip vertex
    tip_d = length
    tip_h = origin[2] + slope - drop
    tip_idx = len(g.v)
    g.v.append((origin[0] + tip_d * ca, origin[1] + tip_d * sa, tip_h))

    col = color.upper()
    # Base cap (outward toward -azim)
    g.f.append((start + 3, start + 2, start + 1, start))
    g.c.append(col)
    # Side quads along blade
    for k in range(steps - 2):
        a = start + k * 4
        b = a + 4
        for j in range(4):
            jn = (j + 1) % 4
            g.f.append((a + j, a + jn, b + jn, b + j))
            g.c.append(col)
    # Tip cone
    last = start + (steps - 2) * 4
    for j in range(4):
        jn = (j + 1) % 4
        g.f.append((last + j, last + jn, tip_idx))
        g.c.append(col)


def _normalize_height(g, target_h, start=0):
    """Normalize positive Z extent of g.v[start:] to exact target_h in place."""
    if len(g.v) <= start:
        return
    max_z = max(z for _, _, z in g.v[start:])
    if max_z <= 1e-6:
        return
    s = target_h / max_z
    for i in range(start, len(g.v)):
        x, y, z = g.v[i]
        if z > 0.0:
            g.v[i] = (x, y, z * s)


def _build_bush(g, pal, r):
    # Low mounded non-spherical closed overlapping lobes, embedded at Z <= -0.13 for all variants
    _lobe(
        g,
        (0.0, 0.0, 0.08),
        (0.42, 0.40, 0.36),
        pal[1],
        r,
        n=6,
        rings=4,
        rough=0.14,
        flat_bot=0.95,
    )
    n_outer = 5
    base_ang = r.uniform(0, tau)
    for j in range(n_outer):
        u = base_ang + tau * j / n_outer + r.uniform(-0.22, 0.22)
        dist = r.uniform(0.28, 0.42)
        rx = r.uniform(0.36, 0.46)
        ry = r.uniform(0.34, 0.44)
        rz = r.uniform(0.38, 0.46)
        cz = r.uniform(0.14, 0.22)
        _lobe(
            g,
            (dist * cos(u), dist * sin(u), cz),
            (rx, ry, rz),
            pal[1 + (j % 3)],
            r,
            n=6,
            rings=4,
            rough=0.17,
            flat_bot=0.92,
        )
    # Upper asymmetric crown cap reaching ~1.0m
    _lobe(
        g,
        (r.uniform(-0.08, 0.08), r.uniform(-0.08, 0.08), 0.56),
        (r.uniform(0.42, 0.50), r.uniform(0.38, 0.48), 0.46),
        pal[3],
        r,
        n=7,
        rings=4,
        rough=0.15,
        flat_bot=0.75,
    )


def _build_palm(g, r):
    # Single continuous tapered/ringed fiber-bark trunk + integrated smoky-green crownshaft
    lean_x = r.uniform(-0.28, 0.28)
    lean_y = r.uniform(-0.28, 0.28)
    pts = []
    radii = []
    segs = 11
    for i in range(segs):
        t = i / (segs - 1)
        z = -0.25 + t * 7.85
        curve = t * t
        pts.append((lean_x * curve, lean_y * curve, z))
        # Slight root flare at base + gentle taper + subtle rhythmic fiber-bark swell
        swell = 0.012 * (1 if i % 2 == 0 else -1) if 1 < i < segs - 1 else 0.0
        rad = 0.23 * (1.0 - 0.36 * t) + (0.04 if i == 0 else 0.0) + swell
        radii.append(rad)

    crown_x, crown_y, crown_z = pts[-1]
    palm_pal = LEAVES[2]
    # Stepped crownshaft rings on the SAME loft so all upper/mid blade bases overlap solidly
    pts.extend([
        (crown_x, crown_y, crown_z + 0.14),
        (crown_x, crown_y, crown_z + 0.28),
        (crown_x, crown_y, crown_z + 0.42),
    ])
    radii.extend([0.17, 0.15, 0.10])
    seg_cols = [PALM_BARK] * (segs - 1) + [palm_pal[0]] * 3
    _loft_tube(g, pts, radii, seg_cols, sides=8)

    # 3 layers of divided folded arching fans (13 fronds * 3 blades = 39 closed blades)
    layers = [
        (4, 0.05, 0.75, 2.35, 3.05, 1),   # lower drooping layer
        (5, 0.20, 1.45, 2.15, 3.25, 2),   # mid arching layer
        (4, 0.35, 2.35, 1.85, 2.75, 3),   # upper upright layer
    ]
    ang_off = r.uniform(0, tau)
    for count, dz, slope, drop, base_len, shade_idx in layers:
        for k in range(count):
            a = ang_off + tau * k / count + r.uniform(-0.18, 0.18)
            frond_len = base_len * r.uniform(0.90, 1.12)
            # Seat blade origin inside crownshaft
            ox = crown_x + 0.05 * cos(a)
            oy = crown_y + 0.05 * sin(a)
            oz = crown_z - 0.10 + dz
            for sub_idx, da in enumerate((-0.26, 0.0, 0.26)):
                sub_len = frond_len * (1.0 if sub_idx == 1 else 0.88)
                sub_drop = drop * (1.0 if sub_idx == 1 else 1.08)
                col = palm_pal[min(4, shade_idx + (1 if sub_idx == 1 else 0))]
                _closed_palm_blade(
                    g,
                    (ox, oy, oz),
                    a + da,
                    slope,
                    sub_drop,
                    sub_len,
                    half_w=0.22 if sub_idx == 1 else 0.18,
                    thick=0.09,
                    color=col,
                )
        ang_off += 0.55


def _build_ginkgo(g, pal, r, trunk_col):
    # An upright leader with ascending forked scaffolds. The inner fans join
    # across tiers, while the outer sprays leave windows below their tips.
    lean_x, lean_y = r.uniform(-.39, .39), r.uniform(-.34, .34)
    stem = [
        (0, 0, -.25), (0, 0, .02), (lean_x*.14, lean_y*.17, 1.17),
        (lean_x*.38, lean_y*.50, 2.95), (lean_x*.66, lean_y*.73, 5.0),
        (lean_x*.88, lean_y*.89, 7.05), (lean_x, lean_y, 9.27),
    ]
    _loft_tube(g, stem, [.31, .285, .235, .186, .138, .086, .031],
               [trunk_col, WHITEWASH, trunk_col, trunk_col, trunk_col, trunk_col],
               sides=7)

    azimuth = r.uniform(0, tau)
    shape = r.uniform(.91, 1.10)
    tiers = (
        (2.78, 3, 2.43, 2.02, .93),
        (4.33, 3, 2.34, 1.90, .88),
        (5.93, 3, 1.85, 1.79, .82),
        (7.38, 2, 1.24, 1.35, .69),
    )
    for tier, (attach, count, reach, rise, size) in enumerate(tiers):
        for j in range(count):
            a = azimuth + tau * j / count + r.uniform(-.35, .35)
            dx, dy = cos(a), sin(a)
            h = attach + r.uniform(-.26, .28)
            x, y = lean_x*h/8.3, lean_y*h/8.0
            span = reach * shape * r.uniform(.81, 1.12)
            lift = rise * r.uniform(.86, 1.14)
            knee = (x + dx*span*.55, y + dy*span*.55, h + lift*.48)
            tip = (x + dx*span, y + dy*span, h + lift)
            _loft_tube(g, [(x, y, h), knee, tip],
                       [.117 - tier*.018, .068 - tier*.009, .026], trunk_col, sides=5)

            shade = 2 + (tier + j) % 2
            # Long upturned fans on both sides of the fork, rooted in the
            # wood. Shallow vertical radii keep the branch pattern legible.
            _lobe(g, tip, (size*1.06, size*.73, size*.61), pal[shade], r,
                  n=7, rings=4, rough=.17, heading=a, rise=.34)
            b = a + (-1 if (tier + j) % 2 else 1) * r.uniform(.62, 1.13)
            wing = (knee[0] + cos(b)*span*.43, knee[1] + sin(b)*span*.43,
                    knee[2] + lift*.37)
            _loft_tube(g, [knee, wing], [.043 - tier*.006, .018], trunk_col, sides=4)
            _lobe(g, wing, (size*.95, size*.73, size*.55), pal[shade-1], r,
                  n=6, rings=3, rough=.16, heading=b, rise=.31)

            # Overlap the inner foliage only. The ends remain staggered in
            # height and azimuth, with visible gaps when viewed from below.
            if tier != 0 or j % 2 == 0:
                _lobe(g, (knee[0], knee[1], knee[2] + .49),
                      (size*.93, size*.80, size*.60), pal[2], r,
                      n=6, rings=3, rough=.15, heading=a, rise=.34)
        azimuth += 1.06 + r.uniform(-.28, .28)

    _lobe(g, (lean_x, lean_y, 9.14), (.89, .77, 1.0), pal[3], r,
          n=7, rings=4, rough=.15, heading=azimuth, rise=.32)


def _build_willow(g, pal, r, trunk_col):
    # Wide umbrella structure + central leader + bowed drooping sprays with offshoot tails
    lean_x = r.uniform(-0.32, 0.32)
    lean_y = r.uniform(-0.26, 0.26)
    trunk_pts = [
        (0.0, 0.0, -0.25),
        (lean_x * 0.22, lean_y * 0.22, 1.40),
        (lean_x * 0.58, lean_y * 0.55, 3.30),
        (lean_x * 0.85, lean_y * 0.82, 5.10),
        (lean_x * 0.82, lean_y * 0.81, 6.45),
        (lean_x * 0.80, lean_y * 0.80, 7.60),
    ]
    _loft_tube(g, trunk_pts, [0.26, 0.21, 0.17, 0.12, 0.085, 0.05], trunk_col, sides=7)

    # Bow the limbs outward and down under the foliage curtain.
    n_limbs = 8
    ang0 = r.uniform(0, tau)
    for j in range(n_limbs):
        a = ang0 + tau * j / n_limbs + r.uniform(-0.22, 0.22)
        ca, sa = cos(a), sin(a)
        reach = r.uniform(2.05, 2.67)
        z_start = r.uniform(3.8, 4.9)
        z_mid = z_start + r.uniform(1.6, 2.3)
        z_end = z_mid + r.uniform(-.16, .59)
        p0 = (lean_x * 0.72, lean_y * 0.72, z_start)
        p1 = (lean_x * 0.75 + ca * reach * 0.52, lean_y * 0.75 + sa * reach * 0.52, z_mid)
        p2 = (lean_x * 0.75 + ca * reach, lean_y * 0.75 + sa * reach, z_end)
        _loft_tube(g, [p0, p1, p2], [0.095, 0.068, 0.036], trunk_col, sides=5)

        # Upper umbrella foliage lobe anchoring the sprays (dampened adjacent hue shift)
        lrad = r.uniform(1.15, 1.50)
        lcx, lcy, lcz = p2[0] * 0.92, p2[1] * 0.92, p2[2] + 0.35
        _lobe(
            g,
            (lcx, lcy, lcz),
            (lrad * 1.16, lrad * 1.08, lrad * 0.68),
            pal[1 + (j % 2)],
            r,
            n=6,
            rings=4,
            rough=0.16,
            flat_bot=0.72,
            heading=a,
            rise=-.20,
        )

        # 3–4 closed drooping sprays per limb, seeded deep inside lobe with irregular curtain
        n_sprays = 3 if j % 2 == 0 else 4
        for s_idx in range(n_sprays):
            su = a + (s_idx - (n_sprays - 1)*.5)*.43 + r.uniform(-.18, .18)
            rad_off = r.uniform(.32, .74) * lrad
            sx = lcx + cos(su) * rad_off
            sy = lcy + sin(su) * rad_off
            sz = lcz + r.uniform(-0.15, 0.12)
            # Keep spray tips clearly above ground (z >= 1.10m) with wide length variation
            max_drop = max(1.5, sz - r.uniform(1.10, 2.55))
            drop_h = min(max_drop, r.uniform(1.72, 4.35))
            _closed_spray(
                g,
                (sx, sy, sz),
                (cos(su), sin(su)),
                drop_h=drop_h,
                spread=r.uniform(.26, .67),
                width=r.uniform(.18, .31),
                color=pal[r.randint(1, 3)],
                rand=r,
                with_offshoot=((j + s_idx) % 3 == 0),
            )

    # Central upper crown dome reaching ~9.9m
    _lobe(
        g,
        (lean_x * 0.8, lean_y * 0.8, 8.25),
        (2.05, 1.92, 1.55),
        pal[2],
        r,
        n=8,
        rings=5,
        rough=0.16,
    )


def _build_broadleaf(g, kind, pal, r, trunk_col):
    # `platanus` (香樟): broad dense evergreen irregular dome with whitewashed lower trunk
    # `broad` (阔叶乔木): varied open round asymmetric crown
    is_camphor = kind == 'platanus'
    lean_x = r.uniform(-0.35, 0.35)
    lean_y = r.uniform(-0.28, 0.28)

    if is_camphor:
        trunk_pts = [
            (0.0, 0.0, -0.25),
            (lean_x * 0.06, lean_y * 0.06, 0.02),
            (lean_x * 0.22, lean_y * 0.22, 1.35),  # whitewash band on same surface
            (lean_x * 0.45, lean_y * 0.45, 3.05),
            (lean_x * 0.78, lean_y * 0.72, 5.65),
            (lean_x * 0.85, lean_y * 0.78, 7.20),
        ]
        trunk_radii = [0.31, 0.276, 0.221, 0.166, 0.107, 0.059]
        trunk_cols = [WHITEWASH, WHITEWASH, trunk_col, trunk_col, trunk_col]
        _loft_tube(g, trunk_pts, trunk_radii, trunk_cols, sides=7)
        n_limbs = 10
        rad_base = 2.14
    else:
        trunk_pts = [
            (0.0, 0.0, -0.25),
            (lean_x * 0.20, lean_y * 0.20, 1.80),
            (lean_x * 0.50, lean_y * 0.46, 3.80),
            (lean_x * 0.82, lean_y * 0.75, 6.20),
            (lean_x * 0.86, lean_y * 0.79, 7.15),
        ]
        trunk_radii = [0.268, 0.20, 0.155, 0.095, 0.052]
        _loft_tube(g, trunk_pts, trunk_radii, trunk_col, sides=6)
        n_limbs = 9
        rad_base = 1.96

    ang0 = r.uniform(0, tau)
    spread = r.uniform(.89, 1.07)
    for j in range(n_limbs):
        t = j / max(1, n_limbs - 1)
        a = ang0 + tau * j / 2.618 + r.uniform(-0.41, 0.41)
        ca, sa = cos(a), sin(a)
        z_attach = 2.65 + 3.15 * t
        z_tip = 4.72 + 3.37 * t + r.uniform(-0.30, 0.28)
        reach = rad_base * spread * (1.0 - 0.37 * (t ** 2.2)) * r.uniform(0.84, 1.12)
        # Interpolate stem XY at z_attach so every branch joint sits inside the trunk
        ax = lean_x * 0.78 * min(1.0, max(0.25, (z_attach - 1.35) / 4.30))
        ay = lean_y * 0.72 * min(1.0, max(0.25, (z_attach - 1.35) / 4.30))
        p0 = (ax, ay, z_attach)
        p1 = (ax + ca * reach * 0.53, ay + sa * reach * 0.53, z_attach + (z_tip-z_attach)*.62)
        p2 = (ax + ca * reach, ay + sa * reach, z_tip)
        _loft_tube(g, [p0, p1, p2], [0.108 * (1.0 - 0.40 * t), 0.063, 0.027], trunk_col, sides=5)

        # Flatter branchwise masses overlap on the inside and taper to
        # smaller lobes at the perimeter. Keep the lower branches visible.
        lrad = r.uniform(1.17, 1.46) if is_camphor else r.uniform(.98, 1.28)
        shade = 1 + int(t > .28) + int(t > .78)
        _lobe(
            g,
            (p2[0] - ca*.28, p2[1] - sa*.28, p2[2] + .10),
            (lrad * 1.28, lrad * 1.02, lrad * .75),
            pal[shade],
            r,
            n=8 if is_camphor else 7, rings=4, rough=.17,
            heading=a, rise=.18, flat_bot=.91,
        )
        side_a = a + (1 if j % 2 == 0 else -1) * r.uniform(.83, 1.62)
        dx, dy = cos(side_a), sin(side_a)
        lobe_tip = (p2[0] + dx*lrad*.64, p2[1] + dy*lrad*.64,
                    p2[2] + lrad*r.uniform(.35, .56))
        _lobe(g, lobe_tip, (lrad*.72, lrad*.62, lrad*.57),
              pal[min(3, shade + (j % 3 == 1))], r, n=6, rings=3,
              rough=.18, heading=side_a, rise=.25)

    for j, (offset, height, width) in enumerate(((-.62, 7.95, 1.44), (.62, 8.51, 1.37))):
        _lobe(g, (lean_x*.8 + cos(ang0)*offset, lean_y*.75 + sin(ang0)*offset, height),
              (width, width*.90, 1.01), pal[2+j], r,
              n=8, rings=4, rough=.15, heading=ang0)


def tree(g, kind, variant):
    r = random.Random(35 * variant + 3222 + len(kind))
    pal = LEAVES[variant % 6]
    if kind == 'ginkgo':
        pal = LEAVES[3 if variant % 2 else 5]
    elif kind == 'willow':
        pal = LEAVES[4 if variant % 2 else 5]
    elif kind == 'platanus':
        pal = LEAVES[2 if variant % 2 else 0]
    elif kind == 'redbud':
        pal = LEAVES[6]

    start = len(g.v)
    if kind == 'bush':
        _build_bush(g, pal, r)
    elif kind == 'palm':
        _build_palm(g, r)
    elif kind == 'ginkgo':
        _build_ginkgo(g, pal, r, TRUNKS[variant % 4])
    elif kind == 'willow':
        _build_willow(g, pal, r, TRUNKS[variant % 4])
    else:
        _build_broadleaf(g, kind, pal, r, TRUNKS[variant % 4])
    _normalize_height(g, 1.0 if kind == 'bush' else 9.9, start)


class Nursery:
    def __init__(self, coll):
        self.coll = coll
        self.rng = random.Random(1951)
        self.cache = {}
        self.n = 0

    def plant(self, x, y, h, kind='broad', z=.01):
        r = self.rng
        variant = r.randrange(6)
        if kind == 'willow':
            variant %= 3
        if kind == 'palm':
            variant %= 2
        if kind == 'redbud':
            variant %= 2
        key = (kind, variant)
        if key not in self.cache:
            g = G()
            tree(g, kind, variant)
            me = make_mesh('苗圃_%s_%d' % key, g.v, g.f, g.c)
            if len(me.polygons):
                me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
                me.update()
            _apply_film_bump(me)
            self.cache[key] = me
        self.n += 1
        s = h / (1. if kind == 'bush' else 9.9)
        sy = s * r.uniform(.84, 1.06)
        name = {
            'willow': '垂柳',
            'broad': '阔叶乔木',
            'ginkgo': '银杏',
            'platanus': '香樟',
            'bush': '花灌木',
            'palm': '棕榈',
            'redbud': '紫叶李',
        }[kind]
        link(self.coll, name, self.cache[key], (x, y, z), r.random() * tau, (sy, sy, s))
