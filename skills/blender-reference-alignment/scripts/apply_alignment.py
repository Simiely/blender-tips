"""Apply 80mm perspective alignment inside Blender. Run via the local bridge or Text Editor."""

import json
import math

import bpy
from bpy_extras.object_utils import world_to_camera_view

PARAMS = {
    "camera": "Cam_Front",
    "object": "CoreSphere",
    "res_x": 1280,
    "res_y": 720,
    "lens_mm": 80.0,
    "sensor_width_mm": 36.0,
    "target_radius_px": 145.0,
    "target_center_px": (640.0, 360.0),
    "object_z": -2.5209,
    "object_radius": None,
}

sc = bpy.context.scene
cam = bpy.data.objects[PARAMS["camera"]]
obj = bpy.data.objects[PARAMS["object"]]
sc.render.resolution_x = PARAMS["res_x"]
sc.render.resolution_y = PARAMS["res_y"]
sc.render.resolution_percentage = 100

cam.data.type = 'PERSP'
cam.data.lens = PARAMS["lens_mm"]
cam.data.sensor_width = PARAMS["sensor_width_mm"]
cam.data.sensor_fit = 'AUTO'
cam.data.shift_x = 0.0
cam.data.shift_y = 0.0
cam.rotation_euler = (0.0, 0.0, 0.0)

r = PARAMS["object_radius"]
if r is None:
    r = obj.dimensions.x * 0.5
f_px = PARAMS["lens_mm"] / PARAMS["sensor_width_mm"] * PARAMS["res_x"]
theta = math.atan(PARAMS["target_radius_px"] / f_px)
d = r / math.sin(theta)
cx, cy = PARAMS["target_center_px"]
x = (cx - PARAMS["res_x"] / 2.0) * d / f_px
y = -(cy - PARAMS["res_y"] / 2.0) * d / f_px

cam.location = (0.0, 0.0, PARAMS["object_z"] + d)
obj.location = (x, y, PARAMS["object_z"])
bpy.context.view_layer.update()

ndc = world_to_camera_view(sc, cam, obj.matrix_world.translation)
center_px = [round(ndc.x * PARAMS["res_x"], 3), round((1.0 - ndc.y) * PARAMS["res_y"], 3)]
check_r = f_px * math.tan(math.asin(r / d))
print(json.dumps({
    "f_px": round(f_px, 3),
    "distance": round(d, 6),
    "camera_z": round(cam.location.z, 6),
    "object_xyz": [round(v, 6) for v in obj.location],
    "center_px": center_px,
    "radius_px": round(check_r, 3),
}, ensure_ascii=False, indent=2))
