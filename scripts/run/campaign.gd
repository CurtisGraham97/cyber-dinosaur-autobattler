class_name Campaign
extends RefCounted
# One run: the path across a world, the army, the gold and what the shops hold. It has no
# graphics. It saves itself whenever something changes on the map.
#
# A co-op run has two players. Each owns part of the army and has their own gold and shop
# stock; the route, lives and army upgrades are shared. Whatever a player does in a shop
# goes through `act`. `me` is the player that gold and shop functions are about.
#
# Stops on the map are dictionaries:
#   {"kind": "fight" | "ranch" | "tech" | "boss" | "mystery" | "event", "place": Vector2, "seed": int,
#    "next": [int], "done": bool, "objective": String, "visited": true once it has been, and while
#    shopping "shops": [{"stock", "rerolls", "tech", "special"} for each player]}
# A mystery stop also has what it "holds", and turns into that when someone gets there. An
# "event" is a scene from Mystery; its "shops" are [{"chosen": int, "lines": [String]}].
# "next" lists the stops in the following row that a path leads to.

# WAITING to choose a stop, or AT one.
enum { WAITING, AT }

const STARTERS := {
	"strike": {"name": "Strike Pack", "dinos": ["raptor", "raptor", "raptor", "ptera", "compy"], "info": "Fast and evasive. Gets to objectives first, but folds in a long fight."},
	"herd": {"name": "Iron Herd", "dinos": ["ankylo", "trike", "trike"], "info": "Few, slow and very tough. Good at holding ground."},
	"battery": {"name": "Gun Line", "dinos": ["dilo", "dilo", "stego", "compy"], "info": "Hits hard from range. Keep the enemy at arm's length."},
}
const SAVE := "user://campaign.save"
const COOP_SAVE := "user://coop.save"
# A solo fight left part-way through; see save_fight.
const FIGHT_SAVE := "user://fight.save"
const SAVE_VERSION := 5
# Stops that are visited rather than fought at.
const VISITS := ["ranch", "tech", "event"]

const MAX_PLAYERS := 2
# The most dinos each player can own, by number of players.
const ARMY_LIMIT := [0, 12, 8]
# How much more a second player brings against you: enemy strength and numbers, and a
# boss's health.
const COOP_ENEMY := 1.8
const COOP_ENEMY_MAX := 15
const COOP_BOSS := 1.7

const START_GOLD := 40
const START_LIVES := 3
const LOSS_GOLD := 30
# Reward for a fight: a base plus this much per continent.
const FIGHT_GOLD := 50
const FIGHT_GOLD_STEP := 10
# The dearest dino that can hatch from a rescued egg on each of the first continents. After
# those it can be any.
const HATCH_MOST := [30, 40, 50]
const BOSS_GOLD := 100
const BOSS_GOLD_STEP := 20

const RANCH_SIZE := 4
const REROLL_COST := 10
const HEAL_COST := 10
const TECH_SHOP_ITEMS := 5  # On top of implants, which are always in stock.
const TECH_SHOP_TECH := 3
const BOSS_TECH := 3
# From army upgrades: dinos to choose from when an egg hatches, gold for a destroyed enemy with
# attachments, and the tier and price of what the black market sells.
const CLUTCH := 2
const SALVAGE_GOLD := 5
const SPECIAL_TIER := 2
const SPECIAL_COST := 40
# Upgrades there used to be. Runs that own one get this much gold for it, and a boss or shop
# that was offering one offers another.
const RETIRED := {"targeting": "marked", "camouflage": "high_ground"}
const RETIRED_GOLD := 90

# Two rows of each continent are a ranch beside a tech shop, open to every path: one at one of
# these rows, and one just before the boss. There are no other shops in plain sight, so
# everyone fights about as much.
const FIRST_SHOPS := [2, 3]
# Chance of a row having only two stops.
const NARROW_CHANCE := 0.35
# The share of the other stops that are mysteries, at most one in a row and none in the first.
# They hold a scene or a fight, or else a shop.
const MYSTERIES := 0.2
const MYSTERY_EVENT := 0.6
const MYSTERY_FIGHT := 0.3
# What a fight that comes as a surprise pays on top.
const MYSTERY_GOLD := 20

# How much harder it gets over each continent, however many rows it has.
const STEPS := 5.0
# Enemy strength, in points of dinos and attachments (see Catalog.GOLD_PER_POINT), by number of steps.
const ENEMY_START := 7.0
const ENEMY_STEP := 2.6
const ENEMY_CURVE := 0.145
const ENEMY_MAX := 10
# The share of that spent on attachments: none at first, growing to this.
const ENEMY_GEAR_MAX := 0.5
# Bosses: how much stronger they are than a normal dino of their kind, to start with and per
# continent, and the share of a normal enemy that comes with them.
const BOSS_HEALTH := 90.0
const BOSS_HEALTH_STEP := 58.0
const BOSS_ATTACK := 15.0
const BOSS_ATTACK_STEP := 4.0
# The share of its damage a boss does, guns included. It is small because a boss acts every time the
# enemy has a go, several times a turn. Much more and nobody gets past the later ones.
const BOSS_BLOW := 0.3
const BOSS_BLOW_STEP := -0.02
const BOSS_ESCORT := 0.5

var world_id := "ossara"
var world_seed := 0
var players := 1
var me := 0
# Continents, each a list of rows of stops.
var world: Array = []
var continent := 0
# The stop being visited, or the last one visited; row -1 is the start of a continent.
var row := -1
var lane := 0
var state := WAITING
# Gold of each player, and of `me`.
var purses: Array[int] = []
var gold: int:
	get:
		return purses[me]
	set(value):
		purses[me] = value
