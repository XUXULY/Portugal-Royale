extends SceneTree
## Capture the actual Godot lab viewport. Requires a graphical display, local or Xvfb.
func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("A graphical Godot display is required. No image was generated.")
		quit(2)
		return
	var args := OS.get_cmdline_user_args()
	var folder := args[0] if not args.is_empty() else ProjectSettings.globalize_path("user://galo-captures")
	DirAccess.make_dir_recursive_absolute(folder)
	var lab = load("res://scenes/galo_lab.tscn").instantiate()
	root.add_child(lab)
	await process_frame
	lab.rotating = false
	lab.paused = true
	var poses := [
		["repouso-azul",0,"idle",0.0,-1.85],
		["marcha-azul",0,"walk",PI/2,-1.85],
		["bicada-azul",0,"attack",0.22,-1.85],
		["repouso-vermelho",1,"idle",0.0,-1.85],
		["perfil-vermelho",1,"idle",0.0,-0.98]]
	for p in poses:
		lab.galo.set_team(p[1])
		lab.galo.rotation.y=p[4]
		lab.galo.pose(p[2],p[3])
		await process_frame
		await RenderingServer.frame_post_draw
		var shot := root.get_texture().get_image()
		if shot.is_empty() or shot.get_width()<100:
			push_error("The viewport did not produce a valid image.")
			quit(3)
			return
		var file := folder.path_join(p[0]+".png")
		if shot.save_png(file) != OK:
			push_error("Could not save capture: "+file)
			quit(4)
			return
		print("GODOT CAPTURE: ",file)
	quit()
