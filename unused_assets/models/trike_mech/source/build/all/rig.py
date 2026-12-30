"""Mechanical body on the dinosaur's own animated skeleton. args: id"""
import bpy, os, sys, math
import numpy as np
from mathutils import Vector
ID = sys.argv[-1]; D = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(D); W = os.path.join(D, ID); TEX = os.path.join(W, "tex")
bpy.ops.wm.open_mainfile(filepath=os.path.join(UP, "mech_anim.blend")); S = bpy.context.scene
_c = open(os.path.join(UP, "trex_concept.py"), encoding="utf-8-sig").read(); exec("def lin" + _c.split("def lin")[1].split("def toon")[0])
exec("class G:" + open(os.path.join(UP, "trex_v2.py"), encoding="utf-8-sig").read().split("class G:")[1].split("FIRE = ")[0])
_r = open(os.path.join(UP, "mech_rig.py"), encoding="utf-8-sig").read(); exec("def glow" + _r.split("def glow")[1].split("for o in [o for o")[0]); exec("def cel():" + _r.split("def cel():")[1].split("for i, m in enumerate")[0])
for o in list(bpy.data.objects):
    if o.type in ("MESH", "ARMATURE") and not o.name.startswith("Stage"): bpy.data.objects.remove(o)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
bpy.ops.outliner.orphans_purge(do_recursive=True); S.render.fps = 30
bpy.ops.import_scene.gltf(filepath=os.path.join(os.environ["MODELS"], ID, ID + ".glb"), bone_heuristic="BLENDER"); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; arm.name = arm.data.name = ID + "_mech_rig"
old = [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups]
def low(objs):
    dg = bpy.context.evaluated_depsgraph_get(); z = []
    for o in objs: e = o.evaluated_get(dg); c = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", c); c = c.reshape(-1, 3); M = np.array(e.matrix_world); z.append((c @ M[2, :3] + M[2, 3]).min())
    return min(z)
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
acts = [a for a in bpy.data.actions]; LOW = {}
for a in acts:
    a.use_fake_user = True; arm.animation_data.action = a
    for f in range(0, int(round(a.frame_range[1])) + 1, 3): S.frame_set(f); LOW[a.name, f] = low(old)
for o in [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Stage")]: bpy.data.objects.remove(o)
with bpy.data.libraries.load(os.path.join(W, "model.blend")) as (a, b): b.objects = [ID + "Mech_Body"]
ob = b.objects[0]; bpy.data.collections["Body"].objects.link(ob); ob.matrix_world.identity(); ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted(); ob.modifiers.new("Rig", "ARMATURE").object = arm
miss = [g.name for g in ob.vertex_groups if g.name not in arm.data.bones]; assert not miss, miss
for i, m in enumerate((cel(), glow("M_Eye", "#ff9a1f"), glow("M_Hot", "#ffe08a"))): m.name = ("M_Hide", "M_Eye", "M_Hot")[i]; ob.data.materials[i] = m
V = np.array([v.co[:] for v in ob.data.vertices]); S["lo"], S["hi"] = V.min(0).tolist(), V.max(0).tolist(); L = float(np.ptp(V, 0).max())
for a in acts:
    arm.animation_data.action = a; n = int(round(a.frame_range[1])); d = []
    for f in range(0, n + 1, 3): S.frame_set(f); d.append((low([ob]) - LOW[a.name, f], low([ob])))
    print("CHK %-7s %-7s lowest %.3f, versus the original %+.3f m (%.1f%% of length)" % (ID, a.name, min(x[1] for x in d), min(x[0] for x in d), 100 * min(x[0] for x in d) / L))
arm.animation_data.action = bpy.data.actions["idle"]; S.frame_set(0); S.frame_start, S.frame_end = 0, 90; S.camera.data.clip_start = .01
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, "anim.blend")); print("STEP rigged", ID, "tris", sum(len(p.vertices) - 2 for p in ob.data.polygons), [a.name for a in acts])
