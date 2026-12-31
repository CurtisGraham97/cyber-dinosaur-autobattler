extends SceneTree
# Makes assets/world/<world>.res. The continents are cut out of one another as if they had
# drifted apart: every point belongs to the plate whose land reaches it most strongly, and the
# line between two plates is torn by noise. Both coasts follow that line, so they fit together
# like jigsaw pieces, with a strait of uneven width between them. Stops are laid out first, and
# there is always land around them and the paths between them.
#
#   godot --headless --path . --script tools/build_worlds.gd -- <world>

const DETAIL := 2.5  # Samples per map unit.
const ROWS := 8  # The last is the boss.
# The route is laid out through this many rows of places, and the stops are spread along it.
const ANCHORS := 5
const LANES := 3
const SPACING := Vector2(14.0, 12.0)  # Between anchors, and between lanes.
const JITTER := 2.0
const STOP_JITTER := 1.0
const APART := 7.3  # Stops closer than this are pushed away from each other.
# Rows are this much narrower or wider than each other.
const TAPER := Vector2(0.76, 1.14)
const PROVINCES := 9
const MIN_AREA := 0.8  # Smaller specks of land are dropped, in square map units.
const MIN_LAKE := 5.0
const SHORE := Vector2(3.4, 7.5)  # The least and greatest width of land around stops and paths.
const NEVER := -99.0

