"""Models every attachment and tech upgrade, and exports them for the game.

    blender -b --factory-startup --python build_gear.py

Writes ../<id>/<id>_<tier>.glb, ../tech/<id>.glb and gear.blend.

Blender axes: X forward, Y left, Z up. The parts of a model that the game places one by
one (see scripts/gear_rig.gd) are separate objects, with these origins and units:
  weapons  "gun": up to 1 long, sitting on z = 0, centred on x = 0.
           "post": what holds it up, 1 tall from z = 0. The game stretches it.
  armour   "band_0".. from back to front: arches over a body 1 in half width and 1 from
           the ridge down to its widest point, which is z = 0.
  flesh    "left" and "right": 1 long, origin on the skin, reaching out sideways.
  shield   "left" and "right": up to 1 tall, origin on the skin, reaching up and out.
  bomb     "left" and "right": up to 1 long, nose forward, origin on the skin, sitting on z = 0.
Every part has dark ink edges: a slightly larger shell, inside out, that shows only
around the outline.
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

INK, BLACK, DARK, STEEL, LIGHT = "#0d0b12", "#1b1c25", "#2f3444", "#515a70", "#8b95ad"
ORANGE, BONE, WHITE, RED, GOLD = "#f0951c", "#d9d2bd", "#e4e7ee", "#c8372d", "#f2b632"
GLOW = {"laser": "#4de6ff", "rockets": "#ff9933", "shredder": "#ff5966", "plasma": "#cc80ff",
        "shield": "#3fb4ff", "armour": "#ff8a1a", "flesh": "#4dff70", "bomb": "#ff3b2e"}
SOLID, LIT, CORE, OUTLINE = range(4)
# How square the armour's arch is: 2 is an ellipse. gear_rig.gd's table is measured for this.
SQUARE = 2.4


def linear(colour):
    c = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [k / 12.92 if k < .04045 else ((k + .055) / 1.055) ** 2.4 for k in c]


def mix(a, b, t):
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#%02x%02x%02x" % tuple(round(p + (q - p) * t) for p, q in zip(a, b))


# ------------------------------------------------------------------ building
class Piece:
    """One exported object, built from simple closed parts."""

    def __init__(self, name, ink=.010):
        self.name, self.ink = name, ink
        self.verts, self.faces, self.colours, self.mats = [], [], [], []

    def add(self, bm, colour, mat=SOLID, bevel=0.0, edge=None, ink=True):
        """Takes over a bmesh. Its bevelled edges get a lighter colour, like a drawn highlight."""
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        rims = set()
        if bevel:
            bm.normal_update()
            sharp = [e for e in bm.edges if e.calc_face_angle(0) > math.radians(35)]
            rims = set(bmesh.ops.bevel(bm, geom=sharp, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)["faces"])
        bm.normal_update()
        edge = edge or mix(colour, "#ffffff", .30)
        first = len(self.verts)
        bm.verts.index_update()
        self.verts += [v.co.copy() for v in bm.verts]
        shell = len(self.verts)
        if ink:
            self.verts += [v.co + v.normal * self.ink * min(v.calc_shell_factor(), 1.6) for v in bm.verts]
        for f in bm.faces:
            own = [v.index for v in f.verts]
            base = linear(edge if f in rims else colour)
            # Light from above, painted in so the parts read even in flat light
            shade = 1 + .16 * f.normal.z if mat == SOLID else 1
            self.faces.append([first + i for i in own])
            self.colours.append([min(c * shade, 1) for c in base] if mat == SOLID else [1, 1, 1])
            self.mats.append(mat)
            if not ink:
                continue
            self.faces.append([shell + i for i in reversed(own)])
            self.colours.append([1, 1, 1])
            self.mats.append(OUTLINE)
        bm.free()

    def box(self, at, size, colour=DARK, mat=SOLID, bevel=.012, turn=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(at) @ (turn or Matrix()) @ Matrix.Diagonal((*size, 1)))
        self.add(bm, colour, mat, min(bevel, min(size) * .3))

    def lathe(self, a, b, profile, colour=STEEL, mat=SOLID, sides=10, bevel=0.0, flat=1.0):
        """Spins (distance 0-1 along a-b, radius) pairs around the line from a to b."""
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.cross(Vector((0, 0, 1)) if abs(axis.z) < .9 else Vector((1, 0, 0))).normalized()
        w = axis.cross(u)
        bm = bmesh.new()
        rings = []
        for t, r in profile:
            c = a.lerp(b, t)
            rings.append([bm.verts.new(c)] if r <= 0 else
                         [bm.verts.new(c + u * math.cos(k) * r + w * math.sin(k) * r * flat)
                          for k in (math.tau * (i + .5) / sides for i in range(sides))])
        for p, q in zip(rings, rings[1:]):
            for i in range(sides):
                corners = [p[i - 1], p[i], q[i], q[i - 1]] if len(p) > 1 and len(q) > 1 else \
                    [p[i - 1], p[i], q[0]] if len(p) > 1 else [p[0], q[i], q[i - 1]]
                bm.faces.new(corners)
        for ring in (rings[0], rings[-1]):
            if len(ring) > 1:
                bm.faces.new(ring)
        self.add(bm, colour, mat, bevel)

    def rod(self, a, b, r, colour=STEEL, mat=SOLID, sides=10, tip=None, bevel=0.0):
        self.lathe(a, b, [(0, r), (1, r if tip is None else tip)], colour, mat, sides, bevel)

    def capsule(self, a, b, r, colour, mat=SOLID, sides=10):
        long = (Vector(b) - Vector(a)).length
        e = r / long
        self.lathe(a, b, [(0, 0), (e * .13, r * .5), (e * .5, r * .87), (e, r), (1 - e, r), (1 - e * .5, r * .87), (1 - e * .13, r * .5), (1, 0)],
                   colour, mat, sides)

    def ball(self, at, r, colour, mat=SOLID, sides=10):
        up = Vector((0, 0, r))
        self.lathe(Vector(at) - up, Vector(at) + up, [(.5 - .5 * math.cos(math.pi * i / 6), r * math.sin(math.pi * i / 6)) for i in range(7)],
                   colour, mat, sides)

    def ring(self, at, axis, big, small, colour=STEEL, mat=SOLID, sides=14, around=5, start=0.0, end=math.tau):
        """A hoop, or part of one."""
        at, axis = Vector(at), Vector(axis).normalized()
        u = axis.cross(Vector((0, 0, 1)) if abs(axis.z) < .9 else Vector((1, 0, 0))).normalized()
        w = axis.cross(u)
        closed = end - start > math.tau - .01
        bm = bmesh.new()
        hoops = []
        for i in range(sides if closed else sides + 1):
            k = start + (end - start) * i / sides
            out = u * math.cos(k) + w * math.sin(k)
            hoops.append([bm.verts.new(at + out * (big + small * math.cos(j)) + axis * small * math.sin(j))
                          for j in (math.tau * (n + .5) / around for n in range(around))])
        for i in range(len(hoops) if closed else sides):
            p, q = hoops[i], hoops[(i + 1) % len(hoops)]
            for j in range(around):
                bm.faces.new([p[j - 1], p[j], q[j], q[j - 1]])
        if not closed:
            bm.faces.new(hoops[0])
            bm.faces.new(hoops[-1])
        self.add(bm, colour, mat)

    def slab(self, points, thick, colour=DARK, mat=SOLID, bevel=.012, at=(0, 0, 0), turn=None):
        """A flat outline of (x, z) points, given thickness along y, then turned and moved."""
        bm = bmesh.new()
        place = Matrix.Translation(at) @ (turn or Matrix())
        a, b = ([bm.verts.new(place @ Vector((x, y, z))) for x, z in points] for y in (-thick / 2, thick / 2))
        bm.faces.new(a)
        bm.faces.new(b)
        for i in range(len(points)):
            bm.faces.new([a[i - 1], a[i], b[i], b[i - 1]])
        self.add(bm, colour, mat, bevel)

    def tube(self, points, r, colour=BLACK, mat=SOLID, sides=5):
        """A bent hose through the points, rounded off."""
        path = [Vector(p) for p in points]
        for _ in range(2):
            path = [path[0]] + [p.lerp(q, t) for p, q in zip(path, path[1:]) for t in (.25, .75)] + [path[-1]]
        bm = bmesh.new()
        hoops = []
        side = Vector((0, 0, 1)) if abs((path[1] - path[0]).normalized().z) < .9 else Vector((0, 1, 0))
        for i, p in enumerate(path):
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            u = along.cross(side).normalized()
            side = u.cross(along)
            hoops.append([bm.verts.new(p + (u * math.cos(k) + side * math.sin(k)) * r) for k in (math.tau * n / sides for n in range(sides))])
        for p, q in zip(hoops, hoops[1:]):
            for j in range(sides):
                bm.faces.new([p[j - 1], p[j], q[j], q[j - 1]])
        bm.faces.new(hoops[0])
        bm.faces.new(hoops[-1])
        self.add(bm, colour, mat)

    def arch(self, a0, a1, x0, x1, low, high, colour, mat=SOLID, bevel=.02, steps=2, skew=0.0, ink=True):
        """A curved plate over the back, between two angles from the top (in degrees)."""
        bm = bmesh.new()
        grid = []
        for i in range(steps + 1):
            row = []
            for x, lean in ((x0, 0), (x1, skew)):
                t = math.radians(a0 + (a1 - a0) * i / steps + lean)
                for r in (low, high):
                    row.append(bm.verts.new((x, *arch_point(t, r))))
            grid.append(row)
        for p, q in zip(grid, grid[1:]):
            for i, j in ((0, 1), (1, 3), (3, 2)):  # open underneath, where nobody sees
                bm.faces.new([p[i], p[j], q[j], q[i]])
        for row in (grid[0], grid[-1]):
            bm.faces.new([row[0], row[1], row[3], row[2]])
        self.add(bm, colour, mat, bevel, ink=ink)

    def mirrored(self, name):
        twin = Piece(name, self.ink)
        twin.verts = [Vector((v.x, -v.y, v.z)) for v in self.verts]
        twin.faces = [f[::-1] for f in self.faces]
        twin.colours, twin.mats = self.colours, self.mats
        return twin


def arch_point(t, r):
    s, c = math.sin(t), math.cos(t)
    y = math.copysign(abs(s) ** (2 / SQUARE), s) if abs(t) < math.pi / 2 else math.copysign(1, t)
    # Below the widest point the plates hang straight down
    z = abs(c) ** (2 / SQUARE) if abs(t) < math.pi / 2 else -(abs(t) - math.pi / 2)
    return y * r, z * r if z > 0 else z


def material(name, base, glow=0.0, colours=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 1
    bsdf.inputs["Specular IOR Level"].default_value = 0
    bsdf.inputs["Base Color"].default_value = (*linear(base), 1)
    if colours:
        node = tree.nodes.new("ShaderNodeVertexColor")
        node.layer_name = "Col"
        tree.links.new(node.outputs[0], bsdf.inputs["Base Color"])
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*linear(base), 1)
        bsdf.inputs["Emission Strength"].default_value = glow
        bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    mat.use_backface_culling = True
    return mat


def export(path, pieces, glow, places=None):
    """`places` positions pieces as (location, scale) for when the model is shown on its own."""
    name = os.path.splitext(os.path.basename(path))[0]
    folder = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(folder)
    mats = [material(name + "_steel", "#ffffff", colours=True), material(name + "_glow", glow, 1.0),
            material(name + "_core", mix(glow, "#ffffff", .72), 1.0), material(name + "_ink", INK)]
    bpy.ops.object.select_all(action="DESELECT")
    count = 0
    for piece in pieces:
        me = bpy.data.meshes.new(name + "_" + piece.name)
        me.from_pydata(piece.verts, [], piece.faces)
        # Ink first: Godot 4.7 ignores the painted colours of a mesh's first material
        used = sorted(set(piece.mats), reverse=True)
        for m in used:
            me.materials.append(mats[m])
        me.polygons.foreach_set("material_index", [used.index(m) for m in piece.mats])
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        col.data.foreach_set("color", [k for f, c in zip(piece.faces, piece.colours) for _ in f for k in (*c, 1)])
        me.color_attributes.active_color = col
        me.shade_flat()
        ob = bpy.data.objects.new(name + "_" + piece.name, me)
        folder.objects.link(ob)
        if places:
            ob.location, ob.scale = places[piece.name]
        ob.select_set(True)
        count += sum(len(f) - 2 for f in piece.faces)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # Godot reads the part names, which must not carry the model's own name or a .001
    for ob in folder.objects:
        ob.name = ob.name[len(name) + 1:]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True,
                              export_animations=False, export_vertex_color="ACTIVE", export_skins=False)
    for ob in folder.objects:
        ob.name = name + "_" + ob.name
    print("GEAR %-14s %5d triangles" % (name, count))
    assert count < 5000, name


# ------------------------------------------------------------------ weapons
def turn(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def post():
    p = Piece("post", .008)
    p.lathe((0, 0, 0), (0, 0, 1), [(0, .11), (.22, .11), (.34, .065), (.80, .055), (.9, .085), (1, .085)], DARK, sides=8)
    return p


def sled(g, back, front, wide):
    """The rail under a gun, long enough for the post to hold it anywhere."""
    g.box(((back + front) / 2, 0, .022), (front - back, wide, .044), BLACK)
    for s in (-1, 1):
        g.box(((back + front) / 2, s * wide * .5, .036), (front - back - .06, .024, .036), STEEL)


def laser(tier):
    g = Piece("gun")
    size = (.84, .92, 1.0)[tier - 1]
    back, front = -size / 2, size / 2
    wide, tall = (.13, .20, .25)[tier - 1], (.13, .155, .19)[tier - 1]
    mid = .05 + tall / 2
    sled(g, back + .05, front - .28, wide * .8)
    # Wedge-shaped housing, tall at the back
    g.slab([(back, .05), (back + .42, .05), (back + .50, .05 + tall * .35), (back + .44, .05 + tall * .85),
            (back + .12, .05 + tall), (back, .05 + tall * .7)], wide, STEEL, bevel=.016)
    for s in (-1, 1):
        g.box((back + .22, s * wide / 2, mid), (.26, .018, tall * .50), BLACK, bevel=.006)
        g.box((back + .22, s * (wide / 2 + .008), mid), (.22, .018, tall * .24), mat=LIT, bevel=.005)
    for k in range(3 + tier):
        g.box((back + .09 + k * .055, 0, .05 + tall), (.022, wide * .7, .05), DARK, bevel=.005)
    barrels = {1: [(0, .062)], 2: [(-.062, .052), (.062, .052)], 3: [(-.095, .046), (.095, .046)]}[tier]
    for y, r in barrels:
        z = mid - .01
        g.rod((back + .40, y, z), (front - .10, y, z), r * .62, DARK, sides=8)
        for k in range(2 + tier):
            x = back + .50 + k * (.075 if tier < 3 else .062)
            g.rod((x, y, z), (x + .026, y, z), r * .95, LIT and GLOW["laser"], LIT, 8)
        g.lathe((front - .15, y, z), (front, y, z), [(0, r * .8), (.3, r * 1.25), (1, r * 1.25)], STEEL, sides=8, bevel=.008)
        g.rod((front - .01, y, z), (front + .012, y, z), r * .85, "#ffffff", CORE, 8)
    if tier == 3:
        # The main lens: a third, far bigger barrel above the pair
        z = mid + .075
        g.rod((back + .36, 0, z), (front - .12, 0, z), .062, BLACK, sides=8)
        for k in range(4):
            x = back + .50 + k * .078
            g.ring((x, 0, z), (1, 0, 0), .074, .017, "#ffffff", LIT, 10)
        g.lathe((front - .19, 0, z), (front + .02, 0, z), [(0, .07), (.35, .115), (1, .105)], LIGHT, sides=8, bevel=.01)
        g.rod((front + .01, 0, z), (front + .034, 0, z), .080, "#ffffff", CORE, 8)
        g.capsule((back - .02, 0, .05 + tall * .55), (back + .12, 0, .05 + tall * .55), .068, "#ffffff", LIT, 8)
    if tier == 2:
        g.box((back + .02, 0, mid), (.07, wide * .6, tall * .5), mat=LIT)
    return [g, post()]


def rockets(tier):
    g = Piece("gun")
    size = (.70, .78, .86)[tier - 1]
    back, front = -size / 2, size / 2
    rows, cols, pitch = ((2, 2, .098), (2, 2, .098), (3, 2, .092))[tier - 1]
    pods = (0,) if tier == 1 else (-.145, .145) if tier == 2 else (-.150, .150)
    wide, tall = cols * pitch + .045, rows * pitch + .045
    sled(g, back + .05, front - .10, .12)
    tilt = turn("Y", -5)
    if len(pods) > 1:
        g.box((-.02, 0, .10), (.24, .20, .11), DARK)
        g.box((-.02, 0, .165), (.15, .08, .035), mat=LIT)
        g.ring((back + .16, 0, .13), (0, 1, 0), .06, .02, STEEL, sides=10)
    for y in pods:
        at = Vector((0, y, .055 + tall / 2))
        g.box(at + Vector((-.03, 0, 0)), (size - .06, wide, tall), STEEL, bevel=.020, turn=tilt)
        g.box(at + tilt @ Vector((front - .055, 0, 0)), (.07, wide + .03, tall + .03), DARK, bevel=.016, turn=tilt)
        g.box(at + tilt @ Vector((back + .05, 0, 0)), (.09, wide + .024, tall + .024), DARK, bevel=.016, turn=tilt)
        # Orange flash and hazard bars along the outside
        for s in (-1, 1):
            g.box(at + tilt @ Vector((-.03, s * wide / 2, 0)), (size * .50, .016, tall * .5), ORANGE, bevel=.005, turn=tilt)
            for k in range(3):
                g.box(at + tilt @ Vector((-.03 + (k - 1) * size * .15, s * (wide / 2 + .006), 0)), (.045, .016, tall * .5), BLACK, bevel=0,
                      turn=tilt)
        g.box(at + tilt @ Vector((-.04, 0, tall / 2)), (size * .42, wide * .35, .022), mat=LIT, bevel=.006, turn=tilt)
        for i in range(rows):
            for j in range(cols):
                o = Vector((0, (j - (cols - 1) / 2) * pitch, (i - (rows - 1) / 2) * pitch))
                a, b, c = (at + tilt @ (o + Vector((x, 0, 0))) for x in (front - .03, front - .010, front + .085))
                g.rod(a, b, .044, "#ffffff", LIT, 8)
                g.lathe(a, c, [(0, .031), (.50, .031), (.80, .018), (1, 0)], WHITE if (i + j) % 2 else RED, sides=8)
    if tier == 3:
        # Seeker radar over the middle
        g.rod((.02, 0, .12), (.02, 0, .40), .024, DARK, sides=6)
        g.lathe((.0, 0, .42), (.07, 0, .43), [(0, .03), (.6, .085), (1, .10)], LIGHT, sides=10)
        g.rod((.068, 0, .43), (.082, 0, .432), .062, "#ffffff", CORE, 10)
        for y in pods:
            for s in (-1, 1):
                g.slab([(back + .02, 0), (back + .20, 0), (back + .02, .09)], .02, RED, at=(0, y + s * wide * .4, .05 + tall - .02))
    return [g, post()]


def shredder(tier):
    g = Piece("gun")
    size = (.82, .90, 1.0)[tier - 1]
    back, front = -size / 2, size / 2
    guns, count = ((0,), (0,), (-.115, .115))[tier - 1], (3, 5, 5)[tier - 1]
    spread, r = (.046, .070, .064)[tier - 1], (.028, .029, .027)[tier - 1]
    body = (.075, .108, .10)[tier - 1]
    z = .055 + body
    sled(g, back + .05, front - .36, .13 if tier < 3 else .24)
    for y in guns:
        g.lathe((back + .03, y, z), (back + .40, y, z), [(0, body * .7), (.12, body), (.8, body), (1, body * .72)], STEEL, sides=8, bevel=.010)
        g.rod((back + .15, y, z), (back + .20, y, z), body * 1.12, "#ffffff", LIT, 8)
        g.rod((back + .26, y, z), (back + .33, y, z), body * 1.12, DARK, sides=8, bevel=.008)
        g.rod((back + .36, y, z), (front - .06, y, z), spread * .5, BLACK, sides=6)
        for k in range(count):
            a = math.tau * k / count + math.pi / 2
            o = Vector((0, math.cos(a) * spread, math.sin(a) * spread))
            p = Vector((0, y, z)) + o
            g.rod(p + Vector((back + .36, 0, 0)), p + Vector((front - .07, 0, 0)), r, LIGHT, sides=6)
            g.rod(p + Vector((front - .08, 0, 0)), p + Vector((front, 0, 0)), r * 1.12, "#ffffff", LIT, 6)
        for x in ((front - .20,), (front - .20, front - .38), (front - .20, front - .38))[tier - 1]:
            g.rod((x, y, z), (x + .035, y, z), spread + r + .012, DARK, sides=10, bevel=.006)
    # Drums of flechettes on the sides
    for s in ((1,), (-1, 1), (-1, 1))[tier - 1]:
        y = s * (body + .05 if tier < 3 else .115 + body + .035)
        drum = (.072, .088, .105)[tier - 1]
        x = back + .24
        g.rod((x, y - .045, z - .01), (x, y + .045, z - .01), drum, DARK, sides=10, bevel=.010)
        g.rod((x, y + s * .040, z - .01), (x, y + s * .054, z - .01), drum * .55, "#ffffff", LIT, 10)
    if tier > 1:
        g.box((back + .20, 0, z + body + .01), (.22, .07, .05), DARK)
        g.box((back + .24, 0, z + body + .04), (.10, .045, .035), mat=CORE, bevel=.006)
    if tier == 3:
        # Muzzle shroud with a cutter's teeth
        for y in guns:
            for k in range(3):
                a = math.radians(90 + (k - 1) * 58)
                g.box((back + .47, y + math.cos(a) * .11, z + math.sin(a) * .11), (.16, .030, .030), RED, bevel=.007, turn=turn("X", math.degrees(a) - 90))
    return [g, post()]


def plasma(tier):
    g = Piece("gun")
    size = (.80, .90, 1.0)[tier - 1]
    back, front = -size / 2, size / 2
    core, coils = (.050, .062, .076)[tier - 1], (3, 4, 6)[tier - 1]
    hoop = core + (.034, .042, .050)[tier - 1]
    z = .06 + hoop + .012
    sled(g, back + .05, front - .20, .13)
    # Bare glowing chamber wrapped in fat coils
    start, end = back + .27, front - .15
    g.rod((back + .20, 0, z), (front - .06, 0, z), core, "#ffffff", LIT, 10)
    for k in range(coils):
        x = start + (end - start) * k / (coils - 1)
        g.ring((x, 0, z), (1, 0, 0), hoop, (.024, .024, .022)[tier - 1], LIGHT if k % 2 else STEEL, sides=12)
    for s in (-1, 1):
        g.box(((start + end) / 2, s * hoop, z - hoop * .55), (end - start + .06, .035, .045), DARK)
    g.lathe((back, 0, z), (back + .23, 0, z), [(0, hoop * .7), (.2, hoop * 1.12), (.8, hoop * 1.12), (1, hoop * .8)], DARK, sides=8, bevel=.012)
    g.rod((back - .012, 0, z), (back + .01, 0, z), hoop * .5, "#ffffff", CORE, 8)
    g.lathe((front - .11, 0, z), (front, 0, z), [(0, core * 1.15), (1, core * (1.7 + .15 * tier))], STEEL, sides=10, bevel=.008)
    g.rod((front - .008, 0, z), (front + .012, 0, z), core * (1.25 + .12 * tier), "#ffffff", CORE, 10)
    if tier > 1:
        for s in (-1, 1):
            # Feed tanks beside the breech
            y = s * (hoop + .055)
            g.capsule((back + .02, y, z - .02), (back + .27, y, z - .02), .045 + .008 * tier, "#ffffff", LIT, 8)
            g.rod((back + .11, y, z - .02), (back + .16, y, z - .02), .055 + .008 * tier, DARK, sides=8)
    if tier == 3:
        # Prongs that hold the ball of plasma at the muzzle
        for k in range(3):
            a = math.radians(90 + 120 * k)
            o = Vector((0, math.cos(a), math.sin(a)))
            g.tube([Vector((front - .10, 0, z)) + o * .10, Vector((front - .02, 0, z)) + o * .17, Vector((front + .09, 0, z)) + o * .12,
                    Vector((front + .13, 0, z)) + o * .05], .022, LIGHT)
        g.ball((front + .06, 0, z), .074, "#ffffff", CORE, 8)
        for k in range(3):
            g.slab([(back + .02, 0), (back + .20, 0), (back + .05, .09)], .022, STEEL, at=(k * .035, (k - 1) * .075, z + hoop * .95))
    return [g, post()]


# ------------------------------------------------------------------ defences
def armour(tier):
    bands = []
    for n in range(2 + tier):
        b = Piece("band_%d" % n, .022)
        half, low, high = .42, 1.02, (1.12, 1.16, 1.20)[tier - 1]
        # Plates from the ridge outwards: (from, to) in degrees
        plates = {1: [(20, 62)], 2: [(18, 56), (60, 94)], 3: [(18, 54), (58, 90), (94, 122)]}[tier]
        b.arch(-15, 15, -half, half, low, high + .05, DARK, steps=2, bevel=.035)
        b.arch(-8, 8, -half * .55, half * .55, high + .02, high + .075, "#ffffff", LIT, steps=2, bevel=.012)
        for s in (-1, 1):
            for i, (a, c) in enumerate(plates):
                a, c = a * s, c * s
                b.arch(a, c, -half, half, low, high, STEEL if i else DARK, bevel=.035)
                m, w = (a + c) / 2, (c - a) * .34
                striped = i == len(plates) - 1 if tier < 3 else i > 0
                b.arch(m - w, m + w, -half * .68, half * .68, high - .02, high + .022, ORANGE, bevel=0, ink=False)
                if striped:
                    # Hazard chevrons, one arm on each half of the plate
                    for k in range(2):
                        e = m - w * .72 + k * w * .84
                        for x0, x1, lean in ((-half * .68, 0, w * .42), (half * .68, 0, w * .42)):
                            b.arch(e, e + w * .40, x0, x1, high, high + .034, BLACK, bevel=0, steps=1, skew=lean, ink=False)
            if tier == 3:
                # Spikes along the shoulder and a hot seam under the lowest plate
                y, z = arch_point(math.radians(38 * s), high)
                b.rod((0, y, z), (-.16, y + s * .16, z + .34), .10, BONE, sides=6, tip=.004)
                b.arch(90.5 * s, 93.5 * s, -half * .9, half * .9, low, high - .02, "#ffffff", LIT, bevel=0, steps=1, ink=False)
            if tier == 2:
                y, z = arch_point(math.radians(37 * s), high)
                b.rod((0, y * .98, z * .98), (0, y * 1.05, z * 1.05), .10, LIGHT, sides=6, bevel=.02)
        bands.append(b)
    return bands


def flesh(tier):
    t = Piece("left", .011)
    r = (.150, .150, .165)[tier - 1]
    long = (.80, .92, 1.0)[tier - 1]
    y = r + .035
    rows = {1: [(y, 0)], 2: [(y, .15), (y, -.17)], 3: [(y, .18), (y, -.18), (y + r * 1.45, 0)]}[tier]
    t.box((0, .015, 0), (long * .62, .05, .26 if tier == 1 else .56), BLACK)
    for n, (out, z) in enumerate(rows):
        shift = -.04 if n == 2 else 0
        a, b = Vector((shift - long / 2, out, z)), Vector((shift + long / 2, out, z))
        t.rod(a, b, r * .90, "#ffffff", LIT, 8)
        # Steel caps, straps, and a bright bubble line where the liquid shows
        t.lathe(a, b, [(-.015, r * .45), (.02, r * .8), (.10, r * 1.04), (.17, r * 1.04)], STEEL, sides=8)
        t.lathe(b, a, [(-.015, r * .45), (.02, r * .8), (.10, r * 1.04), (.17, r * 1.04)], STEEL, sides=8)
        t.rod((shift - .035, out, z), (shift + .035, out, z), r * 1.06, DARK, sides=8)
        for x in (-.18, .18):
            t.box((shift + x * long / .92, out + r * .88, z + r * .25), (.13, .03, .035), mat=CORE, bevel=.005)
    if tier > 1:
        # Hoses looping between the tanks
        for x in (-1, 1):
            t.tube([(x * long * .47, y, rows[0][1]), (x * (long * .47 + .13), y, rows[0][1] - .02), (x * (long * .47 + .13), y, rows[1][1] + .02),
                    (x * long * .47, y, rows[1][1])], .032, RED)
    else:
        t.tube([(.38, y, 0), (.50, y, .02), (.48, y * .6, .17), (.34, .03, .20)], .030, RED)
    return [t, t.mirrored("right")]


def bomb(tier):
    b = Piece("left", .012)
    r = (.17, .19, .22)[tier - 1]
    long = (.74, .86, 1.0)[tier - 1]
    z = r + .07
    back, front = Vector((-long / 2, 0, z)), Vector((long / 2, 0, z))
    # Cradle and straps
    b.box((0, 0, .035), (long * .5, r * 1.3, .07), BLACK)
    for x in (-.13, .13):
        b.rod((x * long - .022, 0, z), (x * long + .022, 0, z), r * 1.05, BLACK)
    # Body: a fat teardrop with a painted nose and a fuse that glows
    b.lathe(back, front, [(0, r * .32), (.22, r * .62), (.40, r * .97), (.52, r), (.72, r * .98)], (STEEL, DARK, DARK)[tier - 1])
    b.lathe(back, front, [(.72, r * .99), (.86, r * .78), (.95, r * .42)], (ORANGE, ORANGE, RED)[tier - 1])
    b.rod(back.lerp(front, .94), back.lerp(front, 1.0), r * .30, "#ffffff", LIT, 8)
    # Tail: fins in a cross, held by a ring on the bigger ones
    for k in range(4):
        b.slab([(-long / 2 - .02, 0), (-long / 2 + long * .30, 0), (-long / 2 + long * .10, r * 1.05), (-long / 2 - .02, r * 1.05)], .028,
               (RED, ORANGE, BONE)[tier - 1], at=(0, 0, z), turn=turn("X", 45 + 90 * k))
    if tier > 1:
        b.ring((-long / 2 + .035, 0, z), (1, 0, 0), r * .95, .024, STEEL, sides=12)
        # Warning lights on both flanks
        for s in (-1, 1):
            b.box((0, s * r * .98, z), (long * .16, .05, .07), mat=LIT, bevel=.008)
    if tier == 3:
        # A hazard band, and an arming box with a wire to the nose
        for k in range(8):
            t = math.tau * (k + .5) / 8
            b.box((long * .13 + .075, math.sin(t) * r, z + math.cos(t) * r), (.05, .085, .03), GOLD if k % 2 else BLACK, bevel=0, turn=turn("X", -math.degrees(t)))
        b.box((-.02, 0, z + r + .03), (.22, .15, .08), STEEL)
        b.box((-.02, 0, z + r + .075), (.13, .08, .02), mat=CORE, bevel=.004)
        b.tube([(.08, 0, z + r + .03), (.20, 0, z + r + .07), (.33, 0, z + r * .8), (.42, 0, z + r * .45)], .018, RED)
    return [b, b.mirrored("right")]


def hexagon(r, start=0):
    return [(r * math.cos(math.radians(60 * k + start)), r * math.sin(math.radians(60 * k + start))) for k in range(6)]


def shield(tier):
    p = Piece("left", .014)
    tall, r = (.50, .62, .74)[tier - 1], (.21, .27, .33)[tier - 1]
    out = tall * .85  # wide enough to clear the broadest weapons
    p.box((0, .01, .02), (.34, .20, .09), BLACK)
    p.box((0, .03, .08), (.24, .15, .09), STEEL)
    p.tube([(0, .02, .06), (0, out * .35, tall * .45), (0, out * .75, tall * .75), (0, out, tall)], .052 + .006 * tier, DARK, sides=8)
    # The emitter: a glowing hexagon in a steel rim, facing out and up
    face = turn("X", 38)
    at = Vector((0, out + .03, tall))
    normal = face @ Vector((0, 1, 0))
    p.slab(hexagon(r), .08, STEEL, at=at, turn=face, bevel=.018)
    p.slab(hexagon(r * .78), .05, "#ffffff", LIT, at=at + normal * .035, turn=face, bevel=.008)
    p.slab(hexagon(r * .36), .04, "#ffffff", CORE, at=at + normal * .066, turn=face, bevel=.006)
    if tier > 1:
        # Fins on the rim's corners
        for k in range(0, 6, 3 if tier == 2 else 1):
            x, z = hexagon(r * 1.10)[k]
            spin = turn("Y", -60 * k)
            p.box(at + face @ Vector((x, .02, z)), (r * .42, .075, .10), DARK, turn=face @ spin)
        p.ring((0, out * .52, tall * .60), (0, .5, .6), .11, .026, "#ffffff", LIT, 10)
    if tier == 3:
        # A ring floating in front that focuses the field
        p.ring(at + normal * .17, normal, r * .72, .030, "#ffffff", CORE, 12)
        for k in range(3):
            x, z = [c * .72 for c in hexagon(r, 30)[k * 2]]
            p.rod(at + face @ Vector((x, 0, z)), at + face @ Vector((x, .19, z)), .026, LIGHT, sides=6)
    return [p, p.mirrored("right")]


# ------------------------------------------------------------------ tech, for the shop only
def plinth(glow=True):
    p = Piece("model", .011)
    p.lathe((0, 0, 0), (0, 0, .09), [(0, .46), (.6, .46), (1, .42)], DARK, sides=6, bevel=.012)
    if glow:
        p.lathe((0, 0, .02), (0, 0, .05), [(0, .468), (1, .468)], "#ffffff", LIT, 6)
    return p


def servos():
    p = plinth()
    hip, knee, ankle, toe = Vector((-.10, 0, .98)), Vector((.17, 0, .62)), Vector((-.17, 0, .32)), Vector((.02, 0, .13))
    for a, b, r in ((hip, knee, .085), (knee, ankle, .066), (ankle, toe, .055)):
        d = (b - a).normalized()
        p.lathe(a + d * .06, b - d * .05, [(0, r * .8), (.2, r * 1.15), (.8, r), (1, r * .75)], STEEL, sides=8, bevel=.010)
    for at, r in ((hip, .115), (knee, .10), (ankle, .078)):
        p.rod(at - Vector((0, .10, 0)), at + Vector((0, .10, 0)), r, DARK, sides=10, bevel=.012)
        for s in (-1, 1):
            p.rod(at + Vector((0, s * .095, 0)), at + Vector((0, s * .115, 0)), r * .58, ORANGE, sides=10)
            p.rod(at + Vector((0, s * .11, 0)), at + Vector((0, s * .125, 0)), r * .32, "#ffffff", CORE, 8)
    # Pistons behind the thigh and shin
    for s in (-1, 1):
        o = Vector((0, s * .055, 0))
        for a, b in ((Vector((-.22, 0, .90)), Vector((-.02, 0, .60))), (Vector((.13, 0, .50)), Vector((-.06, 0, .25)))):
            p.rod(a + o, a.lerp(b, .55) + o, .034, DARK, sides=8)
            p.rod(a.lerp(b, .5) + o, b + o, .018, "#ffffff", LIT, 6)
        p.box((-.21, s * .055, .92), (.12, .05, .05), DARK)
    for y in (-.11, 0, .11):
        p.lathe((.0, y * .5, .135), (.30, y * 1.7, .115), [(0, .042), (.7, .040), (1, .030)], DARK, sides=6)
        p.lathe((.28, y * 1.65, .118), (.42, y * 1.95, .095), [(0, .036), (1, 0)], BONE, sides=6)
    return p


def claws():
    p = plinth()
    p.lathe((-.05, 0, .08), (-.02, 0, .34), [(0, .20), (.7, .14), (1, .17)], STEEL, sides=8, bevel=.012)
    p.box((0, 0, .40), (.20, .60, .16), DARK, bevel=.03)
    p.box((.10, 0, .40), (.02, .48, .05), mat=LIT)
    for k, y in enumerate((-.21, 0, .21)):
        big = 1.0 if y == 0 else .86
        outer = [(-.07, .42), (-.12 * big, .66 * big), (-.03 * big, .90 * big), (.18 * big, 1.05 * big), (.50 * big, 1.10 * big)]
        inner = [(.24 * big, .96 * big), (.09 * big, .82 * big), (.02 * big, .63 * big), (.05, .42)]
        p.slab(outer + inner, .075, LIGHT, at=(0, y, 0), bevel=.014)
        # The cutting edge
        rim = [(.50 * big, 1.10 * big), *inner[:-1]]
        shifted = [(x + .035, z - .035) for x, z in rim[1:]]
        p.slab([(.54 * big, 1.09 * big)] + shifted + rim[:0:-1], .035, "#ffffff", LIT, at=(0, y, 0), bevel=0)
        p.rod((0, y - .055, .47), (0, y + .055, .47), .072, ORANGE, sides=8, bevel=.010)
    return p


def hide():
    p = plinth()
    # A curved swatch of woven scales on a frame, peeling over at the top
    p.box((-.12, 0, .30), (.05, .10, .50), DARK, turn=turn("Y", -10))
    r = .118
    for row in range(5):
        for col in range(5 if row % 2 == 0 else 4):
            y = (col - (2 if row % 2 == 0 else 1.5)) * r * 1.80
            up = row * r * 1.56
            lean = math.radians(-6 - row * 7)
            z = .24 + up * .96
            x = .02 - .035 * row - .012 * row * row + .10 - abs(y) ** 2 * .35
            odd = (row * 2 + col * 3) % 5
            face = Matrix.Rotation(lean, 4, "Y") @ turn("Z", 90 - math.degrees(y) * .7)
            glow = odd == 0
            p.slab(hexagon(r * .98, 30), .07, "#2c3b36", at=(x, y, z), turn=face, bevel=.016)
            p.slab(hexagon(r * .66, 30), .03, "#3f8f6a" if odd % 2 else "#5a6b52", LIT if glow else SOLID,
                   at=Vector((x, y, z)) + face @ Vector((0, -.042, 0)), turn=face, bevel=0)
    return p


def barrier():
    p = plinth()
    p.lathe((-.18, 0, .08), (-.18, 0, .36), [(0, .22), (.5, .17), (1, .20)], STEEL, sides=8, bevel=.014)
    p.ball((-.18, 0, .46), .115, "#ffffff", CORE, 8)
    for k in range(3):
        a = math.radians(60 + 120 * k)
        d = Vector((math.cos(a), math.sin(a), 0))
        at = Vector((-.18, 0, .34))
        p.tube([at + d * .17, at + d * .27 + Vector((0, 0, .10)), at + d * .20 + Vector((0, 0, .24))], .028, DARK)
    # Its wall of light: seven hexagons bowed around the front
    r = .155
    for y, z in [(0, 0)] + [(r * 1.86 * math.sin(math.radians(60 * k + 30)), r * 1.86 * math.cos(math.radians(60 * k + 30))) for k in range(6)]:
        x = .34 - (y * y + z * z) * .9
        face = turn("Z", 90 + math.degrees(y) * 1.6 * -1) @ turn("X", math.degrees(z) * -1.4)
        at = Vector((x, y, .60 + z))
        p.slab(hexagon(r * 1.0, 0), .035, "#ffffff", LIT, at=at, turn=face, bevel=.010)
        p.slab(hexagon(r * .62, 0), .05, "#ffffff", CORE if (y, z) == (0, 0) else LIT, at=at, turn=face, bevel=.008)
    return p


def medbay():
    p = plinth()
    p.box((0, 0, .36), (.62, .56, .50), WHITE, bevel=.05)
    p.box((0, 0, .15), (.68, .62, .10), STEEL, bevel=.02)
    p.box((0, 0, .63), (.68, .62, .08), STEEL, bevel=.02)
    for turned in (0, 90, 180, 270):
        t = turn("Z", turned)
        d = .325 if turned % 180 == 0 else .295
        for size in ((.05, .30, .10), (.05, .10, .30)):
            p.box(t @ Vector((d, 0, .39)), size, mat=LIT, bevel=.008, turn=t)
    # The recovery tank on the roof
    p.capsule((-.26, 0, .80), (.26, 0, .80), .145, "#ffffff", LIT, 10)
    for x in (-.25, .20):
        p.rod((x, 0, .80), (x + .06, 0, .80), .165, DARK, sides=10, bevel=.012)
    p.box((0, -.105, .88), (.22, .03, .035), mat=CORE, bevel=.005)
    p.rod((-.27, .24, .66), (-.27, .24, 1.06), .014, LIGHT, sides=5)
    p.ball((-.27, .24, 1.07), .034, RED, sides=6)
    return p


def bonds():
    p = plinth()
    for x, y, n in ((-.10, .17, 7), (.17, .20, 4), (.22, -.05, 2)):
        for k in range(n):
            o = ((k * 7) % 3 - 1) * .010
            z = .09 + k * .062
            p.lathe((x + o, y - o, z), (x + o, y - o, z + .056), [(0, .125), (1, .125)], GOLD, sides=12, bevel=.012)
        p.lathe((x, y, z + .05), (x, y, z + .066), [(0, .075), (1, .075)], "#b97a18", sides=6)
    # The bond itself: a data slate with a rising line and a seal
    t = Matrix.Translation((-.10, -.12, .50)) @ turn("Z", -14) @ turn("Y", -12)
    p.box(t @ Vector((0, 0, 0)), (.07, .50, .72), DARK, bevel=.02, turn=t.to_3x3().to_4x4())
    p.box(t @ Vector((.03, 0, 0)), (.03, .42, .64), "#efe3bd", bevel=.008, turn=t.to_3x3().to_4x4())
    for k in range(4):
        tall = .09 + .065 * k
        p.box(t @ Vector((.045, -.14 + .085 * k, -.10 + tall / 2)), (.03, .055, tall), mat=LIT, bevel=.004, turn=t.to_3x3().to_4x4())
    p.box(t @ Vector((.045, 0, .24)), (.03, .32, .05), "#4b3a22", bevel=.004, turn=t.to_3x3().to_4x4())
    p.box(t @ Vector((.045, .04, -.17)), (.03, .24, .03), "#4b3a22", bevel=.004, turn=t.to_3x3().to_4x4())
    p.rod(t @ Vector((.03, -.13, -.24)), t @ Vector((.07, -.13, -.24)), .075, RED, sides=10, bevel=.010)
    return p


def drop(p, at, r, tall, mat=LIT):
    """A falling drop, round below and drawn out to a point."""
    at = Vector(at)
    p.lathe(at, at + Vector((0, 0, tall)), [(0, 0), (.04, r * .45), (.14, r * .82), (.28, r), (.42, r * .92), (.62, r * .55), (.82, r * .2), (1, 0)],
            "#ffffff", mat, 12)


def fang(p, a, b, r, colour=BONE, mat=SOLID, bend=(0, 0, 0), sides=8):
    """A tooth from its root to its tip, bent on the way."""
    a, b = Vector(a), Vector(b)
    m = a.lerp(b, .5) + Vector(bend)
    p.lathe(a, m, [(0, r), (1, r * .72)], colour, mat, sides)
    p.lathe(m, b, [(0, r * .72), (.6, r * .36), (1, 0)], colour, mat, sides)


def foot(p, at, s, colour=STEEL):
    """A titan's three-toed foot on its shin, seen from in front."""
    at = Vector(at)
    p.lathe(at + Vector((0, 0, .16 * s)), at + Vector((-.10 * s, 0, .78 * s)), [(0, .20 * s), (.3, .15 * s), (1, .19 * s)], colour, sides=8, bevel=.014)
    p.rod(at + Vector((-.07 * s, 0, .52 * s)), at + Vector((-.08 * s, 0, .60 * s)), .21 * s, ORANGE, sides=8, bevel=.01)
    for y in (-.62, 0, .62):
        d = Vector((math.cos(y), math.sin(y), 0))
        p.lathe(at + d * .02 + Vector((0, 0, .13 * s)), at + d * .34 * s + Vector((0, 0, .08 * s)), [(0, .13 * s), (.7, .11 * s), (1, .08 * s)], DARK, sides=8)
        fang(p, at + d * .33 * s + Vector((0, 0, .08 * s)), at + d * .53 * s + Vector((0, 0, .02 * s)), .065 * s)


