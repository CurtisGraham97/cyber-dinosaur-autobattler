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
# Bosses already introduced, so that trying again goes straight to the fight.
var _met := {}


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


func introduce_boss(run: Campaign) -> void:
	var key := [run.world_id, run.world_seed, run.continent]
	if run.stop()["kind"] == "boss" and not _met.has(key):
		_met[key] = true
		tell([Story.boss(run)])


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
	var before := ""
	for line: Array in page["lines"]:
		_add_line(line[0], line[1], line[0] != before)
		before = line[0]
	for choice: Array in page.get("choices", []):
		_add_button(choice[0], _choose.bind(choice[1]))
	if not page.has("choices"):
		_add_button(page["button"], _next)
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, FADE)


# `named` is whether to say who it is, which a second line in a row doesn't need.
func _add_line(who: String, text: String, named: bool) -> void:
	if who == "":
		Rig.wrapped(column, text, 17, Rig.TEXT)
		return
	var color := Rig.GOLD if who == Story.PELL else Rig.CYAN
	var said := VBoxContainer.new()
	said.add_theme_constant_override("separation", 0)
	column.add_child(said)
	if named:
		Rig.heading(said, who, 20, color)
	Rig.wrapped(said, "\"%s\"" % text if not text.contains("\"") else text, 17, color.lerp(Rig.TEXT, 0.6))


func _add_button(text: String, action: Callable) -> void:
	Rig.button(column, text, action, true, false, 24).custom_minimum_size.y = 52


func _choose(page: Dictionary) -> void:
	pages.insert(1, page)
	_next()


func _next() -> void:
	pages.pop_front()
	if pages.is_empty():
		hide()
	else:
		_show_page()
