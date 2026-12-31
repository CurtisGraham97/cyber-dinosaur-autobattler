extends SceneTree
# The game modes of online battles: where their objectives go, the rules of each, and whole
# battles between bots that play for them, followed by a copy as a guest would.
#
#   godot --headless --path . --script tests/test_skirmish.gd

const LAYOUTS := [[0, 1], [1, 0], [0, 1, 2], [2, 0, 2], [0, 1, 0, 1], [0, 1, 2, 3], [0, 1, 2, 3, 4], [0, 1, 2, 0, 1, 2], [0, 1, 2, 3, 4, 5]]

var failures := 0


func _initialize() -> void:
	_test_plans()
	_test_uplink()
	_test_egg()
	_test_egg_over_lava()
	_test_sabotage()
	_test_states()
	for mode: String in Skirmish.MODES:
		for teams in [[0, 1], [0, 1, 2], [0, 1, 0, 1], [0, 1, 2, 3, 4, 5]]:
			_test_whole_battle(mode, teams)
	_test_biomes()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


# --- Where things go

func _test_plans() -> void:
	for mode: String in ["uplink", "egg", "sabotage"]:
		for teams: Array in LAYOUTS:
			var began := Time.get_ticks_msec()
			var host := HostGame.new(teams.map(func(t: int) -> String: return "P%d" % t), teams, 0, 400, mode)
			for k in 3:
				host.begin()
				var land := host._terrain
				var name := " in %s for %s" % [mode, teams]
				_expect(host.mode == mode and Skirmish.is_setup(mode, teams, host.sites, land), "a map with room for it" + name)
				for hex: Vector2i in host.sites:
					_expect(land.is_open(hex), "objectives are on open ground" + name)
				var owners := Skirmish.owners_for(mode, teams)
				# As far from each army that owns one, or for uplinks from each army.
				var trips := []
				for seat in teams.size():
					var own := range(owners.size()).filter(func(i: int) -> bool: return owners[i] == Skirmish.NOBODY or land.in_zone(host.sites[i], seat) or Hex.neighbours(host.sites[i]).any(land.in_zone.bind(seat)))
					_expect(not own.is_empty(), "each army has its own" + name)
					var steps: Array = own.map(func(i: int) -> int: return land.steps_between(land.home(seat), host.sites[i]))
					steps.sort()
					trips.append(steps)
				if mode != "sabotage" and teams.size() != 5:
					_expect(trips.all(func(steps: Array) -> bool: return steps == trips[0]), "it is the same for everyone%s: %s" % [name, trips])
				for team: int in teams:
					if mode == "sabotage":
						_expect(owners.count(team) == maxi(2, teams.count(team)), "every side has at least two reactors" + name)
			print("%s %s: %d ms a map" % [mode, teams, (Time.get_ticks_msec() - began) / 3])


# --- The rules

# A flat map with a raptor at each [hex, side].
func _stage(mode: String, sites: Array, dinos: Array, teams := [0, 1], land: Terrain = null) -> Skirmish:
	if land == null:
		land = Terrain.new()
		for hex in Terrain.hexes():
			land.cells[hex] = Terrain.GRASS
			land.heights[hex] = 1
	var game := Skirmish.new(land, mode, teams, sites)
	for dino in dinos:
		var f := Fighter.new({"id": "raptor", "hex": dino[0], "gear": {}}, dino[1])
		f.owner = dino[1]
		game.add(f)
	game.start()
	return game


func _end(game: Skirmish) -> Array:
	return game.apply({"type": "end", "unit": game.active if game.active != -1 else game.fighters.filter(game.can_start)[0].index}, game.side)


func _test_uplink() -> void:
	var sites := [Vector2i(12, 12), Vector2i(12, 4), Vector2i(12, 20)]
	var game := _stage("uplink", sites, [[Vector2i(12, 12), 0], [Vector2i(20, 20), 1]])
	_expect(game.points_goal == 10, "ten points between two: %d" % game.points_goal)
	_end(game)
	_expect(game.holders == [0, -1, -1] and game.points == [0, 0], "standing on one takes it")
	game.fighters[0].hex = Vector2i(5, 5)
	_end(game)
	_expect(game.points == [1, 0] and game.turn == 2, "and it scores at the end of the turn, with nobody there: %s" % [game.points])
	game.fighters[1].hex = Vector2i(12, 12)
	_end(game)
	_expect(game.holders[0] == 1, "until an enemy takes it")
	game.points.assign([0, 9])
	var events := _end(game)
	_expect(game.winner == 1 and events.any(func(e: Dictionary) -> bool: return e["type"] == "over"), "enough points win")
	# Out of turns.
	for lead in [[3, 2, 0], [4, 4, Match.DRAW]]:
		game = _stage("uplink", sites, [[Vector2i(3, 3), 0], [Vector2i(20, 20), 1]])
		game.turn = Match.MAX_TURNS
		game.points.assign([lead[0], lead[1]])
		_end(game)
		_end(game)
		_expect(game.winner == lead[2], "at the end the leader wins, or nobody: %d" % game.winner)
	# Sides that are out don't score.
	game = _stage("uplink", [Vector2i(12, 12), Vector2i(3, 3), Vector2i(4, 9), Vector2i(20, 20)], [[Vector2i(1, 1), 0], [Vector2i(20, 1), 1], [Vector2i(12, 12), 2]], [0, 1, 2])
	_end(game)
	_expect(game.holders[0] == 2, "three can play")
	game.withdraw(2, -1)
	_expect(game.holders[0] == Skirmish.NOBODY and game.winner == Match.PLAYING, "a side that is out loses its uplinks")


