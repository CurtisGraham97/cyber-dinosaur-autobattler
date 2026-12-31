class_name Unit
extends Node2D
# Shows one Fighter. This node draws its bars and labels over the 3D view, placed where
# its feet are on screen; its body is the Figure.

const FLOAT_TIME := 1.1
const PARTNER_COLOR := Color(1.0, 0.75, 0.35)
# One for each side, in order.
const SIDE_NAMES := ["Blue", "Red", "Green", "Yellow", "Purple", "White"]
const SIDE_COLORS := [Board.PLAYER_COLOR, Board.ENEMY_COLOR, Color(0.35, 0.9, 0.35), Color(1.0, 0.85, 0.2), Color(0.75, 0.45, 1.0), Color(0.92, 0.92, 0.96)]

var fighter: Fighter
var figure := Figure.new()
# Height of the figure on screen, in pixels.
var figure_height := 0.0
# Health as shown. It lags behind the fighter so bars drop when an attack lands.
var shown := {"shield": 0.0, "armour": 0.0, "hp": 0.0}
var selected := false
# Shown above the bars, such as the chance to hit.
var hint := ""
# Whose it is, where that needs saying, and whether that is a co-op partner.
var player := ""
var partner := false
# Names its weapon too. There is no room for that from far away.
var close_up := true
# Greyed out once it has acted.
var spent := false

var _float_text := ""
var _float_color := Color.WHITE
var _float_time := 0.0


func setup(p_fighter: Fighter) -> void:
	fighter = p_fighter
	figure.setup(fighter)
	refresh_health()


static func side_color(side: int) -> Color:
	return SIDE_COLORS[side]


func refresh_health() -> void:
	shown = {"shield": fighter.shield, "armour": fighter.armour, "hp": fighter.hp}


# Text that rises from the unit and fades.
func float_text(text: String, color: Color) -> void:
	_float_text = text
	_float_color = color
	_float_time = FLOAT_TIME


func _process(delta: float) -> void:
	_float_time = maxf(_float_time - delta, 0.0)
	figure.refresh(self)
	queue_redraw()


func _draw() -> void:
	var weapon_color: Color = Color.WHITE if fighter.weapon == "" else Gear.ITEMS[fighter.weapon]["color"]
	var top := -figure_height - 8.0
	if shown["hp"] > 0.0:
		var fade := 0.45 if spent else 1.0
		_draw_bar(top, shown["hp"], fighter.max_hp, Color(0.3, 1.0, 0.4, fade))
		_draw_bar(top - 7.0, shown["armour"], fighter.max_armour, Color(1.0, 0.65, 0.2, fade))
		_draw_bar(top - 14.0, shown["shield"], fighter.max_shield, Color(0.4, 0.9, 1.0, fade))
		if player == "":
			_draw_label(22.0, fighter.display_name, 14, Color(side_color(fighter.side).lightened(0.35), fade))
		else:
			_draw_label(22.0, "%s (%s)" % [fighter.display_name, player], 14, Color(PARTNER_COLOR if partner else side_color(fighter.side).lightened(0.35), fade))
		if fighter.weapon != "" and close_up:
			_draw_label(35.0, Gear.ITEMS[fighter.weapon]["name"] + " " + Gear.NUMERALS[fighter.weapon_tier], 13, Color(weapon_color, fade))
		var y := 35.0 if fighter.weapon == "" or not close_up else 48.0
		for state in [[fighter.bristling, "Bristling", Rig.GOLD], 
				[fighter.blinded > 0, "Blinded", Rig.RED], [fighter.slowed, "Slowed", Rig.RED]]:
			if state[0]:
				_draw_label(y, state[1], 14, state[2])
				y += 13.0
		if hint != "":
			_draw_label(top - 20.0, hint, 21, Rig.GOLD)
	if _float_time > 0.0:
		var rise := 34.0 * (1.0 - _float_time / FLOAT_TIME)
		_draw_label(top - 20.0 - rise, _float_text, 22, Color(_float_color, minf(_float_time * 2.0, 1.0)))


func _draw_label(y: float, text: String, size: int, color: Color) -> void:
	var at := Vector2(-120, y)
	draw_string_outline(Rig.head(), at, text, HORIZONTAL_ALIGNMENT_CENTER, 240, size, 5, Color(Rig.INK, 0.9 * color.a))
	draw_string(Rig.head(), at, text, HORIZONTAL_ALIGNMENT_CENTER, 240, size, color)


func _draw_bar(y: float, amount: float, full: float, color: Color) -> void:
	if full <= 0.0:
		return
	draw_rect(Rect2(-24, y - 2, 48, 9), Color(Rig.INK, color.a))
	draw_rect(Rect2(-22, y, 44.0 * clampf(amount / full, 0.0, 1.0), 5), color)