def blood_scent():
    p = plinth()
    drop(p, (.06, 0, .22), .25, .80)
    p.capsule((.27, .10, .40), (.25, .13, .52), .028, "#ffffff", CORE, 6)
    # Claw marks behind it, and splashes around
    for k in range(3):
        y = (k - 1) * .24
        fang(p, (-.20, y - .14, 1.02), (-.20, y + .10, .20), .050, LIGHT)
    for x, y, r in ((.20, .27, .07), (.12, -.30, .09), (.33, -.10, .05)):
        p.lathe((x, y, .085), (x, y, .115), [(0, r), (1, r * .7)], "#ffffff", LIT, 8)
    return p


def frenzy():
    p = plinth()
    # Jaws snapping shut on something bright
    for up in (1, -1):
        z = .60 + .27 * up
        p.ring((-.06, 0, z), (0, 0, 1), .27, .075, DARK if up < 0 else STEEL, sides=12, around=6, start=math.pi * .5, end=math.pi * 1.5)
        for k in range(7):
            a = math.pi * (.5 + k / 6) + math.pi
            c, s = math.cos(a) * .27, math.sin(a) * .27
            big = 1.35 if k in (2, 4) else 1.0
            fang(p, (-.06 + c, s, z - .03 * up), (-.06 + c * .94, s * .94, z - (.05 + .15 * big) * up), .044 * big)
    p.ring((-.06, 0, .87), (0, 0, 1), .27, .075, STEEL, sides=12, around=6, start=-math.pi * .5, end=math.pi * .5)
    p.ring((-.06, 0, .33), (0, 0, 1), .27, .075, DARK, sides=12, around=6, start=-math.pi * .5, end=math.pi * .5)
    p.box((-.30, 0, .60), (.10, .24, .56), DARK, bevel=.02)
    p.rod((-.30, -.17, .60), (-.30, .17, .60), .085, ORANGE, sides=10, bevel=.01)
    p.ball((-.02, 0, .60), .12, "#ffffff", LIT, 8)
    p.rod((-.10, 0, .08), (-.10, 0, .30), .09, STEEL, sides=8)
    return p


