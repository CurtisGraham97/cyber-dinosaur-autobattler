"""Builds the Triceratops from spec_trike.py: mesh, openable mouth, UVs, baked textures.
blender --background --factory-startup --python build_trike.py -- <texture dir> <out.blend> <texture size> <id>"""
import os, sys, time
_dir = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _dir)
exec(open(os.path.join(_dir, "dino_toolkit.py"), encoding="utf-8-sig").read())
import bmesh
from importlib import import_module
_spec = import_module("spec_" + VIEW); globals().update({k: v for k, v in vars(_spec).items() if k.isupper()}); frill_r = _spec.frill_r
MASTER = _spec.G; T0 = time.time(); SIZE = SCALE
class _G: pass
exec("class NG" + open(os.path.join(_dir, "dino_toolkit.py"), encoding="utf-8-sig").read().split("class G")[1])      # node helper under a name the spec's G cannot shadow
def tick(m): print("STEP %5.1fs %s" % (time.time() - T0, m), flush=True)
flat = {k: glow("M_" + k, "#808080") for k in ("Hide", "Claw", "Eye", "Black", "Lid", "Mouth", "Tongue", "Tooth", "Horn")}; H = flat["Hide"]
lerp = lambda t, tab, k=1: float(np.interp(t, [r[0] for r in tab], [r[k] for r in tab]))
def ball(p, sc, rot=None, mat=None, sub=3, name="Ball"):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=p); o = bpy.context.object; o.scale = sc if hasattr(sc, "__len__") else (sc,) * 3; o.name = name
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(mat or H); o.data.shade_smooth(); return o
class VLoft(Loft):
    def __init__(s, rows): super().__init__([(r[0], 0, (r[1] + r[2]) / 2, r[3], (r[1] - r[2]) / 2, (r[1] - r[2]) / 2, r[4] if len(r) > 4 else 2.05) for r in rows])
    def frame(s, t): return Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
