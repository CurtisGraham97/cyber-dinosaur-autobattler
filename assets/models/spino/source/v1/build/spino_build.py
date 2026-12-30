"""Smooth T-Rex mesh + UVs, then bake colour / ink / normal textures.  args: tex_dir, blend, texsize, _"""
import os, time
_dir = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_dir, "trex_v2.py"), encoding="utf-8-sig").read().split("HIDE = skin_mat()")[0])
T0 = time.time(); SIZE = SCALE
def tick(m): print("STEP %5.1fs %s" % (time.time() - T0, m), flush=True)
flat = {k: glow("M_" + k, "#808080") for k in ("Hide", "Mouth", "Tooth", "Claw", "Eye", "Black")}
def ball(p, r, mat, sc=(1, 1, 1), sub=3, name="Ball", rot=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=p); o = bpy.context.object; o.scale = Vector(sc) * r; o.name = name
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(mat); o.data.shade_smooth(); return o
def prof(rows): return Loft([(x, y, (a + b) / 2, w, (a - b) / 2, (a - b) / 2, n) for x, y, a, b, w, n in rows])   # x, y, top z, bottom z, half width

body = prof([(-8.4, 0, 2.75, 2.69, .02, 2), (-7.6, 0, 2.86, 2.5, .08, 2), (-6.6, 0, 2.93, 2.42, .13, 2), (-5.4, 0, 2.97, 2.32, .2, 2), (-4.2, 0, 3.0, 2.2, .28, 2), (-3.0, 0, 3.05, 2.05, .38, 2), (-1.9, 0, 3.13, 1.88, .5, 2), (-.9, 0, 3.23, 1.72, .62, 2.05),
             (0, 0, 3.3, 1.6, .7, 2.1), (.9, 0, 3.3, 1.5, .76, 2.1), (1.7, 0, 3.2, 1.5, .73, 2.1), (2.3, 0, 3.09, 1.68, .62, 2.1), (2.8, 0, 3.08, 1.95, .46, 2.1), (3.2, 0, 3.16, 2.2, .35, 2.1), (3.6, 0, 3.24, 2.45, .28, 2.1), (3.95, 0, 3.26, 2.62, .24, 2.1), (4.2, 0, 3.2, 2.7, .2, 2.1)])
# ---- head laid out in the reference's profile coordinates (px, py), then placed in the world ----
K, TH, HX, HZ = .00149, math.radians(-4), 3.95, 3.0; sp = lambda s: 770 + s / .00149; vp = lambda v: 400 - v / .00149      # head tables below are metres along / above the head axis
def HL(px, py, y=0): u, v = (px - 770) * K, (400 - py) * K; return Vector((HX + u * math.cos(TH) - v * math.sin(TH), y, HZ + u * math.sin(TH) + v * math.cos(TH)))
AX, UPV = Vector((math.cos(TH), 0, math.sin(TH))), Vector((-math.sin(TH), 0, math.cos(TH)))
class VLoft(Loft):
    def __init__(s, rows):
        s.px = [r[0] for r in rows]; s.rows = np.array(rows, float); s.a = np.array([(*HL(p, (a + c) / 2), w, (c - a) / 2 * K, (c - a) / 2 * K, n) for p, a, c, w, n in rows]); s.n = len(rows)
    def frame(s, t): return AX, Vector((0, 1, 0)), UPV
    def t(s, px): return float(np.interp(px, s.px, range(s.n)))
    def at(s, px): return tuple(float(np.interp(px, s.px, s.rows[:, k])) for k in (3, 1, 2))      # half width, top py, bottom py
