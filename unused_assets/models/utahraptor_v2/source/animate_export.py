"""Writes the six game clips onto a rigged dinosaur, bakes them to the deform bones and exports the .glb.
blender --background --factory-startup --python animate_export.py -- <species> <rig.blend> <texture dir> <out_source.blend> <out.glb>"""
import bpy, math, sys, os
import numpy as np
from mathutils import Matrix, Vector, Quaternion
SPECIES, SRC, TEX, OUT, GLB = sys.argv[-5:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CFG = __import__("clips_" + SPECIES); FPS = 30; pi = math.pi
bpy.ops.wm.open_mainfile(filepath=SRC); S = bpy.context.scene; S.render.fps = FPS
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones; body = next(o for o in bpy.data.objects if o.name.endswith("_Body")); meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Shape_")]
DRIVEN = {n + t for n in ("thigh_", "shin_", "foot_", "toes_", "mch_foot_") for t in "LR"}; FOUR = "ctrl_hand_L" in pb
if FOUR: DRIVEN |= {n + t for n in ("arm_", "forearm_", "hand_", "mch_hand_") for t in "LR"}      # four-legged rigs walk on their hands
CTRL = [p.name for p in pb if p.name not in DRIVEN]
class Pose(dict):
    """world-axis degrees added up per bone: pitch + = nose down, yaw + = left, roll + = left side up"""
    def add(s, b, p=0, y=0, r=0, m=(0, 0, 0)):
        if b in pb: q = s.setdefault(b, [0] * 6); q[:] = [a + c for a, c in zip(q, (p, y, r, *m))]
def apply(P):
    for n in CTRL:
        b = pb[n]; p, y, r, *m = P.get(n, [0] * 6); M = b.bone.matrix_local.to_3x3()
        R = Matrix.Rotation(math.radians(y), 3, "Z") @ Matrix.Rotation(math.radians(p), 3, "Y") @ Matrix.Rotation(math.radians(r), 3, "X"); b.rotation_quaternion = (M.inverted() @ R @ M).to_quaternion(); b.location = M.inverted() @ Vector(m)
def lowest():
    dg = bpy.context.evaluated_depsgraph_get(); lo = 9
    for o in meshes: e = o.evaluated_get(dg); m = e.to_mesh(); a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", a); lo = min(lo, a[2::3].min()); e.to_mesh_clear()
    return lo
toes = {}      # rest-pose vertices of each foot, for keeping toes out of the floor
for o in meshes:
    g = {x.index: x.name for x in o.vertex_groups}
    for v in o.data.vertices:
        for x in v.groups:
            if x.weight > .5 and g[x.group][:-2] in (("toes", "foot", "hand") if FOUR else ("toes", "foot")): toes.setdefault(g[x.group], []).append((*v.co, 1))
toes = {k: np.array(v).T for k, v in toes.items()}
def plant():
    for s_ in "LR":
      for ctl, ns in (("ctrl_foot_", ("toes_", "foot_")), ("ctrl_hand_", ("hand_",)))[:2 if FOUR else 1]:
        lo = min((np.array(pb[n + s_].matrix @ pb[n + s_].bone.matrix_local.inverted())[2] @ toes[n + s_]).min() for n in ns)
        if lo < -.0005: c = pb[ctl + s_]; c.location += c.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, -lo))
    bpy.context.view_layer.update()
deform = [b.name for b in arm.data.bones if b.use_deform]; keep = deform + ["mount_weapon"]
baked = {}; prevq = {}
if arm.animation_data is None: arm.animation_data_create()
for name, N, loop in CFG.CLIPS:
    act = bpy.data.actions.new("ctrl_" + name); act.use_fake_user = True; arm.animation_data.action = act; frames = []; prevq.clear(); last = {}
    for f in range(N + 1):
        t = f / N; P = Pose(); CFG.base(P)
        if not loop: CFG.clip("idle", P, 0.0, 0.0)      # one-shot clips leave from and return to the first idle frame
        CFG.clip(name, P, 0.0 if loop and f == N else t, t * N / FPS); apply(P); bpy.context.view_layer.update()
        g = CFG.ground(name, t)      # settle a falling body onto the floor
        if name != "death": plant()
        else:
            lo = lowest(); pb["root"].location += pb["root"].bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, -lo * (g if lo > 0 else 1))); bpy.context.view_layer.update()
        if f % 2 == 0 or f == N:
            for n in CTRL: b = pb[n]; q = b.rotation_quaternion; q.negate() if n in last and q.dot(last[n]) < 0 else None; b.rotation_quaternion = q; last[n] = q.copy(); b.keyframe_insert("rotation_quaternion", frame=f + 1); b.keyframe_insert("location", frame=f + 1)
        row = {}
        for n in keep:      # local transforms with the control bones taken out of the chain
            b = pb[n]; par = b.bone.parent; par = par if par and par.name in keep else None
            L = (arm.pose.bones[par.name].matrix.inverted() @ b.matrix) if par else b.matrix; R = (par.matrix_local.inverted() @ b.bone.matrix_local) if par else b.bone.matrix_local
            l, q, _ = (R.inverted() @ L).decompose()
            if n in prevq and q.dot(prevq[n]) < 0: q.negate()
            prevq[n] = q.copy(); row[n] = (l, q)
        frames.append(row)
    baked[name] = frames; print("STEP clip %s %d frames" % (name, N))
    if name == "death":
        dg = bpy.context.evaluated_depsgraph_get(); out = {}
        for o in meshes:
            e = o.evaluated_get(dg); m = e.to_mesh(); g = {x.index: x.name for x in o.vertex_groups}
            for v in m.vertices:
                for x in v.groups:
                    if x.weight > .5: k = g[x.group]; out[k] = min(out.get(k, 9), v.co.z)
            e.to_mesh_clear()
        print("STEP death clearance", {k: round(v, 2) for k, v in sorted(out.items(), key=lambda q: q[1])})
