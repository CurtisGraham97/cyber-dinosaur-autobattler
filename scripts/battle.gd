class_name Battle
extends Node2D

enum Phase { PREP, BATTLE, OVER }

const SHOP_SIZE := 3
const ROSTER_SIZE := 12
const TIMEOUT := 60.0

var player_slots: Array[Vector2] = []
var enemy_slots: Array[Vector2] = []
var roster: Array = []
var offers: Array = []
var units: Array[Unit] = []

var phase := Phase.PREP
var round_num := 1
var gold := 10
var lives := 3
var battle_time := 0.0

var info_label: Label
var status_label: Label
var offer_buttons: Array[Button] = []
var reroll_button: Button
var fight_button: Button


func _ready() -> void:
	randomize()
	for row in 4:
		for col in 3:
			player_slots.append(Vector2(140 + col * 80, 180 + row * 120))
			enemy_slots.append(Vector2(980 + col * 80, 180 + row * 120))
	roster.resize(ROSTER_SIZE)
	roster.fill("")
	_build_ui()
	_start_prep()


func _build_ui() -> void:
	var ui := CanvasLayer.new()
	add_child(ui)

	info_label = Label.new()
	info_label.position = Vector2(20, 12)
	info_label.add_theme_font_size_override("font_size", 22)
	ui.add_child(info_label)

	status_label = Label.new()
	status_label.position = Vector2(20, 50)
	ui.add_child(status_label)

	var bar := HBoxContainer.new()
	bar.position = Vector2(20, 630)
	bar.add_theme_constant_override("separation", 12)
	ui.add_child(bar)

	for i in SHOP_SIZE:
		var b := Button.new()
		b.custom_minimum_size = Vector2(220, 56)
		b.pressed.connect(_buy.bind(i))
		bar.add_child(b)
		offer_buttons.append(b)

	reroll_button = Button.new()
	reroll_button.custom_minimum_size = Vector2(160, 56)
	reroll_button.text = "Reroll (1g)"
	reroll_button.pressed.connect(_reroll)
	bar.add_child(reroll_button)

	fight_button = Button.new()
	fight_button.custom_minimum_size = Vector2(160, 56)
	fight_button.pressed.connect(_on_fight_pressed)
	bar.add_child(fight_button)


func _draw() -> void:
	draw_rect(Rect2(0, 0, 1280, 720), Color(0.04, 0.04, 0.09))
	draw_line(Vector2(640, 0), Vector2(640, 720), Color(0.2, 0.8, 1.0, 0.3), 2.0)
	for p in player_slots:
		draw_rect(Rect2(p - Vector2(34, 34), Vector2(68, 68)), Color(0.2, 0.8, 1.0, 0.35), false, 2.0)
	for p in enemy_slots:
		draw_rect(Rect2(p - Vector2(34, 34), Vector2(68, 68)), Color(1.0, 0.3, 0.3, 0.3), false, 2.0)


func _unhandled_input(event: InputEvent) -> void:
	if phase != Phase.PREP:
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var mouse := get_local_mouse_position()
		for i in player_slots.size():
			if roster[i] != "" and player_slots[i].distance_to(mouse) < 40.0:
				gold += Catalog.cost(roster[i])
				roster[i] = ""
				_start_prep()
				return


func _process(delta: float) -> void:
	if phase != Phase.BATTLE:
		return
	battle_time += delta
	for u in units.duplicate():
		if not u.is_queued_for_deletion():
			_act(u, delta)
	_check_end()


func _start_prep() -> void:
	phase = Phase.PREP
	fight_button.text = "Fight!"
	_sync_player_units()
	_refresh_offers()
	if status_label.text == "":
		status_label.text = "Buy units, click a deployed unit to sell it, then Fight!"
	_update_ui()
	queue_redraw()


func _refresh_offers() -> void:
	offers.clear()
	for i in SHOP_SIZE:
		offers.append(Catalog.random_type())


func _sync_player_units() -> void:
	_clear_units()
	for i in roster.size():
		if roster[i] != "":
			_spawn_unit(roster[i], 0, player_slots[i], 1.0)