SK = [(0, .2, -.1, .2, 2.2), (.15, .25, -.115, .235, 2.4), (.32, .27, -.12, .245, 2.6), (.48, .245, -.105, .22, 2.6), (.62, .195, -.09, .18, 2.5), (.8, .155, -.07, .145, 2.5), (1.0, .135, -.065, .12, 2.5), (1.15, .122, -.08, .11, 2.4), (1.32, .112, -.058, .098, 2.4), (1.46, .116, -.08, .112, 2.4), (1.58, .108, -.09, .12, 2.4), (1.68, .075, -.08, .092, 2.3), (1.75, .02, -.05, .04, 2.1)]
skull = VLoft([(sp(s), vp(a), vp(c), w, n) for s, a, c, w, n in SK]); LIPPX = tuple((sp(s), vp(c)) for s, a, c, w, n in SK)
lip_at = lambda px: float(np.interp(px, *zip(*LIPPX)))
jaw = VLoft([(sp(s), lip_at(sp(s)) + 2, vp(v), w, 2.6) for s, v, w in ((-.03, -.28, .17), (.06, -.35, .205), (.2, -.375, .22), (.4, -.345, .2), (.6, -.295, .165), (.8, -.255, .13), (1.0, -.232, .108), (1.2, -.215, .092), (1.4, -.21, .09), (1.52, -.21, .1), (1.62, -.19, .085), (1.69, -.14, .05))])
LIP = [(p.x, p.z) for p in (HL(*q) for q in LIPPX)]
_e = HL(sp(.42), vp(.135)); EYE_AT = (_e.x, _e.z); NOSE = HL(sp(1.0), vp(.075)); MC = HL(sp(1.74), 0).x; CX = HX
def leg(sd, rows): return Loft([(x, sd * y, z, w, f, b, 2.05) for x, y, z, w, f, b in rows])
near = leg(-1, [(.0, .36, 3.35, .3, .6, .66), (-.02, .5, 2.75, .4, .69, .68), (-.1, .58, 2.22, .39, .58, .6), (-.34, .62, 1.84, .32, .47, .47), (-.78, .62, 1.5, .255, .33, .39), (-1.2, .61, 1.14, .19, .22, .27), (-1.38, .6, .78, .16, .18, .19), (-1.34, .6, .46, .2, .225, .225), (-1.17, .6, .21, .25, .2, .17)])
far = leg(1, [(.05, .36, 3.35, .3, .6, .62), (.38, .5, 2.75, .4, .66, .64), (.76, .58, 2.22, .38, .52, .54), (.88, .62, 1.84, .31, .42, .42), (.74, .62, 1.46, .25, .32, .37), (.68, .61, 1.1, .19, .22, .27), (.87, .6, .74, .16, .18, .19), (1.13, .6, .43, .2, .22, .22), (1.33, .6, .21, .25, .2, .17)])
_avg = [((p[0] + q[0]) / 2, (abs(p[1]) + abs(q[1])) / 2, *[(p[k] + q[k]) / 2 for k in range(2, 7)]) for p, q in zip(near.a.tolist(), far.a.tolist())]
near, far = (Loft([(r[0] * .92, sd * r[1] * .88, r[2] * .8, r[3] * .86, r[4] * .86, r[5] * .86, r[6]) for r in _avg]) for sd in (-1, 1))
def arm(sd): return Loft([(2.1, sd * .48, 2.28, .17, .27, .27, 2), (2.2, sd * .6, 1.98, .155, .2, .2, 2), (2.3, sd * .68, 1.72, .12, .145, .145, 2), (2.52, sd * .67, 1.52, .105, .125, .125, 2), (2.74, sd * .64, 1.33, .08, .088, .088, 2), (2.85, sd * .62, 1.21, .088, .08, .08, 2)])
back = lambda x: float(np.interp(x, (-3, -1.9, -.9, 0, .9, 1.7, 2.3), (3.05, 3.13, 3.23, 3.3, 3.3, 3.2, 3.09)))
def fin(name, xs, lo, hi, thick):      # thin upright blade between two height curves
    n, m = len(xs) - 1, 10; v = []; f = []; R = m + 1; O = (n + 1) * R
    for sd in (-1, 1):
        for x in xs:
            for j in range(m + 1): t = j / m; v.append((x, sd * thick(t), lo(x) + (hi(x) - lo(x)) * t))
    for i in range(n):
        for j in range(m): a = i * R + j; f += [(a, a + 1, a + R + 1, a + R), (O + a, O + a + R, O + a + R + 1, O + a + 1)]
    for i in range(n): a = i * R; e = a + m; f += [(a, a + R, O + a + R, O + a), (e, O + e, O + e + R, e + R)]
    for j in range(m): a = j; e = n * R + j; f += [(a, O + a, O + a + 1, a + 1), (e, e + 1, O + e + 1, O + e)]
    o = mesh(name, v, f, flat["Hide"]); recalc(o); return o
S0, S1 = -2.25, 1.6
def sail_h(x): t = min(1, max(0, (x - S0) / (S1 - S0))); return 1.72 * max(0, math.sin(math.pi * t ** 1.12)) ** .55 * (1 - .1 * math.exp(-((t - .33) / .08) ** 2)) + .022 * math.cos(x / .3 * 2 * math.pi)
sail = fin("Sail", list(np.linspace(S0, S1, 100)), lambda x: back(x) - .35, lambda x: back(x) + max(-.3, sail_h(x)), lambda t: .075 - .035 * t)
F0, F1 = -8.75, -2.9
fh = lambda x: max(0, math.sin(math.pi * min(1, max(0, (x - F0) / (F1 - F0))) ** .78)) ** 1.05
paddle = fin("Paddle", list(np.linspace(F0, F1, 90)), lambda x: 2.62 - .1 - .5 * fh(x), lambda x: 2.7 + .05 + .85 * fh(x), lambda t: .055 - .022 * abs(2 * t - 1))
H = flat["Hide"]; parts = [L.solid("s", H, 7, 36) for L in (body, skull, jaw, near, far, arm(-1), arm(1))] + [sail, paddle]
def mus(p, sc, rot=None): parts.append(ball(p, 1, H, sc, 3, rot=rot))
small = []
def chain(P, n=16):
    P = np.array(P); u = np.linspace(0, len(P) - 1, n); return [tuple(float(np.interp(q, range(len(P)), P[:, k])) for k in range(P.shape[1])) for q in u]
