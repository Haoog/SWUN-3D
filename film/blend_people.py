"""Install the SWUN film's editable Blender cast into the active campus scene.

Set 60 fps and range 1–10800 before calling install(scene). Frame 10801 is
the loop endpoint. Installation reads the existing film cache. The saved
scene only uses local meshes, armatures, Actions and NLA. NumPy is bundled
with Blender. No pre-bake, renderer, or third-party package is required.
"""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / 'work' / 'film'
COLLECTION = '电影人物 · 离线动画'
VERSION = 1
NLA_FIRST = -1
NLA_LAST = 10803


def _load_kinematics():
    # Load the sibling by absolute path even when the host script uses an
    # importlib spec. Compile the source in memory to avoid writing .pyc.
    name = '_swun_blend_people_bake'
    path = HERE / 'blend_people_bake.py'
    mod = module_from_spec(spec_from_file_location(name, path))
    previous = sys.modules.get(name)
    sys.modules[name] = mod
    try:
        exec(compile(path.read_bytes(), str(path), 'exec'), mod.__dict__)
    finally:
        if previous is None:
            del sys.modules[name]
        else:
            sys.modules[name] = previous
    return mod


kin = _load_kinematics()

_PACKED_VERTEX = np.dtype([
    ('xyz', '<f4', 3), ('rgb', 'u1', 3), ('kind', 'u1'), ('normal', 'i1', 3), ('tag', 'u1'),
])


def _read_cast():
    """Read only the moving cast rows and the small training geometry ranges."""
    names = json.loads((CACHE / 'names.json').read_text(encoding='utf-8'))
    draws = np.fromfile(CACHE / 'd.bin', dtype='<u4').reshape(-1, 4)
    models = np.fromfile(CACHE / 'i.bin', dtype='<f4').reshape(-1, 20)
    if len(names) != len(draws):
        raise ValueError('The film draw names and ranges describe different packs')
    routes, drills, balls, sports_meshes = [], [], [], {}
    with np.load(CACHE / 'people.npz', allow_pickle=False) as cache:
        templates = {i: tuple(cache[key + str(i)] for key in 'pcj') for i in range(8, 16)}
    with (CACHE / 'v.bin').open('rb') as vertices:
        for name, (start, size, first, count) in zip(names, draws):
            family = int(models[first, 3])
            if family not in (10, 11, 15, 16):
                continue
            rows = models[first:int(first)+int(count)]
            if family in (10, 11):
                variant = int(name.rsplit('_', 1)[-1])
                pos, rgb, tag = templates[variant]
                if size != pos.size//3 or (len(pos), 3) != rgb.shape or (len(pos),) != tag.shape:
                    raise ValueError(f'Incompatible film geometry for {name}')
                routes.extend((int(first)+i, kin.Route.from_row(variant, row)) for i, row in enumerate(rows))
            else:
                vertices.seek(int(start)*_PACKED_VERTEX.itemsize)
                raw = np.fromfile(vertices, dtype=_PACKED_VERTEX, count=int(size)).reshape(-1, 3)
                if len(raw)*3 != size:
                    raise ValueError(f'Incomplete film geometry for {name}')
                sports_meshes[name] = (raw['xyz'], raw['rgb'][:, 0], raw['tag'][:, 0], raw['normal'])
                if family == 15:
                    drills.extend((int(row[16]), int(row[17]), float(row[12]), name) for row in rows)
                else:
                    balls.extend((int(row[16]), name) for row in rows)
    expected = {(g, i) for g, drill in enumerate(kin.DRILLS) for i in range(len(drill.spots))}
    if (not any(not r.running for _, r in routes) or not any(r.running for _, r in routes)
            or {(g, i) for g, i, _, _ in drills} != expected
            or {g for g, _ in balls} != set(range(len(kin.DRILLS)))):
        raise ValueError('The film pack is missing part of the moving cast')
    return routes, templates, sorted(drills), sorted(balls), sports_meshes


def _group(parent, name):
    collection = bpy.data.collections.new(name)
    parent.children.link(collection)
    return collection


def _linear(color):
    f = color / 255
    return f / 12.92 if f <= .04045 else ((f+.055)/1.055)**2.4


