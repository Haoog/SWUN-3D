"""Procedural exterior finishes for the native Blender render."""

from math import isclose

import bpy


_LIBRARIES = ("图书馆南馆与钟塔 · ", "图书馆北馆 · ")
_SOUTH_FLANKS = ("群言堂 · ", "同辉堂 · ", "南区行政楼 · ", "双堂西侧过街连廊 · ")
_NORTH_WALLS = (
    "北区行政楼 · 东端", "北区行政楼 · 北立面", "北区行政楼 · 南立面",
    "北区行政楼 · 红砖楼体", "北区行政楼 · 行政楼屋面",
    "北区学术报告厅 · 博知堂 · 弧形红砖",
    "北区学术报告厅 · 博知堂西附楼", "北区学术报告厅 · 南弧墙",
    "北区学术报告厅 · 东门 · 暗色门厅",
)
_GATEHOUSES = ("南大门 · 东侧门房清水红砖", "南大门 · 西侧门房清水红砖")
_SQUARE = ("腾飞广场 · 灰石场地", "腾飞广场 · 北侧浅弧阶", "腾飞广场 · 门外广场")
_OFFICE_ROOF = ("南区行政楼 · 行政楼屋顶",)
_ROAD = ("校园 · 大件路文星段", "校园 · 校园道路", "校园 · 民大路两侧辅路", "远景路")

# Each code is audited against every user of the shared palette material.
# Prefixes also cover Blender's UTF-8 truncation of long part names.
_FINISHES = (
    ("brick", ("#A05745", "#89483B", "#985142", "#8D4639"), _LIBRARIES),
    ("brick", ("#AA5D49", "#995241"), _SOUTH_FLANKS),
    ("brick", ("#AC6251",), _NORTH_WALLS),
    # The gatehouse already has modeled bands. The North Hall shares clay
    # with the administration building and has curved wall sections.
    ("clay", ("#975448", "#82493F"), _GATEHOUSES),
    ("clay", ("#A15548", "#87493E"), _NORTH_WALLS),
    ("wall", ("#DAD4C7", "#CCC5B8"), _SOUTH_FLANKS),
    ("stone", ("#D9D7D1",), _LIBRARIES),
    ("stone", ("#ABA79E",), _SOUTH_FLANKS),
    ("stone", ("#A39F95",), ("北区学术报告厅 · 东门 · 六级石阶",)),
    ("stone", ("#BBBEB7", "#B8AEA8"), ("腾飞广场 · 旗台 · 石阶",)),
    ("paving", ("#C2C0B9", "#C9C7BF", "#B6B3AC", "#C0BEB7", "#C5C2BA",
                "#B0B0AE", "#A19E99", "#AAA9A3"), _SQUARE),
    ("roof", ("#949497",), _LIBRARIES),
    ("roof", ("#777770", "#797871"), _OFFICE_ROOF),
    ("asphalt", ("#57616A", "#525C62"), _ROAD),
    ("asphalt", ("#424D5B",), ("地形 · 民大路 · 下穿通道", "远景路")),
)

# metres^-1 for the two noise scales, then tint range, roughness range, bump metres.
_GRAIN = {
    "clay": (.81, 104., .86, 1.12, .71, .84, .0022),
    "wall": (.68, 136., .91, 1.07, .68, .82, .0014),
    "stone": (2.1, 114., .86, 1.12, .59, .76, .0016),
    "paving": (1.65, 83., .84, 1.12, .68, .81, .0023),
    "roof": (.26, 69., .85, 1.11, .73, .88, .0017),
    "asphalt": (.48, 66., .78, 1.13, .73, .87, .0023),
}
_GRAIN_INPUTS = ("Patch Scale", "Grain Scale", "Tint Low", "Tint High",
                 "Roughness Low", "Roughness High", "Relief")
_WEATHER_ROUGHNESS = frozenset(("#57616A", "#424D5B"))
_GROUP_TAG = "swun_exterior_v3"


def _node(tree, kind, x, y, label="", **properties):
    node = tree.nodes.new(kind)
    node.location = (x, y)
    if label:
        node.label = label
    for key, value in properties.items():
        setattr(node, key, value)
    return node


def _feed(tree, target, *values):
    """Set sockets from linked outputs or literals."""
    for socket, value in zip(target, values):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value


def _math(tree, x, y, operation, *values):
    node = _node(tree, "ShaderNodeMath", x, y, operation=operation)
    _feed(tree, node.inputs, *values)
    return node.outputs[0]


def _range(tree, x, y, value, low, high, start=0., stop=1., smooth=False):
    node = _node(tree, "ShaderNodeMapRange", x, y, clamp=True,
                 interpolation_type="SMOOTHERSTEP" if smooth else "LINEAR")
    _feed(tree, node.inputs, value, start, stop, low, high)
    return node.outputs["Result"]


