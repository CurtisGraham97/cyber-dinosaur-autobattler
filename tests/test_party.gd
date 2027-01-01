extends SceneTree
# Battles for two to six players: whose go it is, with and without teams, and players leaving.
# Then four copies of the game on this PC, joined through a stand-in for the relay: the lobby,
# teams, dropped connections and everything a guest shouldn't be able to do.
# Give a folder to save screenshots of the players' screens (not headless, but with --audio-driver Dummy to keep it quiet):
#
#   godot --headless --path . --script tests/test_party.gd -- --relay=ws://127.0.0.1:9472 [folder]

const PORT := 9472
const NAMES := ["Ann", "Ben", "Cat", "Dan"]

var failures := 0
var folder := ""
var games: Array[Battle] = []
var views: Array[SubViewport] = []
var relay := preload("res://tests/fake_relay.gd").new()


func _initialize() -> void:
	for argument in OS.get_cmdline_user_args():
		if not argument.begins_with("--"):
			folder = argument
	_test_turns()
	_test_free_for_all()
	_test_shared_dino()
	_test_leaving()
	_test_seats()
	for teams in [[0, 1], [0, 1, 2], [0, 1, 0, 1], [2, 0, 2], [0, 1, 2, 3, 4], [0, 1, 2, 0, 1, 2], [0, 1, 2, 3, 4, 5]]:
		_test_whole_battle(teams)
	relay.listen(PORT)
	process_frame.connect(relay.poll)
	_run.call_deferred()


# --- The rules

# A flat map with [owner, side] for each dino, far apart.
func _stage(dinos: Array, sides: int) -> Match:
	var land := Terrain.new()
	for hex in Terrain.hexes():
		land.cells[hex] = Terrain.GRASS
		land.heights[hex] = 1
	var game := Match.new(land, 1, sides)
	for i in dinos.size():
		var f := Fighter.new({"id": "raptor", "hex": Vector2i(2 + i * 2 % 24, 2 + i / 2 * 2), "gear": {}}, dinos[i][1])
		f.owner = dinos[i][0]
		game.add(f)
	game.start()
	return game


# Who gets to act, if everyone does nothing with their dinos.
func _order(game: Match, count: int) -> Array:
	var order := []
	var rail := game.order()
	for i in count:
		order.append(game.player)
		for f in game.fighters:
			_expect((game.check({"type": "end", "unit": f.index}, game.side) == "") == game.can_start(f), "only the player whose go it is can act")
		game.apply({"type": "end", "unit": game.fighters.filter(game.can_start)[0].index}, game.side)
	# Everyone's first go came in the order that the rail said.
	var firsts := []
	for player in order:
		if not player in firsts:
			firsts.append(player)
	_expect(rail.map(func(who: Array) -> int: return who[1]).slice(0, firsts.size()) == firsts, "who is next is known: %s, %s" % [rail, firsts])
	return order


func _test_turns() -> void:
	var game := _stage([[0, 0], [0, 0], [1, 0], [1, 0], [2, 1], [2, 1], [3, 1], [3, 1]], 2)
	var order := _order(game, 8)
	_expect(order == [0, 2, 1, 3, 0, 2, 1, 3], "sides take turns, and so do team mates: %s" % [order])
	order = _order(game, 8)
	_expect(order == [2, 0, 3, 1, 2, 0, 3, 1], "the other side starts the next turn, and nobody goes twice running: %s" % [order])
	# Uneven armies: the smaller one waits until the bigger is done.
	game = _stage([[0, 0], [0, 0], [0, 0], [1, 0], [2, 1]], 2)
	order = _order(game, 5)
	_expect(order == [0, 2, 1, 0, 0] and game.turn == 2 and game.side == 1, "the bigger army finishes before anyone starts again: %s" % [order])
	# Part-way through a go, and with someone who has nothing left this turn.
	game = _stage([[0, 0], [1, 0], [2, 1], [2, 1], [3, 1]], 2)
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "move", "unit": 2, "hex": game.reachable(game.fighters[2]).keys()[0]}, 1)
	var state := game.to_state()
	_expect(game.order() == [[1, 2], [0, 1], [1, 3], [0, 0]], "the order part-way through a turn: %s" % [game.order()])
	_expect(game.to_state() == state, "looking ahead changes nothing")
	# With one dino each and two on one team, who goes first of the two changes each turn.
	game = _stage([[0, 0], [1, 0], [2, 1]], 2)
	order = _order(game, 7)
	_expect(order == [0, 2, 1, 2, 0, 1, 0], "team mates go on taking turns in the next turn: %s" % [order])


