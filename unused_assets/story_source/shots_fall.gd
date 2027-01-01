extends "res://shots_base.gd"
# Three bosses just after they fall, for the story's middle moments.   fall_<world>_<1 to 7>

# Where a bone is in the scene.
func _bone(f: Figure, bone: String) -> Vector3:
	var sk: Skeleton3D = f._model.find_children("*", "Skeleton3D", true, false)[0]
	return sk.global_transform * sk.get_bone_global_pose(sk.find_bone(bone)).origin

# A jagged piece of armour, cracked across.
func _shard(k: Kit, at: Vector3, turn: Vector3, size: float, parent: Node3D = null) -> void:
	var g := Node3D.new()
	(parent if parent != null else k.root).add_child(g)
	g.position = at
	g.rotation_degrees = turn
	g.scale = Vector3.ONE * size
	var tones := ["434e64", "76839c", "b4bfd2"]
	k.cyl(.5, .42, .1, Vector3(-.3, 0, 0), k.paint(tones, .8), Vector3(0, 20, 7), g, 5)
	k.cyl(.36, .3, .1, Vector3(.42, -.05, .1), k.paint(tones, .8), Vector3(0, 70, -16), g, 4)
	k.cyl(.07, .07, .06, Vector3(-.4, .08, .15), k.steel(), Vector3.ZERO, g, 6)

func s_fall_ossara_1(k: Kit) -> void:  # Ramjaw by his gate. Under the metal he is one of you.
	k.land("meadow", 9.0)
	k.air(_sky(DUSK, {"top": "4a5a9a", "mid": "d88a80", "low": "ffd29a", "fog": "e8b090", "sun": Vector3(-34, 40, 0), "sun_color": "ffe2c0", "orb_dir": Vector3(.1, .3, -1)}))
	k.ridge(260, 60, "a890b0", 1.0)
	k.ridge(170, 30, "8a7a98", 1.5)
	k.belt("trees", 26, 42, 70, 10, 170, Vector2(2.0, 3.2))
	k.grass(5000, Vector2(-26, -36), Vector2(26, -7), 1.2, ["b98f35", "dcb54e", "f0d27a"])
	k.fence([Vector3(-22, 0, -5.5), Vector3(-2.6, 0, -5)], .12, 1.9)
	k.fence([Vector3(4.2, 0, -5), Vector3(24, 0, -6)], .12, 1.9)
	for x in [-2.6, 4.2]:
		k.box(Vector3(.5, 5.4, .5), k.on(x, -5, 2.6), k.wood(true))
	k.box(Vector3(8.4, .45, .5), k.on(.8, -5, 5.2), k.wood(true), Vector3(0, 0, 2))
	k.dino("pachy", k.on(1.0, .6), -150, {"gear": {"flesh": 1}, "clip": "death", "t": .99, "long": 8.4, "bones": {"jaw": Vector3(0, 0, 42)}})
	# His armour has split open and come away from his side.
	_shard(k, k.on(-.1, 2.5, .14), Vector3(14, 40, -6), .6)
	for one in [[-2.4, 3.0, 20, .9], [-.6, 4.2, 130, .7], [1.4, 3.6, 70, 1.0], [3.2, 4.0, 250, .75], [5.0, 2.4, 200, 1.1], [.5, 3.0, 300, .5]]:
		_shard(k, k.on(one[0], one[1], .12), Vector3(8, one[2], 5), one[3])
	k.look(Vector3(-1.5, 2.6, 11.5), Vector3(.9, 1.3, 0), 40, .74, .62)

func s_fall_gondra_6(k: Kit) -> void:  # Skyrender opens one claw.
	k.land("mushroom", 5.0)
	k.air(_sky(NIGHT, {"orb_dir": Vector3(.3, .5, -1), "orb_size": .14, "orb": "f4e4ff", "top": "120e34", "mid": "3a2a78", "low": "8a58b8", "fog": "54388c", "ambient": "8878d0", "fill": .7, "sun": Vector3(-34, 40, 0), "rim": "e8c8ff", "rim_power": 1.2, "rim_turn": Vector3(-30, 170, 0)}))
	k.ridge(200, 26, "3c2468", 1.0)
	k.belt("trees", 34, 18, 60, 5, 175, Vector2(2.0, 3.6))
	var f := k.dino("ptera", k.on(1.0, -3.6), 35, {"gear": {"rockets": 2, "shield": 2, "flesh": 1}, "clip": "death", "t": .99, "long": 15.0, "bones": {"neck_01": Vector3(0, -85, 30), "neck_02": Vector3(0, -85, 0), "head": Vector3(0, -90, 22)}})
	for part: Node3D in f.find_children("shield", "", true, false):  # The dish would hide her face.
		part.visible = false
	var claw := _bone(f, "toes.R")
	f.position += Vector3(2.2, 0, 1.6) - Vector3(claw.x, 0, claw.z)
	var sk: Skeleton3D = f._model.find_children("*", "Skeleton3D", true, false)[0]
	sk.set_bone_pose_scale(sk.find_bone("foot.R"), Vector3.ONE * 1.8)
	claw = _bone(f, "toes.R")
	var at := Vector3(claw.x, k.ground_y(claw.x, claw.z) + .05, claw.z) + Vector3(.95, 0, .15)
	k.hatching(at, 1.35, "raptor", -143)
	k.lamp(at + Vector3(-.6, 2.0, 1.6), "ffd9a0", 1.8, 6.0)
	k.specks(140, Vector3(-16, 0, -20), Vector3(16, 14, 8), .08, "e0a0ff", 2.0)
	k.look(Vector3(.6, 2.5, 8.6), Vector3(3.5, 1.5, 0), 40, .72, .6)

func s_fall_velucia_6(k: Kit) -> void:  # Thunderhead roars once.
	k.land("mushroom", 7.0, ["4a2c5c", "603a74", "7c5090"])
	k.air(_sky(NIGHT, {"top": "100c2c", "mid": "3c2a70", "low": "c466a8", "cloud": "6a4a98", "clouds": .85, "fog": "7c4a94", "stars": 0.0, "ambient": "9080d0", "fill": .6, "sun": Vector3(-38, 40, 0), "sun_color": "e0d0ff", "sun_power": 1.1, "rim": "ff8ae0", "rim_power": 1.2, "orb": "8a4ab0", "orb_size": .0001}))
	k.belt("trees", 26, 16, 46, 5, 175, Vector2(2.2, 4.0))
	k.belt("rock", 6, 12, 22, 0, 180, Vector2(1.8, 2.8))
	k.bolt(Vector3(13, 26, -13), Vector3(8.4, 0, -11), .2)
	k.bolt(Vector3(-13, 34, -26), Vector3(-6, 0, -24), .2)
	k.dino("trex", k.on(2.2, -2), -140, {"gear": {"plasma": 3, "shield": 2, "armour": 2, "flesh": 2}, "clip": "death", "t": .42, "long": 16.0, "bones": {"neck_1": Vector3(0, 0, 14), "neck_2": Vector3(0, 0, 14), "neck_3": Vector3(0, 0, 10), "head": Vector3(0, 0, 10), "jaw": Vector3(0, 0, -32)}})
	k.specks(140, Vector3(-16, 0, -20), Vector3(16, 14, 9), .09, "ffa0e8", 2.0)
	k.look(Vector3(-3.4, 1.1, 15), Vector3(1.6, 3.4, 0), 44, .72, .58)
