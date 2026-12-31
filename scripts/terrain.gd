class_name Terrain
extends RefCounted
# The battlefield: hexes with heights, generated from a seed. Every map has its own outline.
# For two armies, they start at its left and right ends, joined by three lanes: top, middle and
# bottom. Two broken walls of cliffs, forest and water keep the lanes apart, with gaps to cross
# between them. The right half mirrors the left, so neither side has better ground.
#
# For three to six, they start in a ring around the middle, and the map is the same from each
# of their places: turned for three, five and six, and mirrored both ways for four, as hexes
# can't be turned a quarter. They can't be turned a fifth either, so with five players each hex
# is what the plan has there, which can be off by one hex from place to place. Walls stand
# between neighbours, with ways round both ends of them and through the middle.

# Lava is what some biomes have for water. Only flyers can cross it.
enum { GRASS, ROCK, SAND, WATER, TREES, LAVA }

const NAMES := {GRASS: "Grass", ROCK: "Rock", SAND: "Sand", WATER: "Water", TREES: "Trees", LAVA: "Lava (only flyers can cross)"}

# The most a map for two can cover. Both are odd, so that there is a middle.
const COLS := 27
const ROWS := 27
const MIDDLE := Vector2i(COLS / 2, ROWS / 2)
# These, their mirror images and the middle are on every map.
const START := Vector2i(1, MIDDLE.y)
# Columns each side may deploy in (first, last). The gap between is neutral.
const PLAYER_COLS := Vector2i(0, 8)
const ENEMY_COLS := Vector2i(COLS - 9, COLS - 1)

# A skirmish between two is on a smaller map: how many columns and rows it can cover. It has to be
# odd too. Everything is made by the same rules, but closer together.
const DUEL := 25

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

# Maps for more players: how many columns and rows they can cover, and how far from the middle
# the armies start and the map ends. Distances are in widths of a hex. The middle row has to be
# odd, for `mirror`, and the rows have to reach as far as the edge.
const RINGS := {
	3: {"size": 31, "seat": 10.0, "edge": 13.0},
	4: {"size": 35, "seat": 11.3, "edge": 14.7},
	5: {"size": 39, "seat": 12.7, "edge": 16.3},
	6: {"size": 43, "seat": 13.6, "edge": 17.3},
}
const ZONE := 3.7  # How far from the middle of its starting place an army can deploy.
const MIN_ROOM := 34  # Open hexes in each of those.
const HUB := 4.5  # The middle, where everyone's ways meet.
const RING_WALL := Vector2(0.9, 1.4)  # How thick walls are, each side of their line.
const RING_GAP := 1.5  # Each side of the middle of a gap.
const RING_COVER := Vector2i(4, 6)  # Clumps of cover for each player.
const RING_BEND := 3.5  # How far the edge wanders.
# With five players: how many more steps it can be to one neighbour than to another.
const MAX_BIAS := 3

static var _all := {}

var map_seed := 0
# How many starting places it has.
var players := 2
# How many columns and rows it can cover.
var size := COLS
# Where each side may deploy, as sets of hexes, when it isn't at the ends of the map. A Mission
# sets this.
var zones := []
# How it looks, and whether it has lava for water; see biome.gd. Set it before generating.
var biome := Biome.DEFAULT
var cells := {}
var heights := {}
# Cliff tops that can't be reached on foot. Flyers can cross them, but not stop there.
var cut_off := {}
# Which lane a hex is in: 0 top, 1 middle, 2 bottom. The walls and the corners aren't in one.
# Only known on the computer that generated the map.
var lanes := {}


# How many columns and rows a map can cover. Only two players have different maps for a campaign
# and a skirmish.
static func size_for(p_players: int, skirmish := false) -> int:
	return RINGS[p_players]["size"] if p_players != 2 else DUEL if skirmish else COLS


# Every hex a map could have, always in the same order. The ones it does have are in `cells`.
static func hexes(p_size := COLS) -> Array[Vector2i]:
	if not _all.has(p_size):
		var all: Array[Vector2i] = []
		for x in p_size:
			for y in p_size:
				# Every other row is one shorter, or it would have no mirror image.
				if mirror(Vector2i(x, y), p_size).x in range(p_size):
					all.append(Vector2i(x, y))
		_all[p_size] = all
	return _all[p_size]


