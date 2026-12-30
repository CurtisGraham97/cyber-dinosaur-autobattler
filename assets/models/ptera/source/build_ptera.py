"""Pteranodon, 6 m wingspan: model, texture, rig and clips, exported to ../ptera.glb.

    blender -b --factory-startup --python build_ptera.py

Modelled wings spread with the feet at 0; every clip is airborne and the game adds the flying height.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dino_kit import *  # noqa: E402,F403

random.seed(9)
reset()
V = Vector
SIDES = (("L", 1), ("R", -1))

BODY = [(-.28, 1.015, .985, .012), (-.15, 1.07, .93, .065), (0, 1.12, .86, .13), (.2, 1.17, .80, .175), (.4, 1.21, .80, .195), (.55, 1.21, .84, .175), (.68, 1.17, .92, .115), (.76, 1.12, 1.0, .05)]
# Wing skeleton: shoulder, elbow, wrist, knuckle, then the long flight finger to the tip
WING = [(.50, .14, 1.12), (.28, .50, 1.14), (.60, 1.00, 1.16), (.66, 1.50, 1.17), (.46, 2.05, 1.17), (.18, 2.55, 1.165), (-.22, 3.0, 1.16)]
WING_BONES = ["upper_arm", "forearm", "hand", "wing_01", "wing_02", "wing_03"]
LEG = dict(hip=(-.03, .10, .95), knee=(.06, .17, .66), ankle=(-.13, .19, .33), ball=(-.10, .19, .048), tip=(.06, .19, .023))

# ------------------------------------------------------------------ paint


def paint_hide():
    p = Paint("hide")
    v, leg, face, crest = p.attr("p_v"), p.attr("p_leg"), p.attr("p_face"), p.attr("p_crest")
    h = p.add(v, p.wob(.30, 5, 4), p.wob(.10, 20, 2))
    c = p.tones(h, ("#e9e0cb", "#b9b9c4", "#7f8caa", "#5f6d92"), (.26, .40, .64))
    c = p.mix(p.step(h, .92), c, "#434e74")
    c = p.mix(p.all(p.step(p.noise(16, 3, offset=5), .64), p.step(h, .55)), c, "#a9b4cb")
    c = p.mix(p.step(p.add(leg, p.wob(.3, 8, 3, 2)), .55), c, "#4d5273")
    c = p.mix(p.step(p.add(leg, p.wob(.3, 8, 3, 2)), .85), c, "#3a3c56")
    # Head: cream cheeks, dark eye stripe, yellow beak, hot crest
    f = p.add(face, p.wob(.10, 14, 3))
    c = p.mix(p.all(p.step(f, .5), p.below(p.add(p.z, p.wob(.03, 14, 3, 1)), 1.445, .002)), c, "#ece2c8")
    beak = p.add(p.x, p.wob(.07, 12, 3), p.m("MULTIPLY", p.z, -.25))
    c = p.mix(p.step(beak, .935, .002), c, "#e3a93a")
    c = p.mix(p.all(p.step(beak, .935, .002), p.step(p.noise(10, 3, (.35, 1, 2), 3), .56)), c, "#f0c25a")
    c = p.mix(p.step(p.add(p.x, p.wob(.08, 12, 3, 5)), 1.86, .002), c, "#7a4a2c")
    stripe = p.line(p.add(p.z, p.m("MULTIPLY", p.x, .12), p.wob(.02, 22, 2, 6)), 1.632, .021)
    c = p.mix(p.all(stripe, p.step(f, .5), p.step(p.x, 1.045, .002), p.below(p.add(p.x, p.wob(.05, 14)), 1.31, .002)), c, "#33304c")
    k = p.add(crest, p.wob(.16, 9, 4, 3))
    c = p.mix(p.step(k, .40), c, "#5c2431")
    c = p.mix(p.step(k, .47), c, "#c43b30")
    c = p.mix(p.all(p.step(k, .47), p.step(p.add(p.m("SINE", p.add(p.m("MULTIPLY", p.x, 34), p.wob(5, 5))), p.wob(.8, 12)), .35)), c, "#e8743a")
    c = p.mix(p.all(p.step(k, .47), p.below(p.add(p.x, p.wob(.06, 12)), .60, .002)), c, "#5c2431")
    # Ink: short fur strokes on the body, fine cracks on the head
    fur = p.m("ABSOLUTE", p.m("SUBTRACT", p.noise(1, 2, (16, 60, 60), 4), .5))
    c = p.mix(p.all(p.below(fur, .010, .002), p.step(p.noise(4, 2, offset=7), .5), p.below(face, .4), p.below(crest, .3), .75), c, "#2b2a45")
    c = p.mix(p.all(p.scales(34, .0010, .42, 2), p.step(face, .5), p.below(beak, .93, .002), .7), c, "#4a2a30")
    return p.done(c)


def paint_jaw():
    p = Paint("jaw")
    beak = p.add(p.x, p.wob(.07, 12, 3))
    c = p.mix(p.step(beak, 1.27, .002), "#ece2c8", p.mix(p.step(p.noise(10, 3, (.35, 1, 2), 3), .56), "#e3a93a", "#f0c25a"))
    c = p.mix(p.step(beak, 1.86, .002), c, "#7a4a2c")
    return p.done(p.mix(p.all(p.step(p.nz, .55), p.step(p.x, 1.14)), c, "#8a2f3c"))


def paint_membrane():
    p = Paint("membrane")
    s, c_ = p.attr("p_s"), p.attr("p_c")
    n = p.add(p.m("MULTIPLY", c_, .55), p.wob(.55, 3.0, 4))
    top = p.tones(n, ("#6d6796", "#8279a8", "#9a8db7"), (.16, .36))
    under = p.tones(n, ("#a795b3", "#bca9bf", "#cfbfcc"), (.16, .36))
    c = p.mix(p.step(p.nz, 0), under, top)
    c = p.mix(p.all(p.step(p.noise(9, 3, offset=3), .665), p.step(c_, .12)), c, "#b9acd0")
    edge = p.add(c_, p.wob(.10, 7, 3, 8))
    c = p.mix(p.step(edge, .86), c, "#514a78")
    # Stiffening fibres fanning out to the trailing edge
    ray = p.m("FRACT", p.add(p.m("MULTIPLY", s, 34), p.wob(.5, 2.5)))
    c = p.mix(p.all(p.below(ray, .055, .012), p.step(p.add(c_, p.wob(.5, 6, 2, 4)), .22), .8), c, "#3a3459")
    rib = p.m("FRACT", p.add(p.m("MULTIPLY", s, 8.5), p.wob(.25, 2)))
    c = p.mix(p.all(p.below(rib, .035, .006), p.step(c_, .05)), c, "#2e294a")
    c = p.mix(p.step(c_, .982, .004), c, INK)
    return p.done(c)


def paint_arm():
    p = Paint("arm")
    c = p.tones(p.add(p.noise(7, 4), p.m("MULTIPLY", p.nz, .10)), ("#4c5780", "#62709a", "#7f8cb0"), (.45, .60))
    return p.done(p.mix(p.all(p.scales(22, .0014, .4), .7), c, "#2b2a45"))


hide, jaw_mat, skin_mat, arm_mat = paint_hide(), paint_jaw(), paint_membrane(), paint_arm()
black, eye_mat, lid_mat, glint = plain("black", INK), plain("eye", "#f5b52a"), plain("lid", "#4a5078"), plain("glint", "#fff6dc")
claw = plain("claw", "#3b3440")

# ------------------------------------------------------------------ body and head
CREST = [(1.32, 0, 1.525, .018, .028), (1.14, 0, 1.60, .034, .078), (.96, 0, 1.705, .030, .092), (.76, 0, 1.825, .024, .072), (.59, 0, 1.915, .018, .044), (.47, 0, 1.968, .012, .016)]
parts = [tube(slab_rows(BODY), seg=28, upright=True),
         tube([(.52, 0, 1.03, .135, .155), (.74, 0, 1.13, .10, .12), (.91, 0, 1.27, .082, .095), (1.02, 0, 1.39, .076, .088), (1.12, 0, 1.46, .070, .078)], seg=22),
         tube(slab_rows([(1.00, 1.52, 1.385, .050), (1.10, 1.57, 1.368, .080), (1.22, 1.565, 1.368, .080), (1.36, 1.53, 1.375, .060), (1.55, 1.485, 1.383, .043), (1.75, 1.445, 1.388, .031),
                         (1.95, 1.413, 1.385, .020), (2.08, 1.392, 1.376, .008)]), seg=22, upright=True),
         tube(CREST, seg=16)]
small = []
for s, y in SIDES:
    parts += [ball((.44, .15 * y, 1.10), (.15, .10, .095)), ball((.30, .10 * y, .93), (.22, .10, .12)), ball((-.01, .10 * y, .93), (.12, .075, .12)),
              ball((1.20, .062 * y, 1.525), (.065, .022, .018), rot=(0, 8, -6 * y))]
    j = {k: V((q[0], q[1] * y, q[2])) for k, q in LEG.items()}
    parts.append(tube([(*j["hip"], .062, .085), (*j["hip"].lerp(j["knee"], .5), .055, .068), (*j["knee"], .040, .045), (*j["knee"].lerp(j["ankle"], .35), .038, .044),
                       (*j["ankle"], .025, .027), (*j["ankle"].lerp(j["ball"], .5), .024, .023), (*j["ball"], .034, .024)], seg=16))
    for a, ln in ((-16, .125), (3, .145), (22, .125)):
        d = V((math.cos(math.radians(a * y)), math.sin(math.radians(a * y)), -.10))
        b = j["ball"] + V((0, 0, -.012))
        for q in np.linspace(.15, 1, 4):
            parts.append(ball(b + d * ln * q, (.022, .017, .015), sub=2))
        e = b + d * ln
        small.append((horn([e, e + d * .03 + V((0, 0, .004)), e + d * .058 + V((0, 0, -.016))], .013, claw, seg=6, n=4, name="toe_claw"), "toes." + s))
fine = lambda c: c.x > .95 or c.z < .16 or c.z > 1.5
skin = fuse(parts, "Ptera_Body", hide, .0085, [(lambda c: not fine(c), 7000), (fine, 9000)], smooth=4)
co = coords(skin)
low = co[:, 2].min()
b = np.array(BODY)
top, bot = np.interp(co[:, 0], b[:, 0], b[:, 1]), np.interp(co[:, 0], b[:, 0], b[:, 2])
frac = np.clip((co[:, 2] - bot) / (top - bot), 0, 1.1)
necky = ease(.60, .85, co[:, 0])
line = np.interp(co[:, 2], (1.0, 1.13, 1.27, 1.39, 1.5), (.55, .72, .90, 1.02, 1.12))
frac = frac * (1 - necky) + np.clip(.52 - (co[:, 0] - line) * 3.8, 0, 1.1) * necky
frac = np.where((co[:, 2] < bot + .03) & (co[:, 0] < .3), .5, frac)
set_attr(skin, "p_v", frac)
set_attr(skin, "p_leg", np.where((co[:, 0] < .3) & (co[:, 2] < bot), np.clip(1.0 - co[:, 2] / .72, 0, 1), 0))
set_attr(skin, "p_face", ease(1.02, 1.10, co[:, 0] + (co[:, 2] - 1.45) * .3) * (co[:, 2] > 1.3))
cr = np.array(CREST)[::-1]
mid = np.interp(co[:, 0], cr[:, 0], cr[:, 2])
half = np.interp(co[:, 0], cr[:, 0], cr[:, 4])
set_attr(skin, "p_crest", np.where((co[:, 0] < 1.33) & (co[:, 2] > 1.5), np.clip(.5 + (co[:, 2] - (mid - half * .55 - .10 * ease(1.0, .85, co[:, 0]))) * 9, 0, 1), 0))

small.append((tube(slab_rows([(1.07, 1.376, 1.30, .054), (1.20, 1.376, 1.302, .065), (1.36, 1.378, 1.325, .050), (1.55, 1.384, 1.345, .036), (1.75, 1.386, 1.36, .026), (1.93, 1.383, 1.368, .016), (2.03, 1.378, 1.370, .006)]),
                   jaw_mat, per=4, seg=16, upright=True, name="jaw"), "jaw"))
for s, y in SIDES:
    e = V((1.205, .062 * y, 1.497))
    look = V((.35, y, .05)).normalized()
    small += [(ball(e, .0265, black, 2), "head"), (ball(e + look * .006, .0235, eye_mat, 3), "head"), (ball(e + look * .0285, (.0100, .004, .0120), black, 2, rot=(0, 0, -19 * y)), "head"),
              (ball(e + look * .0315 + V((.006, 0, .006)), .004, glint, 1), "head")]
    lid = ball(e + V((0, 0, .003)), .0285, lid_mat, 3, name="lid")
    bm = bmesh.new()
    bm.from_mesh(lid.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=e + V((0, 0, .013)), plane_no=V((.30, 0, 1)).normalized(), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=[q for q in bm.edges if q.is_boundary])
    bm.to_mesh(lid.data)
    bm.free()
    small.append((lid, "head"))

# ------------------------------------------------------------------ wings
seg_len = [0.0]
for p0, p1 in zip(WING, WING[1:]):
    seg_len.append(seg_len[-1] + (V(p1) - V(p0)).length)
KNOT = [q / seg_len[-1] for q in seg_len]          # 0 at the shoulder, 1 at the tip


def lead(s):
    return V([float(np.interp(s, KNOT, [q[i] for q in WING])) for i in range(3)])


TRAIL = [(0, (-.12, .11, .98)), (.10, (-.30, .30, .97)), (.22, (-.27, .75, 1.02)), (.40, (-.14, 1.35, 1.09)), (.58, (-.13, 1.92, 1.125)), (.76, (-.20, 2.42, 1.145)), (.90, (-.30, 2.80, 1.155)), (1, (-.24, 3.0, 1.16))]
TRAIL_ROWS = curve_rows([(*q, k, 1) for k, q in TRAIL], 12)


def trail(s):
    r = min(TRAIL_ROWS, key=lambda q: abs(q[3] - s))
    i = next(k for k, q in enumerate(TRAIL_ROWS) if q is r)
    o = TRAIL_ROWS[min(i + 1, len(TRAIL_ROWS) - 1)] if s > r[3] else TRAIL_ROWS[max(i - 1, 0)]
    f = 0 if abs(o[3] - r[3]) < 1e-9 else (s - r[3]) / (o[3] - r[3])
    return V(r[:3] + (o[:3] - r[:3]) * min(max(f, 0), 1))


def sheet(front, back, ns, nc, bulge, y, s_end=1.0, half=.005):
    """Thin closed membrane between two edges. Returns the object and each vertex's (s, c)."""
    verts, sc = [], []
    for side in (1, -1):
        for i in range(ns + 1):
            s = s_end * i / ns
            a, e = front(s), back(s)
            for k in range(nc + 1):
                c = k / nc
                q = a.lerp(e, c) + V((0, 0, bulge * math.sin(math.pi * c ** .8) * (1 - .7 * s / s_end)))
                t = half * (1 - .8 * c) * side
                verts.append((q.x, q.y * y, q.z + t))
                sc.append((s, c))
    n = (ns + 1) * (nc + 1)
    g = lambda i, k, side: side * n + i * (nc + 1) + k
    faces = []
    for i in range(ns):
        for k in range(nc):
            faces += [(g(i, k, 0), g(i, k + 1, 0), g(i + 1, k + 1, 0), g(i + 1, k, 0)), (g(i, k, 1), g(i + 1, k, 1), g(i + 1, k + 1, 1), g(i, k + 1, 1))]
        for k in (0, nc):
            faces.append((g(i, k, 0), g(i + 1, k, 0), g(i + 1, k, 1), g(i, k, 1)))
    for k in range(nc):
        for i in (0, ns):
            faces.append((g(i, k, 0), g(i, k, 1), g(i, k + 1, 1), g(i, k + 1, 0)))
    return new_mesh("membrane", verts, faces, skin_mat), np.array(sc)


