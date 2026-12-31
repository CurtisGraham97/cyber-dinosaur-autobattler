class_name Board
extends Node3D
# Shows the terrain in 3D and converts between the ground and the screen. The camera slides,
# zooms and turns, but has no perspective, so that conversion is simple maths
# (see `project`).
# World axes: x and z are ground metres, y is height.

const TILE_DEPTH := 5.0
const SCREEN := Vector2(1280, 720)
# The part of the screen the map is fitted to when zoomed right out, clear of the HUD.
const MAP_AREA := Rect2(15, 110, 1250, 485)
# Camera angles in degrees: how far it is turned at first, and how steeply it looks down.
const YAW := 15.0
const PITCH := 45.0
const MAX_ZOOM := 24.0  # In pixels per metre. The other limit is the whole map.
const OPEN_ZOOM := 1.4  # How much closer than the whole map a battle opens.
const RING_ZOOM := 7.5  # The same for maps for more than two, which are bigger. In pixels per metre.
const SUNLIGHT := 1.3
const SKYLIGHT := 0.65
const DIM := 0.68  # How much light is left while someone is picking a dino.
const BEAM := 13.0  # Metres tall.
const PLAYER_COLOR := Color(0.2, 0.8, 1.0)
const ENEMY_COLOR := Color(1.0, 0.3, 0.3)
const NO_HEX := Vector2i(-99, -99)

var terrain: Terrain
var camera := Camera3D.new()
# Shots and explosions.
var effects := Effects.new()
# The world point at the middle of the screen, and the zoom in pixels per metre.
var focus := Vector3.ZERO
var zoom := 9.0
# How far the camera is turned, in degrees.
var yaw := YAW

# On the plane the camera looks at, in metres right and down: the map, and the view's middle.
var _bounds := Rect2()
var _centre := Vector2.ZERO
# The corners of every tile, for measuring the map.
var _corners := PackedVector3Array()
# What the view turns around, or INF to find it again. Kept while turning, as something tall can
# come in front of it.
var _pivot := Vector3.INF

# The tile models of the biome being shown.
var _meshes := {}
var _biome := ""
var _tiles := Node3D.new()
var _zones := Node3D.new()
var _highlights := Node3D.new()
var _lights := Node3D.new()
var _sun := DirectionalLight3D.new()
var _air := Environment.new()
var _dimming: Tween
var _blood := Node3D.new()
var _marker := MeshInstance3D.new()


func _ready() -> void:
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.far = 500.0
	add_child(camera)

	var sun := _sun
	sun.rotation_degrees = Vector3(-50, -65, 0)
	sun.light_color = Color(1.0, 0.95, 0.87)
	sun.light_energy = SUNLIGHT
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 400.0
	add_child(sun)

	var env := _air
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.07, 0.06, 0.13)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.72, 0.72, 0.95)
	env.ambient_light_energy = SKYLIGHT
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	get_viewport().msaa_3d = Viewport.MSAA_4X

	add_child(_tiles)
	add_child(_zones)
	add_child(_highlights)
	add_child(_lights)
	add_child(_blood)
	add_child(effects)
	_marker.mesh = _ring_mesh(0.72, 1.0)
	_marker.material_override = _flat_material(Color.WHITE)
	_marker.visible = false
	add_child(_marker)


# Lay out the tiles for a map and point the camera at it. `zone_sides` is which side starts in
# each of its starting places.
func build(p_terrain: Terrain, zone_sides := [0, 1]) -> void:
	terrain = p_terrain
	for child in _tiles.get_children() + _zones.get_children():
		child.queue_free()

	if _biome != terrain.biome:
		_biome = terrain.biome
		for type in Terrain.NAMES:
			_meshes[type] = _load_mesh(Biome.tile(_biome, type))
	var placed := {}
	for type in Terrain.NAMES:
		placed[type] = []
	for hex in terrain.cells:
		var turn := Basis(Vector3.UP, PI / 3.0 * (hash(hex) % 6))
		placed[terrain.cells[hex]].append(Transform3D(turn, hex_top(hex)))
		if Hex.neighbours(hex).any(func(n: Vector2i) -> bool: return terrain.heights[hex] - terrain.heights.get(n, 0) > TILE_DEPTH or not terrain.cells.has(n)):
			placed[Terrain.ROCK].append_array(_foundation(hex, turn))
	for type in placed:
		_tiles.add_child(_multimesh(_meshes[type], placed[type]))

	for seat in terrain.players:
		var hexes := terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return terrain.in_zone(hex, seat) and not terrain.cut_off.has(hex))
		if not hexes.is_empty():
			_zones.add_child(rings(hexes, Color(Unit.side_color(zone_sides[seat]), 0.55), 0.88, 0.95, 0.08))
	_fit_camera()


