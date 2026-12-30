"""Builds the hex terrain tiles: models, baked textures, GLBs and hex_tiles.blend.

    blender -b --factory-startup --python build_hex_tiles.py

Tile spec (metres, Blender Z up):
  - 5.0 across the flats (X), 5.774 corner to corner (Y), so neighbours are 5.0 apart.
  - Origin at the tile centre. Walking surface at Z = 0, base at Z = -5, so tiles can
    be raised or lowered against each other without opening gaps.
  - The rim is identical on every side, so tiles can be rotated in 60 degree steps.
"""
import math
import os
import random
import subprocess
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

OUT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(OUT, "textures")
os.makedirs(TEX, exist_ok=True)

ACROSS = 5.0
APOTHEM = ACROSS / 2
CIRCUM = ACROSS / math.sqrt(3)
BASE_Z = -5.0
BEVEL = 0.07
WATER_Z = -0.25
TEX_SIZE = 2048
INK = "#17121c"

NORMALS = [Vector((math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k)))) for k in range(6)]
CORNERS = [Vector((math.cos(math.radians(60 * k - 30)), math.sin(math.radians(60 * k - 30)))) for k in range(6)]


def hexd(x, y):
    """0 at the centre, 1 on the tile edge."""
    return max(n.x * x + n.y * y for n in NORMALS) / APOTHEM


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- shader helpers

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)


class Paint:
    """Tiny wrapper for building flat, hand-inked looking emission shaders to bake."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
        geo = self.t.nodes.new("ShaderNodeNewGeometry")
        self.pos, self.nrm = geo.outputs["Position"], geo.outputs["Normal"]
        sep = self.t.nodes.new("ShaderNodeSeparateXYZ")
        self.t.links.new(self.pos, sep.inputs[0])
        self.x, self.y, self.z = sep.outputs
        sepn = self.t.nodes.new("ShaderNodeSeparateXYZ")
        self.t.links.new(self.nrm, sepn.inputs[0])
        self.nz = sepn.outputs[2]

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, str):
            sock.default_value = lin(v)
        else:
            sock.default_value = v

    def m(self, op, a, b=0.0, c=0.0):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation = op
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return n.outputs[0]

    def v(self, op, a, b=(0, 0, 0)):
        n = self.t.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs["Value"] if op in ("DISTANCE", "DOT_PRODUCT", "LENGTH") else n.outputs["Vector"]

    def step(self, x, edge, soft=0.012):
        n = self.t.nodes.new("ShaderNodeMapRange")
        self.put(n.inputs["Value"], x)
        self.put(n.inputs["From Min"], self.m("SUBTRACT", edge, soft))
        self.put(n.inputs["From Max"], self.m("ADD", edge, soft))
        return n.outputs[0]

    def below(self, x, edge, soft=0.012):
        return self.m("SUBTRACT", 1.0, self.step(x, edge, soft))

    def mix(self, f, a, b):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def noise(self, scale, detail=3.0, stretch=(1, 1, 1), offset=0.0, vec=None):
        n = self.t.nodes.new("ShaderNodeTexNoise")
        p = self.v("ADD", self.v("MULTIPLY", vec or self.pos, stretch), (offset, offset * 1.7, offset * 0.6))
        self.put(n.inputs["Vector"], p)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        return n.outputs[0]

    def warped(self, amount, scale):
        n = self.t.nodes.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], self.pos)
        n.inputs["Scale"].default_value = scale
        off = self.v("MULTIPLY", self.v("SUBTRACT", n.outputs[1], (0.5, 0.5, 0.5)), (amount,) * 3)
        return self.v("ADD", self.pos, off)

    def cells(self, scale, warp=0.5, warp_scale=1.5, stretch=(1, 1, 1), offset=0.0, flat=False):
        """Distance to the nearest cell border, in metres-ish."""
        n = self.t.nodes.new("ShaderNodeTexVoronoi")
        n.feature = "DISTANCE_TO_EDGE"
        p = self.v("ADD", self.v("MULTIPLY", self.warped(warp, warp_scale), stretch), (offset, offset, 0))
        if flat:
            n.voronoi_dimensions = "2D"
        self.put(n.inputs["Vector"], p)
        n.inputs["Scale"].default_value = scale
        return self.m("DIVIDE", n.outputs["Distance"], scale)

    def cobbles(self, scale, share=0.3):
        """Scattered whole cells: distance to the cell border, and which cells are used."""
        p = self.warped(0.25, 2.5)
        out = []
        for feature in ("DISTANCE_TO_EDGE", "F1"):
            n = self.t.nodes.new("ShaderNodeTexVoronoi")
            n.feature = feature
            self.put(n.inputs["Vector"], p)
            n.inputs["Scale"].default_value = scale
            out.append(n)
        sep = self.t.nodes.new("ShaderNodeSeparateColor")
        self.t.links.new(out[1].outputs["Color"], sep.inputs[0])
        return self.m("DIVIDE", out[0].outputs["Distance"], scale), self.m("LESS_THAN", sep.outputs[0], share)

    def cracks(self, scale, width, coverage=0.5, offset=0.0):
        """Broken ink lines with varying weight."""
        w = self.m("MULTIPLY", self.noise(2.2, 2, offset=offset + 9), width * 2)
        line = self.m("LESS_THAN", self.cells(scale, 0.55, 1.8, offset=offset), w)
        return self.m("MULTIPLY", line, self.step(self.noise(0.9, 2, offset=offset + 4), 1 - coverage, 0.02))

    def edges(self, radius=0.045, cos=0.965):
        """Ink on the model's hard edges."""
        n = self.t.nodes.new("ShaderNodeBevel")
        n.samples = 12
        self.put(n.inputs["Radius"], self.m("MULTIPLY", self.noise(3.0, 2), radius * 2))
        return self.m("LESS_THAN", self.v("DOT_PRODUCT", n.outputs[0], self.nrm), cos)

    def attr(self, name):
        n = self.t.nodes.new("ShaderNodeAttribute")
        n.attribute_name = name
        return n.outputs["Fac"]

    def hexd(self):
        d = None
        for k in range(3):
            a = self.m("ABSOLUTE", self.v("DOT_PRODUCT", self.pos, (NORMALS[k].x, NORMALS[k].y, 0)))
            d = a if d is None else self.m("MAXIMUM", d, a)
        return self.m("DIVIDE", d, APOTHEM)

    def tones(self, fac, colours, edges):
        c = colours[0]
        for col, e in zip(colours[1:], edges):
            c = self.mix(self.step(fac, e), c, col)
        return c

    def done(self, colour):
        e = self.t.nodes.new("ShaderNodeEmission")
        self.put(e.inputs[0], colour)
        o = self.t.nodes.new("ShaderNodeOutputMaterial")
        self.t.links.new(e.outputs[0], o.inputs[0])
        return self.mat


