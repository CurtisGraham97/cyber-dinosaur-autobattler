extends "res://shots_boss.gd"
# Openings, lost runs, Mother and the endings.
func names() -> Array:
	return ["open_ossara", "open_gondra", "open_velucia", "again", "lost", "retry_2", "retry_3", "retry_4", "retry_5", "mother_ossara", "mother_gondra", "mother_velucia", "won_ossara", "won_gondra", "end_stop", "end_let_go", "end_move_over"]

func s_open_ossara(k: Kit) -> void:  # The morning after the raid.
	k.middle = Vector3(4, 0, -6)
	k.land("meadow", 9.0)
	k.air(_sky(DAWN, {"orb_dir": Vector3(-.5, .12, -1), "sun": Vector3(-24, -30, 0), "fill": .7}))
	k.ridge(260, 34, "b07a90", 1.0)
	k.ridge(190, 20, "8a5f7c", 1.6)
	k.belt("trees", 26, 34, 60, 20, 170, Vector2(2.0, 3.0))
	_barn(k, k.on(9, -15), -108)
	k.nest(k.on(1.9, 1.7), 1.3, 0)
	k.nest(k.on(6.4, -2.2), 1.2, 0)
	k.nest(k.on(10.4, 1.0), 1.2, 0)
	for i in 8:
		k.lathe(Kit.EGG.slice(0, 5), k.on(3.3 + i * .9, 3.0 - (i % 3) * 1.5, .1), k.paint(["b99a72", "f0e2c4", "faf1dc"], .15), null, Vector3(k.rng.randf_range(-50, 50), i * 60, k.rng.randf_range(-50, 50)), Vector3.ONE * .55)
	k.fence([Vector3(-16, 0, -10), Vector3(-3, 0, -13), Vector3(0, 0, -16)], .5)
	k.fence([Vector3(17, 0, -14), Vector3(22, 0, -4), Vector3(24, 0, 6)], .5)
	k.crate(k.on(2.6, -4.6), .8, 20)
	k.lantern(k.on(2.6, -4.6, .95))
	k.dino("raptor", k.on(8.4, -4.6), 200, {"t": .3, "bones": {"neck_1": Vector3(0, 0, -30), "neck_3": Vector3(0, 0, -20)}})
	k.dino("compy", k.on(4.6, .4), 200, {"t": .3})
	k.look(Vector3(4, 2.8, 13.5), Vector3(6.2, 2.7, -5), 40, .72, .52)

func s_open_gondra(k: Kit) -> void:  # The old herd stays in the field; a small boat waits.
	k.middle = Vector3(4, 0, -30)
	k.flat = 30.0
	k.land("meadow", 6.0)
	k.sea(.35, ["1a5a80", "2f86a8", "e0f6f4"], 2.4, 0.0, Vector3(0, 0, 10), Vector2(200, 24.0))
	k.air(_sky(DUSK, {"top": "3c62a8", "mid": "f0a880", "low": "ffe0a0", "cloud": "ffd0b0", "fog": "f0c49a", "ambient": "a8a4d4", "fill": .65, "sun": Vector3(-26, 50, 0), "orb_dir": Vector3(-.35, .13, -1), "orb_size": .07}))
	k.ridge(260, 40, "b48a9c", 1.0)
	k.belt("trees", 24, 50, 75, 10, 170, Vector2(2.4, 3.4))
	k.road([Vector3(5, 0, -3), Vector3(4, 0, -10), Vector3(6, 0, -16), Vector3(5, 0, -30)], 2.6)
	k.fence([Vector3(-26, 0, -14), Vector3(3.6, 0, -14)], .0, 1.8)
	k.fence([Vector3(8.4, 0, -14), Vector3(34, 0, -14)], .0, 1.8)
	for x in [3.6, 8.4]:
		k.box(Vector3(.45, 5, .45), k.on(x, -14, 2.4), k.wood(true))
	k.box(Vector3(6.4, .4, .45), k.on(6, -14, 4.8), k.wood(true))
	k.fence([Vector3(3.8, 0, -14.2), Vector3(8.2, 0, -14.2)], .0, 1.6)
	k.dino("trex", k.on(12.5, -23), -160, {"gear": {"flesh": 1}, "t": .1})
	k.dino("trike", k.on(-3, -20), 200, {"bones": {"neck_1": Vector3(0, 0, -14), "head": Vector3(0, 0, -14)}, "t": .4})
	k.dino("stego", k.on(3.4, -26), 170, {"t": .2})
	k.dino("brachio", k.on(17, -44), 190, {"t": .5})
	k.dino("raptor", k.on(7.4, -18), -95, {"t": .5})
	k.dino("pachy", k.on(-9, -26), 150, {"gear": {"laser": 2, "armour": 2}, "t": .5})
	# The boat.
	var g := k.group(Vector3(4.6, .35, 3.2), 14)
	var hull := k.paint(["6a3a2a", "8a4e36", "a86546"], .7, Vector3(.3, 1.6, 1))
	k.lathe([[0, -.75], [.7, -.65], [1.2, -.2], [1.45, .55], [1.32, .55], [1.05, -.05], [0, -.1]], Vector3.ZERO, hull, g, Vector3.ZERO, Vector3(2.5, 1.0, 1.05))
	k.lathe([[1.42, .5], [1.5, .62], [1.34, .62], [1.34, .5]], Vector3.ZERO, k.wood(true), g, Vector3.ZERO, Vector3(2.5, 1, 1.05))
	k.bar(Vector3(-.6, 0, 0), Vector3(-.6, 5.2, 0), .09, k.wood(true), g)
	k.box(Vector3(2.4, .7, .6), Vector3(1.6, .3, 0), k.wood(), Vector3.ZERO, g)
	k.dino("raptor", Vector3(6.9, .5, 2.6), -160, {"long": 2.7, "t": .2})
	k.dino("trike", Vector3(3.2, .45, 3.2), -170, {"long": 2.7, "t": .7})
	k.dino("compy", Vector3(5.2, 1.15, 2.9), 100, {"long": 1.1, "t": .4})
	k.bar(Vector3(-2.2, 4.3, 0), Vector3(1.0, 4.5, 0), .06, k.wood(true), g)
	k.path([Vector3(-2.1, 4.12, 0), Vector3(-1.3, 4.05, .05), Vector3(-.5, 4.2, 0), Vector3(.9, 4.28, 0)], .17, k.paint(["cdbb98", "e6d8b8", "f4ead0"], .5), g)
	k.look(Vector3(1.5, 3.4, 15), Vector3(5, 2.6, 0), 42, .7, .58)