def hit_and_run():
    p = plinth()
    # Three chevrons racing off, each brighter than the last
    turned = turn("Z", 90)
    for k, (mat, colour) in enumerate(((SOLID, STEEL), (LIT, "#ffffff"), (CORE, "#ffffff"))):
        y = -.26 + .26 * k
        shape = [(-.13, .36), (.03, .36), (.17, .60), (.03, .84), (-.13, .84), (.01, .60)]
        p.slab(shape, .11, colour, mat, at=(.04, y, 0), turn=turned, bevel=.014)
    for z in (.22, .98):
        p.box((-.02, -.12, z), (.03, .52, .035), LIGHT)
    for z, a in ((.42, .16), (.60, .24), (.78, .16)):
        p.rod((.04, -.42 - a, z), (.04, -.44, z), .020, "#ffffff", LIT, 6)
    p.rod((.0, 0, .08), (.0, 0, .30), .06, DARK, sides=8)
    return p


def roar():
    p = plinth()
    p.rod((-.22, 0, .08), (-.22, 0, .50), .07, DARK, sides=8)
    # A war horn, and what comes out of it
    p.lathe((-.42, 0, .50), (.14, 0, .68), [(0, .06), (.45, .11), (.8, .20), (1, .31)], STEEL, sides=12, bevel=.012)
    p.lathe((.125, 0, .675), (.15, 0, .683), [(0, .27), (1, .27)], "#ffffff", LIT, 12)
    p.lathe((-.20, 0, .57), (-.14, 0, .59), [(0, .145), (1, .15)], ORANGE, sides=12)
    d = Vector((.56, 0, .18)).normalized()
    for k in range(3):
        p.ring(Vector((.24, 0, .715)) + d * .12 * k, d, .20 + .09 * k, .022, "#ffffff", LIT if k else CORE, 18)
    fang(p, (-.10, .13, .74), (-.24, .22, 1.02), .05)
    fang(p, (-.10, -.13, .74), (-.24, -.22, 1.02), .05)
    return p


