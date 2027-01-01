class_name CampaignScreen
extends ColorRect
# Everything between battles: the title, choosing a world and a starter army, the world map,
# ranches, tech shops and results. Covers the board while open. Pages are rebuilt from the
# Campaign after every change, so they can't drift from it.
#
# In co-op the run is a copy of the host's. Choices are sent to the host with `told`, and
# the page changes when the host answers through show_shared.

signal fight_requested(run: Campaign)
signal online_requested
# Open the cards about each dino.
signal help_requested
signal told(message: Dictionary)
# Give up a co-op game.
signal left

const EDGE := 20.0
# Where the strip of dinos along the bottom starts.
const FOOTER := 602.0
# Where the star dino of a page stands. If Portraits puts its top above STAR_HIGHEST it would run off
# the page, so it is shrunk to bring that down to STAR_TOP. Heads can reach 50 above where it says.
const STAR_FEET := 620.0
const STAR_HIGHEST := 20.0
const STAR_TOP := 70.0

var run: Campaign
# Whether the title is showing.
var at_title := false

var portraits := Portraits.new()
# Shows the story over this screen; see Story.
var story := StoryScreen.new()

var _map := WorldMap.new()
var _map_page := Control.new()
var _hint := Label.new()
var _view_button: Button
var _map_top: HBoxContainer
var _map_army := HBoxContainer.new()
# Everything but the map.
var _page := Control.new()
# The dino being fitted out at a tech shop.
var _picked := 0
# The world to start a run in.
var _world := ""

var _coop := false
var _me := 0
var _names := []
# What each player has picked, as in CoopGame.
var _picks := []
var _ready_to_go := []
# What came of the last co-op fight, until this player has read it.
var _result := {}
# Something has been sent to the host and not answered yet.
var _asked := false
var _notice := Label.new()
# A dino of this player's being named, as {index, text}, or empty. The page can be rebuilt meanwhile,
# when a co-op partner does something.
var _naming := {}
# Shows the page's dinos again, for a new name.
var _redraw := Callable()
# A boss has fallen, so the next map is of a new continent.
var _arriving := false
# How the run ended has been told.
var _end_told := false


func _ready() -> void:
	color = Rig.DARK
	theme = Rig.theme()
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(portraits)
	for page in [_map_page, _page]:
		page.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		page.mouse_filter = MOUSE_FILTER_IGNORE
		add_child(page)

	_map.position = Vector2(0, 76)
	_map.size = Vector2(1280, FOOTER - 76)
	_map_page.add_child(_map)
	_map_top = Rig.header(_map_page)
	Rig.band(_map_page, Rect2(0, FOOTER, 1280, 720 - FOOTER), true)
	_map_army.position = Vector2(EDGE, FOOTER + 11)
	_map_page.add_child(_map_army)
	_hint.position = Vector2(EDGE, 90)
	_hint.add_theme_stylebox_override("normal", Rig.plate_style(Vector2(16, 10)))
	_hint.add_theme_constant_override("line_spacing", -4)
	_hint.mouse_filter = MOUSE_FILTER_IGNORE
	# Its height is only known once it has wrapped.
	_hint.minimum_size_changed.connect(_hint.reset_size)
	_map_page.add_child(_hint)
	_view_button = Rig.button(_map_page, "", func() -> void:
		_map.look_at_continent(-1 if _map.focus != -1 else run.continent))
	_view_button.position = Vector2(1090, 90)
	_view_button.custom_minimum_size.x = 170
	_notice.add_theme_color_override("font_color", Rig.GOLD)
	_notice.add_theme_color_override("font_outline_color", Rig.INK)
	_notice.add_theme_constant_override("outline_size", 5)
	_notice.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_notice)
	_map.hovered.connect(_set_hint)
	_map.chosen.connect(_on_chosen)
	hide()


func _process(_delta: float) -> void:
	if _map_page.visible:
		_view_button.text = "World view" if _map.focus != -1 else "Back to continent"


func _open(page: Control) -> void:
	show()
	_redraw = Callable()
	at_title = false
	_place_notice(Vector2(EDGE, 686), HORIZONTAL_ALIGNMENT_LEFT)
	_map_page.visible = page == _map_page
	_page.visible = page == _page
	for child in _page.get_children():
		_page.remove_child(child)
		child.queue_free()


# Put news where this page has room for it. `at` is its left or right end.
func _place_notice(at: Vector2, side: HorizontalAlignment) -> void:
	_notice.horizontal_alignment = side
	_notice.position = at if side == HORIZONTAL_ALIGNMENT_LEFT else at - Vector2(440, 0)
	_notice.custom_minimum_size.x = 440


# --- Pages

func show_title(message := "") -> void:
	Sound.music("title")
	_coop = false
	_result = {}
	_arriving = false
	story.dismiss()
	set_notice("")
	_open(_page)
	at_title = true
	run = null
	_show_country(Biome.TYPES.keys().pick_random(), true)
	_show_star("trex", {"rockets": 3, "armour": 2, "shield": 2})

	var column := Rig.fitted_plate(_page, Vector2(44, 44), 400, 26.0)
	column.add_theme_constant_override("separation", 11)
	var title := Rig.heading(column, "Dino-\nStrike", 112)
	title.add_theme_constant_override("line_spacing", -42)
	Rig.stripes(column, Rect2(0, 0, 0, 14))
	Rig.wrapped(column, message if message != "" else "Fight across seven continents.", 17)
	var saved := Campaign.load_save()
	if saved != null:
		var go_on := _title_button(column, "Continue", _resume.bind(saved), true)
		go_on.custom_minimum_size.y = 76
		var about := Rig.heading(go_on, "%s\n%d gold, %d lives" % [saved.land()["name"], saved.gold, saved.lives], 17, Color("15182a"))
		about.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		about.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		about.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		about.offset_right = -18
	_title_button(column, "New run", func() -> void:
		_world = WorldAtlas.WORLDS.keys().pick_random()
		show_starters(), saved == null)
	_title_button(column, "Play with friends", func() -> void: online_requested.emit()).tooltip_text = "Co-op campaign, or battles for 2 to 6 players"
	_title_button(column, "Help", func() -> void: help_requested.emit()).tooltip_text = "What each dino can do"


