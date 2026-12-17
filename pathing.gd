extends RefCounted
const LIMIT := 21.85
const CELL := .25
var grid := AStarGrid2D.new()
var zones := {}
var obstacles := []

func _init():
	grid.region=Rect2i(-87,-87,175,175)
	grid.cell_size=Vector2.ONE*CELL
	grid.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	for row in JSON.parse_string(FileAccess.get_file_as_string("res://art/walls.json")):
		var center=Vector2(row[0],-row[1])
		var half=Vector2(row[2],row[3])*.5+Vector2.ONE*.32
		var local=Transform2D(-row[4],center).affine_inverse()
		obstacles.append([local,half])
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

func open(p:Vector2) -> bool:
	if maxf(abs(p.x),abs(p.y))>LIMIT: return false
	for id in zones.get(Vector2i((p/CELL).round()),[]):
		var wall=obstacles[id]
		var d:Vector2 = (wall[0]*p).abs()-wall[1]
		if maxf(d.x,d.y)<0: return false
	return true

func clear(a:Vector2,b:Vector2) -> bool:
	var n=maxi(1,ceili(a.distance_to(b)/.092))
	for i in range(1,n+1):
		if not open(a.lerp(b,float(i)/n)): return false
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
	var goal=end.clampf(-21.74,21.74)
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
