"""Builds the Brachiosaurus base: mesh, UVs and baked colour / ink / normal textures.

    blender -b --factory-startup --python brachio_build.py -- <texture_dir> <out.blend> <texture_size>

The shape is traced from the side-on reference picture, so coordinates below are picture
pixels (px right, py down) and Y is pixels sideways. K turns them into metres: 22 m from
nose to tail tip, the same metre scale as the 12 m T-Rex. Faces +X, feet on Z = 0.
"""
import os, time
_dir = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_dir, "brachio_common.py"), encoding="utf-8-sig").read())
import bmesh
from mathutils.kdtree import KDTree
T0 = time.time(); SIZE = SCALE
def tick(m): print("STEP %5.1fs %s" % (time.time() - T0, m), flush=True)
K, PX0, PY0 = 22.0 / 876, 455, 546
def W(px, py, y=0): return Vector(((px - PX0) * K, y * K, (PY0 - py) * K))
flat = {k: glow("M_" + k, "#808080") for k in ("Hide", "Claw", "Eye", "Black")}
H = flat["Hide"]

class Pair:
    """Loft through cross-sections given as two outline points: (ax, ay, bx, by, y, half width, squareness)."""
    def __init__(s, rows): s.a = np.array(rows, float); s.n = len(rows)
    def row(s, t):
        t = min(max(t, 0), s.n - 1); i = min(int(t), s.n - 2); f = t - i; a = s.a
        p0, p1, p2, p3 = a[max(i - 1, 0)], a[i], a[i + 1], a[min(i + 2, s.n - 1)]
        r = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
        r[5] = max(r[5], .4); return r
    def ring(s, t, seg):
        r = s.row(t); A, B = W(r[0], r[1], r[4]), W(r[2], r[3], r[4]); c, u = (A + B) / 2, (A - B) / 2; e = 2 / r[6]; out = []
        for k in range(seg):
            q = 2 * math.pi * k / seg; x, z = math.cos(q), math.sin(q)
            z2 = math.copysign(abs(z) ** e, z); out.append((c + Vector((0, math.copysign(abs(x) ** e, x) * r[5] * K, 0)) + u * z2, z2))
        return out
    def solid(s, per=8, seg=40):
        N = (s.n - 1) * per; v = [p for i in range(N + 1) for p, _ in s.ring(i / per, seg)]
        f = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(N) for k in range(seg)]
        f += [tuple(range(seg)), tuple(N * seg + k for k in range(seg))]
        o = mesh("s", v, f, H, True); recalc(o); return o

# ---------------------------------------------------------------- anatomy (top outline, bottom outline)
body = Pair([(21, 428, 18, 428, 0, 1, 2), (10.5, 411, 18, 409, 0, 3, 2), (14, 391, 22, 396, 0, 4.5, 2), (27, 375, 33, 387, 0, 6.5, 2), (45, 364, 48, 381, 0, 8.5, 2), (80, 349, 82, 373, 0, 12, 2),
             (120, 337, 121, 370, 0, 15.5, 2), (160, 327, 160, 370, 0, 19, 2), (200, 316, 200, 373, 0, 25, 2), (240, 303, 237, 378, 0, 33, 2), (280, 286, 270, 389, 0, 43, 2.05), (320, 266, 304, 404, 0, 53, 2.1),
             (360, 248, 347, 416, 0, 62, 2.15), (400, 235, 395, 427, 0, 72, 2.2), (440, 221, 440, 430, 0, 79, 2.2), (480, 211, 482, 423, 0, 79, 2.2), (515, 209, 525, 407, 0, 73, 2.15), (545, 212, 562, 384, 0, 64, 2.1),
             (572, 215, 588, 360, 0, 54, 2.1), (598, 213, 606, 330, 0, 45, 2.05), (622, 206, 628, 302, 0, 37, 2), (645, 193, 662, 273, 0, 31, 2), (667, 176, 688, 248, 0, 27, 2), (686, 155, 709, 223, 0, 24.5, 2),
             (703, 133, 727, 196, 0, 22.5, 2), (722, 109, 744, 166, 0, 21, 2), (743, 85, 761, 137, 0, 19.5, 2), (764, 67, 778, 114, 0, 18, 2), (786, 53, 796, 99, 0, 16.8, 2), (808, 45, 813, 92, 0, 15.6, 2),
             (828, 42, 830, 91, 0, 14, 2), (843, 45, 844, 88.4, 0, 12, 2), (856, 58, 857, 84.8, 0, 9.5, 2), (864, 74, 864, 84, 0, 5, 2)])
