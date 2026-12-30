"""Triceratops skeleton layout and clips, read by quad_rig.py. Joints are picture pixels (px, py, y)."""
take(os.path.join(os.path.dirname(LAYOUT), "build_trike.py"), {"K", "W", "Pair", "body"})
LOFT = body; NAME, PREFIX, BODY = "Triceratops", "trike", "Triceratops_Body"; LEN, YK, HEADSIZE = 9.5, 3, .9
SHIFT = 0
SPINE = [("hips", (950, 645), (1090, 640)), ("spine_1", (1090, 640), (1220, 635)), ("spine_2", (1220, 635), (1370, 645)), ("chest", (1370, 645), (1590, 690))]
NK = [(1590, 690), (1715, 722), (1845, 742)]
TL = [(920, 655), (825, 695), (725, 748), (625, 812), (515, 868), (400, 887), (290, 878), (205, 838), (149, 794)]
HEAD_END, JAW, MOUNT, PIVOT = (2090, 1000), ((1925, 878), (2036, 1056)), ("spine_2", (1290, 421)), (1230, 680)
LEGS = {"hind_" + t: (("thigh_" + t, "shin_" + t, "foot_" + t), [(1000, 645, s * 132), (1085, 890, s * 148), (930, 1140, s * 143), (1030, 1240, s * 143)], None) for t, s in (("R", -1), ("L", 1))}
LEGS.update({"fore_" + t: (("upper_arm_" + t, "forearm_" + t, "hand_" + t), [(1572, 790, s * 142), (1402, 968, s * 167), (1440, 1185, s * 157), (1500, 1240, s * 156)], (1500, 590, s * 100)) for t, s in (("R", -1), ("L", 1))})
FADE = {False: (640, 880, 1030), True: (680, 900, 1040)}      # hind / fore: leg weight starts, is full, and is certain below the belly
SOLID = {False: (1140, 1185), True: (1175, 1210)}      # below this the foot moves as one piece
RIGID = {}; FLAT = {"EyeRim": ("0a0709", .4), "Pupil": ("0a0709", .4), "Eyeball": ("f0c22a", .4), "ToeNail": ("9a968d",), "Stud": ("4d4a40",), "StudPale": ("bdb9ac",)}
def head_mask(px, py, yy): return ramp(-.02, .07, attr("headpart")) * (px > 1600)
LIP = ((1860, 884), (1945, 867), (1983, 876), (1998, 902), (2001, 940), (2016, 985), (2040, 1020), (2052, 1048), (2060, 1066))      # line of the mouth
def jaw_mask(px, py, yy): return ramp(-6, 8, py - np.interp(px, *zip(*LIP))) * ramp(1865, 1950, px) * (1 - ramp(1062, 1070, py)) * (px < 2060) * ramp(.0, .06, attr("headpart"))
# where the legs end up, relative to the body, once it lies on its right side
LIE = {"hind_R": Vector((-.25, .05, .3)), "hind_L": Vector((.25, -.5, .42)), "fore_R": Vector((.3, .05, .3)), "fore_L": Vector((-.2, -.55, .42))}

NECK, TAIL = ["neck_1", "neck_2"], ["tail_%d" % i for i in range(1, 9)]; TAU = 2 * math.pi
def idle(P, u):
    a = TAU * u; P.body(z=-.045 + .018 * math.sin(a), pitch=.3 * math.sin(a)); P.turn("chest", pitch=.6 * math.sin(a - .4))
    P.each(NECK, pitch=lambda i: 1.0 * math.sin(a - .6 - .5 * i), yaw=lambda i: 1.3 * math.sin(a - .4 * i)); P.turn("head", pitch=1.4 * math.sin(a - 1.8), yaw=1.8 * math.sin(a - 1.2), roll=1.2 * math.sin(a - .8)); P.turn("jaw", pitch=-.8 + .8 * math.sin(a - 1))
    P.each(TAIL, yaw=lambda i: 2.8 * math.sin(a - .45 * i), pitch=lambda i: .6 * math.sin(a - .4 * i))
STRIDE, DUTY = 1.9, .64      # metres covered in one cycle; share of it each foot is on the ground
def walk(P, u):
    a = TAU * u; P.body(z=-.115 + .022 * math.cos(2 * a), y=.05 * math.sin(a), roll=1.6 * math.sin(a), yaw=1.6 * math.cos(a), pitch=.8 * math.sin(2 * a))
    for leg, ph in (("hind_L", 0), ("fore_L", .25), ("hind_R", .5), ("fore_R", .75)):
        q = (u + ph) % 1; half = STRIDE * DUTY / 2; hind = leg[0] == "h"; fw = .1 if hind else .2
        if q < DUTY: r = q / DUTY; P.foot(leg, x=half - STRIDE * q + fw, pitch=-(22 if hind else 18) * ramp(.72, 1, r))
        else: r = (q - DUTY) / (1 - DUTY); P.foot(leg, x=fw - half + 2 * half * float(ramp(0, 1, r)), lift=(.24 if hind else .26) * math.sin(math.pi * r) ** 1.2, pitch=keys(r, (0, -22 if hind else -18), (.3, -28 if hind else -42), (.8, -4), (1, 0)))
        if not hind: P.turn("shoulder_" + leg[-1], pitch=5 * math.cos(TAU * (q + .17)))
    P.turn("spine_1", yaw=-1.4 * math.cos(a)); P.turn("chest", yaw=-1.6 * math.cos(a), roll=-1.6 * math.sin(a))
    P.each(NECK, pitch=lambda i: 1 + 1.6 * math.sin(2 * a - .5 * i), yaw=lambda i: 1.2 * math.sin(a - .4 * i)); P.turn("head", pitch=1 - 2 * math.sin(2 * a - 1.4), roll=1.4 * math.sin(a))
    P.each(TAIL, yaw=lambda i: 4 * math.sin(a - .5 * i), pitch=lambda i: .9 * math.sin(2 * a - .5 * i))
