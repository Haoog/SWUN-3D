# 任务工作日志

这里记录每轮任务的简短结果。可复用的经验另行进入 `entries/`，避免工作日志替代长期记忆。

## 2026-12-22T02:46:10.515Z · completed · ci

- 起始提交 f08a7aa6d16fd6d549e7b75b1251bf5dfcd53456
- 结束提交 f08a7aa6d16fd6d549e7b75b1251bf5dfcd53456
- 结果 将项目记忆接入开工检索、收工沉淀、索引重建和 GitHub Actions。首轮 CI 暴露 viewer 的 three 依赖未安装，补充 viewer npm ci 后本地与线上质量检查均通过。
- 长期记忆 MEM-CI-001-VIEWER-DEPS

## 2026-12-22T03:05:44.029Z · completed · realism

- 起始提交 c426b36f33b3f0e5c86b5131e2aa3ddc7a1e68b3
- 结束提交 c426b36f33b3f0e5c86b5131e2aa3ddc7a1e68b3
- 结果 三路只读审计确认五食堂只有两段局部车行道，六食堂入口与最近路径约 21.37 米，风雨球场外围道路和三者之间的连接未建成完整拓扑。现有资料不足以安全确定现实道路走向、围网和高差，下一轮应先补定位明确的现场证据，再修改 src/plan.py、src/courtyards.py 和碰撞测试。
- 长期记忆 本轮未标记可复用经验

## 2026-12-22T03:47:00.623Z · completed · realism

- 起始提交 1ec4ccb0afc9761ad0f197f7e0ee08511dcb0226
- 结束提交 90ff758d36e9d3a52c4d2f983a3b2fd1236f1ab0
- 结果 依据校方公开全景和用户现场确认，修正风雨球场为横向四片场地，补上外围围栏碰撞、网球场连接步道、五六食堂连接道路，并将校正层加入网页导出、参数化源代码、回归测试和 CI。
- 长期记忆 MEM-REALISM-002-SPORTS-PRECINCT

## 2026-12-22T05:27:11.331Z · completed · realism

- 起始提交 ce3ab548ed867678bb078fc03ce2a018413640a9
- 结束提交 5fe8bf9e131731a154832894c300d2a8fabc8479
- 结果 补齐五六食堂车行路径、风雨球场地图四片场地与网球场连续步行路径，并完成低负载网页验收
- 长期记忆 MEM-REALISM-003-DINING-SPORTS-MAP

## 2026-12-22T07:16:26.029Z · completed · deployment

- 起始提交 79b58a96f84aea981fa4a75fcda99cd27b140ef1
- 结束提交 b912cab704f2a2968086f7c4ed40d1acfd08db22
- 结果 修复 swun.waynote.ink 旧部署、公网大文件传输慢、跨域资源缓存与浏览器拦截问题，当前域名通过保留自定义入口的 Pages iframe 稳定加载 b912cab 版本，并完成真实 Chrome 验收
- 长期记忆 MEM-DEPLOY-003-CUSTOM-DOMAIN-LARGE-ASSETS

## 2026-12-22T07:54:36.664Z · completed · audit

- 起始提交 未记录
- 结束提交 e4bd58e1c9be55c41f16c9e639e5c72b738dc3fc
- 结果 完成项目全面只读扫描：全部测试通过(memory 3/3, viewer 3/3, atlas 84/84)，发现 preview.mjs 对拆分版 site 必现404、文档与拆分产物不符、patch_windcourt 非幂等Bug、fetchAsset no-store 且未启用版本参数、13.7MB 大文件双份重复、CI缓存缺失及记忆条目缺关联文件等优化项
- 长期记忆 本轮未标记可复用经验

## 2026-12-22T07:58:23.963Z · completed · bugfix

- 起始提交 未记录
- 结束提交 e4bd58e1c9be55c41f16c9e639e5c72b738dc3fc
- 结果 修复全面扫描发现的全部问题：preview.mjs 支持拆分资源预览并防路径穿越、patch_windcourt.py 修复非幂等并清理冗余代码、createRoomCache 改为切换成功后释放旧缓存、leaveRoom 焦点回退、fetchAsset 按版本化参数决定缓存策略并透传错误原因、build.mjs 自动生成资源版本并动态注入 CSP、同步 README 与 CI 校验、补充回归测试、修正权限并清理临时缓存。全部测试通过(memory 3/3, viewer 3/3, atlas 85/85)
- 长期记忆 本轮未标记可复用经验