func _test_egg() -> void:
	var nests := [Vector2i(2, 12), Vector2i(22, 12)]
	var game := _stage("egg", nests, [[Vector2i(21, 12), 0], [Vector2i(2, 14), 0], [Vector2i(12, 2), 1], [Vector2i(12, 20), 1]])
	_expect(game.obstacles.has(nests[0]) and not game.reachable(game.fighters[0]).has(nests[1]), "nobody walks through a nest")
	_expect(game.interaction(game.fighters[1], Vector2i(2, 13)) == "", "your own egg stays where it is")
	_expect(game.interaction(game.fighters[0], game.fighters[0].hex) == "Steal egg", "an enemy's can be stolen")
	_expect(game.check({"type": "interact", "unit": 0}, 1) != "" and game.check({"type": "interact", "unit": 1}, 0) != "", "only on your go and beside it")
	game.apply({"type": "interact", "unit": 0}, 0)
	_expect(game.carriers == [-1, 0] and game.move_points(game.fighters[0]) == Skirmish.CARRY_MOVE, "the carrier is slowed")
	_expect(game.progress(0).contains("carrying") and game.progress(1).contains("Blue has your egg"), "both sides are told: %s, %s" % [game.progress(0), game.progress(1)])
	_end(game)
	# It falls, and the egg lies there.
	game.fighters[0].hex = Vector2i(15, 12)
	game.fighters[0].hp = 0.0
	_end(game)
	_expect(game.carriers == [-1, -1] and game.eggs[1] == Vector2i(15, 12) and game.obstacles.has(Vector2i(15, 12)), "the egg is dropped where the carrier falls")
	# Its own side sends it home.
	game.fighters[3].hex = Vector2i(16, 12)
	while game.side != 1 or not game.can_start(game.fighters[3]):
		_end(game)
	_expect(game.interaction(game.fighters[3], Vector2i(16, 12)) == "Return egg", "its own side can return it")
	game.apply({"type": "interact", "unit": 3}, 1)
	_expect(game.eggs[1] == nests[1] and not game.obstacles.has(Vector2i(15, 12)), "which sends it home")
	# Bring one home.
	game = _stage("egg", nests, [[Vector2i(21, 12), 0], [Vector2i(12, 2), 1]])
	game.apply({"type": "interact", "unit": 0}, 0)
	_end(game)
	_expect(game.winner == Match.PLAYING, "stealing isn't enough")
	game.fighters[0].hex = Vector2i(6, 12)
	while game.side != 0:
		_end(game)
	var events := game.apply({"type": "move", "unit": 0, "hex": Vector2i(4, 12)}, 0)
	_expect(game.winner == 0 and events.any(func(e: Dictionary) -> bool: return e["type"] == "news" and e["text"].contains("home")), "bringing it home wins, without waiting for the end of the go")
	# An egg goes with its side, and a carrier who resigns drops theirs.
	game = _stage("egg", [Vector2i(2, 2), Vector2i(22, 2), Vector2i(12, 22)], [[Vector2i(21, 2), 0], [Vector2i(12, 12), 1], [Vector2i(15, 20), 2]], [0, 1, 2])
	game.apply({"type": "interact", "unit": 0}, 0)
	game.withdraw(0, -1)
	_expect(game.carriers[1] == -1 and game.lost == [true, false, false] and game.eggs[1] == Vector2i(21, 2), "leaving drops it: %s" % [game.lost])


func _test_egg_over_lava() -> void:
	var land := Terrain.new()
	for hex in Terrain.hexes():
		land.cells[hex] = Terrain.LAVA if Hex.distance(hex, Vector2i(12, 12)) <= 1 else Terrain.GRASS
		land.heights[hex] = 1
	var game := _stage("egg", [Vector2i(2, 12), Vector2i(22, 12)], [[Vector2i(21, 12), 0], [Vector2i(3, 3), 0], [Vector2i(12, 2), 1]], [0, 1], land)
	game.apply({"type": "interact", "unit": 0}, 0)
	game.fighters[0].hex = Vector2i(12, 12)
	game.fighters[0].hp = 0.0
	var events: Array[Dictionary] = []
	game._update(events)
	_expect(land.is_open(game.eggs[1]) and events[0]["hex"] == game.eggs[1], "an egg dropped over lava lands beside it")


