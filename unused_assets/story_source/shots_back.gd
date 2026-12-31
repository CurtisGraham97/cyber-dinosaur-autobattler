extends "res://shots_boss.gd"
# Plain battlefields to stand a dino on, for the pages after a fight: back_<biome>_won and
# back_<biome>_lost. No dinos in them, and open ground where the page's own one stands: its feet
# are at (703, 620) of 1280x720, lit from the same side.
const PARTS := {
	"meadow": {"won": {"top": "2a6cc0", "mid": "6cb4ea", "low": "e4f4e8", "cloud": "ffffff", "fog": "bcdcd8", "ambient": "a8b8ea"}, "far": "7fa4b4", "near": "5f8a8c", "tall": [44, 26], "sharp": .5},
	"desert": {"won": {"top": "2f7ac0", "mid": "86c8ea", "low": "ffe6b4", "cloud": "fff6e4", "fog": "f0cc98", "ambient": "b8b0dc"}, "far": "d99a6a", "near": "bf7a50", "tall": [46, 26], "sharp": .08},
	"frozen": {"won": {"top": "3f78b8", "mid": "9ccdea", "low": "f0f8fa", "cloud": "ffffff", "fog": "d0e4f2", "ambient": "a8bcec"}, "far": "a4c2dc", "near": "86aac8", "tall": [66, 34], "sharp": .5},
	"jungle": {"won": {"top": "2f8aa0", "mid": "8cd4b8", "low": "f0f8c0", "cloud": "f4fff0", "fog": "a4cf9c", "ambient": "94bcb0"}, "far": "6aa890", "near": "4a8a70", "tall": [40, 24], "sharp": .3},
	"volcano": {"won": {"top": "3a3a78", "mid": "d8705a", "low": "ffd08a", "cloud": "ffa078", "fog": "d88a68", "ambient": "a08cb8"}, "far": "7a4658", "near": "563246", "tall": [80, 40], "sharp": .5},
	"mushroom": {"won": {"top": "3a3aa0", "mid": "a07ae0", "low": "ffd0f0", "cloud": "f0c8ff", "fog": "b894dc", "ambient": "a898e8"}, "far": "7a5cb8", "near": "5c4398", "tall": [36, 22], "sharp": .2},
	"scrap": {"won": {"top": "34588c", "mid": "a0b4c4", "low": "ffe0b0", "cloud": "f4e8dc", "fog": "ccbca8", "ambient": "a4a8cc"}, "far": "7c8496", "near": "5e6678", "tall": [36, 24], "sharp": .6},
}

func names() -> Array:
	var out := []
	for id in PARTS:
		out.append_array(["back_%s_won" % id, "back_%s_lost" % id])
	return out

