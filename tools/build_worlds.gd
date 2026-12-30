extends SceneTree
# Makes assets/world/<world>.res: lays out each continent's stops along its route, then
# grows land around them with noise, so that no stop is ever at sea.
#
#   godot --headless --path . --script tools/build_worlds.gd -- <world>

const PIXELS := 3.0  # Per map unit.
const ROWS := 8  # The last is the boss.
# The route is laid out through this many rows of places, and the stops are spread along it.
const ANCHORS := 5
const LANES := 3
const SPACING := Vector2(14.0, 12.0)  # Between anchors, and between lanes.
const JITTER := 2.4
const STOP_JITTER := 1.1
# Rows spread wider or narrower than each other by up to this much.
const TAPER := 0.22
# Peninsulas and bays: how many of each a continent gets.
const LOBES := 5
const BAYS := 3
const PROVINCES := 9
const MIN_AREA := 1.2  # Smaller specks of land are dropped, in square map units.
# How rough coasts are, how far land reaches past the outer stops, how much ground each
# stop makes for itself, and the width of straits between continents.
const STYLES := {
	"whole": {"rough": 0.8, "reach": Vector2(30, 18), "stop": 5.4, "strait": 0.12, "scale": 17.0},
	"joined": {"rough": 0.7, "reach": Vector2(42, 30), "stop": 5.6, "strait": 0.0, "scale": 20.0},
	"islands": {"rough": 1.5, "reach": Vector2(34, 21), "stop": 3.5, "strait": 0.2, "scale": 9.0},
}

var _rng := RandomNumberGenerator.new()


