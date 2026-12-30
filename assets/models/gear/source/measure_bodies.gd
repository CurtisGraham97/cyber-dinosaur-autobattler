extends SceneTree
# Measures each dino's back for GearRig.BODIES: fits the armour's arch to the body at five
# places along it, relative to the mount bone, and prints the rows to paste in.
#   godot --headless --path . --script assets/models/gear/source/measure_bodies.gd

# How square the arch is, as in build_gear.py.
const SQUARE := 2.4
# Length in metres (0 = measure it; a flyer's box is all wing), then as fractions of that:
# where the armour starts and ends, and how far down to look for the widest point.
const SPAN := {
	"compy": [0.0, -0.13, 0.05, 0.10], "raptor": [0.0, -0.13, 0.03, 0.11], "ankylo": [0.0, -0.20, 0.13, 0.15],
	"stego": [0.0, -0.15, 0.07, 0.17], "ptera": [2.4, -0.17, 0.09, 0.22], "dilo": [0.0, -0.13, 0.05, 0.10],
	"pachy": [0.0, -0.16, 0.04, 0.13], "trike": [0.0, -0.20, 0.09, 0.16], "spino": [0.0, -0.19, 0.005, 0.12],
	"brachio": [0.0, -0.17, 0.09, 0.14], "trex": [0.0, -0.17, 0.10, 0.13],
}


func _initialize() -> void:
	for id in SPAN:
		_measure(id)
	quit()


func _measure(id: String) -> void:
	var model: Node3D = load("res://assets/models/%s/%s.glb" % [id, id]).instantiate()
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	var mount := skeleton.get_bone_global_rest(skeleton.find_bone("mount_weapon")).origin
	var points := PackedVector3Array()
	var box := AABB()
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		box = node.get_aabb() if box.size == Vector3.ZERO else box.merge(node.get_aabb())
		for s in node.mesh.get_surface_count():
			var arrays := node.mesh.surface_get_arrays(s)
			var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			# Sample inside the triangles too, or big ones leave gaps.
			for i in range(0, index.size(), 3):
				var a := v[index[i]] - mount
				var b := v[index[i + 1]] - mount
				var c := v[index[i + 2]] - mount
				points.append_array([a, (a + b) / 2.0, (b + c) / 2.0, (a + c) / 2.0, (a + b + c) / 3.0])
	model.free()

	var span: Array = SPAN[id]
	var length: float = span[0] if span[0] > 0.0 else box.size.x
	var flyer: bool = span[0] > 0.0
	var rows := []
	for k in 5:
		var x: float = lerpf(span[1], span[2], k / 4.0) * length
		var near := []
		var widest := {}  # by depth, in hundredths of the length
		for p in points:
			if absf(p.x - x) > 0.012 * length:
				continue
			near.append(p)
			# Look under a flyer's wings.
			if p.y > -span[3] * length and not (flyer and (absf(p.z) > 0.12 * length or p.y > -0.05 * length)):
				var depth := floori(p.y / (0.01 * length))
				widest[depth] = maxf(widest.get(depth, 0.0), absf(p.z))
		var wide: float = widest.values().max()
		var middle := -INF
		for depth in widest:
			if widest[depth] > wide * 0.94:
				middle = maxf(middle, (depth + 0.5) * 0.01 * length)
		# The arch passes just over the shoulders, ignoring any sail or plates along the ridge.
		var heights := []
		for p in near:
			var across := absf(p.z) / wide
			if across > 0.4 and across < 0.85 and p.y > middle:
				heights.append((p.y - middle) / pow(1.0 - pow(across, SQUARE), 1.0 / SQUARE))
		heights.sort()
		var high: float = 0.05 * length if heights.is_empty() else heights[int(heights.size() * 0.93)]
		rows.append([x, middle + high, wide, high])

	# Even out the measurements, so neighbouring plates line up.
	var wides := rows.map(func(r: Array) -> float: return r[2])
	var highs := rows.map(func(r: Array) -> float: return r[3])
	var typical := wides.duplicate()
	typical.sort()
	highs.sort()
	var out := []
	for i in 5:
		var wide := 0.0
		for j in [i - 1, i, i, i + 1]:
			wide += minf(wides[clampi(j, 0, 4)], typical[2] * 1.12) / 4.0
		out.append("[%.3f, %.3f, %.3f]" % [rows[i][0], rows[i][1], wide])
	print("\t\"%s\": {\"length\": %.2f, \"high\": %.3f, \"arches\": [%s]}," % [id, length,
		clampf(highs[2], typical[2] * 0.7, typical[2] * 1.1), ", ".join(out)])