extends SceneTree
## Validate the data Godot actually samples, including the vertex texture.
var a
var rest: PackedVector3Array
var pixels: PackedByteArray
var feet := [[],[]]
var hands := [[],[]]

func _initialize(): call_deferred("run")

func bounds(node):
	var vertices=node.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var box=AABB(node.global_transform*vertices[0],Vector3.ZERO)
	for v in vertices: box=box.expand(node.global_transform*v)
	return box

func coord(vertex:int,frame:int,axis:int) -> float:
	var offset:int = 4*(vertex*a.KEYS+frame)+axis
	var low:int = offset+4*rest.size()*a.KEYS
	return (pixels[offset]*256+pixels[low])*4./65535.-2.

func check_stance():
	# The hands sit slightly behind the hips. Check both sides in model space.
	for side in 2:
		var hand := Vector3.ZERO
		for v in hands[side]: hand+=rest[v]
		hand/=hands[side].size()
		assert(absf(absf(hand.x)-.30)<.015 and hand.z>-.04 and hand.z<-.01)
		var foot_x := 0.
		for v in feet[side]: foot_x+=rest[v].x
		foot_x/=feet[side].size()
		assert(absf(absf(foot_x)-.17)<.02)
	print("PASS: relaxed arms and foot spacing")

func check_gait(start:int,count:int):
	var lift := 0.
	var in_air := PackedByteArray()
	in_air.resize(count)
	in_air.fill(1)
	for side in 2:
		var planted := 0
		for frame in count:
			var y := INF
			for v in feet[side]:
				y=minf(y,coord(v,start+frame,1))
			assert(y>=-.005)
			if y<.002:
				planted+=1
				in_air[frame]=0
			lift=maxf(lift,y)
		if start==a.RUN:
			assert(planted==11)
		else:
			assert(planted>=count*.5 and planted<=count*.67)
	if start==a.RUN:
		# Two separate flights per loop, one before each touchdown.
		var half := count >> 1
		assert(in_air.slice(0,half)==in_air.slice(half,count))
		assert(in_air.count(1)==10 and in_air[0]==0 and in_air[count-1]==1)
	else:
		assert(not in_air.has(1))
	return lift

func check_run():
	# Check the actual cuff vertices near both knees, including the loop seam.
	for v in rest.size():
		if absf(rest[v].y-.32)>.02 or absf(rest[v].x)<.085: continue
		for i in a.RUN_SAMPLES:
			var frame: int = a.RUN+i
			var next: int = a.RUN+(i+1)%a.RUN_SAMPLES
			var d := Vector3.ZERO
			for axis in 3: d[axis]=coord(v,next,axis)-coord(v,frame,axis)
			assert(d.length()<.105)
	for side in 2:
		var contact: int = a.RUN+side*(a.RUN_SAMPLES >> 1)
		var swing := [0.,0.]
		for hand in 2:
			for v in hands[hand]: swing[hand]+=coord(v,contact,2)
			swing[hand]/=hands[hand].size()
		# When the opposite leg lands, this fist should be forward.
		assert(swing[side]>.30 and swing[1-side]<-.10)
	print("PASS: run flight, knee continuity and opposite arm swing")