def wing_weights(s, c, x, side):
    """Hand over from bone to bone along the span; the inner trailing edge stays with the body."""
    table = {}
    left = np.ones(len(s))
    for i, bone in enumerate(WING_BONES):
        nxt = ease(KNOT[i + 1] - .030, KNOT[i + 1] + .030, s) if i < 5 else np.zeros(len(s))
        table[bone + "." + side] = left - np.minimum(left, nxt)
        left = np.minimum(left, nxt)
    body = 1 - ease(0, .035 + .24 * c, s)
    table = {k: w * (1 - body) for k, w in table.items()}
    chest = ease(.05, .35, x)
    table["chest"], table["hips"] = body * chest, body * (1 - chest)
    return table


wings = []          # (object, weights)
shoulder_front, wrist = V(WING[0]) + V((.10, -.02, .015)), V(WING[2])
s_wrist = KNOT[2]
for side, y in SIDES:
    ob, sc = sheet(lead, trail, 48, 10, .045, y)
    set_attr(ob, "p_s", sc[:, 0])
    set_attr(ob, "p_c", sc[:, 1])
    wings.append((ob, wing_weights(sc[:, 0], sc[:, 1], coords(ob)[:, 0], side)))
    front = lambda s: shoulder_front.lerp(wrist, s / s_wrist) + V((-.05 * math.sin(math.pi * s / s_wrist), 0, 0))
    ob, sc = sheet(lead, front, 18, 5, .012, y, s_wrist)
    set_attr(ob, "p_s", sc[:, 0] * .5)
    set_attr(ob, "p_c", sc[:, 1] * .9)
    wings.append((ob, wing_weights(sc[:, 0], sc[:, 1] * .2, coords(ob)[:, 0], side)))
    rows = [(q[0], q[1] * y, q[2], r, r * .9) for q, r in zip(WING, (.068, .050, .045, .040, .028, .019, .006))]
    ob = tube(rows, arm_mat, per=8, seg=12, ref=(0, 0, 1), name="arm")
    s = np.repeat(np.array([np.interp(i / 8, range(7), KNOT) for i in range(6 * 8 + 1)]), 12)
    wings.append((ob, wing_weights(s, np.zeros(len(s)), coords(ob)[:, 0], side)))
    k = V((WING[3][0], WING[3][1] * y, WING[3][2]))
    for i, (dx, dy) in enumerate(((.075, .035), (.085, -.01), (.07, -.055))):
        d = V((dx, dy * y, -.012))
        small.append((tube([(*k, .017, .017), (*(k + d * .6), .014, .014), (*(k + d), .010, .010)], arm_mat, per=2, seg=7, name="finger"), "hand." + side))
        e = k + d * .95
        small.append((horn([e, e + V((.025, 0, .002)), e + V((.045, 0, -.022))], .011, claw, seg=6, n=4, name="finger_claw"), "hand." + side))

