class_name MissionView
extends Node3D
# Shows a mission's objectives on the board: reactors, the command post, uplinks, the egg
# and the places to reach.

const GOAL_COLOR := Color(1.0, 0.8, 0.2)
const DARK := Color(0.16, 0.17, 0.22)

var _mission: Mission
var _board: Board
# One per site.
var _props: Array[Node3D] = []
var _glows: Array[StandardMaterial3D] = []
var _labels: Array[Label3D] = []
var _egg: Node3D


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
				_part(prop, _cylinder(1.6, 1.9, 1.0), 0.5, _solid(DARK))
				_part(prop, _cylinder(0.9, 0.9, 3.2), 2.2, glow)
				_part(prop, _cylinder(1.3, 1.0, 0.7), 4.0, _solid(DARK))
				glow.albedo_color = Color(1.0, 0.5, 0.15)
			"defend":
				_part(prop, _cylinder(1.9, 2.1, 0.4), 0.2, _solid(DARK))
				_part(prop, _cylinder(0.15, 0.2, 7.0), 3.5, glow)
				glow.albedo_color = Board.PLAYER_COLOR
				add_child(board.rings(mission._around(hex), Color(Board.PLAYER_COLOR, 0.8), 0.78, 0.95, 0.12))
			"uplink":
				_part(prop, _cylinder(2.1, 2.2, 0.3), 0.15, _solid(DARK))
				_part(prop, _cylinder(2.0, 2.0, 7.0), 3.5, glow)
		_labels.append(_label(prop, 8.0))
	var goal := []
	if mission.objective == "escort":
		goal = mission.terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return hex.x >= Mission.EXIT_COL)
	elif mission.objective == "rescue":
		goal = mission.terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return hex.x <= Mission.HOME_COL)
		_egg = Node3D.new()
		var shell := SphereMesh.new()
		shell.radius = 1.1
		shell.height = 3.0
		_part(_egg, shell, 1.5, _solid(Color(0.95, 0.9, 0.75)))
		_part(_egg, _cylinder(1.16, 1.16, 0.3), 1.4, _glow(GOAL_COLOR))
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
				if _mission.planted[i]:
					_glows[i].albedo_color = Color(0.1, 0.08, 0.08)
			"defend":
				_labels[i].text = "Command post"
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
		var carrier := _mission.carrier
		if carrier != null and carrier.index < units.size():
			# Ride along on the carrier's back.
			var figure := units[carrier.index].figure
			if _egg.get_parent() != figure:
				_egg.reparent(figure, false)
			_egg.position = Vector3(0, figure.height, 0)
		else:
			if _egg.get_parent() != self:
				_egg.reparent(self, false)
			_egg.position = _board.hex_top(_mission.egg)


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
	if _mission.objective == "demolition" and hex in _mission.sites:
		_board.effects.blast("kamikaze", _board.hex_top(hex), 6.0)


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
