extends SceneTree
## Capture the real scene as sequential frames of a moving Careto on a marked floor.
func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	if DisplayServer.get_name()=="headless":
		push_error("Graphical display required")
		quit(2)
		return
	var args:=OS.get_cmdline_user_args()
	var folder:=args[0] if not args.is_empty() else "user://careto-gait"
	var running:=not ("--walk" in args)
	var speed:=CaretoVisual.UNIT_SPEED if running else CaretoVisual.WALK_SPEED
	var period:=CaretoVisual.RUN_PERIOD if running else CaretoVisual.WALK_PERIOD
	var clip:="run" if running else "walk"
	var duration:=period*2.0 if running else period
	var frame_count:=ceili(duration*24.0)
	var start_z:=speed*duration*.5
	DirAccess.make_dir_recursive_absolute(folder)
	var stage:=Node3D.new();root.add_child(stage)
	RoyalStyle.environment(stage,Color("#344955"))
	RoyalStyle.box(stage,Vector3(3.0,.10,5.6),Vector3(0,-.05,0),Color("#657985"))
	for i in range(-5,6):
		RoyalStyle.box(stage,Vector3(2.9,.001,.012),Vector3(0,.0001,i*.48),Color("#8297a4"))
	var careto:=CaretoVisual.new();stage.add_child(careto)
	var camera:=Camera3D.new();stage.add_child(camera)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=2.7
	camera.position=Vector3(6,1.62,-2.6)
	camera.look_at(Vector3(0,.98,0))
	camera.current=true
	var canvas:=CanvasLayer.new();stage.add_child(canvas)
	var label:=RoyalStyle.label("Careto de Podence • Godot 4.8\n"+("Corrida — velocidade original 2,3 casas/s" if running else "Caminhada — velocidade 1,15 casas/s"),22,Color.WHITE)
	label.position=Vector2(24,22);canvas.add_child(label)
	await process_frame
	# Pre-roll the physics before filming so the fringe is already moving.
	for i in range(-24,-1):
		var t:=float(i)/48.0
		careto.position.z=start_z-speed*t
		careto.pose(clip,TAU*t/period)
		careto.advance_physics(1.0/48)
	# Run: two cycles. Walk: one cycle. Actual sample rate = 24 fps.
	for frame in frame_count:
		for sub in [1,0]:
			var t:=float(frame)/24.0-float(sub)/48.0
			careto.position.z=start_z-speed*t
			careto.pose(clip,TAU*t/period)
			careto.advance_physics(1.0/48)
		await process_frame
		await RenderingServer.frame_post_draw
		var shot:=root.get_texture().get_image()
		assert(shot.save_png(folder.path_join("frame-%03d.png"%frame))==OK)
		print("GAIT FRAME ",frame)
	quit()
