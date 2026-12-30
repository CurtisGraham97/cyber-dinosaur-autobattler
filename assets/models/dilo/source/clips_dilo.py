"""Dilophosaurus clips. The attack rears back and spits; the spit leaves the mouth at the halfway frame."""
from biped_clips import *
import spec_dilo as C
U = 1.42
CLIPS = [("idle", 90, True), ("walk", 30, True), ("attack", 36, False), ("shoot", 24, False), ("hit", 18, False), ("death", 64, False)]
ground = settle; DEATH_BASE = dict(); DEATH = [5, 0, 11, -2, 4, 0, 16, 8, 14, 22]      # from tune_death.py
def base(P): pass
def clip(name, P, t, sec):
    if name == "idle": idle(P, t, U, look=9)
    if name == "walk":
        walk(P, t, U, stride=1.0, duty=.56, lift=.24, bob=.022, crouch=.06, lean=3)
        for s, k in both(): P.add("arm_" + s, p=6 * math.sin(TWO * t + (0 if k > 0 else pi)))
    if name == "attack":
        r = ease(t, ((0, 0), (.36, 1), (.41, 1), (.5, 0))); a = ease(t, ((.41, 0), (.5, 1), (.62, .85), (.92, 0))); j = ease(t, ((.12, 0), (.38, .3), (.48, 1), (.62, .9), (.76, 0))); sh = math.sin((t - .5) * 60) * ease(t, ((.5, 0), (.53, 1), (.64, 0)))
        P.add("hips", m=((-.12 * r + .1 * a), 0, -.05 * r * U - .09 * a), p=-13 * r + 8 * a); P.add("spine_2", p=-5 * r + 2 * a); P.add("chest", p=-7 * r + 4 * a); P.add("neck_1", p=-16 * r + 17 * a); P.add("neck_2", p=-15 * r + 15 * a); P.add("neck_3", p=-4 * r + 6 * a)
        P.add("head", p=34 * r - 42 * a + 2.5 * sh, r=2 * sh); P.add("jaw", p=30 * j)
        for i in range(1, 7): P.add("tail_%d" % i, p=2.4 * r + 1.2 * a)
        for s, k in both(): P.add("arm_" + s, p=-26 * r + 14 * a, y=k * 10 * r); P.add("forearm_" + s, p=-20 * r)
    if name == "shoot": shoot(P, t, U)
    if name == "hit": hit(P, t, U)
    if name == "death": fall(P, t, U, DEATH_BASE, DEATH)
def materials(img, inked): return dict(C.FLAT_MATS) | {"M_Hide": (inked("dilo_colour.png", "dilo_ink.png", .6, "dilo_game_colour"), img("dilo_normal.png", True), False)}
