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


def targeting():
    p = plinth()
    for k in range(3):
        a = math.tau * k / 3
        p.rod((math.cos(a) * .27, math.sin(a) * .27, .08), (0, 0, .42), .030, STEEL, sides=6)
    p.ball((0, 0, .60), .20, STEEL)
    p.lathe((.10, 0, .60), (.34, 0, .60), [(0, .16), (.75, .14), (1, .165)], DARK, sides=10, bevel=.012)
    p.rod((.325, 0, .60), (.35, 0, .60), .125, "#ffffff", LIT, 10)
    p.rod((.34, 0, .60), (.36, 0, .60), .050, "#ffffff", CORE, 8)
    # The sight it projects
    p.ring((.52, 0, .60), (1, 0, 0), .30, .020, "#ffffff", LIT, 20)
    for k in range(4):
        a = math.tau * k / 4
        d = Vector((0, math.cos(a), math.sin(a)))
        p.rod(Vector((.52, 0, .60)) + d * .18, Vector((.52, 0, .60)) + d * .40, .020, "#ffffff", CORE, 6)
    p.rod((-.08, .10, .74), (-.12, .13, 1.02), .012, LIGHT, sides=5)
    p.ball((-.12, .13, 1.03), .030, "#ffffff", LIT, 6)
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


DINO = """
...............####.
..............######
..............######
..............####..
#............####...
##..........####....
.###......######....
..############.#....
....##########......
......#######.......
......###.##........
......##...#........
.......#...##.......
......##....#.......
......###...##......
"""


def camouflage():
    p = plinth()
    rows = DINO.strip().split("\n")
    s = .058
    # A raptor fading out from the tail: solid hide, then loose glowing sparks
    for j, row in enumerate(rows):
        for i, mark in enumerate(row):
            if mark != "#":
                continue
            at = Vector(((i - 9.5) * s, 0, .13 + (len(rows) - 1 - j) * s))
            noise = (i * 7 + j * 13 + i * j * 3) % 10
            solid = i + noise * .35 > 9.5
            if solid:
                colour = ("#4c6b3c", "#4c6b3c", "#26352b", "#8d9a5a")[(i // 2 + j // 2 * 3 + i * j) % 4]
                p.box(at, (s, s * 2.6, s), colour, bevel=0)
            elif noise % 3 != 1:
                k = .45 + .04 * i
                p.box(at, (s * k, s * k * 2, s * k), mat=LIT if noise % 2 else CORE, bevel=0)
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


TECH = {targeting: "#ff4d4d", servos: "#ffb02e", claws: "#58f0ff", hide: "#57ff9a", barrier: "#3fa9ff", camouflage: "#36f2c8",
        medbay: "#43f07a", bonds: "#2fbf6a"}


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
