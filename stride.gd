extends Node3D
## Local forward is +Z. Foot contact distance, not render time, drives the pose.
enum Mode { IDLE, WALK, RUN }
var mode = Mode.IDLE
var phase := 0.0
var weight := 0.0
var effort := 0.0
var time := 0.0
var rig := preload("res://art/fighter.glb").instantiate()

func _ready():
	add_child(rig)
	rig.get_node("Head").reparent(rig.get_node("Chest"))
	for s in ["L","R"]:
		rig.get_node("Shin"+s).reparent(rig.get_node("Thigh"+s))
		rig.get_node("Boot"+s).reparent(rig.get_node("Thigh"+s+"/Shin"+s))
		rig.get_node("Fist"+s).reparent(rig.get_node("Shoulder"+s))
		rig.get_node("Shoulder"+s).reparent(rig.get_node("Chest"))

func animate(distance: float,dt: float):
	time+=dt
	var speed=distance/maxf(.00001,dt)
	mode=Mode.IDLE if speed<.05 else (Mode.WALK if speed<3.3 else Mode.RUN)
	weight=move_toward(weight,float(mode!=Mode.IDLE),dt*11)
	effort=move_toward(effort,float(mode==Mode.RUN),dt*9)
	var stride=lerpf(1.23,2.14,effort)
	phase=fposmod(phase+distance/stride,1.)
	var swing=cos(TAU*(phase+.074))*weight
	var bob=-sin(TAU*(phase*2.-.14))*.028*weight
	rig.position.y=-.017+bob-.028*weight
	var chest=rig.get_node("Chest")
	chest.rotation=Vector3(.022+.16*effort+.012*sin(time*3),-.165*swing,-.044*swing)
	chest.position=Vector3(0.,.675+.007*sin(time*3),0.)
	# Face the elevated camera slightly and counter the shoulder swing.
	chest.get_node("Head").rotation=Vector3(-.352-.11*effort,.125*swing,.034*swing)
	for i in 2:
		var s="L" if i==0 else "R"
		var side=1.-2.*i
		var leg=rig.get_node("Thigh"+s)
		var shin=leg.get_node("Shin"+s)
		var boot=shin.get_node("Boot"+s)
		var arm=chest.get_node("Shoulder"+s)
		var t=fposmod(phase+i*.5,1.)
		var contact=lerpf(.452,.268,effort)
		var k=clampf((t-contact)/(1.-contact),0.,1.)
		var forward=stride*contact*(.5-t/contact if t<contact else smoothstep(0.,1.,k)-.5)
		var lift=sin(k*PI)*lerpf(.12,.224,effort)
		var z=lerpf(.11*side,forward,weight)
		var down=.495+rig.position.y-weight*lift
		var r=clampf(Vector2(z,down).length(),.12,.4949)
		var bend=acos(clampf((r*r-.265*.265-.23*.23)/(2.*.265*.23),-1.,1.))
		var pitch=-atan2(z,down)-atan2(.23*sin(bend),.265+.23*cos(bend))
		leg.rotation.x=pitch
		shin.rotation.x=bend
		boot.rotation.x=-pitch-bend+sin(k*TAU)*.39*weight
		arm.rotation.y=0.
		arm.rotation.x=.05+.052*side*(1.-weight)+side*swing*.72
		arm.rotation.z=-side*(.39-.155*weight)
		arm.get_node("Fist"+s).rotation.x=-.185-.94*effort

func punch(t:float,lead:int):
	var windup=smoothstep(0.,.12,t)
	var extension=smoothstep(.12,.22,t)
	var recover=1.-smoothstep(.25,.48,t)
	var guard=windup*recover
	var reach=extension*recover
	var chest=rig.get_node("Chest")
	chest.position.z=.012*reach
	chest.rotation.x-=.055*reach
	var head=chest.get_node("Head")
	head.rotation.x+=.04*reach
	head.rotation.y+=lead*(.24*guard-.54*reach)
	chest.rotation.y-=lead*(.33*guard-.89*reach)
	chest.position.y-=.041*guard
	for side in [1,-1]:
		var s="L" if side==1 else "R"
		var arm=chest.get_node("Shoulder"+s)
		var striking=side==lead
		var elbow=arm.get_node("Fist"+s)
		arm.rotation.x=lerpf(arm.rotation.x,.36 if striking else -.39,guard)
		arm.rotation.z=lerpf(arm.rotation.z,-side*.34,guard)
		elbow.rotation.x=lerpf(elbow.rotation.x,-1.78,guard)
		if striking:
			arm.rotation.x=lerpf(arm.rotation.x,-1.29,reach)
			elbow.rotation.x=lerpf(elbow.rotation.x,-.285,reach)
			arm.rotation.z+=side*.34*reach
			arm.rotation.y=-side*.21*reach
		else:
			arm.rotation.x+=reach*.5

func flinch(amount:float):
	var chest=rig.get_node("Chest")
	chest.rotation.x-=.36*amount
	chest.rotation.z+=.075*amount
	chest.position.y-=.04*amount
	for s in ["L","R"]:
		var arm=chest.get_node("Shoulder"+s)
		arm.rotation.x-=.31*amount
		arm.get_node("Fist"+s).rotation.x-=.51*amount