def attack(P, u):      # draws back with horns levelled, drives forward and hooks them upward; contact at 50%
    idle(P, 0)
    P.body(x=keys(u, (0, 0), (.32, -.34), (.5, .42), (.62, .4), (1, 0)), z=keys(u, (0, 0), (.32, -.12), (.5, -.16), (.64, -.1), (1, 0)), pitch=keys(u, (0, 0), (.32, -2.5), (.5, 1), (.62, 5), (1, 0)))
    P.turn("chest", pitch=keys(u, (0, 0), (.32, -1.5), (.5, 1), (.62, 4), (1, 0))); P.each(NECK, pitch=lambda i: keys(u, (0, 0), (.32, -2), (.42, -2), (.5, 3), (.62, 14), (1, 0)), yaw=lambda i: keys(u, (0, 0), (.32, 3), (.5, 0), (.64, -4), (1, 0)))
    P.turn("head", pitch=keys(u, (0, 0), (.32, -5), (.42, -5), (.5, 3), (.62, 18), (1, 0)), roll=keys(u, (0, 0), (.32, 5), (.62, -8), (1, 0))); P.turn("jaw", pitch=keys(u, (0, 0), (.4, 0), (.6, -2), (1, 0)))
    P.each(TAIL, pitch=lambda i: keys(u - .012 * i, (0, 0), (.32, 4), (.55, -3), (.88, 0)), yaw=lambda i: keys(u - .015 * i, (0, 0), (.32, 5), (.6, -6), (.88, 0)))
def shoot(P, u):      # weapon fires at 30%
    idle(P, 0); k = keys(u, (0, 0), (.24, .2), (.3, .25), (.42, 1), (.62, .35), (1, 0))
    P.body(x=-.24 * k, z=keys(u, (0, 0), (.25, -.1), (.42, -.2), (1, 0)), pitch=2.6 * k); P.turn("spine_2", pitch=1.4 * k)
    P.each(NECK, pitch=lambda i: keys(u - .02 * i, (0, 0), (.24, -4), (.3, -4), (.44, 6), (.64, -1.5), (.95, 0))); P.turn("head", pitch=keys(u, (0, 0), (.25, -3), (.46, 6), (.7, -1), (1, 0)))
    P.each(TAIL, pitch=lambda i: keys(u - .02 * i, (0, 0), (.3, 0), (.46, -4), (.85, 0)))
def hit(P, u):
    idle(P, 0); k = keys(u, (0, 0), (.22, 1), (.5, .35), (1, 0)); P.body(x=-.2 * k, y=.08 * k, z=-.11 * k, roll=-3 * k, pitch=2 * k); P.turn("chest", yaw=3 * k)
    P.each(NECK, pitch=lambda i: keys(u - .03 * i, (0, 0), (.2, 7), (.5, -2), (.95, 0)), yaw=lambda i: keys(u - .03 * i, (0, 0), (.22, 7), (.55, -1), (.95, 0))); P.turn("head", pitch=6 * k, yaw=8 * k, roll=9 * k); P.turn("jaw", pitch=-2 * k)
    P.each(TAIL, yaw=lambda i: keys(u - .025 * i, (0, 0), (.25, -6), (.55, 2), (.8, 0)))
def death(P, u):      # knees buckle, topples onto its right side, head and tail follow
    idle(P, 0); fall = keys(u, (.26, 0), (.45, .28), (.66, .97), (.73, .93), (.8, 1)); P.attach = keys(u, (.3, 0), (.6, 1)); P.ground = keys(u, (.42, 0), (.62, 1))
    P.body(y=.3 * fall, z=keys(u, (0, 0), (.3, -.62), (.45, -.95), (.66, -1.6)), roll=84 * fall, pitch=keys(u, (0, 0), (.25, -5), (.6, 0)))
    P.each(NECK, pitch=lambda i: keys(u, (0, 0), (.18, 7), (.34, 11), (.5, 10), (.75, 3)), yaw=lambda i: keys(u - .02 * i, (.3, 0), (.52, 6), (.72, 0), (.78, 2), (.86, 0))); P.turn("head", pitch=keys(u, (0, 0), (.2, 8), (.36, 13), (.5, 10), (.85, 4)), yaw=keys(u, (.4, 0), (.8, 0)), roll=keys(u, (.5, 0), (.8, 3))); P.turn("jaw", pitch=keys(u, (0, 0), (.2, -2), (.6, -1), (.9, -1.5)))
    P.each(TAIL, yaw=lambda i: keys(u - .02 * i, (.3, 0), (.5, -6), (.76, (8, 7, 5, 3, 0, -3, -4, -3)[i])), pitch=lambda i: keys(u, (0, 0), (.3, 3), (.8, 0)))
CLIPS = {"idle": (2.8, True, idle), "walk": (1.2, True, walk), "attack": (1.1, False, attack), "shoot": (.8, False, shoot), "hit": (.5, False, hit), "death": (2.2, False, death)}