# ------------------------------------------------------------------ rig
bones = [("hips", (-.02, 0, .99), (.22, 0, 1.0), None), ("chest", (.22, 0, 1.0), (.54, 0, 1.04), "hips"), ("neck_01", (.54, 0, 1.04), (.82, 0, 1.18), "chest"), ("neck_02", (.82, 0, 1.18), (1.05, 0, 1.43), "neck_01"),
         ("head", (1.06, 0, 1.45), (2.05, 0, 1.39), "neck_02"), ("jaw", (1.12, 0, 1.372), (2.0, 0, 1.376), "head"), ("tail_01", (-.06, 0, 1.0), (-.28, 0, 1.0), "hips")]
for s, y in SIDES:
    m = lambda q: (q[0], q[1] * y, q[2])
    for i, n in enumerate(WING_BONES):
        bones.append((n + "." + s, m(WING[i]), m(WING[i + 1]), WING_BONES[i - 1] + "." + s if i else "chest"))
    bones += [("thigh." + s, m(LEG["hip"]), m(LEG["knee"]), "hips"), ("shin." + s, m(LEG["knee"]), m(LEG["ankle"]), "thigh." + s), ("foot." + s, m(LEG["ankle"]), m(LEG["ball"]), "shin." + s), ("toes." + s, m(LEG["ball"]), m(LEG["tip"]), "foot." + s)]
