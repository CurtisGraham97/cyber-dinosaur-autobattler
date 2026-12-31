class_name Mission
extends Match
# A solo battle with an objective; see Objective for what each asks. Side 0 is the player.
# Wiping out the enemy, reinforcements included, always wins.
#
# On top of what Match does, there is a command for objectives you work from the next hex:
#   {"type": "interact", "unit": int}
# and two events for the view:
#   {"type": "arrived", "unit": int}  a reinforcement joined `fighters`
#   {"type": "news", "text": String, "hex": Vector2i}

const HOLD_RADIUS := 1  # Size of the ring around the command post.
const BREACHES := 3
const UPLINK_GOAL := 10
const EXIT_COL := 23  # The convoy is safe from here on.
const HOME_COL := 4  # The egg is safe up to here.
const CARRY_MOVE := 4
# Guards stay put until a player's dino is this close.
const GUARD_RANGE := 7
const GUARDS := 2
const COOP_SPLIT := 12  # The first player's last row.
const ENEMY_START_COLS := Vector2i(17, 26)
const BOSS_PLACE := Vector2i(22, 13)
const CONVOY_GROWTH := 0.12
# Turns on which reinforcements arrive, in equal groups. If there are too few for them all, the
# first in the list come first.
const ARRIVAL_TURNS := [3, 5]
const SIEGE_TURNS := [2, 4, 3, 5]
# When defending, you start this many steps from the post, or further if there are fewer places
# than this for each player. The enemy lands a few steps outside that, within a band.
const CAMP := 3
const CAMP_ROOM := 14
const SIEGE_GAP := 4
const SIEGE_BAND := 2
# How far apart the enemy tries to land each time, and how many it takes to start on two sides.
const SIEGE_SPREAD := 8
const SIEGE_SPLIT := 4
# Where each objective is wanted, as (column, row). They move to the nearest good ground.
# Demolition has a site in each outer lane, and every lane has an uplink.
const PLACES := {
	"demolition": [Vector2i(19, 5), Vector2i(19, 21)],
	"defend": [Terrain.MIDDLE],
	"escort": [Vector2i(3, 13)],
	"uplink": [Vector2i(13, 4), Vector2i(13, 13), Vector2i(13, 22)],
	"rescue": [Vector2i(20, 13)],
	"boss": [],
}
# How much the computer likes attacking from a hex it wants to hold.
const SPOT_VALUE := 1.5
const NOBODY := -1

var objective := ""
var turn_limit := 0
# Hexes of the objectives, in the order of PLACES.
var sites: Array[Vector2i] = []
# For each site: reactors have been blown up, or which side holds an uplink.
var planted: Array[bool] = []
var holders: Array[int] = []
var points := [0, 0]
var breaches := 0
var convoy: Fighter
# The dino carrying the egg, and where the egg is otherwise.
var carrier: Fighter
var egg := Terrain.MIDDLE
# Turn -> wave entries still to arrive.
var arrivals := {}
# When defending: turn -> where they land, how many steps every hex is from the post, and how
# many the camp reaches.
var landings := {}
var _steps := {}
var _camp := 0


func _init(p_terrain: Terrain, dice_seed: int, p_objective: String) -> void:
	super(p_terrain, dice_seed)
	objective = p_objective
	# The computer doesn't stand about while the player finishes.
	cycles = [false, true]
	turn_limit = Objective.get_type(objective)["turns"]
	for wanted in PLACES[objective]:
		sites.append(_good_ground(wanted))
		planted.append(false)
		holders.append(NOBODY)
	terrain.zones = []
	if objective == "defend":
		_make_camp()
	if objective == "rescue":
		egg = sites[0]
	if objective in ["demolition", "rescue"]:
		for hex in sites:
			obstacles[hex] = true


