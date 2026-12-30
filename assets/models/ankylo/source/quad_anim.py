"""Clips, baking and export shared by the four-legged tail-swingers (ankylo, stego).

Expects a control rig as built by rig_ankylo.py: root > hips > spine/neck/tail chains,
two-bone IK legs with ik_<foot> and pole_<foot> controls. Every clip is a function of
time, so loops close exactly and one-shots start and end on idle's first frame.
See docs/dino_asset_spec.md for what the game needs.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.kdtree import KDTree

FPS = 30
TAU = math.tau
FEET = ("hand.L", "hand.R", "foot.L", "foot.R")


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def keys(t, *points):
    """Eased interpolation through (time, value) points."""
    if t <= points[0][0]:
        return points[0][1]
    for (a, x), (b, y) in zip(points, points[1:]):
        if t <= b:
            return x + (y - x) * ease((t - a) / (b - a))
    return points[-1][1]


# ------------------------------------------------------------------ mesh
def coords(ob):
    a = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", a)
    m = np.array(ob.matrix_world)
    return a.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def weights_of(ob, names):
    col = {g.index: names.index(g.name) for g in ob.vertex_groups if g.name in names}
    w = np.zeros((len(ob.data.vertices), len(names)))
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group in col:
                w[v.index, col[g.group]] = g.weight
    return w


def tidy(w):
    """Four bones a vertex, summing to one."""
    cut = np.sort(w, axis=1)[:, -4][:, None]
    w = np.where((w >= cut) & (w > .004), w, 0)
    return w / w.sum(axis=1, keepdims=True)


def nearest(points):
    t = KDTree(len(points))
    for k, p in enumerate(points):
        t.insert(p, k)
    t.balance()
    return t


# ------------------------------------------------------------------ posing
class Poser:
    """`cfg` numbers are metres, degrees and seconds; see animate_*.py."""

    def __init__(self, rig, cfg, ground):
        self.rig, self.cfg = rig, cfg
        self.neck = [n for n in ("neck_01", "neck_02", "neck_03") if n in rig.pose.bones]
        self.spine = [n for n in ("spine_01", "spine_02", "chest") if n in rig.pose.bones]
        self.tail = sorted(n for n in rig.pose.bones.keys() if n.startswith("tail_0"))
        self.home = {}
        for f in FEET:
            at = rig.data.bones["ik_" + f].head_local.copy()
            at.x = cfg["home"][f]
            at.z -= ground[f]
            self.home[f] = at

    def clear(self):
        for pb in self.rig.pose.bones:
            pb.matrix_basis = Matrix()
            pb.rotation_mode = "QUATERNION"

    def turn(self, name, pitch=0.0, yaw=0.0, roll=0.0):
        """Pitch lifts the tip, yaw is anticlockwise from above, roll lifts the left side."""
        e = Euler([math.radians(k) for k in (pitch, roll, yaw)], "XYZ")
        self.rig.pose.bones[name].rotation_quaternion = e.to_quaternion()

    def chain(self, names, pitch=0.0, yaw=0.0, roll=0.0):
        for n in names:
            self.turn(n, pitch / len(names), yaw / len(names), roll / len(names))

    def body(self, x=0.0, y=0.0, z=0.0, **angles):
        pb = self.rig.pose.bones["hips"]
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((x, y, z + self.cfg["crouch"]))
        self.turn("hips", **angles)

    def foot(self, f, x=0.0, y=0.0, z=0.0, pitch=0.0, spin=0.0):
        """Offset from its home spot; `spin` carries it round the origin."""
        bones = self.rig.data.bones
        rest = bones["ik_" + f].matrix_local
        turn = Matrix.Rotation(math.radians(spin), 4, "Z")
        at = turn @ (self.home[f] + Vector((x, y, z)))
        m = Matrix.Translation(at) @ turn @ rest.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(pitch), 4, "X")
        self.rig.pose.bones["ik_" + f].matrix_basis = rest.inverted() @ m
        pole = bones["pole_" + f].matrix_local
        goal = turn @ (pole.translation + Vector(((self.home[f].x - rest.translation.x) * .7 + x * .4, y * .6, 0)))
        self.rig.pose.bones["pole_" + f].matrix_basis = pole.inverted() @ Matrix.Translation(goal) @ pole.to_3x3().to_4x4()

    # -------------------------------------------------------------- clips
    def idle(self, t, extra=None):
        """`extra` adds one-shot motion on top of idle's first frame."""
        c, e = self.cfg, extra or {}
        g = lambda k: e.get(k, 0.0)
        a = TAU * t / c["idle"]
        breath = math.sin(2 * a)
        self.body(g("x"), g("y"), .010 * breath + g("z"), pitch=.35 * breath + g("pitch"), yaw=g("yaw"), roll=g("roll"))
        self.chain(self.spine, pitch=-.5 * breath + g("spine_pitch"), yaw=g("spine_yaw"), roll=g("spine_roll"))
        self.chain(self.neck, pitch=1.6 * math.sin(2 * a - .8) + 1.5 * math.sin(a) + c["neck_pitch"] + g("neck_pitch"),
                   yaw=5 * math.sin(a) + g("neck_yaw"))
        self.turn("head", pitch=1.2 * math.sin(2 * a - 1.2) + c["head_pitch"] + g("head_pitch"),
                  yaw=4 * math.sin(a - .5) + g("head_yaw"), roll=g("head_roll"))
        n = len(self.tail)
        for k, name in enumerate(self.tail):
            lag = k * .45
            self.turn(name, pitch=.5 * math.sin(2 * a - lag) + (c["tail_pitch"] + g("tail_pitch")) / n,
                      yaw=c["tail_idle"] / n * math.sin(a - lag) + g("tail_yaw") / n)
        self.turn("root", yaw=g("spin"))
        for f in FEET:
            self.foot(f, **e.get(f, {}))

    def walk(self, t):
        c = self.cfg
        cycle, half, duty = c["walk"], c["stride"] / 2, .64
        p = t / cycle
        a = TAU * p
        # Lateral sequence: left hind, left fore, right hind, right fore
        for f, lead in (("foot.L", 0), ("hand.L", .25), ("foot.R", .5), ("hand.R", .75)):
            s = (p - lead) % 1.0
            if s < duty:
                self.foot(f, x=half - 2 * half * s / duty)
            else:
                q = (s - duty) / (1 - duty)
                up = math.sin(math.pi * q)
                self.foot(f, x=-half + 2 * half * ease(q), z=c["step"] * up, pitch=-c["toe"] * up * (1.25 - q))
        self.body(y=.035 * math.sin(a), z=.016 * math.cos(2 * a), roll=-1.8 * math.sin(a), yaw=2.4 * math.cos(a),
                  pitch=.6 * math.sin(2 * a))
        self.chain(self.spine, yaw=-4.0 * math.cos(a), roll=1.2 * math.sin(a))
        self.chain(self.neck, pitch=c["neck_pitch"] + 2.4 * math.sin(2 * a + .6), yaw=1.6 * math.cos(a))
        self.turn("head", pitch=c["head_pitch"] - 2.0 * math.sin(2 * a + .3))
        n = len(self.tail)
        for k, name in enumerate(self.tail):
            self.turn(name, pitch=c["tail_pitch"] / n + .5 * math.sin(2 * a - k * .5),
                      yaw=c["tail_walk"] / n * math.cos(a - .5 - k * .5))
        self.turn("root")

    def attack(self, t):
        """Pivots on the hind legs and whips the tail round to the front, where the target is."""
        c = self.cfg
        d = c["attack"]
        h = d / 2                                   # impact
        turn, curl = c["spin"], c["curl"]
        spin = keys(t, (0, 0), (.20 * d, -9), (h + .05, turn + 6), (h + .13, turn), (.97 * d, 0))
        tail = keys(t, (0, 0), (.24 * d, -c["windup"]), (h + .07, curl + 12), (h + .17, curl * .8), (.92 * d, -4), (d, 0))
        step = 45.0
        steps = min(max(spin / step, 0), turn / step)
        air = keys(t, (.15 * d, 0), (.27 * d, 1), (h - .06, 1), (h + .02, 0)) \
            + keys(t, (h + .12, 0), (h + .22, 1), (.86 * d, 1), (.97 * d, 0))
        e = {
            "spin": spin, "tail_yaw": tail,
            "tail_pitch": keys(t, (0, 0), (.24 * d, c["tail_lift"]), (h, c["tail_drop"]), (h + .15, 2), (d, 0)),
            "z": keys(t, (0, 0), (.2 * d, -.05), (.36 * d, .02), (h, -.05), (h + .2, 0), (d, 0)),
            "pitch": c["rear"] * air, "roll": keys(t, (0, 0), (.3 * d, 3), (h, -4), (h + .2, 0)),
            "spine_yaw": keys(t, (0, 0), (.22 * d, 7), (h, -9), (h + .2, 4), (d, 0)),
            "neck_yaw": keys(t, (0, 0), (.22 * d, 8), (h, -26), (h + .25, 10), (d, 0)),
            "head_yaw": keys(t, (0, 0), (h, -14), (h + .25, 6), (d, 0)),
            "neck_pitch": keys(t, (0, 0), (.25 * d, -4), (h, 4), (d, 0)),
        }
        for f in ("hand.L", "hand.R"):
            e[f] = {"z": c["hop"] * air, "pitch": -28 * air, "x": -.06 * air}
        for f, at in (("foot.L", .25), ("foot.R", .75)):
            k = math.floor(steps - at + .5)
            q = min(max((steps - (k + at) + .24) / .48, 0), 1)
            e[f] = {"spin": step * (k + ease(q)) - spin, "z": .07 * math.sin(math.pi * q)}
        self.idle(0, e)

    def shoot(self, t):
        d = self.cfg["shoot"]
        fire = .3 * d
        since = max(t - fire, 0)
        settle = 1 - ease((t - .7 * d) / (.3 * d))
        kick = 0 if t < fire else math.exp(-7 * since) * math.cos(13 * since) * min(1, since / .034) * settle
        brace = keys(t, (0, 0), (fire * .85, 1), (fire + .25 * d, .7), (d, 0))
        k = self.cfg["kick"]
        self.idle(0, {"z": -.055 * brace - .03 * kick, "x": .03 * brace - .13 * k * kick, "pitch": -1.0 * brace + 3.6 * k * kick,
                      "spine_pitch": -1.0 * brace + 2.5 * k * kick, "neck_pitch": -5 * brace - 9 * k * kick,
                      "head_pitch": 4 * brace - 5 * k * kick, "tail_pitch": 5 * brace - 14 * k * kick})

    def hit(self, t):
        d = self.cfg["hit"]
        j = keys(t, (0, 0), (.2 * d, 1), (.45 * d, .45), (d, 0))
        late = keys(t, (0, 0), (.36 * d, 1), (d, 0))
        self.idle(0, {"x": -.09 * j, "y": .05 * j, "z": -.045 * j, "roll": 3.5 * j, "pitch": 1.5 * j, "spine_yaw": 6 * j,
                      "neck_yaw": 16 * j, "neck_pitch": 7 * j, "head_yaw": 10 * j, "head_pitch": -8 * j, "head_roll": 9 * j,
                      "tail_yaw": 26 * late, "tail_pitch": 9 * late})

    def death(self, t):
        """Knees go, the body drops onto its belly, then the neck and tail settle."""
        c = self.cfg
        d = c["death"]
        q = c["dead"]
        drop = keys(t, (0, 0), (.14 * d, -.08), (.52 * d, 1), (.60 * d, .93), (.70 * d, 1))
        stagger = keys(t, (0, 0), (.14 * d, 1), (.45 * d, 0))
        late = keys(t, (.30 * d, 0), (.68 * d, 1.0), (.76 * d, .90), (.88 * d, 1.0))
        fore = keys(t, (.05 * d, 0), (.42 * d, 1))
        e = {"z": -q["drop"] * drop, "x": -.05 * stagger, "roll": 4 * stagger + q["roll"] * late,
             "pitch": q["pitch"] * drop - 3 * math.sin(math.pi * fore), "neck_pitch": 12 * stagger + q["neck_pitch"] * late,
             "neck_yaw": q["neck_yaw"] * late, "head_pitch": q["head_pitch"] * late, "head_yaw": q["neck_yaw"] * .5 * late,
             "head_roll": q["head_roll"] * late, "tail_pitch": 10 * stagger + q["tail_pitch"] * late,
             "tail_yaw": q["tail_yaw"] * late, "spine_roll": q["roll"] * .4 * late}
        for f in FEET:
            side = 1 if f.endswith("L") else -1
            front = f.startswith("hand")
            e[f] = {"y": side * q["splay"] * drop, "x": (q["fore_x"] if front else q["hind_x"]) * drop}
        self.idle(0, e)