# The same place on the other side of the map.
static func mirror(hex: Vector2i, p_size := COLS) -> Vector2i:
	# Odd rows are half a hex further right, so the others line up differently with the middle one.
	var middle_row := p_size / 2
	var shift := 0 if (hex.y & 1) == (middle_row & 1) else 1 if middle_row & 1 else -1
	return Vector2i(p_size - 1 + shift - hex.x, hex.y)


# The hex in the middle.
func middle() -> Vector2i:
	return Vector2i.ONE * (size / 2)


# Where the middle of each starting place is, numbered in order round the map.
func home(seat: int) -> Vector2i:
	if players == 2:
		var start := Vector2i(START.x, size / 2)
		return [start, mirror(start, size)][seat]
	return Hex.from_point(Hex.center(middle()) + _seat(seat) * Hex.WIDTH)


# Where to put the first dino of an army.
func muster(seat: int) -> Vector2i:
	var column := size * 5 / COLS
	return home(seat) if players > 2 else Vector2i([column, size - 1 - column][seat], size / 2)


# Whether an army that starts in a place may deploy on a hex, if it is any good to stand on.
func in_zone(hex: Vector2i, seat: int) -> bool:
	if not zones.is_empty():
		return zones[seat].has(hex)
	if players == 2:
		# A third of the map each: PLAYER_COLS and ENEMY_COLS on a map of the usual size.
		return hex.x < size / 3 if seat == 0 else hex.x >= size - size / 3
	return _from_middle(hex).distance_to(_seat(seat)) <= ZONE


# The middle of a starting place on a map for more than two, from the middle of the map.
func _seat(seat: int) -> Vector2:
	return _turned(Vector2.from_angle(PI + PI / players) * float(RINGS[players]["seat"]) if players == 4 \
			else Vector2.from_angle(PI) * float(RINGS[players]["seat"]), seat)


# The same place as seen from another player's: turned round the middle, or for four, mirrored
# left to right, top to bottom or both. They go round in order.
func _turned(place: Vector2, seat: int) -> Vector2:
	if players == 4:
		return place * [Vector2(1, 1), Vector2(1, -1), Vector2(-1, -1), Vector2(-1, 1)][seat]
	return place.rotated(-TAU * seat / players)


func _from_middle(hex: Vector2i) -> Vector2:
	return (Hex.center(hex) - Hex.center(middle())) / Hex.WIDTH


# The hexes that are the same as one, itself included. Not exact for five players.
func images(hex: Vector2i) -> Array:
	return range(players).map(func(seat: int) -> Vector2i:
		return Hex.from_point(Hex.center(middle()) + _turned(_from_middle(hex), seat) * Hex.WIDTH))


# Make a new map, with a starting place for each player.
func generate(p_seed: int, p_players := 2, skirmish := false) -> void:
	map_seed = p_seed
	players = p_players
	size = size_for(players, skirmish)
	zones = []
	for attempt in MAX_ATTEMPTS:
		if players == 2:
			_build(p_seed + attempt * 7919)
			if _is_playable():
				return
		else:
			_build_ring(p_seed + attempt * 7919)
			if _is_ring_playable():
				return
	# Practically unreachable, but never hand back an unplayable map.
	for hex in cells:
		cells[hex] = GRASS
		heights[hex] = 1
	cut_off.clear()


# The whole map as one byte of type and one of height for everywhere there could be a hex.
func to_bytes() -> PackedByteArray:
	var bytes := PackedByteArray()
	for hex in hexes(size):
		bytes.append(cells.get(hex, NOTHING))
		bytes.append(heights.get(hex, 0))
	return bytes