skull = Pair([(828, 42, 829, 76, 0, 12, 2.2), (836, 40.5, 836, 76, 0, 14, 2.4), (844, 40, 844, 73, 0, 14.6, 2.5), (850, 40, 850, 66, 0, 14.4, 2.6), (856, 41, 856, 66, 0, 13.4, 2.6), (862, 45, 862, 69.5, 0, 12.2, 2.6),
              (868, 52.5, 868, 72.5, 0, 11.6, 2.7), (874, 59.5, 874, 74.5, 0, 11.4, 2.7), (879, 63, 879, 76, 0, 10.6, 2.6), (883, 66.5, 883, 76.3, 0, 8.6, 2.4), (885.6, 71, 885.6, 75, 0, 5, 2.1)])
crest = Pair([(872, 58, 836, 46, 0, 11, 2), (869.2, 51, 841, 41, 0, 9, 2), (867.6, 43, 846, 36.7, 0, 7.6, 2), (866, 37, 850.5, 33.2, 0, 6.6, 2), (863, 32, 855, 30.8, 0, 4.8, 2), (860.6, 30, 858.6, 30, 0, 2, 2)])
jaw = Pair([(830, 62, 830, 78, 0, 12.4, 2.4), (838, 62, 838, 80, 0, 13.8, 2.6), (846, 64, 846, 82.5, 0, 13.4, 2.6), (853, 67.2, 853, 84, 0, 12.2, 2.6), (860, 70.4, 860, 85, 0, 11, 2.6), (867, 73.8, 867, 86.4, 0, 10.2, 2.6),
            (873, 76.3, 873, 87.8, 0, 9.8, 2.5), (878, 78, 878, 87.4, 0, 8.6, 2.4), (881.8, 80.6, 881, 84, 0, 5.4, 2.1)])
tongue = Pair([(840, 60, 840, 72, 0, 9, 2), (856, 64, 856, 72, 0, 8, 2), (868, 71, 868, 77, 0, 6.5, 2), (876, 74.5, 876, 80, 0, 4, 2)])
SK_LIP = ((848, 65.2), (853, 64.4), (858, 67.2), (865, 71), (872, 73.8), (880, 76), (890, 76.4))     # upper edge of the mouth
JW_LIP = ((848, 65.6), (853, 67), (860, 70.2), (867, 73.6), (873, 76.1), (878, 77.8), (890, 80.4))          # lower edge

# legs: (front outline, back outline, y, half width). near = right side of the animal (-Y)
hindN = Pair([(384, 268, 325, 280, -36, 20, 2), (392, 310, 304, 310, -42, 27, 2.05), (396, 345, 300, 342, -45, 30, 2.05), (399, 380, 314, 380, -45, 29, 2.05), (404, 414, 338, 416, -44, 26, 2.05), (405, 440, 353, 440, -43, 23, 2.05),
              (402, 460, 354, 462, -42, 20.5, 2.05), (400, 482, 361, 482, -42, 18.5, 2.05), (402, 502, 365.5, 502, -42, 18.5, 2.05), (407, 522, 366, 522, -42, 20.5, 2.1), (412, 537, 366, 537, -42, 22.5, 2.2), (411, 548, 368, 548, -42, 22, 2.2)])
hindF = Pair([(384, 268, 325, 280, 36, 20, 2), (390, 310, 302, 310, 42, 27, 2.05), (388, 350, 296, 346, 45, 30, 2.05), (380, 392, 298, 382, 45, 29, 2.05), (364, 422, 297, 412, 44, 26, 2.05), (340, 444, 283, 434, 43, 23, 2.05),
              (317, 463, 269, 457, 42, 20.5, 2.05), (298, 482, 253, 473, 42, 18.5, 2.05), (283, 498, 240, 487, 42, 19, 2.05), (277, 513, 241, 502, 42, 21, 2.1), (275, 524, 252, 515, 42, 20, 2.1), (274, 530, 262, 526, 42, 14, 2.1)])
foreN = Pair([(585, 245, 520, 238, -38, 18, 2), (600, 285, 512, 280, -44, 25, 2.05), (599, 325, 516, 318, -47, 27, 2.05), (590, 358, 520, 354, -48, 25, 2.05), (581, 385, 520, 389, -48, 22.5, 2.05), (572, 408, 521, 422, -48, 21, 2.05),
              (577, 412, 530, 440, -48, 20.5, 2.05), (592, 421, 556, 455, -48, 19.5, 2.05), (609, 437, 582, 463.5, -48, 17.5, 2.05), (625, 449, 599, 471, -48, 16.5, 2.05), (633, 464, 601, 480, -48, 17, 2.05), (633, 483, 601, 490, -48, 18, 2.1), (632, 502, 608, 503, -48, 17.5, 2.1), (630, 509, 614, 508.5, -48, 13, 2.1)])
