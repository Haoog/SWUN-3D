# 北区现实性更正：风雨球场、西北门与排球·羽毛球场馆（2026-12-25）

用户查看线上模型后指出两处明显失真：**风雨球场周边整片区域与真实不符**、**西北门（保安亭）缺失**。回查发现上一轮《全校 65 点位 720yun 实景对照》存在三处误判：

1. 把风雨球场**棚内深棕格栅底面**误当作建筑外屋面，导致外屋面被改成暖棕弧顶；
2. 把拍摄日期未知的旧全景（`#07` 露天小足球场、北区网球场）当成现状，忽略了该地块已经建成 L 形蓝灰采光顶棚场馆；
3. 用虚构的“北区室外篮球场 · 西 / 南 / 中”三组共 21 片球场填满西北门与幼儿园地块。

本轮以最新公开卫星影像、POI 标签与 OSM 几何交叉核对后修正，并在 `docs/REALISM_DIFF_2026-12-25.md` 顶部标注被本更正取代的条目（历史记录保留，不再作为验收依据）。

## 1. 证据与口径

- **最新卫星影像**：Bing Maps z19 与 Esri z19 拼图、高德 z18 卫星图（访问日期 2026-12-25）。Bing z19 以 OSM 已知地物与模型坐标配准后，逐像素数字化北区地块轮廓。
- **POI 标签**：高德标签层标注“北区风雨球场”“北区乒乓球场”“北区排球场”“北区羽毛球场”；OSM 记录风雨球场 way `778925562`、室内体育场 `1366224932`、幼儿园 `1366224931`、西北门 barrier 门线 `X≈-76.5、Y≈106..132`。
- **旧全景证据边界**：`references/720yun/` 65 张全景的拍摄日期未公开；`#07 北区足球场`、`#08 北区篮球场`、`#09 风雨球场` 早于 L 形顶棚建设，属于历史影像。本轮以**最新卫星 + POI** 判定当前总图，旧全景仅用于外观样式参考（风雨球场棚内格栅、场地配色等）。这一判断的前提是公开卫星与高德标签为当前版本；若后续取得带日期的校方测绘资料且与卫星冲突，应以校方资料复核。
- **风雨球场外壳/内表面分证**：航拍/卫星只显示蓝灰金属平屋面与 **6 格矩形采光窗**（2 列 × 3 行，每格约 18.6×8.0m）；棚下透视记录的是深棕格栅底面、灰蓝场地芯、橙红边带与禁区。两者是同一建筑的不同表面，不能互相覆盖。
- **北区室外篮球场数量**：OSM 地块与最新卫星均显示 **5 列 × 2 排 = 10 片**红边绿芯标准场；旧模型的 21 片（6+5+10 三组）无依据。更晚批次卫星显示蓝色面层，与 720yun #08 及 Bing 的红边绿芯存在时效差，本轮维持红边绿芯与 10 片数量，颜色批次差异记为已知边界。
- **L 形顶棚场馆**：配准到模型坐标的轮廓为 `(-29,344) → (29.5,306) → (57,355.5) → (82,355.5) → (83,268) → (31,268) → (-29,272)`，外接尺寸约 **112×88m**，中心 `(27,312)`，屋面标高 8.80–9.10m。西翼 4 片排球、东翼 15 片羽毛球（5 列 × 3 排）；屋面 **38 个矩形采光窗 + 1 片青色采光区**（西翼 4 个轴对齐窗，东翼按翼轴旋转 34 个窗）。西缘较初稿内收 2m 以避开室内运动中心上层包络（余量约 1.16m，`check_site.py` 复验 0 警告）。

## 2. 已落地的修复

