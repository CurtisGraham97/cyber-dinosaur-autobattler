class_name Ai
extends RefCounted
# The computer player. Looks at the ranged and melee attacks each ready dino could make this
# activation and picks the most valuable. If there are none, it heads for its objective or closes
# in. After attacking, it uses any movement left to get to its objective or keep its distance.

const KILL_BONUS := 0.5
const COVER_VALUE := 0.03
const HEIGHT_VALUE := 0.01
# How much abilities are worth next to doing damage: healing and blinding (for each point of the
# target's attack).
const HEAL_VALUE := 0.9
const BLIND_VALUE := 0.09
# Bristle if an enemy is this close, in hexes.
const BRISTLE_RANGE := 9
# How much of a melee attack's value counts for dinos that are better at a distance.
const SHY := 0.5


# Commands to start the next activation with. It may not be over after them: keep calling this
# until it is the other side's go.
static func choose(game: Mission) -> Array[Dictionary]:
	if game.active != -1:
		return _go_on(game, game.fighters[game.active])
	var best := []
	for f in game.living(game.side):
		if f.ready:
			var plan := _plan(game, f)
			if not plan.is_empty() and (best.is_empty() or plan[0] > best[0]):
				best = plan
	if not best.is_empty():
		return best[1]

	# Nothing in reach: bring up the slowest first, so the team arrives together.
	var ready := game.living(game.side).filter(func(f: Fighter) -> bool: return f.ready)
	ready.sort_custom(func(a: Fighter, b: Fighter) -> bool: return a.move < b.move)
	var f: Fighter = ready[0]
	var commands: Array[Dictionary] = []
	if not game.stays_put(f):
		var goals := game.goals(f)
		if goals.is_empty():
			commands = _commands(f, game.approach(f))
		else:
			commands = _commands(f, game.advance(f, func(hex: Vector2i) -> bool: return hex in goals))
	if commands.is_empty():
		commands.append(_stand(game, f))
	return commands


# Just the first of those.
static func choose_next(game: Mission) -> Dictionary:
	return choose(game)[0]


# The rest of an activation, a step at a time.
static func _go_on(game: Mission, f: Fighter) -> Array[Dictionary]:
	var plan := _plan(game, f)
	if not plan.is_empty():
		return plan[1]
	return [_move_on(game, f) if f.acted else _stand(game, f)]


# The best a dino could do from here on, as [value, commands]; empty if it can't hurt or help
# anybody. The commands only go up to the first thing it does: the rest is worked out again
# once it is known how that went. So where it goes next counts what it could do there with its
# other attack too.
static func _plan(game: Mission, f: Fighter) -> Array:
	var best := []
	var spots := {f.hex: 0}
	spots.merge(game.reachable(f))
	var shot := _best_attack(game, f, f.hex, f.used, true)
	var can_strike := false
	for hex: Vector2i in spots:
		var used := f.used + int(spots[hex])
		var spot := game.spot_value(f, hex)
		var trick := [] if f.action() == "" or f.action() == "pounce" or game.is_spent(f, f.action()) else _ability_choice(game, f, hex)
		var bite := _best_attack(game, f, hex, used, false)
		can_strike = can_strike or not bite.is_empty()
		var fire := _best_attack(game, f, hex, used, true)
		if f.action() == "spit" and not trick.is_empty() and (fire.is_empty() or trick[0] > fire[0]):
			fire = trick
		elif not trick.is_empty() and (best.is_empty() or trick[0] + spot > best[0]):
			best = [trick[0] + spot, _commands(f, hex) + [trick[1]]]
		if not f.acted and game.can_bomb(f, hex):
			var worth := _bomb_value(game, f, hex) + spot * float(not game.is_kamikaze(f))
			if worth > 0.0 and (best.is_empty() or worth > best[0]):
				best = [worth, _commands(f, hex) + [{"type": "bomb", "unit": f.index}]]
		# Shooting before it moves is as good as after, unless the shot is better from there.
		var here: bool = not shot.is_empty() and (fire.is_empty() or shot[0] >= fire[0])
		if here:
			fire = shot
		if bite.is_empty() and fire.is_empty():
			continue
		var value := spot
		if not fire.is_empty():
			value += fire[0]
		if not bite.is_empty():
			# Dinos that are better at a distance would rather not get close.
			value += bite[0] * (SHY if _is_shooter(f) else 1.0)
		if not best.is_empty() and value <= best[0]:
			continue
		if here:
			best = [value, [shot[1]]]
		else:
			best = [value, _commands(f, hex) + [fire[1] if bite.is_empty() or not fire.is_empty() and fire[0] > bite[0] else bite[1]]]
	# Leap at somebody it can't get to on foot.
	if not can_strike and f.action() == "pounce" and f.rest == 0 and not f.struck:
		for hex: Vector2i in spots:
			var leap := _pounce_choice(game, f, hex, f.used + int(spots[hex]))
			if leap.is_empty():
				continue
			var value: float = leap[0] + (shot[0] if not shot.is_empty() else 0.0)
			if best.is_empty() or value > best[0]:
				best = [value, [shot[1]] if not shot.is_empty() else _commands(f, hex) + [leap[1]]]
	if not best.is_empty():
		var commands: Array[Dictionary] = []
		commands.assign(best[1])
		best[1] = commands
	return best


