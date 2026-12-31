extends SceneTree
# The bars of the fight screen, the card with the chance to hit, and naming dinos. Everything is
# done with real mouse and key events. Uses no saves. Give a folder to save screenshots (not headless).

var failures := 0
var folder := ""
var battle: Battle


func _initialize() -> void:
	if not OS.get_cmdline_user_args().is_empty():
		folder = OS.get_cmdline_user_args()[0]
	_run.call_deferred()


func _run() -> void:
	battle = load("res://scenes/main.tscn").instantiate()
	root.add_child(battle)
	battle.instant = true
	await _frames(2)
	await _test_naming_in_campaign()
	await _test_toolbar()
	await _test_arrivals()
	await _test_odds()
	await _test_army()
	await _test_win()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


func _campaign(ids: Array) -> Campaign:
	var run := Campaign.begin(["battery"], 11, "gondra")
	run.saves = false
	run.world[0][0][0]["objective"] = "defend"
	run.roster.assign(ids.map(func(id: String) -> Dictionary: return Campaign.new_dino(id)))
	battle.screen.run = run
	return run


func _test_naming_in_campaign() -> void:
	var run := _campaign(["trex", "raptor"])
	battle.screen.show_map()
	await _frames(2)
	_click(_pencils(battle.screen)[1])
	await _frames(2)
	_type("Dave")
	await _frames(1)
	_expect(_box() != null and _box().text == "Dave", "the pencil on the map opens a box")
	# As when a co-op partner does something.
	battle.screen.show_map()
	battle.screen._redraw.call()
	await _frames(2)
	pass
	_expect(_box() != null and _box().text == "Dave", "which outlives the page being made again")
	_press(KEY_ENTER)
	await _frames(2)
	_expect(run.roster[1].get("name") == "Dave" and not run.roster[0].has("name") and _box() == null, "Enter keeps the name")
	_expect(_words(battle.screen).contains("Dave") and _words(battle.screen).contains("Raptor"), "it is shown, and so is the kind")
	_click(_pencils(battle.screen)[1])
	await _frames(2)
	_type("Nope")
	_press(KEY_ESCAPE)
	await _frames(2)
	_expect(run.roster[1]["name"] == "Dave" and _box() == null and not battle.menu.is_open(), "Escape cancels, without opening the settings")
	_press(KEY_ESCAPE)
	_expect(battle.menu.is_open(), "and opens them the next time")
	_press(KEY_ESCAPE)

	for kind: String in ["ranch", "tech"]:
		run.row = 0
		run.lane = 0
		run.state = Campaign.WAITING
		var lane: int = run.world[0][0][0]["next"][0]
		var stop: Dictionary = run.world[0][1][lane]
		stop["kind"] = kind
		stop["objective"] = ""
		stop.erase("shops")
		battle.screen._on_chosen(lane)
		await _frames(2)
		_click(_pencils(battle.screen._page)[0])
		await _frames(2)
		_type("Rex " + kind)
		_click_at(Vector2(640, 90))
		await _frames(2)
		_expect(run.roster[0].get("name") == "Rex " + kind and _box() == null, "a click elsewhere at the %s keeps the name" % kind)
		run.leave()
	battle.screen.show_map()
	await _frames(2)
	_click(_pencils(battle.screen)[0])
	await _frames(2)
	_type("T-rex")
	_press(KEY_ENTER)
	_expect(not run.roster[0].has("name"), "its kind's name is the same as none")


