"""Builds the Utahraptor base mesh + feathers and bakes its textures.
blender --background --factory-startup --python build_utahraptor.py -- <texture dir> <out.blend> <texture size>
1 unit = 1 m, facing +X, feet on z = 0: the same conventions as trex_base."""
import os, time
_dir = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_dir, "dino_toolkit.py"), encoding="utf-8-sig").read())
import bmesh
T0 = time.time(); SIZE = SCALE; RIG = VIEW == "rig"      # fourth argument "rig": neutral symmetric stance and an openable mouth
def tick(m): print("STEP %5.1fs %s" % (time.time() - T0, m), flush=True)
flat = {k: glow("M_" + k, "#808080") for k in ("Hide", "Feather", "Tuft", "Claw", "Eye", "Black", "Lid", "Mouth", "Tongue", "Tooth")}
H = flat["Hide"]

# ---- everything is laid out in the reference side view's pixels, then scaled to metres ----
K, PX0, PY0 = .0130, 290, 212
X = lambda px: (px - PX0) * K
Z = lambda py: (PY0 - py) * K
def P(px, py, y=0): return Vector((X(px), y, Z(py)))
def lerp(t, tab, k=1): return float(np.interp(t, [r[0] for r in tab], [r[k] for r in tab]))

def ball(p, sc, rot=None, mat=None, sub=3, name="Ball"):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=p); o = bpy.context.object; o.scale = sc if hasattr(sc, "__len__") else (sc,) * 3; o.name = name
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(mat or H); o.data.shade_smooth(); return o
class VLoft(Loft):      # loft with vertical cross-sections: px, top py, bottom py, half width, squareness
    def __init__(s, rows): s.rows = rows; super().__init__([(X(p), 0, Z((a + b) / 2), w, (b - a) / 2 * K, (b - a) / 2 * K, n) for p, a, b, w, n in rows])
    def frame(s, t): return Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
