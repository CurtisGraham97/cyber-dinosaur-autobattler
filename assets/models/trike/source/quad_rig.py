"""Rigs, animates and exports a four-legged dinosaur to docs/dino_asset_spec.md.

    blender -b --factory-startup --python quad_rig.py -- <layout.py> <cel.blend> <texture_dir> <out.blend> <out.glb>

The layout file describes one dinosaur: joints (in picture pixels), feet and the clips.
Bone names follow the T-Rex rig. Faces +X, so _L is +Y and _R is -Y.
"""
import ast, math, os, sys, tempfile
import bpy, numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree
LAYOUT, CEL, TEXD, OUTB, OUTG = [os.path.abspath(a) for a in sys.argv[sys.argv.index("--") + 1:][:5]]
bpy.ops.wm.open_mainfile(filepath=CEL); S = bpy.context.scene; S.render.fps = 30
def take(path, want):      # pull named definitions out of the build script: one source of truth for the shape
    tr = ast.parse(open(path, encoding="utf-8").read())
    tr.body = [n for n in tr.body if getattr(n, "name", None) in want or isinstance(n, ast.Assign) and ({e.id for t in n.targets for e in ast.walk(t) if isinstance(e, ast.Name) and isinstance(e.ctx, ast.Store)} & want)]
    exec(compile(tr, path, "exec"), globals())
