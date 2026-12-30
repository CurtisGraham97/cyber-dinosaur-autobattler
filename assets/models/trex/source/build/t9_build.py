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

body = prof([(-6.88, 0, 3.76, 3.70, .02, 2), (-6.18, 0, 3.57, 3.24, .12, 2), (-5.35, 0, 3.45, 2.97, .19, 2), (-4.53, 0, 3.39, 2.82, .26, 2), (-3.71, 0, 3.41, 2.72, .34, 2),
             (-2.88, 0, 3.49, 2.64, .43, 2), (-2.06, 0, 3.58, 2.55, .54, 2), (-1.24, 0, 3.68, 2.36, .64, 2.05), (-.4, 0, 3.79, 2.14, .72, 2.1), (.41, 0, 3.86, 2.0, .8, 2.1),
             (1.1, 0, 3.83, 1.88, .86, 2.1), (1.7, 0, 3.72, 1.83, .83, 2.1), (2.15, 0, 3.62, 1.93, .73, 2.1), (2.55, 0, 3.555, 2.12, .6, 2.1), (3.0, 0, 3.61, 2.3, .5, 2.1),
             (3.4, 0, 3.68, 2.4, .425, 2.1), (3.7, 0, 3.67, 2.48, .36, 2.1), (3.95, 0, 3.58, 2.62, .3, 2.1)])
# ---- head laid out in the reference's profile coordinates (px, py), then placed in the world ----
K, TH, HX, HZ = .00149, math.radians(-4), 3.66, 3.13
def HL(px, py, y=0): u, v = (px - 770) * K, (400 - py) * K; return Vector((HX + u * math.cos(TH) - v * math.sin(TH), y, HZ + u * math.sin(TH) + v * math.cos(TH)))
AX, UPV = Vector((math.cos(TH), 0, math.sin(TH))), Vector((-math.sin(TH), 0, math.cos(TH)))
class VLoft(Loft):
    def __init__(s, rows):
        s.px = [r[0] for r in rows]; s.rows = np.array(rows, float); s.a = np.array([(*HL(p, (a + c) / 2), w, (c - a) / 2 * K, (c - a) / 2 * K, n) for p, a, c, w, n in rows]); s.n = len(rows)
    def frame(s, t): return AX, Vector((0, 1, 0)), UPV
    def t(s, px): return float(np.interp(px, s.px, range(s.n)))
    def at(s, px): return tuple(float(np.interp(px, s.px, s.rows[:, k])) for k in (3, 1, 2))      # half width, top py, bottom py
skull = VLoft([(770, 135, 405, .33, 2.3), (850, 100, 430, .4, 2.5), (950, 98, 460, .43, 2.7), (1050, 98, 485, .42, 2.8), (1130, 112, 492, .375, 2.8), (1200, 135, 490, .315, 2.8), (1260, 152, 480, .272, 2.8),
               (1340, 152, 480, .252, 2.8), (1430, 150, 498, .248, 2.7), (1520, 156, 515, .242, 2.6), (1610, 195, 504, .22, 2.5), (1680, 255, 478, .18, 2.4), (1730, 325, 447, .13, 2.3), (1755, 380, 428, .07, 2.1)])
# deep but flat-sided jaw, narrower than the skull above it
LIPPX = ((770, 402), (850, 432), (950, 462), (1050, 487), (1130, 493), (1200, 490), (1260, 480), (1340, 480), (1430, 498), (1520, 515), (1610, 504), (1680, 478), (1750, 432))
lip_at = lambda px: float(np.interp(px, *zip(*LIPPX)))
jaw = VLoft([(px, lip_at(px) + 2, bot, w, n) for px, bot, w, n in ((745, 690, .3, 2.6), (790, 752, .355, 3.0), (860, 790, .375, 3.2), (950, 800, .37, 3.2), (1050, 782, .34, 3.1), (1150, 747, .3, 3.0), (1250, 709, .255, 2.8),
             (1350, 679, .222, 2.7), (1450, 657, .205, 2.6), (1550, 641, .188, 2.5), (1635, 620, .155, 2.4), (1690, 588, .11, 2.3), (1716, 550, .06, 2.1))])
