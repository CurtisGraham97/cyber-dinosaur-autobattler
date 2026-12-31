"""Paints the warpaint maps: where a dino's team colour goes. args: maps folder (from bake.py), out folder, ids

A map holds, for the skin it belongs to: red, how much of the team colour there is; green, how
light it is there (half is the plain colour); blue, how much it shines. The game mixes the
colour in (scripts/team_paint.gd), so one map does for every team.
Distances are in each model's own metres: x forward, z up."""
import bpy, sys, os, math, numpy as np
MAPS, OUT, IDS = sys.argv[-3:]
R = 2048
sm = lambda a, lo, hi: np.clip((a-lo)/(hi-lo), 0, 1)
LAT = np.random.default_rng(5).random((32, 32, 32)).astype(np.float32)

def roll(a, k, f):
    for ax in (0, 1):
        q = a
        for s in range(1, k+1): q = f(q, f(np.roll(a, s, ax), np.roll(a, -s, ax)))
        a = q
    return a

class Skin:
    def __init__(k, d, slot):
        z = np.load(f"{MAPS}/{d}_{slot}.npz"); k.d, k.slot, k.mech = d, slot, slot == "mech"
        k.ok = ~np.isnan(z["P"][..., 0]); P = z["P"][k.ok]; k.X, k.Y, k.Z = P.T; k.C = z["C"]; k.O = k.C[k.ok]; k.BAD = z["BAD"][k.ok]; k.N = z["N"][k.ok]
        names = [str(n).lower().replace(".", "_") for n in z["bones"]]; k.bone = z["B"][k.ok]
        def has(*w): return np.isin(k.bone, [i for i, n in enumerate(names) if any(n.startswith(q) for q in w)])
        k.legs = has("thigh", "shin", "foot", "toe", "sickle"); k.arms = has("arm", "forearm", "hand", "upper_arm", "finger"); k.hands = has("hand", "finger")
        k.head = has("head", "jaw", "eye"); k.tail = has("tail"); k.neck = has("neck"); k.wing = has("wing"); k.body = ~(k.legs | k.arms | k.wing)
        k.lum = k.O.mean(1); k.s = np.full(len(k.X), -99.0)
        L = k.C.mean(2); c = roll(roll(L, 4, np.maximum), 4, np.minimum); k.lines = np.clip(L/np.maximum(c, .02), 0, 1)[k.ok]
    def scale(k, U):
        k.U = U; q = (k.X/U, k.Y/U, k.Z/U)
        def noise(f, off):
            p = [a*f+off+50 for a in q]; i = [np.floor(a).astype(int) for a in p]; t = [a-b for a, b in zip(p, i)]; t = [a*a*(3-2*a) for a in t]; r = 0
            for a in (0, 1):
                for b in (0, 1):
                    for c in (0, 1): r = r+LAT[(i[0]+a) % 32, (i[1]+b) % 32, (i[2]+c) % 32]*(t[0] if a else 1-t[0])*(t[1] if b else 1-t[1])*(t[2] if c else 1-t[2])
            return r
        k.n2, k.n3 = noise(6, 7), noise(17, 3)
    def add(k, q, where=True): k.s = np.where(where, np.maximum(k.s, q), k.s)
    def rough(k, a=.5): return 1-a*(k.n2-.5)-a*.8*(k.n3-.5)
    def stroke(k, a, b, w0, w1, where, u=None, v=None, r=.55):
        """A tapering slash from a to b, seen from the side unless told otherwise."""
        u = k.X if u is None else u; v = k.Z if v is None else v; ab = np.subtract(b, a)
        t = np.clip(((u-a[0])*ab[0]+(v-a[1])*ab[1])/(ab@ab), 0, 1); w = (w0+(w1-w0)*t)*(1-r*(k.n2-.5)*1.6-r*(k.n3-.5)*.9)
        k.add(w-np.hypot(u-a[0]-ab[0]*t, v-a[1]-ab[1]*t), where)
    def slashes(k, a, b, step, w, where, n=3, sink=0.0):
        for i in range(n): k.stroke((a[0]+step*i, a[1]+sink*i), (b[0]+step*i, b[1]+sink*i), w, w*.16, where)
    def bands(k, xs, w0, w1, where, lean=.2, mid=None):
        for i, x in enumerate(xs):
            w = w0+(w1-w0)*i/max(1, len(xs)-1); k.add(w*k.rough()-np.abs(k.X-x+lean*(0 if mid is None else (mid-k.Z))), where)
    def rings(k, line, at, w, where):
        """Bands square to a line of (x, z) points, at distances along it."""
        best = np.full(len(k.X), 1e9); along = np.zeros(len(k.X)); run = 0
        for i, (a, b) in enumerate(zip(line, line[1:])):
            ab = np.subtract(b, a); L = math.hypot(*ab); t = ((k.X-a[0])*ab[0]+(k.Z-a[1])*ab[1])/L**2; tc = np.clip(t, 0, 1)
            d = np.hypot(k.X-a[0]-ab[0]*tc, k.Z-a[1]-ab[1]*tc); m = d < best; best = np.where(m, d, best); along = np.where(m, run+tc*L, along); run += L
        for q in at: k.add(w*k.rough()-np.abs(along-q), where)
    def feet(k, z, band, w, where): k.add(z+.30*z*(k.n2-.5)-k.Z, where); k.add(w*k.rough(.4)-np.abs(k.Z-band), where)
    def above(k, line): x, z = zip(*line); return k.Z-np.interp(k.X, x, z)
    def mask(k, m, tight=True):
        """A mark that follows the picture rather than a shape."""
        g = np.zeros((R, R), np.float32); g[k.ok] = m; g = roll(roll(g, 2, np.maximum), 2, np.minimum)
        if tight: g = roll(roll(g, 2, np.minimum), 2, np.maximum)
        k.add(np.where(g[k.ok] > .5, .05*k.U, -99.0))

