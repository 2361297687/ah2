extends RefCounted
## Commands pick a target once. Only the hit frame can apply sword damage.
const Hound=preload("res://hound.gd")
const WINDUP=.12
const IMPACT=.22
const FOLLOW=.30
const PERIOD=.48
const REACH=1.84
const LIFE=86
var g
var mail: ShaderMaterial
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
var pain := 0.
var down := 0.
var bursts: Array=[]
var ribbon := ImmediateMesh.new()
var samples: Array=[]

func setup(world,armor):
	g=world
	mail=armor
	for spawn in [Vector2(-2,31),Vector2(4,35),Vector2(-5,40),Vector2(2,42)]:
		var h=Hound.new()
		g.add_child(h)
		h.setup(spawn,g.material(3))
		pack.append(h)
	var effect=MeshInstance3D.new()
	effect.mesh=ribbon
	var ink=StandardMaterial3D.new()
	ink.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	ink.vertex_color_use_as_albedo=true
	ink.cull_mode=BaseMaterial3D.CULL_DISABLED
	effect.material_override=ink
	g.add_child(effect)
	render()

func pick(pixel:Vector2) -> Hound:
	var best=45. if g.hud.mobile else 33.
	var result:Hound
	for h in pack:
		if h.hp<=0: continue
		var p=g.cam.unproject_position(h.position+Vector3.UP*.69)
		var d=(pixel-p).length()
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
	if hp<=0: return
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

func wound(amount:int):
	hp=maxi(0,hp-amount)
	pain=.21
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
	h.hurt(12)
	bursts.append([h.pos,12,0.,false])

func tick(dt:float,manual:Vector2) -> bool:
	for i in range(bursts.size()-1,-1,-1):
		bursts[i][2]+=dt
		if bursts[i][2]>.59: bursts.remove_at(i)
	pain=maxf(0.,pain-dt)
	for h in pack: h.tick(dt,self)
	if hp==0:
		down-=dt
		if down<=0.:
			hp=LIFE
			g.pos=Vector2.ZERO
			g.actor.rotation.y=0.
			cancel()
		return true
	if g.pos.y<23. and hp<LIFE and pain<=0.: hp=LIFE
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
		if not stand and (g.pos.distance_to(focus.pos)>1.67 or not g.nav.clear(g.pos,focus.pos)):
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
	samples.clear()
	return true

func pose():
	if hp==0:
		g.actor.rig.rotation.z=1.46*smoothstep(0.,.46,1.6-down)
		return
	g.actor.rig.rotation.z=0.
	if swing<0.: return
	var load_up=smoothstep(0.,WINDUP,swing)
	var slash=smoothstep(WINDUP,FOLLOW,swing)
	var weight=load_up*(1.-smoothstep(FOLLOW,PERIOD,swing))
	var chest=g.actor.rig.get_node("Chest")
	var sword=chest.get_node("ShoulderL")
	var glove=sword.get_node("GloveL")
	chest.rotation.y+=lerpf(-.64,.79,slash)*weight
	chest.rotation.x+=lerpf(-.13,.35,slash)*weight
	sword.rotation.x=lerpf(sword.rotation.x,-1.04+.41*slash,weight)
	sword.rotation.z+=(-.45+.85*slash)*weight
	# Glove pitch counter-rotates the upper arm so the blade points forward at impact.
	glove.rotation.x=lerpf(glove.rotation.x,-.22+1.69*slash,weight)
	chest.get_node("ShoulderR").rotation.x-=.4*weight
	if swing>=WINDUP and swing<=FOLLOW:
		samples.append([glove.to_global(Vector3(-.049,-.319,.23)),glove.to_global(Vector3(-.049,-.319,1.217)),swing])

func render():
	mail.set_shader_parameter("flash",pain*1.86)
	var shadows=PackedVector4Array()
	for h in pack:
		h.pose()
		shadows.append(Vector4(h.pos.x,h.pos.y,1. if h.hp>0 else .4,1. if h.hp>0 and (h==focus or h==hover) else 0.))
	g.surfaces[0].set_shader_parameter("beasts",shadows)
	ribbon.clear_surfaces()
	while not samples.is_empty() and (swing<0. or swing-samples[0][2]>.095): samples.pop_front()
	if samples.size()<2: return
	ribbon.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for row in samples:
		var opacity=1.-(swing-row[2])/.095
		ribbon.surface_set_color(Color(1.,.49,.14,.03*opacity))
		ribbon.surface_add_vertex(row[0])
		ribbon.surface_set_color(Color(1.,.88,.57,.85*opacity))
		ribbon.surface_add_vertex(row[1])
	ribbon.surface_end()