| 对象 | 旧模型问题 | 证据 | 修复 | 代码 / 防复发 |
| --- | --- | --- | --- | --- |
| 风雨球场屋面 | 暖棕木格栅弧顶 + 三道通长采光带，把棚内底面当成外壳 | 卫星平屋面、6 格矩形采光窗；棚内格栅与灰蓝场地 | 拆分为蓝灰金属外屋面 `#6C89A8`、深棕金属格栅底面 `#765E4D`、6 格采光窗（玻璃 `#718BA2` + 浅色内衬）；保留白色 V 柱与围栏 | `src/windcourt.py`；`atlas.test.mjs` 校验三套网格颜色；`patch_windcourt.py --check` |
| 风雨球场场地 | 灰蓝场地中心、配色与实拍存在偏差 | 720yun #09 棚内四片灰蓝芯红边场地 | 场地芯 `#586D85`、边带/禁区 `#B65F54`、浅色标线、深蓝篮架 | `src/windcourt.py` |
| 西北门与保安亭 | 完全缺失，位置被“北区室外篮球场 · 西”6 片假球场占用 | OSM 门线 X≈-76.5；高德/卫星可见白色保安亭与道闸 | 在门线建白色保安亭（蓝灰四坡顶、通高玻璃、门、雨棚、“西北门”牌）、双向红白道闸/伸缩栏杆、门柱、护栏与入口前场铺装 | `src/nwgate.py`；`northwest-gate` 点位；`atlas.test.mjs` 校验门线、栏杆跨度与保安亭高度 |
| 幼儿园与门前道路 | 假球场占用；民大路从 -179 就开始下沉，西北门前不是平层 | OSM 幼儿园中心约 (-88,177)；卫星显示暖红砖低层院落 | 新建 68×34m 暖红砖 2 层幼儿园（四坡顶、入口、活动区、围栏）；西侧下坡起点后移至 x=-42、东侧 563→848，门前保持平层（`SURFACE_Z=0.04`） | `src/nwgate.py`、`src/corridor.py`；`details.py`/`promenade.py`/`district.py` 改用 `corridor.height`，删除横穿幼儿园/假球场的旧路径并加绕行；`atlas.test.mjs` 校验坡起与网格范围 |
| 北区室外篮球场 | 6+5+10 三组共 21 片，边界外溢到西北门与南侧 | OSM 地块 + 最新卫星 10 片红边绿芯 | 合并为单一“北区室外篮球场”：5 列 × 2 排 10 片，中心 `(37,214)`；删除“北区室外篮球场 · 西/南/中”点位 | `src/athletics.py`；`atlas.test.mjs`、`patch_windcourt --check` 断言 `courts===10` |
| 北区排球·羽毛球场馆 | 地块上是旧全景的北区网球场（多段）与 4 片小足球场；最新卫星已是整体 L 形采光顶棚 | Bing z19 L 轮廓；高德“北区排球场”“北区羽毛球场” | 新建 L 形蓝灰顶棚场馆：西翼 4 片排球（蓝灰内场+橙色边带）、东翼 15 片羽毛球场（绿面层）、38 个采光窗、青色采光区、白色钢柱、围网与低墙；删除北区网球/小足球导出 | `src/northhall.py`、`src/plan.py`；`north-hall` 点位；`atlas.test.mjs` 校验组件、材质、平顶高度、地块范围 |
| 紧邻球场的楼体体量 | 30 栋、敬文园北楼等紧贴球场的高层塔楼，与卫星/实拍天际线不符 | 最新卫星与 720yun 鸟瞰 | 紧邻北区球场的楼体楼层下调至 4–6 层；外部远景保留 | `src/plan.py` |
| 网页地图与点位 | 风雨球场地图为旧配色；无 L 形场馆；旧网球场/小足球场仍可搜索 | 同上 | 风雨球场地图改蓝灰屋面/灰蓝场地/6 窗；新增 L 形场馆地图（相对地标中心的局部坐标，38 窗+青色区）；删除 `football`/`tennis`/`tennis-north`，映射到 `north-hall`/`covered`；新增“北区排球场”等检索别名 | `atlas/src/map.js`、`atlas/src/places.js`、`atlas/src/film.js`；`atlas.test.mjs` 校验 `data-skylights="38"` 与 38 个窗 |
| 全景对照机位 | #48 机位在棚外草坪；#07 说明沿用旧名称 | 棚下全景与最新卫星 | #48 移至 `[79.2,448.5,1.97]`（棚内），#07 说明更正为“早期全景记录”，位置保留在新馆南侧步行面 | `references/720yun/cameras.json` |

## 3. 自动防复发

- `src/check_site.py`：新增 `北区排球·羽毛球场馆` 时直接导入 `northhall.OUTLINE` 参与包络与路径碰撞检查，**不用外接矩形**（L 形缺口和相邻室内运动中心不会被误报或被遮盖）。
- `tools/scene/patch_windcourt.py --check`：校验 northhall 四个分组的网格与材质（蓝灰屋面/浅灰檐口、米灰采光窗/青色区、排球蓝橙与羽毛球绿面层、白色钢柱围网），禁止任何 `北区小足球场*`/`北区网球场*` 网格导出。
- `atlas/test/atlas.test.mjs`：更新球场组期望为 `[10]`；新增“北区排球·羽毛球场馆以 L 形蓝灰采光顶棚替换旧露天网球与小足球场”回归测试（report 组件中心/宽深、四组网格及材质色、平顶棚高度范围、L 地块边界、点位检索/别名/旧点位移除、步行起点可站且馆内不可穿越、地图 38 窗与青色区）；`legacyDormIds` 测试区分宿舍与其他旧点位映射。
- 工程规则：**外壳与内表面分开取证**；场地数量、边界与入口必须用 OSM + 最新卫星 + POI 交叉核对，旧全景只作历史参考；场景组件几何必须相对组件原点，地图要素必须相对地标中心（`drawFeature` 已用中心平移），并用测试锁定。

## 4. 验收记录

