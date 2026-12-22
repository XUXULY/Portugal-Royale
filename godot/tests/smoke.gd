extends SceneTree
var failures := 0
func check(condition: bool, message: String) -> void:
	if not condition:
		failures+=1
		push_error("FAIL: "+message)
	else:print("PASS: "+message)

# Inspect the imported triangle surfaces, not just bounding boxes. A vertical
# line through each crest section must meet the skull and both sides of the
# comb, with a measurable overlap (buried root) and a visible red tip.
func local_faces(mesh_node: MeshInstance3D, relative_to: Node3D) -> PackedVector3Array:
	var faces := mesh_node.mesh.get_faces()
	var transform_to_head := relative_to.global_transform.affine_inverse() * mesh_node.global_transform
	for i in faces.size():
		faces[i] = transform_to_head * faces[i]
	return faces

func vertical_hits(faces: PackedVector3Array, x: float, z: float) -> Array[float]:
	var heights: Array[float] = []
	for i in range(0, faces.size(), 3):
		# Barycentric intersection of a vertical line and a triangle projected
		# onto XZ. Double sided and robust to triangle winding.
		var a := faces[i]
		var b := faces[i+1]
		var c := faces[i+2]
		var det := (b.z-c.z)*(a.x-c.x)+(c.x-b.x)*(a.z-c.z)
		if absf(det)<1.0e-12:
			continue
		var u := ((b.z-c.z)*(x-c.x)+(c.x-b.x)*(z-c.z))/det
		var v := ((c.z-a.z)*(x-c.x)+(a.x-c.x)*(z-c.z))/det
		if u>=-0.00001 and v>=-0.00001 and u+v<=1.00001:
			heights.append(u*a.y+v*b.y+(1.0-u-v)*c.y)
	return heights

func test_comb_attachment(model: GaloVisual) -> void:
	var skull := model.head.find_child("HeadMesh",true,false) as MeshInstance3D
	var crest := model.comb.find_child("CombMesh",true,false) as MeshInstance3D
	check(skull!=null and crest!=null and model.comb.get_parent()==model.head,"crest and skull share the head hierarchy")
	if skull==null or crest==null:
		return
	var skull_faces := local_faces(skull,model.head)
	var comb_faces := local_faces(crest,model.head)
	var connected := true
	var min_overlap := 1.0
	for z in [-0.202,-0.18,-0.15,-0.12,-0.09,-0.06,-0.03,0.0,0.02]:
		var scalp := vertical_hits(skull_faces,0.006,z)
		var comb := vertical_hits(comb_faces,0.006,z)
		if scalp.is_empty() or comb.size()<2:
			connected=false
			print("Missing attachment slice: ",z)
			continue
		var skull_top: float = scalp.max()
		var bottom: float = comb.min()
		var top: float = comb.max()
		var overlap := skull_top-bottom
		min_overlap = minf(min_overlap,overlap)
		if overlap<0.008 or top<skull_top+0.006:
			connected=false
			print("Bad contact at ",z,": scalp=",skull_top," root=",bottom," tip=",top)
	check(connected,"nine imported crest slices penetrate skull with no air gap (minimum "+str(snappedf(min_overlap,0.001))+" model units)")
	var fixed := true
	var base := model.comb.transform
	for state in ["idle","walk","attack"]:
		for k in range(61):
			model.pose(state, k/60.0*(0.36 if state=="attack" else TAU))
			fixed = fixed and model.comb.transform.is_equal_approx(base)
	check(fixed,"crest attachment cannot separate across 183 animated poses")

func test_physical_surfaces(model: GaloVisual) -> void:
	var glazed := 0
	var optical := 0
	var painted := 0
	for n in model.model.find_children("*","MeshInstance3D",true,false):
		var drawable := n as MeshInstance3D
		for i in drawable.mesh.get_surface_count():
			var source := drawable.mesh.surface_get_material(i) as StandardMaterial3D
			var mat := drawable.get_active_material(i) as StandardMaterial3D
			if source==null or mat==null:
				continue
			if source.resource_name.begins_with("Porcelain"):
				if (mat.uv1_triplanar or source.resource_name.begins_with("Porcelain painted wing")) and mat.normal_enabled and mat.normal_texture!=null and mat.albedo_texture!=null and mat.roughness_texture!=null and mat.clearcoat_enabled and is_zero_approx(mat.metallic):
					glazed+=1
				if source.resource_name.begins_with("Porcelain painted wing") and not mat.uv1_triplanar and mat.albedo_texture!=null:
					painted+=1
			if source.resource_name.begins_with("Amber textured iris") and mat.albedo_texture!=null:
				optical+=1
	check(glazed>25 and glazed==model.porcelain_surfaces,"actual dielectric glaze maps applied to "+str(glazed)+" surfaces")
	check(painted==2,"two UV-baked enamel wing designs")
	check(optical==2,"two independently articulated optical iris textures")

