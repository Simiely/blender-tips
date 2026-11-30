---
id: docs.generated.pitfalls
title: 踩坑索引
summary: 从 kind=pitfall 页面自动生成的失败模式索引；勿手改。
type: reference
kind: index
status: active
owner: "@platform"
source_type: doc
source: schema/taxonomy.json
last_reviewed: 2026-11-11
related: []
---

# 踩坑索引

> 生成文件，勿手改。运行 `python tools/repo-kit/generate.py --root . --write` 重建。
> 每个坑的权威内容在它自己的页面；本页只做导航。

## 未解决（3）

| 严重度 | 坑 | 症状 | scope | 曝光/采纳/事故 | status |
|---|---|---|---|---|---|
| critical | [文件级 operator 会卸载当前会话](../pitfalls/bridge-file-operator.md) | 桥超时后 Blender 无响应，未存盘改动全部丢失。（+3 别名） | `general` | 0/0/0 | active |
| high | [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md) | 改动后在同一次请求里立刻读取，拿到的还是旧值。（+4 别名） | `general` | 0/0/0 | active |
| high | [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md) | 按名字筛对象漏掉目标，或误报“那个对象已不存在”。（+2 别名） | `general` | 0/0/0 | active |

## 已解决（0）

（无）

## 按适用范围

### `docs.3dsmax-dao-ru-chang-jing-qing-li-yu-zhou-xin-xiu-fu`

- [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md)（high）

### `docs.architecture`

- [文件级 operator 会卸载当前会话](../pitfalls/bridge-file-operator.md)（critical）
- [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md)（high）

### `docs.kong-wu-ti-shou-lian-qing-li`

- [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md)（high）

### `docs.qu-dong-can-shu-hua-cai-zhi-wei-hu`

- [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md)（high）


## 按 scope

### `general`（3）

- [文件级 operator 会卸载当前会话](../pitfalls/bridge-file-operator.md)（critical）
- [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md)（high）
- [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md)（high）