func _test_toolbar() -> void:
	var run := _campaign(Catalog.TYPES.keys())
	run.tech.assign(Tech.TYPES.keys())
	for dino in run.roster:
		dino["gear"] = {"rockets": 3, "shield": 3, "armour": 3, "flesh": 3, "bomb": 3, "implant": 1}
		dino["name"] = "Wwwwwwwwwwwwww"
	run.travel(0)
	battle._start_mission(run)
	await _frames(2)
	_expect(not battle.slots.visible and battle.stage_label.visible, "nothing to use while deploying")
	battle._on_fight_pressed()
	await _settle()
	var slots: Array[Button] = [battle.melee_button, battle.ranged_button, battle.ability_button, battle.bomb_button, battle.interact_button]
	var places := slots.map(func(b: Button) -> Rect2: return b.get_global_rect())
	_expect(battle.keys_help.visible and slots.all(func(b: Button) -> bool: return b.is_visible_in_tree() and b.disabled), "with nobody picked the slots are grey, and the keys are explained")
	var bar := Rect2(0, Battle.FIELD.end.y, 1280, 720 - Battle.FIELD.end.y)
	for i in run.roster.size():
		battle.chosen = i
		battle._show_options()
		await _frames(2)
		var f := battle.game.fighters[i]
		var words := _words(battle.stat_card)
		_expect(not battle.keys_help.visible and words.contains(f.display_name) and words.contains(Catalog.get_type(f.type_id)["name"]), "%s's name and kind are shown" % f.type_id)
		_expect(words.contains(Ability.info(f.type_id, true)) and words.contains(Gear.bomb_info(3, f.tags)) and words.contains(Ability.gain(f.type_id)), "and what it can do and carries")
		_expect(f.perks.all(func(id: String) -> bool: return words.contains(Tech.TYPES[id]["info"])) and Ability.extras(f.type_id).all(func(e: Array) -> bool: return words.contains(e[1])), "and its upgrades and the rest")
		_expect(slots.map(func(b: Button) -> Rect2: return b.get_global_rect()) == places, "the slots stay where they are for %s" % f.type_id)
		for b in slots + [battle.fight_button, battle.map_button]:
			_expect(bar.encloses(b.get_global_rect()) and b.get_minimum_size().x <= b.size.x and b.get_minimum_size().y <= b.size.y, "'%s' fits" % b.text.replace("\n", " "))
		_expect(battle.stat_card.get_global_rect().end.x <= places[0].position.x and bar.encloses(battle.stat_card.get_global_rect()), "the card keeps clear of the slots (%s)" % battle.stat_card.get_global_rect())
	battle.busy = true
	battle._show_options()
	_expect(slots.map(func(b: Button) -> Rect2: return b.get_global_rect()) == places and slots.all(func(b: Button) -> bool: return b.is_visible_in_tree() and b.disabled), "and while something plays, when none can be used")
	battle.chosen = -1
	battle._acting = 2
	battle._show_options()
	await _frames(2)
	_expect(battle.stat_card.visible and battle._slot_fighter() == battle.game.fighters[2], "with whoever is doing it on the toolbar")
	battle.busy = false
	battle.chosen = 0
	battle._show_options()
	# The bars keep the mouse from the map.
	var zoom := battle.board.zoom
	var at := battle.game.fighters[0].hex
	for spot in [Vector2(600, 565), Vector2(500, 650), Vector2(1100, 30)]:
		_click_at(spot)
		_wheel(spot)
	await _settle()
	_expect(battle.board.zoom == zoom and battle.game.fighters[0].hex == at and battle.chosen == 0, "the bars don't let clicks or the wheel through")


# The pop-up for enemies who come later, but not for those there at the start.
func _test_arrivals() -> void:
	var game := battle.mission
	var plate := battle.arrival_plate
	_expect(not plate.visible and plate.lines.is_empty(), "nobody is announced at the start")
	var events: Array[Dictionary] = []
	for one: Array in [["raptor", {"laser": 2}], ["raptor", {"laser": 2}], ["ankylo", {"rockets": 1, "bomb": 1}], ["trike", {"shield": 1}]]:
		game._arrive({"id": one[0], "hex": Vector2i.ZERO, "gear": one[1]}, events)
	var turn := game.turn
	game.turn = 1
	await battle._play(events.slice(0, 1))
	_expect(not plate.visible, "nor in the first turn")
	game.turn = 3
	# Shown as the last to be added, so that it is there to be looked at.
	await battle._play(events.slice(1))
	await _frames(2)
	_expect(plate.visible and plate.lines == ["A Raptor with Laser II appeared!", "An Ankylo with Rockets I and a bomb appeared!", "A Trike appeared!"], "those who come later are, with their weapons: %s" % [plate.lines])
	_expect(ArrivalPlate.describe([game.fighters[-3], game.fighters[-4]]) == ["A Raptor with Laser II appeared!  x2"], "two of a kind share a line")
	_expect(Battle.FIELD.encloses(plate.get_global_rect()), "all of it on the map")
	await create_timer(1.0).timeout
	_expect(plate.visible and plate.modulate.a == 1.0, "it stays for a while")
	await _shot("arrivals")
	await create_timer(3.0).timeout
	_expect(not plate.visible, "then goes")
	game.turn = turn


