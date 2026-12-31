extends SceneTree
# Every army upgrade: what it does in battle and to a run, who it is for, and that it can be
# saved and sent to another player.
#
#   godot --headless --path . --script tests/test_upgrades.gd

const MIDDLE := Vector2i(13, 13)
const FAR := Vector2i(23, 13)

var failures := 0


func _initialize() -> void:
	_test_texts()
	_test_stats()
	_test_blood_scent()
	_test_frenzy()
	_test_hit_and_run()
	_test_roar()
	_test_reactive()
	_test_shield_line()
	_test_earthshaker()
	_test_trample()
	_test_apex()
	_test_high_ground()
	_test_overwatch()
	_test_marked()
	_test_overclock()
	_test_sending()
	_test_rewards()
	_test_hatchery()
	_test_black_market()
	_test_boss_offers()
	_test_old_saves()
	_test_all_together()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)


# A battle on flat grass between [id, hex, gear] entries, where the first side owns some
# upgrades. Every attack rolls `roll`.
func _stage(tech: Array, mine: Array, theirs: Array, roll := 1) -> Match:
	var land := Terrain.new()
	for hex in Terrain.hexes():
		land.cells[hex] = Terrain.GRASS
		land.heights[hex] = 1
	var game := Match.new(land, 1)
	game.roller = func() -> int: return roll
	for side in 2:
		for entry in [mine, theirs][side]:
			var f := Fighter.new({"id": entry[0], "hex": entry[1], "gear": entry[2] if entry.size() > 2 else {}}, side)
			if side == 0:
				Tech.apply(tech, f)
			game.add(f)
	game.start()
	return game


func _lost(f: Fighter) -> float:
	return f.max_hp + f.max_shield + f.max_armour - f.hp - f.shield - f.armour


# What an attack would do to an unarmoured, tough target.
func _bulk(f: Fighter) -> void:
	f.max_hp = 900.0
	f.hp = 900.0


func _factor(game: Match, i: int, target: int, named: String, ranged := false) -> int:
	for factor in game.hit_factors(game.fighters[i], game.fighters[target], game.fighters[i].hex, ranged):
		if factor[0] == named:
			return factor[1]
	return 0


func _of(events: Array, type: String) -> Array:
	return events.filter(func(e: Dictionary) -> bool: return e["type"] == type)


func _next_turn(game: Match) -> void:
	var now := game.turn
	while game.turn == now and game.winner == Match.PLAYING:
		game.apply(game.timeout_command(), game.side)


func _test_texts() -> void:
	for id in Tech.TYPES:
		var info: Dictionary = Tech.TYPES[id]
		_expect(info["info"].length() <= 90 and info["cost"] % 10 == 0, "%s fits its card" % id)
		_expect(Catalog.TYPES.keys().any(func(kind: String) -> bool: return Tech.suits(id, {"id": kind, "gear": {}})), "%s suits somebody" % id)
	_expect(Tech.TYPES.size() == 24 and not Tech.TYPES.has("targeting") and not Tech.TYPES.has("camouflage"), "18 are new and two are gone")
	_expect(not Tech.suits("overwatch", {"id": "raptor", "gear": {}}) and Tech.suits("overwatch", {"id": "raptor", "gear": {"laser": 1}}) and Tech.suits("overwatch", {"id": "dilo", "gear": {}}), "shooters have to be able to shoot")
	_expect(Catalog.group("trike") == "plated" and Tech.suits("roar", {"id": "trike", "gear": {}}), "a trike is plated")
	_expect(Catalog.class_line("ptera").begins_with("Flying skirmisher") and Catalog.class_line("trike").begins_with("Plated") and Catalog.class_line("dilo").begins_with("Skirmisher") and Catalog.class_line("pachy") == "", "classes are named")


func _test_stats() -> void:
	var plain := Fighter.new({"id": "ankylo", "hex": MIDDLE, "gear": {"armour": 2}}, 0)
	var glass := Fighter.new({"id": "ankylo", "hex": MIDDLE, "gear": {"armour": 2}}, 0)
	Tech.apply(["glass"], glass)
	_expect(plain.max_armour > 0.0 and glass.max_armour == 0.0 and glass.armour == 0.0 and glass.move == plain.move + 2 and glass.accuracy == plain.accuracy + 10, "glass fangs")
	var hot := Fighter.new({"id": "trex", "hex": MIDDLE, "gear": {"laser": 1}}, 0)
	var cool := Fighter.new({"id": "trex", "hex": MIDDLE, "gear": {"laser": 1}}, 0)
	Tech.apply(["overclock"], hot)
	_expect(is_equal_approx(hot.damage(false), cool.damage(false) * 1.25) and is_equal_approx(hot.damage(true), cool.damage(true) * 1.25), "overclocked dinos hit harder both ways")
	Tech.apply(Tech.TYPES.keys(), cool)
	_expect("trample" in cool.perks and "high_ground" in cool.perks and not "roar" in cool.perks and not "frenzy" in cool.perks and not "servos" in cool.perks and not cool.plates, "a dino only gets what is for it: %s" % [cool.perks])


