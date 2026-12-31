class_name MissionView
extends Node3D
# Shows a mission's objectives on the board: reactors, the command post and where the enemy lands
# next, uplinks, the egg and the places to reach.

const GOAL_COLOR := Color(1.0, 0.8, 0.2)
# Whole and blown up, from assets/models/convoy/source/build_props.py.
const REACTOR := preload("res://assets/models/reactor/reactor.glb")
const REACTOR_WRECK := preload("res://assets/models/reactor/reactor_wreck.glb")
const DARK := Color(0.16, 0.17, 0.22)

var _mission: Mission
var _board: Board
# One per site.
var _props: Array[Node3D] = []
var _glows: Array[StandardMaterial3D] = []
var _labels: Array[Label3D] = []
var _egg: Node3D
# Where the next group lands in a siege, and which turn it is drawn for.
var _landing: Node3D
var _landing_turn := -1


func setup(mission: Mission, board: Board) -> void:
	_mission = mission
	_board = board
	board.add_child(self)
	for hex in mission.sites:
		if mission.objective == "escort":
			continue
		var prop := Node3D.new()
		prop.position = board.hex_top(hex)
		add_child(prop)
		var glow := _glow(Color.WHITE)
		_props.append(prop)
		_glows.append(glow)
		match mission.objective:
			"demolition":
				_add_reactor(prop)
			"defend":
				_part(prop, _cylinder(1.9, 2.1, 0.4), 0.2, _solid(DARK))
				_part(prop, _cylinder(0.15, 0.2, 7.0), 3.5, glow)
				glow.albedo_color = Board.PLAYER_COLOR
				add_child(board.rings(mission._around(hex), Color(Board.PLAYER_COLOR, 0.8), 0.78, 0.95, 0.12))
			"uplink":
				_add_uplink(prop, glow)
		_labels.append(_label(prop, 8.0))
	var goal := []
	if mission.objective == "escort":
		goal = mission.terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return hex.x >= Mission.EXIT_COL)
	elif mission.objective == "rescue":
		goal = mission.terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return hex.x <= Mission.HOME_COL)
		_egg = _make_egg(_glow(GOAL_COLOR))
		add_child(_egg)
	if not goal.is_empty():
		add_child(board.rings(goal, Color(GOAL_COLOR, 0.6), 0.8, 0.92, 0.12))
	refresh([])


# Match the state of the mission. `units` are the nodes for its fighters.
func refresh(units: Array[Unit]) -> void:
	for i in _props.size():
		match _mission.objective:
			"demolition":
				_labels[i].text = "Destroyed" if _mission.planted[i] else "Reactor"
				_props[i].get_child(0).visible = not _mission.planted[i]
				_props[i].get_child(1).visible = _mission.planted[i]
			"defend":
				_labels[i].text = "Command post"
				_show_landing()
			"uplink":
				var holder := _mission.holders[i]
				var color: Color = {Mission.NOBODY: Color(0.8, 0.8, 0.9), 0: Board.PLAYER_COLOR, 1: Board.ENEMY_COLOR}[holder]
				_glows[i].albedo_color = Color(color, 0.25)
				_glows[i].transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				_labels[i].text = {Mission.NOBODY: "Uplink", 0: "Yours", 1: "Enemy's"}[holder]
				_labels[i].modulate = color
			"rescue":
				_labels[i].text = "Egg" if _mission.carrier == null and _mission.egg == _mission.sites[i] else ""
	if _egg != null:
		_place_egg(_egg, -1 if _mission.carrier == null else _mission.carrier.index, _mission.egg, units)


# Put an egg on its carrier's back, or if that is -1, on the ground.
func _place_egg(egg: Node3D, carrier: int, hex: Vector2i, units: Array[Unit]) -> void:
	var on_back := carrier != -1 and carrier < units.size()
	var holder: Node3D = units[carrier].figure if on_back else self
	if egg.get_parent() != holder:
		egg.reparent(holder, false)
	egg.position = Vector3(0, units[carrier].figure.height, 0) if on_back else _board.hex_top(hex)


