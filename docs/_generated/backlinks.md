---
id: docs.generated.backlinks
title: 反向链接
summary: 从 related 与 pitfall 的 applies_to 自动派生的反向链接；勿手改。
type: reference
kind: index
status: active
owner: "@platform"
source_type: doc
source: schema/taxonomy.json
last_reviewed: 2026-11-11
related: []
---

# 反向链接

> 生成文件，勿手改。方向性关系只存一侧，本页是派生结果；对称关系按规范边去重。
> `applies_to` 是 pitfall 的专用字段，可指向页面 id 或技能 name；技能没有页面可链，故只出现在目标列。

| 目标 id / 技能 | 来源 id | 关系 | 来源页面 |
|---|---|---|---|
| `docs.3dsmax-dao-ru-chang-jing-qing-li-yu-zhou-xin-xiu-fu` | [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/chinese-name-match.md` |
| `docs.architecture` | [文件级 operator 会卸载当前会话](../pitfalls/bridge-file-operator.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/bridge-file-operator.md` |
| `docs.architecture` | [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/cache-stale.md` |
| `docs.ji-qiao-su-cha` | [灯光链接排除某个物件：receiver 不是 blocker](../灯光链接排除地面.md) | see-also | `docs/灯光链接排除地面.md` |
| `docs.ji-qiao-su-cha` | [渐变扫过材质 · UV 方向角](../渐变扫过材质-UV方向角.md) | see-also | `docs/渐变扫过材质-UV方向角.md` |
| `docs.ji-qiao-su-cha` | [贴面细节光：小面光 + 渐变画高光](../贴面细节光.md) | see-also | `docs/贴面细节光.md` |
| `docs.kong-wu-ti-shou-lian-qing-li` | [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/chinese-name-match.md` |
| `docs.qu-dong-can-shu-hua-cai-zhi-wei-hu` | [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/cache-stale.md` |
