"""Fully mechanical T-Rex wrapped on the approved T-Rex's own surface.  args: tex_dir, out.blend, texsize, _"""
import os, time
_dir = os.path.dirname(os.path.abspath(__file__)); _src = open(os.path.join(_dir, "t9_build.py"), encoding="utf-8-sig").read()
_src = _src.split("bpy.context.view_layer.update(); bpy.ops.object.select_all")[0]; exec(_src.replace("__file__", repr(os.path.join(_dir, "x.py")).replace("\\\\", "/")) if False else _src)
from mathutils.bvhtree import BVHTree
R = random.Random(21); bpy.context.view_layer.update()
# ---------- the approved T-Rex's volumes, one ray target per moving part ----------
def soup(objs):
    v, f = [], []
    for o in objs:
        k = len(v); M = o.matrix_world; v += [M @ q.co for q in o.data.vertices]; f += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f)
gp = dict(body=[parts[0]], skull=[parts[1]], jaw=[parts[2]], legR=[parts[3]], legL=[parts[4]], armR=[parts[5]], armL=[parts[6]])
for o in parts[7:]:
    c = o.matrix_world.translation; s = "L" if c.y > 0 else "R"
    if c.z < .5: k = None
    elif c.x > 3.7: k = "skull"
    elif c.x > 2.4 and c.z < 1.9: k = None
    elif abs(c.x - .22) < .02 or abs(c.x + .22) < .02 or c.z < 2.0: k = "leg" + s
    else: k = "body"
    if k: gp[k].append(o)
T_ = {k: soup(v) for k, v in gp.items()}
for o in parts + small: bpy.data.objects.remove(o)
def cast(tree, o, d):
    h = T_[tree].ray_cast(o, d)
    return h[0] if h[0] is not None else T_[tree].find_nearest(o + d * 3)[0]
# projections: 2D design space -> point on the T-Rex surface
class Pj:
    def __init__(s, f, eu, ev): s.f, s.eu, s.ev = f, eu, ev
    def __call__(s, u, v):
        p, o = s.f(u, v); a = s.f(u + s.eu, v)[0] - s.f(u - s.eu, v)[0]; b = s.f(u, v + s.ev)[0] - s.f(u, v - s.ev)[0]; n = a.cross(b)
        if n.length < 1e-9: n = o - p
        n.normalize(); return p, (n if n.dot(o - p) > 0 else -n)
_bx = [r[0] for r in body.a.tolist()]; bodyc = lambda x: float(np.interp(x, _bx, body.a[:, 2]))
def f_body(x, a): c = Vector((x, 0, bodyc(x))); d = Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a)))); return cast("body", c + d * 3, -d), c + d * 3
def f_ring(L, tree):
    def f(px, a):
        w, t, b = L.at(px); c = HL(px, (t + b) / 2); r = math.radians(a); d = Vector((0, 1, 0)) * math.cos(r) + UPV * math.sin(r); return cast(tree, c + d * 2, -d), c + d * 2
    return f
def f_side(tree):
    def f(px, py): o = HL(px, py, 2); return cast(tree, o, Vector((0, -1, 0))), o
    return f
def f_xz(tree):
    def f(x, z): o = Vector((x, 3, z)); return cast(tree, o, Vector((0, -1, 0))), o
    return f
def f_limb(L, tree):
    def f(t, a): c = Vector(L.row(t)[:3]); d, y, u = L.frame(t); r = math.radians(a); q = y * math.cos(r) + u * math.sin(r); return cast(tree, c + q * 1.2, -q), c + q * 1.2
    return f
ARML = arm(1)
BODY, SKR, SKS, JWR, JWS = Pj(f_body, .05, 6), Pj(f_ring(skull, "skull"), 25, 6), Pj(f_side("skull"), 22, 22), Pj(f_ring(jaw, "jaw"), 25, 6), Pj(f_side("jaw"), 22, 22)
THI, LEG, ARML_ = Pj(f_xz("legL"), .05, .05), Pj(f_limb(far, "legL"), .12, 8), Pj(f_limb(ARML, "armL"), .15, 10)
# ---------- mesh store ----------
V, VW, VL, F, FC, FE, FK = [], [], [], [], [], [], []
PAL = dict(steel="#a2a9b1", light="#b9ab90", dark="#6a727d", black="#3d424c", frame="#3a3f48", chrome="#c9ced3", rubber="#24262b", copper="#9a5f3a", rust="#6f4a36", blade="#d3d6d6", glow="#ff9a1f", hot="#ffe08a")
def add(vs, fs, w, col, edge=None, ref=None, kind=0, glowf=False):
    """vs points, fs (indices, edge, ref direction); w weight dict or function of a point"""
    k = len(V); c = sum(vs, Vector()) / len(vs); seed = R.random(); ax = max(vs, key=lambda q: (q - c).length) - c; ax = ax.normalized() if ax.length > 1e-6 else Vector((1, 0, 0))
    e2 = ax.cross(Vector((.3, .9, .2))).normalized()
    for p in vs: V.append(p); VW.append(w(p) if callable(w) else w); VL.append(((p - c).dot(ax), (p - c).dot(e2), seed))
    for idx, ed, rf in fs:
        q = [vs[i] for i in idx]; n = (q[1] - q[0]).cross(q[2] - q[0]); n = n if n.length > 1e-12 else (q[2] - q[0]).cross(q[-1] - q[0])
        if n.dot(rf) < 0: idx = idx[::-1]
        F.append(tuple(i + k for i in idx)); FC.append(col); FE.append(ed); FK.append(kind)
def poly(pj, pts, h=.0, th=.09, bev=.016, w=None, col="steel", tilt=None, ridge=0, sub=None, mir=1):
    """faceted armour shard. pts in design space, tilt(u,v)->extra height, ridge lifts the centre"""
    out = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]; out.append(p)
        d = (pj.f(*p)[0] - pj.f(*q)[0]).length; k = int(d / (sub or .44))
        out += [(p[0] + (q[0] - p[0]) * j / (k + 1), p[1] + (q[1] - p[1]) * j / (k + 1)) for j in range(1, k + 1)]
    n = len(out); cu, cv = sum(p[0] for p in out) / n, sum(p[1] for p in out) / n; H_ = lambda u, v: h + (tilt(u, v) if tilt else 0)
    rows = [[], [], [], []]; norm = []
    for u, v in out:
        p, N = pj(u, v); e = H_(u, v); norm.append(N); rows[0].append(p + N * (e - th)); rows[1].append(p + N * (e - bev)); mu, mv = cu + (u - cu) * .5, cv + (v - cv) * .5; mp, mN = pj(mu, mv); rows[3].append(mp + mN * (H_(mu, mv) + ridge * .55))
        rows[2].append(p + N * e)
    cp, cN = pj(cu, cv); ctr = cp + cN * (H_(cu, cv) + ridge)
    for i in range(n): d = rows[3][i] - rows[2][i]; rows[2][i] = rows[2][i] + d.normalized() * min(bev * 1.25, d.length * .5)
    vs = sum(rows, []) + [ctr]; fs = []
    for i in range(n):
        j = (i + 1) % n; o_ = (rows[1][i] + rows[1][j]) / 2 - cp; o_ = o_ - cN * o_.dot(cN); g = lambda r, k: r * n + k
        fs.append(((g(0, i), g(0, j), g(1, j), g(1, i)), 2, o_)); fs.append(((g(1, i), g(1, j), g(2, j), g(2, i)), 1, norm[i] + o_.normalized() * .5)); fs.append(((g(2, i), g(2, j), g(3, j), g(3, i)), 0, norm[i])); fs.append(((g(3, i), g(3, j), 4 * n), 0, cN))
    # one flat chart per plate: top as seen from above, chamfer and sides folded out around it
    t1 = cN.orthogonal().normalized(); t2 = cN.cross(t1); f2 = lambda q: np.array([(q - ctr).dot(t1), (q - ctr).dot(t2)]); ch = np.zeros((len(vs), 2))
    for i in range(n):
        a = f2(rows[2][i]); ch[2 * n + i] = a; ch[3 * n + i] = f2(rows[3][i]); o_ = a / max(1e-6, np.linalg.norm(a)); ch[n + i] = a + o_ * bev * 1.7; ch[i] = a + o_ * (bev * 1.7 + (th - bev) * .5)
    CHART.append((len(F), len(F) + len(fs), len(V), ch)); add(vs, fs, w, col); return ctr, cN