def reactive():
    p = plinth()
    p.box((-.16, 0, .58), (.09, .66, .86), DARK, bevel=.03)
    # Tiles of plate standing off a layer that glows, one of them blowing outwards
    p.box((-.10, 0, .58), (.04, .60, .80), mat=LIT, bevel=.004)
    for i in range(3):
        for j in range(3):
            y, z = (i - 1) * .205, .58 + (j - 1) * .27
            if (i, j) == (1, 1):
                continue
            p.box((-.035, y, z), (.08, .180, .245), STEEL if (i + j) % 2 else LIGHT, bevel=.016)
            p.rod((.0, y, z), (.02, y, z), .032, DARK, sides=6)
    p.box((.27, .04, .62), (.08, .180, .245), ORANGE, bevel=.016, turn=turn("Y", 24) @ turn("X", 18))
    for k in range(8):
        a = math.tau * k / 8
        o = Vector((0, math.cos(a), math.sin(a) * 1.1))
        fang(p, Vector((-.05, 0, .58)) + o * .05, Vector((.12 + .05 * (k % 2), 0, .58)) + o * (.20 + .06 * (k % 2)), .030, "#ffffff", CORE, sides=5)
    return p


def shield_line():
    p = plinth()
    shape = [(-.17, .38), (.17, .38), (.17, .05), (.0, -.34), (-.17, .05)]
    for k in (-1, 1, 0):
        t = turn("Z", 90 + k * 14)
        at = Vector((.10 - abs(k) * .12, k * .30, .56 + (0 if k else .06)))
        n = t @ Vector((0, -1, 0))
        p.slab([(x * 1.05, z * 1.05) for x, z in shape], .07, STEEL if k else LIGHT, at=at, turn=t, bevel=.016)
        p.slab([(x * .74, z * .76) for x, z in shape], .05, "#ffffff", LIT, at=at + n * .030, turn=t, bevel=.006)
        p.rod(at + n * .02 + Vector((0, 0, .05)), at + n * .09 + Vector((0, 0, .05)), .06, ORANGE if k else GOLD, sides=8, bevel=.01)
    p.box((-.06, 0, .15), (.16, .74, .12), DARK, bevel=.02)
    return p


