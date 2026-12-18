extends Node3D
## A single uniformly scaled 3D figure. The clip rows come from source/hero/bake.py.
enum Mode { IDLE, WALK, RUN }
const Combat := preload("res://combat.gd")
const Reaction := preload("res://reaction.gd")
const MODEL_SCALE := .798
const FLOOR := .012
const WALK := 1
const RUN := WALK + 24
const RUN_SAMPLES := 32
const WALK_STRIDE := 1.16
const RUN_STRIDE := 2.50
const PUNCH := RUN + RUN_SAMPLES
const HURT := PUNCH + 48
const KEYS := HURT + 27
const ATLAS_WIDTH := 2048
var rig := Node3D.new()
var body := MeshInstance3D.new()
var head := MeshInstance3D.new()
var paint := ShaderMaterial.new()
var heads: Array[Transform3D] = []
var atlas: ImageTexture
var mode := Mode.IDLE
var phase := 0.
var time := 0.
var weight := 0.
var effort := 0.
var detail := 0.
var guard := 0.
var guard_frame := PUNCH
var walk_pair := Vector3.ZERO
var run_pair := Vector3.ZERO
var hit_side := false

func _mesh(data: StreamPeerBuffer) -> ArrayMesh:
	var count := data.get_u32()
	var indices := data.get_u32()
	var values: PackedFloat32Array = data.get_data(count*44)[1].to_float32_array()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var tags := PackedVector2Array()
	for i in range(0, values.size(), 11):
		points.append(Vector3(values[i],values[i+1],values[i+2]))
		normals.append(Vector3(values[i+3],values[i+4],values[i+5]).normalized())
		colors.append(Color(values[i+6],values[i+7],values[i+8],values[i+10]))
		tags.append(Vector2(values[i+9],0))
	arrays[Mesh.ARRAY_VERTEX]=points
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_COLOR]=colors
	arrays[Mesh.ARRAY_TEX_UV]=tags
	arrays[Mesh.ARRAY_INDEX]=data.get_data(indices*4)[1].to_int32_array()
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return mesh

func _ready():
	var file := FileAccess.open("res://art/fighter.bin",FileAccess.READ)
	var header := file.get_buffer(4).get_string_from_ascii()
	var size := file.get_32()
	var stream := StreamPeerBuffer.new()
	stream.data_array=file.get_buffer(file.get_length()-8).decompress(size,FileAccess.COMPRESSION_DEFLATE)
	assert(header=="AH11" and stream.get_size()==size)
	body.mesh=_mesh(stream)
	head.mesh=_mesh(stream)
	var frames := stream.get_u32()
	assert(frames==KEYS)
	for i in frames:
		var v: PackedVector3Array = stream.get_data(48)[1].to_vector3_array()
		heads.append(Transform3D(Basis(v[1],v[2],v[3]),v[0]))
	var pixels: PackedByteArray = stream.get_data(stream.get_available_bytes())[1]
	var height := pixels.size() / (ATLAS_WIDTH*4)
	atlas=ImageTexture.create_from_image(Image.create_from_data(ATLAS_WIDTH,height,false,Image.FORMAT_RGBA8,pixels))
	paint.shader=preload("res://art/fighter.gdshader")
	paint.set_shader_parameter("motion",atlas)
	paint.set_shader_parameter("key_count",frames)
	paint.set_shader_parameter("low_offset",frames*body.mesh.surface_get_array_len(0))
	add_child(rig)
	rig.scale=Vector3.ONE*MODEL_SCALE
	for part in [body,head]:
		rig.add_child(part)
		part.material_override=paint
		part.extra_cull_margin=1.
		part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	animate(0.,0.)

func _pair(start:int, cursor:float, length:int) -> Vector3:
	var k := floori(cursor)
	return Vector3(start+k,start+(k+1)%length,cursor-k)

func _sample(pair:Vector3) -> Transform3D:
	return heads[int(pair.x)].interpolate_with(heads[int(pair.y)],pair.z)