def strata(p, colours, edges, stones=None):
    """Layered ground for the sides of a tile, deepest colour first."""
    wob = p.m("ADD", p.z, p.m("MULTIPLY", p.m("SUBTRACT", p.noise(0.9, 4), 0.5), 0.8))
    c = p.tones(wob, colours, edges)
    chips = p.m("GREATER_THAN", p.noise(4, 3, (1, 1, 3), 3), 0.63)
    c = p.mix(chips, c, colours[0])
    c = p.mix(p.cracks(0.6, 0.02, 0.5, 5), c, INK)
    if stones:
        d, pick = p.cobbles(1.15)
        for limit, col in ((0.125, INK), (0.15, stones[0]), (0.21, stones[1])):
            c = p.mix(p.m("MULTIPLY", p.m("GREATER_THAN", d, limit), pick), c, col)
    return c

def rim_ink(p, c):
    """Ink the groove where two tiles meet."""
    groove = p.m("MULTIPLY", p.step(p.hexd(), 0.9905, 0.001), p.m("GREATER_THAN", p.z, -BEVEL - 0.018))
    return p.mix(groove, c, INK)


def mat_grass(name="grass_ground", tones=("#4c6430", "#617b37", "#76903f"), dab="#8fa64b", bare="#7d6844", stroke="#3a4d29", crack="#2b3322",
              soil=("#40302a", "#4f3b30", "#604737", "#71543f", "#7f6148"), stones=("#7d7468", "#978d7e"), turf="#5b7535"):
    p = Paint(name)
    c = p.tones(p.noise(1.1, 5), tones, (0.45, 0.56))
    dabs = p.m("MULTIPLY", p.step(p.noise(5, 4, (1, 1, 1), 7), 0.6), p.step(p.noise(1.4, 2, offset=2), 0.5))
    c = p.mix(dabs, c, dab)
    c = p.mix(p.step(p.noise(1.0, 5, offset=21), 0.665), c, bare)
    strokes = p.m("MULTIPLY", p.step(p.noise(3.2, 2, (6, 1.3, 1), 5), 0.645), p.step(p.noise(1.2, 2, offset=11), 0.47))
    c = p.mix(strokes, c, stroke)
    c = p.mix(p.cracks(0.75, 0.011, 0.45, 2), c, crack)
    side = strata(p, soil, (-3.9, -2.8, -1.7, -0.7), stones)
    # Ragged turf hanging over the soil
    lip = p.m("SUBTRACT", -0.1, p.m("MULTIPLY", p.noise(4.0, 3, (1, 1, 0.15), 1), 0.32))
    side = p.mix(p.step(p.z, p.m("SUBTRACT", lip, 0.022), 0.003), side, INK)
    side = p.mix(p.step(p.z, lip, 0.003), side, turf)
    c = p.mix(p.step(p.nz, 0.3), side, c)
    return p.done(rim_ink(p, c))


def mat_blade(name="grass_blade", tones=("#3f5529", "#628034", "#8ca648")):
    p = Paint(name)
    h = p.attr("along")
    c = p.tones(h, tones, (0.3, 0.68))
    return p.done(c)


def mat_bark(name="bark", tones=("#54402f", "#6b513a", "#826547"), groove="#33261f"):
    p = Paint(name)
    c = p.tones(p.noise(2.0, 3, (1, 1, 0.4)), tones, (0.44, 0.57))
    c = p.mix(p.step(p.noise(3.0, 2, (3, 3, 0.5), 4), 0.63), c, groove)
    return p.done(c)


def mat_needles(name="needles", tones=("#2c4a34", "#3b6138", "#50783f", "#6f9349"), dab="#223a2b", under="#22382c"):
    p = Paint(name)
    h = p.m("ADD", p.attr("along"), p.m("MULTIPLY", p.m("SUBTRACT", p.noise(3.0, 4), 0.5), 0.9))
    c = p.tones(h, tones, (0.28, 0.6, 0.9))
    c = p.mix(p.step(p.noise(3.5, 2, (3, 3, 0.8), 6), 0.66), c, dab)
    return p.done(p.mix(p.below(p.nz, -0.1), c, under))