rig = Rig("Ptera_Rig", bones, ((.36, 0, 1.195), "chest"))
for s in "LR":
    rig.add_leg(s, "thigh." + s, "shin." + s, "foot." + s, "toes." + s)
rig.heat(skin, skip=["jaw"] + [n + "." + s for n in WING_BONES[1:] for s in "LR"])
freeze(skin)
for o, bone in small:
    freeze(o)
    rig.bind(o, bone)
for o, table in wings:
    freeze(o)
    rig.weights(o, table)
mesh_ob = join([skin] + [o for o, _ in small] + [o for o, _ in wings], "Ptera")
bake(mesh_ob, "ptera", os.path.join(HERE, "textures"), density=lambda c: 1.9 if c.x > 1.0 and abs(c.y) < .12 else 1.3 if c.z > 1.5 else .85 if abs(c.y) > .4 else 1.1)
rig.finish_skin(mesh_ob)
print("KIT lowest point at rest %.3f" % low)

# ------------------------------------------------------------------ clips
sin, cos, tau = math.sin, math.cos, math.tau


def wing(up, out, fold, twist=0.0, sides="LR"):
    """up: shoulder lift, out: how far the outer wing curls up, fold: 0 spread to about 3 tucked. Degrees."""
    r = {}
    for s in sides:
        y = 1 if s == "L" else -1
        for n, sweep, share in (("upper_arm", 14, 0), ("forearm", -24, .3), ("hand", 8, .2), ("wing_01", 34, .5), ("wing_02", 6, .4), ("wing_03", 5, .35)):
            r[n + "." + s] = (twist if n == "upper_arm" else 0, y * sweep * fold, y * (up if n == "upper_arm" else out * share))
    return r


