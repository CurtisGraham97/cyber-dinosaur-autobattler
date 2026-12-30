# Skeletons of the nine other dinosaurs, on top of base.py (which made the T-rex and Triceratops ones).
#   blender -b --factory-startup -P bones.py -- <game folder> <output folder> <id_view, comma separated> [picture %]
# Views: export, side, dead, head. Every animal is built about 12 m long, then scaled back to its true size.
import sys, os, math, bisect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector as V, Matrix
import base as B
from base import Kit, tube, ball, plate, long_bone, claw, vertebra, rib, loft, carve, tooth, lerp_list, spline, width_at


def along(table, x):
    """Value at x of a table of (x, value), in falling x."""
    if x >= table[0][0]:
        return table[0][1]
    for a, b in zip(table, table[1:]):
        if x >= b[0]:
            return b[1] + (a[1] - b[1]) * (x - b[0]) / (a[0] - b[0])
    return table[-1][1]


THERO = dict(back_leg='claws', limb=.085, r=.1, fin=.24, belly=True, hands='claws')
QUAD = dict(back_leg='hoof', limb=.115, r=.125, fin=.24, belly=False, hands='hoof', bird=True)

SPEC = {
    'spino': dict(THERO, K=.82, r=.125, limb=.1, arm=.09, ink=.026, core=('rib', 'pelvis', 'back'),
        spine=[(3.95, 3.35), (3.3, 3.2), (2.8, 3.1), (2.3, 3.1), (1.6, 3.2), (.8, 3.25), (0, 3.2), (-.8, 3.0), (-1.5, 2.7), (-2.7, 2.35), (-4.1, 2.15), (-5.5, 2.0), (-6.9, 1.85), (-8.3, 1.6)],
        neck=2.4, hip=.6, tail=-.6, w=[.45, .68, .8, .82, .78, .6], deep=[.8, 1.15, 1.3, 1.3, 1.1, .7],
        fins=[(3.9, .2), (3, .3), (2.5, .75), (2.1, 1.55), (1.5, 1.9), (.3, 2.05), (-.8, 2.0), (-1.5, 1.45), (-2.1, .95), (-2.7, .65), (-5.5, .5), (-7.4, .42), (-8.3, .12)],
        skull=dict(at=(3.86, 3.1), L=2.25, sec=[(0, -.04, .19, .1), (.08, -.06, .25, .15), (.22, -.02, .26, .13), (.35, 0, .21, .085), (.5, 0, .165, .06), (.7, 0, .12, .045), (.86, -.015, .105, .052), (.96, -.02, .07, .045), (1, 0, .03, .015)],
            holes=[[(.05, .2), (.11, .22), (.12, .7), (.06, .72)], [(.19, .35), (.26, .4), (.27, .8), (.18, .8)], [(.31, .25), (.46, .3), (.42, .6), (.33, .75)], [(.56, .45), (.64, .45), (.62, .7), (.57, .68)]],
            teeth=(16, .34, .97, .05), jaw=(.12, .07), brow=True)),
    'raptor': dict(THERO, K=2.16, r=.115, limb=.1, ink=.035, sickle=True,
        spine=[(1.2, 2.33), (1.02, 2.18), (.9, 1.97), (.76, 1.78), (.5, 1.74), (.2, 1.75), (-.1, 1.7), (-.5, 1.55), (-1, 1.42), (-1.5, 1.32), (-2, 1.28), (-2.6, 1.4), (-3.1, 1.62), (-3.4, 1.72)],
        neck=.74, hip=.16, tail=-.22, w=[.2, .28, .32, .31, .24], deep=[.45, .6, .65, .6, .4],
        skull=dict(at=(1.16, 2.24), L=.86, sec=[(0, -.06, .25, .13), (.12, -.08, .33, .17), (.3, -.03, .34, .15), (.45, 0, .29, .1), (.65, 0, .24, .075), (.85, .01, .22, .06), (.96, .02, .17, .045), (1, .06, .11, .02)],
            holes=[[(.05, .2), (.13, .22), (.14, .75), (.06, .72)], [(.21, .32), (.31, .36), (.32, .84), (.2, .84)], [(.38, .2), (.56, .2), (.53, .6), (.41, .75)], [(.61, .25), (.67, .28), (.65, .5), (.61, .48)], [(.8, .5), (.89, .5), (.88, .72), (.81, .7)]],
            teeth=(11, .4, .95, .07), jaw=(.15, .1), brow=True)),
    'dilo': dict(THERO, K=1.9, r=.095, limb=.085, ink=.035,
        spine=[(1.86, 2.1), (1.65, 1.9), (1.42, 1.7), (1.15, 1.58), (.8, 1.58), (.3, 1.62), (-.1, 1.63), (-.6, 1.6), (-1.2, 1.56), (-2.5, 1.52), (-3.8, 1.6)],
        neck=1.14, hip=.32, tail=-.24, w=[.16, .24, .28, .28, .22], deep=[.4, .5, .55, .52, .36],
        skull=dict(at=(1.84, 2.0), L=.58, sec=[(0, -.06, .27, .12), (.15, -.08, .34, .17), (.35, -.02, .34, .14), (.55, 0, .28, .1), (.72, .0, .21, .075), (.83, .03, .17, .055), (.94, -.01, .15, .06), (1, .03, .08, .02)],
            holes=[[(.05, .2), (.13, .22), (.14, .75), (.06, .72)], [(.21, .35), (.32, .38), (.33, .85), (.2, .85)], [(.39, .2), (.58, .22), (.54, .62), (.42, .75)], [(.7, .5), (.8, .5), (.78, .75), (.71, .75)]],
            teeth=(10, .42, .95, .09), jaw=(.14, .09), crest='pair')),
    'compy': dict(THERO, K=12, r=.09, limb=.075, ink=.04,
        spine=[(.275, .395), (.24, .35), (.205, .31), (.165, .288), (.1, .29), (.03, .293), (-.03, .29), (-.1, .28), (-.3, .273), (-.61, .28)],
        neck=.163, hip=.047, tail=-.04, w=[.024, .036, .041, .04, .032], deep=[.06, .08, .088, .08, .055],
        skull=dict(at=(.276, .377), L=.098, sec=[(0, -.06, .3, .14), (.15, -.08, .4, .19), (.32, -.02, .4, .17), (.5, 0, .3, .11), (.7, 0, .2, .075), (.88, .0, .15, .05), (.97, .01, .1, .035), (1, .03, .07, .015)],
            holes=[[(.05, .2), (.12, .22), (.13, .7), (.06, .7)], [(.2, .3), (.36, .32), (.37, .86), (.2, .86)], [(.44, .2), (.6, .22), (.57, .62), (.46, .72)], [(.74, .45), (.84, .45), (.82, .7), (.75, .7)]],
            teeth=(10, .45, .95, .05), jaw=(.12, .08))),
    'pachy': dict(THERO, K=2.5, r=.115, limb=.09, ink=.035, bird=True, belly=False,
        spine=[(1.38, 1.83), (1.22, 1.66), (1.07, 1.52), (.9, 1.46), (.5, 1.5), (0, 1.5), (-.4, 1.43), (-.95, 1.36), (-1.85, 1.37), (-2.32, 1.39)],
        neck=.92, hip=.22, tail=-.3, w=[.2, .29, .33, .33, .27], deep=[.45, .6, .66, .62, .42],
        skull=dict(at=(1.36, 1.69), L=.8, sec=[(0, -.1, .3, .19), (.15, -.11, .4, .26), (.4, -.04, .4, .22), (.6, 0, .29, .15), (.8, 0, .22, .1), (.93, -.05, .17, .065), (1, -.07, .06, .025)],
            holes=[[(.1, .15), (.18, .17), (.19, .5), (.11, .5)], [(.33, .3), (.47, .32), (.48, .72), (.34, .74)], [(.78, .45), (.87, .42), (.86, .66), (.79, .68)]],
            teeth=(11, .42, .84, .035), jaw=(.14, .08), dome=True)),
    'ptera': dict(THERO, K=2.2, lift=.3, r=.085, limb=.08, arm=.065, ink=.03, belly=False, fin=.12,
        spine=[(1.1, 1.46), (.98, 1.33), (.82, 1.17), (.6, 1.09), (.3, 1.09), (0, 1.05), (-.15, 1.0), (-.26, .97)],
        neck=.56, hip=.1, tail=-.08, w=[.12, .17, .18, .15, .12], deep=[.22, .27, .25, .2, .13],
        skull=dict(at=(1.08, 1.385), L=.98, sec=[(0, -.06, .1, .06), (.08, -.06, .22, .075), (.18, -.03, .21, .065), (.32, 0, .14, .045), (.6, 0, .085, .03), (.85, 0, .045, .016), (1, 0, .015, .005)],
            holes=[[(.1, .45), (.16, .45), (.16, .8), (.1, .8)], [(.21, .22), (.42, .3), (.36, .6), (.23, .75)]],
            jaw=(.05, .03), crest='blade')),
    'brachio': dict(QUAD, K=.55, r=.15, limb=.1, ink=.03, bird=False, hipx=1.5, claws=True,
        spine=[(12.25, 12.3), (11.5, 12.2), (10.8, 11.8), (9.8, 10.8), (8.9, 9.6), (7.85, 8.55), (6.9, 7.85), (5.9, 7.55), (4.9, 7.65), (4, 7.7), (2.6, 7.45), (1.3, 7.1), (0, 6.8), (-1, 6.4), (-2, 6.0), (-3.2, 5.5), (-4.6, 5.1), (-5.9, 4.9), (-7, 4.65), (-7.8, 4.3), (-8.3, 3.7), (-8.45, 2.9)],
        neck=5.6, hip=1.1, tail=-.9, neck_r=(.17, .1), neck_step=1.75, w=[1.0, 1.45, 1.7, 1.75, 1.6, 1.2], deep=[2.3, 3.2, 3.8, 3.8, 3.3, 2.2],
        skull=dict(at=(12.2, 12.02), L=1.2, sec=[(0, -.1, .34, .22), (.15, -.13, .5, .3), (.3, -.06, .7, .28), (.42, 0, .76, .2), (.55, 0, .55, .19), (.7, 0, .36, .2), (.9, 0, .3, .19), (1, .03, .14, .1)],
            holes=[[(.07, .15), (.14, .17), (.14, .55), (.08, .55)], [(.2, .3), (.33, .32), (.33, .6), (.2, .6)], [(.36, .6), (.5, .55), (.46, .86), (.36, .86)], [(.44, .14), (.55, .16), (.54, .42), (.45, .4)]],
            teeth=(9, .55, .96, .1), jaw=(.17, .13))),
    'stego': dict(QUAD, K=1.3, r=.12, ink=.032, plates=True, core=('rib', 'pelvis', 'back', 'armour'),
        spine=[(3.45, 1.22), (2.9, 1.35), (2.35, 1.6), (1.9, 1.85), (1.4, 2.2), (.8, 2.47), (.2, 2.6), (-.35, 2.54), (-.9, 2.36), (-1.5, 2.18), (-2.2, 2.05), (-3, 1.95), (-3.8, 1.85), (-4.6, 1.78), (-4.95, 1.75)],
        neck=2.05, hip=.5, tail=-.6, w=[.34, .55, .7, .76, .74, .62], deep=[.65, 1.0, 1.3, 1.5, 1.5, 1.3],
        skull=dict(at=(3.42, 1.05), L=.64, sec=[(0, -.05, .27, .16), (.2, -.07, .34, .21), (.45, 0, .32, .17), (.7, 0, .23, .11), (.9, -.02, .16, .08), (1, -.07, .05, .035)],
            holes=[[(.08, .2), (.16, .2), (.17, .65), (.09, .65)], [(.26, .35), (.39, .37), (.4, .75), (.26, .77)], [(.74, .4), (.86, .4), (.85, .7), (.75, .72)]],
            teeth=(9, .4, .78, .05), jaw=(.12, .08))),
    'ankylo': dict(QUAD, K=1.7, r=.12, ink=.035, armour=True, fin=.16,
        spine=[(2.85, 1.1), (2.4, 1.2), (1.95, 1.3), (1.5, 1.42), (1, 1.5), (.5, 1.52), (0, 1.47), (-.5, 1.35), (-1, 1.22), (-1.7, 1.05), (-2.4, .92), (-3.05, .8)],
        neck=1.92, hip=.36, tail=-.6, w=[.45, .68, .84, .88, .86, .74], deep=[.5, .7, .82, .86, .82, .66],
        skull=dict(at=(2.87, .9), L=.62, sec=[(0, -.08, .4, .4), (.25, -.1, .5, .46), (.5, -.03, .47, .38), (.75, 0, .36, .27), (.93, -.04, .24, .18), (1, -.06, .09, .07)],
            holes=[[(.36, .4), (.48, .4), (.48, .68), (.37, .7)], [(.8, .4), (.88, .38), (.88, .62), (.81, .64)]],
            teeth=(8, .4, .78, .05), jaw=(.14, .1), horns=True)),
}
RIGS = {}


