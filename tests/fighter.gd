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
	# Version 6, measured from the same camera before changing the rig.
	print("Fighter size ",box.size," sole ",box.position.y)
	assert(absf(box.size.y-1.866843)<.002)
	assert(absf(box.size.x-.796625)<.002)
	assert(absf(box.position.y-.02)<.001)
	var head=bounds(a.rig.get_node("Chest/Head"))
	assert(head.size.y/box.size.y>.40 and head.size.y/box.size.y<.5)
	for side in [-1,1]:
		a.animate(0.,.016)
		a.punch(g.combat.IMPACT,side)
		var s="L" if side==1 else "R"
		var hand=bounds(a.rig.get_node("Chest/Shoulder"+s+"/Fist"+s))
		assert(hand.end.z>.53 and hand.end.z>bounds(a.rig.get_node("Chest/Head")).end.z)
	print("PASS: original standing size, sole height and both fists clear the head at impact")
	quit()