# Defending starts around the post, with the enemy on every side.
func _make_camp() -> void:
	_steps = {sites[0]: 0}
	var edge: Array[Vector2i] = [sites[0]]
	while not edge.is_empty():
		var next: Array[Vector2i] = []
		for hex in edge:
			for n in Hex.neighbours(hex):
				if terrain.cells.has(n) and not terrain.cut_off.has(n) and terrain.can_step(hex, n, []) \
						and _steps[hex] + terrain.move_cost(n, []) < _steps.get(n, 999):
					_steps[n] = _steps[hex] + terrain.move_cost(n, [])
					next.append(n)
		edge = next
	_camp = CAMP
	while range(2).any(func(player: int) -> bool: return _steps.keys().filter(func(hex: Vector2i) -> bool:
			return _steps[hex] <= _camp and terrain.is_open(hex) and _in_half(hex, player)).size() < CAMP_ROOM) and _camp < Terrain.COLS:
		_camp += 1
	var camp := {}
	for hex in _steps:
		if _steps[hex] <= _camp:
			camp[hex] = true
	terrain.zones = [camp, {}]


# Whether the enemy may land on a hex when it lays siege.
func _is_outside(hex: Vector2i) -> bool:
	return _steps.get(hex, 0) >= _camp + SIEGE_GAP


# Somewhere for a group to land: near the camp, and well away from the last one.
func _pick_landing(last: Vector2i, rng: RandomNumberGenerator) -> Vector2i:
	var near := _steps.keys().filter(func(hex: Vector2i) -> bool: return terrain.is_open(hex) and _is_outside(hex) and _steps[hex] < _camp + SIEGE_GAP + SIEGE_BAND)
	if near.is_empty():
		return Vector2i(ENEMY_START_COLS.x, Terrain.MIDDLE.y)
	var away := near.filter(func(hex: Vector2i) -> bool: return Hex.distance(hex, last) >= SIEGE_SPREAD) if last != NOWHERE else near
	return away[rng.randi() % away.size()] if not away.is_empty() else near[rng.randi() % near.size()]


func _arrival_turns() -> Array:
	return SIEGE_TURNS if objective == "defend" else ARRIVAL_TURNS


# The next group to land in a siege as {turn, hex, count}, or empty.
func next_landing() -> Dictionary:
	var turns := arrivals.keys().filter(func(when: int) -> bool: return landings.has(when))
	return {} if turns.is_empty() else {"turn": turns.min(), "hex": landings[turns.min()], "count": arrivals[turns.min()].size()}


# The nearest dry, open hex with room around it.
func _good_ground(wanted: Vector2i) -> Vector2i:
	var best := Terrain.MIDDLE
	var best_score := INF
	for hex: Vector2i in terrain.cells:
		if not terrain.is_open(hex) or hex in sites:
			continue
		var room := Hex.neighbours(hex).filter(func(n: Vector2i) -> bool: return terrain.cells.has(n) and terrain.is_open(n) and terrain.can_step(hex, n, [])).size()
		var score := Hex.center(hex).distance_to(Hex.center(wanted)) + (6 - room) * 2.0
		if score < best_score:
			best_score = score
			best = hex
	return best


