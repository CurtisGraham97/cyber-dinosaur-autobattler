"""Spinosaurus v3 mesh + UVs, then bake colour / ink / normal textures.  args: tex_dir, blend, texsize, _"""
import os, time
_dir = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_dir, "trex_v2.py"), encoding="utf-8-sig").read().split("HIDE = skin_mat()")[0])
T0 = time.time(); SIZE = SCALE
def tick(m): print("STEP %5.1fs %s" % (time.time() - T0, m), flush=True)
flat = {k: glow("M_" + k, "#808080") for k in ("Hide", "Mouth", "Tooth", "Claw", "Eye", "Black", "Quill")}
def ball(p, r, mat, sc=(1, 1, 1), sub=3, name="Ball", rot=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=p); o = bpy.context.object; o.scale = Vector(sc) * r; o.name = name
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(mat); o.data.shade_smooth(); return o
def prof(rows): return Loft([(x, y, (a + b) / 2, w, (a - b) / 2, (a - b) / 2, n) for x, y, a, b, w, n in rows])   # x, y, top z, bottom z, half width

HS = 1.3      # head size
body = prof([(-8.45, 0, 1.3, 1.16, .03, 2), (-7.8, 0, 1.62, 1.2, .08, 2), (-7.0, 0, 1.8, 1.27, .13, 2), (-5.8, 0, 1.94, 1.36, .19, 2), (-4.4, 0, 2.08, 1.45, .26, 2), (-3.4, 0, 2.26, 1.5, .33, 2), (-2.4, 0, 2.6, 1.56, .43, 2), (-1.6, 0, 2.98, 1.62, .54, 2), (-.9, 0, 3.32, 1.7, .65, 2.05),
             (0, 0, 3.56, 1.82, .74, 2.1), (.9, 0, 3.66, 1.76, .81, 2.1), (1.6, 0, 3.68, 1.8, .81, 2.1), (2.2, 0, 3.67, 1.98, .73, 2.1), (2.7, 0, 3.67, 2.2, .62, 2.1), (3.2, 0, 3.72, 2.38, .52, 2.1), (3.6, 0, 3.77, 2.56, .44, 2.1), (3.85, 0, 3.76, 2.7, .39, 2.1), (4.12, 0, 3.67, 2.82, .32, 2.1)])
# ---- head laid out in the reference's profile coordinates (px, py), then placed in the world ----
K, TH, HX, HZ = .00149 * HS, math.radians(-8), 3.85, 3.37; sp = lambda s: 770 + s / .00149; vp = lambda v: 400 - v / .00149      # head tables below are metres along / above the head axis
def HL(px, py, y=0): u, v = (px - 770) * K, (400 - py) * K; return Vector((HX + u * math.cos(TH) - v * math.sin(TH), y, HZ + u * math.sin(TH) + v * math.cos(TH)))
AX, UPV = Vector((math.cos(TH), 0, math.sin(TH))), Vector((-math.sin(TH), 0, math.cos(TH)))
class VLoft(Loft):
    def __init__(s, rows):
        s.px = [r[0] for r in rows]; s.rows = np.array(rows, float); s.a = np.array([(*HL(p, (a + c) / 2), w, (c - a) / 2 * K, (c - a) / 2 * K, n) for p, a, c, w, n in rows]); s.n = len(rows)
    def frame(s, t): return AX, Vector((0, 1, 0)), UPV
    def t(s, px): return float(np.interp(px, s.px, range(s.n)))
    def at(s, px): return tuple(float(np.interp(px, s.px, s.rows[:, k])) for k in (3, 1, 2))      # half width, top py, bottom py