foreF = Pair([(585, 245, 520, 238, 38, 18, 2), (596, 285, 506, 280, 44, 25, 2.05), (590, 330, 501, 322, 47, 27, 2.05), (572, 372, 498, 368, 48, 25, 2.05), (555, 410, 496, 408, 48, 22.5, 2.05), (546, 440, 498, 440, 48, 20.5, 2.05),
              (542, 470, 503, 470, 48, 18.5, 2.05), (541, 497, 508, 497, 48, 17.5, 2.05), (544, 520, 508, 520, 48, 19, 2.1), (549, 537, 508, 537, 48, 21, 2.2), (548, 548, 510, 548, 48, 20.5, 2.2)])
LIMBS, HEAD = (hindN, hindF, foreN, foreF), (skull, crest, jaw, tongue)
limb_objs = [L.solid() for L in LIMBS]; parts = limb_objs + [body.solid(8, 56)] + [L.solid(8, 32) for L in HEAD]
extra = []      # limb muscles and toes, also counted as limb when painting
def ball(p, sc, mat=H, rot=0, sub=3, name="Ball", turn=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=p); o = bpy.context.object; o.name = name
    o.scale = Vector(sc) * K; o.rotation_euler = (0, math.radians(rot), math.radians(turn)); o.data.materials.append(mat); o.data.shade_smooth(); return o
def mus(px, py, y, sc, rot=0, limb=False):
    o = ball(W(px, py, y), sc, rot=rot); parts.append(o); limb and extra.append(o)
def foot(px, py, y, d, ln, r, splay, nail, first=0):
    """Stubby toes and blunt nails fanned around direction d."""
    c = W(px, py, y); d = Vector((d[0], 0, d[1])).normalized()
    for a in splay:
        v = d * math.cos(math.radians(a)) + Vector((0, math.sin(math.radians(a)), 0)); sidey = math.sin(math.radians(a)) * 9 * K
        for q, k in ((.45, 1.12), (.75, 1.05), (1, .88)):
            o = ball(c + v * ln * q * K + Vector((0, sidey, 0)), (r * k,) * 3); parts.append(o); extra.append(o)
        e = c + v * (ln + r * .28) * K + Vector((0, sidey, 0)); down = Vector((0, 0, -1)) if abs(d.z) < .3 else d
        cone(e + Vector((0, 0, r * .12 * K)), e + (v * nail + down * nail * .38) * K, r * .72 * K, flat["Claw"], 14, (v * .02 + Vector((0, 0, .035))), "ToeNail", .8)
for sd in (-1, 1):
    n = sd < 0
    mus(440, 325, sd * 41, (74, 42, 78)); mus(498, 285, sd * 44, (48, 32, 58))                                              # rib cage
    mus(546, 278, sd * 40, (36, 25, 54), 14, True); mus(562, 320, sd * 50, (34, 25, 32), 0, True)                             # shoulder blade, deltoid
    mus(350, 316, sd * 43, (34, 23, 38), 0, True); mus(340, 350, sd * 51, (36, 24, 46), -12 if n else 6, True)               # hip, thigh
    mus(272, 338, sd * 22, (62, 22, 24), -20)                                                                                  # tail root
    mus(618, 252, sd * 22, (34, 17, 26), -30); mus(575, 285, sd * 30, (30, 22, 40), 0)                                        # neck root
    mus(839, 70, sd * 10.6, (8.5, 4.6, 6.6)); mus(850, 43.4, sd * 9.9, (10.5, 4.0, 3.2), 6); mus(851, 55, sd * 11.6, (8, 3, 3.2), -4)   # cheek, brow, lower lid
mus(378, 452, -45, (17, 19, 24), 0, True); mus(300, 455, 45, (24, 19, 17), -42, True)                                         # calves
mus(538, 428, -48, (17, 20, 15), 30, True); mus(520, 440, 48, (18, 20, 22), 0, True)                                          # elbows
foot(391, 538, -42, (1, 0), 23, 9.5, (-34, -2, 30), 9); foot(530, 538.5, 48, (1, 0), 18, 8.5, (-34, 0, 34), 6)
foot(258, 508, 42, (.72, -.70), 19, 8.2, (-34, 0, 34), 8); foot(620, 494, -48, (.2, -1), 14, 7.6, (-34, 0, 34), 5.5)

