"""Builds a slender biped from a spec_<id>.py file: mesh, openable mouth, UVs, baked textures.
blender --background --factory-startup --python build_theropod.py -- <texture dir> <out.blend> <texture size> <id>"""
import os, sys, time
_dir = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _dir)
exec(open(os.path.join(_dir, "dino_toolkit.py"), encoding="utf-8-sig").read())
import bmesh
from importlib import import_module
_spec = import_module("spec_" + VIEW); globals().update({k: v for k, v in vars(_spec).items() if k.isupper()})
MASTER = _spec.G; T0 = time.time(); SIZE = SCALE
class _G: pass
exec("class NG" + open(os.path.join(_dir, "dino_toolkit.py"), encoding="utf-8-sig").read().split("class G")[1])      # node helper under a name the spec's G cannot shadow
def tick(m): print("STEP %5.1fs %s" % (time.time() - T0, m), flush=True)
flat = {k: glow("M_" + k, "#808080") for k in ("Hide", "Claw", "Eye", "Black", "Lid", "Mouth", "Tongue", "Tooth", "Quill")}; H = flat["Hide"]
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
skull = VLoft(SKULL); parts = [L.solid("s", H, 7, 32) for L in [VLoft(BODY), Loft([(x, 0, z, w, r, r, 2.05) for x, z, w, r in NECK]), skull, VLoft(JAW)] + [Loft([(x, sd * y, z, w, f, b, 2.05) for x, y, z, w, f, b in LEG]) for sd in (-1, 1)] + [Loft([(x, sd * y, z, w, r, r, 2) for x, y, z, w, r in ARM]) for sd in (-1, 1)]]
def mus(p, sc, rot=None): parts.append(ball(p, sc, rot))
for sd in (-1, 1):
    for (x, y, z), sc, rot in MUSCLES: mus((x, sd * y, z), sc, (0, rot, 0))
    for (x, z, y, r), nx in zip([(b[0], b[1], b[2], b[3]) for b in BROW], range(99)): mus((x, sd * y, z), (r * 1.7, r * .8, r))
    for x, y, z, a, b, c in CREST: mus((x, sd * y, z), (a, b, c), (sd * -9, 6, 0))
    bx, by, bz = LEGJ[3]; c = Vector((bx + .02, sd * by, TOE_R * 1.05))
    for a, ln in TOES:
        d = Vector((math.cos(math.radians(a)), sd * math.sin(math.radians(a)), 0)); r = TOE_R * (1 if a == 0 else .9)
        for q in np.linspace(.05, 1, 7): bump = 1 + .12 * math.cos(q * 6 * math.pi); mus(c + d * ln * q + Vector((0, 0, -TOE_R * .22 * q)), (r * 1.15, r * .86 * bump, r * (1 - .22 * q) * bump))
        e = c + d * ln; l = TCLAW[1]; hook([e, e + d * l * .5 + Vector((0, 0, l * .08)), e + d * l * .9 + Vector((0, 0, -l * .2)), e + d * l + Vector((0, 0, -TOE_R * .8))], TCLAW[0], "ToeClaw")
    h = c + Vector((-TOE_R * 1.2, -sd * TOE_R * 1.1, TOE_R * .9)); mus(h, (TOE_R * 1.1, TOE_R * .6, TOE_R * .7)); hook([h, h + Vector((-TOE_R * 1.3, 0, -TOE_R * .1)), h + Vector((-TOE_R * 2.1, 0, -TOE_R * .9))], TCLAW[0] * .7, "DewClaw")
    wx, wy, wz = ARM[-1][:3]; w = Vector((wx, sd * wy, wz)); fr = FCLAW[0] * 1.35
    for dig in FINGERS:
        pts = [w] + [w + Vector((a, sd * b, c)) for a, b, c in dig]
        for i in range(3):
            for q in (.35, .7, 1): r = fr * (1.12 if q == 1 else .92) * (1 - .07 * i); mus(pts[i].lerp(pts[i + 1], q), (r, r * .9, r * 1.1))
        q = pts[-1]; l = FCLAW[1]; hook([q + Vector((0, 0, .01)), q + Vector((l * .36, 0, -l * .1)), q + Vector((l * .5, 0, -l * .55)), q + Vector((l * .22, 0, -l * 1.02))], FCLAW[0], "FingerClaw")
    # digit II: held up, carrying the sickle claw
    m = Vector((bx + .02, sd * (by - .072), .05)); k = 1.12
    for q in ((.0, .02, .046), (.05, .05, .044), (.088, .095, .042), (.105, .145, .042), (.112, .185, .038)): mus(m + Vector((q[0], 0, q[1])) * k, (q[2] * k, q[2] * .84 * k, q[2] * k))
    h = m + Vector((.105, 0, .19)) * k; hook([h + Vector(q) * k for q in ((0, 0, 0), (.012, 0, .075), (.07, 0, .125), (.135, 0, .095), (.158, 0, .02), (.15, 0, -.03))], .04 * k, "SickleClaw", 8, 12)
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
    dents += [(Vector((EYE[0], sd * hw(EYE[0]), EYE[1])), EYE_R * 1.5, EYE_R * .65), (Vector((NOSTRIL[0], sd * hw(NOSTRIL[0]), NOSTRIL[1])), .014, .012), (Vector(((EYE[0] + NOSTRIL[0]) / 2, sd * hw((EYE[0] + NOSTRIL[0]) / 2), (EYE[1] + NOSTRIL[1]) / 2 - .015)), .05, .009)]
    dents += [(Vector((x, sd * .92 * hw(x), lip(x))), .012, .006) for x in np.linspace(CORNER - .02, SNOUT, 60)]