LIP = [(p.x, p.z) for p in (HL(*q) for q in ((770, 402), (850, 432), (950, 462), (1050, 487), (1130, 493), (1200, 490), (1260, 480), (1340, 480), (1430, 498), (1520, 515), (1610, 504), (1680, 478), (1750, 432)))]
EYE_AT = (HL(1130, 222).x, HL(1130, 222).z); NOSE = HL(1662, 272); MC = HL(1748, 435).x
def leg(sd, rows): return Loft([(x, sd * y, z, w, f, b, 2.05) for x, y, z, w, f, b in rows])
near = leg(-1, [(.0, .36, 3.35, .3, .6, .66), (-.02, .5, 2.75, .4, .69, .68), (-.1, .58, 2.22, .39, .58, .6), (-.34, .62, 1.84, .32, .47, .47), (-.78, .62, 1.5, .255, .33, .39), (-1.2, .61, 1.14, .19, .22, .27), (-1.38, .6, .78, .16, .18, .19), (-1.34, .6, .46, .2, .225, .225), (-1.17, .6, .21, .25, .2, .17)])
far = leg(1, [(.05, .36, 3.35, .3, .6, .62), (.38, .5, 2.75, .4, .66, .64), (.76, .58, 2.22, .38, .52, .54), (.88, .62, 1.84, .31, .42, .42), (.74, .62, 1.46, .25, .32, .37), (.68, .61, 1.1, .19, .22, .27), (.87, .6, .74, .16, .18, .19), (1.13, .6, .43, .2, .22, .22), (1.33, .6, .21, .25, .2, .17)])
_avg = [((p[0] + q[0]) / 2, (abs(p[1]) + abs(q[1])) / 2, *[(p[k] + q[k]) / 2 for k in range(2, 7)]) for p, q in zip(near.a.tolist(), far.a.tolist())]
near, far = (Loft([(r[0], sd * r[1], *r[2:]) for r in _avg]) for sd in (-1, 1))
def arm(sd): return Loft([(2.12, sd * .58, 2.62, .15, .26, .26, 2), (2.24, sd * .69, 2.36, .125, .18, .18, 2), (2.36, sd * .73, 2.1, .09, .12, .12, 2), (2.52, sd * .73, 1.92, .078, .09, .09, 2), (2.62, sd * .7, 1.75, .07, .07, .07, 2)])
H = flat["Hide"]; parts = [L.solid("s", H, 7, 36) for L in (body, skull, jaw, near, far, arm(-1), arm(1))]
def mus(p, sc, rot=None): parts.append(ball(p, 1, H, sc, 3, rot=rot))
small = []
def chain(P, n=16):
    P = np.array(P); u = np.linspace(0, len(P) - 1, n); return [tuple(float(np.interp(q, range(len(P)), P[:, k])) for k in range(P.shape[1])) for q in u]
