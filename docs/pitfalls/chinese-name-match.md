---
id: docs.pitfalls.chinese-name-match
title: 中文名子串匹配不可靠
summary: 中文对象名的子串匹配不可靠，endswith 会漏检；先打印名单再筛选。
type: how-to
kind: pitfall
status: active
owner: "@simiely"
severity: high
silence: silent
scope: general
symptom: 按名字筛对象漏掉目标，或误报“那个对象已不存在”。
symptoms:
  - 按名字筛对象漏掉目标
  - 误报对象已不存在
cause: 中文名的下划线位置不稳定，endswith("_光锥") 与 “射灯_光_锥” 不匹配。
detect: 先打印全部候选名与匹配结果；漏检数必须为 0。
avoid: 按名字圈对象前先打印名单给人确认；匹配放宽成包含匹配或正则可选组。
recover: 重新按打印出的真实名单筛选，再执行原操作。
triggers:
  - "when_writing: 用 endswith 或子串匹配中文对象名"
applies_to: [docs.kong-wu-ti-shou-lian-qing-li, docs.3dsmax-dao-ru-chang-jing-qing-li-yu-zhou-xin-xiu-fu]
legacy_ref: 坑库#150
source_type: doc
source: rules/坑库.md
last_reviewed: 2026-11-30
review_days: 90
confidence: high
related: []
---

# 中文名子串匹配不可靠

## 根因

`o.name.endswith("_光锥")` 与 `射灯_光_锥` 不匹配：它结尾是 `光_锥`，不是 `_光锥`。中文名的下划线位置极易踩坑。

## 判据

先打印全部候选名与匹配结果；漏检数必须为 0。

## 修复

- 按名字圈对象前，先把实际名单打印给用户确认。
- 匹配放宽成 `"锥" in o.name` 或使用正则可选组，不用裸 `endswith`。

## 症状原文

| 原条目 | 原文摘要 |
|---|---|
| #150 | 按名字筛对象时别用 endswith 拼中文名，会误报对象不存在 |

机制与通用判据见 [[K-0067]]；本条只保留本项目的触发条件与症状。