# Place an enemy wave from Campaign.make_wave, holding back its reinforcements. Returns the
# entries to put on the board now: the enemies, and the convoy (with "side" 0) if there is one.
# `depth` is how far into the run this is.
func deploy(wave: Array[Dictionary], depth: int, placing_seed: int) -> Array[Dictionary]:
	var rng := RandomNumberGenerator.new()
	rng.seed = placing_seed
	var placed: Array[Dictionary] = []
	var late := []
	var taken := {}
	var ground := terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return hex.x >= ENEMY_START_COLS.x and hex.x <= ENEMY_START_COLS.y)
	var posts: Array = sites if objective in ["demolition", "rescue"] else []
	var allowed := func(hex: Vector2i) -> bool: return hex.x >= ENEMY_START_COLS.x and hex.x <= ENEMY_START_COLS.y
	var fronts: Array[Vector2i] = []
	if objective == "defend":
		allowed = _is_outside
		var early := wave.filter(func(entry: Dictionary) -> bool: return not entry.get("late", false)).size()
		for i in 2 if early >= SIEGE_SPLIT else 1:
			fronts.append(_pick_landing(NOWHERE if fronts.is_empty() else fronts[-1], rng))
	for entry in wave:
		if entry.get("late", false):
			late.append(entry)
			continue
		var wanted: Vector2i = ground[rng.randi() % ground.size()] if fronts.is_empty() else fronts[placed.size() % fronts.size()]
		if entry.get("boss", false):
			wanted = BOSS_PLACE
		elif placed.size() < GUARDS and not posts.is_empty():
			entry["guard"] = true
			wanted = posts[placed.size() % posts.size()]
		entry["hex"] = free_hex_where(wanted, allowed, entry["id"], taken)
		taken[entry["hex"]] = true
		placed.append(entry)
	var number := 0
	var turns := _arrival_turns()
	for entry in late:
		var when: int = turns[number % turns.size()]
		arrivals[when] = arrivals.get(when, []) + [entry]
		number += 1
	if objective == "defend":
		var last: Vector2i = NOWHERE if fronts.is_empty() else fronts[-1]
		for when in range(1, turn_limit + 1):
			if arrivals.has(when):
				last = _pick_landing(last, rng)
				landings[when] = last
	if objective == "escort":
		placed.append({"id": "convoy", "hex": sites[0], "gear": {}, "power": 1.0 + CONVOY_GROWTH * depth, "side": 0, "owner": Fighter.ANYONE})
	return placed


# Rows a player may deploy in, first and last. In co-op each has their own half.
static func rows_for(player: int, players: int) -> Vector2i:
	if players == 1:
		return Vector2i(0, Terrain.ROWS - 1)
	return Vector2i(0, COOP_SPLIT) if player == 0 else Vector2i(COOP_SPLIT + 1, Terrain.ROWS - 1)


# Whether a player's dinos may start on a hex, if they can stand there.
func can_start_at(hex: Vector2i, player: int, players: int) -> bool:
	return terrain.in_zone(hex, 0) and (players == 1 or _in_half(hex, player))


func _in_half(hex: Vector2i, player: int) -> bool:
	if objective == "defend":
		return hex.y <= sites[0].y if player == 0 else hex.y > sites[0].y
	var rows := rows_for(player, 2)
	return hex.y >= rows.x and hex.y <= rows.y


# Put the players' dinos where they stood last time, or as near as the ground allows. To defend,
# they gather round the post.
func seat(roster: Array[Dictionary], placed: Array[Dictionary], players: int) -> void:
	var taken := {}
	for entry in placed:
		taken[entry["hex"]] = true
	for entry in roster:
		entry["hex"] = free_hex_where(sites[0] if objective == "defend" else entry["hex"], can_start_at.bind(entry["owner"], players), entry["id"], taken)
		taken[entry["hex"]] = true


# Whether hexes chosen for one player's dinos are all allowed. They may come from another
# computer. `dinos` are the roster entries, in the same order.
func can_seat(dinos: Array, hexes: Array, placed: Array[Dictionary], players: int) -> bool:
	if dinos.size() != hexes.size():
		return false
	var taken := {}
	for entry in placed:
		taken[entry["hex"]] = true
	for i in dinos.size():
		var hex: Variant = hexes[i]
		if not hex is Vector2i or not terrain.cells.has(hex) or taken.has(hex) or obstacles.has(hex):
			return false
		if not can_start_at(hex, dinos[i]["owner"], players) or not terrain.can_stand(hex, Catalog.tags(dinos[i]["id"])):
			return false
		taken[hex] = true
	return true


# The free hex closest to `wanted` that suits a dino, within a range of columns.
func free_hex(wanted: Vector2i, cols: Vector2i, id: String, taken: Dictionary) -> Vector2i:
	return free_hex_where(wanted, func(hex: Vector2i) -> bool: return hex.x >= cols.x and hex.x <= cols.y, id, taken)


