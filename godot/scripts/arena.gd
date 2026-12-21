extends Node3D
## First native Godot battle slice. Rules adapted from the original web game.
const HALF_W := 9.0
const HALF_H := 16.0
const RIVER := 1.0
const BRIDGES := [-5.5, 5.5]
const GAME_TIME := 150.0
var actors: Array[BattleActor] = []
var camera: Camera3D
var ground: Node3D
var units: Node3D
var energy: Array[float] = [5.0,5.0]
var time_left: float = GAME_TIME
var ai_timer: float = 5.0
var selected := false
var paused := false
var ended := false
var score: Array[int] = [0,0]
var rng := RandomNumberGenerator.new()
var clock_label: Label
var energy_label: Label
var score_label: Label
var status_label: Label
var card: Button
var bar: ProgressBar
var placement: MeshInstance3D
var paused_button: Button
var ai_enabled := true

func _ready() -> void:
	rng.seed = 4815
	RoyalStyle.environment(self,Color("#263f4c"))
	ground=Node3D.new()
	ground.name="Arena"
	add_child(ground)
	units=Node3D.new()
	units.name="Units"
	add_child(units)
	_build_arena()
	_build_ui()
	reset_battle()

func _build_arena() -> void:
	# Hand-built original arena inspired by Portuguese fortified villages.
	RoyalStyle.box(ground,Vector3(20,0.60,34),Vector3(0,-0.43,0),Color("#8f8b70"))
	RoyalStyle.box(ground,Vector3(18,0.18,14.95),Vector3(0,-0.09,-8.55),Color("#90ab63"))
	RoyalStyle.box(ground,Vector3(18,0.18,14.95),Vector3(0,-0.09,8.55),Color("#90ab63"))
	RoyalStyle.box(ground,Vector3(18,0.1,2.16),Vector3(0,-0.13,0),Color("#277f9c"))
	var water:=RoyalStyle.box(ground,Vector3(17.92,0.025,2.0),Vector3(0,-0.07,0),Color("#4a9eb0"))
	water.material_override=RoyalStyle.material(Color("#4bacc5"),0.25,0.14)
	# Cobblestone paths, bridge decking and granite river banks.
	for bx in BRIDGES:
		for side in [-1,1]:
			RoyalStyle.box(ground,Vector3(2.6,0.04,13.7),Vector3(bx,0.013,side*7.9),Color("#c6ae7c"))
			for j in range(18):
				for k in range(3):
					var tile:=RoyalStyle.box(ground,Vector3(0.77,0.035,0.66),Vector3(bx+(k-1)*0.82,0.035,side*(1.55+j*0.73)),Color("#c2b08b").lightened(rng.randf_range(-0.02,0.10)))
					tile.rotation.y=rng.randf_range(-0.035,0.035)
		for j in range(9):
			RoyalStyle.box(ground,Vector3(3.0,0.19,0.28),Vector3(bx,0.10,-1.2+j*0.30),Color("#97643f").lightened(j%2*0.07))
		for s in [-1,1]:
			RoyalStyle.box(ground,Vector3(0.14,0.15,3.0),Vector3(bx+s*1.45,0.38,0),Color("#d3ad6f"))
			for z in [-1.25,1.25]:
				RoyalStyle.cylinder(ground,0.10,0.14,0.78,Vector3(bx+s*1.45,0.37,z),Color("#795237"))
	for x in range(-9,10):
		if absf(absf(float(x))-5.5)<1.6:continue
		for z in [-1.12,1.12]:
			RoyalStyle.sphere(ground,Vector3(0.9,0.33,0.48),Vector3(x,0.0,z),Color("#a8a496"))
	# Stone walls, olive trees and some foliage outside the battlefield.
	for s in [-1,1]:
		RoyalStyle.box(ground,Vector3(0.34,0.75,32.2),Vector3(s*9.15,0.35,0),Color("#b7b3a0"))
		for j in range(17):
			var z:float=-15.3+j*1.85
			RoyalStyle.box(ground,Vector3(0.55,0.25,0.95),Vector3(s*9.15,0.85,z),Color("#a39b85"))
			if j%2==0:
				var x:float=s*(10.3+rng.randf_range(0,0.8))
				RoyalStyle.cylinder(ground,0.09,0.17,0.9,Vector3(x,0.3,z),Color("#7b6241"))
				for k in range(3):
					RoyalStyle.sphere(ground,Vector3(1.7,1.4,1.65),Vector3(x+cos(k*TAU/3)*0.45,1.0+0.2*(k%2),z+sin(k*TAU/3)*0.45),Color("#537b49").lightened(k*0.045))
	camera=Camera3D.new()
	add_child(camera)
	camera.position=Vector3(0,34,25)
	camera.look_at(Vector3(0,0,0))
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=34.0
	camera.current=true
	placement=RoyalStyle.cylinder(ground,0.72,0.72,0.07,Vector3(0,0.07,4),Color("#61abff"))
	placement.visible=false

