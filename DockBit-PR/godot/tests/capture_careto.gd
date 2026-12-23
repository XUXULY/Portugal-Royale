extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args:=OS.get_cmdline_user_args()
	var verify_only:="--verify-only" in args
	if not verify_only and DisplayServer.get_name()=="headless":
		push_error("Graphical display required")
		quit(2)
		return
	var folder:=args[0] if not args.is_empty() else "user://careto-captures"
	var stage:=Node3D.new()
	root.add_child(stage)
	RoyalStyle.environment(stage,Color("#344955"))
	RoyalStyle.cylinder(stage,1.14,1.19,0.12,Vector3(0,-0.06,0),Color("#52616a"))
	var careto:=CaretoVisual.new()
	stage.add_child(careto)
	await process_frame
	assert(careto.joints.size()==27,"articulations")
	assert(careto.mask_meshes.size()==1,"team mask missing")
	assert(careto.flexible.size()>=24,"textile groups missing")
	assert(careto.pendulums.size()==9,"bell/clapper/hat pendulums")
	assert(CaretoVisual.CARD_QUANTITY==3 and CaretoVisual.CARD_COST==3)
	assert(CaretoVisual.UNIT_HP==255 and CaretoVisual.UNIT_DAMAGE==80 and CaretoVisual.UNIT_SPEED==2.3)
	var triangles:=0
	for m in careto.model.find_children("*","MeshInstance3D",true,false):
		for k in m.mesh.get_surface_count():
			var a:Array=m.mesh.surface_get_arrays(k)
			triangles+=a[Mesh.ARRAY_INDEX].size()/3 if a[Mesh.ARRAY_INDEX]!=null else a[Mesh.ARRAY_VERTEX].size()/3
	for f in careto.flexible:
		var mesh:MeshInstance3D=f.mesh
		var a:Array=mesh.mesh.surface_get_arrays(0)
		var uv:PackedVector2Array=a[Mesh.ARRAY_TEX_UV2]
		assert(uv.size()==a[Mesh.ARRAY_VERTEX].size(),"Root/tip UV2 missing")
		var lo:=1.0;var hi:=0.0
		for p in uv:
			lo=minf(lo,p.x);hi=maxf(hi,p.x)
		assert(lo<0.01 and hi>0.99,"No fixed root/free tip")
	careto.set_team(0)
	assert((careto.mask_meshes[0].material_override as StandardMaterial3D).albedo_color==CaretoVisual.TEAM_MASK[0])
	careto.set_team(1)
	assert((careto.mask_meshes[0].material_override as StandardMaterial3D).albedo_color==CaretoVisual.TEAM_MASK[1])
	var max_bend:=0.0;var max_bell:=0.0
	for frame in 150:
		var t:=float(frame)/60.0
		careto.position=Vector3(sin(t*3)*0.20,0,-t*.5)
		careto.rotation.y=sin(t*3.0)*.4
		careto.animate(1.0/60,frame<80,(frame-80)/60.0 if frame>=80 and frame<128 else 10.0)
		for f in careto.flexible:
			assert((f.bend as Vector3).is_finite())
			max_bend=maxf(max_bend,(f.bend as Vector3).length())
		for p in careto.pendulums:
			assert((p.angle as Vector2).length()<=float(p.limit)+0.001)
			max_bell=maxf(max_bell,(p.angle as Vector2).length())
	assert(max_bend>0.001 and max_bell>0.01,"No inertial response")
	print("CARETO VERIFIED: ",triangles," triangles, ",careto.flexible.size()," independently driven flexible batches, ",careto.pendulums.size()," pendulums; peaks ",max_bend," / ",max_bell,"; blue/red mask; walk/run, attack, idle")
	if verify_only:
		quit()
		return
	DirAccess.make_dir_recursive_absolute(folder)
	careto.position=Vector3.ZERO
	careto.rotation=Vector3.ZERO
	var cam:=Camera3D.new();stage.add_child(cam)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL;cam.size=2.62;cam.current=true
	var canvas:=CanvasLayer.new();stage.add_child(canvas)
	var label:=Label.new();canvas.add_child(label);label.position=Vector2(24,22);label.add_theme_font_size_override("font_size",22)
	var views:Array=[]
	for team in [0,1]:
		for angle in [0,45,90,135,180,225,270,315]: views.append(["%s-%03d"%["azul" if team==0 else "vermelho",angle],angle,team,"idle",0.0])
	views.append_array([["corrida",45,0,"run",PI*.90],["ataque",45,1,"attack",CaretoVisual.ATTACK_CONTACT],["repouso-vermelho",45,1,"idle",0.0]])
	for v in views:
		careto.set_team(int(v[2]));careto.pose("idle",0.0);careto.reset_physics()
		for i in 36: careto.advance_physics(1.0/60.0)
		if v[3]=="run":
			for frame in 32:
				careto.pose("run",float(v[4])-(31-frame)*TAU/(CaretoVisual.RUN_PERIOD*60.0));careto.advance_physics(1.0/60.0)
		elif v[3]=="attack":
			for frame in range(1,ceili(float(v[4])*60.0)+1):
				careto.pose("attack",minf(float(frame)/60.0,float(v[4])));careto.advance_physics(1.0/60.0)
		var a:=deg_to_rad(float(v[1]));cam.position=Vector3(6*sin(a),1.75,-6*cos(a));cam.look_at(Vector3(0,1.01,0))
		label.text="Careto de Podence • Godot 4.8\n%s • %d°"%[v[0],v[1]]
		await process_frame;await RenderingServer.frame_post_draw
		var shot:=root.get_texture().get_image();var p:=folder.path_join(str(v[0])+".png")
		assert(shot.save_png(p)==OK,"Screenshot failed")
		print("CAPTURE: ",p)
	# Three-per-card formation in arena-style top-down orthographic view.
	careto.hide()
	var group:=Node3D.new();stage.add_child(group)
	for team in [0,1]:
		for i in 3:
			var unit:=CaretoVisual.new();unit.team=team;group.add_child(unit)
			unit.position=Vector3((i-1)*1.25,0,-1.30 if team==1 else 1.30)
			unit.rotation.y=PI if team==1 else 0.0
			unit.pose("run",i*2.0);unit.reset_physics()
	cam.size=6.9;cam.position=Vector3(0,8.5,7.1);cam.look_at(Vector3(0,.7,0))
	label.text="Teste de leitura à distância — três Caretos por equipa"
	await process_frame;await RenderingServer.frame_post_draw
	assert(root.get_texture().get_image().save_png(folder.path_join("formacao.png"))==OK)
	quit()
