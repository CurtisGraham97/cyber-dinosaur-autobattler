"""Rig the T-Rex. args: out.blend"""
import bpy, math, sys, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
D = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(D, "t9_model.blend"))
K, TH, HX, HZ = .00149, math.radians(-4), 3.66, 3.13
def HL(px, py, y=0): u, v = (px - 770) * K, (400 - py) * K; return Vector((HX + u * math.cos(TH) - v * math.sin(TH), y, HZ + u * math.sin(TH) + v * math.cos(TH)))
LIPPX = ((770, 402), (850, 432), (950, 462), (1050, 487), (1130, 493), (1200, 490), (1260, 480), (1340, 480), (1430, 498), (1520, 515), (1610, 504), (1680, 478), (1750, 432))
sk = bpy.data.objects["TRex_Body"]; un = bpy.data.objects["Uncut"]; small = [o for o in bpy.data.objects if o.type == "MESH" and o not in (sk, un)]
for o in small:
    M = o.matrix_world.copy(); o.data = o.data.copy(); o.data.transform(M); o.matrix_world = Matrix(); o.modifiers.clear()
def centre(o): a = np.array([v.co[:] for v in o.data.vertices]); return Vector((a.min(0) + a.max(0)) / 2)
eyes = {("R" if centre(o).y < 0 else "L"): centre(o) for o in small if o.name.startswith("Eyeball")}
# ---- bones: name, head, tail, parent, deform, connected ----
B = [("root", (0, 0, 0), (.8, 0, 0), None, 0), ("hips", (-.1, 0, 3.05), (.55, 0, 3.02), "root", 1), ("spine_1", (.55, 0, 3.02), (1.15, 0, 2.95), "hips", 1), ("spine_2", (1.15, 0, 2.95), (1.75, 0, 2.86), "spine_1", 1),
     ("chest", (1.75, 0, 2.86), (2.4, 0, 2.86), "spine_2", 1), ("neck_1", (2.4, 0, 2.86), (2.88, 0, 3.0), "chest", 1), ("neck_2", (2.88, 0, 3.0), (3.32, 0, 3.1), "neck_1", 1), ("neck_3", (3.32, 0, 3.1), (3.72, 0, 3.17), "neck_2", 1),
     ("head", (3.72, 0, 3.17), tuple(HL(1720, 350)), "neck_3", 1), ("jaw", tuple(HL(800, 430)), tuple(HL(1690, 590)), "head", 1)]
TX = [(-.1, 3.05), (-1.2, 3.08), (-2.3, 3.06), (-3.4, 3.07), (-4.5, 3.11), (-5.6, 3.26), (-6.85, 3.73)]
for i in range(6): B.append(("tail_%d" % (i + 1), (TX[i][0], 0, TX[i][1]), (TX[i + 1][0], 0, TX[i + 1][1]), "hips" if i == 0 else "tail_%d" % i, 1))
for s, t in ((1, "L"), (-1, "R")):
    P = lambda x, y, z: (x, s * y, z)
    hip, knee, ankle, ball, toe = P(.05, .5, 2.8), P(.36, .6, 1.88), P(-.27, .605, 1.1), P(.05, .6, .2), P(.62, .6, .12)
    B += [("thigh_" + t, hip, knee, "hips", 1), ("shin_" + t, knee, ankle, "thigh_" + t, 1), ("foot_" + t, ankle, ball, "shin_" + t, 1), ("toes_" + t, ball, toe, "foot_" + t, 1),
          ("arm_" + t, P(2.17, .6, 2.55), P(2.4, .73, 2.05), "chest", 1), ("forearm_" + t, P(2.4, .73, 2.05), P(2.64, .7, 1.73), "arm_" + t, 1), ("hand_" + t, P(2.64, .7, 1.73), P(2.67, .7, 1.48), "forearm_" + t, 1),
          ("eye_" + t, tuple(eyes[t]), tuple(eyes[t] + Vector((.68, s, 0)).normalized() * .15), "head", 1),
          ("ctrl_foot_" + t, ball, P(.65, .6, .2), "root", 0), ("ctrl_heel_" + t, ball, P(-.27, .605, 1.1), "ctrl_foot_" + t, 0), ("ctrl_toes_" + t, ball, toe, "ctrl_foot_" + t, 0),
          ("mch_foot_" + t, ankle, ball, "ctrl_heel_" + t, 0), ("ctrl_knee_" + t, P(1.75, .6, 1.95), P(2.0, .6, 1.95), "root", 0)]
arm = bpy.data.objects.new("TRex_Rig", bpy.data.armatures.new("TRex_Rig")); bpy.context.scene.collection.objects.link(arm)
bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
for n, h, t, p, df in B:
    b = eb.new(n); b.head, b.tail = h, t; b.use_deform = bool(df)
    if p: b.parent = eb[p]; b.use_connect = (eb[p].tail - b.head).length < 1e-5 and not n.startswith(("ctrl", "mch"))
    d = (b.tail - b.head).normalized(); b.align_roll(Vector((0, 0, 1)) if abs(d.z) < .8 else Vector((1, 0, 0)))
