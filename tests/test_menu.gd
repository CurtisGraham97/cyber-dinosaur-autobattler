extends SceneTree
# The Escape menu, saving in the middle of a battle, turning the camera and having it follow
# dinos, going through them with Tab, and the gold setting for online battles. Uses the real save and settings files, and puts them back.
# Give a folder to save screenshots (not headless).

var failures := 0
var folder := ""
var battle: Battle
var kept := {}


func _initialize() -> void:
	Story.record_path = "user://test_story.save"
	if not OS.get_cmdline_user_args().is_empty():
		folder = OS.get_cmdline_user_args()[0]
	for path: String in [Campaign.SAVE, Campaign.FIGHT_SAVE, Sound.SETTINGS]:
		if FileAccess.file_exists(path):
			kept[path] = FileAccess.get_file_as_bytes(path)
		Campaign.erase_save(path)
	_run.call_deferred()


func _run() -> void:
	battle = load("res://scenes/main.tscn").instantiate()
	root.add_child(battle)
	await _frames(3)

	# At the title there is nothing to save or leave.
	_escape()
	_expect(battle.menu.is_open() and paused, "escape opens the menu")
	_expect(not battle.menu._save_button.visible and not battle.menu._menu_button.visible, "the title has no save or exit to menu")
	await _shot("title")
	_escape()
	_expect(not battle.menu.is_open() and not paused, "and closes it")

	await _test_icons()
	await _test_help()
	await _test_saving()
	await _test_camera()
	await _test_tab()
	await _test_gold()

	for path: String in [Campaign.SAVE, Campaign.FIGHT_SAVE, Sound.SETTINGS]:
		Campaign.erase_save(path)
		if kept.has(path):
			FileAccess.open(path, FileAccess.WRITE).store_buffer(kept[path])
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


# The gear and question mark in the corner, and the mute switch.
func _test_icons() -> void:
	var corner := battle.menu.get_children().filter(func(n: Node) -> bool: return n is Button)
	_expect(corner.map(func(b: Button) -> String: return b.tooltip_text) == ["Settings", "Help"], "the corner has both icons")
	_expect(corner.all(func(b: Button) -> bool: return root.get_visible_rect().encloses(b.get_global_rect())), "and they are all on the screen")
	corner[1].pressed.emit()
	_expect(battle.menu.is_open() and battle.menu.guide.visible, "the question mark opens Help")
	_escape()
	corner[0].pressed.emit()
	_expect(battle.menu.is_open() and battle.menu._plate.visible, "the gear opens the settings")
	var was := Sound._me.muted
	var volumes := Sound._me.volumes.duplicate()
	Sound.set_muted(false)
	var switch: Button = battle.menu._plate.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text == "Mute")[0]
	switch.button_pressed = true
	var music := AudioServer.get_bus_index("Music")
	var file := ConfigFile.new()
	file.load(Sound.SETTINGS)
	_expect(AudioServer.is_bus_mute(music) and AudioServer.is_bus_mute(AudioServer.get_bus_index("Sounds")) and file.get_value("volume", "muted"), "mute silences everything and is remembered")
	_expect(Sound._me.volumes == volumes, "and keeps the volumes")
	await _shot("muted")
	switch.button_pressed = false
	_expect(not Sound._me.muted and AudioServer.is_bus_mute(music) == (volumes["Music"] <= 0.0), "pressing it again brings the sound back")
	Sound.set_muted(true)
	var slider: HSlider = battle.menu._plate.find_children("*", "HSlider", true, false)[0]
	slider.value = 0.5 if volumes["Music"] != 0.5 else 0.6
	_expect(not Sound._me.muted and not switch.button_pressed, "and so does moving a slider")
	slider.value = volumes["Music"]
	Sound.set_muted(was)
	_escape()


