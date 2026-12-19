"""Install the campus car and swift cast in an open Blender 4.5 scene.

Set 60 fps, start frame 1 and end frame 10800, then call install(scene).
Frame 10801 is the return to t=0. The returned collection contains the editable
cast and installation counts. Saving the blend is the caller's responsibility.
"""

import importlib.util
from pathlib import Path
import re
import sys

import bpy
import numpy as np


def _load_bake():
    # Also works if the integrating script imports this module by file path.
    name = "_campus_blend_motion_bake"
    if name in sys.modules:
        return sys.modules[name]
    path = Path(__file__).with_name("blend_motion_bake.py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        # This installer and its checks write no __pycache__ into film/.
        exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


bake = _load_bake()
CAST_LABEL = "电影动模 · 车流与飞鸟"
ROUTE_LABELS = ("大件路", "民大路下穿", "宿舍区道路", "教学区道路", "南门")
VERSION = 1
CAR_MESH = re.compile(r"小汽车_([0-3])")
PARKED = re.compile(r"(?:小汽车|下穿道车辆)(?:\.\d+)?")
AXLE_Y = .799
HALF_LENGTH, HALF_WIDTH = 2.220, .930


def _collection(parent, name):
    child = bpy.data.collections.new(name)
    parent.children.link(child)
    return child


def _object(collection, name, data):
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    return obj


def _new_action(obj, name):
    action = bpy.data.actions.new(name)
    slot = action.slots.new(id_type="OBJECT", name=name)
    layer = action.layers.new("烘焙关键帧")
    strip = layer.strips.new(type="KEYFRAME")
    return action, slot, strip.channelbag(slot, ensure=True)


def _bind(obj, action, slot):
    animation = obj.animation_data_create()
    animation.action = action
    animation.action_slot = slot


def _simple_curve(bag, path, frames, values):
    curve = bag.fcurves.new(path)
    points = curve.keyframe_points
    points.add(len(frames))
    points.foreach_set("co", np.column_stack((frames, values)).ravel())
    for point in points:
        point.interpolation = "CONSTANT"
    curve.update()


def _control_points(frames, values, velocity, tolerance, cuts):
    """Fit error-bounded cubic Hermite segments to the numerical samples."""
    keep = [0, *cuts, len(frames) - 1]
    pending = list(zip(keep, keep[1:]))
    while pending:
        a, b = pending.pop()
        if b - a <= 1:
            continue
        dt = frames[b] - frames[a]
        u = (frames[a + 1:b] - frames[a]) / dt
        h = u * u * (3. - 2. * u)
        fit = (values[a] * (1. - h) + values[b] * h
               + dt * (velocity[a] * u * (1. - u)**2 + velocity[b] * u**2 * (u - 1.)))
        errors = np.abs(fit - values[a + 1:b])
        worst = int(errors.argmax())
        if errors[worst] > tolerance:
            split = a + 1 + worst
            keep.append(split)
            pending.extend(((a, split), (split, b)))
    return np.array(sorted(keep))


def _curve(bag, path, index, frames, values, velocities, tolerance, repeat=None, cuts=()):
    selected = _control_points(frames, values, velocities, tolerance, cuts)
    frame, value, velocity = frames[selected], values[selected], velocities[selected]
    third = np.diff(frame) / 3.
    left = np.r_[third[0], third]
    right = np.r_[third, third[-1]]
    curve = bag.fcurves.new(path, index=index)
    points = curve.keyframe_points
    points.add(len(frame))
    points.foreach_set("co", np.column_stack((frame, value)).ravel())
    for point in points:
        point.interpolation = "BEZIER"
        point.handle_left_type = point.handle_right_type = "FREE"
    points.foreach_set("handle_left", np.column_stack((frame - left, value - left * velocity)).ravel())
    points.foreach_set("handle_right", np.column_stack((frame + right, value + right * velocity)).ravel())
    curve.update()
    if repeat:
        cycles = curve.modifiers.new("CYCLES")
        cycles.mode_before = repeat
        cycles.mode_after = repeat
    return len(selected)


def _mesh_subset(name, positions, source, polygons, origin=(0., 0., 0.)):
    used = sorted({i for poly in polygons for i in poly.vertices})
    indices = {old: new for new, old in enumerate(used)}
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([positions[i] - origin for i in used], (),
                     [tuple(indices[i] for i in poly.vertices) for poly in polygons])
    for mat in source.materials:
        mesh.materials.append(mat)
    for poly, original in zip(mesh.polygons, polygons):
        poly.material_index = original.material_index
        poly.use_smooth = original.use_smooth
    mesh.update()
    return mesh


def _find_prototypes(scene):
    sources = {}
    for obj in scene.objects:
        if obj.type != "MESH" or not PARKED.fullmatch(obj.name):
            continue
        match = CAR_MESH.fullmatch(obj.data.name)
        if match:
            sources[int(match.group(1))] = obj.data
    if set(sources) != {0, 1, 2, 3}:
        raise ValueError("The scene needs the four origin-centred 小汽车_0–3 templates")
    return sources


def _car_meshes(sources):
    bodies = {}
    wheels = {}
    for variant, source in sorted(sources.items()):
        positions = np.array([tuple(vert.co) for vert in source.vertices])
        wheel_mask = ((np.abs(positions[:, 1]) > .681) &
                      (np.hypot(np.abs(positions[:, 0]) - bake.AXLE,
                                positions[:, 2] - bake.WHEEL_RADIUS) < .323))
        body = []
        wheel_faces = {(x, y): [] for x in (-1, 1) for y in (-1, 1)}
        for poly in source.polygons:
            ids = list(poly.vertices)
            if wheel_mask[ids].all():
                x, y = np.sign(positions[ids[0], :2]).astype(int)
                wheel_faces[x, y].append(poly)
            else:
                body.append(poly)
        if not all(wheel_faces.values()):
            raise ValueError(f"Failed to separate the four tyres from {source.name}")
        bodies[variant] = _mesh_subset(f"车流 · 车身 {variant}", positions, source, body)
        if variant == 0:
            for side in (-1, 1):
                wheels[side] = _mesh_subset(f"车流 · 车轮 {side:+d}", positions, source,
                                           wheel_faces[1, side],
                                           (bake.AXLE, side * AXLE_Y, bake.WHEEL_RADIUS))
    return bodies, wheels


def _front_steering(centre, side):
    tangent = np.tan(centre)
    arm = 1. - side * AXLE_Y / (2. * bake.AXLE) * tangent
    angle = np.arctan2(tangent, arm)
    sensitivity = (1. + tangent**2) / (arm**2 + tangent**2)
    return angle, sensitivity


def _animate_car(collection, number, track, bodies, wheels):
    cue = track.cue
    name = f"{ROUTE_LABELS[cue.route]} · 车辆 {number:02d}"
    body = _object(collection, name, bodies[track.variant])
    body.rotation_mode = "XYZ"
    body["metal_lane"] = cue.lane
    body["metal_phase_m"] = cue.phase
    body["metal_paint"] = cue.variant
    body["loop_seconds"] = track.period
    frame = np.arange(1., track.period * 60. + 1.01, 2.)
    # For the two local streets the mirror actor takes over at the film seam.
    # Key that frame explicitly so decimation cannot give the pair two poses.
    cuts = (len(frame) // 2,) if track.period > bake.DURATION else ()
    sec = (frame - 1.) / 60.
    offset = .002
    values = track.evaluate(sec)
    velocity = (track.evaluate(sec + offset) - track.evaluate(sec - offset)) / (120. * offset)
    values[-1, :4] = values[0, :4]
    values[-1, 4] = values[0, 4] + track.timetable.loop.winding
    values[-1, 5] = values[0, 5]
    velocity[-1] = velocity[0]
    body.location = values[0, :3]
    body.rotation_euler = (0., values[0, 3], values[0, 4])
    action, slot, bag = _new_action(body, name + " · 行驶")
    count = 0
    channels = [("location", 0, .006), ("location", 1, .006), ("location", 2, .002),
                ("rotation_euler", 1, .0007), ("rotation_euler", 2, .0012)]
    for column, (path, index, tolerance) in enumerate(channels):
        repeat = "REPEAT_OFFSET" if column == 4 else "REPEAT"
        count += _curve(bag, path, index, frame, values[:, column], velocity[:, column],
                        tolerance, repeat, cuts)
    _bind(body, action, slot)

    rear_action, rear_slot, rear_bag = _new_action(body, f"{name} · 后轴")
    count += _curve(rear_bag, "rotation_euler", 1, frame, values[:, 6], velocity[:, 6],
                    .012, "REPEAT_OFFSET", cuts)
    for side in (-1, 1):
        word = "左" if side == 1 else "右"
        rear = _object(collection, f"{name} · 后{word}轮", wheels[side])
        front = _object(collection, f"{name} · 前{word}轮", wheels[side])
        for wheel, axle in ((rear, -1), (front, 1)):
            wheel.parent = body
            wheel.rotation_mode = "XYZ"
            wheel.location = (axle * bake.AXLE, side * AXLE_Y, bake.WHEEL_RADIUS)
            wheel.rotation_euler.y = values[0, 6]
        _bind(rear, rear_action, rear_slot)
        front_action, front_slot, front_bag = _new_action(front, front.name)
        steering, ratio = _front_steering(values[:, 5], side)
        front.rotation_euler.z = steering[0]
        count += _curve(front_bag, "rotation_euler", 1, frame, values[:, 6], velocity[:, 6],
                        .012, "REPEAT_OFFSET", cuts)
        count += _curve(front_bag, "rotation_euler", 2, frame, steering, ratio * velocity[:, 5],
                        .004, "REPEAT", cuts)
        _bind(front, front_action, front_slot)
    return count


def _linear(c):
    c = c / 255.
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055)**2.4


def _swift_mesh(vertices):
    raw = vertices["pos"].reshape(-1, 3, 3)
    colors = vertices["tint"].reshape(-1, 3, 4)[:, 0, :3]
    points, ids = np.unique(raw.reshape(-1, 3), axis=0, return_inverse=True)
    faces = ids.reshape((-1, 3)).copy()
    # The original shader draws both sides. Use consistently upward exterior
    # normals for the two mirrored wing membranes in the editable mesh.
    normal_z = np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0])[:, 2]
    flip = (np.arange(len(raw)) >= 192) & (normal_z < 0.)
    faces[flip] = faces[flip, ::-1]
    mesh = bpy.data.meshes.new("飞鸟 · 原版翼型与羽片")
    mesh.from_pydata(points.tolist(), (), faces.tolist())
    palette, material_ids = np.unique(colors, axis=0, return_inverse=True)
    for color in palette:
        rgb = tuple(map(_linear, color))
        material = bpy.data.materials.new("飞鸟 · " + "".join(f"{c:02X}" for c in color))
        material.diffuse_color = (*rgb, 1.)
        material.use_nodes = True
        bsdf = material.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.)
        bsdf.inputs["Roughness"].default_value = .68
        mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index", material_ids.astype(np.int32))
    mesh.update()
    return mesh


