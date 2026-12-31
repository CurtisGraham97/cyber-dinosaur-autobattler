class_name Battle
extends Node2D
# Runs the game: deploying, then showing each battle and passing the player's commands to
# the rules in Match. In a campaign, CampaignScreen takes over between battles (Phase.MAP),
# and the battles themselves are Missions. Online, commands go to the host's game instead,
# and what it sends back is played in order from _inbox. An online game is either a battle
# between two to six players, in teams or not, or a co-op campaign (`coop`), where both players
# are on side 0.

# WAITING and OVER are online only: army chosen and waiting for the other player's, and
# looking at the result.
enum Phase { PREP, BATTLE, OVER, WAITING, MAP }

# The camera: pixels and degrees a second, how much each click of the wheel zooms, how fast it
# closes in on a dino, and how many pixels off that dino can be when it starts to act.
const PAN_SPEED := 900.0
const ZOOM_STEP := 1.15
const TURN_SPEED := 110.0
const GLIDE := 9.0
const FAR := 60.0
const CLOSE_UP := 9.0  # Pixels per metre from which there is room to name weapons.
# What the bars along the top and bottom leave of the screen.
const FIELD := Rect2(0, 62, 1280, 486)

const PREP_HINT := "Click a dino for attachments or a name, drag to move, right-click to sell."

# Playback, in seconds.
const STEP_TIME := 0.28
const PAUSE := 0.45
const BLEED_TIME := 1.6

const MOVE_COLOR := Color(0.2, 1.0, 0.35, 0.4)
# Everywhere in range, and the enemies there.
const RANGE_COLOR := Color(1.0, 0.15, 0.1, 0.75)
const TARGET_COLOR := Color(1.0, 0.15, 0.1, 0.6)
const READY_COLOR := Color(1.0, 1.0, 1.0, 0.25)
# How far a song carries, and what a T-rex could eat.
const REACH_COLOR := Color(1.0, 0.75, 0.2, 0.9)
const OBJECTIVE_COLOR := Color(1.0, 0.8, 0.2, 0.6)

var board := Board.new()
var terrain := Terrain.new()
# Hex -> Unit, while deploying.
var occupied := {}
# Owned units as {id, hex, gear}, a co-op partner's included. units[i] is the node for roster[i], followed by the
# nodes for the enemy wave. In battle, units[i] shows game.fighters[i].
var roster: Array[Dictionary] = []
# The enemies as {id, hex, gear, power}, shown during PREP so players can plan, and the
# convoy if there is one. Campaigns only.
var wave: Array[Dictionary] = []
# The roster or wave entry shown on the stat card; empty for none.
var selected: Dictionary = {}
# In an online army: showing the dinos for sale, even with one selected; and typing a name for
# the selected one.
var _shopping := true
var _naming := false
var drag_index := -1
var drag_offset := Vector2.ZERO
var drag_hex := Vector2i.ZERO
var units: Array[Unit] = []

var phase := Phase.MAP
# Gold to spend on an online army. Solo gold is in the campaign.
var gold := 0
# How much every player started with.
var _budget := 0

# The campaign, and the battle being deployed for or fought in it. Both null in an online battle. In
# co-op they are copies of the host's.
var run: Campaign
var mission: Mission
var mission_view: MissionView
# An online battle in its game mode, from when armies are chosen; null in any campaign.
var skirmish: Skirmish

# The battle being fought.
var game: Match
# The dino picked to act, or -1.
var chosen := -1
# A dino picked only to see its stats, or -1.
var inspected := -1
# Whoever is doing what is being played, or the last to, or -1.
var _acting := -1
# True while events are playing or the computer is taking its turn.
var busy := false
# Skips all playback; for tests.
var instant := false
# The dino the camera is going to, or null; and whether to stay on it once there.
var _watched: Unit
var _watch_on := false
# The solo battle when the player last had a decision to make, as {state, dice}, for saving.
var _checkpoint := {}
# Dropping out of a solo battle: skip whatever is still playing.
var _leaving := false
# Going back to the title rather than the lobby once an online game has closed.
var _skip_lobby := false

# The online game being played, or null.
var online: NetSession
var coop := false
# This player's side, and where on the map they start. Both are 0 except in an online battle.
var my_side := 0
var my_seat := 0
# Which player this is. The host is 0.
var me := 0
var player_names := ["You", "Computer"]
# Which side each player of an online battle is on.
var teams := [0, 1]
var time_left := 0.0
var _time_limit := 0
# Position of the last update from the host.
var _seq := 0
var _inbox: Array[Dictionary] = []
var _reading := false
var _resign_asked := false
var _kamikaze_asked := false
# Picking a target for the chosen dino's ability.
var aiming := false
# Whether clicking an enemy makes a ranged attack instead of a melee one. Set to the better one
# again whenever the chosen dino does something, which is noticed by `_aimed_for` changing.
var shooting := false
var _aimed_for := []

# On the bar at the top: what to do before a battle, the objective, how it is going and the turn.
var stage_label: Label
var info_label: Label
var progress_label: Label
var turn_label: Label
# On the toolbar: what is happening, and what the mouse is over.
var status_label: Label
var hex_label: Label
var _fitted_status := ""
# Where the mouse was last seen.
var _mouse := Vector2(-1, -1)
# How to work the view, while there are no stats to show.
var keys_help := VBoxContainer.new()
# What the chosen dino can do. They stay in their places, greyed when they can't be used.
var slots := Control.new()
var interact_button: Button
var bomb_button: Button
# Uses what the chosen dino can do instead of attacking; see Ability.
var ability_button: Button
var melee_button: Button
var ranged_button: Button
var fight_button: Button
var map_button: Button
var gear_box := VBoxContainer.new()
var stat_card := StatCard.new()
var hit_card := HitCard.new()
var gear_buttons := {}
# Dinos for sale, for an online battle.
var army_bar := HBoxContainer.new()
var army_buttons := {}
# Whose turn it is: everyone in order, and a plate that drops when it is this player's.
var rail := TurnRail.new()
var turn_plate := TurnPlate.new()
# Says who has just joined the enemy.
var arrival_plate := ArrivalPlate.new()
# Covers an online battle this player's side has won.
var win_screen := WinScreen.new()
# Whether the last go was this player's too.
var _was_mine := false
var screen := CampaignScreen.new()
var lobby := Lobby.new()
var menu := PauseMenu.new()


func _ready() -> void:
	randomize()
	y_sort_enabled = true
	add_child(Sound.new())
	add_child(board)
	_build_ui()
	_go_to_title()


func _build_ui() -> void:
	var ui := CanvasLayer.new()
	add_child(ui)
	ui.add_child(hit_card)
	_build_toolbar(ui)
	ui.add_child(arrival_plate)
	ui.add_child(turn_plate)
	_build_top_bar(ui)
	ui.add_child(win_screen)
	win_screen.rematch_asked.connect(_on_fight_pressed)
	win_screen.leave_asked.connect(_on_map_pressed)

	screen.fight_requested.connect(_start_mission)
	screen.online_requested.connect(func() -> void: lobby.open())
	screen.told.connect(_tell)
	screen.left.connect(_leave)
	# No need to draw the board while it is covered.
	screen.visibility_changed.connect(func() -> void: board.visible = not screen.visible)
	ui.add_child(screen)
	ui.add_child(lobby)
	ui.add_child(screen.story)
	lobby.session_started.connect(_on_session_started)
	screen.help_requested.connect(func() -> void: menu.open_help())
	menu.guide.portraits = screen.portraits
	menu.before_opening = _unselect
	add_child(menu)
	menu.toggled.connect(_on_menu_toggled)
	menu.save_asked.connect(func() -> void: menu.say("Saved." if _save() else "It couldn't be saved. Is the disk full?"))
	menu.menu_asked.connect(_exit_to_menu)
	menu.desktop_asked.connect(_exit_to_desktop)


# Along the top: whose turn it is, or what to do before the battle, then the objective, how it is
# going and the turn.
func _build_top_bar(ui: Node) -> void:
	var bar := _add_bar(ui, Rect2(0, 0, 1280, FIELD.position.y))
	Rig.band(bar, Rect2(0, 0, 1280, FIELD.position.y))
	rail.position = Vector2(12, 3)
	rail.size = Vector2(800, TurnRail.TALL)
	rail.hide()
	bar.add_child(rail)
	stage_label = Rig.heading(bar, "", 32)
	stage_label.position = Vector2(16, 12)
	var row := HBoxContainer.new()
	row.position = Vector2(828, 4)
	row.size = Vector2(436, 50)
	row.add_theme_constant_override("separation", 14)
	bar.add_child(row)
	var column := VBoxContainer.new()
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.add_theme_constant_override("separation", 0)
	row.add_child(column)
	info_label = Rig.heading(column, "", 22)
	progress_label = Rig.heading(column, "", 17, Rig.GOLD)
	for label: Label in [info_label, progress_label]:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		_cut_short(label)
	turn_label = Rig.heading(row, "", 22, Rig.CYAN)
	turn_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER


# Along the bottom: a line for what is happening and what the mouse is over, and below it the dino
# that is picked, what it can do now, and the buttons to move things along.
func _build_toolbar(ui: Node) -> void:
	var bar := _add_bar(ui, Rect2(0, FIELD.end.y, 1280, 720 - FIELD.end.y))
	Rig.band(bar, Rect2(0, 0, 1280, bar.size.y))
	Rig.stripes(bar, Rect2(0, 0, 1280, 8))
	var strip := ColorRect.new()
	strip.color = Rig.INK
	strip.position = Vector2(0, 8)
	strip.size = Vector2(1280, 23)
	strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.add_child(strip)
	var line := HBoxContainer.new()
	line.position = Vector2(14, 0)
	line.size = Vector2(1252, 23)
	line.add_theme_constant_override("separation", 20)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	strip.add_child(line)
	status_label = Rig.label(line, "", 15)
	status_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_cut_short(status_label)
	hex_label = Rig.label(line, "", 13, Rig.SOFT)

	# Below here everything starts at the same height.
	var top := 36.0
	keys_help.position = Vector2(24, top + 14.0)
	keys_help.add_theme_constant_override("separation", 6)
	keys_help.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.add_child(keys_help)
	Rig.heading(keys_help, "Click a dino to see its stats", 24)
	Rig.label(keys_help, "W A S D: move the view      Q E: turn it      Scroll wheel: zoom\nTab: next dino      Esc: unselect / settings", 14, Rig.SOFT)

	stat_card.portraits = screen.portraits
	stat_card.position = Vector2(12, top)
	stat_card.rename_asked.connect(_rename.bind(true))
	stat_card.named.connect(_on_renamed)
	bar.add_child(stat_card)

	# What the picked dino can do, always in the same places.
	slots.position = Vector2(782, top)
	slots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.add_child(slots)
	melee_button = _add_slot(Rect2(0, 0, 95, 63), _pick_attack.bind(false))
	ranged_button = _add_slot(Rect2(99, 0, 95, 63), _pick_attack.bind(true))
	ability_button = _add_slot(Rect2(198, 0, 126, 63), _on_ability_pressed)
	# Pointing at it shows how far it reaches.
	ability_button.mouse_entered.connect(func() -> void: _show_reach(true))
	ability_button.mouse_exited.connect(func() -> void: _show_reach(false))
	bomb_button = _add_slot(Rect2(0, 67, 160, 63), _on_bomb_pressed)
	interact_button = _add_slot(Rect2(164, 67, 160, 63), func() -> void: _command({"type": "interact", "unit": chosen}))

	fight_button = _place_button(bar, Rect2(1114, top, 152, 84), _on_fight_pressed, true)
	map_button = _place_button(bar, Rect2(1114, top + 94.0, 76, 34), _on_map_pressed)
	map_button.theme_type_variation = Rig.SMALL
	map_button.size = map_button.custom_minimum_size

	# Online there is no luck in the shop: every dino is on sale.
	army_bar.position = Vector2(12, top)
	bar.add_child(army_bar)
	for id in Catalog.TYPES:
		var b := Rig.small_button(army_bar, "%s\n%dg" % [Catalog.get_type(id)["name"], Catalog.cost(id)], _buy_dino.bind(id))
		b.custom_minimum_size = Vector2(95, StatCard.TALL)
		b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.expand_icon = true
		b.add_theme_constant_override("line_spacing", -8)
		b.tooltip_text = "\n".join([Catalog.get_type(id)["info"], Catalog.class_line(id)]).strip_edges()
		army_buttons[id] = b
	_build_gear_box(bar, Rect2(510, top, 594, StatCard.TALL))


