extends SceneTree
# Checks the battle map and the camera over it: its shape, that the lanes are open and fair on
# many maps, that cliffs can't be climbed, and that the view moves and zooms.
#
#   godot --headless --path . --script tests/test_map.gd -- [maps to try] [only for this many players]

var failures := 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var only := int(args[1]) if args.size() > 1 else 0
	if only < 3:
		_test_shape()
		_test_biomes()
		for p_seed in (int(args[0]) if not args.is_empty() else 150):
			_test_map(p_seed)
			_test_map(p_seed, "volcano")
			_test_duel(p_seed)
	for players in range(3, 7) if only == 0 else range(only, only + 1) if only > 2 else []:
		for p_seed in (int(args[0]) if not args.is_empty() else 40):
			_test_ring(p_seed, players)
	_test_cliffs()
	_test_lava()
	_test_shots()
	_run.call_deferred()


func _run() -> void:
	await _test_camera()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


func _test_shape() -> void:
	var on_map := Terrain.hexes().all(func(hex: Vector2i) -> bool:
		return hex.x >= 0 and hex.x < Terrain.COLS and hex.y >= 0 and hex.y < Terrain.ROWS)
	_expect(on_map, "and fits its rows and columns")
	for hex in Terrain.hexes():
		if Terrain.mirror(Terrain.mirror(hex)) != hex or not Terrain.mirror(hex) in Terrain.hexes():
			_expect(false, "it mirrors")
			return
	# Maps differ in size and outline.
	var sizes := {}
	var outlines := {}
	for p_seed in 20:
		var land := Terrain.new()
		land.generate(p_seed)
		sizes[land.cells.size()] = true
		outlines[land.cells.keys()] = true
	_expect(outlines.size() == 20, "every map has its own outline")
	_expect(sizes.keys().max() - sizes.keys().min() > 100, "some are much bigger than others: %s" % [sizes.keys()])
	# A map from another computer has to have somewhere to stand.
	var land := Terrain.new()
	land.generate(1)
	for hex: Vector2i in [Terrain.START, Terrain.mirror(Terrain.START), Terrain.MIDDLE]:
		var bytes := land.to_bytes()
		bytes[Terrain.hexes().find(hex) * 2] = Terrain.NOTHING
		_expect(not Terrain.new().load_bytes(bytes), "no map without %s" % hex)


# Every biome has a tile the right size for each kind of ground, and is named so that the rules are clear.
func _test_biomes() -> void:
	for biome in Biome.TYPES:
		for type in Terrain.NAMES:
			var scene: Node = load(Biome.tile(biome, type)).instantiate()
			var box: AABB = scene.find_children("*", "MeshInstance3D", true, false)[0].mesh.get_aabb()
			scene.free()
			_expect(absf(box.position.y + Board.TILE_DEPTH) < 0.01 and box.size.x > 4.99 and box.size.x < 5.8 and box.size.z < 6.4,
					"%s fits its hex: %s" % [Biome.tile(biome, type), box])
			_expect(Biome.ground_name(biome, type) != "", "and has a name")
		_expect("rees" in Biome.ground_name(biome, Terrain.TREES) and "ater" in Biome.ground_name(biome, Terrain.WATER), "%s says where the rules of trees and water apply" % biome)
	for world in WorldAtlas.WORLDS:
		var used := WorldAtlas.WORLDS[world]["continents"].map(func(land: Dictionary) -> String: return land.get("biome", Biome.DEFAULT)) as Array
		_expect(used == [Biome.DEFAULT, "desert", "frozen", "jungle", "volcano", "mushroom", "scrap"], "%s has the biomes in order: %s" % [world, used])
		_expect(Biome.TYPES.keys().all(func(biome: String) -> bool: return biome in used), "and all of them")