bpy.ops.object.mode_set(mode="OBJECT"); arm.data.display_type = "OCTAHEDRAL"; arm.show_in_front = True
# ---- skin weights: heat weighting, then an analytic jaw split along the lip ----
for n in ("jaw", "eye_L", "eye_R"): arm.data.bones[n].use_deform = False
bpy.ops.object.select_all(action="DESELECT"); un.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.parent_set(type="ARMATURE_AUTO")
for n in ("jaw", "eye_L", "eye_R"): arm.data.bones[n].use_deform = True
names = [b.name for b in arm.data.bones if b.use_deform]; ix = {n: i for i, n in enumerate(names)}; N = len(un.data.vertices); W = np.zeros((N, len(names)))
gn = {g.index: g.name for g in un.vertex_groups}
for v in un.data.vertices:
    for g in v.groups: W[v.index, ix[gn[g.group]]] = g.weight
co = np.array([v.co[:] for v in un.data.vertices]); zero = int((W.sum(1) < 1e-4).sum())
if zero:    # copy from nearest weighted vertex
    kd = KDTree(N); ok = W.sum(1) >= 1e-4
    for i in np.nonzero(ok)[0]: kd.insert(co[i], int(i))
    kd.balance()
    for i in np.nonzero(~ok)[0]: W[i] = W[kd.find(co[i])[1]]
assert zero < 50, "heat weighting failed"
kd = KDTree(N)
for i in range(N): kd.insert(co[i], i)
kd.balance(); W0 = W; N = len(sk.data.vertices); co = np.array([v.co[:] for v in sk.data.vertices]); W = np.zeros((N, len(names)))
for i in range(N):
    for _, j, ds in kd.find_n(co[i], 3): W[i] += W0[j] / (ds + 1e-5)
bpy.data.objects.remove(un); sk.parent = arm; sk.modifiers.new("Rig", "ARMATURE").object = arm
W /= W.sum(1, keepdims=True)
sstep = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# no leg pull on the opposite side, no arm pull on the head
for n in names:
    if n.endswith("_L"): W[co[:, 1] < -.02, ix[n]] = 0
    if n.endswith("_R"): W[co[:, 1] > .02, ix[n]] = 0
# back to head-profile coordinates
rx, rz = co[:, 0] - HX, co[:, 2] - HZ; u = rx * math.cos(TH) + rz * math.sin(TH); w = -rx * math.sin(TH) + rz * math.cos(TH); px, py = 770 + u / K, 400 - w / K
solid = sstep(690, 860, px)      # skull is rigid: gather everything there onto the head
W *= (1 - solid)[:, None]; W[:, ix["head"]] += solid
_g = 905 + 895 * np.arange(91) / 90; lip = np.interp(px, _g, np.interp(_g, *zip(*LIPPX)) + 5); lip = np.where(px < 905, np.interp(px, *zip(*LIPPX)) + 5, lip); below = (py - lip) * K
band = .0002 + .11 * (1 - sstep(900, 1040, px)) + np.clip((905 - px) * K, 0, 1) * .5
jw = sstep(-band, band, below) * sstep(705, 880, px + np.clip(py - 560, 0, 200) * .15)
W[:, ix["jaw"]] = W[:, ix["head"]] * jw; W[:, ix["head"]] *= 1 - jw
# relax the weights over the surface everywhere except the lips
E = np.array([e.vertices[:] for e in sk.data.edges]); deg = np.bincount(E.ravel(), minlength=N)[:, None]; hold = sstep(840, 930, px)[:, None]
for _ in range(6):
    A = np.zeros_like(W); np.add.at(A, E[:, 0], W[E[:, 1]]); np.add.at(A, E[:, 1], W[E[:, 0]]); W = W * (.5 + .5 * hold) + (A / deg) * .5 * (1 - hold)
cut = np.sort(W, 1)[:, -4][:, None]; W[W < cut] = 0; W[W < .004] = 0; W /= W.sum(1, keepdims=True)
sk.vertex_groups.clear()
def put(o, rows):
    for n in names: o.vertex_groups.new(name=n)
    for i, r in enumerate(rows):
        for k in np.nonzero(r)[0]: o.vertex_groups[int(k)].add([i], float(r[k]), "REPLACE")
put(sk, W)
kd = KDTree(N)
for i in range(N): kd.insert(co[i], i)
kd.balance(); rigid = {}
for o in small:
    k = o.name.split(".")[0]; c = centre(o); side = "R" if c.y < 0 else "L"
    if k in ("LowTooth", "Tongue"): b = "jaw"
    elif k in ("Eyeball", "Pupil"): b = "eye_" + side
    elif k in ("Tooth", "EyeRim"): b = "head"
    elif k == "FingerClaw": b = "hand_" + side
    elif k == "ToeClaw": b = "toes_" + side
    else: b = names[int(np.argmax(W[kd.find(c)[1]]))]
    rigid.setdefault(k, set()).add(b); o.vertex_groups.clear(); o.vertex_groups.new(name=b).add(range(len(o.data.vertices)), 1, "REPLACE"); o.parent = arm; o.modifiers.new("Rig", "ARMATURE").object = arm