## 2026-12-22T09:42:28.993Z · completed · realism

- 起始提交 4cd24e10bccbd766375bd463612a64e54f3434c8
- 结束提交 4cd24e10bccbd766375bd463612a64e54f3434c8
- 结果 完成北区16张720yun全景审计，确认风雨球场、室外篮球场、足球场、橙蓝看台、春晖广场、六食堂和映月潭高价值构件已在导出场景中落地，并为校正层增加证据回归检查
- 长期记忆 本轮未标记可复用经验

## 2026-12-22T14:52:10.720Z · completed · realism

- 起始提交 4cd24e10bccbd766375bd463612a64e54f3434c8
- 结束提交 4cd24e10bccbd766375bd463612a64e54f3434c8
- 结果 完成全校实景与性能修复。Blender 4.5.18 在受限命令环境的 Metal 初始化阶段崩溃，改用官方 Blender 5.3.0 临时提取版完成参数化重导。修复风雨球场统一坐标与幂等校正检查、南区体育馆泳池网球场、后勤服务大厅、食堂与教学立面识别物、阴影策略、湖岸卵石和道路绿篱。check_site 0 warnings、patch_windcourt 通过、viewer 3/3、atlas 85/85、memory check 通过、拆分站点构建通过。
- 长期记忆 MEM-REALISM-004

## 2026-12-24T16:14:49.231Z · completed · realism

- 起始提交 171c6c60ce0df5b3f0e80adb65661d6c528b6fac
- 结束提交 171c6c60ce0df5b3f0e80adb65661d6c528b6fac
- 结果 完成 65 点位全景与当前模型差距完善任务的只读前置盘点与实施方案设计，等待用户批准后再执行；未修改模型代码、未启动子智能体。发现：65 张参考图为 0/90/180/270 四方向 2x2 拼图且 index.json 无点位坐标；12-22 已完成一轮全景修复（5e5ad28）故需先做当前网页实拍复核而非照旧审计重改；config.toml 默认 magpie qoder 模型，后续派 Codex CLI 子任务必须显式隔离 provider/model；本地原有 work/scene.gz 删除状态保留未动。
- 长期记忆 本轮未标记可复用经验

## 2026-12-24T18:33:59.810Z · completed · realism

- 起始提交 171c6c60ce0df5b3f0e80adb65661d6c528b6fac
- 结束提交 1e1f7e70e13888b5b09c6b4193e629a5af7458f1
- 结果 依据 references/720yun 全部 65 个官方 360° 场景（260 个方向画面）完成四向同机位视觉审计，采用 Qoder Qwen4-Max/MiniMax 分批只读审图、最多 2 个子智能体且只用 1 个 Chromium；修复三食堂北立面与星月斋、南区网球场红绿面层、腾飞广场叠压金带与石材柱、南大门承重柱和交通设施、民族团结碑灰花岗岩与紫叶李、梦云湖暗绿水面与栈桥花箱、图书馆砖/玻璃色调、南区运动场膜棚吊顶/座椅/草坪/跑道、南区体育馆北立面馆名窗格、风雨球场暖棕木格栅弧顶；修正 QA 机位角度当弧度 Bug、南区网球场 POI 锚点漂移、19 个场景机位并校准 #36/#48，加入相机不入建筑与结构回归测试。Blender 5.3.0 重导后 1040 唯一网格/9302 实例/984076 唯一多边形/3788352 总多边形/3040 树木灌木，scene 12.97MB(+3.4%)；check_site 0 warnings、windcourt check 通过、viewer 3/3、atlas 91/91、桌面与手机真实浏览器 0 错误 0 404 且正常 URL 不暴露 QA 接口。已推送 main 并完成线上验收：GitHub Actions run 51645197918 与 51645196259 成功，GitHub Pages 四个核心资源 SHA-256 与本地一致，swun.waynote.ink 桌面/手机均经单个 Chromium 验证，7 个关键 QA 机位全部生效。桥 #53 红色钢桁架人行桥与宿舍区道路/立面仍列为待精确定位的后续项。
- 长期记忆 MEM-REALISM-005

## 2026-12-25T05:22:33.000Z · completed · realism

