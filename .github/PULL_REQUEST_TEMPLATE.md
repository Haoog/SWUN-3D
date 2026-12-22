## 本次改动说明

<!-- 简述你修改了什么、解决了什么问题 -->

## 改动类型

- [ ] 前端交互 / UI / 地图 / 性能（`atlas/`、`viewer/`）
- [ ] 三维校园参数化建模（`src/*.py`）
- [ ] 文档 / 记忆 / 测试 / CI
- [ ] 问题修复（关联 Issue：#）

## 现实依据与视觉验证（涉及模型或地图时必填）

- **参考证据**（现场照片 / 校方公开资料 / `references/720yun/` 编号与角度）：
- **证据等级**：[ ] 已确认  [ ] 近似推断（已在描述中说明）
- **同机位前后对比截图**（请直接粘贴）：

## 提交前自检

- [ ] 未直接修改或覆盖大二进制产物（`work/scene.gz`、`site/assets/*`）；如为维护者重导请在上方说明体积与面数变化
- [ ] 未提交任何个人隐私或未授权文件
- [ ] `node tools/memory/check.mjs` 通过
- [ ] `python3 tools/scene/patch_windcourt.py --check` 通过
- [ ] `python3 src/check_site.py` 通过（0 warnings）
- [ ] `npm --prefix viewer test` 与 `npm --prefix atlas test` 全部通过
- [ ] `git diff --check` 无格式错误