def hook(pts, r, name, seg=8, n=10):
    L = Loft([(*p, 1, 1, 1, 2) for p in pts]); v = []; f = []
    for i in range(n): t = i / n * (len(pts) - 1); c = Vector(L.row(t)[:3]); d, y, u = L.frame(t); rr = r * (1 - (i / n) ** 1.5) ** .8; v += [c + y * rr * .72 * math.cos(2 * math.pi * k / seg) + u * rr * math.sin(2 * math.pi * k / seg) for k in range(seg)]
    v.append(Vector(pts[-1]))
    for i in range(n - 1): f += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
    o = mesh(name, v, f + [((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, n * seg) for k in range(seg)] + [tuple(range(seg))], flat["Claw"], True); recalc(o); return o
skull = VLoft(SKULL); parts = [L.solid("s", H, 7, 32) for L in [VLoft(BODY), Loft([(x, 0, z, w, r, r, 2.05) for x, z, w, r in NECK]), skull, VLoft(JAW)] + [Loft([(x, sd * y, z, w, f, b, 2.05) for x, y, z, w, f, b in LEG]) for sd in (-1, 1)] + [Loft([(x, sd * y, z, w, f, b, 2.05) for x, y, z, w, f, b in ARM]) for sd in (-1, 1)]]
def mus(p, sc, rot=None): parts.append(ball(p, sc, rot))
for sd in (-1, 1):
    for (x, y, z), sc, rot in MUSCLES: mus((x, sd * y, z), sc, (0, rot, 0))
    for (x, y, z), sc in CHEEK: mus((x, sd * y, z), sc)
    for (bx, by, bz), toes in ((LEGJ[3], HFEET), (ARMJ[3], FFEET)):      # blunt toes, each with a small hoof
        for a, ln in toes:
            d = Vector((math.cos(math.radians(a)), sd * math.sin(math.radians(a)), 0)); c = Vector((bx, sd * by, TOE_R))
            for q in (.35, .7, .95): mus(c + d * ln * q, (TOE_R * 1.15, TOE_R, TOE_R * (1.12 - .22 * q)))
            o = ball(c + d * (ln + TOE_R * .55) + Vector((0, 0, -TOE_R * .22)), (TOE_R * .72, TOE_R * .8, TOE_R * .74), (0, 0, sd * a), flat["Claw"], 2, "Hoof")
    h = hook([(x, sd * y, z) for x, y, z in HORNS[0]], HORN_R[0], "Horn", 14, 16); h.data.materials[0] = flat["Horn"]
    h = hook([(x, sd * y, z) for x, y, z in JUGAL], .075, "Horn", 10, 7); h.data.materials[0] = flat["Horn"]
h = hook(HORNS[1], HORN_R[1], "Horn", 14, 12); h.data.materials[0] = flat["Horn"]
# frill: a thick curved shield, scalloped round the rim, with a bony point on every scallop
FC, FU, FN = Vector(FC), Vector(FU), Vector(FN); AMAX = math.radians(128); NA, NR = 120, 22
def frill(a, s, off=0): r = frill_r(a) * s * (1 + .022 * s * math.cos(a * 19.1)); y = math.sin(a) * r; return FC + FU * math.cos(a) * r + Vector((0, y, 0)) + FN * (off - FBEND * y * y + .1 * max(0, s - .75) ** 2)
v = []; f = []; R_ = NR + 1
for face in (1, -1):
    for i in range(NA + 1):
        for j in range(NR + 1): s_ = .12 + .88 * j / NR; th = (.05 + .035 * (1 - s_) + .02 * max(0, s_ - .8) * 5) * min(1, (1.0001 - s_) * 14 + .35); v.append(frill(-AMAX + 2 * AMAX * i / NA, s_, face * th))
O_ = (NA + 1) * R_
for i in range(NA):
    for j in range(NR): a = i * R_ + j; f += [(a, a + 1, a + R_ + 1, a + R_), (O_ + a, O_ + a + R_, O_ + a + R_ + 1, O_ + a + 1)]
    a = i * R_; f += [(a, a + R_, O_ + a + R_, O_ + a), (a + NR, O_ + a + NR, O_ + a + R_ + NR, a + R_ + NR)]
for j in range(NR): a = NA * R_ + j; f += [(j, O_ + j, O_ + j + 1, j + 1), (a, a + 1, O_ + a + 1, O_ + a)]
o = mesh("Frill", v, f, H, True); recalc(o); parts.append(o)
for k in range(-6, 7):
    a = k * 2 * math.pi / 19.1; p = frill(a, .97); d = (frill(a, 1) - frill(a, .9)).normalized(); o = cone(p, p + d * .15, .085, flat["Horn"], 8, None, "FrillPoint"); o.data.shade_smooth()
bpy.context.view_layer.update(); bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); sk = bpy.context.object; sk.name = NAME + "_Body"; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def mod(kind, **k):
    m = sk.modifiers.new("m", kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.ops.object.modifier_apply(modifier=m.name)
mod("REMESH", mode="VOXEL", voxel_size=VOX); mod("SMOOTH", factor=.5, iterations=5); tick("remeshed %d faces" % len(sk.data.polygons))
hw = lambda x: lerp(x, [(r[0], r[3]) for r in SKULL]); lip = lambda x: lerp(x, LIP); dents = []
for sd in (-1, 1):
    dents += [(Vector((EYE[0], sd * hw(EYE[0]), EYE[1])), EYE_R * 1.5, EYE_R * .65), (Vector((NOSTRIL[0], sd * hw(NOSTRIL[0]), NOSTRIL[1])), .014 * FEAT, .012 * FEAT), (Vector(((EYE[0] + NOSTRIL[0]) / 2, sd * hw((EYE[0] + NOSTRIL[0]) / 2), (EYE[1] + NOSTRIL[1]) / 2 - .03)), .12, .02)]
    dents += [(Vector((x, sd * .92 * hw(x), lip(x))), .012 * FEAT, .006 * FEAT) for x in np.linspace(CORNER - .02, SNOUT, 60)]
me = sk.data; N = len(me.vertices); co = np.empty(N * 3); no = np.empty(N * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co = co.reshape(-1, 3); no = no.reshape(-1, 3); push = np.zeros(N)
for q, r, dp in dents: push -= dp * np.exp(-((co - np.array(tuple(q))) ** 2).sum(1) / (r * r))
co += no * push[:, None]; me.vertices.foreach_set("co", co.ravel()); me.update(); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
def thin(test, budget):
    Q = sk.data.polygons; sel = [bool(test(p.center)) for p in Q]; tri = sum(len(p.vertices) - 2 for p, q in zip(Q, sel) if q); Q.foreach_set("select", sel); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
fine = lambda c: c.x > 2.98 or c.z < .42 or (c.z > 2.3 and c.x > 2.42 and (c - FC).dot(FN) > -.45)
thin(lambda c: not fine(c), BUDGET[0]); thin(fine, BUDGET[1]); mod("SMOOTH", factor=.3, iterations=1); sk.data.materials.clear(); sk.data.materials.append(H); sk.data.materials.append(flat["Mouth"]); sk.data.shade_smooth()
un = sk.copy(); un.data = sk.data.copy(); un.name = "Uncut"; S.collection.objects.link(un)
# ---- mouth ----
_sx = np.arange(CORNER - .02, SNOUT + .015, .005)
def _hit(x): h, q, _, _ = sk.ray_cast(Vector((x, -2, lip(x))), Vector((0, 1, 0))); return -q.y if h else .015
_sy = np.array([_hit(x) for x in _sx]); surf = lambda x: float(_sy[np.abs(_sx - np.clip(x, _sx[0], SNOUT)) <= .011].min()); HOLLOW = .034 * (hw(CORNER) / .11); LEN = SNOUT - CORNER
def slit(x, y, up): jw = max(.006, surf(x) * .84 - .005); q = max(0, 1 - (y / jw) ** 2) ** .6 * min(1, max(0, (x - CORNER) / (LEN * .2))) * min(1, max(0, (SNOUT - .03 - x) / (LEN * .12))); return Vector((x, y, lip(x) + (.0006 + HOLLOW * .55 * q) * (1 if up else -1)))
NX, NY = 60, 20; vs = []; fc = []; R_ = NY + 1; O_ = (NX + 1) * R_
for up in (True, False):
    for i in range(NX + 1):
        x = CORNER + (SNOUT + .08 - CORNER) * i / NX
        for j in range(NY + 1): e = 2 * j / NY - 1; vs.append(slit(x, ((hw(x) + .06) if abs(e) == 1 else surf(x) / .9) * e, up))
for i in range(NX):
    for j in range(NY): a = i * R_ + j; fc += [(a, a + R_, a + R_ + 1, a + 1), (O_ + a, O_ + a + 1, O_ + a + R_ + 1, O_ + a + R_)]
    a = i * R_; e = a + NY; fc += [(a, O_ + a, O_ + a + R_, a + R_), (e, e + R_, O_ + e + R_, O_ + e)]
for j in range(NY): e = NX * R_ + j; fc += [(j, j + 1, O_ + j + 1, O_ + j), (e, O_ + e, O_ + e + 1, e + 1)]
cut = mesh("Cut", [tuple(v) for v in vs], fc, flat["Mouth"]); recalc(cut); bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk
m = sk.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = cut; m.solver = "EXACT"; m.material_mode = "TRANSFER"; bpy.ops.object.modifier_apply(modifier="cut"); bpy.data.objects.remove(cut)
bm = bmesh.new(); bm.from_mesh(sk.data); left = set(bm.verts); isl = []
while left:
    st = [left.pop()]; c = [st[0]]
    while st:
        for e in st.pop().link_edges:
            for v in e.verts:
                if v in left: left.remove(v); st.append(v); c.append(v)
    isl.append(c)
isl.sort(key=len, reverse=True); print("STEP islands", [len(c) for c in isl[:6]])
for c in isl[1:]: bmesh.ops.delete(bm, geom=c, context="VERTS")
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); print("STEP open edges %d, mouth faces %d" % (sum(not e.is_manifold for e in bm.edges), sum(f.material_index == 1 for f in bm.faces)))
for e in bm.edges:
    if len({f.material_index for f in e.link_faces}) > 1: e.smooth = False
bm.to_mesh(sk.data); bm.free(); sk.data.shade_smooth()
nt, tl, tr = TEETH
for sd in (-1, 1):
    for k, x in enumerate(np.linspace(CORNER + LEN * .3, SNOUT - .015, nt)):
        y = max(.004, surf(x) * .84 - tr * .9); ln = tl * (1 + .22 * math.sin(k * 2.1)); p = Vector((x, sd * y, lip(x) + HOLLOW * .5)); cone(p, p + Vector((-ln * .25, 0, -ln)), tr, flat["Tooth"], 6, None, "UpTooth")
        x += LEN * .02; p = Vector((x, sd * max(.003, y - .003), lip(x) - HOLLOW * .5)); cone(p, p + Vector((-ln * .2, 0, ln * .8)), tr * .85, flat["Tooth"], 6, None, "LowTooth")
Loft([(x, 0, lip(x) - HOLLOW * .5 + th, min(w * hw(CORNER), surf(x) * .6), th, th, 2) for x, w, th in ((CORNER + LEN * f, w, t_ * HOLLOW) for f, w, t_ in ((.18, .4, .22), (.3, .5, .34), (.5, .42, .34), (.68, .33, .3), (.82, .2, .22), (.87, .05, .1)))]).solid("Tongue", flat["Tongue"], 4, 12).data.shade_smooth()
low = min(v.co.z for v in sk.data.vertices); print("STEP ground offset %.4f" % low)
for sd in (-1, 1):
    hit, p, _, _ = sk.ray_cast(Vector((EYE[0], sd * 1, EYE[1])), Vector((0, -sd, 0))); look = Vector((.38, sd, .06)).normalized(); r = EYE_R; q = p - Vector((0, sd * r * .42, 0))
    ball(q, r * 1.1, None, flat["Black"], 3, "EyeRim"); ball(q + look * r * .18, r, None, flat["Eye"], 3, "Eyeball"); ball(q + look * r, (r * .4, r * .2, r * .46), (0, 0, -sd * math.degrees(math.atan(.38))), flat["Black"], 2, "Pupil")
    l = ball(q, r * 1.2, None, flat["Lid"], 3, "Eyelid"); bm = bmesh.new(); bm.from_mesh(l.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, .42), plane_no=Vector((.25, 0, 1)).normalized(), clear_inner=True); bm.to_mesh(l.data); bm.free()
bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk
# arms, crests and mouth lining are unwrapped on their own: in one go the unwrap folds them over the body and both share the same texels
def onfrill(c): r = c - FC; a, y = r.dot(FU), c.y; return abs(r.dot(FN) + FBEND * y * y) < .17 and math.hypot(a, y) > .5 and math.hypot(a, y) < 1.7 and c.x < 3.62
def part(p):
    c = p.center
    if p.material_index == 1: return 1
    if onfrill(c): return 2 if p.normal.dot(FN) > 0 else 3
    if c.z < 1.0 and abs(c.y) > .3 and c.x < 2.9: return 4 if c.x > 1.2 else 5
    return 0
_Q = sk.data.polygons; _part = [part(p) for p in _Q]
for grp in sorted(set(_part)):
    _Q.foreach_set("select", [a == grp for a in _part]); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(angle_limit=math.radians(getattr(_spec, "UV_ANGLE", 66)), island_margin=.002); bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=.0015); bpy.ops.object.mode_set(mode="OBJECT"); print("STEP parts", {g: _part.count(g) for g in set(_part)}); tick("body %d tris, unwrapped" % sum(len(p.vertices) - 2 for p in sk.data.polygons))
# ---- paint ----
X0, X1 = CORNER - .12, SNOUT + .03
def pattern(g):
    x, y, z = g.sep(g.pos); r = ramp(g.n, [((a - X0) / (X1 - X0), (b - LIP[0][1] + .8,) * 3 + (1,)) for a, b in [(X0, lip(X0))] + [q for q in LIP if X0 < q[0] < X1]]); r.color_ramp.interpolation = "LINEAR"; g.l.new(g.op("DIVIDE", g.op("SUBTRACT", x, X0), X1 - X0), r.inputs[0]); lipz = g.op("ADD", g.sep(r.outputs[0])[0], LIP[0][1] - .8)
    n = lambda k, amp, v=None, det=2: g.op("MULTIPLY", g.op("SUBTRACT", g.noise(k, v, det), .5), amp); GT = lambda a, b: g.op("GREATER_THAN", a, b); LT = lambda a, b: g.op("LESS_THAN", a, b)
    AND = lambda *a: a[0] if len(a) == 1 else g.op("MULTIPLY", a[0], AND(*a[1:])); D = lambda cx, cz, kx=1, kz=1: g.op("SQRT", g.op("ADD", g.op("POWER", g.op("ABSOLUTE", g.op("MULTIPLY", g.op("SUBTRACT", x, cx), kx)), 2), g.op("POWER", g.op("ABSOLUTE", g.op("MULTIPLY", g.op("SUBTRACT", z, cz), kz)), 2)))
    head = GT(x, SKULL[1][0]); limb = LT(z, g.op("ADD", LEGJ[1][2] * .62, n(6, .1))); fine = g.op("MAXIMUM", head, limb); big = g.cells(CELL[0], g.scl(g.pos, (1, 1, 1.25)), .05); sm = g.cells(CELL[1], None, .03); cell = g.op("ADD", AND(big, g.op("SUBTRACT", 1, fine)), AND(sm, 1.5, fine))
    return dict(x=x, y=y, z=z, lipz=lipz, n=n, GT=GT, LT=LT, AND=AND, D=D, head=head, limb=limb, cell=cell)
