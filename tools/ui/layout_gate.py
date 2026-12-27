#!/usr/bin/env python3
"""Geometry, contrast and touch-size gate for the campus atlas UI.

The gate drives the built qa page with Playwright (the same headless Chromium
path used by tools/realism/capture_views.py), but it does not use the ?qa=1
scene-only mode: all HUD and dialog states stay visible for measurement.
"""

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

STATES = ["loading", "orbit", "walk", "map", "lighting", "more"]

CHROME_SELECTORS = [
    ".loader-core",
    ".loader-emblem",
    ".loader-eyebrow",
    ".loader-brand",
    ".loader-progress",
    ".load-track",
    ".load-percent",
    ".loader-status",
    ".loader-corner",
    ".masthead .identity",
    ".primary",
    ".segmented",
    ".toolstrip",
    ".film-button",
    ".sightline",
    ".mini-map",
    ".navigation",
    ".tour-progress",
    ".walk-pad",
    ".popover:not([hidden])",
    "#restore:not([hidden])",
    ".observation-ui:not([hidden])",
    "dialog[open]",
]

CONTRAST_SELECTORS = [
    ".loader-eyebrow",
    ".loader-brand",
    ".load-percent",
    ".loader-status",
    ".loader-corner",
    ".masthead .identity h1",
    ".masthead .identity p",
    ".place-category",
    "#place-name",
    ".place-description",
    ".place-action",
    ".footerline",
    ".map-caption",
    ".marker-button",
    ".index-group button",
    ".map-note",
    ".dialog-head h2",
    ".dialog-head p",
    ".segmented button",
    ".popover button",
]