func s_open_velucia(k: Kit) -> void:  # The herd lies down between the nests.
	k.land("scrap", 0.0, ["2c3450", "38425f", "465070"])
	k.air(_sky(NIGHT, {"top": "0a0e1e", "mid": "1a2238", "low": "3a3a50", "fog": "40384a", "fog_from": 18.0, "fog_to": 90.0, "stars": 0.0, "clouds": 0.0, "orb": "1a2238", "orb_size": .0001, "ambient": "9a90b8", "fill": .6, "sun": Vector3(-50, 40, 0), "sun_color": "ffdcae", "sun_power": 1.0, "rim": "ffb060", "rim_power": .8}))
	_cradle(k, 1.0, [Vector3(1, -5, 4.6), Vector3(8.6, -5.6, 3.4), Vector3(4.2, 1, 2.4), Vector3(-6, -15, 5), Vector3(13, -22, 7)])
	k.dino("brachio", k.on(13, -22), -152, {"gear": {"rockets": 2, "armour": 2}, "down": 4.6, "t": .3})
	k.dino("trex", k.on(-6, -15), -30, {"gear": {"plasma": 2, "armour": 1}, "down": 2.0, "t": .3})
	k.dino("trike", k.on(1.0, -5), -145, {"gear": {"implant": 1, "armour": 1}, "down": 1.35, "t": .6})
	k.dino("ankylo", k.on(8.6, -5.6), -150, {"gear": {"armour": 2, "shield": 1, "flesh": 1}, "down": .75, "t": .2})
	k.dino("raptor", k.on(4.2, 1.0), -160, {"gear": {"laser": 1}, "down": .95, "t": .2})
	k.look(Vector3(-1.5, 3.4, 13.5), Vector3(4, 2.6, -5), 44, .7, .5)