CHART = []
def basis(ax): ax = Vector(ax).normalized(); a = ax.orthogonal().normalized(); return ax, a, ax.cross(a)
def lathe(p, ax, prof_, w, col="dark", seg=12, cols=None):
    """prof_ = [(radius, height along axis)...]; cols per band"""
    p = Vector(p); ax, a, b = basis(ax); K_ = len(prof_)
    for i in range(K_ - 1):
        if prof_[i + 1][0] < 1e-3: tipz = prof_[i + 1][1]
        vs = [p + ax * z + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * max(r, 1e-4) for r, z in (prof_[i], prof_[i + 1]) for k in range(seg)]
        r0, r1 = prof_[i][0], prof_[i + 1][0]
        dr, dz = prof_[i + 1][0] - prof_[i][0], prof_[i + 1][1] - prof_[i][1]; c_ = (cols or [col] * K_)[i]; fs = []
        for k in range(seg):
            rad = a * math.cos(2 * math.pi * (k + .5) / seg) + b * math.sin(2 * math.pi * (k + .5) / seg); ref = rad * dz - ax * dr; j = (k + 1) % seg
            fs.append(((k, j, seg) if r1 < 1e-3 else (0, 1 + j, 1 + k) if r0 < 1e-3 else (k, j, seg + j, seg + k), 1 if abs(dr) > 1e-6 and abs(dz) > 1e-6 and abs(dz) < .03 else 0, ref))
        if r1 < 1e-3: vs = vs[:seg] + [p + ax * prof_[i + 1][1]]
        elif r0 < 1e-3: vs = [p + ax * prof_[i][1]] + vs[seg:]
        add(vs, fs, w, c_, kind=1 if c_ in ("glow", "hot") else 0)
def disc(p, ax, r, h, w, cols=("dark", "steel", "black", "steel"), seg=12, glow_=False):
    lathe(p, ax, [(r, -h), (r, h * .5), (r * .9, h * .75), (r * .72, h * .75), (r * .66, h * .35), (r * .42, h * .35), (r * .38, h), (r * .16, h), (0, h * .8)], w, seg=seg, cols=[cols[0], cols[1], cols[1], cols[2], "glow" if glow_ else cols[2], cols[3], cols[3], cols[2]])
    ax_, a, b = basis(ax)
    for k in range(6 if r > .15 else 0): q = Vector(p) + (a * math.cos(k * 1.047) + b * math.sin(k * 1.047)) * r * .81; lathe(q, ax, [(r * .07, h * .7), (r * .07, h * .9), (0, h * .9)], w, "chrome", 5)
def tube_(pts, r, w, col="rubber", seg=6, n=None, rib=0):
    P = [Vector(p) for p in pts]; n = n or max(4, int(sum((a - b).length for a, b in zip(P, P[1:])) / .14)); C_ = []
    for i in range(n + 1):
        t = i / n * (len(P) - 1); j = min(int(t), len(P) - 2); f_ = t - j; a, b, c, d = P[max(j - 1, 0)], P[j], P[j + 1], P[min(j + 2, len(P) - 1)]
        C_.append(.5 * (2 * b + (c - a) * f_ + (2 * a - 5 * b + 4 * c - d) * f_ ** 2 + (3 * b - a - 3 * c + d) * f_ ** 3))
    vs, fs = [], []; up = (C_[1] - C_[0]).orthogonal().normalized()
    for i, c in enumerate(C_):
        d = (C_[min(i + 1, n)] - C_[max(i - 1, 0)]).normalized(); up = (up - d * up.dot(d)).normalized(); sd = d.cross(up); rr = r * (1 + rib * (i % 2))
        vs += [c + (up * math.cos(2 * math.pi * k / seg) + sd * math.sin(2 * math.pi * k / seg)) * rr for k in range(seg)]
    for i in range(n):
        for k in range(seg): j = (k + 1) % seg; q = (i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k); fs.append((q, 0, sum((vs[z] for z in q), Vector()) / 4 - (C_[i] + C_[i + 1]) / 2))
    add(vs, fs, w, col)
def mixw(a, b, s):
    o = {}
    for d, k in ((a, 1 - s), (b, s)):
        for n, x in d.items(): o[n] = o.get(n, 0) + x * k
    return o
def piston(a, wa, b, wb, r=.05, col="dark"):
    a, b = Vector(a), Vector(b); d = b - a; L_ = d.length; w = lambda p: mixw(wa, wb, min(1, max(0, (p - a).dot(d) / L_ ** 2)))
    lathe(a, d, [(r * .6, 0), (r, .02), (r, L_ * .1), (r * 1.18, L_ * .11), (r * 1.18, L_ * .16), (r, L_ * .17), (r, L_ * .52), (r * 1.2, L_ * .53), (r * 1.2, L_ * .58), (r * .55, L_ * .59)], w, seg=6, cols=[col, col, "steel", "steel", "steel", col, "copper", "copper", "copper"])
    lathe(a, d, [(r * .52, L_ * .5), (r * .52, L_ * .97)], w, "chrome", 6); s_ = d.cross(Vector((0, 1, 0))); s_ = s_ if s_.length > .1 else Vector((1, 0, 0)); s_ = d.cross(s_)
    for q, wq in ((a, wa), (b, wb)): lathe(q, s_, [(0, -r * 1.2), (r * .95, -r * 1.2), (r * .95, r * 1.2), (0, r * 1.2)], wq, "dark", 6)
def blade(o, fw, up, prof_, th, w, col="steel", tip=None):
    """knife-edged fin; prof_ in (forward, up) metres"""
    o, fw, up = Vector(o), Vector(fw).normalized(), Vector(up); up = (up - fw * up.dot(fw)).normalized(); s_ = fw.cross(up); n = len(prof_); out = [o + fw * a + up * b for a, b in prof_]; c = sum(out, Vector()) / n
    inn = [c + (p - c) * .72 for p in out]; vs = out + [p + s_ * th for p in inn] + [p - s_ * th for p in inn]; fs = []
    for i in range(n): j = (i + 1) % n; fs += [((i, j, n + j, n + i), 1, s_), ((i, j, 2 * n + j, 2 * n + i), 1, -s_)]
    fs += [(tuple(range(n, 2 * n)), 0, s_), (tuple(range(2 * n, 3 * n)), 0, -s_)]; add(vs, fs, w, col)
