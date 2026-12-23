extends SceneTree
## Record an actual Godot viewport of one complete 0.8 s attack.
func _initialize()->void:
	call_deferred("_run")

func _run()->void:
	if DisplayServer.get_name()=="headless":
		push_error("Graphical display required")
		quit(2)
		return
	var args:=OS.get_cmdline_user_args()
	var folder:=args[0] if not args.is_empty() else "user://careto-attack"
	DirAccess.make_dir_recursive_absolute(folder)
	var stage:=Node3D.new();root.add_child(stage)
	RoyalStyle.environment(stage,Color("#344955"))
	RoyalStyle.cylinder(stage,1.25,1.29,.12,Vector3(0,-.06,0),Color("#657985"))
	var c:=CaretoVisual.new()
	stage.add_child(c)
	var camera:=Camera3D.new();stage.add_child(camera)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=2.65
	camera.position=Vector3(5.15,1.85,-3.65)
	camera.look_at(Vector3(0,1.00,-.08));camera.current=true
	var canvas:=CanvasLayer.new();stage.add_child(canvas)
	var label:=RoyalStyle.label("Careto de Podence • Godot 4.8\nAtaque — teste de animação 3D",22,Color.WHITE)
	label.position=Vector2(24,22);canvas.add_child(label)
	await process_frame
	c.set_team(1)
	c.pose("idle",0.0)
	c.reset_physics()
	for i in 12:
		c.advance_physics(1.0/60)
	# 20 unique poses plus exact reset. Keep loose wool and bells simulated.
	for frame in 21:
		var t:=CaretoVisual.ATTACK_DURATION*float(frame)/20.0
		c.pose("attack",t)
		c.advance_physics(CaretoVisual.ATTACK_DURATION/20.0)
		await process_frame
		await RenderingServer.frame_post_draw
		var shot:=root.get_texture().get_image()
		assert(shot.save_png(folder.path_join("frame-%03d.png"%frame))==OK)
		print("ATTACK FRAME ",frame)
	quit()
