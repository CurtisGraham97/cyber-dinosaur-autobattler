class_name Kit
extends RefCounted
# Stages one picture: ground, sky, light, props and dinos.

const TOON := "
shader_type spatial;
render_mode cull_disabled;
uniform vec3 a : source_color; uniform vec3 b : source_color; uniform vec3 c : source_color;
uniform float size = 1.0; uniform vec3 stretch = vec3(1.0); uniform vec3 glow : source_color = vec3(0.0); uniform float power = 0.0;
uniform float local = 0.0;
varying vec3 wp;
float h(vec3 p){p=fract(p*0.3183099+.1);p*=17.0;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n(vec3 x){vec3 i=floor(x);vec3 f=fract(x);f=f*f*(3.0-2.0*f);
return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
void vertex(){wp=mix((MODEL_MATRIX*vec4(VERTEX,1.0)).xyz,VERTEX,local);}
void fragment(){vec3 q=wp/size*stretch; float v=n(q)*.55+n(q*2.3)*.28+n(q*5.1)*.17;
 ALBEDO=mix(mix(a,b,smoothstep(.42,.45,v)),c,smoothstep(.57,.6,v)); ROUGHNESS=1.0; SPECULAR=0.0; EMISSION=glow*power;}
void light(){float d=dot(NORMAL,LIGHT); float k=smoothstep(-.02,.05,d)*.62+smoothstep(.45,.52,d)*.38; DIFFUSE_LIGHT+=k*ATTENUATION*LIGHT_COLOR/PI;}
"
const WATER := "
shader_type spatial;
render_mode cull_disabled;
uniform vec3 deep : source_color; uniform vec3 mid : source_color; uniform vec3 foam : source_color; uniform float size=3.0; uniform float power=0.0;
varying vec3 wp;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 x){vec2 i=floor(x);vec2 f=fract(x);f=f*f*(3.0-2.0*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;}
void fragment(){vec2 q=wp.xz/size; q+=vec2(n(q*1.3),n(q*1.3+9.0))*.8; float r=abs(n(q)-.5)*2.0; float s=abs(n(q*2.1+4.0)-.5)*2.0;
 vec3 col=mix(mid,deep,smoothstep(.16,.2,r)); col=mix(col,foam,(1.0-smoothstep(.03,.05,s))*.8); 
 ALBEDO=col; EMISSION=col*power; ROUGHNESS=1.0; SPECULAR=0.0;}
void light(){DIFFUSE_LIGHT+=smoothstep(.0,.1,dot(NORMAL,LIGHT))*ATTENUATION*LIGHT_COLOR/PI*.75;}
"
const SKY := "
shader_type sky;
uniform vec3 top : source_color; uniform vec3 mid : source_color; uniform vec3 low : source_color; uniform vec3 cloud : source_color; uniform vec3 orb : source_color;
uniform vec3 orb_dir; uniform float orb_size=0.05; uniform float clouds=.5; uniform float stars=0.0; uniform float spin=0.0;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 x){vec2 i=floor(x);vec2 f=fract(x);f=f*f*(3.0-2.0*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){return n(p)*.5+n(p*2.1+3.0)*.27+n(p*4.3+7.0)*.15+n(p*9.1)*.08;}
void sky(){vec3 e=EYEDIR; float y=max(e.y,0.0); vec3 c=mix(low,mid,smoothstep(0.0,.22,y)); c=mix(c,top,smoothstep(.18,.75,y));
 float an=atan(e.x,-e.z)+spin; vec2 sp=vec2(an*60.0,e.y*70.0); vec2 ce=floor(sp); float st=h(ce); vec2 o=fract(sp)-.5-(vec2(h(ce+3.0),h(ce+5.0))-.5)*.6;
 c+=stars*step(.86,st)*(1.0-smoothstep(.03,.1,length(o)))*smoothstep(.02,.3,y)*vec3(1.0,.95,.9);
 float d=acos(clamp(dot(e,normalize(orb_dir)),-1.0,1.0)); c+=orb*.35*exp(-d*5.0); c+=orb*.12*step(d,orb_size*2.1); c=mix(c,orb,1.0-smoothstep(orb_size*.96,orb_size,d));
 float f=fb(vec2(an*2.2,y*9.0+.3)+vec2(0.0,sin(an*3.0)*.3)); float m=smoothstep(1.0-clouds*.62,1.0-clouds*.62+.015,f+.12*(1.0-y)); float m2=smoothstep(1.0-clouds*.62+.07,1.0-clouds*.62+.085,f);
 c=mix(c,mix(cloud,mid,.45),m*.8*smoothstep(-.02,.05,e.y)); c=mix(c,cloud,m2*.85*smoothstep(-.02,.05,e.y)); COLOR=c;}
"
const POST := "
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, depth_test_disabled, depth_draw_never, shadows_disabled;
uniform sampler2D scr : hint_screen_texture, filter_linear; uniform sampler2D dep : hint_depth_texture, filter_nearest; uniform sampler2D nor : hint_normal_roughness_texture, filter_nearest;
uniform float width=1.6; uniform vec3 ink : source_color=vec3(.03,.03,.07); uniform float far=110.0; uniform vec3 shade : source_color=vec3(.05,.05,.14); uniform float calm=0.35; uniform float sat=1.12; uniform float strength=1.0;
void vertex(){POSITION=vec4(VERTEX.xy,1.0,1.0);}
float z(vec2 u,mat4 ip){vec4 p=ip*vec4(u*2.0-1.0,texture(dep,u).r,1.0);return -p.z/p.w;}
vec3 no(vec2 u){return texture(nor,u).xyz*2.0-1.0;}
void fragment(){vec2 u=SCREEN_UV; vec2 p=width/VIEWPORT_SIZE; float d=z(u,INV_PROJECTION_MATRIX);
 float l=z(u-vec2(p.x,0),INV_PROJECTION_MATRIX),r=z(u+vec2(p.x,0),INV_PROJECTION_MATRIX),t=z(u-vec2(0,p.y),INV_PROJECTION_MATRIX),b=z(u+vec2(0,p.y),INV_PROJECTION_MATRIX);
 float e=max(abs(l+r-2.0*d),abs(t+b-2.0*d))/d; float edge=smoothstep(.012,.03,e);
 vec3 m=no(u); float q=max(max(1.0-dot(m,no(u+vec2(p.x,0))),1.0-dot(m,no(u-vec2(p.x,0)))),max(1.0-dot(m,no(u+vec2(0,p.y))),1.0-dot(m,no(u-vec2(0,p.y)))));
 edge=max(edge,smoothstep(.45,.8,q)*.8); edge*=(1.0-smoothstep(far*.4,far,d))*strength;
 vec3 c=texture(scr,u).rgb; float g=dot(c,vec3(.3,.59,.11)); c=mix(vec3(g),c,sat); c=mix(c,ink,edge);
 float v=length((u-vec2(.62,.5))*vec2(.95,1.05)); c=mix(c,shade,smoothstep(.42,1.0,v)*.6); c=mix(c,shade,calm*(1.0-smoothstep(.12,.52,u.x))); ALBEDO=c;}
"
const BIOMES := {
	"meadow": {"t": "hex", "g": ["5a7a35", "6f9440", "86a94c"], "r": ["55555a", "6d6c6a", "85837b"]},
	"desert": {"t": "desert", "g": ["c98a4c", "dda15c", "eebb78"], "r": ["96492f", "b85f3a", "d27a4a"]},
	"frozen": {"t": "frozen", "g": ["9fb6d6", "bccfe6", "dfeaf6"], "r": ["4d83b5", "6fa8d4", "a5d3ee"]},
	"jungle": {"t": "jungle", "g": ["22513a", "2f6a3c", "438244"], "r": ["3b5248", "4d6857", "64806a"]},
	"volcano": {"t": "volcano", "g": ["322a30", "40363a", "554745"], "r": ["26222b", "37313a", "4b434a"]},
	"mushroom": {"t": "mushroom", "g": ["3b2c66", "4c3a80", "644f9e"], "r": ["2f2a55", "433b73", "5c5296"]},
	"scrap": {"t": "scrap", "g": ["454750", "585a60", "74665a"], "r": ["3b3b44", "55524f", "7d583f"]},
}
const LONG := {"trex": 12.0, "brachio": 22.0, "spino": 14.5, "trike": 9.5, "stego": 9.2, "ankylo": 7.0, "dilo": 6.3, "raptor": 4.6, "pachy": 4.6, "ptera": 7.5, "compy": 1.1}

static var _shaders := {}
var root := Node3D.new()
var cam := Camera3D.new()
var env := Environment.new()
var rng := RandomNumberGenerator.new()
var noise := FastNoiseLite.new()
var rough := 0.0     # how hilly the ground is
var flat := 14.0     # radius around the middle kept flat
var middle := Vector3.ZERO
var post: ShaderMaterial
var biome := "meadow"
var figures := []
var level := 0.0


func _init(seed_: int) -> void:
	rng.seed = seed_
	noise.seed = seed_
	noise.frequency = 0.03
	root.add_child(cam)


static func sh(code: String) -> ShaderMaterial:
	if not _shaders.has(code):
		_shaders[code] = Shader.new()
		_shaders[code].code = code
	var m := ShaderMaterial.new()
	m.shader = _shaders[code]
	return m


# --- materials

func paint(tones: Array, size := 1.0, stretch := Vector3.ONE, glow := "", power := 0.0) -> ShaderMaterial:
	var m := sh(TOON)
	m.set_shader_parameter("a", Color(tones[0]))
	m.set_shader_parameter("b", Color(tones[1 % tones.size()]))
	m.set_shader_parameter("c", Color(tones[2 % tones.size()]))
	m.set_shader_parameter("size", size)
	m.set_shader_parameter("stretch", stretch)
	if glow != "":
		m.set_shader_parameter("glow", Color(glow))
		m.set_shader_parameter("power", power)
	return m


func wood(dark := false) -> ShaderMaterial:
	return paint(["33231f", "4a3228", "5c4032"] if dark else ["5a3a28", "7b5236", "976a45"], 0.6, Vector3(1, .3, 1))


func steel(dark := true) -> ShaderMaterial:
	return paint(["23283c", "323a55", "454f70"] if dark else ["5b678f", "7683a8", "98a4c4"], 1.6)


func rust() -> ShaderMaterial:
	return paint(["4a3430", "74492f", "9a6238"], 0.9)


func light_mat(color: String, power := 2.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color.BLACK
	m.emission_enabled = true
	m.emission = Color(color)
	m.emission_energy_multiplier = power
	return m


func clear_mat(color: Color, add := true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.render_priority = 110  # Over the ink.
	if add:
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	return m


# --- shapes. Angles are in degrees.

func put(mesh: Mesh, mat: Material, at: Vector3, turn := Vector3.ZERO, size := Vector3.ONE, parent: Node3D = null) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = mat
	n.position = at
	n.rotation_degrees = turn
	n.scale = size
	(parent if parent != null else root).add_child(n)
	return n


func box(size: Vector3, at: Vector3, mat: Material, turn := Vector3.ZERO, parent: Node3D = null) -> MeshInstance3D:
	var m := BoxMesh.new()
	m.size = size
	return put(m, mat, at, turn, Vector3.ONE, parent)


func cyl(r0: float, r1: float, tall: float, at: Vector3, mat: Material, turn := Vector3.ZERO, parent: Node3D = null, sides := 20) -> MeshInstance3D:
	var m := CylinderMesh.new()
	m.bottom_radius = r0
	m.top_radius = r1
	m.height = tall
	m.radial_segments = sides
	return put(m, mat, at, turn, Vector3.ONE, parent)


func ball(size: Vector3, at: Vector3, mat: Material, parent: Node3D = null, turn := Vector3.ZERO) -> MeshInstance3D:
	var m := SphereMesh.new()
	m.radius = .5
	m.height = 1.0
	return put(m, mat, at, turn, size, parent)


# Between two points.
func bar(from: Vector3, to: Vector3, r: float, mat: Material, parent: Node3D = null, square := false) -> MeshInstance3D:
	var n := cyl(r, r, from.distance_to(to), (from + to) / 2.0, mat, Vector3.ZERO, parent, 4 if square else 10)
	var y := (to - from).normalized()
	var x := y.cross(Vector3.FORWARD if absf(y.z) < .9 else Vector3.RIGHT).normalized()
	n.basis = Basis(x, y, x.cross(y))
	return n


func path(points: Array, r: float, mat: Material, parent: Node3D = null, taper := 1.0) -> void:
	for i in points.size() - 1:
		var k := lerpf(1.0, taper, float(i) / maxf(points.size() - 2, 1))
		bar(points[i], points[i + 1], r * k, mat, parent)
		ball(Vector3.ONE * r * k * 2.0, points[i + 1], mat, parent)


# [[radius, height], ...] turned round the upright axis.
func lathe(profile: Array, at: Vector3, mat: Material, parent: Node3D = null, turn := Vector3.ZERO, size := Vector3.ONE, wobble := 0.0) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sides := 32
	for i in profile.size():
		for k in sides + 1:
			var a := TAU * k / sides
			var r: float = profile[i][0] * (1.0 + wobble * sin(a * 5.0 + i) * float(profile.size() - i) / profile.size())
			st.add_vertex(Vector3(cos(a) * r, profile[i][1], sin(a) * r))
	for i in profile.size() - 1:
		for k in sides:
			var q := i * (sides + 1) + k
			for v in [q, q + sides + 1, q + 1, q + 1, q + sides + 1, q + sides + 2]:
				st.add_index(v)
	st.generate_normals()
	return put(st.commit(), mat, at, turn, size, parent)


func group(at: Vector3, yaw := 0.0, size := 1.0) -> Node3D:
	var g := Node3D.new()
	g.position = at
	g.rotation_degrees.y = yaw
	g.scale = Vector3.ONE * size
	root.add_child(g)
	return g


# --- land and air

func ground_y(x: float, z: float) -> float:
	var away := Vector2(x - middle.x, z - middle.z).length()
	return level + noise.get_noise_2d(x, z) * rough * smoothstep(flat * .6, flat * 2.2, away) + noise.get_noise_2d(x * 6.0, z * 6.0) * .12


func on(x: float, z: float, up := 0.0) -> Vector3:
	return Vector3(x, ground_y(x, z) + up, z)


func land(p_biome: String, hills := 4.0, tones: Array = [], reach := 170.0) -> void:
	biome = p_biome
	rough = hills
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * reach * 2.0
	plane.subdivide_width = 260
	plane.subdivide_depth = 260
	var st := SurfaceTool.new()
	st.create_from(plane, 0)
	var data := MeshDataTool.new()
	data.create_from_surface(st.commit(), 0)
	for i in data.get_vertex_count():
		var v := data.get_vertex(i)
		v.y = ground_y(v.x, v.z)
		data.set_vertex(i, v)
	var mesh := ArrayMesh.new()
	data.commit_to_surface(mesh)
	st.create_from(mesh, 0)
	st.generate_normals()
	put(st.commit(), paint(tones if not tones.is_empty() else BIOMES[biome]["g"], 3.2), Vector3.ZERO)


func sea(y := 0.0, tones := ["123f6b", "1f6596", "c8ecf5"], size := 3.0, power := 0.0, at := Vector3.ZERO, reach := Vector2(500, 500)) -> void:
	var m := sh(WATER)
	m.set_shader_parameter("deep", Color(tones[0]))
	m.set_shader_parameter("mid", Color(tones[1]))
	m.set_shader_parameter("foam", Color(tones[2]))
	m.set_shader_parameter("size", size)
	m.set_shader_parameter("power", power)
	var p := PlaneMesh.new()
	p.size = reach
	put(p, m, at + Vector3(0, y, 0))


# A piece of the biome's scenery with its hex sunk out of sight.
func tile(kind: String, x: float, z: float, size := 1.0, yaw := -1.0, from := "", sunk := 0.12) -> Node3D:
	var n: Node3D = load("res://assets/models/terrain/%s_%s.glb" % [BIOMES[from if from != "" else biome]["t"], kind]).instantiate()
	n.position = on(x, z, -sunk * size)
	n.rotation_degrees.y = yaw if yaw >= 0.0 else rng.randf() * 360.0
	n.scale = Vector3.ONE * size
	root.add_child(n)
	if kind != "water":
		_bare(n, kind == "trees")
	_toon(n)
	return n


static var _cut := {}
# Take the hex away from under a piece of scenery, and its patch of ground too if asked.
func _bare(n: Node3D, ground: bool) -> void:
	for mesh: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		var key := [mesh.mesh, ground]
		if not _cut.has(key):
			var out := ArrayMesh.new()
			for i in mesh.mesh.get_surface_count():
				var a := mesh.mesh.surface_get_arrays(i)
				var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
				var old: PackedInt32Array = a[Mesh.ARRAY_INDEX]
				var keep := PackedInt32Array()
				for t in range(0, old.size(), 3):
					var low := minf(v[old[t]].y, minf(v[old[t + 1]].y, v[old[t + 2]].y))
					var high := maxf(v[old[t]].y, maxf(v[old[t + 1]].y, v[old[t + 2]].y))
					if low < -.35 or ground and high < .42:
						continue
					keep.append_array([old[t], old[t + 1], old[t + 2]])
				a[Mesh.ARRAY_INDEX] = keep
				var at := out.get_surface_count()
				if keep.is_empty():
					continue
				out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
				out.surface_set_material(at, mesh.mesh.surface_get_material(i))
			_cut[key] = out
		mesh.mesh = _cut[key]


# Scenery in a ring sector: angles in degrees, 0 is +x and 90 is away from the camera (-z).
func belt(kind: String, count: int, near: float, far: float, a0: float, a1: float, size := Vector2(1.6, 2.6), from := "", sunk := 0.12) -> void:
	for i in count:
		var a := deg_to_rad(lerpf(a0, a1, (i + rng.randf()) / count))
		var r := lerpf(near, far, rng.randf())
		tile(kind, middle.x + cos(a) * r, middle.z - sin(a) * r, rng.randf_range(size.x, size.y), -1.0, from, sunk)


# Far ridges, as flat bands of colour.
func ridge(dist: float, tall: float, color: String, bumps := 1.0, a0 := 0.0, a1 := 180.0, sharp := 0.5) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var steps := 180
	var shift := rng.randf() * 1000.0
	for i in steps + 1:
		var a := deg_to_rad(lerpf(a0, a1, float(i) / steps))
		var h := absf(noise.get_noise_1d(shift + a * 57.0 * bumps)) * 2.4 + absf(noise.get_noise_1d(shift + a * 260.0 * bumps)) * sharp
		for y in [-12.0, tall * (.25 + h)]:
			st.add_vertex(Vector3(middle.x + cos(a) * dist, y, middle.z - sin(a) * dist))
	for i in steps:
		for v in [i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 2, i * 2 + 1, i * 2 + 3]:
			st.add_index(v)
	var m := clear_mat(Color(color), false)
	m.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
	m.disable_fog = true
	m.render_priority = 0
	put(st.commit(), m, Vector3.ZERO).cast_shadow = 0


func air(o: Dictionary) -> void:
	var s := sh(SKY)
	for key in ["top", "mid", "low", "cloud", "orb"]:
		s.set_shader_parameter(key, Color(o.get(key, "ffffff")))
	s.set_shader_parameter("orb_dir", o.get("orb_dir", Vector3(.3, .25, -1)))
	s.set_shader_parameter("orb_size", o.get("orb_size", .05))
	s.set_shader_parameter("clouds", o.get("clouds", .5))
	s.set_shader_parameter("stars", o.get("stars", 0.0))
	s.set_shader_parameter("spin", o.get("spin", rng.randf() * 20.0))
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = s
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(o.get("ambient", "a9b2e0"))
	env.ambient_light_energy = o.get("fill", .6)
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color(o.get("fog", o.get("low", "ffffff")))
	env.fog_depth_begin = o.get("fog_from", 25.0)
	env.fog_depth_end = o.get("fog_to", 170.0)
	env.fog_depth_curve = 1.0
	env.fog_density = o.get("fog_most", .9)
	env.fog_sky_affect = 0.0
	env.glow_enabled = true
	env.glow_intensity = o.get("glow", .6)
	env.glow_bloom = .02
	env.glow_hdr_threshold = 1.1
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 2.0
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	cam.environment = env
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = o.get("sun", Vector3(-42, 35, 0))
	sun.light_color = Color(o.get("sun_color", "fff0d6"))
	sun.light_energy = o.get("sun_power", 1.5)
	sun.shadow_enabled = true
	sun.shadow_blur = .6
	sun.directional_shadow_max_distance = o.get("shadow", 110.0)
	root.add_child(sun)
	if o.has("rim"):
		var rim := DirectionalLight3D.new()
		rim.rotation_degrees = o.get("rim_turn", Vector3(-18, 160, 0))
		rim.light_color = Color(o["rim"])
		rim.light_energy = o.get("rim_power", 1.0)
		root.add_child(rim)


func lamp(at: Vector3, color: String, power := 4.0, reach := 14.0, shadow := false) -> void:
	var l := OmniLight3D.new()
	l.position = at
	l.light_color = Color(color)
	l.light_energy = power
	l.omni_range = reach
	l.shadow_enabled = shadow
	root.add_child(l)


# Look from a place at a target that lands at (sx, sy) in the picture, 0 to 1.
func look(from: Vector3, target: Vector3, fov := 40.0, sx := .725, sy := .55, roll := 0.0) -> void:
	cam.fov = fov
	cam.far = 900.0
	cam.near = .1
	cam.look_at_from_position(from, target)
	var t := tan(deg_to_rad(fov * .5))
	cam.rotate_object_local(Vector3.RIGHT, atan((sy * 2.0 - 1.0) * t))
	cam.rotate_y(atan((sx * 2.0 - 1.0) * t * 16.0 / 9.0))
	cam.rotate_object_local(Vector3.BACK, deg_to_rad(roll))
	var q := QuadMesh.new()
	q.size = Vector2(2, 2)
	post = sh(POST)
	var n := put(q, post, Vector3(0, 0, -1), Vector3.ZERO, Vector3.ONE, cam)
	n.extra_cull_margin = 9999.0
	post.render_priority = 100


# --- dinos

# "at" is where its feet go, or the body of a flyer. yaw 0 looks along +x, 90 away, -90 at us.
func dino(id: String, at: Vector3, yaw: float, o := {}) -> Figure:
	var f := Figure.new()
	f.setup(Fighter.new({"id": id, "hex": Vector2i.ZERO, "gear": o.get("gear", {}), "look": o.get("look", "")}, 0))
	f.clear_marks()
	f._pivot.rotation = Vector3.ZERO
	var size: float = o.get("long", LONG[id]) / (Catalog.get_type(id)["size"] * Figure.LENGTH_PER_SIZE)
	f.scale = Vector3.ONE * size
	f.position = at - Vector3(0, (f.lift + Figure.FLOOR) * size + o.get("down", 0.0), 0)
	f.rotation_degrees = Vector3(o.get("roll", 0.0), yaw, o.get("pitch", 0.0))
	f.rotation_order = EULER_ORDER_YXZ
	root.add_child(f)
	for mesh: MeshInstance3D in f.find_children("*", "MeshInstance3D", true, false):
		mesh.material_overlay = null
	if o.has("team"):
		TeamPaint.apply(f, id, o["team"])
	if o.has("flat"):
		for mesh: MeshInstance3D in f._model.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = o["flat"]
	else:
		_toon(f._model, o.get("tint", Color.WHITE))
	var clip: String = o.get("clip", "idle")
	if f._animations != null and f._animations.has_animation(clip):
		f._animations.play(clip, 0.0)
		f._animations.seek(f._animations.get_animation(clip).length * o.get("t", rng.randf()), true)
		f._animations.active = false
	if o.has("bones"):
		var sk: Skeleton3D = f._model.find_children("*", "Skeleton3D", true, false)[0]
		for b in o["bones"]:
			var i := sk.find_bone(b)
			if i == -1:
				print("no bone ", b, " in ", id)
				continue
			# Turned about the model's own axes: x roll, y yaw, z pitch.
			var turn: Vector3 = o["bones"][b] * PI / 180.0
			var g := sk.global_transform.basis.orthonormalized().inverse() * f._model.global_transform.basis.orthonormalized()
			var spin := g * Basis.from_euler(turn) * g.inverse()
			var pose := sk.get_bone_global_pose(i)
			pose.basis = spin * pose.basis
			sk.set_bone_global_pose(i, pose)
	figures.append(f)
	return f


# Bones lying where a dino fell.
func bones(id: String, at: Vector3, yaw: float, long := 0.0, mat: Material = null) -> void:
	var f := dino(id, at, yaw, {"clip": "death", "t": 1.0} if long == 0.0 else {"clip": "death", "t": 1.0, "long": long})
	f.leave_bones(0.0)
	if f._bones == null:
		return
	for mesh: MeshInstance3D in f._bones.find_children("*", "MeshInstance3D", true, false):
		if mat != null:
			mesh.material_override = mat


# Hard-edged light on the game's own painted models.
func _toon(node: Node, tint := Color.WHITE) -> void:
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var m := mesh.get_active_material(i)
			if m is StandardMaterial3D:
				m = m.duplicate()
				m.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
				m.roughness = .12
				m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
				m.stencil_mode = BaseMaterial3D.STENCIL_MODE_DISABLED
				if tint != Color.WHITE:
					m.albedo_color *= tint
				mesh.set_surface_override_material(i, m)


func model(file: String, at: Vector3, yaw: float, size := 1.0, turn := Vector3.ZERO) -> Node3D:
	var n: Node3D = load("res://assets/models/%s.glb" % file).instantiate()
	n.position = at
	n.rotation_degrees = turn + Vector3(0, yaw, 0)
	n.scale = Vector3.ONE * size
	root.add_child(n)
	for mesh: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var m := mesh.mesh.surface_get_material(i)
			if m is BaseMaterial3D and m.albedo_texture == null:
				m.vertex_color_use_as_albedo = true
	_toon(n)
	return n


# --- props

const EGG := [[0.0, 0.0], [.2, .03], [.33, .14], [.395, .3], [.4, .44], [.36, .62], [.27, .8], [.15, .93], [.06, .985], [0.0, 1.0]]

func egg(at: Vector3, size := .5, turn := Vector3.ZERO, tones := ["b99a72", "f0e2c4", "faf1dc"], parent: Node3D = null) -> void:
	lathe(EGG, at, paint(tones, size * .28), parent, turn, Vector3.ONE * size)


func straw(at: Vector3, r: float, count := 90, thick := .35, tones := ["a9803c", "cda04f", "e8c573"], hole := .55, long := .9) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var m := BoxMesh.new()
	m.size = Vector3(long * r * .9, .035 * r + .012, .035 * r + .012)
	mm.mesh = m
	mm.instance_count = count
	for i in count:
		var a := rng.randf() * TAU
		var d := r * sqrt(lerpf(hole * hole, 1.0, rng.randf()))
		var y := (1.0 - pow(absf(d / r - (hole + 1.0) / 2.0) / ((1.0 - hole) / 2.0 + .001), 2.0)) * thick * rng.randf()
		var b := Basis(Vector3.UP, -a + PI / 2 + rng.randf_range(-.6, .6)) * Basis(Vector3.BACK, rng.randf_range(-.25, .25))
		mm.set_instance_transform(i, Transform3D(b, at + Vector3(cos(a) * d, y + .03, sin(a) * d)))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = paint(tones, .5)
	root.add_child(n)


func nest(at: Vector3, r := 1.2, eggs := 5, glow := "", egg_size := .62, tones := ["b99a72", "f0e2c4", "faf1dc"]) -> void:
	lathe([[r * 1.05, -.1], [r, r * .16], [r * .82, r * .3], [r * .62, r * .2], [0.0, r * .08]], at, paint(["7d5c2c", "a37c3c", "c39a4e"], .5))
	straw(at + Vector3(0, r * .1, 0), r * 1.05, 130, r * .32)
	for i in eggs:
		var a := TAU * i / maxf(eggs - (1 if eggs > 4 else 0), 1)
		var d := r * .36 if not (eggs > 4 and i == eggs - 1) and eggs > 1 else 0.0
		egg(at + Vector3(cos(a) * d, r * .1, sin(a) * d), egg_size * rng.randf_range(.92, 1.08), Vector3(rng.randf_range(-16, 16), rng.randf() * 360, rng.randf_range(-16, 16)), tones)
	if glow != "":
		lamp(at + Vector3(0, r * 1.1, 0), glow, 2.0, r * 4.0)


func fence(points: Array, broken := 0.0, tall := 1.5, mat: Material = null) -> void:
	mat = mat if mat != null else wood()
	for i in points.size() - 1:
		var a: Vector3 = points[i]
		var b: Vector3 = points[i + 1]
		var count := maxi(1, roundi(a.distance_to(b) / 2.6))
		for k in count:
			var p := a.lerp(b, float(k) / count)
			var q := a.lerp(b, float(k + 1) / count)
			p = on(p.x, p.z)
			q = on(q.x, q.z)
			var gone := rng.randf() < broken
			box(Vector3(.2, tall + .35, .2), p + Vector3(0, tall * .5, 0), mat, Vector3(rng.randf_range(-3, 3) + (25 if gone else 0), rng.randf() * 20, rng.randf_range(-3, 3)))
			for h in [.42, .85]:
				if gone and rng.randf() < .75:
					box(Vector3(2.3, .16, .07), p.lerp(q, .5) + Vector3(rng.randf_range(-.6, .6), .1, rng.randf_range(.2, 1.4)), mat, Vector3(rng.randf_range(-8, 8), rng.randf() * 180, rng.randf_range(-4, 14)))
				else:
					bar(p + Vector3(0, tall * h, 0), q + Vector3(0, tall * h + rng.randf_range(-.05, .05), 0), .09, mat, null, true)
	var e: Vector3 = points[-1]
	box(Vector3(.2, tall + .35, .2), on(e.x, e.z, tall * .5), mat)


func lantern(at: Vector3, parent: Node3D = null, power := 3.0) -> void:
	var frame := paint(["1c1c22", "2c2c34"], .3)
	cyl(.09, .09, .03, at - Vector3(0, .11, 0), frame, Vector3.ZERO, parent)
	cyl(.07, .07, .17, at, light_mat("ffb347", 3.0), Vector3.ZERO, parent)
	cyl(.1, .03, .07, at + Vector3(0, .12, 0), frame, Vector3.ZERO, parent)
	var l := OmniLight3D.new()
	l.light_color = Color("ffc078")
	l.light_energy = power
	l.omni_range = 9.0
	l.position = at + Vector3(.15, .1, 0)
	(parent if parent != null else root).add_child(l)


func campfire(at: Vector3, size := 1.0) -> void:
	for i in 6:
		var a := TAU * i / 6.0
		bar(at + Vector3(cos(a) * .6, .05, sin(a) * .6) * size, at + Vector3(cos(a) * -.05, .42, sin(a) * -.05) * size, .08 * size, wood(true))
	for i in 9:
		var a := TAU * i / 9.0
		ball(Vector3(.32, .22, .28) * size, at + Vector3(cos(a) * .85, .06, sin(a) * .85) * size, paint(["4a4a52", "65646a"], .4))
	var flame := [[.0, 0.0], [.26, .12], [.3, .3], [.2, .62], [.08, .95], [0.0, 1.25]]
	for one in [["ff6a1a", 1.0, 0.0, 1.6], ["ffa52e", .72, .1, 2.0], ["ffe48a", .42, .15, 2.6]]:
		lathe(flame, at + Vector3(0, .12, one[2]) * size, light_mat(one[0], one[3]), null, Vector3(0, one[2] * 300, 4), Vector3.ONE * size * one[1])
	for i in 3:
		var a := TAU * i / 3.0 + .4
		lathe(flame, at + Vector3(cos(a) * .2, .1, sin(a) * .2) * size, light_mat("ff7a20", 1.7), null, Vector3(0, i * 50, 9 - i * 9), Vector3.ONE * size * .55)
	lamp(at + Vector3(0, 1.1, 0) * size, "ffb070", 5.0, 15.0 * size, true)


# Small bright specks: embers, snow, spores.
func specks(count: int, low: Vector3, high: Vector3, size: float, color: String, power := 1.0) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var m := SphereMesh.new()
	m.radius = .5
	m.height = 1.0
	m.radial_segments = 8
	m.rings = 4
	mm.mesh = m
	mm.instance_count = count
	for i in count:
		var p := Vector3(rng.randf_range(low.x, high.x), rng.randf_range(low.y, high.y), rng.randf_range(low.z, high.z))
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * size * rng.randf_range(.4, 1.3)), p))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.cast_shadow = 0
	n.material_override = clear_mat(Color(Color(color).lerp(Color.WHITE, .15), minf(.45 + power * .18, .95)), false)
	root.add_child(n)


# A heap of round puffs.
func smoke(at: Vector3, to: Vector3, r0: float, r1: float, tones: Array, count := 16, glow := "", power := 0.0) -> void:
	var m := paint(tones, 1.4, Vector3.ONE, glow, power)
	for i in count:
		var k := float(i) / count
		var r := lerpf(r0, r1, k)
		var p := at.lerp(to, k) + Vector3(rng.randf_range(-1, 1), rng.randf_range(-.6, .6), rng.randf_range(-1, 1)) * r * .7
		ball(Vector3.ONE * r * rng.randf_range(1.5, 2.2), p, m)


func beam(from: Vector3, to: Vector3, r0: float, r1: float, color: Color) -> void:
	var n := cyl(r1, r0, from.distance_to(to), (from + to) / 2.0, clear_mat(color), Vector3.ZERO, null, 40)
	(n.mesh as CylinderMesh).cap_top = false
	(n.mesh as CylinderMesh).cap_bottom = false
	var y := (from - to).normalized()
	var x := y.cross(Vector3.FORWARD if absf(y.z) < .9 else Vector3.RIGHT).normalized()
	n.basis = Basis(x, y, x.cross(y))
	n.cast_shadow = 0


func bolt(from: Vector3, to: Vector3, r := .16, color := "d9c8ff", forks := 3) -> void:
	var m := light_mat(color, 3.5)
	var at := from
	var steps := 11
	for i in steps:
		var next := from.lerp(to, float(i + 1) / steps)
		if i < steps - 1:
			next += Vector3(rng.randf_range(-1, 1), rng.randf_range(-.3, .3), 0) * from.distance_to(to) * .055
		bar(at, next, r * lerpf(1.0, .5, float(i) / steps), m)
		if forks > 0 and i in [3, 5, 7]:
			bolt(next, next + Vector3(rng.randf_range(-1, 1) * 1.2, -1, 0) * from.distance_to(to) * .16, r * .4, color, 0)
		at = next


# Mother: a dark cabinet with teal screens. face is what the main one shows.
func machine(at: Vector3, yaw := -90.0, size := 1.0) -> Node3D:
	var g := group(at, yaw, size)
	var dark := steel()
	box(Vector3(1.2, 4.4, 3.6), Vector3(-.6, 2.2, 0), dark, Vector3.ZERO, g)
	for s in [-1, 1]:
		box(Vector3(1.5, 3.4, 1.7), Vector3(-.7, 1.7, s * 2.7), dark, Vector3(0, s * 14, 0), g)
		for k in 4:
			box(Vector3(.08, .5, 1.2), Vector3(.12, .7 + k * .68, s * 2.75), paint(["10131f", "171c2c"], 1.0), Vector3(0, s * 14, 0), g)
			for q in 4:
				ball(Vector3.ONE * .07, Vector3(.2, .75 + k * .68, s * 2.75 + (q - 1.5) * .24), light_mat(["35e0d0", "7feeff", "35e0d0", "ffa51f"][(q + k) % 4], 2.0), g)
		path([Vector3(-.3, 4.3, s * 1.2), Vector3(-.5, 5.4, s * 1.7), Vector3(-1.2, 6.2, s * 3.0), Vector3(-1.6, 7.5, s * 4.6)], .14, paint(["171a26", "222738"], 1.0), g)
	box(Vector3(.3, 2.2, 2.9), Vector3(.05, 2.75, 0), paint(["10131f", "171c2c"], 1.0), Vector3.ZERO, g)
	box(Vector3(.7, .16, 2.9), Vector3(.35, 1.35, 0), steel(false), Vector3(0, 0, -14), g)
	return g


func screen(w: float, h: float, at: Vector3, turn: Vector3, parent: Node3D, o := {}) -> void:
	var m := sh("
shader_type spatial; render_mode unshaded, cull_disabled, fog_disabled;
uniform vec3 color : source_color=vec3(.2,.95,.88); uniform float power=1.6; uniform int kind=0; uniform float ratio=1.4;
float line(float d,float w){return 1.0-smoothstep(w,w+.012,abs(d));}
void fragment(){vec2 p=(UV-.5)*vec2(ratio,-1.0)*2.0; float v=0.0;
 if(kind==0){float a=exp(-p.x*p.x*2.2); v=line(p.y-a*.42*sin(p.x*17.0)*sin(p.x*5.0+1.0),.022)+.45*line(p.y-a*.3*sin(p.x*23.0+2.0),.012);}
 if(kind==1){vec2 q=p*vec2(1.0,1.0+.22*p.y); float d=length(q*vec2(1.18,.92)); v=line(d-.62,.02)+.6*line(d-.72,.008)+.35*(1.0-smoothstep(.1,.6,d)); v+=line(p.y+.02-.09*sin(p.x*26.0)*exp(-p.x*p.x*9.0),.012)*step(abs(p.x),.5);}
 if(kind==2){vec2 g=vec2(p.x*7.0,p.y*5.0); vec2 c=fract(g)-.5; float d=length(c*vec2(1.25,.95+c.y*.3)); float on=step(.12,fract(sin(dot(floor(g),vec2(12.9,78.2)))*437.5)); v=(1.0-smoothstep(.26,.3,d))*mix(.22,1.0,on);}
 if(kind==3){v=line(p.y,.018)*step(abs(p.x),ratio*.7);}
 if(kind==4){v=step(abs(p.x),.07)*step(abs(p.y),.22);}
 v+=.05; v*=.82+.18*step(.5,fract(UV.y*70.0)); vec2 e=abs(UV-.5)*2.0; v*=1.0-smoothstep(.93,1.0,max(e.x,e.y));
 vec3 base=color*.1; ALBEDO=(base+color*v*power);}")
	m.set_shader_parameter("color", Color(o.get("color", "2ff0dc")))
	m.set_shader_parameter("kind", o.get("kind", 0))
	m.set_shader_parameter("power", o.get("power", 1.6))
	m.set_shader_parameter("ratio", w / h)
	var q := QuadMesh.new()
	q.size = Vector2(w, h)
	put(q, m, at, turn, Vector3.ONE, parent)


func words(text: String, at: Vector3, turn: Vector3, size: float, color: String, parent: Node3D = null) -> void:
	var l := Label3D.new()
	l.text = text
	l.font = load("res://assets/fonts/SairaCondensed-ExtraBold.ttf")
	l.font_size = 160
	l.outline_size = 0
	l.pixel_size = size / 160.0
	l.modulate = Color(color)
	l.position = at
	l.rotation_degrees = turn
	l.shaded = true
	l.alpha_cut = Label3D.ALPHA_CUT_DISCARD
	(parent if parent != null else root).add_child(l)


# A lattice mast with a dish.
func tower(at: Vector3, tall := 14.0, yaw := 0.0, lit := "ff5a4a", tilt := 0.0) -> void:
	var g := group(at, yaw)
	g.rotation_degrees.z = tilt
	var m := rust()
	var steps := 5
	for i in steps:
		var y0 := tall * i / steps
		var y1 := tall * (i + 1) / steps
		var r0 := lerpf(1.5, .35, float(i) / steps)
		var r1 := lerpf(1.5, .35, float(i + 1) / steps)
		for q in 4:
			var a := Vector3(cos(q * PI / 2), 0, sin(q * PI / 2))
			var b := Vector3(cos((q + 1) * PI / 2), 0, sin((q + 1) * PI / 2))
			bar(a * r0 + Vector3(0, y0, 0), a * r1 + Vector3(0, y1, 0), .1, m, g, true)
			bar(a * r0 + Vector3(0, y0, 0), b * r1 + Vector3(0, y1, 0), .05, m, g, true)
			bar(a * r1 + Vector3(0, y1, 0), b * r1 + Vector3(0, y1, 0), .06, m, g, true)
	lathe([[.1, 0], [.7, .12], [1.15, .42], [1.4, .85], [1.32, .85], [.6, .25], [0, .15]], Vector3(.2, tall * .82, 0), steel(false), g, Vector3(0, 0, -72))
	bar(Vector3(0, tall, 0), Vector3(0, tall + 2, 0), .05, m, g)
	ball(Vector3.ONE * .4, Vector3(0, tall + 2, 0), light_mat(lit, 3.0), g)


func wall(from: Vector3, to: Vector3, tall: float, tones: Array, broken := .35, thick := 1.0) -> void:
	var m := paint(tones, 1.2)
	var cols := maxi(2, roundi(from.distance_to(to) / 1.5))
	var dir := (to - from).normalized()
	var yaw := -rad_to_deg(atan2(dir.z, dir.x))
	for i in cols:
		var p := from.lerp(to, (i + .5) / cols)
		var rows := maxi(1, roundi(tall * (1.0 - broken * rng.randf()) / .8))
		for k in rows:
			box(Vector3(from.distance_to(to) / cols * rng.randf_range(.9, .99), .77, thick * rng.randf_range(.9, 1.05)), on(p.x, p.z, .35 + k * .8) + dir * (.35 if k % 2 else -.35), m, Vector3(0, yaw + rng.randf_range(-2, 2), 0))


func rubble(at: Vector3, spread: float, count: int, tones: Array, size := .7) -> void:
	var m := paint(tones, 1.0)
	for i in count:
		var p := at + Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)) * spread
		box(Vector3(rng.randf_range(.4, 1.4), rng.randf_range(.3, 1), rng.randf_range(.4, 1.2)) * size, on(p.x, p.z, .15 * size), m, Vector3(rng.randf() * 60, rng.randf() * 360, rng.randf() * 60))


