---
id: MEM-UI-002
type: good-pattern
status: active
scope: SWUN 3D atlas 加载页、拆分资源进度与视觉门禁
tags: ui,loader,progress,layout
created: 2026-12-27
updated: 2026-12-27
prevention: atlas/test/loader.test.mjs 固定进度结构、流式 reader 与 fetch 三个关键选项；tools/ui/loader_gate.py 以 1.6 Mbps 关缓存断言百分比与 stroke-dashoffset 单调收敛、320px 锁定组宽和 4.5:1 对比度；tools/ui/layout_gate.py 将 loading 纳入 36 项几何矩阵并按前景层忽略被遮挡网格。
related_files: atlas/index.html,atlas/style.css,atlas/src/main.js,atlas/src/loader.js,tools/ui/layout_gate.py,tools/ui/loader_gate.py
related_tests: atlas/test/loader.test.mjs,atlas/test/layout.test.mjs,tools/ui/loader_gate.py
---

# 加载页必须用真实字节驱动图纸描边与百分比

## 事件或模式

完成加载页「图纸展开」重做：以 scene/details/sky 解码后真实字节驱动百分比与校界描边，内联场景降级为满轮廓呼吸态；保留纸面图册、错误态、420ms 交叉淡出与 reduced-motion。layout_gate 36/36、1.6Mbps 双视口 loader_gate 均通过（0→100、offset 3733.53→0、320px core 276px、最低对比 4.55:1）；atlas 116/116、viewer 3/3、check_site 151 envelopes/552 paths/0 warnings、patch_windcourt 与 memory 检查通过。

## 根因或有效原因

加载页是用户第一印象，视觉完整之外还必须把等待时间转化成可理解的进展；内联校界与真实下载字节绑定，可在无额外请求的情况下呈现有品牌、可验证且不伪造的进度。

## 适用范围

SWUN 3D atlas 加载页、拆分资源进度与视觉门禁

## 防止再次发生

atlas/test/loader.test.mjs 固定进度结构、流式 reader 与 fetch 三个关键选项；tools/ui/loader_gate.py 以 1.6 Mbps 关缓存断言百分比与 stroke-dashoffset 单调收敛、320px 锁定组宽和 4.5:1 对比度；tools/ui/layout_gate.py 将 loading 纳入 36 项几何矩阵并按前景层忽略被遮挡网格。