func s_again(k: Kit) -> void:  # Years later, by a fire.
	k.land("meadow", 6.0, ["3a4a44", "465a48", "56704e"])
	k.air(_sky(NIGHT, {"orb_dir": Vector3(-.3, .42, -1), "orb_size": .06, "sun": Vector3(-40, 150, 0), "ambient": "7080c8", "fill": .65}))
	k.ridge(200, 26, "24346a", 1.0)
	k.belt("trees", 26, 22, 50, 10, 170, Vector2(2.0, 3.2))
	k.campfire(k.on(0, -.4), .85)
	k.bar(k.on(1.6, -2.3, .25), k.on(3.6, -1.5, .25), .28, k.wood())
	k.box(Vector3(.42, .08, .32), k.on(2.4, -1.95, .56), k.paint(["7a2f2a", "96403a"], .3), Vector3(0, 25, 8))
	var kinds := ["raptor", "trike", "compy", "ankylo", "stego", "trex", "pachy"]
	for i in 7:
		var a := deg_to_rad([192, 158, 228, 124, 338, 20, 62][i])
		var p := k.on(cos(a) * 1.95, -.4 - sin(a) * 1.5)
		k.dino(kinds[i], p, rad_to_deg(atan2(p.z + .4, -p.x)) + k.rng.randf_range(-14, 14), {"long": [1.6, 1.7, 1.0, 1.5, 1.7, 1.7, 1.5][i], "t": i * .17, "down": .12 if i in [1, 3] else 0.0})
	k.dino("trike", k.on(3.4, -5.6), -150, {"t": .4, "down": 1.5})
	k.dino("trex", k.on(-6.5, -10), -40, {"t": .4, "down": 2.0})
	k.lamp(k.on(.2, 2.4, 2.2), "ffb878", 2.2, 7.0)
	k.look(Vector3(-.4, 1.9, 5.9), Vector3(.35, .85, -.6), 40, .7, .6)

func s_lost(k: Kit) -> void:  # "I have them, Commander. They're warm."
	k.land("scrap", 0.0, ["26304a", "303c58", "3f4c68"])
	k.air(_sky(NIGHT, {"top": "050a18", "mid": "0c1c30", "low": "143444", "fog": "12384a", "fog_from": 14.0, "fog_to": 70.0, "stars": 0.0, "clouds": 0.0, "orb": "0c1c30", "orb_size": .0001, "ambient": "6a86c0", "fill": .5, "sun": Vector3(-60, 30, 0), "sun_color": "bfe6ff", "sun_power": .6, "rim": "2ff0dc", "rim_power": .9}))
	for i in 5:
		k.cyl(.9, .8, 34, Vector3(-16 + i * 9, 16, -17), k.steel(), Vector3.ZERO, null, 8)
	var g := k.machine(Vector3(3.5, 0, -14), -90, 1.7)
	k.screen(2.6, 1.9, Vector3(.24, 2.75, 0), Vector3(0, 90, 0), g, {"kind": 1, "power": 1.7})
	k.lamp(Vector3(3, 5, -9), "2ff0dc", 3.5, 16.0)
	var beds := [["trike", -.6, -3.4, 1.35, -150], ["raptor", 3.4, .6, .95, -165], ["ankylo", 7.6, -3.6, .75, -140], ["pachy", -3.8, -6.8, 1.1, -30], ["dilo", 10.4, -7.6, 1.35, -160]]
	for b in beds:
		var p := k.on(b[1], b[2])
		k.straw(p, Kit.LONG[b[0]] * .42, 260, .5, ["8a6a3a", "ad8648", "cda45c"], .1)
		k.dino(b[0], p, b[4], {"down": b[3], "t": .4, "bones": {"neck_1": Vector3(0, 0, -20), "head": Vector3(0, 0, -10)} if b[0] in ["raptor", "dilo"] else {}})
		k.cyl(.8, .25, .5, p + Vector3(0, 5.2, .6), k.steel(false))
		k.ball(Vector3(1.0, .25, 1.0), p + Vector3(0, 4.95, .6), k.light_mat("ffc070", 2.5))
		k.bar(p + Vector3(0, 5.4, .6), p + Vector3(0, 20, .6), .03, k.steel())
		k.lamp(p + Vector3(0, 4.4, .8), "ffb060", 3.2, 7.5)
	k.look(Vector3(-1.5, 3.2, 12), Vector3(3.4, 2.7, -3), 42, .71, .52)

func s_retry_2(k: Kit) -> void:  # A ditch, and Pell's coat.
	k.land("meadow", 5.0, ["4a5a3c", "5a6c44", "6e8052"])
	k.air(_sky(DAWN, {"top": "5a6c94", "mid": "a8a4b4", "low": "ecc8a4", "cloud": "c4bcc8", "clouds": .75, "fog": "c0b4b0", "fog_from": 10.0, "fog_to": 70.0, "sun": Vector3(-30, 44, 0), "sun_power": 1.1, "fill": .7, "orb_dir": Vector3(-.4, .12, -1)}))
	k.ridge(200, 24, "8c8ca4", 1.0)
	k.belt("trees", 20, 22, 50, 10, 170, Vector2(2.0, 3.0))
	k.belt("grass", 16, 3.5, 9, 0, 180, Vector2(.8, 1.2))
	# The ditch: we look out over its lip.
	var mud := k.paint(["3a2c22", "4c3a2c", "604a38"], .9)
	for i in 26:
		k.ball(Vector3(1.7, 1.2, 1.1) * k.rng.randf_range(.8, 1.2), Vector3(-5 + i * .5, -.42 - .12 * absf(i - 14) / 14.0, 2.5 + .3 * sin(i * 1.3)), mud, null, Vector3(0, i * 40, 0))
	k.pool(Vector3(1, .02, 5.6), Vector2(5, 1.3), ["4a5a68", "66788a", "c4d0da"])
	k.lantern(k.on(3.6, 1.9, .2))
	k.dino("compy", Vector3(.7, .12, 2.2), -110, {"long": 1.5, "t": .3, "bones": {"neck_1": Vector3(0, 0, -20)}})
	k.dino("raptor", k.on(4.6, -4.4), -140, {"t": .6})
	k.dino("trike", k.on(-.6, -9), -120, {"t": .3, "long": 6.5})
	k.look(Vector3(.2, .75, 6.8), Vector3(1.4, 1.05, 1), 42, .68, .52)

