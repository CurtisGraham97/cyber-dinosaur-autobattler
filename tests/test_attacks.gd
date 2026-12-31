extends SceneTree
# One ranged and one melee attack each activation: which dinos have what, using them in either
# order, what else takes their place, shooting with an enemy up close, and the computer's use
# of both.
#
#   godot --headless --path . --script tests/test_attacks.gd

const MIDDLE := Vector2i(13, 13)

var failures := 0


func _initialize() -> void:
	_test_stats()
	_test_gun_damage()
	_test_from_above()
	_test_high_ground()
	_test_both()
	_test_crowded()
	_test_instead()
	_test_kinds()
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


func _hit(target: int, ranged: bool, unit := 0) -> Dictionary:
	return {"type": "attack", "unit": unit, "target": target, "ranged": ranged}


func _lost(f: Fighter) -> float:
	return f.max_hp + f.max_shield + f.max_armour - f.hp - f.shield - f.armour


# Height carries a shot further, but nobody can headbutt what isn't within reach.
func _test_from_above() -> void:
	for id in Catalog.TYPES:
		for gap in [1, 2, 3]:
			var game := _stage([[id, MIDDLE, {"laser": 1}]], [["trex", MIDDLE + Vector2i(gap, 0)]])
			game.terrain.heights[MIDDLE] = 21
			_expect((game.check(_hit(1, false), 0) == "") == (gap <= Catalog.get_type(id)["range"]), "%s in melee from above, %d away" % [id, gap])
			_expect(game.check(_hit(1, true), 0) == "", "%s's gun reaches it" % id)
	var game := _stage([["pachy", MIDDLE, {"laser": 1}]], [["trex", Vector2i(23, 13)]])
	var far := game.range_hexes(game.fighters[0], true).size()
	game.terrain.heights[MIDDLE] = 21
	_expect(game.range_hexes(game.fighters[0], true).size() > far and game.range_hexes(game.fighters[0], false).size() == 6, "only shots carry further from up there")


# A step up already helps to hit, in melee and from range, and the target's evasion is named.
func _test_high_ground() -> void:
	for case in [[-4, 0], [0, 0], [1, 0], [2, 5], [4, 5], [5, 10], [9, 10], [10, 15]]:
		for ranged in [false, true]:
			var game := _stage([["trex", MIDDLE, {"laser": 1}]], [["raptor", MIDDLE + Vector2i(1, 0)]])
			var pair := [game.fighters[0], game.fighters[1], MIDDLE, ranged]
			game.terrain.heights[MIDDLE] = 10
			game.terrain.heights[MIDDLE + Vector2i(1, 0)] = 10
			var level: int = game.hit_chance.callv(pair)
			game.terrain.heights[MIDDLE + Vector2i(1, 0)] = 10 - case[0]
			var factors: Array = game.hit_factors.callv(pair)
			_expect(factors.filter(func(factor: Array) -> bool: return factor[0] == "Higher ground") == ([] if case[1] == 0 else [["Higher ground", case[1]]])
					and game.hit_chance.callv(pair) == level + case[1], "%d m up gives +%d%%: %s" % [case[0], case[1], factors])
			_expect(["Evasion", -10] in factors, "evasion is shown")
	_expect(Match.HIGH_GROUND <= Terrain.MAX_CLIMB, "a neighbour that can be walked to can be below")


# A dino fires as well as biting, so a gun must not kill on its own.
func _test_gun_damage() -> void:
	for id in Catalog.TYPES:
		for weapon in Gear.ITEMS.keys().filter(Gear.is_weapon):
			var last := 0.0
			for tier in [1, 2, 3]:
				var f := Fighter.new({"id": id, "hex": MIDDLE, "gear": {weapon: tier}}, 0)
				_expect(f.damage(true) > last and is_equal_approx(f.damage(true), Gear.shot_damage(weapon, tier, id, f.attack)), "%s %s %d is an upgrade" % [id, weapon, tier])
				last = f.damage(true)
				for other in Catalog.TYPES:
					var foe := Fighter.new({"id": other, "hex": MIDDLE, "gear": {}}, 1)
					if tier == 1 and foe.max_hp > 30.0:
						_expect(f.damage(true) < foe.toughness(f.vs(true)), "a %s's first %s doesn't kill a %s outright" % [id, weapon, other])