# The attachments for a dino in an online army, beside its card. The two take the place of the
# dinos for sale.
func _build_gear_box(bar: Node, place: Rect2) -> void:
	gear_box.position = place.position
	gear_box.size = place.size
	gear_box.add_theme_constant_override("separation", 4)
	bar.add_child(gear_box)
	var top := HBoxContainer.new()
	gear_box.add_child(top)
	Rig.heading(top, "Attachments", 22).size_flags_vertical = Control.SIZE_SHRINK_CENTER
	Rig.space(top)
	Rig.small_button(top, "Buy more dinos", _unselect).custom_minimum_size.x = 150
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 3)
	gear_box.add_child(grid)
	for item in Gear.ITEMS:
		var b := Rig.small_button(grid, "", _fit_gear.bind(item))
		b.custom_minimum_size = Vector2(195, 30)
		gear_buttons[item] = b


# A bar that the mouse can't reach the map through.
func _add_bar(ui: Node, place: Rect2) -> Control:
	var bar := Control.new()
	bar.theme = Rig.theme()
	bar.position = place.position
	bar.size = place.size
	bar.mouse_force_pass_scroll_events = false
	ui.add_child(bar)
	return bar


func _add_slot(place: Rect2, action: Callable) -> Button:
	var slot := Rig.small_button(slots, "", action, true)
	slot.position = place.position
	slot.custom_minimum_size = place.size
	slot.size = place.size
	slot.focus_mode = Control.FOCUS_NONE
	slot.add_theme_constant_override("line_spacing", -5)
	return slot


func _cut_short(label: Label) -> void:
	label.clip_text = true
	label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS


# Long news in smaller letters, so that all of it can be read.
func _fit_status() -> void:
	if status_label.text == _fitted_status:
		return
	_fitted_status = status_label.text
	var font := status_label.get_theme_font("font")
	var size := 15
	while size > 11 and font.get_string_size(_fitted_status, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x > 1000.0:
		size -= 1
	status_label.add_theme_font_size_override("font_size", size)


func _place_button(ui: Node, rect: Rect2, action: Callable, primary := false) -> Button:
	var button := Rig.button(ui, "", action, primary, false, 20 if primary else 16)
	button.position = rect.position
	button.custom_minimum_size = rect.size
	return button



func _can_deploy(hex: Vector2i, id: String) -> bool:
	if mission != null and (mission.obstacles.has(hex) or wave.any(func(entry: Dictionary) -> bool: return entry["hex"] == hex)):
		return false
	if skirmish != null and skirmish.obstacles.has(hex):
		return false
	if coop and not mission.can_start_at(hex, me, run.players):
		return false
	return terrain.in_zone(hex, my_seat) and terrain.can_stand(hex, Catalog.tags(id))


# Whether this player commands a dino. A team mate's are friendly but not theirs.
func _is_mine(f: Fighter) -> bool:
	return f.side == my_side and f.owner in [me, Fighter.ANYONE]


# A player's name, given a number that may have come from another computer.
func _name_of(player: int) -> String:
	return player_names[player] if player >= 0 and player < player_names.size() else "Someone"


# Who is on a side, such as "Ann" or "Blue team (Ann, Ben)".
func _side_name(side: int) -> String:
	var who := range(teams.size()).filter(func(p: int) -> bool: return teams[p] == side).map(_name_of)
	return who[0] if who.size() == 1 else "%s team (%s)" % [Unit.SIDE_NAMES[side], ", ".join(who)]


# The other player of a game for two, or everyone else.
func _others() -> String:
	return player_names[1 - me] if player_names.size() == 2 else "the others"


# Whether this player is only looking on: none of the dinos left in an online battle are theirs.
func _is_watching() -> bool:
	return online != null and not coop and phase == Phase.BATTLE and not game.fighters.any(func(f: Fighter) -> bool: return f.alive() and f.owner == me)


# Whether the dragged unit can go on drag_hex, swapping with any unit already there.
func _can_drop() -> bool:
	var entry := roster[drag_index]
	for other in roster:
		if other["hex"] == drag_hex and not _can_deploy(entry["hex"], other["id"]):
			return false
	return _can_deploy(drag_hex, entry["id"])


func _input(event: InputEvent) -> void:
	# Here, as otherwise Tab would go from button to button.
	if event is InputEventKey and event.keycode == KEY_TAB and phase == Phase.BATTLE and _can_move_camera() \
			and not (event.ctrl_pressed or event.alt_pressed or event.meta_pressed):
		get_viewport().set_input_as_handled()
		if event.pressed and not event.echo:
			_pick_next(-1 if event.shift_pressed else 1)
		return
	if event is InputEventMouseMotion:
		_show_hex_info(make_input_local(event).position)
	# While dragging, handle the mouse before the UI so a release over a button still drops.
	if drag_index == -1:
		return
	if event is InputEventMouseMotion:
		_drag_to(make_input_local(event).position)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and not event.pressed:
		_drag_to(make_input_local(event).position)
		_drop()


func _show_hex_info(mouse: Vector2) -> void:
	_mouse = mouse
	if phase == Phase.MAP:
		return
	var hex := board.pick(mouse) if FIELD.has_point(mouse) else Board.NO_HEX
	hex_label.text = "" if hex == Board.NO_HEX else terrain.describe(hex)


# Over an enemy, say how likely the chosen dino is to hit it, before anything is clicked.
func _update_hit_card() -> void:
	var i := -1
	if phase == Phase.BATTLE and not busy and chosen != -1 and _can_move_camera() and FIELD.has_point(_mouse):
		i = _unit_at(_mouse)
	if i == -1 or game.fighters[i].side == game.fighters[chosen].side:
		hit_card.hide()
		return
	var f := game.fighters[chosen]
	var target := game.fighters[i]
	if aiming:
		_show_ability_odds(f, target)
	else:
		_show_attack_odds(f, target)
	var u := units[i]
	var half_width := maxf(u.figure.radius * board.zoom, 30.0)
	hit_card.put_beside(Rect2(u.position - Vector2(half_width, u.figure_height), Vector2(half_width * 2.0, u.figure_height)), FIELD.grow(-6.0), units[chosen].position.x > u.position.x)


# A dino's name, with what kind it is if that doesn't say.
func _full_name(f: Fighter) -> String:
	var kind: String = Catalog.get_type(f.type_id)["name"]
	return f.display_name if f.display_name == kind else "%s (%s)" % [f.display_name, kind]


func _show_attack_odds(f: Fighter, target: Fighter) -> void:
	for ranged: bool in [shooting, not shooting]:
		if game.is_spent(f, "attack", ranged) or not game.can_hit(f, target, f.hex, ranged):
			continue
		var notes := _attack_notes(f, target, f.hex, ranged)
		if ranged != shooting:
			notes.push_front("Only its %s attack reaches. The first click switches to it." % ("ranged" if ranged else "melee"))
		hit_card.show_odds(game.hit_chance(f, target, f.hex, ranged), "%s attack on %s" % ["Ranged" if ranged else "Melee", _full_name(target)],
				game.hit_factors(f, target, f.hex, ranged), _harm_text(f, target, f.hex, ranged), notes)
		return
	hit_card.show_odds(-1, _full_name(target), [], _why_not(f, target))


func _show_ability_odds(f: Fighter, target: Fighter) -> void:
	var title := "%s on %s" % [Ability.TYPES[f.type_id]["name"], _full_name(target)]
	var problem := game.ability_problem(f, target.index)
	if problem != "":
		hit_card.show_odds(-1, title, [], problem)
	elif f.action() == "pounce":
		var landing := game.pounce_hex(f, target, f.hex)
		hit_card.show_odds(game.hit_chance(f, target, landing), title, game.hit_factors(f, target, landing), _harm_text(f, target, landing, false), _attack_notes(f, target, landing, false))
	else:
		var others := game.spat_on(f, target).size() - 1
		hit_card.show_odds(100, title, [], "%d%% less likely to hit" % f.value("blind"), ["Never misses. Lasts until its next go ends."] + ([] if others == 0 else ["Also blinds %d beside it." % others]))


# Why neither of a dino's attacks can be used on an enemy.
func _why_not(f: Fighter, target: Fighter) -> String:
	if "unarmed" in f.tags:
		return "It can't attack"
	var left := [false, true].filter(func(ranged: bool) -> bool: return not game.is_spent(f, "attack", ranged) and (f.shot_range > 0 or not ranged))
	if left.is_empty():
		return "No attack left"
	if left.any(func(ranged: bool) -> bool: return game.in_range(f, target, f.hex, ranged)):
		return "A cliff is in the way"
	return "Out of reach: %d hexes away" % Hex.distance(f.hex, target.hex)


# Roughly what an attack from a hex would do if it hit.
func _harm_text(f: Fighter, target: Fighter, from: Vector2i, ranged: bool) -> String:
	var amount := game.strength(f, from, f.used, ranged) * game.felt_share(f, target, ranged, from) * game.shrug_share(target)
	# Others in a shield line take their part of it.
	amount /= 1.0 + game.line_of(target).size()
	var vs := f.vs(ranged)
	if amount >= target.toughness(vs):
		return "A hit would kill it"
	var lost := 0.0
	for layer: Array in [[target.shield, vs["shield"]], [target.armour, vs["armour"]], [target.hp, vs["flesh"]]]:
		var taken := minf(layer[0], amount * layer[1])
		lost += taken
		amount -= taken / layer[1]
	return "About %d damage of its %d" % [roundi(lost), ceili(target.shield + target.armour + target.hp)]


# What else there is to know about an attack from a hex.
func _attack_notes(f: Fighter, target: Fighter, from: Vector2i, ranged: bool) -> Array:
	var notes := []
	var edge := game.edge_share(f, target, ranged)
	if edge > 1.0:
		notes.append("%s: %d%% more damage" % ["Crush" if "titan" in f.tags else "Swarm", roundi((edge - 1.0) * 100.0)])
	for boost in game.boosts(f, target, ranged, from):
		notes.append("%s: %d%% more damage" % boost)
	var braced := game.bristle_share(f, target, ranged)
	if braced < 1.0:
		notes.append("Bristling: %d%% less damage" % roundi((1.0 - braced) * 100.0))
	if target.plates:
		notes.append("Reactive plates: half damage")
	if not game.line_of(target).is_empty():
		notes.append("Its shield line shares the damage")
	if f.charging and not ranged:
		notes.append("Charge: a hit stuns it")
	var on_hit := game.thorns(f, target, ranged, true)
	if on_hit > 0.0:
		notes.append("Spikes: %d%% comes back" % roundi(on_hit * 100.0))
	var on_miss := game.thorns(f, target, ranged, false)
	if on_miss > on_hit:
		notes.append("Spikes: %d%% comes back if it misses" % roundi(on_miss * 100.0))
	if ranged and f.splash > 0.0:
		var near := game.in_blast(f, target.hex).size() - 1
		if near > 0:
			notes.append("Splash also hurts %d beside it" % near)
	elif not ranged:
		var others := game.swept(f, target, from).size()
		if others > 0:
			notes.append("The sweep can hit %d more" % others)
	return notes


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed):
		return
	if event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		if _can_move_camera():
			var at: Vector2 = make_input_local(event).position
			var factor := ZOOM_STEP if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / ZOOM_STEP
			_move_camera(board.zoom_at.bind(at, factor), at)
		return
	if phase == Phase.BATTLE:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_battle_click(make_input_local(event).position)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			_inspect(_unit_at(make_input_local(event).position))
		return
	if phase != Phase.PREP:
		return
	_drop()
	var mouse: Vector2 = make_input_local(event).position
	var i := _unit_at(mouse)
	var owned: bool = i != -1 and i < roster.size() and (not coop or roster[i]["owner"] == me)
	if event.button_index == MOUSE_BUTTON_LEFT:
		selected = {} if i == -1 else (roster + wave)[i]
		_shopping = selected.is_empty()
		_naming = false
		if owned:
			drag_index = i
			drag_offset = units[i].position - mouse
			drag_hex = roster[i]["hex"]
		_update_ui()
		if not selected.is_empty():
			var type := Catalog.get_type(selected["id"])
			status_label.text = "%s: %s" % [type["name"], type["info"]]
	elif event.button_index == MOUSE_BUTTON_RIGHT and owned and online != null and not coop:
		gold += Catalog.cost(roster[i]["id"]) + Gear.value(roster[i]["gear"])
		if is_same(selected, roster[i]):
			selected = {}
		roster.remove_at(i)
		_on_roster_changed()