func _initialize() -> void:
	call_deferred("_test")

func _test() -> void:
	var model:=GaloVisual.new()
	root.add_child(model)
	await process_frame
	check(model.ribbon!=null and model.left_leg!=null and model.head!=null,"GLB articulated joints imported")
	check(model.eyes.size()==2 and model.lids.size()==2 and model.wings.size()==2 and model.feet.size()==2 and model.toes.size()==6 and model.jaw!=null, "independent animated body and face joints")
	test_comb_attachment(model)
	test_physical_surfaces(model)
	model.pose("idle",0.0)
	model.set_team(1)
	var textile := model.ribbon.material_override as StandardMaterial3D
	check(textile.albedo_texture!=null and textile.normal_enabled and textile.normal_texture!=null and textile.roughness>=0.85 and not textile.clearcoat_enabled and not textile.uv1_triplanar,"woven fabric maps and matte finish")
	check(model.ribbon.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV].size()>0,"real UV mapped cloth")
	check(model.ribbon.material_override.albedo_color.is_equal_approx(GaloVisual.RED),"red team material applied only to ribbon")
	check(model.ribbon_meshes.size()==3 and model.ribbon_meshes[1].material_override.albedo_color.is_equal_approx(GaloVisual.RED), "both ends of cloth follow team ribbon")
	model.expression_clock=0.0
	model.pose("idle",0.0)
	var open_lid:=model.lids[0].rotation.x
	var pupil_angle:=model.eyes[0].rotation.y
	model.expression_clock=3.50
	model.pose("idle",0.0)
	check(model.lids[0].rotation.x<open_lid-0.8, "visible eyelid blink")
	check(absf(model.eyes[0].rotation.y-pupil_angle)>0.02,"independent pupil gaze")
	var prev:=model.left_leg.rotation.x
	model.pose("walk",PI/2)
	check(model.left_leg.rotation.x<prev and model.right_leg.rotation.x>0,"alternating walk")
	model.pose("walk",PI)
	check(absf(model.toes[0].rotation.x)>0.20,"toe flex during walking")
	var morphs_ok := model.leg_sculpts.size()==2
	for leg in model.leg_sculpts:
		morphs_ok = morphs_ok and leg.get_blend_shape_count()==5 and leg.mesh.get_surface_count()==1
		var active := 0.0
		for k in range(leg.get_blend_shape_count()):
			active += leg.get_blend_shape_value(k)
		morphs_ok = morphs_ok and active >= 0.0 and active <= 1.001
	check(morphs_ok and model.leg_sculpts[0].get_blend_shape_value(2)>0.20,"seamless golden legs use actual ankle/toe morphs")

	model.pose("attack",0.22)
	check(model.head.rotation.x < -0.5,"peck head animation")
	check(model.jaw.rotation.x < -0.2 and absf(model.wings[0].rotation.z)>0.08,"beak and wing movements during attack")
	model.face_direction(Vector3(1,0,0),1.0,true)
	check(is_equal_approx(model.rotation.y,-PI/2),"continuous 3D direction")
	model.queue_free()
	var arena = load("res://scenes/arena.tscn").instantiate()
	root.add_child(arena)
	await process_frame
	arena.set_physics_process(false)
	arena.ai_enabled=false
	check(arena.actors.size()==6,"six towers/castles")
	check(arena.card.icon!=null and arena.card.custom_minimum_size.y>=200,"card uses matching illustration")
	check(not arena.deploy(0,Vector3(0,0,-5)),"enemy-side deployment prohibited")
	arena.energy[0]=5.0
	check(arena.deploy(0,Vector3(-5.5,0,6)),"Galo deploy")
	check(is_equal_approx(arena.energy[0],3.0),"cost 2 energy")
	var g:BattleActor=arena.actors[-1]
	check(g.hp==600 and g.damage==90 and g.speed==2.0 and g.interval==1.0,"original unit stats")
	for a in arena.actors:
		if a.kind!="galo":a.damage=0
	var tower:BattleActor=arena.actors[3]
	var crossed:=false
	var water:=false
	var hit:=false
	for i in range(600):
		arena.advance(1.0/60.0)
		if g.position.z < -1.0:crossed=true
		if absf(g.position.z)<1.0 and absf(absf(g.position.x)-5.5)>1.3:water=true
		if tower.hp<tower.max_hp:hit=true
	check(crossed and not water,"bridge crossing without entering water")
	check(hit,"Galo damages enemy tower")
	check(arena.time_left<150.0,"battle timer advances")
	arena.reset_battle()
	check(arena.actors.size()==6 and is_equal_approx(arena.energy[0],5.0),"restart resets match")
	arena.queue_free()
	await process_frame
	print("NATIVE GODOT SMOKE TEST: ", "PASS" if failures==0 else "FAIL")
	quit(0 if failures==0 else 1)