var lives := START_LIVES
# Owned dinos as {id, hex, gear, wounded, owner}, and "name" for those that have been given one.
var roster: Array[Dictionary] = []
var tech: Array[String] = []
# Upgrades on offer from a beaten boss, until one is taken.
var spoils: Array[String] = []
# With a Hatchery: the kinds of dino each player can choose from, until they have.
var eggs := []
var fights_won := 0
var won := false
var lost := false
# Off for tests, and for a co-op guest, whose host keeps the save.
var saves := true


# Start a new run with one of STARTERS for each player.
static func begin(starters: Array, p_seed: int, p_world := "ossara") -> Campaign:
	var run := Campaign.new()
	run.world_id = p_world
	run.world_seed = p_seed
	run.players = starters.size()
	run._make_world()
	for player in run.players:
		run.purses.append(START_GOLD)
		for id in STARTERS[starters[player]]["dinos"]:
			run.roster.append(new_dino(id, player))
	return run


static func new_dino(id: String, owner := 0) -> Dictionary:
	return {"id": id, "hex": Vector2i(5, 12 if owner == 0 else 14), "gear": {}, "wounded": false, "owner": owner}


func _make_world() -> void:
	var places := WorldAtlas.shapes(world_id).stops
	# One bag of scenes for the whole world, so that they rarely repeat.
	var scenes := []
	for i in places.size():
		world.append(_make_continent(places[i], world_seed + i * 101, scenes))


static func _make_continent(places_in: Array, p_seed: int, scenes: Array) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = p_seed
	var rows := []
	# Deal objectives out of a shuffled bag, so they all turn up and rarely repeat.
	var bag := []
	var last := places_in.size() - 2
	var shop_rows := [FIRST_SHOPS[rng.randi() % FIRST_SHOPS.size()], last]
	# Rows that could have a mystery, and how many stops are not shops.
	var open := []
	var others := 0
	for r in last + 1:
		var places: Array = places_in[r].duplicate()
		var shops: bool = r in shop_rows
		# Two stops lead to the two shops, so that the paths between them are easy to follow.
		if shops or r + 1 in shop_rows:
			places.remove_at(1)
		elif rng.randf() < NARROW_CHANCE:
			places.remove_at(rng.randi() % places.size())
		var kinds := _shuffled(["ranch", "tech"], rng) if shops else ["fight", "fight", "fight"]
		var stops := []
		for k in places.size():
			stops.append(_stop(kinds[k], places[k], rng))
		if not shops:
			others += stops.size()
			if r > 0:
				open.append(r)
		for stop in stops:
			if stop["kind"] == "fight":
				if bag.is_empty():
					bag = _shuffled(Objective.FIGHTS, rng)
				stop["objective"] = bag.pop_back()
		if shops:
			for stop in rows[-1]:
				stop["next"] = range(stops.size())
		elif r > 0:
			_connect(rows[-1], stops.size(), rng)
		rows.append(stops)
	for r in _shuffled(open, rng).slice(0, roundi(others * MYSTERIES)):
		_hide(rows[r][rng.randi() % rows[r].size()], scenes, rng)
	var boss := _stop("boss", places_in[-1][0], rng)
	boss["objective"] = "boss"
	_connect(rows[-1], 1, rng)
	rows.append([boss])
	return rows


# Turn a fight into a mystery.
static func _hide(stop: Dictionary, scenes: Array, rng: RandomNumberGenerator) -> void:
	var roll := rng.randf()
	if roll < MYSTERY_EVENT:
		if scenes.is_empty():
			scenes.append_array(_shuffled(Mystery.EVENTS.keys(), rng))
		stop["holds"] = {"kind": "event", "objective": "", "event": scenes.pop_back()}
	elif roll < MYSTERY_EVENT + MYSTERY_FIGHT:
		stop["holds"] = {"kind": "fight", "objective": stop["objective"]}
	else:
		stop["holds"] = {"kind": "ranch" if rng.randf() < 0.5 else "tech", "objective": ""}
	stop["kind"] = "mystery"
	stop["objective"] = ""


# Someone has reached a stop, so it is no longer a mystery.
static func _reveal(stop: Dictionary) -> void:
	stop["visited"] = true
	if stop.has("holds"):
		stop.merge(stop["holds"], true)
		stop.erase("holds")
		stop["mystery"] = true


static func _stop(kind: String, place: Vector2, rng: RandomNumberGenerator) -> Dictionary:
	return {"kind": kind, "place": place, "seed": rng.randi(), "next": [], "done": false, "objective": ""}


# Join two rows with paths that never cross and leave no stop cut off, by walking along
# both rows at once.
static func _connect(stops: Array, next_count: int, rng: RandomNumberGenerator) -> void:
	var a := 0
	var b := 0
	stops[0]["next"].append(0)
	while a < stops.size() - 1 or b < next_count - 1:
		var step := rng.randi() % 3
		if a == stops.size() - 1:
			b += 1
		elif b == next_count - 1:
			a += 1
		else:
			a += int(step != 1)
			b += int(step != 0)
		stops[a]["next"].append(b)


static func _shuffled(items: Array, rng: RandomNumberGenerator) -> Array:
	var out := items.duplicate()
	for i in range(out.size() - 1, 0, -1):
		var j := rng.randi() % (i + 1)
		var swap: Variant = out[i]
		out[i] = out[j]
		out[j] = swap
	return out


# What the atlas says about a continent.
func land(index := continent) -> Dictionary:
	return WorldAtlas.continent(world_id, index)


