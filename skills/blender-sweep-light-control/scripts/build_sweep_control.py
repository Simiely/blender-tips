"""Build a two-light sweep controller in Blender. Run via the bridge or Text Editor.

Edit CONFIG for the target scene. Existing properties keep their current values;
only missing properties are created, so re-running is safe.
"""

import bpy
import math

# ================= 配置（换工程改这里） =================
CONFIG = {
    "ctrl": "扫光控制",
    "collection": "GLOBE_FX",
    "ctrl_loc": (2.2, 0.0, 4.8),
    "upper_empty": "上扫光_旋转",
    "lower_empty": "下扫光_旋转",
    "upper_light": "上扫光",
    "lower_light": "下扫光",
    # 新建时的默认值；已存在的属性不会被覆盖
    "defaults": {
        "01 起步帧": 10,
        "02 结束帧": 48,
        "03 变亮帧数": 8,
        "04 变暗帧数": 12,
        "05 上起始角": -60.0,
        "06 上结束角": 160.0,
        "07 下起始角": -60.0,
        "08 下结束角": -180.0,
        "09 上扫光亮度": 2000.0,
        "10 下扫光亮度": 2000.0,
    },
    "ranges": {
        "01 起步帧": (1, 10000, 1, 1),
        "02 结束帧": (1, 10000, 1, 1),
        "03 变亮帧数": (1, 1000, 1, 1),
        "04 变暗帧数": (1, 1000, 1, 1),
        "05 上起始角": (-3600.0, 3600.0, 0.1, 1),
        "06 上结束角": (-3600.0, 3600.0, 0.1, 1),
        "07 下起始角": (-3600.0, 3600.0, 0.1, 1),
        "08 下结束角": (-3600.0, 3600.0, 0.1, 1),
        "09 上扫光亮度": (0.0, 100000.0, 10.0, 1),
        "10 下扫光亮度": (0.0, 100000.0, 10.0, 1),
    },
}

ROT_EXPR = "radians(a0 + (a1 - a0) * min(max((frame - st) / max(en - st, 1), 0), 1))"
ENERGY_EXPR = ("peak * min(max((frame - st) / max(fi, 1), 0), 1)"
               " * min(max((en - frame) / max(fo, 1), 0), 1)")


def get_ctrl():
    name = CONFIG["ctrl"]
    ctrl = bpy.data.objects.get(name)
    if ctrl:
        return ctrl, False
    ctrl = bpy.data.objects.new(name, None)
    col = bpy.data.collections.get(CONFIG["collection"]) or bpy.context.scene.collection
    col.objects.link(ctrl)
    ctrl.location = CONFIG["ctrl_loc"]
    ctrl.empty_display_type = 'CIRCLE'
    ctrl.empty_display_size = 0.25
    return ctrl, True


def ensure_props(ctrl):
    for key, default in CONFIG["defaults"].items():
        if key not in ctrl:
            ctrl[key] = default
        lo, hi, step, _ = CONFIG["ranges"][key]
        ctrl.id_properties_ui(key).update(
            min=lo, max=hi, soft_min=lo, soft_max=hi,
            step=step, description="扫光控制参数",
        )


def add_var(driver, name, prop, ctrl):
    v = driver.variables.new()
    v.name = name
    v.type = 'SINGLE_PROP'
    v.targets[0].id_type = 'OBJECT'
    v.targets[0].id = ctrl
    v.targets[0].data_path = '["%s"]' % prop


def drive_rotation(obj, ctrl, start_prop, end_prop):
    try:
        obj.driver_remove("rotation_euler", 2)
    except Exception:
        pass
    fc = obj.driver_add("rotation_euler", 2)
    d = fc.driver
    d.type = 'SCRIPTED'
    for name, prop in (("st", "01 起步帧"), ("en", "02 结束帧"),
                       ("a0", start_prop), ("a1", end_prop)):
        add_var(d, name, prop, ctrl)
    d.expression = ROT_EXPR


def drive_energy(light, ctrl, peak_prop):
    data = light.data
    try:
        data.driver_remove("energy")
    except Exception:
        pass
    fc = data.driver_add("energy")
    d = fc.driver
    d.type = 'SCRIPTED'
    for name, prop in (("peak", peak_prop), ("st", "01 起步帧"),
                       ("en", "02 结束帧"), ("fi", "03 变亮帧数"),
                       ("fo", "04 变暗帧数")):
        add_var(d, name, prop, ctrl)
    d.expression = ENERGY_EXPR


ctrl, created = get_ctrl()
ensure_props(ctrl)
upper = bpy.data.objects[CONFIG["upper_empty"]]
lower = bpy.data.objects[CONFIG["lower_empty"]]
upper_light = bpy.data.objects[CONFIG["upper_light"]]
lower_light = bpy.data.objects[CONFIG["lower_light"]]
for o in (upper, lower):
    o.rotation_mode = 'XYZ'

drive_rotation(upper, ctrl, "05 上起始角", "06 上结束角")
drive_rotation(lower, ctrl, "07 下起始角", "08 下结束角")
drive_energy(upper_light, ctrl, "09 上扫光亮度")
drive_energy(lower_light, ctrl, "10 下扫光亮度")

ctrl.update_tag()
bpy.context.view_layer.objects.active = ctrl
bpy.context.view_layer.update()

print("CTRL", ctrl.name, "created", created, "props", list(ctrl.keys()))
for name in (CONFIG["upper_empty"], CONFIG["lower_empty"]):
    o = bpy.data.objects[name]
    print(name, "rotation driver", [(fc.driver.is_valid, fc.driver.expression) for fc in o.animation_data.drivers])
for name in (CONFIG["upper_light"], CONFIG["lower_light"]):
    d = bpy.data.objects[name].data
    print(name, "energy driver", [(fc.driver.is_valid, fc.driver.expression) for fc in d.animation_data.drivers if fc.data_path == "energy"])

sc = bpy.context.scene
st, en = int(ctrl["01 起步帧"]), int(ctrl["02 结束帧"])
fi, fo = int(ctrl["03 变亮帧数"]), int(ctrl["04 变暗帧数"])
for f in (st, st + fi, en - fo, en):
    sc.frame_set(f)
    print("frame", f, "upper_z", round(upper.rotation_euler.z, 4),
          "lower_z", round(lower.rotation_euler.z, 4),
          "upper_e", round(upper_light.data.energy, 1),
          "lower_e", round(lower_light.data.energy, 1))