func _test_blood_scent() -> void:
	for owned in [["blood_scent"], []]:
		var game := _stage(owned, [["raptor", MIDDLE]], [["compy", Vector2i(14, 13)], ["trex", FAR]])
		var f := game.fighters[0]
		var before := game.move_points(f)
		game.fighters[1].hp = 5.0
		game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
		_expect(game.move_points(f) == before + (2 if not owned.is_empty() else 0), "a kill gives %s 2 more hexes" % [owned])
	var game := _stage(["blood_scent"], [["raptor", MIDDLE], ["trike", Vector2i(5, 5)]], [["trex", Vector2i(14, 13)], ["trex", FAR]])
	game.apply({"type": "attack", "unit": 0, "target": 2}, 0)
	_expect(game.move_points(game.fighters[0]) == game.fighters[0].move, "not a hit")
	game.fighters[0].extra = 2
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(game.fighters[0].extra == 0, "and only for that go")


func _test_frenzy() -> void:
	var game := _stage(["frenzy"], [["raptor", MIDDLE], ["compy", Vector2i(15, 13)], ["trike", Vector2i(3, 3)]], [["dilo", Vector2i(14, 13)], ["dilo", FAR], ["dilo", Vector2i(23, 15)]])
	var foe := game.fighters[3]
	_bulk(foe)
	game.apply({"type": "attack", "unit": 0, "target": 3}, 0)
	_expect(is_equal_approx(_lost(foe), game.fighters[0].attack) and foe.hounded == 1, "the first bite is a plain one")
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 4}, 1)
	var before := _lost(foe)
	_expect(is_equal_approx(game.felt_share(game.fighters[1], foe, false), 1.1) and game.felt_share(game.fighters[2], foe, false) == 1.0, "the pack's next does more, but nobody else's")
	game.apply({"type": "attack", "unit": 1, "target": 3}, 0)
	_expect(is_equal_approx(_lost(foe) - before, game.fighters[1].attack * 1.1) and foe.hounded == 2, "and it does")
	_next_turn(game)
	_expect(foe.hounded == 0, "until the turn ends")


func _test_hit_and_run() -> void:
	# Boxed in by enemies on every side but one, which a friend fills.
	var around := Hex.neighbours(MIDDLE)
	for owned in [["hit_and_run"], []]:
		var game := _stage(owned, [["raptor", MIDDLE]], around.map(func(hex: Vector2i) -> Array: return ["trex", hex]))
		var f := game.fighters[0]
		_expect(game.reachable(f).is_empty(), "surrounded")
		game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
		_expect(game.reachable(f).is_empty() == owned.is_empty(), "it can slip out after a bite with %s" % [owned])
		if owned.is_empty():
			continue
		game.apply({"type": "move", "unit": 0, "hex": game.reachable(f).keys().filter(func(hex: Vector2i) -> bool: return Hex.distance(hex, MIDDLE) == 4)[0]}, 0)
		game.apply({"type": "end", "unit": 0}, 0)
		_expect(f.elusive and _factor(game, 1, 0, "Hit and run") == -15, "and is hard to hit once clear")
	var game := _stage(["hit_and_run"], [["raptor", MIDDLE], ["raptor", Vector2i(3, 3)]], [["trex", Vector2i(14, 13)], ["trex", FAR]])
	game.apply({"type": "attack", "unit": 0, "target": 2}, 0)
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 2}, 1)
	game.apply({"type": "end", "unit": 1}, 0)
	_expect(not game.fighters[0].elusive and not game.fighters[1].elusive, "not beside an enemy, or without attacking")
	game.fighters[0].elusive = true
	_next_turn(game)
	while game.side != 0:
		game.apply(game.timeout_command(), game.side)
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(not game.fighters[0].elusive, "until its next go")


func _test_roar() -> void:
	var game := _stage(["roar"], [["ankylo", MIDDLE], ["raptor", Vector2i(15, 13)], ["trike", Vector2i(14, 12)]], [["trex", Vector2i(14, 13)], ["trex", Vector2i(16, 13)]])
	_expect(_factor(game, 3, 1, "Challenge roar") == -15 and _factor(game, 3, 0, "Challenge roar") == 0 and _factor(game, 3, 2, "Challenge roar") == 0, "enemies beside a plated dino aim worse at others")
	_expect(_factor(game, 4, 1, "Challenge roar") == 0, "but not those further off")
	_expect(_factor(game, 1, 3, "Challenge roar") == 0, "nor friends")