func rows_here() -> Array:
	return world[continent]


# The stop being visited. Only when AT one.
func stop() -> Dictionary:
	return rows_here()[row][lane]


# Lanes in the next row that can be travelled to.
func choices() -> Array:
	if state == AT or won or lost or not spoils.is_empty() or eggs.any(func(ids: Array) -> bool: return not ids.is_empty()):
		return []
	return range(rows_here()[0].size()) if row == -1 else rows_here()[row][lane]["next"]


func travel(p_lane: int) -> bool:
	if not p_lane in choices():
		return false
	row += 1
	lane = p_lane
	state = AT
	_reveal(stop())
	if stop()["kind"] in VISITS:
		_fill_shop(stop())
	save()
	return true


# Whether a player is free to go: at a scene they have to choose something first.
func can_leave(player := me) -> bool:
	return stop()["kind"] != "event" or stop()["shops"][player]["chosen"] != -1


# Finished at a shop or a scene.
func leave() -> void:
	stop()["done"] = true
	stop().erase("shops")
	state = WAITING
	save()


# Steps since the start of the run, for how strong the enemy is.
func progress() -> float:
	return STEPS * (continent + float(row) / world[0].size())


func depth() -> int:
	return roundi(progress())


func reward(p_continent: int, p_stop: Dictionary) -> int:
	if p_stop["kind"] == "boss":
		return BOSS_GOLD + BOSS_GOLD_STEP * p_continent
	return FIGHT_GOLD + FIGHT_GOLD_STEP * p_continent + Objective.get_type(p_stop["objective"])["gold"] \
			+ (MYSTERY_GOLD if p_stop.has("mystery") else 0)


# After a fight. `fallen` holds the places in the roster of the dinos that went down, and `wrecks`
# is how many enemies with attachments did.
# Every player gets the whole reward. Returns what came of it, for the result screen; the
# fallen are listed as [name, owner], and hatched dinos as [id, owner, gold], with the gold paid
# for one there was no room for, or 0.
func finish_fight(victory: bool, fallen: Array, wrecks := 0) -> Dictionary:
	var result := {"victory": victory, "gold": 0, "wounded": [], "dead": [], "hatched": [], "boss": stop()["kind"] == "boss",
			"continent": land()["name"], "salvage": wrecks * SALVAGE_GOLD if "salvage" in tech else 0}
	if saves and players == 1:
		erase_save(FIGHT_SAVE)
	var kept: Array[Dictionary] = []
	for i in roster.size():
		var dino := roster[i]
		var dino_name := Fighter.name_of(dino)
		if i in fallen and (dino["wounded"] or "blood_money" in tech):
			result["dead"].append([dino_name, dino["owner"]])
			continue
		if i in fallen:
			dino["wounded"] = true
			result["wounded"].append([dino_name, dino["owner"]])
		kept.append(dino)
	roster = kept

	if victory:
		result["gold"] = (reward(continent, stop()) + (20 if "bonds" in tech else 0)) * (2 if "blood_money" in tech else 1)
		fights_won += 1
		stop()["done"] = true
		if "medbay" in tech:
			heal_all()
		if Objective.get_type(stop()["objective"]).get("dino", false):
			if "hatchery" in tech:
				eggs = range(players).map(func(player: int) -> Array: return _clutch(player, CLUTCH))
			else:
				for player in players:
					result["hatched"].append(_welcome(_clutch(player, 1)[0], player))
	else:
		result["gold"] = LOSS_GOLD
		lives -= 1
	result["gold"] += result["salvage"]
	for player in players:
		purses[player] += result["gold"]
	state = WAITING

	if lives <= 0 or roster.is_empty():
		lost = true
	elif victory and result["boss"]:
		_conquer()
	elif result["boss"]:
		# Bosses have to be beaten, so go back a step and try again.
		row -= 1
		lane = _lane_before()
	save()
	return result


# Different kinds of dino that could hatch from a player's egg. It depends only on the stop, so
# fighting again from a save doesn't change it.
func _clutch(player: int, count: int) -> Array:
	var ids := Catalog.TYPES.keys().filter(func(kind: String) -> bool: return continent >= HATCH_MOST.size() or Catalog.cost(kind) <= HATCH_MOST[continent])
	var rng := _shop_rng(player, 500)
	return range(count).map(func(_k: int) -> String: return ids.pop_at(rng.randi() % ids.size()))


# Which of the eggs' dinos a player wants. It may come from another computer. Returns whether it
# was done.
func hatch(player: int, index: Variant) -> bool:
	if eggs.is_empty() or not index is int or index < 0 or index >= eggs[player].size():
		return false
	_welcome(eggs[player][index], player)
	eggs[player] = []
	save()
	return true


# Give a player a dino, or its price if their army is full. Returns [id, player, gold paid].
func _welcome(id: String, player: int) -> Array:
	if army(player).size() < ARMY_LIMIT[players]:
		roster.append(new_dino(id, player))
		return [id, player, 0]
	purses[player] += Catalog.cost(id)
	return [id, player, Catalog.cost(id)]


# A continent is won: on to the next, with a rest and a free upgrade.
func _conquer() -> void:
	tech.assign(tech.filter(func(id: String) -> bool: return Tech.TYPES.has(id)))
	if continent == world.size() - 1:
		won = true
		return
	heal_all()
	var rng := RandomNumberGenerator.new()
	rng.seed = stop()["seed"]
	spoils.assign(_suited(_shuffled(_unowned_tech(), rng)).slice(0, BOSS_TECH))
	continent += 1
	row = -1
	lane = 0


