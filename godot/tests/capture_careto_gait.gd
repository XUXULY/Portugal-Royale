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
	camera.position=Vector3(6,1.74,-2.16)
	camera.look_at(Vector3(0,.98,0))
	camera.current=true
	var canvas:=CanvasLayer.new();stage.add_child(canvas)
	var label:=RoyalStyle.label("Careto de Podence • Godot 4.8\nTeste de marcha — vista lateral",22,Color.WHITE)
	label.position=Vector2(24,22);canvas.add_child(label)
	await process_frame
	# Pre-roll the physics before filming so the fringe is already moving.
	for i in range(-30,0):
		var t:=float(i)/60.0
		careto.position.z=1.15-CaretoVisual.UNIT_SPEED*t
		careto.pose("walk",TAU*t/CaretoVisual.WALK_PERIOD)
		careto.advance_physics(1.0/60)
	# 2 full cycles; render 24 fps and export a slowed preview at 12 fps.
	for frame in 24:
		var t:=float(frame)/24.0
		careto.position.z=1.15-CaretoVisual.UNIT_SPEED*t
		careto.pose("walk",TAU*t/CaretoVisual.WALK_PERIOD)
		careto.advance_physics(1.0/24)
		await process_frame
		await RenderingServer.frame_post_draw
		var shot:=root.get_texture().get_image()
		assert(shot.save_png(folder.path_join("frame-%03d.png"%frame))==OK)
		print("GAIT FRAME ",frame)
	quit()
