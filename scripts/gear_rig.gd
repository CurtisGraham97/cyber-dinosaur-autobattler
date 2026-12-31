class_name GearRig
extends RefCounted
# Puts a dino's attachments on its model: a pair of guns on arms either side of the torso,
# armour draped over the back between them, shield emitters above the hips and flesh tanks
# low on the flanks, so all of them fit at once. Bombs ride on the shoulders, or under a flyer. The parts, their origins and units come from assets/models/gear/source/build_gear.py.

const MODEL := "res://assets/models/gear/%s/%s_%d.glb"
const TECH_MODEL := "res://assets/models/gear/tech/%s.glb"
const BONE := "mount_weapon"
# Dinos whose implant also plates part of the body, and the bone that part moves with. The
# model is in the dino's own metres, where it sits at rest.
const PLATED := {"trike": "head"}
const PLATING := "res://assets/models/%s/%s_implant.glb"
# Bosses with a part of their own: its model, made like the plating, the bone it moves with, and
# the boss's bones.
const BOSS_PARTS := {"Ironhorn": ["res://assets/models/trike/ironhorn.glb", "head", "res://assets/models/trike/ironhorn_bones.glb"]}
# How square the armour's arch is, as in build_gear.py.
const SQUARE := 2.4

# Each dino's back, measured by assets/models/gear/source/measure_bodies.gd. In the model's
# metres from the mount bone. "arches" run from back to front: [x, top, half width] of the
# body there. "high" is how far down from the top it is widest. The rest are fractions of
# "length", and override SEAT below.
const BODIES := {
	"compy": {"length": 1.00, "high": 0.048, "arches": [[-0.129, 0.0, 0.045], [-0.085, 0.002, 0.046], [-0.04, 0.001, 0.043], [0.005, -0.005, 0.042], [0.05, -0.018, 0.043]]},
	"raptor": {"length": 5.55, "high": 0.353, "arches": [[-0.722, -0.209, 0.378], [-0.5, -0.121, 0.391], [-0.278, -0.063, 0.394], [-0.056, -0.039, 0.403], [0.167, -0.073, 0.427]]},
	"ankylo": {"length": 6.97, "high": 0.646, "arches": [[-1.394, -0.303, 0.853], [-0.819, -0.164, 0.927], [-0.244, -0.092, 0.988], [0.331, -0.269, 0.959], [0.906, -0.396, 0.9]]},
	"stego": {"length": 9.20, "high": 0.599, "arches": [[-1.379, -0.144, 0.873], [-0.874, -0.131, 0.862], [-0.368, -0.271, 0.837], [0.138, -0.523, 0.778], [0.644, -0.914, 0.716]]},
	"ptera": {"length": 2.40, "high": 0.148, "arches": [[-0.408, -0.012, 0.224], [-0.252, -0.053, 0.208], [-0.096, -0.026, 0.207], [0.06, 0.016, 0.217], [0.216, -0.01, 0.213]], "gun": 0.34, "drop": 2.5, "tilt": -20.0, "belly": 2.7, "bomb": 0.3},
	"dilo": {"length": 6.26, "high": 0.266, "arches": [[-0.814, -0.01, 0.323], [-0.532, 0.012, 0.323], [-0.25, 0.013, 0.305], [0.031, -0.016, 0.303], [0.313, -0.1, 0.325]]},
	"pachy": {"length": 4.50, "high": 0.305, "arches": [[-0.721, -0.079, 0.407], [-0.496, -0.034, 0.405], [-0.27, -0.012, 0.39], [-0.045, -0.033, 0.366], [0.18, -0.09, 0.342]]},
	"trike": {"length": 9.50, "high": 0.833, "arches": [[-1.900, -0.574, 0.769], [-1.211, -0.240, 0.919], [-0.523, -0.073, 0.988], [0.166, -0.069, 0.976], [0.855, -0.211, 0.951]]},
	"spino": {"length": 14.55, "high": 0.985, "arches": [[-2.765, -0.208, 0.920], [-2.056, -0.051, 0.886], [-1.346, -0.024, 0.859], [-0.637, -0.107, 0.895], [0.073, -0.150, 0.929]]},
	"brachio": {"length": 21.97, "high": 1.343, "arches": [[-3.735, -1.393, 1.874], [-2.307, -0.81, 1.96], [-0.879, -0.277, 2.002], [0.549, -0.168, 1.943], [1.977, -0.254, 1.886]]},
	"trex": {"length": 11.99, "high": 0.608, "arches": [[-2.038, -0.172, 0.75], [-1.229, -0.029, 0.852], [-0.42, -0.052, 0.869], [0.39, -0.145, 0.834], [1.199, -0.333, 0.821]]},
}

