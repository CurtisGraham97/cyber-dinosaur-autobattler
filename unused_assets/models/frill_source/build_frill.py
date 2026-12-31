"""Models the trike's Bulwark Frill: steel plates over its own frill, both sides.

    blender -b --factory-startup --python build_frill.py -- <build_gear.py> <models folder> <out.glb>

It is made to clear the frill of every stage from trike.glb to trike_mech.glb. It is in the
model's own metres, where it sits at rest, so the game only has to hang it on the head bone.
"""
import sys

import numpy as np
from mathutils.bvhtree import BVHTree

GEAR, MODELS, OUT_FILE = sys.argv[-3:]
source = open(GEAR, encoding="utf-8").read().split("\nTECH = {")[0]
__file__ = GEAR
exec(compile(source, GEAR, "exec"))

# The frill as seen from in front: angles in degrees around a point behind the horns, 90 at the top.
MIDDLE = 2.15
ANGLES = np.arange(-20, 91, 5.0)
RADII = np.arange(.56, 1.50, .03)
INNER = .56
PLATES = 9
FIRST, LAST = -17.0, 197.0


def spot(a, r):
    return r * math.cos(math.radians(a)), MIDDLE + r * math.sin(math.radians(a))


def hits(tree, a, r):
    y, z = spot(a, r)
    at, found = Vector((6, y, z)), []
    for _ in range(40):
        q, _n, _i, _d = tree.ray_cast(at, Vector((-1, 0, 0)))
        if q is None or q.x < 2.6:
            break
        found.append(q.x)
        at = q + Vector((-.002, 0, 0))
    return [x for x in found if x < 3.95]


def body(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"))
    ob = max((o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups), key=lambda o: len(o.data.vertices))
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [p.vertices for p in ob.data.polygons])


base, others = body("trike"), [body("trike_" + n) for n in ("tier3", "mech")]
front, back = (np.full((len(ANGLES), len(RADII)), np.nan) for _ in range(2))
edge = np.zeros(len(ANGLES))
for i, a in enumerate(ANGLES):
    for j, r in enumerate(RADII):
        own = hits(base, a, r)
        if len(own) < 2 or j and abs(own[0] - front[i, j - 1]) > .2:
            break
        # The machine frills are thicker. Anything much further out is a horn or a brow.
        near = [x for tree in others for x in hits(tree, a, r) if own[1] - .10 < x < own[0] + .14]
        front[i, j], back[i, j], edge[i] = max([own[0]] + near), min([own[1]] + near), r
    j = np.flatnonzero(~np.isnan(front[i]))
    for grid in (front, back):      # carry on straight past the edge
        slope = np.polyfit(RADII[j[-4:]], grid[i, j[-4:]], 1)
        grid[i, j[-1] + 1:] = np.polyval(slope, RADII[j[-1] + 1:])
    for r in RADII[j[-1] + 1:j[-1] + 4]:        # and as far as the thicker ones reach
        k = int(round((r - RADII[0]) / .03))
        if any(back[i, k] - .05 < x < front[i, k] + .05 for tree in others for x in hits(tree, a, r)):
            edge[i] = r