for sd in (-1, 1):
    mus((-1.2, sd * .34, 2.45), (1.15, .26, .4), (0, 3, sd * -3)); mus((-.02, sd * .42, 2.62), (.62, .24, .38))
    mus((.12, sd * .6, 2.04), (.42, .22, .56), (0, -7, 0)); mus((-.24, sd * .57, 2.02), (.32, .2, .5), (0, -10, 0))
    mus((.04, sd * .58, 1.29), (.26, .19, .33), (0, 32, 0)); mus((-.39, sd * .535, .87), (.12, .12, .19)); mus((.5, sd * .565, 1.56), (.17, .17, .22))
    mus((2.0, sd * .47, 2.42), (.42, .21, .5), (0, 14, 0)); mus((2.32, sd * .33, 2.02), (.42, .25, .32)); mus((3.0, sd * .2, 2.82), (.62, .17, .27), (0, -8, 0)); mus((2.24, sd * .64, 1.9), (.17, .14, .26), (0, 20, 0)); mus((2.5, sd * .665, 1.54), (.13, .125, .25), (0, -48, 0)); mus((2.72, sd * .64, 1.33), (.1, .095, .2), (0, -46, 0)); mus((2.87, sd * .62, 1.2), (.11, .115, .12))
    for s, v, y, r in chain(((.2, .2, .2, .02), (.32, .232, .215, .034), (.45, .232, .2, .037), (.56, .2, .176, .026), (.72, .16, .143, .015)), 26): mus(HL(sp(s), vp(v), sd * y), (r * 1.2, r * .95, r))      # low brow ridge
    for s, v, y, r in chain(((.32, .06, .23, .02), (.42, .042, .222, .023), (.54, .07, .195, .018)), 10): mus(HL(sp(s), vp(v), sd * y), (r * 1.2, r * .6, r * 1.1))
    mus(HL(sp(1.56), vp(-.02), sd * .07), (.13, .05, .06))      # flared snout tip that carries the rosette of teeth
    c = Vector((.075, sd * .53, .17))
    for a, ln in ((-28, .42), (0, .55), (28, .42)):
        dv = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        for q, r in ((.2, .145), (.5, .13), (.78, .115), (1.0, .088)): mus(c + dv * ln * q + Vector((0, 0, -.035 - .02 * q)), (r * 1.4, r * 1.12, r * .95))
        e = c + dv * ln; small.append(cone(e + Vector((.02, 0, -.01)), e + dv * .27 + Vector((0, 0, -.13)), .07, flat["Claw"], 12, (0, 0, .05), "ToeClaw"))
    b_ = c + Vector((-.22, sd * -.13, .06)); mus(b_, (.12, .06, .08)); small.append(cone(b_ + Vector((-.03, 0, -.02)), b_ + Vector((-.13, sd * -.05, -.13)), .038, flat["Claw"], 10, (-.02, 0, .02), "DewClaw"))
    for dy, dx, ln, r in ((-.075, .02, .34, .044), (0, .045, .23, .032), (.07, .02, .19, .028)):      # oversized thumb claw on the inside
        b_ = Vector((2.9 + dx, sd * (.62 + dy), 1.15)); mus(b_, (.046, .04, .095), (0, 20, 0)); mus(b_ + Vector((.045, 0, -.095)), (.038, .034, .06), (0, 25, 0)); q = b_ + Vector((.06, 0, -.125))
        small.append(cone(q, q + Vector((ln * .35, 0, -ln * .86)), r, flat["Claw"], 12, (ln * .22, 0, 0), "FingerClaw"))
