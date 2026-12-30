"""Triceratops horridus, 3.4 m tall and about 9 m long, on the same metre scale as the 12 m T-Rex.

Builds mesh, UVs and painted colour / ink / normal textures.

    blender -b --factory-startup --python build_trike.py -- <texture_dir> <out.blend> <texture_size>

The shape follows a side-on reference picture, mirrored so it faces +X. Coordinates below are
picture pixels (px right, py down) and Y is pixels sideways; K turns them into metres.
"""
import os, time
_dir = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_dir, "dino_common.py"), encoding="utf-8-sig").read())
import bmesh
from mathutils.kdtree import KDTree
T0 = time.time(); SIZE = SCALE
def tick(m): print("STEP %5.1fs %s" % (time.time() - T0, m), flush=True)
K, PX0, PY0 = 3.4 / 832, 1010, 1250
def W(px, py, y=0): return Vector(((px - PX0) * K, y * K, (PY0 - py) * K))
flat = {k: glow("M_" + k, "#808080") for k in ("Hide", "Claw", "Eye", "Black", "Stud", "Pale")}
H = flat["Hide"]

class Pair:
    """Loft through cross-sections given as two outline points: (ax, ay, bx, by, y, half width, squareness)."""
    def __init__(s, rows): s.a = np.array([(*r, 2.1)[:7] for r in rows], float); s.n = len(rows)
    def row(s, t):
        t = min(max(t, 0), s.n - 1); i = min(int(t), s.n - 2); f = t - i; a = s.a
        p0, p1, p2, p3 = a[max(i - 1, 0)], a[i], a[i + 1], a[min(i + 2, s.n - 1)]
        r = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
        r[5] = max(r[5], .8); return r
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

# ---------------------------------------------------------------- anatomy (top outline, bottom outline, y, half width)
body = Pair([(147, 791, 149, 796, 0, 1.5), (172, 808, 164, 816, 0, 5), (205, 828, 192, 846, 0, 11), (255, 846, 245, 877, 0, 19), (310, 856, 305, 901, 0, 27), (370, 856, 370, 917, 0, 36), (435, 843, 445, 923, 0, 47),
             (500, 818, 520, 921, 0, 60), (560, 787, 590, 908, 0, 74), (620, 741, 655, 885, 0, 92), (680, 689, 720, 856, 0, 112), (740, 631, 775, 864, 0, 134), (800, 570, 825, 881, 0, 156), (860, 525, 885, 915, 0, 176),
             (930, 494, 950, 950, 0, 194), (1010, 469, 1020, 978, 0, 210), (1100, 443, 1100, 997, 0, 226), (1190, 425, 1190, 1010, 0, 238), (1280, 421, 1280, 1016, 0, 240), (1370, 432, 1370, 1018, 0, 232), (1450, 452, 1455, 1010, 0, 216),
             (1525, 478, 1535, 982, 0, 194), (1590, 521, 1605, 947, 0, 168), (1645, 548, 1665, 923, 0, 146), (1695, 558, 1725, 920, 0, 128), (1745, 580, 1790, 940, 0, 114), (1800, 625, 1850, 965, 0, 98), (1850, 690, 1900, 975, 0, 80), (1885, 760, 1925, 970, 0, 58)])
skull = Pair([(1880, 648, 1820, 770, 0, 66), (1930, 650, 1845, 840, 0, 86), (1985, 655, 1880, 868, 0, 97), (2030, 690, 1930, 866, 0, 97), (2046, 760, 1965, 868, 0, 90), (2057, 802, 1990, 880, 0, 80), (2082, 836, 2000, 905, 0, 71), (2108, 856, 2002, 935, 0, 64),
              (2134, 876, 2006, 965, 0, 57), (2152, 920, 2018, 995, 0, 49), (2160, 958, 2036, 1022, 0, 41), (2161, 990, 2048, 1040, 0, 34), (2149, 1026, 2050, 1052, 0, 27), (2125, 1055, 2042, 1058, 0, 20), (2095, 1076, 2030, 1066, 0, 14.5), (2058, 1091, 2020, 1074, 0, 9), (2010, 1085, 2009, 1081, 0, 3)])
jaw = Pair([(1880, 875, 1846, 938, 0, 66), (1925, 878, 1885, 975, 0, 69), (1975, 905, 1920, 1005, 0, 63), (2000, 950, 1952, 1028, 0, 50), (2022, 995, 1978, 1051, 0, 38), (2040, 1022, 2005, 1062, 0, 28), (2046, 1040, 2030, 1065, 0, 16), (2046, 1052, 2040, 1062, 0, 6)])
nose = Pair([(2122, 864, 2132, 940, 0, 34), (2146, 873, 2150, 925, 0, 26), (2174, 881, 2172, 912, 0, 15), (2195, 887, 2192, 901, 0, 7), (2206, 891, 2205, 894, 0, 2)])
brow = [Pair([(1975, 660, 2005, 754, sd * 58, 38), (2020, 650, 2040, 754, sd * 64, 36), (2065, 644, 2060, 736, sd * 71, 33), (2105, 646, 2090, 722, sd * 79, 30), (2150, 658, 2130, 720, sd * 87, 27.5), (2200, 678, 2190, 731, sd * 95, 24.5), (2250, 700, 2240, 745, sd * 102, 21.5),
             (2300, 722, 2290, 759, sd * 107, 18), (2350, 735, 2345, 769, sd * 109, 15.5), (2400, 739, 2405, 768, sd * 108, 13), (2440, 735, 2448, 756, sd * 104, 9.5), (2466, 723, 2471, 735, sd * 100, 5.5), (2482, 707, 2483, 711, sd * 96, 1.6)]) for sd in (-1, 1)]
