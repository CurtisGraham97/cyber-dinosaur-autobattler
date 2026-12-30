class_name Terrain
extends RefCounted
# The battlefield: a big hexagon of hexes with heights, generated from a seed. The armies
# start in its left and right corners, joined by three lanes: top, middle and bottom. Two
# broken walls of cliffs, forest and water keep the lanes apart, with gaps to cross between
# them. The right half mirrors the left, so neither side has better ground.

enum { GRASS, ROCK, SAND, WATER, TREES }

const NAMES := {GRASS: "Grass", ROCK: "Rock", SAND: "Sand", WATER: "Water", TREES: "Trees"}

const RADIUS := 13  # Hexes from the middle to a corner.
const COLS := RADIUS * 2 + 1
const ROWS := RADIUS * 2 + 1
const MIDDLE := Vector2i(RADIUS, RADIUS)
# Columns each side may deploy in (first, last). The gap between is neutral.
const PLAYER_COLS := Vector2i(0, 8)
const ENEMY_COLS := Vector2i(COLS - 9, COLS - 1)

# Metres above the target that give one extra hex of range.
const HEIGHT_PER_RANGE := 5
# The biggest step up or down that can be walked, in metres. Anything more is a cliff.
const MAX_CLIMB := 4
const MAX_HEIGHT := 24

# Generation rules. Distances along the map are in hexes from the middle, and across it in rows.
const WALL_END := 7.5  # The walls stop here, short of where the armies start.
const WALL_THICKNESS := 1.25  # Each side of its line.
const WALL_LINE := Vector2(3.7, 5.2)  # How far the walls are from the middle row.
const WALL_BEND := 1.3
const WALL_SPLIT := 4.0  # Each wall changes from one kind to another here.
const GAPS := [0.0, 4.0]  # Where a wall can have its gap: one in the middle, or one each side.
const GAP_WIDTH := 1.4  # Each side of its centre.
const COVER := Vector2i(2, 3)  # Clumps of cover in each half of a lane.
const EDGE_TREES := 0.2  # Noise above this grows trees along the edge of the map.
const LANE_HEIGHTS := [1.5, 3.0, 4.5]
const HILL := 6.0  # Height of the hills, which slope down by 2 m a hex.
const STEP := 3  # Biggest step between hexes that aren't cliffs.
const CLIFF_RISE := 7  # How far cliffs stand above the ground around them.
const MAX_ATTEMPTS := 200
# While generating: ground too steep to climb. It becomes high rock.
const CLIFF := 99

static var _all: Array[Vector2i] = []

var map_seed := 0
var cells := {}
var heights := {}
# Cliff tops that can't be reached on foot. Flyers can cross them, but not stop there.
var cut_off := {}
# Which lane a hex is in: 0 top, 1 middle, 2 bottom. The walls and the corners aren't in one.
# Only known on the computer that generated the map.
var lanes := {}


# Every hex of the map, always in the same order.
static func hexes() -> Array[Vector2i]:
	if _all.is_empty():
		for x in COLS:
			for y in ROWS:
				if Hex.distance(Vector2i(x, y), MIDDLE) <= RADIUS:
					_all.append(Vector2i(x, y))
	return _all


# The same place on the other side of the map.
static func mirror(hex: Vector2i) -> Vector2i:
	return Vector2i(COLS - (1 if (hex.y & 1) == (MIDDLE.y & 1) else 0) - hex.x, hex.y)


func generate(p_seed: int) -> void:
	map_seed = p_seed
	for attempt in MAX_ATTEMPTS:
		_build(p_seed + attempt * 7919)
		if _is_playable():
			return
	# Practically unreachable, but never hand back an unplayable map.
	for hex in cells:
		cells[hex] = GRASS
		heights[hex] = 1
	cut_off.clear()


# The whole map as one byte of type and one of height per hex.
func to_bytes() -> PackedByteArray:
	var bytes := PackedByteArray()
	for hex in hexes():
		bytes.append(cells[hex])
		bytes.append(heights[hex])
	return bytes


# Returns false, changing nothing, if the bytes aren't a valid map.
func load_bytes(bytes: PackedByteArray) -> bool:
	if bytes.size() != hexes().size() * 2:
		return false
	for i in range(0, bytes.size(), 2):
		if bytes[i] > TREES or bytes[i + 1] > MAX_HEIGHT:
			return false
	cells.clear()
	heights.clear()
	lanes.clear()
	for i in hexes().size():
		cells[hexes()[i]] = bytes[i * 2]
		heights[hexes()[i]] = bytes[i * 2 + 1]
	_find_cut_off()
	return true