# Index in `units` of the unit under a screen point, or -1. The body counts as well as
# the hex; where bodies overlap, the one in front (lowest on screen) wins.
func _unit_at(screen_pos: Vector2) -> int:
	var best := -1
	var hex := board.pick(screen_pos)
	var on_hex := -1
	for i in units.size():
		var u := units[i]
		if not u.fighter.alive():
			continue
		if u.fighter.hex == hex:
			on_hex = i
		var half_width := u.figure.radius * board.zoom
		var body := Rect2(u.position - Vector2(half_width, u.figure_height), Vector2(half_width * 2.0, u.figure_height))
		if body.has_point(screen_pos) and (best == -1 or u.position.y > units[best].position.y):
			best = i
	return best if best != -1 else on_hex


# The dragged unit follows the mouse; drag_hex is where it would snap to.
func _drag_to(screen_pos: Vector2) -> void:
	var feet := screen_pos + drag_offset
	drag_hex = board.pick(feet)
	var height: int = terrain.heights.get(drag_hex, 0)
	var point := board.ground_at(feet, height)
	_place(units[drag_index], Vector2(point.x, point.z), height)
	board.mark(drag_hex, Color.WHITE if _can_drop() else Color(1.0, 0.2, 0.2))


# Finish a drag: snap to the hex, swapping with any unit already there. Dropping
# somewhere it can't deploy puts it back.
func _drop() -> void:
	if drag_index == -1:
		return
	var entry := roster[drag_index]
	var allowed := _can_drop()
	drag_index = -1
	if allowed:
		for other in roster:
			if other["hex"] == drag_hex:
				other["hex"] = entry["hex"]
		entry["hex"] = drag_hex
	_sync_units()
	_update_ui()
	board.mark(Board.NO_HEX)


func _place(u: Unit, ground: Vector2, height: float) -> void:
	u.figure.position = Board.at(ground, height)
	_put_on_screen(u)


# Line a unit's bars and labels up with its body.
func _put_on_screen(u: Unit) -> void:
	u.close_up = board.zoom >= CLOSE_UP
	u.position = board.project(u.figure.position)
	u.figure_height = u.position.y - board.project(u.figure.position + Vector3(0, u.figure.height, 0)).y


func _can_move_camera() -> bool:
	return phase != Phase.MAP and board.visible and not lobby.visible and not menu.is_open()


# Slide the view while W, A, S or D is held, and turn it with Q and E. Goes by where the keys
# are, not their letters, so that it works on every keyboard layout.
func _pan_with_keys(delta: float) -> void:
	if not _can_move_camera() or NameEdit.is_typing(get_viewport()):
		return
	var way := Vector2(
			int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A)),
			int(Input.is_physical_key_pressed(KEY_S)) - int(Input.is_physical_key_pressed(KEY_W)))
	if way != Vector2.ZERO:
		# The player would rather look somewhere else.
		_watched = null
		_move_camera(board.pan.bind(way.normalized() * PAN_SPEED * delta), get_local_mouse_position())
	var turning := int(Input.is_physical_key_pressed(KEY_E)) - int(Input.is_physical_key_pressed(KEY_Q))
	if turning != 0:
		_move_camera(board.turn.bind(turning * TURN_SPEED * delta), get_local_mouse_position())


# Change the view, and bring everything drawn over it along.
func _move_camera(change: Callable, mouse: Vector2) -> void:
	var old_zoom := board.zoom
	change.call()
	for u in units:
		_put_on_screen(u)
	if drag_index != -1:
		drag_offset *= board.zoom / old_zoom
		_drag_to(mouse)
	_show_hex_info(mouse)


# Glide towards the dino being watched.
func _follow(delta: float) -> void:
	if not is_instance_valid(_watched) or not _can_move_camera():
		return
	var way := board.way_to(_watched.figure.position)
	if way.length() >= 1.0:
		_move_camera(board.pan.bind(way * (1.0 - exp(-GLIDE * delta))), get_local_mouse_position())
	elif not _watch_on:
		_watched = null


# Bring a dino to the middle of the view.
func _watch(u: Unit) -> void:
	if not instant:
		_watched = u


# The same, and wait until it is about there.
func _bring_into_view(u: Unit) -> void:
	_watch(u)
	var way := board.way_to(u.figure.position).length()
	if way > FAR:
		await _wait(log(way / FAR) / GLIDE + 0.05)


# The empty hex closest to `wanted` that suits a dino, where this player can deploy.
# Dinos that water slows down are kept out of it.
func _free_hex(wanted: Vector2i, id: String) -> Vector2i:
	var tags := Catalog.tags(id)
	var best := wanted
	var best_d := INF
	for hex in terrain.cells:
		if not terrain.in_zone(hex, my_seat) or occupied.has(hex) or not _can_deploy(hex, id) or terrain.move_cost(hex, tags) > 1:
			continue
		var d := Hex.center(hex).distance_squared_to(Hex.center(wanted))
		if d < best_d:
			best_d = d
			best = hex
	return best


# The last button: retreat, or in an online battle resign, or leave.
func _on_map_pressed() -> void:
	if online == null:
		if busy or phase != Phase.BATTLE:
			return
		if _resign_asked:
			game.forfeit(0)
			_end_mission()
		else:
			_resign_asked = true
			status_label.text = "Retreating counts as a defeat and costs a life. Press Retreat again to go."
	elif phase != Phase.BATTLE or _is_watching() and not online.is_host:
		_leave()
	elif _is_watching():
		if _resign_asked:
			_leave()
		_resign_asked = true
		status_label.text = "You are hosting, so leaving ends the battle for everyone. Press Leave again to go."
	elif not _resign_asked:
		_resign_asked = true
		status_label.text = "Retreating counts as a defeat, and your partner has to agree. Press Retreat again to ask." if coop else "Press Resign again to give up."
	elif is_instance_valid(online) and (online.is_host or online.connected()):
		_tell({"type": "resign"})
		if coop:
			status_label.text = "Waiting for %s to agree to retreat." % player_names[1 - me]
	else:
		_leave()


# Set up the fight at the campaign's current stop, ready to deploy.
func _start_mission(p_run: Campaign) -> void:
	run = p_run
	terrain.generate(run.stop()["seed"] % 10000)
	# Dice get their own seed, so they can't be worked out from the map number.
	var dice := RandomNumberGenerator.new()
	dice.randomize()
	_open_mission(dice.randi())
	var held := run.saved_fight()
	if held.is_empty():
		screen.story.introduce_boss(run)
	elif not _resume_fight(held):
		_open_mission(dice.randi())


# Take up a saved fight. Returns false if it doesn't fit, which spoils the mission.
func _resume_fight(held: Dictionary) -> bool:
	game = mission
	for u in units:
		game.add(u.fighter)
	if not _begin_at({"state": held["state"], "seq": 0}):
		return false
	mission.set_dice(held["dice"])
	_checkpoint = {"state": game.to_state().duplicate(true), "dice": held["dice"]}
	return true


# Lay out the current fight on `terrain`.
func _open_mission(dice_seed: int) -> void:
	var stop := run.stop()
	terrain.biome = run.land().get("biome", Biome.DEFAULT)
	# First, as it decides where to deploy.
	mission = Mission.new(terrain, dice_seed, stop["objective"])
	board.build(terrain)
	wave = mission.deploy(run.make_wave(), run.depth(), stop["seed"])
	roster = run.roster.duplicate()
	# In co-op the host has already done this.
	if not coop:
		mission.seat(roster, wave, 1)
	_checkpoint = {}
	mission_view = MissionView.new()
	mission_view.setup(mission, board)
	selected = {}
	busy = false
	phase = Phase.PREP
	screen.hide()
	_sync_units()
	var objective := Objective.get_type(stop["objective"])
	status_label.text = "%s %s" % [objective["goal"], objective["how"]]
	if coop:
		status_label.text += " Place your dinos in the lit area, then press Ready."
		board.highlight([[terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return _can_deploy(hex, "raptor")), READY_COLOR]])
	_update_ui()


# After a buy, sell or attachment change: refresh the board and HUD.
func _on_roster_changed() -> void:
	_sync_units()
	status_label.text = PREP_HINT
	_update_ui()


# Rebuild the unit nodes from the roster and the enemy wave.
func _sync_units() -> void:
	_clear_units()
	for entry in roster:
		_spawn_unit(entry, my_side)
	for entry in wave:
		_spawn_unit(entry, entry.get("side", 1))


func _spawn_unit(entry: Dictionary, side: int) -> void:
	var fighter := Fighter.new(entry, side)
	if online != null and not coop:
		fighter.owner = me
	if mission != null and side == 0 and entry["id"] != "convoy":
		Tech.apply(run.tech, fighter)
	_show_fighter(fighter)


