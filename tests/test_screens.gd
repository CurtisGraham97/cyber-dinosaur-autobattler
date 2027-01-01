extends SceneTree
# Plays the real game scene from the title through fights of every kind, shops and the end of
# a run, with animations skipped. Give a folder to save screenshots of it (not headless):
#
#   godot --audio-driver Dummy --path . --script tests/test_screens.gd -- <folder>

var failures := 0
var battle: Battle
var folder := ""
var old_save := PackedByteArray()


func _initialize() -> void:
	Story.record_path = "user://test_story.save"
	if not OS.get_cmdline_user_args().is_empty():
		folder = OS.get_cmdline_user_args()[0]
	if FileAccess.file_exists(Campaign.SAVE):
		old_save = FileAccess.get_file_as_bytes(Campaign.SAVE)
	Campaign.erase_save()
	_run.call_deferred()


func _run() -> void:
	battle = load("res://scenes/main.tscn").instantiate()
	root.add_child(battle)
	battle.instant = true
	await _shot("title")
	battle.screen._world = "ossara"
	battle.screen.show_starters()
	await _shot("starters")
	battle.screen._choose_world("gondra")
	_expect(battle.screen._world == "gondra", "a world can be chosen")
	battle.screen._start("battery")
	battle.screen.story.dismiss()
	var run := battle.screen.run
	run.saves = false
	await _shot("map")
	# Hover over the first stop.
	var point := InputEventMouseMotion.new()
	point.position = battle.screen._map._to_screen(run.world[0][0][0]["place"])
	battle.screen._map._gui_input(point)
	_expect(battle.screen._hint.text.contains(Objective.get_type(run.world[0][0][0]["objective"])["goal"]), "hovering explains a stop")
	await _shot("map_hover")
	battle.screen._map.look_at_continent(-1, true)
	await _shot("world")
	_expect(run.world_id == "gondra", "the run is in the chosen world")
	for id in ["ossara", "velucia"]:
		var other := Campaign.begin(["herd"], 3, id)
		other.saves = false
		other.continent = 2
		battle.screen._map.open(other)
		battle.screen._map.look_at_continent(-1, true)
		await _shot("world_" + id)
		battle.screen._map.look_at_continent(2, true)
		await _shot("continent_" + id)
	battle.screen._map.open(run)
	for i in range(1, 7):
		battle.screen._map.look_at_continent(i, true)
		await _shot("continent_%d" % (i + 1))
	battle.screen._map.look_at_continent(0, true)

	# A fight of each kind at the first stop, played by the bot's logic for side 1 and by
	# ending activations or attacking for the player.
	for objective in Objective.FIGHTS + ["boss"]:
		run.row = -1
		run.state = Campaign.WAITING
		run.lives = 3
		run.spoils.clear()
		run.continent = 0
		run.world[0][0][0]["objective"] = objective
		run.world[0][0][0]["kind"] = "boss" if objective == "boss" else "fight"
		battle.screen.show_map()
		battle.screen._map.chosen.emit(0)
		# One with its animations, sped up.
		battle.instant = objective != "rescue"
		Engine.time_scale = 1.0 if battle.instant else 12.0
		_expect(battle.phase == Battle.Phase.PREP and not battle.screen.visible, "%s opens for deploying" % objective)
		_expect(battle.units.size() == battle.roster.size() + battle.wave.size(), "everyone is on the board")
		await _shot("%s_1_deploy" % objective)
		battle._on_fight_pressed()
		await _settle()
		await _shot("%s_2_battle" % objective)
		await _fight(objective)
		_expect(battle.phase == Battle.Phase.MAP and battle.screen.visible and battle.mission == null, "%s comes back to the campaign" % objective)
		_expect(run.world[0][0][0].has("visited"), "the stop is marked")
		await _shot("%s_4_result" % objective)
		if run.lost:
			break
		while run.roster.size() < 4:
			run.roster.append(Campaign.new_dino("trex"))

	await _bombs()
	await _bones()
	await _upgrades()

	# Shops.
	run.spoils.clear()
	run.lost = false
	run.lives = 3
	run.continent = 0
	run.gold = 300
	run.tech.assign(["servos"])
	# The fights may have gone badly.
	while run.roster.size() < 4:
		run.roster.append(Campaign.new_dino("trex"))
	run.roster[0]["wounded"] = true
	run.roster[0]["gear"] = {"laser": 2, "shield": 1}
	run.tech.append("black_market")
	for kind in ["ranch", "tech", "event"]:
		run.row = 0
		run.lane = 0
		run.state = Campaign.WAITING
		var stop: Dictionary = run.world[0][1][run.world[0][0][0]["next"][0]]
		stop["kind"] = kind
		stop["objective"] = ""
		stop.erase("shops")
		if kind == "event":
			stop["event"] = "bunker"
			run.tech.append("weary")
		battle.screen._on_chosen(run.world[0][0][0]["next"][0])
		await _shot(kind)
		if kind == "tech":
			_expect(_words().contains("Black market"), "the black market is shown")
			battle.screen._act({"type": "special", "index": 1})
			_expect(run.shop()["special"] == "" and not _words().contains("Black market"), "until it is bought")
			run.gold = 300
		if kind == "event":
			battle.screen._act({"type": "choose", "option": 1})
			_expect(run.shop()["chosen"] == 1 and run.gold == 270, "a scene's choice is made")
			await _shot("event_after")
			# Every scene has a picture, and it is drawn behind the text.
			for id: String in Mystery.EVENTS:
				stop["event"] = id
				stop["shops"][0]["chosen"] = -1
				battle.screen._show_event()
				_expect(battle.screen._page.find_children("*", "TextureRect", true, false).any(func(p: TextureRect) -> bool: return p.texture != null and p.texture.resource_path.ends_with("mystery_%s.webp" % id) and p.size == Vector2(1280, 720)), "%s has a picture" % id)
				await _shot("event_%s" % id)
		run.leave()
	battle.screen.show_map()
	await _shot("map_later")

	# Retreat.
	run.row = -1
	run.world[0][0][0]["kind"] = "fight"
	run.world[0][0][0]["objective"] = "defend"
	battle.screen._on_chosen(0)
	battle._on_fight_pressed()
	await _settle()
	battle._on_map_pressed()
	_expect(battle.phase == Battle.Phase.BATTLE, "retreat asks first")
	battle._on_map_pressed()
	_expect(battle.phase == Battle.Phase.MAP and run.lives == 2, "retreat costs a life")

	# An egg hatches, with room for it and without.
	run.row = -1
	run.world[0][0][0]["objective"] = "rescue"
	run.travel(0)
	battle.screen.show_result(run.finish_fight(true, []))
	_expect(_words().contains("joins you!"), "the result says which dino joins")
	await _shot("hatched")
	run.row = -1
	run.travel(0)
	while run.army().size() < Campaign.ARMY_LIMIT[1]:
		run.roster.append(Campaign.new_dino("compy"))
	battle.screen.show_result(run.finish_fight(true, []))
	_expect(_words().contains("Your army is full"), "or what is paid for it")
	await _shot("hatched_full")

	# With a Hatchery there is a choice.
	for full in [true, false]:
		while not full and run.army().size() > 5:
			run.roster.pop_back()
		run.tech.append_array(["hatchery", "salvage"] if full else [])
		run.row = -1
		run.travel(0)
		battle.screen.show_result(run.finish_fight(true, [], 2))
		_expect(_words().contains("The eggs are hatching!") and _words().contains("salvaged"), "the result says there are eggs")
		battle.screen._resume(run)
		_expect(_words().contains("The eggs hatch"), "coming back goes to the eggs")
		await _shot("eggs_full" if full else "eggs")
		var size := run.army().size()
		(battle.screen.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.is_visible_in_tree() and b.text.begins_with("Take"))[1] as Button).pressed.emit()
		_expect(run.army().size() == size + int(not full) and not battle.screen._has_eggs() and battle.screen._map_page.visible, "then back to the map")

	# What a boss offers, and every upgrade's picture and text.
	for i in ceili(Tech.TYPES.size() / 3.0):
		run.continent = 1
		run.spoils.assign(Tech.TYPES.keys().slice(i * 3, i * 3 + 3))
		battle.screen._show_spoils({})
		await _shot("spoils_%d" % i)
	run.spoils.clear()

	# Winning, losing, and online play taking over from the title.
	run.won = true
	battle.screen.show_result({})
	await _shot("won")
	run.won = false
	run.lost = true
	battle.screen.show_result({})
	await _shot("lost")
	await _test_backdrops(run)
	_test_online()

	Campaign.erase_save()
	if not old_save.is_empty():
		FileAccess.open(Campaign.SAVE, FileAccess.WRITE).store_buffer(old_save)
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


