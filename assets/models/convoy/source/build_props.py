"""Models the convoy truck and the reactor, whole and wrecked, with the same kit as the
weapons (../../gear/source/build_gear.py).

    blender -b --factory-startup --python build_props.py [-- <folder for preview pictures>]

Writes ../convoy.glb, ../convoy_bones.glb, ../../reactor/reactor.glb and reactor_wreck.glb,
next to the folder this is in.

  convoy        faces +X, wheels on the ground, centred on the origin. About 8.5 m long; the
                game scales it. Clips: idle and walk (loops), hit, death.
  convoy_bones  the burnt-out truck, lying as it does at the end of "death".
  reactor       in the board's own metres: fits one hex, 6.4 tall. Clip: idle (loops).
  reactor_wreck what is left of it, in the same place.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.dirname(os.path.dirname(HERE))
KIT = os.path.join(MODELS, "gear", "source", "build_gear.py")
# Everything in build_gear.py up to where it starts making its own models.
exec(compile(open(KIT, encoding="utf-8").read().split("\n# ------------------------------------------------------------------ weapons")[0], KIT, "exec"))

YELLOW, AMBER, RUST, CHAR, ASH, CONCRETE = "#f2b02a", "#d98613", "#6b3a22", "#24212a", "#55505a", "#7d8291"
# More glows than one weapon needs. The first four numbers are the kit's own.
CYAN, CYAN_CORE, FIRE, FIRE_CORE, REDLIGHT, EMBER = range(4, 10)
LIGHTS = {CYAN: "#3fdcff", CYAN_CORE: "#d6fbff", FIRE: "#ff7a1c", FIRE_CORE: "#ffe2a8", REDLIGHT: "#ff3b2e", EMBER: "#c2330f"}
FPS = 30


def turn(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def plate(p, corners, thick, colour, mat=SOLID, bevel=0.0, ink=True):
    """A flat plate from its outer corners, going `thick` inwards (away from their normal)."""
    pts = [Vector(c) for c in corners]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized() * thick
    bm = bmesh.new()
    a, b = [bm.verts.new(v) for v in pts], [bm.verts.new(v - n) for v in pts]
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(len(a)):
        bm.faces.new([a[i - 1], a[i], b[i], b[i - 1]])
    p.add(bm, colour, mat, bevel, ink=ink)


def hazard(p, corner, along, up, count, base=YELLOW, dark=BLACK, thick=.05):
    """A plate with slanted warning stripes. `along` and `up` are its edges from a corner."""
    c, u, v = Vector(corner), Vector(along), Vector(up)
    n = u.cross(v).normalized()
    plate(p, [c, c + u, c + u + v, c + v], thick, base)
    lean = min(v.length / u.length, 1.0)
    step = 1.0 / count
    for i in range(-count, count + 1):
        # A slanted bar, cut off at the plate's ends
        quad = [(i * step, 0), (i * step + step * .5, 0), (i * step + step * .5 + lean, 1), (i * step + lean, 1)]
        cut = clip(clip(quad, 0, True), 1, False)
        if len(cut) > 2:
            plate(p, [c + u * s + v * t + n * .008 for s, t in cut], .012, dark, ink=False)


def clip(poly, edge, above):
    out = []
    inside = lambda q: q[0] >= edge - 1e-9 if above else q[0] <= edge + 1e-9
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if inside(a):
            out.append(a)
        if inside(a) != inside(b):
            t = (edge - a[0]) / (b[0] - a[0])
            out.append((edge, a[1] + (b[1] - a[1]) * t))
    clean = [q for i, q in enumerate(out) if abs(q[0] - out[i - 1][0]) + abs(q[1] - out[i - 1][1]) > 1e-6]
    return clean


def burn(p, seed=1, glow=EMBER):
    """Scorch a finished piece: soot over the paint, lights out."""
    rng = random.Random(seed)
    for i, m in enumerate(p.mats):
        if m == SOLID:
            c = p.colours[i]
            grey = sum(c) / 3
            soot = rng.uniform(.10, .34)
            p.colours[i] = [(k * .55 + grey * .45) * soot + .006 for k in c]
        elif m != OUTLINE:
            p.mats[i] = SOLID
            p.colours[i] = [.012, .011, .014]


# ------------------------------------------------------------------ the truck
WHEEL = .70
AXLES = (2.55, -1.35, -2.95)
TRACK = 1.28
INK_T = .030


def wheel():
    p = Piece("wheel", INK_T)
    w = .29
    p.lathe((0, -w, 0), (0, w, 0), [(0, .50), (.14, .62), (.86, .62), (1, .50)], BLACK, sides=16)
    for i in range(12):
        a = math.tau * i / 12
        for s in (-1, 1):
            k = a + s * .10
            p.box((math.sin(k) * .635, s * .13, math.cos(k) * .635), (.17, .25, .13), "#2a2b36", bevel=.02,
                  turn=turn("Y", math.degrees(k)) @ turn("Z", s * 18))
    for s in (-1, 1):
        p.lathe((0, s * w * .9, 0), (0, s * (w + .05), 0), [(0, .42), (1, .36)], STEEL, sides=12, bevel=.02)
        p.lathe((0, s * w, 0), (0, s * (w + .13), 0), [(0, .19), (1, .13)], YELLOW, sides=6, bevel=.02)
        for i in range(6):
            a = math.tau * i / 6
            p.box((math.sin(a) * .28, s * (w + .055), math.cos(a) * .28), (.07, .05, .07), LIGHT, bevel=.01, turn=turn("Y", math.degrees(a)))
    return p


def section(p, x0, x1, outline, colour, bevel=.05):
    """A length of body with the same (y, z) outline all along."""
    p.slab(outline, x1 - x0, colour, bevel=bevel, at=((x0 + x1) / 2, 0, 0), turn=turn("Z", 90))


def hull():
    p = Piece("hull", INK_T)
    # Frame
    p.box((-.1, 0, .98), (8.0, 1.5, .34), BLACK, bevel=.04)
    for x in AXLES:
        p.rod((x, -1.0, .72), (x, 1.0, .72), .13, STEEL, sides=8)
        p.box((x, 0, .78), (.5, .7, .4), DARK, bevel=.05)
    # Armoured hold: a chamfered box, open along the roof to show what it carries
    x0, x1 = -4.05, .78
    wall = [(-1.36, 1.10), (1.36, 1.10), (1.42, 1.5), (1.42, 2.55), (1.06, 2.98), (.62, 2.98), (.62, 2.30), (-.62, 2.30),
            (-.62, 2.98), (-1.06, 2.98), (-1.42, 2.55), (-1.42, 1.5)]
    lid = [q for q in wall if abs(q[0]) > .63 or q[1] < 2]
    section(p, x0 + .3, x1 - .3, wall, STEEL)
    section(p, x0, x0 + .42, lid, DARK)
    section(p, x1 - .42, x1, lid, DARK)
    grow = [(y * 1.035, 1.0 + (z - 1.0) * 1.03) for y, z in lid]
    for x in (x0 + .08, -1.62, x1 - .20):
        section(p, x, x + .16, grow, BLACK, bevel=.03)
    # The cargo: glowing cells in cradles
    for i, x in enumerate((-3.28, -2.42, -.98, -.12)):
        p.lathe((x, -.50, 2.62), (x, .50, 2.62), [(0, .30), (.10, .32), (.12, .27), (.88, .27), (.90, .32), (1, .30)], DARK, sides=10)
        p.rod((x, -.37, 2.62), (x, .37, 2.62), .305, "#ffffff", CYAN, 10)
        p.box((x, 0, 2.70), (.10, .66, .50), BLACK, bevel=.02)
        for s in (-1, 1):
            p.box((x, s * .20, 2.915), (.16, .10, .05), "#ffffff", CYAN_CORE, bevel=.01)
    # Paint: big yellow plates on the flanks and shoulders, stripes along the skirts
    for s in (-1, 1):
        for a, b in ((-3.72, -1.76), (-1.32, .44)):
            m = (a + b) / 2
            flat = lambda q: q if s > 0 else q[::-1]
            y = s * 1.50
            plate(p, flat([(b, y, 1.62), (a, y, 1.62), (a, y, 2.34), (a + .16, y, 2.50), (b - .16, y, 2.50), (b, y, 2.34)]), .12, YELLOW, bevel=.03)
            plate(p, flat([(b - .06, s * 1.44, 2.60), (a + .06, s * 1.44, 2.60), (a + .18, s * 1.12, 2.995), (b - .18, s * 1.12, 2.995)]), .09, YELLOW, bevel=.025)
            # Vents and a lamp let into each plate
            for k in range(3):
                p.box((m - .30 + k * .22, s * 1.51, 2.14), (.12, .05, .38), BLACK, bevel=.01)
            p.box((m + .55, s * 1.51, 2.26), (.34, .05, .12), "#ffffff", CYAN, bevel=.01)
            for cx in (a + .12, b - .12):
                p.box((cx, s * 1.51, 1.75), (.09, .05, .09), LIGHT, bevel=.01)
        # Skirt between the wheels, with stripes; fuel tank behind it
        a, b = -.52, 1.66
        c = (b, 1.46, .82) if s > 0 else (a, -1.46, .82)
        hazard(p, c, (a - b, 0, 0) if s > 0 else (b - a, 0, 0), (0, 0, .44), 6)
        p.capsule((-.35, s * 1.20, .98), (1.45, s * 1.20, .98), .27, STEEL, sides=10)
        # Mudguards
        for x in AXLES:
            guard = [(x - .98, 1.12), (x - .62, 1.50), (x + .62, 1.50), (x + .98, 1.12), (x + .86, 1.08), (x + .56, 1.40), (x - .56, 1.40), (x - .86, 1.08)]
            for part in ([0, 1, 6, 7], [1, 2, 5, 6], [2, 3, 4, 5]):
                p.slab([guard[k] for k in part], .62, DARK, bevel=.02, at=(0, s * 1.28, 0))
    # Tail: doors, lamps, a step
    p.box((x0 - .03, 0, 1.95), (.10, 1.7, 1.25), DARK, bevel=.03)
    p.box((x0 - .07, 0, 1.95), (.10, .07, 1.25), BLACK, bevel=.01)
    for s in (-1, 1):
        p.box((x0 - .09, s * .44, 1.95), (.08, .08, .95), LIGHT, bevel=.02)
        p.box((x0 - .06, s * 1.12, 2.10), (.10, .18, .55), "#ffffff", REDLIGHT, bevel=.02)
    hazard(p, (x0 - .22, 1.30, .72), (0, -2.60, 0), (0, 0, .36), 8, thick=.22)

    # Cab: a wedge with a slit for a window
    side = [(.95, 1.10), (3.55, 1.10), (3.78, 1.45), (3.62, 1.92), (2.78, 2.72), (1.10, 2.82), (.95, 2.6)]
    p.slab(side, 2.30, STEEL, bevel=.06)
    cheek = [(1.12, 1.52), (3.52, 1.52), (3.46, 1.88), (3.30, 2.00), (2.20, 2.00), (2.10, 2.12), (1.12, 2.12)]
    for s in (-1, 1):
        p.slab(cheek, .14, YELLOW, bevel=.03, at=(0, s * 1.17, 0))
        p.slab([(2.18, 2.08), (3.18, 2.08), (2.66, 2.56), (2.18, 2.58)], .08, "#ffffff", CYAN, bevel=.02, at=(0, s * 1.14, 0))
        p.slab([(1.22, 2.24), (2.02, 2.24), (2.02, 2.66), (1.22, 2.70)], .10, DARK, bevel=.02, at=(0, s * 1.15, 0))
        # Mirror pods with lights
        p.box((2.70, s * 1.36, 2.22), (.16, .30, .08), BLACK, bevel=.02)
        p.box((2.72, s * 1.54, 2.28), (.26, .16, .34), DARK, bevel=.03)
    # The windscreen lies on the slope from (3.62, 1.92) to (2.78, 2.72)
    slope = Vector((2.78 - 3.62, 0, .80))
    out = Vector((.80, 0, .84)).normalized()
    at = lambda t, y, lift=.05: Vector((3.62, y, 1.92)) + slope * t + out * lift
    plate(p, [at(.05, -1.06, .06), at(.05, 1.06, .06), at(.97, .94, .06), at(.97, -.94, .06)], .10, BLACK, bevel=.02)
    for s in (-1, 1):
        q = [at(.34, .08, .09), at(.34, .94, .09), at(.82, .84, .09), at(.82, .08, .09)]
        plate(p, q if s > 0 else [Vector((v.x, -v.y, v.z)) for v in q][::-1], .06, "#ffffff", CYAN, bevel=.015)
        q = [at(.70, .14, .105), at(.70, .82, .105), at(.77, .80, .105), at(.77, .14, .105)]
        plate(p, q if s > 0 else [Vector((v.x, -v.y, v.z)) for v in q][::-1], .03, "#ffffff", CYAN_CORE, ink=False)
    # Bonnet, ram and headlamps
    p.box((3.72, 0, 1.50), (.36, 1.30, .62), DARK, bevel=.06)
    for k in range(4):
        p.box((3.91, 0, 1.30 + k * .13), (.05, 1.05, .055), BLACK, bevel=.01)
    for s in (-1, 1):
        p.box((3.70, s * .92, 1.56), (.32, .40, .34), BLACK, bevel=.04)
        p.box((3.86, s * .92, 1.58), (.06, .30, .18), "#ffffff", FIRE_CORE, bevel=.02)
    ram = [(3.78, .42), (4.30, .34), (4.38, .46), (4.16, .84), (4.18, 1.16), (3.96, 1.20), (3.78, 1.05)]
    p.slab(ram, 2.72, DARK, bevel=.05)
    hazard(p, (4.40, -1.30, .48), (0, 2.60, 0), (-.21, 0, .40), 8, thick=.05)
    hazard(p, (4.215, -1.30, .90), (0, 2.60, 0), (.02, 0, .26), 9, base=YELLOW, thick=.05)
    # Roof: light bar, hatch, exhausts
    p.box((1.95, 0, 2.86), (1.35, 1.50, .14), DARK, bevel=.04)
    hazard(p, (2.66, -.70, 2.80), (0, 1.40, 0), (-.16, 0, .13), 7)
    for y in (-.54, -.18, .18, .54):
        p.box((2.36, y, 3.00), (.22, .28, .18), BLACK, bevel=.03)
        p.box((2.49, y, 3.00), (.05, .21, .12), "#ffffff", FIRE_CORE, bevel=.01)
    for s in (-1, 1):
        p.lathe((.90, s * .98, 2.2), (.90, s * .98, 3.40), [(0, .13), (.45, .13), (.46, .17), (.82, .17), (.84, .12), (1, .12)], STEEL, sides=8)
        p.rod((.90, s * .98, 3.38), (.86, s * .98, 3.47), .085, BLACK, sides=8)
    p.tube([(1.0, .5, 2.75), (.85, .55, 3.05), (.55, .50, 3.0), (.35, .42, 2.8)], .05, RED)
    p.tube([(1.0, -.5, 2.75), (.85, -.55, 3.05), (.55, -.50, 3.0), (.35, -.42, 2.8)], .05, "#2b6f86")
    return p


def scanner():
    """The turning dish on the cab roof. Its origin is its axle."""
    p = Piece("scanner", INK_T * .8)
    p.rod((0, 0, 0), (0, 0, .34), .13, STEEL, sides=8)
    p.box((-.02, 0, .48), (.34, 1.05, .30), LIGHT, bevel=.05)
    p.box((.155, 0, .48), (.05, .88, .16), "#ffffff", CYAN, bevel=.01)
    p.box((-.02, 0, .64), (.20, .62, .05), "#ffffff", CYAN, bevel=.01)
    p.box((-.22, 0, .50), (.10, .46, .20), "#ffffff", REDLIGHT, bevel=.03)
    return p


def key(ob, clips):
    """`clips` is {clip: [(seconds, place, turn in degrees)]}. Everything rests at its own place."""
    home, still = ob.location.copy(), ob.rotation_euler.copy()
    ob.animation_data_create()
    for name, keys in clips.items():
        action = bpy.data.actions.new(ob.name + "_" + name)
        ob.animation_data.action = action
        for t, move, rot in keys:
            ob.location = home + Vector(move)
            ob.rotation_euler = [a + math.radians(b) for a, b in zip(still, rot)]
            ob.keyframe_insert("location", frame=t * FPS)
            ob.keyframe_insert("rotation_euler", frame=t * FPS)
        ob.animation_data.action = None
        track = ob.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, action)
        track.mute = True
    ob.location, ob.rotation_euler = home, still


def linear_keys(ob):
    for track in ob.animation_data.nla_tracks:
        for layer in track.strips[0].action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for k in curve.keyframe_points:
                            k.interpolation = "LINEAR"


# ------------------------------------------------------------------ the reactor
INK_R = .030


def polar(r, degrees, z=0.0):
    a = math.radians(degrees)
    return Vector((math.cos(a) * r, math.sin(a) * r, z))


def spun(p, build, count, start=0.0):
    """Repeat what `build` makes facing +X around the middle."""
    for i in range(count):
        part = Piece("part", p.ink)
        build(part)
        m = turn("Z", start + 360 * i / count)
        first = len(p.verts)
        p.verts += [m @ v for v in part.verts]
        p.faces += [[first + k for k in f] for f in part.faces]
        p.colours += part.colours
        p.mats += part.mats


def footing(p):
    p.lathe((0, 0, 0), (0, 0, .5), [(0, 2.35), (.5, 2.35), (1, 2.12)], CONCRETE, sides=8, bevel=.04)
    p.lathe((0, 0, .45), (0, 0, .85), [(0, 1.72), (.6, 1.72), (1, 1.52)], DARK, sides=16, bevel=.04)


def rim(p):
    """One striped edge of the footing, facing +X."""
    r = 2.38 * math.cos(math.pi / 8)
    w = 2.38 * math.sin(math.pi / 8) - .10
    hazard(p, (r, -w, .05), (0, 2 * w, 0), (0, 0, .19), 5, thick=.05)


def buttress(p):
    """A clamp holding the core, on the +X side."""
    p.slab([(1.02, .5), (2.05, .5), (2.02, .95), (1.62, 1.75), (1.55, 3.55), (1.72, 4.35), (1.40, 4.72), (.92, 4.72), (.92, 4.30), (1.18, 4.05), (1.16, 1.75), (1.02, 1.35)],
           .50, STEEL, bevel=.05)
    p.slab([(1.98, .98), (2.09, 1.02), (1.72, 1.80), (1.65, 3.52), (1.80, 4.28), (1.70, 4.42), (1.50, 3.60), (1.54, 1.76)], .62, YELLOW, bevel=.03)
    p.box((1.90, 0, .80), (.42, .72, .42), DARK, bevel=.05)
    p.box((1.68, 0, 2.62), (.07, .16, 1.05), "#ffffff", FIRE, bevel=.015)
    for z in (1.98, 3.28):
        p.box((1.66, 0, z), (.12, .40, .10), BLACK, bevel=.02)
    for s in (-1, 1):
        p.rod((1.80, s * .34, .7), (1.36, s * .34, 1.95), .07, LIGHT, sides=6)


def housing():
    p = Piece("housing", INK_R)
    footing(p)
    spun(p, rim, 8, 0)
    spun(p, buttress, 4, 45)
    # Where the core plugs in, below and above
    p.lathe((0, 0, .8), (0, 0, 1.35), [(0, 1.12), (.5, 1.12), (.55, .98), (1, .92)], BLACK, sides=16, bevel=.03)
    p.ring((0, 0, 1.13), (0, 0, 1), 1.08, .055, "#ffffff", FIRE, 20)
    p.lathe((0, 0, 4.18), (0, 0, 5.35), [(0, .90), (.25, 1.16), (.60, 1.16), (.85, .86), (1, .80)], DARK, sides=16, bevel=.04)
    p.ring((0, 0, 4.72), (0, 0, 1), 1.17, .06, "#ffffff", FIRE, 20)
    # Crown: cooling fins round a hot vent
    p.rod((0, 0, 5.2), (0, 0, 5.62), .52, "#ffffff", FIRE, 12)
    p.rod((0, 0, 5.55), (0, 0, 5.66), .34, "#ffffff", FIRE_CORE, 10)

    def fin(q):
        q.slab([(.46, 5.1), (.98, 5.0), (1.12, 5.42), (.98, 6.05), (.80, 6.12), (.62, 5.72), (.46, 5.62)], .13, STEEL, bevel=.025)
        q.slab([(1.02, 5.36), (1.16, 5.42), (1.03, 6.10), (.86, 6.18), (.94, 5.94)], .17, YELLOW, bevel=.02)
    spun(p, fin, 8, 22.5)

    # Between the clamps: coolant tanks on two sides, pipes and a console on the others
    def tank(q):
        for s in (-1, 1):
            q.capsule((1.62, s * .36, .80), (1.62, s * .36, 2.05), .27, LIGHT, sides=10)
            q.ring((1.62, s * .36, 1.10), (0, 0, 1), .27, .04, BLACK, sides=10)
            q.ring((1.62, s * .36, 1.72), (0, 0, 1), .27, .04, BLACK, sides=10)
            q.tube([(1.62, s * .36, 2.0), (1.60, s * .36, 2.32), (1.25, s * .25, 2.28), (1.05, s * .15, 1.25)], .07, RED if s > 0 else "#2b6f86", sides=6)
        q.box((1.93, 0, 1.0), (.10, .34, .34), YELLOW, bevel=.03)
        q.slab([(-.11, -.09), (.11, -.09), (0, .11)], .02, BLACK, bevel=0, at=(1.99, 0, 1.0), turn=turn("Z", 90))
    spun(p, tank, 2, 0)

    def console(q):
        q.slab([(1.45, .8), (2.0, .8), (2.0, 1.12), (1.62, 1.52), (1.45, 1.52)], .95, DARK, bevel=.04)
        s, t = Vector((2.0, 0, 1.12)), Vector((1.62, 0, 1.52))
        o = Vector((.40, 0, .38)).normalized() * .03
        a = lambda k, y: s.lerp(t, k) + o + Vector((0, y, 0))
        plate(q, [a(.18, -.36), a(.18, .10), a(.85, .10), a(.85, -.36)], .04, "#ffffff", CYAN, bevel=.01)
        for k in (.25, .52, .78):
            plate(q, [a(k - .08, .20), a(k - .08, .38), a(k + .08, .38), a(k + .08, .20)], .04, "#ffffff", REDLIGHT if k > .7 else FIRE_CORE, bevel=.01)
        for y in (-.30, 0, .30):
            q.tube([(1.5, y, 1.45), (1.42, y, 1.8), (1.18, y, 1.72), (1.02, y, 1.28)], .055, BLACK if y else RED, sides=6)
    spun(p, console, 2, 90)
    return p


def core():
    """The hot column. Its origin is its middle, so it can swell."""
    p = Piece("core", INK_R)
    p.lathe((0, 0, -1.52), (0, 0, 1.52), [(0, .60), (.18, .72), (.5, .80), (.82, .72), (1, .60)], "#ffffff", FIRE, 14)
    for i in range(7):
        a, b = polar(.70, 360 * i / 7, -1.25), polar(.70, 360 * i / 7 + 32, 1.25)
        mid = polar(.83, 360 * i / 7 + 16, 0)
        p.tube([a, mid, b], .075, "#ffffff", FIRE_CORE, 5)
    return p


def coil():
    """A containment ring that turns around the core."""
    p = Piece("coil", INK_R)
    p.ring((0, 0, 0), (0, 0, 1), .98, .085, DARK, sides=20, around=6)

    def lug(q):
        q.box((1.0, 0, 0), (.24, .34, .30), LIGHT, bevel=.04)
        q.box((1.12, 0, 0), (.05, .20, .12), "#ffffff", CYAN, bevel=.01)
    spun(p, lug, 6)
    return p


# ------------------------------------------------------------------ wrecks
def truck_wreck():
    """The hull burnt, slumped on bare hubs, its cells burst."""
    p = hull()
    burn(p, 3)
    # Buckled by the blast, more towards the hold
    for v in p.verts:
        n = math.sin(v.x * 2.1 + v.y * 1.7) * math.cos(v.z * 2.6 + v.x)
        k = max(0, min(1, (v.z - 1.1) / 1.2))
        v.y += n * .10 * k
        v.z += -abs(math.sin(v.x * 1.3 + 1)) * .16 * k + n * .04 * k
    # Fire still in the hold and the cab
    for x in (-3.28, -2.42, -.98, -.12):
        p.box((x + .43, .1, 2.42), (.30, .85, .10), "#ffffff", EMBER, bevel=.02)
    # Roof plates burst outward
    for x, s, lean in ((-3.0, 1, 38), (-1.0, -1, 52), (-.2, 1, 24)):
        p.box((x, s * 1.05, 3.12), (1.2, .06, .70), "#3a2a26", bevel=.02, turn=turn("X", -s * lean) @ turn("Y", 8 * s))
    p.name = "hull"
    return p


def wheel_wreck():
    p = Piece("wheel", INK_T)
    p.lathe((0, -.24, 0), (0, .24, 0), [(0, .42), (.2, .36), (.8, .36), (1, .42)], "#2b2321", sides=12, bevel=.02)
    p.lathe((0, -.30, 0), (0, .30, 0), [(0, .13), (1, .13)], RUST, sides=6)
    return p


def debris(p, rng, count, near, far, size, colours):
    for _ in range(count):
        at = polar(rng.uniform(near, far), rng.uniform(0, 360))
        s = rng.uniform(*size)
        at.z = s * .22
        p.box(at, (s, s * rng.uniform(.4, .9), s * .35), rng.choice(colours), bevel=.02,
              turn=turn("Z", rng.uniform(0, 360)) @ turn("X", rng.uniform(-28, 28)))


def reactor_wreck():
    rng = random.Random(8)
    p = Piece("wreck", INK_R)
    footing(p)
    spun(p, rim, 8, 0)
    # What is left of the clamps: cut short at different heights, leaning out
    for i, (keep, lean) in enumerate(((2.35, 10), (1.45, 4), (3.05, 17), (1.9, 12))):
        q = Piece("clamp", INK_R)
        top = keep
        q.slab([(1.02, .5), (2.05, .5), (2.02, .95), (1.62, 1.75), (1.58, top), (1.44, top - .22), (1.34, top + .16), (1.16, top - .10), (1.14, 1.3)], .50, STEEL, bevel=.04)
        if top > 1.85:
            q.slab([(1.98, .98), (2.09, 1.02), (1.72, 1.80), (1.68, top - .3), (1.54, top - .15), (1.54, 1.76)], .62, YELLOW, bevel=.03)
        q.box((1.90, 0, .80), (.42, .72, .42), DARK, bevel=.05)
        m = turn("Z", 45 + 90 * i) @ Matrix.Translation((1.5, 0, .6)) @ turn("Y", lean) @ Matrix.Translation((-1.5, 0, -.6))
        first = len(p.verts)
        p.verts += [m @ v for v in q.verts]
        p.faces += [[first + k for k in f] for f in q.faces]
        p.colours += q.colours
        p.mats += q.mats
    # The socket, split open
    for i in range(9):
        a = 40 * i
        tall = rng.uniform(.35, .95)
        w = .33
        bm_at = polar(1.02, a, .8)
        p.slab([(-w, 0), (w, 0), (w * .8, tall), (.05, tall * .7), (-w * .7, tall * 1.15)], .16, BLACK, bevel=.02, at=bm_at,
               turn=turn("Z", a + 90) @ turn("X", rng.uniform(8, 26)))
    # Its crown came down on one side
    q = Piece("crown", INK_R)
    q.lathe((0, 0, 0), (0, 0, .9), [(0, .86), (.3, 1.05), (.7, 1.05), (1, .78)], DARK, sides=14, bevel=.04)
    for a in range(0, 360, 60):
        q.slab([(.46, .8), (.98, .75), (1.10, 1.1), (.92, 1.62), (.62, 1.30)], .13, STEEL if a % 120 else YELLOW, bevel=.025, turn=turn("Z", a))
    m = Matrix.Translation((.95, -1.05, .95)) @ turn("Z", -48) @ turn("Y", 62)
    first = len(p.verts)
    p.verts += [m @ v for v in q.verts]
    p.faces += [[first + k for k in f] for f in q.faces]
    p.colours += q.colours
    p.mats += q.mats
    # A coil bent over what is left
    p.ring((-.35, .35, 1.75), (.45, -.35, .8), .98, .085, DARK, sides=16, around=6, start=.5, end=5.4)
    debris(p, rng, 16, 1.55, 2.25, (.22, .5), [STEEL, DARK, YELLOW, CONCRETE])
    for v in p.verts:
        v.z += 0
    burn(p, 5)
    # The melted heart, still hot
    p.lathe((0, 0, .80), (0, 0, 1.22), [(0, .86), (.5, .74), (.8, .42), (1, .18)], "#ffffff", EMBER, 11)
    p.ball((.12, .05, 1.10), .34, "#ffffff", FIRE, 8)
    for a, r in ((15, 1.35), (100, 1.5), (195, 1.4), (285, 1.55)):
        p.tube([polar(.7, a, .87), polar(r * .75, a + 9, .88), polar(r, a - 4, .87)], .05, "#ffffff", EMBER, 4)
    return p


# ------------------------------------------------------------------ exporting
def begin():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.actions):
        for item in list(block):
            block.remove(item)
    bpy.context.scene.render.fps = FPS
    mats = {SOLID: material("steel", "#ffffff", colours=True), OUTLINE: material("ink", INK)}
    for number, colour in LIGHTS.items():
        mats[number] = material("light_%d" % number, colour, 1.0)
    return mats


def show(piece, mats, name=None, at=(0, 0, 0), parent=None, mesh=None):
    if mesh is None:
        mesh = bpy.data.meshes.new(piece.name)
        mesh.from_pydata(piece.verts, [], piece.faces)
        # Ink first: Godot 4.7 ignores the painted colours of a mesh's first material
        used = sorted(set(piece.mats), key=lambda m: m != OUTLINE)
        for m in used:
            mesh.materials.append(mats[m])
        mesh.polygons.foreach_set("material_index", [used.index(m) for m in piece.mats])
        col = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        col.data.foreach_set("color", [k for f, c in zip(piece.faces, piece.colours) for _ in f for k in (*c, 1)])
        mesh.color_attributes.active_color = col
        mesh.shade_flat()
    ob = bpy.data.objects.new(name or piece.name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.parent = at, parent
    return ob


def empty(name):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def save(path, moving):
    count = sum(len(f.vertices) - 2 for ob in bpy.data.objects if ob.type == "MESH" for f in ob.data.polygons)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_vertex_color="ACTIVE", export_skins=False,
                              export_animations=moving, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=False)
    print("PROP %-18s %6d triangles" % (os.path.basename(path), count))
    assert count < 50000, path
    picture(os.path.splitext(os.path.basename(path))[0])


def picture(name):
    """Preview pictures from the game's angle and lower down, if a folder was given."""
    if "--" not in sys.argv:
        return
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 900, 700
    scene.view_settings.view_transform = "Standard"
    world = scene.world = scene.world or bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.55, .56, .60, 1)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.6
    sun.rotation_euler = (math.radians(40), 0, math.radians(-30))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    truck = name.startswith("convoy")
    cam.data.ortho_scale = 10.5 if truck else 8.8
    for ob in (sun, cam):
        scene.collection.objects.link(ob)
    scene.camera = cam
    for i, (pitch, yaw) in enumerate(((45, -90), (45, -35), (18, -50), (40, 140))):
        a, b = math.radians(pitch), math.radians(yaw)
        way = Vector((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)))
        cam.location = way * 40 + Vector((0, 0, 1.5 if truck else 2.9))
        cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(sys.argv[sys.argv.index("--") + 1], "%s_%d.png" % (name, i))
        bpy.ops.render.render(write_still=True)


