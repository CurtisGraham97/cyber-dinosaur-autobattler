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
# Turns on which reinforcements arrive, in equal groups.
const ARRIVAL_TURNS := [3, 5]
# Where each objective is wanted, as (column, row). They move to the nearest good ground.
# Demolition has a site in each outer lane, and every lane has an uplink.
const PLACES := {
	"demolition": [Vector2i(19, 5), Vector2i(19, 21)],
	"defend": [Vector2i(8, 13)],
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
	if objective == "rescue":
		egg = sites[0]
	if objective in ["demolition", "rescue"]:
		for hex in sites:
			obstacles[hex] = true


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
	for entry in wave:
		if entry.get("late", false):
			late.append(entry)
			continue
		var wanted: Vector2i = ground[rng.randi() % ground.size()]
		if entry.get("boss", false):
			wanted = BOSS_PLACE
		elif placed.size() < GUARDS and not posts.is_empty():
			entry["guard"] = true
			wanted = posts[placed.size() % posts.size()]
		entry["hex"] = free_hex(wanted, ENEMY_START_COLS, entry["id"], taken)
		taken[entry["hex"]] = true
		placed.append(entry)
	var number := 0
	for entry in late:
		var when: int = ARRIVAL_TURNS[number % ARRIVAL_TURNS.size()]
		arrivals[when] = arrivals.get(when, []) + [entry]
		number += 1
	if objective == "escort":
		placed.append({"id": "convoy", "hex": sites[0], "gear": {}, "power": 1.0 + CONVOY_GROWTH * depth, "side": 0, "owner": Fighter.ANYONE})
	return placed


# Rows a player may deploy in, first and last. In co-op each has their own half.
static func rows_for(player: int, players: int) -> Vector2i:
	if players == 1:
		return Vector2i(0, Terrain.ROWS - 1)
	return Vector2i(0, COOP_SPLIT) if player == 0 else Vector2i(COOP_SPLIT + 1, Terrain.ROWS - 1)


# Put the players' dinos where they stood last time, or as near as the ground allows.
func seat(roster: Array[Dictionary], placed: Array[Dictionary], players: int) -> void:
	var taken := {}
	for entry in placed:
		taken[entry["hex"]] = true
	for entry in roster:
		entry["hex"] = free_hex(entry["hex"], Terrain.PLAYER_COLS, entry["id"], taken, rows_for(entry["owner"], players))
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
		var rows := rows_for(dinos[i]["owner"], players)
		if hex.x < Terrain.PLAYER_COLS.x or hex.x > Terrain.PLAYER_COLS.y or hex.y < rows.x or hex.y > rows.y \
				or not terrain.can_stand(hex, Catalog.tags(dinos[i]["id"])):
			return false
		taken[hex] = true
	return true


# The free hex closest to `wanted` that suits a dino, within a range of columns and rows.
# Dinos that water slows down are kept out of it.
func free_hex(wanted: Vector2i, cols: Vector2i, id: String, taken: Dictionary, rows := Vector2i(0, Terrain.ROWS - 1)) -> Vector2i:
	var tags := Catalog.tags(id)
	var best := wanted
	var best_d := INF
	for hex: Vector2i in terrain.cells:
		if hex.x < cols.x or hex.x > cols.y or hex.y < rows.x or hex.y > rows.y or taken.has(hex) or obstacles.has(hex) or (hex in sites and objective == "escort"):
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
	for when in ARRIVAL_TURNS:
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
	var tags := Catalog.tags(entry["id"])
	var best := Vector2i(-1, -1)
	var best_d := INF
	for hex: Vector2i in terrain.cells:
		if not terrain.can_stand(hex, tags) or obstacles.has(hex) or fighter_at(hex) != null:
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
	return f.guard and carrier == null and not living(1 - f.side).any(func(foe: Fighter) -> bool:
		return Hex.distance(f.hex, foe.hex) <= GUARD_RANGE)


func spot_value(f: Fighter, hex: Vector2i) -> float:
	return SPOT_VALUE if objective in ["defend", "uplink"] and hex in goals(f) else 0.0


# How much more than usual a target is worth.
func target_value(target: Fighter) -> float:
	return 2.0 if target == carrier or target.boss else 1.0


# --- For the screen

# How the objective is going.
func progress() -> String:
	match objective:
		"demolition":
			return "Reactors destroyed: %d of %d" % [planted.count(true), planted.size()]
		"defend":
			return "Breaches: %d of %d" % [breaches, BREACHES]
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
