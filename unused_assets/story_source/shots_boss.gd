extends "res://shots_base.gd"
# The 21 bosses, in the order of the worlds.
const GEAR := [{"flesh": 1}, {"laser": 1, "shield": 1}, {"shredder": 1, "armour": 1}, {"rockets": 2, "armour": 2}, {"plasma": 2, "shield": 2}, {"rockets": 2, "shield": 2, "flesh": 1}, {"plasma": 3, "shield": 2, "armour": 2, "flesh": 2}]

func s_boss_ossara_1(k: Kit) -> void:  # Ramjaw: a gate, and behind it a field.
	k.land("meadow", 9.0)
	k.air(_sky(DAY, {"sun": Vector3(-36, 40, 0), "orb_dir": Vector3(.1, .4, -1)}))
	k.ridge(260, 60, "8fb2cc", 1.0)
	k.ridge(170, 30, "6f97a8", 1.5)
	k.belt("trees", 26, 42, 70, 10, 170, Vector2(2.0, 3.2))
	k.grass(5000, Vector2(-26, -36), Vector2(26, -7), 1.2, ["b98f35", "dcb54e", "f0d27a"])
	k.fence([Vector3(-22, 0, -5.5), Vector3(-2.6, 0, -5)], .12, 1.9)
	k.fence([Vector3(4.2, 0, -5), Vector3(24, 0, -6)], .12, 1.9)
	for x in [-2.6, 4.2]:
		k.box(Vector3(.5, 5.4, .5), k.on(x, -5, 2.6), k.wood(true))
	k.box(Vector3(8.4, .45, .5), k.on(.8, -5, 5.2), k.wood(true), Vector3(0, 0, 2))
	k.dino("pachy", k.on(.6, .4), -128, {"gear": GEAR[0], "clip": "attack", "t": .22, "long": 7.4})
	k.look(Vector3(-1.5, 1.3, 11.5), Vector3(.6, 2.5, 0), 40, .74, .55)

func s_boss_ossara_2(k: Kit) -> void:  # Stormwing circles the message towers.
	k.land("desert", 12.0)
	k.air(_sky(DAY, {"top": "2f6fb8", "mid": "7cc0e6", "low": "ffe2ae", "fog": "f2cf9a", "orb_dir": Vector3(-.3, .3, -1), "sun": Vector3(-46, 30, 0)}))
	k.ridge(240, 40, "d99a6a", 1.0, 0, 180, .1)
	k.ridge(170, 22, "bf7a50", 1.8, 0, 180, .1)
	k.tower(k.on(9, -16), 19, 200)
	k.tower(k.on(-7, -34), 19, 20)
	k.tower(k.on(24, -50), 19, 160)
	k.belt("trees", 9, 14, 45, 0, 180, Vector2(1.6, 2.4))
	k.belt("rock", 6, 30, 60, 0, 180, Vector2(3, 5))
	var f := k.dino("ptera", Vector3(1, 9.2, -2), -140, {"gear": GEAR[1], "clip": "walk", "t": .1, "long": 13.0, "roll": 14})
	k.fix(f, "hips", func(g: Node3D) -> void:
		k.box(Vector3(.9, .6, .35), Vector3(-.2, -1.0, .5), k.wood(), Vector3(0, 0, 8), g)
		k.box(Vector3(.95, .3, .4), Vector3(-.2, -.85, .5), k.wood(true), Vector3(0, 0, 8), g))
	k.look(Vector3(-3, 2.6, 15), Vector3(1, 9.0, -2), 50, .73, .5)

func s_boss_ossara_3(k: Kit) -> void:  # Riptide, under the ice with the ships he sank.
	k.level = -.4
	k.land("frozen", 9.0, ["a9c4e0", "c6daee", "e6f1fa"])
	k.air(_sky(DAY, {"top": "5a86b8", "mid": "a4c8e2", "low": "e4f0f6", "fog": "d2e4f0", "clouds": .75, "sun": Vector3(-34, 40, 0), "sun_power": 1.35}))
	k.ridge(230, 46, "a9c6de", 1.2)
	k.belt("trees", 22, 34, 60, 5, 175, Vector2(2.0, 3.2))
	k.sea(-.02, ["0f3a63", "1b5a8c", "d6f1fb"], 2.0, 0.0, Vector3(3, 0, -2), Vector2(26, 15))
	for i in 34:
		var a := TAU * i / 34.0
		k.cyl(1.5, 1.3, .8, Vector3(3 + cos(a) * 13.0, .05 - .35 * maxf(sin(a), 0), -2 + sin(a) * 7.8), k.paint(["8fc0e4", "bfe0f4", "ecf8ff"], 1.2), Vector3(k.rng.randf_range(-16, 16), k.rng.randf() * 90, k.rng.randf_range(-16, 16)), null, 5).scale = Vector3.ONE * k.rng.randf_range(.8, 1.7) * (1.0 - .35 * maxf(sin(a), 0))
	for one in [[-6, -13, 24.0], [15, -17, -30.0]]:  # Bows of sunken ships.
		var g := k.group(Vector3(one[0], -1, one[1]), one[2])
		g.rotation_degrees.z = 52
		k.box(Vector3(12, 3.4, .25), Vector3(0, 0, 1.5), k.rust(), Vector3(0, 9, 0), g)
		k.box(Vector3(12, 3.4, .25), Vector3(0, 0, -1.5), k.rust(), Vector3(0, -9, 0), g)
		k.box(Vector3(11, .2, 3.4), Vector3(-1, 1.5, 0), k.wood(), Vector3.ZERO, g)
		k.bar(Vector3(0, 1, 0), Vector3(-1, 9, 0), .16, k.wood(true), g)
	k.dino("spino", Vector3(4, 0, -2.6), -142, {"gear": GEAR[2], "clip": "attack", "t": .3, "long": 18.0, "down": 2.6})
	k.specks(260, Vector3(-20, 0, -30), Vector3(20, 14, 9), .09, "ffffff", .9)
	k.look(Vector3(-3, 1.9, 16), Vector3(3.4, 3.4, -1), 42, .72, .55)

