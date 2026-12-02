---
id: docs.pitfalls.alt-d-shared-mesh-sync
title: 关联复制（Alt+D）导致同步互相污染
summary: Alt+D 复制出的对象共享 mesh 数据；对其中一份做几何同步会改动另一份，多套模块会互相干扰。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: medium
silence: silent
scope: general
symptom: 同步其中一套模块后，另一套的外观也被改掉了。
symptoms:
  - 改 A 套的网格并同步，B 套跟着变
  - 两套模块的粒子内嵌几何完全一致，即使外面网格不同
  - 删除一套时另一套的 mesh 变成空
cause: Alt+D（关联复制）只复制对象壳，mesh 数据共享同一 datablock；同步逻辑写的是 mesh 顶点，因此改动对共享者同时生效。
detect: 复制后立刻比较 `dup.data is orig.data`；True 即共享。
avoid: 复制整套模块用 Shift+D（`duplicate(linked=False)`），保证 mesh 独立；配套生成独立网格与曲线。
recover: 对已有共享副本执行 `dup.data = orig.data.copy()` 断开链接，再重新同步。
triggers:
  - "when_calling: 复制粒子模块"
  - "when_calling: 批量同步多套模块"
applies_to: [docs.geometry-node-jet-cloud]
legacy_ref: 坑库#176
source_type: doc
source: docs/几何节点流体粒子云.md
last_reviewed: 2026-12-02
review_days: 90
confidence: high
related: [docs.pitfalls.gn-selfcontain-sync:see-also]
---

# 关联复制（Alt+D）导致同步互相污染

## 根因

Blender 两种复制：

| 快捷键 | 底层 | 数据 |
|---|---|---|
| Shift+D | `duplicate(linked=False)` | 对象与 mesh **都独立** |
| Alt+D | `duplicate(linked=True)` | 对象独立、**mesh 共享** |

同步写的是 `part.data` 的顶点，共享 mesh 时等于同时改所有引用者。

实测：只选粒子对象 Alt+D 后，`dup.data == orig.data` 为 True；Shift+D 为 False。

## 怎么发现

```python
print("mesh shared:", dup.data is part.data)
print("parent:", dup.parent.name if dup.parent else None)
```

## 怎么避免

- 用 Shift+D，且**选中整套**（空对象 + 粒子 + 网格 + 曲线）一起复制，副本才有独立父级与 mesh
- 只复制粒子对象时，副本 parent 仍指向原模块，同步会配到原网格（另一种错配）
- 批量同步时按 `part.parent.children` 前缀配对，不要全局按名字找唯一匹配

## 怎么恢复

```python
dup.data = part.data.copy()   # 断开共享
# 然后重新同步这一套
```

机制与通用判据见 [[K-0053]]；本条只保留本项目的触发条件与症状。
