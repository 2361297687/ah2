extends Node3D
const Traveler = preload("res://stride.gd")
const Map = preload("res://pathing.gd")
const Hud = preload("res://interface.gd")
const WORLD_HEIGHT := 16.7
const PORTRAIT_HEIGHT := 1.732
const ZOOM_STEPS := 12.
var zoom_step := 0.
var zoom_target := 0.
var cam := Camera3D.new()
var actor := Traveler.new()
var nav := Map.new()
var hud := Hud.new()
var pos := Vector2.ZERO
var route := PackedVector2Array()
var analog := Vector2.ZERO
var running := true
var pointer := Vector2.ZERO
var pressed := false
var holding := 0.
var surfaces := []
var combat = preload("res://combat.gd").new()
var fires := PackedVector4Array()
var sparks := []
var elapsed := 0.

func material(kind:int) -> ShaderMaterial:
	var m=ShaderMaterial.new()
	m.shader=preload("res://art/material.gdshader")
	m.set_shader_parameter("kind",kind)
	m.set_shader_parameter("grain",preload("res://art/grain.png"))
	m.set_shader_parameter("soil",preload("res://art/earth.png"))
	m.set_shader_parameter("stones",preload("res://art/paving.png"))
	m.set_shader_parameter("shadows",preload("res://art/shade.png"))
	m.set_shader_parameter("horizon",preload("res://art/horizon.png"))
	m.set_shader_parameter("sources",fires)
	surfaces.append(m)
	return m

func _ready():
	add_child(cam)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.rotation.x=-PI/6
	cam.size=WORLD_HEIGHT
	cam.current=true
	cam.far=110
	setup_lights()
	var ground=MeshInstance3D.new()
	ground.mesh=PlaneMesh.new()
	ground.mesh.size=Vector2(200,200)
	ground.material_override=material(0)
	add_child(ground)
	var stone=material(1)
	var town=preload("res://art/town.glb").instantiate()
	add_child(town)
	for obj in town.find_children("*","MeshInstance3D"):
		obj.material_override=stone
	add_child(actor)
	combat.setup(self,actor.paint)
	var layer=CanvasLayer.new()
	add_child(layer)
	hud.game=self
	layer.add_child(hud)
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	set_view()

func setup_lights():
	var flame=ShaderMaterial.new()
	flame.shader=preload("res://art/flame.gdshader")
	flame.set_shader_parameter("noise_map",preload("res://art/grain.png"))
	var ember=SphereMesh.new()
	ember.radius=.019
	ember.height=.043
	ember.radial_segments=5
	ember.rings=2
	var glow=StandardMaterial3D.new()
	glow.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.albedo_color=Color("ffab45")
	ember.material=glow
	for row in JSON.parse_string(FileAccess.get_file_as_string("res://art/lights.json")):
		var p=Vector3(row[0],row[2],-row[1])
		var r:float=row[3]
		fires.append(Vector4(p.x,p.y+r*.36,p.z,r*1.56))
		var quad=MeshInstance3D.new()
		quad.mesh=QuadMesh.new()
		quad.mesh.size=Vector2(3.1,3.4)*r
		quad.rotation.x=-PI/6
		quad.position=p+Vector3(0,.39,.04)*r
		quad.material_override=flame
		add_child(quad)
		if r>1.:
			for i in 16:
				var speck=MeshInstance3D.new()
				speck.mesh=ember
				add_child(speck)
				sparks.append([speck,p,i])

func zoom_by(ticks:float):
	zoom_target=clampf(zoom_target+ticks,0.,ZOOM_STEPS)

func update_zoom(dt:float):
	# Interpolate in logarithmic space so each notch has the same magnification.
	zoom_step=lerpf(zoom_step,zoom_target,1.-exp(-20.*dt))
	if absf(zoom_step-zoom_target)<.001: zoom_step=zoom_target
	var viewport := get_viewport().get_visible_rect().size
	var near_size := clampf(1.06*viewport.y/viewport.x,PORTRAIT_HEIGHT,WORLD_HEIGHT)
	var view_height := WORLD_HEIGHT*pow(near_size/WORLD_HEIGHT,zoom_step/ZOOM_STEPS)
	if absf(cam.size-view_height)<.00001: return
	cam.size=view_height
	set_view()
	var detail := smoothstep(.38,.91,1.60/cam.size)
	actor.detail=detail
	actor.paint.set_shader_parameter("detail",detail)
	surfaces[0].set_shader_parameter("detail",detail)
	surfaces[1].set_shader_parameter("detail",detail)
	hud.set_close_up(cam.size<2.58)

