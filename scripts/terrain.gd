class_name Terrain
extends RefCounted
# The battlefield: hexes with heights, generated from a seed. Every map has its own outline.
# The armies start at its left and right ends, joined by three lanes: top, middle and bottom.
# Two broken walls of cliffs, forest and water keep the lanes apart, with gaps to cross between
# them. The right half mirrors the left, so neither side has better ground.

enum { GRASS, ROCK, SAND, WATER, TREES }

const NAMES := {GRASS: "Grass", ROCK: "Rock", SAND: "Sand", WATER: "Water", TREES: "Trees"}

# The most a map can cover. Both are odd, so that there is a middle.
const COLS := 27
const ROWS := 27
const MIDDLE := Vector2i(COLS / 2, ROWS / 2)
# These, their mirror images and the middle are on every map.
const START := Vector2i(1, MIDDLE.y)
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
# The outline: how many rows from the middle the map reaches, at least and at most, at some
# distances along it. The top and the bottom are different.
const EDGE_AT := [0.0, 4.5, 9.0, 13.5]
const EDGE_ROWS := [Vector2(8.0, 14.0), Vector2(8.0, 14.0), Vector2(5.0, 14.0), Vector2(2.0, 12.0)]
const EDGE_BEND := 1.5
const BAYS := Vector2i(1, 3)  # Bites out of the edge of each half.
const BAY_SIZE := Vector2(2.0, 3.6)
const MIN_LANE := 4.0  # Rows the top and bottom lanes always have, outside their walls.
const START_ROWS := 3  # Rows each side of the middle one that are always there.
const MIN_SEATS := 25  # Places to deploy in each half of a side's zone, for a player each.
const EDGE_TREES := 0.2  # Noise above this grows trees along the edge of the map.
const LANE_HEIGHTS := [1.5, 3.0, 4.5]
const HILL := 6.0  # Height of the hills, which slope down by 2 m a hex.
const STEP := 3  # Biggest step between hexes that aren't cliffs.
const CLIFF_RISE := 7  # How far cliffs stand above the ground around them.
const MAX_ATTEMPTS := 200
# While generating: ground too steep to climb. It becomes high rock.
const CLIFF := 99
# In to_bytes(): no hex here.
const NOTHING := 255

static var _all: Array[Vector2i] = []

var map_seed := 0
# How it looks; see biome.gd. It changes nothing else.
var biome := Biome.DEFAULT
var cells := {}
var heights := {}
# Cliff tops that can't be reached on foot. Flyers can cross them, but not stop there.
var cut_off := {}
# Which lane a hex is in: 0 top, 1 middle, 2 bottom. The walls and the corners aren't in one.
# Only known on the computer that generated the map.
var lanes := {}


# Every hex a map could have, always in the same order. The ones it does have are in `cells`.
static func hexes() -> Array[Vector2i]:
	if _all.is_empty():
		for x in COLS:
			for y in ROWS:
				# Every other row is one shorter, or it would have no mirror image.
				if mirror(Vector2i(x, y)).x < COLS:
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


# The whole map as one byte of type and one of height for everywhere there could be a hex.
func to_bytes() -> PackedByteArray:
	var bytes := PackedByteArray()
	for hex in hexes():
		bytes.append(cells.get(hex, NOTHING))
		bytes.append(heights.get(hex, 0))
	return bytes


# Returns false, changing nothing, if the bytes aren't a valid map.
func load_bytes(bytes: PackedByteArray) -> bool:
	if bytes.size() != hexes().size() * 2:
		return false
	for i in range(0, bytes.size(), 2):
		if (bytes[i] > TREES and bytes[i] != NOTHING) or bytes[i + 1] > MAX_HEIGHT:
			return false
	for hex: Vector2i in [START, mirror(START), MIDDLE]:
		if bytes[hexes().find(hex) * 2] == NOTHING:
			return false
	cells.clear()
	heights.clear()
	lanes.clear()
	for i in hexes().size():
		if bytes[i * 2] != NOTHING:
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
	return "%s, %d m high" % ["Cliff, too steep to climb" if cut_off.has(hex) else Biome.ground_name(biome, cells[hex]), heights[hex]]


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
	var outline := _outline(p_seed, noise, lines)

	var kind := {}
	var height := {}
	lanes.clear()
	for hex in hexes():
		var place := _place(hex)
		if place.x > 0.0 or not outline.has(hex):
			continue
		var along := -place.x
		kind[hex] = GRASS
		var lane := 1
		for wall in 2:
			var line := _wall_line(lines, wall, along, noise)
			if (place.y - line) * signf(line) > 0.0:
				lane = wall * 2
			if along <= WALL_END and absf(place.y - line) <= WALL_THICKNESS and absf(along - gaps[wall]) > GAP_WIDTH:
				kind[hex] = kinds[wall * 2 + int(along > WALL_SPLIT)]
		if kind[hex] == GRASS and along <= WALL_END:
			lanes[hex] = lane
		# Each lane has its own level, meeting at the ends.
		var ground := lerpf(base[1], base[0 if place.y < 0.0 else 2], clampf(absf(place.y) / 8.0, 0.0, 1.0))
		ground = lerpf(ground, 3.0, clampf((along - 6.0) / 4.0, 0.0, 1.0))
		height[hex] = ground + noise.get_noise_2d(place.x * 0.7, place.y * 0.7 + 200.0) * 2.5
		if not outline.has_all(Hex.neighbours(hex)) and noise.get_noise_2d(place.x, place.y + 400.0) > EDGE_TREES:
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


