import bpy, math
from mathutils.geometry import interpolate_bezier

# 一键重建"流体粒子云·裁剪流动"系统（自包含版 v2）。
# 在桥里执行，只改内存，不存盘。
#
# 与 v1 的关键差异：
#   1) 裁剪网格与流动曲线**内嵌进粒子对象自己的 mesh**（jet_role 顶点属性区分），
#      节点组从 Group Input.Geometry 分离，不再用 ObjectInfo 引用外部对象
#      → 复制粒子对象即可独立工作
#   2) 撒点云中心 / 范围缩放中心改为 **Attribute Statistic.Mean 动态读取内嵌网格**
#      → 改网格形状、复制移动后云自动跟随，不再错位
#   3) 新增参数：流动速度（倍率）、范围缩放、云尺寸XYZ、粒子数量（约）、三个余量警戒
#   4) 外部网格/曲线只是"编辑源"，改完需运行同步（或 jet_sync_tool 插件）
#
# 注意：PART 已有旧数据会被覆盖重建；GRID/CURVE 存在则复用当前形状并内嵌。

GRID_NAME = "喷流_裁剪网格"
CURVE_NAME = "喷流_流动路径"
PART_NAME = "喷流_粒子"
ROOT_NAME = "喷流_粒子模块"
COLL_NAME = "喷流_粒子模块"
NG_NAME = "NG_JetSim"
MAT_NAME = "粒子金色"
CURVE_SEG = 24          # 曲线每段采样数（内嵌折线精度）
BASE_PERIOD = 5.96      # 流动速度=1.0 时对应的周期（秒）

# 推荐参数（文档推荐值；实际收敛值按工程调）
PARAMS = [
    ("粒子密度",                    'NodeSocketFloat', 1000.0,   0.0,   100000.0),
    ("粒子大小",                    'NodeSocketFloat', 0.01,     0.0,   1.0),
    ("大小最小",                    'NodeSocketFloat', 0.0,      0.0,   3.0),
    ("大小最大",                    'NodeSocketFloat', 0.53,     0.0,   5.0),
    ("流动速度",                    'NodeSocketFloat', 1.0,      0.05,  20.0),
    ("裁剪距离",                    'NodeSocketFloat', 0.56,     0.01,  10.0),
    ("淡出曲线",                    'NodeSocketFloat', 1.29,     0.1,   8.0),
    ("随机种子",                    'NodeSocketInt',   64,       0,     99999),
    ("***流动跨度",                 'NodeSocketFloat', 0.5,      -20.0, 20.0),
    ("边界噪波强度",                'NodeSocketFloat', 3.0,      0.0,   3.0),
    ("边界噪波缩放",                'NodeSocketFloat', 3.52,     0.05,  10.0),
    ("范围缩放",                    'NodeSocketFloat', 1.0,      0.01,  5.0),
    ("云尺寸X",                     'NodeSocketFloat', 9.0,      1.0,   40.0),
    ("云尺寸Y",                     'NodeSocketFloat', 5.0,      1.0,   40.0),
    ("云尺寸Z",                     'NodeSocketFloat', 5.0,      1.0,   40.0),
    ("余量警戒（负=露边）",          'NodeSocketFloat', 0.0,      -20.0, 20.0),
    ("跨度上限（流动跨度勿超此值）",  'NodeSocketFloat', 0.0,      0.0,   100.0),
    ("余量不足（1=危险）",           'NodeSocketFloat', 0.0,      0.0,   1.0),
    ("粒子数量（约）",               'NodeSocketFloat', 0.0,      0.0,   10000000.0),
]
DRIVEN = ("余量警戒（负=露边）", "跨度上限（流动跨度勿超此值）",
          "余量不足（1=危险）", "粒子数量（约）")

sc = bpy.context.scene

