extends SceneTree
# The story: every page has its picture and fits on the screen, each turns up at the right moment,
# and what is remembered between runs. Keeps its record away from the player's. Give a folder to
# save screenshots (not headless).

var failures := 0
var folder := ""
var battle: Battle
var story: StoryScreen


func _initialize() -> void:
	Story.record_path = "user://test_story.save"
	_forget()
	if not OS.get_cmdline_user_args().is_empty():
		folder = OS.get_cmdline_user_args()[0]
	_run.call_deferred()


func _run() -> void:
	battle = load("res://scenes/main.tscn").instantiate()
	root.add_child(battle)
	battle.instant = true
	story = battle.screen.story
	await process_frame
	_test_record()
	await _test_pages()
	await _test_moments()
	await _test_endings()
	_forget()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


func _forget() -> void:
	if FileAccess.file_exists(Story.record_path):
		DirAccess.remove_absolute(Story.record_path)


func _campaign(world: String, continent := 0) -> Campaign:
	var run := Campaign.begin(["battery"], 11, world)
	run.saves = false
	run.continent = continent
	return run


func _test_record() -> void:
	var run := _campaign("ossara")
	_expect(Story.opening("ossara", "herd", Story.record())["picture"] == "open_ossara", "it starts at the beginning")
	run.lost = true
	var seen := []
	for i in 9:
		Story.note_end(run)
		var page := Story.opening("ossara", "herd", Story.record())
		_expect(page["picture"].begins_with("retry_"), "losing starts again")
		seen.append(page["lines"][-1][1])
	_expect(seen.slice(0, 8).all(func(text: String) -> bool: return seen.slice(0, 8).count(text) == 1) and seen[8] == seen[4], "with different words each time, then in turn")
	_expect(Story.opening("gondra", "herd", Story.record())["picture"] == "open_gondra", "only in that world")
	run.lost = false
	run.won = true
	run.roster[1]["name"] = "Dave"
	Story.note_end(run)
	_expect(Story.record() == {"losses": {}, "won": {"ossara": {"name": "Dave", "mech": false}}}, "winning is remembered: %s" % Story.record())
	_expect(Story.opening("ossara", "herd", Story.record())["picture"] == "again", "a won world is told again")
	_expect(str(Story.opening("gondra", "herd", Story.record())).contains("Dave walked us"), "the next remembers who won it")
	for rubbish in ["", "[]", "{\"losses\": 3, \"won\": {\"ossara\": 1}}", "{\"losses\": {\"ossara\": \"x\"}}"]:
		FileAccess.open(Story.record_path, FileAccess.WRITE).store_string(rubbish)
		_expect(Story.record() == {"losses": {}, "won": {}}, "a damaged record is ignored")
	_forget()


# Every page there is, for how it looks.
func _test_pages() -> void:
	var pages := []
	for world: String in WorldAtlas.WORLDS:
		for starter: String in Campaign.STARTERS:
			pages.append(Story.opening(world, starter, {"losses": {}, "won": {Story.BEFORE.get(world, "none"): {"name": "Wwwwwwwwwwwwww", "mech": true}}}))
		for continent in 7:
			var run := _campaign(world, continent)
			_expect(run.world.size() == 7, "seven continents")
			pages.append_array([Story.arrival(run), Story.boss(run)])
			if world == "ossara" and continent < Story.UNMASKED:
				_expect(not str(pages.slice(-2)).contains("Mother") and pages[-2]["picture"] == "mother_ossara", "nobody knows who M. is yet")
			run.lost = true
			pages.append(Story.ending(run))
			_expect((pages[-1]["picture"] == "lost") != (world == "ossara" and continent < Story.UNMASKED), "nor on losing")
		var won := _campaign(world, 6)
		won.won = true
		pages.append(Story.ending(won))
		pages.append_array(pages[-1].get("choices", []).map(func(choice: Array) -> Dictionary: return choice[1]))
	for losses in range(1, 9):
		pages.append(Story.opening("ossara", "herd", {"losses": {"ossara": losses}, "won": {}}))
	pages.append(Story.opening("ossara", "herd", {"losses": {}, "won": {"ossara": {}}}))
	var shot := {}
	for page: Dictionary in pages:
		story.dismiss()
		story.tell([page])
		await _frames(3)
		var plate: Control = story.column.get_parent()
		_expect(story.picture.texture != null and story.picture.size == Vector2(1280, 720), "%s has a picture" % page["picture"])
		_expect(plate.position.y >= 20.0 and plate.get_rect().end.y <= 700.0 and plate.size.x == StoryScreen.WIDE, "%s fits: %s" % [page["title"], plate.get_rect()])
		_expect(plate.size.y <= plate.get_combined_minimum_size().y + 1.0, "with nothing empty")
		if not shot.has(page["picture"]):
			shot[page["picture"]] = true
			await _shot(page["picture"])
	story.dismiss()