# Where the truck ends up: thrown up by the blast, then down on its hubs with a list.
FALLEN = ((0, 0, -.30), (6, 3, 4))


def truck(wrecked):
    mats = begin()
    root = empty("truck")
    body = show(truck_wreck() if wrecked else hull(), mats, "hull", parent=root)
    if wrecked:
        body.location, body.rotation_euler = FALLEN[0], [math.radians(k) for k in FALLEN[1]]
        p = wheel_wreck()
        mesh = None
        for i, x in enumerate(AXLES):
            for s in (-1, 1):
                if (i, s) == (1, -1):
                    continue
                ob = show(p, mats, "wheel_%d%s" % (i, "rl"[s > 0]), (x, s * TRACK, .44 + .05 * s), root, mesh)
                ob.rotation_euler = (math.radians(9 * s + 5 * i), 0, math.radians(-14 + 11 * i))
                mesh = ob.data
        rng = random.Random(4)
        q = Piece("litter", INK_T)
        for _ in range(16):
            a = rng.uniform(0, 360)
            v = polar(1, a)
            s = rng.uniform(.25, .6)
            q.box((v.x * rng.uniform(3.2, 4.6), v.y * rng.uniform(1.7, 2.5), s * .18), (s, s * .7, s * .3), rng.choice([STEEL, YELLOW, DARK]), bevel=.02,
                  turn=turn("Z", a * 3) @ turn("X", rng.uniform(-25, 25)))
        # One wheel rolled off and fell flat, its tyre burnt away
        q.lathe((-.9, -2.25, .02), (-.9, -2.25, .42), [(0, .60), (.5, .66), (1, .56)], BLACK, sides=14)
        q.lathe((-.9, -2.25, .40), (-.9, -2.25, .47), [(0, .38), (1, .34)], STEEL, sides=10)
        burn(q, 6)
        show(q, mats, parent=root)
        save(os.path.join(MODELS, "convoy", "convoy_bones.glb"), False)
        return
    dish = show(scanner(), mats, at=(1.55, 0, 2.92), parent=body)
    still = (0, 0, 0)
    shiver = [(k / 15, (0, 0, .012 * (k % 2)), (.12 * math.sin(k * 2.1) if k % 30 else 0, 0, 0)) for k in range(31)]
    bounce = [(k * .1, (0, 0, .045 * math.sin(k * math.pi / 2)), (.7 * math.sin(k * math.pi / 4), -.6 * math.cos(k * math.pi / 2) + .6, 0)) for k in range(9)]
    key(body, {
        "idle": shiver,
        "walk": bounce,
        "hit": [(0, still, still), (.08, (-.10, 0, .06), (5, 2, 0)), (.2, (0, 0, -.05), (-2.5, -1, 0)), (.34, (0, 0, .02), (1, 0, 0)), (.5, still, still)],
        "death": [(0, still, still), (.16, (0, 0, .75), (-9, -7, 1)), (.34, (0, 0, .85), (-4, -3, 3)), (.62, (0, 0, -.38), (8, 4, 4)), (.78, (0, 0, -.20), (5, 2.4, 4)),
                  (.95, (0, 0, -.31), (6.4, 3.2, 4)), (1.1, *FALLEN), (1.6, *FALLEN)],
    })
    key(dish, {"idle": [(k / 2, still, (0, 0, 90 * k)) for k in range(5)], "walk": [(.2 * k, still, (0, 0, 90 * k)) for k in range(5)],
               "hit": [(0, still, still), (.5, still, still)], "death": [(0, still, still), (.6, still, (0, 0, 110)), (1.1, (0, 0, -.05), (18, 0, 140)), (1.6, (0, 0, -.05), (18, 0, 140))]})
    linear_keys(dish)
    p = wheel()
    mesh = None
    for i, x in enumerate(AXLES):
        for s in (-1, 1):
            ob = show(p, mats, "wheel_%d%s" % (i, "rl"[s > 0]), (x, s * TRACK, WHEEL), root, mesh)
            mesh = ob.data
            splay = (12 * s * (1 + i % 2), 0, 10 * s)
            # Two turns in 0.8 s: the game plays it 2.5 times as fast, which matches its speed over the ground
            key(ob, {"idle": [(0, still, still), (2, still, still)], "walk": [(k * .1, still, (0, 90 * k, 0)) for k in range(9)], "hit": [(0, still, still), (.5, still, still)],
                     "death": [(0, still, still), (.16, (0, 0, .45), still), (.36, (0, .1 * s, .5), (0, 60, 0)), (.62, (0, .16 * s, -.02), splay), (.8, (0, .16 * s, .05), splay),
                               (.95, (0, .16 * s, -.02), splay), (1.6, (0, .16 * s, -.02), splay)]})
            linear_keys(ob)
    save(os.path.join(MODELS, "convoy", "convoy.glb"), True)


def reactor(wrecked):
    mats = begin()
    if wrecked:
        show(reactor_wreck(), mats)
        save(os.path.join(MODELS, "reactor", "reactor_wreck.glb"), False)
        return
    show(housing(), mats)
    show(core(), mats, at=(0, 0, 2.77))
    p = coil()
    low = show(p, mats, "coil_low", (0, 0, 2.05))
    high = show(p, mats, "coil_high", (0, 0, 3.45), mesh=low.data)
    middle = bpy.data.objects["core"]
    for ob, way in ((low, 1), (high, -1), (middle, .5)):
        key(ob, {"idle": [(k * .5, (0, 0, .10 * math.sin(k * math.pi / 4) if ob != middle else 0), (0, 0, 45 * k * way * (1 if ob != middle else 2))) for k in range(9)]})
        linear_keys(ob)
    save(os.path.join(MODELS, "reactor", "reactor.glb"), True)


if __name__ == "__main__":
    for model in (truck, reactor):
        for wrecked in (False, True):
            model(wrecked)