for s, v, y, r in chain(((.5, .235, 0, .02), (.6, .25, 0, .036), (.7, .222, 0, .032), (.84, .172, 0, .02)), 16): mus(HL(sp(s), vp(v), 0), (r * 1.3, r * .6, r))      # little crest in front of the eyes
mus((.9, 0, 1.88), (1.35, .6, .37))
bpy.context.view_layer.update(); bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); sk = bpy.context.object; sk.name = "Spino_Body"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def mod(kind, **k):
    m = sk.modifiers.new("m", kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.ops.object.modifier_apply(modifier=m.name)
mod("REMESH", mode="VOXEL", voxel_size=.021); mod("SMOOTH", factor=.5, iterations=8); tick("remeshed %d faces" % len(sk.data.polygons))
dents = [((1.45, sd * .85, 2.3), .28, .04) for sd in (-1, 1)] + [((2.45, sd * .55, 2.6), .18, .03) for sd in (-1, 1)]
for sd in (-1, 1):
    dents += [(HL(sp(.425), vp(.13), sd * .24), .062, .045), (HL(sp(.78), vp(.05), sd * .17), .09, .018), (NOSE + Vector((0, sd * .12, 0)), .024, .02)]
    for i in range(60): px = sp(.02 + 1.7 * i / 59); dents.append((HL(px, lip_at(px) + 4, sd * (skull.at(px)[0] * .93)), .022, .0045))
me = sk.data; N = len(me.vertices); co = np.empty(N * 3); no = np.empty(N * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co = co.reshape(-1, 3); no = no.reshape(-1, 3); push = np.zeros(N)
for q, r, dp in dents: push -= dp * np.exp(-((co - np.array(tuple(q))) ** 2).sum(1) / (r * r))
co += no * push[:, None]; me.vertices.foreach_set("co", co.ravel()); me.update()
# clean, light game-style topology: decimate, then relax
def thin(test, budget):
    bpy.ops.object.mode_set(mode="OBJECT"); P = sk.data.polygons; sel = [bool(test(p.center)) for p in P]; tri = 2 * sum(sel); P.foreach_set("select", sel)
    bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
thin(lambda c: c.x < 3.8, 20500)
def thin_tri(test, budget):
    P = sk.data.polygons; sel = [bool(test(p.center)) for p in P]; tri = sum((len(p.vertices) - 2) for p, q in zip(P, sel) if q); P.foreach_set("select", sel); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
thin_tri(lambda c: c.x >= 3.8, 9500)
mod("SMOOTH", factor=.3, iterations=1)
sk.data.materials.clear(); sk.data.materials.append(H); sk.data.shade_smooth(); tick("body %d tris" % sum(len(p.vertices) - 2 for p in sk.data.polygons))
# mouth, teeth, eyes are separate simple pieces
def patch(L, t0, t1, a, off): o = plate(L, t0, t1, a, flat["Mouth"], off, .008, 20, 10, None, 0, "MouthLining"); o.data.shade_smooth()
UP = [(.5, .035), (.6, .045), (.7, .04), (.8, .055), (.9, .06), (.99, .065), (1.08, .075), (1.17, .06), (1.26, .04), (1.36, .045), (1.45, .075), (1.535, .095), (1.615, .08)]
for sd in (-1, 1):
    for s_, ln in UP:      # straight conical fish-catching teeth
        px = sp(s_); jw = jaw.at(min(px, sp(1.64)))[0]; sw, a, c = skull.at(px); y = max(.02, min(jw + .004, sw * .86)); p = HL(px, c - 26, sd * (y - .006))
        small.append(cone(p, p - UPV * (ln + .04) + AX * .004 + Vector((0, sd * .012, 0)), .0125 + ln * .085, flat["Tooth"], 10, AX * .003, "Tooth", 1.0))
def lid(p, r, R, keep):      # spherical cap that wraps the eyeball
    o = ball((0, 0, 0), 1, H, sub=5, name="Eyelid"); me_ = o.data; import bmesh
    bm = bmesh.new(); bm.from_mesh(me_); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context="VERTS"); bm.to_mesh(me_); bm.free(); o.scale = (r * 1.12, r, r); o.location = p; o.rotation_euler = R
    m_ = o.modifiers.new("t", "SOLIDIFY"); m_.thickness = .12; m_.offset = 1; return o
for sd in (-1, 1):
    hit, p, nor, _ = sk.ray_cast(Vector((EYE_AT[0], sd * 1.5, EYE_AT[1])), Vector((0, -sd, 0))); q = p + Vector((0, -sd * .014, 0)); look = Vector((.68, sd, .0)).normalized(); turn = (0, 0, -sd * math.degrees(math.atan(.68)))
    q = q + Vector((.004, sd * .004, 0)); ball(q - look * .004, .036, flat["Black"], sub=5, name="EyeRim"); ball(q + look * .006, .0318, flat["Eye"], sub=5, name="Eyeball"); ball(q + look * .0332, 1, flat["Black"], (.0085, .007, .0145), 5, name="Pupil", rot=turn)
for sd in (-1, 1):
    for px, py, y, ln in ((sp(1.675), vp(-.075), .066, .055), (sp(1.71), vp(-.06), .036, .05), (sp(1.725), vp(-.055), .01, .045)):
        p = HL(px - 14, py - 26, sd * y); small.append(cone(p, p - UPV * (ln + .054) + AX * .012, .019, flat["Tooth"], 12, AX * .004, "Tooth", 1.1))
# ---- UVs ----
bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode="OBJECT"); tick("uv unwrapped")

