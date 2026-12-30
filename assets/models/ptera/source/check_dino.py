"""Checks a finished .glb the way the game will see it, and renders it.

    blender -b --factory-startup --python check_dino.py -- <file.glb> <output folder> [stills] [clip ...]

Re-imports the file into an empty scene, prints what the spec asks about, then renders cel-shaded
stills and one contact sheet per clip. The ink outline exists only in these renders.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

glb, out, *want = sys.argv[sys.argv.index("--") + 1:]
name = os.path.splitext(os.path.basename(glb))[0]
os.makedirs(out, exist_ok=True)
CLIPS = {"idle": (2, 4), "walk": (.8, 1.6), "attack": (.8, 1.5), "shoot": (.6, 1), "hit": (.4, .7), "death": (1.5, 2.5)}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 30
bpy.ops.import_scene.gltf(filepath=glb)
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
skins = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
for o in [o for o in bpy.data.objects if o.type == "MESH" and o not in skins]:
    bpy.data.objects.remove(o)          # bone display shapes added by the importer
body = skins[0]
bad = []


def check(ok, text):
    print("CHECK", "ok  " if ok else "FAIL", text)
    if not ok:
        bad.append(text)


def play(act, frame):
    rig.animation_data_create()
    rig.animation_data.action = act
    if act and act.slots:
        rig.animation_data.action_slot = act.slots[0]
    sc.frame_set(int(frame), subframe=frame % 1)


def verts():
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = np.empty(len(ev.data.vertices) * 3)
    ev.data.vertices.foreach_get("co", a)
    m = np.array(body.matrix_world)
    return a.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


rig.animation_data.action = None
for t in list(rig.animation_data.nla_tracks):
    rig.animation_data.nla_tracks.remove(t)
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
v = verts()
count = sum(len(p.vertices) - 2 for o in skins for p in o.data.polygons)
head = rig.matrix_world @ rig.data.bones["head"].head_local
print("CHECK      size (x, y, z): %.2f %.2f %.2f, lowest %.3f, bones %d" % (*(v.max(0) - v.min(0)), v[:, 2].min(), len(rig.data.bones)))
check(count <= 50000, "%d triangles in %d skinned mesh(es)" % (count, len(skins)))
check(sum(o.type == "ARMATURE" for o in bpy.data.objects) == 1, "one armature")
check(head.x > .3 and abs(head.y) < .01, "faces +X")
check(abs(v[:, 2].min()) < .02, "feet at 0")
mount = rig.data.bones.get("mount_weapon")
check(mount is not None and mount.parent is not None, "mount_weapon on %s at %s" % (mount and mount.parent.name, mount and [round(c, 2) for c in mount.head_local]))
check(not any(g.name == "mount_weapon" for g in body.vertex_groups if any(e.group == g.index and e.weight > 0 for q in body.data.vertices for e in q.groups)), "mount_weapon deforms nothing")
for i in bpy.data.images:
    if i.size[0]:
        check(max(i.size) <= 2048, "texture %s %dx%d" % (i.name, *i.size))
acts = {a.name.split("_" + rig.name)[0]: a for a in bpy.data.actions}
check(set(acts) == set(CLIPS), "clips: " + ", ".join(sorted(acts)))
ends = {}
for c, (lo, hi) in CLIPS.items():
    if c not in acts:
        continue
    a = acts[c]
    f0, f1 = a.frame_range
    play(a, f0)
    first = verts()
    play(a, f1)
    last = verts()
    ends[c] = first
    low = []
    for k in np.linspace(f0, f1, 13):
        play(a, k)
        low.append(verts()[:, 2].min())
    secs = (f1 - f0) / 30
    gap = np.abs(first - last).max()
    check(lo - .001 <= secs <= hi + .001, "%s lasts %.2f s, lowest point %.3f to %.3f" % (c, secs, min(low), max(low)))
    if c != "death":
        check(gap < .003, "%s first and last frame match (%.1f mm)" % (c, gap * 1000))
        if c not in ("idle", "walk"):
            check(np.abs(first - ends["idle"]).max() < .003, "%s starts in the idle pose" % c)
    else:
        check(np.abs(first - ends["idle"]).max() < .003, "death starts in the idle pose")
print("CHECK", "ALL PASSED" if not bad else "%d FAILED" % len(bad))


# ------------------------------------------------------------------ cel look
def lin(h):
    return tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)) + (1,)


def cel(mat):
    t = mat.node_tree
    img = next(n for n in t.nodes if n.type == "TEX_IMAGE")
    out_ = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    dif, rgb, ramp, mul, em = (t.nodes.new("ShaderNode" + k) for k in ("BsdfDiffuse", "ShaderToRGB", "ValToRGB", "Mix", "Emission"))
    ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements
    e[0].color = lin("#5f5684")
    e[1].position, e[1].color = .13, lin("#b3a9bd")
    e.new(.42).color = (1, 1, 1, 1)
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1
    for a, b in ((dif.outputs[0], rgb.inputs[0]), (rgb.outputs[0], ramp.inputs[0]), (img.outputs[0], mul.inputs[6]),
                 (ramp.outputs[0], mul.inputs[7]), (mul.outputs[2], em.inputs[0]), (em.outputs[0], out_.inputs[0])):
        t.links.new(a, b)


def flat(nm, colour, strength=1.0):
    m = bpy.data.materials.new(nm)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    e, o = m.node_tree.nodes.new("ShaderNodeEmission"), m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value = lin(colour)
    m.node_tree.links.new(e.outputs[0], o.inputs[0])
    return m


for m in body.data.materials:
    cel(m)
ink = flat("ink", "#17121c")
ink.use_backface_culling = ink.use_backface_culling_shadow = True
body.data.materials.append(ink)
body.modifiers.new("weld", "WELD").merge_threshold = .0004      # glTF splits vertices at UV seams
s = body.modifiers.new("outline", "SOLIDIFY")
s.thickness, s.offset, s.use_flip_normals, s.material_offset, s.use_rim = .011, 1, True, 9, False
bpy.ops.mesh.primitive_plane_add(size=200)
floor = bpy.context.object
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
t = fm.node_tree
t.nodes.clear()
dif, rgb, ramp, em, o = (t.nodes.new("ShaderNode" + k) for k in ("BsdfDiffuse", "ShaderToRGB", "ValToRGB", "Emission", "OutputMaterial"))
ramp.color_ramp.interpolation = "CONSTANT"
ramp.color_ramp.elements[0].color = lin("#a9a08e")
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = .3, lin("#ebe6d8")
for a, b in ((dif.outputs[0], rgb.inputs[0]), (rgb.outputs[0], ramp.inputs[0]), (ramp.outputs[0], em.inputs[0]), (em.outputs[0], o.inputs[0])):
    t.links.new(a, b)
floor.data.materials.append(fm)
sc.render.engine = "BLENDER_EEVEE"
sc.view_settings.view_transform = "Standard"
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.data.angle = 3.2, 0
sun.rotation_euler = (math.radians(38), math.radians(8), math.radians(20))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("World")
w.use_nodes = True
t = w.node_tree
t.nodes.clear()
ray, mix, dark, cream, o = (t.nodes.new("ShaderNode" + k) for k in ("LightPath", "MixShader", "Background", "Background", "OutputWorld"))
dark.inputs[0].default_value = (0, 0, 0, 1)
cream.inputs[0].default_value = lin("#ebe6d8")
for a, b in ((ray.outputs["Is Camera Ray"], mix.inputs[0]), (dark.outputs[0], mix.inputs[1]), (cream.outputs[0], mix.inputs[2]), (mix.outputs[0], o.inputs[0])):
    t.links.new(a, b)
sc.world = w
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
cam.data.lens = 60
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(path, target, azimuth, elevation, dist, size):
    a, e = math.radians(azimuth), math.radians(elevation)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


play(acts["idle"], 0)
v = verts()
mid = (v.max(0) + v.min(0)) / 2
span = float(max(v[:, 0].max() - v[:, 0].min(), (v[:, 1].max() - v[:, 1].min()) * 1.12))
if not want or "stills" in want:
    shoot(os.path.join(out, name + "_side.png"), mid, 0, 3, span * 2.1, (1600, 900))
    shoot(os.path.join(out, name + "_three_quarter.png"), mid, 38, 16, span * 2.0, (1600, 900))
    shoot(os.path.join(out, name + "_back.png"), mid, 215, 30, span * 2.1, (1600, 900))
    h = rig.matrix_world @ rig.pose.bones["head"].head  # imported bone lengths mean nothing, so frame by snout reach
    reach = float(v[:, 0].max()) - h.x
    shoot(os.path.join(out, name + "_head.png"), h + Vector((reach * .4, 0, 0)), 42, 8, reach * 4.4, (1600, 900))

W, H, COLS = 520, 400, 4
for c in CLIPS:
    if c not in acts or (want and c not in want):
        continue
    f0, f1 = acts[c].frame_range
    looped = c in ("idle", "walk")
    frames = [f0 + (f1 - f0) * (k / 8 if looped else (0, .15, .3, .4, .5, .62, .8, 1)[k]) for k in range(8)]
    sheet = np.ones((H * 2, W * COLS, 4), np.float32)
    for k, f in enumerate(frames):
        play(acts[c], round(f))
        p = os.path.join(out, "_frame.png")
        shoot(p, mid, 24, 9, span * 2.35, (W, H))
        im = bpy.data.images.load(p, check_existing=False)
        px = np.empty(W * H * 4, np.float32)
        im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
        r, q = 1 - k // COLS, k % COLS
        sheet[r * H:(r + 1) * H, q * W:(q + 1) * W] = px.reshape(H, W, 4)
        sheet[r * H:(r + 1) * H, q * W] = (0, 0, 0, 1)
    os.remove(os.path.join(out, "_frame.png"))
    im = bpy.data.images.new("sheet", W * COLS, H * 2)
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw = os.path.join(out, "%s_clip_%s.png" % (name, c))
    im.file_format = "PNG"
    im.save()
