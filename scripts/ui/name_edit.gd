class_name NameEdit
extends LineEdit
# A box for typing a dino's name, in place of the name itself. Enter or a click anywhere else
# keeps what was typed; Escape, which PauseMenu passes on, doesn't.

signal closed(kept: bool)

var _shut := false


# Add one that is ready to type in.
static func make(parent: Node, now: String) -> NameEdit:
	var out := NameEdit.new()
	out.text = now
	out.max_length = Fighter.MAX_NAME
	out.select_all_on_focus = true
	out.add_theme_font_size_override("font_size", 15)
	for state in ["normal", "focus"]:
		var style: StyleBoxFlat = Rig.theme().get_stylebox(state, "LineEdit").duplicate()
		style.set_content_margin_all(3)
		style.set_border_width_all(2)
		out.add_theme_stylebox_override(state, style)
	out.text_submitted.connect(func(_text: String) -> void: out.close(true))
	parent.add_child(out)
	# Once the page is laid out. It may have been made again by then.
	(func() -> void:
		if is_instance_valid(out) and out.is_visible_in_tree():
			out.grab_focus()).call_deferred()
	return out


# The button that asks for one.
static func pencil(parent: Node, action: Callable) -> Button:
	var out := Rig.icon_button(parent, "pencil", "Name this dino", action)
	out.theme_type_variation = Rig.SMALL
	out.custom_minimum_size = Vector2(24, 24)
	out.size = out.custom_minimum_size
	out.focus_mode = Control.FOCUS_NONE
	out.size_flags_vertical = SIZE_SHRINK_CENTER
	return out


# Whether the keyboard is being typed on, so that keys shouldn't do anything else.
static func is_typing(view: Viewport) -> bool:
	return view.gui_get_focus_owner() is LineEdit


func close(kept: bool) -> void:
	if not _shut:
		_shut = true
		closed.emit(kept)


# Before the page gets the click, so that what was clicked still works.
func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	if event is InputEventMouseButton and event.pressed and not Rect2(Vector2.ZERO, size).has_point(make_input_local(event).position):
		close(true)
	elif event is InputEventKey and event.keycode == KEY_TAB:
		get_viewport().set_input_as_handled()