func _show_fighter(fighter: Fighter) -> void:
	var u := Unit.new()
	u.setup(fighter)
	if online != null:
		TeamPaint.apply(u.figure, fighter.type_id, Unit.side_color(fighter.side))
	_name_owner(u)
	var hex := fighter.hex
	if terrain.players > 2:
		u.figure.face(Hex.center(terrain.middle()) - Hex.center(hex))
	occupied[hex] = u
	board.add_child(u.figure)
	u.tree_exited.connect(u.figure.queue_free)
	_place(u, Hex.center(hex), terrain.heights[hex])
	add_child(u)
	units.append(u)


# Say whose a dino is, unless it is this player's or there is only one other it could be.
func _name_owner(u: Unit) -> void:
	var f := u.fighter
	u.partner = coop
	u.player = _name_of(f.owner) if online != null and not _is_mine(f) and (f.side == 0 if coop else player_names.size() > 2) else ""


func _clear_units() -> void:
	for u in units:
		u.queue_free()
	units.clear()
	occupied.clear()
	_watched = null
	board.clear_blood()
	board.spotlight([])


# Online only: every dino and attachment is on sale while choosing an army.
func _buy_dino(id: String) -> void:
	if phase != Phase.PREP or online == null or coop:
		return
	if gold < Catalog.cost(id):
		status_label.text = "Not enough gold."
		return
	if roster.size() >= Match.army_limit(terrain.players):
		status_label.text = "Your army is full: %d dinos is the most. Right-click one to sell it." % roster.size()
		return
	_drop()
	gold -= Catalog.cost(id)
	selected = {"id": id, "hex": _free_hex(terrain.muster(my_seat), id), "gear": {}}
	roster.append(selected)
	_on_roster_changed()


# Fit or upgrade an attachment on the selected dino.
func _fit_gear(item: String) -> void:
	if not _can_fit(item):
		return
	_drop()
	var gear: Dictionary = selected["gear"]
	gold += Gear.refund(gear, item) - Gear.next_cost(gear, item)
	Gear.fit(gear, item)
	_on_roster_changed()


func _can_fit(item: String) -> bool:
	if phase != Phase.PREP or online == null or coop or selected.is_empty():
		return false
	var cost := Gear.next_cost(selected["gear"], item)
	return cost != -1 and gold + Gear.refund(selected["gear"], item) >= cost


# The main button: starts the battle, ends an activation, or online, plays again.
func _on_fight_pressed() -> void:
	if phase == Phase.OVER:
		fight_button.disabled = true
		status_label.text = "Waiting for %s to agree to a rematch." % _others()
		_tell({"type": "rematch"})
	elif phase == Phase.BATTLE:
		if not busy and chosen != -1:
			_command({"type": "end", "unit": chosen})
	elif roster.is_empty() and not coop:
		status_label.text = "Deploy at least one unit first."
	else:
		_drop()
		if online == null:
			_start_battle()
		else:
			phase = Phase.WAITING
			status_label.text = "Waiting for %s to finish choosing." % _others()
			_update_ui()
			if coop:
				_tell({"type": "deploy", "hexes": run.army(me).map(func(i: int) -> Vector2i: return roster[i]["hex"])})
			else:
				_tell({"type": "army", "entries": roster})


func _start_battle() -> void:
	phase = Phase.BATTLE
	chosen = -1
	busy = true
	game = mission
	for u in units:
		game.add(u.fighter)
	var events := game.start()
	_update_ui()
	await _play(events)
	_continue()


# Show any dino's stats, or with -1, stop.
func _inspect(i: int) -> void:
	inspected = i if i != chosen else -1
	_mark_selected()


# Ring the dino picked to act and the one being looked at.
func _mark_selected() -> void:
	for u in units:
		u.selected = u.fighter.index in [chosen, inspected]


func _battle_click(mouse: Vector2) -> void:
	var i := _unit_at(mouse)
	if busy:
		_inspect(i)
		return
	if aiming:
		if i != -1 and game.ability_problem(game.fighters[chosen], i) == "":
			_command({"type": game.fighters[chosen].action(), "unit": chosen, "target": i})
		else:
			aiming = false
			_show_options()
		return
	if chosen != -1:
		var f := game.fighters[chosen]
		if i != -1:
			for ranged: bool in [shooting, not shooting]:
				if game.is_spent(f, "attack", ranged) or not game.can_hit(f, game.fighters[i], f.hex, ranged):
					continue
				if ranged == shooting:
					_command({"type": "attack", "unit": chosen, "target": i, "ranged": ranged})
				else:
					# Not what was asked for, so show the odds before doing it.
					_pick_attack(ranged)
					status_label.text = "Only its %s attack reaches that. Click again to use it." % ("ranged" if ranged else "melee")
				return
		var hex := board.pick(mouse)
		if i == -1 and game.reachable(f).has(hex):
			_command({"type": "move", "unit": chosen, "hex": hex})
			return
	# Anything that can't act now can still be looked at.
	if i != -1 and i != chosen and not (_is_mine(game.fighters[i]) and game.fighters[i].ready and game.active == -1):
		_inspect(i)
		if units[i].player != "":
			status_label.text = "That one is %s's." % units[i].player
		return
	_choose(i)


# Pick a dino to act, or with -1, none.
func _choose(i: int) -> void:
	inspected = -1
	_mark_selected()
	# A dino that has started its activation has to finish it.
	if game.active != -1:
		status_label.text = "Finish with %s first, or end its activation." % game.fighters[chosen].display_name
		return
	chosen = i
	aiming = false
	if chosen != -1:
		_watch(units[chosen])
	_show_options()


# Let go of whatever is selected, or just stop aiming. Returns false if there was nothing to let
# go of. A dino that has started its activation stays selected, as it has to finish.
func _unselect() -> bool:
	var box := get_viewport().gui_get_focus_owner() as NameEdit
	if box != null:
		box.close(false)
		return true
	if phase == Phase.PREP and drag_index == -1 and not selected.is_empty():
		selected = {}
		_shopping = true
		_update_ui()
		return true
	if phase != Phase.BATTLE:
		return false
	var picked := chosen != -1 and not busy and game.active == -1
	if not aiming and inspected == -1 and not picked:
		return false
	if picked and not aiming:
		chosen = -1
	aiming = false
	inspected = -1
	if busy:
		_mark_selected()
	else:
		_show_options()
	return true


# Pick the next of the player's dinos that has yet to act, or with -1, the one before.
func _pick_next(way: int) -> void:
	if busy:
		return
	var ready := _yet_to_act()
	if ready.is_empty():
		return
	var at := ready.find(game.fighters[chosen]) if chosen != -1 else -1
	_choose(ready[posmod(at + 1 if way > 0 else maxi(at, 0) - 1, ready.size())].index)


# The player's dinos that can still be activated this turn.
func _yet_to_act() -> Array[Fighter]:
	return game.living(my_side).filter(func(f: Fighter) -> bool: return f.ready and _is_mine(f))


# Carry out one of the player's commands and play what happens.
func _command(command: Dictionary) -> void:
	var problem := game.check(command, my_side)
	if problem != "":
		status_label.text = problem
		return
	busy = true
	aiming = false
	_resign_asked = false
	_show_options()
	if online != null:
		_tell({"type": "command", "seq": _seq, "command": command})
		return
	await _play(game.apply(command, 0))
	_continue()


# Let the computer take its activations until it is the player's turn or the battle ends.
func _continue() -> void:
	busy = true
	chosen = -1
	_show_options()
	while game.winner == Match.PLAYING and game.side == 1 and not _leaving:
		_show_turn()
		for command in Ai.choose(mission):
			await _play(game.apply(command, 1))
			if _leaving:
				break
	if game.winner != Match.PLAYING:
		await _wait(PAUSE * 2.0)
		_end_mission()
	elif not _leaving:
		busy = false
		chosen = game.active
		_show_turn()
		_checkpoint = {"state": game.to_state().duplicate(true), "dice": game.dice()}
		_show_options()
	if _leaving:
		_leaving = false
		instant = false
		Engine.time_scale = 1.0
		_go_to_title()


# Show what the chosen dino can do, or which dinos can still act.
func _show_options() -> void:
	for u in units:
		u.hint = ""
		u.spent = not u.fighter.ready
	_mark_selected()
	aiming = aiming and not busy and chosen != -1 and not game.is_spent(game.fighters[chosen], game.fighters[chosen].action())
	fight_button.disabled = busy or chosen == -1
	map_button.disabled = online == null and busy
	if chosen != -1 and not busy:
		var c := game.fighters[chosen]
		if _aimed_for != [chosen, c.hex, c.shot, c.struck]:
			_aimed_for = [chosen, c.hex, c.shot, c.struck]
			shooting = _prefers_shooting(c)
	_update_slots()
	if busy:
		board.highlight([])
		board.spotlight([])
		return
	_mark_turn()
	if chosen == -1:
		board.highlight([])
		status_label.text = "Your turn. Pick a dino (%d left to act)." % _yet_to_act().size()
		return
	var f := game.fighters[chosen]
	if aiming:
		_show_aim(f)
		return
	var foes: Array[Fighter] = []
	var in_range := []
	if not game.is_spent(f, "attack", shooting):
		foes = game.targets(f, f.hex, shooting)
		in_range = game.range_hexes(f, shooting)
	for foe in foes:
		units[foe.index].hint = "%d%%" % game.hit_chance(f, foe, f.hex, shooting)
	var reach := game.reachable(f).keys()
	var useful := []
	if not f.acted:
		useful = reach.filter(func(hex: Vector2i) -> bool: return game.interaction(f, hex) != "")
	# What it could eat, near or far.
	var meals := []
	if f.value("devour") > 0 and f.hp < f.max_hp and not f.acted:
		meals = terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return game.bodies(hex).any(func(o: Fighter) -> bool: return o.hex == hex))
	board.highlight([
		[meals, REACH_COLOR, 0.7, 0.84],
		[useful, OBJECTIVE_COLOR, 0.0, 0.8],
		[reach.filter(func(hex: Vector2i) -> bool: return not hex in useful), MOVE_COLOR, 0.0, 0.8],
		[in_range, RANGE_COLOR, 0.86, 0.96],
		[foes.map(func(foe: Fighter) -> Vector2i: return foe.hex), TARGET_COLOR, 0.0, 0.8],
	])
	var left := game.move_points(f)
	status_label.text = "%s: %s, %s." % [f.display_name, "no movement left" if left == 0 else "can move %d %s" % [left, "hex" if left == 1 else "hexes"],
			_attacks_left(f)]
	if shooting and not foes.is_empty() and game.is_crowded(f, f.hex):
		status_label.text += " An enemy right beside it spoils its aim."


# Put everyone on the rail, whoever is up first.
func _show_turn() -> void:
	rail.show_order(game.order().map(func(who: Array) -> Dictionary: return {"key": who, "name": _plate_name(who[0], who[1]), "color": _player_color(who[0], who[1])}))


func _plate_name(side: int, player: int) -> String:
	if mission != null and side == 1:
		return "Enemy"
	if online == null:
		return "You"
	if player == Fighter.ANYONE:
		return "Convoy"
	return _name_of(player) + (" (you)" if player == me else "")


# A player's colour is their side's, except that a co-op partner has their own.
func _player_color(side: int, player: int) -> Color:
	return Unit.PARTNER_COLOR if coop and side == 0 and not player in [me, Fighter.ANYONE] else Unit.side_color(side)


