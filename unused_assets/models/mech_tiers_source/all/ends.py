"""Bare and fully mechanical ends of the series, in the same preview scene. args: id"""
import bpy, os, sys, math
ID = sys.argv[-1]; D = os.path.dirname(os.path.abspath(__file__)); R = os.environ["ROOT"]
for t, p in ((0, "assets/models/%s/%s.glb"), (4, "unused_assets/models/%s_mech/%s_mech.glb")):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(D, ID + "_t1", "anim.blend")); A = bpy.data.objects[ID + "_t1Mech_Body"]; arm = A.parent; cm = list(A.data.materials); old = set(bpy.data.objects)
    acts = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=os.path.join(R, p % (ID, ID)), bone_heuristic="BLENDER"); n = [o for o in bpy.data.objects if o not in old]; o = [o for o in n if o.type == "MESH" and o.vertex_groups][0]; k = len(o.data.materials); nf = [i for i, m in enumerate(cm) if m.name.startswith("C_Mech_Hide")][0]
    W = o.matrix_world.copy(); o.parent = arm; o.matrix_world = W; [setattr(m, "object", arm) for m in o.modifiers if m.type == "ARMATURE"]
    for i in range(k): o.data.materials[i] = cm[i + (nf if t else 0)]
    for q in n:
        if q is not o: bpy.data.objects.remove(q)
    for a in set(bpy.data.actions) - acts: bpy.data.actions.remove(a)
    for q in [q for q in bpy.data.objects if q.name.startswith(ID + "_t") or "_tier" in q.name]: bpy.data.objects.remove(q)
    for c in list(o.users_collection): c.objects.unlink(o)
    bpy.data.collections["Body"].objects.link(o); o.name = "%s_t%dMech_Body" % (ID, t); w = os.path.join(D, "%s_t%d" % (ID, t)); os.makedirs(w, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(w, "anim.blend"), copy=True); print("CHK", ID, t, k)
