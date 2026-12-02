---
id: docs.issue-069
title: "Blender 5.3 GN 节点 API 探测三坑 —— Mesh Cube 的 Size 是向量 / Proximity 输入名变了 / VectorMath 无 LERP 且 Mix 有多套同名 socket"
summary: "5.3 建节点照旧名连线连报 KeyError:Mesh Cube 只有 Size 向量输入;Proximity 输入叫 Geometry/Sample Position 且 target_element 是 RNA 属性;VectorMath 无 LERP,ShaderNodeMix 的 inputs['A'] 可能拿到 float 版。"
type: explanation
kind: note
status: active
owner: "@simiely"
topics: [blender, geometry-nodes]
source_type: doc
source: "docs/问题记录/069-Blender-5.3-GN节点API探测三坑.md"
last_reviewed: 2026-12-02
related: [docs.issue-049:see-also]
---

# 问题：Blender 5.3 GN 节点 API 探测三坑

**TL;DR**:5.3 里凭记忆写 GN 建节点代码必踩 KeyError/TypeError;每类节点先 `probe` 一遍 inputs/outputs/RNA 属性再连线。

- 坑 1:**Mesh Cube** 没有 `Size X/Y/Z`,只有单个 `Size` 向量输入 + `Vertices X/Y/Z`;按旧记忆写 `inputs["Size X"]` 直接 KeyError
- 坑 2:**Geometry Proximity** 的输入叫 `Geometry` / `Sample Position`(不是 Target / Source Position),输出 `Position/Distance/Is Valid`;且"目标元素类型"不是输入 socket,是 RNA 属性 `prox.target_element = 'FACES'`
- 坑 3:**ShaderNodeVectorMath 没有 LERP** 操作(枚举里只有 ADD/SUBTRACT/SCALE…);要插值用 `a+(b-a)*t` 三节点手搭。**ShaderNodeMix 有多套同名 socket**(FLOAT/VECTOR/COLOR 各一套 A/B/Factor),`inputs["A"]` 拿到的可能是 float 版,把 Vector 连进去静默丢分量 —— 有一版粒子全挤对角线就是它
- 解决:统一走探测先行:

```python
n = ng.nodes.new("GeometryNodeMeshCube")
print([(s.name, s.bl_idname) for s in n.inputs])          # socket 名与类型
print([e.identifier for e in n.bl_rna.properties['mode'].enum_items])  # RNA 枚举
```

- 预防:
  - 5.x 每个版本 GN 节点接口都可能变,**先探测后连线**,不凭记忆写 socket 名
  - 判"节点支持某操作"用 `n.bl_rna.properties['operation'].enum_items`,别用 `hasattr`(见 #049 假阳性)
  - Mix 节点连 Vector 前先 `n.data_type='VECTOR'` 并核对 `inputs["A"].bl_idname`

机制与通用判据见 [[K-0057]]；本条只保留本项目的触发条件与症状。