# The cards about each dino, from the title and from the menu.
func _test_help() -> void:
	battle.screen._page.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text == "Help")[0].pressed.emit()
	var guide := battle.menu.guide
	_expect(battle.menu.is_open() and guide.is_visible_in_tree() and not battle.menu._plate.visible, "the title opens the cards")
	for id: String in Catalog.TYPES:
		guide._tiles[id].pressed.emit()
		await _frames(2)
		var words := " ".join(guide._card.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text))
		_expect(guide.showing == id and words.contains(Catalog.get_type(id)["name"]) and words.contains(Ability.info(id)) and words.contains(Ability.gain(id))
				and words.contains(Catalog.strong_against(id)["why"]) and words.contains(Catalog.weak_against(id)["why"]), "%s's card says it all" % id)
		_expect(guide._card.size.y <= 613.0 and guide._card.size.x <= 977.0, "%s's card fits (%s)" % [id, guide._card.size])
		await _shot("card_" + id)
	battle.menu._tabs[false].pressed.emit()
	_expect(not guide.visible and battle.menu._plate.visible, "the gear goes to the settings")
	await _shot("menu_tab")
	battle.menu._tabs[true].pressed.emit()
	_expect(guide.visible and guide.showing == Catalog.TYPES.keys()[-1], "Help comes back to the same card")
	_escape()
	_expect(not battle.menu.is_open() and not paused, "escape closes it")
	_escape()
	_expect(battle.menu._plate.visible and not guide.visible, "and it opens at the settings")
	_escape()


func _test_saving() -> void:
	battle.screen._world = "gondra"
	battle.screen._start("battery")
	battle.screen.story.dismiss()
	var run := battle.screen.run
	run.world[0][0][0]["objective"] = "uplink"
	_escape()
	_expect(battle.menu._save_button.visible and battle.menu._menu_button.visible, "the map can be left")
	_escape()
	battle.instant = true
	battle.screen._on_chosen(0)
	battle._on_fight_pressed()
	await _settle()
	var objective := battle.mission.objective
	# A few activations, then part of one.
	for i in 3:
		var f: Fighter = battle.game.living(0).filter(func(o: Fighter) -> bool: return o.ready)[0]
		battle.chosen = f.index
		battle._command(Ai.choose(battle.mission)[0])
		await _settle()
		if battle.game.active != -1:
			battle._command({"type": "end", "unit": battle.game.active})
			await _settle()
	var mover: Fighter = battle.game.living(0).filter(func(o: Fighter) -> bool: return o.ready)[0]
	# A stunned enemy would have no turn to leave in, further down.
	for f in battle.game.living(1):
		f.stunned = false
		f.ready = true
	battle.chosen = mover.index
	battle._command({"type": "move", "unit": mover.index, "hex": battle.game.reachable(mover).keys()[0]})
	await _settle()
	_expect(battle.game.active == mover.index, "a dino is part-way through its activation")
	var before := var_to_str(battle.game.to_state())
	var dice := battle.game.dice()
	_escape()
	battle.menu._save_button.pressed.emit()
	_expect(battle.menu._note.text == "Saved.", "saving says so (%s)" % battle.menu._note.text)
	await _shot("battle")
	battle.menu._menu_button.pressed.emit()
	_expect(not paused and battle.phase == Battle.Phase.MAP and battle.screen.at_title and battle.units.is_empty(), "exit to menu goes to the title")

	# Carry on from the title.
	var saved := Campaign.load_save()
	_expect(saved != null and saved.state == Campaign.AT, "the run is saved")
	# The map is made again from the seed, without this test's change to it.
	saved.world[0][0][0]["objective"] = objective
	battle.screen._resume(saved)
	await _frames(1)
	_expect(battle.phase == Battle.Phase.BATTLE and var_to_str(battle.game.to_state()) == before, "the battle carries on where it was")
	_expect(battle.game.dice() == dice and battle.chosen == mover.index and not battle.busy, "with the same dice and dino")
	await _shot("resumed")

	# Leave while the enemy is moving.
	battle.instant = false
	# One on guard, or holding an uplink, could end its go without moving, which takes no time at all.
	for f in battle.game.living(1):
		f.guard = false
		if f.hex in battle.mission.sites:
			f.hex = battle.game.reachable(f).keys().filter(func(hex: Vector2i) -> bool: return hex != f.hex)[0]
	battle._command({"type": "end", "unit": mover.index})
	await _frames(4)
	_expect(battle.busy, "the enemy is acting")
	_escape()
	_expect(battle.menu._save_button.visible and battle.menu._menu_button.visible, "a battle that was carried on can be left")
	var still := battle.units.map(func(u: Unit) -> Vector2: return u.position)
	await create_timer(0.3).timeout
	_expect(still == battle.units.map(func(u: Unit) -> Vector2: return u.position), "a solo battle stops while the menu is open")
	battle.menu._menu_button.pressed.emit()
	var give_up := Time.get_ticks_msec() + 5000
	while not battle.screen.at_title and Time.get_ticks_msec() < give_up:
		await process_frame
	_expect(battle.screen.at_title and Engine.time_scale == 1.0 and not battle.instant and battle.units.is_empty(), "leaving in the enemy's turn works")
	saved = Campaign.load_save()
	saved.world[0][0][0]["objective"] = objective
	battle.screen._resume(saved)
	_expect(var_to_str(battle.game.to_state()) == before, "and goes back to the last decision")

	# Damaged or outdated saves start the battle again instead.
	var good := saved.saved_fight()
	var bad := good.duplicate(true)
	bad["state"]["fighters"].pop_back()
	saved.save_fight(bad["state"], 5)
	battle._start_mission(saved)
	_expect(battle.phase == Battle.Phase.PREP and battle.units.size() == battle.roster.size() + battle.wave.size(), "a fight that doesn't fit is deployed for again")
	saved.save_fight(good["state"], good["dice"])
	saved.lives -= 1
	_expect(saved.saved_fight().is_empty(), "a save is only for its own fight")
	saved.lives += 1
	_expect(not saved.saved_fight().is_empty(), "which it still is")
	battle._start_mission(saved)
	battle._on_map_pressed()
	battle._on_map_pressed()
	_expect(battle.phase == Battle.Phase.MAP and saved.saved_fight().is_empty() and not FileAccess.file_exists(Campaign.FIGHT_SAVE), "a finished fight is forgotten")


