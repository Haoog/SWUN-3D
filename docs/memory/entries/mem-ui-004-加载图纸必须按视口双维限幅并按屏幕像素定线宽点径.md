---
id: MEM-UI-004
type: postmortem
status: active
scope: SWUN 3D atlas 加载页与响应式视觉门禁
tags: ui,loader,responsive,geometry-gate
created: 2026-12-27
updated: 2026-12-27
prevention: layout_gate 对 6 视口 loading 断言 SVG 四周净空≥20px、屏幕线宽≥1.0px、点径≥3.0px（或点层 display:none）；loader_gate 覆盖 6 视口并以 1.6Mbps 验证真实进度；loader.test.mjs 固定 --plan-ratio 双维限幅、non-scaling-stroke 1.2px、resize/orientationchange 重算与 1.8/scale 反算。
related_files: atlas/style.css,atlas/src/loader.js,tools/ui/layout_gate.py,tools/ui/loader_gate.py
related_tests: atlas/test/loader.test.mjs,tools/ui/layout_gate.py,tools/ui/loader_gate.py
---

# 加载图纸必须按视口双维限幅并按屏幕像素定线宽点径

## 事件或模式

修复加载校界短横屏裁切与小屏亚像素：CSS 按宽高双维限幅并写入 --plan-ratio，校界采用 non-scaling-stroke 1.2px，地点按 max(2.2,1.8/scale) 重算；layout_gate 新增 6 视口 loading 的 20px 净空/屏幕线宽/点径断言，gate-prefix 6 个 loading 全红、gate-final 36/36 全绿；loader_gate 6/6、atlas 119/119、viewer 3/3、check_site 151/552/0、20 张 1.6Mbps 时序图逐张复看通过，site 与新鲜构建 cmp 一致。

## 根因或有效原因

只按宽度定尺寸会在短横屏裁切；SVG user unit 的描边与半径经 viewBox 缩放后会在窄屏退化为亚像素，属性值合格不等于屏幕可读。

## 适用范围

SWUN 3D atlas 加载页与响应式视觉门禁

## 防止再次发生

layout_gate 对 6 视口 loading 断言 SVG 四周净空≥20px、屏幕线宽≥1.0px、点径≥3.0px（或点层 display:none）；loader_gate 覆盖 6 视口并以 1.6Mbps 验证真实进度；loader.test.mjs 固定 --plan-ratio 双维限幅、non-scaling-stroke 1.2px、resize/orientationchange 重算与 1.8/scale 反算。
