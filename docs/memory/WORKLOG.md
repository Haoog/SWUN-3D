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