def earthshaker():
    p = plinth(False)
    foot(p, (-.02, 0, .10), .98)
    # Rings running out through broken ground
    for k in range(2):
        p.ring((.10, 0, .10), (0, 0, 1), .37 + .13 * k, .022, "#ffffff", CORE if k == 0 else LIT, 20)
    for k in range(9):
        a = math.tau * (k + .3) / 9
        d = Vector((math.cos(a), math.sin(a), 0))
        p.box(d * .50 + Vector((.05, 0, .10)), (.13, .10, .09 + .04 * (k % 3)), "#6b5a48" if k % 2 else "#57483b", bevel=.012,
              turn=turn("Z", math.degrees(a)) @ turn("Y", -28))
    return p


def trample():
    p = plinth()
    # A footprint stamped through a sheet of plate
    p.box((-.05, 0, .60), (.08, .78, .90), DARK, bevel=.03, turn=turn("Y", -8))
    face = turn("Y", -8)
    at = Vector((-.05, 0, .60))
    p.rod(at + face @ Vector((.03, 0, -.18)), at + face @ Vector((.065, 0, -.18)), .17, "#ffffff", LIT, 12)
    for y, z, lean in ((-.21, .12, 22), (0, .19, 0), (.21, .12, -22)):
        shape = [(-.075, -.14), (.075, -.14), (.085, .04), (.0, .22), (-.085, .04)]
        p.slab(shape, .035, "#ffffff", LIT, at=at + face @ Vector((.047, y, z)), turn=face @ turn("X", -lean) @ turn("Z", 90), bevel=0)
    for y, z, l in ((-.30, -.30, 30), (.30, -.32, -30), (.33, .36, 40), (-.33, .36, -40)):
        p.box(at + face @ Vector((.045, y, z)), (.015, .022, .20), LIGHT, bevel=0, turn=face @ turn("X", l))
    # What was in the way
    for k, y in enumerate((-.24, .05, .27)):
        p.box((.24, y, .115), (.14, .11, .05), STEEL if k % 2 else ORANGE, bevel=.01, turn=turn("Z", 25 * k))
    return p


