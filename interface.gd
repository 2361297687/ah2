extends Control
const FONT=preload("res://art/AshSC.otf")
const BLACK=Color("100f11")
const LINE=Color("785a38")
const GOLD=Color("d1b17a")
const GLOW=Color("fee6b2")
var game
var finger := -1
var point_id := -1
var origin := Vector2.ZERO
var cursor := Vector2.ZERO
var marker := Vector2.ZERO
var mark_age := 1.
var inset := Vector2.ZERO
var gems: Array[ColorRect]=[]
var mobile = OS.has_feature("mobile") or DisplayServer.is_touchscreen_available()

func _ready():
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	for i in 2:
		var gem=ColorRect.new()
		gem.size=Vector2.ONE*94
		gem.mouse_filter=Control.MOUSE_FILTER_IGNORE
		var mat=ShaderMaterial.new()
		mat.shader=preload("res://art/glass.gdshader")
		mat.set_shader_parameter("dye",Vector3(.949,.034,.081) if i==0 else Vector3(.048,.291,.933))
		gem.material=mat
		add_child(gem)
		gems.append(gem)
	resized.connect(layout)
	layout()

func layout():
	if OS.has_feature("mobile") and not OS.has_feature("web"):
		var safe=DisplayServer.get_display_safe_area()
		inset=Vector2(safe.position.max(DisplayServer.screen_get_size()-safe.end))*size/Vector2(DisplayServer.screen_get_size())
	for i in 2: gems[i].position=base()+Vector2(313*(2*i-1),0)-Vector2.ONE*47

func base() -> Vector2:
	return Vector2(size.x*.5,size.y-56-inset.y)
func button() -> Vector2:
	return base()+Vector2(154,18)
func stick() -> Vector2:
	return Vector2(139+inset.x,size.y-139-inset.y)
func reset():
	finger=-1
	point_id=-1
	game.analog=Vector2.ZERO
	game.release_click()
	game.route.clear()
func _notification(what):
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT and game: reset()

func handle(id,p,down,drag):
	if not down:
		if finger==id:
			finger=-1
			game.analog=Vector2.ZERO
		if point_id==id:
			point_id=-1
			game.release_click()
		return
	if not drag:
		if (p-button()).abs().x<89 and abs(p.y-button().y)<43 or p.distance_to(Vector2(size.x-124-inset.x,stick().y))<64 and mobile:
			game.running=not game.running
			return
		if p.distance_to(stick())<112 or (mobile and p.x<size.x*.29 and p.y>size.y*.51):
			if finger<0:
				finger=id
				origin=stick() if p.distance_to(stick())<95 else p
				game.route.clear()
		elif finger<0 and point_id==-1 and not (abs(p.x-base().x)<381 and p.y>base().y-43):
			point_id=id
			game.start_click(p)
			mark_age=0.
			if not game.route.is_empty(): marker=game.route[-1]
	if id==finger:
		var v=(p-origin)/72.
		game.analog=v.limit_length() if v.length()>.094 else Vector2.ZERO
	if id==point_id: game.pointer=p

func _input(e):
	if e is InputEventScreenTouch:
		mobile=true
		handle(e.index,e.position,e.pressed and not e.canceled,false)
	elif e is InputEventScreenDrag: handle(e.index,e.position,true,true)
	elif e is InputEventMouseButton and e.button_index==MOUSE_BUTTON_LEFT:
		handle(100,e.position,e.pressed,false)
	elif e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
		handle(100,e.position,true,true)
	elif e is InputEventKey and e.pressed and not e.echo and e.keycode==KEY_R:
		game.running=not game.running

func circle(p,r,c):
	draw_circle(p,r,c,true,-1,true)
func ring(p,r,c,w=1.):
	draw_arc(p,r,0,TAU,90,c,w,true)
func bar(p,w,h,c):
	draw_rect(Rect2(p,Vector2(w,h)),c)
func label(s,p,fs,c):
	var q=p+Vector2(-FONT.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x*.5,.369*fs)
	draw_string_outline(FONT,q,s,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,4,BLACK)
	draw_string(FONT,q,s,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,c)
func lozenge(p,r,c):
	draw_colored_polygon([p+Vector2.UP*r,p+Vector2.RIGHT*r*.75,p+Vector2.DOWN*r,p+Vector2.LEFT*r*.75],c)
func metal(a,b,w):
	draw_line(a,b,BLACK,w+3,true)
	draw_line(a,b,LINE,w,true)
	draw_line(a-Vector2(0,1),b-Vector2(0,1),GOLD,1.2,true)
func _draw():
	var b=base()
	if mark_age<.4:
		mark_age+=get_process_delta_time()
		var target=game.cam.unproject_position(Vector3(marker.x,.01,marker.y))
		draw_set_transform(target,0,Vector2(1,.5))
		ring(Vector2.ZERO,9+mark_age*47,Color(GLOW,clampf(1.-mark_age*2.5,0,1)),2)
		draw_set_transform(Vector2.ZERO)
	# Recessed iron panel with engraved rails and cabochons
	bar(b+Vector2(-315,-25),630,100,Color("121110f9"))
	for y in [-23,-17,1,51]:
		metal(b+Vector2(-289,y),b+Vector2(289,y),3)
	for i in [-1,1]:
		var p=b+Vector2(313*i,0)
		for k in 8:
			var x=29+k*29
			lozenge(b+Vector2(i*x,-8),3,LINE)
		var side=Vector2(i,0)
		for j in 5:
			var h=p+side*(52.+j*6)
			var top=h+Vector2(12*i,-47+j*9)
			var bottom=h+Vector2(-1*i,43+j*3)
			draw_colored_polygon([h-side*17,top,h+side*8,bottom],Color("302b27"))
			metal(top,h+side*3,4)
			metal(h+side*3,bottom,5)
		for k in range(6):
			circle(p,61-k*2,[BLACK,LINE,Color("392e27"),GOLD,LINE,BLACK][k])
		ring(p,48,GOLD,1.6)
		for k in 23:
			var q=p+Vector2.RIGHT.rotated(k*TAU/23)*55
			circle(q,2.55,BLACK)
			circle(q-Vector2(0,.75),1.59,GOLD)
		lozenge(p-Vector2(0,57),14,BLACK)
		lozenge(p-Vector2(0,57),11,LINE)
		lozenge(p-Vector2(0,57),7,GOLD)
		label("生命  86 / 86" if i<0 else "法力  34 / 34",p-Vector2(0,86),17,Color("e5dac4"))
	lozenge(b+Vector2(0,-8),13,LINE)
	lozenge(b+Vector2(0,-8),8,GLOW)
	label("灰 烬 渡 口",b+Vector2(-96,23),24,GOLD)
	metal(b+Vector2(30,9),b+Vector2(30,39),1.6)
	label("奔 跑" if game.running else "行 走",button()+Vector2(-8,5),20,GLOW)
	for i in [-1,1]: lozenge(button()+Vector2(57*i-8,5),5,LINE)
	if mobile or finger>=0:
		var j=origin if finger>=0 else stick()
		circle(j,82,Color("09090868"))
		ring(j,82,Color("d4ba8587"),2)
		ring(j,76,Color("92735280"))
		circle(j+game.analog*56,29,Color("957a5577"))
		ring(j+game.analog*56,29,Color("e1cc97ac"),2)
	if mobile:
		var a=Vector2(size.x-124-inset.x,stick().y)
		circle(a,56,Color("181411b0"))
		ring(a,56,LINE,3)
		ring(a,50,GOLD)
		label("奔跑" if game.running else "行走",a,23,GLOW)