# The same, out of the hexes that are `allowed`.
# Dinos that water slows down are kept out of it.
func free_hex_where(wanted: Vector2i, allowed: Callable, id: String, taken: Dictionary) -> Vector2i:
	var tags := Catalog.tags(id)
	var best := wanted
	var best_d := INF
	for hex: Vector2i in terrain.cells:
		if taken.has(hex) or obstacles.has(hex) or (hex in sites and objective == "escort") or not allowed.call(hex):
			continue
		if not terrain.can_stand(hex, tags) or terrain.move_cost(hex, tags) > 1:
			continue
		var d := Hex.center(hex).distance_squared_to(Hex.center(wanted))
		if d < best_d:
			best_d = d
			best = hex
	return best


func add(fighter: Fighter) -> void:
	super(fighter)
	if fighter.type_id == "convoy":
		convoy = fighter


# --- Sending to a co-op guest

func to_state() -> Dictionary:
	var state := super()
	state["planted"] = planted
	state["holders"] = holders
	state["points"] = points
	state["breaches"] = breaches
	state["carrier"] = carrier.index if carrier != null else -1
	state["egg"] = egg
	return state


# The guest has the same wave, so it can bring on reinforcements by itself. Returns false if
# the state isn't valid.
func load_state(state: Dictionary) -> bool:
	var now: Variant = state.get("turn")
	if not now is int:
		return false
	for when in range(1, turn_limit + 1):
		if when <= now and arrivals.has(when):
			for entry in arrivals[when]:
				entry["hex"] = Terrain.MIDDLE
				add(Fighter.new(entry, 1))
			arrivals.erase(when)
	var is_count := func(n: Variant) -> bool: return n is int and n >= 0 and n < 100
	if not super(state) or not state.get("planted") is Array or state["planted"].size() != sites.size() \
			or not state["planted"].all(func(b: Variant) -> bool: return b is bool) \
			or not state.get("holders") is Array or state["holders"].size() != sites.size() \
			or not state["holders"].all(func(n: Variant) -> bool: return n is int and n >= NOBODY and n <= 1) \
			or not state.get("points") is Array or state["points"].size() != 2 or not state["points"].all(is_count) \
			or not is_count.call(state.get("breaches")) \
			or not state.get("carrier") is int or state["carrier"] < -1 or state["carrier"] >= fighters.size() \
			or not state.get("egg") is Vector2i or not terrain.cells.has(state["egg"]):
		return false
	planted.assign(state["planted"])
	holders.assign(state["holders"])
	points = state["points"]
	breaches = state["breaches"]
	carrier = null if state["carrier"] == -1 else fighters[state["carrier"]]
	if objective == "rescue":
		obstacles.erase(egg)
		egg = state["egg"]
		if carrier == null:
			obstacles[egg] = true
	return true


# --- Rules

func check(command: Dictionary, p_side: int) -> String:
	if command.get("type") != "interact":
		return super(command, p_side)
	# The same conditions as ending the activation, plus having something to do.
	var problem := super({"type": "end", "unit": command.get("unit")}, p_side)
	if problem != "":
		return problem
	var f := fighters[command["unit"]]
	if f.acted:
		return "%s has used its action. It can only move." % f.display_name
	return "" if can_interact(f) else "There is nothing to do here."


func apply(command: Dictionary, p_side: int) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	if check(command, p_side) != "":
		return events
	if command["type"] == "interact":
		var f := fighters[command["unit"]]
		_begin(f)
		f.spend()
		_interact(f, events)
		_settle(f, events)
	else:
		events = super(command, p_side)
	if winner == PLAYING:
		_update(events)
		# Bringing the egg home counts even with an attack still to make.
		winner = _result()
		if winner != PLAYING:
			active = -1
			events.append({"type": "over", "winner": winner})
	return events


# What interacting would do from a hex, for the button; "" if nothing.
func interaction(f: Fighter, from: Vector2i) -> String:
	if f.side == 0 and not "unarmed" in f.tags:
		if objective == "demolition" and _reactor_near(from) != -1:
			return "Plant charge"
		if objective == "rescue" and carrier == null and Hex.distance(from, egg) <= 1:
			return "Pick up egg"
	return ""