# Upgrades in the order a boss offers them: first one made for a kind of dino in the army, then
# others that do something for it, then the rest.
func _suited(ids: Array) -> Array:
	var useful := ids.filter(func(id: String) -> bool: return roster.any(func(dino: Dictionary) -> bool: return Tech.suits(id, dino)))
	var made := useful.filter(func(id: String) -> bool: return Catalog.GROUPS.has(Tech.TYPES[id].get("for", "")))
	var out := made.slice(0, 1)
	for id in useful + ids:
		if not id in out:
			out.append(id)
	return out


# The stop in the current row that was visited.
func _lane_before() -> int:
	for i in rows_here()[row].size():
		if rows_here()[row][i].get("visited", false):
			return i
	return 0


func take_spoils(id: String) -> void:
	if id in spoils:
		tech.append(id)
		spoils.clear()
		save()


# The enemy army for the current fight as {id, hex, gear, power, ...}, strongest first. Those
# marked "late" arrive in waves, which only happens when defending.
func make_wave() -> Array[Dictionary]:
	var here := stop()
	var rng := RandomNumberGenerator.new()
	rng.seed = here["seed"]
	var steps := progress()
	var is_boss: bool = here["kind"] == "boss"
	var budget := ENEMY_START + ENEMY_STEP * steps + ENEMY_CURVE * steps * steps
	if is_boss:
		budget *= BOSS_ESCORT
	if players > 1:
		budget *= COOP_ENEMY
	var gear_budget := budget * minf(steps * 0.025, ENEMY_GEAR_MAX)
	var count := clampi(roundi((budget - gear_budget) / 3.2), 2, ENEMY_MAX if players == 1 else COOP_ENEMY_MAX)
	var dino_budget := minf(budget - gear_budget, count * 5.0)
	gear_budget = budget - dino_budget

	var wave: Array[Dictionary] = []
	var left := roundi(dino_budget)
	for k in count:
		# Aim for an even spread, and keep enough back for a cheap dino in each place left.
		var most := mini(left - 2 * (count - k - 1), ceili(float(left) / (count - k)) + 2)
		var options := Catalog.TYPES.keys().filter(func(id: String) -> bool: return Catalog.worth(id) <= maxi(most, 1))
		var id: String = options[rng.randi() % options.size()]
		left -= Catalog.worth(id)
		wave.append({"id": id, "hex": Vector2i.ZERO, "gear": {}, "power": 1.0})
	# Each enemy leans towards one defence, so the right weapon counters it.
	var favoured: String = ["shield", "armour", "flesh"][rng.randi() % 3]
	_fit_wave(wave, gear_budget + maxi(left, 0), favoured, rng)
	wave.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return Catalog.cost(a["id"]) > Catalog.cost(b["id"]))
	var late := roundi(count * Objective.get_type(here["objective"]).get("late", 0.0))
	for k in late:
		wave[count - 1 - k]["late"] = true

	if is_boss:
		var info: Array = land()["boss"]
		var base := Catalog.get_type(info[0])
		wave.push_front({"id": info[0], "hex": Vector2i.ZERO, "gear": WorldAtlas.BOSS_GEAR[continent].duplicate(), "power": 1.0, "boss": true, "name": info[1],
				"health": (BOSS_HEALTH + BOSS_HEALTH_STEP * continent) * (1.0 if players == 1 else COOP_BOSS) / base["hp"],
				"might": (BOSS_ATTACK + BOSS_ATTACK_STEP * continent) / Catalog.best_attack(info[0]),
				"blow": BOSS_BLOW + BOSS_BLOW_STEP * continent})
	return wave


# Spend points on attachments spread over a wave. Only one of them gets a bomb.
func _fit_wave(wave: Array[Dictionary], budget: float, favoured: String, rng: RandomNumberGenerator) -> void:
	for attempt in 200:
		var gear: Dictionary = wave[rng.randi() % wave.size()]["gear"]
		var item: String = favoured if rng.randf() < 0.4 else Gear.ITEMS.keys()[rng.randi() % Gear.ITEMS.size()]
		if item == "bomb" and wave.any(func(e: Dictionary) -> bool: return e["gear"].has("bomb") and not is_same(e["gear"], gear)):
			continue
		var cost := Gear.next_cost(gear, item)
		if cost == -1 or cost / Catalog.GOLD_PER_POINT > budget or (Gear.is_weapon(item) and Gear.weapon(gear) not in ["", item]):
			continue
		Gear.fit(gear, item)
		budget -= cost / Catalog.GOLD_PER_POINT


# --- Ranches and tech shops. The checks are here so that no screen, and no other computer,
# can overspend.

# Do something at the current shop for a player:
#   {"type": "buy" | "sell" | "heal", "index": int}, {"type": "fit", "index": int, "item": String},
#   {"type": "special", "index": int}, {"type": "tech", "id": String} or {"type": "reroll"}
# or at a scene, once: {"type": "choose", "option": int}
# or anywhere: {"type": "rename", "index": int, "name": String}
# For their dinos "index" counts only their own, so the other player's dealings can't shift it.
# It may come from another computer, so nothing about it is taken on trust. Returns whether
# it was done.
func act(player: int, action: Dictionary) -> bool:
	if action.get("type") is String and action["type"] == "rename":
		return rename(action.get("index"), action.get("name"), player)
	if state != AT or not stop().has("shops"):
		return false
	var before := me
	me = player
	var done := _choose(action) if stop()["kind"] == "event" else _act(action)
	me = before
	if done:
		save()
	return done


