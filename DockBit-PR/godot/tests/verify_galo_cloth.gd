extends SceneTree
# Deterministic gameplay motion, not an image or a canned flap morph.
func _initialize() -> void:
	call_deferred("_test")

func _test() -> void:
	var galo := GaloVisual360.new()
	root.add_child(galo)
	galo.set_physics_process(false)
	var physics = galo.cloth_physics
	assert(physics!=null and physics.flaps.size()==2)
	var originals: Array[PackedVector3Array] = []
	for flap in physics.flaps:
		originals.append(flap.positions.duplicate())
		assert(flap.drawable.mesh.get_blend_shape_count()==0)
		assert(flap.skeleton.get_bone_count()==45)
		assert(flap.drawable.skin.get_bind_count()==45)
		assert(flap.max_pin_error()<0.00001)
	var worst_penetration := 0.0
	var worst_stretch := 1.0
	var gravity_moved := 0.0
	var peak_lag := 0.0
	var worst_render_penetration := 0.0
	var peak_render_displacement := 0.0
	var max_skin_move := 0.0
	var t0 := Time.get_ticks_usec()
	for frame in 200:
		var t := frame/60.0
		if frame<45:
			galo.pose("idle",0.0)
		elif frame<110:
			galo.position=Vector3(sin((t-0.75)*2.1)*0.45,0,-(t-0.75)*0.65)
			galo.rotation.y=sin((t-0.75)*3.4)*0.7
			galo.pose("walk",t*TAU/0.57)
		elif frame<133:
			galo.pose("attack",(frame-110)/60.0)
		else:
			galo.pose("idle",0.0)
		physics.advance(1.0/60.0)
		for flap in physics.flaps:
			assert(flap.max_pin_error()<0.00002,"Pin detached")
			for i in range(flap.ROOT_ROW,flap.COUNT):
				var p: Vector3 = flap.positions[i]
				assert(p.is_finite())
				for field in physics.fields:
					worst_penetration=maxf(worst_penetration,-field.distance(field.inverse*p)*field.scale_factor)
				var rel: Vector3 = flap.drawable.global_transform*flap.rest[i]
				if frame>=45 and frame<133:
					peak_lag=maxf(peak_lag,p.distance_to(rel))
				max_skin_move=maxf(max_skin_move,flap.skeleton.get_bone_pose_position(i).distance_to(flap.rest[i]))
			# Check actual skinned render vertices, not only the proxy particles.
			# The first 12% of the flap is sewn inside the fixed knot.
			if frame%5==0 or (frame>=117 and frame<=127):
				flap.skeleton.force_update_all_bone_transforms()
				var arr: Array=flap.drawable.mesh.surface_get_arrays(0)
				var transforms: Array[Transform3D]=[]
				for k in flap.COUNT:
					transforms.append(flap.skeleton.get_bone_global_pose(k)*flap.drawable.skin.get_bind_pose(k))
				for k in range(0,arr[Mesh.ARRAY_VERTEX].size(),3):
					if arr[Mesh.ARRAY_TEX_UV][k].y>0.88: continue
					var p := Vector3.ZERO
					for j in 4:
						p+=(transforms[arr[Mesh.ARRAY_BONES][k*4+j]]*arr[Mesh.ARRAY_VERTEX][k])*arr[Mesh.ARRAY_WEIGHTS][k*4+j]
					peak_render_displacement=maxf(peak_render_displacement,p.distance_to(arr[Mesh.ARRAY_VERTEX][k]))
					var world: Vector3=flap.drawable.global_transform*p
					for field in physics.fields:
						worst_render_penetration=maxf(worst_render_penetration,-field.distance(field.inverse*world)*field.scale_factor)
			# Test length preservation on direct structural constraints.
			for i in flap.edges_a.size():
				if flap.compliance[i]>0.00000002: continue
				var a: int = flap.edges_a[i]
				var b: int = flap.edges_b[i]
				var length: float = flap.edge_length[i]*flap.rest_scale
				if length>0.004:
					worst_stretch=maxf(worst_stretch,flap.positions[a].distance_to(flap.positions[b])/length)
		if frame==44:
			for side in 2:
				var flap = physics.flaps[side]
				for i in range(flap.ROOT_ROW,flap.COUNT):
					gravity_moved=maxf(gravity_moved,originals[side][i].distance_to(flap.positions[i]))
	print("CLOTH REPORT: steps=",physics.steps," gravity displacement=",gravity_moved," movement lag=",peak_lag," skin displacement=",max_skin_move," peak particle penetration=",worst_penetration," peak render penetration=",worst_render_penetration," render displacement=",peak_render_displacement," peak stretch=",worst_stretch," ms/frame=",(Time.get_ticks_usec()-t0)/200000.0)
	assert(physics.steps==200)
	assert(gravity_moved>0.003,"Gravity had no effect")
	assert(peak_lag>0.008,"No inertial cloth motion")
	assert(max_skin_move>0.008,"Render mesh did not follow simulation")
	assert(worst_penetration<0.003,"Particle ceramic penetration")
	assert(peak_render_displacement>0.008,"Skinned render vertices did not move")
	assert(worst_render_penetration<0.004,"Skinned render vertices penetrated ceramic")
	assert(worst_stretch<1.6,"Cloth excessively stretched")
	# Reset on teleport, with every pinned root still attached.
	galo.position=Vector3(10,0,10)
	physics.advance(1.0/60.0)
	for flap in physics.flaps:
		assert(flap.max_pin_error()<0.00002)
		for p in flap.positions:
			assert(p.distance_to(galo.global_position)<3.0)
	print("GALO CLOTH VERIFIED: gravity, inertia, stretch, pinned roots, ceramic contacts, skinning, teleport")
	quit()
