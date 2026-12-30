"""Builds the ankylosaur's skeleton and skins the approved base model to it.

    blender -b ankylo_base.blend --python rig_ankylo.py

Reads ankylo_base.blend and ../ankylo_base.glb and leaves both alone. Writes
ankylo_rig.blend here (full detail, with IK controls), ../ankylo_rigged.glb (game mesh,
deform bones only) and test-pose renders in assets/concept/ankylo_rig.

The rest pose is the modelled pose. The model faces +X, so .L is +Y and .R is -Y.
"""
import ast
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOTS = os.path.join(ROOT, "..", "..", "concept", "ankylo_rig")
os.makedirs(SHOTS, exist_ok=True)

# The proportions live in build_ankylo.py; take just those definitions from it.
WANT = {"S", "P", "BODY", "LIMBS", "interp", "mouth_v"}
with open(os.path.join(HERE, "build_ankylo.py"), encoding="utf-8") as fh:
    tree = ast.parse(fh.read())
tree.body = [n for n in tree.body if getattr(n, "name", None) in WANT
             or isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) in WANT]
exec(compile(tree, "build_ankylo.py", "exec"))

# ------------------------------------------------------------------ skeleton layout
# Joints along the body, nose to tail, in the layout units of build_ankylo.py
AXIS = [("head", 285, 400), ("neck_02", 400, 470), ("neck_01", 470, 560), ("chest", 560, 650),
        ("spine_02", 650, 740), ("spine_01", 740, 830), ("hips", 830, 940), ("tail_01", 940, 1040),
        ("tail_02", 1040, 1130), ("tail_03", 1130, 1220), ("tail_04", 1220, 1310), ("tail_05", 1310, 1400),
        ("tail_club", 1400, 1540)]
AXIS_PARENT = {"head": "neck_02", "neck_02": "neck_01", "neck_01": "chest", "chest": "spine_02",
               "spine_02": "spine_01", "spine_01": "hips", "hips": "root", "tail_01": "hips",
               "tail_02": "tail_01", "tail_03": "tail_02", "tail_04": "tail_03", "tail_05": "tail_04",
               "tail_club": "tail_05"}
# Bone names, then shoulder/hip, elbow/knee, wrist/ankle and toe tip as (u, v, y)
LEGS = {
    "front_near": (("upper_arm.R", "forearm.R", "hand.R"),
                   [(590, 542, -.58), (609, 634, -.70), (551, 672, -.70), (508, 690, -.70)]),
    "front_far": (("upper_arm.L", "forearm.L", "hand.L"),
                  [(610, 550, .58), (643, 632, .68), (638, 682, .69), (608, 702, .69)]),
    "hind_near": (("thigh.R", "shin.R", "foot.R"),
                  [(885, 502, -.55), (862, 582, -.65), (900, 657, -.67), (864, 702, -.67)]),
    "hind_far": (("thigh.L", "shin.L", "foot.L"),
                 [(935, 512, .52), (966, 580, .63), (1044, 662, .67), (1008, 702, .67)]),
}
SHOULDER = {"front_near": ("shoulder.R", (640, 462, -.38)), "front_far": ("shoulder.L", (655, 470, .38))}


def mid(u):
    u = min(max(u, BODY[0, 0]), BODY[-1, 0])
    return float(interp(BODY, u, 1) + interp(BODY, u, 2)) / 2


def axis_point(u):
    return P(u, {285: 545, 400: 528, 1400: 565, 1540: 575}.get(u, mid(u)))


arm = bpy.data.armatures.new("Ankylo_Rig")
rig = bpy.data.objects.new("Ankylo_Rig", arm)
bpy.context.scene.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")


def bone(name, head, tail, parent=None, up=(0, 0, 1), deform=True, connect=False):
    b = arm.edit_bones.new(name)
    b.head, b.tail = head, tail
    b.align_roll(Vector(up))  # local X is always sideways, so X rotation is always pitch
    b.use_deform = deform
    if parent:
        b.parent = arm.edit_bones[parent]
        b.use_connect = connect
    return b


FWD = (1, 0, 0)
bone("root", (0, 0, 0), (.5, 0, 0))
todo = {n: (a, b) for n, a, b in AXIS}
while todo:
    for n in list(todo):
        par = AXIS_PARENT[n]
        if par in arm.edit_bones:
            a, b = todo.pop(n)
            tailwards = n.startswith("tail")
            bone(n, axis_point(a if tailwards else b), axis_point(b if tailwards else a), par,
                 connect=par not in ("root", "hips") or n == "spine_01")
