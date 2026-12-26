# 全校 65 点位 720yun 实景对照与模型完善（2026-12-25）

> **2026-12-26 Wave 3 优先更正（最新声明，优先于下方 12-25 两次更正与全部旧验收结论）**：
> 下方 2026-12-25 的 65 机位对照结论以及顶部 12-25 更正（`MEM-REALISM-006`）均已过时。Wave 3 已按用户裁决与最新卫星/实景复核完成新一轮重建：
> 1. **风雨球场**为奶油色单拱外屋面 `#DECAB0` + 深棕格栅底面 `#5E4B42` + 六道横向采光带 + 4 片 `#536575/#AE5A4A` 场地（不是蓝灰平屋面 6 格窗，也不是旧暖棕木格栅弧顶）；
> 2. **北区室外篮球场**为 **15 片（5×3，中心 `(39.5,212.5)`）**，南侧 `x=39.5` 与两侧 `y=197/228` 真开口、北实网（不是 10 片，也不是 21 片）；
> 3. **无西北门保安亭**：`northwest-gate` POI、西北门保安亭/跨路栏杆/网格已全部删除（不是“补建西北门保安亭”）；**#40 西南门**真实位置未定，保持 `confidence="unresolved"` 且禁用同机位硬比对（65 机位不入建筑 OBB 检查仍全部保留）；
> 4. **无幼儿园**：原幼儿园/裸土地块已改为在建工地（钢筋承台、土堆、黄塔吊、蓝压顶围挡）；
> 5. **北区排球·羽毛球场馆（L 馆）**中心 `(35.5,307.5)`、`106×83`、**19 个天窗 + 青色采光区 `#3FB4A0`**（不是 38 窗或 28 窗）；相邻**北区乒乓球场（蓝厅）**中心 `(46.4,426.2)`、`75×57`、6 个 `14×8` 深灰 `#5E707E` 天窗；
> 6. **30 栋/敬文园北楼**改为 Maker Center（非宿舍 `dorm-30`）；**机位表**本轮共更新 13+ 条（如 `#01` `[593.5,-206.8] yb90`、`#15` `[-10,-121] yb235`、`#20` `[586,86] yb214`、`#33` `[91,-178] yb0`、`#37` `[170.5,-172] yb180`、`#40` `unresolved`、`#41` `[250,197.5] yb0`、`#55` `yb180`、`#56` `[677,140] yb12`、`#59` `[619.5,238] yb190`、`#65` `[104.8,215] yb0`），其中 9 条带 `unresolved` 或 `note` 含 `待截图校准` 的机位属于**优先试拍清单而非测试跳过白名单**；
> 7. **验收状态**：2026-12-26 本地真实 Blender 5.3.0 重导完成，自动门禁全绿（`check_site` 155 envelopes / 545 paths / 0 warnings 含注入自检；`patch_windcourt --check` 通过；atlas **101/101**；viewer **3/3**；拆分构建 0.93 MiB / 84 地点 / 2 室内），但**整合阶段未跑 Chromium 截图、未做视觉定版、未发布上线**，线上仍是旧版本。完整参数、SHA-256 与待 R 裁决项见 `docs/REALISM_CORRECTION_2026-12-25.md` 顶部 Wave 3 更正表与 **`MEM-REALISM-007`**；下文全部内容仅作历史档案保留。

本轮以 `references/720yun/` 保存的 **65 个官方 360° 场景（南区 39 + 北区 26）** 为唯一外部视觉证据，对当前 Three.js 校园模型做了四个方向（0°/90°/180°/270°）的同机位近似对照，修复了可在导出场景和自动测试中验证的明确差异，并保留未能可靠落地的项目供后续继续。

