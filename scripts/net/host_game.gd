class_name HostGame
extends HostedGame
# Runs a battle between two to six players on the host's PC. All of them, the host included,
# only send it requests; it checks them, rolls the dice and tells everyone what happened.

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
const MAX_MAPS := 60

var names: Array
# Which side each player is on.
var teams: Array
# Seconds for each activation; 0 for no limit.
var seconds: int
var budget: int
# Which of Skirmish.MODES is played, and where its sites are on this map.
var mode: String
var sites := []
var stage := Stage.SETUP
var game: Skirmish

var _terrain := Terrain.new()
# Which starting place each player has.
var _seats: Array
var _armies := []
# Counts updates, so a command meant for an earlier position is ignored.
var _seq := 0
var _left := 0.0
# Players who have lost connection -> seconds until their place is given up.
var _away := {}
# Who has left for good, and who is only watching: they resigned, ran out of time or stayed away.
var _gone := []
var _out := []
var _drops := []
var _timeouts := []
var _rematch := []


func _init(p_names: Array, p_teams: Array, p_seconds: int, p_budget := GOLD, p_mode := Skirmish.DEATHMATCH) -> void:
	names = p_names
	teams = p_teams
	seconds = p_seconds
	budget = clampi(p_budget, MIN_GOLD, MAX_GOLD)
	mode = p_mode
	_seats = seats(teams)
	_gone = _each(false)


# The starting place of each player, in order round the map: team mates next to each other.
static func seats(p_teams: Array) -> Array:
	var order := range(p_teams.size())
	order.sort_custom(func(a: int, b: int) -> bool: return [p_teams[a], a] < [p_teams[b], b])
	return range(p_teams.size()).map(func(player: int) -> int: return order.find(player))


# Start choosing armies on a new map, in any of the biomes.
func begin() -> void:
	stage = Stage.SETUP
	sites = []
	_terrain.biome = Biome.TYPES.keys()[_random(Biome.TYPES.size())]
	# Some maps have no fair place for an objective, such as those with a lake in the middle.
	for attempt in MAX_MAPS:
		_terrain.generate(_random(1_000_000), names.size(), true)
		sites = Skirmish.plan(_terrain, mode, teams)
		if mode == Skirmish.DEATHMATCH or not sites.is_empty():
			break
	if sites.is_empty():
		# Practically unreachable.
		mode = Skirmish.DEATHMATCH
	game = _new_game()
	_armies = names.map(func(_n: String) -> Array: return [])
	_rematch = _each(false)
	_out = _each(false)
	_drops = _each(0)
	_timeouts = _each(0)
	for player in names.size():
		_send_setup(player)


func receive(player: int, message: Dictionary) -> void:
	match message["type"]:
		"army":
			_receive_army(player, message["entries"])
		"command":
			_receive_command(player, message["seq"], message["command"])
		"resign":
			if stage == Stage.PLAY and not _out[player]:
				_take_out(player, "resign")
		"rematch":
			if stage == Stage.OVER and not _rematch[player]:
				_rematch[player] = true
				_try_rematch()
				if stage == Stage.OVER:
					_tell_others(player, "rematch")


func tick(delta: float) -> void:
	for player: int in _away.keys():
		if stage == Stage.OVER or not _away.has(player):
			continue
		_away[player] -= delta
		if _away[player] > 0.0:
			continue
		if stage == Stage.SETUP:
			disbanded.emit("%s didn't come back." % names[player])
			return
		_away.erase(player)
		if not _out[player]:
			_take_out(player, "left")
		_update_pause()
	if stage == Stage.PLAY and not paused and seconds > 0:
		_left -= delta
		if _left <= 0.0:
			_time_out()


func guest_dropped(player: int, own_fault := true) -> void:
	var hold := HOLD_SECONDS if own_fault else INF
	if _away.has(player):
		_away[player] = minf(_away[player], hold)
		return
	_away[player] = hold
	_tell_others(player, "dropped")
	if stage == Stage.PLAY and own_fault and not _out[player]:
		_drops[player] += 1
		if _drops[player] > MAX_DROPS:
			_take_out(player, "left")
	_update_pause()


func guest_returned(player: int) -> void:
	_away.erase(player)
	_update_pause()
	_tell_others(player, "returned")
	if stage == Stage.SETUP:
		_armies[player] = []
		_send_setup(player)
		for other in names.size():
			if not _armies[other].is_empty():
				_notice(player, "ready", other)
		return
	_send_setup(player)
	_send_start(player)
	if stage == Stage.OVER:
		_send_over(player, "ended")


