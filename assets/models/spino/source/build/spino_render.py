"""Cel-shaded render of the built T-Rex. args: out.png, out.blend, scale, <side|three|head>_<tex|clay>"""
import os
_dir = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_dir, "trex_v2.py"), encoding="utf-8-sig").read().split("HIDE = skin_mat()")[0])
POSE, SHOT, LOOK = VIEW.split("_"); TEX = os.path.join(_dir, "spino_tex")
with bpy.data.libraries.load(os.path.join(_dir, os.environ.get("MODEL", "spino_rig.blend"))) as (src, dst): dst.objects = [n for n in src.objects if not n.startswith("Shape_")]
bc = bpy.data.collections.new("Body"); sc = bpy.data.collections.new("Small"); stc = bpy.data.collections.new("StageC")
for c in (bc, sc, stc): S.collection.children.link(c)
import sys; sys.path.insert(0, _dir); from spino_pose import pose
rig = ([o for o in dst.objects if o.type == "ARMATURE"] or [None])[0]
if rig: S.collection.objects.link(rig); pose(rig, POSE)
dst.objects = [o for o in dst.objects if o.type == "MESH"]
for o in dst.objects: (bc if o.name.startswith("Spino_Body") else sc).objects.link(o)
SUN = Vector((-.2, .6, -.78)).normalized()

def cel(name, tex):
    g = G(name); d = g.n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); c = lin("#b9a48a")
    if tex:
        im = {}
        for k in ("colour", "ink", "normal"):
            t = g.n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, "spino_%s.png" % k), check_existing=True); t.image.colorspace_settings.name = "sRGB" if k == "colour" else "Non-Color"; im[k] = t.outputs[0]
        nm = g.n.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = .13; g.l.new(im["normal"], nm.inputs[1]); g.l.new(nm.outputs[0], d.inputs["Normal"]); c = im["colour"]
    s = g.n.new("ShaderNodeShaderToRGB"); g.l.new(d.outputs[0], s.inputs[0]); v = g.op("DIVIDE", s.outputs[0], 1.15)
    r = ramp(g.n, [(0, lin("#544a78")), (.2, lin("#8a7a96")), (.36, lin("#d9cdc8")), (.72, lin("#ffffff"))]); g.l.new(v, r.inputs[0]); c = g.mix(1.0, c, r.outputs[0], "MULTIPLY")
    if tex:   # ink lines drop out in full light, like a pen drawing
        k = g.mix(g.op("GREATER_THAN", v, .72), lin("#ffffff"), (.12, .12, .12, 1)); c = g.mix(g.op("MULTIPLY", im["ink"], g.op("MULTIPLY", k, .85)), c, lin("#1d1416"))
    lw = g.n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5
    q = g.n.new("ShaderNodeVectorMath"); q.operation = "DOT_PRODUCT"; g.l.new(g.nrm, q.inputs[0]); q.inputs[1].default_value = Vector((-.5, .45, .74)).normalized()
    c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", g.op("MULTIPLY", q.outputs["Value"], lw.outputs["Facing"]), .56), .8), c, lin("#f3dcb2"))
    e = g.n.new("ShaderNodeEmission"); g.l.new(c, e.inputs[0]); o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
MAT = {"M_Hide": cel("Hide", LOOK == "tex"), "M_Mouth": toon("Mouth", "#3a0d18", "#8f2734", "#c2504f", rim=None), "M_Tongue": toon("Tongue", "#6d1f33", "#b4495a", "#dc7f80", rim=None), "M_Tooth": toon("Tooth", "#a08c70", "#efe0b4", "#fffbe6", rim=None),
       "M_Claw": toon("Claw", "#1d1a1c", "#3d3836", "#7a7068", rim=None), "M_Quill": toon("Quill", "#191d22", "#2e3a3a", "#4c5f58", rim=None), "M_Eye": glow("Eye", "#ffb21f"), "M_Black": glow("Black", "#0a0709")}
lid = toon("Lid", "#3f2f2b", "#6a5040", "#86684e", rim=None)
for o in dst.objects:
    for s in o.material_slots:
        k = s.material.name.split(".")[0]; s.material = lid if o.name.startswith("Eyelid") and LOOK == "tex" else MAT[k]
