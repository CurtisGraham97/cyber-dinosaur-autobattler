"""Author idle / walk / bite / hit / death on the Spinosaurus rig. args: in.blend out.blend"""
import bpy, math, sys
import numpy as np
from mathutils import Matrix, Vector, Quaternion
SRC, DST = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=SRC); S = bpy.context.scene; arm = bpy.data.objects["Spino_Rig"]; PB = arm.pose.bones; BN = arm.data.bones
S.render.fps = 30
# weapon mount: upright on the upper back, axes line up with the model (X forward, Y up in glTF)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); e = arm.data.edit_bones.new("mount_weapon"); e.head, e.tail = (2.75, 0, 3.64), (2.75, 0, 4.04); e.parent = arm.data.edit_bones["chest"]; e.use_deform = False; e.align_roll(Vector((0, -1, 0)))
bpy.ops.object.mode_set(mode="OBJECT"); print("CHK mount x axis", [round(v, 2) for v in arm.data.bones["mount_weapon"].matrix_local.col[0]]); arm.data.collections["Body"].assign(arm.data.bones["mount_weapon"]); PB = arm.pose.bones; BN = arm.data.bones
deform = [b.name for b in BN if b.use_deform]; meshes = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]; bodyo = bpy.data.objects["Spino_Body"]; subs = [m for o in meshes for m in o.modifiers if m.type == "SUBSURF"]
for m in subs: m.show_viewport = False
def owner(o): g = {x.index: x.name for x in o.vertex_groups}; return np.array([g[max(v.groups, key=lambda q: q.weight).group] for v in o.data.vertices])
OWN = np.concatenate([owner(o) for o in meshes]); FOOT = {t: np.isin(OWN, ["foot_" + t, "toes_" + t]) for t in "LR"}
def heights():
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in meshes: v = o.evaluated_get(dg).data.vertices; a = np.empty(len(v) * 3); v.foreach_get("co", a); out.append(a[2::3])
    return np.concatenate(out)
def lift(clip, frames, sides="LR"):       # raise any foot that would go through the floor
    for f in frames:
        S.frame_set(f)
        for t in sides(f) if callable(sides) else sides:
            for _ in range(3):
                z = heights()[FOOT[t]].min()
                if z > -.012: break
                b = PB["ctrl_foot_" + t]; b.location = b.location + b.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, -z - .008)); b.keyframe_insert("location", frame=f, group=b.name); bpy.context.view_layer.update()
rad = math.radians; sin, cos, pi, tau = math.sin, math.cos, math.pi, 2 * math.pi
CTRL = ["hips", "spine_1", "spine_2", "chest", "neck_1", "neck_2", "neck_3", "head", "jaw", "eye_L", "eye_R"] + ["tail_%d" % i for i in range(1, 7)] + [n + t for t in "LR" for n in ("arm_", "forearm_", "hand_", "ctrl_foot_", "ctrl_heel_", "ctrl_toes_", "ctrl_knee_")]
LOC = {"hips", "ctrl_foot_L", "ctrl_foot_R", "ctrl_knee_L", "ctrl_knee_R"}
def rot(p=0, y=0, r=0): return Matrix.Rotation(rad(y), 3, "Z") @ Matrix.Rotation(rad(p), 3, "Y") @ Matrix.Rotation(rad(r), 3, "X")
class Clip:
    def __init__(s, name, end, loop):
        s.name, s.end, s.loop, s.prev = name, end, loop, {}
        a = bpy.data.actions.new(name); a.use_fake_user = True; a.use_frame_range = True; a.frame_start, a.frame_end = 0, end; a.use_cyclic = loop
        arm.animation_data_create(); arm.animation_data.action = a; s.a = a
    def key(s, f, P):      # P: bone -> dict(p, y, r, m) in world axes; unspecified controls rest
        for n in CTRL:
            d = P.get(n, {}); b = PB[n]; M = b.bone.matrix_local.to_3x3(); R = d.get("R") or rot(d.get("p", 0), d.get("y", 0), d.get("r", 0)); q = (M.inverted() @ R @ M).to_quaternion()
            if n in s.prev and s.prev[n].dot(q) < 0: q = -q
            s.prev[n] = q; b.rotation_quaternion = q; b.keyframe_insert("rotation_quaternion", frame=f, group=n)
            if n in LOC: b.location = M.inverted() @ Vector(d.get("m", (0, 0, 0))); b.keyframe_insert("location", frame=f, group=n)
    def curves(s): return [c for l in s.a.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]
    def done(s, interp="BEZIER"):
        for c in s.curves():
            for k in c.keyframe_points: k.interpolation = interp; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
            if s.loop and not len(c.modifiers): c.modifiers.new("CYCLES")
            c.update()