def out(g, sock, kind="emit"):
    if kind == "emit": e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    else: b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .03; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
def m_colour():
    g = NG("Bake_colour"); p = pattern(g); x, y, z, n, GT, LT, AND, D = (p[k] for k in ("x", "y", "z", "n", "GT", "LT", "AND", "D")); col = lambda f, c, h: g.mix(f, c, lin(PAL[h])); body_ = g.op("SUBTRACT", 1, p["head"])
    c = g.mix(GT(g.noise(3, None, 3), .54), lin(PAL["base"]), lin(PAL["base2"])); c = col(AND(GT(g.noise(11), .64), .6), c, "fleck"); c = col(GT(g.op("ADD", g.nz, n(3, 1.1)), .6), c, "back")
    st = g.op("ADD", g.noise(1.25, g.scl(g.pos, STRIPE_K), 1), g.op("MULTIPLY", g.nz, .13)); c = col(AND(GT(st, STRIPE_T), body_, GT(z, LEGJ[1][2] * .75)), c, "stripe"); c = col(AND(GT(g.op("ADD", g.nz, n(4, .7)), .97), body_), c, "stripe")
    c = col(p["limb"], c, "leg"); c = col(AND(p["limb"], GT(g.noise(8), .55)), c, "leg2")
    mid = AND(LT(g.op("ABSOLUTE", y), g.op("ADD", BODY[8][3] * .58, n(6, .05))), GT(z, .8)); under = AND(LT(g.op("ADD", g.nz, n(4, .5)), -.3), mid); c = col(under, c, "under")
    c = col(AND(under, GT(x, NECK[1][0]), LT(x, CORNER)), c, "throat")
    c = col(AND(p["head"], LT(g.nz, .6), GT(g.op("ADD", x, n(9, .08)), SKULL[1][0] + .04)), c, "face"); c = col(AND(p["head"], LT(g.op("ADD", z, n(12, .02)), g.op("SUBTRACT", p["lipz"], .1))), c, "under")
    e = g.op("ADD", D(EYE[0], EYE[1], .8, 1.05), n(16, EYE_R * .5)); c = col(AND(p["head"], LT(e, EYE_R * 2.5)), c, "back"); c = col(AND(p["head"], LT(e, EYE_R * 1.65)), c, "eyering")
    c = col(AND(p["head"], GT(x, EYE[0]), LT(x, NOSTRIL[0]), LT(g.op("ABSOLUTE", g.op("SUBTRACT", g.op("ADD", z, n(10, .02)), g.op("ADD", EYE[1], g.op("MULTIPLY", g.op("SUBTRACT", x, EYE[0]), (NOSTRIL[1] - EYE[1]) / (NOSTRIL[0] - EYE[0]) * .9)))), .028)), c, "eyering")      # stripe from eye to nostril
    # frill: amber field with dark rays, a russet rim and two teal eyespots; plain dark back
    dot = lambda u: g.op("ADD", g.op("MULTIPLY", g.op("SUBTRACT", x, FC.x), u.x), g.op("MULTIPLY", g.op("SUBTRACT", z, FC.z), u.z)); fa, fd = dot(FU), g.op("ADD", dot(FN), g.op("MULTIPLY", g.op("POWER", g.op("ABSOLUTE", y), 2), FBEND)); fr = g.op("SQRT", g.op("ADD", g.op("POWER", g.op("ABSOLUTE", fa), 2), g.op("POWER", g.op("ABSOLUTE", y), 2)))
    nn = g.sep(g.nrm); front = GT(g.op("ADD", g.op("MULTIPLY", nn[0], FN.x), g.op("MULTIPLY", nn[2], FN.z)), -.1); ang = g.op("ARCTAN2", g.op("ABSOLUTE", y), fa); on = AND(LT(g.op("ABSOLUTE", fd), .17), GT(fr, .5), LT(fr, 1.7), LT(x, 3.62))
    c = col(on, c, "back"); of = AND(on, front); c = col(AND(of, GT(g.op("ADD", fr, n(3, .16)), .62)), c, "frill"); c = col(AND(of, GT(g.op("ADD", fr, n(5, .1)), .62), LT(g.op("PINGPONG", g.op("ADD", ang, n(3, .1)), .1645), g.op("SUBTRACT", .085, g.op("MULTIPLY", fr, .055)))), c, "frill2")
    rim = g.op("ADD", 1.27, g.op("MULTIPLY", g.op("ABSOLUTE", ang), -.17)); c = col(AND(of, GT(g.op("ADD", fr, n(6, .06)), rim)), c, "frill2")
    es = g.op("ADD", g.op("SQRT", g.op("ADD", g.op("POWER", g.op("ABSOLUTE", g.op("SUBTRACT", fa, .82)), 2), g.op("POWER", g.op("ABSOLUTE", g.op("SUBTRACT", g.op("ABSOLUTE", y), .47)), 2))), n(7, .05))
    for r_, h_ in ((.27, "stripe"), (.225, "spot2"), (.185, "spot"), (.085, "eyering")): c = col(AND(of, LT(es, r_)), c, h_)
    c = col(AND(p["head"], GT(g.op("ADD", x, n(6, .08)), 4.56), LT(z, g.op("ADD", 1.62, n(6, .06)))), c, "beak")
    c = g.mix(AND(p["head"], LT(D(NOSTRIL[0], NOSTRIL[1], .6, 1.1), .03)), c, lin("#1a1413")); c = col(AND(GT(x, CORNER), LT(x, SNOUT + .01), LT(g.op("ABSOLUTE", g.op("SUBTRACT", z, p["lipz"])), .016)), c, "lip"); return out(g, c)
