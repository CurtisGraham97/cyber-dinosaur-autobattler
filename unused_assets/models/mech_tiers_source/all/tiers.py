"""Part-living, part-machine versions: grafts pieces of <id>_mech onto <id>, on the shared skeleton.
args: id   env ROOT = Godot project folder.  Writes <id>_tN/<id>_tierN.glb and <id>_tN/anim.blend for N = 1..3"""
import bpy, bmesh, os, sys, math, collections, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
ID = sys.argv[-1]; D = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(D); ROOT = os.environ["ROOT"]; BUD = 49300; T0 = time.time()
exec(open(os.path.join(D, "conf.py"), encoding="utf-8-sig").read()); U = CONF[ID]["U"] if ID in CONF else 1.0
_c = open(os.path.join(UP, "trex_concept.py"), encoding="utf-8-sig").read(); exec("def lin" + _c.split("def lin")[1].split("def toon")[0])
exec("class G:" + open(os.path.join(UP, "trex_v2.py"), encoding="utf-8-sig").read().split("class G:")[1].split("FIRE = ")[0])
def load(p):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p, bone_heuristic="BLENDER"); n = [o for o in bpy.data.objects if o not in old]
    arm = [o for o in n if o.type == "ARMATURE"][0]; ms = [o for o in n if o.type == "MESH" and o.vertex_groups]; [bpy.data.objects.remove(o) for o in n if o not in ms and o is not arm]; assert len(ms) == 1; return arm, ms[0]
base = lambda n: n[:-2] if n[-2:] in ("_L", "_R", ".L", ".R") else n
LM = ("thigh", "shin", "foot", "toes", "sickle_1", "sickle_2", "arm", "upper_arm", "shoulder", "forearm", "hand", "wing_01", "wing_02", "wing_03"); LOW = ("shin", "foot", "toes", "sickle_1", "sickle_2"); FORE = ("forearm", "hand", "wing_01", "wing_02", "wing_03")
class M: pass
def grab(ob, k):      # welded bmesh with islands
    q = M(); q.bm = bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=U * 1e-5); q.gn = [g.name for g in ob.vertex_groups]; bm.normal_update(); return q
def index(q):
    bm = q.bm; bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update(); bm.faces.index_update(); dl = bm.verts.layers.deform.active; q.P = np.array([v.co[:] for v in bm.verts]); q.W = [{q.gn[g]: x for g, x in v[dl].items() if x > 1e-4} for v in bm.verts]
    left = set(bm.verts); q.I = []
    while left:
        st = [left.pop()]; c = [st[0]]
        while st:
            for e in st.pop().link_edges:
                for v in e.verts:
                    if v in left: left.remove(v); st.append(v); c.append(v)
        i = M(); i.v = [v.index for v in c]; i.f = list({f.index for v in c for f in v.link_faces}); a = q.P[i.v]; i.lo, i.hi = a.min(0), a.max(0); i.c = (i.lo + i.hi) / 2; i.ext = float((i.hi - i.lo).max()); q.I.append(i)
    return q
