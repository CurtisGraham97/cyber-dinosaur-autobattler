"""Shared building blocks for biped clips. U is the hip height in metres, so distances scale with the animal."""
import math
pi = math.pi; TWO = 2 * pi
def ease(t, keys):
    """smooth value through (time, value) keys"""
    if t <= keys[0][0]: return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b: q = (t - a) / (b - a); q = q * q * (3 - 2 * q); return x + (y - x) * q
    return keys[-1][1]
def both(): return (("L", 1), ("R", -1))
def tail(P, t, yaw, pitch=0, lag=.55, cycles=1):
    for i in range(1, 7): P.add("tail_%d" % i, y=yaw * (.5 + .12 * i) * math.sin(TWO * cycles * t - lag * i), p=pitch)
def idle(P, t, U, look=7):
    b = math.sin(TWO * 2 * t); P.add("hips", m=(0, 0, -.007 * U * (1 + b)), p=.4 * b); P.add("spine_2", p=-.8 * b); P.add("chest", p=-1.2 * b); P.add("neck_1", p=1.4 * b); P.add("neck_2", p=.6 * b)
    P.add("neck_2", y=look * .5 * math.sin(TWO * t)); P.add("head", y=look * math.sin(TWO * t - .5), p=2.2 * math.sin(TWO * t + 1), r=2 * math.sin(TWO * t)); P.add("jaw", p=1.2 * (1 + math.sin(TWO * 2 * t - 1)))
    for s, k in both(): P.add("arm_" + s, p=1.6 * b, y=k * 1.2 * b); P.add("forearm_" + s, p=1.5 * math.sin(TWO * 2 * t - .8))
    tail(P, t, 3.2, .3 * b)
def walk(P, t, U, stride, duty=.55, lift=.2, bob=.025, crouch=.05, lean=3, sway=.03):
    """treadmill gait: in stance the foot travels backward at constant speed, so it does not slide at speed = stride / (duty * length)"""
    for s, k in both():
        p = (t + (0 if k > 0 else .5)) % 1
        if p < duty: u = p / duty; x = stride * (.5 - u); z = 0; heel = 34 * ease(u, ((.45, 0), (1, 1))); foot = 0; toe = 0
        else:
            u = (p - duty) / (1 - duty); v = -stride / duty * (1 - duty); h = u * u * (3 - 2 * u); x = -stride / 2 + stride * h + v * (u * (1 - u) ** 2 - u * u * (1 - u)) ; z = lift * U * math.sin(pi * u) ** 1.0 * (1.15 - .3 * u); heel = 34 * ease(u, ((0, 1), (.55, 0))); foot = 26 * math.sin(pi * min(1, u * 1.25)) - 12 * math.sin(pi * max(0, u - .5) * 2); toe = -6 * math.sin(pi * min(1, u * 1.6))
        P.add("ctrl_foot_" + s, p=foot, m=(x * 1.0 + .02 * U, 0, z)); P.add("ctrl_heel_" + s, p=heel); P.add("ctrl_toes_" + s, p=toe)
    a = TWO * (t - duty / 2); P.add("hips", m=(0, sway * U * math.cos(a), -crouch * U + bob * U * math.cos(2 * a)), y=-4 * math.sin(a + pi / 2 + .9), r=2.2 * math.cos(a), p=lean)
    P.add("spine_2", y=2 * math.sin(a + pi / 2 + .9), r=-1.2 * math.cos(a)); P.add("chest", y=2.5 * math.sin(a + pi / 2 + .9), r=-1 * math.cos(a)); c = math.cos(2 * a - .6)
    P.add("neck_1", p=2.5 * c); P.add("neck_2", p=1.5 * c); P.add("head", p=-lean - 3.5 * c); tail(P, t, 5, -.3)
