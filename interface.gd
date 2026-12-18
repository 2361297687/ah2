extends Control
const FONT=preload("res://art/AshSC.otf")
const BLACK=Color("100f11")
const LINE=Color("785a38")
const GOLD=Color("d1b17a")
const GLOW=Color("fee6b2")
var game
var close_up := false
var finger := -1
var strike_id := -1
var point_id := -1
var origin := Vector2.ZERO
var mouse_active := false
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

func set_close_up(enabled:bool):
	if close_up==enabled: return
	close_up=enabled
	layout()

func orb(side:int) -> Vector2:
	if close_up:
		var margin := 104.+inset.x
		return Vector2(margin if side<0 else size.x-margin,size.y-inset.y-(336. if mobile else 93.))
	return base()+Vector2(313*side,0)

func layout():
	if OS.has_feature("mobile") and not OS.has_feature("web"):
		var safe=DisplayServer.get_display_safe_area()
		inset=Vector2(safe.position.max(DisplayServer.screen_get_size()-safe.end))*size/Vector2(DisplayServer.screen_get_size())
	for i in 2: gems[i].position=orb(2*i-1)-Vector2.ONE*47

func base() -> Vector2:
	return Vector2(size.x*.5,size.y-56-inset.y)
func button() -> Vector2:
	if close_up: return orb(1)+Vector2(-150,0)
	return base()+Vector2(154,18)
func stick() -> Vector2:
	return Vector2(139+inset.x,size.y-139-inset.y)
func reset():
	strike_id=-1
	game.combat.cancel()
	finger=-1
	point_id=-1
	game.analog=Vector2.ZERO
	game.release_click()
	game.route.clear()
func _notification(what):
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT and game: reset()

func attack_pad() -> Vector2:
	return Vector2(size.x-135-inset.x,stick().y+8)
func run_pad() -> Vector2:
	return attack_pad()-Vector2(83,116)
func guide() -> Vector2:
	return Vector2(197.+inset.x if close_up else size.x*.5,46+inset.y)
func handle(id,p,down,drag):
	if not down:
		if id==strike_id:
			strike_id=-1
			game.combat.held=false
		if finger==id:
			finger=-1
			game.analog=Vector2.ZERO
		if point_id==id:
			point_id=-1
			game.release_click()
		return
	if game.combat.hp<=0 or game.combat.reaction.locked(): return
	if not drag:
		if (mobile and p.distance_to(attack_pad())<83) or id==101 or id==102:
			if strike_id==-1:
				strike_id=id
				if id==101:
					game.combat.command(game.combat.pick(p),true,game.pos.direction_to(game.target(p)))
				else: game.combat.attack_button()
				mark_age=1.
			return
		if (not (close_up and mobile) and abs(p.x-button().x)<89 and abs(p.y-button().y)<43) or (mobile and p.distance_to(run_pad())<55):
			game.running=not game.running
			return
		if abs(p.x-guide().x)<118 and abs(p.y-guide().y)<34 and guide_visible():
			game.go_to(Vector2(0,26.75))
			return
		if mobile and (p.distance_to(stick())<112 or (p.x<size.x*.29 and p.y>size.y*.51)):
			if finger<0:
				finger=id
				origin=stick() if p.distance_to(stick())<95 else p
				game.route.clear()
		elif close_up and minf(p.distance_to(orb(-1)),p.distance_to(orb(1)))<68:
			return
		elif finger<0 and point_id==-1 and strike_id==-1 and (close_up or not (abs(p.x-base().x)<381 and p.y>base().y-43)):
			game.start_click(p)
			if game.combat.held:
				strike_id=id
				mark_age=1.
			else:
				point_id=id
				mark_age=0.
				if not game.route.is_empty(): marker=game.route[-1]
	if id==finger:
		var v=(p-origin)/72.
		game.analog=v.limit_length() if v.length()>.094 else Vector2.ZERO
	if id==point_id: game.pointer=p

