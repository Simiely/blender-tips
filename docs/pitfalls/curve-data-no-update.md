---
id: docs.pitfalls.curve-data-no-update
title: Curve 数据块没有 update() 方法
summary: 只有 Mesh 有 update()；对 Curve data 调用会 AttributeError，而且此前的控制点修改已经生效，需要手动回滚。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: low
silence: silent
scope: general
symptom: "改完曲线控制点后调用 curve.data.update() 抛 AttributeError: 'Curve' object has no attribute 'update'。"
symptoms:
  - "AttributeError: 'Curve' object has no attribute 'update'"
  - 脚本中断在 update 那行，但几何已经被改过
  - 后续恢复逻辑没执行，场景留在半改状态
cause: Mesh 数据块提供 update()，Curve 数据块不提供；曲线控制点赋值后无需调用，几何在访问时即反映新值。
detect: 看异常类型是否为 AttributeError 且指向 update。
avoid: 对 Curve 不做 update()；需要标脏时用 obj.update_tag() / data.update_tag()。
recover: 去掉 update() 重跑；若脚本中途失败，先按原始值恢复控制点再继续。
triggers:
  - "when_calling: 脚本修改贝塞尔控制点后"
  - "when_calling: 同步曲线几何"
applies_to: [docs.geometry-node-jet-cloud]
legacy_ref: 坑库#178
source_type: doc
source: docs/几何节点流体粒子云.md
last_reviewed: 2026-12-02
review_days: 90
confidence: high
related: []
---

# Curve 数据块没有 update() 方法

## 根因

`Mesh` 有 `update()`，`Curve` 没有。曲线控制点 `bp.co = ...` 赋值后立刻生效，读 `bezier_points[i].co` 就是新值，不需要 flush。

## 危险点

脚本常写成"改 → update → 校验 → 失败恢复"，但 `update()` 抛错的位置在**改动之后**，导致：

1. 几何已改
2. 脚本异常退出
3. 恢复分支没跑 → 场景停在半改状态

实测就遇到过：曲线被整体上移 0.5 后脚本崩了，粒子内嵌曲线仍是旧的，内外不一致。

## 怎么避免

```python
for bp in spl.bezier_points:
    bp.co.z += 0.5
# 不要写 curve.data.update()
curve.data.update_tag()      # 需要标脏时用这个
```

或者干脆不标脏——同步逻辑直接读 `bezier_points` 的坐标，不依赖 depsgraph。

## 怎么恢复

去掉 `update()` 调用；若已经半改，按记录的原始值逐个恢复 `co`/`handle_left`/`handle_right`，再重新同步。

机制与通用判据见 [[K-0068]]；本条只保留本项目的触发条件与症状。
