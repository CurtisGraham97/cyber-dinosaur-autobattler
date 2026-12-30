"""Animates the rigged Stegosaurus and exports the game model.

    blender -b stego_model.blend --python animate_stego.py

Writes stego.blend here and ../stego.glb. Check with ../../ankylo/source/check_glb.py.
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "..", "..", "ankylo", "source"))
import quad_anim

CFG = {
    "idle": 3.4, "walk": 1.3, "attack": 1.5, "shoot": .85, "hit": .55, "death": 2.3,
    "home": {"hand.L": 1.62, "hand.R": 1.62, "foot.L": -.02, "foot.R": -.02},
    "crouch": -.05, "neck_pitch": 6, "head_pitch": -4, "tail_pitch": 6,
    "tail_idle": 16, "tail_walk": 20, "stride": .78, "step": .17, "toe": 26,
    # Attack: turn + curl = 180, so the spikes are flung dead ahead with an upward flick
    "spin": 135, "curl": 45, "windup": 38, "tail_lift": 14, "tail_drop": 10, "rear": 5, "hop": .22, "kick": 1.1,
    "dead": {"drop": .88, "roll": 10, "pitch": 4, "neck_pitch": -12, "neck_yaw": -18, "head_pitch": 2, "head_roll": 14,
             "tail_pitch": -10, "tail_yaw": 34, "splay": .34, "fore_x": .25, "hind_x": .10},
}

rig = bpy.data.objects["Stego_Rig"]
body, armour = bpy.data.objects["Stego_Body"], bpy.data.objects["Stego_Armour"]
for o in list(bpy.data.objects):
    if o.name.startswith(("Eyeball", "EyeRim", "Pupil", "Stage")):
        bpy.data.objects.remove(o)
game = {}
for o in sorted((o for o in bpy.data.objects if o.name.startswith("Game_")), key=lambda o: o.name != "Game_Body"):
    o.hide_render = False
    o.hide_set(False)
    game[o] = {"Game_Body": body, "Game_Armour": armour}.get(o.name, "head")
# Upper back, in the stretch of low plates in front of the hips and just above their tips
MOUNT = ((1.25, 0, 2.80), "spine_02")
quad_anim.build("stego", rig, [body, armour], game, CFG, MOUNT,
                os.path.join(HERE, "stego.blend"), os.path.join(HERE, "..", "stego.glb"))