def trex(k):
    X, Z, b = k.X, k.Z, k.body; leg = (np.abs(k.Y) > .28) & (Z < 2.25) & (X > -1.3) & (X < 1); arm = (np.abs(k.Y) > .52) & (X > 1.95) & (Z < 2.6) & (X < 3); b = ~leg & ~arm
    k.slashes((2.12, 3.45), (1.32, 2.36), -.42, .125, b, sink=.06); k.bands((-1.75, -2.55, -3.3, -4.0, -4.65), .17, .10, b & (X < -1.2), .25, 3.1); k.add((-5.25-X)+.12*(k.n2-.5), X < -4.9)
    k.add(.17*k.rough()-np.abs(X-4.12+.32*(Z-3.36)), b & (X > 3.6)); k.stroke((3.72, 2.95), (3.2, 2.62), .085, .02, b, r=.4); k.stroke((3.45, 3.12), (2.85, 2.74), .085, .02, b, r=.4)
    k.add((X-4.86)+.05*(k.n2-.5), X > 4.6); k.feet(.62, .86, .075, leg)
    k.stroke((.62, 2.42), (-.15, 1.98), .11, .03, np.abs(k.Y) > .5); k.stroke((.66, 2.08), (.02, 1.70), .10, .03, np.abs(k.Y) > .45); k.add(2.02+.1*(k.n2-.5)-Z, arm)

def spino(k):
    X, Z = k.X, k.Z; fin = k.above([(-8.4, 1.75), (-7.6, 1.95), (-6, 2.03), (-4, 2.22), (-3, 2.5), (-2, 2.92), (-1, 3.4), (0, 3.62), (2.6, 3.66), (6, 3.7)]); fin = np.where((X < 2.7) & (np.abs(k.Y) < .3), fin, -1)
    if k.mech: k.add(np.minimum(fin-.10, .085*k.rough(.3)-np.abs((X+.05) % .31-.155)), fin > 0)
    else: k.mask((k.O[:, 0] > .74) & (k.O[:, 0]-k.O[:, 2] > .30) & (X < 2.8) & ((fin > -.05) | (X < -7.3)))
    k.slashes((1.95, 3.25), (1.15, 2.2), -.46, .115, k.body & (fin < 0)); k.bands((-2.3, -3.2, -4.1, -5.0, -5.9, -6.7), .15, .10, k.body & (fin < .02), .25, 2)
    k.add((-7.35-X)+.12*(k.n2-.5), X < -7); k.add(.16*k.rough()-np.abs(X-4.42+.3*(Z-3.47)), k.head | k.neck); k.add((X-5.55)+.06*(k.n2-.5), k.head)
    k.feet(.55, .82, .075, k.legs); k.stroke((.55, 2.3), (-.2, 1.9), .11, .03, k.legs | k.body & (np.abs(k.Y) > .45)); k.stroke((.6, 1.98), (-.05, 1.62), .10, .03, k.legs); k.add(1.55+.1*(k.n2-.5)-Z, k.arms)

