---
id: docs.pitfalls.bridge-file-operator
title: 文件级 operator 会卸载当前会话
summary: 文件级 operator 会重置/卸载当前会话，绝不能通过桥执行。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: critical
silence: crash
scope: general
symptom: 桥超时后 Blender 无响应，未存盘改动全部丢失。
symptoms:
  - 桥超时后 Blender 卡死
  - 未存盘改动全部丢失
  - 内存长时间不变、CPU 不增长
cause: wm.read_factory_settings / read_homefile / open_mainfile 会重置或卸载当前文件。
detect: 桥返回 ERR 或 timeout，同时 tasklist 中 blender.exe 内存长时间不变；恢复后确认未存盘改动丢失。
avoid: 需要空场景做实验时另开独立后台进程，桥只跑读写当前 .blend 内存的脚本。
recover: 另开后台进程重做实验；从最近一次存盘恢复被卸载的会话。
triggers:
  - "when_calling: wm.read_factory_settings"
  - "when_calling: wm.read_homefile"
  - "when_calling: wm.open_mainfile"
applies_to: [docs.architecture]
legacy_ref: 坑库#143
source_type: doc
source: rules/坑库.md
last_reviewed: 2026-11-30
review_days: 90
confidence: high
related: []
---

# 文件级 operator 会卸载当前会话

## 根因

`read_factory_settings` / `read_homefile` / `open_mainfile` 会重置或卸载当前文件。在用户正在使用的会话里执行，等于把工作现场清空。

## 判据

桥返回 `ERR` / `timeout after 120s`，同时 `tasklist` 里 blender.exe 内存长时间不变 → 是模态框或主线程卡死，不是“在忙”。恢复后确认未存盘改动丢失。

## 修复

需要空场景做实验时，另开独立后台进程：

`blender.exe -b --factory-startup --python 实验.py`

桥只跑读写当前 `.blend` 内存的脚本。

## 症状原文

| 原条目 | 原文摘要 |
|---|---|
| #143 | 换文件级 operator 绝对不许通过桥送进用户正在用的会话 |

机制与通用判据见 [[K-0060]]；本条只保留本项目的触发条件与症状。