func _test_reactive() -> void:
	var game := _stage(["reactive"], [["trike", MIDDLE], ["raptor", Vector2i(3, 3)]], [["dilo", Vector2i(14, 13)], ["dilo", Vector2i(12, 13)]])
	_expect(game.fighters[0].plates and not game.fighters[1].plates, "only plated dinos have plates")
	var events: Array[Dictionary] = []
	game._attack(game.fighters[2], game.fighters[0], false, events)
	_expect(is_equal_approx(_lost(game.fighters[0]), game.fighters[2].attack * 0.5), "the first hit does half")
	game._attack(game.fighters[2], game.fighters[0], false, events)
	_expect(is_equal_approx(_lost(game.fighters[0]), game.fighters[2].attack * 1.5), "the second does all of it")
	game = _stage(["reactive"], [["trike", MIDDLE]], [["dilo", Vector2i(14, 13)]], 100)
	game._attack(game.fighters[1], game.fighters[0], false, events)
	_expect(game.fighters[0].plates, "a miss doesn't use them up")
	_next_turn(game)
	_expect(game.fighters[0].plates, "nor does time")


func _test_shield_line() -> void:
	var game := _stage(["shield_line"], [["trike", MIDDLE], ["trike", Vector2i(13, 14)], ["raptor", Vector2i(12, 13)], ["trike", Vector2i(20, 3)]], [["trex", Vector2i(14, 13)]])
	var hit: float = game.fighters[4].attack * (1.0 + Match.CRUSH)
	var events: Array[Dictionary] = []
	game._attack(game.fighters[4], game.fighters[0], false, events)
	_expect(is_equal_approx(_lost(game.fighters[0]), hit / 2.0) and is_equal_approx(_lost(game.fighters[1]), hit / 2.0), "two in a line share a bite")
	_expect(_lost(game.fighters[2]) == 0.0 and _lost(game.fighters[3]) == 0.0, "but not others, or those further off")
	_expect(is_equal_approx(events[0]["damage"], hit / 2.0) and events[0]["splash"].size() == 1 and events[0]["splash"][0][0] == 1, "the event says who paid")
	# A blast that catches both: each pays half of both.
	game = _stage(["shield_line"], [["trike", MIDDLE], ["trike", Vector2i(13, 14)]], [["ptera", Vector2i(14, 13), {"bomb": 1}]])
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(Hex.distance(Vector2i(14, 13), Vector2i(13, 14)) == 1 or Hex.distance(Vector2i(14, 13), MIDDLE) == 1, "in the blast")
	var near := game.in_blast(game.fighters[2], game.fighters[2].hex).size()
	var bombed := game.apply({"type": "bomb", "unit": 2}, 1)
	_expect(is_equal_approx(_lost(game.fighters[0]) + _lost(game.fighters[1]), 30.0 * near) and _of(bombed, "bombed")[0]["hits"].size() == 2, "no damage is lost or made up: %s" % [bombed])
	# Sharing can kill a target that the bite itself did not.
	game = _stage(["shield_line"], [["trike", MIDDLE], ["trike", Vector2i(13, 14)]], [["trex", Vector2i(14, 13)]])
	game.fighters[1].hp = 1.0
	events.clear()
	game._attack(game.fighters[2], game.fighters[0], false, events)
	_expect(not game.fighters[1].alive() and game.fighters[0].alive() and events[0]["splash"][0][2], "a weak one in the line can die for another")


func _test_earthshaker() -> void:
	var game := _stage(["earthshaker"], [["trex", MIDDLE], ["raptor", Vector2i(3, 3)]], [["trike", Vector2i(16, 13)], ["trike", FAR]])
	var events := game.apply({"type": "move", "unit": 0, "hex": Vector2i(15, 13)}, 0)
	_expect(game.fighters[2].slowed and not game.fighters[3].slowed and _of(events, "shaken").size() == 1 and _of(events, "shaken")[0]["caught"] == [2], "enemies beside where it stops are slowed")
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(game.fighters[2].move_total() < game.fighters[2].move, "so they move less")
	game.apply({"type": "end", "unit": 2}, 1)
	_expect(not game.fighters[2].slowed, "for one go")
	events = game.apply({"type": "move", "unit": 1, "hex": Vector2i(4, 3)}, 0)
	_expect(_of(events, "shaken").is_empty(), "raptors don't shake the earth")


