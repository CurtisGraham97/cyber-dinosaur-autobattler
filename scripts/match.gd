class_name Match
extends RefCounted
# The rules of a battle, with no graphics or input. Sides take turns activating one dino:
# it can make one ranged and one melee attack, in either order, and move before, between and
# after them, up to its move in all. Anything else it does (a bomb, its ability, an objective)
# takes the place of both attacks, except that a pounce is only its melee attack and a spit
# only its ranged one. When every dino has been activated a new
# turn starts, and the next side goes first. A side that `cycles` doesn't wait for that: once
# all of its dinos have been activated they start again, for as long as any other side has some
# that haven't been. So a small army gets as many goes as a big one.
#
# There can be up to six sides, each against all the others. A side can be several players, who
# each command the dinos they own: they activate one each in turn, for as long as they have any.
#
# Everything happens through commands, so that a player, the computer or a remote client
# are all held to the same rules:
#   {"type": "move", "unit": int, "hex": Vector2i}
#   {"type": "attack", "unit": int, "target": int, "ranged": bool}  (melee if left out)
#   {"type": "bomb", "unit": int}
#   {"type": "bristle" | "song" | "devour", "unit": int}
#   {"type": "pounce" | "spit", "unit": int, "target": int}
#   {"type": "end", "unit": int}
# `apply` returns what happened as a list of events for the view to play back.
#
# In campaigns a dino can have `perks`: the army upgrades with rules of their own; see Tech.

const MAX_TURNS := 20
const PLAYING := -1
const DRAW := -2
const MAX_PLAYERS := 6
const MAX_ARMY := 12
# With more players than two, by how many. It keeps a turn from taking all night.
const ARMY_LIMITS := {3: 10, 4: 8, 5: 6, 6: 6}
const MAX_USED := 99  # More than any dino can move, for checking states.

const CHARGE_MOVE := 2  # Extra hexes a charging dino can move.
const MIN_CHANCE := 5
const MAX_CHANCE := 95
const DISTANCE_PENALTY := 5  # Per hex beyond the first.
# What standing above the target adds: this much from HIGH_GROUND metres up, which is within what
# a dino can climb in a step, and as much again for every full 5 m.
const HEIGHT_BONUS := 5
const HIGH_GROUND := 2
const TREE_COVER := 20
const CROWDED := 50  # Off a ranged attack with an enemy right next to the shooter.
# While a dino bristles, against melee attacks only: how much harder it is to hit, the share of
# the damage that gets through, and the share of a missed attack's that the attacker takes.
const BRISTLE_COVER := 20
const BRISTLE_DAMAGE := 0.6
const BRISTLE_REFLECT := 0.5
# What makes packs beat titans, titans beat plated dinos and those beat packs, all in melee. More
# damage to a titan for each other pack dino touching it, more damage by a titan to a plated
# dino, and the share of its own damage that a pack dino takes for attacking a plated one.
const SWARM := 0.05
const CRUSH := 0.1
const SPIKED_HIDE := 0.1
const BLAST_RADIUS := 1  # Of bombs and splash damage, in hexes. They only hurt enemies.
const NOWHERE := Vector2i(-99, -99)
const BOMB_LAYERS := {"shield": 1.0, "armour": 1.0, "flesh": 1.0}

var terrain: Terrain
var fighters: Array[Fighter] = []
# How many sides there are. Some can be empty.
var sides := 2
# The side to act, and which of its players.
var side := 0
var player := 0
var turn := 0
# The dino part-way through its activation, or -1.
var active := -1
var winner := PLAYING
# Returns 1 to 100. Online hosts set a roll that can't be predicted; if unset, _rng is used.
var roller := Callable()

# Hexes nobody can stand on or walk through: a mission's or a game mode's props.
var obstacles := {}

# Which sides activate their dinos again while another still has some to activate. All of them,
# except in missions.
var cycles := []

var _first_side := 0
# The player of each side who acted last.
var _last := [-1, -1]
# Which sides have started again this turn.
var _lapped := []
var _rng := RandomNumberGenerator.new()


func _init(p_terrain: Terrain, dice_seed: int, p_sides := 2) -> void:
	terrain = p_terrain
	_rng.seed = dice_seed
	sides = p_sides
	_last.resize(sides)
	_last.fill(-1)
	cycles.resize(sides)
	cycles.fill(true)
	_lapped.resize(sides)
	_lapped.fill(false)


# The most dinos each of a number of players can field.
static func army_limit(players: int) -> int:
	return ARMY_LIMITS.get(players, MAX_ARMY)


# Where the dice have got to. Setting it makes them carry on from there.
func dice() -> int:
	return _rng.state


func set_dice(state: int) -> void:
	_rng.state = state


func add(fighter: Fighter) -> void:
	fighter.index = fighters.size()
	fighters.append(fighter)


func start(first_side := 0) -> Array[Dictionary]:
	_first_side = first_side
	var events: Array[Dictionary] = []
	_new_turn(events)
	return events


func living(p_side: int) -> Array[Fighter]:
	return fighters.filter(func(f: Fighter) -> bool: return f.alive() and f.side == p_side)


# Everyone a side is fighting.
func foes(p_side: int) -> Array[Fighter]:
	return fighters.filter(func(f: Fighter) -> bool: return f.alive() and f.side != p_side)


# Whether a dino can be activated next: its side's go, its player's go, and not acted yet.
func can_start(f: Fighter) -> bool:
	return f.alive() and f.ready and f.side == side and f.owner in [player, Fighter.ANYONE]


# Who is up and who follows, as [side, player], by when each next gets a go if nobody falls.
# Found by playing on with stand-ins that do nothing.
func order() -> Array:
	var copy := Match.new(terrain, 0, sides)
	for f in fighters:
		var stand_in := Fighter.new({"id": "raptor", "hex": f.hex, "gear": {}}, f.side)
		stand_in.hp = f.hp
		stand_in.ready = f.ready
		stand_in.stunned = f.stunned
		stand_in.owner = f.owner
		copy.add(stand_in)
	copy.side = side
	copy.player = player
	copy.turn = turn
	copy.active = active
	copy.cycles = cycles
	copy._first_side = _first_side
	copy._last = _last.duplicate()
	copy._lapped = _lapped.duplicate()
	var out := [[side, player]]
	var events: Array[Dictionary] = []
	for i in fighters.size() * 3:
		var next := copy.fighters.filter(copy.can_start)
		if next.is_empty():
			break
		copy._finish(next[0] if copy.active == -1 else copy.fighters[copy.active], events)
		if copy.winner != PLAYING:
			break
		if not [copy.side, copy.player] in out:
			out.append([copy.side, copy.player])
	# Those with no go left before the battle ends.
	for f in fighters:
		if f.alive() and f.owner != Fighter.ANYONE and not [f.side, f.owner] in out:
			out.append([f.side, f.owner])
	return out