func _title_button(column: Container, text: String, action: Callable, primary := false) -> Button:
	var button := Rig.button(column, text, action, primary, false, 28 if primary else 24)
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.custom_minimum_size.y = 56
	return button


# Choose a world and an army. In co-op the host picks the world.
func show_starters() -> void:
	_open(_page)
	var top := Rig.header(_page)
	Rig.heading(top, "Choose a world and an army" if not _coop or _me == 0 else "Choose an army", 36)
	if _coop and _me != 0:
		Rig.label(top, "%s picks the world." % _names[0], 16, Rig.SOFT)
	elif not _coop and Campaign.load_save() != null:
		Rig.label(top, "This replaces the run you have saved.", 16, Rig.RED)
	Rig.space(top)
	Rig.button(top, "Leave" if _coop else "Back", _leave_run).custom_minimum_size.x = 130
	_centre_row(top)
	var x := EDGE
	for id in WorldAtlas.WORLDS:
		var world: Dictionary = WorldAtlas.WORLDS[id]
		var card := Rig.plate(_page, Rect2(x, 90, 400, 164), 13.0, id == _world)
		x += 420.0
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		row.size_flags_vertical = SIZE_EXPAND_FILL
		card.add_child(row)
		var picture := WorldMap.new()
		picture.custom_minimum_size = Vector2(200, 130)
		picture.mouse_filter = MOUSE_FILTER_IGNORE
		Rig.tray(row, 2.0).add_child(picture)
		picture.show_world(id)
		var about := VBoxContainer.new()
		about.size_flags_horizontal = SIZE_EXPAND_FILL
		about.add_theme_constant_override("separation", 2)
		row.add_child(about)
		Rig.heading(about, world["name"], 26)
		Rig.wrapped(about, world["info"], 12).add_theme_constant_override("line_spacing", -4)
		Rig.space(about)
		Rig.small_button(about, "Chosen" if id == _world else "Choose", _choose_world.bind(id), id == _world or (_coop and _me != 0))
	x = EDGE
	for id in Campaign.STARTERS:
		var starter: Dictionary = Campaign.STARTERS[id]
		var index := Campaign.STARTERS.keys().find(id)
		var mine: bool = _coop and _picks[_me] == index
		var card := Rig.plate(_page, Rect2(x, 266, 400, 412), 16.0, mine)
		x += 420.0
		Rig.heading(card, starter["name"], 32)
		Rig.wrapped(card, starter["info"], 14).custom_minimum_size.y = 42
		var grid := GridContainer.new()
		grid.columns = 3
		grid.add_theme_constant_override("h_separation", 6)
		grid.add_theme_constant_override("v_separation", 6)
		card.add_child(grid)
		for dino in starter["dinos"]:
			var box := VBoxContainer.new()
			box.add_theme_constant_override("separation", 0)
			Rig.tray(grid, 4.0).add_child(box)
			Rig.picture(box, portraits.texture(dino), Vector2(108, 74))
			Rig.heading(box, Catalog.get_type(dino)["name"], 17).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		Rig.space(card)
		if _coop and _picks[1 - _me] == index:
			Rig.label(card, "%s picked this" % _names[1 - _me], 14, Unit.PARTNER_COLOR)
		Rig.button(card, "Yours. Waiting for %s" % _names[1 - _me] if mine else "Take %s" % starter["name"], _start.bind(id), true, mine, 22)


func _choose_world(id: String) -> void:
	if _coop:
		told.emit({"type": "choose", "starter": "", "world": id})
	else:
		_world = id
		show_starters()


func _start(starter: String) -> void:
	if _coop:
		told.emit({"type": "choose", "starter": starter, "world": _world})
		return
	run = Campaign.begin([starter], randi(), _world)
	run.save()
	show_map()
	story.tell([Story.opening(_world, starter, Story.record()), Story.arrival(run)])


# Carry on from wherever the save was made.
func _resume(saved: Campaign) -> void:
	run = saved
	at_title = false
	if not run.spoils.is_empty():
		_show_spoils({})
	elif _has_eggs():
		_show_eggs()
	elif run.state == Campaign.AT:
		_visit()
	else:
		show_map()


# Back to the title. A solo run is saved already, and the host saves a co-op one.
func _leave_run() -> void:
	if _coop:
		left.emit()
	else:
		show_title()


# News about the other player, along the bottom.
func set_notice(text: String) -> void:
	_notice.text = text if _coop else ""


# Show how a co-op run stands; see CoopGame._send_run. `p_run` is null while choosing armies.
func show_shared(p_run: Campaign, message: Dictionary, me: int, names: Array) -> void:
	var arrived: bool = message["stage"] in ["shop", "event"] and (run == null or run.state != Campaign.AT)
	_coop = true
	_me = me
	_names = names
	_picks = message["picks"]
	_ready_to_go = message["ready"]
	_world = message["world"]
	_asked = false
	# Both players get the same words, so nothing that only one PC remembers.
	var starting := run == null and p_run != null and p_run.continent == 0 and p_run.row == -1 and p_run.state == Campaign.WAITING
	run = p_run
	set_notice("")
	if not message["result"].is_empty():
		_result = message["result"]
	if message["stage"] == "army":
		show_starters()
	elif message["stage"] in ["shop", "event"]:
		_result = {}
		if arrived:
			_picked = 0
		_show_shop()
	elif not _result.is_empty() or not run.spoils.is_empty() or run.won or run.lost:
		show_result(_result)
	elif _has_eggs():
		_show_eggs()
	else:
		show_map()
	if starting:
		story.tell([Story.opening(run.world_id, "", {"losses": {}, "won": {}}), Story.arrival(run)])


func _vote(choice: int) -> void:
	_result = {}
	told.emit({"type": "vote", "choice": choice})


# Do something at a shop; see Campaign.act.
func _act(action: Dictionary) -> void:
	if not _coop:
		run.act(0, action)
		_show_shop()
	elif not _asked:
		_asked = true
		told.emit({"type": "act", "action": action})