func _test_map(p_seed: int, biome := Biome.DEFAULT) -> void:
	var land := Terrain.new()
	land.biome = biome
	land.generate(p_seed)
	var name := " on %s map %d" % [biome, p_seed]
	var wet := [Terrain.WATER, Terrain.LAVA].map(func(type: int) -> bool: return land.cells.values().has(type))
	_expect(wet == [biome != "volcano", biome == "volcano"], "it has water or lava, not both" + name)
	var fair := land.cells.keys().all(func(hex: Vector2i) -> bool:
		var other := Terrain.mirror(hex)
		return land.cells[hex] == land.cells.get(other) and land.heights[hex] == land.heights.get(other))
	_expect(fair, "both sides are the same" + name)
	_expect(land.cells.keys().all(func(hex: Vector2i) -> bool: return land.cells.has(Terrain.mirror(hex))), "so is the outline" + name)
	# The outer lanes are at least three hexes wide all the way along.
	for lane in [0, 2]:
		for x in range(6, 21):
			var wide := land.lanes.keys().filter(func(hex: Vector2i) -> bool: return hex.x == x and land.lanes[hex] == lane).size()
			_expect(wide >= 3, "lane %d is %d wide at %d%s" % [lane, wide, x, name])
	for zone in [Terrain.PLAYER_COLS, Terrain.ENEMY_COLS]:
		for player in 2:
			var rows := Mission.rows_for(player, 2)
			var seats := land.cells.keys().filter(func(hex: Vector2i) -> bool:
				return hex.x >= zone.x and hex.x <= zone.y and hex.y >= rows.x and hex.y <= rows.y and land.is_open(hex))
			_expect(seats.size() >= 20, "room for player %d: %d%s" % [player, seats.size(), name])
	var again := Terrain.new()
	_expect(again.load_bytes(land.to_bytes()) and again.cells == land.cells and again.heights == land.heights
			and again.cut_off == land.cut_off, "it can be sent" + name)

	# The biggest, slowest kind of dino, walking from one army's side to the other's.
	_expect(land.cut_off.size() > 0, "there are cliffs" + name)
	for lane in 3:
		var crossed := _reach(land, Vector2i(1, Terrain.MIDDLE.y), func(hex: Vector2i) -> bool:
			return land.lanes.get(hex, lane) == lane and not (not land.lanes.has(hex) and _is_middle(hex)))
		_expect(crossed.has(Vector2i(Terrain.COLS - 2, Terrain.MIDDLE.y)), "lane %d is open%s" % [lane, name])
	var ground := _reach(land, Vector2i(1, Terrain.MIDDLE.y), func(_hex: Vector2i) -> bool: return true)
	_expect(land.cells.keys().all(func(hex: Vector2i) -> bool: return ground.has(hex) or land.cells[hex] in [Terrain.TREES, Terrain.LAVA] or land.is_cliff(hex)), "nothing else is closed off" + name)
	_expect(land.cut_off.keys().all(func(hex: Vector2i) -> bool: return land.cells[hex] == Terrain.ROCK), "small dinos get to every forest" + name)
	for objective in Mission.PLACES:
		var game := Mission.new(land, 1, objective)
		for site in game.sites:
			_expect(Hex.neighbours(site).any(func(n: Vector2i) -> bool: return ground.has(n)), "%s can be reached%s" % [objective, name])
		var copy := Mission.new(land, 1, objective)
		for each: Mission in [game, copy]:
			each.add(Fighter.new({"id": "raptor", "hex": Vector2i(1, 13), "gear": {}}, 0))
			each.add(Fighter.new({"id": "raptor", "hex": Vector2i(25, 13), "gear": {}}, 1))
		game.start()
		_expect(copy.load_state(game.to_state()) and copy.to_state() == game.to_state(), "%s can be sent%s" % [objective, name])
		if objective == "uplink":
			_expect(game.sites.map(func(site: Vector2i) -> int: return land.lanes.get(site, -1)) == [0, 1, 2], "an uplink in each lane" + name)