# Where things sit unless a dino says otherwise, as fractions of its length: the size of
# each gun and where its middle is, and the size of the emitters and tanks. "drop" is how far
# the guns' undersides are below the back, as a share of "high". "tilt" aims them down, in
# degrees, for flyers that hover nose up. "belly" slings bombs that share of "high" below the
# back instead of on top.
const SEAT := {"gun": 0.24, "ahead": -0.04, "drop": 0.35, "emitter": 0.17, "tank": 0.145, "tilt": 0.0, "bomb": 0.13}
# Rockets are a boxy lot, so they are made a little smaller than the other guns.
const ROCKETS := 0.85
# Space between a gun and the body, and how far tanks move down for guns, by length.
const GAP := 0.012
const TANK_DROP := 0.03
# Dinos and gear mark where they are drawn with this, so a dino's see-through copy leaves them alone.
const STENCIL := 1


# Attach every item in `gear` to a dino's model, before the model is scaled or posed.
# Returns the height of the weapon's top in the model's metres, or 0 with no weapon.
static func attach(model: Node3D, id: String, gear: Dictionary) -> float:
	if gear.is_empty() or not BODIES.has(id):
		return 0.0
	var skeletons := model.find_children("*", "Skeleton3D", true, false)
	if skeletons.is_empty():
		return 0.0
	var skeleton: Skeleton3D = skeletons[0]
	var bone := skeleton.find_bone(BONE)
	if bone == -1:
		return 0.0
	var follower := BoneAttachment3D.new()
	follower.name = "Gear"
	skeleton.add_child(follower)
	follower.bone_name = BONE
	# Undo the bone's own axes at rest, so gear faces the way the model does.
	var rest := skeleton.get_bone_global_rest(bone)
	# Where the skeleton will put it, for anyone measuring the gear before then.
	follower.transform = rest
	var node: Node3D = skeleton
	while node != model:
		rest = node.transform * rest
		node = node.get_parent()
	var holder := Node3D.new()
	holder.transform = rest.affine_inverse() * Transform3D(Basis.IDENTITY, rest.origin)
	follower.add_child(holder)

	if gear.has("implant") and PLATED.has(id):
		_hang(model, skeleton, PLATED[id], PLATING % [id, id], "Plating")

	var body: Dictionary = SEAT.merged(BODIES[id], true)
	var top := 0.0
	for item in gear:
		var path: String = MODEL % [item, item, gear[item]]
		if not ResourceLoader.exists(path):
			continue
		var scene: Node3D = load(path).instantiate()
		scene.name = item
		holder.add_child(scene)
		_mark(scene)
		match item:
			"armour":
				_fit_armour(scene, body)
			"shield":
				_fit_shield(scene, body)
			"flesh":
				_fit_tanks(scene, body, gear.has("armour"), Gear.weapon(gear) != "")
			"bomb":
				_fit_bombs(scene, body, gear.has("armour"))
			"implant":
				_fit_implant(scene, body, gear.has("armour"))
			_:
				top = rest.origin.y + _fit_weapon(scene, body, ROCKETS if item == "rockets" else 1.0)
	return top


# Give a boss the part that goes with its name, if it has one.
static func attach_boss_part(model: Node3D, boss: String) -> void:
	var skeletons := model.find_children("*", "Skeleton3D", true, false)
	if BOSS_PARTS.has(boss) and not skeletons.is_empty():
		_hang(model, skeletons[0], BOSS_PARTS[boss][1], BOSS_PARTS[boss][0], "BossPart")


