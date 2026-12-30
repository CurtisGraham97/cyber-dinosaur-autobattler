"""Loads a finished .glb into an empty scene, prints what the spec asks for and renders a
contact sheet per clip.

    blender -b --python check_glb.py -- <file.glb> <sheet folder> <view height> [clip ...]
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

glb, out, tall, *only = sys.argv[sys.argv.index("--") + 1:]
tall = float(tall)
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 30
bpy.ops.import_scene.gltf(filepath=glb)
name = os.path.splitext(os.path.basename(glb))[0]
arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent]
rig = arms[0]
print("CHECK armatures", len(arms), "bones", len(rig.data.bones), "| skinned meshes", [o.name for o in meshes],
      "| tris", sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons), "| MB %.1f" % (os.path.getsize(glb) / 1e6))
print("CHECK images", [(i.name, i.size[:]) for i in bpy.data.images if i.size[0]])
clips = {a.name: a for a in bpy.data.actions}
print("CHECK clips", {k: "%.2fs" % ((a.frame_range[1] - a.frame_range[0]) / 30) for k, a in clips.items()})
print("CHECK controls left over", [b.name for b in rig.data.bones if b.name.startswith(("ik_", "pole_"))])


def play(clip, frame):
    act = clips[clip]
    rig.animation_data_create()
    for tr in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(tr)
    rig.animation_data.action = act
    if act.slots:
        rig.animation_data.action_slot = act.slots[0]
    sc.frame_set(int(frame))


play("idle", 0)
dg = bpy.context.evaluated_depsgraph_get()
pts = np.concatenate([np.array([(o.matrix_world @ v.co)[:] for v in o.evaluated_get(dg).data.vertices]) for o in meshes])
print("CHECK size", (pts.max(0) - pts.min(0)).round(2), "min", pts.min(0).round(3), "max", pts.max(0).round(3))
head = rig.matrix_world @ rig.pose.bones["head"].head
print("CHECK head at", [round(v, 2) for v in head], "(+X is forward)")
m = rig.matrix_world @ rig.pose.bones["mount_weapon"].matrix
at = m.translation
over = pts[(np.abs(pts[:, 0] - at.x) < .25) & (np.abs(pts[:, 1] - at.y) < .20)]
print("CHECK mount_weapon parent", rig.data.bones["mount_weapon"].parent.name, "at", [round(v, 2) for v in at],
      "| model top around it %.2f" % over[:, 2].max())

# ------------------------------------------------------------------ sheets
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = tall * 16 / 9
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.rotation_euler = 3, (.6, 0, .4)
sc.collection.objects.link(sun)
sc.world = bpy.data.worlds.new("w")
sc.world.color = (.45, .45, .45)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=40)
floor = bpy.context.object
floor.location.z = -.004
mat = bpy.data.materials.new("floor")
mat.use_nodes = True
t = mat.node_tree
bs = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
chk = t.nodes.new("ShaderNodeTexChecker")
geo = t.nodes.new("ShaderNodeNewGeometry")
chk.inputs["Scale"].default_value = 1
chk.inputs["Color1"].default_value, chk.inputs["Color2"].default_value = (.55, .50, .42, 1), (.47, .43, .36, 1)
t.links.new(geo.outputs["Position"], chk.inputs["Vector"])
t.links.new(chk.outputs[0], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 1
floor.data.materials.append(mat)
sc.view_settings.view_transform = "Standard"
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 8
W, H = 640, 360
sc.render.resolution_x, sc.render.resolution_y = W, H
tmp = os.path.join(out, "_frame.png")
AT = {"attack": (0, .15, .27, .4, .5, .58, .7, .85, 1), "death": (0, .15, .3, .4, .5, .6, .7, .85, 1),
      "shoot": (0, .2, .3, .36, .45, 1), "hit": (0, .2, .36, .5, .75, 1)}
for clip in only or clips:
    last = clips[clip].frame_range[1]
    shots = AT.get(clip, (0, .17, .33, .5, .67, .83))
    views = [(18, 12)] if clip not in ("attack", "death") else [(28, 32)]
    tiles = []
    for f in shots:
        for az, el in views:
            a, e = math.radians(az), math.radians(el)
            d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            cam.location = Vector((0, 0, tall * .30)) + d * 40
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            play(clip, round(f * last))
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(tmp)
            px = np.empty(W * H * 4, dtype=np.float32)
            img.pixels.foreach_get(px)
            bpy.data.images.remove(img)
            tiles.append(px.reshape(H, W, 4))
    rows = [np.concatenate(tiles[k:k + 3], axis=1) for k in range(0, len(tiles), 3)]
    sheet = np.concatenate(rows[::-1], axis=0)
    img = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    img.pixels.foreach_set(sheet.ravel())
    img.filepath_raw = os.path.join(out, "%s_%s.png" % (name, clip))
    img.file_format = "PNG"
    img.save()
os.remove(tmp)
