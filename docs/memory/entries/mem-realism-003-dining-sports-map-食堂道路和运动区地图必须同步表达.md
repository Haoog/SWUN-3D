---
id: MEM-REALISM-003-DINING-SPORTS-MAP
type: good-pattern
status: active
scope: realism
tags: realism
created: 2026-12-22
updated: 2026-12-22
prevention: 涉及道路、场地组或地图形状时，同时更新参数化源、scene correction、report paths、地图绘制和回归测试，交付前执行 patch_windcourt、check_site、viewer、Atlas 和真实浏览器抽查
related_files: 
related_tests: 
---

# 食堂道路和运动区地图必须同步表达

## 事件或模式

补齐五六食堂车行路径、风雨球场地图四片场地与网球场连续步行路径，并完成低负载网页验收

## 根因或有效原因

公开全景确认了六食堂门前车行接入路、风雨球场四片场地和网球场至坡脚的连续关系，网页地图与报告路径此前没有完全同步

## 适用范围

realism

## 防止再次发生

涉及道路、场地组或地图形状时，同时更新参数化源、scene correction、report paths、地图绘制和回归测试，交付前执行 patch_windcourt、check_site、viewer、Atlas 和真实浏览器抽查
