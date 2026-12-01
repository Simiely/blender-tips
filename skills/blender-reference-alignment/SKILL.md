---
name: blender-reference-alignment
description: 在 Blender 中按参考图对齐物体尺寸与位置：用 80mm 透视相机、参考图铺满画面的像素坐标，解算相机距离与物体位移，并用角半径公式做像素级验证。当用户说「球体大了/小了」「按参考图调大小和位置」「用 80 的相机对齐」「复现这个构图」「像素级对位」时使用；含参考图径向测量、距离/位移公式、包围盒误判与 sensor_fit 坑。
agent_created: true
---

# Blender 参考图对齐

传输层（本地 socket 桥、客户端封装、120s 上限、Blender 5.x API 坑）见 **`blender-bridge-ops`** skill。本 skill 只讲“按参考图对齐尺寸与位置”。

## 适用场景

- 已有一张参考图，需要在 Blender 里把物体的大小、位置对齐到图中的某个特征（暗核、亮环峰值、外缘等）。
- 用户明确说“用 80 的相机，然后调位置和大小来对齐”。
- 需要可复现、可验证的对齐，而不是靠肉眼反复拖。

## 核心原则

1. **先锁相机，再动物体。** 相机用 80mm 透视镜头；先用像素目标解算相机到物体的距离，再用 x/y 位移对齐中心。
2. **以像素为唯一判据。** 参考图铺满渲染画面时，图上的像素就是渲染像素；所有目标写成 `R_px`、`Cx`、`Cy`。
3. **区分“要对齐的特征”。** 暗核、亮环峰值、亮环外缘是三个不同半径；先量径向亮度剖面，再选目标，不能默认是暗核。
4. **不要用包围盒角点当轮廓。** 透视下近侧角点会把尺寸算大；用角半径公式或相机正对圆环验证。

## 环境事实

- Blender 5.x，Python API；透视相机参数在 `camera.data`。
- 通过本地桥执行时，脚本必须是 UTF-8 无 BOM，不写 `if __name__ == "__main__"`，不调用文件级 operator。
- 参考图常用“图像纹理 → 平面”的方式放在相机前；平面必须精确铺满画面，像素才可直接换算。

## 标准流程

### 1. 固定输出规格

设置 `resolution_x=1280`、`resolution_y=720`、`resolution_percentage=100`、`fps=24`。像素目标只在 100% 下成立。

### 2. 设置 80mm 透视相机

- `camera.data.type = 'PERSP'`
- `camera.data.lens = 80.0`
- `camera.data.sensor_width = 36.0`
- `camera.data.sensor_fit = 'AUTO'`
- 相机在 `(0, 0, z_cam)`，旋转 `(0, 0, 0)`，`shift_x = shift_y = 0`，看向 −Z。

注意：`80mm` 是镜头焦距，不是 `ortho_scale=80`；透视相机下 `ortho_scale` 不参与成像。

### 3. 让参考图铺满画面

把参考图贴到平面上，平面垂直于相机视线，调整平面深度与尺寸，使四个角投影到画面四边。用 `world_to_camera_view` 检查四角，不要只看 `dimensions`。

### 4. 量参考图的目标像素

用 `scripts/measure_reference.py` 对参考图做径向亮度剖面：

```bash
python scripts/measure_reference.py <参考图.png> --center 1975,1140 --bins 20
```

输出：图像尺寸、中心、径向亮度表。根据表选目标：

- 暗核：从中心向外第一个明显脱离 0 的半径。
- 亮环峰值：径向亮度最大的半径。
- 亮环外缘：亮度回落到峰值的某个比例（如 10%）的半径。

本案例最终对齐的是**亮环主体/外缘约 145px**，不是暗核 80px。

### 5. 解算相机距离与物体位置

用 `scripts/solve_alignment.py`：

```bash
python scripts/solve_alignment.py --res 1280x720 --lens 80 --sensor 36 \
  --obj-radius 1.0 --target-radius-px 145 --target-center-px 640,360
```

公式（相机在 +Z 看向 −Z，物体在 `(x, y, z_obj)`）：

```
f_px = lens / sensor_width * res_x
theta = atan(R_px / f_px)
d = r / sin(theta)
z_cam = z_obj + d
x = (Cx - res_x / 2) * d / f_px
y = -(Cy - res_y / 2) * d / f_px
```

`d` 是相机到物体中心的轴向距离；`x/y` 用同一个 `f_px`（16:9、`sensor_fit='AUTO'` 横向适配时，纵向像素焦距与横向相同）。

### 6. 应用并验证

用 `scripts/apply_alignment.py` 把结果写进 Blender，或在桥脚本里内联同样公式。

验证三件事：

1. 轮廓半径：`R_px_check = f_px * tan(asin(r / d))`，与目标误差 ≤ 1px。
2. 中心：`world_to_camera_view(scene, camera, object.matrix_world.translation)` 换算成像素，与 `(Cx, Cy)` 误差 ≤ 1px。
3. 参考图四角仍铺满画面，分辨率百分比仍为 100。

## 硬约束与坑

- **别把 80mm 当正交尺寸。** `camera.data.type='PERSP'` 后 `ortho_scale` 完全不生效；改 `ortho_scale` 不会改变大小。
- **别用 `Object.dimensions` / `bound_box` 角点算透视轮廓。** 近侧角点会偏大；球体轮廓用 `f_px * tan(asin(r/d))`。
- **先定目标特征再算。** 同一张图暗核 80px、亮环峰值约 134px、外缘约 145–160px；选错特征会差近一倍。
- **`sensor_fit` 要确认。** 16:9 横向适配时 x/y 用同一个 `f_px`；竖屏或改过 `sensor_fit` 要分别算。
- **参考平面必须真的铺满。** 用四角投影验证；平面尺寸不等于画面覆盖。
- **物体有驱动时先锁关系。** 如果相机 `ortho_scale` 被物体半径驱动，改变半径不会改变屏幕大小；透视方案应把距离和半径分开控制。
- **改 z 会同时改大小。** 先解 `d` 定相机/物体深度，再用 x/y 调中心；不要一边改 z 一边改 x/y。
- **分辨率百分比不是 100 时，像素目标全部失效。**
- **参考图材质不要参与照明。** 用 Emission/无光材质或仅视图显示，避免照亮物体或挡住轮廓。

## 本案例（已实测）

- 1280×720，80mm，sensor 36mm → `f_px = 2844.44`
- 相机 `(0, 0, 17.1706)`，球体 `(0, 0, -2.5209)`，半径 1.0 → `d = 19.6915`
- 轮廓半径 `f_px * tan(asin(1/19.6915)) ≈ 144.6px`，中心 `(640, 360)`
- 参考图 4096×2304，暗核半径约 250px（换算 80px），亮环峰值约 430px（换算 134px），外缘约 145–160px
- 用户最终认可的尺寸是**亮环主体约 145px**，不是暗核 80px

## 资源

- `scripts/measure_reference.py`：纯 Python（PIL + NumPy）量参考图中心与径向亮度。
- `scripts/solve_alignment.py`：纯 Python 解算 `d / z_cam / x / y`。
- `scripts/apply_alignment.py`：在 Blender 内应用并回读验证（可经桥执行）。
- `references/worked-example.md`：本案例的完整参数与判断过程。
