shader_type spatial;
render_mode unshaded,blend_add,cull_disabled,depth_draw_never;
uniform sampler2D noise_map : repeat_enable;
void fragment(){
	vec2 p=UV-.5;
	vec2 f=vec2(p.x,p.y+.065);
	float glow=max(.0,1.-length(f)*2.);
	vec2 n=texture(noise_map,vec2(UV.x*.085,UV.y*.11+TIME*.096)).rg-.5;
	float w=abs(p.x+n.x*.064+.024*sin(13.*p.y+TIME*5.));
	float fire=max(.0,1.-length(vec2(w*11.,(p.y+.016)*5.5))+.52*n.y);
	float core=fire*fire*2.;
	ALBEDO=vec3(1.,.245,.027)*(glow*glow*.61+fire)+vec3(.9,.78,.28)*core;
	ALPHA=1.;
}