def claw(b, d, dn, ln, wd, ht, w, col="blade", hook=.35):
    """faceted sickle: diamond section sweeping down"""
    b, d, dn = Vector(b), Vector(d).normalized(), Vector(dn).normalized(); s_ = d.cross(dn).normalized(); vs = []; fs = []; N_ = 5; C_ = []
    for i in range(N_):
        t = i / N_; c = b + d * ln * t + dn * ln * hook * (t ** 2 - .35 * t); k = (1 - t) ** .75; C_.append(c); vs += [c - dn * ht * k, c + s_ * wd * k, c + dn * ht * .9 * k, c - s_ * wd * k]
    vs.append(b + d * ln + dn * ln * hook * .65); C_.append(vs[-1])
    for i in range(N_ - 1):
        for k in range(4): j = (k + 1) % 4; q = (i * 4 + k, i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + k); fs.append((q, 0, sum((vs[z] for z in q), Vector()) / 4 - (C_[i] + C_[i + 1]) / 2))
    for k in range(4): j = (k + 1) % 4; q = ((N_ - 1) * 4 + k, (N_ - 1) * 4 + j, N_ * 4); fs.append((q, 0, sum((vs[z] for z in q), Vector()) / 3 - (C_[-2] * .67 + C_[-1] * .33)))
    fs.append(((0, 1, 2, 3), 2, -d)); add(vs, fs, w, col)
def ribbed(ring, us, seg, w, col="frame", amp=.88, close=False):
    """corrugated inner frame; ring(u,k01)->(point, centre)"""
    vs, fs, cs = [], [], []
    for i, u in enumerate(us):
        c = ring(u, 0)[1]; k_ = 1 if i % 4 in (0, 1) else amp; cs.append(c)
        vs += [c + (ring(u, k / seg)[0] - c) * k_ for k in range(seg)]
    for i in range(len(us) - 1):
        for k in range(seg): j = (k + 1) % seg; q = (i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k); m = sum((vs[z] for z in q), Vector()) / 4; fs.append((q, 0 if i % 4 == 0 else 2, m - (cs[i] + cs[i + 1]) / 2))
    fs.append((tuple(range(seg)), 2, cs[0] - cs[1])); fs.append((tuple(range(len(vs) - seg, len(vs))), 2, cs[-1] - cs[-2])); add(vs, fs, w, col)
# ---------- spine weights: every piece moves rigidly, sharing the bend between neighbours ----------
TX = [-6.85, -5.6, -4.5, -3.4, -2.3, -1.2, -.1]; MID = [((TX[i] + TX[i + 1]) / 2, "tail_%d" % (6 - i)) for i in range(6)] + [(.22, "hips"), (.85, "spine_1"), (1.45, "spine_2"), (2.07, "chest"), (2.64, "neck_1"), (3.1, "neck_2"), (3.52, "neck_3"), (4.0, "head")]
def bw(x):
    if x <= MID[0][0]: return {MID[0][1]: 1}
    for (a, n), (b, m) in zip(MID, MID[1:]):
        if x <= b: s = (x - a) / (b - a); s = min(1, max(0, (s - .2) / .6)); return {n: 1 - s, m: s} if 0 < s < 1 else {n if s <= 0 else m: 1}
    return {"head": 1}
bwp = lambda p: bw(p.x)
HD, JW = {"head": 1}, {"jaw": 1}
# ================= central pieces =================
def bring(k_): return lambda x, k: ((lambda r, c: (Vector((x, r[3] * k_ * math.cos(2 * math.pi * k), c + (r[4] if k < .5 else r[5]) * k_ * math.sin(2 * math.pi * k))), Vector((x, 0, c))))(body.row(float(np.interp(x, _bx, range(len(_bx))))), bodyc(x)))
xs = []; x = -6.5
while x < 3.85: st = .042 + .055 * min(1, max(0, (x + 6.5) / 4)); xs += [x, x + st * .8, x + st * 1.15, x + st * 1.95]; x += st * 2.3
ribbed(bring(.86), xs, 12, bwp, "frame", .84); tick("core")
# dorsal armour: overlapping keeled shingles from skull to tail tip
def shingles(x0, x1, L0, k=1.0):
    o = []; x = x0
    while x > x1: r = body.row(float(np.interp(x, _bx, range(len(_bx)))))[3]; ln = max(.27, L0 * (.35 + .75 * r) * k); o.append((x, x - ln)); x -= ln
    return o
TONE = lambda x: "dark" if any(a < x < b for a, b in ((-4.9, -4.5), (-3.55, -3.0), (-2.3, -1.9), (-.7, -.25), (.95, 1.35), (2.2, 2.7), (3.1, 3.4))) else None      # keeps the T-Rex's own stripe rhythm
dors = shingles(3.62, -6.35, .52)
for i, (a, b) in enumerate(dors):
    ln = a - b; g = lambda s, q: (a - ln * s, 90 + q); W_ = bw((a + b) / 2); wide = 34 if a < -3 else 30
    poly(BODY, [g(0, -wide * .8), g(-.03, 0), g(0, wide * .8), g(.7, wide), g(1.0, wide * .55), g(1.32, 0), g(1.0, -wide * .55), g(.7, -wide)], -.02, .12, .016, W_, TONE((a + b) / 2) or ("black" if i % 3 == 1 else "dark"), lambda u, v: .075 * min(1.2, (a - u) / ln), .035)
    x = a - ln * .75; clear = .2 < x < 2.35           # leave the weapon mount open
    p, N = BODY(x, 90); k = min(1, .25 + body.row(float(np.interp(x, _bx, range(len(_bx)))))[3] * 1.1)
    if not clear: hgt = (.15 if i % 2 else .1) * k + .03; blade(p + N * .05, (-1, 0, 0), (0, 0, 1), [(-ln * .5, 0), (-ln * .1, hgt * .55), (ln * .75, hgt * 1.35), (ln * .42, hgt * .4), (ln * .45, 0)], .022 + .02 * k, W_, "steel" if i % 2 else "blade")
# weapon hardpoint, flush with the back
p, N = BODY(1.25, 90); lathe(p + N * .03, N, [(.2, 0), (.2, .05), (.17, .07), (.12, .07), (.1, .03), (0, .03)], bw(1.25), seg=10, cols=["dark", "steel", "steel", "black", "black"])
# belly keel plates
for i, (a, b) in enumerate(shingles(3.3, -5.2, .62)):
    ln = a - b; g = lambda s, q: (a - ln * s, -90 + q); q = 30 if a > 0 else 34
    if -.55 < (a + b) / 2 < .75: q = 20
    poly(BODY, [g(.04, -q), g(.04, q), g(.7, q * .95), g(1.12, q * .4), g(1.12, -q * .4), g(.7, -q * .95)], -.035, .1, .014, bw((a + b) / 2), "steel" if i % 2 else "light", lambda u, v: .05 * (a - u) / ln, .02)
blade((-6.45, 0, 3.6), (-1, 0, .27), (0, 0, 1), [(-.35, .05), (.0, .12), (.42, .03), (.1, -.09), (-.3, -.08)], .035, bw(-6.8), "blade")
# skull core and jaw core double as the inside of the mouth
def hring(L, kw, top, bot):
    def f(px, k): w, t, b = L.at(px); t, b = t + top, b - bot; c = HL(px, (t + b) / 2); a = 2 * math.pi * k; co, si = math.cos(a), math.sin(a); e = .72; return c + Vector((0, math.copysign(abs(co) ** e, co) * w * kw, 0)) + UPV * math.copysign(abs(si) ** e, si) * (b - t) / 2 * K, c
    return f
