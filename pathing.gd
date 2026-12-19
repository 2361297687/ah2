extends RefCounted
const LIMIT := 21.85
const CELL := .25
var grid := AStarGrid2D.new()
var zones := {}
var obstacles := []

func _init():
	grid.region=Rect2i(-87,-87,175,264)
	grid.cell_size=Vector2.ONE*CELL
	grid.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	for y in range(88,177):
		for x in range(-87,88):
			if not inside(Vector2(x,y)*CELL): grid.set_point_solid(Vector2i(x,y))
	for row in JSON.parse_string(FileAccess.get_file_as_string("res://art/walls.json")):
		var center=Vector2(row[0],-row[1])
		var half=Vector2(row[2],row[3])*.5+Vector2.ONE*.32
		var local=Transform2D(-row[4],center).affine_inverse()
		var bounds=AABB(Vector3(-half.x,-half.y,-1.),Vector3(half.x*2.,half.y*2.,2.))
		obstacles.append([local,half,bounds])
		var span=ceili((half.length()+.25)/CELL)
		for a in range(-span,span+1):
			for b in range(-span,span+1):
				var cell=Vector2i((center/CELL).round())+Vector2i(a,b)
				if not grid.is_in_boundsv(cell): continue
				var p=Vector2(cell)*CELL
				var delta: Vector2=(local*p).abs()-half
				if maxf(delta.x,delta.y)<.16: grid.set_point_solid(cell)
				if maxf(delta.x,delta.y)<.25:
					if not zones.has(cell): zones[cell]=[]
					zones[cell].append(obstacles.size()-1)

func inside(p:Vector2) -> bool:
	if p.y<=LIMIT: return abs(p.x)<=LIMIT and p.y>=-LIMIT
	if p.y<25.75: return abs(p.x)<=2.74
	return abs(p.x)<=11.75 and p.y<=44.

func open(p:Vector2) -> bool:
	if not inside(p): return false
	for id in zones.get(Vector2i((p/CELL).round()),[]):
		var wall=obstacles[id]
		var d:Vector2 = (wall[0]*p).abs()-wall[1]
		if maxf(d.x,d.y)<0: return false
	return true

func clear(a:Vector2,b:Vector2) -> bool:
	# Fixed-distance samples can miss the corner of a planter or a bridge post.
	# Test each segment in the same local box used by open(), including rotation.
	if not inside(a) or not inside(b): return false
	if maxf(a.y,b.y)>LIMIT and minf(a.y,b.y)<25.75:
		for y in [LIMIT,25.75]:
			if (a.y-y)*(b.y-y)<=0. and a.y!=b.y:
				if absf(lerpf(a.x,b.x,(y-a.y)/(b.y-a.y)))>2.74: return false
	for wall in obstacles:
		var u: Vector2=wall[0]*a
		var v: Vector2=wall[0]*b
		var box: AABB=wall[2]
		if box.intersects_segment(Vector3(u.x,u.y,0.),Vector3(v.x,v.y,0.))!=null: return false
	return true

func nearest(p:Vector2) -> Vector2i:
	var c=Vector2i((p/CELL).round())
	for r in 27:
		var best=INF
		var result=c
		for x in range(-r,r+1):
			for y in range(-r,r+1):
				if maxi(abs(x),abs(y))!=r: continue
				var key=c+Vector2i(x,y)
				if not grid.is_in_boundsv(key) or grid.is_point_solid(key): continue
				var d=p.distance_squared_to(Vector2(key)*CELL)
				if d<best:
					best=d
					result=key
		if best<INF: return result
	return c

func path(p:Vector2,end:Vector2) -> PackedVector2Array:
	var goal=end.clamp(Vector2(-21.74,-21.74),Vector2(21.74,44.))
	if goal.y>LIMIT:
		if goal.y<25.75 and absf(goal.x)>2.74:
			goal.y=21.74 if p.y<23. else 25.75
		if goal.y>=25.75: goal.x=clampf(goal.x,-11.75,11.75)
	if clear(p,goal): return PackedVector2Array([goal])
	var nodes=grid.get_point_path(nearest(p),nearest(goal))
	var result=PackedVector2Array()
	var i=0
	while i<nodes.size():
		var j=nodes.size()-1
		while j>i and not clear(p,nodes[j]): j-=1
		if not clear(p,nodes[j]): break
		p=nodes[j]
		result.append(p)
		i=j+1
	return result
