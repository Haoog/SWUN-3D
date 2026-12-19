"""Build two self-contained Z-up interiors and their offline viewer payloads.

Run from the project root with Blender in background mode. Every write lands
in work/rooms. The interior origins are at the centers of their walk bounds.
"""
from collections import defaultdict
from math import atan2, cos, hypot, isfinite, pi, radians, sin, tan
from pathlib import Path
from random import Random
import base64
import gzip
import json
import struct
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "rooms"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))

from geo import G, circle, collection, link, make_mesh, material, rgba

OAK = "#B98959"
OAK_EDGE = "#815A3C"
ASH = "#C6AB84"
ASH_EDGE = "#9C7C58"
PLASTER = "#E5DFD0"
CEILING = "#DBD8CB"
FRAME = "#46504D"
STEEL = "#565B56"
BRASS = "#A88454"
DEEP_GREEN = "#394F4A"
SAGE = "#627B6C"
DIFFUSER = "#FFF0CE"
PAPER = "#EFE3C7"
BOOKS = (
    "#536E6B", "#667F8E", "#486273", "#A78D71", "#BD9B65", "#C2AB8D",
    "#8A6859", "#975A49", "#7E4844", "#8E8564", "#7B876B", "#DDC9A4",
    "#B4B5A0", "#646262", "#53546C", "#838492",
)
WALK_WIDTH = 1.90
LECTURE_X = 8.10
LECTURE_Y = 8.80
LECTURE_CEILING = 4.94
ROW_START = -4.15
ROW_DEPTH = 1.55
ROW_COUNT = 7
RISER = 0.28


def box(g, x0, x1, y0, y1, z0, z1, color):
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
          (x1 - x0, y1 - y0, z1 - z0), color)


def clipped(g, center, size, corner, color, angle=0):
    """Cut the corners of the furniture edges that are visible at eye level."""
    x, y, z = center
    a, b, h = (n / 2 for n in size)
    u, v = cos(angle), sin(angle)
    outline = [(-a + corner, -b), (a - corner, -b), (a, -b + corner),
               (a, b - corner), (a - corner, b), (-a + corner, b),
               (-a, b - corner), (-a, -b + corner)]
    g.poly([(x + p*u - q*v, y + p*v + q*u) for p, q in outline],
           z - h, z + h, color)


def strip(g, p, q, width, bottom, top, color):
    dx, dy = q[0] - p[0], q[1] - p[1]
    g.box(((p[0]+q[0])/2, (p[1]+q[1])/2, (bottom+top)/2),
          (hypot(dx, dy), width, top-bottom), color, atan2(dy, dx))


def ordered(values):
    return [round(v, 5) for v in values]


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


class Room:
    def __init__(self, code, name, bounds, spawn, look, intro, seed):
        self.scene = bpy.context.scene
        self.scene.name = name
        self.scene["空间说明"] = intro
        self.rng = Random(seed)
        self.meta = dict(id=code, name=name, spawn=spawn, look=look, bounds=bounds,
                         blocks=[], steps=[], intro=intro)
        self.views = []
        self.prototypes = {}
        self.arch = collection("01 · 建筑与采光")
        self.items = collection("02 · 家具与设备")
        self.props = collection("03 · 日常陈设")
        self.outdoor = collection("04 · 窗外景观")
        self.rig = collection("05 · 机位与灯光")

    def block(self, *rect):
        self.meta["blocks"].append(ordered(rect))

    def step(self, *rect):
        self.meta["steps"].append(ordered(rect))

    def instance(self, name, prototype, model, position, angle=0, scale=(1, 1, 1),
                 coll=None):
        target = self.items if coll is None else coll
        if prototype not in self.prototypes:
            g = G(prefix=prototype)
            model(g)
            self.prototypes[prototype] = make_mesh(prototype, *g.parts[""])
        return link(target, name, self.prototypes[prototype], position, angle, scale)

    def camera(self, name, eye, target, fov):
        data = bpy.data.cameras.new(name)
        data.sensor_fit = "VERTICAL"
        data.lens = data.sensor_height / (2 * tan(radians(fov/2)))
        data.clip_start = .045
        data.clip_end = 190
        data.display_size = .22
        cam = link(self.rig, name, data, eye)
        aim(cam, target)
        if not self.views:
            self.scene.camera = cam
        self.views.append(dict(name=name, eye=eye, target=target, fov=fov))

    def area(self, name, p, q, watts, width, depth, color=(1, .96, .88)):
        data = bpy.data.lights.new(name, "AREA")
        data.shape = "RECTANGLE"
        data.energy = watts
        data.size = width
        data.size_y = depth
        data.color = color
        obj = link(self.rig, name, data, p)
        aim(obj, q)