bone("jaw", P(380, 553), P(285, 574), "head")
for leg, (names, pts) in LEGS.items():
    p = [P(*q) for q in pts]
    side = names[0][-2:]
    if leg in SHOULDER:
        name, at = SHOULDER[leg]
        bone(name, P(*at), p[0], "chest", FWD)
        parent = name
    else:
        parent = "hips"
    bone(names[0], p[0], p[1], parent, FWD, connect=leg in SHOULDER)
    bone(names[1], p[1], p[2], names[0], FWD, connect=True)
    bone(names[2], p[2], p[3], names[1], connect=True)
    # Foot control: same axes as the foot, so it drives position and rotation directly
    bone("ik_" + names[2], p[2], p[3], "root", deform=False)
    bend = p[1] - (p[0] + p[2]) / 2
    pole = p[1] + bend.normalized() * .9
    bone("pole_" + names[2], pole, pole + Vector((0, 0, .15)), "root", deform=False)
bpy.ops.object.mode_set(mode="POSE")


def pole_angle(base, tip, pole):
    axis = base.tail_local - base.head_local
    normal = (tip.tail_local - base.head_local).cross(pole - base.head_local)
    want = normal.cross(axis)
    side = base.matrix_local.to_3x3().col[0]
    ang = side.angle(want)
    return -ang if side.cross(want).dot(axis) > 0 else ang


for names, _ in LEGS.values():
    ik = rig.pose.bones[names[1]].constraints.new("IK")
    ik.target, ik.subtarget, ik.chain_count = rig, "ik_" + names[2], 2
    ik.pole_target, ik.pole_subtarget = rig, "pole_" + names[2]
    ik.pole_angle = pole_angle(arm.bones[names[0]], arm.bones[names[1]], arm.bones["pole_" + names[2]].head_local)
    rot = rig.pose.bones[names[2]].constraints.new("COPY_ROTATION")
    rot.target, rot.subtarget = rig, "ik_" + names[2]
bpy.ops.object.mode_set(mode="OBJECT")
deform_bones = [b.name for b in arm.bones if b.use_deform]
col = {n: i for i, n in enumerate(deform_bones)}
for name, colour in (("Deform", "THEME04"), ("Controls", "THEME01")):
    group = arm.collections.new(name)
    for b in arm.bones:
        if b.use_deform == (name == "Deform"):
            group.assign(b)
            b.color.palette = colour
rig.show_in_front = True

# ------------------------------------------------------------------ skin weights
body, armour = bpy.data.objects["Ankylo_Body"], bpy.data.objects["Ankylo_Armour"]
eyes = [o for o in bpy.data.objects if o.name.startswith(("Eyeball", "EyeRim", "Pupil"))]


def coords(ob):
    a = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3)
    m = np.array(ob.matrix_world)
    return a @ m[:3, :3].T + m[:3, 3]


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def along(pts, co):
    """Distance to a chain of points, and how far along it the nearest spot is (metres)."""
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


co = coords(body)
U, V, Y = 910 - co[:, 0] / S, 710 - co[:, 2] / S, co[:, 1]
W = np.zeros((len(co), len(col)))
# Trunk, neck and tail: smooth hand-over at every joint
passed = np.ones(len(co))
for (name, _, joint), width in zip(AXIS, (14, 30, 36, 42, 42, 42, 42, 38, 34, 32, 28, 8, 0)):
    nxt = ramp(joint - width, joint + width, U) if width else np.zeros(len(co))
    W[:, col[name]] = passed - np.minimum(passed, nxt)
    passed = np.minimum(passed, nxt)
bottom = interp(BODY, U, 2)
for leg, (names, pts) in LEGS.items():
    side = 1 if pts[0][2] > 0 else -1
    joints = [P(*q) for q in pts]
    dist, at = along(joints, co)
    front = leg in SHOULDER
    radius = .24 if front else .34
    grip = 1 - ramp(radius * .95, radius * 1.65, dist)
    lower = ramp(505 if front else 470, 612, V)             # fades into the flank
    limb = np.maximum(grip * lower, ramp(2, 14, V - bottom) * (dist < .5))
    limb = limb * ramp(.12, .34, Y * side)
    if front:
        name, _ = SHOULDER[leg]
        slide = .55 * (1 - ramp(.15, .55, np.linalg.norm(co - np.array(joints[0]), axis=1))) * ramp(.1, .4, Y * side)
        W *= (1 - slide)[:, None]
        W[:, col[name]] += slide
    W *= (1 - limb)[:, None]
    l1 = (joints[1] - joints[0]).length
    l2 = l1 + (joints[2] - joints[1]).length
    a, b = ramp(l1 - .09, l1 + .09, at), ramp(l2 - .05, l2 + .05, at)
    for name, w in zip(names, (1 - a, a - np.minimum(a, b), np.minimum(a, b))):
        W[:, col[name]] += limb * w
