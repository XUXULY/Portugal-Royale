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
	model.scale = Vector3.ONE*0.94
	var names := ["Rig","Pelvis","Torso","Head","RightShoulder","RightElbow","RightHand","LeftShoulder","LeftElbow","LeftHand","RightHip","RightKnee","RightFoot","LeftHip","LeftKnee","LeftFoot","HatTassel","BandTip0","BandTip1"]
	for i in 4:
		names.append("Bell%d"%i)
		names.append("Clapper%d"%i)
	for n in names:
		var j := model.find_child(n,true,false) as Node3D
		assert(j!=null,"Missing Careto joint: "+n)
		joints[n]=j
		rest[n]=j.transform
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
	phase=fposmod(phase+delta*TAU/0.53*walk_speed,TAU)
	idle_phase=fposmod(idle_phase+delta*TAU/2.0,TAU)
	if attack_time<0.52: pose("attack",attack_time)
	elif moving: pose("walk",phase)
	else: pose("idle",idle_phase)
	advance_physics(delta)

func _joint(n:String) -> Node3D:
	return joints[n] as Node3D

func pose(state:String,t:float) -> void:
	if joints.is_empty(): return
	clip=state
	var walk:=state=="walk"
	var idle:=state=="idle"
	var w:=t if walk else 0.0
	var b:=0.0
	var strike:=0.0
	if state=="attack":
		if t<0.13: b=smoothstep(0.0,0.13,t)
		elif t<0.25:
			var p:=smoothstep(0.13,0.25,t)
			b=1.0-p
			strike=p
		else: strike=1.0-smoothstep(0.30,0.52,t)
	var stride:=sin(w) if walk else 0.0
	var bounce:=0.035*absf(sin(w)) if walk else 0.009*sin(t)*sin(t) if idle else 0.035*strike
	var rig:=_joint("Rig")
	rig.position=(rest["Rig"] as Transform3D).origin+Vector3(0,bounce,0)
	_joint("Pelvis").rotation=Vector3(-0.035*strike,0.045*stride,0.025*stride)
	_joint("Torso").rotation=Vector3(0.12*b-0.18*strike,0.10*stride-0.20*strike,0.04*stride)
	_joint("Torso").scale=Vector3(1,1.0+0.009*sin(t*2.0) if idle else 1.0,1)
	_joint("Head").rotation=Vector3(-0.08*b+0.10*strike,0.12*sin(t*.5) if idle else -0.07*stride,-0.05*stride)
	for side in ["Right","Left"]:
		var signum:float=1.0 if side=="Right" else -1.0
		var swing:=stride*signum
		_joint(side+"Hip").rotation=Vector3(swing*0.55-0.10*strike,0,signum*0.035*absf(stride))
		_joint(side+"Knee").rotation=Vector3(-maxf(0.0,swing)*0.45-0.12*strike,0,0)
		_joint(side+"Foot").rotation=Vector3(-swing*0.37+maxf(0.0,swing)*0.32,0,0)
	_joint("RightShoulder").rotation=Vector3(-0.20*stride+0.83*b-1.10*strike,0.13*b-0.35*strike,-0.20*b+0.27*strike)
	_joint("RightElbow").rotation=Vector3(0.10*stride+0.50*b-0.50*strike,0,0.06*sin(w))
	_joint("RightHand").rotation=Vector3(0.06*stride-0.23*strike,0,0)
	_joint("LeftShoulder").rotation=Vector3(0.43*stride-0.21*b+0.10*strike,0,0.07*sin(w))
	_joint("LeftElbow").rotation=Vector3(-0.20*absf(stride)-0.25*strike,0,0)
	_joint("LeftHand").rotation=Vector3.ZERO
	if state=="defeat":
		rig.rotation=Vector3(0,0,minf(t*3.0,PI*0.5))
		rig.position.y=0.19
	else:
		rig.rotation=Vector3.ZERO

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
