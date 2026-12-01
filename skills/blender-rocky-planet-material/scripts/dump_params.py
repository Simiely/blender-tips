"""Print current rocky-planet controller and node-group values for regression checks."""

import json

import bpy

ctrl = bpy.data.objects["CTRL_Rock"]
mat = bpy.data.materials["MAT_Globe_Rock"]
gn = mat.node_tree.nodes["RockyPlanetParams"]
ng = gn.node_tree

values = {}
for key in ctrl.keys():
    v = ctrl[key]
    if hasattr(v, "to_list"):
        v = v.to_list()
    values[key] = v

sockets = {}
for s in ng.interface.items_tree:
    if getattr(s, "in_out", None) == 'INPUT':
        default = s.default_value
        if hasattr(default, "__len__"):
            default = [round(float(x), 4) for x in default]
        else:
            default = round(float(default), 4)
        sockets[s.name] = {
            "socket_default": default,
            "min": round(float(s.min_value), 4) if hasattr(s, "min_value") else None,
            "max": round(float(s.max_value), 4) if hasattr(s, "max_value") else None,
        }

print(json.dumps({"controller": values, "sockets": sockets}, ensure_ascii=False, indent=2))