# Relax across the surface so nothing creases at a boundary
edges = np.empty(len(body.data.edges) * 2, dtype=np.int64)
body.data.edges.foreach_get("vertices", edges)
i, j = edges[::2], edges[1::2]
count = np.bincount(edges, minlength=len(co))
for _ in range(14):
    for k in range(W.shape[1]):
        w = W[:, k]
        if w.any():
            total = np.bincount(i, w[j], len(co)) + np.bincount(j, w[i], len(co))
            W[:, k] = .5 * w + .5 * total / count
jaw = ramp(-1.5, 2.5, V - mouth_v(U)) * (1 - ramp(352, 384, U))
W *= (1 - jaw)[:, None]
W[:, col["jaw"]] += jaw


def tidy(w):
    """Game engines take four bones a vertex."""
    cut = np.sort(w, axis=1)[:, -4][:, None]
    w = np.where((w >= cut) & (w > .004), w, 0)
    return w / w.sum(axis=1, keepdims=True)


def tree_of(points):
    t = KDTree(len(points))
    for k, p in enumerate(points):
        t.insert(p, k)
    t.balance()
    return t


W = tidy(W)
body_tree = tree_of(co)

# Every plate takes one set of weights for all its vertices, so it moves as solid bone
ac = coords(armour)
label = np.arange(len(ac))
edges = np.empty(len(armour.data.edges) * 2, dtype=np.int64)
armour.data.edges.foreach_get("vertices", edges)
i, j = edges[::2], edges[1::2]
while True:
    low = np.minimum(label[i], label[j])
    new = label.copy()
    np.minimum.at(new, i, low)
    np.minimum.at(new, j, low)
    if (new == label).all():
        break
    label = new
AW = np.zeros((len(ac), len(col)))
toes = [(names[2], np.array(P(*pts[2])), np.array(P(*pts[3]))) for names, pts in LEGS.values()]
for part in np.unique(label):
    sel = label == part
    centre = ac[sel].mean(axis=0)
    if centre[2] < .26 and sel.sum() < 200:  # claw
        nearest = min(toes, key=lambda t: np.linalg.norm(centre - (t[1] + t[2]) / 2))
        AW[sel, col[nearest[0]]] = 1
    else:
        near = [k for _, k, _ in body_tree.find_n(centre, 24)]
        AW[sel] = W[near].mean(axis=0)
print("RIG plates", len(np.unique(label)))
AW = tidy(AW)


def skin(ob, weights):
    ob.vertex_groups.clear()
    for name, k in col.items():
        g = ob.vertex_groups.new(name=name)
        w = weights[:, k]
        for v in np.nonzero(w)[0]:
            g.add([int(v)], float(w[v]), "REPLACE")
    ob.parent = rig
    ob.modifiers.new("Armature", "ARMATURE").object = rig


def bake_transform(ob):
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix()


def head_only(n):
    w = np.zeros((n, len(col)))
    w[:, col["head"]] = 1
    return w


skin(body, W)
skin(armour, AW)
for o in eyes:
    bake_transform(o)
    skin(o, head_only(len(o.data.vertices)))

# ------------------------------------------------------------------ checks
sc = bpy.context.scene


def posed(ob):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = np.empty(len(ev.data.vertices) * 3)
    ev.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


bpy.context.view_layer.update()
drift = [np.abs(posed(o) - c).max() * 1000 for o, c in ((body, co), (armour, ac))]
print("RIG rest drift (mm): body %.3f armour %.3f" % tuple(drift))
if max(drift) > 2:
    raise SystemExit("RIG the skeleton moves the model at rest; check the IK pole angles")


def turn(name, pitch=0, yaw=0, roll=0):
    """Degrees. Pitch about local X, yaw about local Z, roll along the bone."""
    pb = rig.pose.bones[name]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = [math.radians(k) for k in (pitch, roll, yaw)]


def shift(name, x=0, y=0, z=0):
    pb = rig.pose.bones[name]
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((x, y, z))


def rest():
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()


def stand():
    shift("ik_hand.R", x=-.30, z=-.055)
    shift("ik_hand.L", x=.02)
    shift("ik_foot.L", x=.42)


def slam():
    stand()
    for k, name in enumerate(("tail_01", "tail_02", "tail_03", "tail_04", "tail_05")):
        turn(name, yaw=(16, 18, 18, 14, 8)[k], pitch=(5, 4, 3, 0, 0)[k])
    turn("spine_01", yaw=6)
    turn("chest", yaw=6)
    turn("neck_01", yaw=12)
    turn("neck_02", yaw=12)
    turn("head", yaw=8, pitch=6)
    shift("hips", z=-.05)