# ---------- 1. 对象准备 ----------
def ensure_mesh(name):
    ob = bpy.data.objects.get(name)
    if ob and ob.type == 'MESH':
        return ob
    verts, faces = [], []
    nseg = 5
    for layer in range(2):
        for s in range(nseg + 1):
            t = s / nseg
            z = -5.6 - t * 0.9 - layer * 1.5
            y0, y1 = -0.4 + t * 1.2, 0.9 + t * 0.6 * (1 - t)
            x = 0.9 - t * 3.7
            verts += [(x, y0, z), (x, y1, z)]
    for s in range(nseg):
        a = s * 2
        faces += [(a, a + 2, a + 3, a + 1)]
        b = 12 + s * 2
        faces += [(b + 1, b + 3, b + 2, b)]
        faces += [(a, 12 + a, 12 + a + 2, a + 2)]
        faces += [(a + 1, a + 3, 12 + a + 3, 12 + a + 1)]
    faces += [(0, 1, 13, 12), (10, 22, 23, 11)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    return bpy.data.objects.new(name, me)

def ensure_curve(name):
    ob = bpy.data.objects.get(name)
    if ob and ob.type == 'CURVE':
        return ob
    cu = bpy.data.curves.new(name, 'CURVE')
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(2)
    pts = [(0.5, 0.3, -6.0), (-1.2, 1.0, -6.3), (-2.8, 1.0, -6.4)]
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    return bpy.data.objects.new(name, cu)

grid = ensure_mesh(GRID_NAME)
curve = ensure_curve(CURVE_NAME)
part = bpy.data.objects.get(PART_NAME)
if not part:
    me = bpy.data.meshes.new(PART_NAME + "_mesh")
    me.from_pydata([(0, 0, 0)], [], [])
    me.update()
    part = bpy.data.objects.new(PART_NAME, me)

# ---------- 2. 内嵌几何（网格 + 曲线 → 粒子 mesh）----------
def curve_samples(ob, inv):
    pts = []
    for sp in ob.data.splines:
        if sp.type != 'BEZIER':
            continue
        bps = sp.bezier_points
        for i in range(len(bps) - 1):
            a, b = bps[i], bps[i + 1]
            for q in interpolate_bezier(a.co, a.handle_right, b.handle_left, b.co, CURVE_SEG)[:-1]:
                pts.append(inv @ (ob.matrix_world @ q))
        pts.append(inv @ (ob.matrix_world @ bps[-1].co))
    return pts

inv = part.matrix_world.inverted()
grid_pts = [inv @ (grid.matrix_world @ v.co) for v in grid.data.vertices]
grid_faces = [tuple(p.vertices) for p in grid.data.polygons]
curve_pts = curve_samples(curve, inv)

verts = [(0.0, 0.0, 0.0)] + grid_pts + curve_pts
g_off = 1
c_off = g_off + len(grid_pts)
faces = [tuple(g_off + i for i in f) for f in grid_faces]
edges = [(c_off + i, c_off + i + 1) for i in range(len(curve_pts) - 1)]
me = part.data
me.clear_geometry()
me.from_pydata(verts, edges, faces)
me.update()
if me.attributes.get("jet_role"):
    me.attributes.remove(me.attributes["jet_role"])
attr = me.attributes.new("jet_role", 'INT', 'POINT')
roles = [0] + [1] * len(grid_pts) + [2] * len(curve_pts)
for i, r in enumerate(roles):
    attr.data[i].value = r
print("内嵌: 网格%d顶点/%d面, 曲线%d点, 总%d顶点" % (
    len(grid_pts), len(grid_faces), len(curve_pts), len(verts)))

# ---------- 3. 层级：专用集合 + 父级空对象 ----------
root = bpy.data.objects.get(ROOT_NAME)
if not root:
    root = bpy.data.objects.new(ROOT_NAME, None)
    root.empty_display_type = 'PLAIN_AXES'
coll = bpy.data.collections.get(COLL_NAME)
if not coll:
    coll = bpy.data.collections.new(COLL_NAME)
    sc.collection.children.link(coll)
for ob in (root, part, grid, curve):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)
for ob in (part, grid, curve):
    ob.parent = root
    ob.matrix_parent_inverse.identity()
grid.hide_render = True
grid.hide_set(True)

# ---------- 4. 自发光材质 ----------
mat = bpy.data.materials.get(MAT_NAME) or bpy.data.materials.new(MAT_NAME)
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (1.0, 0.78, 0.38, 1.0)
em.inputs["Strength"].default_value = 2.5
mo = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(em.outputs["Emission"], mo.inputs["Surface"])

# ---------- 5. 节点组（自包含架构）----------
# 顺序要紧：先摘掉旧修改器，再删旧节点组。
# 否则修改器仍引用被删的组，新建组后 GroupInput 会残留旧值
# （实测：云尺寸X 读到旧组某 socket 的 0.25，云被压成 0.25×5×5，撒点只剩 3 千）。
_old_mod_names = {m.name for m in part.modifiers if m.type == 'NODES'}
for md in list(part.modifiers):
    if md.type == 'NODES':
        part.modifiers.remove(md)