func show_map() -> void:
	Sound.travel(run.continent)
	_open(_map_page)
	_place_notice(Vector2(1260, 574), HORIZONTAL_ALIGNMENT_RIGHT)
	_fill_top(_map_top, run.land()["name"], "Continent %d of %d" % [run.continent + 1, run.world.size()])
	Rig.button(_map_top, "Leave" if _coop else "Main menu", _leave_run).custom_minimum_size.x = 130
	_centre_row(_map_top)
	_redraw = _fill_map_army
	_fill_map_army()
	_map.votes.clear()
	if _coop:
		for player in 2:
			if _picks[player] != CoopGame.NOTHING:
				_map.votes.append({"lane": _picks[player], "name": "You" if player == _me else _names[player],
						"color": Color.WHITE if player == _me else Unit.PARTNER_COLOR})
	_map.open(run)
	_set_hint("")
	_end_told = false
	if _arriving:
		_arriving = false
		story.tell([Story.arrival(run)])


func _fill_map_army() -> void:
	_fill_army(_map_army, run.army() + (run.army(1 - _me) if _coop else []))


func _set_hint(text: String) -> void:
	if text != "":
		_hint.text = text
	elif not _coop:
		_hint.text = "%s: choose your next stop. Hover over a stop to see what it holds." % run.land()["name"]
	elif _picks[_me] != CoopGame.NOTHING:
		_hint.text = "Waiting for %s to choose the same stop. You can change your mind." % _names[1 - _me]
	elif not run.eggs.is_empty() and not run.eggs[1 - _me].is_empty():
		_hint.text = "Waiting for %s to choose a dino from the eggs." % _names[1 - _me]
	else:
		_hint.text = "%s: agree on your next stop with %s. You go when you both choose the same one." % [run.land()["name"], _names[1 - _me]]
	# Shrink to fit the text, wrapping what would run under the button beside it.
	_hint.autowrap_mode = TextServer.AUTOWRAP_OFF
	_hint.custom_minimum_size.x = 0.0
	var room := _view_button.position.x - 12.0 - EDGE
	if _hint.get_minimum_size().x > room:
		_hint.custom_minimum_size.x = room
		_hint.size.x = room
		_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hint.reset_size()


func _on_chosen(lane: int) -> void:
	if _coop:
		_vote(lane)
	elif run.travel(lane):
		_visit()


func _visit() -> void:
	_picked = 0
	_naming = {}
	if run.stop()["kind"] in Campaign.VISITS:
		_show_shop()
	else:
		hide()
		fight_requested.emit(run)


func _show_shop() -> void:
	Sound.music("shop")
	if run.stop()["kind"] == "ranch":
		_show_ranch()
	elif run.stop()["kind"] == "event":
		_show_event()
	else:
		_show_tech()


func _show_ranch() -> void:
	_shop_page("Ranch", "A dino that falls in battle comes back wounded, with half its flesh, and is lost if it falls again.")
	_redraw = _show_ranch
	var x := EDGE
	for slot in run.shop()["stock"].size():
		var id: String = run.shop()["stock"][slot]
		var card := Rig.plate(_page, Rect2(x, 110, 301, 312), 14.0)
		x += 313.0
		if id == "":
			Rig.space(card)
			Rig.heading(card, "Sold", 34, Color(Rig.SOFT, 0.5)).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			Rig.space(card)
			continue
		var type := Catalog.get_type(id)
		var top := HBoxContainer.new()
		card.add_child(top)
		Rig.heading(top, type["name"], 30)
		Rig.space(top)
		if Catalog.group(id) != "":
			var group: Dictionary = Catalog.GROUPS[Catalog.group(id)]
			var edge := Rig.label(top, "Beats %s\nWeak to %s" % [group["strong"], group["weak"]], 13, Rig.CYAN)
			edge.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			edge.add_theme_constant_override("line_spacing", -4)
		Rig.screen(card, portraits.dino_texture({"id": id, "gear": {}}, Vector2i(640, 340)), 70).size_flags_vertical = SIZE_EXPAND_FILL
		Rig.wrapped(card, type["info"], 14)
		var chips := HBoxContainer.new()
		card.add_child(chips)
		var shot: Dictionary = type.get("shot", {})
		for stat in [["Flesh", "%d" % type["hp"]], ["Melee", "%d" % roundi(type["attack"])], ["Ranged", "%d" % shot["attack"] if not shot.is_empty() else "-"], ["Move", "%d" % type["move"]]]:
			Rig.chip(chips, stat[0], stat[1], 64.0)
		Rig.button(card, "Buy %dg" % type["cost"], _act.bind({"type": "buy", "index": slot}), true, not run.can_buy_dino(slot))
	var fresh := Rig.button(_page, "New herd %dg" % Campaign.REROLL_COST, _act.bind({"type": "reroll"}), false, run.gold < Campaign.REROLL_COST)
	fresh.position = Vector2(EDGE, 430)
	fresh.custom_minimum_size.x = 160
	Rig.heading(_page, "Your army: %d of %d dinos" % [run.army().size(), Campaign.ARMY_LIMIT[run.players]], 22).position = Vector2(200, 440)
	Rig.band(_page, Rect2(0, 486, 1280, 234), true)
	var row := HBoxContainer.new()
	row.position = Vector2(EDGE, 499)
	_page.add_child(row)
	# `k` counts the player's own dinos and `i` is the place in the roster.
	_fill_army(row, run.army(), 206.0, func(box: Container, k: int, i: int) -> void:
		if run.roster[i]["wounded"]:
			Rig.small_button(box, "Heal %dg" % Campaign.HEAL_COST, _act.bind({"type": "heal", "index": k}), not run.can_heal(i))
		Rig.small_button(box, "Sell %dg" % run.sale_price(run.roster[i]), _act.bind({"type": "sell", "index": k}), not run.can_sell()))


