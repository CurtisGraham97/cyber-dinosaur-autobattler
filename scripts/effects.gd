class_name Effects
extends Node3D
# Shots in flight, muzzle flashes and explosions, in world metres. The models come from
# assets/models/fx/source/build_fx.py, which lists the parts an explosion can have; each kind
# of part moves in its own way, in `_pose`. Nothing here affects the rules.

const MODEL := "res://assets/models/fx/%s.glb"
# How each weapon fires, and "acid" for what a dilo spits. Lists are by weapon tier. "speed" is
# in metres a second, or "time" is how long it always takes. Every gun fires "volleys" times,
# "gap" seconds apart. "size" is the length of a shot and "blast" the radius of its impact, in
# metres. "arc" is how high it is lobbed, and "scatter" how far apart shots land. A gun with a
# "beam" fires that for so many seconds in place of a shot, "size" metres wide, after gathering
# power for "charge" seconds; both are as long as they take in its sound.
const SHOTS := {
	"laser": {"speed": 75.0, "volleys": [1, 2, 3], "gap": 0.08, "size": [2.8, 3.2, 3.8], "blast": [2.0, 2.3, 2.8], "arc": 0.0, "scatter": 0.5},
	# As long as the launch takes in its sound.
	"rockets": {"time": 0.34, "volleys": [1, 2, 3], "gap": 0.09, "size": [1.8, 2.0, 2.2], "blast": [3.4, 3.8, 4.3], "arc": 2.2, "scatter": 1.3},
	"shredder": {"speed": 80.0, "volleys": [4, 5, 7], "gap": 0.05, "size": [1.6, 1.8, 2.0], "blast": [1.3, 1.5, 1.7], "arc": 0.0, "scatter": 1.2},
	"plasma": {"charge": 0.8, "beam": 0.5, "time": 0.06, "volleys": [1, 1, 1], "gap": 0.0, "size": [0.5, 0.65, 0.85], "blast": [2.4, 2.9, 3.6], "arc": 0.0, "scatter": 0.3},
	"acid": {"speed": 30.0, "volleys": [1, 1, 1], "gap": 0.0, "size": [2.3, 2.3, 2.3], "blast": [2.4, 2.4, 2.4], "arc": 2.4, "scatter": 0.0},
}
# These only kick up dust when they hit the ground.
const DRY := ["laser", "shredder"]
const LIFE := 1.3
# How long a splat stays on the ground.
const POOL_LIFE := 3.0

# A beam, brightest along its middle, with pulses racing down it. Runs along y.
const BEAM_SHADER := "
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled;
uniform vec3 color : source_color;
uniform float power = 1.0;
uniform float reach = 10.0;

void fragment() {
	// How near the middle this is, whichever way it is seen from.
	vec3 along = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec3 side = normalize(cross(along, VIEW));
	float middle = sqrt(max(1.0 - pow(dot(NORMAL, side), 2.0), 0.0));
	float run = UV.y * 2.0 * reach;
	float pulse = 0.75 + 0.25 * sin(run * 2.2 + TIME * 70.0) * sin(run * 0.9 + TIME * 43.0);
	float core = smoothstep(0.90, 0.985, middle);
	ALBEDO = mix(color * (0.6 + 0.6 * pulse), vec3(1.0), core);
	ALPHA = clamp((pow(middle, 2.0) * 0.9 + core) * power, 0.0, 1.0);
}
"
# A ball of light: white in the middle, fading to nothing at the edge.
const ORB_SHADER := "
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled;
uniform vec3 color : source_color;

void fragment() {
	float middle = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float core = smoothstep(0.84, 0.96, middle);
	ALBEDO = mix(color, vec3(1.0), core);
	ALPHA = clamp(pow(middle, 2.0) * 0.9 + core, 0.0, 1.0);
}
"
# How many specks of light a gun draws in while it charges, and from how far, in metres.
const MOTES := 14
const DRAW := 2.6

static var _scenes := {}
static var _shaders := {}