# loft samples used later to know where on the body / limb a vertex sits
def cloud(L, per, seg):
    P = []; info = []; s = 0; last = None
    for i in range((L.n - 1) * per + 1):
        ring = L.ring(i / per, seg); c = sum((p for p, _ in ring), Vector()) / seg; s += (c - last).length if last else 0; last = c
        for p, h in ring: P.append(p); info.append((s, h))
    t = KDTree(len(P))
    for i, p in enumerate(P): t.insert(p, i)
    t.balance(); return t, np.array(info)
BT, BI = cloud(body, 14, 72)
bpy.context.view_layer.update(); lp = [o.matrix_world @ v.co for o in limb_objs + extra for v in o.data.vertices]
LT = KDTree(len(lp)); [LT.insert(p, i) for i, p in enumerate(lp)]; LT.balance()

bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); sk = bpy.context.object; sk.name = "Brachiosaurus_Body"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def mod(kind, **k):
    m = sk.modifiers.new("m", kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.ops.object.modifier_apply(modifier=m.name)
mod("REMESH", mode="VOXEL", voxel_size=.024); tick("remeshed %d faces" % len(sk.data.polygons))
# keep the largest shell only, then smooth: a lot on the body, lightly on the head and feet
bm = bmesh.new(); bm.from_mesh(sk.data); seen = set(); shells = []
for v in bm.verts:
    if v in seen: continue
    st = [v]; seen.add(v); sh = []
    while st:
        q = st.pop(); sh.append(q)
        for e in q.link_edges:
            o = e.other_vert(q)
            if o not in seen: seen.add(o); st.append(o)
    shells.append(sh)
shells.sort(key=len); print("shells", [len(s) for s in shells]); bmesh.ops.delete(bm, geom=[v for s in shells[:-1] for v in s], context="VERTS"); bm.to_mesh(sk.data); bm.free()
g = sk.vertex_groups.new(name="soft"); HX = W(834, 0).x
g.add([v.index for v in sk.data.vertices if v.co.x < HX and v.co.z > .5], 1, "REPLACE")
mod("SMOOTH", factor=.5, iterations=26, vertex_group="soft"); mod("SMOOTH", factor=.5, iterations=5); sk.vertex_groups.clear()

# ---------------------------------------------------------------- folds: carved a little and inked (side: 0 both, -1 near, 1 far)
def smooth_line(P, n=36):
    P = np.array(P, float); m = len(P); out = []
    for q in np.linspace(0, m - 1, n):
        i = min(int(q), m - 2); f = q - i; p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, m - 1)]
        out.append(.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
    return np.array(out)
FOLDS = [  # side, pen width px, carve depth px, points
    (0, 1.5, 2.2, ((362, 261), (377, 262), (386, 272), (383, 292), (388, 318), (399, 348), (410, 376))), (0, 1.0, 1.0, ((390, 304), (399, 330), (412, 352), (432, 366), (456, 368), (482, 360), (502, 343), (513, 322))),
    (0, 1.2, 1.4, ((398, 338), (412, 362), (434, 376), (460, 377), (488, 369), (508, 352), (518, 332))), (0, .9, .9, ((413, 376), (436, 386), (464, 386), (494, 377), (516, 358))), (0, .8, .6, ((425, 392), (450, 395), (480, 391), (505, 380))),
    (0, 1.0, 1.2, ((301, 312), (312, 294), (332, 286), (356, 292), (375, 308))), (0, .8, .6, ((322, 280), (345, 278), (364, 287), (380, 303))), (0, .8, .7, ((262, 312), (274, 330), (293, 352), (314, 380))), (0, 1.1, 1.3, ((238, 340), (262, 345), (287, 360), (312, 384))),
    (-1, 1.1, 1.3, ((316, 362), (332, 385), (352, 405), (374, 412), (398, 402))), (-1, 1.0, 1.1, ((342, 415), (362, 422), (384, 420), (403, 413))), (-1, .9, .8, ((349, 426), (364, 432), (382, 431), (400, 426))), (-1, .8, .6, ((378, 404), (388, 397), (399, 393))),
    (-1, .9, .8, ((379, 466), (382, 480), (378, 494))), (-1, .8, .6, ((383, 507), (392, 500), (402, 497))), (-1, .8, .6, ((385, 515), (395, 509), (405, 507))), (-1, .7, .5, ((368, 512), (378, 516), (388, 516))),
    (0, 1.1, 1.3, ((522, 335), (532, 322), (552, 311), (576, 308), (594, 311))), (0, 1.1, 1.3, ((523, 346), (538, 335), (560, 332), (584, 334), (596, 339))), (0, .8, .6, ((522, 326), (529, 312), (543, 299), (558, 292))), (0, 1.2, 1.5, ((512, 272), (519, 292), (520, 316), (517, 342))), (0, .8, .6, ((527, 284), (531, 298), (526, 312))),
    (0, 1.2, 1.5, ((560, 222), (572, 240), (588, 260), (602, 282), (606, 305))), (0, .8, .6, ((524, 240), (534, 232), (548, 230))),
    (-1, 1.2, 1.4, ((526, 434), (538, 419), (555, 407), (571, 402))), (-1, .9, .8, ((534, 439), (543, 426), (556, 415), (572, 410))), (-1, .8, .6, ((522, 414), (532, 411), (545, 412))), (-1, .8, .6, ((542, 446), (548, 434), (560, 424))), (-1, .8, .5, ((565, 435), (582, 442), (598, 452))),
    (-1, .9, .8, ((602, 470), (612, 463), (626, 460))), (-1, .8, .6, ((601, 478), (613, 471), (629, 468))), (-1, .8, .6, ((612, 441), (613, 452), (608, 462))), (-1, .7, .5, ((619, 447), (619, 457), (615, 464))),
    (1, 1.1, 1.2, ((297, 408), (318, 418), (342, 420), (368, 412))), (1, .9, .8, ((286, 432), (302, 440), (322, 442), (340, 438))), (1, .8, .6, ((276, 455), (290, 464), (306, 468))), (1, .8, .6, ((244, 486), (258, 492), (274, 498))), (1, .8, .6, ((242, 494), (256, 500), (272, 505))),
    (1, .9, .8, ((497, 430), (512, 436), (530, 434), (546, 428))), (1, .9, .8, ((499, 442), (514, 447), (532, 445))), (1, .8, .6, ((508, 500), (522, 504), (540, 501))), (1, .8, .6, ((508, 510), (524, 514), (542, 510))),
    (0, .5, .8, ((834.5, 58), (834.5, 50), (837.5, 45.5), (840.5, 44.6))), (0, .45, .7, ((833, 66), (838, 64.6), (844, 66.4), (850, 68.6), (855, 69.4))), (0, .45, .8, ((856.5, 42), (859.5, 49), (864, 54.5), (867.5, 57))),
    (0, .4, .3, ((842.5, 52), (845.5, 56.4), (850.5, 58.6), (855.5, 57), (858, 53))), (0, .45, .6, ((829.5, 74), (834, 78), (842, 80), (850, 80.6)))]
FL = [(sd, w, dp, smooth_line(P)) for sd, w, dp, P in FOLDS]
EYE, NOS = (850.5, 48.2), (864.6, 49.6)
me = sk.data; N = len(me.vertices); co = np.empty(N * 3); no = np.empty(N * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co = co.reshape(-1, 3); no = no.reshape(-1, 3)
def to_px(c): return c[..., 0] / K + PX0, PY0 - c[..., 2] / K, c[..., 1] / K
qx, qy, yy = to_px(co); push = np.zeros(N)
for sd, w, dp, P in FL:
    r = max(2.0, 2.6 * w) if P[0][0] < 800 else 1.1; m = np.where((qx > P[:, 0].min() - 9) & (qx < P[:, 0].max() + 9) & (qy > P[:, 1].min() - 9) & (qy < P[:, 1].max() + 9) & (np.abs(yy) > (14 if P[0][0] < 800 else 3)) & ((yy * sd > 0) if sd else True))[0]
    if len(m):
        d2 = ((qx[m, None] - P[None, :, 0]) ** 2 + (qy[m, None] - P[None, :, 1]) ** 2); j = d2.argmin(1); tp = np.sin(np.pi * (j + .5) / len(P)) ** .5; push[m] -= dp * tp * np.exp(-d2.min(1) / (r * r))
hd = np.abs(yy) > 4
push -= hd * 2.0 * np.exp(-((qx - EYE[0]) ** 2 + (qy - EYE[1]) ** 2) / 3.4 ** 2); push -= hd * .9 * np.exp(-((qx - NOS[0]) ** 2 / 1.4 ** 2 + (qy - NOS[1]) ** 2 / 3.0 ** 2)) * (np.abs(yy) > 3)
co += no * push[:, None] * K; co[:, 2] = np.maximum(co[:, 2], 0); me.vertices.foreach_set("co", co.ravel()); me.update(); tick("folds carved")

# ---------------------------------------------------------------- game-weight topology
def thin(test, budget):
    P = sk.data.polygons; sel = [bool(test(p.center)) for p in P]; tri = sum(len(p.vertices) - 2 for p, q in zip(P, sel) if q); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT"); P = sk.data.polygons; P.foreach_set("select", sel)
    bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
thin(lambda c: c.x < HX, 32000); thin(lambda c: c.x >= HX, 11000); mod("SMOOTH", factor=.3, iterations=1)
sk.data.materials.clear(); sk.data.materials.append(H); sk.data.shade_smooth(); tick("body %d tris" % sum(len(p.vertices) - 2 for p in sk.data.polygons))
for sd in (-1, 1):
    ex = W(*EYE); ok, p, nor, _ = sk.ray_cast(Vector((ex.x, sd * 3, ex.z)), Vector((0, -sd, 0))); look = Vector((.3, sd, .05)).normalized(); c = p - Vector((0, sd * 1.35 * K, 0)); r = 2.5
    ball(c - look * .35 * K, (r * 1.13,) * 3, flat["Black"], sub=4, name="EyeRim"); ball(c + look * .25 * K, (r,) * 3, flat["Eye"], sub=4, name="Eyeball")
    ball(c + look * (r + .12) * K, (1.15, .6, 1.35), flat["Black"], sub=4, name="Pupil", turn=-sd * math.degrees(math.atan(.3)))

# ---------------------------------------------------------------- per-vertex guides: distance along the spine, height on the section, limb or body
me = sk.data; ds, dh, dl = [], [], []
for v in me.vertices:
    near = BT.find_n(v.co, 10); w = np.array([1 / (d + .02) ** 2 for _, _, d in near]); i = [q for _, q, _ in near]; r = (BI[i] * w[:, None]).sum(0) / w.sum(); ds.append(r[0]); dh.append(r[1]); dl.append(near[0][2] - LT.find(v.co)[2])
A = np.array([ds, dh, np.clip(dl, -.5, .5)]); E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
for _ in range(6):
    acc = np.zeros_like(A); cnt = np.zeros(A.shape[1]); np.add.at(cnt, E.ravel(), 1)
    for k in range(3): np.add.at(acc[k], E[:, 0], A[k][E[:, 1]]); np.add.at(acc[k], E[:, 1], A[k][E[:, 0]])
    A = .5 * A + .5 * acc / np.maximum(cnt, 1)
for nm, a in zip(("spine", "height", "limb"), A): me.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", a.astype(np.float32))
S_NECK = float(BI[[i for i in range(len(BI)) if True][20 * 14 * 72], 0]); S_HIP = float(BI[11 * 14 * 72, 0]); print("spine length %.2f neck starts %.2f" % (BI[-1, 0], S_NECK))
bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.object.mode_set(mode="OBJECT")
is_head = np.array([p.center.x > W(826, 0).x for p in sk.data.polygons]); corner = np.repeat(is_head, [len(p.vertices) for p in sk.data.polygons])
for part in (is_head, ~is_head):
    sk.data.polygons.foreach_set("select", part); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0015); bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
uv = sk.data.uv_layers.active.uv; q = np.empty(len(uv) * 2, np.float32); uv.foreach_get("vector", q); q = q.reshape(-1, 2); q[corner] *= 3.2; uv.foreach_set("vector", q.ravel())
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=.0015); bpy.ops.object.mode_set(mode="OBJECT"); tick("uv unwrapped")

