extends SceneTree
# What a dino can do when activated: movement before and after its attacks or other action. How
# many attacks it gets is in test_attacks.gd. Also the
# raptors' pack tactics and the stegosaurus's Bristle.
#
#   godot --headless --path . --script tests/test_activation.gd

const MIDDLE := Vector2i(13, 13)

var failures := 0


func _initialize() -> void:
	_test_moving()
	_test_acting()
	_test_range()
	_test_pack()
	_test_bristle()
	_test_reflecting()
	_test_computer()
	_test_sending()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


# A battle on flat grass between [id, hex] entries. Every attack rolls `roll`.
func _stage(mine: Array, theirs: Array, roll := 1, objective := "") -> Match:
	var land := Terrain.new()
	for hex in Terrain.hexes():
		land.cells[hex] = Terrain.GRASS
		land.heights[hex] = 1
	var game: Match = Match.new(land, 1) if objective == "" else Mission.new(land, 1, objective)
	game.roller = func() -> int: return roll
	for side in 2:
		for entry in [mine, theirs][side]:
			game.add(Fighter.new({"id": entry[0], "hex": entry[1], "gear": {}}, side))
	game.start()
	return game


func _lost(f: Fighter) -> float:
	return f.max_hp + f.max_shield + f.max_armour - f.hp - f.shield - f.armour


# A hex some distance from another that a dino can get to.
func _step_away(game: Match, f: Fighter, distance: int) -> Vector2i:
	return game.reachable(f).keys().filter(func(hex: Vector2i) -> bool: return Hex.distance(hex, f.hex) == distance)[0]


func _test_moving() -> void:
	var game := _stage([["raptor", Vector2i(3, 13)], ["raptor", Vector2i(8, 5)]], [["brachio", Vector2i(23, 13)]])
	var f := game.fighters[0]
	_expect(game.move_points(f) == f.move, "a full move to begin with")
	game.apply({"type": "move", "unit": 0, "hex": _step_away(game, f, 2)}, 0)
	_expect(game.active == 0 and f.ready and game.move_points(f) == f.move - 2, "what is left can still be used")
	_expect(game.check({"type": "move", "unit": 1, "hex": Vector2i(4, 5)}, 0) != "", "but nobody else can go first")
	_expect(not game.reachable(f).keys().any(func(hex: Vector2i) -> bool: return Hex.distance(hex, f.hex) > f.move - 2), "and no further than that")
	game.apply({"type": "move", "unit": 0, "hex": _step_away(game, f, f.move - 2)}, 0)
	_expect(game.active == -1 and not f.ready and game.side == 1 and f.used == 0, "with no move left and nobody near, it is over")
	for id in Catalog.TYPES:
		_expect(Catalog.get_type(id)["move"] > 0, "%s can move" % id)


func _test_acting() -> void:
	var game := _stage([["raptor", Vector2i(10, 13)]], [["brachio", MIDDLE], ["brachio", Vector2i(20, 20)]])
	var f := game.fighters[0]
	game.apply({"type": "move", "unit": 0, "hex": Vector2i(12, 13)}, 0)
	game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	_expect(_lost(game.fighters[1]) > 0.0 and game.active == 0 and f.acted, "it is still going after attacking")
	_expect(game.check({"type": "attack", "unit": 0, "target": 1}, 0) != "", "one action each")
	_expect(game.move_points(f) == f.move - 2, "the move is shared between before and after")
	game.apply({"type": "move", "unit": 0, "hex": _step_away(game, f, f.move - 2)}, 0)
	_expect(game.active == -1 and game.side == 1 and not f.acted, "moving off afterwards ends it")
	game = _stage([["raptor", Vector2i(12, 13)]], [["brachio", MIDDLE]])
	game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(game.side == 1 and Hex.distance(game.fighters[0].hex, MIDDLE) == 1, "it doesn't have to move")
	# Standing still, winning and using the whole move first.
	game = _stage([["raptor", Vector2i(12, 13)]], [["compy", MIDDLE]])
	game.fighters[1].hp = 1.0
	game.fighters[1].shield = 0.0
	game.fighters[1].armour = 0.0
	var events := game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	_expect(game.winner == 0 and events[-1]["type"] == "over", "winning ends it at once")
	game = _stage([["raptor", Vector2i(6, 13)]], [["brachio", MIDDLE], ["brachio", Vector2i(20, 20)]])
	game.apply({"type": "move", "unit": 0, "hex": Vector2i(12, 13)}, 0)
	_expect(game.active == 0 and game.move_points(game.fighters[0]) == 0, "a full move leaves the action")
	game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	_expect(game.active == -1, "and then it is over")