# Something over a part of the body, such as plates on the trike's frill, that moves with its bone.
static func _hang(model: Node3D, skeleton: Skeleton3D, bone_name: String, path: String, title: String) -> void:
	var bone := skeleton.find_bone(bone_name)
	if bone == -1 or not ResourceLoader.exists(path):
		return
	var follower := BoneAttachment3D.new()
	follower.name = title
	skeleton.add_child(follower)
	follower.bone_name = bone_name
	var rest := skeleton.get_bone_global_rest(bone)
	follower.transform = rest
	var node: Node3D = skeleton
	while node != model:
		rest = node.transform * rest
		node = node.get_parent()
	var scene: Node3D = load(path).instantiate()
	# Back to where the model itself starts.
	scene.transform = rest.affine_inverse()
	follower.add_child(scene)
	_mark(scene)


# Dinos of a kind share these materials, so this only has work to do the first time.
static func _mark(scene: Node3D) -> void:
	for part: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var material := part.mesh.surface_get_material(i) as BaseMaterial3D
			if material != null and material.stencil_mode != BaseMaterial3D.STENCIL_MODE_CUSTOM:
				material.stencil_mode = BaseMaterial3D.STENCIL_MODE_CUSTOM
				material.stencil_flags = BaseMaterial3D.STENCIL_FLAG_WRITE
				material.stencil_compare = BaseMaterial3D.STENCIL_COMPARE_ALWAYS
				material.stencil_reference = STENCIL


# A gun either side of the torso, each on an arm from the skin. Returns how far their tops
# are above the mount.
static func _fit_weapon(scene: Node3D, body: Dictionary, scale: float) -> float:
	var length: float = body["length"]
	var size: float = body["gun"] * length * scale
	var x: float = body["ahead"] * length
	var gun: MeshInstance3D = scene.get_node("gun")
	var post: Node3D = scene.get_node("post")
	var box := gun.get_aabb()
	# The widest part of the body alongside the gun.
	var widest := 0.0
	for arch in body["arches"]:
		widest = maxf(widest, arch[2])
	var y: float = _arch_at(body, x)[0] - body["drop"] * body["high"]
	var out := widest * 1.06 + GAP * length + maxf(box.end.z, -box.position.z) * size
	for side in [-1.0, 1.0]:
		var a_gun: Node3D = gun if side < 0.0 else gun.duplicate()
		var arm: Node3D = post if side < 0.0 else post.duplicate()
		if side > 0.0:
			a_gun.name = "gun_right"
			arm.name = "arm_right"
			scene.add_child(a_gun)
			scene.add_child(arm)
		a_gun.transform = Transform3D(Basis(Vector3.BACK, deg_to_rad(body["tilt"])).scaled(Vector3.ONE * size), Vector3(x, y, side * out))
		# The arm starts just inside the skin and ends in the gun's underside.
		var from := Vector3(x, y - 0.25 * body["high"], side * widest * 0.8)
		var reach := Vector3(x, y + 0.03 * size, side * out) - from
		var along := reach.normalized()
		arm.transform = Transform3D(Basis(Vector3.RIGHT * size, reach, Vector3.RIGHT.cross(along) * size), from)
	return y + box.end.y * size

# One band over each measured arch. Lower tiers have fewer, around the middle.
static func _fit_armour(scene: Node3D, body: Dictionary) -> void:
	var arches: Array = body["arches"]
	var high: float = body["high"]
	var pitch: float = (arches[-1][0] - arches[0][0]) / (arches.size() - 1)
	var count := scene.get_child_count()
	for i in count:
		var x: float = lerpf(arches[0][0], arches[-1][0], 0.5) + (i - (count - 1) / 2.0) * pitch
		var arch := _arch_at(body, x)
		var slope: float = (_arch_at(body, x + pitch)[0] - _arch_at(body, x - pitch)[0]) / (2.0 * pitch)
		var band: Node3D = scene.get_node("band_%d" % i)
		# Plates are 0.84 long, and just overlap.
		band.transform = Transform3D(Basis(Vector3.BACK, atan(slope)) * Basis.from_scale(Vector3(pitch * 1.16, high, arch[1])),
			Vector3(x, arch[0] - high, 0))