func _test_free_for_all() -> void:
	var game := _stage([[0, 0], [0, 0], [1, 1], [1, 1], [2, 2], [2, 2]], 3)
	_expect(_order(game, 12) == [0, 1, 2, 0, 1, 2, 1, 2, 0, 1, 2, 0], "everyone in order, starting one along each turn")
	# Everyone is everyone else's enemy.
	game.fighters[2].hex = Vector2i(10, 10)
	game.fighters[4].hex = Vector2i(11, 10)
	_expect(game.can_hit(game.fighters[2], game.fighters[4], Vector2i(10, 10), false), "sides 1 and 2 can fight each other")
	_expect(game.foes(1).size() == 4 and game.winner == Match.PLAYING, "and all the others")
	for i in [0, 1]:
		game.fighters[i].hp = 0.0
	_expect(_order(game, 4).count(0) == 0, "a side with nobody left misses out")
	_expect(game.winner == Match.PLAYING, "two left still fight")
	# Taken off, the last but one leaves a winner.
	game.withdraw(1, -1)
	_expect(game.winner == 2, "the last side standing wins")


func _test_shared_dino() -> void:
	var game := _stage([[0, 0], [1, 0], [Fighter.ANYONE, 0], [2, 1]], 2)
	_expect(game.check({"type": "end", "unit": 2}, 0) == "" and game.check({"type": "end", "unit": 1}, 0) != "", "anyone can take a dino that is nobody's, on their go")
	game.apply({"type": "end", "unit": 2}, 0)
	game.apply({"type": "end", "unit": 3}, 1)
	_expect(game.player == 1, "and that is their go gone")


func _test_leaving() -> void:
	# To a team mate, in the middle of a go.
	var game := _stage([[0, 0], [1, 0], [2, 1], [3, 1]], 2)
	game.apply({"type": "move", "unit": 0, "hex": game.reachable(game.fighters[0]).keys()[0]}, 0)
	game.withdraw(0, 1)
	_expect(game.active == 0 and game.player == 1 and game.fighters[0].owner == 1, "a team mate takes over, half-done go included")
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(game.side == 1 and game.winner == Match.PLAYING, "and the battle goes on")
	# With nobody to take over, on their own go and in the middle of it.
	for moved in [false, true]:
		game = _stage([[0, 0], [1, 1], [2, 2]], 3)
		if moved:
			game.apply({"type": "move", "unit": 0, "hex": game.reachable(game.fighters[0]).keys()[0]}, 0)
		var events := game.withdraw(0, -1)
		_expect(events[0]["units"] == [0] and not game.fighters[0].alive() and game.active == -1 and game.player == 1, "the next player carries on")
	_expect(game.withdraw(2, -1)[-1]["type"] == "over" and game.winner == 1, "until one is left")


func _test_seats() -> void:
	_expect(HostGame.seats([0, 1]) == [0, 1] and HostGame.seats([1, 0]) == [1, 0], "blue starts on the left")
	_expect(HostGame.seats([0, 1, 0, 1]) == [0, 2, 1, 3], "team mates start next to each other")
	_expect(HostGame.seats([2, 0, 1, 2]) == [2, 0, 1, 3], "whatever the order")