# "margin" is how far land reaches past the outer stops, "rough" how ragged coasts are, over
# "scale" map units, "tear" how far the line between two plates strays, and "strait" the
# least and greatest width of the sea between them.
const STYLES := {
	"whole": {"margin": 7.0, "rough": 5.0, "scale": 20.0, "tear": 9.0, "strait": Vector2(1.6, 6.0)},
	"joined": {"margin": 8.0, "rough": 5.0, "scale": 22.0, "tear": 8.0, "strait": Vector2(3.0, 9.0)},
	"islands": {"margin": 4.5, "rough": 11.0, "scale": 13.0, "tear": 9.0, "strait": Vector2(2.5, 9.0)},
}
# What the coasts are like, by continent. "arms" are extra land and "gulfs" are cut out of it:
# [from, to, radius there, radius here], in map units. "arcs" are chains of islands:
# [from, by way of, to, how many]. Continents with the same "mass" have no sea between them.
const LANDS := {
	"ossara": [
		{"arms": [[Vector2(-118, -8), Vector2(-130, -22), 12.0, 7.0], [Vector2(-94, 36), Vector2(-80, 46), 14.0, 9.0]],
			"arcs": [[Vector2(-141, 34), Vector2(-150, 12), Vector2(-140, -8), 6]]},
		{"arms": [[Vector2(-92, -32), Vector2(-114, -36), 14.0, 9.0], [Vector2(-40, -46), Vector2(-22, -52), 14.0, 10.0], [Vector2(-60, -26), Vector2(-46, -8), 10.0, 5.0]],
			"arcs": [[Vector2(-128, -48), Vector2(-116, -60), Vector2(-96, -63), 5]]},
		{"arms": [[Vector2(8, -42), Vector2(-12, -34), 13.0, 9.0], [Vector2(56, -46), Vector2(74, -34), 13.0, 9.0]],
			"gulfs": [[Vector2(36, -80), Vector2(30, -61), 10.0, 2.0]]},
		{"arms": [[Vector2(112, 18), Vector2(104, 40), 15.0, 9.0], [Vector2(94, -8), Vector2(68, 0), 13.0, 8.0]],
			"gulfs": [[Vector2(152, -14), Vector2(132, -8), 10.0, 3.0]], "arcs": [[Vector2(130, 44), Vector2(148, 30), Vector2(146, 6), 7]]},
		{"arms": [[Vector2(80, 42), Vector2(100, 54), 12.0, 8.0], [Vector2(56, 30), Vector2(46, 14), 11.0, 6.0], [Vector2(32, 48), Vector2(16, 56), 12.0, 9.0]]},
		{"arms": [[Vector2(-8, 46), Vector2(10, 40), 13.0, 9.0], [Vector2(-60, 40), Vector2(-66, 24), 11.0, 7.0]]},
		{"arms": [[Vector2(-26, 2), Vector2(-46, 10), 11.0, 6.0], [Vector2(14, -14), Vector2(24, -26), 10.0, 6.0]]},
	],
	"gondra": [
		{"mass": 0, "arms": [[Vector2(-50, 40), Vector2(-32, 50), 14.0, 10.0], [Vector2(-62, 28), Vector2(-54, 6), 10.0, 5.0]]},
		{"mass": 0, "arms": [[Vector2(-126, -20), Vector2(-138, -36), 13.0, 8.0], [Vector2(-104, 2), Vector2(-84, 8), 14.0, 9.0]],
			"arcs": [[Vector2(-142, 22), Vector2(-150, 40), Vector2(-134, 58), 7]]},
		{"mass": 0, "arms": [[Vector2(-84, -46), Vector2(-108, -56), 14.0, 8.0], [Vector2(-36, -34), Vector2(-22, -48), 14.0, 10.0]]},
		{"mass": 1, "arms": [[Vector2(38, -40), Vector2(20, -52), 14.0, 10.0], [Vector2(62, -26), Vector2(54, -6), 10.0, 5.0]]},
		{"mass": 1, "arms": [[Vector2(124, -4), Vector2(138, -24), 13.0, 8.0], [Vector2(112, 32), Vector2(118, 52), 12.0, 8.0], [Vector2(104, 6), Vector2(84, 6), 13.0, 9.0]],
			"arcs": [[Vector2(140, 14), Vector2(151, 32), Vector2(138, 54), 7]]},
		{"mass": 1, "arms": [[Vector2(52, 24), Vector2(34, 10), 12.0, 7.0], [Vector2(36, 44), Vector2(18, 54), 13.0, 9.0], [Vector2(84, 36), Vector2(100, 28), 14.0, 10.0]]},
		{"arms": [[Vector2(-14, 8), Vector2(-36, 10), 13.0, 8.0], [Vector2(6, -22), Vector2(-2, -46), 10.0, 7.0], [Vector2(-10, 30), Vector2(0, 52), 11.0, 7.0], [Vector2(10, 0), Vector2(26, -14), 11.0, 7.0]]},
	],
	"velucia": [
		{"arms": [[Vector2(-98, 6), Vector2(-86, -6), 9.0, 5.0]], "gulfs": [[Vector2(-84, 34), Vector2(-100, 32), 7.0, 2.0]],
			"arcs": [[Vector2(-98, 54), Vector2(-88, 64), Vector2(-68, 62), 6], [Vector2(-132, 2), Vector2(-146, -8), Vector2(-142, -28), 6]]},
		{"arms": [[Vector2(-66, -40), Vector2(-50, -52), 9.0, 6.0]], "arcs": [[Vector2(-122, -14), Vector2(-104, -20), Vector2(-62, -8), 9]]},
		{"arms": [[Vector2(-26, -34), Vector2(-44, -30), 10.0, 6.0]], "arcs": [[Vector2(-38, -10), Vector2(-8, -8), Vector2(26, -16), 9]]},
		{"arms": [[Vector2(48, -44), Vector2(36, -30), 9.0, 6.0], [Vector2(94, -34), Vector2(112, -44), 9.0, 6.0]],
			"arcs": [[Vector2(42, -12), Vector2(70, -4), Vector2(90, -14), 8]]},
		{"arms": [[Vector2(108, 34), Vector2(92, 40), 9.0, 6.0]], "arcs": [[Vector2(146, -10), Vector2(144, -40), Vector2(122, -60), 8], [Vector2(132, 30), Vector2(144, 40), Vector2(134, 60), 6]]},
		{"arms": [[Vector2(20, 44), Vector2(6, 54), 9.0, 6.0]], "arcs": [[Vector2(8, 24), Vector2(34, 6), Vector2(78, 14), 10]]},
		{"arms": [[Vector2(-58, 14), Vector2(-74, 18), 9.0, 6.0]], "arcs": [[Vector2(-72, 34), Vector2(-58, 48), Vector2(-40, 60), 7], [Vector2(-52, -2), Vector2(-20, 2), Vector2(2, 10), 6]]},
	],
}

