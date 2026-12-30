import os, sys
_here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_here, "trex_concept.py"), encoding="utf-8-sig").read().split("# ---------- anatomy ----------")[0])
from mathutils import noise as mn

# ---------- inked materials ----------
class G:
    def __init__(s, name):
        s.m, s.n, s.l = new_mat(name); s.geo = s.n.new("ShaderNodeNewGeometry")
        s.pos, s.nrm = s.geo.outputs["Position"], s.geo.outputs["Normal"]
        s.nz = s.sep(s.nrm)[2]
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.l.new(v, sock)
        else: sock.default_value = v
    def sep(s, v):
        q = s.n.new("ShaderNodeSeparateXYZ"); s.l.new(v, q.inputs[0]); return q.outputs
    def op(s, o, a, b=0, c=None):
        q = s.n.new("ShaderNodeMath"); q.operation = o; s.put(q.inputs[0], a); s.put(q.inputs[1], b)
        if c is not None: s.put(q.inputs[2], c)
        return q.outputs[0]
    def scl(s, v, k):
        q = s.n.new("ShaderNodeVectorMath"); q.operation = "MULTIPLY"; s.l.new(v, q.inputs[0]); q.inputs[1].default_value = k; return q.outputs[0]
    def noise(s, k, v=None, det=2):
        q = s.n.new("ShaderNodeTexNoise"); s.l.new(v or s.pos, q.inputs["Vector"]); q.inputs["Scale"].default_value = k; q.inputs["Detail"].default_value = det; return q.outputs[0]
    def cells(s, k, v=None, warp=.0):
        v = v or s.pos
        if warp:
            q = s.n.new("ShaderNodeTexNoise"); s.l.new(v, q.inputs["Vector"]); q.inputs["Scale"].default_value = 2.5
            col = q.outputs[1]; a = s.n.new("ShaderNodeVectorMath"); a.operation = "MULTIPLY_ADD"; s.l.new(col, a.inputs[0]); a.inputs[1].default_value = (warp,) * 3; s.l.new(v, a.inputs[2]); v = a.outputs[0]
        q = s.n.new("ShaderNodeTexVoronoi"); q.feature = "DISTANCE_TO_EDGE"; s.l.new(v, q.inputs["Vector"]); q.inputs["Scale"].default_value = k; return q.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        q = s.n.new("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = mode; s.put(q.inputs[0], f); s.put(q.inputs[6], a); s.put(q.inputs[7], b); return q.outputs[2]
    def shade(s, height=None, strength=.5, dist=.05, jitter=.12, jk=3):
        d = s.n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
        if height is not None:
            b = s.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = strength; b.inputs["Distance"].default_value = dist; s.l.new(height, b.inputs["Height"]); s.l.new(b.outputs[0], d.inputs["Normal"])
        t = s.n.new("ShaderNodeShaderToRGB"); s.l.new(d.outputs[0], t.inputs[0])
        v = s.op("DIVIDE", t.outputs[0], 1.15)
        return s.op("ADD", v, s.op("MULTIPLY", s.op("SUBTRACT", s.noise(jk), .5), jitter))
    def finish(s, base, v, ink=None, tints=("#3b3550", "#8b8190", "#cfc8c4", "#ffffff"), stops=(.1, .42, .84), blue=1.0, rim=True):
        r = ramp(s.n, [(0, lin(tints[0])), (stops[0], lin(tints[1])), (stops[1], lin(tints[2])), (stops[2], lin(tints[3]))]); s.l.new(v, r.inputs[0])
        c = s.mix(1.0, base, r.outputs[0], "MULTIPLY")
        if rim:
            lw = s.n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5
            q = s.n.new("ShaderNodeVectorMath"); q.operation = "DOT_PRODUCT"; s.l.new(s.nrm, q.inputs[0]); q.inputs[1].default_value = Vector((-.6, .5, .6)).normalized()
            c = s.mix(s.op("MULTIPLY", s.op("GREATER_THAN", s.op("MULTIPLY", q.outputs["Value"], lw.outputs["Facing"]), .5), .55), c, lin("#a9c6d8"))
        if blue:   # hard-edged plasma bounce light from the mouth
            q = s.n.new("ShaderNodeVectorMath"); q.operation = "SUBTRACT"; q.inputs[0].default_value = FIRE; s.l.new(s.pos, q.inputs[1])
            ln = s.n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; s.l.new(q.outputs[0], ln.inputs[0])
            nn = s.n.new("ShaderNodeVectorMath"); nn.operation = "NORMALIZE"; s.l.new(q.outputs[0], nn.inputs[0])
            dt = s.n.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; s.l.new(nn.outputs[0], dt.inputs[0]); s.l.new(s.nrm, dt.inputs[1])
            e = s.op("SUBTRACT", s.op("MULTIPLY", dt.outputs["Value"], 1.2), s.op("MULTIPLY", ln.outputs["Value"], .36))
            c = s.mix(s.op("MULTIPLY", s.op("GREATER_THAN", e, .12), .55 * blue), c, lin("#3fa2ff"))
        if ink is not None: c = s.mix(ink, c, lin("#120d10"))
        em = s.n.new("ShaderNodeEmission"); s.l.new(c, em.inputs[0]); o = s.n.new("ShaderNodeOutputMaterial"); s.l.new(em.outputs[0], o.inputs[0]); return s.m

FIRE = Vector((6.7, 0, 4.1))

def skin_mat():
    g = G("Hide")
    big, small = g.cells(5.2, warp=.12), g.cells(13, warp=.08)
    sel = g.op("GREATER_THAN", g.noise(1.1), .5)
    wr = g.op("ABSOLUTE", g.op("SUBTRACT", g.noise(2.2, g.scl(g.pos, (1.6, 1, .45)), 3), .5))
    h = g.op("ADD", g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", big, 5), 1), .45), g.op("ADD", g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", small, 8), 1), .4), g.op("MINIMUM", g.op("MULTIPLY", wr, 9), 1)))
    v = g.shade(h, .55, .06)
    c = g.mix(g.op("GREATER_THAN", g.noise(1.5), .53), lin("#ad9371"), lin("#988062"))
    under = g.op("LESS_THAN", g.op("ADD", g.nz, g.op("MULTIPLY", g.op("SUBTRACT", g.noise(2.4), .5), .7)), -.3)
    st = g.noise(1.9, g.scl(g.pos, (1.5, .25, .4)), 2)
    top = g.op("ADD", st, g.op("MULTIPLY", g.nz, .13))
    c = g.mix(g.op("GREATER_THAN", top, .585), c, lin("#655040"))
    c = g.mix(under, c, lin("#d6c29b"))
    fleck = g.op("GREATER_THAN", g.noise(9), .66); c = g.mix(g.op("MULTIPLY", fleck, .5), c, lin("#d8c39c"))
    dark = g.op("LESS_THAN", v, .8)
    ink = g.op("MAXIMUM", g.op("MULTIPLY", g.op("LESS_THAN", g.op("ADD", small, g.op("MULTIPLY", g.op("SUBTRACT", 1, sel), .2)), .008), dark), g.op("LESS_THAN", g.op("ADD", wr, g.op("MULTIPLY", v, .012)), .013))
    return g.finish(c, v, g.op("MULTIPLY", ink, .82))

