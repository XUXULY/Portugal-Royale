class_name GaloVisual
extends Node3D
## Runtime rig: every pose is evaluated continuously, no sprites or angular steps.
const MODEL = preload("res://assets/galo.glb")
const BLUE = Color("#2789f4")
const RED = Color("#ef3648")
var team: int = 0
var model: Node3D
var rig: Node3D
var body: Node3D
var head: Node3D
var tail: Node3D
var left_leg: Node3D
var right_leg: Node3D
var ribbon: MeshInstance3D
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
	assert(rig and body and head and tail and left_leg and right_leg and ribbon, "Galo: missing rig joint")
	set_team(team)
	pose("idle", 0.0)

func set_team(value: int) -> void:
	team = clampi(value, 0, 1)
	if not is_instance_valid(ribbon):
		return
	var m := StandardMaterial3D.new()
	m.albedo_color = BLUE if team == 0 else RED
	m.roughness = 0.50
	m.metallic = 0.0
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	ribbon.material_override = m

func face_direction(v: Vector3, delta: float, snap: bool = false) -> void:
	if Vector2(v.x, v.z).length() < 0.001:
		return
	var yaw := atan2(-v.x, -v.z)
	rotation.y = yaw if snap else lerp_angle(rotation.y, yaw, minf(delta * 14.0, 1.0))

func animate(delta: float, moving: bool, attack_time: float = 10.0, walk_speed: float = 1.0) -> void:
	phase = fposmod(phase + delta * TAU / 0.57 * walk_speed, TAU)
	idle_phase = fposmod(idle_phase + delta * TAU / 2.4, TAU)
	if attack_time < 0.36:
		pose("attack", attack_time)
	elif moving:
		pose("walk", phase)
	else:
		pose("idle", idle_phase)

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
	body.rotation = Vector3(0.3 * b - 0.55 * f, 0, stride * 0.045)
	head.position = Vector3(0, 0.20, -0.13 - (sin(w * 2.0) * 0.025 if walk else 0.0))
	head.rotation = Vector3(0.3 * b - 0.75 * f, -sin(w) * 0.22 if idle else 0.0, 0)
	tail.rotation = Vector3(0, 0, sin(w) * 0.075)
	for i in range(2):
		var leg: Node3D = left_leg if i == 0 else right_leg
		var signum := 1.0 if i == 0 else -1.0
		var a := stride * signum * 0.64
		var y := 0.30
		if walk:
			var sole := -0.30 * cos(a) - 0.068 * sin(a)
			y = -sole - bounce / 1.62 + 0.092 * maxf(0.0, -cos(w) * signum)
		leg.position = Vector3(-0.095 if i == 0 else 0.095, y, -0.02)
		leg.rotation = Vector3(-a, 0, 0)
