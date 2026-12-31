extends SceneTree
# Plays a co-op campaign with two copies of the game on this PC, joined through a stand-in
# for the relay, so everything but the internet is real. Also checks dropped connections,
# bad requests from a guest, continuing a saved run, and that 1v1 battles still work.
# Give a folder to save screenshots of both players' screens (not headless, but with --audio-driver Dummy to keep it quiet):
#
#   godot --headless --path . --script tests/test_coop.gd -- --relay=ws://127.0.0.1:9471 [folder]

const PORT := 9471
const HOST := 0
const GUEST := 1
# How many stops to play; "--stops=1" is a quick check.
var stops := 7

var failures := 0
var folder := ""
var old_save := PackedByteArray()
var games: Array[Battle] = []
var views: Array[SubViewport] = []
var relay := preload("res://tests/fake_relay.gd").new()


func _initialize() -> void:
	Story.record_path = "user://test_story.save"
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--stops="):
			stops = int(argument)
		elif not argument.begins_with("--"):
			folder = argument
	if FileAccess.file_exists(Campaign.COOP_SAVE):
		old_save = FileAccess.get_file_as_bytes(Campaign.COOP_SAVE)
	Campaign.erase_save(Campaign.COOP_SAVE)
	relay.listen(PORT)
	process_frame.connect(relay.poll)
	_run.call_deferred()


func _run() -> void:
	Engine.time_scale = 6.0
	for i in 2:
		var view := SubViewport.new()
		view.size = Vector2i(1280, 720)
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(view)
		views.append(view)
		games.append(load("res://scenes/main.tscn").instantiate())
		view.add_child(games[i])
		games[i].instant = true

	await _connect_players(func() -> void: games[HOST].lobby._host_coop())
	_expect(_all(func(b: Battle) -> bool: return b.coop and b.online != null), "both players are in a co-op game")
	await _shot("coop_army")
	games[GUEST].screen._choose_world("gondra")
	games[HOST].screen._choose_world("velucia")
	await _until(func() -> bool: return games[GUEST].screen._world == "velucia", "the host picks the world")
	games[HOST].screen._start("battery")
	await _until(func() -> bool: return games[GUEST].screen._picks[HOST] == 2, "picks are shown")
	await _shot("coop_army_picked")
	games[GUEST].screen._start("herd")
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.run != null), "the run begins")
	_expect(_all(func(b: Battle) -> bool: return b.run.world_id == "velucia" and b.run.army().size() == [4, 3][b.me]), "each has their own army")

	# Enough to get past the first boss.
	_host_game().run.lives = 9
	# Every upgrade, so that all they do has to be sent.
	_host_game().run.tech.assign(Tech.TYPES.keys().filter(func(id: String) -> bool: return id != "blood_money"))
	_move_to_scene(_host_game())
	await _eggs()
	await _names()
	for stop in stops:
		if _host_game().run.lost:
			break
		await _travel(stop)
		match _host_game().stage:
			"shop":
				await _shop()
			"event":
				await _scene()
			"deploy":
				await _fight(stop)
		_expect(_host_game().stage == "map", "back at the map")
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.screen.visible), "both see the campaign")

	# Come back to it another day.
	if not _host_game().run.lost:
		var before := _host_game().run.to_data().duplicate(true)
		await _leave(GUEST)
		await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.online == null), "leaving ends the game for both")
		_expect(not games[HOST].coop and games[HOST].screen.visible and games[HOST].lobby.visible, "and goes back to the menu")
		await _shot("coop_lobby")
		await _connect_players(func() -> void: games[HOST].lobby._host_coop(Campaign.load_save(Campaign.COOP_SAVE)))
		_expect(_host_game().run.to_data() == before and games[GUEST].run.roster == _host_game().run.roster, "a saved co-op run carries on")
	await _leave(HOST)
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.online == null), "the host can end it")

	await _skirmish()
	print("biggest message: %d bytes" % relay.biggest)
	_expect(relay.biggest < Wire.MAX_FROM_HOST * 0.7, "messages stay well inside the limit")
	_finish()


# Put back the real save, and report.
func _finish() -> void:
	Campaign.erase_save(Campaign.COOP_SAVE)
	if not old_save.is_empty():
		FileAccess.open(Campaign.COOP_SAVE, FileAccess.WRITE).store_buffer(old_save)
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