func _input(e):
	if e is InputEventScreenTouch:
		if not mobile:
			mobile=true
			layout()
		mouse_active=false
		game.combat.hover=null
		handle(e.index,e.position,e.pressed and not e.canceled,false)
	elif e is InputEventScreenDrag: handle(e.index,e.position,true,true)
	elif e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
		if e.pressed and not (e.ctrl_pressed or e.meta_pressed):
			# Browser wheel deltas vary by driver. Keep fractional trackpad input
			# but cap a single mouse event at one notch.
			var ticks := minf(absf(e.factor),1.) if e.factor!=0. else 1.
			game.zoom_by(ticks if e.button_index==MOUSE_BUTTON_WHEEL_UP else -ticks)
			get_viewport().set_input_as_handled()
	elif e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT]:
		handle(100 if e.button_index==MOUSE_BUTTON_LEFT else 101,e.position,e.pressed,false)
	elif e is InputEventMouseMotion:
		cursor=e.position
		mouse_active=true
		if game.combat.held and game.combat.stand and not game.combat.focus:
			game.combat.aim=game.pos.direction_to(game.target(cursor))
		if e.button_mask & MOUSE_BUTTON_MASK_LEFT: handle(100,e.position,true,true)
	elif e is InputEventKey and not e.echo:
		if e.keycode==KEY_R and e.pressed and not game.combat.reaction.locked() and game.combat.hp>0: game.running=not game.running
		elif e.keycode==KEY_SPACE: handle(102,attack_pad(),e.pressed,false)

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
	combat_ui()
	var b=base()
	if mark_age<.4:
		mark_age+=get_process_delta_time()
		var target=game.cam.unproject_position(Vector3(marker.x,.01,marker.y))
		draw_set_transform(target,0,Vector2(1,.5))
		ring(Vector2.ZERO,9+mark_age*47,Color(GLOW,clampf(1.-mark_age*2.5,0,1)),2)
		draw_set_transform(Vector2.ZERO)
	# Recessed iron panel with engraved rails and cabochons
	if not close_up:
		bar(b+Vector2(-315,-25),630,100,Color("121110f9"))
		for y in [-23,-17,1,51]:
			metal(b+Vector2(-289,y),b+Vector2(289,y),3)
	for i in [-1,1]:
		var p=orb(i)
		if not close_up:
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
		label("生命  %d / 86"%game.combat.hp if i<0 else "法力  34 / 34",p-Vector2(0,86),17,Color("e5dac4"))
	if close_up:
		if not mobile:
			bar(button()-Vector2(78,27),156,54,Color("121110df"))
			for side in [-1,1]:
				metal(button()+Vector2(-78,26*side),button()+Vector2(78,26*side),2)
	else:
		lozenge(b+Vector2(0,-8),13,LINE)
		lozenge(b+Vector2(0,-8),8,GLOW)
		label("灰 烬 渡 口" if game.pos.y<24. else "枯 骨 荒 原",b+Vector2(-96,23),24,GOLD)
		metal(b+Vector2(30,9),b+Vector2(30,39),1.6)
	if not (close_up and mobile):
		var toggle := button() if close_up else button()+Vector2(-8,5)
		label("奔 跑" if game.running else "行 走",toggle,20,GLOW)
		for i in [-1,1]: lozenge(toggle+Vector2(57*i,0),5,LINE)
	if mobile or finger>=0:
		var j=origin if finger>=0 else stick()
		circle(j,82,Color("09090868"))
		ring(j,82,Color("d4ba8587"),2)
		ring(j,76,Color("92735280"))
		circle(j+game.analog*56,29,Color("957a5577"))
		ring(j+game.analog*56,29,Color("e1cc97ac"),2)
	if mobile:
		var a=run_pad()
		circle(a,43,Color("181411c0"))
		ring(a,43,LINE,3)
		ring(a,39,GOLD)
		label("奔跑" if game.running else "行走",a,21,GLOW)
		a=attack_pad()
		circle(a,72,Color("130f0be0"))
		circle(a,62,Color("732413dd") if strike_id!=-1 else Color("3e1c16c9"))
		ring(a,72,LINE,4)
		ring(a,66,GOLD,2)
		ring(a,61,LINE,1)
		if game.combat.swing>=0.:
			draw_arc(a,70,-PI/2,-PI/2+TAU*game.combat.swing/game.combat.PERIOD,56,GLOW,4,true)
		# Closed fist, with a separate thumb and folded knuckles.
		draw_set_transform(a+Vector2(0,-14),-.19)
		draw_colored_polygon([Vector2(-20,-14),Vector2(23,-14),Vector2(21,6),Vector2(13,15),Vector2(13,22),Vector2(-12,22),Vector2(-14,13),Vector2(-21,4)],GOLD)
		for i in 4:
			var knuckle=Vector2(-17+i*11,[-16,-20,-18,-13][i])
			bar(knuckle-Vector2(5,0),10,14,BLACK)
			circle(knuckle,5,GLOW)
			bar(knuckle-Vector2(5,0),10,11,GLOW)
		draw_line(Vector2(-19,5),Vector2(0,-6),BLACK,15,true)
		draw_line(Vector2(-19,5),Vector2(0,-6),GLOW,11,true)
		circle(Vector2(0,-6),5.5,GLOW)
		circle(Vector2(-19,5),5.5,GLOW)
		bar(Vector2(-13,19),27,3,GLOW)
		draw_set_transform(Vector2.ZERO)
		label("攻击",a+Vector2(0,32),22,GLOW)

func guide_visible():
	return game.pos.y<23. and not game.combat.focus and not game.combat.hover

func combat_ui():
	var fight=game.combat
	gems[0].material.set_shader_parameter("fill",float(fight.hp)/fight.LIFE)
	if mouse_active: fight.hover=fight.pick(cursor)
	var top=guide()
	var enemy=fight.displayed_target()
	if fight.hp<=0:
		label("倒下了   ·   正在返回村庄",top,25,GLOW)
	elif enemy:
		bar(top-Vector2(169,28),338,58,Color("110d0ce8"))
		label("灰 烬 猎 犬     %d / %d" % [enemy.hp,enemy.LIFE],top-Vector2(0,9),20,GLOW)
		bar(top+Vector2(-154,11),308,10,LINE)
		bar(top+Vector2(-152,13),304,6,BLACK)
		bar(top+Vector2(-152,13),304.*enemy.hp/enemy.LIFE,6,Color("e43825"))
	elif guide_visible():
		bar(top-Vector2(107,23),214,46,Color("130f0cb5"))
		for i in [-1,1]:
			metal(top+Vector2(-105,i*22),top+Vector2(105,i*22),1)
			lozenge(top+Vector2(105*i,0),7,GOLD)
		label("前往南门   %d m" % ceili(game.pos.distance_to(Vector2(0,24))),top,21,GLOW)
	for row in fight.bursts:
		var t=row[2]
		var p=game.cam.unproject_position(Vector3(row[0].x,1.08,row[0].y))
		var col=Color("ff694b") if row[3] else GLOW
		if row[1]==0:
			label("未命中",p-Vector2(0,32+87*t),21,Color(GLOW,1.-smoothstep(.36,.59,t)))
			continue
		if t<.2:
			for k in 9:
				var d=Vector2.RIGHT.rotated(k*2.4)
				draw_line(p+d*t*153,p+d*(t*153+10),Color(col,1.-t*5.),2,true)
		label("-%d"%row[1],p-Vector2(-24,28+110*t),24,Color(col,1.-smoothstep(.36,.59,t)))
