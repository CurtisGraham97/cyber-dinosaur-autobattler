"""args: anim.blend scale jobs... each pose_or_clip:frame|shot|out.png"""
import bpy, sys, os, math
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t9_pose import pose
SC = int(A[1]); bpy.ops.wm.open_mainfile(filepath=A[0]); S = bpy.context.scene; rig = bpy.data.objects["TRex_Rig"]; cam = S.camera; R = S.render
SHOT = {"side": ((-.87, 0, 1.95), (0, -1, .05), 60, 160), "three": ((-.4, .1, 1.95), (.8, -1, .16), 24, 68), "head": ((3.95, 0, 2.85), (.62, -1, .06), 9.6, 88), "front": ((4.0, 0, 2.85), (1, -.3, .03), 9.6, 80), "rear": ((-.8, 0, 1.9), (-.8, -1, .3), 24, 68), "leg": ((.1, 0, 1.6), (.5, -1, .1), 12, 80), "mid": ((.9, 0, 2.7), (.25, -1, .12), 12, 75)}
R.resolution_x, R.resolution_y, R.resolution_percentage = 1920, 1080, SC; R.image_settings.media_type = "IMAGE"; R.image_settings.file_format = "PNG"
for l in bpy.context.view_layer.freestyle_settings.linesets:
    k = SC / 100; l.linestyle.thickness *= k
    for q in l.linestyle.thickness_modifiers: q.thickness_min *= k; q.thickness_max *= k
for J in A[2:]:
    P, s, out = J.split("|")
    for b in rig.pose.bones: b.matrix_basis.identity()
    if ":" in P: n, f = P.split(":"); rig.animation_data.action = bpy.data.actions[n]; S.frame_set(int(f))
    else: rig.animation_data.action = None; pose(rig, P)
    bpy.context.view_layer.update(); t, d, ds, cam.data.lens = SHOT[s]; t = Vector(t)
    if s in ("head", "front"): h = rig.pose.bones["head"]; m = h.matrix @ h.bone.matrix_local.inverted(); t = m @ t if s == "head" else t
    cam.location = t + Vector(d).normalized() * ds; cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler(); R.filepath = out; bpy.ops.render.render(write_still=True); print("CHK rendered", out)
