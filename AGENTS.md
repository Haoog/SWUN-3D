# 漫游民大项目协作规则

## 记忆优先

开始任务前先阅读 `docs/memory/README.md`，再按当前任务主题运行记忆检索。

```sh
node tools/memory/query.mjs deployment
node tools/memory/query.mjs realism
node tools/memory/query.mjs blender
```

任务第一步运行记忆会话开始命令。主题可以使用部署、性能、realism、blender 或当前任务中的关键词。

```sh
node tools/memory/begin.mjs deployment
```

已有记忆与当前事实冲突时，以当前可验证事实为准，并更新原条目状态或新增替代条目。

## 经验沉淀

每次任务结束时运行任务结束命令，先写入工作日志。发现可复用经验时，在同一条命令中使用 `--durable` 生成长期记忆并自动更新索引。

```sh
node tools/memory/finish.mjs --topic deployment --summary "完成资源拆分并验证真实域名"
node tools/memory/finish.mjs --topic deployment --summary "发现目标域名遗漏" --durable --id MEM-DEPLOY-NEW --type postmortem --title "新的部署经验" --lesson "记录根因" --prevention "添加发布前检查"
```

每次任务结束还要运行 `node tools/memory/check.mjs`。新发现的问题需要记录根因和防止再次发生的措施。经过验证的有效做法也要记录适用范围，避免下一轮重复试错。

能够自动检查的经验应关联测试、构建检查或发布清单。只写文字而没有任何可执行防复发措施的条目不算完成。

## 代码与发布

- 开工前和交付前核对本地 `HEAD`、`origin/main` 和工作区状态
- 真实线上验收必须使用用户实际访问的域名
- 发布前保留带版本号的 release 和可回滚路径
- Blender 导出、网页构建和浏览器渲染分开判断，避免混淆修改层级
- 保留未跟踪的 `校方沟通附件/`，除非用户明确要求处理它