bpy.ops.wm.open_mainfile(filepath=os.path.join(UP, "mech_anim.blend")); S = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("MESH", "ARMATURE") and not o.name.startswith("Stage"): bpy.data.objects.remove(o)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
bpy.ops.outliner.orphans_purge(do_recursive=True); S.render.fps = 30
a2, mo = load(os.path.join(ROOT, "unused_assets/models/%s_mech/%s_mech.glb" % (ID, ID))); mm = list(mo.data.materials); MQ = index(grab(mo, 0)); bpy.data.objects.remove(mo); bpy.data.objects.remove(a2)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
arm, fo = load(os.path.join(ROOT, "assets/models/%s/%s.glb" % (ID, ID))); fm = list(fo.data.materials); arm.name = arm.data.name = ID + "_rig"
BO = {b.name: (np.array((arm.matrix_world @ b.head_local)[:]), np.array((arm.matrix_world @ b.tail_local)[:])) for b in arm.data.bones}; ALL = list(BO)
print("STEP %.1f loaded, mech islands %d" % (time.time() - T0, len(MQ.I)))
# ---------- where on the body is a point: along the spine, and how high on its back ----------
TR = [n for n in ALL if base(n) not in LM and base(n) not in ("jaw", "eye", "eye_L", "root", "mount_weapon")]; tl = sorted(n for n in TR if n.startswith("tail")); tl = [n for n in tl if "club" not in n] + [n for n in tl if "club" in n]; nk = sorted(n for n in TR if n.startswith("neck")); mid = sorted(n for n in TR if n.startswith("spine")); TORSO = ["hips", "chest"] + mid
cp = np.array([BO[tl[-1]][1]] + [BO[n][0] for n in tl[::-1]] + [BO[n][0] for n in ["hips"] + mid + (["chest"]) + nk + ["head"]] + [BO["head"][1]]); t_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(cp, axis=0), axis=1) + 1e-6)]); us = np.linspace(0, t_[-1], 160); CL = np.stack([np.interp(us, t_, cp[:, k]) for k in range(3)], 1); CL[:, 1] = 0
for _ in range(12): CL[1:-1] = (CL[:-2] + 2 * CL[1:-1] + CL[2:]) / 4
d_ = np.gradient(CL, axis=0); d_ /= np.linalg.norm(d_, axis=1)[:, None]; UPV = np.stack([-d_[:, 2], 0 * us, d_[:, 0]], 1); UPV *= np.sign(UPV[:, 2:3] + 1e-9)
def near(P): return np.concatenate([((P[i:i + 4000, None, ::2] - CL[None, :, ::2]) ** 2).sum(2).argmin(1) for i in range(0, len(P), 4000)])
def wsum(W, names): s = set(names); return np.array([sum(x for n, x in w.items() if n in s) for w in W])
FQ0 = index(grab(fo, 0)); FL = float(np.ptp(FQ0.P, 0).max()); big = max(FQ0.I, key=lambda i: len(i.f)); P_ = FQ0.P; n_ = near(P_); h_ = ((P_ - CL[n_]) * UPV[n_]).sum(1); tw = wsum(FQ0.W, TR) > .5; bg = np.zeros(len(P_), bool); bg[big.v] = True; tw &= bg; bins = np.linspace(0, 160, 33).astype(int); lo_, hi_ = np.full(32, np.nan), np.full(32, np.nan)
for b in range(32):
    k = tw & (n_ >= bins[b]) & (n_ < bins[b + 1])
    if k.sum() > 6: y = abs(P_[:, 1]); k2 = k & (y > .3 * y[k].max()); lo_[b], hi_[b] = np.percentile(h_[k2], [1, 99])
