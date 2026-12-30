"""Re-imports an exported .glb into an empty scene, checks it against docs/dino_asset_spec.md and renders contact sheets.
blender --background --factory-startup --python check_glb.py -- <file.glb> <sheet dir> <clips to render, comma separated> <x centre> <view width> <z centre>"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
GLB, DIR, WANT, CX, WIDE, CZ = sys.argv[-6:]; CX, WIDE, CZ = float(CX), float(WIDE), float(CZ)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=GLB, bone_heuristic="TEMPERANCE"); S = bpy.context.scene
arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]; arm = arms[0]; ms = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]; body = ms[0]
def co(): dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); m = e.to_mesh(); a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", a); e.to_mesh_clear(); w = np.array(body.matrix_world); a = a.reshape(-1, 3); return a @ w[:3, :3].T + w[:3, 3]
tr = sum(len(p.vertices) - 2 for p in body.data.polygons); print("CHECK armatures %d, skinned meshes %d, tris %d %s, materials %d, images %s" % (len(arms), len(ms), tr, "ok" if tr <= 50000 else "OVER BUDGET", len(body.data.materials), [(i.name, *i.size) for i in bpy.data.images if i.size[0]]))
arm.animation_data_clear() if False else None
gi = {g.index: g.name for g in body.vertex_groups}; grp = {}
for v in body.data.vertices:
    for g in v.groups:
        if g.weight > .5: grp.setdefault(gi[g.group], []).append(v.index)
def play(a): arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
acts = {a.name.split("_" + arm.name)[0]: a for a in bpy.data.actions}; EXPECT = {"idle": (2, 4), "walk": (.8, 1.6), "attack": (.8, 1.5), "shoot": (.6, 1), "hit": (.4, .7), "death": (1.5, 2.5)}
print("CHECK clips", sorted(acts), "missing", sorted(set(EXPECT) - set(acts))); print("CHECK mount_weapon", "mount_weapon" in arm.data.bones, "parent", arm.data.bones["mount_weapon"].parent.name, "weights", len(grp.get("mount_weapon", [])))
idle0 = None; data = {}
for n in EXPECT:
    a = acts[n]; play(a); f0, f1 = map(int, a.frame_range); fr = []; mw = []
    for f in range(f0, f1 + 1): S.frame_set(f); fr.append(co()); mw.append((arm.matrix_world @ arm.pose.bones["mount_weapon"].matrix).copy())
    if n == "idle": idle0 = fr[0]; d = idle0.max(0) - idle0.min(0); print("CHECK idle size L %.2f W %.2f H %.2f, head at x=%.2f tail at x=%.2f, hips x=%.2f, lowest %.3f, mount at %s, weapon up axis %s" % (*d, idle0[:, 0].max(), idle0[:, 0].min(), arm.pose.bones["hips"].matrix.translation.x, idle0[:, 2].min(), [round(x, 2) for x in mw[0].translation], [round(x, 2) for x in mw[0].to_3x3().col[1]]))
    sec = (f1 - f0) / 30; lo, hi = EXPECT[n]; msg = "%.2fs %s" % (sec, "ok" if lo <= sec <= hi else "BAD LENGTH"); end = np.abs(fr[-1] - fr[0]).max(); st = np.abs(fr[0] - idle0).max()
    if n in ("idle", "walk"): msg += ", loop gap %.4f" % end
    elif n == "death": msg += ", start gap %.4f, final low %.3f high %.2f" % (st, fr[-1][:, 2].min(), fr[-1][:, 2].max())
    else: msg += ", start gap %.4f end gap %.4f" % (st, np.abs(fr[-1] - idle0).max())
    lows = [x[:, 2].min() for x in fr]; msg += ", lowest over clip %.3f..%.3f" % (min(lows), max(lows)); jump = max(np.abs(x - y).max() for x, y in zip(fr, fr[1:])); msg += ", biggest frame step %.2f m" % jump
    if n == "walk":
        sole = {k: [i for i in v if idle0[i, 2] < .012 * d[2]] for k, v in grp.items()}
        for s in [k + t for k in (("toes_", "hand_") if len(grp.get("hand_L", [])) and fr[0][grp["hand_L"]][:, 2].min() < .1 * d[2] and "Horn" in str([m.name for m in body.data.materials]) else ("toes_",)) for t in "LR"]:
            q = np.array([[x[sole[s]][:, 0].mean(), x[grp[s]][:, 2].min()] for x in fr[:-1]]); on = q[:, 1] < .006 * d[2]; v = -np.diff(np.r_[q[:, 0], q[0, 0]]) * 30; vv = -v[on & np.roll(on, -1)]; vv = -vv; msg += ", %s stance %d frames speed %.2f+-%.2f m/s" % (s, on.sum(), vv.mean(), vv.std())
    print("CHECK", n, msg); data[n] = (f0, f1)
if WANT == "none": sys.exit(0)
def linc(h): return tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)) + (1,)
su = bpy.data.lights.new("K", "SUN"); su.energy = 3; so = bpy.data.objects.new("K", su); S.collection.objects.link(so); so.rotation_euler = Vector((-.2, .6, -.78)).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("W"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = linc("#c9c4d6"); w.node_tree.nodes["Background"].inputs[1].default_value = .75
me = bpy.data.meshes.new("G"); R = WIDE * 6; me.from_pydata([(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)], [], [(0, 1, 2, 3)]); gm = bpy.data.materials.new("G"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs[0].default_value = linc("#b9b29e"); me.materials.append(gm); S.collection.objects.link(bpy.data.objects.new("G", me))
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 85; tgt = Vector((CX, 0, CZ)); dv = Vector((.45, -1, .22)).normalized(); cam.location = tgt + dv * WIDE * 85 / 36 * 1.0; cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 8; S.view_settings.view_transform = "Standard"; S.render.resolution_x, S.render.resolution_y = 480, 320; S.render.image_settings.file_format = "PNG"; tmp = os.path.join(DIR, "_f.png")
for n in WANT.split(","):
    play(acts[n]); f0, f1 = data[n]; tiles = []
    for i in range(8):
        S.frame_set(round(f0 + (f1 - f0) * (i / 8 if n in ("idle", "walk") else i / 7))); S.render.filepath = tmp; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(tmp, check_existing=False); a = np.empty(480 * 320 * 4, np.float32); im.pixels.foreach_get(a); tiles.append(a.reshape(320, 480, 4)); bpy.data.images.remove(im)
    sh = np.vstack([np.hstack(tiles[4:]), np.hstack(tiles[:4])]); im = bpy.data.images.new("s", sh.shape[1], sh.shape[0]); im.pixels.foreach_set(sh.ravel()); im.filepath_raw = os.path.join(DIR, "sheet_%s.png" % n); im.file_format = "PNG"; im.save()
os.remove(tmp); print("CHECK sheets DONE")
