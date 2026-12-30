"""Builds the hex tiles of the other biomes, in the style and to the spec of build_hex_tiles.py.

    blender -b --factory-startup --python build_biomes.py -- desert
    blender -b --factory-startup --python build_biomes.py -- desert trees

The first makes all five tiles of a biome, <biome>_tiles.blend and previews/<biome>_lineup.png.
The second makes one tile. Every biome has the same five kinds, as the rules of the game only
know those: ground (grass), rock, sand, water and trees. See scripts/biome.gd.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_hex_tiles import *  # noqa: E402,F403

UP = Vector((0, 0, 1))


# ---------------------------------------------------------------- paint

def mat_plain(name, tones, dot=None, scale=2.0, dots=9.0, amount=0.7):
    p = Paint(name)
    c = p.tones(p.noise(scale, 4), tones, (0.44, 0.57))
    if dot:
        c = p.mix(p.step(p.noise(dots, 1, offset=5), amount), c, dot)
    return p.done(c)


def mat_cactus(name="cactus", tones=("#2f5a45", "#467a52", "#6b9c5c"), spine="#eadfae"):
    """Dark grooves and pale ridges, with spines on the ridges."""
    p = Paint(name)
    ridge = p.m("ADD", p.attr("ripple"), p.m("MULTIPLY", p.m("SUBTRACT", p.noise(2.5, 3), 0.5), 0.5))
    c = p.tones(ridge, tones, (0.3, 0.68))
    return p.done(p.mix(p.m("MULTIPLY", p.step(p.noise(9, 1, (1, 1, 1.4), 2), 0.66), p.step(p.attr("ripple"), 0.62)), c, spine))


def mat_leaf(name, tones, rib):
    p = Paint(name)
    h = p.m("ADD", p.attr("along"), p.m("MULTIPLY", p.m("SUBTRACT", p.noise(4.0, 3), 0.5), 0.5))
    return p.done(p.mix(p.step(p.attr("ripple"), 0.86, 0.02), p.tones(h, tones, (0.32, 0.7)), rib))


def mat_cap(name, tones, spot, gills):
    """A mushroom cap: pale spots ringed in ink on top, striped gills below."""
    p = Paint(name)
    h = p.m("ADD", p.attr("along"), p.m("MULTIPLY", p.m("SUBTRACT", p.noise(2.2, 4), 0.5), 0.6))
    c = p.tones(h, tones, (0.25, 0.55, 0.88))
    n = p.t.nodes.new("ShaderNodeTexVoronoi")
    n.feature = "F1"
    p.put(n.inputs["Vector"], p.warped(0.12, 3.0))
    n.inputs["Scale"].default_value = 1.9
    sep = p.t.nodes.new("ShaderNodeSeparateColor")
    p.t.links.new(n.outputs["Color"], sep.inputs[0])
    size = p.m("ADD", 0.16, p.m("MULTIPLY", sep.outputs[1], 0.2))
    used = p.m("LESS_THAN", sep.outputs[0], 0.72)
    c = p.mix(p.m("MULTIPLY", used, p.m("LESS_THAN", n.outputs["Distance"], p.m("ADD", size, 0.045))), c, tones[0])
    c = p.mix(p.m("MULTIPLY", used, p.m("LESS_THAN", n.outputs["Distance"], size)), c, spot)
    under = p.mix(p.step(p.attr("ripple"), 0.5, 0.04), *gills)
    return p.done(p.mix(p.below(p.nz, -0.12), c, under))


def mat_crystal(name, tones):
    p = Paint(name)
    h = p.m("ADD", p.attr("along"), p.m("MULTIPLY", p.m("SUBTRACT", p.noise(2.0, 2, (2, 2, 0.6)), 0.5), 0.5))
    return p.done(p.mix(p.edges(0.02, 0.985), p.tones(h, tones, (0.35, 0.72)), "#f2fbff"))


# ---------------------------------------------------------------- shapes

def layers(bm):
    return bm.verts.layers.float.new("along"), bm.verts.layers.float.new("ripple")


def tube(points, radii, mat, sides=8, ribs=0.0, name="tube"):
    """A round, or ribbed, tube along some points. A last radius of 0 makes a tip."""
    bm = bmesh.new()
    along, ripple = layers(bm)
    prev, first = None, None
    ref = Vector((1, 0, 0))
    for i, (c, r) in enumerate(zip(points, radii)):
        way = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        a = (ref - way * ref.dot(way)).normalized()
        ref, b = a, way.cross(a)
        if r == 0:
            tip = bm.verts.new(c)
            tip[along], tip[ripple] = 1.0, 1.0
            for k in range(sides):
                bm.faces.new((prev[k], prev[(k + 1) % sides], tip))
            prev = None
            break
        ring = []
        for k in range(sides):
            rr = r * (1 - ribs * (k % 2))
            v = bm.verts.new(c + (a * math.cos(k * math.tau / sides) + b * math.sin(k * math.tau / sides)) * rr)
            v[along], v[ripple] = i / (len(points) - 1), 1.0 - k % 2
            ring.append(v)
        if prev:
            for k in range(sides):
                bm.faces.new((prev[k], prev[(k + 1) % sides], ring[(k + 1) % sides], ring[k]))
        first = first or ring
        prev = ring
    bm.faces.new(first)
    if prev:
        bm.faces.new(prev)
    return new_obj(name, bm, mat)


def blob(x, y, z, sx, sy, sz, mat, turn=(0, 0, 0), sub=2, flat=False):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    spin = Matrix.Rotation(turn[2], 4, "Z") @ Matrix.Rotation(turn[1], 4, "Y") @ Matrix.Rotation(turn[0], 4, "X")
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, z)) @ spin @ Matrix.Diagonal((sx, sy, sz, 1)), verts=bm.verts)
    return new_obj("blob", bm, mat, flat)


def rosette(rng, at, count, size, width, rise, mat, droop=1.2, inner=0.03, segs=5):
    """Broad leaves, or petals, arching out from a point."""
    bm = bmesh.new()
    along, ripple = layers(bm)
    spin = rng.uniform(0, math.tau)
    for i in range(count):
        a = spin + (i + rng.uniform(-0.18, 0.18)) / count * math.tau
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-out.y, out.x, 0))
        length, up = size * rng.uniform(0.82, 1.12), rise * rng.uniform(0.8, 1.2)
        prev = None
        for s in range(segs + 1):
            t = s / segs
            c = at + out * (inner + length * t) + UP * length * (up * t * 1.5 - droop * t * t)
            if s == segs:
                tip = bm.verts.new(c)
                tip[along] = 1.0
                for q in range(4):
                    bm.faces.new((prev[q], prev[(q + 1) % 4], tip))
                break
            w = length * width * max(math.sin(math.pi * (0.08 + 0.82 * t)), 0.18)
            ring = [bm.verts.new(c + side * w + UP * w * 0.25), bm.verts.new(c), bm.verts.new(c - side * w + UP * w * 0.25),
                    bm.verts.new(c - UP * w * 0.22)]
            for q, v in enumerate(ring):
                v[along], v[ripple] = t, 1.0 if q == 1 else 0.0
            if prev:
                for q in range(4):
                    bm.faces.new((prev[q], prev[(q + 1) % 4], ring[(q + 1) % 4], ring[q]))
            else:
                bm.faces.new(ring)
            prev = ring
    return new_obj("leaves", bm, mat)


def flower(rng, at, size, petals, heart):
    return [rosette(rng, at, 5, size, 0.42, 0.5, petals, 0.5, 0.0, 3), blob(*(at + UP * size * 0.16), size * 0.24, size * 0.24, size * 0.2, heart, sub=1, flat=True)]


def scatter(rng, count, taken, gap=0.5, reach=(0.0, 0.84)):
    """Free spots on a tile, away from the ones taken, which they are added to."""
    out = []
    for tries in range(4000):
        x, y = rng.uniform(-2.3, 2.3), rng.uniform(-2.6, 2.6)
        if reach[0] <= hexd(x, y) < reach[1] and all(math.hypot(x - a, y - b) > gap for a, b in taken):
            taken.append((x, y))
            out.append((x, y))
            if len(out) == count:
                break
    return out


def cactus(rng, x, y, z, height, r, mat, arms=(), petals=None, heart=None):
    """A saguaro. Each arm is (height share, angle, reach, length)."""
    def column(path, rr):
        # Round the end off over the last few rings.
        n = len(path)
        ends = {n - 4: 0.97, n - 3: 0.82, n - 2: 0.5, n - 1: 0.0}
        return tube(path, [rr * ends.get(i, 1.0) for i in range(n)], mat, 14, 0.2, "cactus")

    foot = Vector((x, y, z - 0.08))
    steps = [0, 0.25, 0.5, 0.75]
    path = [foot + UP * (height - r) * t for t in steps] + [foot + UP * (height - r * k) for k in (1.0, 0.45, 0.12, 0.0)]
    out = [column(path, r)]
    tops = [path[-1]]
    for share, angle, reach, length in arms:
        way = Vector((math.cos(angle), math.sin(angle), 0))
        at, rr = foot + UP * height * share, r * 0.66
        path = [at + way * r * 0.5]
        for k in range(1, 5):
            t = k / 4 * math.pi / 2
            path.append(at + way * (r * 0.5 + (reach - r * 0.5) * math.sin(t)) + UP * (1 - math.cos(t)) * reach * 0.6)
        up = path[-1]
        path += [up + UP * length * 0.5] + [up + UP * (length - rr * k) for k in (1.0, 0.45, 0.12, 0.0)]
        out.append(column(path, rr))
        tops.append(path[-1])
    if petals:
        for top in tops:
            out += flower(rng, top - UP * 0.03, 0.24, petals, heart)
    return out


def prickly_pear(rng, x, y, z, size, mat, petals, heart):
    out = []
    for dx, dz, lean, s in ((0, 0.42, 0.0, 1.0), (-0.36, 0.98, -0.5, 0.8), (0.34, 1.02, 0.45, 0.85), (0.02, 1.25, 0.05, 0.66), (0.62, 1.5, 0.7, 0.55)):
        turn = rng.uniform(-0.35, 0.35)
        out.append(blob(x + dx * size, y + rng.uniform(-0.06, 0.06), z + dz * size, 0.36 * size * s, 0.11 * size * s, 0.5 * size * s, mat, (0, lean, turn)))
    out += flower(rng, Vector((x + 0.04 * size, y, z + 1.56 * size)), 0.17, petals, heart)
    out += flower(rng, Vector((x - 0.6 * size, y, z + 1.34 * size)), 0.14, petals, heart)
    return out


def hoodoo(rng, x, y, z, r, count, mat):
    """Weathered stones piled on each other."""
    out = []
    for i in range(count):
        s = r * (1.0 - 0.17 * i) * rng.uniform(0.9, 1.1) * (1.28 if i == count - 1 and count > 2 else 1.0)
        h = s * rng.uniform(0.42, 0.5)
        out.append(boulder(rng, x + rng.uniform(-0.06, 0.06), y + rng.uniform(-0.06, 0.06), z + h * 0.6, s, s * 0.9, h, mat, 18))
        z += h * 1.25
    return out


def crown(rng, x, y, z, r, h, mat, points=11):
    """A layer of jungle canopy: a dome of leaves with a ragged, drooping hem."""
    bm = bmesh.new()
    along, _ = layers(bm)
    n = points * 2
    spin = rng.uniform(0, math.tau)
    apex, under = bm.verts.new((x, y, z + h)), bm.verts.new((x, y, z + h * 0.1))
    rings = []
    for share, level, t in ((0.42, 0.86, 0.35), (0.8, 0.45, 0.65), (1.0, 0.0, 1.0)):
        ring = []
        for k in range(n):
            a = spin + (k + rng.uniform(-0.18, 0.18)) * math.tau / n
            tip = k % 2 == 0
            rr = r * share * rng.uniform(0.93, 1.07) * (1.0 if tip or share < 0.5 else 0.82)
            v = bm.verts.new((x + rr * math.cos(a), y + rr * math.sin(a), z + h * (level + (0.1 if tip else -0.08) * share) - (0.3 * h if tip and share == 1.0 else 0)))
            v[along] = t if tip else t * 0.6
            ring.append(v)
        rings.append(ring)
    for k in range(n):
        q = (k + 1) % n
        bm.faces.new((rings[0][k], rings[0][q], apex))
        for a, b in zip(rings, rings[1:]):
            bm.faces.new((b[k], b[q], a[q], a[k]))
        bm.faces.new((rings[2][q], rings[2][k], under))
    return new_obj("crown", bm, mat)


def jungle_tree(rng, x, y, z, height, r, bark, leaves, vine, lean=0.35, tiers=3):
    """Buttressed trunk, a few boughs, and layers of canopy with vines hanging from them."""
    a0 = rng.uniform(0, math.tau)
    away = Vector((math.cos(a0), math.sin(a0), 0))
    foot = Vector((x, y, z - 0.08))
    w = r * 0.17
    path = [foot + away * lean * t * t + UP * height * 0.86 * t for t in (0, 0.12, 0.4, 0.7, 1.0)]
    out = [tube(path, [w * 1.5, w * 1.05, w * 0.85, w * 0.7, w * 0.45], bark, 8, 0.12, "trunk")]
    for k in range(5):
        a = a0 + (k + rng.uniform(-0.2, 0.2)) * math.tau / 5
        way = Vector((math.cos(a), math.sin(a), 0))
        out.append(tube([foot + UP * height * 0.2 + way * w * 0.5, foot + UP * height * 0.08 + way * w * 1.7, foot + way * w * 3.3 - UP * 0.02], [w * 0.4, w * 0.42, w * 0.22], bark, 5, 0, "root"))
    top = path[-1]
    spots = [(top, r, 0.62)]
    for k in range(tiers):
        a = a0 + 1.0 + k * math.tau / tiers
        way = Vector((math.cos(a), math.sin(a), 0))
        at = foot.lerp(top, 0.74 - 0.1 * (k % 2)) + way * r * 0.62
        out.append(tube([foot.lerp(top, 0.52), foot.lerp(top, 0.62) + way * r * 0.3, at], [w * 0.5, w * 0.4, w * 0.25], bark, 5, 0, "bough"))
        spots.append((at, r * rng.uniform(0.7, 0.82), 0.55))
    for at, rr, tall in spots:
        out.append(crown(rng, at.x, at.y, at.z, rr, rr * tall, leaves))
        for k in range(2):
            a = rng.uniform(0, math.tau)
            hang = at + Vector((math.cos(a), math.sin(a), 0)) * rr * 0.72
            drop = rng.uniform(0.35, 0.6) * (hang.z - z)
            out.append(tube([hang + UP * 0.05, hang - UP * drop * 0.5 + away * 0.05, hang - UP * drop], [0.032, 0.03, 0.045], vine, 4, 0, "vine"))
    return out


def mushroom(rng, x, y, z, height, r, cap, stem, tall=0.6, lean=0.25, segs=18, ring=True):
    a0 = rng.uniform(0, math.tau)
    away = Vector((math.cos(a0), math.sin(a0), 0))
    foot = Vector((x, y, z - 0.06))
    w = r * 0.21
    path = [foot + away * lean * t * t + UP * (height - r * tall * 0.8) * t for t in (0, 0.14, 0.45, 0.75, 1.0)]
    out = [tube(path, [w * 1.45, w * 1.15, w * 0.9, w * 0.8, w * 0.9], stem, 9, 0, "stem")]
    tilt = Matrix.Translation(path[-1]) @ Matrix.Rotation(0.16 * lean / 0.25, 4, UP.cross(away))
    if ring:
        # A ragged skirt round the stem
        bm = bmesh.new()
        along, _ = layers(bm)
        high, low = [], []
        for k in range(12):
            a = k * math.tau / 12
            for store, rr, zz in ((high, w * 0.8, -0.04 * r), (low, w * (2.0 if k % 2 else 1.7), -0.26 * r)):
                store.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, zz)))
        for k in range(12):
            q = (k + 1) % 12
            bm.faces.new((low[k], low[q], high[q], high[k]))
        bm.faces.new(low)
        bm.faces.new(high)
        bmesh.ops.transform(bm, matrix=tilt @ Matrix.Translation((0, 0, -r * 0.12)), verts=bm.verts)
        out.append(new_obj("skirt", bm, stem))
    bm = bmesh.new()
    along, ripple = layers(bm)
    waves = [rng.uniform(0, math.tau) for _ in range(2)]
    rows = []
    #            radius, height, along
    profile = ((0.3, 0.95, 0.12), (0.6, 0.78, 0.35), (0.85, 0.46, 0.65), (0.99, 0.12, 0.92), (0.97, -0.06, 1.0), (0.6, 0.06, 0.5), (0.18, 0.1, 0.0))
    for share, level, t in profile:
        row = []
        for k in range(segs):
            a = k * math.tau / segs
            wave = 1 + 0.05 * math.sin(2 * a + waves[0]) + 0.03 * math.sin(3 * a + waves[1])
            v = bm.verts.new((r * share * wave * math.cos(a), r * share * wave * math.sin(a), r * tall * (level + 0.05 * share * math.sin(2 * a + waves[1]))))
            v[along], v[ripple] = t, k % 2
            row.append(v)
        rows.append(row)
    apex = bm.verts.new((0, 0, r * tall))
    for k in range(segs):
        q = (k + 1) % segs
        bm.faces.new((rows[0][k], rows[0][q], apex))
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((b[k], b[q], a[q], a[k]))
    bm.faces.new(rows[-1])
    bmesh.ops.transform(bm, matrix=tilt, verts=bm.verts)
    top = new_obj("cap", bm, cap)
    for f in top.data.polygons:
        f.use_smooth = f.normal.z > 0.05
    return out + [top]


def crystal(rng, x, y, z, height, r, mat, lean=0.4):
    a = rng.uniform(0, math.tau)
    way = (UP + Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.3, 1.0) * lean).normalized()
    foot = Vector((x, y, z - 0.1))
    return tube([foot, foot + way * height * 0.7, foot + way * height], [r * 0.85, r, 0], mat, 6, 0, "crystal")


def lily(rng, x, y, z, r, mat):
    """A floating pad with a notch."""
    bm = bmesh.new()
    along, ripple = layers(bm)
    spin, n = rng.uniform(0, math.tau), 14
    rows = []
    for zz, rr in ((0.035, 1.0), (0.0, 0.97)):
        rows.append([bm.verts.new((x, y, z + zz))] + [bm.verts.new((x + r * rr * math.cos(spin + 0.25 + k / n * 5.78), y + r * rr * math.sin(spin + 0.25 + k / n * 5.78), z + zz)) for k in range(n + 1)])
    for k, v in enumerate(rows[0]):
        v[along] = 1.0 if k else 0.0
        v[ripple] = 1.0 if k and k % 3 == 1 else 0.0
    for k in range(1, n + 1):
        bm.faces.new((rows[0][0], rows[0][k], rows[0][k + 1]))
        bm.faces.new((rows[1][0], rows[1][k + 1], rows[1][k]))
    m = n + 2
    for k in range(m):
        bm.faces.new((rows[0][k], rows[1][k], rows[1][(k + 1) % m], rows[0][(k + 1) % m]))
    return new_obj("lily", bm, mat)


# ---------------------------------------------------------------- parts every biome shares

def ripples(x, y):
    bend = 0.55 * noise.noise(Vector((x * 0.45, y * 0.45, 7.7)))
    t = ((y * 0.94 + x * 0.34 + bend) / 0.78) % 1.0
    return t / 0.72 if t < 0.72 else 1 - (t - 0.72) / 0.28


def rippled_body(mat):
    """The sand tile's dunes. Returns the body and its height."""
    def mask(x, y):
        return smooth(0.95, 0.72, hexd(x, y))

    def h(x, y):
        r = ripples(x, y)
        return mask(x, y) * (0.11 * r * r * (3 - 2 * r) + 0.10 * (0.5 + noise.noise(Vector((x * 0.5, y * 0.5, 1.2)))))

    body = hex_body("body", mat, 26, h)
    a = body.data.attributes.new("ripple", "FLOAT", "POINT")
    b = body.data.attributes.new("ripple_mask", "FLOAT", "POINT")
    for i, v in enumerate(body.data.vertices):
        a.data[i].value = ripples(v.co.x, v.co.y)
        b.data[i].value = mask(v.co.x, v.co.y)
    return body, h