def legs(hang, toe=45, tuck=(0, 0, 0), swing=0.0):
    return {"L": {"limp": 1.0, "hang": hang + swing, "toe": toe, "tuck": tuck}, "R": {"limp": 1.0, "hang": hang - swing, "toe": toe, "tuck": tuck}}


def merge(a, b):
    out = {"loc": tuple(p + q for p, q in zip(a["loc"], b.get("loc", (0, 0, 0)))), "rot": dict(a["rot"]), "foot": {s: dict(f) for s, f in a["foot"].items()}}
    for n, r in b.get("rot", {}).items():
        out["rot"][n] = tuple(p + q for p, q in zip(out["rot"].get(n, (0, 0, 0)), tuple(r) + (0,) * (3 - len(r))))
    for s, f in b.get("foot", {}).items():
        for k, q in f.items():
            old = out["foot"][s].get(k, (0, 0, 0) if k == "tuck" else 0)
            out["foot"][s][k] = tuple(m + n for m, n in zip(old, q)) if k == "tuck" else old + q
    return out


def flap(phase, lift, amp, curl, fold):
    """phase 0 is the top of the stroke; the first half turn is the downstroke."""
    up = max(0.0, .5 - .5 * sin(phase - .25)) ** 1.6
    return wing(lift + amp * cos(phase), curl * sin(phase - .35), fold * up, twist=-7 * sin(phase))