func s_boss_ossara_4(k: Kit) -> void:  # Bastion, in what the jungle left of his fortress.
	k.land("jungle", 7.0)
	k.air(_sky(DAY, {"top": "3a7f8c", "mid": "8cc8a8", "low": "e6f2b8", "fog": "a8cf9c", "fog_from": 14.0, "fog_to": 90.0, "ambient": "8fb8a8", "sun": Vector3(-50, 30, 0)}))
	var stone := ["5c6660", "77827a", "949d90"]
	k.wall(Vector3(-20, 0, -9), Vector3(-5, 0, -11), 7.0, stone, .75)
	k.wall(Vector3(6, 0, -11), Vector3(24, 0, -8), 9.0, stone, .5)
	for x in [-4.4, 5.4]:
		k.cyl(1.9, 1.7, 9, k.on(x, -11, 4), k.paint(stone, 1.2), Vector3.ZERO, null, 10)
	k.rubble(Vector3(0, 0, -6), 9.0, 26, stone, 1.2)
	k.belt("trees", 26, 14, 40, 5, 175, Vector2(1.8, 3.0))
	k.belt("grass", 14, 5, 13, 0, 360, Vector2(1.4, 2.2))
	k.dino("ankylo", k.on(.8, 0), -140, {"gear": GEAR[3], "long": 10.0, "t": .2})
	k.beam(Vector3(-2, 22, -14), Vector3(1, 0, -4), 2.0, 4.0, Color(.9, 1, .6, .05))
	k.look(Vector3(-2.4, 1.2, 12), Vector3(.8, 2.2, 0), 40, .74, .57)

func s_boss_ossara_5(k: Kit) -> void:  # Nightclaw hunts beside a pack that is gone.
	k.land("volcano", 8.0)
	k.air(_sky(NIGHT, {"top": "160a1e", "mid": "54162a", "low": "e2502a", "cloud": "7a2430", "fog": "8a2c28", "stars": .3, "ambient": "8a5a78", "fill": .6, "sun": Vector3(-34, 40, 0), "sun_color": "ffb088", "sun_power": 1.1, "rim": "ff6a2a", "rim_power": 1.4, "orb": "ff9a5a", "orb_size": .0001}))
	k.ridge(200, 60, "3a1420", 1.3)
	k.belt("rock", 12, 12, 34, 0, 180, Vector2(2.0, 3.6))
	k.belt("trees", 14, 16, 44, 0, 180, Vector2(1.8, 2.8))
	k.sea(.0, ["e0400f", "ff8a22", "ffe08a"], 2.5, .9, Vector3(0, .1, -24), Vector2(70, 12))
	var ghost := k.clear_mat(Color(.45, .62, 1.0, .34))
	for i in 5:
		k.dino("raptor", k.on([-5.4, -2.6, 5.6, 7.4, 3.6][i], [-3, -7, -5.5, -1.2, -9][i]), -132 + i * 3, {"flat": ghost, "clip": "walk", "t": .1 + i * .02, "long": 6.2})
	k.dino("raptor", k.on(.8, .6), -135, {"gear": GEAR[4], "clip": "idle", "t": .3, "long": 7.0, "bones": {"neck_1": Vector3(0, 0, -22), "head": Vector3(0, 0, -12)}})
	k.specks(90, Vector3(-14, 0, -20), Vector3(14, 11, 8), .08, "ff8a3a", 3.0)
	k.look(Vector3(-2, 1.0, 10.6), Vector3(.8, 1.9, 0), 40, .72, .57)

func s_boss_ossara_6(k: Kit) -> void:  # Venomancer can't stop making acid.
	k.land("mushroom", 7.0)
	k.air(_sky(NIGHT, {"top": "140f38", "mid": "3a2470", "low": "8a4aa8", "fog": "5a3490", "ambient": "8a78d0", "fill": .65, "sun": Vector3(-44, 40, 0), "sun_color": "d9c0ff", "sun_power": 1.0, "rim": "7dff4a", "rim_power": .9}))
	k.ridge(200, 26, "3c2468", 1.0)
	k.belt("trees", 24, 13, 42, 5, 175, Vector2(2.0, 3.6))
	k.belt("rock", 5, 12, 20, 0, 180, Vector2(1.6, 2.2))
	k.pool(k.on(-1, 1.8, .06), Vector2(4.6, 2.3), ["3f9a18", "7fe02a", "e8ff9a"], .4, ["2f2a55", "433b73", "5c5296"])
	k.pool(k.on(8, -6, .06), Vector2(4.4, 2.2), ["3f9a18", "7fe02a", "e8ff9a"], .4, ["2f2a55", "433b73", "5c5296"])
	k.lamp(Vector3(-1, 1.6, 2.2), "8dff4a", 3.0, 11.0)
	k.dino("dilo", k.on(1.4, -1.2), -138, {"gear": GEAR[5], "clip": "attack", "t": .4, "long": 8.4})
	for i in 16:
		k.ball(Vector3.ONE * k.rng.randf_range(.12, .42), Vector3(-3.2 + i * .1 + k.rng.randf_range(-1.2, 1.2), 1.0 + k.rng.randf() * 3.0, 2.0 + k.rng.randf_range(-.8, .8)), k.light_mat("8dff3a", 1.5))
	k.specks(140, Vector3(-14, 0, -20), Vector3(14, 10, 8), .07, "e0a0ff", 2.0)
	k.look(Vector3(-2.2, 1.2, 11.5), Vector3(1.2, 2.3, 0), 40, .74, .55)

