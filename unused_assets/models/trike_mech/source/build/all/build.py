"""Mechanical version of any finished dinosaur.  args: out_dir out.blend texsize id  (env MODELS = assets/models)"""
import os, time, sys
_dir = os.path.dirname(os.path.abspath(__file__)); _up = os.path.dirname(_dir)
exec(open(os.path.join(_up, "trex_v2.py"), encoding="utf-8-sig").read().split("HIDE = skin_mat()")[0].replace("_here = os.path.dirname(os.path.abspath(__file__))", "_here = _up"))
import bmesh, collections, json
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
T0 = time.time(); SIZE = SCALE; ID = VIEW
def tick(m): print("STEP %5.1fs %s" % (time.time() - T0, m), flush=True)
exec(open(os.path.join(_dir, "conf.py"), encoding="utf-8-sig").read()); CF = CONF[ID]; U = CF["U"]; K_ = CF.get("k", 1.0); R = random.Random(sum(map(ord, ID)))
_m = open(os.path.join(_up, "mech_build.py"), encoding="utf-8-sig").read()
class Pj:
    def __init__(s, f, eu, ev): s.f, s.eu, s.ev = f, eu, ev
    def __call__(s, u, v):
        p, o = s.f(u, v); a = s.f(u + s.eu, v)[0] - s.f(u - s.eu, v)[0]; b = s.f(u, v + s.ev)[0] - s.f(u, v - s.ev)[0]; n = a.cross(b)
        if n.length < 1e-9: n = o - p
        n.normalize(); return p, (n if n.dot(o - p) > 0 else -n)
exec("# ---------- mesh store ----------" + _m.split("# ---------- mesh store ----------")[1].split("# ---------- spine weights")[0])
PAL.update(CF.get("pal", {}))
# ---------- read the finished model ----------
S.render.fps = 30; bpy.ops.import_scene.gltf(filepath=os.path.join(os.environ["MODELS"], ID, ID + ".glb"), bone_heuristic="BLENDER")
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; assert (arm.matrix_world - Matrix()).median_scale < 1 or True
BO = {b.name: (arm.matrix_world @ b.head_local / U, arm.matrix_world @ b.tail_local / U) for b in arm.data.bones}
ms = [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups]; bpy.ops.object.select_all(action="DESELECT")
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
sk = ms[0]; bm = bmesh.new(); bm.from_mesh(sk.data); bm.transform(sk.matrix_world); L_ = max(sk.dimensions); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=L_ * 1e-6); bm.transform(Matrix.Scale(1 / U, 4)); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
dl = bm.verts.layers.deform.active; GN = [g.name for g in sk.vertex_groups]; MN = [m.name for m in sk.data.materials]
SW = [{GN[g]: x for g, x in v[dl].items() if x > 1e-4} for v in bm.verts]
def base(n): return n[:-2] if n[-2:] in ("_L", "_R", ".L", ".R") else n
LIMB = lambda n: base(n) in ("thigh", "shin", "foot", "toes", "arm", "forearm", "hand", "upper_arm", "shoulder", "sickle_1", "sickle_2", "wing_01", "wing_02", "wing_03")
dom = [max(w, key=w.get) for w in SW]
isl, left = [], set(bm.verts)
while left:
    st = [left.pop()]; c = [st[0]]
    while st:
        for e in st.pop().link_edges:
            for v in e.verts:
                if v in left: left.remove(v); st.append(v); c.append(v)
    isl.append(c)
isl.sort(key=len, reverse=True)
class Isl: pass
IS = []
for c in isl:
    q = Isl(); q.v = c; q.f = list({f for v in c for f in v.link_faces}); a = np.array([v.co[:] for v in c]); q.lo, q.hi = Vector(a.min(0)), Vector(a.max(0)); q.c = (q.lo + q.hi) / 2; q.bone = collections.Counter(dom[v.index] for v in c).most_common(1)[0][0]; q.mat = MN[collections.Counter(f.material_index for f in q.f).most_common(1)[0][0]]; q.n = len(q.f); IS.append(q)
kind_ = CF["kind"]; SKIN = [q for i, q in enumerate(IS) if i == 0 or kind_(q) == "skin"]; FEAT = [(q, kind_(q)) for i, q in enumerate(IS) if i and kind_(q) != "skin"]
FA = [f for q in SKIN for f in q.f]; fdom = {f.index: collections.Counter(dom[v.index] for v in f.verts).most_common(1)[0][0] for f in FA}
def tree(fs):
    vi, v, F_ = {}, [], []
    for f in fs: F_.append([vi.setdefault(q.index, len(vi)) for q in f.verts])
    v = [None] * len(vi)
    for k, i in vi.items(): v[i] = bm.verts[k].co.copy()
    return BVHTree.FromPolygons(v, F_)
SKT = tree(FA); SV = sorted({v.index for q in SKIN for v in q.v}); KD = KDTree(len(SV)); [KD.insert(bm.verts[i].co, i) for i in SV]; KD.balance()
def norm4(w): w = dict(sorted(w.items(), key=lambda t: -t[1])[:4]); s = sum(w.values()); w = {k: x / s for k, x in w.items() if x / s > .02}; s = sum(w.values()); return {k: x / s for k, x in w.items()}
def wsk(p, ok=None, n=4):
    o = {}
    for _, i, d in KD.find_n(p, n):
        for k, x in SW[i].items():
            if ok is None or ok(k): o[k] = o.get(k, 0) + x / (d + 1e-3)
    return norm4(o) if o else None
