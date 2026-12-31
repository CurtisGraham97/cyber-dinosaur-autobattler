class_name MapIcons
extends RefCounted
# The symbols for stops on the world map and for icon buttons, drawn from simple shapes. `r` is the radius of
# the space they fill.


static func draw(on: CanvasItem, kind: String, at: Vector2, r: float, color: Color) -> void:
	var w := maxf(r * 0.16, 1.0)
	match kind:
		"demolition":
			on.draw_circle(at + Vector2(-0.12, 0.2) * r, r * 0.58, color)
			on.draw_line(at + Vector2(0.25, -0.2) * r, at + Vector2(0.5, -0.55) * r, color, w)
			for k in 5:
				var ray := Vector2.from_angle(TAU / 5.0 * k)
				on.draw_line(at + Vector2(0.6, -0.65) * r + ray * r * 0.1, at + Vector2(0.6, -0.65) * r + ray * r * 0.3, Color.WHITE, w * 0.7)
		"defend":
			on.draw_colored_polygon(_points(at, r, [[-0.65, -0.6], [0, -0.85], [0.65, -0.6], [0.6, 0.15], [0, 0.85], [-0.6, 0.15]]), color)
			on.draw_polyline(_points(at, r, [[0, -0.55], [0, 0.5]]), Color(0, 0, 0, 0.6), w)
			on.draw_polyline(_points(at, r, [[-0.4, -0.15], [0.4, -0.15]]), Color(0, 0, 0, 0.6), w)
		"escort":
			on.draw_rect(Rect2(at + Vector2(-0.85, -0.45) * r, Vector2(1.05, 0.75) * r), color)
			on.draw_colored_polygon(_points(at, r, [[0.28, -0.2], [0.6, -0.2], [0.88, 0.05], [0.88, 0.3], [0.28, 0.3]]), color)
			for x in [-0.5, 0.5]:
				on.draw_circle(at + Vector2(x, 0.4) * r, r * 0.23, Color(0.05, 0.05, 0.1))
				on.draw_circle(at + Vector2(x, 0.4) * r, r * 0.13, color)
		"uplink":
			on.draw_polyline(_points(at, r, [[-0.4, 0.8], [0, -0.2], [0.4, 0.8]]), color, w)
			on.draw_polyline(_points(at, r, [[-0.24, 0.4], [0.24, 0.4]]), color, w)
			on.draw_circle(at + Vector2(0, -0.25) * r, r * 0.17, color)
			for size in [0.42, 0.7]:
				on.draw_arc(at + Vector2(0, -0.25) * r, r * size, -0.7, 0.7, 10, color, w)
				on.draw_arc(at + Vector2(0, -0.25) * r, r * size, PI - 0.7, PI + 0.7, 10, color, w)
		"rescue":
			var egg := PackedVector2Array()
			for k in 24:
				var way := Vector2.from_angle(TAU / 24.0 * k)
				egg.append(at + Vector2(way.x * 0.6, way.y * (0.9 if way.y < 0.0 else 0.7) + 0.1) * r)
			on.draw_colored_polygon(egg, color)
			on.draw_polyline(_points(at, r, [[-0.56, 0.05], [-0.3, -0.15], [-0.05, 0.1], [0.2, -0.15], [0.56, 0.05]]), Color(0, 0, 0, 0.6), w)
		"boss":
			on.draw_circle(at + Vector2(0, -0.15) * r, r * 0.68, color)
			on.draw_rect(Rect2(at + Vector2(-0.36, 0.3) * r, Vector2(0.72, 0.5) * r), color)
			for x in [-0.28, 0.28]:
				on.draw_circle(at + Vector2(x, -0.1) * r, r * 0.19, Color(0.08, 0.02, 0.05))
			for x in [-0.12, 0.12]:
				on.draw_line(at + Vector2(x, 0.5) * r, at + Vector2(x, 0.8) * r, Color(0.08, 0.02, 0.05), w * 0.7)
		"ranch":
			# A three-toed footprint.
			on.draw_circle(at + Vector2(0, 0.4) * r, r * 0.36, color)
			for toe in [[-0.65, -0.3], [0.0, -0.75], [0.65, -0.3]]:
				on.draw_line(at + Vector2(0, 0.3) * r, at + Vector2(toe[0], toe[1]) * r, color, r * 0.3)
				on.draw_circle(at + Vector2(toe[0], toe[1]) * r, r * 0.15, color)
		"tech":
			on.draw_rect(Rect2(at - Vector2(0.5, 0.5) * r, Vector2(1, 1) * r), color)
			on.draw_rect(Rect2(at - Vector2(0.24, 0.24) * r, Vector2(0.48, 0.48) * r), Color(0, 0, 0, 0.6))
			for k in [-0.3, 0.0, 0.3]:
				on.draw_line(at + Vector2(k, -0.85) * r, at + Vector2(k, 0.85) * r, color, w * 0.8)
				on.draw_line(at + Vector2(-0.85, k) * r, at + Vector2(0.85, k) * r, color, w * 0.8)

		"gear":
			for k in 8:
				var way := Vector2.from_angle(TAU / 8.0 * k)
				on.draw_line(at + way * r * 0.5, at + way * r * 0.95, color, r * 0.32)
			# A ring, so that whatever is behind shows through the hole.
			on.draw_arc(at, r * 0.49, 0.0, TAU, 32, color, r * 0.42, true)
		"sound", "muted":
			on.draw_colored_polygon(_points(at, r, [[-0.9, -0.3], [-0.5, -0.3], [-0.05, -0.75], [-0.05, 0.75], [-0.5, 0.3], [-0.9, 0.3]]), color)
			if kind == "sound":
				for size in [0.4, 0.75]:
					on.draw_arc(at + Vector2(0.05, 0) * r, r * size, -0.8, 0.8, 12, color, w)
			else:
				on.draw_line(at + Vector2(0.25, -0.3) * r, at + Vector2(0.85, 0.3) * r, color, w)
				on.draw_line(at + Vector2(0.25, 0.3) * r, at + Vector2(0.85, -0.3) * r, color, w)
		"pencil":
			on.draw_colored_polygon(_points(at, r, [[-0.6, 0.25], [0.35, -0.7], [0.7, -0.35], [-0.25, 0.6]]), color)
			on.draw_colored_polygon(_points(at, r, [[-0.7, 0.4], [-0.4, 0.7], [-0.9, 0.9]]), color)
		"mystery", "event", "help":
			on.draw_arc(at + Vector2(0, -0.35) * r, r * 0.42, -PI, PI * 0.5, 16, color, r * 0.26)
			on.draw_line(at + Vector2(0, 0.05) * r, at + Vector2(0, 0.36) * r, color, r * 0.26)
			on.draw_circle(at + Vector2(0, 0.76) * r, r * 0.17, color)


static func _points(at: Vector2, r: float, places: Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for p in places:
		out.append(at + Vector2(p[0], p[1]) * r)
	return out