def metal(name, col, wear, amt=.63, **k):
    g = G(name)
    v = g.shade(None, jitter=.05, jk=6)
    sc = g.noise(5, g.scl(g.pos, (1, 2.2, 5)), 4)
    c = g.mix(g.op("GREATER_THAN", sc, amt), lin(col), lin(wear))
    dirt = g.op("LESS_THAN", g.noise(3.3, None, 4), .37); c = g.mix(g.op("MULTIPLY", dirt, .45), c, lin("#1b191f"))
    return g.finish(c, v, None, tints=("#4a4a6a", "#8c8ea6", "#c5c8d2", "#ffffff"), **k)

def rock_mat(name, a, b, moss=.62, moss_c="#6f8240", crack=1.1, blue=0):
    g = G(name)
    cr = g.cells(crack, warp=.5); fine = g.noise(7, None, 4)
    v = g.shade(g.op("ADD", g.op("MINIMUM", g.op("MULTIPLY", cr, 12), 1), fine), .5, .07, .16)
    c = g.mix(g.op("GREATER_THAN", g.noise(.9), .5), lin(a), lin(b)); c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", fine, .6), .12), c, lin("#d8cfae"))
    if moss: c = g.mix(g.op("GREATER_THAN", g.op("ADD", g.op("MULTIPLY", g.nz, .3), g.noise(1.3, None, 5)), moss + .16), c, lin(moss_c))
    ink = g.op("LESS_THAN", g.op("ADD", cr, g.op("MULTIPLY", g.noise(1.7), .05)), .033)
    return g.finish(c, v, g.op("MULTIPLY", ink, .7), blue=blue, rim=False)

def halo(name, c, k, pw=2.5):
    m, n, l = new_mat(name); m.surface_render_method = "BLENDED"
    lw = n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5
    a = n.new("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[0].default_value = 1; l.new(lw.outputs["Facing"], a.inputs[1])
    p = n.new("ShaderNodeMath"); p.operation = "POWER"; l.new(a.outputs[0], p.inputs[0]); p.inputs[1].default_value = pw
    q = n.new("ShaderNodeMath"); q.operation = "MULTIPLY"; l.new(p.outputs[0], q.inputs[0]); q.inputs[1].default_value = k
    t = n.new("ShaderNodeBsdfTransparent"); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = lin(c)
    x = n.new("ShaderNodeMixShader"); l.new(q.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2])
    o = n.new("ShaderNodeOutputMaterial"); l.new(x.outputs[0], o.inputs[0]); m.use_backface_culling = True; return m

HIDE = skin_mat()
GUN = metal("Gunmetal", "#525966", "#8e96a2", .7)
DARK = metal("DarkFrame", "#2c3038", "#5a606b", .72)
ORG = metal("OrangePlate", "#f08a1d", "#b5651a", .68)
BLADE = metal("BladeSteel", "#c3d2e2", "#ffffff", .6)
MOUTH = toon("Mouth", "#22080c", "#5e1a22", "#98343a", rim=None)
TOOTH = toon("Tooth", "#8f8168", "#d9caa0", "#fff4d4", rim=None)
CLAW = toon("Claw", "#15120f", "#3a322b", "#7d7061", rim=None)
BLUE = glow("Plasma", "#2f9dff", 1.5); CORE = glow("PlasmaCore", "#e4faff", 1.5); SKY = glow("PlasmaMid", "#6fd0ff", 1.3); EYE = glow("Eye", "#ffb21f", 1.4); BLK = glow("Black", "#0a0709")
HALO = halo("Halo", "#4aa4ff", .3, 1.8)
fx = []
def ball(p, r, mat, sc=(1, 1, 1), sub=4, name="Ball"):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=p); o = bpy.context.object
    o.scale = Vector(sc) * r; o.name = name; o.data.materials.append(mat); o.data.shade_smooth(); return o
def aura(p, r, sc=(1, 1, 1)):
    o = ball(p, r, HALO, sc, 4, "Aura"); o.visible_shadow = False; fx.append(o)

