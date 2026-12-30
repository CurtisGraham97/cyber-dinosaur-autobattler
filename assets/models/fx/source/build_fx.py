"""Models every projectile, muzzle flash and explosion, with the same kit as build_gear.py.

    blender -b --factory-startup --python build_fx.py

Writes <name>.glb in the folder above. scripts/effects.gd moves the parts, going by their names.

Blender axes: X forward, Y left, Z up.
  shot_*    "body": 1 long, nose forward, centred.
  muzzle_*  "flash": reaches 1 forward from the muzzle.
  blast_*   1 in radius at its biggest. Each part is where it ends up, with its origin in its
            own middle:
              flash    a star that comes and goes first
              fire_N   puffs of flame, that go out
              smoke_N  puffs that swell after the flames, and drift up
              spark_N  slivers that fly straight out
              shard_N  lumps thrown up, that fall again
              arc_N    lightning, that flickers
              ring     a shock wave along the ground
              pool     a splat on the ground, z = 0
Explosions are painted in flat bands of colour, light at the top, and the game doesn't light
them, so they look drawn.
"""
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_FX = os.path.dirname(HERE)
GEAR = os.path.join(os.path.dirname(OUT_FX), "gear", "source", "build_gear.py")
# Everything in build_gear.py up to where it starts making its own models.
source = open(GEAR, encoding="utf-8").read().split("\nTECH = {")[0].replace("count < 5000", "count < 20000")
exec(compile(source, GEAR, "exec"))

FIRE = ["#fff6c4", "#ffd23c", "#ff9420", "#e84a16", "#a82410"]
SMOKE = ["#8d8794", "#6b6675", "#4c4858", "#35323f", "#262430"]
DUST = ["#f0dcae", "#d8bd86", "#b99b67", "#94784e", "#73593a"]
ACID = ["#f4ffb0", "#d2f23c", "#9fd61e", "#67a514", "#3f7110"]
PLASMA = ["#ffffff", "#f0d2ff", "#cc80ff", "#8f3fe0", "#5a1fa8"]
LASER = ["#ffffff", "#c8faff", "#4de6ff", "#1fa4e0", "#1466a8"]
SPARK = ["#ffffff", "#ffe9a0", "#ffb03c", "#ff5966", "#c02838"]
STEELS = ["#8b95ad", "#515a70", "#2f3444", "#1b1c25", "#1b1c25"]
EARTH = ["#c79a62", "#9a7040", "#6b4a2a", "#46301d", "#30210f"]
ONE = (1, 1, 1)
# Where the light comes from: above, on the camera's side.
LIGHT_FROM = Vector((-.30, -.50, .81)).normalized()


