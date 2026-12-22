# 漫游民大

仓库内的 [site/](../site/) 是用于线上静态托管的**拆分资源版**（需通过 HTTP 服务或 `node atlas/preview.mjs site/index.html` 打开）。需要可离线直接双击打开的单文件 HTML 时，请执行不带 `--split-assets` 的构建命令。需要支持 WebGL 2 和 `DecompressionStream` 的新版浏览器。仓库已包含网页构建所需的数据。

公开版使用 `--no-movies`，没有影片入口。默认构建另带电影联动，可将本地生成的 `campus.mp4`、`循光归来-竖屏.mp4` 和 `沿路看民大.mp4` 放到该 HTML 旁边。完整外景导出见[制作说明](../film/README.md)。

## 从项目根目录构建

```sh
npm --prefix atlas ci --cache "$PWD/work/atlas/npm-cache"
npm --prefix viewer ci
npm --prefix atlas test
npm --prefix atlas run build
node atlas/build.mjs --no-movies --split-assets --output site/index.html
node atlas/preview.mjs site/index.html
```

默认读取 `work/scene.gz`、`work/report.json` 和 `src/plan.py` 的校界，也会尝试读取 `work/rooms/reading.gz`、`work/rooms/lecture.gz` 和 `work/rooms/rooms.json`，写入 `work/atlas/index.html`。可通过 `--scene`、`--report` 和 `--rooms` 指定其他输入，其中 `--rooms` 指向含这三个文件的目录。缺少单个室内文件时，构建会报告缺失项并保留室外与已就绪的室内。拆分资源使用 `.json` 公共扩展名承载 gzip 字节，避免部分浏览器拦截跨域二进制下载，网页仍通过 `DecompressionStream` 解压；未显式传 `--asset-version` 时，构建器会基于场景、报告和天空摘要自动生成 `?v=` 查询参数。HTML 中内嵌外景、报告、室内元数据和室内 gzip 的 SHA-256。构建复用旧 `viewer/src/model.js`，Three.js 由 atlas 自己的依赖锁解析。

## 漫游

- **俯瞰**使用拖动旋转、右键拖动平移、滚轮缩放。手机可用单指旋转，双指缩放或平移。方向键转动，Shift 加方向键平移，`+` `-` 缩放。点场景地标、地图地标或地点索引可飞近，`[` `]` 切换上一处和下一处，`0` 回到总览。
- **步行**使用 WASD 移动、按住 Shift 加速、拖动或用方向键转头。触屏可按住方向板移动。地点入口使用预检过的楼外起点，南门由校外朝北进入。碰撞取自校区边界、主要建筑、树干及入口构筑物，梦云湖三桥、坡道和湖心圆台使用模型走面。
- **电影联动**在带电影的版本中支持 9 章横屏、11 章竖屏和 18 个建筑近景。横竖屏按同一时段定位，近景优先匹配同一地点，地图光标显示当前摄影机位置。点「前往」可切回相应地点的三维画面。视频字幕由内嵌的地标时间表生成。
- **场景动态**包含跑者、飞鸟、路上同学和两条道路的车辆。四组天空由电影的 HDR 环境烘焙。天气、时段与季节可以组合切换。更多工具中可暂停动态，系统开启减弱动态时默认暂停。
- **工具**包含小地图、可搜索的展开地图、白天／黄昏／夜色、场景截图、正上方机位、全屏与自动巡游。带 `远景` 前缀的网格编入独立显示分组，俯瞰时可从「更多工具」关闭，步行保留。地图的朝向箭头随视角更新，图上方为校园北区方向。截图导出三维场景 PNG。
- **性能和精度**。大型场景和移动端使用较低的像素与反射预算。支持浮点渲染目标时，梦云湖使用实时平面镜像，其他设备使用天空与水色。碰撞为室外漫游近似，地面可通行范围与现实开放情况可能不同。远景为估景，少数小型构件未加入碰撞。

点位的相对位置来自 [项目总平面](../src/plan.py) 和构建时的模型报告，沿用项目已参考的 [校方校园地图](https://gis.swun.edu.cn/#/) 及公开影像。校方公开的 [南门进出活动安排](https://jy.swun.edu.cn/detail/jobfair?id=22066)、[校园报的体育馆与新星剧场记录](https://news.swun.edu.cn/__local/6/B3/44/EDFB771F07476652F9648012AD6_3DB7BF56_4196D7.pdf#page=1) 和 [博学楼考点公告](https://jjxy.swun.edu.cn/__local/D/3D/A9/166AC1FA0C05DFB7A808C99E98A_6C72F1A1_374D8.pdf#page=4) 用于交叉核查部分名称。校界参考 [OpenStreetMap 校区数据](https://www.openstreetmap.org/way/484351305)，© [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)（ODbL）。校方互动地图直连返回 412，网页采用本项目数据重绘平面。

## 室内

- 选择 **图书馆北馆** 或 **智远楼**，分别点「进入阅览室」「进入阶梯教室」。两处内部都使用人物视点，可走到窗边、书架通道或沿阶梯上下。南馆地点介绍可跳转北馆。弧窗阅览室的建筑定位沿用 [资料来源](../REFERENCES.md) 所列馆方指南。
- 室内使用和室外相同的 WASD、拖动转头及触屏方向板。按 `0` 回到室内入口。右上角「返回校园」或 `Esc` 返回原来的外景机位、选中地点和步行位置。自动巡游进入室内时暂停。
- 室内平面上的箭头表示朝向。「室内为示意」表示空间依据公开资料与示意模型演绎。室内灯光独立于校园的时段设置。

## 实现接口

- [room-data.mjs](room-data.mjs) 的 `prepareRooms(directory)` 验证并内嵌室内元数据和 gzip。每处室内使用其自己的 Z-up 米制坐标。元数据的 `bounds`、`blocks` 为 `[x0,y0,x1,y1]`，`steps` 加第五项地面高程，`spawn` 和 `look` 分别是站立点和注视点。
- [src/rooms.js](src/rooms.js) 的 `createRoomNavigation(meta)` 提供 `surfaceAt(x,y)` 与 `advance(current,dx,dy)`。后者用小步推进处理家具、墙和台阶，供 [AtlasCamera](src/camera.js) 共用。相机的 `enterRoom`、`resetRoomCamera`、`exitRoom` 负责眼高、视场、输入与室外状态。
- [src/main.js](src/main.js) 根据 `north-lib` 和 `zhiyuan` 显示相应的入口，从内嵌数据按需解压，并以共享 WebGL renderer 切换场景。[src/room-render.js](src/room-render.js) 集中管理两处的灯光和场景资源。缓存仅保留最近一处室内，切到另一处前释放前一处的几何、材质和阴影，取消加载不会切换视图。

映月潭与南门东侧曲水使用导出网格的水位、岸坡和桥面，桥面可通行，水域禁止步行。北区五组篮球场和网球场的地图轮廓、入口和围网碰撞由模型的球场网格定位。

民大路步行检测使用模型铺面，中心主轴 `Y=122` 从 `X=100` 至 `X=561` 保持可通行。脚本使用三角网格核查该走廊、室内路线、取景机位和涉及广场的抽样飞行轨迹，画面观感由浏览器验收。