func grass(count: int, low: Vector2, high: Vector2, tall: float, tones: Array) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var m := PrismMesh.new()
	m.size = Vector3(.24, tall, .05)
	mm.mesh = m
	count /= 3
	mm.instance_count = count
	for i in count:
		var p := on(rng.randf_range(low.x, high.x), rng.randf_range(low.y, high.y), tall * .42)
		mm.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(rng.randf_range(-.3, .3), rng.randf() * 3, rng.randf_range(-.35, .35))).scaled(Vector3.ONE * rng.randf_range(.7, 1.3)), p))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = paint(tones, 1.5)
	root.add_child(n)


func flag(at: Vector3, tall: float, color: Color, size := 1.0, torn := true, pole: Material = null) -> void:
	bar(at, at + Vector3(0, tall, 0), .07 * size, pole if pole != null else wood(true))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := 14
	for i in w + 1:
		var x := float(i) / w
		var cut := (.18 * float(i % 2) + rng.randf() * .1) * x if torn else 0.0
		for y in [0.0, .5, 1.0]:
			st.add_vertex(Vector3(-x * 3.0, -y * (1.7 - x * .3 - cut * 2.0) - x * .25, sin(x * 8.0 + y) * .28 * x) * size)
	for i in w:
		for y in 2:
			var q := i * 3 + y
			for v in [q, q + 3, q + 1, q + 1, q + 3, q + 4]:
				st.add_index(v)
	st.generate_normals()
	put(st.commit(), paint([color.darkened(.3).to_html(false), color.to_html(false), color.to_html(false)], 1.5), at + Vector3(0, tall - .1, 0))