# ---- texture painting (evaluated on the surface, baked to images) ----
def pattern(g):
    xyz = g.sep(g.pos); x, z = xyz[0], xyz[2]
    def ss(v, a, b):   # clamped 0..1 ramp
        q = g.n.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"; g.put(q.inputs[0], v); q.inputs[1].default_value = a; q.inputs[2].default_value = b; return q.outputs[0]
    def wrinkle(axis, freq, stretch, wob):   # evenly spaced, wobbling, broken creases of constant width
        ph = g.op("ADD", g.op("MULTIPLY", axis, freq), g.op("MULTIPLY", g.noise(1.0, g.scl(g.pos, stretch), 2), wob * 2.2)); d = g.op("MULTIPLY", g.op("PINGPONG", g.op("ADD", ph, 40), .5), 1 / freq)
        return g.op("ADD", d, g.op("MULTIPLY", g.op("LESS_THAN", g.noise(1.0, g.scl(g.pos, (2.6, 1.2, 1.4) if axis is x else (1.4, 1.2, 2.6)), 1), .54), .2))
    lp = ramp(g.n, [((a - 3.9) / 2, (c - 2.6,) * 3 + (1,)) for a, c in LIP]); lp.color_ramp.interpolation = "LINEAR"; g.l.new(g.op("DIVIDE", g.op("SUBTRACT", x, 3.9), 2), lp.inputs[0])
    lipz = g.op("ADD", g.op("MULTIPLY", g.sep(lp.outputs[0])[0], 1), 2.6); ay = g.op("ABSOLUTE", xyz[1])
    def near(px, pz, kx=1, kz=1): return g.op("SQRT", g.op("ADD", g.op("POWER", g.op("MULTIPLY", g.op("ABSOLUTE", g.op("SUBTRACT", x, px)), kx), 2), g.op("POWER", g.op("MULTIPLY", g.op("ABSOLUTE", g.op("SUBTRACT", z, pz)), kz), 2)))
    eyed = near(EYE_AT[0], EYE_AT[1] - .02, .9, 1.05)
    head = ss(x, 3.8, 4.2); low = g.op("SUBTRACT", 1, ss(z, .9, 1.4)); fine = g.op("MAXIMUM", head, low)
    big = g.cells(8.5, g.scl(g.pos, (1, 1, 1.25)), .1); sm = g.cells(15, None, .06)
    cell = g.op("ADD", g.op("MULTIPLY", big, g.op("SUBTRACT", 1, g.op("GREATER_THAN", fine, .5))), g.op("MULTIPLY", g.op("MULTIPLY", sm, 1.6), g.op("GREATER_THAN", fine, .5)))
    fold = wrinkle(x, 7.5, (.9, .5, .75), 1.5)              # vertical hide folds
    ring = wrinkle(z, 6.0, (1.6, .6, .5), 1.1)                # rings around legs and arms
    neck = g.op("MULTIPLY", ss(x, 2.2, 2.8), g.op("SUBTRACT", 1, ss(x, 3.9, 4.05))); tail = g.op("SUBTRACT", 1, ss(x, -2.2, -.9)); limb = g.op("SUBTRACT", 1, ss(z, 1.35, 1.6))
    return dict(x=x, z=z, cell=cell, fold=fold, ring=ring, foldy=g.op("MULTIPLY", g.op("ADD", g.op("MAXIMUM", neck, tail), .3), g.op("SUBTRACT", 1, limb)), limb=limb, ss=ss, head=head, lipz=lipz, ay=ay, eyed=eyed, near=near)
def out(g, sock, kind="emit"):
    if kind == "emit": e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    else:
        b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .035; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
