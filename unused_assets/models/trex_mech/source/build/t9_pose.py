import math
from mathutils import Matrix, Vector
def turn(arm, bone, pitch=0, yaw=0, roll=0, move=None):
    """degrees about world axes: pitch + = nose down, yaw + = left, roll about x"""
    p = arm.pose.bones[bone]; M = p.bone.matrix_local.to_3x3()
    R = Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "Y") @ Matrix.Rotation(math.radians(roll), 3, "X")
    p.rotation_mode = "QUATERNION"; p.rotation_quaternion = (M.inverted() @ R @ M).to_quaternion()
    if move: p.location = M.inverted() @ Vector(move)
def pose(arm, name):
    T = lambda *a, **k: turn(arm, *a, **k)
    if name in ("stride", "roar"):
        T("ctrl_foot_R", move=(-1.05, 0, 0)); T("ctrl_foot_L", move=(1.05, 0, 0)); T("ctrl_heel_R", pitch=14); T("hips", move=(0, 0, -.06))
    if name == "roar":
        T("spine_2", pitch=-6); T("chest", pitch=-8); T("neck_1", pitch=-10); T("neck_2", pitch=-8); T("neck_3", pitch=6); T("head", pitch=6, yaw=-8); T("jaw", pitch=32)
        for i in range(1, 7): T("tail_%d" % i, pitch=-2, yaw=6)
        for t in "LR": T("arm_" + t, pitch=-25); T("forearm_" + t, pitch=-30)
    if name == "step":
        T("ctrl_foot_R", move=(.55, 0, .62), pitch=30); T("ctrl_toes_R", pitch=25); T("ctrl_foot_L", move=(-.25, 0, 0)); T("hips", move=(0, .12, -.05), roll=-4, yaw=-5); T("chest", yaw=5, roll=3); T("head", pitch=5)
        for i in range(1, 7): T("tail_%d" % i, yaw=-7)
    if name == "crouch":
        T("hips", move=(-.1, 0, -.75), pitch=8); T("spine_2", pitch=5); T("neck_1", pitch=-12); T("neck_2", pitch=-14); T("neck_3", yaw=-14); T("head", yaw=-22, pitch=4); T("jaw", pitch=14); T("eye_R", yaw=-10)
        for i in range(1, 7): T("tail_%d" % i, pitch=5)