func _init() -> void:
	var id: String = OS.get_cmdline_user_args()[0]
	var world: Dictionary = WorldAtlas.WORLDS[id]
	var style: Dictionary = STYLES[world["style"]]
	_rng.seed = world["seed"]
	var noise := FastNoiseLite.new()
	noise.seed = world["seed"]
	noise.frequency = 1.0 / style["scale"]
	noise.fractal_octaves = 4
	var shapes := WorldShapes.new()
	# Continent -> [centre, radius, height] for each lobe and bay.
	var bumps := []
	var routes := []
	for info in world["continents"]:
		routes.append(_lay_out(info))
		shapes.stops.append(_spread(routes[-1], info))
		bumps.append(_make_bumps(info, style))

	var count: int = world["continents"].size()
	var size := Vector2i(WorldAtlas.BOUNDS.size * PIXELS)
	var lands: Array[BitMap] = []
	var province_maps := []
	var seeds := []
	for i in count:
		lands.append(_blank(size))
		province_maps.append([])
		seeds.append([])
		for k in PROVINCES:
			province_maps[i].append(_blank(size))
			seeds[i].append(routes[i][k % ANCHORS][k % routes[i][k % ANCHORS].size()] + Vector2(_rng.randf_range(-9, 9), _rng.randf_range(-9, 9)))
	for x in size.x:
		for y in size.y:
			var at := WorldAtlas.BOUNDS.position + (Vector2(x, y) + Vector2(0.5, 0.5)) / PIXELS
			# Bend the coast on a large scale, so it does not follow the ellipses.
			var bend := Vector2(noise.get_noise_2d(at.x * 0.45 - 500, at.y * 0.45), noise.get_noise_2d(at.x * 0.45, at.y * 0.45 - 500)) * 22.0
			var best := -1
			var most := 0.0
			var second := -1.0
			# Keep land off the edge of the map.
			var rim := WorldAtlas.BOUNDS.grow(-7.0)
			var over := at.distance_to(at.clamp(rim.position, rim.end)) * 0.25
			for i in count:
				var info: Dictionary = world["continents"][i]
				var height := _height(at, at + bend, info, shapes.stops[i], bumps[i], style) - over
				if height > most:
					second = most
					most = height
					best = i
				elif height > second:
					second = height
			if best == -1:
				continue
			# Rough coasts, but never at a stop, where `most` is over 1.
			var level: float = most + noise.get_noise_2dv(at) * style["rough"] * clampf(1.6 - most, 0.0, 1.0)
			if level < 0.42 or (second > 0.0 and most - second < style["strait"]):
				continue
			lands[best].set_bit(x, y, true)
			var warped := at + Vector2(noise.get_noise_2d(at.x + 300, at.y), noise.get_noise_2d(at.x, at.y + 300)) * 9.0
			var nearest := 0
			for k in PROVINCES:
				if warped.distance_squared_to(seeds[best][k]) < warped.distance_squared_to(seeds[best][nearest]):
					nearest = k
			province_maps[best][nearest].set_bit(x, y, true)

	for i in count:
		shapes.land.append(_trace(lands[i]))
		var provinces := []
		for map in province_maps[i]:
			provinces.append_array(_trace(map))
		shapes.provinces.append(provinces)
		var view := Rect2(shapes.stops[i][0][0], Vector2.ZERO)
		for row in shapes.stops[i]:
			for place in row:
				view = view.expand(place)
				if not shapes.land[i].any(func(shape: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(place, shape)):
					print("AT SEA: ", world["continents"][i]["name"], place)
		shapes.views.append(view.grow(9.0))
		print(world["continents"][i]["name"], ": ", shapes.land[i].size(), " pieces, ", provinces.size(), " provinces")
	print("Saved: ", error_string(ResourceSaver.save(shapes, "res://assets/world/%s.res" % id, ResourceSaver.FLAG_COMPRESS)))
	quit()


# Rows of places along the route, which runs through the middle of the continent.
func _lay_out(info: Dictionary) -> Array:
	var along := Vector2.from_angle(deg_to_rad(info["heading"]))
	# Lanes run left to right or top to bottom, whichever way the route goes.
	var across := along.orthogonal()
	if across.x + across.y < 0.0:
		across = -across
	var rows := []
	for r in ANCHORS:
		var row := []
		var spread := _rng.randf_range(1.0 - TAPER, 1.0 + TAPER * 0.7)
		var bend: float = info["bend"] * sin(PI * r / (ANCHORS - 1)) - info["bend"] * 0.5
		for lane in (1 if r == ANCHORS - 1 else LANES):
			var side := 0.0 if r == ANCHORS - 1 else lane - 1.0
			row.append(info["at"] + along * (r - 2) * SPACING.x + across * (side * SPACING.y * spread + bend)
					+ Vector2(_rng.randf_range(-JITTER, JITTER), _rng.randf_range(-JITTER, JITTER)))
		rows.append(row)
	return rows


# The stops along a route. They have their own dice, so changing them leaves the coasts alone.
func _spread(route: Array, info: Dictionary) -> Array:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(info["name"])
	var ahead := Vector2.from_angle(deg_to_rad(info["heading"])) * SPACING.x
	var rows := []
	for r in ROWS - 1:
		var t := float(r) * (ANCHORS - 1) / (ROWS - 1)
		var from: Array = route[int(t)]
		# The lanes only meet at the boss itself.
		var to: Array = route[int(t) + 1] if int(t) + 1 < ANCHORS - 1 else from.map(func(at: Vector2) -> Vector2: return at + ahead)
		rows.append(range(LANES).map(func(lane: int) -> Vector2:
			return from[lane].lerp(to[lane], t - int(t)) + Vector2(dice.randf_range(-STOP_JITTER, STOP_JITTER), dice.randf_range(-STOP_JITTER, STOP_JITTER))))
	rows.append(route[-1])
	return rows


func _reach(info: Dictionary, style: Dictionary) -> Vector2:
	var reach: Vector2 = style["reach"]
	return Vector2(reach.y, reach.x) if absf(cos(deg_to_rad(info["heading"]))) < 0.5 else reach


func _make_bumps(info: Dictionary, style: Dictionary) -> Array:
	var bumps := []
	for k in LOBES + BAYS:
		var way := Vector2.from_angle(_rng.randf() * TAU)
		bumps.append([info["at"] + way * _reach(info, style) * _rng.randf_range(0.85, 1.15), _rng.randf_range(7.0, 12.0), 0.9 if k < LOBES else -0.9])
	return bumps


# 0 or less is far out at sea; over 1 is firmly inland. `bent` is `at` moved for the coast.
func _height(at: Vector2, bent: Vector2, info: Dictionary, stops: Array, bumps: Array, style: Dictionary) -> float:
	var height: float = 1.25 - ((bent - info["at"]) / _reach(info, style)).length()
	for bump in bumps:
		height += bump[2] * maxf(1.0 - bent.distance_to(bump[0]) / bump[1], 0.0)
	if height < -0.6:
		return -1.0
	if style["rough"] > 1.0:
		# Islands: mostly shallow water between the stops.
		height = minf(height, 0.12)
	for row in stops:
		for place in row:
			height = maxf(height, 2.0 - at.distance_to(place) / style["stop"])
	return height


func _blank(size: Vector2i) -> BitMap:
	var map := BitMap.new()
	map.create(size)
	return map


func _trace(map: BitMap) -> Array:
	var out := []
	for shape in map.opaque_to_polygons(Rect2i(Vector2i.ZERO, map.get_size()), 0.9):
		var points := PackedVector2Array()
		var area := 0.0
		for i in shape.size():
			points.append(WorldAtlas.BOUNDS.position + shape[i] / PIXELS)
			area += shape[i].cross(shape[(i + 1) % shape.size()])
		if absf(area) / 2.0 / (PIXELS * PIXELS) >= MIN_AREA and not Geometry2D.triangulate_polygon(points).is_empty():
			out.append(points)
	return out