def shoot(P, t, U, k=1):
    br = ease(t, ((0, 0), (.25, 1), (.3, 1), (.5, .5), (1, 0))); rc = ease(t, ((.29, 0), (.38, 1), (.52, .45), (.85, 0))); sh = ease(t, ((.38, 0), (.5, 1), (.68, -.3), (.85, 0)))
    P.add("hips", m=(-.075 * U * rc * k, 0, (-.075 * br - .05 * rc) * U), p=3 * br - 6 * rc * k); P.add("chest", p=-5 * rc * k); P.add("neck_1", p=5 * br + 4 * rc); P.add("neck_2", p=4 * br - 5 * sh); P.add("head", p=-7 * br + 10 * rc - 5 * sh)
    for i in range(1, 7): P.add("tail_%d" % i, p=1.2 * br - 1.8 * rc + 1.2 * sh)
    for s, q in both(): P.add("arm_" + s, p=-7 * rc, y=q * 6 * rc); P.add("ctrl_foot_" + s, m=(.0, q * .0, 0))
def hit(P, t, U):
    a = ease(t, ((0, 0), (.22, 1), (.45, .45), (1, 0))); b = ease(t, ((.1, 0), (.38, 1), (.65, -.25), (1, 0)))
    P.add("hips", m=(-.09 * U * a, .035 * U * a, -.07 * U * a), r=5 * a, y=6 * a, p=-5 * a); P.add("chest", y=8 * a, p=-4 * a); P.add("neck_1", p=-10 * a, y=8 * a); P.add("neck_2", p=-8 * a + 5 * b, y=6 * b); P.add("head", p=16 * a - 7 * b, y=-10 * a, r=9 * b); P.add("jaw", p=17 * a)
    for i in range(1, 7): P.add("tail_%d" % i, y=-4 * a + 4 * b)
    for s, k in both(): P.add("arm_" + s, p=-14 * a, y=k * 10 * a); P.add("forearm_" + s, p=-8 * b)
def death(P, t, U, side=1, travel=.62, roll=84):
    """staggers, knees give way, topples onto one side; the ground settle in the exporter keeps it touching the floor"""
    a = ease(t, ((0, 0), (.16, 1), (.34, 0))); k = ease(t, ((.12, 0), (.45, 1))); r = ease(t, ((.26, 0), (.6, 1.03), (.7, .985), (.8, 1))); lim = ease(t, ((.35, 0), (.78, 1)))
    P.add("neck_1", p=-14 * a); P.add("head", p=-12 * a); P.add("jaw", p=24 * a + 13 * lim); P.add("root", r=side * roll * r, m=(-.05 * U * k, side * travel * U * r, 0)); P.add("hips", m=(0, 0, -.42 * U * k), p=5 * k - 4 * lim)
    P.add("neck_1", p=12 * k - 4 * lim, y=side * -9 * lim); P.add("neck_2", p=12 * k + 4 * lim, y=side * -8 * lim); P.add("neck_3", p=6 * lim); P.add("head", p=10 * k - 6 * lim)
    for i in range(1, 7): P.add("tail_%d" % i, y=6 * a + side * (5.5 if i == 1 else 1.5) * lim, p=(4 * k - 1.5 * lim) if i < 4 else 1.5 * k - 3 * lim)
    for s, q in both():
        lo = q == -side; P.add("ctrl_foot_" + s, p=26 * lim, m=((.05 if lo else .2) * U * lim, 0, (.06 if lo else .03) * U * lim)); P.add("ctrl_toes_" + s, p=28 * lim); P.add("ctrl_heel_" + s, p=12 * lim)
def fall(P, t, U, base, q):
    """death plus the tuned pose of the under-side limbs, tail and neck"""
    death(P, t, U, **base); k = ease(t, ((.25, 0), (.6, 1))); P.add("arm_R", p=q[0] * k, y=q[1] * k, r=q[2] * k); P.add("forearm_R", p=q[3] * k, y=q[4] * k); P.add("hand_R", p=q[5] * k); P.add("ctrl_foot_R", m=(0, q[6] * U / 200 * k, 0)); P.add("ctrl_knee_R", m=(0, q[9] * U / 60 * k, 0)); P.add("neck_1", y=q[8] / 5 * k)
    for i in range(1, 7): P.add("tail_%d" % i, y=q[7] / 10 * k)
def settle(name, t): return ease(t, ((.3, 0), (.5, 1))) if name == "death" else 0