func _build_ui() -> void:
	var layer:=CanvasLayer.new()
	add_child(layer)
	var sidebar:=PanelContainer.new()
	sidebar.position=Vector2(18,18)
	sidebar.custom_minimum_size.x=238
	sidebar.add_theme_stylebox_override("panel",RoyalStyle.panel())
	layer.add_child(sidebar)
	var col:=VBoxContainer.new()
	col.add_theme_constant_override("separation",10)
	sidebar.add_child(col)
	var logo:=TextureRect.new()
	logo.texture=preload("res://assets/logo.png")
	logo.custom_minimum_size=Vector2(220,90)
	logo.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	col.add_child(logo)
	col.add_child(RoyalStyle.label("ARENA 3D",19,RoyalStyle.GOLD))
	col.add_child(RoyalStyle.label("Godot 4.8 • batalha de teste",13,RoyalStyle.SUBTLE))
	card=RoyalStyle.button("Galo de Barcelos  ·  2",func():selected=not selected;_update_ui(),true)
	card.icon = preload("res://assets/galo-card.png")
	card.expand_icon = true
	card.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	card.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
	card.alignment = HORIZONTAL_ALIGNMENT_CENTER
	card.add_theme_constant_override("icon_max_width",136)
	card.custom_minimum_size = Vector2(220,215)
	col.add_child(card)
	col.add_child(RoyalStyle.label("600 vida  ·  90 dano\n2 casas/s  ·  1 ataque/s",15))
	energy_label=RoyalStyle.label("Energia: 5 / 10",17,RoyalStyle.GOLD)
	col.add_child(energy_label)
	bar=ProgressBar.new()
	bar.max_value=10
	bar.show_percentage=false
	bar.custom_minimum_size=Vector2(200,16)
	col.add_child(bar)
	status_label=RoyalStyle.label("Seleciona o Galo e clica\nno teu lado da arena.",14,RoyalStyle.SUBTLE)
	status_label.custom_minimum_size.x=200
	status_label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	col.add_child(status_label)
	col.add_child(RoyalStyle.button("Laboratório do Galo",func():get_tree().change_scene_to_file("res://scenes/galo_lab.tscn")))
	paused_button=RoyalStyle.button("Pausar",func():paused=not paused;_update_ui())
	col.add_child(paused_button)
	col.add_child(RoyalStyle.button("Reiniciar batalha",reset_battle))
	var hud:=PanelContainer.new()
	hud.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	hud.offset_left=-222
	hud.offset_right=-18
	hud.offset_top=18
	hud.offset_bottom=114
	hud.add_theme_stylebox_override("panel",RoyalStyle.panel())
	layer.add_child(hud)
	var hc:=VBoxContainer.new()
	hud.add_child(hc)
	clock_label=RoyalStyle.label("02:30",28)
	clock_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	hc.add_child(clock_label)
	score_label=RoyalStyle.label("AZUL 0     0 VERMELHO",15,RoyalStyle.GOLD)
	score_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	hc.add_child(score_label)

func reset_battle() -> void:
	for a in actors:a.queue_free()
	actors.clear()
	energy=[5.0,5.0]
	score=[0,0]
	time_left=GAME_TIME
	ai_timer=5.0
	selected=false
	paused=false
	ended=false
	for team in [0,1]:
		var s:=1.0 if team==0 else -1.0
		for bx in BRIDGES:
			_spawn(team,Vector3(bx,0,s*9.5),false)
		_spawn(team,Vector3(0,0,s*13.4),false,true)
	_update_ui()

func _spawn(team: int,p: Vector3,rooster: bool = true,castle: bool = false) -> BattleActor:
	var a:=BattleActor.new()
	units.add_child(a)
	a.position=p
	a.setup(rooster,team,castle)
	a.lane=BRIDGES[0] if p.x<0 else BRIDGES[1]
	actors.append(a)
	return a

func deploy(team: int,p: Vector3) -> bool:
	if ended or paused or energy[team]<2.0:return false
	if absf(p.x)>8.35 or absf(p.z)>15.4:return false
	if (p.z<1.6 if team==0 else p.z> -1.6):return false
	for a in actors:
		if a.alive and a.kind!="galo" and a.position.distance_to(p)<a.radius+0.65:return false
	energy[team]-=2.0
	_spawn(team,Vector3(p.x,0,p.z))
	if team==0:selected=false
	_update_ui()
	return true

func _nearest(a: BattleActor) -> BattleActor:
	var best: BattleActor=null
	var best_d:=INF
	for b in actors:
		if not b.alive or b.team==a.team:continue
		if a.kind!="galo" and b.kind!="galo":continue
		var d:=a.position.distance_to(b.position)
		if d<best_d:
			best_d=d
			best=b
	return best