func _act(action: Dictionary) -> bool:
	var index: Variant = action.get("index", 0)
	if not index is int or index < 0:
		return false
	var ranch: bool = stop()["kind"] == "ranch"
	var i := -1
	if action.get("type") in ["sell", "heal", "fit", "special"]:
		if index >= army().size():
			return false
		i = army()[index]
	match action.get("type"):
		"buy":
			if not ranch or index >= shop()["stock"].size() or not can_buy_dino(index):
				return false
			var id: String = shop()["stock"][index]
			gold -= Catalog.cost(id)
			roster.append(new_dino(id, me))
			shop()["stock"][index] = ""
		"reroll":
			if not ranch or gold < REROLL_COST:
				return false
			gold -= REROLL_COST
			shop()["rerolls"] += 1
			shop()["stock"] = _herd(_shop_rng(me, shop()["rerolls"]))
		"sell":
			if not ranch or not can_sell():
				return false
			gold += sale_price(roster[i])
			roster.remove_at(i)
		"heal":
			if not ranch or not can_heal(i):
				return false
			gold -= HEAL_COST
			roster[i]["wounded"] = false
		"fit":
			var item: Variant = action.get("item")
			if ranch or not item is String or not can_fit(i, item):
				return false
			gold -= fit_price(i, item)
			Gear.fit(roster[i]["gear"], item)
		"special":
			if ranch or not can_fit_special(i):
				return false
			gold -= special_price(i)
			while roster[i]["gear"].get(shop()["special"], 0) < SPECIAL_TIER:
				Gear.fit(roster[i]["gear"], shop()["special"])
			shop()["special"] = ""
		"tech":
			var id: Variant = action.get("id")
			if ranch or not id is String or not can_buy_tech(id):
				return false
			gold -= Tech.TYPES[id]["cost"]
			tech.append(id)
			if id == "black_market":
				for player in players:
					stop()["shops"][player]["special"] = _contraband(player, stop()["shops"][player]["stock"])
		_:
			return false
	return true


# Name one of a player's dinos; `index` counts only their own. An empty name takes it away again.
# It may come from another computer. Returns whether it was done.
func rename(index: Variant, text: Variant, player := me) -> bool:
	if not index is int or not text is String or index < 0 or index >= army(player).size():
		return false
	Fighter.rename(roster[army(player)[index]], text)
	save()
	return true


# What the current shop holds for `me`.
func shop() -> Dictionary:
	return stop()["shops"][me]


func _fill_shop(at: Dictionary) -> void:
	at["shops"] = []
	for player in players:
		var rng := _shop_rng(player, 0)
		if at["kind"] == "event":
			at["shops"].append({"chosen": -1, "lines": []})
		elif at["kind"] == "ranch":
			at["shops"].append({"stock": _herd(rng), "rerolls": 0, "tech": [], "special": ""})
		else:
			var stock := ["implant"] + _shuffled(Gear.ITEMS.keys().filter(func(item: String) -> bool: return item != "implant"), rng).slice(0, TECH_SHOP_ITEMS)
			at["shops"].append({"stock": stock, "rerolls": 0, "tech": _shuffled(_unowned_tech(), rng).slice(0, TECH_SHOP_TECH),
					"special": _contraband(player, stock) if "black_market" in tech else ""})


# What the black market sells a player: something the shop itself hasn't got.
func _contraband(player: int, stock: Array) -> String:
	var items := Gear.ITEMS.keys().filter(func(item: String) -> bool: return not item in stock and Gear.max_tier(item) >= SPECIAL_TIER)
	return items[_shop_rng(player, 900).randi() % items.size()]


# --- Scenes at mystery stops. In co-op each player chooses for their own army and gold, but
# upgrades and conditions are for both.

func scene() -> Dictionary:
	return Mystery.EVENTS[stop()["event"]]


func can_choose(index: int) -> bool:
	var options: Array = scene()["options"]
	if shop()["chosen"] != -1 or index < 0 or index >= options.size() or gold < options[index].get("cost", 0):
		return false
	# What has to be given up must be there to give, and there must be room for what is bought.
	var good: Dictionary = options[index]["good"]
	return not (good.has("lose") and army().size() < 2 or good.has("strip") and _fitted().is_empty()
			or good.has("tech") and _unowned_tech().is_empty() or good.has("dino") and army().size() >= ARMY_LIMIT[players])


func _choose(action: Dictionary) -> bool:
	var index: Variant = action.get("option")
	if not action.get("type") is String or action["type"] != "choose" or not index is int or not can_choose(index):
		return false
	var option: Dictionary = scene()["options"][index]
	var rng := _shop_rng(me, 1 + index)
	var how := "good" if rng.randf() < option.get("chance", 1.0) else "bad"
	gold -= option.get("cost", 0)
	shop()["chosen"] = index
	shop()["lines"] = [option[how + "_text"]] + _take_effects(option[how], rng)
	return true