def brachio(k):
    X, Z = k.X, k.Z; b = k.body
    k.slashes((4.7, 7.75), (3.3, 5.1), -.95, .24, b | k.arms & (Z > 5)); k.rings([(4.9, 6.3), (5.93, 6.73), (6.86, 7.33), (7.86, 8.14), (8.89, 9.28), (9.82, 10.6), (10.77, 11.63), (11.55, 12.0), (12.2, 12.1)], (2.3, 3.5, 4.7, 5.9, 7.1, 8.2), .20, k.neck | (b & (X > 5.6) & ~k.head))
    k.bands((-2.6, -3.7, -4.7, -5.6, -6.4), .27, .16, b & (X < -2), .25, 5); k.add((-7.1-X)+.2*(k.n2-.5), k.tail); k.add(.17*k.rough()-np.abs(X-12.5+.3*(Z-12.4)), k.head); k.add((X-12.98)+.06*(k.n2-.5), k.head)
    low = (k.legs | k.arms); k.feet(1.0, 1.42, .13, low); k.slashes((1.0, 5.6), (-.35, 4.7), 0, .20, k.legs | b & (X < 2) & (np.abs(k.Y) > .7), 2, -.75)

def trike(k):
    X, Z = k.X, k.Z; frill = k.head & (X < 3.95) & (Z > 1.75) | k.neck & (X > 2.75) & (Z > 2.3)
    a = np.degrees(np.arctan2(Z-1.85, np.abs(k.Y)+.02)); r = np.hypot(Z-1.85, k.Y); rays = np.minimum(np.minimum(r-.40, .02+.085*k.rough(.3)-np.abs((a % 22)-11)/57*r), .06)
    if k.mech: k.add(rays, frill)
    else:
        k.add(rays, frill & (k.N[:, 0] < -.05) & (Z > 2.1) & (X < 3.7) & k.head)       # the back of the frill is plain, so it gets rays
        k.mask((k.lum > .56) & (X < 3.95) & (Z > 1.72) & k.head)
    k.add((X-5.25)+.08*(k.n2-.5), k.head & (Z > 1.7)); k.add(.085*k.rough(.3)-np.abs(X-4.95), k.head & (Z > 1.8)); k.add((X-4.62)+.4*(Z-1.42), k.head & (Z > 1.32) & (Z < 1.8) & (X > 4.55))
    k.slashes((1.75, 3.0), (.95, 1.75), -.5, .125, k.body & ~k.head | k.legs & (Z > 2)); k.bands((-1.15, -1.65, -2.12, -2.55), .13, .085, k.tail, .25, 1.7); k.add((-2.88-X)+.08*(k.n2-.5), k.tail)
    k.feet(.42, .62, .06, k.legs | k.arms); k.stroke((-.15, 2.35), (-.62, 1.75), .09, .02, k.legs | k.body)

def stego(k):
    X, Z = k.X, k.Z; pl = k.above([(-5.2, 1.9), (-4.4, 1.9), (-3.9, 1.93), (-3, 2.03), (-2, 2.25), (-1.2, 2.5), (-.5, 2.74), (0, 2.8), (.6, 2.72), (1, 2.54), (1.5, 2.2), (2, 1.86), (2.5, 1.6), (3.2, 1.36), (4.1, 2)])
    if k.mech: k.add(pl-.05, k.body & (X > -4.2))
    else: warm = (k.O[:, 0]-k.O[:, 1] > .13) & (k.O[:, 0] > .30) & (X > -4.1) & (Z > 1.3) & (X < 3.25) | (pl > .06) & (X > -4.0) & (X < 3.25); k.mask(warm, False)
    side = pl < .03
    k.slashes((1.15, 2.15), (.5, 1.25), -.36, .095, side & (k.body | k.arms & (Z > 1.2) | k.legs & (Z > 1.2))); k.bands((-2.35, -2.85, -3.3, -3.7), .10, .075, k.body & side, .25, 1.75); k.add((-4.05-X)+.05*(k.n2-.5), k.tail)
    k.feet(.36, .54, .05, k.legs | k.arms); k.add(.075*k.rough()-np.abs(X-3.6+.3*(Z-1.22)), k.head); k.bands((2.55, 2.95), .07, .06, k.neck | k.body & (X > 2.2), .2, 1.3)