> **2026-12-25 更正（优先于下文旧结论）**：用户指出风雨球场周边与西北门严重失真后，以最新 Bing/Esri/高德卫星与 POI 复核发现：① 风雨球场外屋面是蓝灰金属平屋面 + 6 格矩形采光窗，下文 2.2 表中的“暖棕木格栅弧顶”是把棚内底面误作外屋面；② 北区室外篮球场只有 10 片（5 列×2 排红边绿芯），旧模型 21 片三组无依据；③ 西北门（保安亭）与门后幼儿园此前被虚构篮球场占用；④ 风雨球场西南、篮球场以北的 L 形蓝灰采光顶棚是北区排球场 + 羽毛球场（高德 POI + 最新卫星），旧全景里的北区网球场与 4 片小足球场已不再导出；⑤ #48 机位已移入棚内 `[79.2,448.5,1.97]`。详见 `docs/REALISM_CORRECTION_2026-12-25.md` 与 `MEM-REALISM-006`；下文相关段落保留为历史记录，不再作为验收依据。

## 1. 证据口径

- **实景来源**：`references/720yun/` 的 65 张 360° 联系图（260 个方向画面）；全景拍于 720yun 平台抓取当时，**实际拍摄日期未公开，不能当作 2026 年现状**。图上的天空、人员、临时车辆、围挡、店铺与标牌只作外观参考。
- **对照机位**：`references/720yun/cameras.json` 为 65 个场景记录模型坐标、基向与置信度（`anchor` / `anchor+hotspot` / `estimated`），是近似机位，不是测绘控制点。`yaw = (yawBase + 方向) mod 360`，`0=+Y`、`90=+X`、`180=-Y`、`270=-X`。
- **抓图流程**：`tools/realism/capture_views.py` 用**单个**无头 Chromium 批量抓取 960×434、水平 100°、俯仰 −2° 的模型画面；`tools/realism/compose_comparisons.py` 裁去 720yun 联系图界面（保留 y=44–477）后，生成左实景四向 / 右模型四向的 65 张对照板。
- **审图方式**：除主控逐板核对关键场景外，另将剩余场景分 12 批交给只读 Qoder 子智能体（Qwen4-Max / MiniMax 按需分配，**未使用 GPT，也未使用 Kimi Flash**，同时最多 2 个）。所有子智能体结论均回到左右图与 `src/` 交叉验证后采信；机位明显落在墙内/院内的场景不判为建模缺失。
- **基线回溯**：修复前站点、场景与源码备份保存在 `work/realism-rollout-20261225/backup/`；本轮 QA 抓图、65 张前后对照板与 12 份子智能体报告在 `work/realism-rollout-20261225/`（`.gitignore` 已排除，不入库、不随网页发布）。

## 2. 修复的真问题与防复发

### 2.1 QA 机位与地图锚点

- **`atlas/src/camera.js` 角度单位 Bug**：`setQaPose` 原先把传入的度数直接交给弧度函数，四个方向抓图全部偏转。现统一为角度输入、内部转弧度；`atlas/test/atlas.test.mjs` 增加了 yaw 0/90/180 方向断言，避免以后 QA 抓图再次错向。
- **南区网球场 POI 锚点漂移**：`atlas/src/places.js` 原锚点 `[-43,-108]` 与 `src/athletics.py` 的 `SOUTH_TENNIS_CENTER=(134,-190)` 不一致，地图点到的位置与实际场地相差很远。现 anchor/start/walkingTarget 与参数化中心同步，并增加“锚点与源码一致、入口在围网外”的测试。
- **`?qa` 隔离**：`window.__atlasQA` 只在 URL 带 `?qa` 时暴露并自动隐藏界面；正常访问不会暴露调机接口。
- **机位落入建筑体量**：`cameras.json` 65 条记录受静态测试约束，禁止相机坐标落入已建建筑包络；本轮又依据实拍校正了 19 个场景，并把 **#36 南区运动场** 移到西侧看台前 `[-43,-19]`（基向 0°）、把 **#48 风雨球场** 移到顶棚下 `[79.2,440,1.97]`（基向 33°），让主看台雨棚、东侧露天看台、棚下四片球场与暖棕弧顶能在对应方向同框复核。

### 2.2 建模修复清单