# A pylon on each side of the hips, behind the guns and rising above them.
static func _fit_shield(scene: Node3D, body: Dictionary) -> void:
	var arches: Array = body["arches"]
	var x: float = arches[0][0]
	_place_pair(scene, body, x, 28.0, 1.0, body["emitter"] * body["length"])


# Tanks hang at the widest point, outside any armour, and lower to make room for guns.
static func _fit_tanks(scene: Node3D, body: Dictionary, armoured: bool, armed: bool) -> void:
	var arches: Array = body["arches"]
	_place_pair(scene, body, lerpf(arches[0][0], arches[-1][0], 0.42), 90.0, 1.18 if armoured else 1.0, body["tank"] * body["length"])
	if armed:
		for side in ["left", "right"]:
			scene.get_node(side).position.y -= TANK_DROP * body["length"]


# A bomb either side of the ridge, ahead of everything else.
static func _fit_bombs(scene: Node3D, body: Dictionary, armoured: bool) -> void:
	var arches: Array = body["arches"]
	var size: float = body["bomb"] * body["length"]
	if not body.has("belly"):
		_place_pair(scene, body, lerpf(arches[0][0], arches[-1][0], 0.9), 38.0, 1.0, size)
		if armoured:
			for side in ["left", "right"]:
				scene.get_node(side).position.y += 0.12 * body["high"]
		return
	var x: float = lerpf(arches[0][0], arches[-1][0], 0.5)
	var arch := _arch_at(body, x)
	for side in [["left", -1.0], ["right", 1.0]]:
		var part: Node3D = scene.get_node(side[0])
		# Upside down, side by side.
		part.transform = Transform3D(Basis(Vector3.RIGHT, PI).scaled(Vector3.ONE * size),
				Vector3(x, arch[0] - body["belly"] * body["high"], side[1] * size * 0.3))


# A module on the ridge between the shoulders, ahead of the armour.
static func _fit_implant(scene: Node3D, body: Dictionary, armoured: bool) -> void:
	var x: float = body["arches"][-1][0]
	var y: float = _arch_at(body, x)[0] + (0.08 * body["high"] if armoured else 0.0)
	var part: Node3D = scene.get_node("module")
	part.transform = Transform3D(Basis.from_scale(Vector3.ONE * body["bomb"] * 0.8 * body["length"]), Vector3(x, y, 0))


# Put "left" and "right" on the skin, at an angle around the body from its top.
static func _place_pair(scene: Node3D, body: Dictionary, x: float, degrees: float, out: float, size: float) -> void:
	var arch := _arch_at(body, x)
	var angle := deg_to_rad(degrees)
	var y: float = arch[0] - body["high"] * (1.0 - pow(maxf(cos(angle), 0.0), 2.0 / SQUARE))
	var z: float = arch[1] * pow(sin(angle), 2.0 / SQUARE) * out
	for side in [["left", -1.0], ["right", 1.0]]:
		var part: Node3D = scene.get_node(side[0])
		part.transform = Transform3D(Basis.from_scale(Vector3.ONE * size), Vector3(x, y, z * side[1]))


# The body's [top, half width] at any x, from the arches on either side of it.
static func _arch_at(body: Dictionary, x: float) -> Array:
	var arches: Array = body["arches"]
	for i in range(1, arches.size()):
		if x <= arches[i][0] or i == arches.size() - 1:
			var a: Array = arches[i - 1]
			var b: Array = arches[i]
			var t := (x - float(a[0])) / (float(b[0]) - float(a[0]))
			# Past either end, carry on along the slope but keep the width.
			return [lerpf(a[1], b[1], t), lerpf(a[2], b[2], clampf(t, 0.0, 1.0))]
	return [0.0, 1.0]
