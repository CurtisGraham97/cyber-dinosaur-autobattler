"""Animates the rigged ankylosaur and exports the game model.

    blender -b ../../../../unused_assets/models/ankylo_base/source/ankylo_rig.blend --python animate_ankylo.py

Writes ankylo.blend here and ../ankylo.glb. Then check with check_glb.py.
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import quad_anim

CFG = {
    "idle": 3.0, "walk": 1.1, "attack": 1.4, "shoot": .8, "hit": .5, "death": 2.0,
    # Where each ankle stands, metres forward of the origin
    "home": {"hand.L": 1.62, "hand.R": 1.74, "foot.L": -.10, "foot.R": .08},
    "crouch": -.03, "neck_pitch": 0, "head_pitch": 0, "tail_pitch": 0,
    "tail_idle": 12, "tail_walk": 16,
    "stride": .60, "step": .13, "toe": 26,
    # Attack: body turn and extra tail curl add up to 180, which puts the club dead ahead
    "spin": 135, "curl": 45, "windup": 34, "tail_lift": 10, "tail_drop": -4, "rear": 5, "hop": .16,
    "kick": 1.35,
    "dead": {"drop": .455, "roll": 9, "pitch": 0, "neck_pitch": -4.5, "neck_yaw": -16, "head_pitch": 1, "head_roll": 12,
             "tail_pitch": 1, "tail_yaw": 34, "splay": .34, "fore_x": .20, "hind_x": -.12},
}

rig = bpy.data.objects["Ankylo_Rig"]
body, armour = bpy.data.objects["Ankylo_Body"], bpy.data.objects["Ankylo_Armour"]
for o in list(bpy.data.objects):
    if o.name.startswith(("Eyeball", "EyeRim", "Pupil", "Stage")):
        bpy.data.objects.remove(o)
old = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "..", "..", "..", "..", "unused_assets", "models", "ankylo_base", "ankylo_base.glb"))
new = sorted((o for o in bpy.data.objects if o not in old and o.type == "MESH"), key=lambda o: o.name)
game = {}
for o in sorted(new, key=lambda o: not o.name.startswith("Ankylo_Body")):
    game[o] = body if o.name.startswith("Ankylo_Body") else armour if o.name.startswith("Ankylo_Armour") else "head"

# On the back between the two middle rows, just above the tops of the plates
MOUNT = ((.95, 0, 1.94), "spine_02")
quad_anim.build("ankylo", rig, [body, armour], game, CFG, MOUNT,
                os.path.join(HERE, "ankylo.blend"), os.path.join(HERE, "..", "ankylo.glb"))