# Light up the dinos that can act now: the one picked, or all there are to pick from.
func _mark_turn() -> void:
	if phase != Phase.BATTLE or game.winner != Match.PLAYING:
		return
	var up: Array[Fighter] = []
	var picked := chosen if chosen != -1 else game.active
	if picked != -1:
		up = [game.fighters[picked]]
	elif mission == null or game.side == 0:
		up = game.fighters.filter(game.can_start)
	board.spotlight(up.map(func(f: Fighter) -> Vector2i: return f.hex), _player_color(game.side, game.player), picked == -1 and not up.is_empty())


# Which of its attacks the chosen dino still has.
func _attacks_left(f: Fighter) -> String:
	if "unarmed" in f.tags:
		return "it can't attack"
	var left := []
	if not f.shot and f.shot_range > 0:
		left.append("ranged")
	if not f.struck:
		left.append("melee")
	return "no attack left" if left.is_empty() else "%s %s left" % [" and ".join(left), "attack" if left.size() == 1 else "attacks"]


# Which attack to offer first: whichever would do more to somebody in reach, or ranged if
# there is nobody.
func _prefers_shooting(f: Fighter) -> bool:
	if f.shot_range == 0 or f.shot:
		return false
	if f.struck:
		return true
	var most := [-1.0, -1.0]
	for ranged: bool in [false, true]:
		for foe in game.targets(f, f.hex, ranged):
			most[int(ranged)] = maxf(most[int(ranged)], game.hit_chance(f, foe, f.hex, ranged) * f.damage(ranged) * game.felt_share(f, foe, ranged) / foe.toughness(f.vs(ranged)))
	return most[1] >= most[0]


func _pick_attack(ranged: bool) -> void:
	if busy or chosen == -1:
		return
	aiming = false
	shooting = ranged
	_show_options()


# Who the chosen dino's ability can be used on.
func _show_aim(f: Fighter) -> void:
	var found := game.ability_targets(f)
	for foe in found:
		units[foe.index].hint = "%d%%" % game.hit_chance(f, foe, game.pounce_hex(f, foe, f.hex)) if f.action() == "pounce" else "Blind"
	board.highlight([[found.map(func(foe: Fighter) -> Vector2i: return foe.hex), TARGET_COLOR, 0.0, 0.8]])
	status_label.text = "%s: click a target, or anywhere else to cancel." % Ability.TYPES[f.type_id]["name"]


func _show_reach(on: bool) -> void:
	if phase != Phase.BATTLE or busy or chosen == -1 or aiming or game.is_spent(game.fighters[chosen], game.fighters[chosen].action()):
		return
	_show_options()
	var f := game.fighters[chosen]
	if on and f.value("reach") > 0:
		board.highlight([[terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return Hex.distance(hex, f.hex) <= f.value("reach")), REACH_COLOR, 0.84, 0.96]])


func _on_ability_pressed() -> void:
	if busy or chosen == -1:
		return
	var f := game.fighters[chosen]
	if Ability.TYPES[f.type_id].has("aimed"):
		aiming = not aiming
		_show_options()
	else:
		_command({"type": f.action(), "unit": chosen})


func _update_ability_button(f: Fighter) -> void:
	if f == null or not Ability.TYPES.has(f.type_id):
		_fill_slot(ability_button, "Ability", "None" if f != null else "", false)
		return
	var title: String = Ability.TYPES[f.type_id]["name"]
	var tip := Ability.info(f.type_id, f.gear.has("implant"))
	if f.action() == "":
		_fill_slot(ability_button, title, ("Ready" if f.charging else "Used") if "charge" in f.tags else "Always on", false, tip)
		return
	var can := game.can_use_ability(f)
	var note := ""
	if f.rest > 0:
		note = "Next turn" if f.rest == 1 else "In %d turns" % f.rest
	elif game.is_spent(f, f.action()):
		note = "Attack used"
	elif not can:
		match f.action():
			"song":
				note = "Nobody needs it"
			"devour":
				note = "Not hurt" if f.hp >= f.max_hp else "No body near"
			_:
				note = "Nobody in reach"
	else:
		match f.action():
			"bristle":
				note = "Until next go"
			"devour":
				note = "Heals %d flesh" % roundi(minf(f.value("devour"), f.max_hp - f.hp))
			"song":
				note = "Helps %d" % game.singable(f, f.hex).size()
			_:
				note = "Click to cancel" if aiming else "Pick a target"
	_fill_slot(ability_button, title, note, can, tip, aiming)


# Say what the dino picked can do now, in the slots of the toolbar.
func _update_slots() -> void:
	slots.visible = phase == Phase.BATTLE
	if not slots.visible:
		return
	var f := _slot_fighter()
	var job := game.interaction(f, f.hex) if f != null and not f.acted else ""
	if job != "":
		_fill_slot(interact_button, job, "Uses its attacks", true, "", true)
	else:
		_fill_slot(interact_button, "Objective", "None here" if f != null else "", false,
				Objective.get_type(mission.objective)["how"] if mission != null else Skirmish.MODES[skirmish.mode]["how"] if skirmish != null else "")
	_update_bomb_button(f)
	_update_ability_button(f)
	_update_attack_buttons(f)


# The dino the slots are for: the one picked, or while something plays, this player's own that is
# doing it.
func _slot_fighter() -> Fighter:
	if chosen != -1:
		return game.fighters[chosen]
	return game.fighters[_acting] if busy and _acting != -1 and _is_mine(game.fighters[_acting]) else null


# `can` is whether it could be used, which nothing can while something is happening.
func _fill_slot(slot: Button, title: String, note: String, can: bool, tip := "", lit := false) -> void:
	slot.text = title if note == "" else "%s\n%s" % [title, note]
	slot.disabled = not can or busy or chosen == -1
	slot.theme_type_variation = Rig.SLOT_LIT if lit and not slot.disabled else Rig.SMALL
	slot.tooltip_text = tip


# Its two attacks. The one that clicking an enemy makes is lit.
func _update_attack_buttons(f: Fighter) -> void:
	for ranged: bool in [false, true]:
		var has := f != null and not "unarmed" in f.tags and (f.shot_range > 0 or not ranged)
		var used := has and game.is_spent(f, "attack", ranged)
		_fill_slot(ranged_button if ranged else melee_button, "Ranged" if ranged else "Melee",
				"" if f == null else "None" if not has else "Used" if used else "%d damage" % roundi(game.strength(f, f.hex, f.used, ranged)), has and not used,
				"It can make one ranged and one melee attack each time it acts.\nRanged attacks are %d%% less likely to hit with an enemy right beside it." % Match.CROWDED,
				ranged == shooting and not aiming)


func _update_bomb_button(f: Fighter) -> void:
	_kamikaze_asked = false
	if f == null or not f.gear.has("bomb"):
		_fill_slot(bomb_button, "Bomb", "None" if f != null else "", false)
		return
	var caught := game.in_blast(f, f.hex).size()
	_fill_slot(bomb_button, "Kamikaze" if game.is_kamikaze(f) else "Drop bomb",
			"Used" if not f.armed else "Attack used" if f.acted else "No enemy beside it" if caught == 0 else "%d damage to %d" % [roundi(f.bomb), caught],
			f.armed and not f.acted and caught > 0, Gear.bomb_info(f.gear["bomb"], f.tags))


# Losing a dino to a stray click would be harsh, so a kamikaze takes two.
func _on_bomb_pressed() -> void:
	if busy or chosen == -1:
		return
	var f := game.fighters[chosen]
	if game.is_kamikaze(f) and not _kamikaze_asked:
		_kamikaze_asked = true
		bomb_button.text = "Kamikaze\nPress again"
		status_label.text = "%s won't survive this. Press Kamikaze again to set off its bomb." % f.display_name
		return
	_command({"type": "bomb", "unit": chosen})


# Play back what happened in the rules.
func _play(events: Array) -> void:
	# All that come at once are announced together, but not those who are there from the start.
	var newcomers := events.filter(func(event: Dictionary) -> bool: return event["type"] == "arrived") if game.turn > 1 else []
	for event in events:
		if _leaving:
			return
		if event.has("unit") and event["type"] != "arrived":
			_acting = event["unit"]
			_update_slots()
		if event["type"] in ["moved", "attacked", "bombed", "bristled", "healed", "devoured", "pounced", "spat", "alert", "trampled", "shaken", "cowed", "burst"]:
			var f := units[event["unit"]].fighter
			if f.alive():
				board.spotlight([f.hex], _player_color(f.side, f.owner))
			await _bring_into_view(units[event["unit"]])
		match event["type"]:
			"turn":
				_update_ui()
			"moved":
				await _play_move(units[event["unit"]], event["path"])
			"attacked":
				await _play_attack(units[event["unit"]], units[event["target"]], event)
			"bombed":
				await _play_bomb(units[event["unit"]], event)
			"bristled":
				await _play_bristle(units[event["unit"]])
			"healed":
				await _play_heal(units[event["unit"]], event["healed"])
			"devoured":
				await _play_devour(units[event["unit"]], units[event["target"]], event["healed"][0][1])
			"pounced":
				await _play_pounce(units[event["unit"]], event["path"])
			"spat":
				await _play_spit(units[event["unit"]], units[event["target"]], event["caught"])
			"alert":
				status_label.text = "%s was waiting for that." % units[event["unit"]].fighter.display_name
				units[event["unit"]].float_text("Overwatch!", Rig.GOLD)
				Sound.play("alert")
				await _wait(PAUSE)
			"trampled":
				status_label.text = "%s tramples %s." % [units[event["unit"]].fighter.display_name, _list_names(event["hits"].map(func(hit: Array) -> int: return hit[0]))]
				await _play_hits(event["hits"])
			"shaken":
				status_label.text = "The ground shakes: %s slowed." % _list_names(event["caught"], true)
				if not instant:
					board.pulse(units[event["unit"]].figure.position, 1.5 * Hex.WIDTH, Color(1.0, 0.75, 0.3, 0.8))
				await _play_dread(event["caught"], "Slowed")
			"cowed":
				status_label.text = "%s roars over its kill: %s frightened." % [units[event["unit"]].fighter.display_name, _list_names(event["caught"], true)]
				Sound.roar(units[event["unit"]].fighter)
				await _play_dread(event["caught"], "Frightened")
			"burst":
				await _play_burst(units[event["unit"]], event["hits"])
			"withdrew":
				await _play_withdrawal(event)
			"arrived":
				_show_fighter(game.fighters[event["unit"]])
				if not newcomers.is_empty():
					arrival_plate.announce(newcomers.map(func(one: Dictionary) -> Fighter: return game.fighters[one["unit"]]))
					newcomers = []
				status_label.text = "Enemy reinforcements!"
				Sound.play("alert")
				await _wait(PAUSE)
			"news":
				status_label.text = event["text"]
				Sound.play("alert")
				if mission_view != null:
					mission_view.announce(event["text"], event["hex"])
					mission_view.refresh(units)
				await _wait(PAUSE * 2.0)
		if mission_view != null:
			mission_view.refresh(units)
			_update_ui()


# A player is out of an online battle.
func _play_withdrawal(event: Dictionary) -> void:
	status_label.text = "%s out of the battle. %s" % ["You are" if event["player"] == me else "%s is" % _name_of(event["player"]),
			"Their dinos leave the field." if event["heir"] == -1 else "You command their dinos now." if event["heir"] == me else "%s commands their dinos now." % _name_of(event["heir"])]
	for i in event["units"]:
		units[i].visible = false
		units[i].figure.visible = false
	for u in units:
		_name_owner(u)
	_update_ui()
	await _wait(PAUSE * 3.0)