func s_boss_ossara_7(k: Kit) -> void:  # Tyrant Zero.
	k.land("scrap", 6.0, ["2c2a36", "383541", "4e4448"])
	k.air(_sky(DUSK, {"top": "120a18", "mid": "4e1424", "low": "d8402a", "cloud": "6e1c2a", "fog": "7a2228", "ambient": "7a5a80", "fill": .55, "orb": "ff7a4a", "orb_dir": Vector3(.22, .16, -1), "orb_size": .13, "sun": Vector3(-30, 40, 0), "sun_color": "ffc0a0", "sun_power": 1.3, "rim": "ff3a22", "rim_power": 2.0}))
	k.ridge(200, 34, "4a1826", 1.6)
	k.belt("trees", 16, 18, 50, 5, 175, Vector2(2.6, 4.2))
	k.belt("rock", 14, 11, 30, 0, 180, Vector2(2.0, 3.4))
	for id in ["raptor", "trike", "pachy"]:
		k.bones(id, k.on({"raptor": -5.5, "trike": 9.5, "pachy": 4.5}[id], {"raptor": 2.5, "trike": 2.0, "pachy": 4.6}[id]), {"raptor": 30, "trike": 200, "pachy": 150}[id])
	k.dino("trex", k.on(1.0, -2), -140, {"gear": GEAR[6], "clip": "attack", "t": .4, "long": 16.0})
	k.specks(120, Vector3(-16, 0, -20), Vector3(16, 14, 9), .1, "ff6a2a", 3.0)
	k.look(Vector3(-3.4, 1.1, 15), Vector3(1.0, 4.3, 0), 44, .72, .55)

func s_boss_gondra_1(k: Kit) -> void:  # Ironhorn, with flowers on his horns.
	k.land("meadow", 7.0, ["6d8f3a", "86a848", "a2c05a"])
	k.air(_sky(DAWN, {"top": "4a86c4", "mid": "f0c89a", "low": "ffe6b0", "cloud": "fff0dc", "fog": "f0d8a8", "ambient": "b0acd0", "sun": Vector3(-32, 42, 0)}))
	k.ridge(240, 26, "c4b08a", .8, 0, 180, .1)
	k.grass(4500, Vector2(-26, -34), Vector2(28, -6), 1.1, ["b98f35", "dcb54e", "f0d27a"])
	_barn(k, k.on(17, -34), -120)
	k.belt("trees", 14, 40, 60, 10, 170, Vector2(2.0, 3.0))
	k.fence([Vector3(-24, 0, -5), Vector3(24, 0, -5.4)], .1)
	var petals := ["ff7a9a", "ffd24a", "fff2e0", "b78aff", "ff9a4a"]
	for i in 260:
		var p := k.on(k.rng.randf_range(-12, 12), k.rng.randf_range(-4.5, 8), .16)
		_flower(k, p, petals[i % 5], k.rng.randf_range(.07, .12), null)
	var f := k.dino("trike", k.on(1.4, -.6), -142, {"gear": GEAR[0], "look": "Ironhorn", "long": 12.5, "t": .35})
	k.fix(f, "head", func(g: Node3D) -> void:
		for s in [-1, 1]:
			for i in 9:
				var a := TAU * i / 9.0
				_flower(k, Vector3(1.4, .42 + cos(a) * .34, s * .62 + sin(a) * .36), petals[(i + s) % 5], .15, g))
	k.look(Vector3(-2.4, 1.4, 13.5), Vector3(1, 2.7, 0), 40, .73, .57)

func _flower(k: Kit, at: Vector3, color: String, r: float, parent: Node3D) -> void:
	for q in 5:
		var a := TAU * q / 5.0
		k.ball(Vector3(r, r * .5, r), at + Vector3(cos(a), 0, sin(a)) * r * .75, k.light_mat(color, .0) if false else _tone(k, color), parent)
	k.ball(Vector3.ONE * r * .8, at + Vector3(0, r * .15, 0), _tone(k, "f6b62a"), parent)

var _tones := {}
func _tone(k: Kit, color: String) -> Material:
	if not _tones.has(color):
		_tones[color] = k.paint([color, color, color])
	return _tones[color]