def mat_frond(name="frond", tones=("#40622f", "#62883a", "#8fae4c")):
    p = Paint(name)
    h = p.m("ADD", p.attr("along"), p.m("MULTIPLY", p.m("SUBTRACT", p.noise(4.0, 3), 0.5), 0.4))
    return p.done(p.tones(h, tones, (0.3, 0.7)))


def mat_stone(moss=0.52, wet=None, name="stone", tones=("#777369", "#8f8a7e", "#a39d8e"), crack=0.4,
              marks=("#b0aa9b", "#615d60"), mosses=("#66803a", "#7f9845"), shade=("#565158", "#67625f"), damp="#454a55"):
    p = Paint(name)
    c = p.tones(p.noise(1.1, 5), tones, (0.44, 0.56))
    c = p.mix(p.m("MULTIPLY", p.step(p.noise(7, 5, (1, 1, 2.2), 3), 0.56), p.step(p.noise(1.5, 2, offset=8), 0.56)), c, marks[0])
    c = p.mix(p.step(p.noise(9, 4, (1, 1, 1.5), 13), 0.69), c, marks[1])
    if moss:
        up = p.step(p.nz, 0.45, 0.05)
        c = p.mix(p.m("MULTIPLY", up, p.step(p.noise(1.5, 6, offset=17), moss)), c, mosses[0])
        c = p.mix(p.m("MULTIPLY", up, p.step(p.noise(1.5, 6, offset=17), moss + 0.06)), c, mosses[1])
    c = p.mix(p.m("MULTIPLY", p.below(p.z, -0.28, 0.03), p.below(p.nz, 0.4)), c, p.mix(p.step(p.noise(1.5, 3, (1, 1, 2)), 0.52), *shade))
    if wet is not None:
        level = p.m("ADD", wet, p.m("MULTIPLY", p.noise(3, 2), 0.16))
        c = p.mix(p.below(p.z, level), c, damp)
    c = p.mix(p.cracks(0.6, 0.013, crack), c, INK)
    c = p.mix(p.edges(0.05, 0.982), c, INK)
    return p.done(c)


def mat_slab(name="slab", tones=("#67645f", "#75716a", "#827d74"), dab="#918b7f", mosses=("#5f7838", "#768f42"), chamfer="#a49e90", gap="#3a343d"):
    """Paving-like bedrock: pale chamfers, inked gaps, sparse cracks."""
    p = Paint(name)
    c = p.tones(p.noise(0.8, 4), tones, (0.44, 0.57))
    c = p.mix(p.m("MULTIPLY", p.step(p.noise(6, 5, offset=3), 0.57), p.step(p.noise(1.1, 2, offset=8), 0.55)), c, dab)
    m = p.noise(1.0, 6, offset=17)
    c = p.mix(p.step(m, 0.575), c, mosses[0])
    c = p.mix(p.step(m, 0.62), c, mosses[1])
    c = p.mix(p.cracks(0.5, 0.012, 0.42), c, INK)
    c = p.mix(p.below(p.nz, 0.93), c, chamfer)
    c = p.mix(p.below(p.nz, 0.3), c, gap)
    return p.done(rim_ink(p, c))


def mat_crevice(name="crevice", tones=("#4d4850", "#5d585c", "#6c6763"), dab="#7d776f", floor="#29232d", bands=1.0):
    """bands stretches the colours sideways into layers."""
    p = Paint(name)
    side = p.tones(p.noise(0.8, 4, (1 / bands, 1 / bands, 2.2 * bands)), tones, (0.43, 0.56))
    side = p.mix(p.step(p.noise(5, 5, (1, 1, 2), 3), 0.62), side, dab)
    side = p.mix(p.cracks(0.42, 0.03, 0.8), side, INK)
    side = p.mix(p.cracks(0.9, 0.016, 0.45, 7), side, INK)
    return p.done(p.mix(p.step(p.nz, 0.5), side, floor))


def mat_sand(name="sand", tones=("#c19c66", "#d0ad74", "#dcbd85"), crest="#ecd3a0", trough="#a98256", ink="#6e4f3b", speck="#8d6a48",
             soil=("#7b583f", "#916947", "#a67d50", "#b9925e", "#c9a56c")):
    p = Paint(name)
    c = p.tones(p.noise(0.8, 5), tones, (0.44, 0.56))
    r = p.attr("ripple")
    wob = p.m("ADD", r, p.m("MULTIPLY", p.m("SUBTRACT", p.noise(5, 3), 0.5), 0.35))
    m = p.step(p.attr("ripple_mask"), 0.3, 0.1)
    c = p.mix(p.m("MULTIPLY", m, p.step(wob, 0.72, 0.02)), c, crest)
    c = p.mix(p.m("MULTIPLY", m, p.below(wob, 0.2, 0.02)), c, trough)
    line = p.m("MULTIPLY", p.m("LESS_THAN", wob, p.m("MULTIPLY", p.noise(1.8, 2, offset=6), 0.17)), p.step(p.noise(1.1, 2, offset=14), 0.44))
    c = p.mix(p.m("MULTIPLY", m, line), c, ink)
    c = p.mix(p.step(p.noise(24, 1, offset=3), 0.735), c, speck)
    side = strata(p, soil, (-4.0, -3.0, -1.9, -0.8))
    c = p.mix(p.step(p.nz, 0.3), side, c)
    return p.done(rim_ink(p, c))