func _connect_players(start_hosting: Callable) -> void:
	for i in 2:
		games[i].lobby.open()
		games[i].lobby._name.text = ["Ann", "Ben"][i]
	await _until(func() -> bool: return relay.sockets.is_empty(), "earlier connections close")
	start_hosting.call()
	await _until(func() -> bool: return relay.is_open(HOST), "the host reaches the relay")
	games[GUEST].lobby._code_entry.text = games[HOST].lobby.session.code
	games[GUEST].lobby._join()
	await _until(func() -> bool: return games[HOST].lobby._answer_row.visible, "the guest asks to join")
	games[HOST].lobby._answer(true)
	if not games[HOST].lobby.session._coop:
		await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.lobby._people.get_child_count() == 2), "both are in the lobby")
		games[HOST].lobby._start_button.pressed.emit()
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.online != null and not b.lobby.visible), "the game opens")


# Leave from the menu. Unlike the real relay, a Godot socket forgets what it hasn't read once
# it closes, so give the goodbye a moment to be passed on.
func _leave(player: int) -> void:
	await _say_goodbye(player)
	games[player].screen.left.emit()


func _say_goodbye(player: int) -> void:
	games[player].lobby.session._say_goodbye()
	await _wait(0.5)


func _host_game() -> CoopGame:
	return games[HOST].lobby.session._game


# Agree on the next stop, preferring a shop.
func _travel(number: int) -> void:
	var game := _host_game()
	if not game.run.spoils.is_empty():
		for b in games:
			b.screen._vote(1)
		await _until(func() -> bool: return game.run.spoils.is_empty(), "players agree on a boss's upgrade")
	# The Hatchery's choice after a rescue.
	for i in game.run.eggs.size():
		if not game.run.eggs[i].is_empty():
			await _until(func() -> bool: return games[i].run.eggs == game.run.eggs, "the eggs are shown")
			games[i].screen.told.emit({"type": "act", "action": {"type": "hatch", "index": 0}})
			await _until(func() -> bool: return game.run.eggs[i].is_empty(), "a dino is chosen")
	var row: Array = game.run.rows_here()[game.run.row + 1]
	var lanes := game.run.choices()
	var shops := lanes.filter(func(n: int) -> bool: return row[n]["kind"] in ["ranch", "tech"])
	var lane: int = lanes[0] if shops.is_empty() else shops[0]
	if number == 0:
		# Disagreeing goes nowhere, and neither does nonsense.
		games[HOST].screen._on_chosen(lanes[0])
		games[GUEST].screen._on_chosen(lanes[1])
		_guest_sends({"type": "vote", "choice": 99})
		_guest_sends({"type": "vote", "choice": -1})
		await _until(func() -> bool: return games[HOST].screen._picks[GUEST] == lanes[1], "votes are shown")
		_expect(game.stage == "map", "both have to agree")
		await _shot("coop_map")
		_expect(_all(func(b: Battle) -> bool: return b.screen._map_top.get_child(0).global_position.y >= 0.0), "the header is on screen")
		await _drop_guest()
	for b in games:
		b.screen._on_chosen(lane)
	await _until(func() -> bool: return game.stage != "map", "players travel together")


func _shop() -> void:
	var game := _host_game()
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.run.state == Campaign.AT), "both see the shop")
	_guest_sends({"type": "act", "action": {"type": "rename", "index": 1, "name": "Shopper"}})
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.run.roster[b.run.army(GUEST)[1]].get("name") == "Shopper"), "dinos can be named in a shop")
	var purses := game.run.purses.duplicate()
	if game.run.stop()["kind"] == "ranch":
		_guest_sends({"type": "act", "action": {"type": "buy", "index": 0, "player": HOST}})
	else:
		games[GUEST].screen._act({"type": "fit", "index": 0, "item": games[GUEST].run.shop()["stock"][0]})
	_guest_sends({"type": "act", "action": {"type": "sell", "index": "all"}})
	await _wait(0.5)
	_expect(game.run.purses[HOST] == purses[HOST], "the guest can't spend the host's gold")
	await _shot("coop_%s" % game.run.stop()["kind"])
	games[HOST].screen.told.emit({"type": "done"})
	await _until(func() -> bool: return games[GUEST].screen._ready_to_go[HOST], "one player waits for the other")
	_expect(game.stage == "shop", "both have to be done")
	games[GUEST].screen.told.emit({"type": "done"})
	await _until(func() -> bool: return game.stage == "map", "then they leave")


