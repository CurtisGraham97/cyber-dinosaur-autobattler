class_name Skirmish
extends Match
# An online battle in one of the game modes, for any number of sides. Wiping everyone else out
# always wins. Each player's starting place has a seat number; see HostGame.seats.
#
# On top of what Match does, there is a command for what is worked from the next hex:
#   {"type": "interact", "unit": int}
# and the event {"type": "news", "text": String, "hex": Vector2i}, as in a Mission.

const DEATHMATCH := "deathmatch"
# "goal" and "how" are shown in the lobby and the battle.
const MODES := {
	"deathmatch": {
		"name": "Deathmatch", "goal": "Be the last side standing.", "how": "There is nothing to do but fight.",
	},
	"uplink": {
		"name": "Uplink", "goal": "Hold the uplinks to score points.",
		"how": "Stand on an uplink to take it. It stays yours until an enemy stands there, and scores a point every turn.",
	},
	"egg": {
		"name": "Capture the egg", "goal": "Steal an enemy egg and bring it to your nest.",
		"how": "Move next to an egg to pick it up. The carrier is slowed, and drops the egg if it falls. Touch your own dropped egg to send it home.",
	},
	"sabotage": {
		"name": "Sabotage", "goal": "Blow up the enemy's reactors and protect your own.",
		"how": "Move next to an enemy reactor to plant a charge. It goes off at the end of the next turn, unless one of theirs gets there to defuse it. A side with no reactors left is out.",
	},
}
const NOBODY := -1
const CARRY_MOVE := 4
const HOME_RADIUS := 2  # How near to a nest an egg has to be brought.
# Points to win for each uplink on the map: about what half of them score in seven turns.
const UPLINK_POINTS := 3.34
const FUSE := 2  # The turn a charge is planted in, and the one after.
# Where reactors go. Between two players, as (columns from the end, rows from the middle) on a map
# of the usual size; with more, how many metres either side of the starting place.
const REACTOR_PLACE := Vector2(5, 7)
const REACTOR_APART := 3.0 * Hex.WIDTH
const UPLINK_REACH := 0.55  # How far out the outer uplinks are, as a share of the way to an army.
const MAX_SHIFT := 4.0 * Hex.WIDTH  # The furthest anything is moved to find good ground.

var mode := DEATHMATCH
# Uplinks, nests or reactors, and whose each is. Nests and reactors are in order of the seats.
var sites: Array[Vector2i] = []
var owners: Array[int] = []
# For each site: which side holds an uplink, and whether a reactor has been blown up.
var holders: Array[int] = []
var blown: Array[bool] = []
# For each reactor: at the end of how many turns the charge on it goes off, or 0 without one.
var fuses: Array[int] = []
# For each nest: where its egg is, which dino carries it or -1, and whether it is out of the
# battle along with its side.
var eggs: Array[Vector2i] = []
var carriers: Array[int] = []
var lost: Array[bool] = []
# What each side has scored, and how many it takes.
var points: Array[int] = []
var points_goal := 0


func _init(p_terrain: Terrain, p_mode := DEATHMATCH, p_teams := [0, 1], p_sites := []) -> void:
	super(p_terrain, 0, p_teams.max() + 1)
	mode = p_mode
	sites.assign(p_sites)
	owners.assign(owners_for(mode, p_teams))
	eggs.assign(p_sites)
	for i in sites.size():
		holders.append(NOBODY)
		blown.append(false)
		fuses.append(0)
		carriers.append(-1)
		lost.append(false)
	points.resize(sides)
	points_goal = roundi(UPLINK_POINTS * sites.size())
	_block()


# --- Laying it out

# Which side each site of a mode belongs to, so also how many there are.
static func owners_for(p_mode: String, p_teams: Array) -> Array:
	var seats := HostGame.seats(p_teams)
	var out := []
	match p_mode:
		"uplink":
			out.resize(3 if p_teams.size() == 2 else p_teams.size() + 1)
			out.fill(NOBODY)
		"egg", "sabotage":
			for seat in seats.size():
				var team: int = p_teams[seats.find(seat)]
				# Someone on their own has two reactors, so that one raid can't end it.
				for k in 2 if p_mode == "sabotage" and p_teams.count(team) == 1 else 1:
					out.append(team)
	return out


# Where a mode's sites go on a map that this computer generated, as fair as the map is. Empty if
# there is no good place for them.
static func plan(land: Terrain, p_mode: String, p_teams: Array) -> Array:
	match p_mode:
		"uplink":
			return _plan_uplinks(land)
		"egg":
			return range(land.players).map(land.home)
		"sabotage":
			return _plan_reactors(land, p_teams)
	return []