func s_retry_3(k: Kit) -> void:  # Somebody has left a gate open.
	k.land("meadow", 6.0, ["48603c", "587444", "6e8a52"])
	k.air(_sky(DUSK, {"orb_dir": Vector3(-.4, .1, -1), "sun": Vector3(-24, 40, 0), "fill": .65, "ambient": "8c80c4"}))
	k.ridge(230, 30, "7a4a78", 1.0)
	k.belt("trees", 24, 36, 60, 10, 170, Vector2(2.0, 3.2))
	_barn(k, k.on(15, -30), -118)
	k.road([Vector3(-2, 0, 14), Vector3(0, 0, 6), Vector3(2.6, 0, 0), Vector3(5, 0, -9), Vector3(11, 0, -24)], 3.0)
	k.fence([Vector3(-22, 0, -2.4), Vector3(.2, 0, -1)], .0, 1.6)
	k.fence([Vector3(5.4, 0, -1), Vector3(24, 0, -2.4)], .0, 1.6)
	for x in [.2, 5.4]:
		k.box(Vector3(.4, 2.9, .4), k.on(x, -1, 1.4), k.wood(true))
	var g := k.group(k.on(5.2, -.8), 58)  # The gate, swung wide.
	for y in [.35, .85, 1.35]:
		k.box(Vector3(.1, .2, 4.6), Vector3(0, y, 2.3), k.wood(), Vector3.ZERO, g)
	for z in [.1, 4.5]:
		k.box(Vector3(.16, 1.5, .2), Vector3(0, .85, z), k.wood(), Vector3.ZERO, g)
	k.bar(Vector3(0, .3, .2), Vector3(0, 1.4, 4.4), .07, k.wood(), g, true)
	k.lantern(k.on(.2, -.6, 2.4), null, 4.0)
	k.dino("pachy", k.on(3.6, -5), -112, {"t": .4})
	k.dino("raptor", k.on(6.8, -8), -130, {"t": .1})
	k.dino("dilo", k.on(.8, -10), -80, {"t": .7})
	k.look(Vector3(-1.4, 1.7, 9.5), Vector3(2.9, 1.9, -2), 42, .71, .56)

func s_retry_4(k: Kit) -> void:  # Dinos waiting on the road, no riders and no collars.
	k.land("desert", 7.0, ["b0744a", "c98c58", "dfa870"])
	k.air(_sky(DAWN, {"top": "4a5cae", "mid": "f09a80", "low": "ffdc98", "fog": "f6bc90", "orb_dir": Vector3(.17, .09, -1), "orb_size": .12, "sun": Vector3(-20, 60, 0), "fill": .7, "rim": "ffd890", "rim_power": 1.4, "rim_turn": Vector3(-14, 175, 0)}))
	k.ridge(240, 34, "c07a78", .8, 0, 180, .1)
	k.belt("trees", 8, 14, 40, 0, 180, Vector2(1.6, 2.4))
	k.road([Vector3(-3, 0, 14), Vector3(-.4, 0, 6), Vector3(2, 0, 0), Vector3(3.6, 0, -10), Vector3(5, 0, -40)], 4.0, ["8a5a3e", "a26e4a", "b8845a"])
	k.dino("trex", k.on(4.4, -9), -108, {"t": .2})
	k.dino("trike", k.on(-.6, -5.6), -86, {"t": .5})
	k.dino("raptor", k.on(2.1, -2.2), -100, {"t": .3})
	k.dino("stego", k.on(7.7, -6), -128, {"t": .7})
	k.dino("compy", k.on(.6, .8), -90, {"t": .1, "long": 1.4})
	k.look(Vector3(-1.4, 1.3, 11), Vector3(2.6, 2.4, -3), 42, .71, .56)