# Each names their own dinos at the map, and both see it.
func _names() -> void:
	var game := _host_game()
	games[HOST].screen.told.emit({"type": "act", "action": {"type": "rename", "index": 0, "name": "Host's own"}})
	_guest_sends({"type": "act", "action": {"type": "rename", "index": 0, "name": "<Biter>"}})
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.run.roster[b.run.army(HOST)[0]].get("name") == "Hosts own" and b.run.roster[b.run.army(GUEST)[0]].get("name") == "Biter"), "both see the names")
	var roster := game.run.roster.duplicate(true)
	# The guest has fewer dinos, so this could only be one of the host's.
	_expect(game.run.army(GUEST).size() < game.run.army(HOST).size(), "the host has more dinos")
	for wrong in [{"index": game.run.army(GUEST).size(), "name": "Stolen"}, {"index": -1, "name": "Stolen"}, {"index": 0}, {"index": 0, "name": 4}, {"index": 0, "name": "Stolen", "type": 3}]:
		_guest_sends({"type": "act", "action": {"type": "rename"}.merged(wrong, true)})
	await _wait(0.5)
	_expect(game.run.roster == roster and games[GUEST].run.roster == roster, "a partner's dino can't be named")


# Both choose a dino that hatched before the run goes on.
func _eggs() -> void:
	var game := _host_game()
	var before := game.run.to_data().duplicate(true)
	game.run.eggs = [["raptor", "dilo"], ["compy", "trike"]]
	game._send_run()
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.screen._has_eggs()), "both see their eggs")
	await _shot("coop_eggs")
	_guest_sends({"type": "act", "action": {"type": "hatch", "index": 5}})
	_guest_sends({"type": "act", "action": {"type": "hatch"}})
	_guest_sends({"type": "act", "action": {}})
	_guest_sends({"type": "act", "action": {"type": "hatch", "index": 1}})
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.run.eggs.size() == 2 and b.run.eggs[GUEST].is_empty()), "the guest chooses")
	_expect(games[GUEST].run.roster[-1]["id"] == "trike" and games[GUEST].run.roster[-1]["owner"] == GUEST, "and it joins")
	_expect(game.run.choices().is_empty() and games[HOST].screen._has_eggs() and not games[GUEST].screen._has_eggs(), "the host still has to choose")
	games[HOST].screen.told.emit({"type": "act", "action": {"type": "hatch", "index": 0}})
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.run.eggs.all(func(ids: Array) -> bool: return ids.is_empty())), "then both go on")
	_expect(game.run.roster[-1]["id"] == "raptor" and game.run.roster[-1]["owner"] == HOST and not game.run.choices().is_empty(), "with what they chose")
	# As it was.
	game.run = Campaign.from_data(before)
	game._send_run()
	await _wait(0.3)


# Swap the world for one where the second stop turns out to be the wreck.
func _move_to_scene(game: CoopGame) -> void:
	for p_seed in 5000:
		var data := game.run.to_data()
		data["seed"] = p_seed
		var other := Campaign.from_data(data)
		var second: Dictionary = other.world[0][1][other.world[0][0][0]["next"][0]]
		if second.get("holds", {}).get("event", "") == "wreck":
			game.run = other
			game._send_run()
			return
	_expect(false, "a world has the wreck second")


# A scene at a mystery stop: each player chooses for themselves.
func _scene() -> void:
	var game := _host_game()
	await _wait(0.5)
	_expect(game.stage == "event" and not game.run.can_leave(HOST), "a scene opens")
	games[HOST].screen.told.emit({"type": "done"})
	games[GUEST].screen.told.emit({"type": "done"})
	await _wait(0.3)
	_expect(game.stage == "event", "nobody leaves without choosing")
	var purses := game.run.purses.duplicate()
	# The wreck pays 40 gold for its second choice. Elsewhere, anything open will do.
	var wreck: bool = game.run.stop()["event"] == "wreck"
	var pick := func(b: Battle) -> int: return range(b.run.scene()["options"].size()).filter(b.run.can_choose)[-1]
	var choice: int = pick.call(games[GUEST])
	games[GUEST].screen._act({"type": "choose", "option": choice})
	await _until(func() -> bool: return games[HOST].run.stop()["shops"][GUEST]["chosen"] == choice, "the other player's choice is shown")
	_expect((not wreck or game.run.purses[GUEST] == purses[GUEST] + 40) and game.run.purses[HOST] == purses[HOST] and not game.run.can_leave(HOST), "a choice is for one player")
	await _shot("coop_event")
	games[HOST].screen._act({"type": "choose", "option": pick.call(games[HOST])})
	await _until(func() -> bool: return game.run.can_leave(HOST), "both choose")
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.run.shop()["chosen"] != -1), "both see what came of it")
	for b in games:
		b.screen.told.emit({"type": "done"})
	await _until(func() -> bool: return game.stage == "map", "then they leave")


