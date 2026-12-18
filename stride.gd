extends Node3D
## Sheet-space poses use a two-unit character. Only the root changes size.
enum Mode { IDLE, WALK, RUN }
const MODEL_SCALE=.7824
const THIGH=.265
const CALF=.24
const ANKLE=.082
const HIP=.587
const FLOOR=.012
var rig := preload("res://art/fighter.glb").instantiate()
var chest:Node3D
var head:Node3D
var shorts:Node3D
var legs=[]
var arms=[]
var mode=Mode.IDLE
var phase:=0.
var time:=0.
var weight:=0.
var effort:=0.
var guard:=0.
var twist:=0.
var prev_heading:=0.

func _ready():
	add_child(rig)
	chest=rig.get_node("Chest")
	head=rig.get_node("Head")
	head.reparent(chest)
	shorts=rig.get_node("Shorts")
	for s in ["L","R"]:
		var leg=rig.get_node("Thigh"+s)
		var shin=rig.get_node("Shin"+s)
		var foot=rig.get_node("Foot"+s)
		foot.reparent(shin)
		shin.reparent(leg)
		legs.append([leg,shin,foot])
		var arm=rig.get_node("Shoulder"+s)
		var elbow=rig.get_node("Elbow"+s)
		var fist=rig.get_node("Fist"+s)
		fist.reparent(elbow)
		elbow.reparent(arm)
		arm.reparent(chest)
		arms.append([arm,elbow,fist])
	rig.scale=Vector3.ONE*MODEL_SCALE
	animate(0.,0.)

# Solve from the ankle back up to the hip. Positive Z is the facing direction.
func plant(i:int,forward:float,lift:float,roll:float,spread:float):
	var side=2.*i-1.
	var leg:Node3D=legs[i][0]
	var shin:Node3D=legs[i][1]
	var foot:Node3D=legs[i][2]
	var down=HIP-ANKLE+(rig.position.y-FLOOR)/MODEL_SCALE-lift
	var side_angle=atan2(spread,down)
	var vertical=Vector2(spread,down).length()
	var r=clampf(Vector2(forward,vertical).length(),.11,THIGH+CALF-.0001)
	var bend=acos(clampf((r*r-THIGH*THIGH-CALF*CALF)/(2.*THIGH*CALF),-1.,1.))
	var pitch=-atan2(forward,vertical)-atan2(CALF*sin(bend),THIGH+CALF*cos(bend))
	leg.basis=Basis(Vector3.BACK,side*side_angle)*Basis(Vector3.RIGHT,pitch)
	shin.rotation.x=bend
	foot.basis=(leg.basis*shin.basis).transposed()*Basis(Vector3.UP,side*.17)*Basis(Vector3.RIGHT,roll)

func posture(height:float,lean:float,yaw:float,sway:float):
	rig.position.y=FLOOR+height*MODEL_SCALE
	chest.rotation=Vector3(lean,yaw,sway)
	shorts.rotation=Vector3(0.,yaw*.34,sway*.42)
	head.rotation=Vector3(-.385-lean*.8,-yaw*.81+twist,-sway*.8)

func arm_pose(i:int,pitch:float,spread:float,bend:float,yaw:float,wrist:float):
	var side=2.*i-1.
	var arm:Node3D=arms[i][0]
	var elbow:Node3D=arms[i][1]
	var fist:Node3D=arms[i][2]
	arm.rotation=Vector3(pitch,yaw,side*spread)
	elbow.rotation.x=bend
	fist.rotation=Vector3(-.06,0.,side*wrist)

func animate(distance:float,dt:float):
	time+=dt
	var speed=distance/maxf(.00001,dt)
	mode=Mode.IDLE if speed<.05 else (Mode.WALK if speed<3.3 else Mode.RUN)
	weight=move_toward(weight,float(mode!=Mode.IDLE),dt*10.)
	effort=move_toward(effort,float(mode==Mode.RUN),dt*8.)
	guard=move_toward(guard,0.,dt*(4. if mode!=Mode.IDLE else 1.55))
	# Track the turn with a small follow-through from the head.
	twist=clampf(twist-angle_difference(prev_heading,rotation.y)*.22,-.17,.17)*exp(-dt*13.)
	prev_heading=rotation.y
	var cycle=lerpf(1.1,1.98,effort)
	phase=fposmod(phase+distance/cycle,1.)
	var contact=lerpf(.406,.204,effort)
	var swing=cos(TAU*(phase+.25-.5*contact))*weight
	var step_time=fposmod(phase,.5)
	var stance=step_time/contact
	var rise=sin(PI*stance) if stance<1. else sin(PI*(step_time-contact)/(.5-contact))
	var bounce=lerpf(.067,.038,effort) if stance<1. else lerpf(.006,.093,effort)
	var breath=sin(time*2.94)
	var height=lerpf(-.016,lerpf(-.094,-.082,effort)+rise*rise*bounce,weight)-guard*.041
	rig.rotation=Vector3.ZERO
	rig.position.x=.014*weight*sin(TAU*phase)
	rig.position.z=0.
	chest.position=Vector3(0.,.673+.007*breath*(1.-weight),0.)
	posture(height,.012+weight*(.076+.147*effort)+.013*breath,
			-.216*swing-.14*guard,.05*weight*sin(TAU*phase))
	for i in 2:
		var side=2.*i-1.
		var t=fposmod(phase+i*.5,1.)
		# Keep the support foot fixed as the body advances. The return arc
		# lifts the heel first, then unfolds the knee for the next contact.
		var u=clampf((t-contact)/(1.-contact),0.,1.)
		var span=cycle*contact/MODEL_SCALE
		var step=span*(.5-t/contact if t<contact else smoothstep(.02,.93,u)-.5)
		var rise_arc=sin(PI*u)
		var lift=rise_arc*lerpf(.128,.242,effort)*(1.+.14*cos(PI*u))
		var roll=rise_arc*(.31+.53*effort)*cos(PI*u)
		plant(i,lerpf(-side*(.029+.091*guard),step,weight),lift*weight,roll*weight,
			lerpf(.064+.014*guard,.007,weight))
		var drive=-side*swing
		var pitch=.035+drive*lerpf(.52,.82,effort)
		arm_pose(i,lerpf(pitch,-.18,guard),.48-.27*weight+.016*breath,
			lerpf(-.13-.37*weight-.73*effort,-1.71,guard),-side*guard*.22,.12*guard)