var _rng := RandomNumberGenerator.new()
var _noise := FastNoiseLite.new()
var _style: Dictionary
var _lands: Array
var _bumps: Array = []
# For each continent: the middle of its route as [place, radius], and the lines between stops.
var _spines := []
var _paths := []
var _boxes: Array[Rect2] = []
var _seeds := []
var _size: Vector2i
# One entry per row of samples, each with everything _sample_row works out.
var _samples := []


func _init() -> void:
	var id: String = OS.get_cmdline_user_args()[0]
	var world: Dictionary = WorldAtlas.WORLDS[id]
	var count: int = world["continents"].size()
	_style = STYLES[world["style"]]
	_lands = LANDS[id]
	_rng.seed = world["seed"]
	_noise.seed = world["seed"]
	_noise.frequency = 1.0
	_noise.fractal_octaves = 4
	var shapes := WorldShapes.new()
	for i in count:
		var info: Dictionary = world["continents"][i]
		var route := _lay_out(info)
		shapes.stops.append(_spread(route, info))
		_spines.append(route.map(func(row: Array) -> Array:
			return [(row[0] + row[-1]) / 2.0, row[0].distance_to(row[-1]) / 2.0 + _style["margin"]]))
		_paths.append(_lines_between(shapes.stops[i]))
		var box := Rect2(shapes.stops[i][0][0], Vector2.ZERO)
		for row in shapes.stops[i]:
			for place in row:
				box = box.expand(place)
		_boxes.append(box)
		shapes.views.append(box.grow(9.0))
		_seeds.append(range(PROVINCES).map(func(k: int) -> Vector2:
			return route[k % ANCHORS][k % route[k % ANCHORS].size()] + Vector2(_rng.randf_range(-10, 10), _rng.randf_range(-10, 10))))
		_bumps.append(_islands(_lands[i].get("arcs", [])))

	_size = Vector2i(WorldAtlas.BOUNDS.size * DETAIL) + Vector2i.ONE
	_samples.resize(_size.y)
	var task := WorkerThreadPool.add_group_task(_sample_row, _size.y)
	WorkerThreadPool.wait_for_group_task_completion(task)

	for i in count:
		var name: String = world["continents"][i]["name"]
		var traced := _trace(_layer("land", i))
		shapes.land.append(traced[0])
		shapes.lakes.append(traced[1])
		shapes.shelf.append(_trace(_layer("shelf", i))[0])
		shapes.highlands.append(_trace(_layer("high", i))[0])
		var provinces := []
		for k in PROVINCES:
			provinces.append_array(_trace(_province(i, k))[0])
		shapes.provinces.append(provinces)
		_check(name, shapes, i)
	shapes.plates = _plate_lines(count)
	shapes.ridges = _ridges(shapes.plates)
	print(shapes.plates.size(), " plate lines, ", shapes.ridges.size(), " mountains, highlands ", shapes.highlands.map(func(list: Array) -> int: return list.size()))
	print("Saved: ", error_string(ResourceSaver.save(shapes, "res://assets/world/%s.res" % id, ResourceSaver.FLAG_COMPRESS)))
	quit()


# Rows of places along the route, which runs through the middle of the continent.
func _lay_out(info: Dictionary) -> Array:
	var along := Vector2.from_angle(deg_to_rad(info["heading"]))
	# Lanes run left to right or top to bottom, whichever way the route goes.
	var across := along.orthogonal()
	if across.x + across.y < 0.0:
		across = -across
	var scale: float = info["size"]
	var rows := []
	for r in ANCHORS:
		var row := []
		var spread := _rng.randf_range(TAPER.x, TAPER.y)
		var bend: float = info["bend"] * (sin(PI * r / (ANCHORS - 1)) - 0.5)
		# Rows turn with the route, so that they stay square to it.
		var turn: float = -info["bend"] * PI * cos(PI * r / (ANCHORS - 1)) / ((ANCHORS - 1) * SPACING.x * scale)
		for lane in (1 if r == ANCHORS - 1 else LANES):
			var side := 0.0 if r == ANCHORS - 1 else lane - 1.0
			row.append(info["at"] + along * ((r - 2) * SPACING.x + side * SPACING.y * spread * turn) * scale + across * (side * SPACING.y * spread * scale + bend)
					+ Vector2(_rng.randf_range(-JITTER, JITTER), _rng.randf_range(-JITTER, JITTER)) * scale)
		rows.append(row)
	return rows