# Its best ranged or melee attack from a hex, as [value, command]; empty if there is none.
static func _best_attack(game: Mission, f: Fighter, from: Vector2i, used: int, ranged: bool) -> Array:
	var best := []
	if game.is_spent(f, "attack", ranged) or (ranged and f.shot_range == 0):
		return best
	for target in game.targets(f, from, ranged):
		var value := _attack_value(game, f, target, from, used, ranged)
		if best.is_empty() or value > best[0]:
			best = [value, {"type": "attack", "unit": f.index, "target": target.index, "ranged": ranged}]
	return best


# Whether its own ranged attack is the better one. Weapons don't change how a dino fights.
static func _is_shooter(f: Fighter) -> bool:
	return Catalog.get_type(f.type_id).has("shot")

# The best use of a meal, song or spit from a hex, as [value, command]; empty if there is none.
static func _ability_choice(game: Mission, f: Fighter, from: Vector2i) -> Array:
	if f.rest > 0:
		return []
	var value := 0.0
	match f.action():
		"devour":
			if game.can_devour(f, from):
				value = _heal_value(f, f.value("devour"))
		"song":
			for friend in game.singable(f, from):
				value += _heal_value(friend, f.value("heal"))
		"spit":
			var best := []
			for foe in game.fighters:
				if not game.can_spit(f, foe, from):
					continue
				var worth := 0.0
				for o in game.spat_on(f, foe):
					worth += maxi(f.value("blind") - o.blinded, 0) / 100.0 * minf(maxf(o.damage(false), o.damage(true) if o.shot_range > 0 else 0.0), 60.0) * BLIND_VALUE
				if worth > 0.0 and (best.is_empty() or worth > best[0]):
					best = [worth, {"type": "spit", "unit": f.index, "target": foe.index}]
			return best
	return [value, {"type": f.action(), "unit": f.index}] if value > 0.0 else []


# What some flesh back is worth to a dino.
static func _heal_value(f: Fighter, amount: float) -> float:
	return minf(amount, f.max_hp - f.hp) / (f.max_hp + f.max_shield + f.max_armour) * Catalog.worth(f.type_id) * HEAL_VALUE


static func _pounce_choice(game: Mission, f: Fighter, from: Vector2i, used: int) -> Array:
	var best := []
	if f.action() != "pounce" or f.rest > 0:
		return best
	for foe in game.living(1 - f.side):
		var landing := game.pounce_hex(f, foe, from)
		if landing == Match.NOWHERE:
			continue
		var value := _attack_value(game, f, foe, landing, used, false)
		if best.is_empty() or value > best[0]:
			best = [value, {"type": "pounce", "unit": f.index, "target": foe.index}]
	return best