def ramp(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---- clip helpers for the layout file ----
def keys(u, *kv):
    """Smooth curve through (time, value) keys with flat ends and no overshoot."""
    x, y = np.array([k[0] for k in kv], float), np.array([k[1] for k in kv], float)
    if u <= x[0]: return float(y[0])
    if u >= x[-1]: return float(y[-1])
    h, d = np.diff(x), np.diff(y) / np.diff(x); m = np.zeros(len(x)); m[1:-1] = np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0)
    i = min(int(np.searchsorted(x, u, "right")) - 1, len(h) - 1); t = (u - x[i]) / h[i]
    return float((2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * y[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])
class Pose:
    def __init__(s): s.rot, s.hips, s.feet, s.attach, s.ground = {}, np.zeros(6), {k: np.zeros(4) for k in LEGS}, 0, 0
    def turn(s, n, pitch=0, yaw=0, roll=0): s.rot[n] = s.rot.get(n, np.zeros(3)) + np.array((pitch, yaw, roll), float)
    def body(s, x=0, y=0, z=0, pitch=0, yaw=0, roll=0): s.hips = s.hips + np.array((x, y, z, pitch, yaw, roll), float)      # metres, degrees
    def foot(s, leg, x=0, y=0, lift=0, pitch=0): s.feet[leg] = s.feet[leg] + np.array((x, y, lift, pitch), float)          # pitch < 0 rolls onto the toes
    def each(s, names, **k):
        for i, n in enumerate(names): s.turn(n, **{q: (v(i) if callable(v) else v[i] if isinstance(v, (list, tuple)) else v) for q, v in k.items()})
exec(compile(open(LAYOUT, encoding="utf-8").read(), LAYOUT, "exec"))
PXW = W; NKN, TLN = ["neck_%d" % (i + 1) for i in range(len(NK) - 1)], ["tail_%d" % (i + 1) for i in range(len(TL) - 1)]

# ------------------------------------------------------------------ skeleton
body = bpy.data.objects[BODY]; small = [o for o in bpy.data.collections["Small"].objects if o.type == "MESH"]; MOVE = Matrix.Translation((SHIFT * K, 0, 0)); PX0 -= SHIFT
body.data.transform(MOVE)
for o in small: M = o.matrix_world.copy(); o.data = o.data.copy(); o.data.transform(MOVE @ M); o.matrix_world = Matrix(); o.modifiers.clear()
def centre(o): a = np.array([v.co[:] for v in o.data.vertices]); return Vector((a.min(0) + a.max(0)) / 2)
arm = bpy.data.armatures.new(NAME + "_Rig"); rig = bpy.data.objects.new(NAME + "_Rig", arm); S.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
def bone(n, h, t, parent=None, deform=True, up=(0, 0, 1)):
    b = arm.edit_bones.new(n); b.head, b.tail = h, t; b.align_roll(Vector(up)); b.use_deform = deform
    if parent: b.parent = arm.edit_bones[parent]; b.use_connect = deform and (b.parent.tail - b.head).length < 1e-5
FWD = (1, 0, 0); bone("root", (0, 0, 0), (1.5, 0, 0), deform=False); prev = "root"
for n, a, b in SPINE: bone(n, PXW(*a), PXW(*b), prev); prev = n
for i, n in enumerate(NKN): bone(n, PXW(*NK[i]), PXW(*NK[i + 1]), prev); prev = n
bone("head", PXW(*NK[-1]), PXW(*HEAD_END), prev); bone("jaw", PXW(*JAW[0]), PXW(*JAW[1]), "head"); prev = "hips"
for i, n in enumerate(TLN): d = PXW(*TL[i + 1]) - PXW(*TL[i]); bone(n, PXW(*TL[i]), PXW(*TL[i + 1]), prev, up=(0, 0, 1) if abs(d.normalized().z) < .8 else (-1, 0, .2)); prev = n
for o in small:
    if o.name.startswith("Eyeball"): c = centre(o); s = 1 if c.y > 0 else -1; bone("eye_" + ("L" if s > 0 else "R"), c, c + Vector((.3, s, .05)).normalized() * HEADSIZE * .2, "head")
CTRL = {}; HALF = {}
for leg, (names, pts, scap) in LEGS.items():
    p = [PXW(*q) for q in pts]; t = leg[-1]; par = "hips"
    if scap: par = "shoulder_" + t; bone(par, PXW(*scap), p[0], "chest", up=FWD)
    bone(names[0], p[0], p[1], par, up=FWD); bone(names[1], p[1], p[2], names[0], up=FWD); bone(names[2], p[2], p[3], names[1], up=FWD)
    c, k = "ctrl_" + names[2], ("ctrl_elbow_" if scap else "ctrl_knee_") + t; CTRL[leg] = (c, k); bone(c, p[2], p[3], "root", False, up=FWD)
    d = (p[2] - p[0]).normalized(); off = p[1] - p[0]; off = (off - d * off.dot(d)).normalized() * (p[1] - p[0]).length; bone(k, p[1] + off, p[1] + off + Vector((0, 0, .3)), "root", False)
b = arm.edit_bones.new("mount_weapon"); b.head = PXW(*MOUNT[1]); b.tail = b.head + Vector((0, 0, .8)); b.align_roll(Vector((0, -1, 0))); b.parent = arm.edit_bones[MOUNT[0]]; b.use_deform = False      # axes match the model's in the game: Y up, X forward
bpy.ops.object.mode_set(mode="POSE"); pb = rig.pose.bones; R0 = {b.name: b.matrix_local.copy() for b in arm.bones}
def pole_angle(base, tip, pole):
    axis = base.tail_local - base.head_local; want = (tip.tail_local - base.head_local).cross(pole - base.head_local).cross(axis); side = base.matrix_local.to_3x3().col[0]; a = side.angle(want); return -a if side.cross(want).dot(axis) > 0 else a
for leg, (c, k) in CTRL.items():
    names = LEGS[leg][0]; ik = pb[names[1]].constraints.new("IK"); ik.name = "Leg IK"; ik.target = ik.pole_target = rig; ik.subtarget, ik.pole_subtarget, ik.chain_count = c, k, 2; ik.iterations = 200
    ik.pole_angle = pole_angle(arm.bones[names[0]], arm.bones[names[1]], arm.bones[k].head_local); r = pb[names[2]].constraints.new("COPY_ROTATION"); r.name = "Follow control"; r.target, r.subtarget = rig, c
bpy.ops.object.mode_set(mode="OBJECT"); DEF = [b.name for b in arm.bones if b.use_deform]; ix = {n: i for i, n in enumerate(DEF)}

# ------------------------------------------------------------------ skin weights
me = body.data; N = len(me.vertices)
def attr(n): a = np.empty(N, np.float32); me.attributes[n].data.foreach_get("value", a); return a.astype(float)
co = np.empty(N * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); px, py, yy = co[:, 0] / K + PX0, PY0 - co[:, 2] / K, co[:, 1] / K; spine, limb = attr("spine"), attr("limb")
mids = [sum((p for p, _ in LOFT.ring(i / 14, 24)), Vector()) / 24 for i in range((LOFT.n - 1) * 14 + 1)]; arc = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(mids, mids[1:])])]); mp = np.array(mids)
def s_of(q): return float(arc[np.linalg.norm(mp - np.array(PXW(*q)), axis=1).argmin()])
chain = [("tail_%d" % i, s_of(TL[i - 1])) for i in range(len(TLN), 0, -1)] + [(n, s_of(b)) for n, _, b in SPINE] + [(n, s_of(NK[i + 1])) for i, n in enumerate(NKN)] + [("head", 1e3)]
w = np.zeros((N, len(DEF))); left = np.ones(N); last = 0
for i, (n, s) in enumerate(chain):
    nxt = min(chain[i + 1][1], arc[-1]) if n != "head" else 0; wid = max(.5 * min(s - last, nxt - s), .04) if n != "head" else 0; over = np.minimum(left, ramp(s - wid, s + wid, spine)) if n != "head" else 0
    w[:, ix[n]] = left - over; left = over; last = s
