"""Brachiosaurus skeleton layout and clips, read by quad_rig.py. Joints are picture pixels (px, py, y)."""
take(os.path.join(os.path.dirname(LAYOUT), "build_brachio.py"), {"K", "W", "Pair", "body", "SK_LIP", "JW_LIP"})
LOFT = body; NAME, PREFIX, BODY = "Brachiosaurus", "brachio", "Brachiosaurus_Body"; LEN, YK, HEADSIZE = 22, 1, 1.05
SHIFT = 455 - 352      # moves the hips over the origin
SPINE = [("hips", (345, 325), (405, 325)), ("spine_1", (405, 325), (455, 322)), ("spine_2", (455, 322), (510, 308)), ("chest", (510, 308), (588, 278))]
NK = [(588, 278), (625, 254), (665, 222), (706, 176.5), (743, 124), (781, 83), (812, 68), (836, 64)]
TL = [(325, 334), (275, 338), (225, 343), (170, 349), (118, 354), (75, 362), (40, 376), (16, 403), (19.5, 427)]
HEAD_END, JAW, MOUNT, PIVOT = (883, 70), ((843, 68), (880, 83)), ("spine_2", (490, 210)), (430, 330)
LEGS = {"hind_" + t: (("thigh_" + t, "shin_" + t, "foot_" + t), [(352, 300, s * 38), (379, 410, s * 44), (384, 505, s * 42), (414, 540, s * 42)], None) for t, s in (("R", -1), ("L", 1))}
LEGS.update({"fore_" + t: (("upper_arm_" + t, "forearm_" + t, "hand_" + t), [(549, 285, s * 44), (520, 420, s * 48), (524, 502, s * 48), (542, 540, s * 48)], (528, 228, s * 26)) for t, s in (("R", -1), ("L", 1))})
FADE = {False: (285, 400, 430), True: (290, 385, 430)}      # hind / fore: leg weight starts, is full, and is certain below the belly
RIGID = {}; FLAT = {"EyeRim": ("0a0709", .4), "Pupil": ("0a0709", .4), "Eyeball": ("ffb21f", .4), "ToeNail": ("d9ad78",)}
def head_mask(px, py, yy): return ramp(834, 846, px) * (py < 100)
def jaw_mask(px, py, yy):
    lip = (np.interp(px, *zip(*SK_LIP)) + np.interp(px, *zip(*JW_LIP))) / 2; return ramp(-1, 1, (py - lip) / (.35 + 5 * (1 - ramp(846, 856, px)))) * ramp(834, 852, px) * (py < 100)
# where the legs end up, relative to the body, once it lies on its right side
LIE = {"hind_R": Vector((-.5, .1, .7)), "hind_L": Vector((.5, -1.3, .9)), "fore_R": Vector((.7, .1, .7)), "fore_L": Vector((-.5, -1.4, .9))}

NECK, TAIL = ["neck_%d" % i for i in range(1, 8)], ["tail_%d" % i for i in range(1, 9)]; TAU = 2 * math.pi
def idle(P, u):
    a = TAU * u; P.body(z=-.10 + .035 * math.sin(a), pitch=.25 * math.sin(a)); P.turn("chest", pitch=.5 * math.sin(a - .4))
    P.each(NECK, pitch=lambda i: .55 * math.sin(a - .5 - .35 * i), yaw=lambda i: 1.1 * math.sin(a - .3 * i)); P.turn("head", pitch=1.6 * math.sin(a - 3), yaw=2 * math.sin(a - 2.2)); P.turn("jaw", pitch=.8 + .8 * math.sin(a - 1))
    P.each(TAIL, yaw=lambda i: 2.4 * math.sin(a - .45 * i), pitch=lambda i: .5 * math.sin(a - .4 * i))
STRIDE, DUTY = 2.9, .66      # metres covered in one cycle; share of it each foot is on the ground
def walk(P, u):
    a = TAU * u; P.body(z=-.24 + .04 * math.cos(2 * a), y=.10 * math.sin(a), roll=1.0 * math.sin(a), yaw=1.0 * math.cos(a), pitch=.5 * math.sin(2 * a))
    for leg, ph in (("hind_L", 0), ("fore_L", .25), ("hind_R", .5), ("fore_R", .75)):
        q = (u + ph) % 1; half = STRIDE * DUTY / 2; hind = leg[0] == "h"; fw = -.35 if hind else 0
        if q < DUTY: r = q / DUTY; P.foot(leg, x=half - STRIDE * q + fw, pitch=-(20 if hind else 16) * ramp(.72, 1, r))
        else: r = (q - DUTY) / (1 - DUTY); P.foot(leg, x=fw - half + 2 * half * float(ramp(0, 1, r)), lift=(.42 if hind else .6) * math.sin(math.pi * r) ** 1.2, pitch=keys(r, (0, -20 if hind else -16), (.3, -26 if hind else -44), (.8, -4), (1, 0)))
        if not hind: P.turn("shoulder_" + leg[-1], pitch=5 * math.cos(TAU * (q + .17)))
    P.turn("spine_1", yaw=-1 * math.cos(a)); P.turn("chest", yaw=-1.2 * math.cos(a), roll=-1.2 * math.sin(a))
    P.each(NECK, pitch=lambda i: -1.5 + .9 * math.sin(2 * a - .4 * i), yaw=lambda i: .9 * math.sin(a - .4 * i)); P.turn("head", pitch=6 - 2.5 * math.sin(2 * a - 2.2))
    P.each(TAIL, yaw=lambda i: 3.2 * math.sin(a - .5 * i), pitch=lambda i: .7 * math.sin(2 * a - .5 * i))
