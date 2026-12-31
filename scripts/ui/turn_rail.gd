class_name TurnRail
extends Control
# Whose turn it is and who comes after: a plate for each player along the top of the screen, in
# the order they get their next go. The first is bigger, in its player's colour, and holds the
# clock. Plates slide to their new places when the turn passes.

const TALL := 52.0
const LOW := 38.0
const GAP := 8.0
const WIDE := 176.0
const FIRST := 1.9  # How much wider the first plate is.
const SLIDE := 11.0
const HURRY := 10  # Seconds left at which the clock turns red.

# Each is {key, name, color, place, to}: where it is drawn, and where it is going.
var plates: Array[Dictionary] = []
# Seconds left and to begin with. Without a limit there is no clock.
var left := 0.0
var limit := 0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


# Show players given as {key, name, color}, whoever is up first. The same key is the same player.
func show_order(players: Array) -> void:
	var before := {}
	for plate in plates:
		before[plate["key"]] = plate["place"]
	plates.clear()
	var unit := minf((size.x - GAP * (players.size() - 1)) / (players.size() - 1 + FIRST), WIDE)
	var x := 0.0
	for i in players.size():
		var to := Rect2(x, 0, unit * FIRST if i == 0 else unit, TALL if i == 0 else LOW)
		plates.append(players[i].merged({"to": to, "place": before.get(players[i]["key"], to)}))
		x += to.size.x + GAP
	queue_redraw()


func _process(delta: float) -> void:
	if not visible:
		return
	var share := 1.0 - exp(-SLIDE * delta)
	for plate in plates:
		plate["place"] = Rect2(plate["place"].position.lerp(plate["to"].position, share), plate["place"].size.lerp(plate["to"].size, share))
	queue_redraw()


func _draw() -> void:
	# The first goes over the others as they change places.
	for i in range(plates.size() - 1, -1, -1):
		var plate := plates[i]
		var place: Rect2 = plate["place"]
		var color: Color = plate["color"]
		var room := place.size.x - 26.0
		if i > 0:
			draw_style_box(RigPlate.make(Rig.PLATE, Rig.DARK, Rig.INK, 9, Vector2.ZERO), place)
			draw_rect(Rect2(place.position + Vector2(3, place.size.y - 7), Vector2(place.size.x - 13, 4)), color)
			if i == 1 and place.size.x > 130.0:
				room -= 38.0
				_write("next", place, place.size.x - 46.0, 36.0, 15, Rig.SOFT)
			_write(plate["name"], place, 13.0, room, 20, color)
			continue
		draw_style_box(RigPlate.make(color.lightened(0.2), color, Rig.INK, 12, Vector2.ZERO, true), place)
		if limit > 0:
			var seconds := mini(ceili(left), limit)
			var hurry := seconds <= HURRY
			var clock := Rect2(place.end.x - 78.0, place.position.y + 8.0, 66.0, place.size.y - 22.0)
			room -= 76.0
			draw_rect(clock, Rig.INK)
			_write("%d s" % seconds, clock, 0.0, clock.size.x, 22, Rig.RED if hurry else Rig.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
			draw_rect(Rect2(place.position + Vector2(3, place.size.y - 9), Vector2((place.size.x - 15) * clampf(left / limit, 0.0, 1.0), 6)), Rig.INK)
		_write(plate["name"], place.grow_individual(0, 0, 0, -4.0 if limit > 0 else 0.0), 15.0, room, 28, Rig.INK)


# A line of the heavy lettering, halfway down a plate, cut short if there is no room for it.
func _write(text: String, place: Rect2, x: float, room: float, font_size: int, color: Color, align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var line := TextLine.new()
	line.add_string(text, Rig.head(), font_size)
	line.width = room
	line.alignment = align
	line.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	line.draw(get_canvas_item(), place.position + Vector2(x, (place.size.y - line.get_size().y) / 2.0), color)