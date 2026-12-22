---
id: MEM-RELEASE-001
type: good-pattern
status: active
scope: production
tags: release, rollback, sha256, caddy
created: 2026-12-21
updated: 2026-12-21
prevention: 生产文件先进入带版本号的 release 目录，完成哈希核对后再原子切换 current 软链接。
related_files: site/index.html, site/assets
related_tests: remote sha256 check, live header check
---

# release 目录和哈希核对可以降低发布风险

## 模式

生产机把每次站点文件放到带提交号的 release 目录。上传完成后核对 HTML、模型和附加数据的 SHA-256，再用临时软链接原子替换 `current`。

## 有效原因

上传过程不会影响当前线上版本。文件内容和本地构建物可以直接比对。新版本出现问题时，切回旧软链接即可恢复。

## 适用范围

适用于静态站点、模型资源和需要快速回滚的生产发布。

## 防止再次发生

不要直接覆盖生产目录中的当前文件。发布记录必须写入提交号、release 路径、资源哈希和线上验收结果。
