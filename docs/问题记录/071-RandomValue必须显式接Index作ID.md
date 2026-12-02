---
id: docs.issue-071
title: "RandomValue 不接 Index 作 ID 会退化 —— 多路随机还必须各给独立偏移"
summary: "FunctionNodeRandomValue 不显式接 Index 作 ID 时,随机值退化为同值或与坐标相关;同一粒子要取多路独立随机(u/v/w),必须 Index+各自整数偏移作 ID、共用外部种子,否则三路随机完全相关,分布塌成对角线。"
type: explanation
kind: note
status: active
owner: "@simiely"
topics: [blender, geometry-nodes]
source_type: doc
source: "docs/问题记录/071-RandomValue必须显式接Index作ID.md"
last_reviewed: 2026-12-02
related: [docs.issue-065:see-also]
---

# 问题：RandomValue 不接 Index 作 ID 会退化 —— 多路随机还必须各给独立偏移

**TL;DR**:每个 `FunctionNodeRandomValue` 都要 `L.new(Index, r.inputs["ID"])`;一个点要抽多路独立随机时,ID 用 `Index+偏移`(各路偏移不同,如 0/17/41),Seed 共用外部参数 —— 否则多路随机完全相关,粒子分布塌缩。

- 问题:粒子系统给每点生成 u/v/w 三路随机参数(沿程/横向/厚度),三路 RandomValue 若同 ID 同 Seed,抽出的三个数完全相关,粒子全落在参数空间对角线上,体积撒点白做
- 根因:#065 已踩过前半 —— 随机源不绑定具体点(Index)就退化;本次补后半:**多路随机共用 (ID, Seed) 时,各路输出是同一个数**,因为随机序列由 (ID, Seed) 唯一确定
- 解决:

```python
for r, off in ((R_u, 0), (R_v, 17), (R_w, 41)):
    add = mathn("SeedAdd_"+r.name, 'ADD')   # ID = Index + off
    L.new(IDX.outputs["Index"], add.inputs[0]); add.inputs[1].default_value = off
    L.new(add.outputs[0], r.inputs["ID"])
    L.new(IN.outputs["随机种子"], r.inputs["Seed"])   # Seed 共用,统一由外部控制
```

- 预防:
  - 新建 RandomValue **先接 ID(Index)再用**;多路随机偏移量取互质的大间隔(如 17/41),别用 0/1/2
  - 对外只暴露一个 `随机种子` 参数,内部偏移固定 —— 用户改种子,整套随机一起换,便于复现与对比
  - 验证随机独立性:取两路输出画散点/算相关,肉眼一张图就能看出塌缩

机制与通用判据见 [[K-0065]]；本条只保留本项目的触发条件与症状。
