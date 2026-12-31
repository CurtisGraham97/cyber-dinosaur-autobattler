class_name WinScreen
extends Control
# Covers the battle when this player's side wins online: a picture in the side's colour, how it
# went, and what to do next.

signal rematch_asked
signal leave_asked

const FADE := 0.4

var picture := TextureRect.new()
var rematch_button: Button
var _about: Label
var _losses: Label
var _news: Label
# What was being said when it opened, which is not news.
var _said := ""


func _init() -> void:
	size = Vector2(1280, 720)
	theme = Rig.theme()
	hide()
	Rig.fill_picture(self, picture)
	var column := Rig.fitted_plate(self, Vector2(44, 44), 420, 26.0)
	column.add_theme_constant_override("separation", 12)
	Rig.heading(column, "Victory!", 88)
	Rig.stripes(column, Rect2(0, 0, 0, 14))
	_about = Rig.wrapped(column, "", 20, Rig.TEXT)
	_losses = Rig.wrapped(column, "", 17)
	_news = Rig.wrapped(column, "", 17, Rig.GOLD)
	rematch_button = _add_button(column, "Rematch", rematch_asked.emit, true)
	_add_button(column, "See the battlefield", hide)
	_add_button(column, "Leave", leave_asked.emit)


func _add_button(column: Container, text: String, action: Callable, primary := false) -> Button:
	var button := Rig.button(column, text, action, primary, false, 26)
	button.custom_minimum_size.y = 58
	return button


func open(side: int, about: String, losses: String, said: String) -> void:
	picture.texture = load("res://assets/story/win_%d.webp" % side)
	_about.text = about
	_losses.text = losses
	_said = said
	show()
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, FADE)


# Keep up with what the other players do, such as asking for a rematch.
func refresh(said: String, can_rematch: bool) -> void:
	_news.text = said if said != _said else ""
	_news.visible = _news.text != ""
	rematch_button.disabled = not can_rematch
