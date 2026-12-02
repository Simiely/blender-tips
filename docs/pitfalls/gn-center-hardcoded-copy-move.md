---
id: docs.pitfalls.gn-center-hardcoded-copy-move
title: 撒点云中心硬编码导致复制移动后与裁剪窗口错位
summary: 云中心与缩放中心若写成常量，改了裁剪网格形状或复制模块并移动后，云仍留在旧位置，粒子与窗口错开。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: high
silence: silent
scope: general
symptom: 复制粒子模块并移动后，粒子云没有跟着裁剪网格走；或改小裁剪网格后，粒子云的可见区域与网格对不齐。
symptoms:
  - 副本移动后粒子云与网格错位，原件却看着正常
  - 改了裁剪网格形状，粒子分布区域没跟着变
  - 云质心与内嵌网格中心偏差远大于 fade 造成的偏移
cause: CloudTransform 的 Translation、RangeScale 的缩放中心被写成固定常量（取自建库时的网格中心）。网格形状改变或对象移动后，常量不再等于真实中心。
detect: 分别求「可见粒子质心」与「内嵌网格顶点均值」，两者差值应在 fade 偏移量级（0.03–0.17）；实测副本曾达 1.38。
avoid: 用 Attribute Statistic（Geometry=分离出的网格，Attribute=Input Position，domain=POINT，data_type=FLOAT_VECTOR）取 Mean，同时接到云 Translation、RangeScale 的 Sub/Add 中心。
recover: 把常量替换成 Attribute Statistic.Mean 连线；改完后重新核验云质心与网格中心的一致性。
triggers:
  - "when_calling: 复制粒子模块后需要独立移动"
  - "when_calling: 修改裁剪网格形状"
  - "when_calling: 搭建撒点云定位"
applies_to: [docs.geometry-node-jet-cloud]
legacy_ref: 坑库#174
source_type: doc
source: docs/几何节点流体粒子云.md
last_reviewed: 2026-12-02
review_days: 90
confidence: high
related: [docs.pitfalls.gn-selfcontain-sync:see-also, docs.pitfalls.node-modifier-name-residue:see-also]
---

# 撒点云中心硬编码导致复制移动后与裁剪窗口错位

## 根因

撒点立方体要在世界空间定位到"裁剪网格的中心"。早期实现是在 Python 里算一次网格顶点均值，然后写进 `CloudTransform.Translation` 的 `default_value`。

这个常量在两种情况下失效：

1. 用户把裁剪网格改小/改形 → 真实中心变了，常量没变
2. 复制整个模块并移动 → 内嵌几何跟着对象走，常量还是旧值

`RangeScale_Sub/Add` 的缩放中心也是同一个常量，属于同一处问题。

实测数据（同一工程的两套模块）：

| 对象 | 云质心 z | 内嵌网格中心 z | 偏差 |
|---|---|---|---|
| 原件 | −6.334 | −5.986 | 0.35 |
| 副本 | −5.897 | −4.515 | **1.38** |

## 怎么发现

不要只看画面"看起来还行"——云体积远大于网格时，错位会被掩盖。要量化：

```python
# 云质心（点云级）
centroid = mean(SetP 输出的点)
# 网格中心（内嵌 role=1 顶点均值）
center = mean(mesh.vertices[i] for i where jet_role == 1)
print(centroid, center, 偏差)
```

偏差 >0.5 基本可以确定中心没动态化。

## 怎么避免

```python
stat = N.new("GeometryNodeAttributeStatistic")
stat.data_type = 'FLOAT_VECTOR'
stat.domain = 'POINT'
L.new(sep_grid.outputs["Selection"], stat.inputs["Geometry"])
L.new(pos.outputs["Position"], stat.inputs["Attribute"])

L.new(stat.outputs["Mean"], xf.inputs["Translation"])      # 云中心
L.new(stat.outputs["Mean"], rs_sub.inputs[1])             # 缩放中心
L.new(stat.outputs["Mean"], rs_add.inputs[1])
```

注意 `Mean` 是**顶点平均**，不是包围盒中心，两者对楔形网格有差异，用错会让云偏移。

## 怎么恢复

把三处中心全部改接 `Attribute Statistic.Mean` 后，重新核验：

- 修正后副本偏差从 1.38 降到 0.026
- 移动模块 +2.0 X，云质心 deltaX = 2.0，Y/Z 零漂移

机制与通用判据见 [[K-0056]]；本条只保留本项目的触发条件与症状。