def idle(t):
    # hovering: body reared up, two slow beats
    f = tau * 2 * t
    pose = {"loc": (.02 * sin(f), 0, .03 - .065 * cos(f - .7)),
            "rot": {"hips": (26 + 2.5 * sin(f), 0, 0), "chest": (3 - 2 * sin(f), 0, 0), "neck_01": (-6 + 2 * sin(f - .4), 2.5 * sin(tau * t), 0), "neck_02": (-8 + 2 * sin(f - .7), 3 * sin(tau * t), 0),
                    "head": (-16 + 2.5 * sin(f - 1.0), 4 * sin(tau * t), 0), "jaw": (-.6 + .6 * cos(f), 0, 0), "tail_01": (-6 * sin(f), 0, 0)},
            "foot": legs(-38 - 5 * sin(f - 1), 45, swing=4)}
    pose["rot"].update(flap(f, 7, 33, 24, .75))
    return pose


def walk(t):
    # forward flight: level body, legs trailing, one strong beat
    f = tau * t
    pose = {"loc": (.03 * sin(f), 0, .12 - .075 * cos(f - .7)),
            "rot": {"hips": (4 + 2.5 * sin(f), 0, 0), "chest": (1 - 2 * sin(f), 0, 0), "neck_01": (-3 + 2 * sin(f - .4), 0, 0), "neck_02": (-14 + 2 * sin(f - .7), 0, 0), "head": (8 + 2 * sin(f - 1), 0, 0),
                    "jaw": (0, 0, 0), "tail_01": (-5 * sin(f), 0, 0)},
            "foot": legs(-78 - 5 * sin(f - 1), 62, swing=3)}
    pose["rot"].update(flap(f, 6, 30, 24, .85))
    return pose