func _test_stats() -> void:
	for id in Catalog.TYPES:
		var plain := Fighter.new({"id": id, "hex": MIDDLE, "gear": {}}, 0)
		_expect(plain.attack > 0.0 and plain.reach >= 1, "%s can fight up close" % id)
		_expect((plain.shot_range > 0) == (id == "dilo"), "%s: only a dilo has a ranged attack of its own" % id)
		var armed := Fighter.new({"id": id, "hex": MIDDLE, "gear": {"rockets": 2}}, 0)
		_expect(armed.shot_range == 4 and is_equal_approx(armed.attack, plain.attack) and armed.accuracy == plain.accuracy, "a weapon leaves %s's melee alone" % id)
		_expect(armed.aim(true) == Gear.ITEMS["rockets"]["accuracy"] and armed.damage(true) >= Gear.ITEMS["rockets"]["damage"][1] and armed.damage(true) > plain.damage(true) * float(plain.shot_range > 0), "and gives it a ranged attack")
	var dilo := Fighter.new({"id": "dilo", "hex": MIDDLE, "gear": {}}, 0)
	_expect(dilo.vs(true)["armour"] == 2.0 and dilo.vs(false)["armour"] == 1.0, "acid is spat, not bitten")
	_expect(is_equal_approx(dilo.damage(true), Catalog.best_attack("dilo")), "ranged damage is as listed")


func _test_both() -> void:
	for first: bool in [true, false]:
		var game := _stage([["trex", Vector2i(12, 13), {"laser": 1}]], [["brachio", MIDDLE], ["brachio", Vector2i(20, 20)]])
		var f := game.fighters[0]
		var events := game.apply(_hit(1, first), 0)
		_expect(events[0]["ranged"] == first and game.active == 0 and f.acted, "one attack")
		_expect(game.check(_hit(1, first), 0).contains("already"), "not the same one twice")
		var before := _lost(game.fighters[1])
		game.apply(_hit(1, not first), 0)
		_expect(_lost(game.fighters[1]) > before and f.shot and f.struck and game.active == 0, "then the other")
		_expect(game.check(_hit(1, first), 0) != "" and game.check(_hit(1, not first), 0) != "", "and no more")
		game.apply({"type": "end", "unit": 0}, 0)
		_expect(not f.shot and not f.struck, "until next time")
	# Shoot, charge in and bite.
	var game := _stage([["raptor", Vector2i(10, 13), {"laser": 1}]], [["brachio", MIDDLE], ["brachio", Vector2i(20, 20)]])
	_expect(game.check(_hit(1, false), 0) != "", "too far to bite")
	game.apply(_hit(1, true), 0)
	_expect(game.active == 0, "moving is still to come")
	game.apply({"type": "move", "unit": 0, "hex": Vector2i(12, 13)}, 0)
	_expect(game.check(_hit(1, false), 0) == "", "and then a bite")
	game = _stage([["raptor", Vector2i(12, 13)]], [["brachio", MIDDLE]])
	_expect(game.check(_hit(1, true), 0).contains("no ranged"), "no weapon, no shot")
	for bad in [1, "yes", null]:
		_expect(game.check({"type": "attack", "unit": 0, "target": 1, "ranged": bad}, 0) != "", "nonsense is refused")


func _test_crowded() -> void:
	var game := _stage([["dilo", MIDDLE]], [["trex", Vector2i(15, 13)], ["compy", Vector2i(12, 13)]])
	var f := game.fighters[0]
	var foe := game.fighters[1]
	var close := game.hit_chance(f, foe, f.hex, true)
	game.fighters[2].hex = Vector2i(8, 8)
	var clear := game.hit_chance(f, foe, f.hex, true)
	# The compy gets underfoot too.
	_expect(clear - close == Match.CROWDED + 10, "anyone beside the shooter spoils its aim: %d, not %d" % [close, clear])
	foe.hex = Vector2i(14, 13)
	_expect(game.hit_factors(f, foe, f.hex, true).any(func(factor: Array) -> bool: return factor[0] == "Enemy up close"), "the target counts")
	_expect(not game.hit_factors(f, foe, f.hex, false).any(func(factor: Array) -> bool: return factor[0] == "Enemy up close"), "melee doesn't mind")
	foe.hex = Vector2i(15, 13)
	foe.hp = 0.0
	game.fighters[2].hex = Vector2i(14, 13)
	game.fighters[2].hp = 0.0
	_expect(not game.is_crowded(f, f.hex), "the dead don't")
	game.add(Fighter.new({"id": "raptor", "hex": Vector2i(12, 13), "gear": {}}, 0))
	_expect(not game.is_crowded(f, f.hex), "nor do friends")