hx = []; x = 775
while x < 1690: hx += [x, x + 22, x + 30, x + 48]; x += 56
ribbed(hring(skull, .86, 28, 6), hx, 12, HD, "frame", .9); hx = [x for x in hx if x < 1665]; ribbed(hring(jaw, .84, 14, 26), hx, 12, JW, "frame", .9)
# crown and snout ridge
for i, (a, b, wd) in enumerate(((955, 790, 34), (1100, 935, 26), (1245, 1080, 24), (1400, 1225, 34), (1545, 1380, 36), (1690, 1525, 40))):
    ln = a - b; g = lambda s, q: (a - ln * s, 90 + q)
    poly(SKR, [g(.0, -wd * .55), g(-.08, 0), g(0, wd * .55), g(.55, wd), g(1.0, wd * .6), g(1.15, 0), g(1.0, -wd * .6), g(.55, -wd)], -.005, .07, .012, HD, "dark" if i % 2 else "black", lambda u, v: .03 * (a - u) / ln, .022, .25)
# snout tip and chin, laid out looking straight at the face: (sideways metres, height in profile units)
def f_nose(tree):
    def f(y, py): o = HL(2300, py, y); return cast(tree, o, -AX), o
    return f
NO, CH = Pj(f_nose("skull"), .02, 18), Pj(f_nose("jaw"), .02, 14)
poly(NO, [(0, 205), (.07, 228), (.1, 300), (.085, 385), (.045, 438), (-.045, 438), (-.085, 385), (-.1, 300), (-.07, 228)], .03, .1, .012, HD, "dark", None, .03, .2)
poly(NO, [(-.035, 262), (.035, 262), (.05, 330), (.03, 400), (-.03, 400), (-.05, 330)], .066, .05, .009, HD, "steel", None, .012, .3)
poly(CH, [(0, 528), (.085, 535), (.1, 575), (.06, 618), (-.06, 618), (-.1, 575), (-.085, 535)], .025, .09, .012, JW, "steel", None, .02, .2)
# chin and jaw underside
for a, b in ((1716, 1560), (1540, 1330), (1310, 1090), (1070, 850)):
    ln = a - b; g = lambda s, q: (a - ln * s, -90 + q); poly(JWR, [g(0, -44), g(0, 44), g(.7, 46), g(1.08, 20), g(1.08, -20), g(.7, -46)], -.01, .06, .012, JW, "dark" if a in (1540, 1070) else "steel", lambda u, v: .02 * (a - u) / ln, .012, .25)
tube_([HL(1010, 560), HL(1250, 545), HL(1480, 560), HL(1590, 560)], .05, JW, "copper", 6, 14, .28)       # segmented tongue
lathe(HL(915, 470), AX, [(.17, 0), (.17, .03), (.13, .05), (.1, .02), (0, .02)], HD, seg=12, cols=["dark", "steel", "glow", "hot"])      # furnace in the throat
tick("centre %d" % len(F))
# ================= left side, mirrored afterwards =================
M0V, M0F = len(V), len(F)
SH = {"A": [[(0, .08), (0, .92), (.12, 1), (.75, 1), (1.2, .62), (1.02, .25), (.72, 0), (.12, 0)]], "B": [[(0, 0), (.1, .85), (.25, 1), (.85, 1), (1.18, .8), (.95, .12), (.8, 0)]],
      "C": [[(0, 0), (0, .4), (.62, .5), (1.2, .34), (.9, 0)], [(.0, .5), (.08, 1), (.85, 1), (1.25, .74), (.66, .6)]], "D": [[(0, .3), (.15, 1), (.8, .95), (1.25, .5), (.95, .0), (.35, 0)]]}
def strip(rows, a0, a1, order, h=0., tilt=.075, cols=("steel",), jitter=6, phase=0, skip=None, bend=None):
    for i, (a, b) in enumerate(rows):
        a -= phase * (a - b); b -= phase * (a - b); m = (a + b) / 2
        if skip and skip(m): continue
        ln = a - b; j = R.uniform(-jitter, jitter) * .5; lo, hi = a0 + (bend(m) if bend else 0) + j, a1 + (bend(m) if bend else 0) + R.uniform(-jitter, jitter) * .5; sty = order[i % len(order)]; W_ = bw(m)
        for k, sh in enumerate(SH[sty]):
            c_ = TONE(m) or cols[(i + k) % len(cols)]; e = h + .02 * k + R.uniform(-.008, .008)
            poly(BODY, [(a - ln * s, lo + (hi - lo) * q) for s, q in sh], e, .12, .016, W_, c_, lambda u, v: tilt * (a - u) / ln, .022)
        if sty in "AB" and ln > .3:      # second skin: small raised panel or louvres
            if i % 2: poly(BODY, [(a - ln * s, lo + (hi - lo) * q) for s, q in ((.2, .25), (.25, .78), (.62, .74), (.8, .5), (.6, .22))], h + .035, .05, .01, W_, "black" if c_ != "black" else "steel", lambda u, v: tilt * (a - u) / ln, .012)
            else:
                for z in range(3): s0 = .22 + .17 * z; poly(BODY, [(a - ln * s, lo + (hi - lo) * q) for s, q in ((s0, .25), (s0 + .05, .75), (s0 + .13, .72), (s0 + .08, .22))], h + .03, .05, .007, W_, "copper" if z == 1 else "black", lambda u, v: tilt * (a - u) / ln, 0)
up = shingles(3.55, -6.1, .5); mid_ = shingles(3.35, -5.7, .56); lo_ = shingles(3.1, -4.3, .5)
strip(up, 28, 62, "ABCADB", .0, .08, ("steel", "steel", "light", "steel"), 5, .35)
strip(mid_, -8, 27, "BCADCA", -.02, .08, ("light", "steel", "steel", "dark"), 6, 0, lambda m: -.4 < m < .75 or 1.75 < m < 2.35)
strip(lo_, -48, -12, "CABD", -.035, .07, ("steel", "dark", "steel"), 5, .2, lambda m: -.7 < m < 2.4 or m > 2.75)
In = lambda x, a, k: (lambda s_, c_: s_ + (c_ - s_) * k)(BODY.f(x, a)[0], Vector((x, 0, bodyc(x))))
for i, x in enumerate((.72, 1.0, 1.28, 1.56, 1.84)):       # curved ribs over an open engine bay
    c_ = ("steel", "light", "steel", "dark", "steel")[i]; poly(BODY, [(x + .06, -8), (x + .1, -30), (x + .02, -56), (x - .06, -58), (x - .01, -30), (x - .05, -8)], -.02, .1, .014, bw(x), c_, None, .02)