# Carry out the effects of a choice. Returns what happened.
func _take_effects(effects: Dictionary, rng: RandomNumberGenerator) -> Array:
	var lines := []
	var name_of := func(i: int) -> String: return Fighter.name_of(roster[i])
	for key in effects:
		var n: Variant = effects[key]
		match key:
			"gold":
				var change := maxi(n, -gold)
				gold += change
				lines.append("+%d gold." % change if change >= 0 else "%d gold is gone." % -change)
			"wound":
				var healthy := _shuffled(army().filter(func(i: int) -> bool: return not roster[i]["wounded"]), rng).slice(0, n)
				for i in healthy:
					roster[i]["wounded"] = true
					lines.append("%s is wounded." % name_of.call(i))
				if healthy.is_empty():
					lines.append("Everyone was hurt already.")
			"heal":
				for i in army():
					roster[i]["wounded"] = false
				lines.append("Everyone is healed.")
			"dino":
				var ids := Catalog.TYPES.keys().filter(func(id: String) -> bool: return Catalog.cost(id) <= n and Catalog.cost(id) >= n / 20 * 10)
				roster.append(new_dino(ids[rng.randi() % ids.size()], me))
				lines.append("%s joins you." % name_of.call(roster.size() - 1))
			"gear":
				for k in n:
					lines.append(_give_gear(rng))
			"strip":
				var fitted := _fitted()
				var i: int = fitted[rng.randi() % fitted.size()]
				var gear: Dictionary = roster[i]["gear"]
				var item: String = gear.keys()[rng.randi() % gear.size()]
				gear[item] -= 1
				if gear[item] == 0:
					gear.erase(item)
				lines.append("%s %s." % [name_of.call(i), "loses its " + Gear.ITEMS[item]["name"] if not gear.has(item)
						else "is down to %s %s" % [Gear.ITEMS[item]["name"], Gear.NUMERALS[gear[item]]]])
			"lose":
				var cheapest: int = army()[0]
				for i in army():
					if _worth(roster[i]) < _worth(roster[cheapest]):
						cheapest = i
				lines.append("%s is gone." % name_of.call(cheapest))
				roster.remove_at(cheapest)
			"tech":
				var free := _unowned_tech()
				var id: String = free[rng.randi() % free.size()]
				tech.append(id)
				lines.append("%s: %s" % [Tech.TYPES[id]["name"], Tech.TYPES[id]["info"]])
			"condition":
				if not n in tech:
					tech.append(n)
				lines.append("%s: %s, until the next boss falls." % [Tech.CONDITIONS[n]["name"], Tech.CONDITIONS[n]["info"].trim_suffix(".")])
	return lines


# Fit something free to a dino that can take it, never in place of another weapon.
func _give_gear(rng: RandomNumberGenerator) -> String:
	var fits := []
	for i in army():
		for item in Gear.ITEMS:
			# A bomb would turn most dinos into kamikazes, which should be up to the player.
			if not is_maxed(i, item) and not (Gear.is_weapon(item) and Gear.weapon(roster[i]["gear"]) not in ["", item]) \
					and not (item == "bomb" and not "flying" in Catalog.tags(roster[i]["id"])):
				fits.append([i, item])
	if fits.is_empty():
		return "Nobody has room for more gear."
	var pick: Array = fits[rng.randi() % fits.size()]
	Gear.fit(roster[pick[0]]["gear"], pick[1])
	return "%s gets %s." % [Fighter.name_of(roster[pick[0]]), Gear.title(pick[1], roster[pick[0]]["gear"][pick[1]], roster[pick[0]]["id"])]


# Dinos of `me` with anything fitted.
func _fitted() -> Array:
	return army().filter(func(i: int) -> bool: return not roster[i]["gear"].is_empty())


func _worth(dino: Dictionary) -> int:
	return Catalog.cost(dino["id"]) + Gear.value(dino["gear"])


func _shop_rng(player: int, reroll: int) -> RandomNumberGenerator:
	var rng := RandomNumberGenerator.new()
	rng.seed = stop()["seed"] + player * 7919 + reroll
	return rng


func _herd(rng: RandomNumberGenerator) -> Array:
	var ids := Catalog.TYPES.keys()
	var herd := []
	for i in RANCH_SIZE:
		herd.append(ids[rng.randi() % ids.size()])
	return herd


func _unowned_tech() -> Array:
	return Tech.TYPES.keys().filter(func(id: String) -> bool: return not id in tech)


# Places in the roster of the dinos a player owns.
func army(player := me) -> Array:
	return range(roster.size()).filter(func(i: int) -> bool: return roster[i]["owner"] == player)


func can_buy_dino(slot: int) -> bool:
	var id: String = shop()["stock"][slot]
	return id != "" and gold >= Catalog.cost(id) and army().size() < ARMY_LIMIT[players]


# Half of what the dino and its attachments cost, rounded up to a whole ten.
func sale_price(dino: Dictionary) -> int:
	return ceili(_worth(dino) / 20.0) * 10


# The last dino can't be sold.
func can_sell() -> bool:
	return army().size() > 1


func can_heal(index: int) -> bool:
	return roster[index]["wounded"] and gold >= HEAL_COST


func heal_all() -> void:
	for dino in roster:
		dino["wounded"] = false


func is_maxed(index: int, item: String) -> bool:
	return Gear.next_cost(roster[index]["gear"], item) == -1


# Gold to fit an item to a dino, less the full price of the weapon it replaces. Below zero
# when the old weapon was worth more.
func fit_price(index: int, item: String) -> int:
	return Gear.next_cost(roster[index]["gear"], item) - Gear.refund(roster[index]["gear"], item)


func can_fit(index: int, item: String) -> bool:
	return item in shop()["stock"] and not is_maxed(index, item) and gold >= fit_price(index, item)


# Gold to fit the black market's item, less the full price of the weapon it replaces.
func special_price(index: int) -> int:
	return SPECIAL_COST - Gear.refund(roster[index]["gear"], shop()["special"])


func can_fit_special(index: int) -> bool:
	var item: String = shop()["special"]
	return item != "" and roster[index]["gear"].get(item, 0) < SPECIAL_TIER and gold >= special_price(index)


