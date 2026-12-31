extends "res://shots_boss.gd"
# The mystery stops, one for each in mystery.gd.
func names() -> Array:
	return ["wreck", "clinic", "stray", "storm", "tar", "oracle", "springs", "toll", "races", "spores", "deserters", "bunker"].map(func(n): return "mystery_" + n)

func s_mystery_wreck(k: Kit) -> void:  # A flyer down across the track, its hold full of straw.
	k.land("meadow", 7.0)
	k.air(_sky(DAY, {"top": "4a7cb0", "mid": "a4c4d8", "low": "f0e4c8", "fog": "d4d8cc", "sun": Vector3(-36, 44, 0), "clouds": .65}))
	k.ridge(230, 34, "94a8b8", 1.0)
	k.belt("trees", 24, 20, 50, 10, 170, Vector2(2.0, 3.2))
	k.road([Vector3(-10, 0, 12), Vector3(-3, 0, 4), Vector3(4, 0, 0), Vector3(16, 0, -8)], 3.4)
	var g := k.group(k.on(3.4, -2.6, .9), 28)
	g.rotation_degrees.z = -7
	var skin := k.steel()
	var trim := k.paint(["c07818", "e8981e", "ffb83a"], 1.4)
	k.lathe([[0, -5.6], [.5, -5.4], [1.1, -4.2], [1.65, -2], [1.75, 0], [1.75, 2.6], [1.6, 2.7], [1.55, 2.4], [1.5, 0]], Vector3(0, .6, 0), skin, g, Vector3(0, 0, 90))
	for i in 3:
		k.lathe([[1.8, 0], [1.86, .1], [1.8, .2]], Vector3(-2.2 + i * 2.1, .6, 0), trim, g, Vector3(0, 0, 90))
	k.box(Vector3(2.4, .18, 8), Vector3(1.4, 1.6, -4.6), skin, Vector3(-24, 14, 0), g)
	k.box(Vector3(2.6, .2, 3.4), Vector3(1.2, .4, 3.0), skin, Vector3(34, -12, 0), g)
	k.box(Vector3(1.6, 2.6, .16), Vector3(4.4, 2.6, 0), trim, Vector3(0, 0, 24), g)
	k.lathe([[.9, 0], [1.0, .3], [.9, 1.3], [.7, 1.5]], Vector3(.6, 2.2, -5), k.rust(), g, Vector3(0, 0, 90))
	k.ball(Vector3(1.5, .8, 1.3), Vector3(4.4, 1.3, 0), k.paint(["1f4a5c", "3a7a90", "8fd4e4"], .8), g)
	# The hold's mouth is at the near end.
	k.straw(k.on(-.4, -.2), 2.3, 260, .5, ["a9803c", "cda04f", "e8c573"], .05)
	k.straw(k.on(1.0, -1.3, .5), 1.3, 120, .7, ["a9803c", "cda04f", "e8c573"], .05)
	for i in 2:
		k.ball(Vector3.ONE * .17, k.on(.72 , -1.42 + i * .42, 1.75), k.light_mat("ffd23a", 4.0))
	k.rubble(Vector3(2, 0, 2), 5.0, 14, ["323a55", "454f70", "5b678f"], .5)
	k.smoke(k.on(7, -5, 3), Vector3(12, 14, -10), .5, 1.6, ["4a4a56", "62626e", "80808a"], 22)
	k.dino("raptor", k.on(-3.4, 1.4), 25, {"t": .3, "bones": {"neck_1": Vector3(0, 0, -10)}})
	k.look(Vector3(-1.6, 1.9, 11), Vector3(2.2, 2.0, -1), 42, .74, .57)