def hook(pts, r, name, mat=None, seg=12, n=26, flat_=.72):      # tapering curved claw
    if RIG: seg, n = 8, 11
    L = Loft([(*p, 1, 1, 1, 2) for p in pts]); v = []; f = []
    for i in range(n):
        t = i / n * (len(pts) - 1); c = Vector(L.row(t)[:3]); d, y, u = L.frame(t); rr = r * (1 - (i / n) ** 1.5) ** .8
        v += [c + y * rr * flat_ * math.cos(2 * math.pi * k / seg) + u * rr * math.sin(2 * math.pi * k / seg) for k in range(seg)]
    v.append(Vector(pts[-1]))
    for i in range(n - 1): f += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
    f += [((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, n * seg) for k in range(seg)] + [tuple(range(seg))]
    o = mesh(name, v, f, mat or flat["Claw"], True); recalc(o); return o

# ---- body masses ----
TAIL = [(45, 84, 87, .012), (60, 91, 96, .022), (80, 100, 106.5, .032), (100, 106.5, 115, .042), (130, 110.5, 121, .055), (160, 109.5, 122, .068), (190, 104.5, 122.5, .09)]
body = VLoft([(*r, 2) for r in TAIL] + [(215, 98, 123.5, .125, 2), (235, 90.5, 126, .175, 2), (255, 82, 131, .24, 2), (275, 71.5, 138, .315, 2.1), (295, 63, 143, .37, 2.1), (315, 59, 145, .39, 2.1),
              (335, 59, 142, .38, 2.1), (352, 62, 134, .34, 2.1), (366, 70, 121, .265, 2), (376, 82, 106, .15, 2)])
neck = Loft([(*P(px, py), w, r * K, r * K, 2.05) for px, py, w, r in ((332, 100, .27, 34), (350, 82, .22, 29), (361, 67, .172, 23.5), (368, 56, .152, 21), (375, 46, .15, 20.5), (384, 39, .15, 19))])
LIP = ((378, 47), (390, 44), (398, 43), (406, 41.5), (414, 39.6), (422, 37.5), (430, 35.2), (436, 33.4), (441, 31.6), (446, 29.5))
skull = VLoft([(368, 24, 50, .125, 2), (379, 18.8, 49, .165, 2.1), (390, 16.5, 45, .176, 2.3), (398, 15.2, 43, .168, 2.4), (406, 15.4, 41.5, .143, 2.4), (414, 16, 39.6, .118, 2.4), (422, 16, 37.5, .102, 2.4),
               (430, 15.7, 35.2, .092, 2.4), (436, 16.5, 33.4, .08, 2.3), (441, 19.3, 31.6, .06, 2.1), (445, 24, 29.4, .028, 2)])
jaw = VLoft([(378, 46, 58, .115, 2.1), (386, 44, 61, .143, 2.2), (394, 43, 61.5, .146, 2.3), (402, 42.2, 58.6, .132, 2.4), (410, 41.6, 54.4, .112, 2.4), (418, 39, 50.4, .1, 2.4), (426, 36.9, 48, .089, 2.4),
             (434, 34.6, 45.8, .076, 2.3), (440, 33, 43.2, .057, 2.1), (443.5, 33, 39.6, .026, 2)])
def leg(sd, rows): return Loft([(x, sd * y, z, w, f, b, 2.05) for x, y, z, w, f, b in rows])
near = leg(-1, [(.0, .13, 1.5, .12, .36, .38), (.04, .2, 1.25, .175, .38, .37), (.03, .245, 1.0, .175, .32, .31), (-.08, .255, .80, .14, .235, .235), (-.28, .255, .64, .1, .14, .15), (-.46, .25, .51, .07, .082, .09),
                (-.575, .245, .385, .057, .062, .07), (-.6, .24, .24, .05, .052, .055), (-.585, .24, .12, .06, .06, .06), (-.55, .24, .065, .075, .055, .05)])
far = leg(1, [(.0, .13, 1.5, .12, .36, .38), (.11, .2, 1.25, .175, .37, .37), (.21, .245, 1.0, .175, .3, .32), (.26, .255, .80, .14, .22, .24), (.22, .255, .64, .1, .14, .15), (.14, .25, .51, .07, .082, .09),
              (.1, .245, .385, .057, .062, .07), (.16, .24, .24, .05, .052, .055), (.25, .24, .12, .06, .06, .06), (.31, .24, .065, .075, .055, .05)])
if RIG:
    _avg = [[abs(a) * .3 + abs(b) * .7 if k == 1 else a * .3 + b * .7 for k, (a, b) in enumerate(zip(p, q))] for p, q in zip(near.a.tolist(), far.a.tolist())]
    near, far = (Loft([(r[0], sd * r[1], *r[2:]) for r in _avg]) for sd in (-1, 1))
ARM = ((338, 108, .33), (352, 112, .42), (368, 109, .5), (386, 109, .6), (404, 119, .71), (414, 131, .78), (420, 141, .82))      # shoulder, elbow, forearm, wrist, hand
def arm(sd): return Loft([(*P(px, py, sd * y), w, r, r, 2) for (px, py, y), w, r in zip(ARM, (.12, .1, .075, .058, .048, .04, .03), (.17, .14, .095, .07, .055, .045, .032))])
parts = [L.solid("s", H, 7, 36) for L in (body, neck, skull, jaw, near, far, arm(-1), arm(1))]
def mus(p, sc, rot=None): parts.append(ball(p, sc, rot))
small = []
for sd in (-1, 1):
    n = sd < 0; kx = .085 if RIG else 0 if n else .12
    mus((.0 + kx * .5, sd * .27, 1.22), (.36, .15, .42), (0, -7 if RIG else 0 if n else -10, 0))      # haunch
    mus((.62, sd * .27, 1.5), (.3, .13, .34), (0, 20, 0)); mus((.78, sd * .16, 1.28), (.24, .17, .24))      # shoulder, breast
    mus((-.42, sd * .12, 1.33), (.42, .1, .17), (0, 14, 0))
    mus((.108 if RIG else -.2 if n else .24, sd * .25, .7), (.13, .1, .17), (0, 22 if RIG else 50 if n else 10, 0))      # calf
    for px, py, y, r in ((384, 31, .162, .02), (389, 29, .17, .025), (394, 27.4, .173, .028), (399, 26.8, .167, .029), (404, 27, .153, .027), (409, 27.2, .135, .022), (415, 26, .116, .016), (421, 24.8, .104, .012)): mus(P(px, py, sd * y), (r * 1.7, r * .75, r))      # brow
    mus(P(391, 46, sd * .112), (.14, .04, .11)); mus(P(420, 27, sd * .094), (.13, .018, .035), (0, -4, 0))      # cheek, snout side
    c = Vector((.052 if RIG else -.55 if n else .31, sd * .24, .055))
    # digits III and IV carry the weight; digit II holds the sickle claw clear of the ground
    for a, ln, r in ((-3, .29, .05), (24, .25, .046)):
        d = Vector((math.cos(math.radians(a)), sd * math.sin(math.radians(a)), 0)); off = Vector((0, sd * (.0 if a < 0 else .035), 0))
        for q in np.linspace(.1, 1, 7): bump = 1 + .13 * math.cos(q * 6 * math.pi); mus(c + off + d * ln * q + Vector((0, 0, -.004 - .012 * q)), (r * 1.15, r * .86 * bump, r * (1 - .2 * q) * bump))
        e = c + off + d * ln; small.append(hook([e + Vector((0, 0, .006)), e + d * .055 + Vector((0, 0, .012)), e + d * .1 + Vector((0, 0, -.018)), e + d * .118 + Vector((0, 0, -.052))], .029, "ToeClaw"))
    m = Vector((0, -sd * .062, 0))
    for q in ((.0, .02, .046), (.05, .05, .044), (.088, .095, .042), (.105, .145, .042), (.112, .185, .038)): mus(c + m + Vector((q[0], 0, q[1])), (q[2], q[2] * .84, q[2]))
    b = c + m + Vector((.105, 0, .19)); small.append(hook([b, b + Vector((.012, 0, .075)), b + Vector((.07, 0, .125)), b + Vector((.135, 0, .095)), b + Vector((.158, 0, .02)), b + Vector((.15, 0, -.03))], .04, "SickleClaw"))
    h = c + Vector((-.045, -sd * .05, .02)); mus(h, (.045, .026, .03)); small.append(hook([h, h + Vector((-.045, 0, .0)), h + Vector((-.075, 0, -.03))], .017, "DewClaw"))
    w = P(420, 141, sd * .82)
    for k, (dx, dz, dy) in enumerate(((.05, -.05, .0), (.02, -.07, .03), (.055, .0, -.02))):
        d = Vector((dx, sd * dy, dz)); mus(w + d * .5, (.024, .02, .028)); mus(w + d, (.02, .017, .024)); q = w + d * 1.2
        small.append(hook([q, q + Vector((.035, 0, -.012)), q + Vector((.052, 0, -.05)), q + Vector((.036, 0, -.088))], .017, "FingerClaw"))
bpy.context.view_layer.update(); bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); sk = bpy.context.object; sk.name = "Utahraptor_Body"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def mod(kind, **k):
    m = sk.modifiers.new("m", kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.ops.object.modifier_apply(modifier=m.name)
mod("REMESH", mode="VOXEL", voxel_size=.0088); mod("SMOOTH", factor=.5, iterations=7); tick("remeshed %d faces" % len(sk.data.polygons))
EYE, NOSE = (399.5, 31), (438.5, 23)
dents = []
for sd in (-1, 1):
    dents += [(P(*EYE, sd * .165), .04, .02), (P(*NOSE, sd * .07), .013, .014), (P(412, 30, sd * .125), .05, .009), (P(383, 56, sd * .135), .05, -.006)]
    dents += [(P(px, lerp(px, LIP) + .5, sd * .92 * lerp(px, [(r[0], r[3]) for r in skull.rows])), .012, .007) for px in np.linspace(391, 443, 62)]      # closed part of the lip line
me = sk.data; N = len(me.vertices); co = np.empty(N * 3); no = np.empty(N * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co = co.reshape(-1, 3); no = no.reshape(-1, 3); push = np.zeros(N)
for q, r, dp in dents: push -= dp * np.exp(-((co - np.array(tuple(q))) ** 2).sum(1) / (r * r))
co += no * push[:, None]; me.vertices.foreach_set("co", co.ravel()); me.update()
bpy.context.tool_settings.mesh_select_mode = (False, False, True)
def thin(test, budget):
    Q = sk.data.polygons; sel = [bool(test(p.center)) for p in Q]; tri = sum(len(p.vertices) - 2 for p, q in zip(Q, sel) if q); Q.foreach_set("select", sel)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
isfine = lambda c: (c.x > X(384) and c.z > 1.8) or c.z < .45
thin(lambda c: not isfine(c), 13000 if RIG else 16000); thin(isfine, 14500 if RIG else 16000); mod("SMOOTH", factor=.3, iterations=1)
sk.data.materials.clear(); sk.data.materials.append(H); sk.data.shade_smooth(); tick("body %d tris" % sum(len(p.vertices) - 2 for p in sk.data.polygons))
if RIG:      # slice the jaw free along the lip line: razor thin outside, hollow inside
    sk.data.materials.append(flat["Mouth"]); un = sk.copy(); un.data = sk.data.copy(); un.name = "Uncut"; S.collection.objects.link(un)
    mid = lambda px: lerp(px, LIP) + .5
    def _hit(px): p = P(px, mid(px)); h, q, _, _ = sk.ray_cast(Vector((p.x, -2, p.z)), Vector((0, 1, 0))); return -q.y if h else .02
    _sx = np.arange(391, 446, .5); _sy = np.array([_hit(x) for x in _sx]); surf = lambda px: float(_sy[np.abs(_sx - min(px, 445)) <= 1].min())
    CORNER, NX, NY = 393, 60, 20; vs = []; fc = []
    def slit(px, y, up): jw = max(.01, surf(px) * .84 - .006); q = max(0, 1 - (y / jw) ** 2) ** .6 * min(1, max(0, (px - CORNER) / 9)) * min(1, max(0, (440 - px) / 5)); return P(px, mid(px), y) + Vector((0, 0, (.0006 + .022 * q) * (1 if up else -1)))
    for up in (True, False):
        for i in range(NX + 1):
            px = CORNER + (453 - CORNER) * i / NX; Wd = lerp(px, [(r[0], r[3]) for r in skull.rows]) + .06
            for j in range(NY + 1): e = 2 * j / NY - 1; vs.append(slit(px, (Wd if abs(e) == 1 else surf(px) / .9) * e, up))
    R_ = NY + 1; O_ = (NX + 1) * R_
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
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    print("STEP open edges %d, mouth faces %d" % (sum(not e.is_manifold for e in bm.edges), sum(f.material_index == 1 for f in bm.faces)))
    ce = bm.edges.layers.float.new("crease_edge"); cv = bm.verts.layers.float.new("crease_vert")
    for v in bm.verts:
        if any(f.material_index == 1 for f in v.link_faces): v[cv] = 1
    for e in bm.edges:
        if len({f.material_index for f in e.link_faces}) > 1: e[ce] = 1; e.smooth = False
    bm.to_mesh(sk.data); bm.free(); sk.data.shade_smooth()
    # small recurved teeth and a tongue, hidden while the mouth is shut
    for sd in (-1, 1):
        for k, px in enumerate(np.linspace(409, 440, 13)):
            y = max(.006, surf(px) * .84 - .012); ln = .05 + .012 * math.sin(k * 2.1)
            p = P(px, mid(px), sd * y) + Vector((0, 0, .022)); cone(p, p + Vector((-.012, 0, -ln)), .0115, flat["Tooth"], 8, (.003, 0, 0), "UpTooth")
            p = P(px + 1.1, mid(px + 1.1), sd * (y - .004)) + Vector((0, 0, -.022)); cone(p, p + Vector((-.008, 0, ln * .8)), .01, flat["Tooth"], 8, (.003, 0, 0), "LowTooth")
    tg = Loft([(*(P(px, mid(px)) - Vector((0, 0, .019 - th))), min(w, surf(px) * .6), th, th, 2) for px, w, th in ((401, .045, .008), (406, .055, .012), (414, .046, .012), (423, .037, .011), (430, .028, .009), (434, .016, .006), (436, .005, .003))]).solid("Tongue", flat["Tongue"])
low = min(v.co.z for v in sk.data.vertices)
print("STEP ground offset %.4f" % low)
for o_ in [sk] + ([un] if RIG else []):
    for v in o_.data.vertices: v.co.z -= low
bpy.context.view_layer.update()
for sd in (-1, 1):
    hit, p, nor, _ = sk.ray_cast(P(*EYE, sd * 1), Vector((0, -sd, 0))); look = Vector((.38, sd, .06)).normalized(); q = p - Vector((0, sd * .013, 0))
    ball(q, .034, None, flat["Black"], 3, "EyeRim"); ball(q + look * .0055, .0305, None, flat["Eye"], 3, "Eyeball"); ball(q + look * .0305, (.0125, .006, .0135), (0, 0, -sd * math.degrees(math.atan(.38))), flat["Black"], 3, "Pupil")
    lid = ball(q, .0365, None, flat["Lid"], 3, "Eyelid"); bm = bmesh.new(); bm.from_mesh(lid.data)      # heavy upper lid, sloping down toward the snout
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, .36), plane_no=Vector((.3, 0, 1)).normalized(), clear_inner=True); bm.to_mesh(lid.data); bm.free()
bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk
# arms are unwrapped on their own: in one go the unwrap folds them over the breast and both share the same texels
_Q = sk.data.polygons; _arm = [p.center.x > .5 and abs(p.center.y) > .415 and .85 < p.center.z < 1.62 for p in _Q]
for grp in (True, False):
    _Q.foreach_set("select", [a == grp for a in _arm]); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=.0015); bpy.ops.object.mode_set(mode="OBJECT"); tick("uv unwrapped")