# frill: a curved shield between its root on the skull and its rim
RIM = [(1904, 422, 0), (1877, 419, 48), (1828, 417, 102), (1785, 430, 148), (1745, 452, 183), (1715, 480, 206), (1695, 520, 221), (1687, 580, 228), (1690, 640, 224), (1703, 690, 213), (1730, 740, 197), (1775, 776, 174), (1822, 786, 150), (1848, 812, 131), (1857, 858, 116)]
ROOT = [(1957, 654, 0), (1952, 657, 25), (1947, 662, 45), (1942, 670, 60), (1937, 682, 72), (1931, 697, 82), (1926, 712, 90), (1921, 727, 95), (1916, 742, 98), (1912, 757, 98), (1910, 777, 97), (1908, 797, 96), (1906, 817, 95), (1904, 837, 94), (1900, 862, 92)]
def curve(P, q):
    P = np.array(P, float); i = min(int(q), len(P) - 2); f = q - i; p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
    if i == 0: p0 = P[1] * (1, 1, -1)       # the two halves meet smoothly
    return .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
def frill():
    NS, NR = 90, 26; n = len(RIM) - 1; P = np.empty((2 * NS + 1, NR + 1, 3)); th = np.empty((2 * NS + 1, NR + 1))
    for a in range(-NS, NS + 1):
        s = abs(a) / NS; I, R = curve(ROOT, s * n), curve(RIM, s * n); scallop = 1 + (.022 * abs(math.sin(s * 10 * math.pi)) - .011) * min(1, s * 8); R = I + (R - I) * scallop
        M = (I + R) / 2 + np.array((-42 * (1 - s) ** 1.6, 6 * (1 - s), -10 * math.sin(math.pi * s)))
        for r in range(NR + 1): q = r / NR; m = 2 * M - (I + R) / 2; p = (1 - q) ** 2 * I + 2 * q * (1 - q) * m + q * q * R; P[a + NS, r] = p * (1, 1, -1 if a < 0 else 1); th[a + NS, r] = (15 - 8 * q + 4 * max(0, q - .85) / .15) * (1 if r < NR else .35)
    X = np.stack([(P[..., 0] - PX0) * K, P[..., 2] * K, (PY0 - P[..., 1]) * K], -1); nr = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); nr /= np.linalg.norm(nr, axis=2, keepdims=True)
    A, C = 2 * NS + 1, NR + 1; v = np.concatenate([(X + nr * th[..., None] * K).reshape(-1, 3), (X - nr * th[..., None] * K).reshape(-1, 3)]); g = lambda i, j, k: k * A * C + i * C + j; f = []
    for i in range(A - 1):
        for j in range(C - 1): f += [(g(i, j, 0), g(i + 1, j, 0), g(i + 1, j + 1, 0), g(i, j + 1, 0)), (g(i, j, 1), g(i, j + 1, 1), g(i + 1, j + 1, 1), g(i + 1, j, 1))]
        for j in (0, C - 1): f.append((g(i, j, 0), g(i, j, 1), g(i + 1, j, 1), g(i + 1, j, 0)))
    for j in range(C - 1):
        for i in (0, A - 1): f.append((g(i, j, 0), g(i, j + 1, 0), g(i, j + 1, 1), g(i, j, 1)))
    o = mesh("frill", v, f, H, True); recalc(o); return o
# legs: (front outline, back outline, y, half width), mirrored for the other side
def legs(sd):
    hind = Pair([(1115, 560, 890, 590, sd * 118, 62), (1156, 660, 872, 660, sd * 138, 88), (1172, 760, 885, 755, sd * 148, 98), (1172, 850, 915, 838, sd * 151, 95), (1152, 912, 940, 900, sd * 150, 84), (1106, 965, 930, 955, sd * 148, 71), (1060, 1008, 905, 1005, sd * 146, 59), (1015, 1050, 886, 1050, sd * 145, 50),
                 (992, 1090, 876, 1095, sd * 144, 45), (980, 1135, 873, 1140, sd * 143, 43), (981, 1170, 873, 1175, sd * 143, 44), (996, 1200, 874, 1205, sd * 143, 49), (1012, 1226, 880, 1230, sd * 143, 53), (1010, 1250, 892, 1247, sd * 143, 50)])
    fore = Pair([(1640, 690, 1480, 640, sd * 126, 56), (1666, 790, 1448, 765, sd * 146, 82), (1656, 893, 1442, 860, sd * 158, 88), (1592, 962, 1396, 903, sd * 164, 78), (1526, 993, 1358, 945, sd * 167, 67), (1477, 1021, 1341, 1000, sd * 167, 57), (1473, 1070, 1350, 1062, sd * 164, 51),
                 (1478, 1115, 1362, 1110, sd * 161, 47), (1487, 1155, 1376, 1152, sd * 158, 45), (1495, 1185, 1391, 1188, sd * 156, 46), (1506, 1212, 1393, 1212, sd * 156, 49), (1500, 1246, 1400, 1246, sd * 156, 44)])
    return hind, fore
