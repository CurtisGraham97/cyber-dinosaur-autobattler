extends SceneTree
# What each kind of dino can do that others can't, with and without its implant, how the
# computer uses it, and that it can be sent to another player.
#
#   godot --headless --path . --script tests/test_abilities.gd

const MIDDLE := Vector2i(13, 13)
const FAR := Vector2i(23, 13)
const IMPLANT := {"implant": 1}

var failures := 0


func _initialize() -> void:
	_test_texts()
	_test_devour()
	_test_song()
	_test_sweep()
	_test_matchups()
	_test_stego_tail()
	_test_pounce()
	_test_spit()
	_test_passives()
	_test_implants()
	_test_computer()
	_test_sending()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


# A battle on flat grass between [id, hex, gear] entries. Every attack rolls `roll`.
func _stage(mine: Array, theirs: Array, roll := 1, objective := "") -> Match:
	var land := Terrain.new()
	for hex in Terrain.hexes():
		land.cells[hex] = Terrain.GRASS
		land.heights[hex] = 1
	var game: Match = Match.new(land, 1) if objective == "" else Mission.new(land, 1, objective)
	game.roller = func() -> int: return roll
	for side in 2:
		for entry in [mine, theirs][side]:
			game.add(Fighter.new({"id": entry[0], "hex": entry[1], "gear": entry[2] if entry.size() > 2 else {}}, side))
	game.start()
	return game


func _lost(f: Fighter) -> float:
	return f.max_hp + f.max_shield + f.max_armour - f.hp - f.shield - f.armour


# End activations until it is a dino's side's go in a later turn.
func _next_turn(game: Match) -> void:
	var now := game.turn
	while game.turn == now and game.winner == Match.PLAYING:
		game.apply(game.timeout_command(), game.side)


func _factor(game: Match, i: int, target: int, named: String) -> int:
	for factor in game.hit_factors(game.fighters[i], game.fighters[target], game.fighters[i].hex):
		if factor[0] == named:
			return factor[1]
	return 0


func _test_texts() -> void:
	for id in Catalog.TYPES:
		_expect(Ability.TYPES.has(id), "%s has an ability" % id)
		for text in [Ability.info(id), Ability.info(id, true), Ability.gain(id)] + Ability.extras(id).map(func(extra: Array) -> String: return extra[1]):
			_expect(text != "" and not "{" in text, "%s is explained: %s" % [id, text])
		var good := Catalog.strong_against(id)
		var bad := Catalog.weak_against(id)
		for edge in [good, bad]:
			_expect(not edge["ids"].is_empty() and edge["ids"].all(func(o: String) -> bool: return Catalog.TYPES.has(o) and o != id) and not "%d" in edge["why"], "%s's matchups are explained: %s" % [id, edge])
		_expect(not good["ids"].any(func(o: String) -> bool: return o in bad["ids"]), "%s isn't both strong and weak against anything" % id)
		if Catalog.group(id) != "":
			_expect(good["ids"].all(func(o: String) -> bool: return id in Catalog.weak_against(o)["ids"]), "both cards agree about %s" % id)
	_expect(Ability.value("convoy", "guard", false) == 0, "the convoy has none")