def add(*Ps):      # layer poses
    out = {}
    for P in Ps:
        for n, d in P.items():
            o = out.setdefault(n, {})
            for k, v in d.items(): o[k] = v if k == "R" else tuple(a + b for a, b in zip(o.get(k, (0, 0, 0)), v)) if k == "m" else o.get(k, 0) + v
    return out
smooth = lambda t: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, t)))
STANCE = {"ctrl_foot_L": dict(m=(.34, .02, 0)), "ctrl_foot_R": dict(m=(-.34, -.02, 0)), "ctrl_heel_R": dict(p=5), "hips": dict(m=(0, 0, -.07)), "forearm_L": dict(p=-12), "forearm_R": dict(p=-12)}
def tail(a, ph, lag=.55, pitch=0): return {"tail_%d" % i: dict(y=a * (.6 + .12 * i) * sin(ph - lag * i), p=pitch) for i in range(1, 7)}
# ---------- idle: heavy breathing, slow look, tail sway ----------
def idle(t):
    w = tau * t; br = sin(2 * w); look = sin(w) + .35 * sin(2 * w + .6) - .35 * sin(.6)
    return add(STANCE, {"hips": dict(m=(.02 * sin(w), .03 * sin(w), .018 * br), r=.5 * sin(w)), "spine_1": dict(p=-.5 * br), "spine_2": dict(p=-.7 * br), "chest": dict(p=-.9 * br), "neck_1": dict(p=1.2 * br, y=2 * look), "neck_2": dict(p=.9 * br, y=2.5 * look), "neck_3": dict(y=2.5 * look), "head": dict(y=3 * look, p=1.0 * sin(2 * w - .7), r=1.2 * sin(w)),
        "jaw": dict(p=2.2 + 2.2 * sin(2 * w - .5)), "eye_L": dict(y=6 * sin(w + .5)), "eye_R": dict(y=6 * sin(w + .5)), "arm_L": dict(p=2.5 * br), "arm_R": dict(p=2.5 * br), "forearm_L": dict(p=-4 * sin(2 * w - .6)), "forearm_R": dict(p=-4 * sin(2 * w - .6)), "hand_L": dict(p=6 * sin(2 * w - 1)), "hand_R": dict(p=6 * sin(2 * w - 1))}, tail(3.4, w, .65))
c = Clip("idle", 90, True)
for f in range(0, 91, 5): c.key(f, idle(f / 90))
c.done()
# ---------- walk, in place ----------
STRIDE, DUTY, WN = 1.55, .6, 36       # metres a planted foot travels, fraction of cycle planted, frames
SPEED = STRIDE / (DUTY * WN / 30)
def foot(ph):
    ph %= 1
    if ph < DUTY:
        s = ph / DUTY; heel = 36 * smooth((s - .55) / .45) ** 1.3
        return dict(m=(STRIDE * (.5 - s), 0, 0)), dict(p=heel), dict(p=-2 * smooth((s - .7) / .3))
    s = (ph - DUTY) / (1 - DUTY); e = s * s * s * (s * (6 * s - 15) + 10); v = -STRIDE / DUTY * (1 - DUTY)      # match ground speed at lift-off and touch-down
    x = -STRIDE / 2 + STRIDE * e + v * (s * (1 - s) ** 3 - s ** 3 * (1 - s))
    return dict(m=(x, 0, .45 * sin(pi * s) ** 1.15), p=26 * sin(pi * min(1, s * 1.35)) * (s < .74) - 9 * sin(pi * smooth((s - .5) / .5))), dict(p=36 * (1 - smooth(s / .6))), dict(p=28 * sin(pi * smooth(s / .85)))
