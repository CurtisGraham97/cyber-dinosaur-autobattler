import bpy, sys, math, random
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:]
OUT, BLEND = args[0], args[1]
SCALE = int(args[2]) if len(args) > 2 else 100
VIEW = args[3] if len(args) > 3 else "hero"
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

# ---------- materials ----------
def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree.nodes, m.node_tree.links

def ramp(n, stops):
    r = n.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = "CONSTANT"
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(.5)
    for el, (p, c) in zip(e, stops):
        el.position, el.color = p, c
    return r

def toon(name, dark, mid, light, rim="#ff3fa8", stripes=None, spec=None):
    m, n, l = new_mat(name)
    d = n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
    s = n.new("ShaderNodeShaderToRGB"); l.new(d.outputs[0], s.inputs[0])
    r = ramp(n, [(0, lin(dark)), (.22, lin(mid)), (.72, lin(light))]); l.new(s.outputs[0], r.inputs[0])
    col = r.outputs[0]
    geo = n.new("ShaderNodeNewGeometry")
    if stripes:
        r2 = ramp(n, [(0, lin(stripes[0])), (.22, lin(stripes[1])), (.72, lin(stripes[2]))]); l.new(s.outputs[0], r2.inputs[0])
        w = n.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = .55
        w.inputs["Distortion"].default_value = 5; w.inputs["Detail"].default_value = 1; w.inputs["Detail Scale"].default_value = .8
        l.new(geo.outputs["Position"], w.inputs["Vector"])
        sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sep.inputs[0])
        ad = n.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"
        l.new(sep.outputs[2], ad.inputs[0]); ad.inputs[1].default_value = .35; l.new(w.outputs["Fac"], ad.inputs[2])
        gt = n.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .92; l.new(ad.outputs[0], gt.inputs[0])
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"
        l.new(gt.outputs[0], mx.inputs[0]); l.new(col, mx.inputs[6]); l.new(r2.outputs[0], mx.inputs[7])
        col = mx.outputs[2]
    if rim:
        dot = n.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
        l.new(geo.outputs["Normal"], dot.inputs[0]); dot.inputs[1].default_value = Vector((-.55, .55, .62)).normalized()
        lw = n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5
        mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; l.new(dot.outputs["Value"], mu.inputs[0]); l.new(lw.outputs["Facing"], mu.inputs[1])
        g = n.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .42; l.new(mu.outputs[0], g.inputs[0])
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; l.new(g.outputs[0], mx.inputs[0]); l.new(col, mx.inputs[6]); mx.inputs[7].default_value = lin(rim)
        col = mx.outputs[2]
    em = n.new("ShaderNodeEmission"); l.new(col, em.inputs[0])
    o = n.new("ShaderNodeOutputMaterial"); l.new(em.outputs[0], o.inputs[0])
    return m

def glow(name, c, k=1.0):
    m, n, l = new_mat(name)
    em = n.new("ShaderNodeEmission"); em.inputs[0].default_value = lin(c); em.inputs[1].default_value = k
    o = n.new("ShaderNodeOutputMaterial"); l.new(em.outputs[0], o.inputs[0])
    return m

SKIN = toon("Skin", "#12333f", "#1f6468", "#3a9388", stripes=("#0b1d2b", "#123b48", "#1d5a60"))
BELLY = toon("Belly", "#4d5560", "#93a08f", "#cfd3b0")
ARM = toon("Armour", "#14141f", "#2b2d40", "#4d5270")
ARM2 = toon("ArmourYellow", "#8a4a12", "#f0a81c", "#ffe05a")
STEEL = toon("Steel", "#33384a", "#77819a", "#c9d6e6")
MOUTH = toon("Mouth", "#2a0614", "#6d1230", "#a8264a", rim=None)
TOOTH = toon("Tooth", "#8d8a94", "#e6dfc8", "#fffbe8", rim=None)
CLAW = toon("Claw", "#0e0d14", "#26242f", "#575465")
CYAN = glow("NeonCyan", "#35f5ff", 1.6)
PINK = glow("NeonPink", "#ff2f9a", 1.6)
EYE = glow("Eye", "#fff14a", 1.8)