static func _plan_uplinks(land: Terrain) -> Array:
	var centre := land.middle()
	if not land.is_open(centre):
		return []
	if land.players > 2:
		var out := Hex.center(land.home(0)) - Hex.center(centre)
		var ring := _spot(land, Hex.center(centre) + out * UPLINK_REACH)
		return [] if ring.is_empty() else [centre] + ring
	# One in each lane, exactly half-way.
	var found := [centre]
	for lane: int in [0, 2]:
		var fair := land.lanes.keys().filter(func(hex: Vector2i) -> bool:
			return land.lanes[hex] == lane and Terrain.mirror(hex, land.size) == hex and land.is_open(hex) and _room(hex, land) >= 4)
		if fair.is_empty():
			return []
		fair.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return absi(absi(a.y - centre.y) - 8) < absi(absi(b.y - centre.y) - 8))
		found.append(fair[0])
	return found


static func _plan_reactors(land: Terrain, p_teams: Array) -> Array:
	var home := Hex.center(land.home(0))
	var single := _spot(land, home)
	var pair := []
	for way: int in [-1, 1]:
		var wanted := home + (home - Hex.center(land.middle())).normalized().orthogonal() * REACTOR_APART * way
		if land.players == 2:
			var share := float(land.size) / Terrain.COLS
			wanted = Hex.center(Vector2i(roundi(REACTOR_PLACE.x * share), land.middle().y + roundi(REACTOR_PLACE.y * share) * way))
		pair.append(_spot(land, wanted))
	if single.is_empty() or [] in pair:
		return []
	var seats := HostGame.seats(p_teams)
	var out := []
	for seat in seats.size():
		if p_teams.count(p_teams[seats.find(seat)]) == 1:
			out.append_array([pair[0][seat], pair[1][seat]])
		else:
			out.append(single[seat])
	return out


# The good ground nearest to a point near the first army, and the same place for every other army.
static func _spot(land: Terrain, wanted: Vector2) -> Array:
	var best := []
	var best_score := INF
	for hex: Vector2i in land.cells:
		var away := Hex.center(hex).distance_to(wanted)
		if away > MAX_SHIFT or away >= best_score:
			continue
		var twins := [hex, Terrain.mirror(hex, land.size)] if land.players == 2 else land.images(hex)
		if not twins.all(func(twin: Vector2i) -> bool: return land.cells.has(twin) and land.is_open(twin)):
			continue
		var score: float = away + (6 - twins.map(_room.bind(land)).min()) * 2.0
		if score < best_score:
			best_score = score
			best = twins
	return best


# How many hexes a big dino can come from.
static func _room(hex: Vector2i, land: Terrain) -> int:
	return Hex.neighbours(hex).filter(func(n: Vector2i) -> bool: return land.cells.has(n) and land.is_open(n) and land.can_step(n, hex, [])).size()


# Whether the host's choices make sense for a map.
static func is_setup(p_mode: String, p_teams: Array, p_sites: Array, land: Terrain) -> bool:
	if not MODES.has(p_mode) or p_sites.size() != owners_for(p_mode, p_teams).size():
		return false
	for i in p_sites.size():
		if not p_sites[i] is Vector2i or not land.cells.has(p_sites[i]) or p_sites.find(p_sites[i]) != i:
			return false
	return true


# Nobody can stand on nests, reactors or an egg that is lying about.
func _block() -> void:
	obstacles = {}
	if mode in ["egg", "sabotage"]:
		for hex in sites:
			obstacles[hex] = true
	if mode == "egg":
		for i in eggs.size():
			if carriers[i] == -1 and not lost[i]:
				obstacles[eggs[i]] = true


# --- Sending to guests

func to_state() -> Dictionary:
	var state := super()
	state["holders"] = holders.duplicate()
	state["blown"] = blown.duplicate()
	state["fuses"] = fuses.duplicate()
	state["eggs"] = eggs.duplicate()
	state["carriers"] = carriers.duplicate()
	state["lost"] = lost.duplicate()
	state["points"] = points.duplicate()
	return state


func load_state(state: Dictionary) -> bool:
	var is_yes_no := func(b: Variant) -> bool: return b is bool
	var checks := {
		"holders": func(n: Variant) -> bool: return n is int and n >= NOBODY and n < sides,
		"blown": is_yes_no,
		"fuses": func(n: Variant) -> bool: return n is int and n >= 0 and n <= FUSE,
		"eggs": func(hex: Variant) -> bool: return hex is Vector2i and terrain.cells.has(hex),
		"carriers": func(n: Variant) -> bool: return n is int and n >= -1 and n < fighters.size(),
		"lost": is_yes_no,
		"points": func(n: Variant) -> bool: return n is int and n >= 0 and n < 1000,
	}
	for key: String in checks:
		var list: Variant = state.get(key)
		if not list is Array or list.size() != (sides if key == "points" else sites.size()) or not list.all(checks[key]):
			return false
	if not super(state):
		return false
	for key: String in checks:
		get(key).assign(state[key])
	_block()
	return true