func s_boss_gondra_2(k: Kit) -> void:  # Razorback under three flags, none of them hers.
	k.land("desert", 9.0)
	k.air(_sky(DUSK, {"top": "3a4a8a", "mid": "e88a5a", "low": "ffd08a", "cloud": "ffb27a", "fog": "e8a470", "ambient": "9a8cc0", "fill": .6, "sun": Vector3(-30, 42, 0), "orb_dir": Vector3(-.2, .14, -1), "orb_size": .07}))
	k.ridge(230, 46, "c87a58", .8, 0, 180, .06)
	k.ridge(160, 24, "a65c42", 1.6, 0, 180, .06)
	k.belt("trees", 10, 16, 48, 0, 180, Vector2(1.6, 2.6))
	k.flag(k.on(-5.5, -7), 8.5, Color("c2413a"), 1.3)
	k.flag(k.on(3.5, -10), 10.5, Color("3f7ac4"), 1.4)
	k.flag(k.on(10.5, -7), 8.5, Color("dfb23a"), 1.3)
	k.rubble(Vector3(1, 0, -3), 9.0, 14, ["96492f", "b85f3a", "d27a4a"], .8)
	k.bones("raptor", k.on(-4.5, 3.4), 40)
	k.dino("stego", k.on(1.6, -.6), -144, {"gear": GEAR[1], "long": 12.0, "t": .5, "clip": "walk"})
	k.look(Vector3(-2.4, 1.2, 13.5), Vector3(1.4, 2.8, 0), 40, .73, .57)

func s_boss_gondra_3(k: Kit) -> void:  # Old Undertow: every part replaced but one tooth.
	k.level = -3.0
	k.land("frozen", 10.0)
	k.air(_sky(DAY, {"top": "3c5a78", "mid": "88aabc", "low": "d8e6e4", "fog": "b4cbd2", "fog_from": 12.0, "fog_to": 80.0, "clouds": .8, "cloud": "e6eef0", "ambient": "90a8c8", "sun": Vector3(-40, 40, 0), "sun_power": 1.1, "sun_color": "e6f0ff", "rim": "60e8ff", "rim_power": .8}))
	k.ridge(200, 44, "9ab4c2", 1.0)
	k.sea(0, ["1c4a5e", "2f6c80", "cfeaec"], 2.6)
	for i in 16:
		k.cyl(k.rng.randf_range(1, 2.6), k.rng.randf_range(.8, 2.0), .6, Vector3(k.rng.randf_range(-16, 18), .0, k.rng.randf_range(-26, 6)), k.paint(["8fc0e4", "bfe0f4", "ecf8ff"], 1.2), Vector3(4, i * 40, 3), null, 6)
	k.dino("spino", Vector3(2.4, 0, -3), -140, {"gear": {"shredder": 1, "armour": 1, "flesh": 2}, "clip": "idle", "t": .4, "long": 19.0, "down": 3.0, "bones": {"jaw": Vector3(0, 0, -5)}})
	for i in 8:
		k.ball(Vector3(2.6, .5, 1.6) * k.rng.randf_range(.5, 1.1), Vector3(-1 + i * 1.1, .02, .4 + sin(i * 2.0) * .8), k.paint(["cfeaec", "eafafa"], .8))
	k.specks(150, Vector3(-20, 0, -30), Vector3(20, 14, 9), .09, "ffffff", .9)
	k.look(Vector3(-3.4, 1.5, 15), Vector3(2.4, 3.3, -1), 43, .72, .55)

func s_boss_gondra_4(k: Kit) -> void:  # The Whisper: one too many.
	k.land("jungle", 5.0, ["122a2a", "173632", "1f463c"])
	k.air(_sky(NIGHT, {"top": "050b18", "mid": "0f2434", "low": "22505a", "fog": "123038", "fog_from": 8.0, "fog_to": 50.0, "ambient": "4a7a98", "fill": .45, "sun": Vector3(-50, 150, 0), "sun_color": "9ad4ff", "sun_power": .9, "clouds": .3}))
	k.belt("trees", 34, 11, 34, 0, 180, Vector2(1.9, 3.2))
	k.belt("grass", 16, 3.5, 11, 0, 360, Vector2(1.6, 2.4))
	k.dino("raptor", k.on(1.2, -2.0), -118, {"gear": {"laser": 1, "implant": 1}, "clip": "walk", "t": .05, "long": 6.4, "tint": Color(.45, .5, .62), "bones": {"neck_1": Vector3(0, 18, 0), "head": Vector3(0, 14, 0)}})
	# Your own herd asleep by a lantern, unaware.
	k.dino("trike", k.on(8.4, -7.5), 160, {"down": 1.5, "t": .2})
	k.dino("raptor", k.on(5.6, -8), 20, {"down": 1.1, "t": .6})
	k.box(Vector3(.8, .7, .8), k.on(6.6, -4.8, .3), k.wood())
	k.lantern(k.on(6.6, -4.8, .85), null, 4.0)
	k.lamp(k.on(.0, 1.2, 1.4), "ff5a4a", 1.6, 6.0)
	k.look(Vector3(-1.8, 1.0, 8.6), Vector3(1.0, 1.7, -1), 40, .7, .55)