def step():
    shift("ik_foot.R", x=.35, z=.16)
    shift("ik_hand.L", x=-.25)
    shift("ik_hand.R", x=.08, z=-.05)
    turn("jaw", pitch=-9)
    turn("neck_01", pitch=8)
    turn("head", pitch=6)
    shift("hips", z=.02)


cam = bpy.data.objects["Cam"]


def shoot(name, target, azimuth, elevation, dist):
    a, e = math.radians(azimuth), math.radians(elevation)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(SHOTS, name + ".png")
    bpy.ops.render.render(write_still=True)


for name, pose, view in (("pose_stand", stand, ((-.05, 0, .85), 0, 1.5, 34)),
                         ("pose_tail_slam", slam, ((0, .3, .8), 28, 34, 34)),
                         ("pose_step", step, ((.1, 0, .85), 32, 14, 30))):
    rest()
    pose()
    bpy.context.view_layer.update()
    now, was = posed(body), co
    e = np.empty(len(body.data.edges) * 2, dtype=np.int64)
    body.data.edges.foreach_get("vertices", e)
    a, b = e[::2], e[1::2]
    ratio = np.linalg.norm(now[a] - now[b], axis=1) / np.linalg.norm(was[a] - was[b], axis=1)
    print("RIG %s stretch: 99.9%% of edges within %.2f-%.2fx, lowest point %.3f m" % (
        name, *np.percentile(ratio, (.05, 99.95)), now[:, 2].min()))
    shoot(name, *view)
rest()
bpy.context.view_layer.update()

# Skeleton chart: bones drawn over a faded side view
shoot("skeleton", (-.05, 0, .85), 0, 1.5, 34)
hidden = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
for o in hidden:
    o.hide_render = True
temp = []
for b in arm.bones:
    if b.name == "root" or b.name.startswith("pole"):
        continue
    ctrl = not b.use_deform
    colour = (1, .25, .05) if ctrl else (.05, .75, .95) if b.name.endswith(".R") else (.25, .3, .85) if b.name.endswith(".L") else (.95, .95, .95)
    L = b.length
    w = min(.05, L * .12)
    if ctrl:
        verts = [b.head_local + Vector(c) * .045 for c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    else:
        verts = [b.matrix_local @ Vector(c) for c in ((0, 0, 0), (w, L * .15, 0), (0, L * .15, w), (-w, L * .15, 0), (0, L * .15, -w), (0, L, 0))]
        faces = [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)]
    me = bpy.data.meshes.new("temp")
    me.from_pydata(verts, [], faces)
    mat = bpy.data.materials.new("temp")
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    em = mat.node_tree.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*colour, 1)
    out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(em.outputs[0], out.inputs[0])
    me.materials.append(mat)
    o = bpy.data.objects.new("temp", me)
    bpy.data.collections["Body"].objects.link(o)
    temp.append(o)
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"
shoot("_bones", (-.05, 0, .85), 0, 1.5, 34)
sc.render.film_transparent = False
layers = []
for name in ("skeleton", "_bones"):
    img = bpy.data.images.load(os.path.join(SHOTS, name + ".png"))
    px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    layers.append((img, px.reshape(-1, 4)))
(base, under), (bones, over) = layers
under[:, :3] = under[:, :3] * .45 + np.array((.92, .90, .85)) * .55
alpha = over[:, 3:]
under[:, :3] = under[:, :3] * (1 - alpha) + over[:, :3] * alpha
under[:, 3] = 1
base.pixels.foreach_set(under.ravel())
base.save()
for img in (base, bones):
    bpy.data.images.remove(img)
os.remove(os.path.join(SHOTS, "_bones.png"))
for o in temp:
    bpy.data.meshes.remove(o.data)
for o in hidden:
    o.hide_render = False

bpy.data.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ankylo_rig.blend"), compress=True, relative_remap=True)

# ------------------------------------------------------------------ game export
for o in [body, armour, *eyes]:
    bpy.data.objects.remove(o)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "ankylo_base.glb"))
game = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
plate_tree = tree_of(ac)
for o in game:
    bake_transform(o)
    pts = coords(o)
    if o.name.startswith("Ankylo_Body"):
        w = tidy(np.array([W[[k for _, k, _ in body_tree.find_n(p, 3)]].mean(axis=0) for p in pts]))
    elif o.name.startswith("Ankylo_Armour"):
        w = np.array([AW[plate_tree.find(p)[1]] for p in pts])
    else:
        w = head_only(len(pts))
    skin(o, w)
bpy.ops.object.select_all(action="DESELECT")
for o in [rig, *game]:
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "ankylo_rigged.glb"), use_selection=True,
                          export_def_bones=True, export_animations=False)
print("RIG bones", len(deform_bones), deform_bones)
