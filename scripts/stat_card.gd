class_name StatCard
extends HBoxContainer
# A dino, friend or foe, laid out along the toolbar: its picture, health, numbers, and everything
# it can do and carries, with what each of those does.

# Asked when the pencil beside its name is clicked, and when a new name is given.
signal rename_asked
signal named(text: String)

const LAYERS := {
	"Shield": ["shield", "max_shield", Color(0.4, 0.9, 1.0)],
	"Armour": ["armour", "max_armour", Color(1.0, 0.65, 0.2)],
	"Flesh": ["hp", "max_hp", Color(0.3, 1.0, 0.4)],
}
const TALL := 130.0
# The width of everything but the list of what it can do, and what that list needs for two columns.
const BASE := 488.0
const TWO_COLUMNS := 460.0

# Takes the pictures.
var portraits: Portraits

# What the card says now, to rebuild it only when that changes.
var _showing := []


func _ready() -> void:
	theme = Rig.theme()
	add_theme_constant_override("separation", 10)
	hide()


# `whose` is who it belongs to, such as "Enemy". The list goes in what is left of `wide` after
# the rest, if anything. `naming` is "" or "can", for a pencil by the name, or "now", for a box to
# type it in. Hides the card if there is no unit.
func show_unit(u: Unit, whose: String, wide: float, naming := "") -> void:
	visible = u != null
	if u == null:
		_showing = []
		return
	var f := u.fighter
	var now := [f.index, f.type_id, f.display_name, f.side, whose, u.shown.duplicate(), f.max_shield, f.max_armour, f.max_hp, f.attack, f.shot_power, f.shot_range,
			f.accuracy, f.evasion, f.move_total(), f.used, f.bristling, f.gear.duplicate(), f.stunned, f.armed, wide, f.slowed, f.blinded, f.rest,
			f.extra, f.watching, f.elusive, f.scared, f.marked, f.plates, f.perks, f.charging, naming]
	if now == _showing:
		return
	_showing = now
	for child in get_children():
		remove_child(child)
		child.queue_free()
	custom_minimum_size = Vector2(wide, TALL)
	size = custom_minimum_size
	Rig.screen(self, portraits.dino_texture({"id": f.type_id, "gear": f.gear, "look": f.look}), TALL).custom_minimum_size.x = 92
	_add_health(u, whose, naming)
	var chips := GridContainer.new()
	chips.columns = 2
	chips.size_flags_vertical = SIZE_SHRINK_CENTER
	add_child(chips)
	_add_attack(chips, "Melee", f, false, not "unarmed" in f.tags)
	_add_attack(chips, "Ranged, %d hexes" % f.shot_range if f.shot_range > 0 else "Ranged", f, true, f.shot_range > 0)
	Rig.chip(chips, "Evasion", "%d%%" % f.evasion, 92.0)
	Rig.chip(chips, "Move", "%d" % f.move_total() if f.used == 0 else "%d of %d" % [maxi(f.move_total() + f.extra - f.used, 0), f.move_total() + f.extra], 92.0)
	tooltip_text = ""
	if wide > BASE:
		_add_list(f, wide - BASE)
	else:
		tooltip_text = "\n".join((_abilities(f) + _fittings(f)).map(func(note: Array) -> String: return "%s: %s" % [note[0], note[1]]))


# Its damage and how often it hits.
func _add_attack(chips: Container, title: String, f: Fighter, ranged: bool, has: bool) -> void:
	Rig.chip(chips, title, "%d at %d%%" % [roundi(f.damage(ranged)), f.aim(ranged)] if has else "None", 92.0)


func _add_health(u: Unit, whose: String, naming: String) -> void:
	var f := u.fighter
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 176
	column.size_flags_vertical = SIZE_SHRINK_CENTER
	column.add_theme_constant_override("separation", 0)
	add_child(column)
	if naming == "now":
		var box := NameEdit.make(column, f.display_name)
		box.closed.connect(func(kept: bool) -> void: named.emit(box.text if kept else f.display_name))
	else:
		var top := HBoxContainer.new()
		column.add_child(top)
		var title := Rig.heading(top, f.display_name, 24)
		title.size_flags_horizontal = SIZE_EXPAND_FILL
		title.clip_text = true
		title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		if naming == "can":
			NameEdit.pencil(top, func() -> void: rename_asked.emit())
	var kind: String = Catalog.get_type(f.type_id)["name"]
	var about := Rig.label(column, whose if f.display_name == kind else "%s, %s" % [kind, whose], 13, Unit.side_color(f.side).lightened(0.35))
	about.clip_text = true
	about.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	for layer in LAYERS:
		var full: float = f.get(LAYERS[layer][1])
		if full <= 0.0:
			continue
		var amount: float = u.shown[LAYERS[layer][0]]
		var line := HBoxContainer.new()
		column.add_child(line)
		Rig.label(line, layer, 13).custom_minimum_size.x = 48
		Rig.gauge(line, amount / full, LAYERS[layer][2], 40.0)
		Rig.heading(line, "%d / %d" % [ceili(amount), ceili(full)], 16).custom_minimum_size.x = 58