- 构建：Blender 5.3.0（4 线程）`component_count=144`、`mesh_objects=9242`、`unique_polygons=930404`、`total_polygons=3715304`、`trees_and_shrubs=3061`；导出 **1013 个唯一网格、9241 个实例、12.11 MB**。
- 资源：`work/scene.gz` = `site/assets/scene.json` = 12,105,586 B（上一轮 12,969,210 B，减少约 6.7%）；`site/index.html` 971,079 B（0.93 MiB，84 处地点、2 处室内）；`atlas-details.json` 916,539 B；`sky.jpg` 255,854 B。
- 门禁：`py_compile src/*.py tools/scene/patch_windcourt.py` 通过；`python3 src/check_site.py` **150 envelopes, 524 path segments, 0 warnings**；`python3 tools/scene/patch_windcourt.py --check` 通过；`npm --prefix viewer test` 3/3；`node --test atlas/test/*.test.mjs` **93/93**。
- 校验和：`scene.json` SHA-256 `e3880b744e418d4da594f62dda8112720209a0009f2a636d95aeed54b3b02af6`；`index.html` `c537be49d68818e88b2ade6fa82e224c013966544aa9d5a437863c09b18b85df`；`atlas-details.json` `9763b58d27b1577dad4cb6f93426f6812886ae0f1c0e8b6265e6a8d189c1793b`；`sky.jpg` `f9d73a728af3cdfe0af0df4153f940267d774070206356868670e720c31bd318`。
- 本地真实浏览器（单个无头 Chromium，`http://127.0.0.1:47433/?qa=1`）：`wind_over`、`wind_top`、`wind_userlike`、`north_sports_over`、`wind_close_sw`、`wind_interior`、`northhall_over`、`northhall_sw`、`northhall_se`、`northhall_roof`、`north_zone_over`、`nwgate_over`、`nwgate_persp`、`nwgate_street`、`nwgate_inside` 共 15 个机位全部 `setPose ok=true`；`pageerror=[]`、`console error=[]`、4xx/5xx `[]`。人工复核确认：L 形场馆蓝灰屋面、38 个采光窗与青色区、4 片排球/15 片羽毛球布局可见；风雨球场蓝灰平屋面、6 格采光窗、棚内深棕格栅与灰蓝红边场地一致；西北门保安亭、道闸、幼儿园与平层道路就位，门前不再有假球场；紧邻球场楼体为 4–6 层。
- 线上发布与真实域名验收：见下文“发布记录”。

## 5. 复现命令

```sh
# 重导场景（先停浏览器与预览服务）
/private/tmp/blender530/Blender/Blender.app/Contents/MacOS/Blender \
  -t 4 --factory-startup -b --python-exit-code 1 -P src/build.py
/private/tmp/blender530/Blender/Blender.app/Contents/MacOS/Blender \
  -t 4 --factory-startup -b work/site.blend --python-exit-code 1 -P src/export.py

# 校验与构建
PYTHONPYCACHEPREFIX=/private/tmp/swun-pyc python3 -m py_compile src/*.py tools/scene/patch_windcourt.py
python3 src/check_site.py
python3 tools/scene/patch_windcourt.py --check
npm --prefix viewer test
node --test atlas/test/*.test.mjs
node atlas/build.mjs --no-movies --split-assets --output site/index.html
node tools/memory/check.mjs
```

## 6. 发布记录

- 功能提交：`e436aa1561e6a280594042bb50da6daa8330c25c`（`fix: align wind court, northwest gate and north covered courts with campus reality`），已合并推送到 `main`。
- GitHub Actions 全部成功：`Campus quality checks` run `51731867024`；`pages build and deployment` run `51731865939`。
- 线上资源与本地逐文件 SHA-256 一致（`https://haoog.github.io/SWUN-3D/site/`）：`index.html` `c537be49d68818e88b2ade6fa82e224c013966544aa9d5a437863c09b18b85df`、`scene.json` `e3880b744e418d4da594f62dda8112720209a0009f2a636d95aeed54b3b02af6`、`atlas-details.json` `9763b58d27b1577dad4cb6f93426f6812886ae0f1c0e8b6265e6a8d189c1793b`、`sky.jpg` `f9d73a728af3cdfe0af0df4153f940267d774070206356868670e720c31bd318`；`https://swun.waynote.ink/` 返回 200 的 529 B iframe 入口，指向同一 GitHub Pages 站点（入口自 2026-12-22 未变）。
- 真实浏览器验收（单个无头 Chromium）：
  - GitHub Pages 正常 URL：标题“漫游民大 · 西南民族大学航空港校区”，`window.__atlasQA === undefined`，启动层隐藏，WebGL Canvas 1440×900，`scrollWidth == innerWidth == 1440`。
  - GitHub Pages `?qa=1`：南门、三食堂、梦云湖、南区运动场、风雨球场棚内/棚外、北区排球·羽毛球场馆俯视/斜视、北区总览、西北门街景/俯视共 **11 个机位**全部 `setPose ok=true`；线上截图人工复核，L 形场馆蓝灰屋面/38 窗/青色区、风雨球场蓝灰外屋面与棚内场地、西北门保安亭与平层道路均与本地一致。
  - `https://swun.waynote.ink/` 桌面 1440×900 与手机 390×844：iframe 加载完成、无 QA 接口泄露、启动层隐藏、无横向溢出（`scrollWidth == innerWidth == 390`）；页面错误、控制台错误、请求失败、4xx/5xx 均为 0，`scene.json`、`atlas-details.json`、`sky.jpg` 均返回 200。