func s_retry_5(k: Kit) -> void:  # The same road; one of hers wags its tail.
	k.land("meadow", 7.0, ["5c6a3c", "707e46", "8a9854"])
	k.air(_sky(DUSK, {"top": "34508c", "mid": "d48a80", "low": "ffcf8a", "orb_dir": Vector3(-.36, .1, -1), "sun": Vector3(-26, 44, 0), "fill": .65, "ambient": "988cc8", "fog": "d8a080"}))
	k.ridge(230, 36, "8a5f84", 1.0)
	k.belt("trees", 18, 26, 55, 10, 170, Vector2(2.0, 3.2))
	k.road([Vector3(-6, 0, 14), Vector3(-2, 0, 5), Vector3(2, 0, -2), Vector3(-1, 0, -12), Vector3(-9, 0, -26), Vector3(-6, 0, -50)], 3.4)
	for i in 4:
		k.dino(["raptor", "compy", "ankylo", "pachy"][i], k.on([-1.4, .9, -4.2, -8.4][i], [-9.5, -6.5, -15, -21][i]), [118, 105, 125, 118][i], {"clip": "walk", "t": i * .23})
	# One of hers, at the side of the road, looking after them.
	k.dino("raptor", k.on(3.6, .8), 152, {"gear": {"laser": 2, "armour": 2}, "t": .4, "long": 5.4, "bones": {"tail_1": Vector3(0, 16, -12), "tail_3": Vector3(0, 22, -8), "tail_5": Vector3(0, 24, 0), "neck_2": Vector3(0, 0, 14)}})
	for s in [-1, 1]:
		k.path([k.on(5.5 , 2.1 + s * .2, 1.7), k.on(5.9, 2.4 + s * .35, 1.95), k.on(6.1, 2.6 + s * .4, 1.75)], .025, k.paint(["fff0d0"]))
	k.look(Vector3(-.6, 1.6, 9.5), Vector3(3.0, 1.7, 0), 42, .73, .56)

func s_mother_ossara(k: Kit) -> void:  # A message from a friend, signed M.
	k.land("meadow", 5.0, ["2c3c3c", "36483e", "465c48"])
	k.air(_sky(NIGHT, {"orb_dir": Vector3(-.5, .4, -1), "ambient": "6a7cc4", "fill": .55, "sun": Vector3(-40, 60, 0)}))
	k.ridge(200, 26, "24346a", 1.0)
	k.belt("trees", 24, 14, 40, 10, 170, Vector2(2.0, 3.2))
	k.crate(k.on(.6, 0), 1.0, 10)
	k.crate(k.on(1.9, -.4), .7, -16)
	var g := k.group(k.on(.6, 0, 1.0), -72)  # An old field set.
	k.box(Vector3(.55, .75, 1.05), Vector3(0, .38, 0), k.paint(["3e4a3a", "50604a", "667a5c"], .5), Vector3.ZERO, g)
	k.box(Vector3(.06, .52, .66), Vector3(.28, .42, .14), k.paint(["15181a"]), Vector3.ZERO, g)
	k.screen(.6, .46, Vector3(.32, .42, .14), Vector3(0, 90, 0), g, {"kind": 3, "color": "ffb84a", "power": .0})
	k.words("- M.", Vector3(.325, .4, .14), Vector3(0, 90, 0), .3, "ffb84a", g)
	for q in 3:
		k.cyl(.05, .05, .06, Vector3(.3, .22 + q * .2, -.36), k.paint(["b8a888", "d8caa8"]), Vector3(0, 0, 90), g)
	k.path([Vector3(-.15, .75, -.4), Vector3(-.2, 1.7, -.55), Vector3(-.3, 2.5, -.75)], .018, k.steel(false), g)
	k.lamp(k.on(1.0, .9, 1.5), "ffb84a", 1.6, 4.0)
	k.lantern(k.on(1.9, -.35, .85), null, 2.0)
	k.dino("raptor", k.on(-2.0, -.9), -14, {"t": .3, "long": 3.2, "bones": {"neck_1": Vector3(0, 0, -14), "neck_3": Vector3(0, 0, -8)}})
	k.dino("compy", k.on(-1.0, 1.0), 14, {"t": .3, "long": 1.1})
	k.look(Vector3(1.0, 1.65, 4.6), Vector3(.5, 1.25, -.3), 40, .72, .55)

