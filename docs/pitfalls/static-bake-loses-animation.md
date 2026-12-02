---
id: docs.pitfalls.static-bake-loses-animation
title: 点云与 Alembic 烘焙无法加速几何节点动画
summary: 几何节点输出的点云 Cycles 不渲染、Alembic 导出为空、转 PointCloud 对象会丢动画；想靠烘焙让动画变快这条路在 Blender 5.3 走不通。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: high
silence: silent
scope: general
symptom: 试图把几何节点粒子烘焙成点云或导出 abc 以提升播放性能，结果要么看不见、要么文件 0 MB、要么动画消失。
symptoms:
  - Mesh to Points 输出在 Cycles 里完全不可见，半径放大也没用
  - alembic_export 报 Bounding box is null，文件 0 MB
  - object.convert(target='POINTCLOUD') 之后动画没了
  - Bake 节点无法用 Python 创建可用的 bake item
cause: Cycles 的原生点云渲染只认 PointCloud 对象（bpy.data.pointclouds），不认几何节点输出的点云几何；而 PointCloud 对象只能靠 convert（应用修改器、丢动画）或 Alembic 导入获得，Alembic 又导不出 GN 的点云几何，形成闭环。
detect: 直接测三件事——点云渲染是否可见、abc 是否 0 MB、convert 后修改器是否消失。
avoid: 不要用点云/abc 路线加速动画；改用降 Voxel Size、降密度、或降低实例复杂度；静态定稿才考虑快照烘焙。
recover: 放弃烘焙方案，回到参数层面优化；若已烘焙则从备份恢复。
triggers:
  - "when_calling: 想烘焙几何节点粒子动画"
  - "when_calling: 导出点云 Alembic"
  - "when_calling: 用 convert 转 PointCloud"
applies_to: [docs.geometry-node-jet-cloud]
legacy_ref: 坑库#180
source_type: doc
source: docs/几何节点流体粒子云.md
last_reviewed: 2026-12-02
review_days: 90
confidence: high
related: [docs.pitfalls.bridge-gn-timing-unreliable:see-also]
---

# 点云与 Alembic 烘焙无法加速几何节点动画

## 三条路线全部实测证伪

| 路线 | 操作 | 结果 |
|---|---|---|
| GN 点云 + Cycles | `Mesh to Points` → 组输出 | **完全不可见**；半径设 0.02 仍无 |
| Alembic 导出点云 | `alembic_export(export_particles=True)` | `WARNING Bounding box is null!`，abc **0 MB** |
| 转 PointCloud 对象 | `object.convert(target='POINTCLOUD')` | 命令存在，但**应用修改器 → 动画丢失** |

渲染对照实验：原版 640×480/16spp 用 11.7 s 渲出金色粒子云；点云版 2.2 s 渲完但粒子全无（只渲染出中央球）。

## 根因链

1. Cycles 自 3.1 起支持**点云对象**原生渲染（每点按球体求交，内存随点数线性）——但对象类型必须是 `PointCloud`
2. 几何节点输出的点是"几何里的点云"，不是 `PointCloud` 对象，Cycles 不认
3. `bpy.data.pointclouds` 只能通过 `convert` 或 Alembic 导入产生
4. `convert` 会应用修改器 → 只剩当前帧
5. Alembic 导出该 GN 点云时认为没有可导出几何 → 0 MB

**这是个闭环，动画场景无解。**

## Bake 节点也不通

```python
b = N.new("GeometryNodeBake")
print([(s.name, s.bl_idname) for s in b.inputs])   # [('', 'NodeSocketVirtual')]
print(len(b.bake_items))                            # 0
print(hasattr(b, "bake_mode"))                      # False
```

`bake_mode` / `bake_target` / `bake_id` 均不在节点 RNA 上；官方文档说明必须**手动把 socket 拖到节点上**或通过 Bake Items 面板添加条目。程序化配置不可行，只能 UI 操作。

## 真正可用的替代

1. **降 `Voxel Size`**：0.04 → 0.05，Mesh to Volume 体素数降 3.7 倍，画面差异很小 —— 优先做这个
2. **降密度**：点数线性决定所有计算量
3. **降实例复杂度**：ico subdiv 已是最低（0 = 12 顶点），无空间
4. **静态定稿**才用 `Realize + 应用修改器` 快照（会丢动画，只适合静帧/海报）

## 相关官方信息

- Cycles 点云渲染提交：`projects.blender.org/blender/blender/commit/35b1e9f`
- Blender 5.3 新增 PointCloud 对象导出支持（但仍是对象类型，不是 GN 几何）

机制与通用判据见 [[K-0071]]；本条只保留本项目的触发条件与症状。
