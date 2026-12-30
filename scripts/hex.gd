class_name Hex
extends RefCounted
# Hex grid maths. Hexes are pointy-top, addressed as Vector2i(column, row), with odd
# rows shifted half a hex right. Ground positions are in metres.

const WIDTH := 5.0
const RADIUS := WIDTH / sqrt(3.0)
const ROW_STEP := RADIUS * 1.5


static func center(hex: Vector2i) -> Vector2:
	return Vector2(WIDTH * (hex.x + 0.5 + 0.5 * (hex.y & 1)), RADIUS + ROW_STEP * hex.y)


static func from_point(ground: Vector2) -> Vector2i:
	var row := roundi((ground.y - RADIUS) / ROW_STEP)
	var best := Vector2i.ZERO
	var best_d := INF
	for y in range(row - 1, row + 2):
		var x := roundi(ground.x / WIDTH - 0.5 - 0.5 * (y & 1))
		var d := center(Vector2i(x, y)).distance_squared_to(ground)
		if d < best_d:
			best_d = d
			best = Vector2i(x, y)
	return best


static func distance(a: Vector2i, b: Vector2i) -> int:
	var dy := b.y - a.y
	var dq := (b.x - (b.y - (b.y & 1)) / 2) - (a.x - (a.y - (a.y & 1)) / 2)
	return maxi(maxi(absi(dq), absi(dy)), absi(dq + dy))


static func neighbours(hex: Vector2i) -> Array[Vector2i]:
	var shift := hex.y & 1
	return [
		hex + Vector2i(1, 0), hex + Vector2i(-1, 0),
		hex + Vector2i(shift, -1), hex + Vector2i(shift - 1, -1),
		hex + Vector2i(shift, 1), hex + Vector2i(shift - 1, 1),
	]


static func corners(hex: Vector2i) -> PackedVector2Array:
	var points := PackedVector2Array()
	for k in 6:
		points.append(center(hex) + Vector2.from_angle(PI / 6.0 + PI / 3.0 * k) * RADIUS)
	return points
