"""Compsognathus clips: quick, twitchy, light on its feet."""
from biped_clips import *
import spec_compy as C
U = .25
CLIPS = [("idle", 90, True), ("walk", 24, True), ("attack", 26, False), ("shoot", 20, False), ("hit", 14, False), ("death", 48, False)]
ground = settle; DEATH_BASE = dict(travel=.55, roll=86); DEATH = [12, -6, 1, 0, 2, 8, 11, 5, 15, 3]      # from tune_death.py
def base(P): pass
def clip(name, P, t, sec):
    if name == "idle":
        idle(P, t, U, look=0)
        d = ease(t, ((.08, 0), (.115, 26), (.3, 26), (.335, -20), (.52, -20), (.55, 8), (.72, 8), (.75, 0))); n = ease(t, ((.56, 0), (.62, 1), (.68, 1), (.75, 0)))      # darting looks and a sniff at the ground
        P.add("neck_3", y=d * .35, p=6 * n); P.add("head", y=d * .65, r=d * .3, p=10 * n); P.add("neck_1", p=10 * n); P.add("neck_2", p=8 * n)
    if name == "walk":
        walk(P, t, U, stride=.2, duty=.5, lift=.3, bob=.05, crouch=.07, lean=7, sway=.02); c = math.cos(2 * TWO * t); P.add("neck_1", p=4 * c); P.add("neck_3", p=-4 * c)
        for s, k in both(): P.add("arm_" + s, p=8 * math.sin(TWO * t + (0 if k > 0 else pi)))
    if name == "attack":      # crouch, spring forward and nip at the halfway frame
        c = ease(t, ((0, 0), (.27, 1), (.4, 0))); a = ease(t, ((.3, 0), (.5, 1), (.58, 1), (.84, 0))); j = ease(t, ((.22, 0), (.42, 1), (.5, .12), (.58, 0))); hop = ease(t, ((.32, 0), (.44, 1), (.54, .0))); back = ease(t, ((.6, 0), (.72, 1), (.84, 0)))
        P.add("root", m=(.115 * a, 0, .045 * hop + .03 * back)); P.add("hips", m=(-.02 * c + .02 * a, 0, -.06 * c - .035 * a), p=4 * c + 15 * a); P.add("neck_1", p=-14 * c + 24 * a); P.add("neck_2", p=-12 * c + 16 * a); P.add("neck_3", p=8 * c - 8 * a); P.add("head", p=16 * c - 30 * a); P.add("jaw", p=34 * j)
        for s, k in both(): P.add("arm_" + s, p=-16 * a); P.add("ctrl_foot_" + s, m=((.03 if k > 0 else -.03) * a, 0, 0))
        for i in range(1, 7): P.add("tail_%d" % i, p=2 * c + 1.5 * a)
    if name == "shoot": shoot(P, t, U, 1.5)
    if name == "hit": hit(P, t, U)
    if name == "death": fall(P, t, U, DEATH_BASE, DEATH)
def materials(img, inked): return dict(C.FLAT_MATS) | {"M_Hide": (inked("compy_colour.png", "compy_ink.png", .6, "compy_game_colour"), img("compy_normal.png", True), False)}
