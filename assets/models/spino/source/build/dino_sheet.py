"""args: in.blend, then jobs clip|f0,f1|out|view"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
ARGS = sys.argv[sys.argv.index("--") + 1:]; SRC = ARGS[0]; VIEWS = {"three": ((-.3, 0, 1.7), (.8, -1, .16), 26, 68), "side": ((-.6, 0, 1.9), (0, -1, .06), 30, 74), "game": ((-.3, 0, 1.4), (.55, -1, .75), 27, 68)}
bpy.ops.wm.open_mainfile(filepath=SRC); S = bpy.context.scene; arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; cam = S.camera
S.render.use_freestyle = False; S.eevee.taa_render_samples = 8
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == "SUBSURF": m.show_render = False
for J in ARGS[1:]:
    CLIP, FR, OUT, VIEW = J.split("|"); act = bpy.data.actions[CLIP]; arm.animation_data.action = act; tgt, dr, dist, lens = VIEWS[VIEW]; z_ = float(os.environ.get("ZOOM", "1")); dist *= z_; tgt = tuple(float(q) for q in os.environ["TGT"].split(",")) if os.environ.get("TGT") else tgt
    tgt = Vector(tgt); cam.data.lens = lens; cam.location = tgt + Vector(dr).normalized() * dist; cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler(); R = S.render
    if FR == "mp4":
        R.resolution_x, R.resolution_y, R.resolution_percentage = 1280, 720, 75; S.frame_start, S.frame_end = 0, int(act.frame_end) - (1 if act.use_cyclic else 0)
        R.image_settings.media_type = "VIDEO"; R.image_settings.file_format = "FFMPEG"; R.ffmpeg.format = "MPEG4"; R.ffmpeg.codec = "H264"; R.ffmpeg.constant_rate_factor = "HIGH"; R.filepath = OUT; R.use_file_extension = False; bpy.ops.render.render(animation=True); print("CHK video", OUT, os.path.getsize(OUT) // 1024, "KB"); continue
    R.image_settings.media_type = "IMAGE"; R.image_settings.file_format = "PNG"; R.resolution_x, R.resolution_y, R.resolution_percentage = 640, 360, 100; T = []
    for f in [int(x) for x in FR.split(",")]:
        S.frame_set(f); p = OUT + "_%d.png" % f; R.filepath = p; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(p); a = np.empty(640 * 360 * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(360, 640, 4); a[:2] = a[:, :2] = (.3, .3, .3, 1); T.append(a); bpy.data.images.remove(im); os.remove(p)
    while len(T) % 3: T.append(np.ones_like(T[0]))
    A = np.concatenate([np.concatenate(T[i:i + 3], 1) for i in range(0, len(T), 3)][::-1], 0); o = bpy.data.images.new("o", A.shape[1], A.shape[0]); o.pixels.foreach_set(A.ravel()); o.filepath_raw = OUT; o.file_format = "PNG"; o.save(); print("CHK sheet", OUT)