func s_mystery_clinic(k: Kit) -> void:  # Tools from the old war, laid out in the ruins.
	k.land("jungle", 5.0, ["3a4a44", "485a50", "5c6e60"])
	k.air(_sky(DUSK, {"top": "1e2e48", "mid": "50707c", "low": "c8d4a4", "cloud": "7a9494", "fog": "7a9a90", "fog_from": 12.0, "fog_to": 70.0, "ambient": "8aa4b8", "fill": .55, "sun": Vector3(-44, 40, 0), "sun_power": .9, "orb_size": .0001, "orb": "c8d4a4"}))
	k.belt("trees", 22, 16, 40, 10, 170, Vector2(1.8, 2.8))
	var stone := ["626a72", "7c858c", "9aa2a4"]
	k.wall(Vector3(-8, 0, -6), Vector3(13, 0, -6), 6.0, stone, .5)
	k.box(Vector3(18, .3, 11), Vector3(3, .02, -1), k.paint(["7a8288", "949ca0", "aeb4b4"], 1.4))
	# The table.
	k.box(Vector3(5.6, .25, 2.2), Vector3(3, 1.25, -1.2), k.steel(false))
	k.box(Vector3(5.3, 1.1, 1.9), Vector3(3, .6, -1.2), k.steel())
	for x in [.9, 5.1]:
		k.box(Vector3(.3, .1, 2.5), Vector3(x, 1.42, -1.2), k.paint(["5a3a2a", "744c36"]))
	k.path([Vector3(6.4, 0, -3.2), Vector3(6.2, 4.6, -3.0), Vector3(3.6, 5.2, -1.5)], .12, k.steel(false))
	k.lathe([[1.1, 0], [.9, .35], [.3, .5]], Vector3(3.4, 4.6, -1.4), k.steel(false))
	k.ball(Vector3(1.7, .3, 1.7), Vector3(3.4, 4.6, -1.4), k.light_mat("e8fff4", 2.4))
	k.lamp(Vector3(3.2, 4.0, -1.0), "d8fff0", 5.0, 9.0, true)
	k.beam(Vector3(3.4, 4.6, -1.4), Vector3(3.1, 1.3, -1.2), .8, 2.3, Color(.8, 1, .92, .10))
	# A tray of tools, jars, and half a mechanical leg.
	k.box(Vector3(1.5, .1, .9), Vector3(.0, 1.15, .9), k.steel(false))
	k.cyl(.06, .06, 1.1, Vector3(.0, .6, .9), k.steel())
	for i in 5:
		k.box(Vector3(.06, .05, .6), Vector3(-.5 + i * .24, 1.23, .9), k.paint(["d0d8e0", "eef4f8"]), Vector3(0, i * 7 - 14, 0))
	for i in 4:
		k.cyl(.3, .3, .8, Vector3(6.6 + i * .8, 1.7, -4.4), k.light_mat(["7dffb0", "ffcf5a", "7dffb0", "ff8a8a"][i], .7))
		k.cyl(.32, .32, .1, Vector3(6.6 + i * .8, 2.15, -4.4), k.steel())
	k.box(Vector3(3.6, .15, .9), Vector3(7.8, 1.25, -4.4), k.wood())
	k.box(Vector3(.2, 1.3, .8), Vector3(6.4, .6, -4.4), k.wood())
	k.box(Vector3(.2, 1.3, .8), Vector3(9.2, .6, -4.4), k.wood())
	k.dino("dilo", Vector3(3.0, 1.35, -1.2), -164, {"long": 5.4, "gear": {"flesh": 1}, "down": 1.05, "t": .3})
	k.look(Vector3(-.4, 2.6, 10), Vector3(3.2, 2.4, -1), 42, .73, .57)

func s_mystery_stray(k: Kit) -> void:  # Don't look at it. You looked at it.
	k.land("meadow", 6.0, ["6a7a3c", "808f46", "9aa858"])
	k.air(_sky(DUSK, {"top": "4a6cae", "mid": "f0b48c", "low": "ffe2a4", "cloud": "ffd8bc", "fog": "eec49a", "orb_dir": Vector3(-.4, .12, -1), "sun": Vector3(-28, 44, 0), "fill": .68, "ambient": "a8a0d0"}))
	k.ridge(230, 30, "b48a94", 1.0)
	k.belt("trees", 20, 26, 55, 10, 170, Vector2(2.0, 3.0))
	k.road([Vector3(-1.5, 0, 6), Vector3(.0, 0, 2.4), Vector3(.8, 0, -1), Vector3(4, 0, -8), Vector3(1, 0, -22), Vector3(9, 0, -48)], 2.2)
	k.belt("grass", 9, 2.2, 6, -30, 210, Vector2(.5, .8))
	var f := k.dino("compy", k.on(.6, .4), -118, {"long": 1.9, "t": .3, "bones": {"neck_2": Vector3(0, 10, 0), "head": Vector3(14, 8, -8)}})
	k.fix(f, "neck_1", func(g: Node3D) -> void:
		var t := TorusMesh.new()
		t.inner_radius = .042
		t.outer_radius = .07
		k.put(t, k.paint(["5a4a2c", "766038"], .2), Vector3(.02, .01, 0), Vector3(0, 0, -52), Vector3(1, 1.7, 1), g)
		k.cyl(.036, .036, .014, Vector3(.085, -.055, .015), k.paint(["8a8a80", "b4b4a6"], .1), Vector3(0, 0, 60), g))
	for i in 5:
		k.box(Vector3(.06, .035, .04), k.on(-.12 + (i % 3) * .08, 1.05 + i * .03, .03), k.paint(["a8743a", "d09a54", "e8c07c"], .1), Vector3(i * 30, i * 70, 0))
	k.look(Vector3(-.2, .55, 3.1), Vector3(.5, .5, .3), 38, .73, .56)

