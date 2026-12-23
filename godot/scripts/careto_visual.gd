class_name CaretoVisual
extends Node3D
## Original Careto de Podence, based on the approved four-view concept.
## All movement is real articulated 3D. Neither the Galo nor its assets change.
const MODEL = preload("res://assets/careto/careto.gltf")
const FRINGE = preload("res://scripts/careto_fringe.gdshader")
const TEAM := [Color("#164dcf"),Color("#c62525")]
const TEAM_MASK := [Color("#1753bc"),Color("#b92b23")]
const WOOL := preload("res://assets/careto/wool-color.png")
const WOOL_NORMAL := preload("res://assets/careto/wool-normal.png")
const BAND := preload("res://assets/careto/band-color.png")
const BAND_NORMAL := preload("res://assets/careto/band-normal.png")
const TIN := preload("res://assets/careto/tin-color.png")
const TIN_NORMAL := preload("res://assets/careto/tin-normal.png")
const LEATHER := preload("res://assets/careto/leather-color.png")
const LEATHER_NORMAL := preload("res://assets/careto/leather-normal.png")
const WOOD := preload("res://assets/careto/wood-color.png")
const WOOD_NORMAL := preload("res://assets/careto/wood-normal.png")
const UNIT_HP := 255
const UNIT_DAMAGE := 80
const UNIT_INTERVAL := 1.0
const UNIT_SPEED := 2.3
const UNIT_REACH := 0.4
const CARD_COST := 3
const CARD_QUANTITY := 3
# One full left/right cycle. The stance speed matches UNIT_SPEED at scale 0.94.
const MODEL_SCALE := 0.94
const WALK_PERIOD := 0.50
const ATTACK_DURATION := 0.80
const ATTACK_CONTACT := 0.36
const STANCE_FRACTION := 0.60
const HALF_STEP := UNIT_SPEED * WALK_PERIOD * STANCE_FRACTION / (2.0 * MODEL_SCALE)
const FOOT_LIFT := 0.145
var foot_rest: Dictionary = {}
var sole_points: Dictionary = {}
var team := 0
var model: Node3D
var joints: Dictionary = {}
var rest: Dictionary = {}
var flexible: Array[Dictionary] = []
var pendulums: Array[Dictionary] = []
var mask_meshes: Array[MeshInstance3D] = []
var team_wool: Array[MeshInstance3D] = []
var team_bands: Array[MeshInstance3D] = []
var phase := 0.0
var idle_phase := 0.0
var clip := "idle"
var last_sample := 0.0

