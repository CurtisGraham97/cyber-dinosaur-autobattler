extends RefCounted
const NIGHT := {"top": "0a1030", "mid": "1b2a5e", "low": "3d4f8c", "cloud": "4a5c9a", "orb": "e8f0ff", "stars": .9, "clouds": .35, "ambient": "5a6cb0", "fill": .55, "sun_color": "a9c4ff", "sun_power": .9, "fog": "31427c"}
const DAWN := {"top": "4a5a9a", "mid": "e08a78", "low": "ffcf8a", "cloud": "ffb49a", "orb": "fff4d0", "clouds": .55, "ambient": "9a90c8", "fill": .6, "sun_color": "ffcf94", "sun_power": 1.7, "fog": "f0b08a", "rim": "8aa0ff", "rim_power": .5}
const DUSK := {"top": "2c2458", "mid": "a8446a", "low": "ff9a4e", "cloud": "e8687a", "orb": "ffe9b0", "clouds": .55, "ambient": "7a6cb0", "fill": .55, "sun_color": "ffa860", "sun_power": 1.6, "fog": "c06a62", "rim": "6a7cff", "rim_power": .5}
const DAY := {"top": "2a6cc0", "mid": "6cb4ea", "low": "cfeaf5", "cloud": "ffffff", "orb": "fffbe6", "clouds": .5, "ambient": "a8b8ea", "fill": .65, "sun_color": "fff0d0", "sun_power": 1.6, "fog": "b4d6ec"}

func names() -> Array:
	return get_method_list().map(func(m): return m["name"]).filter(func(n): return n.begins_with("s_")).map(func(n): return n.substr(2))

func build(name: String, k: Kit) -> void:
	call("s_" + name, k)

func _sky(base: Dictionary, more := {}) -> Dictionary:
	return base.merged(more, true)

func _barn(k: Kit, at: Vector3, yaw: float) -> void:
	var g := k.group(at, yaw)
	var red := k.paint(["6b2a26", "8a3a30", "a34c3a"], .7, Vector3(1, .2, 1))
	var dark := k.wood(true)
	var trim := k.paint(["cfc0a0", "e6dabd"], .8)
	# Walls, open at the front (+x side).
	k.box(Vector3(13, 6, .3), Vector3(-6.5, 3, -5), red, Vector3.ZERO, g)
	k.box(Vector3(13, 6, .3), Vector3(-6.5, 3, 5), red, Vector3.ZERO, g)
	k.box(Vector3(.3, 9, 10), Vector3(-13, 3, 0), dark, Vector3.ZERO, g)
	for s in [-1, 1]:
		k.box(Vector3(.3, 6, 2.6), Vector3(0, 3, s * 3.8), red, Vector3.ZERO, g)
		k.box(Vector3(.36, 6, .3), Vector3(.05, 3, s * 2.55), trim, Vector3.ZERO, g)
		k.box(Vector3(.36, 6, .3), Vector3(.05, 3, s * 5), trim, Vector3.ZERO, g)
		# Doors, one hanging off.
		var door := Node3D.new()
		door.position = Vector3(.2, 0, s * 2.6)
		door.rotation_degrees = Vector3(0, s * -70 if s == 1 else 105, 0 if s == 1 else 9)
		g.add_child(door)
		k.box(Vector3(.15, 4.6, 2.4), Vector3(0, 2.3, -s * 1.2), red, Vector3.ZERO, door)
		k.box(Vector3(.2, .25, 2.4), Vector3(.03, .3, -s * 1.2), trim, Vector3.ZERO, door)
		k.box(Vector3(.2, .25, 2.4), Vector3(.03, 4.3, -s * 1.2), trim, Vector3.ZERO, door)
		k.box(Vector3(.2, .22, 4.5), Vector3(.03, 2.3, -s * 1.2), trim, Vector3(s * 59, 0, 0), door)
		# Roof: two slopes each side.
		k.box(Vector3(14.6, .3, 4.0), Vector3(-6.5, 7.3, s * 4.3), dark, Vector3(s * 58, 0, 0), g)
		k.box(Vector3(14.6, .3, 3.6), Vector3(-6.5, 9.45, s * 1.6), dark, Vector3(s * 27, 0, 0), g)
	k.box(Vector3(.3, 1.6, 5.2), Vector3(0, 5.4, 0), red, Vector3.ZERO, g)
	k.box(Vector3(.3, 2.6, 7.4), Vector3(0, 7.3, 0), red, Vector3.ZERO, g)
	k.box(Vector3(.3, 1.4, 4.0), Vector3(0, 9.1, 0), red, Vector3.ZERO, g)
	k.box(Vector3(.36, 1.7, 1.7), Vector3(.08, 7.4, 0), dark, Vector3.ZERO, g)