# ---------- realistic anatomy ----------
body = Loft([
    (-7.1, 1.9, 3.75, .04, .04, .04, 2), (-6.1, 1.15, 3.45, .16, .18, .19, 2), (-4.9, .5, 3.3, .32, .37, .4, 2), (-3.6, .12, 3.35, .52, .58, .66, 2),
    (-2.2, 0, 3.55, .76, .82, .98, 2.1), (-.8, 0, 3.75, .98, 1.02, 1.12, 2.1), (.6, 0, 3.85, 1.1, 1.1, 1.25, 2.15), (1.8, 0, 3.9, 1.08, 1.1, 1.22, 2.1),
    (2.7, 0, 4.12, .86, .98, 1.0, 2.1), (3.4, 0, 4.5, .7, .82, .82, 2.1), (4.1, 0, 4.85, .62, .62, .6, 2.2)])
PH, HO = math.radians(-9), Vector((3.95, 0, 4.95))
def hp(l, z=0, y=0, p=PH): return Vector((HO.x + l * math.cos(p) - z * math.sin(p), y, HO.z + l * math.sin(p) + z * math.cos(p)))
def sec(l, z, w, u, d, n): return (*hp(l, z), w, u, d, n)
skull = Loft([sec(-.1, .05, .55, .5, .45, 2.3), sec(.45, .1, .8, .6, .5, 2.6), sec(.95, .12, .78, .6, .45, 2.8), sec(1.45, .1, .55, .52, .38, 2.7),
              sec(2.05, .06, .46, .46, .34, 2.6), sec(2.55, 0, .4, .4, .3, 2.4), sec(2.82, -.03, .2, .2, .2, 2.2)])
JA = PH + math.radians(-30); H = hp(.35, -.42)
def jp(l, w, u, dn, z=0): return (H.x + l * math.cos(JA) - z * math.sin(JA), 0, H.z + l * math.sin(JA) + z * math.cos(JA), w, u, dn, 2.5)
jaw = Loft([jp(-.3, .5, .2, .26), jp(.3, .66, .2, .38), jp(.95, .54, .14, .34), jp(1.6, .43, .12, .27), jp(2.15, .34, .13, .26, .04), jp(2.4, .15, .1, .14, .08)])
def leg(sd, dx, lift=0):
    y = lambda v: sd * v
    return Loft([(-.2 + dx * .1, y(.6), 3.95, .5, .95, .8, 2.1), (.1 + dx * .3, y(1.0), 3.15, .55, .98, .85, 2.1), (.55 + dx * .6, y(1.15), 2.3, .43, .62, .62, 2.1),
                 (.5 + dx * .8, y(1.18), 1.85, .33, .42, .5, 2), (-.05 + dx, y(1.18), 1.35, .25, .28, .36, 2), (-.45 + dx, y(1.18), .95 + lift, .22, .23, .25, 2),
                 (-.2 + dx, y(1.2), .52 + lift * .5, .25, .24, .24, 2), (.08 + dx, y(1.22), .27, .33, .24, .24, 2)])
legR, legL = leg(-1, -1.0), leg(1, -.2)
def arm(sd): return Loft([(2.35, sd * .8, 3.6, .3, .4, .4, 2), (2.45, sd * 1.25, 3.2, .3, .34, .34, 2), (2.45, sd * 1.5, 2.7, .24, .26, .26, 2), (2.95, sd * 1.5, 2.4, .25, .26, .26, 2), (3.4, sd * 1.45, 2.3, .22, .22, .22, 2)])
armR, armL = arm(-1), arm(1)
parts = [L.solid("s", HIDE, 7, 36) for L in (body, skull, jaw, legR, legL, armR, armL)]
def mus(p, sc, rot=None):
    o = ball(p, 1, HIDE, sc, 3)
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    bpy.context.view_layer.update(); parts.append(o)
for sd in (-1, 1):
    dx = -1.0 if sd < 0 else -.2
    mus((-1.6, sd * .55, 3.5), (1.5, .45, .55), (0, 6, sd * -4))                              # tail-root muscle
    mus((.25 + dx * .35, sd * 1.12, 3.05), (.7, .5, 1.05), (0, -14, 0))                       # quadriceps
    mus((-.35 + dx * .45, sd * 1.05, 2.75), (.5, .42, .85), (0, -25, 0))                      # hamstring
    mus((.2 + dx * .9, sd * 1.2, 1.75), (.3, .32, .62), (0, 48, 0))                           # calf
    mus((2.1, sd * .82, 3.75), (.7, .42, .65), (0, 20, 0)); mus((3.2, sd * .5, 4.5), (.85, .36, .42), (0, -35, 0))
    mus(hp(.5, -.12, sd * .66), (.42, .22, .42)); mus(hp(.35, .3, sd * .5), (.35, .3, .3))    # jaw muscles
    mus(hp(1.02, .6, sd * .56), (.34, .15, .14), (0, 14, 0)); mus(hp(.55, .58, sd * .62), (.22, .15, .14))   # orbital horns
    mus(hp(2.0, .42, sd * .28), (.6, .11, .1), (0, 9, 0)); mus(hp(1.6, -.2, sd * .47), (.8, .1, .11), (0, 9, 0))