SK = [(0, .2, -.1, .2, 2.2), (.15, .25, -.115, .235, 2.4), (.32, .27, -.12, .245, 2.6), (.48, .245, -.105, .22, 2.6), (.62, .195, -.09, .18, 2.5), (.8, .155, -.07, .145, 2.5), (1.0, .135, -.065, .12, 2.5), (1.15, .122, -.08, .11, 2.4), (1.32, .112, -.058, .098, 2.4), (1.46, .116, -.08, .112, 2.4), (1.58, .108, -.09, .12, 2.4), (1.68, .075, -.08, .092, 2.3), (1.75, .02, -.05, .04, 2.1)]
skull = VLoft([(sp(s), vp(a), vp(c), w * HS, n) for s, a, c, w, n in SK]); LIPPX = tuple((sp(s), vp(c)) for s, a, c, w, n in SK)
lip_at = lambda px: float(np.interp(px, *zip(*LIPPX)))
jaw = VLoft([(sp(s), lip_at(sp(s)) + 2, vp(v), w * HS, 2.6) for s, v, w in ((-.03, -.28, .17), (.06, -.35, .205), (.2, -.375, .22), (.4, -.345, .2), (.6, -.295, .165), (.8, -.255, .13), (1.0, -.232, .108), (1.2, -.215, .092), (1.4, -.21, .09), (1.52, -.21, .1), (1.62, -.19, .085), (1.69, -.14, .05))])
LIP = [(p.x, p.z) for p in (HL(*q) for q in LIPPX)]
_e = HL(sp(.42), vp(.135)); EYE_AT = (_e.x, _e.z); NOSE = HL(sp(1.0), vp(.075)); MC = HL(sp(1.74), 0).x; CX = HX
def leg(sd, rows): return Loft([(x, sd * y, z, w, f, b, 2.05) for x, y, z, w, f, b in rows])
near = leg(-1, [(.0, .36, 3.35, .3, .6, .66), (-.02, .5, 2.75, .4, .69, .68), (-.1, .58, 2.22, .39, .58, .6), (-.34, .62, 1.84, .32, .47, .47), (-.78, .62, 1.5, .255, .33, .39), (-1.2, .61, 1.14, .19, .22, .27), (-1.38, .6, .78, .16, .18, .19), (-1.34, .6, .46, .2, .225, .225), (-1.17, .6, .21, .25, .2, .17)])
far = leg(1, [(.05, .36, 3.35, .3, .6, .62), (.38, .5, 2.75, .4, .66, .64), (.76, .58, 2.22, .38, .52, .54), (.88, .62, 1.84, .31, .42, .42), (.74, .62, 1.46, .25, .32, .37), (.68, .61, 1.1, .19, .22, .27), (.87, .6, .74, .16, .18, .19), (1.13, .6, .43, .2, .22, .22), (1.33, .6, .21, .25, .2, .17)])
_avg = [((p[0] + q[0]) / 2, (abs(p[1]) + abs(q[1])) / 2, *[(p[k] + q[k]) / 2 for k in range(2, 7)]) for p, q in zip(near.a.tolist(), far.a.tolist())]
near, far = (Loft([(r[0] * 1.0, sd * r[1] * 1.0, r[2] * .95, r[3] * .95, r[4] * .93, r[5] * .93, r[6]) for r in _avg]) for sd in (-1, 1))
def ta(x, y, z): return (2.2 + (x - 2.1) * 1.2, y * 1.14, 2.72 + (z - 2.28) * 1.22)      # shoulder-relative arm coordinates
def tl(x, y, z): return (x * 1.087, y * 1.136, z * 1.1875)      # leg coordinates
def arm(sd): return Loft([(*ta(x, sd * y, z), w * 1.5, a * 1.5, b * 1.5, 2) for x, y, z, w, a, b in ((2.1, .48, 2.28, .17, .27, .27), (2.2, .6, 1.98, .155, .2, .2), (2.3, .68, 1.72, .12, .145, .145), (2.52, .67, 1.52, .105, .125, .125), (2.74, .64, 1.33, .08, .088, .088), (2.85, .62, 1.21, .088, .08, .08))])
BACK = [(-8.5, 1.28), (-7.8, 1.62), (-7.0, 1.8), (-5.8, 1.94), (-4.4, 2.08), (-3.4, 2.26), (-2.4, 2.6), (-1.6, 2.98), (-.9, 3.32), (0, 3.56), (.9, 3.66), (1.6, 3.68), (2.2, 3.66), (2.7, 3.63), (3.2, 3.65)]
back = lambda x: float(np.interp(x, *zip(*BACK)))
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
S0, S1, SPC = -8.42, 2.66, .3
_TOP = [(-8.45, 1.36), (-8.0, 1.86), (-7.3, 2.26), (-6.5, 2.46), (-5.0, 2.6), (-3.4, 2.84), (-2.4, 3.16), (-1.7, 3.6), (-1.3, 4.1), (-1.05, 4.85), (-.75, 5.16), (0, 5.34), (.9, 5.34), (1.6, 5.16), (2.05, 4.82), (2.36, 4.25), (2.66, 3.6)]
_sx0 = np.linspace(S0 - .5, S1 + .5, 900); _k = np.ones(13) / 13
_sh = np.maximum(0, np.convolve(np.interp(_sx0, *zip(*_TOP)) - np.interp(_sx0, *zip(*BACK)), _k, "same"))
sail_h = lambda x: float(np.interp(x, _sx0, _sh))
SAILTOP = [(x, back(x) + sail_h(x)) for x in np.linspace(S0, S1, 30)]
def scal(x): return min(1, sail_h(x) / .35) * ((.1 + .09 * abs(math.sin(math.floor(x / SPC) * 12.9898) * 43.7 % 1)) * abs(math.sin(math.pi * x / SPC)) ** .7 - .08)      # one lobe per spine
sail = fin("Sail", list(np.linspace(S0, S1, 440)), lambda x: back(x) - min(.35, .12 + .2 * min(1, (x - S0) / 2)), lambda x: back(x) - .03 + sail_h(x) + scal(x), lambda t: .09 - .045 * t)
H = flat["Hide"]; parts = [L.solid("s", H, 7, 36) for L in (body, skull, jaw, near, far, arm(-1), arm(1))] + [sail]
def mus(p, sc, rot=None): parts.append(ball(p, 1, H, sc, 3, rot=rot))
small = []
def chain(P, n=16):
    P = np.array(P); u = np.linspace(0, len(P) - 1, n); return [tuple(float(np.interp(q, range(len(P)), P[:, k])) for k in range(P.shape[1])) for q in u]