def m_colour():
    g = G("Bake_colour"); p = pattern(g); n1 = g.noise(1.4, None, 2); ss = p["ss"]
    c = g.mix(g.op("GREATER_THAN", g.noise(2.3, None, 3), .54), lin("#93aca4"), lin("#849f99")); jit = g.op("MULTIPLY", g.op("SUBTRACT", n1, .5), 1.1)
    c = g.mix(g.op("GREATER_THAN", g.op("ADD", g.nz, jit), .42), c, lin("#5d7f83")); c = g.mix(g.op("GREATER_THAN", g.op("ADD", g.nz, jit), .84), c, lin("#35525f"))
    st = g.op("ADD", g.noise(1.0, g.scl(g.pos, (2.9, .25, .45)), 1), g.op("MULTIPLY", g.nz, .13)); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", st, .59), g.op("SUBTRACT", 1, p["head"])), c, lin("#35525f"))
    line = g.op("ADD", g.op("MULTIPLY", ss(p["x"], 1.9, 3.7), .7), g.op("ADD", 1.98, g.op("MULTIPLY", g.op("SUBTRACT", 1, ss(p["x"], -4.5, -1.2)), .4)))
    line = g.op("SUBTRACT", line, g.op("MULTIPLY", g.op("MULTIPLY", ss(p["x"], -1.2, .9), g.op("SUBTRACT", 1, ss(p["x"], 1.5, 2.9))), .36)); under = g.op("MULTIPLY", g.op("LESS_THAN", g.op("ADD", p["z"], g.op("MULTIPLY", jit, .3)), line), g.op("LESS_THAN", g.nz, .3))
    hide = g.op("MULTIPLY", g.op("LESS_THAN", g.op("ADD", p["near"](-.5, 1.5, 1 / 1.45, .92), g.op("MULTIPLY", jit, .25)), 1), g.op("GREATER_THAN", g.op("ADD", p["ay"], g.op("MULTIPLY", jit, .1)), .5)); armz = g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", g.op("ADD", g.op("ADD", p["x"], g.op("MULTIPLY", p["z"], .6)), g.op("MULTIPLY", jit, .25)), 2.9), g.op("LESS_THAN", p["x"], 3.5)), g.op("GREATER_THAN", p["ay"], .43))
    under = g.op("MULTIPLY", g.op("MULTIPLY", under, g.op("GREATER_THAN", p["z"], 1.38)), g.op("MULTIPLY", g.op("SUBTRACT", 1, hide), g.op("SUBTRACT", 1, armz)))
    under = g.op("ADD", g.op("MULTIPLY", under, g.op("LESS_THAN", p["x"], CX)), g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], CX), g.op("LESS_THAN", g.op("ADD", p["z"], g.op("MULTIPLY", jit, .04)), g.op("SUBTRACT", p["lipz"], .1))))
    c = g.mix(under, c, lin("#e9e0c4")); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", g.noise(8), .64), .4), c, lin("#bccfc4"))
    # display colours: rust sail with dark bars and a dark rim, echoed on the tail paddle
    sl = g.op("MULTIPLY", g.op("GREATER_THAN", p["z"], g.op("ADD", 3.42, g.op("MULTIPLY", jit, .25))), g.op("LESS_THAN", p["x"], 1.75)); tx = g.op("ADD", p["x"], g.op("MULTIPLY", g.noise(1.3, None, 2), .5))
    bar = g.op("GREATER_THAN", g.op("PINGPONG", g.op("ADD", tx, 40), .36), g.op("ADD", .2, g.op("MULTIPLY", g.op("SUBTRACT", p["z"], 3.4), .05)))
    sc_ = g.mix(g.op("GREATER_THAN", g.noise(2.0, None, 3), .56), lin("#cf6a3f"), lin("#b9573a")); sc_ = g.mix(g.op("GREATER_THAN", g.op("ADD", p["z"], jit), 4.55), sc_, lin("#e0935a")); sc_ = g.mix(bar, sc_, lin("#4a3a46")); c = g.mix(sl, c, sc_)
    tf = g.op("MULTIPLY", g.op("LESS_THAN", p["x"], -3.4), g.op("GREATER_THAN", p["z"], g.op("ADD", 3.1, g.op("MULTIPLY", jit, .2)))); c = g.mix(tf, c, sc_)
    hd = g.op("GREATER_THAN", p["x"], CX); wob = g.op("MULTIPLY", g.op("SUBTRACT", g.noise(6), .5), .05)
    c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", g.op("ADD", p["eyed"], wob), .11)), c, lin("#4c6a70")); c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", g.op("ADD", p["eyed"], wob), .064)), c, lin("#2b3b45"))
    lipd = g.op("SUBTRACT", p["z"], p["lipz"]); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], CX + .04), g.op("LESS_THAN", g.op("ABSOLUTE", lipd), .009)), c, lin("#8d6660"))
    # slanted nostril slit
    u = g.op("ADD", g.op("MULTIPLY", g.op("SUBTRACT", p["x"], NOSE.x), .62), g.op("MULTIPLY", g.op("SUBTRACT", p["z"], NOSE.z), -.78)); w = g.op("ADD", g.op("MULTIPLY", g.op("SUBTRACT", p["x"], NOSE.x), .78), g.op("MULTIPLY", g.op("SUBTRACT", p["z"], NOSE.z), .62))
    e = g.op("ADD", g.op("POWER", g.op("DIVIDE", g.op("ABSOLUTE", u), .026), 2), g.op("POWER", g.op("DIVIDE", g.op("ABSOLUTE", w), .01), 2)); c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", e, 1)), c, lin("#141c22"))
    return out(g, c)