mus((3.75, 0, 4.1), (.7, .45, .4), (0, -30, 0)); mus((.7, 0, 2.85), (1.7, .85, .4))
for i in range(5): mus(hp(1.35 + .27 * i, .56 - .035 * i, .06 * (-1) ** i), (.13, .13, .09))
feet = []
for sd, dx in ((-1, -1.0), (1, -.2)):
    c = Vector((.08 + dx, sd * 1.22, .27))
    for a, ln in ((-30, .85), (0, 1.05), (30, .85)):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)); e = c + d * ln
        for q, r in ((.3, .22), (.58, .2), (.85, .19), (1.02, .15)): mus(c + d * ln * q + Vector((0, 0, -.09 - .02 * q)), (r * 1.15, r * .95, r * .9))
        cone(e + Vector((0, 0, -.02)), e + d * .52 + Vector((0, 0, -.23)), .14, CLAW, bend=(0, 0, .1), name="ToeClaw"); feet.append((c, d, ln))
    mus(c + Vector((-.3, sd * -.12, -.02)), (.2, .13, .13)); cone(c + Vector((-.42, sd * -.14, 0)), c + Vector((-.8, sd * -.16, -.22)), .09, CLAW)
bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join(); sk = bpy.context.object; sk.name = "TRex_Hide"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
m = sk.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .036
m = sk.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 6
bpy.ops.object.modifier_apply(modifier="r"); bpy.ops.object.modifier_apply(modifier="s")
sk.data.materials.clear(); sk.data.materials.append(HIDE)
dents = []
for sd in (-1, 1):
    dents += [(hp(.98, .33, sd * .8), .2, .12), (hp(1.55, .16, sd * .56), .26, .09), (hp(.62, .1, sd * .86), .15, .05), (hp(2.5, .22, sd * .37), .085, .09), (Vector((3.0, sd * .85, 4.05)), .25, .1)]
me = sk.data; no = [v.normal.copy() for v in me.vertices]
for v, nn in zip(me.vertices, no):
    p = v.co; k = .028 * mn.noise(p * 1.7) + .014 * mn.noise(p * 4.5)
    for q, r, dp in dents:
        dd = (p - q).length_squared
        if dd < r * r * 6: k -= dp * math.exp(-dd / (r * r))
    v.co = p + nn * k
me.update(); me.shade_smooth()

# mouth, teeth, eyes
def patch(L, t0, t1, a, mat, off, nt=20, na=10):
    o = plate(L, t0, t1, a, mat, off, .012, nt, na, None, 0, "Patch"); o.data.shade_smooth()
patch(jaw, .7, 4.7, (38, 142), MOUTH, .012); patch(skull, .9, 5.6, (-142, -38), MOUTH, .012)
ball(hp(.62, -.52), 1, MOUTH, (.42, .42, .32), 3)
Loft([(*(H + Vector((l * math.cos(JA) - z * math.sin(JA), 0, l * math.sin(JA) + z * math.cos(JA)))), w, .09, .08, 2) for l, z, w in ((.3, .2, .24), (.8, .24, .26), (1.3, .22, .22), (1.6, .24, .16), (1.75, .27, .09), (1.83, .29, .03))]).solid("Tongue", MOUTH)
UPJ = Vector((-math.sin(JA), 0, math.cos(JA)))
for sd in (0, 1):
    for i in range(12):
        t = 1.75 + 3.95 * i / 11; p = skull.P(t, -42 if sd else -138, -.05); ln = (.16, .22, .3, .25, .36, .27, .34, .24, .28, .24, .24, .18)[i] * 1.35
        cone(p + Vector((0, 0, .03)), p + Vector((-.09, 0, -ln)), .08, TOOTH, 8, (.035, 0, 0), "Tooth", 1.2)
    for i in range(11):
        t = 1.5 + 3.1 * i / 10; p = jaw.P(t, 44 if sd else 136, -.05); ln = (.13, .18, .22, .17, .25, .2, .24, .18, .22, .2, .16)[i] * 1.3
        cone(p, p + UPJ * ln + Vector((-.06, 0, 0)), .068, TOOTH, 8, None, "Tooth")
for sd in (-1, 1):
    p = hp(1.0, .3, sd * .69); ball(p, .12, BLK, (1.25, 1, .85)); ball(p + Vector((.02, sd * .035, -.01)), .092, EYE); ball(p + Vector((.05, sd * .118, -.015)), 1, BLK, (.014, .02, .055), 2)
    o = ball(p + Vector((.03, sd * .05, .095)), 1, HIDE, (.25, .15, .075), 3); o.rotation_euler = (0, math.radians(24), 0)
    o = ball(p + Vector((-.02, sd * .03, -.115)), 1, HIDE, (.2, .12, .05), 3); o.rotation_euler = (0, math.radians(-6), 0)
    o = ball(hp(2.52, .2, sd * .345), 1, BLK, (.085, .05, .05), 2); o.rotation_euler = (0, math.radians(-25), 0)

# ---------- layered armour ----------
def bolt(L, t, a, off, r=.03, mat=None):
    p = L.P(t, a, off); d = (L.P(t, a, off + .2) - p); cyl(p, d, r, .035, mat or BLADE, 6, "Bolt")
def armour(L, t0, t1, a, b=None, panel=None, off=.05, th=.1, nt=2, na=3, glowline=False, bolts=True):
    b = b or a; plate(L, t0, t1, a, GUN if panel != "dark" else DARK, off, th, nt, na, b, .03, "Armour")
    s = t1 - t0; w = lambda q, u: (q[0] + (q[1] - q[0]) * u, q[1] - (q[1] - q[0]) * u)
    if panel == "org": plate(L, t0 + s * .17, t1 - s * .17, w(a, .17), ORG, off + th - .02, .055, nt, na, w(b, .17), .02, "Panel")
    if panel == "half":
        plate(L, t0 + s * .14, t0 + s * .55, w(a, .15), ORG, off + th - .02, .05, 1, na, w(b, .15), .02, "Panel")
        for k in range(3): plate(L, t0 + s * (.64 + .09 * k), t0 + s * (.68 + .09 * k), w(a, .22), BLK, off + th - .01, .02, 1, na, w(a, .22), 0, "Vent")
    if glowline: q = (a[0] + a[1]) / 2; e = (a[1] - a[0]) * .07; plate(L, t0 + s * .2, t1 - s * .2, (q - e, q + e), BLUE, off + th + .02, .03, nt, 1, None, 0, "Glow")
    if bolts:
        for t in (t0 + s * .09, t1 - s * .09):
            for q in w(a, .09): bolt(L, t, q, off + th + .01)