def cel(piece, bm, bands, ink=None, bias=0.0):
    """Add a mesh painted in bands by how much each face is turned to the light."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.verts.index_update()
    ink = piece.ink if ink is None else ink
    first = len(piece.verts)
    piece.verts += [v.co.copy() for v in bm.verts]
    shell = len(piece.verts)
    if ink:
        piece.verts += [v.co + v.normal * ink for v in bm.verts]
    for f in bm.faces:
        own = [v.index for v in f.verts]
        t = .5 - .5 * f.normal.dot(LIGHT_FROM) + bias
        piece.faces.append([first + i for i in own])
        piece.colours.append(linear(bands[max(0, min(len(bands) - 1, int(t * len(bands))))]))
        piece.mats.append(SOLID)
        if ink:
            piece.faces.append([shell + i for i in reversed(own)])
            piece.colours.append([1, 1, 1])
            piece.mats.append(OUTLINE)
    bm.free()


def sphere(r, detail=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=r)
    return bm


def way(rng, low=-1.0, high=1.0):
    """A random direction, between two heights."""
    z, k = rng.uniform(low, high), rng.uniform(0, math.tau)
    s = math.sqrt(max(1 - z * z, 0))
    return Vector((s * math.cos(k), s * math.sin(k), z))


def puff(name, r, bands, seed, detail=3, ink=.03, bias=0.0):
    """A cauliflower of smoke or flame."""
    rng = random.Random(seed)
    lumps = [way(rng) for _ in range(11)]
    p = Piece(name, ink)
    bm = sphere(1, detail)
    for v in bm.verts:
        d = v.co.normalized()
        near = max(d.dot(k) for k in lumps)
        v.co = d * r * (.62 + .44 * max(near, 0) ** 4)
    # Most of what the camera sees faces the light, so lean towards the darker bands
    cel(p, bm, bands, bias=bias + .16)
    return p


def star(name, r, inner, outer, seed, spikes=16, ink=.03):
    """A burst of spikes around a pale middle."""
    rng = random.Random(seed)
    p = Piece(name, ink)
    for i in range(spikes):
        # Spread evenly, then shaken
        z = 1 - 2 * (i + .5) / spikes
        k = i * 2.39996
        s = math.sqrt(1 - z * z)
        d = (Vector((s * math.cos(k), s * math.sin(k), z)) + way(rng) * .18).normalized()
        tall = r * (1.0 if i % 2 else .66) * rng.uniform(.88, 1.0)
        p.lathe(d * r * .05, d * tall, [(0, r * .16), (.25, r * .13), (1, 0)], outer, sides=5)
    cel(p, sphere(r * .40, 1), [inner] * 5)
    return p


def sliver(name, long, thick, inner, outer):
    """A spark, lying along x."""
    p = Piece(name, .016)
    p.lathe((-long / 2, 0, 0), (long / 2, 0, 0), [(0, 0), (.62, thick), (1, 0)], outer, sides=5)
    p.lathe((-long * .1, 0, 0), (long * .46, 0, 0), [(0, thick * 1.05), (.4, thick * 1.12), (1, 0)], inner, sides=5)
    return p


def chunk(name, r, bands, seed, ink=.022):
    rng = random.Random(seed)
    p = Piece(name, ink)
    bm = sphere(r, 1)
    for v in bm.verts:
        v.co *= rng.uniform(.65, 1.15)
    cel(p, bm, bands)
    return p


def ring(bands, thin=.035):
    p = Piece("ring", 0)
    bm = bmesh.new()
    n = 40
    hoops = [[bm.verts.new((math.cos(k) * r, math.sin(k) * r, z)) for k in (math.tau * i / n for i in range(n))]
             for r, z in ((1.0, 0), (.96, thin), (.89, 0))]
    for a, b in zip(hoops, hoops[1:]):
        for i in range(n):
            bm.faces.new([a[i - 1], a[i], b[i], b[i - 1]])
    cel(p, bm, [bands[1], bands[2], bands[2], bands[2], bands[3]], ink=0)
    return p


def pool(r, bands, seed):
    """A flat splat with fingers and stray drops."""
    rng = random.Random(seed)
    p = Piece("pool", 0)
    fingers = [(rng.uniform(0, math.tau), rng.uniform(.35, .62), rng.uniform(5, 11)) for _ in range(9)]

    def blob(x, y, edge, colour, z, n=54):
        bm = bmesh.new()
        middle = bm.verts.new((x, y, z))
        rim = [bm.verts.new((x + math.cos(k) * edge(k), y + math.sin(k) * edge(k), z)) for k in (math.tau * i / n for i in range(n))]
        for i in range(n):
            bm.faces.new([middle, rim[i - 1], rim[i]])
        # Facing up, which an open shape doesn't know by itself
        bm.normal_update()
        flip = [f for f in bm.faces if f.normal.z < 0]
        bmesh.ops.reverse_faces(bm, faces=flip)
        first = len(p.verts)
        bm.verts.index_update()
        p.verts += [v.co.copy() for v in bm.verts]
        for f in bm.faces:
            p.faces.append([first + v.index for v in f.verts])
            p.colours.append(linear(colour))
            p.mats.append(SOLID)
        bm.free()

    def edge(k):
        return r * (.48 + max(h * math.exp(-w * (1 - math.cos(k - a))) for a, h, w in fingers) * .84)
    blob(0, 0, lambda k: edge(k) * 1.06 + .02, INK, .004)
    blob(0, 0, edge, bands[3], .012)
    blob(-.02 * r, .03 * r, lambda k: edge(k) * .78, bands[2], .020)
    blob(-.12 * r, .10 * r, lambda k: r * .20, bands[1], .028, 20)
    for i in range(7):
        k, far, wide = rng.uniform(0, math.tau), r * rng.uniform(.82, 1.0), r * rng.uniform(.03, .07)
        blob(math.cos(k) * far, math.sin(k) * far, lambda _k: wide + .015, INK, .004, 12)
        blob(math.cos(k) * far, math.sin(k) * far, lambda _k: wide, bands[2], .012, 12)
    return p


def bolt(name, bands, seed):
    """Lightning from the middle outwards, along x."""
    rng = random.Random(seed)
    p = Piece(name, .022)
    xs = (-.42, -.24, -.08, .10, .27, .44)
    points = [Vector((x, rng.uniform(-.12, .12), rng.uniform(-.12, .12))) if 0 < i < 5 else Vector((x, 0, 0)) for i, x in enumerate(xs)]
    for i, (a, b) in enumerate(zip(points, points[1:])):
        w = .050 - .008 * i
        p.rod(a, b, w, bands[1 if i < 3 else 2], sides=5, tip=.004 if i == 4 else w - .008)
    return p


def aim(piece, d):
    """Turn a piece lying along x to point along d."""
    turned = Vector((1, 0, 0)).rotation_difference(d).to_matrix()
    piece.verts = [turned @ v for v in piece.verts]
    return piece


# ------------------------------------------------------------------ shots
def shot_laser():
    p = Piece("body", .022)
    p.lathe((-.5, 0, 0), (.5, 0, 0), [(0, 0), (.30, .050), (.72, .078), (.90, .062), (1, 0)], mat=LIT, sides=8)
    p.lathe((-.12, 0, 0), (.44, 0, 0), [(0, .068), (.5, .084), (.8, .076), (1, .040)], mat=CORE, sides=8)
    return p, "#4de6ff"


def shot_rockets():
    p = Piece("body", .020)
    back, front = Vector((-.34, 0, 0)), Vector((.5, 0, 0))
    p.lathe(back, front, [(0, .085), (.06, .115), (.66, .115)], WHITE, sides=10)
    p.lathe(back, front, [(.64, .122), (.72, .122), (.86, .086), (1, 0)], RED, sides=10)
    p.lathe(back, front, [(.40, .124), (.50, .124)], ORANGE, sides=10)
    p.lathe(back, front, [(-.05, .080), (.04, .100)], BLACK, sides=10)
    for k in range(4):
        p.slab([(-.36, .08), (-.08, .08), (-.22, .25), (-.38, .27)], .030, RED if k % 2 else DARK, turn=turn("X", 45 + 90 * k), bevel=.006)
    # The flame
    p.lathe((-.36, 0, 0), (-.86, 0, 0), [(0, .070), (.25, .110), (1, 0)], mat=LIT, sides=7)
    p.lathe((-.355, 0, 0), (-.62, 0, 0), [(0, .060), (.3, .113), (.5, .09), (1, 0)], mat=CORE, sides=7)
    return p, "#ff9933"


def shot_shredder():
    p = Piece("body", .026)
    p.lathe((-.5, 0, 0), (.20, 0, 0), [(0, 0), (.7, .060), (1, .075)], mat=LIT, sides=6)
    p.lathe((.14, 0, 0), (.5, 0, 0), [(0, .092), (.45, .092), (1, 0)], GOLD, sides=6)
    return p, "#ff5966"


def shot_plasma():
    p = Piece("body", .026)
    p.ball((0, 0, 0), .27, "#ffffff", CORE, 10)
    for axis, big in (((1, .35, .2), .36), ((-.3, 1, .5), .41), ((.2, -.5, 1), .46)):
        p.ring((0, 0, 0), axis, big, .032, mat=LIT, sides=18)
    for k in range(5):
        p.ball(way(random.Random(k + 40)) * .42, .055, "#ffffff", LIT, 6)
    return p, "#cc80ff"


def shot_acid():
    p = Piece("body", .026)
    bm = sphere(1, 2)
    for v in bm.verts:
        # A drop: round in front, drawn out behind
        wide = .23 * (1 - max(-v.co.x, 0) * .78)
        v.co = Vector((v.co.x * (.24 if v.co.x > 0 else .60) + .14, v.co.y * wide, v.co.z * wide))
    cel(p, bm, ACID)
    p.ball((.20, -.10, .13), .045, "#ffffff", CORE, 6)
    for at, r in (((-.34, .15, -.05), .062), ((-.22, -.16, .08), .048), ((-.46, -.06, .12), .038)):
        bm = sphere(r, 1)
        bmesh.ops.translate(bm, verts=bm.verts, vec=at)
        cel(p, bm, ACID)
    return p, "#b8f030"


def shot_bomb():
    p = Piece("body", .020)
    back, front = Vector((-.5, 0, 0)), Vector((.5, 0, 0))
    r = .20
    p.lathe(back, front, [(0, r * .35), (.22, r * .66), (.40, r * .97), (.54, r), (.72, r * .98)], DARK, sides=12)
    p.lathe(back, front, [(.72, r), (.86, r * .80), (.95, r * .42)], ORANGE, sides=12)
    p.lathe(back, front, [(.54, r * 1.03), (.60, r * 1.03)], GOLD, sides=12)
    p.rod(back.lerp(front, .94), front, r * .32, "#ffffff", LIT, 8)
    for k in range(4):
        p.slab([(-.52, 0), (-.20, 0), (-.40, .23), (-.52, .23)], .030, RED, turn=turn("X", 45 + 90 * k))
    p.ring((-.465, 0, 0), (1, 0, 0), .205, .024, STEEL, sides=14)
    return p, "#ff3b2e"


# ------------------------------------------------------------------ muzzle flashes
def muzzle(bands, seed, spikes, wide):
    rng = random.Random(seed)
    p = Piece("flash", .024)
    for i in range(spikes):
        k = math.tau * i / spikes + rng.uniform(-.15, .15)
        lean = wide * (1 if i % 2 else .55)
        d = Vector((1, math.cos(k) * lean, math.sin(k) * lean)).normalized()
        p.lathe((0, 0, 0), d * (.62 if i % 2 else .8), [(0, .05), (.35, .10), (1, 0)], bands[2], sides=5)
    p.lathe((-.04, 0, 0), (1, 0, 0), [(0, .08), (.25, .17), (.5, .11), (1, 0)], bands[1], sides=7)
    p.lathe((0, 0, 0), (.62, 0, 0), [(0, .10), (.35, .185), (.6, .13), (1, 0)], bands[0], sides=7)
    return p


# ------------------------------------------------------------------ explosions
class Blast:
    """Parts and where they go."""

    def __init__(self, seed):
        self.rng, self.parts, self.places = random.Random(seed), [], {}

    def put(self, piece, at):
        self.parts.append(piece)
        self.places[piece.name] = (tuple(at), ONE)

    def sparks(self, count, low, inner, outers, sizes):
        for i in range(count):
            d = way(self.rng, low, .95)
            self.put(aim(sliver("spark_%d" % i, self.rng.uniform(*sizes), .040, inner, outers[i % len(outers)]), d), d * self.rng.uniform(.65, .95))


def explosion(seed, fire, smoke, shards, debris, tall=0.0):
    """Flames in the middle, smoke around and above them, and bits of everything."""
    b = Blast(seed)
    rng = b.rng
    b.put(star("flash", .95, FIRE[0], FIRE[1], seed), (0, 0, .30))
    b.put(puff("fire_0", .50, FIRE, seed + 1, bias=-.06), (0, 0, .34))
    for i in range(1, fire):
        k = math.tau * i / (fire - 1) + rng.uniform(-.3, .3)
        b.put(puff("fire_%d" % i, rng.uniform(.24, .36), FIRE, seed + 10 + i, bias=rng.uniform(-.08, .08)), (math.cos(k) * .46, math.sin(k) * .46, rng.uniform(.16, .52)))
    for i in range(smoke):
        k = math.tau * (i + .5) / smoke + rng.uniform(-.25, .25)
        far = rng.uniform(.38, .66)
        b.put(puff("smoke_%d" % i, rng.uniform(.24, .36), SMOKE, seed + 30 + i), (math.cos(k) * far, math.sin(k) * far, rng.uniform(.30, .75)))
    if tall:
        # A column of flame under a cap of smoke
        for i in range(3):
            b.put(puff("fire_%d" % (fire + i), .30 - .03 * i, FIRE, seed + 50 + i), (rng.uniform(-.06, .06), rng.uniform(-.06, .06), .62 + tall * .28 * i))
        for i in range(6):
            k = math.tau * i / 5
            far = 0 if i == 5 else .36
            b.put(puff("smoke_%d" % (smoke + i), .38 if i == 5 else .30, SMOKE, seed + 60 + i), (math.cos(k) * far, math.sin(k) * far, .66 + tall * (.80 if i < 5 else 1.0)))
    for i in range(shards):
        b.put(chunk("shard_%d" % i, rng.uniform(.05, .10), debris if i % 3 else FIRE[1:], seed + 80 + i), way(rng, .15, .85) * rng.uniform(.80, 1.05))
    b.put(ring(FIRE), (0, 0, .05))
    return b


def blast_laser():
    b = Blast(3)
    b.put(star("flash", .62, LASER[0], LASER[2], 3, spikes=14), (0, 0, 0))
    b.sparks(12, -.5, LASER[0], [LASER[2]], (.34, .60))
    b.put(ring(LASER), (0, 0, 0))
    return b


def blast_shredder():
    b = Blast(8)
    b.put(star("flash", .52, SPARK[1], SPARK[2], 8, spikes=12), (0, 0, 0))
    b.sparks(9, -.3, SPARK[1], [SPARK[3], SPARK[2], SPARK[2]], (.30, .55))
    for i in range(3):
        k = math.tau * i / 3
        b.put(puff("smoke_%d" % i, .24, SMOKE, 90 + i), (math.cos(k) * .26, math.sin(k) * .26, .18))
    return b


def blast_plasma():
    b = Blast(5)
    b.put(star("flash", .80, PLASMA[0], PLASMA[2], 5, spikes=14), (0, 0, .1))
    for i in range(7):
        b.put(puff("fire_%d" % i, .46 if i == 0 else b.rng.uniform(.22, .32), PLASMA, 100 + i, bias=-.04), (0, 0, .15) if i == 0 else way(b.rng, -.1, .8) * .42)
    for i in range(7):
        d = way(b.rng, -.2, .9)
        b.put(aim(bolt("arc_%d" % i, PLASMA, 110 + i), d), d * .62)
    for i in range(8):
        b.put(chunk("shard_%d" % i, b.rng.uniform(.045, .08), PLASMA[1:], 120 + i), way(b.rng, .1, .9) * .95)
    b.put(ring(PLASMA), (0, 0, .02))
    return b


def blast_acid():
    b = Blast(6)
    for i in range(6):
        b.put(puff("fire_%d" % i, .34 if i == 0 else b.rng.uniform(.16, .24), ACID, 130 + i), (0, 0, .1) if i == 0 else way(b.rng, 0, .7) * .34)
    for i in range(14):
        d = way(b.rng, .1, .95)
        p = Piece("shard_%d" % i, .020)
        bm = sphere(b.rng.uniform(.045, .10), 1)
        for v in bm.verts:
            # Drawn out behind, as it flies
            v.co += d * max(-v.co.dot(d), 0) * -1.6
        cel(p, bm, ACID)
        b.put(p, d * b.rng.uniform(.70, 1.0))
    b.put(pool(.85, ACID, 7), (0, 0, 0))
    return b


def blast_dust():
    b = Blast(9)
    for i in range(6):
        k = math.tau * i / 5
        far = 0 if i == 5 else .48
        b.put(puff("smoke_%d" % i, .34 if i == 5 else b.rng.uniform(.22, .30), DUST, 140 + i), (math.cos(k) * far, math.sin(k) * far, .34 if i == 5 else .18))
    for i in range(7):
        b.put(chunk("shard_%d" % i, b.rng.uniform(.04, .08), DUST, 150 + i), way(b.rng, .3, .95) * .9)
    return b


def save(name, pieces, glow="#ffffff", places=None):
    export(os.path.join(OUT_FX, name + ".glb"), pieces, glow, places)


for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
for make in (shot_laser, shot_rockets, shot_shredder, shot_plasma, shot_acid, shot_bomb):
    piece, light = make()
    save(make.__name__, [piece], light)
save("muzzle_laser", [muzzle(LASER, 1, 6, .55)])
save("muzzle_rockets", [muzzle(FIRE, 2, 8, .95)])
save("muzzle_shredder", [muzzle([SPARK[0], SPARK[2], SPARK[3]], 3, 8, .70)])
save("muzzle_plasma", [muzzle(PLASMA, 4, 7, .85)])
for name, blast in {
    "laser": blast_laser(), "shredder": blast_shredder(), "plasma": blast_plasma(), "acid": blast_acid(), "dust": blast_dust(),
    "rockets": explosion(21, 6, 5, 9, STEELS),
    "bomb": explosion(31, 7, 7, 12, EARTH),
    "kamikaze": explosion(41, 7, 7, 14, EARTH, tall=.75),
}.items():
    save("blast_" + name, blast.parts, places=blast.places)
# What a rocket leaves behind it.
save("trail", [puff("body", .5, ["#c9c4cf", "#a29dac", "#7d7888", "#5d5969", "#474453"], 160, ink=.05)])
