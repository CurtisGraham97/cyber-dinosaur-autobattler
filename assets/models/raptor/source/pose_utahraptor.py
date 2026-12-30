"""Test poses for the Utahraptor rig."""
import math
from mathutils import Matrix, Vector
def turn(arm, bone, pitch=0, yaw=0, roll=0, move=None):
    """degrees about world axes: pitch + = nose down, yaw + = left, roll about x"""
    p = arm.pose.bones[bone]; M = p.bone.matrix_local.to_3x3()
    R = Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "Y") @ Matrix.Rotation(math.radians(roll), 3, "X")
    p.rotation_mode = "QUATERNION"; p.rotation_quaternion = (M.inverted() @ R @ M).to_quaternion()
    if move: p.location = M.inverted() @ Vector(move)
def pose(arm, name):
    T = lambda *a, **k: turn(arm, *a, **k); S = (("L", 1), ("R", -1))
    if name == "run":
        T("ctrl_foot_R", move=(-.62, 0, .16), pitch=48); T("ctrl_foot_L", move=(.42, 0, .12), pitch=-12); T("hips", move=(.04, 0, -.03), pitch=6); T("neck_1", pitch=8); T("neck_2", pitch=6); T("head", pitch=-8)
        for i in range(1, 7): T("tail_%d" % i, yaw=5 * (1 if i < 4 else -1.4))
        for t, s in S: T("arm_" + t, pitch=20, yaw=-s * 12); T("forearm_" + t, pitch=18); T("hand_" + t, pitch=26)
    if name == "strike":      # leap: both sickle claws forward, wings thrown open, jaws wide
        T("root", move=(0, 0, .75)); T("hips", pitch=-26); T("neck_1", pitch=10); T("neck_2", pitch=12); T("head", pitch=16); T("jaw", pitch=30)
        for t, s in S:
            T("ctrl_foot_" + t, move=(.72 if s > 0 else .5, s * .06, .42 if s > 0 else .22), pitch=-38); T("ctrl_toes_" + t, pitch=22); T("sickle_1_" + t, pitch=-14); T("sickle_2_" + t, pitch=-22); T("arm_" + t, pitch=-18, yaw=s * 38, roll=s * 22); T("forearm_" + t, yaw=s * 14, pitch=-14); T("hand_" + t, pitch=-12)
        for i in range(1, 7): T("tail_%d" % i, pitch=-7)
    if name == "stalk":      # low creep, wings tucked, head turned
        T("hips", move=(-.05, 0, -.3), pitch=6); T("ctrl_foot_R", move=(-.3, 0, 0)); T("ctrl_heel_R", pitch=16); T("ctrl_foot_L", move=(.28, 0, 0)); T("neck_1", pitch=20, yaw=-8); T("neck_2", pitch=14, yaw=-10); T("neck_3", pitch=-8, yaw=-10); T("head", pitch=-14, yaw=-14); T("jaw", pitch=9)
        for t, s in S: T("arm_" + t, pitch=34, yaw=-s * 16); T("forearm_" + t, pitch=26, yaw=-s * 10); T("hand_" + t, pitch=30)
        for i in range(1, 7): T("tail_%d" % i, yaw=7, pitch=-2)
