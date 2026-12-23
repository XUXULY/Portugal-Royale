extends SceneTree
## Verify real boot geometry, world-space contacts, flight and full-body movement.
func _initialize() -> void:
	call_deferred("_run")

func _minimum_sole_height(careto:CaretoVisual,side:String) -> float:
	var foot:Node3D=careto.joints[side+"Foot"]
	var low:=INF
	for v in careto.sole_points[side]:
		low=minf(low,(foot.global_transform*v).y)
	return low-careto.global_position.y

func _verify_profile(c:CaretoVisual,running:bool) -> void:
	var period:=CaretoVisual.RUN_PERIOD if running else CaretoVisual.WALK_PERIOD
	var speed:=CaretoVisual.UNIT_SPEED if running else CaretoVisual.WALK_SPEED
	var stance:=CaretoVisual.RUN_STANCE if running else CaretoVisual.STANCE_FRACTION
	var state:="run" if running else "walk"
	var max_contact_error:=0.0
	var max_slide:=0.0
	var max_lift:=0.0
	var min_height:=INF
	var max_target_error:=0.0
	var max_staff_error:=0.0
	var min_staff_height:=INF
	var max_staff_rotation:=0.0
	var max_arm_swing:=0.0
	var min_arm_swing:=INF
	var max_body_y:=-INF
	var min_body_y:=INF
	var flight_samples:=0
	var double_support:=0
	var min_knee_bend:=INF
	var prev_ankle:Dictionary={}
	var flat_previous:Dictionary={}
	for heading in [0.0,PI/3.0,PI,TAU*.83]:
		c.rotation.y=heading
		var forward:=c.global_basis*Vector3.FORWARD
		flat_previous.clear()
		prev_ankle.clear()
		for i in 481:
			var p_cycle:=float(i)/240.0
			var t:=p_cycle*period
			var phase:=p_cycle*TAU
			c.position=forward*speed*t
			c.pose(state,phase)
			var supports:=0
			for side in ["Right","Left"]:
				var p:=fposmod(p_cycle+(0.5 if side=="Left" else 0.0),1.0)
				var height:=_minimum_sole_height(c,side)
				min_height=minf(min_height,height)
				var sample:=c._run_foot(p) if running else c._walk_foot(p)
				max_target_error=maxf(max_target_error,absf(height-sample.y*CaretoVisual.MODEL_SCALE))
				if p<stance:
					supports+=1
					max_contact_error=maxf(max_contact_error,absf(height))
				else:
					max_lift=maxf(max_lift,height)
				var flat:=p>stance*.20 and p<stance*.65
				var ankle:Vector3=c.joints[side+"Foot"].global_position
				if flat and flat_previous.get(side,false):
					max_slide=maxf(max_slide,ankle.distance_to(prev_ankle[side]))
				flat_previous[side]=flat
				prev_ankle[side]=ankle
				var hip:Vector3=c.joints[side+"Hip"].global_position
				var knee:Vector3=c.joints[side+"Knee"].global_position
				var axis:Vector3=ankle-hip
				var projection:Vector3=hip+axis*clampf((knee-hip).dot(axis)/axis.length_squared(),0.0,1.0)
				min_knee_bend=minf(min_knee_bend,(knee-projection).dot(forward))
				assert((knee-projection).dot(forward)>0.0,"Knee bends backward")
			if supports==0:
				flight_samples+=1
				assert(running,"Walking: both feet airborne")
				# At the two flight boundaries the departing foot has zero lift.
				if minf(fposmod(p_cycle,0.5)-stance,0.5-fposmod(p_cycle,0.5))>.006:
					assert(_minimum_sole_height(c,"Right")>0.0001 and _minimum_sole_height(c,"Left")>0.0001,"Running lacks flight")
			if supports==2:
				double_support+=1
				assert(not running,"Running: both feet planted")
			var rig:Node3D=c.joints["Rig"]
			max_body_y=maxf(max_body_y,rig.position.y)
			min_body_y=minf(min_body_y,rig.position.y)
			var arm:Node3D=c.joints["LeftShoulder"]
			max_arm_swing=maxf(max_arm_swing,arm.rotation.x)
			min_arm_swing=minf(min_arm_swing,arm.rotation.x)
			var hand:Node3D=c.joints["RightHand"]
			var torso:Node3D=c.joints["Torso"]
			var wrist:=Vector3(.48,.205+(.048 if running else .022)*sin(phase-.25),-.19+(.145 if running else .085)*cos(phase))
			max_staff_error=maxf(max_staff_error,hand.global_position.distance_to(torso.to_global(wrist)))
			min_staff_height=minf(min_staff_height,minf(hand.to_global(Vector3(.023,.588,-.067)).y,hand.to_global(Vector3(.02,-.60,-.067)).y)-.07)
			var staff_axis:Vector3=(c.model.global_basis.inverse()*hand.global_basis).y.normalized()
			max_staff_rotation=maxf(max_staff_rotation,staff_axis.angle_to(Vector3.UP))
	print("%s: contact=%.6f slide=%.6f lift=%.6f minimum=%.6f target error=%.6f wrist=%.6f staff-floor=%.3f pole tilt=%.3f flight=%d double-support=%d arm=%.3f body travel=%.3f min-knee=%.4f" % [state,max_contact_error,max_slide,max_lift,min_height,max_target_error,max_staff_error,min_staff_height,max_staff_rotation,flight_samples,double_support,max_arm_swing-min_arm_swing,max_body_y-min_body_y,min_knee_bend])
	assert(max_contact_error<.003,"Boot loses contact")
	assert(min_height>-.003,"Boot penetrates floor")
	assert(max_target_error<.003,"Leg target unreachable")
	assert(max_slide<.002,"Flat boot slides")
	assert(max_staff_error<.003 and min_staff_height>.20,"Staff grip/ground error")
	assert(max_staff_rotation<.4,"Staff not carried naturally")
	assert(max_arm_swing-min_arm_swing>(1.1 if running else .65),"Free arm lacks pump")
	assert(max_body_y-min_body_y>(.065 if running else .020),"Body not following gait")
	if running:
		assert(flight_samples>0 and double_support==0)
		assert(max_lift>.19 and max_lift<.32)
	else:
		assert(flight_samples==0 and double_support>0)
		assert(max_lift>.07 and max_lift<.14)

func _run() -> void:
	var c:=CaretoVisual.new()
	root.add_child(c)
	await process_frame
	_verify_profile(c,false)
	_verify_profile(c,true)
	c.position=Vector3.ZERO
	for state in ["idle","attack"]:
		for i in 121:
			c.pose(state,i*CaretoVisual.ATTACK_DURATION/120.0)
			for side in ["Right","Left"]:
				assert(absf(_minimum_sole_height(c,side))<.003,"Stationary boot contact")
	c.animate(1.0/60,true)
	assert(c.clip=="run","Normal movement must be original-speed running")
	c.animate(1.0/60,true,10.0,CaretoVisual.WALK_SPEED/CaretoVisual.UNIT_SPEED)
	assert(c.clip=="walk","Slow movement must walk")
	print("CARETO WALK + RUN VERIFIED")
	quit()