for i, (x, a, r_) in enumerate(((.86, -24, .14), (1.42, -20, .16), (1.7, -40, .1))): q = In(x, a, .1); disc(q, q - Vector((x, 0, bodyc(x))), r_, .05, bw(x), ("dark", "chrome", "black", "copper"), 12, glow_=i == 1)
piston(In(.7, -46, .06), bw(.7), In(1.62, -30, .06), bw(1.62), .045); piston(In(1.1, -52, .07), bw(1.1), In(1.95, -46, .07), bw(1.95), .036, "copper")
# rib struts seen through the belly gaps + hoses running the length of the body
for q, r_, c_ in ((26.5, .026, "rubber"), (-10, .034, "rubber"), (-14, .022, "copper")): tube_([BODY.f(x, q + 3 * math.sin(x * 2.3))[0].lerp(Vector((x, 0, bodyc(x))), .07) for x in np.linspace(2.6, -5.4, 26)], r_, bwp, c_, 5, 32)
S_ = lambda x, a, k=.0: (lambda pn: pn[0] + pn[1] * k)(BODY(x, a))
# exposed throat: hydraulic rams and a fat hose bundle from chest to skull
for a, r_, c_, k in ((-22, .055, "rubber", -.05), (-36, .045, "copper", -.04), (-50, .05, "rubber", -.05), (-62, .036, "steel", -.03)): tube_([S_(2.35, a, k), S_(2.8, a - 5, k), S_(3.25, a + 3, k), S_(3.6, a + 8, k), S_(3.86, a + 14, k - .03)], r_, bwp, c_, 7, 22, .16 if c_ == "rubber" else 0)
piston(S_(2.5, 4, -.01), bw(2.5), S_(3.55, -4, -.02), bw(3.55), .06); piston(S_(2.45, -28, .0), bw(2.45), HL(840, 640, .24), JW, .05)
# ---- head ----
def sk(pts, h=.0, col="steel", ridge=.015, th=.07, tilt=None, w=HD, pj=SKS): return poly(pj, pts, h, th, .011, w, col, tilt, ridge, .22)
sk([(1040, 170), (1130, 165), (1225, 195), (1235, 262), (1150, 300), (1055, 285)], -.045, "rubber", 0, .03)             # socket
sk([(1085, 214), (1140, 226), (1192, 236), (1186, 256), (1135, 262), (1094, 246)], .0, "glow", .012, .05); FK[-24:] = FK[-24:]
sk([(770, 175), (900, 120), (985, 118), (1010, 190), (985, 300), (880, 335), (790, 300)], .015, "steel", .02); sk([(830, 190), (950, 150), (965, 205), (930, 270), (850, 285)], .05, "dark", .012, .05)
sk([(955, 168), (1040, 112), (1110, 108), (1185, 140), (1290, 178), (1270, 206), (1190, 200), (1110, 180), (1030, 205)], .05, "light", .03, .11)      # scowling brow
sk([(890, 352), (1010, 305), (1060, 312), (1150, 322), (1240, 292), (1262, 350), (1225, 440), (1130, 484), (1040, 478), (930, 452)], .02, "steel", .02)      # cheek
sk([(985, 360), (1090, 352), (1180, 352), (1170, 400), (1110, 440), (1020, 428)], .05, "dark", .012, .05)
sk([(1255, 215), (1335, 190), (1420, 260), (1365, 340), (1285, 330), (1250, 280)], -.005, "dark", .015)
for z in range(3): sk([(1282 + 34 * z, 235 + 8 * z), (1300 + 34 * z, 232 + 8 * z), (1318 + 30 * z, 305 + 3 * z), (1300 + 30 * z, 308 + 3 * z)], .025, "rubber" if z != 1 else "copper", 0, .04)
sk([(1345, 172), (1500, 165), (1580, 200), (1600, 265), (1500, 290), (1430, 255)], .012, "steel", .02)
sk([(1262, 352), (1375, 350), (1440, 285), (1590, 300), (1585, 385), (1440, 385), (1300, 420)], .02, "light", .018)
sk([(1245, 448), (1300, 428), (1440, 395), (1580, 396), (1590, 502), (1520, 510), (1430, 492), (1340, 474)], .008, "dark", .012)
sk([(1590, 205), (1655, 235), (1712, 300), (1748, 385), (1720, 440), (1610, 495), (1600, 400), (1612, 290)], .015, "steel", .022); poly(NO, [(.085, 225), (.15, 250), (.2, 330), (.19, 420), (.11, 432), (.105, 385), (.12, 300)], .02, .1, .012, HD, "light", None, .02, .2)
poly(NO, [(.115, 268), (.15, 280), (.155, 308), (.128, 304)], .045, .04, .006, HD, "rubber", None, 0, .3)
hp_ = HL(822, 470); yy = SKS(822, 440)[0].y; disc((hp_.x, yy + .005, hp_.z), (0, 1, 0), .135, .05, HD, glow_=True)
sk([(748, 540), (840, 560), (930, 480), (1010, 500), (1030, 640), (960, 790), (860, 800), (780, 740)], .012, "steel", .02, w=JW, pj=JWS); sk([(840, 600), (950, 545), (985, 640), (930, 740), (850, 745)], .045, "dark", .012, .05, w=JW, pj=JWS)
sk([(1035, 505), (1240, 512), (1275, 600), (1255, 700), (1060, 770), (1045, 640)], .008, "dark", .015, w=JW, pj=JWS)
sk([(1080, 560), (1200, 560), (1215, 640), (1100, 690)], .035, "steel", .01, .05, w=JW, pj=JWS)
sk([(1262, 508), (1420, 522), (1530, 536), (1545, 640), (1290, 692), (1295, 600)], .012, "steel", .02, w=JW, pj=JWS); sk([(1550, 532), (1610, 524), (1690, 505), (1712, 545), (1680, 600), (1562, 635)], .014, "light", .015, w=JW, pj=JWS)
piston(HL(915, 330, .37), HD, HL(1120, 640, .29), JW, .036)
for i, px in enumerate(range(1265, 1700, 48)):       # serrated steel teeth, upper row overhanging
    ln = (.1, .085, .13, .1, .17, .12, .16, .11, .13, .1)[i % 10]; jw = jaw.at(min(px, 1700))[0]; y = min(jw + .012, skull.at(px)[0] * .88); p = HL(px, skull.at(px)[2] - 26, y); claw(p, -UPV * 1 - AX * .1, -AX, ln + .05, .022, .032, HD, "blade", .18)