func _test_devour() -> void:
	var command := {"type": "devour", "unit": 0}
	var game := _stage([["trex", MIDDLE], ["raptor", Vector2i(14, 13)]], [["trike", Vector2i(12, 13)], ["trike", Vector2i(16, 13)], ["trike", FAR]])
	var f := game.fighters[0]
	f.hp = 10.0
	_expect(game.check(command, 0) != "", "not the living")
	game.fighters[3].hp = 0.0
	_expect(game.check(command, 0) != "", "nor a body out of reach")
	game.fighters[2].hp = 0.0
	_expect(game.check({"type": "devour", "unit": 1}, 0) != "", "only a T-rex can")
	f.hp = f.max_hp
	_expect(game.check(command, 0) != "", "and only when hurt")
	f.hp = 10.0
	var events := game.apply(command, 0)
	_expect(is_equal_approx(f.hp, 50.0) and events[0]["type"] == "devoured" and events[0]["target"] == 2, "it eats and heals: %.1f" % f.hp)
	_expect(f.shot and f.struck and game.fighters[2].eaten and Wire.valid_events(events, game.terrain, 5), "which takes both attacks")
	f.shot = false
	f.struck = false
	_expect(game.check(command, 0) != "", "a body only feeds it once")
	game.fighters[1].hp = 0.0
	f.hp = f.max_hp - 5.0
	events = game.apply(command, 0)
	_expect(f.hp == f.max_hp and is_equal_approx(events[0]["healed"][0][1], 5.0), "friends taste as good, but never above full")
	# Nothing is left of a kamikaze.
	game = _stage([["trex", MIDDLE], ["raptor", Vector2i(14, 13), {"bomb": 1}]], [["brachio", Vector2i(15, 13)]])
	game.fighters[0].hp = 10.0
	game.apply({"type": "bomb", "unit": 1}, 0)
	_expect(not game.fighters[1].alive() and game.bodies(MIDDLE).is_empty(), "a kamikaze leaves no body")
	# The computer walks over to eat.
	game = _stage([["brachio", FAR]], [["trex", Vector2i(4, 13)], ["raptor", Vector2i(7, 13)]], 1, "defend")
	game.fighters[1].hp = 10.0
	game.fighters[2].hp = 0.0
	game.side = 1
	_expect(Ai.choose(game as Mission).map(func(c: Dictionary) -> String: return c["type"]) == ["move", "devour"], "the computer does too")


func _test_song() -> void:
	var game := _stage([["brachio", MIDDLE], ["raptor", Vector2i(15, 13)], ["raptor", Vector2i(17, 13)], ["raptor", Vector2i(12, 13)]], [["trex", FAR]])
	_expect(game.check({"type": "song", "unit": 0}, 0) != "", "nobody needs it")
	for i in 4:
		game.fighters[i].hp = 1.0
	game.fighters[3].hp = game.fighters[3].max_hp - 5.0
	var events := game.apply({"type": "song", "unit": 0}, 0)
	_expect(is_equal_approx(game.fighters[1].hp, 21.0), "20 flesh to a friend in reach")
	_expect(game.fighters[2].hp == 1.0 and game.fighters[0].hp == 1.0, "but not further away, nor itself")
	_expect(game.fighters[3].hp == game.fighters[3].max_hp and events[0]["healed"].size() == 2 and is_equal_approx(events[0]["healed"][1][1], 5.0), "never above full")
	_next_turn(game)
	while game.side == 1:
		game.apply(game.timeout_command(), 1)
	_expect(game.check({"type": "song", "unit": 0}, 0).contains("rest"), "not the turn after")
	_next_turn(game)
	while game.side == 1:
		game.apply(game.timeout_command(), 1)
	_expect(game.check({"type": "song", "unit": 0}, 0) == "", "but the one after that: %s" % game.check({"type": "song", "unit": 0}, 0))


func _test_sweep() -> void:
	var around := Hex.neighbours(MIDDLE)
	# Its neighbours in order around it.
	around.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (Hex.center(a) - Hex.center(MIDDLE)).angle() < (Hex.center(b) - Hex.center(MIDDLE)).angle())
	var ring := around.map(func(hex: Vector2i) -> Array: return ["trex", hex])
	var game := _stage([["ankylo", MIDDLE]], ring)
	var events := game.apply({"type": "attack", "unit": 0, "target": 3}, 0)
	for i in range(1, 7):
		_expect((_lost(game.fighters[i]) > 0.0) == (i in [2, 3, 4]), "three side by side, not number %d" % i)
	_expect(is_equal_approx(_lost(game.fighters[2]), _lost(game.fighters[3])) and events[0]["splash"].size() == 2, "all in full")
	# One roll, compared with the chance for each.
	game = _stage([["ankylo", MIDDLE]], [["trex", around[0]], ["compy", around[1]], ["trex", around[2]]], 75)
	events = game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	_expect(events[0]["hit"] and events[0]["missed"] == [2], "the nimble can dodge it")
	game = _stage([["ankylo", MIDDLE, {"laser": 1}]], [["trex", Vector2i(15, 13)], ["trex", Vector2i(14, 13)]])
	events = game.apply({"type": "attack", "unit": 0, "target": 1, "ranged": true}, 0)
	_expect(events[0]["splash"].is_empty() and _lost(game.fighters[2]) == 0.0, "a shot from afar doesn't sweep")
	game = _stage([["ankylo", MIDDLE], ["raptor", around[1]]], [["trex", around[0]]])
	game.apply({"type": "attack", "unit": 0, "target": 2}, 0)
	_expect(_lost(game.fighters[1]) == 0.0, "nor hurt friends")
	# Slowing, with the implant.
	game = _stage([["ankylo", MIDDLE, IMPLANT]], [["trex", around[0]], ["trex", around[1]], ["trex", around[4]]])
	game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	var foe := game.fighters[2]
	_expect(game.fighters[1].slowed and foe.slowed and not game.fighters[3].slowed and game.move_points(foe) == foe.move - Ability.SLOW, "the implant slows all it hits")
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 2}, 1)
	_expect(not foe.slowed and game.fighters[1].slowed, "for one go")


