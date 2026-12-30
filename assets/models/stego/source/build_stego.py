"""Models, paints and rigs the Stegosaurus. animate_stego.py then adds the clips and exports.

    blender -b ../../../../unused_assets/models/trex_base/source/trex_base.blend --python build_stego.py -- [--draft] [--no-rig]

Starts from trex_base.blend for the shared cel shader, light and ink pens. Reuses the
painter from ankylo_base/source/build_ankylo.py. Writes stego_model.blend (full detail,
control rig, light game meshes) and textures here, and renders in assets/concept/stego.

Metres, Z up, facing +X, hips over the origin, modelled in a neutral stand.
"""
import ast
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
MODELS = os.path.dirname(os.path.dirname(HERE))
SHOTS = os.path.join(MODELS, "..", "concept", "stego")
TEX = os.path.join(HERE, "textures")
for d in (SHOTS, TEX):
    os.makedirs(d, exist_ok=True)
SIZE = 2048 if DRAFT else 4096
VOXEL = .026
INK = "#17121c"
random.seed(11)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(MODELS, "ankylo", "source"))
import quad_anim

# Shared helpers, lifted from the ankylosaur's build script without running it
WANT = {"interp", "blob", "link", "activate", "attr", "lin", "Paint"}
with open(os.path.join(MODELS, "..", "..", "unused_assets", "models", "ankylo_base", "source", "build_ankylo.py"), encoding="utf-8") as fh:
    tree = ast.parse(fh.read())
tree.body = [n for n in tree.body if getattr(n, "name", None) in WANT]
exec(compile(tree, "build_ankylo.py", "exec"))


def P(x, z, y=0.0):
    return Vector((x, y, z))


# ------------------------------------------------------------------ proportions
# x, top z, bottom z, half width
BODY = np.array([
    (-5.00, 1.80, 1.67, .055), (-4.30, 1.83, 1.60, .10), (-3.60, 1.89, 1.53, .15), (-2.80, 2.02, 1.45, .22),
    (-2.00, 2.22, 1.36, .31), (-1.30, 2.47, 1.24, .46), (-.60, 2.70, 1.10, .66), (0.0, 2.80, .99, .80),
    (.50, 2.74, .90, .86), (1.00, 2.56, .83, .84), (1.50, 2.27, .80, .72), (1.95, 1.95, .83, .54),
    (2.35, 1.69, .91, .38), (2.80, 1.47, .97, .26), (3.20, 1.34, .99, .19), (3.50, 1.28, 1.00, .165)])
HEAD = np.array([
    (3.28, 1.29, 1.01, .14), (3.42, 1.345, .965, .17), (3.58, 1.345, .945, .17), (3.73, 1.275, .945, .14),
    (3.88, 1.19, .945, .112), (3.99, 1.13, .950, .09), (4.06, 1.075, .965, .06)])
# Joints: shoulder/hip, elbow/knee, wrist/ankle, toe tip (x, z, y); then blobs (x, z, y, radius)
LEGS = {
    "front": (("upper_arm", "forearm", "hand"),
              [(1.64, 1.38, .46), (1.47, .80, .60), (1.60, .30, .60), (1.80, .05, .60)],
              [(1.64, 1.38, .46, .33), (1.53, .98, .58, .235), (1.48, .78, .61, .19), (1.55, .52, .605, .145),
               (1.60, .30, .60, .13), (1.63, .13, .60, .145)]),
    "hind": (("thigh", "shin", "foot"),
             [(0.0, 1.82, .44), (.17, 1.10, .60), (-.02, .38, .60), (.20, .05, .60)],
             [(-.02, 1.85, .42, .56), (.08, 1.45, .55, .42), (.15, 1.10, .60, .285), (.06, .75, .60, .205),
              (-.01, .40, .60, .155), (.04, .15, .60, .165)]),
}
TOES = {"front": (-60, -25, 10, 45), "hind": (-40, 0, 40)}
SIDES = ((1, ".L"), (-1, ".R"))


def flip(p, side):
    return (p[0], p[1], p[2] * side) + tuple(p[3:])