def m_ink():
    g = NG("Bake_ink"); p = pattern(g); AND, GT, LT = p["AND"], p["GT"], p["LT"]; a = AND(LT(p["cell"], .0062), GT(g.noise(2.4), .46), .6); ring = AND(p["limb"], LT(g.op("PINGPONG", g.op("ADD", p["z"], g.op("MULTIPLY", g.noise(4), .06)), .055), .0055), GT(p["z"], .06), .7)
    l = AND(GT(p["x"], CORNER), LT(p["x"], SNOUT + .01), LT(g.op("ABSOLUTE", g.op("SUBTRACT", p["z"], p["lipz"])), .009)); fold = AND(LT(g.op("PINGPONG", g.op("ADD", p["x"], p["n"](1.5, .5)), .2), .006), GT(g.noise(3), .5), GT(p["z"], LEGJ[1][2]), g.op("SUBTRACT", 1, p["head"]), .6); return out(g, g.op("MAXIMUM", g.op("MAXIMUM", a, ring), g.op("MAXIMUM", l, fold)))
def m_norm(): g = NG("Bake_normal"); p = pattern(g); return out(g, g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["cell"], 14), 1), .5), "bump")
S.render.engine = "CYCLES"; S.cycles.samples = 1; S.cycles.device = "CPU"; S.render.bake.margin = 8; S.view_settings.view_transform = "Standard"; os.makedirs(OUT, exist_ok=True)
for nm, mk, ty in (("colour", m_colour, "EMIT"), ("ink", m_ink, "EMIT"), ("normal", m_norm, "NORMAL")):
    m = mk(); im = bpy.data.images.new("%s_%s" % (NAME, nm), SIZE, SIZE); im.colorspace_settings.name = "sRGB" if nm == "colour" else "Non-Color"; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t; sk.data.materials[0] = m
    bpy.ops.object.bake(type=ty); im.filepath_raw = os.path.join(OUT, "%s_%s.png" % (NAME, nm)); im.file_format = "PNG"; im.save(); tick("baked " + nm)
sk.data.materials[0] = H
# ---- true size, feet on the floor ----
bpy.context.view_layer.update(); M = Matrix.Scale(MASTER, 4) @ Matrix.Translation((0, 0, -low)); pts = []
for o in [o for o in S.collection.objects if o.type == "MESH"]:
    o.data = o.data.copy() if o.data.users > 1 else o.data; o.data.transform(M @ o.matrix_world); o.matrix_world = Matrix()
    if o is not un: pts += [v.co[:] for v in o.data.vertices]
a = np.array(pts); d = a.max(0) - a.min(0); print("DIMENSIONS L %.3f W %.3f H %.3f minz %.4f" % (*d, a[:, 2].min())); S["low"] = low; bpy.ops.wm.save_as_mainfile(filepath=BLEND); tick("DONE")
