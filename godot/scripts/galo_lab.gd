extends Node3D
var galo: GaloVisual
var camera: Camera3D
var animation: String = "idle"
var team: int = 0
var elapsed: float = 0.0
var rotating := false
var paused := false
var speed := 1.0
var angle: Slider
var status: Label

func _ready() -> void:
	RoyalStyle.environment(self,Color("#304c5d"))
	RoyalStyle.cylinder(self,1.64,1.80,0.22,Vector3(0,-0.13,0),Color("#303f49"))
	RoyalStyle.cylinder(self,1.72,1.72,0.06,Vector3(0,-0.025,0),Color("#485860"))
	galo = GaloVisual.new()
	add_child(galo)
	galo.rotation.y = -1.63
	camera = Camera3D.new()
	add_child(camera)
	camera.position = Vector3(4.0,2.4,6.2)
	camera.look_at(Vector3(0,1.18,0))
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 3.55
	camera.h_offset = -0.54
	camera.current = true
	_build_ui()

func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.position = Vector2(18,18)
	panel.custom_minimum_size.x = 295
	panel.add_theme_stylebox_override("panel", RoyalStyle.panel())
	layer.add_child(panel)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation",10)
	panel.add_child(col)
	col.add_child(RoyalStyle.label("Galo de Barcelos",24))
	col.add_child(RoyalStyle.label("MODELO 3D  •  GODOT 4.8",12,RoyalStyle.GOLD))
	col.add_child(RoyalStyle.label("Animação",17))
	for a in ["walk","idle","attack"]:
		var names := {"walk":"Caminhar","idle":"Repouso","attack":"Bicada"}
		col.add_child(RoyalStyle.button(names[a],func(): animation=a;elapsed=0.0))
	col.add_child(RoyalStyle.label("Fita da equipa",17))
	var row := HBoxContainer.new()
	col.add_child(row)
	row.add_child(RoyalStyle.button("Azul",func():team=0;galo.set_team(0)))
	row.add_child(RoyalStyle.button("Vermelha",func():team=1;galo.set_team(1)))
	col.add_child(RoyalStyle.label("Orientação livre",17))
	angle=HSlider.new()
	angle.min_value=0
	angle.max_value=360
	angle.step=1
	angle.custom_minimum_size=Vector2(250,28)
	angle.value_changed.connect(func(v):if not rotating: galo.rotation.y=deg_to_rad(v))
	col.add_child(angle)
	col.add_child(RoyalStyle.button("Rodar / parar rotação",func():rotating=not rotating))
	col.add_child(RoyalStyle.button("Pausar / retomar",func():paused=not paused))
	status=RoyalStyle.label("Ângulo: 0°",16,RoyalStyle.SUBTLE)
	col.add_child(status)
	col.add_child(RoyalStyle.button("Guardar captura do Godot",_save_capture))
	col.add_child(RoyalStyle.button("Voltar à arena",func():get_tree().change_scene_to_file("res://scenes/arena.tscn"),true))

func _process(delta: float) -> void:
	if not is_instance_valid(galo):
		return
	if not paused:
		elapsed+=delta*speed
		galo.advance_expression(delta*speed)
		if rotating:galo.rotation.y+=delta*0.7
		if animation=="walk":galo.pose("walk",elapsed*TAU/0.57)
		elif animation=="idle":galo.pose("idle",elapsed*TAU/2.4)
		else:galo.pose("attack",fmod(elapsed,0.9))
	var deg:=fposmod(rad_to_deg(galo.rotation.y),360.0)
	angle.set_value_no_signal(deg)
	status.text="Ângulo: %d°" % roundi(deg)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index==MOUSE_BUTTON_WHEEL_UP: camera.size=maxf(2.4,camera.size-0.18)
		if event.button_index==MOUSE_BUTTON_WHEEL_DOWN: camera.size=minf(5.5,camera.size+0.18)
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		rotating=false
		galo.rotation.y-=event.relative.x*0.012

func _save_capture() -> void:
	if DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var filename := "user://galo-captura.png"
	if image.save_png(filename) == OK:
		status.text = "Captura guardada"
		OS.shell_show_in_file_manager(ProjectSettings.globalize_path(filename))
	else:
		status.text = "Não foi possível guardar"