- 起始提交 5b22a6ef7cda674072bbe7d063165cf9ad65d2b5
- 结束提交 e436aa1561e6a280594042bb50da6daa8330c25c
- 结果 用户指出风雨球场周边与西北门严重失真后，以最新 Bing/Esri/高德卫星与高德 POI 复核并修正：风雨球场改蓝灰金属外屋面+深棕格栅底面+6 格矩形采光窗与灰蓝芯橙红边场地；按 OSM 门线补建西北门白色保安亭、双向道闸与门后暖红砖 2 层幼儿园，民大路西侧下坡起点后移至 x=-42 保持门前平层；北区室外篮球场由虚构 21 片三组合并为 5 列×2 排 10 片红边绿芯；删除旧全景对应的北区网球场/4 片小足球场，新建 L 形蓝灰采光顶棚“北区排球·羽毛球场馆”（4 片排球、15 片羽毛球、38 个矩形采光窗+青色采光区、白色钢柱围网），同步地图/POI/电影停靠点与 720yun #48 机位。Blender 5.3.0 重导：144 组件、1013 唯一网格、9241 实例、930404 唯一多边形、3715304 总多边形、3061 树木灌木，scene 12,105,586 B(-6.7%)；check_site 150 envelopes/524 paths/0 warnings、patch_windcourt --check 通过、viewer 3/3、atlas 93/93、memory check 14 条通过；单个真实浏览器 15 个关键机位 0 错误 0 4xx 并人工复核北区俯视/斜视、风雨球场内外景、西北门街景。已更新 docs/REALISM_CORRECTION_2026-12-25.md、REALISM_DIFF 更正声明与 MEM-REALISM-006。已推送 main 并完成线上验收：Campus quality checks run 51731867024 与 pages build and deployment run 51731865939 成功；GitHub Pages 四个核心资源 SHA-256 与本地一致；swun.waynote.ink 桌面 1440×900 与手机 390×844 均加载完成、无横向溢出；11 个关键 QA 机位（含北区场馆与西北门）全部生效，页面/控制台/请求失败/4xx 均为 0。
- 长期记忆 MEM-REALISM-006

## 2026-12-26T03:45:46.774Z · completed · general

- 起始提交 4cd24e10bccbd766375bd463612a64e54f3434c8
- 结束提交 65e84c01406962aae0779f86716957cfe48e0444
- 结果 解读用户截图：说明 Codex 上下文窗口耗尽与 Qoder 拒绝 kmodel_latest 模型名是两个独立错误，以及 Completed 子任务不等于整项任务验收完成；未修改项目代码。
- 长期记忆 本轮未标记可复用经验

## 2026-12-26T06:33:17.892Z · completed · realism

