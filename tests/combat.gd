extends SceneTree
func _initialize(): call_deferred("run")

func advance(game,seconds,fps=60):
	for i in roundi(seconds*fps): game._process(1./fps)

func run():
	var g=load("res://town.tscn").instantiate()
	root.add_child(g)
	g.set_process(false)
	await process_frame
	var h=g.hud
	h.mobile=true
	var c=g.combat
	c.punch_accuracy=1.
	c.bite_accuracy=1.
	var dog=c.pack[0]
	assert(c.pack.size()==4)
	for enemy in c.pack:
		assert(enemy.home.y>25.75 and g.nav.open(enemy.home))
	assert(not g.nav.open(Vector2(6,24)))
	assert(g.nav.clear(Vector2.ZERO,Vector2(0,27)))
	h.handle(0,h.guide(),true,false)
	h.handle(0,h.guide(),false,false)
	advance(g,4.95)
	assert(g.pos.distance_to(Vector2(0,26.75))<.02)
	# A tap continues to approach after release, then stops after one hit.
	var pixel=g.cam.unproject_position(dog.position+Vector3.UP*.69)
	h.handle(1,pixel,true,false)
	h.handle(1,pixel,false,false)
	assert(c.focus==dog)
	advance(g,1.18)
	assert(g.pos.y>27 and dog.hp==24 and c.swing<0.)
	advance(g,1.47)
	assert(c.hp<c.LIFE and dog.hp==24)
	advance(g,.24)
	var closest=c.nearest(10.)
	h.handle(2,h.attack_pad(),true,false)
	assert(c.focus==closest)
	advance(g,1.45)
	h.handle(2,h.attack_pad(),false,false)
	assert(closest.hp==0 and closest.fallen>0.)
	print("PASS: gate, tap enemy, auto approach, one strike, bite, hold attack and kill")
	g.pos=Vector2(0,21)
	g.set_view()
	advance(g,1.)
	assert(c.hp==c.LIFE)
	for enemy in c.pack: assert(not enemy.engaged and enemy.pos.y>25.)
	# Isolate the hit frame and move the victim out of reach during wind-up.
	for fps in [30,60,120]:
		g.pos=Vector2(0,28)
		dog.pos=Vector2(0,29.45)
		dog.hp=36
		dog.transition(dog.State.PURSUE)
		dog.fallen=0.
		dog.cooldown=4.
		g.actor.rotation.y=0.
		g.set_view()
		c.command(dog,true,Vector2.DOWN)
		c.held=false
		g._process(1./fps)
		advance(g,.18,fps)
		assert(dog.hp==36)
		advance(g,.08,fps)
		assert(dog.hp==24)
		advance(g,.32,fps)
		assert(dog.hp==24)
		c.command(dog,true,Vector2.DOWN)
		c.held=false
		advance(g,.15,fps)
		dog.pos=Vector2(0,32)
		advance(g,.43,fps)
		assert(g.pos==Vector2(0,28) and dog.hp==24)
		print("PASS: stationary hit, miss and damage timing at ",fps," Hz")
	c.wound(86)
	assert(c.hp==0)
	advance(g,1.7)
	assert(g.pos==Vector2.ZERO and c.hp==86)
	print("PASS: safe zone and revival")
	# Mouse and touch both go through the same HUD arbitration.
	h.mobile=false
	var pointer=g.cam.unproject_position(Vector3(5,0,0))
	h.handle(101,pointer,true,false)
	h.handle(101,pointer,false,false)
	advance(g,.29)
	assert(c.stand and c.swing>0. and g.pos==Vector2.ZERO)
	assert(c.forward().dot(Vector2.RIGHT)>.99)
	advance(g,.45)
	h.mobile=true
	h.handle(6,h.stick()+Vector2.LEFT*70,true,false)
	h.handle(7,h.attack_pad(),true,false)
	advance(g,.14)
	assert(c.held and c.swing>0. and g.pos==Vector2.ZERO)
	h.handle(7,h.attack_pad(),false,false)
	advance(g,.55)
	assert(not c.held and g.pos.x<0.)
	h.handle(6,h.stick(),false,false)
	print("PASS: right click and two-finger attack")
	quit()