func _play_move(u: Unit, path: Array) -> void:
	if not instant:
		u.figure.play("walk")
		_watch_on = true
		for i in path.size() - 1:
			var from := Hex.center(path[i])
			var to := Hex.center(path[i + 1])
			u.figure.face(to - from)
			var step := create_tween()
			step.tween_method(func(t: float) -> void:
				_place(u, from.lerp(to, t), lerpf(terrain.heights[path[i]], terrain.heights[path[i + 1]], t)), 0.0, 1.0, STEP_TIME)
			await step.finished
			Sound.step(u.fighter)
		_watch_on = false
		u.figure.play("idle")
	_place(u, Hex.center(path[-1]), terrain.heights[path[-1]])


func _play_attack(u: Unit, target: Unit, event: Dictionary) -> void:
	var aim := Hex.center(target.fighter.hex) - Hex.center(u.fighter.hex)
	u.figure.face(aim)
	status_label.text = "%s %s %s: needs %d or less, rolls %d. %s" % [u.fighter.display_name, "shoots at" if event["ranged"] else "strikes", target.fighter.display_name,
			event["chance"], event["roll"], "Hit for %d!" % roundi(event["damage"]) if event["hit"] else "Miss."]
	var shoots: bool = event["ranged"] and u.fighter.weapon != ""
	# Some guns gather power first, and kick as they let it go.
	var charge: float = Effects.SHOTS[u.fighter.weapon].get("charge", 0.0) if shoots else 0.0
	if charge > 0.0:
		Sound.launch(u.fighter)
		if not instant:
			board.effects.charge(u)
		await _wait(charge - u.figure.length_of("shoot") * 0.3)
	var clip := u.figure.play("shoot" if shoots else "attack")
	Sound.attack(u.fighter, event["ranged"])
	# When the blow lands; see the clip timings in docs/dino_asset_spec.md.
	await _wait(clip * (0.3 if shoots else 0.5) if clip > 0.0 else 0.15)
	if event["ranged"]:
		if charge == 0.0:
			Sound.launch(u.fighter)
		if not instant:
			await board.effects.shoot(u, target, event["hit"])
	Sound.blow(u.fighter, target.fighter, target.shown, event)
	if event["hit"]:
		_show_hurt(target, event["damage"], event["killed"], "  Stunned!" if event["stunned"] else "")
	else:
		target.refresh_health()
		target.float_text("Miss", Color.WHITE)
	if event["reflected"] > 0.0:
		_show_hurt(u, event["reflected"], event["fell"])
		Sound.play("hit_flesh", -3.0)
		status_label.text += " %s's spikes do %d back!" % [target.fighter.display_name, roundi(event["reflected"])]
	for hit in event["splash"]:
		_show_hurt(units[hit[0]], hit[1], hit[2])
	if not event["splash"].is_empty():
		status_label.text += " %d more %s hurt." % [event["splash"].size(), "is" if event["splash"].size() == 1 else "are"]
	for i in event["missed"]:
		units[i].float_text("Miss", Color.WHITE)
	await _bury([[target.fighter.index, 0.0, event["killed"]], [u.fighter.index, 0.0, event["fell"]]] + event["splash"])


func _play_bristle(u: Unit) -> void:
	status_label.text = "%s bristles. It is harder to hurt in melee, and melee attacks that miss will hurt the attacker." % u.fighter.display_name
	u.float_text("Bristle!", Rig.GOLD)
	Sound.roar(u.fighter)
	await _wait(maxf(u.figure.play("attack"), PAUSE))


# A Herdsong, or flesh coming back by itself.
func _play_heal(u: Unit, healed: Array) -> void:
	var sings := u.fighter.action() == "song"
	if sings:
		status_label.text = "%s sings, and heals %d %s." % [u.fighter.display_name, healed.size(), "friend" if healed.size() == 1 else "friends"]
		u.float_text("%s!" % Ability.TYPES[u.fighter.type_id]["name"], Rig.GOLD)
		Sound.roar(u.fighter, -1.0, 0.9)
		var clip := u.figure.play("shoot")
		if not instant:
			board.pulse(u.figure.position, (u.fighter.value("reach") + 0.5) * Hex.WIDTH, Color(0.35, 1.0, 0.5, 0.8))
		await _wait(maxf(clip * 0.5, PAUSE))
	for heal in healed:
		units[heal[0]].refresh_health()
		units[heal[0]].float_text("+%d" % roundi(heal[1]) if heal[1] > 0.0 else "Calmed", Color(0.4, 1.0, 0.5))
	await _wait(PAUSE)


# Eats until there is nothing left, bones and all.
func _play_devour(u: Unit, body: Unit, amount: float) -> void:
	status_label.text = "%s devours %s, and heals %d." % [u.fighter.display_name, body.fighter.display_name, roundi(amount)]
	u.figure.face(Hex.center(body.fighter.hex) - Hex.center(u.fighter.hex))
	u.float_text("Devour!", Rig.GOLD)
	for i in 1 if instant else 2:
		var clip := u.figure.play("attack")
		await _wait(clip * 0.5)
		Sound.play("bite", -2.0, 0.8)
		await _wait(maxf(clip * 0.5, PAUSE * 0.5))
	body.figure.visible = false
	u.refresh_health()
	u.float_text("+%d" % roundi(amount), Color(0.4, 1.0, 0.5))
	await _wait(PAUSE)


# A leap in an arc. The attack comes as an event of its own.
func _play_pounce(u: Unit, path: Array) -> void:
	status_label.text = "%s pounces!" % u.fighter.display_name
	var from := Hex.center(path[0])
	var to := Hex.center(path[1])
	u.figure.face(to - from)
	if not instant:
		Sound.play("miss", -4.0, 0.8)
		u.figure.play("walk")
		_watch_on = true
		var leap := create_tween()
		leap.tween_method(func(t: float) -> void:
			_place(u, from.lerp(to, t), lerpf(terrain.heights[path[0]], terrain.heights[path[1]], t) + sin(t * PI) * 6.0), 0.0, 1.0, 0.45)
		await leap.finished
		_watch_on = false
		u.figure.play("idle")
	_place(u, to, terrain.heights[path[1]])


func _play_spit(u: Unit, target: Unit, caught: Array) -> void:
	u.figure.face(Hex.center(target.fighter.hex) - Hex.center(u.fighter.hex))
	status_label.text = "%s spits in %s's eyes. It is %d%% less likely to hit on its next go." % [u.fighter.display_name, target.fighter.display_name, u.fighter.value("blind")]
	var clip := u.figure.play("attack")
	await _wait(clip * 0.5)
	Sound.play("spit", -3.0)
	if not instant:
		await board.effects.shoot(u, target, true, "acid")
	for i in caught:
		units[i].float_text("Blinded", Rig.RED)
		if not instant:
			units[i].figure.play("hit")
	await _wait(maxf(clip * 0.5, PAUSE))


func _play_bomb(u: Unit, event: Dictionary) -> void:
	var ground := u.figure.position
	status_label.text = "%s %s its bomb!" % [u.fighter.display_name, "sets off" if event["lost"] else "drops"]
	if event["lost"]:
		await _wait(u.figure.play("attack") * 0.3)
		u.refresh_health()
		u.visible = false
		u.figure.visible = false
		_bleed(u)
	elif not instant:
		await board.effects.drop_bomb(ground + Vector3(0, u.figure.lift, 0), ground)
	Sound.play("bomb", -5.0)
	board.effects.blast("kamikaze" if event["lost"] else "bomb", ground, 5.5 if event["lost"] else 5.0)
	for hit in event["hits"]:
		_show_hurt(units[hit[0]], hit[1], hit[2])
	await _bury(event["hits"])


# Damage that comes without an attack.
func _play_hits(hits: Array) -> void:
	if not hits.is_empty():
		Sound.play("hit_flesh", -3.0)
	for hit in hits:
		_show_hurt(units[hit[0]], hit[1], hit[2])
	await _bury(hits)


# Something bad comes over some dinos.
func _play_dread(caught: Array, word: String) -> void:
	for i in caught:
		units[i].float_text(word, Rig.RED)
	await _wait(PAUSE)


# An overclocked dino's reactor goes up after it has died.
func _play_burst(u: Unit, hits: Array) -> void:
	status_label.text = "%s's reactor explodes!" % u.fighter.display_name
	u.figure.visible = false
	Sound.play("bomb", -5.0)
	board.effects.blast("kamikaze", u.figure.position, 5.0)
	for hit in hits:
		_show_hurt(units[hit[0]], hit[1], hit[2])
	await _bury(hits)


# "Raptor", or "Raptor and Compy are" with a verb on the end.
func _list_names(indexes: Array, verb := false) -> String:
	var names := indexes.map(func(i: int) -> String: return units[i].fighter.display_name)
	var text: String = names[0] if names.size() == 1 else "%s and %s" % [", ".join(names.slice(0, -1)), names[-1]]
	return text if not verb else text + (" is" if names.size() == 1 else " are")


# Leave a pool of blood where a dino died.
func _bleed(u: Unit, time := BLEED_TIME) -> void:
	if u.fighter.type_id != "convoy":
		board.bleed(u.fighter.hex, clampf(u.figure.radius * 3.6, 2.8, 4.4), 0.0 if instant else time)


func _show_hurt(u: Unit, damage: float, killed: bool, extra := "") -> void:
	u.refresh_health()
	if killed:
		_bleed(u)
	u.float_text("-%d%s" % [roundi(damage), extra], Color(1.0, 0.4, 0.3))
	if not instant:
		u.figure.flash()
		u.figure.play("death" if killed else "hit")
		if killed and u.fighter.type_id == "convoy":
			board.effects.blast("kamikaze", u.figure.position, 5.5)


# Let some hits sink in, then leave only the bones of the dead, which stay for the battle.
# Each is [index, damage, killed].
func _bury(hits: Array) -> void:
	var dead := hits.filter(func(hit: Array) -> bool: return hit[2])
	await _wait(PAUSE + (0.0 if dead.is_empty() else 1.0))
	for hit in dead:
		units[hit[0]].visible = false
		units[hit[0]].figure.leave_bones(0.0 if instant else Figure.SINK_TIME)


# The session frees itself on closing, a moment before the battle finds out.
func _tell(message: Dictionary) -> void:
	if is_instance_valid(online):
		online.send(message)


func _leave() -> void:
	if is_instance_valid(online):
		online.leave()


func _on_session_started(session: NetSession) -> void:
	session.received.connect(_receive)
	session.status_changed.connect(func(text: String) -> void:
		if online != null:
			_say(text))
	# Left in the queue like a message, so that it can't interrupt an animation.
	session.closed.connect(func(_reason: String) -> void: _receive({"type": "closed"}))


# Messages can arrive while earlier ones are still being animated, so take them in turn.
func _receive(message: Dictionary) -> void:
	if message.has("left"):
		time_left = message["left"]
	_inbox.append(message)
	if _reading:
		return
	_reading = true
	while not _inbox.is_empty():
		var next: Dictionary = _inbox.pop_front()
		if not await _handle(next) and online != null:
			# Not a message the real game would send.
			_leave()
	_reading = false


