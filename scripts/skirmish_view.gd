class_name SkirmishView
extends MissionView
# Shows what an online battle's game mode is about: uplinks, nests with their eggs, or reactors,
# in the colours of the sides they belong to.

const NEST := Color(0.35, 0.25, 0.16)

var _game: Skirmish
var _my_side := 0
var _eggs: Array[Node3D] = []


func show_mode(game: Skirmish, board: Board, my_side: int) -> void:
	_game = game
	_board = board
	_my_side = my_side
	board.add_child(self)
	for i in game.sites.size():
		var prop := Node3D.new()
		prop.position = board.hex_top(game.sites[i])
		add_child(prop)
		_props.append(prop)
		var color := _side_color(game.owners[i])
		var glow := _glow(color)
		_glows.append(glow)
		match game.mode:
			"uplink":
				_add_uplink(prop, glow)
			"sabotage":
				_add_reactor(prop)
				add_child(board.rings([game.sites[i]], Color(color, 0.9), 0.8, 0.98, 0.12))
			"egg":
				_part(prop, _cylinder(2.2, 1.8, 0.7), 0.35, _solid(NEST))
				_part(prop, _cylinder(1.7, 1.7, 0.1), 0.72, glow)
				var egg := _make_egg(_glow(color))
				add_child(egg)
				_eggs.append(egg)
				var home := game.terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return Hex.distance(hex, game.sites[i]) <= Skirmish.HOME_RADIUS)
				add_child(board.rings(home, Color(color, 0.6), 0.76, 0.86, 0.12))
		_labels.append(_label(prop, 8.0))
	refresh([])


func refresh(units: Array[Unit]) -> void:
	for i in _props.size():
		var owner := _game.owners[i]
		match _game.mode:
			"uplink":
				var holder := _game.holders[i]
				_glows[i].albedo_color = Color(_side_color(holder), 0.25)
				_glows[i].transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				_labels[i].text = "Uplink" if holder == Skirmish.NOBODY else _whose(holder)
				_labels[i].modulate = _side_color(holder)
			"sabotage":
				_props[i].get_child(0).visible = not _game.blown[i]
				_props[i].get_child(1).visible = _game.blown[i]
				_labels[i].text = "Destroyed" if _game.blown[i] else "%s reactor" % _whose(owner)
				if _game.fuses[i] > 0:
					_labels[i].text = "Charge: blows %s turn" % ("this" if _game.fuses[i] == 1 else "next")
				_labels[i].modulate = _side_color(owner)
			"egg":
				var home := _game.carriers[i] == -1 and _game.eggs[i] == _game.sites[i] and not _game.lost[i]
				_labels[i].text = "%s egg" % _whose(owner) if home else "%s nest" % _whose(owner)
				_labels[i].modulate = _side_color(owner)
				_eggs[i].visible = not _game.lost[i]
				_place_egg(_eggs[i], _game.carriers[i], _game.eggs[i], units)
				if home:
					_eggs[i].position.y += 0.6


func _is_reactor(hex: Vector2i) -> bool:
	return _game.mode == "sabotage" and hex in _game.sites and _game.blown[_game.sites.find(hex)]


func _whose(side: int) -> String:
	return "Your" if side == _my_side and _game.mode != "uplink" else "Yours" if side == _my_side else Skirmish.side_name(side)


static func _side_color(side: int) -> Color:
	return Color(0.8, 0.8, 0.9) if side == Skirmish.NOBODY else Unit.side_color(side)
