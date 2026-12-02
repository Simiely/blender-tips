---
id: docs.issue-066
title: "Sample Index 采 Position 输出全是同一垃圾值 —— 必须设 data_type 为 FLOAT_VECTOR"
summary: "GeometryNodeSampleIndex 默认 data_type=FLOAT,采 Position(向量场)时被截断成垃圾标量,连线全对也白搭;建节点后必须先 s.data_type='FLOAT_VECTOR' 再连线。"
type: explanation
kind: note
status: active
owner: "@simiely"
topics: [blender, geometry-nodes]
source_type: doc
source: "docs/问题记录/066-Sample-Index-采Position必须设data_type为FLOAT_VECTOR.md"
last_reviewed: 2026-12-02
related: [docs.issue-019:see-also, docs.issue-065:see-also]
---

# 问题：Sample Index 采 Position 输出全是同一垃圾值 —— 必须设 data_type 为 FLOAT_VECTOR

**TL;DR**:`GeometryNodeSampleIndex` 默认 `data_type='FLOAT'`,用它采网格顶点 `Position`(向量场)时向量被截断,输出同一垃圾标量广播到三轴;修法是建节点后立刻 `node.data_type='FLOAT_VECTOR'`,再连线。

- 问题:几何节点粒子系统里用 4 个 Sample Index 按顶点索引采网格控制点位置做插值,索引公式(seg*2+slot)验证正确、Geometry 接 ObjectInfo(RELATIVE) 也确认读到了 24 顶点,但实例全部挤在一条对角线上(实测 realize 后三轴范围完全相同 `x≈y≈z∈[-2.76,-1.85]`),仿佛位置被设成同一个值
- 排查走了大弯路:先后怀疑索引配对、中心线插值、Simulation Zone 状态传递,反复重写插值链都没用;最后二分测试把 `Set Position` 直接接"顶点 0"的采样输出,粒子仍落在 (-2.3,-2.3,-2.3) 而不是顶点 0 的真实位置,才锁定是**采样节点本身输出错**
- 根因:Sample Index 节点有独立的 **Data Type** 输入(Blender 5.3 官方手册确认:"The data type to use for the retrieved values"),默认 `FLOAT`。把 Position 场接进 Value 时向量被隐式截断,输出不是"顶点 x 坐标"而是无意义标量,再广播回三轴
- 解决:建节点后先设类型再连线:

```python
s = N.new("GeometryNodeSampleIndex")
s.data_type = 'FLOAT_VECTOR'   # 采样 Position 必须先设这个
L.new(OI.outputs["Geometry"], s.inputs["Geometry"])
L.new(idx_sock, s.inputs["Index"])
L.new(pos_field, s.inputs["Value"])
```

- 预防:
  - 凡 Sample Index / Sample Nearest Surface 采非 FLOAT 属性(Position/Color/INT…),**建节点第一行就设 data_type**
  - 探查脚本先 dump 节点接口,不猜 socket 名:`print([e.identifier for e in n.bl_rna.properties['data_type'].enum_items])`
  - "连线全对但结果错"类问题,用**二分测试**把可疑输出直接接到最简消费端(单点 Set Position)验证,半天能省下来

机制与通用判据见 [[K-0065]]；本条只保留本项目的触发条件与症状。