# Only flyers can cross lava, or stop over it.
func _test_lava() -> void:
	var land := Terrain.new()
	for hex in Terrain.hexes():
		land.cells[hex] = Terrain.LAVA if hex.x == 13 and hex.y > 0 else Terrain.GRASS
		land.heights[hex] = int(land.cells[hex] == Terrain.GRASS)
	land._find_cut_off()
	var pool := Vector2i(13, 13)
	_expect(land.describe(pool).begins_with("Lava (only flyers"), "it says so: %s" % land.describe(pool))
	_expect(not land.is_open(pool) and land.can_see(Vector2i(12, 13), Vector2i(14, 13)), "it can be shot across")
	for id in Catalog.TYPES:
		var flies: bool = "flying" in Catalog.tags(id)
		_expect(land.can_stand(pool, Catalog.tags(id)) == flies, "%s %s stop over lava" % [id, "can" if flies else "can't"])
		var game := Match.new(land, 1)
		game.add(Fighter.new({"id": id, "hex": Vector2i(12, 13), "gear": {}}, 0))
		game.add(Fighter.new({"id": "trex", "hex": Vector2i(25, 13), "gear": {}}, 1))
		game.start(0)
		var reached := game.reachable(game.fighters[0])
		_expect(reached.has(pool) == flies and reached.has(Vector2i(14, 13)) == flies, "%s %s cross it" % [id, "can" if flies else "can't"])
		_expect((game.check({"type": "move", "unit": 0, "hex": pool}, 0) == "") == flies, "and the rules agree")
		_expect((Match.check_army([{"id": id, "hex": Vector2i(2, 13), "gear": {}}], 0, land, 900) == ""), "it can deploy beside it")
	land.cells[Vector2i(2, 13)] = Terrain.LAVA
	_expect(Match.check_army([{"id": "spino", "hex": Vector2i(2, 13), "gear": {}}], 0, land, 900) != "", "but not in it")
	# An egg that falls in would be out of reach.
	for hex: Vector2i in Hex.neighbours(pool):
		land.cells[hex] = Terrain.LAVA
	var mission := Mission.new(land, 1, "rescue")
	mission.add(Fighter.new({"id": "ptera", "hex": pool, "gear": {}}, 0))
	mission.add(Fighter.new({"id": "trex", "hex": Vector2i(25, 13), "gear": {}}, 1))
	mission.carrier = mission.fighters[0]
	mission.fighters[0].hp = 0.0
	var events: Array[Dictionary] = []
	mission._update(events)
	_expect(mission.carrier == null and land.can_stand(mission.egg, []) and Hex.distance(mission.egg, pool) == 2 and mission.obstacles.has(mission.egg) and events[0]["hex"] == mission.egg,
			"an egg dropped over lava lands beside it: %s" % mission.egg)


# A skirmish for two is on a smaller map that is just as fair and open.
func _test_duel(p_seed: int) -> void:
	var land := Terrain.new()
	land.generate(p_seed, 2, true)
	var name := " on small map %d" % p_seed
	_expect(land.cells.keys().all(func(hex: Vector2i) -> bool: return hex.x >= 0 and hex.x < Terrain.DUEL and hex.y >= 0 and hex.y < Terrain.DUEL), "it is smaller" + name)
	_expect(land.cells.keys().all(func(hex: Vector2i) -> bool:
		var other := Terrain.mirror(hex, Terrain.DUEL)
		return land.cells[hex] == land.cells.get(other) and land.heights[hex] == land.heights.get(other)), "both sides are the same" + name)
	_expect(land.home(1) == Terrain.mirror(land.home(0), Terrain.DUEL) and land.cut_off.size() > 0, "with a start at each end and cliffs" + name)
	for seat in 2:
		var seats := land.cells.keys().filter(func(hex: Vector2i) -> bool: return land.in_zone(hex, seat) and land.is_open(hex))
		_expect(seats.size() >= Match.army_limit(2) and land.in_zone(land.muster(seat), seat), "room for army %d: %d%s" % [seat, seats.size(), name])
	for lane in 3:
		var crossed := _reach(land, land.home(0), func(hex: Vector2i) -> bool:
			return land.lanes.get(hex, lane) == lane and (land.lanes.has(hex) or absf(land._place(hex).x) > Terrain.WALL_END))
		_expect(crossed.has(land.home(1)), "lane %d is open%s" % [lane, name])
	var again := Terrain.new()
	_expect(again.load_bytes(land.to_bytes(), 2, true) and again.cells == land.cells and again.heights == land.heights and again.cut_off == land.cut_off and again.middle() == land.middle(), "it can be sent" + name)
	_expect(not Terrain.new().load_bytes(land.to_bytes()), "but not for a campaign" + name)