func _test_trample() -> void:
	# A wall of compies right across the map.
	var wall := range(Terrain.ROWS).map(func(y: int) -> Array: return ["raptor", Vector2i(14, y)])
	for owned in [["trample"], []]:
		var game := _stage(owned, [["trex", MIDDLE], ["trike", Vector2i(3, 3)]], wall + [["trike", FAR]])
		var beyond := Vector2i(15, 13)
		_expect(game.reachable(game.fighters[0]).has(beyond) == not owned.is_empty(), "titans walk through small ones with %s" % [owned])
		_expect(not game.reachable(game.fighters[1]).has(beyond), "but nobody else does")
		if owned.is_empty():
			continue
		_expect(not game.reachable(game.fighters[0]).has(Vector2i(14, 13)), "and they can't stop on one")
		var events := game.apply({"type": "move", "unit": 0, "hex": beyond}, 0)
		var hits: Array = _of(events, "trampled")[0]["hits"]
		_expect(hits.size() == 1 and is_equal_approx(hits[0][1], game.fighters[0].attack * 0.5) and game.fighters[hits[0][0]].trampled, "which hurts it: %s" % [hits])
		events = game.apply({"type": "move", "unit": 0, "hex": MIDDLE}, 0)
		_expect(events.is_empty() or _of(events, "trampled").all(func(e: Dictionary) -> bool: return e["hits"][0][0] != hits[0][0]), "once a turn")
	var game := _stage(["trample"], [["trex", MIDDLE]], range(Terrain.ROWS).map(func(y: int) -> Array: return ["trike", Vector2i(14, y)]))
	_expect(not game.reachable(game.fighters[0]).has(Vector2i(15, 13)), "big ones stand firm")


func _test_apex() -> void:
	var game := _stage(["apex"], [["trex", MIDDLE], ["raptor", Vector2i(3, 3)]], [["compy", Vector2i(14, 13)], ["dilo", Vector2i(17, 13)], ["dilo", Vector2i(18, 13)]])
	var events := game.apply({"type": "attack", "unit": 0, "target": 2}, 0)
	_expect(events[0]["killed"] and _of(events, "cowed").size() == 1 and _of(events, "cowed")[0]["caught"] == [3], "a kill frightens those within 3 hexes: %s" % [events])
	_expect(_factor(game, 3, 0, "Frightened") == -15 and _factor(game, 4, 0, "Frightened") == 0, "who aim worse")
	while game.active != -1:
		game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 3}, 1)
	_expect(not game.fighters[3].scared, "for one go")
	game = _stage(["apex"], [["raptor", MIDDLE]], [["compy", Vector2i(14, 13)], ["dilo", Vector2i(17, 13)]])
	_expect(_of(game.apply({"type": "attack", "unit": 0, "target": 1}, 0), "cowed").is_empty(), "nobody fears a raptor")


func _test_high_ground() -> void:
	for owned in [["high_ground"], []]:
		var game := _stage(owned, [["raptor", MIDDLE, {"plasma": 1}]], [["brachio", Vector2i(15, 13)]])
		_expect(game.felt_share(game.fighters[0], game.fighters[1], true) == 1.0, "nothing on the level")
		game.terrain.heights[MIDDLE] = 1 + int(Terrain.HEIGHT_PER_RANGE)
		_expect(is_equal_approx(game.felt_share(game.fighters[0], game.fighters[1], true), 1.0 if owned.is_empty() else 1.2), "shots from higher up with %s" % [owned])
		_expect(game.felt_share(game.fighters[0], game.fighters[1], false) == 1.0, "but not bites")
		game.apply({"type": "attack", "unit": 0, "target": 1, "ranged": true}, 0)
		_expect(is_equal_approx(_lost(game.fighters[1]), game.fighters[0].damage(true) * 1.1 * (1.0 if owned.is_empty() else 1.2)), "and it is felt")