func _pose(first:Vector3,second:Vector3,mix_weight:float,amount:float,closed:=false):
	paint.set_shader_parameter("frames",Vector4(first.x,first.y,second.x,second.y))
	paint.set_shader_parameter("blend",Vector4(first.z,second.z,mix_weight,amount))
	paint.set_shader_parameter("blink",closed)
	var pose := _sample(first).interpolate_with(_sample(second),mix_weight)
	head.transform=heads[0].interpolate_with(pose,amount)
	# Reproduce the relaxed pose of the Blender sheet in a close-up.
	# Fade the offset out of the two mesh nodes as soon as an action begins.
	var rest := (1.-amount)*detail
	body.rotation.y=-.102*rest
	if rest>0.:
		head.rotate_y(-.023*rest)
		head.rotate_x(-.0147*rest)

func animate(distance:float,dt:float):
	time+=dt
	var speed := distance/maxf(.00001,dt)
	mode=Mode.IDLE if speed<.05 else (Mode.WALK if speed<3.3 else Mode.RUN)
	weight=move_toward(weight,float(mode!=Mode.IDLE),dt*10.)
	effort=move_toward(effort,float(mode==Mode.RUN),dt*8.)
	guard=move_toward(guard,0.,dt*4.)
	# Advance by distance even on partial navigation steps. Keep the same
	# supporting foot when crossing the joystick's walk/run threshold.
	# Use the current speed band immediately. Blending stride lengths
	# would play the first steps too fast on a standing start.
	var stride := RUN_STRIDE if mode==Mode.RUN else WALK_STRIDE
	phase=fposmod(phase+distance/stride,1.)
	walk_pair=_pair(WALK,24.*phase,24)
	run_pair=_pair(RUN,RUN_SAMPLES*phase,RUN_SAMPLES)
	rig.rotation=Vector3.ZERO
	rig.position=Vector3.UP*FLOOR
	if guard>0.:
		var gait := run_pair if effort>.5 else walk_pair
		_pose(gait,Vector3(guard_frame,guard_frame,0),guard,lerpf(weight,1.,guard))
	else:
		_pose(walk_pair,run_pair,smoothstep(0.,1.,effort),weight)
	head.position.y+=.006*sin(time*2.94)*(1.-weight)*(1.-guard)

func punch(t:float,lead:int):
	# Split the two preview strikes at guard. Match extension to combat.IMPACT.
	var lead_hand := lead==1
	var start := 0. if lead_hand else 21.
	var contact := 13. if lead_hand else 29.
	var end := 21. if lead_hand else 48.
	var cursor := lerpf(start,contact,clampf(t/Combat.IMPACT,0.,1.))
	if t>Combat.IMPACT:
		cursor=lerpf(contact,end,clampf((t-Combat.IMPACT)/(Combat.PERIOD-Combat.IMPACT),0.,1.))
	guard_frame=PUNCH+21 if lead_hand else PUNCH
	var attack := _pair(PUNCH,cursor,48)
	guard=maxf(guard,smoothstep(0.,.065,t))
	_pose(run_pair if effort>.5 else walk_pair,attack,guard,lerpf(weight,1.,guard))

func flinch(elapsed:float):
	guard=0.
	var u := clampf(elapsed/Reaction.DURATION,0.,1.)
	var peak := minf(1.,u/.20)
	var release := maxf(0.,(u-.20)/.80)
	var first := HURT+10 if hit_side else HURT
	var cursor := 2.6+1.4*peak+release*(12. if hit_side else 5.)
	var hit := _pair(first,cursor,17 if hit_side else 10)
	_pose(hit,hit,0.,1.-smoothstep(.70,1.,u),u>.085 and u<.53)

func fall(t:float):
	guard=0.
	var hit := _pair(HURT+10,4.*smoothstep(0.,.11,t),17)
	_pose(hit,hit,0.,1.,true)
	var roll := smoothstep(.11,.56,t)
	rig.rotation.z=roll*PI*.5
	# Rotate onto the side, then let the head settle on the terrain.
	rig.position.y=FLOOR+MODEL_SCALE*(.671*sin(roll*PI*.5)+.045*sin(PI*smoothstep(.48,.69,t)))