def _material(rgb, materials):
    material = materials.get(rgb)
    if material is None:
        name = '人物 · #' + ''.join(f'{v:02X}' for v in rgb)
        color = tuple(_linear(v) for v in rgb) + (1.,)
        material = bpy.data.materials.new(name)
        material.diffuse_color = color
        material.use_nodes = True
        shader = material.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = color
        shader.inputs['Roughness'].default_value = .72
        shader.inputs['Specular IOR Level'].default_value = .26
        materials[rgb] = material
    return material


def _mesh(name, pos, rgb, tag, materials, *, shift=None, normals=None):
    # Weld by both bind position and deformation tag. The same coordinate on
    # two different rigid sections must still be two independent vertices.
    flat = np.column_stack((pos.reshape(-1, 3), np.repeat(tag, 3)))
    vertices, indices = np.unique(flat, axis=0, return_inverse=True)
    xyz = vertices[:, :3]
    if shift is not None:
        xyz = xyz - np.asarray(shift, dtype=np.float32)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(xyz.tolist(), [], indices.reshape(-1, 3).tolist())
    colors, palette = np.unique(rgb, axis=0, return_inverse=True)
    for row in colors:
        mesh.materials.append(_material(tuple(map(int, row)), materials))
    mesh.polygons.foreach_set('material_index', palette.astype(np.int32))
    if normals is not None:
        mesh.polygons.foreach_set('use_smooth', np.ones(len(pos), dtype=bool))
        mesh.normals_split_custom_set(normals.reshape(-1, 3).astype(np.float32)/127.)
    mesh.update()
    # Each of these source triangles is already validated by the film asset
    # generator. Keep polygon order for per-face colour and split normals.
    return mesh, vertices[:, 3].astype(np.uint8)


class _Skin:
    def __init__(self, mesh, tags):
        self.mesh = mesh
        self.tags = tags
        self.prototype = None

    def link(self, rig, collection):
        if self.prototype is None:
            obj = bpy.data.objects.new(rig.name + ' · 网格', self.mesh)
            for tag in np.unique(self.tags):
                group = obj.vertex_groups.new(name=kin.BONES[int(tag)].name)
                group.add(np.flatnonzero(self.tags == tag).tolist(), 1., 'REPLACE')
            obj.modifiers.new('动作骨架', 'ARMATURE').use_deform_preserve_volume = False
            self.prototype = obj
        else:
            obj = self.prototype.copy()
            obj.name = rig.name + ' · 网格'
        obj.parent = rig
        obj.modifiers['动作骨架'].object = rig
        collection.objects.link(obj)
        return obj


def _make_armature(collection, view_layer):
    previous = view_layer.objects.active
    armature = bpy.data.armatures.new('人物 · 共用骨架')
    armature.display_type = 'STICK'
    template = bpy.data.objects.new('人物 · 骨架模板', armature)
    collection.objects.link(template)
    view_layer.update()
    view_layer.objects.active = template
    try:
        bpy.ops.object.mode_set(mode='EDIT')
        for tag, bind in kin.BONES.items():
            bone = armature.edit_bones.new(bind.name)
            bone.head, bone.tail = bind.head, bind.tail
            bone.use_deform = tag != 14
            if bind.parent:
                bone.parent = armature.edit_bones[kin.BONES[bind.parent].name]
        bpy.ops.object.mode_set(mode='OBJECT')
    finally:
        if template.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        bpy.data.objects.remove(template, do_unlink=True)
        view_layer.objects.active = previous
    return armature


def _rig(collection, name, armature, scale):
    obj = bpy.data.objects.new(name, armature)
    obj.rotation_mode = 'XYZ'
    obj.scale = (scale,)*3
    collection.objects.link(obj)
    return obj


def _key_indices(frames, values, error):
    """Bound per-channel error from piecewise-linear pruning."""
    if len(frames) < 3 or error <= 0:
        return np.arange(len(frames))
    keep = [0, len(frames)-1]
    pending = [(0, len(frames)-1)]
    while pending:
        a, b = pending.pop()
        if b-a < 2:
            continue
        u = (frames[a+1:b]-frames[a])/(frames[b]-frames[a])
        diff = np.abs(values[a+1:b]-(values[a]+u*(values[b]-values[a])))
        i = int(diff.argmax())
        if diff[i] > error:
            k = a+1+i
            keep.append(k)
            pending.extend(((a, k), (k, b)))
    return np.array(sorted(keep))