def mat_pebble(name="pebble", tones=("#86705a", "#9d876d", "#b39d80")):
    p = Paint(name)
    c = p.tones(p.noise(3, 4), tones, (0.45, 0.57))
    c = p.mix(p.cracks(2.0, 0.01, 0.4), c, INK)
    return p.done(p.mix(p.edges(0.025), c, INK))


def mat_water(rocks, name="water", tones=("#23657f", "#2f7f97", "#3f98a9"), web_ink="#79c3c4", foam="#dff3ea", deep=("#173f58", "#1d5570", "#2a738c"),
              soil=("#4a3a33", "#5f4a3c", "#8a6b4c", "#b08c60"), stones=("#6f6a66", "#87817a")):
    p = Paint(name)
    d = p.hexd()
    inner = p.below(d, 0.86, 0.1)          # calm, uniform edge so water tiles join up
    n = p.m("ADD", p.m("MULTIPLY", p.m("SUBTRACT", p.noise(0.75, 3, (1, 1.8, 1)), 0.5), inner), 0.5)
    c = p.tones(n, tones, (0.43, 0.575))
    # Bright caustic web, broken up so it does not look like a net
    web = p.cells(0.85, 0.7, 1.3, (1, 1.7, 1), 3, True)
    w = p.m("MULTIPLY", p.m("MULTIPLY", p.noise(1.5, 2, offset=3), 0.075), inner)
    c = p.mix(p.m("MULTIPLY", p.m("LESS_THAN", web, w), p.step(p.noise(0.8, 2, offset=5), 0.46)), c, web_ink)
    glint = p.m("MULTIPLY", p.step(p.noise(2.4, 2, (1, 5, 1), 9), 0.665), p.step(inner, 0.6))
    c = p.mix(glint, c, foam)
    for x, y, r in rocks:
        dist = p.v("DISTANCE", p.v("MULTIPLY", p.pos, (1, 1, 0)), (x, y, 0))
        dist = p.m("ADD", p.m("SUBTRACT", dist, r), p.m("MULTIPLY", p.m("SUBTRACT", p.noise(2.6, 3), 0.5), 0.3))
        c = p.mix(p.below(dist, 0.25), c, tones[0])
        ring = p.m("MULTIPLY", p.m("LESS_THAN", p.m("ABSOLUTE", p.m("SUBTRACT", dist, 0.3)), 0.022), p.step(p.noise(1.6, 1, offset=8), 0.45))
        c = p.mix(ring, c, foam)
        c = p.mix(p.below(dist, 0.08), c, foam)
    depth = p.m("ADD", p.z, p.m("MULTIPLY", p.m("SUBTRACT", p.noise(1.2, 2), 0.5), 0.25))
    side = p.tones(depth, deep, (-1.15, -0.65))
    # The water sits on a sandy bed over dirt
    bed = p.m("ADD", p.z, p.m("MULTIPLY", p.m("SUBTRACT", p.noise(0.8, 3, offset=4), 0.5), 0.7))
    ground = strata(p, soil, (-3.9, -2.9, -2.2), stones)
    side = p.mix(p.below(bed, -1.62, 0.004), side, INK)
    side = p.mix(p.below(bed, -1.66, 0.004), side, ground)
    return p.done(p.mix(p.step(p.nz, 0.3), side, c))


# ---------------------------------------------------------------- geometry

def new_obj(name, bm, mat, flat=True):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = not flat
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def hex_body(name, mat, rings, height, rim_z=0.0, bevel=BEVEL):
    """Hex prism with a displaced top. height(x, y) must be 0 near the edge."""
    bm = bmesh.new()
    scale = (APOTHEM - bevel) / APOTHEM
    rows = [[bm.verts.new((0, 0, rim_z + height(0, 0)))]]
    for i in range(1, rings + 1):
        row = []
        for k in range(6):
            a, b = CORNERS[k] * CIRCUM * scale, CORNERS[(k + 1) % 6] * CIRCUM * scale
            for j in range(i):
                q = a.lerp(b, j / i) * (i / rings)
                row.append(bm.verts.new((q.x, q.y, rim_z + height(q.x, q.y))))
        rows.append(row)
    for i in range(1, rings + 1):
        out, inn = rows[i], rows[i - 1]
        for k in range(6):
            for j in range(i):
                a, b = out[k * i + j], out[(k * i + j + 1) % len(out)]
                c = inn[(k * (i - 1) + j) % len(inn)]
                bm.faces.new((a, b, c))
                if j < i - 1:
                    e = inn[(k * (i - 1) + j + 1) % len(inn)]
                    bm.faces.new((b, e, c))
    prev = rows[-1]
    # Walls only need corners, so stitch the dense rim to 6 corner columns
    corners = [bm.verts.new((*(c * CIRCUM), rim_z - bevel)) for c in CORNERS]
    for k in range(6):
        seg = [prev[(k * rings + j) % len(prev)] for j in range(rings + 1)]
        bm.faces.new([corners[k], corners[(k + 1) % 6]] + seg[::-1])
    low = [bm.verts.new((*(c * CIRCUM), BASE_Z)) for c in CORNERS]
    for k in range(6):
        bm.faces.new((corners[k], corners[(k + 1) % 6], low[(k + 1) % 6], low[k]))
    bm.faces.new(low)
    ob = new_obj(name, bm, mat)
    for f in ob.data.polygons:
        f.use_smooth = f.normal.z > 0.75
    return ob