func s_mystery_storm(k: Kit) -> void:  # The old towers howl, and there is a cellar.
	k.land("meadow", 8.0, ["34364e", "40445a", "545a6a"])
	k.air(_sky(NIGHT, {"top": "180c38", "mid": "4a2488", "low": "a45ad0", "cloud": "7a48b8", "clouds": .9, "stars": 0.0, "fog": "5c3a90", "orb": "9a5ad0", "orb_size": .0001, "ambient": "8a7cd0", "fill": .55, "sun": Vector3(-40, 40, 0), "sun_color": "d8c8ff", "sun_power": .9, "rim": "c89aff", "rim_power": 1.1}))
	k.ridge(220, 30, "2e1c58", 1.0)
	for one in [[9, -22, 20], [-5, -34, 22], [22, -42, 24]]:
		var p := k.on(one[0], one[1])
		k.tower(p, one[2], one[0] * 13)
		k.bolt(p + Vector3(k.rng.randf_range(-6, 6), one[2] + 24, -4), p + Vector3(0, one[2] + 1.8, 0), .3)
	k.belt("trees", 14, 24, 50, 10, 170, Vector2(2.0, 3.0))
	# The cellar: a mound, two doors flung open and a warm light.
	k.ball(Vector3(9, 4.4, 7), k.on(5.4, -4, -.3), k.paint(["34463c", "415646", "566c54"], 1.6))
	var g := k.group(k.on(3.4, -.6), -104)
	k.box(Vector3(.4, 2.5, 3.2), Vector3(0, 1.0, 0), k.paint(["5a5a68", "72727e", "8c8c94"], .8), Vector3.ZERO, g)
	k.box(Vector3(.2, 1.9, 2.0), Vector3(.18, .85, 0), k.light_mat("ffb050", 1.6), Vector3.ZERO, g)
	for s in [-1, 1]:
		k.box(Vector3(.12, 2.0, 1.1), Vector3(.6, .9, s * 1.45), k.wood(), Vector3(0, s * 62, 0), g)
	k.lamp(k.on(2.6, 1.6, 1.3), "ffb050", 5.0, 8.0)
	k.dino("ptera", Vector3(1.5, 6.0, -4), -150, {"clip": "attack", "t": .6, "roll": -22, "long": 7.5})
	k.dino("raptor", k.on(.6, 1.6), 8, {"clip": "walk", "t": .3})
	var rain := k.clear_mat(Color(.8, .8, 1, .32))
	for i in 170:
		var p := Vector3(k.rng.randf_range(-12, 14), k.rng.randf_range(0, 11), k.rng.randf_range(-12, 8))
		k.bar(p, p + Vector3(-.35, -1.1, 0), .012, rain)
	k.look(Vector3(-1.2, 1.7, 11), Vector3(3.0, 3.2, -1), 44, .74, .57)