# Fire a dino's weapon at another, or what it spits. Returns when the damage should show.
func shoot(u: Unit, target: Unit, hit: bool, kind := "") -> void:
	if kind == "":
		kind = u.fighter.weapon if u.fighter.weapon != "" else "acid"
	var how: Dictionary = SHOTS[kind]
	var tier := maxi(u.fighter.weapon_tier, 1) - 1
	var from := muzzles(u.figure, kind)
	var to := _landing(u, target, hit)
	var time: float = how["time"] if how.has("time") else clampf(from[0].distance_to(to) / how["speed"], 0.09, 0.6)
	var ground := target.figure.position if hit else to
	for volley in how["volleys"][tier]:
		for i in from.size():
			var off: Vector3 = Vector3(randf_range(-1, 1), randf_range(-0.5, 0.5) if hit else 0.0, randf_range(-1, 1)) * how["scatter"]
			if how.has("beam"):
				_beam(kind, tier, from[i], to + off, hit, ground, i == 0)
			else:
				_fly(kind, tier, from[i], to + off, time, volley * how["gap"] + i * how["gap"] * 0.5, hit, ground, volley == 0 and i == 0)
	await get_tree().create_timer(time, false).timeout


# Gather power at the end of each gun, for as long as its weapon takes to charge.
func charge(u: Unit) -> void:
	var kind := u.fighter.weapon
	var color: Color = Gear.ITEMS[kind]["color"]
	var wide: float = SHOTS[kind]["size"][u.fighter.weapon_tier - 1]
	var time: float = SHOTS[kind]["charge"]
	for i in muzzles(u.figure, kind).size():
		var node := Node3D.new()
		add_child(node)
		var orb := _orb(node, color)
		var light := _light(node, color)
		var motes := []
		for k in MOTES:
			motes.append({"node": _orb(node, color), "way": Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized(), "from": randf()})
		var gather := create_tween()
		gather.tween_method(func(t: float) -> void:
			if not is_instance_valid(u) or not is_instance_valid(u.figure):
				node.visible = false
				return
			# The guns sway with the dino.
			node.position = muzzles(u.figure, kind)[i]
			# Swells, trembling more and more, then draws tight just before it goes.
			var full := pow(t, 1.4) * (1.0 - 0.45 * smoothstep(0.9, 1.0, t))
			orb.scale = Vector3.ONE * wide * (0.3 + 1.8 * full) * (1.0 + 0.14 * t * sin(t * 95.0))
			light.light_energy = 5.0 * full
			for mote: Dictionary in motes:
				# Round and round, faster as it fills up.
				var x := fposmod(mote["from"] + t * (1.5 + 1.5 * t), 1.0)
				var in_time := 1.0 - smoothstep(0.85, 0.95, t)
				mote["node"].position = (mote["way"] as Vector3).rotated(Vector3.UP, x * 2.0) * DRAW * pow(1.0 - x, 1.6)
				mote["node"].scale = Vector3.ONE * maxf(wide * 0.42 * sin(x * PI) * in_time, 0.001)
			, 0.0, 1.0, time)
		gather.tween_callback(node.queue_free)