# ---- feathers: real blades, all sharing one small atlas (one column per feather type) ----
class Quills:
    def __init__(s): s.v = []; s.f = []; s.uv = []; s.n = []
    def add(s, root, tip, width, up, col=0, bend=0., camber=.12, ns=9, nc=4, twist=0., uv=None, nor=None, pointy=0.):
        if RIG and not pointy: ns, nc = 8, 2      # lighter vanes for the game model
        root, tip = Vector(root), Vector(tip); d = tip - root; L = d.length; d.normalize(); up = (Vector(up) - d * Vector(up).dot(d)).normalized()
        if twist: up = Matrix.Rotation(twist, 3, d) @ up
        side = up.cross(d).normalized(); b = len(s.v)
        for i in range(ns + 1):
            t = i / ns if pointy else 1 - (1 - i / ns) ** 1.7; w = width * (.42 + .58 * min(1, t / .4)) * (math.sqrt(max(0, 1 - max(0, (t - .86) / .14) ** 2)) if not pointy else max(0, 1 - t ** 2.2)) / 2; w = max(w, width * .015)
            for k in range(nc + 1):
                a = 2 * k / nc - 1; s.v.append(root + d * L * t + up * (bend * L * 4 * t * (1 - t)) + side * a * w - up * camber * w * a * a)
                s.uv.append(uv or ((col + .5 + a * .46) / 4, .01 + .98 * t)); s.n.append(nor or up)
        g = lambda i, k: b + i * (nc + 1) + k
        s.f += [(g(i, k), g(i, k + 1), g(i + 1, k + 1), g(i + 1, k)) for i in range(ns) for k in range(nc)]
    def build(s, name, mat, custom=False):
        o = mesh(name, s.v, s.f, mat, True); u = o.data.uv_layers.new(name="UVMap")
        for l in o.data.loops: u.data[l.index].uv = s.uv[l.vertex_index]
        # winding: make the upper side the front face
        flip = [p for p in o.data.polygons if p.normal.dot(s.n[p.vertices[0]]) < 0]
        if flip:
            bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(bm, faces=[bm.faces[p.index] for p in flip]); bm.to_mesh(o.data); bm.free()
        if custom: o.data.normals_split_custom_set_from_vertices([tuple(q) for q in s.n])
        return o