def over(fn):
    """One-shot clips ride on a single beat of the hover, so they start and end in the idle pose."""
    return lambda t: merge(idle(t * .5), fn(t))


def add(*rots):
    out = {}
    for r in rots:
        for n, q in r.items():
            q = tuple(q) + (0,) * (3 - len(q))
            out[n] = tuple(a + b for a, b in zip(out.get(n, (0, 0, 0)), q))
    return out


def attack(t):
    # rear back, stoop, stab at 50%, beat back up
    k = lambda *v: kf(t, *zip((0, .22, .38, .50, .60, .80, 1.0), v))
    return {"loc": (k(0, -.28, .22, .72, .55, .12, 0), 0, k(0, .20, .05, -.30, -.22, .05, 0)),
            "rot": add(wing(k(0, 18, 34, 48, 22, 4, 0), k(0, 4, -6, -8, 4, 2, 0), k(0, .1, .9, 1.1, .4, 0, 0)),
                       {"hips": (k(0, 10, -30, -52, -34, -6, 0),), "chest": (k(0, 4, -4, -8, -2, 0, 0),), "neck_01": (k(0, 20, 14, -8, 0, 2, 0),), "neck_02": (k(0, 24, 22, -8, 4, 2, 0),),
                        "head": (k(0, -26, -6, 10, 2, 0, 0),), "jaw": (k(0, -4, -24, 0, 0, -3, 0),), "tail_01": (k(0, -5, 8, 12, 6, 0, 0),)}),
            "foot": {s: {"hang": k(0, 4, -14, -22, -12, 0, 0)} for s in "LR"}}


def shoot(t):
    k = lambda *v: kf(t, *zip((0, .20, .30, .40, .62, 1.0), v))
    return {"loc": (k(0, .05, .05, -.20, -.10, 0), 0, k(0, .02, .02, -.09, -.04, 0)),
            "rot": add(wing(k(0, 0, 0, 12, 4, 0), k(0, 0, 0, 12, 2, 0), 0),
                       {"hips": (k(0, -9, -10, 9, 4, 0),), "chest": (k(0, -3, -3, 5, 2, 0),), "neck_01": (k(0, -4, -4, -9, -3, 0),), "neck_02": (k(0, -3, -3, -10, -3, 0),), "head": (k(0, 9, 10, 3, 2, 0),), "jaw": (k(0, 0, 0, -8, -2, 0),)}),
            "foot": {s: {"hang": k(0, 4, 4, 22, 8, 0)} for s in "LR"}}