func can_buy_tech(id: String) -> bool:
	return id in shop()["tech"] and not id in tech and gold >= Tech.TYPES[id]["cost"]


# --- Saving, and sending to a co-op guest. A fight that is quit part-way starts again.

# Everything about the run. The world is made again from its seed, so only what happened on
# it is kept, as [continent, row, lane, done] for each stop visited.
func to_data() -> Dictionary:
	var marks := []
	for c in continent + 1:
		for r in world[c].size():
			for k in world[c][r].size():
				if world[c][r][k].has("visited"):
					marks.append([c, r, k, world[c][r][k]["done"]])
	return {"version": SAVE_VERSION, "world": world_id, "seed": world_seed, "purses": purses, "marks": marks,
			"continent": continent, "row": row, "lane": lane, "state": state, "lives": lives, "roster": roster, "tech": tech,
			"spoils": spoils, "eggs": eggs, "fights_won": fights_won, "won": won, "lost": lost,
			"shops": stop()["shops"] if state == AT and stop().has("shops") else []}


# The run, or null if the data isn't one. It may come from another computer.
static func from_data(data: Variant) -> Campaign:
	if not data is Dictionary or typeof(data.get("version")) != TYPE_INT or data["version"] != SAVE_VERSION:
		return null
	var kinds := {"world": TYPE_STRING, "seed": TYPE_INT, "purses": TYPE_ARRAY, "marks": TYPE_ARRAY, "continent": TYPE_INT, "row": TYPE_INT,
			"lane": TYPE_INT, "state": TYPE_INT, "lives": TYPE_INT, "roster": TYPE_ARRAY, "tech": TYPE_ARRAY, "spoils": TYPE_ARRAY,
			"eggs": TYPE_ARRAY, "fights_won": TYPE_INT, "won": TYPE_BOOL, "lost": TYPE_BOOL, "shops": TYPE_ARRAY}
	for key in kinds:
		if typeof(data.get(key)) != kinds[key]:
			return null
	if not WorldAtlas.WORLDS.has(data["world"]) or not data["state"] in [WAITING, AT]:
		return null
	var run := Campaign.new()
	run.world_id = data["world"]
	run.world_seed = data["seed"]
	run._make_world()

	run.players = data["purses"].size()
	if run.players < 1 or run.players > MAX_PLAYERS or not data["purses"].all(func(n: Variant) -> bool: return n is int and n >= 0):
		return null
	if data["roster"].size() > ARMY_LIMIT[run.players] * run.players or not data["roster"].all(run._is_dino):
		return null
	for key in ["tech", "spoils"]:
		var known := Tech.TYPES.keys() + (Tech.CONDITIONS.keys() if key == "tech" else [])
		if data[key].size() > known.size() or not data[key].all(func(id: Variant) -> bool: return id is String and id in known):
			return null
	if not data["eggs"].size() in [0, run.players] or not data["eggs"].all(func(ids: Variant) -> bool:
			return ids is Array and ids.size() in [0, CLUTCH] and ids.all(func(id: Variant) -> bool: return id is String and Catalog.TYPES.has(id))):
		return null
	run.eggs = data["eggs"]
	run.purses.assign(data["purses"])
	run.roster.assign(data["roster"])
	run.tech.assign(data["tech"])
	run.spoils.assign(data["spoils"])
	run.continent = data["continent"]
	run.row = data["row"]
	run.lane = data["lane"]
	run.state = data["state"]
	run.lives = data["lives"]
	run.fights_won = data["fights_won"]
	run.won = data["won"]
	run.lost = data["lost"]
	if not run._has_stop(run.continent, maxi(run.row, 0), run.lane) or run.row < -1 or (run.row == -1 and run.state == AT):
		return null

	for mark in data["marks"]:
		if not mark is Array or mark.size() != 4 or not mark.slice(0, 3).all(func(n: Variant) -> bool: return n is int) \
				or not mark[3] is bool or not run._has_stop(mark[0], mark[1], mark[2]):
			return null
		_reveal(run.world[mark[0]][mark[1]][mark[2]])
		run.world[mark[0]][mark[1]][mark[2]]["done"] = mark[3]
	if run.state == AT and not run.stop().has("visited"):
		return null
	if run.state == AT and run.stop()["kind"] in VISITS:
		if data["shops"].size() != run.players or not data["shops"].all(run._is_shop):
			return null
		run.stop()["shops"] = data["shops"]
	return run


func _has_stop(c: int, r: int, k: int) -> bool:
	return c >= 0 and c < world.size() and r >= 0 and r < world[c].size() and k >= 0 and k < world[c][r].size()


func _is_dino(dino: Variant) -> bool:
	return dino is Dictionary and dino.size() == 5 + int(dino.has("name")) and dino.has_all(["id", "hex", "gear", "wounded", "owner"]) \
			and dino["id"] is String and Catalog.TYPES.has(dino["id"]) and dino["hex"] is Vector2i and Gear.is_valid(dino["gear"]) \
			and dino["wounded"] is bool and dino["owner"] is int and dino["owner"] >= 0 and dino["owner"] < players \
			and (not dino.has("name") or _is_name(dino["name"]))


# Whether it is a name just as Fighter.clean_name leaves one. Those of all kinds of dino are too.
static func _is_name(text: Variant) -> bool:
	return text is String and text != "" and Fighter.clean_name(text) == text