def boulder(rng, x, y, z, sx, sy, sz, mat, points=16, bevel=0.0):
    bm = bmesh.new()
    for i in range(points):
        u = rng.uniform(-0.55, 1)
        a = i * 2.39996 + rng.uniform(-0.35, 0.35)
        r = math.sqrt(max(0, 1 - u * u)) * rng.uniform(0.86, 1.05)
        bm.verts.new((r * math.cos(a) * sx, r * math.sin(a) * sy, u * sz))
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    junk = {v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert) and v.is_valid}
    bmesh.ops.delete(bm, geom=list(junk), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(14), verts=bm.verts, edges=bm.edges)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES")
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, z)) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z"), verts=bm.verts)
    return new_obj("rock", bm, mat)


def tuft(rng, cx, cy, cz, count, size, mat):
    bm = bmesh.new()
    lay = bm.verts.layers.float.new("along")
    for i in range(count):
        a = i / count * math.tau + rng.uniform(-0.4, 0.4)
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-out.y, out.x, 0))
        length, lean, w = size * rng.uniform(0.65, 1.15), rng.uniform(0.25, 0.75), size * rng.uniform(0.075, 0.105)
        root = Vector((cx, cy, cz - 0.04)) + out * rng.uniform(0.02, 0.13) * size * 2
        prev = None
        for s in range(4):
            t = s / 3
            c = root + out * (lean * length * t ** 1.8) + Vector((0, 0, length * (t - 0.22 * lean * t * t)))
            if s == 3:
                tip = bm.verts.new(c)
                tip[lay] = 1.0
                for q in range(3):
                    bm.faces.new((prev[q], prev[(q + 1) % 3], tip))
                break
            ww = w * (0.8 + 0.5 * t) * (1 - t ** 2.2)
            ring = [bm.verts.new(c + side * ww), bm.verts.new(c - side * ww), bm.verts.new(c + out * ww * 0.55 - Vector((0, 0, ww * 0.3)))]
            for v in ring:
                v[lay] = t
            if prev:
                for q in range(3):
                    bm.faces.new((prev[q], prev[(q + 1) % 3], ring[(q + 1) % 3], ring[q]))
            prev = ring
    return new_obj("tuft", bm, mat)


def trunk(rng, x, y, z, height, r0, r1, mat, lean=0.0, steps=4):
    bm = bmesh.new()
    a0 = rng.uniform(0, math.tau)
    prev = None
    for s in range(steps + 1):
        t = s / steps
        r = r0 + (r1 - r0) * t + r0 * 0.7 * max(0, 1 - t * steps)      # flared foot
        cx, cy = x + math.cos(a0) * lean * t * t, y + math.sin(a0) * lean * t * t
        ring = [bm.verts.new((cx + r * math.cos(k * math.tau / 7), cy + r * math.sin(k * math.tau / 7), z - 0.08 + height * t)) for k in range(7)]
        if prev:
            for k in range(7):
                bm.faces.new((prev[k], prev[(k + 1) % 7], ring[(k + 1) % 7], ring[k]))
        prev = ring
    bm.faces.new(prev)
    return new_obj("trunk", bm, mat), Vector((cx, cy, z - 0.08 + height))


def conifer(rng, x, y, z, height, radius, bark, needles):
    """Trunk plus stacked, ragged skirts of branches."""
    out = [trunk(rng, x, y, z, height * 0.6, radius * 0.13, radius * 0.06, bark)[0]]
    tiers = max(4, round(height / 0.95))
    lo = height * 0.2
    for i in range(tiers):
        t = i / tiers
        base = z + lo + (height - lo) * t
        r = radius * (1 - t) ** 0.8 * rng.uniform(0.92, 1.06)
        top = base + (height - lo) / tiers * (1.75 if i < tiers - 1 else 1.0)
        bm = bmesh.new()
        lay = bm.verts.layers.float.new("along")
        n = max(6, 11 - i)
        spin = rng.uniform(0, math.tau)
        apex, under = bm.verts.new((x, y, top)), bm.verts.new((x, y, base + r * 0.12))
        hem = []
        for k in range(n * 2):
            tip = k % 2 == 0
            rr = r * (rng.uniform(0.92, 1.12) if tip else rng.uniform(0.62, 0.72))
            a = spin + (k + rng.uniform(-0.2, 0.2)) * math.pi / n
            v = bm.verts.new((x + rr * math.cos(a), y + rr * math.sin(a), base - (0.2 if tip else -0.04) * r))
            v[lay] = 1.0 if tip else 0.6
            hem.append(v)
        for k in range(n * 2):
            q = (k + 1) % (n * 2)
            bm.faces.new((hem[k], hem[q], apex))
            bm.faces.new((hem[q], hem[k], under))
        out.append(new_obj("needles", bm, needles))
    return out


