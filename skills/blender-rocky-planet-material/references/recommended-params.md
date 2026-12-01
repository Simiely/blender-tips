# 岩石星球材质：推荐参数与节点细节

## 本工程实测快照

- 目标：`CoreSphere`
- 材质：`MAT_Globe_Rock`
- 节点组：`NG_RockyPlanet`
- 控制器：`CTRL_Rock`（24 个属性，带 `01 `–`24 ` 前缀）
- 驱动：33 个（31 个节点组输入 + 2 个粗糙度 Math 输入；组内 19 个 float + 3 个 RGBA × 4 分量）

## 推荐值

见 `SKILL.md` 的“推荐参数”表。关键非默认项：

- `06 结构｜坑缘宽度倍率 = 0.01`：坑缘极窄，是用户最终效果的关键。
- `05 结构｜坑洞权重 = 10.0`：刻意过驱，让坑洞在高度中占主导。
- `10 地形｜细节层数 = 1.0`：远处观看与 63 观感差异很小，推荐 1 以省着色开销；近景再升到 8–12。
- `16 表面｜粗糙度上限 = 2.0`：超过常规 1，用于拉开高低处粗糙度。
- `23 表面｜粗糙度增益 = 0.35`、`24 表面｜粗糙度偏移 = 0.25`：Map Range 后再做 `×0.35 +0.25`，最终约 0.50–0.95。

## 节点组内部固定值

| 节点 | 类型/参数 | 值 |
|---|---|---|
| Coord3D | Texture Coordinate | Object |
| Scale3D | Mapping.Scale | 由 `pattern_scale` 驱动 |
| WarpNoise | Noise | FBM，Scale 4，Detail 5，Roughness 0.5 |
| CraterLarge | Voronoi | Distance to Edge，3D，Scale 由 `crater_large_scale` 驱动，Randomness 0.9 |
| CraterSmall | Voronoi | Distance to Edge，3D，Scale 由 `crater_small_scale` 驱动，Randomness 0.9 |
| CraterMin | Math | MINIMUM |
| CraterRimScale | Math | MULTIPLY（距离 × `crater_rim_scale`） |
| CraterRamp | ColorRamp | EASE；0.0 黑，0.018 白，0.07 灰，1.0 灰 |
| TerrainNoise | Noise | RIDGED_MULTIFRACTAL，Normalize 关闭；Scale/Detail/Roughness 由控制器驱动 |
| TerrainMap | Map Range | clamp，−0.4 → 1.2 归一化到 0 → 1 |
| CraterWeight | Math | MULTIPLY（坑洞 × `crater_weight`） |
| TerrainWeight | Math | MULTIPLY（地形 × `terrain_weight`） |
| HeightMix | Math | ADD |
| HeightMap | Map Range | clamp 0 → 1 |
| ColorLowMid | MixRGB | `color_dark` → `color_mid`，Factor = height×2 clamp |
| ColorMidHigh | MixRGB | 上一步 → `color_light`，Factor = (height−0.5)×2 clamp |
| RoughnessMap | Map Range | 由高度驱动，To Min/Max = 控制器 |
| RoughnessGain | Math | MULTIPLY，B = `23 表面｜粗糙度增益`（默认 0.35） |
| RoughnessOffset | Math | ADD，B = `24 表面｜粗糙度偏移`（默认 0.25） |
| MicroNoise | Noise | FBM，Detail 4，Roughness 0.7，Scale 由 `micro_scale` 驱动 |
| BumpCrater | Bump | Strength/Distance = 控制器；Height = CraterRamp |
| BumpTerrain | Bump | Normal 来自 BumpCrater；Height = TerrainMap |
| BumpMicro | Bump | Normal 来自 BumpTerrain；Height = MicroNoise |

## 为什么这样搭

1. **Object 坐标 + 3D 噪声**：UV 球极点不会收拢，纹理统计随纬度均匀。
2. **两个 Voronoi**：大坑和小坑各自成尺度，MINIMUM 合并，避免只有一种坑。
3. **噪声扭曲**：`WarpNoise → VectorMath.Scale → VectorMath.Add` 偏移 Voronoi 的 Vector，坑缘不再几何规整。
4. **Ridged Multifractal**：产生尖锐山脊/峡谷，补足坑洞之外的岩石地形。
5. **高度驱动颜色/粗糙度**：同一张高度图同时控制三个通道，避免“贴纸感”。
6. **三级 Bump 串联**：坑缘 0.5 / 中频 0.25 / 微观 0.15，分层保留浮雕；单节点堆到 0.5 以上容易着色崩坏。

## 性能

- `10 地形｜细节层数 = 1` 是本工程的推荐值：远处观看时与 63 的观感差异很小，着色开销低得多。
- 近景特写再升到 8–12；63 只用于极限测试，不建议作为默认。
- 如果只是中远景星球，Bump 足够，不需要开微置换/自适应细分。

## 复现检查

```bash
# 在 Blender 内运行
exec(open(r"<skill>/scripts/dump_params.py").read())
```

确认 24 个属性齐全、33 个驱动有效、Group 节点 3 个材质节点。然后改任一属性并 `update_tag()`，看组输入 / Math 输入是否同步。