func _test_overwatch() -> void:
	var laser := {"laser": 1}
	var game := _stage(["overwatch"], [["raptor", MIDDLE, laser], ["raptor", Vector2i(3, 3)]], [["trex", Vector2i(19, 13)], ["trex", Vector2i(23, 20)]])
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(game.fighters[0].watching, "ending without a shot is keeping watch")
	var events := game.apply({"type": "move", "unit": 2, "hex": Vector2i(15, 13)}, 1)
	_expect(events.map(func(e: Dictionary) -> String: return e["type"]) == ["moved", "alert", "attacked", "moved"], "it fires part-way: %s" % [events.map(func(e: Dictionary) -> String: return e["type"])])
	_expect(events[0]["path"][-1] == Vector2i(16, 13) and events[3]["path"][0] == Vector2i(16, 13) and events[2]["unit"] == 0 and events[2]["ranged"] and _lost(game.fighters[2]) > 0.0, "as soon as it is in range")
	_expect(not game.fighters[0].watching and game.fighters[2].hex == Vector2i(15, 13), "once, and the walk goes on")
	_expect(Wire.valid_events(events, game.terrain, 4), "which can be sent")
	game.apply({"type": "end", "unit": 2}, 1)
	game.apply({"type": "end", "unit": 1}, 0)
	_expect(not game.fighters[1].watching, "it takes a gun")

	# A shot that kills stops it there, and its go is over.
	game = _stage(["overwatch"], [["raptor", MIDDLE, laser], ["raptor", Vector2i(3, 3)]], [["trex", Vector2i(19, 13)], ["trex", Vector2i(23, 20)]])
	game.fighters[2].hp = 1.0
	game.apply({"type": "end", "unit": 0}, 0)
	events = game.apply({"type": "move", "unit": 2, "hex": Vector2i(15, 13)}, 1)
	_expect(not game.fighters[2].alive() and events[-1]["type"] == "attacked" and game.active == -1 and game.side == 0, "it can be killed on the way")

	# Not after shooting, and its next go ends the watch.
	game = _stage(["overwatch"], [["raptor", MIDDLE, laser]], [["trex", Vector2i(15, 13)]])
	game.apply({"type": "attack", "unit": 0, "target": 1, "ranged": true}, 0)
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(not game.fighters[0].watching, "no watch after a shot")
	game.fighters[0].watching = true
	_next_turn(game)
	while game.side != 0:
		game.apply(game.timeout_command(), game.side)
	game.apply({"type": "bristle", "unit": 0}, 0)
	game.apply({"type": "move", "unit": 0, "hex": game.reachable(game.fighters[0]).keys()[0]}, 0)
	_expect(not game.fighters[0].watching, "its own go ends it")

	# A raptor that leaps in is shot at before it bites.
	game = _stage(["overwatch"], [["raptor", MIDDLE, laser]], [["raptor", Vector2i(16, 13)], ["trex", FAR]])
	game.apply({"type": "end", "unit": 0}, 0)
	game.fighters[1].hp = 1.0
	events = game.apply({"type": "pounce", "unit": 1, "target": 0}, 1)
	_expect(not game.fighters[1].alive() and _lost(game.fighters[0]) == 0.0 and events[-1]["unit"] == 0, "even a pounce: %s" % [events])


func _test_marked() -> void:
	var game := _stage(["marked"], [["raptor", MIDDLE, {"laser": 1}], ["trike", Vector2i(15, 14)]], [["brachio", Vector2i(15, 13)]])
	_expect(_factor(game, 1, 2, "Marked") == 0, "nothing to start with")
	game.apply({"type": "attack", "unit": 0, "target": 2, "ranged": true}, 0)
	_expect(game.fighters[2].marked and _factor(game, 1, 2, "Marked") == 0, "a shot marks it, for those with a gun")
	_expect(_factor(game, 0, 2, "Marked") == 15 or not "marked" in game.fighters[0].perks, "for a bite")
	_expect(_factor(game, 0, 2, "Marked", true) == 0, "not for a shot")
	game.fighters[1].perks.append("marked")
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 2}, 1)
	game.apply({"type": "attack", "unit": 1, "target": 2}, 0)
	_expect(not game.fighters[2].marked, "once")


func _test_overclock() -> void:
	# Three in a row: the first dies, and takes the rest with it.
	var game := _stage(["overclock"], [["compy", MIDDLE], ["compy", Vector2i(12, 13)], ["compy", Vector2i(11, 13)], ["trex", Vector2i(3, 3)]], [["trex", Vector2i(14, 13)], ["trike", FAR]])
	game.apply({"type": "end", "unit": 3}, 0)
	var events := game.apply({"type": "attack", "unit": 4, "target": 0}, 1)
	_expect(_of(events, "burst").size() == 3 and game.living(0).size() == 1, "one sets off the next: %s" % [_of(events, "burst").size()])
	_expect(is_equal_approx(_lost(game.fighters[4]), 20.0) and _lost(game.fighters[5]) == 0.0, "and hurts the one that did it")
	_expect(game.bodies(MIDDLE).is_empty() and Wire.valid_events(events, game.terrain, 6), "nothing is left to eat")
	# The last two blow each other up.
	game = _stage(["overclock"], [["compy", MIDDLE]], [["trex", Vector2i(14, 13)]])
	game.fighters[1].hp = 5.0
	game.apply({"type": "end", "unit": 0}, 0)
	events = game.apply({"type": "attack", "unit": 1, "target": 0}, 1)
	_expect(game.winner == Match.DRAW and events[-1]["type"] == "over", "which can end the battle for everyone")
	# Leaving isn't dying.
	game = _stage(["overclock"], [["compy", MIDDLE], ["raptor", Vector2i(12, 13)]], [["trex", Vector2i(14, 13)]])
	game.fighters[1].owner = 1
	events = game.withdraw(1, -1)
	events += game.apply(game.timeout_command(), game.side)
	_expect(_of(events, "burst").is_empty(), "dinos that leave don't explode")