def rig(name):
    if name not in RIGS:
        k = SPEC[name]['K']
        mats, ends = B_rig(name, 'death')
        up, down = Matrix.Scale(k, 4), Matrix.Scale(1 / k, 4)
        fix = lambda n: n.replace('.', '_')
        mats = {fix(n): up @ m @ down for n, m in mats.items()}
        ends = {fix(n): (a * k, b * k) for n, (a, b) in ends.items()}
        mats.setdefault('jaw', mats['head'])
        ends.setdefault('jaw', ends['head'])
        RIGS[name] = mats, ends
    return RIGS[name]


def near(ends, prefixes, p):
    def gap(n):
        a, b = ends[n]
        t = max(0, min(1, (p - a).dot(b - a) / (b - a).length_squared))
        return (a + (b - a) * t - p).length
    return min((n for n in ends if n.startswith(prefixes)), key=gap)


def animal(name):
    s = SPEC[name]
    K, r0 = s['K'], s['r']
    E = rig(name)[1]
    k = Kit()
    k.core = s.get('core', ('rib', 'pelvis'))
    pts = [V((x * K, 0, z * K)) for x, z in s['spine']]
    line = spline(pts, 1500)
    dist = [0]
    for a, b in zip(line, line[1:]):
        dist.append(dist[-1] + (b - a).length)

    def at_dist(d):
        i = min(bisect.bisect_left(dist, d), 1499)
        return line[i], (line[max(i - 5, 0)] - line[min(i + 5, 1499)]).normalized()

    def spine_z(x):
        return min(line, key=lambda p: abs(p.x - x)).z
    neck, hip, tail = s['neck'] * K, s['hip'] * K, s['tail'] * K
    fins = s.get('fins') and [(x * K, f * K) for x, f in s['fins']]
    start = next(d for d, p in zip(dist, line) if p.x <= tail)
    neck_len = next(d for d, p in zip(dist, line) if p.x <= neck)
    d, order, ribs = .03, 0, 0
    spools = []
    while d < dist[-1] - .03:
        x = at_dist(d)[0].x
        chev = 0
        if x > neck:
            t = d / neck_len
            big, small = s.get('neck_r', (r0, r0 * .78))
            r = small + (big - small) * t
            step, fin, wing, kind, bones = r * s.get('neck_step', 1.4), r * 1.5, r * 1.6, 'neck', ('neck',)
        elif x > hip:
            r, step, fin, wing, kind, bones = r0, r0 * 1.3, s['fin'], r0 * 1.9, 'back', ('spine', 'chest')
        elif x > tail:
            r, step, fin, wing, kind, bones = r0 * 1.06, r0 * 1.35, s['fin'] * 1.1, r0 * 1.6, 'back', ('hips',)
        else:
            t = (d - start) / (dist[-1] - start)
            r = r0 * (1 - t) ** .75 + .017
            step = r0 * (2.0 - .75 * t)
            fin, wing, chev = s['fin'] * (1 - t) ** 1.5, r0 * 2 * max(0, 1 - t * 1.7), s['fin'] * 1.1 * max(0, 1 - t * 1.05) ** 1.1
            kind, bones = 'tail', ('tail',)
        p, way = at_dist(d + step / 2)
        if fins:
            fin = along(fins, p.x) - r
        bone = near(E, bones, p) if any(n.startswith(bones) for n in E) else 'hips'
        vertebra(k, p, way, r, step, fin, step * .74, wing, chev, bone, kind, order)
        k.pieces[-1]['at'] = p
        spools.append(k.pieces[-1])
        if kind == 'back' and x > hip:
            f = (neck - x) / (neck - hip)
            for side in (-1, 1):
                q = rib(k, p, lerp_list(s['w'], f) * K, lerp_list(s['deep'], f) * K, .26 * lerp_list(s['deep'], f) * K, s.get('rib', .036 if s['back_leg'] == 'claws' else .046), side, bone, ribs)
                q['at'] = p
            ribs += 1
        d += step
        order += 1
    if s['belly']:
        for i in range(7):
            x = neck - (neck - hip) * (.3 + .085 * i)
            z = spine_z(x) - max(s['deep']) * K * 1.04
            w = max(s['w']) * K * .55
            bm = bmesh.new()
            tube(bm, [(x - .1, -w, z + w * .5), (x, -w * .5, z + w * .12), (x + .05, 0, z), (x, w * .5, z + w * .12), (x - .1, w, z + w * .5)], [.012, .021, .026, .021, .012], n=12, seg=6)
            k.add(bm, near(E, ('spine', 'chest'), V((x, 0, spine_z(x)))), 'belly', i, subsurf=0)
    if name == 'ptera':
        keel(k, E, K)
    for side, L in ((1, 'L'), (-1, 'R')):
        hips(k, s, E, L, side, spine_z)
        shoulder(k, s, E, L, side, spine_z)
        arm(k, s, E, L, side)
        leg(k, s, E, L, side)
    head(k, s['skull'], K)
    if s.get('plates'):
        stego_plates(k, K, spools, line)
    if s.get('armour'):
        ankylo_armour(k, K, spools, s)
    return k


