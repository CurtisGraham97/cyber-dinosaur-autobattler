# Builds dinosaur skeletons over the game's rigs, standing or as remains in the death pose.
#   blender -b --factory-startup -P skeleton.py -- <game folder> <output folder> <shots, comma separated> [scale of picture]
import bpy, bmesh, sys, math, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, noise

G, OUT, SHOTS = sys.argv[sys.argv.index('--') + 1:][:3]
rest_args = sys.argv[sys.argv.index('--') + 4:]
PCT = int(rest_args[0]) if rest_args else 100
V = Vector


# --- Shapes. Every piece is one bone of the skeleton: {mesh, bone, kind, order, mat}

class Kit:
    def __init__(self):
        self.pieces = []

    def add(self, bm, bone, kind, order=0, mat='bone', subsurf=1, rough=0.012):
        me = bpy.data.meshes.new(kind)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        self.pieces.append(dict(me=me, bone=bone, kind=kind, order=order, mat=mat, subsurf=subsurf, rough=rough))
        return self.pieces[-1]


def spline(pts, n):
    """n points along a smooth curve through pts (any dimension)."""
    pts = [V(p) for p in pts]
    p = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for k in range(n):
        t = k / (n - 1) * (len(pts) - 1)
        i = min(int(t), len(pts) - 2)
        t -= i
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def lerp_list(vals, t):
    t = max(0.0, min(1.0, t)) * (len(vals) - 1)
    i = min(int(t), len(vals) - 2)
    return vals[i] + (vals[i + 1] - vals[i]) * (t - i)


def tube(bm, pts, radii, n=14, seg=10, flat=1.0, up=(0, 0, 1)):
    """A tapering tube. flat squashes it across `up`."""
    path = spline(pts, n)
    rings = []
    side = None
    for k, c in enumerate(path):
        d = (path[min(k + 1, n - 1)] - path[max(k - 1, 0)]).normalized()
        a = d.cross(V(up))
        if a.length < 0.05:
            a = d.cross(V((1, 0, 0)))
        a.normalize()
        if side is not None and a.dot(side) < 0:
            a = -a
        side = a
        b = d.cross(a).normalized()
        r = lerp_list(radii, k / (n - 1))
        rings.append([bm.verts.new(c + a * math.cos(w) * r * flat + b * math.sin(w) * r) for w in [math.tau * j / seg for j in range(seg)]])
    skin(bm, rings)
    return bm


def skin(bm, rings, cap=True):
    for p, q in zip(rings, rings[1:]):
        m = len(p)
        for j in range(m):
            bm.faces.new((p[j], p[(j + 1) % m], q[(j + 1) % m], q[j]))
    if cap:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])


def ball(bm, at, size, seg=10):
    m = Matrix.Translation(at) @ Matrix.Diagonal((*size, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2 + 2), radius=1, matrix=m)


def plate(bm, outline, thick, normal, bulge=0.0):
    """A flat bone with the given outline (3D points), thicker by bulge in the middle."""
    n = V(normal).normalized()
    pts = [V(p) for p in outline]
    mid = sum(pts, V((0, 0, 0))) / len(pts)
    layers = []
    for s in (-1, 1):
        edge = [bm.verts.new(p + n * s * thick * 0.35) for p in pts]
        inner = [bm.verts.new(mid + (p - mid) * 0.72 + n * s * thick * 0.5) for p in pts]
        core = bm.verts.new(mid + n * s * (thick * 0.5 + bulge))
        layers.append((edge, inner, core))
    m = len(pts)
    for edge, inner, core in layers:
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((edge[j], edge[k], inner[k], inner[j]))
            bm.faces.new((inner[j], inner[k], core))
    for j in range(m):
        k = (j + 1) % m
        bm.faces.new((layers[0][0][j], layers[0][0][k], layers[1][0][k], layers[1][0][j]))


def long_bone(kit, bone, a, b, r, kind='limb', order=0, bow=0.04, head=1.75, foot=1.6):
    """A limb bone: thin shaft, knobbly ends."""
    a, b = V(a), V(b)
    d = b - a
    mid = (a + b) / 2 + V((bow * d.length, 0, 0))
    bm = bmesh.new()
    tube(bm, [a, a + d * 0.2, mid, a + d * 0.8, b], [r * head * 0.75, r * head, r * 1.15, r * 0.95, r, r * 1.2, r * foot, r * foot * 0.8], n=16, seg=10)
    side = V((0, 1, 0))
    for s in (-1, 1):
        ball(bm, b + side * s * r * 0.75, (r * 1.0, r * 0.85, r * 0.95), 8)
    return kit.add(bm, bone, kind, order)


def claw(bm, at, way, size, down=0.5):
    way = V(way).normalized()
    at = V(at)
    tube(bm, [at, at + way * size * 0.55 + V((0, 0, size * 0.06)), at + way * size - V((0, 0, size * down))], [size * 0.2, size * 0.17, size * 0.02], n=7, seg=8)


# --- The spine: spools with a fin on top, side struts, and under the tail, chevrons

def vertebra(kit, at, way, r, length, fin, fin_len, wings, chevron, bone, kind, order):
    x = V(way).normalized()
    y = V((0, 1, 0))
    z = x.cross(y).normalized()
    if z.z < 0:
        z = -z
    at = V(at)
    bm = bmesh.new()
    h = length * 0.44
    tube(bm, [at - x * h, at - x * h * 0.5, at, at + x * h * 0.5, at + x * h], [r * 1.05, r * 1.12, r * 0.78, r * 0.72, r * 0.78, r * 1.12, r * 1.05], n=9, seg=10)
    if fin > 0.03:
        base = at + z * r * 0.6
        lean = -x * min(fin * 0.22, .12)
        w, t = fin_len * 0.5, r * 0.34
        rings = []
        for k, (f, ww, tt) in enumerate(((0, .9, 1.5), (0.45, .72, .85), (0.85, .85, .9), (1.0, .8, 1.0))):
            c = base + (z * fin + lean) * f
            rings.append([bm.verts.new(c + x * sx * w * ww + y * sy * t * tt) for sx, sy in ((-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6))])
        skin(bm, rings)
    if wings > 0.03:
        for s in (-1, 1):
            c = at + z * r * 0.7
            tube(bm, [c, c + y * s * wings * 0.6 + z * wings * 0.12, c + y * s * wings + z * wings * 0.1 - x * wings * 0.15], [r * .5, r * .36, r * .36, r * .42], n=6, seg=8, flat=1.3)
    if chevron > 0.04:
        c = at - z * r * 0.8 - x * length * 0.4
        tube(bm, [c, c - z * chevron * 0.6 - x * chevron * 0.2, c - z * chevron - x * chevron * 0.55], [r * .42, r * .3, r * .34, r * .2], n=7, seg=8)
    kit.add(bm, bone, kind, order)


def rib(kit, at, w, depth, back, r, s, bone, order, short=1.0):
    at = V(at)
    pts = [at + V((0, s * r * 1.5, r * 1.8)), at + V((-back * .1, s * w * .55, r * 2.0)), at + V((-back * .35, s * w * .98, -depth * .3)),
           at + V((-back * .7, s * w * .92, -depth * .68)), at + V((-back, s * w * .5, -depth))]
    path = spline(pts, 24)[:max(6, int(24 * short))]
    bm = bmesh.new()
    tube(bm, path, [r * 1.3, r * 1.05, r, r * .95, r * .9, r * (.55 if short == 1 else .8)], n=18, seg=8, flat=0.75, up=(1, 0, 0))
    return kit.add(bm, bone, 'rib', order)