# A bright beam that hits at once, burns for a moment and thins away.
func _beam(kind: String, tier: int, from: Vector3, to: Vector3, hit: bool, ground: Vector3, first: bool) -> void:
	var how: Dictionary = SHOTS[kind]
	var color: Color = Gear.ITEMS[kind]["color"]
	var wide: float = how["size"][tier]
	var length := from.distance_to(to)
	var way := (to - from) / maxf(length, 0.01)
	var node := Node3D.new()
	node.transform = Transform3D(Basis(Quaternion(Vector3.UP, way)), from)
	add_child(node)
	var tube := CylinderMesh.new()
	tube.top_radius = 1.0
	tube.bottom_radius = 1.0
	tube.height = length
	tube.cap_top = false
	tube.cap_bottom = false
	tube.radial_segments = 24
	var material := _light_material(BEAM_SHADER, color)
	material.set_shader_parameter("reach", length)
	var beam := _glowing(node, tube, material)
	beam.position.y = length * 0.5
	var ends := [_orb(node, color), _orb(node, color)]
	ends[1].position.y = length
	var light := _light(node, color)
	light.position.y = length
	_flash(kind, from, way, 2.4 + 0.4 * tier)
	blast(kind, to, how["blast"][tier] * (1.0 if first else 0.72) * (1.0 if hit else 0.8), ground if hit else to)
	var burn := create_tween()
	burn.tween_method(func(t: float) -> void:
		# Bursts out wide, settles, then thins to a thread.
		var open := smoothstep(0.0, 0.05, t) * (1.0 + 0.9 * (1.0 - smoothstep(0.05, 0.25, t))) * (1.0 - smoothstep(0.6, 1.0, t))
		var flicker := open * (1.0 + 0.10 * sin(t * 120.0))
		beam.scale = Vector3(maxf(wide * flicker, 0.001), 1.0, maxf(wide * flicker, 0.001))
		material.set_shader_parameter("power", 1.0 - smoothstep(0.75, 1.0, t))
		ends[0].scale = Vector3.ONE * maxf(wide * 1.7 * flicker, 0.001)
		ends[1].scale = Vector3.ONE * maxf(wide * 2.4 * flicker, 0.001)
		light.light_energy = 9.0 * open
		, 0.0, 1.0, how["beam"])
	burn.tween_callback(node.queue_free)


func _orb(parent: Node3D, color: Color) -> MeshInstance3D:
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 20
	ball.rings = 10
	var orb := _glowing(parent, ball, _light_material(ORB_SHADER, color))
	orb.scale = Vector3.ONE * 0.001
	return orb


static func _glowing(parent: Node3D, mesh: Mesh, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)
	return node


static func _light(parent: Node3D, color: Color) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.light_color = color
	light.light_energy = 0.0
	light.omni_range = 9.0
	parent.add_child(light)
	return light


static func _light_material(code: String, color: Color) -> ShaderMaterial:
	if not _shaders.has(code):
		_shaders[code] = Shader.new()
		_shaders[code].code = code
	var material := ShaderMaterial.new()
	material.shader = _shaders[code]
	# Deeper than the gun's own colour, which looks white when it glows.
	material.set_shader_parameter("color", Color.from_hsv(color.h, minf(color.s * 1.6, 1.0), color.v))
	# Over shields and the see-through copies of dinos.
	material.render_priority = 1
	return material


# Where shots leave a dino: the end of each gun, or its mouth.
static func muzzles(figure: Figure, kind: String) -> Array[Vector3]:
	var out: Array[Vector3] = []
	var gear := figure.find_child(kind, true, false)
	if gear != null:
		for part in ["gun", "gun_right"]:
			var gun := gear.get_node_or_null(part) as MeshInstance3D
			if gun != null:
				var box := gun.get_aabb()
				out.append(gun.global_transform * Vector3(box.end.x, box.get_center().y, box.get_center().z))
	if out.is_empty():
		for skeleton: Skeleton3D in figure.find_children("*", "Skeleton3D", true, false):
			var jaw := skeleton.find_bone("jaw")
			if jaw != -1:
				out.append(skeleton.global_transform * skeleton.get_bone_global_pose(jaw).origin)
				break
	if out.is_empty():
		out.append(figure.global_position + Vector3(0, figure.height * 0.7, 0))
	return out


# In front of the middle of a target, as the camera sees it, so that its body doesn't hide the
# impact. For a miss, the ground a little past it to one side.
func _landing(u: Unit, target: Unit, hit: bool) -> Vector3:
	var board := get_parent() as Board
	var feet := target.figure.position
	if hit:
		return feet + Vector3(0, lerpf(target.figure.lift, target.figure.height, 0.55), 0) + board.camera.basis.z * (target.figure.height - target.figure.lift) * 0.7
	var along := feet - u.figure.position
	along.y = 0.0
	along = along.normalized()
	var past := feet + along * 3.4 + along.cross(Vector3.UP) * (1.8 if randf() < 0.5 else -1.8)
	var hex := Hex.from_point(Vector2(past.x, past.z))
	past.y = board.terrain.heights.get(hex, feet.y)
	return past


