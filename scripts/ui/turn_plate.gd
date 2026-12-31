class_name TurnPlate
extends Control
# A plate that drops from the top of the screen for a moment when this player's turn comes, while
# the edges of the screen glow. It never gets in the way of the mouse.

const PLATE := Vector2(400, 112)
const DROP := 0.22
const HOLD := 1.0
const GLOW := 60.0

# How far down it is, from 0 to 1.
var down := 0.0
var _text := ""
var _small := ""
var _color := Color.WHITE
var _tween: Tween


func _init() -> void:
	size = Vector2(1280, 720)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	hide()


func drop(text: String, small: String, color: Color) -> void:
	_text = text
	_small = small
	_color = color
	show()
	if _tween != null:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "down", 1.0, DROP).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tween.tween_interval(HOLD)
	_tween.tween_property(self, "down", 0.0, DROP).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_tween.tween_callback(lift)


# Put it away at once.
func lift() -> void:
	if _tween != null:
		_tween.kill()
	down = 0.0
	hide()


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func _draw() -> void:
	var glow := Color(_color, 0.6 * clampf(down, 0.0, 1.0))
	var none := Color(_color, 0.0)
	var a := Vector2.ZERO
	var b := size
	var corners := [a, Vector2(b.x, 0), b, Vector2(0, b.y)]
	var inner := [Vector2(GLOW, GLOW), Vector2(b.x - GLOW, GLOW), b - Vector2(GLOW, GLOW), Vector2(GLOW, b.y - GLOW)]
	for k in 4:
		var n := (k + 1) % 4
		draw_polygon(PackedVector2Array([corners[k], corners[n], inner[n], inner[k]]), PackedColorArray([glow, glow, none, none]))

	var place := Rect2(Vector2((size.x - PLATE.x) / 2.0, 84.0 - (1.0 - down) * (PLATE.y + 100.0)), PLATE)
	# The rods it hangs from.
	for x in [60.0, PLATE.x - 72.0]:
		draw_rect(Rect2(place.position.x + x, -40, 12, place.position.y + 44), Rig.INK)
		draw_rect(Rect2(place.position.x + x + 3, -40, 6, place.position.y + 44), Rig.PLATE_LIGHT)
	draw_style_box(RigPlate.make(_color.lightened(0.2), _color, Rig.INK, 18, Vector2.ZERO, true), place)
	draw_string(Rig.head(), place.position + Vector2(0, 62), _text, HORIZONTAL_ALIGNMENT_CENTER, PLATE.x, 56, Rig.INK)
	draw_string(Rig.head(), place.position + Vector2(0, 93), _small, HORIZONTAL_ALIGNMENT_CENTER, PLATE.x, 22, Rig.INK)