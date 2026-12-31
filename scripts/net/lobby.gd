class_name Lobby
extends ColorRect
# The screen for hosting or joining an online game. It covers the game until everyone is in,
# and comes back with the reason if a game ends early. Players of a battle gather in its room,
# where they are put into teams or left to fight for themselves.

signal session_started(session: NetSession)

# The teams there are to pick from. Free for all has one for each player.
const TEAMS := 3
# How long a player gets for each dino in a battle, in seconds.
const TIMERS := {"30 sec": 30, "60 sec": 60, "2 min": 120, "No limit": 0}
const HIDDEN_CODE := "****-****-****-****-****-****"

var session: NetSession

var _portraits := Portraits.new()
# The choices, and what replaces them once a game is being set up.
var _menu := Control.new()
var _room := Control.new()
var _message := Label.new()
var _name := LineEdit.new()
var _back_button: Button
var _continue_button: Button
var _saved_label: Label
var _seconds := 60
# What each player gets for an army in a battle.
var _gold := HostGame.GOLD
var _code_entry := LineEdit.new()
var _code_row := VBoxContainer.new()
var _code_label: Label
var _status: Label
var _answer_row := HBoxContainer.new()
# Who is in the room, and what the host can set. Only for battles.
var _party := VBoxContainer.new()
var _people := VBoxContainer.new()
var _mode_row := HBoxContainer.new()
var _mode_buttons: Array[Button] = []
# One for each of Skirmish.MODES, in order.
var _game_buttons: Array[Button] = []
var _terms: Label
var _start_button: Button


func _ready() -> void:
	color = Rig.DARK
	theme = Rig.theme()
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(_portraits)
	var top := Rig.header(self)
	Rig.heading(top, "Play with friends", 36)
	Rig.space(top)
	_name.placeholder_text = "Your name"
	_name.max_length = Wire.MAX_NAME
	_name.custom_minimum_size = Vector2(240, 44)
	top.add_child(_name)
	_back_button = Rig.button(top, "Back", hide)
	_back_button.custom_minimum_size.x = 130
	for child: Control in top.get_children():
		child.size_flags_vertical = SIZE_SHRINK_CENTER
	_message.add_theme_color_override("font_color", Rig.GOLD)
	_message.position = Vector2(20, 80)
	add_child(_message)
	for part in [_menu, _room]:
		part.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		part.mouse_filter = MOUSE_FILTER_IGNORE
		add_child(part)
	_build_menu()
	_build_room()
	hide()


func _build_menu() -> void:
	var coop := Rig.plate(_menu, Rect2(20, 112, 610, 564), 24.0)
	coop.add_theme_constant_override("separation", 10)
	Rig.heading(coop, "Co-op campaign", 46)
	Rig.wrapped(coop, "Two players on one side. You share the route, the lives and the upgrades.", 16)
	var pair := Rig.screen(coop, _portraits.dino_texture({"id": "trex", "gear": {"rockets": 3, "armour": 2, "shield": 2}}, Vector2i(640, 340)), 200)
	pair.size_flags_vertical = SIZE_EXPAND_FILL
	_continue_button = Rig.button(coop, "Host your saved campaign", func() -> void: _host_coop(Campaign.load_save(Campaign.COOP_SAVE)), true, false, 24)
	_continue_button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_continue_button.custom_minimum_size.y = 62
	_saved_label = Rig.heading(_continue_button, "", 18, Rig.DARK_TEXT)
	_saved_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_saved_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_saved_label.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	_saved_label.offset_right = -18
	Rig.button(coop, "Host a new campaign", _host_coop, false, false, 22).custom_minimum_size.y = 52

	var duel := Rig.plate(_menu, Rect2(650, 112, 610, 326), 18.0)
	duel.add_theme_constant_override("separation", 8)
	var sides := HBoxContainer.new()
	duel.add_child(sides)
	var title := VBoxContainer.new()
	title.add_theme_constant_override("separation", -6)
	sides.add_child(title)
	Rig.heading(title, "Battle", 46)
	Rig.label(title, "2 to 6 players, in teams or not", 14, Rig.SOFT)
	Rig.space(sides)
	Rig.picture(sides, _portraits.dino_texture({"id": "ankylo", "gear": {"laser": 2, "armour": 3}}), Vector2(150, 66))
	Rig.heading(sides, "VS", 34, Rig.GOLD).size_flags_vertical = SIZE_SHRINK_CENTER
	# Facing the other one.
	Rig.picture(sides, _portraits.dino_texture({"id": "spino", "gear": {}}), Vector2(150, 66)).flip_h = true
	Rig.space(duel)
	var purse := HBoxContainer.new()
	purse.add_theme_constant_override("separation", 14)
	duel.add_child(purse)
	Rig.label(purse, "Gold for each army", 14, Rig.SOFT)
	var slider := HSlider.new()
	slider.min_value = HostGame.MIN_GOLD
	slider.max_value = HostGame.MAX_GOLD
	slider.step = HostGame.GOLD_STEP
	slider.value = _gold
	slider.size_flags_horizontal = SIZE_EXPAND_FILL
	slider.size_flags_vertical = SIZE_SHRINK_CENTER
	purse.add_child(slider)
	var amount := Rig.heading(purse, str(_gold), 26, Rig.GOLD)
	amount.custom_minimum_size.x = 58
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	slider.value_changed.connect(func(value: float) -> void:
		_gold = int(value)
		amount.text = str(_gold))
	Rig.label(duel, "Time to act with each dino", 14, Rig.SOFT)
	var times := HBoxContainer.new()
	times.add_theme_constant_override("separation", 8)
	duel.add_child(times)
	var group := ButtonGroup.new()
	for text in TIMERS:
		var time := Rig.button(times, text, func() -> void: _seconds = TIMERS[text], false, false, 18)
		time.theme_type_variation = Rig.SEGMENT
		time.toggle_mode = true
		time.button_group = group
		time.button_pressed = TIMERS[text] == _seconds
		time.size_flags_horizontal = SIZE_EXPAND_FILL
	Rig.button(duel, "Host a battle", _host, true, false, 22)

	var join := Rig.plate(_menu, Rect2(650, 450, 610, 224), 18.0)
	join.add_theme_constant_override("separation", 8)
	Rig.heading(join, "Join a friend", 40)
	Rig.wrapped(join, "Enter the join code from your friend. It has 24 letters and numbers.", 15)
	_code_entry.placeholder_text = "Join code"
	_code_entry.custom_minimum_size.y = 44
	join.add_child(_code_entry)
	Rig.button(join, "Join", _join, true, false, 22)


