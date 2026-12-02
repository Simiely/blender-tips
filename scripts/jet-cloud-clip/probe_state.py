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

# ---- 自包含状态：jet_role 分区 + 与外部网格的一致性 ----
part = bpy.data.objects.get(PART)
grid = bpy.data.objects.get(GRID)
if part and part.type == 'MESH':
    attr = part.data.attributes.get("jet_role")
    print("\nSELF-CONTAINED: jet_role",
          "present" if attr else "MISSING（旧架构，节点组走 ObjectInfo）")
    if attr:
        roles = [d.value for d in attr.data]
        n0, n1, n2 = roles.count(0), roles.count(1), roles.count(2)
        print(f"   role 分区: 占位={n0} 网格={n1} 曲线={n2} 总顶点={len(part.data.vertices)}")
        if grid and n1:
            inv = part.matrix_world.inverted()
            emb = [part.data.vertices[i].co for i, r in enumerate(roles) if r == 1]
            ext = [inv @ (grid.matrix_world @ v.co) for v in grid.data.vertices]
            if len(emb) == len(ext):
                diff = max(max(abs(a[j] - b[j]) for j in range(3)) for a, b in zip(emb, ext))
                tag = "（已同步）" if diff <= 1e-4 else "（需同步）"
                print(f"   内嵌网格 vs 外部网格: 逐点最大偏差 {round(diff,6)} {tag}")
            else:
                print(f"   顶点数不一致: 内嵌 {len(emb)} / 外部 {len(ext)} → 需要同步")
        if n1:
            gp = [part.data.vertices[i].co for i, r in enumerate(roles) if r == 1]
            c = [round(sum(p[j] for p in gp) / len(gp), 3) for j in range(3)]
            print(f"   内嵌网格中心（粒子局部）: {c}")

ng = bpy.data.node_groups.get(NG)
print("\nNODEGROUP:", NG, "exists" if ng else "MISSING")
if ng:
    print("   nodes:", len(ng.nodes), "links:", len(ng.links))
    for nm in ("SC_Grid", "SC_Curve", "SC_CurveRestore", "CenterStat", "CloudSizeVec"):
        print(f"   node {nm}:", "OK" if ng.nodes.get(nm) else "missing")
    md = None
    if part:
        # 修改器名可能是「粒子」或「粒子_2」（重建时自动改名避开参数残留）
        md = next((m for m in part.modifiers if m.type == 'NODES' and m.node_group == ng), None)
    if md:
        print("   modifier:", md.name)
        itf = {s.name: s.identifier for s in ng.interface.items_tree
               if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}
        for k, i in itf.items():
            if k == "Geometry":
                continue
            try:
                print(f"   PARAM {k} = {round(getattr(md.properties.inputs, i).value, 4)}")
            except Exception:
                pass
