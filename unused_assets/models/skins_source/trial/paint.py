"""Paints team skins for the T-Rex: for each style a neutral hide and a map of where the team
colour goes, then a finished picture for each team. args: colour.png pos.npz out_dir"""
import bpy, sys, os, math, numpy as np
src, pos, ref, out = sys.argv[-4:]; MECH = 'mech' in os.path.basename(src)
TEAMS = {"blue": (.2, .8, 1), "red": (1, .3, .3), "green": (.35, .9, .35), "yellow": (1, .85, .2), "purple": (.75, .45, 1), "white": (.92, .92, .96)}
im = bpy.data.images.load(src); R = im.size[0]
px = np.empty(R*R*4, np.float32); im.pixels.foreach_get(px); C = px.reshape(R, R, 4)[..., :3].copy()
d = np.load(pos); P, N = d["P"], d["N"]
ok = ~np.isnan(P[..., 0]); X, Y, Z = (P[..., i][ok] for i in range(3)); n = N[ok]; n = n/np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]
lum = C.mean(2)
def roll(a, k, f):
    r = a
    for ax in (0, 1):
        q = r
        for s in range(1, k+1): q = f(q, f(np.roll(r, s, ax), np.roll(r, -s, ax)))
        r = q
    return r
closed = roll(roll(lum, 4, np.maximum), 4, np.minimum)
INKL = np.clip(lum/np.maximum(closed, .02), 0, 1)[ok]          # the drawn scale lines, 1 where there are none
L = closed[ok]                                                 # the painted tone under them
rng = np.random.default_rng(5); LAT = rng.random((32, 32, 32)).astype(np.float32)
def noise(scale, off=0):
    q = [(a*scale+off+50) for a in (X, Y, Z)]; i = [np.floor(a).astype(int) for a in q]; t = [a-b for a, b in zip(q, i)]; t = [a*a*(3-2*a) for a in t]
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r = r + LAT[(i[0]+a) % 32, (i[1]+b) % 32, (i[2]+c) % 32]*(t[0] if a else 1-t[0])*(t[1] if b else 1-t[1])*(t[2] if c else 1-t[2])
    return r
n1, n2, n3 = noise(2.2), noise(6, 7), noise(17, 3)
fx, fz = X, Z
if MECH: r_ = np.load(ref)['P']; r_ = r_[~np.isnan(r_[..., 0])]; fx, fz = r_[:, 0], r_[:, 2]     # the body under the plates
# f: how far down the body, 0 along the back and 1 along the belly
bins = np.linspace(-6.9, 5.2, 122); top = np.array([fz[(fx >= a-.06) & (fx < a+.16)].max(initial=0) for a in bins]); top = np.convolve(np.pad(top, 2, "edge"), np.ones(5)/5, "valid")
H = np.interp(X, [-6.8, -5, -3.4, -1.5, 0, 1.5, 2.3, 2.9, 3.6, 4.2, 5.1], [.12, .36, .72, 1.1, 1.6, 1.7, 1.4, 1.0, .98, .98, .7])
dz = np.interp(X, bins, top)-Z; f = dz/H
leg = (np.abs(Y) > .28) & (Z < 2.25) & (X > -1.3) & (X < 1.0); arm = (np.abs(Y) > .52) & (X > 1.95) & (Z < 2.6) & (X < 3.0); body = ~leg & ~arm
sm = lambda a, lo, hi: np.clip((a-lo)/(hi-lo), 0, 1)
AA = .012; PRE = 'mech-' if MECH else ''
def stroke(u, v, a, b, w0, w1, rough=0.0):
    """Signed distance inside a tapering stroke from a to b, positive inside."""
    ab = np.subtract(b, a); t = np.clip(((u-a[0])*ab[0]+(v-a[1])*ab[1])/(ab@ab), 0, 1)
    w = w0+(w1-w0)*t
    return w*(1 - rough*(n2-.5)*1.6 - rough*(n3-.5)*.9)-np.hypot(u-a[0]-ab[0]*t, v-a[1]-ab[1]*t)
def sat(c, k): g = c.mean(); return np.clip(g+(np.array(c)-g)*k, 0, 1)
hexc = lambda h: np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)])
def ramp(stops):
    """A hide palette by the old paint's tone: saddle, brown, tan, cream."""
    e = [.33, .50, .74]; c = [hexc(s) for s in stops]; r = np.broadcast_to(c[0], (len(L), 3)).copy()
    for lim, col in zip(e, c[1:]): r[L > lim] = col
    return r