flip = lambda a: (180 - a[1], 180 - a[0])
def pair(L, t0, t1, a, b=None, **k):
    armour(L, t0, t1, a, b, **k); armour(L, t0, t1, flip(a), flip(b) if b else None, **k)
# back scutes: three columns, overlapping rows
rows = [2.55, 3.05, 3.6, 4.15, 4.75, 5.35, 5.95, 6.55, 7.15, 7.75, 8.35, 8.95, 9.5]
for i, (t0, t1) in enumerate(zip(rows, rows[1:])):
    e = t1 + .06; lift = .05 + .025 * (i % 2)
    armour(body, t0, e, (72, 108), panel="org" if i % 3 == 1 else "dark", off=lift + .04, th=.12, na=2)
    p = body.P((t0 + t1) / 2, 90, lift + .12); dv, _, u = body.frame(t0); h = .2 + .2 * math.sin(math.pi * i / 11)
    cone(p, p + u * h - dv * h * .8, .15, GUN, 4, name="Spine", flat=.4)
    if i >= 2: pair(body, t0, e, (36, 69), panel=("half", "org", "org")[i % 3], off=lift)
    if i >= 5: pair(body, t0, e, (4, 33), panel=("org", "dark", "half")[i % 3], off=lift + .02, glowline=(i % 3 == 1))
for i in range(5):
    t = 1.1 + .3 * i; armour(body, t, t + .24, (45, 135), panel="org" if i % 2 else "dark", off=.03, th=.06 + .01 * i, nt=1, na=4, bolts=False)
for i, (t0, t1) in enumerate(((6.3, 6.95), (6.95, 7.55), (7.55, 8.2), (8.2, 8.8))):
    armour(body, t0, t1 + .05, (-122, -58), panel=("dark", "org", "dark", "half")[i], off=.06 + .02 * (i % 2)); pair(body, t0, t1 + .05, (-56, -32), panel="dark", off=.05)
# helmet
armour(skull, .35, 1.35, (66, 114), panel="org", off=.08, th=.1); pair(skull, .35, 1.3, (34, 63), panel="dark", off=.08)
pair(skull, 1.3, 2.65, (44, 84), (38, 80), panel="org", off=.09, th=.1)
armour(skull, 2.65, 3.7, (52, 128), panel="half", off=.07, th=.09, na=4); armour(skull, 3.72, 4.8, (56, 124), panel="org", off=.06, th=.08, na=4)
pair(skull, .3, 1.15, (-18, 30), panel="half", off=.1, th=.1)
pair(skull, 2.7, 4.3, (-2, 14), (-2, 12), panel="dark", off=.03, th=.07, glowline=True, bolts=False)
for sd in (-1, 1):
    cone(hp(.15, .52, sd * .55), hp(-.75, .95, sd * .85), .16, GUN, 5, (0, 0, .08), "Horn"); cone(hp(.0, .25, sd * .75), hp(-.7, .4, sd * 1.05), .12, ORG, 5, (0, 0, .05), "Horn")
    p = H + Vector((0, sd * .72, .02)); cyl(p, (0, 1, 0), .27, .16, GUN, 12, "Hinge"); cyl(p + Vector((0, sd * .09, 0)), (0, 1, 0), .18, .06, ORG, 12); cyl(p + Vector((0, sd * .13, 0)), (0, 1, 0), .09, .05, BLUE, 12)
pair(jaw, 1.15, 2.6, (-48, 4), (-44, 0), panel="org", off=.04, th=.09); armour(jaw, 2.65, 4.6, (-165, -15), panel="dark", off=.04, th=.09, na=6)
pair(jaw, 2.9, 4.2, (-40, -8), panel="half", off=.11, th=.04, bolts=False)
# legs
for L, sd in ((legR, -1), (legL, 1)):
    A = (lambda a, b: (180 - b, 180 - a)) if sd < 0 else (lambda a, b: (a, b)); o = 180 if sd < 0 else 0
    armour(L, .55, 1.2, A(-28, 50), panel="org", off=.2, th=.12, na=4); armour(L, 1.15, 1.85, A(-22, 52), panel="half", off=.17, th=.12, na=4)
    armour(L, .75, 1.75, A(54, 96), panel="dark", off=.12, th=.1, glowline=True)
    armour(L, 2.0, 2.75, (28, 152), panel="org", off=.1, th=.13, na=5)
    armour(L, 2.95, 3.7, (15, 165), panel="dark", off=.08, th=.1, na=5); armour(L, 3.65, 4.6, (22, 158), panel="org", off=.06, th=.1, na=5)
    armour(L, 3.1, 4.2, (-140, -40), panel="half", off=.07, th=.09, na=4)
    armour(L, 5.15, 6.1, (-10, 190), panel="half", off=.05, th=.09, na=6)
    for t, r in ((2.85, .3), (4.9, .25)):
        p = L.P(t, o, .1); cyl(p, (0, 1, 0), r, .2, GUN, 14, "Joint"); cyl(p + Vector((0, sd * .11, 0)), (0, 1, 0), r * .7, .05, ORG, 14); cyl(p + Vector((0, sd * .15, 0)), (0, 1, 0), r * .33, .05, BLUE, 12)
    p, q = L.P(2.9, o, .12), L.P(4.85, o, .12); k = Vector((-.34, 0, .02)); cyl((p * .65 + q * .35) + k, q - p, .1, .55, DARK, 10); cyl((p * .35 + q * .65) + k, q - p, .055, .75, BLADE, 10)
