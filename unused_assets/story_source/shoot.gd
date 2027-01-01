extends SceneTree
# godot --path game -s res://shoot.gd -- out_dir name name ...
func _initialize() -> void:
	_run.call_deferred()
func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var sets := []
	for part in ["boss", "beats", "mystery", "win", "back", "fall"]:
		if ResourceLoader.exists("res://shots_%s.gd" % part):
			sets.append(load("res://shots_%s.gd" % part).new())
	var draft := args[0].contains("draft")
	root.size = Vector2i(64, 36)
	var names := []
	for one in sets:
		names.append_array(one.names())
	if args.size() > 1:
		names = Array(args.slice(1))
	for name: String in names:
		var view := SubViewport.new()
		view.size = Vector2i(1280, 720) if draft else Vector2i(2880, 1620)
		view.own_world_3d = true
		view.msaa_3d = Viewport.MSAA_4X
		view.positional_shadow_atlas_size = 4096
		root.add_child(view)
		var kit := Kit.new(hash(name) % 100000)
		view.add_child(kit.root)
		for one in sets:
			if name in one.names():
				one.build(name, kit)
		if kit.post != null:
			kit.post.set_shader_parameter("width", 1.0 if draft else 1.9)
		for i in 5:
			await process_frame
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		var image := view.get_texture().get_image()
		image.convert(Image.FORMAT_RGB8)
		image.resize(1280 if draft else 1920, 720 if draft else 1080, Image.INTERPOLATE_LANCZOS)
		if draft:
			image.save_png("%s/%s.png" % [args[0], name])
		else:
			image.save_webp("%s/%s.webp" % [args[0], name], true, .88)
		print("SHOT ", name)
		view.queue_free()
		await process_frame
	quit()
