---
id: MEM-REALISM-004
type: postmortem
status: active
scope: realism
tags: realism
created: 2026-12-22
updated: 2026-12-22
prevention: 导出前先运行 Blender --version 与最小 Python 启动探针，失败时使用已校验的临时 5.3+ Blender。导出后强制运行 src/check_site.py、tools/scene/patch_windcourt.py --check、viewer/atlas 测试、拆分构建和 node tools/memory/check.mjs。
related_files: 
related_tests: 
---

# 受限 macOS 环境下的 Blender 导出与实景修复

## 事件或模式

完成全校实景与性能修复。Blender 4.5.18 在受限命令环境的 Metal 初始化阶段崩溃，改用官方 Blender 5.3.0 临时提取版完成参数化重导。修复风雨球场统一坐标与幂等校正检查、南区体育馆泳池网球场、后勤服务大厅、食堂与教学立面识别物、阴影策略、湖岸卵石和道路绿篱。check_site 0 warnings、patch_windcourt 通过、viewer 3/3、atlas 85/85、memory check 通过、拆分站点构建通过。

## 根因或有效原因

Blender 4.5.18 在受限命令环境中会在 Metal 探测阶段于 Python 执行前崩溃。官方 Blender 5.3.0 已能在同一环境正常启动。场地校正必须回到 src 参数化源，并让 export、report、scene correction 和 Atlas 回归共用导出结果。

## 适用范围

realism

## 防止再次发生

导出前先运行 Blender --version 与最小 Python 启动探针，失败时使用已校验的临时 5.3+ Blender。导出后强制运行 src/check_site.py、tools/scene/patch_windcourt.py --check、viewer/atlas 测试、拆分构建和 node tools/memory/check.mjs。
