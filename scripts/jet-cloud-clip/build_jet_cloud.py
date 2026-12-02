import bpy, math
# 一键重建"流体粒子云·裁剪流动"系统。在桥里执行，只改内存，不存盘。
# 对象名与推荐参数集中在顶部；裁剪网格/流动路径已存在则复用，不存在则建默认形状。

GRID_NAME = "喷流_裁剪网格"
CURVE_NAME = "喷流_流动路径"
PART_NAME = "喷流_粒子"
ROOT_NAME = "喷流_粒子模块"
COLL_NAME = "喷流_粒子模块"
NG_NAME = "NG_JetSim"
MAT_NAME = "粒子金色"
GROUP_ID = "GLOBE_FX"   # 兜底集合（工程里已有的 FX 集合）

# 推荐参数（实战收敛值，与 docs/几何节点流体粒子云.md §五 一致）
PARAMS = [
    ("粒子密度",     'NodeSocketFloat', 1000.0, 0.0, 100000.0),
    ("粒子大小",     'NodeSocketFloat', 0.01,  0.0, 1.0),
    ("大小最小",     'NodeSocketFloat', 0.0,   0.0, 3.0),
    ("大小最大",     'NodeSocketFloat', 0.53,  0.0, 5.0),
    ("流动周期",     'NodeSocketFloat', 5.96,  0.1, 60.0),
    ("流动跨度",     'NodeSocketFloat', 0.5,  -20.0, 20.0),
    ("裁剪距离",     'NodeSocketFloat', 0.56,  0.01, 10.0),
    ("淡出曲线",     'NodeSocketFloat', 1.29,  0.1, 8.0),
    ("边界噪波强度", 'NodeSocketFloat', 3.0,   0.0, 3.0),
    ("边界噪波缩放", 'NodeSocketFloat', 3.52,  0.05, 10.0),
    ("随机种子",     'NodeSocketInt',   64,    0, 99999),
]

sc = bpy.context.scene

# ---------- 1. 对象准备 ----------
def ensure_mesh(name):
    ob = bpy.data.objects.get(name)
    if ob and ob.type == 'MESH':
        return ob
    # 默认楔形实体网格：6 段 × 2 宽，上下两层（沿 -X 收窄）
    verts, faces = [], []
    nseg = 5
    for layer in range(2):
        base = layer * (nseg + 1) * 2
        for s in range(nseg + 1):
            t = s / nseg
            z = -5.6 - t * 0.9 - layer * 1.5
            y0, y1 = -0.4 + t * 1.2, 0.9 + t * 0.6 * (1 - t)
            x = 0.9 - t * 3.7
            verts += [(x, y0, z), (x, y1, z)]
    for s in range(nseg):
        a = s * 2
        faces += [(a, a + 2, a + 3, a + 1)]                     # 上层
        b = 12 + s * 2
        faces += [(b + 1, b + 3, b + 2, b)]                     # 下层
        faces += [(a, 12 + a, 12 + a + 2, a + 2)]               # v=0 侧
        faces += [(a + 1, a + 3, 12 + a + 3, 12 + a + 1)]       # v=1 侧
    faces += [(0, 1, 13, 12), (10, 22, 23, 11)]                 # 两端封口
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    return ob

def ensure_curve(name):
    ob = bpy.data.objects.get(name)
    if ob and ob.type == 'CURVE':
        return ob
    cu = bpy.data.curves.new(name, 'CURVE')
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(2)   # 3 个控制点
    pts = [(0.5, 0.3, -6.0), (-1.2, 1.0, -6.3), (-2.8, 1.0, -6.4)]
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu)
    return ob

grid = ensure_mesh(GRID_NAME)
curve = ensure_curve(CURVE_NAME)
part = bpy.data.objects.get(PART_NAME)
if not part:
    me = bpy.data.meshes.new(PART_NAME + "_mesh")
    me.from_pydata([(0, 0, 0)], [], [])
    me.update()
    part = bpy.data.objects.new(PART_NAME, me)

# 网格中心（撒点 Cube 定位用）
gpts = [grid.matrix_world @ v.co for v in grid.data.vertices]
center = [sum(p[i] for p in gpts) / len(gpts) for i in range(3)]

# ---------- 2. 层级：专用集合 + 父级空对象 ----------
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
    ob.parent = root                       # root 在原点 → MPI 单位阵即"保持变换"
    ob.matrix_parent_inverse.identity()
grid.hide_render = True
grid.hide_set(True)

# ---------- 3. 自发光材质 ----------
mat = bpy.data.materials.get(MAT_NAME)
if not mat:
    mat = bpy.data.materials.new(MAT_NAME)
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (1.0, 0.78, 0.38, 1.0)
em.inputs["Strength"].default_value = 2.5
mo = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(em.outputs["Emission"], mo.inputs["Surface"])

