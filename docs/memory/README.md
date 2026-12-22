# 项目记忆

这里保存漫游民大项目中可复用的成功经验、错误经验、设计决策和交付清单。

记忆的目标是让下一次任务在开始前先读取相关经验，并把已经验证的防复发措施带进实现和验收。原始日志只作为线索，进入这个目录的内容必须经过提炼，能够说明适用范围、根因和后续动作。

## 使用方式

开始任务前运行记忆会话命令。它会检索 active 条目并把起始提交写入 Git 元数据。

```sh
node tools/memory/begin.mjs deployment
```

完成任务后运行结束命令。它会把简短结果写入 `WORKLOG.md`。有可复用经验时添加 `--durable`，命令会生成长期条目并更新索引。

```sh
node tools/memory/finish.mjs --topic deployment --summary "任务结果"
node tools/memory/finish.mjs --topic deployment --summary "新的部署根因" --durable --id MEM-DEPLOY-NEW --type postmortem --title "新的部署经验" --lesson "记录根因" --prevention "添加防复发检查"
node tools/memory/check.mjs
```

GitHub Actions 会在 push 和 pull request 中运行记忆检查、记忆工作流测试、Atlas 回归测试和拆分网页构建。

发现新的错误经验时，同时补充三项内容。记录根因，写出防止再次发生的规则，添加可以验证规则的测试或检查。

经验被新事实取代时，将旧条目标记为 `superseded`，并在正文中链接新条目。不要删除已经影响过项目的历史记录。

## 条目要求

每个条目需要包含唯一编号、类型、状态、适用范围、标签、日期和防复发措施。正文至少包含事件或模式、根因或有效原因、适用范围和防止再次发生四个部分。

## 类型

- `postmortem` 记录已经发生的问题和根因
- `good-pattern` 记录经过验证的有效做法
- `decision` 记录项目级设计决策

## 维护原则

- 记忆服务于下一次工作，避免写成完整操作流水账
- 错误经验描述事实和根因，保留可执行的防复发措施
- 成功经验说明适用条件，避免把一次偶然结果当成通用规则
- 代码测试、构建检查和发布清单优先引用记忆条目
- 失效记忆保留历史，并明确替代它的新条目