# A battle between simple bots, run by the host's game and followed by a copy.
func _test_whole_battle(teams: Array) -> void:
	var count := teams.size()
	var host := HostGame.new(NAMES.slice(0, count) + ["Eve", "Fay"].slice(0, maxi(count - 4, 0)), teams, 0, 900)
	var last := {}
	var all := []
	host.outgoing.connect(func(player: int, message: Dictionary) -> void:
		var bytes := Wire.encode(message)
		if Wire.decode(bytes, false).is_empty() or bytes.size() > Wire.MAX_FROM_HOST:
			_expect(false, "a %s message can be sent: %d bytes" % [message["type"], bytes.size()])
		last[player] = message
		all.append([player, message["type"], bytes.size()]))
	host.begin()
	_expect(all.size() == count and host._terrain.players == count, "everyone is set up on a map for %d" % count)
	var seats := HostGame.seats(teams)
	var armies := []
	for player in count:
		armies.append(_army(host._terrain, seats[player], ["raptor", "trex", "dilo", "trike", "stego"], Match.army_limit(count) / 2))
	# Somewhere it can't go.
	host.receive(0, {"type": "army", "entries": armies[1]})
	_expect(host.stage == HostGame.Stage.SETUP and last[0].get("code") == "bad_army", "nobody starts in another's place")
	for player in count:
		host.receive(player, {"type": "army", "entries": armies[player]})
	_expect(host.stage == HostGame.Stage.PLAY and last.values().all(func(m: Dictionary) -> bool: return m["type"] == "start"), "the battle starts once all are ready: %s" % [teams])
	if host.stage != HostGame.Stage.PLAY:
		return
	# Follow it from the last player's side.
	var copy := Skirmish.new(host._terrain, host.mode, teams, host.sites)
	for player in count:
		for entry in armies[player]:
			copy.add(Fighter.new(entry, teams[player]))
	var commands := 0
	var before := -1
	while host.stage == HostGame.Stage.PLAY and commands < 3000:
		var game := host.game
		if game.active == -1:
			var mates := game.living(game.side).filter(func(f: Fighter) -> bool: return f.ready and f.owner != game.player)
			_expect(game.player != before or game.living(game.side).filter(func(f: Fighter) -> bool: return f.ready).size() > 0 and mates.is_empty(), "nobody goes twice while a team mate waits")
			before = game.player if not mates.is_empty() else -1
		if commands == 7:
			# Out of turn.
			var seq := host._seq
			for player in count:
				if player != game.player:
					host.receive(player, {"type": "command", "seq": seq, "command": _bot(game)})
			_expect(host._seq == seq, "nobody can act for another player")
		host.receive(game.player, {"type": "command", "seq": host._seq, "command": _bot(game)})
		commands += 1
		if last[count - 1]["type"] == "update":
			_expect(copy.load_state(last[count - 1]["state"]) and copy.to_state() == game.to_state(), "it can be followed")
			_expect(Wire.valid_events(last[count - 1]["events"], host._terrain, game.fighters.size()), "events are valid")
	_expect(host.stage == HostGame.Stage.OVER and (host.game.winner in teams or host.game.winner == Match.DRAW), "it ends: %s" % [teams])
	print("%s: %s after %d turns, biggest message %d" % [teams, "draw" if host.game.winner == Match.DRAW else "side %d wins" % host.game.winner,
			host.game.turn, all.map(func(m: Array) -> int: return m[2]).max()])
	for player in count:
		host.receive(player, {"type": "rematch"})
	_expect(host.stage == HostGame.Stage.SETUP, "everyone agrees to play again")


func _army(land: Terrain, seat: int, ids: Array, count: int) -> Array:
	var spots := land.cells.keys().filter(func(hex: Vector2i) -> bool: return land.in_zone(hex, seat) and land.is_open(hex))
	return range(count).map(func(i: int) -> Dictionary: return {"id": ids[i % ids.size()], "hex": spots[i * 3], "gear": {}})


# Attack if it can, or else close in.
func _bot(game: Match) -> Dictionary:
	var f: Fighter = game.fighters[game.active] if game.active != -1 else game.fighters.filter(game.can_start).pick_random()
	for ranged in [true, false]:
		if not game.is_spent(f, "attack", ranged) and (not ranged or f.shot_range > 0):
			var targets := game.targets(f, f.hex, ranged)
			if not targets.is_empty():
				return {"type": "attack", "unit": f.index, "target": targets.pick_random().index, "ranged": ranged}
	var to := game.approach(f)
	return {"type": "end", "unit": f.index} if to == f.hex or f.acted else {"type": "move", "unit": f.index, "hex": to}


# --- Over the network