def ankylo(k):
    X, Z = k.X, k.Z
    if k.mech: k.mask(((X+3) % .56 < .27) & (k.lum > .50) & (Z > np.interp(X, [-2.6, -1, 0, 2.2, 3], [.93, 1.12, 1.38, 1.3, 1.12])) & k.body & (X < 2.75))
    else: k.mask((k.lum > .52) & (k.O[:, 0]-k.O[:, 2] < .26) & (Z > np.interp(X, [-2.6, -1, 0, 2.2, 3], [.86, 1.05, 1.22, 1.08, 1.05])) & (X < 2.95), False)
    k.add((-2.70-X)+.05*(k.n2-.5), k.tail); k.bands((-1.35, -1.72, -2.07, -2.38), .075, .055, k.tail, .2, .95)
    k.add(.085*k.rough()-np.abs(X-3.10+.3*(Z-1.1)), k.head); k.feet(.24, .38, .038, k.legs | k.arms); k.slashes((1.15, 1.32), (.75, .84), -.3, .06, k.body, 3)

def raptor(k):
    X, Z = k.X, k.Z
    k.slashes((.52, 1.86), (.12, 1.22), -.2, .06, k.body | k.legs & (Z > 1.1)); k.bands((-.95, -1.3, -1.62, -1.92, -2.2), .075, .05, k.tail, .3, 1.3); k.add((-2.55-X)+.06*(k.n2-.5), k.tail)
    k.add(.07*k.rough()-np.abs(X-1.42+.35*(Z-2.35)), k.head); k.add((X-1.84)+.03*(k.n2-.5), k.head); k.rings([(.75, 1.62), (.91, 1.85), (1.01, 2.03), (1.12, 2.2)], (.22, .42), .045, k.neck)
    k.feet(.24, .37, .035, k.legs); k.stroke((.32, 1.22), (-.02, .98), .05, .014, k.legs); k.stroke((.32, 1.06), (0, .84), .045, .014, k.legs); k.add(np.where(k.hands, .05, -99.0))

def dilo(k):
    X, Z = k.X, k.Z; k.add(k.above([(1.7, 2.235), (1.95, 2.235), (2.4, 2.2)])-.02, k.head & (X > 1.78))
    k.slashes((.92, 1.60), (.46, 1.10), -.23, .058, k.body); k.bands((-.75, -1.15, -1.52, -1.87, -2.2, -2.5), .075, .045, k.tail, .3, 1.5); k.add((-2.8-X)+.06*(k.n2-.5), k.tail)
    k.add(.05*k.rough()-np.abs(X-2.0+.3*(Z-2.14)), k.head); k.add((X-2.27)+.03*(k.n2-.5), k.head); k.rings([(1.15, 1.47), (1.42, 1.62), (1.62, 1.86), (1.82, 2.09)], (.28, .50, .72), .042, k.neck)
    k.feet(.24, .38, .035, k.legs); k.stroke((.32, 1.22), (-.04, 1.0), .05, .014, k.legs | k.body & (np.abs(k.Y) > .14)); k.stroke((.33, 1.05), (.02, .85), .045, .014, k.legs); k.add(np.where(k.hands, .05, -99.0))

def pachy(k):
    X, Z = k.X, k.Z; k.add(k.above([(1.2, 1.93), (1.85, 1.95), (2.2, 2.0)])-.01, k.head)
    k.slashes((.62, 1.56), (.24, 1.0), -.2, .052, k.body); k.bands((-.6, -.92, -1.2, -1.46), .065, .045, k.tail, .3, 1.33); k.add((-1.7-X)+.05*(k.n2-.5), k.tail)
    k.rings([(.93, 1.3), (1.15, 1.46), (1.32, 1.77)], (.12, .30), .042, k.neck | k.body & (X > .85) & ~k.head); k.add((X-2.03)+.02*(k.n2-.5), k.head)
    k.feet(.24, .36, .032, k.legs); k.stroke((.33, 1.06), (.0, .86), .045, .012, k.legs | k.body & (np.abs(k.Y) > .18)); k.stroke((.33, .90), (.06, .73), .04, .012, k.legs); k.add(np.where(k.hands, .05, -99.0))

def compy(k):
    X, Z = k.X, k.Z
    k.slashes((.125, .293), (.066, .222), -.031, .0085, k.body); k.bands((-.12, -.18, -.235, -.285, -.33, -.37), .011, .0075, k.tail, .3, .27); k.add((-.415-X)+.01*(k.n2-.5), k.tail)
    k.add(.0095*k.rough()-np.abs(X-.299+.3*(Z-.4)), k.head); k.add((X-.347)+.004*(k.n2-.5), k.head); k.rings([(.16, .27), (.21, .30), (.24, .34), (.27, .39)], (.055, .09), .007, k.neck)
    k.feet(.042, .066, .006, k.legs); k.stroke((.055, .215), (-.004, .182), .0085, .002, k.legs | k.body & (np.abs(k.Y) > .02)); k.stroke((.056, .188), (.004, .156), .0075, .002, k.legs); k.add(np.where(k.hands, .005, -99.0))