LIMBS = legs(-1) + legs(1)
limb_objs = [L.solid() for L in LIMBS]; head_objs = [skull.solid(8, 40), jaw.solid(8, 32), nose.solid(8, 24), frill()] + [b.solid(8, 28) for b in brow]
parts = limb_objs + [body.solid(8, 72)] + head_objs; extra = []
def ball(p, sc, mat=H, rot=0, sub=3, name="Ball", turn=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=p); o = bpy.context.object; o.name = name
    o.scale = Vector(sc) * K; o.rotation_euler = (0, math.radians(rot), math.radians(turn)); o.data.materials.append(mat); o.data.shade_smooth(); return o
def mus(px, py, y, sc, rot=0, to=None):
    o = ball(W(px, py, y), sc, rot=rot); parts.append(o); to is not None and to.append(o)
def foot(px, y, sd, toes, r):
    """Short hoofed toes: (angle outwards, length)."""
    for a, ln in toes:
        a = math.radians(a) * sd; v = Vector((math.cos(a), math.sin(a), 0)); c = W(px, PY0 - r * .92, y) + Vector((0, math.sin(a) * 20 * K, 0))
        for q, k, up in ((.3, 1.25, 12), (.62, 1.1, 5), (.95, .92, 0)): o = ball(c + v * ln * q * K + Vector((0, 0, up * K)), (r * k,) * 3); parts.append(o); extra.append(o)
        e = c + v * ln * 1.0 * K; q = v.to_track_quat("X", "Z").to_euler(); o = ball(e + v * r * .5 * K - Vector((0, 0, r * .14 * K)), (r * 1.15, r * .86, r * .78), flat["Claw"], sub=2, name="ToeNail"); o.rotation_euler = (0, math.radians(12), a)
for sd in (-1, 1):
    mus(1330, 740, sd * 120, (190, 126, 215)); mus(1480, 700, sd * 120, (120, 90, 170))                        # rib cage, shoulder blade
    mus(1580, 830, sd * 150, (88, 84, 100), 0, extra); mus(1500, 925, sd * 176, (80, 62, 52), 38, extra)         # shoulder, upper arm
    mus(1395, 985, sd * 172, (46, 48, 44), 0, extra); mus(1030, 720, sd * 140, (120, 88, 170), 0, extra)         # elbow, haunch
    mus(1090, 875, sd * 162, (74, 74, 58), 0, extra); mus(830, 740, sd * 70, (120, 78, 84), -28)                  # knee, tail root
    mus(1700, 790, sd * 66, (110, 62, 110), 22)                                                                    # neck
    mus(1935, 800, sd * 74, (60, 34, 58), 0, head_objs); mus(2080, 948, sd * 38, (48, 27, 66), -18, head_objs)      # cheek bone, swollen nose
    mus(1945, 940, sd * 50, (58, 26, 46), 42, head_objs); mus(1872, 860, sd * 112, (19, 13, 24), 10, head_objs)     # jaw muscle, cheek horn
    mus(1955, 905, sd * 22, (62, 46, 62), 40, head_objs)                                                           # closes the corner of the mouth
    mus(1996, 726, sd * 84, (40, 20, 14), 8, head_objs)                                                            # brow over the eye
    foot(968, sd * 143, sd, ((-26, 88), (-7, 106), (12, 104), (32, 80)), 17); foot(1452, sd * 156, sd, ((-34, 66), (-8, 88), (18, 84), (48, 62), (84, 44)), 16)

def cloud(L, per, seg):
    P = []; info = []; s = 0; last = None
    for i in range((L.n - 1) * per + 1):
        ring = L.ring(i / per, seg); c = sum((p for p, _ in ring), Vector()) / seg; s += (c - last).length if last else 0; last = c
        for p, h in ring: P.append(p); info.append((s, h))
    t = KDTree(len(P)); [t.insert(p, i) for i, p in enumerate(P)]; t.balance(); return t, np.array(info)
BT, BI = cloud(body, 14, 72)
def tree(obs): lp = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]; t = KDTree(len(lp)); [t.insert(p, i) for i, p in enumerate(lp)]; t.balance(); return t
bpy.context.view_layer.update(); LT = tree(limb_objs + extra); HT = tree(head_objs)

bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); sk = bpy.context.object; sk.name = "Triceratops_Body"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def mod(kind, **k):
    m = sk.modifiers.new("m", kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.ops.object.modifier_apply(modifier=m.name)
mod("REMESH", mode="VOXEL", voxel_size=.0125); tick("remeshed %d faces" % len(sk.data.polygons))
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
g = sk.vertex_groups.new(name="soft"); g.add([v.index for v in sk.data.vertices if v.co.z > .2 and HT.find(v.co)[2] > .06], 1, "REPLACE")
mod("SMOOTH", factor=.5, iterations=34, vertex_group="soft"); mod("SMOOTH", factor=.5, iterations=5); sk.vertex_groups.clear()

# ---------------------------------------------------------------- folds: carved and inked on both sides (pen width px, carve depth px, points)
def smooth_line(P, n=40):
    P = np.array(P, float); m = len(P); out = []
    for q in np.linspace(0, m - 1, n):
        i = min(int(q), m - 2); f = q - i; p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, m - 1)]
        out.append(.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
    return np.array(out)
FOLDS = [(5, 9, ((1150, 600), (1160, 690), (1158, 780), (1172, 868))), (6, 11, ((852, 645), (865, 700), (895, 770), (925, 830), (944, 885), (940, 925))), (3.4, 5, ((815, 715), (850, 762), (890, 812), (920, 850))), (4.6, 7, ((1182, 868), (1205, 910), (1250, 948), (1322, 975))),
         (3.4, 5, ((1166, 848), (1120, 864), (1075, 884), (1020, 892), (962, 888))), (2.8, 4, ((1162, 878), (1130, 894), (1090, 904), (1050, 905))), (2.4, 3, ((1140, 840), (1105, 858), (1070, 870))), (2.6, 3, ((1040, 975), (1000, 1000), (955, 1015))),
         (3, 5, ((1365, 745), (1395, 790), (1420, 835), (1447, 868))), (5.4, 9, ((1447, 868), (1402, 895), (1367, 930), (1347, 968))), (3.6, 5, ((1447, 868), (1490, 861), (1530, 874), (1556, 906))), (3, 4, ((1352, 960), (1385, 970), (1412, 1002))),
         (3.4, 5, ((1345, 982), (1382, 996), (1440, 1012), (1474, 1014))), (2.8, 4, ((1350, 1002), (1392, 1021), (1442, 1030), (1472, 1030))), (4.4, 7, ((1658, 770), (1668, 830), (1662, 890), (1640, 930))), (2.6, 3, ((1590, 800), (1612, 850), (1606, 905))),
         (2.6, 3, ((952, 1105), (972, 1113), (990, 1113))), (2.6, 3, ((948, 1134), (966, 1140), (982, 1138))), (2.6, 3, ((945, 1166), (965, 1170), (986, 1168))), (3, 4, ((915, 1214), (950, 1200), (994, 1199))), (3, 4, ((1396, 1192), (1440, 1183), (1494, 1182))), (2.4, 3, ((1400, 1130), (1430, 1140), (1476, 1132))),
         (4.4, 6, ((1862, 884), (1900, 873), (1945, 864), (1983, 874), (1998, 902), (2001, 940), (2016, 985), (2040, 1020), (2052, 1048))), (2.6, 3, ((1935, 892), (1968, 918), (1996, 952))), (2.2, 2.5, ((1920, 900), (1950, 924), (1980, 950))),
         (3.2, 5, ((2034, 895), (2025, 940), (2032, 980), (2056, 1010), (2090, 1022), (2120, 1010), (2138, 975))), (3, 4, ((2012, 662), (2018, 700), (2028, 735), (2042, 757))), (3.4, 5, ((2046, 772), (2050, 820), (2075, 862), (2108, 900), (2136, 942))), (4.6, 7, ((1812, 850), (1850, 905), (1900, 958), (1946, 1010)))]
FL = [(w, dp, smooth_line(P)) for w, dp, P in FOLDS]
EYE, NOS = (1995, 757), (2096, 1000)
me = sk.data; N = len(me.vertices); co = np.empty(N * 3); no = np.empty(N * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co = co.reshape(-1, 3); no = no.reshape(-1, 3)
def to_px(c): return c[..., 0] / K + PX0, PY0 - c[..., 2] / K, c[..., 1] / K
qx, qy, yy = to_px(co); push = np.zeros(N)
for w, dp, P in FL:
    r = max(5, 1.7 * w); face = P[0][0] > 1850; m = np.where((qx > P[:, 0].min() - 30) & (qx < P[:, 0].max() + 30) & (qy > P[:, 1].min() - 30) & (qy < P[:, 1].max() + 30) & (np.abs(yy) > (14 if face else 60)) & (np.abs(no[:, 1]) > .15))[0]
    if len(m): d2 = (qx[m, None] - P[None, :, 0]) ** 2 + (qy[m, None] - P[None, :, 1]) ** 2; j = d2.argmin(1); push[m] -= dp * np.sin(np.pi * (j + .5) / len(P)) ** .5 * np.exp(-d2.min(1) / (r * r))
push -= (np.abs(yy) > 40) * 9 * np.exp(-((qx - EYE[0]) ** 2 + (qy - EYE[1]) ** 2) / 15 ** 2)
u, v_ = (qx - NOS[0]) * .97 - (qy - NOS[1]) * .24, (qx - NOS[0]) * .24 + (qy - NOS[1]) * .97; push -= (np.abs(yy) > 15) * 9 * np.exp(-(u / 20) ** 2 - (v_ / 7) ** 2)
co += no * push[:, None] * K; co[:, 2] = np.maximum(co[:, 2], 0); me.vertices.foreach_set("co", co.ravel()); me.update(); tick("folds carved")

# ---------------------------------------------------------------- game-weight topology
HX = W(1655, 0).x
def thin(test, budget):
  for _ in range(4):      # one pass stops short of the target
    P = sk.data.polygons; sel = [bool(test(p.center)) for p in P]; tri = sum(len(p.vertices) - 2 for p, q in zip(P, sel) if q)
    if tri < budget * 1.03: break
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT"); P = sk.data.polygons; P.foreach_set("select", sel)
    bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.decimate(ratio=min(1, budget / tri)); bpy.ops.object.mode_set(mode="OBJECT")
thin(lambda c: c.x < HX, 21000); thin(lambda c: c.x >= HX, 16500); mod("SMOOTH", factor=.3, iterations=1)
sk.data.materials.clear(); sk.data.materials.append(H); sk.data.shade_smooth(); tick("body %d tris" % sum(len(p.vertices) - 2 for p in sk.data.polygons))
for sd in (-1, 1):
    ex = W(*EYE); ok, p, nor, _ = sk.ray_cast(Vector((ex.x, sd * 3, ex.z)), Vector((0, -sd, 0))); look = Vector((.3, sd, .05)).normalized(); c = p - Vector((0, sd * 6 * K, 0)); r = 11.5
    ball(c - look * 1.8 * K, (r * 1.2,) * 3, flat["Black"], sub=2, name="EyeRim"); ball(c + look * 1.2 * K, (r,) * 3, flat["Eye"], sub=2, name="Eyeball"); ball(c + look * (r + .6) * K, (5, 2.6, 6), flat["Black"], sub=2, name="Pupil", turn=-sd * math.degrees(math.atan(.3)))
# hide studs, thickest over the back: (px, py, radius, 1 = pale)
STUDS = [(815, 592, 14, 0), (770, 620, 13, 0), (738, 657, 13, 0), (728, 700, 12, 1), (805, 639, 7, 1), (758, 682, 8, 1), (923, 519, 13, 0), (1057, 474, 13, 0), (1015, 494, 7, 1), (1095, 489, 9, 0), (1130, 469, 9, 0), (1190, 460, 15, 0), (1170, 496, 14, 0), (1132, 519, 13, 0), (1193, 532, 14, 1), (1213, 489, 9, 0), (1240, 515, 13, 0), (1270, 440, 13, 0),
         (1250, 474, 8, 1), (1265, 555, 12, 0), (1310, 557, 9, 1), (1155, 581, 11, 0), (1218, 571, 14, 0), (1293, 514, 15, 0), (1330, 458, 14, 1), (1338, 530, 14, 0), (1335, 490, 8, 1), (1370, 484, 9, 1), (1388, 455, 13, 0), (1388, 527, 12, 0), (1350, 572, 9, 0), (1393, 570, 15, 0), (1443, 573, 12, 1), (1400, 616, 13, 0), (1451, 622, 12, 0),
         (1422, 503, 14, 0), (1430, 539, 8, 1), (1438, 474, 8, 0), (1470, 541, 10, 0), (1494, 595, 14, 1), (1504, 644, 14, 1), (1494, 490, 15, 0), (1512, 528, 13, 0), (1502, 562, 9, 0), (1543, 570, 12, 0), (1565, 532, 13, 0), (1556, 623, 9, 1), (1548, 680, 11, 1), (1597, 668, 11, 1), (1605, 602, 12, 0), (1632, 572, 10, 0), (1655, 625, 9, 0)]
def stud(p, n, r, pale, tall=1.0):
    q = n.to_track_quat("Z", "Y"); v = []; sg = 9; lean = q.inverted() @ Vector((-.35, 0, 0)) * r * K
    for h, rr in ((-.25, 1.0), (.3, .82), (.5, .4)): v += [p + q @ Vector((rr * r * K * math.cos(2 * math.pi * k / sg), rr * r * K * math.sin(2 * math.pi * k / sg), h * r * K)) for k in range(sg)]
    v.append(p + q @ (Vector((0, 0, r * K * tall)) + lean)); f = [(i * sg + k, i * sg + (k + 1) % sg, (i + 1) * sg + (k + 1) % sg, (i + 1) * sg + k) for i in (0, 1) for k in range(sg)] + [(2 * sg + k, 2 * sg + (k + 1) % sg, 3 * sg) for k in range(sg)]
    o = mesh("StudPale" if pale else "Stud", v, f, flat["Pale" if pale else "Stud"], True); recalc(o)
for x, y, r, pale in STUDS:
    for sd in (-1, 1):
        a = W(x, y); ok, p, n, _ = sk.ray_cast(Vector((a.x, sd * 3, a.z)), Vector((0, -sd, 0)))
        if ok: stud(p, n, r, pale)
for x in (680, 740, 810, 900, 975, 1050, 1120, 1175, 1250, 1325, 1400, 1470, 1535, 1597, 1645):
    ok, p, n, _ = sk.ray_cast(Vector((W(x, 0).x, 0, 5)), Vector((0, 0, -1))); stud(p, n, 8, 0, 1.9)

# ---------------------------------------------------------------- per-vertex guides: distance along the spine, height on the section, limb or body, head or body
me = sk.data; ds, dh, dl, dq = [], [], [], []
for v in me.vertices:
    near = BT.find_n(v.co, 10); w = np.array([1 / (d + .01) ** 2 for _, _, d in near]); i = [q for _, q, _ in near]; r = (BI[i] * w[:, None]).sum(0) / w.sum(); ds.append(r[0]); dh.append(r[1]); dl.append(near[0][2] - LT.find(v.co)[2]); dq.append(near[0][2] - HT.find(v.co)[2])
A = np.array([ds, dh, np.clip(dl, -.3, .3), np.clip(dq, -.3, .3)]); E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
for _ in range(5):
    acc = np.zeros_like(A); cnt = np.zeros(A.shape[1]); np.add.at(cnt, E.ravel(), 1)
    for k in range(4): np.add.at(acc[k], E[:, 0], A[k][E[:, 1]]); np.add.at(acc[k], E[:, 1], A[k][E[:, 0]])
    A = .5 * A + .5 * acc / np.maximum(cnt, 1)
for nm, a in zip(("spine", "height", "limb", "headpart"), A): me.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", a.astype(np.float32))
bpy.ops.object.select_all(action="DESELECT"); sk.select_set(True); bpy.context.view_layer.objects.active = sk; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.object.mode_set(mode="OBJECT")
is_head = np.array([np.mean([A[3][i] for i in p.vertices]) > 0 for p in me.polygons]); corner = np.repeat(is_head, [len(p.vertices) for p in me.polygons])
for part in (is_head, ~is_head): me.polygons.foreach_set("select", part); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0015); bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
uv = me.uv_layers.active.uv; q = np.empty(len(uv) * 2, np.float32); uv.foreach_get("vector", q); q = q.reshape(-1, 2); q[corner] *= 1.7; uv.foreach_set("vector", q.ravel())
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=.0015); bpy.ops.object.mode_set(mode="OBJECT"); tick("uv unwrapped")

