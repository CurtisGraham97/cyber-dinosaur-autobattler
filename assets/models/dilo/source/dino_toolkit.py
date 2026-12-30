# Shared cel/ink node helpers and loft geometry used by the dinosaur build scripts (same toolkit as trex_base).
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


# ---------- node-graph helper ----------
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