func _fight(number: int) -> void:
	var game := _host_game()
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.phase == Battle.Phase.PREP), "both can deploy")
	_expect(_all(func(b: Battle) -> bool: return b.units.size() == game.run.roster.size() + game._placed.size()), "both see everyone")
	# On the host's half, and then with a dino too few.
	_guest_sends({"type": "deploy", "hexes": game.run.army(HOST).map(func(i: int) -> Vector2i: return game.run.roster[i]["hex"])})
	_guest_sends({"type": "deploy", "hexes": []})
	await _shot("coop_deploy_%d" % number)
	games[HOST]._on_fight_pressed()
	if number < 2:
		await _drop_guest()
	await _until(func() -> bool: return games[GUEST].phase == Battle.Phase.PREP, "the guest is still deploying")
	_expect(game.stage == "deploy", "the battle waits for both")
	games[GUEST]._on_fight_pressed()
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.phase == Battle.Phase.BATTLE), "the battle starts for both")

	var commands := 0
	var last_up := -1
	while game.stage == "battle" and commands < 400:
		await _until(func() -> bool: return game.stage != "battle" or (game.game.side == 0 and _all(_caught_up)), "the computer takes its turn")
		if game.stage != "battle":
			break
		var truth := game.game.to_state()
		_expect(_all(func(b: Battle) -> bool: return b.mission.to_state() == truth), "both screens show the real battle")
		if commands == 1:
			# Make sure of beating bosses, to see what follows.
			for f in game.game.fighters:
				if f.boss:
					f.hp = 1.0
					f.shield = 0.0
					f.armour = 0.0
		var command := _bot_command(game.game)
		var owner := game.game.fighters[command["unit"]].owner
		if game.game.active == -1:
			# Whoever acted last only goes again if the other has nobody left.
			var up := game.game.player
			var other_ready := game.game.living(0).any(func(f: Fighter) -> bool: return f.ready and f.owner == 1 - up)
			_expect(up != last_up or not other_ready, "partners take turns")
			_expect(not games[up].busy and games[1 - up].busy, "only one of them can act")
			last_up = up
		if commands == 2:
			# The guest tries to use the host's dinos.
			for f in game.game.fighters:
				if f.owner == HOST or f.side == 1 or f == game.game.fighters[game.run.army(GUEST)[0]] and game.game.player == HOST:
					_guest_sends({"type": "command", "seq": game._seq, "command": {"type": "end", "unit": f.index}})
			await _wait(0.5)
			_expect(game.game.to_state() == truth, "players only command their own dinos")
			await _shot("coop_battle_%d" % number)
		if commands == 5 and number < 2:
			await _drop_guest()
			await _until(func() -> bool: return _caught_up(games[GUEST]), "the guest catches up")
			_expect(games[GUEST].mission.to_state() == game.game.to_state(), "the battle is as it was")
		var player: Battle = games[owner if owner >= 0 else game.game.player]
		player.chosen = command["unit"]
		var seq := game._seq
		player._command(command)
		await _until(func() -> bool: return game._seq != seq or game.stage != "battle" or not player.busy, "commands are carried out")
		commands += 1
	_expect(commands < 400, "battles end")
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.phase == Battle.Phase.MAP and b.screen.visible), "both see the result")
	await _shot("coop_result_%d" % number)
	print("stop %d: %s, %d lives, %d and %d gold" % [number, "won" if games[GUEST].screen._result.get("victory", false) else "lost", game.run.lives, game.run.purses[0], game.run.purses[1]])


func _caught_up(b: Battle) -> bool:
	return b.phase == Battle.Phase.BATTLE and b._seq == _host_game()._seq and b._inbox.is_empty() and not b._reading