COLLECT_JS = r"""
(args) => {
  const { chromeSelectors, contrastSelectors, width, height, coarse } = args;
  const failures = [];
  const metrics = {};
  const styleCache = new Map();
  const csOf = (el) => {
    let cs = styleCache.get(el);
    if (!cs) { cs = getComputedStyle(el); styleCache.set(el, cs); }
    return cs;
  };
  const isVisible = (el) => {
    if (!el || !el.isConnected) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 0.5 || r.height < 0.5) return false;
    const cs = csOf(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.visibility === 'collapse') return false;
    if (parseFloat(cs.opacity) === 0) return false;
    if (el.closest('[hidden]')) return false;
    return true;
  };
  const rectOf = (r) => ({
    left: +r.left.toFixed(2), top: +r.top.toFixed(2),
    right: +r.right.toFixed(2), bottom: +r.bottom.toFixed(2),
    width: +r.width.toFixed(2), height: +r.height.toFixed(2),
  });
  const describe = (el) => {
    const tag = el.tagName.toLowerCase();
    const cls = typeof el.className === 'string' && el.className.trim()
      ? '.' + el.className.trim().split(/\s+/).join('.') : '';
    return tag + cls;
  };

  const dialog = document.querySelector('dialog[open]');
  const loadingLayer = document.querySelector('#loading:not([hidden])');
  metrics.modalOpen = Boolean(dialog);
  metrics.pointerCoarse = matchMedia('(pointer: coarse)').matches;
  if (metrics.pointerCoarse !== coarse) {
    failures.push({ check: 'emulation', message: `pointer coarse mismatch: expected ${coarse}, got ${metrics.pointerCoarse}` });
  }
  if (dialog?.id === 'map-dialog') {
    const searchField = dialog.querySelector('.search-input');
    const searchInput = dialog.querySelector('#search');
    if (searchField && searchInput) {
      const fieldStyle = csOf(searchField);
      const inkColor = csOf(document.querySelector('#atlas')).color;
      const focused = document.activeElement === searchInput;
      const outlineColor = fieldStyle.outlineColor;
      const outlineWidth = Number.parseFloat(fieldStyle.outlineWidth);
      metrics.searchFocusRing = { focused, outlineColor, outlineWidth, expectedInk: inkColor };
      if (focused && (outlineColor !== inkColor || outlineWidth < 2)) {
        failures.push({
          check: 'focus-ring',
          message: `.search-input 焦点环应为墨色 2px，实际 ${outlineColor} / ${outlineWidth}px`,
          detail: metrics.searchFocusRing,
        });
      }
    }
  }

  // 1. Chrome rectangles: inside viewport + no unintended overlap.
  const chrome = [];
  const seen = new Set();
  for (const sel of chromeSelectors) {
    for (const el of document.querySelectorAll(sel)) {
      if (!isVisible(el) || seen.has(el)) continue;
      seen.add(el);
      chrome.push({ sel, el, rect: rectOf(el.getBoundingClientRect()) });
    }
  }
  for (const c of chrome) {
    const r = c.rect;
    if (r.left < -0.5 || r.top < -0.5 || r.right > width + 0.5 || r.bottom > height + 0.5) {
      failures.push({ check: 'viewport', message: `${c.sel} 超出视口`, detail: r });
    }
  }
  let overlapCount = 0;
  for (let i = 0; i < chrome.length; i++) {
    for (let j = i + 1; j < chrome.length; j++) {
      const a = chrome[i], b = chrome[j];
      if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
      // The loading sheet is an opaque foreground layer; underlying chrome is not visible through it.
      const aInLoader = Boolean(a.el.closest('#loading'));
      const bInLoader = Boolean(b.el.closest('#loading'));
      if (loadingLayer && aInLoader !== bInLoader) continue;
      // A modal dialog is the top layer; its overlap with background chrome is intentional.
      if (dialog && (a.el === dialog || b.el === dialog)) continue;
      const ow = Math.min(a.rect.right, b.rect.right) - Math.max(a.rect.left, b.rect.left);
      const oh = Math.min(a.rect.bottom, b.rect.bottom) - Math.max(a.rect.top, b.rect.top);
      if (ow > 0.5 && oh > 0.5) {
        overlapCount += 1;
        failures.push({
          check: 'overlap',
          message: `${a.sel} 与 ${b.sel} 重叠 ${ow.toFixed(1)}×${oh.toFixed(1)}px`,
          detail: { a: a.rect, b: b.rect },
        });
      }
    }
  }
  metrics.chrome = chrome.map((c) => ({ selector: c.sel, ...c.rect }));
  metrics.overlapCount = overlapCount;

  // Loading title group keeps a 16px inset on both sides, including at 320px.
  const loaderCore = document.querySelector(".loader:not(.error) .loader-core");
  metrics.loaderCoreWidth = null;
  if (isVisible(loaderCore)) {
    const width_ = loaderCore.getBoundingClientRect().width;
    metrics.loaderCoreWidth = +width_.toFixed(2);
    if (width_ > width - 32 + 0.5) {
      failures.push({
        check: "loader-width",
        message: `.loader-core 宽 ${width_.toFixed(1)}px > 视口宽 - 32px`,
        detail: rectOf(loaderCore.getBoundingClientRect()),
      });
    }
  }

  // Loading diagram: SVG fits inside viewport with >=20px clearance, and its
  // stroke/dots pass in actual CSS pixels after viewBox scaling.
  const loaderDiagram = {
    measured: false,
    plan: null,
    clearance: null,
    fitsWith20px: null,
    viewBox: null,
    scale: null,
    boundaryPresent: false,
    vectorEffect: null,
    nonScalingStroke: false,
    strokeWidthComputed: null,
    strokeWidthScreen: null,
    strokeOpacity: null,
    placesLayerDisplay: null,
    pointsHidden: false,
    placeCount: 0,
    dotDiameterScreenMin: null,
    dotDiameterRectMin: null,
    placeOpacityMax: null,
  };
  metrics.loaderDiagram = loaderDiagram;
  if (isVisible(loadingLayer)) {
    const planSvg = document.querySelector('#loading .loader-plan svg');
    if (!planSvg || !isVisible(planSvg)) {
      failures.push({ check: 'loader-plan', message: '加载态缺少可测量的 .loader-plan svg' });
    } else {
      const pr = planSvg.getBoundingClientRect();
      const plan = rectOf(pr);
      const clearance = {
        left: +pr.left.toFixed(2),
        top: +pr.top.toFixed(2),
        right: +(width - pr.right).toFixed(2),
        bottom: +(height - pr.bottom).toFixed(2),
      };
      const fitsWith20px = clearance.left >= 19.5 && clearance.top >= 19.5 &&
        clearance.right >= 19.5 && clearance.bottom >= 19.5;
      const vb = (planSvg.getAttribute('viewBox') || '').trim().split(/\s+/).map(Number);
      const vbOk = vb.length === 4 && vb.every(Number.isFinite) && vb[2] > 0 && vb[3] > 0;
      const scale = vbOk ? Math.min(pr.width / vb[2], pr.height / vb[3]) : null;
      Object.assign(loaderDiagram, {
        measured: true,
        plan,
        clearance,
        fitsWith20px,
        viewBox: vbOk ? vb.join(' ') : null,
        scale: scale === null ? null : +scale.toFixed(5),
      });
      if (!fitsWith20px) {
        failures.push({
          check: 'loader-plan',
          message: `加载图纸四周净空不足 20px（左${clearance.left}/上${clearance.top}/右${clearance.right}/下${clearance.bottom}）`,
          detail: { plan, clearance },
        });
      }
      if (!scale) {
        failures.push({ check: 'loader-plan', message: '加载图纸缺少有效 viewBox，无法换算屏幕尺寸' });
      }

      const boundary = planSvg.querySelector('.loader-boundary');
      if (!boundary) {
        failures.push({ check: 'loader-stroke', message: '加载图纸缺少校界轮廓' });
      } else {
        const bs = csOf(boundary);
        const attrEffect = boundary.getAttribute('vector-effect') || '';
        const cssEffect = bs.vectorEffect || bs.getPropertyValue('vector-effect') || '';
        const nonScalingStroke = `${attrEffect} ${cssEffect}`.includes('non-scaling-stroke');
        const strokeWidthComputed = Number.parseFloat(bs.strokeWidth);
        const strokeWidthScreen = nonScalingStroke
          ? strokeWidthComputed : strokeWidthComputed * (scale || 0);
        const strokeOpacity = Number.parseFloat(bs.opacity);
        Object.assign(loaderDiagram, {
          boundaryPresent: true,
          vectorEffect: attrEffect || cssEffect || null,
          nonScalingStroke,
          strokeWidthComputed: Number.isFinite(strokeWidthComputed) ? strokeWidthComputed : null,
          strokeWidthScreen: Number.isFinite(strokeWidthScreen) ? +strokeWidthScreen.toFixed(3) : null,
          strokeOpacity: Number.isFinite(strokeOpacity) ? strokeOpacity : null,
        });
        if (!Number.isFinite(strokeWidthScreen) || strokeWidthScreen + 1e-6 < 1.0) {
          failures.push({
            check: 'loader-stroke',
            message: `校界屏幕线宽 ${Number.isFinite(strokeWidthScreen) ? strokeWidthScreen.toFixed(3) : 'n/a'}px < 1.0px`,
            detail: {
              computed: strokeWidthComputed,
              scale,
              nonScalingStroke,
              vectorEffect: loaderDiagram.vectorEffect,
            },
          });
        }
      }

      const placesGroup = planSvg.querySelector('.loader-places');
      if (!placesGroup) {
        failures.push({ check: 'loader-places', message: '加载图纸缺少地点圆点图层' });
      } else {
        const gs = csOf(placesGroup);
        const dots = [...placesGroup.querySelectorAll('.loader-place')];
        const pointsHidden = gs.display === 'none';
        let dotDiameterScreenMin = null;
        let dotDiameterRectMin = null;
        let placeOpacityMax = 0;
        if (!pointsHidden) {
          if (!dots.length) {
            failures.push({ check: 'loader-places', message: '地点圆点图层为空' });
          }
          for (const dot of dots) {
            const radius = Number.parseFloat(dot.getAttribute('r'));
            const dr = dot.getBoundingClientRect();
            if (Number.isFinite(radius) && scale) {
              const diameter = radius * 2 * scale;
              dotDiameterScreenMin = dotDiameterScreenMin === null
                ? diameter : Math.min(dotDiameterScreenMin, diameter);
            }
            dotDiameterRectMin = dotDiameterRectMin === null
              ? Math.min(dr.width, dr.height) : Math.min(dotDiameterRectMin, dr.width, dr.height);
            placeOpacityMax = Math.max(placeOpacityMax, Number.parseFloat(csOf(dot).opacity) || 0);
          }
          if (dotDiameterScreenMin === null || dotDiameterScreenMin + 1e-6 < 3.0) {
            failures.push({
              check: 'loader-places',
              message: `地点圆点最小屏幕直径 ${dotDiameterScreenMin === null ? 'n/a' : dotDiameterScreenMin.toFixed(3)}px < 3.0px`,
              detail: { count: dots.length, dotDiameterScreenMin, dotDiameterRectMin },
            });
          }
        }
        Object.assign(loaderDiagram, {
          placesLayerDisplay: gs.display,
          pointsHidden,
          placeCount: dots.length,
          dotDiameterScreenMin: dotDiameterScreenMin === null ? null : +dotDiameterScreenMin.toFixed(3),
          dotDiameterRectMin: dotDiameterRectMin === null ? null : +dotDiameterRectMin.toFixed(3),
          placeOpacityMax: +placeOpacityMax.toFixed(3),
        });
      }
    }
  }

  // 2. Horizontal gap between the sightline card and the mini map.
  const sight = document.querySelector('.sightline');
  const mini = document.querySelector('.mini-map');
  metrics.sightMiniGap = null;
  if (isVisible(sight) && isVisible(mini)) {
    const sr = sight.getBoundingClientRect(), mr = mini.getBoundingClientRect();
    metrics.sightMiniGap = +(mr.left - sr.right).toFixed(2);
    if (metrics.sightMiniGap < 12) {
      failures.push({
        check: 'spacing',
        message: `.sightline 与 .mini-map 水平净距 ${metrics.sightMiniGap}px < 12px`,
        detail: { sight: rectOf(sr), mini: rectOf(mr) },
      });
    }
  }

  // 3. WCAG contrast against the nearest opaque background (compositing alpha).
  const parseColor = (value) => {
    if (!value || value === 'transparent') return null;
    const m = value.match(/^rgba?\(([^)]+)\)$/i);
    if (!m) return null;
    const parts = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
    if (parts.length < 3 || parts.slice(0, 3).some((n) => Number.isNaN(n))) return null;
    const a = parts.length > 3 ? parts[3] : 1;
    return { r: parts[0], g: parts[1], b: parts[2], a: Number.isNaN(a) ? 1 : a };
  };
  const blend = (fg, bg) => {
    const a = Math.max(0, Math.min(1, fg.a));
    return {
      r: fg.r * a + bg.r * (1 - a),
      g: fg.g * a + bg.g * (1 - a),
      b: fg.b * a + bg.b * (1 - a),
      a: 1,
    };
  };
  const channel = (v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  const luminance = (c) => 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b);
  const contrast = (a, b) => {
    const la = luminance(a), lb = luminance(b);
    return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
  };
  const rgb = (c) => `rgb(${Math.round(c.r)}, ${Math.round(c.g)}, ${Math.round(c.b)})`;
  const effectiveBg = (el) => {
    const layers = [];
    let node = el;
    let base = null;
    while (node && node.nodeType === 1) {
      const c = parseColor(csOf(node).backgroundColor);
      if (c && c.a > 0) {
        if (c.a >= 0.999) { base = c; break; }
        layers.unshift(c);
      }
      node = node.parentElement;
    }
    if (!base) base = { r: 233, g: 237, b: 230, a: 1 };
    let out = base;
    for (const layer of layers) out = blend(layer, out);
    return out;
  };
  const contrastResults = [];
  for (const sel of contrastSelectors) {
    for (const el of document.querySelectorAll(sel)) {
      if (!isVisible(el)) continue;
      if (dialog ? !dialog.contains(el) : Boolean(el.closest('dialog'))) continue;
      const text = (el.textContent || '').trim();
      if (!text) continue;
      const cs = csOf(el);
      let fg = parseColor(cs.color);
      if (!fg) continue;
      const bg = effectiveBg(el);
      if (fg.a < 0.999) fg = blend(fg, bg);
      const ratio = contrast(fg, bg);
      const fontSize = parseFloat(cs.fontSize);
      const weight = parseInt(cs.fontWeight, 10) || 400;
      const large = fontSize >= 24 || (fontSize >= 18.66 && weight >= 700);
      const required = large ? 3 : 4.5;
      const item = {
        selector: sel,
        text: text.slice(0, 24),
        font_size: +fontSize.toFixed(2),
        weight,
        ratio: +ratio.toFixed(2),
        required,
        fg: rgb(fg),
        bg: rgb(bg),
      };
      contrastResults.push(item);
      if (ratio + 1e-6 < required) {
        failures.push({
          check: 'contrast',
          message: `${sel}「${item.text}」对比度 ${item.ratio} < ${item.required}`,
          detail: item,
        });
      }
    }
  }
  metrics.contrast = contrastResults;

  // 4. Touch / pointer target sizes.
  const touchMinH = coarse ? 44 : 30;
  const touchMinW = coarse ? 32 : 0;
  const clickableSelector = 'button, a[href], input, select, textarea, [role="button"], [tabindex]:not([tabindex="-1"])';
  const touchTargets = [];
  for (const el of document.querySelectorAll(clickableSelector)) {
    if (el.id === 'scene') continue;
    if (!isVisible(el)) continue;
    if (dialog ? !dialog.contains(el) : Boolean(el.closest('dialog'))) continue;
    if (el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
    const cs = csOf(el);
    if (cs.pointerEvents === 'none') continue;
    if (el.tagName === 'INPUT' && ['hidden', 'radio', 'checkbox'].includes(el.type)) continue;
    const r = el.getBoundingClientRect();
    const ok = r.height + 0.01 >= touchMinH && r.width + 0.01 >= touchMinW;
    const item = {
      element: describe(el),
      text: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 20),
      width: +r.width.toFixed(1),
      height: +r.height.toFixed(1),
      ok,
    };
    touchTargets.push(item);
    if (!ok) {
      failures.push({
        check: 'touch',
        message: `${item.element} ${item.width}×${item.height} < ${touchMinW}×${touchMinH}`,
        detail: item,
      });
    }
  }
  metrics.touchTargets = touchTargets;

  return { failures, metrics };
}
"""


