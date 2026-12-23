extends RefCounted
## Local signed distances baked from the actual V3 ceramic meshes.
var target: Node3D
var origin: Vector3
var dims: Vector3i
var step: float
var quant: float
var data: PackedByteArray
var inverse: Transform3D
var forward: Transform3D
var scale_factor: float
var prior: Transform3D
var current: Transform3D

func _init(node: Node3D, field: Dictionary) -> void:
	target = node
	origin = field.origin
	dims = field.dims
	step = field.step
	quant = field.quant
	data = field.data

func reset_transform() -> void:
	prior=target.global_transform
	current=prior
	update_transform(1.0)

func begin_frame() -> void:
	current=target.global_transform

func finish_frame() -> void:
	prior=current

func update_transform(fraction: float) -> void:
	forward = prior.interpolate_with(current,fraction)
	inverse = forward.affine_inverse()
	scale_factor = forward.basis.x.length()

func _value(index: int) -> float:
	return float(data.decode_s16(index*2))*quant

func distance(p: Vector3) -> float:
	var v := (p-origin)/step
	if v.x < 0.0 or v.y < 0.0 or v.z < 0.0 or v.x >= dims.x-1 or v.y >= dims.y-1 or v.z >= dims.z-1:
		return 1.0
	var x := floori(v.x)
	var y := floori(v.y)
	var z := floori(v.z)
	var f := v-Vector3(x,y,z)
	var n := x+dims.x*(y+dims.y*z)
	var stride := dims.x*dims.y
	var a := lerpf(_value(n),_value(n+1),f.x)
	var b := lerpf(_value(n+dims.x),_value(n+dims.x+1),f.x)
	var c := lerpf(_value(n+stride),_value(n+stride+1),f.x)
	var d := lerpf(_value(n+stride+dims.x),_value(n+stride+dims.x+1),f.x)
	return lerpf(lerpf(a,b,f.y),lerpf(c,d,f.y),f.z)

func project(world: Vector3, margin: float) -> Vector3:
	var p := inverse*world
	var local_margin := margin/scale_factor
	var d := distance(p)
	if d >= local_margin:
		return world
	var e := step*0.55
	var n := Vector3(
		distance(p+Vector3(e,0,0))-distance(p-Vector3(e,0,0)),
		distance(p+Vector3(0,e,0))-distance(p-Vector3(0,e,0)),
		distance(p+Vector3(0,0,e))-distance(p-Vector3(0,0,e))
	).normalized()
	if n.length_squared() < 0.5:
		return world
	return forward*(p+n*(local_margin-d))
