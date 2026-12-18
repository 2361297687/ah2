extends SceneTree
## Exercise the real input path, camera projection and player mesh at both limits.
var g

func _initialize(): call_deferred("run")

func wheel(button:MouseButton,factor:=1.,pressed:=true):
	var event := InputEventMouseButton.new()
	event.button_index=button
	event.factor=factor
	event.pressed=pressed
	event.position=root.get_visible_rect().size*.5
	root.push_input(event,true)

func settle():
	for i in 6: g._process(.1)

func check_portrait():
	# Match the elevation correction in fighter.gdshader. Its depth offset
	# is parallel to the view axis, so it does not affect these bounds.
	var low := INF
	var high := -INF
	var pitch := deg_to_rad(5.84)
	for part in [g.actor.head,g.actor.body]:
		var points=part.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for p in points:
			var v: Vector3 = part.global_transform*p-g.actor.position
			var h := v.y*cos(pitch)-v.z*sin(pitch)
			low=minf(low,h)
			high=maxf(high,h)
	var feet: float=g.cam.unproject_position(g.actor.position).y/root.get_visible_rect().size.y
	assert(absf((high-low)/g.cam.size-.92)<.01)
	assert(absf(feet-high/g.cam.size-.04)<.012)
	assert(absf(feet-low/g.cam.size-.96)<.012)

func run():
	g=load("res://town.tscn").instantiate()
	root.add_child(g)
	g.set_process(false)
	await process_frame
	var cam=g.cam
	var h=g.hud
	h.mobile=false
	var start=cam.transform
	var guide=h.guide()
	var hero=g.actor
	wheel(MOUSE_BUTTON_WHEEL_DOWN)
	settle()
	assert(is_equal_approx(cam.size,16.7) and cam.transform.is_equal_approx(start))
	wheel(MOUSE_BUTTON_WHEEL_UP,.5)
	wheel(MOUSE_BUTTON_WHEEL_UP,.5,false)
	assert(g.zoom_target==.5)
	g._process(1./60.)
	var first=cam.size
	settle()
	assert(first<16.7 and first>cam.size)
	wheel(MOUSE_BUTTON_WHEEL_UP,40.)
	assert(g.zoom_target==1.5)
	for i in 15: wheel(MOUSE_BUTTON_WHEEL_UP)
	settle()
	assert(is_equal_approx(cam.size,g.PORTRAIT_HEIGHT))
	assert(h.close_up and h.guide().x<guide.x)
	assert(g.actor==hero and g.pos==Vector2.ZERO and g.route.is_empty() and not g.pressed)
	assert(g.combat.swing<0. and not g.combat.held)
	check_portrait()
	print("PASS: wheel limits, fractional input, full portrait and HUD clearance")
	var goal=Vector2(1.,-.5)
	var pixel=cam.unproject_position(Vector3(goal.x,0,goal.y))
	assert(g.target(pixel).distance_to(goal)<.001)
	h.handle(100,pixel,true,false)
	h.handle(100,pixel,false,false)
	settle()
	assert(g.pos.distance_to(goal)<.02 and is_equal_approx(cam.size,g.PORTRAIT_HEIGHT))
	var anchor=cam.unproject_position(hero.position)
	h.handle(0,h.stick()+Vector2(72,0),true,false)
	g._process(.1)
	h.handle(0,h.stick(),false,false)
	assert(g.actor.mode==2 and cam.unproject_position(hero.position).distance_to(anchor)<.001)
	# Holding the bottom edge must still allow running toward the camera.
	var before=g.pos
	var edge=Vector2(h.size.x*.5,h.size.y-8)
	h.handle(100,edge,true,false)
	for i in 30: g._process(1./60.)
	h.handle(100,edge,false,false)
	assert(g.pos.y-before.y>1.)
	for i in 15: wheel(MOUSE_BUTTON_WHEEL_DOWN)
	settle()
	assert(is_equal_approx(cam.size,16.7) and h.guide()==guide and not h.close_up)
	assert((cam.position-hero.position).distance_to(start.origin)<.001)
	assert(cam.basis.is_equal_approx(start.basis))
	print("PASS: close-up navigation, running, follow and restoration of the original view")
	quit()