def attack(P, u):      # rears the neck back, then sweeps it down and across; the head crosses dead ahead at 50%
    idle(P, 0)
    def at(d): return min(max(u - d, 0), 1)
    P.body(x=keys(u, (0, 0), (.3, -.35), (.5, .35), (.62, .3), (1, 0)), z=keys(u, (0, 0), (.3, -.02), (.5, -.35), (.65, -.25), (1, 0)), pitch=keys(u, (0, 0), (.3, 2.5), (.5, -3.5), (.65, -2), (1, 0)), yaw=keys(u, (0, 0), (.3, 3), (.62, -3), (1, 0)))
    for i, n in enumerate(NECK):
        l = .012 * i; P.turn(n, pitch=keys(at(l), (0, 0), (.28, 5 - i * 1.6), (.48 - l, -15 + i * 1.1), (.6, -12 + i), (.94 - l, 0)), yaw=keys(at(l), (0, 0), (.28, 8), (.5 - l, 0), (.63 - l, -8), (.94 - l, 0)))
    P.turn("head", pitch=keys(u, (0, 0), (.3, -12), (.5, 34), (.64, 24), (1, 0)), yaw=keys(u, (0, 0), (.3, 6), (.5, 0), (.64, -10), (1, 0))); P.turn("jaw", pitch=keys(u, (0, 0), (.36, -4), (.47, -16), (.54, 1), (1, 0)))
    P.each(TAIL, yaw=lambda i: keys(at(.015 * i), (0, 0), (.3, 5), (.6, -7), (.88, 0)), pitch=lambda i: keys(at(.015 * i), (0, 0), (.5, 2.5), (.88, 0)))
def shoot(P, u):      # weapon fires at 30%
    idle(P, 0); r = [(0, 0), (.24, .25), (.3, .3), (.42, 1), (.62, .35), (1, 0)]; k = keys(u, *r)
    P.body(x=-.42 * k, z=keys(u, (0, 0), (.25, -.16), (.42, -.34), (1, 0)), pitch=2.2 * k); P.turn("spine_2", pitch=1.2 * k)
    P.each(NECK, pitch=lambda i: keys(u - .02 * i, (0, 0), (.24, -1.6), (.3, -1.6), (.44, 3.4), (.64, -.8), (.87, 0))); P.turn("head", pitch=keys(u, (0, 0), (.25, 5), (.46, -9), (.7, 2), (1, 0)))
    P.each(TAIL, pitch=lambda i: keys(u - .02 * i, (0, 0), (.3, 0), (.46, -3), (.85, 0)))
def hit(P, u):
    idle(P, 0); k = keys(u, (0, 0), (.22, 1), (.5, .35), (1, 0)); P.body(x=-.3 * k, y=.14 * k, z=-.22 * k, roll=-2.4 * k, pitch=1.5 * k); P.turn("chest", yaw=3 * k)
    P.each(NECK, pitch=lambda i: keys(u - .025 * i, (0, 0), (.2, 4.5 - .9 * i), (.5, -1), (.82, 0)), yaw=lambda i: keys(u - .025 * i, (0, 0), (.22, 5), (.55, -1), (.82, 0))); P.turn("head", pitch=-10 * k, yaw=8 * k, roll=6 * k); P.turn("jaw", pitch=-13 * k)
    P.each(TAIL, yaw=lambda i: keys(u - .025 * i, (0, 0), (.25, -5), (.55, 2), (.8, 0)))
def death(P, u):      # knees buckle, topples onto its right side, neck and tail follow
    idle(P, 0); fall = keys(u, (.26, 0), (.45, .28), (.66, .97), (.73, .93), (.8, 1)); P.attach = keys(u, (.3, 0), (.6, 1)); P.ground = keys(u, (.42, 0), (.62, 1))
    P.body(y=.6 * fall, z=keys(u, (0, 0), (.3, -1.5), (.45, -2.6), (.66, -5.4)), roll=86 * fall, pitch=keys(u, (0, 0), (.25, -4), (.6, 0)))
    P.each(NECK, pitch=lambda i: keys(u - .012 * i, (0, 0), (.16, 5), (.4, -6), (.7, -3 - .6 * i)), yaw=lambda i: keys(u - .02 * i, (.3, 0), (.52, 7), (.74, (-13, -7, 0, 4, 6, 5, 4)[i]), (.79, (-11, -6, 0, 4, 6, 5, 4)[i]), (.86, (-13, -7, 0, 4, 6, 5, 4)[i])))
    P.turn("head", pitch=keys(u, (0, 0), (.2, 10), (.6, -6), (.85, 2)), yaw=keys(u, (.4, 0), (.8, 4))); P.turn("jaw", pitch=keys(u, (0, 0), (.2, -16), (.6, -6), (.9, -8)))
    P.each(TAIL, yaw=lambda i: keys(u - .02 * i, (.3, 0), (.5, -5), (.76, (12, 6, 5, -1, -5, -6, -4, 0)[i])), pitch=lambda i: keys(u, (0, 0), (.3, 2), (.8, 0)))
CLIPS = {"idle": (3.0, True, idle), "walk": (1.6, True, walk), "attack": (1.4, False, attack), "shoot": (.8, False, shoot), "hit": (.6, False, hit), "death": (2.4, False, death)}