xb = (bins[:-1] + bins[1:]) / 2; g_ = ~np.isnan(lo_); lo_, hi_ = (np.interp(np.arange(160), xb[g_], a[g_]) for a in (lo_, hi_))
for _ in range(20):
    for a in (lo_, hi_): a[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
def rel(P): n = near(P); h = ((P - CL[n]) * UPV[n]).sum(1); return 2 * (h - lo_[n]) / np.maximum(hi_[n] - lo_[n], 1e-6) - 1
hv = P_[wsum(FQ0.W, ["head"]) > .6]; hw = float(np.percentile(abs(hv[:, 1]), 95)); hl = float(np.ptp(hv[:, 0])); hx = float(hv[:, 0].min()) + (.62 if ID != "ptera" else .5) * hl; DT = -.2 if ID == "ptera" else .4; eyes = [i for i in FQ0.I if i.c[1] < -1e-4 and any("Eye" in fm[FQ0.bm.faces[f].material_index].name for f in i.f[:1])]
if not eyes: eyes = [i for i in MQ.I if i.c[1] < -1e-4 and "Eye" in mm[MQ.bm.faces[i.f[0]].material_index].name and wsum([MQ.W[i.v[0]]], ["head"])[0] > .9 and len(i.f) > 20]; eyes.sort(key=lambda i: -i.c[2])
EY = eyes[0].c; er = {"ptera": .07, "trike": .11}.get(ID, .2) * hl; hx = EY[0] + .12 * hl if ID == "trike" else hx
side = lambda ns, s: [n for n in ALL if base(n) in ns and n[-1] in s]
nt = len([n for n in tl]); TAILEND = tl[max(1, nt // 2):]
def fields(P, W):
    """replaced[t] > 0: the living part is gone. armoured[t] > 0: plates sit on top."""
    r = rel(P); w = lambda ns: wsum(W, ns) - .5; mn, mx = np.minimum, np.maximum; e = (1 - np.sqrt((((P - EY) / (er * 1.25, hw * 1.2, er)) ** 2).sum(1))) * .5
    eye = mn(e, w(["head", "eye_R", "eye.R"])); eye = np.where(P[:, 1] < 0, eye, -.5); half = np.minimum.reduce([w(["head", "jaw", "eye_L", "eye_R"]), -P[:, 1] / hw * .5, (hx - P[:, 0]) / hl])
    tor = w(TORSO); tail = w(tl); neck = w(nk); limbs = w(side(LM, "LR")); body = w(TORSO + side(("shoulder",), "LR"))
    if ID == "ptera": wa = w(side(("upper_arm", "forearm", "hand", "thigh"), "LR"))
    R1 = np.full(len(P), -.5); R2 = np.maximum.reduce([w(side(LOW, "LR")), w(side(FORE, "R")), w(TAILEND), eye]); R3 = np.maximum.reduce([R2, w(side([n for n in LM if n not in ("thigh", "shoulder", "arm", "upper_arm")], "LR")), w(side([n for n in LM if n not in ("thigh", "shoulder")], "LR")) - .33, w(tl[1:]), mn(w(TORSO + tl), (r - .12) * .5), mn(w(nk + TORSO), (r - .3) * .5), half])
    A1 = mn(w(TORSO + tl[:1] + nk[:1] + side(("shoulder",), "LR")), (r - DT) * .5); A1 = mx(A1, wa) if ID == "ptera" else A1; A2 = np.maximum.reduce([R2, mn(body, (r - .15) * .5), mn(w(nk + TORSO), (r - .3) * .5), mn(w(tl + TORSO), (r - .2) * .5), w(side(("thigh", "arm", "upper_arm", "shoulder"), "LR"))]); A3 = mx(mx(R3, w(side(("thigh", "shoulder"), "LR"))), mn(w(TR), (r + .2) * .5) - (w(["head"]) > 0) * 9)
    return (R1, R2, R3), (A1, A2, A3)
KD = KDTree(len(big.v)); KS = [i for i in FQ0.I if i is big or i.ext > .12 * FL or len(i.f) > .03 * len(FQ0.bm.faces)]; KV = [v for i in KS for v in i.v]; KD = KDTree(len(KV)); [KD.insert(P_[v], v) for v in KV]; KD.balance()
R0, A0 = fields(P_, FQ0.W); near_f = lambda p: KD.find(p)[1]
BV = BVHTree.FromBMesh(FQ0.bm)
# ---------- choose the machine parts for a tier ----------
cutm = lambda i: i.ext > .14 * FL and len(i.f) > 60
MF = np.array([near_f(p) for p in MQ.P]); JT = {}
for n in ALL:
    if base(n) in ("thigh", "arm", "upper_arm", "shoulder", "shin"): JT[n] = (BO[n][0], float(np.linalg.norm(BO[n][1] - BO[n][0])))
def rigid(i): w0 = MQ.W[i.v[0]]; return not any(MQ.W[v] != w0 and max(abs(MQ.W[v].get(k, 0) - w0.get(k, 0)) for k in set(w0) | set(MQ.W[v])) > .05 for v in i.v)
HAD = []
def choose(t):
    keep, over, copied = [], [], []
    R, A = R0[t], A0[t]
    for i in MQ.I:
        if cutm(i):
            if len(i.f) and (R[MF[i.v]] > -.07).any(): keep += [f for f in i.f if np.mean([R[MF[v.index]] for v in MQ.bm.faces[f].verts]) > -.07]
            continue
        c = near_f(i.c); r = float(np.median(R[MF[i.v]])); r = max(r, R[c]) if r > -.15 else r
        if r > 0: keep += i.f; copied.append(i); continue
        w0 = MQ.W[i.v[0]]; dm = max(w0, key=w0.get); a = max(float(np.median(A[MF[i.v]])), A[c])
        if t == 0 and ID != "ptera" and dm in JT and base(dm) != "shoulder": h, ln = JT[dm]; q = np.linalg.norm((i.c - h)[::2]); a = .1 if (base(dm) == "shin" and q < .8 * ln) or q < .3 * ln else -1
        elif t == 0 and ID != "ptera" and base(dm) in LM and base(dm) != "shoulder": a = -1
        if a <= 0 or base(dm) in ("head", "jaw") : continue
        if any(MQ.W[v] != w0 and max(abs(MQ.W[v].get(k, 0) - w0.get(k, 0)) for k in set(w0) | set(MQ.W[v])) > .05 for v in i.v): continue      # pistons need a cavity
        out = -9
        for v in i.v: p = Vector(MQ.P[v]); h = BV.find_nearest(p); out = max(out, (p - h[0]).dot(h[1]))
        if out < .012 * U: continue
        over.append(i); copied.append(i)
    ks = set(keep); have = {id(i) for i in over}
    for i in HAD:      # never lose a plate fitted at an earlier tier
        if id(i) not in have and not (ks & set(i.f)): over.append(i); copied.append(i); have.add(id(i))
    if over:      # detail plates stay on the plates they are bolted to
        vv, ff = [], []
        for i in over:
            for f in i.f: k = len(vv); q = [v.co for v in MQ.bm.faces[f].verts]; vv += q; ff.append(range(k, k + len(q)))
        T = BVHTree.FromPolygons(vv, ff)
        for i in MQ.I:
            if id(i) in have or cutm(i) or (ks & set(i.f)) or not rigid(i): continue
            dm = max(MQ.W[i.v[0]], key=MQ.W[i.v[0]].get); d = T.find_nearest(Vector(i.c))[3]
            if base(dm) in ("head", "jaw") or d > .075 * U or i.ext > .5 * U: continue
            if np.mean([T.find_nearest(Vector(MQ.P[v]))[3] < .12 * U for v in i.v]) > .7: over.append(i); copied.append(i); have.add(id(i))
    HAD[:] = over
    return keep, over, copied
def flesh(t, ratio, gone):
    o = bpy.data.objects.new("f", FMD.copy()); [o.vertex_groups.new(name=g) for g in FQ0.gn if g not in o.vertex_groups]; S.collection.objects.link(o); b = FQ0.bm.copy(); b.to_mesh(o.data)
    if ratio < .99: m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); bpy.data.objects.remove(o); b.free(); q = M(); q.bm = bmesh.new(); q.bm.from_mesh(me); q.gn = FQ0.gn; index(q); bm = q.bm; R = fields(q.P, q.W)[0][t]; dead = set(); cut = set()
    gk = KDTree(max(1, len(gone))); [gk.insert(g.c, k) for k, g in enumerate(gone)]; gk.balance()
    for i in q.I:
        if len(i.f) > .03 * len(bm.faces): cut |= set(i.f); continue
        if gone: g, k, d = gk.find(i.c); rep = d is not None and d < .22 * i.ext + .02 * U and .6 < gone[k].ext / max(i.ext, 1e-6) < 1.7 and len(i.f) > 6 and i.ext > .06 * U
        else: rep = False
        if rep or float(np.median([R0[t][near_f(p)] for p in q.P[i.v]])) > 0: dead |= set(i.f)
    fl = bm.verts.layers.float.new("f"); R[abs(R) < 1e-3] = 1e-3
    for v in bm.verts: v[fl] = R[v.index]
    cf = [bm.faces[f] for f in cut]; deadf = [bm.faces[f] for f in dead]; es = {e for f in cf for e in f.edges if e.verts[0][fl] * e.verts[1][fl] < 0}; new = set()
    for e in es: a, b_ = e.verts; k = a[fl] / (a[fl] - b_[fl]); _, v = bmesh.utils.edge_split(e, a, min(.98, max(.02, k))); v[fl] = 0; new.add(v)
    for f in cf:
        z = [v for v in f.verts if v in new]
        if len(z) == 2: 
            try: bmesh.utils.face_split(f, z[0], z[1])
            except ValueError: pass
    dz = set(deadf); cz = {f for v in new for f in v.link_faces} | set(cf); rm = [f for f in bm.faces if f in dz or (f in cz and sum(v[fl] for v in f.verts) > 0)]; bmesh.ops.delete(bm, geom=rm, context="FACES"); bm.normal_update()
    # steel trim along every graft line
    ti = len(fm) + len(mm); tris = [f for f in bm.faces]; ed = [e for v in new if v.is_valid for e in v.link_edges if e.is_boundary and e.verts[0] in new and e.verts[1] in new]; ed = list(dict.fromkeys(ed)); ring = {}; uv = bm.loops.layers.uv.active; dl = bm.verts.layers.deform.active
    for v in {v for e in ed for v in e.verts}:
        c = sum((f.calc_center_median() for f in v.link_faces), Vector()) / len(v.link_faces) - v.co; n = v.normal.copy(); c -= n * c.dot(n); c = c.normalized() if c.length > 1e-9 else c; ring[v] = [bm.verts.new(v.co + d) for d in (-n * .07 * U - c * .01 * U, n * .022 * U - c * .012 * U, n * .018 * U + c * .045 * U, -n * .01 * U + c * .055 * U)]
        for r_ in ring[v]:
            for g, x in v[dl].items(): r_[dl][g] = x
    for e in ed:
        a, b_ = e.verts; n = a.normal + b_.normal
        for k in range(3):
            f = bm.faces.new((ring[a][k], ring[b_][k], ring[b_][k + 1], ring[a][k + 1])); f.material_index = ti; f.normal_update(); f.smooth = False; ref = (n if k == 1 else (f.calc_center_median() - e.link_faces[0].calc_center_median()) if k == 0 else (e.link_faces[0].calc_center_median() - (a.co + b_.co) / 2))
            if f.normal.dot(ref) < 0: f.normal_flip()
    lone = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=lone, context="VERTS"); bm.verts.layers.float.remove(bm.verts.layers.float["f"]); n = sum(len(f.verts) - 2 for f in bm.faces); bm.to_mesh(me); bm.free(); return me, n, len(ed)
def machine(keep, over):
    b = MQ.bm.copy(); b.verts.ensure_lookup_table(); b.faces.ensure_lookup_table(); dl = b.verts.layers.deform.active; gi = {n: k for k, n in enumerate(MQ.gn)}; add = [n for n in FQ0.gn if n not in gi]; gn = MQ.gn + add; gi = {n: k for k, n in enumerate(gn)}
    for i in over:      # lift clear of the hide, and ride with the hide under it
        h = BV.find_nearest(Vector(i.c)); c = near_f(i.c); W = FQ0.W[c]
        for v in i.v:
            q = b.verts[v]; q.co += h[1] * .04 * U; q[dl].clear()
            for n, x in W.items(): q[dl][gi[n]] = x
    s = set(keep) | {f for i in over for f in i.f}; bmesh.ops.delete(b, geom=[f for f in b.faces if f.index not in s], context="FACES"); bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
    for f in b.faces: f.material_index += len(fm); f.smooth = False
    n = sum(len(f.verts) - 2 for f in b.faces); me = bpy.data.meshes.new("m"); b.to_mesh(me); b.free(); return me, n, gn
# ---------- drawn look for the previews ----------
def tex(m, sock="Base Color"):
    p = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]; s = p.inputs[sock]; st = [s.links[0].from_node] if s.is_linked else []
    while st:
        n = st.pop()
        if n.type == "TEX_IMAGE": return n.image
        st += [l.from_node for i in n.inputs for l in i.links]