# Something fixed to a bone, given in metres from it along the model's own axes.
func fix(f: Figure, bone: String, build: Callable) -> void:
	var sk: Skeleton3D = f._model.find_children("*", "Skeleton3D", true, false)[0]
	var at := sk.global_transform * sk.get_bone_global_pose(sk.find_bone(bone))
	var g := Node3D.new()
	root.add_child(g)
	g.global_transform = Transform3D(Basis(Vector3.UP, f.rotation.y), at.origin)
	build.call(g)


# A round pool with a wandering edge.
func pool(at: Vector3, r: Vector2, tones: Array, power := 0.0, rim: Array = []) -> void:
	var m := sh(WATER)
	m.set_shader_parameter("deep", Color(tones[0]))
	m.set_shader_parameter("mid", Color(tones[1]))
	m.set_shader_parameter("foam", Color(tones[2]))
	m.set_shader_parameter("size", 1.5)
	m.set_shader_parameter("power", power)
	lathe([[1.0, -.1], [1.0, .0], [0, .001]], at, m, null, Vector3.ZERO, Vector3(r.x, 1, r.y), .06)
	if not rim.is_empty():
		var stone := paint(rim, 1.0)
		for i in 22:
			var a := TAU * i / 22.0
			ball(Vector3(1.0, .6, .9) * rng.randf_range(.7, 1.35), at + Vector3(cos(a) * r.x * 1.04, 0, sin(a) * r.y * 1.04), stone, null, Vector3(rng.randf() * 40, rng.randf() * 360, 0))


