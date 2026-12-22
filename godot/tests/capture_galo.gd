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
		["repouso-azul",0,"idle",0.0,-1.63],
		["marcha-azul",0,"walk",PI/2,-1.63],
		["bicada-azul",0,"attack",0.22,-1.63],
		["repouso-vermelho",1,"idle",0.0,-1.63],
		["perfil-vermelho",1,"idle",0.0,-0.98],
		["costas-azul",0,"idle",0.0,0.65],
		["frente-azul",0,"idle",0.0,-2.57],
		["crista-perfil",0,"idle",0.0,-2.14,true],
		["crista-frente",0,"idle",0.0,-2.57,true],
		["crista-bicada",0,"attack",0.22,-1.63,true],
		["detalhe-corpo-lenco",0,"idle",0.0,-1.63,"body"],
		["detalhe-patas",0,"idle",0.0,-1.63,"feet"],
		["detalhe-cauda",0,"idle",0.0,-1.55,"tail"],
		["detalhe-bico-palpebra",0,"idle",0.0,-1.63,"face"],
		["detalhe-piscar",0,"idle",0.0,-1.63,"face",3.50]]
	if "--feet-only" in args:
		poses = [
			["repouso-azul",0,"idle",0.0,-1.63],
			["repouso-vermelho",1,"idle",0.0,-1.63],
			["marcha-azul",0,"walk",PI/2,-1.63],
			["bicada-azul",0,"attack",0.22,-1.63],
			["frente-azul",0,"idle",0.0,-2.57],
			["perfil-vermelho",1,"idle",0.0,-0.98],
			["costas-azul",0,"idle",0.0,0.65],
			["detalhe-patas",0,"idle",0.0,-1.63,"feet"],
			["detalhe-patas-frente",0,"idle",0.0,-2.57,"feet"],
			["detalhe-patas-marcha",0,"walk",PI,-1.63,"feet"]]
	for p in poses:
		lab.galo.set_team(p[1])
		lab.galo.rotation.y=p[4]
		lab.galo.expression_clock = p[6] if p.size()>6 else 0.0
		lab.galo.pose(p[2],p[3])
		lab.camera.position = Vector3(4.0,2.4,6.2)
		lab.camera.look_at(Vector3(0,1.18,0))
		lab.camera.size = 3.55
		lab.camera.h_offset = -0.54
		if p.size()>5:
			# Inspect the actual in-game materials and geometry from a close camera.
			var focus: Vector3
			match str(p[5]):
				"body":
					focus = lab.galo.body.to_global(Vector3(0,0.12,0))
				"feet":
					focus = lab.galo.to_global(Vector3(0,0.26,0))
				"tail":
					focus = lab.galo.tail.to_global(Vector3(0,0.46,0.38))
				"face":
					focus = lab.galo.head.to_global(Vector3(0,0.305,-0.165))
				_:
					focus = lab.galo.head.to_global(Vector3(0,0.39,-0.095))
			lab.camera.position = focus + Vector3(4.0,1.3,6.2)
			lab.camera.look_at(focus)
			lab.camera.size = 1.44
			match str(p[5]):
				"body": lab.camera.size = 1.72
				"tail": lab.camera.size = 1.76
				"feet": lab.camera.size = 1.15
				"face": lab.camera.size = 0.96
			lab.camera.h_offset = -0.22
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