def lin(h): return [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)] + [1]
def img(n, data=False): i = bpy.data.images.load(os.path.join(TEX, n), check_existing=True); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i
def inked(colour, ink, k, out):      # draw the pen lines into the colour map so the look survives in any engine
    a = img(colour); b = img(ink, True); w, h = a.size; p = np.empty(w * h * 4, np.float32); q = p.copy(); a.pixels.foreach_get(p); b.pixels.foreach_get(q); p = p.reshape(-1, 4); m = q.reshape(-1, 4)[:, :1] * k
    p[:, :3] = p[:, :3] * (1 - m) + np.array([.114, .078, .086], np.float32) * m; o = bpy.data.images.new(out, w, h); o.pixels.foreach_set(p.ravel()); o.filepath_raw = os.path.join(TEX, out + ".png"); o.file_format = "PNG"; o.save(); return o
MATS = CFG.materials(img, inked)
for m in bpy.data.materials:
    if m.name not in MATS: continue
    c, nrm, two = MATS[m.name]; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); p = n.new("ShaderNodeBsdfPrincipled"); o = n.new("ShaderNodeOutputMaterial"); l.new(p.outputs[0], o.inputs[0]); p.inputs["Roughness"].default_value = 1; p.inputs["Specular IOR Level"].default_value = 0; m.use_backface_culling = not two
    if isinstance(c, str): p.inputs["Base Color"].default_value = lin(c)
    else: q = n.new("ShaderNodeTexImage"); q.image = c; l.new(q.outputs[0], p.inputs["Base Color"])
    if nrm: q = n.new("ShaderNodeTexImage"); q.image = nrm; k = n.new("ShaderNodeNormalMap"); k.inputs[0].default_value = .4; l.new(q.outputs[0], k.inputs[1]); l.new(k.outputs[0], p.inputs["Normal"])
bpy.ops.file.pack_all()
arm.animation_data.action = bpy.data.actions["ctrl_idle"]; S.frame_start, S.frame_end = 1, CFG.CLIPS[0][1]
bpy.ops.wm.save_as_mainfile(filepath=OUT)
# ---- game version: deform bones + mount_weapon, one mesh, one set of plain materials ----
arm.animation_data_clear()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for b in pb:
    for c in list(b.constraints): b.constraints.remove(c)
    b.custom_shape = None; b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
bpy.context.view_layer.objects.active = arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT"); eb = arm.data.edit_bones
for b in list(eb):
    if b.name not in keep: eb.remove(b)
bpy.ops.object.mode_set(mode="OBJECT")
def only(*o): bpy.ops.object.select_all(action="DESELECT"); [x.select_set(True) for x in o]; bpy.context.view_layer.objects.active = o[-1]
for o in meshes:
    if o.name.startswith(("Eye", "Pupil")): only(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = .16; bpy.ops.object.modifier_move_to_index(modifier="d", index=0); bpy.ops.object.modifier_apply(modifier="d")
only(*[o for o in meshes if o is not body], body); bpy.ops.object.join(); body.name = body.data.name = SPECIES; arm.name = arm.data.name = SPECIES + "_rig"
bpy.ops.object.material_slot_remove_unused()
arm.animation_data_create()
for name, N, loop in CFG.CLIPS:
    a = bpy.data.actions.new(name); a.use_fake_user = True; arm.animation_data.action = a
    for f, row in enumerate(baked[name]):
        for n, (l, q) in row.items(): b = pb[n]; b.rotation_mode = "QUATERNION"; b.location, b.rotation_quaternion = l, q; b.keyframe_insert("location", frame=f); b.keyframe_insert("rotation_quaternion", frame=f)
arm.animation_data.action = bpy.data.actions["idle"]; S.frame_set(0); only(body, arm)
os.makedirs(os.path.dirname(GLB), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=GLB, use_selection=True, export_yup=True, export_def_bones=False, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True, export_apply=False, export_tangents=True, export_image_format="AUTO")
print("STEP glb %d tris, %d bones, %.1f MB; DONE" % (sum(len(p.vertices) - 2 for p in body.data.polygons), len(arm.data.bones), os.path.getsize(GLB) / 1e6))
