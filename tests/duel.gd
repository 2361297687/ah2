extends SceneTree
var g
var c
var dog
var released := 0

func _initialize(): call_deferred("run")

func advance(frames):
	for i in frames: g.step(1./60.)

func release():
	released+=1

func punch():
	c.command(dog,true,Vector2.DOWN)
	c.held=false

func run():
	g=load("res://town.tscn").instantiate()
	root.add_child(g)
	g.set_process(false)
	await process_frame
	c=g.combat
	dog=c.pack[0]
	for i in 540:
		var before=dog.pos
		var yaw=dog.rotation.y
		advance(1)
		assert(absf(angle_difference(yaw,dog.rotation.y))<=3.101/60.)
		if i>120: assert(dog.pos.distance_to(before)>.003)
	assert(not dog.engaged)
	print("PASS: continuous patrol across a full circuit, bounded angular velocity")
	g.pos=Vector2(0,30)
	dog.pos=Vector2(0,31.35)
	dog.rotation.y=PI
	dog.transition(dog.State.PURSUE)
	dog.cooldown=10.
	g.set_view()
	c.render()
	var other=c.pack[1]
	c.hover=c.pick(g.cam.unproject_position(other.position+Vector3.UP*.8))
	assert(c.displayed_target()==other)
	c.punch_accuracy=0.
	c.bite_accuracy=0.
	punch()
	advance(6)
	assert(c.displayed_target()==dog)
	dog.bite=.35
	advance(1)
	assert(c.hp==c.LIFE and c.swing>0. and not c.reaction.locked())
	advance(8)
	assert(dog.hp==dog.LIFE and dog.bite>0. and not dog.reaction.locked())
	assert(c.bursts.size()==2 and c.bursts[0][1]==0 and c.bursts[1][1]==0)
	advance(18)
	assert(c.displayed_target()==other)
	c.hover=null
	c.punch_accuracy=1.
	c.bite_accuracy=1.
	punch()
	advance(8)
	dog.bite=.01
	advance(6)
	assert(dog.bite<0. and dog.hp==24 and other.hp==36)
	assert(c.displayed_target()==dog and c.displayed_target().hp==24)
	advance(6)
	dog.hurt(1)
	advance(6)
	assert(dog.reaction.locked() and dog.pos==Vector2(0,31.35))
	advance(6)
	assert(not dog.reaction.locked())
	print("PASS: misses preserve actions and HP, selected target damage and bite interruption")

	punch()
	advance(5)
	dog.bite=.35
	advance(1)
	assert(c.hp==79 and c.swing<0. and c.reaction.locked())
	assert(g.actor.rig.get_node("Chest").rotation.x<-.1)
	g.analog=Vector2.RIGHT
	advance(6)
	c.wound(7)
	punch()
	g.go_to(Vector2(1,30))
	assert(not c.queued and g.route.is_empty() and not c.begin_cast(.1,release))
	advance(6)
	assert(g.pos==Vector2(0,30) and c.hp==72 and c.reaction.locked())
	assert(dog.hp==23 and c.swing<0.)
	advance(6)
	assert(g.pos.x>0. and not c.reaction.locked())
	g.analog=Vector2.ZERO
	advance(16)
	assert(c.begin_cast(.2,release) and dog.begin_cast(.2,release))
	advance(7)
	c.wound(1)
	dog.hurt(1)
	advance(15)
	assert(released==0)
	assert(c.begin_cast(.1,release) and dog.begin_cast(.1,release))
	advance(10)
	assert(released==2)
	print("PASS: repeated flinches, input lockout, interrupted punch and casts, recovery")

	for enemy in c.pack.slice(1): enemy.hurt(100)
	g.pos=Vector2(-2,42)
	var start=dog.pos.distance_to(g.pos)
	assert(start>dog.NOTICE)
	advance(60)
	assert(dog.engaged and dog.pos.distance_to(g.pos)<start-1.)
	dog.bite=.35
	g.pos=Vector2(10,43)
	advance(1)
	assert(dog.state==dog.State.RETURN and dog.bite<0.)
	advance(300)
	assert(dog.pos==dog.home and dog.state==dog.State.REST)
	g.pos=dog.home+Vector2(0,-2)
	advance(1)
	assert(dog.engaged)
	g.pos=Vector2(0,25)
	advance(1)
	assert(not dog.engaged)
	print("PASS: persistent chase, leash, return home, reacquisition and village boundary")
	quit()