func set_view():
	actor.position=Vector3(pos.x,0,pos.y)
	# Keep the original foot anchor at long range. Raise the framing toward
	# the middle of the figure as the orthographic view narrows.
	var framing := inverse_lerp(WORLD_HEIGHT,PORTRAIT_HEIGHT,cam.size)
	var lift := lerpf(-.167,.795,framing)
	cam.position=actor.position+cam.basis.z*38.+cam.basis.y*lift
	surfaces[0].set_shader_parameter("hero",pos)
	surfaces[1].set_shader_parameter("hero",pos)
	combat.fighter_material.set_shader_parameter("hero",pos)
	surfaces[0].set_shader_parameter("facing",actor.rotation.y)

func target(px:Vector2) -> Vector2:
	var a=cam.project_ray_origin(px)
	var b=cam.project_ray_normal(px)
	var v=a-b*(a.y/b.y)
	return Vector2(v.x,v.z)

func start_click(px:Vector2):
	if combat.hp<=0 or combat.reaction.locked(): return
	if combat.click(px): return
	go_to(target(px))
	pressed=true
	pointer=px

func go_to(destination:Vector2):
	if combat.hp<=0 or combat.reaction.locked(): return
	combat.cancel()
	pressed=false
	holding=0.
	route=nav.path(pos,destination)

func release_click():
	if holding>=.17: route.clear()
	pressed=false
	holding=0.

func step(dt:float):
	var dir=analog
	if dir.is_zero_approx():
		dir=Vector2(int(Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT))-int(Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT)),int(Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN))-int(Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP))).normalized()
	var locked=combat.tick(dt,dir)
	if locked or (combat.focus and (combat.held or combat.queued)):
		dir=Vector2.ZERO
	elif not dir.is_zero_approx():
		route.clear()
		dir.y*=2.
		dir=dir.normalized()
	elif pressed:
		holding+=dt
		if holding>=.17:
			route.clear()
			var delta=target(pointer)-pos
			# Preserve the pointer dead zone in screen pixels, even with
			# only a narrow strip of ground visible below the feet.
			if delta.length()>.18*cam.size/WORLD_HEIGHT: dir=delta.normalized()
	var before=pos
	var fast=running and (analog.is_zero_approx() or analog.length()>.56)
	var dist=(5.5 if fast else 2.5)*dt
	if not dir.is_zero_approx():
		var next=pos+dir*dist
		if nav.open(next):
			pos=next
		else:
			# Slide along diagonal walls without gaining speed.
			var best=0.
			for angle in [.26,-.26,.53,-.53,.79,-.79,1.05,-1.05,1.31,-1.31]:
				var slide=dir.rotated(angle)
				var weight=dir.dot(slide)
				var candidate=pos+slide*dist*weight
				if weight>best and nav.open(candidate):
					best=weight
					next=candidate
			if best>0: pos=next
	elif not locked and not route.is_empty():
		var p=pos.move_toward(route[0],dist)
		if nav.open(p): pos=p
		else: route.clear()
		if not route.is_empty() and pos.is_equal_approx(route[0]): route.remove_at(0)
	var move=pos-before
	if move.length()>.0001:
		actor.rotation.y=rotate_toward(actor.rotation.y,atan2(move.x,move.y),dt*deg_to_rad(1440))
	actor.animate(move.length(),dt)
	combat.pose()
	set_view()

func _process(dt):
	update_zoom(dt)
	var duration=minf(dt,.15)
	var n=maxi(1,ceili(duration*60.))
	for i in n: step(duration/n)
	combat.render()
	elapsed+=dt
	for spark in sparks:
		var i=spark[2]
		var t=fposmod(elapsed*(.53+.03*(i%6))+i*.618,1.)
		spark[0].position=spark[1]+Vector3(sin(7*i+5*t)*.28-t*t*.58,t*2.25,cos(1.7*i+t*3)*.39)
		spark[0].scale=Vector3.ONE*(1.-t*t)
	hud.queue_redraw()
