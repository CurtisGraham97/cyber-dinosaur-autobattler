"""Skeleton, skin weights and animator controls for the Utahraptor (same bone names and conventions as trex_rigged).
blender --background --factory-startup --python rig_utahraptor.py -- <rig_model.blend from the build script's "rig" mode> <out.blend>"""
import bpy, math, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
SRC, OUT = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=SRC); S = bpy.context.scene
K, PX0, PY0 = .0130, 290, 212
def P(px, py, y=0): return Vector(((px - PX0) * K, y, (PY0 - py) * K + .004))
LIP = ((378, 47), (390, 44), (398, 43), (406, 41.5), (414, 39.6), (422, 37.5), (430, 35.2), (436, 33.4), (441, 31.6), (446, 29.5))
O = bpy.data.objects; sk, un, wings, tailf, plume = (O[n] for n in ("Utahraptor_Body", "Uncut", "Utahraptor_WingFeathers", "Utahraptor_TailFeathers", "Utahraptor_Plumage"))
small = [o for o in O if o.type == "MESH" and o not in (sk, un, wings, tailf, plume)]
for o in small: M = o.matrix_world.copy(); o.data = o.data.copy(); o.data.transform(M); o.matrix_world = Matrix(); o.modifiers.clear()
cos = lambda o: np.array([v.co[:] for v in o.data.vertices])
def centre(o): a = cos(o); return Vector((a.min(0) + a.max(0)) / 2)
side = lambda y: "R" if y < 0 else "L"
eyes = {side(centre(o).y): centre(o) for o in small if o.name.startswith("Eyeball")}
# ---- bones: name, head, tail, parent, deform ----
SP = [(284, 94), (302, 90), (318, 89), (333, 90), (350, 86), (360, 70), (368, 56), (376, 43)]; TX = [(284, 94), (250, 107), (212, 111), (172, 115.5), (132, 116), (92, 107), (46, 85)]
B = [("root", (0, 0, 0), (.5, 0, 0), None, 0)]; prev = "root"
for n, a, b in zip(("hips", "spine_1", "spine_2", "chest", "neck_1", "neck_2", "neck_3"), SP, SP[1:]): B.append((n, P(*a), P(*b), prev, 1)); prev = n
B += [("head", P(*SP[-1]), P(443, 24), "neck_3", 1), ("jaw", P(384, 46), P(441, 39), "head", 1)]
for i in range(6): B.append(("tail_%d" % (i + 1), P(*TX[i]), P(*TX[i + 1]), "hips" if i == 0 else "tail_%d" % i, 1))
B.append(("mount_weapon", P(328, 58), P(328, 58) + Vector((0, 0, .15)), "chest", 0))      # its rest axes match the exported model axes exactly
for s, t in ((1, "L"), (-1, "R")):
    V = lambda x, y, z: Vector((x, s * y, z)); A = lambda px, py, y: P(px, py, s * y)
    hip, knee, ankle, ball, toe = V(.03, .2, 1.4), V(.2, .25, .93), V(-.105, .247, .42), V(.035, .24, .085), V(.37, .245, .04); sh, el, wr, tip = A(345, 109, .37), A(372, 109, .52), A(404, 120, .71), A(421, 143, .825)
    B += [("thigh_" + t, hip, knee, "hips", 1), ("shin_" + t, knee, ankle, "thigh_" + t, 1), ("foot_" + t, ankle, ball, "shin_" + t, 1), ("toes_" + t, ball, toe, "foot_" + t, 1),
          ("sickle_1_" + t, V(.075, .178, .075), V(.157, .178, .245), "foot_" + t, 1), ("sickle_2_" + t, V(.157, .178, .245), V(.29, .178, .33), "sickle_1_" + t, 1),
          ("arm_" + t, sh, el, "chest", 1), ("forearm_" + t, el, wr, "arm_" + t, 1), ("hand_" + t, wr, tip, "forearm_" + t, 1), ("eye_" + t, eyes[t], eyes[t] + Vector((.38, s, .06)).normalized() * .1, "head", 1),
          ("ctrl_foot_" + t, ball, V(.4, .24, .085), "root", 0), ("ctrl_heel_" + t, ball, ankle, "ctrl_foot_" + t, 0), ("ctrl_toes_" + t, ball, toe, "ctrl_foot_" + t, 0), ("mch_foot_" + t, ankle, ball, "ctrl_heel_" + t, 0), ("ctrl_knee_" + t, V(1.0, .25, .95), V(1.15, .25, .95), "root", 0)]
