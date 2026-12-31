class_name WorldMap
extends Control
# The world map: every continent with its stops and paths. It shows either one continent
# up close or the whole world, and glides between them. Without a run it is just a picture
# of a world; see show_world.

# The player picked a stop they can travel to.
signal chosen(lane: int)
signal hovered(text: String)

const SHOPS := {
	"ranch": {"name": "Ranch", "color": Color(0.65, 0.9, 0.35), "info": "Buy dinos, sell them and heal the wounded."},
	"tech": {"name": "Tech shop", "color": Color(0.35, 0.95, 0.95), "info": "Buy attachments for your dinos and upgrades for the whole army."},
	"mystery": {"name": "Mystery", "color": Color(0.85, 0.6, 1.0), "info": "It could be a fight, a shop or something stranger. A surprise fight pays 20 gold extra."},
	"event": {"name": "Mystery", "color": Color(0.85, 0.6, 1.0), "info": "You have been here."},
}
const SEA := Rig.SCREEN
const GRID := Rig.SCREEN_LINE
const GLIDE_TIME := 0.8
const STOP_RADIUS := 19.0
const FAR_RADIUS := 6.0
# Stops are diamonds, this much wider than a circle of the same radius.
const DIAMOND := 1.3
# How much of the map to show around a continent up close, in map units.
const AROUND := 10.0
const SHELF := Color("123b49")
# Shades of a continent's color.
const LOWLAND := Color(0.84, 0.84, 0.84)
const HIGHLAND := Color.WHITE
const FAULT := Color(0.55, 0.85, 0.95, 0.24)
const RIDGE := Color(1.0, 1.0, 1.0, 0.2)
const RIDGE_SHADE := Color(0.0, 0.0, 0.0, 0.3)
# Zoomed out further than this many pixels per map unit, stops are drawn small.
const CLOSE_UP := 5.0

var run: Campaign
# The continent being shown, or -1 for the world.
var focus := -1
# Where the players of a co-op run want to go, as {lane, name, color}.
var votes: Array = []

# What is in view, and how far the map is turned. Up close a continent is turned so that its
# route runs across the screen, which is wide.
var _view := WorldAtlas.BOUNDS
var _turn := 0.0
var _land := Node2D.new()
# Shallow water, below every continent.
var _shelf := Node2D.new()
var _lines := Node2D.new()
var _stops := Control.new()
var _world_id := ""
# A node for each continent, and the outlines to draw on them, closed.
var _continents: Array[Node2D] = []
var _coasts := []
var _borders := []
var _shapes: WorldShapes
var _hover := {}
var _time := 0.0
var _glide: Tween


func _ready() -> void:
	clip_contents = true
	add_child(_land)
	_land.add_child(_shelf)
	_land.add_child(_lines)
	_lines.draw.connect(_draw_lines)
	_stops.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	_stops.mouse_filter = MOUSE_FILTER_IGNORE
	_stops.draw.connect(_draw_stops)
	add_child(_stops)
	resized.connect(_place)
	_place()


# Show how a run stands. Only moves the view if the run has moved on.
func open(p_run: Campaign) -> void:
	var moved := run == null or run.world_seed != p_run.world_seed or run.continent != p_run.continent
	run = p_run
	show_world(run.world_id)
	for i in _continents.size():
		var land: Color = SEA.lerp(run.land(i)["color"], 0.36 if i == run.continent else 0.15)
		if i < run.continent:
			land = Rig.DARK
		_continents[i].modulate = land
	_lines.queue_redraw()
	if moved:
		look_at_continent(run.continent, focus == -1)


# Draw a world's land.
func show_world(world_id: String) -> void:
	if world_id == _world_id:
		return
	_world_id = world_id
	_shapes = WorldAtlas.shapes(world_id)
	for old in _continents:
		old.queue_free()
	for old in _shelf.get_children():
		old.queue_free()
	_continents.clear()
	_coasts = _shapes.land.map(_close)
	_borders = _shapes.provinces.map(_close)
	for i in _shapes.land.size():
		var continent := Node2D.new()
		continent.modulate = SEA.lerp(WorldAtlas.continent(world_id, i)["color"], 0.4)
		_continents.append(continent)
		_land.add_child(continent)
		_fill(_shelf, _shapes.shelf[i], SHELF)
		_fill(continent, _shapes.land[i], LOWLAND)
		_fill(continent, _shapes.highlands[i], HIGHLAND)
	_land.move_child(_lines, -1)
	_lines.queue_redraw()