func _run() -> void:
	Engine.time_scale = 4.0
	for i in 4:
		var view := SubViewport.new()
		view.size = Vector2i(1280, 720)
		view.own_world_3d = true
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if folder != "" else SubViewport.UPDATE_DISABLED
		root.add_child(view)
		views.append(view)
		games.append(load("res://scenes/main.tscn").instantiate())
		view.add_child(games[i])
		games[i].instant = true
	await _gather()
	await _teams()
	await _setup_lost()
	await _free_for_all()
	await _full_house()
	print("biggest message: %d bytes" % relay.biggest)
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


# Everyone joins, one at a time.
func _gather() -> void:
	for i in 4:
		games[i].lobby.open()
		games[i].lobby._name.text = NAMES[i]
	games[0].lobby._gold = 700
	games[0].lobby._host()
	await _until(func() -> bool: return relay.is_open(0) and _rows(0) == 1, "the host is in the lobby")
	_expect(games[0].lobby._start_button.disabled, "nobody can fight alone")
	for i in range(1, 4):
		games[i].lobby._code_entry.text = games[0].lobby.session.code
		games[i].lobby._join()
	await _until(func() -> bool: return games[0].lobby._answer_row.visible and _host()._asking.size() == 3, "three ask to join")
	await _shot("asking")
	# One is turned away, and asks again.
	var first: String = _host()._asking[0]["name"]
	var out := NAMES.find(first)
	games[0].lobby._answer(false)
	await _until(func() -> bool: return not is_instance_valid(games[out].lobby.session), "one is turned away")
	for i in 2:
		games[0].lobby._answer(true)
	await _until(func() -> bool: return _rows(0) == 3, "two are let in")
	games[out].lobby._join()
	await _until(func() -> bool: return games[0].lobby._answer_row.visible, "and the other asks again")
	games[0].lobby._answer(true)
	await _until(func() -> bool: return range(4).all(func(i: int) -> bool: return _rows(i) == 4), "everyone sees everyone")
	_expect(games.all(func(b: Battle) -> bool: return b.online == null and b.lobby.visible), "nothing starts until the host says so")
	_expect(games.slice(1).all(func(b: Battle) -> bool: return not b.lobby._start_button.visible), "which only the host can")
	await _shot("lobby_ffa")
	# A guest who loses connection comes straight back.
	relay.cut(1)
	await _until(func() -> bool: return _host()._members.size() == 3, "somebody drops out")
	await _until(func() -> bool: return range(4).all(func(i: int) -> bool: return _rows(i) == 4) and _host()._members.size() == 4, "and is let back in without asking")


