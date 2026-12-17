extends Node3D

const HUD = preload("res://hud.gd")
const ACTORS = [
	preload("res://art/hero.glb"), preload("res://art/flora.glb"),
	preload("res://art/milo.glb"), preload("res://art/lulu.glb")
]
const VILLAGERS = [
	["小满", "花匠", Vector2(2.55,-0.86), "早呀，旅人！我是小满。今天的铃兰开了，连风里都是甜的。", "顺着右边的木桥去找露露吧，她收集了好多河面上的星星。"],
	["麦叔", "面包师", Vector2(-7.1,0.8), "刚出炉的蜂蜜面包，要来一块吗？我偷偷加了点橘子皮。", "喷泉那边的小满最爱这一口。记得跟她说，明天也给她留一份！"],
	["露露", "采星人", Vector2(15.3,0.45), "嘘，听见了吗？河水正把昨晚掉下来的星星送回天上。", "沿河往上走，还有一座木桥。过了桥再往回走，就能绕回村里的广场啦！"]
]
const BOUNDS = Rect2(-19,-16,38,30)
const CELL = 0.25
const REACH = 3.15
var camera := Camera3D.new()
var stage := Node3D.new()
var hud := HUD.new()
var tile := AStarGrid2D.new()
var walls: Array[Rect2] = []
var angled := []
var solid := ShaderMaterial.new()
var cutout := ShaderMaterial.new()
var screens: Dictionary = {}
var people: Array[Node3D] = []
var visited := {}
var route := PackedVector2Array()
var stick := Vector2.ZERO
var pos := Vector2.ZERO
var speed := Vector2.ZERO
var talking := -1
var page := 0
var near := -1
var focus := -1
var clock := 0.0
var phase := 0.0
var motes: Array[MeshInstance3D] = []

func _ready():
	stage.rotation.y = PI/4
	add_child(stage)
	stage.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.rotation.x = deg_to_rad(-35)
	camera.current = true
	_frame()
	get_viewport().size_changed.connect(_frame)
	var mat := solid
	mat.shader = preload("res://art/sun.gdshader")
	cutout.shader = mat.shader
	cutout.set_shader_parameter("cutout", true)
	var shadow := ShaderMaterial.new()
	shadow.shader = preload("res://art/shadow.gdshader")
	var world = preload("res://art/village.glb").instantiate()
	stage.add_child(world)
	for obj in world.find_children("*","MeshInstance3D"):
		obj.material_override = mat
		var key = str(obj.name)
		if key in ["Fountain","Flowers"] or key.begins_with("House") or key.begins_with("Tree"):
			var bounds: AABB = obj.get_aabb()
			screens[obj] = [bounds.get_center(),bounds.size]
	for i in ACTORS.size():
		var person = ACTORS[i].instantiate()
		stage.add_child(person)
		people.append(person)
		var shade := MeshInstance3D.new()
		shade.mesh = PlaneMesh.new()
		shade.mesh.size = Vector2(1.88,1.19)
		shade.position = Vector3(0,.026,0)
		shade.material_override = shadow
		stage.add_child(shade)
		shade.name = "Shade%d"%i
		for part in person.find_children("*","MeshInstance3D"):
			part.material_override = mat
		if i:
			person.position = at(VILLAGERS[i-1][2])
			person.rotation.y = [-.54,.53,-.63][i-1]
	_make_map()
	_particles()
	hud.game = self
	var layer := CanvasLayer.new()
	add_child(layer)
	layer.add_child(hud)
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_follow(1)
	update_near()

func _frame():
	var s = get_viewport().get_visible_rect().size
	camera.size = 13.8 * clampf(1.66*s.y/s.x,1,1.3)

func at(p: Vector2) -> Vector3:
	return Vector3(p.x,0,p.y)

func project(p: Vector3) -> Vector2:
	return camera.unproject_position(stage.to_global(p))

func ground(pixel: Vector2) -> Vector2:
	var origin = camera.project_ray_origin(pixel)
	var dir = camera.project_ray_normal(pixel)
	var p = stage.to_local(origin-dir*(origin.y/dir.y))
	return Vector2(p.x,p.z)

func _make_map():
	tile.region = Rect2i(Vector2i(BOUNDS.position/CELL),Vector2i(BOUNDS.size/CELL)+Vector2i.ONE)
	tile.cell_size = Vector2.ONE*CELL
	tile.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	tile.update()
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://art/obstacles.json"))
	for item in data:
		var size2 = Vector2(item[2],item[3])
		var center = Vector2(item[0],-item[1])
		if item[4] == 0:
			add_wall(Rect2(center-size2*.5,size2).grow(.32))
		else:
			# Convert Godot XZ back to the obstacle's local Blender axes.
			var local = Transform2D(-item[4],center).affine_inverse()
			var rect = Rect2(-size2*.5,size2).grow(.32)
			angled.append([local,rect])
			var margin = rect.grow(.16)
			var id = Vector2i((center/CELL).round())
			var span = ceili(margin.size.length()*.5/CELL)+1
			for dx in range(-span,span+1):
				for dy in range(-span,span+1):
					var cell = id+Vector2i(dx,dy)
					if tile.is_in_boundsv(cell) and margin.has_point(local*(Vector2(cell)*CELL)):
						tile.set_point_solid(cell)
	for npc in VILLAGERS:
		add_wall(Rect2(npc[2]-Vector2.ONE*.54,Vector2.ONE*1.08))