func _make_egg(band: Material) -> Node3D:
	var egg := Node3D.new()
	var shell := SphereMesh.new()
	shell.radius = 1.1
	shell.height = 3.0
	_part(egg, shell, 1.5, _solid(Color(0.95, 0.9, 0.75)))
	_part(egg, _cylinder(1.16, 1.16, 0.3), 1.4, band)
	return egg


# Whole and blown up, one of them hidden.
func _add_reactor(prop: Node3D) -> void:
	var working := _model(prop, REACTOR)
	var players := working.find_children("*", "AnimationPlayer", true, false)
	if not players.is_empty():
		players[0].get_animation("idle").loop_mode = Animation.LOOP_LINEAR
		players[0].play("idle")
	_model(prop, REACTOR_WRECK).hide()


func _add_uplink(prop: Node3D, glow: Material) -> void:
	_part(prop, _cylinder(2.1, 2.2, 0.3), 0.15, _solid(DARK))
	_part(prop, _cylinder(2.0, 2.0, 7.0), 3.5, glow)


func _is_reactor(hex: Vector2i) -> bool:
	return _mission.objective == "demolition" and hex in _mission.sites


# Mark where the next group of enemies lands, and when.
func _show_landing() -> void:
	var next := _mission.next_landing()
	if next.get("turn", -1) == _landing_turn:
		return
	_landing_turn = next.get("turn", -1)
	if _landing != null:
		_landing.queue_free()
		_landing = null
	if next.is_empty():
		return
	_landing = Node3D.new()
	add_child(_landing)
	_landing.add_child(_board.rings(_mission._around(next["hex"]), Color(Board.ENEMY_COLOR, 0.45), 0.0, 0.9, 0.14))
	_landing.add_child(_board.rings([next["hex"]], Color(Board.ENEMY_COLOR, 0.95), 0.72, 1.0, 0.2))
	var beam := Node3D.new()
	beam.position = _board.hex_top(next["hex"])
	_landing.add_child(beam)
	_part(beam, _cylinder(0.12, 0.3, 9.0), 4.5, _glow(Color(Board.ENEMY_COLOR, 0.8)))
	var label := _label(beam, 10.0)
	label.text = "%d land%s here on turn %d" % [next["count"], "s" if next["count"] == 1 else "", next["turn"]]
	label.modulate = Board.ENEMY_COLOR.lightened(0.25)


# Float some news over a hex, with a blast if a reactor went up.
func announce(text: String, hex: Vector2i) -> void:
	var news := _label(self, 0.0)
	news.text = text
	news.font_size = 68
	news.position = _board.hex_top(hex) + Vector3(0, 9, 0)
	var rise := create_tween()
	rise.tween_property(news, "position:y", news.position.y + 4.0, 1.6)
	rise.parallel().tween_property(news, "modulate:a", 0.0, 0.6).set_delay(1.0)
	rise.tween_callback(news.queue_free)
	if _is_reactor(hex):
		_board.effects.blast("kamikaze", _board.hex_top(hex), 6.0)


func _model(parent: Node3D, scene: PackedScene) -> Node3D:
	var node: Node3D = scene.instantiate()
	parent.add_child(node)
	return node


func _part(parent: Node3D, mesh: Mesh, y: float, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position.y = y
	parent.add_child(node)
	return node


func _cylinder(top: float, bottom: float, tall: float) -> CylinderMesh:
	var mesh := CylinderMesh.new()
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = tall
	mesh.radial_segments = 20
	return mesh


func _label(parent: Node3D, y: float) -> Label3D:
	var label := Label3D.new()
	label.position.y = y
	label.font = Rig.head()
	label.font_size = 52
	label.outline_size = 16
	label.outline_modulate = Rig.INK
	label.pixel_size = 0.035
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	parent.add_child(label)
	return label


func _solid(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	return material


func _glow(color: Color) -> StandardMaterial3D:
	var material := _solid(color)
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if color.a < 1.0:
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return material