func _build_room() -> void:
	var parts := HBoxContainer.new()
	parts.add_theme_constant_override("separation", 34)
	Rig.plate(_room, Rect2(120, 100, 1040, 590), 30.0).add_child(parts)
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 440
	column.size_flags_horizontal = SIZE_EXPAND_FILL
	parts.add_child(column)
	column.add_theme_constant_override("separation", 14)
	_status = Rig.heading(column, "", 30)
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Rig.stripes(column, Rect2(0, 0, 0, 14))
	column.add_child(_code_row)
	_code_row.add_theme_constant_override("separation", 10)
	Rig.label(_code_row, "Send this join code to your friends, and nobody else.", 15, Rig.SOFT)
	_code_label = Rig.heading(Rig.tray(_code_row, 12.0, Rig.SCREEN), "", 26, Rig.CYAN)
	_code_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var code_buttons := HBoxContainer.new()
	_code_row.add_child(code_buttons)
	Rig.button(code_buttons, "Show", _toggle_code).size_flags_horizontal = SIZE_EXPAND_FILL
	Rig.button(code_buttons, "Copy", func() -> void: DisplayServer.clipboard_set(session.code)).size_flags_horizontal = SIZE_EXPAND_FILL
	Rig.space(column)
	column.add_child(_answer_row)
	Rig.button(_answer_row, "Let them in", _answer.bind(true), true).size_flags_horizontal = SIZE_EXPAND_FILL
	Rig.button(_answer_row, "Decline", _answer.bind(false)).size_flags_horizontal = SIZE_EXPAND_FILL
	_start_button = Rig.button(column, "Start the battle", func() -> void: session.start_battle(), true, false, 24)
	_start_button.custom_minimum_size.y = 56
	Rig.button(column, "Leave", func() -> void: session.leave())

	_party.custom_minimum_size.x = 500
	_party.add_theme_constant_override("separation", 12)
	parts.add_child(_party)
	Rig.heading(_party, "Game mode", 30)
	var games := HBoxContainer.new()
	games.add_theme_constant_override("separation", 6)
	_party.add_child(games)
	var kinds := ButtonGroup.new()
	for id: String in Skirmish.MODES:
		var pick := Rig.button(games, Skirmish.MODES[id]["name"], func() -> void: session.set_mode(id), false, false, 17)
		pick.theme_type_variation = Rig.SEGMENT
		pick.toggle_mode = true
		pick.button_group = kinds
		pick.size_flags_horizontal = SIZE_EXPAND_FILL
		_game_buttons.append(pick)
	_mode_row.add_theme_constant_override("separation", 8)
	_party.add_child(_mode_row)
	var title := Rig.heading(_mode_row, "Players", 30)
	title.custom_minimum_size.x = 120
	title.size_flags_vertical = SIZE_SHRINK_CENTER
	var group := ButtonGroup.new()
	for text: String in ["Free for all", "Teams"]:
		var mode := Rig.button(_mode_row, text, func() -> void: session.set_ffa(text == "Free for all"), false, false, 20)
		mode.theme_type_variation = Rig.SEGMENT
		mode.toggle_mode = true
		mode.button_group = group
		mode.size_flags_horizontal = SIZE_EXPAND_FILL
		_mode_buttons.append(mode)
	_people.add_theme_constant_override("separation", 8)
	_party.add_child(_people)
	Rig.space(_party)
	_terms = Rig.wrapped(_party, "", 14)