TRK = lambda n: not LIMB(n) and base(n) not in ("jaw", "eye")
def wtr(p): return wsk(p, TRK, 8) or wsk(p, TRK, 400) or {"hips": 1}
tick("read %d faces, %d skin pieces, %d features %s" % (len(bm.faces), len(SKIN), len(FEAT), dict(collections.Counter(k for _, k in FEAT))))
# ---------- tubes measured around bone chains ----------
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
class Tube:
    def __init__(s, pts, ref=None, sd=1, own=None, nu=90, cap=None, recentre=False, lim=None):
        s.P = [Vector(p) for p in pts]; s.L = [0]
        for a, b in zip(s.P, s.P[1:]): s.L.append(s.L[-1] + (b - a).length)
        s.len = s.L[-1]; s.ref, s.sd, s.nu, s.cap = ref, sd, nu, cap; s.us = np.linspace(0, s.len, nu + 1); C_ = np.array([s._c(u)[:] for u in s.us])
        for _ in range(4): C_[1:-1] = (C_[:-2] + 2 * C_[1:-1] + C_[2:]) / 4
        s.C = C_
        for it in range(3 if recentre else 1):
            s._frames(); s._measure(own, lim)
            if recentre and it < 2:
                up = np.nanmean(s.R[:, 8:11], 1); dn = np.nanmean(s.R[:, 26:29], 1); wd = s.R[:, 0]
                if cap: up = np.minimum(up, wd * 1.1)
                sh = (up - dn) / 2
                for _ in range(6): sh[1:-1] = (sh[:-2] + 2 * sh[1:-1] + sh[2:]) / 4
                s.C = s.C + s.Up * sh[:, None]
        s.r = s.R.mean(1)
    def _c(s, u):
        i = max(0, min(len(s.P) - 2, int(np.searchsorted(s.L, u) - 1))); t = (u - s.L[i]) / (s.L[i + 1] - s.L[i]); return s.P[i].lerp(s.P[i + 1], t)
    def _frames(s):
        d = np.gradient(s.C, axis=0)
        for _ in range(3): d[1:-1] = (d[:-2] + 2 * d[1:-1] + d[2:]) / 4
        s.D = d / np.linalg.norm(d, axis=1)[:, None]; r = np.tile(np.array((s.ref or Vector((0, s.sd, 0)))[:]), (len(d), 1)); r -= s.D * (r * s.D).sum(1)[:, None]; s.Yv = r / np.linalg.norm(r, axis=1)[:, None]; s.Up = np.cross(s.D, s.Yv) * (s.sd if s.ref is None else 1)
        if s.ref is not None: s.Up *= np.sign(s.Up[:, 0:1].mean() or 1)
    def _measure(s, own, lim):
        R_ = np.full((s.nu + 1, 36), np.nan); s.flag = np.zeros((s.nu + 1, 36), bool)
        for i in range(s.nu + 1):
            c = Vector(s.C[i])
            for j in range(36):
                a = math.radians(j * 10); q = Vector(s.Yv[i] * math.cos(a) + s.Up[i] * math.sin(a)); h = SKT.ray_cast(c, q, lim or 9)
                if h[0] is None: continue
                b = fdom[FA[h[2]].index]
                if own(b, j * 10): R_[i, j] = h[3]
                else: s.flag[i, j] = True
        x = np.arange(s.nu + 1)
        for j in range(36):
            k = ~np.isnan(R_[:, j])
            if k.sum() > 2: R_[:, j] = np.interp(x, x[k], R_[k, j])
        if s.cap:      # ignore a tall sail or fin above the back
            for i in range(s.nu + 1):
                m = np.nanmin([np.nanmax([R_[i, 5], R_[i, 13], R_[i, 4]]), R_[i, 0] * 1.15]) if not np.all(np.isnan(R_[i, [5, 13, 4]])) else np.nan
                for j in range(6, 13): R_[i, j] = np.nanmin([R_[i, j], m * s.cap]) if m == m else R_[i, j]
        for i in range(s.nu + 1):
            k = ~np.isnan(R_[i])
            if k.any() and not k.all(): jj = np.arange(36); R_[i] = np.interp(jj, np.concatenate([jj[k] - 36, jj[k], jj[k] + 36]), np.tile(R_[i, k], 3))
        md = np.median(R_, 1)[:, None]; R_ = np.clip(R_, md * .45, md * 2.2)
        for _ in range(2): R_[1:-1] = (R_[:-2] + 2 * R_[1:-1] + R_[2:]) / 4
        s.R = R_
    def at(s, u):
        q = min(max(u, 0), s.len) / s.len * s.nu; i = min(int(q), s.nu - 1); f = q - i; g = lambda A: Vector(A[i] * (1 - f) + A[i + 1] * f); e = u - min(max(u, 0), s.len); return g(s.C) + g(s.D) * e, g(s.D).normalized(), g(s.Yv).normalized(), g(s.Up).normalized(), i, f
    def rad(s, u, a):
        *_x, i, f = s.at(u); a = (a % 360) / 10; j = int(a) % 36; h = a - int(a); k = (j + 1) % 36; return float((s.R[i, j] * (1 - h) + s.R[i, k] * h) * (1 - f) + (s.R[i + 1, j] * (1 - h) + s.R[i + 1, k] * h) * f)
    def f(s, u, a): c, d, y, up, *_x = s.at(u); r = math.radians(a); q = y * math.cos(r) + up * math.sin(r); return c + q * s.rad(u, a), c + q * 9
    def flg(s, u, a): *_x, i, f = s.at(u); return bool(s.flag[i + (f > .5), int(round((a % 360) / 10)) % 36])
    def pj(s): return Pj(s.f, .06, 7)
    def uof(s, p): return float(s.us[np.argmin(((s.C - np.array(p[:])) ** 2).sum(1))])
    def ring(s, k_): return lambda u, k: ((lambda c, p: (c + (p - c) * k_, c))(s.at(u)[0], s.f(u, 360 * k)[0]))
def us_(a, b, st): o = []; x = a; [None for _ in iter(int, 1)] if False else None; n = max(2, int((b - a) / st)); w = (b - a) / n; [o.extend((a + w * i, a + w * (i + .35), a + w * (i + .5), a + w * (i + .85))) for i in range(n)]; return o + [b]
# ---------- small tools ----------
def blob(faces, tris, w, col, k=1.0, out=0.0, cf=None):
    """carry a piece of the original over as chunky faceted metal"""
    if not faces: return
    b2 = bmesh.new(); mp = {}
    for f in faces:
        try: b2.faces.new([mp.setdefault(v.index, None) or mp.__setitem__(v.index, b2.verts.new(v.co + v.normal * out)) or mp[v.index] for v in f.verts])
        except ValueError: pass
    m_ = bpy.data.meshes.new("t"); b2.to_mesh(m_); b2.free(); o = bpy.data.objects.new("t", m_); S.collection.objects.link(o); n = sum(len(p.vertices) - 2 for p in m_.polygons)
    if n > tris: q = o.modifiers.new("d", "DECIMATE"); q.ratio = tris / n; q.use_symmetry = False
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); vs = [v.co.copy() for v in e.vertices]; fs = [(tuple(p.vertices), 0, p.normal.copy()) for p in e.polygons]; bpy.data.objects.remove(o)
    if not fs: return
    if cf is None: add(vs, fs, w, col)
    else:
        by = collections.defaultdict(list)
        for f in fs: by[cf(sum((vs[i] for i in f[0]), Vector()) / len(f[0]))].append(f)
        for c_, g in by.items(): ids = sorted({i for f in g for i in f[0]}); mp = {i: j for j, i in enumerate(ids)}; add([vs[i] for i in ids], [(tuple(mp[i] for i in f[0]), f[1], f[2]) for f in g], w, c_)