def apex():
    p = plinth()
    # A crown of fangs
    p.lathe((0, 0, .34), (0, 0, .52), [(0, .30), (.2, .33), (.8, .33), (1, .30)], GOLD, sides=14, bevel=.012)
    for k in range(7):
        a = math.tau * k / 7
        d = Vector((math.cos(a), math.sin(a), 0))
        big = 1.0 if k else 1.25
        fang(p, d * .28 + Vector((0, 0, .50)), d * .37 + Vector((0, 0, .50 + .42 * big)), .072 * big, bend=d * .07)
        p.ball(d * .335 + Vector((0, 0, .43)), .042, "#ffffff", LIT if k % 2 else CORE, 6)
    p.lathe((0, 0, .08), (0, 0, .36), [(0, .20), (.5, .12), (1, .22)], STEEL, sides=8, bevel=.012)
    p.lathe((0, 0, .50), (0, 0, .60), [(0, .26), (1, .10)], "#7a1f2a", sides=12)
    return p


def high_ground():
    p = plinth(False)
    # Three hexes of rising ground, with a gun on the top one
    for (x, y, tall), colour in zip(((-.16, .10, .62), (.13, .20, .30), (.10, -.18, .44)), ("#5b8f4a", "#6fa45a", "#66994f")):
        p.lathe((x, y, .06), (x, y, tall), [(0, .20), (1, .20)], "#6b5a48", sides=6, bevel=.012)
        p.lathe((x, y, tall), (x, y, tall + .045), [(0, .205), (1, .195)], colour, sides=6)
    top = Vector((-.16, .10, .68))
    p.lathe(top, top + Vector((0, 0, .15)), [(0, .10), (1, .06)], DARK, sides=8)
    a, b = top + Vector((-.10, .02, .20)), top + Vector((.36, -.08, .08))
    p.lathe(a, b, [(0, .06), (.35, .075), (.4, .045), (1, .040)], STEEL, sides=8)
    p.rod(b, b.lerp(a, -.05), .032, "#ffffff", CORE, 8)
    for k in range(4):
        q = b.lerp(a, -.22 - .20 * k)
        p.ball(q, .024, "#ffffff", LIT, 6)
    p.rod(top + Vector((-.10, .08, 0)), top + Vector((-.10, .08, .46)), .014, LIGHT, sides=5)
    p.slab([(0, 0), (.24, .07), (0, .15)], .02, RED, at=top + Vector((-.09, .08, .30)))
    return p