func _test_camera() -> void:
	var run := battle.screen.run
	run.saves = false
	run.roster.assign([Campaign.new_dino("trex"), Campaign.new_dino("raptor")])
	run.row = -1
	run.state = Campaign.WAITING
	run.lives = 3
	run.lost = false
	battle.screen.show_map()
	battle.screen._on_chosen(0)
	battle.instant = true
	battle._on_fight_pressed()
	await _settle()
	battle.instant = false
	var board := battle.board
	var middle := Board.MAP_AREA.get_center()
	var pivot := board.ground_at(middle, battle.terrain.heights[board.pick(middle)])
	var before := board.yaw
	_key(KEY_E, true)
	battle._pan_with_keys(0.2)
	_key(KEY_E, false)
	_expect(is_equal_approx(board.yaw, before + Battle.TURN_SPEED * 0.2), "E turns the view")
	_key(KEY_Q, true)
	battle._pan_with_keys(0.2)
	_key(KEY_Q, false)
	_expect(is_equal_approx(board.yaw, before), "Q turns it back")
	var slowest := 0
	for i in 12:
		var from := Time.get_ticks_usec()
		battle._move_camera(board.turn.bind(30.0), Vector2.ZERO)
		slowest = maxi(slowest, Time.get_ticks_usec() - from)
		_expect(board.project(pivot).distance_to(middle) < 3.0, "it turns around the middle")
		for u in battle.units:
			_expect(board.project(u.figure.position).distance_to(u.position) < 0.1, "bars stay on their dinos")
		var wrong := battle.terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return board.pick(board.project(board.hex_top(hex))) != hex and battle.terrain.heights[hex] == Terrain.MAX_HEIGHT)
		_expect(wrong.is_empty(), "hexes are where they are drawn at %d degrees" % board.yaw)
		if i in [3, 7]:
			await _shot("turned_%d" % board.yaw)
	print("turning takes up to %.1f ms" % (slowest / 1000.0))

	# Picking a dino, then having it act, brings it to the middle.
	for i in [0, 1]:
		var u := battle.units[i]
		battle.chosen = -1
		board.pan(Vector2(-4000, 0))
		for other in battle.units:
			battle._put_on_screen(other)
		battle._battle_click(u.position)
		_expect(battle.chosen == i, "a dino is picked")
		await create_timer(1.0).timeout
		_expect(board.project(u.figure.position).distance_to(middle) < 3.0, "the camera goes to %s (%s away)" % [u.fighter.type_id, board.project(u.figure.position).distance_to(middle)])
	await _shot("centred")
	var mover := battle.units[1]
	var reach := battle.game.reachable(mover.fighter)
	var far: Vector2i = reach.keys()[0]
	for hex: Vector2i in reach:
		# Not so far that its activation ends, as then the camera goes to the enemy.
		if reach[hex] > reach[far] and reach[hex] < battle.game.move_points(mover.fighter):
			far = hex
	battle._command({"type": "move", "unit": 1, "hex": far})
	await _settle()
	await create_timer(0.6).timeout
	_expect(board.project(mover.figure.position).distance_to(middle) < 3.0, "and stays with it as it moves")
	_key(KEY_A, true)
	await _frames(8)
	_key(KEY_A, false)
	var away := board.project(mover.figure.position).distance_to(middle)
	await create_timer(0.4).timeout
	_expect(away > 5.0 and is_equal_approx(board.project(mover.figure.position).distance_to(middle), away), "but lets the player look away")
	_escape()
	_key(KEY_A, true)
	battle._pan_with_keys(0.2)
	_key(KEY_A, false)
	_expect(is_equal_approx(board.project(mover.figure.position).distance_to(middle), away), "and keeps still under the menu")
	_escape()
	battle._go_to_title()