func _fly(kind: String, tier: int, from: Vector3, to: Vector3, time: float, delay: float, hit: bool, ground: Vector3, first: bool) -> void:
	var how: Dictionary = SHOTS[kind]
	var shot := _make("shot_" + kind)
	shot.visible = false
	add_child(shot)
	var size: float = how["size"][tier]
	var dropped := [0.0]
	var move := func(t: float) -> void:
		var at := _along(from, to, how["arc"], t)
		var way := (_along(from, to, how["arc"], t + 0.02) - at).normalized()
		shot.transform = Transform3D(Basis(Quaternion(Vector3.RIGHT, way)).scaled(Vector3.ONE * size), at)
		if kind == "rockets" and t - dropped[0] > 0.13:
			dropped[0] = t
			_leave_smoke(at - way * size * 0.6, size * 0.45)
	var flight := create_tween()
	flight.tween_interval(delay)
	flight.tween_callback(func() -> void:
		move.call(0.0)
		shot.visible = true
		if kind != "acid":
			_flash(kind, from, (to - from).normalized(), 1.7 + 0.35 * tier))
	flight.tween_method(move, 0.0, 1.0, time)
	flight.tween_callback(func() -> void:
		shot.queue_free()
		var wide: float = how["blast"][tier] * (1.0 if first else 0.72)
		if hit:
			blast(kind, to, wide, ground)
		else:
			blast("dust" if kind in DRY else kind, to, wide * 0.8, to))


static func _along(from: Vector3, to: Vector3, arc: float, t: float) -> Vector3:
	return from.lerp(to, t) + Vector3(0, 4.0 * arc * t * (1.0 - t), 0)


func _flash(kind: String, at: Vector3, way: Vector3, size: float) -> void:
	var node := _make("muzzle_" + kind)
	node.transform = Transform3D(Basis(Quaternion(Vector3.RIGHT, way)), at)
	node.scale = Vector3.ONE * 0.1
	add_child(node)
	var pop := create_tween()
	pop.tween_property(node, "scale", Vector3.ONE * size, 0.05)
	pop.tween_property(node, "scale", Vector3.ONE * 0.05, 0.09)
	pop.tween_callback(node.queue_free)


func _leave_smoke(at: Vector3, size: float) -> void:
	var node := _make("trail")
	node.position = at
	node.scale = Vector3.ONE * size
	add_child(node)
	var fade := create_tween()
	fade.tween_property(node, "scale", Vector3.ONE * size * 1.6, 0.16)
	fade.tween_property(node, "scale", Vector3.ONE * 0.05, 0.34)
	fade.parallel().tween_property(node, "position:y", at.y + 0.8, 0.34)
	fade.tween_callback(node.queue_free)


# A bomb falling from one point to another, nose down.
func drop_bomb(from: Vector3, to: Vector3) -> void:
	var bomb := _make("shot_bomb")
	bomb.position = from
	bomb.scale = Vector3.ONE * 2.2
	add_child(bomb)
	var fall := create_tween()
	fall.tween_property(bomb, "position", to, 0.35).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	fall.parallel().tween_property(bomb, "rotation:z", -PI / 2.0, 0.25)
	await fall.finished
	bomb.queue_free()


# An explosion with a radius in metres. `kind` is a blast_ model: a weapon's id, or "acid",
# "dust", "bomb" or "kamikaze". A splat goes on the ground below, or
# else at the point itself.
func blast(kind: String, point: Vector3, size: float, ground := Vector3.INF) -> void:
	var node := _make("blast_" + kind)
	node.position = point
	node.scale = Vector3.ONE * size
	node.rotation.y = randf_range(-0.35, 0.35)
	add_child(node)
	var parts := []
	var life := LIFE
	for part: MeshInstance3D in node.get_children():
		var words := part.name.split("_")
		if words[0] == "ring":
			part.material_override = _see_through(part)
		elif words[0] == "pool":
			part.global_position = (ground if ground.is_finite() else point) + Vector3(0, 0.3, 0)
			life = POOL_LIFE
		parts.append({"node": part, "kind": words[0], "i": int(words[1]) if words.size() > 1 else 0, "home": part.position,
				"spin": Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()})
	_pose(0.0, parts)
	var play := create_tween()
	play.tween_method(_pose.bind(parts), 0.0, life, life)
	play.tween_callback(node.queue_free)