func fighter_at(hex: Vector2i) -> Fighter:
	for f in fighters:
		if f.alive() and f.hex == hex:
			return f
	return null


# Why a side may not give a command, or "" if it is legal. Commands can come from
# another computer, so nothing about them is taken on trust.
func check(command: Dictionary, p_side: int) -> String:
	if winner != PLAYING:
		return "The battle is over."
	if p_side != side:
		return "It isn't your turn."
	var index: Variant = command.get("unit")
	if not index is int or index < 0 or index >= fighters.size():
		return "No such dino."
	var f := fighters[index]
	if f.side != p_side or not f.alive():
		return "That isn't your dino."
	if active != -1 and active != index:
		return "Finish with %s first." % fighters[active].display_name
	if not f.owner in [player, Fighter.ANYONE]:
		return "Team mates take turns, and it isn't that one's."
	if not f.ready:
		return "%s has already acted this turn." % f.display_name
	if not command.get("ranged", false) is bool:
		return "Unknown command."
	if is_spent(f, command.get("type"), command.get("ranged", false)):
		return "%s has already used its %s." % [f.display_name, "attacks" if f.shot and f.struck else "ranged attack" if f.shot else "melee attack"]
	match command.get("type"):
		"move":
			if move_points(f) <= 0:
				return "%s has no movement left." % f.display_name
			if not command.get("hex") is Vector2i or not reachable(f).has(command["hex"]):
				return "%s can't reach that hex." % f.display_name
		"attack":
			var target: Variant = command.get("target")
			if not target is int or target < 0 or target >= fighters.size():
				return "No such target."
			var ranged: bool = command.get("ranged", false)
			if ranged and f.shot_range == 0:
				return "%s has no ranged attack." % f.display_name
			if not can_hit(f, fighters[target], f.hex, ranged):
				return "A cliff is in the way." if in_range(f, fighters[target], f.hex, ranged) else "That target is out of range."
		"bomb":
			if not f.armed:
				return "%s has no bomb to use." % f.display_name
			if not can_bomb(f, f.hex):
				return "A bomb needs an enemy next to %s." % f.display_name
		"bristle", "song", "devour", "pounce", "spit":
			if f.action() != command["type"]:
				return "%s can't do that." % f.display_name
			var target: Variant = command.get("target")
			if Ability.TYPES[f.type_id].has("aimed") and (not target is int or target < 0 or target >= fighters.size()):
				return "No such target."
			return ability_problem(f, target if target is int else -1)
		"end":
			pass
		_:
			return "Unknown command."
	return ""


# Whether a dino has already used what an action takes: one of its attacks, or for most both.
func is_spent(f: Fighter, type: Variant, ranged := false) -> bool:
	match type:
		"move", "end":
			return false
		"attack":
			return f.shot if ranged else f.struck
		"pounce":
			return f.struck
		"spit":
			return f.shot
	return f.acted


# Carry out a command and return the events it caused; none if it isn't legal.
func apply(command: Dictionary, p_side: int) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	if check(command, p_side) != "":
		return events
	var f := fighters[command["unit"]]
	_begin(f)
	match command["type"]:
		"move":
			var path := path_to(f, command["hex"])
			f.used += reachable(f)[command["hex"]]
			_walk(f, path, events)
		"attack":
			var ranged: bool = command.get("ranged", false)
			f.shot = f.shot or ranged
			f.struck = f.struck or not ranged
			_attack(f, fighters[command["target"]], ranged, events)
		"bomb":
			f.spend()
			_bomb(f, events)
		"bristle":
			f.spend()
			f.bristling = true
			events.append({"type": "bristled", "unit": f.index})
		"song":
			f.spend()
			_sing(f, events)
		"devour":
			f.spend()
			var body := bodies(f.hex)[0]
			body.eaten = true
			events.append({"type": "devoured", "unit": f.index, "target": body.index, "healed": [[f.index, _heal(f, f.value("devour"))]]})
		"pounce":
			f.struck = true
			_pounce(f, fighters[command["target"]], events)
		"spit":
			f.shot = true
			_spit(f, fighters[command["target"]], events)
		"end":
			_finish(f, events)
	_explode(events)
	if active != -1:
		_settle(f, events)
	return events


# A dino bristles, keeps watch and is hard to hit after a hit and run until it is next activated.
func _begin(f: Fighter) -> void:
	if active == -1:
		f.bristling = false
		f.watching = false
		f.elusive = false
	active = f.index


# Go along a path. An enemy keeping watch can shoot at any step of it.
func _walk(f: Fighter, path: Array[Vector2i], events: Array[Dictionary]) -> void:
	var leg: Array[Vector2i] = [path[0]]
	for hex: Vector2i in path.slice(1):
		f.hex = hex
		leg.append(hex)
		for w in _watchers(f):
			if leg.size() > 1:
				events.append({"type": "moved", "unit": f.index, "path": leg})
				leg = [hex]
			_fire_on(w, f, events)
			if not f.alive():
				return
	if leg.size() > 1:
		events.append({"type": "moved", "unit": f.index, "path": leg})
	if "trample" in f.perks:
		_trample(f, path, events)
	if "earthshaker" in f.perks:
		var shaken := foes(f.side).filter(func(o: Fighter) -> bool: return Hex.distance(o.hex, f.hex) == 1 and not o.slowed)
		for o in shaken:
			o.slowed = true
		if not shaken.is_empty():
			events.append({"type": "shaken", "unit": f.index, "caught": _indexes(shaken)})


# Enemies on overwatch that a dino has just moved into view of.
func _watchers(f: Fighter) -> Array[Fighter]:
	return foes(f.side).filter(func(o: Fighter) -> bool:
		return o.watching and Hex.distance(o.hex, f.hex) > 0 and can_hit(o, f, o.hex, true))