def waves(x, y):
    return smooth(0.95, 0.65, hexd(x, y)) * 0.06 * math.sin(2.6 * y + 0.9 * x + 1.6 * noise.noise(Vector((x * 0.6, y * 0.6, 4))))


def water_body(mat):
    return hex_body("body", mat, 16, waves, rim_z=WATER_Z, bevel=0.0001)


# ---------------------------------------------------------------- desert

SANDSTONE = dict(tones=("#96563a", "#ad6a47", "#c48258"), marks=("#d99a6c", "#7a4334"), shade=("#6b3c33", "#7c483a"))
BAKED = ("#6e3f30", "#8c5239", "#a96846", "#bf7f53", "#cf9562")


def desert_ground():
    return mat_grass("hardpan", ("#c98f56", "#d79f63", "#e2af72"), "#efc68c", "#b87a4a", "#b57a4c", "#7b4c36", BAKED, ("#a08067", "#b99a7c"), "#d79f63")


def dry_tufts(rng, h, spots, blade):
    return [tuft(rng, x, y, h(x, y), rng.randint(5, 8), rng.uniform(0.24, 0.44), blade) for x, y in spots]


def desert_grass(ink):
    rng = random.Random(5)
    h = rolling(0.16, 0.5, 9.1)
    body = hex_body("body", desert_ground(), 12, h)
    blade, stone = mat_blade("straw", ("#8a6a3a", "#b8934f", "#dcc078")), mat_stone(0, name="sandstone", crack=0.2, **SANDSTONE)
    taken = [(-1.2, 0.9), (1.35, -0.9)]
    props = [boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.3, s, s * 0.7, stone, 12) for x, y, s in ((-1.25, 0.95, 0.26), (-0.9, 1.18, 0.14), (1.4, -0.85, 0.2))]
    props += dry_tufts(rng, h, scatter(rng, 6, taken, 0.8, (0.3, 0.84)), blade)
    return finish("desert_grass", [body], props, ink)


