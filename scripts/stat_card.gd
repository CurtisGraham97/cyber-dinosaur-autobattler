class_name StatCard
extends PanelContainer
# The stats of the selected dino, friend or foe, laid out along the control panel. It can
# also float over the map, on a plate of its own and without the picture.

const LAYERS := {
	"Shield": ["shield", "max_shield", Color(0.4, 0.9, 1.0)],
	"Armour": ["armour", "max_armour", Color(1.0, 0.65, 0.2)],
	"Flesh": ["hp", "max_hp", Color(0.3, 1.0, 0.4)],
}
const TAGS := {
	"small": "Can enter trees", "aquatic": "Not slowed by water",
	"unarmed": "Can't attack",
}

# Takes the pictures.
var portraits: Portraits

# What the card says now, to rebuild it only when that changes.
var _showing := []


func _ready() -> void:
	theme = Rig.theme()
	hide()


# `whose` is who it belongs to, such as "Enemy". Hides the card if there is no unit.
func show_unit(u: Unit, whose: String, floating := false) -> void:
	visible = u != null
	if u == null:
		return
	var f := u.fighter
	var now := [f.type_id, f.display_name, f.side, whose, u.shown.duplicate(), f.max_shield, f.max_armour, f.max_hp, f.attack, f.shot_power, f.shot_range,
			f.accuracy, f.evasion, f.move_total(), f.used, f.bristling, f.gear.duplicate(), f.stunned, f.armed, floating, f.slowed, f.blinded, f.rest,
			f.extra, f.watching, f.elusive, f.scared, f.marked, f.plates, f.perks]
	if now == _showing:
		return
	_showing = now
	for child in get_children():
		remove_child(child)
		child.queue_free()
	add_theme_stylebox_override("panel", Rig.plate_style(Vector2(16, 10)) if floating else StyleBoxEmpty.new())
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	add_child(row)
	if not floating:
		Rig.screen(row, portraits.dino_texture({"id": f.type_id, "gear": f.gear}), 96).custom_minimum_size.x = 150
	_add_health(row, u, whose)
	var chips := HBoxContainer.new()
	row.add_child(chips)
	if not "unarmed" in f.tags:
		_add_attack(chips, "Melee", f, false)
		if f.shot_range > 0:
			_add_attack(chips, "Ranged, %d hexes" % f.shot_range, f, true)
	Rig.chip(chips, "Evasion", "%d%%" % f.evasion)
	Rig.chip(chips, "Move", "%d" % f.move_total() if f.used == 0 else "%d of %d" % [maxi(f.move_total() + f.extra - f.used, 0), f.move_total() + f.extra])
	_add_notes(row, f)
	tooltip_text = "%s: %s" % [Ability.TYPES[f.type_id]["name"], Ability.info(f.type_id, f.gear.has("implant"))] if Ability.TYPES.has(f.type_id) else ""
	if Ability.TYPES.has(f.type_id):
		for extra: Array in Ability.extras(f.type_id):
			tooltip_text += "\n%s: %s" % extra
	if Catalog.group(f.type_id) != "":
		tooltip_text += "\n%s. %s" % [Catalog.matchup(f.type_id), Catalog.matchup_how(f.type_id)]
	for id: String in f.perks:
		tooltip_text += "\n%s: %s" % [Tech.TYPES[id]["name"], Tech.TYPES[id]["info"]]
	# Shrink to fit.
	reset_size.call_deferred()


# Its damage and how often it hits.
func _add_attack(chips: Container, title: String, f: Fighter, ranged: bool) -> void:
	Rig.chip(chips, title, "%d at %d%%" % [roundi(f.damage(ranged)), f.aim(ranged)], 96.0)


func _add_health(row: Container, u: Unit, whose: String) -> void:
	var f := u.fighter
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 226
	column.size_flags_vertical = SIZE_SHRINK_CENTER
	column.add_theme_constant_override("separation", 0)
	row.add_child(column)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	column.add_child(top)
	Rig.heading(top, f.display_name, 26)
	Rig.label(top, whose, 14, Unit.side_color(f.side).lightened(0.35)).size_flags_vertical = SIZE_SHRINK_CENTER
	for layer in LAYERS:
		var full: float = f.get(LAYERS[layer][1])
		if full <= 0.0:
			continue
		var amount: float = u.shown[LAYERS[layer][0]]
		var line := HBoxContainer.new()
		column.add_child(line)
		Rig.label(line, layer, 13).custom_minimum_size.x = 50
		Rig.gauge(line, amount / full, LAYERS[layer][2])
		Rig.heading(line, "%d / %d" % [ceili(amount), roundi(full)], 16).custom_minimum_size.x = 64


# Gear and anything special about it.
func _add_notes(row: Container, f: Fighter) -> void:
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 210
	column.size_flags_vertical = SIZE_SHRINK_CENTER
	column.add_theme_constant_override("separation", -3)
	row.add_child(column)
	if f.stunned:
		Rig.heading(column, "Stunned: misses its next go", 16, Color("ffe633"))
	if f.bristling:
		Rig.heading(column, "Bristling", 16, Rig.GOLD)
	var good := []
	if f.watching:
		good.append("On overwatch")
	if f.elusive:
		good.append("Got clear: %d%% harder to hit" % Tech.NUMBERS["elusive"])
	if f.plates:
		good.append("Plates ready")
	if not good.is_empty():
		Rig.wrapped(column, ", ".join(good), 13, Rig.CYAN)
	var harm := []
	if f.scared:
		harm.append("Frightened: -%d%%" % Tech.NUMBERS["apex"])
	if f.marked:
		harm.append("Marked for melee")
	if f.blinded > 0:
		harm.append("Blinded: -%d%%" % f.blinded)
	if f.slowed:
		harm.append("Slowed: -%d move" % Ability.SLOW)
	if not harm.is_empty():
		Rig.wrapped(column, ", ".join(harm), 13, Rig.RED)
	if Ability.TYPES.has(f.type_id):
		Rig.heading(column, "%s%s" % [Ability.TYPES[f.type_id]["name"], "" if f.rest == 0 else ", resting"], 16, Rig.GOLD)
	if f.weapon != "":
		var weapon: Dictionary = Gear.ITEMS[f.weapon]
		Rig.wrapped(column, "%s %s, best against %s%s" % [weapon["name"], Gear.NUMERALS[f.weapon_tier],
				"everything" if weapon["good_vs"] == "all" else weapon["good_vs"], ", with splash" if f.splash > 0.0 else ""], 13, weapon["color"])
	if f.gear.has("bomb"):
		Rig.wrapped(column, "%s %s, %s" % ["Bomb" if "flying" in f.tags else "Kamikaze bomb", Gear.NUMERALS[f.gear["bomb"]],
				"%d damage" % roundi(f.bomb) if f.armed else "used"], 13, Rig.GOLD)
	var fitted := f.gear.keys().filter(func(item: String) -> bool: return not Gear.is_weapon(item) and item != "bomb") \
			.map(func(item: String) -> String: return Gear.title(item, f.gear[item], f.type_id))
	if not fitted.is_empty():
		Rig.wrapped(column, ", ".join(fitted), 13, Rig.CYAN)
	if Catalog.class_line(f.type_id) != "":
		Rig.wrapped(column, Catalog.class_line(f.type_id), 13)
	for tag in f.tags:
		if TAGS.has(tag):
			Rig.wrapped(column, TAGS[tag], 13)