for sd in (-1, 1):
    def lm(p, sc, rot=None): mus(tl(p[0], sd * p[1], p[2]), (sc[0] * 1.07, sc[1] * 1.1, sc[2] * 1.13), rot)
    def am(p, sc, rot=None): mus(ta(p[0], sd * p[1], p[2]), tuple(q * 1.45 for q in sc), rot)
    mus((-1.05, sd * .34, 2.5), (1.15, .29, .42), (0, -15, sd * 6)); mus((-.02, sd * .47, 2.85), (.7, .27, .45))
    lm((.12, .6, 2.04), (.42, .22, .56), (0, -7, 0)); lm((-.24, .57, 2.02), (.32, .2, .5), (0, -10, 0))
    lm((.04, .58, 1.29), (.26, .19, .33), (0, 28, 0)); lm((-.39, .535, .87), (.11, .11, .19)); lm((.5, .565, 1.56), (.16, .16, .22))
    mus((2.1, sd * .52, 2.75), (.46, .24, .58), (0, 14, 0)); mus((2.4, sd * .35, 2.45), (.45, .27, .32), (0, -20, 0)); mus((3.15, sd * .33, 3.1), (.7, .22, .4), (0, -10, 0))
    am((2.24, .64, 1.9), (.17, .14, .26), (0, 20, 0)); am((2.5, .665, 1.54), (.13, .125, .25), (0, -48, 0)); am((2.72, .64, 1.33), (.1, .095, .2), (0, -46, 0)); am((2.87, .62, 1.2), (.11, .115, .12))
    for s, v, y, r in chain(((.2, .2, .2, .02), (.32, .232, .215, .034), (.45, .232, .2, .037), (.56, .2, .176, .026), (.72, .16, .143, .015)), 26): mus(HL(sp(s), vp(v), sd * y * HS), (r * 1.2 * HS, r * .95 * HS, r * HS))      # low brow ridge
    for s, v, y, r in chain(((.32, .06, .23, .02), (.42, .042, .222, .023), (.54, .07, .195, .018)), 10): mus(HL(sp(s), vp(v), sd * y * HS), (r * 1.2 * HS, r * .6 * HS, r * 1.1 * HS))
    mus(HL(sp(1.56), vp(-.02), sd * .07 * HS), (.17, .065, .078))      # flared snout tip that carries the rosette of teeth
    F = 1.12; c = Vector((.082, sd * .6, .19))
    for a, ln in ((-28, .42), (0, .55), (28, .42)):
        dv = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)); ln *= F
        for q, r in ((.2, .145), (.5, .13), (.78, .115), (1.0, .088)): r *= F; mus(c + dv * ln * q + Vector((0, 0, (-.035 - .02 * q) * F)), (r * 1.4, r * 1.05, r * .95))
        e = c + dv * ln; small.append(cone(e + Vector((.02, 0, -.01)), e + dv * .33 + Vector((0, 0, -.17)), .086, flat["Claw"], 12, (0, 0, .06), "ToeClaw"))
    b_ = c + Vector((-.29, sd * -.17, .08)); mus(b_, (.155, .08, .1)); small.append(cone(b_ + Vector((-.04, 0, -.02)), b_ + Vector((-.17, sd * -.06, -.17)), .049, flat["Claw"], 10, (-.02, 0, .02), "DewClaw"))
    for dy, dx, ln, r in ((-.095, .02, .4, .054), (0, .06, .3, .042), (.09, .02, .25, .038)):      # long fingers, oversized thumb claw on the inside
        b_ = Vector(ta(2.9, sd * .62, 1.13)) + Vector((dx * 1.3, sd * dy * 1.25, 0)); mus(b_, (.056, .05, .125), (0, 5, 0)); mus(b_ + Vector((.045, 0, -.13)), (.047, .042, .11), (0, -22, 0)); mus(b_ + Vector((.095, 0, -.235)), (.04, .037, .075), (0, -20, 0)); q = b_ + Vector((.115, 0, -.28))
        small.append(cone(q, q + Vector((ln * .5, 0, -ln * .8)), r, flat["Claw"], 12, (ln * .22, 0, 0), "FingerClaw"))