func check_profile():
	# Project the near eye at 0, 45 and 90 degrees using the close-up pose.
	# The face is authored at 463 reference pixels per model unit.
	a.detail=1.
	a.animate(0.,0.)
	var mesh=a.head.mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array=mesh[Mesh.ARRAY_VERTEX]
	var tags: PackedVector2Array=mesh[Mesh.ARRAY_TEX_UV]
	var colors: PackedColorArray=mesh[Mesh.ARRAY_COLOR]
	var eyes=[AABB(),AABB()]
	var tip := -INF
	var bridge := -INF
	var below := -INF
	var chin := -INF
	for i in vertices.size():
		var v := vertices[i]*463.
		var row := 256.-v.y
		if tags[i].x==1. and absf(v.x)<2.5 and v.z>0.:
			if row>=380 and row<=395: bridge=maxf(bridge,v.z)
			if row>=407 and row<=414: tip=maxf(tip,v.z)
			if row>=421 and row<=427: below=maxf(below,v.z)
			if row>=468: chin=maxf(chin,v.z)
		# Only the white of the open eye and its inset highlights.
		if tags[i].x!=3. or colors[i].b<.33 or absf(colors[i].r-colors[i].b)>.08: continue
		var side := int(v.x>0.)
		var p: Vector3=a.head.basis*v
		var projections := Vector3(p.x,(signf(v.x)*p.x-p.z)/sqrt(2.),p.z)
		if eyes[side]==AABB(): eyes[side]=AABB(projections,Vector3.ZERO)
		eyes[side]=eyes[side].expand(projections)
	for side in 2:
		var widths: Vector3=eyes[side].size
		assert(absf(widths.x-[84.,89.][side])<2.)
		assert(widths.y>widths.x*.98 and widths.y<widths.x*1.09)
		assert(widths.z>widths.x*.44 and widths.z<widths.x*.58)
		assert(absf(widths.z-44.)<3.)
		print("PASS: eye widths at 0, 45 and 90 degrees ",widths)
	assert(bridge>0. and below>0. and chin>0.)
	assert(tip>maxf(bridge,below)+1. and tip<minf(bridge,below)+5.)
	assert(below-chin>52. and below-chin<64.)
	a.detail=0.
	a.animate(0.,0.)
	print("PASS: bridge, nose tip and chin profile")

func run():
	var g=load("res://town.tscn").instantiate()
	root.add_child(g)
	g.set_process(false)
	a=g.actor
	var box=bounds(a.body).merge(bounds(a.head))
	assert(a.rig.scale.is_equal_approx(Vector3.ONE*a.MODEL_SCALE))
	assert(absf(box.size.x/box.size.y-461./926.)<.009)
	assert(absf(box.size.y-1.586)<.003)
	assert(absf(box.position.y-a.FLOOR)<.001)
	var head = bounds(a.head)
	assert(absf(head.size.y/box.size.y-431./926.)<.03)
	assert(absf(head.size.z/head.size.x-1.01)<.02)
	assert(absf(head.size.z/head.size.y-1.06)<.025)
	print("PASS: uniform scale, reference silhouette, standing size ",box.size)
	check_profile()
	rest=a.body.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	pixels=a.atlas.get_image().get_data()
	for v in rest.size():
		var p=rest[v]
		var side=int(p.x>0.)
		if p.y<.1: feet[side].append(v)
		if absf(p.x)>.23 and p.y>.46 and p.y<.67: hands[side].append(v)
		for axis in 3:
			assert(absf(p[axis]-coord(v,0,axis))<.0001)
	check_stance()
	var walk=check_gait(a.WALK,24)
	var run_lift=check_gait(a.RUN,a.RUN_SAMPLES)
	assert(run_lift>walk*1.9 and run_lift<walk*2.1)
	check_run()
	print("PASS: planted feet and swing heights ",walk," / ",run_lift)
	for i in 2:
		a.animate(0.,.016)
		a.punch(g.combat.IMPACT,1 if i==1 else -1)
		var frames=a.paint.get_shader_parameter("frames")
		var key=int(frames.z)
		assert(key==a.PUNCH+(13 if i==1 else 29))
		var reach=[0.,0.]
		for hand in 2:
			for v in hands[hand]:
				reach[hand]=maxf(reach[hand],coord(v,key,2))
		assert(reach[i]*a.MODEL_SCALE>bounds(a.head).end.z+.02)
		assert(reach[i]>reach[1-i]+.3)
	print("PASS: alternating strikes at impact")
	for side in [false,true]:
		a.hit_side=side
		a.flinch(.032)
		assert(a.head.position.z<-.25 and a.paint.get_shader_parameter("blink"))
		a.flinch(.159)
		assert(absf(a.head.position.z)<.01 and not a.paint.get_shader_parameter("blink"))
	for frame in 48:
		a.animate(0.,1./60.)
		a.fall(frame/60.)
		assert(bounds(a.head).position.y>=0.)
	assert(bounds(a.head).position.y<.03)
	a.animate(0.,1./60.)
	assert(a.rig.rotation.is_zero_approx())
	print("PASS: flinch, fall, ground clearance and recovery")
	quit()
