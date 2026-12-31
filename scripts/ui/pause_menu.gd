class_name PauseMenu
extends CanvasLayer
# Settings, on the Escape key and the gear in the corner: volumes, saving and leaving. The question mark beside it opens
# Help, a card for each dino. Battle decides what can be done
# (see `open`) and does it.

signal save_asked
signal menu_asked
signal desktop_asked
# Shown or hidden.
signal toggled(on: bool)

const WARNING := "Press again to leave"

# Asked when Escape is pressed with the menu shut. Returns whether it had another use for the key.
var before_opening := func() -> bool: return false
# The cards on the Help page.
var guide := DinoGuide.new()

var _shade := ColorRect.new()
var _corners: Array[Button] = []
var _tabs := {}
var _plate: Control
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
	for help: bool in [false, true]:
		var corner := _icon(self, help, open_help if help else toggle)
		corner.theme = Rig.theme()
		corner.theme_type_variation = Rig.SMALL
		corner.position = Vector2(1234 if help else 1196, 678)
		corner.custom_minimum_size = Vector2(34, 34)
		corner.size = corner.custom_minimum_size
		corner.focus_mode = Control.FOCUS_NONE
		_corners.append(corner)

	_shade.color = Color(Rig.INK, 0.65)
	_shade.theme = Rig.theme()
	_shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_shade.visible = false
	add_child(_shade)
	var column := Rig.plate(_shade, Rect2(440, 120, 400, 480), 26.0)
	column.add_theme_constant_override("separation", 12)
	_plate = column.get_parent()
	guide.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	guide.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shade.add_child(guide)
	for help: bool in [false, true]:
		var tab := _icon(_shade, help, _show_tab.bind(help))
		tab.theme_type_variation = Rig.SEGMENT
		tab.toggle_mode = true
		tab.position = Vector2(500 if help else 440, 24)
		tab.custom_minimum_size = Vector2(52, 48)
		_tabs[help] = tab
	var shut := Rig.button(_shade, "Close", toggle)
	shut.position = Vector2(1126, 26)
	shut.custom_minimum_size.x = 130
	Rig.heading(column, "Settings", 46)
	Rig.stripes(column, Rect2(0, 0, 0, 14))
	Sound.add_sliders(column)
	Sound.add_mute(column)
	Rig.space(column)
	_note = Rig.wrapped(column, "", 15)
	_note.custom_minimum_size.y = 44
	_note.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	Rig.button(column, "Back to the game", toggle, true, false, 24)
	_save_button = Rig.button(column, "Save", func() -> void: save_asked.emit())
	_menu_button = Rig.button(column, "", _leave.bind(menu_asked))
	_desktop_button = Rig.button(column, "", _leave.bind(desktop_asked))


func _icon(parent: Node, help: bool, action: Callable) -> Button:
	return Rig.icon_button(parent, "help" if help else "gear", "Help" if help else "Settings", action)


# Before anything else, so that nothing on the screen can take the key.
func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.keycode == KEY_ESCAPE:
		if event.pressed and not event.echo and (is_open() or not before_opening.call()):
			toggle()
		get_viewport().set_input_as_handled()


func is_open() -> bool:
	return _shade.visible


func toggle() -> void:
	_shade.visible = not _shade.visible
	for corner in _corners:
		corner.visible = not _shade.visible
	_show_tab(false)
	if _shade.visible:
		get_viewport().gui_release_focus()
	toggled.emit(_shade.visible)


# Open at the Help page.
func open_help() -> void:
	if not is_open():
		toggle()
	_show_tab(true)


func _show_tab(help: bool) -> void:
	_plate.visible = not help
	guide.visible = help
	for tab: bool in _tabs:
		_tabs[tab].set_pressed_no_signal(tab == help)
	if help:
		guide.open()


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
