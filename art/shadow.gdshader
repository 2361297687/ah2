shader_type spatial;
render_mode unshaded, depth_draw_never;
void fragment(){
	ALBEDO = vec3(0.24,0.12,0.19);
	ALPHA = (1.0 - smoothstep(0.1,0.5,length(UV-vec2(0.5)))) * 0.43;
}
