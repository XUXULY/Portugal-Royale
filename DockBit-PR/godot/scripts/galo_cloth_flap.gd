extends RefCounted
## World-space XPBD cloth proxy, driving the ORIGINAL textile mesh via skinning.
## No morph targets or prescribed flutter. Fine folds/UVs/thickness stay intact.
const NX := 5
const NY := 9
const COUNT := NX*NY
const ROOT_ROW := NX
var drawable: MeshInstance3D
var skeleton: Skeleton3D
var rest := PackedVector3Array()
var positions := PackedVector3Array()
var previous := PackedVector3Array()
var rest_frames: Array[Basis] = []
var pin_previous := PackedVector3Array()
var tether := PackedFloat32Array()
var edges_a := PackedInt32Array()
var edges_b := PackedInt32Array()
var edge_length := PackedFloat32Array()
var compliance := PackedFloat32Array()
var lambdas := PackedFloat32Array()
var rest_scale := 1.0
var last_dt := 1.0/60.0
var frame_from_mesh: Transform3D
var mesh_from_frame: Transform3D

func _init(mesh_node: MeshInstance3D) -> void:
	drawable = mesh_node
	var source := drawable.mesh as ArrayMesh
	var arrays := source.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	# V3 has a 25 x 39 UV grid, front and back faces. Average both faces to
	# obtain the cloth midsurface; preserve *every* original render vertex.
	var grid := PackedVector3Array()
	var counts := PackedInt32Array()
	grid.resize(25*39)
	counts.resize(25*39)
	for i in vertices.size():
		var ij := clampi(roundi(uv[i].x/1.32*24.0),0,24)+25*clampi(roundi((1.0-uv[i].y)*38.0),0,38)
		grid[ij] += vertices[i]
		counts[ij] += 1
	for i in grid.size():
		assert(counts[i]>0,"Approved cloth UV grid changed")
		grid[i] /= float(counts[i])
	for y in NY:
		var gy := float(y)*38.0/(NY-1)
		var iy := mini(floori(gy),37)
		for x in NX:
			var ix := x*6
			rest.append(grid[iy*25+ix].lerp(grid[(iy+1)*25+ix],gy-iy))
	positions.resize(COUNT)
	previous.resize(COUNT)
	pin_previous.resize(ROOT_ROW)
	tether.resize(COUNT)
	for i in range(ROOT_ROW,COUNT):
		tether[i]=tether[i-NX]+rest[i].distance_to(rest[i-NX])
	for i in COUNT:
		rest_frames.append(_frame(rest,i))
	# Keep exact render tessellation, UVs and vertex normals; four skinning
	# influences per vertex interpolate the physical particle displacements.
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	bones.resize(vertices.size()*4)
	weights.resize(vertices.size()*4)
	for i in vertices.size():
		var u := clampf(uv[i].x/1.32,0.0,1.0)*(NX-1)
		var v := clampf(1.0-uv[i].y,0.0,1.0)*(NY-1)
		var x := mini(floori(u),NX-2)
		var y := mini(floori(v),NY-2)
		var a := u-x
		var b := v-y
		var k := y*NX+x
		var j := i*4
		bones[j]=k
		bones[j+1]=k+1
		bones[j+2]=k+NX
		bones[j+3]=k+NX+1
		weights[j]=(1.0-a)*(1.0-b)
		weights[j+1]=a*(1.0-b)
		weights[j+2]=(1.0-a)*b
		weights[j+3]=a*b
	arrays[Mesh.ARRAY_BONES]=bones
	arrays[Mesh.ARRAY_WEIGHTS]=weights
	var skinned := ArrayMesh.new()
	skinned.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	skinned.surface_set_material(0,source.surface_get_material(0))
	# The approved rest mesh remains the reference; this is a runtime mesh.
	drawable.mesh=skinned
	drawable.custom_aabb=source.get_aabb().grow(0.35)
	skeleton=Skeleton3D.new()
	skeleton.name="PhysicalClothSkeleton"
	drawable.get_parent().add_child(skeleton)
	skeleton.transform=drawable.transform
	var skin := Skin.new()
	skin.set_bind_count(COUNT)
	for i in COUNT:
		skeleton.add_bone("cloth_%d" % i)
		var tr := Transform3D(Basis.IDENTITY,rest[i])
		skeleton.set_bone_rest(i,tr)
		skeleton.set_bone_pose_position(i,rest[i])
		skin.set_bind_bone(i,i)
		skin.set_bind_pose(i,tr.affine_inverse())
	drawable.skin=skin
	drawable.skeleton=drawable.get_path_to(skeleton)
	# Structural, diagonal/shear and compliant 2-hop bend constraints.
	for y in NY:
		for x in NX:
			var i := y*NX+x
			if x+1<NX: _edge(i,i+1,0.000000018)
			if y+1<NY: _edge(i,i+NX,0.000000018)
			if x+1<NX and y+1<NY:
				_edge(i,i+NX+1,0.00000007)
				_edge(i+1,i+NX,0.00000007)
			if x+2<NX: _edge(i,i+2,0.0000028)
			if y+2<NY: _edge(i,i+2*NX,0.0000028)
	lambdas.resize(edges_a.size())
	reset()

