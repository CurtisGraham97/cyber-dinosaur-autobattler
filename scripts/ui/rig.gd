class_name Rig
extends RefCounted
# The look of the menus: battlefield machinery. Gunmetal plates with cut corners, hazard
# stripes, orange main buttons and dark teal screens. Give a page `Rig.theme()`, then build
# it from the parts below.
#
# Buttons are steel by default. Set theme_type_variation to PRIMARY for the main action, SMALL
# where there is little room, SEGMENT for one of a row of toggles, or CELL for a tile that is
# picked by clicking it (disabled shows it as picked).

const PRIMARY := &"RigPrimary"
const SMALL := &"RigSmall"
const SEGMENT := &"RigSegment"
const CELL := &"RigCell"
# A SMALL one that is switched on.
const SLOT_LIT := &"RigSlotLit"

const INK := Color("0d101c")
const DARK := Color("1b2036")
const PLATE := Color("2b3352")
const PLATE_LIGHT := Color("3a4468")
const SCREEN := Color("0c2a35")
const SCREEN_LINE := Color("134252")
const ORANGE := Color("ffa51f")
const ORANGE_DEEP := Color("f58d0c")
const GOLD := Color("ffc04d")
const RED := Color("ff9b91")
const CYAN := Color("7feeff")
const TEXT := Color("eef1ff")
const SOFT := Color("cfd6f2")
const DARK_TEXT := Color("15182a")

const HEAD_FONT := "res://assets/fonts/SairaCondensed-ExtraBold.ttf"
const BODY_FONT := "res://assets/fonts/Saira.ttf"

static var _theme: Theme
# The heavy lettering by size, see heading().
static var _heads := {}


static func theme() -> Theme:
	if _theme != null:
		return _theme
	_theme = Theme.new()
	var body := FontVariation.new()
	body.base_font = load(BODY_FONT)
	body.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): 500}
	_theme.default_font = body
	_theme.default_font_size = 15
	_theme.set_color("font_color", "Label", TEXT)

	var steel := [Color("5b678f"), Color("4a557b")]
	var orange := [Color("ffbe45"), Color("f79a12")]
	_add_button("Button", steel, Color.WHITE)
	for type in [PRIMARY, SMALL, SEGMENT]:
		_theme.set_type_variation(type, "Button")
	_add_button(PRIMARY, orange, DARK_TEXT)
	_add_button(SMALL, steel, Color.WHITE, Vector2(6, 2), 7, 15)
	_theme.set_type_variation(SLOT_LIT, "Button")
	_add_button(SLOT_LIT, orange, DARK_TEXT, Vector2(6, 2), 7, 15)
	_add_button(SEGMENT, steel, Color.WHITE)
	_theme.set_stylebox("pressed", SEGMENT, RigPlate.make(orange[0], orange[1], INK, 10, Vector2(14, 6), true))
	_theme.set_stylebox("hover_pressed", SEGMENT, _theme.get_stylebox("pressed", SEGMENT))
	_theme.set_color("font_pressed_color", SEGMENT, DARK_TEXT)
	_theme.set_color("font_hover_pressed_color", SEGMENT, DARK_TEXT)
	_theme.set_type_variation(CELL, "Button")
	for state in ["normal", "hover", "pressed", "disabled"]:
		var cell := StyleBoxFlat.new()
		cell.bg_color = PLATE_LIGHT if state == "hover" else DARK
		cell.border_color = ORANGE if state in ["pressed", "disabled"] else INK
		cell.set_border_width_all(3 if state in ["pressed", "disabled"] else 2)
		_theme.set_stylebox(state, CELL, cell)

	var tip := StyleBoxFlat.new()
	tip.bg_color = INK
	tip.border_color = ORANGE
	tip.set_border_width_all(2)
	tip.set_content_margin_all(8)
	_theme.set_stylebox("panel", "TooltipPanel", tip)

	var entry := StyleBoxFlat.new()
	entry.bg_color = SCREEN
	entry.border_color = INK
	entry.set_border_width_all(3)
	entry.set_content_margin_all(8)
	entry.content_margin_left = 14
	_theme.set_stylebox("normal", "LineEdit", entry)
	var typing: StyleBoxFlat = entry.duplicate()
	typing.border_color = CYAN
	typing.draw_center = false
	_theme.set_stylebox("focus", "LineEdit", typing)
	_theme.set_color("font_color", "LineEdit", TEXT)
	_theme.set_color("font_placeholder_color", "LineEdit", Color(SOFT, 0.55))
	_theme.set_color("caret_color", "LineEdit", CYAN)
	_theme.set_font_size("font_size", "LineEdit", 17)

	for part in ["slider", "grabber_area", "grabber_area_highlight"]:
		var bar := StyleBoxFlat.new()
		bar.bg_color = DARK if part == "slider" else ORANGE
		bar.border_color = INK
		bar.set_border_width_all(2)
		bar.content_margin_top = 5
		bar.content_margin_bottom = 5
		_theme.set_stylebox(part, "HSlider", bar)
	return _theme


