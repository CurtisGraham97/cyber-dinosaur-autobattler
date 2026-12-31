class_name BotMission
extends Mission
# A mission the computer can also play as side 0, for tests and for judging difficulty. It
# goes for objectives but doesn't plan ahead, so a person should do better.


func goals(f: Fighter) -> Array:
	if f.side == 1:
		return super(f)
	if f == convoy:
		return terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return hex.x >= EXIT_COL)
	match objective:
		"defend":
			return _around(sites[0])
		"demolition":
			var near := []
			for i in sites.size():
				if not planted[i]:
					near.append_array(_around(sites[i]))
			return near
		"rescue":
			if carrier == null:
				return _around(egg)
			if f == carrier:
				return terrain.cells.keys().filter(func(hex: Vector2i) -> bool: return hex.x <= HOME_COL)
			return []
	return super(f)


# The commands for one activation of side 0.
func bot_choose() -> Array[Dictionary]:
	if active != -1:
		return Ai.choose(self)
	var out: Array[Dictionary] = []
	for f in living(0):
		if not can_start(f):
			continue
		# Work the objective, run the egg home and drive the convoy before fighting.
		var spots := reachable(f)
		spots[f.hex] = 0
		for hex in spots:
			if interaction(f, hex) != "":
				out = Ai._commands(f, hex)
				out.append({"type": "interact", "unit": f.index})
				return out
		if f == carrier or f == convoy:
			var hexes := goals(f)
			out = Ai._commands(f, advance(f, func(hex: Vector2i) -> bool: return hex in hexes))
			out.append({"type": "end", "unit": f.index})
			return out
	return Ai.choose(self)


# Play the whole battle. Returns the number of commands given, or -1 if it got stuck.
func play_out() -> int:
	start()
	var count := 0
	while winner == PLAYING:
		var acted := false
		for command in bot_choose() if side == 0 else Ai.choose(self):
			acted = not apply(command, side).is_empty() or acted or command["type"] == "end"
			count += 1
			if winner != PLAYING:
				break
		if not acted or count > 5000:
			return -1
	return count