def smooth(pts, n=3):
    pts = [V(p) for p in pts]
    return spline(pts + pts[:1], len(pts) * n + 1)[:-1]


def ride(kit, on, **kw):
    kit.pieces[-1].update(ride=on, **kw)


def hips(k, s, E, L, side, spine_z):
    h = E['thigh_' + L][0]
    q = abs(h.y)
    u = max(.45, min(1.25, (spine_z(h.x) - h.z) / .5))
    ux = s.get('hipx', 1) * (.6 + .4 * u)
    y = side * q * .55
    P = lambda x, yy, z: V((h.x + x * ux, yy, h.z + z * u))
    bm = bmesh.new()
    flare = 1.5 if s.get('bird') and s['back_leg'] == 'hoof' else 1.15
    plate(bm, [P(.67, y * flare, .56), P(.61, y * flare, .3), P(.33, y, .16), P(.07, y, .04), P(-.17, y, .08), P(-.35, y, .22), P(-.67, y * 1.1, .24), P(-.73, y * 1.1, .48), P(-.45, y, .68), P(-.05, y * flare, .74), P(.37, y * flare, .72)], .09, (0, 1, 0), .02)
    k.add(bm, 'hips', 'pelvis', subsurf=2)
    down = min(1, h.z / 2.6) * (.62 if s['back_leg'] == 'hoof' else .85)
    D = lambda x, yy, z: V((h.x + x * down, yy, h.z + z * down))
    bm = bmesh.new()
    if s.get('bird'):
        tube(bm, [D(.05, y, .02), D(.4, y * 1.2, -.14), D(.75, y * 1.4, -.2)], [.075, .05, .055, .085], n=10, seg=8, flat=.6)
        tube(bm, [D(-.05, y, 0), D(-.5, y * .6, -.35), D(-1.0, y * .35, -.55)], [.075, .045, .045, .045], n=12, seg=8)
    else:
        tube(bm, [D(.12, y, .1), D(.31, y * .6, -.36), D(.41, y * .3, -.8), D(.45, y * .25, -.94)], [.09, .06, .05, .055, .09], n=12, seg=8)
        tube(bm, [D(.2, y * .25, -.94), D(.45, y * .25, -.98), D(.75, y * .25, -.9)], [.03, .075, .08, .03], n=8, seg=8)
        tube(bm, [D(-.12, y, .1), D(-.4, y * .6, -.26), D(-.77, y * .25, -.66)], [.08, .05, .042, .055], n=12, seg=8)
    k.add(bm, 'hips', 'pelvis')


