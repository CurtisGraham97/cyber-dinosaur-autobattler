"""Models the Primal Implant, with the same kit as build_gear.py.

    blender -b --factory-startup --python build_implant.py

Writes ../implant/implant_1.glb: one part, "module", 1 long and nose forward, whose origin
goes on the ridge of the back.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
# Everything in build_gear.py up to where it starts making its own models.
source = open(os.path.join(HERE, "build_gear.py"), encoding="utf-8").read().split("\nTECH = {")[0]
exec(compile(source, os.path.join(HERE, "build_gear.py"), "exec"))


def implant():
    p = Piece("module", .012)
    # A saddle plate that sinks into the skin, with clamps down both sides
    p.box((0, 0, -.02), (.92, .34, .12), BLACK, bevel=.03)
    for x in (-.30, 0, .30):
        for s in (-1, 1):
            p.box((x, s * .24, -.05), (.12, .22, .09), STEEL, turn=turn("X", -s * 32))
            p.box((x, s * .345, -.14), (.09, .06, .13), ORANGE, turn=turn("X", -s * 12))
    # Vertebrae, tallest in the middle, with light between them
    for i, (x, tall) in enumerate(((-.36, .15), (-.18, .22), (0, .27), (.18, .22), (.36, .15))):
        p.slab([(x - .075, .03), (x + .065, .03), (x + .035, tall), (x - .055, tall + .05)], .20, BONE if i % 2 else DARK, bevel=.016)
    for x in (-.27, -.09, .09, .27):
        p.box((x, 0, .085), (.07, .15, .10), mat=LIT, bevel=.008)
    # The core
    p.lathe((0, 0, .20), (0, 0, .40), [(0, .10), (.5, .115), (1, .07)], STEEL, sides=8, bevel=.01)
    p.ball((0, 0, .40), .075, "#ffffff", CORE, 8)
    p.tube([(.05, .09, .28), (.20, .15, .24), (.36, .12, .12), (.45, .05, .03)], .020, RED)
    p.tube([(.05, -.09, .28), (.20, -.15, .24), (.36, -.12, .12), (.45, -.05, .03)], .020, GOLD)
    return p


for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
export(os.path.join(os.path.dirname(HERE), "implant", "implant_1.glb"), [implant()], "#ff4fd8")