def cel(m, metal):
    p = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]; g = G("C_" + m.name); d = g.n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); im = tex(m)
    if p.inputs["Emission Strength"].default_value > .5 and max(p.inputs["Emission Color"].default_value[:3]) > .2 and im is None and metal: e = g.n.new("ShaderNodeEmission"); e.inputs[0].default_value = p.inputs["Emission Color"].default_value; o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
    if im: t = g.n.new("ShaderNodeTexImage"); t.image = im; col = t.outputs[0]
    else: t = g.n.new("ShaderNodeRGB"); t.outputs[0].default_value = p.inputs["Base Color"].default_value; col = t.outputs[0]
    ni = tex(m, "Normal")
    if ni: t = g.n.new("ShaderNodeTexImage"); t.image = ni; nm = g.n.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = .35; g.l.new(t.outputs[0], nm.inputs[1]); g.l.new(nm.outputs[0], d.inputs["Normal"])
    s = g.n.new("ShaderNodeShaderToRGB"); g.l.new(d.outputs[0], s.inputs[0]); r = ramp(g.n, [(0, lin("#5a587a")), (.12, lin("#85879e")), (.3, lin("#c6c9d1")), (.55, lin("#ffffff"))]); g.l.new(g.op("DIVIDE", s.outputs[0], 1.15), r.inputs[0]); c = g.mix(1.0, col, r.outputs[0], "MULTIPLY")
    if metal: gl = g.n.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .24; q = g.n.new("ShaderNodeShaderToRGB"); g.l.new(gl.outputs[0], q.inputs[0]); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", q.outputs[0], 1.1), .38), c, lin("#eef3f7"))
    e = g.n.new("ShaderNodeEmission"); g.l.new(c, e.inputs[0]); o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