for s, v, y, r in chain(((.5, .235, 0, .02), (.6, .25, 0, .04), (.7, .222, 0, .036), (.84, .172, 0, .02)), 16): mus(HL(sp(s), vp(v), 0), (r * 1.3 * HS, r * .6 * HS, r * HS))      # little crest in front of the eyes
mus((.95, 0, 2.18), (1.4, .66, .42))
bpy.context.view_layer.update(); bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); sk = bpy.context.object; sk.name = "Spino_Body"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def mod(kind, **k):
    m = sk.modifiers.new("m", kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.ops.object.modifier_apply(modifier=m.name)
mod("REMESH", mode="VOXEL", voxel_size=.021); mod("SMOOTH", factor=.5, iterations=8); tick("remeshed %d faces" % len(sk.data.polygons))
dents = [((1.5, sd * .86, 2.65), .3, .04) for sd in (-1, 1)] + [((2.65, sd * .6, 3.1), .2, .03) for sd in (-1, 1)]
for sd in (-1, 1):
    dents += [(HL(sp(.425), vp(.13), sd * .24 * HS), .08, .055), (HL(sp(.78), vp(.05), sd * .17 * HS), .12, .023), (NOSE + Vector((0, sd * .12 * HS, 0)), .031, .026)]
    for i in range(60): px = sp(.02 + 1.7 * i / 59); dents.append((HL(px, lip_at(px) + 4, sd * (skull.at(px)[0] * .93)), .022, .0045))
me = sk.data; N = len(me.vertices); co = np.empty(N * 3); no = np.empty(N * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co = co.reshape(-1, 3); no = no.reshape(-1, 3); push = np.zeros(N)
for q, r, dp in dents: push -= dp * np.exp(-((co - np.array(tuple(q))) ** 2).sum(1) / (r * r))
co += no * push[:, None]; me.vertices.foreach_set("co", co.ravel()); me.update()
# clean, light game-style topology: decimate, then relax
def thin(test, budget):
    bpy.ops.object.mode_set(mode="OBJECT"); P = sk.data.polygons; sel = [bool(test(p.center)) for p in P]; tri = 2 * sum(sel); P.foreach_set("select", sel)
    bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
thin(lambda c: c.x < 3.75, 25000)
def thin_tri(test, budget):
    P = sk.data.polygons; sel = [bool(test(p.center)) for p in P]; tri = sum((len(p.vertices) - 2) for p, q in zip(P, sel) if q); P.foreach_set("select", sel); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
thin_tri(lambda c: c.x >= 3.75, 9500)
mod("SMOOTH", factor=.3, iterations=1)
sk.data.materials.clear(); sk.data.materials.append(H); sk.data.shade_smooth(); tick("body %d tris" % sum(len(p.vertices) - 2 for p in sk.data.polygons))
# mouth, teeth, eyes are separate simple pieces
def patch(L, t0, t1, a, off): o = plate(L, t0, t1, a, flat["Mouth"], off, .008, 20, 10, None, 0, "MouthLining"); o.data.shade_smooth()
UP = [(.5, .035), (.6, .045), (.7, .04), (.8, .055), (.9, .06), (.99, .065), (1.08, .075), (1.17, .06), (1.26, .04), (1.36, .045), (1.45, .075), (1.535, .095), (1.615, .08)]
for sd in (-1, 1):
    for s_, ln in UP:      # straight conical fish-catching teeth
        px = sp(s_); jw = jaw.at(min(px, sp(1.64)))[0]; sw, a, c = skull.at(px); y = max(.02, min(jw + .004, sw * .86)); p = HL(px, c - 26, sd * (y - .006))
        small.append(cone(p, p - UPV * (ln + .04) * HS + AX * .004 + Vector((0, sd * .012, 0)), (.0125 + ln * .085) * HS, flat["Tooth"], 10, AX * .003, "Tooth", 1.0))
def lid(p, r, R, keep):      # spherical cap that wraps the eyeball
    o = ball((0, 0, 0), 1, H, sub=5, name="Eyelid"); me_ = o.data; import bmesh
    bm = bmesh.new(); bm.from_mesh(me_); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context="VERTS"); bm.to_mesh(me_); bm.free(); o.scale = (r * 1.12, r, r); o.location = p; o.rotation_euler = R
    m_ = o.modifiers.new("t", "SOLIDIFY"); m_.thickness = .12; m_.offset = 1; return o
for sd in (-1, 1):
    hit, p, nor, _ = sk.ray_cast(Vector((EYE_AT[0], sd * 1.5, EYE_AT[1])), Vector((0, -sd, 0))); q = p + Vector((0, -sd * .014, 0)); look = Vector((.68, sd, .0)).normalized(); turn = (0, 0, -sd * math.degrees(math.atan(.68)))
    q = q + Vector((.004, sd * .004, 0)); ball(q - look * .004, .045, flat["Black"], sub=5, name="EyeRim"); ball(q + look * .006, .0398, flat["Eye"], sub=5, name="Eyeball"); ball(q + look * .0412, 1, flat["Black"], (.0106, .008, .018), 5, name="Pupil", rot=turn)
for sd in (-1, 1):
    for px, py, y, ln in ((sp(1.675), vp(-.075), .066, .055), (sp(1.71), vp(-.06), .036, .05), (sp(1.725), vp(-.055), .01, .045)):
        p = HL(px - 14, py - 26, sd * y * HS); small.append(cone(p, p - UPV * (ln + .054) * HS + AX * .012, .0245, flat["Tooth"], 12, AX * .004, "Tooth", 1.1))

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
    LZ0 = HZ - .95; lp = ramp(g.n, [((a - HX + .05) / 2.6, (c - LZ0,) * 3 + (1,)) for a, c in LIP]); lp.color_ramp.interpolation = "LINEAR"; g.l.new(g.op("DIVIDE", g.op("SUBTRACT", x, HX - .05), 2.6), lp.inputs[0])
    lipz = g.op("ADD", g.op("MULTIPLY", g.sep(lp.outputs[0])[0], 1), LZ0); ay = g.op("ABSOLUTE", xyz[1])
    def curve(pts):      # piecewise height curve z(x)
        x0, x1 = pts[0][0], pts[-1][0]; r = ramp(g.n, [((a - x0) / (x1 - x0), (c / 8,) * 3 + (1,)) for a, c in pts]); r.color_ramp.interpolation = "LINEAR"; g.l.new(g.op("DIVIDE", g.op("SUBTRACT", x, x0), x1 - x0), r.inputs[0]); return g.op("MULTIPLY", g.sep(r.outputs[0])[0], 8)
    def near(px, pz, kx=1, kz=1): return g.op("SQRT", g.op("ADD", g.op("POWER", g.op("MULTIPLY", g.op("ABSOLUTE", g.op("SUBTRACT", x, px)), kx), 2), g.op("POWER", g.op("MULTIPLY", g.op("ABSOLUTE", g.op("SUBTRACT", z, pz)), kz), 2)))
    eyed = near(EYE_AT[0], EYE_AT[1] - .02, .9, 1.05)
    head = ss(x, HX - .1, HX + .3); low = g.op("MULTIPLY", g.op("GREATER_THAN", x, -1.4), g.op("SUBTRACT", 1, ss(z, 1.0, 1.5))); fine = g.op("MAXIMUM", head, low)
    big = g.cells(8.5, g.scl(g.pos, (1, 1, 1.25)), .1); sm = g.cells(15, None, .06)
    cell = g.op("ADD", g.op("MULTIPLY", big, g.op("SUBTRACT", 1, g.op("GREATER_THAN", fine, .5))), g.op("MULTIPLY", g.op("MULTIPLY", sm, 1.6), g.op("GREATER_THAN", fine, .5)))
    fold = wrinkle(x, 7.5, (.9, .5, .75), 1.5)              # vertical hide folds
    ring = wrinkle(z, 6.0, (1.6, .6, .5), 1.1)                # rings around legs and arms
    neck = g.op("MULTIPLY", ss(x, 2.4, 2.9), g.op("SUBTRACT", 1, ss(x, HX - .05, HX + .1))); tail = g.op("SUBTRACT", 1, ss(x, -2.2, -1.0)); limb = g.op("MULTIPLY", g.op("GREATER_THAN", x, -1.4), g.op("SUBTRACT", 1, ss(z, 1.5, 1.75)))
    bk = curve(BACK); blade = g.op("MULTIPLY", g.op("GREATER_THAN", z, g.op("ADD", bk, .03)), g.op("MULTIPLY", g.op("LESS_THAN", x, S1), g.op("GREATER_THAN", x, S0))); spine = g.op("PINGPONG", g.op("ADD", x, 40 * SPC), SPC / 2)
    return dict(curve=curve, bk=bk, blade=blade, spine=spine, x=x, z=z, cell=cell, fold=fold, ring=ring, foldy=g.op("MULTIPLY", g.op("ADD", g.op("MAXIMUM", neck, tail), .3), g.op("SUBTRACT", 1, limb)), limb=limb, ss=ss, head=head, lipz=lipz, ay=ay, eyed=eyed, near=near)
def out(g, sock, kind="emit"):
    if kind == "emit": e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    else:
        b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .035; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
def m_colour():
    g = G("Bake_colour"); p = pattern(g); n1 = g.noise(1.4, None, 2); ss = p["ss"]
    M = lambda *a: a[0] if len(a) == 1 else g.op("MULTIPLY", a[0], M(*a[1:])); A = lambda a, b: g.op("ADD", a, b); gt = lambda a, b: g.op("GREATER_THAN", a, b); lt = lambda a, b: g.op("LESS_THAN", a, b); no = lambda a: g.op("SUBTRACT", 1, a); C = p["curve"]; x, z = p["x"], p["z"]
    jit = M(g.op("SUBTRACT", n1, .5), 1.1); up = A(g.nz, jit); body_ = lt(x, HX)
    sub_ = lambda a, b: g.op("SUBTRACT", a, b); wn = lambda f, a, sc=None: M(sub_(g.noise(f, sc, 2), .5), a)
    c = g.mix(gt(g.noise(2.0, None, 3), .53), lin("#8d7356"), lin("#7b6349")); c = g.mix(gt(up, .3), c, lin("#5f4b39")); c = g.mix(gt(up, .72), c, lin("#43362d"))
    dn = sub_(p["bk"], z)      # depth below the ridge line
    tailx = lt(x, -1.2); limbs = M(lt(z, 1.72), gt(x, -1.45))
    # dark saddle hanging from the ridge
    sad = lt(A(dn, M(jit, .9)), C([(-8.5, .5), (-5, .5), (-2.4, .62), (0, .5), (2.2, .5), (3.2, .3)])); c = g.mix(M(sad, lt(x, 3.6), gt(z, 1.5)), c, lin("#3a2e28"))
    # broken amber bars down the flanks, stronger on the tail
    fl = g.op("PINGPONG", A(A(x, A(wn(1.6, .5), M(dn, .18))), 40 * SPC), SPC / 2); br = gt(g.noise(1.7, g.scl(g.pos, (.8, .6, 1.1)), 2), .47)
    c = g.mix(M(gt(fl, .1), br, lt(dn, C([(-8.5, .5), (-2.4, .7), (0, 1.0), (2.2, .95), (3.4, .5)])), gt(dn, -.05), lt(x, 3.3), no(limbs)), c, g.mix(tailx, lin("#8f6237"), lin("#b9782f")))
    line = C([(-8.45, 1.2), (-6.5, 1.5), (-4.4, 1.68), (-2.4, 1.9), (-.8, 2.1), (.5, 2.12), (1.8, 2.2), (2.6, 2.5), (3.2, 2.72), (4.1, 3.0)])
    hide = M(lt(A(p["near"](-.45, 1.75, 1 / 1.6, .8), M(jit, .25)), 1), gt(A(p["ay"], M(jit, .1)), .54)); armz = M(gt(A(A(x, M(z, .6)), M(jit, .2)), 3.42), lt(x, 3.9), lt(A(z, A(M(jit, .7), M(sub_(x, 2.2), .55))), 2.8), gt(p["ay"], .46))
    under = M(lt(A(z, M(jit, .3)), line), lt(g.nz, .35), no(limbs), no(hide), no(armz), lt(x, HX + .2)); c = g.mix(under, c, g.mix(gt(g.noise(2.6, g.scl(g.pos, (.7, 1, 1.6)), 2), .56), lin("#c9b795"), lin("#b3a081")))
    c = g.mix(M(limbs, gt(g.noise(1.0, g.scl(g.pos, (.9, .5, 3.6)), 1), .58)), c, lin("#4a3b30")); c = g.mix(M(limbs, lt(z, .42)), c, lin("#5a4839"))
    # neck and head: tawny with dark marbling
    nk = gt(A(A(x, M(jit, 1.1)), M(sub_(3.7, z), .8)), 3.15); face = M(nk, gt(z, 2.05), no(under), no(armz)); c = g.mix(face, c, g.mix(gt(g.noise(2.4, None, 2), .52), lin("#a5753f"), lin("#8b6038")))
    mar = gt(g.noise(1.0, g.scl(g.pos, (3.4, 1.4, 1.7)), 2), .56); c = g.mix(M(face, mar, gt(A(z, M(jit, .3)), C([(2.6, 3.0), (3.8, 3.2), (4.1, 3.36), (4.9, 3.22), (6.0, 3.02)]))), c, lin("#3d2f28"))
    nb = g.op("PINGPONG", A(A(x, M(z, .35)), A(40, wn(1.8, .3))), .14); c = g.mix(M(gt(nb, .068), gt(x, 2.5), lt(x, HX + .12), gt(A(z, M(jit, .8)), 3.1), no(armz)), c, lin("#352923"))
    c = g.mix(M(gt(x, HX + .5), lt(A(z, M(jit, .05)), A(p["lipz"], -.12))), c, lin("#c4a67a")); c = g.mix(M(gt(g.noise(8), .67), .3), c, lin("#c7a77a"))
    # small pale studs in a row under the ridge
    st_ = A(g.op("POWER", g.op("PINGPONG", A(x, 40), .1), 2), g.op("POWER", g.op("ABSOLUTE", sub_(dn, .3)), 2)); c = g.mix(M(lt(st_, .0011), gt(x, -5.5), lt(x, 2.3)), c, lin("#cdb58c"))
    # sail and tail crest: near black with flame shaped amber streaks between the spines
    top = C(SAILTOP); h_ = g.op("DIVIDE", sub_(z, p["bk"]), g.op("MAXIMUM", sub_(top, p["bk"]), .1)); f2 = g.op("PINGPONG", A(A(x, A(wn(1.3, .34), M(sub_(z, 3.6), -.05))), 40 * SPC), SPC / 2)
    wd = A(.074, A(M(g.op("ABSOLUTE", sub_(h_, .55)), .05), wn(2.6, .13))); sc_ = g.mix(gt(g.noise(2.4, None, 2), .54), lin("#2c2422"), lin("#3a2c27"))
    sc_ = g.mix(gt(f2, wd), sc_, lin("#b8621f")); sc_ = g.mix(gt(f2, A(wd, .018)), sc_, lin("#e08f2c")); sc_ = g.mix(M(gt(f2, A(wd, .036)), gt(A(h_, wn(2, .5)), .2)), sc_, lin("#f6c24a"))
    c = g.mix(p["blade"], c, sc_)
    tip = M(lt(A(x, M(jit, .3)), -7.55)); c = g.mix(tip, c, g.mix(gt(A(g.noise(4.5, g.scl(g.pos, (1.5, 1, .7)), 2), M(x, .12)), -.41), lin("#eab43f"), lin("#2c2422")))
    hd = g.op("GREATER_THAN", p["x"], CX); wob = g.op("MULTIPLY", g.op("SUBTRACT", g.noise(6), .5), .05)
    c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", g.op("ADD", p["eyed"], wob), .14)), c, lin("#4b392c")); c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", g.op("ADD", p["eyed"], wob), .082)), c, lin("#1e1815"))
    lipd = g.op("SUBTRACT", p["z"], p["lipz"]); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], CX + .04), g.op("LESS_THAN", g.op("ABSOLUTE", lipd), .011)), c, lin("#8d6660"))
    # slanted nostril slit
    u = g.op("ADD", g.op("MULTIPLY", g.op("SUBTRACT", p["x"], NOSE.x), .62), g.op("MULTIPLY", g.op("SUBTRACT", p["z"], NOSE.z), -.78)); w = g.op("ADD", g.op("MULTIPLY", g.op("SUBTRACT", p["x"], NOSE.x), .78), g.op("MULTIPLY", g.op("SUBTRACT", p["z"], NOSE.z), .62))
    e = g.op("ADD", g.op("POWER", g.op("DIVIDE", g.op("ABSOLUTE", u), .034), 2), g.op("POWER", g.op("DIVIDE", g.op("ABSOLUTE", w), .013), 2)); c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", e, 1)), c, lin("#141c22"))
    return out(g, c)