def finish_materials():
    """Blender-only finish. A representative RGB stays in the web export."""
    for color, axis, amount, strength in (
        (OAK, (1.5, 59, 24), .18, .10),
        (ASH, (1.9, 63, 24), .14, .075),
        ("#A47E59", (1.9, 88, 21), .17, .09),
        ("#B39168", (1.9, 88, 21), .16, .09),
        ("#BC9B75", (1.9, 88, 21), .15, .08),
        ("#AA8965", (1.9, 88, 21), .14, .08),
        ("#B39070", (1.9, 88, 21), .14, .08),
        ("#B49F88", (6, 24, 12), .11, .10),
        (SAGE, (190, 190, 160), .14, .20),
        (DEEP_GREEN, (180, 180, 150), .12, .20),
        ("#929B91", (175, 175, 115), .16, .18),
        ("#9AA295", (165, 165, 115), .16, .18),
        ("#C3BBAA", (115, 115, 115), .14, .1),
        ("#CDC3B0", (110, 110, 110), .13, .1),
        ("#D2BDA4", (115, 115, 115), .10, .13),
        ("#39544D", (24, 37, 9), .09, .025),
    ):
        mat = material(color)
        if not mat.users:
            continue
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        shader = nodes.get("Principled BSDF")
        coordinate = nodes.new("ShaderNodeTexCoord")
        coordinate.location = (-820, 0)
        mapping = nodes.new("ShaderNodeVectorMath")
        mapping.operation = "MULTIPLY"
        mapping.inputs[1].default_value = axis
        mapping.location = (-640, 0)
        grain = nodes.new("ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value = 1
        grain.inputs["Detail"].default_value = 2
        grain.location = (-460, 0)
        links.new(coordinate.outputs["Object"], mapping.inputs[0])
        links.new(mapping.outputs["Vector"], grain.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-240, 180)
        rgb = mat.diffuse_color[:3]
        ramp.color_ramp.elements[0].position = .21
        ramp.color_ramp.elements[0].color = (*(c * (1-amount) for c in rgb), 1)
        ramp.color_ramp.elements[1].position = .79
        ramp.color_ramp.elements[1].color = (*(c * (1+amount) for c in rgb), 1)
        links.new(grain.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs[0], shader.inputs["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-200, -110)
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = .004
        links.new(grain.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs[0], shader.inputs["Normal"])

    for color, energy in ((DIFFUSER, 2.1), ("#F1E8D2", 1.55), ("#F1EFE2", .11),
                          ("#DB996B", .55)):
        mat = material(color)
        if mat.users:
            shader = mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Emission Color"].default_value = rgba(color)
            shader.inputs["Emission Strength"].default_value = energy
    for color, rough, metal in ((FRAME, .45, .28), (STEEL, .43, .32),
                                (BRASS, .33, .58), ("#B5B8B1", .38, .48)):
        mat = material(color)
        if mat.users:
            shader = mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Metallic"].default_value = metal
            shader.inputs["Roughness"].default_value = rough


def light_and_scene(room, lecture=False):
    scene = room.scene
    scene.unit_settings.system = "METRIC"
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 7
    scene.cycles.diffuse_bounces = 4
    scene.cycles.sample_clamp_indirect = 3
    scene.cycles.adaptive_threshold = .035
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = "//" + room.meta["id"] + "-render.png"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .10 if lecture else .05

    world = bpy.data.worlds.new("窗外 · 薄晴")
    world.use_nodes = True
    scene.world = world
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    background = nodes.get("Background")
    background.inputs["Strength"].default_value = .61
    texture = nodes.new("ShaderNodeTexCoord")
    axes = nodes.new("ShaderNodeSeparateXYZ")
    elevation = nodes.new("ShaderNodeMath")
    elevation.operation = "MULTIPLY"
    elevation.inputs[1].default_value = -1
    gradient = nodes.new("ShaderNodeValToRGB")
    gradient.color_ramp.elements[0].position = .0
    gradient.color_ramp.elements[0].color = (.56, .73, .90, 1)
    gradient.color_ramp.elements[1].position = .46
    gradient.color_ramp.elements[1].color = (.24, .54, .88, 1)
    rays = nodes.new("ShaderNodeLightPath")
    skylight = nodes.new("ShaderNodeMixRGB")
    skylight.inputs[1].default_value = (.70, .81, .87, 1)
    links.new(texture.outputs["Normal"], axes.inputs[0])
    links.new(axes.outputs["Z"], elevation.inputs[0])
    links.new(elevation.outputs[0], gradient.inputs[0])
    links.new(rays.outputs["Is Camera Ray"], skylight.inputs[0])
    links.new(gradient.outputs[0], skylight.inputs[2])
    links.new(skylight.outputs[0], background.inputs["Color"])

    sun = bpy.data.lights.new("窗向日光", "SUN")
    sun.energy = 2.15 if lecture else 2.45
    sun.angle = radians(4.6)
    sun.color = (1, .86, .70)
    south_x = -1 if lecture else 1
    aim(link(room.rig, "窗向日光", sun, (south_x * 23, 13, 16)), (0, -2, 0))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.clip_start = .045
                space.clip_end = 190
                space.region_3d.view_perspective = "CAMERA"


def window_bay(room, name, start, end, sill, head, ceiling, shade=0.0):
    """Build a true opening with deep reveals, twin frames and an operable sash."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    w = hypot(dx, dy)
    g = G(room.arch, name, origin=((start[0]+end[0])/2, (start[1]+end[1])/2, 0),
          angle=atan2(dy, dx))
    a = w/2
    pier = .23
    box(g, -a, a, -.10, .20, -.18, sill, PLASTER)
    box(g, -a, a, -.10, .20, head, ceiling+.13, PLASTER)
    for x in (-a+pier/2, a-pier/2):
        g.box((x, .05, (head+sill)/2), (pier, .30, head-sill), PLASTER)
        g.box((x, -.135, (head+sill)/2), (.055, .075, head-sill), ASH_EDGE)
    g.box((0, -.015, sill+.025), (w-.21, .44, .052), ASH)
    g.box((0, -.125, .073), (w, .053, .146), "#9D8A73")
    jambs = (-(a-pier), 0, a-pier)
    for x in jambs:
        g.box((x, .047, (sill+head)/2), (.064, .112, head-sill-.064), FRAME)
        g.box((x+.013, -.012, (sill+head)/2), (.022, .023, head-sill-.080), "#8D968D")
    for z in (sill+.069, sill+(head-sill)*.65, head-.06):
        g.box((0, .048, z), (w-2*pier+.065, .11, .060), FRAME)
    g.box((-.125, -.038, sill+.23), (.032, .053, .112), "#B5B8B1")
    g.box((.15, -.088, head-.13), (w-.57, .085, .095), "#CCD0C3")
    if shade:
        z0 = head-.17-shade
        box(g, -a+.28, a-.28, -.111, -.092, z0, head-.17, "#D5C7A7")
        g.box((0, -.111, z0), (w-.54, .04, .029), "#B4A98B")
    g.finish()


def door(g, x, y, z, angle, width=1.82, wood=ASH):
    """Solid leaves with a narrow dark vision panel and floor-level threshold."""
    u, v = cos(angle), sin(angle)

    def piece(offset, depth, height, size, color):
        g.box((x+u*offset-v*depth, y+v*offset+u*depth, z+height), size, color, angle)

    for dx in (-width/2, width/2):
        piece(dx, 0, 1.158, (.10, .18, 2.316), FRAME)
    piece(0, 0, 2.285, (width+.10, .18, .097), FRAME)
    piece(0, 0, .009, (width-.06, .19, .018), "#B5B8B1")
    for dx in (-width/4, width/4):
        piece(dx, .024, 1.13, (width/2-.024, .113, 2.23), wood)
        piece(dx, .084, 1.54, (.203, .017, .66), "#798680")
        piece(dx, .094, 1.54, (.157, .012, .612), "#485853")
        piece(dx, .082, .38, (width/2-.069, .014, .23), ASH_EDGE)
        hx = dx*.22
        piece(hx, .107, 1.02, (.067, .037, .147), "#A4A49A")
        piece(hx + (1 if dx > 0 else -1)*.069, .145, 1.04,
              (.137, .037, .031), FRAME)
        piece(dx, .095, 2.14, (.29, .053, .055), FRAME)


def linear_fixture(g, x, y, z, length, angle=0):
    g.box((x, y, z), (length, .146, .098), FRAME, angle)
    g.box((x, y, z-.054), (length-.075, .096, .026), DIFFUSER, angle)


def vent(g, x, y, z, angle=0):
    g.box((x, y, z), (.51, .235, .032), "#A3A398", angle)
    u, v = cos(angle), sin(angle)
    for k in range(-3, 4):
        g.box((x-v*k*.027, y+u*k*.027, z-.016), (.459, .010, .008),
              "#65746E", angle)


def shade_tree(g, seed):
    rng = Random(seed)
    g.beam((0, 0, 0), (.12, -.08, 3.85), .114, "#756559", n=8)
    for i in range(7):
        a = i*2.399
        dist = rng.uniform(.65, 1.46)
        p = (cos(a)*dist, sin(a)*dist, rng.uniform(3.25, 4.40))
        g.beam((.05, 0, rng.uniform(1.6, 2.4)), p, .05, "#806E5C", n=6)
        palette = ("#738D5F", "#829D69", "#5C805F", "#A4AC72", "#66896E")
        g.ell(p, (rng.uniform(.89, 1.43), rng.uniform(.87, 1.24),
                  rng.uniform(.83, 1.3)), palette[i % len(palette)], n=9, rings=5)
    g.ell((.09, -.03, 4.73), (1.30, 1.35, 1.11), "#8FA473", n=10, rings=5)


def landscape(room, lecture=False):
    """Low-poly framed scenery. Placement is local composition, not an address."""
    side = -1 if lecture else 1
    ground_z = -2.65 if lecture else -3.25
    g = G(room.outdoor, "窗景 · 草坡、步道与沿路建筑")
    box(g, -80, 80, -70, 100, ground_z-.65, ground_z, "#93A47A")
    for cx, cy, radius_x, radius_y, color in (
        (side*17.0, 10.0, 5.9, 19, "#9EAC80"),
        (side*30.0, 2.5, 6.8, 23, "#80996F"),
        (2, 24, 19.7, 4.4, "#A7B18B"),
    ):
        g.poly([(cx+radius_x*x, cy+radius_y*y) for x, y in circle(16)],
               ground_z+.007, ground_z+.012, color)
    strip(g, (side*12.9, -29), (side*17.15, 39), 2.68,
          ground_z+.029, ground_z+.071, "#D0C6AB")
    if not lecture:
        strip(g, (-31, 14.2), (13, 15.15), 2.13, ground_z+.031, ground_z+.081,
              "#D1C3A9")
    # Narrow curbs, paired benches and discreet garden luminaires.
    for distance in (12.2, 15.0):
        strip(g, (side*distance, -24), (side*(distance+3.63), 33), .106,
              ground_z+.073, ground_z+.145, "#B6AE9B")
    for at in (-4.7, 3.7, 12.15, 22):
        lx, ly = side*(12.8+(at+24)*.062), at
        g.cyl((lx, ly, ground_z+1.22), .051, 2.44, FRAME, n=8)
        g.box((lx+side*.14, ly, ground_z+2.44), (.43, .135, .075), FRAME)
        g.box((lx+side*.22, ly, ground_z+2.398), (.237, .094, .023), "#F1E8D2")
    for x, y in ((side*17.4, 3.7), (side*18.0, 13.1), (side*15.7, -6.8)):
        for d in (-.66, .66):
            g.box((x, y+d, ground_z+.22), (.37, .08, .44), FRAME)
        for d in (-.14, 0, .14):
            g.box((x+d, y, ground_z+.445), (.13, 1.67, .055), OAK)
            g.box((x+.22*side, y, ground_z+.615+d), (.065, 1.67, .122), OAK)

    masonry = "#A46C62" if lecture else "#B09D87"
    trim = "#E0D3BB"
    for bx, by, width, depth, count in (
        (side*33.1, -6.3, 5.1, 12.8, 2),
        (side*37.8, 13.7, 7.1, 18.4, 3),
        (side*14.8, 37.0, 21.4, 6.3, 2),
    ):
        z1 = ground_z + 2.85*count
        box(g, bx-width/2, bx+width/2, by-depth/2, by+depth/2, ground_z, z1, masonry)
        for level in range(count):
            z = ground_z+1.70+2.85*level
            for k in range(int(depth/1.85)):
                y = by-depth/2 + 1.03 + k*1.85
                fx = bx-side*(width/2+.018)
                g.box((fx, y, z), (.045, 1.34, 1.57), trim)
                g.box((fx-side*.032, y, z+.02), (.024, 1.17, 1.32), "#718B95")
                g.box((fx-side*.05, y-.12, z+.02), (.018, .044, 1.31), "#A6AEA5")
            if by > 25:
                for k in range(9):
                    x = bx-width/2+1.15+k*2.27
                    g.box((x, by-depth/2-.028, z), (1.26,.05,1.41), "#769194")
        g.box((bx, by, z1+.16), (width+.34, depth+.34, .32), trim)

    rng = Random(790 if lecture else 779)
    for i in range(43):
        y = rng.uniform(-16, 35)
        x = side*rng.uniform(16.9, 32)
        r = rng.uniform(.34, .91)
        g.ell((x, y, ground_z+r*.32), (r, r*.82, r*.62),
              ("#7F986F", "#6E916B", "#93A475")[i % 3], n=8, rings=4)
    g.finish()
    positions = [(side*15.9, -8.3), (side*17.2, -1.3), (side*18.75, 6.3),
                 (side*19.9, 13.2), (side*21.6, 20.8), (side*23.7, 27.8),
                 (side*25.8, -10.25), (side*27.5, 2.2), (side*27.8, 16.7),
                 (-7, 17.7), (.4, 19.3), (7.71, 20.3), (12.8, 24.8),
                 (-15, 23.8), (-4, 29.2)]
    if lecture:
        positions.extend([(-17.3, -14.1), (-21.1, -17.6), (-24.9, -21.4),
                          (-26.3, -14.3), (-32.3, -26.8), (-39.1, -31.4)])
    for i, (x, y) in enumerate(positions):
        size = rng.uniform(.84, 1.35)
        kind = i % 3
        room.instance(f"乔木 {i+1:02}", f"乔木 · 树冠 {kind+1}",
                      lambda g: shade_tree(g, 75+kind), (x, y, ground_z),
                      rng.uniform(-pi, pi), (size, size, size), coll=room.outdoor)


def reading_chair(g):
    for x in (-.204, .204):
        g.beam((x*1.13, -.185, .013), (x, -.155, .435), .021, FRAME)
        g.beam((x*1.14, .217, .013), (x, .17, .46), .023, FRAME)
        g.beam((x, .17, .44), (x*.94, .222, .767), .023, FRAME)
        for y in (-.185, .217):
            g.cyl((x*(1.13 if y < 0 else 1.14), y, .013), .024, .023, "#51524C", n=8)
        g.beam((x, -.151, .325), (x, .153, .325), .012, FRAME, n=6)
    clipped(g, (0, .013, .428), (.494, .445, .042), .044, OAK_EDGE)
    clipped(g, (0, .009, .458), (.480, .423, .050), .044, SAGE)
    clipped(g, (0, .228, .753), (.469, .055, .242), .025, DEEP_GREEN)
    clipped(g, (0, .191, .765), (.435, .04, .211), .018, SAGE)


def reading_table(g):
    clipped(g, (0, 0, .727), (3.95, 1.34, .067), .041, OAK_EDGE)
    clipped(g, (0, 0, .764), (3.96, 1.343, .026), .046, OAK)
    for x in (-1.775, 1.775):
        for y in (-.508, .508):
            g.beam((x, y, .022), (x*.982, y*.935, .70), .037, OAK_EDGE)
            g.cyl((x, y, .012), .037, .024, FRAME, n=8)
        g.box((x*.982, 0, .635), (.085, 1.052, .069), OAK_EDGE)
    for y in (-.484, .484):
        g.box((0, y, .672), (3.56, .046, .072), OAK)
    for x in (-.83, .83):
        clipped(g, (x, 0, .783), (.33, .091, .016), .013, FRAME)
        for off in (-.092, .018, .096):
            g.box((x+off, -.002, .791), (.039, .013, .004), "#A8AEA1")


def desk_lamp(g):
    g.cyl((-.03, .045, .016), .109, .030, DEEP_GREEN, n=16)
    g.cyl((-.03, .045, .036), .077, .013, BRASS, n=16)
    g.beam((-.03, .045, .04), (-.16, .045, .364), .016, BRASS)
    g.beam((-.16, .045, .364), (.038, .013, .416), .017, BRASS)
    g.ell((-.16, .045, .365), (.032, .024, .032), FRAME, n=8, rings=4)
    crown = ((.148, .318), (.097, .411), (.062, .439))
    verts = [(x*r+.041, y*r+.012, z) for r, z in crown for x, y in circle(16)]
    faces = [(j*16+i, j*16+(i+1)%16, (j+1)*16+(i+1)%16, (j+1)*16+i)
             for j in range(2) for i in range(16)]
    g.mesh(verts, faces+[tuple(range(32, 48))], DEEP_GREEN)
    g.cyl((.041, .012, .324), .143, .016, BRASS, n=16)
    g.cyl((.041, .012, .315), .127, .011, DIFFUSER, n=16)
    g.cyl((.040, .012, .456), .025, .037, BRASS, n=10)


def loose_paper(g, x, y, z, angle, cover, opened):
    u, v = cos(angle), sin(angle)
    if not opened:
        clipped(g, (x, y, z+.008), (.232, .285, .014), .01, cover, angle)
        clipped(g, (x, y, z+.020), (.211, .263, .018), .008, PAPER, angle)
        clipped(g, (x, y, z+.030), (.232, .285, .008), .01, cover, angle)
        g.box((x+v*.056, y-u*.056, z+.036), (.116, .025, .003), "#C7C0A7", angle)
        return

    def pt(a, b, h):
        return (x + a*u-b*v, y+a*v+b*u, z+h)

    clipped(g, (x, y, z+.004), (.429, .281, .008), .01, cover, angle)
    for side in (-1, 1):
        profile = ((0, .022), (.037, .038), (.104, .046), (.203, .026))
        verts = [pt(side*a, b, h) for a, h in profile for b in (-.132, .131)]
        for k in range(0, 6, 2):
            face = (k, k+2, k+3, k+1)
            if side < 0:
                face = tuple(reversed(face))
            g.mesh(verts, [face], PAPER if k < 4 else "#E4D6BC")
        g.mesh(verts+[pt(side*.203, b, .008) for b in (-.132, .131)],
               [(6, 8, 9, 7)], "#CDBE9E")
        for line in range(7):
            b = -.083+line*.025
            g.beam(pt(side*.052, b, .0435), pt(side*.102, b, .0470),
                   .0013, "#A19A87", n=4)
            g.beam(pt(side*.102, b, .0470), pt(side*(.177-line%3*.009), b,
                   .048-(.075-line%3*.009)*.202), .0013, "#A19A87", n=4)
    g.beam(pt(0, -.129, .022), pt(0, .13, .022), .0026, "#A99A81", n=5)


def thermos(g, x, y, z, color, h=.205):
    g.cyl((x, y, z+h/2), .035, h, color, n=12)
    g.cyl((x, y, z+h*.89), .037, .022, "#B5B8B1", n=12)
    g.cyl((x, y, z+h+.011), .032, .03, FRAME, n=12)


def plant(g):
    ring_low = [(.174*x, .174*y, .009) for x, y in circle(14)]
    ring_high = [(.228*x, .228*y, .407) for x, y in circle(14)]
    g.mesh(ring_low+ring_high, [(i, (i+1)%14, 14+(i+1)%14, 14+i)
                              for i in range(14)], "#A46E59")
    g.cyl((0, 0, .395), .229, .03, "#B1816A", n=14)
    g.cyl((0, 0, .411), .193, .013, "#62574C", n=14)
    for idx in range(11):
        angle = idx*2.399
        u, v = cos(angle), sin(angle)
        h = .58 + (idx%5)*.109
        d = .15 + (idx%4)*.104
        g.beam((0, 0, .412), (.6*d*u, .6*d*v, h), .007, "#778761", n=5)
        points = [(u*d*.40, v*d*.40, h-.027),
                  (u*d*.71-v*.112, v*d*.71+u*.112, h+.037),
                  (u*d*1.33, v*d*1.33, h-.056),
                  (u*d*.71+v*.10, v*d*.71-u*.10, h+.033),
                  (u*d*.82, v*d*.82, h+.051)]
        colors = ("#638365", "#798A60", "#547663", "#819C71")
        g.mesh(points, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], colors[idx % 4])


def shelf(room, name, position, angle, height, double=False):
    x, y = position
    width, depth = 2.78, .69 if double else .37
    g = G(room.items, name, origin=(x, y, 0), angle=angle)
    tiers = 5 if height > 1.8 else 3
    g.box((0, 0, .071), (width-.055, depth-.06, .142), OAK_EDGE)
    for dx in (-width/2+.029, 0, width/2-.029):
        g.box((dx, 0, (height+.114)/2), (.058, depth, height-.114), OAK)
    g.box((0, .0 if double else depth/2-.023, (height+.15)/2),
          (width-.096, .037, height-.15), ASH_EDGE)
    pitch = (height-.162)/tiers
    for tier in range(tiers+1):
        z = .149+tier*pitch
        g.box((0, 0, z), (width-.074, depth-.013, .035), ASH)
        g.box((0, -depth/2-.006, z), (width-.067, .013, .033), OAK_EDGE)
        if double:
            g.box((0, depth/2+.006, z), (width-.067, .013, .033), OAK_EDGE)
    g.group("书脊与纸页")
    for side in (-1, 1) if double else (-1,):
        for row in range(tiers):
            z0 = .167+row*pitch
            for start, end in ((-width/2+.084, -.044), (.042, width/2-.077)):
                cursor = start
                stop = end - room.rng.uniform(.12, .28)
                while cursor+.08 < stop:
                    w = room.rng.uniform(.033, .078)
                    h = room.rng.uniform(.158, min(.315, pitch-.036))
                    d = room.rng.uniform(.135, depth*.45 if double else .265)
                    front = side*(depth/2-room.rng.uniform(.020, .064))
                    center_y = front-side*d/2
                    col = room.rng.choice(BOOKS)
                    cx = cursor+w/2
                    g.box((cx, center_y, z0+h/2), (w, d, h), col)
                    g.box((cx, center_y-side*.025, z0+h+.001),
                          (w-.009, d-.058, .0035), PAPER)
                    if room.rng.random() < .68:
                        g.box((cx, front+side*.0016, z0+.045), (w*.60, .004, .029),
                              room.rng.choice(("#BEB594", "#D0C5AB", "#AA9C7C")))
                    cursor += w+room.rng.uniform(.006, .018)
                    if room.rng.random() < .07:
                        cursor += room.rng.uniform(.033, .090)
    g.finish()
    if abs(sin(angle)) > .9:
        width, depth = depth, width
    room.block(x-width/2-.024, y-depth/2-.024, x+width/2+.024, y+depth/2+.024)


def reading_shell(room):
    half_x, south, height = 10.20, -8.23, 4.42
    north = [(-10.20, 7.97), (-7.70, 8.32), (-5.15, 8.58),
             (-2.58, 8.74), (0, 8.80), (2.58, 8.74),
             (5.15, 8.58), (7.70, 8.32), (10.20, 7.97)]
    outline = [(-half_x-.13, south-.15), (half_x+.13, south-.15), *reversed(north)]
    g = G(room.arch, "扇形端厅 · 地面与墙体")
    g.poly(outline, -.19, -.012, "#A39684")
    g.poly([(-half_x, 7.76), (half_x, 7.76), *reversed(north)], -.010, 0, "#CDC3B0")
    box(g, -10.42, -10.18, south, 8.01, -.19, height+.17, PLASTER)
    box(g, -10.23, -.94, south-.20, south, -.19, height, PLASTER)
    box(g, .94, 10.31, south-.20, south, -.19, height, PLASTER)
    box(g, -.94, .94, south-.20, south, 2.26, height, PLASTER)
    box(g, 10.10, 10.35, south-.2, -7.53, -.19, height, PLASTER)
    door(g, 0, south-.024, 0, 0, width=1.85, wood=OAK)
    g.box((-9.11, south+.21, 1.17), (1.96, .43, 2.34), ASH_EDGE)
    for x in (-9.81, -9.36, -8.91, -8.46):
        g.box((x, south+.441, 1.18), (.427, .030, 2.17), ASH)
        g.box((x+.134, south+.462, 1.12), (.033, .018, .13), FRAME)
    room.block(-10.00, -7.96, -8.10, -7.77)
    g.box((-10.153, -.07, .078), (.090, 16.12, .153), "#A39077")
    for x in (-5.60, 5.60):
        g.box((x, south+.033, .077), (9.0, .089, .154), "#A39077")

    g.group("木地板与石质主通道")
    colors = ("#A47E59", "#B39168", "#BC9B75", "#AA8965", "#B39070")
    for left, right in ((-half_x, -1.43), (1.43, half_x)):
        count = 58
        depth = (7.76-south)/count
        for i in range(count):
            y = south+i*depth
            x = left
            while x < right-.006:
                end = min(right, x+room.rng.uniform(.92, 2.25))
                box(g, x+.002, end, y+.0016, y+depth-.0016,
                    -.010, 0, room.rng.choice(colors))
                x = end
    for i in range(4):
        x = -1.43+i*.715
        for j in range(15):
            y0 = south+j*((7.76-south)/15)
            y1 = south+(j+1)*((7.76-south)/15)
            box(g, x+.002, x+.713, y0+.002, y1-.002, -.010, 0,
                ("#C3BBAA", "#CDC3B0", "#D0C6B6")[(i+j*2) % 3])
    for side in (-1, 1):
        g.box((side*1.431, (south+7.76)/2, -.003), (.018, 7.76-south, .008), "#AA9172")
    g.finish()
    for i, (p, q) in enumerate(zip(north, north[1:])):
        window_bay(room, f"弧窗 {i+1:02}", p, q, .82, 3.75, height,
                   shade=(0, .27, .46, .12, 0, 0, .33, .69)[i])
    east_y = [-7.53, -5, -2.43, .16, 2.76, 5.37, 7.97]
    for i, (y0, y1) in enumerate(zip(east_y, east_y[1:])):
        window_bay(room, f"侧窗 {i+1:02}", (half_x, y1), (half_x, y0),
                   .83, 3.75, height, shade=(.63, .48, .19, .0, .33, .50)[i])

    g = G(room.arch, "顶棚 · 灯带、木格栅与送回风")
    roof = [(-half_x-.18, south-.18), (half_x+.16, south-.18),
            *((x*1.018, y+.11) for x, y in reversed(north))]
    g.poly(roof, height, height+.20, CEILING)
    for x in (-8.10, -5.85, -2.14, 2.14, 5.85, 8.1):
        g.box((x, -.043, 4.375), (.19, 16.16, .140), "#C8C1B1")
    for x in (-5.53, 5.53):
        for y in (-4.63, -.45, 3.73):
            g.box((x, y, 4.347), (5.35, 3.02, .129), "#BDAF99")
            for i in range(24):
                yy = y-1.4+i*.121
                g.box((x, yy, 4.25), (5.29, .056, .073),
                      ("#BD9B74", "#C6A37D", "#B48E68")[i % 3])
            for px in (x-1.08, x+1.08):
                for dy in (-.91, .91):
                    g.beam((px, y+dy, 4.239), (px, y+dy, 3.65), .012, FRAME, n=6)
                linear_fixture(g, px, y, 3.614, 2.4, pi/2)
            room.area("阅览桌上方柔光", (x, y, 3.57), (x, y, .2), 190, 3.8, 1.8)
    for y in (-5.56, -1.85, 1.84, 5.55):
        g.box((0, y, 4.37), (.77, 2.10, .108), "#CDC5B5")
        for x in (-.23, .23):
            linear_fixture(g, x, y, 4.272, 1.82, pi/2)
        for x in (-1.55, 1.55):
            vent(g, x, y+.72, 4.403)
        room.area("主通道反射照明", (0, y, 4.24), (0, y, 0), 116, 1.40, .65)
    for y in (-6.6, 6.36):
        g.cyl((0, y, 4.371), .11, .098, "#C9C5B7", n=16)
        g.cyl((0, y, 4.322), .082, .026, "#F1E8D2", n=16)
    g.finish()


def reading_furniture(room):
    g = G(room.props, "书桌 · 翻开的书、笔和水杯")
    for i, x in enumerate((-3.57, 3.57)):
        for j, y in enumerate((-4.75, -.82, 3.10)):
            room.instance(f"阅览桌 {i*3+j+1:02}", "白蜡木阅览桌", reading_table, (x, y, 0))
            room.block(x-2.013, y-1.37, x+2.013, y+1.37)
            for side in (-1, 1):
                for k, dx in enumerate((-1.27, 0, 1.27)):
                    pull = room.rng.uniform(0, .11)
                    cy = y+side*(.988+pull)
                    a = room.rng.uniform(-.13, .13)+(pi if side < 0 else 0)
                    room.instance(f"阅览椅 {i}{j}{side:+}{k}", "木钢阅览椅", reading_chair,
                                  (x+dx, cy, 0), a)
                    if room.rng.random() < .52:
                        bx, by = x+dx+room.rng.uniform(-.14, .10), y+.386*side
                        loose_paper(g, bx, by, .778, a+.14,
                                    room.rng.choice(BOOKS), opened=(k+j+i) % 3 != 0)
                        g.beam((bx+.18, by-.069, .790), (bx+.23, by+.042, .790),
                               .005, "#5F625B", n=6)
                    if room.rng.random() < .26:
                        thermos(g, x+dx+.30, y+side*.331, .778,
                                room.rng.choice(("#80948A", "#AD7C63", "#CACBBE")))
            for dx in (-1.22, 1.22):
                room.instance(f"阅览灯 {i}{j}{dx:+}", "铜臂与珐琅台灯", desk_lamp,
                              (x+dx, y, .777), 0 if dx < 0 else pi)
    g.finish()
    for i, y in enumerate((-4.88, -.25, 4.40)):
        shelf(room, f"双面开架 {i+1:02}", (-7.64, y), pi/2, 1.98, double=True)
        shelf(room, f"墙边书架 {i+1:02}", (-9.89, y), pi/2, 2.29)
    for i, x in enumerate((-7.45, -4.52, 6.66)):
        shelf(room, f"窗下期刊低柜 {i+1:02}", (x, 7.03), 0, 1.16)

    g = G(room.items, "靠窗单人位 · 窗边自习长台")
    for i, y in enumerate((-5.00, -.12, 4.8)):
        clipped(g, (9.54, y, .762), (.66, 3.33, .051), .037, OAK)
        for off in (-1.45, 1.45):
            g.box((9.58, y+off, .35), (.54, .068, .70), OAK_EDGE)
        g.box((9.78, y, .682), (.108, 3.08, .103), OAK_EDGE)
        room.block(8.57, y-1.674, 9.89, y+1.674)
        for k, off in enumerate((-1.01, 0, 1.01)):
            room.instance(f"沿窗自习椅 {i}{k}", "木钢阅览椅", reading_chair,
                          (8.91, y+off, 0), pi/2)
            if k != 1:
                room.instance(f"沿窗阅读灯 {i}{k}", "铜臂与珐琅台灯", desk_lamp,
                              (9.66, y+off+.26, .790), -pi/2, (.78, .78, .84))
        thermos(g, 9.48, y+.29, .788, "#949B90", .173)
        loose_paper(g, 9.52, y-.31, .788, -pi/2-.16, "#6D8174", i != 1)
    g.finish()
    for i, (x, y) in enumerate(((9.25, 7.18), (-9.43, 7.37), (7.20, -7.42),
                                 (-6.95, -7.24), (8.91, 2.22))):
        scale = .84+i*.076
        angle = i*.7
        obj = room.instance(f"盆栽 {i+1:02}", "陶盆 · 阅览绿植", plant, (x, y, 0),
                            angle, (scale, scale, scale), coll=room.props)
        u, v = cos(angle), sin(angle)
        xs = [x + scale*(vertex.co.x*u-vertex.co.y*v) for vertex in obj.data.vertices]
        ys = [y + scale*(vertex.co.x*v+vertex.co.y*u) for vertex in obj.data.vertices]
        room.block(min(xs), min(ys), max(xs), max(ys))


def make_reading():
    room = Room("reading", "阅览室", [-10.00, -7.96, 10.00, 7.96],
                [0, -7.05, 0], [.54, 6.65, 1.56],
                "穿过长桌与书架，走到弧形窗边看看校园绿意。室内依据馆方公开资料作场景演绎。",
                seed=42)
    reading_shell(room)
    reading_furniture(room)
    landscape(room)
    room.area("北窗天空填光", (0, 9.52, 2.85), (0, 1.2, .8), 1660, 13.0, 2.85,
              (.84, .92, 1))
    room.area("东窗天空填光", (10.81, 0, 2.65), (0, -.37, .8), 1780, 12.5, 2.78,
              (.82, .92, 1))
    light_and_scene(room)
    room.camera("阅览厅入口", [0, -7.05, 1.64], [.54, 6.65, 1.56], 54)
    room.camera("弧窗边的长桌", [-1.12, 1.22, 1.67], [6.60, 5.89, 1.11], 48)
    room.camera("开架书廊", [-6.16, 5.79, 1.66], [-8.28, -2.4, 1.24], 50)
    return room


def lecture_floor(room):
    g = G(room.arch, "阶梯地坪 · 台阶、平台与踏步边")
    x, y = LECTURE_X, LECTURE_Y
    half_aisle = WALK_WIDTH / 2
    side_aisle = 6.54
    rear_y = ROW_START+ROW_COUNT*ROW_DEPTH
    deck = .156
    stage = (-6.26, -y, 6.26, -5.84)
    box(g, -x, x, -y, y, -.21, -.015, "#A1A298")
    box(g, -x, x, -y, ROW_START, -.016, 0, "#C3BBAA")
    for i in range(27):
        left = stage[0]+i*(stage[2]-stage[0])/27
        right = stage[0]+(i+1)*(stage[2]-stage[0])/27
        box(g, left+.0011, right-.0011, stage[1], stage[3], deck-.041, deck,
            ("#B39168", "#B39070", "#AA8965", "#BC9B75")[(i*7+i//3) % 4])
    box(g, stage[0], stage[2], stage[1], stage[3]-.004, -.005, deck-.043, "#815B41")
    g.box((0, stage[3]-.011, deck-.061), (stage[2]*2-.013, .028, .116), OAK_EDGE)
    g.box((0, stage[3]-.034, deck-.012), (stage[2]*2-.014, .026, .027), "#C39E64")
    room.step(*stage, deck)

    zones = [(-x, -side_aisle, True), (-side_aisle, -half_aisle, False),
             (-half_aisle, half_aisle, True), (half_aisle, side_aisle, False),
             (side_aisle, x, True)]
    for x0, x1, is_aisle in zones:
        last = 0
        for row in range(ROW_COUNT):
            z = round(row*RISER, 5)
            y0 = ROW_START+row*ROW_DEPTH
            y1 = y0+ROW_DEPTH
            middle = (y0+y1)/2
            if is_aisle and row:
                levels = ((y0, middle, z-RISER/2), (middle, y1, z))
            else:
                levels = ((y0, y1, z),)
            color = "#C3BBAA" if is_aisle else ("#929B91", "#9AA295")[row % 2]
            for start, end, top in levels:
                g.poly([(x0, start), (x1, start), (x1, end), (x0, end)], top, top, color)
                if top > 0:
                    room.step(x0, start, x1, end, top)
                if top > last:
                    riser = [(x0, start, last), (x1, start, last),
                             (x1, start, top), (x0, start, top)]
                    g.mesh(riser, [(0, 1, 2, 3)], "#9F9584" if is_aisle else "#7C877E")
                    if is_aisle:
                        g.poly([(x0+.018, start+.009), (x1-.018, start+.009),
                                (x1-.018, start+.047), (x0+.018, start+.047)],
                               top+.0018, top+.0018, "#BF9E69")
                last = top
            if not is_aisle and row:
                for boundary, reverse in ((x0, True), (x1, False)):
                    vertices = [(boundary, y0, z-RISER/2), (boundary, middle, z-RISER/2),
                                (boundary, middle, z), (boundary, y0, z)]
                    face = (3, 2, 1, 0) if reverse else (0, 1, 2, 3)
                    g.mesh(vertices, [face], "#7C877E")
    deck_top = round((ROW_COUNT-1)*RISER, 5)
    box(g, -x, x, rear_y, y, deck_top-.047, deck_top, "#C3BBAA")
    room.step(-x, rear_y, x, y, deck_top)
    for wall_x in (-8.055, 8.055):
        for row in range(ROW_COUNT):
            yy = ROW_START+row*ROW_DEPTH+.82
            z = row*RISER+.201
            g.box((wall_x, yy, z), (.081, .21, .088), FRAME)
            g.box((wall_x*.997, yy, z+.007), (.082, .161, .029), "#DB996B")
    g.finish()


def lecture_shell(room):
    x, y, h = LECTURE_X, LECTURE_Y, LECTURE_CEILING
    g = G(room.arch, "阶梯教室 · 墙面、后排双入口与声学饰面")
    box(g, -x-.16, x+.16, -y-.265, -y, -.18, h+.20, PLASTER)
    box(g, x, x+.275, -y, y+.21, -.18, h+.2, PLASTER)
    box(g, -x-.275, -x, -y, -6.59, -.18, h+.2, PLASTER)
    box(g, -x-.275, -x, 6.77, y+.21, -.18, h+.2, PLASTER)
    z0 = round((ROW_COUNT-1)*RISER, 5)
    box(g, -x-.15, x+.15, y, y+.27, -.18, z0, PLASTER)
    box(g, -x-.15, x+.15, y, y+.27, z0+2.27, h, PLASTER)
    for a, b in ((-x-.15, -6.64), (-4.76, 4.76), (6.64, x+.15)):
        box(g, a, b, y, y+.27, z0, z0+2.27, PLASTER)
    for dx in (-5.7, 5.7):
        door(g, dx, y+.046, z0, pi, width=1.85)
    box(g, -x+.018, x-.018, 8.745, 8.804, 4.26, 4.63, ASH_EDGE)
    for i in range(102):
        px = -7.83+i*.155
        g.box((px, 8.731, 4.44), (.075, .063, .29), OAK)
    for i in range(12):
        cy = -8.25+i*1.42
        seat_i = min(6, max(0, int((cy-ROW_START)//ROW_DEPTH)))
        base = seat_i*RISER
        g.box((8.04, cy, base+.55), (.095, 1.407, 1.21), "#B49F88")
        g.box((7.99, cy, base+1.166), (.112, 1.385, .044), OAK_EDGE)
        if i >= 2:
            g.box((8.056, cy, base+1.99), (.071, 1.22, 1.26),
                  ("#C2B9A4", "#CEC4B0", "#D2BDA4")[i % 3])
            for j in range(-5, 6):
                g.box((8.012, cy+j*.093, base+1.99), (.023, .027, 1.21),
                      ("#B8AC95", "#BFB29D")[i % 2])
    for cx in (-7.15, 7.15):
        g.box((cx, -8.58, 3.58), (.43, .43, .67), FRAME)
        g.box((cx, -8.349, 3.56), (.392, .030, .565), "#5B6562")
        for i in range(8):
            g.box((cx, -8.33, 3.32+i*.065), (.340, .013, .014), "#414C49")
        g.box((cx, -8.74, 3.51), (.279, .14, .163), STEEL)
    g.finish()

    windows = (-6.59, -3.91, -1.24, 1.43, 4.10, 6.77)
    for i, (y0, y1) in enumerate(zip(windows, windows[1:])):
        window_bay(room, f"教室西窗 {i+1:02}", (-x-.10, y0), (-x-.10, y1),
                   (1.035, 1.325, 1.68, 2.08, 2.29)[i], 4.19, h,
                   shade=(.85, .25, .64, .22, .49)[i])

    g = G(room.arch, "阶梯教室 · 吊顶、扩声与导轨")
    box(g, -x-.18, x+.18, -y-.19, y+.18, h, h+.24, CEILING)
    for iy in range(7):
        yc = -7.32+iy*2.44
        for ix in range(5):
            xc = -6.33+ix*3.165
            g.box((xc, yc, 4.962), (3.145, 2.42, .139),
                  ("#DAD5C7", "#E2DED1", "#E3DED3")[(ix+iy*2) % 3])
            if ix % 2 == 0:
                vent(g, xc+.49, yc+.76, 4.886, pi/2)
            if iy != 0:
                g.box((xc, yc, 4.865), (.364, 1.57, .066), "#A8AEA4")
                g.box((xc, yc, 4.828), (.295, 1.49, .014), "#F1E8D2")
        if iy > 0:
            for xx in (-4.07, 4.07):
                room.area("阶梯座区柔光", (xx, yc, 4.81), (xx, yc, .2), 225, 4.5, 1.5,
                          (1, .97, .90))
    for xx in (-5.17, 0, 5.17):
        linear_fixture(g, xx, -7.59, 4.81, 3.04)
    g.cyl((0, -2.32, 4.518), .047, .65, STEEL, n=12)
    g.box((0, -2.32, 4.182), (.33, .30, .075), STEEL)
    clipped(g, (0, -2.32, 4.073), (.495, .371, .151), .044, "#CBC9B9")
    g.beam((.124, -2.474, 4.069), (.124, -2.558, 4.069), .068, FRAME, n=14)
    g.beam((.124, -2.551, 4.069), (.124, -2.565, 4.069), .047, "#8DAAA9", n=14)
    for i in range(9):
        g.box((-.192+i*.039, -2.134, 4.056), (.014, .012, .073), STEEL)
    for xx in (-6.8, 6.8):
        g.cyl((xx, 6.4, 4.877), .144, .061, "#C9C5B5", n=16)
        g.cyl((xx, 6.4, 4.842), .121, .025, "#EEE8D8", n=16)
    g.finish()


def chalkboard(g):
    yy = -8.59
    g.box((0, yy-.095, 1.832), (9.11, .184, 1.643), "#A6AB9D")
    g.box((0, yy+.005, 1.830), (8.986, .053, 1.534), "#39544D")
    for x in (-4.48, -1.51, 1.51, 4.48):
        g.box((x, yy+.048, 1.831), (.034, .043, 1.525), "#B5B8B1")
    g.box((0, yy+.14, 1.052), (9.11, .237, .052), "#9AA398")
    g.box((-2.70, yy+.23, 1.11), (.223, .073, .055), OAK_EDGE)
    g.box((-2.70, yy+.23, 1.145), (.216, .069, .024), "#777B67")
    for x in (-3.2, 1.83):
        g.beam((x, yy+.22, 1.09), (x+.080, yy+.218, 1.09), .010, PAPER, n=6)

    def stroke(points, color="#AEB8A0", thickness=.004):
        for (a, b), (c, d) in zip(points, points[1:]):
            g.beam((a, yy+.032, b), (c, yy+.032, d), thickness, color, n=5)

    stroke([(-3.98, 1.58), (-2.56, 1.58), (-2.63, 1.615), (-2.56, 1.58),
            (-2.63, 1.545)])
    stroke([(-3.76, 1.42), (-3.76, 2.21), (-3.79, 2.13), (-3.76, 2.21),
            (-3.72, 2.13)])
    stroke([(-3.77+i*.066, 1.67+.30*sin(i/4.6)) for i in range(18)], "#99B5AA")
    stroke([(-.89, 1.68), (-.21, 2.04), (.47, 1.69), (-.89, 1.68)], "#809B88")
    stroke([(-.21, 2.04), (-.195, 1.687)], "#809B88")
    for i in range(18):
        a = -2.35+i*.063
        z = 1.24+.03*sin(i*.5)
        stroke([(a, z), (a+.095, z-.026)], "#557364", .005)


def lecture_stage(room):
    g = G(room.items, "前墙 · 投影幕与书写黑板")
    chalkboard(g)
    g.box((0, -8.49, 4.42), (4.84, .270, .189), "#C7C6B5")
    g.box((0, -8.352, 3.420), (4.64, .035, 1.93), "#535951")
    g.box((0, -8.329, 3.447), (4.51, .025, 1.826), "#F1EFE2")
    g.box((0, -8.322, 2.458), (4.72, .087, .055), FRAME)
    g.finish()
    room.block(-4.57, -8.80, 4.57, -8.32)

    g = G(room.items, "讲台 · 一体化控制桌与鹅颈麦克风")
    x, y, z = -3.37, -6.76, .156
    clipped(g, (x, y, z+.067), (1.47, .73, .13), .035, FRAME)
    clipped(g, (x, y, z+.54), (1.39, .63, .96), .044, "#AA7B54")
    for j in range(17):
        g.box((x-.62+j*.077, y+.321, z+.535), (.030, .025, .792), OAK_EDGE)
    g.box((x+.34, y-.324, z+.61), (.529, .034, .612), FRAME)
    for j in range(8):
        g.box((x+.34, y-.349, z+.407+j*.032), (.41, .009, .014), "#7D8780")
    clipped(g, (x, y, z+1.057), (1.52, .75, .082), .044, ASH)
    g.box((x+.251, y, z+1.103), (.436, .228, .019), FRAME)
    g.box((x+.251, y, z+1.115), (.387, .180, .009), "#789A9C")
    for j in range(3):
        g.box((x+.139+j*.097, y-.046, z+1.121), (.082, .050, .004), "#BACCC2")
    g.cyl((x-.46, y+.08, z+1.103), .050, .033, STEEL, n=12)
    p = [(x-.46, y+.08, z+1.11), (x-.46, y+.08, z+1.28),
         (x-.445, y+.059, z+1.33), (x-.405, y+.009, z+1.37),
         (x-.368, y-.050, z+1.38)]
    for a, b in zip(p, p[1:]):
        g.beam(a, b, .011, FRAME, n=7)
    g.beam(p[-2], p[-1], .022, STEEL, n=10)
    loose_paper(g, x-.32, y-.12, z+1.101, -.085, "#68786C", opened=False)
    thermos(g, x+.575, y+.205, z+1.1, "#6D8575", .161)
    room.block(x-.79, y-.39, x+.79, y+.41)
    for cx in (-6.86, 6.80):
        g.box((cx, -8.38, .47), (.53, .65, .94), "#8A8D7F")
        g.box((cx, -8.045, .605), (.45, .045, .592), "#525D56")
        for j in range(6):
            g.box((cx, -8.018, .47+j*.052), (.392, .014, .021), "#738078")
        room.block(cx-.29, -8.71, cx+.29, -8.00)
    g.finish()


def seat_unit(g, muted):
    """A floor-mounted flip-up seat with independent desk and plywood vanity panel."""
    cushion = "#637C77" if muted else "#536E6A"
    for x in (-.257, .257):
        g.box((x, .72, .022), (.094, .24, .044), FRAME)
        g.box((x, .747, .268), (.056, .115, .472), STEEL)
        g.beam((x, .79, .404), (x*.926, .953, .788), .025, FRAME, n=6)
    clipped(g, (0, .720, .434), (.525, .408, .068), .045, FRAME)
    clipped(g, (0, .715, .473), (.510, .385, .063), .043, cushion)
    # Raked backrest with separate shell and fabric front, both supported at the hinge.
    pts = [(-.263,.872,.535), (.263,.872,.535), (.245,.967,.83), (-.245,.967,.83),
           (-.263,.927,.519), (.263,.927,.519), (.245,1.019,.817), (-.245,1.019,.817)]
    g.mesh(pts, [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (3, 2, 6, 7),
                 (0, 3, 7, 4), (1, 5, 6, 2)], FRAME)
    fabric = [(-.246, .857, .551), (.246, .857, .551), (.225, .946, .814),
              (-.225, .946, .814)]
    g.mesh(fabric+[(x, y+.029, z) for x, y, z in fabric],
           [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (3, 2, 6, 7),
            (0, 3, 7, 4), (1, 5, 6, 2)], cushion)
    for x in (-.256, .256):
        g.box((x, .232, .329), (.053, .098, .658), STEEL)
        g.box((x, .224, .016), (.082, .188, .032), FRAME)
    clipped(g, (0, .261, .696), (.640, .381, .061), .025, ASH_EDGE)
    clipped(g, (0, .261, .733), (.641, .382, .024), .026, ASH)
    g.box((0, .183, .585), (.565, .037, .195), "#B39874")
    g.box((0, .166, .497), (.553, .023, .037), OAK_EDGE)


def lecture_seating(room):
    props = G(room.props, "课间 · 笔记、铅笔和随身水杯")
    for row in range(ROW_COUNT):
        y, z = ROW_START+row*ROW_DEPTH, round(row*RISER, 5)
        for side in (-1, 1):
            for idx in range(8):
                x = side*(1.38+idx*.671)
                muted = (row+idx*3) % 5 == 1
                room.instance(f"固定桌椅 {row+1}-{side:+}{idx+1}",
                              "阶梯桌椅 · 浅青" if muted else "阶梯桌椅 · 深青",
                              lambda g: seat_unit(g, muted), (x, y, z))
                pick = room.rng.random()
                if pick < .163:
                    angle = room.rng.uniform(-.21, .16)+pi
                    loose_paper(props, x+.019, y+.275, z+.746, angle,
                                room.rng.choice(BOOKS), opened=pick > .070)
                    props.box((x+.224, y+.252, z+.758), (.010, .104, .009),
                              "#A07E46", angle+.31)
                if .34 < pick < .403:
                    thermos(props, x-.198, y+.24, z+.746,
                            room.rng.choice(("#7B8F84", "#939C96", "#A87864")), .177)
            inner, outer = 1.045, 6.421
            xx = (-outer, -inner) if side < 0 else (inner, outer)
            room.block(xx[0], y+.068, xx[1], y+1.025)
    props.finish()


def make_lecture():
    room = Room("lecture", "智远楼阶梯教室", [-LECTURE_X, -LECTURE_Y, LECTURE_X, LECTURE_Y],
                [.05, 7.58, 1.68], [-.45, -7.76, 1.92],
                "沿阶梯走向讲台，再回头看日光照进成排桌椅。室内布局按高校智慧教学空间作场景演绎。",
                seed=63)
    lecture_floor(room)
    lecture_shell(room)
    lecture_stage(room)
    lecture_seating(room)
    landscape(room, lecture=True)
    room.area("西侧窗天空填光", (-8.62, .30, 3.05), (0, -.37, 1.3),
              1620, 11.7, 2.05, (.83, .91, 1))
    room.area("讲台照明", (-.4, -6.8, 4.7), (0, -8.0, 1.4),
              530, 6.1, 1.45, (1, .95, .86))
    light_and_scene(room, lecture=True)
    room.camera("最后一排入口", [.05, 7.58, 3.32], [-.45, -7.76, 1.92], 52)
    room.camera("讲台前的阶梯座席", [4.86, -6.48, 1.84], [-1.95, 4.44, 1.51], 50)
    room.camera("西窗与讲台", [7.04, 3.55, 2.95], [-1.46, -4.78, 1.67], 50)
    return room


def srgb_byte(value):
    value = max(0, min(1, value))
    return round(255*(value*12.92 if value < .0031308 else 1.055*value**(1/2.4)-.055))


def encode(mesh, instances):
    """Match export.py's little-endian triangle soup and per-triangle RGB."""
    mesh.calc_loop_triangles()
    coords = [struct.pack("<3f", *vertex.co) for vertex in mesh.vertices]
    palette = [bytes(srgb_byte(channel) for channel in mat.diffuse_color[:3])
               for mat in mesh.materials]
    pos, color = bytearray(), bytearray()
    for triangle in mesh.loop_triangles:
        for i in triangle.vertices:
            pos.extend(coords[i])
        color.extend(palette[triangle.material_index])
    return dict(name=mesh.name, p=base64.b64encode(pos).decode("ascii"),
                c=base64.b64encode(color).decode("ascii"), t=instances)


def write_room(room):
    bpy.context.view_layer.update()
    code = room.meta["id"]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{code}.blend"), compress=True)
    meshes = defaultdict(list)
    for ob in room.scene.objects:
        if ob.type == "MESH":
            assert ob.parent is None and max(abs(v) for v in ob.rotation_euler[:2]) < 1e-6
            entry = ordered((*ob.location, ob.rotation_euler.z, *ob.scale))
            assert all(isfinite(v) for v in entry)
            meshes[ob.data].append(entry)
    payload = dict(meshes=[encode(mesh, transforms) for mesh, transforms in meshes.items()],
                   views=room.views)
    path = OUT / f"{code}.gz"
    staged = OUT / f"{code}.gz.tmp"
    with staged.open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", compresslevel=7, mtime=0) as out:
            out.write(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode())
    staged.replace(path)
    print(f"{code}: {path.stat().st_size:,} bytes, {len(meshes)} meshes, "
          f"{sum(map(len, meshes.values()))} mesh instances", flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    metadata = []
    for build in (make_reading, make_lecture):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        material.cache_clear()
        room = build()
        finish_materials()
        write_room(room)
        metadata.append(room.meta)
    staged = OUT / "rooms.json.tmp"
    staged.write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+"\n",
                      encoding="utf-8")
    staged.replace(OUT / "rooms.json")


if __name__ == "__main__":
    main()