# Everything an upgrade changes survives being sent, and nonsense is refused.
func _test_sending() -> void:
	var game := _stage(Tech.TYPES.keys(), [["raptor", MIDDLE, {"laser": 1}], ["trike", Vector2i(3, 3)]], [["trex", Vector2i(15, 13)]])
	var changes := {"extra": 2, "hounded": 3, "elusive": true, "plates": true, "trampled": true, "scared": true, "watching": true, "marked": true}
	for key in changes:
		game.fighters[0].set(key, changes[key])
	var state: Dictionary = bytes_to_var(var_to_bytes(game.to_state()))
	var copy := _stage(Tech.TYPES.keys(), [["raptor", MIDDLE, {"laser": 1}], ["trike", Vector2i(3, 3)]], [["trex", Vector2i(15, 13)]])
	_expect(copy.load_state(state) and copy.to_state() == game.to_state() and changes.keys().all(func(key: String) -> bool: return copy.fighters[0].get(key) == changes[key]), "a copy is told all of it")
	for k in range(17, 25):
		for wrong in [-1, "x", null, 5000]:
			var bad: Dictionary = state.duplicate(true)
			bad["fighters"][0][k] = wrong
			_expect(not copy.load_state(bad), "%s is refused at %d" % [wrong, k])
	var good := {"type": "burst", "unit": 0, "hits": [[1, 4.0, true]]}
	_expect(Wire.valid_events([good, {"type": "alert", "unit": 1}, {"type": "cowed", "unit": 0, "caught": [1]}], game.terrain, 3), "events pass")
	for bad in [{"type": "burst", "unit": 9, "hits": []}, {"type": "burst", "unit": 0, "hits": [[9, 1.0, true]]}, {"type": "trampled", "unit": 0, "hits": [[1, NAN, true]]},
			{"type": "shaken", "unit": 0, "caught": [7]}, {"type": "alert", "unit": -1}, {"type": "cowed", "unit": 0}]:
		_expect(not Wire.valid_events([bad], game.terrain, 3), "%s is refused" % bad)


# --- The run

func _begin(p_seed: int, starters := ["strike"]) -> Campaign:
	var run := Campaign.begin(starters, p_seed)
	run.saves = false
	return run


# Win or lose the first fight of a run that owns some upgrades.
func _after_fight(tech: Array, victory: bool, fallen: Array, wrecks := 0) -> Array:
	var run := _begin(4)
	run.tech.assign(tech)
	run.travel(0)
	run.stop()["objective"] = "defend"
	return [run, run.finish_fight(victory, fallen, wrecks)]


func _test_rewards() -> void:
	var plain: int = _after_fight([], true, [])[1]["gold"]
	_expect(_after_fight(["blood_money"], true, [])[1]["gold"] == plain * 2 and _after_fight(["blood_money", "bonds"], true, [])[1]["gold"] == (plain + 20) * 2, "blood money doubles a victory")
	_expect(_after_fight(["blood_money"], false, [])[1]["gold"] == Campaign.LOSS_GOLD, "but not a loss")
	var bled := _after_fight(["blood_money"], true, [0, 2])
	_expect(bled[0].roster.size() == 3 and bled[1]["dead"].size() == 2 and bled[1]["wounded"].is_empty(), "and the fallen are gone at once")
	var dug := _after_fight(["salvage"], true, [], 3)
	_expect(dug[1]["gold"] == plain + 15 and dug[1]["salvage"] == 15 and dug[0].gold == Campaign.START_GOLD + plain + 15 and Campaign.is_result(dug[1]), "salvage pays for each")
	_expect(_after_fight([], true, [], 3)[1]["gold"] == plain, "but only with a crew")
	var land := Terrain.new()
	land.generate(3)
	var game := Mission.new(land, 1, "defend")
	for entry in [["raptor", {}, 1, 0.0], ["raptor", {"laser": 1}, 1, 0.0], ["raptor", {"shield": 1}, 1, 5.0], ["raptor", {"laser": 1}, 0, 0.0]]:
		game.add(Fighter.new({"id": entry[0], "hex": Terrain.MIDDLE, "gear": entry[1]}, entry[2]))
		game.fighters[-1].hp = entry[3]
	_expect(game.wrecks() == 1, "only dead enemies with attachments count")


