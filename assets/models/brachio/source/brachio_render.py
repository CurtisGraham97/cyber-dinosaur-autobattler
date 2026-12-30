"""Cel-shaded render, same look as the T-Rex. args: out_prefix, out.blend, scale, <shot,shot,...>_<tex|clay>, model.blend, texture_dir [, trex_base.blend for the scale shot]"""
import os
_dir = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_dir, "brachio_common.py"), encoding="utf-8-sig").read())
SHOTS, LOOK = VIEW.split("_"); SHOTS = SHOTS.split(","); MODEL, TEX = args[4], args[5]
with bpy.data.libraries.load(MODEL) as (src, dst): dst.objects = [n for n in src.objects]
bc = bpy.data.collections.new("Body"); sc = bpy.data.collections.new("Small"); stc = bpy.data.collections.new("StageC")
for c in (bc, sc, stc): S.collection.children.link(c)
for o in dst.objects: (bc if o.name.startswith("Brachiosaurus_Body") else sc).objects.link(o)
SUN = Vector((-.2, .6, -.78)).normalized()

def cel(name, tex):
    g = G(name); d = g.n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); c = lin("#b9a48a")
    if tex:
        im = {}
        for k in ("colour", "ink", "normal"):
            t = g.n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, "brachio_%s.png" % k), check_existing=True); t.image.colorspace_settings.name = "sRGB" if k == "colour" else "Non-Color"; im[k] = t.outputs[0]
        nm = g.n.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = .13; g.l.new(im["normal"], nm.inputs[1]); g.l.new(nm.outputs[0], d.inputs["Normal"]); c = im["colour"]
    s = g.n.new("ShaderNodeShaderToRGB"); g.l.new(d.outputs[0], s.inputs[0]); v = g.op("DIVIDE", s.outputs[0], 1.15)
    r = ramp(g.n, [(0, lin("#544a78")), (.2, lin("#8a7a96")), (.36, lin("#d9cdc8")), (.72, lin("#ffffff"))]); g.l.new(v, r.inputs[0]); c = g.mix(1.0, c, r.outputs[0], "MULTIPLY")
    if tex:   # ink lines drop out in full light, like a pen drawing
        k = g.mix(g.op("GREATER_THAN", v, .72), lin("#ffffff"), (.12, .12, .12, 1)); c = g.mix(g.op("MULTIPLY", im["ink"], g.op("MULTIPLY", k, .85)), c, lin("#1d1416"))
    lw = g.n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5
    q = g.n.new("ShaderNodeVectorMath"); q.operation = "DOT_PRODUCT"; g.l.new(g.nrm, q.inputs[0]); q.inputs[1].default_value = Vector((-.5, .45, .74)).normalized()
    c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", g.op("MULTIPLY", q.outputs["Value"], lw.outputs["Facing"]), .56), .8), c, lin("#f3dcb2"))
    e = g.n.new("ShaderNodeEmission"); g.l.new(c, e.inputs[0]); o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
MAT = {"M_Hide": cel("Hide", LOOK == "tex"), "M_Mouth": toon("Mouth", "#3a0d18", "#8f2734", "#c2504f", rim=None), "M_Tooth": toon("Tooth", "#a08c70", "#efe0b4", "#fffbe6", rim=None),
       "M_Claw": toon("Claw", "#4a3324", "#a87849", "#e6bd84", rim=None), "M_Eye": glow("Eye", "#ffb21f"), "M_Black": glow("Black", "#0a0709")}
lid = toon("Lid", "#3f2f2b", "#6a5040", "#86684e", rim=None)
for o in dst.objects:
    for s in o.material_slots:
        k = s.material.name.split(".")[0]; s.material = lid if o.name.startswith("Eyelid") and LOOK == "tex" else MAT[k]
