extends SceneTree
# Every attachment and tech model loads with the parts GearRig needs, and every dino wears them:
#   godot --headless --path . --script tests/test_gear.gd

const WEAPONS := ["laser", "rockets", "shredder", "plasma"]
const PARTS := {"shield": ["left", "right"], "flesh": ["left", "right"], "bomb": ["left", "right"], "implant": ["module"], "armour": ["band_0", "band_1", "band_2"]}

var _failures := 0


func _initialize() -> void:
	_test_models()
	_test_stages()
	for id in Catalog.TYPES:
		_test_dino(id)
	_test_plating()
	_test_boss_parts()
	_test_missing()
	_test_portraits()
	print("ALL PASSED" if _failures == 0 else "%d FAILED" % _failures)
	quit(_failures)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		print("FAILED: ", what)


func _test_models() -> void:
	for item in Gear.ITEMS:
		for tier in range(1, Gear.max_tier(item) + 1):
			var path := GearRig.MODEL % [item, item, tier]
			_check_model(path, PARTS.get(item, ["gun", "post"]))
	for id in Tech.TYPES:
		_check_model(GearRig.TECH_MODEL % id, [])


func _check_model(path: String, parts: Array) -> void:
	_expect(ResourceLoader.exists(path), path + " exists")
	if not ResourceLoader.exists(path):
		return
	var scene: Node = load(path).instantiate()
	for part in parts:
		_expect(scene.has_node(part), "%s has a %s" % [path, part])
	var triangles := 0
	for mesh: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			triangles += mesh.mesh.surface_get_array_index_len(i) / 3
	_expect(triangles > 0 and triangles < 5000, "%s has %d triangles" % [path, triangles])
	scene.free()


# The more a dino carries, the more mechanical its model, and every stage moves like the first.
func _test_stages() -> void:
	var fits := [{}, {"laser": 1}, {"laser": 1, "shield": 1}, {"laser": 3}, {"laser": 2, "armour": 1, "implant": 1}, {"plasma": 3, "shield": 3, "armour": 3, "flesh": 3, "bomb": 3, "implant": 1}]
	_expect(fits.map(Gear.count) == [0, 1, 2, 3, 4, 16], "attachments and upgrades are counted together")
	_expect(fits.map(Figure.stage) == [0, 1, 2, 3, 4, 4], "each one is a stage, up to the full machine")
	for id in GearRig.BODIES:
		var clips := []
		for i in Figure.STAGES.size():
			var path: String = Figure.MODEL % [id, Figure.STAGES[i][1] % id]
			_expect(ResourceLoader.exists(path), path + " exists")
			_expect(Figure.model_for(id, fits[i]) == load(path), "%s at stage %d uses its own model" % [id, i])
			var model: Node3D = load(path).instantiate()
			var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
			_expect(skeleton.find_bone(GearRig.BONE) != -1, path + " has a weapon mount")
			var found := Array(model.find_children("*", "AnimationPlayer", true, false)[0].get_animation_list())
			if i == 0:
				clips = found
			_expect(found == clips, path + " has the same clips as the living dino")
			model.free()


func _test_dino(id: String) -> void:
	for tier in range(1, Gear.MAX_TIER + 1):
		for weapon in WEAPONS:
			var gear := {weapon: tier, "shield": tier, "armour": tier, "flesh": tier, "bomb": tier, "implant": 1}
			var what := "%s with %s %d" % [id, weapon, tier]
			var model: Node3D = load(Figure.MODEL % [id, id]).instantiate()
			var top := GearRig.attach(model, id, gear)
			_expect(top > 0.0, what + " has its weapon above the ground")
			var followers := model.find_children("*", "BoneAttachment3D", true, false)
			_expect(followers.size() == (2 if GearRig.PLATED.has(id) else 1), what + " has one mount, and one for any plating")
			if not followers.is_empty():
				_check_worn(model, followers[0], gear, what)
			model.free()
	# The same through the game's own path.
	var figure := Figure.new()
	figure.setup(Fighter.new({"id": id, "hex": Vector2i.ZERO, "gear": {"laser": 1}}, 0))
	var guns := figure.find_children("gun*", "MeshInstance3D", true, false)
	_expect(guns.size() == 2 and is_equal_approx(guns[0].position.z, -guns[1].position.z), "a %s figure has a laser on each side" % id)
	figure.free()
	for gear in [{}, {"rockets": 3, "shield": 3, "armour": 3, "flesh": 3, "bomb": 3}]:
		_test_shield(id, gear)


# The shield goes around all of a dino, and what it carries. The ptera's is made for the pose
# it hovers in, not the one it is measured in here.
func _test_shield(id: String, gear: Dictionary) -> void:
	if Figure.SHIELD_FITS.has(id):
		return
	var figure := Figure.new()
	figure.setup(Fighter.new({"id": id, "hex": Vector2i.ZERO, "gear": gear}, 0))
	var furthest := 0.0
	for mesh: MeshInstance3D in figure._model.find_children("*", "MeshInstance3D", true, false):
		var place := figure._shield.transform.affine_inverse() * figure._transform_in(mesh, figure._pivot)
		for point: Vector3 in mesh.mesh.get_faces():
			furthest = maxf(furthest, (place * point).length())
	_expect(furthest > 0.4 and furthest < 0.5, "%s with %d attachments is inside its shield" % [id, gear.size()])
	figure.free()