# --- Rules

func check(command: Dictionary, p_side: int) -> String:
	if not is_same(command.get("type"), "interact"):
		return super(command, p_side)
	# The same conditions as ending the activation, plus having something to do.
	var problem := super({"type": "end", "unit": command.get("unit")}, p_side)
	if problem != "":
		return problem
	var f := fighters[command["unit"]]
	if f.acted:
		return "%s has used its action. It can only move." % f.display_name
	return "" if interaction(f, f.hex) != "" else "There is nothing to do here."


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
	_update(events)
	return events


func withdraw(leaver: int, heir: int) -> Array[Dictionary]:
	var events := super(leaver, heir)
	_update(events)
	return events


func interaction(f: Fighter, from: Vector2i) -> String:
	if mode == "sabotage":
		var i := _reactor_near(f.side, from)
		if i != -1:
			return "Defuse charge" if owners[i] == f.side else "Plant charge"
	if mode == "egg":
		var i := _egg_near(f, from)
		if i != -1:
			return "Return egg" if owners[i] == f.side else "Steal egg" if eggs[i] == sites[i] else "Pick up egg"
	return ""


# A reactor that a side could do something with from a hex: plant a charge on it, or if it is
# their own, get rid of one.
func _reactor_near(p_side: int, hex: Vector2i) -> int:
	for i in sites.size():
		if not blown[i] and (fuses[i] > 0) == (owners[i] == p_side) and not living(owners[i]).is_empty() and Hex.distance(hex, sites[i]) <= 1:
			return i
	return -1


# An egg that a dino could do something with from a hex. An enemy's comes first.
func _egg_near(f: Fighter, from: Vector2i) -> int:
	var own := -1
	for i in eggs.size():
		if carriers[i] != -1 or lost[i] or Hex.distance(from, eggs[i]) > 1:
			continue
		if owners[i] != f.side and not f.index in carriers:
			return i
		if owners[i] == f.side and eggs[i] != sites[i]:
			own = i
	return own


func _interact(f: Fighter, events: Array[Dictionary]) -> void:
	if mode == "sabotage":
		var i := _reactor_near(f.side, f.hex)
		var planting := owners[i] != f.side
		fuses[i] = FUSE if planting else 0
		_tell(events, ("Charge on a %s reactor!" if planting else "%s defuses the charge") % side_name(owners[i]), sites[i])
		return
	var i := _egg_near(f, f.hex)
	if owners[i] == f.side:
		_tell(events, "%s egg returned" % side_name(f.side), eggs[i])
		eggs[i] = sites[i]
	else:
		carriers[i] = f.index
		eggs[i] = f.hex
		_tell(events, "%s has the %s egg!" % [f.display_name, side_name(owners[i]).to_lower()], f.hex)
	_block()


# The end of a turn, when charges go off.
func _burn_fuses(events: Array[Dictionary]) -> void:
	for i in sites.size():
		if fuses[i] == 0:
			continue
		fuses[i] -= 1
		if fuses[i] == 0:
			blown[i] = true
			_tell(events, "%s reactor destroyed!" % side_name(owners[i]), sites[i])
	if _result() == PLAYING:
		for i in sides:
			if not _has_power(i) and not living(i).is_empty():
				_shut_down(i, events)


# A side has lost its last reactor, and others are still fighting.
func _shut_down(p_side: int, events: Array[Dictionary]) -> void:
	var gone := {}
	for f in living(p_side):
		f.hp = 0.0
		f.shield = 0.0
		f.armour = 0.0
		f.eaten = true
		gone[f.owner] = gone.get(f.owner, []) + [f.index]
	for owner: int in gone:
		events.append({"type": "withdrew", "player": owner, "heir": -1, "units": gone[owner]})


static func _tell(events: Array[Dictionary], text: String, hex: Vector2i) -> void:
	events.append({"type": "news", "text": text, "hex": hex})


static func side_name(p_side: int) -> String:
	return Unit.SIDE_NAMES[p_side]


func _has_power(p_side: int) -> bool:
	return range(sites.size()).any(func(i: int) -> bool: return owners[i] == p_side and not blown[i])