func _fire_on(w: Fighter, f: Fighter, events: Array[Dictionary]) -> void:
	w.watching = false
	events.append({"type": "alert", "unit": w.index})
	_attack(w, f, true, events)


# Hurt the small enemies a titan has just walked over, each once a turn.
func _trample(f: Fighter, path: Array[Vector2i], events: Array[Dictionary]) -> void:
	var under := foes(f.side).filter(func(o: Fighter) -> bool: return o.hex in path and _is_underfoot(f, o) and not o.trampled)
	if under.is_empty():
		return
	for o in under:
		o.trampled = true
	var hits := _hurt(under, f.damage(false) * Tech.NUMBERS["trample"], BOMB_LAYERS)
	events.append({"type": "trampled", "unit": f.index, "hits": hits})
	_after_kills(f, hits, events)


# Whether one dino can walk straight through another.
func _is_underfoot(f: Fighter, o: Fighter) -> bool:
	return "trample" in f.perks and o.side != f.side and "small" in o.tags


# Overclocked dinos blow up when they die, which can set off others. Nothing is left of them.
func _explode(events: Array[Dictionary]) -> void:
	while true:
		var gone := fighters.filter(func(o: Fighter) -> bool: return not o.alive() and not o.eaten and "overclock" in o.perks)
		if gone.is_empty():
			return
		var f: Fighter = gone[0]
		f.eaten = true
		var beside := fighters.filter(func(o: Fighter) -> bool: return o.alive() and Hex.distance(o.hex, f.hex) <= 1)
		events.append({"type": "burst", "unit": f.index, "hits": _hurt(beside, Tech.NUMBERS["burst"], BOMB_LAYERS)})


# What upgrades make of the enemies an action killed, given who it hurt as [index, damage, killed].
func _after_kills(f: Fighter, hits: Array, events: Array[Dictionary]) -> void:
	var killed := hits.filter(func(hit: Array) -> bool: return hit[2] and fighters[hit[0]].side != f.side)
	if killed.is_empty():
		return
	if "blood_scent" in f.perks and active == f.index:
		f.extra += Tech.NUMBERS["scent"]
	if "apex" in f.perks:
		var near := foes(f.side).filter(func(o: Fighter) -> bool: return killed.any(func(hit: Array) -> bool:
			return Hex.distance(o.hex, fighters[hit[0]].hex) <= Tech.NUMBERS["apex_reach"]))
		for o in near:
			o.scared = true
		if not near.is_empty():
			events.append({"type": "cowed", "unit": f.index, "caught": _indexes(near)})


static func _indexes(group: Array) -> Array:
	return group.map(func(o: Fighter) -> int: return o.index)


# End the activation if there is nothing left to do in it.
func _settle(f: Fighter, events: Array[Dictionary]) -> void:
	if not f.alive() or _result() != PLAYING or not (_can_act(f) or not reachable(f).is_empty()):
		_finish(f, events)


# End the battle because a side gave up.
func forfeit(p_side: int) -> void:
	winner = 1 - p_side
	active = -1


# A player is leaving. Their dinos go to a team mate, or if `heir` is -1, off the battlefield.
func withdraw(leaver: int, heir: int) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	var theirs: Array[Fighter] = fighters.filter(func(f: Fighter) -> bool: return f.owner == leaver)
	var gone := []
	for f in theirs:
		if heir != -1:
			f.owner = heir
		elif f.alive():
			f.hp = 0.0
			f.shield = 0.0
			f.armour = 0.0
			f.eaten = true
			gone.append(f.index)
	events.append({"type": "withdrew", "player": leaver, "heir": heir, "units": gone})
	if winner != PLAYING:
		return events
	if heir != -1:
		for i in sides:
			if _last[i] == leaver:
				_last[i] = heir
		if player == leaver:
			player = heir
	elif active != -1 and not fighters[active].alive():
		_finish(fighters[active], events)
	else:
		winner = _result()
		if winner != PLAYING:
			active = -1
			events.append({"type": "over", "winner": winner})
		elif active == -1 and player == leaver:
			_go_on(events)
	return events


# What happens when the player to act runs out of time.
func timeout_command() -> Dictionary:
	if active != -1:
		return {"type": "end", "unit": active}
	return {"type": "end", "unit": fighters.filter(can_start)[0].index}


# Everything that changes during a battle, except the dice.
func to_state() -> Dictionary:
	return {"side": side, "player": player, "last": _last.duplicate(), "turn": turn, "active": active, "winner": winner,
			"first_side": _first_side, "lapped": _lapped.duplicate(), "fighters": fighters.map(func(f: Fighter) -> Array:
				return [f.hex, f.hp, f.shield, f.armour, f.used, f.ready, f.stunned, f.charging, f.armed, f.shot, f.struck, f.bristling,
						f.slowed, f.blinded, f.rest, f.eaten, f.owner, f.extra, f.hounded, f.elusive, f.plates, f.trampled, f.scared,
						f.watching, f.marked])}