func _bot_command(game: Mission) -> Dictionary:
	if game.active != -1:
		var f := game.fighters[game.active]
		if not f.acted and game.can_interact(f):
			return {"type": "interact", "unit": f.index}
		return Ai.choose_next(game)
	for f in game.living(0):
		if game.can_start(f):
			for hex in game.reachable(f):
				if game.interaction(f, hex) != "":
					return {"type": "move", "unit": f.index, "hex": hex}
			if f == game.convoy:
				return {"type": "end", "unit": f.index}
	return Ai.choose(game)[0]


# Cut the guest's connection, and wait for them to come back by themselves.
func _drop_guest() -> void:
	relay.cut(GUEST)
	await _until(func() -> bool: return _host_game().paused, "a lost connection is noticed")
	await _until(func() -> bool: return not _host_game().paused, "the guest comes back")
	await _wait(0.5)


# A 1v1 over the same connection.
func _skirmish() -> void:
	games[HOST].lobby._gold = 850
	await _connect_players(func() -> void: games[HOST].lobby._host())
	_expect(_all(func(b: Battle) -> bool: return b.gold == 850), "both players get the gold the host set")
	_expect(_all(func(b: Battle) -> bool: return not b.coop and b.phase == Battle.Phase.PREP and b.my_side == b.me), "a 1v1 opens")
	for b in games:
		b._buy_dino("trex")
		b._fit_gear("laser")
		_expect(b.roster.size() == 1 and b.gold < 850, "1v1 armies are bought")
		b._on_fight_pressed()
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.phase == Battle.Phase.BATTLE), "the 1v1 starts")
	await _until(func() -> bool: return games.any(func(b: Battle) -> bool: return not b.busy), "someone has the first turn")
	for b in games:
		if not b.busy:
			b._command({"type": "end", "unit": b.game.living(b.my_side)[0].index})
			break
	await _wait(0.5)
	games[GUEST]._tell({"type": "resign"})
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.phase == Battle.Phase.OVER), "and ends")
	_expect(games[HOST].status_label.text.ends_with("You win!"), "the other player wins")
	# Leave by the Escape menu. The result is showing, so there is nothing to lose.
	games[HOST].menu.toggle()
	_expect(not paused and not games[HOST].menu._save_button.visible, "an online game goes on under the menu")
	await _say_goodbye(HOST)
	games[HOST].menu._menu_button.pressed.emit()
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.online == null), "the 1v1 closes")
	_expect(games[HOST].screen.at_title and not games[HOST].lobby.visible and not games[HOST].menu.is_open(), "whoever left is at the title")
	_expect(games[GUEST].lobby.visible, "and the other is told why")

	# In the middle of a battle it asks twice.
	await _connect_players(func() -> void: games[HOST].lobby._host())
	games[GUEST].menu.toggle()
	games[GUEST].menu._menu_button.pressed.emit()
	await _wait(0.3)
	_expect(games[GUEST].online != null, "leaving asks first")
	await _say_goodbye(GUEST)
	games[GUEST].menu._menu_button.pressed.emit()
	await _until(func() -> bool: return _all(func(b: Battle) -> bool: return b.online == null), "leaving from the menu ends it")
	_expect(games[GUEST].screen.at_title and not games[GUEST].lobby.visible, "the guest is at the title")


# Straight to the host, as a modified game could.
func _guest_sends(message: Dictionary) -> void:
	games[GUEST].lobby.session.send(message)


func _all(check: Callable) -> bool:
	return games.all(check)


func _wait(seconds: float) -> void:
	await create_timer(seconds).timeout


func _until(done: Callable, what: String) -> void:
	var give_up := Time.get_ticks_msec() + 8000
	while not done.call():
		await process_frame
		if Time.get_ticks_msec() > give_up:
			_expect(false, "timed out: " + what)
			print("host: %s | guest: %s" % [games[HOST].status_label.text, games[GUEST].status_label.text])
			_finish()
			await create_timer(99).timeout


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)


func _shot(shot_name: String) -> void:
	if folder == "":
		return
	await _wait(0.6)
	await RenderingServer.frame_post_draw
	for i in 2:
		views[i].get_texture().get_image().save_png("%s/%s_%s.png" % [folder, shot_name, ["host", "guest"][i]])