# Turn the map so that a hex is at the bottom, and look there.
func view_from(hex: Vector2i) -> void:
	var way := Hex.center(hex) - Hex.center(terrain.middle())
	yaw = rad_to_deg(atan2(-way.x, way.y))
	_measure()
	zoom = maxf(_whole_map_zoom() * OPEN_ZOOM, RING_ZOOM)
	_centre = _bounds.get_center()
	_aim()
	pan(way_to(hex_top(hex)))


func show_zones(on: bool) -> void:
	_zones.visible = on


# Colour in groups of hexes, given as [hexes, color] pairs. Replaces the previous ones.
# Colour some hexes in. Each group is [hexes, color], or [hexes, color, inner, outer] to
# draw only part of them; see rings().
func highlight(groups: Array) -> void:
	for child in _highlights.get_children():
		child.queue_free()
	for group in groups:
		if not group[0].is_empty():
			_highlights.add_child(rings(group[0], group[1], group[2] if group.size() > 2 else 0.0, group[3] if group.size() > 2 else 0.9, 0.2))


# Ring some hexes and stand a beam of light on each, to show who can act. Replaces the previous
# ones. With `dim`, everything else gets a little darker.
func spotlight(hexes: Array, color := Color.WHITE, dim := false) -> void:
	for child in _lights.get_children():
		child.queue_free()
	if not hexes.is_empty():
		_lights.add_child(rings(hexes, Color(color, 0.95), 0.84, 1.0, 0.3))
		var beams := _multimesh(_beam_mesh(), hexes.map(func(hex: Vector2i) -> Transform3D: return Transform3D(Basis.IDENTITY, hex_top(hex))))
		var glow := _flat_material(color)
		glow.vertex_color_use_as_albedo = true
		glow.cull_mode = BaseMaterial3D.CULL_BACK
		beams.material_override = glow
		beams.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_lights.add_child(beams)
	if _dimming != null:
		_dimming.kill()
	var share := DIM if dim else 1.0
	_dimming = create_tween().set_parallel()
	_dimming.tween_property(_sun, "light_energy", SUNLIGHT * share, 0.3)
	_dimming.tween_property(_air, "ambient_light_energy", SKYLIGHT * share, 0.3)


# The sides of a hexagonal column that fades out towards the top.
func _beam_mesh() -> Mesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 6:
		var a := at(Vector2.from_angle(PI / 6.0 + PI / 3.0 * k) * Hex.RADIUS * 0.92, 0.3)
		var b := at(Vector2.from_angle(PI / 6.0 + PI / 3.0 * (k + 1)) * Hex.RADIUS * 0.92, 0.3)
		var up := Vector3(0, BEAM, 0)
		for corner: Vector3 in [a, a + up, b + up, a, b + up, b]:
			tool.set_color(Color(1, 1, 1, 0.5 if corner.y < 1.0 else 0.0))
			tool.add_vertex(corner)
	return tool.commit()


# A flat ring on each of some hexes; inner and outer are fractions of the hex radius, and
# `lift` is how far above the ground, in metres.
func rings(hexes: Array, color: Color, inner: float, outer: float, lift: float) -> MultiMeshInstance3D:
	var places := []
	for hex in hexes:
		places.append(Transform3D(Basis.IDENTITY, hex_top(hex) + Vector3(0, lift, 0)))
	var node := _multimesh(_ring_mesh(inner, outer), places)
	node.material_override = _flat_material(color)
	return node


# A pool of blood on a hex, as wide as `size` in metres, that takes `time` seconds to
# spread. It stays until clear_blood().
func bleed(hex: Vector2i, size: float, time: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(hex)
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	# The pool, with a wavy edge, then some drops around it.
	var waves := [rng.randf() * TAU, rng.randf() * TAU, rng.randf() * TAU]
	_add_puddle(tool, Vector2.ZERO, func(angle: float) -> float:
		return 0.8 + 0.09 * sin(angle * 2.0 + waves[0]) + 0.06 * sin(angle * 3.0 + waves[1]) + 0.04 * sin(angle * 7.0 + waves[2]))
	for i in 5:
		var width := rng.randf_range(0.04, 0.09)
		_add_puddle(tool, Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.98, 1.12), func(_angle: float) -> float: return width)
	var pool := MeshInstance3D.new()
	pool.mesh = tool.commit()
	var wet := StandardMaterial3D.new()
	wet.albedo_color = Color(0.3, 0.005, 0.01)
	wet.roughness = 0.2
	wet.cull_mode = BaseMaterial3D.CULL_DISABLED
	pool.material_override = wet
	pool.position = hex_top(hex) + Vector3(0, 0.26, 0)
	var full := Vector3(size / 2.0, 1.0, size / 2.0)
	pool.scale = full
	_blood.add_child(pool)
	if time > 0.0:
		pool.scale = Vector3(0.05, 1.0, 0.05)
		create_tween().tween_property(pool, "scale", full, time).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)