func _is_shop(held: Variant) -> bool:
	if stop()["kind"] == "event":
		return held is Dictionary and held.get("chosen") is int and held["chosen"] >= -1 and held["chosen"] < scene()["options"].size() \
				and held.get("lines") is Array and held["lines"].size() <= 8 \
				and held["lines"].all(func(line: Variant) -> bool: return line is String and line.length() <= 200)
	if not held is Dictionary or not held.get("stock") is Array or not held.get("tech") is Array or not held.get("rerolls") is int \
			or not held.get("special") is String:
		return false
	if held["special"] != "" and (not Gear.ITEMS.has(held["special"]) or Gear.max_tier(held["special"]) < SPECIAL_TIER):
		return false
	var goods: Dictionary = Catalog.TYPES if stop()["kind"] == "ranch" else Gear.ITEMS
	return held["stock"].size() <= 8 and held["tech"].size() <= 8 \
			and held["stock"].all(func(id: Variant) -> bool: return id is String and (id == "" or goods.has(id))) \
			and held["tech"].all(func(id: Variant) -> bool: return id is String and Tech.TYPES.has(id))


# Whether a result from another computer has everything the result screen shows.
static func is_result(result: Dictionary) -> bool:
	var fallen := func(list: Variant) -> bool: return list is Array and list.size() <= 24 and list.all(func(one: Variant) -> bool:
		return one is Array and one.size() == 2 and _is_name(one[0]) and one[1] is int)
	return result.get("victory") is bool and result.get("boss") is bool and result.get("gold") is int and result.get("salvage") is int and result.get("continent") is String \
			and fallen.call(result.get("wounded")) and fallen.call(result.get("dead")) \
			and result.get("hatched") is Array and result["hatched"].size() <= MAX_PLAYERS and result["hatched"].all(func(one: Variant) -> bool:
				return one is Array and one.size() == 3 and one[0] is String and Catalog.TYPES.has(one[0]) and one[1] is int and one[2] is int)


# Returns whether it worked.
func save() -> bool:
	if not saves:
		return false
	var path := SAVE if players == 1 else COOP_SAVE
	if won or lost:
		return erase_save(path)
	return _write(path, to_data())


# Written beside the old save first, so that a full disk can't spoil it.
static func _write(path: String, data: Dictionary) -> bool:
	var file := FileAccess.open(path + ".new", FileAccess.WRITE)
	if file == null:
		return false
	var written := file.store_var(data) and file.get_error() == OK
	file.close()
	return written and FileAccess.get_file_as_bytes(path + ".new") == _packed(data) and DirAccess.rename_absolute(path + ".new", path) == OK


# How store_var writes something: its length, then the thing itself.
static func _packed(data: Dictionary) -> PackedByteArray:
	var bytes := var_to_bytes(data)
	var out := PackedByteArray()
	out.resize(4)
	out.encode_u32(0, bytes.size())
	return out + bytes


# Save the run with the fight it is in: a state from Match.to_state, and the dice, so that
# loading doesn't give another try at the same rolls.
func save_fight(fight_state: Dictionary, dice: int) -> bool:
	return save() and _write(FIGHT_SAVE, {"rules": Wire.rules_hash(), "stop": _stop_key(), "state": fight_state, "dice": dice})


# The fight saved at this stop as {state, dice}, or empty if there is none.
func saved_fight() -> Dictionary:
	if not saves or players != 1 or not FileAccess.file_exists(FIGHT_SAVE):
		return {}
	var held: Variant = FileAccess.open(FIGHT_SAVE, FileAccess.READ).get_var()
	if not held is Dictionary or held.get("rules") != Wire.rules_hash() or held.get("stop") != _stop_key() \
			or not held.get("state") is Dictionary or not held.get("dice") is int:
		return {}
	return held


# Tells this fight from any other, a second try at the same stop included.
func _stop_key() -> Array:
	return [world_id, world_seed, continent, row, lane, lives, fights_won]


static func erase_save(path := SAVE) -> bool:
	return not FileAccess.file_exists(path) or DirAccess.remove_absolute(path) == OK


# The saved run, or null if there is none that this version can read.
static func load_save(path := SAVE) -> Campaign:
	return from_data(_updated(FileAccess.open(path, FileAccess.READ).get_var())) if FileAccess.file_exists(path) else null


# Version 2 had shorter continents, so its places mean nothing now. Keep the army, and start
# the continent again. In version 3 everything cost and paid a tenth as much. Version 4 had the
# RETIRED upgrades, and no eggs to choose from or black market.
static func _updated(data: Variant) -> Variant:
	if data is Dictionary and data.get("version") is int and data["version"] == 2:
		data.merge({"version": 3, "marks": [], "row": -1, "lane": 0, "state": WAITING, "shops": []}, true)
	if data is Dictionary and data.get("version") is int and data["version"] == 3 and data.get("purses") is Array:
		data["purses"] = data["purses"].map(func(n: Variant) -> Variant: return n * 10 if n is int else n)
		data["version"] = 4
	if data is Dictionary and data.get("version") is int and data["version"] == 4 and ["purses", "tech", "spoils", "shops"].all(func(key: String) -> bool: return data.get(key) is Array):
		var swapped := func(ids: Variant) -> Variant: return ids.map(func(id: Variant) -> Variant: return RETIRED.get(id, id)) if ids is Array else ids
		for id in RETIRED:
			if id in data["tech"]:
				data["tech"].erase(id)
				data["purses"] = data["purses"].map(func(n: Variant) -> Variant: return n + RETIRED_GOLD if n is int else n)
		data["spoils"] = swapped.call(data["spoils"])
		for held in data["shops"]:
			if held is Dictionary and held.has("stock"):
				held["tech"] = swapped.call(held.get("tech"))
				held["special"] = ""
		data["eggs"] = []
		data["version"] = 5
	return data