rnd = random.Random(11)
def path(tab, t): u = np.linspace(0, 1, len(tab)); return [float(np.interp(t, u, [r[k] for r in tab])) for k in range(len(tab[0]))]
ROOT = ((338, 111, .37), (352, 114, .43), (368, 111, .51), (386, 111, .61), (404, 121, .72), (414, 133, .79), (419, 141, .82))
TIP = ((330, 141, .47), (344, 151, .58), (362, 156, .72), (380, 163, .85), (399, 167, .96), (415, 162, 1.02), (427, 152, 1.02))
wings = Quills(); tailf = Quills()
for sd in (-1, 1):
    out = Vector((-.25, sd * 1, .45)).normalized()
    for layer, (cnt, a, col, wd, lift) in enumerate(((21, 1.0, 0, .118, 0), (23, .62, 1, .12, .011), (23, .38, 2, .125, .022))):
        for i in range(cnt):
            t = i / (cnt - 1); r = P(*path(ROOT, t)[:2], sd * path(ROOT, t)[2]); e = P(*path(TIP, t)[:2], sd * path(TIP, t)[2]); j = rnd.uniform(-.02, .02)
            wings.add(r + out * (lift + .004), r + (e - r) * (a + j) + out * lift * .5, wd, out, col, bend=.05, twist=sd * .10)
    # tail fan: vanes lie either side of the tail and droop a little, so they also read from the side
    for layer, (cnt, a, col, wd, lift, p0, p1) in enumerate(((25, 1.0, 3, .12, 0, 196, 49), (22, .5, 1, .095, .009, 200, 58))):
        for i in range(cnt):
            t = i / (cnt - 1); px = p0 + (p1 - p0) * t; ln = (26 + 5 * t) * a * min(1, .5 + 4 * t); top, bot, hw = (lerp(px, TAIL, k) for k in (1, 2, 3)); qx = px - ln; tt, tb = (lerp(max(qx, 45), TAIL, k) for k in (1, 2)); rise = max(0, 45 - qx) * .62
            spread = lerp(t, ((0, .1), (.3, .17), (.65, .225), (.9, .2), (1, .1))) * (.45 + .55 * a)
            r = P(px, top * .45 + bot * .55, sd * hw * .8); e = P(qx, tt * .3 + tb * .7 - rise + lerp(t, ((0, 2.5), (.5, 4), (.85, 8), (1, 5))), sd * (lerp(max(qx, 45), TAIL, 3) + spread)); up = Vector((.12, sd * .42, 1))
            tailf.add(r + up * lift, e + up * lift, wd, up, col, bend=.015, twist=-sd * .10)
