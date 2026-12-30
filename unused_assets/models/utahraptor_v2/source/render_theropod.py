"""Applies the shared cel/ink look to a rigged spec_<id>.py biped and renders one view.
blender --background --factory-startup --python render_theropod.py -- <out.png> <out.blend> <percent> <view> <anim.blend> <texture dir> <id> <clip>@<frame>
views: side three head profile front rear foot scale"""
import os
_dir = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_dir, "dino_toolkit.py"), encoding="utf-8-sig").read())
SHOT, MODEL, TEX = VIEW, args[4], args[5]; ID, POSE = args[6], args[7]; import sys; sys.path.insert(0, _dir); SPEC = __import__("spec_" + ID)      # POSE is <clip>@<frame>
def take(path, skip=()):
    with bpy.data.libraries.load(path) as (src, dst): dst.objects = [n for n in src.objects if n not in skip]
    return list(dst.objects)
bc, fc, sc, stc = (bpy.data.collections.new(n) for n in ("Body", "Feathers", "Small", "StageC"))
for c in (bc, fc, sc, stc): S.collection.children.link(c)
objs = [o for o in take(MODEL) if not o.name.startswith(("Shape_", "Uncut"))]; rig = next((o for o in objs if o.type == "ARMATURE"), None); objs = [o for o in objs if o.type == "MESH"]
if rig:
    S.collection.objects.link(rig)
    if POSE == "rest": pass
    else:
     with bpy.data.libraries.load(MODEL) as (src, dst): dst.actions = ["ctrl_" + POSE.split("@")[0]]
     rig.animation_data.action = dst.actions[0]; rig.animation_data.action_slot = dst.actions[0].slots[0]; S.frame_set(int(POSE.split("@")[1])); bpy.context.view_layer.update()
for o in objs: (bc if "_Body" in o.name else fc if o.name.startswith("Utahraptor_") else sc).objects.link(o)
def cel(name, colour, ink=None, normal=None, back=False):
    g = G(name); d = g.n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
    def tex(k, srgb=False): t = g.n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, ID + "_%s.png" % k), check_existing=True); t.image.colorspace_settings.name = "sRGB" if srgb else "Non-Color"; return t.outputs[0]
    c = tex(colour, True)
    if normal: nm = g.n.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = .13; g.l.new(tex(normal), nm.inputs[1]); g.l.new(nm.outputs[0], d.inputs["Normal"])
    if back: c = g.mix(g.op("MULTIPLY", g.geo.outputs["Backfacing"], .75), c, lin("#3a3036"))      # undersides of the vanes are dark
    s = g.n.new("ShaderNodeShaderToRGB"); g.l.new(d.outputs[0], s.inputs[0]); v = g.op("DIVIDE", s.outputs[0], 1.15)
    r = ramp(g.n, [(0, lin("#544a78")), (.2, lin("#8a7a96")), (.36, lin("#d9cdc8")), (.72, lin("#ffffff"))]); g.l.new(v, r.inputs[0]); c = g.mix(1.0, c, r.outputs[0], "MULTIPLY")
    if ink: k = g.mix(g.op("GREATER_THAN", v, .72), lin("#ffffff"), (.35, .35, .35, 1)); c = g.mix(g.op("MULTIPLY", tex(ink), g.op("MULTIPLY", k, .85)), c, lin("#1d1416"))
    if not back:
        lw = g.n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; q = g.n.new("ShaderNodeVectorMath"); q.operation = "DOT_PRODUCT"; g.l.new(g.nrm, q.inputs[0]); q.inputs[1].default_value = Vector((-.5, .45, .74)).normalized()
        c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", g.op("MULTIPLY", q.outputs["Value"], lw.outputs["Facing"]), .56), .8), c, lin("#f3dcb2"))
    e = g.n.new("ShaderNodeEmission"); g.l.new(c, e.inputs[0]); o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
MAT = {"M_Hide": cel("Utahraptor_Hide", "colour", "ink", "normal"), }
def shades(h): c = [int(h[i:i + 2], 16) for i in (1, 3, 5)]; f = lambda k, w=0: "#%02x%02x%02x" % tuple(int(min(255, v * k + w)) for v in c); return f(.45), f(1), f(1.15, 26)
for k, v in SPEC.FLAT.items(): MAT[k] = glow(ID + k, v) if k in ("M_Eye", "M_Black") else toon(ID + k, *shades(v), rim=None)
for o in objs:
    for s in o.material_slots: s.material = MAT[s.material.name.split(".")[0]]
    if "_Body" in o.name: m = o.modifiers.new("sub", "SUBSURF"); m.levels = m.render_levels = 1
if SHOT == "scale":      # T-Rex and Utahraptor nose to tail on one ground line
    for o in take(args[6], ("Cam", "Key", "Stage")): (bc if o.name.startswith("TRex_Body") else sc).objects.link(o); o.location.x += 2.95
    for o in objs: o.location.x -= 6.7