# Play until the battle ends, using the bot for the player's side too.
func _fight(objective: String) -> void:
	var shots := 0
	while battle.phase == Battle.Phase.BATTLE:
		var bot := _bot_command()
		battle.chosen = bot["unit"]
		battle._show_options()
		if shots == 6:
			await _shot("%s_3_middle" % objective)
		battle._command(bot)
		await _settle()
		shots += 1
		if shots > 400:
			_expect(false, "%s ends" % objective)
			return


func _bot_command() -> Dictionary:
	var game := battle.mission
	if game.active != -1:
		var f := game.fighters[game.active]
		if not f.acted and game.can_interact(f):
			return {"type": "interact", "unit": f.index}
		return Ai.choose_next(game)
	for f in game.living(0):
		if f.ready:
			for hex in game.reachable(f):
				if game.interaction(f, hex) != "":
					return {"type": "move", "unit": f.index, "hex": hex}
			if f == game.convoy:
				return {"type": "end", "unit": f.index}
	return Ai.choose(game)[0]


func _settle() -> void:
	await process_frame
	while battle.busy and battle.phase == Battle.Phase.BATTLE:
		await process_frame


# The host's own view of an online game, without a connection.
func _words() -> String:
	return " ".join(battle.screen.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text))


func _test_online() -> void:
	battle.screen.show_title()
	var session := NetSession.new()
	session.is_host = true
	battle.lobby.session = session
	battle.lobby.add_child(session)
	# Stay off the network.
	session.set_process(false)
	var land := Terrain.new()
	land.generate(4, 2, true)
	var setup := {"type": "setup", "names": ["A", "B"], "teams": [0, 1], "you": 0, "terrain": land.to_bytes(), "biome": "meadow", "mode": "deathmatch", "sites": [], "budget": 400, "seconds": 60}
	_expect(battle._on_setup(setup) and battle.phase == Battle.Phase.PREP and not battle.screen.visible, "online opens for choosing")
	battle._buy_dino("trex")
	battle._fit_gear("laser")
	_expect(battle.gold == 400 - Catalog.cost("trex") - Gear.spent("laser", 1) and battle.roster.size() == 1, "online armies are bought with the budget")
	_expect(battle._on_setup(setup) and battle.roster.size() == 1, "reconnecting keeps the army")
	var game := Skirmish.new(land)
	var theirs := {"id": "raptor", "hex": land.cells.keys().filter(func(hex: Vector2i) -> bool: return land.in_zone(hex, 1) and land.is_open(hex))[0], "gear": {}}
	game.add(Fighter.new(battle.roster[0], 0))
	game.add(Fighter.new(theirs, 1))
	game.start()
	_expect(battle._on_start({"armies": [battle.roster.duplicate(true), [theirs]], "state": game.to_state(), "seq": 1}) and battle.phase == Battle.Phase.BATTLE, "an online battle starts")
	battle._leave_online()
	_expect(battle.phase == Battle.Phase.MAP and battle.screen.visible and battle.units.is_empty(), "leaving goes back to the title")


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)