def shoulder(k, s, E, L, side, spine_z):
    first = 'arm_' + L if 'arm_' + L in E else 'upper_arm_' + L
    a = E[first][0]
    top = spine_z(a.x - .6) - .1
    up = max(.25, top - a.z)
    w = max(s['w']) * s['K']
    y = lambda f: side * (abs(a.y) * (1 - f) + w * .92 * f)
    thick = .13 if s['back_leg'] == 'hoof' else .105
    bm = bmesh.new()
    tube(bm, [(a.x + .1, a.y * .9, a.z - .02), (a.x - .06, y(.3), a.z + up * .28), (a.x - .3, y(.9), a.z + up * .64), (a.x - .62, y(.8), a.z + up * .92)], [thick * .8, thick, thick * .6, thick * .62, thick * .8, thick], n=14, seg=8, flat=.42, up=(0, 1, 0))
    ball(bm, V((a.x + .13, a.y * .8, a.z - .05)), (thick * 1.1, .05, thick))
    k.add(bm, 'chest', 'shoulder')


def arm(k, s, E, L, side):
    f = s.get('arm', s['limb'] * (.8 if s['hands'] == 'claws' else 1))
    first = 'arm_' + L if 'arm_' + L in E else 'upper_arm_' + L
    a, b = E[first]
    c, e = E['forearm_' + L]
    hoof = s['hands'] == 'hoof'
    long_bone(k, first, a, b, f * max((b - a).length, .4), 'limb' if hoof else 'arm', head=1.7)
    long_bone(k, 'forearm_' + L, c, e, f * .72 * max((b - a).length, .4), 'limb' if hoof else 'arm', bow=.02)
    bm = bmesh.new()
    o = V((0, side * f * .9, 0))
    tube(bm, [c + o + V((-f * .8, 0, .04)), (c + e) / 2 + o * 1.3 - V((f * .3, 0, 0)), e + o * .8], [f * .55, f * .45, f * .4, f * .5], n=10, seg=7)
    k.add(bm, 'forearm_' + L, 'limb' if hoof else 'arm')
    h, tip = E['hand_' + L]
    if hoof:
        high = min(.14, h.z * .4)
        B.toes(k, 'hand_' + L, h, 5, (.42 if s.get('claws') else .32), high, .052)
        return
    if 'wing_01_' + L in E:
        # One finger grown into a wing, three small ones left to grip with.
        long_bone(k, 'hand_' + L, h, tip, .058, 'arm', bow=0)
        bm = bmesh.new()
        for i in range(3):
            q = tip + V((.05 * i - .02, -side * .06 * i, 0))
            m = q + V((.12, side * (.05 - .05 * i), -.03))
            tube(bm, [q, m], [.022, .016, .02], n=5, seg=7)
            claw(bm, m, (1, side * (.3 - .3 * i), -.2), .13, .03)
        k.add(bm, 'hand_' + L, 'arm')
        for i in (1, 2, 3):
            a, b = E['wing_0%d_%s' % (i, L)]
            long_bone(k, 'wing_0%d_%s' % (i, L), a, b, .066 - .01 * i, 'arm', bow=.02, head=1.5, foot=1.35 if i < 3 else .6)
        return
    way = (tip - h)
    n = way.length
    way.normalize()
    out = V((0, 1, 0))
    bm = bmesh.new()
    size = .034 if n < .7 else .042
    for i, o in enumerate((-1, 0, 1)):
        spread = (way + out * o * .22).normalized()
        base_ = h + out * o * .045
        reach = n * (.9 if o == 0 else .72)
        p, q = base_ + spread * reach * .4, base_ + spread * reach * .72
        tube(bm, [base_, p], [size, size * .72, size], n=7, seg=7)
        tube(bm, [p, q], [size * .9, size * .65, size * .85], n=7, seg=7)
        claw(bm, q, spread, reach * .42, .12)
    k.add(bm, 'hand_' + L, 'arm')