func s_boss_gondra_5(k: Kit) -> void:  # Wrecking Ball is having a lovely time.
	k.land("volcano", 8.0)
	k.air(_sky(DUSK, {"top": "2a1430", "mid": "94303a", "low": "ff8a3a", "cloud": "b84a40", "fog": "b0503a", "ambient": "8a6a90", "fill": .6, "sun": Vector3(-36, 44, 0), "rim": "ff7a2a", "rim_power": 1.2, "orb": "ff9a4a", "orb_size": .0001}))
	k.ridge(190, 70, "5a2430", 1.1)
	k.belt("trees", 10, 18, 44, 0, 180, Vector2(1.8, 2.8))
	var stone := ["4a4550", "625b66", "80767c"]
	k.wall(Vector3(-16, 0, -3), Vector3(-1.5, 0, -3), 6.5, stone, .25, 1.4)
	k.wall(Vector3(7.5, 0, -3), Vector3(22, 0, -3), 6.5, stone, .25, 1.4)
	for i in 46:
		var a := k.rng.randf() * TAU
		var r := k.rng.randf_range(2.2, 6.0)
		k.box(Vector3(1.2, .8, 1.1) * k.rng.randf_range(.4, 1.25), Vector3(2.6 + cos(a) * r * 1.0, 2.8 + sin(a) * r * .72, -1.5 + k.rng.randf_range(-1, 3.4)), k.paint(stone, 1.1), Vector3(k.rng.randf() * 360, k.rng.randf() * 360, 0))
	k.smoke(Vector3(-1.5, .6, -3.5), Vector3(7, 1.2, -4.4), 1.2, 1.5, ["8a6a60", "a88474", "c4a08a"], 14)
	k.dino("pachy", k.on(2.6, -.6), -132, {"gear": GEAR[4], "clip": "attack", "t": .45, "long": 8.0})
	k.lamp(k.on(.0, 2.6, 3.6), "ffc890", 3.0, 9.0)
	k.specks(80, Vector3(-14, 0, -20), Vector3(14, 12, 8), .09, "ff9a3a", 3.0)
	k.look(Vector3(-1.6, 1.0, 12), Vector3(2.4, 2.6, 0), 42, .73, .56)

func s_boss_gondra_6(k: Kit) -> void:  # Skyrender carries every egg that was ever taken.
	k.land("mushroom", 8.0)
	k.air(_sky(NIGHT, {"orb_dir": Vector3(.36, .42, -1), "orb_size": .2, "orb": "f4e4ff", "top": "120e34", "mid": "3a2a78", "low": "8a58b8", "fog": "54388c", "ambient": "8878d0", "fill": .6, "sun": Vector3(-30, 60, 0), "rim": "e8c8ff", "rim_power": 1.2, "rim_turn": Vector3(-30, 170, 0)}))
	k.ridge(200, 26, "3c2468", 1.0)
	k.belt("trees", 34, 16, 60, 5, 175, Vector2(2.0, 3.6))
	var f := k.dino("ptera", Vector3(1.6, 11.6, -3), -138, {"gear": {"rockets": 2, "shield": 2, "flesh": 1}, "clip": "walk", "t": .1, "long": 14.0, "roll": 10})
	var at := Vector3(1.8, 7.4, -3)
	for q in 4:
		k.bar(at + Vector3([-1.5, 1.5, -.9, .9][q], .5, [.5, .5, -.7, -.7][q]), at + Vector3(0, 3.6, 0), .05, k.wood(true))
	k.lathe([[0, -1.1], [.8, -.95], [1.4, -.4], [1.7, .3], [1.75, .55], [1.5, .5], [0, .1]], at, k.paint(["6a4a78", "85608e", "a87cab"], .8), null, Vector3.ZERO, Vector3.ONE, .05)
	k.straw(at + Vector3(0, .35, 0), 1.75, 120, .4)
	for i in 7:
		var a := TAU * i / 6.0
		k.egg(at + Vector3(cos(a) * .9, .2, sin(a) * .8) * (0.0 if i == 6 else 1.0) + Vector3(0, .3, 0), 1.15, Vector3(10, i * 40, 8 - i * 3))
	k.lamp(at + Vector3(-.5, 2.0, 1.5), "ffd9a0", 2.5, 7.0)
	k.specks(140, Vector3(-16, 0, -20), Vector3(16, 14, 8), .08, "e0a0ff", 2.0)
	k.look(Vector3(-3, 2.0, 17), Vector3(1.6, 9.6, -3), 50, .73, .5)

func s_boss_gondra_7(k: Kit) -> void:  # The Colossus sings to four thousand eggs.
	k.land("scrap", 0.0, ["26304a", "303c58", "3f4c68"])
	k.air(_sky(NIGHT, {"top": "050a18", "mid": "0c1c30", "low": "143444", "fog": "12384a", "fog_from": 18.0, "fog_to": 100.0, "stars": 0.0, "clouds": 0.0, "orb_size": .0001, "ambient": "6a8ac0", "fill": .55, "sun": Vector3(-55, 40, 0), "sun_color": "bfe6ff", "sun_power": .9, "rim": "2ff0dc", "rim_power": 1.1, "orb": "0c1c30"}))
	_cradle(k)
	k.dino("brachio", k.on(9, -17), -146, {"gear": GEAR[6], "long": 27.0, "t": .3, "bones": {"neck_1": Vector3(0, 0, -12), "neck_3": Vector3(0, 0, -10), "neck_5": Vector3(0, 0, -14), "head": Vector3(0, 0, -12)}})
	k.look(Vector3(-2, 3.6, 17), Vector3(4, 7.2, -10), 48, .7, .5)