wo = wings.build("Utahraptor_WingFeathers", flat["Feather"]); to = tailf.build("Utahraptor_TailFeathers", flat["Feather"])
# ---- loose contour feathers: each samples one point of the body texture and copies the body's normal, so only its ragged edge shows ----
tufts = Quills(); uvl = sk.data.uv_layers.active.data; polys = list(sk.data.polygons); areas = np.array([p.area for p in polys]); cs = np.array([tuple(p.center) for p in polys]); PXs, PYs = cs[:, 0] / K + PX0, PY0 - cs[:, 2] / K
def region(cond, count, flow, ln, lift, wd=.42):
    idx = np.nonzero(cond)[0]; pick = np.random.default_rng(count + len(idx)).choice(idx, size=count, p=areas[idx] / areas[idx].sum())
    for i in pick:
        p = polys[i]; n = p.normal; f = Vector(flow) + Vector((rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), rnd.uniform(-.12, .12))); f = f - n * f.dot(n)
        if f.length < .25: continue
        f.normalize(); L = rnd.uniform(*ln); hit, q, qn, _ = sk.closest_point_on_mesh(p.center + f * L)
        uv = tuple(np.mean([uvl[l].uv[:] for l in p.loop_indices], axis=0)); tufts.add(p.center - n * .012, q + qn * rnd.uniform(*lift), L * wd, n, bend=.05, ns=4, nc=2, uv=uv, nor=tuple(n), pointy=1)
ay = np.abs(cs[:, 1]); nz = np.array([p.normal.z for p in polys]); ny = np.abs(np.array([p.normal.y for p in polys])); nx = np.array([p.normal.x for p in polys])
nk = (PXs > 346) & (PXs < 384) & (PYs < 78) & (PYs > 20)
region(nk & (nx < .35), 120, (-.45, 0, -.8), (.07, .12), (.002, .012))                                   # neck
region((PXs > 366) & (PXs < 388) & (PYs < 30) & (nz > .2), 52, (-1, 0, -.25), (.06, .1), (.008, .02))        # crest
region((PXs > 262) & (PXs < 350) & (PYs < 80), 90, (-1, 0, -.05), (.09, .15), (.002, .012))                # back
region((PXs > 325) & (PXs < 374) & (PYs > 80) & (PYs < 135) & (ay < .36), 70, (-.6, 0, -.7), (.09, .14), (.003, .016))      # breast
region((PXs > 248) & (PXs < 300) & (PYs > 112) & (PYs < 158) & (nx < .3), 110, (-.75, 0, -.6), (.1, .16), (.006, .035))      # rear of the thigh and vent
region((PXs > 285) & (PXs < 335) & (PYs > 125) & (PYs < 158), 50, (-.5, 0, -.8), (.09, .14), (.003, .018))
region((PXs > 200) & (PXs < 262) & (PYs < 118), 36, (-1, 0, 0), (.1, .16), (.001, .008))
fo = tufts.build("Utahraptor_Plumage", flat["Tuft"], True); tick("feathers %d tris" % sum(len(p.vertices) - 2 for o in (wo, to, fo) for p in o.data.polygons))

