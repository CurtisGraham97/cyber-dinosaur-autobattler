class_name StoryScreen
extends Control
# Covers whatever is underneath with a picture and a few lines of story, one page after another,
# until the player clicks through them. For the pages, see Story.

const FADE := 0.35
const WIDE := 530.0

var pages: Array = []
var picture := TextureRect.new()
var column: VBoxContainer
var _plate: PanelContainer
# Bosses whose fall has been told, so that drawing the screen again doesn't repeat it.
var _fallen := {}


func _init() -> void:
	size = Vector2(1280, 720)
	theme = Rig.theme()
	hide()
	Rig.fill_picture(self, picture)
	column = Rig.fitted_plate(self, Vector2(44, 44), WIDE, 26.0)
	column.add_theme_constant_override("separation", 14)
	_plate = column.get_parent()
	# The pictures keep their left side calm, so the plate goes in the middle of that.
	_plate.resized.connect(func() -> void: _plate.position.y = roundf((720.0 - _plate.size.y) / 2.0))


# Show these pages after any that are still waiting.
func tell(more: Array) -> void:
	pages.append_array(more)
	if not visible and not pages.is_empty():
		show()
		_show_page()


# What there is to tell, if anything, after the boss of this continent.
func tell_fall(run: Campaign, continent: int) -> void:
	var key := [run.world_id, run.world_seed, continent]
	var page := Story.after_boss(run.world_id, continent)
	if not page.is_empty() and not _fallen.has(key):
		_fallen[key] = true
		tell([page])


# Put it all away at once.
func dismiss() -> void:
	pages.clear()
	hide()


func _show_page() -> void:
	var page: Dictionary = pages[0]
	picture.texture = load("res://assets/story/%s.webp" % page["picture"])
	for child in column.get_children():
		column.remove_child(child)
		child.queue_free()
	var title := Rig.heading(column, page["title"], 46)
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	title.add_theme_constant_override("line_spacing", -12)
	Rig.stripes(column, Rect2(0, 0, 0, 12))
	for line: Array in page["lines"]:
		_add_line(line[0], line[1])
	Rig.button(column, page["button"], _next, true, false, 24).custom_minimum_size.y = 52
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, FADE)


func _add_line(who: String, text: String) -> void:
	if who == "":
		Rig.wrapped(column, text, 17, Rig.TEXT)
		return
	var said := VBoxContainer.new()
	said.add_theme_constant_override("separation", 0)
	column.add_child(said)
	Rig.heading(said, who, 20, Rig.CYAN)
	Rig.wrapped(said, "\"%s\"" % text, 17, Rig.CYAN.lerp(Rig.TEXT, 0.6))


func _next() -> void:
	pages.pop_front()
	if pages.is_empty():
		hide()
	else:
		_show_page()
