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
core = [n for n in ALL if n in ("hips", "spine_1", "spine_2", "chest")]; limb = [n for n in ALL if n in ("thigh_R", "arm_R", "forearm_R", "hand_R", "toes_R", "foot_R", "shin_R", "head", "jaw", "tail_3", "tail_6")]; U = CFG.U
def score(q):
    P = Pose(); CFG.base(P); CFG.clip("idle", P, 0, 0); CFG.death(P, 1.0, 2.0, **CFG.DEATH_BASE); P.pop("arm_R", 0); P.add("arm_R", q[0], q[1], q[2]); P.pop("forearm_R", 0); P.add("forearm_R", q[3], q[4]); P.add("hand_R", q[5]); P.add("ctrl_foot_R", m=(0, q[6] * U / 200, 0)); P.add("ctrl_knee_R", m=(0, q[9] * U / 60, 0))
    for i in range(1, 7): P.add("tail_%d" % i, y=q[7] / 10)
    P.add("neck_1", y=q[8] / 5); apply(P); bpy.context.view_layer.update()
    c = sorted(low(n) for n in core)[1]; L = {n: low(n) for n in limb}; tl = min(L["tail_3"], L["tail_6"]) - c; return max(0, c - min(L.values())) / U + .25 * max(0, tl) / U + .15 * max(0, L["head"] - c) / U + .0003 * sum(abs(x) for x in q) / 9
random.seed(1); best = [0, 40, 0, 0, 10, 0, 10, 0, 0, 0]; b = score(best); st = 40
for k in range(900):
    q = [x + random.gauss(0, st) * (random.random() < .5) for x in best]; q = [max(-l, min(l, x)) for x, l in zip(q, (95, 100, 80, 80, 70, 40, 50, 60, 60, 60))]; v = score(q)
    if v < b: best, b = q, v
    if k % 150 == 149: st *= .6
score(best); print("STEP best", [round(x) for x in best], "score %.4f" % b, {n: round(low(n) / U, 3) for n in core + limb})