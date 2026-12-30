"""Checks a delivered dinosaur against docs/dino_asset_spec.md by reading the .glb into an empty scene.

    blender -b --factory-startup --python check_glb.py -- <model.glb> <sheet_dir>
"""
import bpy, math, os, sys, numpy as np
from mathutils import Vector
GLB, SHEETS = sys.argv[sys.argv.index("--") + 1:][:2]; os.makedirs(SHEETS, exist_ok=True); bad = []
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 30; bpy.ops.import_scene.gltf(filepath=GLB)
def need(ok, what): print("CHECK", "ok  " if ok else "FAIL", what); ok or bad.append(what)
rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]; ms = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]; rig = rigs[0]
need(len(rigs) == 1 and len(ms) == 1, "one armature, one skinned mesh"); ob = ms[0]; tris = sum(len(p.vertices) - 2 for p in ob.data.polygons); need(tris <= 50000, "%d triangles" % tris)
need(max(max(i.size) for i in bpy.data.images if i.size[0]) <= 2048, "textures %s" % [(i.name, i.size[0]) for i in bpy.data.images if i.size[0]]); need("mount_weapon" in rig.data.bones, "mount_weapon on %s at %s" % (rig.data.bones["mount_weapon"].parent.name, [round(c, 2) for c in rig.matrix_world @ rig.data.bones["mount_weapon"].head_local]))
need(not any(g.name == "mount_weapon" for g in ob.vertex_groups) or not any(ob.vertex_groups[g.group].name == "mount_weapon" and g.weight > 0 for v in ob.data.vertices for g in v.groups), "mount_weapon deforms nothing")
ad = rig.animation_data; tracks = {t.name: t for t in ad.nla_tracks} if ad else {}; clips = {}
for a in bpy.data.actions: clips[a.name.split("_" + rig.name)[0]] = a
want = dict(idle=(2, 4), walk=(.8, 1.6), attack=(.8, 1.5), shoot=(.6, 1.0), hit=(.4, .7), death=(1.5, 2.5)); need(set(clips) == set(want), "clips %s" % sorted(clips))
names = {g.index: g.name for g in ob.vertex_groups}; own = np.array([names[max(v.groups, key=lambda g: g.weight).group] for v in ob.data.vertices]); base = np.array([(ob.matrix_world @ v.co)[:] for v in ob.data.vertices]); head = base[own == "head"].mean(0); print("CHECK size L %.2f W %.2f H %.2f, feet z %.3f, hips x %.2f" % (*(base.max(0) - base.min(0)), base[:, 2].min(), (rig.matrix_world @ rig.data.bones["hips"].head_local).x)); need(head[0] > 0, "faces +X")
if ad:
    for t in ad.nla_tracks: t.mute = True
def show(a): ad.action = a; ad.action_slot = a.slots[0]
def shape(f): S.frame_set(f); ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get("co", q); m = np.array(ob.matrix_world); return q.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
feet = sorted({n for n in own if n.startswith(("foot_", "hand_", "toes_"))} - ({n for n in own if n.startswith("hand_")} if not any(n.startswith("upper_arm") for n in own) else set())); rest = None
S.render.engine = "BLENDER_WORKBENCH"; S.display.shading.light = "STUDIO"; S.display.shading.color_type = "TEXTURE"; S.display.shading.show_cavity = True; S.view_settings.view_transform = "Standard"; S.render.resolution_x, S.render.resolution_y = 640, 400
wd = bpy.data.worlds.new("w"); S.world = wd; wd.color = (.8, .78, .7); S.display.shading.background_type = "WORLD"; L = (base.max(0) - base.min(0)).max(); mid = (base.max(0) + base.min(0)) / 2
g = bpy.data.meshes.new("ground"); g.from_pydata([(-3 * L, -3 * L, 0), (3 * L, -3 * L, 0), (3 * L, 3 * L, 0), (-3 * L, 3 * L, 0)], [], [(0, 1, 2, 3)]); gm = bpy.data.materials.new("g"); gm.diffuse_color = (.45, .42, .34, 1); g.materials.append(gm); S.collection.objects.link(bpy.data.objects.new("ground", g))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.type = "ORTHO"; cam.data.clip_end = 1000
for name in want:
    if name not in clips: continue
    a = clips[name]; show(a); f0, f1 = (int(round(x)) for x in a.frame_range); secs = (f1 - f0) / 30; need(want[name][0] - .01 <= secs <= want[name][1] + .01, "%s %.2f s" % (name, secs)); V = [shape(f) for f in range(f0, f1 + 1)]; V = np.array(V)
    if name == "idle": rest = V[0]
    if name in ("idle", "walk"): need(np.abs(V[0] - V[-1]).max() < .002, "%s loops (%.4f m)" % (name, np.abs(V[0] - V[-1]).max()))
    elif name != "death": need(max(np.abs(V[0] - rest).max(), np.abs(V[-1] - rest).max()) < .002, "%s starts and ends in idle" % name)
    if name == "death": need(np.abs(V[-1] - V[-4]).max() < .03, "death ends still (%.3f m)" % np.abs(V[-1] - V[-4]).max())
    low = V[:, :, 2].min(1); need(low.min() > -.012 * L, "%s lowest point %.3f m at frame %d (%s)" % (name, low.min(), low.argmin(), own[V[low.argmin()][:, 2].argmin()]))
    if name != "death": hover = {n: round(float(V[:, own == n][:, :, 2].min(1).max()), 3) for n in feet}; print("CHECK      %s highest each foot gets: %s" % (name, hover))
    if name == "walk":
        for n in feet:
            sel = own == n; z = V[:, sel, 2]; k = z[0].argmin(); dx = [V[f + 1, sel, 0][j] - V[f, sel, 0][j] for f in range(len(V) - 1) for j in [z[f].argmin()] if z[f].min() < .003 * L and z[f + 1][z[f].argmin()] < .003 * L]; print("CHECK      %s planted speed %.2f m/s, spread %.3f" % (n, -np.mean(dx) * 30 if dx else 0, np.std(dx) * 30 if dx else 0))
    nf = 6; shots = []
    for view, d in (("side", (0, -1, .06)), ("three", (.85, -1, .4))):
        for i in range(nf):
            f = f0 + round((f1 - f0) * (i / nf if name in ("idle", "walk") else (0, .3, .5, .62, .8, 1)[i])); S.frame_set(f); d_ = Vector(d).normalized(); cam.data.ortho_scale = L * 1.22; cam.location = Vector((mid[0], mid[1], mid[2])) + d_ * L * 4; cam.rotation_euler = (-d_).to_track_quat("-Z", "Y").to_euler()
            p = os.path.join(SHEETS, "_t.png"); S.render.filepath = p; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(p); q = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(q); shots.append(q.reshape(im.size[1], im.size[0], 4)); bpy.data.images.remove(im)
    sh = np.concatenate([np.concatenate(shots[r * 3:r * 3 + 3], 1) for r in range(3, -1, -1)], 0); im = bpy.data.images.new("sheet", sh.shape[1], sh.shape[0]); im.pixels.foreach_set(sh.ravel()); im.filepath_raw = os.path.join(SHEETS, "clip_%s.png" % name); im.file_format = "PNG"; im.save(); os.remove(p)
print("CHECK RESULT", "ALL PASS" if not bad else "FAILED: %s" % bad)