# The stops along a route. They have their own dice, so changing them leaves the coasts alone.
func _spread(route: Array, info: Dictionary) -> Array:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(info["name"])
	var ahead: Vector2 = route[-1][0] - route[-2][1]
	var rows := []
	for r in ROWS - 1:
		var t := float(r) * (ANCHORS - 1) / (ROWS - 1)
		var from: Array = route[int(t)]
		# The lanes only meet at the boss itself.
		var to: Array = route[int(t) + 1] if int(t) + 1 < ANCHORS - 1 else from.map(func(at: Vector2) -> Vector2: return at + ahead)
		rows.append(range(LANES).map(func(lane: int) -> Vector2:
			return from[lane].lerp(to[lane], t - int(t)) + Vector2(dice.randf_range(-STOP_JITTER, STOP_JITTER), dice.randf_range(-STOP_JITTER, STOP_JITTER))))
	rows.append(route[-1].duplicate())
	for k in 60:
		_push_apart(rows)
	return rows


func _push_apart(rows: Array) -> void:
	for r in rows.size():
		for a in rows[r].size():
			for q in rows.size():
				for b in rows[q].size():
					var gap: Vector2 = rows[r][a] - rows[q][b]
					if (r != q or a != b) and gap.length() < APART:
						rows[r][a] += gap.normalized() * (APART - gap.length()) * 0.3


