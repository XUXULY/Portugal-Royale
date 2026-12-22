extends SceneTree
var failures := 0
func check(condition: bool, message: String) -> void:
	if not condition:
		failures+=1
		push_error("FAIL: "+message)
	else:print("PASS: "+message)

func _initialize() -> void:
	call_deferred("_test")

func _test() -> void:
	var model:=GaloVisual.new()
	root.add_child(model)
	await process_frame
	check(model.ribbon!=null and model.left_leg!=null and model.head!=null,"GLB articulated joints imported")
	check(model.eyes.size()==2 and model.lids.size()==2 and model.wings.size()==2 and model.feet.size()==2 and model.toes.size()==6 and model.jaw!=null, "independent animated body and face joints")
	model.set_team(1)
	var textile := model.ribbon.material_override as StandardMaterial3D
	check(textile.albedo_texture!=null and textile.normal_enabled and textile.normal_texture!=null and textile.roughness>=0.75,"woven fabric maps and matte finish")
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