# Returns false, changing nothing, if the bytes aren't a valid map for that many players.
func load_bytes(bytes: PackedByteArray, p_players := 2, skirmish := false) -> bool:
	var p_size := size_for(p_players, skirmish)
	var all := hexes(p_size)
	if bytes.size() != all.size() * 2:
		return false
	for i in range(0, bytes.size(), 2):
		if (bytes[i] > LAVA and bytes[i] != NOTHING) or bytes[i + 1] > MAX_HEIGHT:
			return false
	var before := [players, size]
	players = p_players
	size = p_size
	for hex: Vector2i in range(players).map(home) + [middle()]:
		if bytes[all.find(hex) * 2] == NOTHING:
			players = before[0]
			size = before[1]
			return false
	zones = []
	cells.clear()
	heights.clear()
	lanes.clear()
	for i in all.size():
		if bytes[i * 2] != NOTHING:
			cells[all[i]] = bytes[i * 2]
			heights[all[i]] = bytes[i * 2 + 1]
	_find_cut_off()
	return true


# Whether a dino could be on a hex at all, if only to fly over it.
func can_enter(hex: Vector2i, tags: Array) -> bool:
	return cells.has(hex) and ("flying" in tags or cells[hex] != LAVA and (cells[hex] != TREES or "small" in tags))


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
	return not cells[hex] in [WATER, TREES, LAVA] and not cut_off.has(hex)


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
	for hex in hexes(size):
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
				list[mirror(hex, size)] = list[hex]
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
	for hex in hexes(size):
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
			out[mirror(hex, size)] = true
	return _tidied(out, middle())


# An outline without hexes that stick out alone, or any that have come loose from the middle.
static func _tidied(out: Dictionary, centre: Vector2i) -> Dictionary:
	var loose := [null]
	while not loose.is_empty():
		loose = out.keys().filter(func(hex: Vector2i) -> bool:
			return Hex.neighbours(hex).filter(func(n: Vector2i) -> bool: return out.has(n)).size() < 3)
		for hex in loose:
			out.erase(hex)
	var joined := {centre: true}
	var queue: Array[Vector2i] = [centre]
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


# Where a hex is: x along the map and y across it, from the middle. On a smaller map this is where
# it would be on one of the usual size, so that the whole plan shrinks with it.
func _place(hex: Vector2i) -> Vector2:
	return Vector2((Hex.center(hex).x - Hex.center(middle()).x) / Hex.WIDTH, hex.y - middle().y) * (float(COLS) / size)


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
	for hex in hexes(size):
		if not kind.has(hex):
			continue
		cells[hex] = ROCK if kind[hex] == CLIFF else Biome.liquid(biome) if kind[hex] == WATER else kind[hex]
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
			heights[hex] = around + CLIFF_RISE + (int(absf(_place(hex).x) + hex.y) % 2 if players == 2 else int(_blend(noise, _from_middle(_first_of(hex)) * 5.0) > 0.0))
	for hex in cells:
		if cells[hex] == GRASS:
			var place := _place(hex)
			var dry := noise.get_noise_2d(-absf(place.x), place.y + 600.0) if players == 2 else _blend(noise, _from_middle(_first_of(hex)))
			if Hex.neighbours(hex).any(func(n: Vector2i) -> bool: return kind.get(n, -1) == WATER) or dry > 0.42:
				cells[hex] = SAND
			elif heights[hex] >= 8:
				cells[hex] = ROCK


# --- Generation for three players or more