def ptera(k):
    X, Y, Z = k.X, np.abs(k.Y), k.Z; w = (Y > .3) & (Z > 1)
    k.add(k.above([(.3, 1.80), (.7, 1.70), (1.05, 1.575), (1.36, 1.49), (2.1, 1.4)])-.012, k.head & (X < 1.36))
    k.add((Y-2.42)+.08*(k.n2-.5), w); 
    for y, a in ((2.18, .062), (1.93, .055)): k.add(a*k.rough()-np.abs(Y-y+.25*(X-.2)), w)
    for i in range(3): k.stroke((.60-.02*i, 1.52-.27*i), (-.16, 1.22-.27*i), .058, .012, w, u=X, v=Y)
    k.slashes((.52, 1.13), (.28, .98), -.13, .03, k.body & (Y < .3)); k.add((X-1.80)+.02*(k.n2-.5), k.head); k.add(.032*k.rough()-np.abs(X-1.2+.3*(Z-1.5)), k.head & (Z < 1.56))
    k.feet(.30, .40, .024, k.legs); k.rings([(.54, 1.04), (.82, 1.18), (1.06, 1.45)], (.30, .44), .026, k.neck)

SIZES = {"trex": 1, "spino": 1.1, "brachio": 1.85, "trike": .92, "stego": .8, "ankylo": .58, "raptor": .46, "dilo": .46, "pachy": .40, "compy": .082, "ptera": .46}

def finish(k):
    """From distances to a map, half the size of the skin so its edges come out smooth."""
    U, s = k.U, k.s; team = sm(s, 0, .012*U); team *= np.where((k.n3 > .80) & (s < .06*U) & (s < .049*U), 0, 1)
    glow = np.zeros(len(s))
    if k.mech:      # its own drawing shades the paint, and every lamp takes the colour
        hi, lo = k.O.max(1), k.O.min(1); lamp = ((hi-lo)/np.maximum(hi, .02) > .72) & (hi > .8)
        team = np.where(k.BAD, 0, team)*sm(k.lum, .13, .20); shade = np.clip(.16+1.25*k.lum, .14, 1.5); team = np.maximum(team, lamp); shade = np.where(lamp, 1.25, shade); glow = lamp.astype(float)
    else:           # a thin dark edge holds pale paint off a pale hide
        shade = np.where(k.n2 > .64, .80, .98)*np.where(s < .028*U, .62, 1)*(1-(1-k.lines)*.85)
        edge = sm(s, -.026*U, -.014*U)*(1-team); shade = np.where(edge > team, 0, shade); team = np.maximum(team, .72*edge)
    save(k, team, shade, glow)

def save(k, team, shade, glow):
    a = np.zeros((R, R, 3), np.float32); w = k.ok.astype(np.float32); a[k.ok] = np.stack([team, team*np.clip(shade/2, 0, 1), glow], 1)
    half = lambda q: (q[0::2, 0::2]+q[1::2, 0::2]+q[0::2, 1::2]+q[1::2, 1::2])/4
    a = np.stack([half(a[..., i]) for i in range(3)], -1); w = half(w); a /= np.maximum(w, .01)[..., None]; full = w > 0
    a[..., 1] = np.where(a[..., 0] > .01, a[..., 1]/np.maximum(a[..., 0], .01), .5)     # lightness of the paint alone, so thin edges don't darken
    for _ in range(6):                                                                  # run past the seams, for smaller mipmaps
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
            q, f = np.roll(a, st, ax), np.roll(full, st, ax); m = ~full & f; a[m] = q[m]; full |= m
    n = R//2; o = np.ones((n, n, 4), np.float32); o[..., :3] = np.clip(a, 0, 1); im = bpy.data.images.new("o", n, n); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(o.ravel()); im.filepath_raw = f"{OUT}/{k.d}{'' if k.slot == 'hide' else '_'+k.slot}_paint.png"; im.file_format = "PNG"; im.save()
    print("PAINT", k.d, k.slot, "covered %.2f" % (team > .5).mean())

for d in IDS.split(","):
    for slot in ("hide", "mech"): k = Skin(d, slot); k.scale(SIZES[d]); globals()[d](k); finish(k)
    if d == "raptor":           # its quills, which all share one picture: the white tips and spots
        k = Skin(d, "feather"); white = sm(k.lum, .62, .74); save(k, white, np.full(len(white), 1.0), np.zeros(len(white)))
