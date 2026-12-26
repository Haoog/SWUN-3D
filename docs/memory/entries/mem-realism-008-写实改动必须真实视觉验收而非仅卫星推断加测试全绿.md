---
id: MEM-REALISM-008
type: postmortem
status: active
scope: realism
tags: realism
created: 2026-12-26
updated: 2026-12-26
prevention: 任何写实改动交付前强制运行tools/realism/capture_views.py+compose_comparisons.py生成左实景右模型对照板,交不同模型独立复核剔除机位误判,并经用户视觉确认;不得仅凭check_site/atlas测试全绿宣称完成。视觉子智能体须用只读沙箱+effort low+精简输出+嵌入代码事实,禁shell/卫星下载,防跑偏撑爆上下文或网关502断流。关联tools/realism/*与docs/memory/CHECKLISTS.md发布前视觉验收闸门。
related_files: 
related_tests: 
---

# 写实改动必须真实视觉验收而非仅卫星推断加测试全绿

## 事件或模式

完成北区26场景720yun同机位对照审计：E1抓104视图26板(scene.gz SHA未改/模型零改动)，E2代码盘点，Kimi-Flash分5区看图(只读+effort low+精简)，Qwen4-Max独立复核12板。产出7吐槽裁决+P1–P12确认问题+16机位校准+可视化dossier已发Alma。根因:Wave3靠卫星推断+测试断言改模型从未真实视觉验收。全程未改模型,待用户逐条确认再建模。

## 根因或有效原因

北区越改越差的根因:Wave3以卫星/POI推断把露天球场建成封闭蓝厅/L馆、凭空加24-28m看台背景楼、敬文园改Maker Center形体不符,自动门禁全绿但从未跑Chromium同机位对照与视觉定版,导致测试通过而画面失真。机位estimated/unresolved场景左右不同景,会把机位错位误判为模型缺失。

## 适用范围

realism

## 防止再次发生

任何写实改动交付前强制运行tools/realism/capture_views.py+compose_comparisons.py生成左实景右模型对照板,交不同模型独立复核剔除机位误判,并经用户视觉确认;不得仅凭check_site/atlas测试全绿宣称完成。视觉子智能体须用只读沙箱+effort low+精简输出+嵌入代码事实,禁shell/卫星下载,防跑偏撑爆上下文或网关502断流。关联tools/realism/*与docs/memory/CHECKLISTS.md发布前视觉验收闸门。