def desert_rock(ink):
    rng = random.Random(12)
    body = hex_body("body", mat_crevice("mesa", ("#7c4434", "#9a583e", "#b8704a"), "#cf8d60", "#3b2027", 2.2), 1, lambda x, y: 0.0, rim_z=-0.22, bevel=0.0001)
    plates = slabs(rng, mat_slab("mesa_top", ("#a5623f", "#b57048", "#c48053"), "#d6976a", ("#cf9562", "#e0ad78"), "#e0a878", "#5a3029"), 0.2)
    stone = mat_stone(0, name="hoodoo", crack=0.3, **SANDSTONE)
    props = hoodoo(rng, -0.85, 0.95, 0.12, 0.72, 4, stone) + hoodoo(rng, 1.35, -0.75, 0.1, 0.42, 2, stone)
    props += [boulder(rng, *a, stone, 13) for a in ((0.1, 1.45, 0.12, 0.34, 0.3, 0.24), (0.75, -1.4, 0.06, 0.24, 0.2, 0.17))]
    return finish("desert_rock", [body] + plates, props, ink)


def desert_sand(ink):
    rng = random.Random(22)
    body, h = rippled_body(mat_sand("dune", ("#dcae70", "#e8bf82", "#f0cd95"), "#fbe3b4", "#c18a54", "#8c5a3d", "#b07a4c", BAKED))
    peb = mat_pebble("rust_pebble", ("#8f5a42", "#a86f50", "#c08a66"))
    props = [boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.25, s, s * 0.7, peb, 12) for x, y, s in ((-1.2, 1.0, 0.2), (-0.9, 1.25, 0.1), (1.4, -0.6, 0.15), (0.3, -1.7, 0.1))]
    props += dry_tufts(rng, h, [(1.05, 1.25)], mat_blade("straw", ("#8a6a3a", "#b8934f", "#dcc078")))
    return finish("desert_sand", [body], props, ink)


def desert_water(ink):
    rng = random.Random(34)
    rocks = ((-1.05, 0.85, 0.36), (1.3, -0.85, 0.24))
    body = water_body(mat_water(rocks, "oasis", ("#1f8c8c", "#2fa9a0", "#54c4b0"), "#a8ecd2", "#f4fff0", ("#155a68", "#1b7580", "#259490"), ("#6e3f30", "#8c5239", "#bf7f53", "#e0b478"), ("#a08067", "#b99a7c")))
    stone = mat_stone(0, wet=WATER_Z + 0.03, name="oasis_stone", damp="#6b4640", **SANDSTONE)
    props = [boulder(rng, x, y, WATER_Z + r * 0.1, r, r * 0.9, r * 0.8, stone, 14, 0.012) for x, y, r in rocks]
    reed = mat_blade("reed", ("#4d6a34", "#7d9a45", "#c0c86a"))
    props += [tuft(rng, x, y, WATER_Z, n, s, reed) for x, y, n, s in ((-0.45, 1.35, 7, 0.95), (-1.45, 0.3, 6, 0.75), (1.55, -0.3, 6, 0.8))]
    pad = mat_leaf("oasis_pad", ("#3f7a45", "#5c9a50", "#86b85c"), "#b5d47c")
    props += [lily(rng, x, y, WATER_Z + 0.06, r, pad) for x, y, r in ((0.35, 0.5, 0.3), (0.85, 0.85, 0.21), (-0.3, -1.1, 0.26))]
    props += flower(rng, Vector((0.35, 0.5, WATER_Z + 0.12)), 0.2, mat_plain("lotus", ("#f0a6b8", "#f7c3cc", "#fde0de")), mat_plain("lotus_heart", ("#e8b23c", "#f2c64e", "#f7d873")))
    return finish("desert_water", [body], props, ink, rough=0.35)


def desert_trees(ink):
    rng = random.Random(9)
    h = rolling(0.14, 0.5, 6.4)
    body = hex_body("body", desert_ground(), 12, h)
    skin, petals, heart = mat_cactus(), mat_plain("cactus_flower", ("#d63f78", "#e85a8c", "#f58bab")), mat_plain("cactus_heart", ("#f0c040", "#f7d560", "#fbe58e"))
    big, taken = [], []
    for x, y, tall, r, arms in ((-0.75, 0.85, 5.6, 0.42, ((0.36, 0.4, 0.95, 1.7), (0.5, 3.5, 0.9, 1.35))),
                                (1.2, 0.55, 4.0, 0.36, ((0.4, 5.2, 0.8, 1.2),)),
                                (-1.25, -0.95, 2.7, 0.31, ((0.42, 1.0, 0.65, 0.75),))):
        big += cactus(rng, x, y, h(x, y), tall, r, skin, arms, petals, heart)
        taken.append((x, y))
    pad = mat_plain("pear", ("#4f7f4c", "#6a9a58", "#89b368"), "#eadfae", 2.2, 10, 0.68)
    big += prickly_pear(rng, 0.65, -1.15, h(0.65, -1.15), 0.82, pad, petals, heart)
    taken += [(0.65, -1.15), (1.05, -1.15)]
    props = dry_tufts(rng, h, scatter(rng, 7, taken, 0.62), mat_blade("straw", ("#8a6a3a", "#b8934f", "#dcc078")))
    stone = mat_stone(0, name="sandstone", crack=0.2, **SANDSTONE)
    props += [boulder(rng, x, y, h(x, y) + 0.02, 0.24, 0.2, 0.15, stone, 12) for x, y in scatter(rng, 2, taken, 0.5)]
    return finish("desert_trees", [body], props, ink, big=big)


# ---------------------------------------------------------------- jungle