func _ready() -> void:
	model = MODEL.instantiate() as Node3D
	add_child(model)
	model.scale = Vector3.ONE*MODEL_SCALE
	var names := ["Rig","Pelvis","Torso","Head","RightShoulder","RightElbow","RightHand","LeftShoulder","LeftElbow","LeftHand","RightHip","RightKnee","RightFoot","LeftHip","LeftKnee","LeftFoot","HatTassel","BandTip0","BandTip1"]
	for i in 4:
		names.append("Bell%d"%i)
		names.append("Clapper%d"%i)
	for n in names:
		var j := model.find_child(n,true,false) as Node3D
		assert(j!=null,"Missing Careto joint: "+n)
		joints[n]=j
		rest[n]=j.transform
	# Save the real boot sole geometry in ankle coordinates. Contact is solved
	# against the lowest vertex even when the heel or toe is rolled.
	for side in ["Right","Left"]:
		var ankle := _joint(side+"Foot")
		foot_rest[side]=model.to_local(ankle.global_position)
		var sole := model.find_child("Mesh_"+side+"Foot_sole",true,false) as MeshInstance3D
		assert(sole!=null,"Missing boot sole")
		var points:=PackedVector3Array()
		var local:=ankle.global_transform.affine_inverse()*sole.global_transform
		for surface in sole.mesh.get_surface_count():
			for v in sole.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
				points.append(local*v)
		sole_points[side]=points
	for n in model.find_children("*","MeshInstance3D",true,false):
		var drawable := n as MeshInstance3D
		var m := drawable.mesh.surface_get_material(0) as StandardMaterial3D
		if m==null: continue
		var name := m.resource_name
		if drawable.name.begins_with("Fringe_") or drawable.name.begins_with("BandTip_"):
			var shader := ShaderMaterial.new()
			shader.shader=FRINGE
			var is_band := drawable.name.begins_with("BandTip_")
			shader.set_shader_parameter("tint",TEAM[team] if name=="CaretoTeamWool" or is_band else (Color("#dfa624") if name=="CaretoGoldenWool" else Color("#285e39")))
			shader.set_shader_parameter("fiber_color",BAND if is_band else WOOL)
			shader.set_shader_parameter("fiber_normal",BAND_NORMAL if is_band else WOOL_NORMAL)
			drawable.material_override=shader
			drawable.custom_aabb=drawable.mesh.get_aabb().grow(0.08)
			flexible.append({"mesh":drawable,"material":shader,"team":name=="CaretoTeamWool" or is_band,"prev":drawable.global_position,"velocity":Vector3.ZERO,"bend":Vector3.ZERO,"bend_velocity":Vector3.ZERO,"band":is_band})
		else:
			var material := m.duplicate() as StandardMaterial3D
			material.vertex_color_use_as_albedo=false
			material.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			material.texture_repeat=true
			match name:
				"CaretoTeamMask":
					_apply_maps(material,TIN,TIN_NORMAL,0.42,0.23)
					mask_meshes.append(drawable)
				"CaretoTeamWool","CaretoGoldenWool","CaretoGreenWool":
					_apply_maps(material,WOOL,WOOL_NORMAL,0.94)
					if name=="CaretoTeamWool": team_wool.append(drawable)
				"CaretoTeamBand","CaretoDarkCloth":
					_apply_maps(material,BAND,BAND_NORMAL,0.93)
					material.cull_mode=BaseMaterial3D.CULL_DISABLED
					if name=="CaretoTeamBand": team_bands.append(drawable)
				"CaretoLeather","CaretoDarkLeather","CaretoBootSole":
					_apply_maps(material,LEATHER,LEATHER_NORMAL,0.73)
				"CaretoBellBrass","CaretoBellInner":
					_apply_maps(material,TIN,TIN_NORMAL,0.43,0.68)
					material.cull_mode=BaseMaterial3D.CULL_DISABLED
				"CaretoWood","CaretoStaffRed","CaretoStaffYellow":
					_apply_maps(material,WOOD,WOOD_NORMAL,0.68)
			drawable.material_override=material
	for n in names:
		if n.begins_with("Bell") or n.begins_with("Clapper") or n=="HatTassel":
			var p := joints[n] as Node3D
			pendulums.append({"node":p,"prev":p.global_position,"velocity":Vector3.ZERO,"angle":Vector2.ZERO,"angular_velocity":Vector2.ZERO,"limit":0.42 if n.begins_with("Bell") else 0.32})
	set_team(team)
	pose("idle",0.0)
	reset_physics()

func _apply_maps(m: StandardMaterial3D,albedo:Texture2D,normal:Texture2D,rough:float,metal:float=0.0) -> void:
	m.albedo_texture=albedo
	m.normal_enabled=true
	m.normal_texture=normal
	m.normal_scale=0.62
	m.roughness=rough
	m.metallic=metal
	m.metallic_specular=0.28

func set_team(value:int) -> void:
	team=clampi(value,0,1)
	for mesh in mask_meshes:
		(mesh.material_override as StandardMaterial3D).albedo_color=TEAM_MASK[team]
	for mesh in team_wool+team_bands:
		(mesh.material_override as StandardMaterial3D).albedo_color=TEAM[team]
	for f in flexible:
		if f.team:
			f.material.set_shader_parameter("tint",TEAM[team])

func face_direction(v:Vector3,delta:float,snap:bool=false) -> void:
	if Vector2(v.x,v.z).length()<0.001: return
	var target:=atan2(-v.x,-v.z)
	rotation.y=target if snap else lerp_angle(rotation.y,target,minf(delta*15.0,1.0))

func animate(delta:float,moving:bool,attack_time:float=10.0,walk_speed:float=1.0) -> void:
	if moving: phase=fposmod(phase+delta*TAU/WALK_PERIOD*maxf(0.0,walk_speed),TAU)
	idle_phase=fposmod(idle_phase+delta*TAU/2.0,TAU)
	if attack_time<ATTACK_DURATION: pose("attack",attack_time)
	elif moving: pose("walk",phase)
	else: pose("idle",idle_phase)
	advance_physics(delta)