def _mix(tree, x, y, mode, factor, a, b):
    node = _node(tree, "ShaderNodeMixRGB", x, y, blend_type=mode)
    _feed(tree, node.inputs, factor, a, b)
    return node.outputs[0]


def _noise(tree, x, y, position, scale, detail, label):
    node = _node(tree, "ShaderNodeTexNoise", x, y, label)
    _feed(tree, (node.inputs["Vector"], node.inputs["Scale"], node.inputs["Detail"]),
          position, scale, detail)
    return node.outputs["Fac"]


def _bump(tree, x, y, height, distance, strength):
    node = _node(tree, "ShaderNodeBump", x, y)
    _feed(tree, (node.inputs["Height"], node.inputs["Distance"], node.inputs["Strength"]),
          height, distance, strength)
    return node.outputs["Normal"]


def _group(title, key, inputs):
    tree = bpy.data.node_groups.new(title, "ShaderNodeTree")
    tree[_GROUP_TAG] = key
    for name, kind in (("Base Color", "Color"), *((name, "Float") for name in inputs)):
        tree.interface.new_socket(name=name, in_out="INPUT", socket_type="NodeSocket" + kind)
    for name, kind in (("Color", "Color"), ("Roughness", "Float"), ("Normal", "Vector")):
        tree.interface.new_socket(name=name, in_out="OUTPUT", socket_type="NodeSocket" + kind)
    return tree


def _grain_group():
    tree = _group("航空港 V3 · 石材与颗粒面层", "grain", _GRAIN_INPUTS)
    params = _node(tree, "NodeGroupInput", -960, -190).outputs
    position = _node(tree, "ShaderNodeNewGeometry", -960, 290).outputs["Position"]
    patch = _noise(tree, -720, 240, position, params["Patch Scale"], 1.3, "缓慢色差")
    grain = _noise(tree, -720, -150, position, params["Grain Scale"], 0., "细颗粒")
    variation = _math(tree, -480, 240, "MULTIPLY", patch, .75)
    variation = _math(tree, -270, 240, "MULTIPLY_ADD", grain, .25, variation)
    tint = _range(tree, -50, 260, variation, params["Tint Low"], params["Tint High"])
    color = _mix(tree, 190, 300, "MULTIPLY", 1., params["Base Color"], tint)
    roughness = _range(tree, -30, -10, grain, params["Roughness Low"], params["Roughness High"])
    normal = _bump(tree, -30, -320, grain, params["Relief"], .29)
    _feed(tree, _node(tree, "NodeGroupOutput", 450, 270).inputs, color, roughness, normal)
    return tree


def _brick_group():
    tree = _group("航空港 V3 · 清水红砖", "brick", ())
    base = _node(tree, "NodeGroupInput", -1280, 720).outputs["Base Color"]
    geo = _node(tree, "ShaderNodeNewGeometry", -1280, 230).outputs
    z = _node(tree, "ShaderNodeSeparateXYZ", -1060, 570)
    _feed(tree, z.inputs, geo["Position"])
    # Project along the actual horizontal tangent. Even a rotated planar
    # facade gets the same metre pitch, independent of its mesh bounds.
    tangent = _node(tree, "ShaderNodeVectorMath", -1050, 280, operation="CROSS_PRODUCT")
    _feed(tree, tangent.inputs, (0., 0., 1.), geo["True Normal"])
    unit = _node(tree, "ShaderNodeVectorMath", -850, 280, operation="NORMALIZE")
    _feed(tree, unit.inputs, tangent.outputs["Vector"])
    span = _node(tree, "ShaderNodeVectorMath", -650, 280, operation="DOT_PRODUCT")
    _feed(tree, span.inputs, geo["Position"], unit.outputs["Vector"])
    coords = _node(tree, "ShaderNodeCombineXYZ", -430, 340)
    _feed(tree, coords.inputs, span.outputs["Value"], z.outputs["Z"])

    direction = _node(tree, "ShaderNodeSeparateXYZ", -1050, -100)
    _feed(tree, direction.inputs, geo["True Normal"])
    slope = _math(tree, -830, -105, "ABSOLUTE", direction.outputs["Z"])
    wall = _range(tree, -600, -110, slope, 1., 0., .15, .62, smooth=True)
    brick = _node(tree, "ShaderNodeTexBrick", -220, 490, "240 × 70 mm · 半砖错缝",
                  offset=.5, offset_frequency=2)
    values = {
        "Vector": coords.outputs[0], "Color1": (.84, .87, .90, 1.),
        "Color2": (1.03, 1.025, 1.02, 1.), "Mortar": (1.04, 1.16, 1.23, 1.),
        "Scale": 1., "Mortar Size": .003, "Mortar Smooth": .0014,
        "Brick Width": .24, "Row Height": .07,
    }
    for name, value in values.items():
        _feed(tree, (brick.inputs[name],), value)

    age = _noise(tree, -840, -460, geo["Position"], .72, 1.8, "砖墙的缓慢色差")
    age_tint = _range(tree, -580, -460, age, .79, 1.09)
    foot = _range(tree, -340, -480, z.outputs["Z"], .87, 1., .06, 1.65, smooth=True)
    tone = _math(tree, -90, -390, "MULTIPLY", age_tint, foot)
    clay = _mix(tree, 50, 625, "MULTIPLY", 1., brick.outputs["Color"], tone)
    color = _mix(tree, 280, 625, "MULTIPLY", wall, base, clay)

    # The brick Fac is high in joints. Invert it so they sit below the faces.
    relief = _math(tree, 240, 200, "SUBTRACT", 1., brick.outputs["Fac"])
    strength = _math(tree, 25, -60, "MULTIPLY", wall, .27)
    normal = _bump(tree, 460, 130, relief, .0035, strength)
    variation = _math(tree, 260, -325, "MULTIPLY", age, .11)
    roughness = _math(tree, 485, -210, "MULTIPLY_ADD", variation, wall, .72)
    _feed(tree, _node(tree, "NodeGroupOutput", 730, 515).inputs, color, roughness, normal)
    return tree