func add_wall(r: Rect2):
	walls.append(r)
	var padded = r.grow(.12)
	tile.fill_solid_region(Rect2i(Vector2i((padded.position/CELL).ceil()),Vector2i((padded.end/CELL).floor()-(padded.position/CELL).ceil())+Vector2i.ONE).intersection(tile.region))

func free_at(p: Vector2) -> bool:
	if not BOUNDS.has_point(p): return false
	for pair in angled:
		if pair[1].has_point(pair[0]*p): return false
	for r in walls:
		if r.has_point(p): return false
	return true

func closest(p: Vector2) -> Vector2i:
	var center := Vector2i((p/CELL).round())
	for radius in 21:
		for x in range(-radius,radius+1):
			for y in range(-radius,radius+1):
				if maxi(abs(x),abs(y)) != radius: continue
				var id = center+Vector2i(x,y)
				if tile.is_in_boundsv(id) and not tile.is_point_solid(id) and free_at(Vector2(id)*CELL):
					return id
	return Vector2i.ZERO

func walk_to(pixel: Vector2):
	if talking >= 0: return
	var goal = ground(pixel).clamp(BOUNDS.position,BOUNDS.end)
	focus = -1
	for i in VILLAGERS.size():
		var anchor := project(people[i+1].position)
		if Rect2(anchor-Vector2(52,161),Vector2(104,177)).has_point(pixel):
			focus = i
			goal = VILLAGERS[i][2] + (pos-VILLAGERS[i][2]).normalized()*1.42
			break
	route = tile.get_point_path(closest(pos),closest(goal))

func update_near():
	near = -1
	var best = REACH
	for i in VILLAGERS.size():
		var d = pos.distance_to(VILLAGERS[i][2])
		if d < best:
			near = i
			best = d

func interact():
	if talking >= 0:
		page += 1
		if page == 2:
			visited[talking] = true
			talking = -1
		return
	if near < 0: return
	talking = near
	page = 0
	hud.release()
	route.clear()
	focus = -1
	speed = Vector2.ZERO
	var v: Vector2 = VILLAGERS[near][2]-pos
	people[0].rotation.y = atan2(v.x,v.y)
	people[near+1].rotation.y = atan2(-v.x,-v.y)

func _physics_process(dt):
	if talking >= 0: return
	var input := stick
	if input == Vector2.ZERO:
		input = Vector2(int(Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT))-int(Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT)),int(Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN))-int(Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP))).normalized()
	if input.length()>0:
		route.clear()
		focus = -1
	elif not route.is_empty():
		while not route.is_empty() and pos.distance_to(route[0])<.102:
			route.remove_at(0)
		if not route.is_empty():
			input = pos.direction_to(route[0])
	var desired := input * (5.5 if input.length()>.58 else 4.1)
	speed = desired if not route.is_empty() else speed.move_toward(desired,dt*110)
	var before = pos
	for axis in [0,1]:
		var p = pos
		p[axis] += speed[axis]*dt
		if free_at(p): pos = p
	var moved = pos.distance_to(before)
	if moved<.0001:
		speed = Vector2.ZERO
		if not route.is_empty(): route.clear()
	if moved>.0001:
		people[0].rotation.y = rotate_toward(people[0].rotation.y,atan2(pos.x-before.x,pos.y-before.y),dt*deg_to_rad(1440))
	phase += moved*3.9
	people[0].position = at(pos)
	if pos.x>9.3 and pos.x<13.7: people[0].position.y = .09
	update_near()
	if focus>=0 and near==focus and pos.distance_to(VILLAGERS[near][2])<1.85:
		interact()

func _follow(weight):
	camera.position = camera.position.lerp(at(pos)+Vector3(0,.74,0)+camera.transform.basis.z*20,weight)
	for obj in screens:
		var offset: Vector3 = screens[obj][0]-at(pos)
		var size3: Vector3 = screens[obj][1]
		var occludes: bool = offset.z>0 and offset.z<size3.y*1.45+size3.z*.45 and abs(offset.x)<size3.x*.53+.48
		var target = cutout if occludes else solid
		if obj.material_override != target: obj.material_override = target

func _particles():
	var mesh := SphereMesh.new()
	mesh.radius=.038
	mesh.height=.076
	mesh.radial_segments=6
	mesh.rings=3
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color("fffacd")
	mesh.material=m
	for i in 72:
		var particle := MeshInstance3D.new()
		particle.mesh=mesh
		stage.add_child(particle)
		motes.append(particle)

func _process(dt):
	clock += dt
	_follow(1-exp(-dt/.04))
	for i in people.size():
		var actor = people[i]
		var stride = minf(speed.length()/5,1) if i==0 else 0
		var swing = sin(phase)*stride
		actor.get_node("Body").position.y = abs(swing)*.095+sin(clock*3+i)*.018
		actor.get_node("LegL").rotation.x = swing*.74
		actor.get_node("LegR").rotation.x = -swing*.74
		actor.get_node("ArmL").rotation.x = -.61*swing+.052*sin(clock*3+i)
		actor.get_node("ArmR").rotation.x = .61*swing
		actor.get_node("ArmR").rotation.z = (.92+.24*sin(clock*8)) if i>0 and near==i-1 else 0
	for i in motes.size():
		var t = clock+.87*i
		motes[i].position=Vector3(fmod(i*7.28,33)-16+sin(.6*t),1.4+sin(t),fmod(i*5.53,25)-12+cos(.55*t))
		motes[i].scale=Vector3.ONE*(.6+.5*sin(t*2))
	for i in people.size():
		stage.get_node("Shade%d"%i).position = people[i].position+Vector3(.18,.026,.03)
	hud.queue_redraw()