func _show_tech() -> void:
	_shop_page("Tech shop", "A dino carries one weapon and any defences. A new weapon trades in the old one.")
	_redraw = _show_tech
	var army := run.army()
	_picked = clampi(_picked, 0, maxi(army.size() - 1, 0))
	var left := Rig.plate(_page, Rect2(EDGE, 110, 340, 480))
	var middle := Rig.plate(_page, Rect2(372, 110, 542, 480))
	middle.add_theme_constant_override("separation", 4)
	if army.is_empty():
		Rig.wrapped(left, "You have no dinos to fit out.", 17)
	else:
		_show_picked(left, run.roster[army[_picked]], _picked)
		_list_items(middle, army[_picked])

	var right := Rig.plate(_page, Rect2(926, 110, 334, 480))
	right.add_theme_constant_override("separation", 7)
	Rig.heading(right, "Whole army" if not _coop else "Both armies", 27)
	for id in run.shop()["tech"]:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var tray := Rig.tray(right)
		tray.custom_minimum_size.y = 122
		tray.add_child(row)
		# The button goes under the picture, to leave room for a long text.
		var left_side := VBoxContainer.new()
		left_side.add_theme_constant_override("separation", 2)
		row.add_child(left_side)
		Rig.picture(left_side, portraits.item_texture(id), Vector2(96, 70)).size_flags_vertical = SIZE_EXPAND_FILL
		var about := VBoxContainer.new()
		about.size_flags_horizontal = SIZE_EXPAND_FILL
		about.add_theme_constant_override("separation", 2)
		row.add_child(about)
		Rig.heading(about, Tech.TYPES[id]["name"], 21)
		Rig.wrapped(about, Tech.TYPES[id]["info"], 14)
		Rig.button(left_side, "Owned" if id in run.tech else "Buy %dg" % Tech.TYPES[id]["cost"], _act.bind({"type": "tech", "id": id}), true, not run.can_buy_tech(id))
	if run.shop()["tech"].is_empty():
		Rig.wrapped(right, "You own every upgrade.", 16)
	Rig.band(_page, Rect2(0, FOOTER, 1280, 720 - FOOTER), true)
	var strip := HBoxContainer.new()
	strip.position = Vector2(EDGE, FOOTER + 11)
	_page.add_child(strip)
	_fill_army(strip, army, 98.0, Callable(), func(k: int) -> void:
		_picked = k
		_naming = {}
		_show_tech())


# A scene at a mystery stop: what it is, then the choices or what came of one.
func _show_event() -> void:
	_open(_page)
	var scene := run.scene()
	var picture := TextureRect.new()
	picture.texture = load("res://assets/story/mystery_%s.webp" % run.stop()["event"])
	Rig.fill_picture(_page, picture)
	var top := Rig.header(_page)
	_fill_top(top, "Mystery", "%s, continent %d of %d" % [run.land()["name"], run.continent + 1, run.world.size()])
	_centre_row(top)
	var column := Rig.plate(_page, Rect2(EDGE, 96, 560, 604), 24.0)
	column.add_theme_constant_override("separation", 10)
	Rig.heading(column, scene["name"], 46)
	Rig.stripes(column, Rect2(0, 0, 0, 12))
	Rig.wrapped(column, scene["text"], 17, Rig.TEXT)
	Rig.wrapped(column, Mystery.WORLD_LINES[run.stop()["event"]][run.world_id], 17, Rig.GOLD)
	Rig.space(column)
	var chosen: int = run.shop()["chosen"]
	if chosen == -1:
		for i in scene["options"].size():
			_add_option(column, i, scene["options"][i])
	else:
		Rig.heading(column, scene["options"][chosen]["text"], 28, Rig.GOLD)
		var lines: Array = run.shop()["lines"]
		for k in lines.size():
			Rig.wrapped(column, lines[k], 17, Rig.SOFT if k == 0 else Rig.TEXT)
		Rig.space(column)
		if not _coop:
			_result_button(column, "Back to the map", func() -> void:
				run.leave()
				show_map(), true)
		else:
			var waiting: bool = _ready_to_go[_me]
			Rig.button(column, "Waiting for %s" % _names[1 - _me] if waiting else "Back to the map",
					func() -> void: told.emit({"type": "done"}), true, waiting, 26).custom_minimum_size.y = 58
	if _coop:
		_place_notice(Vector2(1184, 684), HORIZONTAL_ALIGNMENT_RIGHT)
		var theirs: int = run.stop()["shops"][1 - _me]["chosen"]
		set_notice("%s is still deciding." % _names[1 - _me] if theirs == -1 else "%s chose: %s." % [_names[1 - _me], scene["options"][theirs]["text"]])


func _add_option(column: Container, i: int, option: Dictionary) -> void:
	var tray := Rig.tray(column, 10.0)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	tray.add_child(row)
	var about := VBoxContainer.new()
	about.size_flags_horizontal = SIZE_EXPAND_FILL
	about.add_theme_constant_override("separation", 0)
	row.add_child(about)
	Rig.heading(about, option["text"], 22)
	Rig.wrapped(about, Mystery.describe(option), 14)
	var cost: int = option.get("cost", 0)
	var button := Rig.button(row, "Choose" if cost == 0 else "Pay %dg" % cost, _act.bind({"type": "choose", "option": i}), true, not run.can_choose(i))
	button.custom_minimum_size.x = 116
	button.size_flags_vertical = SIZE_SHRINK_CENTER


# The dino being fitted out: its picture and its stats with everything on, army upgrades included.
func _show_picked(card: Container, dino: Dictionary, k: int) -> void:
	if _naming.get("index", -1) == k:
		_add_name_box(card)
	else:
		var top := HBoxContainer.new()
		card.add_child(top)
		_cut_short(Rig.heading(top, Fighter.name_of(dino), 38)).size_flags_horizontal = SIZE_EXPAND_FILL
		NameEdit.pencil(top, _start_naming.bind(k))
	if dino.has("name"):
		Rig.label(card, Catalog.get_type(dino["id"])["name"], 15, Rig.SOFT)
	var gear := ", ".join(dino["gear"].keys().map(func(item: String) -> String: return Gear.title(item, dino["gear"][item], dino["id"])))
	Rig.wrapped(card, gear if gear != "" else "Nothing fitted", 14, Rig.CYAN)
	Rig.screen(card, portraits.dino_texture(dino, Vector2i(640, 340)), 150).size_flags_vertical = SIZE_EXPAND_FILL
	var stats := Fighter.new(dino, 0)
	Tech.apply(run.tech, stats)
	var grid := GridContainer.new()
	grid.columns = 2
	card.add_child(grid)
	for stat in [["Shield", "%d" % roundi(stats.max_shield)], ["Melee", "%d at %d%%" % [roundi(stats.damage(false)), stats.aim(false)]],
			["Armour", "%d" % roundi(stats.max_armour)], ["Ranged", "%d at %d%%" % [roundi(stats.damage(true)), stats.aim(true)] if stats.shot_range > 0 else "None"],
			["Flesh", "%d" % roundi(stats.max_hp) if not dino["wounded"] else "%d of %d" % [roundi(stats.hp), roundi(stats.max_hp)]], ["Range", "%d" % stats.shot_range if stats.shot_range > 0 else "-"],
			["Move", "%d" % stats.move], ["Evasion", "%d%%" % stats.evasion]]:
		var tray := Rig.tray(grid, 5.0)
		tray.size_flags_horizontal = SIZE_EXPAND_FILL
		var row := HBoxContainer.new()
		tray.add_child(row)
		Rig.label(row, stat[0], 14)
		Rig.space(row)
		Rig.heading(row, stat[1], 20, Rig.RED if stat[0] == "Flesh" and dino["wounded"] else Rig.GOLD)