# The heavy lettering, for text drawn by hand.
static func head() -> Font:
	return load(HEAD_FONT)


static func _add_button(type: StringName, colors: Array, text: Color, margin := Vector2(14, 6), cut := 10.0, size := 20) -> void:
	var top: Color = colors[0]
	var bottom: Color = colors[1]
	_theme.set_stylebox("normal", type, RigPlate.make(top, bottom, INK, cut, margin, true))
	_theme.set_stylebox("hover", type, RigPlate.make(top.lightened(0.2), bottom.lightened(0.15), INK, cut, margin, true))
	_theme.set_stylebox("pressed", type, RigPlate.make(bottom, top, INK, cut, margin, true))
	_theme.set_stylebox("disabled", type, RigPlate.make(DARK, DARK, INK, cut, margin))
	var focus := StyleBoxFlat.new()
	focus.draw_center = false
	focus.border_color = CYAN
	focus.set_border_width_all(2)
	_theme.set_stylebox("focus", type, focus)
	_theme.set_font("font", type, load(HEAD_FONT))
	_theme.set_font_size("font_size", type, size)
	for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		_theme.set_color(state, type, text)
	_theme.set_color("font_disabled_color", type, Color("99a2c4"))


# --- Parts

static func label(parent: Node, text: String, size: int, color := TEXT) -> Label:
	var out := Label.new()
	out.text = text
	out.add_theme_font_size_override("font_size", size)
	out.add_theme_color_override("font_color", color)
	out.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(out)
	return out


# A label in the heavy lettering, for names, numbers and titles.
static func heading(parent: Node, text: String, size: int, color := TEXT) -> Label:
	var out := label(parent, text, size, color)
	# The font leaves a lot of air above and below its lines, too much to stack in a panel.
	if not _heads.has(size):
		var font := FontVariation.new()
		font.base_font = load(HEAD_FONT)
		font.spacing_top = -roundi(size * 0.18)
		font.spacing_bottom = -roundi(size * 0.2)
		_heads[size] = font
	out.add_theme_font_override("font", _heads[size])
	return out


# A label that wraps to the width it is given.
static func wrapped(parent: Node, text: String, size: int, color := SOFT) -> Label:
	var out := label(parent, text, size, color)
	out.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	out.add_theme_constant_override("line_spacing", -2)
	return out


static func button(parent: Node, text: String, action: Callable, primary := false, disabled := false, size := 20) -> Button:
	var out := Button.new()
	out.text = text
	out.disabled = disabled
	if primary:
		out.theme_type_variation = PRIMARY
	out.add_theme_font_size_override("font_size", size)
	out.custom_minimum_size.y = 44
	out.pressed.connect(action)
	parent.add_child(out)
	return out


# A button for places with little room.
static func small_button(parent: Node, text: String, action: Callable, disabled := false) -> Button:
	var out := button(parent, text, action, false, disabled, 15)
	out.theme_type_variation = SMALL
	out.custom_minimum_size.y = 28
	return out


# A button with a symbol from MapIcons in place of words. `text` is its tooltip.
static func icon_button(parent: Node, icon: String, text: String, action: Callable) -> Button:
	var out := button(parent, "", action)
	out.tooltip_text = text
	# Even no text is as tall as its font.
	out.add_theme_font_size_override("font_size", 8)
	out.draw.connect(func() -> void:
		var on := out.toggle_mode and out.button_pressed
		MapIcons.draw(out, icon, out.size / 2.0, minf(out.size.x, out.size.y) * 0.32, DARK_TEXT if on else Color.WHITE))
	return out


static func plate_style(padding: Vector2, picked := false) -> RigPlate:
	return RigPlate.make(PLATE_LIGHT, PLATE, ORANGE if picked else INK, 16, padding)


# A plate at a place on the page. Returns the column to fill.
static func plate(parent: Node, rect: Rect2, padding := 16.0, picked := false) -> VBoxContainer:
	var panel := PanelContainer.new()
	panel.position = rect.position
	panel.custom_minimum_size = rect.size
	panel.add_theme_stylebox_override("panel", plate_style(Vector2(padding, padding), picked))
	parent.add_child(panel)
	var column := VBoxContainer.new()
	panel.add_child(column)
	return column