# Returns false, changing nothing, if the state isn't valid. It may come from another computer.
func load_state(state: Dictionary) -> bool:
	var limits := {"side": [0, sides - 1], "player": [-1, MAX_PLAYERS - 1], "turn": [1, MAX_TURNS], "active": [-1, fighters.size() - 1],
			"winner": [DRAW, sides - 1], "first_side": [0, sides - 1]}
	for key in limits:
		var value: Variant = state.get(key)
		if not value is int or value < limits[key][0] or value > limits[key][1]:
			return false
	var last: Variant = state.get("last")
	if not last is Array or last.size() != sides or not last.all(func(n: Variant) -> bool: return n is int and n >= -1 and n < MAX_PLAYERS):
		return false
	var lapped: Variant = state.get("lapped")
	if not lapped is Array or lapped.size() != sides or not lapped.all(func(b: Variant) -> bool: return b is bool):
		return false
	var rows: Variant = state.get("fighters")
	if not rows is Array or rows.size() != fighters.size():
		return false
	for i in rows.size():
		var row: Variant = rows[i]
		if not row is Array or row.size() != 25 or not row[0] is Vector2i or not terrain.cells.has(row[0]):
			return false
		var most := [fighters[i].max_hp, fighters[i].max_shield, fighters[i].max_armour]
		for k in 3:
			# Written so that not-a-number fails too.
			if not row[k + 1] is float or not (row[k + 1] >= 0.0 and row[k + 1] <= most[k]):
				return false
		if not row[4] is int or row[4] < 0 or row[4] > MAX_USED:
			return false
		for k in [5, 6, 7, 8, 9, 10, 11, 12, 15, 19, 20, 21, 22, 23, 24]:
			if not row[k] is bool:
				return false
		var most_of := {13: [0, 100], 14: [0, Ability.REST], 16: [Fighter.ANYONE, MAX_PLAYERS - 1], 17: [0, MAX_USED], 18: [0, MAX_USED]}
		for k in most_of:
			if not row[k] is int or row[k] < most_of[k][0] or row[k] > most_of[k][1]:
				return false

	side = state["side"]
	player = state["player"]
	_last = last.duplicate()
	turn = state["turn"]
	active = state["active"]
	winner = state["winner"]
	_first_side = state["first_side"]
	_lapped = lapped.duplicate()
	for i in rows.size():
		var f := fighters[i]
		f.hex = rows[i][0]
		f.hp = rows[i][1]
		f.shield = rows[i][2]
		f.armour = rows[i][3]
		f.used = rows[i][4]
		f.ready = rows[i][5]
		f.stunned = rows[i][6]
		f.charging = rows[i][7]
		f.armed = rows[i][8]
		f.shot = rows[i][9]
		f.struck = rows[i][10]
		f.bristling = rows[i][11]
		f.slowed = rows[i][12]
		f.blinded = rows[i][13]
		f.rest = rows[i][14]
		f.eaten = rows[i][15]
		f.owner = rows[i][16]
		f.extra = rows[i][17]
		f.hounded = rows[i][18]
		f.elusive = rows[i][19]
		f.plates = rows[i][20]
		f.trampled = rows[i][21]
		f.scared = rows[i][22]
		f.watching = rows[i][23]
		f.marked = rows[i][24]
	return true


# Why a list of {id, hex, gear}, perhaps with a name, isn't an army that may be fielded from one of the map's starting
# places, or "" if it is. Nobody can start on a `blocked` hex.
static func check_army(entries: Variant, seat: int, p_terrain: Terrain, budget: int, blocked := {}) -> String:
	var most := army_limit(p_terrain.players)
	if not entries is Array or entries.is_empty() or entries.size() > most:
		return "An army needs 1 to %d dinos." % most
	var taken := {}
	var cost := 0
	for entry in entries:
		# Nothing extra is allowed: a "power" entry would multiply a dino's stats.
		if not entry is Dictionary or entry.size() != 3 + int(entry.has("name")) or not entry.has_all(["id", "hex", "gear"]) \
				or not entry.get("name", "") is String:
			return "Badly formed dino."
		var id: Variant = entry["id"]
		var hex: Variant = entry["hex"]
		var gear: Variant = entry["gear"]
		if not id is String or not Catalog.TYPES.has(id):
			return "Unknown dino."
		if not hex is Vector2i or not p_terrain.cells.has(hex) or not p_terrain.in_zone(hex, seat) or taken.has(hex) or blocked.has(hex) \
				or not p_terrain.can_stand(hex, Catalog.tags(id)):
			return "A dino is somewhere it can't deploy."
		taken[hex] = true
		if not gear is Dictionary:
			return "Badly formed attachments."
		var weapons := 0
		for item in gear:
			if not item is String or not Gear.ITEMS.has(item) or not gear[item] is int or gear[item] < 1 or gear[item] > Gear.max_tier(item):
				return "Unknown attachment."
			weapons += int(Gear.is_weapon(item))
		if weapons > 1:
			return "A dino can only carry one weapon."
		cost += Catalog.cost(id) + Gear.value(gear)
	return "" if cost <= budget else "That army costs too much."


# Where something dropped on a hex ends up: right there, or beside the lava if it fell in that, so
# that any dino can get to it.
func _out_of_lava(hex: Vector2i) -> Vector2i:
	if terrain.cells[hex] != Terrain.LAVA:
		return hex
	var free := terrain.cells.keys().filter(func(n: Vector2i) -> bool: return terrain.can_stand(n, []) and not obstacles.has(n) and fighter_at(n) == null)
	return free.reduce(func(best: Vector2i, n: Vector2i) -> Vector2i: return n if Hex.distance(n, hex) < Hex.distance(best, hex) else best)


# What a dino could do from a hex for an objective, for the button; "" if nothing. Missions and
# game modes have some.
func interaction(_f: Fighter, _from: Vector2i) -> String:
	return ""


# Hexes a dino can move to, as hex -> movement cost.
func reachable(f: Fighter) -> Dictionary:
	var costs: Dictionary = _explore(f, move_points(f), true)["costs"]
	for hex in costs.keys():
		if fighter_at(hex) != null or obstacles.has(hex) or terrain.cut_off.has(hex):
			costs.erase(hex)
	return costs


func path_to(f: Fighter, hex: Vector2i) -> Array[Vector2i]:
	var came_from: Dictionary = _explore(f, move_points(f), true)["came_from"]
	var path: Array[Vector2i] = [hex]
	while path[0] != f.hex:
		path.push_front(came_from[path[0]])
	return path


# How much further a dino can move in this activation.
func move_points(f: Fighter) -> int:
	return maxi(f.move_total() + f.extra - f.used, 0)


# The best hex to move to when nothing can be attacked this activation: as far as it can
# get along the quickest way to an enemy.
func approach(f: Fighter) -> Vector2i:
	var enemies := foes(f.side)
	return advance(f, func(hex: Vector2i) -> bool: return enemies.any(func(foe: Fighter) -> bool: return can_attack(f, foe, hex)))


# The hex to move to for getting as far as possible along the quickest way to a hex that
# `wanted` returns true for.
func advance(f: Fighter, wanted: Callable) -> Vector2i:
	var options := reachable(f)
	var found := _explore(f, 999, false)
	var goal := f.hex
	var goal_cost := INF
	for hex in found["costs"]:
		if found["costs"][hex] < goal_cost and not terrain.cut_off.has(hex) and wanted.call(hex):
			goal = hex
			goal_cost = found["costs"][hex]
	while goal != f.hex and not options.has(goal):
		goal = found["came_from"][goal]
	return goal


