# 参与贡献「漫游民大」

欢迎你一起把西南民族大学航空港校区做得更像、更流畅！无论你是会写代码的前端/建模同学，还是单纯想甩一张照片说「这栋楼不像」的校友，都非常欢迎。

体验地址：<https://swun.waynote.ink/>  
开源仓库：<https://github.com/Haoog/SWUN-3D>

---

## 一、不会写代码也能参与（最快方式）

直接打开 [Issues](https://github.com/Haoog/SWUN-3D/issues/new/choose)：

- **地点不像 / 缺建筑 / 路不对**：选择「实景差异反馈」模板，写清地点名、哪里不对，顺手贴一张手机实拍或全景截图（非常管用！）。
- **网页卡顿 / 黑屏 / 交互异常**：选择「网页 Bug / 性能反馈」模板，说明设备、浏览器和大致操作步骤。

仓库内 [references/720yun/](references/720yun/) 已收录 65 个官方全景点位的 360° 四向拼图（南区 39 + 北区 26），可以直接引用编号和角度作为依据。

---

## 二、本地开发与验证

依赖 Node.js 26 与 Python 3（修改网页端**无需**安装 Blender）：

```sh
npm --prefix atlas ci
npm --prefix viewer ci

# 运行全部测试与检查
node tools/memory/check.mjs
python3 tools/scene/patch_windcourt.py --check
python3 src/check_site.py
npm --prefix viewer test
npm --prefix atlas test

# 构建拆分版并本机预览（http://127.0.0.1:47431/）
node atlas/build.mjs --no-movies --split-assets --output site/index.html
node atlas/preview.mjs site/index.html
```

---

## 三、分支与 PR 合并规则

为了避免多人协作改乱 `main` 分支或触发大文件冲突，请遵守以下约定：

1. **禁止直接推送 `main`**：请 Fork 后新建分支提交 Pull Request，通过 **CI 全绿 + 维护者 Review** 后采用 Squash and merge 合并。
2. **只改源文件，不混提交大二进制**：
   - **前端 / 文档 / 测试 PR**：修改 `atlas/`、`viewer/`、`docs/`、`README.md`；
   - **三维模型 PR**：修改 `src/*.py` 参数化源脚本，**不要**手工改 `site/` 或打一次性二进制补丁；
   - `work/scene.gz`（约 12.5 MB）与 `site/` 产物由维护者在合并时统一重导与构建，避免多人二进制合并冲突。
3. **写实度改动必须附「证据 + 对比图」**：
   - 现实依据：现场实拍、校方公开图，或 `references/720yun/` 对应文件编号与角度（区分「已确认」与「近似」）；
   - 效果证明：至少 1 组网页**同机位修改前后对比截图**；
   - 缺乏依据凭感觉改建筑位置、尺寸或道路拓扑的 PR 会暂缓合入（标记 `needs-evidence`）。
4. **碰撞与性能红线**：
   - `python3 src/check_site.py` 必须 **0 warnings**（不穿楼、不断路）；
   - `npm --prefix atlas test` 与 `npm --prefix viewer test` 全部通过；
   - 除非新增核心地标，不要无故显著增加多边形数量、`work/scene.gz` 体积或触发全局阴影开销。
5. **项目记忆同步**：涉及踩坑根因或架构决策时，按 [docs/memory/README.md](docs/memory/README.md) 记录经验并保证 `node tools/memory/check.mjs` 通过。

---

## 四、免责与素材说明

本项目为非官方个人兴趣作品，建筑尺度、部分立面、植被、室内与校外环境含近似推断。提交照片或反馈时请勿包含个人隐私或非公开敏感文件。