func _joint(n:String) -> Node3D:
	return joints[n] as Node3D

func pose(state:String,t:float) -> void:
	if joints.is_empty(): return
	clip=state
	if state=="attack":
		_attack_pose(t)
		return
	var walk:=state=="walk"
	var idle:=state=="idle"
	var w:=t if walk else 0.0
	var stride:=cos(w) if walk else 0.0
	# Lower the pelvis enough for both leg chains to reach their contacts;
	# rise over mid-stance, sink gently at each transfer of weight.
	var bounce:float=-0.142+0.032*pow(sin(w),2) if walk else -0.026+0.006*sin(t)*sin(t) if idle else -0.032
	var rig:=_joint("Rig")
	rig.rotation=Vector3.ZERO
	rig.position=(rest["Rig"] as Transform3D).origin+Vector3(0.024*sin(w) if walk else 0.0,bounce,0)
	_joint("Pelvis").rotation=Vector3(0,0.045*stride,0.025*stride)
	_joint("Torso").rotation=Vector3(0,0.10*stride,0.04*stride)
	_joint("Torso").scale=Vector3(1,1.0+0.009*sin(t*2.0) if idle else 1.0,1)
	_joint("Head").rotation=Vector3(0,0.12*sin(t*.5) if idle else -0.07*stride,-0.05*stride)
	for side in ["Right","Left"]:
		var leg_phase:=fposmod(w/TAU+(0.5 if side=="Left" else 0.0),1.0)
		var sample:=_walk_foot(leg_phase) if walk else Vector3.ZERO
		_solve_leg(side,sample.x,sample.y,sample.z)
	_joint("RightShoulder").rotation=Vector3(-0.20*stride,0,0)
	_joint("RightElbow").rotation=Vector3(0.10*stride,0,0.06*sin(w))
	_joint("RightHand").rotation=Vector3(0.06*stride,0,0)
	_joint("LeftShoulder").rotation=Vector3(0.43*stride,0,0.07*sin(w))
	_joint("LeftElbow").rotation=Vector3(-0.20*absf(stride),0,0)
	_joint("LeftHand").rotation=Vector3.ZERO
	if state=="defeat":
		rig.rotation=Vector3(0,0,minf(t*3.0,PI*0.5))
		rig.position.y=0.19
	else:
		rig.rotation=Vector3.ZERO

# Original hand-keyed cartoon attack, following full-body animation principles:
# readable anticipation, leading hips/chest, a continuous prop arc, follow-through
# and a relaxed reset. Values are rig coordinates, not combat instructions.
# Each row: time, pelvis offset, pelvis rotation, torso rotation, wrist target
# in chest space, staff up direction in model space, free arm rotation.
const ATTACK_KEYS := [
	[0.00, Vector3(0,-.026,0), Vector3.ZERO, Vector3.ZERO, Vector3(.47,.19,-.19), Vector3.UP, Vector3.ZERO],
	[0.10, Vector3(.033,-.048,.025), Vector3(-.025,-.13,-.02), Vector3(-.055,-.22,-.045), Vector3(.49,.29,-.06), Vector3(.10,.99,.08), Vector3(.15,0,-.10)],
	[0.22, Vector3(.060,-.064,.040), Vector3(-.035,-.23,-.04), Vector3(-.12,-.36,-.09), Vector3(.53,.43,.045), Vector3(.30,.79,.53), Vector3(.38,.09,-.18)],
	[0.29, Vector3(.012,-.048,-.018), Vector3(.02,-.04,.015), Vector3(-.02,-.15,-.02), Vector3(.51,.43,-.11), Vector3(.18,.93,-.33), Vector3(.20,.05,-.10)],
	[0.36, Vector3(-.045,-.065,-.075), Vector3(.045,.18,.045), Vector3(.12,.29,.07), Vector3(.48,.20,-.27), Vector3(-.34,.13,-.93), Vector3(-.34,-.14,.20)],
	[0.44, Vector3(-.060,-.091,-.077), Vector3(.055,.25,.04), Vector3(.17,.43,.08), Vector3(.48,.12,-.28), Vector3(-.46,-.50,-.73), Vector3(-.42,-.19,.25)],
	[0.54, Vector3(-.034,-.063,-.042), Vector3(.02,.13,.025), Vector3(.07,.23,.04), Vector3(.49,.13,-.25), Vector3(-.24,-.22,-.94), Vector3(-.22,-.07,.14)],
	[0.68, Vector3(-.010,-.043,-.01), Vector3(.01,.04,.01), Vector3(.025,.055,.01), Vector3(.49,.19,-.23), Vector3(.08,.81,-.58), Vector3(-.06,0,.05)],
	[ATTACK_DURATION, Vector3(0,-.026,0), Vector3.ZERO, Vector3.ZERO, Vector3(.47,.19,-.19), Vector3.UP, Vector3.ZERO],
]