# Whether a dino could attack a target from a hex one way or the other.
func can_attack(f: Fighter, target: Fighter, from: Vector2i) -> bool:
	return can_hit(f, target, from, false) or can_hit(f, target, from, true)


# The same for just its ranged or its melee attack, used already or not.
func can_hit(f: Fighter, target: Fighter, from: Vector2i, ranged: bool) -> bool:
	return target.alive() and target.side != f.side and in_range(f, target, from, ranged) and terrain.can_see(from, target.hex)


# Whether a target is close enough, even if a cliff is in the way.
func in_range(f: Fighter, target: Fighter, from: Vector2i, ranged: bool) -> bool:
	return Hex.distance(from, target.hex) <= _range_to(f, from, target.hex, ranged)


# How many hexes away an attack from one hex can hit something on another. Shots carry further
# from higher up. Teeth and horns don't.
func _range_to(f: Fighter, from: Vector2i, to: Vector2i, ranged: bool) -> int:
	if "unarmed" in f.tags or ranged and f.shot_range == 0:
		return 0
	return f.shot_range + terrain.range_bonus(from, to) if ranged else f.reach


# Every hex a dino could attack from where it is, if an enemy were there.
func range_hexes(f: Fighter, ranged: bool) -> Array:
	return terrain.cells.keys().filter(func(hex: Vector2i) -> bool:
		return hex != f.hex and Hex.distance(f.hex, hex) <= _range_to(f, f.hex, hex, ranged) and terrain.can_see(f.hex, hex))


func targets(f: Fighter, from: Vector2i, ranged: bool) -> Array[Fighter]:
	return fighters.filter(func(o: Fighter) -> bool: return can_hit(f, o, from, ranged))


# Whether an enemy is right next to a hex, which spoils a dino's aim.
func is_crowded(f: Fighter, from: Vector2i) -> bool:
	return fighters.any(func(o: Fighter) -> bool:
		return o.alive() and o.side != f.side and not "unarmed" in o.tags and Hex.distance(from, o.hex) == 1)


# A dino's enemies caught in a blast around a hex.
func in_blast(f: Fighter, centre: Vector2i) -> Array[Fighter]:
	return fighters.filter(func(o: Fighter) -> bool:
		return o.alive() and o.side != f.side and Hex.distance(centre, o.hex) <= BLAST_RADIUS)


# Whether a dino could use its bomb from a hex.
func can_bomb(f: Fighter, from: Vector2i) -> bool:
	return f.armed and not in_blast(f, from).is_empty()


# Whether using its bomb kills it.
func is_kamikaze(f: Fighter) -> bool:
	return not "flying" in f.tags


# --- Abilities; see Ability for what each kind of dino has.

# Why a dino can't use its ability from where it is, or "". Pass a target for aimed ones.
func ability_problem(f: Fighter, target := -1) -> String:
	if f.rest > 0:
		return "%s has to rest until %s." % [f.display_name, "next turn" if f.rest == 1 else "the turn after next"]
	match f.action():
		"":
			return "%s can't do that." % f.display_name
		"devour":
			if bodies(f.hex).is_empty():
				return "There is no body beside %s." % f.display_name
			if f.hp >= f.max_hp:
				return "%s isn't hurt." % f.display_name
		"song":
			if singable(f, f.hex).is_empty():
				return "No friend in reach needs it."
		"pounce":
			if pounce_hex(f, fighters[target], f.hex) == NOWHERE:
				return "%s can't pounce on that." % f.display_name
		"spit":
			if not can_spit(f, fighters[target], f.hex):
				return "That target is out of reach."
	return ""


# Whether there is any way to use its ability now.
func can_use_ability(f: Fighter) -> bool:
	if f.action() == "" or f.rest > 0 or is_spent(f, f.action()):
		return false
	return not ability_targets(f).is_empty() if Ability.TYPES[f.type_id].has("aimed") else ability_problem(f) == ""


# Who an aimed ability could be used on.
func ability_targets(f: Fighter) -> Array[Fighter]:
	return fighters.filter(func(o: Fighter) -> bool: return ability_problem(f, o.index) == "")


# The dead beside a hex, or on it, that nobody has eaten yet. Kamikazes leave nothing to eat.
func bodies(from: Vector2i) -> Array[Fighter]:
	return fighters.filter(func(o: Fighter) -> bool:
		return not o.alive() and not o.eaten and not "unarmed" in o.tags and Hex.distance(from, o.hex) <= 1)


# Whether a dino could make a meal of something from a hex.
func can_devour(f: Fighter, from: Vector2i) -> bool:
	return f.value("devour") > 0 and f.hp < f.max_hp and not bodies(from).is_empty()


# Dinos of a side within a dino's reach of a hex, other than itself. Sound carries over cliffs.
func in_reach(f: Fighter, from: Vector2i, p_side: int) -> Array[Fighter]:
	return living(p_side).filter(func(o: Fighter) -> bool: return o != f and Hex.distance(from, o.hex) <= f.value("reach"))


# The friends a song from a hex would help.
func singable(f: Fighter, from: Vector2i) -> Array[Fighter]:
	return in_reach(f, from, f.side).filter(func(o: Fighter) -> bool: return o.hp < o.max_hp or (f.value("calm") > 0 and o.is_shaken()))


func can_spit(f: Fighter, target: Fighter, from: Vector2i) -> bool:
	return target.alive() and target.side != f.side and Hex.distance(from, target.hex) <= f.value("reach") and terrain.can_see(from, target.hex)


# Everyone blinded by spitting at a target.
func spat_on(f: Fighter, target: Fighter) -> Array[Fighter]:
	return fighters.filter(func(o: Fighter) -> bool:
		return o == target or (f.value("spread") > 0 and o.alive() and o.side != f.side and Hex.distance(o.hex, target.hex) == 1))


# Where a dino would land beside a target it pounced on from a hex: as near as it can.
func pounce_hex(f: Fighter, target: Fighter, from: Vector2i) -> Vector2i:
	var best := NOWHERE
	if not target.alive() or target.side == f.side or Hex.distance(from, target.hex) <= 1:
		return best
	for hex in Hex.neighbours(target.hex):
		var closer := best == NOWHERE or Hex.distance(from, hex) < Hex.distance(from, best)
		if closer and Hex.distance(from, hex) <= f.value("leap") and terrain.can_stand(hex, f.tags) and not obstacles.has(hex) and fighter_at(hex) == null:
			best = hex
	return best