# A flat shape around a point, given how far its edge is at each angle.
func _add_puddle(tool: SurfaceTool, centre: Vector2, edge: Callable) -> void:
	const POINTS := 48
	for i in POINTS:
		var a := TAU * i / POINTS
		var b := TAU * (i + 1) / POINTS
		for corner: Vector2 in [centre, centre + Vector2.from_angle(a) * edge.call(a), centre + Vector2.from_angle(b) * edge.call(b)]:
			tool.set_normal(Vector3.UP)
			tool.add_vertex(at(corner, 0.0))


func clear_blood() -> void:
	for pool in _blood.get_children():
		pool.queue_free()


# A ring that spreads over the ground to a radius in metres and fades, such as for a song.
func pulse(point: Vector3, size: float, color: Color) -> void:
	for i in 3:
		var glow := _flat_material(color)
		var ring := MeshInstance3D.new()
		var shape := TorusMesh.new()
		shape.inner_radius = 0.9
		shape.outer_radius = 1.0
		shape.rings = 48
		shape.ring_segments = 4
		ring.mesh = shape
		ring.material_override = glow
		ring.position = point + Vector3(0, 0.8, 0)
		ring.scale = Vector3(0.1, 0.1, 0.1)
		add_child(ring)
		var grow := create_tween()
		grow.tween_interval(0.16 * i)
		grow.tween_property(ring, "scale", Vector3(size, 1.0, size), 0.7).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
		grow.parallel().tween_property(glow, "albedo_color:a", 0.0, 0.7)
		grow.tween_callback(ring.queue_free)


# Outline one hex, or hide the outline with NO_HEX.
func mark(hex: Vector2i, color := Color.WHITE) -> void:
	_marker.visible = terrain.cells.has(hex)
	if _marker.visible:
		_marker.position = hex_top(hex) + Vector3(0, 0.15, 0)
		(_marker.material_override as StandardMaterial3D).albedo_color = color


func hex_top(hex: Vector2i) -> Vector3:
	return at(Hex.center(hex), terrain.heights[hex])


static func at(ground: Vector2, height: float) -> Vector3:
	return Vector3(ground.x, height, ground.y)


# World point -> screen position.
func project(point: Vector3) -> Vector2:
	var view := camera.basis
	var offset := point - focus
	return SCREEN / 2.0 + Vector2(view.x.dot(offset), -view.y.dot(offset)) * zoom


# The world point at a given height under a screen position.
func ground_at(screen_pos: Vector2, height: float) -> Vector3:
	var view := camera.basis
	var offset := (screen_pos - SCREEN / 2.0) / zoom
	var point := focus + view.x * offset.x - view.y * offset.y
	return point - view.z * ((point.y - height) / view.z.y)


# The hex drawn at a screen position, or NO_HEX.
func pick(screen_pos: Vector2) -> Vector2i:
	return _first_hex(ground_at(screen_pos, 0.0))


# The hex that the line of sight to a point on the ground meets, or NO_HEX. Works down from
# the highest level, as that is the order it passes through them.
func _first_hex(ground: Vector3) -> Vector2i:
	var view := camera.basis.z
	for height in range(Terrain.MAX_HEIGHT, -1, -1):
		var point := ground + view * (height / view.y)
		var hex := Hex.from_point(Vector2(point.x, point.z))
		if terrain.heights.get(hex, -1) >= height:
			return hex
	return NO_HEX


# Slide the view by a number of pixels.
func pan(pixels: Vector2) -> void:
	_pivot = Vector3.INF
	_centre += pixels / zoom
	_aim()


# Zoom in or out, keeping what is under a screen position where it is.
func zoom_at(screen_pos: Vector2, factor: float) -> void:
	var from_middle := screen_pos - MAP_AREA.get_center()
	var under := _centre + from_middle / zoom
	zoom = clampf(zoom * factor, _whole_map_zoom(), MAX_ZOOM)
	_pivot = Vector3.INF
	_centre = under - from_middle / zoom
	_aim()


# Turn the view by some degrees, around the ground in the middle of it.
func turn(degrees: float) -> void:
	var middle := MAP_AREA.get_center()
	if _pivot == Vector3.INF:
		_pivot = ground_at(middle, terrain.heights.get(pick(middle), 0))
	yaw = wrapf(yaw + degrees, 0.0, 360.0)
	_measure()
	zoom = clampf(zoom, _whole_map_zoom(), MAX_ZOOM)
	_centre = _on_plane(_pivot)
	_aim()