# Time-aware cubic interpolation: the motion travels through the intermediate
# keys instead of braking to zero at each pose. Endpoint tangents are zero.
func _attack_channel(t:float,channel:int) -> Vector3:
	var x:=clampf(t,0.0,ATTACK_DURATION)
	var j:=0
	while j<ATTACK_KEYS.size()-2 and x>float(ATTACK_KEYS[j+1][0]):
		j+=1
	var a: Array=ATTACK_KEYS[j]
	var b: Array=ATTACK_KEYS[j+1]
	var span:float=float(b[0])-float(a[0])
	var q:float=(x-float(a[0]))/span
	var p0:Vector3=a[channel]
	var p1:Vector3=b[channel]
	var m0:=Vector3.ZERO
	var m1:=Vector3.ZERO
	if j>0:
		var prev:Array=ATTACK_KEYS[j-1]
		m0=(p1-(prev[channel] as Vector3))/(float(b[0])-float(prev[0]))*span
	if j+2<ATTACK_KEYS.size():
		var next:Array=ATTACK_KEYS[j+2]
		m1=((next[channel] as Vector3)-p0)/(float(next[0])-float(a[0]))*span
	return p0*(2*q*q*q-3*q*q+1)+m0*(q*q*q-2*q*q+q)+p1*(-2*q*q*q+3*q*q)+m1*(q*q*q-q*q)

func _attack_pose(t:float) -> void:
	var rig:=_joint("Rig")
	rig.rotation=Vector3.ZERO
	rig.position=(rest["Rig"] as Transform3D).origin+_attack_channel(t,1)
	var pelvis_rot:=_attack_channel(t,2)
	var chest_rot:=_attack_channel(t,3)
	_joint("Pelvis").rotation=pelvis_rot
	_joint("Torso").rotation=chest_rot
	_joint("Torso").scale=Vector3.ONE
	# Mask remains broadly facing the opponent while the shoulders turn.
	_joint("Head").rotation=Vector3(-chest_rot.x*.45,-(pelvis_rot.y+chest_rot.y)*.67,-chest_rot.z*.5)
	for side in ["Right","Left"]:
		_solve_leg(side,0,0,0)
	var free:=_attack_channel(t,6)
	_joint("LeftShoulder").rotation=free
	_joint("LeftElbow").rotation=Vector3(-absf(free.x)*.50,0,0)
	_joint("LeftHand").rotation=Vector3.ZERO
	# Preserve the exact idle grip at both ends of the clip.
	if t<=0.0 or t>=ATTACK_DURATION:
		for n in ["RightShoulder","RightElbow","RightHand"]:
			_joint(n).rotation=Vector3.ZERO
		return
	var torso:=_joint("Torso")
	var wrist:=model.to_local(torso.to_global(_attack_channel(t,4)))
	_solve_staff_arm(wrist,_attack_channel(t,5).normalized())