def parse_only(values):
    if not values:
        return None
    tokens = []
    for value in values:
        tokens.extend(token.strip() for token in value.split(",") if token.strip())
    return tokens


def selected_viewports(tokens):
    if not tokens:
        return VIEWPORTS
    chosen = []
    for vp in VIEWPORTS:
        if any(t in (vp["name"], str(vp["width"]), f'{vp["width"]}x{vp["height"]}') for t in tokens):
            chosen.append(vp)
    return chosen


def open_site(playwright, url, viewport):
    browser = playwright.chromium.launch(
        headless=True,
        args=["--single-process", "--no-sandbox", "--enable-unsafe-swiftshader"],
    )
    context = browser.new_context(
        viewport={"width": viewport["width"], "height": viewport["height"]},
        has_touch=viewport["touch"],
        is_mobile=viewport["touch"],
        device_scale_factor=1,
        reduced_motion="reduce",
    )
    context.add_init_script(
        "try { localStorage.setItem('swun-atlas-first-hint-seen', '1'); } catch (e) {}"
    )
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url, wait_until="domcontentloaded", timeout=180_000)
    page.wait_for_function(
        """() => {
          const loading = document.querySelector('#loading');
          return Boolean(loading) && (loading.hidden || loading.classList.contains('error'));
        }""",
        timeout=180_000,
    )
    if page.evaluate("() => document.querySelector('#loading').classList.contains('error')"):
        message = page.evaluate("() => document.querySelector('#loading p')?.textContent || '场景加载失败'")
        browser.close()
        raise RuntimeError(message)
    page.evaluate("() => document.fonts ? document.fonts.ready.then(() => true) : true")
    page.wait_for_timeout(450)
    return browser, context, page, errors