def hit(t):
    k = lambda *v: kf(t, *zip((0, .24, .52, 1.0), v))
    return {"loc": (k(0, -.22, -.10, 0), k(0, -.06, -.02, 0), k(0, -.10, -.06, 0)),
            "rot": add(wing(k(0, 20, 6, 0), k(0, -14, 4, 0), k(0, .7, .2, 0)),
                       {"hips": (k(0, 12, 2, 0), k(0, -7, 2, 0), k(0, 13, -4, 0)), "neck_01": (k(0, 10, -4, 0), k(0, -8, 3, 0)), "neck_02": (k(0, 12, -5, 0), k(0, -10, 4, 0)),
                        "head": (k(0, 10, -4, 0), k(0, -12, 4, 0), k(0, 10, -3, 0)), "jaw": (k(0, -20, -7, 0),)}),
            "foot": {"L": {"hang": k(0, 26, 6, 0)}, "R": {"hang": k(0, 14, 2, 0)}}}


FLOOR = {}


def death(t):
    # struck, wings crumple, drops, lands on its belly with the wings sprawled, one bounce, still
    k = lambda *v: kf(t, *zip((0, .14, .32, .50, .60, .74, 1.0), v))
    base = idle(0)
    L = wing(k(0, 22, 40, 0, -34, -44, -45), k(0, -14, -12, 16, 6, 4, 3), k(0, .4, .8, .8, .5, .55, .6), sides="L")
    R = wing(k(0, 10, 30, 6, -30, -42, -43), k(0, -16, -12, 18, 6, 4, 3), k(0, .5, 1.0, 1.0, .9, 1.0, 1.05), sides="R")
    pose = {"loc": (k(0, -.15, -.12, -.05, 0, 0, 0), 0, 0),
            "rot": add(L, R, {"hips": (k(0, 14, -6, -24, -25, -26, -26), k(0, -5, -2, 5, 7, 7, 7), k(0, 10, 16, 8, 3, 4, 4)), "chest": (k(0, 6, 0, -4, -3, -3, -3),),
                              "neck_01": (k(0, 16, 6, -18, -28, -31, -31), k(0, -8, -4, 8, 12, 13, 13)), "neck_02": (k(0, 18, 4, -10, -12, -12, -12), k(0, -8, -6, 8, 12, 14, 14)),
                              "head": (k(0, 14, 12, 38, 64, 69, 69), k(0, -8, -4, 6, 10, 12, 12), k(0, 6, 4, 8, 12, 14, 14)), "jaw": (k(0, -22, -14, -16, -8, -7, -7),), "tail_01": (k(0, 0, 0, 5, 0, 0, 0),)}),
            "foot": {"L": {"hang": k(0, 24, 6, -34, -46, -44, -44), "toe": 20}, "R": {"hang": k(0, 12, 0, -42, -54, -52, -52), "toe": 20}}}
    pose = merge(base, pose)
    key = round(t, 5)
    if key not in FLOOR:
        lowest = rig.posed(mesh_ob, pose)[:, 2].min()
        # Free fall, then resting on whatever is lowest
        FLOOR[key] = kf(t, (.14, 0.0), (.30, -.05)) * (1 - float(ease(.30, .52, t))) - lowest * float(ease(.30, .52, t))
    pose["loc"] = (pose["loc"][0], pose["loc"][1], pose["loc"][2] + FLOOR[key] + kf(t, (.52, 0.0), (.59, .05), (.68, 0.0)))
    return pose


# death starts from the idle pose without the extra toe angle
_death = death


def death_clip(t):
    p = _death(t)
    fade = float(ease(0, .2, t))
    for s in "LR":
        p["foot"][s]["toe"] = 45 + 20 * fade
    return p


rig.clip("idle", 2.4, idle, loop=True)
rig.clip("walk", 1.2, walk, loop=True)
rig.clip("attack", 1.2, over(attack))
rig.clip("shoot", .9, over(shoot))
rig.clip("hit", .6, over(hit))
rig.clip("death", 2.2, death_clip)
export(rig, mesh_ob, os.path.join(HERE, "ptera.blend"), os.path.join(os.path.dirname(HERE), "ptera.glb"))