func _shot(shot_name: String) -> void:
	# The story has a test of its own.
	battle.screen.story.dismiss()
	for i in 3:
		await process_frame
	if folder != "":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s.png" % [folder, shot_name])


# Setting off bombs with the button, and what is left on the board after.
func _bombs() -> void:
	var run := Campaign.begin(["battery"], 11, "gondra")
	run.saves = false
	run.world[0][0][0]["objective"] = "defend"
	run.roster.assign(["ptera", "compy", "trex"].map(func(id: String) -> Dictionary: return Campaign.new_dino(id)))
	run.roster[0]["gear"] = {"bomb": 1}
	run.roster[1]["gear"] = {"bomb": 3}
	run.travel(0)
	var old := battle.screen.run
	battle.screen.run = run
	battle._start_mission(run)
	_expect(not battle.slots.visible, "nothing to use while deploying")
	battle._on_fight_pressed()
	await _settle()
	var game := battle.mission
	var foe: Fighter = game.living(1)[0]
	for i in [0, 1]:
		var f := game.fighters[i]
		if not (f.alive() and f.ready):
			_expect(false, "dino %d is there to drop its bomb" % i)
			continue
		foe.max_hp = 500.0
		foe.hp = 500.0
		foe.shield = 0.0
		foe.armour = 0.0
		f.hex = game.terrain.heights.keys().filter(func(hex: Vector2i) -> bool: return game.in_blast(f, hex).is_empty())[0]
		battle.chosen = i
		battle._show_options()
		_expect(battle.bomb_button.is_visible_in_tree() and battle.bomb_button.disabled, "a bomb needs an enemy beside it")
		f.hex = foe.hex + Vector2i(1, 0)
		battle._show_options()
		_expect(not battle.bomb_button.disabled, "a bomb can go off beside an enemy")
		battle._on_bomb_pressed()
		if i == 1:
			_expect(f.armed and f.alive(), "a kamikaze takes two presses")
			await _shot("kamikaze")
			battle._on_bomb_pressed()
		_expect(not f.armed and foe.hp <= 500.0 - Gear.bomb_damage(run.roster[i]["gear"]["bomb"], f.tags), "the bomb goes off")
		await _settle()
		if i == 1:
			_expect(not f.alive() and not battle.units[i].visible and not battle.units[i].figure.visible, "a kamikaze is gone")
		elif game.active == i:
			battle._command({"type": "end", "unit": i})
			await _settle()
	battle._clear_mission()
	battle.phase = Battle.Phase.MAP
	battle.screen.run = old
	battle.screen.show_map()


