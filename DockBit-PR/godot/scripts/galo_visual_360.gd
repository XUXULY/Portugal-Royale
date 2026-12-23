class_name GaloVisual360
extends Node3D
## Runtime rig: every pose is evaluated continuously, no sprites or angular steps.
const ClothPhysics = preload("res://scripts/galo_cloth_physics.gd")
const MODEL = preload("res://assets/galo-360/galo-360.gltf")
const BLUE = Color("#155bbc")
const RED = Color("#bb1934")
# Shared PBR surface resources; no team colour is applied to porcelain.
static var _porcelain_cache: Dictionary = {}
var porcelain_surfaces := 0
var team: int = 0
var model: Node3D
var rig: Node3D
var body: Node3D
var head: Node3D
var tail: Node3D
var left_leg: Node3D
var right_leg: Node3D
var ribbon: MeshInstance3D
var ribbon_ends: Array[Node3D] = []
var ribbon_meshes: Array[MeshInstance3D] = []
var cloth_physics: ClothPhysics
var wings: Array[Node3D] = []
var feet: Array[Node3D] = []
var toes: Array[Node3D] = []
var leg_sculpts: Array[MeshInstance3D] = []
var eyes: Array[Node3D] = []
var lids: Array[Node3D] = []
var lid_meshes: Array[MeshInstance3D] = []
var eye_materials: Array[StandardMaterial3D] = []
var jaw: Node3D
var wattles: Node3D
var comb: Node3D
var expression_clock := 0.0
var phase: float = 0.0
var idle_phase: float = 0.0
var clip: String = "idle"

func _ready() -> void:
	model = MODEL.instantiate() as Node3D
	add_child(model)
	model.scale = Vector3.ONE * 1.62
	rig = model.find_child("Rig", true, false) as Node3D
	body = model.find_child("Body", true, false) as Node3D
	head = model.find_child("Head", true, false) as Node3D
	tail = model.find_child("Tail", true, false) as Node3D
	left_leg = model.find_child("LeftLeg", true, false) as Node3D
	right_leg = model.find_child("RightLeg", true, false) as Node3D
	ribbon = model.find_child("TeamRibbon", true, false) as MeshInstance3D
	jaw = model.find_child("Jaw", true, false) as Node3D
	wattles = model.find_child("Wattles", true, false) as Node3D
	comb = model.find_child("Comb", true, false) as Node3D
	for side in ["Left", "Right"]:
		wings.append(model.find_child(side+"Wing", true, false) as Node3D)
		feet.append(model.find_child(side+"Foot", true, false) as Node3D)
		leg_sculpts.append(model.find_child(side+"SeamlessLeg", true, false) as MeshInstance3D)
		for k in range(3):
			toes.append(model.find_child(side+"Toe"+str(k), true, false) as Node3D)
		eyes.append(model.find_child(side+"Eye", true, false) as Node3D)
		lids.append(model.find_child(side+"Lid", true, false) as Node3D)
		var optical := eyes.back().find_child(side+"EyeMesh", true, false) as MeshInstance3D
		assert(optical != null, "Missing optical aperture")
		var optical_material := optical.mesh.surface_get_material(0).duplicate() as StandardMaterial3D
		optical_material.texture_repeat = false
		optical.set_surface_override_material(0,optical_material)
		eye_materials.append(optical_material)
		lid_meshes.append(lids.back().find_child(side+"LidMesh", true, false) as MeshInstance3D)
		var ribbon_end := model.find_child("Ribbon"+side, true, false) as Node3D
		ribbon_ends.append(ribbon_end)
		ribbon_meshes.append(ribbon_end.find_child("Ribbon"+side+"Cloth", true, false) as MeshInstance3D)
	ribbon_meshes.append(ribbon)
	assert(rig and body and head and tail and left_leg and right_leg and ribbon and jaw and wattles and comb, "Galo: missing rig joint")
	for joint in wings+feet+toes+eyes+lids+lid_meshes+ribbon_ends+leg_sculpts:
		assert(joint != null, "Galo: missing facial/body articulation")
	_apply_porcelain()
	set_team(team)
	pose("idle", 0.0)
	cloth_physics = ClothPhysics.new(model,ribbon_meshes)

func _physics_process(delta: float) -> void:
	if cloth_physics != null:
		cloth_physics.advance(delta)