# Rows and rows of nests under warm lamps, in a great dark hall.
func _cradle(k: Kit, near := -1.0, clear := []) -> void:
	for x in [-26, -13, 13, 26]:
		for z in [-14, -34, -54]:
			k.cyl(1.0, .8, 34, Vector3(x * 1.15, 16, z), k.steel(), Vector3.ZERO, null, 8)
			k.box(Vector3(.2, 20, .3), Vector3(x * 1.15, 12, z + 1.0), k.light_mat("2ff0dc", 1.0))
	var shell := [["b99a72", "f0e2c4", "faf1dc"], ["7a96a0", "bcd4d4", "e2f0ea"], ["9a7a8a", "dabcc4", "f0dce0"]]
	for row in 9:
		for col in 13:
			var p := Vector3((col - 6) * 3.3 + (row % 2) * 1.6, 0, 7 - row * 4.2)
			if p.z > -near + 6.5 or (row > 2 and absf(p.x - 9) < 4 and p.z > -24 and p.z < -10):
				continue
			if clear.any(func(c: Vector3) -> bool: return Vector2(c.x - p.x, c.y - p.z).length() < c.z):
				continue
			if row < 4:
				k.nest(p, 1.15, 5, "", .8, shell[(row + col) % 3])
			else:
				k.lathe([[1.2, 0], [1.0, .4], [.6, .25], [0, .2]], p, k.paint(["7d5c2c", "a37c3c", "c39a4e"], .5))
				for q in 4:
					k.egg(p + Vector3(cos(q * 1.6) * .45, .15, sin(q * 1.6) * .45), .85, Vector3.ZERO, shell[(row + col) % 3])
	for row in 4:
		for col in 5:
			var p := Vector3((col - 2) * 8.6, 3.0, 4 - row * 9.5)
			k.lamp(p, "ffb468", 2.6, 8.5)

func s_boss_velucia_1(k: Kit) -> void:  # Brinespit above a drowned town.
	k.level = -5.0
	k.land("meadow", 9.0)
	k.air(_sky(DUSK, {"top": "1e3a5c", "mid": "5a8a94", "low": "f0c890", "cloud": "b8a8a0", "fog": "a8b4a4", "clouds": .7, "ambient": "8aa0c0", "fill": .6, "sun": Vector3(-28, 42, 0), "sun_power": 1.3, "orb_dir": Vector3(-.5, .1, -1)}))
	k.ridge(220, 22, "6a8c94", 1.2)
	k.sea(0, ["12404e", "1f6470", "c8ece4"], 2.6)
	var g := k.group(Vector3(-4.5, 3.2, -19), 20)
	g.rotation_degrees.z = 7
	k.box(Vector3(3.6, 16, 3.6), Vector3(0, -3.5, 0), k.paint(["6a6c70", "85868a", "a2a29e"], 1.2), Vector3.ZERO, g)
	k.cyl(2.9, .05, 7.5, Vector3(0, 8.2, 0), k.paint(["2c3a48", "3c4e5c", "50646e"], .8), Vector3(0, 45, 0), g, 4)
	k.box(Vector3(1.4, 2.2, 3.7), Vector3(0, 2.8, 0), k.paint(["14181f"]), Vector3.ZERO, g)
	k.lathe([[.6, 0], [.45, .3], [.3, .8], [0, .95]], Vector3(0, 2.4, 1.6), k.paint(["8a6420", "c0922e", "e6bc52"], .4), g)
	for one in [[8, -26, 14.0], [15, -20, -20.0], [-15, -28, 8.0]]:
		var h := k.group(Vector3(one[0], -.6, one[1]), one[2])
		for s in [-1, 1]:
			k.box(Vector3(6, .25, 3.0), Vector3(0, 1.0, s * 1.15), k.paint(["6a3a30", "86503e", "a0664c"], .6), Vector3(s * 38, 0, 0), h)
		k.box(Vector3(5.6, 1.6, 3.4), Vector3(0, -.2, 0), k.paint(["7a7468", "948c7c"], 1.0), Vector3.ZERO, h)
	for i in 14:  # The pier.
		k.box(Vector3(.85, .14, 5.0), Vector3(-5 + i * .95, .95, -.6), k.wood(), Vector3(0, k.rng.randf_range(-2, 2), 0))
	for x in [-5, -1, 3, 7]:
		for z in [-2.9, 1.7]:
			k.cyl(.2, .2, 4, Vector3(x, .0, z), k.wood(true))
	k.dino("dilo", Vector3(1.8, 1.02, -.6), -140, {"gear": GEAR[0], "clip": "attack", "t": .4, "long": 8.4})
	k.look(Vector3(-2.2, 2.0, 12.5), Vector3(1.6, 3.2, 0), 42, .74, .55)

func s_boss_velucia_2(k: Kit) -> void:  # Gale Mother and the egg she hid.
	k.middle = Vector3(400, 0, 0)
	k.air(_sky(DAY, {"top": "2a78b8", "mid": "8cd0e0", "low": "fff0c8", "fog": "d8e8d8", "sun": Vector3(-38, 40, 0), "orb_dir": Vector3(-.4, .2, -1), "clouds": .6}))
	k.middle = Vector3.ZERO
	k.sea(-16, ["1a6a8a", "2f97ac", "eafaf4"], 5.0)
	var stone := k.paint(["a65c3a", "c87a4c", "e2a068"], 1.6, Vector3(.35, 1.6, .35))
	k.lathe([[5.2, -18], [4.2, -14], [3.4, -9], [3.9, -5], [3.5, -3], [5.0, -1.2], [5.6, -.3], [5.0, 0], [0, .1]], Vector3(2, 0, -2), stone, null, Vector3.ZERO, Vector3(1.1, 1, .9), .06)
	for one in [[-14, -34, 1.3, 1.0], [18, -44, 1.6, 4.0], [-30, -70, 2.0, 6.0], [34, -80, 2.2, 7.0]]:
		k.lathe([[4.2, -18], [3.2, -9], [3.7, -5], [3.3, -3], [4.8, -1.2], [5.2, -.3], [0, .3]], Vector3(one[0], one[3] - 4, one[1]), stone, null, Vector3.ZERO, Vector3(one[2], 1.2, one[2]), .06)
	k.nest(Vector3(1.0, .05, .6), 1.9, 1, "", 1.5, ["8aa4a8", "c8dcd8", "eef6f0"])
	k.dino("ptera", Vector3(2.4, 4.4, -2.2), -140, {"gear": GEAR[1], "clip": "attack", "t": .3, "long": 11.0})
	k.look(Vector3(-2.6, 3.0, 13.5), Vector3(1.8, 3.0, -1), 47, .73, .6)