- 起始提交 65e84c01406962aae0779f86716957cfe48e0444
- 结束提交 65e84c01406962aae0779f86716957cfe48e0444
- 结果 Wave 3（w3_north/w3_trees/w3_ne 三路执行 + w3_integrate 整合，2026-12-26）以最新卫星、720 实景复核与用户裁决重建北区空间并同步全校树木/材质/路网/门禁；本条取代 MEM-REALISM-006（006 的蓝灰平外屋面、10 片篮球场、西北门保安亭、38/28 天窗、幼儿园均已过时）。已落地并经真实 Blender 5.3.0 重导与全量自动门禁验证的事实： - 风雨球场：奶油色单拱外屋面 `#DECAB0`、深棕金属格栅底面 `#5E4B42`、六道横向采光带（`#AEBAB2/#E5EBE4`），4 片 `#536575` 灰蓝芯（恰 8 个三角形）+ `#AE5A4A` 砖红边场地；保留白色 V 柱并新增深色长凳。 - 北区室外篮球场：15 片 5×3（中心 `(39.5,212.5)`、pitch 18×31、划线 15×28，红边 `#C4362A` 绿芯 `#2E875B`）；围网真实开口为南 `x=39.5` 与两侧 `y=197/228`，`half_gap=2.0`，北界为实网；`data.mjs prepareCourts` 的 `start` 改为 `[39.5,y0-2.1]` 且 `walkingView` 朝北，`barriers` 与 3D 开口一致（删 `x=48.5` 假北缺口）。 - 北区排球·羽毛球场馆（L 馆）：`CENTER=(35.5,307.5)`、`106×83`，7 点世界 `OUTLINE` 拆成 2 个凸多边形 `CONVEX_PARTS` 供 SAT 检查；19 个天窗（西 4 格 8×18 + 东 15 格 6.5×11，深灰 `#6A747B`）+ TEAL 青色采光区 `#3FB4A0`；屋面 `#8CA5B3/#6A8189/#E3EBEF`。 - 北区乒乓球场（蓝厅）：`CENTER=(46.4,426.2)`、`75×57`、`ANGLE=-0.5778`，钢蓝屋面 `#5E7898` + 6 个 `14×8` 深灰 `#5E707E` 天窗（局部 x=±15、y∈{-18,0,18}）；网页地图同步 14×8/`#5e707e`；西侧 `(-16,356.5)` 为长方波浪膜结构亭（非四棱锥大灰顶）。 - 校门与用地真相：用户裁决学校无“西北门保安亭”，`nwgate.py` 清空为 no-op，`places.js` 删除 `northwest-gate` 与 walkingTarget（不把假坐标改名洗白，也不盲建未定位的西南门）；720 #40 西南门保持 `confidence=unresolved`（宁缺毋滥、禁用同机位硬比对）；原“幼儿园”地块改为在建工地（钢筋承台底板+土堆+黄色塔吊+蓝压顶施工围挡，东侧留口 Y[172,184]）；30 栋/敬文园北楼改为 Maker Center（5 体量、大红框门洞 MAKER CENTER 字样、18 车位停车场，新增 POI `maker-center` 使地图可点可选且不入宿舍索引）。 - 民大路隧道与道路：走廊 `corridor.py` `WEST_RAMP_START=95.65`、`WEST_RAMP_END=109.65`、`EAST_RAMP_START=646.0`、`EAST_RAMP_END=660.0`（地下段约 x∈[109.65,646]，两端地面平层沥青 `SURFACE_Z=0.04`），甲板 `DECK_WEST=112.5`；民大路东段地面沥青延伸到 `EAST_RAMP_END=660` 消除假长坡；northroads 为 30 条 CAR + 23 条 PED 核验路网；博才路西至 `x=688`（w4.5）避开博才棕榈花坛 `(702.2,235)`；`x=170.5` 新增 7m 南北沥青路并删除旧 4m 米色路。 - 树木色板与 LOD：苗圃 3422 棵实例，Blender 实测苗圃实例总三角面 **1,538,404**（替身多边形口径 **979,559** ≤ 1,350,000 硬顶，较基线 1,897,873 多边形下降约 48%）；全场实例多边形由 3,752,625 降至 **2,842,070**（-24.3%）；`enforce_clearance` 幂等清理压路/入 OBB/贴墙/挡视廊树；85 棵紫叶李 `redbud`、昆明路 16 棵棕榈 + 48 段共享 mesh 绿篱、球场外林带 34 棵、梦云湖环树 43 棵。 - 材质 `classify`：`glassPalette` 补 `425d69`（`#425D69` 新图书馆玻璃，修复无“窗/幕墙”字立面组误判 `kind=0`），`nonGlassPalette` 保持框/肋/金属屋面不误判；新增 `redbud` 分支谓词 `r-g>22 && b-g>8 && r<125` 返回 `kind=2`（保紫红叶簇质感与风动、秋色混入仅 7% 不染黄），三种树干/涂白色返回 `0`；网页湖水色改 `#3B5443` 与 `.05+.32*fresnel` 混合，`surfaces.py` 补砖 `#8D4639` 与沥青 `#525C62`（不加 `_SQUARE`）。 - `check_site.py` 升级：遍历 `northhall.CONVEX_PARTS`、北田径场 `trk_poly+bg_poly`、同名豁免 `('室内运动中心','Maker Center')`、`width/depth` 守卫，保留 `min(w,5)` 路径口径（155 envelopes、545 paths、0 warnings）；`build.py` 导出 `infrastructure_reserves=p.reserved`、`road_surfaces`（真实沥青宽）、`right_of_way_reserves`（`p.infrastructure_reserves` 专用走廊预留）、`corridors`、`wall_segments`；新增真实沥青压路、民大路走廊 `Y[108,136]`、专用 `right_of_way_reserves`（重叠面积 >0.25m² 报错，显式白名单）、围墙穿球场/围网长度 >0.1m 报错，并在每次运行时强制执行故障注入自检。
- 长期记忆 MEM-REALISM-007

## 2026-12-26T07:25:04.979Z · completed · realism

