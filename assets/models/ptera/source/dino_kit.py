"""Shared kit for the pachy and ptera build scripts: modelling, painting, rigging, clips, export.

Conventions: 1 unit = 1 m, Blender Z up, facing +X, .L is +Y. Exported as glTF Y up, still facing +X.
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

FPS = 30
INK = "#17121c"


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.unit_settings.system = "METRIC"
    sc.view_settings.view_transform = "Standard"
    bpy.context.preferences.filepaths.save_version = 0


# ------------------------------------------------------------------ painting

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)


class Paint:
    """Builds flat, hand-inked looking emission shaders to bake."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
        geo = self.t.nodes.new("ShaderNodeNewGeometry")
        # Position as sculpted, before warp() moved things (see freeze)
        frozen = self.t.nodes.new("ShaderNodeAttribute")
        frozen.attribute_name = "p_pos"
        self.pos, self.nrm = frozen.outputs["Vector"], geo.outputs["Normal"]
        self.x, self.y, self.z = self.split(self.pos)
        self.nx, self.ny, self.nz = self.split(self.nrm)

    def split(self, v):
        n = self.t.nodes.new("ShaderNodeSeparateXYZ")
        self.t.links.new(v, n.inputs[0])
        return n.outputs

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = lin(v) if isinstance(v, str) else v

    def m(self, op, a, b=0.0, c=0.0):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation = op
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return n.outputs[0]

    def add(self, *v):
        out = v[0]
        for q in v[1:]:
            out = self.m("ADD", out, q)
        return out

    def all(self, *v):
        out = v[0]
        for q in v[1:]:
            out = self.m("MULTIPLY", out, q)
        return out

    def v(self, op, a, b=(0, 0, 0)):
        n = self.t.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs["Vector"]

    def step(self, x, edge, soft=0.012):
        n = self.t.nodes.new("ShaderNodeMapRange")
        self.put(n.inputs["Value"], x)
        self.put(n.inputs["From Min"], self.m("SUBTRACT", edge, soft))
        self.put(n.inputs["From Max"], self.m("ADD", edge, soft))
        return n.outputs[0]

    def below(self, x, edge, soft=0.012):
        return self.m("SUBTRACT", 1.0, self.step(x, edge, soft))

    def mix(self, f, a, b):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        for i, q in ((0, f), (6, a), (7, b)):
            self.put(n.inputs[i], q)
        return n.outputs[2]

    def noise(self, scale, detail=3.0, stretch=(1, 1, 1), offset=0.0):
        n = self.t.nodes.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], self.v("ADD", self.v("MULTIPLY", self.pos, stretch), (offset, offset * 1.7, offset * 0.6)))
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        return n.outputs[0]

    def wob(self, amount, scale, detail=3.0, offset=0.0):
        """Noise centred on zero, for ragged edges."""
        return self.m("MULTIPLY", self.m("SUBTRACT", self.noise(scale, detail, offset=offset), 0.5), amount)

    def tones(self, fac, colours, edges):
        c = colours[0]
        for col, e in zip(colours[1:], edges):
            c = self.mix(self.step(fac, e), c, col)
        return c

    def scales(self, scale, width, coverage, offset=0.0):
        """Broken ink outlines of hide scales. width in metres."""
        n = self.t.nodes.new("ShaderNodeTexVoronoi")
        n.feature = "DISTANCE_TO_EDGE"
        self.put(n.inputs["Vector"], self.v("ADD", self.pos, (offset, 0, 0)))
        n.inputs["Scale"].default_value = scale
        return self.all(self.m("LESS_THAN", n.outputs["Distance"], width * scale), self.step(self.noise(2.3, 3, offset=offset + 3), 1 - coverage, 0.01))

    def line(self, value, at, width):
        return self.m("LESS_THAN", self.m("ABSOLUTE", self.m("SUBTRACT", value, at)), width)

    def attr(self, name):
        n = self.t.nodes.new("ShaderNodeAttribute")
        n.attribute_name = name
        return n.outputs["Fac"]

    def done(self, colour):
        e = self.t.nodes.new("ShaderNodeEmission")
        self.put(e.inputs[0], colour)
        o = self.t.nodes.new("ShaderNodeOutputMaterial")
        self.t.links.new(e.outputs[0], o.inputs[0])
        return self.mat