body = [o for o in dst.objects if o.name.startswith("Spino_Body")][0]
m = body.modifiers.new("sub", "SUBSURF"); m.levels = m.render_levels = 1
# stage
g = G("Stage"); v = g.shade(None, jitter=0); r = ramp(g.n, [(0, lin("#a9a08f")), (.3, lin("#ebe6d8"))]); g.l.new(v, r.inputs[0]); e = g.n.new("ShaderNodeEmission"); g.l.new(r.outputs[0], e.inputs[0]); o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0])
st = mesh("Stage", [(-150, -150, 0), (150, -150, 0), (150, 150, 0), (-150, 150, 0)], [(0, 1, 2, 3)], g.m); S.collection.objects.unlink(st); stc.objects.link(st)
wd = bpy.data.worlds.new("W"); S.world = wd; wd.use_nodes = True; W = wd.node_tree; lp = W.nodes.new("ShaderNodeLightPath"); mx = W.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
W.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); mx.inputs[6].default_value = (0, 0, 0, 1); mx.inputs[7].default_value = lin("#ebe6d8"); W.links.new(mx.outputs[2], W.nodes["Background"].inputs[0])
su = bpy.data.lights.new("Key", "SUN"); su.energy = 3.6; su.angle = 0; so = bpy.data.objects.new("Key", su); S.collection.objects.link(so); so.rotation_euler = SUN.to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 500
tgt, dr, dist, cam.data.lens = {"side": (Vector((-1.25, 0, 2.55)), Vector((0, -1, .03)), 60, 138), "three": (Vector((-.2, .1, 2.5)), Vector((.8, -1, .14)), 25, 66), "head": (Vector((4.6, 0, 3.2)), Vector((.62, -1, .1)), 10.5, 100), "front": (Vector((4.7, 0, 3.15)), Vector((1, -.32, .05)), 9, 100), "profile": (Vector((4.6, 0, 3.2)), Vector((0, -1, 0)), 48, 500)}[SHOT]
bpy.context.view_layer.update()
if rig and SHOT in ("head", "front", "profile"): hb = rig.pose.bones["head"]; tgt = hb.matrix @ hb.bone.matrix_local.inverted() @ tgt      # follow the head
pos = tgt + dr.normalized() * dist; cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1920, 1080, SCALE; S.view_settings.view_transform = "Standard"; S.eevee.taa_render_samples = 32
S.render.use_freestyle = os.environ.get("INK","1") == "1"; fs = S.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(120)
while len(fs.linesets): fs.linesets.remove(fs.linesets[0])
def ink(name, th, col, neg, **k):
    ls = fs.linesets.new(name)
    if not ls.linestyle: ls.linestyle = bpy.data.linestyles.new(name)
    for a in ("silhouette", "border", "crease", "external_contour", "contour"): setattr(ls, "select_" + a, k.get(a, False))
    ls.select_by_collection = True; ls.collection = col; ls.collection_negation = neg; f = SCALE / 100
    ls.linestyle.color = (.008, .005, .006); ls.linestyle.thickness = th * f
    q = ls.linestyle.thickness_modifiers.new("Pen", "CALLIGRAPHY"); q.orientation = math.radians(55); q.thickness_min = th * .6 * f; q.thickness_max = th * 1.4 * f
hd = SHOT in ("head", "profile", "front")
ink("Small", 2.2 if hd else 1.0, sc, "INCLUSIVE", silhouette=True, crease=True); ink("Form", 3.2 if hd else 2.4, bc, "INCLUSIVE", silhouette=True); ink("Outline", 5.5 if hd else 4.6, bc, "INCLUSIVE", contour=True)
S.render.image_settings.file_format = "PNG"; S.render.filepath = OUT
if os.environ.get("SAVE"):
    S.render.filepath = "//render_"; S.render.resolution_percentage = 100; S.render.fps = 30; S.frame_start, S.frame_end = 1, 60
    bpy.ops.object.select_all(action="DESELECT"); rig.show_in_front = True; bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["SAVE"]); print("SAVED"); sys.exit(0)

bpy.ops.render.render(write_still=True); print("DONE")