# Where every part of an explosion is, some seconds in.
static func _pose(t: float, parts: Array) -> void:
	for part: Dictionary in parts:
		var node: MeshInstance3D = part["node"]
		var home: Vector3 = part["home"]
		var i: int = part["i"]
		var size := 0.0
		match part["kind"]:
			"flash":
				size = minf(t / 0.05, 1.0) * (1.0 - clampf((t - 0.06) / 0.12, 0.0, 1.0))
			"fire":
				var x := clampf((t - 0.012 * i) / 0.55, 0.0, 1.0)
				size = _ease(x / 0.35) * (1.0 - pow(clampf((x - 0.4) / 0.6, 0.0, 1.0), 2.0))
				node.position = home * lerpf(0.35, 1.0, _ease(x / 0.5)) + Vector3(0, 0.2 * x, 0)
			"smoke":
				var x := clampf((t - 0.10 - 0.015 * i) / 0.95, 0.0, 1.0)
				size = _ease(x / 0.4) * (1.0 - pow(clampf((x - 0.45) / 0.55, 0.0, 1.0), 2.0))
				node.position = home * lerpf(0.4, 1.0, _ease(x / 0.5)) + Vector3(0, 0.5 * x, 0)
			"spark":
				var x := clampf(t / 0.30, 0.0, 1.0)
				size = 1.0 - x * x
				node.position = home * 1.15 * _ease(x)
			"shard":
				var x := clampf(t / 0.8, 0.0, 1.0)
				size = 1.0 - clampf((x - 0.75) / 0.25, 0.0, 1.0)
				node.position = Vector3(home.x * 1.3 * x, home.y * 3.4 * x - 2.6 * x * x, home.z * 1.3 * x)
				node.basis = Basis(part["spin"], x * 9.0)
			"arc":
				size = 1.0 if t < 0.42 and fmod(t * 14.0 + i * 0.37, 1.0) < 0.55 else 0.0
			"ring":
				var x := clampf(t / 0.42, 0.0, 1.0)
				size = lerpf(0.15, 1.15, _ease(x)) if x < 1.0 else 0.0
				(node.material_override as StandardMaterial3D).albedo_color.a = 1.0 - x * x
			"pool":
				size = _ease(t / 0.3) * (1.0 - clampf((t - POOL_LIFE + 0.5) / 0.5, 0.0, 1.0))
		node.visible = size > 0.02
		if node.visible:
			node.scale = Vector3.ONE * size


# Quick at first, then settling. Anything past 1 stays there.
static func _ease(x: float) -> float:
	return 1.0 - pow(1.0 - clampf(x, 0.0, 1.0), 3.0)


static func _see_through(part: MeshInstance3D) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.vertex_color_use_as_albedo = true
	return material


static func _make(id: String) -> Node3D:
	if not _scenes.has(id):
		_scenes[id] = load(MODEL % id)
		# Everybody shares the materials, so this lasts.
		var first: Node3D = _scenes[id].instantiate()
		for part: MeshInstance3D in first.find_children("*", "MeshInstance3D", true, false):
			for i in part.mesh.get_surface_count():
				var material := part.mesh.surface_get_material(i) as BaseMaterial3D
				# The painted colours, which importing doesn't always turn on.
				if material.resource_name.ends_with("_steel"):
					material.vertex_color_use_as_albedo = true
				# Fire and smoke are drawn as they are, not lit.
				if not id.begins_with("shot_") or id == "shot_acid":
					material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				# Keeps a dino's see-through copy from showing over it, as for gear.
				material.stencil_mode = BaseMaterial3D.STENCIL_MODE_CUSTOM
				material.stencil_flags = BaseMaterial3D.STENCIL_FLAG_WRITE
				material.stencil_compare = BaseMaterial3D.STENCIL_COMPARE_ALWAYS
				material.stencil_reference = GearRig.STENCIL
		first.free()
	var node: Node3D = _scenes[id].instantiate()
	for part: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node
