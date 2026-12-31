class_name Figure
extends Node3D
# A unit's 3D body on the board: its dino model, or a plain token
# if there is no model yet. Models follow docs/dino_asset_spec.md.

const HOVER := 3.0  # How high flying dinos float, in metres.
const MODEL := "res://assets/models/%s/%s.glb"
# The more is fitted to a dino, the more of it is machine. How much it takes, as counted by
# Gear.count, to reach each stage, and what the model of that stage is called.
const STAGES := [[0, "%s"], [1, "%s_tier1"], [2, "%s_tier2"], [3, "%s_tier3"], [4, "%s_mech"]]
# What a dino leaves behind, if it has any yet: the bones as they lie at the end of its
# death clip, in the same place and size as the model.
const BONES := "res://assets/models/%s/%s_bones.glb"
const BONES_LIFT := 0.22  # They lie in the blood, not under it.
const SINK_TIME := 1.4  # How long the body takes to go, leaving the bones.
# Models are true to life, from 1 m to 22 m long, so they are scaled to fit the board:
# this many metres long (or wide) per point of the catalog's size.
const LENGTH_PER_SIZE := 0.36
# Units cross the board faster than a real walk, so hurry the clip along.
const WALK_SPEED := 2.5
# Feet stand just clear of the highlights on the ground.
const FLOOR := 0.12
# Bosses are drawn this much larger.
const BOSS_SCALE := 1.45

# Meshes are slow to generate, so tokens of the same size share them.
static var _mesh_cache := {}

# In metres.
var height := 3.0
var radius := 1.0

var _body_material := StandardMaterial3D.new()
var _selected: MeshInstance3D
var _stunned: MeshInstance3D
var _shield: MeshInstance3D
# How far the body floats above the ground.
var lift := 0.0
var _pivot := Node3D.new()
# The bombs it carries, if any, until they are used.
var _bombs: Node3D
var _animations: AnimationPlayer
var _model: Node3D
var _bones_path := ""
var _bones: Node3D


func setup(f: Fighter) -> void:
	var size: float = Catalog.get_type(f.type_id)["size"] * (BOSS_SCALE if f.boss else 1.0)
	var color: Color = Catalog.get_type(f.type_id)["color"]
	if f.side > 0:
		color = color.lerp(Unit.side_color(f.side), 0.45)
	radius = size * 0.08
	lift = HOVER if "flying" in f.tags else 0.0
	add_child(_pivot)
	face(Vector2.RIGHT if f.side == 0 else Vector2.LEFT)

	var meshes := _meshes_for(radius)
	var scene := model_for(f.type_id, f.gear)
	if f.type_id == "convoy":
		height = _add_truck(color)
	elif scene != null:
		height = _add_model(scene, size * LENGTH_PER_SIZE, lift + FLOOR, f)
	else:
		height = lift + FLOOR + radius * 2.6
		_body_material.albedo_color = color
		_body_material.emission = Color.WHITE
		_add(meshes["body"], height - radius * 1.3, _body_material)
		# A faint copy drawn through everything, so terrain never fully hides a unit.
		var ghost := _glow(Color(color, 0.35))
		ghost.no_depth_test = true
		_add(meshes["body"], height - radius * 1.3, ghost)

	_selected = _add(meshes["selected"], 0.25, _glow(Unit.side_color(f.side)))
	_stunned = _add(meshes["stunned"], height, _glow(Color(1.0, 0.9, 0.2)))
	_shield = _add(meshes["shield"], height - radius * 1.3, _glow(Color(0.4, 0.9, 1.0, 0.3)))


# How far along STAGES a dino with this gear is, from 0 for all flesh.
static func stage(gear: Dictionary) -> int:
	var at := 0
	while at + 1 < STAGES.size() and Gear.count(gear) >= STAGES[at + 1][0]:
		at += 1
	return at


# A dino's model for its gear, or the nearest stage before it that can be loaded. Null if
# there is none, or if the imported files are damaged.
static func model_for(id: String, gear: Dictionary) -> PackedScene:
	for i in range(stage(gear), -1, -1):
		var path: String = MODEL % [id, STAGES[i][1] % id]
		var scene: PackedScene = load(path) if ResourceLoader.exists(path) else null
		if scene != null:
			return scene
	return null


func refresh(u: Unit) -> void:
	if _bones != null:
		return
	_selected.visible = u.selected
	_stunned.visible = u.fighter.stunned
	_shield.visible = u.shown["shield"] > 0.0
	if _bombs != null:
		_bombs.visible = u.fighter.armed


# Leave only the body, for portraits.
func clear_marks() -> void:
	for mark in [_selected, _stunned, _shield]:
		mark.visible = false


# Turn to look along a direction on the ground.
func face(direction: Vector2) -> void:
	if direction != Vector2.ZERO:
		_pivot.rotation.y = -direction.angle()


# Play a clip if the model has it. Returns its length in seconds, or 0.
func play(clip: String) -> float:
	if _animations == null or not _animations.has_animation(clip):
		return 0.0
	_animations.play(clip, 0.15, WALK_SPEED if clip == "walk" else 1.0)
	var length := _animations.get_animation(clip).length
	if clip == "death":
		# Flyers fall out of the air.
		create_tween().tween_property(_pivot, "position:y", -lift, length * 0.5).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	return length


