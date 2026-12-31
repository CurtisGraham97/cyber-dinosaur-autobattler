class_name CoopGame
extends HostedGame
# Runs a co-op campaign on the host's PC. The two players each have an army and their own
# gold, choose the route by agreeing on it, shop separately, and fight side by side: both
# are side 0 of the battle, and here `side` means which player. Like HostGame, it checks
# every request, rolls the dice and tells both players what happened.

const STAGES := ["army", "map", "shop", "event", "deploy", "battle"]
const NOTHING := -1
# Between the computer's commands. It also keeps within the relay's limit on messages.
const THINK_TIME := 0.15

var names: Array
var stage := "army"
var run: Campaign
var game: Mission

var _terrain := Terrain.new()
# What each player has picked: a starter, a stop on the map or a boss's upgrade.
var _picks := [NOTHING, NOTHING]
# Which players are finished at a shop, or want to retreat.
var _ready := [false, false]
var _world := ""
# Each player's chosen hexes, or null.
var _hexes := [null, null]
var _placed: Array[Dictionary] = []
# Counts updates, so a command meant for an earlier position is ignored.
var _seq := 0
var _think := 0.0


# Carries on a saved run if there is one.
func _init(host_name: String, guest_name: String, saved: Campaign = null) -> void:
	names = [host_name, guest_name]
	run = saved


func begin() -> void:
	_world = WorldAtlas.WORLDS.keys()[0] if run == null else run.world_id
	if run == null:
		_send_run()
	elif run.state == Campaign.AT:
		_arrive()
	else:
		_open_map()


func receive(side: int, message: Dictionary) -> void:
	match message["type"]:
		"choose":
			_receive_choice(side, message["starter"], message["world"])
		"vote":
			_receive_vote(side, message["choice"])
		"act":
			# Someone who has left the shop can still change their mind and buy.
			if stage in ["shop", "event"]:
				_send_run(NOTHING if run.act(side, message["action"]) else side)
			elif stage == "map" and message["action"].get("type") is String:
				if message["action"]["type"] == "hatch":
					_send_run(NOTHING if run.hatch(side, message["action"].get("index")) else side)
				elif message["action"]["type"] == "rename":
					_send_run(NOTHING if run.act(side, message["action"]) else side)
		"done":
			if stage in ["shop", "event"] and run.can_leave(side):
				_ready[side] = true
				if _ready[1 - side]:
					run.leave()
					_open_map()
				else:
					_send_run()
		"deploy":
			_receive_deploy(side, message["hexes"])
		"command":
			_receive_command(side, message["seq"], message["command"])
		"resign":
			if stage == "battle" and not paused:
				_ready[side] = true
				if _ready[1 - side]:
					game.forfeit(0)
					_finish()
				else:
					_notice(1 - side, "retreat", side)


func tick(delta: float) -> void:
	if stage != "battle" or paused or game.side != 1:
		return
	_think -= delta
	if _think <= 0.0:
		_think = THINK_TIME
		# One command at a time: the rest of its plan is worked out again next time.
		_apply(Ai.choose_next(game))


func guest_dropped(player: int, _own_fault := true) -> void:
	if not paused:
		paused = true
		_notice(0, "dropped", player)


func guest_returned(player: int) -> void:
	paused = false
	_notice(0, "returned", player)
	_send_run(1)
	if stage == "deploy":
		_hexes[1] = null
		_send_mission(1)
		if _hexes[0] != null:
			_notice(1, "ready", 0)
	elif stage == "battle":
		_send_mission(1)
		_send_begin(1)


func _receive_choice(side: int, starter: String, world: String) -> void:
	if stage != "army":
		return
	# The host picks the world, perhaps before an army.
	if side == 0 and WorldAtlas.WORLDS.has(world):
		_world = world
	if Campaign.STARTERS.has(starter):
		_picks[side] = Campaign.STARTERS.keys().find(starter)
	if NOTHING in _picks:
		_send_run()
		return
	var starters := _picks.map(func(i: int) -> String: return Campaign.STARTERS.keys()[i])
	run = Campaign.begin(starters, HostGame._random(1 << 30), _world)
	run.save()
	_open_map()