func can_interact(f: Fighter) -> bool:
	return interaction(f, f.hex) != ""


func _reactor_near(hex: Vector2i) -> int:
	for i in sites.size():
		if not planted[i] and Hex.distance(hex, sites[i]) <= 1:
			return i
	return -1


func _interact(f: Fighter, events: Array[Dictionary]) -> void:
	if objective == "demolition":
		var i := _reactor_near(f.hex)
		planted[i] = true
		events.append({"type": "news", "text": "Reactor destroyed!", "hex": sites[i]})
	else:
		carrier = f
		obstacles.erase(egg)
		events.append({"type": "news", "text": "%s has the egg!" % f.display_name, "hex": f.hex})


# Keep the objectives up to date with where everyone is.
func _update(events: Array[Dictionary]) -> void:
	if carrier != null:
		egg = carrier.hex
		if not carrier.alive():
			carrier = null
			egg = _out_of_lava(egg)
			obstacles[egg] = true
			events.append({"type": "news", "text": "The egg was dropped!", "hex": egg})
	if objective == "uplink":
		for i in sites.size():
			var f := fighter_at(sites[i])
			if f != null and f.side != holders[i]:
				holders[i] = f.side
				events.append({"type": "news", "text": "Uplink taken" if f.side == 0 else "Uplink lost", "hex": sites[i]})


# Dinos of a side in the ring around the command post.
func in_ring(p_side: int) -> int:
	return living(p_side).filter(func(f: Fighter) -> bool: return Hex.distance(f.hex, sites[0]) <= HOLD_RADIUS).size()


# An egg is too much to leap with.
func pounce_hex(f: Fighter, target: Fighter, from: Vector2i) -> Vector2i:
	return NOWHERE if f == carrier else super(f, target, from)


func move_points(f: Fighter) -> int:
	return clampi(CARRY_MOVE - f.used, 0, super(f)) if f == carrier else super(f)


func _can_act(f: Fighter) -> bool:
	return super(f) or not f.acted and can_interact(f)


func _result() -> int:
	var army := living(0).filter(func(f: Fighter) -> bool: return f != convoy)
	if (convoy != null and not convoy.alive()) or breaches >= BREACHES:
		return 1
	# Before looking for survivors: a last dino can win by taking the last enemy with it.
	if living(1).is_empty() and arrivals.is_empty():
		return 0
	if objective == "boss" and not fighters.any(func(f: Fighter) -> bool: return f.boss and f.alive()):
		return 0
	if army.is_empty():
		return 1
	match objective:
		"demolition":
			return 0 if not false in planted else PLAYING
		"escort":
			return 0 if convoy.hex.x >= EXIT_COL else PLAYING
		"uplink":
			if maxi(points[0], points[1]) >= UPLINK_GOAL and points[0] != points[1]:
				return 0 if points[0] > points[1] else 1
		"rescue":
			return 0 if carrier != null and carrier.hex.x <= HOME_COL else PLAYING
	return PLAYING


func _new_turn(events: Array[Dictionary]) -> void:
	if turn > 0:
		# The last activation of a turn can also take an uplink.
		_update(events)
		_score(events)
		winner = _result()
		if winner == PLAYING and turn >= turn_limit:
			winner = _time_up()
		if winner != PLAYING:
			events.append({"type": "over", "winner": winner})
			return
	var before := fighters.size()
	for entry in arrivals.get(turn + 1, []):
		_arrive(entry, events)
	arrivals.erase(turn + 1)
	# Not until it is settled who else is ready.
	for i in range(before, fighters.size()):
		fighters[i].ready = false
	super(events)
	for i in range(before, fighters.size()):
		fighters[i].ready = fighters[i].alive()