func _fill(on: Node2D, outlines: Array, color: Color) -> void:
	for points in outlines:
		var shape := Polygon2D.new()
		shape.polygon = points
		shape.color = color
		on.add_child(shape)


func _close(outlines: Array) -> Array:
	return outlines.map(func(points: PackedVector2Array) -> PackedVector2Array: return points + PackedVector2Array([points[0]]))


# Show a continent, or the world with -1.
func look_at_continent(index: int, at_once := false) -> void:
	focus = index
	var target := WorldAtlas.BOUNDS
	var turn := 0.0
	if index != -1:
		# The shortest turn that makes the route run left or right.
		var heading: float = WorldAtlas.continent(_world_id, index)["heading"]
		turn = -deg_to_rad(wrapf(heading, -90.0, 90.0))
		target = Rect2(_shapes.stops[index][0][0].rotated(turn), Vector2.ZERO)
		for row in _shapes.stops[index]:
			for place in row:
				target = target.expand(place.rotated(turn))
		target = target.grow(AROUND)
		# Views are kept by their middle, on the map as it lies.
		target.position = target.get_center().rotated(-turn) - target.size / 2.0
	if _glide != null:
		_glide.kill()
	if at_once:
		_view = target
		_turn = turn
		_place()
		return
	var from := _view
	var turned := _turn
	_glide = create_tween()
	_glide.tween_method(func(t: float) -> void:
		_view = Rect2(from.position.lerp(target.position, t), from.size.lerp(target.size, t))
		_turn = lerpf(turned, turn, t)
		_place(), 0.0, 1.0, GLIDE_TIME).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)


func _zoom() -> float:
	return minf(size.x / _view.size.x, size.y / _view.size.y)


func _to_screen(place: Vector2) -> Vector2:
	return size / 2.0 + (place - _view.get_center()).rotated(_turn) * _zoom()


func _place() -> void:
	_land.scale = Vector2.ONE * _zoom()
	_land.rotation = _turn
	_land.position = _to_screen(Vector2.ZERO)
	_lines.queue_redraw()
	queue_redraw()


func _process(delta: float) -> void:
	_time += delta
	if is_visible_in_tree():
		_stops.queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), SEA)
	for k in range(-240, 241, 15):
		draw_line(_to_screen(Vector2(k, -240)), _to_screen(Vector2(k, 240)), GRID)
		draw_line(_to_screen(Vector2(-240, k)), _to_screen(Vector2(240, k)), GRID)


func _draw_lines() -> void:
	# Faults run under the sea between the plates.
	for line in _shapes.plates if _shapes != null else []:
		_outline(line, FAULT, 1.0)
	for i in _continents.size():
		var color: Color = WorldAtlas.continent(_world_id, i)["color"]
		var bright := 0.9 if run == null or i == run.continent else 0.4
		for points in _shapes.lakes[i]:
			_lines.draw_colored_polygon(points, SHELF)
			_outline(points + PackedVector2Array([points[0]]), Color(color, bright * 0.6), 1.0)
		if run != null:
			for points in _borders[i]:
				_outline(points, Color(color, bright * 0.2), 1.0)
		for points in _coasts[i]:
			_outline(points, Color(color, bright), 1.8 if bright > 0.5 else 1.2)
	# Too small to see on the pictures of worlds.
	if run != null:
		# Upright, however the map is turned.
		var foot := Vector2(1.1, 0.7).rotated(-_turn)
		var top := Vector2(0.0, -1.0).rotated(-_turn)
		var middle := Vector2(0.1, 0.7).rotated(-_turn)
		var other_foot := Vector2(-1.1, 0.7).rotated(-_turn)
		for at in _shapes.ridges:
			_lines.draw_colored_polygon(PackedVector2Array([at + other_foot, at + top, at + middle]), RIDGE)
			_lines.draw_colored_polygon(PackedVector2Array([at + middle, at + top, at + foot]), RIDGE_SHADE)


func _outline(points: PackedVector2Array, color: Color, width: float) -> void:
	_lines.draw_polyline(points, color, width / _zoom())

