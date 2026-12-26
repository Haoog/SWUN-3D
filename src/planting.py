"""Seeded tree nursery. Tree and shrub meshes are shared, never duplicated.

Note: `platanus` is retained as the historical key alias for 香樟 (Cinnamomum
camphora) so existing placement tables and cache keys remain unchanged.
"""
from math import cos, pi, sin, tau
import random
from mathutils import Vector
from geo import G, ball, link, make_mesh

# 720 summer-green campus palette: deep interior -> main -> mid/olive -> sunlit tip.
# Every green entry keeps G > .98R and G > 1.1B for atmosphere.js classify().
LEAVES = [
    ['#1E3B2B', '#2B5138', '#3C6642', '#6E8C4C', '#526D3C'],  # 0 unified 5-tone broad/camphor board
    ['#1E3B2B', '#2B5138', '#3C6642', '#6E8C4C', '#526D3C'],  # 1 warm olive slot in pal[4]
    ['#1E3B2B', '#2B5138', '#3C6642', '#6E8C4C', '#526D3C'],  # 2 camphor evergreen board
    ['#25442E', '#3C633B', '#567D42', '#76964E'],  # 3 ginkgo summer green (web handles autumn)
    ['#2A4C35', '#426B41', '#5E8448', '#5E8448', '#426B41'],  # 4 willow
    ['#1E3B2B', '#2B5138', '#3C6642', '#6E8C4C', '#526D3C'],  # 5 broad variant slot
    ['#4A2735', '#4A2735', '#633647', '#633647', '#4A2735'],  # 6 purple-leaf plum A
    ['#633647', '#633647', '#4A2735', '#633647', '#633647'],  # 7 purple-leaf plum B
]
TRUNKS = ['#54483B', '#61513E']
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