for i, px in enumerate(range(1290, 1690, 50)): claw(HL(px, lip_at(px) + 34, max(.03, jaw.at(px)[0] * .74)), UPV - AX * .05, -AX, (.09, .12, .1, .14, .1, .13, .1, .09)[i] + .03, .018, .027, JW, "blade", .18)
for px, y in ((1722, .07),): claw(HL(px, 415, y), -UPV, -AX, .14, .02, .028, HD, "blade", .18)
# crest of swept-back fins behind the brow
for px, py, y, l_, c_ in ((900, 130, .3, .24, "steel"), (810, 200, .36, .27, "dark"), (800, 310, .37, .2, "steel")): blade(HL(px, py, y), -AX + Vector((0, .16, 0)), UPV + Vector((0, .35, 0)), [(-.16, -.05), (.0, .1), (l_, .1 + l_ * .22), (l_ * .5, -.03), (.1, -.08)], .026, HD, c_)
# ---- legs ----
TH, SN, FT, TO = ({n + "_L": 1} for n in ("thigh", "shin", "foot", "toes"))
def lring(L, k_): return lambda t, k: ((lambda r, fr: (Vector(r[:3]) + fr[1] * math.cos(2 * math.pi * k) * r[3] * k_ + fr[2] * math.sin(2 * math.pi * k) * (r[4] if k < .5 else r[5]) * k_, Vector(r[:3])))(L.row(t), L.frame(t)))
def seg_(t0, t1, k_, w, L=far, n=8, sg=10): us = []; [us.extend((t0 + (t1 - t0) * (i + q) / n) for q in (0, .35, .5, .85)) for i in range(n)]; ribbed(lring(L, k_), us + [t1], sg, w, "frame", .86)
seg_(.25, 2.75, .74, TH, n=9); seg_(3.05, 4.85, .68, SN, n=9); seg_(5.1, 7.7, .72, FT, n=8)
def th_(pts, h=.0, col="steel", ridge=.03, th=.12, w=TH): return poly(THI, pts, h, th, .018, w, col, None, ridge)
th_([(-.5, 3.12), (-.2, 3.36), (.3, 3.42), (.68, 3.2), (.86, 2.84), (.62, 2.62), (.1, 2.56), (-.42, 2.7), (-.6, 2.9)], .045, "steel", .05, .16)       # haunch shield
th_([(.3, 3.3), (.6, 3.14), (.74, 2.86), (.56, 2.76), (.4, 2.9)], .1, "dark", .015, .07); th_([(-.42, 3.05), (-.14, 3.22), (-.1, 3.0), (-.22, 2.82), (-.44, 2.84)], .1, "black", .015, .07)
th_([(.42, 2.6), (.84, 2.72), (.88, 2.34), (.72, 1.98), (.46, 1.86), (.36, 2.2)], .015, "light", .03); th_([(.5, 2.5), (.72, 2.52), (.7, 2.2), (.56, 2.08), (.46, 2.28)], .06, "black", .01, .06)
th_([(-.02, 2.54), (.36, 2.54), (.3, 2.16), (.38, 1.88), (.16, 1.92), (-.06, 2.2)], -.03, "dark", .02); th_([(-.56, 2.68), (-.08, 2.52), (-.12, 2.16), (.02, 1.96), (-.28, 2.02), (-.5, 2.3)], .01, "steel", .03)
for z in range(3): th_([(-.46 + .05 * z, 2.5 - .13 * z), (-.18, 2.42 - .13 * z), (-.18, 2.36 - .13 * z), (-.44 + .05 * z, 2.44 - .13 * z)], .06, "copper" if z == 1 else "black", 0, .05)
p = THI(.07, 2.82)[0]; disc((.07, p.y + .075, 2.82), (0, 1, 0), .27, .085, TH, seg=14, glow_=True)
def lg(pts, w, h=.0, col="steel", ridge=.02, th=.09, pj=LEG, bev=.014): return poly(pj, pts, h, th, bev, w, col, None, ridge)
lg([(.9, 58), (.8, 90), (.9, 125), (1.8, 128), (2.45, 90), (1.8, 55)], TH, .0, "dark", .03); lg([(.9, 235), (.9, 300), (1.8, 305), (2.3, 270), (1.8, 238)], TH, .0, "dark", .03); lg([(1.0, 145), (1.0, 210), (1.9, 212), (2.4, 180), (1.9, 148)], TH, -.02, "steel", .02)
lg([(2.55, 90), (2.85, 45), (3.25, 40), (3.6, 90), (3.25, 140), (2.85, 135)], SN, .05, "light", .06, .14)               # knee cap
lg([(3.5, 50), (3.42, 90), (3.5, 130), (4.3, 128), (4.95, 90), (4.3, 52)], SN, .015, "steel", .04); lg([(3.65, 72), (3.65, 108), (4.2, 106), (4.6, 90), (4.2, 74)], SN, .06, "black", .015, .05)
lg([(3.3, -30), (3.35, 32), (4.2, 40), (4.8, 10), (4.4, -28)], SN, .01, "dark", .02); lg([(3.5, -15), (3.5, 22), (4.0, 24), (4.35, 5), (4.0, -14)], SN, .045, "steel", .01, .05); lg([(3.35, 150), (3.3, 210), (4.4, 208), (4.8, 170), (4.2, 142)], SN, .01, "steel", .02)
lg([(3.15, 235), (3.15, 305), (3.9, 310), (4.35, 270), (3.9, 230)], SN, .02, "light", .04)
c = Vector(far.row(3.0)[:3]); disc((c.x + .02, .62 + .30, c.z + .02), (0, 1, 0), .2, .06, SN, glow_=True); disc((c.x + .02, .62 - .28, c.z + .02), (0, -1, 0), .18, .05, SN); lathe((c.x + .02, .62, c.z + .02), (0, 1, 0), [(.2, -.27), (.2, .27)], SN, "black", 12)
c = Vector((-.27, .605, 1.1)); disc(c + Vector((0, .2, 0)), (0, 1, 0), .16, .05, FT); disc(c - Vector((0, .2, 0)), (0, -1, 0), .16, .05, FT); lathe(c, (0, 1, 0), [(.17, -.19), (.17, .19)], FT, "black", 12)
Lp = lambda t, a, k=0: (lambda pn: pn[0] + pn[1] * k)(LEG(t, a))
for s in (-1, 1):      # hydraulics behind the knee and ankle
    y_ = Vector((0, .1 * s, 0)); piston(Lp(2.0, 270, .0) + y_, TH, Lp(3.7, 270, .05) + y_, SN, .05); piston(Lp(3.95, 270, .0) + y_ * .8, SN, Lp(5.75, 270, -.03) + y_ * .8, FT, .042)
piston(Lp(4.35, 90, .05), SN, Lp(6.0, 90, .05), FT, .036)
blade(Lp(5.0, 270, .02), (-.8, 0, .6), (.6, 0, .8), [(-.3, -.1), (-.26, .1), (.02, .12), (.26, .13), (.06, -.07)], .035, FT, "blade")
lg([(5.45, 40), (5.3, 90), (5.45, 140), (6.4, 145), (7.1, 90), (6.4, 35)], FT, .015, "steel", .035); lg([(5.7, 70), (5.7, 110), (6.2, 108), (6.6, 90), (6.2, 72)], FT, .055, "black", .012, .05)
lg([(5.4, -35), (5.4, 28), (6.4, 26), (6.9, -5), (6.4, -38)], FT, .005, "dark"); lg([(5.4, 152), (5.4, 215), (6.4, 218), (6.9, 185), (6.4, 154)], FT, .005, "dark"); lg([(5.9, 235), (5.9, 305), (6.8, 300), (7.2, 270), (6.8, 240)], FT, .005, "steel")
c = Vector((.08, .6, .17)); lathe(c + Vector((-.02, 0, 0)), (0, 0, 1), [(0, -.155), (.2, -.155), (.24, -.1), (.24, .03), (.17, .12), (0, .13)], TO, seg=12, cols=["rubber", "dark", "dark", "steel", "steel"])
def slab(a, b, w0, w1, h0, h1, w, col, zb=.015):       # wedge-topped toe segment standing on the ground
    d = Vector((b.x - a.x, b.y - a.y, 0)).normalized(); s_ = Vector((-d.y, d.x, 0)); vs = []; fs = []
    for q, wd, ht in ((a, w0, h0), (b, w1, h1)):
        for sx, z in ((-1, zb), (-1.08, zb + ht * .45), (-.5, zb + ht), (.5, zb + ht), (1.08, zb + ht * .45), (1, zb)): vs.append(Vector((q.x, q.y, 0)) + s_ * wd * sx + Vector((0, 0, z)))
    m = sum(vs, Vector()) / 12
    for k in range(6): j = (k + 1) % 6; q = (k, j, 6 + j, 6 + k); fs.append((q, 1 if k in (1, 3) else 0, sum((vs[z] for z in q), Vector()) / 4 - m))
    fs += [((0, 1, 2, 3, 4, 5), 2, -d), ((6, 7, 8, 9, 10, 11), 2, d)]; add(vs, fs, w, col)
for a, ln in ((-28, .44), (0, .56), (28, .44)):
    d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)); s_ = Vector((-d.y, d.x, 0)); P_ = lambda q: c + d * ln * q
    slab(P_(.22), P_(.55), .085, .095, .27, .24, TO, "dark"); slab(P_(.5), P_(.8), .1, .09, .28, .2, TO, "steel"); slab(P_(.76), P_(1.02), .085, .07, .21, .16, TO, "light")
    for q in (.52, .78): k = P_(q); lathe(Vector((k.x, k.y, .13)), s_, [(0, -.12), (.055, -.12), (.055, .12), (0, .12)], TO, "chrome", 8)
    e = P_(1.0); claw(Vector((e.x, e.y, .12)), d, (0, 0, -1), .32, .05, .07, TO, "blade", .34)
