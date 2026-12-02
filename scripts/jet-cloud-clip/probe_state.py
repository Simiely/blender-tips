import bpy
# 只读探查当前工程的流体粒子云相关状态。对象名可在顶部改。
GRID = "喷流_裁剪网格"
CURVE = "喷流_流动路径"
PART = "喷流_粒子"
NG = "NG_JetSim"

print("BLENDER:", bpy.app.version_string)
for nm in (GRID, CURVE, PART):
    ob = bpy.data.objects.get(nm)
    if not ob:
        print(f"OBJ {nm}: MISSING")
        continue
    print(f"OBJ {nm}: type={ob.type} parent={ob.parent.name if ob.parent else '-'} "
          f"hide_render={ob.hide_render} loc={tuple(round(x,3) for x in ob.location)}")
    if ob.type == 'MESH':
        pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
        if pts:
            lo = [round(min(p[i] for p in pts), 3) for i in range(3)]
            hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
            print(f"   verts={len(pts)} bbox_lo={lo} bbox_hi={hi}")
            print(f"   center={tuple(round((lo[i]+hi[i])/2,3) for i in range(3))}")
    if ob.type == 'CURVE':
        for sp in ob.data.splines:
            n = len(sp.bezier_points) if sp.type == 'BEZIER' else len(sp.points)
            print(f"   spline type={sp.type} npts={n} cyclic={sp.use_cyclic_u}")

ng = bpy.data.node_groups.get(NG)
print("NODEGROUP:", NG, "exists" if ng else "MISSING")
if ng:
    print("   nodes:", len(ng.nodes))
    itf = {s.name: s.identifier for s in ng.interface.items_tree
           if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}
    md = bpy.data.objects[PART].modifiers.get("粒子") if PART in bpy.data.objects else None
    if md and md.type == 'NODES':
        for k, i in itf.items():
            try:
                print(f"   PARAM {k} = {round(getattr(md.properties.inputs, i).value, 4)}")
            except Exception:
                pass