for sd in (-1, 1):
    n = sd < 0; kx = .1
    mus((-1.25, sd * .4, 2.95), (1.15, .3, .46), (0, 7, sd * -4)); mus((-.05, sd * .5, 3.3), (.72, .26, .42))
    mus((.12 + kx, sd * .7, 2.55), (.46, .25, .68), (0, -7, 0)); mus((-.32 + kx, sd * .66, 2.55), (.36, .24, .62), (0, -10, 0))
    mus((.04, sd * .66, 1.61), (.3, .22, .4), (0, 32, 0))
    mus((-.42, sd * .61, 1.08), (.14, .14, .24)); mus((.55, sd * .64, 1.95), (.2, .2, .26))
    mus((2.05, sd * .6, 2.85), (.42, .2, .55), (0, 14, 0)); mus((2.3, sd * .42, 2.35), (.42, .26, .32))
    mus((2.9, sd * .28, 3.2), (.65, .22, .33), (0, -3, 0)); mus((3.1, sd * .26, 2.75), (.45, .19, .26))
    # brow horn: climbs over the eye, peaks above the skull roof, drops in front, then runs down the snout
    for px, py, y, r in chain(((905, 190, .405, .028), (960, 160, .415, .042), (1020, 122, .41, .056), (1075, 92, .392, .066), (1120, 94, .37, .064), (1165, 126, .335, .054), (1205, 158, .3, .046), (1250, 178, .27, .036), (1340, 186, .243, .028), (1450, 186, .232, .026), (1540, 200, .215, .024), (1620, 245, .185, .016)), 46):
        mus(HL(px, py, sd * y), (r * 1.15, r * .95, r))
    for px, py, y, r in chain(((1010, 190, .425, .03), (1010, 260, .435, .036), (1050, 315, .425, .036), (1130, 330, .385, .034), (1205, 300, .325, .028)), 18): mus(HL(px, py, sd * y), (r * 1.2, r * .6, r * 1.2))      # soft rim under the socket
    mus(HL(1085, 112, sd * .29), (.15, .15, .062), (sd * -14, 0, 0)); mus(HL(1010, 130, sd * .27), (.2, .17, .05), (sd * -8, 0, 0)); mus(HL(1190, 158, sd * .17), (.2, .13, .035))
    mus(HL(700, 540, sd * .295), (.22, .1, .26))      # fills the hollow behind the jaw corner
    mus(HL(1470, 440, sd * .222), (.2, .04, .075), (0, 4, 0))
    c = Vector((.08, sd * .6, .17))
    for a, ln in ((-26, .42), (0, .54), (26, .42)):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        for q, r in ((.2, .15), (.5, .14), (.78, .125), (1.0, .095)): mus(c + d * ln * q + Vector((0, 0, -.035 - .02 * q)), (r * 1.4, r * 1.08, r * .95))
        e = c + d * ln; small.append(cone(e + Vector((.02, 0, -.01)), e + d * .29 + Vector((0, 0, -.14)), .078, flat["Claw"], 12, (0, 0, .06), "ToeClaw"))
    b = c + Vector((-.24, sd * -.13, .1)); mus(b, (.1, .06, .08)); small.append(cone(b + Vector((-.04, 0, -.01)), b + Vector((-.17, sd * -.02, -.13)), .04, flat["Claw"], 10, (-.02, 0, .02), "DewClaw"))
    for k in (-1, 1):
        b = Vector((2.655, sd * .69 + k * .04, 1.67)); mus(b, (.042, .036, .085)); mus(b + Vector((.02, k * .01, -.08)), (.034, .03, .055))
        small.append(cone(b + Vector((.025, k * .012, -.115)), b + Vector((.0, k * .02, -.23)), .027, flat["Claw"], 10, (.03, 0, 0), "FingerClaw"))
