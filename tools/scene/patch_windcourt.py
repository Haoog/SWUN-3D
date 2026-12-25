#!/usr/bin/env python3
"""Validate the parameterized wind-court export.

The covered court is authored in ``src/windcourt.py`` and must survive Blender
export without a binary rewrite. This script remains as a compatibility entry
point for old release checklists. It validates the source result and is
intentionally idempotent.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import math
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCENE = ROOT / "work" / "scene.gz"
REPORT = ROOT / "work" / "report.json"
CENTER = (70.5, 467.5)
ANGLE = 1.0 - math.pi / 2
COURT_CENTERS = (-21.45, -7.15, 7.15, 21.45)
FENCE_BASE = 0.315


def colour(value: str) -> tuple[int, int, int]:
    value = value.removeprefix("#")
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def point_transform(x: float, y: float) -> list[float]:
    return [x, y, 0.0, ANGLE, 1.0, 1.0, 1.0]


def world_point(x: float, y: float) -> tuple[float, float]:
    cosine, sine = math.cos(ANGLE), math.sin(ANGLE)
    return (CENTER[0] + x * cosine - y * sine,
            CENTER[1] + x * sine + y * cosine)


def read_scene(path: Path) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def write_scene(path: Path, scene: dict) -> None:
    payload = json.dumps(scene, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with path.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as stream:
            stream.write(payload)


def decode_mesh(entry: dict) -> list[tuple[list[float], tuple[int, int, int]]]:
    vertices = base64.b64decode(entry["p"])
    colors = base64.b64decode(entry["c"])
    values = struct.unpack(f"<{len(vertices) // 4}f", vertices)
    result = []
    for offset in range(0, len(values), 9):
        tri = list(values[offset:offset + 9])
        color_offset = (offset // 9) * 3
        rgb = tuple(colors[color_offset:color_offset + 3])
        if len(rgb) != 3:
            raise ValueError("场景网格颜色流长度与三角形数量不一致")
        result.append((tri, rgb))
    return result


def mesh_colors(entry: dict) -> set[tuple[int, int, int]]:
    colors = base64.b64decode(entry["c"])
    return {tuple(colors[index:index + 3]) for index in range(0, len(colors), 3)}


def mesh_from_triangles(name: str, triangles: list[tuple[list[float], tuple[int, int, int]]], transforms: list[list[float]]) -> dict:
    raw_vertices = bytearray()
    raw_colors = bytearray()
    for tri, rgb in triangles:
        vertices = [tri[index:index + 3] for index in range(0, 9, 3)] if tri and isinstance(tri[0], (int, float)) else tri
        for vertex in vertices:
            raw_vertices.extend(struct.pack("<3f", *vertex))
        raw_colors.extend(rgb)
    if not raw_vertices:
        raise ValueError(f"空网格 {name}")
    return {"name": name, "p": b64(raw_vertices), "c": b64(raw_colors), "t": transforms}


def rectangle(x0: float, x1: float, y0: float, y1: float, rgb: tuple[int, int, int], z: float) -> list[tuple[list[float], tuple[int, int, int]]]:
    return [
        ([x0, y0, z, x1, y0, z, x1, y1, z], rgb),
        ([x0, y0, z, x1, y1, z, x0, y1, z], rgb),
    ]


def box(triangles: list[tuple[list[float], tuple[int, int, int]]], center: tuple[float, float, float], size: tuple[float, float, float], rgb: tuple[int, int, int]) -> None:
    cx, cy, cz = center
    sx, sy, sz = (value / 2 for value in size)
    corners = [
        (cx - sx, cy - sy, cz - sz), (cx + sx, cy - sy, cz - sz),
        (cx + sx, cy + sy, cz - sz), (cx - sx, cy + sy, cz - sz),
        (cx - sx, cy - sy, cz + sz), (cx + sx, cy - sy, cz + sz),
        (cx + sx, cy + sy, cz + sz), (cx - sx, cy + sy, cz + sz),
    ]
    faces = ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (4, 0, 3, 7))
    for a, b, c, d in faces:
        triangles.append(([*corners[a], *corners[b], *corners[c]], rgb))
        triangles.append(([*corners[a], *corners[c], *corners[d]], rgb))


def fence_segment(triangles: list[tuple[list[float], tuple[int, int, int]]], a: tuple[float, float], b: tuple[float, float], height: float) -> None:
    post_rgb = colour("#4D6863")
    wire_rgb = colour("#638078")
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    panels = max(1, math.ceil(length / 3.1))
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

    def at(distance: float, z: float) -> tuple[float, float, float]:
        return (a[0] + dx * distance, a[1] + dy * distance, z)

    for index in range(panels + 1):
        distance = length * index / panels
        x, y, _ = at(distance, FENCE_BASE)
        box(triangles, (x, y, FENCE_BASE + height / 2), (.08, .08, height), post_rgb)
    for z in (FENCE_BASE + .09, FENCE_BASE + height - .05):
        x, y, _ = at(length / 2, z)
        box(triangles, (x, y, z), (length, .06, .06), post_rgb) if abs(dy) < .5 else box(
            triangles, (x, y, z), (.06, length, .06), post_rgb)
    for index in range(1, math.ceil(length / .75)):
        distance = min(length - .04, index * .75)
        x, y, _ = at(distance, FENCE_BASE + height / 2)
        box(triangles, (x, y, FENCE_BASE + height / 2), (.025, .025, height - .18), wire_rgb)


def unit_box_mesh(name: str, rgb: tuple[int, int, int], segments: list[tuple[tuple[float, float], tuple[float, float], float, float]]) -> dict:
    triangles = []
    box(triangles, (0, 0, 0), (1, 1, 1), rgb)
    transforms = []
    for a, b, width, height in segments:
        dx, dy = b[0] - a[0], b[1] - a[1]
        transforms.append([
            (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, height / 2,
            math.atan2(dy, dx), math.hypot(dx, dy), width, height,
        ])
    return mesh_from_triangles(name, triangles, transforms)


def patch_windcourt(scene: dict) -> None:
    meshes = scene["meshes"]
    by_name = {entry["name"]: entry for entry in meshes}
    surface = by_name["风雨球场 · 风雨球场篮球运动面灰蓝底红边"]
    markings = by_name["风雨球场 · 风雨球场浅色划线、红色禁区与深蓝篮架"]

    surface_triangles = rectangle(-28.35, 28.35, -17.78, 17.78, colour("#B65F54"), FENCE_BASE + .005)
    for x in COURT_CENTERS:
        surface_triangles.extend(rectangle(x - 6.90, x + 6.90, -14.23, 14.23, colour("#586D85"), FENCE_BASE + .010))
    surface_mesh = mesh_from_triangles("surface", surface_triangles, [point_transform(*CENTER)])
    surface["p"] = surface_mesh["p"]
    surface["c"] = surface_mesh["c"]
    surface["t"] = surface_mesh["t"]

    source_triangles = decode_mesh(markings)
    xs = [vertex[0] for tri, _ in source_triangles for vertex in (tri[0:3], tri[3:6], tri[6:9])]
    # Keep patch_windcourt idempotent: only expand from the original two-court layout.
    if xs and (min(xs) < -20.0 or max(xs) > 20.0):
        markings["t"] = [point_transform(*CENTER)]
    else:
        left = [(tri, rgb) for tri, rgb in source_triangles if sum(vertex[0] for vertex in (tri[0:3], tri[3:6], tri[6:9])) / 3 < 0]
        right = [(tri, rgb) for tri, rgb in source_triangles if sum(vertex[0] for vertex in (tri[0:3], tri[3:6], tri[6:9])) / 3 >= 0]
        expanded = []
        for target in COURT_CENTERS:
            source, origin = (left, -10.4) if target < 0 else (right, 10.4)
            delta = target - origin
            for tri, rgb in source:
                expanded.append(([value + delta if index % 3 == 0 else value for index, value in enumerate(tri)], rgb))
        markings_mesh = mesh_from_triangles("markings", expanded, [point_transform(*CENTER)])
        markings["p"] = markings_mesh["p"]
        markings["c"] = markings_mesh["c"]
        markings["t"] = markings_mesh["t"]

    meshes[:] = [entry for entry in meshes if not entry["name"].startswith("风雨球场 · 风雨球场拦球围栏与开敞入口")
                 and not entry["name"].startswith("校园 · 五六食堂连接车行道")
                 and not entry["name"].startswith("校园 · 六食堂门前车行道")
                 and not entry["name"].startswith("校园 · 网球场至风雨球场步行连接")]
    fence_triangles = []
    for y in (-19.25, 19.25):
        fence_segment(fence_triangles, (-28.20, y), (-2.35, y), 3.25)
        fence_segment(fence_triangles, (2.35, y), (28.20, y), 3.25)
    for x in (-28.20, 28.20):
        fence_segment(fence_triangles, (x, -19.25), (x, 19.25), 2.65)
    meshes.append(mesh_from_triangles(
        "风雨球场 · 风雨球场拦球围栏与开敞入口", fence_triangles, [point_transform(*CENTER)]))

    road_segments = [((368, 340), (345, 353), 5.2, .05),
                     ((345, 353), (324, 350), 5.2, .05),
                     ((324, 350), (289.4, 352.5), 5.2, .05)]
    meshes.append(unit_box_mesh("校园 · 五六食堂连接车行道", colour("#4F5550"), road_segments))
    meshes.append(unit_box_mesh(
        "校园 · 六食堂门前车行道", colour("#4F5550"),
        [((289.4, 352.5), (295.0, 371.37), 6.8, .05)]))
    walkway_segments = [((44, 408), (65, 410), 3.2, .035)]
    meshes.append(unit_box_mesh("校园 · 网球场至风雨球场步行连接", colour("#A6A99C"), walkway_segments))


def patch_report(report: dict) -> None:
    additions = [
        [[368, 340], [345, 353], 8.2],
        [[345, 353], [324, 350], 8.2],
        [[324, 350], [289.4, 352.5], 8.2],
        [[44.0, 408.0], [65.0, 410.0], 3.2],
        [[65.0, 410.0], [54.2909308, 433.7558705], 2.1],
        [[54.2909308, 433.7558705], [57.3976744, 438.5943288], 2.1],
        [[289.4, 352.5], [295.0, 371.37], 9.2],
    ]
    existing = {json.dumps(path, separators=(",", ":")) for path in report["paths"]}
    for path in additions:
        if json.dumps(path, separators=(",", ":")) not in existing:
            report["paths"].append(path)


def check(scene: dict, report: dict) -> None:
    names = {entry["name"] for entry in scene["meshes"]}
    required = {"风雨球场 · 风雨球场拦球围栏与开敞入口"}
    missing = required - names
    if missing:
        raise SystemExit(f"缺少场景校正网格：{', '.join(sorted(missing))}")

    required_realism_meshes = {
        "风雨球场 · 蓝灰金属外屋面",
        "风雨球场 · 深棕金属格栅底面",
        "风雨球场 · 六格矩形采光窗与窗框",
        "风雨球场 · 白色圆管V形柱与边梁",
        "北区田径场 · 北区蓝橙蓝分区座席与白栏杆",
        "春晖广场 · 深灰回纹石板铺装",
        "六食堂 · 二三层亮蓝幕墙",
        "映月潭 · 折桥石柱木栏",
        "映月潭 · 折桥亭暗红金属屋面",
    }
    missing_realism = required_realism_meshes - names
    if missing_realism:
        raise SystemExit(f"北区全景校正构件缺失：{', '.join(sorted(missing_realism))}")

    by_name = {entry["name"]: entry for entry in scene["meshes"]}
    expected_transform = point_transform(*CENTER)
    for mesh_name in ("风雨球场 · 风雨球场篮球运动面灰蓝底红边",
                      "风雨球场 · 风雨球场浅色划线、红色禁区与深蓝篮架",
                      "风雨球场 · 风雨球场拦球围栏与开敞入口"):
        transforms = by_name[mesh_name]["t"]
        if len(transforms) != 1 or any(abs(a - b) > 1e-5 for a, b in zip(transforms[0], expected_transform)):
            raise SystemExit(f"{mesh_name}没有使用同一中心坐标和旋转角")

    windcourt_surface_colors = mesh_colors(
        by_name["风雨球场 · 风雨球场篮球运动面灰蓝底红边"])
    if not {colour("#B65F54"), colour("#586D85")} <= windcourt_surface_colors:
        raise SystemExit("风雨球场未同时保留橙红边和灰蓝芯材质")

    hall_roof = by_name.get("北区排球·羽毛球场馆 · 蓝灰金属屋面与檐口")
    if hall_roof is None or not {colour("#7C9DBB"), colour("#D6DEE1")} <= mesh_colors(hall_roof):
        raise SystemExit("北区排球·羽毛球场馆缺少 L 形蓝灰金属屋面与白色檐口")
    hall_skylights = by_name.get("北区排球·羽毛球场馆 · 成排矩形采光窗与青色采光区")
    if hall_skylights is None or not {colour("#B5A58B"), colour("#4B9B94"), colour("#566773")} <= mesh_colors(hall_skylights):
        raise SystemExit("北区排球·羽毛球场馆缺少成排矩形采光窗与青色采光区")
    hall_courts = by_name.get("北区排球·羽毛球场馆 · 场馆基座与内部场地")
    if hall_courts is None or not {colour("#4E8290"), colour("#42826B"), colour("#E4EBE4")} <= mesh_colors(hall_courts):
        raise SystemExit("北区排球·羽毛球场馆缺少排球与羽毛球场地面层")
    hall_columns = by_name.get("北区排球·羽毛球场馆 · 白色钢柱、围网与低墙")
    if hall_columns is None or colour("#DDE3E3") not in mesh_colors(hall_columns):
        raise SystemExit("北区排球·羽毛球场馆缺少白色钢柱与围网")
    if any(item["name"].startswith(("北区小足球场", "北区网球场")) for item in scene["meshes"]):
        raise SystemExit("仍旧保留已被 L 形采光顶棚场馆取代的网球场/小足球场网格")
    if not any(item["name"] == "北区排球·羽毛球场馆" for item in report["components"]):
        raise SystemExit("report 缺少北区排球·羽毛球场馆组件")

    basketball = next((item for item in report["components"]
                       if item["name"] == "北区室外篮球场"), None)
    if basketball is None or basketball.get("courts") != 10:
        raise SystemExit("北区室外篮球场必须保持五列两排共十片")
    for old in ("北区室外篮球场 · 西", "北区室外篮球场 · 南", "北区室外篮球场 · 中"):
        if old in {item["name"] for item in report["components"]}:
            raise SystemExit(f"仍保留按旧布局拆分的篮球场：{old}")
    entry = by_name.get("北区室外篮球场 · 球场基层与分色面层")
    if entry is None or not {colour("#A36559"), colour("#4C7A63")} <= mesh_colors(entry):
        raise SystemExit("北区室外篮球场未同时保留红边和绿色芯面")

    stand_colors = mesh_colors(by_name["北区田径场 · 北区蓝橙蓝分区座席与白栏杆"])
    if not {colour("#527EAB"), colour("#BF8051")} <= stand_colors:
        raise SystemExit("北区运动场看台缺少蓝橙分段座席材质")

    pavilion_colors = mesh_colors(by_name["映月潭 · 折桥亭暗红金属屋面"])
    if colour("#783A32") not in pavilion_colors:
        raise SystemExit("映月潭亭顶未保留暗红屋面材质")

    surface = next(entry for entry in scene["meshes"] if entry["name"] == "风雨球场 · 风雨球场篮球运动面灰蓝底红边")
    surface_colors = base64.b64decode(surface["c"])
    blue = bytes(colour("#586D85"))
    blue_count = sum(1 for i in range(0, len(surface_colors), 3) if surface_colors[i:i + 3] == blue)
    if blue_count != 8:
        raise SystemExit(f"风雨球场蓝色场地面数量不符合四片布局（{blue_count}）")
    markings = next(entry for entry in scene["meshes"] if entry["name"] == "风雨球场 · 风雨球场浅色划线、红色禁区与深蓝篮架")
    marking_tris = decode_mesh(markings)
    xs = [vertex[0] for tri, _ in marking_tris for vertex in (tri[0:3], tri[3:6], tri[6:9])]
    if not xs or min(xs) > -20.0 or max(xs) < 20.0 or len(marking_tris) > 30000:
        raise SystemExit(f"风雨球场划线与篮架布局异常（tris={len(marking_tris)}）")
    if not any({tuple(path[0]), tuple(path[1])} == {(289.4, 352.5), (324, 350)}
               for path in report["paths"]):
        raise SystemExit("报告缺少六食堂连接道路")
    if not any({tuple(path[0]), tuple(path[1])} == {(289.4, 352.5), (295.0, 371.37)}
               for path in report["paths"]):
        raise SystemExit("报告缺少六食堂门前车行道")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    scene = read_scene(SCENE)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    if args.check:
        check(scene, report)
        print("风雨球场校正层检查通过")
        return
    check(scene, report)
    print("风雨球场源导出已与校正检查一致，无需覆写二进制场景")


if __name__ == "__main__":
    main()