# Every path a run could have, as pairs of ends.
func _lines_between(stops: Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for r in stops.size() - 1:
		for from in stops[r]:
			for to in stops[r + 1]:
				out.append_array([from, to])
	return out


# Chains of islands as [place, radius], biggest in the middle.
func _islands(arcs: Array) -> Array:
	var out := []
	for arc in arcs:
		for k in arc[3]:
			var t: float = (k + 0.5) / arc[3]
			var at: Vector2 = arc[0].lerp(arc[1], t).lerp(arc[1].lerp(arc[2], t), t)
			out.append([at + Vector2(_rng.randf_range(-1.5, 1.5), _rng.randf_range(-1.5, 1.5)), _rng.randf_range(1.0, 2.0) + 1.6 * sin(PI * t)])
	return out


# Works out one row of samples. Each layer has a list per continent; over 0 is inside.
func _sample_row(y: int) -> void:
	var count := _spines.size()
	var out := {}
	for layer in ["land", "shelf", "high", "plate", "inland"]:
		var lists := []
		for i in count:
			var list := PackedFloat32Array()
			list.resize(_size.x)
			lists.append(list)
		out[layer] = lists
	var rim := WorldAtlas.BOUNDS.grow(-5.0)
	var near := PackedFloat32Array()
	near.resize(count)
	var reach := near.duplicate()
	var plate := near.duplicate()
	var rough_scale: float = _style["scale"]
	for x in _size.x:
		var at := WorldAtlas.BOUNDS.position + Vector2(x, y) / DETAIL
		var bent := at + Vector2(_at(at, 70.0, 100), _at(at, 70.0, 200)) * 16.0 + Vector2(_at(at, 24.0, 300), _at(at, 24.0, 400)) * 5.0
		var strait: float = lerpf(_style["strait"].x, _style["strait"].y, clampf(_at(at, 45.0, 500) * 1.6 + 0.4, 0.0, 1.0))
		var coast := _at(at, rough_scale, 600)
		var shore := lerpf(SHORE.x, SHORE.y, clampf(_at(at, 9.0, 1600) * 1.5 + 0.4, 0.0, 1.0))
		# Never a straight coast along the edge of the map.
		var over := at.distance_to(at.clamp(rim.position, rim.end)) * 2.0 + maxf(absf(at.y) - 60.0 + coast * 12.0, 0.0) * 0.8
		for i in count:
			near[i] = _to_paths(i, at)
			# At stops the coast and the edges of the plate stay out of the way.
			var free := clampf((near[i] - SHORE.x) / 5.0, 0.0, 1.0)
			reach[i] = minf(_to_land(i, bent, at), near[i] - shore)
			plate[i] = reach[i] + _at(at, 26.0, 700 + i * 50) * _style["tear"] * free
		# No plate reaches the stops of another.
		for i in count:
			for j in count:
				if j != i:
					plate[j] = maxf(plate[j], SHORE.x * 2.0 + strait + _at(at, 10.0, 1800) * 4.0 - near[i])
		for i in count:
			var free := clampf((near[i] - SHORE.x) / 5.0, 0.0, 1.0)
			var margin := 1000.0
			var shelf_margin := 1000.0
			for j in count:
				if j == i:
					continue
				var apart := (plate[j] - plate[i]) / 2.0
				shelf_margin = minf(shelf_margin, apart)
				margin = minf(margin, apart - (0.0 if _lands[i].get("mass", i) == _lands[j].get("mass", -1 - j) else strait / 2.0))
			var level: float = -reach[i] + coast * _style["rough"] * free - over * free
			for bump in _bumps[i]:
				level = maxf(level, bump[1] - at.distance_to(bump[0]) + _at(at, 9.0, 1700) * 3.5)
			out["land"][i][x] = minf(level, margin)
			out["shelf"][i][x] = minf(level + 3.6 + 2.0 * _at(at, 18.0, 1200), shelf_margin + 0.15)
			out["high"][i][x] = minf(level, margin) + minf(9.0 * _at(at, 17.0, 1300) - 4.0, 0.0)
			out["plate"][i][x] = shelf_margin
			out["inland"][i][x] = near[i]
	_samples[y] = out


# Noise that changes over `scale` map units. Each `slot` is a different one.
func _at(at: Vector2, scale: float, slot: int) -> float:
	return _noise.get_noise_2d(at.x / scale + slot * 7.3, at.y / scale - slot * 3.1)


# How far a point is from the nearest path of a continent.
func _to_paths(i: int, at: Vector2) -> float:
	var box := _boxes[i]
	var far := at.distance_to(at.clamp(box.position, box.end))
	if far > 14.0:
		return far
	var best := 1000.0
	var lines: PackedVector2Array = _paths[i]
	for k in range(0, lines.size(), 2):
		best = minf(best, Geometry2D.get_closest_point_to_segment(at, lines[k], lines[k + 1]).distance_squared_to(at))
	return sqrt(best)


# How far a point is from the land a continent would have if it were alone. Less than 0 is inside.
func _to_land(i: int, bent: Vector2, at: Vector2) -> float:
	var spine: Array = _spines[i]
	var out := 1000.0
	for k in spine.size() - 1:
		out = minf(out, _to_limb(bent, spine[k][0], spine[k + 1][0], spine[k][1], spine[k + 1][1]))
	for arm in _lands[i].get("arms", []):
		out = _blend(out, _to_limb(bent, arm[0], arm[1], arm[2], arm[3]), 5.0)
	for gulf in _lands[i].get("gulfs", []):
		out = -_blend(-out, _to_limb(at.lerp(bent, 0.5), gulf[0], gulf[1], gulf[2], gulf[3]), 2.0)
	return out


func _to_limb(at: Vector2, from: Vector2, to: Vector2, from_radius: float, to_radius: float) -> float:
	var t := clampf((at - from).dot(to - from) / from.distance_squared_to(to), 0.0, 1.0)
	return at.distance_to(from.lerp(to, t)) - lerpf(from_radius, to_radius, t)


# The smaller of two distances, rounded off where they meet.
func _blend(a: float, b: float, soft: float) -> float:
	var h := maxf(soft - absf(a - b), 0.0) / soft
	return minf(a, b) - h * h * soft * 0.25


func _layer(name: String, i: int) -> Array:
	return _samples.map(func(row: Dictionary) -> PackedFloat32Array: return row[name][i].duplicate())


func _province(i: int, k: int) -> Array:
	var land := _layer("land", i)
	var seeds: Array = _seeds[i]
	for y in _size.y:
		var row: PackedFloat32Array = land[y]
		for x in _size.x:
			if row[x] <= -1.0:
				continue
			var at := WorldAtlas.BOUNDS.position + Vector2(x, y) / DETAIL
			at += Vector2(_at(at, 20.0, 800), _at(at, 20.0, 900)) * 11.0
			var others := 1000.0
			for n in PROVINCES:
				if n != k:
					others = minf(others, at.distance_to(seeds[n]))
			row[x] = minf(row[x], (others - at.distance_to(seeds[k])) / 2.0)
		land[y] = row
	return land


# The outlines of everything over 0 as [land, lakes].
func _trace(field: Array) -> Array:
	# Nothing reaches the edge, so every outline closes.
	for y in _size.y:
		var row: PackedFloat32Array = field[y]
		if y == 0 or y == _size.y - 1:
			row.fill(NEVER)
		row[0] = NEVER
		row[-1] = NEVER
		field[y] = row
	var out := [[], []]
	for line in _join(_cross(field)):
		line.remove_at(line.size() - 1)
		if line.size() < 4:
			continue
		var points := _simplify(line.slice(0, line.size() / 2 + 1), 0.09)
		points.remove_at(points.size() - 1)
		points.append_array(_simplify(line.slice(line.size() / 2) + PackedVector2Array([line[0]]), 0.09))
		points.remove_at(points.size() - 1)
		var area := 0.0
		for k in points.size():
			area -= points[k].cross(points[(k + 1) % points.size()]) / 2.0
		if absf(area) < (MIN_AREA if area > 0.0 else MIN_LAKE) or points.size() < 3:
			continue
		if Geometry2D.triangulate_polygon(points).is_empty():
			print("Dropped a tangled outline of ", snappedf(area, 0.1))
			continue
		out[0 if area > 0.0 else 1].append(points)
	return out


# Marching squares: the pieces of outline as {from: [to, place]}. Keys are edges of the grid.
func _cross(field: Array, keep := Callable()) -> Dictionary:
	var links := {}
	var wide := _size.x
	for y in _size.y - 1:
		var top: PackedFloat32Array = field[y]
		var low: PackedFloat32Array = field[y + 1]
		for x in wide - 1:
			var a := top[x]
			var b := top[x + 1]
			var c := low[x + 1]
			var d := low[x]
			var kind := int(a > 0.0) + int(b > 0.0) * 2 + int(c > 0.0) * 4 + int(d > 0.0) * 8
			if kind == 0 or kind == 15 or (keep.is_valid() and not keep.call(x, y)):
				continue
			var cell := (y * wide + x) * 2
			# The sides of this cell: above, right, below, left.
			var keys := [cell, cell + 3, cell + wide * 2, cell + 1]
			var places := [Vector2(x + a / (a - b), y), Vector2(x + 1, y + b / (b - c)), Vector2(x + d / (d - c), y + 1), Vector2(x, y + a / (a - d))]
			var pairs: Array = [[], [3, 0], [0, 1], [3, 1], [1, 2], [], [0, 2], [3, 2], [2, 3], [2, 0], [], [2, 1], [1, 3], [1, 0], [0, 3], []][kind]
			if kind == 5:
				pairs = [3, 2, 1, 0] if a + b + c + d > 0.0 else [3, 0, 1, 2]
			elif kind == 10:
				pairs = [0, 3, 2, 1] if a + b + c + d > 0.0 else [0, 1, 2, 3]
			for n in range(0, pairs.size(), 2):
				links[keys[pairs[n]]] = [keys[pairs[n + 1]], WorldAtlas.BOUNDS.position + places[pairs[n]] / DETAIL, WorldAtlas.BOUNDS.position + places[pairs[n + 1]] / DETAIL]
	return links


# Joins those pieces into lines. Closed ones end where they start.
func _join(links: Dictionary) -> Array:
	var ends := {}
	for key in links:
		ends[links[key][0]] = true
	var starts := links.keys().filter(func(key: int) -> bool: return not ends.has(key))
	var out := []
	for key in starts + links.keys():
		if not links.has(key):
			continue
		var line := PackedVector2Array([links[key][1]])
		while links.has(key):
			line.append(links[key][2])
			var next: int = links[key][0]
			links.erase(key)
			key = next
		out.append(line)
	return out


# Leaves out points that a line is within `slack` of anyway.
func _simplify(line: PackedVector2Array, slack: float) -> PackedVector2Array:
	var worst := 0.0
	var split := -1
	for k in range(1, line.size() - 1):
		var off := Geometry2D.get_closest_point_to_segment(line[k], line[0], line[-1]).distance_to(line[k])
		if off > worst:
			worst = off
			split = k
	if worst <= slack:
		return PackedVector2Array([line[0], line[-1]])
	var out := _simplify(line.slice(0, split + 1), slack)
	out.remove_at(out.size() - 1)
	out.append_array(_simplify(line.slice(split), slack))
	return out


# Where plates meet, each line once.
func _plate_lines(count: int) -> Array:
	var out := []
	for i in count:
		var field := _layer("plate", i)
		# The plate on the other side is the one this point is nearly in.
		var keep := func(x: int, y: int) -> bool:
			var other := -1
			for j in count:
				if j != i and (other == -1 or _samples[y]["plate"][j][x] > _samples[y]["plate"][other][x]):
					other = j
			return other > i
		for line in _join(_cross(field, keep)):
			if line.size() > 12:
				out.append(_simplify(line, 0.15))
	return out


# Mountains, where plates push against each other: behind a coast, or along a shared border.
func _ridges(lines: Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for line in lines:
		var walked := 0.0
		for k in line.size() - 1:
			var step: Vector2 = line[k + 1] - line[k]
			walked += step.length()
			if walked < 2.6:
				continue
			walked = 0.0
			var side := step.orthogonal().normalized()
			for way in [-1.0, 1.0]:
				var at: Vector2 = line[k + 1] + side * way * (4.4 + _at(line[k], 12.0, 1500) * 3.0)
				if _is_free_land(at) and Array(out).all(func(other: Vector2) -> bool: return other.distance_to(at) > 2.3):
					out.append(at)
	return out


func _is_free_land(at: Vector2) -> bool:
	var cell := Vector2i(((at - WorldAtlas.BOUNDS.position) * DETAIL).round())
	if cell != cell.clamp(Vector2i.ZERO, _size - Vector2i.ONE):
		return false
	var row: Dictionary = _samples[cell.y]
	for i in _spines.size():
		if row["land"][i][cell.x] > 1.4:
			return row["inland"][i][cell.x] > 2.6
	return false


# Says so if a stop or a path is not on land, or too close to another stop.
func _check(name: String, shapes: WorldShapes, i: int) -> void:
	var wet := 0
	var lines: PackedVector2Array = _paths[i]
	for k in range(0, lines.size(), 2):
		for t in 9:
			var at := lines[k].lerp(lines[k + 1], t / 8.0)
			if not shapes.land[i].any(func(shape: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(at, shape)) \
					or shapes.lakes[i].any(func(shape: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(at, shape)):
				wet += 1
	var all := []
	for row in shapes.stops[i]:
		all.append_array(row)
	var closest := 1000.0
	for a in all.size():
		for b in a:
			closest = minf(closest, all[a].distance_to(all[b]))
	var area := 0.0
	for shape in shapes.land[i]:
		for k in shape.size():
			area -= shape[k].cross(shape[(k + 1) % shape.size()]) / 2.0
	print("%s%s: %d pieces, %d lakes, area %d, closest stops %.1f" % ["AT SEA %d: " % wet if wet > 0 else "", name, shapes.land[i].size(), shapes.lakes[i].size(), area, closest])