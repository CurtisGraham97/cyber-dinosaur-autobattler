"""Utahraptor clips."""
from biped_clips import *
U = 1.4
CLIPS = [("idle", 90, True), ("walk", 24, True), ("attack", 36, False), ("shoot", 24, False), ("hit", 18, False), ("death", 60, False)]
ground = settle
def base(P):      # wings carried half folded so they stay clear of the neighbours
    for s, k in both(): P.add("arm_" + s, p=3, y=-k * 13); P.add("forearm_" + s, p=6, y=-k * 5); P.add("hand_" + s, p=8)
def clip(name, P, t, sec):
    if name == "idle":
        idle(P, t, U)
        for s, k in both(): q = ease((t + (0 if k > 0 else .45)) % 1, ((.1, 0), (.14, 1), (.18, 0), (.22, 1), (.27, 0))); P.add("sickle_1_" + s, p=7 * q); P.add("sickle_2_" + s, p=16 * q)      # taps the killing claw
    if name == "walk":
        walk(P, t, U, stride=.92, lift=.24, lean=4)
        for s, k in both(): w = math.sin(TWO * t + (0 if k > 0 else pi)); P.add("arm_" + s, p=-4 + 5 * w, y=-k * 3); P.add("forearm_" + s, p=4 * w); P.add("hand_" + s, p=3 * w)
    if name == "attack":      # coil, leap, rake with both sickle claws at the halfway frame, land, recover
        c = ease(t, ((0, 0), (.24, 1), (.36, 0))); a = ease(t, ((.26, 0), (.5, 1), (.56, 1), (.76, 0))); l = ease(t, ((.66, 0), (.79, 1), (1, 0))); k_ = ease(t, ((.3, 0), (.44, -.6), (.5, 1), (.6, 1), (.76, 0)))
        P.add("root", m=(.55 * a, 0, .5 * a)); P.add("hips", m=(-.12 * c, 0, -.27 * c - .17 * l), p=9 * c - 27 * a + 6 * l); P.add("neck_1", p=-12 * c + 12 * a - 4 * l); P.add("neck_2", p=-8 * c + 13 * a); P.add("head", p=11 * c + 15 * a - 2 * l); P.add("jaw", p=8 * c + 28 * a)
        for s, k in both():
            P.add("ctrl_foot_" + s, p=-34 * a, m=((.55 if k > 0 else .38) * a, k * .05 * a, (.36 if k > 0 else .22) * a)); P.add("ctrl_toes_" + s, p=20 * a); P.add("sickle_1_" + s, p=-15 * c + 22 * k_); P.add("sickle_2_" + s, p=-20 * c + 34 * k_)
            P.add("arm_" + s, p=-7 * c - 24 * a - 6 * l, y=k * 32 * a - k * 4 * c, r=k * 16 * a); P.add("forearm_" + s, p=-6 * c - 22 * a, y=k * 16 * a); P.add("hand_" + s, p=-24 * a)
        for i in range(1, 7): P.add("tail_%d" % i, p=2 * c + 6.5 * a + 1 * l)
    if name == "shoot": shoot(P, t, U)
    if name == "hit": hit(P, t, U)
    if name == "death":
        death(P, t, U); q = ease(t, ((.25, 0), (.6, 1)))
        P.add("arm_R", p=20 * q, y=6 * q, r=28 * q); P.add("forearm_R", p=-15 * q, y=1 * q); P.add("hand_R", p=-9 * q)      # from tune_death.py; P.add("arm_L", p=16 * q, y=-6 * q, r=-22 * q); P.add("forearm_L", p=10 * q)
def materials(img, inked):
    c = inked("utahraptor_colour.png", "utahraptor_ink.png", .7, "raptor_game_colour"); f = inked("utahraptor_feather_colour.png", "utahraptor_feather_ink.png", .7, "raptor_game_feathers")
    return {"M_Hide": (c, img("utahraptor_normal.png", True), False), "M_Tuft": (c, None, True), "M_Feather": (f, None, True), "M_Claw": ("#352d36", None, False), "M_Eye": ("#ffc062", None, False), "M_Black": ("#0a0709", None, False), "M_Lid": ("#3d2a22", None, False), "M_Mouth": ("#8f2734", None, True), "M_Tongue": ("#b4495a", None, False), "M_Tooth": ("#efe0b4", None, False)}