def leg(k, s, E, L, side):
    f = s['limb']
    a, b = E['thigh_' + L]
    c, e = E['shin_' + L]
    n = (b - a).length
    long_bone(k, 'thigh_' + L, a, b, f * n, bow=.06)
    bm = bmesh.new()
    ball(bm, a - V((0, side * f * n * 1.0, -.03)), (f * n * 1.2,) * 3)
    k.add(bm, 'thigh_' + L, 'limb')
    long_bone(k, 'shin_' + L, c, e, f * n * .8, bow=.04, head=1.95, foot=1.5)
    bm = bmesh.new()
    o = V((0, side * f * n * 1.25, 0))
    tube(bm, [c + o + V((-.05, 0, -.04)), (c + e) / 2 + o * 1.05, e + o * .9], [f * n * .5, f * n * .35, f * n * .26, f * n * .34], n=10, seg=7)
    k.add(bm, 'shin_' + L, 'limb')
    h, t = E['foot_' + L]
    if s['back_leg'] == 'hoof':
        B.toes(k, 'foot_' + L, h, 4 if not s.get('claws') else 5, (.5 if s.get('claws') else .4), min(.15, h.z * .4), .06)
        return
    g = .55 * f * n
    bm = bmesh.new()
    for o in (-1, 0, 1):
        q = V((0, o * g * .95, 0))
        tube(bm, [h + q, (h + t) / 2 + q * 1.15, t + q * 1.7], [g * 1.05, g * .75, g * .7, g * .75, g * 1.05], n=12, seg=8)
    k.add(bm, 'foot_' + L, 'foot')
    a, b = E['toes_' + L]
    reach = (b - a).length * .95 + .12
    bm = bmesh.new()
    for o, size in ((-1, .84), (0, 1.0), (1, .84)):
        ang = math.radians(23 * o)
        way = V((math.cos(ang), math.sin(ang), 0))
        c = V((a.x, a.y + o * g * 1.8, max(a.z, .1)))
        if s.get('sickle') and o == -side:
            # The killing claw, held up off the ground.
            m = c + V((.12, 0, .16))
            tube(bm, [c, m], [g, g * .7, g * .9], n=7, seg=8)
            tube(bm, [m, m + V((.22, 0, .2)), m + V((.46, 0, .1)), m + V((.54, 0, -.1))], [g * 1.0, g * 1.0, g * .7, .008], n=10, seg=8)
            continue
        for j, l in enumerate((.32, .25, .2)):
            e = c + way * l * reach * size
            e.z = .08 - .01 * j
            tube(bm, [c, (c + e) / 2, e], [g * 1.0, g * .68, g * .65, g * .9], n=8, seg=8)
            c = e + way * .012
        claw(bm, c, way, .3 * reach * size, .2)
    k.add(bm, 'toes_' + L, 'foot')


