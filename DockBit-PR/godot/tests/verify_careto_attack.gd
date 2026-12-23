extends SceneTree
## Tests a complete authored attack of the real character rig.
func _initialize()->void:
	call_deferred("_run")

func _sole_height(c:CaretoVisual,side:String)->float:
	var f:Node3D=c.joints[side+"Foot"]
	var low:=INF
	for v in c.sole_points[side]:
		low=minf(low,(f.global_transform*v).y)
	return low-c.global_position.y

func _run()->void:
	var c:=CaretoVisual.new()
	root.add_child(c)
	await process_frame
	var max_contact_error:=0.0
	var max_target_error:=0.0
	var min_prop_height:=INF
	var min_chest_distance:=INF
	var min_head_distance:=INF
	var max_frame_rotation:=0.0
	var max_frame_tip_motion:=0.0
	var arc_min_z:=INF
	var arc_max_z:=-INF
	var wind_yaw:=false
	var finish_yaw:=false
	var last_tip:=Vector3.ZERO
	var last_hand_basis:=Basis.IDENTITY
	var samples:=193
	for team in [0,1]:
		c.set_team(team)
		for heading in [0.0,PI*.5,PI,PI*1.5]:
			c.rotation.y=heading
			c.pose("idle",0.0)
			var idle_ankles:Dictionary={}
			for side in ["Right","Left"]:
				idle_ankles[side]=c.model.to_local(c.joints[side+"Foot"].global_position)
			var idle_hand:Transform3D=c.joints["RightHand"].global_transform
			c.reset_physics()
			for i in samples:
				var t:=CaretoVisual.ATTACK_DURATION*i/(samples-1.0)
				c.pose("attack",t)
				c.advance_physics(CaretoVisual.ATTACK_DURATION/(samples-1))
				var hand:Node3D=c.joints["RightHand"]
				var torso:Node3D=c.joints["Torso"]
				var head:Node3D=c.joints["Head"]
				var shoulder:Node3D=c.joints["RightShoulder"]
				var elbow:Node3D=c.joints["RightElbow"]
				var wrist:=c.model.to_local(hand.global_position)
				var target:=c.model.to_local(torso.to_global(c._attack_channel(t,4)))
				max_target_error=maxf(max_target_error,wrist.distance_to(target))
				# Actual imported upper and lower arm segment lengths are invariant.
				assert(absf(shoulder.global_position.distance_to(elbow.global_position)/CaretoVisual.MODEL_SCALE-(c.rest["RightElbow"] as Transform3D).origin.length())<0.0001)
				assert(absf(elbow.global_position.distance_to(hand.global_position)/CaretoVisual.MODEL_SCALE-(c.rest["RightHand"] as Transform3D).origin.length())<0.0001)
				for side in ["Right","Left"]:
					var ankle:Vector3=c.model.to_local(c.joints[side+"Foot"].global_position)
					assert(ankle.distance_to(idle_ankles[side])<0.001,"Foot slid")
					max_contact_error=maxf(max_contact_error,absf(_sole_height(c,side)))
				# Shaft axis from endpoints in the imported hand's coordinate system.
				var top:=c.model.to_local(hand.to_global(Vector3(.023,.588,-.067)))
				var bottom:=c.model.to_local(hand.to_global(Vector3(.02,-.60,-.067)))
				min_prop_height=minf(min_prop_height,minf(top.y,bottom.y)-.07)
				arc_min_z=minf(arc_min_z,top.z)
				arc_max_z=maxf(arc_max_z,top.z)
				var basis_now:Basis=(c.model.global_basis.inverse()*hand.global_basis).orthonormalized()
				if i>0:
					max_frame_rotation=maxf(max_frame_rotation,last_hand_basis.get_rotation_quaternion().angle_to(basis_now.get_rotation_quaternion()))
					max_frame_tip_motion=maxf(max_frame_tip_motion,top.distance_to(last_tip))
				last_tip=top
				last_hand_basis=basis_now
				# Guard volumes for the head and chest. They include the principal
				# sculpted masses; this is not per-fibre cloth collision detection.
				for k in 33:
					var v:=c.model.to_global(bottom.lerp(top,float(k)/32.0))
					var q:=torso.to_local(v)
					min_chest_distance=minf(min_chest_distance,Vector3(q.x/.33,(q.y-.20)/.30,q.z/.24).length())
					var h:=head.to_local(v)
					min_head_distance=minf(min_head_distance,Vector3(h.x/.23,(h.y-.16)/.32,(h.z+.04)/.28).length())
				if t<.24 and torso.rotation.y<-.30: wind_yaw=true
				if t>.36 and t<.49 and torso.rotation.y>.35: finish_yaw=true
				if i==0 or i==samples-1:
					assert(hand.global_transform.origin.distance_to(idle_hand.origin)<.001,"Grip snaps out of idle")
					assert(hand.global_transform.basis.is_equal_approx(idle_hand.basis),"Grip orientation discontinuity")
				for f in c.flexible:
					assert((f.bend as Vector3).is_finite(),"Invalid wool physics")
	assert(max_contact_error<.003,"Boot loses contact")
	assert(max_target_error<.003,"Hand target unreachable")
	assert(min_prop_height>.20,"Staff hits floor")
	assert(min_chest_distance>1.16 and min_head_distance>1.30,"Staff crosses protective body volume")
	assert(arc_min_z<-.80 and arc_max_z>.40,"No readable staff arc")
	assert(wind_yaw and finish_yaw,"No full-body rotation")
	assert(max_frame_rotation<.18 and max_frame_tip_motion<.10,"Abrupt animation")
	print("ATTACK VERIFIED: contact %.6f; wrist error %.6f; prop height %.3f; chest %.3f; head %.3f; arc %.3f to %.3f; max frame rotation %.3f; max tip step %.3f" % [max_contact_error,max_target_error,min_prop_height,min_chest_distance,min_head_distance,arc_min_z,arc_max_z,max_frame_rotation,max_frame_tip_motion])
	quit()