def tree_fern(rng, x, y, z, height, spread, bark, mat):
    """Bare trunk with a crown of arching, saw-edged fronds."""
    stem, top = trunk(rng, x, y, z, height, 0.13, 0.085, bark, lean=0.3)
    bm = bmesh.new()
    lay = bm.verts.layers.float.new("along")
    count, segs = 10, 9
    for i in range(count):
        a = (i + rng.uniform(-0.2, 0.2)) / count * math.tau
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-out.y, out.x, 0))
        size, rise = spread * rng.uniform(0.85, 1.1), rng.uniform(0.45, 0.8)
        prev = None
        for s in range(segs + 1):
            t = s / segs
            c = top + out * (size * t) + Vector((0, 0, size * (rise * t * 1.5 - 1.45 * t * t)))
            if s == segs:
                tip = bm.verts.new(c)
                tip[lay] = 1.0
                for q in range(3):
                    bm.faces.new((prev[q], prev[(q + 1) % 3], tip))
                break
            w = size * 0.19 * math.sin(math.pi * (0.1 + 0.85 * t)) * (1.0 if s % 2 else 0.5)
            ring = [bm.verts.new(c + side * w - Vector((0, 0, w * 0.35))), bm.verts.new(c + Vector((0, 0, 0.03))),
                    bm.verts.new(c - side * w - Vector((0, 0, w * 0.35)))]
            for v in ring:
                v[lay] = t
            if prev:
                for q in range(3):
                    bm.faces.new((prev[q], prev[(q + 1) % 3], ring[(q + 1) % 3], ring[q]))
            else:
                bm.faces.new(ring)
            prev = ring
    return [stem, new_obj("fronds", bm, mat)]


def clip(poly, n, d):
    """Keep the part of a 2D polygon where dot(n, p) <= d."""
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        da, db = n.dot(a) - d, n.dot(b) - d
        if da <= 0:
            out.append(a)
        if da * db < 0:
            out.append(a.lerp(b, da / (da - db)))
    return out


def slabs(rng, mat, top):
    """Broken stone plates: Voronoi cells clipped to the hex, each raised and tilted."""
    seeds = []
    while len(seeds) < 15:
        q = Vector((rng.uniform(-2.5, 2.5), rng.uniform(-2.9, 2.9)))
        if hexd(*q) < 0.93 and all((q - s).length > 0.98 for s in seeds):
            seeds.append(q)
    objs = []
    gap, ch = 0.035, 0.05
    for s in seeds:
        def cell(inset):
            poly = [c * CIRCUM for c in CORNERS]
            for n in NORMALS:
                poly = clip(poly, n, APOTHEM - max(inset - gap, 0))
            for o in seeds:
                if o is not s:
                    n = (o - s).normalized()
                    poly = clip(poly, n, n.dot((o + s) / 2) - inset)
            clean = []
            for q in poly:
                if not clean or (q - clean[-1]).length > 1e-4:
                    clean.append(q)
            return clean
        rim = cell(gap)
        edge = max(hexd(*q) for q in rim)
        z = rng.uniform(-0.03, 0.0) if edge > 0.97 else rng.uniform(0.05, top)
        tilt = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1))) * (0.012 if edge > 0.97 else 0.05)
        bm = bmesh.new()
        lo = [bm.verts.new((q.x, q.y, -0.3)) for q in rim]
        hi = [bm.verts.new((q.x, q.y, z - ch + tilt.dot(q - s))) for q in rim]
        # Chamfer by pulling the top towards the middle; keeps vertex counts matched
        mid = sum(rim, Vector((0, 0))) / len(rim)
        cap = []
        for q in rim:
            q2 = q + (mid - q).normalized() * ch * 1.3
            cap.append(bm.verts.new((q2.x, q2.y, z + tilt.dot(q2 - s))))
        k = len(rim)
        for i in range(k):
            j = (i + 1) % k
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
            bm.faces.new((hi[i], hi[j], cap[j], cap[i]))
        bm.faces.new(cap)
        objs.append(new_obj("slab", bm, mat))
    return objs


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def outline(objs, thickness, ink):
    """Inverted hull: a slightly bigger, inside-out black copy that reads as an ink outline."""
    out = []
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.normal_update()
        for v, n in [(v, v.normal.copy()) for v in bm.verts]:
            v.co += n * thickness
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        me = bpy.data.meshes.new("outline")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(ink)
        ob = bpy.data.objects.new("outline", me)
        bpy.context.collection.objects.link(ob)
        out.append(ob)
    return out


# ---------------------------------------------------------------- bake and finish

def ink_material():
    m = bpy.data.materials.new("hex_ink")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e = t.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = lin(INK)
    o = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(e.outputs[0], o.inputs[0])
    m.use_backface_culling = m.use_backface_culling_shadow = True
    return m