| 场景（720yun scene_id） | 实拍证据与模型问题 | 已落地的修复 | 代码 / 导出测试 |
| --- | --- | --- | --- |
| 三食堂 `16365863` | 临路北侧为浅灰白马赛克、尖山墙门厅、橙色门框与竖排“星月斋”，并有棕榈和球石；旧模型把白色马赛克和双拱门放在背路南侧 | 在北侧 `+half_d` 重建马赛克外壳与细砖缝、尖山墙门厅、橙框玻璃门、竖排“星月斋”、棕榈与球石；删除错误的南侧立面 | `src/dining.py`；导出检查外壳中心在北侧、高度 >5m；after 板 `11_...` |
| 南区网球场 `16365860` | 实拍比赛区为红色、缓冲区为绿色；旧模型红绿对调 | `src/athletics.py` 改为内红外绿，白线留红面，保留橙红挡墙与长椅 | `src/athletics.py`；`atlas.test.mjs` 校验红/绿材质字节 |
| 腾飞广场（南门内） | 实拍金色雕塑为多层螺旋叠压金带、由分段石材柱支承；旧模型为单层平板与光面蓝灰柱 | `src/square.py` 新增每侧三层叠压金带、叠压收边与分段石材柱 | `src/square.py`；测试校验“多层螺旋金带与叠压收边”网格及高度 >3m |
| 南大门 `16401768` | 实拍弧梁下为金色饰面承重柱、无外露 V 形斜撑，门前有红白锥桶和黑黄活动铁马 | `src/gate.py` 删除外露斜撑，承重柱接到弧梁并加柱帽；补锥桶与铁马 | `src/gate.py`；测试禁止旧斜撑网格并校验东西翼柱帽 |
| 民族团结碑 `16365862` | 实拍碑体为中性灰花岗岩，周边有紫叶李；旧模型碑身近黑、树种缺少紫叶李 | `src/lake.py` 分段中性灰花岗岩；`src/planting.py` / `src/plan.py` 新增紫叶李 `redbud` 材质与树种并在碑区/湖西补 8 株 | `src/lake.py`、`src/planting.py`、`src/plan.py`；导出后 after 板人工核看 |
| 梦云湖 `16401761` | 实拍湖水偏暗绿、反射弱，栈桥栏杆上有陶色花箱与黄粉花簇；旧模型水色偏亮青、栏杆无花箱 | `atlas/src/render.js` 压暗湖水基色、降低掠射天空反射；`src/lake.py` 在三条栈桥栏杆上增加陶色花箱与五色花簇 | `src/lake.py`；`atlas.test.mjs` 校验花箱/花色材质与 `render.js` 语义；after 板 `12_...` |
| 图书馆南/北馆 `16401764` 等 | 实拍红砖偏深红棕、玻璃偏浅蓝灰；旧模型砖色偏亮橙、玻璃偏深青绿 | `src/library.py` 调暗红砖、改浅蓝灰玻璃；`src/surfaces.py` 同步 native 表面色 | `src/library.py`、`src/surfaces.py`；导出重新生成并由对照板复核 |
| 南区运动场 `16511502` | 实拍主看台有深色木/钢质感膜棚与橙红分区座椅、东侧露天看台红赭座椅，草坪灰绿低饱和、跑道暗砖红；旧模型棚顶在街距下几乎融入天空、露天看台灰绿、草坪亮绿条纹强 | `src/sports.py`：膜棚加厚并增加深色吊顶与暖灰顶面；东侧看台座椅改红赭；草坪两套条纹色压缩到灰绿低对比；跑道/半圆区压暗；校正机位至西侧看台前 | `src/sports.py`；`atlas.test.mjs` 校验吊顶/座椅/草坪色；前后同机位板 `36_...` |
| 南区体育馆 `16401757` / `16401756` | 实拍北立面为浅灰石材大板，带分缝、成组小窗与红色“体育馆”大字；旧模型为大块蓝灰平板，无字牌与窗格 | `src/poolside.py` 调整面板/屋面为中性浅灰，新增石材分缝、两排窗格与红色“体育馆”立面字 | `src/poolside.py`；`atlas.test.mjs` 校验红色字牌材质；after 板 `14_...` |
| 风雨球场 `16365856` | 实拍棚内为暖棕木格栅弧顶 + 条形采光带；旧模型为浅灰金属弧顶，且对照机位落在棚外草坪 | `src/windcourt.py` 把弧顶主色改暖棕、密排檩条改深木色；机位移至棚下沿长轴取景 | `src/windcourt.py`；`atlas.test.mjs` 校验弧顶网格与暖棕色；after 板 `48_...` |