# ---------------------------------------------------------------- texture painting: bake guides, then paint in picture space
def out(g, sock, bump=False):
    if bump: b = g.n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = .02; g.l.new(sock, b.inputs["Height"]); e = g.n.new("ShaderNodeBsdfDiffuse"); g.l.new(b.outputs[0], e.inputs["Normal"])
    else: e = g.n.new("ShaderNodeEmission"); g.l.new(sock, e.inputs[0])
    o = g.n.new("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return g.m
def three(g, *v):
    q = g.n.new("ShaderNodeCombineXYZ"); [g.put(q.inputs[i], s) for i, s in enumerate(v)]; return q.outputs[0]
def at(g, n): q = g.n.new("ShaderNodeAttribute"); q.attribute_name = n; return q.outputs["Fac"]
def cellnode(g):
    leg = g.op("GREATER_THAN", at(g, "headpart"), 0); big = g.cells(10.5, None, .07); sm = g.op("MULTIPLY", g.cells(19, None, .05), 1.4); return g.op("ADD", g.op("MULTIPLY", big, g.op("SUBTRACT", 1, leg)), g.op("MULTIPLY", sm, leg))
S.render.engine = "CYCLES"; S.cycles.samples = 1; S.cycles.device = "CPU"; S.render.bake.margin = 8; S.view_settings.view_transform = "Standard"; os.makedirs(OUT, exist_ok=True)
def bake(nm, m, ty="EMIT", flt=True):
    im = bpy.data.images.new("trike_" + nm, SIZE, SIZE, float_buffer=flt); im.colorspace_settings.name = "Non-Color"; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t; me.materials[0] = m; bpy.ops.object.bake(type=ty); tick("baked " + nm); return im
def px_of(im): a = np.empty(SIZE * SIZE * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(-1, 4)
def grab(nm, m): im = bake(nm, m); a = px_of(im); bpy.data.images.remove(im); return a
g = G("p"); PX = grab("position", out(g, g.pos)); use = np.where(PX[:, 3] > .5)[0]; X, Y, SY = to_px(PX[use, :3]); aY = np.abs(SY); del PX
g = G("g1"); a = grab("g1", out(g, three(g, at(g, "height"), at(g, "limb"), at(g, "headpart"))))[use]; hgt, lmb, hdp = a[:, 0].copy(), a[:, 1].copy(), a[:, 2].copy()
g = G("g2"); n3 = g.sep(g.nrm); a = grab("g2", out(g, three(g, g.noise(2.2, None, 3), g.noise(9, None, 3), n3[0])))[use]; n1, n2, nx = (a[:, 0] - .5) * 2, (a[:, 1] - .5) * 2, a[:, 2].copy()
g = G("g3"); n3 = g.sep(g.nrm); a = grab("g3", out(g, three(g, cellnode(g), n3[1], n3[2])))[use]; cel, ny, nz = a[:, 0].copy(), a[:, 1].copy(), a[:, 2].copy(); del a
srgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
C = np.empty((len(use), 3), np.float32); C[:] = srgb("#c4bfb0"); I = np.zeros(len(use), np.float32); head = hdp > 0; bod = ~head; wob = n1 * 26 + n2 * 9
def dab(m, c, k=1.0): C[m] = C[m] * (1 - k) + srgb(c) * k
def dist(P, m, n=60):      # distance in px from each texel in m to a smooth line, and where along it
    P = smooth_line(P, n); d = np.empty(len(m), np.float32); j = np.empty(len(m), np.float32)
    for s in range(0, len(m), 200000): q = m[s:s + 200000]; d2 = (X[q, None] - P[None, :, 0].astype(np.float32)) ** 2 + (Y[q, None] - P[None, :, 1].astype(np.float32)) ** 2; i = d2.argmin(1); d[s:s + 200000] = np.sqrt(d2[np.arange(len(q)), i]); j[s:s + 200000] = (i + .5) / n
    return d, j
def stroke(where, P, w, c, rough=1.0, k=1.0):
    a = np.array(P); m = np.where(where & (X > a[:, 0].min() - 2 * w - 20) & (X < a[:, 0].max() + 2 * w + 20) & (Y > a[:, 1].min() - 2 * w - 20) & (Y < a[:, 1].max() + 2 * w + 20))[0]
    if len(m): d, j = dist(P, m); dab(m[d < w * (.45 + .55 * np.sin(np.pi * np.clip(j, .08, .92)) ** .6) + wob[m] * .32 * rough], c, k)
def inside(P):
    P = np.array(P, float); r = np.zeros(len(X), bool); m = np.where((X > P[:, 0].min()) & (X < P[:, 0].max()) & (Y > P[:, 1].min()) & (Y < P[:, 1].max()))[0]; q = np.zeros(len(m), bool)
    for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)):
        if y0 != y1: q ^= ((y0 > Y[m]) != (y1 > Y[m])) & (X[m] < (x1 - x0) * (Y[m] - y0) / (y1 - y0) + x0)
    r[m] = q; return r
