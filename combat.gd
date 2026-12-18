extends RefCounted
## Commands pick a target once. Only the hit frame can apply punch damage.
const Hound=preload("res://hound.gd")
const IMPACT=.22
const PERIOD=.48
const REACH=1.54
const APPROACH=1.36
const LIFE=86
var g
var fighter_material: ShaderMaterial
var pack: Array[Hound]=[]
var focus: Hound
var victim: Hound
var hover: Hound
var held := false
var auto_select := false
var queued := false
var stand := false
var aim := Vector2.ZERO
var swing := -1.
var repath := 0.
var hp := LIFE
var reaction=preload("res://reaction.gd").new()
var rng=RandomNumberGenerator.new()
var punch_accuracy := .88
var bite_accuracy := .75
var lead := -1
var last_target:Hound
var display_time := 0.
var down := 0.
var bursts: Array=[]

func setup(world,body_material):
	g=world
	fighter_material=body_material
	for spawn in [Vector2(-2,31),Vector2(4,35),Vector2(-5,40),Vector2(2,42)]:
		var h=Hound.new()
		g.add_child(h)
		h.setup(spawn,g.material(3))
		pack.append(h)
	render()

func pick(pixel:Vector2) -> Hound:
	# Preserve the minimum hit area and follow the projected width at close range.
	var best=maxf(38. if g.hud.mobile else 24.,.46*g.hud.size.y/g.cam.size)
	var result:Hound
	for h in pack:
		if h.hp<=0: continue
		var axis=Vector3(sin(h.rotation.y),0,cos(h.rotation.y))
		var front=g.cam.unproject_position(h.position+Vector3.UP*.96+axis*1.06)
		var back=g.cam.unproject_position(h.position+Vector3.UP*.67-axis*.64)
		var d=pixel.distance_to(Geometry2D.get_closest_point_to_segment(pixel,back,front))
		if d<best:
			result=h
			best=d
	return result

func nearest(radius:float) -> Hound:
	var result:Hound
	for h in pack:
		if h.hp<=0: continue
		var d=h.pos.distance_to(g.pos)
		if d<radius:
			result=h
			radius=d
	return result

func cancel():
	held=false
	queued=false
	focus=null
	stand=false
	auto_select=false

func command(enemy:Hound, stationary:bool, direction:Vector2,auto_pick=false):
	if hp<=0 or reaction.locked(): return
	g.release_click()
	g.route.clear()
	focus=enemy
	queued=true
	held=true
	stand=stationary
	aim=direction
	auto_select=auto_pick
	repath=0.

func click(pixel:Vector2) -> bool:
	var enemy=pick(pixel)
	var stationary=Input.is_key_pressed(KEY_SHIFT)
	if not enemy and not stationary: return false
	command(enemy,stationary,g.pos.direction_to(g.target(pixel)))
	return true

func attack_button():
	command(nearest(10.),false,forward(),true)

func forward() -> Vector2:
	return Vector2(sin(g.actor.rotation.y),cos(g.actor.rotation.y))

func displayed_target() -> Hound:
	if victim and swing>=0.: return victim
	if focus and (queued or held): return focus
	if hover and hover.hp>0: return hover
	if display_time>0.: return last_target
	return null

func miss(at:Vector2,player:bool):
	bursts.append([at,0,0.,player])

func roll(chance:float) -> bool:
	return chance>=1. or (chance>0. and rng.randf()<chance)

func begin_cast(seconds:float,callback:Callable) -> bool:
	if hp<=0 or swing>=0. or not reaction.cast(seconds,callback): return false
	g.hud.reset()
	return true

func wound(amount:int):
	if amount<=0 or hp<=0: return
	hp=maxi(0,hp-amount)
	g.actor.hit_side=not g.actor.hit_side
	reaction.interrupt()
	swing=-1.
	victim=null
	queued=false
	g.route.clear()
	g.release_click()
	bursts.append([g.pos,amount,0.,true])
	if hp==0:
		cancel()
		g.hud.reset()
		swing=-1.
		down=1.6

func strike():
	var h=victim
	if not h:
		# Ground strikes select at most one enemy within the forward arc.
		var best=REACH
		for candidate in pack:
			var gap:Vector2=candidate.pos-g.pos
			if candidate.hp>0 and gap.length()<=best and gap.normalized().dot(forward())>.52 and g.nav.clear(g.pos,candidate.pos):
				h=candidate
				best=gap.length()
	if not h or h.hp<=0: return
	var diff:Vector2=h.pos-g.pos
	if diff.length()>REACH or diff.normalized().dot(forward())<.52 or not g.nav.clear(g.pos,h.pos): return
	last_target=h
	display_time=1.1
	if not roll(punch_accuracy):
		miss(h.pos,false)
		return
	h.hurt(12)
	bursts.append([h.pos,12,0.,false])

func tick(dt:float,manual:Vector2) -> bool:
	for i in range(bursts.size()-1,-1,-1):
		bursts[i][2]+=dt
		if bursts[i][2]>.59: bursts.remove_at(i)
	display_time=maxf(0.,display_time-dt)
	reaction.tick(dt)
	for h in pack: h.tick(dt,self)
	if hp==0:
		down-=dt
		if down<=0.:
			hp=LIFE
			g.pos=Vector2.ZERO
			g.actor.rotation.y=0.
			cancel()
		return true
	if reaction.locked(): return true
	if g.pos.y<23. and hp<LIFE: hp=LIFE
	# Carry the unused fraction of a simulation step into a chained attack.
	var start_time=dt
	if swing>=0.:
		var previous=swing
		swing+=dt
		if previous<IMPACT and swing>=IMPACT: strike()
		if swing<PERIOD-.000001: return true
		start_time=maxf(0.,swing-PERIOD)
		swing=-1.
		victim=null
	if not manual.is_zero_approx() and not held:
		cancel()
		return false
	if not queued and not held:
		focus=null
		return false
	if focus and focus.hp<=0:
		focus=null
		if not auto_select:
			cancel()
			g.route.clear()
			return false
	if auto_select and not focus: focus=nearest(10.)
	var heading=aim
	if focus:
		heading=g.pos.direction_to(focus.pos)
		if not stand and (g.pos.distance_to(focus.pos)>APPROACH or not g.nav.clear(g.pos,focus.pos)):
			repath-=dt
			if repath<=0. or g.route.is_empty():
				g.route=g.nav.path(g.pos,focus.pos)
				repath=.13
			if g.route.is_empty(): cancel()
			return false
	if not heading.is_zero_approx():
		var angle=atan2(heading.x,heading.y)
		g.actor.rotation.y=rotate_toward(g.actor.rotation.y,angle,dt*deg_to_rad(1440))
		if absf(angle_difference(g.actor.rotation.y,angle))>.02: return true
	g.route.clear()
	queued=false
	victim=focus
	swing=start_time
	lead=-lead
	return true

func pose():
	if hp==0:
		g.actor.fall(1.6-down)
		return
	if reaction.remaining>0.:
		g.actor.flinch(reaction.DURATION-reaction.remaining)
	elif swing>=0.:
		g.actor.punch(swing,lead)

func render():
	fighter_material.set_shader_parameter("flash",reaction.recoil()*.31)
	var selected=displayed_target()
	var shadows=PackedVector4Array()
	for h in pack:
		h.pose()
		shadows.append(Vector4(h.pos.x,h.pos.y,1. if h.hp>0 else .4,1. if h.hp>0 and h==selected else 0.))
	g.surfaces[0].set_shader_parameter("beasts",shadows)