# What the black market has, priced the same way. There is only one of it.
func _list_special(card: Container, i: int) -> void:
	var item: String = run.shop()["special"]
	var dino := run.roster[i]
	var row := _item_row(card, item, Campaign.SPECIAL_TIER, dino["id"])
	var about: Container = row.get_child(1)
	var price := run.special_price(i)
	Rig.wrapped(about, "Black market, one only: straight to tier II" + _swap_text(dino, item), 13, Rig.GOLD)
	var has: bool = dino["gear"].get(item, 0) >= Campaign.SPECIAL_TIER
	_fit_button(row, "Has it" if has else "Fit %dg" % price if price >= 0 else "Fit, get %dg" % -price, {"type": "special", "index": _picked}, run.can_fit_special(i))


# A picture of an attachment and its name, with room for more beside and below.
func _item_row(card: Container, item: String, tier: int, id: String) -> HBoxContainer:
	var tray := Rig.tray(card, 3.0)
	tray.size_flags_vertical = SIZE_EXPAND_FILL if card.get_parent() is ScrollContainer else SIZE_FILL
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	tray.add_child(row)
	Rig.picture(row, portraits.item_texture(item, tier), Vector2(92, 46))
	var about := VBoxContainer.new()
	about.size_flags_horizontal = SIZE_EXPAND_FILL
	about.alignment = BoxContainer.ALIGNMENT_CENTER
	about.add_theme_constant_override("separation", 0)
	row.add_child(about)
	Rig.heading(about, Gear.title(item, tier, id), 21)
	return row


# Which weapon an attachment would replace, if any.
func _swap_text(dino: Dictionary, item: String) -> String:
	var old := Gear.weapon(dino["gear"])
	return ". Replaces %s %s" % [Gear.ITEMS[old]["name"], Gear.NUMERALS[dino["gear"][old]]] if Gear.is_weapon(item) and old not in ["", item] else ""


func _fit_button(row: Container, text: String, action: Dictionary, can: bool) -> void:
	var fit := Rig.button(row, text, _act.bind(action), true, not can)
	fit.custom_minimum_size.x = 116
	fit.size_flags_vertical = SIZE_SHRINK_CENTER


# The attachments on sale, priced for the dino at place `i` in the roster.
func _list_items(card: Container, i: int) -> void:
	var dino := run.roster[i]
	_cut_short(Rig.heading(card, "Attachments for %s" % Fighter.name_of(dino), 27))
	if run.shop()["special"] != "":
		_list_special(card, i)
	# The black market's row can leave too little room for the rest.
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	card.add_child(scroll)
	card = VBoxContainer.new()
	card.size_flags_horizontal = SIZE_EXPAND_FILL
	card.size_flags_vertical = SIZE_EXPAND_FILL
	card.add_theme_constant_override("separation", 4)
	scroll.add_child(card)
	for item in run.shop()["stock"]:
		var info: Dictionary = Gear.ITEMS[item]
		var tier: int = dino["gear"].get(item, 0)
		var row := _item_row(card, item, mini(tier + 1, Gear.max_tier(item)), dino["id"])
		var detail := Ability.gain(dino["id"]) if item == "implant" else "Ranged attack: %d damage, best vs %s, range\u00a0%d" % [roundi(Gear.shot_damage(item, mini(tier + 1, Gear.MAX_TIER), dino["id"], Catalog.get_type(dino["id"])["attack"])), info["good_vs"], info["range"]] if Gear.is_weapon(item) \
				else Gear.bomb_info(mini(tier + 1, Gear.MAX_TIER), Catalog.tags(dino["id"])) if item == "bomb" else "+%d %s" % [info["amount"][mini(tier, 2)], item]
		if info.has("splash"):
			detail += ". Half damage to enemies beside the target"
		Rig.wrapped(row.get_child(1), detail + _swap_text(dino, item), 13)
		var price := run.fit_price(i, item)
		_fit_button(row, "Maxed" if run.is_maxed(i, item) else "Fit %dg" % price if price >= 0 else "Fit, get %dg" % -price,
				{"type": "fit", "index": _picked, "item": item}, run.can_fit(i, item))


# After a fight.
func show_result(result: Dictionary) -> void:
	Sound.travel(run.continent)
	if run.won or run.lost:
		_show_end()
		if not _end_told:
			_end_told = true
			story.tell([Story.ending(run)])
			if run.saves and not _coop:
				Story.note_end(run)
	elif not run.spoils.is_empty():
		_show_spoils(result)
	else:
		_open(_page)
		# Show off a dino that has just joined.
		var joined: Array = result["hatched"].filter(func(one: Array) -> bool: return one[1] == run.me and one[2] == 0)
		var column := _result_plate(result["victory"], "" if joined.is_empty() else joined[0][0])
		_describe_result(column, result)
		Rig.space(column)
		_result_button(column, "Back to the map" if not _has_eggs() else "See the eggs", func() -> void:
			_result = {}
			if _has_eggs():
				_show_eggs()
			else:
				show_map(), true)


# Whether this player still has to choose what hatches.
func _has_eggs() -> bool:
	return not run.eggs.is_empty() and not run.eggs[run.me].is_empty()


