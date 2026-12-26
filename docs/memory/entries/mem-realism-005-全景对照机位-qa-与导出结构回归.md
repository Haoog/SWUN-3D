---
id: MEM-REALISM-005
type: postmortem
status: active
scope: realism
tags: realism,panorama,qa,blender,regression
created: 2026-12-24
updated: 2026-12-25
prevention: 65 条机位表与梦云湖/碑朝向由 atlas/test/static.test.mjs 校验且禁止落入建筑；setQaPose 以角度输入并有 yaw 断言；南区网球场 POI 锚点与 src/athletics.py 同步测试；三食堂北立面位置、网球场红绿、广场金带、南门柱帽、体育馆馆名、运动场配色、桥栏花箱、风雨球场蓝灰外屋面/深棕格栅底面/六格采光窗（该旧屋面/天窗表述已过时，现更正见 MEM-REALISM-007）均由 atlas.test.mjs 检查导出网格/材质；每次重导后强制 check_site、patch_windcourt --check、viewer/atlas 测试、拆分站点构建、真实浏览器桌面+手机冒烟与 GitHub Actions。
related_files: src/dining.py src/athletics.py src/square.py src/gate.py src/lake.py src/library.py src/surfaces.py src/sports.py src/poolside.py src/windcourt.py src/planting.py src/plan.py atlas/src/camera.js atlas/src/places.js atlas/src/render.js tools/realism/capture_views.py tools/realism/compose_comparisons.py references/720yun/cameras.json references/720yun/README.md docs/REALISM_DIFF_2026-12-25.md
related_tests: atlas/test/atlas.test.mjs atlas/test/static.test.mjs src/check_site.py tools/scene/patch_windcourt.py
---

# 全景对照机位、QA 与导出结构回归

## 事件或模式

依据 references/720yun 全部 65 个官方 360° 场景（260 个方向画面）完成四向同机位视觉审计，采用 Qoder Qwen4-Max/MiniMax 分批只读审图、最多 2 个子智能体且只用 1 个 Chromium；修复三食堂北立面与星月斋、南区网球场红绿面层、腾飞广场叠压金带与石材柱、南大门承重柱和交通设施、民族团结碑灰花岗岩与紫叶李、梦云湖暗绿水面与栈桥花箱、图书馆砖/玻璃色调、南区运动场膜棚吊顶/座椅/草坪/跑道、南区体育馆北立面馆名窗格、风雨球场暖棕木格栅弧顶；修正 QA 机位角度当弧度 Bug、南区网球场 POI 锚点漂移、19 个场景机位并校准 #36/#48，加入相机不入建筑与结构回归测试。Blender 5.3.0 重导后 1040 唯一网格/9302 实例/984076 唯一多边形/3788352 总多边形/3040 树木灌木，scene 12.97MB(+3.4%)；check_site 0 warnings、windcourt check 通过、viewer 3/3、atlas 91/91、桌面与手机真实浏览器 0 错误 0 404 且正常 URL 不暴露 QA 接口。桥 #53 红色钢桁架人行桥与宿舍区道路/立面仍列为待精确定位的后续项。

## 根因或有效原因

实景对照的假差异主要来自三类根因：QA setQaPose 把角度当弧度、POI 锚点未与参数化源同步、近似机位落入建筑或室内；另有三食堂白色立面放错南北侧但旧清单未校验导出位置。只有把机位可信度先校准、再用四向图交叉确认，才能把真实结构/配色差异与机位假象分开。

## 适用范围

realism

## 防止再次发生

65 条机位表与梦云湖/碑朝向由 atlas/test/static.test.mjs 校验且禁止落入建筑；setQaPose 以角度输入并有 yaw 断言；南区网球场 POI 锚点与 src/athletics.py 同步测试；三食堂北立面位置、网球场红绿、广场金带、南门柱帽、体育馆馆名、运动场配色、桥栏花箱、风雨球场暖棕弧顶均由 atlas.test.mjs 检查导出网格/材质；每次重导后强制 check_site、patch_windcourt --check、viewer/atlas 测试、拆分站点构建、真实浏览器桌面+手机冒烟与 GitHub Actions。

## 2026-12-25 更正

本条目中“风雨球场暖棕木格栅弧顶”的结论已被 `MEM-REALISM-007` 与 `docs/REALISM_CORRECTION_2026-12-25.md` 取代：暖棕色只属于棚内格栅底面，外屋面为蓝灰金属平屋面 + 6 格矩形采光窗；北区网球场/小足球场与 21 片篮球场布局也已按最新卫星与 POI 更正为 L 形排球·羽毛球场馆与 10 片室外篮球场。其余关于机位、QA 隔离、导出结构回归的经验继续有效。