func _teams() -> void:
	# The order they got in isn't known, so go by where they are in the lobby.
	var order := _players()
	_host().set_ffa(false)
	_host().set_mode("egg")
	for i in 4:
		_host().pick_team(i, 0)
	await _until(func() -> bool: return games[0].lobby._start_button.disabled, "one team can't fight itself")
	_host().start_battle()
	_expect(_host()._game == null, "not even if asked to")
	# Guests pick for themselves, and nobody else.
	var third := order[3].lobby.session
	third.pick_team(3, 1)
	order[2].lobby.session.pick_team(2, 1)
	order[1].lobby.session.send({"type": "team", "team": 77})
	await _until(func() -> bool: return _host()._members.map(func(m: Dictionary) -> int: return m["team"]) == [0, 0, 1, 1], "two teams of two")
	await _shot("lobby_teams")
	await _until(func() -> bool: return games.all(func(b: Battle) -> bool: return b.lobby._game_buttons[2].button_pressed and b.lobby._terms.text.contains("nest")), "everyone sees the game mode")
	_expect(games.slice(1).all(func(b: Battle) -> bool: return b.lobby._game_buttons[0].disabled) and not games[0].lobby._game_buttons[0].disabled, "which only the host can change")
	games[0].lobby._start_button.pressed.emit()
	await _until(func() -> bool: return games.all(func(b: Battle) -> bool: return b.phase == Battle.Phase.PREP and b.online != null), "everyone is choosing an army")
	var game: HostGame = _host()._game
	_expect(order.map(func(b: Battle) -> int: return b.my_side) == [0, 0, 1, 1] and order.map(func(b: Battle) -> int: return b.me) == [0, 1, 2, 3], "on the right sides")
	_expect(games.all(func(b: Battle) -> bool: return b.terrain.players == 4 and b.gold == 700), "on a map for four, with the gold that was set")
	_expect(games.all(func(b: Battle) -> bool: return b.skirmish.mode == "egg" and b.skirmish.sites == game.sites and b.mission_view._eggs.size() == 4 and b.terrain.biome == game._terrain.biome), "with the same eggs and biome")
	await _shot("prep_egg")
	await _choose_armies(order)
	await _until(func() -> bool: return games.all(func(b: Battle) -> bool: return b.phase == Battle.Phase.BATTLE), "the battle starts")
	await _shot("battle_teams")
	var acted := []
	for i in 9:
		await _until(func() -> bool: return games.all(_caught_up), "everyone keeps up")
		var up := order.filter(func(b: Battle) -> bool: return not b.busy)
		_expect(up.size() == 1 and up[0].me == game.game.player, "one player can act")
		_expect(games.all(func(b: Battle) -> bool: return b.game.to_state() == game.game.to_state()), "everyone sees the same battle")
		acted.append(up[0].me)
		_expect(games.all(func(b: Battle) -> bool: return b.rail.plates.size() == 4 and b.rail.plates[0]["key"] == [up[0].my_side, up[0].me]), "the rail has whoever is up first")
		_expect(games.all(func(b: Battle) -> bool: return b.rail.plates[0]["name"].ends_with("(you)") == (b == up[0])), "and tells them that it is them")
		_expect(games.all(func(b: Battle) -> bool: return b.board._lights.get_child_count() > 0), "their dinos are lit up")
		if i == 1:
			for b in games.slice(0, 2):
				b.turn_plate.drop("Your turn", "2 left to act", Unit.side_color(b.my_side))

			await _shot("your_turn")
		if i == 2:
			_expect(order[(up[0].me + 1) % 4].status_label.text.begins_with(NAMES[games.find(up[0])] + "'s turn"), "the others are told whose turn it is")
			await _shot("battle_waiting")
			# Others' commands and nonsense.
			for b in order.slice(1):
				if b != up[0]:
					b.lobby.session.send({"type": "command", "seq": game._seq, "command": {"type": "end", "unit": game.game.fighters.filter(game.game.can_start)[0].index}})
			await _wait(0.4)
			_expect(game.game.player == up[0].me and game.game.active == -1, "nobody can act for a team mate")
		if i == 4:
			await _drop(order[2])
		var seq := game._seq
		up[0]._command({"type": "end", "unit": up[0]._yet_to_act()[0].index})
		await _until(func() -> bool: return game._seq != seq, "it ends")
	_expect(acted.slice(0, 4).map(func(p: int) -> int: return game.teams[p]) in [[0, 1, 0, 1], [1, 0, 1, 0]] and acted.slice(0, 4).duplicate().all(func(p: int) -> bool: return acted.slice(0, 4).count(p) == 1), "in turn: %s" % [acted])

	# One leaves for good: a team mate takes over.
	await _until(func() -> bool: return games.all(_caught_up), "everyone keeps up")
	await _goodbye(order[3])
	await _until(func() -> bool: return order[3].online == null and game.game.fighters.all(func(f: Fighter) -> bool: return f.owner != 3), "a team mate gets the dinos of someone who leaves")
	_expect(game.stage == HostGame.Stage.PLAY and game.game.living(1).size() == 4, "all of them")
	await _until(func() -> bool: return order.slice(0, 3).all(_caught_up), "and everyone sees")
	_expect(order[2].units.all(func(u: Unit) -> bool: return (u.player == "") == (u.fighter.side == 1)), "whose they are now")
	await _shot("battle_left")
	# The one who left can't get back into a battle that has started.
	order[3].lobby.open()
	order[3].lobby._code_entry.text = games[0].lobby.session.code
	order[3].lobby._join()
	await _until(func() -> bool: return order[3].lobby._message.text.contains("already started"), "too late to join")
	# Both of the first team resign, one after the other.
	order[1]._tell({"type": "resign"})
	await _until(func() -> bool: return order[1]._is_watching() and _caught_up(order[1]), "someone who resigned can watch")
	_expect(game.stage == HostGame.Stage.PLAY and order[1].map_button.text == "Leave", "or leave")
	order[0]._tell({"type": "resign"})
	await _until(func() -> bool: return order.slice(0, 3).all(func(b: Battle) -> bool: return b.phase == Battle.Phase.OVER), "the battle ends when a team has nobody left")
	_expect(game.game.winner == 1 and order[2].status_label.text.begins_with("Victory") and order[0].status_label.text.begins_with("Defeat"), "the other team wins: %s" % order[0].status_label.text)
	_expect(order[2].win_screen.visible and order[2].win_screen.picture.texture.resource_path.ends_with("win_1.webp"), "the winner gets a picture in their colour")
	_expect(not order[0].win_screen.visible and not order[1].win_screen.visible, "the others don't")
	await _shot("battle_over")
	# One player is gone, so playing again starts from the lobby.
	for b in order.slice(0, 3):
		if b.win_screen.visible:
			b.win_screen.rematch_button.pressed.emit()
		else:
			b._on_fight_pressed()
	await _until(func() -> bool: return order.slice(0, 3).all(func(b: Battle) -> bool: return b.online == null and b.lobby._people.is_visible_in_tree()) and _rows(0) == 3, "back to the lobby")
	order[3].lobby._join()
	await _until(func() -> bool: return games[0].lobby._answer_row.visible, "where there is room again")
	games[0].lobby._answer(true)
	await _until(func() -> bool: return range(4).all(func(i: int) -> bool: return _rows(i) == 4), "for all four")
	_expect(not order[2].win_screen.visible, "and the picture is gone")


