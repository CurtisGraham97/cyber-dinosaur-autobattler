"""Builds the base ankylosaur in the T. rex's cel/ink style.

    blender -b ../../trex_base/source/trex_base.blend --python build_ankylo.py -- [--draft]

Starts from trex_base.blend so the shader, light, stage and Freestyle pens are the
same ones. Writes ankylo_base.blend here, ../textures/*.png, ../ankylo_base.glb and
the preview renders in assets/concept/ankylo_v1. --draft: small textures, no GLB.

Metres, Blender Z up, facing +X, feet on Z = 0 (same as the T. rex).
Proportions are written in side-view layout units (u, v): u runs nose to tail, v runs
downwards, 1 unit = 5.5 mm, ground at v = 710.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DRAFT = "--draft" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEX = os.path.join(ROOT, "textures")
SHOTS = os.path.join(ROOT, "..", "..", "concept", "ankylo_v1")
for d in (TEX, SHOTS):
    os.makedirs(d, exist_ok=True)
SIZE = 2048 if DRAFT else 4096
S = 0.0055
VOXEL = 0.022
INK = "#17121c"
random.seed(7)


def P(u, v, y=0.0):
    return Vector(((910 - u) * S, y, (710 - v) * S))


# ------------------------------------------------------------------ proportions
# u, top v, bottom v, half width in metres
BODY = np.array([
    (372, 492, 566, .20), (420, 478, 574, .29), (470, 466, 584, .40), (530, 447, 600, .58),
    (600, 422, 611, .78), (660, 404, 616, .89), (730, 389, 620, .96), (800, 383, 620, .98),
    (860, 386, 615, .94), (920, 397, 603, .84), (980, 414, 582, .66), (1040, 440, 560, .46),
    (1100, 466, 549, .32), (1160, 490, 552, .235), (1220, 512, 560, .185), (1290, 528, 566, .15),
    (1360, 538, 569, .125), (1430, 548, 576, .11)])
HEAD = np.array([
    (275, 549, 580, .06), (281, 526, 587, .115), (295, 506, 588, .165), (318, 494, 583, .215),
    (345, 487, 579, .27), (372, 483, 575, .315), (396, 485, 571, .32), (416, 494, 564, .26)])
# u, v, y, radius
LIMBS = {
    "front_near": [(588, 540, -.58, .25), (606, 600, -.67, .20), (608, 640, -.70, .15),
                   (577, 659, -.70, .13), (547, 674, -.70, .11), (528, 682, -.70, .105)],
    "front_far": [(610, 550, .58, .25), (634, 615, .67, .18), (641, 660, .69, .13), (634, 692, .69, .12)],
    "hind_near": [(885, 500, -.55, .37), (868, 570, -.64, .30), (878, 622, -.67, .20),
                  (900, 655, -.67, .135), (890, 692, -.67, .125)],
    "hind_far": [(935, 510, .52, .37), (972, 580, .63, .28), (1018, 628, .67, .18),
                 (1044, 660, .67, .13), (1036, 692, .67, .125)],
}
TOES = {"front_near": (-52, -18, 18, 52), "front_far": (-52, -18, 18, 52),
        "hind_near": (-42, 0, 42), "hind_far": (-42, 0, 42)}


def interp(table, u, col):
    """Smooth curve through the table (Catmull-Rom)."""
    x, y = table[:, 0], table[:, col]
    m = np.gradient(y, x)
    u = np.clip(u, x[0], x[-1])
    i = np.clip(np.searchsorted(x, u) - 1, 0, len(x) - 2)
    h = x[i + 1] - x[i]
    t = (u - x[i]) / h
    return ((2 * t**3 - 3 * t**2 + 1) * y[i] + (t**3 - 2 * t**2 + t) * h * m[i]
            + (-2 * t**3 + 3 * t**2) * y[i + 1] + (t**3 - t**2) * h * m[i + 1])


# ------------------------------------------------------------------ body mesh
def loft(bm, table, power):
    us = np.linspace(table[0, 0], table[-1, 0], 90)
    rings = []
    for u in us:
        top, bot, w = (float(interp(table, u, k)) for k in (1, 2, 3))
        ring = []
        for k in range(48):
            a = math.tau * k / 48
            c, s = math.cos(a), math.sin(a)
            y = w * math.copysign(abs(c) ** (2 / power), c)
            v = (top + bot) / 2 - (bot - top) / 2 * math.copysign(abs(s) ** (2 / power), s)
            ring.append(bm.verts.new(P(u, v, y)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(48):
            bm.faces.new((a[k], a[k - 1], b[k - 1], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])


def blob(bm, at, r):
    vs = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)["verts"]
    for v in vs:
        v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2])) + at


def link(name, me, coll):
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections[coll].objects.link(ob)
    return ob


def activate(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


for ob in list(bpy.data.objects):
    if ob.name not in ("Cam", "Key", "Stage") and not ob.name.startswith(("Eyeball", "EyeRim", "Pupil")):
        bpy.data.objects.remove(ob)

bm = bmesh.new()
loft(bm, BODY, 2.15)
loft(bm, HEAD, 2.7)
limb_pts = []
for name, pts in LIMBS.items():
    for a, b in zip(pts, pts[1:]):
        for k in range(10):
            t = k / 10
            q = [a[i] * (1 - t) + b[i] * t for i in range(4)]
            limb_pts.append((P(*q[:3]), q[3]))
    limb_pts.append((P(*pts[-1][:3]), pts[-1][3]))
for at, r in limb_pts:
    blob(bm, at, (r, r * .84, r))
claws = []
for name, angles in TOES.items():
    u, v, y, r = LIMBS[name][-1]
    for deg in angles:
        d = Vector((math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0))
        z = P(u, v).z if name == "front_near" else .062
        c = P(u, v, y) + d * r * .95
        c.z = z
        blob(bm, c, (.078, .062, .062))
        claws.append((c + d * .055 + Vector((0, 0, -.004)), d))
for s in (-1, 1):
    blob(bm, P(345, 498, s * .235), (.12, .055, .05))   # brow
    blob(bm, P(372, 545, s * .27), (.12, .07, .11))      # cheek
    blob(bm, P(1452, 566, s * .15), (.27, .19, .135))    # club, main knobs
blob(bm, P(1517, 574), (.15, .17, .095))                 # club, end knob
me = bpy.data.meshes.new("Ankylo_Body")
bm.to_mesh(me)
bm.free()
body = link("Ankylo_Body", me, "Body")
activate(body)
m = body.modifiers.new("remesh", "REMESH")
m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", VOXEL, True
bpy.ops.object.modifier_apply(modifier="remesh")
me = body.data
vg = body.vertex_groups.new(name="soft")
for v in me.vertices:
    u = 910 - v.co.x / S
    feet = v.co.z < .2 or (u < 560 and v.co.z < .35)
    vg.add([v.index], .25 if feet else .3 if u < 385 else 1.0, "REPLACE")
m = body.modifiers.new("smooth", "SMOOTH")
m.factor, m.iterations, m.vertex_group = .5, 26, "soft"
bpy.ops.object.modifier_apply(modifier="smooth")
body.vertex_groups.clear()


def mouth_v(u):
    """Height of the mouth line, curling up at the cheek."""
    return 561 + (u - 300) * .03 - np.clip((u - 330) / 34, 0, 1) ** 2 * 17


co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
nr = np.empty_like(co).ravel()
me.vertices.foreach_get("normal", nr)
nr = nr.reshape(-1, 3)
U, V = 910 - co[:, 0] / S, 710 - co[:, 2] / S
crease = np.exp(-((V - mouth_v(U)) / 3.0) ** 2) * (U < 368) * np.clip((368 - U) / 12, 0, 1)
co -= nr * (crease * .02)[:, None]
co[:, 2] = np.maximum(co[:, 2], 0)
me.vertices.foreach_set("co", co.ravel())
me.update()


def attr(mesh, name, values):
    a = mesh.attributes.new(name, "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(values, dtype=np.float32))


top, bot = interp(BODY, U, 1), interp(BODY, U, 2)
dors = ((top + bot) / 2 - V) / ((bot - top) / 2)
limit = np.interp(U, [390, 500, 600, 760, 830, 900, 1000, 1080, 1200, 1400],
                  [.22, .12, .06, .06, .26, .46, .42, .26, .12, 0])
limb = np.min([np.linalg.norm(co - np.array(at), axis=1) / r for at, r in limb_pts], axis=0)
attr(me, "edge", dors - limit)
attr(me, "dors", dors)
attr(me, "limb", limb)
attr(me, "u", U)
attr(me, "mouth", V - mouth_v(U))
attr(me, "beak", np.minimum(306 + np.clip(V - 550, 0, 40) * .55 - U, V - 549 + np.clip(290 - U, 0, 12) * 1.2))

# ------------------------------------------------------------------ armour
bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
arm = bmesh.new()
L_RIM = arm.verts.layers.float.new("rim")
L_HT = arm.verts.layers.float.new("ht")
L_VAR = arm.verts.layers.float.new("var")
L_KEEL = arm.verts.layers.float.new("keel")
L_CLAW = arm.verts.layers.float.new("claw")


def scute(at, n, back, length, width, height, square=2.2, tip=None, sharp=1.0):
    """Keeled plate moulded onto the skin at `at`. `back` is its long axis; `tip`, if
    given, is the direction a horn leans in."""
    if tip:  # make up for the part that is sunk into the skin
        length, width, height = length * 1.25, width * 1.25, height * 1.2 + .06
    n = n.normalized()
    a = (back - n * back.dot(n)).normalized()
    b = n.cross(a)
    lean = (tip.normalized() if tip else (n + a * .35).normalized()) * height
    var = random.random()
    R, K = 10, 28
    prev = None
    centre = None
    for i in range(R + 1):
        r = 1 - i / R
        ring = []
        for k in range(1 if i == R else K):
            t = math.tau * k / K
            c, s = math.cos(t), math.sin(t)
            wob = 1 + .05 * math.sin(3 * t + var * 9) + .03 * math.sin(5 * t + var * 20)
            p = r * wob
            x = p * math.copysign(abs(c) ** (2 / square), c)
            y = p * math.copysign(abs(s) ** (2 / square), s)
            base = at + a * x * length / 2 + b * y * width / 2
            # Horns are plain cones sunk into the skin; plates follow its curve
            hit = None if tip else bvh.ray_cast(base + n * .25, -n, .6)[0]
            if tip:
                base -= n * .06
            if hit and (hit - base).length < .14:
                base = hit
            if tip:
                h = (1 - r) ** sharp
            else:
                h = .24 * min(1, (1 - r) * 5) + 1.0 * max(0, 1 - abs(y) * 1.06) * max(0, 1 - abs(x) ** 2.6) ** .7
            v = arm.verts.new(base + (lean * h if i else -n * .012))
            v[L_RIM], v[L_HT], v[L_VAR], v[L_KEEL] = r, h, var, y
            ring.append(v)
        if prev:
            for k in range(K):
                j = (k + 1) % K
                if len(ring) == 1:
                    arm.faces.new((prev[k], prev[j], ring[0]))
                else:
                    arm.faces.new((prev[k], prev[j], ring[j], ring[k]))
        prev = ring


def on_body(u, deg, side):
    """Skin point at u, `deg` round from the top of the back."""
    c = P(u, float(interp(BODY, u, 1) + interp(BODY, u, 2)) / 2)
    d = Vector((0, side * math.sin(math.radians(deg)), math.cos(math.radians(deg))))
    hit, n, _, _ = bvh.ray_cast(c + d * 3, -d)
    return hit, n


def side_hit(u, v, side):
    hit, n, _, _ = bvh.ray_cast(P(u, v, side * 3), Vector((0, -side, 0)))
    return hit, n


BACK = Vector((-1, 0, 0))
# degrees from the top, then (u, length, width, height) in layout units
ROWS = [
    (17, [(497, 50, 36, 13), (571, 56, 38, 15), (645, 64, 42, 18), (720, 60, 42, 17), (793, 58, 42, 18),
          (864, 42, 32, 15), (926, 50, 34, 16), (990, 46, 30, 15), (1048, 38, 25, 13), (1096, 31, 20, 11),
          (1141, 26, 17, 10), (1184, 22, 14, 8), (1223, 19, 12, 7), (1259, 17, 11, 7), (1298, 16, 10, 6),
          (1340, 15, 10, 6)]),
    (45, [(605, 44, 32, 12), (720, 50, 36, 15), (794, 60, 40, 17), (863, 44, 32, 13), (921, 50, 34, 15),
          (985, 48, 32, 14)]),
    (68, [(570, 54, 42, 16), (639, 66, 44, 19), (721, 62, 42, 18), (793, 58, 38, 17), (859, 48, 32, 14),
          (921, 52, 34, 15), (993, 54, 34, 15), (1053, 40, 36, 17), (1092, 32, 26, 14), (1135, 34, 27, 14),
          (1187, 28, 22, 12), (1225, 21, 16, 10), (1259, 19, 13, 8), (1294, 16, 11, 7), (1336, 16, 11, 6),
          (1376, 14, 9, 6)]),
    (100, [(585, 46, 28, 14), (649, 50, 28, 15), (722, 54, 30, 17), (790, 46, 30, 16)]),
]
for side in (-1, 1):
    for deg, row in ROWS:
        for u, l, w, h in row:
            at, n = on_body(u, deg + random.uniform(-2, 2), side)
            scute(at, n, BACK + Vector((0, 0, random.uniform(-.1, .1))), l * S, w * S, h * S)
    # Two neck half-rings of big square plates
    for u, deg, l, w, h in ((428, 22, 44, 36, 13), (436, 66, 50, 44, 15), (505, 63, 68, 48, 18)):
        at, n = on_body(u, deg, side)
        scute(at, n, BACK, l * S, w * S, h * S, square=4)
    for u, v, l, w, h in ((443, 549, 34, 30, 24), (519, 562, 36, 22, 17)):
        at, n = side_hit(u, v, side)
        scute(at, n, BACK, l * S, w * S, h * S, tip=n + BACK * .5 + Vector((0, 0, -.15)), sharp=1.1)
    # Skull horns: one up and back, one out and back
    at, n = side_hit(382, 497, side)
    n = (n + Vector((-.1, 0, 1.0))).normalized()
    scute(at, n, BACK, 34 * S, 27 * S, 30 * S, tip=Vector((-.45, side * .42, .85)), sharp=1.1)
    at, n = side_hit(382, 535, side)
    scute(at, n, BACK, 34 * S, 27 * S, 27 * S, tip=Vector((-.62, side * .75, -.22)), sharp=1.1)
    # Forelimb studs
    near = side < 0
    studs = ((601, 577, 17), (622, 607, 17), (592, 651, 20), (573, 654, 13), (563, 644, 14), (549, 650, 12)) if near \
        else ((622, 580, 17), (636, 607, 17), (643, 634, 17), (633, 645, 13))
    for u, v, l in studs:
        at, n = side_hit(u, v, side)
        scute(at, n, BACK, l * S, l * .72 * S, 6 * S)

for at, d in claws:
    vs = bmesh.ops.create_uvsphere(arm, u_segments=14, v_segments=8, radius=1)["verts"]
    side = d.cross(Vector((0, 0, 1)))
    for v in vs:
        q = v.co.copy()
        v.co = at + d * q.x * .078 + side * q.y * .05 + Vector((0, 0, q.z * .043 - max(q.x, 0) ** 2 * .022))
        v.co.z = max(v.co.z, .003)
        v[L_CLAW], v[L_RIM], v[L_HT] = 1, .5, .5
bmesh.ops.recalc_face_normals(arm, faces=arm.faces)
me = bpy.data.meshes.new("Ankylo_Armour")
arm.to_mesh(me)
arm.free()
me.shade_smooth()
armour = link("Ankylo_Armour", me, "Body")
me.set_sharp_from_angle(angle=math.radians(32))

# ------------------------------------------------------------------ eyes
EYE = {}
for side, end in ((-1, ""), (1, ".001")):
    hit, n = side_hit(342, 513, side)
    EYE[side] = hit
    out = Vector((n.x, n.y, 0)).normalized()
    c = hit - out * .018
    for part, off, scale in (("Eyeball", 0, .9), ("EyeRim", -.013, .95), ("Pupil", .0325, .9)):
        ob = bpy.data.objects[part + end]
        ob.location = c + out * off
        ob.rotation_euler = (0, 0, -side * math.atan2(out.x, abs(out.y))) if part == "Pupil" else (0, 0, 0)
        ob.scale = [k * scale for k in ob.scale]

# ------------------------------------------------------------------ UVs: one atlas for skin and armour
for ob in (body, armour):
    while ob.data.uv_layers:
        ob.data.uv_layers.remove(ob.data.uv_layers[0])
    ob.data.uv_layers.new(name="UVMap")
activate(body, armour)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.0015, area_weight=.3)
bpy.ops.object.mode_set(mode="OBJECT")


# ------------------------------------------------------------------ paint
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c) + (1.0,)


class Paint:
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
        geo = self.new("NewGeometry")
        self.pos, self.nrm = geo.outputs["Position"], geo.outputs["Normal"]

    def new(self, kind, **kw):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = lin(v) if isinstance(v, str) else v

    def m(self, op, a, b=0.0):
        n = self.new("Math", operation=op)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[0]

    def v(self, op, a, b):
        n = self.new("VectorMath", operation=op)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs["Value"] if op == "DISTANCE" else n.outputs["Vector"]

    def gt(self, a, b):
        return self.m("GREATER_THAN", a, b)

    def lt(self, a, b):
        return self.m("LESS_THAN", a, b)

    def both(self, *f):
        out = f[0]
        for g in f[1:]:
            out = self.m("MULTIPLY", out, g)
        return out

    def any(self, *f):
        out = f[0]
        for g in f[1:]:
            out = self.m("MAXIMUM", out, g)
        return out

    def mix(self, f, a, b):
        n = self.new("Mix", data_type="RGBA")
        for i, v in ((0, f), (6, a), (7, b)):
            self.put(n.inputs[i], v)
        return n.outputs[2]

    def noise(self, scale, detail=2.0, stretch=(1, 1, 1), offset=0.0):
        n = self.new("TexNoise")
        self.put(n.inputs["Vector"], self.v("ADD", self.v("MULTIPLY", self.pos, stretch), (offset, offset * 1.7, offset * .6)))
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        return n.outputs[0]

    def cells(self, scale):
        n = self.new("TexVoronoi", feature="DISTANCE_TO_EDGE")
        w = self.new("TexNoise")
        self.put(w.inputs["Vector"], self.pos)
        w.inputs["Scale"].default_value = 5
        self.put(n.inputs["Vector"], self.v("ADD", self.pos, self.v("MULTIPLY", w.outputs[1], (.05, .05, .05))))
        n.inputs["Scale"].default_value = scale
        return self.m("DIVIDE", n.outputs["Distance"], scale)

    def attr(self, name):
        return self.new("Attribute", attribute_name=name).outputs["Fac"]

    def near(self, u, v, r):
        """Distance to a spot on either side of the head, 1 at radius r (metres)."""
        s = self.new("SeparateXYZ")
        self.put(s.inputs[0], self.pos)
        c = self.new("CombineXYZ")
        self.put(c.inputs[0], s.outputs[0])
        self.put(c.inputs[2], s.outputs[2])
        return self.m("DIVIDE", self.v("DISTANCE", c.outputs[0], P(u, v)), r)

    def finish(self, colour, ink, height, dist):
        self.out = self.new("OutputMaterial")
        self.shaders = {}
        for name, val in (("colour", colour), ("ink", ink)):
            e = self.new("Emission")
            self.put(e.inputs[0], val)
            self.shaders[name] = e
        b = self.new("Bump")
        b.inputs["Distance"].default_value = dist
        self.put(b.inputs["Height"], height)
        d = self.new("BsdfDiffuse")
        self.put(d.inputs["Normal"], b.outputs[0])
        self.shaders["normal"] = d
        self.img = self.new("TexImage")
        self.t.nodes.active = self.img
        return self

    def use(self, name, image):
        self.t.links.new(self.shaders[name].outputs[0], self.out.inputs[0])
        self.img.image = image


def paint_hide():
    p = Paint("Bake_Hide")
    edge, dors, limb, u = (p.attr(k) for k in ("edge", "dors", "limb", "u"))
    head, club = p.lt(u, 392), p.gt(u, 1402)
    trunk = p.both(p.m("SUBTRACT", 1, head), p.gt(dors, -1.02))
    # Yellow-olive flanks with soft-edged mottling
    c = p.mix(p.gt(p.noise(4.5, 3), .56), "#bda250", "#a98d43")
    c = p.mix(p.gt(p.noise(7, 3, offset=5), .66), c, "#d3bd6c")
    # Pale underside
    belly = p.both(p.lt(p.m("ADD", dors, p.m("MULTIPLY", p.noise(3, 2), .16)), -.50), p.gt(limb, 1.12), p.lt(u, 1060), p.gt(u, 400), p.gt(dors, -1.12))
    throat = p.both(head, p.gt(p.m("ADD", p.attr("mouth"), p.m("MULTIPLY", p.noise(7, 2), 8)), 20))
    c = p.mix(p.any(belly, throat), c, p.mix(p.gt(p.noise(8, 2, offset=3), .62), "#ddd2b8", "#cfc3a8"))
    # Dark back running down the flanks in drips
    drip = p.m("MULTIPLY", p.m("SUBTRACT", p.noise(5.2, 1.5, (1, .12, .16), 2), .5), 2.5)
    e = p.m("ADD", edge, drip)
    c = p.mix(p.both(trunk, p.gt(e, -.24)), c, "#857336")
    dark = p.both(trunk, p.gt(e, 0))
    legband = p.both(p.lt(dors, -.75), p.gt(p.noise(2.6, 1.5, (.8, .5, 1.5), 11), .60))
    tiles = p.both(head, p.lt(p.attr("mouth"), -14), p.gt(p.noise(9, 2, offset=8), .54))
    darks = p.any(dark, legband, tiles)
    c = p.mix(darks, c, "#4b3c2b")
    c = p.mix(p.both(darks, p.gt(p.noise(9, 2, offset=17), .69)), c, "#8b7a50")
    c = p.mix(club, c, p.mix(p.gt(p.noise(5, 3), .53), "#74634a", "#5d4d3b"))
    c = p.mix(p.both(club, p.gt(p.noise(9, 2, offset=4), .66)), c, "#93815f")
    # Eye socket, nostril, beak
    c = p.mix(p.lt(p.near(342, 512, .062), 1), c, "#6d5c30")
    c = p.mix(p.lt(p.near(342, 512, .046), 1), c, "#3a2d24")
    beak = p.gt(p.attr("beak"), 0)
    c = p.mix(beak, c, p.mix(p.gt(p.noise(14, 2, (1, 1, .3)), .56), "#4a4038", "#665a4c"))
    c = p.mix(p.lt(p.near(290, 527, .013), 1), c, "#1e1618")

    scale, plate = p.cells(6.5), p.cells(11)
    broken = p.gt(p.noise(1.6, 2, offset=6), .40)
    net = p.both(p.lt(scale, p.m("MULTIPLY", p.noise(4, 1), .0068)), broken, p.m("SUBTRACT", 1, head))
    skull = p.both(p.lt(plate, .0035), head, p.lt(p.attr("mouth"), -6), p.m("SUBTRACT", 1, beak))
    pebble = p.both(p.lt(p.cells(17), .003), p.gt(edge, .1), p.gt(p.noise(1.8, 2, offset=14), .52), p.m("SUBTRACT", 1, head))
    # Skin folds: rings round the neck, tail and legs, broken up by noise
    wave = p.m("ADD", u, p.m("MULTIPLY", p.noise(3, 2), 26))
    fold = p.both(p.lt(p.m("ABSOLUTE", p.m("SUBTRACT", p.m("FRACT", p.m("DIVIDE", wave, 21)), .5)), .035),
                  p.gt(p.noise(3.2, 1, offset=9), .56), p.lt(dors, .55), p.gt(dors, -1.0),
                  p.any(p.both(p.gt(u, 402), p.lt(u, 560)), p.both(p.gt(u, 1040), p.lt(u, 1400))))
    v = p.new("SeparateXYZ")
    p.put(v.inputs[0], p.pos)
    ring = p.m("ADD", v.outputs[2], p.m("MULTIPLY", p.noise(4, 2), .10))
    legfold = p.both(p.lt(p.m("ABSOLUTE", p.m("SUBTRACT", p.m("FRACT", p.m("DIVIDE", ring, .085)), .5)), .045),
                     p.lt(dors, -1.05), p.gt(p.noise(4, 1, offset=19), .5))
    mouth = p.both(p.lt(p.m("ABSOLUTE", p.attr("mouth")), 1.7), p.lt(u, 366))
    lip = p.both(p.lt(p.m("ABSOLUTE", p.attr("beak")), .9), p.gt(u, 280), p.lt(u, 324))
    strong = p.any(fold, legfold, mouth, lip)
    ink = p.m("MINIMUM", p.any(p.m("MULTIPLY", p.any(net, pebble), .55), p.m("MULTIPLY", skull, .8), strong), 1)
    h = p.m("ADD", p.m("MINIMUM", p.m("DIVIDE", scale, .035), 1), p.m("MULTIPLY", p.noise(9, 3), .5))
    return p.finish(c, ink, h, .02)


def paint_armour():
    p = Paint("Bake_Armour")
    rim, ht, var, keel, claw = (p.attr(k) for k in ("rim", "ht", "var", "keel", "claw"))
    wob = p.m("MULTIPLY", p.m("SUBTRACT", p.noise(9, 3), .5), .55)
    t = p.m("ADD", ht, wob)
    c = p.mix(p.gt(t, .36), "#8d8371", "#b3a992")
    c = p.mix(p.gt(t, .86), c, "#d6ccb4")
    c = p.mix(p.both(p.gt(var, .6), p.gt(p.noise(8, 2, offset=4), .60)), c, "#9c8d6c")
    c = p.mix(p.gt(p.noise(16, 2, offset=2), .70), c, "#766b5a")
    c = p.mix(claw, c, p.mix(p.gt(p.noise(12, 1), .5), "#5b5650", "#77716a"))
    # Heavy line where the plate meets the skin, short pen strokes running up it
    base = p.both(p.gt(rim, .90), p.lt(claw, .5))
    stroke = p.both(p.lt(p.m("ABSOLUTE", p.m("SUBTRACT", p.m("FRACT", p.m("ADD", p.m("MULTIPLY", keel, 3.2), p.noise(6, 2))), .5)), .045),
                    p.gt(rim, .22), p.gt(p.noise(7, 1, offset=5), .52), p.lt(claw, .5))
    ink = p.any(base, p.m("MULTIPLY", stroke, .55))
    return p.finish(c, ink, p.noise(14, 3), .02)


hide, plates = paint_hide(), paint_armour()
for ob, p in ((body, hide), (armour, plates)):
    ob.data.materials.clear()
    ob.data.materials.append(p.mat)

sc = bpy.context.scene
engine = sc.render.engine
sc.render.engine = "CYCLES"
sc.render.bake.margin = 10
sc.render.bake.normal_space = "TANGENT"
images = {}
for name in ("colour", "ink", "normal"):
    img = bpy.data.images.new("ankylo_" + name, SIZE, SIZE, alpha=False)
    if name != "colour":
        img.colorspace_settings.name = "Non-Color"
    for p in (hide, plates):
        p.use(name, img)
    sc.cycles.samples = 4
    activate(body, armour)
    bpy.ops.object.bake(type="NORMAL" if name == "normal" else "EMIT", use_clear=True)
    img.filepath_raw = os.path.join(TEX, "ankylo_%s.png" % name)
    img.file_format = "PNG"
    img.save()
    images[name] = img
    print("BAKED", name)
sc.render.engine = engine

# The T. rex's own cel shader with the new atlas plugged in
cel = bpy.data.materials["Hide"]
# Its rim light is tuned for a narrow back; on this broad one it needs a tighter cut-off
cel.node_tree.nodes["Math.005"].inputs[1].default_value = .80
for n in cel.node_tree.nodes:
    if n.type == "TEX_IMAGE":
        n.image = images[n.image.name.split("_")[1].split(".")[0]]
for ob in (body, armour):
    ob.data.materials.clear()
    ob.data.materials.append(cel)
for p in (hide, plates):
    bpy.data.materials.remove(p.mat)
for ob in (body, armour):
    for name in ("edge", "dors", "limb", "u", "mouth", "beak", "rim", "ht", "var", "keel", "claw"):
        if name in ob.data.attributes:
            ob.data.attributes.remove(ob.data.attributes[name])

# ------------------------------------------------------------------ previews
cam = bpy.data.objects["Cam"]


def shoot(name, target, azimuth, elevation, dist, lens=160):
    a, e = math.radians(azimuth), math.radians(elevation)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.render.filepath = os.path.join(SHOTS, "ankylo_v1_%s.png" % name)
    bpy.ops.render.render(write_still=True)


shoot("three_quarter", (.1, 0, .85), 32, 14, 30)
shoot("head", (2.85, 0, .95), 28, 6, 12)
shoot("head_front", (2.6, 0, .95), 72, 10, 14)
shoot("back", (0, 0, .8), -40, 32, 31)
shoot("side", (-.05, 0, .85), 0, 1.5, 34)
print("FACES", len(body.data.polygons), len(armour.data.polygons))

if not DRAFT:
    bpy.data.orphans_purge(do_recursive=True)
    path = os.path.join(HERE, "ankylo_base.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)

    # Game copy: lighter skin, ink flattened into the colour map
    px = {k: np.empty(SIZE * SIZE * 4, dtype=np.float32) for k in ("colour", "ink")}
    for k, a in px.items():
        images[k].pixels.foreach_get(a)
    col, ink = px["colour"].reshape(-1, 4), px["ink"].reshape(-1, 4)[:, :1]
    col[:, :3] = col[:, :3] * (1 - ink) + np.array([int(INK[i:i + 2], 16) / 255 for i in (1, 3, 5)]) * ink
    game = bpy.data.images.new("ankylo_game", SIZE, SIZE, alpha=False)
    game.pixels.foreach_set(col.ravel())
    game.scale(2048, 2048)
    game.pack()
    mat = bpy.data.materials.new("Ankylo")
    mat.use_nodes = True
    t = mat.node_tree
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 1
    tex = t.nodes.new("ShaderNodeTexImage")
    tex.image = game
    t.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    for ob in (body, armour):
        ob.data.materials[0] = mat
    body.modifiers.new("game", "DECIMATE").ratio = .18
    armour.modifiers.new("game", "DECIMATE").ratio = .2
    for name, colour in (("Eye.001", "#ffb21f"), ("Black", INK)):
        m = bpy.data.materials[name].node_tree
        flat = m.nodes.new("ShaderNodeBsdfPrincipled")
        flat.inputs["Base Color"].default_value = lin(colour)
        flat.inputs["Roughness"].default_value = 1
        out = next(n for n in m.nodes if n.type == "OUTPUT_MATERIAL")
        m.links.new(flat.outputs[0], out.inputs[0])
    eyes = [o for o in bpy.data.objects if o.name.startswith(("Eyeball", "EyeRim", "Pupil"))]
    for o in eyes:
        o.modifiers.new("game", "DECIMATE").ratio = .06
    activate(body, armour, *eyes)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "ankylo_base.glb"), use_selection=True, export_apply=True)