# Other actions take the place of both attacks, except a pounce and a spit.
func _test_instead() -> void:
	var foes := [["brachio", Vector2i(14, 13)], ["brachio", Vector2i(20, 20)]]
	var game := _stage([["stego", MIDDLE]], foes)
	game.apply({"type": "bristle", "unit": 0}, 0)
	_expect(game.check(_hit(1, true), 0) != "" and game.check(_hit(1, false), 0) != "", "bristling uses up both")
	for ranged: bool in [false, true]:
		game = _stage([["stego", MIDDLE, {"laser": 1}]], foes)
		game.apply(_hit(1, ranged), 0)
		_expect(game.check({"type": "bristle", "unit": 0}, 0) != "" and not game.can_use_ability(game.fighters[0]), "and needs both")
	game = _stage([["dilo", MIDDLE]], foes)
	game.apply({"type": "spit", "unit": 0, "target": 1}, 0)
	_expect(game.check(_hit(1, true), 0) != "" and game.check(_hit(1, false), 0) == "", "a spit leaves a bite")
	game = _stage([["dilo", MIDDLE]], foes)
	game.apply(_hit(1, true), 0)
	_expect(game.check({"type": "spit", "unit": 0, "target": 1}, 0) != "", "one spit each")
	game = _stage([["raptor", Vector2i(11, 13), {"laser": 1}]], foes)
	game.apply(_hit(1, true), 0)
	_expect(game.check({"type": "pounce", "unit": 0, "target": 1}, 0) == "", "a raptor can shoot, then pounce")
	game.apply({"type": "pounce", "unit": 0, "target": 1}, 0)
	_expect(game.check(_hit(1, false), 0) != "", "which is its melee attack")
	game = _stage([["ptera", MIDDLE, {"bomb": 1, "laser": 1}]], foes)
	game.apply(_hit(1, true), 0)
	_expect(game.check({"type": "bomb", "unit": 0}, 0) != "", "no bombing after shooting")


# What only goes with one kind of attack.
func _test_kinds() -> void:
	var game := _stage([["pachy", Vector2i(12, 13), {"laser": 1}]], [["brachio", MIDDLE], ["brachio", Vector2i(20, 20)]])
	var events := game.apply(_hit(1, true), 0)
	_expect(not events[0]["stunned"] and game.fighters[0].charging, "a charge isn't spent on a shot")
	events = game.apply(_hit(1, false), 0)
	_expect(events[0]["stunned"] and not game.fighters[0].charging, "but on a butt")
	var around := Hex.neighbours(MIDDLE)
	game = _stage([["ankylo", MIDDLE, {"laser": 1}]], around.map(func(hex: Vector2i) -> Array: return ["brachio", hex]))
	events = game.apply(_hit(1, true), 0)
	_expect(events[0]["splash"].is_empty(), "a shot isn't a sweep")
	events = game.apply(_hit(1, false), 0)
	_expect(events[0]["splash"].size() == 2, "a tail is")
	game = _stage([["ptera", MIDDLE, {"laser": 1}]], [["brachio", Vector2i(14, 13)]])
	var f := game.fighters[0]
	_expect(is_equal_approx(game.strength(f, f.hex, 5, true), f.damage(true)) and game.strength(f, f.hex, 5) > f.attack, "dives are for melee")


# Everything the computer does in one activation.
func _go(game: Mission) -> Array:
	var done := []
	while game.side == 1 and game.winner == Match.PLAYING and done.size() < 20:
		for command in Ai.choose(game):
			_expect(game.check(command, 1) == "", "the computer keeps to the rules: %s" % [command])
			done.append(command["type"] + (" ranged" if command.get("ranged", false) else ""))
			game.apply(command, 1)
	return done


func _test_computer() -> void:
	var game := _stage([["brachio", MIDDLE], ["brachio", Vector2i(8, 5)]], [["trex", Vector2i(16, 13), {"laser": 1}]], 1, "demolition") as Mission
	game.side = 1
	var done := _go(game)
	_expect("attack ranged" in done and "attack" in done, "the computer shoots, then bites: %s" % [done])
	_expect(done.find("attack ranged") < done.find("move"), "before anyone is close")
	game = _stage([["raptor", MIDDLE], ["brachio", Vector2i(8, 5)]], [["stego", Vector2i(14, 13)]], 1, "demolition") as Mission
	game.side = 1
	done = _go(game)
	_expect("attack ranged" in done or "attack" in done, "a cornered stegosaurus fights: %s" % [done])


func _test_sending() -> void:
	var sides := [[["trex", Vector2i(12, 13), {"laser": 1}]], [["brachio", MIDDLE]]]
	var game := _stage(sides[0], sides[1])
	var events := game.apply(_hit(1, true), 0)
	_expect(Wire.valid_events(events, game.terrain, 2), "a shot can be sent")
	var copy := _stage(sides[0], sides[1])
	_expect(copy.load_state(game.to_state()) and copy.to_state() == game.to_state() and copy.fighters[0].shot and not copy.fighters[0].struck, "and which attack is left")
	events[0].erase("ranged")
	_expect(not Wire.valid_events(events, game.terrain, 2), "but not without saying which")


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)