# Fine, repeatable ceramic crazing is actual texture detail on the 3D surfaces.
# Object-space triplanar projection retains it through animation and avoids
# UV seams across the complex sculpt. The silk/cotton textile uses real UVs.
func _apply_porcelain() -> void:
	# The sculpt has its own UV-mapped 4K enamel and physical microtextures.
	# Retain the imported materials instead of overriding with the old wing art.
	for node in model.find_children("*","MeshInstance3D",true,false):
		var drawable := node as MeshInstance3D
		for surface in drawable.mesh.get_surface_count():
			var original := drawable.mesh.surface_get_material(surface) as StandardMaterial3D
			if original == null or not original.resource_name.begins_with("Porcelain"):
				continue
			var m := original.duplicate() as StandardMaterial3D
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			m.metallic = 0.0
			m.metallic_specular = 0.48
			m.clearcoat_enabled = true
			m.clearcoat = 0.45
			m.clearcoat_roughness = 0.17
			drawable.set_surface_override_material(surface,m)
			porcelain_surfaces+=1

func set_team(value: int) -> void:
	team = clampi(value, 0, 1)
	if not is_instance_valid(ribbon):
		return
	var m := StandardMaterial3D.new()
	m.albedo_color = BLUE if team == 0 else RED
	m.roughness = 0.97
	m.albedo_texture = preload("res://assets/fabric-360-v3-weave.png")
	m.normal_enabled = true
	m.normal_texture = preload("res://assets/fabric-360-v3-normal.png")
	m.normal_scale = 0.60
	m.metallic_specular = 0.08
	m.rim_enabled = true
	m.rim = 0.22
	m.rim_tint = 0.65
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	m.texture_repeat = true
	m.metallic = 0.0
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	for cloth_mesh in ribbon_meshes:
		cloth_mesh.material_override = m

func face_direction(v: Vector3, delta: float, snap: bool = false) -> void:
	if Vector2(v.x, v.z).length() < 0.001:
		return
	var yaw := atan2(-v.x, -v.z)
	rotation.y = yaw if snap else lerp_angle(rotation.y, yaw, minf(delta * 14.0, 1.0))

func animate(delta: float, moving: bool, attack_time: float = 10.0, walk_speed: float = 1.0) -> void:
	advance_expression(delta)
	phase = fposmod(phase + delta * TAU / 0.57 * walk_speed, TAU)
	idle_phase = fposmod(idle_phase + delta * TAU / 2.4, TAU)
	if attack_time < 0.36:
		pose("attack", attack_time)
	elif moving:
		pose("walk", phase)
	else:
		pose("idle", idle_phase)

func advance_expression(delta: float) -> void:
	expression_clock += delta

