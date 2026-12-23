extends Node3D
## Standalone laboratory; does not replace the Galo or the production arena.
var careto: CaretoVisual
var camera: Camera3D
var state:="idle"
var paused:=false
var spin:=false
var time:=0.0
var angle:=45.0
var attack_time:=10.0
var slider: HSlider

func _ready() -> void:
	RoyalStyle.environment(self,Color("#344955"))
	RoyalStyle.cylinder(self,1.22,1.29,.15,Vector3(0,-.075,0),Color("#53646d"))
	careto=CaretoVisual.new()
	add_child(careto)
	camera=Camera3D.new();add_child(camera); camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=2.65;camera.current=true
	_orbit()
	var canvas:=CanvasLayer.new();add_child(canvas)
	var panel:=PanelContainer.new();panel.position=Vector2(12,12);panel.custom_minimum_size.x=238;panel.add_theme_stylebox_override("panel",RoyalStyle.panel());canvas.add_child(panel)
	var col:=VBoxContainer.new();panel.add_child(col)
	col.add_child(RoyalStyle.label("Careto de Podence",22,RoyalStyle.PALE))
	col.add_child(RoyalStyle.label("MODELO 3D • GODOT 4.8",13,RoyalStyle.GOLD))
	col.add_child(RoyalStyle.label("Animação",14))
	col.add_child(RoyalStyle.button("Correr (velocidade do jogo)",func():state="run";attack_time=10.0))
	col.add_child(RoyalStyle.button("Caminhar",func():state="walk";attack_time=10.0))
	col.add_child(RoyalStyle.button("Repouso",func():state="idle";attack_time=10.0))
	col.add_child(RoyalStyle.button("Ataque com pau",func():state="attack";attack_time=0.0))
	col.add_child(RoyalStyle.label("Equipa",14))
	var row:=HBoxContainer.new();col.add_child(row)
	row.add_child(RoyalStyle.button("Azul",func():careto.set_team(0)))
	row.add_child(RoyalStyle.button("Vermelha",func():careto.set_team(1)))
	col.add_child(RoyalStyle.label("Orientação livre",14))
	slider=HSlider.new();slider.min_value=0;slider.max_value=360;slider.step=1;slider.value=angle;slider.custom_minimum_size.x=220
	col.add_child(slider);slider.value_changed.connect(func(v):angle=v;_orbit())
	col.add_child(RoyalStyle.button("Rodar / parar rotação",func():spin=not spin))
	col.add_child(RoyalStyle.button("Pausar / retomar",func():paused=not paused))
	col.add_child(RoyalStyle.label("3 Caretos • 3 energia\n255 vida • 80 dano\n2,3 casas/s",15))
	col.add_child(RoyalStyle.button("Voltar à arena",func():get_tree().change_scene_to_file("res://scenes/arena.tscn"),true))

func _orbit() -> void:
	var a:=deg_to_rad(angle)
	camera.position=Vector3(sin(a)*6,1.65,-cos(a)*6)
	camera.look_at(Vector3(0,1.0,0))

func _process(delta:float) -> void:
	if spin:
		angle=fposmod(angle+delta*36.0,360.0)
		slider.set_value_no_signal(angle)
		_orbit()
	if paused:return
	time+=delta
	if state=="attack":
		attack_time+=delta
		if attack_time>=CaretoVisual.ATTACK_DURATION:
			state="idle"
	careto.animate(delta,state=="walk" or state=="run",attack_time,CaretoVisual.WALK_SPEED/CaretoVisual.UNIT_SPEED if state=="walk" else 1.0)