def reset_state(page):
    page.keyboard.press("Escape")
    page.wait_for_timeout(60)
    page.evaluate(
        """() => {
          document.querySelectorAll('dialog[open]').forEach((dialog) => dialog.close());
          for (const id of ['lighting', 'more']) {
            const popover = document.getElementById(id);
            if (popover && !popover.hidden) {
              document.querySelector(`[data-action="${id}"]`)?.click();
            }
          }
          const orbit = document.querySelector('.segmented [data-action="orbit"]');
          if (orbit && orbit.getAttribute('aria-pressed') !== 'true') orbit.click();
          const loading = document.getElementById('loading');
          if (loading) {
            loading.hidden = true;
            loading.classList.remove('is-leaving');
          }
        }"""
    )
    page.wait_for_timeout(200)


def apply_state(page, state):
    reset_state(page)
    if state == "orbit":
        return []
    problems = []
    if state == "loading":
        shown = page.evaluate(
            """() => {
              const loading = document.getElementById('loading');
              if (!loading) return false;
              loading.hidden = false;
              loading.classList.remove('is-leaving', 'error', 'is-indeterminate');
              const track = loading.querySelector('.load-track');
              const percent = loading.querySelector('.load-percent');
              const fill = loading.querySelector('.load-fill');
              if (track) track.setAttribute('aria-valuenow', '42');
              if (percent) percent.textContent = '42%';
              if (fill) fill.style.transform = 'scaleX(0.42)';
              return true;
            }"""
        )
        if not shown:
            problems.append("缺少 #loading")
        page.wait_for_timeout(80)
    elif state == "walk":
        clicked = page.evaluate(
            """() => {
              const button = document.querySelector('.segmented [data-action="walk"]');
              if (!button) return false;
              button.click();
              return true;
            }"""
        )
        if not clicked:
            problems.append("缺少 .segmented [data-action=walk]")
        page.wait_for_timeout(250)
    elif state == "map":
        clicked = page.evaluate(
            """() => {
              const button = document.querySelector('.toolstrip [data-action="map"]');
              if (!button) return false;
              button.click();
              return true;
            }"""
        )
        if not clicked:
            problems.append("缺少 .toolstrip [data-action=map]")
        page.wait_for_timeout(450)
    elif state == "lighting":
        clicked = page.evaluate(
            """() => {
              const button = document.querySelector('.toolstrip [data-action="lighting"]');
              if (!button) return false;
              button.click();
              return true;
            }"""
        )
        if not clicked:
            problems.append("缺少 .toolstrip [data-action=lighting]")
        page.wait_for_timeout(200)
    elif state == "more":
        clicked = page.evaluate(
            """() => {
              const button = document.querySelector('.toolstrip [data-action="more"]');
              if (!button) return false;
              button.click();
              return true;
            }"""
        )
        if not clicked:
            problems.append("缺少 .toolstrip [data-action=more]")
        page.wait_for_timeout(200)
    return problems


