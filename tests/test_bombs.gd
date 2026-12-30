extends SceneTree
# Bombs and rocket splash damage: who they hurt, that a bomb goes off once, what a kamikaze
# costs, how the computer uses them, and that they can be sent to another player.
#
#   godot --headless --path . --script tests/test_bombs.gd

var failures := 0


func _initialize() -> void:
	_test_splash()
	_test_drop()
	_test_kamikaze()
	_test_endings()
	_test_computer()
	_test_sending()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


# A battle on flat grass between {id, hex, gear} entries, where every attack hits.
func _stage(mine: Array, theirs: Array, objective := "") -> Match:
	var land := Terrain.new()
	for hex in Terrain.hexes():
		land.cells[hex] = Terrain.GRASS
		land.heights[hex] = 1
	var game: Match = Match.new(land, 1) if objective == "" else Mission.new(land, 1, objective)
	game.roller = func() -> int: return 1
	for side in 2:
		for entry in [mine, theirs][side]:
			game.add(Fighter.new({"id": entry[0], "hex": entry[1], "gear": entry[2]}, side))
	game.start()
	return game


func _lost(f: Fighter) -> float:
	return f.max_hp + f.max_shield + f.max_armour - f.hp - f.shield - f.armour


func _test_splash() -> void:
	var crowd := [["brachio", Vector2i(14, 13), {}], ["brachio", Vector2i(15, 13), {}], ["brachio", Vector2i(16, 13), {}]]
	var mine := [["raptor", Vector2i(12, 13), {"rockets": 1}], ["compy", Vector2i(13, 13), {}]]
	var game := _stage(mine, crowd)
	var events := game.apply({"type": "attack", "unit": 0, "target": 2, "ranged": true}, 0)
	var direct := _lost(game.fighters[2])
	_expect(direct > 0.0 and is_equal_approx(_lost(game.fighters[3]), direct * 0.5), "the neighbour takes half")
	_expect(_lost(game.fighters[4]) == 0.0, "but not the one behind it")
	_expect(_lost(game.fighters[1]) == 0.0, "nor a friend beside the target")
	_expect(events[0]["splash"].size() == 1 and events[0]["splash"][0][0] == 3, "it is reported")
	game = _stage(mine, crowd)
	game.roller = func() -> int: return 100
	game.apply({"type": "attack", "unit": 0, "target": 2, "ranged": true}, 0)
	_expect(_lost(game.fighters[3]) == 0.0, "a miss splashes nobody")
	mine[0][2] = {"laser": 1}
	game = _stage(mine, crowd)
	game.apply({"type": "attack", "unit": 0, "target": 2, "ranged": true}, 0)
	_expect(_lost(game.fighters[2]) > 0.0 and _lost(game.fighters[3]) == 0.0, "lasers don't splash")


func _test_drop() -> void:
	var game := _stage([["ptera", Vector2i(13, 13), {"bomb": 2}], ["raptor", Vector2i(13, 12), {}]],
			[["brachio", Vector2i(14, 13), {}], ["brachio", Vector2i(12, 13), {}], ["brachio", Vector2i(16, 13), {}]])
	var bomber := game.fighters[0]
	_expect(game.check({"type": "bomb", "unit": 1}, 0) != "", "no bomb, no bang")
	var events := game.apply({"type": "bomb", "unit": 0}, 0)
	_expect(bomber.alive() and _lost(bomber) == 0.0 and not bomber.armed, "a flyer drops it and lives")
	_expect(is_equal_approx(_lost(game.fighters[2]), 50.0) and is_equal_approx(_lost(game.fighters[3]), 50.0), "both beside it are hurt")
	_expect(_lost(game.fighters[4]) == 0.0 and _lost(game.fighters[1]) == 0.0, "nobody else is")
	_expect(events[0]["type"] == "bombed" and not events[0]["lost"] and bomber.acted, "and that is its action")
	game.apply({"type": "end", "unit": 0}, 0)
	bomber.ready = true
	game.side = 0
	_expect(game.check({"type": "bomb", "unit": 0}, 0).contains("no bomb"), "one a battle")

	# Flying in first, then dropping.
	game = _stage([["ptera", Vector2i(8, 13), {"bomb": 1}]], [["brachio", Vector2i(14, 13), {}]])
	_expect(game.check({"type": "bomb", "unit": 0}, 0).contains("next to"), "it needs somebody to hit")
	game.apply({"type": "move", "unit": 0, "hex": Vector2i(13, 13)}, 0)
	game.apply({"type": "bomb", "unit": 0}, 0)
	_expect(is_equal_approx(_lost(game.fighters[1]), 30.0), "a bombing run")


