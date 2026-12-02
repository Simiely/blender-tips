---
id: docs.issue-067
title: "实例 matrix 采样假象 —— ico 顶点数整除导致范围塌缩,验证必须 Realize"
summary: "用 dg.object_instances 读实例位置验证 GN 分布,采样步长是 ico 球顶点数(12)整数倍时只采到每个实例同一相对顶点,x/y/z 范围完全相同;结论必须 Realize Instances 后读真实 mesh。"
type: explanation
kind: note
status: active
owner: "@simiely"
topics: [blender, geometry-nodes]
source_type: doc
source: "docs/问题记录/067-实例matrix采样假象-ico顶点整除导致范围塌缩.md"
last_reviewed: 2026-12-02
related: [docs.issue-047:see-also, docs.issue-066:see-also]
---

# 问题：实例 matrix 采样假象 —— ico 顶点数整除导致范围塌缩，验证必须 Realize

**TL;DR**:验证 GN 实例分布时,对 `dg.object_instances` 做等步长采样,若步长恰为实例几何顶点数(ico 球=12)的整数倍,采到的永远是每个实例的同一个相对顶点 —— 三轴范围完全相同、scale 全 0 等假象;**结论必须以 Realize Instances 后的真实 mesh 为准**。

- 问题:粒子云体积验证里,instance matrix 读出 `x[-2.76,-1.85] y[-2.76,-1.85] z[-2.76,-1.85]`(三轴区间完全一致),据此误判"粒子全挤在对角线";同参数下 Realize 后读真实顶点是 `x[-5.45,3.6] y[-1.88,3.13] z[-8.85,-3.85]` 的正常大云
- 根因:realize 前实例几何 = N 个 ico 球 × 12 顶点;`step = 总顶点数//2000` 算出的步长恰为 12 的倍数,`range(0, N, step)` 每步落进"下一个球体的同一个局部顶点",全局坐标 = 实例原点 + 同一局部偏移,三轴区间自然重合;另:`random.sample` 修掉一步长问题后仍复现,证明凡**有结构性周期的采样**都会中招
- 解决:

```python
# 临时在 GN 输出前插 Realize,读真实 mesh,验完还原连线
real = N.new("GeometryNodeRealizeInstances")
# ...接 Output 前;ev.to_mesh() 后读 me.vertices / me.attributes
```

- 预防:
  - GN 输出的**位置/属性分布验证一律 Realize 后读 mesh**,不走 object_instances
  - 若必须走 instances:迭代内立即 `m = inst.matrix_world.copy()`(否则 `StructRNA removed`,见 #047),且采样前检查步长与实例顶点数是否互质
  - "三轴范围完全相同"或"scale 恒 0"是本假象的指纹,见到先怀疑采样,别急着改节点
