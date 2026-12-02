import bpy
# 只读探测 Blender 5.3 GN 节点接口，防"凭记忆写 socket 名"坑。
# 结果与 docs/问题记录/069 对照；若本机输出不同，以本机为准。
ng = bpy.data.node_groups.new("PROBE_TEMP", "GeometryNodeTree")

def probe(kind, props=()):
    n = ng.nodes.new(kind)
    print(f"\n== {kind}")
    print("  inputs:", [(s.name, s.bl_idname) for s in n.inputs])
    print("  outputs:", [(s.name, s.bl_idname) for s in n.outputs])
    for p in props:
        if p in n.bl_rna.properties:
            prop = n.bl_rna.properties[p]
            items = [e.identifier for e in prop.enum_items] if prop.enum_items else "-"
            print(f"  rna.{p} =", items if prop.enum_items else getattr(n, p, "?"))
    ng.nodes.remove(n)

probe("GeometryNodeMeshCube")
probe("GeometryNodeProximity", ("target_element",))
probe("GeometryNodeSampleCurve", ("mode",))
probe("GeometryNodeSampleIndex", ("data_type", "domain"))
probe("GeometryNodeDistributePointsInVolume")
probe("GeometryNodeMeshToVolume")
probe("ShaderNodeVectorMath", ("operation",))
probe("ShaderNodeMix")
probe("FunctionNodeRandomValue", ("data_type",))
probe("GeometryNodeInputSceneTime")

vm = ng.nodes.new("ShaderNodeVectorMath")
has_lerp = 'LERP' in [e.identifier for e in vm.bl_rna.properties['operation'].enum_items]
print("\nVectorMath has LERP:", has_lerp, "(False=需手搭 a+(b-a)*t)")
bpy.data.node_groups.remove(ng)
print("\nPROBE DONE（临时节点组已清理）")