func _test_range() -> void:
	var game := _stage([["dilo", MIDDLE]], [["brachio", Vector2i(23, 13)]])
	var f := game.fighters[0]
	for ranged: bool in [false, true]:
		var hexes := game.range_hexes(f, ranged)
		_expect(not f.hex in hexes and hexes.size() == (18 if ranged else 6), "a range to show")
		for hex: Vector2i in game.terrain.cells:
			if hex != f.hex:
				game.fighters[1].hex = hex
				_expect((hex in hexes) == game.can_hit(f, game.fighters[1], f.hex, ranged), "the range shown is the range at %s" % hex)


func _test_pack() -> void:
	var around := Hex.neighbours(MIDDLE)
	var mine := [["raptor", around[0]], ["raptor", around[1]], ["raptor", around[2]], ["compy", around[3]], ["raptor", Vector2i(8, 5)]]
	var game := _stage(mine, [["trex", MIDDLE], ["raptor", around[4]]])
	var foe := game.fighters[5]
	var bonus := func(i: int) -> int:
		var found := game.hit_factors(game.fighters[i], foe, game.fighters[i].hex).filter(func(factor: Array) -> bool: return factor[0] == "Pack tactics")
		return 0 if found.is_empty() else found[0][1]
	var each := Ability.value("raptor", "pack", false)
	_expect(bonus.call(0) == each * 2, "two other raptors beside it")
	_expect(bonus.call(3) == 0, "only raptors get it")
	_expect(bonus.call(4) == each * 3, "one further off counts all three")
	game.fighters[1].hp = 0.0
	_expect(bonus.call(0) == each, "the dead don't help")


func _test_bristle() -> void:
	var game := _stage([["stego", MIDDLE], ["raptor", Vector2i(8, 5)]], [["trex", Vector2i(14, 13)]])
	var stego := game.fighters[0]
	var foe := game.fighters[2]
	_expect(game.check({"type": "bristle", "unit": 1}, 0) != "", "only a stegosaurus can")
	var before := game.hit_chance(foe, stego, foe.hex)
	var events := game.apply({"type": "bristle", "unit": 0}, 0)
	_expect(stego.bristling and stego.acted and events[0]["type"] == "bristled", "it uses the action")
	_expect(game.check({"type": "attack", "unit": 0, "target": 2}, 0) != "", "so it can't attack too")
	_expect(game.hit_chance(foe, stego, foe.hex) == before - Match.BRISTLE_COVER, "it is harder to hit")
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "attack", "unit": 2, "target": 0}, 1)
	var braced := _lost(stego)
	var plain := _stage([["stego", MIDDLE]], [["trex", Vector2i(14, 13)]])
	plain.apply({"type": "end", "unit": 0}, 0)
	plain.apply({"type": "attack", "unit": 1, "target": 0}, 1)
	_expect(braced > 0.0 and braced < _lost(plain.fighters[0]), "and to hurt: %d, not %d" % [braced, _lost(plain.fighters[0])])
	_expect(_lost(foe) == 0.0, "a hit isn't reflected")
	# It lasts through the new turn, until the stegosaurus is next activated.
	while game.turn == 1:
		game.apply(game.timeout_command(), game.side)
	_expect(stego.bristling, "it lasts")
	while game.side == 1:
		game.apply(game.timeout_command(), 1)
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(not stego.bristling, "until its next go")