def _closed_spray(g, top, out_dir, drop_h, spread, width, color, rand, with_offshoot=False, steps=5, min_bottom=None):
    """Closed bowed/tapered drooping willow spray with irregular profile and optional offshoot tail."""
    ux, uy = out_dir
    pts = []
    radii = []
    wobble_x = rand.uniform(-0.18, 0.18)
    wobble_y = rand.uniform(-0.18, 0.18)
    bow = rand.uniform(0.8, 1.35)
    if min_bottom is not None:
        drop_h = min(drop_h, max(.5, top[2] - min_bottom))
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
        pal[0],
        r,
        n=6,
        rings=4,
        rough=0.10,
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
            pal[1 + (j % 2)],
            r,
            n=6,
            rings=4,
            rough=0.11,
            flat_bot=0.92,
        )
    # Upper asymmetric crown cap reaching ~1.0m
    _lobe(
        g,
        (r.uniform(-0.08, 0.08), r.uniform(-0.08, 0.08), 0.56),
        (r.uniform(0.42, 0.50), r.uniform(0.38, 0.48), 0.46),
        pal[2],
        r,
        n=7,
        rings=4,
        rough=0.10,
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
                col = palm_pal[min(2, shade_idx + (1 if sub_idx == 1 else 0))]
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


def _build_ginkgo(g, pal, r, trunk_col, lod='std'):
    if lod == 'lite':
        _build_lite_tree(g, pal, r, trunk_col, kind='ginkgo')
        return
    # Narrow ovate summer-green crown. First scaffold forks at 3.5-4.2m,
    # local crown radius stays near 2.8-3.2m at the 9.9m reference height.
    ww = r.uniform(1.12, 1.32)
    lean_x, lean_y = r.uniform(-.30, .30), r.uniform(-.26, .26)
    stem = [
        (0, 0, -.25), (lean_x*.08, lean_y*.08, ww),
        (lean_x*.32, lean_y*.36, 3.75), (lean_x*.60, lean_y*.64, 5.65),
        (lean_x*.86, lean_y*.86, 7.45), (lean_x, lean_y, 9.25),
    ]
    _loft_tube(g, stem, [.28, .235, .182, .132, .082, .032],
               [WHITEWASH, trunk_col, trunk_col, trunk_col, trunk_col], sides=6)

    azimuth = r.uniform(0, tau)
    shift = r.randrange(10)
    shape = r.uniform(.94, 1.06)
    tiers = (
        (3.80, 3, 1.95, 1.28, .90),
        (5.22, 3, 1.68, 1.18, .85),
        (6.62, 2, 1.30, 1.04, .76),
        (7.86, 2, .94, .90, .64),
    )
    for tier, (attach, count, reach, rise, size) in enumerate(tiers):
        for j in range(count):
            a = azimuth + tau * j / count + r.uniform(-.26, .26)
            dx, dy = cos(a), sin(a)
            h = attach + r.uniform(-.22, .24)
            x, y = lean_x * h / 8.6, lean_y * h / 8.6
            span = reach * shape * r.uniform(.90, 1.08)
            lift = rise * r.uniform(.90, 1.10)
            knee = (x + dx*span*.55, y + dy*span*.55, h + lift*.46)
            tip = (x + dx*span, y + dy*span, h + lift)
            _loft_tube(g, [(x, y, h), knee, tip],
                       [.095 - tier*.015, .056 - tier*.008, .024], trunk_col, sides=4)
            col = pal[1] if (j * 3 + tier * 7 + shift) % 10 < 7 else pal[2]
            lz = max(tip[2] + .08, 3.45 + size*.62*.86*1.3)
            _lobe(g, (tip[0], tip[1], lz), (size*1.12, size*.84, size*.62), col, r,
                  n=6, rings=3, rough=.09, flat_bot=.86, heading=a, rise=.30)
        azimuth += 1.12 + r.uniform(-.20, .20)

    for k, (ox, oy, oz) in enumerate(((-.42, .18, 5.75), (.40, -.22, 7.05))):
        _lobe(g, (ox, oy, oz), (1.06, .96, .84), pal[0], r,
              n=6, rings=3, rough=.09, flat_bot=.88, heading=azimuth + k)
    for k, (ox, oy, oz) in enumerate(((0.0, 0.0, 9.05), (.36, -.28, 8.72))):
        _lobe(g, (lean_x + ox, lean_y + oy, oz), (.62, .56, .54), pal[3], r,
              n=6, rings=3, rough=.09, flat_bot=.90, heading=azimuth + k*.8, rise=.22)


def _build_willow(g, pal, r, trunk_col):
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
    _loft_tube(g, trunk_pts, [0.26, 0.21, 0.17, 0.12, 0.085, 0.05], trunk_col, sides=6)

    n_limbs = 8
    ang0 = r.uniform(0, tau)
    for j in range(n_limbs):
        a = ang0 + tau * j / n_limbs + r.uniform(-0.22, 0.22)
        ca, sa = cos(a), sin(a)
        reach = r.uniform(2.05, 2.67)
        z_start = r.uniform(4.1, 5.1)
        z_mid = z_start + r.uniform(1.6, 2.3)
        z_end = z_mid + r.uniform(-.16, .59)
        p0 = (lean_x * 0.72, lean_y * 0.72, z_start)
        p1 = (lean_x * 0.75 + ca * reach * 0.52, lean_y * 0.75 + sa * reach * 0.52, z_mid)
        p2 = (lean_x * 0.75 + ca * reach, lean_y * 0.75 + sa * reach, z_end)
        _loft_tube(g, [p0, p1, p2], [0.095, 0.068, 0.036], trunk_col, sides=5)

        # Upper umbrella foliage lobe anchoring the sprays (dampened adjacent hue shift)
        lrad = r.uniform(1.25, 1.60)
        lcx, lcy, lcz = p2[0] * 0.92, p2[1] * 0.92, p2[2] + 0.35
        _lobe(
            g,
            (lcx, lcy, lcz),
            (lrad * 1.16, lrad * 1.08, lrad * 0.68),
            pal[1 + (j % 2)],
            r,
            n=6,
            rings=3,
            rough=0.09,
            flat_bot=0.78,
            heading=a,
            rise=-.12,
        )

        # 2-3 bowed drooping sprays per limb with canopy bottom >= 3.2m.
        n_sprays = 2
        for s_idx in range(n_sprays):
            su = a + (s_idx - (n_sprays - 1) * .5) * .46 + r.uniform(-.16, .16)
            rad_off = r.uniform(.32, .74) * lrad
            sx = lcx + cos(su) * rad_off
            sy = lcy + sin(su) * rad_off
            sz = lcz + r.uniform(-0.12, 0.12)
            drop_h = r.uniform(1.6, 3.4)
            _closed_spray(
                g,
                (sx, sy, sz),
                (cos(su), sin(su)),
                drop_h=drop_h,
                spread=r.uniform(.28, .62),
                width=r.uniform(.20, .34),
                color=pal[1 + (j + s_idx) % 3],
                rand=r,
                with_offshoot=False,
                steps=4,
                min_bottom=3.55,
            )

    # Dark inner dome + softer mid crown reaching ~9.9m
    _lobe(
        g,
        (lean_x * 0.8, lean_y * 0.8, 8.15),
        (2.25, 2.05, 1.45),
        pal[1],
        r,
        n=7,
        rings=4,
        rough=0.10,
        flat_bot=.86,
    )


def _build_broadleaf(g, kind, pal, r, trunk_col, lod='std'):
    if lod == 'lite':
        _build_lite_tree(g, pal, r, trunk_col, kind=kind)
        return
    is_camphor = kind == 'platanus'
    is_plum = kind == 'redbud'
    ww = r.uniform(1.12, 1.34)
    lean_x = r.uniform(-0.35, 0.35)
    lean_y = r.uniform(-0.28, 0.28)

    if is_camphor:
        trunk_pts = [
            (0.0, 0.0, -0.25),
            (lean_x * 0.12, lean_y * 0.12, ww),
            (lean_x * 0.40, lean_y * 0.40, 3.05),
            (lean_x * 0.70, lean_y * 0.64, 5.45),
            (lean_x * 0.84, lean_y * 0.78, 7.05),
        ]
        trunk_radii = [0.29, 0.235, 0.175, 0.112, 0.058]
    else:
        trunk_pts = [
            (0.0, 0.0, -0.25),
            (lean_x * 0.14, lean_y * 0.14, ww),
            (lean_x * 0.44, lean_y * 0.44, 3.10),
            (lean_x * 0.72, lean_y * 0.68, 5.35),
            (lean_x * 0.85, lean_y * 0.80, 6.95),
        ]
        trunk_radii = [0.25, 0.205, 0.152, 0.098, 0.052]
    _loft_tube(g, trunk_pts, trunk_radii, [WHITEWASH, trunk_col, trunk_col, trunk_col], sides=6)

    n_limbs = 7 if is_plum else (8 if (is_camphor and r.random() < .65) or (not is_camphor and r.random() < .45) else 7)
    rad_base = 1.66 if is_camphor else (1.38 if is_plum else 1.58)

    ang0 = r.uniform(0, tau)
    shift = r.randrange(10)
    spread = r.uniform(.92, 1.05)
    for j in range(n_limbs):
        t = j / max(1, n_limbs - 1)
        a = ang0 + tau * j / 2.618 + r.uniform(-0.41, 0.41)
        ca, sa = cos(a), sin(a)
        z_attach = 3.02 + 1.42 * t
        z_tip = 4.88 + 2.52 * t + r.uniform(-0.16, 0.18)
        reach = rad_base * spread * (1.0 - 0.26 * (t ** 2.0)) * r.uniform(0.88, 1.10)
        ax = lean_x * 0.78 * min(1.0, max(0.25, (z_attach - 1.35) / 4.30))
        ay = lean_y * 0.72 * min(1.0, max(0.25, (z_attach - 1.35) / 4.30))
        p0 = (ax, ay, z_attach)
        p1 = (ax + ca * reach * 0.53, ay + sa * reach * 0.53, z_attach + (z_tip-z_attach)*.62)
        p2 = (ax + ca * reach, ay + sa * reach, z_tip)
        _loft_tube(g, [p0, p1, p2], [0.098 * (1.0 - 0.38 * t), 0.056, 0.025], trunk_col, sides=4)

        # One large flat umbrella lobe per limb; 70% pal[1] / 30% pal[2].
        rx = r.uniform(1.88, 2.14) if not is_plum else r.uniform(1.55, 1.85)
        ry = r.uniform(1.58, 1.84) if not is_plum else r.uniform(1.35, 1.62)
        rz = r.uniform(1.02, 1.28) if not is_plum else r.uniform(.88, 1.05)
        lz = max(z_tip + .22, 3.48 + rz * .88 * 1.3)
        col = pal[1] if (j + shift) % 10 < 7 else pal[2]
        _lobe(
            g,
            (p2[0] - ca*.18, p2[1] - sa*.18, lz),
            (rx, ry, rz),
            col,
            r,
            n=7, rings=4, rough=r.uniform(.08, .10),
            heading=a, rise=.12, flat_bot=.88,
        )

    # Two inner core big lobes in pal[0] plus one lower backlit lobe in pal[0].
    core_specs = (
        (ang0 + .8, .46, 6.05, (2.30, 1.96, 1.30), 7, 4),
        (ang0 + 3.9, .42, 6.72, (2.24, 1.92, 1.28), 7, 4),
        (ang0 + 2.3, 1.28, 4.86, (2.12, 1.80, 1.04), 6, 3),
    )
    for a, dist, z, radii, nn, rings in core_specs:
        lz = max(z, 3.45 + radii[2] * .86 * 1.3)
        _lobe(g, (lean_x*.6 + cos(a)*dist, lean_y*.6 + sin(a)*dist, lz),
              radii, pal[0], r, n=nn, rings=rings, rough=.09,
              flat_bot=.86, heading=a, rise=.08)

    # Three staggered outer silhouette infill lobes (n=6, rings=3).
    for j, a_off in enumerate((.35, 2.42, 4.58)):
        a = ang0 + a_off + r.uniform(-.18, .18)
        rr = r.uniform(2.05, 2.38) * spread
        z = r.uniform(5.35, 6.95)
        rx, ry, rz = (2.44, 2.06, 1.14) if not is_plum else (1.36, 1.18, .88)
        lz = max(z, 3.45 + rz * .87 * 1.3)
        col = pal[4] if (j + shift) % 3 != 0 else pal[2]
        _lobe(g, (cos(a)*rr, sin(a)*rr, lz), (rx, ry, rz), col, r,
              n=6, rings=3, rough=.09, flat_bot=.87, heading=a, rise=.10)

    # Three lower-mid canopy fill lobes give mature crowns fuller volume.
    for j, a_off in enumerate((1.25, 3.45, 5.62)):
        a = ang0 + a_off + r.uniform(-.15, .15)
        rr = r.uniform(1.72, 2.05) * spread
        z = r.uniform(4.35, 5.05)
        radii = (1.66, 1.42, .90) if not is_plum else (1.14, 1.00, .72)
        _lobe(g, (cos(a)*rr, sin(a)*rr, z), radii,
              pal[(j + shift) % 3], r, n=6, rings=3, rough=.10,
              flat_bot=.86, heading=a, rise=.08)

    # Only the small sunlit crown tips use pal[3].
    for j, (off, height) in enumerate(((-.48, 8.72), (.52, 8.95))):
        a = ang0 + j * 2.6
        _lobe(g, (lean_x*.85 + cos(a)*abs(off), lean_y*.8 + sin(a)*abs(off), height),
              (1.68, 1.45, .78) if not is_plum else (1.05, .92, .62), pal[3], r,
              n=6, rings=3, rough=.09, flat_bot=.90, heading=ang0, rise=.12)


def _build_lite_tree(g, pal, r, trunk_col, kind='broad'):
    # 1 trunk (3 segments, 5 sides) + 3 fork stubs + 7 flat n=6/rings=3 lobes.
    # Exact count: 17 + 3*7 + 7*18 = 164 polygons, 36 + 3*16 + 7*24 = 252 triangles.
    ww = r.uniform(1.12, 1.34)
    lx, ly = r.uniform(-.22, .22), r.uniform(-.18, .18)
    _loft_tube(
        g,
        [(0.0, 0.0, -0.25), (lx*.15, ly*.15, ww), (lx*.42, ly*.42, 3.35), (lx*.68, ly*.68, 5.85)],
        [0.24, 0.195, 0.135, 0.062],
        [WHITEWASH, trunk_col, trunk_col],
        sides=5,
    )
    if kind == 'ginkgo':
        ring_h = (5.15, 5.55, 5.95, 6.35, 6.75, 7.15)
        ring_r = (1.42, 1.50, 1.40, 1.26, 1.12, .96)
        lobe_r = (1.42, 1.22, .98)
        top_z, top_r = 8.35, (1.28, 1.12, .95)
    elif kind == 'willow':
        ring_h = (4.95, 5.15, 5.45, 5.85, 6.25, 6.65)
        ring_r = (1.82, 1.95, 1.90, 1.72, 1.52, 1.30)
        lobe_r = (1.95, 1.72, 1.05)
        top_z, top_r = 8.05, (1.95, 1.75, 1.08)
    else:
        ring_h = (4.98, 5.22, 5.62, 6.02, 6.48, 6.92)
        ring_r = (1.72, 1.88, 1.92, 1.80, 1.56, 1.28)
        lobe_r = (2.02, 1.74, 1.08)
        top_z, top_r = 8.10, (1.88, 1.64, 1.10)

    a0 = r.uniform(0, tau)
    lobe_sites = []
    for j in range(6):
        a = a0 + tau * j / 6.0 + r.uniform(-.16, .16)
        rr = ring_r[j] * r.uniform(.94, 1.06)
        x, y = cos(a) * rr, sin(a) * rr
        z = ring_h[j] + r.uniform(-.10, .10)
        lobe_sites.append((x, y, z, lobe_r, a))

    for j in (0, 2, 4):
        x, y, z, _, _ = lobe_sites[j]
        zb = 4.35 + j * .22
        _loft_tube(g, [(lx*.45, ly*.45, zb), (x*.86, y*.86, z - .30)],
                   [.082, .032], trunk_col, sides=5)

    for j, (x, y, z, lr, a) in enumerate(lobe_sites):
        col = pal[0] if j in (0, 3) else (pal[1] if j in (1, 2, 5) else pal[2])
        lz = max(z, 3.45 + lr[2] * .87 * 1.3)
        _lobe(g, (x, y, lz), lr, col, r, n=6, rings=3,
              rough=.09, flat_bot=.87, heading=a, rise=.06)
    _lobe(g, (lx*.75, ly*.75, top_z), top_r, pal[1], r,
          n=6, rings=3, rough=.09, flat_bot=.90, heading=a0, rise=.05)


def tree(g, kind, variant, lod='std'):
    base_variant = variant % 100 if lod == 'lite' else variant
    r = random.Random(35 * base_variant + 3222 + len(kind) + (7919 if lod == 'lite' else 0))
    if kind == 'ginkgo':
        pal = LEAVES[3]
    elif kind == 'willow':
        pal = LEAVES[4]
    elif kind == 'platanus':
        pal = LEAVES[2 if base_variant % 2 else 0]
    elif kind == 'redbud':
        pal = LEAVES[6 + (base_variant % 2)]
    elif kind == 'bush':
        pal = LEAVES[0 if base_variant % 2 == 0 else 5]
    elif kind == 'palm':
        pal = LEAVES[2]
    else:
        pal = LEAVES[base_variant % 3]

    start = len(g.v)
    if kind == 'bush':
        _build_bush(g, pal, r)
    elif kind == 'palm':
        _build_palm(g, r)
    elif kind == 'ginkgo':
        _build_ginkgo(g, pal, r, TRUNKS[base_variant % len(TRUNKS)], lod)
    elif kind == 'willow':
        if lod == 'lite':
            _build_lite_tree(g, pal, r, TRUNKS[base_variant % len(TRUNKS)], kind='willow')
        else:
            _build_willow(g, pal, r, TRUNKS[base_variant % len(TRUNKS)])
    else:
        _build_broadleaf(g, kind, pal, r, TRUNKS[base_variant % len(TRUNKS)], lod)
    _normalize_height(g, 1.0 if kind == 'bush' else 9.9, start)


_KIND_NAMES = {
    'willow': '垂柳',
    'broad': '阔叶乔木',
    'ginkgo': '银杏',
    'platanus': '香樟',
    'bush': '花灌木',
    'palm': '棕榈',
    'redbud': '紫叶李',
}


class Nursery:
    def __init__(self, coll):
        self.coll = coll
        self.rng = random.Random(1951)
        self.cache = {}
        self.mesh_info = {}
        self.n = 0

    def _base_variant(self, kind):
        r = self.rng
        variant = r.randrange(6)
        if kind == 'willow':
            variant %= 3
        elif kind == 'ginkgo':
            variant %= 4
        elif kind == 'palm':
            variant %= 2
        elif kind == 'redbud':
            variant %= 2
        return variant

    def mesh_for(self, kind, base_variant=0, lod='std'):
        if kind in ('palm', 'bush'):
            lod = 'std'
        base_variant = int(base_variant) % 6
        variant_id = 100 + base_variant if lod == 'lite' else base_variant
        key = (kind, variant_id, lod)
        if key not in self.cache:
            g = G()
            tree(g, kind, variant_id, lod)
            me = make_mesh('苗圃_%s_%d' % (kind, variant_id), g.v, g.f, g.c)
            if len(me.polygons):
                me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
                me.update()
            _apply_film_bump(me)
            self.cache[key] = me
            leaf_ids = {i for fi, face in enumerate(g.f) if g.c[fi] in _LEAF_HEXES for i in face}
            min_leaf_z = min((g.v[i][2] for i in leaf_ids), default=0.0)
            crown_r = max((hypot_xy(p[0], p[1]) for p in g.v if p[2] > 2.2), default=0.5)
            self.mesh_info[me.name] = {
                'polys': len(g.f),
                'tris': sum(max(0, len(face) - 2) for face in g.f),
                'min_leaf_z': min_leaf_z,
                'crown_r': crown_r,
                'lod': lod,
            }
        return self.cache[key]

    def info(self, mesh):
        info = self.mesh_info.get(mesh.name)
        if info is None:
            info = {
                'polys': len(mesh.polygons),
                'crown_r': max((hypot_xy(v.co.x, v.co.y) for v in mesh.vertices if v.co.z > 2.2), default=3.5),
            }
        return info

    def convert_lod(self, obj, lod='lite'):
        parts = obj.data.name.split('_')
        if len(parts) < 3 or parts[0] != '苗圃':
            return False
        kind = parts[1]
        try:
            var_id = int(parts[2].split('.')[0])
        except ValueError:
            var_id = 0
        base_variant = var_id % 100 if var_id >= 100 else var_id
        me = self.mesh_for(kind, base_variant, lod)
        if me == obj.data:
            return False
        old_info = self.info(obj.data)
        new_info = self.info(me)
        world_r = old_info['crown_r'] * max(abs(obj.scale.x), abs(obj.scale.y))
        xy = world_r / max(.05, new_info['crown_r'])
        obj.data = me
        obj.scale.x = xy
        obj.scale.y = xy
        return True

    def plant(self, x, y, h, kind='broad', z=.01, lod='std', spread=None):
        r = self.rng
        eff_lod = lod if kind in ('broad', 'platanus', 'ginkgo', 'willow', 'redbud') else 'std'
        base_variant = self._base_variant(kind)
        me = self.mesh_for(kind, base_variant, eff_lod)
        self.n += 1
        s = h / (1. if kind == 'bush' else 9.9)
        if spread is not None:
            xy = spread / max(.05, self.info(me)['crown_r'])
        else:
            xy = s * r.uniform(.95, 1.12)
        return link(self.coll, _KIND_NAMES[kind], me, (x, y, z), r.random() * tau, (xy, xy, s))


def hypot_xy(x, y):
    return (x * x + y * y) ** 0.5