# Packs beat titans, titans beat plated dinos and plated dinos beat packs.
func _test_matchups() -> void:
	var around := Hex.neighbours(MIDDLE)
	# Each other pack dino touching a titan makes a bite worse, but not a shot.
	for count in [1, 2, 4]:
		var pack := range(count).map(func(i: int) -> Array: return [["raptor", "compy"][i % 2], around[i], {"laser": 1} if i == 0 else {}])
		var game := _stage(pack + [["trike", around[5]], ["raptor", Vector2i(3, 3)]], [["brachio", MIDDLE]])
		var worse: float = 1.0 + Match.SWARM * (count - 1)
		_expect(is_equal_approx(game.felt_share(game.fighters[0], game.fighters[-1], false), worse) and game.felt_share(game.fighters[0], game.fighters[-1], true) == 1.0, "%d around a titan" % count)
		game.apply({"type": "attack", "unit": 0, "target": game.fighters.size() - 1}, 0)
		_expect(is_equal_approx(_lost(game.fighters[-1]), game.fighters[0].attack * worse), "and it feels it")
		_expect(_lost(game.fighters[0]) == 0.0, "without spikes")
	# Titans crush plated dinos, bristling or not, and don't mind the spikes.
	for id in ["trex", "spino", "brachio", "trike"]:
		for roll in [1, 100]:
			var game := _stage([["stego", MIDDLE, IMPLANT]], [[id, around[0]]], roll)
			var crusher := game.fighters[1]
			game.fighters[0].max_hp = 200.0
			game.fighters[0].hp = 200.0
			var calm := game.hit_chance(crusher, game.fighters[0], crusher.hex)
			game.fighters[0].bristling = true
			var titan: bool = id != "trike"
			_expect((game.hit_chance(crusher, game.fighters[0], crusher.hex) == calm) == titan, "%s aims at a bristling dino" % id)
			var events: Array[Dictionary] = []
			game._attack(crusher, game.fighters[0], false, events)
			_expect((events[0]["reflected"] == 0.0) == titan, "%s and the spikes" % id)
			_expect(is_equal_approx(_lost(game.fighters[0]), 0.0 if roll == 100 else crusher.attack * (1.0 + Match.CRUSH if titan else Match.BRISTLE_DAMAGE)), "%s does %.1f" % [id, _lost(game.fighters[0])])
	# Spiked hides hurt a pack dino that attacks up close, hit or miss.
	for case in [["raptor", "ankylo", 1.0], ["compy", "stego", 1.0], ["trike", "ankylo", 0.0], ["raptor", "trike", 1.0], ["raptor", "dilo", 0.0]]:
		for roll in [1, 100]:
			var game := _stage([[case[0], MIDDLE]], [[case[1], around[0]]], roll)
			var events := game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
			_expect(is_equal_approx(_lost(game.fighters[0]), game.fighters[0].attack * Match.SPIKED_HIDE * case[2]) and is_equal_approx(events[0]["reflected"], _lost(game.fighters[0])), "a %s bites a %s" % [case[0], case[1]])
	_expect(Catalog.TYPES.keys().filter(func(id: String) -> bool: return Catalog.group(id) != "").size() == 8, "eight dinos have a matchup")
	for id in Catalog.TYPES:
		_expect((Catalog.matchup(id) == "") == (Catalog.group(id) == "") and not "%d" in Catalog.matchup_how(id), "it is explained: " + Catalog.matchup_how(id))


