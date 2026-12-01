"""Apply the recommended rocky-planet controller values. Run inside Blender or via the bridge."""

import bpy

RECOMMENDED = {
    "01 结构｜坑洞扭曲强度": 0.65,
    "02 结构｜整体图案尺度": 0.50,
    "03 结构｜大坑尺度": 100.0,
    "04 结构｜小坑尺度": 100.0,
    "05 结构｜坑洞权重": 10.0,
    "06 结构｜坑缘宽度倍率": 0.01,
    "07 地形｜地形权重": 2.65,
    "08 地形｜地形尺度": 9.28,
    "09 地形｜地形粗糙度": 1.80,
    "10 地形｜细节层数": 1.0,
    "11 地形｜微观颗粒尺度": 250.0,
    "12 颜色｜低处岩石色": [0.025, 0.020, 0.016, 1.0],
    "13 颜色｜中间岩石色": [0.180, 0.140, 0.105, 1.0],
    "14 颜色｜高处岩石色": [0.420, 0.340, 0.250, 1.0],
    "15 表面｜粗糙度下限": 0.72,
    "16 表面｜粗糙度上限": 2.00,
    "17 表面｜坑缘Bump强度": 0.50,
    "18 表面｜坑缘Bump距离": 0.04,
    "19 表面｜中频Bump强度": 0.25,
    "20 表面｜中频Bump距离": 0.02,
    "21 表面｜微观Bump强度": 0.15,
    "22 表面｜微观Bump距离": 0.006,
    "23 表面｜粗糙度增益": 0.35,
    "24 表面｜粗糙度偏移": 0.25,
}

ctrl = bpy.data.objects["CTRL_Rock"]
for key, value in RECOMMENDED.items():
    ctrl[key] = value
ctrl.update_tag()
bpy.context.view_layer.update()
print("APPLIED", len(RECOMMENDED), "params to", ctrl.name)
print("DETAIL", ctrl["10 地形｜细节层数"], "(far-view recommended; raise to 8-12 for close-ups)")