LOAM = ("#2c1f22", "#3d2928", "#50352d", "#634233", "#74503b")
JUNGLE_MOSS = ("#2f6b3c", "#4f9440")


def jungle_ground():
    return mat_grass("jungle_floor", ("#1f4a35", "#285a39", "#336b3d"), "#4a8540", "#57402f", "#17382c", "#122a24", LOAM, ("#59605a", "#707a6c"), "#2f6b3c")


def jungle_leaf():
    return mat_leaf("broadleaf", ("#1f6040", "#35894a", "#6cb84f"), "#b9e070")


def jungle_petals():
    return mat_plain("orchid", ("#c42f74", "#e2508c", "#f387ae")), mat_plain("orchid_heart", ("#f2a93a", "#f8c552", "#fbdc80"))


def jungle_grass(ink):
    rng = random.Random(6)
    h = rolling(0.17, 0.6, 2.4)
    body = hex_body("body", jungle_ground(), 12, h)
    leaf, blade, (petals, heart) = jungle_leaf(), mat_blade("jungle_blade", ("#1e5238", "#3a8343", "#7dbb4e")), jungle_petals()
    taken, props = [], []
    for x, y in scatter(rng, 2, taken, 1.4, (0.4, 0.8)):
        props.append(rosette(rng, Vector((x, y, h(x, y))), rng.randint(5, 7), rng.uniform(0.38, 0.55), 0.24, 0.75, leaf))
    for x, y in scatter(rng, 6, taken, 0.6, (0.25, 0.84)):
        props.append(tuft(rng, x, y, h(x, y), rng.randint(5, 7), rng.uniform(0.28, 0.46), blade))
    for x, y in scatter(rng, 1, taken, 0.42, (0.3, 0.8)):
        props += flower(rng, Vector((x, y, h(x, y) + 0.1)), 0.17, petals, heart)
    return finish("jungle_grass", [body], props, ink)


def jungle_rock(ink):
    rng = random.Random(13)
    body = hex_body("body", mat_crevice("basalt", ("#2f3d40", "#3e4e4c", "#4f6058"), "#4f7a48", "#141d20"), 1, lambda x, y: 0.0, rim_z=-0.22, bevel=0.0001)
    plates = slabs(rng, mat_slab("basalt_top", ("#4a5a56", "#586962", "#68796d"), "#7b8c7b", JUNGLE_MOSS, "#8a9a86", "#1f2b2d"), 0.2)
    stone = mat_stone(0.44, name="mossy", tones=("#53635e", "#66776d", "#7c8c7e"), marks=("#93a28f", "#3f4c4b"), mosses=JUNGLE_MOSS, shade=("#33413f", "#42514c"), crack=0.3)
    props = [boulder(rng, *a, stone, 14) for a in (
        (-0.95, 1.0, 0.25, 0.78, 0.62, 0.8), (-0.1, 1.45, 0.12, 0.42, 0.38, 0.44), (1.4, -0.85, 0.1, 0.46, 0.36, 0.36), (1.0, -1.35, 0.05, 0.22, 0.2, 0.18))]
    leaf, (petals, heart) = jungle_leaf(), jungle_petals()
    for x, y, z, s in ((-1.55, 0.25, 0.1, 0.55), (0.45, 1.15, 0.12, 0.45), (0.95, -0.55, 0.1, 0.4)):
        props.append(rosette(rng, Vector((x, y, z)), 6, s, 0.22, 0.7, leaf))
    vine = mat_plain("vine", ("#24603a", "#3a8343", "#5ba648"))
    # Creepers over the big stone and across the slabs
    props.append(tube([Vector(p) for p in ((-1.7, 0.75, 0.16), (-1.45, 0.75, 0.62), (-0.95, 0.8, 1.02), (-0.5, 0.62, 0.7), (-0.3, 0.4, 0.2), (0.3, 0.1, 0.18), (0.8, 0.3, 0.17))], [0.04] * 7, vine, 5, 0, "vine"))
    props += flower(rng, Vector((-0.75, 0.62, 0.98)), 0.2, petals, heart)
    return finish("jungle_rock", [body] + plates, props, ink)


def jungle_sand(ink):
    """River mud, littered with leaves."""
    rng = random.Random(23)
    body, h = rippled_body(mat_sand("mud", ("#7d5a40", "#8c674a", "#9b7655"), "#b08c66", "#664634", "#3f2a26", "#58402f", LOAM))
    peb = mat_pebble("mud_pebble", ("#5a625c", "#6f786e", "#879083"))
    taken = [(1.2, 1.1), (-1.3, -0.7)]
    props = [boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.25, s, s * 0.7, peb, 12) for x, y, s in ((1.15, 1.1, 0.22), (1.48, 0.85, 0.12), (-1.35, -0.7, 0.16))]
    props.append(rosette(rng, Vector((-1.15, 1.15, h(-1.15, 1.15))), 6, 0.5, 0.23, 0.75, jungle_leaf()))
    litter = [mat_plain("litter_a", ("#a5482f", "#c05f35", "#d67f43")), mat_plain("litter_b", ("#4f8a3f", "#6da44a", "#90bd5a"))]
    for i, (x, y) in enumerate(scatter(rng, 7, taken + [(-1.15, 1.15)], 0.5)):
        props.append(blob(x, y, h(x, y) + 0.03, 0.17, 0.075, 0.018, litter[i % 2], (0, 0, rng.uniform(0, 6)), 1, True))
    return finish("jungle_sand", [body], props, ink)


def jungle_water(ink):
    rng = random.Random(35)
    rocks = ((-1.15, 0.7, 0.3),)
    body = water_body(mat_water(rocks, "river", ("#1f5a50", "#2b7260", "#3f8c6c"), "#86c49a", "#d8f2d0", ("#12382f", "#194a40", "#226050"), ("#2c1f22", "#3d2928", "#634233", "#8c674a"), ("#59605a", "#707a6c")))
    stone = mat_stone(0.4, wet=WATER_Z + 0.03, name="river_stone", tones=("#53635e", "#66776d", "#7c8c7e"), mosses=JUNGLE_MOSS, damp="#2c3b3c")
    props = [boulder(rng, x, y, WATER_Z + r * 0.1, r, r * 0.9, r * 0.9, stone, 14, 0.012) for x, y, r in rocks]
    pad, (petals, heart) = mat_leaf("river_pad", ("#2c7a45", "#48a04e", "#82c758"), "#c4ea86"), jungle_petals()
    for x, y, r in ((0.45, 0.75, 0.46), (1.15, 0.35, 0.33), (0.15, 1.45, 0.3), (-0.55, -0.95, 0.42), (-1.2, -0.6, 0.27), (0.9, -1.2, 0.3)):
        props.append(lily(rng, x, y, WATER_Z + 0.06, r, pad))
    props += flower(rng, Vector((0.5, 0.8, WATER_Z + 0.12)), 0.27, petals, heart) + flower(rng, Vector((-0.55, -0.9, WATER_Z + 0.12)), 0.22, petals, heart)
    props.append(tuft(rng, 1.6, -0.55, WATER_Z, 7, 0.8, mat_blade("jungle_blade", ("#1e5238", "#3a8343", "#7dbb4e"))))
    return finish("jungle_water", [body], props, ink, rough=0.35)


def jungle_trees(ink):
    rng = random.Random(16)
    h = rolling(0.14, 0.55, 6.4)
    body = hex_body("body", jungle_ground(), 12, h)
    bark = mat_bark("jungle_bark", ("#4a3a34", "#635046", "#7d685a"), "#2b2122")
    canopy = mat_needles("canopy", ("#2b7040", "#459645", "#76bb4a", "#b4e065"), "#2a6a3c", "#17402f")
    vine, leaf = mat_plain("vine", ("#24603a", "#3a8343", "#5ba648")), jungle_leaf()
    big, taken = [], []
    for x, y, tall, r, tiers in ((-0.4, 0.6, 6.2, 1.7, 3), (1.0, -0.6, 4.2, 1.3, 3)):
        big += jungle_tree(rng, x, y, h(x, y), tall, r, bark, canopy, vine, 0.3, tiers)
        taken.append((x, y))
    # A banana plant and a low one
    for x, y, tall, size in ((-1.2, -1.05, 1.5, 1.0), (0.35, -1.75, 0.35, 0.75), (1.35, 1.05, 0.5, 0.7)):
        top = Vector((x, y, h(x, y) + tall))
        big.append(tube([Vector((x, y, h(x, y) - 0.08)), top], [0.11, 0.075], vine, 7, 0, "stalk"))
        big.append(rosette(rng, top, 7, size, 0.2, 1.0, leaf, 1.35, 0.03, 6))
        taken.append((x, y))
    props = [tuft(rng, x, y, h(x, y), rng.randint(5, 7), rng.uniform(0.28, 0.5), mat) for mat in [mat_blade("jungle_blade", ("#1e5238", "#3a8343", "#7dbb4e"))] for x, y in scatter(rng, 7, taken, 0.55)]
    petals, heart = jungle_petals()
    for x, y in scatter(rng, 3, taken, 0.4):
        props += flower(rng, Vector((x, y, h(x, y) + 0.12)), 0.19, petals, heart)
    return finish("jungle_trees", [body], props, ink, big=big)


# ---------------------------------------------------------------- mushrooms

