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

## 未解决（11）

| 严重度 | 坑 | 症状 | scope | 曝光/采纳/事故 | status |
|---|---|---|---|---|---|
| critical | [文件级 operator 会卸载当前会话](../pitfalls/bridge-file-operator.md) | 桥超时后 Blender 无响应，未存盘改动全部丢失。（+3 别名） | `general` | 0/0/0 | active |
| high | [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md) | 改动后在同一次请求里立刻读取，拿到的还是旧值。（+4 别名） | `general` | 0/0/0 | active |
| high | [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md) | 按名字筛对象漏掉目标，或误报“那个对象已不存在”。（+2 别名） | `general` | 0/0/0 | active |
| high | [撒点云中心硬编码导致复制移动后与裁剪窗口错位](../pitfalls/gn-center-hardcoded-copy-move.md) | 复制粒子模块并移动后，粒子云没有跟着裁剪网格走；或改小裁剪网格后，粒子云的可见区域与网格对不齐。（+3 别名） | `general` | 0/0/0 | active |
| high | [自包含几何节点系统改外部对象后粒子不更新](../pitfalls/gn-selfcontain-sync.md) | 编辑裁剪网格的形状或曲线的控制点，粒子的分布/流动完全没有变化。（+3 别名） | `general` | 0/0/0 | active |
| high | [同名节点修改器重建后参数读到旧值](../pitfalls/node-modifier-name-residue.md) | 重建几何节点修改器后，某些参数值不对，画面明显异常（如云体积被压小、撒点数量骤降），但参数面板和 Python 读到的都是"正确值"。（+4 别名） | `general` | 0/0/0 | active |
| high | [点云与 Alembic 烘焙无法加速几何节点动画](../pitfalls/static-bake-loses-animation.md) | 试图把几何节点粒子烘焙成点云或导出 abc 以提升播放性能，结果要么看不见、要么文件 0 MB、要么动画消失。（+4 别名） | `general` | 0/0/0 | active |
| medium | [关联复制（Alt+D）导致同步互相污染](../pitfalls/alt-d-shared-mesh-sync.md) | 同步其中一套模块后，另一套的外观也被改掉了。（+3 别名） | `general` | 0/0/0 | active |
| medium | [桥内用 to_mesh 计时测不出几何节点真实耗时](../pitfalls/bridge-gn-timing-unreliable.md) | 给几何节点求值计时，无论点数多少都显示 0.0–0.1 ms，与视口实际卡顿严重不符。（+3 别名） | `general` | 0/0/0 | active |
| medium | [Blender 5.3 噪声纹理输出 socket 叫 Factor 不是 Fac](../pitfalls/gn-noise-socket-factor.md) | 连接噪声纹理时报 KeyError: 'bpy_prop_collection[key]: key "Fac" not found'。（+3 别名） | `general` | 0/0/0 | active |
| low | [Curve 数据块没有 update() 方法](../pitfalls/curve-data-no-update.md) | 改完曲线控制点后调用 curve.data.update() 抛 AttributeError: 'Curve' object has no attribute 'update'。（+3 别名） | `general` | 0/0/0 | active |

## 已解决（0）

（无）

## 按适用范围

### `docs.3dsmax-dao-ru-chang-jing-qing-li-yu-zhou-xin-xiu-fu`

- [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md)（high）

### `docs.architecture`

- [文件级 operator 会卸载当前会话](../pitfalls/bridge-file-operator.md)（critical）
- [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md)（high）

### `docs.geometry-node-jet-cloud`

- [撒点云中心硬编码导致复制移动后与裁剪窗口错位](../pitfalls/gn-center-hardcoded-copy-move.md)（high）
- [自包含几何节点系统改外部对象后粒子不更新](../pitfalls/gn-selfcontain-sync.md)（high）
- [同名节点修改器重建后参数读到旧值](../pitfalls/node-modifier-name-residue.md)（high）
- [点云与 Alembic 烘焙无法加速几何节点动画](../pitfalls/static-bake-loses-animation.md)（high）
- [关联复制（Alt+D）导致同步互相污染](../pitfalls/alt-d-shared-mesh-sync.md)（medium）
- [桥内用 to_mesh 计时测不出几何节点真实耗时](../pitfalls/bridge-gn-timing-unreliable.md)（medium）
- [Blender 5.3 噪声纹理输出 socket 叫 Factor 不是 Fac](../pitfalls/gn-noise-socket-factor.md)（medium）
- [Curve 数据块没有 update() 方法](../pitfalls/curve-data-no-update.md)（low）

### `docs.kong-wu-ti-shou-lian-qing-li`

- [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md)（high）

### `docs.qu-dong-can-shu-hua-cai-zhi-wei-hu`

- [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md)（high）


## 按 scope

### `general`（11）

- [文件级 operator 会卸载当前会话](../pitfalls/bridge-file-operator.md)（critical）
- [依赖图未重算（读到旧值）](../pitfalls/cache-stale.md)（high）
- [中文名子串匹配不可靠](../pitfalls/chinese-name-match.md)（high）
- [撒点云中心硬编码导致复制移动后与裁剪窗口错位](../pitfalls/gn-center-hardcoded-copy-move.md)（high）
- [自包含几何节点系统改外部对象后粒子不更新](../pitfalls/gn-selfcontain-sync.md)（high）
- [同名节点修改器重建后参数读到旧值](../pitfalls/node-modifier-name-residue.md)（high）
- [点云与 Alembic 烘焙无法加速几何节点动画](../pitfalls/static-bake-loses-animation.md)（high）
- [关联复制（Alt+D）导致同步互相污染](../pitfalls/alt-d-shared-mesh-sync.md)（medium）
- [桥内用 to_mesh 计时测不出几何节点真实耗时](../pitfalls/bridge-gn-timing-unreliable.md)（medium）
- [Blender 5.3 噪声纹理输出 socket 叫 Factor 不是 Fac](../pitfalls/gn-noise-socket-factor.md)（medium）
- [Curve 数据块没有 update() 方法](../pitfalls/curve-data-no-update.md)（low）
