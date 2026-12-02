---
id: docs.pitfalls.bridge-gn-timing-unreliable
title: 桥内用 to_mesh 计时测不出几何节点真实耗时
summary: 在远程 exec 里 dg.update() 后 to_mesh 取几何并计时，读到的是缓存结果（61 万点也显示 0.1ms），无法用于性能分析。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: medium
silence: silent
scope: general
symptom: 给几何节点求值计时，无论点数多少都显示 0.0–0.1 ms，与视口实际卡顿严重不符。
symptoms:
  - 61 万点与 10 万点计时都是 0.1 ms
  - 改参数强制重算后计时仍不变
  - 视口明显卡但脚本说很快
cause: 桥内 exec 的 depsgraph 求值可能异步/已缓存，to_mesh() 读到的是缓存结果，Python 侧计时的只是取数据开销。
detect: 用两个数量级差异的输入对比计时；若差异不成比例，即计时无效。
avoid: 不在桥内做耗时基准；改用节点编辑器 Timings 叠加层、或用结构指标（点数 × 节点数 × 实例顶点）估算。
recover: 放弃脚本计时结论，改为结构分析或直接在视口观察帧率。
triggers:
  - "when_calling: 评估几何节点性能"
  - "when_calling: 比较不同参数下的求值耗时"
applies_to: [docs.geometry-node-jet-cloud]
legacy_ref: 坑库#179
source_type: doc
source: docs/几何节点流体粒子云.md
last_reviewed: 2026-12-02
review_days: 90
confidence: high
related: [docs.pitfalls.node-modifier-name-residue:see-also]
---

# 桥内用 to_mesh 计时测不出几何节点真实耗时

## 根因

远程 exec 里典型的"计时"写法：

```python
t0 = time.perf_counter()
dg = bpy.context.evaluated_depsgraph_get(); dg.update()
e = part.evaluated_get(dg); me = e.to_mesh()
n = len(me.vertices)
dt = time.perf_counter() - t0
```

实测结果：密度 500/1000/2000/3000 分别得到 0.0–0.1 ms，点数却是 10 万到 61 万。这说明 `to_mesh()` 拿的是已求值缓存，Python 只付出了取数据的时间。

## 怎么发现

用**两个数量级差异**的输入对比：

```python
for d in (100, 500, 1000, 2000, 3000):
    print(d, measure(d))     # 若耗时不成比例 → 计时无效
```

正常应看到耗时随点数近似线性增长；全平就说明读到缓存。

## 怎么避免

- 桥内**不做**性能基准，只做结构与数值核验
- 定位瓶颈用 Blender 自带的 **Timings 叠加层**（节点编辑器 → 覆层）
- 粗估用结构指标：`点数 × 节点数 × 是否实例化`

## 本工程的结构性判断（实测有效）

| 指标 | 数值 | 含义 |
|---|---|---|
| 每帧总点数 | 183 万（4 套） | 线性放大所有节点 |
| 每套节点数 | 170 | 每帧全量重算 |
| 实例模板 | ico subdiv 0（12 顶点） | 已是最低，不必再降 |
| Voxel Size | 0.04 | 降到 0.05 体素数降 3.7 倍 |

机制与通用判据见 [[K-0058]]；本条只保留本项目的触发条件与症状。