# The Hatchery's choice of dinos from a rescued clutch.
func _show_eggs() -> void:
	_open(_page)
	_backdrop(true, run.continent)
	var full: bool = run.army().size() >= Campaign.ARMY_LIMIT[run.players]
	var top := Rig.plate(_page, Rect2(44, 24, 587, 136), 18.0)
	top.add_theme_constant_override("separation", 0)
	Rig.heading(top, "The eggs hatch", 58)
	Rig.label(top, "Your army is full, so you get gold for the one you choose." if full else "Choose the one that joins you.", 18, Rig.SOFT)
	for i in run.eggs[run.me].size():
		var id: String = run.eggs[run.me][i]
		var card := Rig.plate(_page, Rect2(44.0 + 605.0 * i, 176, 587, 500), 22.0)
		Rig.screen(card, portraits.dino_texture({"id": id, "gear": {}}, Vector2i(960, 520)), 200).size_flags_vertical = SIZE_EXPAND_FILL
		Rig.heading(card, Catalog.get_type(id)["name"], 40)
		if Catalog.class_line(id) != "":
			Rig.wrapped(card, Catalog.class_line(id), 15, Rig.CYAN)
		Rig.wrapped(card, Catalog.get_type(id)["info"], 16, Rig.TEXT)
		_result_button(card, "Take %d gold" % Catalog.cost(id) if full else "Take %s" % Catalog.get_type(id)["name"], func() -> void:
			if not _coop:
				run.hatch(0, i)
				show_map()
			elif not _asked:
				_asked = true
				told.emit({"type": "act", "action": {"type": "hatch", "index": i}}), true)


# The plate for how things went. A dino of the winning side stands beside it, or the one given.
func _result_plate(victory: bool, newcomer := "") -> VBoxContainer:
	_backdrop(victory, run.continent)
	var own := run.army()
	if not victory:
		_show_star(run.land()["boss"][0], WorldAtlas.BOSS_GEAR[run.continent], run.land()["boss"][1])
	elif newcomer != "":
		_show_star(newcomer, {})
	elif not own.is_empty():
		var star := run.roster[own[0]]
		for i in own:
			if not run.roster[i]["wounded"] and Catalog.cost(run.roster[i]["id"]) > Catalog.cost(star["id"]):
				star = run.roster[i]
		_show_star(star["id"], star["gear"])
	var column := Rig.fitted_plate(_page, Vector2(44, 44), 420, 26.0)
	column.add_theme_constant_override("separation", 12)
	return column


# The country of a continent, after a battle there.
func _backdrop(won: bool, continent: int) -> TextureRect:
	return _show_country(run.land(continent).get("biome", Biome.DEFAULT), won)


func _show_country(biome: String, won: bool) -> TextureRect:
	var picture := TextureRect.new()
	picture.texture = load("res://assets/story/back_%s_%s.webp" % [biome, "won" if won else "lost"])
	Rig.fill_picture(_page, picture)
	return picture


# A live dino standing on the floor of the backdrop, with its whole head on the page. `look` is the
# name of a boss, for those with parts of their own.
func _show_star(id: String, gear: Dictionary, look := "") -> void:
	var stage := Portraits.live(id, gear, Vector2i(1650, 1192), look)
	_page.add_child(stage)
	var feet: float = stage.get_meta("feet")
	var reach: float = 923.0 * (feet - stage.get_meta("top"))
	var scaled := 1.0
	# The Brachiosaurus is left with its head cut off by the top of the page. That is a deliberate
	# joke, which the game's owner asked to keep: don't fix it.
	if id != "brachio" and STAR_FEET - reach < STAR_HIGHEST:
		scaled = (STAR_FEET - STAR_TOP) / reach
	var tall := 923.0 * scaled
	var left := 64.0 + 850.0 * (1.0 - scaled)
	var shadow := TextureRect.new()
	shadow.texture = _shadow()
	shadow.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shadow.mouse_filter = MOUSE_FILTER_IGNORE
	shadow.size = Vector2(0.75, 0.13) * tall * stage.get_meta("long")
	shadow.position = Vector2(left + 639.0 * scaled, STAR_FEET - 14.0) - shadow.size / 2.0
	_page.add_child(shadow)
	Rig.picture(_page, stage.get_texture(), Vector2(1278.0 * scaled, tall)).position = Vector2(left, STAR_FEET - tall * feet)


# A soft dark patch.
func _shadow() -> GradientTexture2D:
	var fade := Gradient.new()
	fade.set_color(0, Color(0.05, 0.04, 0.1, 0.6))
	fade.set_color(1, Color(0.05, 0.04, 0.1, 0.0))
	fade.add_point(0.5, Color(0.05, 0.04, 0.1, 0.45))
	var out := GradientTexture2D.new()
	out.gradient = fade
	out.fill = GradientTexture2D.FILL_RADIAL
	out.fill_from = Vector2(0.5, 0.5)
	out.fill_to = Vector2(1.0, 0.5)
	return out


func _result_button(column: Container, text: String, action: Callable, primary := false) -> void:
	Rig.button(column, text, action, primary, false, 26).custom_minimum_size.y = 58


func _describe_result(column: Container, result: Dictionary) -> void:
	Rig.heading(column, "Victory!" if result["victory"] else "Defeat", 88)
	Rig.stripes(column, Rect2(0, 0, 0, 14))
	_describe_losses(column, result)


func _describe_losses(column: Container, result: Dictionary) -> void:
	Rig.heading(column, "+%d gold" % result["gold"], 34, Rig.GOLD)
	if result["salvage"] > 0:
		Rig.wrapped(column, "%d of it from salvaged attachments." % result["salvage"], 17)
	if _has_eggs():
		Rig.heading(column, "The eggs are hatching!", 28, Rig.CYAN)
	for one: Array in result["hatched"]:
		var dino_name: String = Catalog.get_type(one[0])["name"]
		if one[1] != run.me:
			Rig.wrapped(column, "%s's egg: %s." % [_names[one[1]], dino_name], 17)
		elif one[2] == 0:
			Rig.heading(column, "The egg hatches: %s joins you!" % dino_name, 28, Rig.CYAN)
		else:
			Rig.wrapped(column, "The egg hatches: %s. Your army is full, so you get %d gold for it." % [dino_name, one[2]], 17, Rig.CYAN)
	if not result["victory"]:
		Rig.wrapped(column, "Lives left: %d.%s" % [run.lives, " The boss still has to be beaten to go on." if result["boss"] and not run.lost else ""], 17)
	if not result["wounded"].is_empty():
		Rig.wrapped(column, "Wounded: %s.%s" % [_list_fallen(result["wounded"]), " Heal them at a ranch." if run.roster.any(func(dino: Dictionary) -> bool: return dino["wounded"]) else ""], 17, Color(1.0, 0.75, 0.4))
	if not result["dead"].is_empty():
		Rig.wrapped(column, "Lost for good: %s." % _list_fallen(result["dead"]), 17, Rig.RED)