# ---------------------------------------------------------------- texture painting
def guides(g):
    def at(n): q = g.n.new("ShaderNodeAttribute"); q.attribute_name = n; return q.outputs["Fac"]
    def ss(v, a, b): q = g.n.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"; g.put(q.inputs[0], v); q.inputs[1].default_value = a; q.inputs[2].default_value = b; return q.outputs[0]
    x, y, z = g.sep(g.pos); return dict(s=at("spine"), h=at("height"), limb=at("limb"), x=x, y=y, z=z, ss=ss)
def emit(g, sock, bump=False):
    if bump: b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .045; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    else: e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
def m_pos():
    g = G("Bake_position"); return emit(g, g.pos)
def m_colour():
    g = G("Bake_colour"); p = guides(g); jit = g.op("MULTIPLY", g.op("SUBTRACT", g.noise(1.1, None, 3), .5), 1.0); body_ = g.op("LESS_THAN", g.op("ADD", p["limb"], g.op("MULTIPLY", jit, .12)), .0); neck = p["ss"](p["s"], S_NECK - .6, S_NECK + 1)
    c = g.mix(g.op("GREATER_THAN", g.noise(1.5, None, 3), .53), lin("#a9ab66"), lin("#989c5a"))
    up = g.op("ADD", g.op("MULTIPLY", p["h"], body_), g.op("MULTIPLY", g.op("MULTIPLY", g.nz, .7), g.op("SUBTRACT", 1, body_)))
    c = g.mix(g.op("GREATER_THAN", g.op("ADD", up, g.op("MULTIPLY", jit, 1.5)), .62), c, lin("#7c8750"))
    # blue-green mottling: heavy along the back, thinning out down the flanks and legs
    blot = g.op("ADD", g.noise(1.25, g.scl(g.pos, (1, .8, .75)), 2), g.op("MULTIPLY", up, .085)); low = g.op("MULTIPLY", g.op("SUBTRACT", 1, p["ss"](p["z"], .8, 3.2)), .05)
    blot = g.op("SUBTRACT", blot, low); c = g.mix(g.op("GREATER_THAN", blot, .575), c, lin("#66774f")); c = g.mix(g.op("GREATER_THAN", blot, .622), c, lin("#50634c"))
    # tan throat, belly and tail underside
    edge = g.op("ADD", -.42, g.op("MULTIPLY", neck, .12)); under = g.op("MULTIPLY", g.op("LESS_THAN", g.op("ADD", p["h"], g.op("MULTIPLY", jit, .55)), edge), g.op("MULTIPLY", body_, g.op("LESS_THAN", p["x"], W(829.5, 0).x))); c = g.mix(under, c, lin("#d8b98a"))
    c = g.mix(g.op("MULTIPLY", under, g.op("GREATER_THAN", g.noise(2.0, None, 3), .56)), c, lin("#c7a477"))
    c = g.mix(g.op("MULTIPLY", g.op("GREATER_THAN", g.noise(4.6), .645), .45), c, lin("#cfce8f")); return emit(g, c)
