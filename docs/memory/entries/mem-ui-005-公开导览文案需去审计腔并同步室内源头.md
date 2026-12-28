---
id: MEM-UI-005
type: good-pattern
status: active
scope: web-runtime
tags: ui,copy,content,build
created: 2026-12-28
updated: 2026-12-28
prevention: atlas/test/atlas.test.mjs 的公开文案测试检查全部地点、室内源和界面源，禁止内部审计措辞及两处露天场地的屋顶天窗旧描述；交付必须运行Atlas/Viewer测试、拆分构建和新鲜产物字节比对。
related_files: atlas/src/places.js,atlas/src/main.js,atlas/index.html,atlas/src/loader.js,atlas/src/map.js,atlas/data.mjs,src/rooms.py,work/rooms/rooms.json,site/index.html
related_tests: atlas/test/atlas.test.mjs
---

# 公开导览文案需去审计腔并同步室内源头

## 事件或模式

公开导览中的地点、宿舍、室内与界面文案曾混入内部核验措辞，部分简介存在重复、病句或与露天场地模型事实不符的描述。公开文案以访客可直接理解的位置、用途和看点为主，并在室内源文件、生成数据和拆分产物之间保持一致。

## 根因或有效原因

面向访客的地点简介只保留位置、用途与直观看点，资料核验和模型近似集中为短提示；室内介绍同时维护 src/rooms.py 与 work/rooms/rooms.json，公开文案必须与当前露天球场等模型事实一致。

## 适用范围

web-runtime

## 防止再次发生

atlas/test/atlas.test.mjs 的公开文案测试检查全部地点、室内源和界面源，禁止内部审计措辞及两处露天场地的屋顶天窗旧描述；交付必须运行Atlas/Viewer测试、拆分构建和新鲜产物字节比对。