# Both players have to pick the same thing.
func _receive_vote(side: int, choice: int) -> void:
	if stage != "map":
		return
	var options := range(run.spoils.size()) if not run.spoils.is_empty() else run.choices()
	if not choice in options:
		return
	_picks[side] = choice
	if _picks[0] != _picks[1]:
		_send_run()
	elif not run.spoils.is_empty():
		run.take_spoils(run.spoils[choice])
		_open_map()
	else:
		run.travel(choice)
		_arrive()


func _open_map(result := {}) -> void:
	stage = "map"
	_picks = [NOTHING, NOTHING]
	_send_run(NOTHING, result)


# Start whatever is at the stop the run is at.
func _arrive() -> void:
	_picks = [NOTHING, NOTHING]
	_ready = [false, false]
	if run.stop()["kind"] in Campaign.VISITS:
		stage = "event" if run.stop()["kind"] == "event" else "shop"
		_send_run()
		return
	stage = "deploy"
	_hexes = [null, null]
	_terrain.biome = run.land().get("biome", Biome.DEFAULT)
	_terrain.generate(run.stop()["seed"] % 10000)
	game = Mission.new(_terrain, 0, run.stop()["objective"])
	game.roller = HostGame.fair_roll
	_placed = game.deploy(run.make_wave(), run.depth(), run.stop()["seed"])
	game.seat(run.roster, _placed, run.players)
	_send_run()
	for side in 2:
		_send_mission(side)


func _receive_deploy(side: int, hexes: Array) -> void:
	if stage != "deploy" or _hexes[side] != null:
		return
	var dinos := run.army(side).map(func(i: int) -> Dictionary: return run.roster[i])
	if not game.can_seat(dinos, hexes, _placed, run.players):
		_notice(side, "bad_army", side)
		return
	_hexes[side] = hexes
	if _hexes[1 - side] == null:
		_notice(1 - side, "ready", side)
		return

	for player in 2:
		var mine := run.army(player)
		for i in mine.size():
			run.roster[mine[i]]["hex"] = _hexes[player][i]
	for dino in run.roster:
		var f := Fighter.new(dino, 0)
		Tech.apply(run.tech, f)
		game.add(f)
	for entry in _placed:
		game.add(Fighter.new(entry, entry.get("side", 1)))
	game.start()
	stage = "battle"
	_seq += 1
	for player in 2:
		_send_begin(player)


func _receive_command(side: int, seq: int, command: Dictionary) -> void:
	if stage != "battle":
		return
	# The two of them activate a dino each in turn, which the rules keep track of.
	if paused or seq != _seq or not game.player in [side, Fighter.ANYONE] or game.check(command, 0) != "":
		# Send the true position, in case the player's copy has gone astray.
		_send_update(side, [])
		return
	_ready = [false, false]
	_apply(command)


func _apply(command: Dictionary) -> void:
	var events := game.apply(command, game.side)
	_seq += 1
	_think = THINK_TIME
	for side in 2:
		_send_update(side, events)
	if game.winner != Match.PLAYING:
		_finish()


func _finish() -> void:
	var fallen := range(run.roster.size()).filter(func(i: int) -> bool: return not game.fighters[i].alive())
	var result := run.finish_fight(game.winner == 0, fallen, game.wrecks())
	game = null
	_open_map(result)


# Tell one player, or both, how the run stands. `result` is what came of a fight just now.
func _send_run(to := NOTHING, result := {}) -> void:
	for side in 2 if to == NOTHING else [to]:
		outgoing.emit(side, {"type": "run", "names": names, "stage": stage, "world": _world, "data": run.to_data() if run != null else {},
				"picks": _picks, "ready": _ready, "result": result})


func _send_mission(side: int) -> void:
	outgoing.emit(side, {"type": "mission", "terrain": _terrain.to_bytes()})


func _send_begin(side: int) -> void:
	outgoing.emit(side, {"type": "begin", "hexes": run.roster.map(func(dino: Dictionary) -> Vector2i: return dino["hex"]),
			"state": game.to_state(), "seq": _seq})


func _send_update(side: int, events: Array) -> void:
	outgoing.emit(side, {"type": "update", "events": events, "state": game.to_state(), "seq": _seq, "left": 0.0})