# In co-op, says whose each one was.
func _list_fallen(fallen: Array) -> String:
	return ", ".join(fallen.map(func(one: Array) -> String:
		return one[0] if not _coop or one[1] == _me else "%s (%s)" % [one[0], _names[1 - _me]]))


# A boss has fallen: what it cost, and the upgrades to pick from.
func _show_spoils(result: Dictionary) -> void:
	_arriving = true
	_open(_page)
	# Only a strip shows above the upgrades: the part with the ground.
	_backdrop(true, run.continent - 1).position.y = -330
	var boss: Array = run.land(run.continent - 1)["boss"]
	Rig.picture(_page, portraits.dino_texture({"id": boss[0], "gear": {}, "look": boss[1]}, Vector2i(960, 520)), Vector2(560, 303)).position = Vector2(700, 6)
	var column := Rig.fitted_plate(_page, Vector2(44, 18), 600, 18.0)
	column.add_theme_constant_override("separation", 4)
	var top := HBoxContainer.new()
	column.add_child(top)
	Rig.heading(top, "%s is won" % run.land(run.continent - 1)["name"], 52)
	Rig.wrapped(column, "%s has fallen. %s" % [boss[1], Story.aftermath(run, run.continent - 1)], 17, Rig.TEXT)
	Rig.wrapped(column, "Your dinos are healed. Next: %s, continent %d of %d." % [run.land()["name"], run.continent + 1, run.world.size()], 16)
	if not result.is_empty():
		Rig.space(top)
		Rig.heading(top, "+%d gold" % result["gold"], 32, Rig.GOLD)
		var fell := []
		if not result["wounded"].is_empty():
			fell.append("Fell but recovered: %s." % _list_fallen(result["wounded"]))
		if not result["dead"].is_empty():
			fell.append("Lost for good: %s." % _list_fallen(result["dead"]))
		if not fell.is_empty():
			Rig.wrapped(column, "\n".join(fell), 15)

	var floor_color := ColorRect.new()
	floor_color.color = Rig.DARK
	floor_color.position = Vector2(0, 320)
	floor_color.size = Vector2(1280, 400)
	_page.add_child(floor_color)
	Rig.stripes(_page, Rect2(0, 312, 1280, 14))
	Rig.heading(_page, "Take one upgrade from the boss's stores" if not _coop else "Agree with %s on one upgrade from the boss's stores" % _names[1 - _me], 32).position = Vector2(44, 342)
	for i in run.spoils.size():
		var id := run.spoils[i]
		var mine: bool = _coop and _picks[_me] == i
		var card := Rig.plate(_page, Rect2(44.0 + 403.0 * i, 396, 385, 280), 20.0, mine)
		var row := HBoxContainer.new()
		row.size_flags_vertical = SIZE_EXPAND_FILL
		row.add_theme_constant_override("separation", 14)
		card.add_child(row)
		Rig.screen(row, portraits.item_texture(id), 150).custom_minimum_size.x = 140
		var about := VBoxContainer.new()
		about.size_flags_horizontal = SIZE_EXPAND_FILL
		about.alignment = BoxContainer.ALIGNMENT_CENTER
		row.add_child(about)
		var title := Rig.heading(about, Tech.TYPES[id]["name"], 27)
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		Rig.wrapped(about, Tech.TYPES[id]["info"], 15)
		if _coop and _picks[1 - _me] == i:
			Rig.wrapped(about, "%s's pick" % _names[1 - _me], 15, Unit.PARTNER_COLOR)
		Rig.button(card, "Your pick" if mine else "Take it", func() -> void:
			if _coop:
				_vote(i)
			else:
				run.take_spoils(id)
				show_map(), true, false, 24).custom_minimum_size.y = 52


func _show_end() -> void:
	_open(_page)
	var column := _result_plate(run.won)
	var title := Rig.heading(column, "%s is yours" % WorldAtlas.WORLDS[run.world_id]["name"] if run.won else "The run is over", 70)
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	title.add_theme_constant_override("line_spacing", -22)
	Rig.stripes(column, Rect2(0, 0, 0, 14))
	Rig.wrapped(column, "%s has fallen, and every continent with it." % run.land()["boss"][1] if run.won
			else "%s fell in %s." % ["Your armies" if _coop else "Your army", run.land()["name"]], 18, Rig.TEXT)
	Rig.wrapped(column, "Fights won: %d\nArmy upgrades: %d" % [run.fights_won, _upgrades().size()], 17)
	Rig.space(column)
	if not _coop:
		_result_button(column, "New run", show_starters, true)
	_result_button(column, "Main menu", _leave_run, _coop)

# --- Parts of pages

func _shop_page(title: String, info: String) -> void:
	_open(_page)
	var top := Rig.header(_page)
	_fill_top(top, title, "%s, continent %d of %d" % [run.land()["name"], run.continent + 1, run.world.size()])
	var done: Button
	if not _coop:
		done = Rig.button(top, "Leave", func() -> void:
			run.leave()
			show_map())
	else:
		done = Rig.button(top, "Waiting" if _ready_to_go[_me] else "Done", func() -> void: told.emit({"type": "done"}), false, _ready_to_go[_me])
		done.tooltip_text = "Waiting for %s" % _names[1 - _me] if _ready_to_go[_me] else ""
		if _ready_to_go[1 - _me]:
			set_notice("%s is done here." % _names[1 - _me])
	done.custom_minimum_size.x = 130
	_centre_row(top)
	Rig.label(_page, info, 14, Rig.SOFT).position = Vector2(EDGE, 81)
	# The army fills the bottom of these pages, where news usually goes.
	_place_notice(Vector2(1260, 81), HORIZONTAL_ALIGNMENT_RIGHT)