# Keep the objectives up to date with where everyone is.
func _update(events: Array[Dictionary]) -> void:
	if mode == "uplink":
		for i in sites.size():
			var f := fighter_at(sites[i])
			if f != null and f.side != holders[i]:
				holders[i] = f.side
				_tell(events, "%s takes an uplink" % side_name(f.side), sites[i])
			elif holders[i] != NOBODY and living(holders[i]).is_empty():
				holders[i] = NOBODY
	elif mode == "egg":
		for i in eggs.size():
			if carriers[i] != -1:
				var f := fighters[carriers[i]]
				eggs[i] = f.hex
				if not f.alive():
					carriers[i] = -1
					eggs[i] = _out_of_lava(f.hex)
					_tell(events, "The %s egg was dropped!" % side_name(owners[i]).to_lower(), eggs[i])
				elif winner == f.side and _is_home(f):
					_tell(events, "%s brings an egg home!" % f.display_name, f.hex)
			# There is no robbing those who are already out.
			if carriers[i] == -1 and living(owners[i]).is_empty():
				lost[i] = true
		_block()


# Whether a dino is beside one of its side's nests.
func _is_home(f: Fighter) -> bool:
	return range(sites.size()).any(func(i: int) -> bool: return owners[i] == f.side and Hex.distance(f.hex, sites[i]) <= HOME_RADIUS)


# An egg is too much to leap with.
func pounce_hex(f: Fighter, target: Fighter, from: Vector2i) -> Vector2i:
	return NOWHERE if f.index in carriers else super(f, target, from)


func move_points(f: Fighter) -> int:
	return clampi(CARRY_MOVE - f.used, 0, super(f)) if f.index in carriers else super(f)


func _can_act(f: Fighter) -> bool:
	return super(f) or not f.acted and interaction(f, f.hex) != ""


func _result() -> int:
	var standing := super()
	if standing != PLAYING:
		return standing
	match mode:
		"uplink":
			var ahead := leader()
			if ahead != DRAW and points[ahead] >= points_goal:
				return ahead
		"egg":
			for i in carriers:
				if i != -1 and fighters[i].alive() and _is_home(fighters[i]):
					return fighters[i].side
		"sabotage":
			var powered := range(sides).filter(func(i: int) -> bool: return _has_power(i) and not living(i).is_empty())
			# The last ones can go up together.
			if powered.size() < 2:
				return DRAW if powered.is_empty() else powered[0]
	return PLAYING


# The side with the most points of those still fighting, or DRAW if there isn't just one.
func leader() -> int:
	var best := DRAW
	var most := -1
	for i in sides:
		if living(i).is_empty():
			continue
		if points[i] == most:
			best = DRAW
		elif points[i] > most:
			most = points[i]
			best = i
	return best


func _new_turn(events: Array[Dictionary]) -> void:
	if mode in ["uplink", "sabotage"] and turn > 0:
		# The last activation of a turn can also take an uplink.
		_update(events)
		for holder in holders:
			if holder != NOBODY:
				points[holder] += 1
		if mode == "sabotage":
			_burn_fuses(events)
		winner = _result()
		if winner == PLAYING and mode == "uplink" and turn >= MAX_TURNS:
			winner = leader()
		if winner != PLAYING:
			events.append({"type": "over", "winner": winner})
			return
	super(events)


# --- For the screen

func progress(p_side: int) -> String:
	match mode:
		"uplink":
			var rivals := range(sides).filter(func(i: int) -> bool: return i != p_side and i in _sides_there())
			rivals.sort_custom(func(a: int, b: int) -> bool: return points[a] > points[b])
			return "Points: you %d, %s %d. First to %d" % [points[p_side], side_name(rivals[0]), points[rivals[0]], points_goal]
		"egg":
			for i in carriers:
				if i != -1 and fighters[i].side == p_side:
					return "%s is carrying an egg" % fighters[i].display_name
			for i in eggs.size():
				if owners[i] == p_side and carriers[i] != -1:
					return "%s has your egg!" % side_name(fighters[carriers[i]].side)
				if owners[i] == p_side and eggs[i] != sites[i]:
					return "Your egg is on the ground"
			return "Your egg is safe"
		"sabotage":
			for i in fuses.size():
				if fuses[i] > 0 and owners[i] == p_side:
					return "A charge is on your reactor!"
			var left := [0, 0]
			for i in sites.size():
				if not blown[i] and not living(owners[i]).is_empty():
					left[int(owners[i] != p_side)] += 1
			return "Reactors left: you %d, enemy %d" % left
	return ""


func _sides_there() -> Dictionary:
	var there := {}
	for f in fighters:
		there[f.side] = true
	return there