SPOREBED = ("#211a35", "#2d2446", "#3a2f57", "#483b69", "#56487a")
SLATE = dict(tones=("#4b4870", "#5e5b86", "#74719c"), marks=("#8c89b3", "#38355a"), mosses=("#a14fa8", "#cf7bc8"), shade=("#302d4d", "#3e3b60"))


def spore_ground():
    return mat_grass("mycelium", ("#4a3d73", "#5a4b87", "#6c5c9b"), "#8d7bb8", "#3f7f8a", "#392e5c", "#2a2148", SPOREBED, ("#6b6590", "#8782aa"), "#6a549c")


def caps():
    purple = mat_cap("cap_purple", ("#5a1f86", "#7a2fae", "#9c47cf", "#c275e6"), "#f3dcfb", ("#c9a0dd", "#8a5fae"))
    pink = mat_cap("cap_pink", ("#8a1f7a", "#b0359a", "#d455b4", "#ee8acc"), "#ffe6f4", ("#e6aad2", "#a8609c"))
    return purple, pink


def stem_mat():
    return mat_bark("stem", ("#b9a5cc", "#cfbedd", "#e3d6ea"), "#8f7aa8")


def glow_blade():
    return mat_blade("glow_blade", ("#256a7c", "#35a0a0", "#8df0d0"))


def mushroom_patch(rng, h, spots, sizes, kinds, stem):
    out = []
    for i, (x, y) in enumerate(spots):
        s = rng.uniform(*sizes)
        out += mushroom(rng, x, y, h(x, y), s * 2.1, s, kinds[i % 2], stem, rng.uniform(0.6, 0.95), 0.08, 10, False)
    return out


def mushroom_grass(ink):
    rng = random.Random(7)
    h = rolling(0.17, 0.55, 5.2)
    body = hex_body("body", spore_ground(), 12, h)
    taken = []
    first = scatter(rng, 3, taken, 1.2, (0.45, 0.78))
    # Little families of mushrooms
    spots = [(x + dx, y + dy) for x, y in first for dx, dy in ((0, 0), (0.27, 0.12))]
    props = mushroom_patch(rng, h, spots, (0.12, 0.22), caps(), stem_mat())
    blade = glow_blade()
    props += [tuft(rng, x, y, h(x, y), rng.randint(5, 7), rng.uniform(0.24, 0.42), blade) for x, y in scatter(rng, 7, taken, 0.6, (0.25, 0.84))]
    return finish("mushroom_grass", [body], props, ink)


def mushroom_rock(ink):
    rng = random.Random(14)
    body = hex_body("body", mat_crevice("slate", ("#2b2747", "#393459", "#4a446d"), "#5f5988", "#15112a"), 1, lambda x, y: 0.0, rim_z=-0.22, bevel=0.0001)
    plates = slabs(rng, mat_slab("slate_top", ("#46436a", "#53507a", "#625f8b"), "#7774a0", SLATE["mosses"], "#8f8cba", "#1f1b38"), 0.2)
    stone = mat_stone(0.6, name="slate_stone", crack=0.3, **SLATE)
    props = [boulder(rng, *a, stone, 13) for a in ((-1.0, 1.05, 0.2, 0.62, 0.5, 0.55), (1.45, -0.9, 0.1, 0.4, 0.34, 0.3))]
    shard = mat_crystal("crystal", ("#2b8fa6", "#4cc6cf", "#a5f5e8"))
    for x, y, tall, r in ((-0.55, 1.25, 1.35, 0.2), (-0.25, 1.0, 0.85, 0.15), (-0.85, 1.5, 0.75, 0.14), (1.15, -1.2, 0.7, 0.13), (1.4, -1.3, 0.45, 0.1)):
        props.append(crystal(rng, x, y, 0.1, tall, r, shard))
    props += mushroom_patch(rng, lambda x, y: 0.12, ((-1.55, 0.35), (-1.3, 0.15), (0.95, -0.55)), (0.13, 0.22), caps(), stem_mat())
    return finish("mushroom_rock", [body] + plates, props, ink)


def mushroom_sand(ink):
    """Drifts of fallen spores, with puffballs."""
    rng = random.Random(24)
    body, h = rippled_body(mat_sand("spores", ("#b592c4", "#c6a6d2", "#d5badd"), "#ecdaf0", "#9474ad", "#5b4379", "#7f629b", SPOREBED))
    puff = mat_plain("puffball", ("#cdb6d6", "#e2d0e6", "#f3e8f2"), "#a184b5", 2.5, 8, 0.66)
    props = [blob(x, y, h(x, y) + r * 0.7, r, r, r * 0.88, puff) for x, y, r in ((1.1, 1.05, 0.27), (1.48, 0.85, 0.15), (0.85, 1.42, 0.12), (-1.3, -0.75, 0.2), (-1.05, -1.02, 0.11))]
    props += mushroom_patch(rng, h, ((-1.25, 1.1), (-1.0, 1.25)), (0.13, 0.2), caps(), stem_mat())
    return finish("mushroom_sand", [body], props, ink)


def mushroom_water(ink):
    rng = random.Random(36)
    rocks = ((-1.0, 0.8, 0.34), (1.3, -0.8, 0.24))
    body = water_body(mat_water(rocks, "glow_water", ("#12707c", "#1a9490", "#3cbfa2"), "#a4ffd8", "#eafff2", ("#173a63", "#1a5474", "#1f7a86"), ("#211a35", "#2d2446", "#483b69", "#8d74a8"), ("#6b6590", "#8782aa")))
    stone = mat_stone(0.5, wet=WATER_Z + 0.03, name="glow_stone", damp="#23305a", **SLATE)
    props = [boulder(rng, x, y, WATER_Z + r * 0.1, r, r * 0.9, r * 0.9, stone, 14, 0.012) for x, y, r in rocks]
    level = lambda x, y: WATER_Z
    props += mushroom_patch(rng, level, ((-0.45, 1.3), (-0.12, 1.42), (1.55, -0.3)), (0.18, 0.3), caps(), stem_mat())
    blade = glow_blade()
    props += [tuft(rng, x, y, WATER_Z, 6, s, blade) for x, y, s in ((-1.55, 0.2, 0.6), (0.95, -1.35, 0.55))]
    return finish("mushroom_water", [body], props, ink, rough=0.35)


def mushroom_trees(ink):
    rng = random.Random(10)
    h = rolling(0.14, 0.55, 6.4)
    body = hex_body("body", spore_ground(), 12, h)
    (purple, pink), stem = caps(), stem_mat()
    big, taken = [], []
    for x, y, tall, r, cap, shape in ((-0.65, 0.8, 5.9, 1.5, purple, 0.62), (1.2, 0.35, 4.0, 1.08, pink, 0.78), (-1.2, -0.95, 2.7, 0.82, purple, 0.95), (0.5, -1.3, 1.7, 0.6, pink, 0.7)):
        big += mushroom(rng, x, y, h(x, y), tall, r, cap, stem, shape)
        taken.append((x, y))
    props = mushroom_patch(rng, h, scatter(rng, 5, taken, 0.62), (0.14, 0.24), (purple, pink), stem)
    blade = glow_blade()
    props += [tuft(rng, x, y, h(x, y), rng.randint(5, 7), rng.uniform(0.26, 0.48), blade) for x, y in scatter(rng, 6, taken, 0.5)]
    return finish("mushroom_trees", [body], props, ink, big=big)


# ---------------------------------------------------------------- volcano

CINDER = ("#1b1518", "#292024", "#382c30", "#47393c", "#564648")
BASALT = dict(tones=("#3c373f", "#4b454d", "#5b545b"), marks=("#7a7076", "#29252c"), mosses=("#8a7f80", "#a89c9a"), shade=("#262229", "#332e36"))


def ash_ground():
    return mat_grass("ash", ("#3b3438", "#484045", "#564d51"), "#6d6264", "#7d3a28", "#2b2529", "#f0702c", CINDER, ("#5a5258", "#70666a"), "#4b4247")


def ember_blade():
    return mat_blade("ember_blade", ("#2b2326", "#6b3a2c", "#f08a3c"))


def dead_tree(rng, x, y, z, height, r, bark, leaves, boughs=6):
    """A burnt trunk with crooked boughs, and embers for leaves."""
    a0 = rng.uniform(0, math.tau)
    away = Vector((math.cos(a0), math.sin(a0), 0))
    foot = Vector((x, y, z - 0.08))
    path = [foot + away * 0.35 * math.sin(t * 3.0) + UP * height * t for t in (0, 0.1, 0.35, 0.6, 0.82, 1.0)]
    out = [tube(path, [r * 1.7, r * 1.1, r * 0.85, r * 0.65, r * 0.42, 0], bark, 8, 0.14, "trunk")]
    for k in range(boughs):
        t = 0.36 + 0.52 * k / boughs
        a = a0 + k * 2.4 + rng.uniform(-0.3, 0.3)
        way = Vector((math.cos(a), math.sin(a), 0))
        at = foot + away * 0.35 * math.sin(t * 3.0) + UP * height * t
        size = height * 0.34 * (1.15 - t)
        elbow = at + way * size * 0.65 + UP * size * 0.25
        tip = elbow + way * size * 0.35 + UP * size * 0.75
        out.append(tube([at, elbow, tip], [r * 0.5, r * 0.36, 0], bark, 6, 0, "bough"))
        fork = elbow + Vector((-way.y, way.x, 0)) * size * 0.5 + UP * size * 0.45
        out.append(tube([elbow, elbow.lerp(fork, 0.5) + UP * 0.05, fork], [r * 0.28, r * 0.2, 0], bark, 5, 0, "twig"))
        for end, s in ((tip, 0.34), (fork, 0.26)):
            out.append(rosette(rng, end - UP * 0.08, 5, s * rng.uniform(0.85, 1.2), 0.3, 0.9, leaves, 1.0, 0.0, 3))
    return out