# A map for more than two: the same from every player's place, with room for all of them and ways
# between them.
func _test_ring(p_seed: int, players: int) -> void:
	var land := Terrain.new()
	land.generate(p_seed, players)
	var name := " on map %d for %d" % [p_seed, players]
	var starts := {}
	for seat in players:
		starts[land.home(seat)] = true
		var army := range(Match.army_limit(players))
		var seats := land.cells.keys().filter(func(hex: Vector2i) -> bool: return land.in_zone(hex, seat) and land.is_open(hex))
		_expect(seats.size() >= Terrain.MIN_ROOM and seats.size() > army.size() * 2, "room for player %d: %d%s" % [seat, seats.size(), name])
	_expect(starts.size() == players, "a starting place each" + name)
	_expect(not land.cells.keys().any(func(hex: Vector2i) -> bool: return range(players).filter(func(seat: int) -> bool: return land.in_zone(hex, seat)).size() > 1), "which don't overlap" + name)
	if players != 5:
		var same := land.cells.keys().all(func(hex: Vector2i) -> bool:
			return land.images(hex).all(func(twin: Vector2i) -> bool: return land.cells.get(twin) == land.cells[hex] and land.heights.get(twin) == land.heights[hex]))
		_expect(same, "it is the same from everywhere" + name)
		_expect(land.images(land.home(0)) == range(players).map(land.home), "starting places included" + name)
	# Turning by a fifth can only be close: most of it matches, and nobody is much nearer anybody.
	else:
		var same := land.cells.keys().filter(func(hex: Vector2i) -> bool:
			return land.images(hex).all(func(twin: Vector2i) -> bool: return ([twin] + Hex.neighbours(twin)).any(func(n: Vector2i) -> bool: return land.cells.get(n) == land.cells[hex]))).size()
		_expect(same > land.cells.size() * 0.85, "it is much the same from everywhere: %d of %d%s" % [same, land.cells.size(), name])
	var steps := range(players).map(func(seat: int) -> int: return land.steps_between(land.home(seat), land.home((seat + 1) % players)))
	_expect(steps.min() > 9, "nobody starts on top of anybody: %s%s" % [steps, name])
	# With four, those across are as far for everyone as those along are.
	var fair: bool = steps.max() == steps.min() if players in [3, 6] else steps[0] == steps[2] and steps[1] == steps[3] if players == 4 else steps.max() - steps.min() <= Terrain.MAX_BIAS
	_expect(fair, "neighbours are as far from each other: %s%s" % [steps, name])
	var again := Terrain.new()
	_expect(again.load_bytes(land.to_bytes(), players) and again.cells == land.cells and again.heights == land.heights and again.cut_off == land.cut_off, "it can be sent" + name)
	_expect(not Terrain.new().load_bytes(land.to_bytes(), 2) and not Terrain.new().load_bytes(land.to_bytes().slice(2), players), "but not for another number of players" + name)


# Between the corners where the armies start.
func _is_middle(hex: Vector2i) -> bool:
	return absf(Terrain.new()._place(hex).x) <= Terrain.WALL_END


func _reach(land: Terrain, from: Vector2i, allowed: Callable) -> Dictionary:
	var reached := {from: true}
	var queue := [from]
	while not queue.is_empty():
		var hex: Vector2i = queue.pop_back()
		for n in Hex.neighbours(hex):
			if land.can_step(hex, n, []) and not reached.has(n) and allowed.call(n):
				reached[n] = true
				queue.append(n)
	return reached