func build(name: String, k: Kit) -> void:
	var id := name.split("_")[1]
	var won := name.ends_with("won")
	var part: Dictionary = PARTS[id]
	# The same place both times.
	k.rng.seed = hash(id)
	k.noise.seed = hash(id) % 1000
	k.flat = 17.0
	k.middle = Vector3(0, 0, -4)
	var tones: Array = Kit.BIOMES[id]["g"]
	if not won:
		tones = tones.map(func(t: String) -> String: return Color(t).lerp(Color("3a2230"), .3).to_html(false))
	k.land(id, 7.0, tones)
	if won:
		k.air(_sky(part["won"], {"clouds": .55, "fill": .7, "sun": Vector3(-40, 40, 0), "sun_color": "fff0d0", "sun_power": 1.6, "orb": "fff8dc", "orb_dir": Vector3(.36, .2, -1), "orb_size": .07}))
		k.ridge(260, part["tall"][0], part["far"], 1.0, 0, 180, part["sharp"])
		k.ridge(180, part["tall"][1], part["near"], 1.6, 0, 180, part["sharp"])
	else:
		var tint := Color(part["near"])
		k.air({"top": "140c1c", "mid": Color("6a1c28").lerp(tint, .42).to_html(false), "low": "e0522e", "cloud": "4a1826", "clouds": .85, "fog": Color("7a2c30").lerp(tint, .45).to_html(false), "fog_from": 16.0, "fog_to": 120.0, "ambient": "8a6a94", "fill": .55, "sun": Vector3(-32, 40, 0), "sun_color": "ffc8ac", "sun_power": 1.15, "rim": "ff5a2a", "rim_power": .8, "orb": "ff8a50", "orb_dir": Vector3(.36, .12, -1), "orb_size": .09})
		k.ridge(260, part["tall"][0], tint.lerp(Color("5a1a28"), .6).to_html(false), 1.0, 0, 180, part["sharp"])
		k.ridge(180, part["tall"][1], tint.lerp(Color("32101c"), .7).to_html(false), 1.6, 0, 180, part["sharp"])
	# Scenery round the edges, thick on the left and right and thin behind the dino.
	k.belt("trees", 15, 17, 44, 112, 176, Vector2(1.9, 3.3))
	k.belt("trees", 13, 17, 44, 4, 62, Vector2(1.9, 3.3))
	k.belt("trees", 7, 40, 62, 62, 112, Vector2(2.0, 3.0))
	k.belt("rock", 5, 12, 26, 105, 178, Vector2(1.6, 2.8))
	k.belt("rock", 5, 12, 26, 2, 68, Vector2(1.6, 2.8))
	k.belt("grass", 12, 8, 17, 0, 180, Vector2(1.2, 2.0))
	match id:
		"volcano":
			k.sea(.0, ["e0400f", "ff8a22", "ffe08a"], 2.5, .8, Vector3(2, .16, -27), Vector2(80, 9))
			k.specks(110, Vector3(-16, 0, -24), Vector3(16, 13, 6), .08, "ff9a3a", 3.0)
		"frozen":
			k.specks(240, Vector3(-18, 0, -26), Vector3(18, 14, 7), .08, "ffffff", 1.0)
		"mushroom":
			k.specks(220, Vector3(-16, 0, -24), Vector3(16, 13, 6), .08, "ffd0ff", 2.0)
		"jungle":
			if won:
				k.beam(Vector3(-4, 26, -22), Vector3(1, 0, -13), 2.0, 4.5, Color(1, 1, .7, .07))
		"desert":
			k.tower(k.on(15, -30), 16, 40)
	if not won:
		# What the fight left: craters, wreckage, bones and burning.
		for one in [[-6.5, -6.5, 2.2], [7.5, -9.5, 2.8], [-1.5, -15, 3.0]]:
			k.lathe([[1.3, -.05], [1.0, .3], [.8, .22], [.45, .06], [0, .05]], k.on(one[0], one[1]), k.paint(["1c141a", "2c2026", "3e2e32"], .9), null, Vector3.ZERO, Vector3(one[2], 1.3, one[2]), .08)
		k.model("convoy/convoy_bones", k.on(10.5, -14), -32, 1.7)
		k.model("reactor/reactor_wreck", k.on(-10.5, -13), 20, 1.7)
		k.bones("trike", k.on(-7.4, -2.6), 25)
		k.bones("raptor", k.on(6.8, -3.4), 200)
		for one in [[10.5, -15], [-10.5, -14], [-2, -34]]:
			var p := k.on(one[0], one[1], 2.0 if one[1] > -30 else .9)
			k.smoke(p, p + Vector3(5, 20, -6), .5, 2.4, ["1e161c", "2e2228", "443238"], 26)
			k.lamp(p + Vector3(0, .5, 1.5), "ff7a30", 5.0, 9.0)
			for q in 3:
				k.lathe([[0, 0], [.26, .12], [.3, .3], [.2, .62], [.08, .95], [0, 1.25]], p + Vector3((q - 1) * .7, -1.0, .8), k.light_mat(["ff6a1a", "ffa52e", "ff7a20"][q], 1.8), null, Vector3(0, q * 70, (q - 1) * -8), Vector3.ONE * [1.5, 2.1, 1.4][q])
		k.specks(130, Vector3(-16, 0, -22), Vector3(16, 13, 6), .08, "ff8a3a", 3.0)
	k.look(Vector3(0, 1.75, 11), Vector3(0, 1.75, 0), 40, .5, .66)
	k.post.set_shader_parameter("calm", .22)