# Show who is here and how they are split up. `now` is a "lobby" message, already checked.
func show_party(now: Dictionary) -> void:
	_show_room(true)
	show()
	_party.show()
	var hosting: bool = session.is_host
	var count: int = now["names"].size()
	for i in 2:
		_mode_buttons[i].set_pressed_no_signal(now["ffa"] == (i == 0))
		_mode_buttons[i].disabled = not hosting and not _mode_buttons[i].button_pressed
	for i in _game_buttons.size():
		_game_buttons[i].set_pressed_no_signal(Skirmish.MODES.keys()[i] == now["mode"])
		_game_buttons[i].disabled = not hosting and not _game_buttons[i].button_pressed
	for row in _people.get_children():
		row.queue_free()
	for i in count:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		row.custom_minimum_size.y = 38
		_people.add_child(row)
		var team: int = i if now["ffa"] else now["teams"][i]
		var who := Rig.heading(row, now["names"][i], 24, Unit.side_color(team).lightened(0.25))
		who.size_flags_horizontal = SIZE_EXPAND_FILL
		who.clip_text = true
		var tags := (["host"] if i == 0 else []) + (["you"] if i == now["you"] else [])
		if not tags.is_empty():
			Rig.label(row, ", ".join(tags), 14, Rig.SOFT).size_flags_vertical = SIZE_SHRINK_CENTER
		if now["ffa"]:
			continue
		for k in TEAMS:
			var pick := Rig.button(row, Unit.SIDE_NAMES[k], func() -> void: session.pick_team(i, k), false, not hosting and i != now["you"] and k != team, 16)
			pick.theme_type_variation = Rig.SEGMENT
			pick.toggle_mode = true
			pick.set_pressed_no_signal(k == team)
			pick.custom_minimum_size.x = 74
			pick.add_theme_color_override("font_color", Unit.side_color(k).lightened(0.3))
			# It stays as it is until the host says so.
			pick.toggled.connect(func(_on: bool) -> void: pick.set_pressed_no_signal(k == team))
	_terms.text = "%s %s Each army gets up to %d gold and %d dinos. %s" % [Skirmish.MODES[now["mode"]]["goal"], "Everyone fights everyone." if now["ffa"] else "Team mates take turns to act.",
			now["budget"], Match.army_limit(maxi(count, 2)), "No time limit." if now["seconds"] == 0 else "%d seconds for each dino." % now["seconds"]]
	_start_button.visible = hosting
	var problem := session.start_problem() if hosting else "Waiting for the host to start the battle."
	_start_button.disabled = problem != ""
	# Someone asking to join comes first.
	if not _answer_row.visible:
		_status.text = now["note"] if now["note"] != "" else problem if problem != "" else "%d players are ready to go." % count


func open(message := "") -> void:
	_message.text = message
	var saved := Campaign.load_save(Campaign.COOP_SAVE)
	_continue_button.visible = saved != null
	if saved != null:
		_saved_label.text = "%s, %d lives" % [saved.land()["name"], saved.lives]
	_show_room(false)
	show()


func _show_room(on: bool) -> void:
	_room.visible = on
	_menu.visible = not on
	_name.visible = not on
	_back_button.visible = not on
	_party.hide()
	_start_button.hide()


func _host() -> void:
	if _begin():
		session.host(_name.text, _seconds, _gold)
		_show_code()


func _host_coop(saved: Campaign = null) -> void:
	if _begin():
		session.host_coop(_name.text, saved)
		_show_code()


func _show_code() -> void:
	_code_label.text = HIDDEN_CODE
	_code_row.show()


func _join() -> void:
	if SecureLink.parse_code(_code_entry.text).is_empty():
		open("That isn't a complete join code. It has 24 letters and numbers.")
	elif _begin():
		session.join(_name.text, _code_entry.text)
		_code_row.hide()


func _begin() -> bool:
	if NetSession.relay_url() == "":
		open("Online play isn't set up yet. See relay/README.md.")
		return false
	session = NetSession.new()
	add_child(session)
	session.status_changed.connect(_set_status)
	session.asked.connect(func(guest_name: String) -> void:
		if guest_name != "":
			_set_status("%s wants to join." % guest_name)
			_answer_row.show()
		elif _answer_row.visible:
			_set_status(""))
	session.closed.connect(func(reason: String) -> void: open(reason))
	_message.text = ""
	_show_room(true)
	_answer_row.hide()
	session_started.emit(session)
	return true


func _answer(accept: bool) -> void:
	_set_status("")
	session.answer(accept)


func _set_status(text: String) -> void:
	_status.text = text
	_answer_row.hide()


func _toggle_code() -> void:
	_code_label.text = session.code if _code_label.text == HIDDEN_CODE else HIDDEN_CODE