func _test_sabotage() -> void:
	var sites := [Vector2i(3, 6), Vector2i(3, 18), Vector2i(21, 6), Vector2i(21, 18)]
	var game := _stage("sabotage", sites, [[Vector2i(20, 6), 0], [Vector2i(20, 18), 0], [Vector2i(4, 12), 1]])
	_expect(game.owners == [0, 0, 1, 1], "two each")
	_expect(game.interaction(game.fighters[0], Vector2i(4, 6)) == "", "nobody blows up their own")
	game.apply({"type": "interact", "unit": 0}, 0)
	_expect(game.fuses == [0, 0, Skirmish.FUSE, 0] and not true in game.blown, "a charge is planted")
	_expect(game.interaction(game.fighters[0], Vector2i(20, 6)) == "", "only one")
	_expect(game.progress(1).contains("charge") and not game.progress(0).contains("charge"), "its owner is told: %s" % game.progress(1))
	# The owner can get rid of it.
	_end(game)
	game.fighters[2].hex = Vector2i(22, 6)
	_expect(game.interaction(game.fighters[2], Vector2i(22, 6)) == "Defuse charge", "it can be defused")
	game.apply({"type": "interact", "unit": 2}, 1)
	_expect(game.fuses[2] == 0 and game.interaction(game.fighters[2], Vector2i(22, 6)) == "", "by the side it belongs to")
	# Left alone, they go off at the end of the next turn.
	game = _stage("sabotage", sites, [[Vector2i(20, 6), 0], [Vector2i(20, 18), 0], [Vector2i(4, 12), 1]])
	game.apply({"type": "interact", "unit": 0}, 0)
	while game.side != 0 or game.active != -1 or not game.can_start(game.fighters[1]):
		_end(game)
	game.apply({"type": "interact", "unit": 1}, 0)
	var events := []
	while game.turn == 1:
		events = _end(game)
	_expect(not true in game.blown and game.winner == Match.PLAYING, "not in the turn they are planted")
	while game.winner == Match.PLAYING and game.turn == 2:
		events = _end(game)
	_expect(game.blown == [false, false, true, true] and game.winner == 0 and events[-1]["type"] == "over", "both down wins: %s" % [events])
	# With three, a side without power is out and the rest go on.
	sites = [Vector2i(3, 6), Vector2i(3, 18), Vector2i(21, 6), Vector2i(21, 18), Vector2i(12, 24), Vector2i(8, 24)]
	game = _stage("sabotage", sites, [[Vector2i(20, 6), 0], [Vector2i(12, 12), 1], [Vector2i(15, 12), 2]], [0, 1, 2])
	game.blown[3] = true
	game.apply({"type": "interact", "unit": 0}, 0)
	while game.turn < 3 and game.winner == Match.PLAYING:
		events = _end(game)
	_expect(game.winner == Match.PLAYING and game.living(1).is_empty() and events.any(func(e: Dictionary) -> bool: return e["type"] == "withdrew" and e["player"] == 1 and e["units"] == [1]), "its dinos shut down")
	_expect(game.side in [0, 2] and Wire.valid_events(events, game.terrain, 3), "and the next side goes on")


func _test_states() -> void:
	var game := _stage("egg", [Vector2i(2, 12), Vector2i(22, 12)], [[Vector2i(21, 12), 0], [Vector2i(12, 2), 1]])
	var good := game.to_state()
	for bad in [["carriers", [-1, 2]], ["carriers", [-2, -1]], ["carriers", [-1]], ["eggs", [Vector2i(-5, 0), Vector2i(2, 2)]], ["eggs", "no"], ["points", [0, -1]],
			["points", [0]], ["holders", [2, 0]], ["blown", [0, 1]], ["fuses", [0, 9]], ["lost", null]]:
		var state := good.duplicate(true)
		state[bad[0]] = bad[1]
		_expect(not game.load_state(state) and game.to_state() == good, "a guest refuses %s" % [bad])
	_expect(game.load_state(good), "but not the real thing")
	_expect(not Skirmish.is_setup("egg", [0, 1], [Vector2i(2, 12)], game.terrain) and not Skirmish.is_setup("chess", [0, 1], [], game.terrain) \
			and not Skirmish.is_setup("egg", [0, 1], [Vector2i(2, 12), Vector2i(2, 12)], game.terrain) and not Skirmish.is_setup("egg", [0, 1], [Vector2i(2, 12), Vector2i(-9, 0)], game.terrain), "nor objectives that make no sense")


# --- Whole battles

