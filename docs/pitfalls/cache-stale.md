---
id: docs.pitfalls.cache-stale
title: 依赖图未重算（读到旧值）
summary: 改动后在同一次请求里立刻读取，拿到的还是旧值；需跨请求或强制 update 后验证。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: high
silence: silent
scope: general
symptom: 改动后在同一次请求里立刻读取，拿到的还是旧值。
symptoms:
  - 改完立刻读还是旧值
  - 驱动不重算
  - 读回矩阵是旧值
  - 属性面板不刷新
cause: 修改后未打 tag 或未求值，depsgraph 返回缓存结果；驱动求值另有延迟。
detect: 改动与验证分两次请求；若必须同请求，先 update_tag + view_layer.update，再读 evaluated 值。
avoid: 默认跨请求验证；同请求内逐层 update_tag（对象、节点树、控制器）。
recover: 重新发一次请求读取；必要时强制 update 后重跑核验。
triggers:
  - "when_calling: 远程 exec 内改完即验"
  - "when_calling: 直接改 IDProperty 或自定义属性"
  - "when_calling: 新建或改父级后读 matrix_world"
applies_to: [docs.qu-dong-can-shu-hua-cai-zhi-wei-hu, docs.architecture]
legacy_ref: 坑库#7
source_type: doc
source: rules/坑库.md
last_reviewed: 2026-11-30
review_days: 90
confidence: high
related: []
---

# 依赖图未重算（读到旧值）

## 根因

修改后没有打 tag 或没有求值，depsgraph 返回缓存结果；同一次 exec 内读不到新值。驱动求值还有额外延迟，`is_valid` 与表达式值要分开查。

## 判据

改动与验证分两次请求。若必须同请求内验证，执行：

`update_tag()` → `view_layer.update()` → `evaluated_get(dg)` 后重读，值应与改动一致。

机制与通用判据见 [[K-0001]]；本条只保留本项目的触发条件与症状。

## 修复

- 默认跨请求验证。
- 同请求时逐层 `update_tag`（对象、节点树、控制器）再读 evaluated 值。
- 驱动改值后不要立刻读插座，等下一次请求。

## 症状原文

| 原条目 | 原文摘要 |
|---|---|
| #7 | 同一次 exec 内改完立即验证会读到未刷新缓存值 |
| #18 | 新建/刚改父级的对象别回读 matrix_world |
| #21 | 直接改 IDProperty 后驱动不重算 |
| #22 | 材质节点驱动引用自定义属性，改属性不自动重算 |
| #30 | 驱动挂在合成器节点树，读插座需手工 update_tag |
| #51 | 恢复命名空间函数后必须强制驱动重新编译 |
| #57 | 新建空物体后必须 view_layer.update() 再读 matrix_world |
| #60 | SINGLE_PROP 读自定义属性，脚本内改值不重算 |
| #148 | 改自定义属性后依赖图不重算，驱动求值延迟 |
| #167 | 同一 exec 内改自定义属性后驱动看似无效 |