arm = O.new("Utahraptor_Rig", bpy.data.armatures.new("Utahraptor_Rig")); S.collection.objects.link(arm)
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
uc = cos(un); ok = W0.sum(1) >= 1e-4; zero = int((~ok).sum()); assert zero < 60, "heat weighting failed: %d" % zero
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
    if n.endswith("_L"): W[co[:, 1] < -.015, ix[n]] = 0
    if n.endswith("_R"): W[co[:, 1] > .015, ix[n]] = 0
W[W.sum(1) < 1e-6, ix["hips"]] = 1; W /= W.sum(1, keepdims=True)
def pxpy(c): return c[:, 0] / K + PX0, PY0 - (c[:, 2] - .004) / K
px, py = pxpy(co); up = (py < 66) & (px > 360); solid = sstep(374, 388, px + np.clip(45 - py, -14, 8) * .5) * up      # the skull is rigid
W *= (1 - solid)[:, None]; W[:, ix["head"]] += solid
lip = np.interp(px, *zip(*LIP)) + .5; below = (py - lip) * K; band = .0002 + .05 * (1 - sstep(392.5, 399, px)) + np.clip((393 - px) * K, 0, 1) * .5
jw = sstep(-band, band, below) * sstep(376, 390, px + np.clip(py - 54, 0, 12) * .1); W[:, ix["jaw"]] = W[:, ix["head"]] * jw; W[:, ix["head"]] *= 1 - jw
E = np.array([e.vertices[:] for e in sk.data.edges]); deg = np.bincount(E.ravel(), minlength=len(co))[:, None]; hold = (sstep(388, 394, px) * up)[:, None]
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
# ---- feathers ----
Q = 27      # vertices per flight feather: 9 rows of 3
def quills(o): return cos(o).reshape(-1, Q, 3)
rows = []      # each wing feather is rigid and follows the arm at its own root, so the wing folds and fans like a hand of cards
for q in quills(wings):
    r = q[:3].mean(0); t = side(r[1]); rx = r[0] / K + PX0; a, b = float(sstep(361, 383, rx)), float(sstep(395, 412, rx)); w = np.zeros(len(names)); w[ix["arm_" + t]] = 1 - a; w[ix["forearm_" + t]] = a * (1 - b); w[ix["hand_" + t]] = a * b; rows += [w] * Q
put(wings, np.array(rows))
tb = [ix["hips"]] + [ix["tail_%d" % i] for i in range(1, 7)]; core = np.nonzero((px < 262) & (py < 128))[0]; tw = np.zeros_like(W); tw[:, tb] = W[:, tb]; tw[:, tb[-1]] += 1e-6
line = np.column_stack([co[:, 0], np.zeros(len(co)), np.zeros(len(co))]); kx = tree(line, core); tc = cos(tailf); put(tailf, sample(np.column_stack([tc[:, 0], np.zeros(len(tc)), np.zeros(len(tc))]), kx, tw, 6))      # vanes bend with the tail
kb = tree(co, range(len(co))); put(plume, sample(cos(plume), kb, W))
rigid = {}
for o in small:
    k = o.name.split(".")[0]; c = centre(o); t = side(c.y); b = {"LowTooth": "jaw", "Tongue": "jaw", "UpTooth": "head", "EyeRim": "head", "Eyelid": "head", "Eyeball": "eye_" + t, "Pupil": "eye_" + t, "FingerClaw": "hand_" + t, "ToeClaw": "toes_" + t, "DewClaw": "foot_" + t, "SickleClaw": "sickle_2_" + t}[k]
    rigid.setdefault(k, set()).add(b); o.vertex_groups.clear(); o.vertex_groups.new(name=b).add(range(len(o.data.vertices)), 1, "REPLACE"); o.parent = arm; o.modifiers.new("Rig", "ARMATURE").object = arm