print("STEP unweighted before fill", zero, "| max influences", int((W > 0).sum(1).max()), "| rigid", {k: sorted(v) for k, v in rigid.items()})
# ---- controls ----
pb = arm.pose.bones
for t in "LR":
    c = pb["shin_" + t].constraints.new("IK"); c.name = "Leg IK"; c.target = arm; c.subtarget = "mch_foot_" + t; c.chain_count = 2; c.pole_target = arm; c.pole_subtarget = "ctrl_knee_" + t
    th, sh, po = (arm.data.bones[n + t] for n in ("thigh_", "shin_", "ctrl_knee_")); base = th.head_local; ax = sh.tail_local - base
    nor = ax.cross(po.head_local - base); proj = nor.cross(th.tail_local - th.head_local); xa = th.x_axis if False else th.matrix_local.to_3x3().col[0]
    an = xa.angle(proj); c.pole_angle = -an if xa.cross(proj).angle(th.tail_local - th.head_local) < 1 else an
    for b, tg in (("foot_", "mch_foot_"), ("toes_", "ctrl_toes_")):
        c = pb[b + t].constraints.new("COPY_ROTATION"); c.name = "Follow control"; c.target = arm; c.subtarget = tg + t
bpy.context.view_layer.update()
def drift(): return max((pb[n + t].tail - arm.data.bones[n + t].tail_local).length for n in ("thigh_", "shin_", "foot_", "toes_") for t in "LR")
dv = drift()
if dv > .01:
    for t in "LR": k = pb["shin_" + t].constraints[0]; k.pole_angle = -k.pole_angle
    bpy.context.view_layer.update()
print("STEP rest pose drift %.5f -> %.5f" % (dv, drift()))
# tidy viewport: shapes, colours, collections
wc = bpy.data.collections.new("Rig_Shapes"); bpy.context.scene.collection.children.link(wc)
def shape(n, v, e): m = bpy.data.meshes.new(n); m.from_pydata(v, e, []); o = bpy.data.objects.new(n, m); wc.objects.link(o); return o
ring = shape("Shape_Ring", [(math.cos(a), 0, math.sin(a)) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], [(i, (i + 1) % 32) for i in range(32)])
flat = shape("Shape_Box", [(-.5, -.45, 0), (.5, -.45, 0), (.5, 1.15, 0), (-.5, 1.15, 0)], [(0, 1), (1, 2), (2, 3), (3, 0)])
dia = shape("Shape_Point", [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(a, b) for a in range(6) for b in range(a) if a // 2 != b // 2])
wc.hide_viewport = wc.hide_render = True
col = {k: arm.data.collections.new(k) for k in ("Body", "Legs (automatic)", "Controls", "Mechanism")}
def look(n, sh, r, pal, y=0): p = pb[n]; p.custom_shape = sh; p.use_custom_shape_bone_size = False; p.custom_shape_scale_xyz = (r,) * 3 if not isinstance(r, tuple) else r; p.color.palette = pal; p.custom_shape_translation = (0, y, 0)
for b in arm.data.bones:
    n = b.name; k = "Mechanism" if n.startswith("mch") else "Controls" if n.startswith("ctrl") or n == "root" else "Legs (automatic)" if n[:-2] in ("thigh", "shin", "foot", "toes") else "Body"; col[k].assign(b)
for n, r in dict(hips=1.15, spine_1=1.1, spine_2=1.12, chest=1.05, neck_1=.8, neck_2=.7, neck_3=.65, tail_1=.85, tail_2=.65, tail_3=.52, tail_4=.42, tail_5=.33, tail_6=.24).items(): look(n, ring, r, "THEME04", arm.data.bones[n].length * .5)
look("head", ring, .62, "THEME09", .7); look("jaw", ring, .3, "THEME01", 1.15); look("root", flat, (3.2, 3.2, 1), "THEME11")
for t, p in (("L", "THEME04"), ("R", "THEME01")):
    look("ctrl_foot_" + t, flat, (.75, .75, 1), p); look("ctrl_heel_" + t, ring, .28, p, .95); look("ctrl_toes_" + t, ring, .2, p, .5); look("ctrl_knee_" + t, dia, .1, p)
    for n, r in (("arm_", .2), ("forearm_", .15), ("hand_", .13), ("eye_", .07)): look(n + t, ring, r, p, .15)
    for n in ("thigh_", "shin_", "foot_", "toes_"): arm.data.bones[n + t].hide_select = True
col["Mechanism"].is_visible = False; col["Legs (automatic)"].is_visible = False
for n in ("ctrl_knee_L", "ctrl_knee_R"): pb[n].lock_rotation = (True,) * 3
for p in pb: p.rotation_mode = "QUATERNION"
arm["facing"] = "+X"
bpy.ops.wm.save_as_mainfile(filepath=OUT); print("STEP bones %d, deforming %d; DONE" % (len(pb), len(names)))
