# 《循光归来》的制作文件

本机用 Apple Silicon、Metal、Blender 4.5.18 LTS、Python 3.11、Node 26 和 FFmpeg 9.0 生成。以下命令从项目根目录执行。首次重建建议在新目录运行，避免覆盖自己已改的输出。

## 场景与网页

完整制作需另行安装 `.tools/Blender.app`、`.tools/env/bin/python` 和 `.tools/ffmpeg`。迁移项目时安装兼容版本的 Blender、Xcode 命令行工具和 Node。把 Blender 放在相同相对位置，或设置 `BLENDER` 为可执行文件。校名由本地中文字体转为网格，换机可设置 `CAMPUS_FONT` 指向支持中文的字体文件。

在新机器上准备 Python 环境和网页依赖。已有环境可以跳过。

```sh
mkdir -p .tools
python3.11 -m venv .tools/env
.tools/env/bin/python -m pip install -r film/requirements.txt
ln -s "$(.tools/env/bin/python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" .tools/ffmpeg
npm --prefix atlas ci
npm --prefix viewer ci
```

先执行下面的命令。脚本会从 Poly Haven 补齐缺少的四张 CC0 天空贴图并核对文件校验值，生成两套室内，编译 Metal 程序，检查相机与场景的净距，再把人物、天空、交通和电影定位数据装入网页。输出为 `work/site.blend`、`work/scene.gz`、`work/film/`、`work/rooms/` 和 `work/atlas/index.html` 等文件。网页里的电影需要同目录的三份 MP4。只需要交互版时可按[网页说明](../atlas/README.md)使用已导出的数据和 `--no-movies`。

```sh
bash film/build-site.sh
npm --prefix viewer test
```

- [总平面](../src/plan.py) 按校园局部坐标放置各组建筑。[主入口](../src/gate.py)、[图书馆](../src/library.py)、[梦云湖](../src/lake.py) 和 [智远楼](../src/zhiyuan.py) 分别独立建模。
- [横屏航线](flight.py) 和 [竖屏航线](portrait.py) 使用独立的周期三次样条。竖屏使用另一条时间曲线控制同一世界里的天气、光线、车辆和人物。网页的定位基于 [四分之一秒采样表](atlas_route.py)，Blender 的航线另存完整的帧级采样。
- [电影渲染](metal.mm) 读取 [模型缓冲区](pack.py)，逐帧进行光栅化、近远两组阴影、镜面和水面反射、灯光与天气，再累积快门内的子采样。叶隙眩光控制在 [light.metal](light.metal) 中。日常完整重建使用 [movie.py](movie.py) 即可。[ginkgo.py](ginkgo.py) 是首次成片后局部重渲用的专用脚本，依赖初始分段的关键帧位置。
- [场景检查](clearance.py) 每秒对静态三角面采样 120 次。[角色检查](checkmotion.cpp) 进一步检测镜头附近的运动包络。两者不能代替画面审看。

## 音乐和环境声

[配器说明及采样来源](../score/README.md)。首次需要获取固定版本的乐器采样。混音分别与各版的零秒对齐。

```sh
PY=.tools/env/bin/python
"$PY" score/fetch_samples.py
"$PY" score/render.py
"$PY" score/check_audio.py --json work/score/qa.json
"$PY" score/short_score.py
"$PY" film/ambience.py
"$PY" film/portrait_sound.py
"$PY" score/walk.py
bash film/soundtrack.sh
```

## 分段渲染和检查

命令会创建新分段目录。重跑同一命令会复用参数相符且完整的章节。模型或渲染器有变动时用新的任务名，保留以前的分段。只改音乐，可对已有任务使用 `--assemble` 重新混流。

```sh
PY=.tools/env/bin/python
D='outputs/实景校准版'
mkdir -p "$D/模型" work/v3/qa
caffeinate -i "$PY" film/movie.py cinema-wide --samples 24 --shutter .43 --output "$D/循光归来-4K.mp4"
caffeinate -i "$PY" film/movie.py cinema-tall --portrait --samples 24 --shutter .41 --threads 4 --output "$D/循光归来-竖屏.mp4"
"$PY" film/inspect_movie.py "$D/循光归来-4K.mp4" --hz 60 --seconds 180 --width 3840 --height 2160 --report work/v3/qa/wide-final.json
"$PY" film/inspect_movie.py "$D/循光归来-竖屏.mp4" --hz 60 --seconds 90 --width 1080 --height 1920 --report work/v3/qa/portrait-final.json
caffeinate -i "$PY" film/movie.py cinema-walk --walk --samples 16 --shutter .45 --threads 4 --output "$D/沿路看民大.mp4"
"$PY" film/inspect_movie.py "$D/沿路看民大.mp4" --hz 60 --seconds 90 --width 2560 --height 1440 --report work/v3/qa/walk-final.json
bash film/web-cut.sh "$D/循光归来-4K.mp4" "$D/campus.mp4"
"$PY" film/captions.py
"$PY" film/stills.py
node atlas/build.mjs --output "$D/漫游民大.html"
bash film/check-mac.sh
```

[播放器包装脚本](package_web.py) 会核对三部影片及横屏的网页版本、片长、章节、音轨、字幕与网页场景来源，并对压缩包内每个文件比较内容。把 [制作参考](../REFERENCES.md) 复制到 `outputs/实景校准版/制作参考.md` 后使用 `.tools/env/bin/python film/package_web.py`。若修改了章节或航线，同步更新校验基线。本版横屏在 57.1 秒穿过红色纪念门，横梁退出画面时平均亮度有一次明显变化。

## 可编辑 Blender 动画

先生成音轨与场景。原始场景仅保留建模对象，电影相机、人物、雨雪、光源和内嵌音轨由单独步骤加入。下面将覆盖实景校准版目录下同名工程，手工调整过的文件请先另存。

```sh
BL=".tools/Blender.app/Contents/MacOS/Blender"
D='outputs/实景校准版/模型'
mkdir -p "$D"
"$BL" -b work/site.blend --python-exit-code 1 -P film/camera.py -- "$D/航空港校区.blend" --sky --vehicles --people
"$BL" -b -Y "$D/航空港校区.blend" --python-exit-code 1 -P film/check_edit.py
cp work/rooms/reading.blend "$D/图书馆北馆-弧窗阅览室.blend"
cp work/rooms/lecture.blend "$D/智远楼-阶梯教室.blend"
```

工程第 1 帧为影片起点，第 10,801 帧保留首尾衔接姿态。 [重开校验](check_edit.py) 检查整条相机位置、四元数、焦距和打包音轨，并在 27 处实测场景求值。Blender 引擎与电影渲染器各自处理材质、动画和天气。