# Once dead: the body sinks away over `time` seconds and its bones stay. Without bones it
# just goes.
func leave_bones(time := SINK_TIME) -> void:
	if _bones != null:
		return
	if _bones_path == "" or not ResourceLoader.exists(_bones_path):
		visible = false
		return
	_bones = (load(_bones_path) as PackedScene).instantiate()
	add_child(_bones)
	# Their colours are painted on the mesh, which importing doesn't turn on.
	for mesh: MeshInstance3D in _bones.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			(mesh.mesh.surface_get_material(i) as BaseMaterial3D).vertex_color_use_as_albedo = true
	var place := _model.transform
	place.origin.y = BONES_LIFT
	_bones.transform = Transform3D(_pivot.basis, Vector3.ZERO) * place
	clear_marks()
	if time <= 0.0:
		_pivot.visible = false
		return
	# The faint copy drawn through the ground would show it going down.
	for mesh: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		mesh.material_overlay = null
	var sink := create_tween()
	sink.tween_property(_pivot, "position:y", _pivot.position.y - height, time).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_SINE)
	sink.tween_callback(_pivot.hide)


func flash() -> void:
	_body_material.emission_enabled = true
	await get_tree().create_timer(0.12, false).timeout
	_body_material.emission_enabled = false


# A node's transform relative to one of its ancestors.
func _transform_in(node: Node3D, ancestor: Node3D) -> Transform3D:
	var total := Transform3D.IDENTITY
	while node != ancestor:
		total = node.transform * total
		node = node.get_parent()
	return total


# An armoured truck facing along x. Returns its height.
func _add_truck(color: Color) -> float:
	var dark := _material(Color(0.12, 0.13, 0.17))
	for part in [
		[Vector3(3.6, 1.7, 2.2), Vector3(-0.7, 2.1, 0), _material(color)],
		[Vector3(1.4, 1.3, 2.0), Vector3(1.9, 1.9, 0), _material(color.darkened(0.25))],
		[Vector3(0.1, 0.5, 1.7), Vector3(2.62, 2.15, 0), _glow(Color(0.4, 0.95, 1.0))],
		[Vector3(5.4, 0.4, 2.0), Vector3(0, 1.1, 0), dark],
	]:
		var box := BoxMesh.new()
		box.size = part[0]
		_add_part(box, part[1], part[2])
	for x in [-1.9, -0.5, 1.8]:
		for z in [-1.0, 1.0]:
			var wheel := CylinderMesh.new()
			wheel.top_radius = 0.6
			wheel.bottom_radius = 0.6
			wheel.height = 0.5
			_add_part(wheel, Vector3(x, 1.0, z), dark).rotation.x = PI / 2.0
	return 2.8 + FLOOR


func _add_part(mesh: Mesh, at: Vector3, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = at + Vector3(0, FLOOR - 0.4, 0)
	_pivot.add_child(node)
	return node


# Returns the height of the model once scaled.
func _add_model(scene: PackedScene, length: float, y: float, f: Fighter) -> float:
	var model: Node3D = scene.instantiate()
	_pivot.add_child(model)
	_model = model
	_bones_path = BONES % [f.type_id, f.type_id]
	var bounds := AABB()
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var box := _transform_in(mesh, model) * mesh.get_aabb()
		bounds = box if bounds.size == Vector3.ZERO else bounds.merge(box)
		var ghost := _glow(Color(1.0, 1.0, 1.0, 0.12))
		ghost.no_depth_test = true
		# But not over its own gear.
		ghost.stencil_mode = BaseMaterial3D.STENCIL_MODE_CUSTOM
		ghost.stencil_flags = BaseMaterial3D.STENCIL_FLAG_READ
		ghost.stencil_compare = BaseMaterial3D.STENCIL_COMPARE_NOT_EQUAL
		ghost.stencil_reference = GearRig.STENCIL
		mesh.material_overlay = ghost
	# After measuring the body, so weapons don't shrink the dino.
	var top := maxf(bounds.end.y, GearRig.attach(model, f.type_id, f.gear))
	_bombs = model.find_child("bomb", true, false) as Node3D
	# Fit the longest side, which is the wingspan for flyers.
	var ratio := length / maxf(maxf(bounds.size.x, bounds.size.z), 0.01)
	model.scale = Vector3.ONE * ratio
	model.position = Vector3(-bounds.get_center().x * ratio, y, 0)

	var players := model.find_children("*", "AnimationPlayer", true, false)
	if not players.is_empty():
		_animations = players[0]
		for clip in ["idle", "walk"]:
			if _animations.has_animation(clip):
				_animations.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
		# Go back to idle after one-off clips, but stay down after dying.
		_animations.animation_finished.connect(func(clip: StringName) -> void:
			if clip != &"death":
				play("idle"))
		play("idle")
	return y + top * ratio

func _add(mesh: Mesh, y: float, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position.y = y
	add_child(node)
	return node


static func _meshes_for(body_radius: float) -> Dictionary:
	if _mesh_cache.has(body_radius):
		return _mesh_cache[body_radius]
	var body := CapsuleMesh.new()
	body.radius = body_radius
	body.height = body_radius * 2.6
	body.radial_segments = 24
	var bubble := SphereMesh.new()
	bubble.radius = body_radius * 1.6
	bubble.height = body_radius * 3.2
	bubble.radial_segments = 24
	bubble.rings = 12
	var meshes := {
		"body": body, "shield": bubble,
		"selected": _ring(2.0, 2.35), "stunned": _ring(body_radius, body_radius + 0.4),
	}
	_mesh_cache[body_radius] = meshes
	return meshes


static func _ring(inner: float, outer: float) -> TorusMesh:
	var ring := TorusMesh.new()
	ring.inner_radius = inner
	ring.outer_radius = outer
	ring.rings = 24
	ring.ring_segments = 8
	return ring


func _material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	return material


func _glow(color: Color) -> StandardMaterial3D:
	var material := _material(color)
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if color.a < 1.0:
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return material