func _spawn_enemies() -> void:
	var count := mini(2 + round_num, 8)
	var order: Array = range(enemy_slots.size())
	order.shuffle()
	var power := 1.0 + 0.15 * (round_num - 1)
	for k in count:
		_spawn_unit(Catalog.random_type(), 1, enemy_slots[order[k]], power)


func _spawn_unit(id: String, side: int, pos: Vector2, power: float) -> void:
	var u := Unit.new()
	u.setup(id, side, power)
	u.position = pos
	add_child(u)
	units.append(u)


func _clear_units() -> void:
	for u in units:
		u.queue_free()
	units.clear()


func _buy(i: int) -> void:
	if phase != Phase.PREP or offers[i] == "":
		return
	var id: String = offers[i]
	if gold < Catalog.cost(id):
		status_label.text = "Not enough gold."
		return
	var slot := roster.find("")
	if slot == -1:
		status_label.text = "Roster full. Click a unit to sell it."
		return
	gold -= Catalog.cost(id)
	roster[slot] = id
	offers[i] = ""
	_start_prep()


func _reroll() -> void:
	if phase != Phase.PREP:
		return
	if gold < 1:
		status_label.text = "Not enough gold to reroll."
		return
	gold -= 1
	_refresh_offers()
	_update_ui()


func _on_fight_pressed() -> void:
	if phase == Phase.OVER:
		_restart()
		return
	if phase != Phase.PREP:
		return
	if roster.count("") == roster.size():
		status_label.text = "Deploy at least one unit first."
		return
	phase = Phase.BATTLE
	battle_time = 0.0
	_spawn_enemies()
	status_label.text = "Fight!"
	_update_ui()


func _act(u: Unit, delta: float) -> void:
	var target := _nearest_enemy(u)
	if target == null:
		return
	if u.position.distance_to(target.position) > u.attack_range:
		u.position = u.position.move_toward(target.position, u.speed * delta)
		return
	u.cooldown -= delta
	if u.cooldown <= 0.0:
		u.cooldown = u.interval
		_hit(target, u.attack)


func _nearest_enemy(u: Unit) -> Unit:
	var best: Unit = null
	var best_d := INF
	for o in units:
		if o.side == u.side or o.is_queued_for_deletion():
			continue
		var d := u.position.distance_squared_to(o.position)
		if d < best_d:
			best_d = d
			best = o
	return best


func _hit(target: Unit, amount: float) -> void:
	if target.take_damage(amount):
		units.erase(target)
		target.queue_free()


func _check_end() -> void:
	var players := units.filter(func(u: Unit) -> bool: return u.side == 0).size()
	var enemies := units.filter(func(u: Unit) -> bool: return u.side == 1).size()
	if players == 0:
		_end_round(false)
	elif enemies == 0:
		_end_round(true)
	elif battle_time > TIMEOUT:
		status_label.text = "Stalemate."
		_end_round(false)


func _end_round(won: bool) -> void:
	_clear_units()
	if won:
		var reward := 4 + round_num
		gold += reward
		round_num += 1
		status_label.text = "Victory! +%d gold." % reward
		_start_prep()
	else:
		lives -= 1
		if lives <= 0:
			phase = Phase.OVER
			status_label.text = "Game over. Press Restart to play again."
			_update_ui()
			return
		status_label.text = "Defeat. Lives left: %d." % lives
		_start_prep()


func _restart() -> void:
	round_num = 1
	gold = 10
	lives = 3
	roster.fill("")
	status_label.text = ""
	_start_prep()


func _update_ui() -> void:
	info_label.text = "Round %d    Gold %d    Lives %d" % [round_num, gold, lives]
	for i in SHOP_SIZE:
		var id: String = offers[i]
		offer_buttons[i].disabled = id == "" or phase != Phase.PREP
		offer_buttons[i].text = "Sold" if id == "" else "%s (%dg)" % [Catalog.get_type(id)["name"], Catalog.cost(id)]
	reroll_button.disabled = phase != Phase.PREP
	fight_button.disabled = phase == Phase.BATTLE
	fight_button.text = "Restart" if phase == Phase.OVER else "Fight!"