# Somebody leaves while choosing an army.
func _setup_lost() -> void:
	_host().set_ffa(true)
	_host().start_battle()
	await _until(func() -> bool: return games.all(func(b: Battle) -> bool: return b.online != null and b.phase == Battle.Phase.PREP), "another battle")
	var leaver: Battle = _players()[2]
	await _goodbye(leaver)
	await _until(func() -> bool: return games.all(func(b: Battle) -> bool: return b.online == null) and _rows(0) == 3, "the rest go back to the lobby")
	_expect(games[0].lobby._status.text.contains("left"), "and are told why: %s" % games[0].lobby._status.text)


# Three on their own, to the end.
func _free_for_all() -> void:
	_host().set_mode("uplink")
	_host().start_battle()
	var order := _players()
	_expect(order.size() == 3, "three are left")
	await _until(func() -> bool: return order.all(func(b: Battle) -> bool: return b.online != null and b.phase == Battle.Phase.PREP), "a battle for three")
	var game: HostGame = _host()._game
	_expect(order.map(func(b: Battle) -> int: return b.my_side) == [0, 1, 2] and order[0].terrain.players == 3, "all on their own")
	await _shot("prep_ffa")
	await _choose_armies(order)
	await _until(func() -> bool: return order.all(func(b: Battle) -> bool: return b.phase == Battle.Phase.BATTLE), "it starts")
	var commands := 0
	while game.stage == HostGame.Stage.PLAY and commands < 600:
		await _until(func() -> bool: return order.all(func(b: Battle) -> bool: return _caught_up(b) or b.phase == Battle.Phase.OVER), "everyone keeps up")
		if game.stage != HostGame.Stage.PLAY:
			break
		if commands == 12:
			await _shot("battle_ffa")
		var b := order[game.game.player]
		_expect(not b.busy and b.game.to_state() == game.game.to_state(), "whoever's turn it is can act")
		var seq := game._seq
		var command := _bot(game.game)
		b.chosen = command["unit"]
		b._command(command)
		await _until(func() -> bool: return game._seq != seq, "it is carried out")
		commands += 1
	await _until(func() -> bool: return order.all(func(b: Battle) -> bool: return b.phase == Battle.Phase.OVER), "it ends for everyone")
	print("free for all: %d commands, %s" % [commands, games[0].status_label.text])
	# The host leaving ends it for everybody.
	await _goodbye(games[0])
	await _until(func() -> bool: return games.all(func(b: Battle) -> bool: return b.online == null) and order.slice(1).all(func(b: Battle) -> bool: return b.lobby._message.text.contains("host ended")), "the host can end it")