func _build_ring(p_seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([p_seed, players])
	var noise := FastNoiseLite.new()
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.seed = p_seed
	noise.frequency = 0.16
	var seat: float = RINGS[players]["seat"]
	var edge: float = RINGS[players]["edge"]

	# What is on the map as [kind, from, to, how far from that line it reaches, the middle of a
	# gap in it]. Everything is there again for each player. Later ones go on top.
	var shapes := []
	# A wall on the line between each two neighbours. With four, the lines across are shorter
	# than those along, so they are two different walls.
	var lines := [Vector2.from_angle(PI + PI / players)] if players != 4 else [Vector2.LEFT, Vector2.UP]
	for line: Vector2 in lines:
		var near := rng.randf_range(HUB, HUB + 1.0)
		var far := rng.randf_range(seat - 1.5, seat)
		var split := lerpf(near, far, rng.randf_range(0.4, 0.6))
		var gap := line * split if rng.randf() < 0.5 else Vector2.INF
		for part: Vector2 in [Vector2(near, split), Vector2(split, far)]:
			var kind: int = [CLIFF, CLIFF, TREES, WATER][rng.randi() % 4]
			shapes.append([kind, line * part.x, line * part.y, rng.randf_range(RING_WALL.x, RING_WALL.y), gap])
	# Cover on everyone's side of the walls.
	for k in rng.randi_range(RING_COVER.x, RING_COVER.y):
		var at := _seat(0).rotated(rng.randf_range(-0.8, 0.8) * PI / players).normalized() * rng.randf_range(HUB, edge - 2.0)
		var pick := rng.randf()
		var kind := TREES if pick < 0.45 else CLIFF if pick < 0.75 else WATER
		shapes.append([kind, at, at + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, 1.5), rng.randf_range(0.5, 0.9), Vector2.INF])
	# Something to fight over in the middle: a hill, a lake, a wood or a crag.
	var prize: int = [GRASS, GRASS, WATER, TREES, CLIFF][rng.randi() % 5]
	if prize != GRASS:
		shapes.append([prize, Vector2.ZERO, Vector2.ZERO, rng.randf_range(1.2, 2.2), Vector2.INF])
	# Hills, as [top, height]: anywhere, for each player.
	var hills := [[Vector2.ZERO, HILL if prize == GRASS else 0.0]]
	for k in rng.randi_range(1, 2):
		hills.append([_seat(0).rotated(rng.randf_range(-1.0, 1.0) * PI / players).normalized() * rng.randf_range(HUB, edge - 1.0), HILL])
	# Bites out of the edge, between neighbours.
	var bays := []
	for k in rng.randi_range(1, 2):
		bays.append([(lines[k % lines.size()] as Vector2) * rng.randf_range(edge, edge + 2.0), rng.randf_range(BAY_SIZE.x, BAY_SIZE.y)])

	var out := {}
	for hex in hexes(size):
		if _is_first(hex) and _in_ring(_from_middle(hex), edge, bays, noise):
			for twin: Vector2i in images(hex) if players != 5 else [hex]:
				out[twin] = true
	out = _tidied(out, middle())

	var kind := {}
	var height := {}
	lanes.clear()
	for hex: Vector2i in out:
		if not _is_first(hex):
			continue
		var place := _from_middle(hex)
		var places := range(players).map(func(k: int) -> Vector2: return _turned(place, k))
		var what := GRASS
		var rough := _blend(noise, place * 2.0 + Vector2(40, 0)) * 0.4
		for shape: Array in shapes:
			for at: Vector2 in places:
				var on := Geometry2D.get_closest_point_to_segment(at, shape[1], shape[2])
				if at.distance_to(on) + rough <= shape[3] and at.distance_to(shape[4]) > RING_GAP:
					what = shape[0]
		var ground := 3.0 + _blend(noise, place * 0.7) * 2.5
		var rise := 0.0
		for hill: Array in hills:
			for at: Vector2 in places:
				rise = maxf(rise, hill[1] - 2.0 * at.distance_to(hill[0]))
		ground += rise
		if what == GRASS and not out.has_all(Hex.neighbours(hex)) and _blend(noise, place + Vector2(0, 90)) > EDGE_TREES:
			what = TREES
		# The armies start on open ground.
		if range(players).any(func(k: int) -> bool: return place.distance_to(_seat(k)) <= ZONE + 0.6):
			what = GRASS
		for twin: Vector2i in images(hex) if players != 5 else [hex]:
			kind[twin] = what
			height[twin] = ground
	_set_ground(kind, height, noise)
	_find_cut_off()


# The one of a hex's images that the others are copied from. Working each out for itself could
# round them differently.
func _first_of(hex: Vector2i) -> Vector2i:
	return hex if players == 5 else images(hex).min()


func _is_first(hex: Vector2i) -> bool:
	return _first_of(hex) == hex


# Noise that is the same from every player's place.
func _blend(noise: FastNoiseLite, place: Vector2) -> float:
	var total := 0.0
	for k in players:
		var at := _turned(place, k)
		total += noise.get_noise_2d(at.x, at.y)
	# Averaging would flatten it.
	return total / sqrt(players)