def final_material(name, image, rough):
    """Principled for GLB export plus a cel branch used for viewing in Blender."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    img = t.nodes.new("ShaderNodeTexImage")
    img.image = image
    pbr = t.nodes.new("ShaderNodeBsdfPrincipled")
    pbr.name = "PBR"
    pbr.inputs["Roughness"].default_value = rough
    t.links.new(img.outputs[0], pbr.inputs["Base Color"])
    dif = t.nodes.new("ShaderNodeBsdfDiffuse")
    rgb = t.nodes.new("ShaderNodeShaderToRGB")
    ramp = t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = lin("#8279a6")
    ramp.color_ramp.elements[1].position = 0.16
    ramp.color_ramp.elements[1].color = lin("#c3b9c6")
    ramp.color_ramp.elements.new(0.36).color = (1, 1, 1, 1)
    mul = t.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1
    em = t.nodes.new("ShaderNodeEmission")
    em.name = "CEL"
    out = t.nodes.new("ShaderNodeOutputMaterial")
    out.name = "OUT"
    t.links.new(dif.outputs[0], rgb.inputs[0])
    t.links.new(rgb.outputs[0], ramp.inputs[0])
    t.links.new(img.outputs[0], mul.inputs[6])
    t.links.new(ramp.outputs[0], mul.inputs[7])
    t.links.new(mul.outputs[2], em.inputs[0])
    t.links.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = True
    return m


def use_branch(mat, name):
    t = mat.node_tree
    t.links.new(t.nodes[name].outputs[0], t.nodes["OUT"].inputs[0])


def finish(name, parts, props, ink, rough=0.95, line=0.014, big=()):
    """parts get no outline, props a fine one and big props a bold one."""
    big = list(big)
    hulls = outline(props, line, ink) + outline(big, line * 1.9, ink)
    for group, value in ((parts[:1], 1), (parts[1:] + props, 0), (big, 2)):
        for o in group:
            a = o.data.attributes.new("part", "INT", "FACE")
            a.data.foreach_set("value", [value] * len(o.data.polygons))
    ob = join(parts + props + big, name)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    # Spend texture space where the camera looks: less on the tall sides, almost none underneath
    uv = ob.data.uv_layers.active.data
    kind = ob.data.attributes["part"].data
    for f in ob.data.polygons:
        k = {0: 1.0, 1: 1.0, 2: 0.7}[kind[f.index].value]
        if kind[f.index].value == 1 and f.normal.z < 0.3:
            k = 0.05 if f.normal.z < -0.5 else 0.5
        for l in f.loop_indices:
            uv[l].uv *= k
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")

    img = bpy.data.images.new(name + "_colour", TEX_SIZE, TEX_SIZE)
    for m in ob.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = img
        m.node_tree.nodes.active = n
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    bpy.ops.object.bake(type="EMIT", margin=8)
    img.filepath_raw = os.path.join(TEX, name + "_colour.png")
    img.file_format = "PNG"
    img.save()

    ob.data.materials.clear()
    ob.data.materials.append(final_material(name, img, rough))
    for f in ob.data.polygons:
        f.material_index = 0
    for a in [a.name for a in ob.data.attributes if a.name in ("along", "ripple", "ripple_mask", "part")]:
        ob.data.attributes.remove(ob.data.attributes[a])
    ob = join([ob] + hulls, name)

    mat = ob.data.materials[0]
    use_branch(mat, "PBR")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(os.path.dirname(OUT), name + ".glb"), use_selection=True, export_yup=True, export_apply=True)
    use_branch(mat, "CEL")
    lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
    ob.data.calc_loop_triangles()
    print("TILE", name, "size", [round(h - l, 3) for l, h in zip(lo, hi)], "top", round(hi[2], 3), "tris", len(ob.data.loop_triangles))
    return ob


# ---------------------------------------------------------------- the four tiles

def rolling(amp, scale, seed):
    def h(x, y):
        return amp * smooth(0.96, 0.6, hexd(x, y)) * (0.5 + noise.noise(Vector((x * scale, y * scale, seed))))
    return h


def build_grass(ink):
    rng = random.Random(4)
    h = rolling(0.14, 0.55, 3.1)
    body = hex_body("body", mat_grass(), 12, h)
    blade, stone = mat_blade(), mat_stone(0, crack=0.2)
    props, spots = [], []
    while len(spots) < 13:
        x, y = rng.uniform(-2.2, 2.2), rng.uniform(-2.5, 2.5)
        if 0.35 < hexd(x, y) < 0.84 and all(math.hypot(x - a, y - b) > 0.55 for a, b in spots):
            spots.append((x, y))
            props.append(tuft(rng, x, y, h(x, y), rng.randint(5, 8), rng.uniform(0.26, 0.5), blade))
    for x, y, s in ((-1.25, 0.95, 0.27), (-0.95, 1.22, 0.16), (1.4, -0.85, 0.19)):
        props.append(boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.2, s, s * 0.75, stone, 12))
    return finish("hex_grass", [body], props, ink)


def build_trees(ink):
    rng = random.Random(8)
    h = rolling(0.14, 0.55, 6.4)
    body = hex_body("body", mat_grass(), 12, h)
    bark, needles, frond, blade = mat_bark(), mat_needles(), mat_frond(), mat_blade()
    big, spots = [], []
    for x, y, height, r in ((-0.75, 0.95, 6.4, 1.3), (1.15, 0.75, 4.9, 1.05), (-1.3, -0.95, 3.4, 0.8)):
        big += conifer(rng, x, y, h(x, y), height, r, bark, needles)
        spots.append((x, y))
    for x, y, height, r in ((0.75, -1.05, 2.2, 1.15), (0.1, -1.75, 0.9, 0.7)):
        big += tree_fern(rng, x, y, h(x, y), height, r, bark, frond)
        spots.append((x, y))
    props = []
    while len(props) < 9:
        x, y = rng.uniform(-2.2, 2.2), rng.uniform(-2.5, 2.5)
        if hexd(x, y) < 0.84 and all(math.hypot(x - a, y - b) > 0.5 for a, b in spots):
            spots.append((x, y))
            props.append(tuft(rng, x, y, h(x, y), rng.randint(5, 7), rng.uniform(0.26, 0.5), blade))
    return finish("hex_trees", [body], props, ink, big=big)


def build_rock(ink):
    rng = random.Random(11)
    body = hex_body("body", mat_crevice(), 1, lambda x, y: 0.0, rim_z=-0.22, bevel=0.0001)
    stone = mat_stone(0.6, tones=("#8b8578", "#a19a8a", "#b4ac9a"), crack=0.3)
    plates = slabs(rng, mat_slab(), 0.2)
    props = [boulder(rng, *a, stone, 13) for a in (
        (-1.0, 1.05, 0.2, 0.72, 0.58, 0.72), (-0.25, 1.5, 0.12, 0.42, 0.38, 0.42),
        (-1.55, 0.35, 0.1, 0.36, 0.32, 0.34), (1.45, -0.9, 0.1, 0.42, 0.34, 0.32), (1.1, -1.35, 0.05, 0.22, 0.2, 0.18))]
    return finish("hex_rock", [body] + plates, props, ink)


def build_sand(ink):
    rng = random.Random(21)

    def ripple(x, y):
        bend = 0.55 * noise.noise(Vector((x * 0.45, y * 0.45, 7.7)))
        t = ((y * 0.94 + x * 0.34 + bend) / 0.78) % 1.0
        return t / 0.72 if t < 0.72 else 1 - (t - 0.72) / 0.28   # long windward, steep lee

    def mask(x, y):
        return smooth(0.95, 0.72, hexd(x, y))

    def h(x, y):
        r = ripple(x, y)
        return mask(x, y) * (0.11 * r * r * (3 - 2 * r) + 0.10 * (0.5 + noise.noise(Vector((x * 0.5, y * 0.5, 1.2)))))

    body = hex_body("body", mat_sand(), 26, h)
    a = body.data.attributes.new("ripple", "FLOAT", "POINT")
    b = body.data.attributes.new("ripple_mask", "FLOAT", "POINT")
    for i, v in enumerate(body.data.vertices):
        a.data[i].value = ripple(v.co.x, v.co.y)
        b.data[i].value = mask(v.co.x, v.co.y)
    peb = mat_pebble()
    props = [boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.25, s, s * 0.7, peb, 12) for x, y, s in (
        (1.15, 1.1, 0.24), (1.5, 0.82, 0.13), (0.86, 1.36, 0.1), (-1.35, -0.7, 0.17), (-1.1, -0.95, 0.09), (0.35, -1.7, 0.11))]
    return finish("hex_sand", [body], props, ink)


def build_water(ink):
    rng = random.Random(33)
    rocks = ((-0.95, 0.75, 0.42), (-0.42, 1.12, 0.22), (1.25, -0.8, 0.26))

    def h(x, y):
        m = smooth(0.95, 0.65, hexd(x, y))
        return m * 0.06 * math.sin(2.6 * y + 0.9 * x + 1.6 * noise.noise(Vector((x * 0.6, y * 0.6, 4))))

    body = hex_body("body", mat_water(rocks), 16, h, rim_z=WATER_Z, bevel=0.0001)
    stone = mat_stone(0.6, wet=WATER_Z + 0.03, name="stone_wet")
    props = [boulder(rng, x, y, WATER_Z + r * 0.1, r, r * 0.9, r * 0.95, stone, 14, 0.012) for x, y, r in rocks]
    return finish("hex_water", [body], props, ink, rough=0.35)


BUILDERS = {"grass": build_grass, "rock": build_rock, "sand": build_sand, "water": build_water, "trees": build_trees}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.view_settings.view_transform = "Standard"
    bpy.context.preferences.filepaths.save_version = 0


def build_one(kind, part, builders=BUILDERS):
    reset()
    ob = builders[kind](ink_material())
    bpy.data.libraries.write(part, {ob}, path_remap="ABSOLUTE")


def build_all(kinds=tuple(BUILDERS), script=os.path.abspath(__file__), blend="hex_tiles.blend"):
    """Bake every tile in its own Blender at once, then collect them in one file."""
    tmp = tempfile.mkdtemp(prefix="hex_tiles_")
    threads = str(max(1, (os.cpu_count() or 4) // len(kinds)))
    jobs = {}
    for kind in kinds:
        part = os.path.join(tmp, kind + ".blend")
        jobs[part] = subprocess.Popen([bpy.app.binary_path, "-b", "--factory-startup", "-t", threads, "--python-exit-code", "1",
                                       "--python", script, "--", kind, part])
    codes = [j.wait() for j in jobs.values()]
    if any(codes):
        raise RuntimeError("tile build failed: %s" % codes)

    reset()
    sc = bpy.context.scene
    ink = None
    for i, part in enumerate(jobs):
        with bpy.data.libraries.load(part) as (src, dst):
            dst.objects = list(src.objects)
        ob = dst.objects[0]
        sc.collection.objects.link(ob)
        ob.location.x = (i - 2) * 6.5
        ink = ink or ob.data.materials[1]
        ob.data.materials[1] = ink
        os.remove(part)
    os.rmdir(tmp)

    sc.render.engine = "BLENDER_EEVEE"
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.data.angle = 0.0
    sun.rotation_euler = (math.radians(48), math.radians(-14), math.radians(-52))
    sc.collection.objects.link(sun)
    # Cream backdrop for the camera only; the cel shading needs dark ambient light
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    t = world.node_tree
    t.nodes.clear()
    ray, mix = t.nodes.new("ShaderNodeLightPath"), t.nodes.new("ShaderNodeMixShader")
    dark, cream, out = t.nodes.new("ShaderNodeBackground"), t.nodes.new("ShaderNodeBackground"), t.nodes.new("ShaderNodeOutputWorld")
    dark.inputs[0].default_value = (0, 0, 0, 1)
    cream.inputs[0].default_value = lin("#ebe6d8")
    t.links.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
    t.links.new(dark.outputs[0], mix.inputs[1])
    t.links.new(cream.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    sc.world = world
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.location = (0, -40, 23)
    cam.rotation_euler = (Vector((0, 0, 0.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 40
    sc.collection.objects.link(cam)
    sc.camera = cam
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, blend), relative_remap=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        build_one(*args)
    else:
        build_all()