def column(x, y, height, r, mat, z=0.05):
    return tube([Vector((x, y, z)), Vector((x, y, z + height))], [r, r], mat, 6, 0, "column")


def volcano_grass(ink):
    rng = random.Random(41)
    h = rolling(0.17, 0.55, 8.3)
    body = hex_body("body", ash_ground(), 12, h)
    stone, taken = mat_stone(0, name="cinder", crack=0.25, **BASALT), [(-1.2, 0.95), (1.35, -0.9)]
    props = [boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.2, s, s * 0.8, stone, 12) for x, y, s in ((-1.25, 0.95, 0.28), (-0.92, 1.2, 0.15), (1.4, -0.85, 0.2))]
    props += dry_tufts(rng, h, scatter(rng, 5, taken, 0.85, (0.3, 0.84)), ember_blade())
    return finish("volcano_grass", [body], props, ink)


def volcano_rock(ink):
    rng = random.Random(42)
    body = hex_body("body", mat_crevice("basalt_wall", ("#2b262d", "#393339", "#494148"), "#5f565b", "#ff7a2a", 0.5), 1, lambda x, y: 0.0, rim_z=-0.22, bevel=0.0001)
    plates = slabs(rng, mat_slab("basalt_plate", ("#3d3840", "#49434a", "#565056"), "#6b6267", ("#8c6a35", "#d0a040"), "#7b7176", "#241f26"), 0.2)
    stone = mat_stone(0.5, name="basalt_column", crack=0.25, **BASALT)
    props = [column(x, y, tall, 0.31, stone) for x, y, tall in ((-0.95, 0.95, 1.35), (-0.41, 0.95, 0.95), (-0.68, 1.42, 1.1), (-1.22, 0.48, 0.7), (-0.68, 0.48, 0.45), (-1.22, 1.42, 0.8), (1.35, -0.9, 0.55), (0.98, -1.12, 0.3))]
    return finish("volcano_rock", [body] + plates, props, ink)


def volcano_sand(ink):
    rng = random.Random(43)
    body, h = rippled_body(mat_sand("ash_drift", ("#80777a", "#908688", "#a09697"), "#bdb3b2", "#645a5e", "#3b3337", "#5a5054", CINDER))
    peb = mat_stone(0, name="cinder", crack=0.2, **BASALT)
    props = [boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.2, s, s * 0.8, peb, 12) for x, y, s in ((1.15, 1.1, 0.25), (1.5, 0.82, 0.13), (-1.35, -0.7, 0.18), (-1.1, -0.98, 0.1), (0.35, -1.7, 0.12))]
    props += dry_tufts(rng, h, [(-1.05, 1.2)], ember_blade())
    return finish("volcano_sand", [body], props, ink)


def volcano_water(ink):
    rng = random.Random(44)
    rocks = ((-0.95, 0.75, 0.42), (1.25, -0.8, 0.3))
    body = water_body(mat_water(rocks, "lava", ("#b5301a", "#de531d", "#f5842a"), "#ffc94f", "#fff0a0", ("#5e1614", "#8f2616", "#c23f1a"), CINDER[:4], ("#5a5258", "#70666a")))
    stone = mat_stone(0, wet=WATER_Z + 0.02, name="lava_stone", damp="#8f2616", crack=0.2, **BASALT)
    props = [boulder(rng, x, y, WATER_Z + r * 0.1, r, r * 0.9, r * 0.85, stone, 14, 0.012) for x, y, r in rocks]
    # Plates of cooled crust
    props += [boulder(rng, x, y, WATER_Z + 0.03, r, r * 0.75, 0.09, stone, 14) for x, y, r in ((0.55, 0.95, 0.46), (-0.35, -1.0, 0.5), (0.2, -0.05, 0.26), (-1.5, -0.45, 0.28), (1.45, 0.45, 0.25))]
    return finish("volcano_water", [body], props, ink, rough=0.6)


def volcano_trees(ink):
    rng = random.Random(45)
    h = rolling(0.14, 0.55, 6.4)
    body = hex_body("body", ash_ground(), 12, h)
    bark = mat_bark("charcoal", ("#241e22", "#322a2e", "#443a3d"), "#f0702c")
    leaves = mat_leaf("embers", ("#b5301a", "#ee6a22", "#ffb23e"), "#ffe27a")
    big, taken = [], []
    for x, y, tall, r, boughs in ((-0.6, 0.75, 5.8, 0.27, 8), (1.1, 0.35, 4.4, 0.22, 7), (-1.0, -1.05, 3.2, 0.18, 6), (0.65, -1.35, 2.4, 0.15, 5)):
        big += dead_tree(rng, x, y, h(x, y), tall, r, bark, leaves, boughs)
        taken.append((x, y))
    props = dry_tufts(rng, h, scatter(rng, 6, taken, 0.55), ember_blade())
    stone = mat_stone(0, name="cinder", crack=0.2, **BASALT)
    props += [boulder(rng, x, y, h(x, y) + 0.02, 0.24, 0.2, 0.17, stone, 12) for x, y in scatter(rng, 3, taken, 0.5)]
    return finish("volcano_trees", [body], props, ink, big=big)


# ---------------------------------------------------------------- frozen

PERMAFROST = ("#28303f", "#364154", "#465469", "#58687e", "#6d7f94")
FROST = dict(tones=("#66788c", "#7a8c9f", "#90a1b1"), marks=("#aebccb", "#4d5c70"), mosses=("#c3d7e4", "#e2eef5"), shade=("#404e63", "#505f74"))


def snow_ground():
    return mat_grass("snow", ("#83a1b9", "#93afc4", "#a4bed0"), "#bdd3e1", "#8aa6bd", "#87a5bc", "#6d8da6", PERMAFROST, ("#7a8c9f", "#93a5b5"), "#c9dce8")


def frost_blade():
    return mat_blade("frost_blade", ("#4c6f7e", "#7ea2b0", "#dcebf1"))


def ice():
    return mat_crystal("ice", ("#3f86b5", "#74b5d6", "#c3e8f4"))


def frozen_grass(ink):
    rng = random.Random(51)
    h = rolling(0.2, 0.5, 4.7)
    body = hex_body("body", snow_ground(), 12, h)
    stone, taken = mat_stone(0.36, name="snowy_stone", crack=0.2, **FROST), [(-1.2, 0.95), (1.35, -0.9)]
    props = [boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.2, s, s * 0.8, stone, 12) for x, y, s in ((-1.25, 0.95, 0.27), (-0.92, 1.2, 0.15), (1.4, -0.85, 0.2))]
    props += dry_tufts(rng, h, scatter(rng, 5, taken, 0.85, (0.3, 0.84)), frost_blade())
    return finish("frozen_grass", [body], props, ink)


def frozen_rock(ink):
    rng = random.Random(52)
    body = hex_body("body", mat_crevice("ice_wall", ("#3a6d97", "#4f88b0", "#6ba6c8"), "#a5d6e8", "#1d3a5a", 0.6), 1, lambda x, y: 0.0, rim_z=-0.22, bevel=0.0001)
    plates = slabs(rng, mat_slab("ice_plate", ("#5a92b8", "#6da6c8", "#84bad6"), "#a8d6e8", ("#c8dce8", "#e4f0f6"), "#c4e6f2", "#2a4f74"), 0.2)
    stone, shard = mat_stone(0.36, name="snowy_stone", crack=0.3, **FROST), ice()
    props = [boulder(rng, *a, stone, 13) for a in ((-1.1, 1.05, 0.2, 0.55, 0.46, 0.48), (1.45, -0.9, 0.1, 0.4, 0.34, 0.3))]
    props += [crystal(rng, x, y, 0.1, tall, r, shard, 0.5) for x, y, tall, r in ((-0.5, 1.2, 1.5, 0.24), (-0.15, 0.95, 0.95, 0.18), (-0.85, 1.6, 0.8, 0.16), (-0.6, 0.65, 0.6, 0.14), (1.05, -1.2, 0.75, 0.15), (1.3, -1.35, 0.45, 0.11))]
    return finish("frozen_rock", [body] + plates, props, ink)


def frozen_sand(ink):
    """Gravel with snow blown across it."""
    rng = random.Random(53)
    body, h = rippled_body(mat_sand("frozen_gravel", ("#6d7f94", "#7d8fa3", "#8d9fb1"), "#dbe8f0", "#58697f", "#36435a", "#4f5f75", PERMAFROST))
    stone = mat_stone(0.36, name="snowy_stone", crack=0.2, **FROST)
    props = [boulder(rng, x, y, h(x, y) + s * 0.1, s * 1.2, s, s * 0.75, stone, 12) for x, y, s in ((1.15, 1.1, 0.26), (1.5, 0.82, 0.14), (-1.35, -0.7, 0.2), (-1.08, -0.98, 0.11), (0.35, -1.7, 0.13))]
    props += dry_tufts(rng, h, [(-1.05, 1.2)], frost_blade())
    return finish("frozen_sand", [body], props, ink)