# ---- feather atlas, painted directly: u = across the vane, v = root to tip ----
def feather_atlas(w=1024, h=1024):
    c = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)]); img = np.ones((h, w, 4), np.float32); ink = np.zeros((h, w), np.float32); cw = w // 4
    v = (np.arange(h) + .5)[:, None] / h * np.ones((1, cw)); a = ((np.arange(cw) + .5)[None, :] / cw - .5) / .46 * np.ones((h, 1)); rg = np.random.default_rng(5)
    wob = np.repeat(rg.random((h // 16, cw // 16)), 16, 0).repeat(16, 1)
    barb = np.abs(((v * 30 - np.abs(a) * 2.6) % 1) - .5); keep = np.repeat(np.repeat(rg.random((h // 32, cw // 32)), 32, 0), 32, 1)
    for col, (base, dark, light, root) in enumerate((("#6d4a30", "#4a3023", "#8a6242", "#a98754"), ("#7d5836", "#59402b", "#9b7147", "#c3a167"), ("#b8965c", "#97763f", "#cfb279", "#cbad75"), ("#5d412d", "#3b2a22", "#7c5839", "#8b6640"))):
        q = np.where((np.sin(v * 34 - np.abs(a) * 5) > .8)[..., None], c(dark), c(base)); q = np.where((a > .35)[..., None], q * .45 + c(light) * .55, q); q = np.where((v + wob * .05 < .2)[..., None], c(root), q)
        cream = c("#f4e9d2")
        if col == 0:
            for vv, hw in ((.70, .3), (.83, .36)): q = np.where(((((np.abs(a) - .5) / hw) ** 2 + ((v - vv + np.abs(a) * .03) / .022) ** 2) < 1)[..., None], cream, q)      # two rows of pale spots
            q = np.where((v > .925 - .02 * a ** 2)[..., None], cream, q)
        if col == 3: q = np.where(((v > .55) & (v < .95) & (v + .2 * np.abs(a) > .82) )[..., None], c("#2e211d"), q); q = np.where((v > .9 - .08 * np.clip(np.abs(a) - .35, 0, 1))[..., None], cream, q)
        if col == 1: q = np.where((v > .93)[..., None], c(dark), q)
        img[:, col * cw:(col + 1) * cw, :3] = q
        ink[:, col * cw:(col + 1) * cw] = np.maximum((np.abs(a) < .055 * (1.15 - v)) * .95 * (v < .94), (barb < .035) * (keep > .45) * (np.abs(a) > .1) * .55 * (v < .93))
    return img, np.dstack([ink] * 3 + [np.ones_like(ink)])
os.makedirs(OUT, exist_ok=True)
for nm, arr in zip(("feather_colour", "feather_ink"), feather_atlas()):
    im = bpy.data.images.new("utahraptor_" + nm, arr.shape[1], arr.shape[0]); im.colorspace_settings.name = "sRGB" if "colour" in nm else "Non-Color"; im.pixels.foreach_set(arr.astype(np.float32).ravel()); im.filepath_raw = os.path.join(OUT, "utahraptor_%s.png" % nm); im.file_format = "PNG"; im.save()

# ---- body textures ----
def pattern(g):
    x, y, z = g.sep(g.pos); px = g.op("ADD", g.op("DIVIDE", x, K), PX0); py = g.op("SUBTRACT", PY0, g.op("DIVIDE", z, K))
    def curve(tab):      # py as a function of px
        a, b = tab[0][0], tab[-1][0]; r = ramp(g.n, [((q - a) / (b - a), (v / 200,) * 3 + (1,)) for q, v in tab]); r.color_ramp.interpolation = "LINEAR"; g.l.new(g.op("DIVIDE", g.op("SUBTRACT", px, a), b - a), r.inputs[0]); return g.op("MULTIPLY", g.sep(r.outputs[0])[0], 200)
    def dist(cx, cy, kx=1, ky=1): return g.op("SQRT", g.op("ADD", g.op("POWER", g.op("ABSOLUTE", g.op("MULTIPLY", g.op("SUBTRACT", px, cx), kx)), 2), g.op("POWER", g.op("ABSOLUTE", g.op("MULTIPLY", g.op("SUBTRACT", py, cy), ky)), 2)))
    AND = lambda *a: a[0] if len(a) == 1 else g.op("MULTIPLY", a[0], AND(*a[1:])); GT = lambda a, b: g.op("GREATER_THAN", a, b); LT = lambda a, b: g.op("LESS_THAN", a, b)
    n = lambda k, amp, v=None, det=2: g.op("MULTIPLY", g.op("SUBTRACT", g.noise(k, v, det), .5), amp)
    onhead = AND(GT(g.op("ADD", px, n(8, 16)), 384), LT(py, 64)); foot = LT(z, g.op("ADD", .6, n(9, .12)))
    # plumage streaks: long thin noise following the lie of the feathers
    rot = g.n.new("ShaderNodeVectorRotate"); rot.rotation_type = "Y_AXIS"; g.l.new(g.pos, rot.inputs["Vector"]); rot.inputs["Angle"].default_value = math.radians(58)
    sb = g.noise(1, g.scl(g.pos, (7, 34, 34)), 2); sn = g.noise(1, g.scl(rot.outputs[0], (7, 34, 34)), 2); steep = g.op("MAXIMUM", AND(GT(px, 344), LT(py, 82)), GT(py, 128))
    streak = g.op("ADD", AND(sb, g.op("SUBTRACT", 1, steep)), AND(sn, steep)); cell = g.cells(42, None, .02)
    return dict(px=px, py=py, z=z, y=y, curve=curve, dist=dist, AND=AND, GT=GT, LT=LT, n=n, onhead=onhead, foot=foot, streak=streak, cell=cell)
def out(g, sock, kind="emit"):
    if kind == "emit": e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    else: b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .012; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
CLOAK = [(60, 98), (110, 117), (160, 119), (220, 113), (258, 103), (273, 101), (281, 130), (290, 134), (300, 120), (309, 113), (316, 91), (322, 89), (329, 108), (341, 110), (354, 104), (364, 95), (374, 79), (380, 47), (392, 38), (400, 28), (412, 25), (428, 21.5), (446, 21)]
CAP = [(356, 14), (364, 30), (374, 37), (386, 35), (395, 29), (404, 26), (412, 22.5), (420, 12)]
def m_colour():
    g = G("Bake_colour"); p = pattern(g); AND, GT, LT, n, px, py = (p[k] for k in ("AND", "GT", "LT", "n", "px", "py")); col = lambda f, c, h: g.mix(f, c, lin(h))
    rag = g.op("ADD", n(5, 12), g.op("MULTIPLY", g.op("SUBTRACT", p["streak"], .5), 26)); fine = g.op("ADD", n(16, 5), g.op("MULTIPLY", g.op("SUBTRACT", p["streak"], .5), 7))
    c = g.mix(GT(g.noise(3, None, 3), .55), lin("#cdae76"), lin("#c5a46c"))
    c = col(GT(g.op("ADD", g.nz, n(5, 1.1)), .62), c, "#a88452"); c = col(AND(GT(g.op("ADD", g.nz, n(5, 1.0)), .93), LT(px, 350)), c, "#87643f")      # darker along the spine
    c = col(g.op("MULTIPLY", GT(p["streak"], .66), .4), c, "#e2c890"); c = col(g.op("MULTIPLY", LT(p["streak"], .33), .4), c, "#8f6e45")
    edge = p["curve"](CLOAK); wob = g.op("ADD", AND(rag, LT(px, 384)), AND(g.op("MULTIPLY", fine, .8), GT(px, 383.99))); arm = AND(GT(g.op("MULTIPLY", g.op("ABSOLUTE", p["y"]), 100), p["curve"]([(325, 60), (336, 39.5), (352, 36), (366, 31), (386, 34), (404, 48), (424, 60)])), GT(px, 325), GT(py, 92)); arm = g.op("MAXIMUM", arm, AND(GT(g.op("ABSOLUTE", p["y"]), .415), GT(px, 325), GT(py, 92), LT(py, 150)))      # anything wider than the body here is arm
    low = AND(GT(g.op("ADD", py, wob), edge), g.op("SUBTRACT", 1, arm)); grey = g.mix(GT(g.noise(5), .52), lin("#a0a2b2"), lin("#9194a7")); grey = col(g.op("MULTIPLY", GT(p["streak"], .6), .5), grey, "#b8b8c0"); grey = col(g.op("MULTIPLY", LT(p["streak"], .37), .5), grey, "#777b92")
    c = g.mix(low, c, grey)
    # face: warm grey skin, paler jaw, russet cap, dark eye stripe, blue ring
    face = AND(p["onhead"], GT(g.op("ADD", py, fine), edge)); skin = g.mix(GT(g.noise(9), .54), lin("#a39a96"), lin("#8f8890")); c = g.mix(face, c, skin)
    lip = p["curve"]([(378, 47)] + list(LIP[1:])); c = col(AND(p["onhead"], GT(g.op("ADD", px, g.op("MULTIPLY", fine, 1.6)), 391), GT(py, lip), LT(g.op("ADD", py, fine), g.op("ADD", lip, 8))), c, "#c4b6a2")
    cap = LT(g.op("ADD", py, g.op("MULTIPLY", fine, 1.2)), p["curve"](CAP)); c = col(AND(cap, GT(px, 357), LT(px, 419)), c, "#96622f"); c = col(AND(cap, GT(px, 357), LT(px, 419), g.op("MAXIMUM", LT(p["streak"], .43), GT(g.op("ADD", g.nz, n(8, .8)), .8))), c, "#6b4426")
    stripe = AND(GT(px, 376), LT(px, 410), LT(g.op("ABSOLUTE", g.op("SUBTRACT", g.op("ADD", py, g.op("MULTIPLY", fine, .5)), p["curve"]([(376, 40), (388, 35), (396, 29.5), (403, 27), (409, 26)]))), g.op("MINIMUM", 1.9, g.op("MULTIPLY", g.op("SUBTRACT", 410, px), .22)))); c = col(stripe, c, "#3d2a22")
    ring = p["dist"](EYE[0], EYE[1], .85, 1); c = col(LT(g.op("ADD", ring, n(20, 1.4)), 4.1), c, "#5e93a0"); c = col(LT(g.op("ADD", ring, n(20, .8)), 3.0), c, "#2b3f4c")
    c = col(AND(GT(px, 420), LT(p["dist"](NOSE[0], NOSE[1], .55, 1.15), 1.15)), c, "#1f1518")
    c = col(AND(GT(px, 392), LT(px, 443), LT(g.op("ABSOLUTE", g.op("SUBTRACT", py, g.op("ADD", lip, .6))), g.op("ADD", .5, g.op("MINIMUM", .55, g.op("MAXIMUM", 0, g.op("MULTIPLY", g.op("SUBTRACT", px, 410), .03)))))), c, "#40202a")
    # bare lower legs: slate with pale scutes down the front of the foot
    c = g.mix(p["foot"], c, g.mix(GT(g.noise(14), .55), lin("#74778e"), lin("#64677e"))); c = col(AND(p["foot"], LT(p["z"], .5), GT(g.op("ADD", g.sep(g.nrm)[0], g.op("ADD", g.op("MULTIPLY", g.nz, .8), n(14, .5))), .86)), c, "#b09f80")
    return out(g, c)
def m_ink():
    g = G("Bake_ink"); p = pattern(g); AND, GT, LT = p["AND"], p["GT"], p["LT"]; skin = g.op("MAXIMUM", p["foot"], AND(p["onhead"], GT(p["py"], p["curve"](CLOAK)))); plume = g.op("SUBTRACT", 1, skin)
    line = g.op("ABSOLUTE", g.op("SUBTRACT", p["streak"], .5)); a = AND(LT(line, .012), GT(g.noise(7), .56), plume, .7)      # short broken pen strokes
    b = AND(LT(p["cell"], .0021), GT(g.noise(5), .47), skin, .6)
    ring = AND(p["foot"], LT(g.op("PINGPONG", g.op("ADD", p["z"], g.op("MULTIPLY", g.noise(9), .02)), .017), .0022), LT(p["z"], .42), .7)
    lip = p["curve"]([(378, 47)] + list(LIP[1:])); l = AND(GT(p["px"], 392), LT(p["px"], 444), LT(g.op("ABSOLUTE", g.op("SUBTRACT", p["py"], g.op("ADD", lip, .5))), .38))
    e = p["dist"](EYE[0], EYE[1] - .5, .85, 1); bags = AND(LT(g.op("ABSOLUTE", g.op("SUBTRACT", e, 5.6)), .22), GT(p["py"], EYE[1] + 1), .8)
    return out(g, g.op("MAXIMUM", g.op("MAXIMUM", a, b), g.op("MAXIMUM", g.op("MAXIMUM", l, bags), ring)))
def m_norm():
    g = G("Bake_normal"); p = pattern(g); AND = p["AND"]; skin = g.op("MAXIMUM", p["foot"], AND(p["onhead"], p["GT"](p["py"], p["curve"](CLOAK))))
    return out(g, g.op("ADD", AND(p["streak"], 2.2, g.op("SUBTRACT", 1, skin)), AND(g.op("MINIMUM", g.op("MULTIPLY", p["cell"], 40), 1), .3, skin)), "bump")
S.render.engine = "CYCLES"; S.cycles.samples = 1; S.cycles.device = "CPU"; S.render.bake.margin = 12; S.view_settings.view_transform = "Standard"
bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk
for nm, mk, ty in (("colour", m_colour, "EMIT"), ("ink", m_ink, "EMIT"), ("normal", m_norm, "NORMAL")):
    m = mk(); im = bpy.data.images.new("utahraptor_" + nm, SIZE, SIZE); im.colorspace_settings.name = "sRGB" if nm == "colour" else "Non-Color"
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t; sk.data.materials[0] = m
    bpy.ops.object.bake(type=ty); im.filepath_raw = os.path.join(OUT, "utahraptor_%s.png" % nm); im.file_format = "PNG"; im.save(); tick("baked " + nm)
sk.data.materials[0] = H
al = [o.matrix_world @ v.co for o in S.collection.objects if o.type == "MESH" and o.name != "Uncut" for v in o.data.vertices]
print("DIMENSIONS L %.2f W %.2f H %.2f minz %.3f" % (*(max(p[i] for p in al) - min(p[i] for p in al) for i in range(3)), min(p[2] for p in al)))
bpy.ops.wm.save_as_mainfile(filepath=BLEND); tick("DONE")
