"""Per-dinosaur settings for build.py. Distances are in the model's own metres."""
def k_std(q):      # models with separate Tooth / Claw / Eye materials
    m = q.mat.replace("Dino_", "M_")
    if m in ("M_Eye", "Eyeball_flat"): return "eye"
    if m == "M_Tooth": return "tooth"
    if m in ("M_Claw", "ToeNail_flat"): return "claw"
    if m == "M_Feather": return "feather"
    if "Stud" in m: return "stud"
    return "drop"
TC = {"tooth": dict(tris=10, col=("blade",)), "claw": dict(tris=26, col=("blade",)), "stud": dict(tris=12, col=("chrome", "copper"), out=.05), "feather": dict(tris=10, col=("steel", "dark", "steel", "light"), skin=1)}
def biped(hip, end, arm=None, aend=None, tw=("thigh_L", "shin_L", "foot_L"), **k):
    o = [("leg", list(tw), ["haunch", "shin", "meta"], end, {})]
    if arm: o.append(("arm", list(arm), ["arm", "arm2"], aend, dict(k)))
    return o
CONF = {
 "compy": dict(U=.078, toothx=.12, k=1.75, kind=k_std, feat=TC, fin=.6, detail=0, ht=420, jt=160, hn=(16, 6), limbs=biped(0, (.0, .03, .012), ("arm_L", "forearm_L"), (.18, .04, .17)), feet=[(["foot_L", "toes_L"], 150, 0), (["hand_L"], 60, 0)], pal=dict(light="#9db27a", copper="#c07a2c")),
 "raptor": dict(U=.5, k=1.1, kind=k_std, feat=TC, fin=.7, limbs=biped(0, (.04, .24, .09), ("arm_L", "forearm_L"), (1.48, .71, 1.2)), feet=[(["foot_L", "toes_L", "sickle_1_L", "sickle_2_L"], 420, 5), (["hand_L"], 160, 3)], toez=.4, pal=dict(light="#c2a878", copper="#a8582c")),
 "ankylo": dict(U=.88, kind=lambda q: "eye" if q.mat.startswith("Eye") else "drop" if q.mat.startswith("Black") else "claw" if q.bone[:4] in ("foot", "hand") and q.c.z < .3 else "scute", feat=dict(TC, scute=dict(tris=26, col=("light", "steel", "light", "blade"), out=.045, skin=1)), fin=0, mirror_limbs=False, dors=24, detail=0,
                limbs=[("hind", ["thigh.L", "shin.L"], ["haunch", "shin"], (-.7, .67, .2), {}), ("fore", ["upper_arm.L", "forearm.L"], ["haunch", "shin"], (1.5, .69, .12), {})], feet=[(["foot.L"], 170, 4), (["hand.L"], 170, 4)], pal=dict(light="#c9c2ae", copper="#a88a2e"), over=.55),
 "stego": dict(U=1.0, top=1.01, kind=lambda q: "eye" if q.mat == "Stego_Eye" else "drop" if q.mat == "Stego_Black" else "claw" if q.bone[:4] in ("foot", "hand") else "spike" if q.bone == "tail_06" else "plate", feat=dict(TC, spike=dict(tris=28, col=("blade",)), plate=dict(tris=44, col=("dark", "black"), skin=1, panel=4, pcol=("light", "copper", "light", "steel"))), fin=0, dors=22,
               limbs=[("hind", ["thigh.L", "shin.L"], ["haunch", "shin"], (.0, .6, .28), {}), ("fore", ["shoulder.L", "upper_arm.L", "forearm.L"], ["scap", "haunch", "shin"], (1.62, .6, .25), {})], feet=[(["foot.L"], 170, 4), (["hand.L"], 170, 4)], pal=dict(light="#c98a4e", copper="#a8482a")),
 "ptera": dict(U=.25, k=2.0, kind=lambda q: "skin" if q.n in (1172, 796) else "wing" if q.n == 2604 else "eye" if q.n == 320 else "claw" if q.bone[:4] in ("hand", "toes") else "drop", feat=TC, fin=0, tail_end=(-.27, 0, 1.0), hs=.9, hn=(34, 10), ht=700, jt=200, snout=(2.07, 0, 1.38), hinge=1, bay=(.25, .8),
               limbs=[("leg", ["thigh.L", "shin.L", "foot.L"], ["arm", "arm2", "meta"], (-.085, .19, .015), {}), ("wing", ["upper_arm.L", "forearm.L", "hand.L", "wing_01.L", "wing_02.L", "wing_03.L"], ["arm", "arm2", "arm", "arm2", "arm", "arm2"], (-.2, 2.96, 1.165), dict(ref=Vector((0, 0, 1))))], feet=[(["toes.L"], 90, 0)], pal=dict(light="#8f86c4", copper="#d06a2c")),
 "dilo": dict(U=.42, k=1.32, kind=k_std, feat=TC, fin=.7, keep=lambda p: ("light" if (p.x + p.z * .6) % .12 < .045 else "copper") if p.z > 2.27 else None, kt=240, limbs=biped(0, (.03, .2, .09), ("arm_L", "forearm_L"), (1.2, .29, .77)), feet=[(["foot_L", "toes_L"], 260, 4), (["hand_L"], 110, 0)], pal=dict(light="#5f9ea0", copper="#d9702c")),
 "pachy": dict(U=.47, k=1.1, kind=lambda q: "skin" if q.n == 996 else "eye" if q.n == 320 else "drop" if q.n in (184, 20) else "claw" if q.bone[:4] in ("hand", "toes") else "knob", feat=dict(TC, knob=dict(tris=20, col=("blade", "chrome"), out=.02)), fin=.7, hcolf=lambda c, k: ("copper", "light", "copper")[k % 3] if c.z * .47 > 1.93 and c.x * .47 < 1.86 else ("steel", "dark", "steel", "steel")[k % 4],
               limbs=biped(0, (.02, .25, .08), ("upper_arm.L", "forearm.L"), (.99, .3, .7), ("thigh.L", "shin.L", "foot.L")), feet=[(["foot.L", "toes.L"], 260, 4), (["hand.L"], 110, 0)], pal=dict(light="#cf8f5a", copper="#b03a2a")),
 "trike": dict(U=1.2, kind=k_std, feat=dict(TC, claw=dict(tris=22, col=("blade",)), stud=dict(tris=12, col=("dark", "steel", "dark", "blade", "steel"), out=.03)), fin=.5, keep=lambda p: ("blade" if p.x > 5.3 else "steel") if (p.x > 4.14 and p.z > 1.93) else "blade" if p.x > 4.56 and p.z > 1.36 else None, kt=420, ht=1100, hn=(46, 11), hs=1.1, snout=(4.6, 0, 1.0), hinge=0, eyek=1.0, eyemax=.1,
               limbs=[("hind", ["thigh_L", "shin_L"], ["haunch", "shin"], (-.25, .58, .38), {}), ("fore", ["shoulder_L", "upper_arm_L", "forearm_L"], ["scap", "haunch", "shin"], (1.8, .64, .3), {})], feet=[(["foot_L"], 220, 5), (["hand_L"], 220, 5)], pal=dict(light="#c4b48e", copper="#b8862c")),
 "spino": dict(U=1.05, kind=k_std, feat=TC, fin=0, k=1.08, cap=1.12, sail=(.03, .93), limbs=biped(0, (.05, .6, .19), ("arm_L", "forearm_L", "hand_L"), (3.4, .7, .95)), feet=[(["foot_L", "toes_L"], 300, 6), (["hand_L"], 160, 0)], pal=dict(light="#b88a4e", copper="#c8742a")),
 "brachio": dict(U=2.35, k=1.04, top=1.02, kind=k_std, feat=dict(TC, claw=dict(tris=26, col=("blade",))), fin=.6, hs=.5, hn=(26, 10), limbs=[("hind", ["thigh_L", "shin_L"], ["haunch", "shin"], (.85, 1.05, .75), {}), ("fore", ["shoulder_L", "upper_arm_L", "forearm_L"], ["scap", "haunch", "shin"], (4.36, 1.21, .8), {})], feet=[(["foot_L"], 200, 5), (["hand_L"], 200, 5)], toez=.45, pal=dict(light="#94a26c", copper="#a87a4a")),
}
CONF["spino"]["limbs"][1] = ("arm", ["arm_L", "forearm_L", "hand_L"], ["arm", "arm2", "arm"], (3.4, .7, .95), {})
