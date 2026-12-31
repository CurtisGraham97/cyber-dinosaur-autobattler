class_name ArrivalPlate
extends PanelContainer
# Pops up for a few seconds when enemies join a battle, to say who they are and what they carry.
# It never gets in the way of the mouse.

const HOLD := 3.0
const FADE := 0.25
# Below the top bar, or below the plate that says it is this player's turn.
const HIGH := 72.0
const LOW := 206.0

var lines: Array[String] = []
var _column := VBoxContainer.new()
var _tween: Tween


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	theme = Rig.theme()
	var style := RigPlate.make(Color("8e3230"), Color("6b2224"), Rig.INK, 16, Vector2(26, 10))
	add_theme_stylebox_override("panel", style)
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.add_theme_constant_override("separation", 2)
	add_child(_column)
	hide()


func announce(newcomers: Array) -> void:
	lines = describe(newcomers)
	for child in _column.get_children():
		_column.remove_child(child)
		child.queue_free()
	for line in lines:
		Rig.heading(_column, line, 26).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	reset_size()
	show()
	if _tween != null:
		_tween.kill()
	modulate.a = 0.0
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", 1.0, FADE)
	_tween.tween_interval(HOLD)
	_tween.tween_property(self, "modulate:a", 0.0, FADE)
	_tween.tween_callback(hide)


# Put it away at once.
func dismiss() -> void:
	if _tween != null:
		_tween.kill()
	hide()


func place(lower: bool) -> void:
	position = Vector2((1280.0 - size.x) / 2.0, LOW if lower else HIGH)


# A line for each kind of newcomer, such as "A Raptor with Laser II appeared!"
static func describe(newcomers: Array) -> Array[String]:
	var counts := {}
	for f: Fighter in newcomers:
		var arms := []
		if f.weapon != "":
			arms.append("%s %s" % [Gear.ITEMS[f.weapon]["name"], Gear.NUMERALS[f.weapon_tier]])
		if f.gear.has("bomb"):
			arms.append("a bomb")
		var who := "%s %s%s appeared!" % ["An" if f.display_name.left(1).to_upper() in "AEIOU" else "A", f.display_name,
				"" if arms.is_empty() else " with " + " and ".join(arms)]
		counts[who] = counts.get(who, 0) + 1
	var out: Array[String] = []
	for who: String in counts:
		out.append(who if counts[who] == 1 else "%s  x%d" % [who, counts[who]])
	return out