claw(c + Vector((-.2, -.08, .1)), (-1, .1, -.1), (0, 0, -1), .24, .035, .05, TO, "blade", .4)
# ---- arms ----
AR, FA, HN = ({n + "_L": 1} for n in ("arm", "forearm", "hand")); seg_(.2, 1.9, .74, AR, ARML, 6, 8); seg_(2.05, 3.8, .74, FA, ARML, 6, 8)
al = lambda pts, w, h=0., col="steel", r_=.015: lg(pts, w, h, col, r_, .06, ARML_, .009)
p = Vector((2.17, .72, 2.6)); disc(p + Vector((0, .06, 0)), (.1, 1, .1), .2, .07, AR, glow_=True)
poly(BODY, [(1.78, 18), (2.0, 34), (2.42, 30), (2.58, 8), (2.42, -8), (2.2, 4), (1.95, -4)], .07, .13, .016, {"chest": 1}, "light", None, .04)       # pauldron
al([(.55, -60), (.5, 0), (.55, 60), (1.3, 62), (1.75, 0), (1.3, -62)], AR, .02, "steel", .03); al([(.6, 75), (.6, 130), (1.5, 130), (1.5, 75)], AR, .005, "dark"); al([(2.2, -65), (2.1, 0), (2.2, 65), (3.2, 60), (3.7, 0), (3.2, -60)], FA, .02, "light", .03); al([(2.3, 80), (2.3, 190), (3.3, 180), (3.3, 85)], FA, .005, "dark")
e = Vector((2.4, .73, 2.05)); disc(e + Vector((0, .09, 0)), (0, 1, 0), .1, .035, FA); lathe(e, (0, 1, 0), [(0, -.11), (.095, -.11), (.095, .1)], FA, "black", 10); piston(Vector((2.14, .8, 2.42)), AR, Vector((2.52, .78, 1.86)), FA, .026)
h_ = Vector((2.65, .7, 1.7)); lathe(h_, (.12, 0, -1), [(.052, -.2), (.052, .0)], HN, "black", 8); lathe(h_, (.1, 0, -1), [(0, -.05), (.085, -.05), (.095, .02), (.07, .09), (0, .09)], HN, seg=8, cols=["dark", "steel", "dark", "dark"])
for k in (-1, 1): b_ = h_ + Vector((.03, k * .05, -.07)); lathe(b_, (.15, k * .1, -1), [(.034, -.02), (.034, .09), (0, .09)], HN, "dark", 6); claw(b_ + Vector((.012, k * .008, -.08)), (.3, k * .12, -1), (-1, 0, -.1), .24, .024, .036, HN, "blade", .4)
# ---------- mirror ----------
MV, MF = len(V), len(F); sw = lambda n: n[:-1] + "R" if n.endswith("_L") else n
for i in range(M0V, MV): p = V[i]; V.append(Vector((p.x, -p.y, p.z))); VW.append({sw(n): x for n, x in VW[i].items()}); a, b, c_ = VL[i]; VL.append((a, b, c_))
for i in range(M0F, MF): F.append(tuple(j - M0V + MV for j in F[i][::-1])); FC.append(FC[i]); FE.append(FE[i]); FK.append(FK[i])
me = bpy.data.meshes.new("TRexMech_Body"); me.from_pydata([p[:] for p in V], [], F); me.update(); ob = bpy.data.objects.new("TRexMech_Body", me); S.collection.objects.link(ob)
assert len(me.polygons) == len(F)
at = me.attributes.new("loc", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", np.array(VL, float).ravel())
at = me.attributes.new("base", "FLOAT_COLOR", "CORNER"); at.data.foreach_set("color", np.array([lin(PAL[c]) for c, f in zip(FC, F) for _ in f], np.float32).ravel())
at = me.attributes.new("rim", "FLOAT", "FACE"); at.data.foreach_set("value", np.array(FE, np.float32));
soft = {c: v for c, v in (("rubber", 0), ("frame", .35), ("black", .6), ("blade", .7), ("chrome", .5))}; at = me.attributes.new("wear", "FLOAT", "FACE"); at.data.foreach_set("value", np.array([soft.get(c, 1) for c in FC], np.float32))
MET, GLW, HOT = glow("M_Hide", "#808080"), glow("M_Eye", PAL["glow"]), glow("M_Hot", PAL["hot"])
for m in (MET, GLW, HOT): me.materials.append(m)
me.polygons.foreach_set("material_index", [1 if c == "glow" else 2 if c == "hot" else 0 for c in FC])
names = sorted({n for w in VW for n in w}); grp = {n: ob.vertex_groups.new(name=n) for n in names}; bk = {}
for i, w in enumerate(VW):
    assert abs(sum(w.values()) - 1) < 1e-6
    for n, x in w.items(): bk.setdefault((n, round(x, 4)), []).append(i)
for (n, x), ids in bk.items(): grp[n].add(ids, x, "REPLACE")
co = np.array([p[:] for p in V]); print("STEP tris %d verts %d | min %s max %s" % (sum(len(f) - 2 for f in F), len(V), co.min(0).round(2), co.max(0).round(2)))
# ---------- UV + bakes ----------
bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.context.tool_settings.use_uv_select_sync = True
sel = np.zeros(len(F), bool); sel[:MF] = True; flat_ = np.zeros(len(F), bool)
for f0, f1, *_q in CHART: flat_[f0:f1] = True
def pick(m): me.vertices.foreach_set("select", np.zeros(len(V), bool)); me.edges.foreach_set("select", np.zeros(len(me.edges), bool)); me.polygons.foreach_set("select", m); bpy.ops.object.mode_set(mode="EDIT")
me.uv_layers.new(name="UVMap"); pick(sel & ~flat_); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.001); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
uvl = me.uv_layers.active.data; q_ = np.empty(len(uvl) * 2); uvl.foreach_get("uv", q_); q_ = q_.reshape(-1, 2); LS = np.array([p.loop_start for p in me.polygons]); LT = np.array([p.loop_total for p in me.polygons]); li = np.array([l.vertex_index for l in me.loops]); ar = np.array([p.area for p in me.polygons])
def uarea(i): z = q_[LS[i]:LS[i] + LT[i]]; return abs(np.dot(z[:, 0], np.roll(z[:, 1], -1)) - np.dot(z[:, 1], np.roll(z[:, 0], -1))) / 2
ids = [i for i in np.nonzero(sel & ~flat_)[0] if ar[i] > 1e-4]; s_ = math.sqrt(sum(uarea(i) for i in ids) / ar[ids].sum()); pr = np.ones(len(F))
for i in range(MF):      # texture detail where the eye goes: face first, hidden frame last
    w = VW[F[i][0]]; pr[i] = (2.0 if max(w.get("head", 0), w.get("jaw", 0)) > .9 else 1.0) * (.45 if FC[i] in ("frame", "rubber") else 1)
for f0, f1, v0, ch in CHART:
    for i in range(f0, f1): r_ = slice(LS[i], LS[i] + LT[i]); q_[r_] = ch[li[r_] - v0] * s_