def plain(name, colour):
    p = Paint(name)
    return p.done(p.mix(0.0, colour, colour))


# ------------------------------------------------------------------ geometry

def new_mesh(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def curve_rows(rows, per):
    a = np.array(rows, float)
    n = len(a)
    out = []
    for i in range((n - 1) * per + 1):
        t = i / per
        k = min(int(t), n - 2)
        f = t - k
        p0, p1, p2, p3 = a[max(k - 1, 0)], a[k], a[k + 1], a[min(k + 2, n - 1)]
        r = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
        r[3:] = np.maximum(r[3:], .002)
        out.append(r)
    return out


def tube(rows, mat=None, per=5, seg=20, ref=(0, 1, 0), upright=False, name="tube"):
    """rows: (x, y, z, half width, half height). upright keeps the sections vertical."""
    pts = curve_rows(rows, per)
    verts, faces = [], []
    ref = Vector(ref)
    for i, r in enumerate(pts):
        d = Vector(pts[min(i + 1, len(pts) - 1)][:3] - pts[max(i - 1, 0)][:3]).normalized()
        if upright:
            d = Vector((1, 0, 0))
        side = (ref - d * ref.dot(d)).normalized()
        up = d.cross(side)
        for k in range(seg):
            a = math.tau * k / seg
            verts.append(Vector(r[:3]) + side * r[3] * math.cos(a) + up * r[4] * math.sin(a))
    for i in range(len(pts) - 1):
        for k in range(seg):
            q = (k + 1) % seg
            faces.append((i * seg + k, i * seg + q, (i + 1) * seg + q, (i + 1) * seg + k))
    faces += [tuple(range(seg)), tuple(range((len(pts) - 1) * seg, len(pts) * seg))]
    return new_mesh(name, verts, faces, mat)


def slab_rows(rows):
    """(x, top, bottom, half width) to upright tube rows."""
    return [(x, 0, (t + b) / 2, w, (t - b) / 2) for x, t, b, w in rows]


def ball(p, r, mat=None, sub=3, rot=(0, 0, 0), name="ball"):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    r = r if hasattr(r, "__len__") else (r,) * 3
    turn = Matrix.LocRotScale(Vector(p), Matrix.Rotation(math.radians(rot[2]), 3, "Z") @ Matrix.Rotation(math.radians(rot[1]), 3, "Y") @ Matrix.Rotation(math.radians(rot[0]), 3, "X"), Vector(r))
    bm.transform(turn)
    verts = [v.co.copy() for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return new_mesh(name, verts, faces, mat)


def horn(pts, r, mat, seg=8, n=6, name="horn", flat=1.0):
    """Curved, pointed cone through pts."""
    rows = [(*p, r, r) for p in pts]
    path = curve_rows(rows, 6)
    verts, faces = [], []
    for i in range(n):
        s = i / n
        q = path[int(s * (len(path) - 1))]
        q2 = path[min(int(s * (len(path) - 1)) + 1, len(path) - 1)]
        d = Vector(q2[:3] - q[:3]).normalized()
        side = d.orthogonal().normalized() if abs(d.y) > .9 else (Vector((0, 1, 0)) - d * d.y).normalized()
        up = d.cross(side)
        rr = r * (1 - s ** 1.4) ** .8
        verts += [Vector(q[:3]) + side * rr * flat * math.cos(math.tau * k / seg) + up * rr * math.sin(math.tau * k / seg) for k in range(seg)]
    verts.append(Vector(pts[-1]))
    for i in range(n - 1):
        faces += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
    faces += [((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, n * seg) for k in range(seg)] + [tuple(range(seg))]
    return new_mesh(name, verts, faces, mat)


def only(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def join(objs, name):
    only(objs[0])
    for o in objs:
        o.select_set(True)
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def fuse(objs, name, mat, voxel, budgets, smooth=6):
    """Weld parts into one skin. budgets: [(test(center), triangles)], covering everything."""
    ob = join(objs, name)

    def mod(kind, **k):
        m = ob.modifiers.new("m", kind)
        for a, v in k.items():
            setattr(m, a, v)
        bpy.ops.object.modifier_apply(modifier=m.name)
    mod("REMESH", mode="VOXEL", voxel_size=voxel)
    mod("SMOOTH", factor=.5, iterations=smooth)
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    for test, budget in budgets:
        polys = ob.data.polygons
        sel = [bool(test(p.center)) for p in polys]
        count = sum(len(p.vertices) - 2 for p, s in zip(polys, sel) if s)
        polys.foreach_set("select", sel)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.decimate(ratio=min(1, budget / max(count, 1)))
        bpy.ops.object.mode_set(mode="OBJECT")
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.shade_smooth()
    print("KIT", name, tris(ob), "tris")
    return ob


def coords(ob):
    a = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def set_attr(ob, name, values):
    a = ob.data.attributes.new(name, "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(values, dtype=np.float32))


def freeze(ob, warp=None):
    """Remember where every vertex was sculpted, for painting, then optionally warp the shape."""
    co = coords(ob).astype(np.float32)
    ob.data.attributes.new("p_pos", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", co.ravel())
    if warp:
        ob.data.vertices.foreach_set("co", np.array([warp(Vector(map(float, c))) for c in co], dtype=np.float32).ravel())
        ob.data.update()


def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ rig

def turn(pitch=0, yaw=0, roll=0):
    """Degrees, about the model's axes: pitch + is nose up, yaw + is to the left, roll + leans right."""
    r = math.radians
    return Matrix.Rotation(r(yaw), 4, "Z") @ Matrix.Rotation(r(-pitch), 4, "Y") @ Matrix.Rotation(r(roll), 4, "X")


class Rig:
    def __init__(self, name, bones, mount):
        """bones: ordered [(name, head, tail, parent)]. mount: (position, parent)."""
        arm = bpy.data.armatures.new(name)
        self.ob = bpy.data.objects.new(name, arm)
        bpy.context.scene.collection.objects.link(self.ob)
        only(self.ob)
        bpy.ops.object.mode_set(mode="EDIT")
        for n, a, b, parent in bones:
            e = arm.edit_bones.new(n)
            e.head, e.tail = a, b
            d = (e.tail - e.head).normalized()
            e.align_roll(Vector((0, 0, 1)) if abs(d.z) < .8 else Vector((1, 0, 0)))
            if parent:
                e.parent = arm.edit_bones[parent]
        # The mount's own axes match the model's in Godot: X forward, Y up
        e = arm.edit_bones.new("mount_weapon")
        e.head = Vector(mount[0])
        e.tail = e.head + Vector((0, 0, .15))
        e.align_roll(Vector((0, -1, 0)))
        e.use_deform = False
        e.parent = arm.edit_bones[mount[1]]
        bpy.ops.object.mode_set(mode="OBJECT")
        self.order = [b[0] for b in bones] + ["mount_weapon"]
        self.parent = {b[0]: b[3] for b in bones} | {"mount_weapon": mount[1]}
        self.rest = {n: arm.bones[n].matrix_local.copy() for n in self.order}
        self.head = {n: arm.bones[n].head_local.copy() for n in self.order}
        self.tail = {n: arm.bones[n].tail_local.copy() for n in self.order}
        self.legs = {}
        for n in self.order:
            self.ob.pose.bones[n].rotation_mode = "QUATERNION"

    def add_leg(self, side, thigh, shin, foot, toes):
        self.legs[side] = (thigh, shin, foot, toes)

    # ---- pose -> model-space transforms that carry rest points to posed points
    def solve(self, spec):
        G = {}
        rot, loc = spec.get("rot", {}), spec.get("loc", (0, 0, 0))
        legged = {n for leg in self.legs.values() for n in leg}
        for n in self.order:
            if n in legged:
                continue
            base = G[self.parent[n]] if self.parent[n] else Matrix.Translation(loc)
            h = Matrix.Translation(self.head[n])
            G[n] = base @ h @ turn(*rot.get(n, (0, 0, 0))) @ h.inverted()
        for side, leg in self.legs.items():
            self._leg(G, leg, spec.get("foot", {}).get(side, {}))
        return G

    def _leg(self, G, names, f):
        thigh, shin, foot, toes = names
        P = G[self.parent[thigh]]
        H, K, A, B = self.head[thigh], self.head[shin], self.head[foot], self.head[toes]
        limp = f.get("limp", 0.0)
        # limp legs hang from the body, with "hang" swinging them about the hip
        hip = Matrix.Translation(H)
        body = P @ hip @ turn(f.get("hang", 0)) @ hip.inverted()
        lift = turn(-f.get("pitch", 0))
        # "tuck" folds a limp leg: its foot moves by this much in the body's own axes
        body_foot = body @ Matrix.Translation(f.get("tuck", (0, 0, 0)))
        b1 = (B + Vector(f.get("pos", (0, 0, 0)))).lerp(body_foot @ B, limp)
        a1 = (B + Vector(f.get("pos", (0, 0, 0))) + lift @ (A - B)).lerp(body_foot @ A, limp)
        a1 = b1 + (a1 - b1).normalized() * (A - B).length
        h1 = P @ H
        l1, l2 = (K - H).length, (A - K).length
        reach = (a1 - h1).length
        limit = (l1 + l2) * .995
        if reach > limit:                       # cannot reach: let the foot follow
            fix = (h1 - a1).normalized() * (reach - limit)
            a1, b1, reach = a1 + fix, b1 + fix, limit
            self.missed = max(getattr(self, "missed", 0), fix.length)
        d = (a1 - h1).normalized()
        side0 = (K - H).cross(A - H).normalized()
        side = body.to_3x3() @ side0 if limp > .5 else P.to_3x3() @ side0
        side = (side - d * side.dot(d)).normalized()
        c = (l1 * l1 + reach * reach - l2 * l2) / (2 * l1 * reach)
        out = d.cross(side)
        d0 = (A - H).normalized()
        if out.dot(d) > 1 or (d0.cross(side0)).dot(K - H) < 0:
            out = -out
        k1 = h1 + d * l1 * c + out * l1 * math.sqrt(max(0, 1 - c * c))

        def carry(p, q, p1, q1):
            def frame(v, s):
                v = v.normalized()
                s = (s - v * s.dot(v)).normalized()
                return Matrix((v, s, v.cross(s))).transposed()
            r = frame(q1 - p1, side) @ frame(q - p, side0).transposed()
            return Matrix.Translation(p1) @ r.to_4x4() @ Matrix.Translation(-p)
        G[thigh], G[shin], G[foot] = carry(H, K, h1, k1), carry(K, A, k1, a1), carry(A, B, a1, b1)
        q = turn(-f.get("toe", 0)).to_quaternion().slerp((body @ turn(-f.get("toe", 0))).to_quaternion(), limp)
        G[toes] = Matrix.Translation(b1) @ q.to_matrix().to_4x4() @ Matrix.Translation(-B)

    def basis(self, G, n):
        up = G[self.parent[n]].inverted() if self.parent[n] else Matrix()
        return self.rest[n].inverted() @ up @ G[n] @ self.rest[n]

    def apply(self, spec):
        G = self.solve(spec)
        for n in self.order:
            self.ob.pose.bones[n].matrix_basis = self.basis(G, n)

    def clip(self, name, seconds, fn, loop=False):
        """fn(t in 0..1) -> pose spec. Keys every frame, so nothing needs baking later."""
        self.ob.animation_data_create()
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        self.ob.animation_data.action = act
        frames = round(seconds * FPS)
        last = {}
        for i in range(frames + 1):
            t = i / frames
            G = self.solve(fn(0.0 if loop and i == frames else t))
            for n in self.order:
                if n == "mount_weapon":
                    continue
                pb = self.ob.pose.bones[n]
                m = self.basis(G, n)
                q = m.to_quaternion()
                if n in last and q.dot(last[n]) < 0:
                    q.negate()
                last[n] = q
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=i)
                if not self.parent[n]:
                    pb.location = m.to_translation()
                    pb.keyframe_insert("location", frame=i)
        act.use_frame_range = True
        act.frame_start, act.frame_end = 0, frames
        self.ob.animation_data.action = None
        return act

    # ---- skinning
    def bind(self, ob, bone):
        """Follow one bone rigidly."""
        g = ob.vertex_groups.new(name=bone)
        g.add(range(len(ob.data.vertices)), 1.0, "REPLACE")

    def weights(self, ob, table):
        """table: {bone: per-vertex weights}"""
        for bone, w in table.items():
            g = ob.vertex_groups.new(name=bone)
            for i in np.nonzero(np.asarray(w) > .003)[0]:
                g.add([int(i)], float(w[i]), "REPLACE")

    def heat(self, ob, skip=()):
        bones = self.ob.data.bones
        off = [b for b in bones if b.name in skip and b.use_deform]
        for b in off:
            b.use_deform = False
        only(ob)
        self.ob.select_set(True)
        bpy.context.view_layer.objects.active = self.ob
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        for b in off:
            b.use_deform = True
        ob.modifiers.clear()
        ob.parent = None
        empty = sum(1 for v in ob.data.vertices if not v.groups)
        print("KIT heat weights on", ob.name, "- vertices without weights:", empty)
        if empty:
            raise RuntimeError("heat weighting failed")

    def matrix(self, ob):
        """Weights as an array, one column per bone in self.order."""
        idx = {g.index: self.order.index(g.name) for g in ob.vertex_groups if g.name in self.order}
        W = np.zeros((len(ob.data.vertices), len(self.order)))
        for v in ob.data.vertices:
            for g in v.groups:
                if g.group in idx:
                    W[v.index, idx[g.group]] = g.weight
        return W

    def posed(self, ob, spec):
        """Posed vertex positions, without Blender having to evaluate anything."""
        if not hasattr(self, "_w"):
            self._w, self._co = self.matrix(ob), coords(ob)
        G = self.solve(spec)
        out = np.zeros_like(self._co)
        for k, n in enumerate(self.order):
            w = self._w[:, k]
            if w.any():
                m = np.array(G[n])
                out += w[:, None] * (self._co @ m[:3, :3].T + m[:3, 3])
        return out

    def finish_skin(self, ob):
        only(ob)
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        ob.parent = self.ob
        ob.modifiers.new("Armature", "ARMATURE").object = self.ob


def kf(t, *keys):
    """Smoothly eased value through (time, value) keys. Values may be tuples."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            s = (t - t0) / (t1 - t0)
            s = s * s * (3 - 2 * s)
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * s for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * s
    return keys[-1][1]


# ------------------------------------------------------------------ texture and export

def bake(ob, name, folder, size=2048, density=None):
    """Pack UVs, bake every painted material into one image, and switch to a single material."""
    only(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    if density:
        uv = ob.data.uv_layers.active.data
        for f in ob.data.polygons:
            k = density(f.center)
            for l in f.loop_indices:
                uv[l].uv *= k
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=.0025)
    bpy.ops.object.mode_set(mode="OBJECT")
    img = bpy.data.images.new(name + "_colour", size, size)
    for m in ob.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = img
        m.node_tree.nodes.active = n
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 6
    bpy.ops.object.bake(type="EMIT", margin=8)
    img.filepath_raw = os.path.join(folder, name + "_colour.png")
    img.file_format = "PNG"
    img.save()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    tex = t.nodes.new("ShaderNodeTexImage")
    tex.image = img
    t.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    for a in [a.name for a in ob.data.attributes if a.name.startswith("p_")]:
        ob.data.attributes.remove(ob.data.attributes[a])


def export(rig, ob, blend, glb):
    rig.apply({})
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True, relative_remap=True)
    only(ob)
    rig.ob.select_set(True)
    bpy.context.view_layer.objects.active = rig.ob
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_def_bones=False,
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("KIT exported", os.path.basename(glb), tris(ob), "tris")