# Solve the actual arm lengths and independently orient the prop-bearing palm.
# The elbow follows an outward/downward pole; no joint translations or stretch.
func _solve_staff_arm(wrist:Vector3,staff_up:Vector3) -> void:
	var shoulder:=_joint("RightShoulder")
	var elbow:=_joint("RightElbow")
	var hand:=_joint("RightHand")
	var humerus:Vector3=(rest["RightElbow"] as Transform3D).origin
	var forearm:Vector3=(rest["RightHand"] as Transform3D).origin
	var root_point:=model.to_local(shoulder.global_position)
	var direction:Vector3=(wrist-root_point).normalized()
	var a:=humerus.length()
	var b:=forearm.length()
	var d:=clampf(wrist.distance_to(root_point),absf(a-b)+.0001,a+b-.0001)
	var along:float=(a*a+d*d-b*b)/(2*d)
	var height:=sqrt(maxf(0,a*a-along*along))
	var torso:=_joint("Torso")
	var torso_basis:Basis=(model.global_basis.inverse()*torso.global_basis).orthonormalized()
	# At idle the pole is taken from the imported rest elbow, then carried by the chest.
	var arm_axis:Vector3=(humerus+forearm).normalized()
	var local_pole:Vector3=(humerus-arm_axis*humerus.dot(arm_axis)).normalized()
	var pole:=torso_basis*local_pole
	pole=(pole-direction*pole.dot(direction)).normalized()
	var k:=root_point+direction*along+pole*height
	var target:=root_point+direction*d
	shoulder.quaternion=Quaternion(humerus.normalized(),(torso_basis.inverse()*(k-root_point)).normalized())
	var upper_basis:Basis=(model.global_basis.inverse()*shoulder.global_basis).orthonormalized()
	elbow.quaternion=Quaternion(forearm.normalized(),(upper_basis.inverse()*(target-k)).normalized())
	var elbow_basis:Basis=(model.global_basis.inverse()*elbow.global_basis).orthonormalized()
	var palm_x:Vector3=(Vector3.RIGHT-staff_up*staff_up.dot(Vector3.RIGHT)).normalized()
	var palm:=Basis(palm_x,staff_up,palm_x.cross(staff_up)).orthonormalized()
	hand.basis=elbow_basis.inverse()*palm

# Returns ankle displacement (forward/back), ground clearance and X roll.
# A 60% stance with opposite phases has two brief double-support intervals;
# there is never a frame with both feet airborne.
func _walk_foot(p:float) -> Vector3:
	if p<STANCE_FRACTION:
		var u:=p/STANCE_FRACTION
		var heel:=0.15*(1.0-smoothstep(0.0,0.16,u))
		var toe:=-0.23*smoothstep(0.78,1.0,u)
		return Vector3(lerpf(-HALF_STEP,HALF_STEP,u),0.0,heel+toe)
	var u:=(p-STANCE_FRACTION)/(1.0-STANCE_FRACTION)
	var lift:=FOOT_LIFT*pow(sin(PI*u),2)
	var roll:=lerpf(-0.23,0.15,smoothstep(0.0,1.0,u))
	return Vector3(lerpf(HALF_STEP,-HALF_STEP,smoothstep(0.0,1.0,u)),lift,roll)

func _sole_clearance(side:String,roll:Basis) -> float:
	var lowest:=INF
	for v in sole_points[side]:
		lowest=minf(lowest,(roll*v).y)
	return -lowest

# Analytic two-link IK. Segment lengths and sole contact heights are obtained
# from the imported model, not approximated by a fixed leg swing angle.
# All targets use model coordinates; turning the character preserves the pose.
func _solve_leg(side:String,step_z:float,lift:float,tilt:float) -> void:
	var hip:=_joint(side+"Hip")
	var knee:=_joint(side+"Knee")
	var foot:=_joint(side+"Foot")
	var thigh:Vector3=(rest[side+"Knee"] as Transform3D).origin
	var shin:Vector3=(rest[side+"Foot"] as Transform3D).origin
	var ankle:Vector3=foot_rest[side]
	var roll:=Basis(Vector3.RIGHT,tilt)
	ankle.z+=step_z
	ankle.y=_sole_clearance(side,roll)+lift
	var h:=model.to_local(hip.global_position)
	var direction:Vector3=ankle-h
	var a:=thigh.length()
	var b:=shin.length()
	var distance:=clampf(direction.length(),absf(a-b)+0.0001,a+b-0.0001)
	direction=direction.normalized()
	var along:float=(a*a+distance*distance-b*b)/(2.0*distance)
	var height:=sqrt(maxf(0.0,a*a-along*along))
	# Project the forward knee pole onto the plane perpendicular to the leg.
	var pole:=Vector3.FORWARD-direction*Vector3.FORWARD.dot(direction)
	pole=pole.normalized()
	var k:=h+direction*along+pole*height
	var target:=h+direction*distance
	var parent:=hip.get_parent() as Node3D
	var parent_basis:Basis=(model.global_basis.inverse()*parent.global_basis).orthonormalized()
	# Determine each joint's local rotation from its actual rest child axis.
	hip.quaternion=Quaternion(thigh.normalized(),(parent_basis.inverse()*(k-h)).normalized())
	var hip_basis:Basis=(model.global_basis.inverse()*hip.global_basis).orthonormalized()
	knee.quaternion=Quaternion(shin.normalized(),(hip_basis.inverse()*(target-k)).normalized())
	var knee_basis:Basis=(model.global_basis.inverse()*knee.global_basis).orthonormalized()
	foot.basis=knee_basis.inverse()*roll

