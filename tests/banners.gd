extends SceneTree
## Check UV wind weights on the exported meshes, including every rotated house.
func _initialize():
	var town=load("res://art/town.glb").instantiate()
	var count=0
	var freestanding=0
	var clearance=INF
	var height=INF
	for obj in town.find_children("*","MeshInstance3D"):
		var arrays=obj.mesh.surface_get_arrays(0)
		var uv=arrays[Mesh.ARRAY_TEX_UV]
		if uv==null: continue
		var vertices=arrays[Mesh.ARRAY_VERTEX]
		var cloth=0
		var top=0
		var hem=0
		for i in uv.size():
			if uv[i].x<1.5: continue
			var t=uv[i].y
			assert(t>=-.001 and t<=1.001)
			cloth+=1
			if t<.001: top+=1
			if t>.999: hem+=1
			if obj.name.begins_with("Shrine"):
				# As in the shader, the strongest inward wave is 0.03*t.
				# Transform feedback to the pedestal frame (front is local +Z).
				var p=Vector3(vertices[i]).rotated(Vector3.UP,.52)-Vector3(6.64,0,-1.77).rotated(Vector3.UP,.52)
				clearance=minf(clearance,p.z-.03*t-1.014)
				height=minf(height,p.y-.028*t*t-1.272)
				if t<.001: assert(absf(p.y-2.524)<.006)
		if cloth==0: continue
		var triangles=0
		for index in arrays[Mesh.ARRAY_INDEX]:
			if uv[index].x>1.5: triangles+=1
			if uv[index].x>3.5: freestanding+=1
		assert(triangles%(19*6*6)==0 and top>=20 and hem>=20)
		count+=triangles/(19*6*6)
	print("Banners ",count,", free ",freestanding/(19*6*6),", stone clearance ",clearance,", ledge clearance ",height)
	assert(count==19 and freestanding==5*19*6*6)
	assert(clearance>.14 and height>.045 and height<.2)
	town.free()
	print("PASS: banner topology, pinned edge and maximum gust clearance")
	quit()