func _draw_stops() -> void:
	if run == null:
		return
	var close := _zoom() > CLOSE_UP
	for i in run.world.size():
		if close and focus != -1 and i != focus:
			continue
		var rows: Array = run.world[i]
		for r in rows.size() - 1:
			for lane in rows[r].size():
				for n in rows[r][lane]["next"]:
					_draw_path(i, r, lane, n, close)
		for r in rows.size():
			for lane in rows[r].size():
				_draw_stop(i, r, lane, close)
		if not close:
			_draw_name(i)
	for k in votes.size():
		if not run.choices().has(votes[k]["lane"]):
			continue
		var at := _to_screen(run.rows_here()[run.row + 1][votes[k]["lane"]]["place"])
		# A tag above the stop. Two never share one: the players would have left.
		var tag: String = votes[k]["name"]
		var wide := Rig.head().get_string_size(tag, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x + 12.0
		var corner := at - Vector2(wide / 2.0, (STOP_RADIUS if close else FAR_RADIUS) * DIAMOND + 32.0)
		_stops.draw_rect(Rect2(corner, Vector2(wide, 22)), Rig.INK)
		_stops.draw_rect(Rect2(corner, Vector2(wide, 22)), votes[k]["color"], false, 1.5)
		_stops.draw_string(Rig.head(), corner + Vector2(6, 16), tag, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, votes[k]["color"])


func _draw_path(i: int, r: int, lane: int, n: int, close: bool) -> void:
	var from: Dictionary = run.world[i][r][lane]
	var to: Dictionary = run.world[i][r + 1][n]
	var here := i == run.continent and r == run.row and lane == run.lane
	var color := Color(Rig.SOFT, 0.35)
	if from.has("visited") and to.has("visited"):
		color = Rig.ORANGE_DEEP
	elif here and n in run.choices():
		color = Rig.GOLD
	var a := _to_screen(from["place"])
	var b := _to_screen(to["place"])
	if close:
		var way := (b - a).normalized() * (STOP_RADIUS + 9.0)
		_stops.draw_dashed_line(a + way, b - way, color, 2.5, 7.0)
	else:
		_stops.draw_line(a, b, color, 1.0)


func _can_go(i: int, r: int, lane: int) -> bool:
	return i == run.continent and r == run.row + 1 and lane in run.choices()


func _draw_stop(i: int, r: int, lane: int, close: bool) -> void:
	var stop: Dictionary = run.world[i][r][lane]
	var at := _to_screen(stop["place"])
	var color := stop_color(stop)
	var radius := STOP_RADIUS if close else FAR_RADIUS
	if stop["kind"] == "boss":
		radius *= 1.35
	var open := _can_go(i, r, lane)
	var past: bool = i < run.continent or (i == run.continent and r <= run.row)
	# Orange can be picked now and red is the boss. The rest wait in steel.
	var fill := Color("e2463c") if stop["kind"] == "boss" else Rig.PLATE
	var name_color := Color(color.lightened(0.3), 0.9)
	if past:
		fill = Rig.DARK
		color = color.darkened(0.4) if stop.has("visited") else Color(0.35, 0.37, 0.45)
		name_color = color.lightened(0.3)
	elif stop["kind"] == "boss":
		color = Color.WHITE
		name_color = Rig.RED
	if open:
		_diamond(at, radius + 7.0 + 3.0 * sin(_time * 4.0), Color(Rig.GOLD, 0.35))
		if stop["kind"] != "boss":
			fill = Rig.ORANGE
			color = Rig.INK
		name_color = Color.WHITE
	var edge := 3.0 if close else 1.5
	_diamond(at, radius + edge, Color("ffe0a3") if open else Rig.INK)
	_diamond(at, radius, Rig.INK if open else fill.lightened(0.2))
	_diamond(at, radius - edge * 0.6, fill)
	MapIcons.draw(_stops, icon(stop), at, radius * 0.66, color)
	if stop.has("visited") and close:
		# A tick for a win or a visit, a cross for a loss.
		var mark := at + Vector2(radius, -radius) * 0.75
		_stops.draw_circle(mark, 8.0, Rig.INK)
		if stop["done"]:
			_stops.draw_polyline(PackedVector2Array([mark + Vector2(-4, 0), mark + Vector2(-1, 4), mark + Vector2(5, -4)]), Color(0.4, 1.0, 0.5), 2.5)
		elif stop["kind"] != "boss":
			_stops.draw_line(mark + Vector2(-4, -4), mark + Vector2(4, 4), Color(1.0, 0.3, 0.3), 2.5)
			_stops.draw_line(mark + Vector2(4, -4), mark + Vector2(-4, 4), Color(1.0, 0.3, 0.3), 2.5)
	if close:
		_label(at + Vector2(0, radius * DIAMOND + 17.0), stop_name(run.land(i), stop), 16 if stop["kind"] != "boss" else 20, name_color)


func _diamond(at: Vector2, radius: float, color: Color) -> void:
	var r := radius * DIAMOND
	_stops.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -r), at + Vector2(r, 0), at + Vector2(0, r), at + Vector2(-r, 0)]), color)