func _test_kamikaze() -> void:
	var game := _stage([["compy", Vector2i(13, 13), {"bomb": 1}], ["raptor", Vector2i(5, 13), {}]], [["brachio", Vector2i(14, 13), {}]])
	var events := game.apply({"type": "bomb", "unit": 0}, 0)
	_expect(not game.fighters[0].alive() and events[0]["lost"], "anything on foot goes up with it")
	_expect(is_equal_approx(_lost(game.fighters[2]), 60.0), "for twice the damage")
	_expect(game.winner == Match.PLAYING, "the others fight on")


func _test_endings() -> void:
	var pair := [[["compy", Vector2i(13, 13), {"bomb": 3}]], [["compy", Vector2i(14, 13), {}]]]
	var game := _stage(pair[0], pair[1])
	game.apply({"type": "bomb", "unit": 0}, 0)
	_expect(game.winner == Match.DRAW, "nobody left is a draw in a 1v1")
	game = _stage(pair[0], pair[1], "defend")
	game.apply({"type": "bomb", "unit": 0}, 0)
	_expect(game.winner == 0, "taking the last enemy with you wins a mission")
	game = _stage(pair[0], pair[1] + [["compy", Vector2i(20, 13), {}]], "defend")
	game.apply({"type": "bomb", "unit": 0}, 0)
	_expect(game.winner == 1, "but not if there are more")


func _test_computer() -> void:
	var crowd := [["trike", Vector2i(12, 13), {}], ["trike", Vector2i(12, 12), {}], ["trike", Vector2i(12, 14), {}]]
	var game := _stage(crowd, [["ptera", Vector2i(16, 13), {"bomb": 3}]], "defend") as Mission
	game.side = 1
	_expect(Ai.choose(game)[-1]["type"] == "bomb", "the computer bombs a crowd")
	game = _stage(crowd, [["compy", Vector2i(14, 13), {"bomb": 3}]], "defend") as Mission
	game.side = 1
	_expect(Ai.choose(game)[-1]["type"] == "bomb", "and gives up a compy for one")
	game.fighters[3].boss = true
	_expect(Ai.choose(game)[-1]["type"] != "bomb", "but never its leader")
	game = _stage([["compy", Vector2i(12, 13), {}]], [["trex", Vector2i(14, 13), {"bomb": 1}]], "defend") as Mission
	game.side = 1
	_expect(Ai.choose(game)[-1]["type"] == "attack", "nor a T-rex for a compy")


func _test_sending() -> void:
	var sides := [[["ptera", Vector2i(13, 13), {"bomb": 1}]], [["brachio", Vector2i(14, 13), {}]]]
	var game := _stage(sides[0], sides[1])
	var events := game.apply({"type": "bomb", "unit": 0}, 0)
	_expect(Wire.valid_events(events, game.terrain, 2), "a bomb can be sent")
	var copy := _stage(sides[0], sides[1])
	_expect(copy.load_state(game.to_state()) and not copy.fighters[0].armed and copy.to_state() == game.to_state(), "and so can having used it")
	for hits in [[4], [[9, 1.0, false]], [[0, NAN, false]], [[0, 1.0]], [[0, 1.0, 3]]]:
		_expect(not Wire.valid_events([{"type": "bombed", "unit": 0, "hits": hits, "lost": false}], game.terrain, 2), "nonsense is refused")
	_expect(Gear.is_valid({"bomb": 3, "rockets": 1}) and not Gear.is_valid({"bomb": 4}), "a bomb goes with a weapon")


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