def frozen_water(ink):
    rng = random.Random(54)
    rocks = ((-1.1, 0.8, 0.3),)
    body = water_body(mat_water(rocks, "icy_water", ("#184a72", "#235f8a", "#3377a2"), "#8fc8e0", "#eef8fc", ("#10304f", "#174163", "#1f547b"), PERMAFROST[:4], ("#7a8c9f", "#93a5b5")))
    stone = mat_stone(0.36, wet=WATER_Z + 0.03, name="icy_stone", damp="#2b3f58", **FROST)
    props = [boulder(rng, x, y, WATER_Z + r * 0.1, r, r * 0.9, r * 0.9, stone, 14, 0.012) for x, y, r in rocks]
    floe = mat_plain("floe", ("#a9cede", "#c0dde9", "#d8ebf2"), None, 1.4)
    props += [boulder(rng, x, y, WATER_Z + 0.04, r, r * 0.78, 0.12, floe, 13) for x, y, r in ((0.6, 0.85, 0.62), (-0.4, -0.95, 0.68), (1.4, -0.3, 0.36), (0.05, 0.05, 0.27), (-1.5, -0.35, 0.33), (0.75, -1.4, 0.34), (-0.25, 1.6, 0.28))]
    return finish("frozen_water", [body], props, ink, rough=0.35)


def frozen_trees(ink):
    rng = random.Random(55)
    h = rolling(0.14, 0.55, 6.4)
    body = hex_body("body", snow_ground(), 12, h)
    bark = mat_bark("frozen_bark", ("#43404a", "#57525c", "#6e6871"), "#2a2833")
    needles = mat_needles("snowy_needles", ("#24505c", "#33687a", "#a5c6d6", "#e6f1f7"), "#2a5a68", "#1c3a48")
    big, taken = [], []
    for x, y, tall, r in ((-0.7, 0.9, 6.2, 1.35), (1.15, 0.7, 4.8, 1.1), (-1.2, -0.95, 3.3, 0.85), (0.6, -1.2, 2.3, 0.7)):
        big += conifer(rng, x, y, h(x, y), tall, r, bark, needles)
        taken.append((x, y))
    shard = ice()
    props = [crystal(rng, x, y, h(x, y), 0.6, 0.12, shard) for x, y in scatter(rng, 3, taken, 0.55)]
    props += dry_tufts(rng, h, scatter(rng, 5, taken, 0.5), frost_blade())
    return finish("frozen_trees", [body], props, ink, big=big)


# ---------------------------------------------------------------- machine graveyard

SCRAP_SOIL = ("#231e22", "#332a2b", "#483631", "#5e4437", "#74523f")
RUST = ("#7a4329", "#98572f", "#b87038")


def mat_plate():
    """Riveted deck plates, rusting where the paint has gone."""
    p = Paint("deck")
    c = p.tones(p.noise(0.9, 5), ("#57595f", "#65676c", "#747577"), (0.44, 0.57))
    rust = p.noise(1.0, 6, offset=31)
    for level, colour in zip((0.6, 0.63, 0.68), RUST):
        c = p.mix(p.step(rust, level), c, colour)
    c = p.mix(p.step(p.noise(7, 4, offset=3), 0.66), c, "#8b8b89")
    seam, corner = None, None
    for axis, size, shift in ((p.x, 1.45, 0.35), (p.y, 1.15, 0.6)):
        # Metres to the nearest seam
        d = p.m("ABSOLUTE", p.m("SUBTRACT", p.m("PINGPONG", p.m("ADD", axis, shift + 20 * size), size / 2), 0.0))
        rivet = p.m("ABSOLUTE", p.m("SUBTRACT", d, 0.13))
        seam = d if seam is None else p.m("MINIMUM", seam, d)
        square = p.m("MULTIPLY", rivet, rivet)
        corner = square if corner is None else p.m("ADD", corner, square)
    c = p.mix(p.m("LESS_THAN", p.m("ABSOLUTE", p.m("SUBTRACT", seam, 0.035)), 0.014), c, "#9b9a96")
    c = p.mix(p.m("LESS_THAN", seam, 0.02), c, INK)
    c = p.mix(p.m("LESS_THAN", corner, 0.0030), c, INK)
    c = p.mix(p.m("LESS_THAN", corner, 0.0014), c, "#b9b5ac")
    side = strata(p, SCRAP_SOIL, (-3.9, -2.8, -1.7, -0.7), ("#7b8288", "#9aa0a3"))
    side = p.mix(p.step(p.z, -0.34, 0.003), side, INK)
    side = p.mix(p.step(p.z, -0.31, 0.003), side, p.mix(p.step(rust, 0.52), "#54565c", RUST[1]))
    c = p.mix(p.step(p.nz, 0.3), side, c)
    return p.done(rim_ink(p, c))


def mat_metal(name, tones, rust=0.58):
    p = Paint(name)
    c = p.tones(p.noise(1.3, 4), tones, (0.44, 0.57))
    n = p.noise(2.0, 5, offset=12)
    for level, colour in zip((rust, rust + 0.04), RUST):
        c = p.mix(p.step(n, level), c, colour)
    return p.done(p.mix(p.edges(0.02, 0.975), c, "#c9c4b8"))


def mat_hazard():
    p = Paint("hazard")
    band = p.m("FRACT", p.m("MULTIPLY", p.m("ADD", p.m("ADD", p.x, p.z), p.m("ADD", p.y, 20.0)), 2.6))
    c = p.mix(p.step(band, 0.5, 0.02), "#2b262c", "#e09a2c")
    return p.done(p.mix(p.step(p.noise(2.2, 5, offset=6), 0.6), c, RUST[0]))


def steel():
    return mat_metal("steel", ("#6b7078", "#7e848b", "#959a9e"))


def rusty():
    return mat_metal("rusty", ("#6a3d2a", "#87502f", "#a56636"), 0.62)


def neon(name="neon_cyan", tones=("#22b8d6", "#52e0f0", "#b5fbff")):
    return mat_plain(name, tones)


def gear(x, y, z, r, mat, turn=(0, 0, 0), teeth=9, thick=0.3):
    bm = bmesh.new()
    n = teeth * 4
    rows = []
    for zz in (-thick / 2, thick / 2):
        rows.append([bm.verts.new((r * s * math.cos(a), r * s * math.sin(a), zz * r)) for k in range(n) for a, s in [((k + 0.5) * math.tau / n, 1.0 if k % 4 < 2 else 0.78)]])
        rows.append([bm.verts.new((r * 0.34 * math.cos((k + 0.5) * math.tau / n), r * 0.34 * math.sin((k + 0.5) * math.tau / n), zz * r)) for k in range(n)])
    lo, lo_in, hi, hi_in = rows
    for k in range(n):
        q = (k + 1) % n
        for a, b in ((lo, hi), (hi, hi_in), (hi_in, lo_in), (lo_in, lo)):
            bm.faces.new((a[k], a[q], b[q], b[k]))
    spin = Matrix.Rotation(turn[2], 4, "Z") @ Matrix.Rotation(turn[1], 4, "Y") @ Matrix.Rotation(turn[0], 4, "X")
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, z)) @ spin, verts=bm.verts)
    return new_obj("gear", bm, mat)


def box(x, y, z, sx, sy, sz, mat, turn=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    spin = Matrix.Rotation(turn[2], 4, "Z") @ Matrix.Rotation(turn[1], 4, "Y") @ Matrix.Rotation(turn[0], 4, "X")
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(sx, sy, sz) * 0.09, segments=1, affect="EDGES")
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, z)) @ spin, verts=bm.verts)
    return new_obj("box", bm, mat)


def pipe(points, r, mat, sides=7):
    return tube([Vector(p) for p in points], [r] * len(points), mat, sides, 0, "pipe")


def drum(x, y, z, r, tall, mat, way=(0, 0, 1)):
    way = Vector(way).normalized()
    at = Vector((x, y, z))
    marks = (0, 0.3, 0.33, 0.37, 0.4, 0.63, 0.66, 0.7, 0.73, 1.0)
    wide = (1, 1, 1.08, 1.08, 1, 1, 1.08, 1.08, 1, 1)
    return tube([at + way * tall * t for t in marks], [r * w for w in wide], mat, 10, 0, "drum")


def pylon(x, y, z, height, half, mat, arm_mat, lamp, lean=(0.0, 0.0), broken=False):
    """A lattice tower on four legs, with crossarms and a lamp."""
    def at(sx, sy, t):
        s = half * (1 - 0.8 * t)
        return Vector((x + sx * s + lean[0] * t * t, y + sy * s + lean[1] * t * t, z - 0.08 + height * t))

    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    levels = [0.0, 0.28, 0.52, 0.72, 0.88]
    thick = 0.115
    out = []
    for k, c in enumerate(corners):
        ends = 1.0 if not broken else (0.92, 0.72, 0.8, 0.95)[k]
        out.append(tube([at(*c, 0.0), at(*c, 0.5 * ends), at(*c, ends)], [thick * 1.25, thick, thick * 0.8], mat, 5, 0, "leg"))
        d = corners[(k + 1) % 4]
        for i, (a, b) in enumerate(zip(levels, levels[1:])):
            out.append(tube([at(*c, a), at(*d, b)] if (i + k) % 2 else [at(*d, a), at(*c, b)], [thick * 0.62] * 2, mat, 4, 0, "brace"))
            if i % 2 == 0:
                out.append(tube([at(*c, b), at(*d, b)], [thick * 0.6] * 2, mat, 4, 0, "brace"))
    top = at(0, 0, 1.0)
    if not broken:
        for t, reach in ((0.74, 1.0), (0.9, 0.68)):
            c = at(0, 0, t)
            out.append(box(c.x, c.y, c.z, reach * 2.1, 0.2, 0.2, arm_mat))
            for s in (-1, 1):
                out.append(blob(c.x + s * reach * 0.9, c.y, c.z - 0.22, 0.14, 0.14, 0.2, lamp, sub=1))
        out.append(blob(top.x, top.y, top.z + 0.08, 0.24, 0.24, 0.26, lamp, sub=1))
    return out


