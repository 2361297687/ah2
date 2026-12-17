extends SceneTree
func _initialize(): call_deferred("run")

func run():
	var g=load("res://town.tscn").instantiate()
	root.add_child(g)
	g.set_process(false)
	await process_frame
	var h=g.hud
	assert(g.fires.size()==18)
	var size=root.get_visible_rect().size
	var anchor=g.cam.unproject_position(g.actor.position)/size
	assert(anchor.distance_to(Vector2(.5,.49))<.001)
	var top=g.cam.unproject_position(Vector3.UP*1.92)/size
	assert(abs(anchor.y-top.y-.1)<.002)
	# Rotated instances share meshes but must fade at their own world positions.
	var buildings=[]
	var models={}
	for ob in g.occluders:
		if ob[0].name.begins_with("Hall"):
			buildings.append(ob)
			models[ob[0].mesh]=true
			assert(ob[1].distance_to(ob[0].global_transform*ob[0].get_aabb().get_center())<.01)
	assert(buildings.size()==11 and models.size()==3)
	var hall=buildings[0]
	g.pos=Vector2(hall[1].x,hall[1].z-7.)
	g.set_view()
	assert(hall[0].material_override==g.surfaces[2])
	g.pos=Vector2.ZERO
	g.set_view()
	assert(hall[0].material_override==g.surfaces[1])
	for fps in [30,60,120]:
		g.pos=Vector2.ZERO
		g.set_view()
		h.handle(0,h.stick()+Vector2(72,0),true,false)
		for i in fps: g._process(1./fps)
		assert(abs(g.pos.x-5.5)<.005 and g.actor.mode==2)
		assert((g.cam.unproject_position(g.actor.position)/size).distance_to(anchor)<.001)
		h.handle(0,h.stick(),false,false)
		var p=g.pos
		g._process(.05)
		assert(g.pos==p and g.actor.mode==0)
		print("Run, release, camera at ",fps," FPS passed")
	g.pos=Vector2.ZERO
	g.set_view()
	h.handle(0,h.stick()+Vector2(28,0),true,false)
	for i in 60: g._process(1./60)
	assert(abs(g.pos.x-2.5)<.005 and g.actor.mode==1)
	h.handle(0,h.stick(),false,false)
	var goal=Vector2(-7.5,-2.0)
	var pixel=g.cam.unproject_position(Vector3(goal.x,0,goal.y))
	h.handle(100,pixel,true,false)
	h.handle(100,pixel,false,false)
	print(g.route)
	assert(g.route.size()>1)
	for i in 300:
		g._process(1./60)
		assert(g.nav.open(g.pos))
	assert(g.pos.distance_to(goal)<.22)
	g.pos=Vector2.ZERO
	g.set_view()
	pixel=g.cam.unproject_position(Vector3(0,0,3))
	h.handle(100,pixel,true,false)
	for i in 60: g._process(1./60)
	h.handle(100,pixel,false,false)
	assert(abs(g.pos.y-5.5)<.005)
	assert(g.route.is_empty())
	assert(not g.nav.open(Vector2(-3.67,-1.87)))
	assert(not g.nav.open(Vector2(-10,-10)))
	print("PASS: walk, click routing, press-and-hold, exclusion zones")
	quit()