def _write_keys(curve, frames, values, *, interpolation='LINEAR', error=0, cut=None, cycle=False):
    frames, values = np.asarray(frames), np.asarray(values)
    if cut is None:
        indices = _key_indices(frames, values, error)
    else:
        split = int(np.searchsorted(frames, cut, side='right'))
        left = _key_indices(frames[:split], values[:split], error)
        right = _key_indices(frames[split:], values[split:], error)
        indices = np.r_[left, split+right]
    selected = frames[indices]
    points = curve.keyframe_points
    points.add(len(indices))
    points.foreach_set('co', np.column_stack((selected, values[indices])).astype(np.float32).ravel())
    for point, frame in zip(points, selected):
        point.interpolation = 'CONSTANT' if frame == cut else interpolation
    curve.update()
    if cycle:
        curve.modifiers.new(type='CYCLES')


class _Curves:
    def __init__(self, name):
        self.action = bpy.data.actions.new(name)
        self.slot = self.action.slots.new(id_type='OBJECT', name=name)
        layer = self.action.layers.new('动画')
        self.bag = layer.strips.new(type='KEYFRAME').channelbag(self.slot, ensure=True)

    def curve(self, path, channel, frames, values, *, group='', **options):
        curve = self.bag.fcurves.new(path, index=channel)
        if group:
            action_group = self.bag.groups.get(group) or self.bag.groups.new(group)
            curve.group = action_group
        _write_keys(curve, frames, values, **options)

    def bind(self, obj):
        data = obj.animation_data_create()
        data.action = self.action
        data.action_slot = self.slot

    def clip(self, obj, name, times, source_times, *, cut=None):
        data = obj.animation_data_create()
        tracks = data.nla_tracks
        track = tracks.new(prev=tracks[-1]) if tracks else tracks.new()
        track.name = name
        strip = track.strips.new(name, NLA_FIRST, self.action)
        if strip.action_slot != self.slot:
            raise RuntimeError(f'NLA failed to bind the only Action slot for {name}')
        strip.blend_type = 'REPLACE'
        strip.extrapolation = 'NOTHING'
        strip.use_auto_blend = False
        strip.frame_end = NLA_LAST
        strip.use_animated_time = True
        strip.use_animated_time_cyclic = True
        _strip_curve(strip, 'strip_time', times, source_times, cut=cut)
        return strip


def _strip_curve(strip, property_name, frames, values, **options):
    # Creating the strip fcurve requires one insertion before bulk population.
    strip.keyframe_insert(data_path=property_name, frame=float(frames[0]))
    curve = next(fc for fc in strip.fcurves if fc.data_path == property_name)
    curve.keyframe_points.clear()
    _write_keys(curve, frames, values, **options)


class _PoseWriter:
    """Convert the shader's absolute rigid matrices to editable local bone poses."""

    def __init__(self, armature):
        self.rest = {tag: armature.bones[bone.name].matrix_local.copy() for tag, bone in kin.BONES.items()}
        self.parent_bind = {}
        for tag, bone in kin.BONES.items():
            inverse = self.rest[tag].inverted()
            self.parent_bind[tag] = inverse @ self.rest[bone.parent] if bone.parent else inverse

    def channels(self, poses, tags):
        values = np.empty((len(poses), len(tags), 7))
        previous = {}
        for sample, pose in enumerate(poses):
            posed = {}
            for tag, (head, basis) in pose.items():
                mx = (basis @ self.rest[tag].to_3x3()).to_4x4()
                mx.translation = head
                posed[tag] = mx
            for column, tag in enumerate(tags):
                parent = kin.BONES[tag].parent
                target = posed[parent].inverted() @ posed[tag] if parent else posed[tag]
                local = self.parent_bind[tag] @ target
                q = local.to_quaternion()
                if tag in previous and q.dot(previous[tag]) < 0:
                    q.negate()
                previous[tag] = q
                values[sample, column] = (*local.translation, *q)
        return values

    def animate(self, curves, frames, poses, tags):
        values = self.channels(poses, tags)
        for column, tag in enumerate(tags):
            name = kin.BONES[tag].name
            path = f'pose.bones["{name}"]'
            for i, axis in enumerate(values[:, column, :3].T):
                # Rigid pivots often already coincide with the child's rest
                # location. Keep only offsets that carry animation.
                if np.max(np.abs(axis)) > 2.e-6:
                    curves.curve(path+'.location', i, frames, axis, group=name, error=.00004)
            for i, axis in enumerate(values[:, column, 3:].T):
                curves.curve(path+'.rotation_quaternion', i, frames, axis, group=name, error=.00007)


