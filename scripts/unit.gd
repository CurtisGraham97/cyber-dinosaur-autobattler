class_name Unit
extends Node2D

var type_id := ""
var display_name := ""
var side := 0
var max_hp := 1.0
var hp := 1.0
var shield := 0.0
var attack := 1.0
var interval := 1.0
var attack_range := 40.0
var speed := 60.0
var cooldown := 0.0
var flash := 0.0
var color := Color.WHITE


func setup(id: String, p_side: int, power := 1.0) -> void:
	var d := Catalog.get_type(id)
	type_id = id
	display_name = d["name"]
	side = p_side
	max_hp = float(d["hp"]) * power
	hp = max_hp
	shield = float(d["shield"]) * power
	attack = float(d["attack"]) * power
	interval = float(d["interval"])
	attack_range = float(d["range"])
	speed = float(d["speed"])
	color = d["color"] if side == 0 else (d["color"] as Color).lerp(Color.RED, 0.45)


func take_damage(amount: float) -> bool:
	var absorbed := minf(shield, amount)
	shield -= absorbed
	hp -= amount - absorbed
	flash = 0.12
	return hp <= 0.0


func _process(delta: float) -> void:
	flash = maxf(flash - delta, 0.0)
	queue_redraw()


func _draw() -> void:
	var body := Color.WHITE if flash > 0.0 else color
	draw_circle(Vector2.ZERO, 18.0, body)
	if shield > 0.0:
		draw_arc(Vector2.ZERO, 24.0, 0.0, TAU, 32, Color(0.4, 0.9, 1.0, 0.9), 3.0)
	var ratio := clampf(hp / max_hp, 0.0, 1.0)
	draw_rect(Rect2(-20, -30, 40, 5), Color(0.2, 0.2, 0.2))
	draw_rect(Rect2(-20, -30, 40.0 * ratio, 5), Color(0.3, 1.0, 0.4))
	draw_string(ThemeDB.fallback_font, Vector2(-30, 34), display_name, HORIZONTAL_ALIGNMENT_CENTER, 60, 12)