for i in range(MF): q_[LS[i]:LS[i] + LT[i]] *= pr[i]
uvl.foreach_set("uv", q_.ravel()); pick(sel); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0007, shape_method="CONVEX"); bpy.ops.object.mode_set(mode="OBJECT")
uvl = me.uv_layers.active.data; uvl.foreach_get("uv", (z_ := np.empty(len(uvl) * 2))); q_ = z_.reshape(-1, 2)
for k in range(MF - M0F): a_, b_ = M0F + k, MF + k; q_[LS[b_]:LS[b_] + LT[b_]] = q_[LS[a_]:LS[a_] + LT[a_]][::-1]      # right side shares the left side's texture
uvl.foreach_set("uv", q_.ravel()); print("STEP uv used %.3f range %s %s, plates %.0f px/m" % (sum(uarea(i) for i in range(MF)), q_.min(0).round(3), q_.max(0).round(3), 4096 * math.sqrt(np.median([uarea(i) / ar[i] for i in range(MF) if flat_[i] and ar[i] > 1e-3])))); tick("uv")
_sep = G.__init__
def _init(s, name):      # bake patterns mirror left to right
    _sep(s, name); q = s.sep(s.pos); c = s.n.new("ShaderNodeCombineXYZ"); s.l.new(q[0], c.inputs[0]); s.l.new(s.op("ABSOLUTE", q[1]), c.inputs[1]); s.l.new(q[2], c.inputs[2]); s.pos = c.outputs[0]
G.__init__ = _init
def pat(g):
    def attr(n): q = g.n.new("ShaderNodeAttribute"); q.attribute_name = n; return q
    L_ = g.sep(attr("loc").outputs["Vector"]); a, b, sd = L_[0], L_[1], L_[2]; rim, wear = attr("rim").outputs["Fac"], attr("wear").outputs["Fac"]; top = g.op("LESS_THAN", rim, .5); cham = g.op("MULTIPLY", g.op("GREATER_THAN", rim, .5), g.op("LESS_THAN", rim, 1.5))
    fr = lambda k: g.op("FRACT", g.op("MULTIPLY", sd, k)); ln = lambda v, o, t: g.op("LESS_THAN", g.op("ABSOLUTE", g.op("SUBTRACT", v, o)), t); s1, s2 = g.op("MULTIPLY", g.op("SUBTRACT", fr(7.3), .5), .22), g.op("MULTIPLY", g.op("SUBTRACT", fr(17.9), .5), .2)
    big = g.op("GREATER_THAN", wear, .9)
    seam = g.op("MAXIMUM", g.op("MULTIPLY", ln(a, s1, .0045), g.op("GREATER_THAN", b, s2)), ln(b, s2, .0045)); seam = g.op("MAXIMUM", seam, g.op("MULTIPLY", ln(g.op("ADD", a, b), g.op("ADD", s1, .16), .005), g.op("GREATER_THAN", fr(31), .5)))
    dot = g.op("LESS_THAN", g.op("SQRT", g.op("ADD", g.op("POWER", g.op("SUBTRACT", g.op("PINGPONG", g.op("ADD", a, 5), .16), .08), 2), g.op("POWER", g.op("ABSOLUTE", g.op("SUBTRACT", g.op("ABSOLUTE", g.op("SUBTRACT", b, s2)), .045)), 2))), .009)
    seam = g.op("MULTIPLY", g.op("MULTIPLY", seam, top), big); dot = g.op("MULTIPLY", g.op("MULTIPLY", g.op("MULTIPLY", dot, top), big), g.op("GREATER_THAN", fr(53), .62))
    return attr("base").outputs["Color"], cham, top, wear, seam, dot, a, b, sd
def out(g, sock, kind="emit"):
    if kind == "emit": e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    else: b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .03; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
def m_colour():
    g = G("Bake_colour"); base, cham, top, wear, seam, dot, a, b, sd = pat(g)
    c = g.mix(1.0, base, g.mix(g.op("FRACT", g.op("MULTIPLY", sd, 91)), (.74, .74, .76, 1), (1.2, 1.18, 1.14, 1)), "MULTIPLY")          # each plate its own shade
    grime = g.op("GREATER_THAN", g.noise(1.0, g.scl(g.pos, (3.2, 3.2, .8)), 5), .6); c = g.mix(g.op("MULTIPLY", g.op("MULTIPLY", grime, wear), .3), c, lin("#4d4a4c"))
    q = g.n.new("ShaderNodeCombineXYZ"); g.l.new(g.op("MULTIPLY", a, 5), q.inputs[0]); g.l.new(g.op("MULTIPLY", b, 42), q.inputs[1]); g.l.new(g.op("MULTIPLY", sd, 40), q.inputs[2])
    c = g.mix(g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", g.noise(1.0, q.outputs[0], 3), .66), wear), .55), c, lin("#d2d3d0"))           # brushed scratches
    rst = g.op("MULTIPLY", g.op("GREATER_THAN", g.op("ADD", g.noise(5.5, None, 5), g.op("MULTIPLY", g.noise(.9), .35)), .86), wear); c = g.mix(g.op("MULTIPLY", rst, .7), c, lin("#8a5534"))
    ed = g.op("MULTIPLY", cham, g.op("GREATER_THAN", g.noise(9, None, 3), .4)); c = g.mix(g.op("MULTIPLY", ed, g.op("MULTIPLY", g.op("ADD", wear, .15), .8)), c, lin("#dcdedb")); return out(g, c)
def m_ink():
    g = G("Bake_ink"); _, cham, top, wear, seam, dot, *_r = pat(g); return out(g, g.op("MAXIMUM", seam, dot))
def m_norm():
    g = G("Bake_normal"); _, cham, top, wear, seam, dot, *_r = pat(g); return out(g, g.op("SUBTRACT", g.op("MULTIPLY", g.noise(2, None, 2), .02), g.op("MULTIPLY", g.op("MAXIMUM", seam, dot), .35)), "bump")
def m_ao():
    g = G("Bake_ao"); q = g.n.new("ShaderNodeAmbientOcclusion"); q.samples = 24; q.inputs["Distance"].default_value = .3; return out(g, q.outputs["AO"])
S.render.engine = "CYCLES"; S.cycles.samples = 1; S.cycles.device = "CPU"; S.render.bake.margin = 6; S.view_settings.view_transform = "Standard"; S.render.threads_mode = "FIXED"; S.render.threads = 12; os.makedirs(OUT, exist_ok=True); IM = {}
for nm, mk, ty in (("colour", m_colour, "EMIT"), ("ink", m_ink, "EMIT"), ("normal", m_norm, "NORMAL"), ("ao", m_ao, "EMIT")):
    m = mk(); im = bpy.data.images.new("mech_" + nm, SIZE, SIZE, float_buffer=False); im.colorspace_settings.name = "sRGB" if nm == "colour" else "Non-Color"; keep = [me.materials[i] for i in range(3)]
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t
    for i in range(3): me.materials[i] = m
    bpy.ops.object.bake(type=ty); IM[nm] = im
    for i in range(3): me.materials[i] = keep[i]
    tick("baked " + nm)
px_ = lambda im: (lambda a: (im.pixels.foreach_get(a), a.reshape(-1, 4))[1])(np.empty(SIZE * SIZE * 4, np.float32))
A_, O_ = px_(IM["colour"]), px_(IM["ao"])[:, :1]; k_ = np.clip((O_ - .12) / .6, 0, 1); k_ = np.where(k_ < .25, .3, np.where(k_ < .5, .68, 1.0)) * .6 + k_ * .4       # drawn, stepped shadow between plates
A_[:, :3] = A_[:, :3] * k_ + np.array([[.05, .045, .07]]) * (1 - k_) * .25; IM["colour"].pixels.foreach_set(A_.ravel())
for nm in ("colour", "ink", "normal"): im = IM[nm]; im.filepath_raw = os.path.join(OUT, "mech_%s.png" % nm); im.file_format = "PNG"; im.save()
bpy.ops.wm.save_as_mainfile(filepath=BLEND); tick("DONE")
