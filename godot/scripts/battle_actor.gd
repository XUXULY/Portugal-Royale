class_name BattleActor
extends Node3D
var team: int = 0
var kind: String = "galo"
var hp: float = 600.0
var max_hp: float = 600.0
var damage: float = 90.0
var interval: float = 1.0
var speed: float = 2.0
var reach: float = 0.45
var radius: float = 0.55
var cooldown: float = 0.0
var attack_time: float = 10.0
var pending_hit: bool = false
var target: BattleActor
var model: GaloVisual
var health: Label3D
var alive: bool = true
var lane: float = 0.0
var bridge_lock: bool = false
var hit_flash: float = 0.0

func setup(rooster: bool, side: int, castle: bool = false) -> void:
	team = side
	var color := GaloVisual.BLUE if team == 0 else GaloVisual.RED
	if rooster:
		kind = "galo"
		model = GaloVisual.new()
		model.team = team
		add_child(model)
		model.rotation.y = 0.0 if team == 0 else PI
		var disc := RoyalStyle.cylinder(self,0.65,0.65,0.045,Vector3(0,0.02,0),color)
		disc.material_override = RoyalStyle.material(color,0.6)
	else:
		kind = "castelo" if castle else "torre"
		hp = 3200 if castle else 2000
		max_hp = hp
		damage = 78 if castle else 70
		interval = 1.0 if castle else 0.8
		speed = 0.0
		reach = 7.0 if castle else 7.3
		radius = 1.8 if castle else 1.3
		_tower(color,castle)
	health=Label3D.new()
	health.text=str(roundi(hp))
	health.position=Vector3(0,2.1 if rooster else (4.4 if castle else 3.75),0)
	health.font_size=38
	health.outline_size=8
	health.pixel_size=0.010 if rooster else 0.014
	health.modulate=Color.WHITE
	health.outline_modulate=Color("#162332")
	health.billboard=BaseMaterial3D.BILLBOARD_ENABLED
	add_child(health)

func _tower(color: Color, castle: bool) -> void:
	var r := radius
	var height := 3.6 if castle else 2.9
	var stone := Color("#d6c9af")
	var rim := Color("#68808a")
	RoyalStyle.cylinder(self,r*1.12,r*1.25,0.35,Vector3(0,0.175,0),Color("#8d9187"))
	RoyalStyle.cylinder(self,r*0.92,r,height,Vector3(0,height/2+0.25,0),stone)
	for y in [0.55,1.05,1.55,2.05]:
		RoyalStyle.cylinder(self,r*0.96,r*0.96,0.065,Vector3(0,y,0),Color("#b2ad9e"))
	RoyalStyle.cylinder(self,r*1.13,r*0.93,0.34,Vector3(0,height+0.20,0),rim)
	RoyalStyle.cylinder(self,r*1.10,r*1.10,0.25,Vector3(0,height+0.40,0),color)
	for i in range(8):
		var a:=i*TAU/8.0
		var crenel:=RoyalStyle.box(self,Vector3(r*0.44,0.48,r*0.36),Vector3(cos(a)*r*0.95,height+0.66,sin(a)*r*0.95),stone)
		crenel.rotation.y=-a
	var roof:=RoyalStyle.cylinder(self,0.15,r*0.60,0.65,Vector3(0,height+0.75,0),color)
	roof.material_override=RoyalStyle.material(color,0.42)
	for side in [-1,1]:
		var z:float=float(side)*r*0.90
		RoyalStyle.box(self,Vector3(r*0.62,1.18,0.12),Vector3(0,0.75,z),Color("#805735"))
		RoyalStyle.sphere(self,Vector3(r*0.62,0.55,0.16),Vector3(0,1.31,z),Color("#805735"))
	RoyalStyle.cylinder(self,0.027,0.035,0.95,Vector3(r*0.55,height+1.24,0),Color("#b58336"))
	var flag:=RoyalStyle.box(self,Vector3(0.7,0.48,0.035),Vector3(r*0.55+0.32,height+1.49,0),color)
	flag.rotation.y=0.22

func damage_by(amount: float) -> void:
	if not alive:return
	hp=maxf(0.0,hp-amount)
	hit_flash=0.15
	health.text=str(roundi(hp))
	if hp<=0:
		alive=false
		visible=false

func animate_pose(delta: float, movement: bool) -> void:
	if hit_flash>0:
		hit_flash-=delta
		health.modulate=Color("#ffbc80")
	else:health.modulate=Color.WHITE
	if model:
		model.animate(delta,movement,attack_time)
