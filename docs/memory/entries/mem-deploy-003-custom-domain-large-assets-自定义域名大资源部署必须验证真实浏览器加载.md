---
id: MEM-DEPLOY-003-CUSTOM-DOMAIN-LARGE-ASSETS
type: postmortem
status: active
scope: deployment
tags: deployment
created: 2026-12-22
updated: 2026-12-22
prevention: 发布前对每个真实域名执行首页、资源哈希、缓存策略和真实 Chrome WebGL 验收。拆分资源使用浏览器可访问的 .json 文件名承载 gzip 字节，构建器为外部资源生成版本查询参数并以 mode cors、cache no-store、credentials omit 请求。自定义域名若独立主机传输大资源异常，优先使用经过真实浏览器验证的 CDN 或 Pages 承载层，并保留旧 release 软链接用于回滚。
related_files:
  - atlas/build.mjs
  - atlas/src/main.js
  - atlas/preview.mjs
  - atlas/index.html
  - .github/workflows/ci.yml
related_tests:
  - atlas/test/static.test.mjs
---

# 自定义域名大资源部署必须验证真实浏览器加载

## 事件或模式

修复 swun.waynote.ink 旧部署、公网大文件传输慢、跨域资源缓存与浏览器拦截问题，当前域名通过保留自定义入口的 Pages iframe 稳定加载 b912cab 版本，并完成真实 Chrome 验收

## 根因或有效原因

swun.waynote.ink 独立运行在 waynote-travel 服务器，直接提供 12.7 MB 场景文件时公网传输会长时间停滞，跨域 gzip 或二进制资源还可能被浏览器扩展拦截。只验证 HTTP 200 和 HTML 标记不足以证明三维场景可用。最终采用自定义域名入口保留、iframe 承载已验证的 GitHub Pages 页面，模型资源由 Pages 同源加载。

## 适用范围

deployment

## 防止再次发生

发布前对每个真实域名执行首页、资源哈希、缓存策略和真实 Chrome WebGL 验收。拆分资源使用浏览器可访问的 .json 文件名承载 gzip 字节，构建器为外部资源生成版本查询参数并以 mode cors、cache no-store、credentials omit 请求。自定义域名若独立主机传输大资源异常，优先使用经过真实浏览器验证的 CDN 或 Pages 承载层，并保留旧 release 软链接用于回滚。
