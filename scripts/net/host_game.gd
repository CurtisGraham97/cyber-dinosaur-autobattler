class_name HostGame
extends HostedGame
# Runs a 1v1 battle on the host's PC. Both players, the host included, only send it
# requests; it checks them, rolls the dice and tells both what happened.

enum Stage { SETUP, PLAY, OVER }

# What each player gets to spend on an army: the usual amount, and what the host can pick from.
const GOLD := 400
const MIN_GOLD := 100
const MAX_GOLD := 2000
const GOLD_STEP := 50
# Added to each activation, for watching the one before.
const GRACE := 4.0
const MAX_TIMEOUTS := 3
# How long to hold a dropped guest's place, and how often.
const HOLD_SECONDS := 180.0
const MAX_DROPS := 3

var names: Array
# Seconds for each activation; 0 for no limit.
var seconds: int
var budget: int
var stage := Stage.SETUP
var game: Match

var _terrain := Terrain.new()
var _armies := [[], []]
# Counts updates, so a command meant for an earlier position is ignored.
var _seq := 0
var _left := 0.0
var _hold := 0.0
var _drops := 0
var _timeouts := [0, 0]
var _rematch := [false, false]


func _init(host_name: String, guest_name: String, p_seconds: int, p_budget := GOLD) -> void:
	names = [host_name, guest_name]
	seconds = p_seconds
	budget = clampi(p_budget, MIN_GOLD, MAX_GOLD)


# Start choosing armies on a new map.
func begin() -> void:
	stage = Stage.SETUP
	_terrain.generate(_random(1_000_000))
	_armies = [[], []]
	_rematch = [false, false]
	_drops = 0
	for side in 2:
		_send_setup(side)


# Handle a message from a player. `side` is who really sent it, never what it claims.
func receive(side: int, message: Dictionary) -> void:
	match message["type"]:
		"army":
			_receive_army(side, message["entries"])
		"command":
			_receive_command(side, message["seq"], message["command"])
		"resign":
			if stage == Stage.PLAY:
				game.forfeit(side)
				_finish("resign")
		"rematch":
			if stage == Stage.OVER and not paused:
				_rematch[side] = true
				if _rematch[1 - side]:
					begin()
				else:
					_notice(1 - side, "rematch")


func tick(delta: float) -> void:
	if stage != Stage.PLAY:
		return
	if paused:
		_hold -= delta
		if _hold <= 0.0:
			game.forfeit(1)
			_finish("left")
	elif seconds > 0:
		_left -= delta
		if _left <= 0.0:
			_time_out()


# own_fault is false when the host's connection was the one that failed.
func guest_dropped(own_fault := true) -> void:
	if paused:
		return
	paused = true
	_hold = HOLD_SECONDS if own_fault else INF
	_notice(0, "dropped")
	if stage == Stage.PLAY and own_fault:
		_drops += 1
		if _drops > MAX_DROPS:
			game.forfeit(1)
			_finish("left")


# Bring a returning guest up to date.
func guest_returned() -> void:
	paused = false
	_notice(0, "returned")
	if stage == Stage.SETUP:
		_armies[1] = []
		_send_setup(1)
		if not _armies[0].is_empty():
			_notice(1, "ready")
		return
	_send_setup(1)
	_send_start(1)
	if stage == Stage.OVER:
		_send_over(1, "ended")


func _receive_army(side: int, entries: Array) -> void:
	if stage != Stage.SETUP or paused or not _armies[side].is_empty():
		return
	if Match.check_army(entries, side, _terrain, budget) != "":
		_notice(side, "bad_army")
		return
	_armies[side] = entries
	if _armies[1 - side].is_empty():
		_notice(1 - side, "ready")
		return

	stage = Stage.PLAY
	game = Match.new(_terrain, 0)
	game.roller = fair_roll
	for p_side in 2:
		for entry in _armies[p_side]:
			game.add(Fighter.new(entry, p_side))
	game.start(_random(2))
	_seq += 1
	_timeouts = [0, 0]
	_left = seconds + GRACE
	for p_side in 2:
		_send_start(p_side)


func _receive_command(side: int, seq: int, command: Dictionary) -> void:
	if stage != Stage.PLAY:
		return
	if paused or seq != _seq or game.check(command, side) != "":
		# Send the true position, in case the player's copy has gone astray.
		_send_update(side, [])
		return
	_timeouts[side] = 0
	_apply(command)


func _apply(command: Dictionary) -> void:
	var events := game.apply(command, game.side)
	_seq += 1
	# The clock covers a whole activation, so it carries on between a move and an attack.
	if game.active == -1:
		_left = seconds + GRACE
	for side in 2:
		_send_update(side, events)
	if game.winner != Match.PLAYING:
		_finish("battle")


func _time_out() -> void:
	var side := game.side
	_timeouts[side] += 1
	if _timeouts[side] >= MAX_TIMEOUTS:
		game.forfeit(side)
		_finish("time")
	else:
		_apply(game.timeout_command())


func _finish(reason: String) -> void:
	stage = Stage.OVER
	for side in 2:
		_send_over(side, reason)


func _send_setup(side: int) -> void:
	outgoing.emit(side, {"type": "setup", "names": names, "terrain": _terrain.to_bytes(), "budget": budget, "seconds": seconds})


func _send_start(side: int) -> void:
	outgoing.emit(side, {"type": "start", "armies": _armies, "state": game.to_state(), "seq": _seq, "left": _left})


func _send_update(side: int, events: Array) -> void:
	outgoing.emit(side, {"type": "update", "events": events, "state": game.to_state(), "seq": _seq, "left": _left})


func _send_over(side: int, reason: String) -> void:
	outgoing.emit(side, {"type": "over", "winner": game.winner, "reason": reason})


# A die roll from 1 to 100 that nobody can predict.
static func fair_roll() -> int:
	return _random(100) + 1


# An unpredictable number from 0 up to, but not including, `count`.
static func _random(count: int) -> int:
	# Reject the few highest values, which would make low results slightly likelier.
	var limit := (1 << 32) / count * count
	while true:
		var value := Crypto.new().generate_random_bytes(4).decode_u32(0)
		if value < limit:
			return value % count
	return 0