OLIVE, DEEP, PALE, SLATE = "#5d594a", "#454238", "#cfcbbf", "#4c4d57"
# body: pale flanks, warm grey legs, dark saddle with pale slashes, slate underside
trunk = bod & (lmb + n1 * .02 < .0); dab(bod & (n1 > .12), "#b7b2a2"); dab(bod & (Y + wob > 880), "#a8a390"); dab(bod & (Y + wob > 1020), "#97927f"); dab(bod & (Y + wob * .6 > 1195), "#77736a")
edge = np.interp(X, (560, 660, 740, 800, 840, 900, 960, 1040, 1090, 1130, 1200, 1300, 1345, 1420, 1475, 1550, 1590, 1640, 1700), (690, 740, 700, 640, 610, 575, 545, 535, 570, 615, 600, 575, 612, 660, 622, 620, 690, 740, 760)); sad = bod & (Y + wob < edge) & (X > 640)
dab(sad, OLIVE); dab(sad & (n1 * .7 + n2 * .4 > .16), DEEP)
for P, w in ((((1030, 468), (1100, 512), (1175, 548), (1232, 520), (1246, 470), (1244, 425)), 23), (((1335, 424), (1395, 492), (1465, 545), (1540, 585), (1602, 640)), 22), (((880, 560), (950, 535), (1030, 550), (1090, 590)), 20), (((790, 640), (840, 625), (880, 640)), 16)): stroke(sad | (bod & (Y < 700)), P, w, PALE)
for x, y, r in ((695, 735, 40), (585, 800, 44), (455, 850, 40), (275, 858, 30)): dab(bod & (np.hypot((X - x) * .75, (Y - y) * 1.05) < r + wob * .8), OLIVE)
dab(bod & (X + wob * .5 < 205), OLIVE); stroke(bod & (aY > 90), ((932, 596), (962, 574), (1000, 588), (1022, 635), (1046, 690), (1036, 722), (1002, 684), (955, 640), (932, 596)), 12, OLIVE, .35)
under = bod & (hgt + n1 * .09 < np.interp(X, (150, 400, 700, 900, 1100, 1350, 1500, 1640, 1700, 1800), (-.55, -.5, -.46, -.55, -.74, -.74, -.7, -.5, -.3, -.2))) & (lmb < .012); dab(under, SLATE); dab(under & (n2 > .2), "#42434c")
nk = bod & (X + wob * 1.5 > np.interp(Y, (540, 640, 720, 800), (1585, 1625, 1665, 1720))) & (Y + wob < 815); dab(nk, "#47443c"); dab(nk & (n1 * .7 + n2 * .4 > .05), "#3a3833"); dab(bod & (X > 1640) & ~nk & ~under, "#a9a596")
# head
dab(head, OLIVE); dab(head & (n1 * .6 + n2 * .5 > .2), "#514d40"); dab(head & (Y + wob * .5 > 832), "#a19b84"); dab(head & (Y > 840) & (n2 > .22), "#857f69")
fr = head & (X < 1960) & (Y < 870); back = fr & (nx < -.12) & (aY < 215) & (aY > 14) & (X < 1888)
for P, w in ((((1901, 385), (1897, 470), (1893, 545)), 12), (((1822, 412), (1824, 480), (1832, 556)), 17), (((1728, 455), (1748, 505), (1788, 578), (1826, 614)), 14), (((1684, 530), (1718, 572), (1762, 602), (1808, 638)), 17), (((1682, 625), (1714, 652), (1768, 677), (1828, 682)), 15), (((1706, 728), (1750, 728), (1792, 706), (1842, 700)), 13), (((1786, 772), (1838, 748), (1884, 722)), 11), (((1864, 742), (1880, 780), (1872, 822)), 13)): stroke(fr & ~back, P, w, PALE, .55)
dab(back, "#4f4c44"); dab(back & (n1 > .1), DEEP)
for x, y, r in ((1858, 575, 16), (1898, 580, 15), (1845, 618, 14), (1828, 642, 9), (1842, 668, 11), (1920, 688, 9), (1945, 690, 8), (1910, 655, 13), (1935, 662, 8), (1928, 716, 7), (1962, 716, 8), (1988, 716, 8), (1918, 738, 9), (1948, 740, 8), (1964, 740, 8), (1915, 768, 8), (1945, 764, 11), (1938, 784, 9), (1968, 768, 6), (1900, 818, 10), (1950, 802, 5), (1985, 806, 6), (1912, 800, 6)): dab(head & (aY > 35) & ~back & (np.hypot((X - x) * .95, Y - y) + n2 * 4 < r), "#bdb9aa")
cheek = inside(((1868, 893), (1905, 880), (1950, 878), (1982, 890), (1996, 935), (2008, 985), (1985, 1014), (1945, 1008), (1900, 955))); dab(head & cheek, "#bbb8af"); dab(head & (Y > 890) & (X < np.interp(Y, (890, 905, 958, 1010), (1840, 1850, 1900, 1946))), SLATE)
dab(head & (((X - 2078) * .94 + (Y - 940) * .34) ** 2 / 46 ** 2 + ((Y - 940) * .94 - (X - 2078) * .34) ** 2 / 82 ** 2 + n2 * .08 < 1) & (Y > 862), "#d6d3cb")
dab(head & (np.hypot((X - 1872) * 1.05, (Y - 863) * .8) < 17 + n2 * 2) & (aY > 85), "#dedbd3")
beak = head & (inside(((2122, 905), (2141, 945), (2139, 985), (2122, 1012), (2088, 1025), (2060, 1019), (2045, 1026), (2049, 1050), (1990, 1072), (1990, 1120), (2220, 1120), (2220, 925), (2150, 926))) | (X > 2146) & (Y > 926)); dab(beak, "#4b4536"); dab(beak & (n1 * .6 + n2 * .7 > .1), "#7b6d38"); dab(beak & (Y + wob * .4 > 1062), "#37332d")
dab(head & ~beak & inside(((2004, 975), (2048, 1028), (2050, 1052), (2034, 1080), (1980, 1070), (1950, 1024), (1982, 1012))), "#3f3c38")
nh = head & (X > 2134 + n2 * 3) & (Y < 928) & (Y > 855) & ~beak; dab(nh, "#5d5a55"); dab(nh & (Y < 893 + n2 * 14) & (X > 2142), "#9b978f")
hs = head & (Y < np.interp(X, (2008, 2040, 2070, 2300), (735, 757, 775, 800))) & (X > np.interp(Y, (650, 700, 757), (2010, 2016, 2040))); t = np.clip((X - 2040) / 440, 0, 1)[:, None]
grad = np.stack([np.interp(t[:, 0], (0, .3, .6, .85, 1), [srgb(c)[k] for c in ("#7d7a6c", "#97937f", "#b8ad78", "#cbb95e", "#d9b92c")]) for k in range(3)], 1).astype(np.float32); C[hs] = grad[hs]; dab(hs & (np.abs(((X + n1 * 60 + aY * .4) % 74) - 37) < 1.3) & (n2 > -.1), "#6b6759", .6)
er = np.hypot((X - EYE[0]) * .95, Y - EYE[1]) + n2 * 3; e_ = head & (aY > 50); dab(e_ & (er < 34), "#4b483c"); dab(e_ & (er < 23), "#8d897a"); dab(e_ & (er < 17), "#2b2923")
no_ = (((X - NOS[0]) * .97 - (Y - NOS[1]) * .24) / 21) ** 2 + (((X - NOS[0]) * .24 + (Y - NOS[1]) * .97) / 6.5) ** 2; dab(head & (aY > 14) & (no_ < 1), "#1b1a18")
# ink: scale outlines, fold lines with a tapered pen, eye rings
smooth = hs | beak | nh | (no_ < 2.2) | (er < 30) & e_; I[(cel < np.where(bod, .062, .05) * (1 + n2 * .5)) & ~smooth] = .72; I[(cel < .062) & (Y > 1015)] = .4; I[back & (I > 0)] = .4
for w, dp, P in FL:
    face = P[0][0] > 1850; m = np.where((X > P[:, 0].min() - 10) & (X < P[:, 0].max() + 10) & (Y > P[:, 1].min() - 10) & (Y < P[:, 1].max() + 10) & (aY > (14 if face else 60)))[0]; d, j = dist(P, m, 120); I[m[d < w * .62 * np.sin(np.pi * j) ** .7]] = 1