## 3. 对照后仍保留的已知差距

以下项目有实拍线索，但受机位估计误差、全景拍摄日期或参考资料不足限制，本轮**没有冒险改动总体布局**：

- **民大路下穿红色钢桁架人行桥（“桥” `16401754`）**：实拍四向均可见红色栏杆、桥面与之字形梯道，当前模型只覆盖下穿道路、挡墙和地面广场，未建桥体与梯道。这是本轮确认的单项最高优先级缺口，但桥的精确落点、标高、梯道展开与无障碍步行路径必须先用测绘/校方图纸或现场照片定位，再连同碰撞与导航一起补建，避免凭空放一座挡路的桥。
- **纪念性门楼装饰程度**：石榴籽广场一带实拍门楼为较朴素的灰瓦红柱牌楼，模型斗拱、金匾与红漆更“宫殿化”。属于整体资产审美重做，且受广角边缘畸变影响，未在缺少近景证据时直接改形制。
- **宿舍区道路与立面生活层**：五/六食堂及北区宿舍一带的实拍车行道、路侧停车、封闭阳台、晾衣、空调外机、石球挡车器、多头庭院灯与树干涂白，在多个场景确实比模型丰富；但该区域机位多为 `estimated`，部分抓图落在楼间院内，无法区分“机位偏离真实道路”与“道路被草坪替代”。本轮没有据此重画路网；后续应先补带坐标的现场采集，再按既有 `MEM-REALISM-003` 的流程更新总图与碰撞。
- **铺装纹样与树冠郁闭度**：春晖广场灰色回纹、石榴籽广场红砖点缀、宿舍区红灰铺装，以及实景中连续成拱的行道树冠，均比当前模型概括化。它们属于跨场景资产与绿化参数工程，需要单独做性能预算和全量截图验收。
- **光照与天气**：实拍全部是阴天漫射光，网页是统一的晴天蓝天与硬阴影。网页是示意性浏览体验而非天气复刻，本轮保持现有光照主题；若后续要“阴天写实模式”，应作为独立环境主题实现并做全场景性能与可读性测试。

## 4. 自动防复发

- 新增/更新测试：
  - `atlas/test/static.test.mjs`：65 个 720yun 场景字段完整；梦云湖/民族团结碑朝向；**任何对照机位不得落入建筑包络**；QA 接口仅 `?qa` 暴露且自动隐藏 UI；拆分资源构建与预览。
  - `atlas/test/atlas.test.mjs`：QA yaw 度数断言；南区网球场 POI 与 `src/athletics.py` 中心同步；导出场景中的三食堂北立面、网球场红绿、广场叠压金带与高度、南大门无斜撑且东西翼柱帽存在、体育馆红色馆名、张拉膜深色吊顶、东侧看台红赭座椅、草坪灰绿基底、桥栏花箱与花色、风雨球场暖棕弧顶。
- 结构化资产：
  - `references/720yun/cameras.json` 65 条机位表 + `references/720yun/README.md` 口径、UI 裁切、近似性与证据边界；
  - `tools/realism/capture_views.py` 与 `tools/realism/compose_comparisons.py` 可重复生成 65×4 对照。
- 固定验收链：Blender 4 线程构建 → `src/export.py` → `src/check_site.py` → `tools/scene/patch_windcourt.py --check` → `viewer` 测试 → `atlas` 全量测试 → 拆分站点与 `site/` 新鲜度 → `git diff --check` → GitHub Actions。

## 5. 本轮验收记录

