# 错误经验与复盘

## 当前有效的错误经验

- [MEM-DEPLOY-001](entries/MEM-DEPLOY-001-target-domain.md) 只验证 GitHub Pages，遗漏用户实际打开的自定义域名。
- [MEM-DEPLOY-002](entries/MEM-DEPLOY-002-empty-inline-placeholder.md) 拆分模式仍保留空的 `scene-data` 节点，启动代码误选空内嵌数据。
- [MEM-PERF-001](entries/MEM-PERF-001-cdn-path.md) 只验证自动化浏览器的速度，没有测量用户 Chrome 访问自定义源站时的资源传输速度。

## 复盘要求

每次复盘只保留对下一次工作有用的内容。事件经过用于定位根因，防复发规则必须能够落到测试、脚本、发布清单或工作流中。
