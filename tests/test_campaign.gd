extends SceneTree
# Checks the run: the world map, shops, objectives and saving.
#
#   godot --headless --path . --script tests/test_campaign.gd

var failures := 0


func _init() -> void:
	_test_world()
	_test_shops()
	_test_scenes()
	_test_casualties()
	_test_hatching()
	_test_save()
	_test_bad_data()
	_test_names()
	_test_army_names()
	_test_two_players()
	_test_objectives()
	_test_siege()
	_test_online_rules_unchanged()
	print("%s" % ("ALL PASSED" if failures == 0 else "%d FAILED" % failures))
	quit(failures)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)


func _begin(p_seed: int, starter := "strike") -> Campaign:
	var run := Campaign.begin([starter], p_seed, WorldAtlas.WORLDS.keys()[p_seed % WorldAtlas.WORLDS.size()])
	run.saves = false
	return run


func _test_world() -> void:
	for id in WorldAtlas.WORLDS:
		var shapes := WorldAtlas.shapes(id)
		_expect(shapes.land.size() == 7 and WorldAtlas.size(id) == 7, "%s has seven continents" % id)
		for i in shapes.stops.size():
			_test_paths_on_land(id, i, shapes)
			_expect(Catalog.TYPES.has(WorldAtlas.continent(id, i)["boss"][0]), "bosses are real dinos")
			for places in shapes.stops[i]:
				for at in places:
					_expect(shapes.land[i].any(func(shape: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(at, shape)),
							"%s has a stop at sea: %s" % [WorldAtlas.continent(id, i)["name"], at])
	var stops := 0
	var mysteries := 0
	var held := {}
	for p_seed in 200:
		var seen := {}
		for rows in _begin(p_seed).world:
			_expect(rows.size() == 8 and rows[-1].size() == 1 and rows[-1][0]["kind"] == "boss", "each continent ends in a boss")
			_expect(rows[0].all(func(s: Dictionary) -> bool: return s["kind"] == "fight"), "each continent starts with fights")
			var shop_rows := range(7).filter(func(r: int) -> bool: return rows[r].any(func(s: Dictionary) -> bool: return s["kind"] in ["ranch", "tech"]))
			_expect(shop_rows.size() == 2 and shop_rows[0] in [2, 3] and shop_rows[1] == 6, "two rows of shops, the last before the boss")
			for r in shop_rows:
				var kinds: Array = rows[r].map(func(s: Dictionary) -> String: return s["kind"])
				kinds.sort()
				_expect(kinds == ["ranch", "tech"], "a ranch beside a tech shop")
				_expect(rows[r - 1].all(func(s: Dictionary) -> bool: return s["next"] == [0, 1]), "every path can go to either shop")
			for r in 7:
				var odd: Array = rows[r].filter(func(s: Dictionary) -> bool: return s["kind"] == "mystery")
				_expect(odd.size() <= 1, "at most one mystery in a row")
				mysteries += odd.size()
				stops += 0 if r in shop_rows else rows[r].size()
				for s in odd:
					held[s["holds"].get("event", s["holds"]["kind"])] = true
			for r in rows.size() - 1:
				var reached := {}
				var highest := 0
				for stop in rows[r]:
					_expect(not stop["next"].is_empty(), "no dead ends")
					for n in stop["next"]:
						_expect(n >= highest or r + 1 in shop_rows, "paths don't cross, except to shops")
						highest = maxi(highest, n)
						reached[n] = true
				_expect(reached.size() == rows[r + 1].size(), "every stop can be reached")
				for stop in rows[r]:
					if stop["kind"] == "fight":
						seen[stop["objective"]] = true
		_expect(seen.size() == Objective.FIGHTS.size(), "every run has all objectives")
	print("mysteries: %.1f%% of stops that are not shops" % (100.0 * mysteries / stops))
	_expect(absf(float(mysteries) / stops - 0.2) < 0.02, "one stop in five is a mystery")
	_expect(held.size() == Mystery.EVENTS.size() + 3, "mysteries hold every scene, fights and both shops")


# Skip fights until at a shop of a kind.
func _go_to(run: Campaign, kind: String) -> void:
	while true:
		var options := run.choices()
		var row: Array = run.rows_here()[run.row + 1]
		var shop := options.filter(func(n: int) -> bool: return row[n]["kind"] == kind)
		run.travel(options[0] if shop.is_empty() else shop[0])
		if run.stop()["kind"] == kind:
			return
		if run.stop()["kind"] in ["fight", "boss"]:
			run.finish_fight(true, [])
			if not run.spoils.is_empty():
				run.take_spoils(run.spoils[0])
		else:
			run.leave()


# Every choice of every scene, with luck of both kinds.
func _test_scenes() -> void:
	for id in Mystery.EVENTS:
		var scene: Dictionary = Mystery.EVENTS[id]
		_expect(ResourceLoader.exists("res://assets/story/mystery_%s.webp" % id), "%s has a picture" % id)
		var lines: Dictionary = Mystery.WORLD_LINES.get(id, {})
		_expect(WorldAtlas.WORLDS.keys().all(func(world: String) -> bool: return lines.get(world, "") != ""), "%s has a line for every world" % id)
		_expect(not (str(scene) + lines.get("ossara", "")).contains("Mother"), "%s doesn't give Mother away" % id)
		# With no gold, one dino, nothing fitted and everything owned, there is still a way on.
		var poor := _at_scene(id, 0)
		poor.gold = 0
		poor.roster.resize(1)
		poor.tech.assign(Tech.TYPES.keys())
		_expect(range(scene["options"].size()).any(poor.can_choose), "%s always has a way on" % id)
		_expect(not poor.can_leave() and not poor.act(0, {"type": "choose", "option": 9}) and not poor.act(0, {"type": "choose", "option": -1})
				and not poor.act(0, {"type": "choose", "option": "x"}) and not poor.act(0, {"type": "choose"}) and not poor.act(0, {"type": "sell", "index": 0}), "only real choices count")
		for k in scene["options"].size():
			var option: Dictionary = scene["options"][k]
			_expect(Mystery.describe(option) != "" and (not option.has("chance") or option.has("bad")), "%s %d is explained" % [id, k])
			var luck := {}
			for p_seed in 60:
				var run := _at_scene(id, p_seed)
				run.roster[0]["gear"] = {"laser": 2}
				var gold := run.gold
				_expect(run.act(0, {"type": "choose", "option": k}) and run.can_leave() and not run.act(0, {"type": "choose", "option": k}), "%s %d can be chosen once" % [id, k])
				var line: String = run.shop()["lines"][0]
				luck[line] = true
				var got: Dictionary = option["good"] if line == option["good_text"] else option["bad"]
				_expect(run.gold == maxi(gold - option.get("cost", 0) + got.get("gold", 0), 0), "%s %d pays what it says" % [id, k])
				_expect(run.roster.filter(func(d: Dictionary) -> bool: return d["wounded"]).size() == mini(got.get("wound", 0), 5), "%s %d wounds as many as it says" % [id, k])
				_expect(run.roster.size() == 5 + int(got.has("dino")) - int(got.has("lose")), "%s %d changes the army as it says" % [id, k])
				var value: int = run.roster.reduce(func(sum: int, d: Dictionary) -> int: return sum + d["gear"].values().reduce(func(a: int, b: int) -> int: return a + b, 0), 0)
				_expect(value == 2 + got.get("gear", 0) - int(got.has("strip")), "%s %d changes gear as it says" % [id, k])
				_expect(run.tech.size() == int(got.has("tech")) + int(got.has("condition")), "%s %d gives tech as it says" % [id, k])
				_expect(run.roster.all(func(d: Dictionary) -> bool: return Gear.is_valid(d["gear"])), "gear stays valid")
				var again := Campaign.from_data(bytes_to_var(var_to_bytes(run.to_data())))
				_expect(again != null and again.shop() == run.shop() and again.tech == run.tech, "a scene survives saving")
			_expect(luck.size() == (2 if option.has("chance") else 1), "%s %d can go both ways" % [id, k])

	# Conditions work, and end with the boss.
	var tired := Fighter.new(Campaign.new_dino("trex"), 0)
	var fresh := Fighter.new(Campaign.new_dino("trex"), 0)
	Tech.apply(["weary", "jammed", "sickness"], tired)
	_expect(tired.move == fresh.move - 1 and tired.accuracy == fresh.accuracy - 8 and tired.max_hp < fresh.max_hp, "conditions hurt")
	var run := _begin(8)
	run.tech.assign(["servos", "weary"])
	run.row = 6
	run.travel(0)
	run.finish_fight(true, [])
	_expect(run.tech == ["servos"], "conditions end with the boss")

	# What a mystery holds is only known once there.
	run = _begin(3)
	run.world[0][0][0].merge({"kind": "mystery", "objective": "", "holds": {"kind": "fight", "objective": "defend"}}, true)
	run.travel(0)
	_expect(run.stop()["kind"] == "fight" and run.stop()["objective"] == "defend" and run.reward(0, run.stop()) == Campaign.FIGHT_GOLD + Campaign.MYSTERY_GOLD, "a mystery can be a fight, and pays more")


# A run that has just arrived at a scene. It is put on a real stop that holds one, so that it
# can be saved.
func _at_scene(id: String, p_seed: int) -> Campaign:
	for offset in range(0, 6000, 100):
		var run := _begin(p_seed + offset)
		for r in range(1, 6):
			for k in run.world[0][r].size():
				if run.world[0][r][k].get("holds", {}).get("event", "") == id:
					run.row = r - 1
					run.lane = range(run.world[0][r - 1].size()).filter(func(n: int) -> bool: return k in run.world[0][r - 1][n]["next"])[0]
					run.travel(k)
					return run
	_expect(false, "%s turns up" % id)
	return null


# Any stop of a row can lead to any of the next.
func _test_paths_on_land(id: String, i: int, shapes: WorldShapes) -> void:
	var inside := func(at: Vector2) -> Callable: return func(shape: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(at, shape)
	var dry := true
	for r in shapes.stops[i].size() - 1:
		for from in shapes.stops[i][r]:
			for to in shapes.stops[i][r + 1]:
				for t in 9:
					var at: Vector2 = from.lerp(to, t / 8.0)
					dry = dry and shapes.land[i].any(inside.call(at)) and not shapes.lakes[i].any(inside.call(at))
	_expect(dry, "%s has a path through water" % WorldAtlas.continent(id, i)["name"])
	var bounds := WorldAtlas.BOUNDS
	_expect(shapes.land[i].all(func(shape: PackedVector2Array) -> bool: return Array(shape).all(func(at: Vector2) -> bool: return bounds.has_point(at))),
			"%s is on the map" % WorldAtlas.continent(id, i)["name"])


func _test_shops() -> void:
	var run := _begin(5)
	_expect(not run.travel(9), "can't travel to a stop that isn't there")
	_go_to(run, "ranch")
	_expect(not run.travel(0), "can't travel while at a stop")
	run.gold = 1000
	var id: String = run.shop()["stock"][0]
	var size := run.roster.size()
	run.act(0, {"type": "buy", "index": 0})
	run.act(0, {"type": "buy", "index": 0})
	_expect(run.roster.size() == size + 1 and run.gold == 1000 - Catalog.cost(id), "a dino is bought once")
	run.act(0, {"type": "sell", "index": size})
	_expect(run.gold == 1000 - Catalog.cost(id) + ceili(Catalog.cost(id) / 20.0) * 10, "dinos sell for half")
	run.gold = 0
	run.act(0, {"type": "buy", "index": 1})
	run.act(0, {"type": "reroll"})
	_expect(run.roster.size() == size and run.gold == 0, "can't overspend at a ranch")
	run.roster[0]["wounded"] = true
	run.act(0, {"type": "heal", "index": 0})
	_expect(run.roster[0]["wounded"], "healing costs gold")
	run.leave()

	run = _begin(6)
	_go_to(run, "tech")
	run.gold = 1000
	var item: String = run.shop()["stock"][0]
	run.act(0, {"type": "fit", "index": 0, "item": item})
	_expect(run.roster[0]["gear"] == {item: 1} and run.gold == 1000 - Gear.ITEMS[item]["costs"][0], "an attachment is fitted")
	# Swapping a better weapon out gives the difference back.
	run.roster[1]["gear"] = {"laser": 2}
	run.shop()["stock"].append("plasma")
	var before := run.gold
	run.act(0, {"type": "fit", "index": 1, "item": "plasma"})
	_expect(run.roster[1]["gear"] == {"plasma": 1} and run.gold == before + Gear.spent("laser", 2) - Gear.spent("plasma", 1), "old weapons are traded in at full price")
	run.roster[1]["gear"] = {"plasma": 3}
	_expect(not run.can_fit(1, "plasma"), "maxed items can't be fitted")
	run.shop()["stock"].pop_back()
	var missing: Array = Gear.ITEMS.keys().filter(func(i: String) -> bool: return not i in run.shop()["stock"])
	run.act(0, {"type": "fit", "index": 0, "item": missing[0]})
	_expect(run.roster[0]["gear"].size() == 1, "only what is in stock can be fitted")
	var tech: String = run.shop()["tech"][0]
	run.act(0, {"type": "tech", "id": tech})
	run.act(0, {"type": "tech", "id": tech})
	_expect(run.tech.count(tech) == 1, "tech is bought once")


func _test_casualties() -> void:
	var run := _begin(7)
	run.travel(run.choices()[0])
	var gold := run.gold
	run.finish_fight(true, [0])
	_expect(run.roster.size() == 5 and run.roster[0]["wounded"] and run.gold > gold, "a fallen dino comes back wounded")
	_expect(Fighter.new(run.roster[0], 0).hp == 13.0, "a wounded dino has half its flesh")
	run.row = -1
	run.travel(0)
	run.finish_fight(false, [0])
	_expect(run.roster.size() == 4 and run.lives == 2, "a wounded dino that falls is gone, and a loss costs a life")

	# Lose to a boss and try again, then win.
	run = _begin(8)
	while run.row < 7:
		run.travel(run.choices()[0])
		if run.stop()["kind"] == "fight":
			run.finish_fight(true, [])
		elif run.stop()["kind"] != "boss":
			run.leave()
	run.finish_fight(false, [])
	_expect(run.row == 6 and run.choices() == [0], "a lost boss fight can be tried again")
	run.travel(0)
	run.finish_fight(true, [])
	_expect(run.continent == 1 and run.row == -1 and run.spoils.size() == 3 and run.choices().is_empty(), "a boss gives a choice of tech")
	run.take_spoils(run.spoils[1])
	_expect(run.tech.size() == 1 and not run.choices().is_empty(), "then the next continent opens")
	run.continent = 6
	run.row = 6
	run.lane = 0
	run.travel(0)
	run.finish_fight(true, [])
	_expect(run.won, "beating the last boss wins the run")


# The egg from a rescue.
func _test_hatching() -> void:
	var kinds := [{}, {}, {}, {}, {}, {}, {}]
	for i in 420:
		var run := _begin(i)
		run.continent = i % 7
		run.travel(0)
		run.stop()["objective"] = "rescue"
		var again := Campaign.from_data(run.to_data())
		var result := run.finish_fight(true, [])
		var id: String = result["hatched"][0][0]
		kinds[i % 7][id] = true
		if run.roster.size() != 6 or run.roster[-1]["id"] != id or result["hatched"] != [[id, 0, 0]] or not Campaign.is_result(result):
			_expect(false, "a rescued egg hatches: %s" % result)
		again.saves = false
		again.stop()["objective"] = "rescue"
		_expect(again.finish_fight(true, [])["hatched"] == result["hatched"], "fighting again gives the same dino")
	for c in 7:
		var most: int = [30, 40, 50, 60, 60, 60, 60][c]
		_expect(kinds[c].keys().all(func(id: String) -> bool: return Catalog.cost(id) <= most), "nothing too good hatches on continent %d: %s" % [c + 1, kinds[c].keys()])
		_expect(kinds[c].keys().any(func(id: String) -> bool: return Catalog.cost(id) == most), "but the best allowed can")
	var all := {}
	for some in kinds.slice(3):
		all.merge(some)
	_expect(all.size() == Catalog.TYPES.size(), "later it can be any kind (%d of %d)" % [all.size(), Catalog.TYPES.size()])
	for case in [["rescue", false], ["uplink", true]]:
		var run := _begin(3)
		run.travel(0)
		run.stop()["objective"] = case[0]
		_expect(run.finish_fight(case[1], [])["hatched"].is_empty() and run.roster.size() == 5, "no egg from a %s that is %s" % [case[0], "won" if case[1] else "lost"])

	# With two players each gets one, and a full army gets gold instead.
	var both := Campaign.begin(["strike", "herd"], 9, "gondra")
	both.saves = false
	while both.army(0).size() < Campaign.ARMY_LIMIT[2]:
		both.roster.append(Campaign.new_dino("compy", 0))
	both.travel(0)
	both.stop()["objective"] = "rescue"
	var before := both.purses.duplicate()
	var result := both.finish_fight(true, [])
	var price: int = result["hatched"][0][2]
	_expect(both.army(0).size() == Campaign.ARMY_LIMIT[2] and price == Catalog.cost(result["hatched"][0][0]) and both.purses[0] - before[0] == result["gold"] + price, "a full army is paid instead")
	_expect(both.army(1).size() == 4 and both.roster[-1]["owner"] == 1 and both.purses[1] - before[1] == result["gold"], "the other player gets a dino")
	_expect(Campaign.is_result(result), "which can be sent")
	for bad in [null, [["trex", 0]], [["dragon", 0, 0]], [[4, 0, 0]], [["trex", 0, 0], ["trex", 0, 0], ["trex", 0, 0]]]:
		var wrong := result.duplicate(true)
		wrong["hatched"] = bad
		_expect(not Campaign.is_result(wrong), "hatched %s is refused" % [bad])


func _test_save() -> void:
	# Keep a real save safe.
	var before := FileAccess.get_file_as_bytes(Campaign.SAVE) if FileAccess.file_exists(Campaign.SAVE) else PackedByteArray()
	var run := Campaign.begin(["herd"], 11, "velucia")
	run.travel(run.choices()[0])
	run.finish_fight(true, [1])
	var again := Campaign.load_save()
	_expect(again != null and again.roster == run.roster and again.world == run.world and again.gold == run.gold and again.choices() == run.choices(), "a run survives saving")
	_go_to(run, "tech")
	run.act(0, {"type": "fit", "index": 0, "item": run.shop()["stock"][0]})
	again = Campaign.load_save()
	_expect(again != null and again.roster == run.roster and again.world == run.world and again.shop() == run.shop(), "a shop survives saving")
	run.leave()
	run.lives = 1
	run.travel(run.choices()[0])
	while run.stop()["kind"] in Campaign.VISITS:
		run.leave()
		run.travel(run.choices()[0])
	run.finish_fight(false, [])
	_expect(run.lost and not FileAccess.file_exists(Campaign.SAVE), "a lost run is erased")
	# A run from before continents got longer.
	var old := _begin(11).to_data()
	old.merge({"version": 2, "continent": 2, "row": 4, "state": Campaign.AT, "lane": 0, "tech": ["servos"], "marks": [[2, 4, 0, false]]}, true)
	FileAccess.open(Campaign.SAVE, FileAccess.WRITE).store_var(old)
	again = Campaign.load_save()
	_expect(again != null and again.continent == 2 and again.row == -1 and not again.choices().is_empty() and again.roster.size() == 5 and again.tech == ["servos"], "an older run starts its continent again")
	_expect(again.gold == old["purses"][0] * 10, "with its gold in today's prices")
	# One from when everything cost a tenth as much, in the middle of a continent.
	run = _begin(12)
	run.travel(run.choices()[0])
	old = run.to_data()
	old["version"] = 3
	old["purses"] = [7]
	Campaign._write(Campaign.SAVE, old)
	again = Campaign.load_save()
	_expect(again != null and again.gold == 70 and again.row == run.row and again.roster == run.roster, "a run from before prices went up keeps its place")
	Campaign.erase_save()
	if not before.is_empty():
		FileAccess.open(Campaign.SAVE, FileAccess.WRITE).store_buffer(before)


# What comes from another computer may be anything.
func _test_bad_data() -> void:
	var run := _begin(6)
	_go_to(run, "tech")
	_expect(Campaign.from_data(run.to_data()) != null, "good data loads")
	var bad := {"world": "earth", "continent": 9, "row": 7, "lane": -1, "state": 5, "purses": [1, 2, 3], "tech": ["nukes"], "spoils": [4],
			"marks": [[0, 0, 99, true]], "roster": [{"id": "trex"}], "shops": [], "version": 1, "lives": "many"}
	for key in bad:
		var data := run.to_data().duplicate(true)
		data[key] = bad[key]
		_expect(Campaign.from_data(data) == null, "bad %s is refused" % key)
		data.erase(key)
		_expect(Campaign.from_data(data) == null, "missing %s is refused" % key)
	for change in [["id", "convoy"], ["owner", 3], ["gear", {"laser": 9}], ["gear", {"laser": 1, "plasma": 1}], ["hex", "here"]]:
		var data := run.to_data().duplicate(true)
		data["roster"][0][change[0]] = change[1]
		_expect(Campaign.from_data(data) == null, "a dino with %s %s is refused" % change)
	_expect(Campaign.from_data(null) == null and Campaign.from_data([]) == null, "only dictionaries load")
	for action in [{}, {"type": 4}, {"type": "fit"}, {"type": "fit", "index": -1, "item": "laser"}, {"type": "fit", "index": 0, "item": 7},
			{"type": "tech", "id": 0}, {"type": "sell", "index": 0}, {"type": "buy", "index": "x"}]:
		_expect(not run.act(0, action), "%s is refused" % action)


func _test_names() -> void:
	for case in [["  Sir Bites-a-lot  ", "Sir Bites-a-lo"], ["Rex_2", "Rex_2"], ["[b]Al[/b]\n\t", "bAlb"], ["   ", ""], ["\u202e\u00e9!", ""], ["12345678901234 6", "12345678901234"], ["1234567890123 45", "1234567890123"]]:
		var clean := Fighter.clean_name(case[0])
		_expect(clean == case[1] and Fighter.clean_name(clean) == clean and clean.length() <= Fighter.MAX_NAME, "%s becomes '%s'" % [case, clean])
	for id in Catalog.TYPES:
		_expect(Campaign._is_name(Catalog.get_type(id)["name"]), "%s can be sent as a name" % id)
	# Keep a real save safe.
	var before := FileAccess.get_file_as_bytes(Campaign.SAVE) if FileAccess.file_exists(Campaign.SAVE) else PackedByteArray()
	var run := Campaign.begin(["herd"], 11)
	_expect(not run.roster[0].has("name") and Fighter.name_of(run.roster[0]) == "Ankylo", "it goes by its kind")
	_expect(run.rename(0, " Tank! ") and run.rename(1, "Spike") and run.roster[0]["name"] == "Tank" and Fighter.new(run.roster[0], 0).display_name == "Tank", "a dino can be named")
	for wrong in [[3, "Bob"], [-1, "Bob"], ["0", "Bob"], [null, "Bob"], [0, null], [0, 7], [0, ["Bob"]]]:
		_expect(not run.rename(wrong[0], wrong[1]) and run.roster[0]["name"] == "Tank", "%s is refused" % [wrong])
	var again := Campaign.load_save()
	_expect(again != null and again.roster == run.roster, "names are saved at once")
	run.travel(run.choices()[0])
	var game := _stage("defend", [], [Vector2i(20, 13)])
	for dino in run.roster:
		game.add(Fighter.new(dino, 0))
	_expect(run.save_fight(game.to_state(), 3) and not run.saved_fight().is_empty() and Campaign.load_save().roster == run.roster, "a named army's fight can be saved")
	var result := run.finish_fight(true, [0, 2])
	_expect(result["wounded"] == [["Tank", 0], ["Trike", 0]] and run.roster[0]["name"] == "Tank" and Campaign.is_result(result), "it keeps its name when wounded")
	run.lives = 9
	_go_to(run, "tech")
	run.roster = again.roster
	run.gold = 900
	_expect(run.act(0, {"type": "fit", "index": 0, "item": "implant"}) and run.roster[0]["name"] == "Tank", "and with new gear")
	_expect(run.act(0, {"type": "rename", "index": 0, "name": "Tonk"}) and run.roster[0]["name"] == "Tonk", "it can be renamed in a shop")
	run.leave()
	_expect(run.act(0, {"type": "rename", "index": 0, "name": "Tank"}) and run.roster[0]["name"] == "Tank", "and at the map")
	_expect(not run.act(0, {"type": "rename"}) and not run.act(0, {"type": "rename", "index": 0}), "but not without a name")
	_go_to(run, "ranch")
	run.roster = again.roster
	run.gold = 900
	run.roster[0]["wounded"] = true
	_expect(run.act(0, {"type": "heal", "index": 0}) and run.roster[0]["name"] == "Tank", "healing leaves it")
	run.roster[0]["wounded"] = true
	_expect(run.finish_fight(false, [0])["dead"] == [["Tank", 0]], "the dead are named")
	_expect(run.rename(0, "") and not run.roster[0].has("name") and Fighter.name_of(run.roster[0]) == "Trike", "clearing a name brings back the kind")

	# Scenes speak of it by name.
	var scene := _at_scene("wreck", 5)
	for dino in scene.roster:
		Fighter.rename(dino, "Bob")
	var lines := scene._take_effects({"wound": 1, "gear": 1, "lose": 1}, scene._shop_rng(0, 1))
	_expect(lines.size() == 3 and lines.all(func(line: String) -> bool: return line.begins_with("Bob ")), "scenes use names: %s" % [lines])

	for bad in ["", "  Bob", "Far too long a name", "<b>", 7, null]:
		var data := _begin(6).to_data().duplicate(true)
		data["roster"][0]["name"] = bad
		_expect(Campaign.from_data(data) == null, "the name %s is refused in a save" % [bad])
		var told := result.duplicate(true)
		told["wounded"] = [[bad, 0]]
		_expect(not Campaign.is_result(told), "and in a result")
	var extra := _begin(6).to_data().duplicate(true)
	extra["roster"][0]["power"] = 9.0
	_expect(Campaign.from_data(extra) == null, "nothing else can be added")
	_expect(Fighter.new({"id": "ankylo", "hex": Vector2i.ZERO, "gear": {}, "boss": true, "name": "The Colossus of X"}, 1).display_name == "The Colossus of X", "a boss keeps its own")

	# In co-op, only your own.
	var both := Campaign.begin(["strike", "herd"], 6)
	both.saves = false
	_expect(both.act(1, {"type": "rename", "index": 0, "name": "Mine"}) and both.roster[5]["name"] == "Mine" and not both.roster[0].has("name"), "places count a player's own dinos")
	_expect(not both.act(1, {"type": "rename", "index": 3, "name": "Yours"}) and both.roster.filter(func(d: Dictionary) -> bool: return d.has("name")).size() == 1, "a partner's can't be named")
	Campaign.erase_save(Campaign.FIGHT_SAVE)
	Campaign.erase_save()
	if not before.is_empty():
		FileAccess.open(Campaign.SAVE, FileAccess.WRITE).store_buffer(before)


# Names in armies for online battles.
func _test_army_names() -> void:
	var sent := []
	var host := HostGame.new(["A", "B"], [0, 1], 0)
	host.outgoing.connect(func(side: int, message: Dictionary) -> void: sent.append([side, message]))
	host.begin()
	var land: Terrain = host._terrain
	var army := func(seat: int, given: Array) -> Array:
		var spots := land.cells.keys().filter(func(hex: Vector2i) -> bool: return land.in_zone(hex, seat) and land.can_stand(hex, Catalog.tags("raptor")))
		return range(given.size()).map(func(i: int) -> Dictionary:
			var entry := {"id": "raptor", "hex": spots[i], "gear": {}}
			if given[i] != null:
				entry["name"] = given[i]
			return entry)
	for bad in [7, null, ["Bob"]]:
		var entries: Array = army.call(0, [null])
		entries[0]["name"] = bad
		_expect(Match.check_army(entries, 0, land, 900) != "", "%s isn't a name" % [bad])
	var padded: Array = army.call(0, ["Bob"])
	padded[0]["power"] = 9.0
	_expect(Match.check_army(padded, 0, land, 900) != "", "a name doesn't let anything else in")
	padded[0].erase("name")
	_expect(Match.check_army(padded, 0, land, 900) != "", "nor in place of one")
	var mine: Array = army.call(0, ["Bob", null, "[url]Very long and rude", "!!!"])
	var typed := mine.duplicate(true)
	host.receive(0, {"type": "army", "entries": mine})
	host.receive(1, {"type": "army", "entries": army.call(1, [null])})
	_expect(mine == typed, "the player's own list is left alone")
	var starts := sent.filter(func(s: Array) -> bool: return s[1]["type"] == "start")
	_expect(starts.size() == 2 and starts.all(func(s: Array) -> bool:
		return s[1]["armies"][0].map(func(entry: Dictionary) -> Variant: return entry.get("name")) == ["Bob", null, "urlVery long a", null]), "everyone gets clean names")
	_expect(host.game.fighters.map(func(f: Fighter) -> String: return f.display_name) == ["Bob", "Raptor", "urlVery long a", "Raptor", "Raptor"], "and the host plays with them")
	_expect(Fighter.new(typed[2], 0).display_name == "urlVery long a", "a guest cleans them too")


func _test_two_players() -> void:
	var run := Campaign.begin(["strike", "herd"], 6, "gondra")
	run.saves = false
	_expect(run.army(0).size() == 5 and run.army(1).size() == 3, "each player has an army")
	var roster := run.roster.duplicate(true)
	_go_to(run, "ranch")
	# Without any that hatched on the way.
	run.roster = roster
	run.purses.assign([50, 0])
	_expect(not run.act(1, {"type": "buy", "index": 0}), "players only spend their own gold")
	run.purses.assign([50, 50])
	_expect(run.act(0, {"type": "sell", "index": 0}) and run.army(0).size() == 4 and run.army(1).size() == 3, "players only sell their own dinos")
	_expect(run.act(1, {"type": "buy", "index": 1}) and run.roster[-1]["owner"] == 1 and run.purses[0] > 50, "purchases go to the buyer")
	for i in 20:
		run.purses[1] = 99
		run.act(1, {"type": "reroll"})
		run.act(1, {"type": "buy", "index": 0})
	_expect(run.army(1).size() == Campaign.ARMY_LIMIT[2], "armies have a limit")
	_expect(run.act(1, {"type": "sell", "index": 7}) and not run.act(1, {"type": "sell", "index": 7}), "places count a player's own dinos")
	var again := Campaign.from_data(bytes_to_var(var_to_bytes(run.to_data())))
	_expect(again != null and again.players == 2 and again.world == run.world and again.roster == run.roster and again.purses == run.purses, "two players survive sending")

	var alone := _begin(9)
	var both := Campaign.begin(["strike", "herd"], 9, alone.world_id)
	both.saves = false
	for each in [alone, both]:
		each.travel(0)
	var strength := func(wave: Array) -> float: return wave.reduce(func(sum: float, e: Dictionary) -> float: return sum + Catalog.cost(e["id"]) + Gear.value(e["gear"]), 0.0)
	_expect(strength.call(both.make_wave()) > strength.call(alone.make_wave()) * 1.3, "two players face more")
	var gold := both.purses.duplicate()
	both.finish_fight(true, [0, 5])
	_expect(both.purses[0] - gold[0] == both.purses[1] - gold[1] and both.purses[0] > gold[0], "both players are paid")


# A mission on flat grass with one raptor at each place.
func _stage(objective: String, mine: Array, theirs: Array) -> Mission:
	var land := Terrain.new()
	for hex in Terrain.hexes():
		land.cells[hex] = Terrain.GRASS
		land.heights[hex] = 1
	var game := Mission.new(land, 1, objective)
	for hex in mine:
		game.add(Fighter.new({"id": "raptor", "hex": hex, "gear": {}}, 0))
	for hex in theirs:
		game.add(Fighter.new({"id": "raptor", "hex": hex, "gear": {}}, 1))
	return game


# End activations until a new turn starts or the battle is over.
func _pass_turn(game: Mission) -> void:
	var turn := game.turn
	while game.turn == turn and game.winner == Match.PLAYING:
		game.apply(game.timeout_command(), game.side)


func _test_objectives() -> void:
	var game := _stage("demolition", [Vector2i(18, 5), Vector2i(18, 21)], [Vector2i(23, 13)])
	_expect(not game.reachable(game.fighters[0]).has(game.sites[0]), "reactors are in the way")
	game.start()
	game.apply({"type": "interact", "unit": 0}, 0)
	_expect(game.planted == [true, false] and game.winner == Match.PLAYING, "a charge goes off")
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 2}, 1)
	_expect(game.check({"type": "interact", "unit": 0}, 0) != "", "one action each a turn")
	game.apply({"type": "interact", "unit": 1}, 0)
	_expect(game.winner == 0, "both reactors win it")

	game = _stage("demolition", [Vector2i(0, 13)], [Vector2i(23, 13)])
	game.start()
	_expect(game.check({"type": "interact", "unit": 0}, 0) != "", "charges need a reactor")
	for i in game.turn_limit:
		_pass_turn(game)
	_expect(game.winner == 1, "running out of time loses")

	game = _stage("defend", [Vector2i(0, 13)], [Vector2i(13, 13)])
	game.start()
	for i in 3:
		_pass_turn(game)
	_expect(game.winner == 1 and game.breaches == 3, "three breaches lose the post")
	game = _stage("defend", [Vector2i(13, 13)], [Vector2i(23, 13)])
	game.start()
	for i in game.turn_limit:
		_pass_turn(game)
	_expect(game.winner == 0, "holding out wins")

	game = _stage("escort", [Vector2i(7, 2)], [Vector2i(0, 13)])
	game.add(Fighter.new({"id": "convoy", "hex": Vector2i(21, 13), "gear": {}}, 0))
	game.start()
	_expect(not game.can_attack(game.convoy, game.fighters[1], Vector2i(1, 13)), "the convoy can't attack")
	game.apply({"type": "move", "unit": 2, "hex": Vector2i(23, 13)}, 0)
	_expect(game.winner == 0, "the convoy gets through")
	game = _stage("escort", [Vector2i(7, 2)], [Vector2i(0, 13)])
	game.add(Fighter.new({"id": "convoy", "hex": Vector2i(21, 13), "gear": {}}, 0))
	game.start()
	game.convoy.hp = 0.0
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(game.winner == 1, "losing the convoy loses")

	game = _stage("uplink", [Vector2i(13, 4), Vector2i(13, 13)], [Vector2i(13, 22)])
	game.start()
	for i in 5:
		_pass_turn(game)
	_expect(game.winner == 0 and game.points == [10, 5], "uplinks score each turn")

	game = _stage("rescue", [Vector2i(19, 13), Vector2i(0, 13)], [Vector2i(20, 22)])
	game.start()
	game.apply({"type": "interact", "unit": 0}, 0)
	_expect(game.carrier == game.fighters[0] and game.move_points(game.carrier) == 4, "the carrier is slowed")
	game.apply({"type": "end", "unit": 0}, 0)
	game.apply({"type": "end", "unit": 2}, 1)
	game.carrier.hp = 0.0
	game.apply({"type": "end", "unit": 1}, 0)
	_expect(game.carrier == null and game.egg == Vector2i(19, 13) and game.obstacles.has(game.egg), "a fallen carrier drops the egg")
	game = _stage("rescue", [Vector2i(6, 13)], [Vector2i(20, 22)])
	game.egg = Vector2i(7, 13)
	game.start()
	game.apply({"type": "interact", "unit": 0}, 0)
	while game.side == 1:
		game.apply(game.timeout_command(), 1)
	game.apply({"type": "move", "unit": 0, "hex": Vector2i(4, 13)}, 0)
	_expect(game.winner == 0, "bringing the egg home wins")

	game = _stage("boss", [Vector2i(5, 13)], [Vector2i(20, 13), Vector2i(20, 4)])
	game.fighters[1].boss = true
	game.start()
	game.fighters[1].hp = 0.0
	game.apply({"type": "end", "unit": 0}, 0)
	_expect(game.winner == 0, "only the boss has to fall")

	# Reinforcements.
	game = _stage("defend", [Vector2i(5, 13)], [Vector2i(20, 13)])
	var wave: Array[Dictionary] = [{"id": "compy", "gear": {}, "late": true}]
	_expect(game.deploy(wave, 0, 1).is_empty(), "reinforcements are held back")
	game.start()
	game.fighters[1].hp = 0.0
	_pass_turn(game)
	_expect(game.fighters.size() == 3 and game.fighters[2].side == 1 and game.fighters[2].ready, "in a siege they land the next turn")
	wave = [{"id": "compy", "gear": {}, "late": true}, {"id": "compy", "gear": {}, "late": true}]
	game = _stage("defend", [Vector2i(5, 13)], [Vector2i(20, 13)])
	game.deploy(wave, 0, 1)
	game.start()
	game.fighters[1].hp = 0.0
	_pass_turn(game)
	game.apply({"type": "end", "unit": 2}, 1)
	game.fighters[2].hp = 0.0
	_pass_turn(game)
	_expect(game.winner == Match.PLAYING and game.arrivals.keys() == [4], "the fight goes on while more are coming")
	# Everywhere else the whole enemy is there from the start.
	var run := Campaign.begin(["strike"], 5)
	run.saves = false
	for continent in WorldAtlas.BOSS_GEAR.size():
		run.continent = continent
		for objective: String in Objective.TYPES:
			var land := Terrain.new()
			land.generate(continent + 1)
			run.row = 0
			run.stop().merge({"kind": "boss" if objective == "boss" else "fight", "objective": objective}, true)
			var army := run.make_wave()
			var fight := Mission.new(land, 1, objective)
			var here := fight.deploy(army, 0, 1).filter(func(entry: Dictionary) -> bool: return entry["id"] != "convoy")
			_expect(fight.arrivals.is_empty() == (objective != "defend") and (here.size() == army.size()) == (objective != "defend"), "waves only when defending (%s, continent %d)" % [objective, continent + 1])
			var places := {}
			for entry in here:
				places[entry["hex"]] = true
			_expect(places.size() == here.size(), "and there is room for them all (%s)" % objective)


