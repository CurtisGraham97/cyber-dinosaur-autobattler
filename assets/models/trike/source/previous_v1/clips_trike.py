"""Triceratops clips. The attack is a gore: head down, a short lunge, and the horns ripped upward at the halfway frame."""
from biped_clips import *
import spec_trike as C
U = 1.75
CLIPS = [("idle", 96, True), ("walk", 36, True), ("attack", 36, False), ("shoot", 26, False), ("hit", 18, False), ("death", 68, False)]
ground = settle
LIMBS = (("ctrl_foot_L", 0), ("ctrl_hand_L", .25), ("ctrl_foot_R", .5), ("ctrl_hand_R", .75))      # lateral sequence walk
REST = [14, 2, -30, -25, 14, 16, 4]      # from tune_trike.py: neck_1, neck_2 and head yaw, head roll, tail yaw, extra roll of the fallen body, head pitch
def base(P): pass
def lie(P, q, k): P.add("neck_1", y=q[0] * k); P.add("neck_2", y=q[1] * k); P.add("head", y=q[2] * k, r=q[3] * k, p=q[6] * k); P.add("root", r=q[5] * k); [P.add("tail_%d" % i, y=q[4] / 3 * k) for i in range(1, 7)]
def clip(name, P, t, sec):
    if name == "idle":
        idle(P, t, U * .8, look=5); q = ease(t, ((.55, 0), (.62, 1), (.7, 1), (.8, 0))); P.add("neck_1", p=3 * q); P.add("head", p=5 * q)
    if name == "walk":
        duty, stride = .64, .92
        for n, lead in LIMBS:
            p = (t - lead) % 1; front = "hand" in n
            if p < duty: x = stride * (.5 - p / duty); z = pit = 0
            else: u = (p - duty) / (1 - duty); v = -stride / duty * (1 - duty); x = -stride / 2 + stride * u * u * (3 - 2 * u) + v * (u * (1 - u) ** 2 - u * u * (1 - u)); z = .19 * math.sin(pi * u) ** .75; pit = 22 * math.sin(pi * u) ** 1.5
            P.add(n, p=pit, m=(x + (.02 if front else .04), 0, z)); w = n.replace("ctrl_foot", "ctrl_heel").replace("ctrl_hand", "ctrl_wrist"); P.add(w, p=14 * ease(p, ((duty * .95, 0), (duty + .12, 1), (duty + .28, 0))))
        a = TWO * t; P.add("hips", m=(0, .03 * math.sin(a), -.07 + .014 * math.cos(2 * a)), r=1.6 * math.sin(a), y=2 * math.cos(a)); P.add("spine_2", y=-2 * math.cos(a), r=-.8 * math.sin(a)); P.add("chest", y=-2 * math.cos(a), r=-1.2 * math.sin(a))
        c = math.sin(2 * a + .6); P.add("neck_1", p=1.6 * c, y=1.2 * math.cos(a)); P.add("head", p=-2.4 * c); tail(P, t, 5, .4)
    if name == "attack":
        c = ease(t, ((0, 0), (.3, 1), (.38, 1), (.5, 0))); a = ease(t, ((.34, 0), (.5, 1), (.58, 1), (.92, 0))); up = ease(t, ((.4, 0), (.5, .72), (.58, 1), (.68, .85), (.94, 0))); shk = math.sin((t - .5) * 44) * ease(t, ((.5, 0), (.54, 1), (.68, 0)))
        P.add("hips", m=(-.2 * c + .4 * a, 0, -.09 * c - .06 * a), p=1 * c - 4 * up); P.add("chest", p=1 * c - 4 * up); P.add("neck_1", p=3 * c - 7 * up); P.add("neck_2", p=3 * c - 6 * up); P.add("neck_3", p=1 * c - 3 * up); P.add("head", p=10 * c - 12 * up, r=4 * shk, y=3 * shk); P.add("jaw", p=16 * up)
        for s, k in both():      # the front feet step in with the lunge, one just after the other, then step back
            d = .02 if k > 0 else -.02; on = ease(t, ((.32 + d, 0), (.46 + d, 1), (.7 + d, 1), (.86 + d, 0))); hop = ease(t, ((.32 + d, 0), (.39 + d, 1), (.46 + d, 0))) + ease(t, ((.7 + d, 0), (.78 + d, 1), (.86 + d, 0)))
            P.add("ctrl_hand_" + s, m=(.42 * on, 0, .15 * hop), p=14 * hop)
        for i in range(1, 7): P.add("tail_%d" % i, p=1.5 * c + 1.8 * up, y=1.2 * shk)
    if name == "shoot": shoot(P, t, U, .8)
    if name == "hit": hit(P, t, U * .8)
    if name == "death":
        death(P, t, U, travel=.5, roll=82); k = ease(t, ((.12, 0), (.45, 1))); lim = ease(t, ((.35, 0), (.78, 1)))
        for s, q in both(): lo = q < 0; P.add("ctrl_hand_" + s, p=30 * lim, m=((-.12 if lo else -.3) * lim, 0, (.1 if lo else .05) * lim)); P.add("ctrl_wrist_" + s, p=20 * lim)
        lie(P, REST, ease(t, ((.28, 0), (.62, 1))))
def materials(img, inked): return dict(C.FLAT_MATS) | {"M_Hide": (inked("trike_colour.png", "trike_ink.png", .6, "trike_game_colour"), img("trike_normal.png", True), False)}