hm = head_mask(px, py, yy); w *= (1 - hm)[:, None]; w[:, ix["head"]] += hm
def along(pts):
    best, at, st = np.full(N, 1e9), np.zeros(N), 0.0
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); t = np.clip((co - a) @ (b - a) / L ** 2, 0, 1); d = np.linalg.norm(co - a - t[:, None] * (b - a), axis=1); n = d < best; best[n], at[n] = d[n], st + t[n] * L; st += L
    return best, at
D = {k: along([PXW(*q) for q in v[1]]) for k, v in LEGS.items()}
for leg, (names, pts, scap) in LEGS.items():
    sd = 1 if leg[-1] == "L" else -1; J = [PXW(*q) for q in pts]; dist, at = D[leg]; mine = ramp(-.03, .03, (next(D[k][0] for k in LEGS if k != leg and k[-1] == leg[-1]) - dist) / LEN)
    top, full, free = FADE[bool(scap)]; on = np.maximum(ramp(-.003, .01, limb / LEN), ramp(free - 5, free + 10, py)) * ramp(top, full, py) * mine * ramp(6, 24, yy * sd / YK) * (1 - hm)
    if scap: q = .6 * (1 - ramp(.023, .086, np.linalg.norm(co - np.array((J[0] + PXW(*scap)) / 2), axis=1) / LEN)) * ramp(14, 40, yy * sd / YK) * (1 - hm); w *= (1 - q)[:, None]; w[:, ix["shoulder_" + leg[-1]]] += q
    w *= (1 - on)[:, None]; l1 = (J[1] - J[0]).length; l2 = l1 + (J[2] - J[1]).length; a, b = ramp(l1 - .16 * l1, l1 + .16 * l1, at), np.maximum(ramp(l2 - .1 * l1, l2 + .1 * l1, at), ramp(*SOLID[bool(scap)], py)); a = np.maximum(a, b)
    for n, v in zip(names, (1 - a, a - np.minimum(a, b), np.minimum(a, b))): w[:, ix[n]] += on * v
E = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", E); e0, e1 = E[::2], E[1::2]; deg = np.bincount(E, minlength=N); hold = hm > .97
for _ in range(16):
    for k in range(w.shape[1]):
        c = w[:, k]
        if c.any(): avg = (np.bincount(e0, c[e1], N) + np.bincount(e1, c[e0], N)) / deg; w[:, k] = c + (avg - c) * .5 * ~hold
jw = jaw_mask(px, py, yy); w[:, ix["jaw"]] += w[:, ix["head"]] * jw; w[:, ix["head"]] *= 1 - jw
def tidy(w): cut = np.sort(w, 1)[:, -4][:, None]; w = np.where((w >= cut) & (w > .004), w, 0); return w / w.sum(1, keepdims=True)
w = tidy(w)
def skin(ob, ww):
    ob.vertex_groups.clear()
    for n, k in ix.items():
        g = ob.vertex_groups.new(name=n)
        for v in np.nonzero(ww[:, k])[0]: g.add([int(v)], float(ww[v, k]), "REPLACE")
    ob.parent = rig; m = ob.modifiers.new("Rig", "ARMATURE"); m.object = rig; ob.modifiers.move(len(ob.modifiers) - 1, 0)