func s_mystery_tar(k: Kit) -> void:  # Still in formation.
	k.level = -.6
	k.land("scrap", 5.0, ["4a3e34", "5e4e3e", "78644c"])
	k.middle = Vector3.ZERO
	k.air(_sky(DUSK, {"top": "3c3a5a", "mid": "a87a6a", "low": "f0c078", "cloud": "c89878", "fog": "b88c68", "fog_from": 10.0, "fog_to": 70.0, "ambient": "9088a8", "fill": .55, "sun": Vector3(-28, 44, 0), "sun_power": 1.2, "orb_dir": Vector3(-.3, .13, -1), "orb_size": .07}))
	k.ridge(220, 28, "8a685c", .9)
	k.sea(0, ["121016", "1e1a22", "4a4048"], 3.4, 0.0, Vector3(0, 0, -18), Vector2(160, 62))
	var husk := Color(.8, .72, .62)
	var gear := {"laser": 2, "armour": 2}
	for row in 4:
		for col in 4:
			var id: String = ["trike", "pachy", "stego", "raptor"][row]
			k.dino(id, Vector3(-3.4 + col * 5.4 - row * 1.1, 0, -3.5 - row * 7.5), -126, {"gear": gear, "tint": husk, "down": [1.7, 1.0, 1.9, 1.0][row] + (col * 7 % 3) * .16, "t": .5, "roll": [3, -4, 2, 5][col], "bones": {} if id != "pachy" else {"neck_01": Vector3(0, 0, -12)}})
	k.dino("brachio", Vector3(15, 0, -40), -130, {"gear": gear, "tint": husk, "down": 5.0, "t": .5})
	for i in 16:
		k.ball(Vector3(1, .45, 1) * k.rng.randf_range(.3, .9), Vector3(k.rng.randf_range(-8, 11), .02, k.rng.randf_range(-10, 5)), k.paint(["1e1a22", "3a323c", "5c505c"], .5))
	k.look(Vector3(-2.6, 5.6, 12), Vector3(2.4, 1.2, -8), 42, .72, .56)

func s_mystery_oracle(k: Kit) -> void:  # It hums, and it says please.
	k.land("scrap", 0.0, ["34323c", "423f48", "565058"])
	k.air(_sky(NIGHT, {"top": "0a0a12", "mid": "14131e", "low": "24202a", "fog": "2a2228", "fog_from": 9.0, "fog_to": 34.0, "stars": 0.0, "clouds": 0.0, "orb": "14131e", "orb_size": .0001, "ambient": "8480a4", "fill": .5, "sun": Vector3(-52, 38, 0), "sun_color": "ffe0b8", "sun_power": .8, "rim": "ffb84a", "rim_power": .6}))
	k.box(Vector3(50, 16, 1), Vector3(0, 7, -9.5), k.paint(["4a4850", "5a5860", "6c6a70"], 2.0))
	for i in 6:
		k.box(Vector3(1.0, 16, 1.4), Vector3(-15 + i * 6, 7, -8.8), k.paint(["3a3840", "4a4850", "5a5860"], 2.0))
	var g := k.machine(Vector3(3.2, 0, -6), -96, 1.3)
	k.screen(2.7, 2.0, Vector3(.24, 2.75, 0), Vector3(0, 90, 0), g, {"kind": 2, "power": 1.5, "color": "ffb84a"})
	k.lamp(Vector3(2.8, 3.4, -2.8), "ffb84a", 5.0, 12.0)
	for i in 6:  # Cables reaching out.
		k.path([Vector3(1.0 + i * .8, .6, -4.6), Vector3(.2 + i * 1.0, .12, -2.4 + i % 2), Vector3(-.8 + i * 1.3, .1, .2 + (i % 3) * .7)], .07, k.paint(["1c1a22", "2c2a34"], .5))
		k.ball(Vector3.ONE * .2, Vector3(-.8 + i * 1.3, .14, .2 + (i % 3) * .7), k.light_mat("ffb84a", 2.5))
	k.dino("stego", k.on(7.4, -.6), 160, {"long": 6.0, "t": .4})
	k.dino("compy", k.on(.6, 1.4), 60, {"long": 1.2, "t": .3})
	k.rubble(Vector3(0, 0, -5), 9.0, 12, ["4a4850", "5a5860", "6c6a70"], .5)
	k.look(Vector3(-.2, 2.2, 9.4), Vector3(3.4, 2.4, -3), 42, .73, .56)

