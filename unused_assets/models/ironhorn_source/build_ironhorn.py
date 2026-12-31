"""Models Ironhorn's horns: iron sleeves over a trike's own three horns.

    blender -b --factory-startup --python build_ironhorn.py -- <build_gear.py> <out.glb>

It is in the model's own metres, where it sits at rest, so the game only has to hang it on the
head bone, like trike_implant.glb. It clears the horns of every stage of the trike.
"""
import sys

GEAR, OUT_FILE = sys.argv[-2:]
source = open(GEAR, encoding="utf-8").read().split("\nTECH = {")[0]
__file__ = GEAR
exec(compile(source, GEAR, "exec"))

# The middle and radius of a brow horn along its length, measured from trike.glb.
BROW = [(4.27, .285, 2.285, .185), (4.42, .323, 2.312, .158), (4.6, .35, 2.31, .140), (4.75, .372, 2.268, .128),
        (4.9, .395, 2.213, .114), (5.05, .415, 2.15, .101), (5.2, .43, 2.093, .088), (5.35, .442, 2.057, .072), (5.5, .45, 2.040, .063),
        (5.65, .444, 2.034, .057), (5.78, .436, 2.045, .052), (5.89, .425, 2.078, .046), (5.97, .411, 2.128, .034), (6.04, .398, 2.20, .010), (6.075, .392, 2.25, 0)]
NOSE = [(4.52, 0, 1.45, .172), (4.62, 0, 1.45, .125), (4.72, 0, 1.45, .088), (4.84, 0, 1.455, .046), (5.0, 0, 1.47, 0)]
CLEAR = .024
SIDES = 12


def shine(n):
    """Hard bands, as on polished iron: sky above, a white glint, and the dark ground below."""
    z = n.z
    return "#aab6cc" if z > .86 else "#f4f7fc" if z > .60 else "#c3ccdd" if z > .25 else "#8391ac" if z > -.15 else \
        "#4c566e" if z > -.62 else "#6f7b95"


class Horn(Piece):
    def sleeve(self, path, t0, t1, out, paint=None, ink=True):
        """A closed tube around the path, from one distance along it to another."""
        far = [0.0]
        for p, q in zip(path, path[1:]):
            far.append(far[-1] + (Vector(q[:3]) - Vector(p[:3])).length)

        def at(s):
            s = min(max(s, 0), far[-1])
            i = next(i for i in range(1, len(far)) if s <= far[i] + 1e-9)
            k = (s - far[i - 1]) / (far[i] - far[i - 1])
            return [a + (b - a) * k for a, b in zip(path[i - 1], path[i])]

        stops = sorted({t0 * far[-1], t1 * far[-1], *(s for s in far if t0 * far[-1] + .02 < s < t1 * far[-1] - .02)})
        bm, hoops = bmesh.new(), []
        for s in stops:
            x, y, z, r = at(s)
            along = (Vector(at(s + .04)[:3]) - Vector(at(s - .04)[:3])).normalized()
            u = along.cross(Vector((0, 0, 1))).normalized()
            w = u.cross(along)
            if r <= 0:
                hoops.append([bm.verts.new((x, y, z))])
            else:
                hoops.append([bm.verts.new(Vector((x, y, z)) + (u * math.cos(k) + w * math.sin(k)) * (r + out * min(1, r / .03))) for k in (math.tau * n / SIDES for n in range(SIDES))])
        for p, q in zip(hoops, hoops[1:]):
            for j in range(SIDES):
                bm.faces.new([p[j - 1], p[j], q[j], q[j - 1]] if len(q) > 1 else [p[j - 1], p[j], q[0]])
        for hoop in (hoops[0], hoops[-1]):
            if len(hoop) > 1:
                bm.faces.new(hoop)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        colours = [linear(paint or shine(f.normal)) for f in bm.faces]
        first = len(self.faces)
        self.add(bm, "#ffffff", ink=ink)
        for n, c in enumerate(colours):
            self.colours[first + n * (2 if ink else 1)] = c

    def rivets(self, path, i, out, count, r):
        x, y, z, big = path[i]
        along = (Vector(path[i + 1][:3]) - Vector(path[i][:3])).normalized()
        u = along.cross(Vector((0, 0, 1))).normalized()
        w = u.cross(along)
        for k in range(count):
            a = math.tau * (k + .5) / count
            n = u * math.cos(a) + w * math.sin(a)
            p = Vector((x, y, z)) + n * (big + out)
            self.lathe(p - n * .01, p + n * r * .9, [(0, r), (1, r * .65)], "#f4f7fc", sides=6)


def brow(path, name):
    p = Horn(name, .011)
    # Four lengths of iron with dark joints between them, held on by a collar.
    cuts = [0, .27, .50, .73, 1]
    p.sleeve(path, .2, .8, CLEAR - .012, DARK, ink=False)
    for a, b in zip(cuts, cuts[1:]):
        p.sleeve(path, a + (.012 if a else 0), b - (.012 if b < 1 else 0), CLEAR)
    p.sleeve(path, 0, .085, CLEAR + .028, "#5d6880")
    p.sleeve(path, .085, .13, CLEAR + .040, ORANGE)
    for cut in cuts[1:-1]:
        p.sleeve(path, cut + .012, cut + .035, CLEAR + .014, "#c3ccdd")
    p.rivets(path, 0, CLEAR + .026, 6, .022)
    return p


left = brow(BROW, "brow_l")
right = brow([(x, -y, z, r) for x, y, z, r in BROW], "brow_r")
nose = Horn("nose", .011)
nose.sleeve(NOSE, 0, 1, CLEAR)
nose.sleeve(NOSE, 0, .10, CLEAR + .022, "#5d6880")
nose.sleeve(NOSE, .10, .19, CLEAR + .026, ORANGE)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
export(OUT_FILE, [left, right, nose], "#ff4fd8")