skin(body, w)
skt = KDTree(N); [skt.insert(p, i) for i, p in enumerate(co)]; skt.balance()
for o in small:
    c = centre(o); t = "L" if c.y > 0 else "R"; k = o.name.split(".")[0]
    if k.startswith("Stud"):      # hide studs ride on the skin under them
        near = skt.find_n(c, 4); ww = np.tile(tidy(np.mean([w[i] for _, i, _ in near], axis=0)[None]), (len(o.data.vertices), 1)); skin(o, ww); continue
    n = "eye_" + t if k in ("Eyeball", "Pupil") else min(LEGS.values(), key=lambda q: (c - PXW(*q[1][3])).length)[0][2] if k == "ToeNail" else RIGID.get(k, "head")
    ww = np.zeros((len(o.data.vertices), len(DEF))); ww[:, ix[n]] = 1; skin(o, ww)

# ------------------------------------------------------------------ viewport look
wc = bpy.data.collections.new("Rig_Shapes"); S.collection.children.link(wc)
def shape(n, v, e): m = bpy.data.meshes.new(n); m.from_pydata(v, e, []); o = bpy.data.objects.new(n, m); wc.objects.link(o); return o
ring = shape("Shape_Ring", [(math.cos(a), 0, math.sin(a)) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], [(i, (i + 1) % 32) for i in range(32)]); dia = shape("Shape_Point", [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(a, b) for a in range(6) for b in range(a) if a // 2 != b // 2])
wc.hide_viewport = wc.hide_render = True; cols = {k: arm.collections.new(k) for k in ("Body", "Legs (automatic)", "Controls")}; auto = [n for v in LEGS.values() for n in v[0]]; U = LEN / 22
for b in arm.bones:
    n = b.name; cols["Controls" if n == "root" or n.startswith("ctrl") else "Legs (automatic)" if n in auto else "Body"].assign(b)
    if n in auto: continue
    p = pb[n]; p.color.palette = "THEME04" if n.endswith("_L") else "THEME01" if n.endswith("_R") else "THEME09"; p.custom_shape = dia if n.startswith(("ctrl_knee", "ctrl_elbow", "mount")) else ring; p.use_custom_shape_bone_size = False
    near = np.linalg.norm(mp - np.array((b.head_local + b.tail_local) / 2), axis=1).argmin(); r = 3 * U if n == "root" else .25 * U if p.custom_shape == dia else .9 * U if n.startswith(("ctrl", "shoulder")) else .1 * U if n.startswith("eye") else .3 * HEADSIZE if n == "jaw" else .6 * HEADSIZE if n == "head" else 1.12 * float(np.linalg.norm(np.array(LOFT.ring(near / 14, 4)[1][0]) - mp[near])); p.custom_shape_scale_xyz = (max(r, .15 * U),) * 3; p.custom_shape_translation = (0, b.length / 2, 0)
cols["Legs (automatic)"].is_visible = False; rig.show_in_front = True; rig["facing"] = "+X"
for p in pb: p.rotation_mode = "QUATERNION"

# ------------------------------------------------------------------ posing
for m in body.modifiers:
    if m.type == "SUBSURF": m.show_viewport = False
def update(): bpy.context.view_layer.update()
def posed(): ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
update(); drift = np.abs(posed() - co).max() * 1000; print("RIG rest drift %.3f mm" % drift); assert drift < 5
def rotm(p, y, r): q = math.radians; return (Matrix.Rotation(q(y), 4, "Z") @ Matrix.Rotation(q(-p), 4, "Y") @ Matrix.Rotation(q(r), 4, "X"))
def blend(A, B, f): return A.copy() if f <= 0 else Matrix.LocRotScale(A.translation.lerp(B.translation, f), A.to_quaternion().slerp(B.to_quaternion(), f), None)
SOLE = {k: (lambda own: (co[own][:, 0].min(), co[own][:, 0].max()))((w[:, ix[v[0][2]]] > .9) & (co[:, 2] < .02 * LEN)) for k, v in LEGS.items()}
core = w[:, [ix[n] for n in DEF if n in ("hips", "spine_1", "spine_2", "chest") or n.startswith(("shoulder", "thigh", "upper"))]].sum(1) > .9; PIV = Matrix.Translation(PXW(*PIVOT))
REST_B = LAST_B = None
def apply(P):
    def go(dz):
        for p in pb: p.matrix_basis = Matrix()
        for n, (a, b, c) in P.rot.items(): pb[n].rotation_quaternion = Euler([math.radians(q) for q in (a, c, b)]).to_quaternion()
        B = Matrix.Translation(P.hips[:3]) @ Matrix.Translation((0, 0, dz)) @ PIV @ rotm(*P.hips[3:]) @ PIV.inverted(); pb["hips"].matrix_basis = R0["hips"].inverted() @ B @ R0["hips"]
        global LAST_B; LAST_B = B; T = REST_B if P.attach and REST_B is not None else B      # legs head for where the body will come to rest
        for leg, (c, k) in CTRL.items():
            x, y, z, a = P.feet[leg]; pv = Matrix.Translation((SOLE[leg][1 if a < 0 else 0], 0, 0)); F = Matrix.Translation((x, y, z)) @ pv @ rotm(a, 0, 0) @ pv.inverted(); sp = Matrix.Translation(LIE[leg]) if P.attach else Matrix()
            pb[c].matrix_basis = R0[c].inverted() @ blend(F @ R0[c], Matrix.Translation((0, 0, .16 * LEN * P.attach * (1 - P.attach))) @ T @ sp @ R0[c], P.attach); pb[k].matrix_basis = R0[k].inverted() @ blend(Matrix.Translation((x * .5, y, 0)) @ R0[k], T @ sp @ R0[k], P.attach)
        update()
    dz = 0; go(0)
    if P.ground:
        for _ in range(2): dz -= posed()[core][:, 2].min() * P.ground; go(dz)
CONTROLS = [b.name for b in arm.bones if b.name not in auto and b.name != "mount_weapon"]; BAKED = {}; keep_q = {}
def curves(act, bones, data):      # data: frames x bones x 7 (location, quaternion)
    rig.animation_data_create().action = act; F = len(data)
    for i, n in enumerate(bones):
        for path, a, k in (("location", 0, 3), ("rotation_quaternion", 3, 4)):
            if path == "location" and np.abs(data[:, i, :3]).max() < 1e-5: continue
            for c in range(k):
                fc = act.fcurve_ensure_for_datablock(rig, 'pose.bones["%s"].%s' % (n, path), index=c); fc.keyframe_points.add(F); fc.keyframe_points.foreach_set("co", np.column_stack([np.arange(F), data[:, i, a + c]]).astype(np.float32).ravel()); fc.keyframe_points.foreach_set("interpolation", [1] * F); fc.update()
    act.use_fake_user = True
def flat7(M, prev): l, q, _ = M.decompose(); q = -q if prev is not None and q.dot(Quaternion(prev[3:])) < 0 else q; return [*l, *q]
for clip, (secs, loop, fn) in CLIPS.items():
    REST_B = None
    if clip == "death": P = Pose(); fn(P, 1.0); apply(P); REST_B = LAST_B
    F = round(secs * 30); base = [n for n in DEF] + ["mount_weapon"]; ctl, bak = [], []; miss = 0; low = 9; hi = 0; worst = 0
    for f in range(F + 1):
        P = Pose(); fn(P, 0.0 if loop and f == F else f / F); apply(P); pc = ctl[-1] if ctl else [None] * 99; pk = bak[-1] if bak else [None] * 99
        ctl.append([flat7(pb[n].matrix_basis, pc[i]) for i, n in enumerate(CONTROLS)]); row = []
        for i, n in enumerate(base):
            par = arm.bones[n].parent; par = None if par is None or par.name == "root" else par.name; row.append(flat7(((R0[par].inverted() @ R0[n]).inverted() @ pb[par].matrix.inverted() @ pb[n].matrix) if par else R0[n].inverted() @ pb[n].matrix, pk[i]))
        bak.append(row); mm = max(((pb[LEGS[l][0][2]].head - pb[c[0]].head).length, l, f) for l, c in CTRL.items()); wm = mm if mm[0] > miss else wm if f else mm; miss = max(miss, mm[0]);
        if f % 3 == 0 or f == F: now = posed(); low = min(low, now[:, 2].min()); r = np.linalg.norm(now[e0] - now[e1], axis=1) / np.maximum(np.linalg.norm(co[e0] - co[e1], axis=1), 1e-6); worst = max(worst, np.percentile(r, 99.9))
    ctl, bak = np.array(ctl), np.array(bak); bak[:, [i for i, n in enumerate(base) if n != "hips"], :3] = 0; BAKED[clip] = bak; curves(bpy.data.actions.new(clip), CONTROLS, ctl); rig.animation_data.action = None;      # or it would override the next clip's first frame
    print("RIG %-7s %3d frames, foot reach miss %.3f m (%s frame %d), lowest point %.3f m, stretch(99.9%%) %.2fx" % (clip, F, miss, *wm[1:], low, worst), flush=True)
    if clip == "death":
        for n in NKN + ["head", "jaw"] + TLN + auto:
            sel = w[:, ix[n]] > .5
            if sel.any(): print("   end %s z %.2f..%.2f" % (n, now[sel][:, 2].min(), now[sel][:, 2].max()), end=";")
        print()
for m in body.modifiers:
    if m.type == "SUBSURF": m.show_viewport = True
rig.animation_data.action = bpy.data.actions["idle"]; S.frame_start, S.frame_end = 0, len(BAKED["idle"]) - 1; S.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True)

# ------------------------------------------------------------------ game export: one mesh, baked clips, deform bones plus the mount
rig.animation_data_clear()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for p in pb:
    for c in list(p.constraints): p.constraints.remove(c)
    p.matrix_basis = Matrix(); p.custom_shape = None
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
for n in [b.name for b in arm.edit_bones if b.name not in DEF and b.name != "mount_weapon"]: arm.edit_bones.remove(arm.edit_bones[n])
bpy.ops.object.mode_set(mode="OBJECT"); arm.bones["mount_weapon"].use_deform = False; pb = rig.pose.bones
def load(n, cs): i = bpy.data.images.load(os.path.join(TEXD, "%s_%s.png" % (PREFIX, n))); i.colorspace_settings.name = cs; return i
def pix(i): a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(-1, 4)
col, ink, nrm = load("colour", "sRGB"), load("ink", "Non-Color"), load("normal", "Non-Color"); c, k = pix(col), pix(ink)[:, :1] * .7; c[:, :3] = c[:, :3] * (1 - k) + np.array([.114, .078, .086], np.float32) * k; c[:, 3] = 1; col.pixels.foreach_set(c.ravel()); tmp = tempfile.mkdtemp(); imgs = []
for i, n, q in ((col, "_colour_inked", 90), (nrm, "_normal", 90)): i.scale(2048, 2048); i.filepath_raw = os.path.join(tmp, PREFIX + n + ".png"); i.file_format = "PNG"; i.save(); j = bpy.data.images.load(i.filepath_raw); j.colorspace_settings.name = "sRGB" if i is col else "Non-Color"; imgs.append(j)
def mat(name, rgb=None, rough=.9):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; p = n["Principled BSDF"]; p.inputs["Roughness"].default_value = rough
    if rgb: p.inputs["Base Color"].default_value = (*[((int(rgb[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)], 1); return m
    a = n.new("ShaderNodeTexImage"); a.image = imgs[0]; l.new(a.outputs[0], p.inputs["Base Color"]); b = n.new("ShaderNodeTexImage"); b.image = imgs[1]; q = n.new("ShaderNodeNormalMap"); q.inputs[0].default_value = .4; l.new(b.outputs[0], q.inputs[1]); l.new(q.outputs[0], p.inputs["Normal"]); return m
hide = mat("Hide_Skin"); R = {k: mat(k + "_flat", *v) for k, v in FLAT.items()}
for o in [body, *small]:
    for s in o.material_slots: s.material = hide if o is body else R[o.name.split(".")[0]]
    for m in [m for m in o.modifiers if m.type != "ARMATURE"]: o.modifiers.remove(m)
bpy.ops.object.select_all(action="DESELECT")
for o in [body, *small]: o.select_set(True)
bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); body.name = body.data.name = NAME
for a in [a for a in ("spine", "height", "limb", "headpart") if a in body.data.attributes]: body.data.attributes.remove(body.data.attributes[a])
for clip, bak in BAKED.items():
    a = bpy.data.actions.new(clip); curves(a, base, bak); rig.animation_data.action = None
rig.animation_data.action = bpy.data.actions["idle"]
for p in pb: p.matrix_basis = Matrix()
bpy.ops.object.select_all(action="DESELECT"); rig.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=OUTG, export_format="GLB", use_selection=True, export_def_bones=False, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=False, export_image_format="AUTO", export_yup=True)
print("RIG exported %.1f MB, bones %d" % (os.path.getsize(OUTG) / 1e6, len(arm.bones)))