def _plain_bsdf(material):
    if not material.use_nodes or material.library or material.override_library:
        return None
    tree = material.node_tree
    if len(tree.nodes) != 2 or len(tree.links) != 1 or tree.animation_data or material.animation_data:
        return None
    shader = tree.nodes.get("Principled BSDF")
    output = tree.nodes.get("Material Output")
    if not shader or shader.type != "BSDF_PRINCIPLED" or not output or output.type != "OUTPUT_MATERIAL":
        return None
    link = tree.links[0]
    if link.from_node != shader or link.to_socket != output.inputs["Surface"]:
        return None
    if tuple(shader.inputs["Base Color"].default_value) != tuple(material.diffuse_color):
        return None
    expected = {"Roughness": .72, "Specular IOR Level": .26,
                "Metallic": 0., "Transmission Weight": 0., "Emission Strength": 0.,
                "Coat Weight": 0., "Alpha": 1.}
    if not all(isclose(shader.inputs[k].default_value, v, abs_tol=1e-6) for k, v in expected.items()):
        return None
    return shader


def install():
    """Install eligible finishes once. Return the names of materials changed."""
    candidates = {}
    for finish, codes, prefixes in _FINISHES:
        for code in codes:
            material = bpy.data.materials.get(code)
            if material is not None:
                shader = _plain_bsdf(material)
                if shader is not None:
                    candidates[material] = finish, prefixes, shader
    if not candidates:
        return ()

    groups = {group[_GROUP_TAG]: group for group in bpy.data.node_groups if _GROUP_TAG in group}
    users = bpy.data.user_map(subset=tuple(candidates))
    modified = []
    for material, (finish, prefixes, shader) in candidates.items():
        owners = users.get(material)
        if not owners or not all(isinstance(mesh, bpy.types.Mesh) and mesh.name.startswith(prefixes)
                                 for mesh in owners):
            continue
        key = "brick" if finish == "brick" else "grain"
        if key not in groups:
            groups[key] = _brick_group() if key == "brick" else _grain_group()
        tree = material.node_tree
        detail = _node(tree, "ShaderNodeGroup", shader.location.x - 280, shader.location.y,
                       "航空港 V3 · 外装面层")
        detail.node_tree = groups[key]
        detail.width = 215
        base = shader.inputs["Base Color"].default_value[:]
        if finish == "asphalt":
            # The gate photo shows a more neutral mineral aggregate than the viewport palette.
            r, g, b, alpha = base
            gray = .2126 * r + .7152 * g + .0722 * b
            base = tuple(.57 * channel + .43 * gray for channel in (r, g, b)) + (alpha,)
        detail.inputs["Base Color"].default_value = base
        if key == "grain":
            for name, value in zip(_GRAIN_INPUTS, _GRAIN[finish]):
                detail.inputs[name].default_value = value
        tree.links.new(detail.outputs["Color"], shader.inputs["Base Color"])
        tree.links.new(detail.outputs["Normal"], shader.inputs["Normal"])
        # blend_sky.ground() drives the default value of this exact socket.
        if material.name not in _WEATHER_ROUGHNESS:
            tree.links.new(detail.outputs["Roughness"], shader.inputs["Roughness"])
        modified.append(material.name)
    return tuple(modified)
