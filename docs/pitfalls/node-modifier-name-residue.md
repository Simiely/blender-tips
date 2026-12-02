---
id: docs.pitfalls.node-modifier-name-residue
title: 同名节点修改器重建后参数读到旧值
summary: 删除旧 NODES 修改器与旧节点组后，用同名新建，新组 socket 会读到旧组同 identifier 的值；Python 写入无效，只有换修改器名才能避开。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: high
silence: silent
scope: general
symptom: 重建几何节点修改器后，某些参数值不对，画面明显异常（如云体积被压小、撒点数量骤降），但参数面板和 Python 读到的都是"正确值"。
symptoms:
  - 重建节点组后某个参数表现不对，但 property 读出来是对的
  - 新 socket 的值等于旧组同序号 socket 的值
  - 写入 property 后立即读是新值，重挂 node_group 后变回旧值
  - 视图刷新、换节点组名、改修改器名都无效
cause: Blender 按「对象 + 修改器名」缓存 NodesModifier 的参数字典（内部按 Socket_N 索引）。同名重建时新组复用旧字典，identifier 序号错位即串值。Python 层的 property 映射也走这套缓存，因此读写会呈现"假正确"。
detect: 重建后把某个几何尺寸类参数与契约值比对（如 CloudCube.Size 应为 (9,5,5)）；断开该 socket 链接后用固定值测，若固定值生效而链接值不生效，即命中。
avoid: 新建修改器时换一个名字（检测到旧名存在就加后缀）；不要依赖写入默认值来覆盖。
recover: 删除重建出来的修改器，用新名字重新挂载并重新配置参数；或在重建脚本里预置"重名自动加后缀"逻辑。
triggers:
  - "when_calling: 删除并重建 NODES 修改器"
  - "when_calling: 删除节点组后同名新建"
  - "when_calling: 一键重建脚本重复运行"
applies_to: [docs.geometry-node-jet-cloud]
legacy_ref: 坑库#173
source_type: doc
source: docs/几何节点流体粒子云.md
last_reviewed: 2026-12-02
review_days: 90
confidence: high
related: []
---

# 同名节点修改器重建后参数读到旧值

## 根因

Blender 的 NodesModifier 把修改器参数存在对象身上，键是 `Socket_N`（identifier 序号），并且**按「对象 + 修改器名」缓存**。当你

1. 删掉旧修改器
2. 删掉旧节点组
3. 建一个同名节点组
4. 建一个同名修改器

新组的 `Socket_13` 会复用旧组 `Socket_13` 的残留值。如果新旧组的 socket 顺序不同（旧组 11 个参数、新组 19 个参数），序号就错位——新组的"云尺寸X"读到了旧组的"范围缩放"。

实测数据：旧 `Socket_13` = 范围缩放 = 0.25，新 `Socket_13` = 云尺寸X（应为 9.0），结果 `CloudCube.Size` 变成 `(0.25, 5, 5)`，撒点从 20 万掉到 3294。

## 怎么发现

最迷惑的地方是**Python 读数是"对"的**：

```python
getattr(md.properties.inputs, "Socket_13").value = 9.0
print(getattr(md.properties.inputs, "Socket_13").value)   # → 9.0（假象）
```

但几何求值用的是缓存里的 0.25。重挂一次 `node_group` 后，读数立刻变回 0.25——这才是真相。

定位手法：

```python
for l in list(cube.inputs["Size"].links): L.remove(l)
cube.inputs["Size"].default_value = (9,5,5)   # 断开链接用固定值
# 固定值生效、链接值不生效 → 参数串值确认
```

## 怎么避免

重建时**换一个修改器名**：

```python
_old = {m.name for m in part.modifiers if m.type == 'NODES'}   # 删除前记录
...
mod_name = "粒子"
if mod_name in _old:
    i = 2
    while ("粒子_%d" % i) in _old:
        i += 1
    mod_name = "粒子_%d" % i
mod = part.modifiers.new(mod_name, 'NODES')
mod.node_group = ng
```

实测：改名 `JetSimNew` 后立即正常（Cube 9.0 / 20 万点）；改回 `粒子` 立刻退回 0.25。

## 试过但无效的做法

- 强制写入所有 socket 默认值
- 先删修改器再删节点组（或反过来）
- 删除后 `bpy.context.view_layer.update()`
- 换节点组名字
- 先建同名再改名
- 删除驱动器
- 改 `Voxel Size` / `Resolution Mode` / `CloudCube.Size` 的 default

机制与通用判据见 [[K-0054]]；本条只保留本项目的触发条件与症状。