g = G("Stage"); v = g.shade(None, jitter=0); r = ramp(g.n, [(0, lin("#a9a08f")), (.3, lin("#ebe6d8"))]); g.l.new(v, r.inputs[0]); e = g.n.new("ShaderNodeEmission"); g.l.new(r.outputs[0], e.inputs[0]); o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0])
st = mesh("Stage", [(-150, -150, 0), (150, -150, 0), (150, 150, 0), (-150, 150, 0)], [(0, 1, 2, 3)], g.m); S.collection.objects.unlink(st); stc.objects.link(st)
wd = bpy.data.worlds.new("W"); S.world = wd; wd.use_nodes = True; W = wd.node_tree; lp = W.nodes.new("ShaderNodeLightPath"); mx = W.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
W.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); mx.inputs[6].default_value = (0, 0, 0, 1); mx.inputs[7].default_value = lin("#ebe6d8"); W.links.new(mx.outputs[2], W.nodes["Background"].inputs[0])
su = bpy.data.lights.new("Key", "SUN"); su.energy = 3.6; su.angle = 0; so = bpy.data.objects.new("Key", su); S.collection.objects.link(so); so.rotation_euler = Vector((-.2, .6, -.78)).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 500
tgt, dr, dist, cam.data.lens = {"side": ((-.7, 0, 1.25), (0, -1, .05), 60, 345), "three": ((-.05, 0, 1.22), (.8, -1, .14), 20, 128), "head": ((1.42, 0, 2.2), (.62, -1, .06), 9, 190), "profile": ((1.42, 0, 2.2), (0, -1, 0), 40, 850),
                                "front": ((.1, .1, 1.24), (1, -.45, .06), 14, 98), "rear": ((-.55, 0, 1.35), (-.75, -.8, .75), 20, 106), "foot": ((-.1, 0, .3), (.75, -1, .25), 9, 200), "scale": ((-.65, 0, 1.9), (0, -1, .04), 120, 214)}[SHOT]
F = SPEC.G * (1.09 if ID == "dilo" else getattr(SPEC, "VIEWF", 1.0)); tgt = Vector(tgt) * F + Vector((getattr(SPEC, "VIEWX", 0) + (.7 if ID == "trike" and SHOT == "side" else 0), 0, 0)); dist *= F * (getattr(SPEC, "HEADF", 1) / getattr(SPEC, "VIEWF", 1) if SHOT in ("head", "profile") else 1)
if rig and SHOT in ("head", "profile"): hb = rig.pose.bones["head"]; tgt = (hb.head + hb.tail) / 2      # follow the head
if rig and (POSE == "strike" or (ID == "raptor2" and POSE.startswith("attack"))) and SHOT not in ("head", "profile"): tgt.z += .85; cam.data.lens *= .8
pos = tgt + Vector(dr).normalized() * dist; cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1920, 1080, SCALE; S.view_settings.view_transform = "Standard"; S.eevee.taa_render_samples = 32
S.render.use_freestyle = True; fs = S.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(120)
while len(fs.linesets): fs.linesets.remove(fs.linesets[0])
def ink(name, th, col, **k):
    ls = fs.linesets.new(name)
    if not ls.linestyle: ls.linestyle = bpy.data.linestyles.new(name)
    for a in ("silhouette", "border", "crease", "external_contour", "contour"): setattr(ls, "select_" + a, k.get(a, False))
    ls.select_by_collection = True; ls.collection = col; ls.collection_negation = "INCLUSIVE"; f = SCALE / 100
    ls.linestyle.color = (.008, .005, .006); ls.linestyle.thickness = th * f; q = ls.linestyle.thickness_modifiers.new("Pen", "CALLIGRAPHY"); q.orientation = math.radians(55); q.thickness_min = th * .6 * f; q.thickness_max = th * 1.4 * f
hd = SHOT in ("head", "profile", "foot"); far = SHOT == "scale"
ink("Small", 2.2 if hd else 1.0, sc, silhouette=True, crease=True); ink("Feathers", 2.0 if hd else .6 if far else 1.3, fc, border=True); ink("Form", 3.2 if hd else 1.3 if far else 2.4, bc, silhouette=True)
ink("Outline", 5.5 if hd else 3 if far else 4.6, bc, contour=True); ink("FeatherOutline", 3.4 if hd else 1.4 if far else 2.8, fc, external_contour=True)
S.render.image_settings.file_format = "PNG"; S.render.filepath = OUT
if SHOT == "side": bpy.ops.file.pack_all()
if rig: S.render.fps = 30; S.frame_start, S.frame_end = 1, 60; bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
if not hd:      # subdivision is invisible in wide shots and triples the ink pass memory; the saved file keeps it
    for o in S.objects:
        for m in o.modifiers:
            if m.type == "SUBSURF": m.render_levels = 0
bpy.ops.render.render(write_still=True); print("DONE")
