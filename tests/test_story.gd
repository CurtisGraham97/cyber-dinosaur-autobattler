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
	run.lost = true
	for i in 2:
		Story.note_end(run)
	_expect(Story.record() == {"losses": {"ossara": 2}, "won": {}}, "losses are counted: %s" % Story.record())
	run.lost = false
	run.won = true
	run.roster[1]["name"] = "Dave"
	Story.note_end(run)
	_expect(Story.record() == {"losses": {}, "won": {"ossara": {"name": "Dave", "mech": false}}}, "winning is remembered: %s" % Story.record())
	for rubbish in ["", "[]", "{\"losses\": 3, \"won\": {\"ossara\": 1}}", "{\"losses\": {\"ossara\": \"x\"}}"]:
		FileAccess.open(Story.record_path, FileAccess.WRITE).store_string(rubbish)
		_expect(Story.record() == {"losses": {}, "won": {}}, "a damaged record is ignored")
	_forget()


# Every page there is, for how it looks.
func _test_pages() -> void:
	var pages := []
	for world: String in WorldAtlas.WORLDS:
		var middle := range(WorldAtlas.size(world)).map(func(continent: int) -> Dictionary: return Story.after_boss(world, continent)).filter(
				func(page: Dictionary) -> bool: return not page.is_empty())
		_expect(middle.size() == 1 and Story.after_boss(world, WorldAtlas.size(world) - 1).is_empty(), "%s has one moment after a boss, and not the last" % world)
		pages.append_array([Story.opening(world), middle[0], Story.ending(world)])
		# M never says where the eggs are.
		for page: Dictionary in pages.slice(-3):
			var said: String = page["lines"][-1][1]
			_expect(page["lines"][-1][0] == Story.M and WorldAtlas.WORLDS.values().all(func(other: Dictionary) -> bool: return not said.contains(other["name"])), "M gives nothing away: %s" % said)
	_expect(pages.size() == 9, "nine moments")
	for page: Dictionary in pages:
		story.dismiss()
		story.tell([page])
		await _frames(3)
		var plate: Control = story.column.get_parent()
		_expect(story.picture.texture != null and story.picture.size == Vector2(1280, 720), "%s has a picture" % page["picture"])
		_expect(plate.position.y >= 20.0 and plate.get_rect().end.y <= 700.0 and plate.size.x == StoryScreen.WIDE, "%s fits: %s" % [page["title"], plate.get_rect()])
		_expect(plate.size.y <= plate.get_combined_minimum_size().y + 1.0, "with nothing empty")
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
	_expect(_pictures() == ["open_ossara"] and story.visible, "a new run opens with the story")
	await _frames(3)
	_click()
	await _frames(3)
	_expect(not story.visible and battle.screen._map_page.visible, "then the map")

	# A boss, straight into the fight.
	var stop: Dictionary = run.world[0][0][0]
	stop["kind"] = "boss"
	stop["objective"] = "boss"
	battle.screen._on_chosen(0)
	_expect(battle.phase == Battle.Phase.PREP and not story.visible, "nothing is told before a boss")
	battle._clear_mission()
	battle.phase = Battle.Phase.MAP

	# It falls.
	var result := run.finish_fight(true, [])
	battle.screen.show_result(result)
	_expect(_pictures() == ["fall_ossara_1"] and story.visible, "its fall is told")
	await _frames(3)
	_click()
	await _frames(3)
	_expect(not story.visible and _words(battle.screen).contains("Ramjaw has fallen."), "then the spoils")
	battle.screen.show_result(result)
	_expect(not story.visible, "it is told once")
	await _shot("after_boss")
	run.take_spoils(run.spoils[0])
	battle.screen.show_map()
	_expect(not story.visible, "nothing more on the next continent")
	# The next boss has nothing to tell.
	story.tell_fall(run, 1)
	_expect(not story.visible, "most bosses fall without a word")
	story.tell([Story.opening("ossara")])
	battle.screen.show_title()
	_expect(not story.visible, "leaving puts it away")


func _test_endings() -> void:
	var run := _campaign("velucia", 6)
	run.lost = true
	battle.screen.run = run
	battle.screen._end_told = false
	battle.screen.show_result({})
	_expect(not story.visible and _words(battle.screen).contains("The run is over"), "losing has no story")
	run.lost = false
	run.won = true
	battle.screen._end_told = false
	battle.screen.show_result({})
	_expect(_pictures() == ["end_stop"], "winning does")
	battle.screen.show_result({})
	_expect(story.pages.size() == 1, "it is told once")
	await _frames(3)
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