def keel(k, E, K):
    x, z = .46 * K, .86 * K
    bm = bmesh.new()
    plate(bm, [(x + .18, 0, z + .1), (x + .1, .22, z + .1), (x - .3, .28, z + .1), (x - .52, .1, z + .1), (x - .52, -.1, z + .1), (x - .3, -.28, z + .1), (x + .1, -.22, z + .1)], .05, (0, 0, 1), .02)
    tube(bm, [(x + .24, 0, z + .03), (x, 0, z), (x - .4, 0, z + .08)], [.03, .06, .02], n=8, seg=8)
    k.add(bm, 'chest', 'shoulder')


def head(k, h, K):
    n = h['L'] * K
    x0, z0 = h['at'][0] * K, h['at'][1] * K
    sec = [(x0 + a * n, z0 + b * n, z0 + c * n, w * n) for a, b, c, w in h['sec']]

    def span(x):
        for a, b in zip(sec, sec[1:]):
            if a[0] <= x <= b[0]:
                t = (x - a[0]) / (b[0] - a[0])
                return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
        return sec[-1][1:3]

    def at(x, f):
        lo, hi = span(x0 + x * n)
        return x0 + x * n, lo + (hi - lo) * f
    X = lambda x: x0 + x * n
    Z = lambda z: z0 + z * n
    holes = [[at(*p) for p in hole] for hole in h['holes']]
    bm = carve(loft(sec), loft(sec, shrink=min(.05, .035 * n)), holes)
    for s in (-1, 1):
        if h.get('brow'):
            xs = (.16, .26, .36, .5, .64)
            tube(bm, [(X(x), s * width_at(sec, X(x)) * f, at(x, .97)[1]) for x, f in zip(xs, (.62, .7, .7, .62, .5))], [.012, .034 * n, .036 * n, .024 * n, .01], n=16, seg=8)
        if h.get('crest') == 'pair':
            plate(bm, smooth([(X(x), s * y * n, Z(z)) for x, y, z in ((.2, .06, .32), (.68, .035, .2), (.72, .07, .4), (.62, .1, .58), (.45, .11, .68), (.28, .11, .66), (.16, .1, .5))]), .03, (0, 1, 0), .004)
        if h.get('horns'):
            for x, y, z, dx, dy, dz in ((.02, .3, .38, -.2, .2, .14), (.06, .38, .0, -.12, .22, -.12)):
                p = V((X(x), s * y * n, Z(z)))
                q = p + V((dx, s * dy, dz)) * n
                tube(bm, [p, (p + q) / 2, q], [.14 * n, .1 * n, .015], n=7, seg=8)
        if h.get('dome'):
            for i in range(5):
                a = math.radians(18 + 32 * i)
                p = V((X(.24 - .26 * math.sin(a) * (i < 4)), s * (.27 - .05 * (i > 2)) * n * math.cos(a * .55), Z(.34 - .03 * i)))
                ball(bm, p, (.04 * n,) * 3, 8)
            for i in range(3):
                ball(bm, V((X(.86 - .06 * i), s * .06 * n, Z(.2 + .035 * i))), (.028 * n,) * 3, 8)
    if h.get('dome'):
        ball(bm, V((X(.29), 0, Z(.36))), (.3 * n, .215 * n, .26 * n), 18)
    if h.get('crest') == 'blade':
        plate(bm, smooth([(X(x), 0, Z(z)) for x, z in ((.3, .13), (.2, .22), (-.1, .43), (-.4, .57), (-.64, .61), (-.5, .46), (-.2, .25), (.02, .1))]), .045, (0, 1, 0), .012)
    k.add(bm, 'head', 'skull', subsurf=0, rough=.006)
    back, front = h['jaw']
    length = .985
    w = lambda x: max(width_at(sec, X(min(x, .985))) * (.93 if x > .3 else .96), .02 * n if not h.get('crest') == 'blade' else .012)
    low = [min(0, along([(a, b) for a, b, *_ in reversed(h['sec'])], .02 + (length - .02) * i / 14)) for i in range(15)]
    gap = .012
    if h.get('teeth'):
        count, a, b, big = h['teeth']
        up, dn = bmesh.new(), bmesh.new()
        for s in (-1, 1):
            for i in range(count):
                x = a + (b - a) * i / (count - 1)
                size = big * n * (.72 + .28 * math.sin(i * 1.9)) * (1 if s else 1)
                lo = span(X(x))[0]
                r = min(.026, max(.011, size * .28))
                tooth(up, (X(x), s * w(x) * .86, lo + .01), size, r, .22)
                tooth(dn, (X(x - .02), s * w(x) * .74, lo - gap * n - .01), size * .7, r * .85, .2, 1)
        k.add(up, 'head', 'skull', mat='tooth', subsurf=0, rough=0)
        k.add(dn, 'jaw', 'jaw', mat='tooth', subsurf=0, rough=0)
    bm = bmesh.new()
    for s in (-1, 1):
        rings = []
        for i in range(15):
            t = i / 14
            x = .02 + (length - .02) * t
            top = low[i] - gap - (.03 if .1 < t < .3 else .015)
            deep = back * (.55 + .45 * min(1, t / .2)) if t < .2 else back + (front - back) * min(1, (t - .2) / .4)
            deep *= 1 if t < .95 else .6
            th = min(.05, .035 * n) if h.get('crest') != 'blade' else .022
            rings.append([bm.verts.new((X(x), s * max(w(x) - th, th * .4) + math.cos(c) * th, Z(top - deep / 2) + math.sin(c) * deep * n / 2)) for c in [math.tau * j / 10 for j in range(10)]])
        B.skin(bm, rings)
    k.pieces.insert(len(k.pieces), None)
    k.pieces.pop()
    k.add(bm, 'jaw', 'jaw')


