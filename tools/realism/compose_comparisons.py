#!/usr/bin/env python3
"""Compose 720yun four-direction panels beside aligned current-site views."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


DIRECTIONS = (0, 90, 180, 270)
# Each 1920x1224 contact sheet holds four 960x612 quadrants. Inside every
# quadrant, 0-43px is the title strip, 44-477px is the panorama, and the
# thumbnail tray starts at 478px. Keeping 44-477px avoids UI overlays in
# both columns and matches the 960x434 QA viewport aspect ratio.
SCENE_TOP, SCENE_BOTTOM = 44, 478
SOURCE_CELLS = {
    0: (0, SCENE_TOP, 960, SCENE_BOTTOM),
    90: (960, SCENE_TOP, 1920, SCENE_BOTTOM),
    180: (0, 612 + SCENE_TOP, 960, 612 + SCENE_BOTTOM),
    270: (960, 612 + SCENE_TOP, 1920, 612 + SCENE_BOTTOM),
}


def font(size):
    for path in (
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def fit(image, width, height):
    image = image.convert("RGB")
    scale = min(width / image.width, height / image.height)
    resized = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (width, height), "#171a1c")
    canvas.paste(resized, ((width - resized.width) // 2, (height - resized.height) // 2))
    return canvas


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cameras", default="references/720yun/cameras.json")
    parser.add_argument("--index", default="references/720yun/index.json")
    parser.add_argument("--views", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--only", nargs="*", help="Optional scene ids")
    args = parser.parse_args()

    all_cameras = json.loads(Path(args.cameras).read_text(encoding="utf-8"))["cameras"]
    ordinals = {camera["scene"]: index for index, camera in enumerate(all_cameras, 1)}
    cameras = all_cameras
    index = {str(item["id"]): item for item in json.loads(Path(args.index).read_text(encoding="utf-8"))}
    if args.only:
        wanted = set(args.only)
        cameras = [entry for entry in cameras if entry["scene"] in wanted]
    root = Path(__file__).resolve().parents[2]
    views = Path(args.views)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    header_font, label_font, foot_font = font(28), font(22), font(17)
    panel_w, panel_h, row_h, header_h, gap = 720, 326, 358, 132, 10
    board_w = panel_w * 2 + gap * 3

    for camera in cameras:
        ordinal = ordinals[camera["scene"]]
        model_paths = [views / f"{camera['scene']}-{direction}.jpg" for direction in DIRECTIONS]
        missing = [path.name for path in model_paths if not path.exists()]
        if missing:
            print(f"skip {ordinal:02d} {camera['scene']} {camera['name']} (missing {missing[0]})", flush=True)
            continue
        reference = index[camera["scene"]]
        photo = Image.open(root / "references" / "720yun" / reference["file"]).convert("RGB")
        board = Image.new("RGB", (board_w, header_h + row_h * 4 + gap), "#202426")
        draw = ImageDraw.Draw(board)
        draw.text((18, 12), f"#{ordinal:02d}  实景 {camera['name']} ({camera['scene']})", font=header_font, fill="#ffffff")
        pos = ", ".join(str(round(value, 1)) for value in camera["position"][:2])
        meta = f"同机位模型坐标 ({pos}) · 基向 {camera['yawBase']}° · 机位置信度 {camera['confidence']}"
        draw.text((18, 54), meta, font=foot_font, fill="#b9c5c8")
        draw.text((18, 78), camera["note"], font=foot_font, fill="#b9c5c8")
        draw.text((18, 100), "左：720yun 原始四向图（已裁去界面） · 右：当前模型同坐标近似机位 · 机位为对照近似值，非测绘点。",
                  font=foot_font, fill="#8fa2a8")
        for row, direction in enumerate(DIRECTIONS):
            top = header_h + row * row_h
            real_panel = photo.crop(SOURCE_CELLS[direction])
            model_path = model_paths[row]
            model_panel = Image.open(model_path).convert("RGB")
            board.paste(fit(real_panel, panel_w, panel_h), (gap, top + 28))
            board.paste(fit(model_panel, panel_w, panel_h), (gap * 2 + panel_w, top + 28))
            draw.text((gap + 4, top + 1), f"720yun 实景 · {direction}°", font=label_font, fill="#ffffff")
            draw.text((gap * 2 + panel_w + 4, top + 2),
                      f"当前网页近似机位 · {(camera['yawBase'] + direction) % 360}°", font=label_font, fill="#ffffff")
        safe_name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in camera["name"])
        board.save(output / f"{ordinal:02d}_{camera['scene']}_{safe_name}.jpg", quality=91)
        print(f"composed {ordinal:02d} {camera['scene']} {camera['name']}", flush=True)


if __name__ == "__main__":
    main()