me = sk.data; N = len(me.vertices); co = np.empty(N * 3); no = np.empty(N * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co = co.reshape(-1, 3); no = no.reshape(-1, 3); push = np.zeros(N)
for q, r, dp in dents: push -= dp * np.exp(-((co - np.array(tuple(q))) ** 2).sum(1) / (r * r))
co += no * push[:, None]; me.vertices.foreach_set("co", co.ravel()); me.update(); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
def thin(test, budget):
    Q = sk.data.polygons; sel = [bool(test(p.center)) for p in Q]; tri = sum(len(p.vertices) - 2 for p, q in zip(Q, sel) if q); Q.foreach_set("select", sel); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
fine = lambda c: (c.x > SKULL[0][0] and c.z > LIP[0][1] - .32) or c.z < LEGJ[2][2]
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
rq = random.Random(4); line = [Vector((x, 0, z)) for x, z in ((1.03, 1.68), (1.17, 1.745), (1.29, 1.87), (1.38, 1.98), (1.47, 2.09), (1.58, 2.12))]
for k in range(44):      # quills from the crown down the nape, swept back
    u = (k + .5) / 44 * 4.999; i = int(u); c = line[i].lerp(line[i + 1], u - i); d = (line[i + 1] - line[i]).normalized(); up = Vector((-d.z, 0, d.x)); a = math.radians(((k * 7) % 5 - 2) * 15 + rq.uniform(-6, 6)); o = (up * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)).normalized()
    hit, p, _, _ = sk.ray_cast(c + o * .8, -o)
    if hit: L = rq.uniform(.13, .21) * (.72 + .28 * math.sin(math.pi * min(1, u / 4.6))); q = (o * rq.uniform(.5, .8) - d * .75).normalized(); cone(p - o * .012, p + q * L, .0085, flat["Quill"], 5, tuple(o * L * .12), "Quill")
for sd in (-1, 1):
    hit, p, _, _ = sk.ray_cast(Vector((EYE[0], sd * 1, EYE[1])), Vector((0, -sd, 0))); look = Vector((.38, sd, .06)).normalized(); r = EYE_R; q = p - Vector((0, sd * r * .42, 0))
    ball(q, r * 1.1, None, flat["Black"], 3, "EyeRim"); ball(q + look * r * .18, r, None, flat["Eye"], 3, "Eyeball"); ball(q + look * r, (r * .4, r * .2, r * .46), (0, 0, -sd * math.degrees(math.atan(.38))), flat["Black"], 2, "Pupil")
    l = ball(q, r * 1.2, None, flat["Lid"], 3, "Eyelid"); bm = bmesh.new(); bm.from_mesh(l.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, .3), plane_no=Vector((.42, 0, 1)).normalized(), clear_inner=True); bm.to_mesh(l.data); bm.free()
bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk
# arms, crests and mouth lining are unwrapped on their own: in one go the unwrap folds them over the body and both share the same texels
def part(p):
    c = p.center; q = Vector((c.x, abs(c.y), c.z))
    if p.material_index == 1: return 1
    if CREST and c.x > SKULL[1][0] and c.z > max(r[1] for r in SKULL) + .02: return 2
    for a, b in zip(ARM[:-1], ARM[1:]):
        A, B = Vector(a[:3]), Vector(b[:3]); u = max(0, min(1, (q - A).dot(B - A) / (B - A).length_squared))
        if (q - A.lerp(B, u)).length < 1.3 * (max(a[3:]) * (1 - u) + max(b[3:]) * u) and q.y > (.62 if a is ARM[0] else .45) * max(r[3] for r in BODY): return 3
    A, B = Vector(ARMJ[2]), Vector((ARMJ[3][0], ARMJ[3][1], ARMJ[3][2] - .1)); u = max(0, min(1, (q - A).dot(B - A) / (B - A).length_squared))
    if (q - A.lerp(B, u)).length < .15: return 3      # hand
    if q.z < .4 and q.x > .05 and q.y < LEGJ[3][1] - .035: return 4      # raised sickle toe
    return 0