func _edge(a: int,b: int,c: float) -> void:
	edges_a.append(a)
	edges_b.append(b)
	edge_length.append(rest[a].distance_to(rest[b]))
	compliance.append(c)

func _frame(grid: PackedVector3Array,i: int) -> Basis:
	var x := i%NX
	var y := i/NX
	var dx := grid[y*NX+mini(x+1,NX-1)]-grid[y*NX+maxi(x-1,0)]
	var dy := grid[mini(y+1,NY-1)*NX+x]-grid[maxi(y-1,0)*NX+x]
	var a := dx.normalized()
	var n := a.cross(dy).normalized()
	if n.length_squared()<0.5:
		return Basis.IDENTITY
	return Basis(a,n.cross(a).normalized(),n)

func reset() -> void:
	frame_from_mesh=drawable.global_transform
	mesh_from_frame=frame_from_mesh.affine_inverse()
	rest_scale=frame_from_mesh.basis.x.length()
	for i in COUNT:
		positions[i]=frame_from_mesh*rest[i]
		previous[i]=positions[i]
	for i in ROOT_ROW:
		pin_previous[i]=positions[i]
	update_skin()

func begin_step(dt: float, gravity: Vector3, fraction: float) -> void:
	frame_from_mesh=drawable.global_transform
	mesh_from_frame=frame_from_mesh.affine_inverse()
	for i in ROOT_ROW:
		var pin := pin_previous[i].lerp(frame_from_mesh*rest[i],fraction)
		positions[i]=pin
		previous[i]=pin
	var drag := exp(-4.2*dt)
	for i in range(ROOT_ROW,COUNT):
		var p := positions[i]
		var velocity := (p-previous[i])*drag*(dt/last_dt)
		positions[i]=p+velocity.limit_length(1.5*dt)+gravity*dt*dt
		previous[i]=p
	last_dt=dt
	lambdas.fill(0.0)

func solve(dt: float) -> void:
	var inv_dt2 := 1.0/(dt*dt)
	for j in edges_a.size():
		var a := edges_a[j]
		var b := edges_b[j]
		var wa := 0.0 if a<ROOT_ROW else 1.0
		var wb := 0.0 if b<ROOT_ROW else 1.0
		if wa+wb==0.0: continue
		var d := positions[b]-positions[a]
		var length := d.length()
		if length<0.000001: continue
		var alpha := compliance[j]*inv_dt2
		var dl := (-(length-edge_length[j]*rest_scale)-alpha*lambdas[j])/(wa+wb+alpha)
		lambdas[j]+=dl
		var correction := d*(dl/length)
		positions[a]-=correction*wa
		positions[b]+=correction*wb

func solve_tethers() -> void:
	# Long-range attachment constrains tensile strain even during a very
	# rapid animated peck. Each column's path length is its material length.
	for i in range(ROOT_ROW,COUNT):
		var anchor := positions[i%NX]
		var d := positions[i]-anchor
		var limit := tether[i]*rest_scale*1.025
		if d.length_squared()>limit*limit:
			positions[i]=anchor+d.normalized()*limit

func collide(fields: Array, margin: float) -> void:
	for i in range(ROOT_ROW,COUNT):
		for field in fields:
			var before := positions[i]
			var after: Vector3 = field.project(before,margin)
			if after!=before:
				positions[i]=after
				# Dampen tangential sliding on the glazed surface without
				# suppressing the motion of the pinned, animated character.
				var n := (after-before).normalized()
				var v := after-previous[i]
				var vn := v.dot(n)
				previous[i]=after-(v-n*vn)*0.82-n*maxf(0.0,vn)*0.25

func finish_step() -> void:
	for i in ROOT_ROW:
		pin_previous[i]=frame_from_mesh*rest[i]

func update_skin() -> void:
	var local := PackedVector3Array()
	local.resize(COUNT)
	for i in COUNT:
		local[i]=mesh_from_frame*positions[i]
	for i in COUNT:
		var rotation := (_frame(local,i)*rest_frames[i].transposed()).get_rotation_quaternion()
		skeleton.set_bone_pose_position(i,local[i])
		skeleton.set_bone_pose_rotation(i,rotation)

func max_pin_error() -> float:
	var e := 0.0
	for i in ROOT_ROW:
		e=maxf(e,positions[i].distance_to(drawable.global_transform*rest[i]))
	return e
