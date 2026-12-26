---
id: MEM-REALISM-006
type: postmortem
status: superseded
scope: realism
tags: realism,satellite,osm,amap,windcourt,north-gate,evidence,blender,map
created: 2026-12-25
updated: 2026-12-26
prevention: 建筑外壳与内表面必须分开取证并分别建网格；场地数量/边界/入口用 OSM + 最新卫星 + POI 交叉核对，旧全景只作历史参考；北区排球·羽毛球场馆 L 轮廓直接参与 check_site 碰撞检查，禁止旧北区网球/小足球网格导出；atlas.test.mjs 锁定 10 片室外篮球场、风雨球场蓝灰外屋面+深棕格栅底面+6 格采光窗、西北门/保安亭/幼儿园/平层道路、north-hall 组件及地图 38 窗；组件几何相对组件原点，地图要素相对地标中心。
related_files: src/windcourt.py src/northhall.py src/nwgate.py src/corridor.py src/athletics.py src/plan.py src/check_site.py atlas/src/places.js atlas/src/map.js atlas/src/film.js atlas/data.mjs atlas/test/atlas.test.mjs tools/scene/patch_windcourt.py references/720yun/cameras.json docs/REALISM_CORRECTION_2026-12-25.md docs/REALISM_DIFF_2026-12-25.md
related_tests: atlas/test/atlas.test.mjs src/check_site.py tools/scene/patch_windcourt.py
---

# 屋顶内外表面与北区场馆总图必须用最新卫星加 POI 交叉核对

> **状态：superseded（2026-12-26）**：本条中“风雨球场蓝灰金属平屋面+6 格采光窗、10 片室外篮球场（中心 37,214）、西北门保安亭/门柱道闸、幼儿园、north-hall 38/28 天窗”等结论已被 Wave 3 最新卫星复核与用户裁决推翻，已由 [MEM-REALISM-007](entries/mem-realism-007-北区空间真相与全校材质-树木-路网修正.md) 取代。以下正文仅作历史记录保留，不再作为验收依据；仍有效的通用原则（外壳与内表面分开取证、组件几何相对组件原点、地图要素相对地标中心）已并入 MEM-REALISM-007。

## 事件或模式

2026-12-25 用户查看线上模型指出风雨球场周边与西北门严重失真。复核发现上一轮 720yun 对照把风雨球场棚内深棕格栅底面误作外屋面，改成暖棕弧顶；把拍摄日期未知的旧全景（北区露天网球场、4 片小足球场）当作现状；并用虚构的三组篮球场（6+5+10=21 片）占用了西北门、保安亭与幼儿园地块。

本轮按最新 Bing/Esri/高德卫星与高德 POI 重建北区总图：

- 风雨球场外屋面改为蓝灰金属平屋面 + 6 格矩形采光窗，棚内保留深棕格栅底面、灰蓝芯/橙红边场地；
- 西北门按 OSM 门线 X≈-76.5 补建白色保安亭、双向道闸与前场，门后按 OSM 补建暖红砖 2 层幼儿园，民大路西侧下坡起点后移至 x=-42 使门前平层；
- 北区室外篮球场合为单一 5 列×2 排 10 片（中心 37,214）；
- 风雨球场西南新增 L 形“北区排球·羽毛球场馆”（西翼 4 片排球、东翼 15 片羽毛球、38 个矩形采光窗 + 青色采光区、白色钢柱围网），删除旧北区网球场与小足球场导出，地图/POI/电影停靠点同步迁移。

## 根因或有效原因

1. 只看棚下透视就把内表面当作外壳，缺少航拍/卫星对屋面的独立取证；
2. 720yun 65 张全景未公开拍摄日期，旧全景记录的是顶棚建成前的露天场地，不能直接代表当前总图；
3. 篮球场数量缺少 OSM 地块/卫星复核，用拆分命名掩盖了虚构的 6+5 片；
4. 组件几何曾按绝对坐标写入却由 `plan.put` 再平移，导致场景/地图错位；地图 `drawFeature` 的内容必须围绕地标中心。

## 适用范围

适用于校园建筑外壳与内表面、运动场地数量/边界、校门与门卫设施、场馆总图，以及任何由旧全景/未标日期照片推导现状的建模决策。

## 防止再次发生

- 建筑外壳与内表面分开取证，分别命名与校验（如“蓝灰金属外屋面”“深棕金属格栅底面”）；
- 场地数量/边界/入口先核 OSM + 最新卫星 + POI 标签，旧全景仅作材质与样式参考，并在文档写明拍摄日期未知的证据边界；
- `src/check_site.py` 对 `北区排球·羽毛球场馆` 直接使用 `northhall.OUTLINE` 参与碰撞，不以外接矩形代替；
- `tools/scene/patch_windcourt.py --check` 断言 northhall 四组网格材质并禁止旧 `北区小足球场*`/`北区网球场*` 网格；`atlas.test.mjs` 锁定 10 片篮球场、风雨球场三套网格、西北门/保安亭/幼儿园/道路平层与 north-hall 地图 38 窗；
- 场景组件几何必须相对组件原点（可用局部坐标包装器）；地图要素必须相对地标中心 `drawFeature` 平移；
- 每次重导后执行 Blender 4 线程构建/导出、`check_site.py`、`patch_windcourt.py --check`、`viewer` 测试、`atlas` 全量测试、拆分站点构建、单个真实浏览器关键机位复核与 GitHub Actions 线上验收。