def overwatch():
    p = plinth()
    # A watchtower whose one eye sweeps the ground
    for k in range(4):
        a = math.tau * (k + .5) / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        p.rod(d * .33 + Vector((0, 0, .08)), d * .15 + Vector((0, 0, .66)), .030, STEEL, sides=6)
        e = Vector((math.cos(a + math.tau / 4), math.sin(a + math.tau / 4), 0))
        p.rod(d * .27 + Vector((0, 0, .28)), e * .20 + Vector((0, 0, .50)), .016, LIGHT, sides=5)
    p.lathe((0, 0, .64), (0, 0, .72), [(0, .22), (1, .27)], DARK, sides=8, bevel=.012)
    p.ball((0, 0, .88), .19, STEEL, sides=10)
    p.lathe((.08, 0, .88), (.21, 0, .86), [(0, .16), (1, .14)], DARK, sides=10)
    p.rod((.20, 0, .861), (.225, 0, .857), .11, "#ffffff", LIT, 10)
    p.rod((.215, 0, .858), (.24, 0, .854), .045, "#ffffff", CORE, 8)
    p.slab([(0, 0), (.38, .13), (.38, -.13)], .02, "#ffffff", LIT, at=(.23, 0, .83), turn=turn("Y", 30) @ turn("X", 90), bevel=0)
    p.rod((0, 0, 1.05), (0, 0, 1.18), .012, LIGHT, sides=5)
    p.ball((0, 0, 1.18), .028, RED, sides=6)
    return p


def marked():
    p = plinth()
    # A dino's head in the sights
    p.lathe((-.20, 0, .10), (-.12, 0, .46), [(0, .17), (1, .12)], "#4c6b3c", sides=8)
    p.lathe((-.24, 0, .60), (.22, 0, .54), [(0, .12), (.25, .19), (.5, .15), (.9, .10), (1, .06)], "#5f8449", sides=8)
    p.lathe((-.10, 0, .46), (.17, 0, .42), [(0, .10), (1, .05)], "#4c6b3c", sides=8)
    for s in (-1, 1):
        p.ball((-.06, s * .14, .67), .035, GOLD, sides=6)
    for k in range(3):
        fang(p, (.04 + .06 * k, .06, .49), (.04 + .06 * k, .06, .42), .018)
        fang(p, (.04 + .06 * k, -.06, .49), (.04 + .06 * k, -.06, .42), .018)
    p.ring((.36, 0, .58), (1, 0, 0), .32, .024, "#ffffff", LIT, 22)
    for k in range(4):
        a = math.tau * k / 4
        d = Vector((0, math.cos(a), math.sin(a)))
        p.rod(Vector((.36, 0, .58)) + d * .19, Vector((.36, 0, .58)) + d * .44, .020, "#ffffff", CORE, 6)
    p.ball((.36, 0, .58), .028, "#ffffff", CORE, 6)
    return p


def overclock():
    p = plinth()
    # A reactor running far too hot: cracked casing, coils and a pipe letting go
    p.lathe((0, 0, .08), (0, 0, .24), [(0, .32), (1, .26)], STEEL, sides=8, bevel=.014)
    p.rod((0, 0, .22), (0, 0, .92), .17, "#ffffff", LIT, 10)
    p.rod((0, 0, .30), (0, 0, .86), .185, "#ffffff", CORE, 6)
    for k in range(4):
        p.ring((0, 0, .33 + .16 * k), (0, 0, 1), .235, .034, DARK if k % 2 else STEEL, sides=12)
    for k in range(3):
        a = math.tau * k / 3 + .5
        d = Vector((math.cos(a), math.sin(a), 0))
        p.box(d * .27 + Vector((0, 0, .56)), (.05, .09, .66), DARK, bevel=.012, turn=turn("Z", math.degrees(a)))
    p.lathe((0, 0, .88), (0, 0, 1.0), [(0, .27), (.6, .25), (1, .14)], STEEL, sides=8, bevel=.012)
    p.tube([(.12, .20, .22), (.26, .36, .36), (.20, .38, .66), (.08, .22, .84)], .040, RED)
    for k in range(5):
        a = math.tau * k / 5
        fang(p, (math.cos(a) * .09, math.sin(a) * .09, .98), (math.cos(a) * .24, math.sin(a) * .24, 1.16 + .06 * (k % 2)), .036, "#ffffff", CORE, sides=5)
    return p


def glass():
    p = plinth()
    p.lathe((0, 0, .08), (0, 0, .22), [(0, .30), (1, .24)], STEEL, sides=8, bevel=.014)
    p.box((-.04, 0, 1.0), (.26, .62, .13), DARK, bevel=.03)
    p.rod((-.16, 0, .15), (-.16, 0, 1.0), .05, DARK, sides=8)
    # Two great fangs of glass, chipped, over splinters of the same
    for s in (-1, 1):
        p.lathe((-.02, s * .19, .97), (.02, s * .19, .90), [(0, .12), (1, .125)], ORANGE, sides=8)
        fang(p, (0, s * .19, .92), (.10, s * .15, .26), .105, "#ffffff", LIT, bend=(.09, s * .02, 0), sides=6)
        p.capsule((.13, s * .16, .80), (.17, s * .15, .58), .018, "#ffffff", CORE, 5)
    for k, (x, y) in enumerate(((.20, .02), (.27, -.18), (.10, .24), (.26, .20))):
        fang(p, (x, y, .09), (x + .03, y + .04 * (-1) ** k, .24 + .04 * (k % 2)), .036, "#ffffff", LIT if k % 2 else CORE, sides=4)
    return p