# Everything it can do and carries. It scrolls if there is a lot.
func _add_list(f: Fighter, wide: float) -> void:
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.custom_minimum_size = Vector2(wide, TALL)
	# The wheel would zoom the map once the list gets to its end.
	scroll.mouse_force_pass_scroll_events = false
	add_child(scroll)
	var columns := HBoxContainer.new()
	columns.size_flags_horizontal = SIZE_EXPAND_FILL
	columns.add_theme_constant_override("separation", 16)
	scroll.add_child(columns)
	var lists: Array[VBoxContainer] = []
	for i in 2 if wide >= TWO_COLUMNS else 1:
		var list := VBoxContainer.new()
		list.size_flags_horizontal = SIZE_EXPAND_FILL
		list.add_theme_constant_override("separation", 2)
		columns.add_child(list)
		lists.append(list)
	for note in _states(f) + _abilities(f):
		_add_entry(lists[0], note)
	for note in _fittings(f):
		_add_entry(lists[-1], note)


# Something about it, as [name, what it does, color], on as few lines as it takes.
func _add_entry(list: Container, note: Array) -> void:
	var entry := RichTextLabel.new()
	entry.fit_content = true
	entry.scroll_active = false
	entry.mouse_filter = MOUSE_FILTER_IGNORE
	entry.add_theme_constant_override("line_separation", -4)
	entry.push_font(Rig.head(), 15)
	entry.push_color(note[2])
	entry.add_text(note[0])
	entry.pop()
	entry.pop()
	if note[1] != "":
		entry.push_font_size(12)
		entry.add_text("  " + note[1])
		entry.pop()
	list.add_child(entry)


# What is helping or hurting it now.
func _states(f: Fighter) -> Array:
	var out := []
	for state: Array in [
		[f.stunned, "Stunned", "Misses its next go.", Color("ffe633")],
		[f.scared, "Frightened", "%d%% less likely to hit until its next go ends." % Tech.NUMBERS["apex"], Rig.RED],
		[f.blinded > 0, "Blinded", "%d%% less likely to hit until its next go ends." % f.blinded, Rig.RED],
		[f.slowed, "Slowed", "Moves %d less until its next go ends." % Ability.SLOW, Rig.RED],
		[f.marked, "Marked", "The next melee attack on it is %d%% more accurate." % Tech.NUMBERS["marked"], Rig.RED],
		[f.bristling, "Bristling", "Harder to hit and hurt in melee until it next acts.", Rig.CYAN],
		[f.watching, "On overwatch", "Shoots at the next enemy to move in range.", Rig.CYAN],
		[f.elusive, "Got clear", "%d%% harder to hit until it next acts." % Tech.NUMBERS["elusive"], Rig.CYAN],
		[f.plates, "Plates ready", "The next hit does half damage.", Rig.CYAN],
	]:
		if state[0]:
			out.append(state.slice(1))
	return out


func _abilities(f: Fighter) -> Array:
	var out := []
	if Ability.TYPES.has(f.type_id):
		var spent := "" if f.rest == 0 else " (ready next turn)" if f.rest == 1 else " (ready in %d turns)" % f.rest
		if "charge" in f.tags and not f.charging:
			spent = " (used)"
		out.append([Ability.TYPES[f.type_id]["name"] + spent, Ability.info(f.type_id, f.gear.has("implant")), Rig.GOLD])
		for extra: Array in Ability.extras(f.type_id):
			out.append([extra[0], extra[1], Rig.GOLD])
	if Catalog.class_line(f.type_id) != "":
		var line := Catalog.class_line(f.type_id).split(": ", true, 1)
		out.append([line[0], ("%s. %s" % [line[1][0].to_upper() + line[1].substr(1), Catalog.matchup_how(f.type_id)]).strip_edges(), Rig.GOLD])
	if "unarmed" in f.tags:
		out.append(["Unarmed", "It can't attack.", Rig.GOLD])
	return out


# Its attachments and the army's upgrades.
func _fittings(f: Fighter) -> Array:
	var out := []
	for item: String in f.gear:
		var text := ""
		if Gear.is_weapon(item):
			text = "Best against %s." % ("everything" if Gear.ITEMS[item]["good_vs"] == "all" else Gear.ITEMS[item]["good_vs"])
			if f.splash > 0.0:
				text += " Half damage to enemies beside the target."
		elif item == "bomb":
			text = "Used." if not f.armed else Gear.bomb_info(f.gear[item], f.tags) + "."
		elif item == "implant":
			text = Ability.gain(f.type_id)
		else:
			text = "+%d %s." % [roundi(Gear.bonus(f.gear, item)), item]
		out.append([Gear.title(item, f.gear[item], f.type_id), text, Rig.CYAN])
	for id: String in f.perks:
		out.append([Tech.TYPES[id]["name"], Tech.TYPES[id]["info"], Rig.CYAN])
	return out