# How far to pan, in pixels, to bring a world point to the middle, or as near as the view goes.
func way_to(point: Vector3) -> Vector2:
	return (_within_limits(_on_plane(point)) - _centre) * zoom


func _whole_map_zoom() -> float:
	return minf(MAP_AREA.size.x / _bounds.size.x, MAP_AREA.size.y / _bounds.size.y)


# Show the middle of a new map, from the usual side.
func _fit_camera() -> void:
	_corners.clear()
	for hex in terrain.cells:
		for corner in Hex.corners(hex):
			_corners.append(at(corner, terrain.heights[hex]))
	yaw = YAW
	_pivot = Vector3.INF
	_measure()
	zoom = _whole_map_zoom() * OPEN_ZOOM
	_centre = _bounds.get_center()
	_aim()


# Point the camera the way it is turned, and find how big the map is from there.
func _measure() -> void:
	camera.rotation_degrees = Vector3(-PITCH, -yaw, 0)
	var seen := camera.basis.inverse() * _corners[0]
	var least := Vector2(seen.x, -seen.y)
	var most := least
	for point: Vector3 in Transform3D(camera.basis.inverse(), Vector3.ZERO) * _corners:
		least = least.min(Vector2(point.x, -point.y))
		most = most.max(Vector2(point.x, -point.y))
	_bounds = Rect2(least, most - least)


func _on_plane(point: Vector3) -> Vector2:
	return Vector2(camera.basis.x.dot(point), -camera.basis.y.dot(point))


# The closest place to a point that can be the middle of the view. From the zoom a battle opens
# at, that is anywhere on the map; with the whole map in view it is only its middle.
func _within_limits(point: Vector2) -> Vector2:
	var share := clampf((zoom / _whole_map_zoom() - 1.0) / (OPEN_ZOOM - 1.0), 0.0, 1.0)
	var furthest := _bounds.size / 2.0 * share
	point = point.clamp(_bounds.get_center() - furthest, _bounds.get_center() + furthest)
	if share < 1.0:
		return point
	# The map doesn't fill its bounds, so close up there could be nothing there to see.
	var up := camera.basis.y
	var view := camera.basis.z
	var spot := camera.basis.x * point.x - up * point.y
	if _first_hex(spot - view * (spot.y / view.y)) != NO_HEX:
		return point
	var best := point
	var best_d := INF
	for hex in terrain.cells:
		var place := _on_plane(hex_top(hex))
		var d := place.distance_squared_to(point)
		if d < best_d:
			best_d = d
			best = place
	return best


# Point the camera at _centre, first bringing that back if it is too far out.
func _aim() -> void:
	_centre = _within_limits(_centre)
	var middle := _centre + (SCREEN / 2.0 - MAP_AREA.get_center()) / zoom
	focus = camera.basis.x * middle.x - camera.basis.y * middle.y
	camera.size = SCREEN.y / zoom
	camera.position = focus + camera.basis.z * 200.0


# Rock under a hex at the edge of the map or on a cliff, so it doesn't float.
func _foundation(hex: Vector2i, turn: Basis) -> Array:
	var height: float = terrain.heights[hex]
	var layers := ceili(height / TILE_DEPTH)
	var out := []
	for k in layers:
		var layer := height / layers
		var top := hex_top(hex) - Vector3(0, TILE_DEPTH + layer * k, 0)
		out.append(Transform3D(turn.scaled(Vector3(1, layer / TILE_DEPTH, 1)), top))
	return out


func _load_mesh(path: String) -> Mesh:
	var scene: Node = load(path).instantiate()
	var nodes := scene.find_children("*", "MeshInstance3D", true, false)
	var mesh: Mesh = nodes[0].mesh
	scene.free()
	return mesh


func _multimesh(mesh: Mesh, transforms: Array) -> MultiMeshInstance3D:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = mesh
	multi.instance_count = transforms.size()
	for i in transforms.size():
		multi.set_instance_transform(i, transforms[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	return node


# A flat hexagonal ring; inner and outer are fractions of the hex radius.
func _ring_mesh(inner: float, outer: float) -> Mesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 6:
		var a := Vector2.from_angle(PI / 6.0 + PI / 3.0 * k) * Hex.RADIUS
		var b := Vector2.from_angle(PI / 6.0 + PI / 3.0 * (k + 1)) * Hex.RADIUS
		for corner in [a * inner, a * outer, b * outer, a * inner, b * outer, b * inner]:
			tool.add_vertex(at(corner, 0.0))
	return tool.commit()


func _flat_material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.albedo_color = color
	return material