mus((1.1, 0, 2.2), (1.3, .7, .37))
bpy.context.view_layer.update(); bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); sk = bpy.context.object; sk.name = "TRex_Body"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def mod(kind, **k):
    m = sk.modifiers.new("m", kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.ops.object.modifier_apply(modifier=m.name)
mod("REMESH", mode="VOXEL", voxel_size=.021); mod("SMOOTH", factor=.5, iterations=8); tick("remeshed %d faces" % len(sk.data.polygons))
dents = [((1.55, sd * .9, 2.55), .3, .05) for sd in (-1, 1)] + [((2.5, sd * .62, 2.95), .2, .04) for sd in (-1, 1)]
for sd in (-1, 1):
    dents += [(HL(1132, 228, sd * .41), .1, .085), (HL(1318, 300, sd * .27), .1, .032), (NOSE + Vector((0, sd * .19, 0)), .03, .035), (HL(1250, 235, sd * .29), .06, .02)]
    for i in range(46): px = 775 + 965 * i / 45; dents.append((HL(px, lip_at(px) + 4, sd * (skull.at(px)[0] * .93)), .027, .02 if px < 1290 else .009))     # closed lip crease
    dents += [(HL(716, 625, sd * .35), .1, -.018), (HL(710, 695, sd * .33), .1, -.02)]                                                       # crease where jaw meets neck
me = sk.data; N = len(me.vertices); co = np.empty(N * 3); no = np.empty(N * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co = co.reshape(-1, 3); no = no.reshape(-1, 3); push = np.zeros(N)
for q, r, dp in dents: push -= dp * np.exp(-((co - np.array(tuple(q))) ** 2).sum(1) / (r * r))
co += no * push[:, None]; me.vertices.foreach_set("co", co.ravel()); me.update()
# clean, light game-style topology: decimate, then relax
def thin(test, budget):
    bpy.ops.object.mode_set(mode="OBJECT"); P = sk.data.polygons; sel = [bool(test(p.center)) for p in P]; tri = 2 * sum(sel); P.foreach_set("select", sel)
    bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
thin(lambda c: c.x < 3.5, 20000)
def thin_tri(test, budget):
    P = sk.data.polygons; sel = [bool(test(p.center)) for p in P]; tri = sum((len(p.vertices) - 2) for p, q in zip(P, sel) if q); P.foreach_set("select", sel); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
thin_tri(lambda c: c.x >= 3.5, 20000)
mod("SMOOTH", factor=.3, iterations=1)
sk.data.materials.clear(); sk.data.materials.append(H); sk.data.shade_smooth(); tick("body %d tris" % sum(len(p.vertices) - 2 for p in sk.data.polygons))
# mouth, teeth, eyes are separate simple pieces
def patch(L, t0, t1, a, off): o = plate(L, t0, t1, a, flat["Mouth"], off, .008, 20, 10, None, 0, "MouthLining"); o.data.shade_smooth()
UP = [(1396, .055), (1452, .125), (1510, .085), (1566, .135), (1622, .07), (1676, .09)]
for sd in (-1, 1):
    for px, ln in UP:      # upper teeth hang just outside the closed lower jaw
        jw = jaw.at(min(px, 1700))[0]; sw, a, c = skull.at(px); y = min(jw + .004, sw * .84); p = HL(px, c - 44, sd * (y - .008))
        small.append(cone(p, p - UPV * (ln + .066) - AX * .022 + Vector((0, sd * .02, 0)), .02 + ln * .085, flat["Tooth"], 12, AX * .012, "Tooth", 1.2))
def lid(p, r, R, keep):      # spherical cap that wraps the eyeball
    o = ball((0, 0, 0), 1, H, sub=5, name="Eyelid"); me_ = o.data; import bmesh
    bm = bmesh.new(); bm.from_mesh(me_); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context="VERTS"); bm.to_mesh(me_); bm.free(); o.scale = (r * 1.12, r, r); o.location = p; o.rotation_euler = R
    m_ = o.modifiers.new("t", "SOLIDIFY"); m_.thickness = .12; m_.offset = 1; return o
for sd in (-1, 1):
    hit, p, nor, _ = sk.ray_cast(Vector((EYE_AT[0], sd * 1.5, EYE_AT[1])), Vector((0, -sd, 0))); q = p + Vector((0, -sd * .02, 0)); look = Vector((.68, sd, .0)).normalized(); turn = (0, 0, -sd * math.degrees(math.atan(.68)))
    q = q + Vector((.004, sd * .004, 0)); ball(q - look * .004, .047, flat["Black"], sub=5, name="EyeRim"); ball(q + look * .008, .0415, flat["Eye"], sub=5, name="Eyeball"); ball(q + look * .0435, 1, flat["Black"], (.0125, .009, .0175), 5, name="Pupil", rot=turn)
for sd in (-1, 1):
    for px, py, y, ln in ((1722, 436, .092, .06), (1738, 428, .05, .055), (1743, 425, .014, .05)):
        p = HL(px - 14, py - 26, sd * y); small.append(cone(p, p - UPV * (ln + .054) + AX * .012, .026, flat["Tooth"], 12, AX * .006, "Tooth", 1.1))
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
    lp = ramp(g.n, [((a - 3.6) / 1.6, ((c - 2.4) / .8,) * 3 + (1,)) for a, c in LIP]); lp.color_ramp.interpolation = "LINEAR"; g.l.new(g.op("DIVIDE", g.op("SUBTRACT", x, 3.6), 1.6), lp.inputs[0])
    lipz = g.op("ADD", g.op("MULTIPLY", g.sep(lp.outputs[0])[0], .8), 2.4); ay = g.op("ABSOLUTE", xyz[1])
    def near(px, pz, kx=1, kz=1): return g.op("SQRT", g.op("ADD", g.op("POWER", g.op("MULTIPLY", g.op("ABSOLUTE", g.op("SUBTRACT", x, px)), kx), 2), g.op("POWER", g.op("MULTIPLY", g.op("ABSOLUTE", g.op("SUBTRACT", z, pz)), kz), 2)))
    eyed = near(EYE_AT[0], EYE_AT[1] - .02, .9, 1.05)
    head = ss(x, 3.7, 4.1); low = g.op("SUBTRACT", 1, ss(z, 1.2, 1.9)); fine = g.op("MAXIMUM", head, low)
    big = g.cells(8.5, g.scl(g.pos, (1, 1, 1.25)), .1); sm = g.cells(15, None, .06)
    cell = g.op("ADD", g.op("MULTIPLY", big, g.op("SUBTRACT", 1, g.op("GREATER_THAN", fine, .5))), g.op("MULTIPLY", g.op("MULTIPLY", sm, 1.6), g.op("GREATER_THAN", fine, .5)))
    fold = wrinkle(x, 7.5, (.9, .5, .75), 1.5)              # vertical hide folds
    ring = wrinkle(z, 6.0, (1.6, .6, .5), 1.1)                # rings around legs and arms
    neck = g.op("MULTIPLY", ss(x, 2.2, 2.8), g.op("SUBTRACT", 1, ss(x, 3.68, 3.85))); tail = g.op("SUBTRACT", 1, ss(x, -2.2, -.9)); limb = g.op("SUBTRACT", 1, ss(z, 1.75, 2.1))
    return dict(x=x, z=z, cell=cell, fold=fold, ring=ring, foldy=g.op("MULTIPLY", g.op("ADD", g.op("MAXIMUM", neck, tail), .3), g.op("SUBTRACT", 1, limb)), limb=limb, ss=ss, head=head, lipz=lipz, ay=ay, eyed=eyed, near=near)
def out(g, sock, kind="emit"):
    if kind == "emit": e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    else:
        b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .035; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
def m_colour():
    g = G("Bake_colour"); p = pattern(g); n1 = g.noise(1.4, None, 2)
    c = g.mix(g.op("GREATER_THAN", g.noise(2.3, None, 3), .54), lin("#c9a67a"), lin("#bd986c"))
    jit = g.op("MULTIPLY", g.op("SUBTRACT", n1, .5), 1.1)
    c = g.mix(g.op("GREATER_THAN", g.op("ADD", g.nz, jit), .5), c, lin("#94704f")); c = g.mix(g.op("GREATER_THAN", g.op("ADD", g.nz, jit), .86), c, lin("#69493a"))        # darker back
    st = g.op("ADD", g.noise(1.0, g.scl(g.pos, (2.5, .25, .4)), 1), g.op("MULTIPLY", g.nz, .15)); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", st, .6), g.op("SUBTRACT", 1, p["head"])), c, lin("#69493a"))
    # pale throat, belly and tail underside following the body line
    line = g.op("ADD", g.op("MULTIPLY", p["ss"](p["x"], 1.8, 3.4), .34), g.op("ADD", 2.36, g.op("MULTIPLY", g.op("SUBTRACT", 1, p["ss"](p["x"], -4.5, -1.2)), .68)))
    under = g.op("MULTIPLY", g.op("LESS_THAN", g.op("ADD", p["z"], g.op("MULTIPLY", jit, g.op("MULTIPLY", .28, g.op("SUBTRACT", 1, p["ss"](p["x"], 3.1, 3.6))))), g.op("ADD", line, 0)), g.op("LESS_THAN", g.nz, .3))
    hip = g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], -2.0), g.op("LESS_THAN", p["x"], 1.0)); hide = g.op("MULTIPLY", hip, g.op("GREATER_THAN", p["ay"], g.op("ADD", .56, g.op("MULTIPLY", p["ss"](g.op("ADD", p["x"], g.op("MULTIPLY", jit, .5)), .45, 1.0), .4))))
    armz = g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], 1.9), g.op("LESS_THAN", p["x"], 3.15)), g.op("GREATER_THAN", p["ay"], .47))
    under = g.op("MULTIPLY", g.op("MULTIPLY", under, g.op("GREATER_THAN", p["z"], 1.78)), g.op("MULTIPLY", g.op("SUBTRACT", 1, hide), g.op("SUBTRACT", 1, armz)))
    under = g.op("ADD", g.op("MULTIPLY", under, g.op("LESS_THAN", p["x"], 3.6)), g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], 3.6), g.op("MULTIPLY", g.op("LESS_THAN", p["z"], g.op("SUBTRACT", p["lipz"], .12)), g.op("LESS_THAN", g.op("ADD", g.nz, g.op("MULTIPLY", jit, .5)), -.12))))
    under = g.op("MULTIPLY", under, g.op("MAXIMUM", g.op("LESS_THAN", p["x"], 3.6), g.op("LESS_THAN", p["z"], g.op("ADD", 2.69, g.op("MULTIPLY", p["ss"](p["x"], 3.72, 4.3), .6)))))      # no pale blotch at the jaw corner
    c = g.mix(under, c, lin("#efdfbd"))
    c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", g.noise(8), .64), .4), c, lin("#dfc096"))
    hd = g.op("GREATER_THAN", p["x"], 3.6); wob = g.op("MULTIPLY", g.op("SUBTRACT", g.noise(6), .5), .06)
    c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", g.op("ADD", p["eyed"], wob), .155)), c, lin("#8a664b")); c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", g.op("ADD", p["eyed"], wob), .092)), c, lin("#553c33"))
    lipd = g.op("SUBTRACT", p["z"], p["lipz"]); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], 3.67), g.op("LESS_THAN", g.op("ABSOLUTE", lipd), .013)), c, lin("#b0765f"))
    # slanted nostril slit
    u = g.op("ADD", g.op("MULTIPLY", g.op("SUBTRACT", p["x"], NOSE.x), .62), g.op("MULTIPLY", g.op("SUBTRACT", p["z"], NOSE.z), -.78)); w = g.op("ADD", g.op("MULTIPLY", g.op("SUBTRACT", p["x"], NOSE.x), .78), g.op("MULTIPLY", g.op("SUBTRACT", p["z"], NOSE.z), .62))
    e = g.op("ADD", g.op("POWER", g.op("DIVIDE", g.op("ABSOLUTE", u), .034), 2), g.op("POWER", g.op("DIVIDE", g.op("ABSOLUTE", w), .013), 2)); c = g.mix(g.op("MULTIPLY", hd, g.op("LESS_THAN", e, 1)), c, lin("#2a1613"))
    return out(g, c)