func s_mother_gondra(k: Kit) -> void:  # No need for initials now.
	k.land("scrap", 0.0, ["26304a", "303c58", "3f4c68"])
	k.air(_sky(NIGHT, {"top": "050a18", "mid": "0a1828", "low": "103040", "fog": "103848", "fog_from": 10.0, "fog_to": 50.0, "stars": 0.0, "clouds": 0.0, "orb": "0c1c30", "orb_size": .0001, "ambient": "6a86c0", "fill": .5, "sun": Vector3(-50, 40, 0), "sun_color": "bfe6ff", "sun_power": .7, "rim": "2ff0dc", "rim_power": .7}))
	var g := k.machine(Vector3(2, 0, -5), -97, 1.35)
	k.screen(2.7, 2.0, Vector3(.24, 2.75, 0), Vector3(0, 90, 0), g, {"kind": 1, "power": 1.9})
	for i in 6:
		k.cyl(.8, .7, 30, Vector3(-15 + i * 7, 14, -15), k.steel(), Vector3.ZERO, null, 8)
	k.lamp(Vector3(1.6, 3.4, -2), "2ff0dc", 4.0, 12.0)
	for i in 5:
		var p := Vector3(-3.6 + i * 2.7, 0, .7 + (i % 2) * 1.6)
		k.nest(p, 1.1, 4 + i % 2, "ffb468", .85, [["7a96a0", "bcd4d4", "e2f0ea"], ["b99a72", "f0e2c4", "faf1dc"], ["9a7a8a", "dabcc4", "f0dce0"]][i % 3])
	k.look(Vector3(.2, 2.4, 9.4), Vector3(2, 2.6, -4), 42, .72, .52)

func s_mother_velucia(k: Kit) -> void:  # Running out of power, up to her knees.
	k.air(_sky(NIGHT, {"top": "030814", "mid": "071624", "low": "0c2632", "fog": "0b2a36", "fog_from": 9.0, "fog_to": 45.0, "stars": 0.0, "clouds": 0.0, "orb": "071624", "orb_size": .0001, "ambient": "587cac", "fill": .45, "sun": Vector3(-60, 30, 0), "sun_color": "a8d4ff", "sun_power": .5, "rim": "2ff0dc", "rim_power": .5}))
	k.sea(.7, ["0a2c3a", "104656", "4ec4bc"], 1.6)
	var g := k.machine(Vector3(2, -.5, -4), -100, 1.35)
	g.rotation_degrees.z = 4
	k.screen(2.7, 2.0, Vector3(.24, 2.75, 0), Vector3(0, 90, 0), g, {"kind": 3, "power": 1.1})
	k.lamp(Vector3(1.6, 3.4, -1), "2ff0dc", 2.0, 9.0)
	for i in 5:
		k.cyl(.8, .7, 30, Vector3(-13 + i * 7, 14, -13), k.steel(), Vector3(0, 0, [0, 0, 7, 0, -4][i]), null, 8)
	for x in [-1.8, 7.4]:
		k.cyl(.28, .16, 22, Vector3(x, 11, -6), k.paint(["7fd8d8", "c8fbf4", "4fa8b0"], .6, Vector3(3, .15, 3)))
	k.path([Vector3(-1, 14, -6), Vector3(-.2, 7, -5.4), Vector3(-1.2, 4.4, -4.8)], .09, k.steel())
	for i in 5:
		k.egg(Vector3([.2, 1.5, 4.4, 5.6, 3.1][i], .56, [1.6, 3.0, 1.2, 2.7, 2.2][i]), .8, Vector3(k.rng.randf_range(-30, 30), i * 50, k.rng.randf_range(20, 60)), ["7a96a0", "bcd4d4", "e2f0ea"])
	k.look(Vector3(.2, 2.2, 9.4), Vector3(2, 2.6, -4), 42, .72, .53)

func s_won_ossara(k: Kit) -> void:  # For a moment the engines stop.
	k.land("scrap", 6.0, ["3a3a48", "4a4a58", "625a5c"])
	k.air(_sky(DAWN, {"top": "4a5a8c", "mid": "b0a0b0", "low": "f8d4a8", "fog": "d0b4a8", "clouds": .7, "orb_dir": Vector3(-.36, .12, -1), "sun": Vector3(-26, 46, 0), "sun_power": 1.3, "fill": .7}))
	k.ridge(200, 30, "8a7c94", 1.6)
	k.belt("trees", 14, 20, 50, 5, 175, Vector2(2.6, 4.2))
	k.belt("rock", 10, 13, 30, 0, 180, Vector2(2.0, 3.2))
	k.dino("trex", k.on(3.2, -2.4), -160, {"gear": {"plasma": 3, "shield": 2, "armour": 2, "flesh": 2}, "clip": "death", "t": 1.0, "long": 16.0})
	k.dino("compy", k.on(-2.4, 2.6), 15, {"long": 1.5, "t": .3})
	k.dino("raptor", k.on(-2.9, -6.0), -20, {"t": .5, "bones": {"neck_1": Vector3(0, 0, -22)}})
	k.dino("trike", k.on(10.5, -9), 215, {"t": .2, "bones": {"neck_1": Vector3(0, 0, -12)}})
	k.look(Vector3(-1.4, 2.3, 13.5), Vector3(2.6, 1.9, -1), 42, .7, .58)

