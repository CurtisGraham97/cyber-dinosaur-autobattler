class_name Portraits
extends Node
# Pictures of dinos, attachments and tech for the shops and army list, each photographed
# once from its 3D model.

const SIZE := Vector2i(192, 128)

var _textures := {}
# Studios set up since the last frame was drawn, and the picture each is for.
var _undeveloped := {}


# A dino with nothing on.
func texture(id: String) -> Texture2D:
	return dino_texture({"id": id})


# A dino wearing its gear: {id, gear}, such as a roster entry, and "look" for a boss's name.
# size is in pixels.
func dino_texture(dino: Dictionary, size := SIZE) -> Texture2D:
	var gear: Dictionary = dino.get("gear", {})
	var look: String = dino.get("look", "")
	var key: String = dino["id"] + ("" if look == "" else " as " + look)
	var items := gear.keys()
	items.sort()
	for item in items:
		key += " %s%d" % [item, gear[item]]
	if size != SIZE:
		key += " %d" % size.x
	if not _textures.has(key):
		_textures[key] = _photograph(dino["id"], gear, size, look)
	return _textures[key]


# An attachment at a tier, or a tech upgrade if the id is one of those. Null if it has no model.
func item_texture(id: String, tier := 1) -> Texture2D:
	var path := GearRig.TECH_MODEL % id if Tech.TYPES.has(id) else GearRig.MODEL % [id, id, tier]
	if not _textures.has(path):
		_textures[path] = _photograph_item(load(path)) if ResourceLoader.exists(path) else null
	return _textures[path]


func _photograph(id: String, gear: Dictionary, size: Vector2i, look: String) -> Texture2D:
	var studio := _studio()
	studio.size = size
	var figure := Figure.new()
	figure.setup(Fighter.new({"id": id, "hex": Vector2i.ZERO, "gear": gear, "look": look}, 0))
	figure.clear_marks()
	studio.add_child(figure)
	_remove_ghost(figure)
	# Wide enough for its length, tall enough for its height, looking slightly down.
	var length: float = Catalog.get_type(id)["size"] * Figure.LENGTH_PER_SIZE
	var tall := figure.height - figure.lift
	_aim(studio, Vector3(-12, 25, 0), Vector3(0, figure.lift + tall * 0.5, 0), maxf(length * size.y / size.x, tall) * 1.12)
	return _develop(studio)


# A dino seen from low down that keeps moving, and roars now and then, for the title screen.
# Freed by whoever adds it. Its metadata has how far down the picture its "feet" and "top" are, and
# how "long" it is, all as parts of the picture's height.
static func live(id: String, gear: Dictionary, size: Vector2i, look := "") -> SubViewport:
	var stage := SubViewport.new()
	stage.size = size
	stage.own_world_3d = true
	stage.transparent_bg = true
	stage.msaa_3d = Viewport.MSAA_4X
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 40, 0)
	sun.light_energy = 1.5
	sun.shadow_enabled = true
	stage.add_child(sun)
	var figure := Figure.new()
	figure.setup(Fighter.new({"id": id, "hex": Vector2i.ZERO, "gear": gear, "look": look}, 0))
	figure.clear_marks()
	figure.rotation_degrees.y = -48
	stage.add_child(figure)
	_remove_ghost(figure)
	var length: float = Catalog.get_type(id)["size"] * Figure.LENGTH_PER_SIZE
	var tall := figure.height - figure.lift
	var camera := Camera3D.new()
	camera.fov = 38
	camera.rotation_degrees.x = 6
	stage.add_child(camera)
	var away := maxf(length * size.y / size.x, tall) * 1.15 * 0.5 / tan(deg_to_rad(camera.fov * 0.5))
	camera.position = Vector3(0, figure.lift + tall * 0.5, 0) + camera.basis.z * away
	camera.environment = _soft_light()
	# The head is nearer than the feet, so it looks higher.
	var ends := {"feet": Vector3(0, figure.lift, 0), "top": Vector3(0, figure.height, length * 0.25)}
	for end: String in ends:
		var at: Vector3 = camera.basis.inverse() * (ends[end] - camera.position)
		stage.set_meta(end, 0.5 + at.y / at.z * 0.5 / tan(deg_to_rad(camera.fov * 0.5)))
	stage.set_meta("long", length * 0.5 / (away * tan(deg_to_rad(camera.fov * 0.5))))
	var timer := Timer.new()
	timer.wait_time = 7.0
	timer.autostart = true
	timer.timeout.connect(func() -> void: figure.play("attack"))
	stage.add_child(timer)
	return stage


# The faint copy that shows units through terrain would only fog a picture.
static func _remove_ghost(figure: Figure) -> void:
	for mesh: MeshInstance3D in figure.find_children("*", "MeshInstance3D", true, false):
		mesh.material_overlay = null


func _photograph_item(scene: PackedScene) -> Texture2D:
	var studio := _studio()
	var model: Node3D = scene.instantiate()
	studio.add_child(model)
	var bounds := AABB()
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var box := mesh.transform * mesh.get_aabb()
		bounds = box if bounds.size == Vector3.ZERO else bounds.merge(box)
	var angle := Vector3(-22, 40, 0)
	# Fit the corners of its bounds as the camera sees them.
	var turned := Transform3D(Basis.from_euler(angle * PI / 180.0).inverse()) * bounds
	_aim(studio, angle, bounds.get_center(), maxf(turned.size.x * SIZE.y / SIZE.x, turned.size.y) * 0.98)
	return _develop(studio)


# The picture of a studio, blank until the next frame is drawn. The studio is then taken
# down: left up, a campaign's worth of them fills the graphics card.
func _develop(studio: SubViewport) -> Texture2D:
	var picture := ImageTexture.create_from_image(Image.create_empty(studio.size.x, studio.size.y, false, Image.FORMAT_RGBA8))
	if _undeveloped.is_empty():
		RenderingServer.frame_post_draw.connect(_take_down, CONNECT_ONE_SHOT)
	_undeveloped[studio] = picture
	return picture


func _take_down() -> void:
	for studio: SubViewport in _undeveloped:
		var image := studio.get_texture().get_image()
		# There is none when running without a screen.
		if image != null and not image.is_empty():
			image.convert(Image.FORMAT_RGBA8)
			_undeveloped[studio].update(image)
		studio.queue_free()
	_undeveloped.clear()

# A small world of its own to pose a model in, lit and photographed once.
func _studio() -> SubViewport:
	var studio := SubViewport.new()
	studio.size = SIZE
	studio.own_world_3d = true
	studio.transparent_bg = true
	studio.msaa_3d = Viewport.MSAA_4X
	studio.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(studio)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 40, 0)
	sun.light_energy = 1.4
	studio.add_child(sun)
	return studio


func _aim(studio: SubViewport, angle: Vector3, target: Vector3, tall: float) -> void:
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = tall
	camera.rotation_degrees = angle
	studio.add_child(camera)
	camera.position = target + camera.basis.z * 30.0
	camera.make_current()
	camera.environment = _soft_light()


static func _soft_light() -> Environment:
	var env := Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.75, 0.95)
	env.ambient_light_energy = 0.7
	return env