TRIM = bpy.data.materials.new("Dino_Trim"); TRIM.use_nodes = True; p = TRIM.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = lin("#59616c"); p.inputs["Metallic"].default_value = .3; p.inputs["Roughness"].default_value = .5
for k, m in enumerate(mm): m.name = ("Mech_Hide", "Mech_Eye", "Mech_Hot")[k]
MATS = fm + mm + [TRIM]; CM = [cel(m, k >= len(fm)) for k, m in enumerate(MATS)]
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
acts = list(bpy.data.actions)
for a in acts: a.use_fake_user = True
def low(o, end): S.frame_set(end); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); c = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", c); return float((c.reshape(-1, 3) @ np.array(e.matrix_world)[2, :3] + e.matrix_world[2][3]).min())
dth = bpy.data.actions["death"]; dend = int(dth.frame_range[1]); arm.animation_data.action = dth; L0 = low(fo, dend); FMD = fo.data.copy(); FMD.use_fake_user = True; bpy.data.objects.remove(fo)
arm.data.bones["mount_weapon"].use_deform = True; OBS = []; SINK = []; LIFTED = [0]
def lift(z):
    """raise the fallen body so its plating rests where the hide did"""
    arm.animation_data.action = dth; rt = [b for b in arm.pose.bones if b.parent is None and b.name != "mount_weapon"]; add_ = z - LIFTED[0]; LIFTED[0] = z
    if abs(add_) < 1e-5: return
    for b in rt:
        L_ = []; ax = (arm.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()).inverted() @ Vector((0, 0, 1))
        for f in range(dend + 1): S.frame_set(f); L_.append(b.location.copy())
        for f, q in enumerate(L_): x = min(1, max(0, (f / dend - .25) / .35)); b.location = q + ax * add_ * x * x * (3 - 2 * x); b.keyframe_insert("location", frame=f)