func _draw_name(i: int) -> void:
	var info := run.land(i)
	var top: Rect2 = _shapes.views[i]
	var at := _to_screen(Vector2(top.get_center().x, top.position.y))
	at.y = maxf(at.y + 10.0, 18.0)
	var text := "%d  %s" % [i + 1, info["name"]]
	if i < run.continent:
		text += "  (won)"
	_label(at, text, 20, Color(info["color"], 1.0 if i >= run.continent else 0.5))


func _label(at: Vector2, text: String, font_size: int, color: Color) -> void:
	var font := Rig.head()
	_stops.draw_string_outline(font, at + Vector2(-110, 0), text, HORIZONTAL_ALIGNMENT_CENTER, 220, font_size, 6, Rig.INK)
	_stops.draw_string(font, at + Vector2(-110, 0), text, HORIZONTAL_ALIGNMENT_CENTER, 220, font_size, color)


static func icon(stop: Dictionary) -> String:
	return stop["kind"] if stop["objective"] == "" else stop["objective"]


static func stop_color(stop: Dictionary) -> Color:
	return SHOPS[stop["kind"]]["color"] if stop["objective"] == "" else Objective.get_type(stop["objective"])["color"]


static func stop_name(land: Dictionary, stop: Dictionary) -> String:
	if stop["kind"] == "boss":
		return land["boss"][1]
	return SHOPS[stop["kind"]]["name"] if stop["objective"] == "" else Objective.get_type(stop["objective"])["name"]


func _describe(index: int, stop: Dictionary) -> String:
	if stop["objective"] == "":
		return "%s\n%s" % [Mystery.EVENTS[stop["event"]]["name"] if stop["kind"] == "event" else SHOPS[stop["kind"]]["name"], SHOPS[stop["kind"]]["info"]]
	var objective := Objective.get_type(stop["objective"])
	var title: String = objective["name"]
	if stop["kind"] == "boss":
		var boss: Array = run.land(index)["boss"]
		title = "%s, %s of %s" % [boss[1], Catalog.get_type(boss[0])["name"], run.land(index)["name"]]
	return "%s    Reward %d gold%s    %d turns\n%s %s" % [title, run.reward(index, stop), " and a random dino" if objective.get("dino", false) else "", objective["turns"], objective["goal"], objective["how"]]


# The stop under a point as {continent, row, lane}, or empty.
func _stop_at(point: Vector2) -> Dictionary:
	var close := _zoom() > CLOSE_UP
	var reach := STOP_RADIUS + 5.0 if close else FAR_RADIUS + 2.0
	for i in run.world.size():
		if close and focus != -1 and i != focus:
			continue
		for r in run.world[i].size():
			for lane in run.world[i][r].size():
				if _to_screen(run.world[i][r][lane]["place"]).distance_to(point) <= reach:
					return {"continent": i, "row": r, "lane": lane}
	return {}


func _gui_input(event: InputEvent) -> void:
	if run == null:
		return
	if event is InputEventMouseMotion:
		var found := _stop_at(event.position)
		if found != _hover:
			_hover = found
			mouse_default_cursor_shape = CURSOR_POINTING_HAND if not found.is_empty() and _can_go(found["continent"], found["row"], found["lane"]) else CURSOR_ARROW
			hovered.emit("" if found.is_empty() else _describe(found["continent"], run.world[found["continent"]][found["row"]][found["lane"]]))
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var found := _stop_at(event.position)
		if not found.is_empty() and _can_go(found["continent"], found["row"], found["lane"]):
			chosen.emit(found["lane"])
		elif focus == -1:
			var at: Vector2 = _view.get_center() + (event.position - size / 2.0) / _zoom()
			for i in _shapes.land.size():
				if _shapes.land[i].any(func(points: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(at, points)):
					look_at_continent(i)
					return
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN and focus != -1:
		look_at_continent(-1)
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP and focus == -1:
		look_at_continent(run.continent)
