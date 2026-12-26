---
id: MEM-REALISM-007
type: postmortem
status: active
scope: realism
tags: realism,north-campus,windcourt,northhall,bluehall,trees,material-classify,roads,check-site,blender
created: 2026-12-26
updated: 2026-12-26
prevention: 由 python3 src/check_site.py（含每次运行强制故障注入自检与沥青压路/民大路Y[108,136]走廊/right_of_way_reserves/围墙穿场断言）、python3 tools/scene/patch_windcourt.py --check（import 模块常量核对新组名/色值/19天窗/蓝厅75x57并禁西北门与幼儿园）、node --test atlas/test/*.test.mjs（t315南开口与3D围网射线、t750、19天窗地图、蓝厅14x8天窗、西北门禁存、斑马线OBB不变量、BFS真实折点连通）、material-classify.test.mjs（425d69玻璃kind=1与redbud紫叶kind=2/树干0）、static.test.mjs（allowed含unresolved且65机位OBB全检）自动守护，均已由CI执行、QA 真实 AtlasCamera 极角与街景眼高回归、北区行政楼南入口雨棚/R0.32钢柱/金字可见射线与南广场无树断言（均在 atlas.test.mjs，已实测全绿）。
related_files: src/windcourt.py atlas/src/camera.js src/northhall.py src/bluehall.py src/northaux.py src/nwgate.py src/corridor.py src/promenade.py src/plan.py src/athletics.py src/northroads.py src/planting.py src/treelayout.py src/library.py src/dining.py src/northteaching.py src/check_site.py src/build.py src/surfaces.py tools/scene/patch_windcourt.py atlas/data.mjs atlas/src/places.js atlas/src/map.js atlas/src/atmosphere.js atlas/src/render.js atlas/test/atlas.test.mjs atlas/test/static.test.mjs atlas/test/material-classify.test.mjs references/720yun/cameras.json docs/REALISM_CORRECTION_2026-12-25.md docs/REALISM_DIFF_2026-12-25.md
related_tests: src/check_site.py tools/scene/patch_windcourt.py atlas/test/atlas.test.mjs atlas/test/static.test.mjs atlas/test/material-classify.test.mjs
---

# 北区空间真相与全校材质/树木/路网修正

## 事件或模式

Wave 3（w3_north/w3_trees/w3_ne 三路执行 + w3_integrate 整合，2026-12-26）以最新卫星、720 实景复核与用户裁决重建北区空间并同步全校树木/材质/路网/门禁；本条取代 MEM-REALISM-006（006 的蓝灰平外屋面、10 片篮球场、西北门保安亭、38/28 天窗、幼儿园均已过时）。已落地并经真实 Blender 5.3.0 重导与全量自动门禁验证的事实：

- 风雨球场：奶油色单拱外屋面 `#DECAB0`、深棕金属格栅底面 `#5E4B42`、六道横向采光带（`#AEBAB2/#E5EBE4`），4 片 `#536575` 灰蓝芯（恰 8 个三角形）+ `#AE5A4A` 砖红边场地；保留白色 V 柱并新增深色长凳。
- 北区室外篮球场：15 片 5×3（中心 `(39.5,212.5)`、pitch 18×31、划线 15×28，红边 `#C4362A` 绿芯 `#2E875B`）；围网真实开口为南 `x=39.5` 与两侧 `y=197/228`，`half_gap=2.0`，北界为实网；`data.mjs prepareCourts` 的 `start` 改为 `[39.5,y0-2.1]` 且 `walkingView` 朝北，`barriers` 与 3D 开口一致（删 `x=48.5` 假北缺口）。
- 北区排球·羽毛球场馆（L 馆）：`CENTER=(35.5,307.5)`、`106×83`，7 点世界 `OUTLINE` 拆成 2 个凸多边形 `CONVEX_PARTS` 供 SAT 检查；19 个天窗（西 4 格 8×18 + 东 15 格 6.5×11，深灰 `#6A747B`）+ TEAL 青色采光区 `#3FB4A0`；屋面 `#8CA5B3/#6A8189/#E3EBEF`。
- 北区乒乓球场（蓝厅）：`CENTER=(46.4,426.2)`、`75×57`、`ANGLE=-0.5778`，钢蓝屋面 `#5E7898` + 6 个 `14×8` 深灰 `#5E707E` 天窗（局部 x=±15、y∈{-18,0,18}）；网页地图同步 14×8/`#5e707e`；西侧 `(-16,356.5)` 为长方波浪膜结构亭（非四棱锥大灰顶）。
- 校门与用地真相：用户裁决学校无“西北门保安亭”，`nwgate.py` 清空为 no-op，`places.js` 删除 `northwest-gate` 与 walkingTarget（不把假坐标改名洗白，也不盲建未定位的西南门）；720 #40 西南门保持 `confidence=unresolved`（宁缺毋滥、禁用同机位硬比对）；原“幼儿园”地块改为在建工地（钢筋承台底板+土堆+黄色塔吊+蓝压顶施工围挡，东侧留口 Y[172,184]）；30 栋/敬文园北楼改为 Maker Center（5 体量、大红框门洞 MAKER CENTER 字样、18 车位停车场，新增 POI `maker-center` 使地图可点可选且不入宿舍索引）。
- 民大路隧道与道路：走廊 `corridor.py` `WEST_RAMP_START=95.65`、`WEST_RAMP_END=109.65`、`EAST_RAMP_START=646.0`、`EAST_RAMP_END=660.0`（地下段约 x∈[109.65,646]，两端地面平层沥青 `SURFACE_Z=0.04`），甲板 `DECK_WEST=112.5`；民大路东段地面沥青延伸到 `EAST_RAMP_END=660` 消除假长坡；northroads 为 30 条 CAR + 23 条 PED 核验路网；博才路西至 `x=688`（w4.5）避开博才棕榈花坛 `(702.2,235)`；`x=170.5` 新增 7m 南北沥青路并删除旧 4m 米色路。
- 树木色板与 LOD：苗圃 3422 棵实例，Blender 实测苗圃实例总三角面 **1,538,404**（替身多边形口径 **979,559** ≤ 1,350,000 硬顶，较基线 1,897,873 多边形下降约 48%）；全场实例多边形由 3,752,625 降至 **2,842,070**（-24.3%）；`enforce_clearance` 幂等清理压路/入 OBB/贴墙/挡视廊树；85 棵紫叶李 `redbud`、昆明路 16 棵棕榈 + 48 段共享 mesh 绿篱、球场外林带 34 棵、梦云湖环树 43 棵。
- 材质 `classify`：`glassPalette` 补 `425d69`（`#425D69` 新图书馆玻璃，修复无“窗/幕墙”字立面组误判 `kind=0`），`nonGlassPalette` 保持框/肋/金属屋面不误判；新增 `redbud` 分支谓词 `r-g>22 && b-g>8 && r<125` 返回 `kind=2`（保紫红叶簇质感与风动、秋色混入仅 7% 不染黄），三种树干/涂白色返回 `0`；网页湖水色改 `#3B5443` 与 `.05+.32*fresnel` 混合，`surfaces.py` 补砖 `#8D4639` 与沥青 `#525C62`（不加 `_SQUARE`）。
- `check_site.py` 升级：遍历 `northhall.CONVEX_PARTS`、北田径场 `trk_poly+bg_poly`、同名豁免 `('室内运动中心','Maker Center')`、`width/depth` 守卫，保留 `min(w,5)` 路径口径（155 envelopes、545 paths、0 warnings）；`build.py` 导出 `infrastructure_reserves=p.reserved`、`road_surfaces`（真实沥青宽）、`right_of_way_reserves`（`p.infrastructure_reserves` 专用走廊预留）、`corridors`、`wall_segments`；新增真实沥青压路、民大路走廊 `Y[108,136]`、专用 `right_of_way_reserves`（重叠面积 >0.25m² 报错，显式白名单）、围墙穿球场/围网长度 >0.1m 报错，并在每次运行时强制执行故障注入自检。

## 根因或有效原因

1) 旧全景拍摄日期未公开且记录的是建设前状态，把棚内底面当外屋面、把 OSM 门线直接等同保安亭校门、把裸土/工地数字化成幼儿园，均属于单一来源无交叉取证导致的假地标；一旦现实判断被推翻，仅改 Blender 几何而不同步 `places.js`/`data.mjs`/`map.js`/测试，会让 `prepareAtlas` 启动即 throw 或留下假检索入口。
2) 跨执行者并行修改时，`stats` 字段（`width/depth/outline/skylights/convex_parts/court_bounds`）、网格组名与色值、`court.start`/`barriers` 与 3D 围网开口极易漂移：`data.mjs` 对 `matching.length===1` 且位移 `8<=moved<100` 的 POI 自动同时平移 `anchor` 与 `start`，只改其一必错位（超市 `(758,123)→(677,158.2)` 位移 88.3m 正落此区间）；`place.match` 前缀加 ` · ` 匹配若撞上附属构件名会使 `matching.length` 变 2 并静默关闭锚点校正。
3) `atmosphere.js` 玻璃回退依赖组名含 `窗|幕墙|玻璃` 且受 `glassPalette` 白名单约束：主玻璃 hex 漏入白名单时，同材质在有“窗”字组为玻璃、在无“窗”字组为实体墙；紫叶李叶色 `r>g` 不满足绿叶谓词，返回 `kind=0` 虽不被染绿却丢失叶簇细节，返回 `3/4` 又会被季相染黄/染橙红，`kind=2` 才是保紫+叶簇细节的正确分支。
4) 旧 `check_site.py` 只查 `report["paths"]` 且 `min(w,5)` 截断，既不查 `northroads.CAR_ROADS`（不进 `p.paths`）的真实沥青宽，也不查 `reserve`；旧超市 `(758,123,42,16)` 恰好落在两段 `paths` 间隙却整体位于民大路走廊 `Y[108,136]` 内，因此漏检。另注意 `p.reserved` 本质是植树排除遮罩（含跨楼栋片区大框与旋转建筑的 AABB 外包框），直接对全部 `p.reserved` 禁压会产生 137 对合法重叠误报；真正的硬约束对象应是道路真实沥青、民大路走廊带与 `p.infrastructure_reserves` 专用通行预留。
5) 测试工具自身也有几何陷阱：SAT 只能喂凸多边形（`northhall.OUTLINE` 为凹七边形须用 `CONVEX_PARTS`）；BFS 的 `nid([109,138.5])` 因距真实折点 5.3m>3m 阈值而新建孤立节点导致全图不可达，必须选真实折点 `(105,142)`；编织围网斜丝仅 2.9cm 宽，单根或等距 0.4m 扇形射线会穿网眼或因莫尔对称漏检，验证实网连续性应射贯通横杆、验证开口应射开口内部扇形射线；斑马线测试按 `.084` 固定高度过滤会得 0，应按连通分量恢复 3.0×0.45m 条纹 OBB 做不变量断言。

6) QA 相机接口存在 `OrbitControls` 极角钳制陷阱：即使 `controls.enabled=false`，`OrbitControls.update()` 仍会把相机极角钳到 `maxPolarAngle=1.51`（约 86.5°），导致街景平视 `pitch=0` 与仰视 `pitch>0` 时相机 z 被抬到 6.5m、17.6m 甚至更高；仅改 `air.position` 而不放宽 QA 极角或不在 `apply` 后重设位置/目标，都会被 `controls.update()` 覆盖。此外多立面公共建筑的入口构件若只在 `_office_face` 的 `if north:` 分支调用，会出现“北门有雨棚金字、南门只有红砖窗格”的单侧入口漏建。
## 适用范围

realism

## 防止再次发生

以下防复发措施全部已落入仓库并由 CI 自动执行（本轮实测全绿）：
- `python3 src/check_site.py`（CI `Validate low-load geometry correction layer` 步骤）：使用 `northhall.CONVEX_PARTS`、`trk_poly/bg_poly`、Maker 同名豁免与 `min(w,5)`；新增沥青压路（真实 `road_surfaces` + `CAR_ROADS` 宽）、民大路 `Y[108,136]` 走廊、`right_of_way_reserves` 压预留（>0.25m² 报错，白名单逐对显式注明理由）与围墙穿球场/南网围网长度=0；每次运行内置 `gate_self_test` 故障注入自检：注入旧超市 `rect(758,123,42,16)` 必须同时触发 `corridor` 与 `reserve` 报错，注入 `(170,197.5,10,10)` 路面障碍必须触发 `asphalt` 报错，注入穿南网球场墙段必须触发 `wall-court` 报错，自检不过直接 exit 1。
- `python3 tools/scene/patch_windcourt.py --check`：直接 import `windcourt`/`bluehall`/`northhall` 常量比对中心/宽深/天窗数，断言风雨球场 `#DECAB0/#5E4B42/#AE5A4A/#536575`（`blue_count==8`）、L 馆 `#8CA5B3/#6A8189/#E3EBEF` 与 `#6A747B/#3FB4A0/#DCE5EA`、蓝厅 `#5E7898/#5E707E`、篮球 `#C4362A/#2E875B`、看台 `#5D87B2/#C97836`、映月潭亭 `映月潭 · 折桥亭深灰褐瓦屋面` 的 `#4E4A45/#3D3834`，禁存旧蓝灰外屋面、幼儿园与西北门；已删除死函数 `patch_windcourt`/`patch_report` 防误覆写。
- `node --test atlas/test/*.test.mjs`：锁定 `courts===15` 与 15 cells、篮球中心 `[39.5,212.5]` 与面层 `#C4362A/#2E875B`、`t315` 南开口进场/nav 北实网封闭 + 3D 南开口 5 射线 0 遮挡与北围网横杆射线必中、`t750` 全部 POI 起步净空与视锥射线；L 馆中心 `[35.5,307.5]`、`106×83`、地图 `data-skylights="19"` 与 19 个 `.northhall-skylight` 及 `#3fb4a0/#8ca5b3`；蓝厅中心/75×57/深灰天窗色与地图 `14×8` `#5e707e`；西北门 POI/mesh/report/search forbidden 与西南门/西门/保安亭检索不重定向到 `(-72,145.5)`，幼儿园 forbidden 与在建工地塔吊正断言，民大路 `WEST_RAMP_START=95.65` 及 `(-72,122)` 地面沥青 z≈0.04 射线断言；斑马线连通盒 OBB 尺寸 `[2.95,3.05]×[.42,.48]`、顶 z∈(.05,.07)、全场 OBB 零重叠与南北向/东西向横道垂直断言；路网 BFS 从真实折点 `(105,142)` 出发连通 ENTRY_TOE/蓝厅/L 馆入口/西双幅路。
- `node --test atlas/test/material-classify.test.mjs`（含在 atlas 全量内）：断言 `#425D69` 在无“窗”字图书馆立面组返回 `1` 而框色 `#394D55` 非 `1`；`苗圃_redbud_0` 的 `#4A2735/#633647` 返回 `2`，树干 `#54483B/#61513E/#75664C` 与涂白 `#E6E3CE` 返回 `0`；蓝厅肋 `#4F6885`、天窗 `#5E707E` 与 L 馆屋面 `#8CA5B3` 不判玻璃。
- `atlas/test/static.test.mjs`：`confidence` `allowed` 含 `unresolved`（供 #40 西南门宁缺毋滥占位），保留 `#12/#13` yaw 断言与全部 65 条机位（含 unresolved）不入建筑 OBB 硬检查；新增建筑/构件 `campus.put` 名称若属附属件不得带 `place.match + " · "` 前缀（如 `博才楼西侧棕榈花坛`），建筑类点位改坐标必须 `anchor` 与 `start` 成对改并在 `places.js` 中使 `anchor` 前两位等于 stats `center` 以规避 8–100m 自动平移。
- `atlas/test/atlas.test.mjs` 真实 `AtlasCamera`（非 mock）QA 回归：实例化真实 `OrbitControls` 验证 `pitch=0/8/-12` 时 `setQaPose` 后 `air.position` 精确等于请求眼高（误差 <1e-6），且再调 `controls.update()` 与 `camera.update()` 不抬升相机、视向点积 >0.999999；`fly`/`enterWalk`/`interact` 退出 QA 后恢复 `minPolarAngle=.018`、`maxPolarAngle=1.51`。`src/promenade.py` 侧通过 `_office_canopy(..., side=-1)` 与 `SOUTH_ENTRY_X=-5.0` 在南墙外侧构建 16×5.5m 雨棚（顶 z=5.20m，Y[157.02,162.52]）、两根 R0.32 银灰钢柱（柱心 (479.4,157.72)/(492.6,157.72)）与 `g.text(..., angle=0)` 金字；对应测试用 `#B7C5C8` 面 bounds、柱面射线首命中 `y≈157.40`、从 720 眼位 `(486,151,1.65)` 发出的金字无遮挡命中射线（≥40/465 且字在字板前不镜像）及南广场色板/无 `苗圃_` 实例断言锁定，防止入口漏建或字被前梁遮脚。