def loft(bm, table, power):
    rings = []
    for x in np.linspace(table[0, 0], table[-1, 0], 110):
        top, bot, w = (float(interp(table, x, k)) for k in (1, 2, 3))
        ring = []
        for k in range(48):
            a = math.tau * k / 48
            c, s = math.cos(a), math.sin(a)
            # Ridge-backed: narrower towards the top
            pinch = 1 - .22 * max(s, 0)
            ring.append(bm.verts.new((x, pinch * w * math.copysign(abs(c) ** (2 / power), c),
                                      (top + bot) / 2 + (top - bot) / 2 * math.copysign(abs(s) ** (2 / power), s))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(48):
            bm.faces.new((a[k - 1], a[k], b[k], b[k - 1]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


for ob in list(bpy.data.objects):
    if ob.name not in ("Cam", "Key", "Stage") and not ob.name.startswith(("Eyeball", "EyeRim", "Pupil")):
        bpy.data.objects.remove(ob)
bm = bmesh.new()
loft(bm, BODY, 2.1)
loft(bm, HEAD, 2.5)
limb_pts, claws = [], []
for side, tag in SIDES:
    for name, (_, _, pts) in LEGS.items():
        pts = [flip(p, side) for p in pts]
        for a, b in zip(pts, pts[1:]):
            for k in range(10):
                q = [a[i] + (b[i] - a[i]) * k / 10 for i in range(4)]
                limb_pts.append((P(*q[:3]), q[3]))
        limb_pts.append((P(*pts[-1][:3]), pts[-1][3]))
        x, z, y, r = pts[-1]
        for deg in TOES[name]:
            a = math.radians(deg * side)
            d = Vector((math.cos(a), math.sin(a), 0))
            c = P(x, .065, y) + d * r * .9
            blob(bm, c, (.085, .07, .065))
            claws.append((c + d * .06, d, ("hand" if name == "front" else "foot") + tag))
    blob(bm, P(3.60, 1.29, side * .13), (.10, .04, .04))  # brow
    blob(bm, P(3.50, 1.08, side * .11), (.13, .06, .09))  # cheek
for at, r in limb_pts:
    blob(bm, at, (r, r * .82, r))
me = bpy.data.meshes.new("Stego_Body")
bm.to_mesh(me)
bm.free()
body = link("Stego_Body", me, "Body")
activate(body)
m = body.modifiers.new("remesh", "REMESH")
m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", VOXEL, True
bpy.ops.object.modifier_apply(modifier="remesh")
me = body.data
vg = body.vertex_groups.new(name="soft")
for v in me.vertices:
    vg.add([v.index], .25 if v.co.z < .22 else .28 if v.co.x > 3.35 else .5 if v.co.x < -3.5 else 1.0, "REPLACE")
m = body.modifiers.new("smooth", "SMOOTH")
m.factor, m.iterations, m.vertex_group = .5, 26, "soft"
bpy.ops.object.modifier_apply(modifier="smooth")
body.vertex_groups.clear()


def mouth_z(x):
    return 1.030 + np.clip((3.72 - x) / .16, 0, 1) ** 2 * .06


co, nr = np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
me.vertices.foreach_get("normal", nr)
co, nr = co.reshape(-1, 3), nr.reshape(-1, 3)
X, Z = co[:, 0].copy(), co[:, 2].copy()
co -= nr * (np.exp(-((Z - mouth_z(X)) / .016) ** 2) * np.clip((X - 3.58) / .06, 0, 1) * .015)[:, None]
co[:, 2] = np.maximum(co[:, 2], 0)
me.vertices.foreach_set("co", co.ravel())
me.update()
top, bot = interp(BODY, X, 1), interp(BODY, X, 2)
dors = (Z - (top + bot) / 2) / ((top - bot) / 2)
limit = np.interp(X, [-5, -3, -1.2, -.4, .5, 1.3, 2.2, 3.2], [-.1, .0, .15, .42, .30, .25, .15, .1])
limb = np.min([np.linalg.norm(co - np.array(at), axis=1) / r for at, r in limb_pts], axis=0)
for name, values in (("edge", dors - limit), ("dors", dors), ("limb", limb), ("x", X),
                     ("mouth", Z - mouth_z(X)), ("beak", X - 3.925 - (Z - 1.03) * .25)):
    attr(me, name, values)

# ------------------------------------------------------------------ plates, spikes, claws
bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
arm = bmesh.new()
LAY = {k: arm.verts.layers.float.new(k) for k in ("ht", "side", "var", "kind")}
parts = []  # first vertex, last vertex, point on the skin or bone name


def shell(rings, anchor, kind):
    """Closed skin over rings of (point, height 0-1, across -1..1)."""
    arm.verts.ensure_lookup_table()
    first, var, prev = len(arm.verts), random.random(), None
    for ring in rings:
        vs = []
        for p, h, s in ring:
            v = arm.verts.new(p)
            v[LAY["ht"]], v[LAY["side"]], v[LAY["var"]], v[LAY["kind"]] = h, s, var, kind
            vs.append(v)
        if prev:
            n = len(prev)
            for k in range(n):
                arm.faces.new((prev[k - 1], prev[k], vs[k], vs[k - 1]) if len(vs) == n else (prev[k - 1], prev[k], vs[0]))
        else:
            arm.faces.new(vs)
        prev = vs
    parts.append((first, len(arm.verts), anchor))


def plate(x, side, height, length, lean):
    """Kite-shaped back plate standing on the ridge."""
    y = side * min(.13, float(interp(BODY, x, 3)) * .32)
    at = bvh.ray_cast(Vector((x, y, 6)), Vector((0, 0, -1)))[0]
    slope = float(interp(BODY, x + .1, 1) - interp(BODY, x - .1, 1)) / .2
    along = Vector((1, 0, slope)).normalized()
    up = (Vector((-slope * .55 - .10, 0, 1)).normalized() + Vector((0, side * lean, 0))).normalized()
    out = along.cross(up).normalized()
    thick = .035 + .045 * height
    rings = []
    for i in range(17):
        s = i / 16
        if s < .4:
            half = .60 + .40 * math.sin(math.pi / 2 * s / .4)
        else:
            half = max((1 - (s - .4) / .6), 0) ** .78
        wob = 1 + .035 * math.sin(s * 11 + x * 7)
        c = at + up * (height * s * 1.0 - (.10 if i == 0 else 0)) + along * (-.10 * height * s * s)
        t = thick * (1 - s ** 2) ** .5 + .006
        if i == 16:
            rings.append([(c, 1, 0)])
            break
        rings.append([(c + along * math.cos(a) * half * wob * length / 2 + out * math.sin(a) * t * (.5 + .5 * abs(math.sin(a))),
                       s, math.cos(a)) for a in (math.tau * k / 20 for k in range(20))])
    shell(rings, at, 0)


def spike(at, direction, length, radius, anchor):
    d = direction.normalized()
    u = d.cross(Vector((0, 0, 1))).normalized()
    w = u.cross(d)
    rings = []
    for i in range(11):
        s = i / 10
        c = at + d * length * (s - .10) + Vector((-.10, 0, .10)) * length * s * s
        r = radius * (1 - s) ** .85
        rings.append([(c, 1, 0)] if i == 10 else
                     [(c + (u * math.cos(a) + w * math.sin(a)) * r, s, math.cos(a)) for a in (math.tau * k / 14 for k in range(14))])
    shell(rings, anchor, 1)


# x, height, length. Low plates between .8 and 1.8 leave room for the weapon mount.
PLATES = [(3.02, .20, .26), (2.72, .28, .32), (2.40, .36, .38), (2.06, .42, .42), (1.70, .20, .32), (1.38, .17, .30),
          (1.06, .20, .34), (.66, .68, .62), (.24, .92, .78), (-.24, 1.02, .86), (-.76, .96, .82), (-1.26, .82, .72),
          (-1.72, .68, .60), (-2.14, .54, .50), (-2.52, .42, .42), (-2.88, .32, .36), (-3.22, .24, .30), (-3.54, .17, .25)]
for k, (x, h, l) in enumerate(PLATES):
    plate(x, 1 if k % 2 else -1, h, l, .20)
for side, _ in SIDES:
    for x, l, r, back in ((-4.22, .80, .080, .50), (-4.66, .74, .070, .85)):
        c = P(x, float(interp(BODY, x, 1) + interp(BODY, x, 2)) / 2 + .03)
        spike(c + Vector((0, side * .05, 0)), Vector((-back, side, .50)), l, r, c)
for at, d, bone_name in claws:
    s = d.cross(Vector((0, 0, 1)))
    rings = []
    for i in range(7):
        t = i / 6
        r = .058 * math.sqrt(max(1 - (t * 1.02 - .02) ** 2, 0)) + .002
        c = at + d * (t * .10 - .02) - Vector((0, 0, .012 * t))
        rings.append([(c + s * math.cos(a) * r + Vector((0, 0, max(math.sin(a) * r * .85, .004 - c.z))), .5, 0)
                      for a in (math.tau * k / 12 for k in range(12))] if i < 6 else [(c, .5, 0)])
    shell(rings, bone_name, 2)
bmesh.ops.recalc_face_normals(arm, faces=arm.faces)
me = bpy.data.meshes.new("Stego_Armour")
arm.to_mesh(me)
arm.free()
me.shade_smooth()
me.set_sharp_from_angle(angle=math.radians(50))
armour = link("Stego_Armour", me, "Body")

for side, end in ((-1, ""), (1, ".001")):
    hit, n, _, _ = bvh.ray_cast(Vector((3.615, side * 2, 1.215)), Vector((0, -side, 0)))
    out = Vector((n.x, n.y, 0)).normalized()
    for part, off, scale in (("Eyeball", 0, .85), ("EyeRim", -.013, .9), ("Pupil", .031, .85)):
        ob = bpy.data.objects[part + end]
        ob.location = hit - out * .017 + out * off
        ob.rotation_euler = (0, 0, -side * math.atan2(out.x, abs(out.y))) if part == "Pupil" else (0, 0, 0)
        ob.scale = [k * scale for k in ob.scale]

# ------------------------------------------------------------------ paint
for ob in (body, armour):
    while ob.data.uv_layers:
        ob.data.uv_layers.remove(ob.data.uv_layers[0])
    ob.data.uv_layers.new(name="UVMap")
activate(body, armour)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.0025, area_weight=.3)
bpy.ops.object.mode_set(mode="OBJECT")


def paint_hide():
    p = Paint("Bake_Hide")
    edge, dors, limb, x, mouth = (p.attr(k) for k in ("edge", "dors", "limb", "x", "mouth"))
    head = p.gt(x, 3.36)
    body_only = p.m("SUBTRACT", 1, head)
    # The dark back fades out raggedly over the skull
    trunk = p.both(p.lt(p.m("ADD", x, p.m("MULTIPLY", p.noise(7, 2, offset=23), .5)), 3.74), p.gt(dors, -1.02))
    c = p.mix(p.gt(p.noise(3.6, 3), .56), "#8b9a5e", "#79884f")
    c = p.mix(p.gt(p.noise(6, 3, offset=5), .66), c, "#a8b378")
    belly = p.both(p.lt(p.m("ADD", dors, p.m("MULTIPLY", p.noise(2.5, 2), .18)), -.52), p.gt(limb, 1.10), body_only,
                   p.gt(dors, -1.12), p.gt(x, -3.6))
    throat = p.both(head, p.lt(p.m("ADD", mouth, p.m("MULTIPLY", p.noise(9, 2), .05)), -.015), p.lt(x, 3.92))
    c = p.mix(p.any(belly, throat), c, p.mix(p.gt(p.noise(7, 2, offset=3), .62), "#e2d6b2", "#d3c69f"))
    # Dark back breaking into bars down the sides
    bars = p.m("MULTIPLY", p.m("SUBTRACT", p.noise(3.0, 1.2, (1, .10, .12), 2), .5), 3.0)
    e = p.m("ADD", edge, bars)
    c = p.mix(p.both(trunk, p.gt(e, -.22)), c, "#64724a")
    dark = p.both(trunk, p.gt(e, 0))
    legband = p.both(p.lt(dors, -.70), p.gt(p.noise(2.2, 1.5, (.7, .5, 1.6), 11), .60))
    mask = p.both(head, p.gt(mouth, .16), p.gt(p.noise(8, 2, offset=8), .46))
    darks = p.any(dark, legband, mask)
    c = p.mix(darks, c, "#3d4a3a")
    c = p.mix(p.both(darks, p.gt(p.noise(8, 2, offset=17), .69)), c, "#7f8c5f")
    c = p.mix(p.lt(p.near(3.615, 1.21, .062), 1), c, "#5b6440")
    c = p.mix(p.lt(p.near(3.615, 1.21, .046), 1), c, "#2d2f28")
    beak = p.gt(p.attr("beak"), 0)
    c = p.mix(beak, c, p.mix(p.gt(p.noise(14, 2, (1, 1, .3)), .56), "#4a4038", "#665a4c"))
    c = p.mix(p.lt(p.near(3.90, 1.125, .013), 1), c, "#1e1618")
    scale = p.cells(5.6)
    net = p.both(p.lt(scale, p.m("MULTIPLY", p.noise(4, 1), .0078)), p.gt(p.noise(1.4, 2, offset=6), .40), body_only)
    skull = p.both(p.lt(p.cells(13), .003), head, p.gt(mouth, .02), p.m("SUBTRACT", 1, beak))
    pebble = p.both(p.lt(p.cells(14), .0035), p.gt(edge, .1), p.gt(p.noise(1.6, 2, offset=14), .52), body_only)
    wave = p.m("ADD", x, p.m("MULTIPLY", p.noise(3, 2), .15))
    fold = p.both(p.lt(p.m("ABSOLUTE", p.m("SUBTRACT", p.m("FRACT", p.m("DIVIDE", wave, .14)), .5)), .035),
                  p.gt(p.noise(2.8, 1, offset=9), .55), p.lt(dors, .55), p.gt(dors, -1.0),
                  p.any(p.both(p.gt(x, 2.1), p.lt(x, 3.36)), p.both(p.gt(x, -4.8), p.lt(x, -1.2))))
    sep = p.new("SeparateXYZ")
    p.put(sep.inputs[0], p.pos)
    ring = p.m("ADD", sep.outputs[2], p.m("MULTIPLY", p.noise(4, 2), .12))
    legfold = p.both(p.lt(p.m("ABSOLUTE", p.m("SUBTRACT", p.m("FRACT", p.m("DIVIDE", ring, .11)), .5)), .04),
                     p.lt(dors, -1.05), p.gt(p.noise(3.5, 1, offset=19), .5))
    line = p.both(p.lt(p.m("ABSOLUTE", mouth), .0085), p.gt(x, 3.58))
    lip = p.both(p.lt(p.m("ABSOLUTE", p.attr("beak")), .005), p.gt(x, 3.8))
    strong = p.any(fold, legfold, line, lip)
    ink = p.m("MINIMUM", p.any(p.m("MULTIPLY", p.any(net, pebble), .55), p.m("MULTIPLY", skull, .7), strong), 1)
    h = p.m("ADD", p.m("MINIMUM", p.m("DIVIDE", scale, .04), 1), p.m("MULTIPLY", p.noise(8, 3), .5))
    return p.finish(c, ink, h, .02)


def paint_armour():
    p = Paint("Bake_Armour")
    ht, side, var, kind = (p.attr(k) for k in ("ht", "side", "var", "kind"))
    is_spike, is_claw = p.gt(kind, .5), p.gt(kind, 1.5)
    rim = p.m("ABSOLUTE", side)
    # Plates: rust at the root, bright towards the tip, dark tip and edge blotches
    t = p.m("ADD", p.m("ADD", ht, p.m("MULTIPLY", rim, .22)), p.m("MULTIPLY", p.m("SUBTRACT", p.noise(5, 3), .5), .7))
    c = p.mix(p.gt(t, .30), "#7c3f31", "#a9553a")
    c = p.mix(p.gt(t, .58), c, "#cc7a45")
    c = p.mix(p.gt(t, .86), c, "#e3a35f")
    c = p.mix(p.gt(p.m("ADD", ht, p.m("MULTIPLY", p.m("SUBTRACT", p.noise(7, 2, offset=3), .5), .35)), .88), c, "#4d2c2b")
    c = p.mix(p.both(p.gt(var, .5), p.gt(p.noise(7, 2, offset=4), .63)), c, "#8f4836")
    bone = p.mix(p.gt(p.m("ADD", ht, p.m("MULTIPLY", p.m("SUBTRACT", p.noise(9, 3), .5), .5)), .35), "#8d8371", "#c9bfa6")
    bone = p.mix(p.gt(ht, .80), bone, "#e6dcc2")
    c = p.mix(is_spike, c, bone)
    c = p.mix(is_claw, c, p.mix(p.gt(p.noise(12, 1), .5), "#5b5650", "#77716a"))
    flat = p.m("SUBTRACT", 1, is_spike)
    foot = p.both(p.lt(ht, .035), p.m("SUBTRACT", 1, is_claw))
    # Veins fanning up the plates
    fan = p.m("ADD", p.m("MULTIPLY", p.m("DIVIDE", side, p.m("SUBTRACT", 1.25, ht)), 3.4), p.noise(5, 2))
    vein = p.both(p.lt(p.m("ABSOLUTE", p.m("SUBTRACT", p.m("FRACT", fan), .5)), .05), p.gt(ht, .05), p.lt(ht, .82),
                  p.gt(p.noise(5, 1, offset=5), .47), flat)
    groove = p.both(p.lt(p.m("ABSOLUTE", p.m("SUBTRACT", p.m("FRACT", p.m("ADD", p.m("MULTIPLY", side, 2.2), p.noise(5, 1))), .5)), .05),
                    p.gt(ht, .1), p.lt(ht, .7), p.gt(p.noise(6, 1, offset=5), .5), is_spike, p.m("SUBTRACT", 1, is_claw))
    ink = p.any(foot, p.m("MULTIPLY", p.any(vein, groove), .6))
    return p.finish(c, ink, p.noise(12, 3), .02)


hide, plates = paint_hide(), paint_armour()
for ob, p in ((body, hide), (armour, plates)):
    ob.data.materials.clear()
    ob.data.materials.append(p.mat)
sc = bpy.context.scene
engine = sc.render.engine
sc.render.engine = "CYCLES"
sc.render.bake.margin = SIZE // 1024  # less than the gap between UV islands
sc.render.bake.normal_space = "TANGENT"
sc.cycles.samples = 4
images = {}
for name in ("colour", "ink", "normal"):
    img = bpy.data.images.new("stego_" + name, SIZE, SIZE, alpha=False)
    if name != "colour":
        img.colorspace_settings.name = "Non-Color"
    for p in (hide, plates):
        p.use(name, img)
    activate(body, armour)
    bpy.ops.object.bake(type="NORMAL" if name == "normal" else "EMIT", use_clear=True)
    img.filepath_raw = os.path.join(TEX, "stego_%s.png" % name)
    img.file_format = "PNG"
    img.save()
    images[name] = img
sc.render.engine = engine
cel = bpy.data.materials["Hide"]
cel.node_tree.nodes["Math.005"].inputs[1].default_value = .80  # same rim-light cut-off as the ankylosaur
for n in cel.node_tree.nodes:
    if n.type == "TEX_IMAGE":
        n.image = images[n.image.name.split("_")[1].split(".")[0]]
for ob in (body, armour):
    ob.data.materials.clear()
    ob.data.materials.append(cel)
    for name in ("edge", "dors", "limb", "x", "mouth", "beak", "ht", "side", "var", "kind"):
        if name in ob.data.attributes:
            ob.data.attributes.remove(ob.data.attributes[name])
for p in (hide, plates):
    bpy.data.materials.remove(p.mat)

cam = bpy.data.objects["Cam"]


def shoot(name, target, azimuth, elevation, dist):
    a, e = math.radians(azimuth), math.radians(elevation)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(SHOTS, "stego_%s.png" % name)
    bpy.ops.render.render(write_still=True)


shoot("side", (-.45, 0, 1.75), 0, 1.5, 45)
shoot("three_quarter", (-.2, 0, 1.65), 34, 13, 41)
shoot("head", (3.2, 0, 1.25), 28, 6, 12)
shoot("back", (-.4, 0, 1.6), -42, 26, 43)
print("STEGO faces", len(body.data.polygons), len(armour.data.polygons))
if "--no-rig" in sys.argv:
    raise SystemExit

# ------------------------------------------------------------------ skeleton
data = bpy.data.armatures.new("Stego_Rig")
rig = bpy.data.objects.new("Stego_Rig", data)
sc.collection.objects.link(rig)
activate(rig)
bpy.ops.object.mode_set(mode="EDIT")


def bone(name, head, tail, parent=None, up=(0, 0, 1), deform=True):
    b = data.edit_bones.new(name)
    b.head, b.tail = head, tail
    b.align_roll(Vector(up))
    b.use_deform = deform
    if parent:
        b.parent = data.edit_bones[parent]


def axis(x):
    return P(x, float(interp(BODY, x, 1) + interp(BODY, x, 2)) / 2 + .12 * (abs(x) < 1.5))


FWD = (1, 0, 0)
bone("root", (0, 0, 0), (.5, 0, 0))
CHAIN = [("hips", -.35, .35, "root"), ("spine_01", .35, .95, "hips"), ("spine_02", .95, 1.6, "spine_01"),
         ("chest", 1.6, 2.35, "spine_02"), ("neck_01", 2.35, 2.9, "chest"), ("neck_02", 2.9, 3.4, "neck_01")]
for n, a, b, par in CHAIN:
    bone(n, axis(a), axis(b), par)
bone("head", axis(3.4), P(4.06, 1.03), "neck_02")
TAIL = [-.35, -1.15, -1.95, -2.75, -3.45, -4.05, -5.0]
for k, (a, b) in enumerate(zip(TAIL, TAIL[1:])):
    bone("tail_%02d" % (k + 1), axis(a), axis(b), "tail_%02d" % k if k else "hips")
for side, tag in SIDES:
    bone("shoulder" + tag, P(1.30, 1.95, side * .30), P(1.64, 1.38, side * .46), "chest", FWD)
    for name, (names, joints, _) in LEGS.items():
        j = [P(*flip(p, side)) for p in joints]
        bone(names[0] + tag, j[0], j[1], "shoulder" + tag if name == "front" else "hips", FWD)
        bone(names[1] + tag, j[1], j[2], names[0] + tag, FWD)
        bone(names[2] + tag, j[2], j[3], names[1] + tag)
        bone("ik_" + names[2] + tag, j[2], j[3], "root", deform=False)
        pole = j[1] + (j[1] - (j[0] + j[2]) / 2).normalized() * 1.1
        bone("pole_" + names[2] + tag, pole, pole + Vector((0, 0, .15)), "root", deform=False)
bpy.ops.object.mode_set(mode="OBJECT")


def pole_angle(base, tip, pole):
    ax = base.tail_local - base.head_local
    want = (tip.tail_local - base.head_local).cross(pole - base.head_local).cross(ax)
    s = base.matrix_local.to_3x3().col[0]
    ang = s.angle(want)
    return -ang if s.cross(want).dot(ax) > 0 else ang


for _, tag in SIDES:
    for names, _, _ in LEGS.values():
        a, b, c = (n + tag for n in names)
        ik = rig.pose.bones[b].constraints.new("IK")
        ik.target, ik.subtarget, ik.chain_count = rig, "ik_" + c, 2
        ik.pole_target, ik.pole_subtarget = rig, "pole_" + c
        ik.pole_angle = pole_angle(data.bones[a], data.bones[b], data.bones["pole_" + c].head_local)
        rot = rig.pose.bones[c].constraints.new("COPY_ROTATION")
        rot.target, rot.subtarget = rig, "ik_" + c

# ------------------------------------------------------------------ weights
names = [b.name for b in data.bones if b.use_deform]
col = {n: i for i, n in enumerate(names)}


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def along(pts, co):
    best, at, start = np.full(len(co), 1e9), np.zeros(len(co)), 0.0
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a), np.array(b)
        length = np.linalg.norm(b - a)
        t = np.clip((co - a) @ (b - a) / length**2, 0, 1)
        d = np.linalg.norm(co - a - t[:, None] * (b - a), axis=1)
        near = d < best
        best[near], at[near] = d[near], start + t[near] * length
        start += length
    return best, at


co = quad_anim.coords(body)
X, Y, Z = co.T
W = np.zeros((len(co), len(names)))
passed = np.ones(len(co))
order = [("head", 3.4, .07), ("neck_02", 2.9, .16), ("neck_01", 2.35, .20), ("chest", 1.6, .26), ("spine_02", .95, .26),
         ("spine_01", .35, .26), ("hips", -.35, .28)] + [("tail_%02d" % (k + 1), TAIL[k + 1], (.26, .24, .22, .20, .17, 0)[k]) for k in range(6)]
for n, joint, width in order:
    nxt = np.minimum(passed, ramp(-joint - width, -joint + width, -X)) if width else np.zeros(len(co))
    W[:, col[n]] = passed - nxt
    passed = nxt
bottom = interp(BODY, X, 2)
for side, tag in SIDES:
    for name, (parts3, joints, _) in LEGS.items():
        j = [P(*flip(p, side)) for p in joints]
        dist, at = along(j, co)
        front = name == "front"
        radius = .30 if front else .48
        grip = 1 - ramp(radius * .95, radius * 1.6, dist)
        lower = ramp(-1.65, -.85, -Z) if front else ramp(-2.2, -1.05, -Z)
        limb = np.maximum(grip * lower, ramp(.02, .10, bottom - Z) * (dist < .6)) * ramp(.08, .30, Y * side)
        if front:
            slide = .5 * (1 - ramp(.2, .7, np.linalg.norm(co - np.array(j[0]), axis=1))) * ramp(.08, .4, Y * side)
            W *= (1 - slide)[:, None]
            W[:, col["shoulder" + tag]] += slide
        W *= (1 - limb)[:, None]
        l1 = (j[1] - j[0]).length
        l2 = l1 + (j[2] - j[1]).length
        a, b = ramp(l1 - .12, l1 + .12, at), ramp(l2 - .06, l2 + .06, at)
        for n, w in zip(parts3, (1 - a, a - np.minimum(a, b), np.minimum(a, b))):
            W[:, col[n + tag]] += limb * w
edges = np.empty(len(body.data.edges) * 2, dtype=np.int64)
body.data.edges.foreach_get("vertices", edges)
i, j = edges[::2], edges[1::2]
count = np.bincount(edges, minlength=len(co))
for _ in range(16):
    for k in range(W.shape[1]):
        w = W[:, k]
        if w.any():
            W[:, k] = .5 * w + .5 * (np.bincount(i, w[j], len(co)) + np.bincount(j, w[i], len(co))) / count
W = quad_anim.tidy(W)
near = quad_anim.nearest(co)
AW = np.zeros((len(armour.data.vertices), len(names)))
for first, last, anchor in parts:
    AW[first:last] = np.eye(len(names))[col[anchor]] if isinstance(anchor, str) else \
        W[[k for _, k, _ in near.find_n(anchor, 24)]].mean(axis=0)
AW = quad_anim.tidy(AW)

# Light copies for the game, before skinning: ink flattened into one 2048 px colour map
px = {}
for k in ("colour", "ink"):
    px[k] = np.empty(SIZE * SIZE * 4, dtype=np.float32)
    images[k].pixels.foreach_get(px[k])
rgb, ink = px["colour"].reshape(-1, 4), px["ink"].reshape(-1, 4)[:, :1]
rgb[:, :3] = rgb[:, :3] * (1 - ink) + np.array([int(INK[i:i + 2], 16) / 255 for i in (1, 3, 5)]) * ink
flat = bpy.data.images.new("stego_game", SIZE, SIZE, alpha=False)
flat.pixels.foreach_set(rgb.ravel())
if SIZE != 2048:
    flat.scale(2048, 2048)
flat.pack()


def simple(name, colour):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 1
    if isinstance(colour, str):
        bsdf.inputs["Base Color"].default_value = lin(colour)
    else:
        t = mat.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = colour
        mat.node_tree.links.new(t.outputs[0], bsdf.inputs["Base Color"])
    return mat


mats = {"Hide": simple("Stego", flat), "Eye.001": simple("Stego_Eye", "#ffb21f"), "Black": simple("Stego_Black", INK)}
eyes = [o for o in bpy.data.objects if o.name.startswith(("Eyeball", "EyeRim", "Pupil"))]
bpy.context.view_layer.update()
game = {}
for src, ratio, takes in [(body, .19, body), (armour, .55, armour)] + [(o, .06, "head") for o in eyes]:
    o = src.copy()
    o.data = src.data.copy()
    sc.collection.objects.link(o)
    o.modifiers.new("light", "DECIMATE").ratio = ratio
    activate(o)
    bpy.ops.object.modifier_apply(modifier="light")
    o.data.materials[0] = mats[src.data.materials[0].name]
    o.name = "Game_" + src.name.replace("Stego_", "")
    game[o] = takes


def skin(ob, weights):
    for n, k in col.items():
        g = ob.vertex_groups.new(name=n)
        for v in np.nonzero(weights[:, k])[0]:
            g.add([int(v)], float(weights[v, k]), "REPLACE")
    ob.modifiers.new("Armature", "ARMATURE").object = rig


skin(body, W)
skin(armour, AW)
bpy.context.view_layer.update()
ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
now = np.array([v.co[:] for v in ev.data.vertices])
print("STEGO rest drift %.2f mm" % (np.abs(now - co).max() * 1000))
bpy.context.preferences.filepaths.save_version = 0
for o in game:
    o.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "stego_model.blend"), compress=True, relative_remap=True)
