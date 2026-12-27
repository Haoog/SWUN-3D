---
id: MEM-UI-003
type: postmortem
status: superseded
scope: SWUN 3D atlas 加载页、焦点环、错误态与视觉门禁
tags: ui,loader,focus,error-state,accessibility
created: 2026-12-27
updated: 2026-12-28
prevention: loader_gate 锁定 xMidYMid meet、居中/视口/宽度/宽高比、stroke 1.4/.22、r 2.2/.20；layout_gate 与静态测试锁定文本焦点环墨色、按钮赭红；测试固定重新加载按钮与 sky fetchAsset 流式路径，保留 sha256 与 fetch 三选项。
related_files: atlas/src/loader.js,atlas/src/main.js,atlas/style.css,tools/ui/loader_gate.py,tools/ui/layout_gate.py
related_tests: atlas/test/loader.test.mjs,atlas/test/layout.test.mjs,tools/ui/loader_gate.py,tools/ui/layout_gate.py
---

# 加载图纸必须完整居中且焦点环按控件语义着色

> 2026-12-28：图纸尺寸与线宽/点径的旧契约（min(78vw,720px)、stroke 1.4、r 2.2）已被 [MEM-UI-004](mem-ui-004-加载图纸必须按视口双维限幅并按屏幕像素定线宽点径.md) 取代；本条仅保留历史记录。

## 事件或模式

完成 UI 改版小修：加载图纸改 meet、min(78vw,720px)、viewBox 宽高比，描边 1.4/.22、地点 r=2.2/.20；文本控件焦点环改墨色、按钮仍赭红；错误态新增重新加载，404 注入后两视口点击恢复；sky 接入 fetchAsset 流式累计与 sha256 校验。layout_gate 36/36、loader_gate 2/2、atlas 119/119、viewer 3/3、check_site 151/552/0、patch_windcourt 与 memory 通过；10 张加载与 2 张错误截图逐张肉眼复看。

## 根因或有效原因

slice 与过低不透明度会把校园图纸裁切并退化为游离铅笔线；赭红焦点环在文本输入上被读作错误；错误态缺少重试入口；sky 一次性计入会造成进度跳变。

## 适用范围

SWUN 3D atlas 加载页、焦点环、错误态与视觉门禁

## 防止再次发生

loader_gate 锁定 xMidYMid meet、居中/视口/宽度/宽高比、stroke 1.4/.22、r 2.2/.20；layout_gate 与静态测试锁定文本焦点环墨色、按钮赭红；测试固定重新加载按钮与 sky fetchAsset 流式路径，保留 sha256 与 fetch 三选项。
