extends "res://shots_boss.gd"
# Winning an online battle, once for each team's colour.
func names() -> Array:
	return ["win_0", "win_1", "win_2", "win_3", "win_4", "win_5"]
func build(name: String, k: Kit) -> void:
	# The same field for every team.
	k.rng.seed = 77
	k.noise.seed = 77
	var c: Color = Unit.SIDE_COLORS[int(name.right(1))]
	k.land("scrap", 5.0, ["2f3040", "3b3c4c", "50505c"])
	k.air(_sky(DUSK, {"top": "241c48", "mid": "8c3c68", "low": "ff9a50", "cloud": "c85a72", "orb_dir": Vector3(.2, .17, -1), "orb_size": .2, "sun": Vector3(-34, 42, 0), "sun_power": 1.6, "sun_color": "ffe0c0", "fill": .7, "ambient": "9088d0", "rim": c.to_html(false), "rim_power": 1.5}))
	k.ridge(200, 30, "6a3560", 1.4)
	k.belt("trees", 12, 26, 55, 5, 175, Vector2(2.6, 4.0))
	# A hill of beaten machines and scrap.
	k.ball(Vector3(13, 3.0, 9), Vector3(2.2, -.2, -2.6), k.paint(["2f3040", "3b3c4c", "50505c"], 1.6))
	k.rubble(Vector3(2.4, 0, 1.0), 5.4, 40, ["23283c", "3a4468", "5b678f"], .6)
	k.rubble(Vector3(2.4, 0, 1.2), 5.4, 20, ["4a3430", "74492f", "9a6238"], .55)
	k.model("convoy/convoy_bones", k.on(-10.5, -10), 30, 1.5)
	k.bones("ankylo", k.on(3.2, 4.4), 165, 5.0)
	k.model("reactor/reactor_wreck", k.on(-5.6, -5.4), 40, 1.3)
	k.dino("trex", Vector3(2.0, 1.2, -2.2), -138, {"gear": {"plasma": 3, "armour": 2, "shield": 1}, "team": c, "clip": "attack", "t": .42, "long": 14.5, "bones": {"neck_1": Vector3(0, 0, 10), "neck_2": Vector3(0, 0, 8)}})
	k.dino("raptor", k.on(-1.9, 2.4), -150, {"gear": {"laser": 1}, "team": c, "t": .3, "long": 5.0})
	k.dino("ptera", Vector3(-3.4, 9.6, -9), -135, {"team": c, "clip": "walk", "t": .1, "roll": 12, "long": 8.5})
	k.flag(Vector3(8.6, .8, -5.0), 12.4, c, 1.5, true, k.steel(false))
	# Flares in the team's colour.
	for one in [[-9, -14], [11, -13], [17, -24], [-17, -26]]:
		var p := k.on(one[0], one[1])
		k.beam(p + Vector3(0, 60, 0), p, 4.4, .35, Color(c, .16))
		k.lamp(p + Vector3(0, 1.5, 0), c.to_html(false), 5.0, 9.0)
	k.specks(130, Vector3(-14, 1, -14), Vector3(15, 14, 7), .11, c.lightened(.25).to_html(false), 2.0)
	k.specks(60, Vector3(-14, 1, -14), Vector3(15, 14, 7), .08, "ffd890", 3.0)
	k.look(Vector3(-2.4, 1.5, 15), Vector3(1.6, 4.4, -1), 45, .72, .56)
