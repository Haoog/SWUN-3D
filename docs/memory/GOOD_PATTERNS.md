# 已验证的成功模式

## 资源和发布

- 先把模型外置为 gzip 资源，再让 HTML 只承担界面和启动脚本，首屏传输明显下降。
- 发布前计算本地、远端和线上资源哈希，确认实际内容一致。
- 生产机使用带提交号的 release 目录，通过软链接切换版本，保留旧版本用于回滚。
- 入口 HTML 使用实时校验，模型资源使用 CDN 和可复用缓存。

## 质量和资料

- 现实核查先记录官方事实、推断和无法确认的部分，再决定模型表达。
- 建筑和景观修改同时补充几何测试、路线测试或浏览器截图验收。
- 品牌标识从学校官方公开材料提取，保留原始来源，不用相似图标替代。

## 关联记忆

- [MEM-RELEASE-001](entries/MEM-RELEASE-001-atomic-release.md)
- [MEM-REALISM-001](entries/MEM-REALISM-001-evidence-audit.md)
- [MEM-ASSET-001](entries/MEM-ASSET-001-official-branding.md)