def _gait_curves(writer):
    phases = np.linspace(0, 1, 161)
    frames = phases * kin.CYCLE_FRAMES
    clips = {}
    for key, run, holding, tags in (
        ('步行', False, False, range(1, 15)),
        ('跑步', True, False, range(1, 14)),
        ('撑伞 · 左臂', False, True, (10, 11)),
    ):
        curves = _Curves('人物 · ' + key)
        writer.animate(curves, frames, [kin.gait(p, run, holding) for p in phases], tuple(tags))
        clips[key] = curves
    return clips


def _motion(obj, route, gait):
    left, right = route.root_samples()
    frames = np.r_[left, right]
    cut = route.cut*kin.FPS+1
    xy_yaw = route.roots((frames-1)/kin.FPS)
    obj.location.z = route.origin[2]
    root = _Curves(obj.name + ' · 位移')
    if not route.running and abs(route.origin[1]-122.)<4.:
        # The granite centre strip links the two stair banks of the paifang.
        z = route.origin[2]+.375*np.clip((5.24-np.abs(xy_yaw[:,0]-517.))/3.20,0.,1.)
        root.curve('location', 2, frames, z, group='位移', cut=cut, error=.00045, cycle=True)
    for i, data in enumerate(xy_yaw[:, :2].T):
        root.curve('location', i, frames, data, group='位移', cut=cut, error=.00065, cycle=True)
    root.curve('rotation_euler', 2, frames, xy_yaw[:, 2], group='位移', cut=cut, error=.00022, cycle=True)
    root.bind(obj)
    domain = (NLA_FIRST, 1, cut, cut+kin.CUT_OFFSET, kin.LAST_FRAME, NLA_LAST)
    source = tuple(route.phase_frame((frame-1)/kin.FPS) for frame in domain)
    gait.clip(obj, gait.action.name, domain, source, cut=cut)
    return domain, source, cut


def _wet_edge(phase, lo, hi):
    rising = lo < 50
    for _ in range(36):
        middle = (lo+hi)/2
        if kin.umbrella_state(middle, phase)[3] == rising:
            hi = middle
        else:
            lo = middle
    return (lo+hi)/2*kin.FPS+1


def _umbrella(rig, collection, mesh, phase, hold, timing):
    domain, source, cut = timing
    strip = hold.clip(rig, '撑伞 · 湿度过渡', domain, source, cut=cut)
    strip.use_animated_influence = True

    times = np.arange(38.5, 69.001, 1/30)
    frames = times*kin.FPS+1
    states = np.asarray([kin.umbrella_state(t, phase)[:3] for t in times])
    _strip_curve(strip, 'influence', frames, states[:, 0], error=.001)

    obj = bpy.data.objects.new(rig.name + ' · 伞', mesh)
    obj.parent = rig
    obj.parent_type = 'BONE'
    obj.parent_bone = kin.BONES[14].name
    length = rig.data.bones[obj.parent_bone].length
    # Bone-parent transforms are based at the tail. The model's origin is
    # at the handle (bone head), where both opening axes should pivot.
    obj.matrix_parent_inverse = Matrix.Translation((0, -length, 0))
    collection.objects.link(obj)
    curves = _Curves(obj.name + ' · 开合')
    for axis, column in enumerate((1, 1, 2)):
        curves.curve('scale', axis, frames, states[:, column], group='伞骨', error=.001)
    show = _wet_edge(phase, 38.5, 46)
    hide = _wet_edge(phase, 60, 69)
    for prop in ('hide_render', 'hide_viewport'):
        # Insert the three visibility switches as Boolean keys. The extra
        # end point makes the 180-second editing range visible in the editor.
        curves.curve(prop, 0, (1, show, hide, kin.LAST_FRAME), (1, 0, 1, 1), interpolation='CONSTANT')
    curves.bind(obj)