func s_mystery_springs(k: Kit) -> void:  # No guns, no wires, no orders.
	k.land("frozen", 7.0, ["6a7a70", "80907c", "9cab90"])
	k.air(_sky(DUSK, {"top": "3c5ca0", "mid": "e0a8b0", "low": "ffe4b8", "cloud": "ffd4d0", "fog": "e4c4bc", "fog_from": 14.0, "fog_to": 90.0, "orb_dir": Vector3(-.4, .14, -1), "sun": Vector3(-30, 44, 0), "fill": .7, "ambient": "b0a8d8"}))
	k.ridge(230, 60, "a48ca8", 1.1)
	k.belt("trees", 18, 26, 50, 10, 170, Vector2(2.0, 3.0), "meadow")
	var rim := ["6c645e", "88807a", "a89e94"]
	var blue := ["1f8a9c", "3cb8c0", "d8fff4"]
	k.pool(k.on(3.4, -2.4, .34), Vector2(6.2, 3.4), blue, .15, rim)
	k.pool(k.on(-6.5, -8, .5), Vector2(4.0, 2.2), blue, .15, rim)
	k.pool(k.on(13, -12, .5), Vector2(4.6, 2.4), blue, .15, rim)
	k.dino("trike", Vector3(4.0, .1, -2.9), -148, {"down": 1.9, "t": .3})
	k.dino("raptor", Vector3(.2, .1, -1.9), -40, {"down": 1.25, "t": .5, "long": 4.0})
	k.dino("compy", Vector3(7.2, .1, -1.3), 170, {"down": .15, "t": .5, "long": 1.3})
	k.dino("ankylo", Vector3(13, .1, -12), -140, {"down": 1.1, "t": .5})
	# Old hollows, still warm. One has somebody curled up in it.
	for p in [k.on(-1.2, 2.7), k.on(3.0, 3.0)]:
		k.lathe([[1.15, 0], [1.0, .28], [.78, .3], [.5, .08], [0, .05]], p, k.paint(["7c6450", "98805f", "b49c78"], .7), null, Vector3.ZERO, Vector3.ONE, .06)
	k.dino("compy", k.on(3.0, 3.0, .1), 215, {"down": .22, "long": 1.4, "t": .2, "bones": {"neck_1": Vector3(0, 40, -20), "neck_3": Vector3(0, 40, -14), "tail_2": Vector3(0, 40, 0), "tail_4": Vector3(0, 50, 0)}})
	var steam := k.clear_mat(Color(1, 1, 1, .055), false)
	for i in 70:
		var c: Vector3 = [Vector3(3.4, 0, -3), Vector3(-6.5, 0, -8), Vector3(13, 0, -12)][i % 3]
		k.ball(Vector3(1.6, 1.1, 1) * k.rng.randf_range(.8, 2.2), c + Vector3(k.rng.randf_range(-4, 4), k.rng.randf_range(.6, 6), k.rng.randf_range(-2, 1)), steam)
	k.look(Vector3(-.6, 5.0, 11.5), Vector3(3, 1.0, -1.0), 43, .73, .52)

func s_mystery_toll(k: Kit) -> void:  # Armour from beasts that died at their posts.
	k.land("desert", 5.0)
	k.air(_sky(DAY, {"top": "3a78b4", "mid": "9cc8d8", "low": "ffe6b4", "fog": "eccf9c", "sun": Vector3(-40, 44, 0)}))
	var cliff := k.paint(["96492f", "b85f3a", "d27a4a"], 2.2, Vector3(.4, 1.8, .4))
	for s in [-1, 1]:
		for i in 5:
			k.box(Vector3(9, 17 + i * 3, 8), Vector3(3 + s * (13.0 - i * .4), 6, -3 - i * 7), cliff, Vector3(k.rng.randf_range(-4, 4), s * 12 + i * 9, s * -5))
	k.ridge(220, 40, "d0946c", .8, 0, 180, .08)
	k.road([Vector3(-4, 0, 13), Vector3(0, 0, 4), Vector3(3, 0, -4), Vector3(3, 0, -40)], 4.4, ["a8683e", "be7e4c", "d29860"])
	var colors := [k.steel(), k.rust(), k.steel(false), k.paint(["c07818", "e8981e", "ffb83a"], 1.0), k.rust(), k.paint(["6a2f2a", "8c4036", "aa5444"], 1.0)]
	for i in 38:
		var x := -4.6 + (i % 13) * 1.28
		var y := .7 + (i / 13) * 1.35
		k.box(Vector3(k.rng.randf_range(1.3, 2.2), k.rng.randf_range(1.2, 1.9), .18), Vector3(x, y, -2.6 + k.rng.randf_range(-.4, .4)), colors[i % 6], Vector3(k.rng.randf_range(-16, 10), k.rng.randf_range(-12, 12), k.rng.randf_range(-20, 20)))
	for i in 9:
		k.bar(Vector3(-4.4 + i * 1.9, 0, -1.6), Vector3(-4.9 + i * 1.9, 4.9 + (i % 3) * .5, -3.0), .13, k.wood(true))
		k.bar(Vector3(-3.9 + i * 1.7, 0, -2.2), Vector3(-4.3 + i * 1.7, 2.2, -.4), .1, k.wood())
	# The toll box, and the sign.
	k.box(Vector3(3.2, 1.1, .12), Vector3(3.0, 5.9, -2.6), k.wood(), Vector3(0, 0, -4))
	k.words("TOLL", Vector3(3.0, 5.86, -2.5), Vector3(0, 0, -4), 1.1, "f4e4bc")
	k.crate(k.on(.4, .8), .9, 14)
	for i in 14:
		k.cyl(.11, .11, .05, k.on(.4 + k.rng.randf_range(-.3, .3), .8 + k.rng.randf_range(-.3, .3), .97), k.paint(["d89a20", "ffc83a"]))
	k.bones("trike", k.on(8.2, 1.6), 200, 6.5)
	k.dino("pachy", k.on(3.6, 1.4), 128, {"t": .3})
	k.look(Vector3(-1.4, 1.6, 11.5), Vector3(3.0, 2.9, -1), 42, .74, .56)

