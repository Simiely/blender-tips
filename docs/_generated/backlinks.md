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
| `docs.geometry-node-bubble-emitter` | [几何节点流体粒子云（大云循环平移 + 固定网格裁剪 + 边界噪波 + 曲线流动）](../几何节点流体粒子云.md) | see-also | `docs/几何节点流体粒子云.md` |
| `docs.geometry-node-jet-cloud` | [关联复制（Alt+D）导致同步互相污染](../pitfalls/alt-d-shared-mesh-sync.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/alt-d-shared-mesh-sync.md` |
| `docs.geometry-node-jet-cloud` | [桥内用 to_mesh 计时测不出几何节点真实耗时](../pitfalls/bridge-gn-timing-unreliable.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/bridge-gn-timing-unreliable.md` |
| `docs.geometry-node-jet-cloud` | [Curve 数据块没有 update() 方法](../pitfalls/curve-data-no-update.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/curve-data-no-update.md` |
| `docs.geometry-node-jet-cloud` | [撒点云中心硬编码导致复制移动后与裁剪窗口错位](../pitfalls/gn-center-hardcoded-copy-move.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/gn-center-hardcoded-copy-move.md` |
| `docs.geometry-node-jet-cloud` | [Blender 5.3 噪声纹理输出 socket 叫 Factor 不是 Fac](../pitfalls/gn-noise-socket-factor.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/gn-noise-socket-factor.md` |
| `docs.geometry-node-jet-cloud` | [自包含几何节点系统改外部对象后粒子不更新](../pitfalls/gn-selfcontain-sync.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/gn-selfcontain-sync.md` |
| `docs.geometry-node-jet-cloud` | [同名节点修改器重建后参数读到旧值](../pitfalls/node-modifier-name-residue.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/node-modifier-name-residue.md` |
| `docs.geometry-node-jet-cloud` | [点云与 Alembic 烘焙无法加速几何节点动画](../pitfalls/static-bake-loses-animation.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/static-bake-loses-animation.md` |
| `docs.issue-019` | [Sample Index 采 Position 输出全是同一垃圾值 —— 必须设 data_type 为 FLOAT_VECTOR](../问题记录/066-Sample-Index-采Position必须设data_type为FLOAT_VECTOR.md) | see-also | `docs/问题记录/066-Sample-Index-采Position必须设data_type为FLOAT_VECTOR.md` |
| `docs.issue-019` | [桥内改 GN 修改器参数后同请求验证读到未刷新状态 —— 顶点数纹丝不动,误判参数是死代码](../问题记录/068-桥内改GN修改器参数后同请求验证读到未刷新状态.md) | see-also | `docs/问题记录/068-桥内改GN修改器参数后同请求验证读到未刷新状态.md` |
| `docs.issue-047` | [实例 matrix 采样假象 —— ico 顶点数整除导致范围塌缩,验证必须 Realize](../问题记录/067-实例matrix采样假象-ico顶点整除导致范围塌缩.md) | see-also | `docs/问题记录/067-实例matrix采样假象-ico顶点整除导致范围塌缩.md` |
| `docs.issue-049` | [Blender 5.3 GN 节点 API 探测三坑 —— Mesh Cube 的 Size 是向量 / Proximity 输入名变了 / VectorMath 无 LERP 且 Mix 有多套同名 socket](../问题记录/069-Blender-5.3-GN节点API探测三坑.md) | see-also | `docs/问题记录/069-Blender-5.3-GN节点API探测三坑.md` |
| `docs.issue-051` | [桥内验证大 GN 系统 Blender 直接崩溃(ACCESS_VIOLATION) —— 禁迭代 object_instances、禁 realize 巨量实例,核验降维到点云级](../问题记录/072-桥内验证大GN系统Blender直接崩溃.md) | see-also | `docs/问题记录/072-桥内验证大GN系统Blender直接崩溃.md` |
| `docs.issue-058` | [桥内验证大 GN 系统 Blender 直接崩溃(ACCESS_VIOLATION) —— 禁迭代 object_instances、禁 realize 巨量实例,核验降维到点云级](../问题记录/072-桥内验证大GN系统Blender直接崩溃.md) | see-also | `docs/问题记录/072-桥内验证大GN系统Blender直接崩溃.md` |
| `docs.issue-061` | [平面挡灯光却不挡粒子 —— Ray Visibility 按光线类型独立开关,camera 关了照样投影](../问题记录/070-Ray-Visibility-camera关掉挡光不挡粒子.md) | see-also | `docs/问题记录/070-Ray-Visibility-camera关掉挡光不挡粒子.md` |
| `docs.issue-065` | [Sample Index 采 Position 输出全是同一垃圾值 —— 必须设 data_type 为 FLOAT_VECTOR](../问题记录/066-Sample-Index-采Position必须设data_type为FLOAT_VECTOR.md) | see-also | `docs/问题记录/066-Sample-Index-采Position必须设data_type为FLOAT_VECTOR.md` |
| `docs.issue-065` | [RandomValue 不接 Index 作 ID 会退化 —— 多路随机还必须各给独立偏移](../问题记录/071-RandomValue必须显式接Index作ID.md) | see-also | `docs/问题记录/071-RandomValue必须显式接Index作ID.md` |
| `docs.issue-066` | [实例 matrix 采样假象 —— ico 顶点数整除导致范围塌缩,验证必须 Realize](../问题记录/067-实例matrix采样假象-ico顶点整除导致范围塌缩.md) | see-also | `docs/问题记录/067-实例matrix采样假象-ico顶点整除导致范围塌缩.md` |
| `docs.issue-067` | [桥内验证大 GN 系统 Blender 直接崩溃(ACCESS_VIOLATION) —— 禁迭代 object_instances、禁 realize 巨量实例,核验降维到点云级](../问题记录/072-桥内验证大GN系统Blender直接崩溃.md) | see-also | `docs/问题记录/072-桥内验证大GN系统Blender直接崩溃.md` |
| `docs.ji-qiao-su-cha` | [灯光链接排除某个物件：receiver 不是 blocker](../灯光链接排除地面.md) | see-also | `docs/灯光链接排除地面.md` |
| `docs.ji-qiao-su-cha` | [渐变扫过材质 · UV 方向角](../渐变扫过材质-UV方向角.md) | see-also | `docs/渐变扫过材质-UV方向角.md` |
| `docs.ji-qiao-su-cha` | [贴面细节光：小面光 + 渐变画高光](../贴面细节光.md) | see-also | `docs/贴面细节光.md` |
| `docs.kong-wu-ti-shou-lian-qing-li` | [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/chinese-name-match.md` |
| `docs.pitfalls.bridge-gn-timing-unreliable` | [点云与 Alembic 烘焙无法加速几何节点动画](../pitfalls/static-bake-loses-animation.md) | see-also | `docs/pitfalls/static-bake-loses-animation.md` |
| `docs.pitfalls.gn-selfcontain-sync` | [关联复制（Alt+D）导致同步互相污染](../pitfalls/alt-d-shared-mesh-sync.md) | see-also | `docs/pitfalls/alt-d-shared-mesh-sync.md` |
| `docs.pitfalls.gn-selfcontain-sync` | [撒点云中心硬编码导致复制移动后与裁剪窗口错位](../pitfalls/gn-center-hardcoded-copy-move.md) | see-also | `docs/pitfalls/gn-center-hardcoded-copy-move.md` |
| `docs.pitfalls.node-modifier-name-residue` | [桥内用 to_mesh 计时测不出几何节点真实耗时](../pitfalls/bridge-gn-timing-unreliable.md) | see-also | `docs/pitfalls/bridge-gn-timing-unreliable.md` |
| `docs.pitfalls.node-modifier-name-residue` | [撒点云中心硬编码导致复制移动后与裁剪窗口错位](../pitfalls/gn-center-hardcoded-copy-move.md) | see-also | `docs/pitfalls/gn-center-hardcoded-copy-move.md` |
| `docs.qu-dong-can-shu-hua-cai-zhi-wei-hu` | [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md) | applies-to（反向：has-pitfall；来自 applies_to 字段） | `docs/pitfalls/cache-stale.md` |