# What the upgrades do in battle, played with their animations, sped up.
func _upgrades() -> void:
	var run := Campaign.begin(["battery"], 11, "gondra")
	run.saves = false
	run.world[0][0][0]["objective"] = "defend"
	run.tech.assign(Tech.TYPES.keys())
	run.roster.assign(["trex", "trike", "ankylo", "raptor", "compy", "dilo"].map(func(id: String) -> Dictionary: return Campaign.new_dino(id)))
	run.travel(0)
	var old := battle.screen.run
	battle.screen.run = run
	battle._start_mission(run)
	battle._on_fight_pressed()
	await _settle()
	var game := battle.mission
	battle.instant = false
	Engine.time_scale = 12.0
	var foe := game.living(1)[0].index
	for events in [
		[{"type": "alert", "unit": 5}], [{"type": "shaken", "unit": 0, "caught": [foe]}], [{"type": "cowed", "unit": 0, "caught": [foe]}],
		[{"type": "trampled", "unit": 0, "hits": [[foe, 5.0, false]]}], [{"type": "burst", "unit": 4, "hits": [[3, 5.0, false], [foe, 5.0, false]]}],
	]:
		await battle._play(events)
		_expect(battle.status_label.text != "", "%s is explained" % events[0]["type"])
		await _shot("upgrade_%s" % events[0]["type"])
	_expect(not battle.units[4].figure.visible, "nothing is left after a reactor goes")
	for f in game.fighters:
		f.watching = f.side == 0
		f.plates = f.index == 1
		f.scared = f.side == 1
		f.marked = f.side == 1
	for i in [1, 0, foe]:
		battle.chosen = -1
		battle.inspected = i
		battle._update_stat_card()
		await _shot("upgrade_card_%d" % i)
	battle.instant = true
	Engine.time_scale = 1.0
	battle._clear_mission()
	battle.phase = Battle.Phase.MAP
	battle.screen.run = old
	battle.screen.show_map()


