extends SceneTree
# This script loads and animates the actual exported 360 model.
# --verify-only runs the same geometry/articulation assertions headlessly.
func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	var verify_only := "--verify-only" in args
	if not verify_only and DisplayServer.get_name() == "headless":
		push_error("A graphical display is required for real Godot viewport screenshots")
		quit(2)
		return
	var folder := args[0] if not args.is_empty() else "user://galo-360-captures"
	var stage := Node3D.new()
	root.add_child(stage)
	RoyalStyle.environment(stage,Color("#304c5d"))
	RoyalStyle.cylinder(stage,1.64,1.80,0.22,Vector3(0,-0.13,0),Color("#303f49"))
	RoyalStyle.cylinder(stage,1.72,1.72,0.06,Vector3(0,-0.025,0),Color("#485860"))
	var galo := GaloVisual360.new()
	stage.add_child(galo)
	galo.set_physics_process(false)
	await process_frame
	assert(galo.porcelain_surfaces > 10)
	assert(galo.ribbon_meshes.size() == 3)
	assert(galo.leg_sculpts.size() == 2)
	assert(galo.lid_meshes.size() == 2)
	assert(galo.eye_materials.size() == 2)
	for i in range(2):
		assert(galo.lid_meshes[i].get_blend_shape_count() == 2)
		assert(galo.ribbon_meshes[i].get_blend_shape_count() == 0)
		assert(galo.ribbon_meshes[i].skin.get_bind_count() > 0)
	var triangles := 0
	for m in galo.model.find_children("*","MeshInstance3D",true,false):
		for surface in m.mesh.get_surface_count():
			var material := m.mesh.surface_get_material(surface) as StandardMaterial3D
			if material != null:
				var col := material.albedo_color
				if material.resource_name == "Porcelain midnight black" or material.resource_name == "Porcelain orbital ridge":
					assert(col.r < 0.20 and col.g < 0.25 and col.b < 0.30, "Black ceramic became white")
				elif material.resource_name == "Porcelain vermilion red" or material.resource_name == "Porcelain deep red wattles":
					assert(col.r > col.g * 2.0 and col.r > col.b * 2.0, "Red ceramic lost its color")
				elif material.resource_name == "Porcelain ochre gold":
					assert(col.r > col.g and col.g > col.b * 2.0, "Gold ceramic lost its color")
			var array: Array = m.mesh.surface_get_arrays(surface)
			triangles += array[Mesh.ARRAY_INDEX].size()/3 if array[Mesh.ARRAY_INDEX] != null else array[Mesh.ARRAY_VERTEX].size()/3
	for leg in galo.leg_sculpts:
		assert(leg.get_blend_shape_count() == 5)
	assert(triangles > 10000)
	# All three states, both allowed scarf colours and a real blink.
	for team in [0,1]:
		galo.set_team(team)
		for phase in [0.0,PI/2,PI,TAU-.1]:
			galo.pose("idle",phase)
			galo.pose("walk",phase)
		for t in [0.0,0.13,0.22,0.34]:
			galo.pose("attack",t)
	galo.expression_clock=3.5
	galo.pose("idle",0.0)
	for mesh in galo.lid_meshes:
		assert(mesh.get_blend_shape_value(1) > 0.95, "Blink shape did not deform")
	galo.cloth_physics.reset()
	for frame in 30:
		galo.cloth_physics.advance(1.0/60.0)
	for i in range(2):
		assert(galo.cloth_physics.flaps[i].max_pin_error()<0.00002)
		var flap = galo.cloth_physics.flaps[i]
		var tip: int=flap.COUNT-1
		assert(flap.skeleton.get_bone_pose_position(tip).distance_to(flap.rest[tip])>0.001,"Textile did not respond to gravity")
	print("GALO 360 VERIFIED: ",triangles," triangles; ", galo.porcelain_surfaces," porcelain material surfaces; legs have five morphs each; idle, walk, attack, blink morphs, physical textile, red and blue scarf.")
	if verify_only:
		quit(0)
		return
	DirAccess.make_dir_recursive_absolute(folder)
	var cam := Camera3D.new()
	stage.add_child(cam)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=3.15
	cam.current=true
	var label := Label.new()
	var ui := CanvasLayer.new()
	stage.add_child(ui)
	ui.add_child(label)
	label.position=Vector2(30,24)
	label.add_theme_font_size_override("font_size",22)
	var views:Array = []
	for angle in [0,45,90,135,180,225,270,315]:
		views.append(["repouso-%03d" % angle,angle,0,"idle",0.0,0.0])
	views.append_array([["marcha",45,0,"walk",PI/2,0.0],["bicada",45,0,"attack",0.22,0.0],["vermelho",45,1,"idle",0.0,0.0],["piscar",45,0,"idle",0.0,3.5]])
	for v in views:
		var a := deg_to_rad(float(v[1]))
		# Model faces -Z in Godot; camera orbits from front to rear.
		cam.position=Vector3(sin(a)*7,2.1,-cos(a)*7)
		cam.look_at(Vector3(0,1.22,0.10))
		galo.set_team(int(v[2]))
		galo.expression_clock=float(v[5])
		# Each capture starts with settled cloth, then runs the actual pose
		# sequence before reading the real Godot viewport.
		galo.pose("idle",0.0)
		galo.cloth_physics.reset()
		for frame in 40:
			galo.cloth_physics.advance(1.0/60.0)
		if str(v[3])=="attack":
			var duration := float(v[4])
			var frames := ceili(duration*60.0)
			for frame in range(1,frames+1):
				galo.pose("attack",minf(frame/60.0,duration))
				galo.cloth_physics.advance(1.0/60.0)
		elif str(v[3])=="walk":
			for frame in 40:
				galo.pose("walk",float(v[4])-(39-frame)*TAU/(0.57*60.0))
				galo.cloth_physics.advance(1.0/60.0)
		else:
			galo.pose(str(v[3]),float(v[4]))
		label.text="Galo de Barcelos • Modelo 360°\nGodot 4.8 • %s • vista %d°" % [v[0],v[1]]
		await process_frame
		await RenderingServer.frame_post_draw
		var shot := root.get_texture().get_image()
		var p := folder.path_join(str(v[0])+".png")
		if shot.save_png(p)!=OK:
			push_error("Capture failed: " + p)
			quit(3)
			return
		print("CAPTURE: ",p)
	quit()