body = [o for o in dst.objects if o.name.startswith("Brachiosaurus_Body")][0]
m = body.modifiers.new("sub", "SUBSURF"); m.levels = m.render_levels = 1
# stage
g = G("Stage"); v = g.shade(None, jitter=0); r = ramp(g.n, [(0, lin("#a9a08f")), (.3, lin("#ebe6d8"))]); g.l.new(v, r.inputs[0]); e = g.n.new("ShaderNodeEmission"); g.l.new(r.outputs[0], e.inputs[0]); o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0])
st = mesh("Stage", [(-150, -150, 0), (150, -150, 0), (150, 150, 0), (-150, 150, 0)], [(0, 1, 2, 3)], g.m); S.collection.objects.unlink(st); stc.objects.link(st)
wd = bpy.data.worlds.new("W"); S.world = wd; wd.use_nodes = True; W = wd.node_tree; lp = W.nodes.new("ShaderNodeLightPath"); mx = W.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
W.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); mx.inputs[6].default_value = (0, 0, 0, 1); mx.inputs[7].default_value = lin("#ebe6d8"); W.links.new(mx.outputs[2], W.nodes["Background"].inputs[0])
su = bpy.data.lights.new("Key", "SUN"); su.energy = 3.6; su.angle = 0; so = bpy.data.objects.new("Key", su); S.collection.objects.link(so); so.rotation_euler = SUN.to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 500
VIEWS = {"side": (Vector((-.1, 0, 6.2)), Vector((0, -1, .05)), 110, 158), "three": (Vector((.6, .1, 6.2)), Vector((.8, -1, .14)), 44, 56), "rear": (Vector((-.5, 0, 5.6)), Vector((-.9, -1, .2)), 46, 56),
    "head": (Vector((9.95, 0, 12.2)), Vector((.62, -1, .06)), 9, 112), "profile": (Vector((9.95, 0, 12.1)), Vector((0, -1, 0)), 40, 600), "front": (Vector((2, 0, 6.4)), Vector((1, -.3, .03)), 60, 78), "scale": (Vector((7.0, 0, 5.8)), Vector((0, -1, .05)), 150, 134), "feet": (Vector((.8, 0, 1.6)), Vector((.5, -1, .12)), 22, 78)}
S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1920, 1080, SCALE; S.view_settings.view_transform = "Standard"; S.eevee.taa_render_samples = 32
S.render.use_freestyle = True; fs = S.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(120)
while len(fs.linesets): fs.linesets.remove(fs.linesets[0])
def ink(name, th, col, neg, **k):
    ls = fs.linesets.new(name)
    if not ls.linestyle: ls.linestyle = bpy.data.linestyles.new(name)
    for a in ("silhouette", "border", "crease", "external_contour", "contour"): setattr(ls, "select_" + a, k.get(a, False))
    ls.select_by_collection = True; ls.collection = col; ls.collection_negation = neg; f = SCALE / 100
    ls.linestyle.color = (.008, .005, .006); ls.linestyle.thickness = th * f
    q = ls.linestyle.thickness_modifiers.new("Pen", "CALLIGRAPHY"); q.orientation = math.radians(55); q.thickness_min = th * .6 * f; q.thickness_max = th * 1.4 * f
if LOOK == "tex": bpy.ops.file.pack_all()
rex = []
def shoot(SHOT):
    global rex
    if SHOT == "scale":      # the T-Rex at its own size, on the same ground
        with bpy.data.libraries.load(args[6]) as (a, b): b.collections = [c for c in a.collections if c in ("Body", "Small")]
        for c, to in zip(b.collections, (bc, sc)):
            for o in list(c.objects): to.objects.link(o); o.location.x += 19.5; rex.append(o)
    tgt, dr, dist, cam.data.lens = VIEWS[SHOT]; pos = tgt + dr.normalized() * dist; cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
    while len(fs.linesets): fs.linesets.remove(fs.linesets[0])
    hd = SHOT in ("head", "profile")
    ink("Small", 2.2 if hd else 1.0, sc, "INCLUSIVE", silhouette=True, crease=True); ink("Form", 3.2 if hd else 2.4, bc, "INCLUSIVE", silhouette=True); ink("Outline", 5.5 if hd else 4.6, bc, "INCLUSIVE", contour=True)
    S.render.image_settings.file_format = "PNG"; S.render.filepath = "%s_%s.png" % (OUT, SHOT)
    if SHOT == SHOTS[0]: bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    bpy.ops.render.render(write_still=True); print("SHOT", SHOT, flush=True)
for s_ in SHOTS: shoot(s_)
print("DONE")
