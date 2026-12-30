class_name PauseMenu
extends CanvasLayer
# The menu on the Escape key: volumes, saving and leaving. Battle decides what can be done
# (see `open`) and does it.

signal save_asked
signal menu_asked
signal desktop_asked
# Shown or hidden.
signal toggled(on: bool)

const WARNING := "Press again to leave"

var _shade := ColorRect.new()
var _note: Label
var _save_button: Button
var _menu_button: Button
var _desktop_button: Button
# What leaving would lose, or "" if it is safe.
var _risk := ""


func _ready() -> void:
	layer = 20
	process_mode = PROCESS_MODE_ALWAYS
	# For the mouse, over the bottom right corner that every screen keeps free.
	var corner := Rig.small_button(self, "Menu", toggle)
	corner.theme = Rig.theme()
	corner.position = Vector2(1196, 684)
	corner.custom_minimum_size = Vector2(72, 28)
	corner.focus_mode = Control.FOCUS_NONE

	_shade.color = Color(Rig.INK, 0.65)
	_shade.theme = Rig.theme()
	_shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_shade.visible = false
	add_child(_shade)
	var column := Rig.plate(_shade, Rect2(440, 120, 400, 480), 26.0)
	column.add_theme_constant_override("separation", 12)
	Rig.heading(column, "Menu", 46)
	Rig.stripes(column, Rect2(0, 0, 0, 14))
	Sound.add_sliders(column)
	Rig.space(column)
	_note = Rig.wrapped(column, "", 15)
	_note.custom_minimum_size.y = 44
	_note.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	Rig.button(column, "Back to the game", toggle, true, false, 24)
	_save_button = Rig.button(column, "Save", func() -> void: save_asked.emit())
	_menu_button = Rig.button(column, "", _leave.bind(menu_asked))
	_desktop_button = Rig.button(column, "", _leave.bind(desktop_asked))


# Before anything else, so that nothing on the screen can take the key.
func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.keycode == KEY_ESCAPE:
		if event.pressed and not event.echo:
			toggle()
		get_viewport().set_input_as_handled()


func is_open() -> bool:
	return _shade.visible


func toggle() -> void:
	_shade.visible = not _shade.visible
	if _shade.visible:
		get_viewport().gui_release_focus()
	toggled.emit(_shade.visible)


# Set what the menu offers. `risk` is what leaving would lose: then it takes a second press.
func offer(can_save: bool, can_exit_to_menu: bool, note: String, risk := "") -> void:
	_save_button.visible = can_save
	_menu_button.visible = can_exit_to_menu
	_menu_button.text = "Exit to menu"
	_desktop_button.text = "Exit to desktop"
	_risk = risk
	say(note)


func say(text: String) -> void:
	_note.text = text


func _leave(how: Signal) -> void:
	var button := _menu_button if how == menu_asked else _desktop_button
	if _risk != "" and button.text != WARNING:
		_menu_button.text = "Exit to menu"
		_desktop_button.text = "Exit to desktop"
		button.text = WARNING
		say(_risk)
		return
	how.emit()