def stego_plates(k, K, spools, line):
    high = [(3.2, .17), (2.3, .28), (1.2, .36), (.75, .62), (.2, .88), (-.4, .98), (-1, .85), (-1.6, .66), (-2.4, .5), (-3.2, .36), (-4, .2)]
    x, i = 3.15, 0
    while x > -4.0:
        h = along(high, x) * K
        on = min(spools, key=lambda p: abs(p['at'].x - x * K))
        side = 1 if i % 2 else -1
        base_ = on['at'] + V((0, side * .07 * K, .2))
        up = V((-.18, side * .22, 1)).normalized()
        fwd = V((1, 0, .18 if x > .3 else -.12)).normalized()
        w = h * .5
        bm = bmesh.new()
        plate(bm, [base_ + fwd * a * w + up * b * h for a, b in ((.34, 0), (.7, .16), (.88, .36), (.7, .58), (.36, .82), (.05, 1.08), (-.05, 1.08), (-.36, .82), (-.7, .58), (-.88, .36), (-.7, .16), (-.34, 0))], .055, fwd.cross(up), .012)
        k.add(bm, on['bone'], 'armour', i, mat='horn', subsurf=0)
        ride(k, on, splay=(base_, side))
        x -= along(high, x) * .52 + .02
        i += 1
    for x in (-4.42, -4.8):
        on = min(spools, key=lambda p: abs(p['at'].x - x * K))
        for s in (-1, 1):
            bm = bmesh.new()
            p = on['at'] + V((0, s * .05, .03))
            tube(bm, [p, p + V((-.12, s * .32, .2)) * K, p + V((-.34, s * .56, .4)) * K], [.075, .068, .045, .006], n=10, seg=9)
            k.add(bm, on['bone'], 'spike', 0, mat='horn', subsurf=0, rough=.004)
            ride(k, on)


