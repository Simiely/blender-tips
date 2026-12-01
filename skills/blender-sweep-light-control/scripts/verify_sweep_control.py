"""Read and verify an existing two-light sweep controller in Blender."""

import bpy

CTRL = "扫光控制"
UPPER_EMPTY = "上扫光_旋转"
LOWER_EMPTY = "下扫光_旋转"
UPPER_LIGHT = "上扫光"
LOWER_LIGHT = "下扫光"

sc = bpy.context.scene
ctrl = bpy.data.objects[CTRL]
current = sc.frame_current

print("=== PARAMS ===")
for key in ctrl.keys():
    print(key, "=", ctrl[key])

print("=== DRIVERS ===")
for name in (UPPER_EMPTY, LOWER_EMPTY):
    o = bpy.data.objects[name]
    drivers = o.animation_data.drivers if o.animation_data else []
    print(name, [(fc.data_path, fc.driver.is_valid) for fc in drivers])
for name in (UPPER_LIGHT, LOWER_LIGHT):
    d = bpy.data.objects[name].data
    drivers = d.animation_data.drivers if d.animation_data else []
    print(name, "data", [(fc.data_path, fc.driver.is_valid) for fc in drivers])

st = int(ctrl["01 起步帧"])
en = int(ctrl["02 结束帧"])
fi = int(ctrl["03 变亮帧数"])
fo = int(ctrl["04 变暗帧数"])
print("=== SAMPLES ===")
for f in (st, st + fi, en - fo, en):
    sc.frame_set(f)
    print(f,
          "upper_z", round(bpy.data.objects[UPPER_EMPTY].rotation_euler.z, 4),
          "lower_z", round(bpy.data.objects[LOWER_EMPTY].rotation_euler.z, 4),
          "upper_e", round(bpy.data.objects[UPPER_LIGHT].data.energy, 1),
          "lower_e", round(bpy.data.objects[LOWER_LIGHT].data.energy, 1))
sc.frame_set(current)
print("restored frame", sc.frame_current)