def blood_money():
    p = plinth()
    for x, y, n in ((-.14, .20, 6), (-.16, -.16, 9), (.14, .24, 3), (.18, -.24, 4)):
        for k in range(n):
            o = ((k * 7) % 3 - 1) * .012
            z = .09 + k * .062
            p.lathe((x + o, y - o, z), (x + o, y - o, z + .056), [(0, .13), (1, .13)], GOLD, sides=12, bevel=.012)
    drop(p, (.06, .02, .50), .17, .56)
    p.capsule((.20, .08, .64), (.19, .10, .72), .020, "#ffffff", CORE, 6)
    # It runs down over the coins
    for x, y, r in ((.08, .02, .15), (.22, .02, .10), (.30, -.04, .07)):
        p.lathe((x, y, .085), (x, y, .12), [(0, r), (1, r * .8)], "#ffffff", LIT, 10)
    return p


def egg(p, at, s, colour, spots, lean=0.0):
    at = Vector(at)
    top = at + Vector((lean * .3, lean, .62)) * s
    p.lathe(at, top, [(0, 0), (.05, .10 * s), (.18, .20 * s), (.38, .245 * s), (.60, .21 * s), (.82, .12 * s), (.95, .045 * s), (1, 0)], colour, sides=12)
    for k in range(5):
        a = -1.1 + .55 * k
        t = .30 + .13 * (k * 2 % 4)
        r = .245 * s * (1 - abs(t - .38) * .9)
        q = at.lerp(top, t) + Vector((math.cos(a), math.sin(a), 0)) * r * .93
        p.ball(q, .034 * s, spots, sides=6)


def hatchery():
    p = plinth()
    # Two eggs in a warm nest, one of them cracking
    p.ring((0, 0, .15), (0, 0, 1), .34, .075, "#6b4f33", sides=16)
    p.ring((0, 0, .23), (0, 0, 1), .35, .050, "#8a6a45", sides=14, start=.3)
    p.lathe((0, 0, .10), (0, 0, .16), [(0, .30), (1, .28)], "#ffffff", LIT, 12)
    egg(p, (-.04, -.17, .16), .95, BONE, "#8d6b4a", -.10)
    egg(p, (.02, .17, .16), 1.15, "#cfe3d2", "#4f8f6a", .08)
    crack = [(0, .16), (.07, .10), (.02, .03), (.10, -.05), (.05, -.13), (.09, -.13), (.15, -.04), (.07, .04), (.12, .11), (.04, .18)]
    p.slab([(x - .06, z) for x, z in crack], .03, "#ffffff", CORE, at=(.305, .20, .46), turn=turn("Z", 90), bevel=0)
    return p


def salvage():
    p = plinth()
    # A crane's hook with a cog on it, over a heap of parts
    p.box((-.32, 0, .56), (.09, .12, .98), STEEL, bevel=.014)
    p.box((-.10, 0, 1.04), (.54, .10, .09), ORANGE, bevel=.014)
    for k in range(3):
        p.box((-.24 + .18 * k, 0, 1.04), (.06, .106, .094), BLACK, bevel=0, turn=turn("Y", 30))
    p.rod((.12, 0, 1.0), (.12, 0, .84), .016, LIGHT, sides=5)
    p.ring((.12, 0, .76), (0, 1, 0), .075, .024, DARK, sides=12, start=-2.6, end=2.0)
    p.ring((.12, 0, .50), (0, 1, 0), .15, .060, LIGHT, sides=14, around=4)
    for k in range(8):
        a = math.tau * k / 8
        p.box((.12 + math.cos(a) * .235, 0, .50 + math.sin(a) * .235), (.075, .09, .075), LIGHT, bevel=.01, turn=turn("Y", -math.degrees(a)))
    p.ring((.12, 0, .50), (0, 1, 0), .15, .035, "#ffffff", LIT, sides=14, around=6)
    for x, y, s, colour in ((.02, .26, .15, STEEL), (.22, .22, .11, DARK), (.02, -.27, .16, DARK), (.24, -.20, .12, STEEL), (-.14, .28, .11, ORANGE)):
        p.box((x, y, .09 + s * .4), (s, s * 1.2, s * .8), colour, bevel=.014, turn=turn("Z", x * 200))
    p.rod((.08, -.34, .19), (.36, -.10, .15), .030, "#ffffff", LIT, 6)
    return p


def black_market():
    p = plinth()
    # A crate with its lid prised up and something bright inside
    p.box((0, 0, .32), (.56, .70, .42), "#3a2f26", bevel=.016)
    for z in (.18, .34):
        p.box((.285, 0, z), (.02, .66, .10), "#5a4836", bevel=.006)
    for s in (-1, 1):
        for x in (-.25, .25):
            p.box((x, s * .32, .32), (.09, .09, .46), DARK, bevel=.010)
    p.box((0, 0, .545), (.46, .58, .03), mat=LIT, bevel=.004)
    p.box((-.16, 0, .78), (.05, .74, .60), "#4a3b2e", bevel=.012, turn=turn("Y", -24))
    for y in (-.22, .22):
        p.box((-.128, y, .79), (.03, .08, .58), DARK, bevel=.006, turn=turn("Y", -24))
    # The goods: a gun barrel and a cell poking out
    p.lathe((-.02, -.14, .52), (.16, -.22, .92), [(0, .06), (.7, .055), (.72, .075), (1, .075)], STEEL, sides=8)
    p.rod((.155, -.218, .91), (.163, -.222, .93), .05, "#ffffff", CORE, 8)
    p.capsule((.06, .12, .52), (.10, .18, .84), .085, "#ffffff", LIT, 8)
    p.rod((.075, .142, .62), (.083, .154, .68), .095, DARK, sides=8)
    # A tag with no name on it
    p.box((.31, .16, .27), (.02, .16, .20), GOLD, bevel=.006, turn=turn("X", 12))
    p.box((.323, .16, .27), (.012, .10, .10), BLACK, bevel=0, turn=turn("X", 57))
    return p


TECH = {servos: "#ffb02e", claws: "#58f0ff", hide: "#57ff9a", barrier: "#3fa9ff", medbay: "#43f07a", bonds: "#2fbf6a",
        blood_scent: "#ff2f3f", frenzy: "#ff5a36", hit_and_run: "#4de6ff", roar: "#ffb02e", reactive: "#ff8a1a", shield_line: "#3fa9ff",
        earthshaker: "#ffb347", trample: "#ff6a3c", apex: "#ff3b5c", high_ground: "#ffd84d", overwatch: "#ff4d4d", marked: "#ff4d4d",
        overclock: "#ff7a1a", glass: "#9be8ff", blood_money: "#e3263a", hatchery: "#ffc36b", salvage: "#58d0ff", black_market: "#b06bff"}


for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
for make in (laser, rockets, shredder, plasma, armour, flesh, shield, bomb):
    name = make.__name__
    for tier in (1, 2, 3):
        pieces = make(tier)
        if name == "armour":
            places = {p.name: ((i - (len(pieces) - 1) / 2) * .92, 0, 0) for i, p in enumerate(pieces)}
            places = {k: (v, (1, 1, 1)) for k, v in places.items()}
        elif name in ("flesh", "shield"):
            gap = .22 if name == "flesh" else .16
            places = {"left": ((0, gap, 0), (1, 1, 1)), "right": ((0, -gap, 0), (1, 1, 1))}
        elif name == "bomb":
            places = {"left": ((0, .27, 0), (1, 1, 1)), "right": ((0, -.27, 0), (1, 1, 1))}
        else:
            places = {"gun": ((0, 0, 0), (1, 1, 1)), "post": ((-.08, 0, -.12), (1, 1, .12))}
        export(os.path.join(OUT, name, "%s_%d.glb" % (name, tier)), pieces, GLOW[name], places)
for make, glow in TECH.items():
    export(os.path.join(OUT, "tech", make.__name__ + ".glb"), [make()], glow)

# Lay the collections out in rows, for looking through the .blend
for n, folder in enumerate(bpy.context.scene.collection.children):
    for ob in folder.objects:
        ob.location += Vector((n % 3 * 3.5, -(n // 3) * 3.0, 0))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "gear.blend"), compress=True)