func _test_tab() -> void:
	battle.screen._start("battery")
	battle.screen.story.dismiss()
	var run := battle.screen.run
	run.saves = false
	# With nobody to rescue or escort, who would be one more.
	run.world[0][0][0]["objective"] = "demolition"
	run.roster.assign(["trex", "raptor", "dilo"].map(Campaign.new_dino))
	run.row = -1
	run.state = Campaign.WAITING
	battle.screen.show_map()
	battle.screen._on_chosen(0)
	battle.selected = battle.roster[1]
	battle._update_ui()
	_escape()
	_expect(battle.selected.is_empty() and not battle.units[1].selected and not battle.menu.is_open(), "Escape lets go of a dino while placing them")
	battle.instant = true
	battle._on_fight_pressed()
	await _settle()
	var picked := []
	for i in 4:
		_tab()
		picked.append(battle.chosen)
	_expect(picked == [0, 1, 2, 0], "Tab goes through the dinos and round again (%s)" % [picked])
	_expect(root.gui_get_focus_owner() == null, "and not through the buttons")
	await _shot("tab")
	_tab(true)
	_expect(battle.chosen == 2, "Shift and Tab goes back")
	_tab(false, true)
	_expect(battle.chosen == 2, "holding it down does nothing more")
	battle.aiming = true
	_tab()
	_expect(battle.chosen == 0 and not battle.aiming, "it puts away an ability being aimed")
	battle.game.fighters[1].ready = false
	_tab()
	_expect(battle.chosen == 2, "one that has acted is passed over")
	battle.game.fighters[0].hp = 0.0
	_tab()
	_expect(battle.chosen == 2, "and so is a dead one")
	battle.game.fighters[0].hp = 1.0
	battle.menu.toggle()
	_tab()
	_expect(battle.chosen == 2, "nothing is picked under the menu")
	_escape()
	_expect(battle.chosen == 2 and not battle.menu.is_open(), "closing the menu keeps the dino picked")
	battle.busy = true
	_tab()
	_expect(battle.chosen == 2, "or while something is happening")
	battle.busy = false
	battle.game.active = 2
	_tab()
	_expect(battle.chosen == 2 and battle.status_label.text.begins_with("Finish with"), "a dino that has started has to finish")
	_escape()
	_expect(battle.chosen == 2 and battle.menu.is_open(), "so Escape can only open the menu")
	_escape()
	battle.game.active = -1

	# Escape lets go of things before it opens the menu.
	battle.aiming = true
	_escape()
	_expect(battle.chosen == 2 and not battle.aiming and not battle.menu.is_open(), "Escape stops aiming")
	battle._inspect(battle.game.living(1)[0].index)
	_escape()
	_expect(battle.chosen == -1 and battle.inspected == -1 and not battle.menu.is_open(), "then lets go of the dino, and of one being looked at")
	_expect(not battle.units.any(func(unit: Unit) -> bool: return unit.selected) and battle.status_label.text.begins_with("Your turn"), "and shows it")
	_escape()
	_expect(battle.menu.is_open(), "then opens the menu")
	_escape()
	battle.busy = true
	battle._inspect(battle.game.living(1)[0].index)
	_escape()
	_expect(battle.inspected == -1 and not battle.menu.is_open(), "an enemy can be let go of in its own turn")
	battle.busy = false
	battle._go_to_title()
	_tab()
	_expect(battle.phase == Battle.Phase.MAP, "the title takes no notice")


