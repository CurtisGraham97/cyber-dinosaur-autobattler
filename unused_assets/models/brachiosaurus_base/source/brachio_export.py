"""Game-ready GLB: one mesh, ink lines multiplied into a 2048 colour map. args: model.blend, texture_dir, out.glb"""
import bpy, sys, os, numpy as np, tempfile
M, T, OUT = sys.argv[sys.argv.index("--") + 1:][:3]
bpy.ops.wm.open_mainfile(filepath=M)
def load(n, cs): i = bpy.data.images.load(os.path.join(T, "brachio_%s.png" % n)); i.colorspace_settings.name = cs; return i
def px(i): a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(-1, 4)
col, ink, nrm = load("colour", "sRGB"), load("ink", "Non-Color"), load("normal", "Non-Color")
c, k = px(col), px(ink)[:, :1] * .7; c[:, :3] = c[:, :3] * (1 - k) + np.array([.114, .078, .086], np.float32) * k; c[:, 3] = 1
tmp = tempfile.mkdtemp(); col.pixels.foreach_set(c.ravel()); imgs = []
for i, n in ((col, "brachio_colour_inked"), (nrm, "brachio_normal")):
    i.scale(2048, 2048); i.filepath_raw = os.path.join(tmp, n + ".png"); i.file_format = "PNG"; i.save(); j = bpy.data.images.load(i.filepath_raw); j.colorspace_settings.name = "sRGB" if i is col else "Non-Color"; imgs.append(j)
def mat(name, rgb=None, rough=.9):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; p = n["Principled BSDF"]; p.inputs["Roughness"].default_value = rough
    if rgb: p.inputs["Base Color"].default_value = (*[((int(rgb[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)], 1); return m
    a = n.new("ShaderNodeTexImage"); a.image = imgs[0]; l.new(a.outputs[0], p.inputs["Base Color"]); b = n.new("ShaderNodeTexImage"); b.image = imgs[1]; q = n.new("ShaderNodeNormalMap"); q.inputs[0].default_value = .4; l.new(b.outputs[0], q.inputs[1]); l.new(q.outputs[0], p.inputs["Normal"]); return m
R = {"M_Hide": mat("Hide"), "M_Claw": mat("Nails", "d9ad78"), "M_Eye": mat("Eye", "ffb21f", .4), "M_Black": mat("Pupil", "0a0709", .4)}
obs = [o for o in bpy.data.objects if o.type == "MESH"]
for o in obs:
    for s in o.material_slots: s.material = R[s.material.name.split(".")[0]]
bpy.ops.object.select_all(action="DESELECT"); body = [o for o in obs if o.name.startswith("Brachio")][0]
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); body.name = body.data.name = "Brachiosaurus"
for a in ("spine", "height", "limb"):
    if a in body.data.attributes: body.data.attributes.remove(body.data.attributes[a])
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=OUT)      # read it back
for o in bpy.data.objects:
    if o.type == "MESH": v = np.array([o.matrix_world @ q.co for q in o.data.vertices]); print("CHECK", o.name, "size", (v.max(0) - v.min(0)).round(2), "min", v.min(0).round(3), "tris", len(o.data.polygons), [m.name for m in o.data.materials], "uv", len(o.data.uv_layers), [(i.name, tuple(i.size)) for i in bpy.data.images])