class_name RoyalStyle
extends RefCounted

const NAVY = Color("#142b3b")
const PALE = Color("#fff1d1")
const GOLD = Color("#ffd179")
const SUBTLE = Color("#c2d6dc")

static func material(color: Color, roughness: float = 0.78, metallic: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = roughness
	m.metallic = metallic
	return m

static func box(parent: Node3D, size: Vector3, at: Vector3, color: Color) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	n.mesh = mesh
	n.material_override = material(color)
	parent.add_child(n)
	n.position = at
	return n

static func cylinder(parent: Node3D, top_radius: float, bottom_radius: float, height: float, at: Vector3, color: Color) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = top_radius
	mesh.bottom_radius = bottom_radius
	mesh.height = height
	mesh.radial_segments = 24
	n.mesh = mesh
	n.material_override = material(color)
	parent.add_child(n)
	n.position = at
	return n

static func sphere(parent: Node3D, size: Vector3, at: Vector3, color: Color) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radial_segments = 24
	mesh.rings = 12
	mesh.radius = 0.5
	mesh.height = 1.0
	n.mesh = mesh
	n.scale = size
	n.material_override = material(color)
	parent.add_child(n)
	n.position = at
	return n

static func light(parent: Node3D, rot: Vector3, energy: float, color: Color, shadows: bool = false) -> void:
	var l := DirectionalLight3D.new()
	parent.add_child(l)
	l.rotation_degrees = rot
	l.light_energy = energy
	l.light_color = color
	l.shadow_enabled = shadows

static func environment(parent: Node3D, color: Color = Color("#5b8192")) -> void:
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = color
	# Keep the arena background flat, but provide a sky for specular glaze
	# reflections. Directional lighting supplies warm and cool highlights.
	var reflected_sky := Sky.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color=Color("#33495b")
	sky_material.sky_horizon_color=Color("#90999f")
	sky_material.ground_bottom_color=Color("#263440")
	sky_material.ground_horizon_color=Color("#737e86")
	reflected_sky.sky_material=sky_material
	env.sky=reflected_sky
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#cfdef5")
	env.ambient_light_energy = 0.42
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	world.environment = env
	parent.add_child(world)
	light(parent, Vector3(-58, -35, 0), 0.83, Color("#fff1db"), true)
	light(parent, Vector3(-25, 115, 0), 0.34, Color("#d0e3ff"))
	light(parent, Vector3(-40, 175, 0), 0.42, Color("#ffffff"))

static func panel(color: Color = NAVY, radius: int = 16) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = color
	s.border_color = Color("#416171")
	s.set_border_width_all(1)
	s.set_corner_radius_all(radius)
	s.content_margin_left = 16
	s.content_margin_right = 16
	s.content_margin_top = 12
	s.content_margin_bottom = 12
	return s

static func label(text: String, font_size: int = 18, color: Color = PALE) -> Label:
	var n := Label.new()
	n.text = text
	n.add_theme_font_size_override("font_size",font_size)
	n.add_theme_color_override("font_color",color)
	return n

static func button(text: String, callback: Callable, primary: bool = false) -> Button:
	var n := Button.new()
	n.text = text
	n.custom_minimum_size.y = 42
	n.add_theme_font_size_override("font_size",16)
	var bg: Color = Color("#e8aa45") if primary else Color("#294b5a")
	var fg: Color = Color("#182b38") if primary else PALE
	for state in ["normal","hover","pressed","disabled","focus"]:
		var p := panel(bg.lightened(0.10) if state=="hover" else bg,9)
		if state=="pressed": p.bg_color = bg.darkened(0.15)
		if state=="disabled": p.bg_color = Color("#63717a")
		n.add_theme_stylebox_override(state,p)
	for k in ["font_color","font_hover_color","font_pressed_color"]:
		n.add_theme_color_override(k,fg)
	n.pressed.connect(callback)
	return n