for t in range(3):
    keep, over, cp_ = choose(t); mme, nm_, gn = machine(keep, over); fme, nf, ne = flesh(t, 1, cp_)
    k = 1
    for _ in range(4):
        if nf + nm_ <= 49900: break
        k *= min(.97, (BUD - nm_ - 6 * ne * .8) / max(1, nf - 6 * ne) * .985); fme, nf, ne = flesh(t, k, cp_)
    A = bpy.data.objects.new("%s_tier%d" % (ID, t + 1), fme); B = bpy.data.objects.new("m", mme)
    for o, g in ((A, FQ0.gn), (B, gn)):
        S.collection.objects.link(o); have = [q.name for q in o.vertex_groups]; assert have in ([], list(g)), have; [o.vertex_groups.new(name=n) for n in g if not have]; ix = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("material_index", ix); o.data.materials.clear(); [o.data.materials.append(m) for m in MATS]; o.data.polygons.foreach_set("material_index", ix)
        while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
        o.data.uv_layers[0].name = "UVMap"
        if "custom_normal" in o.data.attributes: o.data.attributes.remove(o.data.attributes["custom_normal"])
    A.data.update(); bpy.context.view_layer.objects.active = A; bpy.ops.object.select_all(action="DESELECT"); A.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(62), keep_sharp_edges=False); B.select_set(True); bpy.ops.object.join()
    assert min(len(v.groups) for v in A.data.vertices) > 0; A.parent = arm; A.matrix_parent_inverse = arm.matrix_world.inverted(); A.modifiers.new("Rig", "ARMATURE").object = arm; OBS.append(A); arm.animation_data.action = dth; l = low(A, dend); SINK.append(max(0, L0 - l)); a_ = (A.data.materials, )
    ar = collections.Counter(); [ar.update({p.material_index >= len(fm): p.area}) for p in A.data.polygons]; print("CHK %s tier %d: tris %d (living %d, machine %d), %d plates over hide, graft edges %d, death lowest %.3f vs base %.3f, steel area %.0f%%" % (ID, t + 1, sum(len(p.vertices) - 2 for p in A.data.polygons), nf, nm_, len(over), ne, l, L0, 100 * ar[True] / (ar[True] + ar[False])), "%.0fs" % (time.time() - T0))