def _clock_frames(drill, rate):
    events = [spot.send for spot in drill.spots]
    events += [spot.send+spot.flight for spot in drill.spots]
    dense = [np.arange(max(0, t-.47), min(t+.23, drill.period), 1/kin.FPS) for t in events]
    return np.unique(np.round(np.concatenate(([0., drill.period], np.arange(0, drill.period, 1/rate),
                                              events, *dense)), 8))


def _repeat(curves, obj, drill):
    domain = (NLA_FIRST, 1, kin.LAST_FRAME, NLA_LAST)
    # Any whole drill periods can be added since the action uses cyclic time.
    first = (drill.period-drill.epoch % drill.period)*kin.FPS
    # Both endpoints must have the same fractional frame after the NLA's
    # float32 storage and modulo. Use the precision of its largest time key.
    first = round(first*1024)/1024
    source = tuple(first+frame-1 for frame in domain)
    curves.clip(obj, '传球 · 循环', domain, source)


def _football(collection, armature, writer, drills, balls, geometry, materials):
    skins, ball_meshes, sweeps = {}, {}, []
    for group, index, scale, name in drills:
        drill = kin.DRILLS[group]
        skin = skins.get(name)
        if skin is None:
            pos, rgb, tag, _ = geometry[name]
            skin = skins[name] = _Skin(*_mesh(name, pos, rgb, tag, materials))
        rig = _rig(collection, f'传球{"东" if group == 0 else "西"}组 · {index+1:02d}', armature, scale)
        rig.location.z = .105
        skin.link(rig, collection)
        times = _clock_frames(drill, 30)
        frames = times*kin.FPS
        body, poses = zip(*(kin.training_at(group, index, time, scale) for time in times))
        root_xy = np.array([b.point for b in body])
        root_yaw = np.unwrap([b.yaw for b in body])
        curves = _Curves(rig.name + ' · 动作')
        writer.animate(curves, frames, poses, tuple(range(1, 14)))
        for i, xyz in enumerate(root_xy.T):
            curves.curve('location', i, frames, xyz, group='位移', error=.0003)
        curves.curve('rotation_euler', 2, frames, root_yaw, group='位移', error=.00024)
        _repeat(curves, rig, drill)
        sweeps.append((.105, root_xy))

    for group, name in balls:
        drill = kin.DRILLS[group]
        mesh = ball_meshes.get(name)
        if mesh is None:
            pos, rgb, tag, normals = geometry[name]
            mesh, _ = _mesh(name, pos, rgb, tag, materials, normals=normals)
            ball_meshes[name] = mesh
        obj = bpy.data.objects.new(f'足球 · {"东" if group == 0 else "西"}组', mesh)
        obj.rotation_mode = 'QUATERNION'
        obj.location.z = .105+kin.BALL_RADIUS
        collection.objects.link(obj)
        times = _clock_frames(drill, 60)
        frames = times*kin.FPS
        values = []
        previous = None
        for t in times:
            point, q = kin.ball_at(drill, t)
            if previous is not None and q.dot(previous) < 0:
                q.negate()
            values.append((*point, *q))
            previous = q
        values = np.asarray(values)
        curves = _Curves(obj.name + ' · 滚动')
        for i, axis in enumerate(values[:, :2].T):
            curves.curve('location', i, frames, axis, group='球心', error=.0004)
        for i, axis in enumerate(values[:, 2:].T):
            curves.curve('rotation_quaternion', i, frames, axis, group='滚动', error=.00012)
        _repeat(curves, obj, drill)
    return sweeps


def _region(route):
    x, y, _ = route.origin
    if route.running:
        return '南田径场 · 跑步' if y == 0 else '北田径场 · 跑步'
    if abs(y-122) < 4:
        return '民大路'
    if x > 580 and -190 < y < -55:
        return '南门与钟塔'
    if 315 < x < 355 and -85 < y < -10:
        return '梦云湖'
    return '校园步道'


def _overlapping_statics(scene, sweeps):
    margin = .78
    statics = [obj for obj in scene.objects if obj.type == 'MESH' and obj.name.startswith('行人')
               and obj.data.name.startswith('行人_') and not obj.hide_render]
    if not statics:
        return []
    positions = np.array([obj.matrix_world.translation for obj in statics])
    hits = set()
    for z, xy in sweeps:
        lo = xy.min(axis=0)-margin
        hi = xy.max(axis=0)+margin
        candidates = np.flatnonzero(((positions[:, :2] >= lo) & (positions[:, :2] <= hi)).all(axis=1)
                                    & (np.abs(positions[:, 2]-z) <= .36))
        for i in candidates:
            if i in hits:
                continue
            delta = xy-positions[i, :2]
            if np.min(np.einsum('ij,ij->i', delta, delta)) < margin**2:
                hits.add(i)
    return [statics[i] for i in sorted(hits)]