- 起始提交 未记录
- 结束提交 65e84c01406962aae0779f86716957cfe48e0444
- 结果 Round 2 修复北区行政楼南入口雨棚/R0.32钢柱/金字与 setQaPose 极角眼高钳制；Blender 5.3 串行重导，atlas 103/103、viewer 3/3、check_site 0 warnings、patch_windcourt --check、CI 同源构建与 memory 门禁全绿；更新 MEM-REALISM-007（未改 cameras.json/places.js，未跑 Chromium）
- 长期记忆 本轮未标记可复用经验

## 2026-12-26T08:19:52.342Z · completed · deployment

- 起始提交 65e84c01406962aae0779f86716957cfe48e0444
- 结束提交 65e84c01406962aae0779f86716957cfe48e0444
- 结果 Wave 3 已推送上线并真实验收：commit 20fc9abad5f845cdc1abf2e23af499dc92f21772（54 文件，仅在 /private/tmp 新 clone 提交推送，主仓零 git 写操作）。Actions Campus quality checks run 51917486933 与 pages build and deployment run 51917485553 均 success；Pages 四资源线上 SHA-256 与本地一致（scene 8bf40f79…、index 088687c0…、details 8300fa82…、sky f9d73a72…）。纯公网无拦截 Chromium 下 Pages 桌面/手机 0 pageerror/0 console/0 HTTP≥400/requestfailed、loading 隐藏、scrollWidth===innerWidth、__atlasQA undefined；swun.waynote.ink iframe 内外与视口断言全过，唯一 1 条 console 为外层 Caddy 包装页既有 /favicon.ico 404（curl 核实，非本次发布引入）。QA 实拍行政楼金字雨棚双柱、奶油拱、L 馆 19 天窗、工地塔吊、超市街景 z=1.65 均生效且肉眼审图通过。回滚 revert 树与 65e84c0 一致已在 clone 实测。报告 /tmp/swun-w3-release/REPORT.md。
- 长期记忆 本轮未标记可复用经验

## 2026-12-26T15:47:10.664Z · completed · realism

- 起始提交 20fc9abad5f845cdc1abf2e23af499dc92f21772
- 结束提交 20fc9abad5f845cdc1abf2e23af499dc92f21772
- 结果 完成北区26场景720yun同机位对照审计：E1抓104视图26板(scene.gz SHA未改/模型零改动)，E2代码盘点，Kimi-Flash分5区看图(只读+effort low+精简)，Qwen4-Max独立复核12板。产出7吐槽裁决+P1–P12确认问题+16机位校准+可视化dossier已发Alma。根因:Wave3靠卫星推断+测试断言改模型从未真实视觉验收。全程未改模型,待用户逐条确认再建模。
- 长期记忆 MEM-REALISM-008

## 2026-12-26T18:23:33.885Z · completed · realism

- 起始提交 未记录
- 结束提交 b49682fd6dd8981d107de2ebc998a60a6d0a8af4
- 结果 北区五波写实修正完成并发布 b49682f(push main，Pages自动重建+swun.waynote.ink iframe跟随，双域名真实浏览器验收通过)。W1移除对面高楼/W2封闭馆改露天/W3 Maker形体+KFC/W4路网连通/W5行政楼超市博才春晖资产。atlas106/106 viewer3/3 check_site0警告。Kimi-Flash执行+Qwen-Max逐波独立复核+最终累计复核。回滚tag pre-north-fix-20261227，新release tag north-realism-20261227。待用户确认:蓝厅运动类型/尺度、KFC方位；后续:行政楼周边临路、横向支路、桥需测绘。
- 长期记忆 本轮未标记可复用经验

## 2026-12-27T10:55:14.790Z · completed · realism

- 起始提交 未记录
- 结束提交 10e5ca935ca915157be2525276eb8fa0aea083c1
- 结果 按用户裁决与校方证据修复30栋（创培空间/敬文园北楼）学生宿舍与六食堂肯德基：30栋由错误2层Maker Center恢复为7层红砖院落式学生公寓（中心113.89,528.21、卫星多控制点标定残差≤3.6m、白窗框/空调外机/红砖柱廊/门楣创培空间MAKER CENTER与30栋楼号牌），KFC改为六食堂一楼西侧嵌入式门店加店前铺装，DeepSeek执行+独立只读DeepSeek验收
- 长期记忆 MEM-REALISM-009

## 2026-12-27T14:42:17.348Z · completed · ui