func advance(delta: float) -> void:
	if paused or ended:return
	time_left=maxf(0.0,time_left-delta)
	for t in range(2):energy[t]=minf(10.0,energy[t]+delta*(0.72 if time_left>60 else 1.44))
	if ai_enabled:
		ai_timer-=delta
		if ai_timer<=0.0:
			deploy(1,Vector3(BRIDGES[rng.randi_range(0,1)]+rng.randf_range(-0.35,0.35),0,-5.7))
			ai_timer=rng.randf_range(5.2,7.2)
	for a in actors:
		if not a.alive:continue
		a.cooldown=maxf(0.0,a.cooldown-delta)
		a.attack_time+=delta
		if a.pending_hit and a.attack_time>=0.19:
			a.pending_hit=false
			if is_instance_valid(a.target) and a.target.alive and a.position.distance_to(a.target.position)<=a.reach+a.radius+a.target.radius+0.6:
				_hit(a.target,a.damage)
		var b:=_nearest(a)
		var moving:=false
		if b:
			var disp:=b.position-a.position
			var distance:=disp.length()
			var range_to:=a.reach+a.radius+b.radius
			if distance<=range_to:
				if a.model:a.model.face_direction(disp,delta)
				if a.cooldown<=0.0:
					a.target=b
					a.attack_time=0.0
					a.pending_hit=true
					a.cooldown=a.interval
			elif a.speed>0.0 and a.attack_time>=0.36:
				var dest:=b.position
				# Ground troops must use one of the two bridges.
				var crosses:bool=(a.position.z>RIVER and b.position.z< -RIVER) or (a.position.z< -RIVER and b.position.z>RIVER)
				if crosses and not a.bridge_lock:
					a.lane=BRIDGES[0] if a.position.x<0 else BRIDGES[1]
					a.bridge_lock=true
				if a.bridge_lock:
					var direction:=1.0 if b.position.z>0 else -1.0
					if absf(a.position.x-a.lane)>0.12 and absf(a.position.z)>RIVER:
						dest=Vector3(a.lane,0,a.position.z)
					else:
						dest=Vector3(a.lane,0,direction*1.45)
					if a.position.z*direction>1.30:
						a.bridge_lock=false
						dest=b.position
				var step:=dest-a.position
				if step.length()>0.025:
					var move:=step.normalized()*minf(step.length(),a.speed*delta)
					# Separate allied units without pushing troops into water.
					var next:=a.position+move
					if absf(next.z)<RIVER and absf(next.x-BRIDGES[0])>1.25 and absf(next.x-BRIDGES[1])>1.25:
						next.z=a.position.z
					a.position=next
					a.model.face_direction(move,delta)
					moving=true
		a.animate_pose(delta,moving)
	if time_left<=0.0:
		ended=true
		status_label.text="Fim da batalha • empate" if score[0]==score[1] else ("Vitória azul!" if score[0]>score[1] else "Vitória vermelha!")
	_update_ui()

func _hit(target: BattleActor,amount: float) -> void:
	target.damage_by(amount)
	if not target.alive:
		if target.kind=="torre":score[1-target.team]+=1
		if target.kind=="castelo":
			score[1-target.team]=3
			ended=true
			status_label.text="Vitória azul!" if target.team==1 else "Vitória vermelha!"

func _physics_process(delta: float) -> void:
	advance(delta)

func _update_ui() -> void:
	if not is_instance_valid(clock_label):return
	var seconds:=ceili(time_left)
	clock_label.text="%02d:%02d" % [floori(seconds/60.0),seconds%60]
	energy_label.text="Energia: %.1f / 10"%energy[0]
	bar.value=energy[0]
	score_label.text="AZUL %d     %d VERMELHO"%score
	card.disabled=ended or paused or energy[0]<2.0
	card.text="Colocação ativa  ·  2" if selected else "Galo de Barcelos  ·  2"
	paused_button.text="Retomar" if paused else "Pausar"
	if not ended:
		status_label.text="Batalha em pausa." if paused else ("Clica na metade azul." if selected else "Seleciona o Galo e clica\nno teu lado da arena.")
	placement.visible=selected and not paused and not ended

func _ground_point(p: Vector2) -> Vector3:
	var o:=camera.project_ray_origin(p)
	var dir:=camera.project_ray_normal(p)
	if absf(dir.y)<0.0001:return Vector3(999,0,999)
	return o+dir*(-o.y/dir.y)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode==KEY_1:selected=not selected
		elif event.keycode==KEY_ESCAPE:selected=false
		elif event.keycode==KEY_SPACE:paused=not paused
		elif event.keycode==KEY_R:reset_battle()
		_update_ui()
	if event is InputEventMouseMotion and selected:
		var p:=_ground_point(event.position)
		placement.position=Vector3(clampf(p.x,-8.3,8.3),0.07,clampf(p.z,1.6,15.4))
	if event is InputEventMouseButton and event.pressed:
		if event.button_index==MOUSE_BUTTON_LEFT and selected:
			deploy(0,_ground_point(event.position))
		elif event.button_index==MOUSE_BUTTON_RIGHT:
			selected=false
			_update_ui()
		elif event.button_index==MOUSE_BUTTON_WHEEL_UP:camera.size=maxf(25.0,camera.size-1.0)
		elif event.button_index==MOUSE_BUTTON_WHEEL_DOWN:camera.size=minf(42.0,camera.size+1.0)
