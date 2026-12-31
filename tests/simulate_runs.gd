extends SceneTree
# Plays whole runs with a simple bot, to catch battles that get stuck and to judge
# difficulty. Prints how far each run got and the win rate for each objective.
#
#   godot --headless --path . --script tests/simulate_runs.gd -- <starter> <first seed> <runs>
#
# Two starters joined with "+" play a co-op run. Add "nolose" to carry on after losing, to see how hard the later continents are.

var tally := {}
var stuck := 0


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var first := int(args[1])
	var no_lose := "nolose" in args
	for p_seed in range(first, first + int(args[2])):
		seed(p_seed)
		var run := Campaign.begin(Array(args[0].split("+")), p_seed, WorldAtlas.WORLDS.keys()[p_seed % WorldAtlas.WORLDS.size()])
		run.saves = false
		_play(run, no_lose)
		print("%s #%d: %s at %s row %d, %d fights won, %d lives, army %dg in %d dinos, tech %d, gold %d" % [args[0], p_seed, "WON" if run.won else "lost",
				run.land()["name"], run.row, run.fights_won, run.lives,
				_worth(run), run.roster.size(), run.tech.size(), run.gold])
	for key in tally:
		print("  %s: %d of %d won, %.1f turns" % [key, tally[key][0], tally[key][1], float(tally[key][2]) / tally[key][1]])
	print("stuck battles: ", stuck)
	quit(stuck)


func _worth(run: Campaign) -> int:
	return run.roster.reduce(func(sum: int, d: Dictionary) -> int: return sum + Catalog.cost(d["id"]) + Gear.value(d["gear"]), 0)


func _play(run: Campaign, no_lose: bool) -> void:
	while not run.won and not run.lost:
		if not run.spoils.is_empty():
			run.take_spoils(run.spoils.pick_random())
		for player in run.eggs.size():
			run.hatch(player, randi() % 2)
		var row: Array = run.rows_here()[run.row + 1]
		var options := run.choices()
		var shops := options.filter(func(n: int) -> bool: return row[n]["kind"] in ["ranch", "tech"])
		run.travel(shops.pick_random() if not shops.is_empty() and run.gold >= 70 else options.pick_random())
		match run.stop()["kind"]:
			"ranch":
				for player in run.players:
					run.me = player
					_visit_ranch(run)
				run.leave()
			"tech":
				for player in run.players:
					run.me = player
					_visit_tech(run)
				run.leave()
			"event":
				for player in run.players:
					run.me = player
					run.act(player, {"type": "choose", "option": range(run.scene()["options"].size()).filter(run.can_choose).pick_random()})
				run.leave()
			_:
				_fight(run, no_lose)


func _visit_ranch(run: Campaign) -> void:
	for i in run.army().size():
		run.act(run.me, {"type": "heal", "index": i})
	for round in 3:
		for slot in Campaign.RANCH_SIZE:
			if run.army().size() < 10:
				run.act(run.me, {"type": "buy", "index": slot})
		if run.gold < 60 or run.army().size() >= 10:
			break
		run.act(run.me, {"type": "reroll"})


func _visit_tech(run: Campaign) -> void:
	for id in run.shop()["tech"]:
		run.act(run.me, {"type": "tech", "id": id})
	for k in run.army().size():
		if not run.shop()["special"] in ["", "bomb"] and Gear.refund(run.roster[run.army()[k]]["gear"], run.shop()["special"]) == 0:
			run.act(run.me, {"type": "special", "index": k})
	for attempt in 60:
		if run.army().is_empty():
			return
		var k := randi() % run.army().size()
		var i: int = run.army()[k]
		var item: String = run.shop()["stock"].pick_random()
		# Bombs only on flyers: this player is too careless to spend dinos on purpose.
		if item == "bomb" and not "flying" in Catalog.tags(run.roster[i]["id"]):
			continue
		if Gear.refund(run.roster[i]["gear"], item) == 0:
			run.act(run.me, {"type": "fit", "index": k, "item": item})


func _fight(run: Campaign, no_lose: bool) -> void:
	var stop := run.stop()
	var land := Terrain.new()
	land.biome = run.land().get("biome", Biome.DEFAULT)
	land.generate(stop["seed"] % 10000)
	var game := BotMission.new(land, randi(), stop["objective"])
	var placed := game.deploy(run.make_wave(), run.depth(), stop["seed"])
	var taken := {}
	for dino in run.roster:
		var wanted := Vector2i(randi_range(3, Terrain.PLAYER_COLS.y), Terrain.MIDDLE.y + randi_range(-6, 6))
		if stop["objective"] == "defend":
			wanted = game.sites[0] + Vector2i(randi_range(-3, 3), randi_range(-3, 3))
		dino["hex"] = game.free_hex_where(wanted, func(hex: Vector2i) -> bool: return land.in_zone(hex, 0), dino["id"], taken)
		taken[dino["hex"]] = true
		var f := Fighter.new(dino, 0)
		Tech.apply(run.tech, f)
		game.add(f)
	for entry in placed:
		game.add(Fighter.new(entry, entry.get("side", 1)))
	if game.play_out() == -1:
		stuck += 1
		print("STUCK: ", stop["objective"], " seed ", stop["seed"])
		game.winner = 1
	for key in [stop["objective"], "continent %d" % (run.continent + 1)]:
		if not tally.has(key):
			tally[key] = [0, 0, 0]
		tally[key][0] += int(game.winner == 0)
		tally[key][1] += 1
		tally[key][2] += game.turn
	var fallen := []
	for i in run.roster.size():
		if not game.fighters[i].alive():
			fallen.append(i)
	if no_lose:
		run.lives = 99
		if fallen.size() == run.roster.size():
			fallen = []
	run.finish_fight(game.winner == 0 or (no_lose and stop["kind"] == "boss"), fallen, game.wrecks())