def m_ink():
    g = G("Bake_ink"); p = pattern(g)
    a = g.op("MULTIPLY", g.op("MULTIPLY", g.op("LESS_THAN", p["cell"], .02), g.op("GREATER_THAN", g.noise(1.6), .44)), .7)
    b = g.op("LESS_THAN", p["fold"], g.op("MULTIPLY", p["foldy"], .0034)); r = g.op("LESS_THAN", p["ring"], g.op("MULTIPLY", p["limb"], .0055))
    lipl = g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", p["x"], 3.67), g.op("LESS_THAN", p["x"], MC)), g.op("LESS_THAN", g.op("ABSOLUTE", g.op("SUBTRACT", p["z"], p["lipz"])), .009))
    bags = g.op("MULTIPLY", g.op("LESS_THAN", g.op("PINGPONG", g.op("ADD", p["eyed"], g.op("MULTIPLY", g.noise(4), .03)), .021), .0032), g.op("MULTIPLY", g.op("MULTIPLY", g.op("GREATER_THAN", p["eyed"], .085), g.op("LESS_THAN", p["eyed"], .2)), g.op("MULTIPLY", g.op("LESS_THAN", p["z"], 3.24), g.op("GREATER_THAN", p["x"], 3.9))))
    return out(g, g.op("MAXIMUM", g.op("MAXIMUM", lipl, g.op("MULTIPLY", bags, .8)), g.op("MAXIMUM", a, g.op("MAXIMUM", b, r))))