func crate(at: Vector3, size := .8, yaw := 0.0) -> void:
	var g := group(at, yaw)
	box(Vector3.ONE * size, Vector3(0, size / 2, 0), wood(), Vector3.ZERO, g)
	for s in [-1, 1]:
		for q in [-1, 1]:
			box(Vector3(size * 1.06, size * .13, size * .13), Vector3(0, size * (.5 + .45 * q), size * .48 * s), wood(true), Vector3.ZERO, g)
			box(Vector3(size * .13, size * 1.0, size * .13), Vector3(size * .47 * q, size * .5, size * .48 * s), wood(true), Vector3.ZERO, g)


# A dirt road as a ribbon along points on the ground.
func road(points: Array, width := 3.0, tones := ["7a5a3c", "92704c", "a98660"]) -> void:
	var curve := Curve3D.new()
	for i in points.size():
		var way: Vector3 = (points[mini(i + 1, points.size() - 1)] - points[maxi(i - 1, 0)]) / 5.0
		curve.add_point(points[i], -way, way)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var long := curve.get_baked_length()
	var steps := int(long / .6)
	for i in steps + 1:
		var p := curve.sample_baked(long * i / steps)
		var q := curve.sample_baked(minf(long * i / steps + .3, long)) - curve.sample_baked(maxf(long * i / steps - .3, 0))
		var side := Vector3(-q.z, 0, q.x).normalized()
		for k in 5:
			var e := p + side * width * (k - 2) / 4.0 * (1.0 + .12 * sin(i * .7 + k))
			st.add_vertex(on(e.x, e.z, .05))
	for i in steps:
		for k in 4:
			var q := i * 5 + k
			for v in [q, q + 5, q + 1, q + 1, q + 5, q + 6]:
				st.add_index(v)
	st.generate_normals()
	put(st.commit(), paint(tones, 2.0), Vector3.ZERO)


func hatchling(id: String, at: Vector3, yaw: float, long := .9, o := {}) -> void:
	dino(id, at, yaw, o.merged({"long": long, "bones": {}}))


# An egg with its top off, and somebody looking out.
func hatching(at: Vector3, size: float, id: String, yaw: float, tones := ["b99a72", "f0e2c4", "faf1dc"]) -> void:
	dino(id, at + Vector3(0, size * .2, 0), yaw, {"long": size * 1.5, "t": .3})
	lathe([[0.0, 0.0], [.2, .03], [.33, .14], [.395, .3], [.4, .42], [.37, .42], [.33, .25], [0, .08]], at, paint(tones, size * .28), null, Vector3.ZERO, Vector3.ONE * size, .02)
	lathe(EGG.slice(5), at + Vector3(size * .75, -.5 * size, size * .3), paint(tones, size * .28), null, Vector3(18, yaw, 12), Vector3.ONE * size)


func puddles(count: int, low: Vector2, high: Vector2, tones: Array) -> void:
	for i in count:
		pool(on(rng.randf_range(low.x, high.x), rng.randf_range(low.y, high.y), .03), Vector2(rng.randf_range(.6, 1.6), rng.randf_range(.3, .7)), tones)
