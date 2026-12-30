"""Put the mechanical body on the approved T-Rex's animated skeleton. args: tex_dir model.blend out.blend"""
import bpy, os, sys, math
import numpy as np
from mathutils import Vector
TEX, MODEL, DST = sys.argv[-3:]; D = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(D, "trex_v2.py"), encoding="utf-8-sig").read().split("# ---------- inked materials ----------")[1].split("FIRE = ")[0].join(["from mathutils import noise as mn\n", ""])) if False else None
bpy.ops.wm.open_mainfile(filepath=os.path.join(D, "trex_src.blend")); S = bpy.context.scene; arm = bpy.data.objects["TRex_Rig"]
_c = open(os.path.join(D, "trex_concept.py"), encoding="utf-8-sig").read(); exec("def lin" + _c.split("def lin")[1].split("def toon")[0])
exec("class G:" + open(os.path.join(D, "trex_v2.py"), encoding="utf-8-sig").read().split("class G:")[1].split("FIRE = ")[0])
def glow(name, c): m, n, l = new_mat(name); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = lin(c); o = n.new("ShaderNodeOutputMaterial"); l.new(e.outputs[0], o.inputs[0]); return m
for o in [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]: bpy.data.objects.remove(o)
with bpy.data.libraries.load(MODEL) as (a, b): b.objects = ["TRexMech_Body"]
ob = b.objects[0]; bpy.data.collections["Body"].objects.link(ob); ob.parent = arm; ob.modifiers.new("Rig", "ARMATURE").object = arm
miss = [g.name for g in ob.vertex_groups if g.name not in arm.data.bones or not arm.data.bones[g.name].use_deform]; assert not miss, miss
def cel():
    g = G("M_Metal"); im = {}; d = g.n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
    for k in ("colour", "ink", "normal"): t = g.n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, "mech_%s.png" % k)); t.image.colorspace_settings.name = "sRGB" if k == "colour" else "Non-Color"; im[k] = t.outputs[0]
    nm = g.n.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = .35; g.l.new(im["normal"], nm.inputs[1]); g.l.new(nm.outputs[0], d.inputs["Normal"])
    s = g.n.new("ShaderNodeShaderToRGB"); g.l.new(d.outputs[0], s.inputs[0]); v = g.op("DIVIDE", s.outputs[0], 1.15)
    r = ramp(g.n, [(0, lin("#5a587a")), (.12, lin("#85879e")), (.3, lin("#c6c9d1")), (.55, lin("#ffffff"))]); g.l.new(v, r.inputs[0]); c = g.mix(1.0, im["colour"], r.outputs[0], "MULTIPLY")
    # hard-edged metal glint and cool sky bounce
    gl = g.n.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .24; g.l.new(nm.outputs[0], gl.inputs["Normal"]); q = g.n.new("ShaderNodeShaderToRGB"); g.l.new(gl.outputs[0], q.inputs[0]); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", q.outputs[0], 1.1), .38), c, lin("#eef3f7"))
    q = g.n.new("ShaderNodeVectorMath"); q.operation = "DOT_PRODUCT"; g.l.new(g.nrm, q.inputs[0]); q.inputs[1].default_value = Vector((-.55, .35, -.75)).normalized(); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", q.outputs["Value"], .72), .3), c, lin("#6f8fb8"))
    c = g.mix(g.op("MULTIPLY", im["ink"], .8), c, lin("#15151b")); e = g.n.new("ShaderNodeEmission"); g.l.new(c, e.inputs[0]); o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
for i, m in enumerate((cel(), glow("M_Eye", "#ff9a1f"), glow("M_Hot", "#ffe08a"))): m.name = ("M_Hide", "M_Eye", "M_Hot")[i]; ob.data.materials[i] = m
fs = bpy.context.view_layer.freestyle_settings; fs.crease_angle = math.radians(118)
for l in fs.linesets:
    if l.name == "Form": l.select_crease = True; l.linestyle.thickness = 1.5
    if l.name == "Outline": l.linestyle.thickness = 3.6
    for q in l.linestyle.thickness_modifiers: q.thickness_min, q.thickness_max = l.linestyle.thickness * .7, l.linestyle.thickness * 1.3
for a in bpy.data.actions:      # plates are thicker than hide: rest the fallen body on them instead of in the floor
    arm.animation_data.action = a; b = arm.pose.bones["root"]
    for f, z in ((0, 0), (24, 0), (33, .17), (66, .17)) if a.name == "death" else ((0, 0),): b.location = b.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, z)); b.keyframe_insert("location", frame=f)
arm.animation_data.action = bpy.data.actions["idle"]
print("STEP linked", len(ob.data.polygons), "actions", [a.name for a in bpy.data.actions]); bpy.ops.wm.save_as_mainfile(filepath=DST)
# lowest point of the metal body through every clip, against the ground
S.render.use_simplify = False
for a in bpy.data.actions:
    arm.animation_data.action = a; low = []
    for f in range(0, int(a.frame_end) + 1, 3):
        S.frame_set(f); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); c = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", c); low.append(round(float(c[2::3].min()), 2))
    print("CHK %-7s lowest %.2f..%.2f last %.2f" % (a.name, min(low), max(low), low[-1]))