def ankylo_armour(k, K, spools, s):
    body = [p for p in spools if p['kind'] == 'back']
    for i, on in enumerate(body):
        if i % 2:
            continue
        c = on['at']
        f = i / (len(body) - 1)
        w, deep = lerp_list(s['w'] + [.55, .35], f) * K, lerp_list(s['deep'], min(1, f * 1.2)) * K
        for side in (-1, 1):
            for j, a in enumerate((24, 50, 78) if on['bone'] != 'hips' else (24, 46)):
                if (i // 2 + j) % 5 == 4:
                    continue  # A few have come away.
                a = math.radians(a)
                n = V((0, side * math.sin(a), math.cos(a)))
                p = V((c.x - .05 - .16 * j, side * math.sin(a) * w * 1.08, c.z - deep * .42 + math.cos(a) * (deep * .42 + .22)))
                stud(k, p, n, (.15, .12, .065), on)
    for i, on in enumerate(p for p in spools if p['kind'] == 'neck'):
        if i % 2 == 0:
            for side in (-1, 1):
                stud(k, on['at'] + V((0, side * .3, .12)), V((0, side * .8, .6)), (.13, .11, .08), on)
    tail = [p for p in spools if p['kind'] == 'tail']
    for i, on in enumerate(tail[:-5]):
        if i % 2 == 0:
            for side in (-1, 1):
                g = 1 - .6 * i / len(tail)
                stud(k, on['at'] + V((0, side * .36 * g, .07)), V((0, side, .5)), (.12 * g, .1 * g, .07 * g), on)
    on = tail[-1]
    c = on['at']
    bm = bmesh.new()
    for side in (-1, 1):
        ball(bm, c + V((-.12, side * .24, 0)), (.32, .28, .19), 14)
    ball(bm, c + V((-.42, 0, 0)), (.2, .22, .16), 12)
    k.add(bm, on['bone'], 'club', 0, subsurf=0, rough=.03)
    ride(k, on)


def stud(k, p, n, size, on):
    bm = bmesh.new()
    ball(bm, V((0, 0, 0)), size, 10)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.z += size[2] * .7 * max(0, 1 - abs(v.co.y) / size[1] * 1.6)
    n = V(n).normalized()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p) @ V((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4(), verts=bm.verts)
    k.add(bm, on['bone'], 'stud', 0, mat='horn', subsurf=0, rough=.01)
    ride(k, on)


B_rig = B.rig_matrices
THREE = ('spino', 'raptor', 'dilo', 'compy')
for name in SPEC:
    B.SCALE[name] = SPEC[name]['K']
    B.MAKE[name] = lambda name=name: animal(name)
    legs = [tuple(f'{b}_{L}' for b in (('thigh', 'shin', 'foot') if SPEC[name]['back_leg'] == 'hoof' else ('thigh', 'shin', 'foot', 'toes'))) for L in 'LR']
    first = 'arm' if name in THREE else 'upper_arm'
    wing = ('wing_01', 'wing_02', 'wing_03') if name == 'ptera' else ()
    B.CHAINS[name] = legs + [tuple(f'{b}_{L}' for b in (first, 'forearm', 'hand') + wing) for L in 'LR']


def remains(name):
    mats, ends = rig(name)
    kit = animal(name)
    B.settle(name, kit, mats)
    B.lay_limbs(kit, ends, B.CHAINS[name])
    for i, p in enumerate(kit.pieces):
        if p.get('splay'):
            # With nothing to hold them up, the plates have flopped outward.
            at, side = p['splay']
            p['m'] = p['m'] @ B.about(at, Matrix.Rotation(math.radians(-side * (34 + 9 * math.sin(i * 2.3))), 4, 'X'))
        p['m'] = Matrix.Translation((0, 0, SPEC[name].get('lift', 0))) @ p['m']
    return kit


B.remains = remains


def frame(kit):
    pts = [p.get('m', Matrix()) @ v.co for p in kit.pieces for v in list(p['me'].vertices)[::7]]
    lo = V([min(p[i] for p in pts) for i in range(3)])
    hi = V([max(p[i] for p in pts) for i in range(3)])
    return lo, hi, (lo + hi) / 2


for shot in B.SHOTS.split(','):
    name, view = shot.split('_')
    RIGS.clear()
    if view == 'export':
        B.export(name, ink=SPEC[name]['ink'])
        continue
    dead = view == 'dead'
    sc, mats = B.start_scene(1500, 1000, sun=(-.35, -.55, .8) if dead else (.35, -.75, .7))
    kit = remains(name) if dead else animal(name)
    if view == 'head':
        kit.pieces = [p for p in kit.pieces if p['kind'] in ('skull', 'jaw')]
    lo, hi, mid = frame(kit)
    B.build(kit, mats, sc.collection, ink=.01 if view == 'head' else .016)
    size = max(hi.x - lo.x, (hi.z - lo.z) * 1.5) * 1.08
    if dead:
        B.ground(sc, B.hexc('b9a98a'))
        B.camera(sc, mid, (.25, -.5, .85), max(hi.x - lo.x, (hi.y - lo.y) * 1.5) * 1.08)
    else:
        sc.render.film_transparent = True
        B.camera(sc, mid, (.35, -1, .2) if view == 'head' else (0, -1, .045), size)
    B.render(sc, shot)