for c, d, ln in feet:
    L = Loft([(*(c + d * .1), .24, .16, .2, 2), (*(c + d * ln * .55 + Vector((0, 0, -.08))), .2, .18, .2, 2), (*(c + d * ln * .95 + Vector((0, 0, -.1))), .18, .16, .14, 2)])
    armour(L, .1, .85, (25, 155), panel="dark", off=.03, th=.07, nt=1, bolts=False); armour(L, 1.05, 1.7, (30, 150), panel="org", off=.02, th=.06, nt=1, bolts=False)
# weaponised arms with sickle blades
def sickle(base, d, side, ln, wd, drop):
    base, d, side = Vector(base), Vector(d).normalized(), Vector(side).normalized(); up = d.cross(side).normalized()
    if up.z < 0: up = -up
    v = []; f = []; N = 10; e = []
    for i in range(N + 1):
        s = i / N; c = base + d * ln * s + up * (drop * (math.sin(s * math.pi * .8) * .7 - s * s * 1.1)); w = wd * (1 - s ** 2.2) * (.75 + .6 * s) + .004; th = .05 * (1 - s) + .008
        v += [c + up * w * .5, c + side * th, c - up * w * .5, c - side * th]; e.append(c - up * w * .5)
    for i in range(N):
        for k in range(4): f.append((i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k))
    f.append((0, 1, 2, 3)); o = mesh("Sickle", v, f, BLADE); recalc(o); tube(e[1:-1], .02, BLUE, "Edge")
for L, sd in ((armR, -1), (armL, 1)):
    A = (lambda a, b: (180 - b, 180 - a)) if sd < 0 else (lambda a, b: (a, b)); o = 180 if sd < 0 else 0
    armour(L, .15, .75, (0, 180) if sd > 0 else (0, 180), panel="dark", off=.1, th=.1, na=6)
    p = L.P(.8, 90, .1); S0 = Loft([(1.95, sd * 1.2, 3.75, .3, .3, .3, 2.3), (2.35, sd * 1.32, 3.72, .5, .46, .4, 2.4), (2.85, sd * 1.3, 3.55, .42, .4, .36, 2.4), (3.05, sd * 1.28, 3.45, .2, .2, .2, 2.2)]); S0.solid("Pauldron", GUN, 1, 10)
    armour(S0, .45, 2.3, A(-10, 82), panel="org", off=.02, th=.09, na=4);
    armour(L, 1.3, 2.0, (-60, 240), panel="half", off=.05, th=.09, na=9); armour(L, 2.2, 3.05, (-70, 250), panel="org", off=.06, th=.1, na=9); armour(L, 3.1, 3.9, (-70, 250), panel="dark", off=.07, th=.1, na=9)
    p = L.P(2.05, o, .06); cyl(p, (0, 1, 0), .24, .18, GUN, 12); cyl(p + Vector((0, sd * .11, 0)), (0, 1, 0), .12, .05, BLUE, 12)
    w = Vector(L.row(4)[:3]); ball(w, .27, DARK, sub=2)
    for k, (yy, zz, ln) in enumerate(((-.2, .06, 1.75), (0, .1, 2.0), (.2, .02, 1.7))):
        b = w + Vector((.12, yy, zz)); cyl(b, (1, yy * .5, -.25), .1, .3, ORG, 8, "Knuckle"); sickle(b + Vector((.1, 0, 0)), (1, yy * .75 + sd * .08, -.5), (0, 1, 0), ln, .34, .4)
