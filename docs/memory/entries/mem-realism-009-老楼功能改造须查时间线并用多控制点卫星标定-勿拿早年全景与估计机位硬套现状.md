---
id: MEM-REALISM-009
type: postmortem
status: active
scope: realism
tags: realism
created: 2026-12-27
updated: 2026-12-27
prevention: 在atlas/test/atlas.test.mjs固化30栋组件kind=dorm/floors=7/30栋·创培空间命名、30栋与敬文园北楼检索命中dorm-30、旧Maker Center组件与网格清零、KFC西立面嵌入式6组构件与别名检索断言；check_site保持0 warnings确保改线后路径不穿建筑。
related_files:
related_tests:
---

# 老楼功能改造须查时间线并用多控制点卫星标定，勿拿早年全景与估计机位硬套现状

## 事件或模式

按用户裁决与校方证据修复30栋（创培空间/敬文园北楼）学生宿舍与六食堂肯德基：30栋由错误2层Maker Center恢复为7层红砖院落式学生公寓（中心113.89,528.21、卫星多控制点标定残差≤3.6m、白窗框/空调外机/红砖柱廊/门楣创培空间MAKER CENTER与30栋楼号牌），KFC改为六食堂一楼西侧嵌入式门店加店前铺装，DeepSeek执行+独立只读DeepSeek验收

## 根因或有效原因

1) 720yun全景有createDate（#04为2018-06-23），早于2023年敬文园北楼改30栋学生公寓，按旧全景把现状宿舍命名/建成Maker Center必错；2) cameras.json的pos含估计值，#04原pos(117,505)经卫星反算落在楼内屋顶，用错误机位推方位会把楼栋位置推偏数十米；3) 单点目测配准误差大，须用Esri瓦片精确Web Mercator加不少于3个模型控制点最小二乘并报残差；4) 楼栋名查校方采购/改造公告原文（学生公寓13、14及30栋（创培空间）），楼内功能空间名不等于楼号名。

## 适用范围

realism

## 防止再次发生

在atlas/test/atlas.test.mjs固化30栋组件kind=dorm/floors=7/30栋·创培空间命名、30栋与敬文园北楼检索命中dorm-30、旧Maker Center组件与网格清零、KFC西立面嵌入式6组构件与别名检索断言；check_site保持0 warnings确保改线后路径不穿建筑。