# ---------- 4. 节点组 ----------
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

IN  = node("NodeGroupInput", "IN", -2800, 0)
OUT = node("NodeGroupOutput", "OUT", 3000, 0)

# 裁剪网格源
OI = node("GeometryNodeObjectInfo", "OI", -2800, -400)
OI.inputs["Object"].default_value = grid
OI.transform_space = 'RELATIVE'

# 大体积撒点（云远大于网格）
cube = node("GeometryNodeMeshCube", "CloudCube", -2800, 900)
cube.inputs["Size"].default_value = (9.0, 5.0, 5.0)
xf = node("GeometryNodeTransform", "CloudTransform", -2600, 900)
xf.inputs["Translation"].default_value = tuple(center)
link(cube.outputs["Mesh"], xf.inputs["Geometry"])
tovol = node("GeometryNodeMeshToVolume", "ToVol", -2400, 900)
tovol.inputs["Voxel Size"].default_value = 0.02
link(xf.outputs["Geometry"], tovol.inputs["Mesh"])
dist = node("GeometryNodeDistributePointsInVolume", "Dist", -2200, 900)
link(tovol.outputs["Volume"], dist.inputs["Volume"])
link(IN.outputs["粒子密度"], dist.inputs["Density"])
link(IN.outputs["随机种子"], dist.inputs["Seed"])

# 整块循环平移（沿曲线）
st = node("GeometryNodeInputSceneTime", "SceneT", -2400, 600)
phase = mathn("Phase", 'DIVIDE', -2200, 600)
link(st.outputs["Seconds"], phase.inputs[0])
link(IN.outputs["流动周期"], phase.inputs[1])
offset = mathn("Offset", 'FRACT', -2000, 600)
link(phase.outputs[0], offset.inputs[0])

coi = node("GeometryNodeObjectInfo", "FlowCurveOI", -2400, 200)
coi.inputs["Object"].default_value = curve
coi.transform_space = 'RELATIVE'
sc1 = node("GeometryNodeSampleCurve", "FlowSampleCurve", -2200, 200)
sc1.mode = 'FACTOR'
link(coi.outputs["Geometry"], sc1.inputs["Curves"])
link(offset.outputs[0], sc1.inputs["Factor"])
sc0 = node("GeometryNodeSampleCurve", "FlowSampleCurve0", -2200, 0)
sc0.mode = 'FACTOR'
link(coi.outputs["Geometry"], sc0.inputs["Curves"])
zconst = mathn("FlowZero", 'ADD', -2400, -100); zconst.inputs[1].default_value = 0.0
link(zconst.outputs[0], sc0.inputs["Factor"])
delta = vm("FlowCurveDelta", 'SUBTRACT', -1950, 100)
link(sc1.outputs["Position"], delta.inputs[0])
link(sc0.outputs["Position"], delta.inputs[1])
span = mathn("FlowSpanScale", 'DIVIDE', -1950, -150, b=4.0)
link(IN.outputs["流动跨度"], span.inputs[0])
shift = vm("FlowCurveShift", 'SCALE', -1750, 100)
link(delta.outputs["Vector"], shift.inputs["Vector"])
link(span.outputs[0], shift.inputs["Scale"])

posp0 = node("GeometryNodeInputPosition", "PosP0", -2200, 400)
setp = node("GeometryNodeSetPosition", "SetP", -1200, 400)
link(dist.outputs["Points"], setp.inputs["Geometry"])
newpos = vm("NewPos", 'ADD', -1450, 300)
link(posp0.outputs["Position"], newpos.inputs[0])
link(shift.outputs["Vector"], newpos.inputs[1])
link(newpos.outputs["Vector"], setp.inputs["Position"])