func _check_worn(model: Node3D, follower: BoneAttachment3D, gear: Dictionary, what: String) -> void:
	_expect(follower.bone_name == GearRig.BONE, what + " follows the mount bone")
	var holder := follower.get_child(0)
	for item in gear:
		_expect(holder.has_node(NodePath(item)), "%s wears %s" % [what, item])
	# At rest the bone and the holder cancel out, leaving gear level and facing along x.
	var skeleton: Skeleton3D = follower.get_parent()
	var total := skeleton.get_bone_global_rest(skeleton.find_bone(GearRig.BONE)) * (holder as Node3D).transform
	var node: Node3D = skeleton
	while node != model:
		total = node.transform * total
		node = node.get_parent()
	_expect(total.basis.is_equal_approx(Basis.IDENTITY), what + " faces forward")


# The trike's implant plates its frill at every stage, following its head, and nothing else does.
func _test_plating() -> void:
	for id in GearRig.BODIES:
		for stage in Figure.STAGES.size():
			for fitted in [false, true]:
				var what := "%s, stage %d, %s implant" % [id, stage, "with" if fitted else "without"]
				var model: Node3D = load(Figure.MODEL % [id, Figure.STAGES[stage][1] % id]).instantiate()
				GearRig.attach(model, id, {"implant": 1} if fitted else {"laser": 1})
				var plating: BoneAttachment3D = model.find_child("Plating", true, false)
				_expect((plating != null) == (fitted and GearRig.PLATED.has(id)), what + " is plated only if it should be")
				if plating != null:
					_expect(plating.bone_name == GearRig.PLATED[id], what + " has plates that follow the right bone")
					var place := Transform3D.IDENTITY
					var node: Node3D = plating.get_child(0)
					while node != model:
						place = node.transform * place
						node = node.get_parent()
					_expect(place.is_equal_approx(Transform3D.IDENTITY), what + " has plates where they were made to go")
				model.free()


# Each boss with a part of its own wears it in the fight and in its pictures, and nobody else does.
func _test_boss_parts() -> void:
	var bosses := {}
	for world in WorldAtlas.WORLDS.values():
		for land in world["continents"]:
			bosses[land["boss"][1]] = land["boss"][0]
	for boss in GearRig.BOSS_PARTS:
		_expect(bosses.has(boss), "%s is a boss" % boss)
		_expect(ResourceLoader.exists(GearRig.BOSS_PARTS[boss][0]) and ResourceLoader.exists(GearRig.BOSS_PARTS[boss][2]), "%s has a part to wear, and bones" % boss)
	for case in [["Ironhorn", {"boss": true, "name": "Ironhorn"}, true], ["its picture", {"look": "Ironhorn"}, true],
			["another boss", {"boss": true, "name": "Rimehorn"}, false], ["a player's dino of that name", {"name": "Ironhorn"}, false], ["a plain trike", {}, false]]:
		var figure := Figure.new()
		root.add_child(figure)
		figure.setup(Fighter.new({"id": "trike", "hex": Vector2i.ZERO, "gear": {"flesh": 1}}.merged(case[1]), 1))
		var part: BoneAttachment3D = figure.find_child("BossPart", true, false)
		_expect((part != null) == case[2], "%s has iron horns only if it should" % case[0])
		if part != null:
			_expect(part.bone_name == "head", "%s has horns that follow its head" % case[0])
			figure.leave_bones(0.0)
			_expect(figure._bones.scene_file_path == GearRig.BOSS_PARTS["Ironhorn"][2], "%s leaves bones with iron horns" % case[0])
		figure.free()


# Things without a mount or a model are left alone.
func _test_missing() -> void:
	var bare := Node3D.new()
	_expect(GearRig.attach(bare, "trex", {"laser": 1}) == 0.0, "a model without a skeleton is skipped")
	bare.add_child(Skeleton3D.new())
	_expect(GearRig.attach(bare, "trex", {"laser": 1}) == 0.0, "a skeleton without the bone is skipped")
	_expect(GearRig.attach(bare, "convoy", {"laser": 1}) == 0.0, "an unmeasured unit is skipped")
	bare.free()


func _test_portraits() -> void:
	var portraits := Portraits.new()
	root.add_child(portraits)
	_expect(portraits.texture("trex") == portraits.dino_texture({"id": "trex", "gear": {}}), "a bare dino is pictured once")
	var armed := portraits.dino_texture({"id": "trex", "gear": {"laser": 1, "shield": 2}})
	_expect(armed != portraits.texture("trex"), "gear gives a new picture")
	_expect(armed == portraits.dino_texture({"id": "trex", "gear": {"shield": 2, "laser": 1}}), "the order of gear doesn't matter")
	for id in Gear.ITEMS.keys() + Tech.TYPES.keys():
		_expect(portraits.item_texture(id) != null, "a picture of " + id)
	_expect(portraits.item_texture("laser", 3) != portraits.item_texture("laser", 1), "each tier has a picture")
	portraits.free()