# A dino beside a step in the ground.
func _test_cliffs() -> void:
	for step in [Terrain.MAX_CLIMB, Terrain.MAX_CLIMB + 1]:
		var land := Terrain.new()
		for hex in Terrain.hexes():
			land.cells[hex] = Terrain.GRASS
			land.heights[hex] = 1 if hex.x < 10 else 1 + step
		var climbs: bool = step == Terrain.MAX_CLIMB
		for id in ["raptor", "compy", "ptera"]:
			var game := Match.new(land, 1)
			game.add(Fighter.new({"id": id, "hex": Vector2i(9, 13), "gear": {}}, 0))
			game.add(Fighter.new({"id": "raptor", "hex": Vector2i(25, 13), "gear": {}}, 1))
			game.start()
			var up := {"type": "move", "unit": 0, "hex": Vector2i(10, 13)}
			_expect((game.check(up, 0) == "") == (climbs or id == "ptera"), "%s and a step of %d m up" % [id, step])
			game.fighters[0].hex = Vector2i(10, 13)
			up["hex"] = Vector2i(9, 13)
			_expect((game.check(up, 0) == "") == (climbs or id == "ptera"), "%s and a step of %d m down" % [id, step])

	# A pillar in the way: flyers cross it but can't stop on it, and nobody deploys there.
	var land := Terrain.new()
	land.generate(3)
	var top: Vector2i = land.cut_off.keys()[0]
	var game := Match.new(land, 1)
	var beside: Vector2i = Hex.neighbours(top).filter(func(n: Vector2i) -> bool: return land.cells.has(n) and not land.cut_off.has(n))[0]
	game.add(Fighter.new({"id": "ptera", "hex": beside, "gear": {}}, 0))
	_expect(land.can_step(beside, top, ["flying"]) and not land.can_step(beside, top, []), "only flyers pass over cliffs")
	_expect(not game.reachable(game.fighters[0]).has(top), "and they can't stop there")
	_expect(land.describe(top).contains("Cliff"), "cliffs are named")


# Two dinos with a cliff between them, or beside the line between them.
func _test_shots() -> void:
	for case in [[Vector2i(13, 13), false], [Vector2i(13, 12), true]]:
		var land := Terrain.new()
		for hex in Terrain.hexes():
			land.cells[hex] = Terrain.GRASS
			land.heights[hex] = 1
		land.cells[case[0]] = Terrain.ROCK
		land.heights[case[0]] = 9
		_expect(land.load_bytes(land.to_bytes()) and land.is_cliff(case[0]), "the cliff is known to be one")
		var game := Match.new(land, 1)
		game.add(Fighter.new({"id": "raptor", "hex": Vector2i(12, 13), "gear": {"laser": 1}}, 0))
		game.add(Fighter.new({"id": "raptor", "hex": Vector2i(14, 13), "gear": {"laser": 1}}, 1))
		game.start()
		var shot := {"type": "attack", "unit": 0, "target": 1, "ranged": true}
		_expect((game.check(shot, 0) == "") == case[1], "a cliff at %s" % case[0])
		_expect(case[1] or game.check(shot, 0).contains("cliff"), "and it says why")
	# On real maps: the same both ways, never blocking neighbours, and sometimes in the way.
	var blocked := 0
	for p_seed in 5:
		var land := Terrain.new()
		land.generate(p_seed)
		for a: Vector2i in land.cells:
			for b: Vector2i in Hex.neighbours(a) + [a + Vector2i(3, 0), a + Vector2i(1, 4), a + Vector2i(-2, 3), a + Vector2i(0, 2)]:
				if not land.cells.has(b):
					continue
				var seen := land.can_see(a, b)
				blocked += int(not seen)
				if seen != land.can_see(b, a) or (not seen and Hex.distance(a, b) == 1):
					_expect(false, "shots from %s to %s on map %d" % [a, b, p_seed])
	_expect(blocked > 0, "cliffs get in the way")