# A stego's and a brachio's tails sweep as an ankylo's does, without slowing.
func _test_stego_tail() -> void:
	var ring := Hex.neighbours(MIDDLE).map(func(hex: Vector2i) -> Array: return ["trex", hex])
	var stage := _stage([["stego", MIDDLE]], ring)
	stage.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	_expect(stage.living(1).filter(func(o: Fighter) -> bool: return is_equal_approx(_lost(o), 12.0) and not o.slowed).size() == 3, "a stego sweeps 3")
	stage = _stage([["stego", MIDDLE, {"laser": 1}]], ring)
	stage.apply({"type": "attack", "unit": 0, "target": 1, "ranged": true}, 0)
	_expect(stage.living(1).filter(func(o: Fighter) -> bool: return _lost(o) > 0.0).size() == 1, "but not with a shot")
	stage = _stage([["brachio", MIDDLE]], ring)
	stage.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	_expect(stage.living(1).filter(func(o: Fighter) -> bool: return is_equal_approx(_lost(o), 14.5) and not o.slowed).size() == 3, "a brachio sweeps 3")
	stage = _stage([["brachio", MIDDLE]], [["trex", Vector2i(15, 13)]])
	_expect(stage.check({"type": "attack", "unit": 0, "target": 1}, 0) != "", "and only reaches the next hex")


func _test_pounce() -> void:
	var game := _stage([["raptor", MIDDLE], ["trike", Vector2i(14, 13)]], [["brachio", Vector2i(16, 13)], ["brachio", Vector2i(18, 13)]])
	var f := game.fighters[0]
	_expect(game.check({"type": "pounce", "unit": 1, "target": 2}, 0) != "", "only a raptor can")
	_expect(game.check({"type": "pounce", "unit": 0, "target": 3}, 0) != "" and game.check({"type": "pounce", "unit": 0}, 0) != "" \
			and game.check({"type": "pounce", "unit": 0, "target": 99}, 0) != "", "it needs a target in reach")
	var events := game.apply({"type": "pounce", "unit": 0, "target": 2}, 0)
	_expect(events[0]["type"] == "pounced" and events[1]["type"] == "attacked" and Hex.distance(f.hex, Vector2i(16, 13)) == 1 and _lost(game.fighters[2]) > 0.0, "it lands beside it and bites")
	_expect(game.move_points(f) == f.move, "which costs no movement")
	_expect(f.rest == Ability.REST, "and needs a rest")
	game = _stage([["raptor", MIDDLE]], [["brachio", Vector2i(14, 13)]])
	_expect(game.check({"type": "pounce", "unit": 0, "target": 1}, 0) != "", "not on a neighbour")
	# Over a cliff, but not onto one.
	game = _stage([["raptor", MIDDLE]], [["brachio", Vector2i(16, 13)]])
	for y in Terrain.ROWS:
		var hex := Vector2i(14, y)
		if game.terrain.cells.has(hex):
			game.terrain.cells[hex] = Terrain.ROCK
			game.terrain.heights[hex] = 12
			game.terrain.cut_off[hex] = true
	_expect(game.check({"type": "pounce", "unit": 0, "target": 1}, 0) == "", "over a cliff")
	for hex in Hex.neighbours(Vector2i(16, 13)):
		game.terrain.cut_off[hex] = true
	_expect(game.check({"type": "pounce", "unit": 0, "target": 1}, 0) != "", "with somewhere to land")
	var mission := _stage([["raptor", MIDDLE]], [["brachio", Vector2i(16, 13)]], 1, "rescue") as Mission
	mission.carrier = mission.fighters[0]
	_expect(mission.check({"type": "pounce", "unit": 0, "target": 1}, 0) != "", "and not with an egg")


func _test_spit() -> void:
	var game := _stage([["dilo", MIDDLE]], [["trex", Vector2i(16, 13)], ["trex", Vector2i(17, 13)]], 100)
	var before := game.hit_chance(game.fighters[1], game.fighters[0], Vector2i(14, 13))
	game.apply({"type": "spit", "unit": 0, "target": 1}, 0)
	_expect(game.hit_chance(game.fighters[1], game.fighters[0], Vector2i(14, 13)) == before - 30 and game.fighters[2].blinded == 0, "it blinds one")
	_expect(_lost(game.fighters[1]) == 0.0, "without hurting it")
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 1}, 1)
	_expect(game.fighters[1].blinded == 0, "for one go")
	game = _stage([["dilo", MIDDLE, IMPLANT]], [["trex", Vector2i(16, 13)], ["trex", Vector2i(17, 13)], ["trex", Vector2i(18, 13)]])
	game.apply({"type": "spit", "unit": 0, "target": 1}, 0)
	_expect(game.fighters[2].blinded == 30 and game.fighters[3].blinded == 0, "the implant blinds those beside it")