func s_boss_velucia_3(k: Kit) -> void:  # Rimehorn stands watch over a graveyard.
	k.land("frozen", 7.0)
	k.air(_sky(DUSK, {"top": "2a3a68", "mid": "8a88b4", "low": "f4c8b0", "cloud": "c8b0c0", "fog": "b8b4cc", "ambient": "98a4d8", "fill": .65, "sun": Vector3(-24, 46, 0), "sun_power": 1.2, "orb_dir": Vector3(-.3, .1, -1)}))
	k.ridge(220, 40, "8c94bc", 1.1)
	k.belt("trees", 20, 28, 55, 5, 175, Vector2(2.0, 3.2))
	var stone := k.paint(["565c6c", "6e7486", "8a90a0"], .7)
	var snow := k.paint(["cfdcec", "e8f1fa"], 1.0)
	for row in 5:
		for col in 9:
			var p := Vector3((col - 4) * 3.1 + (row % 2) * 1.2 + k.rng.randf_range(-.3, .3), 0, 3.2 - row * 4.6)
			if absf(p.x - 1.6) < 4.4 and p.z > -5 and p.z < 3.5:
				continue
			var g := k.group(k.on(p.x, p.z), k.rng.randf_range(-12, 12))
			g.rotation_degrees.z = k.rng.randf_range(-8, 8)
			if (row + col) % 3 == 0:
				k.box(Vector3(.28, 2.0, .22), Vector3(0, .9, 0), stone, Vector3.ZERO, g)
				k.box(Vector3(1.1, .28, .22), Vector3(0, 1.35, 0), stone, Vector3.ZERO, g)
				k.box(Vector3(1.14, .1, .26), Vector3(0, 1.53, 0), snow, Vector3.ZERO, g)
			else:
				k.box(Vector3(1.0, 1.1, .26), Vector3(0, .5, 0), stone, Vector3.ZERO, g)
				k.cyl(.5, .5, .26, Vector3(0, 1.05, 0), stone, Vector3(90, 0, 0), g)
				k.ball(Vector3(.95, .22, .34), Vector3(0, 1.52, 0), snow, g)
	k.dino("trike", k.on(1.6, -1), -140, {"gear": GEAR[2], "long": 12.5, "t": .6, "bones": {"neck_1": Vector3(0, 0, -10), "head": Vector3(0, 0, -8)}})
	k.specks(260, Vector3(-20, 0, -30), Vector3(20, 14, 9), .09, "ffffff", .9)
	k.look(Vector3(-2.4, 1.4, 13.5), Vector3(1.2, 2.7, 0), 40, .73, .57)

func s_boss_velucia_4(k: Kit) -> void:  # Rootwall: trees have grown through him.
	k.land("jungle", 6.0)
	k.air(_sky(DAY, {"top": "2c4a5a", "mid": "6a9a94", "low": "c4dcb4", "cloud": "a8c0b4", "clouds": .8, "fog": "86ab98", "fog_from": 12.0, "fog_to": 80.0, "ambient": "88b0a8", "sun": Vector3(-48, 40, 0), "sun_power": 1.3}))
	k.belt("trees", 26, 17, 44, 5, 175, Vector2(1.8, 3.0))
	k.belt("grass", 16, 5, 13, 0, 360, Vector2(1.6, 2.6))
	k.dino("ankylo", k.on(1.6, -1), -140, {"gear": GEAR[3], "long": 13.0, "down": 1.1, "t": .1, "tint": Color(.72, .9, .7)})
	k.tile("trees", 3.4, -2.6, 1.7, 40, "", -.9)
	for i in 9:  # Roots over his flanks.
		var x := -1.4 + i * .8
		k.path([Vector3(3.2 - i * .1, 2.9, -2.4), Vector3(x + .9, 2.75, -1.2), Vector3(x + .5, 2.35, -.1), Vector3(x + .3, 1.7, .9), Vector3(x + .1 * (i % 3), .9, 1.5), Vector3(x - .3, .2, 1.9 + (i % 2) * .4), Vector3(x - .9, -.1, 2.6)], .15, k.paint(["3a2c22", "54402e", "6e563c"], .5), null, .6)
	k.belt("rock", 6, 8, 15, 0, 180, Vector2(1.4, 2.4))
	k.look(Vector3(-2.6, 1.4, 14), Vector3(1.6, 2.9, 0), 41, .73, .57)

