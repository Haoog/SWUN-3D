---
id: MEM-UI-001
type: good-pattern
status: active
scope: web-runtime
tags: ui,layout,accessibility,visual
created: 2026-12-27
updated: 2026-12-27
prevention: 以 tools/ui/layout_gate.py（6 视口×5 状态，检查重叠/出框/触控/对比度/间距，含 --self-test 故障注入）和 atlas/test/layout.test.mjs（令牌、圆角、backdrop-filter、钩子、≤10 媒体查询）作为发布前门禁；先在旧版上报红再验收新版。
related_files: atlas/style.css,atlas/index.html,tools/ui/layout_gate.py,atlas/test/layout.test.mjs
related_tests: atlas/test/layout.test.mjs
---

# UI 改版必须有纸上表面、几何门禁与静态设计契约

## 事件或模式

完成「纸上校园图册」UI 整体改版：重写 atlas/style.css（733→     771 行，32→9 个媒体查询），合并顶栏并移入 footerline，新增 tools/ui/layout_gate.py（旧版 30/30 报红，新版 30/30 通过，自检通过）与 atlas/test/layout.test.mjs；atlas 113/113、viewer 3/3、check_site、patch_windcourt、站点 byte 新鲜度通过；memory.test 在 /private/tmp 可写副本 3/3 通过（仓库内 .git 只读 EPERM）。

## 根因或有效原因

旧版丑的根因是暗绿渐晕与半透明玻璃堆叠、无纸面对比的浮字和 32 个补丁式媒体查询；只换色不改结构无法解决 320px 下的重叠与触控问题。

## 适用范围

web-runtime

## 防止再次发生

以 tools/ui/layout_gate.py（6 视口×5 状态，检查重叠/出框/触控/对比度/间距，含 --self-test 故障注入）和 atlas/test/layout.test.mjs（令牌、圆角、backdrop-filter、钩子、≤10 媒体查询）作为发布前门禁；先在旧版上报红再验收新版。