func guest_left(player: int) -> void:
	_gone[player] = true
	_away.erase(player)
	if stage == Stage.SETUP:
		disbanded.emit("%s left." % names[player])
		return
	if stage == Stage.PLAY and not _out[player]:
		_take_out(player, "left")
	else:
		_tell_others(player, "left")
	_update_pause()
	_try_rematch()


# The battle waits for anyone who still has dinos in it.
func _update_pause() -> void:
	paused = stage == Stage.PLAY and _away.keys().any(func(player: int) -> bool:
		return not _out[player] and game.fighters.any(func(f: Fighter) -> bool: return f.alive() and f.owner == player))


# Play again once everyone wants to. If somebody has gone, that starts from the lobby.
func _try_rematch() -> void:
	if stage != Stage.OVER or range(names.size()).any(func(player: int) -> bool: return not (_rematch[player] or _gone[player] or _away.has(player))) \
			or not true in _rematch:
		return
	if true in _gone or not _away.is_empty():
		disbanded.emit("Not everyone is still here.")
	else:
		begin()


func _receive_army(player: int, entries: Array) -> void:
	if stage != Stage.SETUP or not _armies[player].is_empty():
		return
	if Match.check_army(entries, _seats[player], _terrain, budget, game.obstacles) != "":
		_notice(player, "bad_army", player)
		return
	# Everyone is sent these, so names are cleaned first.
	entries = entries.duplicate(true)
	for entry in entries:
		if entry.has("name"):
			Fighter.rename(entry, entry["name"])
	_armies[player] = entries
	if [] in _armies:
		_tell_others(player, "ready")
		return

	stage = Stage.PLAY
	game = _new_game()
	game.roller = fair_roll
	for p in names.size():
		for entry in _armies[p]:
			var f := Fighter.new(entry, teams[p])
			f.owner = p
			game.add(f)
	game.start(teams[_random(names.size())])
	_seq += 1
	_left = seconds + GRACE
	for p in names.size():
		_send_start(p)
	_update_pause()


func _new_game() -> Skirmish:
	return Skirmish.new(_terrain, mode, teams, sites)


func _receive_command(player: int, seq: int, command: Dictionary) -> void:
	if stage != Stage.PLAY:
		return
	if paused or seq != _seq or player != game.player or game.check(command, teams[player]) != "":
		# Send the true position, in case the player's copy has gone astray.
		_send_update(player, [])
		return
	_timeouts[player] = 0
	_apply(command)


func _apply(command: Dictionary) -> void:
	_pass_on(game.apply(command, game.side), "battle")


# Tell everyone what happened, and end the battle if that decided it.
func _pass_on(events: Array, reason: String) -> void:
	_seq += 1
	# The clock covers a whole activation, so it carries on between a move and an attack.
	if game.active == -1:
		_left = seconds + GRACE
	for player in names.size():
		_send_update(player, events)
	if game.winner != Match.PLAYING:
		stage = Stage.OVER
		for player in names.size():
			_send_over(player, reason)


func _time_out() -> void:
	var player := game.player
	_timeouts[player] += 1
	if _timeouts[player] >= MAX_TIMEOUTS:
		_take_out(player, "time")
	else:
		_apply(game.timeout_command())


# A player is out of the battle. A team mate takes over their dinos: whoever has the fewest.
func _take_out(player: int, reason: String) -> void:
	_out[player] = true
	var mates := range(names.size()).filter(func(p: int) -> bool: return teams[p] == teams[player] and not _out[p] and not _gone[p])
	var count := func(p: int) -> int: return game.fighters.filter(func(f: Fighter) -> bool: return f.alive() and f.owner == p).size()
	mates.sort_custom(func(a: int, b: int) -> bool: return count.call(a) < count.call(b))
	_pass_on(game.withdraw(player, -1 if mates.is_empty() else mates[0]), reason)


func _tell_others(player: int, code: String) -> void:
	for other in names.size():
		if other != player:
			_notice(other, code, player)


func _send_setup(player: int) -> void:
	outgoing.emit(player, {"type": "setup", "names": names, "teams": teams, "you": player, "terrain": _terrain.to_bytes(),
			"biome": _terrain.biome, "mode": mode, "sites": sites, "budget": budget, "seconds": seconds})


func _send_start(player: int) -> void:
	outgoing.emit(player, {"type": "start", "armies": _armies, "state": game.to_state(), "seq": _seq, "left": _left})


func _send_update(player: int, events: Array) -> void:
	outgoing.emit(player, {"type": "update", "events": events, "state": game.to_state(), "seq": _seq, "left": _left})


func _send_over(player: int, reason: String) -> void:
	outgoing.emit(player, {"type": "over", "winner": game.winner, "reason": reason})


func _each(value: Variant) -> Array:
	var all := []
	all.resize(names.size())
	all.fill(value)
	return all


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