# The dead leave their bones where they fell, for the rest of the battle.
func _bones() -> void:
	var run := Campaign.begin(["battery"], 11, "gondra")
	run.saves = false
	run.world[0][0][0]["objective"] = "defend"
	run.roster.assign(Catalog.TYPES.keys().map(func(id: String) -> Dictionary: return Campaign.new_dino(id)))
	run.travel(0)
	var old := battle.screen.run
	battle.screen.run = run
	battle._start_mission(run)
	for i in run.roster.size():
		var u := battle.units[i]
		u.fighter.hp = 0.0
		battle._show_hurt(u, 10.0, true)
		await battle._bury([[i, 10.0, true]])
		_expect(not u.visible and u.figure.visible and u.figure._bones != null and not u.figure._pivot.visible, "a %s leaves only its bones" % u.fighter.type_id)
		_expect(battle._unit_at(u.position) != i, "bones can't be picked")
	await _shot("bones")
	battle._clear_mission()
	await process_frame
	_expect(battle.board.find_children("*_bones*", "", true, false).is_empty(), "bones go when the battle ends")
	battle.phase = Battle.Phase.MAP
	battle.screen.run = old
	battle.screen.show_map()


# Every biome has its pictures, and every dino fits on the page but one.
func _test_backdrops(run: Campaign) -> void:
	for biome: String in Biome.TYPES:
		for ending in ["won", "lost"]:
			_expect(ResourceLoader.exists("res://assets/story/back_%s_%s.webp" % [biome, ending]), "%s has a picture for %s" % [biome, ending])
	run.lost = false
	# The title picks any of them. Show each once.
	var seen := {}
	for i in 60:
		battle.screen.show_title()
		var path := _backdrop_path()
		_expect(path.ends_with("_won.webp"), "the title has a country behind it")
		if not seen.has(path):
			seen[path] = true
			await _shot("title_%d" % seen.size())
			var plate: Control = battle.screen._page.find_children("*", "PanelContainer", true, false)[0]
			_expect(plate.get_rect().end.y <= 690.0, "its plate fits: %s" % plate.get_rect())
		if seen.size() == Biome.TYPES.size():
			break
	_expect(seen.size() > 1, "not always the same one")
	battle.screen.run = run
	run.roster.assign([Campaign.new_dino("trex")])
	var all := Catalog.TYPES.keys()
	for i in all.size():
		run.continent = i % run.world.size()
		run.roster[0] = Campaign.new_dino(all[i])
		# Bare and in full gear, by turns: how far up each reaches hardly depends on it.
		run.roster[0]["gear"] = {} if i % 2 == 0 else {"rockets": 3, "armour": 3, "shield": 3}
		battle.screen.show_result({"victory": true, "gold": 60, "salvage": 0, "hatched": [], "wounded": [], "dead": [], "boss": false})
		var pictures := battle.screen._page.find_children("*", "TextureRect", true, false)
		_expect(pictures.any(func(p: TextureRect) -> bool: return p.texture.resource_path.ends_with("back_%s_won.webp" % run.land().get("biome", Biome.DEFAULT))), "a win shows where it was")
		await _shot("star_%s" % all[i])
		# See that nothing of the dino is above the page.
		if folder != "":
			var star: TextureRect = pictures.filter(func(p: TextureRect) -> bool: return p.texture is ViewportTexture)[0]
			var image := star.texture.get_image()
			var top: float = star.position.y + star.size.y * image.get_used_rect().position.y / image.get_height()
			print("%s reaches up to %d" % [all[i], roundi(top)])
			if all[i] == "brachio":
				_expect(star.size == Vector2(1278, 923) and top < 0.0, "the brachio's head is cut off, on purpose")
			else:
				_expect(top >= 0.0, "all of the %s is on the page" % all[i])
	run.lives = 1
	run.continent = 0
	battle.screen.show_result({"victory": false, "gold": 20, "salvage": 0, "hatched": [], "wounded": [], "dead": [], "boss": true})
	await _shot("defeat_first")
	run.continent = 1
	battle.screen.show_result({"victory": false, "gold": 20, "salvage": 0, "hatched": [], "wounded": [["Raptor", 0]], "dead": [], "boss": false})
	await _shot("defeat")
	run.spoils.assign(Tech.TYPES.keys().slice(0, 3))
	battle.screen._show_spoils({"gold": 120, "wounded": [["Raptor", 0], ["Ankylo", 0]], "dead": [["Triceratops", 0], ["Compy", 0]]})
	await _shot("spoils_result")
	run.spoils.clear()


func _backdrop_path() -> String:
	for picture: TextureRect in battle.screen._page.find_children("*", "TextureRect", true, false):
		if picture.texture.resource_path.contains("/back_"):
			return picture.texture.resource_path
	return ""
