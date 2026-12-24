#!/usr/bin/env python3
"""Capture four aligned QA views for every saved 720yun scene.

Requires the local site to be built with the QA camera API. Exactly one browser
is started and reused for all captures to keep local resource use bounded.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def wait_for_qa(page, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if page.evaluate("() => Boolean(window.__atlasQA)"):
            return
        page.wait_for_timeout(250)
    raise TimeoutError("Timed out waiting for window.__atlasQA")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:47432/")
    parser.add_argument("--cameras", default="references/720yun/cameras.json")
    parser.add_argument("--output", required=True)
    parser.add_argument("--only", nargs="*", help="Optional scene ids")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=434)
    parser.add_argument("--pitch", type=float, default=-2.0,
                        help="Camera pitch in degrees; 720yun captures used vlookat=-2°.")
    args = parser.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise SystemExit("Install Playwright for the Python interpreter before capturing.") from error

    source = json.loads(Path(args.cameras).read_text(encoding="utf-8"))
    cameras = source["cameras"]
    if args.only:
        wanted = set(args.only)
        cameras = [entry for entry in cameras if entry["scene"] in wanted]
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    url = args.url + ("&" if "?" in args.url else "?") + "qa=1"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            args=["--single-process", "--no-sandbox", "--enable-unsafe-swiftshader"],
        )
        page = browser.new_page(viewport={"width": args.width, "height": args.height})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url, wait_until="domcontentloaded", timeout=120_000)
        wait_for_qa(page, 120)
        info = page.evaluate("() => window.__atlasQA.info()")
        for index, camera in enumerate(cameras, 1):
            x, y, z = camera["position"]
            for direction in source["directionOrder"]:
                yaw = (camera["yawBase"] + direction) % 360
                pose = {"x": x, "y": y, "z": z, "yaw": yaw, "pitch": args.pitch,
                        "hfov": 100, "look": 80}
                ok = page.evaluate("pose => window.__atlasQA.setPose(pose)", pose)
                if not ok:
                    raise RuntimeError(f"QA pose rejected for {camera['scene']} at {direction}")
                page.wait_for_timeout(30)
                page.screenshot(
                    path=str(output / f"{camera['scene']}-{direction}.jpg"),
                    type="jpeg",
                    quality=90,
                )
            print(f"[{index}/{len(cameras)}] {camera['scene']} {camera['name']}", flush=True)
        (output / "_capture.json").write_text(
            json.dumps({"info": info, "pageErrors": errors, "cameras": len(cameras)}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        browser.close()


if __name__ == "__main__":
    main()