def smooth(g, times=2):
    for _ in range(times):
        q = np.pad(g, 1, "edge")
        g = (4 * g + q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 8
    return g


front, back, edge = smooth(front), smooth(back), np.convolve(np.pad(edge, 1, "edge"), [.25, .5, .25], "valid")


def rim(a):
    return float(np.interp(min(a, 180 - a), ANGLES, edge))


def surface(grid, a, r):
    a = min(a, 180 - a)
    y = [np.interp(r, RADII, row) for row in grid]
    return float(np.interp(a, ANGLES, y))


def on(side, a, r, out):
    """A point `out` metres off the front (1) or back (-1) of the frill."""
    grid = front if side > 0 else back
    def at(a, r):
        y, z = spot(a, r)
        return Vector((surface(grid, a, r), y, z))
    n = (at(a + 2, r) - at(a - 2, r)).cross(at(a, r + .03) - at(a, r - .03)).normalized()
    if n.x * side < 0:
        n = -n
    return at(a, r) + n * out


class Frill(Piece):
    def sheet(self, a0, a1, r0, r1, out, rows, across, paint, shear=0.0, ink=True):
        """A closed plate wrapped around the frill. r0 and r1 are shares of the way from the
        face to the rim. `paint` gives a colour for a row, or is one."""
        bm = bmesh.new()
        def grid(side):
            g = []
            for i in range(rows + 1):
                line = []
                for k in range(across + 1):
                    a, t = a0 + (a1 - a0) * k / across, i / rows
                    if 0 < i < rows:
                        t += shear * (k / across - .5) * side
                    line.append(bm.verts.new(on(side, a, INNER + (rim(a) - INNER) * (r0 + (r1 - r0) * t), out)))
                g.append(line)
            return g
        f, b = grid(1), grid(-1)
        marks = {}
        for g in (f, b):
            for i in range(rows):
                for k in range(across):
                    marks[bm.faces.new([g[i][k], g[i][k + 1], g[i + 1][k + 1], g[i + 1][k]])] = i
        loop = lambda g: g[0] + [r[-1] for r in g[1:]] + g[-1][-2::-1] + [r[0] for r in g[-2:0:-1]]
        p, q = loop(f), loop(b)
        for i in range(len(p)):
            marks[bm.faces.new([p[i - 1], p[i], q[i], q[i - 1]])] = -1
        bm.faces.ensure_lookup_table()
        bm.faces.index_update()
        rowof = [marks[x] for x in bm.faces]
        start = len(self.faces)
        self.add(bm, "#ffffff", ink=ink)
        step = 2 if ink else 1
        for n, row in enumerate(rowof):
            c = paint if isinstance(paint, str) else paint[row]
            self.colours[start + n * step] = linear(c if row >= 0 else "#b4bfd3")


# Drawn like polished metal: hard bands from the dark ground to a white glint.
CHROME = ["#5d6880", "#8f9bb4", "#c3ccdd", "#f4f7fc", "#a3aec5", "#6f7b95", "#b4bfd3"]
p = Frill("frill", .013)
p.sheet(FIRST, LAST, -.02, .97, .022, 5, 36, DARK, ink=False)
wide = (LAST - FIRST) / PLATES
for i in range(PLATES):
    a0, a1 = FIRST + wide * i + 1.5, FIRST + wide * (i + 1) - 1.5
    mid = (a0 + a1) / 2
    p.sheet(a0, a1, .02, .91, .050, len(CHROME), 3, CHROME, shear=.16 if mid <= 90 else -.16)
    p.sheet(a0 - .6, a1 + .6, .89, 1.07, .076, 1, 3, ORANGE)
    # A stud on the rim of each plate, and rivets at its foot
    r = rim(mid)
    tip = (on(1, mid, r, 0) + on(-1, mid, r, 0)) / 2
    y, z = spot(mid, 1)
    out = (on(1, mid, r, 0) - on(1, mid, r - .1, 0)).normalized()
    p.lathe(tip - out * .02, tip + out * .21, [(0, .085), (.4, .075), (1, 0)], "#c3ccdd", sides=6)
    for k in (-.3, .3):
        q = on(1, mid + wide * k, INNER + (r - INNER) * .13, .05)
        n = (on(1, mid + wide * k, INNER + (r - INNER) * .13, .10) - q).normalized()
        p.lathe(q - n * .01, q + n * .028, [(0, .026), (1, .018)], "#f4f7fc", sides=6)

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
os.makedirs(os.path.dirname(os.path.abspath(OUT_FILE)), exist_ok=True)
print("RIM", edge.round(2))
export(OUT_FILE, [p], "#ff4fd8")