def dish(x, y, z, height, r, mat, bowl, lamp, way):
    way = Vector(way).normalized()
    head = Vector((x, y, z + height))
    out = [tube([Vector((x, y, z - 0.08)), Vector((x, y, z + height * 0.5)), head], [0.16, 0.11, 0.09], mat, 7, 0, "mast")]
    out.append(tube([head + way * d * r for d in (-0.02, 0.1, 0.24, 0.42)], [r * 0.16, r * 0.55, r * 0.84, r], bowl, 14, 0, "bowl"))
    out.append(tube([head + way * r * 0.42, head + way * r * 1.05], [0.035, 0.03], mat, 4, 0, "feed"))
    out.append(blob(*(head + way * r * 1.08), 0.09, 0.09, 0.09, lamp, sub=1))
    return out


def scrap_grass(ink):
    rng = random.Random(61)
    body = hex_body("body", mat_plate(), 1, lambda x, y: 0.0)
    metal, rust, wire = steel(), rusty(), mat_plain("cable", ("#2b2a33", "#383741", "#4a4955"))
    props = [gear(-1.15, 0.95, 0.07, 0.34, rust, (0.12, 0.08, 0.3)), gear(1.35, -0.85, 0.06, 0.22, metal, (0, 0.15, 0), 7)]
    props.append(pipe(((0.7, 1.35, 0.05), (0.95, 1.05, 0.06), (1.4, 0.95, 0.05), (1.6, 0.6, 0.05)), 0.05, wire, 5))
    taken = [(-1.15, 0.95), (1.35, -0.85), (1.2, 1.0)]
    weeds = mat_blade("weeds", ("#4a4a34", "#727044", "#a8a05a"))
    props += [tuft(rng, x, y, 0.0, 6, rng.uniform(0.24, 0.38), weeds) for x, y in scatter(rng, 4, taken, 0.9, (0.3, 0.8))]
    return finish("scrap_grass", [body], props, ink)


def scrap_rock(ink):
    rng = random.Random(62)
    body = hex_body("body", mat_crevice("scrap_wall", ("#4a4247", "#6b4a3c", "#8a5b3b"), "#8f9498", "#1c181d", 2.6), 1, lambda x, y: 0.0, rim_z=-0.22, bevel=0.0001)
    plates = slabs(rng, mat_slab("scrap_plate", ("#565860", "#64666c", "#737477"), "#8c8c8a", (RUST[0], RUST[2]), "#a5a29a", "#2a262b"), 0.2)
    metal, rust = steel(), rusty()
    props = [box(-0.95, 1.0, 0.42, 0.95, 0.7, 0.62, mat_hazard(), (0, 0.08, 0.5)), box(-0.75, 1.1, 0.95, 0.6, 0.55, 0.42, metal, (0.1, -0.12, 1.1)),
             gear(-0.15, 1.2, 0.42, 0.5, rust, (1.2, 0, 0.5)), drum(1.2, -0.95, 0.1, 0.25, 0.7, rust), drum(1.0, -1.5, 0.3, 0.2, 0.6, metal, (1, 0.35, 0)),
             pipe(((-1.75, 0.2, 0.12), (-1.5, 0.35, 0.55), (-1.05, 0.45, 0.6), (-0.6, 0.3, 0.14)), 0.1, metal)]
    return finish("scrap_rock", [body] + plates, props, ink)


def scrap_sand(ink):
    rng = random.Random(63)
    body, h = rippled_body(mat_sand("rust_dust", ("#96583a", "#a86845", "#b87852"), "#d09a6c", "#77432f", "#43281f", "#6b4032", SCRAP_SOIL))
    metal, rust = steel(), rusty()
    props = [gear(1.15, 1.05, h(1.15, 1.05) + 0.12, 0.34, metal, (0.5, 0.2, 0)), box(-1.3, -0.75, h(-1.3, -0.75) + 0.08, 0.4, 0.28, 0.22, rust, (0.2, 0.15, 0.6)),
             pipe(((-1.35, 1.0, 0.1), (-1.1, 1.2, 0.3), (-0.75, 1.3, 0.05)), 0.07, metal), gear(0.35, -1.65, h(0.35, -1.65) + 0.04, 0.15, metal, (0.1, 0.2, 0), 7)]
    return finish("scrap_sand", [body], props, ink)


def scrap_water(ink):
    rocks = ((-0.95, 0.8, 0.34), (1.2, -0.75, 0.3))
    body = water_body(mat_water(rocks, "coolant", ("#4f8f1f", "#78b526", "#a4d63a"), "#e6ff86", "#fbffd4", ("#24401b", "#355c1d", "#4a7d20"), SCRAP_SOIL[:4], ("#7b8288", "#9aa0a3")))
    metal, rust = steel(), rusty()
    props = [drum(-0.95, 0.8, WATER_Z - 0.25, 0.3, 0.8, mat_hazard(), (0.25, 0.1, 1)), drum(1.0, -0.8, WATER_Z + 0.02, 0.22, 0.6, rust, (1, 0.15, 0.12)),
             pipe(((0.55, 1.5, WATER_Z - 0.1), (0.6, 1.35, WATER_Z + 0.4), (0.8, 1.0, WATER_Z + 0.5), (0.95, 0.7, WATER_Z - 0.1)), 0.12, metal, 8),
             gear(-0.75, -1.15, WATER_Z + 0.02, 0.36, rust, (0.5, 0.2, 0))]
    return finish("scrap_water", [body], props, ink, rough=0.35)


def scrap_trees(ink):
    rng = random.Random(65)
    body = hex_body("body", mat_plate(), 1, lambda x, y: 0.0)
    metal, rust, stripes = steel(), rusty(), mat_hazard()
    cyan, red = neon(), neon("neon_red", ("#e0304a", "#ff5a62", "#ffb0a8"))
    painted = mat_metal("painted", ("#c9701f", "#e58a2a", "#f5a841"), 0.62)
    big = pylon(-0.65, 0.75, 0, 6.2, 0.78, painted, stripes, cyan)
    big += dish(1.1, 0.35, 0, 3.7, 1.0, metal, mat_metal("bowl", ("#a9b4ba", "#c3ccd0", "#dde2e2"), 0.66), red, (0.55, -0.75, 0.55))
    big += pylon(-1.05, -1.1, 0, 2.9, 0.46, painted, rust, cyan, (0.35, -0.15), True)
    # A dead server tower
    big.append(box(0.6, -1.3, 0.85, 0.62, 0.5, 1.8, metal, (0.05, 0.07, 0.35)))
    props = [box(0.6 + 0.26 * math.sin(0.35) * k, -1.3 - 0.26 * math.cos(0.35) * k, zz, 0.42, 0.06, 0.07, lamp, (0.05, 0.07, 0.35)) for zz, lamp, k in ((0.55, cyan, 1.02), (0.85, cyan, 1.02), (1.15, red, 1.02), (1.45, cyan, 1.02))]
    wire = mat_plain("cable", ("#2b2a33", "#383741", "#4a4955"))
    props.append(pipe(((0.27, 0.75, 4.5), (0.6, 0.62, 3.6), (0.95, 0.45, 3.2), (1.12, 0.38, 3.45)), 0.035, wire, 4))
    props.append(gear(1.55, -0.75, 0.07, 0.28, rust, (0.1, 0.1, 0)))
    weeds = mat_blade("weeds", ("#4a4a34", "#727044", "#a8a05a"))
    props += [tuft(rng, x, y, 0.0, 6, 0.34, weeds) for x, y in scatter(rng, 5, [(-0.65, 0.75), (1.15, 0.35), (-1.05, -1.1), (0.6, -1.3), (1.55, -0.75)], 0.6)]
    return finish("scrap_trees", [body], props, ink, big=big)


KINDS = ("grass", "rock", "sand", "water", "trees")
BIOMES = {biome: {"%s_%s" % (biome, kind): globals()["%s_%s" % (biome, kind)] for kind in KINDS} for biome in ("desert", "jungle", "mushroom", "volcano", "frozen", "scrap")}


def build_biome(biome):
    build_all(tuple(BIOMES[biome]), os.path.abspath(__file__), biome + "_tiles.blend")
    render = bpy.context.scene.render
    render.resolution_x, render.resolution_y = 1800, 675
    render.filepath = os.path.join(OUT, "previews", biome + "_lineup.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if os.path.isabs(args[-1]):
        # One tile for build_all: its name, and where to put it.
        build_one(args[0], args[1], BIOMES[args[0].split("_")[0]])
    elif len(args) == 2:
        build_one("_".join(args), os.path.join(tempfile.gettempdir(), "_".join(args) + ".blend"), BIOMES[args[0]])
    else:
        build_biome(args[0])
