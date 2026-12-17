extends SceneTree

func _initialize():
	call_deferred("run")

func run():
	var g = load("res://village.tscn").instantiate()
	root.add_child(g)
	g.set_physics_process(false)
	g.set_process(false)
	await process_frame
	assert(g.near==0)
	assert(g.free_at(g.pos))
	var j = g.hud.joy()
	g.hud.pointer(0,j+Vector2(-72,0),true,false)
	for k in 60: g._physics_process(1.0/60)
	assert(g.pos.x < -2 and g.pos.x > -2.6, "Fountain blocking")
	g.hud.pointer(0,j,false,false)
	for i in [1,0,2]:
		g._follow(1)
		g.hud.pointer(0,g.project(g.people[i+1].position),true,false)
		g.hud.pointer(0,Vector2.ZERO,false,false)
		for step in 600:
			g._physics_process(1.0/60)
			assert(g.free_at(g.pos))
			if g.talking>=0: break
		print("NPC ",i," at ",g.pos," conversation ",g.talking)
		assert(g.talking==i)
		g.hud.pointer(1,g.hud.action(),true,false)
		assert(g.page==1)
		g.hud.pointer(1,g.hud.action(),true,false)
		assert(g.talking==-1)
	assert(g.visited.size()==3)
	print("PASS")
	quit()