def m_ink():
    g = G("Bake_ink"); p = pattern(g)
    a = g.op("MULTIPLY", g.op("MULTIPLY", g.op("LESS_THAN", p["cell"], .02), g.op("GREATER_THAN", g.noise(1.6), .44)), .7)
    b = g.op("LESS_THAN", p["fold"], g.op("MULTIPLY", p["foldy"], .0034)); r = g.op("LESS_THAN", p["ring"], g.op("MULTIPLY", p["limb"], .0055))
    blade = g.op("MAXIMUM", g.op("MULTIPLY", g.op("GREATER_THAN", p["z"], 3.36), g.op("LESS_THAN", p["x"], 1.75)), g.op("MULTIPLY", g.op("LESS_THAN", p["x"], -3.6), g.op("MAXIMUM", g.op("GREATER_THAN", p["z"], 3.02), g.op("LESS_THAN", p["z"], 2.3))))
    spine = g.op("PINGPONG", g.op("ADD", g.op("ADD", p["x"], g.op("MULTIPLY", g.op("SUBTRACT", p["z"], 3.3), .06)), g.op("ADD", 40, g.op("MULTIPLY", g.noise(1.2, None, 1), .12))), .15)
    a = g.op("MULTIPLY", a, g.op("SUBTRACT", 1, blade)); a = g.op("MAXIMUM", a, g.op("MULTIPLY", blade, g.op("LESS_THAN", spine, .0075))); b = g.op("MULTIPLY", b, g.op("SUBTRACT", 1, blade))
    lipl = g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], CX + .02), g.op("LESS_THAN", p["x"], MC)), g.op("LESS_THAN", g.op("ABSOLUTE", g.op("SUBTRACT", p["z"], p["lipz"])), .006))
    bags = g.op("MULTIPLY", g.op("LESS_THAN", g.op("PINGPONG", g.op("ADD", p["eyed"], g.op("MULTIPLY", g.noise(4), .03)), .021), .0032), g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", p["eyed"], .06), g.op("LESS_THAN", p["eyed"], .13)), g.op("MULTIPLY", g.op("LESS_THAN", p["z"], EYE_AT[1] - .03), g.op("GREATER_THAN", p["x"], CX + .2))))
    return out(g, g.op("MAXIMUM", g.op("MAXIMUM", lipl, g.op("MULTIPLY", bags, .8)), g.op("MAXIMUM", a, g.op("MAXIMUM", b, r))))
def m_norm():
    g = G("Bake_normal"); p = pattern(g)
    s = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["cell"], 5), 1), .5)
    f = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["fold"], 18), 1), p["foldy"]); r = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["ring"], 20), 1), p["limb"])
    blade = g.op("MAXIMUM", g.op("MULTIPLY", g.op("GREATER_THAN", p["z"], 3.36), g.op("LESS_THAN", p["x"], 1.75)), g.op("MULTIPLY", g.op("LESS_THAN", p["x"], -3.6), g.op("MAXIMUM", g.op("GREATER_THAN", p["z"], 3.02), g.op("LESS_THAN", p["z"], 2.3))))
    spine = g.op("PINGPONG", g.op("ADD", g.op("ADD", p["x"], g.op("MULTIPLY", g.op("SUBTRACT", p["z"], 3.3), .06)), g.op("ADD", 40, g.op("MULTIPLY", g.noise(1.2, None, 1), .12))), .15)
    s = g.op("ADD", g.op("MULTIPLY", s, g.op("SUBTRACT", 1, blade)), g.op("MULTIPLY", blade, g.op("MULTIPLY", g.op("SUBTRACT", .15, spine), 5)))
    return out(g, g.op("ADD", s, g.op("ADD", f, r)), "bump")
S.render.engine = "CYCLES"; S.cycles.samples = 1; S.cycles.device = "CPU"; S.render.bake.margin = 12; S.view_settings.view_transform = "Standard"
os.makedirs(OUT, exist_ok=True)
for nm, mk, ty in (("colour", m_colour, "EMIT"), ("ink", m_ink, "EMIT"), ("normal", m_norm, "NORMAL")):
    m = mk(); im = bpy.data.images.new("spino_" + nm, SIZE, SIZE); im.colorspace_settings.name = "sRGB" if nm == "colour" else "Non-Color"
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t; sk.data.materials[0] = m
    bpy.ops.object.bake(type=ty); im.filepath_raw = os.path.join(OUT, "spino_%s.png" % nm); im.file_format = "PNG"; im.save(); tick("baked " + nm)
sk.data.materials[0] = H; sk.data.materials.append(flat["Mouth"]); flat["Tongue"] = glow("M_Tongue", "#808080")
un = sk.copy(); un.data = sk.data.copy(); un.name = "Uncut"; S.collection.objects.link(un)
CORNER = sp(.3); NX, NY = 60, 20; vs = []; fs_ = []
def _hit(px):
    p = HL(px, lip_at(px) + 5); h, q, _, _ = sk.ray_cast(Vector((p.x, -2, p.z)), Vector((0, 1, 0))); return -q.y if h else .05
