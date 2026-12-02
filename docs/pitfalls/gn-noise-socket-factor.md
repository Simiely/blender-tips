---
id: docs.pitfalls.gn-noise-socket-factor
title: Blender 5.3 噪声纹理输出 socket 叫 Factor 不是 Fac
summary: 按 4.x 旧名 outputs["Fac"] 取噪声值会 KeyError；5.3 里输出名是 Factor。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: medium
silence: silent
scope: general
symptom: "连接噪声纹理时报 KeyError: 'bpy_prop_collection[key]: key \"Fac\" not found'。"
symptoms:
  - outputs["Fac"] 抛 KeyError
  - 从旧版本迁移的节点脚本失效
  - 噪声驱动的一切（边缘扰动、团块倍率）全断
cause: Blender 5.3 把 Noise Texture 的输出 socket 从 Fac 改名为 Factor，旧脚本按名取 socket 就找不到。
detect: 打印 [s.name for s in node.outputs] 确认实际名称。
avoid: 用兼容取值函数，不硬编码单一名字。
recover: 改成 factor = node.outputs["Factor"]；或是用兼容函数自动择一。
triggers:
  - "when_calling: 连接 Noise Texture 输出"
  - "when_calling: 迁移 4.x 节点脚本到 5.x"
applies_to: [docs.geometry-node-jet-cloud]
legacy_ref: 坑库#177
source_type: doc
source: docs/几何节点流体粒子云.md
last_reviewed: 2026-12-02
review_days: 90
confidence: high
related: []
---

# Blender 5.3 噪声纹理输出 socket 叫 Factor 不是 Fac

## 根因

Noise Texture 的输出 socket 在 5.3 里改名 `Fac` → `Factor`。按名索引的代码直接 `outputs["Fac"]` 会抛 KeyError，且报错位置常在后续连线处，容易误判。

## 怎么发现

```python
n = N.new("ShaderNodeTexNoise")
print([s.name for s in n.outputs])   # 5.3 → ['Factor', 'Color']
```

## 怎么避免

```python
def noise_factor(n):
    for key in ("Factor", "Fac"):
        if key in n.outputs:
            return n.outputs[key]
    raise KeyError("noise factor socket not found")
```

同一坑也适用于其他在 5.x 改名的 socket。**连线前先探测**（见 #069）。

## 影响面

本系统有两处噪声：`EdgeNoise`（边缘扰动）和 `CloudNoise`（团块倍率）。两处都断会导致边界变规整切面、粒子大小全一致——很像"节点没连上"，但根因是名字。

机制与通用判据见 [[K-0057]]；本条只保留本项目的触发条件与症状。