func s_won_gondra(k: Kit) -> void:  # In the dark, your own herd takes up the song.
	k.land("scrap", 0.0, ["26304a", "303c58", "3f4c68"])
	k.air(_sky(NIGHT, {"top": "060a1a", "mid": "141c34", "low": "2a3450", "fog": "2a3450", "fog_from": 18.0, "fog_to": 90.0, "stars": 0.0, "clouds": 0.0, "orb": "141c34", "orb_size": .0001, "ambient": "7a8ac4", "fill": .55, "sun": Vector3(-46, 40, 0), "sun_color": "ffd8b0", "sun_power": .8, "rim": "ffb060", "rim_power": 1.0}))
	_cradle(k, 1.0, [Vector3(.6, .6, 2.2), Vector3(3.6, -5.6, 4.2), Vector3(7.6, .2, 2.6), Vector3(11.5, -11, 5), Vector3(-3, -27, 7)])
	var up := {"neck_1": Vector3(0, 0, 14), "neck_2": Vector3(0, 0, 14), "jaw": Vector3(0, 0, -16)}
	k.dino("raptor", k.on(.6, .6), -150, {"gear": {"laser": 1}, "bones": up, "t": .3})
	k.dino("trike", k.on(3.6, -5.6), -145, {"gear": {"armour": 1}, "bones": {"neck_1": Vector3(0, 0, 16), "head": Vector3(0, 0, 12), "jaw": Vector3(0, 0, -12)}, "t": .3})
	k.dino("dilo", k.on(7.6, .2), -160, {"bones": up, "t": .3})
	k.dino("trex", k.on(11.5, -11), -148, {"gear": {"plasma": 2, "armour": 1}, "clip": "attack", "t": .3})
	k.dino("brachio", k.on(-3, -27), -40, {"t": .5, "bones": {"jaw": Vector3(0, 0, -14)}})
	k.look(Vector3(-1.5, 3.2, 13.5), Vector3(4, 3.0, -5), 44, .7, .53)

func s_end_stop(k: Kit) -> void:  # The machines lie down and the eggs hatch.
	k.land("meadow", 6.0)
	k.air(_sky(DAWN, {"top": "4a86c8", "mid": "f4c0a0", "low": "fff0b8", "cloud": "ffe4d0", "fog": "f8d8ac", "orb_dir": Vector3(-.2, .12, -1), "orb_size": .09, "sun": Vector3(-28, 40, 0), "fill": .7, "ambient": "b4b0dc"}))
	k.ridge(240, 34, "c49a9c", 1.0)
	k.belt("trees", 20, 40, 65, 10, 170, Vector2(2.2, 3.2))
	var full := {"laser": 2, "armour": 2}
	k.dino("trex", k.on(8.5, -11), -150, {"gear": full, "down": 2.4, "t": .4, "bones": {"neck_1": Vector3(0, 0, -16)}})
	k.dino("trike", k.on(-1.6, -13), -30, {"gear": full, "down": 1.6, "t": .4})
	k.dino("brachio", k.on(16, -32), 195, {"gear": full, "down": 5.5, "t": .4})
	k.dino("stego", k.on(-13, -21), -20, {"gear": full, "down": 1.8, "t": .4})
	k.nest(k.on(2.2, 2.0), 1.45, 0)
	k.hatching(k.on(1.75, 2.45, .3), 1.0, "trike", -120)
	k.hatching(k.on(2.9, 2.3, .3), 1.0, "raptor", -110, ["7a96a0", "bcd4d4", "e2f0ea"])
	k.egg(k.on(2.0, 1.5, .3), .95, Vector3(6, 0, -10))
	k.egg(k.on(2.7, 1.5, .3), .9, Vector3(12, 30, 12), ["9a7a8a", "dabcc4", "f0dce0"])
	k.hatchling("compy", k.on(.4, 3.3), 20, 1.0, {"t": .3})
	k.hatchling("ankylo", k.on(4.4, 3.2), -160, 1.4, {"t": .1})
	k.hatchling("stego", k.on(4.9, 1.4), 200, 1.7, {"t": .6})
	k.look(Vector3(.7, 2.9, 10.4), Vector3(2.4, 1.2, 1.0), 38, .72, .6)