def m_norm():
    g = G("Bake_normal"); p = pattern(g)
    s = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["cell"], 5), 1), .5)
    f = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["fold"], 18), 1), p["foldy"]); r = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", p["ring"], 20), 1), p["limb"])
    return out(g, g.op("ADD", s, g.op("ADD", f, r)), "bump")
S.render.engine = "CYCLES"; S.cycles.samples = 1; S.cycles.device = "CPU"; S.render.bake.margin = 12; S.view_settings.view_transform = "Standard"
os.makedirs(OUT, exist_ok=True)
for nm, mk, ty in (("colour", m_colour, "EMIT"), ("ink", m_ink, "EMIT"), ("normal", m_norm, "NORMAL")):
    m = mk(); im = bpy.data.images.new("trex_" + nm, SIZE, SIZE); im.colorspace_settings.name = "sRGB" if nm == "colour" else "Non-Color"
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t; sk.data.materials[0] = m
    bpy.ops.object.bake(type=ty); im.filepath_raw = os.path.join(OUT, "trex_%s.png" % nm); im.file_format = "PNG"; im.save(); tick("baked " + nm)
sk.data.materials[0] = H; sk.data.materials.append(flat["Mouth"]); flat["Tongue"] = glow("M_Tongue", "#808080")
un = sk.copy(); un.data = sk.data.copy(); un.name = "Uncut"; S.collection.objects.link(un)
CORNER = 905; NX, NY = 60, 20; vs = []; fs_ = []
def _hit(px):
    p = HL(px, lip_at(px) + 5); h, q, _, _ = sk.ray_cast(Vector((p.x, -2, p.z)), Vector((0, 1, 0))); return -q.y if h else .05
