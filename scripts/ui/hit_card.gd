class_name HitCard
extends PanelContainer
# Shown beside an enemy the mouse is over: how likely an attack is to hit it and why, roughly how
# much it would do, and anything else to know. Or why it can't be attacked.

const WIDE := 216.0
const GAP := 14.0

# What it says now, as given to show_odds, to rebuild it only when that changes.
var showing := []
var _column := VBoxContainer.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	theme = Rig.theme()
	add_theme_stylebox_override("panel", Rig.plate_style(Vector2(14, 9)))
	_column.custom_minimum_size.x = WIDE
	_column.add_theme_constant_override("separation", 0)
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_column)
	# Its height is only known once its text has wrapped.
	_column.minimum_size_changed.connect(reset_size)
	hide()


# `chance` is a percentage, or -1 if it can't be hit. `factors` are [name, percentage] pairs, the
# first of which is what the rest are added to. `harm` is about the damage.
func show_odds(chance: int, title: String, factors := [], harm := "", notes := []) -> void:
	show()
	var now := [chance, title, factors, harm, notes]
	if now == showing:
		return
	showing = now
	for child in _column.get_children():
		_column.remove_child(child)
		child.queue_free()
	if chance >= 0:
		var top := HBoxContainer.new()
		top.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_column.add_child(top)
		Rig.heading(top, "%d%%" % chance, 44, Rig.GOLD)
		Rig.label(top, "to hit", 16).size_flags_vertical = SIZE_SHRINK_CENTER
	Rig.wrapped(_column, title, 14, Rig.TEXT)
	for i in factors.size():
		var line := HBoxContainer.new()
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_column.add_child(line)
		Rig.label(line, factors[i][0], 13, Rig.SOFT).size_flags_horizontal = SIZE_EXPAND_FILL
		Rig.heading(line, "%d" % factors[i][1] if i == 0 else "%+d" % factors[i][1], 16, Rig.TEXT if i == 0 else Rig.RED if factors[i][1] < 0 else Rig.CYAN)
	if harm != "":
		Rig.heading(_column, harm, 17, Rig.ORANGE)
	for note: String in notes:
		Rig.wrapped(_column, note, 13, Rig.GOLD)
	reset_size()


# Put it beside something on the screen and inside `area`: on the right, or with `left` the left, if
# there is room there.
func put_beside(place: Rect2, area: Rect2, left := false) -> void:
	var before := place.position.x - GAP - size.x
	var after := place.end.x + GAP
	var x := before if left and before >= area.position.x or after + size.x > area.end.x else after
	position = Vector2(clampf(x, area.position.x, area.end.x - size.x),
			clampf(place.get_center().y - size.y / 2.0, area.position.y, maxf(area.end.y - size.y, area.position.y)))
