---
id: MEM-PERF-001
type: postmortem
status: active
scope: performance
tags: cdn, custom-domain, browser, transfer
created: 2026-12-21
updated: 2026-12-21
prevention: 大模型资源必须分别测量用户浏览器访问源站和 CDN 的传输表现，页面部署不能只看自动化浏览器的结果。
related_files: atlas/build.mjs, atlas/index.html, atlas/src/main.js
related_tests: user Chrome smoke, asset header check
---

# 自定义域名和 CDN 的传输表现需要分别测量

## 事件

拆分后的首页已经很小，但用户 Chrome 通过自定义域名获取 12.6 MB 模型资源时速度很慢。自动化浏览器访问 GitHub Pages 资源的表现更好，二者结论不一致。

## 根因

自定义域名经过本机代理和生产机路径，传输表现与 GitHub CDN 不同。只使用自动化浏览器和单一域名测试，无法暴露用户实际链路的问题。

## 有效做法

自定义域名页面使用 GitHub CDN 的模型、附加数据和天空图，生产机保留同版本副本。入口 HTML 设置实时校验，资源继续使用可缓存策略。最终在用户当前 Chrome 中确认完整场景启动。

## 适用范围

适用于大模型、视频、纹理和其他静态资源经过多个域名或代理路径传输的项目。

## 防止再次发生

性能记录必须同时包含 HTML、主模型和附加资源的大小、响应状态、传输时间和实际浏览器结果。用户指定的域名优先级高于备用预览地址。