func _pictures() -> Array:
	return story.pages.map(func(page: Dictionary) -> String: return page["picture"])


func _click(index := 0) -> void:
	var button: Button = story.column.find_children("*", "Button", true, false)[index]
	var at := button.get_global_rect().get_center()
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.global_position = at
		event.pressed = down
		root.push_input(event, true)


func _test_moments() -> void:
	var old := FileAccess.get_file_as_bytes(Campaign.SAVE) if FileAccess.file_exists(Campaign.SAVE) else PackedByteArray()
	battle.screen._world = "ossara"
	battle.screen._start("battery")
	var run := battle.screen.run
	run.saves = false
	Campaign.erase_save()
	if not old.is_empty():
		FileAccess.open(Campaign.SAVE, FileAccess.WRITE).store_buffer(old)
	_expect(_pictures() == ["open_ossara", "mother_ossara"], "a new run opens with the story")
	await _frames(3)
	_click()
	await _frames(3)
	_expect(_pictures() == ["mother_ossara"] and story.visible, "one page at a time")
	_click()
	await _frames(3)
	_expect(not story.visible and battle.screen._map_page.visible, "then the map")

	# A boss, met once.
	var stop: Dictionary = run.world[0][0][0]
	stop["kind"] = "boss"
	stop["objective"] = "boss"
	battle.screen._on_chosen(0)
	_expect(_pictures() == ["boss_ossara_1"] and battle.phase == Battle.Phase.PREP, "the boss is introduced")
	await _frames(3)
	_click()
	await _frames(3)
	_expect(not story.visible, "before deploying")
	battle._clear_mission()
	battle._start_mission(run)
	_expect(not story.visible, "but not again on a second try")
	battle._clear_mission()
	battle.phase = Battle.Phase.MAP

	# It falls.
	var result := run.finish_fight(true, [])
	battle.screen.show_result(result)
	_expect(not story.visible and _words(battle.screen).contains("Behind the gate is a field."), "what it left is told with the spoils")
	await _shot("after_boss")
	run.take_spoils(run.spoils[0])
	battle.screen.show_map()
	_expect(_pictures() == ["mother_ossara"] and str(story.pages).contains("Ramjaw had been so tired"), "she writes on the next continent")
	battle.screen.show_title()
	_expect(not story.visible, "leaving puts it away")


func _test_endings() -> void:
	var run := _campaign("velucia", 6)
	run.won = true
	for mechs in [0, 1, 2, 4]:
		for i in run.roster.size():
			run.roster[i]["gear"] = {"laser": 3, "shield": 3, "armour": 3, "flesh": 3} if i < mechs else {}
		var second: String = Story.ending(run)["choices"][1][1]["picture"]
		_expect(second == ("end_move_over" if mechs >= 2 else "end_let_go"), "%d of 4 mechanical: %s" % [mechs, second])
	battle.screen.run = run
	battle.screen.show_result({})
	await _frames(3)
	_click(1)
	await _frames(3)
	_expect(_pictures() == ["end_move_over"], "what is said decides the ending")
	await _shot("end_move_over")
	battle.screen.show_result({})
	_expect(story.pages.size() == 1, "it is told once")
	_click()
	await _frames(3)
	_expect(not story.visible and _words(battle.screen).contains("Velucia is yours"), "then how the run went")
	_expect(Story.record()["won"].is_empty(), "a run that isn't saved isn't remembered")


func _words(under: Node) -> String:
	return " ".join(under.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text))


func _frames(count: int) -> void:
	for i in count:
		await process_frame


func _shot(shot_name: String) -> void:
	if folder == "":
		return
	await create_timer(0.4).timeout
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/story_%s.png" % [folder, shot_name])


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
