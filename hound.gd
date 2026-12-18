extends Node3D
## The hound stays outside the gate and returns to its den when the player retreats.
const LIFE=36
const BITE=.36
var hp := LIFE
var home: Vector2
var pos: Vector2
var skin: ShaderMaterial
var rig=preload("res://art/hound.glb").instantiate()
var engaged := false
var age := 0.
var phase := 0.
var stagger := 0.
var bite := -1.
var cooldown := 0.
var fallen := 0.
var path := PackedVector2Array()
var rethink := 0.

func setup(spawn:Vector2,mat:ShaderMaterial):
	add_child(rig)
	pos=spawn
	home=spawn
	age=spawn.x*2.
	skin=mat
	for part in rig.find_children("*","MeshInstance3D"):
		part.material_override=skin
	rotation.y=PI
	pose()

func hurt(amount:int):
	hp=maxi(0,hp-amount)
	stagger=.23
	bite=-1.
	engaged=hp>0

func tick(dt:float,fight):
	age+=dt
	if hp<=0:
		fallen+=dt
		if fallen>22. and pos.distance_to(fight.g.pos)>9. and home.distance_to(fight.g.pos)>9.:
			pos=home
			hp=LIFE
			fallen=0.
			stagger=0.
			rotation.y=PI
			path.clear()
			rethink=0.
		return
	stagger=maxf(0.,stagger-dt)
	cooldown-=dt
	if stagger>0.: return
	var player:Vector2=fight.g.pos
	var dist=pos.distance_to(player)
	if player.y<25.6 or player.distance_to(home)>16. or fight.hp<=0:
		engaged=false
		bite=-1.
	elif dist<7.6:
		engaged=true
	if bite>=0.:
		var prev=bite
		bite+=dt
		if prev<BITE and bite>=BITE and dist<1.96 and fight.g.nav.clear(pos,player):
			if Vector2(sin(rotation.y),cos(rotation.y)).dot(pos.direction_to(player))>.36:
				fight.wound(7)
		if bite>.65: bite=-1.
		return
	var destination=player if engaged else home+Vector2(sin(age*.91),cos(age*.63))*.61
	if engaged and dist<1.56 and fight.g.nav.clear(pos,player):
		rotation.y=atan2(player.x-pos.x,player.y-pos.y)
		if cooldown<=0.:
			bite=0.
			cooldown=1.56
		return
	rethink-=dt
	if rethink<=0.:
		path=fight.g.nav.path(pos,destination)
		rethink=.19 if engaged else .4
	if path.is_empty(): return
	var dir=pos.direction_to(path[0])
	var speed=3.14 if engaged else .74
	var step=dir*minf(dt*speed,pos.distance_to(path[0]))
	for other in fight.pack:
		if other==self or other.hp<=0: continue
		var away:Vector2=pos-other.pos
		if away.length()<1.15:
			step+=away.normalized()*dt*4.*(1.15-away.length())
	var candidate=pos+step.limit_length(speed*dt)
	if candidate.y>=25.6 and fight.g.nav.open(candidate):
		phase+=pos.distance_to(candidate)*5.4
		if step.length()>.0001: rotation.y=rotate_toward(rotation.y,atan2(step.x,step.y),dt*8.)
		pos=candidate
	if pos.distance_to(path[0])<.1: path.remove_at(0)

func pose():
	position=Vector3(pos.x,0,pos.y)
	var roll=smoothstep(0.,.37,fallen)
	var pounce=sin(PI*maxf(0.,bite)/.65)
	var recoil=sin(PI*stagger/.23) if hp>0 else 0.
	var crouch=sin(minf(1.,maxf(0.,bite)/BITE)*PI)
	rig.position=Vector3(0,.027*sin(phase*2.)-.115*crouch+.29*roll,.43*pounce*pounce-.23*recoil)
	rig.rotation.z=1.55*roll
	rig.rotation.x=.19*crouch-.17*recoil
	rig.get_node("Spine").rotation.x=.044*sin(age*3)
	rig.get_node("Skull").rotation.x=.08*sin(age*3)-.48*crouch+.29*pounce
	for i in 4:
		var leg=rig.get_node(["ForeL","HindL","ForeR","HindR"][i])
		leg.rotation.x=(1. if i==0 or i==3 else -1.)*.55*sin(phase)+(-.61 if i%2==0 else .54)*pounce
	skin.set_shader_parameter("flash",maxf(0.,stagger-.11)*5. if hp>0 else maxf(0.,.11-fallen)*5.)