_Q = sk.data.polygons; _part = [part(p) for p in _Q]
for grp in sorted(set(_part)):
    _Q.foreach_set("select", [a == grp for a in _part]); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(angle_limit=math.radians(getattr(_spec, "UV_ANGLE", 66)), island_margin=.002); bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=.0015); bpy.ops.object.mode_set(mode="OBJECT"); print("STEP parts", {g: _part.count(g) for g in set(_part)}); tick("body %d tris, unwrapped" % sum(len(p.vertices) - 2 for p in sk.data.polygons))
# ---- paint ----
X0, X1 = CORNER - .12, SNOUT + .03
def pattern(g):
    x, y, z = g.sep(g.pos); r = ramp(g.n, [((a - X0) / (X1 - X0), (b - LIP[0][1] + .5,) * 3 + (1,)) for a, b in [(X0, lip(X0))] + [q for q in LIP if X0 < q[0] < X1]]); r.color_ramp.interpolation = "LINEAR"; g.l.new(g.op("DIVIDE", g.op("SUBTRACT", x, X0), X1 - X0), r.inputs[0]); lipz = g.op("ADD", g.sep(r.outputs[0])[0], LIP[0][1] - .5)
    n = lambda k, amp, v=None, det=2: g.op("MULTIPLY", g.op("SUBTRACT", g.noise(k, v, det), .5), amp); GT = lambda a, b: g.op("GREATER_THAN", a, b); LT = lambda a, b: g.op("LESS_THAN", a, b)
    AND = lambda *a: a[0] if len(a) == 1 else g.op("MULTIPLY", a[0], AND(*a[1:])); D = lambda cx, cz, kx=1, kz=1: g.op("SQRT", g.op("ADD", g.op("POWER", g.op("ABSOLUTE", g.op("MULTIPLY", g.op("SUBTRACT", x, cx), kx)), 2), g.op("POWER", g.op("ABSOLUTE", g.op("MULTIPLY", g.op("SUBTRACT", z, cz), kz)), 2)))
    head = AND(GT(x, SKULL[1][0]), GT(z, LIP[0][1] - .3)); limb = LT(z, g.op("ADD", LEGJ[1][2] * .62, n(6, .1))); fine = g.op("MAXIMUM", head, limb); big = g.cells(CELL[0], g.scl(g.pos, (1, 1, 1.25)), .05); sm = g.cells(CELL[1], None, .03); cell = g.op("ADD", AND(big, g.op("SUBTRACT", 1, fine)), AND(sm, 1.5, fine))
    return dict(x=x, y=y, z=z, lipz=lipz, n=n, GT=GT, LT=LT, AND=AND, D=D, head=head, limb=limb, cell=cell)
def out(g, sock, kind="emit"):
    if kind == "emit": e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    else: b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .015; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
