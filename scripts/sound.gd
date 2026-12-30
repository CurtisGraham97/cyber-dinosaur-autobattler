class_name Sound
extends CanvasLayer
# Plays the music and sound effects, and holds the volume settings. Battle adds one of
# these before anything else, so that it hears about every button. The files in
# assets/audio are made by assets/audio/source/make_audio.py.

const FOLDER := "res://assets/audio/"
const SETTINGS := "user://sound.cfg"
const FADE := 1.2
# Music is mastered loud, so sit it under the effects.
const MUSIC_DB := -8.0
const BUSES := ["Music", "Sounds"]
# The music for each kind of fight. Anything else gets "battle".
const FIGHTS := {"defend": "siege", "escort": "chase", "rescue": "chase", "boss": "boss"}
# A 1v1 gets one of these at random.
const DUELS := ["battle", "chase", "siege"]
# What a dino's own attack sounds like. The rest only make the sound of the blow.
const STRIKES := {
	"compy": "bite", "raptor": "bite", "ptera": "bite", "spino": "bite", "trex": "bite",
	"ankylo": "whip", "stego": "whip", "brachio": "whip", "dilo": "bite",
}
# And its own ranged attack.
const SHOTS := {"dilo": "spit"}

static var _me: Sound

# 0 to 1.
var volumes := {"Music": 0.7, "Sounds": 0.8}

var _effects := AudioStreamPlayer.new()
var _track := ""
var _player: AudioStreamPlayer
var _panel := PanelContainer.new()


func _enter_tree() -> void:
	_me = self
	get_tree().node_added.connect(_on_node_added)


func _exit_tree() -> void:
	get_tree().node_added.disconnect(_on_node_added)
	if _me == self:
		_me = null


func _ready() -> void:
	layer = 10
	var file := ConfigFile.new()
	file.load(SETTINGS)
	for bus: String in BUSES:
		if AudioServer.get_bus_index(bus) == -1:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
		_set_volume(bus, clampf(float(file.get_value("volume", bus, volumes[bus])), 0.0, 1.0))
	var many := AudioStreamPolyphonic.new()
	many.polyphony = 24
	_effects.stream = many
	_effects.bus = "Sounds"
	add_child(_effects)
	_effects.play()
	_build_settings()


func _build_settings() -> void:
	var button := Button.new()
	button.text = "Sound"
	button.position = Vector2(1196, 684)
	button.custom_minimum_size = Vector2(72, 28)
	button.theme = Rig.theme()
	button.theme_type_variation = Rig.SMALL
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(func() -> void: _panel.visible = not _panel.visible)
	add_child(button)
	_panel.position = Vector2(1000, 570)
	_panel.theme = Rig.theme()
	_panel.add_theme_stylebox_override("panel", Rig.plate_style(Vector2(16, 14)))
	_panel.visible = false
	add_child(_panel)
	var rows := VBoxContainer.new()
	_panel.add_child(rows)
	for bus: String in BUSES:
		var row := HBoxContainer.new()
		rows.add_child(row)
		var label := Label.new()
		label.text = bus
		label.custom_minimum_size.x = 70
		row.add_child(label)
		var slider := HSlider.new()
		slider.max_value = 1.0
		slider.step = 0.05
		slider.value = volumes[bus]
		slider.custom_minimum_size = Vector2(150, 32)
		slider.focus_mode = Control.FOCUS_NONE
		slider.value_changed.connect(func(value: float) -> void: _set_volume(bus, value))
		slider.drag_ended.connect(func(_changed: bool) -> void:
			play("click")
			_save())
		row.add_child(slider)


func _set_volume(bus: String, value: float) -> void:
	volumes[bus] = value
	var i := AudioServer.get_bus_index(bus)
	AudioServer.set_bus_volume_db(i, linear_to_db(value))
	AudioServer.set_bus_mute(i, value <= 0.0)


func _save() -> void:
	var file := ConfigFile.new()
	for bus in volumes:
		file.set_value("volume", bus, volumes[bus])
	file.save(SETTINGS)


func _on_node_added(node: Node) -> void:
	if node is BaseButton and not node.pressed.is_connected(_click):
		node.pressed.connect(_click)


func _click() -> void:
	play("click")


# Play an effect. A lower pitch also makes it longer.
static func play(id: String, volume_db := 0.0, pitch := 1.0) -> void:
	var path := FOLDER + id + ".wav"
	if _me == null or not _me._effects.playing or not ResourceLoader.exists(path):
		return
	var playback: AudioStreamPlaybackPolyphonic = _me._effects.get_stream_playback()
	# Never quite the same twice.
	playback.play_stream(load(path), 0.0, volume_db, pitch * randf_range(0.95, 1.05))


# Change the music, fading from one track to the next. Does nothing if it is already on.
static func music(track: String) -> void:
	if _me != null and _me._track != track:
		_me._change_music(track)


# The world map. Continents take turns between two tracks.
static func travel(continent: int) -> void:
	music("map" if continent % 2 == 0 else "trek")


# A battle, by its objective, or "" for a 1v1.
static func fight(objective: String) -> void:
	if objective != "":
		music(FIGHTS.get(objective, "battle"))
	elif _me != null and not _me._track in DUELS:
		music(DUELS.pick_random())


func _change_music(track: String) -> void:
	_track = track
	if _player != null:
		var old := _player
		var out := create_tween()
		out.tween_property(old, "volume_db", -50.0, FADE)
		out.tween_callback(old.queue_free)
	_player = AudioStreamPlayer.new()
	var stream: AudioStreamOggVorbis = load(FOLDER + "music_%s.ogg" % track)
	stream.loop = true
	_player.stream = stream
	_player.bus = "Music"
	_player.volume_db = -40.0
	add_child(_player)
	_player.play()
	create_tween().tween_property(_player, "volume_db", MUSIC_DB, FADE * 0.6)


static func step(f: Fighter) -> void:
	var size: float = Catalog.get_type(f.type_id)["size"]
	if "flying" in f.tags:
		play("miss", -14.0, 0.6)
	elif size >= 16.0:
		play("step_heavy", -7.0, 20.0 / size)
	else:
		play("step_light", -5.0, sqrt(14.0 / size))


static func roar(f: Fighter, volume_db := -4.0, pitch := 1.0) -> void:
	play("roar_" + f.type_id, volume_db, pitch)


# The start of an attack.
static func attack(f: Fighter, ranged: bool) -> void:
	if not ranged or f.weapon == "":
		play("roar_" + f.type_id, -5.0)


# A ranged attack going off. The rockets' sound has their explosion in it too.
static func launch(f: Fighter) -> void:
	if f.weapon == "":
		play(SHOTS.get(f.type_id, "miss"), -4.0)
	else:
		play(f.weapon, -6.0 if f.weapon == "rockets" else -7.0)


# The blow landing, or not. `shown` is the target's health just before.
static func blow(f: Fighter, target: Fighter, shown: Dictionary, event: Dictionary) -> void:
	if not event["ranged"]:
		play(STRIKES.get(f.type_id, "miss"), -4.0)
	if not event["hit"]:
		play("miss", -2.0)
		return
	play("hit_shield" if shown["shield"] > 0.0 else "hit_armour" if shown["armour"] > 0.0 else "hit_flesh", -3.0)
	if event["stunned"]:
		play("stun", -6.0)
	if event["killed"]:
		play("roar_" + target.type_id, -4.0, 0.85)