func punch(t:float,lead:int):
	# Chamber, transfer weight, extend at 220 ms, then fold back into guard.
	var ready=smoothstep(0.,.081,t)
	var chamber=smoothstep(0.,.109,t)*(1.-smoothstep(.104,.208,t))
	var hit=smoothstep(.09,.22,t)*(1.-smoothstep(.24,.429,t))
	var settle=1.-smoothstep(.36,.48,t)
	var pose=ready*settle
	if pose<=0.: return
	guard=maxf(guard,pose)
	var dip=.067*chamber+.03*hit
	var yaw=lead*(.57*hit-.35*chamber)
	var base_y=(rig.position.y-FLOOR)/MODEL_SCALE
	rig.position.x=lerpf(rig.position.x,lead*(.04*chamber-.026*hit),pose)
	rig.position.z=.081*hit
	posture(lerpf(base_y,-.046-dip,pose),lerpf(chest.rotation.x,-.097*chamber-.068*hit,pose),
		lerpf(chest.rotation.y,yaw,pose),lead*.053*hit)
	head.rotation.x+=.066*hit
	for i in 2:
		var side=2.*i-1.
		var striking=side==-lead
		var arm:Node3D=arms[i][0]
		var elbow:Node3D=arms[i][1]
		var fist:Node3D=arms[i][2]
		var step=-side*.111
		plant(i,lerpf(-side*(.029+.091*guard),step-.081*hit,pose),
			.031*hit if i==1 else 0.,.13*hit if i==1 else 0.,.078)
		var pitch=-.24+.21*hit
		var bend=-1.83
		var spread=.37
		var turn=-side*.25
		if striking:
			pitch=lerpf(.28+.26*chamber,-1.46,hit)
			bend=lerpf(-1.74,-.157,hit)
			spread=lerpf(.42,.025,hit)
			turn=side*(.39*hit-.09)
		arm_pose(i,lerpf(arm.rotation.x,pitch,pose),lerpf(absf(arm.rotation.z),spread,pose),
			lerpf(elbow.rotation.x,bend,pose),lerpf(arm.rotation.y,turn,pose),
			lerpf(absf(fist.rotation.z),.15+(.92*hit if striking else 0.),pose))

func flinch(amount:float):
	guard=0.
	posture(-.016-.075*amount,-.4*amount,.133*amount,.075*amount)
	head.rotation.x-=.16*amount
	for i in 2:
		var side=2.*i-1.
		plant(i,-side*.034,0.,0.,.067)
		arm_pose(i,-.38*amount,.42+.34*amount,-.13-.63*amount,0.,.22*amount)

func fall(t:float):
	guard=0.
	var collapse=smoothstep(0.,.235,t)
	var roll=smoothstep(.12,.56,t)
	var settle=sin(PI*smoothstep(.48,.69,t))
	posture(-.016-.106*collapse+.55*roll+.045*settle,-.12*collapse,.044*roll,.041*collapse)
	rig.rotation.z=1.49*roll
	for i in 2:
		plant(i,-.04+.075*i,.018*i*roll,0.,.053)
		legs[i][0].rotation=legs[i][0].rotation.lerp(Vector3(-.88+.37*i,0.,-.14),roll)
		legs[i][1].rotation.x=lerpf(legs[i][1].rotation.x,1.28,roll)
		legs[i][2].rotation.x=lerpf(legs[i][2].rotation.x,-.22,roll)
		arm_pose(i,-.38*collapse,.37+.41*roll,-.61*collapse,0.,0.)
	# Lift the lower shoulder and foot as the body rolls onto its side.
	rig.position.y+=MODEL_SCALE*.064*sin(PI*roll)
