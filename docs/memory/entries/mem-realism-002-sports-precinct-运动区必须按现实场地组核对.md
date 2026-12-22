---
id: MEM-REALISM-002-SPORTS-PRECINCT
type: postmortem
status: active
scope: 航空港校区北区运动区与生活区网页建模
tags: realism windcourt canteen roads panorama
created: 2026-12-22
updated: 2026-12-22
prevention: 涉及现实场地数量、围栏或道路拓扑时，先读取校方全景并把场地组、入口、围栏碰撞和道路端点写成测试。网页无 Blender 导出条件时，使用可重复的 scene correction script 同步导出资源，CI 必须运行校正层检查、check_site、viewer 测试、Atlas 测试和拆分构建。
related_files: src/windcourt.py src/athletics.py src/plan.py tools/scene/patch_windcourt.py work/scene.gz work/report.json atlas/data.mjs atlas/test/atlas.test.mjs .github/workflows/ci.yml
related_tests: python3 tools/scene/patch_windcourt.py --check; python3 src/check_site.py; npm --prefix viewer test; npm --prefix atlas test
---

# 运动区必须按现实场地组核对

## 事件或模式

依据校方公开全景和用户现场确认，修正风雨球场为横向四片场地，补上外围围栏碰撞、网球场连接步道、五六食堂连接道路，并将校正层加入网页导出、参数化源代码、回归测试和 CI。

## 根因或有效原因

原模型只保留两片风雨球场篮球场，没有外围围栏，网球场与风雨球场之间只有局部步行带，五六食堂道路也被拆成孤立片段。用户现场描述和校方公开全景显示风雨球场是横向连续四片场地，带外围栏网，旁侧有网球场和车辆通道，五食堂周边存在连续树阵道路、斑马线和六食堂方向的连接关系。

## 适用范围

航空港校区北区运动区与生活区网页建模

## 防止再次发生

涉及现实场地数量、围栏或道路拓扑时，先读取校方全景并把场地组、入口、围栏碰撞和道路端点写成测试。网页无 Blender 导出条件时，使用可重复的 scene correction script 同步导出资源，CI 必须运行校正层检查、check_site、viewer 测试、Atlas 测试和拆分构建。