# Whether a dino could be on a hex at all, if only to fly over it.
func can_enter(hex: Vector2i, tags: Array) -> bool:
	return cells.has(hex) and (cells[hex] != TREES or "small" in tags or "flying" in tags)


# Whether it could stop there.
func can_stand(hex: Vector2i, tags: Array) -> bool:
	return can_enter(hex, tags) and not cut_off.has(hex)


# Whether a dino can go from one hex to the next.
func can_step(from: Vector2i, to: Vector2i, tags: Array) -> bool:
	return can_enter(to, tags) and ("flying" in tags or absi(heights[from] - heights[to]) <= MAX_CLIMB)


# How many times longer than normal it takes to enter a hex.
func move_cost(hex: Vector2i, tags: Array) -> int:
	return 2 if cells[hex] == WATER and not "aquatic" in tags and not "flying" in tags else 1


# Extra hexes of range from standing above a target. There is no penalty for being below.
func range_bonus(from: Vector2i, to: Vector2i) -> int:
	return maxi(heights[from] - heights[to], 0) / HEIGHT_PER_RANGE


func is_cliff(hex: Vector2i) -> bool:
	return cut_off.has(hex) and cells[hex] == ROCK


# Whether a shot can get from one hex to another: only cliffs stop it. Where the line runs
# along the edge between two hexes, one of them being clear is enough. Works the same both ways.
func can_see(from: Vector2i, to: Vector2i) -> bool:
	var a := Hex.center(from)
	var b := Hex.center(to)
	var nudge := (b - a).normalized().orthogonal() * 0.05
	return _is_clear(a + nudge, b + nudge, Hex.distance(from, to)) or _is_clear(a - nudge, b - nudge, Hex.distance(from, to))


func _is_clear(a: Vector2, b: Vector2, steps: int) -> bool:
	for i in range(1, steps):
		if is_cliff(Hex.from_point(a.lerp(b, float(i) / steps))):
			return false
	return true


# Dry ground that any dino can stand on.
func is_open(hex: Vector2i) -> bool:
	return cells[hex] != WATER and cells[hex] != TREES and not cut_off.has(hex)


# What to call a hex.
func describe(hex: Vector2i) -> String:
	return "%s, %d m high" % ["Cliff, too steep to climb" if cut_off.has(hex) else NAMES[cells[hex]], heights[hex]]


# --- Generation