func s_mystery_races(k: Kit) -> void:  # FLESH ONLY.
	k.land("desert", 6.0)
	k.air(_sky(DAY, {"sun": Vector3(-42, 44, 0), "low": "ffeac0", "fog": "f4d8a8"}))
	k.ridge(230, 30, "d0946c", .8, 0, 180, .08)
	k.road([Vector3(-22, 0, 3.4), Vector3(-6, 0, 2.2), Vector3(6, 0, 1.0), Vector3(16, 0, -3), Vector3(22, 0, -14)], 8.0, ["9a5c38", "b07044", "c68656"])
	k.fence([Vector3(-22, 0, -2.6), Vector3(6, 0, -4.2), Vector3(14, 0, -8), Vector3(18, 0, -18)], .0, 1.3, k.paint(["d8d0c0", "f4eee0"]))
	var paints := [Color("d8443a"), Color("3f8ad4"), Color("f0b82a"), Color("58b04a"), Color("a45ad0")]
	for i in 8:
		k.flag(k.on(-12 + i * 3.8, -5.4 - i * .35), 5.0, paints[i % 5], .75, false)
	# The stands, empty but for hats left on the rail: a crowd of dinos watches instead.
	for row in 3:
		k.box(Vector3(26, .5, 1.6), Vector3(1, .7 + row * 1.0, -8.5 - row * 1.7), k.wood(), Vector3(0, 3, 0))
		for i in 11:
			var id: String = ["compy", "pachy", "dilo", "trike", "raptor"][(i * 3 + row) % 5]
			k.dino(id, Vector3(-10.5 + i * 2.2, .95 + row * 1.0, -8.4 - row * 1.7), -90 + k.rng.randf_range(-20, 20), {"long": 2.3 if id != "compy" else 1.5, "clip": "attack" if (i + row) % 3 == 0 else "idle"})
	for s in [-1, 1]:
		k.box(Vector3(.25, 6.6, .25), k.on(5.6 + s * 3.0, -4.6, 3.2), k.wood(true))
	k.box(Vector3(6.6, 1.6, .16), Vector3(5.6, 5.7, -4.45), k.paint(["f0e0b8", "f8ecd0"], 1.0), Vector3(0, 0, 2))
	k.words("FLESH ONLY", Vector3(5.6, 5.66, -4.34), Vector3(0, 0, 2), 1.45, "b0281e")
	var tints := [Color(1, 1, 1), Color(1.0, .78, .7), Color(.72, .84, 1.0)]
	for i in 3:
		k.dino("raptor", k.on([-.4, 4.2, 7.6][i], [2.9, .7, 3.1][i]), 176, {"clip": "walk", "t": [.1, .45, .75][i], "tint": tints[i]})
	k.smoke(k.on(5.6, 3.4, .1), k.on(13, .4, .5), .16, .5, ["c08a5c", "d8a674", "ecc49a"], 26)
	k.look(Vector3(1.2, 1.5, 12.5), Vector3(4.8, 2.5, 0), 42, .73, .57)

