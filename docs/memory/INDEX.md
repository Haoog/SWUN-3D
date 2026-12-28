# 记忆索引

这个文件由 `node tools/memory/reindex.mjs` 根据条目 front matter 生成。

## 部署与性能

| 编号 | 类型 | 主题 | 状态 |
| --- | --- | --- | --- |
| [MEM-DEPLOY-001](entries/MEM-DEPLOY-001-target-domain.md) | postmortem | 实际线上域名必须和发布目标一致 | active |
| [MEM-DEPLOY-002](entries/MEM-DEPLOY-002-empty-inline-placeholder.md) | postmortem | 拆分资源后空占位节点会阻塞外部模型加载 | active |
| [MEM-PERF-001](entries/MEM-PERF-001-cdn-path.md) | postmortem | 自定义域名和 CDN 的传输表现需要分别测量 | active |
| [MEM-RELEASE-001](entries/MEM-RELEASE-001-atomic-release.md) | good-pattern | release 目录和哈希核对可以降低发布风险 | active |
| [MEM-DEPLOY-003-CUSTOM-DOMAIN-LARGE-ASSETS](entries/mem-deploy-003-custom-domain-large-assets-自定义域名大资源部署必须验证真实浏览器加载.md) | postmortem | 自定义域名大资源部署必须验证真实浏览器加载 | active |
| [MEM-UI-001](entries/mem-ui-001-ui-改版必须有纸上表面-几何门禁与静态设计契约.md) | good-pattern | UI 改版必须有纸上表面、几何门禁与静态设计契约 | active |
| [MEM-UI-005](entries/mem-ui-005-公开导览文案需去审计腔并同步室内源头.md) | good-pattern | 公开导览文案需去审计腔并同步室内源头 | active |

## 建模与资料

| 编号 | 类型 | 主题 | 状态 |
| --- | --- | --- | --- |
| [MEM-ASSET-001](entries/MEM-ASSET-001-official-branding.md) | good-pattern | 官方品牌素材使用一手来源 | active |
| [MEM-MODEL-001](entries/MEM-MODEL-001-blender-export-boundary.md) | decision | Blender 导出和网页构建分层 | active |
| [MEM-REALISM-001](entries/MEM-REALISM-001-evidence-audit.md) | good-pattern | 现实资料按证据等级进入模型判断 | active |
| [MEM-REALISM-003-DINING-SPORTS-MAP](entries/mem-realism-003-dining-sports-map-食堂道路和运动区地图必须同步表达.md) | good-pattern | 食堂道路和运动区地图必须同步表达 | active |
| [MEM-REALISM-004](entries/mem-realism-004-受限-macos-环境下的-blender-导出与实景修复.md) | postmortem | 受限 macOS 环境下的 Blender 导出与实景修复 | active |
| [MEM-REALISM-005](entries/mem-realism-005-全景对照机位-qa-与导出结构回归.md) | postmortem | 全景对照机位、QA 与导出结构回归 | active |
| [MEM-REALISM-006](entries/mem-realism-006-overhead-evidence-windcourt-northhall.md) | postmortem | 屋顶内外表面与北区场馆总图必须用最新卫星加 POI 交叉核对 | superseded |
| [MEM-REALISM-007](entries/mem-realism-007-北区空间真相与全校材质-树木-路网修正.md) | postmortem | 北区空间真相与全校材质/树木/路网修正 | active |
| [MEM-REALISM-008](entries/mem-realism-008-写实改动必须真实视觉验收而非仅卫星推断加测试全绿.md) | postmortem | 写实改动必须真实视觉验收而非仅卫星推断加测试全绿 | active |
| [MEM-REALISM-009](entries/mem-realism-009-老楼功能改造须查时间线并用多控制点卫星标定-勿拿早年全景与估计机位硬套现状.md) | postmortem | 老楼功能改造须查时间线并用多控制点卫星标定，勿拿早年全景与估计机位硬套现状 | active |

## 其他

| 编号 | 类型 | 主题 | 状态 |
| --- | --- | --- | --- |
| [MEM-CI-001-VIEWER-DEPS](entries/mem-ci-001-viewer-deps-ci-测试必须安装-viewer-依赖.md) | postmortem | CI 测试必须安装 viewer 依赖 | active |
| [MEM-REALISM-002-SPORTS-PRECINCT](entries/mem-realism-002-sports-precinct-运动区必须按现实场地组核对.md) | postmortem | 运动区必须按现实场地组核对 | active |
| [MEM-UI-002](entries/mem-ui-002-加载页必须用真实字节驱动图纸描边与百分比.md) | good-pattern | 加载页必须用真实字节驱动图纸描边与百分比 | active |
| [MEM-UI-003](entries/mem-ui-003-加载图纸必须完整居中且焦点环按控件语义着色.md) | postmortem | 加载图纸必须完整居中且焦点环按控件语义着色 | superseded |
| [MEM-UI-004](entries/mem-ui-004-加载图纸必须按视口双维限幅并按屏幕像素定线宽点径.md) | postmortem | 加载图纸必须按视口双维限幅并按屏幕像素定线宽点径 | active |

## 读取建议

部署任务先读部署与性能条目。涉及建筑、树种、校标或现实差异时再读建模与资料条目。出现新问题时先搜索已有条目，再决定是否新增经验。