func _test_camera() -> void:
	var battle: Battle = load("res://scenes/main.tscn").instantiate()
	root.add_child(battle)
	battle.instant = true
	var run := Campaign.begin(["battery"], 5, "gondra")
	run.saves = false
	run.world[0][0][0]["objective"] = "defend"
	run.travel(0)
	battle.screen.run = run
	battle._start_mission(run)
	await process_frame
	var board := battle.board
	var whole := board._whole_map_zoom()
	var opening := board.zoom
	_wheel(battle, MOUSE_BUTTON_WHEEL_DOWN, Vector2.ZERO)
	_wheel(battle, MOUSE_BUTTON_WHEEL_DOWN, Vector2.ZERO)
	_wheel(battle, MOUSE_BUTTON_WHEEL_DOWN, Vector2.ZERO)
	_expect(is_equal_approx(board.zoom, whole) and opening > whole, "it opens closer than the whole map")
	_expect(battle.terrain.cells.keys().all(func(hex: Vector2i) -> bool: return Board.MAP_AREA.grow(1.0).has_point(board.project(board.hex_top(hex)))), "the whole map fits in view")
	_test_picking(battle)

	# Zooming keeps what is under the mouse there.
	var u := battle.units[0]
	var mouse := Board.MAP_AREA.get_center() + Vector2(90, 40)
	var under := board.ground_at(mouse, 1.0)
	for i in 4:
		_wheel(battle, MOUSE_BUTTON_WHEEL_UP, mouse)
	_expect(is_equal_approx(board.zoom, whole * pow(Battle.ZOOM_STEP, 4)), "the wheel zooms in")
	_expect(board.project(under).distance_to(mouse) < 1.0, "towards the mouse")
	_expect(battle.selected.is_empty(), "the wheel doesn't click")
	_test_picking(battle)

	# Panning, by holding a key.
	for case in [[KEY_D, Vector2.LEFT], [KEY_A, Vector2.RIGHT], [KEY_S, Vector2.UP], [KEY_W, Vector2.DOWN]]:
		board._centre = board._bounds.get_center()
		board._aim()
		for other in battle.units:
			battle._put_on_screen(other)
		var before := u.position
		_key(case[0], true)
		battle._pan_with_keys(0.1)
		_key(case[0], false)
		var moved := u.position - before
		_expect(moved.distance_to(case[1] * Battle.PAN_SPEED * 0.1) < 0.1, "%s moves the view (%s)" % [OS.get_keycode_string(case[0]), moved])
	_test_picking(battle)

	# A dragged dino stays in hand.
	battle.drag_index = 0
	battle.drag_offset = Vector2.ZERO
	battle.drag_hex = battle.roster[0]["hex"]
	_wheel(battle, MOUSE_BUTTON_WHEEL_UP, Vector2(600, 350))
	_expect(battle.drag_index == 0 and u.position.distance_to(Vector2(600, 350)) < 1.0, "zooming while dragging")
	battle._drop()

	# The limits.
	board.pan(Vector2(1e6, 1e6))
	_expect(board.pick(Board.MAP_AREA.get_center()) != Board.NO_HEX, "the map can't be lost")
	for i in 60:
		_wheel(battle, MOUSE_BUTTON_WHEEL_UP, mouse)
	_expect(is_equal_approx(board.zoom, Board.MAX_ZOOM), "there is a closest")
	for i in 60:
		_wheel(battle, MOUSE_BUTTON_WHEEL_DOWN, mouse)
	_expect(is_equal_approx(board.zoom, whole), "and a furthest")

	# Going to a dino out of view.
	for i in 60:
		_wheel(battle, MOUSE_BUTTON_WHEEL_UP, battle.units[-1].position)
	board.pan(Vector2(-1e6, 0))
	battle.instant = false
	await battle._bring_into_view(battle.units[-1])
	_expect(board.way_to(battle.units[-1].figure.position).length() < Battle.FAR, "the view goes to who is acting")
	battle.instant = true

	battle.phase = Battle.Phase.MAP
	var still := board.zoom
	_wheel(battle, MOUSE_BUTTON_WHEEL_DOWN, mouse)
	_expect(board.zoom == still, "the world map keeps the wheel to itself")
	battle.queue_free()


# Every hex and unit is where it is drawn. High ground can hide some hexes behind it.
func _test_picking(battle: Battle) -> void:
	var board := battle.board
	for u in battle.units:
		_expect(u.position.is_equal_approx(board.project(u.figure.position)), "units line up with their bodies")
	var seen := battle.terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return board.pick(board.project(board.hex_top(hex))) == hex)
	_expect(seen.size() > battle.terrain.cells.size() * 0.85, "hexes are picked where they are drawn (%d)" % seen.size())


func _wheel(battle: Battle, button: MouseButton, at: Vector2) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = true
	event.position = at
	battle._unhandled_input(event)


func _key(key: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = key
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