# 固定网格裁剪 + 边界噪波
prox = node("GeometryNodeProximity", "Prox", -950, 0)
prox.target_element = 'FACES'
link(OI.outputs["Geometry"], prox.inputs["Geometry"])
link(newpos.outputs["Vector"], prox.inputs["Sample Position"])
enoise = node("ShaderNodeTexNoise", "EdgeNoise", -1400, -500)
enoise.noise_dimensions = '3D'
link(posp0.outputs["Position"], enoise.inputs["Vector"])
link(IN.outputs["边界噪波缩放"], enoise.inputs["Scale"])
esub = mathn("EdgeNoiseSub", 'SUBTRACT', -1200, -500, b=0.5)
link(enoise.outputs["Fac"], esub.inputs[0])
eamp = mathn("EdgeNoiseAmp", 'MULTIPLY', -1000, -500)
link(esub.outputs[0], eamp.inputs[0])
link(IN.outputs["边界噪波强度"], eamp.inputs[1])
edist = mathn("EdgeDistAdd", 'ADD', -750, -200)
link(prox.outputs["Distance"], edist.inputs[0])
link(eamp.outputs[0], edist.inputs[1])
fd = mathn("FD", 'DIVIDE', -550, -200)
link(edist.outputs[0], fd.inputs[0])
link(IN.outputs["裁剪距离"], fd.inputs[1])
f1 = mathn("F1", 'SUBTRACT', -350, -200, a=1.0)
link(fd.outputs[0], f1.inputs[1])
fc = mathn("FC", 'MAXIMUM', -150, -200, b=0.0)
link(f1.outputs[0], fc.inputs[0])
fp = mathn("FP", 'POWER', 50, -200)
link(fc.outputs[0], fp.inputs[0])
link(IN.outputs["淡出曲线"], fp.inputs[1])

# 团块纹理（绑定 P0，随云流动）
cnoise = node("ShaderNodeTexNoise", "CloudNoise", -950, -900)
cnoise.noise_dimensions = '3D'
cnoise.inputs["Scale"].default_value = 0.35
cnoise.inputs["Detail"].default_value = 3.0
link(posp0.outputs["Position"], cnoise.inputs["Vector"])
crng = node("ShaderNodeMapRange", "CloudNoiseRng", -750, -900)
crng.inputs["From Min"].default_value = 0.25
crng.inputs["From Max"].default_value = 0.75
crng.inputs["To Min"].default_value = 0.45
crng.inputs["To Max"].default_value = 1.7
crng.clamp = True
link(cnoise.outputs["Fac"], crng.inputs["Value"])

# 实例化
ico = node("GeometryNodeMeshIcoSphere", "Ico", -400, -600)
ico.inputs["Subdivisions"].default_value = 1
link(IN.outputs["粒子大小"], ico.inputs["Radius"])
setmat = node("GeometryNodeSetMaterial", "SetMat", -200, -600)
setmat.inputs["Material"].default_value = mat
link(ico.outputs["Mesh"], setmat.inputs["Geometry"])
idx = node("GeometryNodeInputIndex", "IDX", -600, -1100)
rsz = node("FunctionNodeRandomValue", "Rsize", -400, -1100)
rsz.data_type = 'FLOAT'
rsz.inputs["Min"].default_value = 0.0
rsz.inputs["Max"].default_value = 1.0
link(idx.outputs["Index"], rsz.inputs["ID"])
link(IN.outputs["随机种子"], rsz.inputs["Seed"])
rng = node("ShaderNodeMapRange", "Rng", -200, -1100)
rng.inputs["From Min"].default_value = 0.0
rng.inputs["From Max"].default_value = 1.0
link(rsz.outputs["Value"], rng.inputs["Value"])
link(IN.outputs["大小最小"], rng.inputs["To Min"])
link(IN.outputs["大小最大"], rng.inputs["To Max"])
smul = mathn("Smul", 'MULTIPLY', 300, -900)
link(rng.outputs["Result"], smul.inputs[0])
link(fp.outputs[0], smul.inputs[1])
texmul = mathn("CloudTexMul", 'MULTIPLY', 500, -900)
link(smul.outputs[0], texmul.inputs[0])
link(crng.outputs["Result"], texmul.inputs[1])
sx = node("ShaderNodeCombineXYZ", "SX", 700, -900)
for ax in ("X", "Y", "Z"):
    link(texmul.outputs[0], sx.inputs[ax])
inst = node("GeometryNodeInstanceOnPoints", "Inst", 900, 300)
link(setp.outputs["Geometry"], inst.inputs["Points"])
link(setmat.outputs["Geometry"], inst.inputs["Instance"])
link(sx.outputs["Vector"], inst.inputs["Scale"])
link(inst.outputs["Instances"], OUT.inputs["Geometry"])

# ---------- 5. 挂修改器 ----------
for md in list(part.modifiers):
    if md.type == 'NODES':
        part.modifiers.remove(md)
mod = part.modifiers.new("粒子", 'NODES')
mod.node_group = ng

itf_id = {s.name: s.identifier for s in itf.items_tree
          if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}
print("REBUILT:", len(N), "nodes; params:",
      {k: round(getattr(mod.properties.inputs, itf_id[k]).value, 3) for k, _ in [(n, 0) for n, *_ in PARAMS]})
print("层级:", ROOT_NAME, "->", PART_NAME, "/", GRID_NAME, "/", CURVE_NAME)
print("桥只改内存，满意后 Ctrl+S")
