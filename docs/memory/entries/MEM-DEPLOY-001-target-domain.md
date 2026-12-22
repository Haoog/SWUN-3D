---
id: MEM-DEPLOY-001
type: postmortem
status: active
scope: deployment
tags: deployment, target-domain, github-pages, production
created: 2026-12-21
updated: 2026-12-21
prevention: 发布前必须核对用户实际打开的每个域名，并验证域名对应的 HTML、资源和提交版本。
related_files: site/index.html, atlas/build.mjs
related_tests: live browser smoke, release header check
---

# 实际线上域名必须和发布目标一致

## 事件

GitHub Pages 已经更新，但用户 Chrome 打开的 `swun.waynote.ink` 仍然返回 12 月 20 日的 23 MB 单文件。之前的验收只覆盖了 GitHub Pages，遗漏了自定义域名对应的生产机。

## 根因

项目同时存在 GitHub Pages 和自定义域名两个发布目标。发布成功只说明其中一个目标已经更新，不能代表用户实际访问的站点已经更新。

## 有效做法

重新核对浏览器当前 URL，检查自定义域名的 Caddy 配置、生产软链接、HTML 大小和资源响应。随后把同一版本部署到真实生产机，并在用户当前 Chrome 中刷新验证。

## 适用范围

适用于同时存在 Pages、CDN、自定义域名、预览地址或生产机的所有发布任务。

## 防止再次发生

发布清单必须列出实际验收域名。每个域名都要返回当前 HTML 大小、资源状态、缓存策略和发布版本。最终报告只能引用已经核对的真实目标。
