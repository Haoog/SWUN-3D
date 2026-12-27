#!/usr/bin/env python3
"""Capture and verify the real split-asset loading sequence."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


VIEWPORTS = [
    {"name": "320x680", "width": 320, "height": 680, "touch": True},
    {"name": "390x844", "width": 390, "height": 844, "touch": True},
    {"name": "768x1024", "width": 768, "height": 1024, "touch": True},
    {"name": "1280x800", "width": 1280, "height": 800, "touch": False},
    {"name": "1440x900", "width": 1440, "height": 900, "touch": False},
    {"name": "844x390", "width": 844, "height": 390, "touch": True},
]
SHOTS = [
    (15, "01-15"),
    (40, "02-40"),
    (70, "03-70"),
    (95, "04-95"),
    (99, "05-before-ready"),
]

SAMPLE_INIT = r"""
(() => {
  window.__loaderSamples = [];
  const read = () => {
    const loading = document.querySelector('#loading');
    const track = document.querySelector('#loading .load-track');
    if (!loading || !track) return;
    const boundary = document.querySelector('#loading .loader-boundary');
    const rawPercent = track.getAttribute('aria-valuenow');
    const rawOffset = boundary ? Number.parseFloat(getComputedStyle(boundary).strokeDashoffset) : NaN;
    const current = {
      t: Math.round(performance.now()),
      pct: rawPercent === null ? null : Number(rawPercent),
      offset: Number.isFinite(rawOffset) ? +rawOffset.toFixed(3) : null,
      hidden: loading.hidden,
      leaving: loading.classList.contains('is-leaving'),
      status: document.querySelector('#loading .loader-status')?.textContent || '',
    };
    const last = window.__loaderSamples[window.__loaderSamples.length - 1];
    if (!last || last.pct !== current.pct || last.offset !== current.offset ||
        last.hidden !== current.hidden || last.status !== current.status) {
      window.__loaderSamples.push(current);
    }
  };
  setInterval(read, 40);
  document.addEventListener('DOMContentLoaded', read, { once: true });
})();
"""

MEASURE_JS = r"""
() => {
  const loading = document.querySelector('#loading');
  const core = document.querySelector('.loader-core');
  const track = document.querySelector('.load-track');
  const percent = document.querySelector('.load-percent');
  const corner = document.querySelector('.loader-corner');
  const boundary = document.querySelector('.loader-boundary');
  const rect = (el) => {
    const r = el.getBoundingClientRect();
    return { left:r.left, top:r.top, right:r.right, bottom:r.bottom, width:r.width, height:r.height };
  };
  const intersects = (a, b) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5;
  const parse = (value) => {
    const parts = value.match(/^rgba?\(([^)]+)\)$/i);
    if (!parts) return null;
    const nums = parts[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
    return { r:nums[0], g:nums[1], b:nums[2], a:nums.length > 3 ? nums[3] : 1 };
  };
  const lum = (c) => {
    const channel = (v) => {
      const x = v / 255;
      return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b);
  };
  const contrast = (a, b) => {
    const la = lum(a), lb = lum(b);
    return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
  };
  const bg = parse(getComputedStyle(loading).backgroundColor);
  const ratios = ['.loader-eyebrow', '.loader-brand', '.load-percent', '.loader-status', '.loader-corner']
    .map((selector) => {
      const el = document.querySelector(selector);
      const fg = parse(getComputedStyle(el).color);
      return { selector, ratio:+contrast(fg, bg).toFixed(2) };
    });
  const coreRect = rect(core), trackRect = rect(track), percentRect = rect(percent), cornerRect = rect(corner);
  const plan = document.querySelector('.loader-plan');
  const planSvg = plan?.querySelector('svg');
  const planRect = plan ? rect(plan) : null;
  const planSvgRect = planSvg ? rect(planSvg) : null;
  const boundaryStyle = boundary ? getComputedStyle(boundary) : null;
  const place = document.querySelector('.loader-place');
  const placesGroup = document.querySelector('.loader-places');
  const placesStyle = placesGroup ? getComputedStyle(placesGroup) : null;
  const placesDisplay = placesStyle ? placesStyle.display : null;
  const pointsHidden = placesDisplay === 'none';
  const placeOpacities = [...document.querySelectorAll('.loader-place')]
    .map((el) => Number.parseFloat(getComputedStyle(el).opacity) || 0);
  const viewBox = (document.querySelector('.loader-plan svg')?.getAttribute('viewBox') || '')
    .split(/\s+/).map(Number);
  const expectedPlanAspect = viewBox.length === 4 ? viewBox[2] / viewBox[3] : null;
  const viewBoxValid = viewBox.length === 4 && viewBox.every(Number.isFinite) &&
    viewBox[2] > 0 && viewBox[3] > 0;
  const scale = viewBoxValid && planSvgRect
    ? Math.min(planSvgRect.width / viewBox[2], planSvgRect.height / viewBox[3]) : null;
  const dotDiameters = [...document.querySelectorAll('.loader-place')]
    .map((el) => Number.parseFloat(el.getAttribute('r') || '0') * 2 * (scale || 0))
    .filter((value) => Number.isFinite(value));
  const expectedPlanWidth = expectedPlanAspect === null ? null
    : Math.min(innerWidth * 0.78, 720, (innerHeight - 40) * expectedPlanAspect);
  const planClearance = planSvgRect ? {
    left: +planSvgRect.left.toFixed(2),
    top: +planSvgRect.top.toFixed(2),
    right: +(innerWidth - planSvgRect.right).toFixed(2),
    bottom: +(innerHeight - planSvgRect.bottom).toFixed(2),
  } : null;
  const planFitsWith20px = Boolean(planClearance) &&
    planClearance.left >= 19.5 && planClearance.top >= 19.5 &&
    planClearance.right >= 19.5 && planClearance.bottom >= 19.5;
  const boundaryAttrEffect = boundary?.getAttribute('vector-effect') || '';
  const boundaryCssEffect = boundaryStyle?.vectorEffect || boundaryStyle?.getPropertyValue('vector-effect') || '';
  const boundaryNonScaling = `${boundaryAttrEffect} ${boundaryCssEffect}`.includes('non-scaling-stroke');
  const boundaryComputedStroke = boundaryStyle ? Number.parseFloat(boundaryStyle.strokeWidth) : null;
  const boundaryScreenStroke = Number.isFinite(boundaryComputedStroke)
    ? (boundaryNonScaling ? boundaryComputedStroke : boundaryComputedStroke * (scale || 0)) : null;
  return {
    viewport: { width:innerWidth, height:innerHeight },
    core: coreRect,
    coreFitsViewport: coreRect.left >= -0.5 && coreRect.right <= innerWidth + 0.5 &&
      coreRect.top >= -0.5 && coreRect.bottom <= innerHeight + 0.5,
    coreAtLeast16pxInset: coreRect.width <= innerWidth - 32 + 0.5,
    trackPercentOverlap: intersects(trackRect, percentRect),
    coreCornerOverlap: intersects(coreRect, cornerRect),
    contrast: ratios,
    boundaryPresent: Boolean(boundary),
    boundaryViewBox: viewBox.length === 4 ? viewBox.join(' ') : null,
    placeDots: document.querySelectorAll('.loader-place').length,
    plan: planRect,
    planSvgRect: planSvgRect,
    planClearance,
    planFitsWith20px,
    planWidthExpected: expectedPlanWidth === null ? null : +expectedPlanWidth.toFixed(2),
    planFitsViewport: Boolean(planRect) && planRect.left >= -0.5 && planRect.right <= innerWidth + 0.5 &&
      planRect.top >= -0.5 && planRect.bottom <= innerHeight + 0.5,
    planCentered: Boolean(planRect) &&
      Math.abs((planRect.left + planRect.right) / 2 - innerWidth / 2) <= 1 &&
      Math.abs((planRect.top + planRect.bottom) / 2 - innerHeight / 2) <= 1,
    planAspectRatio: planRect && planRect.height > 0 ? +(planRect.width / planRect.height).toFixed(4) : null,
    expectedPlanAspectRatio: expectedPlanAspect === null ? null : +expectedPlanAspect.toFixed(4),
    preserveAspectRatio: planSvg?.getAttribute('preserveAspectRatio') || null,
    boundaryStrokeWidth: boundaryStyle ? Number.parseFloat(boundaryStyle.strokeWidth) : null,
    boundaryVectorEffect: boundaryAttrEffect || boundaryCssEffect || null,
    boundaryNonScaling,
    boundaryScreenStrokeWidth: boundaryScreenStroke === null ? null : +boundaryScreenStroke.toFixed(3),
    boundaryOpacity: boundaryStyle ? Number.parseFloat(boundaryStyle.opacity) : null,
    placeRadius: place ? Number.parseFloat(place.getAttribute('r') || '0') : null,
    placesDisplay,
    pointsHidden,
    placeDotDiametersMin: dotDiameters.length ? +Math.min(...dotDiameters).toFixed(3) : null,
    placeDotDiametersMax: dotDiameters.length ? +Math.max(...dotDiameters).toFixed(3) : null,
    placeOpacityMax: placeOpacities.length ? +Math.max(...placeOpacities).toFixed(3) : 0,
  };
}
"""


def wait_for_progress(page, minimum, timeout_ms):
    expression = """minimum => {
          const loading = document.querySelector('#loading');
          const track = document.querySelector('#loading .load-track');
          if (!loading || !track || loading.hidden || loading.classList.contains('error')) return false;
          const value = track.getAttribute('aria-valuenow');
          return value !== null && Number(value) >= minimum;
        }"""
    page.wait_for_function(
        expression,
        arg=minimum,
        timeout=timeout_ms,
        polling=40,
    )


def evaluate_samples(samples):
    visible = [sample for sample in samples if not sample["hidden"] and sample["pct"] is not None]
    percentages = [sample["pct"] for sample in visible]
    offsets = [sample["offset"] for sample in visible if sample["offset"] is not None]
    failures = []
    if not percentages:
        failures.append("没有采到可见百分比样本")
    else:
        if any(current < previous for previous, current in zip(percentages, percentages[1:])):
            failures.append("百分比序列出现回退")
        if percentages[-1] != 100:
            failures.append(f"最终百分比为 {percentages[-1]}，不是 100")
    if len(offsets) < 2:
        failures.append("没有采到足够的描边偏移样本")
    else:
        if any(current > previous + 0.05 for previous, current in zip(offsets, offsets[1:])):
            failures.append("stroke-dashoffset 出现增大")
        if offsets[-1] > 0.05:
            failures.append(f"最终 stroke-dashoffset 为 {offsets[-1]}，未归零")
    return {
        "passed": not failures,
        "failures": failures,
        "visible_sample_count": len(visible),
        "percent_min": percentages[0] if percentages else None,
        "percent_max": percentages[-1] if percentages else None,
        "offset_start": offsets[0] if offsets else None,
        "offset_end": offsets[-1] if offsets else None,
    }


def run(args):
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    report = {"url": args.url, "rate_mbps": args.rate_mbps, "viewports": []}
    failed = False
    with sync_playwright() as playwright:
        for viewport in VIEWPORTS:
            browser = playwright.chromium.launch(
                headless=True,
                args=["--single-process", "--no-sandbox", "--enable-unsafe-swiftshader"],
            )
            try:
                context = browser.new_context(
                    viewport={"width": viewport["width"], "height": viewport["height"]},
                    has_touch=viewport["touch"],
                    is_mobile=viewport["touch"],
                    device_scale_factor=1,
                    reduced_motion="no-preference",
                )
                context.add_init_script("try { localStorage.setItem('swun-atlas-first-hint-seen', '1'); } catch (e) {}")
                context.add_init_script(SAMPLE_INIT)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                cdp = context.new_cdp_session(page)
                cdp.send("Network.enable")
                cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
                bytes_per_second = args.rate_mbps * 1024 * 1024 / 8
                cdp.send(
                    "Network.emulateNetworkConditions",
                    {
                        "offline": False,
                        "latency": 40,
                        "downloadThroughput": bytes_per_second,
                        "uploadThroughput": 128 * 1024,
                        "connectionType": "cellular4g",
                    },
                )
                page.goto(args.url, wait_until="domcontentloaded", timeout=180_000)
                shots = []
                layout_at_40 = None
                for target, label in SHOTS:
                    wait_for_progress(page, target, 240_000)
                    if target == 40:
                        layout_at_40 = page.evaluate(MEASURE_JS)
                    state = page.evaluate(
                        """() => ({
                          pct: Number(document.querySelector('#loading .load-track').getAttribute('aria-valuenow')),
                          offset: Number.parseFloat(getComputedStyle(
                            document.querySelector('#loading .loader-boundary')).strokeDashoffset),
                          status: document.querySelector('#loading .loader-status').textContent,
                        })"""
                    )
                    path = output / f"{viewport['name']}-{label}.png"
                    page.screenshot(path=str(path), type="png")
                    shots.append({
                        "label": label,
                        "target": target,
                        "actual_pct": state["pct"],
                        "stroke_dashoffset": round(state["offset"], 3),
                        "status": state["status"],
                        "path": str(path),
                    })
                page.wait_for_function(
                    "() => Boolean(document.querySelector('#loading')?.hidden)",
                    timeout=240_000,
                )
                page.wait_for_timeout(600)
                samples = page.evaluate("() => window.__loaderSamples")
                sample_check = evaluate_samples(samples)
                layout_failures = []
                if not layout_at_40:
                    layout_failures.append("缺少 40% 布局测量")
                else:
                    if not layout_at_40["coreFitsViewport"]:
                        layout_failures.append("锁定组超出视口")
                    if not layout_at_40["coreAtLeast16pxInset"]:
                        layout_failures.append("锁定组宽度大于视口宽 - 32px")
                    if layout_at_40["trackPercentOverlap"]:
                        layout_failures.append("进度轨道与百分比重叠")
                    if layout_at_40["coreCornerOverlap"]:
                        layout_failures.append("锁定组与左下角标重叠")
                    low = [item for item in layout_at_40["contrast"] if item["ratio"] < 4.5]
                    if low:
                        layout_failures.append(f"低对比文字: {low}")
                    if not layout_at_40["boundaryPresent"]:
                        layout_failures.append("缺少校界 SVG")
                    if not layout_at_40["planFitsViewport"]:
                        layout_failures.append("校界图纸超出视口")
                    if not layout_at_40["planFitsWith20px"]:
                        layout_failures.append(
                            f"校界图纸四周净空不足 20px: {layout_at_40['planClearance']}"
                        )
                    if not layout_at_40["planCentered"]:
                        layout_failures.append("校界图纸未居中")
                    if layout_at_40["plan"] is None or abs(
                        layout_at_40["plan"]["width"] - layout_at_40["planWidthExpected"]
                    ) > 1:
                        layout_failures.append(
                            "校界图纸宽度不是 min(78vw, 720px, (100dvh-40px)×viewBox比例)"
                        )
                    expected_aspect = layout_at_40["expectedPlanAspectRatio"]
                    actual_aspect = layout_at_40["planAspectRatio"]
                    if expected_aspect is None or actual_aspect is None or abs(actual_aspect - expected_aspect) > 0.02:
                        layout_failures.append("校界图纸宽高比未由 viewBox 决定")
                    if layout_at_40["preserveAspectRatio"] != "xMidYMid meet":
                        layout_failures.append("校界 SVG 未使用 xMidYMid meet")
                    if (layout_at_40["boundaryScreenStrokeWidth"] is None or
                            layout_at_40["boundaryScreenStrokeWidth"] + 1e-6 < 1.0):
                        layout_failures.append(
                            f"校界屏幕线宽不足 1.0px: {layout_at_40['boundaryScreenStrokeWidth']}"
                        )
                    if (not layout_at_40["boundaryNonScaling"] or
                            (layout_at_40["boundaryStrokeWidth"] or 0) < 1.0):
                        layout_failures.append(
                            "校界轮廓未使用 non-scaling-stroke 或 stroke-width < 1px"
                        )
                    if layout_at_40["boundaryOpacity"] is None or abs(
                        layout_at_40["boundaryOpacity"] - 0.22
                    ) > 0.005:
                        layout_failures.append("校界轮廓不透明度不是 0.22")
                    if not layout_at_40["pointsHidden"]:
                        if (layout_at_40["placeDotDiametersMin"] is None or
                                layout_at_40["placeDotDiametersMin"] + 1e-6 < 3.0):
                            layout_failures.append(
                                f"地点圆点最小屏幕直径不足 3.0px: {layout_at_40['placeDotDiametersMin']}"
                            )
                        if not layout_at_40["placeDots"]:
                            layout_failures.append("地点圆点图层为空")
                    elif layout_at_40["placesDisplay"] != "none":
                        layout_failures.append("地点圆点按隐藏验收但图层 display 不是 none")
                    if abs(layout_at_40["placeOpacityMax"] - 0.20) > 0.005:
                        layout_failures.append("地点圆点最终不透明度不是 0.20")
                if errors:
                    layout_failures.append(f"页面错误: {errors}")
                passed = sample_check["passed"] and not layout_failures
                failed = failed or not passed
                item = {
                    "viewport": viewport["name"],
                    "passed": passed,
                    "shots": shots,
                    "samples": sample_check,
                    "layout": layout_at_40,
                    "layout_failures": layout_failures,
                }
                report["viewports"].append(item)
                print(
                    f"[{'PASS' if passed else 'FAIL'}] {viewport['name']} "
                    f"pct={sample_check['percent_min']}→{sample_check['percent_max']} "
                    f"offset={sample_check['offset_start']}→{sample_check['offset_end']}"
                )
                for failure in sample_check["failures"] + layout_failures:
                    print(f"  - {failure}")
                context.close()
            finally:
                browser.close()
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8733/")
    parser.add_argument("--output", default="work/ui-redesign-20261227/loader-shots")
    parser.add_argument("--rate-mbps", type=float, default=1.6)
    args = parser.parse_args()
    sys.exit(run(args))


if __name__ == "__main__":
    main()
