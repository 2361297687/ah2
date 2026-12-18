extends SceneTree
## Measure the actual imported model in the starting pose, including hair and toes.
func _initialize(): call_deferred("run")

func bounds(node):
	var vertices=node.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var box=AABB(node.global_transform*vertices[0],Vector3.ZERO)
	for v in vertices: box=box.expand(node.global_transform*v)
	return box

func run():
	var g=load("res://town.tscn").instantiate()
	root.add_child(g)
	g.set_process(false)
	var a=g.actor
	a.animate(0.,.016)
	var box=AABB(Vector3.UP,Vector3.ZERO)
	for part in a.rig.find_children("*","MeshInstance3D",true,false):
		box=box.merge(bounds(part))
	# The reference is 461 by 926 pixels. The root is the only scaled node.
	assert(a.rig.scale.is_equal_approx(Vector3.ONE*a.MODEL_SCALE))
	for part in a.rig.find_children("*","MeshInstance3D",true,false):
		assert(part.scale.is_equal_approx(Vector3.ONE))
	assert(absf(box.size.x/box.size.y-461./926.)<.009)
	assert(absf(box.size.x-.796625)<.002)
	assert(absf(box.position.y-a.FLOOR)<.001)
	var head=bounds(a.head)
	assert(absf(head.size.y/box.size.y-431./926.)<.03)
	print("PASS: uniform scale, reference silhouette, standing size ",box.size)
	for side in [-1,1]:
		a.animate(0.,.016)
		a.punch(g.combat.IMPACT,side)
		var hand=bounds(a.arms[0 if side==1 else 1][2])
		assert(hand.end.z>bounds(a.head).end.z+.04)
		assert(hand.end.z>bounds(a.arms[1 if side==1 else 0][2]).end.z+.2)
	print("PASS: alternating strikes extend in front of the fringe")
	for speed in [2.5,5.5]:
		for frame in 30: a.animate(speed/60.,1./60.)
		var planted=[0,0]
		var lifted=[0,0]
		for frame in 120:
			a.animate(speed/120.,1./120.)
			for i in 2:
				var y=bounds(a.legs[i][2]).position.y
				var phase=fposmod(a.phase+i*.5,1.)
				assert(y>=a.FLOOR-.001)
				if phase<(.406 if speed==2.5 else .204):
					assert(absf(y-a.FLOOR)<.001)
					planted[i]+=1
				if y>.095: lifted[i]+=1
		assert(planted.min()>10 and lifted.min()>5)
		print("PASS: both feet lift and plant at ",speed," m/s")
	for frame in 48:
		a.animate(0.,1./60.)
		a.fall(frame/60.)
		assert(bounds(a.head).position.y>=0.)
	assert(bounds(a.head).position.y<.03)
	a.animate(0.,1./60.)
	assert(a.rig.rotation.is_zero_approx())
	print("PASS: fall, ground clearance and recovery")
	quit()