def cellnode(g, p):
    big = g.cells(5.2, g.scl(g.pos, (1, 1, 1.2)), .14); sm = g.op("MULTIPLY", g.cells(11, None, .08), 1.6); fine = g.op("GREATER_THAN", p["x"], HX - .3); return g.op("ADD", g.op("MULTIPLY", big, g.op("SUBTRACT", 1, fine)), g.op("MULTIPLY", sm, fine))
def m_ink():
    g = G("Bake_ink"); p = guides(g); cell = cellnode(g, p); a = g.op("MULTIPLY", g.op("MULTIPLY", g.op("LESS_THAN", cell, .03), g.op("GREATER_THAN", g.noise(1.0), .47)), .6)
    # hide folds ringing the neck and tail, at right angles to the spine
    neck = g.op("MULTIPLY", p["ss"](p["s"], S_NECK - .9, S_NECK + .3), g.op("SUBTRACT", 1, g.op("GREATER_THAN", p["x"], W(831, 0).x))); tail = g.op("MULTIPLY", g.op("SUBTRACT", 1, p["ss"](p["s"], S_HIP - 2.5, S_HIP - .5)), .75)
    ph = g.op("ADD", g.op("MULTIPLY", p["s"], 4.6), g.op("MULTIPLY", g.noise(1.0, g.scl(g.pos, (.7, .4, .7)), 2), 3.2)); d = g.op("DIVIDE", g.op("PINGPONG", g.op("ADD", ph, 40), .5), 4.6)
    br = g.op("ADD", g.noise(1.6, None, 1), g.op("MULTIPLY", g.op("ABSOLUTE", g.op("SUBTRACT", p["h"], .1)), -.12)); wd = g.op("MULTIPLY", g.op("MULTIPLY", g.op("MAXIMUM", neck, tail), p["ss"](br, .4, .56)), .017)
    r = g.op("MULTIPLY", g.op("LESS_THAN", d, wd), g.op("LESS_THAN", p["limb"], 0)); return emit(g, g.op("MAXIMUM", a, r))