func s_end_let_go(k: Kit) -> void:  # Broken fences mended, and no one about.
	k.flat = 34.0
	k.land("meadow", 6.0, ["2e4040", "3a5046", "4a6650"])
	k.air(_sky(NIGHT, {"orb_dir": Vector3(-.28, .36, -1), "orb_size": .09, "ambient": "7484cc", "fill": .62, "sun": Vector3(-38, 40, 0), "sun_power": 1.1}))
	k.ridge(220, 30, "26386e", 1.0)
	k.belt("trees", 22, 34, 60, 10, 170, Vector2(2.0, 3.2))
	var g := k.group(k.on(-3.4, -20), -62, 1.25)  # The ranch house, one light on.
	k.box(Vector3(6, 3.6, 9), Vector3(0, 1.8, 0), k.paint(["6a5a50", "7e6c5e", "94826e"], .8, Vector3(1, .2, 1)), Vector3.ZERO, g)
	for s in [-1, 1]:
		k.box(Vector3(4.4, .3, 10), Vector3(s * 1.75, 4.5, 0), k.wood(true), Vector3(0, 0, -s * 33), g)
	k.box(Vector3(.1, 1.3, 1.5), Vector3(3.05, 2.0, -2), k.light_mat("ffcf70", 2.2), Vector3.ZERO, g)
	k.lamp(k.on(-1.6, -13.5, 2.4), "ffc070", 4.0, 10.0)
	k.fence([Vector3(-20, 0, -4), Vector3(1.0, 0, -3)], .0, 1.6)
	k.fence([Vector3(3.6, 0, -2.8), Vector3(24, 0, -5)], .0, 1.6)
	# A fresh rail going in.
	k.bar(k.on(1.0, -3, .65), k.on(3.6, -2.8, .65), .1, k.paint(["b88a5a", "d8ac74", "ecc894"], .5), null, true)
	k.bar(k.on(1.0, -2.8, 1.36), k.on(3.6, -2.4, 1.6), .1, k.paint(["b88a5a", "d8ac74", "ecc894"], .5), null, true)
	k.dino("pachy", k.on(5.0, -.4), 160, {"gear": {"laser": 0} if false else {"flesh": 2, "armour": 2}, "t": .4, "long": 5.2, "bones": {"neck_01": Vector3(0, 0, -14), "head": Vector3(0, 0, -8)}})
	k.crate(k.on(6.6, 1.6), .7, 20)
	k.look(Vector3(-.4, 1.7, 9), Vector3(3.8, 1.7, -1), 42, .72, .56)

func s_end_move_over(k: Kit) -> void:  # You take her place.
	k.land("scrap", 0.0, ["2e2a3a", "3a3546", "4c4452"])
	k.air(_sky(NIGHT, {"top": "0c0810", "mid": "1c1220", "low": "3a2028", "fog": "40242a", "fog_from": 12.0, "fog_to": 60.0, "stars": 0.0, "clouds": 0.0, "orb": "1c1220", "orb_size": .0001, "ambient": "8a7aa8", "fill": .5, "sun": Vector3(-50, 40, 0), "sun_color": "ffd8b0", "sun_power": .8, "rim": "ffa51f", "rim_power": .9}))
	var g := k.machine(Vector3(4, 0, -9), -98, 1.9)
	k.screen(2.7, 2.0, Vector3(.24, 2.75, 0), Vector3(0, 90, 0), g, {"kind": 1, "power": 1.9, "color": "ffa51f"})
	for i in 4:
		k.screen(3.6, 2.4, Vector3([-8.5, -3.8, 12.2, 16.6][i], [4.6, 8.4, 8.0, 4.2][i], -10), Vector3(0, [22, 12, -14, -24][i], 0), null, {"kind": 2, "power": 1.2, "color": "ffa51f"})
	for i in 6:
		k.cyl(.9, .8, 34, Vector3(-19 + i * 9, 16, -17), k.steel(), Vector3.ZERO, null, 8)
	k.lamp(Vector3(3.4, 5, -4), "ffa51f", 4.0, 16.0)
	var full := {"laser": 2, "armour": 2}
	k.dino("raptor", k.on(-.6, .6), 28, {"gear": full, "long": 5.4, "t": .3, "bones": {"neck_1": Vector3(0, 0, -16)}})
	k.dino("trex", k.on(12.4, -2.6), 170, {"gear": full, "t": .3, "bones": {"neck_1": Vector3(0, 0, -12)}})
	k.nest(k.on(4.2, .6), 1.8, 6, "ffb468", 1.2)
	k.look(Vector3(.2, 2.6, 12.5), Vector3(4, 3.4, -4), 44, .71, .53)
