"""args: id scale jobs(clip:frame|shot|out)... ; shots: side three front rear head ; sheet: clip|f,f,..|out|sheet ; mp4: clip|mp4|out|mp4"""
import bpy, sys, os
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; ID, SC = A[0], int(A[1]); D = os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=os.path.join(D, ID, "anim.blend")); S = bpy.context.scene; cam = S.camera; R = S.render; arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
lo, hi = Vector(S["lo"]), Vector(S["hi"]); C = (lo + hi) / 2; L = max(hi.x - lo.x, (hi.z - lo.z) * 1.7, (hi.y - lo.y) * .9); C.z = max(C.z, L * .16); ob = bpy.data.objects[ID + "Mech_Body"]; g = ob.vertex_groups; LIFT = .75 if ID.startswith('ptera') else 0; arm.location.z += LIFT; C.z += LIFT
hv = np.array([v.co[:] for v in ob.data.vertices if any(q.group in [g[n].index for n in ("head", "jaw") if n in g] and q.weight > .9 for q in v.groups)]); hc = Vector((hv.min(0) + hv.max(0)) / 2); hc.y = 0; hr = float(max(np.ptp(hv[:, 0]), np.ptp(hv[:, 2]) * 1.6, np.ptp(hv[:, 1]) * 1.2))
def view(s):
    d, w, t = {"side": ((0, -1, .05), L * 1.14, C), "three": ((.8, -1, .2), L * 1.05, C), "front": ((1, -.32, .08), L * .62, C + Vector((L * .2, 0, 0))), "rear": ((-.8, -1, .35), L * 1.05, C), "top": ((.25, -.5, 1), L * 1.1, C), "head": ((.62, -1, .1), hr * 1.45, None), "tail": ((-.3, -1, .1), L * .2, Vector((lo.x + L * .06, 0, lo.z + (hi.z - lo.z) * .3))), "chest": ((.5, -1, .1), L * .35, Vector((hi.x - L * .2, 0, lo.z + (hi.z - lo.z) * .55))), "feet": ((.5, -1, .25), L * .4, Vector((C.x + L * .05, 0, lo.z + L * .06)))}[s]
    if t is None: b = arm.pose.bones["head"]; t = arm.matrix_world @ b.matrix @ b.bone.matrix_local.inverted() @ hc
    cam.data.lens = 85; dist = w * 85 / 36; cam.location = t + Vector(d).normalized() * dist; cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = max(500, dist * 20); cam.data.clip_start = dist * .02
LS = [l.linestyle for l in bpy.context.view_layer.freestyle_settings.linesets]; T0 = [(l.thickness, [(q.thickness_min, q.thickness_max) for q in l.thickness_modifiers]) for l in LS]
def lines(k):
    for l, (t, q) in zip(LS, T0): l.thickness = t * k; [(setattr(m, "thickness_min", a * k), setattr(m, "thickness_max", b * k)) for m, (a, b) in zip(l.thickness_modifiers, q)]
for J in A[2:]:
    q = J.split("|")
    if len(q) == 3:
        n, f = q[0].split(":"); arm.animation_data.action = bpy.data.actions[n]; S.frame_set(int(f)); bpy.context.view_layer.update(); view(q[1]); lines(SC / 100 * .8); R.use_freestyle = True; R.resolution_x, R.resolution_y, R.resolution_percentage = 1920, 1080, SC; R.image_settings.media_type = "IMAGE"; R.image_settings.file_format = "PNG"; R.filepath = q[2]; bpy.ops.render.render(write_still=True); print("CHK rendered", os.path.basename(q[2])); continue
    act = bpy.data.actions[q[0]]; arm.animation_data.action = act; S.frame_set(0); view("three"); R.use_freestyle = False; S.eevee.taa_render_samples = 8
    if q[3] == "mp4":
        R.resolution_x, R.resolution_y, R.resolution_percentage = 1280, 720, 75; S.frame_start, S.frame_end = 0, int(round(act.frame_range[1])) - (1 if q[0] in ("idle", "walk") else 0); R.image_settings.media_type = "VIDEO"; R.image_settings.file_format = "FFMPEG"; R.ffmpeg.format = "MPEG4"; R.ffmpeg.codec = "H264"; R.ffmpeg.constant_rate_factor = "HIGH"; R.filepath = q[2]; R.use_file_extension = False; bpy.ops.render.render(animation=True); print("CHK video", os.path.basename(q[2]), os.path.getsize(q[2]) // 1024, "KB"); continue
    rows = []; R.resolution_x, R.resolution_y, R.resolution_percentage = 480, 270, 100; R.image_settings.media_type = "IMAGE"; R.image_settings.file_format = "PNG"      # contact sheet: every clip at four moments
    for n in ("idle", "walk", "attack", "shoot", "hit", "death"):
        a = bpy.data.actions[n]; arm.animation_data.action = a; e = a.frame_range[1]; row = []
        for s in {"walk": (0, .25, .5, .75), "death": (.2, .4, .6, 1)}.get(n, (.15, .3, .5, .75)):
            S.frame_set(int(round(e * s))); view("three"); R.filepath = q[2] + "_t.png"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(R.filepath, check_existing=False); x = np.empty(480 * 270 * 4, np.float32); im.pixels.foreach_get(x); x = x.reshape(270, 480, 4); x[:2] = x[:, :2] = (.3, .3, .3, 1); row.append(x); bpy.data.images.remove(im); os.remove(R.filepath)
        rows.append(np.concatenate(row, 1))
    Z = np.concatenate(rows[::-1], 0); o = bpy.data.images.new("o", Z.shape[1], Z.shape[0]); o.pixels.foreach_set(Z.ravel()); o.filepath_raw = q[2]; o.file_format = "PNG"; o.save(); print("CHK sheet", os.path.basename(q[2]))
