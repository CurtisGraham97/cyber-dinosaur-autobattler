class_name TeamPaint
extends RefCounted
# Paints a dino and everything fitted to it in its side's colour, for online battles. The
# paint goes over its own hide where a map says to: <id>_paint.png for the living parts and
# <id>_mech_paint.png for the machine ones, made by unused_assets/models/skins_source.

const MAP := "res://assets/models/%s/%s_paint.png"
# In a map red is how much paint there is, green how light it is and blue how much it shines.
const HIDE_SHADER := "
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_%s;
stencil_mode write, compare_always, %d;
uniform sampler2D hide : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D paint : hint_default_black, filter_linear_mipmap_anisotropic;
uniform vec3 color : source_color;
uniform vec3 tint = vec3(1.0);
uniform float fade = 0.0;
uniform float depth = 1.0;
uniform float rough = 0.9;
uniform float metal = 0.0;
uniform float shine = 0.5;

void fragment() {
	vec3 base = texture(hide, UV).rgb;
	base = mix(base, vec3(dot(base, vec3(0.333))), fade) * tint;
	vec3 map = texture(paint, UV).rgb;
	float light = map.g * 2.0;
	vec3 coat = light < 1.0 ? color * pow(light, 2.2) : mix(color, vec3(1.0), (light - 1.0) * 0.6);
	ALBEDO = mix(base, coat, map.r) * (1.0 - 0.9 * map.b);
	EMISSION = coat * map.b;
	NORMAL_MAP = texture(bumps, UV).rgb;
	NORMAL_MAP_DEPTH = depth;
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = shine;
}
"
# Gear is coloured by its vertices. What is red or orange on it becomes the team's.
const GEAR_SHADER := "
shader_type spatial;
render_mode cull_back;
stencil_mode write, compare_always, %d;
uniform vec3 color : source_color;

void fragment() {
	vec3 own = COLOR.rgb;
	float most = max(own.r, max(own.g, own.b));
	float least = min(own.r, min(own.g, own.b));
	float warm = step(0.75, (most - least) / max(most, 0.001)) * step(0.3, most) * step(own.g, own.r);
	ALBEDO = mix(own, color * most, warm);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
"
# The machine parts are darker under paint than bare, so it stands out.
const MECH_TINT := Vector3(0.24, 0.25, 0.32)
const MECH_FADE := 0.25

static var _hide_shaders := {}
static var _gear_shader: Shader
# Painted materials, by the plain one and the colour. Dinos of a side share them.
static var _painted := {}


# `figure` must be set up already. Does nothing to a unit without a model.
static func apply(figure: Figure, id: String, color: Color) -> void:
	var model := figure._model
	if model == null or id == "convoy":
		return
	var full_mech := model.scene_file_path.get_file() == "%s_mech.glb" % id
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var plain := part.mesh.surface_get_material(i) as BaseMaterial3D
			if plain == null:
				continue
			var key := [plain, color]
			if not _painted.has(key):
				_painted[key] = _paint(plain, id, full_mech, color)
			if _painted[key] != null:
				part.set_surface_override_material(i, _painted[key])


# The painted version of a material, or null to leave it as it is.
static func _paint(plain: BaseMaterial3D, id: String, full_mech: bool, color: Color) -> Material:
	var name := plain.resource_name
	if name.ends_with("_steel"):
		return _gear(color)
	if name.ends_with("_glow") or name.ends_with("_core"):
		return _lit(plain, color if name.ends_with("_glow") else color.lerp(Color.WHITE, 0.72))
	if plain.albedo_texture != null:
		var machine := full_mech or name.begins_with("Mech")
		var kind := id + ("_mech" if machine else "_feather" if "Feather" in name else "")
		if "Tuft" in name or not ResourceLoader.exists(MAP % [id, kind]):
			return null
		return _hide(plain, load(MAP % [id, kind]), machine, color)
	if "Eye" in name and not "EyeRim" in name or "Hot" in name:
		return _lit(plain, color)
	if "Claw" in name or "ToeNail" in name:
		var claw := plain.duplicate() as BaseMaterial3D
		claw.albedo_color = color.darkened(0.12)
		return claw
	return null


static func _hide(plain: BaseMaterial3D, map: Texture2D, machine: bool, color: Color) -> ShaderMaterial:
	var cull := "back" if plain.cull_mode == BaseMaterial3D.CULL_BACK else "disabled"
	if not _hide_shaders.has(cull):
		_hide_shaders[cull] = Shader.new()
		_hide_shaders[cull].code = HIDE_SHADER % [cull, GearRig.STENCIL]
	var material := ShaderMaterial.new()
	material.shader = _hide_shaders[cull]
	material.set_shader_parameter("hide", plain.albedo_texture)
	material.set_shader_parameter("bumps", plain.normal_texture)
	material.set_shader_parameter("depth", plain.normal_scale if plain.normal_enabled else 0.0)
	material.set_shader_parameter("rough", plain.roughness)
	material.set_shader_parameter("metal", plain.metallic)
	material.set_shader_parameter("shine", plain.metallic_specular)
	material.set_shader_parameter("paint", map)
	material.set_shader_parameter("color", color)
	if machine:
		material.set_shader_parameter("tint", MECH_TINT)
		material.set_shader_parameter("fade", MECH_FADE)
	return material


static func _gear(color: Color) -> ShaderMaterial:
	if _gear_shader == null:
		_gear_shader = Shader.new()
		_gear_shader.code = GEAR_SHADER % GearRig.STENCIL
	var material := ShaderMaterial.new()
	material.shader = _gear_shader
	material.set_shader_parameter("color", color)
	return material


static func _lit(plain: BaseMaterial3D, color: Color) -> BaseMaterial3D:
	var material := plain.duplicate() as BaseMaterial3D
	material.albedo_color = Color.BLACK
	material.emission_enabled = true
	material.emission = color
	material.emission_texture = null
	material.emission_energy_multiplier = 1.0
	return material