func s_boss_velucia_5(k: Kit) -> void:  # Cinderclaw has been killed eleven times.
	k.land("volcano", 7.0)
	k.air(_sky(NIGHT, {"top": "120810", "mid": "3e1220", "low": "c8401e", "cloud": "5a1c24", "fog": "6e2420", "stars": .2, "ambient": "8a6078", "fill": .6, "sun": Vector3(-36, 40, 0), "sun_color": "ffb890", "sun_power": 1.1, "rim": "ff5a1a", "rim_power": 1.8, "orb": "a83418", "orb_size": .0001}))
	k.ridge(190, 50, "2e0f1a", 1.3)
	k.belt("rock", 8, 13, 34, 0, 180, Vector2(1.8, 3.0))
	k.belt("trees", 12, 15, 44, 0, 180, Vector2(1.8, 2.8))
	for i in 11:
		k.bones("raptor", k.on([-7.5, -4.4, -1.6, 4.2, 6.4, 8.5, -6, -2.4, 6.8, 10.4, -9.5][i], [-2.5, 1.2, 3.6, 3.0, .2, -3, -6, -5, -6.5, 1.5, 2.5][i], .05), i * 67.0, 5.4)
	k.dino("raptor", k.on(1.4, -.6), -136, {"gear": GEAR[4], "clip": "attack", "t": .3, "long": 7.4, "tint": Color(1.0, .74, .62)})
	k.lamp(k.on(1.4, 2.2, .8), "ff6a22", 3.0, 8.0)
	k.specks(170, Vector3(-14, 0, -20), Vector3(14, 11, 8), .09, "ff7a2a", 3.0)
	k.look(Vector3(-1.8, 1.4, 11), Vector3(1.4, 2.1, 0), 41, .73, .56)

func s_boss_velucia_6(k: Kit) -> void:  # Thunderhead feels nothing at all.
	k.land("mushroom", 7.0, ["4a2c5c", "603a74", "7c5090"])
	k.air(_sky(NIGHT, {"top": "100c2c", "mid": "3c2a70", "low": "c466a8", "cloud": "6a4a98", "clouds": .85, "fog": "7c4a94", "stars": 0.0, "ambient": "9080d0", "fill": .6, "sun": Vector3(-38, 40, 0), "sun_color": "e0d0ff", "sun_power": 1.1, "rim": "ff8ae0", "rim_power": 1.2, "orb": "8a4ab0", "orb_size": .0001}))
	k.belt("trees", 26, 16, 46, 5, 175, Vector2(2.2, 4.0))
	k.belt("rock", 6, 12, 22, 0, 180, Vector2(1.8, 2.8))
	k.bolt(Vector3(13, 26, -13), Vector3(8.4, 0, -11), .2)
	k.bolt(Vector3(-13, 34, -26), Vector3(-6, 0, -24), .2)
	k.dino("trex", k.on(1.4, -2), -140, {"gear": GEAR[6], "clip": "idle", "t": .5, "long": 16.0})
	k.specks(140, Vector3(-16, 0, -20), Vector3(16, 14, 9), .09, "ffa0e8", 2.0)
	k.look(Vector3(-3.4, 1.1, 15), Vector3(1.2, 4.2, 0), 44, .72, .55)

func s_boss_velucia_7(k: Kit) -> void:  # Leviathan, with Mother living inside him.
	k.air(_sky(NIGHT, {"top": "030814", "mid": "081a28", "low": "0e2c3a", "fog": "0c2f3c", "fog_from": 12.0, "fog_to": 70.0, "stars": 0.0, "clouds": 0.0, "orb_size": .0001, "orb": "081a28", "ambient": "5a86b0", "fill": .5, "sun": Vector3(-60, 40, 0), "sun_color": "bfe6ff", "sun_power": .8, "rim": "2ff0dc", "rim_power": 1.6}))
	k.sea(0, ["0b3340", "135462", "7fe8dc"], 2.0)
	for i in 7:
		k.cyl(1.1, 1.0, 40, Vector3(-24 + i * 9, 14, -22 - (i % 2) * 9), k.steel(), Vector3.ZERO, null, 8)
	k.box(Vector3(120, 44, 1), Vector3(0, 14, -40), k.steel())
	for i in 5:
		k.screen(5.6, 3.6, Vector3(-18 + i * 9.4, 9 + (i % 2) * 3, -20), Vector3(0, 0, (i - 2) * 2), null, {"kind": 0, "power": .9})
		k.path([Vector3(-18 + i * 9.4, 26, -20), Vector3(-18 + i * 9.4 + 1, 12, -19)], .15, k.steel())
	var f := k.dino("spino", Vector3(3, 0, -3), -140, {"gear": GEAR[6], "clip": "attack", "t": .3, "long": 21.0, "down": 1.6})
	k.fix(f, "chest", func(g: Node3D) -> void:
		k.ball(Vector3.ONE * 1.5, Vector3(.3, -.6, 0), k.light_mat("8ffff0", 3.0), g))
	k.lamp(Vector3(-.6, 3.5, 3.0), "2ff0dc", 6.0, 14.0)
	for i in 9:
		k.ball(Vector3(2.8, .5, 1.6) * k.rng.randf_range(.5, 1.1), Vector3(-1 + i * 1.0, .02, .6 + sin(i * 2.0) * .9), k.paint(["5cc0bc", "a4f0e8"], .8))
	for x in [-6.0, 11.0]:  # Water pouring in.
		k.cyl(.9, .5, 26, Vector3(x, 12, -12), k.paint(["7fd8d8", "c8fbf4", "4fa8b0"], 1.0, Vector3(2, .15, 2)))
	k.look(Vector3(-3.6, 2.2, 17), Vector3(2.6, 4.6, -1), 44, .72, .55)