func pose(state: String, t: float) -> void:
	if not is_instance_valid(rig):
		return
	clip = state
	var walk := state == "walk"
	var idle := state == "idle"
	var w := t if walk or idle else 0.0
	var b := 0.0
	var f := 0.0
	if state == "attack":
		if t < 0.13:
			b = 1.0 - pow(1.0 - t / 0.13, 2.0)
		elif t < 0.19:
			b = 1.0 - (t - 0.13) / 0.06
			f = (t - 0.13) / 0.06
		elif t < 0.25:
			f = 1.0
		elif t < 0.36:
			var q := (t - 0.25) / 0.11
			f = 1.0 - q * q * (3.0 - 2.0 * q)
	var stride := sin(w) if walk else 0.0
	var bounce := 0.018 + 0.024 * absf(stride) if walk else 0.0
	rig.position.y = bounce / 1.62
	var breath := sin(expression_clock*2.7)
	body.rotation = Vector3(0.3 * b - 0.55 * f, 0, stride * 0.045)
	body.scale = Vector3(1.0+0.009*breath,1.0+0.014*breath,1.0+0.008*breath)
	head.scale = Vector3.ONE
	# Small head arc correction to keep the anchored textile off the chest
	# through the peck. The comb and neck stay attached to the head.
	head.position = Vector3(0, 0.185+0.006*breath+0.080*f+0.044*b, -0.19 - (sin(w * 2.0) * 0.025 if walk else 0.0)-0.100*f-0.022*b)
	head.rotation = Vector3(0.3 * b - 0.75 * f + (0.035*sin(w*2.0) if walk else 0.025*breath), -sin(w) * 0.22 if idle else 0.0, -0.026*sin(w))
	tail.rotation = Vector3(-0.09*b+0.16*f+0.025*sin(w*2.0+0.4), 0.04*sin(w), sin(w) * 0.09)
	# Live facial animation, breathing and secondary motion. Eye rotation is
	# independent of the skull and of the separately modelled eyelids.
	var blink_t := fposmod(expression_clock, 3.65)
	var blink := 0.0
	if blink_t > 3.38:
		blink=sin(clampf((blink_t-3.38)/0.24,0.0,1.0)*PI)
	var gaze := sin(expression_clock*1.35)*0.10
	jaw.rotation.x = -0.42*f - 0.10*b
	wattles.rotation = Vector3(0.11*sin(w*2.0-0.7)+0.30*f-0.12*b, 0, 0.04*sin(w))
	# Comb root is fixed to the scalp; it follows the head, not an independent hinge.
	comb.rotation = Vector3.ZERO
	for i in range(2):
		var direction := -1.0 if i==0 else 1.0
		# The aperture stays fixed to the skull; only the iris moves within it.
		eyes[i].rotation = Vector3.ZERO
		eye_materials[i].uv1_offset = Vector3(direction * gaze * 0.28 + f * 0.018, 0.012 * breath - f * 0.012, 0.0)
		lids[i].rotation = Vector3.ZERO
		var closure := clampf(blink + 0.08*f,0.0,1.0)
		_set_morph(lid_meshes[i],"HalfBlink",1.0-absf(closure*2.0-1.0))
		_set_morph(lid_meshes[i],"Blink",maxf(0.0,closure*2.0-1.0))
		wings[i].rotation = Vector3(0.03*sin(w+direction*0.5), 0.02*stride*direction, direction*(0.017*breath+0.055*absf(stride)+0.12*f))
		# The cloth ends are now constrained to the knot by the physics solver.
		ribbon_ends[i].rotation = Vector3.ZERO
	for i in range(2):
		var leg: Node3D = left_leg if i == 0 else right_leg
		var signum := 1.0 if i == 0 else -1.0
		var a := stride * signum * 0.64 if walk else -signum * 0.32
		var y := 0.384 + 0.339 * (cos(a) - 1.0) - 0.008 * sin(a)
		if walk:
			var sole := -0.384 * cos(a) - 0.072 * sin(a)
			y = -sole - bounce / 1.62 + 0.092 * maxf(0.0, -cos(w) * signum)
		leg.position = Vector3(-0.202 if i == 0 else 0.202, y, -0.006)
		leg.rotation = Vector3(-a, 0, 0)
		# Ankle counter-rotation keeps the planted sole near the ground.
		feet[i].rotation.x = a*0.78 if walk else a
		# Toes flex during the swing and straighten when the foot contacts ground.
		var curl := 0.30 * maxf(0.0,-cos(w)*signum) if walk else 0.0
		for k in range(3):
			toes[i*3+k].rotation.x = -curl*(1.0-0.09*abs(k-1))
		_deform_leg(i, feet[i].rotation.x, curl)

# Interpolate a grid of ankle/curl morphs on the continuous leg surface.
# Each pose includes the ankle and toe interactions; no disconnected toes.
func _deform_leg(index: int, ankle: float, curl: float) -> void:
	var mesh := leg_sculpts[index]
	var a := clampf(absf(ankle)/0.65,0.0,1.0)
	var c := clampf(curl/0.30,0.0,1.0)
	var forward := ankle >= 0.0
	for k in range(mesh.get_blend_shape_count()):
		var weight := 0.0
		match str((mesh.mesh as ArrayMesh).get_blend_shape_name(k)):
			"AnkleBack": weight = a*(1.0-c) if not forward else 0.0
			"AnkleForward": weight = a*(1.0-c) if forward else 0.0
			"Curl": weight = (1.0-a)*c
			"BackCurl": weight = a*c if not forward else 0.0
			"ForwardCurl": weight = a*c if forward else 0.0
		mesh.set_blend_shape_value(k,weight)

func _set_morph(mesh: MeshInstance3D, morph: String, weight: float) -> void:
	for k in range(mesh.get_blend_shape_count()):
		if str((mesh.mesh as ArrayMesh).get_blend_shape_name(k)) == morph:
			mesh.set_blend_shape_value(k,weight)
			return