# twin back cannons
def box(c, X, Y, Z, s, mat, name="Box", bev=.05):
    c = Vector(c); v = [c + X * (a * s[0] / 2) + Y * (b * s[1] / 2) + Z * (d * s[2] / 2) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    o = mesh(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat); recalc(o)
    m = o.modifiers.new("b", "BEVEL"); m.width = bev; m.segments = 1; return o
X = Vector((math.cos(.06), 0, math.sin(.06))); Y = Vector((0, 1, 0)); Z = X.cross(Y)
box((1.0, 0, 5.3), X, Y, Z, (1.5, 1.3, .35), DARK, "Mount"); box((1.0, 0, 5.5), X, Y, Z, (.9, 1.7, .22), ORG)
cyl((1.0, 0, 5.68), Z, .34, .25, GUN, 12); cyl((1.0, 0, 5.83), Z, .2, .08, BLUE, 12)
for sd in (-1, 1):
    c = Vector((.95, sd * .82, 5.95))
    box(c, X, Y, Z, (1.7, .72, .72), GUN, "CannonBody", .13); box(c + Z * .37, X, Y, Z, (1.15, .42, .1), ORG, "Lid", .03); box(c - X * .95, X, Y, Z, (.35, .56, .56), DARK, "Breech", .08)
    box(c + Y * sd * .37 - X * .45 + Z * .05, X, Y, Z, (.55, .08, .42), ORG, "SidePanel", .03)
    q = c + Y * sd * .38 + X * .3; cyl(q, Y, .27, .1, DARK, 14); cyl(q + Y * sd * .05, Y, .2, .06, BLUE, 14); cyl(q + Y * sd * .08, Y, .1, .05, CORE, 12); aura(q + Y * sd * .1, .4)
    for k in range(4): box(c - X * (.62 - .13 * k) + Z * .43, X, Y, Z, (.06, .34, .04), BLK, "Vent", 0)
    f0 = c + X * .85; cyl(f0 + X * .12, X, .33, .28, ORG, 10, "Collar"); cyl(f0 + X * .5, X, .23, .6, DARK, 12)
    for k in range(3): cyl(f0 + X * (.36 + .16 * k), X, .27, .06, BLUE if k == 1 else GUN, 12)
    cyl(f0 + X * .95, X, .31, .36, GUN, 10, "Muzzle", .27); cyl(f0 + X * 1.14, X, .2, .04, BLUE, 14); cyl(f0 + X * 1.165, X, .11, .03, CORE, 12); aura(f0 + X * 1.2, .45)
    tube([c - X * 1.05, c - X * 1.5 - Z * .1, c - X * 1.45 - Z * .7, body.P(4.9, 70 if sd > 0 else 110, .15)], .075, DARK, "Hose"); tube([c - X * 1.05 - Y * .14, c - X * 1.35 - Z * .1 - Y * .14, c - X * 1.2 - Z * .7, body.P(5.2, 70 if sd > 0 else 110, .15)], .05, ORG, "Hose")
    B = lambda t, a, o=.12: body.P(t, 180 - a if sd < 0 else a, o)
    tube([B(9.9, -8), B(9.4, -14, .22), B(8.7, -22, .26), B(8.1, -14, .2)], .06, DARK); tube([B(9.9, 2), B(9.4, -3, .24), B(8.7, -10, .27), B(8.1, -4, .2)], .045, BLUE)
# plasma breath: layered hard-edged tongues of flame
MO = H + Vector((1.15, 0, .02)); FD = Vector((math.cos(-.42), 0, math.sin(-.42)))
ball(MO, .24, BLUE); ball(MO + FD * .06 + Vector((0, -.05, .03)), .17, CORE); fr = random.Random(4)
def flame(p, d, ln, r, mat):
    p, d = Vector(p), Vector(d).normalized(); q = d.to_track_quat("Z", "Y"); ph = fr.random() * 6; N = 9; seg = 8; v = []; f = []
    for i in range(N):
        s = i / N; rr = r * (math.sin(math.pi * (s * .85 + .12)) ** .8) * (1 - s * .55); o = q @ Vector((math.sin(ph + s * 6) * .13 * s, math.cos(ph * 1.7 + s * 5) * .13 * s, 0))
        v += [p + d * ln * s + o + q @ Vector((rr * math.cos(2 * math.pi * k / seg), rr * math.sin(2 * math.pi * k / seg), 0)) for k in range(seg)]
    v.append(p + d * ln + q @ Vector((math.sin(ph + 6) * .16, math.cos(ph * 1.7 + 5) * .16, 0)))
    for i in range(N - 1):
        for k in range(seg): f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    f += [((N - 1) * seg + k, (N - 1) * seg + (k + 1) % seg, N * seg) for k in range(seg)]
    o = mesh("Flame", v, f, mat, True); o.visible_shadow = False; fx.append(o)
for i in range(13):
    d = FD + Vector((0, fr.uniform(-.32, .32), fr.uniform(-.24, .26))); flame(MO + d * .1, d, fr.uniform(1.2, 2.3), fr.uniform(.1, .19), BLUE)
for i in range(6):
    d = FD + Vector((0, fr.uniform(-.12, .12), fr.uniform(-.1, .12))); flame(MO + d * .1 + Vector((.05, -.26, .16)), d, fr.uniform(1.0, 1.9), .1, CORE); flame(MO + d * .1 + Vector((.02, -.18, .1)), d, fr.uniform(1.3, 2.2), .15, SKY)
for i in range(22):
    d = FD + Vector((0, fr.uniform(-.45, .45), fr.uniform(-.35, .4))); o = ball(MO + d * fr.uniform(1.0, 2.7), fr.uniform(.015, .05), CORE if i % 2 else BLUE, sub=1); o.visible_shadow = False; fx.append(o)
aura(MO + FD * 1.5, .95, (1.35, .8, .8))

# ---------- hex arena ----------
R = random.Random(11); HX = 2.35
if VIEW == "hero":
    ST = [rock_mat("Stone%d" % i, a, b, .72, "#8a8c50", .5) for i, (a, b) in enumerate((("#aaa287", "#98917a"), ("#b7ad8f", "#a29a80"), ("#99937f", "#8b8674")))]
    SEL = [rock_mat("StoneLit%d" % i, a, b, 0, crack=.5) for i, (a, b) in enumerate((("#8391a3", "#75849a"), ("#8e9aa8", "#7d8a9e")))]
    ROCK = rock_mat("Rock", "#aaa08a", "#9a917d", .60); CLIFF = rock_mat("Cliff", "#8a8578", "#7d786d", .62, "#75874a", .45); DIRT = rock_mat("Dirt", "#857a58", "#766f50", .56, "#74804a", .9)
    GR = [toon("Grass%d" % i, *c, rim=None) for i, c in enumerate((("#26331a", "#4d6528", "#84983e"), ("#33351a", "#6b6a2c", "#aa9b48")))]
    def prism(x, y, r, z0, z1, mat):
        v = [(x + r * math.cos(math.radians(60 * k)), y + r * math.sin(math.radians(60 * k)), z) for z in (z0, z1) for k in range(6)]
        o = mesh("Hex", v, [(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)] + [tuple(range(6, 12))], mat); recalc(o); m = o.modifiers.new("b", "BEVEL"); m.width = .07; m.segments = 1
    def rock(p, r, mat, sc=(1, 1, .75)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=p); o = bpy.context.object; off = Vector((R.random() * 90, R.random() * 90, 0))
        for v in o.data.vertices: v.co = v.co * (1 + .5 * mn.noise(v.co * 1.3 + off)); v.co.x, v.co.y, v.co.z = [round(c * 3.2) / 3.2 * .6 + c * .4 for c in v.co]
        o.scale = Vector(sc) * r; o.rotation_euler.z = R.random() * 6; o.data.materials.append(mat); o.name = "Rock"
    def tuft(x, y, z=0, k=1):
        g = R.choice(GR)
        for _ in range(R.randint(5, 9)):
            a = R.random() * 6.28; b = Vector((x + R.uniform(-.2, .2), y + R.uniform(-.2, .2), z)); cone(b, b + Vector((math.cos(a) * .25, math.sin(a) * .25, R.uniform(.3, .65))) * k, .05 * k, g, 3, (0, 0, .08), "Grass")
    vd = Vector((-.62, 1, 0)).normalized(); rt = Vector((vd.y, -vd.x, 0)); C0 = Vector((.6, 0, 0))
    for i in range(-6, 7):
        for j in range(-6, 7):
            x, y = 1.5 * HX * i + .6, math.sqrt(3) * HX * (j + .5 * (i % 2)); p = Vector((x, y, 0)) - C0; e = (p.dot(rt) / 9.6) ** 2 + (p.dot(vd) / 7.4) ** 2
            if e < 1.25: prism(x, y, HX - .05, -1, R.uniform(-.05, .03) if e > .3 else 0, R.choice(SEL) if p.length < 4.3 else R.choice(ST))
    mesh("Dirt", [(-60, -60, -.3), (60, -60, -.3), (60, 60, -.3), (-60, 60, -.3)], [(0, 1, 2, 3)], DIRT)
    for _ in range(80):
        a = R.random() * 6.283; k = R.uniform(1.12, 1.75); p = C0 + rt * math.cos(a) * 9.6 * k + vd * math.sin(a) * 7.4 * k
        near = p.dot(vd) < 0; r = R.uniform(.3, .85) * (1 if near else 1.15); rock(p + Vector((0, 0, -.1)), r, ROCK, (1, 1, R.uniform(.6, 1.0)))
        if R.random() < .6: tuft(p.x + R.uniform(-1, 1), p.y - r * .9, -.2, 1.2)
    for _ in range(30):
        a = R.random() * 6.283; k = R.uniform(.85, 1.1); p = C0 + rt * math.cos(a) * 9.6 * k + vd * math.sin(a) * 7.4 * k; tuft(p.x, p.y, 0, .9); rock(p + Vector((.4, .2, 0)), R.uniform(.12, .3), ROCK)
    for q in range(34):
        p = C0 + rt * (-20 + 1.25 * q + R.uniform(-.9, .9)) + vd * (12.5 + R.uniform(0, 5.5)); k = R.uniform(.5, 1.0) ** 1.5
        rock(p + Vector((0, 0, -.3)), 2.7 * k, CLIFF, (R.uniform(.9, 1.5), 1, R.uniform(.6, 1.15)))
        for _ in range(2): rock(p + rt * R.uniform(-2, 2) - vd * R.uniform(.8, 2.2) + Vector((0, 0, -.2)), R.uniform(.2, .55), ROCK)
        if R.random() < .7: tuft(p.x + R.uniform(-1, 1), p.y - 2.2, -.3, 1.6)
else:
    wd = bpy.data.worlds.new("W"); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = lin("#8b8778")
if VIEW == "hero":
    wd = bpy.data.worlds.new("W"); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = lin("#15181c")
    wd.node_tree.nodes["Background"].inputs[1].default_value = .1

# ---------- light, camera, render ----------
su = bpy.data.lights.new("Key", "SUN"); su.energy = 3.6; su.angle = 0; so = bpy.data.objects.new("Key", su); S.collection.objects.link(so)
so.rotation_euler = Vector((.3, .72, -.95)).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam
if VIEW == "hero": tgt = Vector((.9, 0, 2.9)); pos = tgt + Vector((.62, -1, .58)).normalized() * 27; cam.data.lens = 67
elif VIEW == "side": tgt = Vector((.75, 0, 3.2)); pos = Vector((.75, -30, 5)); cam.data.lens = 64
else: tgt = Vector((4.7, 0, 4.4)); pos = tgt + Vector((.62, -1, .3)).normalized() * 11; cam.data.lens = 68
cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = 300
S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1920, 1200, SCALE
S.view_settings.view_transform = "Standard"; S.eevee.taa_render_samples = 32
fxc = bpy.data.collections.new("FX"); S.collection.children.link(fxc)
for o in fx:
    for c in list(o.users_collection): c.objects.unlink(o)
    fxc.objects.link(o)
S.render.use_freestyle = True; fs = S.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(130)
while len(fs.linesets): fs.linesets.remove(fs.linesets[0])
def ink(name, th, **k):
    ls = fs.linesets.new(name)
    if not ls.linestyle: ls.linestyle = bpy.data.linestyles.new(name)
    for a in ("silhouette", "border", "crease", "external_contour", "contour"): setattr(ls, "select_" + a, k.get(a, False))
    ls.select_by_collection = True; ls.collection = fxc; ls.collection_negation = "EXCLUSIVE"
    ls.linestyle.color = (.006, .004, .006); ls.linestyle.thickness = th * SCALE / 100
ink("Detail", 1.7, silhouette=True, border=True, crease=True); ink("Outline", 3.6, contour=True)
S.render.image_settings.file_format = "PNG"; S.render.filepath = OUT
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
bpy.ops.render.render(write_still=True)
print("DONE")