_sx = list(range(890, 1720, 10)); _sy = [_hit(x) for x in _sx]; surf = lambda px: min(_sy[k] for k in range(len(_sx)) if abs(_sx[k] - min(px, 1710)) <= 16)      # true half width at the lip groove
def slit(px, y, up):      # razor thin at the lips, hollow inside
    jw = max(.02, surf(px) * .84 - .012); q = max(0, 1 - (y / jw) ** 2) ** .6 * min(1, max(0, (px - CORNER) / 130)) * min(1, max(0, (1660 - px) / 90))
    return HL(px, lip_at(px) + 5, y) + UPV * ((.0012 + .055 * q) if up else -(.0012 + .05 * q))
for up in (True, False):
    for i in range(NX + 1):
        px = CORNER + (1800 - CORNER) * i / NX; W = skull.at(min(px, 1755))[0] + .09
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
    for px, ln in ((1424, .05), (1481, .075), (1538, .06), (1594, .075), (1648, .05), (1688, .045)):
        p = HL(px, lip_at(px) + 26, sd * (surf(px) - .03)); cone(p, p + UPV * (ln + .034) - AX * .012, .017 + ln * .08, flat["Tooth"], 12, AX * .006, "LowTooth", 1.1)
    p = HL(1702, lip_at(1702) + 22, sd * .025); cone(p, p + UPV * .06, .018, flat["Tooth"], 12, AX * .006, "LowTooth", 1.1)
T_ = Loft([(*HL(px, lip_at(px) + 5 + (t - .005) / K), w, t, t, 2) for px, w, t in ((px_, min(w_, surf(px_) * .62), t_) for px_, w_, t_ in ((960, .09, .02), (1050, .13, .032), (1200, .115, .032), (1380, .095, .03), (1500, .08, .026), (1570, .05, .018), (1600, .015, .008)))]).solid("Tongue", flat["Tongue"]); T_.data.shade_smooth()
sc = bpy.data.collections.new("Small"); S.collection.children.link(sc)
for o in [o for o in S.collection.objects if o.type == "MESH" and o is not sk]: S.collection.objects.unlink(o); sc.objects.link(o)
lo = [min(v.co[i] for v in sk.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in sk.data.vertices) for i in range(3)]
print("DIMENSIONS L %.2f W %.2f H %.2f" % tuple(b - a for a, b in zip(lo, hi)))
bpy.ops.wm.save_as_mainfile(filepath=BLEND); tick("DONE")