func _test_whole_battle(mode: String, teams: Array) -> void:
	var count := teams.size()
	var host := HostGame.new(range(count).map(func(i: int) -> String: return "P%d" % i), teams, 0, 2000, mode)
	var last := {}
	host.outgoing.connect(func(player: int, message: Dictionary) -> void:
		var bytes := Wire.encode(message)
		_expect(not Wire.decode(bytes, false).is_empty(), "a %s message can be sent: %d bytes" % [message["type"], bytes.size()])
		last[player] = message)
	host.begin()
	var seats := HostGame.seats(teams)
	if not host.sites.is_empty() and mode != "uplink":
		var i := Skirmish.owners_for(mode, teams).find(teams[0])
		host.receive(0, {"type": "army", "entries": [{"id": "raptor", "hex": host.sites[i], "gear": {}}]})
		_expect(host.stage == HostGame.Stage.SETUP and host._armies[0].is_empty(), "nobody starts on a nest or a reactor")
	for player in count:
		var spots := host._terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return host._terrain.in_zone(hex, seats[player]) and host._terrain.is_open(hex) and not host.game.obstacles.has(hex))
		host.receive(player, {"type": "army", "entries": range(5).map(func(i: int) -> Dictionary: return {"id": ["raptor", "trex", "dilo", "trike", "ptera"][i], "hex": spots[i * 3], "gear": {}})})
	_expect(host.stage == HostGame.Stage.PLAY, "%s starts for %s" % [mode, teams])
	if host.stage != HostGame.Stage.PLAY:
		return
	var copy := Skirmish.new(host._terrain, mode, teams, host.sites)
	for f in host.game.fighters:
		copy.add(Fighter.new({"id": f.type_id, "hex": f.hex, "gear": {}}, f.side))
	var commands := 0
	var jobs := 0
	while host.stage == HostGame.Stage.PLAY and commands < 3000:
		var command := _bot(host.game)
		jobs += int(command["type"] == "interact")
		host.receive(host.game.player, {"type": "command", "seq": host._seq, "command": command})
		commands += 1
		if last[count - 1]["type"] == "update":
			_expect(Wire.valid_events(last[count - 1]["events"], host._terrain, host.game.fighters.size()), "events are valid")
			_expect(copy.load_state(last[count - 1]["state"]) and copy.to_state() == host.game.to_state() and copy.obstacles == host.game.obstacles, "it can be followed")
			for side in teams:
				_expect(mode == Skirmish.DEATHMATCH or copy.progress(side) != "", "there is something to say about it")
	_expect(host.stage == HostGame.Stage.OVER, "it ends")
	print("%s %s: winner %d on turn %d, %d objectives worked, %d of %d dinos left. %s" % [mode, teams, host.game.winner, host.game.turn, jobs,
			host.game.fighters.filter(func(f: Fighter) -> bool: return f.alive()).size(), host.game.fighters.size(), host.game.progress(0)])


# Goes for the objective if there is one, and fights whatever is in the way.
func _bot(game: Skirmish) -> Dictionary:
	var f: Fighter = game.fighters[game.active] if game.active != -1 else game.fighters.filter(game.can_start).pick_random()
	if game.check({"type": "interact", "unit": f.index}, f.side) == "":
		return {"type": "interact", "unit": f.index}
	for ranged in [true, false]:
		if not game.is_spent(f, "attack", ranged):
			var targets := game.targets(f, f.hex, ranged)
			if not targets.is_empty():
				return {"type": "attack", "unit": f.index, "target": targets.pick_random().index, "ranged": ranged}
	var wanted := func(hex: Vector2i) -> bool: return game.interaction(f, hex) != ""
	if game.mode == "uplink":
		wanted = func(hex: Vector2i) -> bool: return hex in game.sites and game.holders[game.sites.find(hex)] != f.side
	elif f.index in game.carriers:
		wanted = func(hex: Vector2i) -> bool: return range(game.sites.size()).any(func(i: int) -> bool: return game.owners[i] == f.side and Hex.distance(hex, game.sites[i]) <= Skirmish.HOME_RADIUS)
	var to := game.advance(f, wanted)
	if to == f.hex:
		to = game.approach(f)
	return {"type": "end", "unit": f.index} if to == f.hex else {"type": "move", "unit": f.index, "hex": to}


func _test_biomes() -> void:
	var host := HostGame.new(["A", "B"], [0, 1], 0)
	var sent := {}
	host.outgoing.connect(func(_player: int, message: Dictionary) -> void: sent[message["biome"]] = true)
	for i in 60:
		host.begin()
		_expect(host._terrain.cells.values().has(Terrain.LAVA) == (host._terrain.biome == "volcano"), "lava only where it belongs")
	_expect(sent.size() >= 5 and sent.keys().all(func(id: String) -> bool: return Biome.TYPES.has(id)), "every map gets a biome at random: %s" % [sent.keys()])


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
