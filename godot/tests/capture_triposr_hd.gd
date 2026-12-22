extends SceneTree
# Static comparison only: never replace the approved in-game animated Galo.
func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2:
		push_error("Expected path to GLB and output directory")
		quit(2)
		return
	if DisplayServer.get_name() == "headless":
		push_error("A real graphical Godot viewport is required")
		quit(3)
		return
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error := document.append_from_file(args[0], state)
	if error != OK:
		push_error("TripoSR GLB import error: " + str(error))
		quit(4)
		return
	var stage := Node3D.new()
	root.add_child(stage)
	RoyalStyle.environment(stage, Color("#304c5d"))
	RoyalStyle.cylinder(stage,1.64,1.80,0.22,Vector3(0,-0.13,0),Color("#303f49"))
	RoyalStyle.cylinder(stage,1.72,1.72,0.06,Vector3(0,-0.025,0),Color("#485860"))
	var pivot := Node3D.new()
	stage.add_child(pivot)
	var imported := document.generate_scene(state) as Node3D
	pivot.add_child(imported)
	await process_frame
	var bounds := AABB()
	var first := true
	var triangles := 0
	var meshes: Array[MeshInstance3D] = []
	if imported is MeshInstance3D:
		meshes.append(imported)
	for node in imported.find_children("*","MeshInstance3D",true,false):
		meshes.append(node as MeshInstance3D)
	for m in meshes:
		if m.mesh == null:
			continue
		var b := m.global_transform * m.get_aabb()
		bounds = b if first else bounds.merge(b)
		first = false
		for surface in m.mesh.get_surface_count():
			var original_material := m.mesh.surface_get_material(surface) as StandardMaterial3D
			if original_material == null or original_material.albedo_texture == null:
				push_error("Expected a genuine UV textured GLB")
				quit(6)
				return
			var material := original_material.duplicate() as StandardMaterial3D
			if not "--lit" in args:
				material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			material.cull_mode = BaseMaterial3D.CULL_DISABLED
			m.set_surface_override_material(surface,material)
			var arrays := m.mesh.surface_get_arrays(surface)
			triangles += arrays[Mesh.ARRAY_INDEX].size()/3 if arrays[Mesh.ARRAY_INDEX] != null else arrays[Mesh.ARRAY_VERTEX].size()/3
	if first or bounds.size.y < 0.001:
		push_error("No usable 3D mesh")
		quit(5)
		return
	var scale_factor := 2.45 / bounds.size.y
	pivot.scale = Vector3.ONE*scale_factor
	imported.position = -Vector3(bounds.get_center().x,bounds.position.y,bounds.get_center().z)
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 3.25
	camera.current = true
	var ui := CanvasLayer.new()
	stage.add_child(ui)
	var title := Label.new()
	title.position=Vector2(35,25)
	title.text="Galo de Barcelos • TripoSR HD\n512³ superfície | Textura UV 4096² | Protótipo estático"
	if "--projected" in args:
		title.text="Galo de Barcelos • TripoSR HD + projeção da carta\n512³ superfície | Textura UV 4096² | Protótipo estático"
	title.add_theme_font_size_override("font_size",22)
	ui.add_child(title)
	var angle_label:=Label.new()
	angle_label.position=Vector2(35,90)
	angle_label.add_theme_font_size_override("font_size",17)
	ui.add_child(angle_label)
	DirAccess.make_dir_recursive_absolute(args[1])
	for azimuth in [0,90,135,180,225,270]:
		var a:=deg_to_rad(float(azimuth))
		camera.position=Vector3(sin(a)*7,2.1,cos(a)*7)
		camera.look_at(Vector3(0,1.23,0))
		angle_label.text="Vista: %d° | %d triângulos" % [azimuth,triangles]
		await process_frame
		await RenderingServer.frame_post_draw
		var shot:=root.get_texture().get_image()
		var result:=shot.save_png(args[1].path_join("triposr-%03d.png" % azimuth))
		if result!=OK:
			push_error("Viewport PNG save failed")
			quit(6)
			return
	print("TRIPOSR GODOT CAPTURES: OK (",triangles," triangles)")
	quit()