print("STEP unweighted before fill", zero, "| max influences", stat, "| rigid", {k: sorted(v) for k, v in rigid.items()})
# ---- controls: feet are IK, knees aim at a pole, everything else is posed directly ----
pb = arm.pose.bones
for t in "LR":
    c = pb["shin_" + t].constraints.new("IK"); c.name = "Leg IK"; c.target = arm; c.subtarget = "mch_foot_" + t; c.chain_count = 2; c.pole_target = arm; c.pole_subtarget = "ctrl_knee_" + t
    for b, tg in (("foot_", "mch_foot_"), ("toes_", "ctrl_toes_")): q = pb[b + t].constraints.new("COPY_ROTATION"); q.name = "Follow control"; q.target = arm; q.subtarget = tg + t
def drift(t): bpy.context.view_layer.update(); return max((pb[n + t].tail - arm.data.bones[n + t].tail_local).length for n in ("thigh_", "shin_", "foot_", "toes_"))
for t in "LR":      # find the pole angle that leaves the rest pose exactly where it was modelled
    k = pb["shin_" + t].constraints[0]; best = None
    def test(a): k.pole_angle = a; return drift(t)
    a0 = min(np.linspace(-math.pi, math.pi, 25), key=test); st = math.pi / 12
    while st > 1e-5: a0 = min((a0 - st, a0, a0 + st), key=test); st *= .5
    print("STEP rest drift %s %.6f m" % (t, test(a0)))
wc = bpy.data.collections.new("Rig_Shapes"); S.collection.children.link(wc)
def shape(n, v, e): m = bpy.data.meshes.new(n); m.from_pydata(v, e, []); o = O.new(n, m); wc.objects.link(o); return o
ring = shape("Shape_Ring", [(math.cos(a), 0, math.sin(a)) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], [(i, (i + 1) % 32) for i in range(32)])
flat = shape("Shape_Box", [(-.5, -.45, 0), (.5, -.45, 0), (.5, 1.15, 0), (-.5, 1.15, 0)], [(0, 1), (1, 2), (2, 3), (3, 0)])
dia = shape("Shape_Point", [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(a, b) for a in range(6) for b in range(a) if a // 2 != b // 2])
wc.hide_viewport = wc.hide_render = True; col = {k: arm.data.collections.new(k) for k in ("Body", "Legs (automatic)", "Controls", "Mechanism")}
def look(n, sh, r, pal, y=0): p = pb[n]; p.custom_shape = sh; p.use_custom_shape_bone_size = False; p.custom_shape_scale_xyz = (r,) * 3 if not isinstance(r, tuple) else r; p.color.palette = pal; p.custom_shape_translation = (0, y, 0)
for b in arm.data.bones: n = b.name; col["Mechanism" if n.startswith("mch") else "Controls" if n.startswith("ctrl") or n == "root" else "Legs (automatic)" if n[:-2] in ("thigh", "shin", "foot", "toes") else "Body"].assign(b)
for n, r in dict(hips=.6, spine_1=.64, spine_2=.64, chest=.56, neck_1=.36, neck_2=.32, neck_3=.31, tail_1=.4, tail_2=.27, tail_3=.24, tail_4=.3, tail_5=.34, tail_6=.28).items(): look(n, ring, r, "THEME04", arm.data.bones[n].length * .5)
look("head", ring, .3, "THEME09", .35); look("jaw", ring, .12, "THEME01", .68); look("root", flat, (1.6, 1.6, 1), "THEME11"); look("mount_weapon", dia, .08, "THEME03")
for t, p in (("L", "THEME04"), ("R", "THEME01")):
    look("ctrl_foot_" + t, flat, (.36, .4, 1), p); look("ctrl_heel_" + t, ring, .12, p, .38); look("ctrl_toes_" + t, ring, .1, p, .3); look("ctrl_knee_" + t, dia, .06, p)
    for n, r in (("arm_", .22), ("forearm_", .15), ("hand_", .1), ("eye_", .045), ("sickle_1_", .07), ("sickle_2_", .055)): look(n + t, ring, r, p, .08)
    for n in ("thigh_", "shin_", "foot_", "toes_"): arm.data.bones[n + t].hide_select = True
    pb["ctrl_knee_" + t].lock_rotation = (True,) * 3
col["Mechanism"].is_visible = False; col["Legs (automatic)"].is_visible = False
for p in pb: p.rotation_mode = "QUATERNION"
arm["facing"] = "+X"; bpy.ops.wm.save_as_mainfile(filepath=OUT); print("STEP bones %d, deforming %d; DONE" % (len(pb), len(names)))
