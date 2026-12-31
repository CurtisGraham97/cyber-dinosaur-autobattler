extends SceneTree
# Team colours: that every dino is painted online at every stage, gear and all, and that
# nobody is painted when playing alone.
#
#   godot --headless --path . --script tests/test_team_paint.gd

# Gear for each of Figure.STAGES, with every kind of attachment among them.
const GEARS := [{}, {"laser": 1}, {"rockets": 1, "shield": 1}, {"laser": 2, "armour": 1}, {"laser": 3, "armour": 3, "shield": 2, "flesh": 2, "bomb": 1}]

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var battle: Battle = load("res://scenes/main.tscn").instantiate()
	root.add_child(battle)
	battle.terrain.generate(1)
	for online in [false, true]:
		battle.online = NetSession.new() if online else null
		for id in GearRig.BODIES:
			for i in GEARS.size():
				battle._show_fighter(Fighter.new({"id": id, "hex": Vector2i(5, 5), "gear": GEARS[i]}, 1))
				var figure := battle.units[-1].figure
				_expect(Figure.stage(GEARS[i]) == i, "gear for stage %d" % i)
				_check(figure, "%s, stage %d" % [id, i], online)
				battle._clear_units()
		if online:
			battle.online.free()
			battle.online = null
	battle.free()
	print("ALL PASSED" if failures == 0 else "%d FAILED" % failures)
	quit(failures)


func _check(figure: Figure, what: String, online: bool) -> void:
	var red := Unit.side_color(1)
	var skins := 0
	var gear := 0
	for part: MeshInstance3D in figure._model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var plain := part.mesh.surface_get_material(i) as BaseMaterial3D
			var paint := part.get_surface_override_material(i)
			if not online:
				_expect(paint == null, "%s keeps its own %s alone" % [what, plain.resource_name])
				continue
			if plain.albedo_texture != null and not "Tuft" in plain.resource_name:
				skins += 1
				_expect(paint is ShaderMaterial and paint.get_shader_parameter("paint") != null and paint.get_shader_parameter("color") == red, "%s has its %s painted" % [what, plain.resource_name])
			elif plain.resource_name.ends_with("_glow"):
				gear += 1
				_expect(paint is BaseMaterial3D and paint.emission == red, "%s has %s lit" % [what, plain.resource_name])
			elif plain.resource_name.ends_with("_steel"):
				gear += 1
				_expect(paint is ShaderMaterial and paint.get_shader_parameter("color") == red, "%s has %s painted" % [what, plain.resource_name])
	if online:
		_expect(skins > 0, "%s has a skin" % what)
		_expect((gear > 0) == not what.ends_with("stage 0"), "%s has painted gear only if it has gear" % what)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAILED: ", what)