# Whether a place is on the map: always around the armies, and between them up to a wavy edge.
func _in_ring(place: Vector2, edge: float, bays: Array, noise: FastNoiseLite) -> bool:
	for k in players:
		var at := _turned(place, k)
		if at.distance_to(_seat(0)) <= ZONE + 1.0:
			return true
		if place.length() > float(RINGS[players]["seat"]) + 1.0 and bays.any(func(bay: Array) -> bool: return at.distance_to(bay[0]) < bay[1]):
			return false
	return place.length() <= minf(edge - 1.0 + _blend(noise, place.normalized() * 9.0) * RING_BEND, edge)


# Everyone needs room to deploy, and dry ways for the biggest dinos to every other army, through
# the middle and round the outside. Nowhere may be closed off to them except forests, lava and cliff
# tops, and nobody may have a much shorter way to a neighbour than the rest.
func _is_ring_playable() -> bool:
	for k in players:
		var room := cells.keys().filter(func(hex: Vector2i) -> bool: return in_zone(hex, k) and is_open(hex))
		if room.size() < MIN_ROOM or not is_open(home(k)):
			return false
		if players != 5 and k == 0:
			break
	var reached := _walk([])
	for hex in cells:
		if _is_closed_off(hex, reached):
			return false
	var inside := _walk([], func(hex: Vector2i) -> bool: return cells[hex] != WATER and _from_middle(hex).length() < float(RINGS[players]["seat"]) - 1.0 \
			or range(players).any(func(k: int) -> bool: return in_zone(hex, k)))
	var outside := _walk([], func(hex: Vector2i) -> bool: return cells[hex] != WATER and _from_middle(hex).length() > HUB)
	for k in players:
		if not inside.has(home(k)) or not outside.has(home(k)):
			return false
	var gaps := range(players).map(func(k: int) -> int: return steps_between(home(k), home((k + 1) % players)))
	return players != 5 or gaps.max() - gaps.min() <= MAX_BIAS


# How long the quickest way between two hexes takes for a big dino, or -1 if there is none.
func steps_between(from: Vector2i, to: Vector2i) -> int:
	var costs := {from: 0}
	var frontier := [[from]]
	var spent := 0
	while spent < frontier.size():
		for hex: Vector2i in frontier[spent]:
			if hex == to:
				return costs[hex]
			for n in Hex.neighbours(hex):
				if not can_step(hex, n, []):
					continue
				var cost: int = spent + move_cost(n, [])
				if cost < costs.get(n, INF):
					costs[n] = cost
					while frontier.size() <= cost:
						frontier.append([])
					frontier[cost].append(n)
		spent += 1
	return -1


# --- Checking

# Hexes that can be walked to from the first army's place, by a small dino or else a big one.
func _walk(tags: Array, allowed := Callable()) -> Dictionary:
	var reached := {home(0): true}
	var queue: Array[Vector2i] = [home(0)]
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
		if not reached.has(hex) and cells[hex] != LAVA:
			cut_off[hex] = true


# Whether big dinos, who can get to the hexes in `reached`, should be able to get to this one too.
# Small ones have to be able to get to every forest.
func _is_closed_off(hex: Vector2i, reached: Dictionary) -> bool:
	return not reached.has(hex) and cells[hex] != LAVA and (cells[hex] != ROCK if cut_off.has(hex) else cells[hex] != TREES)


# Every lane has to be open to the biggest dinos with dry feet, and nowhere may be closed off
# to them except forests, lava and cliff tops. Both halves of the zones need room to deploy.
func _is_playable() -> bool:
	if not cells.has(home(0)) or cells[home(0)] in [TREES, WATER, LAVA]:
		return false
	var seats := [0, 0]
	for hex: Vector2i in cells:
		if in_zone(hex, 0) and is_open(hex):
			seats[int(hex.y >= middle().y)] += 1
	if seats.min() < MIN_SEATS:
		return false
	var reached := _walk([])
	for hex in cells:
		if _is_closed_off(hex, reached):
			return false
	for lane in 3:
		var dry := _walk([], func(hex: Vector2i) -> bool:
			return cells[hex] != WATER and (lanes.get(hex, -1) == lane or absf(_place(hex).x) > WALL_END))
		if not dry.has(home(1)):
			return false
	return true