# A plate that is only as tall as what is on it.
static func fitted_plate(parent: Node, at: Vector2, wide: float, padding := 16.0) -> VBoxContainer:
	var column := plate(parent, Rect2(at, Vector2(wide, 0)), padding)
	var panel: PanelContainer = column.get_parent()
	# Its height is only known once the text has wrapped.
	panel.minimum_size_changed.connect(panel.reset_size)
	return column


# A dark tray to hold one thing on a plate.
static func tray(parent: Node, margin := 8.0, color := DARK) -> PanelContainer:
	var panel := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.border_color = INK
	style.set_border_width_all(2)
	style.set_content_margin_all(margin)
	panel.add_theme_stylebox_override("panel", style)
	parent.add_child(panel)
	return panel


# A picture on a scan-lined screen.
static func screen(parent: Node, texture: Texture2D, tall: float) -> PanelContainer:
	var panel := tray(parent, 6.0, SCREEN)
	panel.custom_minimum_size.y = tall
	panel.draw.connect(func() -> void:
		for y in range(22, int(panel.size.y) - 2, 22):
			panel.draw_line(Vector2(2, y), Vector2(panel.size.x - 2, y), SCREEN_LINE, 1.0))
	picture(panel, texture, Vector2.ZERO)
	return panel


static func picture(parent: Node, texture: Texture2D, size: Vector2) -> TextureRect:
	var out := TextureRect.new()
	out.texture = texture
	out.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	out.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	out.custom_minimum_size = size
	out.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(out)
	return out


static func space(parent: Node) -> void:
	var out := Control.new()
	out.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	out.size_flags_vertical = Control.SIZE_EXPAND_FILL
	out.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(out)


# A strip of hazard stripes.
static func stripes(parent: Node, rect: Rect2) -> Control:
	var out := Control.new()
	out.position = rect.position
	out.size = rect.size
	out.custom_minimum_size = rect.size
	out.clip_contents = true
	out.mouse_filter = Control.MOUSE_FILTER_IGNORE
	out.draw.connect(func() -> void:
		var tall := out.size.y
		out.draw_rect(Rect2(Vector2.ZERO, out.size), INK)
		for x in range(0, int(out.size.x + tall), 38):
			out.draw_colored_polygon(PackedVector2Array([Vector2(x, 2), Vector2(x + 18, 2), Vector2(x + 18 - tall * 0.7, tall - 2), Vector2(x - tall * 0.7, tall - 2)]), ORANGE))
	parent.add_child(out)
	return out


# A flat band across the page, with an edge along its top or bottom.
static func band(parent: Node, rect: Rect2, edge_on_top := false) -> ColorRect:
	var out := ColorRect.new()
	out.color = PLATE
	out.position = rect.position
	out.size = rect.size
	out.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(out)
	var line := ColorRect.new()
	line.color = INK
	line.position = Vector2(0, 0 if edge_on_top else rect.size.y - 4)
	line.size = Vector2(rect.size.x, 4)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	out.add_child(line)
	return out


# The band and stripes along the top of a page. Returns the row to fill.
static func header(parent: Node) -> HBoxContainer:
	band(parent, Rect2(0, 0, 1280, 64))
	stripes(parent, Rect2(0, 64, 1280, 12))
	var top := HBoxContainer.new()
	top.position = Vector2(20, 6)
	top.custom_minimum_size = Vector2(1240, 48)
	top.add_theme_constant_override("separation", 26)
	parent.add_child(top)
	return top


# A number with its name under it.
static func chip(parent: Node, text: String, value: String, wide := 58.0) -> void:
	var panel := tray(parent, 3.0)
	panel.custom_minimum_size.x = wide
	panel.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", -2)
	panel.add_child(column)
	heading(column, value, 22, GOLD).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label(column, text, 12, SOFT).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER


# A bar that is `part` full, from 0 to 1.
static func gauge(parent: Node, part: float, color: Color, wide := 90.0) -> void:
	var out := Control.new()
	out.custom_minimum_size = Vector2(wide, 14)
	out.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	out.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	out.mouse_filter = Control.MOUSE_FILTER_IGNORE
	out.draw.connect(func() -> void:
		out.draw_rect(Rect2(Vector2.ZERO, out.size), INK)
		out.draw_rect(Rect2(2, 2, (out.size.x - 4) * clampf(part, 0.0, 1.0), out.size.y - 4), color))
	parent.add_child(out)


# A picture that fills the whole screen.
static func fill_picture(parent: Node, picture: TextureRect) -> void:
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.size = Vector2(1280, 720)
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(picture)