# The line of gold, lives and upgrades along the top.
func _fill_top(top: HBoxContainer, title: String, about: String) -> void:
	for child in top.get_children():
		top.remove_child(child)
		child.queue_free()
	Rig.heading(top, title, 36)
	Rig.label(top, about, 16, Rig.SOFT)
	Rig.space(top)
	if _coop:
		Rig.heading(top, "%s: %d gold" % [_names[1 - _me], run.purses[1 - _me]], 24, Unit.PARTNER_COLOR)
	Rig.heading(top, "Gold %d" % run.gold, 28, Rig.GOLD)
	Rig.heading(top, "Lives %d" % run.lives, 28, Rig.RED)
	var owned := _upgrades()
	if not owned.is_empty():
		_add_tally(top, "Upgrades %d" % owned.size(), owned, Rig.CYAN)
	for id in run.tech.filter(func(one: String) -> bool: return Tech.CONDITIONS.has(one)):
		_add_tally(top, Tech.CONDITIONS[id]["name"], [id], Color(0.6, 1.0, 0.6) if Tech.CONDITIONS[id]["good"] else Rig.ORANGE)


# Army upgrades owned, without passing conditions.
func _upgrades() -> Array:
	return run.tech.filter(func(id: String) -> bool: return Tech.TYPES.has(id))


# Something in the top line that explains the upgrades or conditions it stands for.
func _add_tally(top: Container, text: String, ids: Array, color: Color) -> void:
	var tally := Rig.heading(top, text, 28 if ids.size() > 1 or Tech.TYPES.has(ids[0]) else 20, color)
	tally.mouse_filter = MOUSE_FILTER_STOP
	tally.tooltip_text = "\n".join(ids.map(func(id: String) -> String:
		return "%s: %s%s" % [Tech.about(id)["name"], Tech.about(id)["info"], "" if Tech.TYPES.has(id) else " Until the next boss falls."]))


func _centre_row(row: Container) -> void:
	for child: Control in row.get_children():
		child.size_flags_vertical = SIZE_SHRINK_CENTER


# A tile for each of some dinos, given by their places in the roster. With `on_pick` they
# are buttons, and the picked one is marked. `add_actions` can add buttons to each.
func _fill_army(row: HBoxContainer, army: Array, tall := 98.0, add_actions := Callable(), on_pick := Callable()) -> void:
	for child in row.get_children():
		row.remove_child(child)
		child.queue_free()
	row.add_theme_constant_override("separation", 6)
	# Stops short of the sound button in the corner.
	var width := minf(150.0, 1166.0 / maxi(army.size(), 1) - 6.0)
	for k in army.size():
		var i: int = army[k]
		var dino := run.roster[i]
		var box := VBoxContainer.new()
		box.add_theme_constant_override("separation", -2 if add_actions.is_null() else 1)
		var cell: Control
		if on_pick.is_valid():
			cell = Button.new()
			cell.theme_type_variation = Rig.CELL
			cell.disabled = k == _picked
			cell.pressed.connect(on_pick.bind(k))
			row.add_child(cell)
			box.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 4)
			box.mouse_filter = MOUSE_FILTER_IGNORE
		else:
			cell = Rig.tray(row, 4.0)
		cell.add_child(box)
		cell.custom_minimum_size = Vector2(width, tall)
		cell.tooltip_text = _gear_text(dino)
		var hurt: bool = dino["wounded"]
		var picture := Rig.picture(box, portraits.dino_texture(dino), Vector2(0, 40))
		picture.size_flags_vertical = SIZE_EXPAND_FILL
		var lines: Array[Label] = []
		# The army comes before a partner's, so `k` is this player's own count. The tech shop has its
		# pencil by the dino that is picked.
		var own: bool = not on_pick.is_valid() and (not _coop or dino["owner"] == _me)
		if own and _naming.get("index", -1) == k:
			_add_name_box(box)
		else:
			lines.append(Rig.heading(box, Fighter.name_of(dino), 18, Rig.RED if hurt else Rig.TEXT))
			if own:
				var pencil := NameEdit.pencil(picture, _start_naming.bind(k))
				pencil.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT, PRESET_MODE_KEEP_SIZE)
		var about := "Wounded" if hurt else _short_gear(dino)
		if dino.has("name"):
			about = (Catalog.get_type(dino["id"])["name"] + "  " + about).strip_edges()
		lines.append(Rig.label(box, about, 12, Rig.RED if hurt else Rig.CYAN))
		if _coop and dino["owner"] != _me:
			lines.append(Rig.label(box, _names[1 - _me], 12, Unit.PARTNER_COLOR))
		for line: Label in lines:
			line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			_cut_short(line)
		if add_actions.is_valid():
			add_actions.call(box, k, i)


func _cut_short(line: Label) -> Label:
	line.clip_text = true
	line.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	return line


# Type a name for one of this player's dinos, counted among their own.
func _start_naming(k: int) -> void:
	_naming = {"index": k, "text": Fighter.name_of(run.roster[run.army()[k]])}
	_redraw.call()


# The box for the name being typed.
func _add_name_box(parent: Container) -> void:
	var box := NameEdit.make(parent, _naming["text"])
	box.text_changed.connect(func(text: String) -> void: _naming["text"] = text)
	box.closed.connect(func(kept: bool) -> void:
		var index: int = _naming["index"]
		_naming = {}
		if kept:
			_give_name(index, box.text)
		_redraw.call())


# Its own kind's name is the same as none.
func _give_name(k: int, text: String) -> void:
	var dino := run.roster[run.army()[k]]
	if text.strip_edges() == Catalog.get_type(dino["id"])["name"]:
		text = ""
	if Fighter.clean_name(text) == dino.get("name", ""):
		return
	if _coop:
		told.emit({"type": "act", "action": {"type": "rename", "index": k, "name": text}})
	else:
		run.rename(k, text)


# Attachments by their first letters: "La2 Sh1".
func _short_gear(dino: Dictionary) -> String:
	return " ".join(dino["gear"].keys().map(func(item: String) -> String: return Gear.ITEMS[item]["name"].left(2) + str(dino["gear"][item])))


func _gear_text(dino: Dictionary) -> String:
	var lines := [Catalog.get_type(dino["id"])["info"]] + ([] if Catalog.class_line(dino["id"]) == "" else [("%s. %s" % [Catalog.class_line(dino["id"]), Catalog.matchup_how(dino["id"])]).strip_edges()]) + ["%s: %s" % [Ability.TYPES[dino["id"]]["name"], Ability.info(dino["id"], dino["gear"].has("implant"))]]
	for item in dino["gear"]:
		lines.append(Gear.title(item, dino["gear"][item], dino["id"]))
	if dino["wounded"]:
		lines.append("Wounded: half flesh, and lost if it falls again.")
	return "\n".join(lines)
