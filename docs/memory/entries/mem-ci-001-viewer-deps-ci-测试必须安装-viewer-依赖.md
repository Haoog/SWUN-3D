---
id: MEM-CI-001-VIEWER-DEPS
type: postmortem
status: active
scope: GitHub Actions、viewer 与 atlas 的联合测试
tags: ci viewer atlas dependencies
created: 2026-12-22
updated: 2026-12-22
prevention: CI 在 Atlas 依赖前安装 viewer 依赖，并在干净环境运行记忆测试、Atlas 回归测试和拆分构建。
related_files: .github/workflows/ci.yml viewer/package.json atlas/package.json tools/memory/memory.test.mjs
related_tests: GitHub Actions Campus quality checks; npm --prefix atlas test; node tools/memory/check.mjs
---

# CI 测试必须安装 viewer 依赖

## 事件或模式

将项目记忆接入开工检索、收工沉淀、索引重建和 GitHub Actions。首轮 CI 暴露 viewer 的 three 依赖未安装，补充 viewer npm ci 后本地与线上质量检查均通过。

## 根因或有效原因

Atlas 回归测试会通过 viewer/src/model.js 导入 three。只安装 atlas 依赖会让本地测试误以为完整、让干净的 CI 环境在测试阶段失败。

## 适用范围

GitHub Actions、viewer 与 atlas 的联合测试

## 防止再次发生

CI 在 Atlas 依赖前安装 viewer 依赖，并在干净环境运行记忆测试、Atlas 回归测试和拆分构建。