def walk(t):
    P = {}; w = tau * t
    for sd, o in (("L", 0), ("R", .5)):
        a, b, d = foot(t + o); inn = -.12 if sd == "L" else .12; a["m"] = (a["m"][0], inn, a["m"][2]); P["ctrl_foot_" + sd], P["ctrl_heel_" + sd], P["ctrl_toes_" + sd] = a, b, d; P["ctrl_knee_" + sd] = dict(m=(0, inn, 0))
    st = cos(w - tau * .3); bob = cos(2 * w - .5)       # weight over the planted leg; lowest just after contact
    return add(P, {"hips": dict(m=(.02 * sin(2 * w), .11 * st, -.09 - .045 * bob), r=3 * st, y=-5 * cos(w), p=1 + .9 * bob), "spine_1": dict(y=2.2 * cos(w), r=-1 * st), "spine_2": dict(y=2.4 * cos(w), r=-1 * st), "chest": dict(y=2.2 * cos(w), r=-.8 * st, p=-1),
        "neck_1": dict(p=2 * cos(2 * w - 1.2), y=-.8 * cos(w)), "neck_2": dict(p=1.6 * cos(2 * w - 1.6), y=-.6 * cos(w)), "neck_3": dict(p=-1.2 * cos(2 * w - 1.6)), "head": dict(p=1 - 2.4 * cos(2 * w - 1.4), y=.6 * cos(w), r=-.6 * st), "jaw": dict(p=3 + 1.5 * cos(2 * w - 2)),
        "arm_L": dict(p=5 * cos(w)), "arm_R": dict(p=-5 * cos(w)), "forearm_L": dict(p=-14 + 4 * cos(w - .6)), "forearm_R": dict(p=-14 - 4 * cos(w - .6)), "hand_L": dict(p=6 * cos(w - 1.2)), "hand_R": dict(p=-6 * cos(w - 1.2))}, tail(5.2, w + .6, .75, 0))
c = Clip("walk", WN, True)
for f in range(WN + 1): c.key(f, walk(f / WN))
c.done("LINEAR")
lift(c, range(WN + 1), lambda f: [t for t, o in (("L", 0), ("R", .5)) if (f / WN + o) % 1 > DUTY - .001])
c.done("LINEAR")
# ---------- pose-to-pose clips; each starts and ends on idle frame 0 so they blend ----------
I0 = idle(0)
def seq(name, end, keys):
    c = Clip(name, end, False); s_end = end
    for f, P in keys: c.key(f, P)
    c.done(); return c
def body(hx=0, hz=0, hp=0, sp=0, nk=(0, 0, 0), hd=0, jaw=0, yaw=0, hy=0, roll=0, arms=0, tp=0, ty=0, nyaw=0):
    P = {"hips": dict(m=(hx * 1.05, hy * 1.05, hz * 1.1), p=hp, y=yaw, r=roll), "spine_1": dict(p=sp * .3), "spine_2": dict(p=sp * .35), "chest": dict(p=sp * .35), "neck_1": dict(p=nk[0], y=nyaw * .3), "neck_2": dict(p=nk[1], y=nyaw * .3), "neck_3": dict(p=nk[2], y=nyaw * .2), "head": dict(p=hd, y=nyaw * .2), "jaw": dict(p=jaw)}
    for t in "LR": P["arm_" + t] = dict(p=-arms); P["forearm_" + t] = dict(p=-arms * .8)
    for i in range(1, 7): P["tail_%d" % i] = dict(p=tp, y=ty)
    return P