# ---------- geometry helpers ----------
def mesh(name, v, f, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], f)
    me.validate(); me.update()
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    if mat: me.materials.append(mat)
    if smooth: me.shade_smooth()
    return o

def recalc(o):
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data); b.free()

class Loft:
    """pts: (x,y,z, half-width, half-height up, half-height down, squareness)"""
    def __init__(s, pts):
        s.a = np.array(pts, float); s.n = len(pts)
    def row(s, t):
        t = min(max(t, 0), s.n - 1); i = min(int(t), s.n - 2); f = t - i; a = s.a
        p0, p1, p2, p3 = a[max(i - 1, 0)], a[i], a[i + 1], a[min(i + 2, s.n - 1)]
        r = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
        r[3:6] = np.maximum(r[3:6], .01)
        return r
    def frame(s, t):
        d = Vector(s.row(t + .05)[:3] - s.row(t - .05)[:3]).normalized()
        y = Vector((0, 1, 0)); y = (y - d * y.dot(d)).normalized()
        return d, y, d.cross(y)
    def P(s, t, deg, off=0):
        r = s.row(t); d, y, u = s.frame(t); a = math.radians(deg); c, q = math.cos(a), math.sin(a); e = 2 / r[6]
        w = math.copysign(abs(c) ** e, c); h = math.copysign(abs(q) ** e, q)
        return Vector(r[:3]) + y * w * (r[3] + off) + u * h * ((r[4] if q >= 0 else r[5]) + off)
    def solid(s, name, mat, per=6, seg=28):
        N = (s.n - 1) * per; v = []; f = []
        for i in range(N + 1):
            v += [s.P(i / per, 360 * k / seg) for k in range(seg)]
        for i in range(N):
            for k in range(seg):
                k2 = (k + 1) % seg
                f.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
        f.append(tuple(range(seg))); f.append(tuple(N * seg + k for k in range(seg)))
        o = mesh(name, v, f, mat, True); recalc(o); return o

def plate(L, t0, t1, a, mat, off=.06, th=.09, nt=3, na=4, b=None, bevel=.025, name="Plate"):
    """a=(from,to) angles at t0, b= angles at t1. Curved armour plate hugging the loft."""
    b = b or a; v = []; f = []; C = na + 1; R = nt + 1
    for o in (off, off + th):
        for i in range(R):
            q = i / nt; t = t0 + (t1 - t0) * q
            lo = a[0] + (b[0] - a[0]) * q; hi = a[1] + (b[1] - a[1]) * q
            v += [L.P(t, lo + (hi - lo) * k / na, o) for k in range(C)]
    n = R * C; g = lambda i, k, s: s * n + i * C + k
    for i in range(nt):
        for k in range(na):
            f += [(g(i, k, 1), g(i, k + 1, 1), g(i + 1, k + 1, 1), g(i + 1, k, 1)), (g(i, k, 0), g(i + 1, k, 0), g(i + 1, k + 1, 0), g(i, k + 1, 0))]
        for k in (0, na): f.append((g(i, k, 0), g(i, k, 1), g(i + 1, k, 1), g(i + 1, k, 0)))
    for k in range(na):
        for i in (0, nt): f.append((g(i, k, 0), g(i, k + 1, 0), g(i, k + 1, 1), g(i, k, 1)))
    o = mesh(name, v, f, mat); recalc(o)
    if bevel:
        m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = 1; m.limit_method = "ANGLE"; m.angle_limit = math.radians(50)
    return o

def cone(base, tip, r, mat, seg=8, bend=None, name="Spike", flat=1.0):
    base, tip = Vector(base), Vector(tip); d = tip - base; bend = Vector(bend or (0, 0, 0))
    q = d.to_track_quat("Z", "Y"); v = []; f = []; N = 4
    for i in range(N):
        s = i / N; c = base + d * s + bend * (4 * s * (1 - s)); rr = r * (1 - s) ** .8
        v += [c + q @ Vector((rr * math.cos(2 * math.pi * k / seg), rr * flat * math.sin(2 * math.pi * k / seg), 0)) for k in range(seg)]
    v.append(tip)
    for i in range(N - 1):
        for k in range(seg): f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    f += [((N - 1) * seg + k, (N - 1) * seg + (k + 1) % seg, N * seg) for k in range(seg)]; f.append(tuple(range(seg)))
    o = mesh(name, v, f, mat, True); recalc(o); return o

