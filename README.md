# 漫游民大

西南民族大学航空港校区的交互式三维校园。可以从南门沿着金杏大道步行，也可以从高空看南北校区、绕梦云湖一周、走进图书馆北馆和智远楼的室内示意场景。地图收录了 85 处地点和建筑组团，支持切换四季、昼夜和天气。

## 直接体验

仓库内的 [site/](site/) 是用于线上静态托管的**拆分资源版**（`site/index.html` 约 1 MB，场景与室内模型外置在 `site/assets/`），需通过 HTTP 服务或本机预览打开，不能只单独下载 `index.html` 用 `file://` 打开。公开版本不包含电影。

如需**离线单文件版本**，可在本地执行不带 `--split-assets` 的构建命令：

```sh
node atlas/build.mjs --no-movies --output work/atlas/index.html
```

- **俯瞰**　拖动旋转，滚轮缩放，手机双指缩放。按 `0` 回到总览。
- **步行**　在地图选择地点，点「到这里步行」。按 `WASD` 移动，拖动转头，手机使用方向板。
- **飞行**　按 `G` 或点「飞行」进入自由飞行。按 `WASD` 平移，`Q/E` 升降，`Shift` 加速，拖动画面转向。
- **巡游**　按 `T` 或在「更多工具」中点「自动巡游」，可选择校园全景、生活和教学路线，并暂停或调整速度。
- **探索**　按 `M` 搜索地点，按 `L` 切换标注，按 `H` 收起界面。在「四季与光照」中试试金秋黄昏和冬夜。
- **降低设备负担**　在「更多工具」中暂停场景动态，俯瞰时可以关闭校外远景。

## 本地构建

从仓库根目录运行以下命令。构建已在 Node.js 26 上验证，网页所需的十份数据文件在 `work/` 中。修改网页时无需安装 Blender 或重新渲染影片。

```sh
npm --prefix atlas ci
npm --prefix viewer ci
npm --prefix atlas test
npm --prefix viewer test
node atlas/build.mjs --no-movies --split-assets --output site/index.html
node atlas/preview.mjs site/index.html
```

最后一行启动[本机预览](http://127.0.0.1:47431/)（已支持 `./assets/` 拆分资源），按 Control+C 停止。静态站点只需提供 `site/` 内的文件。浏览器在访问者设备上实时绘制三维场景。拆分构建默认生成带内容摘要的 `?v=` 查询参数，更新资源后浏览器会自动拉取新版本。

## 项目记忆

项目经验、错误根因、设计决策和防复发清单保存在 [`docs/memory/`](docs/memory/)。开始任务前按主题检索，完成任务后运行结构检查。

```sh
node tools/memory/begin.mjs deployment
node tools/memory/query.mjs deployment
node tools/memory/finish.mjs --topic deployment --summary "任务结果"
node tools/memory/check.mjs
```

每条新经验都需要说明适用范围和防止再次发生的措施，并尽量关联测试、构建检查或发布清单。使用 `--durable` 会生成长期记忆并自动更新索引。

## 项目结构

| 目录 | 内容 |
| --- | --- |
| [site](site/) | 可直接打开的单文件网页 |
| [atlas](atlas/README.md) | Three.js 交互场景、地图、浏览器构建与测试 |
| [src](src/) | Blender 参数化校园建筑、道路、植物与室内建模 |
| [viewer](viewer/README.md) | 场景解析和早期查看器 |
| [film](film/README.md) | 相机轨迹、Metal 渲染、场景导出和影片制作工具 |
| [score](score/README.md) | 配乐、采样清单和混音脚本 |
| [work](work/) | 预先导出的场景、灯光、天空、室内与动态数据 |

视频、音轨、Blender 工程、工具链和中间渲染分段均留在本地。普通网页构建不会启动影片渲染。若重建整个校园，先备份手工修改，完整制作流程会改写导出数据。

## 资料与精度

本项目为独立创作，依据公开影像和地图近似建模。建筑尺度、部分背立面、植被、室内、宿舍分组和校外环境含创作推断。地图仅服务于模型内漫游。详见[制作参考与素材来源](REFERENCES.md)。

校界参考 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)（ODbL）。网页内含 Three.js 及构建工具的许可文本。

## 参与贡献

欢迎校友和开发者一起完善！提交照片反馈、提 PR 或查看分支保护与性能红线，请见 [CONTRIBUTING.md](CONTRIBUTING.md)。