def _wing_nodes():
    tree = bpy.data.node_groups.new("飞鸟 · 肩翼与外翼变形", "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    inner = tree.interface.new_socket(name="肩翼角", in_out="INPUT", socket_type="NodeSocketFloat")
    outer = tree.interface.new_socket(name="外翼角", in_out="INPUT", socket_type="NodeSocketFloat")
    inner.description = "肩至腕的拍翼角，弧度"
    outer.description = "腕至翼尖的拍翼角，弧度"
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    group_in = tree.nodes.new("NodeGroupInput")
    group_out = tree.nodes.new("NodeGroupOutput")
    pos = tree.nodes.new("GeometryNodeInputPosition")
    separate = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(pos.outputs["Position"], separate.inputs[0])
    y = separate.outputs["Y"]

    def math_node(operation, a, b=None, location=(0, 0)):
        node = tree.nodes.new("ShaderNodeMath")
        node.operation = operation
        node.location = location
        for i, source in enumerate((a, b)):
            if isinstance(source, bpy.types.NodeSocket):
                tree.links.new(source, node.inputs[i])
            elif source is not None:
                node.inputs[i].default_value = source
        return node.outputs[0]

    width = math_node("ABSOLUTE", y, location=(-850, -280))
    side = math_node("SIGN", y, location=(-850, -540))

    def span(hinge, row):
        excess = math_node("SUBTRACT", width, hinge, (-650, row))
        return math_node("MAXIMUM", excess, 0., (-470, row))

    outer_span = span(.143, -470)
    inner_span = math_node("SUBTRACT", span(.028, -235), outer_span, (-290, -220))

    def offsets(ang, arm, row):
        rise = math_node("SINE", ang, location=(-270, row))
        reach = math_node("COSINE", ang, location=(-270, row - 175))
        reach = math_node("SUBTRACT", reach, 1., (-90, row - 175))
        return (math_node("MULTIPLY", rise, arm, (80, row)),
                math_node("MULTIPLY", reach, arm, (80, row - 175)))

    inner_z, inner_y = offsets(group_in.outputs[inner.name], inner_span, 400)
    outer_z, outer_y = offsets(group_in.outputs[outer.name], outer_span, 20)
    offset = tree.nodes.new("ShaderNodeCombineXYZ")
    reach = math_node("ADD", inner_y, outer_y, (280, -180))
    tree.links.new(math_node("MULTIPLY", side, reach, (460, -180)), offset.inputs["Y"])
    tree.links.new(math_node("ADD", inner_z, outer_z, (460, 130)), offset.inputs["Z"])
    set_pos = tree.nodes.new("GeometryNodeSetPosition")
    tree.links.new(group_in.outputs["Geometry"], set_pos.inputs["Geometry"])
    tree.links.new(offset.outputs[0], set_pos.inputs["Offset"])
    tree.links.new(set_pos.outputs["Geometry"], group_out.inputs["Geometry"])
    group_in.location = (-1060, 470)
    pos.location = (-1240, -290)
    separate.location = (-1060, -290)
    offset.location = (640, 130)
    set_pos.location = (820, 370)
    group_out.location = (1020, 370)
    return tree, inner.identifier, outer.identifier


def _animate_bird(collection, cue, mesh, group, inner, outer):
    name = f"{'晚霞鸟群' if cue.sunset else '湖畔飞鸟'} · {cue.index + 1:02d}"
    bird = _object(collection, name, mesh)
    bird.rotation_mode = "XYZ"
    bird["metal_cue_s"] = cue.beat
    modifier = bird.modifiers.new("肩翼与外翼", "NODES")
    modifier.node_group = group
    modifier[inner] = modifier[outer] = 0.
    path = modifier.path_from_id()

    # Outside the film's exact s=-7..10 interval, extend the same flight
    # smoothly at altitude. The short scale envelope prevents a visible pop
    # if an alternate camera can see one of the extended endpoints.
    start, stop = cue.beat - 8.5, cue.beat + 11.5
    frame = 1. + 60. * np.linspace(start, stop, 2401)
    sec = (frame - 1.) / 60.
    delta = .00025
    values = bake.bird_pose(cue, sec)
    velocities = (bake.bird_pose(cue, sec + delta) - bake.bird_pose(cue, sec - delta)) / (120. * delta)
    action, slot, bag = _new_action(bird, name + " · 飞行")
    count = 0
    channels = [("location", i, .0009) for i in range(3)]
    channels += [("rotation_euler", i, .0009) for i in range(3)]
    channels += [(f'{path}["{inner}"]', 0, .0018), (f'{path}["{outer}"]', 0, .0018)]
    for i, (rna, index, tolerance) in enumerate(channels):
        count += _curve(bag, rna, index, frame, values[:, i], velocities[:, i], tolerance)

    scale_frames = 1. + 60. * np.array([start, cue.beat - 7.1, cue.beat + 10.1, stop])
    scales = np.array([0., cue.size, cue.size, 0.])
    for i in range(3):
        count += _curve(bag, "scale", i, scale_frames, scales, np.zeros(4), .0001)
    for rna in ("hide_render", "hide_viewport"):
        _simple_curve(bag, rna, [1., scale_frames[0], scale_frames[-1]], [1., 0., 1.])
        count += 3
    bird.location = values[0, :3]
    bird.rotation_euler = values[0, 3:6]
    bird.scale = (0.,) * 3
    bird.hide_viewport = bird.hide_render = True
    _bind(bird, action, slot)
    return count


def _clashing_parked(scene, loops):
    samples = []
    for loop in loops:
        stations = np.arange(0., loop.total, .45)
        samples.append(loop.pose(stations))
    targets = np.concatenate(samples)
    conflicts = []
    for obj in scene.objects:
        if obj.type != "MESH" or not PARKED.fullmatch(obj.name) or not CAR_MESH.fullmatch(obj.data.name):
            continue
        if obj.hide_viewport and obj.hide_render:
            continue
        matrix = obj.matrix_world
        x, y, z = matrix.translation
        near = targets[(np.abs(targets[:, 0] - x) < 5.) & (np.abs(targets[:, 1] - y) < 5.)
                       & (np.abs(targets[:, 2] - z) < 1.25)]
        if not len(near):
            continue
        direction = matrix.to_quaternion().to_matrix().col[0]
        cos_a, sin_a = direction.xy.normalized()
        cos_b, sin_b = np.cos(near[:, 4]), np.sin(near[:, 4])
        along = np.abs(cos_a * cos_b + sin_a * sin_b)
        across = np.abs(cos_a * sin_b - sin_a * cos_b)
        dx, dy = near[:, 0] - x, near[:, 1] - y
        scale = matrix.to_scale()
        la, wa = HALF_LENGTH * abs(scale.x), HALF_WIDTH * abs(scale.y)
        lb, wb = HALF_LENGTH + .08, HALF_WIDTH + .08
        collision = ((np.abs(dx * cos_a + dy * sin_a) < la + lb * along + wb * across) &
                     (np.abs(dy * cos_a - dx * sin_a) < wa + wb * along + lb * across) &
                     (np.abs(dx * cos_b + dy * sin_b) < lb + la * along + wa * across) &
                     (np.abs(dy * cos_b - dx * sin_b) < wb + wa * along + la * across))
        if collision.any():
            conflicts.append(obj)
    return conflicts


def install(scene):
    """Install once into a 60 fps Blender scene and return the cast collection.

    Reads the original Metal cast only during installation. The resulting
    collection uses shared meshes, local Actions and one native geometry-node
    group. It uses no linked assets, texts, drivers, handlers, or external caches.
    """
    if (scene.frame_start, scene.frame_end, scene.render.fps) != (1, 10800, 60):
        raise ValueError("Set frame_start=1, frame_end=10800 and fps=60 before install(scene)")
    if abs(scene.render.fps_base - 1.) > .000001:
        raise ValueError("Set fps_base=1 for the film's 60 fps timebase")
    for child in scene.collection.children:
        if child.get("campus_motion_version") == VERSION:
            return child

    templates = _find_prototypes(scene)
    cues, birds, vertices = bake.read_cast()
    tracks = bake.car_tracks(cues)
    loops = dict.fromkeys(track.timetable.loop for track in tracks)
    conflicts = _clashing_parked(scene, loops)
    original_visibility = [(o, o.hide_render, o.hide_viewport) for o in conflicts]

    stores = (bpy.data.collections, bpy.data.objects, bpy.data.meshes, bpy.data.materials,
              bpy.data.actions, bpy.data.node_groups)
    existing = {item for store in stores for item in store}
    try:
        cast = bpy.data.collections.new(CAST_LABEL)
        traffic = _collection(cast, "车流")
        roads = [_collection(traffic, name) for name in ROUTE_LABELS]
        flights = _collection(cast, "飞鸟")
        flocks = [_collection(flights, name) for name in ("湖畔飞鸟", "晚霞鸟群")]
        bodies, wheels = _car_meshes(templates)
        count = 0
        for i, track in enumerate(tracks, 1):
            count += _animate_car(roads[track.cue.route], i, track, bodies, wheels)
        swift = _swift_mesh(vertices)
        geometry, inner, outer = _wing_nodes()
        for cue in birds:
            count += _animate_bird(flocks[int(cue.sunset)], cue, swift, geometry, inner, outer)

        cast["campus_motion_version"] = VERSION
        cast["cars"] = len(tracks)
        cast["birds"] = len(birds)
        cast["keyframes"] = count
        cast["loop_frame"] = 10801
        cast["hidden_parked"] = "\n".join(obj.name for obj in conflicts)
        scene.collection.children.link(cast)
        for obj in conflicts:
            obj.hide_render = True
            obj.hide_viewport = True
    except BaseException:
        for obj, hidden_render, hidden_viewport in original_visibility:
            if obj.hide_render != hidden_render:
                obj.hide_render = hidden_render
            if obj.hide_viewport != hidden_viewport:
                obj.hide_viewport = hidden_viewport
        bpy.data.batch_remove(ids={item for store in stores for item in store} - existing)
        raise
    return cast
