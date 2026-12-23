extends SceneTree
# Run with Godot 4.8 against the approved project, not as Unity runtime code.
func _initialize() -> void:
	call_deferred("_export")

func _export() -> void:
	var out := OS.get_cmdline_user_args()[0]
	var c := CaretoVisual.new()
	root.add_child(c)
	var g := GaloVisual360.new()
	root.add_child(g)
	g.set_physics_process(false)
	await process_frame
	var f := FileAccess.open(out+"/careto-motion.bytes",FileAccess.WRITE)
	f.store_buffer("DBM1".to_utf8_buffer())
	var names := ["Rig","Pelvis","Torso","Head","RightShoulder","RightElbow","RightHand","LeftShoulder","LeftElbow","LeftHand","RightHip","RightKnee","RightFoot","LeftHip","LeftKnee","LeftFoot"]
	f.store_32(names.size())
	for n in names: f.store_pascal_string(n)
	var clips := [["idle",2.0],["walk",CaretoVisual.WALK_PERIOD],["run",CaretoVisual.RUN_PERIOD],["attack",CaretoVisual.ATTACK_DURATION],["defeat",PI/6.0]]
	f.store_32(clips.size())
	for clip in clips:
		var state: String=clip[0]
		var duration: float=clip[1]
		var frames:=ceili(duration*240)+1
		f.store_pascal_string(state)
		f.store_float(duration)
		f.store_32(frames)
		for frame in frames:
			var u:=float(frame)/(frames-1)
			c.pose(state,u*TAU if state in ["idle","walk","run"] else u*duration)
			for name in names:
				var joint:Node3D=c.joints[name]
				var p:=joint.position
				var q:=joint.quaternion
				var s:=joint.scale
				# glTFast reflects the X axis, so Unity's node transforms do too.
				for value in [-p.x,p.y,p.z,q.x,-q.y,-q.z,q.w,s.x,s.y,s.z]:
					f.store_float(value)
	f.close()
	var fields:=FileAccess.open(out+"/galo-fields.bytes",FileAccess.WRITE)
	fields.store_buffer("DBF1".to_utf8_buffer())
	var data: Array=load("res://assets/galo-cloth-fields.res").get_meta("fields")
	fields.store_32(data.size())
	for field in data:
		fields.store_pascal_string(field.name)
		for x in [field.origin.x,field.origin.y,field.origin.z]: fields.store_float(x)
		for x in [field.dims.x,field.dims.y,field.dims.z]: fields.store_32(x)
		fields.store_float(field.step)
		fields.store_float(field.quant)
		fields.store_32(field.data.size())
		fields.store_buffer(field.data)
	fields.close()
	var cloth:=FileAccess.open(out+"/galo-flaps.bytes",FileAccess.WRITE)
	cloth.store_buffer("DBC1".to_utf8_buffer())
	cloth.store_32(2)
	for flap in g.cloth_physics.flaps:
		cloth.store_pascal_string(flap.drawable.name)
		var a:Array=flap.drawable.mesh.surface_get_arrays(0)
		var verts:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
		var normal:PackedVector3Array=a[Mesh.ARRAY_NORMAL]
		var uv:PackedVector2Array=a[Mesh.ARRAY_TEX_UV]
		var idx:PackedInt32Array=a[Mesh.ARRAY_INDEX]
		var bones:PackedInt32Array=a[Mesh.ARRAY_BONES]
		var weights:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
		cloth.store_32(verts.size())
		for i in verts.size():
			var v:=verts[i]
			var n:=normal[i]
			for value in [-v.x,v.y,v.z,-n.x,n.y,n.z,uv[i].x,1.0-uv[i].y]: cloth.store_float(value)
			for k in 4: cloth.store_32(bones[i*4+k])
			for k in 4: cloth.store_float(weights[i*4+k])
		cloth.store_32(idx.size())
		for i in range(0,idx.size(),3):
			cloth.store_32(idx[i])
			cloth.store_32(idx[i+2])
			cloth.store_32(idx[i+1])
		cloth.store_32(flap.rest.size())
		for p in flap.rest:
			for value in [-p.x,p.y,p.z]: cloth.store_float(value)
	cloth.close()
	print("Exported %d exact motion clips and %d collision fields"%[clips.size(),data.size()])
	quit()