# Returns false if the message makes no sense.
func _handle(message: Dictionary) -> bool:
	match message["type"]:
		"lobby":
			return _on_lobby(message)
		"setup":
			return _on_setup(message)
		"start":
			return _on_start(message)
		"run":
			return await _on_run(message)
		"mission":
			return _on_mission(message)
		"begin":
			return _on_begin(message)
		"update":
			return await _on_update(message)
		"over":
			return _on_over(message)
		"notice":
			_on_notice(message["code"], message["player"])
		"closed":
			_leave_online()
	return true


# Whether a message about some players makes sense: their names, their teams and which is this one.
static func _are_players(message: Dictionary) -> bool:
	var count: int = message["names"].size()
	return count >= 1 and count <= Match.MAX_PLAYERS and message["names"].all(func(n: Variant) -> bool: return n is String) \
			and message["teams"].size() == count and message["teams"].all(func(n: Variant) -> bool: return n is int and n >= 0 and n < Match.MAX_PLAYERS) \
			and message["you"] >= 0 and message["you"] < count and message["budget"] >= HostGame.MIN_GOLD and message["budget"] <= HostGame.MAX_GOLD \
			and Skirmish.MODES.has(message["mode"])


# Gathering for a battle, or back there from one.
func _on_lobby(message: Dictionary) -> bool:
	if not _are_players(message) or not is_instance_valid(lobby.session):
		return false
	if online != null:
		_leave_online()
	message["names"] = message["names"].map(func(n: String) -> String: return Wire.clean_name(n))
	message["note"] = message["note"].left(60)
	lobby.show_party(message)
	return true


# Choose an army on the host's map.
func _on_setup(message: Dictionary) -> bool:
	var names: Array = message["names"]
	if not _are_players(message) or names.size() < 2 or message["teams"].min() == message["teams"].max() \
			or not Biome.TYPES.has(message["biome"]):
		return false
	# Coming back after a dropped connection: keep the army chosen so far.
	var same_map: bool = online != null and phase in [Phase.PREP, Phase.WAITING] and terrain.to_bytes() == message["terrain"]
	if not same_map and not terrain.load_bytes(message["terrain"], names.size(), true) \
			or not Skirmish.is_setup(message["mode"], message["teams"], message["sites"], terrain):
		return false
	# Coming from the title. A returning guest keeps what is on the board.
	if online == null:
		_clear_mission()
		screen.hide()
	online = lobby.session
	me = message["you"]
	teams = message["teams"]
	my_side = teams[me]
	my_seat = HostGame.seats(teams)[me]
	player_names = names.map(func(n: String) -> String: return Wire.clean_name(n))
	_time_limit = message["seconds"]
	lobby.hide()
	phase = Phase.PREP
	busy = false
	_budget = message["budget"]
	if not same_map:
		gold = _budget
		selected = {}
		roster.clear()
		wave.clear()
		board.highlight([])
		terrain.biome = message["biome"]
		var seats := HostGame.seats(teams)
		board.build(terrain, range(seats.size()).map(func(seat: int) -> int: return teams[seats.find(seat)]))
		if terrain.players > 2:
			board.view_from(terrain.home(my_seat))
		_set_up_mode(message["mode"], message["sites"])
		_sync_units()
	var place := ("on the left" if my_seat == 0 else "on the right") if terrain.players == 2 else "at the bottom"
	status_label.text = "You are %s, %s. %s Choose and place your dinos, then press Ready." % [Unit.SIDE_NAMES[my_side].to_lower(), place, Skirmish.MODES[skirmish.mode]["goal"]]
	_update_ui()
	return true


# Start the rules of an online battle afresh, and show what it is about on the board.
func _set_up_mode(mode: String, sites: Array) -> void:
	skirmish = Skirmish.new(terrain, mode, teams, sites)
	if mission_view != null:
		mission_view.queue_free()
		mission_view = null
	if not sites.is_empty():
		var view := SkirmishView.new()
		view.show_mode(skirmish, board, my_side)
		mission_view = view


# All the armies are chosen, or a guest is coming back to a battle.
func _on_start(message: Dictionary) -> bool:
	var armies: Array = message["armies"]
	if online == null or coop or skirmish == null or armies.size() != teams.size():
		return false
	var seats := HostGame.seats(teams)
	for player in armies.size():
		if Match.check_army(armies[player], seats[player], terrain, _budget, skirmish.obstacles) != "":
			return false
	_clear_units()
	_set_up_mode(skirmish.mode, skirmish.sites)
	game = skirmish
	for player in armies.size():
		for entry in armies[player]:
			var f := Fighter.new(entry, teams[player])
			f.owner = player
			_show_fighter(f)
			game.add(f)
	return _begin_at(message)


# Take up a battle from a state the host sent.
func _begin_at(message: Dictionary) -> bool:
	if not game.load_state(message["state"]):
		return false
	# Reinforcements that have already arrived.
	for i in range(units.size(), game.fighters.size()):
		_show_fighter(game.fighters[i])
	for u in units:
		_name_owner(u)
		_place(u, Hex.center(u.fighter.hex), terrain.heights[u.fighter.hex])
		u.refresh_health()
		u.visible = u.fighter.alive()
		if not u.visible:
			u.figure.leave_bones(0.0)
			u.figure.visible = u.figure.visible and not u.fighter.eaten
	board.clear_blood()
	for u in units:
		if not u.visible:
			_bleed(u, 0.0)
	phase = Phase.BATTLE
	_seq = message["seq"]
	_was_mine = false
	_acting = -1
	_update_ui()
	if mission_view != null:
		mission_view.refresh(units)
	_take_turn()
	return true


# How a co-op campaign stands.
func _on_run(message: Dictionary) -> bool:
	var names: Array = message["names"]
	var picks: Array = message["picks"]
	var data: Dictionary = message["data"]
	if (online != null and not coop) or names.size() != 2 or not names.all(func(n: Variant) -> bool: return n is String) \
			or picks.size() != 2 or not picks.all(func(n: Variant) -> bool: return n is int) \
			or message["ready"].size() != 2 or not message["ready"].all(func(b: Variant) -> bool: return b is bool) \
			or not message["stage"] in CoopGame.STAGES or not WorldAtlas.WORLDS.has(message["world"]) \
			or not (message["result"].is_empty() or Campaign.is_result(message["result"])):
		return false
	var now := Campaign.from_data(data)
	if now == null and message["stage"] != "army" or now != null and now.players != 2:
		return false
	if online == null:
		_clear_mission()
	online = lobby.session
	coop = true
	me = 0 if online.is_host else 1
	my_side = 0
	my_seat = 0
	_time_limit = 0
	player_names = names.map(func(n: String) -> String: return Wire.clean_name(n))
	lobby.hide()
	run = now
	if run != null:
		run.me = me
		# The host's game keeps the save.
		run.saves = false
		var kind: String = run.stop()["kind"] if run.state == Campaign.AT else ""
		if (message["stage"] == "shop") != (kind in ["ranch", "tech"]) or (message["stage"] == "event") != (kind == "event") or (message["stage"] in ["deploy", "battle"]) != (kind in ["fight", "boss"]):
			return false
	# The board comes with the next message.
	if message["stage"] in ["deploy", "battle"]:
		return true
	if phase == Phase.BATTLE:
		await _wait(PAUSE * 2.0)
	if phase != Phase.MAP:
		_clear_mission()
		phase = Phase.MAP
	screen.show_shared(run, message, me, player_names)
	return true


# A co-op fight to deploy for, or to come back to.
func _on_mission(message: Dictionary) -> bool:
	if not coop or run == null or run.state != Campaign.AT or not run.stop()["kind"] in ["fight", "boss"] or not terrain.load_bytes(message["terrain"]):
		return false
	_clear_mission()
	_open_mission(0)
	screen.story.introduce_boss(run)
	return true


func _on_begin(message: Dictionary) -> bool:
	var hexes: Array = message["hexes"]
	if not coop or mission == null or not phase in [Phase.PREP, Phase.WAITING] or hexes.size() != roster.size() \
			or not hexes.all(func(hex: Variant) -> bool: return hex is Vector2i and terrain.cells.has(hex)):
		return false
	drag_index = -1
	selected = {}
	for i in roster.size():
		roster[i]["hex"] = hexes[i]
	_sync_units()
	game = mission
	for u in units:
		game.add(u.fighter)
	return _begin_at(message)


func _on_update(message: Dictionary) -> bool:
	if online == null or phase != Phase.BATTLE or not game.load_state(message["state"]) \
			or not Wire.valid_events(message["events"], terrain, game.fighters.size()):
		return false
	_seq = message["seq"]
	busy = true
	chosen = -1
	_show_options()
	await _play(message["events"])
	_take_turn()
	return true


# Let this player act if it is their turn.
func _take_turn() -> void:
	busy = game.winner != Match.PLAYING or game.side != my_side or not game.player in [me, Fighter.ANYONE]
	chosen = -1 if busy else game.active
	if not busy and chosen == -1:
		Sound.play("turn")
		if not _was_mine and not instant:
			turn_plate.drop("Your turn", "%d left to act" % _yet_to_act().size(), _player_color(my_side, me))
	_was_mine = not busy
	_show_turn()
	_show_options()
	if busy:
		_mark_turn()
		status_label.text = "The enemy's turn." if coop and game.side == 1 else "%s's turn." % _name_of(game.player)
		if _is_watching():
			status_label.text += " You are out of the battle, but can stay and watch."
			map_button.text = "Leave"


func _on_over(message: Dictionary) -> bool:
	if online == null or coop or phase != Phase.BATTLE or message["winner"] != Match.DRAW and not message["winner"] in teams:
		return false
	phase = Phase.OVER
	if message["winner"] != Match.DRAW:
		Sound.play("win" if message["winner"] == my_side else "lose")
	busy = true
	chosen = -1
	_show_options()
	var them: String = _others()
	if message["winner"] == Match.DRAW:
		status_label.text = "Out of turns. It's a draw." if game.turn == Match.MAX_TURNS else "Nobody is left standing. It's a draw."
	elif player_names.size() > 2:
		status_label.text = "%s! %s won the battle." % (["Victory", "You" if teams.count(my_side) == 1 else "Your team"] if message["winner"] == my_side else ["Defeat", _side_name(message["winner"])])
	elif message["winner"] == my_side:
		var reasons := {"resign": "%s resigned. " % them, "time": "%s ran out of time. " % them, "left": "%s didn't come back. " % them}
		status_label.text = "%sYou win!" % reasons.get(message["reason"], "")
	else:
		var reasons := {"resign": "You resigned. ", "time": "You ran out of time. ", "left": "You were away too long. "}
		status_label.text = "%s%s wins." % [reasons.get(message["reason"], ""), them]
	_update_ui()
	if message["winner"] == my_side:
		_show_win(message["reason"])
	return true


func _show_win(reason: String) -> void:
	var them := _others()
	var about := "You won the battle." if teams.count(my_side) == 1 else "Your team won the battle."
	if player_names.size() == 2:
		about = {"resign": "%s resigned.", "time": "%s ran out of time.", "left": "%s didn't come back."}.get(reason, "You beat %s.") % them
	var own := game.fighters.filter(func(f: Fighter) -> bool: return f.side == my_side)
	var standing := own.filter(func(f: Fighter) -> bool: return f.alive()).size()
	win_screen.open(my_side, about, "%d of your %d dinos %s still standing." % [standing, own.size(), "is" if standing == 1 else "are"], status_label.text)


