bl_info = {
    "name": "喷流网格同步",
    "author": "WorkBuddy",
    "version": (1, 1, 0),
    "blender": (5, 3, 0),
    "location": "3D 视图 N 面板 > 喷流 / 物体属性 > 喷流同步",
    "description": "把每个粒子模块自己的裁剪网格与流动路径同步进粒子的内嵌几何（支持多个副本）",
    "category": "Object",
}

import bpy
from mathutils.geometry import interpolate_bezier

NG = "NG_JetSim"
GRID_PREFIX = "喷流_裁剪网格"
CURVE_PREFIX = "喷流_流动路径"
CURVE_SEG = 24


def _jet_particles():
    ng = bpy.data.node_groups.get(NG)
    out = []
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        for md in ob.modifiers:
            if md.type == 'NODES' and md.node_group == ng:
                if ob.data.attributes.get("jet_role"):
                    out.append(ob)
                break
    return out


def _sibling(part, prefix):
    """优先在父级子对象里找；找不到再全局找唯一匹配"""
    if part.parent:
        for ch in part.parent.children:
            if ch.name.startswith(prefix):
                return ch
    cands = [o for o in bpy.data.objects if o.name.startswith(prefix)]
    if len(cands) == 1:
        return cands[0]
    return None


def _curve_points(curve, inv):
    pts = []
    for sp in curve.data.splines:
        if sp.type != 'BEZIER':
            continue
        bps = sp.bezier_points
        for i in range(len(bps) - 1):
            a, b = bps[i], bps[i + 1]
            seg = interpolate_bezier(a.co, a.handle_right, b.handle_left, b.co, CURVE_SEG)
            for p in seg[:-1]:
                pts.append(inv @ (curve.matrix_world @ p))
        pts.append(inv @ (curve.matrix_world @ bps[-1].co))
    return pts


def sync_one(part, grid=None, curve=None):
    me = part.data
    attr = me.attributes.get("jet_role")
    if not attr:
        raise ValueError("%s 没有 jet_role" % part.name)

    roles = [d.value for d in attr.data]
    old = [v.co.copy() for v in me.vertices]
    placeholder = [old[i] for i, r in enumerate(roles) if r == 0]
    old_curve = [old[i] for i, r in enumerate(roles) if r == 2]
    old_index = {i: n for n, i in enumerate([i for i, r in enumerate(roles) if r == 2])}
    old_edges = []
    for e in me.edges:
        a, b = e.vertices
        if a in old_index and b in old_index:
            old_edges.append((old_index[a], old_index[b]))

    inv = part.matrix_world.inverted()

    # 网格：有源就用源，没有就保留原样
    if grid:
        grid_pts = [inv @ (grid.matrix_world @ v.co) for v in grid.data.vertices]
        grid_faces = [tuple(p.vertices) for p in grid.data.polygons]
    else:
        gi = [i for i, r in enumerate(roles) if r == 1]
        grid_pts = [old[i] for i in gi]
        # 保留原面（索引映射）
        g_map = {i: n for n, i in enumerate(gi)}
        grid_faces = []
        for p in me.polygons:
            vs = list(p.vertices)
            if all(v in g_map for v in vs):
                grid_faces.append(tuple(g_map[v] for v in vs))

    # 曲线：有源就用源，没有保留旧点（用旧边）
    if curve:
        curve_pts = _curve_points(curve, inv)
        curve_edges = [(i, i + 1) for i in range(len(curve_pts) - 1)]
    else:
        curve_pts = old_curve
        curve_edges = old_edges

    verts = list(placeholder) + grid_pts + curve_pts
    g_off = len(placeholder)
    c_off = g_off + len(grid_pts)
    faces = [tuple(g_off + i for i in f) for f in grid_faces]
    edges = [(c_off + a, c_off + b) for a, b in curve_edges]

    me.clear_geometry()
    me.from_pydata(verts, edges, faces)
    me.update()

    new_roles = [0] * len(placeholder) + [1] * len(grid_pts) + [2] * len(curve_pts)
    if me.attributes.get("jet_role"):
        me.attributes.remove(me.attributes["jet_role"])
    a = me.attributes.new("jet_role", 'INT', 'POINT')
    for i, r in enumerate(new_roles):
        a.data[i].value = r
    return len(grid_pts), len(grid_faces), len(curve_pts)


class JET_OT_sync_all(bpy.types.Operator):
    bl_idname = "jet.sync_all"
    bl_label = "同步所有粒子"
    bl_description = "对每个粒子模块，用其父级下的裁剪网格和流动路径刷新内嵌几何（含副本）"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        parts = _jet_particles()
        if not parts:
            self.report({'ERROR'}, "没找到使用 %s 的粒子对象" % NG)
            return {'CANCELLED'}
        done, skipped = [], []
        for p in parts:
            grid = _sibling(p, GRID_PREFIX)
            curve = _sibling(p, CURVE_PREFIX)
            try:
                nv, nf, nc = sync_one(p, grid, curve)
                done.append("%s(网格%d/曲线%d)" % (p.name, nv, nc))
            except Exception as e:
                skipped.append("%s:%r" % (p.name, e))
        msg = "同步 %d 个：%s" % (len(done), "、".join(done))
        if skipped:
            msg += "；跳过：" + "、".join(skipped)
        self.report({'INFO'}, msg)
        return {'FINISHED'}


class JET_PT_sync:
    bl_label = "喷流同步"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        parts = _jet_particles()
        box = layout.box()
        box.label(text="共 %d 个粒子（含副本）" % len(parts), icon='INFO')
        for p in parts:
            g = _sibling(p, GRID_PREFIX)
            c = _sibling(p, CURVE_PREFIX)
            roles = [d.value for d in p.data.attributes.get("jet_role").data]
            n_emb = roles.count(1)
            n_src = len(g.data.vertices) if g else 0
            mark = 'CHECKMARK' if g and n_emb == n_src else 'ERROR'
            box.label(text="%s · 内嵌%d/源%d" % (p.name, n_emb, n_src),
                      icon=mark)
        col = layout.column(align=True)
        col.scale_y = 1.4
        col.operator("jet.sync_all", icon='FILE_REFRESH')
        layout.label(text="改完任一模块的网格/曲线后点一次", icon='INFO')


class JET_PT_sync_v3d(JET_PT_sync, bpy.types.Panel):
    bl_idname = "JET_PT_sync_v3d"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "喷流"


class JET_PT_sync_obj(JET_PT_sync, bpy.types.Panel):
    bl_idname = "JET_PT_sync_obj"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "object"

    @classmethod
    def poll(cls, context):
        return context.object is not None


classes = (JET_OT_sync_all, JET_PT_sync_v3d, JET_PT_sync_obj)


def register():
    for c in classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