# Works out the left half and mirrors it.
func _build(p_seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = p_seed
	var noise := FastNoiseLite.new()
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.seed = p_seed
	noise.frequency = 0.16

	# Two kinds of wall for each half of each wall. Always the same mix, dealt out differently.
	var kinds := [CLIFF, CLIFF, TREES, WATER]
	var base := LANE_HEIGHTS.duplicate()
	for list in [kinds, base]:
		for i in range(list.size() - 1, 0, -1):
			var j := rng.randi() % (i + 1)
			var swap: Variant = list[i]
			list[i] = list[j]
			list[j] = swap
	var lines := [-rng.randf_range(WALL_LINE.x, WALL_LINE.y), rng.randf_range(WALL_LINE.x, WALL_LINE.y)]
	var gaps := [GAPS[rng.randi() % 2], GAPS[rng.randi() % 2]]

	var kind := {}
	var height := {}
	lanes.clear()
	for hex in hexes():
		var place := _place(hex)
		if place.x > 0.0:
			continue
		var along := -place.x
		kind[hex] = GRASS
		var lane := 1
		for wall in 2:
			var line: float = lines[wall] + noise.get_noise_2d(along, 50.0 + wall * 50.0) * WALL_BEND * 2.0
			if (place.y - line) * signf(line) > 0.0:
				lane = wall * 2
			if along <= WALL_END and absf(place.y - line) <= WALL_THICKNESS and absf(along - gaps[wall]) > GAP_WIDTH:
				kind[hex] = kinds[wall * 2 + int(along > WALL_SPLIT)]
		if kind[hex] == GRASS and along <= WALL_END:
			lanes[hex] = lane
		# Each lane has its own level, meeting in the corners.
		var ground := lerpf(base[1], base[0 if place.y < 0.0 else 2], clampf(absf(place.y) / 8.0, 0.0, 1.0))
		ground = lerpf(ground, 3.0, clampf((along - 6.0) / 4.0, 0.0, 1.0))
		height[hex] = ground + noise.get_noise_2d(place.x * 0.7, place.y * 0.7 + 200.0) * 2.5
		if Hex.distance(hex, MIDDLE) == RADIUS and noise.get_noise_2d(place.x, place.y + 400.0) > EDGE_TREES:
			kind[hex] = TREES

	for lane in 3:
		var ground := lanes.keys().filter(func(hex: Vector2i) -> bool: return lanes[hex] == lane)
		for k in rng.randi_range(COVER.x, COVER.y):
			_add_cover(ground[rng.randi() % ground.size()], kind, rng)
	# One hill somewhere in the lanes, and often another.
	for k in rng.randi_range(1, 2):
		var top: Vector2i = lanes.keys()[rng.randi() % lanes.size()]
		for hex in height:
			height[hex] += maxf(HILL - 2.0 * Hex.distance(hex, top), 0.0)

	for hex: Vector2i in kind.keys():
		for list in [kind, height, lanes]:
			if list.has(hex):
				list[mirror(hex)] = list[hex]
	_set_ground(kind, height, noise)
	_find_cut_off()


# Where a hex is: x along the map and y across it, from the middle.
static func _place(hex: Vector2i) -> Vector2:
	return Vector2((Hex.center(hex).x - Hex.center(MIDDLE).x) / Hex.WIDTH, hex.y - MIDDLE.y)


# A clump of trees, a pool or a rock to hide behind.
func _add_cover(at: Vector2i, kind: Dictionary, rng: RandomNumberGenerator) -> void:
	var pick := rng.randf()
	var type := TREES if pick < 0.45 else CLIFF if pick < 0.75 else WATER
	var size := rng.randi_range(1, 2) if type == CLIFF else rng.randi_range(2, 4)
	var clump := [at] + Hex.neighbours(at)
	for k in size:
		var hex: Vector2i = clump[0 if k == 0 else rng.randi_range(1, 6)]
		if kind.get(hex, -1) == GRASS:
			kind[hex] = type


# Turn the plan into tiles and heights.
func _set_ground(kind: Dictionary, height: Dictionary, noise: FastNoiseLite) -> void:
	cells.clear()
	heights.clear()
	for hex in hexes():
		cells[hex] = ROCK if kind[hex] == CLIFF else kind[hex]
		heights[hex] = 0 if kind[hex] == WATER else maxi(roundi(height[hex]), 1)
	# Ease the ground down towards water, so that only cliffs are steep.
	var changed := true
	while changed:
		changed = false
		for hex in heights:
			for n in Hex.neighbours(hex):
				if heights.has(n) and kind[hex] != CLIFF and kind[n] != CLIFF and heights[hex] > heights[n] + STEP:
					heights[hex] = heights[n] + STEP
					changed = true
	for hex in heights:
		if kind[hex] == CLIFF:
			var around := 1
			for n in Hex.neighbours(hex):
				for m in [n] + Hex.neighbours(n):
					if kind.get(m, CLIFF) != CLIFF:
						around = maxi(around, heights[m])
			heights[hex] = around + CLIFF_RISE + int(absf(_place(hex).x) + hex.y) % 2
	for hex in cells:
		if cells[hex] == GRASS:
			var place := _place(hex)
			if Hex.neighbours(hex).any(func(n: Vector2i) -> bool: return kind.get(n, -1) == WATER) \
					or noise.get_noise_2d(-absf(place.x), place.y + 600.0) > 0.42:
				cells[hex] = SAND
			elif heights[hex] >= 8:
				cells[hex] = ROCK


# Hexes that can be walked to from the left corner, by a small dino or else a big one.
func _walk(tags: Array, allowed := Callable()) -> Dictionary:
	var start := Vector2i(1, MIDDLE.y)
	var reached := {start: true}
	var queue: Array[Vector2i] = [start]
	while not queue.is_empty():
		var hex: Vector2i = queue.pop_back()
		for n in Hex.neighbours(hex):
			if not reached.has(n) and can_step(hex, n, tags) and (not allowed.is_valid() or allowed.call(n)):
				reached[n] = true
				queue.append(n)
	return reached


func _find_cut_off() -> void:
	cut_off.clear()
	var reached := _walk(["small"])
	for hex in cells:
		if not reached.has(hex):
			cut_off[hex] = true


# Every lane has to be open to the biggest dinos with dry feet, and nowhere may be closed off
# to them except forests and cliff tops.
func _is_playable() -> bool:
	if cells[Vector2i(1, MIDDLE.y)] in [TREES, WATER]:
		return false
	var reached := _walk([])
	for hex in cells:
		if not reached.has(hex) and cells[hex] != TREES and (not cut_off.has(hex) or cells[hex] != ROCK):
			return false
	for lane in 3:
		var dry := _walk([], func(hex: Vector2i) -> bool:
			return cells[hex] != WATER and (lanes.get(hex, -1) == lane or absf(_place(hex).x) > WALL_END))
		if not dry.has(Vector2i(COLS - 2, MIDDLE.y)):
			return false
	return true