def finish(name, hide, team, shade, glow, ink=1.0, tint=1.0):
    """team 0-1 where the colour goes, shade how light it is there, glow 0-1 where it shines."""
    I = 1-(1-INKL)*ink
    for t, col in TEAMS.items():
        col = np.array(col); deep = sat(col, 1.25)
        c = np.where((shade <= 1)[:, None], deep*shade[:, None], 1-(1-deep)*(2-shade)[:, None])
        r = (hide*(1-team[:, None])+c*team[:, None])*np.where(glow > .5, 1, I)[:, None]
        lit = c*glow[:, None]; r = r*(1-.9*np.clip(glow, 0, 1))[:, None]    # what shines is not lit as well, or it washes out
        for sub, a, fill in (("", r, 0), ("_glow", lit, 0)):
            if sub and not glow.any(): continue
            o = np.zeros((R, R, 4), np.float32); o[..., 3] = 1; o[ok, :3] = np.clip(a, 0, 1)
            save(o, f"{PRE}{name}_{t}{sub}.png")
    o = np.zeros((R, R, 4), np.float32); o[..., 3] = 1; o[ok, :3] = np.clip(hide*I[:, None], 0, 1); save(o, PRE+name+"_hide.png")
    o[ok, :3] = np.stack([team, np.clip(shade/2, 0, 1), glow], 1); save(o, PRE+name+"_map.png")
def save(a, nm):
    q = bpy.data.images.new("o", R, R); q.pixels.foreach_set(a.ravel()); q.filepath_raw = os.path.join(out, nm); q.file_format = "PNG"; q.save(); bpy.data.images.remove(q)

O = C[ok]; Lm = O.mean(1); hi_, lo_ = O.max(1), O.min(1); S_ = (hi_-lo_)/np.maximum(hi_, .02); BAD = d["BAD"][ok]
warm = (O[:, 0]-O[:, 2])
tan = MECH & (S_ > .14) & (S_ < .52) & (warm > .07) & (Lm > .30); lamp = MECH & (S_ > .62) & (hi_ > .75); white = MECH & (S_ < .10) & (Lm > .74)
plates = roll(roll(np.where(ok, 0, 0).astype(np.float32), 1, np.maximum), 1, np.maximum)
tl = np.zeros((R, R), np.float32); tl[ok] = tan; accent = roll(roll(tl, 6, np.maximum), 6, np.minimum)[ok] > .5   # accent plates with their scratches and vents filled in
def mech(name, grade, team, shade, glow):
    """Keep the machine's own drawing: its shading darkens the paint too."""
    global INKL
    INKL = np.ones(len(X)); g = O.mean(1)[:, None]; hide = np.clip((g+(O-g)*.75)*np.array(grade), 0, 1)
    lamps = lamp.astype(float); team = np.maximum(team, lamps); shade = np.where(lamp, 1.25, shade); finish(name, hide, team, shade, np.maximum(glow, lamps))
own = np.clip(.14+1.12*Lm, .12, 1.35)
if not MECH:
    # 1 BLOODLINE: its own saddle and stripes in team colour
    hide = ramp(["#3a3436", "#5a5048", "#8d8273", "#d8cfbd"]); hide = hide*(1-.10*(n1 > .55))[:, None]
    teeth = [(3.45, .46, .13), (2.72, .74, .17), (2.02, .50, .13), (1.48, .66, .15), (.98, .42, .12), (.42, .78, .16), (-.12, .50, .12), (-.62, .80, .15), (-1.18, .52, .12),
             (-1.72, .84, .15), (-2.3, .55, .13), (-2.86, .82, .14), (-3.42, .56, .12), (-3.95, .80, .13), (-4.5, .58, .12), (-5.0, .82, .12), (-5.5, .6, .1)]
    xs = np.linspace(-7, 5.4, 3000); bd = np.full(3000, .20)
    for c, l, w in teeth: q = np.clip(1-np.abs(xs-c)/w/1.15, 0, 1); bd = np.maximum(bd, .20+(l-.20)*(q*q*(3-2*q))**.8)
    bd = np.where(xs > 3.75, .20*np.clip((4.95-xs)/.5, 0, 1)-.02, bd)
    XX = X+.16*(f-.2)+.05*(n1-.5); b_ = np.interp(XX, xs, bd)+.05*(n2-.5); gr = np.interp(XX, xs, np.gradient(bd, xs))
    dd = (b_-f)*H/np.sqrt(1+np.minimum((H*gr)**2, 14))                # metres inside the saddle
    dd = np.where(body, dd, -1)
    isl = np.maximum.reduce([stroke(X, Z, (.16, 2.62), (.02, 1.98), .085, .02, .3), stroke(X, Z, (.44, 2.40), (.34, 1.92), .07, .02, .3), stroke(X, Z, (-.10, 2.34), (-.18, 1.72), .065, .015, .3)])
    dd = np.where((np.abs(Y) > .4) & (X < 1), np.maximum(dd, isl), dd)
    for z, w in ((1.52, .07), (1.22, .06), (.92, .05), (.66, .045)): dd = np.where(leg, np.maximum(dd, w*(1-.5*(n2-.5))-np.abs(Z-z-.12*(X-.2))), dd)
    dd = np.where(leg, np.maximum(dd, .30+.08*(n2-.5)-Z), dd); dd = np.where(arm, np.maximum(dd, 1.98-Z), dd)
    er = np.hypot(X-4.24, (Z-3.36)*1.15); eye = (er < .185) & (X > 3.9) & (np.abs(Y) > .1)
    dark = dd > 0; rim = dark & (dd < .042); band = dark & ~rim & (dd < .10)
    hide = ramp(["#6b6157", "#6b6157", "#8d8273", "#d8cfbd"]); hide = hide*(1-.10*(n1 > .55))[:, None]; hide[dark] = hexc("#2a282c")
    team = np.where(rim, 1, np.where(band, .9, np.where(dark, .55, 0))); shade = np.where(rim, 1.04, np.where(band, .46, .22))
    team = np.where(eye, 1, team); shade = np.where(eye, np.where(er > .14, 1.04, .16), shade)
    finish("bloodline", hide, team, shade, np.zeros(len(X)), .9)