# Defending: a camp around the post with room for everyone, and landings close by on all sides.
func _test_siege() -> void:
	for map_seed in range(1, 41):
		var land := Terrain.new()
		land.generate(map_seed)
		for players in [1, 2]:
			var what := " (map %d, %d players)" % [map_seed, players]
			var game := Mission.new(land, 1, "defend")
			var wave: Array[Dictionary] = []
			for i in 10:
				wave.append({"id": ["compy", "trex", "ptera"][i % 3], "gear": {}, "late": i >= 4})
			var placed := game.deploy(wave, 0, map_seed)
			var army: Array[Dictionary] = []
			for i in Campaign.ARMY_LIMIT[players] * players:
				army.append({"id": "trike", "hex": Vector2i(2, 13), "gear": {}, "owner": i % players})
			game.seat(army, placed, players)
			var hexes := army.map(func(dino: Dictionary) -> Vector2i: return dino["hex"])
			_expect(game.can_seat(army, hexes, placed, players), "a full army fits in the camp" + what)
			for entry in placed:
				var gap: int = hexes.map(func(hex: Vector2i) -> int: return Hex.distance(hex, entry["hex"])).min()
				_expect(gap >= 2 and not hexes.has(entry["hex"]), "nobody starts on top of the enemy" + what)
			_expect(game.landings.keys() == [2, 3, 4, 5] and game.next_landing() == {"turn": 2, "hex": game.landings[2], "count": 2}, "groups land four turns running" + what)
			for i in army.size():
				game.add(Fighter.new(army[i], 0))
			for entry in placed:
				game.add(Fighter.new(entry, 1))
			for f in game.fighters:
				f.max_hp = 9999.0
				f.hp = 9999.0
			game.start()
			_pass_turn(game)
			_expect(game.fighters.size() == army.size() + 6 and game.next_landing().get("turn") == 3, "the first group is down" + what)
			for f: Fighter in game.fighters.slice(-2):
				_expect(Hex.distance(f.hex, game.landings[2]) <= 4 and game._is_outside(f.hex), "where the marker was" + what)
		# The camp is only for this mission.
		Mission.new(land, 1, "uplink")
		_expect(land.in_zone(Vector2i(1, 13), 0) and not land.in_zone(Terrain.MIDDLE, 0), "other missions start at the edge")


# Online play uses plain Match, which still has to end by elimination or in a draw.
func _test_online_rules_unchanged() -> void:
	var land := Terrain.new()
	land.generate(3)
	var game := Match.new(land, 1)
	_expect(game.obstacles.is_empty() and Match.check_army([{"id": "convoy", "hex": Vector2i(2, 2), "gear": {}}], 0, land, 99) != "", "no convoys online")
	var open := land.cells.keys().filter(land.is_open)
	game.add(Fighter.new({"id": "raptor", "hex": open[0], "gear": {}}, 0))
	game.add(Fighter.new({"id": "raptor", "hex": open[-1], "gear": {}}, 1))
	game.start()
	while game.winner == Match.PLAYING:
		game.apply(game.timeout_command(), game.side)
	_expect(game.winner == Match.DRAW and game.turn == Match.MAX_TURNS, "a match that runs out of turns is a draw")