arm.animation_data.action = None
for t, A in enumerate(OBS):
    lift(SINK[t]); l = low(A, dend); print("CHK %s tier %d death now %.3f, base %.3f" % (ID, t + 1, l, L0)); arm.animation_data.action = None
    W = os.path.join(D, "%s_t%d" % (ID, t + 1)); os.makedirs(W, exist_ok=True); [b.matrix_basis.identity() for b in arm.pose.bones]; bpy.ops.object.select_all(action="DESELECT"); A.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm; nm0 = A.name; A.data.name = nm0
    bpy.ops.export_scene.gltf(filepath=os.path.join(W, "%s_tier%d.glb" % (ID, t + 1)), use_selection=True, export_yup=True, export_def_bones=True, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_frame_range=False, export_anim_slide_to_zero=True, export_apply=False, export_tangents=True, export_image_format="JPEG", export_image_quality=92)
tmp = os.path.join(D, ID + "_t1")
V = np.array([v.co[:] for v in OBS[0].data.vertices]); S["lo"], S["hi"] = V.min(0).tolist(), V.max(0).tolist(); arm.animation_data.action = bpy.data.actions["idle"]; S.frame_set(0)
for A in OBS:
    for k in range(len(MATS)): A.data.materials[k] = CM[k]
    bpy.data.collections["Body"].objects.link(A); S.collection.objects.unlink(A)
for t, A in enumerate(OBS):
    lift(SINK[t]); arm.animation_data.action = bpy.data.actions["idle"]; S.frame_set(0)
    for o in OBS: o.hide_render = o is not A
    A.name = "%s_t%dMech_Body" % (ID, t + 1); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, "%s_t%d" % (ID, t + 1), "anim.blend"), copy=True)
print("CHK glb MB", [round(os.path.getsize(os.path.join(D, "%s_t%d" % (ID, t), "%s_tier%d.glb" % (ID, t))) / 1e6, 1) for t in (1, 2, 3)], "%.0fs" % (time.time() - T0))