func s_mystery_spores(k: Kit) -> void:  # Glowing dust, and a nest somebody kept secret.
	k.land("mushroom", 7.0)
	k.air(_sky(NIGHT, {"top": "1a1450", "mid": "4a3498", "low": "c088d8", "cloud": "8a64c8", "fog": "8a64bc", "fog_from": 10.0, "fog_to": 70.0, "stars": .5, "ambient": "a090e4", "fill": .65, "sun": Vector3(-40, 44, 0), "sun_color": "f0dcff", "sun_power": 1.1, "orb": "ffe8ff", "orb_dir": Vector3(-.36, .4, -1), "orb_size": .07}))
	k.ridge(210, 28, "4c3488", 1.0)
	k.belt("trees", 34, 13, 48, 5, 175, Vector2(1.8, 3.8))
	k.belt("grass", 14, 4, 12, 0, 180, Vector2(1.4, 2.0))
	k.belt("rock", 5, 9, 18, 0, 180, Vector2(1.6, 2.4))
	k.dino("spino", k.on(7.6, -11), -150, {"t": .4})
	k.tile("trees", 5.4, .4, .75, 80)
	k.nest(k.on(1.6, 2.4), 1.3, 5, "", .8, ["7a96a0", "bcd4d4", "e2f0ea"])
	k.lamp(k.on(1.6, 2.6, 1.8), "ffe0a0", 2.5, 5.0)
	k.dino("dilo", k.on(4.0, -.8), -142, {"t": .3, "bones": {"neck_1": Vector3(0, 0, -18), "neck_3": Vector3(0, 0, -14)}})
	k.specks(420, Vector3(-14, 0, -24), Vector3(16, 11, 8), .075, "ffe27a", 2.0)
	k.specks(160, Vector3(-14, 0, -24), Vector3(16, 11, 8), .12, "ff9aea", 1.0)
	k.look(Vector3(-1.0, 1.9, 10.5), Vector3(2.8, 2.3, 0), 42, .73, .57)

func s_mystery_deserters(k: Kit) -> void:  # The post nobody was told to leave.
	k.land("frozen", 6.0)
	k.air(_sky(DUSK, {"top": "34507e", "mid": "a8a8c0", "low": "ffd8a8", "cloud": "d8ccd4", "fog": "ccc4cc", "sun": Vector3(-28, 44, 0), "fill": .68, "ambient": "a4acdc", "orb_dir": Vector3(-.4, .11, -1)}))
	k.ridge(230, 56, "94a0c0", 1.1)
	k.belt("trees", 20, 26, 55, 10, 170, Vector2(2.0, 3.2))
	var log := k.wood()
	for i in 34:
		var x := -9.6 + i * .8
		if x > 1.2 and x < 5.6:
			continue
		k.cyl(.38, .36, 5.4 + (i % 3) * .3, k.on(x, -4, 2.4), log, Vector3(0, i * 30, 0), null, 9)
		k.cyl(.36, .02, .7, k.on(x, -4, 5.45 + (i % 3) * .3), log, Vector3(0, i * 30, 0), null, 9)
	for s in [-1, 1]:  # Gates standing open.
		var g := k.group(k.on(3.4 + s * 2.3, -3.7), 90 - s * 90 + s * 52)
		k.box(Vector3(2.2, 4.4, .2), Vector3(1.1, 2.2, 0), k.wood(true), Vector3.ZERO, g)
	k.box(Vector3(5.8, .5, .6), k.on(3.4, -4, 6.0), k.wood(true))
	for x in [-6.6, 11.6]:  # Watchtowers.
		for q in 4:
			k.bar(k.on(x + [-1, 1, 1, -1][q] * 1.2, -7 + [-1, -1, 1, 1][q] * 1.2), k.on(x + [-1, 1, 1, -1][q], -7 + [-1, -1, 1, 1][q], 7.4), .16, k.wood(true))
		k.box(Vector3(3, .3, 3), k.on(x, -7, 7.2), k.wood())
		k.box(Vector3(3, 1.0, .15), k.on(x, -5.5, 7.8), k.wood())
		k.cyl(2.3, .05, 2.4, k.on(x, -7, 10.2), k.paint(["8a98b0", "c8d8e8", "eef6fc"], .8), Vector3(0, 45, 0), null, 4)
	k.flag(k.on(3.4, -4.3, 6), 4.0, Color("8a8f7c"), .9)
	# White cloths on the points of old guns, laid down in the snow.
	for i in 3:
		var p := k.on(-1.7 + i * .95, 1.4 + (i % 2) * .8)
		k.flag(p, 1.9, Color("f4f4f0"), .28)
	for i in 5:
		k.bar(k.on(.2 + i * .75, 4.2, .08), k.on(.9 + i * .75, 3.2, .1), .06, k.steel())
	k.crate(k.on(7.2, 1.8), 1.0, 20)
	k.box(Vector3(.3, .34, .1), k.on(7.0, 2.36, .55), k.paint(["d89a20", "ffc83a"]), Vector3(0, 20, 0))
	k.dino("ankylo", k.on(3.8, -1.8), -112, {"gear": {"armour": 1}, "t": .3, "long": 5.6})
	k.specks(200, Vector3(-16, 0, -24), Vector3(16, 12, 8), .08, "ffffff", 1.0)
	k.look(Vector3(-1.2, 1.9, 12), Vector3(3.2, 2.8, -1), 42, .73, .57)