def m_colour():
    g = NG("Bake_colour"); p = pattern(g); x, y, z, n, GT, LT, AND, D = (p[k] for k in ("x", "y", "z", "n", "GT", "LT", "AND", "D")); col = lambda f, c, h: g.mix(f, c, lin(PAL[h])); OR = lambda a, b: g.op("MAXIMUM", a, b); NOT = lambda a: g.op("SUBTRACT", 1, a); head = p["head"]
    wr = g.noise(1, g.scl(g.pos, (24, 8, 4.5)), 2); ws = g.op("SUBTRACT", wr, .5)      # thin upright skin wrinkles
    c = g.mix(GT(g.noise(3, None, 3), .54), lin(PAL["base"]), lin(PAL["base2"])); c = col(AND(GT(g.op("ADD", g.noise(2.1), g.op("MULTIPLY", ws, .5)), .57), .6), c, "pale")
    c = col(AND(LT(g.op("ADD", g.nz, n(4, .5)), -.45), .8), c, "under"); c = col(AND(GT(wr, .6), .6), c, "pale"); c = col(AND(LT(wr, .39), .75), c, "mid")
    top = g.op("ADD", g.nz, g.op("ADD", n(4, 1.0), g.op("MULTIPLY", ws, 2.0))); c = col(AND(GT(top, .38), NOT(head)), c, "mid"); c = col(AND(GT(top, .66), NOT(head)), c, "dark")
    c = col(AND(LT(x, -.7), GT(g.op("ADD", g.noise(1, g.scl(g.pos, (5, .5, .9)), 1), g.op("MULTIPLY", g.nz, .16)), .56), NOT(head)), c, "dark")      # saddles along the tail
    lw = AND(p["limb"], LT(z, g.op("ADD", .74, n(6, .16)))); c = col(lw, c, "leg"); c = col(AND(lw, GT(g.noise(8), .54)), c, "leg2"); c = col(AND(lw, GT(wr, .6), .5), c, "pale")
    hand = AND(GT(x, .84), LT(z, 1.16), GT(z, .6)); c = col(AND(hand, GT(g.op("ADD", g.noise(9), .1), .5)), c, "leg2")
    # head: yellow snout, blue-green cheek running down the neck, rust brow with black bars
    fx = g.op("ADD", x, n(9, .1)); side_ = LT(g.nz, g.op("ADD", .62, n(9, .4)))
    c = col(AND(head, GT(fx, 1.66)), c, "yellow"); c = col(AND(head, GT(fx, 1.66), GT(g.noise(11), .56), .8), c, "yellow2"); c = col(AND(head, GT(fx, 1.5), LT(g.op("ADD", z, n(12, .02)), g.op("SUBTRACT", p["lipz"], .02))), c, "jaw")
    teal = AND(GT(x, 1.08), LT(fx, 1.69), side_, GT(z, 1.6), GT(g.op("ADD", g.op("MULTIPLY", ws, 1.3), g.op("MULTIPLY", g.op("SUBTRACT", g.op("MINIMUM", x, 1.5), 1.33), 2.0)), 0), GT(g.op("ADD", z, n(8, .05)), g.op("ADD", 1.9, g.op("MULTIPLY", g.op("SUBTRACT", x, 1.45), .3)))); c = col(teal, c, "teal"); c = col(AND(teal, OR(LT(wr, .43), GT(g.noise(10), .6))), c, "teal2")
    line = g.op("SUBTRACT", 2.205, g.op("MULTIPLY", g.op("MAXIMUM", 0, g.op("SUBTRACT", x, 1.7)), .33)); rust = AND(head, GT(x, 1.5), LT(fx, 2.04), GT(g.op("ADD", z, n(13, .035)), line)); c = col(rust, c, "rust")
    bar = AND(head, GT(x, 1.5), LT(x, 2.03), GT(g.op("ADD", z, n(13, .05)), g.op("SUBTRACT", line, .025)), LT(g.op("PINGPONG", g.op("ADD", x, n(9, .035)), .045), .0125)); c = col(bar, c, "dark")
    c = col(AND(head, GT(z, 2.13), GT(g.op("ADD", g.nz, n(8, .6)), .86)), c, "dark"); c = col(AND(head, GT(g.op("ADD", x, n(14, .04)), 2.075), GT(z, g.op("ADD", p["lipz"], .05))), c, "mid")
    e = g.op("ADD", D(EYE[0], EYE[1], .85, 1.05), n(16, EYE_R * .5)); c = col(AND(head, LT(e, EYE_R * 1.95)), c, "rust"); c = col(AND(head, LT(e, EYE_R * 1.4)), c, "eyering")
    c = g.mix(AND(head, LT(D(NOSTRIL[0], NOSTRIL[1], .6, 1.1), .013)), c, lin("#1a1413")); c = col(AND(GT(x, CORNER), LT(x, SNOUT + .01), LT(g.op("ABSOLUTE", g.op("SUBTRACT", z, p["lipz"])), .007)), c, "lip"); return out(g, c)
def m_ink():
    g = NG("Bake_ink"); p = pattern(g); AND, GT, LT = p["AND"], p["GT"], p["LT"]; a = AND(LT(p["cell"], .0062), GT(g.noise(2.4), .46), .6); ring = AND(p["limb"], LT(g.op("PINGPONG", g.op("ADD", p["z"], g.op("MULTIPLY", g.noise(9), .02)), .022), .0026), GT(p["z"], .06), .7)
    l = AND(GT(p["x"], CORNER), LT(p["x"], SNOUT + .01), LT(g.op("ABSOLUTE", g.op("SUBTRACT", p["z"], p["lipz"])), .0042)); fold = AND(LT(g.op("PINGPONG", g.op("ADD", p["x"], p["n"](1.5, .5)), .09), .0028), GT(g.noise(3), .5), GT(p["z"], LEGJ[1][2]), g.op("SUBTRACT", 1, p["head"]), .6); return out(g, g.op("MAXIMUM", g.op("MAXIMUM", a, ring), g.op("MAXIMUM", l, fold)))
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