else:
    mech("bloodline", (.92, .92, .95), np.where(accent & (Lm > .16), 1., 0), own, np.zeros(len(X)))

# 2 WARPAINT: slashes, bands and a mask over a gunmetal hide
hide = ramp(["#23242c", "#2e303a", "#454854", "#8f8f93"]); hide = hide*(1-.12*(n1 > .55))[:, None]
s = np.full(len(X), -9.0); add = lambda q, where: np.where(where, np.maximum(s, q), s)
for k in range(3):                                             # claw slashes down the ribs
    s = add(stroke(X, dz, (2.12-k*.42, .10), (1.32-k*.42, 1.30-.08*k), .125, .02, .55), body)
for k, x in enumerate((-1.75, -2.55, -3.3, -4.0, -4.65)):      # bands round the tail, closing up
    w = .17-.018*k; s = add(w*(1-.5*(n2-.5)-.4*(n3-.5))-np.abs(X-x+.28*f), body & (X < -1.2))
s = add((-5.25-X)+.12*(n2-.5), X < -4.9)                       # tail tip dipped
s = add(.17*(1-.5*(n2-.5))-np.abs(X-4.12-.32*(f-.35)), body & (X > 3.6))  # mask through the eye
s = add(stroke(X, f, (3.72, .62), (3.2, .92), .085, .02, .4), body); s = add(stroke(X, f, (3.45, .42), (2.85, .74), .085, .02, .4), body)
s = add((X-4.86)+.05*(n2-.5), X > 4.6)                         # muzzle
s = add(.62+.22*(n2-.5)-Z, leg); s = add(.075+.03*(n2-.5)-np.abs(Z-.86), leg)   # dipped feet
s = add(stroke(X, Z, (.62, 2.42), (-.15, 1.98), .11, .03, .45), np.abs(Y) > .5); s = add(stroke(X, Z, (.66, 2.08), (.02, 1.70), .10, .03, .45), np.abs(Y) > .45)
s = add(2.02+.1*(n2-.5)-Z, arm)
team = sm(s, 0, AA); team *= np.where((n3 > .80) & (s < .06), 0, 1)   # chipped edges
shade = np.where(n2 > .64, .80, .98); shade = np.where(s < .028, .58, shade)
if MECH: team = np.where(BAD, 0, team)*sm(Lm, .13, .20); team = np.where(accent & (Z < 99) & BAD & (Lm > .3), .0, team); mech("warpaint", (.52, .53, .60), team, own*1.12, np.zeros(len(X)))
else:
    # The living dino keeps its own hide. A thin dark edge holds pale paint off the tan.
    keep = C[ok]; edge_ = sm(s, -.026, -.014)*(1-team); hide = keep*(1-.72*edge_)[:, None]
    lines = INKL.copy(); INKL = np.where(team > .5, lines, 1); finish("warpaint", hide, team, shade, np.zeros(len(X)), .85); INKL = lines

# 3 CIRCUIT: glowing traces following the body on a near-black hide
hide = ramp(["#0f1016", "#14161e", "#1d202b", "#343845"]); hide = hide*(1+.25*(n1 > .55))[:, None]
g = np.full(len(X), 9.0)                                       # distance to the nearest trace
pads = np.full(len(X), 9.0)
V = dz
def line(pts, where, w=0.0, v=V):
    global g
    for a, b in zip(pts, pts[1:]):
        q = -stroke(X, v, a, b, 0, 0); g = np.where(where, np.minimum(g, q-w), g)