def evaluate_case(page, output, viewport, state, problems):
    width, height = viewport["width"], viewport["height"]
    result = page.evaluate(
        COLLECT_JS,
        {
            "chromeSelectors": CHROME_SELECTORS,
            "contrastSelectors": CONTRAST_SELECTORS,
            "width": width,
            "height": height,
            "coarse": viewport["touch"],
        },
    )
    filename = f'{viewport["name"]}-{state}.png'
    page.screenshot(path=str(output / filename), type="png")
    failures = list(result["failures"])
    for problem in problems:
        failures.append({"check": "state", "message": problem})
    return {
        "viewport": viewport["name"],
        "width": width,
        "height": height,
        "pointer": "coarse" if viewport["touch"] else "fine",
        "state": state,
        "screenshot": filename,
        "passed": not failures,
        "failure_count": len(failures),
        "failures": failures,
        "metrics": result["metrics"],
    }


def write_report(output, report):
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def run_gate(args):
    tokens = parse_only(args.only)
    viewports = selected_viewports(tokens)
    if not viewports:
        raise SystemExit(f"--only 没有匹配任何视口: {tokens}")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    cases = []
    page_errors = {}
    with sync_playwright() as playwright:
        for viewport in viewports:
            browser, context, page, errors = open_site(playwright, args.url, viewport)
            try:
                for state in STATES:
                    problems = apply_state(page, state)
                    cases.append(evaluate_case(page, output, viewport, state, problems))
            finally:
                if errors:
                    page_errors[viewport["name"]] = errors
                browser.close()
    failed = [case for case in cases if not case["passed"]]
    worst = max(failed, key=lambda case: case["failure_count"])["screenshot"] if failed else None
    report = {
        "url": args.url,
        "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "viewports": [vp["name"] for vp in viewports],
        "states": STATES,
        "summary": {
            "total": len(cases),
            "passed": len(cases) - len(failed),
            "failed": len(failed),
            "worst": worst,
        },
        "page_errors": page_errors,
        "cases": cases,
    }
    write_report(output, report)
    for case in cases:
        status = "PASS" if case["passed"] else f'FAIL({case["failure_count"]})'
        print(f'[{status}] {case["viewport"]} {case["state"]}')
    print(
        f'LAYOUT-GATE total={len(cases)} passed={len(cases) - len(failed)} failed={len(failed)}'
    )
    if worst:
        print(f"worst: {output / worst}")
    return 1 if failed else 0


