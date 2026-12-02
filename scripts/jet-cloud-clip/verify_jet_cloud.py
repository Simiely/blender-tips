import bpy, random
# 独立核验 v3（另起请求执行）。判据见 docs/几何节点流体粒子云.md §七。
# 崩溃红线（问题记录 #072）：
#   1) 禁止迭代 dg.object_instances —— 大 GN 求值后与 GPencil 注释共存会 ACCESS_VIOLATION
#   2) 禁止 realize 巨量实例（2200 万顶点 to_mesh 内存压力致堆损坏）
#   本脚本只临时把输出切到 SetP → Points to Vertices（约 22 万点，毫秒级）读点云分布。
GRID = "喷流_裁剪网格"
PART = "喷流_粒子"
NG = "NG_JetSim"
sc = bpy.context.scene
ok = True

ng = bpy.data.node_groups.get(NG)
part = bpy.data.objects.get(PART)
grid = bpy.data.objects.get(GRID)
if not (ng and part and grid):
    print("FAIL: nodegroup/particle/grid missing")
else:
    ident = {s.name: s.identifier for s in ng.interface.items_tree
             if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}
    # 修改器名可能是「粒子」或「粒子_2」（重建时自动改名避开参数残留）
    mod = next((m for m in part.modifiers
                if m.type == 'NODES' and m.node_group == ng), None)
    if not mod:
        print("FAIL: 粒子对象上没有挂该节点组的修改器")
        raise SystemExit
    params = {k: round(getattr(mod.properties.inputs, i).value, 3) for k, i in ident.items()
              if k != "Geometry"}
    print("PARAMS:", params)

    gpts = [grid.matrix_world @ v.co for v in grid.data.vertices]
    glo = [min(p[i] for p in gpts) for i in range(3)]
    ghi = [max(p[i] for p in gpts) for i in range(3)]

    # ---- 临时链：SetP → Points to Vertices → Output（点云轻量求值）----
    N, L = ng.nodes, ng.links
    out = next(n for n in N if n.bl_idname == "NodeGroupOutput")
    setp = N["SetP"]
    ptv = N.new("GeometryNodePointsToVertices"); ptv.name = "VERIFY_PTV"
    L.new(setp.outputs["Geometry"], ptv.inputs["Points"])
    src_link = None
    for l in list(L):
        if l.to_node == out and l.to_socket.name == "Geometry":
            src_link = (l.from_socket, l)
            L.remove(l)
    L.new(ptv.outputs["Mesh"], out.inputs["Geometry"])

    def read_cloud(frame):
        sc.frame_set(frame)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = part.evaluated_get(dg)
        me = ev.to_mesh()
        nv = len(me.vertices)
        random.seed(0)
        ps = [me.vertices[i].co for i in (random.sample(range(nv), min(8000, nv)) if nv else [])]
        ev.to_mesh_clear()
        return nv, ps

    n1, ps1 = read_cloud(1)
    n30, ps30 = read_cloud(30)
    print(f"POINTS(frame1)={n1} frame30={n30}")

    import math
    bad = sum(1 for p in ps1 if not all(math.isfinite(c) and abs(c) < 1e6 for c in p))
    ps1 = [p for p in ps1 if all(math.isfinite(c) and abs(c) < 1e6 for c in p)]
    ps30 = [p for p in ps30 if all(math.isfinite(c) and abs(c) < 1e6 for c in p)]
    print(f"无效点(FLT_MAX/NaN): 采样中 {bad}/{8000} = {bad/80:.1f}%")
    if not ps1:
        print("FAIL: 过滤后无有效点")
    else:
        lo = [round(min(p[i] for p in ps1), 2) for i in range(3)]
        hi = [round(max(p[i] for p in ps1), 2) for i in range(3)]
        print("过滤后 range_lo =", lo, " range_hi =", hi)

    # J1 云范围远大于网格 bbox
    j1 = bool(ps1) and lo[0] < glo[0] - 1.0 and hi[0] > ghi[0] + 1.0
    print("J1 云范围大于网格 bbox:", j1, f"grid_x[{glo[0]:.2f},{ghi[0]:.2f}]")
    ok &= j1

    # J2 网格附近占比（窗口设定）
    near = sum(1 for p in ps1
               if glo[0]-0.5 < p[0] < ghi[0]+0.5 and glo[1]-0.5 < p[1] < ghi[1]+0.5
               and glo[2]-0.5 < p[2] < ghi[2]+0.5)
    ratio = near / len(ps1) if ps1 else 0
    j2 = 0.05 < ratio < 0.5
    print("J2 网格附近占比:", round(ratio, 3), j2)
    ok &= j2

    # J3 两帧质心位移（整块平移）
    cx1 = sum(p[0] for p in ps1) / len(ps1)
    cx30 = sum(p[0] for p in ps30) / len(ps30)
    span = params.get("流动跨度", 0)
    j3 = abs(cx30 - cx1) > 0.005 if abs(span) > 0.05 else abs(cx30 - cx1) < 0.01
    print(f"J3 质心位移: {round(cx30-cx1,4)} (跨度={span}) ->", j3)
    ok &= j3

    # J4 网格静止
    m1 = [tuple(round(x, 3) for x in row) for row in grid.matrix_world]
    sc.frame_set(40); bpy.context.view_layer.update()
    m40 = [tuple(round(x, 3) for x in row) for row in grid.matrix_world]
    j4 = m1 == m40
    print("J4 网格静止:", j4)
    ok &= j4
    sc.frame_set(1)

    # J5 云质心 ≈ 内嵌网格中心（自包含 v2：中心必须动态）
    attr = part.data.attributes.get("jet_role")
    if attr:
        roles = [d.value for d in attr.data]
        gi = [i for i, r in enumerate(roles) if r == 1]
        if gi and ps1:
            gp = [part.data.vertices[i].co for i in gi]
            gc = [sum(p[j] for p in gp) / len(gp) for j in range(3)]
            cc = [sum(p[j] for p in ps1) / len(ps1) for j in range(3)]
            dev = max(abs(cc[j] - gc[j]) for j in range(3))
            j5 = dev < 0.5
            print(f"J5 云质心 vs 内嵌网格中心: 偏差 {round(dev, 3)} "
                  f"(云 {[round(x,2) for x in cc]} / 网格 {[round(x,2) for x in gc]}) ->", j5)
            ok &= j5
        # J6 内嵌网格与外部网格逐点一致（改完外部网格是否忘了同步）
        if gi:
            inv = part.matrix_world.inverted()
            emb = [part.data.vertices[i].co for i in gi]
            ext = [inv @ (grid.matrix_world @ v.co) for v in grid.data.vertices]
            if len(emb) == len(ext):
                d = max(max(abs(a[j] - b[j]) for j in range(3)) for a, b in zip(emb, ext))
                j6 = d <= 1e-4
                print(f"J6 内嵌/外部网格一致: 最大偏差 {round(d, 6)} ->", j6)
                ok &= j6
            else:
                print(f"J6 内嵌/外部网格一致: 顶点数不一致 {len(emb)} vs {len(ext)} -> False")
                ok = False
    else:
        print("J5/J6 跳过：没有 jet_role（旧架构）")

    # 还原输出连线与临时节点
    for l in list(L):
        if l.to_node == out and l.to_socket.name == "Geometry":
            L.remove(l)
    L.new(src_link[0], out.inputs["Geometry"])
    N.remove(ptv)

print("\nRESULT:", "PASS" if ok else "FAIL", "（桥只改内存，未存盘）")