def install(scene):
    """Add the film cast once and return its Blender collection.

    Call with the destination scene active in Object Mode, after setting the
    timeline to 60 fps, start 1, end 10800. Existing static pedestrians within
    the swept walking/running lanes are hidden and remain editable.
    """
    if scene != bpy.context.scene or bpy.context.mode != 'OBJECT':
        raise ValueError('Activate the destination scene in Object Mode before installing the cast')
    if (scene.render.fps, scene.render.fps_base, scene.frame_start, scene.frame_end) != (60, 1., 1, 10800):
        raise ValueError('Set 60 fps (base 1), frame_start=1 and frame_end=10800 before installing the cast')
    existing = scene.collection.children.get(COLLECTION)
    if existing is not None:
        if existing.get('人物版本') == VERSION:
            return existing
        raise ValueError(f'A collection called {COLLECTION!r} is already linked to this scene')

    routes, templates, drills, balls, sports = _read_cast()
    view_layer = bpy.context.view_layer
    view_layer.update()
    data_types = (bpy.data.objects, bpy.data.collections, bpy.data.meshes,
                  bpy.data.armatures, bpy.data.actions, bpy.data.materials)
    previous = {obj.as_pointer() for seq in data_types for obj in seq}
    materials, skins, parasols, regions = {}, {}, {}, {}
    counts = Counter()
    route_sweeps = {}
    hidden = []
    collection = _group(scene.collection, COLLECTION)
    try:
        armature = _make_armature(collection, view_layer)
        writer = _PoseWriter(armature)
        gait = _gait_curves(writer)
        for variant, (pos, rgb, tag) in templates.items():
            body = tag != 14
            name = f'学生 · 款式 {variant:02d}'
            skins[variant] = _Skin(*_mesh(name, pos[body], rgb[body], tag[body], materials))
            if (~body).any():
                parasols[variant], _ = _mesh(name+' · 伞', pos[~body], rgb[~body], tag[~body], materials,
                                            shift=kin.HANDLE)
        for source_index, route in routes:
            region = _region(route)
            if region not in regions:
                regions[region] = _group(collection, region)
            target = regions[region]
            counts[region] += 1
            rig = _rig(target, f'{region} · {counts[region]:03d}', armature, route.scale)
            rig['电影实例'] = source_index
            skins[route.variant].link(rig, target)
            timing = _motion(rig, route, gait['跑步' if route.running else '步行'])
            if not route.running and route.phase > .134:
                _umbrella(rig, target, parasols[route.variant], route.phase, gait['撑伞 · 左臂'], timing)
            key = (route.family, route.origin, route.forward, route.length)
            if key not in route_sweeps:
                route_sweeps[key] = (route.origin[2], route.swept_xy())

        target = _group(collection, '南田径场 · 传球')
        player_sweeps = _football(target, armature, writer, drills, balls, sports, materials)
        for obj in _overlapping_statics(scene, [*route_sweeps.values(), *player_sweeps]):
            hidden.append((obj, obj.hide_render, obj.hide_viewport))
            obj.hide_render = obj.hide_viewport = True
        collection['人物版本'] = VERSION
        collection['步行'] = sum(not r.running for _, r in routes)
        collection['跑步'] = sum(r.running for _, r in routes)
        collection['撑伞'] = sum(not r.running and r.phase > .134 for _, r in routes)
        collection['传球球员'] = len(drills)
        collection['足球'] = len(balls)
        collection['隐藏冲突静态行人'] = len(hidden)
        scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    except Exception:
        for obj, render, viewport in hidden:
            obj.hide_render, obj.hide_viewport = render, viewport
        # Remove IDs allocated by this installation and restore the incoming
        # scene if a malformed asset or RNA failure interrupts the import.
        bpy.data.batch_remove([obj for seq in data_types for obj in seq if obj.as_pointer() not in previous])
        raise
    return collection