CLIPS = ("idle", "walk", "attack", "shoot", "hit", "death")


# ------------------------------------------------------------------ build
def add_mount(rig, at, parent):
    """Weapon mount: bone Y points forward (+X), bone Z points up."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    b = rig.data.edit_bones.get("mount_weapon") or rig.data.edit_bones.new("mount_weapon")
    b.head, b.tail = at, Vector(at) + Vector((.3, 0, 0))
    b.align_roll(Vector((0, 0, 1)))
    b.use_deform = False
    b.parent = rig.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")


def build(name, rig, sources, game, cfg, mount, blend, glb):
    """`sources`: detailed skinned meshes to copy weights from. `game`: the light meshes
    as {object: source it takes weights from, or a bone name}."""
    names = [b.name for b in rig.data.bones if b.use_deform]
    cfg = {**cfg, **{c: round(cfg[c] * FPS) / FPS for c in CLIPS}}  # whole frames, so clips end where they should
    add_mount(rig, *mount)
    data = {o: (nearest(coords(o)), weights_of(o, names)) for o in sources}
    for o, src in game.items():
        pts = coords(o)
        if isinstance(src, str):
            w = np.zeros((len(pts), len(names)))
            w[:, names.index(src)] = 1
        else:
            tree, sw = data[src]
            solid = src.name.endswith("Armour")  # plates: one source vertex, so they stay rigid
            w = np.array([sw[[k for _, k, _ in tree.find_n(p, 1 if solid else 3)]].mean(axis=0) for p in pts])
        w = tidy(w)
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.parent, o.matrix_world = None, Matrix()
        o.modifiers.clear()
        o.vertex_groups.clear()
        for k, n in enumerate(names):
            g = o.vertex_groups.new(name=n)
            for v in np.nonzero(w[:, k])[0]:
                g.add([int(v)], float(w[v, k]), "REPLACE")
    for o in sources:
        bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    mesh = next(iter(game))
    for o in game:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.join()
    mesh.name = mesh.data.name = name

    # Game skeleton: the same bones without the controls
    skel = rig.copy()
    skel.data = rig.data.copy()
    skel.name = skel.data.name = name + "_rig"
    bpy.context.scene.collection.objects.link(skel)
    for pb in skel.pose.bones:
        for con in list(pb.constraints):
            pb.constraints.remove(con)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = skel
    skel.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for b in list(skel.data.edit_bones):
        if b.name.startswith(("ik_", "pole_")):
            skel.data.edit_bones.remove(b)
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.parent = skel
    mesh.modifiers.new("Armature", "ARMATURE").object = skel

    pts, w = coords(mesh), weights_of(mesh, names)
    top = np.argsort(-w, axis=1)[:, :4]
    tw = np.take_along_axis(w, top, axis=1)
    hom = np.c_[pts, np.ones(len(pts))]
    inv = [np.array(rig.data.bones[n].matrix_local.inverted()) for n in names]
    foot_verts = {f: w[:, names.index(f)] > .85 for f in FEET}
    ground = {f: pts[v, 2].min() for f, v in foot_verts.items()}
    poser = Poser(rig, cfg, ground)
    order = [b.name for b in skel.data.bones]
    rest = {}
    for b in skel.data.bones:
        rest[b.name] = (b.parent.matrix_local.inverted() @ b.matrix_local if b.parent else b.matrix_local).inverted()
    moving = {"root", "hips"} | {b for b in order if b.startswith("shoulder")}
    skel.animation_data_create()
    bpy.context.scene.render.fps = FPS
    start = None
    for clip in CLIPS:
        last = round(cfg[clip] * FPS)
        act = bpy.data.actions.new(clip)
        act.use_fake_user = True
        skel.animation_data.action = act
        before, low, low_at, miss = {}, 1e9, 0, 0.0
        first = None
        for frame in range(last + 1):
            poser.clear()
            getattr(poser, clip)(frame / FPS)
            bpy.context.view_layer.update()
            pose = {n: rig.pose.bones[n].matrix.copy() for n in order}
            for f in FEET:
                miss = max(miss, (pose[f].translation - rig.pose.bones["ik_" + f].matrix.translation).length)
            for n in order:
                b, pb = skel.data.bones[n], skel.pose.bones[n]
                local = rest[n] @ (pose[b.parent.name].inverted() @ pose[n] if b.parent else pose[n])
                r = local.to_quaternion()
                if n in before and before[n].dot(r) < 0:
                    r.negate()
                before[n] = r
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = r
                pb.keyframe_insert("rotation_quaternion", frame=frame)
                if n in moving:
                    pb.location = local.translation
                    pb.keyframe_insert("location", frame=frame)
            mats = np.array([np.array(pose[n]) @ i for n, i in zip(names, inv)])
            now = np.einsum("nkij,nj,nk->ni", mats[top][:, :, :3], hom, tw)
            z = now[:, 2].min()
            if z < low:
                low, low_at = z, frame
            if first is None:
                first = now
        if clip == "idle":
            start = first
        print("ANIM %-7s %2d frames | IK miss %.0f mm | lowest %.0f mm at frame %d | ends %.1f mm from first, starts %.1f mm from idle" % (
            clip, last, miss * 1000, low * 1000, low_at, np.abs(now - first).max() * 1000, np.abs(first - start).max() * 1000))
    main = top[:, 0]
    print("ANIM death, last frame, lowest point in cm:", {n: round(now[main == k, 2].min() * 100) for k, n in enumerate(names) if (main == k).any()})
    skel.animation_data.action = bpy.data.actions["idle"]
    poser.clear()
    print("ANIM natural walking speed %.2f m/s" % (cfg["stride"] / (.64 * cfg["walk"])))
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    skel.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = skel
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_def_bones=False, export_animations=True,
                              export_animation_mode="ACTIONS", export_force_sampling=True, export_image_format="AUTO")
    rig.name = name + "_controls"
    rig.hide_render = True
    rig.hide_set(True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True, relative_remap=True)