def run_self_test(args):
    viewport = {"name": "1440x900", "width": 1440, "height": 900, "touch": False}
    output = Path(args.output or "/tmp/ui-selftest")
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser, context, page, errors = open_site(playwright, args.url, viewport)
        try:
            page.add_style_tag(
                content="""
                .sightline {
                  left: 800px !important; right: auto !important; bottom: 40px !important;
                  width: 420px !important; background: #9a9a9a !important;
                }
                .sightline * { color: #9a9a9a !important; }
                .mini-map {
                  left: 900px !important; right: auto !important; bottom: 40px !important;
                }
                """
            )
            page.wait_for_timeout(250)
            case = evaluate_case(page, output, viewport, "selftest", [])
        finally:
            browser.close()
    overlap_detected = any(f["check"] == "overlap" for f in case["failures"])
    contrast_detected = any(f["check"] == "contrast" for f in case["failures"])
    passed = overlap_detected and contrast_detected
    report = {
        "self_test": {
            "injected": True,
            "overlap_detected": overlap_detected,
            "contrast_detected": contrast_detected,
            "passed": passed,
            "failure_count": case["failure_count"],
        },
        "case": case,
    }
    write_report(output, report)
    print(
        "SELF-TEST overlap_detected={} contrast_detected={} failures={} -> {}".format(
            overlap_detected, contrast_detected, case["failure_count"],
            "PASS" if passed else "FAIL",
        )
    )
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8731/")
    parser.add_argument("--output", default="work/ui-redesign-20261227/gate")
    parser.add_argument("--only", nargs="+", help="viewport filter, e.g. 320 1440 or 320x680")
    parser.add_argument("--self-test", action="store_true",
                        help="inject overlap + low contrast and require the gate to catch them")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test(args))
    sys.exit(run_gate(args))


if __name__ == "__main__":
    main()