func _test_reflecting() -> void:
	var sides := [[["stego", MIDDLE]], [["trex", Vector2i(14, 13)], ["compy", Vector2i(20, 20)]]]
	var game := _stage(sides[0], sides[1], 100)
	game.apply({"type": "end", "unit": 0}, 0)
	var events := game.apply({"type": "attack", "unit": 1, "target": 0}, 1)
	_expect(events[0]["reflected"] == 0.0 and _lost(game.fighters[1]) == 0.0, "nothing to fear without spikes")
	game = _stage(sides[0], sides[1], 100)
	game.apply({"type": "bristle", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 0}, 0)
	var foe := game.fighters[1]
	events = game.apply({"type": "attack", "unit": 1, "target": 0}, 1)
	_expect(not events[0]["hit"] and _lost(game.fighters[0]) == 0.0, "a miss")
	_expect(is_equal_approx(_lost(foe), foe.attack * Match.BRISTLE_REFLECT) and is_equal_approx(events[0]["reflected"], _lost(foe)), "comes back at the attacker")
	# It can kill, which ends the attacker's go, and the battle if it was the last.
	for last in [false, true]:
		game = _stage(sides[0], sides[1].slice(0, 1) if last else sides[1], 100)
		game.apply({"type": "bristle", "unit": 0}, 0)
		game.apply({"type": "end", "unit": 0}, 0)
		game.fighters[1].hp = 1.0
		game.fighters[1].shield = 0.0
		game.fighters[1].armour = 0.0
		events = game.apply({"type": "attack", "unit": 1, "target": 0}, 1)
		_expect(events[0]["fell"] and game.active == -1 and game.winner == (0 if last else Match.PLAYING), "an attacker can fall to it")


func _test_computer() -> void:
	# A ranged dino attacks, then backs off.
	var game := _stage([["brachio", Vector2i(14, 13)], ["brachio", Vector2i(8, 5)]], [["dilo", Vector2i(16, 13)]], 1, "demolition") as Mission
	game.side = 1
	var kinds := []
	while game.side == 1 and kinds.size() < 20:
		for command in Ai.choose(game):
			kinds.append(command["type"])
			game.apply(command, 1)
	_expect("attack" in kinds and kinds[-1] in ["move", "end"] and Hex.distance(game.fighters[2].hex, Vector2i(14, 13)) > 1, "the computer keeps its distance: %s" % [kinds])
	# A stegosaurus with nobody in reach gets ready for them.
	game = _stage([["brachio", Vector2i(5, 13)]], [["stego", MIDDLE]], 1, "demolition") as Mission
	game.side = 1
	kinds = []
	while game.side == 1 and kinds.size() < 20:
		for command in Ai.choose(game):
			kinds.append(command["type"])
			game.apply(command, 1)
	_expect("bristle" in kinds or "attack" in kinds, "a stegosaurus doesn't waste its go: %s" % [kinds])


func _test_sending() -> void:
	var sides := [[["stego", MIDDLE]], [["trex", Vector2i(14, 13)]]]
	var game := _stage(sides[0], sides[1], 100)
	var events := game.apply({"type": "bristle", "unit": 0}, 0)
	game.apply({"type": "move", "unit": 0, "hex": Vector2i(12, 13)}, 0)
	var copy := _stage(sides[0], sides[1])
	_expect(copy.load_state(game.to_state()) and copy.to_state() == game.to_state() and copy.fighters[0].bristling and copy.fighters[0].acted \
			and copy.move_points(copy.fighters[0]) == game.move_points(game.fighters[0]), "a half-finished go can be sent")
	game.apply({"type": "end", "unit": 0}, 0)
	game.fighters[1].hex = Vector2i(13, 13)
	events += game.apply({"type": "attack", "unit": 1, "target": 0}, 1)
	_expect(Wire.valid_events(events, game.terrain, 2), "and so can what happened")
	events[-1]["reflected"] = NAN
	_expect(not Wire.valid_events([events[-1]], game.terrain, 2), "but not nonsense")
	for used in [-1, 1000, 1.0]:
		var state := game.to_state()
		state["fighters"][0][4] = used
		_expect(not copy.load_state(state), "nor an impossible move: %s" % used)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)