def cyl(p, axis, r, h, mat, seg=20, name="Disc", r2=None):
    p = Vector(p); q = Vector(axis).to_track_quat("Z", "Y"); v = []
    for z, rr in ((-h / 2, r), (h / 2, r2 or r)):
        v += [p + q @ Vector((rr * math.cos(2 * math.pi * k / seg), rr * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)]
    f = [(k, (k + 1) % seg, seg + (k + 1) % seg, seg + k) for k in range(seg)] + [tuple(range(seg)), tuple(range(seg, 2 * seg))]
    o = mesh(name, v, f, mat); recalc(o); return o

def tube(pts, r, mat, name="Cable"):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 3
    s = c.splines.new("NURBS"); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 4
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.materials.append(mat); o = bpy.data.objects.new(name, c); S.collection.objects.link(o); return o

# ---------- anatomy ----------
body = Loft([
    (-7.2, 0, 4.75, .03, .03, .03, 2), (-5.9, .0, 4.35, .13, .16, .15, 2), (-4.5, 0, 4.0, .26, .32, .3, 2),
    (-3.1, 0, 3.8, .42, .5, .52, 2), (-1.8, 0, 3.75, .62, .7, .8, 2.1), (-.5, 0, 3.8, .82, .88, 1.0, 2.2),
    (.8, 0, 3.75, .95, .95, 1.1, 2.2), (2.0, 0, 3.9, .92, .98, 1.12, 2.2), (2.95, 0, 4.4, .66, .8, .88, 2.1),
    (3.55, 0, 5.05, .5, .62, .68, 2.1), (4.15, 0, 5.55, .46, .5, .55, 2.1)])
skull = Loft([
    (3.75, 0, 5.6, .42, .42, .4, 2.3), (4.3, 0, 5.65, .74, .62, .5, 2.7), (4.85, 0, 5.65, .7, .64, .46, 2.9),
    (5.4, 0, 5.58, .5, .52, .4, 2.8), (6.05, 0, 5.52, .43, .46, .36, 2.7), (6.6, 0, 5.46, .36, .38, .3, 2.5), (6.85, 0, 5.4, .16, .17, .2, 2.2)])
JA = math.radians(-27); H = Vector((4.3, 0, 5.2))
def jp(l, w, u, dn): return (H.x + l * math.cos(JA), 0, H.z + l * math.sin(JA), w, u, dn, 2.6)
jaw = Loft([jp(-.25, .4, .2, .25), jp(.3, .6, .22, .38), jp(.9, .5, .15, .33), jp(1.6, .4, .13, .29), jp(2.15, .32, .13, .28), jp(2.38, .12, .08, .1)])

def leg(sd, dx, lift=0, twist=0):
    y = lambda v: sd * v
    return Loft([(-.1 + dx * .1, y(.55), 4.1, .4, .75, .7, 2.1), (.15 + dx * .3, y(.82), 3.35, .44, .82, .72, 2.1), (.6 + dx * .6, y(.9), 2.45, .34, .5, .52, 2.1),
                 (.55 + dx * .8, y(.9), 1.95, .27, .34, .38, 2), (.0 + dx, y(.9), 1.45, .2, .24, .27, 2), (-.4 + dx, y(.9), 1.0 + lift, .17, .19, .2, 2),
                 (-.15 + dx, y(.92), .55 + lift * .6, .19, .19, .19, 2), (.1 + dx, y(.94), .24, .25, .2, .2, 2)])
legR, legL = leg(-1, -.85), leg(1, 1.0)
def arm(sd): return Loft([(2.45, sd * .72, 3.55, .2, .27, .27, 2), (2.45, sd * .95, 3.2, .17, .2, .2, 2), (2.5, sd * 1.02, 2.85, .13, .14, .14, 2), (2.85, sd * 1.0, 2.72, .11, .11, .11, 2), (3.1, sd * .96, 2.66, .12, .11, .11, 2)])
armR, armL = arm(-1), arm(1)

parts = [L.solid("s", SKIN) for L in (body, skull, legR, legL, armR, armL)]
feet = []
for sd, dx in ((-1, -.85), (1, 1.0)):
    c = Vector((.1 + dx, sd * .94, .24))
    for a, ln in ((-26, .72), (0, .9), (26, .72)):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        e = c + d * ln
        parts.append(Loft([(*(c - d * .05), .17, .17, .2, 2), (*(c + d * ln * .5 + Vector((0, 0, .0))), .14, .16, .2, 2), (*(e + Vector((0, 0, -.06))), .13, .13, .14, 2), (*(e + d * .1 + Vector((0, 0, -.08))), .06, .07, .08, 2)]).solid("s", SKIN, 4, 14))
        cone(e + Vector((0, 0, -.02)), e + d * .45 + Vector((0, 0, -.2)), .115, CLAW, bend=(0, 0, .07), name="ToeClaw")
        feet.append((c, d, ln))
    cone(c + Vector((-.2, 0, .1)), c + Vector((-.55, 0, -.15)), .08, CLAW)
# brow ridges and nostril swell
for sd in (-1, 1):
    parts.append(Loft([(4.35, sd * .56, 6.14, .12, .1, .1, 2), (4.8, sd * .56, 6.18, .15, .12, .12, 2), (5.25, sd * .42, 6.02, .1, .09, .09, 2), (5.9, sd * .3, 5.92, .06, .06, .06, 2)]).solid("s", SKIN, 4, 12))
bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
sk = bpy.context.object; sk.name = "TRex_Skin"
m = sk.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .04; m.use_smooth_shade = True
m = sk.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 7
bpy.ops.object.modifier_apply(modifier="r"); bpy.ops.object.modifier_apply(modifier="s")
sk.data.materials.clear(); sk.data.materials.append(SKIN)
sk.data.shade_smooth()

# pale belly / throat, thin conforming skin
def skin_patch(L, t0, t1, a, b, mat, off, nt=40, na=16):
    o = plate(L, t0, t1, a, mat, off, .012, nt, na, b, 0, "Patch"); o.data.shade_smooth(); return o
skin_patch(body, 3.2, 9.6, (-115, -65), (-140, -40), BELLY, .0)
jo = jaw.solid("Jaw", SKIN)
skin_patch(jaw, .5, 4.7, (-140, -40), (-140, -40), BELLY, .004)
skin_patch(jaw, .4, 4.75, (35, 145), (35, 145), MOUTH, .008)
skin_patch(skull, 1.0, 5.6, (-145, -35), (-145, -35), MOUTH, .01)
Loft([(4.2, 0, 5.3, .46, .3, .3, 2.2), (4.6, 0, 5.18, .46, .3, .22, 2.2), (4.95, 0, 5.12, .36, .14, .12, 2)]).solid("Cheek", MOUTH)
Loft([(*[(H + Vector((l * math.cos(JA), 0, l * math.sin(JA) + z)))[i] for i in range(3)], w, .07, .08, 2) for l, z, w in ((.3, .2, .2), (.9, .24, .2), (1.35, .22, .18), (1.65, .23, .15), (1.8, .25, .09), (1.86, .26, .02))]).solid("Tongue", PINK if False else MOUTH)

for sd in (0, 1):
    N = 11
    for i in range(N):
        t = 1.9 + 3.75 * i / (N - 1); a = -40 if sd else -140
        p = skull.P(t, a, -.035); ln = (.2, .27, .36, .3, .4, .28, .36, .26, .3, .22, .18)[i]
        cone(p + Vector((0, 0, .08)), p + Vector((-.06, 0, -ln)), .075, TOOTH, 7, (.03, 0, 0), "Tooth")
    N = 10
    up = Vector((-math.sin(JA), 0, math.cos(JA)))
    for i in range(N):
        t = 1.6 + 2.9 * i / (N - 1); a = 42 if sd else 138
        p = jaw.P(t, a, -.045); ln = (.16, .22, .26, .2, .28, .22, .27, .2, .26, .2)[i]
        cone(p - up * .06, p + up * ln + Vector((-.05, 0, 0)), .062, TOOTH, 7, None, "Tooth")

# ---------- cyber armour ----------
mir = lambda a: (180 - a[1], 180 - a[0])
def both(L, t0, t1, a, mat, b=None, **k):
    plate(L, t0, t1, a, mat, b=b, **k)
    plate(L, t0, t1, mir(a), mat, b=mir(b) if b else None, **k)

# helmet
plate(skull, .55, 2.0, (38, 142), ARM, .1, .09, 3, 6, (48, 132), name="Helm")
plate(skull, 1.95, 3.4, (52, 128), ARM2, .08, .09, 3, 4, (58, 122), name="HelmMid")
plate(skull, 3.35, 5.35, (42, 138), ARM, .05, .08, 4, 4, (55, 125), name="HelmSnout")
plate(skull, 2.1, 3.25, (86, 94), CYAN, .165, .02, 3, 1, bevel=0, name="HelmGlow"); plate(skull, 3.5, 5.2, (86, 94), CYAN, .122, .02, 4, 1, bevel=0, name="SnoutGlow")
both(skull, .45, 1.45, (-32, 30), ARM, (-8, 22), off=.07, th=.1)          # cheek guard
both(skull, .75, 1.3, (-6, 4), PINK, off=.18, th=.02, bevel=0)
both(skull, 1.55, 2.95, (-2, 46), CLAW, (4, 26), off=.03, th=.05, name="Socket")
both(skull, 1.78, 2.72, (8, 30), EYE, (10, 14), off=.085, th=.02, bevel=0, name="Eye")
both(skull, 1.4, 3.15, (33, 58), ARM, (15, 50), off=.09, th=.13, nt=4, name="AngryBrow")
for sd in (-1, 1):                                                         # helmet fins
    a = 180 if sd < 0 else 0
    p = skull.P(2.1, 180 - 17 if sd < 0 else 17, .0)
    ax = Vector((.35, sd, .12))
    pass
    cone(p + Vector((-.3, sd * .02, .3)), p + Vector((-1.25, sd * .22, .85)), .13, ARM, 5, (0, 0, .06), "HelmFin")
    cone(p + Vector((-.45, sd * .05, .05)), p + Vector((-1.2, sd * .28, .35)), .09, ARM2, 5, (0, 0, .04), "HelmFin")
    cyl(skull.P(5.35, 180 - 28 if sd < 0 else 28, .0), (.3, sd, .3), .05, .05, CLAW, 10)
# jaw: cybernetic mandible
plate(jaw, 2.6, 4.85, (-172, -8), ARM, .03, .07, 4, 6, (-165, -15), name="Mandible")
both(jaw, .75, 2.5, (-40, 12), ARM2, (-30, 0), off=.035, th=.07)
both(jaw, 2.8, 4.3, (-32, -22), CYAN, off=.105, th=.02, bevel=0)
for sd in (-1, 1):
    p = H + Vector((-.02, sd * .58, -.02)); cyl(p, (0, 1, 0), .24, .2, STEEL, 12); cyl(p + Vector((0, sd * .1, 0)), (0, 1, 0), .13, .06, PINK, 12)

# segmented neck and back
for i, (t0, t1) in enumerate(((8.95, 9.55), (8.4, 9.05), (7.85, 8.5))):
    plate(body, t0, t1, (28, 152), ARM2 if i == 1 else ARM, .09 + .03 * i, .09, 2, 7, (22, 158), name="NeckPlate")
plate(body, 6.35, 7.95, (22, 158), ARM, .13, .12, 3, 8, (14, 166), name="BackMain")
plate(body, 5.0, 6.4, (38, 142), ARM, .1, .11, 3, 6, (28, 152), name="BackMid")
plate(body, 3.9, 5.05, (48, 132), ARM2, .08, .1, 3, 4, (44, 136), name="BackRear")
both(body, 6.55, 7.75, (40, 46), CYAN, off=.255, th=.02, bevel=0)
both(body, 5.2, 6.25, (55, 61), CYAN, off=.215, th=.02, bevel=0)
# flank and chest
both(body, 6.6, 7.75, (-34, 10), ARM2, (-28, 4), off=.07, th=.12)
both(body, 6.85, 7.5, (-20, -14), PINK, off=.2, th=.02, bevel=0)
both(body, 5.55, 6.55, (-22, 20), ARM, (-34, 8), off=.05, th=.09)
plate(body, 7.3, 8.6, (-148, -32), ARM, .07, .12, 3, 7, (-135, -45), name="ChestPlate")
q = body.P(8.05, -90, .2); d = body.frame(8.05)[2] * -1
cyl(q, d, .27, .1, STEEL, 6); cyl(q + d * .05, d, .19, .08, CYAN, 16, "Reactor")
# tail rings
for i in range(9):
    t = .75 + i * .36
    plate(body, t, t + .27, (18, 162), ARM if i % 3 else ARM2, .05, .05 + .008 * i, 1, 6, name="TailPlate")
    if i % 2: plate(body, t + .28, t + .34, (5, 175), PINK, .02, .03, 1, 8, bevel=0)
# dorsal blades
for i in range(13):
    t = 1.3 + i * .6; h = .28 + .5 * math.sin(math.pi * min(i / 11, 1)) ** 1.2
    if 8.4 < t: h *= .8
    dv, _, u = body.frame(t); p = body.P(t, 90, .1)
    o = cone(p - dv * .0, p + u * h - dv * (h * .75), .2 + h * .12, ARM, 4, name="Blade", flat=.32)
    if i % 2 == 0: cone(p + u * .02 + dv * .1, p + u * h * .72 - dv * (h * .32), .1, CYAN, 4, flat=.75)
# legs: greaves, hip pods, joints, pistons
for L, sd in ((legR, -1), (legL, 1)):
    o = 180 if sd < 0 else 0
    ang = (lambda a, b: (o - b, o - a)) if sd < 0 else (lambda a, b: (a, b))
    plate(L, .75, 2.0, ang(-48, 62), ARM, .09, .12, 3, 5, ang(-30, 50), name="Thigh")
    plate(L, .95, 1.75, ang(5, 40), ARM2, .2, .06, 2, 2, ang(5, 34), name="ThighPanel")
    plate(L, .95, 1.8, ang(-18, -10), CYAN, .21, .025, 3, 1, bevel=0)
    plate(L, 2.35, 3.15, ang(20, 160) if sd > 0 else (20, 160), ARM2, .08, .1, 2, 5, name="Knee")
    plate(L, 3.3, 4.75, (-20, 200), ARM, .05, .08, 3, 7, (0, 180), name="Greave")
    plate(L, 3.5, 4.6, (84, 96), CYAN, .13, .02, 3, 1, bevel=0)
    plate(L, 5.35, 6.4, (-30, 210), ARM, .05, .08, 2, 7, name="Metatarsal")
    for t, r in ((3.0, .27), (5.0, .22)):
        p = L.P(t, o, .04); cyl(p, (0, 1, 0), r, .2, STEEL, 12, "Joint"); cyl(p + Vector((0, sd * .11, 0)), (0, 1, 0), r * .55, .05, PINK, 12)
    p, q = L.P(3.0, o - 0, .1), L.P(5.0, o, .1); back = Vector((-.38, 0, .05))
    tube([p + back * .6, (p + q) / 2 + back, q + back * .55], .05, STEEL, "Piston")
for c, dd, ln in feet:
    L = Loft([(*(c + dd * .12), .17, .19, .2, 2), (*(c + dd * ln * .55), .15, .17, .2, 2), (*(c + dd * ln * .95 + Vector((0, 0, -.04))), .13, .14, .14, 2)])
    plate(L, .15, .95, (20, 160), ARM, .03, .06, 1, 4); plate(L, 1.05, 1.75, (25, 155), ARM2, .03, .05, 1, 4)
# arms
for L, sd in ((armR, -1), (armL, 1)):
    plate(L, .1, 1.1, (90, 270) if sd < 0 else (-90, 90), ARM2, .07, .08, 2, 5, name="Pauldron")
    plate(L, 2.1, 3.6, (-30, 210), ARM, .04, .07, 2, 7); plate(L, 2.4, 3.4, (84, 96), PINK, .11, .02, 2, 1, bevel=0)
    for k in (-1, 1):
        p = L.P(4, 0, -.12) + Vector((0, k * .07, 0)); cone(p, p + Vector((.42, k * .1, -.2)), .075, STEEL, 6, (.0, 0, .08), "Blade")
# shoulder cannon + cables
b = body.P(6.75, 122, .3); fw = Vector((1, -.03, .1)).normalized(); c = b + Vector((.15, -.2, .3))
cyl(b + Vector((.05, -.08, .06)), (0, -.35, 1), .2, .4, STEEL, 10)
cyl(c, fw, .24, 1.0, ARM, 8, "Cannon"); cyl(c - fw * .55, fw, .19, .25, ARM2, 8)
cyl(c + fw * .85, fw, .13, .8, STEEL, 10); cyl(c + fw * 1.3, fw, .18, .24, ARM, 8); cyl(c + fw * 1.43, fw, .115, .04, CYAN, 12)
for k in (.6, .78, .96): cyl(c + fw * k, fw, .16, .06, CYAN, 12)
for sd in (-1, 1):
    A = lambda t, a, o=.1: body.P(t, 180 - a if sd < 0 else a, o)
    tube([A(9.6, 0), A(9.0, -8, .2), A(8.4, -14, .24), A(7.8, -4, .2), A(7.5, 5, .1)], .055, CLAW)
    tube([A(9.65, 14), A(9.0, 8, .22), A(8.4, 4, .24), A(7.8, 10, .2)], .045, PINK)

# ---------- set ----------
if VIEW == "hero":
    m, n, l = new_mat("Sky")
    g = n.new("ShaderNodeNewGeometry"); sp = n.new("ShaderNodeSeparateXYZ"); l.new(g.outputs["Position"], sp.inputs[0])
    mr = n.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -2; mr.inputs[2].default_value = 34; l.new(sp.outputs[2], mr.inputs[0])
    r = ramp(n, [(0, lin("#d8387f")), (.16, lin("#a02c80")), (.28, lin("#6c2580")), (.42, lin("#432070")), (.6, lin("#28184f")), (.8, lin("#170f35"))]); l.new(mr.outputs[0], r.inputs[0])
    e = n.new("ShaderNodeEmission"); l.new(r.outputs[0], e.inputs[0]); o = n.new("ShaderNodeOutputMaterial"); l.new(e.outputs[0], o.inputs[0]); SKY = m
    vd = Vector((-.8, 1, 0)).normalized(); rt = Vector((vd.y, -vd.x, 0))
    def card(dist, x0, x1, z0, z1, mat, name="BG"):
        c0 = vd * dist; o = mesh(name, [c0 + rt * x0 + Vector((0, 0, z0)), c0 + rt * x1 + Vector((0, 0, z0)), c0 + rt * x1 + Vector((0, 0, z1)), c0 + rt * x0 + Vector((0, 0, z1))], [(0, 1, 2, 3)], mat); bgs.append(o); return o
    bgs = []
    card(60, -90, 90, -20, 70, SKY)
    sun = cyl(vd * 58 + rt * 3 + Vector((0, 0, 11)), vd, 11, .1, glow("Moon", "#ffb35c"), 96, "Moon"); bgs.append(sun)
    for i in range(6): card(57.5, -9, 15, 1.5 + i * 1.7, 1.5 + i * 1.7 + .75 - i * .1, glow("MoonBand", "#c9347f"))
    for layer, (dist, col, wc, dens) in enumerate(((50, "#5a2277", ("#ff7ab8",), .22), (40, "#321a58", ("#ffcf5a", "#43e7ff"), .3), (30, "#180f33", ("#43e7ff", "#ff3fa0", "#ffd75a"), .26))):
        bm = glow("City%d" % layer, col); wm = [glow("Win%d%s" % (layer, c), c, .9) for c in wc]
        x = -34
        while x < 34:
            w = random.uniform(2.2, 4.6); mid = abs(x + w / 2) / 20
            h = random.uniform(5, 10) * (.55 + min(mid, 1.2)) + (2 - layer) * 2.2
            card(dist, x, x + w, -4, h, bm)
            if random.random() < .5: card(dist, x + w * .45, x + w * .52, h, h + random.uniform(1, 3), bm)
            wx = x + .35
            while wx < x + w - .5:
                z = 0
                while z < h - .8:
                    if random.random() < dens * .55: card(dist - .1, wx, wx + .32, z, z + .22, random.choice(wm))
                    z += .55
                wx += .55
            if layer == 2 and random.random() < .45:
                z = random.uniform(.45, .7) * h; card(dist - .2, x + w * .7, x + w * .92, z - 1.6, z + 1.2, random.choice((CYAN, PINK)))
            x += w + random.uniform(-.2, .7)
    ground = mesh("Ground", [(-90, -90, 0), (90, -90, 0), (90, 90, 0), (-90, 90, 0)], [(0, 1, 2, 3)], toon("GroundM", "#0b0a1c", "#1d1838", "#1d1838", rim=None))
    bgs.append(ground)
    for i in range(46):   # painted neon reflections on wet street
        a = random.uniform(-13, 13); q = random.uniform(-6, 12); w = random.uniform(.4, 2.6); c0 = vd * q + rt * a
        o = mesh("Puddle", [c0 - rt * w, c0 + vd * .05, c0 + rt * w, c0 - vd * .05], [(0, 1, 2, 3)], random.choice((glow("pc", "#1f7f9c"), glow("pp", "#8a2468"), glow("pv", "#3a2a70")))); o.location.z = .012; bgs.append(o)
    col = bpy.data.collections.new("Backdrop"); S.collection.children.link(col)
    for o in bgs:
        S.collection.objects.unlink(o); col.objects.link(o); o.visible_shadow = False
else:
    w = bpy.data.worlds.new("W"); S.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = lin("#39324f")
    col = None

# ---------- light, camera, render ----------
su = bpy.data.lights.new("Key", "SUN"); su.energy = 3.6; su.angle = 0
so = bpy.data.objects.new("Key", su); S.collection.objects.link(so)
so.rotation_euler = Vector((-.62, .62, -.75)).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam
if VIEW == "hero":
    tgt, pos, cam.data.lens = Vector((.95, 0, 3.55)), Vector((13.0, -15.2, 1.7)), 46
elif VIEW == "side":
    tgt, pos, cam.data.lens = Vector((-.1, 0, 3.4)), Vector((-.1, -30, 3.6)), 75
else:
    tgt, pos, cam.data.lens = Vector((5.0, 0, 5.3)), Vector((10.5, -8, 5.6)), 75
cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = 400
S.render.engine = "BLENDER_EEVEE"
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1920, 1200, SCALE
S.view_settings.view_transform = "Standard"
S.eevee.taa_render_samples = 32
S.render.use_freestyle = True
vl = S.view_layers[0]; fs = vl.freestyle_settings; fs.crease_angle = math.radians(128)
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Ink")
ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True; ls.select_external_contour = True
if col:
    ls.select_by_collection = True; ls.collection = col; ls.collection_negation = "EXCLUSIVE"
if not ls.linestyle: ls.linestyle = bpy.data.linestyles.new("Ink")
ls.linestyle.color = (.006, .004, .015); ls.linestyle.thickness = 3.0 * SCALE / 100
S.render.image_settings.file_format = "PNG"; S.render.filepath = OUT
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
bpy.ops.render.render(write_still=True)
print("DONE")