func _score(events: Array[Dictionary]) -> void:
	if objective == "uplink":
		for holder in holders:
			if holder != NOBODY:
				points[holder] += 1
	elif objective == "defend" and in_ring(1) > in_ring(0):
		breaches += 1
		events.append({"type": "news", "text": "Breach %d of %d!" % [breaches, BREACHES], "hex": sites[0]})


func _time_up() -> int:
	if objective == "defend":
		return 0
	return 0 if objective == "uplink" and points[0] > points[1] else 1


func _arrive(entry: Dictionary, events: Array[Dictionary]) -> void:
	# From the enemy's edge, spread out by how many are already in play.
	var wanted := Vector2i(Terrain.COLS - 1, Terrain.MIDDLE.y - 6 + (fighters.size() * 4 + 1) % 13)
	# In a siege, where the marker is.
	var landing: Vector2i = landings.get(turn + 1, NOWHERE)
	if landing != NOWHERE:
		wanted = landing
	var tags := Catalog.tags(entry["id"])
	var best := Vector2i(-1, -1)
	var best_d := INF
	for hex: Vector2i in terrain.cells:
		if not terrain.can_stand(hex, tags) or obstacles.has(hex) or fighter_at(hex) != null or landing != NOWHERE and not _is_outside(hex):
			continue
		var d := Hex.center(hex).distance_squared_to(Hex.center(wanted))
		if d < best_d:
			best_d = d
			best = hex
	entry["hex"] = best
	add(Fighter.new(entry, 1))
	events.append({"type": "arrived", "unit": fighters.size() - 1})


# --- For the computer player

# Hexes a dino should head for when it has nobody to attack; empty to go for the nearest foe.
func goals(f: Fighter) -> Array:
	match objective:
		"defend":
			if f.side == 1:
				return _around(sites[0])
		"uplink":
			var open := []
			for i in sites.size():
				var there := fighter_at(sites[i])
				if there == f or (holders[i] != f.side and (there == null or there.side != f.side)):
					open.append(sites[i])
			return open
		"rescue":
			if f.side == 1 and carrier != null:
				return Hex.neighbours(egg)
	return []


func _around(hex: Vector2i) -> Array:
	return Hex.neighbours(hex).filter(func(n: Vector2i) -> bool: return terrain.cells.has(n)) + [hex]


# Whether a dino should wait where it is.
func stays_put(f: Fighter) -> bool:
	return f.guard and carrier == null and not foes(f.side).any(func(foe: Fighter) -> bool:
		return Hex.distance(f.hex, foe.hex) <= GUARD_RANGE)


func spot_value(f: Fighter, hex: Vector2i) -> float:
	return SPOT_VALUE if objective in ["defend", "uplink"] and hex in goals(f) else 0.0


# How much more than usual a target is worth.
func target_value(target: Fighter) -> float:
	return 2.0 if target == carrier or target.boss else 1.0


# --- For the screen, and for what comes of the fight

# How many enemies with attachments have been destroyed.
func wrecks() -> int:
	return fighters.filter(func(f: Fighter) -> bool: return f.side == 1 and not f.alive() and not f.gear.is_empty()).size()


# How the objective is going.
func progress() -> String:
	match objective:
		"demolition":
			return "Reactors destroyed: %d of %d" % [planted.count(true), planted.size()]
		"defend":
			var next := next_landing()
			return "Breaches: %d of %d" % [breaches, BREACHES] + ("" if next.is_empty() else ". Next landing: %d on turn %d" % [next["count"], next["turn"]])
		"escort":
			return "Convoy: %d hexes to go" % maxi(EXIT_COL - convoy.hex.x, 0) if convoy != null else ""
		"uplink":
			return "Points: you %d, enemy %d. First to %d" % [points[0], points[1], UPLINK_GOAL]
		"rescue":
			return "%s is carrying the egg" % carrier.display_name if carrier != null else "The egg is waiting"
		"boss":
			for f in fighters:
				if f.boss:
					return "%s: %d%% health" % [f.display_name, ceili(100.0 * (f.hp + f.shield + f.armour) / (f.max_hp + f.max_shield + f.max_armour))]
	return ""
