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
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCENE = ROOT / "work" / "scene.gz"
REPORT = ROOT / "work" / "report.json"
sys.path.insert(0, str(ROOT / "src"))
import windcourt
import bluehall as bluehall_spec
import northhall as northhall_spec

CENTER = windcourt.CENTER
ANGLE = windcourt.ANGLE


def colour(value: str) -> tuple[int, int, int]:
    value = value.removeprefix("#")
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def point_transform(x: float, y: float) -> list[float]:
    return [x, y, 0.0, ANGLE, 1.0, 1.0, 1.0]


def world_point(x: float, y: float) -> tuple[float, float]:
    cosine, sine = math.cos(ANGLE), math.sin(ANGLE)
    return (CENTER[0] + x * cosine - y * sine,
            CENTER[1] + x * sine + y * cosine)


def read_scene(path: Path) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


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


def check(scene: dict, report: dict) -> None:
    names = {entry["name"] for entry in scene["meshes"]}
    required = {"风雨球场 · 风雨球场拦球围栏与开敞入口"}
    missing = required - names
    if missing:
        raise SystemExit(f"缺少场景校正网格：{', '.join(sorted(missing))}")

    required_realism_meshes = {
        "风雨球场 · 奶油金属外屋面",
        "风雨球场 · 深棕金属格栅底面",
        "风雨球场 · 六道横向采光带与窗框",
        "风雨球场 · 白色圆管V形柱与边梁",
        "北区田径场 · 北区蓝橙蓝分区座席与白栏杆",
        "春晖广场 · 深灰回纹石板铺装",
        "六食堂 · 二三层亮蓝幕墙",
        "映月潭 · 折桥石柱木栏",
        "映月潭 · 折桥亭深灰褐瓦屋面",
    }
    missing_realism = required_realism_meshes - names
    if missing_realism:
        raise SystemExit(f"北区全景校正构件缺失：{', '.join(sorted(missing_realism))}")
    for stale in ("风雨球场 · 蓝灰金属外屋面", "风雨球场 · 六格矩形采光窗与窗框"):
        if stale in names:
            raise SystemExit(f"仍保留旧风雨球场构件：{stale}")
    if any("幼儿园" in entry["name"] for entry in scene["meshes"]):
        raise SystemExit("场景仍含幼儿园网格（现实地块为裸土待建空地）")
    if any("幼儿园" in item["name"] for item in report["components"]):
        raise SystemExit("report 仍含幼儿园组件")
    if any("西北门" in entry["name"] for entry in scene["meshes"]):
        raise SystemExit("场景仍含虚构西北门网格（用户裁决无西北门保安亭）")
    if any("西北门" in item["name"] for item in report["components"]):
        raise SystemExit("report 仍含虚构西北门组件")

    by_name = {entry["name"]: entry for entry in scene["meshes"]}
    expected_transform = point_transform(*CENTER)
    for mesh_name in ("风雨球场 · 风雨球场篮球运动面灰蓝底红边",
                      "风雨球场 · 风雨球场浅色划线、红色禁区与深蓝篮架",
                      "风雨球场 · 风雨球场拦球围栏与开敞入口"):
        transforms = by_name[mesh_name]["t"]
        if len(transforms) != 1 or any(abs(a - b) > 1e-4 for a, b in zip(transforms[0], expected_transform)):
            raise SystemExit(f"{mesh_name}没有使用同一中心坐标和旋转角")

    windcourt_surface_colors = mesh_colors(
        by_name["风雨球场 · 风雨球场篮球运动面灰蓝底红边"])
    if not {colour("#AE5A4A"), colour("#536575")} <= windcourt_surface_colors:
        raise SystemExit("风雨球场未同时保留砖红边 #AE5A4A 和灰蓝芯 #536575 材质")
    outer_colors = mesh_colors(by_name["风雨球场 · 奶油金属外屋面"])
    if colour("#DECAB0") not in outer_colors:
        raise SystemExit("风雨球场外屋面应为奶油金属色")
    if colour("#6C89A8") in outer_colors:
        raise SystemExit("风雨球场外屋面不能再用旧蓝灰金属色")
    if colour("#5E4B42") not in mesh_colors(by_name["风雨球场 · 深棕金属格栅底面"]):
        raise SystemExit("风雨球场底面应为深棕金属格栅")
    strip_colors = mesh_colors(by_name["风雨球场 · 六道横向采光带与窗框"])
    if not {colour("#AEBAB2"), colour("#E5EBE4")} <= strip_colors:
        raise SystemExit("风雨球场应有六道横向采光带（外玻璃与浅色内衬）")

    bluehall = next((item for item in report["components"]
                     if item["name"] == "北区乒乓球场"), None)
    if bluehall is None:
        raise SystemExit("report 缺少北区乒乓球场组件")
    if math.hypot(bluehall["center"][0] - bluehall_spec.CENTER[0],
                  bluehall["center"][1] - bluehall_spec.CENTER[1]) > 0.5:
        raise SystemExit("北区乒乓球场中心偏离卫星位置")
    if (abs(bluehall.get("width", 0) - bluehall_spec.WIDTH) > 0.5
            or abs(bluehall.get("depth", 0) - bluehall_spec.DEPTH) > 0.5):
        raise SystemExit("北区乒乓球场尺寸与实测屋面不符")
    bluehall_roof = by_name.get("北区乒乓球场 · 屋面与采光天窗")
    if bluehall_roof is None or colour("#5E7898") not in mesh_colors(bluehall_roof):
        raise SystemExit("北区乒乓球场缺少钢蓝屋面与采光天窗")
    if bluehall_roof is not None and colour("#5E707E") not in mesh_colors(bluehall_roof):
        raise SystemExit("北区乒乓球场天窗玻璃应为深灰 #5E707E")

    hall_roof = by_name.get("北区排球·羽毛球场馆 · 蓝灰金属屋面与檐口")
    if hall_roof is None or not {colour("#8CA5B3"), colour("#6A8189"), colour("#E3EBEF")} <= mesh_colors(hall_roof):
        raise SystemExit("北区排球·羽毛球场馆缺少灰蓝金属屋面与白色檐口")
    hall_skylights = by_name.get("北区排球·羽毛球场馆 · 成排矩形采光窗与青色采光区")
    if hall_skylights is None or not {colour("#6A747B"), colour("#3FB4A0"), colour("#DCE5EA")} <= mesh_colors(hall_skylights):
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
    hall_component = next(item for item in report["components"]
                          if item["name"] == "北区排球·羽毛球场馆")
    if len(hall_component.get("skylights", ())) != northhall_spec.SKYLIGHT_COUNT:
        raise SystemExit("北区排球·羽毛球场馆天窗数与模块 SKYLIGHT_COUNT 不符")

    basketball = next((item for item in report["components"]
                       if item["name"] == "北区室外篮球场"), None)
    if basketball is None or basketball.get("courts") != 15:
        raise SystemExit("北区室外篮球场必须保持五列三排共十五片")
    for old in ("北区室外篮球场 · 西", "北区室外篮球场 · 南", "北区室外篮球场 · 中"):
        if old in {item["name"] for item in report["components"]}:
            raise SystemExit(f"仍保留按旧布局拆分的篮球场：{old}")
    entry = by_name.get("北区室外篮球场 · 球场基层与分色面层")
    if entry is None or not {colour("#C4362A"), colour("#2E875B")} <= mesh_colors(entry):
        raise SystemExit("北区室外篮球场未同时保留红边和绿色芯面")

    stand_colors = mesh_colors(by_name["北区田径场 · 北区蓝橙蓝分区座席与白栏杆"])
    if not {colour("#5D87B2"), colour("#C97836")} <= stand_colors:
        raise SystemExit("北区运动场看台缺少蓝橙分段座席材质")

    pavilion_colors = mesh_colors(by_name["映月潭 · 折桥亭深灰褐瓦屋面"])
    if not {colour("#4E4A45"), colour("#3D3834")} <= pavilion_colors:
        raise SystemExit("映月潭亭顶未保留深灰褐瓦屋面材质")

    surface = next(entry for entry in scene["meshes"] if entry["name"] == "风雨球场 · 风雨球场篮球运动面灰蓝底红边")
    surface_colors = base64.b64decode(surface["c"])
    blue = bytes(colour("#536575"))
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
