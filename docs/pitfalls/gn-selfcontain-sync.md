---
id: docs.pitfalls.gn-selfcontain-sync
title: 自包含几何节点系统改外部对象后粒子不更新
summary: 把网格/曲线内嵌进粒子 mesh 后，节点组不再读外部对象；改外部网格或曲线而不做同步，粒子完全不会变化。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: high
silence: silent
scope: general
symptom: 编辑裁剪网格的形状或曲线的控制点，粒子的分布/流动完全没有变化。
symptoms:
  - 改了裁剪网格外形，粒子看起来没反应
  - 改了流动路径曲线，流动方向不变
  - 外部网格顶点数和粒子内嵌网格顶点数不一致
cause: 为了实现"复制即可独立工作"，几何被内嵌到粒子自身 mesh（jet_role 分区），节点组从 Group Input.Geometry 分离取用，因此外部网格/曲线只是编辑源，不再是数据来源。
detect: 比较外部网格顶点数与粒子 mesh 中 jet_role==1 的顶点数；不等即为未同步。或比对两者顶点坐标最大偏差。
avoid: 每次改完外部网格/曲线立即执行同步；批量场景用按父级配对的批量同步。
recover: 运行同步（插件「同步所有粒子」或 sync 脚本），重建 role=1/role=2 分区并重写 jet_role。
triggers:
  - "when_calling: 编辑裁剪网格外形"
  - "when_calling: 编辑流动路径曲线控制点"
  - "when_calling: 复制模块后修改其中一套的网格"
applies_to: [docs.geometry-node-jet-cloud]
legacy_ref: 坑库#175
source_type: doc
source: docs/几何节点流体粒子云.md
last_reviewed: 2026-12-02
review_days: 90
confidence: high
related: []
---

# 自包含几何节点系统改外部对象后粒子不更新

## 根因

自包含架构把裁剪网格顶点/面与曲线贝塞尔采样点写进粒子对象自己的 mesh，用 `jet_role` 区分：

| jet_role | 含义 |
|---|---|
| 0 | 占位点（原 mesh 保留的 1 个顶点） |
| 1 | 裁剪网格顶点 + 面 |
| 2 | 曲线采样点 + 链状边 |

节点组用 `Separate Geometry(jet_role == 1/2)` 从 `Group Input.Geometry` 里分离，**不再有 Object Info**。所以外部 `喷流_裁剪网格` 改成什么样，节点组都看不见。

这是"复制即可独立工作"的必然代价：数据必须随对象走，就不能同时依赖外部引用。

## 怎么发现

```python
# 外部网格顶点数
n_ext = len(grid.data.vertices)
# 粒子内嵌网格顶点数
roles = [d.value for d in part.data.attributes["jet_role"].data]
n_emb = roles.count(1)
print(n_ext, n_emb)          # 不等 = 未同步
```

逐点比对更严格：把外部顶点变换到粒子局部空间后与 role=1 顶点比较，最大偏差应为 0.0。

## 怎么避免

1. 改完外部网格/曲线**立刻**点一次同步
2. 多套模块时用批量同步：遍历所有使用该节点组的粒子，按 `part.parent.children` 里名字前缀匹配自己的网格/曲线，各自配对
3. 曲线同步要重新按贝塞尔采样（每段 24 点），不能沿用旧点

同步逻辑要点：

```python
inv = part.matrix_world.inverted()
grid_pts  = [inv @ (grid.matrix_world @ v.co) for v in grid.data.vertices]
curve_pts = bezier_samples(curve, inv, seg=24)     # 每段 24 点
verts = placeholder + grid_pts + curve_pts
faces = [偏移后的 grid_faces]
edges = [(c_off+i, c_off+i+1) for i in range(len(curve_pts)-1)]
```

## 怎么恢复

跑一次同步即可，实测同步后内外逐点偏差 0.0

机制与通用判据见 [[K-0066]]；本条只保留本项目的触发条件与症状。。若同步后仍无变化，检查是否命中了"同名修改器参数残留"（见相关坑）。
