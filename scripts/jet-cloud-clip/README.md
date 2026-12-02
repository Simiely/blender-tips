# jet-cloud-clip

几何节点流体粒子云（大云循环平移 + 固定网格裁剪 + 边界噪波 + 曲线流动）的可复用脚本包。来源：桥工程实战，Blender 5.3，工程 `D:\work\261130\02project\261201_particle_fixed.blend`（黑洞喷流）。

**v2 自包含架构**：裁剪网格与曲线几何内嵌进粒子自身 mesh（`jet_role` 分区），节点组从 `Group Input.Geometry` 分离取用，**复制粒子对象即可独立工作**。

## 用途

把「一团会流动的粒子云被网格体裁剪出形状」做成参数化系统：

- 大体积撒点（云远大于裁剪网格，网格只是修剪窗口）
- 整块云沿贝塞尔曲线循环平移，窗口内密度恒定（无限滚动范式）
- 粒子到网格表面的 Proximity 距离决定缩放，太远缩到 0
- 边缘距离场加噪波扰动（强度/缩放可调），边界不规则且随云翻滚
- 低频噪波团块绑定撒点位置，流动看得见
- 自发光金橙粒子，15 项可调参数 + 4 项只读读数全在修改器面板

## 文件

| 文件 | 用途 |
|---|---|
| `bl.py` | 桥客户端：`python bl.py 脚本.py [端口]`，默认 9666 |
| `probe_state.py` | 只读：裁剪网格 bbox/中心、曲线、修改器参数、节点组状态、`jet_role` 内嵌分区 |
| `probe_gn_api.py` | 只读：Blender 5.3 GN 节点 socket/operation 清单（防 API 记忆坑） |
| `build_jet_cloud.py` | 一键重建：**内嵌几何 + 自包含节点组** + 层级 + 材质 + 15 参数 + 4 驱动器 |
| `jet_sync_tool.py` | Blender 插件：改完外部网格/曲线后一键同步进内嵌几何（按父级配对，支持多副本） |
| `verify_jet_cloud.py` | 独立核验：点云分布 / fade / 流动质心 / 网格静止 / **中心对齐 / 复制独立** |

## 使用顺序

```text
bl.py probe_state.py          # 摸清当前工程（改脚本顶部对象名按需适配）
bl.py probe_gn_api.py         # 确认本机 Blender 的节点接口
bl.py build_jet_cloud.py      # 重建整套系统（改内存，不存盘）
# 手动播放检查效果，满意后 Ctrl+S
bl.py verify_jet_cloud.py     # 另起请求独立核验
```

⚠️ 改 GN 修改器参数与验证几何必须**分两次请求**（见 `../问题记录/068`）。

⚠️ **重建时修改器会自动改名**（`粒子` → `粒子_2`）：Blender 按「对象+修改器名」缓存参数，同名重建会让新 socket 读到旧值。见 `../docs/pitfalls/node-modifier-name-residue.md`。

## 安装同步插件

把 `jet_sync_tool.py` 复制到 Blender 的 addons 目录并启用：

```text
<USER>/AppData/Roaming/Blender Foundation/Blender/5.3/scripts/addons/
```

或用 Python 启用：

```python
import addon_utils
addon_utils.enable("jet_sync_tool", default_set=True, persistent=True)
bpy.ops.wm.save_userpref()
```

启用后面板出现在：3D 视图 `N` → 标签页「喷流」→ 「喷流同步」；以及物体属性最下方。点「同步所有粒子」会遍历所有使用该节点组的粒子，按 `part.parent.children` 前缀配对各自的网格/曲线，同时刷 role=1 与 role=2。

## 推荐参数（实战收敛值）

| 参数 | 值 | 参数 | 值 |
|---|---:|---|---:|
| 粒子密度 | 1000 | ***流动跨度 | 0.5 |
| 粒子大小 | 0.01 | 边界噪波强度 | 3.0 |
| 大小最小/最大 | 0.0 / 0.53 | 边界噪波缩放 | 3.52 |
| 流动速度 | 1.0 | 范围缩放 | 1.0 |
| 裁剪距离 | 0.56 | 云尺寸 X/Y/Z | 9 / 5 / 5 |
| 淡出曲线 | 1.29 | 随机种子 | 64 |

只读读数（驱动器，勿手改）：`余量警戒（负=露边）`、`跨度上限（流动跨度勿超此值）`、`余量不足（1=危险）`、`粒子数量（约）`。

## 性能提示

4 套 × 170 节点 × 183 万点/帧会明显卡。优化优先级：

1. `Voxel Size` 0.04 → 0.05（Mesh to Volume 体素数降 3.7 倍，画面差异小）
2. 降密度（点数线性决定计算量）
3. 实例复杂度已到底（ico subdiv 0 = 12 顶点），无空间

**不要试图用点云/Alembic 烘焙加速动画**——三条路线全部证伪，见 `../docs/pitfalls/static-bake-loses-animation.md`。

方法论与坑：`../docs/几何节点流体粒子云.md`；Agent Skill：`../skills/blender-gn-jet-cloud-clip/SKILL.md`