A = lambda **k: add(I0, body(**k))
seq("attack", 36, [(0, I0), (6, A(hx=-.2, hz=-.08, hp=-3, sp=-6, nk=(-13, -11, 5), hd=9, jaw=7, arms=14, tp=1.2)), (11, A(hx=-.26, hz=-.13, hp=-4, sp=-9, nk=(-19, -15, 9), hd=9, jaw=22, arms=48, tp=1.8)),
    (15, A(hx=.36, hz=-.2, hp=4, sp=2, nk=(1, 2, 2), hd=-12, jaw=30, arms=38, tp=-1.2)), (18, A(hx=.56, hz=-.24, hp=5, sp=4, nk=(6, 4, 0), hd=-1, jaw=-1.5, arms=4, tp=-1.8)),
    (21, A(hx=.46, hz=-.22, hp=4, sp=3, nk=(3, 1, 0), hd=1, jaw=-2, nyaw=17, tp=-1.2, ty=-1.5)), (24, A(hx=.36, hz=-.2, hp=3, sp=2, nk=(0, -1, 0), hd=1, jaw=-2, nyaw=-15, tp=-.8, ty=1.5)), (29, A(hx=.14, hz=-.1, hp=1, sp=-1, nk=(-5, -4, 1), hd=4, jaw=5, nyaw=4, tp=.4)), (36, I0)])
B0 = dict(hx=.06, hz=-.2, hp=2, sp=2, nk=(5, 3, -2), hd=-3, jaw=1, arms=10, tp=1)
seq("shoot", 30, [(0, I0), (6, A(**B0)), (9, A(**B0)), (11, A(hx=-.27, hz=-.27, hp=-6, sp=-5, nk=(9, 6, -2), hd=-5, jaw=15, arms=20, tp=3.2)), (14, A(hx=-.22, hz=-.24, hp=-4, sp=-3, nk=(3, 2, 0), hd=2, jaw=10, arms=12, tp=.5)), (20, A(hx=.05, hz=-.08, hp=1.5, sp=1, nk=(-2, -2, 0), hd=2, jaw=3, arms=2, tp=-1)), (30, I0)])
seq("hit", 18, [(0, I0), (3, A(hx=-.24, hz=-.14, hp=-5, sp=-6, yaw=5, nk=(-9, -8, 4), hd=-9, jaw=21, nyaw=19, roll=4, arms=20, tp=2.5, ty=-3)), (6, A(hx=-.28, hz=-.2, hp=-3, sp=-2, yaw=6, nk=(-3, -2, 5), hd=4, jaw=14, nyaw=12, roll=4, arms=12, tp=0, ty=-1)),
    (11, A(hx=-.08, hz=-.1, hp=2, sp=2, yaw=1, nk=(3, 2, 0), hd=2, jaw=5, nyaw=-4, roll=-1, arms=2, tp=-.8, ty=1)), (18, I0)])
# death: reels, knees give, topples onto its left side
HP = BN["hips"].head_local
def fallen(roll, off, k=1, yaw=0):       # feet and knees carried along with the pelvis
    R = rot(0, yaw, roll); P = {"hips": dict(m=off, R=R)}
    for t in "LR":
        b = BN["ctrl_foot_" + t].head_local; kn = BN["ctrl_knee_" + t].head_local; fx = (.46, 0, .36) if t == "L" else (-.33, 0, .18)
        q = HP + Vector(off) + R @ (b + Vector(fx) - HP); q.z -= (.65 * k if t == "R" else 0); kq = HP + Vector(off) + R @ (kn - HP); kq.z -= (.33 * k if t == "R" else 0)
        P["ctrl_foot_" + t] = dict(m=tuple(q - b), R=R @ rot(28 if t == "L" else 38)); P["ctrl_heel_" + t] = dict(p=0); P["ctrl_toes_" + t] = dict(p=22); P["ctrl_knee_" + t] = dict(m=tuple(kq - kn))
    return P
def limp(nk, hd, jaw, ny, tl, tp=0, sp=0, arms=10):
    P = {"neck_1": dict(y=ny * .25, p=nk), "neck_2": dict(y=ny * .25, p=nk), "neck_3": dict(y=ny * .2, p=nk * .5), "head": dict(y=ny * .3, p=hd), "jaw": dict(p=jaw), "chest": dict(y=ny * .1, p=sp), "spine_2": dict(p=sp)}
    for i, v in enumerate(tl): P["tail_%d" % (i + 1)] = dict(y=v, p=tp)
    P["arm_L"] = dict(p=-arms, r=-30); P["arm_R"] = dict(p=-arms, r=14); P["forearm_L"] = P["forearm_R"] = dict(p=-25); return P
