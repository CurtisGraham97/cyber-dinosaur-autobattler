extends SceneTree
# Shots and explosions: that every weapon has its models, that shots leave from the guns, and
# that everything clears up after itself.
#
#   godot --headless --path . --script tests/test_effects.gd

const PARTS := ["flash", "fire", "smoke", "spark", "shard", "arc", "ring", "pool"]

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	_test_models()
	await _test_shots()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


func _test_models() -> void:
	for item in Gear.ITEMS:
		if Gear.is_weapon(item):
			_expect(Effects.SHOTS.has(item), "%s can be shot" % item)
			_expect(ResourceLoader.exists(Effects.MODEL % ("muzzle_" + item)), "%s flashes" % item)
	var ids := ["trail", "shot_bomb", "blast_dust", "blast_bomb", "blast_kamikaze"]
	for kind in Effects.SHOTS:
		ids.append("blast_" + kind)
		if not Effects.SHOTS[kind].has("beam"):
			ids.append("shot_" + kind)
		for list in ["volleys", "size", "blast"]:
			_expect(Effects.SHOTS[kind][list].size() == Gear.MAX_TIER, "%s has a %s for every tier" % [kind, list])
	for id: String in ids:
		if not ResourceLoader.exists(Effects.MODEL % id):
			_expect(false, "there is a %s" % id)
			continue
		var node := Effects._make(id)
		_expect(node.get_child_count() > 0, "%s has something in it" % id)
		if id.begins_with("blast_"):
			for part in node.get_children():
				_expect(part is MeshInstance3D and part.name.get_slice("_", 0) in PARTS, "%s: %s knows how to move" % [id, part.name])
		node.free()


func _unit(id: String, hex: Vector2i, side: int, gear := {}) -> Unit:
	var u := Unit.new()
	u.setup(Fighter.new({"id": id, "hex": hex, "gear": gear}, side))
	root.add_child(u.figure)
	root.add_child(u)
	u.figure.position = Board.at(Hex.center(hex), 1.0)
	return u


func _test_shots() -> void:
	var land := Terrain.new()
	land.generate(1)
	var board := Board.new()
	root.add_child(board)
	board.build(land)
	var target := _unit("trike", Vector2i(15, 13), 1)
	for id in Catalog.TYPES:
		for item in ["laser", "rockets", "shredder", "plasma"]:
			var armed := _unit(id, Vector2i(12, 13), 0, {item: 2})
			var from := Effects.muzzles(armed.figure, item)
			_expect(from.size() == 2, "%s has a pair of %s" % [id, item])
			for at in from:
				_expect(at.distance_to(armed.figure.position) < armed.figure.height + 5.0 and at.y > 1.0, "%s's %s is on it, at %s" % [id, item, at])
			armed.figure.free()
			armed.free()
	var dilo := _unit("dilo", Vector2i(12, 13), 0)
	var mouth := Effects.muzzles(dilo.figure, "acid")
	_expect(mouth.size() == 1 and mouth[0].y > 1.0 + dilo.figure.height * 0.4 and mouth[0].x > dilo.figure.position.x, "a dilo spits from its mouth: %s" % [mouth])
	for hit in [true, false]:
		await board.effects.shoot(dilo, target, hit)
		for item in ["laser", "rockets", "shredder", "plasma"]:
			var armed := _unit("trex", Vector2i(12, 13), 0, {item: 3})
			if Effects.SHOTS[item].has("charge"):
				board.effects.charge(armed)
				# Whoever is charging may go away halfway through.
				await create_timer(Effects.SHOTS[item]["charge"] if hit else 0.2).timeout
			await board.effects.shoot(armed, target, hit)
			armed.figure.free()
			armed.free()
	board.effects.blast("kamikaze", Vector3.ZERO, 5.0)
	await board.effects.drop_bomb(Vector3(0, 4, 0), Vector3.ZERO)
	board.effects.blast("bomb", Vector3.ZERO, 5.0)
	_expect(board.effects.get_child_count() > 0, "something is going on")
	await create_timer(Effects.POOL_LIFE + 1.0).timeout
	_expect(board.effects.get_child_count() == 0, "and then it is gone: %d left" % board.effects.get_child_count())


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
