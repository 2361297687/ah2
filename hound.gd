extends Node3D
const LIFE=36
const BITE=.36
const NOTICE=7.6
const LEASH=16.
const GATE=25.6
const TURN=5.8
const LEGS=["ForeL","HindL","ForeR","HindR"]
enum State { PATROL, PURSUE, RETURN, REST, DEAD }
var state := State.PATROL
var engaged:bool:
	get: return state==State.PURSUE
var hp := LIFE
var home: Vector2
var pos: Vector2
var skin: ShaderMaterial
var rig=preload("res://art/hound.glb").instantiate()
var reaction=preload("res://reaction.gd").new()
var age := 0.
var phase := 0.
var stride := 0.
var velocity := Vector2.ZERO
var yaw_rate := 0.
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
	rig.get_node("Jaw").reparent(rig.get_node("Skull"))
	for leg in LEGS: rig.get_node(leg+"Paw").reparent(rig.get_node(leg))
	rotation.y=PI
	pose()

func transition(next:State):
	if state==next: return
	state=next
	path.clear()
	rethink=0.
	if not engaged:
		bite=-1.
		cooldown=0.
		if state==State.DEAD or reaction.cast_time>0.: reaction.clear()

func begin_cast(seconds:float,callback:Callable) -> bool:
	if not engaged or bite>=0. or not reaction.cast(seconds,callback): return false
	velocity=Vector2.ZERO
	yaw_rate=0.
	stride=0.
	return true

func hurt(amount:int):
	if hp<=0 or amount<=0: return
	hp=maxi(0,hp-amount)
	bite=-1.
	velocity=Vector2.ZERO
	yaw_rate=0.
	stride=0.
	if hp==0:
		transition(State.DEAD)
	else:
		if state!=State.RETURN: transition(State.PURSUE)
		reaction.interrupt()

func face(direction:Vector2,dt:float):
	if direction.length_squared()<.00001: return
	var diff=angle_difference(rotation.y,atan2(direction.x,direction.y))
	var limit=TURN if engaged else 3.1
	var rate=clampf(diff*9.,-limit,limit)
	yaw_rate=move_toward(yaw_rate,rate,dt*(35. if engaged else 15.))
	rotation.y+=clampf(yaw_rate*dt,-limit*dt,limit*dt)

func steer(goal:Vector2,speed:float,dt:float,fight):
	# Track the actual goal each step. Cache only paths that need a detour.
	var nav=fight.g.nav
	var target=goal
	if not nav.clear(pos,goal):
		rethink-=dt
		if rethink<=0. or path.is_empty():
			path=nav.path(pos,goal)
			rethink=.2
		while not path.is_empty() and pos.distance_to(path[0])<.1: path.remove_at(0)
		if not path.is_empty(): target=path[0]
	else: path.clear()
	var desired=((target-pos)*5.).limit_length(speed)
	if engaged:
		for other in fight.pack:
			if other==self or other.hp<=0: continue
			var away:Vector2=pos-other.pos
			if away.length()<1.16: desired+=away.normalized()*4.*(1.16-away.length())
	face(desired,dt)
	var facing=Vector2(sin(rotation.y),cos(rotation.y))
	var scale_speed=clampf(facing.dot(desired.normalized())+.15,.08,1.)
	velocity=velocity.lerp(desired.limit_length(speed)*scale_speed,1.-exp(-dt*12.))
	var candidate=pos+velocity*dt
	if candidate.y>=GATE and nav.open(candidate):
		phase+=pos.distance_to(candidate)*5.4
		pos=candidate
	else:
		velocity=Vector2.ZERO
		rethink=0.

func tick(dt:float,fight):
	age+=dt
	if hp<=0:
		fallen+=dt
		if fallen>22. and pos.distance_to(fight.g.pos)>9. and home.distance_to(fight.g.pos)>9.:
			pos=home
			hp=LIFE
			fallen=0.
			rotation.y=PI
			transition(State.REST)
		return
	var player:Vector2=fight.g.pos
	var dist=pos.distance_to(player)
	var valid=player.y>=GATE and player.distance_to(home)<=LEASH and fight.hp>0
	if engaged and not valid:
		transition(State.RETURN)
	reaction.tick(dt)
	if reaction.locked(): return
	cooldown-=dt
	if state in [State.PATROL,State.REST] and valid and dist<NOTICE:
		transition(State.PURSUE)
	stride=move_toward(stride,minf(1.,velocity.length()*.71),dt*6.)
	if state==State.RETURN:
		if pos.distance_to(home)<.035:
			pos=home
			velocity=Vector2.ZERO
			transition(State.REST)
		else: steer(home,2.65,dt,fight)
		return
	if state==State.REST:
		face(Vector2.UP,dt)
		return
	if state==State.PATROL:
		steer(home+Vector2(sin(age*.74)*.85,cos(age*.74)*.64),.83,dt,fight)
		return
	if bite>=0.:
		var prev=bite
		bite+=dt
		if prev<BITE and bite>=BITE and dist<1.83 and fight.g.nav.clear(pos,player):
			if Vector2(sin(rotation.y),cos(rotation.y)).dot(pos.direction_to(player))>.43:
				if fight.roll(fight.bite_accuracy): fight.wound(7)
				else: fight.miss(player,true)
		if bite>.65: bite=-1.
		return
	if dist<=1.47 and fight.g.nav.clear(pos,player):
		velocity=Vector2.ZERO
		face(player-pos,dt)
		if cooldown<=0. and Vector2(sin(rotation.y),cos(rotation.y)).dot(pos.direction_to(player))>.975:
			bite=0.
			cooldown=1.56
			yaw_rate=0.
	else: steer(player,3.14,dt,fight)

func pose():
	position=Vector3(pos.x,0,pos.y)
	var roll=smoothstep(0.,.37,fallen)
	var pounce=sin(PI*maxf(0.,bite)/.65)
	var recoil=reaction.recoil()
	var crouch=sin(minf(1.,maxf(0.,bite)/BITE)*PI)
	var moving=stride*(1.-roll)
	rig.position=Vector3(0,.035*sin(phase*2.)*moving-.108*crouch+.29*roll,.26*pounce*pounce-.167*recoil)
	rig.rotation.z=1.55*roll
	rig.rotation.x=.19*crouch
	rig.get_node("Spine").rotation.x=.035*sin(age*3)*(1.-roll)-.23*recoil
	var head=rig.get_node("Skull")
	head.rotation.x=.05*sin(age*3)*(1.-roll)-.48*crouch+.29*pounce-.51*recoil
	head.rotation.y=yaw_rate*.038
	head.position.y=.941+.102*recoil
	head.get_node("Jaw").rotation.x=.071+.53*crouch+.29*recoil
	rig.get_node("Tail").rotation.y=(.19*sin(age*3.)-.065*yaw_rate)*(1.-roll)
	for i in 4:
		var leg=rig.get_node(LEGS[i])
		var swing=phase+(0. if i==0 or i==3 else PI)
		leg.rotation.x=.58*sin(swing)*moving+(-.61 if i%2==0 else .54)*pounce
		leg.get_child(0).rotation.x=.69*maxf(0.,cos(swing))*moving
	skin.set_shader_parameter("flash",recoil*.43 if hp>0 else maxf(0.,.11-fallen)*4.)
