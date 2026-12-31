class_name DinoGuide
extends Control
# A card for each kind of dino: its stats, everything it can do and what it is good and bad
# against. Everything on it comes from Catalog, Ability and Match, so it can't go out of date.

const GOOD := Color("8dffa5")
# What each action takes the place of; the others take the place of all attacks.
const HOW := {"": "", "pounce": "instead of its melee attack", "spit": "instead of its ranged attack"}

# Takes the pictures.
var portraits: Portraits
# The dino whose card is open.
var showing := ""

var _tiles := {}
var _card: PanelContainer


# Fill the page the first time it is opened: the pictures take a moment.
func open(id := "") -> void:
	if _tiles.is_empty():
		_add_tiles()
	show_dino(id if id != "" else showing if showing != "" else Catalog.TYPES.keys()[0])


func _add_tiles() -> void:
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	Rig.plate(self, Rect2(24, 84, 244, 612), 14.0).add_child(grid)
	for id: String in Catalog.TYPES:
		var tile := Rig.button(grid, "", show_dino.bind(id))
		tile.theme_type_variation = Rig.CELL
		tile.custom_minimum_size = Vector2(105, 92)
		var picture := Rig.picture(tile, portraits.texture(id), Vector2(97, 64))
		picture.position = Vector2(4, 4)
		var title := Rig.heading(tile, Catalog.get_type(id)["name"], 17)
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		title.position = Vector2(0, 68)
		title.custom_minimum_size.x = 105
		_tiles[id] = tile


func show_dino(id: String) -> void:
	showing = id
	for other: String in _tiles:
		_tiles[other].disabled = other == id
	if _card != null:
		remove_child(_card)
		_card.queue_free()
	var type := Catalog.get_type(id)
	var body := Rig.plate(self, Rect2(280, 84, 976, 612), 20.0)
	_card = body.get_parent()
	var halves := HBoxContainer.new()
	halves.add_theme_constant_override("separation", 24)
	halves.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(halves)

	var left := _column(halves, 380.0)
	var top := HBoxContainer.new()
	left.add_child(top)
	Rig.heading(top, type["name"], 48)
	Rig.space(top)
	var facts := Rig.heading(top, "%d gold" % type["cost"], 24, Rig.GOLD)
	facts.size_flags_vertical = SIZE_SHRINK_CENTER
	Rig.screen(left, portraits.dino_texture({"id": id, "gear": {}}, Vector2i(640, 340)), 210)
	if Catalog.class_line(id) != "":
		Rig.heading(left, Catalog.class_line(id), 18, Rig.CYAN).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Rig.wrapped(left, type["info"], 16, Rig.TEXT)
	_add_stats(left, type)

	var right := _column(halves, 530.0)
	right.size_flags_horizontal = SIZE_EXPAND_FILL
	Rig.heading(right, "Abilities", 26)
	var own: Dictionary = Ability.TYPES[id]
	_add_ability(right, own["name"], HOW.get(own.get("action", ""), "instead of attacking"), Ability.info(id))
	for extra: Array in Ability.extras(id):
		_add_ability(right, extra[0], "", extra[1])
	_add_ability(right, own["upgrade"], "Primal Implant, %d gold at a tech shop" % Gear.next_cost({}, "implant"), Ability.gain(id), Rig.CYAN)
	Rig.space(right)
	var edges := HBoxContainer.new()
	edges.add_theme_constant_override("separation", 10)
	right.add_child(edges)
	_add_edge(edges, "Strong against", Catalog.strong_against(id), GOOD)
	_add_edge(edges, "Weak against", Catalog.weak_against(id), Rig.RED)


func _column(parent: Container, wide: float) -> VBoxContainer:
	var out := VBoxContainer.new()
	out.custom_minimum_size.x = wide
	out.add_theme_constant_override("separation", 10)
	parent.add_child(out)
	return out


func _add_stats(parent: Container, type: Dictionary) -> void:
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	parent.add_child(grid)
	var shot: Dictionary = type.get("shot", {})
	for stat: Array in [
		["Flesh", "%d" % type["hp"]],
		["Armour", "%d" % type["armour"]],
		["Move, in hexes", "%d" % type["move"]],
		["Melee" if type["range"] == 1 else "Melee, %d hexes" % type["range"], "%d at %d%%" % [roundi(type["attack"]), type["accuracy"]]],
		["Ranged" if shot.is_empty() else "Ranged, %d hexes" % shot["range"], "-" if shot.is_empty() else "%d at %d%%" % [shot["attack"], shot["accuracy"]]],
		["Evasion", "%d%%" % type["evasion"]],
	]:
		Rig.chip(grid, stat[0], stat[1], 122.0)


func _add_ability(parent: Container, title: String, how: String, text: String, color := Rig.GOLD) -> void:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 0)
	parent.add_child(box)
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 10)
	box.add_child(line)
	Rig.heading(line, title, 20, color)
	if how != "":
		Rig.label(line, how, 13, Rig.SOFT).size_flags_vertical = SIZE_SHRINK_CENTER
	Rig.wrapped(box, text, 15, Rig.TEXT)


# `edge` is {ids, why}, as Catalog gives it.
func _add_edge(parent: Container, title: String, edge: Dictionary, color: Color) -> void:
	var tray := Rig.tray(parent, 10.0)
	tray.size_flags_horizontal = SIZE_EXPAND_FILL
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 4)
	tray.add_child(column)
	Rig.heading(column, title, 22, color)
	var row := HBoxContainer.new()
	column.add_child(row)
	for id: String in edge["ids"]:
		var box := VBoxContainer.new()
		box.add_theme_constant_override("separation", 0)
		row.add_child(box)
		Rig.picture(box, portraits.texture(id), Vector2(74, 50))
		Rig.heading(box, Catalog.get_type(id)["name"], 15).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Rig.wrapped(column, edge["why"], 14).custom_minimum_size = Vector2(230, 58)
