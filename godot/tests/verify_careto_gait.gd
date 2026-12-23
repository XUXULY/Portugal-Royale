extends SceneTree
## Verify the actual imported boot meshes, not just the intended animation.
func _initialize() -> void:
	call_deferred("_run")

func _minimum_sole_height(careto:CaretoVisual,side:String) -> float:
	var foot:Node3D=careto.joints[side+"Foot"]
	var low:=INF
	for v in careto.sole_points[side]:
		low=minf(low,(foot.global_transform*v).y)
	return low-careto.global_position.y

func _run() -> void:
	var careto:=CaretoVisual.new()
	root.add_child(careto)
	await process_frame
	var max_contact_error:=0.0
	var max_slide:=0.0
	var max_lift:=0.0
	var minimum_height:=INF
	var support_samples:=0
	var flat_previous:Dictionary={}
	var previous_ankle:Dictionary={}
	for heading in [0.0,PI/3.0,PI,TAU*0.83]:
		careto.rotation.y=heading
		var forward:=careto.global_basis*Vector3.FORWARD
		flat_previous.clear()
		previous_ankle.clear()
		for i in 241:
			var t:=float(i)/240.0
			careto.position=forward*CaretoVisual.UNIT_SPEED*t
			var phase:=t/CaretoVisual.WALK_PERIOD*TAU
			careto.pose("walk",phase)
			var supports:=0
			for side in ["Right","Left"]:
				var p:=fposmod(phase/TAU+(0.5 if side=="Left" else 0.0),1.0)
				var height:=_minimum_sole_height(careto,side)
				minimum_height=minf(minimum_height,height)
				if p<CaretoVisual.STANCE_FRACTION:
					supports+=1
					max_contact_error=maxf(max_contact_error,absf(height))
				else:
					max_lift=maxf(max_lift,height)
				var flat:=p>0.10 and p<0.45
				var ankle:Vector3=careto.joints[side+"Foot"].global_position
				if flat and flat_previous.get(side,false):
					max_slide=maxf(max_slide,ankle.distance_to(previous_ankle[side]))
				flat_previous[side]=flat
				previous_ankle[side]=ankle
				var hip:Vector3=careto.joints[side+"Hip"].global_position
				var knee:Vector3=careto.joints[side+"Knee"].global_position
				var axis:Vector3=ankle-hip
				var projection:Vector3=hip+axis*clampf((knee-hip).dot(axis)/axis.length_squared(),0.0,1.0)
				assert((knee-projection).dot(forward)>0.0,"Knee bends backward")
			assert(supports>=1,"Both feet airborne")
			support_samples+=supports
	careto.position=Vector3.ZERO
	for state in ["idle","attack"]:
		for i in 121:
			careto.pose(state,i*CaretoVisual.ATTACK_DURATION/120.0)
			for side in ["Right","Left"]:
				max_contact_error=maxf(max_contact_error,absf(_minimum_sole_height(careto,side)))
	print("GAIT: contact error=%.6f, per-sample slide=%.6f, swing clearance=%.6f, min height=%.6f, support samples=%d" % [max_contact_error,max_slide,max_lift,minimum_height,support_samples])
	assert(max_contact_error<0.003,"Boot loses contact")
	assert(minimum_height>-0.003,"Boot penetrates floor")
	assert(max_slide<0.002,"Flat boot slides")
	assert(max_lift>0.10 and max_lift<0.18,"Incorrect swing clearance")
	print("CARETO GAIT VERIFIED")
	quit()