- 起始提交 723bca869da57a6ecca886d69f80860d304eb234
- 结束提交 723bca869da57a6ecca886d69f80860d304eb234
- 结果 完成「纸上校园图册」UI 整体改版：重写 atlas/style.css（733→603 行，32→9 个媒体查询），合并顶栏并移入 footerline，新增 tools/ui/layout_gate.py（旧版 30/30 报红，新版 30/30 通过，自检通过）与 atlas/test/layout.test.mjs；atlas 113/113、viewer 3/3、check_site、patch_windcourt、站点 byte 新鲜度通过；memory.test 在 /private/tmp 可写副本 3/3 通过（仓库内 .git 只读 EPERM）。
- 长期记忆 MEM-UI-001

## 2026-12-27T15:15:19.211Z · completed · ui

- 起始提交 723bca869da57a6ecca886d69f80860d304eb234
- 结束提交 723bca869da57a6ecca886d69f80860d304eb234
- 结果 完成加载页「图纸展开」重做：以 scene/details/sky 解码后真实字节驱动百分比与校界描边，内联场景降级为满轮廓呼吸态；保留纸面图册、错误态、420ms 交叉淡出与 reduced-motion。layout_gate 36/36、1.6Mbps 双视口 loader_gate 均通过（0→100、offset 3733.53→0、320px core 276px、最低对比 4.55:1）；atlas 116/116、viewer 3/3、check_site 151 envelopes/552 paths/0 warnings、patch_windcourt 与 memory 检查通过。
- 长期记忆 MEM-UI-002

## 2026-12-27T15:33:49.677Z · completed · ui

- 起始提交 723bca869da57a6ecca886d69f80860d304eb234
- 结束提交 723bca869da57a6ecca886d69f80860d304eb234
- 结果 完成 UI 改版小修：加载图纸改 meet、min(78vw,720px)、viewBox 宽高比，描边 1.4/.22、地点 r=2.2/.20；文本控件焦点环改墨色、按钮仍赭红；错误态新增重新加载，404 注入后两视口点击恢复；sky 接入 fetchAsset 流式累计与 sha256 校验。layout_gate 36/36、loader_gate 2/2、atlas 119/119、viewer 3/3、check_site 151/552/0、patch_windcourt 与 memory 通过；10 张加载与 2 张错误截图逐张肉眼复看。
- 长期记忆 MEM-UI-003

## 2026-12-27T17:31:06.350Z · completed · ui-redesign

- 起始提交 723bca869da57a6ecca886d69f80860d304eb234
- 结束提交 723bca869da57a6ecca886d69f80860d304eb234
- 结果 修复加载校界短横屏裁切与小屏亚像素：CSS 按宽高双维限幅并写入 --plan-ratio，校界采用 non-scaling-stroke 1.2px，地点按 max(2.2,1.8/scale) 重算；layout_gate 新增 6 视口 loading 的 20px 净空/屏幕线宽/点径断言，gate-prefix 6 个 loading 全红、gate-final 36/36 全绿；loader_gate 6/6、atlas 119/119、viewer 3/3、check_site 151/552/0、20 张 1.6Mbps 时序图逐张复看通过，site 与新鲜构建 cmp 一致。
- 长期记忆 MEM-UI-004

## 2026-12-27T17:32:32.119Z · completed · ui

- 起始提交 723bca869da57a6ecca886d69f80860d304eb234
- 结束提交 723bca869da57a6ecca886d69f80860d304eb234
- 结果 全站UI改版为纸上校园图册浅色编辑风并重做加载页为真实字节进度图纸扉页；几何/对比度/触控门禁与静态设计契约测试落地，36/36全绿且旧版0/30、修复前loading 6红证明门禁有效
- 长期记忆 本轮未标记可复用经验

## 2026-12-28T14:19:00.858Z · completed · ui

- 起始提交 c4ee6ea20117ca436ef24a3216cbd3783f408561
- 结束提交 c4ee6ea20117ca436ef24a3216cbd3783f408561
- 结果 完成53个固定地点、31个宿舍、2处室内及加载/地图/错误提示的去审计腔改写；Atlas 120/120、Viewer 3/3、check_site 151 envelopes/552 paths/0 warnings、patch_windcourt、memory check、Python语法、git diff --check与site新鲜构建字节比对通过。ego-browser启动受阻且MCP未配置，未执行真实浏览器布局门禁。
- 长期记忆 MEM-UI-005