END = (.1, .85, -1.82); TL = (-6.5, -1.5, 1.8, 2.2, 1.5, 1); LIMP = limp(-3, 6, 13, 17.5, TL, sp=2)
dc = seq("death", 66, [(0, I0), (6, A(hx=-.18, hz=-.12, hp=-5, sp=-7, nk=(-12, -10, 3), hd=-7, jaw=25, nyaw=-12, roll=3, arms=26, tp=2)), (13, A(hx=-.1, hz=-.3, hp=0, sp=-2, nk=(-5, -4, 6), hd=7, jaw=22, nyaw=8, roll=-5, hy=.06, arms=18, tp=0, ty=2)),
    (21, A(hx=.08, hz=-.6, hy=.2, hp=6, sp=5, nk=(5, 6, 4), hd=9, jaw=12, nyaw=4, roll=-14, arms=8, tp=.6)),
    (27, add(fallen(-44, (.1, .46, -1.15), .3), limp(1, 4, 16, -6, (4, 3, 2, 1, 0, -1), sp=3))), (33, add(fallen(-82, END, .8), limp(-1, 2, 22, 4, (-1, 2, 3, 2, 1.5, 1), sp=1))),
    (37, add(fallen(-77, (.1, .87, -1.8)), limp(-3, 5, 14, 13, (-5, -1, 1, 1.5, 1.5, 1), sp=2))), (42, add(fallen(-81, END), limp(-3, 6, 15, 12, TL, sp=2))), (52, add(fallen(-81, END), LIMP)), (66, add(fallen(-81, END), LIMP))])
lift(dc, list(range(14, 44, 2)) + [27, 33, 37, 52, 66]); dc.done()
# ---------- checks ----------
gz = {g.index: g.name for g in bodyo.vertex_groups}
def snap(): return np.array([[x for r in PB[n].matrix for x in r] for n in deform])
for a, end in (("idle", 90), ("walk", WN), ("attack", 36), ("shoot", 30), ("hit", 18), ("death", 66)):
    arm.animation_data.action = bpy.data.actions[a]; lag = 0; low = []; slip = 0; M = {}; prev = None
    for f in range(0, end + 1):
        S.frame_set(f); M[f] = snap()
        for t in "LR": lag = max(lag, (PB["foot_" + t].tail - PB["mch_foot_" + t].tail).length)
        if a == "walk":
            x = PB["foot_L"].tail.x
            if prev is not None and f / WN < DUTY - .001: slip = max(slip, abs((prev - x) - SPEED / 30))
            prev = x
        if f % 3 == 0:
            z = 9
            for o in meshes:
                e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); c_ = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", c_); z = min(z, c_[2::3].min())
            low.append(round(z, 2))
    step = max(np.abs(M[f + 1] - M[f]).max() for f in range(end)); print("CHK %-5s ends differ %.4f | feet off target %.3f m | biggest frame step %.3f | lowest point %.2f..%.2f %s%s" % (a, np.abs(M[0] - M[end]).max(), lag, step, min(low), max(low), low[-1], " | slide %.4f m/frame, speed %.2f m/s" % (slip, SPEED) if a == "walk" else ""))
S.frame_set(66); dg = bpy.context.evaluated_depsgraph_get(); e = bodyo.evaluated_get(dg); V = np.array([v.co[:] for v in e.data.vertices])
print("CHK death resting heights by x:", [(int(x), round(float(V[(V[:, 0] >= x) & (V[:, 0] < x + 1), 2].min()), 2)) for x in range(-9, 7) if ((V[:, 0] >= x) & (V[:, 0] < x + 1)).any()])
ow = owner(bodyo); print("CHK death lowest by bone:", sorted((round(float(V[ow == n, 2].min()), 2), n) for n in set(ow))[:9])
for m in subs: m.show_viewport = True
arm.animation_data.action = bpy.data.actions["idle"]; S.frame_start, S.frame_end = 0, 90; S.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=DST); print("CHK DONE")