bpy.context.view_layer.update()   # 刷新，尽量清掉运行时状态
old = bpy.data.node_groups.get(NG_NAME)
if old:
    bpy.data.node_groups.remove(old)
ng = bpy.data.node_groups.new(NG_NAME, 'GeometryNodeTree')
ng.is_modifier = True
itf = ng.interface
itf.new_socket(name="Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
for name, typ, default, lo, hi in PARAMS:
    s = itf.new_socket(name=name, in_out='INPUT', socket_type=typ)
    s.default_value = default
    s.min_value = lo
    s.max_value = hi
itf.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')

N, L = ng.nodes, ng.links
def node(kind, name, x, y):
    n = N.new(kind); n.name = name; n.location = (x, y); return n
def mathn(name, op, x, y, a=None, b=None):
    n = node("ShaderNodeMath", name, x, y); n.operation = op
    if a is not None: n.inputs[0].default_value = a
    if b is not None: n.inputs[1].default_value = b
    return n
def link(a, b):
    L.new(a, b)
def vm(name, op, x, y):
    n = node("ShaderNodeVectorMath", name, x, y); n.operation = op; return n
def noise_factor(n):
    for key in ("Factor", "Fac"):
        if key in n.outputs:
            return n.outputs[key]
    raise KeyError("noise factor socket not found")

IN  = node("NodeGroupInput", "IN", -3000, 0)
OUT = node("NodeGroupOutput", "OUT", 3000, 0)

# 5a) 从自身几何分离网格(role=1)与曲线(role=2)
def sep_for(name, role, x, y):
    sep = node("GeometryNodeSeparateGeometry", name, x, y)
    sep.domain = 'POINT'
    na = node("GeometryNodeInputNamedAttribute", name + "_Role", x - 420, y - 160)
    na.data_type = 'INT'
    na.inputs["Name"].default_value = "jet_role"
    eq = node("FunctionNodeCompare", name + "_Eq", x - 250, y - 160)
    eq.data_type = 'INT'
    eq.operation = 'EQUAL'
    eq.inputs[1].default_value = role
    link(na.outputs["Attribute"], eq.inputs[0])
    link(IN.outputs["Geometry"], sep.inputs["Geometry"])
    link(eq.outputs["Result"], sep.inputs["Selection"])
    return sep

sep_grid = sep_for("SC_Grid", 1, -2600, -350)
sep_curve = sep_for("SC_Curve", 2, -2600, -850)

# 5b) 动态中心：内嵌网格顶点平均
stat = node("GeometryNodeAttributeStatistic", "CenterStat", -2350, -350)
stat.data_type = 'FLOAT_VECTOR'
stat.domain = 'POINT'
statpos = node("GeometryNodeInputPosition", "StatPos", -2550, -520)
link(sep_grid.outputs["Selection"], stat.inputs["Geometry"])
link(statpos.outputs["Position"], stat.inputs["Attribute"])

# 5c) 撒点云（尺寸参数化，中心跟随网格）
cube = node("GeometryNodeMeshCube", "CloudCube", -3000, 900)
# default 同步成参数默认值：链接万一失效时兜底，不至于退化成 1×1×1
cube.inputs["Size"].default_value = (9.0, 5.0, 5.0)
comb = node("ShaderNodeCombineXYZ", "CloudSizeVec", -3150, 900)
for ax, nm in zip(("X", "Y", "Z"), ("云尺寸X", "云尺寸Y", "云尺寸Z")):
    link(IN.outputs[nm], comb.inputs[ax])
link(comb.outputs["Vector"], cube.inputs["Size"])
xf = node("GeometryNodeTransform", "CloudTransform", -2800, 900)
link(stat.outputs["Mean"], xf.inputs["Translation"])
link(cube.outputs["Mesh"], xf.inputs["Geometry"])
tovol = node("GeometryNodeMeshToVolume", "ToVol", -2600, 900)
tovol.inputs["Voxel Size"].default_value = 0.02
link(xf.outputs["Geometry"], tovol.inputs["Mesh"])
dist = node("GeometryNodeDistributePointsInVolume", "Dist", -2350, 900)
link(tovol.outputs["Volume"], dist.inputs["Volume"])
link(IN.outputs["粒子密度"], dist.inputs["Density"])
link(IN.outputs["随机种子"], dist.inputs["Seed"])

# 5d) 整块循环平移（速度 → 周期）
st = node("GeometryNodeInputSceneTime", "SceneT", -2600, 600)
s2p = mathn("SpeedToPeriod", 'DIVIDE', -2750, 750, a=BASE_PERIOD)
link(IN.outputs["流动速度"], s2p.inputs[1])
phase = mathn("Phase", 'DIVIDE', -2400, 600)
link(st.outputs["Seconds"], phase.inputs[0])
link(s2p.outputs[0], phase.inputs[1])
offset = mathn("Offset", 'FRACT', -2200, 600)
link(phase.outputs[0], offset.inputs[0])

# 5e) 曲线还原 → 采样
mtc = node("GeometryNodeMeshToCurve", "SC_CurveRestore", -2350, -850)
link(sep_curve.outputs["Selection"], mtc.inputs["Mesh"])
sc1 = node("GeometryNodeSampleCurve", "FlowSampleCurve", -2150, 200)
sc1.mode = 'FACTOR'
link(mtc.outputs["Curve"], sc1.inputs["Curves"])
link(offset.outputs[0], sc1.inputs["Factor"])
sc0 = node("GeometryNodeSampleCurve", "FlowSampleCurve0", -2150, 0)
sc0.mode = 'FACTOR'
link(mtc.outputs["Curve"], sc0.inputs["Curves"])
zconst = mathn("FlowZero", 'ADD', -2350, -100, a=0.5, b=0.0)
link(zconst.outputs[0], sc0.inputs["Factor"])
delta = vm("FlowCurveDelta", 'SUBTRACT', -1900, 100)
link(sc1.outputs["Position"], delta.inputs[0])
link(sc0.outputs["Position"], delta.inputs[1])
span = mathn("FlowSpanScale", 'DIVIDE', -1900, -150, b=4.0)
link(IN.outputs["***流动跨度"], span.inputs[0])
shift = vm("FlowCurveShift", 'SCALE', -1700, 100)
link(delta.outputs["Vector"], shift.inputs["Vector"])
link(span.outputs[0], shift.inputs["Scale"])

posp0 = node("GeometryNodeInputPosition", "PosP0", -2150, 400)
setp = node("GeometryNodeSetPosition", "SetP", -1200, 400)
link(dist.outputs["Points"], setp.inputs["Geometry"])
newpos = vm("NewPos", 'ADD', -1450, 300)
link(posp0.outputs["Position"], newpos.inputs[0])
link(shift.outputs["Vector"], newpos.inputs[1])
link(newpos.outputs["Vector"], setp.inputs["Position"])

# 5f) 范围缩放（围绕网格中心）
rs_pos = node("GeometryNodeInputPosition", "RangeScale_Pos", -1650, -600)
rs_sub = vm("RangeScale_Sub", 'SUBTRACT', -1450, -600)
link(rs_pos.outputs["Position"], rs_sub.inputs[0])
link(stat.outputs["Mean"], rs_sub.inputs[1])
rs_scale = vm("RangeScale_Scale", 'SCALE', -1250, -600)
link(rs_sub.outputs["Vector"], rs_scale.inputs["Vector"])
link(IN.outputs["范围缩放"], rs_scale.inputs["Scale"])
rs_add = vm("RangeScale_Add", 'ADD', -1050, -600)
link(rs_scale.outputs["Vector"], rs_add.inputs[0])
link(stat.outputs["Mean"], rs_add.inputs[1])
rs_setp = node("GeometryNodeSetPosition", "RangeScale_SetP", -850, -600)
link(sep_grid.outputs["Selection"], rs_setp.inputs["Geometry"])
link(rs_add.outputs["Vector"], rs_setp.inputs["Position"])

# 5g) 固定网格裁剪 + 边界噪波
prox = node("GeometryNodeProximity", "Prox", -650, 0)
prox.target_element = 'FACES'
link(rs_setp.outputs["Geometry"], prox.inputs["Geometry"])
link(newpos.outputs["Vector"], prox.inputs["Sample Position"])
enoise = node("ShaderNodeTexNoise", "EdgeNoise", -1400, -1000)
enoise.noise_dimensions = '3D'
link(posp0.outputs["Position"], enoise.inputs["Vector"])
link(IN.outputs["边界噪波缩放"], enoise.inputs["Scale"])
esub = mathn("EdgeNoiseSub", 'SUBTRACT', -1200, -1000, b=0.5)
link(noise_factor(enoise), esub.inputs[0])
eamp = mathn("EdgeNoiseAmp", 'MULTIPLY', -1000, -1000)
link(esub.outputs[0], eamp.inputs[0])
link(IN.outputs["边界噪波强度"], eamp.inputs[1])
edist = mathn("EdgeDistAdd", 'ADD', -750, -700)
link(prox.outputs["Distance"], edist.inputs[0])
link(eamp.outputs[0], edist.inputs[1])
fd = mathn("FD", 'DIVIDE', -550, -700)
link(edist.outputs[0], fd.inputs[0])
link(IN.outputs["裁剪距离"], fd.inputs[1])
f1 = mathn("F1", 'SUBTRACT', -350, -700, a=1.0)
link(fd.outputs[0], f1.inputs[1])
fc = mathn("FC", 'MAXIMUM', -150, -700, b=0.0)
link(f1.outputs[0], fc.inputs[0])
fp = mathn("FP", 'POWER', 50, -700)
link(fc.outputs[0], fp.inputs[0])
link(IN.outputs["淡出曲线"], fp.inputs[1])

# 5h) 团块纹理
cnoise = node("ShaderNodeTexNoise", "CloudNoise", -950, -1300)
cnoise.noise_dimensions = '3D'
cnoise.inputs["Scale"].default_value = 0.35
cnoise.inputs["Detail"].default_value = 3.0
link(posp0.outputs["Position"], cnoise.inputs["Vector"])
crng = node("ShaderNodeMapRange", "CloudNoiseRng", -750, -1300)
crng.inputs["From Min"].default_value = 0.25
crng.inputs["From Max"].default_value = 0.75
crng.inputs["To Min"].default_value = 0.45
crng.inputs["To Max"].default_value = 1.7
crng.clamp = True
link(noise_factor(cnoise), crng.inputs["Value"])

# 5i) 实例化
ico = node("GeometryNodeMeshIcoSphere", "Ico", -400, -900)
ico.inputs["Subdivisions"].default_value = 0
link(IN.outputs["粒子大小"], ico.inputs["Radius"])
setmat = node("GeometryNodeSetMaterial", "SetMat", -200, -900)
setmat.inputs["Material"].default_value = mat
link(ico.outputs["Mesh"], setmat.inputs["Geometry"])
idx = node("GeometryNodeInputIndex", "IDX", -600, -1500)
rsz = node("FunctionNodeRandomValue", "Rsize", -400, -1500)
rsz.data_type = 'FLOAT'
rsz.inputs["Min"].default_value = 0.0
rsz.inputs["Max"].default_value = 1.0
link(idx.outputs["Index"], rsz.inputs["ID"])
link(IN.outputs["随机种子"], rsz.inputs["Seed"])
rng = node("ShaderNodeMapRange", "Rng", -200, -1500)
rng.inputs["From Min"].default_value = 0.0
rng.inputs["From Max"].default_value = 1.0
link(rsz.outputs["Value"], rng.inputs["Value"])
link(IN.outputs["大小最小"], rng.inputs["To Min"])
link(IN.outputs["大小最大"], rng.inputs["To Max"])
smul = mathn("Smul", 'MULTIPLY', 300, -1000)
link(rng.outputs["Result"], smul.inputs[0])
link(fp.outputs[0], smul.inputs[1])
texmul = mathn("CloudTexMul", 'MULTIPLY', 500, -1000)
link(smul.outputs[0], texmul.inputs[0])
link(crng.outputs["Result"], texmul.inputs[1])
sx = node("ShaderNodeCombineXYZ", "SX", 700, -1000)
for ax in ("X", "Y", "Z"):
    link(texmul.outputs[0], sx.inputs[ax])
inst = node("GeometryNodeInstanceOnPoints", "Inst", 900, 300)
link(setp.outputs["Geometry"], inst.inputs["Points"])
link(setmat.outputs["Geometry"], inst.inputs["Instance"])
link(sx.outputs["Vector"], inst.inputs["Scale"])
link(inst.outputs["Instances"], OUT.inputs["Geometry"])

# ---------- 6. 挂修改器 ----------
# Blender 按「对象 + 修改器名」复用旧参数字典：同名重建会让新 socket 读到旧值
# （实测：新 Socket_13=云尺寸X 读到旧 Socket_13 的 0.25，云被压成 0.25×5×5，只剩 3 千点）
# 因此若已存在同名修改器，自动换名；全新工程仍用「粒子」。
_taken = _old_mod_names
MOD_NAME = "粒子"
if MOD_NAME in _taken:
    _i = 2
    while ("粒子_%d" % _i) in _taken:
        _i += 1
    MOD_NAME = "粒子_%d" % _i
    print("检测到旧修改器「粒子」，为避免参数残留，新修改器命名为:", MOD_NAME)
mod = part.modifiers.new(MOD_NAME, 'NODES')
mod.node_group = ng

itf_id = {s.name: s.identifier for s in itf.items_tree
          if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}

# 强制写入默认值：modifier 参数按 Socket_N 存在对象上，重建后 identifier 会错位
# （实测：新组 Socket_13=云尺寸X 读到了旧组同 id 的 0.25，云被压成 0.25×5×5，只剩 3 千点）
for name, typ, default, lo, hi in PARAMS:
    try:
        getattr(mod.properties.inputs, itf_id[name]).value = default
    except Exception as e:
        print("  WARN 无法设置", name, repr(e))

# ---------- 7. 驱动器（余量警戒 / 跨度上限 / 余量不足 / 数量）----------
glo = [min(p[i] for p in grid_pts) for i in range(3)]
ghi = [max(p[i] for p in grid_pts) for i in range(3)]
half = [(ghi[i] - glo[i]) / 2.0 for i in range(3)]
cbase = curve_pts[0]
dmax = [max(p[i] - cbase[i] for p in curve_pts) for i in range(3)]
dmin = [min(p[i] - cbase[i] for p in curve_pts) for i in range(3)]
dm = [max(abs(dmin[i]), abs(dmax[i])) for i in range(3)]
print("网格半宽:", [round(x, 4) for x in half], "曲线位移:", [round(x, 4) for x in dm])

def margin(axis):
    var = ("sx", "sy", "sz")[axis]
    return "((%s)/2 - %.6f) - abs(span)*%.6f/4" % (var, half[axis], dm[axis])

margins = "min(%s, %s, %s)" % (margin(0), margin(1), margin(2))
span_max = "min((sx/2 - %.6f)*4/%.6f, (sy/2 - %.6f)*4/%.6f)" % (
    half[0], max(dm[0], 1e-6), half[1], max(dm[1], 1e-6))

EXPRS = {
    "余量警戒（负=露边）": margins,
    "跨度上限（流动跨度勿超此值）": span_max,
    "余量不足（1=危险）": "1.0 if (%s) < 0 else 0.0" % margins,
    "粒子数量（约）": "d * sx * sy * sz * 0.904",
}
VAR_SRC = {"sx": "云尺寸X", "sy": "云尺寸Y", "sz": "云尺寸Z",
           "span": "***流动跨度", "d": "粒子密度"}

for out_name, expr in EXPRS.items():
    dp = 'modifiers["%s"].properties.inputs.%s.value' % (MOD_NAME, itf_id[out_name])
    fc = part.driver_add(dp)
    d = fc.driver
    d.type = 'SCRIPTED'
    used = [v for v in ("sx", "sy", "sz", "span", "d") if v in expr]
    for vn in used:
        var = d.variables.new()
        var.name = vn
        var.type = 'SINGLE_PROP'
        t = var.targets[0]
        t.id_type = 'OBJECT'
        t.id = part
        t.data_path = 'modifiers["%s"].properties.inputs.%s.value' % (MOD_NAME, itf_id[VAR_SRC[vn]])
    d.expression = expr

print("REBUILT: %d nodes; 内嵌 %d 顶点（网格%d/曲线%d）" % (
    len(N), len(verts), len(grid_pts), len(curve_pts)))
print("驱动器:", list(EXPRS.keys()))
print("层级:", ROOT_NAME, "->", PART_NAME, "/", GRID_NAME, "/", CURVE_NAME)
print("自包含：复制粒子对象即可独立工作；改外部网格/曲线后需同步")
print("桥只改内存，满意后 Ctrl+S")