func _test_hatchery() -> void:
	for case in [[["strike"], false], [["strike", "herd"], false], [["strike"], true]]:
		var run := _begin(9, case[0])
		run.tech.assign(["hatchery"])
		while case[1] and run.army(0).size() < Campaign.ARMY_LIMIT[1]:
			run.roster.append(Campaign.new_dino("compy"))
		run.travel(0)
		run.stop()["objective"] = "rescue"
		var result := run.finish_fight(true, [])
		var size := run.roster.size()
		_expect(result["hatched"].is_empty() and run.eggs.size() == run.players and run.eggs.all(func(ids: Array) -> bool: return ids.size() == 2 and ids[0] != ids[1]), "each player has two to choose from: %s" % [run.eggs])
		_expect(run.choices().is_empty(), "before going on")
		_expect(not run.hatch(0, 2) and not run.hatch(0, -1) and not run.hatch(0, "x") and not run.hatch(0, null), "nonsense is refused")
		var again := Campaign.from_data(bytes_to_var(var_to_bytes(run.to_data())))
		_expect(again != null and again.eggs == run.eggs, "the choice survives saving")
		var gold := run.purses[0]
		var id: String = run.eggs[0][1]
		_expect(run.hatch(0, 1) and not run.hatch(0, 0), "one can be chosen, once")
		if case[1]:
			_expect(run.roster.size() == size and run.purses[0] == gold + Catalog.cost(id), "or its price with a full army")
		else:
			_expect(run.roster.size() == size + 1 and run.roster[-1]["id"] == id and run.roster[-1]["owner"] == 0, "and it joins")
		if run.players == 2:
			_expect(run.choices().is_empty() and run.hatch(1, 0) and run.roster[-1]["owner"] == 1, "both have to choose")
		_expect(not run.choices().is_empty(), "then the run goes on")
	for bad in [[[]], [["trex"]], [["trex", "dragon"]], [[1, 2]], "eggs", [[], []]]:
		var data := _begin(9).to_data()
		data["eggs"] = bad
		_expect((Campaign.from_data(data) == null) == (bad is String or bad != [[]]), "eggs %s" % [bad])


# A run that has just got to a tech shop.
func _at_shop(p_seed: int, tech: Array) -> Campaign:
	var run := _begin(p_seed)
	run.tech.assign(tech)
	run.world[0][0][0]["kind"] = "tech"
	run.travel(0)
	run.gold = 1000
	return run


func _test_black_market() -> void:
	_expect(_at_shop(1, []).shop()["special"] == "", "nothing without contacts")
	for p_seed in 40:
		var run := _at_shop(p_seed, ["black_market"])
		var item: String = run.shop()["special"]
		_expect(not item in run.shop()["stock"] and Gear.max_tier(item) >= 2, "something the shop hasn't got: %s" % item)
		_expect(run._is_shop(run.shop()), "and can be saved")
		var size: int = run.roster[0]["gear"].size()
		_expect(not run.act(0, {"type": "special", "index": 99}) and run.act(0, {"type": "special", "index": 0}), "it can be bought")
		_expect(run.roster[0]["gear"].size() == size + 1 and run.roster[0]["gear"][item] == 2 and run.gold == 960 and run.shop()["special"] == "", "at tier II for 40 gold")
		_expect(not run.act(0, {"type": "special", "index": 1}), "once")
	var run := _at_shop(5, ["black_market"])
	run.shop()["special"] = "laser"
	run.roster[0]["gear"] = {"plasma": 1}
	run.roster[1]["gear"] = {"laser": 1}
	run.roster[2]["gear"] = {"laser": 2}
	_expect(run.special_price(0) == 20 and run.can_fit_special(1) and not run.can_fit_special(2), "old weapons are traded in, and it has to be better")
	run.act(0, {"type": "special", "index": 0})
	_expect(run.roster[0]["gear"] == {"laser": 2}, "it takes the old one's place")
	run = _at_shop(5, ["black_market"])
	run.gold = 39
	_expect(not run.act(0, {"type": "special", "index": 0}), "for gold only")
	run = _at_shop(6, [])
	run.shop()["tech"][0] = "black_market"
	run.act(0, {"type": "tech", "id": "black_market"})
	_expect(run.shop()["special"] != "", "buying the contacts pays off at once")
	for bad in ["dragon", "implant", 4]:
		var held := run.shop().duplicate(true)
		held["special"] = bad
		_expect(not run._is_shop(held), "%s isn't for sale" % [bad])


