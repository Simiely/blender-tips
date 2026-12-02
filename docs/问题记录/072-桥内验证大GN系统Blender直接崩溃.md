---
id: docs.issue-072
title: "桥内验证大 GN 系统 Blender 直接崩溃(ACCESS_VIOLATION) —— 禁迭代 object_instances、禁 realize 巨量实例,核验降维到点云级"
summary: "GN 大体积撒点系统(2200 万 realize 顶点级)在桥内验证时 Blender 崩溃:迭代 dg.object_instances 读实例向量属性撞上 GPencil 注释失效指针,栈在 AnnotationStrokePoint_co_get;realize 巨量实例+to_mesh 另超桥 120s。核验降维到 Points to Vertices 点云级(20 万点毫秒级),判据等价。"
type: explanation
kind: note
status: active
owner: "@simiely"
topics: [blender, geometry-nodes]
source_type: doc
source: "docs/问题记录/072-桥内验证大GN系统Blender直接崩溃.md"
last_reviewed: 2026-12-02
related: [docs.issue-051:see-also, docs.issue-058:see-also, docs.issue-067:see-also]
---

# 问题：桥内验证大 GN 系统 Blender 直接崩溃（ACCESS_VIOLATION）

**TL;DR**:GN 大体积撒点系统(撒点 ~20 万、ico 实例 realize 后 ~2200 万顶点)在桥内跑核验脚本,Blender 直接崩溃(EXCEPTION_ACCESS_VIOLATION)。两个崩溃/失败源:①迭代 `dg.object_instances` 读实例向量属性,撞上场景里 GPencil 注释(Annotation)的失效指针,栈顶 `AnnotationStrokePoint_co_get`;②realize 巨量实例 + `to_mesh` 单请求超桥 120s。核验**降维到点云级**:`SetP → Points to Vertices`(20 万点,毫秒级),判据等价。

- 问题:几何节点粒子云核验脚本(遍历 object_instances 求质心 + Realize 读分布)连续两次把 Blender 打崩,桥端 `ConnectionReset(10054)`;用户崩溃报告栈顶:
  ```text
  blender::AnnotationStrokePoint_co_get
  blender::RNA_property_float_get_array → mathutils_rna_vector_get_index
  blender::Vector_subscript → PyIter_Next(PyGen_yf)      ← 生成器迭代中
  blender::py_timer_execute → BLI_timer_execute          ← 桥用 bpy.app.timers 调度
  ```
- 根因:
  1. `dg.object_instances` 的实例集合**包含 GPencil 注释(Annotation)的实例**;大 GN 求值 + 巨量 to_mesh 的内存压力后,注释 stroke point 指针失效,生成器迭代中对这类实例读 `matrix_world` 等向量属性即读已释放内存 → 崩溃。崩溃发生在 `Vector_subscript`,而脚本在 `.copy()` **之前**还访问了 `is_instance`/`parent` —— 遍历本身就不安全,不是"先 copy 就能救"的
  2. `GeometryNodeRealizeInstances` + `to_mesh` 对 2200 万顶点单请求必超桥 120s(#051),且反复巨量分配释放加剧堆损坏
- 解决:核验降维 —— **不碰实例,只读点**:

```python
ptv = N.new("GeometryNodePointsToVertices")      # inputs: Points / Selection; outputs: Mesh
L.new(setp.outputs["Geometry"], ptv.inputs["Points"])
# 临时把 Group Output 切到 ptv.Mesh → 求值对象是 20 万顶点 mesh(毫秒级)
# 两帧各 to_mesh 一次:范围 / 网格附近占比 / 质心差分(整块平移=全局同位移,差分有效)
# 用完还原连线、删临时节点
```

  判据等价性:实例就长在点上,点云分布 ≡ 实例分布;质心位移在两帧间是同序同位移,差分消掉采样偏差。实测:点云 203302 点,网格附近占比 17.5%(与 realize 实例版 18% 互证),质心位移 −0.048/30 帧,全程无崩溃。
- 预防:
  - 桥内验证大 GN 系统**一律点云级**(Points to Vertices / 只读 Set Position 输出),不 realize 实例、不遍历 `dg.object_instances`
  - 场景里有 GPencil 注释/标注时尤其危险 —— 它们不可见也会进 instances
  - 判据设计第一步先算 realize 顶点量级:`点数 × 实例顶点数`,>100 万就换点云级方案
  - 附带坑:`Points to Vertices` 输入叫 `Points` 不是 `Geometry`,输出叫 `Mesh`(5.3 实测,又见 #069)

机制与通用判据见 [[K-0058]]；本条只保留本项目的触发条件与症状。
