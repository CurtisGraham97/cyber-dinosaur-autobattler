"""Export the game .glb. args: in.blend tex_dir out.glb"""
import bpy, os, sys, tempfile
import numpy as np
SRC, TEX, OUT = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=SRC); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
parts = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]; body = max(parts, key=lambda o: len(o.data.vertices)) if not bpy.data.objects.get("TRex_Body") else bpy.data.objects["TRex_Body"]
SP = body.name.startswith("Spino"); C = {"Mouth": "#8f2734", "Tongue": "#b4495a", "Tooth": "#efe0b4", "Claw": "#a87849", "Eye": "#ff9a1f", "Hot": "#ffe08a", "Black": "#0a0709", "Hide": None}
def lin(h): return [(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))] + [1]
def img(n): im = bpy.data.images.load(os.path.join(TEX, n), check_existing=False); im.scale(2048, 2048); a = np.empty(2048 * 2048 * 4, np.float32); im.pixels.foreach_get(a); return im, a.reshape(-1, 4)
PRE = [f for f in os.listdir(TEX) if f.endswith("_colour.png")][0][:-10]; col, a = img(PRE + "colour.png"); ink, b = img(PRE + "ink.png"); k = np.clip(b[:, :1], 0, 1) * .7; a[:, :3] = a[:, :3] * (1 - k) + np.array([[.114, .078, .086]]) * k      # drawn scale lines go into the colour map
def save(im, a, n): im.pixels.foreach_set(a.ravel()); im.filepath_raw = os.path.join(tempfile.mkdtemp(), n); im.file_format = "PNG"; im.save(); return im
save(col, a, "colour.png"); nor, c = img(PRE + "normal.png"); save(nor, c, "normal.png"); nor.colorspace_settings.name = "Non-Color"
mats = {}
for k_, h in C.items():
    m = bpy.data.materials.new("Dino_" + k_); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; p = n["Principled BSDF"]; p.inputs["Roughness"].default_value = .9; mats[k_] = m
    p.inputs["Roughness"].default_value = .5; p.inputs["Metallic"].default_value = .25
    if h: p.inputs["Base Color"].default_value = lin(h); p.inputs["Emission Color"].default_value = lin(h); p.inputs["Emission Strength"].default_value = 1.5
    else:
        t = n.new("ShaderNodeTexImage"); t.image = col; l.new(t.outputs[0], p.inputs["Base Color"]); q = n.new("ShaderNodeTexImage"); q.image = nor; f = n.new("ShaderNodeNormalMap"); f.inputs[0].default_value = .5; l.new(q.outputs[0], f.inputs[1]); l.new(f.outputs[0], p.inputs["Normal"])
arm.animation_data.action = None
for p in arm.pose.bones: p.matrix_basis.identity()
bpy.ops.object.select_all(action="DESELECT")
for o in parts:
    for s in o.material_slots: s.material = mats[[k for k in C if s.material.name.replace("M_", "").startswith(k)][0]]
    for m in [m for m in o.modifiers if m.type == "SUBSURF"]: o.modifiers.remove(m)
    if o.name.startswith(("Eye", "Pupil")) and len(o.data.polygons) > 1000:
        o.data = o.data.copy(); m = o.modifiers.new("d", "DECIMATE"); m.ratio = .1; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_move_to_index(modifier="d", index=0); bpy.ops.object.modifier_apply(modifier="d")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); name = os.path.splitext(os.path.basename(OUT))[0]; body.name = body.data.name = name; arm.select_set(True)
arm.data.bones["mount_weapon"].use_deform = True      # weightless; flagged only so the exporter keeps it
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_yup=True, export_def_bones=True, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_frame_range=False, export_anim_slide_to_zero=True, export_apply=False, export_tangents=True)
# ---- spec check: re-import into an empty scene ----
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=OUT, bone_heuristic="BLENDER")
ar = [o for o in bpy.data.objects if o.type == "ARMATURE"]; ms = [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups]; V = np.array([(o.matrix_world @ v.co)[:] for o in ms for v in o.data.vertices])
print("CHK reimport armatures %d meshes %d tris %d bones %d | min %s max %s | MB %.1f" % (len(ar), len(ms), sum(len(p.vertices) - 2 for o in ms for p in o.data.polygons), len(ar[0].data.bones), V.min(0).round(2), V.max(0).round(2), os.path.getsize(OUT) / 1e6))
print("CHK clips", {x.name: round((x.frame_range[1] - x.frame_range[0]) / 30, 2) for x in bpy.data.actions}, "| mount parent", ar[0].data.bones["mount_weapon"].parent.name, "deform list", len(ar[0].data.bones), "| images", [(i.name, i.size[0]) for i in bpy.data.images])
