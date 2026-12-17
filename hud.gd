extends Control

const FONT = preload("res://art/VillageSC.otf")
const CREAM = Color("fff9df")
const INK = Color("214b47")
const TEAL = Color("21887a")
const GOLD = Color("ffbf4c")
var game
var finger = -1
var pointing = -1
var inset = Vector2.ZERO
var hint = 0.0

func _ready():
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(_margins)
	_margins()

func _margins():
	if OS.has_feature("mobile") and not OS.has_feature("web"):
		var safe = DisplayServer.get_display_safe_area()
		var display = DisplayServer.screen_get_size()
		inset = Vector2(safe.position.max(display-safe.end))*size/Vector2(display)

func joy():
	return Vector2(155,size.y-143)+Vector2(inset.x,-inset.y)
func action():
	return size-Vector2(142,139)-inset
func release():
	finger = -1
	pointing = -1
	game.stick = Vector2.ZERO

func _notification(what):
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and game: release()

func pointer(id,p,down,drag):
	if not down:
		if id == finger:
			finger = -1
			game.stick = Vector2.ZERO
		if id == pointing: pointing = -1
		return
	if not drag:
		if game.talking>=0:
			game.interact()
			return
		if p.distance_to(action()) < 94:
			if game.near < 0: hint = 1.45
			game.interact()
			return
		if p.distance_to(joy()) < 123:
			if finger==-1: finger=id
		elif finger==-1:
			pointing = id
	if game.talking>=0: return
	if finger == id:
		var v = (p-joy())/73.0
		game.stick = v.limit_length() if v.length()>.1 else Vector2.ZERO
	elif pointing == id:
		game.walk_to(p)

func _input(e):
	if e is InputEventScreenTouch:
		pointer(e.index,e.position,e.pressed and not e.canceled,false)
	elif e is InputEventScreenDrag:
		pointer(e.index,e.position,true,true)
	elif e is InputEventMouseButton and e.button_index==MOUSE_BUTTON_LEFT:
		pointer(-2,e.position,e.pressed,false)
	elif e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
		pointer(-2,e.position,true,true)
	elif e is InputEventKey and e.pressed and not e.echo:
		if e.keycode in [KEY_E,KEY_ENTER,KEY_SPACE]: game.interact()
		if e.keycode==KEY_ESCAPE: game.talking=-1

func ring(p,r,c,w=2):
	draw_arc(p,r,0,TAU,80,c,w,true)
func dot(p,r,c):
	draw_circle(p,r,c,true,-1,true)
func box(p,s,r,c,border=Color.TRANSPARENT,b=0):
	var style = StyleBoxFlat.new()
	style.bg_color=c
	style.set_corner_radius_all(r)
	style.set_border_width_all(b)
	style.border_color=border
	draw_style_box(style,Rect2(p,s))
func label(t,p,fs,c,outline=0):
	var q = p+Vector2(-FONT.get_string_size(t,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x*.5,fs*.365)
	if outline: draw_string_outline(FONT,q,t,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,outline,INK)
	draw_string(FONT,q,t,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,c)
func chat(p,k,col,inside):
	box(p+Vector2(-28,-21)*k,Vector2(56,39)*k,16*k,col)
	draw_colored_polygon([p+Vector2(-13,11)*k,p+Vector2(-15,27)*k,p+Vector2(6,12)*k],col)
	for i in [-1,0,1]: dot(p+Vector2(i*12,-1)*k,3.5*k,inside)
func bloom(p,k):
	for j in 6: dot(p+Vector2.RIGHT.rotated(j*TAU/6)*k*12,8*k,CREAM)
	dot(p,8*k,GOLD)

func _draw():
	var mid = size*.5
	if game.talking>=0:
		var p = Vector2(mid.x-450,size.y-219-inset.y)
		var data = game.VILLAGERS[game.talking]
		box(p+Vector2(0,6),Vector2(900,188),38,Color("523b3755"))
		box(p,Vector2(900,188),38,CREAM,Color.WHITE,4)
		box(p+Vector2(36,-29),Vector2(248,62),31,TEAL,CREAM,4)
		bloom(p+Vector2(73,2),.82)
		label(data[0]+"  ·  "+data[1],p+Vector2(177,1),25,CREAM)
		var s = data[3+game.page]
		for i in range(0,s.length(),29):
			draw_string(FONT,p+Vector2(47,81+i/29*42),s.substr(i,29),HORIZONTAL_ALIGNMENT_LEFT,-1,27,INK)
		label("继续  ›" if game.page==0 else "再见  ›",p+Vector2(811,151),23,TEAL)
		return
	if not game.route.is_empty():
		var target = game.project(game.at(game.route[-1]))
		ring(target,12+sin(game.clock*7)*3,CREAM,3)
		dot(target,5,GOLD)
	var hero = game.project(game.people[0].position+Vector3.UP*2.64)
	hero.y+=sin(game.clock*3)*3
	for i in [13,9]:
		draw_colored_polygon([hero+Vector2(-i,-i*.6),hero+Vector2(i,-i*.6),hero+Vector2(0,i*.62)],CREAM if i==13 else GOLD)
	for i in game.VILLAGERS.size():
		var q = game.project(game.people[i+1].position+Vector3.UP*2.5)-Vector2(0,18)
		if q.x<48 or q.x>size.x-48 or q.y<40 or q.y>size.y-200: continue
		var active = i==game.near
		box(q-Vector2(56,20),Vector2(112,40),20,CREAM if active else Color("204841ce"),CREAM,2)
		chat(q-Vector2(30,0),.43,TEAL if active else CREAM,CREAM if active else INK)
		label(game.VILLAGERS[i][0],q+Vector2(15,-1),21,INK if active else CREAM)
	# Location and conversation progress
	var p = inset+Vector2(36,30)
	box(p,Vector2(194,62),31,Color("214b47db"),CREAM,2)
	bloom(p+Vector2(36,31),1)
	label("铃 兰 村",p+Vector2(119,30),28,CREAM)
	p = Vector2(size.x-214-inset.x,31+inset.y)
	box(p,Vector2(178,56),28,Color("214b47d7"),CREAM,2)
	chat(p+Vector2(34,28),.58,GOLD,INK)
	label("相识  %d / 3"%game.visited.size(),p+Vector2(106,26),23,CREAM)
	var j=joy()
	dot(j,97,Color("285b5160"))
	ring(j,96,Color("fffbe6cc"),3)
	ring(j,65,Color("fffffa44"),2)
	for i in 4:
		var v = Vector2.RIGHT.rotated(i*PI/2)
		draw_colored_polygon([j+v*88,j+v*75+v.orthogonal()*10,j+v*75-v.orthogonal()*10],Color("fffbe6dd"))
	j+=game.stick*62
	dot(j+Vector2(0,5),41,Color("214b4744"))
	dot(j,41,Color("fffbe6cc"))
	ring(j,41,Color.WHITE,3)
	var a=action()
	var ready_to_talk = game.near>=0
	dot(a+Vector2(0,6),75,Color("214b4755"))
	dot(a,75,CREAM)
	dot(a,69,TEAL if ready_to_talk else Color("658880"))
	ring(a,62,GOLD if ready_to_talk else CREAM,2)
	chat(a-Vector2(0,14),1,GOLD if ready_to_talk else CREAM,INK)
	label("对话",a+Vector2(0,29),23,CREAM)
	if hint>0:
		hint-=get_process_delta_time()
		label("再靠近村民一些",Vector2(mid.x,size.y-104),26,CREAM,6)