func _test_passives() -> void:
	var game := _stage([["compy", MIDDLE], ["raptor", Vector2i(20, 13)]], [["trex", Vector2i(14, 13)], ["trex", Vector2i(19, 13)]])
	_expect(_factor(game, 2, 0, "Underfoot") == -10 and _factor(game, 3, 1, "Underfoot") == 0, "a compy gets underfoot")
	_expect(_factor(game, 0, 2, "Underfoot") == 0, "of enemies only")
	game = _stage([["trike", MIDDLE], ["raptor", Vector2i(14, 13)], ["raptor", Vector2i(10, 13)]], [["trex", Vector2i(15, 13)]])
	_expect(_factor(game, 3, 1, "Shield wall") == -10 and _factor(game, 3, 2, "Shield wall") == 0 and _factor(game, 3, 0, "Shield wall") == 0, "a trike covers those beside it")
	# Diving: 5 hexes at 6% each.
	game = _stage([["ptera", Vector2i(8, 13)]], [["brachio", Vector2i(14, 13)]])
	game.apply({"type": "move", "unit": 0, "hex": MIDDLE}, 0)
	game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	_expect(is_equal_approx(_lost(game.fighters[1]), game.fighters[0].attack * 1.3), "a dive hits harder: %.1f" % _lost(game.fighters[1]))
	game = _stage([["spino", MIDDLE]], [["brachio", Vector2i(14, 13)]])
	game.terrain.cells[MIDDLE] = Terrain.WATER
	game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
	_expect(is_equal_approx(_lost(game.fighters[1]), game.fighters[0].attack * 1.3), "so does a spino in water")


func _test_implants() -> void:
	for id in Ability.TYPES:
		_expect(Gear.title("implant", 1, id) == Ability.TYPES[id]["upgrade"], "%s's implant has a name" % id)
	_expect(Gear.is_valid(IMPLANT) and not Gear.is_valid({"implant": 2}) and Gear.next_cost({}, "implant") == 40 and Gear.next_cost(IMPLANT, "implant") == -1, "one tier")
	var game := _stage([["trex", MIDDLE, IMPLANT]], [["brachio", Vector2i(14, 13)], ["brachio", FAR]])
	game.fighters[0].hp = 10.0
	game.fighters[1].hp = 0.0
	game.apply({"type": "devour", "unit": 0}, 0)
	_expect(is_equal_approx(game.fighters[0].hp, 70.0), "a bigger meal")
	game = _stage([["brachio", MIDDLE, IMPLANT], ["raptor", Vector2i(14, 13)]], [["trex", FAR]])
	var friend := game.fighters[1]
	friend.stunned = true
	friend.slowed = true
	friend.blinded = 30
	game.apply({"type": "song", "unit": 0}, 0)
	_expect(not friend.is_shaken(), "a song that calms")
	# Two others beside the target.
	game = _stage([["raptor", Vector2i(14, 13), IMPLANT], ["raptor", Vector2i(12, 13)]], [["trex", MIDDLE]])
	_expect(_factor(game, 0, 2, "Pack tactics") == 15 and _factor(game, 1, 2, "Pack tactics") == 10, "a better pack")
	game = _stage([["stego", MIDDLE, IMPLANT]], [["trike", Vector2i(14, 13)]])
	game.apply({"type": "bristle", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 0}, 0)
	var events := game.apply({"type": "attack", "unit": 1, "target": 0}, 1)
	_expect(events[0]["hit"] and is_equal_approx(events[0]["reflected"], game.fighters[1].attack * 0.25), "spikes that hurt on a hit")
	for gear in [{}, IMPLANT]:
		game = _stage([["pachy", MIDDLE, gear]], [["compy", Vector2i(14, 13)], ["compy", FAR]])
		game.fighters[1].hp = 1.0
		game.apply({"type": "attack", "unit": 0, "target": 1}, 0)
		_expect(game.fighters[0].charging == (not gear.is_empty()), "a kill readies a charge only with it")
	game = _stage([["spino", MIDDLE, IMPLANT]], [["brachio", FAR]])
	game.terrain.cells[MIDDLE] = Terrain.WATER
	game.fighters[0].hp = 10.0
	_next_turn(game)
	_expect(is_equal_approx(game.fighters[0].hp, 22.0), "a spino soaks")