func reset_physics() -> void:
	for f in flexible:
		f.prev=f.mesh.global_position
		f.velocity=Vector3.ZERO
		f.bend=Vector3.ZERO
		f.bend_velocity=Vector3.ZERO
		f.material.set_shader_parameter("bend",Vector3.ZERO)
	for p in pendulums:
		p.prev=p.node.global_position
		p.velocity=Vector3.ZERO
		p.angle=Vector2.ZERO
		p.angular_velocity=Vector2.ZERO
		p.node.rotation=Vector3.ZERO

func advance_physics(delta:float) -> void:
	# Dynamic response to actual movement, including translation and rotation.
	# Yarn is grouped by anatomical section. Fixed roots, spring-damped free
	# ends; pendulums are independent of the character's authored animations.
	if delta<=0.0:return
	var dt:=minf(delta,0.035)
	for f in flexible:
		var node:=f.mesh as MeshInstance3D
		var current:=node.global_transform*Vector3(0,-0.09,0.04)
		var prev:Vector3=f.prev
		if current.distance_to(prev)>0.5:
			f.prev=current;f.velocity=Vector3.ZERO;f.bend=Vector3.ZERO;f.bend_velocity=Vector3.ZERO
			continue
		var vel:Vector3=(current-prev)/dt
		var old:Vector3=f.velocity
		var acc:Vector3=((vel-old)/dt).limit_length(30.0)
		var local:=node.global_basis.inverse()*(-acc*0.0009+Vector3(0,-0.0045,0))
		var goal:=local.limit_length(0.034 if f.band else 0.021)
		var bend:Vector3=f.bend
		var speed:Vector3=f.bend_velocity
		speed+=(goal-bend)*135.0*dt
		speed*=exp(-11.0*dt)
		bend=(bend+speed*dt).limit_length(0.037 if f.band else 0.025)
		f.prev=current;f.velocity=vel;f.bend=bend;f.bend_velocity=speed
		f.material.set_shader_parameter("bend",bend)
	for p in pendulums:
		var node:=p.node as Node3D
		var current:=node.global_position
		var prev:Vector3=p.prev
		if current.distance_to(prev)>0.5:
			p.prev=current;p.velocity=Vector3.ZERO;p.angle=Vector2.ZERO;p.angular_velocity=Vector2.ZERO
			node.rotation=Vector3.ZERO
			continue
		var vel:Vector3=(current-prev)/dt
		var old:Vector3=p.velocity
		var acc:Vector3=((vel-old)/dt).limit_length(24.0)
		var parent:=node.get_parent() as Node3D
		var local:=parent.global_basis.inverse()*(Vector3(0,-9.8,0)-acc)
		var goal:=Vector2(atan2(-local.z,maxf(1.0,-local.y)),atan2(local.x,maxf(1.0,-local.y))).limit_length(p.limit)
		var angle:Vector2=p.angle
		var angular_velocity:Vector2=p.angular_velocity
		angular_velocity+=(goal-angle)*82.0*dt
		angular_velocity*=exp(-6.8*dt)
		angle=(angle+angular_velocity*dt).limit_length(p.limit)
		node.rotation=Vector3(angle.x,0,angle.y)
		p.prev=current;p.velocity=vel;p.angle=angle;p.angular_velocity=angular_velocity