_sx = list(range(int(sp(.28)), int(sp(1.7)), 8)); _sy = [_hit(x) for x in _sx]; surf = lambda px: min(_sy[k] for k in range(len(_sx)) if abs(_sx[k] - min(px, sp(1.69))) <= 12)      # true half width at the lip groove
def slit(px, y, up):      # razor thin at the lips, hollow inside
    jw = max(.02, surf(px) * .84 - .012); q = max(0, 1 - (y / jw) ** 2) ** .6 * min(1, max(0, (px - CORNER) / 130)) * min(1, max(0, (sp(1.62) - px) / 90))
    return HL(px, lip_at(px) + 5, y) + UPV * ((.0012 + .035 * q) if up else -(.0012 + .035 * q))
for up in (True, False):
    for i in range(NX + 1):
        px = CORNER + (sp(1.85) - CORNER) * i / NX; W = skull.at(min(px, sp(1.75)))[0] + .09
        for j in range(NY + 1): vs.append(slit(px, (W if abs(2 * j / NY - 1) == 1 else surf(px) / .9) * (2 * j / NY - 1), up))
R_ = NY + 1; O_ = (NX + 1) * R_
for i in range(NX):
    for j in range(NY): a = i * R_ + j; fs_ += [(a, a + R_, a + R_ + 1, a + 1), (O_ + a, O_ + a + 1, O_ + a + R_ + 1, O_ + a + R_)]
for i in range(NX): a = i * R_; e = a + NY; fs_ += [(a, O_ + a, O_ + a + R_, a + R_), (e, e + R_, O_ + e + R_, O_ + e)]
for j in range(NY): a = j; e = NX * R_ + j; fs_ += [(a, a + 1, O_ + a + 1, O_ + a), (e, O_ + e, O_ + e + 1, e + 1)]
cut = mesh("Cut", [tuple(v) for v in vs], fs_, flat["Mouth"]); recalc(cut)
bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk
m = sk.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = cut; m.solver = "EXACT"; m.material_mode = "TRANSFER"; bpy.ops.object.modifier_apply(modifier="cut"); bpy.data.objects.remove(cut)
import bmesh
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
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=2e-5)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
print("STEP open edges %d, mouth faces %d, slots %s" % (sum(1 for e in bm.edges if not e.is_manifold), sum(1 for f in bm.faces if f.material_index == 1), [x.name for x in sk.data.materials]))
cl = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
cv = bm.verts.layers.float.get("crease_vert") or bm.verts.layers.float.new("crease_vert")
for v in bm.verts:
    if any(f.material_index == 1 for f in v.link_faces): v[cv] = 1
for e in bm.edges:
    if len({f.material_index for f in e.link_faces}) > 1: e[cl] = 1; e.smooth = False      # crisp lip edge so the closed mouth seals
bm.to_mesh(sk.data); bm.free(); sk.data.shade_smooth()
# lower teeth and tongue live inside the closed mouth
for sd in (-1, 1):
    for px, ln in [(sp(x_), l_) for x_, l_ in ((.65, .03), (.77, .035), (.89, .035), (1.0, .04), (1.11, .035), (1.22, .035), (1.33, .035), (1.43, .045), (1.52, .05), (1.6, .045))]:
        p = HL(px, lip_at(px) + 20, sd * max(.012, surf(px) - .022)); cone(p, p + UPV * (ln + .03), .0095 + ln * .08, flat["Tooth"], 12, AX * .006, "LowTooth", 1.1)
    p = HL(sp(1.655), lip_at(sp(1.655)) + 18, sd * .022); cone(p, p + UPV * .055, .013, flat["Tooth"], 12, AX * .006, "LowTooth", 1.1)
T_ = Loft([(*HL(px, lip_at(px) + 5 + (t - .005) / K), w, t, t, 2) for px, w, t in ((px_, min(w_, surf(px_) * .62), t_) for px_, w_, t_ in [(sp(x_), *r_) for x_, *r_ in ((.36, .07, .012), (.5, .1, .02), (.8, .08, .02), (1.1, .06, .018), (1.3, .045, .014), (1.42, .025, .01), (1.47, .01, .006))])]).solid("Tongue", flat["Tongue"]); T_.data.shade_smooth()
sc = bpy.data.collections.new("Small"); S.collection.children.link(sc)
for o in [o for o in S.collection.objects if o.type == "MESH" and o is not sk]: S.collection.objects.unlink(o); sc.objects.link(o)
lo = [min(v.co[i] for v in sk.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in sk.data.vertices) for i in range(3)]
print("DIMENSIONS L %.2f W %.2f H %.2f" % tuple(b - a for a, b in zip(lo, hi)))
bpy.ops.wm.save_as_mainfile(filepath=BLEND); tick("DONE")
