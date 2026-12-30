"""Skeleton, skin weights and animator controls for the Triceratops (same bone names and conventions as trex_rigged).
blender --background --factory-startup --python rig_trike.py -- <id> <model.blend> <out.blend>"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
ID, SRC, OUT = sys.argv[-3:]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); C = __import__("spec_" + ID)
bpy.ops.wm.open_mainfile(filepath=SRC); S = bpy.context.scene
G = C.G; LOW = S["low"]
def P(x, z, y=0): return Vector((x, y, z - LOW)) * G
O = bpy.data.objects; sk, un = O[ID + "_Body"], O["Uncut"]
small = [o for o in O if o.type == "MESH" and o not in (sk, un)]
for o in small: M = o.matrix_world.copy(); o.data = o.data.copy(); o.data.transform(M); o.matrix_world = Matrix(); o.modifiers.clear()
cos = lambda o: np.array([v.co[:] for v in o.data.vertices])
def centre(o): a = cos(o); return Vector((a.min(0) + a.max(0)) / 2)
side = lambda y: "R" if y < 0 else "L"
eyes = {side(centre(o).y): centre(o) for o in small if o.name.startswith("Eyeball")}
# ---- bones: name, head, tail, parent, deform ----
SP, TX = C.SPINE, C.TAIL
B = [("root", (0, 0, 0), (.5 * G, 0, 0), None, 0)]; prev = "root"
for n, a, b in zip(("hips", "spine_1", "spine_2", "chest", "neck_1", "neck_2", "neck_3"), SP, SP[1:]): B.append((n, P(*a), P(*b), prev, 1)); prev = n
B += [("head", P(*SP[-1]), P(*C.HEADTIP), "neck_3", 1), ("jaw", P(*C.JAWB[0]), P(*C.JAWB[1]), "head", 1)]
for i in range(6): B.append(("tail_%d" % (i + 1), P(*TX[i]), P(*TX[i + 1]), "hips" if i == 0 else "tail_%d" % i, 1))
B.append(("mount_weapon", P(*C.MOUNT), P(*C.MOUNT) + Vector((0, 0, .15 * G)), "spine_2", 0))      # its rest axes match the exported model axes exactly
for s, t in ((1, "L"), (-1, "R")):
    V = lambda x, y, z: P(x, z, s * y); (hip, knee, ankle, ball, toe), (sh, el, wr, palm, tip) = ([V(*q) for q in L] for L in (C.LEGJ, C.ARMJ)); by, kz = C.LEGJ[3][1], C.LEGJ[1][2]
    B += [("thigh_" + t, hip, knee, "hips", 1), ("shin_" + t, knee, ankle, "thigh_" + t, 1), ("foot_" + t, ankle, ball, "shin_" + t, 1), ("toes_" + t, ball, toe, "foot_" + t, 1),
          ("arm_" + t, sh, el, "chest", 1), ("forearm_" + t, el, wr, "arm_" + t, 1), ("hand_" + t, wr, palm, "forearm_" + t, 1), ("ctrl_hand_" + t, palm, palm + Vector((.37, 0, 0)), "root", 0), ("ctrl_wrist_" + t, palm, wr, "ctrl_hand_" + t, 0), ("mch_hand_" + t, wr, palm, "ctrl_wrist_" + t, 0), ("ctrl_elbow_" + t, V(.7, C.ARMJ[1][1], C.ARMJ[1][2]), V(.55, C.ARMJ[1][1], C.ARMJ[1][2]), "root", 0), ("eye_" + t, eyes[t], eyes[t] + Vector((.38, s, .06)).normalized() * .1 * G, "head", 1),
          ("ctrl_foot_" + t, ball, ball + Vector((.37 * G, 0, 0)), "root", 0), ("ctrl_heel_" + t, ball, ankle, "ctrl_foot_" + t, 0), ("ctrl_toes_" + t, ball, toe, "ctrl_foot_" + t, 0), ("mch_foot_" + t, ankle, ball, "ctrl_heel_" + t, 0), ("ctrl_knee_" + t, V(1.6, C.LEGJ[1][1], kz), V(1.75, C.LEGJ[1][1], kz), "root", 0)]
arm = O.new("Dino_Rig", bpy.data.armatures.new("Dino_Rig")); S.collection.objects.link(arm)
def only(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]
only(arm); bpy.ops.object.mode_set(mode="EDIT"); eb = arm.data.edit_bones
for n, h, t, p, df in B:
    b = eb.new(n); b.head, b.tail = h, t; b.use_deform = bool(df)
    if p: b.parent = eb[p]; b.use_connect = (eb[p].tail - b.head).length < 1e-5 and not n.startswith(("ctrl", "mch"))
    d = (b.tail - b.head).normalized(); b.align_roll(Vector((0, 0, 1)) if abs(d.z) < .8 else Vector((0, -1, 0)) if n == "mount_weapon" else Vector((1, 0, 0)))
bpy.ops.object.mode_set(mode="OBJECT"); arm.data.display_type = "OCTAHEDRAL"; arm.show_in_front = True
# ---- body weights: heat weighting on the uncut body, then an analytic jaw split along the lip ----
manual = ("jaw", "eye_L", "eye_R")
for n in manual: arm.data.bones[n].use_deform = False
only(un, arm); bpy.ops.object.parent_set(type="ARMATURE_AUTO")
for n in manual: arm.data.bones[n].use_deform = True
names = [b.name for b in arm.data.bones if b.use_deform]; ix = {n: i for i, n in enumerate(names)}; W0 = np.zeros((len(un.data.vertices), len(names))); gn = {g.index: g.name for g in un.vertex_groups}
for v in un.data.vertices:
    for g in v.groups: W0[v.index, ix[gn[g.group]]] = g.weight
def tree(pts, idx): kd = KDTree(len(idx)); [kd.insert(pts[i], int(i)) for i in idx]; kd.balance(); return kd
uc = cos(un); ok = W0.sum(1) >= 1e-4; zero = int((~ok).sum()); assert zero < 400, "heat weighting failed: %d" % zero
kd = tree(uc, np.nonzero(ok)[0])
for i in np.nonzero(~ok)[0]: W0[i] = W0[kd.find(uc[i])[1]]
def sample(pts, kd, src, n=3):
    out = np.zeros((len(pts), src.shape[1]))
    for i, p in enumerate(pts):
        for _, j, ds in kd.find_n(p, n): out[i] += src[j] / (ds + 1e-5)
    return out / out.sum(1, keepdims=True)
co = cos(sk); W = sample(co, tree(uc, range(len(uc))), W0); O.remove(un)
sstep = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
for n in names:
    if n.endswith("_L"): W[co[:, 1] < -.015 * G, ix[n]] = 0
    if n.endswith("_R"): W[co[:, 1] > .015 * G, ix[n]] = 0
W[W.sum(1) < 1e-6, ix["hips"]] = 1; W /= W.sum(1, keepdims=True)
X, Zc = co[:, 0] / G, co[:, 2] / G + LOW; x0, zl = C.SKULL[0][0], C.LIP[0][1]; up = (Zc > zl - .2) & (X > x0 - .12); solid = sstep(x0 - .02, x0 + .12, X + np.clip(Zc - zl - .06, -.1, .1) * .5) * up      # the skull is rigid
FC, FU, FN = (np.array(q) for q in (C.FC, C.FU, C.FN)); rel = np.c_[X, co[:, 1], Zc] - FC; fr = np.hypot(rel @ FU, co[:, 1]); solid = np.maximum(solid, (np.abs(rel @ FN + C.FBEND * co[:, 1] ** 2) < .19) & (fr > .47) & (fr < 1.7) & (X < 3.62))      # and so is the frill
neck_zone = sstep(2.2, 2.6, X); W *= (1 - solid)[:, None]; W[:, ix["head"]] += solid
_g = C.CORNER + (C.SNOUT + .08 - C.CORNER) * np.arange(-20, 61) / 60; lz = np.interp(X, _g, np.interp(_g, *zip(*C.LIP))); below = lz - Zc; band = .0002 + .035 * C.FEAT * (1 - sstep(C.CORNER - .005, C.CORNER + .07 * C.FEAT, X)) + np.clip(C.CORNER - X, 0, 1) * .5
jw = sstep(-band, band, below) * sstep(C.CORNER - .16 * C.FEAT, C.CORNER - .02, X + np.clip(zl - .09 - Zc, 0, .1) * .1); W[:, ix["jaw"]] = W[:, ix["head"]] * jw; W[:, ix["head"]] *= 1 - jw
E = np.array([e.vertices[:] for e in sk.data.edges]); deg = np.bincount(E.ravel(), minlength=len(co))[:, None]; hold = (sstep(C.CORNER - .07 * C.FEAT, C.CORNER + .01, X) * up)[:, None]
for _ in range(6): A = np.zeros_like(W); np.add.at(A, E[:, 0], W[E[:, 1]]); np.add.at(A, E[:, 1], W[E[:, 0]]); W = W * (.5 + .5 * hold) + A / deg * .5 * (1 - hold)
def clean(W): W = W.copy(); cut = np.sort(W, 1)[:, -4][:, None]; W[W < cut] = 0; W[W < .004] = 0; return W / W.sum(1, keepdims=True)
W = clean(W); stat = {}
def put(o, rows):
    rows = clean(rows); o.vertex_groups.clear()
    for n in names: o.vertex_groups.new(name=n)
    for i, r in enumerate(rows):
        for k in np.nonzero(r)[0]: o.vertex_groups[int(k)].add([i], float(r[k]), "REPLACE")
    o.parent = arm; o.modifiers.new("Rig", "ARMATURE").object = arm; stat[o.name] = int((rows > 0).sum(1).max())
put(sk, W)
rigid = {}
for o in small:
    k = o.name.split(".")[0]; c = centre(o); t = side(c.y); b = {"LowTooth": "jaw", "Tongue": "jaw", "UpTooth": "head", "EyeRim": "head", "Eyelid": "head", "Eyeball": "eye_" + t, "Pupil": "eye_" + t, "Hoof": ("hand_" if c.x > 1.2 else "toes_") + t, "Horn": "head", "FrillPoint": "head"}[k]
    rigid.setdefault(k, set()).add(b); o.vertex_groups.clear(); o.vertex_groups.new(name=b).add(range(len(o.data.vertices)), 1, "REPLACE"); o.parent = arm; o.modifiers.new("Rig", "ARMATURE").object = arm
print("STEP unweighted before fill", zero, "| max influences", stat, "| rigid", {k: sorted(v) for k, v in rigid.items()})
# ---- controls: feet are IK, knees aim at a pole, everything else is posed directly ----
pb = arm.pose.bones
for t in "LR":
    c = pb["shin_" + t].constraints.new("IK"); c.name = "Leg IK"; c.target = arm; c.subtarget = "mch_foot_" + t; c.chain_count = 2; c.pole_target = arm; c.pole_subtarget = "ctrl_knee_" + t
    c = pb["forearm_" + t].constraints.new("IK"); c.name = "Arm IK"; c.target = arm; c.subtarget = "mch_hand_" + t; c.chain_count = 2; c.pole_target = arm; c.pole_subtarget = "ctrl_elbow_" + t; q = pb["hand_" + t].constraints.new("COPY_ROTATION"); q.name = "Follow control"; q.target = arm; q.subtarget = "mch_hand_" + t
    for b, tg in (("foot_", "mch_foot_"), ("toes_", "ctrl_toes_")): q = pb[b + t].constraints.new("COPY_ROTATION"); q.name = "Follow control"; q.target = arm; q.subtarget = tg + t
def drift(t, ns): bpy.context.view_layer.update(); return max((pb[n + t].tail - arm.data.bones[n + t].tail_local).length for n in ns)
for t in "LR":      # find the pole angle that leaves the rest pose exactly where it was modelled
    for low_, ns in (("shin_", ("thigh_", "shin_", "foot_", "toes_")), ("forearm_", ("arm_", "forearm_", "hand_"))):
        k = pb[low_ + t].constraints[0]
        def test(a): k.pole_angle = a; return drift(t, ns)
        a0 = min(np.linspace(-math.pi, math.pi, 25), key=test); st = math.pi / 12
        while st > 1e-5: a0 = min((a0 - st, a0, a0 + st), key=test); st *= .5
        print("STEP rest drift %s%s %.6f m" % (low_, t, test(a0)))
wc = bpy.data.collections.new("Rig_Shapes"); S.collection.children.link(wc)
def shape(n, v, e): m = bpy.data.meshes.new(n); m.from_pydata(v, e, []); o = O.new(n, m); wc.objects.link(o); return o
ring = shape("Shape_Ring", [(math.cos(a), 0, math.sin(a)) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], [(i, (i + 1) % 32) for i in range(32)])
flat = shape("Shape_Box", [(-.5, -.45, 0), (.5, -.45, 0), (.5, 1.15, 0), (-.5, 1.15, 0)], [(0, 1), (1, 2), (2, 3), (3, 0)])
dia = shape("Shape_Point", [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(a, b) for a in range(6) for b in range(a) if a // 2 != b // 2])
wc.hide_viewport = wc.hide_render = True; col = {k: arm.data.collections.new(k) for k in ("Body", "Legs (automatic)", "Controls", "Mechanism")}
def look(n, sh, r, pal, y=0): p = pb[n]; p.custom_shape = sh; p.use_custom_shape_bone_size = False; r = tuple(q * G for q in r) if isinstance(r, tuple) else (r * G,) * 3; p.custom_shape_scale_xyz = r; p.color.palette = pal; p.custom_shape_translation = (0, y if n in ("hips",) or n[:4] in ("spin", "ches", "neck", "tail") else y * G, 0)
for b in arm.data.bones: n = b.name; col["Mechanism" if n.startswith("mch") else "Controls" if n.startswith("ctrl") or n == "root" else "Legs (automatic)" if n[:-2] in ("thigh", "shin", "foot", "toes", "arm", "forearm", "hand") else "Body"].assign(b)
for n, r in dict(hips=1.05, spine_1=1.1, spine_2=1.12, chest=1.05, neck_1=.8, neck_2=.7, neck_3=.6, tail_1=.7, tail_2=.52, tail_3=.38, tail_4=.27, tail_5=.2, tail_6=.14).items(): look(n, ring, r, "THEME04", arm.data.bones[n].length * .5)
look("head", ring, .62, "THEME09", .8); look("jaw", ring, .25, "THEME01", 1.2); look("root", flat, (1.6, 1.6, 1), "THEME11"); look("mount_weapon", dia, .08, "THEME03")
for t, p in (("L", "THEME04"), ("R", "THEME01")):
    look("ctrl_foot_" + t, flat, (.36, .4, 1), p); look("ctrl_heel_" + t, ring, .12, p, .38); look("ctrl_toes_" + t, ring, .1, p, .3); look("ctrl_knee_" + t, dia, .06, p)
    look("eye_" + t, ring, .09, p, .1); look("ctrl_hand_" + t, flat, (.5, .5, 1), p); look("ctrl_wrist_" + t, ring, .22, p, .3); look("ctrl_elbow_" + t, dia, .1, p); pb["ctrl_elbow_" + t].lock_rotation = (True,) * 3
    for n in ("thigh_", "shin_", "foot_", "toes_", "arm_", "forearm_", "hand_"): arm.data.bones[n + t].hide_select = True
    pb["ctrl_knee_" + t].lock_rotation = (True,) * 3
col["Mechanism"].is_visible = False; col["Legs (automatic)"].is_visible = False
for p in pb: p.rotation_mode = "QUATERNION"
arm["facing"] = "+X"; bpy.ops.wm.save_as_mainfile(filepath=OUT); print("STEP bones %d, deforming %d; DONE" % (len(pb), len(names)))
