"""finds the under-side arm pose that lets the dead body lie lowest. args as animate_export.py"""
import os, random
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "animate_export.py"); exec(open(_p, encoding="utf-8-sig").read().split("baked = {}")[0])
ALL = {}
for o in meshes:
    g = {x.index: x.name for x in o.vertex_groups}
    for v in o.data.vertices:
        w = [(x.weight, g[x.group]) for x in v.groups]
        if w: ALL.setdefault(max(w)[1], []).append((*v.co, 1))
ALL = {k: np.array(v).T for k, v in ALL.items()}
low = lambda n: (np.array(pb[n].matrix @ pb[n].bone.matrix_local.inverted())[2] @ ALL[n]).min()
import clips_trike as CT
core = [n for n in ALL if n in ("hips", "spine_1", "spine_2", "chest")]; every = [n for n in ALL]
def score(q):
    P = Pose(); CFG.clip("idle", P, 0, 0); CFG.clip("death", P, 1.0, 2.0); CT.lie(P, q, 1); apply(P); bpy.context.view_layer.update(); L = {n: low(n) for n in every}; g = min(L.values()); c = sorted(L[n] for n in core)
    return (c[0] - g) * 1.5 + (c[-1] - g) * .4 + (L["head"] - g) * .5 + (L["tail_4"] - g) * .3 + (L["jaw"] - g) * .55 + .0006 * sum(abs(x) for x in q)
random.seed(2); best = [8, 6, -15, 0, 0, 0, 0]; b = score(best); st = 12
for k in range(700):
    q = [max(-l, min(l, x + random.gauss(0, st) * (random.random() < .6))) for x, l in zip(best, (24, 24, 40, 25, 14, 16, 25))]; v = score(q)
    if v < b: best, b = q, v
    if k % 120 == 119: st *= .6
score(best); print("STEP best", [round(x) for x in best], "score %.3f" % b, {n: round(float(low(n)), 2) for n in every})