# What to do where it is, with nobody to attack.
static func _stand(game: Mission, f: Fighter) -> Dictionary:
	var near := "bristle" in f.tags and _nearest_foe(game, f, f.hex) <= BRISTLE_RANGE
	return {"type": "bristle" if near else "end", "unit": f.index}


# What to do with movement left after acting.
static func _move_on(game: Mission, f: Fighter) -> Dictionary:
	var best := f.hex
	var goals := game.goals(f)
	if f.hex in goals or game.stays_put(f):
		pass
	elif not goals.is_empty():
		best = game.advance(f, func(hex: Vector2i) -> bool: return hex in goals)
	elif f.shot_range > 0:
		# Back off, but not so far that it can't attack again next time.
		var enough := f.attack_range + f.move
		var best_distance := mini(_nearest_foe(game, f, f.hex), enough)
		for hex in game.reachable(f):
			var distance := mini(_nearest_foe(game, f, hex), enough)
			if distance > best_distance:
				best_distance = distance
				best = hex
	return {"type": "end", "unit": f.index} if best == f.hex else {"type": "move", "unit": f.index, "hex": best}


static func _nearest_foe(game: Mission, f: Fighter, from: Vector2i) -> int:
	var nearest := 999
	for foe in game.living(1 - f.side):
		nearest = mini(nearest, Hex.distance(from, foe.hex))
	return nearest


static func _commands(f: Fighter, hex: Vector2i) -> Array[Dictionary]:
	var commands: Array[Dictionary] = []
	if hex != f.hex:
		commands.append({"type": "move", "unit": f.index, "hex": hex})
	return commands


# Expected share of the target destroyed, weighted by what it cost, plus a little for
# ending up somewhere good.
static func _attack_value(game: Mission, f: Fighter, target: Fighter, from: Vector2i, used: int, ranged: bool) -> float:
	var power := game.strength(f, from, used, ranged)
	var vs := f.vs(ranged)
	var chance := game.hit_chance(f, target, from, ranged) / 100.0
	var value := chance * _damage_value(game, target, power * game.felt_share(f, target, ranged), vs)
	if not ranged:
		for other in game.swept(f, target, from):
			value += game.hit_chance(f, other, from) / 100.0 * _damage_value(game, other, power * game.felt_share(f, other, false), vs)
	elif f.splash > 0.0:
		for other in game.in_blast(f, target.hex):
			if other != target:
				value += chance * _damage_value(game, other, power * f.splash, vs)
	var back := (1.0 - chance) * game.thorns(f, target, ranged, false) + chance * game.thorns(f, target, ranged, true)
	if back > 0.0:
		value -= back * minf(power / f.toughness(Match.BOMB_LAYERS), 1.0) * Catalog.worth(f.type_id)
	if game.terrain.cells[from] == Terrain.TREES:
		value += COVER_VALUE
	return value + HEIGHT_VALUE * game.terrain.heights[from]


# The share of a dino an amount of damage destroys, by what it is worth.
static func _damage_value(game: Mission, target: Fighter, amount: float, vs: Dictionary) -> float:
	var share := minf(amount / target.toughness(vs), 1.0)
	var worth := Catalog.worth(target.type_id) * game.target_value(target)
	return share * worth + (KILL_BONUS * worth if share >= 1.0 else 0.0)


# What a bomb would destroy, less what is left of the dino if it goes up too.
static func _bomb_value(game: Mission, f: Fighter, from: Vector2i) -> float:
	var value := 0.0
	for foe in game.in_blast(f, from):
		value += _damage_value(game, foe, f.bomb, Match.BOMB_LAYERS)
	if game.is_kamikaze(f):
		# Leaders never do it, nor anyone with something to carry.
		if f.boss or f == game.carrier:
			return -INF
		var left := (f.hp + f.shield + f.armour) / (f.max_hp + f.max_shield + f.max_armour)
		value -= (Catalog.worth(f.type_id) + Gear.value(f.gear) * 0.5 / Catalog.GOLD_PER_POINT) * left
	return value