# The other enemies a tail would catch, attacking a target from a hex: those next to both.
func swept(f: Fighter, target: Fighter, from: Vector2i) -> Array[Fighter]:
	if f.value("sweep") == 0 or Hex.distance(from, target.hex) != 1:
		return []
	return foes(f.side).filter(func(o: Fighter) -> bool:
		return o != target and Hex.distance(from, o.hex) == 1 and Hex.distance(o.hex, target.hex) == 1)


# The damage of an attack from a hex, having moved so far to get there.
func strength(f: Fighter, from: Vector2i, moved: int, ranged := false) -> float:
	var extra := 0 if ranged else f.value("dive") * moved
	if terrain.cells[from] == Terrain.WATER:
		extra += f.value("ambush")
	return f.damage(ranged) * (1.0 + extra / 100.0)


# How much more an attack does because of who is fighting whom, as a multiple.
func edge_share(f: Fighter, target: Fighter, ranged: bool) -> float:
	if ranged:
		return 1.0
	if "titan" in f.tags and "plated" in target.tags:
		return 1.0 + CRUSH
	if "swarm" in f.tags and "titan" in target.tags:
		return 1.0 + SWARM * living(f.side).filter(func(o: Fighter) -> bool:
			return o != f and "swarm" in o.tags and Hex.distance(o.hex, target.hex) == 1).size()
	return 1.0


# Whether bristling helps a dino against an attack. Titans go straight through the spikes.
func is_braced(f: Fighter, target: Fighter, ranged: bool) -> bool:
	return target.bristling and not ranged and not "titan" in f.tags


# The share of an attack's damage that gets through bristling.
func bristle_share(f: Fighter, target: Fighter, ranged: bool) -> float:
	return BRISTLE_DAMAGE if is_braced(f, target, ranged) else 1.0


# The share of an attack's damage that comes back at the attacker.
func thorns(f: Fighter, target: Fighter, ranged: bool, hit: bool) -> float:
	var most := SPIKED_HIDE if "swarm" in f.tags and "plated" in target.tags and not ranged else 0.0
	if is_braced(f, target, ranged):
		most = maxf(most, target.value("spikes") / 100.0 if hit else BRISTLE_REFLECT)
	return most


# The share of an attack's damage that its target feels, for all reasons to do with the two of
# them. The attack is from where the dino is, unless another hex is given.
func felt_share(f: Fighter, target: Fighter, ranged: bool, from := NOWHERE) -> float:
	var share := edge_share(f, target, ranged) * bristle_share(f, target, ranged)
	for boost in boosts(f, target, ranged, from):
		share *= 1.0 + boost[1] / 100.0
	return share


# What the attacker's upgrades add to an attack's damage, as [name, percentage] pairs.
func boosts(f: Fighter, target: Fighter, ranged: bool, from := NOWHERE) -> Array:
	var out := []
	if "high_ground" in f.perks and ranged and terrain.range_bonus(f.hex if from == NOWHERE else from, target.hex) > 0:
		out.append([Tech.TYPES["high_ground"]["name"], Tech.NUMBERS["high_ground"]])
	if "frenzy" in f.perks and target.hounded > 0:
		out.append([Tech.TYPES["frenzy"]["name"], Tech.NUMBERS["frenzy"] * target.hounded])
	return out


# The share of any damage that a dino's own upgrades let through.
func shrug_share(o: Fighter) -> float:
	return Tech.NUMBERS["reactive"] if o.plates else 1.0


# Those who share the damage a dino takes: others in a shield line right beside it.
func line_of(o: Fighter) -> Array[Fighter]:
	if not "shield_line" in o.perks:
		return []
	return living(o.side).filter(func(mate: Fighter) -> bool: return mate != o and "shield_line" in mate.perks and Hex.distance(mate.hex, o.hex) == 1)


# Whether a plated dino's roar takes an enemy's mind off who it is attacking from a hex.
func _is_challenged(f: Fighter, target: Fighter, from: Vector2i) -> bool:
	var roars := func(o: Fighter) -> bool: return "roar" in o.perks and Hex.distance(o.hex, from) == 1
	return not roars.call(target) and foes(f.side).any(roars)


# The most of an ability that anyone in a group next to a hex has, other than one.
func _beside(hex: Vector2i, group: Array[Fighter], key: String, except: Fighter) -> int:
	var most := 0
	for o in group:
		if o != except and Hex.distance(o.hex, hex) == 1:
			most = maxi(most, o.value(key))
	return most


func _sing(f: Fighter, events: Array[Dictionary]) -> void:
	f.rest = Ability.REST
	var healed := []
	for o in singable(f, f.hex):
		healed.append([o.index, _heal(o, f.value("heal"))])
		if f.value("calm") > 0:
			o.stunned = false
			o.slowed = false
			o.blinded = 0
			o.scared = false
	events.append({"type": "healed", "unit": f.index, "healed": healed})


# Returns how much flesh it got back.
func _heal(f: Fighter, amount: float) -> float:
	var before := f.hp
	f.hp = minf(f.hp + amount, f.max_hp)
	return f.hp - before


func _pounce(f: Fighter, target: Fighter, events: Array[Dictionary]) -> void:
	f.rest = Ability.REST
	var landing := pounce_hex(f, target, f.hex)
	events.append({"type": "pounced", "unit": f.index, "path": [f.hex, landing]})
	f.hex = landing
	for w in _watchers(f):
		_fire_on(w, f, events)
		if not f.alive():
			return
	_attack(f, target, false, events)


func _spit(f: Fighter, target: Fighter, events: Array[Dictionary]) -> void:
	var caught := spat_on(f, target)
	for o in caught:
		o.blinded = maxi(o.blinded, f.value("blind"))
	events.append({"type": "spat", "unit": f.index, "target": target.index, "caught": caught.map(func(o: Fighter) -> int: return o.index)})


# Chance to hit, as a percentage.
func hit_chance(f: Fighter, target: Fighter, from: Vector2i, ranged := false) -> int:
	var total := 0
	for factor in hit_factors(f, target, from, ranged):
		total += factor[1]
	return clampi(total, MIN_CHANCE, MAX_CHANCE)