func _test_odds() -> void:
	var game := battle.mission
	var land := game.terrain
	battle.board.zoom_at(Board.MAP_AREA.get_center(), 0.01)
	for f in game.fighters:
		f.perks = []
	var foe: Fighter = game.living(1)[0]
	var trex := game.fighters[10]
	var raptor := game.fighters[1]
	trex.gear = {}
	trex.armed = false
	# Somewhere flat to stand, with each at a distance from the enemy.
	var flat := func(hex: Vector2i) -> bool: return land.cells.has(hex) and land.is_open(hex) and not land.cut_off.has(hex) and game.fighter_at(hex) == null
	for hex: Vector2i in land.cells:
		if flat.call(hex) and Hex.neighbours(hex).filter(flat).size() == 6 and game.fighters.all(func(f: Fighter) -> bool: return f == foe or Hex.distance(f.hex, hex) > 4):
			foe.hex = hex
			break
	var ring := func(far: int) -> Vector2i: return land.cells.keys().filter(func(hex: Vector2i) -> bool: return flat.call(hex) and Hex.distance(hex, foe.hex) == far and land.can_see(hex, foe.hex))[0]
	trex.hex = ring.call(1)
	_place(foe)
	_place(trex)
	_pick(trex)
	battle._pick_attack(false)
	await _point_at(foe)
	var card := battle.hit_card
	var words := _words(card)
	_expect(card.visible and not battle.game.fighters[trex.index].acted, "pointing at an enemy shows the odds before any click")
	_expect(words.contains("%d%%" % game.hit_chance(trex, foe, trex.hex)) and card.showing[2] == game.hit_factors(trex, foe, trex.hex), "the right ones, with every reason")
	_expect(card.showing[1].contains("Melee attack") and card.showing[3] != "", "for the attack picked, with the damage")
	_expect(Battle.FIELD.encloses(card.get_global_rect()), "all of it on the map")
	battle._pick_attack(true)
	await _frames(2)
	_expect(card.showing[1].contains("Ranged attack") and card.showing[0] == game.hit_chance(trex, foe, trex.hex, true), "it follows the choice of attack")
	await _shot("odds")
	# In trees.
	var ground: int = land.cells[foe.hex]
	land.cells[foe.hex] = Terrain.TREES
	await _frames(2)
	_expect(_words(card).contains("Trees") and card.showing[0] == game.hit_chance(trex, foe, trex.hex, true), "trees count")
	land.cells[foe.hex] = ground
	# What it says a hit does is what a hit does.
	foe.bristling = true
	foe.plates = true
	battle._pick_attack(false)
	await _frames(2)
	var said := int(card.showing[3].split(" ")[1])
	var before := foe.shield + foe.armour + foe.hp
	game.roller = func() -> int: return 1
	game.apply({"type": "attack", "unit": trex.index, "target": foe.index, "ranged": false}, 0)
	_expect(absf(before - foe.shield - foe.armour - foe.hp - said) <= 1.0, "a hit does what it said: %d, %s" % [said, before - foe.shield - foe.armour - foe.hp])
	game.roller = Callable()
	foe.bristling = false
	battle._show_options()
	await _frames(2)
	_expect(card.showing[1].contains("Ranged"), "with its melee attack used, it goes by the other")
	trex.shot = true
	battle._show_options()
	await _frames(2)
	_expect(card.showing[0] == -1 and card.showing[3] == "No attack left", "or says that there is none")
	trex.shot = false
	trex.struck = false
	game.active = -1

	# Only the other one reaches.
	trex.hex = ring.call(3)
	_place(trex)
	battle._show_options()
	battle._pick_attack(false)
	await _point_at(foe)
	_expect(card.showing[1].contains("Ranged") and card.showing[4][0].contains("Only its ranged attack"), "it says when only the other attack reaches")
	# Out of reach, and behind a cliff.
	raptor.weapon = ""
	raptor.shot_range = 0
	raptor.hex = ring.call(3)
	_place(raptor)
	_pick(raptor)
	await _point_at(foe)
	_expect(card.showing[0] == -1 and card.showing[3].begins_with("Out of reach"), "it says when nothing reaches")
	battle.aiming = true
	battle._show_options()
	await _frames(2)
	var landing := game.pounce_hex(raptor, foe, raptor.hex)
	_expect(card.showing[1].begins_with("Pounce") and card.showing[0] == game.hit_chance(raptor, foe, landing), "a pounce goes by where it lands")
	await _shot("pounce")
	battle.aiming = false
	battle._show_options()
	_move_to(Vector2(600, 650))
	await _frames(2)
	_expect(not card.visible, "it goes when the mouse leaves for the toolbar")
	await _point_at(foe)
	battle.busy = true
	await _frames(2)
	_expect(not card.visible, "and while something plays")
	battle.busy = false
	await _point_at(trex)
	_expect(not card.visible, "friends have no odds")
	battle._go_to_title()


