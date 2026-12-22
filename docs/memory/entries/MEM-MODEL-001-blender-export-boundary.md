---
id: MEM-MODEL-001
type: decision
status: active
scope: modeling, web-build
tags: blender, export, threejs, web-runtime
created: 2026-12-21
updated: 2026-12-21
prevention: 任务开始前先判断修改属于 Blender 离线导出、网页构建还是浏览器渲染，避免为网页部署误要求本机安装 Blender。
related_files: src/export.py, atlas/build.mjs, work/scene.gz, README.md
related_tests: atlas build and browser smoke
---

# Blender 导出和网页构建分层

## 决策

Blender 负责参数化校园建模和离线导出。`src/export.py` 将打开的 Blender 场景写成 `work/scene.gz`。网页构建由 Node.js 读取导出数据，浏览器再由 Three.js 和 WebGL 绘制场景。

## 有效原因

网页界面、资源拆分、启动逻辑和部署可以独立迭代。需要重建校园几何时再进入 Blender 导出流程，不把两类任务混在一起。

## 适用范围

适用于网页交互、资源部署、模型导出和底层几何修改的任务拆分。

## 防止再次发生

任务书必须写明修改层级。网页部署读取已有导出物即可。底层几何改动需要 Blender 环境、导出验证和全量路线回归。
