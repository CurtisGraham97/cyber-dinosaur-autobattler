"""Pachycephalosaurus, 4.5 m: model, texture, rig and clips, exported to ../pachy.glb.

    blender -b --factory-startup --python build_pachy.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dino_kit import *  # noqa: E402,F403

random.seed(5)
reset()

# ------------------------------------------------------------------ paint
BODY = [(-2.35, 1.40, 1.37, .012), (-2.0, 1.41, 1.31, .035), (-1.6, 1.42, 1.26, .070), (-1.2, 1.45, 1.20, .110), (-.8, 1.50, 1.11, .165),
        (-.45, 1.58, .98, .245), (-.1, 1.66, .78, .335), (.25, 1.70, .69, .385), (.6, 1.67, .72, .365), (.88, 1.59, .83, .29), (1.08, 1.50, .97, .19), (1.2, 1.40, 1.12, .08)]
DOME = (Vector((1.655, 0, 2.055)), Vector((.235, .166, .195)))


def warp(p):
    """Shorter neck and bigger head than first sculpted."""
    if p.z < 1.25 or p.x < .9:
        return p
    n = float(ease(1.0, 1.5, p.x + (p.z - 1.4) * .35))
    h = float(ease(1.32, 1.60, p.x) * ease(1.45, 1.78, p.z))
    c = Vector((1.45, 0, 1.90))
    q = p + (p - c) * .22 * h
    return q + Vector((-.13, 0, -.15)) * n


def paint_hide():
    p = Paint("hide")
    v, leg, face, dome = p.attr("p_v"), p.attr("p_leg"), p.attr("p_face"), p.attr("p_dome")
    h = p.add(v, p.wob(.30, 3.2, 4), p.wob(.10, 14, 2))
    c = p.tones(h, ("#e6cfa3", "#d9a86c", "#c0713f", "#a55a34"), (.22, .36, .66))
    # Tapering bands down from the spine
    wave = p.m("SINE", p.add(p.m("MULTIPLY", p.x, 11.5), p.wob(5.0, 1.6, 2, 4), p.m("MULTIPLY", v, 1.4)))
    band = p.m("GREATER_THAN", p.add(wave, p.m("MULTIPLY", h, 1.7)), 1.62)
    c = p.mix(p.all(band, p.step(h, .47)), c, "#6b3428")
    c = p.mix(p.step(h, .93), c, "#592a24")
    c = p.mix(p.all(p.step(p.noise(9, 3, offset=5), .655), p.step(h, .5)), c, "#d8925a")
    # Legs darken to slate brown at the feet
    c = p.mix(p.step(p.add(leg, p.wob(.35, 5, 3, 2)), .62), c, "#6d4a40")
    c = p.mix(p.step(p.add(leg, p.wob(.25, 7, 3, 2)), .84), c, "#4f3a3a")
    # Face: pale cheeks, dark mask through the eye, brick-red dome
    f = p.add(face, p.wob(.10, 9, 3))
    c = p.mix(p.step(f, .5), c, "#cf8a55")
    c = p.mix(p.all(p.step(f, .5), p.below(p.add(p.z, p.wob(.05, 9, 3, 1)), 1.905, .003)), c, "#ecd6ac")
    mask = p.line(p.add(p.z, p.m("MULTIPLY", p.x, .33), p.wob(.03, 16, 2, 6)), 2.565, .037)
    c = p.mix(p.all(mask, p.step(f, .5), p.step(p.add(p.x, p.wob(.04, 12)), 1.53, .003), p.below(p.add(p.x, p.wob(.05, 12)), 1.93, .003)), c, "#4d2a2a")
    d = p.add(dome, p.wob(.14, 8, 4, 3))
    c = p.mix(p.step(d, .40), c, "#5a2524")
    c = p.mix(p.step(d, .47), c, "#a8352c")
    c = p.mix(p.all(p.step(d, .47), p.step(p.noise(8, 4, offset=9), .53)), c, "#c34f38")
    c = p.mix(p.all(p.step(d, .62), p.step(p.noise(11, 3, (1, 1, 1), 2), .60)), c, "#e08a58")
    c = p.mix(p.step(p.add(p.x, p.wob(.05, 14, 2)), 2.03, .002), c, "#5c4238")     # horny beak
    # Ink
    c = p.mix(p.all(p.scales(15, .0015, .47), p.below(dome, .4), p.below(face, .5), .72), c, "#3d2226")
    c = p.mix(p.all(p.scales(30, .0012, .42, 2), p.step(face, .5), p.below(dome, .4), .72), c, "#3d2226")
    c = p.mix(p.all(p.scales(24, .0014, .42, 7), p.step(dome, .47), .6), c, "#5a1f20")
    fold = p.m("SINE", p.add(p.m("MULTIPLY", p.x, 58), p.m("MULTIPLY", p.z, 34), p.wob(9, 3, 2)))
    c = p.mix(p.all(p.step(fold, .965), p.step(p.noise(3, 2, offset=12), .56), p.step(p.x, .95), p.below(p.x, 1.45)), c, "#3d2226")
    return p.done(c)


def paint_jaw():
    p = Paint("jaw")
    c = p.tones(p.noise(8, 3), ("#e2c795", "#ecd6ac"), (.47,))
    c = p.mix(p.step(p.add(p.x, p.wob(.05, 14, 2)), 1.985, .002), c, "#5c4238")
    c = p.mix(p.scales(34, .0014, .45), c, "#3d2226")
    return p.done(p.mix(p.all(p.step(p.nz, .55), p.step(p.x, 1.6)), c, "#7c2a33"))


hide, jaw_mat = paint_hide(), paint_jaw()


def horny(name, dark, light):
    p = Paint(name)
    c = p.tones(p.noise(14, 3), (dark, light), (.48,))
    return p.done(p.mix(p.scales(30, .002, .4), c, INK))


bone, claw = horny("bone", "#cdb184", "#ead7ae"), horny("claw", "#3e3230", "#5b4a43")
black, eye_mat, lid_mat, glint = plain("black", INK), plain("eye", "#f2a51e"), plain("lid", "#7a4030"), plain("glint", "#fff6dc")

# ------------------------------------------------------------------ joints
J = {}
for s, y in (("L", 1), ("R", -1)):
    J[s] = dict(hip=(.02, .19 * y, 1.24), knee=(.30, .27 * y, .79), ankle=(-.17, .25 * y, .43), ball=(.02, .25 * y, .075), tip=(.30, .25 * y, .04),
                shoulder=(.93, .235 * y, 1.10), elbow=(.80, .315 * y, .86), wrist=(.99, .30 * y, .70), hand=(1.12, .285 * y, .61))
V = Vector

# ------------------------------------------------------------------ skin
parts = [tube(slab_rows(BODY), seg=32, upright=True)]
parts.append(tube([(.86, 0, 1.26, .24, .30), (1.08, 0, 1.40, .205, .25), (1.26, 0, 1.60, .175, .215), (1.38, 0, 1.80, .158, .19), (1.50, 0, 1.95, .145, .16)], seg=28))
parts.append(tube(slab_rows([(1.40, 2.06, 1.86, .10), (1.50, 2.13, 1.835, .158), (1.62, 2.16, 1.828, .172), (1.74, 2.12, 1.826, .158), (1.85, 2.045, 1.826, .122),
                             (1.95, 1.995, 1.824, .094), (2.04, 1.955, 1.82, .070), (2.11, 1.915, 1.812, .046), (2.145, 1.87, 1.80, .018)]), seg=28, upright=True))
parts += [ball(DOME[0], DOME[1]), ball((1.83, 0, 2.02), (.15, .105, .085), rot=(0, 24, 0))]
for y in (1, -1):
    parts += [ball((1.77, .125 * y, 2.005), (.085, .035, .028), rot=(0, 14, -12 * y)),        # brow
              ball((1.66, .13 * y, 1.89), (.12, .045, .055)), ball((2.05, .045 * y, 1.90), (.05, .025, .03)),
              ball((.06, .25 * y, 1.10), (.30, .17, .38), rot=(0, -25, 0)), ball((.90, .20 * y, 1.13), (.20, .11, .25), rot=(0, 20, 0)),
              ball((-.28, .13 * y, 1.24), (.42, .11, .14), rot=(0, -8, 0))]
small = []      # (object, bone)
for s, y in (("L", 1), ("R", -1)):
    j = {k: V(p) for k, p in J[s].items()}
    parts.append(tube([(*j["hip"], .16, .32), (*j["hip"].lerp(j["knee"], .5), .168, .275), (*j["knee"], .122, .165), (*j["knee"].lerp(j["ankle"], .35), .115, .155),
                       (*j["knee"].lerp(j["ankle"], .75), .072, .086), (*j["ankle"], .066, .074), (*j["ankle"].lerp(j["ball"], .5), .064, .060), (*j["ball"], .082, .058)], seg=20))
    parts.append(tube([(*j["shoulder"], .075, .105), (*j["shoulder"].lerp(j["elbow"], .55), .062, .075), (*j["elbow"], .052, .058), (*j["elbow"].lerp(j["wrist"], .4), .052, .056),
                       (*j["wrist"], .043, .044), (*j["wrist"].lerp(j["hand"], .5), .046, .037), (*j["hand"], .030, .026)], seg=14))
    for a, ln, r in ((0, .27, .050), (25, .215, .043), (-25, .215, .043)):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        b = j["ball"] + V((.0, 0, -.022))
        for q in np.linspace(.12, 1, 6):
            k = 1 + .12 * math.cos(q * 5 * math.pi)
            parts.append(ball(b + d * ln * q + V((0, 0, -.012 * q)), (r * 1.2, r * k, r * (1 - .2 * q) * k), sub=2))
        e = b + d * ln + V((0, 0, .004))
        small.append((horn([e, e + d * .06 + V((0, 0, .006)), e + d * .115 + V((0, 0, -.034))], .030, claw, name="toe_claw"), "toes." + s))
    for a, dz in ((-20, .012), (8, 0), (34, -.006)):
        d = V((.105 * math.cos(math.radians(a * y)), .105 * math.sin(math.radians(a * y)) * .8, -.072 + dz))
        w = j["wrist"].lerp(j["hand"], .45)
        parts += [ball(w + d * .45, .028, sub=2), ball(w + d * .85, .024, sub=2)]
        e = w + d * .95
        small.append((horn([e, e + d * .22, e + d * .42 + V((0, 0, -.018))], .019, claw, seg=6, n=5, name="finger_claw"), "hand." + s))
fine = lambda c: c.x > 1.42 or c.z < .16 or (c.x > .85 and c.z < .85)
skin = fuse(parts, "Pachy_Body", hide, .0125, [(lambda c: not fine(c), 11000), (fine, 13000)])
low = coords(skin)[:, 2].min()
skin.data.transform(Matrix.Translation((0, 0, -low)))

co = coords(skin)
b = np.array(BODY)
top, bot = np.interp(co[:, 0], b[:, 0], b[:, 1]), np.interp(co[:, 0], b[:, 0], b[:, 2])
frac = np.clip((co[:, 2] - bot) / (top - bot), 0, 1.2)
necky = ease(.95, 1.3, co[:, 0])           # up the neck, "back" is the rear edge rather than the top
line = np.interp(co[:, 2], (1.3, 1.45, 1.65, 1.85, 2.0), (.90, 1.08, 1.27, 1.40, 1.50))
frac = frac * (1 - necky) + np.clip(.52 - (co[:, 0] - line) * 2.2, 0, 1.1) * necky
legs = (co[:, 2] < bot + .10) & (co[:, 0] < .75)
frac = np.where(legs, np.maximum(frac, .42 + .10 * ease(.1, .3, np.abs(co[:, 1]))), frac)
flank = ease(.20, .30, np.abs(co[:, 1])) * ease(-.45, -.2, co[:, 0]) * ease(.55, .40, co[:, 0]) * ease(1.35, 1.1, co[:, 2])
frac = np.maximum(frac, .50 * flank)
arms = (co[:, 0] > .70) & (co[:, 0] < 1.25) & (co[:, 2] < 1.02) & (np.abs(co[:, 1]) > .22)
frac = np.where(arms, .5, frac)
set_attr(skin, "p_v", frac)
set_attr(skin, "p_leg", np.where(co[:, 0] < .75, 1 - co[:, 2] / .95, 0) + np.where(arms, np.clip((.86 - co[:, 2]) * 3.4, 0, 1), 0))
set_attr(skin, "p_face", ease(1.42, 1.56, co[:, 0] + (co[:, 2] - 1.95) * .3))
rel = (co - np.array(DOME[0])) / np.array(DOME[1])
set_attr(skin, "p_dome", np.where(co[:, 0] > 1.4, np.clip(.45 + (co[:, 2] - (2.075 - .22 * np.maximum(co[:, 0] - 1.66, 0))) * 5.5, 0, 1) * ease(1.89, 1.80, co[:, 0] + (2.05 - co[:, 2]) * .3), 0))

# ------------------------------------------------------------------ separate head parts
jaw = tube(slab_rows([(1.50, 1.868, 1.79, .09), (1.60, 1.852, 1.752, .122), (1.72, 1.842, 1.745, .112), (1.84, 1.838, 1.760, .087), (1.95, 1.836, 1.772, .066),
                      (2.04, 1.830, 1.778, .046), (2.105, 1.818, 1.79, .022)]), jaw_mat, per=4, seg=20, upright=True, name="jaw")
small.append((jaw, "jaw"))
for y in (1, -1):
    e = V((1.792, .122 * y, 1.972))
    look = V((.42, y, .05)).normalized()
    small += [(ball(e, .040, black, 2), "head"), (ball(e + look * .008, .0355, eye_mat, 3), "head"), (ball(e + look * .0425, (.0145, .0055, .0185), black, 2, rot=(0, 0, -23 * y)), "head"),
              (ball(e + look * .0465 + V((.009, 0, .008)), .006, glint, 1), "head")]
    lid = ball(e + V((0, 0, .004)), .0425, lid_mat, 3, name="lid")
    bm = bmesh.new()
    bm.from_mesh(lid.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=e + V((0, 0, .021)), plane_no=V((.38, 0, 1)).normalized(), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=[q for q in bm.edges if q.is_boundary])
    bm.to_mesh(lid.data)
    bm.free()
    small.append((lid, "head"))
    small.append((ball((2.082, .043 * y, 1.905), (.015, .007, .009), black, 2, rot=(0, 25, 0)), "head"))
# Bony studs: a crown round the dome, longest at the back, plus a few on the snout
for a, r, out, z in ((62, .028, .035, 2.075), (88, .031, .040, 2.055), (114, .036, .055, 2.035), (140, .043, .085, 2.015), (166, .046, .105, 2.005)):
    for y in (1, -1):
        d = V((math.cos(math.radians(a)), y * math.sin(math.radians(a)), 0))
        q = V((1.655 + d.x * .185, d.y * .150, z))
        small.append((horn([q - d * .02, q + d * (out * .5 + .01), q + d * (out + .02) + V((0, 0, .02))], r, bone, seg=7, n=4, name="stud"), "head"))
for a, r in ((102, .020), (127, .024), (153, .027)):
    for y in (1, -1):
        d = V((math.cos(math.radians(a)), y * math.sin(math.radians(a)), 0))
        q = V((1.655 + d.x * .178, d.y * .150, 1.945))
        small.append((horn([q - d * .01, q + d * .022, q + d * .045], r, bone, seg=6, n=3, name="stud"), "head"))
for x, z, yy, r in ((1.925, 2.008, .036, .017), (1.985, 1.980, .028, .015)):
    for y in (1, -1):
        d = V((.25, y * .5, .85)).normalized()
        q = V((x, yy * y, z - .012))
        small.append((horn([q, q + d * .022, q + d * .042], r, bone, seg=6, n=3, name="stud"), "head"))

# ------------------------------------------------------------------ rig
bones = [("hips", (-.12, 0, 1.30), (.18, 0, 1.31), None), ("spine", (.18, 0, 1.31), (.55, 0, 1.30), "hips"), ("chest", (.55, 0, 1.30), (.93, 0, 1.30), "spine"),
         ("neck_01", (.93, 0, 1.30), (1.22, 0, 1.55), "chest"), ("neck_02", (1.22, 0, 1.55), (1.45, 0, 1.90), "neck_01"), ("head", (1.45, 0, 1.92), (2.12, 0, 1.92), "neck_02"),
         ("jaw", (1.54, 0, 1.845), (2.08, 0, 1.80), "head")]
tail = [(-.12, 1.30), (-.52, 1.255), (-.95, 1.27), (-1.40, 1.32), (-1.85, 1.36), (-2.33, 1.385)]
for i in range(5):
    bones.append(("tail_%02d" % (i + 1), (tail[i][0], 0, tail[i][1]), (tail[i + 1][0], 0, tail[i + 1][1]), "tail_%02d" % i if i else "hips"))
for s in "LR":
    j = J[s]
    bones += [("thigh." + s, j["hip"], j["knee"], "hips"), ("shin." + s, j["knee"], j["ankle"], "thigh." + s), ("foot." + s, j["ankle"], j["ball"], "shin." + s), ("toes." + s, j["ball"], j["tip"], "foot." + s),
              ("upper_arm." + s, j["shoulder"], j["elbow"], "chest"), ("forearm." + s, j["elbow"], j["wrist"], "upper_arm." + s), ("hand." + s, j["wrist"], j["hand"], "forearm." + s)]
bones = [(n, warp(V(a)), warp(V(b_)), q) for n, a, b_, q in bones]
rig = Rig("Pachy_Rig", bones, ((.62, 0, 1.675), "chest"))
for s in "LR":
    rig.add_leg(s, "thigh." + s, "shin." + s, "foot." + s, "toes." + s)
freeze(skin, warp)
for o, _ in small:
    freeze(o, warp)
rig.heat(skin, skip=("jaw",))
for o, bone_name in small:
    rig.bind(o, bone_name)
mesh_ob = join([skin] + [o for o, _ in small], "Pachy")
bake(mesh_ob, "pachy", os.path.join(HERE, "textures"), density=lambda c: 1.7 if c.x > 1.42 else 1.25 if c.z < .2 else 1.0)
rig.finish_skin(mesh_ob)

# ------------------------------------------------------------------ clips
sin, cos, tau = math.sin, math.cos, math.tau
STANCE = {"L": (.13, .02, 0), "R": (-.10, -.02, 0)}


def merge(a, b):
    """Add pose b on top of pose a."""
    out = {"loc": tuple(p + q for p, q in zip(a.get("loc", (0, 0, 0)), b.get("loc", (0, 0, 0)))), "rot": dict(a.get("rot", {})), "foot": {s: dict(f) for s, f in a.get("foot", {}).items()}}
    for n, r in b.get("rot", {}).items():
        out["rot"][n] = tuple(p + q for p, q in zip(out["rot"].get(n, (0, 0, 0)), tuple(r) + (0,) * (3 - len(r))))
    for s, f in b.get("foot", {}).items():
        g = out["foot"].setdefault(s, {})
        for k, q in f.items():
            g[k] = tuple(m + n for m, n in zip(g.get(k, (0, 0, 0)), q)) if k in ("pos", "tuck") else g.get(k, 0) + q
    return out


def idle(t):
    a, b = sin(tau * t), sin(tau * 2 * t)
    c = cos(tau * t)
    return {"loc": (0, .012 * a, -.035 - .010 * b),
            "rot": {"hips": (.5 * b, 0, .5 * a), "chest": (.9 * b, 1.0 * a, 0), "neck_01": (-1.0 * b, 2.0 * a, 0), "neck_02": (-1.5 * b, 3.0 * a, 0), "head": (-3 + 1.6 * sin(tau * 2 * t + .8), 5 * a, 2 * c),
                    "tail_01": (.5 * b, 2 * a, 0), "tail_02": (0, 2.5 * sin(tau * t - .5), 0), "tail_03": (-1, 3.5 * sin(tau * t - 1.0), 0), "tail_04": (-1.5, 4 * sin(tau * t - 1.5), 0), "tail_05": (-2, 4 * sin(tau * t - 2.0), 0),
                    "upper_arm.L": (3 * b, 0, 0), "upper_arm.R": (3 * sin(tau * 2 * t + .6), 0, 0), "jaw": (-.8 - .8 * b, 0, 0)},
            "foot": {"L": {"pos": STANCE["L"]}, "R": {"pos": STANCE["R"]}}}


STRIDE, DUTY = .80, .60


def step(t):
    """One foot of the walk: planted and sliding back at ground speed, then swung forward."""
    t %= 1
    if t < DUTY:
        s = t / DUTY
        off = kf(s, (0, 0.0), (.62, 0.0), (1, 34.0))
        return {"pos": (STRIDE * (.5 - s) + .03, 0, 0), "pitch": off, "toe": 0}
    s = (t - DUTY) / (1 - DUTY)
    x = kf(s, (0, -.5), (1, .5))
    return {"pos": (STRIDE * x + .03, 0, .20 * sin(math.pi * s) ** 1.2), "pitch": kf(s, (0, 34.0), (.35, 48.0), (1, 0.0)), "toe": kf(s, (0, 0.0), (.35, 38.0), (.8, -10.0), (1, 0.0))}


def walk(t):
    a, b = sin(tau * t), cos(tau * 2 * t)
    l, r = step(t), step(t + .5)
    l["pos"], r["pos"] = (l["pos"][0], -.05, l["pos"][2]), (r["pos"][0], .05, r["pos"][2])
    return {"loc": (0, .035 * cos(tau * (t - .3)), -.055 + .022 * cos(tau * 2 * (t - .3) + math.pi)),
            "rot": {"hips": (-1 + 1.0 * b, 4 * cos(tau * t), 2.5 * cos(tau * (t - .3))), "spine": (0, -2 * cos(tau * t), 0), "chest": (0, -3 * cos(tau * t), 0),
                    "neck_01": (-4 - 2.0 * b, 1 * cos(tau * t), 0), "neck_02": (-3 - 2.5 * sin(tau * 2 * t), 0, 0), "head": (5 + 3 * sin(tau * 2 * t + .5), 0, 0),
                    **{"tail_%02d" % (i + 1): (1.2 * sin(tau * 2 * t - i * .6), -(2.5 + i) * cos(tau * t - i * .55), 0) for i in range(5)},
                    "upper_arm.L": (-10 * a, 0, 0), "upper_arm.R": (10 * a, 0, 0), "forearm.L": (8 - 5 * a, 0, 0), "forearm.R": (8 + 5 * a, 0, 0), "jaw": (-2, 0, 0)},
            "foot": {"L": l, "R": r}}


def over(fn):
    """A one-shot clip: its motion is laid over the first idle frame."""
    base = idle(0)
    return lambda t: merge(base, fn(t))


def attack(t):
    # wind up, ram at 50%, jolt, recover
    k = lambda *v: kf(t, *zip((0, .27, .40, .50, .60, .74, 1.0), v))
    return {"loc": (k(0, -.24, .02, .46, .33, .12, 0), 0, k(0, -.12, -.15, -.13, -.09, -.04, 0)),
            "rot": {"hips": (k(0, 2, -4, -5, 0, 0, 0),), "spine": (k(0, 1, -2, -2, 1, 0, 0),), "chest": (k(0, 3, -4, -4, 4, 1, 0),),
                    "neck_01": (k(0, 6, -20, -24, -10, -4, 0),), "neck_02": (k(0, -8, -24, -22, -10, -4, 0),), "head": (k(0, -26, -22, -12, 6, 3, 0),),
                    "jaw": (k(0, 1, 1, 1, -12, -5, 0),),
                    **{"tail_%02d" % (i + 1): (k(0, -3, 4, 6, -5, -2, 0), k(0, 3, 0, 0, -2, 1, 0) * (1 + i * .3)) for i in range(5)},
                    "upper_arm.L": (k(0, -14, 26, 32, 4, 2, 0),), "upper_arm.R": (k(0, -14, 26, 32, 4, 2, 0),), "forearm.L": (k(0, 12, 18, 20, 4, 0, 0),), "forearm.R": (k(0, 12, 18, 20, 4, 0, 0),)},
            "foot": {"L": {"pos": (k(0, -.10, .22, .50, .50, .20, 0), 0, k(0, 0, .15, 0, 0, .06, 0))},
                     "R": {"pos": (k(0, -.02, -.02, -.02, -.02, 0, 0), 0, 0), "pitch": k(0, 0, 26, 46, 30, 8, 0)}}}


def shoot(t):
    # brace, fire at 30%, kicked back, settle
    k = lambda *v: kf(t, *zip((0, .20, .30, .40, .62, 1.0), v))
    return {"loc": (k(0, .03, .03, -.12, -.05, 0), 0, k(0, -.07, -.075, -.11, -.05, 0)),
            "rot": {"hips": (k(0, -2, -2, 5, 2, 0),), "chest": (k(0, -3, -3, 6, 2, 0),), "neck_01": (k(0, -9, -9, -16, -5, 0),), "neck_02": (k(0, -7, -7, -12, -4, 0),), "head": (k(0, 10, 10, 2, 5, 0),),
                    **{"tail_%02d" % (i + 1): (k(0, -1, -1, 5 + i, -2, 0),) for i in range(5)},
                    "upper_arm.L": (k(0, 6, 6, -14, -3, 0),), "upper_arm.R": (k(0, 6, 6, -14, -3, 0),), "jaw": (k(0, 1, 1, -7, -2, 0),)}}


def hit(t):
    k = lambda *v: kf(t, *zip((0, .22, .50, 1.0), v))
    return {"loc": (k(0, -.13, -.05, 0), k(0, -.03, -.01, 0), k(0, -.06, -.03, 0)),
            "rot": {"hips": (k(0, 5, 1, 0), k(0, -4, 1, 0), k(0, 5, -1, 0)), "chest": (k(0, 6, -1, 0), k(0, -6, 2, 0)), "neck_01": (k(0, 10, -4, 0), k(0, -9, 3, 0)), "neck_02": (k(0, 8, -5, 0), k(0, -10, 4, 0)),
                    "head": (k(0, 14, -4, 0), k(0, -12, 5, 0), k(0, 12, -3, 0)), "jaw": (k(0, -19, -7, 0),),
                    **{"tail_%02d" % (i + 1): (k(0, 5, -2, 0), k(0, 7, -3, 0)) for i in range(5)},
                    "upper_arm.L": (k(0, 22, 4, 0),), "upper_arm.R": (k(0, 22, 4, 0),)}}


FLOOR = {}


def death(t, drop=True):
    # stagger, legs give way, roll onto the right side, one bounce, still
    k = lambda *v: kf(t, *zip((0, .15, .34, .56, .66, .80, 1.0), v))
    roll = k(0, -4, 14, 84, 79, 82, 82)
    limp = kf(t, (.24, 0.0), (.44, 1.0))
    pose = {"loc": (k(0, -.10, -.06, -.02, 0, 0, 0), k(0, .02, -.05, -.38, -.40, -.40, -.40), 0),
            "rot": {"hips": (k(0, 6, -4, 0, 0, 0, 0), k(0, 0, 3, 8, 8, 8, 8), roll), "chest": (k(0, 6, -5, -3, -3, -3, -3), k(0, 4, 2, 5, 4, 4, 4), k(0, 0, 2, 3, 3, 3, 3)),
                    "neck_01": (k(0, 14, 4, -24, -20, -22, -22), k(0, 5, 4, -5, -4, -5, -5)), "neck_02": (k(0, 12, 2, -26, -22, -24, -24), k(0, 6, 5, -8, -5, -7, -7)),
                    "head": (k(0, 14, -8, -6, 0, -2, -2), k(0, 6, 4, -10, -4, -8, -8)), "jaw": (k(0, -18, -12, -20, -13, -14, -14),),
                    **{"tail_%02d" % (i + 1): (k(0, -3, 3, 3, 2, 2, 2), k(0, 5, -4, 1, 5, 4, 4)) for i in range(5)},
                    "upper_arm.L": (k(0, 15, 25, 35, 28, 30, 30), 0, k(0, 0, 0, -18, -10, -14, -14)), "upper_arm.R": (k(0, 15, 20, 24, 20, 22, 22),)},
            "foot": {"L": {"pos": (k(0, 0, .05, .05, .05, .05, .05), 0, 0), "limp": limp, "tuck": (.10, 0, .30), "hang": k(0, 0, 0, 22, 14, 17, 17), "toe": 24 * limp},
                     "R": {"pos": (0, 0, 0), "pitch": k(0, 0, 20, 20, 20, 20, 20), "limp": limp, "tuck": (-.05, 0, .22), "hang": k(0, 0, 0, -8, -5, -6, -6), "toe": 24 * limp}}}
    pose = merge(idle(0), pose)
    if drop:
        # Lower the body until it rests on the ground, plus the small bounce
        key = round(t, 5)
        if key not in FLOOR:
            z = kf(t, (0, 0.0), (.15, -.04), (.30, -.22))
            pose["loc"] = (pose["loc"][0], pose["loc"][1], pose["loc"][2] + z)
            low = rig.posed(mesh_ob, pose)[:, 2].min()
            FLOOR[key] = z - low * float(ease(.14, .24, t))
            pose["loc"] = (pose["loc"][0], pose["loc"][1], pose["loc"][2] - z)
        pose["loc"] = (pose["loc"][0], pose["loc"][1], pose["loc"][2] + FLOOR[key] + kf(t, (.56, 0.0), (.62, .035), (.70, 0.0)))
    return pose


rig.clip("idle", 3.0, idle, loop=True)
rig.clip("walk", 1.0, walk, loop=True)
rig.missed = 0
rig.clip("attack", 1.2, over(attack))
print("KIT attack: feet pulled short by %.3f m" % rig.missed)
rig.clip("shoot", .8, over(shoot))
rig.clip("hit", .5, over(hit))
rig.clip("death", 2.0, death)
export(rig, mesh_ob, os.path.join(HERE, "pachy.blend"), os.path.join(os.path.dirname(HERE), "pachy.glb"))