def m_norm(ink):
    g = G("Bake_normal"); p = guides(g); t = g.n.new("ShaderNodeTexImage"); t.image = ink; s = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", cellnode(g, p), 4), 1), .5); return emit(g, g.op("SUBTRACT", s, g.op("MULTIPLY", t.outputs[0], .5)), True)

S.render.engine = "CYCLES"; S.cycles.samples = 1; S.cycles.device = "CPU"; S.render.bake.margin = 12; S.view_settings.view_transform = "Standard"; os.makedirs(OUT, exist_ok=True)
def bake(nm, m, ty="EMIT", flt=False):
    im = bpy.data.images.new("brachio_" + nm, SIZE, SIZE, float_buffer=flt); im.colorspace_settings.name = "sRGB" if nm == "colour" else "Non-Color"
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t; sk.data.materials[0] = m; bpy.ops.object.bake(type=ty); tick("baked " + nm); return im
def px_of(im): a = np.empty(SIZE * SIZE * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(-1, 4)
def store(im, a=None):
    if a is not None: im.pixels.foreach_set(a.ravel()); im.update()
    im.filepath_raw = os.path.join(OUT, im.name + ".png"); im.file_format = "PNG"; im.save()
pos = bake("position", m_pos(), flt=True); PX = px_of(pos); X, Y, SY = to_px(PX[:, :3]); used = PX[:, 3] > .5; aY = np.abs(SY); bpy.data.images.remove(pos)
col = bake("colour", m_colour()); C = px_of(col); ink = bake("ink", m_ink()); I = px_of(ink)
# hand-placed ink folds with a tapered pen
for sd, w, dp, P in FL:
    hd = P[0][0] > 800; P = np.array(smooth_line(P, 90)); m = np.where(used & (X > P[:, 0].min() - 3) & (X < P[:, 0].max() + 3) & (Y > P[:, 1].min() - 3) & (Y < P[:, 1].max() + 3) & (aY > (3 if hd else 14)) & ((SY * sd > 0) if sd else True))[0]
    for q in np.array_split(m, max(1, len(m) // 200000)):
        d2 = (X[q, None] - P[None, :, 0]) ** 2 + (Y[q, None] - P[None, :, 1]) ** 2; j = d2.argmin(1); on = np.sqrt(d2.min(1)) < w * .62 * np.sin(np.pi * (j + .5) / len(P)) ** .7; I[q[on], :3] = 1.0
srgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
hx = np.where(used & (X > 822))[0]; x, y, ay = X[hx], Y[hx], aY[hx]
wob = .5 * np.sin(x * 1.7 + ay * .9) + .35 * np.sin(y * 2.3 + x * .8)
def dab(on, c, k=1.0): i = hx[on]; C[i, :3] = C[i, :3] * (1 - k) + srgb(c) * k
und = np.interp(x, (822, 830, 838, 848, 860, 874, 884), (74, 76, 80, 81.4, 82, 84.6, 85)); dab((x > 829) & (y + wob * .7 > und), "#d8b98a")
dab((y < 41.5 + wob * 1.3) & (x > 845) & (x < 869), "#c2a872"); dab((y < 34.5 + wob) & (x > 845), "#d3bb86")                          # tan crest
er = np.hypot((x - EYE[0]) * .92, y - EYE[1]) + wob * .3; dab((er < 6) & (ay > 5), "#7c8750"); dab((er < 4.1) & (ay > 5), "#465a4b")
u, l = np.interp(x, *zip(*SK_LIP)), np.interp(x, *zip(*JW_LIP)); mouth = (x > 849) & (y > u - .35) & (y < l + .25); dab(mouth, "#4a1a22"); dab((x > 853) & (y >= l + .25) & (y < l + .75), "#b98a6c")
edge = (x > 847.5) & (np.abs(y - u + .3) < .33); I[hx[edge], :3] = 1; I[hx[mouth], :3] = np.maximum(I[hx[mouth], :3], .0)
no_ = (((x - NOS[0]) + (y - NOS[1]) * -.28) / .85) ** 2 + ((y - NOS[1]) / 2.5) ** 2 < 1; dab(no_ & (ay > 2.5), "#1f2018")
store(col, C); store(ink, I); tick("painted details"); nrm = bake("normal", m_norm(ink), "NORMAL"); store(nrm)
sk.data.materials[0] = H; bpy.ops.object.select_all(action="DESELECT")
sc = bpy.data.collections.new("Small"); S.collection.children.link(sc)
for o in [o for o in S.collection.objects if o is not sk]: S.collection.objects.unlink(o); sc.objects.link(o)
v = np.array([v.co for v in sk.data.vertices]); print("DIMENSIONS L %.2f W %.2f H %.2f" % tuple(v.max(0) - v.min(0)), "MIN", v.min(0))
bpy.ops.wm.save_as_mainfile(filepath=BLEND); tick("DONE")