# Six players, without the screens, and one too many.
func _full_house() -> void:
	await _until(func() -> bool: return games.all(func(b: Battle) -> bool: return not is_instance_valid(b.lobby.session)), "earlier games close")
	var heard := {}
	var reasons := {}
	var sessions: Array[NetSession] = []
	for i in 7:
		var session := NetSession.new()
		root.add_child(session)
		sessions.append(session)
		heard[i] = []
		session.received.connect(func(message: Dictionary) -> void: heard[i].append(message))
		session.closed.connect(func(reason: String) -> void: reasons[i] = reason)
		if i == 0:
			session.asked.connect(func(who: String) -> void:
				if who != "":
					session.answer.call_deferred(true))
			session.host("P0", 0)
			await _until(func() -> bool: return session._established, "a host for six")
			await _wait(0.4)
		else:
			session.join("P%d" % i, sessions[0].code)
			await _until(func() -> bool: return reasons.has(i) or sessions[0]._members.size() == i + 1, "player %d gets an answer" % (i + 1))
	_expect(reasons == {6: "That game is full."}, "six get in and no more: %s" % [reasons])
	sessions[0].start_battle()
	await _until(func() -> bool: return range(6).all(func(i: int) -> bool: return heard[i][-1]["type"] == "setup"), "all six are set up")
	for i in 6:
		sessions[i].send({"type": "army", "entries": _army(sessions[0]._game._terrain, i, ["raptor"], 6)})
	await _until(func() -> bool: return range(6).all(func(i: int) -> bool: return heard[i][-1]["type"] == "start" and heard[i][-1]["armies"].size() == 6), "and all six start")
	sessions[0]._say_goodbye()
	for i in 20:
		await process_frame
	sessions[0].leave()
	await _until(func() -> bool: return reasons.size() == 7, "until the host leaves")


func _choose_armies(order: Array[Battle]) -> void:
	for b in order:
		for id in ["raptor", "trike"]:
			b._buy_dino(id)
		_expect(b.roster.size() == 2 and b.roster.all(func(entry: Dictionary) -> bool: return b.terrain.in_zone(entry["hex"], b.my_seat)), "an army is placed at its own start")
		b._on_fight_pressed()


func _drop(b: Battle) -> void:
	var slot: int = _host()._members[b.me]["slot"]
	relay.cut(slot)
	await _until(func() -> bool: return _host()._game.paused, "a lost connection is noticed")
	await _until(func() -> bool: return not _host()._game.paused, "they come back")
	await _until(func() -> bool: return games.all(_caught_up), "and catch up")


# Leave. Unlike the real relay, a Godot socket forgets what it hasn't read once it closes, so
# give the goodbye time to be passed on.
func _goodbye(b: Battle) -> void:
	b.lobby.session._say_goodbye()
	for i in 20:
		await process_frame
	b._leave()


func _host() -> NetSession:
	return games[0].lobby.session


# The copies of the game in the order the players are numbered.
func _players() -> Array[Battle]:
	var out: Array[Battle] = []
	for member in _host()._members:
		out.append(games[NAMES.find(member["name"])])
	return out


func _rows(i: int) -> int:
	return games[i].lobby._people.get_children().filter(func(row: Node) -> bool: return not row.is_queued_for_deletion()).size() if games[i].lobby._party.visible else 0


func _caught_up(b: Battle) -> bool:
	return b.phase == Battle.Phase.BATTLE and b._seq == _host()._game._seq and b._inbox.is_empty() and not b._reading


func _wait(seconds: float) -> void:
	await create_timer(seconds).timeout


func _until(done: Callable, what: String) -> void:
	var give_up := Time.get_ticks_msec() + 8000
	while not done.call():
		await process_frame
		if Time.get_ticks_msec() > give_up:
			_expect(false, "timed out: " + what)
			for i in 4:
				print("  %s: %s | %s | %s" % [NAMES[i], games[i].status_label.text, games[i].lobby._status.text, games[i].lobby._message.text])
			print("%d FAILED" % failures)
			quit(failures)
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
		views[i].get_texture().get_image().save_png("%s/party_%s_%d.png" % [folder, shot_name, i])