# What makes up the chance to hit, as [name, percentage] pairs.
func hit_factors(f: Fighter, target: Fighter, from: Vector2i, ranged := false) -> Array:
	var factors := [
		["Accuracy", f.aim(ranged)],
		["Distance", -DISTANCE_PENALTY * (Hex.distance(from, target.hex) - 1)],
		["Higher ground", height_bonus(from, target.hex)],
		["Evasion", -target.evasion],
	]
	if ranged and is_crowded(f, from):
		factors.append(["Enemy up close", -CROWDED])
	if terrain.cells[target.hex] == Terrain.TREES and not "flying" in target.tags:
		factors.append(["Trees", -TREE_COVER])
	if "pack" in f.tags:
		factors.append(["Pack tactics", f.value("pack") * pack_size(f, target)])
	if is_braced(f, target, ranged):
		factors.append(["Bristling", -BRISTLE_COVER])
	factors.append(["Blinded", -f.blinded])
	factors.append(["Underfoot", -_beside(from, foes(f.side), "distract", null)])
	factors.append(["Shield wall", -_beside(target.hex, living(target.side), "guard", target)])
	if _is_challenged(f, target, from):
		factors.append(["Challenge roar", -Tech.NUMBERS["roar"]])
	if target.elusive:
		factors.append(["Hit and run", -Tech.NUMBERS["elusive"]])
	if f.scared:
		factors.append(["Frightened", -Tech.NUMBERS["apex"]])
	if target.marked and not ranged and "marked" in f.perks:
		factors.append(["Marked", Tech.NUMBERS["marked"]])
	return factors.filter(func(factor: Array) -> bool: return factor[1] != 0)


# How much more likely an attack is to hit for coming from higher up, in percent.
func height_bonus(from: Vector2i, to: Vector2i) -> int:
	return HEIGHT_BONUS * (int(terrain.heights[from] - terrain.heights[to] >= HIGH_GROUND) + terrain.range_bonus(from, to))


# How many of a dino's pack are next to a target, not counting itself.
func pack_size(f: Fighter, target: Fighter) -> int:
	return living(f.side).filter(func(o: Fighter) -> bool:
		return o != f and "pack" in o.tags and Hex.distance(o.hex, target.hex) == 1).size()


# A tail sweep is one roll, which each dino in its way compares with its own chance.
func _attack(f: Fighter, target: Fighter, ranged: bool, events: Array[Dictionary]) -> void:
	var others: Array[Fighter] = []
	if not ranged:
		others = swept(f, target, f.hex)
	var chances := others.map(func(o: Fighter) -> int: return hit_chance(f, o, f.hex))
	var power := strength(f, f.hex, f.used, ranged)
	var vs := f.vs(ranged)
	var chance := hit_chance(f, target, f.hex, ranged)
	# Rolls 1 to 100; equal to or under the chance hits.
	var roll: int = roller.call() if roller.is_valid() else _rng.randi_range(1, 100)
	var event := {"type": "attacked", "unit": f.index, "target": target.index, "ranged": ranged, "chance": chance,
			"roll": roll, "hit": roll <= chance, "damage": 0.0, "stunned": false, "killed": false, "splash": [],
			"missed": [], "reflected": 0.0, "fell": false}
	if not ranged and "marked" in f.perks:
		for o in others + [target]:
			o.marked = false
	if event["hit"]:
		_land(event, _harm(target, power * felt_share(f, target, ranged), vs))
		if "frenzy" in f.perks:
			target.hounded += 1
		if "marked" in f.perks and ranged:
			target.marked = target.alive()
		if f.charging and not ranged:
			f.charging = false
			event["stunned"] = target.alive()
			# Lose this turn's activation, or the next one if it has already acted.
			if target.ready:
				target.ready = false
			else:
				target.stunned = true
		if ranged and f.splash > 0.0:
			_land(event, _hurt(in_blast(f, target.hex).filter(func(o: Fighter) -> bool: return o != target), power * f.splash, vs))
	for i in others.size():
		if roll <= chances[i]:
			_land(event, _hurt([others[i]], power * felt_share(f, others[i], false), vs))
		else:
			event["missed"].append(others[i].index)
	# A line can share out enough of the rest to finish it.
	event["stunned"] = event["stunned"] and target.alive()
	if f.value("slow") > 0 and not ranged and Hex.distance(f.hex, target.hex) == 1:
		for o in others + [target]:
			o.slowed = o.slowed or (o.alive() and roll <= (chance if o == target else chances[others.find(o)]))
	if f.value("recharge") > 0 and (event["killed"] or event["splash"].any(func(hit: Array) -> bool: return hit[2])):
		f.charging = true
	var back := thorns(f, target, ranged, event["hit"])
	if back > 0.0:
		event["reflected"] = f.take_damage(power * back, BOMB_LAYERS)
		event["fell"] = not f.alive()
	events.append(event)
	_after_kills(f, [[target.index, 0.0, event["killed"]]] + event["splash"], events)


# Add who was hurt to what an attack did, the target apart from the rest.
func _land(event: Dictionary, hits: Array) -> void:
	for hit in hits:
		if hit[0] == event["target"]:
			event["damage"] += hit[1]
			event["killed"] = event["killed"] or hit[2]
		else:
			_tally(event["splash"], [hit])


# Set off a dino's bomb. There is no roll.
func _bomb(f: Fighter, events: Array[Dictionary]) -> void:
	f.armed = false
	var hits := _hurt(in_blast(f, f.hex), f.bomb, BOMB_LAYERS)
	if is_kamikaze(f):
		f.hp = 0.0
		f.shield = 0.0
		f.armour = 0.0
		f.eaten = true
	events.append({"type": "bombed", "unit": f.index, "hits": hits, "lost": not f.alive()})
	_after_kills(f, hits, events)


# Damage several dinos. Returns [index, damage, killed] for each that was hurt.
func _hurt(caught: Array, amount: float, vs: Dictionary) -> Array:
	var hits := []
	for o: Fighter in caught:
		# Sharing an earlier one's damage may have killed it.
		if o.alive():
			_tally(hits, _harm(o, amount, vs))
	return hits