# --- Skulls

def loft(sections, seg=22, power=2.6, narrow=0.25, shrink=0.0):
    """sections: (x, bottom, top, half width). Returns a bmesh along x."""
    bm = bmesh.new()
    rings = []
    count = 26
    for k in range(count):
        t = k / (count - 1)
        x, lo, hi, w = spline([(s[0], s[1], s[2], s[3]) for s in sections], count)[k] if False else LOFT(sections, t)
        lo, hi, w = lo + shrink, hi - shrink, max(w - shrink, 0.012)
        c, h = (lo + hi) / 2, max((hi - lo) / 2, 0.01)
        ring = []
        for j in range(seg):
            a = math.tau * j / seg
            ca, sa = math.cos(a), math.sin(a)
            yy = math.copysign(abs(ca) ** (2 / power), ca)
            zz = math.copysign(abs(sa) ** (2 / power), sa)
            ring.append(bm.verts.new((x, yy * w * (1 - narrow * (zz * .5 + .5)), c + zz * h)))
        rings.append(ring)
    skin(bm, rings)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def LOFT(sections, t):
    out = [spline([(s[i], 0, 0) for s in sections], 101)[round(t * 100)].x for i in range(4)]
    return out


def to_obj(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def carve(outer, inner, holes):
    """outer shell less its inside, with holes through the sides. holes: outlines in x, z."""
    a = to_obj(outer, 'skull')
    cutters = [to_obj(inner, 'inside')]
    for outline in holes:
        bm = bmesh.new()
        mid = sum((V(p) for p in outline), V((0, 0))) / len(outline)
        loop = spline([(*p, 0) for p in outline] + [(*outline[0], 0)], len(outline) * 4 + 1)[:-1]
        rings = [[bm.verts.new((p.x, y, p.y)) for p in loop] for y in (-1.5, 1.5)]
        skin(bm, rings)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        cutters.append(to_obj(bm, 'hole'))
    for c in cutters:
        m = a.modifiers.new('cut', 'BOOLEAN')
        m.object, m.operation, m.solver = c, 'DIFFERENCE', 'EXACT'
    m = a.modifiers.new('grid', 'REMESH')
    m.mode, m.voxel_size = 'VOXEL', 0.016
    m = a.modifiers.new('smooth', 'SMOOTH')
    m.factor, m.iterations = 0.5, 5
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    bm.from_object(a, dg)
    for o in [a] + cutters:
        bpy.data.objects.remove(o)
    return bm


def turn(bm, m):
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def tooth(bm, at, length, r, lean=0.35, down=-1):
    at = V(at)
    tube(bm, [at - V((0, 0, down * r * 1.5)), at + V((length * .06, 0, down * length * .5)), at + V((-length * lean, 0, down * length))], [r, r * .95, r * .6, r * .05], n=7, seg=8)


# --- T-rex

def trex():
    k = Kit()
    path = [(3.72, 3.2), (3.5, 3.23), (3.2, 3.24), (2.8, 3.14), (2.4, 3.12), (1.9, 3.24), (1.2, 3.36), (.5, 3.38), (0, 3.36), (-.6, 3.28), (-1.5, 3.2), (-2.5, 3.14),
            (-3.5, 3.14), (-4.5, 3.16), (-5.6, 3.28), (-6.75, 3.66)]
    line = spline([(p[0], 0, p[1]) for p in path], 1200)
    dist = [0]
    for a, b in zip(line, line[1:]):
        dist.append(dist[-1] + (b - a).length)

    def at_dist(d):
        i = min(range(0, 1200, 1), key=lambda i: abs(dist[i] - d)) if d < dist[-1] else 1199
        return line[i], (line[max(i - 4, 0)] - line[min(i + 4, 1199)]).normalized()

    d, order = 0.08, 0
    ribs = 0
    while d < dist[-1] - 0.05:
        x = at_dist(d)[0].x
        if x > 2.45:
            step, r, fin, wing, chev, bone, kind = .165, .125, .2, .2, 0, None, 'neck'
            bone = 'neck_3' if x > 3.32 else 'neck_2' if x > 2.88 else 'neck_1'
        elif x > .62:
            step, r, fin, wing, chev, kind = .15, .125, .3, .24, 0, 'back'
            bone = 'chest' if x > 1.75 else 'spine_2' if x > 1.15 else 'spine_1'
        elif x > -.42:
            step, r, fin, wing, chev, kind, bone = .19, .135, .34, .2, 0, 'back', 'hips'
        else:
            t = (x + .42) / (-6.75 + .42)
            step, r, fin = .27 - .07 * t, .128 * (1 - t) ** .8 + .018, .3 * (1 - t) ** 1.5
            wing, chev, kind = .26 * max(0, 1 - t * 1.7), .34 * max(0, 1 - t * 1.05) ** 1.1, 'tail'
            bone = 'tail_%d' % min(6, 1 + int((-.1 - x) / 1.1))
        p, way = at_dist(d + step / 2)
        vertebra(k, p, way, r, step, fin, step * .74, wing, chev, bone, kind, order)
        if kind == 'back' and .68 < x <= 2.45:
            f = (2.45 - x) / 1.75
            w = lerp_list([.42, .62, .72, .74, .7, .58], f)
            deep = lerp_list([.75, 1.05, 1.2, 1.2, 1.0, .62], f)
            for s in (-1, 1):
                rib(k, p, w, deep, .34, .04, s, bone, ribs)
            ribs += 1
        d += step
        order += 1
    # Belly ribs.
    for i in range(8):
        x = 1.72 - i * .15
        bm = bmesh.new()
        z = 1.98 + .02 * i
        tube(bm, [(x - .1, -.42, z + .2), (x, -.2, z + .04), (x + .06, 0, z), (x, .2, z + .04), (x - .1, .42, z + .2)], [.012, .022, .028, .022, .012], n=12, seg=6)
        k.add(bm, 'spine_2', 'belly', i, subsurf=0)
    for s, L in ((1, 'L'), (-1, 'R')):
        # Hips.
        bm = bmesh.new()
        y = .2 * s
        plate(bm, [(.72, y * 1.25, 3.42), (.66, y * 1.2, 3.16), (.38, y, 3.02), (.12, y, 2.9), (-.12, y, 2.94), (-.3, y, 3.08), (-.62, y * 1.1, 3.1), (-.68, y * 1.1, 3.34), (-.4, y, 3.54), (0, y, 3.62), (.42, y * 1.1, 3.6)], .09, (0, 1, 0), .02)
        k.add(bm, 'hips', 'pelvis', subsurf=2)
        bm = bmesh.new()
        tube(bm, [(.2, y * .95, 2.98), (.36, y * .6, 2.5), (.46, y * .3, 2.06), (.5, y * .25, 1.92)], [.1, .065, .055, .06, .1], n=12, seg=8)
        tube(bm, [(.24, y * .25, 1.92), (.5, y * .25, 1.88), (.86, y * .25, 1.96)], [.03, .085, .09, .03], n=8, seg=8)
        k.add(bm, 'hips', 'pelvis')
        bm = bmesh.new()
        tube(bm, [(-.1, y * .95, 2.98), (-.36, y * .6, 2.6), (-.72, y * .25, 2.2)], [.09, .055, .045, .06], n=12, seg=8)
        k.add(bm, 'hips', 'pelvis')
        # Shoulder and arm.
        bm = bmesh.new()
        tube(bm, [(2.3, .46 * s, 2.5), (2.12, .56 * s, 2.72), (1.8, .64 * s, 2.98), (1.42, .6 * s, 3.2)], [.1, .13, .075, .075, .1, .12], n=14, seg=8, flat=.4, up=(0, 1, 0))
        ball(bm, (2.36, .42 * s, 2.46), (.15, .05, .14))
        k.add(bm, 'chest', 'shoulder')
        long_bone(k, 'arm_' + L, (2.2, .55 * s, 2.52), (2.4, .68 * s, 2.06), .045, 'arm')
        long_bone(k, 'forearm_' + L, (2.41, .69 * s, 2.04), (2.62, .67 * s, 1.75), .03, 'arm')
        bm = bmesh.new()
        for o in (-.05, .05):
            tube(bm, [(2.63, .68 * s + o * .5, 1.72), (2.66, .69 * s + o, 1.6), (2.68, .7 * s + o * 1.3, 1.5)], [.026, .02, .024, .018, .024], n=9, seg=7)
            claw(bm, (2.68, .7 * s + o * 1.3, 1.5), (.35, 0, -1), .15, .02)
        k.add(bm, 'hand_' + L, 'arm')
        # Leg.
        y = .55 * s
        long_bone(k, 'thigh_' + L, (.05, .36 * s, 2.86), (.36, y, 1.9), .1, bow=.07)
        bm = bmesh.new()
        ball(bm, (.05, .26 * s, 2.9), (.12, .13, .12))
        k.add(bm, 'thigh_' + L, 'limb')
        long_bone(k, 'shin_' + L, (.33, y, 1.84), (-.26, y, 1.1), .082, bow=.05, head=2.0, foot=1.5)
        bm = bmesh.new()
        tube(bm, [(.24, y + .12 * s, 1.76), (-.08, y + .13 * s, 1.4), (-.28, y + .1 * s, 1.14)], [.05, .035, .025, .03], n=10, seg=7)
        k.add(bm, 'shin_' + L, 'limb')
        bm = bmesh.new()
        for o in (-1, 0, 1):
            tube(bm, [(-.25, y + o * .06, 1.06), (-.12, y + o * .075, .62), (.05, y + o * .115, .18)], [.07, .05, .046, .05, .07], n=12, seg=8)
        k.add(bm, 'foot_' + L, 'foot')
        bm = bmesh.new()
        for o, size in ((-1, .82), (0, 1.0), (1, .82)):
            a = math.radians(24 * o)
            f = V((math.cos(a), math.sin(a), 0))
            c = V((.1, y + o * .13, .12))
            for j, l in enumerate((.24, .19, .15)):
                e = c + f * l * size
                e.z = .085 - .01 * j
                tube(bm, [c, (c + e) / 2, e], [.062, .042, .04, .055], n=8, seg=8)
                c = e + f * .012
            claw(bm, c, f, .24, .28)
        k.add(bm, 'toes_' + L, 'foot')
    # Skull.
    sec = [(3.6, 3.0, 3.42, .26), (3.72, 2.93, 3.55, .36), (3.95, 2.95, 3.65, .39), (4.2, 2.94, 3.69, .34), (4.42, 2.98, 3.65, .24), (4.65, 3.01, 3.59, .205), (4.85, 3.02, 3.51, .18), (5.02, 3.03, 3.37, .14), (5.1, 3.09, 3.2, .06)]
    holes = [[(3.79, 3.06), (3.95, 3.05), (3.99, 3.2), (3.93, 3.42), (3.82, 3.4), (3.85, 3.22)],
             [(4.17, 3.08), (4.25, 3.2), (4.32, 3.4), (4.24, 3.54), (4.1, 3.5), (4.1, 3.26)],
             [(4.39, 3.13), (4.62, 3.12), (4.67, 3.22), (4.54, 3.44), (4.41, 3.46)],
             [(4.71, 3.14), (4.77, 3.17), (4.75, 3.25), (4.69, 3.22)],
             [(4.86, 3.23), (4.97, 3.2), (4.98, 3.27), (4.89, 3.33)]]
    bm = carve(loft(sec), loft(sec, shrink=.055), holes)
    for s in (-1, 1):
        # Brow.
        tube(bm, [(3.98, .24 * s, 3.55), (4.2, .25 * s, 3.6), (4.38, .165 * s, 3.6), (4.62, .11 * s, 3.55), (4.85, .08 * s, 3.45)], [.02, .07, .07, .05, .02], n=16, seg=8)
    k.add(bm, 'head', 'skull', subsurf=0, rough=.006)
    bm = bmesh.new()
    for s in (-1, 1):
        for i in range(10):
            x = 4.33 + i * .078
            w = LOFT(sec, 0)[3] if False else width_at(sec, x)
            big = [.10, .13, .17, .2, .215, .2, .18, .15, .16, .14, .12][i]
            tooth(bm, (x, s * (w * .8), 3.07), big * 1.2, .024 + big * .04, .3)
    k.add(bm, 'head', 'skull', mat='tooth', subsurf=0, rough=0)
    # Jaw.
    bm = bmesh.new()
    teeth = bmesh.new()
    for s in (-1, 1):
        rings = []
        for i in range(15):
            t = i / 14
            x = 3.68 + 1.36 * t
            y = s * lerp_list([.31, .315, .28, .22, .175, .145, .11, .03], t)
            hi = lerp_list([2.93, 3.0, 3.01, 2.94, 2.9, 2.9, 2.91, 2.92], t)
            lo = lerp_list([2.84, 2.76, 2.7, 2.7, 2.73, 2.74, 2.74, 2.82], t)
            th = lerp_list([.05, .045, .04, .045, .05, .055, .06, .05], t)
            c = (hi + lo) / 2
            h = (hi - lo) / 2
            rings.append([bm.verts.new((x, y + math.cos(a) * th, c + math.sin(a) * h)) for a in [math.tau * j / 10 for j in range(10)]])
        skin(bm, rings)
        for i in range(10):
            t = .43 + i * .056
            tooth(teeth, (3.68 + 1.36 * t, s * lerp_list([.31, .315, .28, .22, .175, .145, .11, .03], t), 2.9), [.09, .11, .13, .14, .15, .15, .14, .13, .11, .09][i], .025, .3, 1)
    k.add(bm, 'jaw', 'jaw')
    k.add(teeth, 'jaw', 'jaw', mat='tooth', subsurf=0, rough=0)
    return k


def width_at(sec, x):
    for a, b in zip(sec, sec[1:]):
        if a[0] <= x <= b[0]:
            return a[3] + (b[3] - a[3]) * (x - a[0]) / (b[0] - a[0])
    return sec[-1][3]


# --- Triceratops

def trike():
    k = Kit()
    path = [(3.42, 2.24), (3.1, 2.3), (2.7, 2.42), (2.3, 2.62), (1.9, 2.8), (1.4, 2.94), (.9, 3.0), (.3, 2.98), (-.2, 2.88), (-.7, 2.64), (-1.1, 2.36), (-1.5, 2.04), (-2.0, 1.68), (-2.5, 1.52), (-2.94, 1.55), (-3.45, 1.82)]
    line = spline([(p[0], 0, p[1]) for p in path], 1200)
    dist = [0]
    for a, b in zip(line, line[1:]):
        dist.append(dist[-1] + (b - a).length)

    def at_dist(d):
        i = min(range(1200), key=lambda i: abs(dist[i] - d)) if d < dist[-1] else 1199
        return line[i], (line[max(i - 4, 0)] - line[min(i + 4, 1199)]).normalized()

    d, order, ribs = .04, 0, 0
    while d < dist[-1] - .05:
        x = at_dist(d)[0].x
        if x > 2.35:
            step, r, fin, wing, chev, kind, bone = .165, .13, .2, .2, 0, 'neck', 'neck_2' if x > 2.88 else 'neck_1'
        elif x > .35:
            step, r, fin, wing, chev, kind = .175, .125, .27, .28, 0, 'back'
            bone = 'chest' if x > 1.47 else 'spine_2' if x > .86 else 'spine_1'
        elif x > -.55:
            step, r, fin, wing, chev, kind, bone = .165, .135, .26, .22, 0, 'back', 'hips'
        else:
            t = (x + .55) / (-3.45 + .55)
            step, r, fin = .165 - .045 * t, .115 * (1 - t) ** .8 + .018, .24 * (1 - t) ** 1.4
            wing, chev, kind = .22 * max(0, 1 - t * 1.4), .24 * max(0, 1 - t * 1.1), 'tail'
            ends = [-.76, -1.16, -1.57, -2.02, -2.49, -2.94, -3.29, -9]
            bone = 'tail_%d' % (1 + next(i for i, e in enumerate(ends) if x > e))
        p, way = at_dist(d + step / 2)
        vertebra(k, p, way, r, step, fin, step * .74, wing, chev, bone, kind, order)
        if kind == 'back' and .3 < x:
            f = (2.35 - x) / 2.0
            w = lerp_list([.48, .7, .84, .88, .86, .76, .6], f)
            deep = lerp_list([.95, 1.3, 1.5, 1.5, 1.35, 1.05, .7], f)
            for s in (-1, 1):
                rib(k, p, w, deep, .3, .05, s, bone, ribs)
            ribs += 1
        d += step
        order += 1
    for s, L in ((1, 'L'), (-1, 'R')):
        # Hips: a long blade that flares outward over the leg.
        bm = bmesh.new()
        y = .26 * s
        plate(bm, [(.95, .52 * s, 2.72), (.7, .5 * s, 2.6), (.3, y * 1.2, 2.56), (.02, y, 2.46), (-.25, y, 2.5), (-.62, y * 1.1, 2.46), (-.8, y * 1.1, 2.6), (-.5, y * 1.4, 2.82), (0, y * 1.8, 2.95), (.5, .52 * s, 2.92), (.9, .58 * s, 2.86)], .1, (0, .85, .5 * s), .02)
        k.add(bm, 'hips', 'pelvis', subsurf=2)
        bm = bmesh.new()
        tube(bm, [(.1, y, 2.5), (.45, y * 1.3, 2.3), (.85, y * 1.6, 2.2)], [.09, .06, .07, .11], n=10, seg=8, flat=.6)
        k.add(bm, 'hips', 'pelvis')
        bm = bmesh.new()
        tube(bm, [(-.15, y, 2.48), (-.55, y * .8, 2.1), (-1.0, y * .4, 1.9)], [.08, .055, .05, .05], n=12, seg=8)
        k.add(bm, 'hips', 'pelvis')
        # Shoulder.
        bm = bmesh.new()
        tube(bm, [(2.34, .6 * s, 1.86), (2.18, .68 * s, 2.15), (1.88, .74 * s, 2.5), (1.5, .62 * s, 2.86)], [.14, .15, .095, .1, .15, .16], n=14, seg=8, flat=.42, up=(0, 1, 0))
        ball(bm, (2.42, .5 * s, 1.8), (.17, .06, .15))
        k.add(bm, 'chest', 'shoulder')
        # Front leg: elbow points back.
        long_bone(k, 'upper_arm_' + L, (2.24, .66 * s, 1.84), (1.66, .7 * s, 1.18), .1, head=1.9)
        long_bone(k, 'forearm_' + L, (1.68, .68 * s, 1.12), (1.78, .66 * s, .42), .065, bow=.03)
        bm = bmesh.new()
        tube(bm, [(1.5, .74 * s, 1.26), (1.6, .75 * s, 1.05), (1.7, .74 * s, .44)], [.06, .09, .06, .05, .06], n=12, seg=8)
        k.add(bm, 'forearm_' + L, 'limb')
        toes(k, 'hand_' + L, V((1.78, .66 * s, .36)), 5, .3, .13, .05)
        # Back leg.
        long_bone(k, 'thigh_' + L, (-.04, .44 * s, 2.5), (.3, .58 * s, 1.5), .115, bow=.05)
        bm = bmesh.new()
        ball(bm, (-.03, .34 * s, 2.54), (.14, .15, .14))
        k.add(bm, 'thigh_' + L, 'limb')
        long_bone(k, 'shin_' + L, (.28, .58 * s, 1.43), (-.22, .58 * s, .5), .09, bow=.05, head=1.9)
        bm = bmesh.new()
        tube(bm, [(.2, .72 * s, 1.34), (-.05, .72 * s, .9), (-.22, .69 * s, .52)], [.05, .036, .028, .036], n=10, seg=7)
        k.add(bm, 'shin_' + L, 'limb')
        toes(k, 'foot_' + L, V((-.18, .58 * s, .42)), 4, .42, .15, .058)
    # Skull, built level and then tipped down.
    sec = [(-.05, -.22, .3, .22), (.1, -.3, .42, .33), (.35, -.34, .5, .38), (.55, -.26, .46, .3), (.8, -.2, .34, .2), (1.05, -.2, .32, .17), (1.3, -.2, .24, .135), (1.5, -.27, .08, .09), (1.66, -.42, -.16, .03)]
    holes = [[(.36, .1), (.48, .1), (.54, .2), (.48, .31), (.36, .31), (.3, .2)],
             [(.12, -.14), (.24, -.16), (.27, 0), (.2, .1), (.12, .04)],
             [(.72, .0), (.8, -.02), (.8, .06), (.73, .08)],
             [(1.05, -.08), (1.25, -.08), (1.34, .02), (1.24, .15), (1.06, .16), (.98, .04)]]
    bm = carve(loft(sec), loft(sec, shrink=.06), holes)
    tip = Matrix.Translation((3.5, 0, 2.18)) @ Matrix.Rotation(math.radians(46), 4, 'Y')
    # Cheek spikes.
    for s in (-1, 1):
        tube(bm, [(.22, .33 * s, -.2), (.16, .46 * s, -.3), (.1, .56 * s, -.42)], [.1, .07, .02], n=7, seg=8)
        tube(bm, [(.28, .24 * s, .42), (.46, .27 * s, .47), (.6, .2 * s, .38)], [.05, .1, .09, .03], n=8, seg=8)
    k.add(turn(bm, tip), 'head', 'skull', subsurf=0, rough=.007)
    # Frill: a shield bent like a saddle, with studs around the rim.
    bm = bmesh.new()
    base = V((3.42, 0, 2.42))
    m, n = V((-.55, 0, .835)), V((.835, 0, .55))

    def frill(a, r):
        wide = 1.0 * (1 + .06 * math.cos(2 * a))
        up = r * math.cos(a)
        out = r * math.sin(a) * wide
        return base + m * (up * 1.12) + V((0, out, 0)) + n * (.1 * r - .34 * out * out + .06 * math.sin(up * 3))
    steps, rows = 32, 7
    lo, hi = math.radians(-118), math.radians(118)
    faces = []
    for side in (-1, 1):
        grid = []
        for j in range(rows + 1):
            r = .04 + 1.02 * j / rows
            thick = .055 if j < rows else .04
            grid.append([bm.verts.new(frill(lo + (hi - lo) * i / steps, r * (1 + (.018 if i % 2 else -.006) * (j == rows))) + n * side * (thick * (1 + .35 * (j == rows - 1)) + .012 * math.cos(i * math.pi / 2) * (j in (2, 3, 4)))) for i in range(steps + 1)])
        faces.append(grid)
        for j in range(rows):
            for i in range(steps):
                bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    a, b = faces
    for j in range(rows):
        for i in (0, steps):
            bm.faces.new((a[j][i], a[j + 1][i], b[j + 1][i], b[j][i]))
    for i in range(steps):
        for j in (0, rows):
            bm.faces.new((a[j][i], a[j][i + 1], b[j][i + 1], b[j][i]))
    for i in range(15):
        w = math.radians(-94.5 + 13.5 * i)
        p, q = frill(w, 1.0), frill(w, 1.16)
        tube(bm, [p, (p + q) / 2, q], [.085, .075, .02], n=6, seg=8)
    k.add(bm, 'head', 'skull', order=1, subsurf=1, rough=.012)
    # Horns.
    bm = bmesh.new()
    for s in (-1, 1):
        tube(bm, [(3.98, .25 * s, 2.2), (4.3, .33 * s, 2.44), (4.8, .43 * s, 2.44), (5.4, .5 * s, 2.24), (5.98, .49 * s, 2.24)], [.15, .15, .125, .1, .075, .045, .008], n=20, seg=12)
    nose = tip @ V((1.12, 0, .26))
    tube(bm, [nose, nose + V((.2, 0, .08)), nose + V((.38, 0, .22))], [.13, .1, .055, .008], n=9, seg=10)
    k.add(bm, 'head', 'skull', mat='horn', subsurf=0, rough=.004)
    # Jaw.
    bm = bmesh.new()
    for s in (-1, 1):
        rings = []
        for i in range(15):
            t = i / 14
            y = s * lerp_list([.27, .28, .25, .2, .155, .11, .06, .02], t)
            top = lerp_list([-.3, -.28, -.36, -.33, -.31, -.32, -.36, -.42], t)
            low = lerp_list([-.42, -.56, -.58, -.55, -.52, -.52, -.56, -.5], t)
            rings.append([bm.verts.new((.12 + 1.42 * t, y + math.cos(a) * .055, (top + low) / 2 + math.sin(a) * (top - low) / 2)) for a in [math.tau * j / 10 for j in range(10)]])
        skin(bm, rings)
    k.add(turn(bm, tip), 'jaw', 'jaw')
    bm = bmesh.new()
    for s in (-1, 1):
        for i in range(9):
            x = .5 + i * .06
            tube(bm, [(x, s * .19, -.16), (x, s * .185, -.34)], [.036, .034, .02], n=4, seg=6)
    k.add(turn(bm, tip), 'head', 'skull', mat='tooth', subsurf=0, rough=0)
    return k


def toes(k, bone, top, count, reach, high, r):
    """A broad, hoofed foot."""
    bm = bmesh.new()
    for i in range(count):
        f = (i / (count - 1) - .5) * 2
        a = math.radians(38 * f)
        way = V((math.cos(a), math.sin(a), 0))
        p = top + V((0, f * .1, 0))
        q = V((top.x, top.y, high)) + way * reach * .5 + V((0, f * .04, 0))
        tube(bm, [p, (p + q) / 2, q], [r * 1.2, r * .8, r * .8, r * 1.2], n=8, seg=8)
        e = q + way * reach * .3 - V((0, 0, high * .35))
        tube(bm, [q, (q + e) / 2, e], [r * 1.1, r * .8, r], n=6, seg=8)
        tip = e + way * reach * .3 - V((0, 0, high * .25))
        tube(bm, [e, tip], [r * 1.1, r * 1.25, r * .5], n=5, seg=8)
    k.add(bm, bone, 'foot')


# --- Look

def bone_mat(name, light, mid, dark, stain):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    L = nt.links.new
    out = N('ShaderNodeOutputMaterial')
    em = N('ShaderNodeEmission')
    L(em.outputs[0], out.inputs[0])
    dif = N('ShaderNodeBsdfDiffuse')
    rgb = N('ShaderNodeShaderToRGB')
    L(dif.outputs[0], rgb.inputs[0])
    ao = N('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = .22
    ao.samples = 16
    mul = N('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    pw = N('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 1.1
    L(ao.outputs['AO'], pw.inputs[0])
    L(rgb.outputs[0], mul.inputs[0])
    L(pw.outputs[0], mul.inputs[1])
    ramp = N('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    ramp.color_ramp.interpolation = 'LINEAR'
    e[0].position, e[0].color = .1, dark
    e[1].position, e[1].color = .17, mid
    for pos, c in ((.4, mid), (.48, light)):
        x = e.new(pos)
        x.color = c
    L(mul.outputs[0], ramp.inputs[0])
    geo = N('ShaderNodeTexCoord')
    n1 = N('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 3.2
    n1.inputs['Detail'].default_value = 5
    L(geo.outputs['Object'], n1.inputs['Vector'])
    r1 = N('ShaderNodeValToRGB')
    r1.color_ramp.elements[0].position, r1.color_ramp.elements[1].position = .52, .66
    L(n1.outputs[0], r1.inputs[0])
    mix = N('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    f = N('ShaderNodeMath')
    f.operation = 'MULTIPLY'
    f.inputs[1].default_value = .6
    L(r1.outputs[0], f.inputs[0])
    L(f.outputs[0], mix.inputs[0])
    L(ramp.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = stain
    # Inked cracks, as on the dinosaurs' hides.
    vor = N('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 3.4
    warp = N('ShaderNodeVectorMath')
    n2 = N('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 5
    L(geo.outputs['Object'], n2.inputs['Vector'])
    sc = N('ShaderNodeVectorMath')
    sc.operation = 'SCALE'
    sc.inputs['Scale'].default_value = .35
    L(n2.outputs['Color'], sc.inputs[0])
    L(geo.outputs['Object'], warp.inputs[0])
    L(sc.outputs[0], warp.inputs[1])
    L(warp.outputs[0], vor.inputs['Vector'])
    lt = N('ShaderNodeMath')
    lt.operation = 'LESS_THAN'
    lt.inputs[1].default_value = .016
    L(vor.outputs['Distance'], lt.inputs[0])
    n3 = N('ShaderNodeTexNoise')
    n3.inputs['Scale'].default_value = 2.1
    L(geo.outputs['Object'], n3.inputs['Vector'])
    gt = N('ShaderNodeMath')
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = .53
    L(n3.outputs[0], gt.inputs[0])
    both = N('ShaderNodeMath')
    both.operation = 'MULTIPLY'
    L(lt.outputs[0], both.inputs[0])
    L(gt.outputs[0], both.inputs[1])
    half = N('ShaderNodeMath')
    half.operation = 'MULTIPLY'
    half.inputs[1].default_value = .75
    L(both.outputs[0], half.inputs[0])
    mix2 = N('ShaderNodeMix')
    mix2.data_type = 'RGBA'
    L(half.outputs[0], mix2.inputs[0])
    L(mix.outputs[2], mix2.inputs[6])
    mix2.inputs[7].default_value = hexc('3a2a20')
    L(mix2.outputs[2], em.inputs[0])
    return m


def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c) + (1,)


def flat_mat(name, color, backface=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = color
    nt.links.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = backface
    return m


# --- Posing

def rig_matrices(name, clip):
    """Each rig bone's move from rest to the end of a clip, and its rest ends."""
    before = set(bpy.data.objects)
    acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=f'{G}/assets/models/{name}/{name}.glb')
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    act = [a for a in bpy.data.actions if a not in acts and clip in a.name.lower()][0]
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(act.frame_range[1]))
    bpy.context.view_layer.update()
    w = arm.matrix_world.copy()
    mats = {b.name: w @ b.matrix @ b.bone.matrix_local.inverted() @ w.inverted() for b in arm.pose.bones}
    ends = {b.name: (w @ b.head_local, w @ b.tail_local) for b in arm.data.bones}
    for o in new:
        bpy.data.objects.remove(o)
    return mats, ends


def low(me, m):
    return min((m @ v.co).z for v in me.vertices)


def centre(me, m):
    return m @ (sum((v.co for v in me.vertices), V()) / len(me.vertices))


def about(p, m):
    return Matrix.Translation(p) @ m @ Matrix.Translation(-p)


def settle(name, kit, mats, seed=4):
    """Lay the bones where the flesh let go of them: the trunk on its side, the rest on the ground."""
    rnd = random.Random(seed)
    P = kit.pieces
    for p in P:
        p['m'] = mats[p['bone']].copy()
    trunk = [p for p in P if p['kind'] in ('back', 'rib', 'pelvis', 'shoulder', 'belly')]
    core = [p for p in P if p['kind'] in getattr(kit, 'core', ('rib', 'pelvis'))]
    rest(core, P, (30, 6))
    lows = sorted(low(p['me'], p['m']) for p in core)
    drop = Matrix.Translation((0, 0, -lows[len(lows) // 12] - .03))
    for p in P:
        p['m'] = drop @ p['m']
    # Neck and tail sag from the trunk to the ground, bone by bone.
    for kind in ('neck', 'tail'):
        chain = sorted([p for p in P if p['kind'] == kind], key=lambda p: p['order'], reverse=kind == 'neck')
        for i, p in enumerate(chain):
            f = min(1, (i + 1) / (5 if kind == 'neck' else 9))
            f = f * f * (3 - 2 * f)
            fall = low(p['me'], p['m']) + .015
            p['m'] = Matrix.Translation((rnd.uniform(-.015, .015), rnd.uniform(-.02, .02), -fall * f)) @ p['m']
            c = centre(p['me'], p['m'])
            p['m'] = about(c, Matrix.Rotation(rnd.uniform(-.13, .13), 4, 'Z') @ Matrix.Rotation(rnd.uniform(-.15, .15), 4, 'X')) @ p['m']
    for p in P:
        if p.get('ride'):
            p['m'] = p['ride']['m'].copy()
    for kind in ('skull', 'jaw'):
        part = [p for p in P if p['kind'] == kind]
        fall = min(low(p['me'], p['m']) for p in part) + .04
        move = Matrix.Translation((0, 0, -fall))
        c = centre(part[0]['me'], part[0]['m'])
        if kind == 'jaw':
            move = Matrix.Translation((.05, 0, -fall)) @ about(c, Matrix.Rotation(.12, 4, 'Z'))
        for p in part:
            p['m'] = move @ p['m']
        rest(part, part, (72, 36))
    return P


def rest(parts, movers, spans, fixed=None):
    """Tip a heap of bones about its middle to where it lies lowest, as a dropped thing comes to rest."""
    pts = [p['m'] @ v.co for p in parts for v in list(p['me'].vertices)[::5]]
    c = sum(pts, V()) / len(pts)
    rel = np.array([p - c for p in pts])
    best = None
    for a in range(-spans[0], spans[0] + 1, 6):
        for b in range(-spans[1], spans[1] + 1, 6):
            r = Matrix.Rotation(math.radians(a), 3, 'X') @ Matrix.Rotation(math.radians(b), 3, 'Y')
            high = -float((rel @ np.array(r[2])).min()) + .0006 * (abs(a) + abs(b))
            if best is None or high < best[0]:
                best = (high, r)
    high, r = best
    move = Matrix.Translation((c.x, c.y, high - .05)) @ r.to_4x4() @ Matrix.Translation(-c)
    for p in movers:
        p['m'] = move @ p['m']


def lay(piece_list, a, b, a2, b2, m):
    """Move pieces so that the line a-b, already moved by m, lies along a2-b2."""
    p, q = m @ a, m @ b
    r = (q - p).normalized().rotation_difference((b2 - a2).normalized()).to_matrix().to_4x4()
    if a2 is not None and piece_list[0]["bone"].startswith("toes"):
        a2 = a2 - (b2 - a2).normalized() * .14
    move = Matrix.Translation(a2) @ r @ Matrix.Translation(-p)
    for x in piece_list:
        x['m'] = move @ x['m']


def flatten(part, m, a, b):
    """Roll a foot about its own length until the toes lie side by side on the ground."""
    side = part[0]['m'].to_3x3() @ V((0, 1, 0))
    d = (b - a).normalized()
    want = d.cross(V((0, 0, 1)))
    if want.length < .1:
        return
    want.normalize()
    side = (side - d * side.dot(d)).normalized()
    if want.dot(side) < 0:
        want = -want
    turn_ = math.atan2(side.cross(want).dot(d), side.dot(want)) * .8
    for x in part:
        x['m'] = about(a, Matrix.Rotation(turn_, 4, d)) @ x['m']
    fall = min(low(x['me'], x['m']) for x in part)
    for x in part:
        x['m'] = Matrix.Translation((0, 0, -fall - .015)) @ x['m']


def lay_limbs(kit, ends, chains, seed=2):
    rnd = random.Random(seed)
    P = kit.pieces
    for chain in chains:
        start = None
        for i, bone in enumerate(chain):
            part = [p for p in P if p['bone'] == bone and p['kind'] in ('limb', 'arm', 'foot')]
            if not part:
                continue
            m = part[0]['m']
            a, b = ends[bone]
            if bone.startswith(('hand_', 'foot_')) and len(chain) == 3 or bone.startswith('hand_'):
                b = V((b.x, b.y, max(b.z, .1)))
            p, q = m @ a, m @ b
            length = (q - p).length
            if start is None:
                start = p
            flat = V((q.x - p.x, q.y - p.y, 0))
            if flat.length < .1 * length:
                flat = V((1, 0, 0))
            aim = max(.09, 0) - start.z
            aim = max(-length * .85, min(length * .85, aim))
            run = math.sqrt(max(length ** 2 - aim ** 2, .01))
            end = start + flat.normalized() * run + V((0, 0, aim))
            lay(part, a, b, start, end, m)
            fall = min(low(x['me'], x['m']) for x in part)
            if fall < -.03 or i > 1:
                for x in part:
                    x['m'] = Matrix.Translation((0, 0, -fall - .015)) @ x['m']
            if bone.startswith(('foot_', 'toes_', 'hand_')):
                flatten(part, m, start, end)
            start = end + V((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), 0)) + (end - start).normalized() * .04


# --- Scene

def build(kit, mats, coll, place=Matrix(), ink=.016):
    root = bpy.data.objects.new('root', None)
    coll.objects.link(root)
    root.matrix_world = place
    for p in kit.pieces:
        me = p['me'].copy()
        me.materials.clear()
        me.materials.append(mats[p['mat']])
        me.materials.append(mats['ink'])
        if p['rough']:
            off = V((p['order'] * 3.1, len(p['bone']), 0))
            for v in me.vertices:
                v.co += v.normal * noise.noise(v.co * 6 + off) * p['rough']
        o = bpy.data.objects.new(p['kind'], me)
        coll.objects.link(o)
        o.parent = root
        o.matrix_local = p.get('m', Matrix())
        if p['subsurf']:
            s = o.modifiers.new('sub', 'SUBSURF')
            s.levels = s.render_levels = p['subsurf']
        s = o.modifiers.new('ink', 'SOLIDIFY')
        s.thickness, s.offset = ink, 1
        s.use_flip_normals = True
        s.material_offset = 1
        s.use_rim = False
    return root


def start_scene(w, h, sun=(-.45, -.55, .75), sky=(.62, .66, .8), power=.55):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, PCT
    sc.view_settings.view_transform = 'Standard'
    sc.eevee.taa_render_samples = 32
    wd = bpy.data.worlds.new('w')
    wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs[0].default_value = (*sky, 1)
    wd.node_tree.nodes['Background'].inputs[1].default_value = .3
    nt = wd.node_tree
    lp, ad = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMath')
    ad.operation, ad.inputs[1].default_value, ad.inputs[2].default_value = 'MULTIPLY_ADD', .7, .3
    nt.links.new(lp.outputs['Is Camera Ray'], ad.inputs[0])
    nt.links.new(ad.outputs[0], nt.nodes['Background'].inputs[1])
    sc.world = wd
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    s.data.energy = power * 3.6
    s.data.angle = .02
    s.rotation_euler = V(sun).to_track_quat('Z', 'Y').to_euler()
    sc.collection.objects.link(s)
    mats = {
        'bone': bone_mat('bone', hexc('f4ead0'), hexc('d9c69c'), hexc('8f7a62'), hexc('c9a877')),
        'tooth': bone_mat('tooth', hexc('fffaf0'), hexc('e9dcbc'), hexc('a08c70'), hexc('e0c69a')),
        'horn': bone_mat('horn', hexc('dcc08a'), hexc('b8955c'), hexc('6e5437'), hexc('b08a55')),
        'ink': flat_mat('ink', hexc('191312'), True),
    }
    return sc, mats


def camera(sc, at, way, size, lens=None):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(c)
    sc.camera = c
    d = V(way).normalized()
    c.data.clip_end = 500
    if lens:
        c.data.lens = lens
        c.location = V(at) + d * size
    else:
        c.data.type = 'ORTHO'
        c.data.ortho_scale = size
        c.location = V(at) + d * 60
    c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return c


def render(sc, name):
    sc.render.filepath = f'{OUT}/{name}.png'
    bpy.ops.render.render(write_still=True)
    print('DONE', name)


SCALE = {}
CHAINS = {
    'trex': [('thigh_L', 'shin_L', 'foot_L', 'toes_L'), ('thigh_R', 'shin_R', 'foot_R', 'toes_R'), ('arm_L', 'forearm_L', 'hand_L'), ('arm_R', 'forearm_R', 'hand_R')],
    'trike': [('thigh_L', 'shin_L', 'foot_L'), ('thigh_R', 'shin_R', 'foot_R'), ('upper_arm_L', 'forearm_L', 'hand_L'), ('upper_arm_R', 'forearm_R', 'hand_R')],
}
MAKE = {'trex': trex, 'trike': trike}


def remains(name):
    mats, ends = rig_matrices(name, 'death')
    kit = MAKE[name]()
    settle(name, kit, mats)
    lay_limbs(kit, ends, CHAINS[name])
    return kit


def ground(sc, color, size=60):
    me = bpy.data.meshes.new('ground')
    me.from_pydata([(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new('ground', me)
    sc.collection.objects.link(o)
    m = bpy.data.materials.new('ground')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out, em, dif, rgb, ramp = N('ShaderNodeOutputMaterial'), N('ShaderNodeEmission'), N('ShaderNodeBsdfDiffuse'), N('ShaderNodeShaderToRGB'), N('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position, e[1].position = .2, .3
    e[0].color = tuple(c * .55 for c in color[:3]) + (1,)
    e[1].color = color
    L(dif.outputs[0], rgb.inputs[0]); L(rgb.outputs[0], ramp.inputs[0]); L(ramp.outputs[0], em.inputs[0]); L(em.outputs[0], out.inputs[0])
    me.materials.append(m)
    return o


SIDE = {'trex': ((-.85, 0, 1.95), 13.2), 'trike': ((1.25, 0, 1.75), 11.2)}

def battlefield(which):
    """Remains among the living, at the game's own scale and camera angle."""
    sc, mats = start_scene(1920, 1080, sun=(-.5, -.35, .8), power=.8)
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = hexc('1b2036')
    W, R = 5.0, 5.0 / math.sqrt(3)

    def spot(c, r):
        return V((W * (c + .5 * (r & 1)), -1.5 * R * r, 0))

    def bring(path, place, clip=None, soft=False):
        old, olda = set(bpy.data.objects), set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in old]
        for o in new:
            if clip and o.type == 'ARMATURE':
                for tr in o.animation_data.nla_tracks:
                    tr.mute = True
                act = [a for a in bpy.data.actions if a not in olda and clip in a.name.lower()][0]
                o.animation_data.action = act
                o.animation_data.action_slot = act.slots[0]
        root = bpy.data.objects.new('place', None)
        sc.collection.objects.link(root)
        for o in new:
            if o.parent is None:
                o.parent = root
        root.matrix_world = place
        bpy.context.view_layer.update()
        for m in {s.material for o in new for s in o.material_slots if s.material}:
            n = m.node_tree.nodes.get('Principled BSDF') if soft else None
            if n:
                n.inputs['Emission Strength'].default_value = .4
                if n.inputs['Base Color'].links:
                    m.node_tree.links.new(n.inputs['Base Color'].links[0].from_socket, n.inputs['Emission Color'])
        return new
    tiles = {}
    rnd = random.Random(11)
    for r in range(-9, 10):
        for c in range(-8, 9):
            kind = 'sand' if c + (r % 3) * .5 > .5 else 'grass'
            if (c, r) in ((-3, -2), (4, -2), (-4, 2), (3, 3), (0, -4), (-1, 4)):
                kind = 'rock' if (c, r) in ((4, -2), (-4, 2), (-1, 4)) else 'trees'
            if kind not in tiles:
                tiles[kind] = bring(f'{G}/assets/models/terrain/hex_{kind}.glb', Matrix.Translation((0, 0, -500)))
            root = bpy.data.objects.new('tile', None)
            sc.collection.objects.link(root)
            root.matrix_world = Matrix.Translation(spot(c, r))
            for o in tiles[kind]:
                if o.type == 'MESH':
                    q = o.copy()
                    sc.collection.objects.link(q)
                    q.parent = root
                    q.matrix_parent_inverse = Matrix()
                    q.matrix_basis = Matrix.Translation((0, 0, 500)) @ o.matrix_world
    size = {'trex': 21.9 * .36 / 11.99, 'trike': 19.5 * .36 / 9.5}

    def put(name, c, r, way):
        return Matrix.Translation(spot(c, r) + V((0, 0, .05))) @ Matrix.Rotation(math.radians(way), 4, 'Z') @ Matrix.Scale(size[name], 4)
    bpy.context.view_layer.update()
    for name, c, r, way in (('trex', -1, 0, 0), ('trike', 1, 1, 185)):
        kit = remains(name)
        mid = sum((centre(p['me'], p['m']) for p in kit.pieces if p['kind'] == 'rib'), V()) / sum(p['kind'] == 'rib' for p in kit.pieces)
        build(kit, mats, sc.collection, put(name, c, r, way) @ Matrix.Translation((-mid.x * .6, -mid.y, 0)), ink=.022)
    bring(f'{G}/assets/models/trex/trex.glb', put('trex', 1, -1, 205), 'idle', True)
    bring(f'{G}/assets/models/trike/trike.glb', put('trike', -1, 2, 12), 'idle', True)
    sc.frame_set(8)
    y, p = math.radians(15), math.radians(45)
    way = (-math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))
    cam = camera(sc, (.9, -.4, .5), way, 29)
    render(sc, 'game_close')
    cam.data.ortho_scale = 1280 / 24
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = 100
    render(sc, 'game_play')


def export(name, limit=15000, ink=.03):
    """One light mesh for the game: the remains, coloured by vertex, inside a black shell for the outline."""
    from mathutils.bvhtree import BVHTree
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit = remains(name)
    whole, tint = bmesh.new(), []
    tones = {'bone': ('f0e4c6', 'c9a877'), 'tooth': ('fffaf0', 'e9dcbc'), 'horn': ('c08a3e', '8a5c28')}
    layer = whole.loops.layers.float_color.new('Color')
    for p in kit.pieces:
        me = p['me'].copy()
        off = V((p['order'] * 3.1, len(p['bone']), 0))
        for v in me.vertices:
            v.co += v.normal * noise.noise(v.co * 6 + off) * p['rough']
        me.transform(p['m'])
        o = bpy.data.objects.new('part', me)
        bpy.context.scene.collection.objects.link(o)
        d = o.modifiers.new('less', 'DECIMATE')
        d.ratio = {'skull': .13, 'rib': .34, 'neck': .4, 'back': .34, 'tail': .4, 'belly': .3}.get(p['kind'], .42)
        if p['kind'] == 'skull' and len(me.polygons) < 6000:
            d.ratio = .4
        bm = bmesh.new()
        bm.from_object(o, bpy.context.evaluated_depsgraph_get())
        lay_ = bm.loops.layers.float_color.new('Color')
        a, b = (V(hexc(h)[:3]) for h in tones[p['mat']])
        for face in bm.faces:
            face.smooth = True
            for loop in face.loops:
                k = max(0, min(1, (noise.noise(loop.vert.co * 1.7) + .05) * 2.2)) * .75
                loop[lay_] = (*a.lerp(b, k), 1)
        tmp = bpy.data.meshes.new('t')
        bm.to_mesh(tmp)
        bm.free()
        whole.from_mesh(tmp)
        bpy.data.objects.remove(o)
    tree = BVHTree.FromBMesh(whole)
    rnd = random.Random(1)
    rays = [V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() for _ in range(20)]
    whole.normal_update()
    dark = V(hexc('5f4a38')[:3])
    for v in whole.verts:
        hits = 0
        for r in rays:
            r = r if r.dot(v.normal) > 0 else -r
            start = v.co + v.normal * .02 + r * .01
            if tree.ray_cast(start, r, .4)[0] or start.z + r.z * .4 < 0:
                hits += 1
        k = max(0, hits / len(rays) - .15) * .95
        for loop in v.link_loops:
            c = V(loop[layer][:3])
            loop[layer] = (*c.lerp(dark, min(k, .85)), 1)
    me = bpy.data.meshes.new(name + '_bones')
    whole.to_mesh(me)
    me.transform(Matrix.Scale(1 / SCALE.get(name, 1), 4))
    ink /= SCALE.get(name, 1)
    whole.free()
    o = bpy.data.objects.new(name + '_bones', me)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('Bone')
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Roughness'].default_value = .9
    c = m.node_tree.nodes.new('ShaderNodeVertexColor')
    c.layer_name = 'Color'
    m.node_tree.links.new(c.outputs[0], p.inputs['Base Color'])
    m.use_backface_culling = True
    black = bpy.data.materials.new('Ink')
    black.use_nodes = True
    q = black.node_tree.nodes['Principled BSDF']
    q.inputs['Base Color'].default_value = hexc('191312')
    q.inputs['Roughness'].default_value = 1
    q.inputs['Specular IOR Level'].default_value = 0
    black.use_backface_culling = True
    me.materials.clear()
    me.materials.append(m)
    me.materials.append(black)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    if tris > 24000:
        less = o.modifiers.new('less', 'DECIMATE')
        less.ratio = 24000 / tris
    s = o.modifiers.new('ink', 'SOLIDIFY')
    s.thickness, s.offset, s.use_flip_normals, s.material_offset, s.use_rim = ink, 1, True, 1, False
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}_bones.glb', export_format='GLB', use_selection=True, export_apply=True, export_vertex_color='MATERIAL', export_animations=False)
    # Tone the bones down for the bright sun on the board. figure.gd turns the vertex colours on.
    import json, struct
    path = f'{OUT}/{name}_bones.glb'
    data = open(path, 'rb').read()
    size = struct.unpack('<I', data[12:16])[0]
    head = json.loads(data[20:20 + size])
    head['materials'][0]['pbrMetallicRoughness']['baseColorFactor'] = [.74, .71, .66, 1]
    text = json.dumps(head).encode()
    text += b' ' * (-len(text) % 4)
    tail = data[20 + size:]
    open(path, 'wb').write(b'glTF' + struct.pack('<III', 2, 20 + len(text) + len(tail), len(text)) + b'JSON' + text + tail)
    xs = [v.co for v in me.vertices]
    print('DONE', name, 'bones', len(me.polygons), 'faces, x', round(min(v.x for v in xs), 2), round(max(v.x for v in xs), 2), 'z', round(min(v.z for v in xs), 2), round(max(v.z for v in xs), 2))


if __name__ == '__main__':
    for shot in SHOTS.split(','):
        name, view = shot.split('_')
        if view == 'export':
            export(name)
        elif view == 'game':
            battlefield(name)
        elif view == 'head':
            sc, mats = start_scene(1200, 900, sun=(.5, -.75, .65), power=.75)
            kit = MAKE[name]()
            kit.pieces = [p for p in kit.pieces if p['kind'] in ('skull', 'jaw')]
            build(kit, mats, sc.collection, ink=.01)
            sc.render.film_transparent = True
            camera(sc, {'trex': (4.37, 0, 3.13), 'trike': (4.35, 0, 2.05)}[name], (.42, -1, .22), {'trex': 2.0, 'trike': 4.5}[name])
            render(sc, shot)
        elif view == 'side':
            sc, mats = start_scene(1800, 900, sun=(.35, -.75, .7))
            build(MAKE[name](), mats, sc.collection)
            sc.render.film_transparent = True
            at, size = SIDE[name]
            camera(sc, at, (.0, -1, .045), size)
            bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{name}_skeleton.blend', compress=True)
            sc.world.node_tree.nodes['Background'].inputs[0].default_value = hexc('c8cfe0')
            render(sc, shot)
        elif view == 'front':
            sc, mats = start_scene(1400, 1000, sun=(.5, -.6, .8), power=.8)
            build(MAKE[name](), mats, sc.collection)
            ground(sc, hexc('c8cfe0'))
            sc.world.node_tree.nodes['Background'].inputs[0].default_value = hexc('c8cfe0')
            camera(sc, {'trex': (.6, 0, 1.9), 'trike': (1.6, 0, 1.6)}[name], (.8, -.62, .22), {'trex': 19, 'trike': 15}[name], 60)
            render(sc, shot)
        elif view == 'dead':
            sc, mats = start_scene(1800, 1200, sun=(-.35, -.55, .8))
            build(remains(name), mats, sc.collection)
            ground(sc, hexc('b9a98a'))
            camera(sc, {'trex': (-.7, 0, .3), 'trike': (1.2, 0, .3)}[name], {'trex': (.3, -.8, .75), 'trike': (.3, .8, .75)}[name], {'trex': 12.5, 'trike': 11}[name])
            render(sc, shot)