def pad(p, r, where, v=V):
    global pads
    q = np.hypot(X-p[0], v-p[1]); pads = np.where(where, np.minimum(pads, np.where(q < r*.45, .02, q-r)), pads)
flank = body & (np.abs(n[:, 1]) > .25)
h = lambda x: float(np.interp(x, [-6.8, -5, -3.4, -1.5, 0, 1.5, 2.3, 2.9, 3.6, 4.2, 5.1], [.12, .36, .72, 1.1, 1.6, 1.7, 1.4, 1.0, .98, .98, .7]))
at = lambda x, k: (x, h(x)*k)
def run(k, x0, x1): xs = np.linspace(x0, x1, max(2, int(abs(x1-x0)/.35)+1)); return [at(x, k) for x in xs]
line(run(.30, 3.3, -6.3), flank, .016)                         # main bus, neck to tail tip
line(run(.42, 2.5, 1.55)+run(.52, 1.35, -.6)+run(.42, -.8, -4.6), flank, .008)
line(run(.18, 2.2, .9)+run(.12, .75, -3.0), flank, .006)
for i, x in enumerate(np.arange(2.0, -5.2, -.55)):             # branches off the bus at 45 degrees
    dn = i % 2 == 0; k = h(x)*.30; q = min(.30+.12*(i % 3), .42*h(x)); sg = 1 if dn else -.55
    p = [(x, k), (x-q*.6, k+q*.6*sg), (x-q*.6-.22*h(x), k+q*.6*sg)]; line(p, flank, .005); pad(p[-1], .042, flank)
for x in (1.75, 1.25, .75):                                    # ribs
    p = [at(x, .52), at(x-.22, .68), at(x-.22, .86)]; line(p, flank, .007); pad(p[-1], .05, flank)
hc = lambda cx, cv, r: [(cx+r*math.cos(math.pi/3*i), cv+r*math.sin(math.pi/3*i)) for i in range(7)]
for c in ((.25, .82, .24), (.66, 1.06, .24), (.66, .58, .24), (-.16, 1.06, .24), (-.16, .58, .24)):    # hex cells on the hip
    line(hc(*c), np.abs(Y) > .25, .010)
hx = [np.max([np.abs((X-c[0])*math.cos(a)+(V-c[1])*math.sin(a)) for a in (math.pi/6, math.pi/2, 5*math.pi/6)], 0)-c[2]*.55 for c in ((.25, .82, .24), (-.16, .58, .24))]
fillh = np.where(np.abs(Y) > .25, -np.min(hx, 0), -9)
line([(.55, 2.15), (.42, 1.72), (-.10, 1.18), (-.16, .85), (.02, .45)], leg, .012, Z); line([(.30, 2.15), (.20, 1.80), (-.26, 1.25)], leg, .006, Z)
pad((.02, .45), .055, leg, Z); pad((-.26, 1.25), .045, leg, Z)
line([(2.2, 2.45), (2.42, 2.05), (2.62, 1.8)], arm, .008, Z)
hd = body & (X > 3.2)
line([(3.3, 3.12), (3.62, 3.12), (3.86, 3.36), (4.02, 3.36)], hd, .014, Z); line([(4.30, 3.30), (4.52, 3.12), (4.98, 3.12)], hd, .010, Z)
line([(3.62, 3.12), (3.80, 2.90), (4.5, 2.78)], hd, .008, Z); pad((4.5, 2.78), .04, hd, Z)
spine = (np.abs(Y) < .10*np.clip(H, .3, 1)) & (n[:, 2] > .3) & (X < 3.2); ph = (X*2.6) % 1
vent = spine & (ph < .62)
dist = np.minimum(g, pads)
core = np.maximum.reduce([sm(-dist, 0, .006), sm(fillh, 0, .01), vent.astype(float)])
halo = np.clip(1-dist/.07, 0, 1)**2*.38; halo = np.where(core > .5, 0, halo)
team = np.clip(core+halo, 0, 1); hot = (dist < -.010) | (fillh > .06) | (vent & (np.abs(Y) < .045*np.clip(H, .3, 1)))
shade = np.where(hot, 1.45, 1.0); shine = np.where(core > .5, 1.0, halo)
if MECH:
    k = np.where(BAD, 0, 1)*sm(Lm, .10, .16); team, shine = team*k, shine*k
    edge_ = white & (n1 > .36); team = np.where(edge_, 1, team); shine = np.where(edge_, .8, shine); shade = np.where(edge_, 1.0, shade); mech("circuit", (.30, .31, .37), team, shade, shine)
else: finish("circuit", hide, team, shade, shine, .55)
print("PAINTED")
