extends Node3D
## Local forward is +Z. Foot contact distance, not render time, drives the pose.
enum Mode { IDLE, WALK, RUN }
var mode = Mode.IDLE
var phase := 0.0
var weight := 0.0
var effort := 0.0
var time := 0.0
var rig := preload("res://art/sentinel.glb").instantiate()

func _ready():
	add_child(rig)
	for s in ["L","R"]:
		rig.get_node("Shin"+s).reparent(rig.get_node("Thigh"+s))
		rig.get_node("Boot"+s).reparent(rig.get_node("Thigh"+s+"/Shin"+s))
		rig.get_node("Glove"+s).reparent(rig.get_node("Shoulder"+s))
		rig.get_node("Shoulder"+s).reparent(rig.get_node("Chest"))
	rig.get_node("Mantle").reparent(rig.get_node("Chest"))

func animate(distance: float,dt: float):
	time+=dt
	var speed=distance/maxf(.00001,dt)
	mode=Mode.IDLE if speed<.05 else (Mode.WALK if speed<3.3 else Mode.RUN)
	weight=move_toward(weight,float(mode!=Mode.IDLE),dt*11)
	effort=move_toward(effort,float(mode==Mode.RUN),dt*9)
	var stride=lerpf(1.56,2.74,effort)
	phase=fposmod(phase+distance/stride,1.)
	var swing=cos(TAU*(phase+.074))*weight
	var bob=-sin(TAU*(phase*2.-.14))*.042*weight
	rig.position.y=-.044+bob-.03*weight
	var chest=rig.get_node("Chest")
	chest.rotation=Vector3(.043+.184*effort+.017*sin(time*3),-.205*swing,-.057*swing)
	chest.position.y=1.+.009*sin(time*3)
	chest.get_node("Mantle").rotation.x= .08+.26*weight+.16*effort+.066*sin(time*11)*weight
	for i in 2:
		var s="L" if i==0 else "R"
		var side=1.-2.*i
		var leg=rig.get_node("Thigh"+s)
		var shin=leg.get_node("Shin"+s)
		var boot=shin.get_node("Boot"+s)
		var arm=chest.get_node("Shoulder"+s)
		var t=fposmod(phase+i*.5,1.)
		var contact=lerpf(.53,.329,effort)
		var k=clampf((t-contact)/(1.-contact),0.,1.)
		var forward=stride*contact*(.5-t/contact if t<contact else smoothstep(0.,1.,k)-.5)
		var lift=sin(k*PI)*lerpf(.172,.39,effort)
		var z=lerpf(.11*side,forward,weight)
		var down=.827+rig.position.y-weight*lift
		var r=clampf(Vector2(z,down).length(),.22,.826)
		var bend=acos(clampf((r*r-.405*.405-.422*.422)/(2.*.405*.422),-1.,1.))
		var pitch=-atan2(z,down)-atan2(.422*sin(bend),.405+.422*cos(bend))
		leg.rotation.x=pitch
		shin.rotation.x=bend
		boot.rotation.x=-pitch-bend+sin(k*TAU)*.39*weight
		arm.rotation.x=.154+.106*side*(1.-weight)+side*swing*.47
		arm.rotation.z=-side*.076
		arm.get_node("Glove"+s).rotation.x=-.244-.54*effort