# The row a wall is on, from the middle.
static func _wall_line(lines: Array, wall: int, along: float, noise: FastNoiseLite) -> float:
	return lines[wall] + noise.get_noise_2d(along, 50.0 + wall * 50.0) * WALL_BEND * 2.0


# Choose which hexes the map has. Returns them as the keys of a dictionary.
func _outline(p_seed: int, noise: FastNoiseLite, lines: Array) -> Dictionary:
	# Dice of its own, so that changing how this works leaves the lanes as they were.
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([p_seed, "outline"])
	var edges := [[], []]
	var bays := []
	for side in 2:
		for limits: Vector2 in EDGE_ROWS:
			# Smoothstep favours both extremes, for bolder shapes.
			edges[side].append(lerpf(limits.x, limits.y, smoothstep(0.0, 1.0, rng.randf())))
	for k in rng.randi_range(BAYS.x, BAYS.y):
		var side := rng.randi() % 2
		var along := rng.randf_range(0.0, EDGE_AT[-1])
		bays.append([Vector2(-along, _edge(edges[side], along) * (side * 2 - 1)), rng.randf_range(BAY_SIZE.x, BAY_SIZE.y)])

	var out := {}
	for hex in hexes():
		var place := _place(hex)
		if place.x > 0.0:
			continue
		var along := -place.x
		var side := int(place.y > 0.0)
		var kept := absf(place.y) <= START_ROWS
		if along <= WALL_END + 1.0:
			kept = kept or absf(place.y) <= absf(_wall_line(lines, side, along, noise)) + WALL_THICKNESS + MIN_LANE
		var edge := _edge(edges[side], along) + noise.get_noise_2d(along * 1.5, 300.0 + side * 50.0) * EDGE_BEND * 2.0
		if kept or (absf(place.y) <= edge and not bays.any(func(bay: Array) -> bool: return place.distance_to(bay[0]) < bay[1])):
			out[hex] = true
			out[mirror(hex)] = true
	# Drop hexes that stick out alone, then any that have come loose.
	var loose := [null]
	while not loose.is_empty():
		loose = out.keys().filter(func(hex: Vector2i) -> bool:
			return Hex.neighbours(hex).filter(func(n: Vector2i) -> bool: return out.has(n)).size() < 3)
		for hex in loose:
			out.erase(hex)
	var joined := {MIDDLE: true}
	var queue: Array[Vector2i] = [MIDDLE]
	while not queue.is_empty():
		for n in Hex.neighbours(queue.pop_back()):
			if out.has(n) and not joined.has(n):
				joined[n] = true
				queue.append(n)
	return joined


# How many rows from the middle an edge of the map is, at a distance along it.
static func _edge(rows: Array, along: float) -> float:
	for i in range(1, EDGE_AT.size()):
		if along <= EDGE_AT[i]:
			return lerpf(rows[i - 1], rows[i], smoothstep(EDGE_AT[i - 1], EDGE_AT[i], along))
	return rows[-1]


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
		if not kind.has(hex):
			continue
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


# Hexes that can be walked to from the left end, by a small dino or else a big one.
func _walk(tags: Array, allowed := Callable()) -> Dictionary:
	var reached := {START: true}
	var queue: Array[Vector2i] = [START]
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
# to them except forests and cliff tops. Both halves of the zones need room to deploy.
func _is_playable() -> bool:
	if not cells.has(START) or cells[START] in [TREES, WATER]:
		return false
	var seats := [0, 0]
	for hex: Vector2i in cells:
		if hex.x >= PLAYER_COLS.x and hex.x <= PLAYER_COLS.y and is_open(hex):
			seats[int(hex.y >= MIDDLE.y)] += 1
	if seats.min() < MIN_SEATS:
		return false
	var reached := _walk([])
	for hex in cells:
		if not reached.has(hex) and cells[hex] != TREES and (not cut_off.has(hex) or cells[hex] != ROCK):
			return false
	for lane in 3:
		var dry := _walk([], func(hex: Vector2i) -> bool:
			return cells[hex] != WATER and (lanes.get(hex, -1) == lane or absf(_place(hex).x) > WALL_END))
		if not dry.has(mirror(START)):
			return false
	return true