for r in (20, 26): I[e_ & (np.abs(er - r) < 1.1) & (n1 > -.35)] = .9
I[head & (aY > 14) & (np.abs(no_ - 1.25) < .16)] = 1
def store(nm, val):
    im = bpy.data.images.new("trike_" + nm, SIZE, SIZE); im.colorspace_settings.name = "sRGB" if nm == "colour" else "Non-Color"; a = np.ones((SIZE * SIZE, 4), np.float32); full = np.zeros((SIZE, SIZE), bool).ravel(); full[use] = True; a[:, :3] = 0; a[use, :3] = val if val.ndim == 2 else val[:, None]
    a = a.reshape(SIZE, SIZE, 4); full = full.reshape(SIZE, SIZE)
    for _ in range(4):      # bleed colour past the edges of each island
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)): r, f2 = np.roll(a, s, ax), np.roll(full, s, ax); m = f2 & ~full; a[m] = r[m]; full |= m
    im.pixels.foreach_set(a.ravel()); im.update(); im.filepath_raw = os.path.join(OUT, im.name + ".png"); im.file_format = "PNG"; im.save(); return im
store("colour", C); ink = store("ink", I); tick("painted")
g = G("n"); t = g.n.new("ShaderNodeTexImage"); t.image = ink; s = g.op("MULTIPLY", g.op("MINIMUM", g.op("MULTIPLY", cellnode(g), 4), 1), .6); m = out(g, g.op("SUBTRACT", s, g.op("MULTIPLY", t.outputs[0], .5)), True)
im = bake("normal", m, "NORMAL", False); im.filepath_raw = os.path.join(OUT, "trike_normal.png"); im.file_format = "PNG"; im.save()
me.materials[0] = H; bpy.ops.object.select_all(action="DESELECT"); sc = bpy.data.collections.new("Small"); S.collection.children.link(sc)
for o in [o for o in S.collection.objects if o is not sk]: S.collection.objects.unlink(o); sc.objects.link(o)
v = np.array([v.co for v in me.vertices]); print("DIMENSIONS L %.2f W %.2f H %.2f" % tuple(v.max(0) - v.min(0)), "MIN", v.min(0)); print("STEP total tris", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=BLEND); tick("DONE")