def hull(P):
    P = sorted(set(map(tuple, P))); X = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for p in P:
        while len(lo) > 1 and X(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) > 1 and X(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
def trim(P, n):      # drop the least important corners
    P = [np.array(p) for p in P]
    while len(P) > n:
        a = [abs(np.cross(P[i] - P[i - 1], P[(i + 1) % len(P)] - P[i])) if False else abs((P[i][0] - P[i - 1][0]) * (P[(i + 1) % len(P)][1] - P[i][1]) - (P[i][1] - P[i - 1][1]) * (P[(i + 1) % len(P)][0] - P[i][0])) for i in range(len(P))]; P.pop(int(np.argmin(a)))
    return P
def panels(faces, n, w, cols, th, h=.01, axis=None, stretch=1.5, half=True, shrink=.95, crease=.5, nmax=7, ridge=.014, colf=None):
    """split a surface into interlocking armour shards"""
    if len(faces) < 8: return
    C_ = np.array([f.calc_center_median()[:] for f in faces]); N_ = np.array([f.normal[:] for f in faces]); A_ = np.array([f.calc_area() for f in faces]); ax = np.array((axis or Vector((1, 0, 0)))[:]); sz = math.sqrt(A_.sum() / n)
    M_ = np.eye(3) - np.outer(ax, ax) * (1 - 1 / stretch); X = np.concatenate([C_ @ M_ / sz, N_ * crease], 1); rs = np.random.RandomState(5); s_ = [int(np.argmax(A_))]; d = ((X - X[s_[0]]) ** 2).sum(1)
    for _ in range(n - 1): k = int(np.argmax(d * (.3 + rs.rand(len(d))))); s_.append(k); d = np.minimum(d, ((X - X[k]) ** 2).sum(1))
    Z = X[s_]
    for _ in range(7): lb = ((X[:, None] - Z[None]) ** 2).sum(2).argmin(1); Z = np.array([(X[lb == k] * A_[lb == k][:, None]).sum(0) / max(A_[lb == k].sum(), 1e-9) if (lb == k).any() else Z[k] for k in range(len(Z))])
    Tr = tree(faces)
    for k in range(len(Z)):
        ids = np.nonzero(lb == k)[0]
        if len(ids) < 3: continue
        a_ = A_[ids][:, None]; c = Vector((C_[ids] * a_).sum(0) / a_.sum()); nn = Vector((N_[ids] * a_).sum(0))
        if nn.length < 1e-6: continue
        nn.normalize(); t1 = Vector(ax); t1 = (t1 - nn * t1.dot(nn)); t1 = t1.normalized() if t1.length > .2 else nn.orthogonal().normalized(); t2 = nn.cross(t1)
        pts = [((v.co - c).dot(t1), (v.co - c).dot(t2)) for i in ids for v in faces[i].verts if v.normal.dot(nn) > -.1]
        if len(pts) < 3: continue
        H_ = trim(hull(pts), nmax)
        if len(H_) < 3: continue
        e = np.ptp(np.array(H_), 0); g = max(.6, 1 - (1 - shrink) * sz / max(1e-3, min(e))); cu = sum(H_) / len(H_)
        if min(e) < sz * .16: continue
        def f(a, b, c=c, nn=nn, t1=t1, t2=t2):
            q = c + t1 * a + t2 * b; o = q + nn * sz * .7; r_ = Tr.ray_cast(o, -nn, sz * 1.5); p = r_[0] if r_[0] is not None else Tr.find_nearest(q)[0]; p = p.copy()
            if half: p.y = max(p.y, .006)
            return p, o
        c_ = colf(c, k) if colf else cols[k % len(cols)]
        poly(Pj(f, sz * .12, sz * .12), [tuple(cu + (p - cu) * g) for p in H_], h + th * .35 * R.random(), th, min(.012, th * .2), w(c) if callable(w) else w, c_, None, ridge, sz * 1.4)
# ---------- trunk ----------
sp = [n for n in arm.data.bones.keys() if TRK(n) and base(n) not in ("root", "mount_weapon")]; tl = sorted(n for n in sp if n.startswith("tail")); tl = [n for n in tl if "club" not in n] + [n for n in tl if "club" in n]; nk = sorted(n for n in sp if n.startswith("neck")); mid = sorted(n for n in sp if n.startswith("spine"))
pts = [BO[tl[-1]][1]] + [BO[n][0] for n in reversed(tl[1:])] + [BO[n][0] for n in ["hips"] + mid + ["chest"] + nk + ["head"]]
if CF.get("tail_end"): pts = [Vector(CF["tail_end"]) / U] + pts[2:]
pts = [p for i, p in enumerate(pts) if i == 0 or (p - pts[i - 1]).length > .03]
TB = Tube(pts, own=lambda b, a: not LIMB(b), cap=CF.get("cap"), recentre=True, nu=110)
if not any("club" in n for n in GN):      # tail only ever narrows towards its tip
    for i in range(16, -1, -1): TB.R[i] = np.minimum(TB.R[i], TB.R[i + 1])
    TB.r = TB.R.mean(1)
BP = TB.pj(); UL = TB.len; hipu, chu, hdu = TB.uof(BO["hips"][0]), TB.uof(BO["chest"][0]), UL
nku = TB.uof(BO[nk[0]][0]); mtu = TB.uof(BO["mount_weapon"][0]); fin = CF.get("fin", 1.0)
ribbed(TB.ring(.86), us_(.02 * UL, UL * .995, .17 * K_), 12, wtr, "frame", .85); print('CHK bones', {n: tuple(round(x * U, 2) for x in BO[n][0]) for n in BO if n in ('toes.L', 'foot.L', 'foot_L', 'hand.L')}); tick("trunk length %.1f radius %.2f" % (UL, TB.r.max()))
rad = lambda u: float(np.interp(u, TB.us, TB.r))
def shingles(u0, u1, L0):
    o = []; u = u0
    while u > u1: ln = max(.27, L0 * (.35 + .75 * rad(u))) * K_; o.append((u, u - ln)); u -= ln
    return o
TONE = lambda u: "dark" if int(u / .62 + 50) % 4 == 0 else None
def wat(u, a): return wtr(TB.f(u, a)[0])
for i, (a, b) in enumerate(shingles(UL * CF.get('top', .985), .03 * UL, .52)):
    ln = a - b; g = lambda s, q: (a - ln * s, 90 + q); m = (a + b) / 2; wd = CF.get("dors", 32); poly(BP, [g(0, -wd * .8), g(-.03, 0), g(0, wd * .8), g(.7, wd), g(1.0, wd * .55), g(1.3, 0), g(1.0, -wd * .55), g(.7, -wd)], -.02, .12, .016, wat(m, 90), TONE(m) or ("black" if i % 3 == 1 else "dark"), lambda u, v: .07 * min(1.2, (a - u) / ln), .03, .5 * K_)
    x = a - ln * .75
    if fin and abs(x - mtu) > 1.15:
        p, N = BP(x, 90); k = min(1, .25 + rad(x) * 1.1) * fin; hg = (.15 if i % 2 else .1) * k + .03 * fin; d = TB.at(x)[1]; blade(p + N * .05, -d, N, [(-ln * .5, 0), (-ln * .1, hg * .55), (ln * .75, hg * 1.35), (ln * .42, hg * .4), (ln * .45, 0)], .022 + .02 * k, wat(x, 90), "steel" if i % 2 else "blade")
p, N = BP(mtu, 90); lathe(p + N * .03, N, [(.2, 0), (.2, .05), (.17, .07), (.12, .07), (.1, .03), (0, .03)], wat(mtu, 90), seg=10, cols=["dark", "steel", "steel", "black", "black"])
for i, (a, b) in enumerate(shingles(UL * .96, .06 * UL, .62)):
    ln = a - b; g = lambda s, q: (a - ln * s, -90 + q); m = (a + b) / 2; q = 30
    if TB.flg(m, -90 + q) or TB.flg(a, -90 + q): q = 18
    if TB.flg(m, -90): continue
    poly(BP, [g(.04, -q), g(.04, q), g(.7, q * .95), g(1.12, q * .4), g(1.12, -q * .4), g(.7, -q * .95)], -.035, .1, .014, wat(m, -90), "steel" if i % 2 else "light", lambda u, v: .05 * (a - u) / ln, .02, .5 * K_)
# ---------- features carried over as metal ----------
FS = CF.get("feat", {})
EY_ = [q for q, k in FEAT if k == "eye"]; fx_ = max(v.co.x for q in SKIN for v in q.v)
FEAT = [(q, k) for q, k in FEAT if k in ("eye", "wing", "drop") or not (any((q.c - e.c).length < .13 for e in EY_ if k == "knob") or (k == "tooth" and q.hi.x > fx_ - CF.get("toothx", -9)))]
clb = [f for f in FA if "club" in fdom[f.index]]
if clb: panels([f for f in clb if f.calc_center_median().y > 0], 12, lambda c: wsk(c), ("light", "steel", "blade", "dark"), .07, .02, None, 1.2, True, .95, .4, 7, .03); panels([f for f in clb if f.calc_center_median().y <= 0], 12, lambda c: wsk(c), ("light", "steel", "blade", "dark"), .07, .02, None, 1.2, False, .95, .4, 7, .03); blob(clb, 160, lambda p: wsk(p), "frame")
for q, kd_ in FEAT:
    if kd_ in ("drop", "eye", "wing"): continue
    s_ = FS.get(kd_, {}); w = (lambda p: wsk(p)) if s_.get("soft") else norm4({q.bone: 1}) if s_.get("rigid", True) else None
    if w is None or s_.get("skin"): tot = collections.Counter(); [tot.update(SW[v.index]) for v in q.v]; w = norm4(tot)
    cs = s_.get("col", ("steel",)); col = cs[int((q.c.x * 7.3 + abs(q.c.y) * 3.1) * 10) % len(cs)]; blob(q.f, s_.get("tris", 24), w, col, out=s_.get("out", 0) / 1)
    if s_.get("panel") and q.n > 250:      # raised inner armour on the big back plates, both faces
        for sg in (1, -1):
            fs = [f for f in q.f if f.normal.y * sg > .3]
            if len(fs) > 12: panels(fs, s_["panel"], w, s_["pcol"], .05, .012, Vector((0, 0, 1)), 1.6, False, .84, .1, 6, .02)
if CF.get("sail"):
    p0, p1 = CF["sail"]; u = p0 * UL; k = 0
    while u < p1 * UL:
        sw_ = .17; c, d, y, up, *_x = TB.at(u); s0 = TB.f(u, 90)[0]; h = SKT.ray_cast(c + up * 9, -up, 9); tp = (h[0] - s0).dot(up) if h[0] is not None else 0
        c2 = TB.at(u + sw_)[0]; h2 = SKT.ray_cast(c2 + up * 9, -up, 9); tp2 = (h2[0] - s0).dot(up) if h2[0] is not None else tp
        if tp > .1:
            w = wtr(s0); gl = k % 3 == 1; e = .9 if gl else 1.0
            blade(s0, d, up, [(-.01, -.15), (.0, tp * .55 * e), (.02, tp * e), (sw_ * .5, max(tp, tp2) * e + (.0 if gl else .07)), (sw_ * .98, tp2 * e), (sw_, tp2 * .5 * e), (sw_ * .97, -.15)] if not gl else [(.03, -.1), (.03, tp * .9), (sw_ * .55, tp2 * .9), (sw_ * .55, -.1)], .03 if gl else .06, w, "glow" if gl else ("dark", "light", "black", "steel")[(k // 3 * 2 + k % 3) % 4])
        u += sw_ * (.62 if k % 3 == 1 else 1.04); k += 1
    lathe_n = 0
tick("features, %d tris" % sum(len(f) - 2 for f in F))
# ---------- head ----------
HB = lambda f: fdom[f.index] in ("head",) or base(fdom[f.index]) == "eye"; JB = lambda f: fdom[f.index] == "jaw"; keep = CF.get("keep", lambda p: None)
hf = [f for f in FA if HB(f)]; jf = [f for f in FA if JB(f)]; hv = np.array([f.calc_center_median()[:] for f in hf]); face = np.array([p for p in hv if keep(Vector(p) * U) is None]); tip = Vector(face[np.argmax(face[:, 0] - .0 * face[:, 2])]); tip.y = 0; HO = BO["head"][0].copy(); HAX = (Vector(CF["snout"]) / U - HO).normalized() if "snout" in CF else (tip - HO).normalized(); hs = CF.get("hs") or max(.35, min(1.4, float(np.ptp(face[:, 1])) / .86))
def inner(f):
    if "Mouth" in MN[f.material_index]: return True
    c = f.calc_center_median(); h = SKT.ray_cast(c + f.normal * .01 * hs, f.normal, .16 * hs); return h[0] is not None
HT, JT = CF.get("ht", 900), CF.get("jt", 350)
hc = lambda c: keep(c * U) or "frame"
blob([f for f in hf if keep(f.calc_center_median() * U) is None], HT, {"head": 1}, "frame", out=-.02 * hs); blob(jf, JT, {"jaw": 1}, "frame", out=-.015 * hs)
kf = [f for f in hf if keep(f.calc_center_median() * U)]; blob(kf, CF.get("kt", 300), {"head": 1}, "steel", out=.012, cf=lambda c: keep(c * U) or "steel")
eyes = [q for q, k in FEAT if k == "eye" and q.c.y > 0]; E = eyes[0].c if eyes else Vector(CF["eye"]) / U; re = max(.07 * hs, max(eyes[0].hi.x - eyes[0].lo.x, eyes[0].hi.z - eyes[0].lo.z) * .5 if eyes else 0) * CF.get("eyek", 1); re = min(re, CF.get('eyemax', .13) * hs)
# ================= left side, mirrored afterwards =================
def limb_tube(names, sd, ref, end):
    P_ = [BO[n][0] for n in names] + [Vector(end)]; first = P_[0] + (P_[0] - P_[1]) * CF.get("over", .3); own = set(names) | {n for n in GN if base(n) in ("toes", "foot", "hand", "sickle_1") and n[-1] == names[0][-1]}
    T_ = Tube([first] + P_, ref, sd, lambda b, a: b in own or min(a % 360, 360 - a % 360) < 65, 60, lim=2.6); T_.J = [T_.L[i + 1] for i in range(len(P_))]; return T_
def limb(tn, sd, names, styles, end, ref=None, kk=1.0, plates=1):
    T_ = limb_tube(names, sd, ref, end); PJ = T_.pj(); J = T_.J; nseg = len(names)
    def w(p):
        u = T_.uof(p); i = max(0, min(nseg - 1, int(np.searchsorted(J, u) - 1))); W_ = {names[i]: 1}
        for k in range(1, nseg):
            e = min(J[k] - J[k - 1], J[k + 1] - J[k]) * .18
            if abs(u - J[k]) < e: s = sm(J[k] - e, J[k] + e, u); W_ = {names[k - 1]: 1 - s, names[k]: s}; break
        return norm4(W_)
    ribbed(T_.ring(.76), us_(T_.len * .04, J[-1] * .995, .16 * K_ * max(.35, min(1, float(np.median(T_.r)) / .28))), 9, w, "frame", .86)
    for i, st in enumerate(styles):
        a, b = J[i], J[i + 1]; ln = b - a; W_ = {names[i]: 1}; r = float(np.interp((a + b) / 2, T_.us, T_.r)); q_ = lambda s: a + ln * s; sc = min(1, r / .32) * kk
        def pl(P, h=0., col="steel", ridge=.02, th=.09):
            cu, cv = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
            if T_.flg(q_(cu), cv) and not -70 < cv < 70: return
            poly(PJ, [(q_(s), v) for s, v in P], h * sc, th * sc, .014 * sc, W_, col, None, ridge * sc, .5 * K_)
        if st == "scap": pl([(-.1, -40), (-.12, 20), (.1, 48), (.6, 50), (.95, 20), (.9, -35), (.4, -55)], .05, "light", .05, .14); pl([(.1, -20), (.08, 15), (.5, 28), (.66, 0), (.45, -28)], .1, "dark", .015, .06)
        if st == "haunch":
            pl([(-.24, -32), (-.27, 18), (-.05, 58), (.26, 62), (.44, 14), (.34, -42), (.05, -58)], .045, "steel", .05, .15); pl([(-.14, 14), (-.02, 42), (.18, 46), (.24, 26), (.08, 12)], .095, "dark", .012, .06)
            pl([(.42, 24), (.32, 62), (.48, 106), (.84, 98), (.98, 58), (.78, 20)], .015, "light", .03, .12); pl([(.5, 40), (.5, 72), (.72, 78), (.82, 56), (.7, 36)], .06, "black", .01, .06)
            pl([(.42, -16), (.4, -72), (.58, -112), (.86, -98), (.98, -56), (.74, -16)], .01, "steel", .03, .12); [pl([(.5 + .1 * z, -30), (.5 + .1 * z, -62), (.55 + .1 * z, -62), (.55 + .1 * z, -30)], .05, "copper" if z == 1 else "black", 0, .05) for z in range(3)]
            pl([(.46, -13), (.46, 16), (.94, 18), (1.06, 0), (.92, -16)], -.02, "dark", .02); pl([(.2, 72), (.2, 118), (.72, 122), (.96, 95), (.74, 66)], -.01, "dark", .03); pl([(.3, 148), (.3, 212), (.8, 214), (.98, 180), (.8, 146)], -.02, "steel", .02)
        if st in ("shin", "lower"):
            fr = 90 if (T_.at(a)[0] - T_.at(J[max(0, i - 1)])[0].lerp(T_.at(b)[0], .5)).x >= 0 else 270; v = lambda x: x if fr == 90 else x + 180
            if i: pl([(-.2, fr), (-.05, fr - 45), (.14, fr - 48), (.32, fr), (.14, fr + 48), (-.05, fr + 45)], .05, "light", .06, .14)
            pl([(.27, 50), (.22, 90), (.27, 130), (.66, 128), (.97, 90), (.66, 52)], .015, "steel", .04)
            if plates: pl([(.34, 72), (.34, 108), (.62, 106), (.82, 90), (.62, 74)], .06, "black", .015, .05)
            pl([(.16, -30), (.18, 32), (.6, 40), (.9, 10), (.7, -28)], .01, "dark", .02); pl([(.27, -15), (.27, 22), (.52, 24), (.68, 5), (.52, -14)], .045, "steel", .01, .05) if plates else None
            pl([(.18, 150), (.16, 210), (.7, 208), (.9, 170), (.6, 142)], .01, "steel", .02); pl([(.1, 235), (.1, 305), (.5, 310), (.72, 270), (.5, 230)], .02, "light", .04)
        if st == "meta":
            pl([(.12, 40), (.06, 90), (.12, 140), (.55, 145), (.88, 90), (.55, 35)], .015, "steel", .035); pl([(.1, -35), (.1, 28), (.58, 26), (.82, -5), (.58, -38)], .005, "dark"); pl([(.1, 152), (.1, 215), (.58, 218), (.82, 185), (.58, 154)], .005, "dark"); pl([(.35, 235), (.35, 305), (.76, 300), (.94, 270), (.76, 240)], .005, "steel")
        if st == "arm": pl([(.05, -60), (.02, 0), (.05, 60), (.6, 62), (.95, 0), (.6, -62)], .02, "steel", .03, .07); pl([(.1, 80), (.1, 190), (.75, 185), (.75, 85)], .005, "dark", .015, .07)
        if st == "arm2": pl([(.12, -65), (.06, 0), (.12, 65), (.66, 60), (.95, 0), (.66, -60)], .02, "light", .03, .07); pl([(.18, 80), (.18, 190), (.75, 180), (.75, 85)], .005, "dark", .015, .07)
        # joint hub at the top of each segment
        o0 = T_.at(a)[0]; axs = T_.at(a)[2] if ref is not None else Vector((0, sd, 0)); jr = float(np.interp(a, T_.us, T_.r)); big = st in ("haunch", "scap") and i == 0
        if big: p = PJ.f(a + ln * .02, 0)[0]; disc(p + axs * .09 * sc, axs, min(.27, jr * .5), .085 * sc, W_, seg=14, glow_=True)
        elif st != "meta" or True:
            jr2 = min(.2, jr * .72); e = T_.rad(a, 0) * .97; e2 = T_.rad(a, 180) * .97; disc(o0 + axs * e, axs, jr2, .05 * min(1, jr2 / .15), W_, seg=12, glow_=i == 1 or st == "arm"); disc(o0 - axs * e2, -axs, jr2 * .9, .04 * min(1, jr2 / .15), W_, seg=8)
    for k in range(1, nseg):      # hydraulics across each joint
        a, b, c_ = J[k - 1], J[k], J[k + 1]; bk = 270 if (T_.at(b)[0] - T_.at(a)[0].lerp(T_.at(c_)[0], .5)).x >= 0 else 90; r1, r2 = T_.rad(b, bk), T_.rad((b + c_) / 2, bk)
        pr = min(.05, .16 * float(np.interp(b, T_.us, T_.r))); q = lambda u: (lambda p, c: p + (c - p) * .06)(T_.f(u, bk)[0], T_.at(u)[0]); y_ = axs * pr * 2.0
        for s in ((-1, 1) if pr > .03 else (0,)): piston(q(b - (b - a) * .38) + y_ * s, {names[k - 1]: 1}, q(b + (c_ - b) * .36) + y_ * s, {names[k]: 1}, pr)
    return T_
def foot(tn, sd, names, t0, n):       # paws and toes: original shape as faceted steel, with small top plates
    fs = [f for f in FA if fdom[f.index] in names and f.calc_center_median().y * sd > 0]; ft = [f for f in fs if f.normal.z > -.35 and f.calc_center_median().z < CF.get("toez", .35)]
    blob(fs, t0, lambda p: wsk(p, lambda k: k in names, 6) or {names[-1]: 1}, "steel", out=.004)
    if n: panels(ft, n, lambda c: norm4({max((wsk(c, lambda k: k in names, 6) or {names[-1]: 1}).items(), key=lambda t: t[1])[0]: 1}), ("dark", "steel", "light"), .035, .004, Vector((1, 0, 0)), 1.8, False, .9, .5, 6, .008)
    if n:      # cuff over the cut edge at the ankle
        S_ = {f.index for f in fs}; B_ = {v for f in fs for e in f.edges if any(q.index not in S_ for q in e.link_faces) for v in e.verts}; B_ = [v.co for v in B_ if v.co.z > min(q.co.z for f in fs for q in f.verts) + .05]
        if len(B_) > 8:
            c = sum(B_, Vector()) / len(B_); M_ = np.array([(p - c)[:] for p in B_]); a_ = Vector(np.linalg.svd(M_)[2][2]); a_ = a_ if a_.z > 0 else -a_; ax_, e1, e2 = basis(a_); h_ = M_ @ np.array(a_[:]); lo_, hi_ = np.percentile(h_, 2) - .03, np.percentile(h_, 98) + .035; an = np.arctan2(M_ @ np.array(e2[:]), M_ @ np.array(e1[:])); rr = np.hypot(M_ @ np.array(e2[:]), M_ @ np.array(e1[:]))
            def cr(k): d_ = np.abs((an - 2 * math.pi * k + math.pi) % (2 * math.pi) - math.pi); m_ = d_ < .6; return float(rr[m_].max() if m_.any() else rr.mean()) + .02
            if hi_ - lo_ < rr.mean() * 2.2: ribbed(lambda u, k: (c + ax_ * u + (e1 * math.cos(2 * math.pi * k) + e2 * math.sin(2 * math.pi * k)) * cr(k), c + ax_ * u), [lo_, lo_ + .02, lo_ + (hi_ - lo_) * .45, lo_ + (hi_ - lo_) * .55, hi_ - .02, hi_], 10, {names[0]: 1}, "dark", .92)
def sided(n, sd): return n if sd > 0 else n[:-1] + "R"
def limbs(sd):
    for tn, names, styles, end, kw in CF["limbs"]:
        e = Vector(end) / U; e.y *= sd
        if sd < 0 and not CF.get("mirror_limbs", True): ft = min((n[0][0] for n in CF["feet"]), key=lambda n: (BO[n][0] - Vector(end) / U).length); d_ = Vector(end) / U - BO[ft][0]; d_.y *= -1; e = BO[sided(ft, -1)][0] + d_
        limb(tn, sd, [sided(n, sd) for n in names], styles, e, **kw)
    for names, t0, n in CF["feet"]: foot("f", sd, [sided(n_, sd) for n_ in names], t0, n)
if not CF.get("mirror_limbs", True): limbs(1); limbs(-1)
M0V, M0F = len(V), len(F)
if CF.get("mirror_limbs", True): limbs(1)
tick("limbs, %d tris" % sum(len(f) - 2 for f in F))
SH = {"A": [[(0, .08), (0, .92), (.12, 1), (.75, 1), (1.2, .62), (1.02, .25), (.72, 0), (.12, 0)]], "B": [[(0, 0), (.1, .85), (.25, 1), (.85, 1), (1.18, .8), (.95, .12), (.8, 0)]],
      "C": [[(0, 0), (0, .4), (.62, .5), (1.2, .34), (.9, 0)], [(.0, .5), (.08, 1), (.85, 1), (1.25, .74), (.66, .6)]], "D": [[(0, .3), (.15, 1), (.8, .95), (1.25, .5), (.95, .0), (.35, 0)]]}
bay = (hipu + (nku - hipu) * CF.get("bay", (.38, .78))[0], hipu + (nku - hipu) * CF.get("bay", (.38, .78))[1])
def strip(rows, a0, a1, order, h=0., tilt=.075, cols=("steel",), phase=0, skip=None):
    for i, (a, b) in enumerate(rows):
        a -= phase * (a - b); b -= phase * (a - b); m = (a + b) / 2; am = (a0 + a1) / 2
        if skip and skip(m) or b < .02 * UL or a > UL * 1.03: continue
        if TB.flg(m, am) and TB.flg(a, am) and TB.flg(b, am): continue
        ln = a - b; j = R.uniform(-3, 3); lo, hi = a0 + j, a1 + R.uniform(-3, 3); sty = order[i % len(order)]; sty = "A" if rad(m) < .3 and sty == "C" else sty; W_ = wat(m, am)
        for k, sh in enumerate(SH[sty]):
            c_ = TONE(m) or cols[(i + k) % len(cols)]; poly(BP, [(a - ln * s, lo + (hi - lo) * q) for s, q in sh], h + .02 * k + R.uniform(-.008, .008), .12, .016, W_, c_, lambda u, v: tilt * (a - u) / ln, .022, .5 * K_)
        if sty in "AB" and ln > .3 and CF.get("detail", 1):
            if i % 2: poly(BP, [(a - ln * s, lo + (hi - lo) * q) for s, q in ((.2, .25), (.25, .78), (.62, .74), (.8, .5), (.6, .22))], h + .035, .05, .01, W_, "black" if c_ != "black" else "steel", lambda u, v: tilt * (a - u) / ln, .012)
            else:
                for z in range(3): s0 = .22 + .17 * z; poly(BP, [(a - ln * s, lo + (hi - lo) * q) for s, q in ((s0, .25), (s0 + .05, .75), (s0 + .13, .72), (s0 + .08, .22))], h + .03, .05, .007, W_, "copper" if z == 1 else "black", lambda u, v: tilt * (a - u) / ln, 0)
thr = nku + (hdu - nku) * .12
strip(shingles(UL * (CF.get('top', .985) - .01), .03 * UL, .5), 29, 62, "ABCADB", 0, .08, ("steel", "steel", "light", "steel"), .35)
strip(shingles(UL * (CF.get('top', .985) - .025), .05 * UL, .56), -8, 27, "BCADCA", -.02, .08, ("light", "steel", "steel", "dark"), 0)
strip(shingles(UL * .94, .1 * UL, .5), -48, -12, "CABD", -.035, .07, ("steel", "dark", "steel"), .2, lambda m: bay[0] - .1 < m < bay[1] + .1 or m > thr)
# open machinery bay behind curved ribs
In = lambda u, a, k: TB.f(u, a)[0].lerp(TB.at(u)[0], k); bw_ = bay[1] - bay[0]; nr = max(3, int(bw_ / (.27 * K_)))
for i in range(nr):
    u = bay[0] + bw_ * (i + .5) / nr
    if not TB.flg(u, -30): poly(BP, [(u + .06, -8), (u + .1, -30), (u + .02, -56), (u - .06, -58), (u - .01, -30), (u - .05, -8)], -.02, .1, .014, wat(u, -30), ("steel", "light", "steel", "dark", "steel")[i % 5], None, .02)
for i, (s, a, r_) in enumerate(((.12, -24, .14), (.55, -20, .16), (.85, -40, .1))): u = bay[0] + bw_ * s; q = In(u, a, .1); disc(q, q - TB.at(u)[0], r_, .05, wat(u, a), ("dark", "chrome", "black", "copper"), 12, glow_=i == 1) if not TB.flg(u, a) else None
u0, u1 = bay[0] - .02, bay[0] + bw_ * .8; piston(In(u0, -46, .06), wat(u0, -46), In(u1, -30, .06), wat(u1, -30), .045); u0, u1 = bay[0] + bw_ * .3, bay[1] + .1; piston(In(u0, -52, .07), wat(u0, -52), In(u1, -46, .07), wat(u1, -46), .036, "copper")
nh = int(24 / K_)
for a, r_, c_ in ((26.5, .026, "rubber"), (-10, .034, "rubber"), (-14, .022, "copper")): tube_([In(u, a + 3 * math.sin(u * 2.3), .07) for u in np.linspace(nku - .1, UL * .16, nh)], r_, wtr, c_, 5, nh)
rn = rad((nku + hdu) / 2); ks = min(1, rn / .42); un = np.linspace(nku - .15, hdu - .05, max(5, int((hdu - nku) / .5)))
for a, r_, c_ in ((-22, .055, "rubber"), (-36, .045, "copper"), (-50, .05, "rubber"), (-62, .036, "steel")): tube_([In(u, a + 6 * math.sin(i * 1.1), .05 + .03 * (i % 2)) for i, u in enumerate(un)], r_ * ks, wtr, c_, 6, int(max(8, (hdu - nku) / .1)) if K_ < 1.3 else 10, .14 if c_ == "rubber" else 0)
nps = max(1, int(round((hdu - nku) / 1.3)))
for i in range(nps): u0 = nku + (hdu - nku) * i / nps - .02; u1 = nku + (hdu - nku) * (i + .85) / nps; piston(In(u0, -4, -.02), wat(u0, 0), In(u1, -10, -.02), wat(u1, 0), .055 * ks); piston(In(u0, -30, -.02), wat(u0, -20), In(u1, -30, -.02), wat(u1, -20), .045 * ks)
tick("trunk armour, %d tris" % sum(len(f) - 2 for f in F))
# head armour
ex = [f for f in hf if f.calc_center_median().y > .004 and keep(f.calc_center_median() * U) is None and not inner(f) and (f.calc_center_median() - E).length > re * 1.7]; jx = [f for f in jf if f.calc_center_median().y > .004 and not inner(f)]
nt = CF.get("hn", (30, 11)); panels(ex, nt[0], {"head": 1}, CF.get("hcol", ("steel", "steel", "dark", "light", "steel", "dark")), .055 * hs, .012 * hs, HAX, 1.5, True, .95, .55, 7, .016 * hs, CF.get("hcolf")); panels(jx, nt[1], {"jaw": 1}, ("dark", "steel", "light", "steel"), .05 * hs, .008 * hs, HAX, 1.7, True, .95, .4, 7, .014 * hs)
ET = tree([f for f in hf if f.calc_center_median().y > 0]); hit = ET.find_nearest(E + Vector((0, re, 0))); n_ = ((hit[1] if hit[1] is not None else Vector((0, 1, 0))) * .5 + Vector((0, 1, 0))).normalized(); t1 = (HAX - n_ * HAX.dot(n_)).normalized(); t2 = n_.cross(t1); t2 = t2 if t2.z > 0 else -t2
def feye(a, b): q = E + t1 * a * re + t2 * b * re; o = q + n_ * .5 * hs; h = ET.ray_cast(o, -n_, .9 * hs); p = h[0] if h[0] is not None else ET.find_nearest(q)[0]; e = E + n_ * re * .55; k = (e - p).dot(n_); p = p + n_ * max(-.3 * re, min(k, re * .8)); return p, o
EP = Pj(feye, .4, .4); EP_ = lambda P, h, c, rd, th: poly(EP, P, h * hs, th * hs, .008 * hs, {"head": 1}, c, None, rd * hs, .3)
EP_([(-2.0, -1.0), (-1.9, .9), (-.4, 1.5), (1.7, .9), (2.3, -.5), (.6, -1.7), (-1.0, -1.6)], -.005, "rubber", 0, .05)
EP_([(-1.35, .55), (0, .25), (1.55, -.35), (1.35, -.85), (0, -.8), (-1.15, -.2)], .022, "glow", .008, .03)
EP_([(-2.4, 1.2), (-1.0, 2.0), (1.0, 1.7), (2.8, .3), (2.5, -.25), (1.0, .55), (-1.0, .95), (-2.2, .7)], .055, "light", .02, .08)
jh = BO["jaw"][0] if "jaw" in BO else None; hy = None if jh is None else SKT.ray_cast(Vector((jh.x + .06 * hs, 3, jh.z)), Vector((0, -1, 0)))[0]
if hy is not None and CF.get("hinge", 1): disc(hy + Vector((0, .02 * hs, 0)), (0, 1, 0), .12 * hs, .045 * hs, {"head": 1}, seg=12, glow_=True)
wings = [q for q, k in FEAT if k == "wing" and q.c.y > 0]
for q in wings:
    W_ = lambda c: wsk2(c); kd2 = KDTree(len(q.v)); [kd2.insert(v.co, v.index) for v in q.v]; kd2.balance()
    def wsk2(c, n=6):
        o = {}
        for _, i, d in kd2.find_n(c, n):
            for k, x in SW[i].items(): o[k] = o.get(k, 0) + x / (d + 1e-3)
        return norm4(o)
    blob(q.f, 360, wsk2, "frame"); up_ = [f for f in q.f if f.normal.z > .3]; dn_ = [f for f in q.f if f.normal.z < -.3]
    panels(up_, 34, wsk2, ("steel", "light", "dark", "steel", "light"), .05, .012, Vector((1, -.25, 0)).normalized(), 3.2, True, .93, .05, 6, .012); panels(dn_, 18, wsk2, ("dark", "steel", "light"), .05, .01, Vector((1, -.25, 0)).normalized(), 3.0, True, .93, .05, 6, .012)
tick("head, %d tris" % sum(len(f) - 2 for f in F))
# ---------- mirror, texture (shared with the T-Rex) ----------
for i in range(len(V)): V[i] = Vector((V[i].x, V[i].y, max(V[i].z, .004)))
for o_ in ms[:1] + [arm]: bpy.data.objects.remove(o_)      # else the original shades the new body in the AO bake
_t = _m.split("# ---------- mirror ----------")[1]; _t = _t.replace("TRexMech_Body", ID + "Mech_Body").replace('n[:-1] + "R" if n.endswith("_L") else n', 'n[:-1] + "R" if n.endswith(("_L", ".L")) else n')
_t = _t.replace("bpy.ops.wm.save_as_mainfile(filepath=BLEND)", "[bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o is not ob]; me.transform(Matrix.Scale(U, 4)); me.update(); bpy.ops.wm.save_as_mainfile(filepath=BLEND)")
exec(_t)