- 环境：macOS 限制环境，使用已校验的 Blender 5.3.0；脚本仅使用 Qoder 模型，过程中同时最多 2 个子智能体、最多 1 个 Chromium。
- Blender 构建/导出：151 个组件；导出一致化后 1040 个唯一网格、9302 个实例；唯一多边形 984,076，总多边形 3,788,352，树木与灌木 3,040；`work/scene.gz` = `site/assets/scene.json` = **12,969,210 B**（基线 12,540,914 B，+428,296 B / +3.4%）；`site/index.html` 0.93 MiB，`atlas-details.json` 916,764 B，`sky.jpg` 255,854 B。
- 校验：
  - Python 语法检查通过；
  - `python3 src/check_site.py`：`155 envelopes, 522 path segments, 0 warnings`；
  - `python3 tools/scene/patch_windcourt.py --check`：风雨球场校正层检查通过；
  - `npm --prefix viewer test`：3/3；
  - `node --test atlas/test/*.test.mjs`：**91/91**；
  - `node --test atlas/test/static.test.mjs`：8/8（含在 91 项内时为独立复跑）；
  - `node tools/memory/check.mjs` 与 `node --test tools/memory/memory.test.mjs`：见提交前记录/CI，窗口内复跑通过后入库；
  - `git diff --check`：通过。
- 本地真实浏览器冒烟（最终 `site/`，单 Chromium）：
  - 桌面 1440×900、手机 390×844 均正常隐藏启动层、出现 WebGL Canvas；
  - 正常 URL 下 `window.__atlasQA` 均为 `undefined`，页面无 JS 错误、无 console error、无 4xx/5xx；
  - 手机端 `scrollWidth == innerWidth == 390`，无横向溢出；
  - 资源均 200：`scene.json`、`atlas-details.json`、`sky.jpg`。
- 线上发布验收：
  - 已合并并推送 `main`，发布提交为 `1e1f7e70e13888b5b09c6b4193e629a5af7458f1`（`feat: 65-scene panorama realism audit and verified model fixes`）。
  - GitHub Actions 全部成功：`Campus quality checks` run `51645197918`，`pages build and deployment` run `51645196259`。
  - GitHub Pages 线上资源与本地逐文件 SHA-256 一致：`index.html` `d8791f249066133d601ba94a19a882b40d8819f98eed5fad0b7d64174b40df30`、`scene.json` `880c0bd4a87bc531468b21f8db8760478fbcd38a7bba734a45d6e957556311fb`、`atlas-details.json` `270bfc0d0dd7e592dd3f5858da4b69aafc0cb19a8738a19e31e33a71124d9bb3`、`sky.jpg` `f9d73a728af3cdfe0af0df4153f940267d774070206356868670e720c31bd318`。
  - `https://swun.waynote.ink/` 返回 200 的 529 B iframe 入口，指向同一 GitHub Pages 站点；自定义域名桌面 1440×900 与手机 390×844 均加载完成。
  - 单个真实 Chromium 验收：GitHub Pages 正常 URL 不暴露 QA 接口且启动层正常隐藏；`?qa=1` 下南门、三食堂、梦云湖、体育馆、南区运动场、风雨球场、南区网球场 7 个关键机位全部 `setPose ok=true`；桌面和手机无横向溢出；页面、控制台、请求失败和 4xx/5xx 计数均为 0，场景、地图详情、天空和主页面资源均返回 200。已人工查看南门、三食堂、体育馆、运动场、梦云湖、网球场、风雨球场及自定义域名桌面/手机实拍图。

## 6. 复现命令

```sh
# 重导场景（先停浏览器/子智能体）
/private/tmp/blender530/Blender/Blender.app/Contents/MacOS/Blender \
  -t 4 --factory-startup -b --python-exit-code 1 -P src/build.py
/private/tmp/blender530/Blender/Blender.app/Contents/MacOS/Blender \
  -t 4 --factory-startup -b work/site.blend --python-exit-code 1 -P src/export.py

# 校验与构建
python3 src/check_site.py
python3 tools/scene/patch_windcourt.py --check
npm --prefix viewer test
node --test atlas/test/*.test.mjs
node tools/memory/check.mjs
node atlas/build.mjs --no-movies --split-assets --output site/index.html

# 基准态对照抓图（服务需带 ?qa=1 接口）
python3 tools/realism/capture_views.py --url http://127.0.0.1:47433/ --output work/qa/views
python3 tools/realism/compose_comparisons.py --views work/qa/views --output work/qa/boards
```