func s_mystery_bunker(k: Kit) -> void:  # An egg painted on a blast door, and the word DO.
	k.land("scrap", 5.0, ["4a4e4c", "5c605a", "74746a"])
	k.air(_sky(DUSK, {"top": "2c3a58", "mid": "7c8490", "low": "e8c89c", "cloud": "a09c9c", "clouds": .75, "fog": "a89c90", "ambient": "949cc0", "fill": .6, "sun": Vector3(-34, 48, 0), "sun_power": 1.3, "orb_size": .0001, "orb": "e8c89c"}))
	k.ridge(210, 40, "6c7080", 1.1)
	k.belt("trees", 12, 24, 50, 5, 175, Vector2(2.4, 3.8))
	var wall := k.paint(["5a5e64", "70747a", "8a8e90"], 2.2)
	k.ball(Vector3(30, 17, 16), Vector3(4, -.6, -11.4), k.paint(["4c5a40", "5e6e4a", "768658"], 2.4))
	k.box(Vector3(13, 9, 4), Vector3(4, 4, -5), wall)
	for s in [-1, 1]:
		k.box(Vector3(2.4, 6.5, 7), Vector3(4 + s * 6.6, 2.6, -3.6), wall, Vector3(0, s * 24, 0))
	k.cyl(3.85, 3.85, .5, Vector3(4, 3.9, -2.9), k.paint(["c07818", "e8981e", "ffb83a"], 1.0), Vector3(90, 0, 0), null, 40)
	k.cyl(3.5, 3.5, .8, Vector3(4, 3.9, -2.8), k.steel(false), Vector3(90, 0, 0), null, 40)
	for i in 12:
		var a := TAU * i / 12.0
		k.cyl(.17, .17, .3, Vector3(4 + cos(a) * 3.05, 3.9 + sin(a) * 3.05, -2.3), k.steel(), Vector3(90, 0, 0))
	var egg_paint := k.paint(["d8d0b8", "f4eedc"], .5)
	k.lathe(Kit.EGG, Vector3(4, 2.5, -2.42), egg_paint, null, Vector3.ZERO, Vector3(3.4, 3.4, .16))
	k.box(Vector3(6.2, 1.2, .1), Vector3(4, .0, -2.2), k.paint(["c8a018", "e8c02a"], .6))
	k.box(Vector3(4.6, 1.15, .12), Vector3(5.6, 1.35, -2.2), k.paint(["b89a30", "d0b040", "8a7a50"], .5), Vector3(0, 0, -1))
	k.words("DO", Vector3(4.2, 1.32, -2.1), Vector3(0, 0, -1), 1.15, "1c1c22")
	for i in 5:
		k.box(Vector3(.12 + (i % 3) * .1, .16, .02), Vector3(5.6 + i * .5, 1.2 + (i % 2) * .24, -2.12), k.paint(["6a5c34"]), Vector3(0, 0, i * 30))
	k.dino("trex", k.on(9.6, 1.9), 152, {"t": .3, "long": 8.5, "bones": {"neck_1": Vector3(0, 0, -8), "head": Vector3(14, 0, 0)}})
	k.dino("compy", k.on(1.9, .6), 60, {"t": .3, "long": 1.3})
	k.look(Vector3(-.4, 1.9, 13), Vector3(4, 3.3, -1), 43, .72, .56)