# Show some news wherever the player is looking.
func _say(text: String) -> void:
	status_label.text = text
	screen.set_notice(text)


func _on_notice(code: String, about: int) -> void:
	var them := _name_of(about)
	match code:
		"ready":
			if phase == Phase.PREP or phase == Phase.WAITING and player_names.size() > 2:
				status_label.text = "%s is ready." % them
		"retreat":
			status_label.text = "%s wants to retreat, which counts as a defeat. To agree, press Retreat twice." % them
		"rematch":
			status_label.text = "%s wants a rematch." % them
		"left":
			if phase == Phase.OVER:
				_say("%s left." % them)
		"dropped":
			_say("%s lost connection. Waiting for them to return..." % them)
		"returned":
			# Once the battle is over, leave the result showing.
			if phase != Phase.OVER:
				_say("%s is back." % them)
			if phase == Phase.BATTLE:
				_take_turn()
		"bad_army":
			phase = Phase.PREP
			_update_ui()
			status_label.text = "The host didn't accept that army."


func _leave_online() -> void:
	if online == null:
		return
	online = null
	coop = false
	run = null
	my_side = 0
	my_seat = 0
	me = 0
	busy = false
	_go_to_title()
	if _skip_lobby:
		_skip_lobby = false
		lobby.hide()


# --- The Escape menu

func _on_menu_toggled(on: bool) -> void:
	_drop()
	# An online game can't wait: the other player is still in it.
	var connected := is_instance_valid(lobby.session) and not lobby.session.is_queued_for_deletion()
	get_tree().paused = on and not connected
	if not on:
		return
	var solo := _solo_run()
	var note := ""
	var risk := ""
	if solo != null:
		note = "Leaving saves your run too."
	elif coop:
		note = "The game goes on while this is open. The host's game saves itself at every stop."
		risk = "Leaving ends the game for both of you. The host can carry on from the last stop later."
	elif online != null:
		note = "The game goes on while this is open."
		if phase != Phase.OVER:
			risk = "Leaving ends the battle for both of you." if player_names.size() == 2 else "You are hosting, so leaving ends the battle for everyone." if online.is_host \
					else "You can't come back once you leave. A team mate gets your dinos, if you have one."
	menu.offer(solo != null, online != null or lobby.visible or not screen.at_title, note, risk)


# The run that is saved on this PC and being played, or null.
func _solo_run() -> Campaign:
	if online != null or screen.at_title:
		return null
	var now := screen.run if phase == Phase.MAP else run
	return now if now != null and not now.won and not now.lost else null


# Save the run, with the battle if one is being fought: from the player's last decision, if
# something is still playing.
func _save() -> bool:
	if phase == Phase.BATTLE and not _checkpoint.is_empty():
		return run.save_fight(_checkpoint["state"], _checkpoint["dice"])
	return _solo_run().save()


func _exit_to_menu() -> void:
	# Better to stay than to lose the run.
	if _solo_run() != null and _solo_run().saves and not _save():
		menu.say("It couldn't be saved, so you are still here. Is the disk full?")
		return
	menu.toggle()
	if is_instance_valid(lobby.session) and not lobby.session.is_queued_for_deletion():
		_skip_lobby = online != null
		lobby.session.leave()
		if not _skip_lobby:
			lobby.hide()
	elif lobby.visible:
		lobby.hide()
	elif phase == Phase.BATTLE and busy:
		# Let what is playing finish first, quickly.
		_leaving = true
		instant = true
		Engine.time_scale = 10.0
	else:
		_go_to_title()


func _exit_to_desktop() -> void:
	if _solo_run() != null and _solo_run().saves and not _save():
		menu.say("It couldn't be saved, so you are still here. Is the disk full?")
		return
	if is_instance_valid(lobby.session) and not lobby.session.is_queued_for_deletion():
		# Give the goodbye time to go out.
		lobby.session.leave()
		await get_tree().create_timer(0.3).timeout
	get_tree().quit()


func _process(delta: float) -> void:
	_pan_with_keys(delta)
	_follow(delta)
	time_left = maxf(time_left - delta, 0.0)
	_update_stat_card()
	_update_hit_card()
	_fit_status()
	if phase == Phase.BATTLE:
		Sound.fight(mission.objective if mission != null else "")
	elif phase == Phase.OVER:
		Sound.music("title")
	rail.visible = phase == Phase.BATTLE and not rail.plates.is_empty()
	stage_label.visible = not rail.visible
	rail.left = time_left
	rail.limit = _time_limit if online != null else 0
	if turn_plate.visible and (phase != Phase.BATTLE or busy):
		turn_plate.lift()
	if arrival_plate.visible:
		arrival_plate.place(turn_plate.visible)
	if win_screen.visible:
		if phase == Phase.OVER and online != null:
			win_screen.refresh(status_label.text, not fight_button.disabled)
		else:
			win_screen.hide()


func _wait(seconds: float) -> void:
	if not instant:
		await get_tree().create_timer(seconds, false).timeout


# The solo battle is over: see who fell, and go back to the campaign.
func _end_mission() -> void:
	var fallen := []
	for i in roster.size():
		if not game.fighters[i].alive():
			fallen.append(i)
	var result := run.finish_fight(game.winner == 0, fallen, mission.wrecks())
	Sound.play("win" if game.winner == 0 else "lose")
	_clear_mission()
	phase = Phase.MAP
	screen.show_result(result)


func _clear_mission() -> void:
	_clear_units()
	arrival_plate.dismiss()
	board.highlight([])
	if mission_view != null:
		mission_view.queue_free()
	mission_view = null
	skirmish = null
	mission = null
	roster.clear()
	wave.clear()
	selected = {}
	chosen = -1
	inspected = -1
	_acting = -1
	_shopping = true
	_naming = false
	busy = false


func _go_to_title() -> void:
	_clear_mission()
	phase = Phase.MAP
	screen.show_title()


func _update_ui() -> void:
	_resign_asked = false
	if online == null or coop:
		info_label.text = "" if mission == null else "%s, %s" % [Objective.get_type(mission.objective)["name"], run.land()["name"]]
		progress_label.text = mission.progress() if mission != null and phase == Phase.BATTLE else ""
	else:
		var sides := {}
		for side: int in teams:
			sides[side] = Unit.SIDE_NAMES[side]
		info_label.text = "%s vs %s" % player_names if player_names.size() == 2 else "Free for all" if sides.size() == teams.size() else " vs ".join(sides.values())
		if skirmish != null and skirmish.mode != Skirmish.DEATHMATCH:
			info_label.text = "%s, %s" % [Skirmish.MODES[skirmish.mode]["name"], info_label.text]
		progress_label.text = "Gold %d" % gold if phase == Phase.PREP else skirmish.progress(my_side) if skirmish != null and phase == Phase.BATTLE else ""
	progress_label.visible = progress_label.text != ""
	turn_label.visible = phase == Phase.BATTLE
	turn_label.text = "Turn %d of %d" % [game.turn, Match.MAX_TURNS if mission == null else mission.turn_limit] if phase == Phase.BATTLE else ""
	stage_label.text = {Phase.PREP: "Choose your army" if _buying() else "Place your dinos", Phase.WAITING: "Waiting", Phase.OVER: "The battle is over"}.get(phase, "")
	for id in army_buttons:
		if _buying() and army_buttons[id].icon == null:
			army_buttons[id].icon = screen.portraits.texture(id)
		army_buttons[id].disabled = phase != Phase.PREP or gold < Catalog.cost(id)
	_update_slots()
	map_button.visible = online != null or phase == Phase.BATTLE
	fight_button.disabled = phase == Phase.WAITING or phase == Phase.BATTLE and (busy or chosen == -1)
	if online == null:
		fight_button.text = "End activation" if phase == Phase.BATTLE else "Fight!"
		map_button.text = "Retreat"
		map_button.disabled = busy
	elif phase != Phase.MAP:
		fight_button.text = {Phase.PREP: "Ready", Phase.WAITING: "Ready", Phase.BATTLE: "End activation", Phase.OVER: "Rematch"}[phase]
		map_button.text = "Leave" if phase != Phase.BATTLE or _is_watching() else "Retreat" if coop else "Resign"
		map_button.disabled = false
	board.show_zones(phase == Phase.PREP)
	_update_gear_panel()


# Whether an army for an online battle is being chosen.
func _buying() -> bool:
	return online != null and not coop and phase in [Phase.PREP, Phase.WAITING]


# Show the stats of the dino picked, or being looked at.
func _update_stat_card() -> void:
	var u: Unit = null
	if phase == Phase.BATTLE:
		# While something plays, whoever is doing it. The one being looked at comes first.
		for i: int in [_acting if busy else -1, chosen, inspected]:
			if i != -1 and units[i].fighter.alive():
				u = units[i]
	elif phase == Phase.PREP and not (_buying() and _shopping):
		for other in units:
			if other.selected:
				u = other
	var whose := ""
	if u != null:
		whose = "%s's" % u.player if u.player != "" else "Enemy" if u.fighter.side != my_side else "Yours"
	stat_card.show_unit(u, whose, 762.0 if phase == Phase.BATTLE else StatCard.BASE if _buying() else 1094.0,
			"" if u == null or phase != Phase.PREP or not _buying() else "now" if _naming else "can")
	keys_help.visible = u == null and not army_bar.visible


func _update_gear_panel() -> void:
	# Campaign dinos are fitted out in shops instead; the stat card lists what they wear.
	gear_box.visible = phase == Phase.PREP and _buying() and not _shopping and not selected.is_empty()
	army_bar.visible = _buying() and not gear_box.visible
	if phase == Phase.BATTLE:
		_mark_selected()
		return
	var entries := roster + wave
	for i in units.size():
		units[i].selected = phase == Phase.PREP and is_same(entries[i], selected)
	if not gear_box.visible:
		return
	var gear: Dictionary = selected["gear"]
	for item in gear_buttons:
		var info: Dictionary = Gear.ITEMS[item]
		var tier: int = gear.get(item, 0)
		var text: String = info["name"]
		if item == "implant":
			text = Gear.title(item, 1, selected["id"])
		elif tier > 0:
			text += " " + Gear.NUMERALS[tier]
		elif Gear.is_weapon(item):
			text += " (vs %s)" % info["good_vs"]
		if tier == Gear.max_tier(item):
			text += " MAX"
		else:
			text += "%s  %dg" % ["  > " + Gear.NUMERALS[tier + 1] if tier > 0 else "", Gear.next_cost(gear, item)]
		var b: Button = gear_buttons[item]
		b.text = text
		b.disabled = not _can_fit(item)
		if item == "bomb":
			b.tooltip_text = Gear.bomb_info(mini(tier + 1, Gear.MAX_TIER), Catalog.tags(selected["id"]))
		elif item == "implant":
			b.tooltip_text = Ability.gain(selected["id"])
		b.modulate = Color(0.5, 1.0, 1.0) if tier > 0 else Color.WHITE


# Put a box for a new name on the card of a dino in an online army, or take it away.
func _rename(on: bool) -> void:
	_naming = on


func _on_renamed(text: String) -> void:
	_naming = false
	if selected.is_empty() or phase != Phase.PREP:
		return
	if text != "" and Fighter.clean_name(text) == Catalog.get_type(selected["id"])["name"]:
		text = ""
	Fighter.rename(selected, text)
	_sync_units()
	_update_ui()