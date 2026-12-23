extends RefCounted
## XPBD real-time textile: fixed tied band/knot; free ends are simulated.
## The two layers of the approved render mesh share one physical midsurface.
const Flap = preload("res://scripts/galo_cloth_flap.gd")
const Field = preload("res://scripts/galo_cloth_field.gd")
const FIELDS = preload("res://assets/galo-cloth-fields.res")
const DT := 1.0/60.0
const ITERATIONS := 8
const GRAVITY := Vector3(0,-9.8,0)
const CONTACT := 0.013 # world units at normal rooster scale
const SELF_DISTANCE := 0.0038
var flaps: Array[Flap] = []
var fields: Array[Field] = []
var accumulator := 0.0
var steps := 0

func _init(model: Node3D, meshes: Array[MeshInstance3D]) -> void:
	for field in FIELDS.get_meta("fields"):
		fields.append(Field.new(model.find_child(field.name,true,false) as Node3D,field))
		fields.back().reset_transform()
	for i in 2:
		flaps.append(Flap.new(meshes[i]))

func reset() -> void:
	accumulator=0.0
	for field in fields:
		field.reset_transform()
	for flap in flaps:
		flap.reset()

func advance(delta: float) -> void:
	if delta<=0.0: return
	# A teleport/spawn is not a gust of wind: start clean at the new location.
	for flap in flaps:
		var pin := flap.drawable.global_transform*flap.rest[0]
		if pin.distance_to(flap.pin_previous[0])>0.42*flap.rest_scale:
			reset()
			break
	accumulator=minf(accumulator+delta,DT*6.0)
	var count := mini(floori((accumulator+0.0000001)/DT),6)
	if count==0: return
	# Adaptive substeps during a fast head arc; move collision surfaces
	# through the same intermediate transforms as the attached cloth roots.
	var travel := 0.0
	for flap in flaps:
		travel=maxf(travel,(flap.drawable.global_transform*flap.rest[0]).distance_to(flap.pin_previous[0]))
	var adaptive := clampi(ceili(travel/0.022),count,14)
	var step_dt := DT*count/adaptive
	var iterations := ITERATIONS+4 if adaptive>count else ITERATIONS
	for field in fields:
		field.begin_frame()
	for substep in adaptive:
		var fraction := float(substep+1)/adaptive
		for field in fields:
			field.update_transform(fraction)
		for flap in flaps:
			flap.begin_step(step_dt,GRAVITY,fraction)
		for iteration in iterations:
			for flap in flaps:
				flap.solve(step_dt)
				flap.solve_tethers()
				if iteration%3==2 or iteration==iterations-1:
					flap.collide(fields,CONTACT)
			if iteration==iterations-2:
				_self_contact()
		for flap in flaps:
			flap.collide(fields,CONTACT)
	steps+=count
	accumulator-=DT*count
	for field in fields:
		field.finish_frame()
	for flap in flaps:
		flap.finish_step()
		flap.update_skin()

func _self_contact() -> void:
	# Spatial hash of both cloth midsurfaces. Skip nearby vertices on the
	# same piece (they are already joined by constraints) and tied roots.
	var buckets: Dictionary = {}
	var cell := SELF_DISTANCE
	for side in flaps.size():
		var flap := flaps[side]
		for i in range(Flap.ROOT_ROW,Flap.COUNT):
			var p := flap.positions[i]
			var key := Vector3i(floori(p.x/cell),floori(p.y/cell),floori(p.z/cell))
			# Thin cloth separation uses a particle contact approximation.
			for x in range(-1,2):
				for y in range(-1,2):
					for z in range(-1,2):
						var neighbor := key+Vector3i(x,y,z)
						if not buckets.has(neighbor): continue
						for packed in buckets[neighbor]:
							var other_side: int = packed/Flap.COUNT
							var j: int = packed%Flap.COUNT
							var other := flaps[other_side]
							if other_side==side:
								if flap.rest[i].distance_to(flap.rest[j])*flap.rest_scale<cell*1.6:
									continue
							var d := flap.positions[i]-other.positions[j]
							var length := d.length()
							if length>0.000001 and length<cell:
								var correction := d*((cell-length)*0.5/length)
								flap.positions[i]+=correction
								other.positions[j]-=correction
			if not buckets.has(key): buckets[key]=[]
			buckets[key].append(side*Flap.COUNT+i)
