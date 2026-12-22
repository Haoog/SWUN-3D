---
id: MEM-DEPLOY-002
type: postmortem
status: active
scope: web-runtime
tags: split-assets, startup, placeholder, regression
created: 2026-12-21
updated: 2026-12-21
prevention: 外置资源模式必须用内容长度判断内嵌数据是否有效，并通过浏览器测试确认外部资源真的被请求和解压。
related_files: atlas/src/main.js, atlas/build.mjs, atlas/test/static.test.mjs
related_tests: npm --prefix atlas test, browser asset smoke
---

# 拆分资源后空占位节点会阻塞外部模型加载

## 事件

拆分构建已经生成 `scene.gz` 和 `atlas-details.gz`，但页面仍然停在“正在展开校园”。HTML 中的空 `scene-data` 节点被启动代码当作有效内嵌数据，外部模型 URL 没有被使用。

## 根因

代码用节点是否存在判断内嵌数据是否可用。拆分构建为了保持模板结构保留了空节点，节点存在和节点拥有有效内容被混为一谈。

## 有效做法

启动时先读取并清理空白内容。只有内容非空时才使用内嵌数据，否则使用外部 URL。随后用真实静态服务器检查 Canvas、加载层、资源状态和控制台错误。

## 适用范围

适用于 HTML 模板保留占位节点、可选内嵌资源和外部资源回退的场景。

## 防止再次发生

所有拆分构建都要包含一个浏览器启动测试。测试需要确认 `scene.gz`、附加数据和天空图被请求，加载层隐藏，Canvas 存在，页面没有错误。
