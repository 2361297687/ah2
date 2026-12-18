shader_type canvas_item;
uniform vec3 dye;
uniform float fill=1.;
void fragment(){
	vec2 p=UV*2.-1.;
	float r=length(p);
	if(r>=1.) discard;
	float z=sqrt(max(0.,1.-r*r));
	float shade=clamp(.45-.39*p.y+.1*p.x+.19*sin(p.x*6.+p.y*2.+TIME)*p.y,0.,1.);
	vec3 base=dye*shade*z*1.53;
	base+=dye*vec3(.8,1.,1.)*exp(-5.*length((p-vec2(-.18,.64))*vec2(.65,1.)));
	base+=vec3(.78,.831,1.)*pow(max(dot(vec3(p,z),normalize(vec3(.35,-.32,.92))),0.),145.);
	base+=vec3(.28,.22,.21)*exp(-6.*length(p-vec2(.35,-.32)));
	base+=vec3(.22,.204,.173)*smoothstep(.53,.79,-p.y)*z;
	base+=vec3(.29,.27,.2)*smoothstep(.86,.988,r)*max(-p.y,0.);
	if (p.y<1.-fill*2.) base=base*.105+vec3(.048,.039,.05);
	COLOR=vec4(base,1.);
}