def m_ink():
    g = G("Bake_ink"); p = pattern(g)
    a = g.op("MULTIPLY", g.op("MULTIPLY", g.op("LESS_THAN", p["cell"], .02), g.op("GREATER_THAN", g.noise(1.6), .44)), .7)
    b = g.op("LESS_THAN", p["fold"], g.op("MULTIPLY", p["foldy"], .0034)); r = g.op("LESS_THAN", p["ring"], g.op("MULTIPLY", p["limb"], .0055))
    blade = p["blade"]; a = g.op("MULTIPLY", a, g.op("SUBTRACT", 1, blade)); a = g.op("MAXIMUM", a, g.op("MULTIPLY", blade, g.op("LESS_THAN", p["spine"], .007))); b = g.op("MULTIPLY", b, g.op("SUBTRACT", 1, blade))
    lipl = g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], CX + .02), g.op("LESS_THAN", p["x"], MC)), g.op("LESS_THAN", g.op("ABSOLUTE", g.op("SUBTRACT", p["z"], p["lipz"])), .006))
    bags = g.op("MULTIPLY", g.op("LESS_THAN", g.op("PINGPONG", g.op("ADD", p["eyed"], g.op("MULTIPLY", g.noise(4), .03)), .021), .0032), g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", p["eyed"], .078), g.op("LESS_THAN", p["eyed"], .165)), g.op("MULTIPLY", g.op("LESS_THAN", p["z"], EYE_AT[1] - .04), g.op("GREATER_THAN", p["x"], CX + .26))))
    return out(g, g.op("MAXIMUM", g.op("MAXIMUM", lipl, g.op("MULTIPLY", bags, .8)), g.op("MAXIMUM", a, g.op("MAXIMUM", b, r))))
def m_norm():
    g = G("Bake_normal"); p = pattern(g)
    s = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["cell"], 5), 1), .5)
    f = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["fold"], 18), 1), p["foldy"]); r = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["ring"], 20), 1), p["limb"])
    blade = p["blade"]; s = g.op("ADD", g.op("MULTIPLY", s, g.op("SUBTRACT", 1, blade)), g.op("MULTIPLY", blade, g.op("MULTIPLY", p["spine"], 5)))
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
        p = HL(px, lip_at(px) + 20, sd * max(.012, surf(px) - .028)); cone(p, p + UPV * (ln + .03) * HS, (.0095 + ln * .08) * HS, flat["Tooth"], 12, AX * .006, "LowTooth", 1.1)
    p = HL(sp(1.655), lip_at(sp(1.655)) + 18, sd * .028); cone(p, p + UPV * .072, .017, flat["Tooth"], 12, AX * .006, "LowTooth", 1.1)
T_ = Loft([(*HL(px, lip_at(px) + 5 + (t - .005) / K), w, t, t, 2) for px, w, t in ((px_, min(w_, surf(px_) * .62), t_) for px_, w_, t_ in [(sp(x_), *(q * HS for q in r_)) for x_, *r_ in ((.36, .07, .012), (.5, .1, .02), (.8, .08, .02), (1.1, .06, .018), (1.3, .045, .014), (1.42, .025, .01), (1.47, .01, .006))])]).solid("Tongue", flat["Tongue"]); T_.data.shade_smooth()
sc = bpy.data.collections.new("Small"); S.collection.children.link(sc)
for o in [o for o in S.collection.objects if o.type == "MESH" and o is not sk]: S.collection.objects.unlink(o); sc.objects.link(o)
lo = [min(v.co[i] for v in sk.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in sk.data.vertices) for i in range(3)]
print("DIMENSIONS L %.2f W %.2f H %.2f" % tuple(b - a for a, b in zip(lo, hi)))
bpy.ops.wm.save_as_mainfile(filepath=BLEND); tick("DONE")