func _test_army() -> void:
	var session := NetSession.new()
	session.is_host = true
	battle.lobby.session = session
	battle.lobby.add_child(session)
	# Stay off the network.
	session.set_process(false)
	var land := Terrain.new()
	land.generate(4, 2, true)
	battle._on_setup({"type": "setup", "names": ["A", "B"], "teams": [0, 1], "you": 0, "terrain": land.to_bytes(), "biome": "meadow", "mode": "deathmatch", "sites": [], "budget": 900, "seconds": 60})
	await _frames(2)
	battle.army_buttons["trex"].pressed.emit()
	battle.army_buttons["stego"].pressed.emit()
	await _frames(2)
	_expect(battle.roster.size() == 2 and battle.army_bar.visible and not battle.gear_box.visible, "buying one leaves the others on show")
	battle._move_camera(battle.board.pan.bind(battle.board.way_to(battle.units[0].figure.position)), Vector2.ZERO)
	_click_at(battle.units[0].position - Vector2(0, 4))
	await _frames(2)
	_expect(not battle.army_bar.visible and battle.gear_box.visible and battle.stat_card.visible, "a click on one puts it on the toolbar")
	var bar := Rect2(0, Battle.FIELD.end.y, 1280, 720 - Battle.FIELD.end.y)
	_expect(bar.encloses(battle.gear_box.get_global_rect()) and bar.encloses(battle.stat_card.get_global_rect()) and battle.stat_card.get_global_rect().end.x <= battle.gear_box.get_global_rect().position.x, "with its attachments beside it")
	_expect(battle.gear_buttons.values().all(func(b: Button) -> bool: return b.get_minimum_size().x <= 195.0), "whose names fit")
	_click(battle.gear_buttons["laser"])
	_expect(battle.roster[0]["gear"] == {"laser": 1}, "they can be fitted")
	await _frames(2)

	_click(_pencils(battle.stat_card)[0])
	await _frames(2)
	var centre := battle.board._centre
	var yaw := battle.board.yaw
	for key: Key in [KEY_W, KEY_D, KEY_E]:
		_key(key, true)
		battle._pan_with_keys(0.2)
		_key(key, false)
	_expect(battle.board._centre == centre and battle.board.yaw == yaw, "typing doesn't move the view")
	_press(KEY_TAB)
	_expect(_box() != null, "nor does Tab leave the box")
	_box().select_all()
	_type("Spike")
	await _shot("army_naming")
	_press(KEY_ESCAPE)
	await _frames(2)
	_expect(_box() == null and not battle.roster[0].has("name") and not battle.selected.is_empty() and not battle.menu.is_open(), "Escape only cancels the name")
	_click(_pencils(battle.stat_card)[0])
	await _frames(2)
	_type("Spike")
	_click_at(Vector2(640, 90))
	await _frames(2)
	_expect(battle.roster[0].get("name") == "Spike" and battle.units[0].fighter.display_name == "Spike", "a click elsewhere keeps it")
	_expect(Match.check_army(battle.roster, 0, battle.terrain, 900) == "", "an army with names is allowed")
	battle._shopping = false
	battle.selected = battle.roster[0]
	battle._update_ui()
	await _frames(2)
	_expect(_words(battle.stat_card).contains("Spike") and _words(battle.stat_card).contains("T-rex"), "the card has both names")
	_press(KEY_ESCAPE)
	await _frames(2)
	_expect(battle.army_bar.visible and not battle.stat_card.visible and not battle.menu.is_open(), "Escape goes back to buying")