# Damage one dino, less what its upgrades do about it. Returns [index, damage, killed] for it and
# for any that shared the damage.
func _harm(o: Fighter, amount: float, vs: Dictionary) -> Array:
	amount *= shrug_share(o)
	o.plates = false
	var together := [o] + line_of(o)
	return together.map(func(each: Fighter) -> Array:
		var lost := each.take_damage(amount / together.size(), vs)
		return [each.index, lost, not each.alive()])


# Add some hits to a list of them, with one entry for each dino.
func _tally(hits: Array, more: Array) -> void:
	for hit in more:
		var before := hits.filter(func(one: Array) -> bool: return one[0] == hit[0])
		if before.is_empty():
			hits.append(hit)
		else:
			before[0][1] += hit[1]
			before[0][2] = before[0][2] or hit[2]


# Whether there is anything a dino could still do from where it is.
func _can_act(f: Fighter) -> bool:
	return can_use_ability(f) or not f.acted and can_bomb(f, f.hex) \
			or not f.struck and not targets(f, f.hex, false).is_empty() or not f.shot and not targets(f, f.hex, true).is_empty()


# Who has won so far, or PLAYING.
func _result() -> int:
	var left := {}
	for f in fighters:
		if f.alive():
			left[f.side] = true
	# A bomb can take the last of everybody.
	return DRAW if left.is_empty() else left.keys()[0] if left.size() == 1 else PLAYING


func _finish(f: Fighter, events: Array[Dictionary]) -> void:
	f.watching = "overwatch" in f.perks and f.shot_range > 0 and not f.shot
	f.elusive = "hit_and_run" in f.perks and f.acted and not foes(f.side).any(func(o: Fighter) -> bool: return Hex.distance(o.hex, f.hex) == 1)
	f.scared = false
	f.extra = 0
	f.ready = false
	f.used = 0
	f.shot = false
	f.struck = false
	f.slowed = false
	f.blinded = 0
	active = -1
	_last[side] = player
	winner = _result()
	if winner != PLAYING:
		events.append({"type": "over", "winner": winner})
		return
	_go_on(events)


# Work out who is next.
func _go_on(events: Array[Dictionary]) -> void:
	# The turn lasts until every side has been round once.
	if not range(sides).any(func(i: int) -> bool: return _has_ready(i) and not _lapped[i]):
		_new_turn(events)
		return
	for k in range(1, sides + 1):
		var i := (side + k) % sides
		if cycles[i] and not _has_ready(i) and not living(i).is_empty():
			_lapped[i] = true
			_refresh(i)
		# They may all have been stunned.
		if _has_ready(i):
			_hand_to(i)
			return


# The first side from one on, going round, with a dino to activate; or -1.
func _next_side(from: int) -> int:
	for k in sides:
		if _has_ready((from + k) % sides):
			return (from + k) % sides
	return -1


# Give a side its go. Its players take turns, missing out any with nothing left to activate.
func _hand_to(p_side: int) -> void:
	side = p_side
	var waiting := living(side).filter(func(f: Fighter) -> bool: return f.ready)
	var owners := {}
	for f in living(side):
		# Anyone can take a dino that is nobody's.
		if f.owner != Fighter.ANYONE and waiting.any(func(o: Fighter) -> bool: return o.owner in [f.owner, Fighter.ANYONE]):
			owners[f.owner] = true
	player = Fighter.ANYONE
	for k in range(1, MAX_PLAYERS + 1):
		if owners.has((_last[side] + k) % MAX_PLAYERS):
			player = (_last[side] + k) % MAX_PLAYERS
			return


# Get a side's dinos ready to be activated again.
func _refresh(p_side: int) -> void:
	for f in fighters:
		if f.side == p_side:
			f.ready = f.alive() and not f.stunned
			f.stunned = false
			f.rest = maxi(f.rest - 1, 0)


func _new_turn(events: Array[Dictionary]) -> void:
	if turn >= MAX_TURNS:
		winner = DRAW
		events.append({"type": "over", "winner": winner})
		return
	turn += 1
	for f in fighters:
		f.hounded = 0
		f.trampled = false
	if turn > 1:
		_first_side = (_first_side + 1) % sides
		while living(_first_side).is_empty():
			_first_side = (_first_side + 1) % sides
	# A side part-way round again carries on from there, and the sides keep taking turns.
	var part_way := range(sides).filter(func(i: int) -> bool: return _lapped[i] and _has_ready(i))
	if not part_way.is_empty():
		_first_side = (side + 1) % sides
	for i in sides:
		if not i in part_way:
			_refresh(i)
	_lapped.fill(false)
	var next := _next_side(_first_side)
	if next != -1:
		_hand_to(next)
	events.append({"type": "turn", "turn": turn})
	for f in fighters:
		if f.alive() and f.hp < f.max_hp and f.value("soak") > 0 and terrain.cells[f.hex] == Terrain.WATER:
			events.append({"type": "healed", "unit": f.index, "healed": [[f.index, _heal(f, f.value("soak"))]]})
	if next == -1:
		_new_turn(events)


func _has_ready(p_side: int) -> bool:
	return living(p_side).any(func(f: Fighter) -> bool: return f.ready)


# Spread out from a dino, cheapest hexes first. Returns {costs, came_from}. Other dinos
# block the way when `blocked` is set, except for flyers, a pack dino on a hit and run, and those a
# titan can trample.
func _explore(f: Fighter, budget: int, blocked: bool) -> Dictionary:
	var walls := obstacles.duplicate() if blocked else {}
	if blocked and not "flying" in f.tags and not ("hit_and_run" in f.perks and f.acted):
		for o in fighters:
			if o.alive() and o != f and not _is_underfoot(f, o):
				walls[o.hex] = true
	var costs := {f.hex: 0}
	var came_from := {}
	# Hexes to visit, grouped by travel cost.
	var frontier := [[f.hex]]
	var spent := 0
	while spent < frontier.size():
		for hex: Vector2i in frontier[spent]:
			if costs[hex] != spent:
				continue
			for n in Hex.neighbours(hex):
				if walls.has(n) or not terrain.can_step(hex, n, f.tags):
					continue
				var cost := spent + terrain.move_cost(n, f.tags)
				if cost > budget or cost >= costs.get(n, INF):
					continue
				costs[n] = cost
				came_from[n] = hex
				while frontier.size() <= cost:
					frontier.append([])
				frontier[cost].append(n)
		spent += 1
	return {"costs": costs, "came_from": came_from}