func _test_computer() -> void:
	var game := _stage([["trex", Vector2i(12, 13)]], [["brachio", Vector2i(18, 13)], ["trex", Vector2i(17, 13)]], 1, "defend") as Mission
	game.side = 1
	game.fighters[2].hp = 10.0
	game.fighters[2].ready = false
	_expect(Ai.choose(game)[-1]["type"] == "song", "it heals: %s" % [Ai.choose(game)])
	# A raptor walled off by its own side leaps over it.
	var hex := Vector2i(16, 13)
	var pen := Hex.neighbours(hex).map(func(n: Vector2i) -> Array: return ["ankylo", n])
	game = _stage([["dilo", MIDDLE]], [["raptor", hex]] + pen, 1, "defend") as Mission
	game.side = 1
	for i in range(2, 8):
		game.fighters[i].ready = false
	_expect(Ai.choose(game)[-1]["type"] == "pounce", "it pounces: %s" % [Ai.choose(game)])
	# Every choice it makes has to be legal, for each kind of dino.
	for id in Catalog.TYPES:
		game = _stage([["trex", MIDDLE], ["trike", Vector2i(12, 12)]], [[id, Vector2i(16, 13), IMPLANT], [id, Vector2i(17, 14)]], 1, "defend") as Mission
		game.fighters[3].hp *= 0.5
		game.side = 1
		var count := 0
		while game.side == 1 and game.winner == Match.PLAYING and count < 30:
			for command in Ai.choose(game):
				_expect(game.check(command, 1) == "", "%s may %s: %s" % [id, command, game.check(command, 1)])
				game.apply(command, 1)
				count += 1
		_expect(count < 30, "%s finishes its go" % id)


func _test_sending() -> void:
	var mine := [["trex", MIDDLE], ["brachio", Vector2i(12, 13)], ["dilo", Vector2i(13, 12)], ["raptor", Vector2i(12, 12)], ["ankylo", Vector2i(12, 14)]]
	var theirs := [["trike", Vector2i(15, 13)], ["trike", Vector2i(15, 14)]]
	var game := _stage(mine, theirs)
	game.fighters[0].hp = 5.0
	var events := []
	for command in [{"type": "song", "unit": 1}, {"type": "spit", "unit": 2, "target": 5}, {"type": "pounce", "unit": 3, "target": 5}]:
		game.side = 0
		game.active = -1
		var more := game.apply(command, 0)
		_expect(not more.is_empty(), "%s: %s" % [command["type"], game.check(command, 0)])
		events += more
	_expect(Wire.valid_events(events, game.terrain, 7), "what happened can be sent")
	game.fighters[6].slowed = true
	game.fighters[6].eaten = true
	var copy := _stage(mine, theirs)
	_expect(copy.load_state(game.to_state()) and copy.to_state() == game.to_state() and copy.fighters[5].blinded == 30 and copy.fighters[6].slowed and copy.fighters[6].eaten, "and so can how it left them")
	for bad in [[11, 1], [12, 1], [13, -1], [13, 1000], [14, 50], [14, 1.0], [15, 1]]:
		var state := game.to_state()
		state["fighters"][0][bad[0]] = bad[1]
		_expect(not copy.load_state(state), "nonsense is refused: %s" % [bad])
	for bad in [{"type": "spat", "unit": 0, "target": 5, "caught": [9]}, {"type": "healed", "unit": 0, "healed": [[0, NAN]]}, {"type": "healed", "unit": 0, "healed": [[0]]},
			{"type": "pounced", "unit": 0, "path": [MIDDLE]}, {"type": "pounced", "unit": 0, "path": [MIDDLE, Vector2i(99, 99)]}, {"type": "spat", "unit": 0, "target": 9, "caught": []}]:
		_expect(not Wire.valid_events([bad], game.terrain, 7), "and so is %s" % [bad])


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