func _test_boss_offers() -> void:
	for case in [["trex", "titan"], ["ankylo", "plated"], ["compy", "swarm"]]:
		for p_seed in 60:
			var run := _begin(p_seed)
			run.roster.assign([Campaign.new_dino(case[0])])
			run.row = 6
			run.travel(0)
			run.finish_fight(true, [])
			_expect(run.spoils.size() == 3 and Tech.TYPES[run.spoils[0]].get("for", "") == case[1] \
					and run.spoils.all(func(id: String) -> bool: return Tech.suits(id, run.roster[0])), "a boss has something for a %s: %s" % [case[0], run.spoils])
	# With little left, it offers what there is.
	var run := _begin(1)
	run.roster.assign([Campaign.new_dino("trex")])
	run.tech.assign(Tech.TYPES.keys().filter(func(id: String) -> bool: return not id in ["roar", "frenzy"]))
	run.row = 6
	run.travel(0)
	run.finish_fight(true, [])
	_expect(run.spoils.size() == 2, "even if it is of no use")


# A run from before owned one of the retired upgrades, and another was on offer.
func _test_old_saves() -> void:
	# One of the paths leads to a real shop, which loading makes again.
	var run := _begin(5)
	while run.state != Campaign.AT or run.stop()["kind"] != "tech":
		if run.state == Campaign.AT:
			run.stop()["shops"] = []
			run.leave()
		var row: Array = run.rows_here()[run.row + 1]
		var lanes := run.choices()
		var shops := lanes.filter(func(n: int) -> bool: return row[n]["kind"] == "tech")
		run.travel(lanes[0] if shops.is_empty() else shops[0])
	run.gold = 100
	var old: Dictionary = run.to_data().duplicate(true)
	old.merge({"version": 4, "tech": ["servos", "targeting", "weary"], "spoils": ["camouflage", "claws", "targeting"]}, true)
	old.erase("eggs")
	old["shops"][0].erase("special")
	old["shops"][0]["tech"] = ["camouflage", "hide"]
	var again := Campaign.from_data(Campaign._updated(old))
	_expect(again != null and again.tech == ["servos", "weary"] and again.gold == 190, "it is paid back")
	_expect(again != null and again.spoils == ["high_ground", "claws", "marked"] and again.shop()["tech"] == ["high_ground", "hide"], "and others are on offer")


# Whole battles with every upgrade there is, to catch anything that gets stuck or breaks. A copy
# follows along from what is sent.
func _test_all_together() -> void:
	var seen := {}
	for p_seed in 14:
		seed(p_seed)
		var land := Terrain.new()
		land.generate(p_seed)
		var game := BotMission.new(land, p_seed, Objective.FIGHTS[p_seed % Objective.FIGHTS.size()])
		var copy := BotMission.new(land, p_seed, game.objective)
		var taken := {}
		for side in 2:
			for id: String in Catalog.TYPES:
				var cols := Terrain.PLAYER_COLS if side == 0 else Mission.ENEMY_START_COLS
				var entry := {"id": id, "gear": [{}, {"laser": 1}, {"rockets": 1}][randi() % 3], "hex": game.free_hex(Vector2i(cols.x + randi() % 4, 4 + randi() % 19), cols, id, taken)}
				taken[entry["hex"]] = true
				for each: Mission in [game, copy]:
					var f := Fighter.new(entry, side)
					if side == 0:
						Tech.apply(Tech.TYPES.keys(), f)
					each.add(f)
		if game.objective == "escort":
			for each: Mission in [game, copy]:
				each.add(Fighter.new({"id": "convoy", "hex": game.free_hex(game.sites[0], Terrain.PLAYER_COLS, "convoy", taken), "gear": {}, "owner": Fighter.ANYONE}, 0))
		game.start()
		var commands := 0
		while game.winner == Match.PLAYING and commands < 3000:
			var command: Dictionary = (game.bot_choose() if game.side == 0 else Ai.choose(game))[0]
			var events := game.apply(command, game.side)
			commands += 1
			for event in events:
				seen[event["type"]] = true
			if not Wire.valid_events(events, land, game.fighters.size()):
				_expect(false, "events can be sent: %s" % [events])
			if not copy.load_state(bytes_to_var(var_to_bytes(game.to_state()))) or copy.to_state() != game.to_state():
				_expect(false, "battle %d can be followed" % p_seed)
				break
			var places := {}
			for f in game.living(0) + game.living(1):
				_expect(not places.has(f.hex), "one to a hex")
				places[f.hex] = true
		_expect(game.winner != Match.PLAYING, "battle %d ends" % p_seed)
	for type in ["alert", "trampled", "shaken", "cowed", "burst"]:
		_expect(seen.has(type), "%s comes up in play" % type)