# --- Doing things

func _pick(f: Fighter) -> void:
	battle.chosen = f.index
	battle._show_options()


func _place(f: Fighter) -> void:
	battle._place(battle.units[f.index], Hex.center(f.hex), battle.terrain.heights[f.hex])


func _point_at(f: Fighter) -> void:
	_move_to(battle.units[f.index].position - Vector2(0, 3))
	await _frames(2)


func _move_to(at: Vector2) -> void:
	var event := InputEventMouseMotion.new()
	event.position = at
	event.global_position = at
	root.push_input(event, true)


# The picture for winning online, in each colour. Follows _test_army, which joins a pretend game.
func _test_win() -> void:
	var land := Terrain.new()
	land.generate(4, 2, true)
	for side in Unit.SIDE_COLORS.size():
		battle.game = Match.new(land, 1, 6)
		for k in 7:
			battle.game.add(Fighter.new({"id": "raptor", "hex": Vector2i(2 + k * 2, 4), "gear": {}}, side if k < 3 else (side + 1) % 6))
		battle.game.fighters[0].hp = 0.0
		battle.my_side = side
		battle.teams = [side, (side + 1) % 6]
		battle.phase = Battle.Phase.BATTLE
		battle.busy = true
		battle._on_over({"type": "over", "winner": side, "reason": "resign" if side == 1 else "won"})
		await create_timer(0.5).timeout
		var win := battle.win_screen
		_expect(win.visible and win.picture.texture.resource_path.ends_with("win_%d.webp" % side) and win.picture.size == Vector2(1280, 720), "side %d has a picture" % side)
		_expect(_words(win).contains("B resigned." if side == 1 else "You beat B.") and _words(win).contains("2 of your 3 dinos are still standing."), "it says how it went: %s" % _words(win))
		_expect(Rect2(0, 0, 1280, 720).encloses(win.rematch_button.get_parent().get_parent().get_global_rect()), "it fits")
		if side == 1:
			battle._on_notice("rematch", 1)
			await _frames(2)
			_expect(_words(win).contains("B wants a rematch."), "news shows on it")
		await _shot("win_%d" % side)
	_click(battle.win_screen.find_children("*", "Button", true, false)[1])
	await _frames(2)
	_expect(not battle.win_screen.visible and battle.fight_button.text == "Rematch" and battle.phase == Battle.Phase.OVER, "it can be put away to see the battlefield")
	battle.phase = Battle.Phase.BATTLE
	battle._on_over({"type": "over", "winner": battle.teams[1], "reason": "won"})
	await _frames(2)
	_expect(not battle.win_screen.visible, "losing has no picture")
	battle._leave_online()


func _click(control: Control) -> void:
	_click_at(control.get_global_rect().get_center())


func _click_at(at: Vector2) -> void:
	_move_to(at)
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.global_position = at
		event.pressed = down
		root.push_input(event, true)


func _wheel(at: Vector2) -> void:
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_WHEEL_UP
		event.position = at
		event.global_position = at
		event.pressed = down
		root.push_input(event, true)


# Types over whatever is selected.
func _type(text: String) -> void:
	for c in text:
		var event := InputEventKey.new()
		event.unicode = c.unicode_at(0)
		event.pressed = true
		root.push_input(event)


func _press(key: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.pressed = down
		root.push_input(event)


# Held down, for whatever asks about the keyboard itself.
func _key(key: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = key
	event.keycode = key
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()


# --- Looking at things

func _box() -> NameEdit:
	return root.gui_get_focus_owner() as NameEdit


func _pencils(under: Node) -> Array:
	return under.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.is_visible_in_tree() and b.tooltip_text == "Name this dino")


func _words(under: Node) -> String:
	return " ".join((under.find_children("*", "Label", true, false) + under.find_children("*", "RichTextLabel", true, false)).map(func(l: Control) -> String:
		return l.get_parsed_text() if l is RichTextLabel else l.text))


func _settle() -> void:
	await process_frame
	while battle.busy and battle.phase == Battle.Phase.BATTLE:
		await process_frame


func _frames(count: int) -> void:
	for i in count:
		await process_frame


func _shot(shot_name: String) -> void:
	if folder == "":
		return
	await _frames(3)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/fight_%s.png" % [folder, shot_name])


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