func _tab(back := false, held := false) -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_TAB
	event.physical_keycode = KEY_TAB
	event.shift_pressed = back
	event.echo = held
	event.pressed = true
	root.push_input(event)


func _test_gold() -> void:
	battle.lobby.open()
	await _shot("lobby")
	var sliders := battle.lobby.find_children("*", "HSlider", true, false)
	_expect(sliders.size() == 1 and sliders[0].value == HostGame.GOLD, "the lobby has a gold slider")
	sliders[0].value = 1200
	_expect(battle.lobby._gold == 1200, "which sets the gold")
	_escape()
	_expect(battle.menu._menu_button.visible, "the lobby can be left")
	battle.menu._menu_button.pressed.emit()
	_expect(not battle.lobby.visible and battle.screen.at_title, "for the title")

	var sent := []
	var host := HostGame.new(["A", "B"], [0, 1], 0, 1200)
	host.outgoing.connect(func(side: int, message: Dictionary) -> void: sent.append([side, message]))
	host.begin()
	_expect(sent.size() == 2 and sent.all(func(s: Array) -> bool: return s[1]["budget"] == 1200), "both players are told")
	_expect(HostGame.new(["A", "B"], [0, 1], 0, 99999).budget == HostGame.MAX_GOLD, "there is a most")
	var land: Terrain = host._terrain
	var all := {"laser": 3, "shield": 3, "armour": 3, "flesh": 3, "bomb": 3, "implant": 1}
	for case in [["trex", {"laser": 3, "shield": 3, "armour": 3}, 3, true], ["trex", {"laser": 3, "shield": 3, "armour": 3}, 4, false]]:
		var army := _army(land, case[0], case[1], case[2])
		var cost := 0
		for entry in army:
			cost += Catalog.cost(entry["id"]) + Gear.value(entry["gear"])
		_expect((cost <= 1200) == case[3] and (Match.check_army(army, 0, land, host.budget) == "") == case[3], "an army of %d gold is %s" % [cost, "allowed" if case[3] else "refused"])
	# The biggest army anyone could send has to fit in a message.
	var named := _army(land, "brachio", all, Match.MAX_ARMY)
	for entry in named:
		Fighter.rename(entry, "W".repeat(99))
	var biggest := Wire.encode({"type": "army", "entries": named}).size()
	print("the biggest army is %d of %d bytes" % [biggest, Wire.MAX_FROM_GUEST])
	_expect(biggest <= Wire.MAX_FROM_GUEST, "the biggest army can be sent")
	for budget in [0, 50000]:
		var setup: Dictionary = sent[0][1].duplicate(true)
		setup["budget"] = budget
		_expect(not battle._on_setup(setup), "a host can't set %d gold" % budget)


func _army(land: Terrain, id: String, gear: Dictionary, count: int) -> Array:
	var spots := land.cells.keys().filter(func(hex: Vector2i) -> bool: return land.in_zone(hex, 0) and land.can_stand(hex, Catalog.tags(id)))
	return range(count).map(func(i: int) -> Dictionary: return {"id": id, "hex": spots[i], "gear": gear.duplicate()})


func _escape() -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_ESCAPE
	event.pressed = true
	battle.menu._input(event)


func _key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()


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
	root.get_texture().get_image().save_png("%s/menu_%s.png" % [folder, shot_name])


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
