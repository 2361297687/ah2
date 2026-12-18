shader_type spatial;
render_mode unshaded, cull_disabled;
uniform highp sampler2D motion : repeat_disable, filter_nearest;
uniform int key_count;
uniform int low_offset;
uniform vec4 frames;
uniform vec4 blend;
uniform bool blink;
uniform float flash;
uniform float detail;
uniform vec2 hero;
varying vec3 normal_world;
varying float surface;
varying float rest_height;

vec4 fetch_pose(int n) {
	return texelFetch(motion,ivec2(n % 2048,n / 2048),0);
}
void sample_pose(int idx, out vec3 pos, out vec3 norm) {
	vec4 hi=fetch_pose(idx);
	vec4 lo=fetch_pose(idx+low_offset);
	pos=(hi.rgb*256.+lo.rgb)*(4./257.)-2.;
	vec2 f=vec2(hi.a,lo.a)*2.-1.;
	norm=vec3(f,1.-abs(f.x)-abs(f.y));
	norm.xy-=clamp(-norm.z,0.,1.)*sign(norm.xy);
	norm=normalize(norm);
}
void vertex(){
	surface=UV.x;
	rest_height=VERTEX.y;
	if(surface<.5 && blend.w>0.){
		vec4 weights=vec4(1.-blend.x,blend.x,1.-blend.y,blend.y)*vec4(vec2(1.-blend.z),vec2(blend.z));
		vec3 p=vec3(0.),n=vec3(0.);
		for(int j=0;j<4;j++){
			if(weights[j]>0.){
				vec3 q,r;
				sample_pose(VERTEX_ID*key_count+int(frames[j]),q,r);
				p+=q*weights[j];
				n+=r*weights[j];
			}
		}
		VERTEX=mix(VERTEX,p,blend.w);
		NORMAL=normalize(mix(NORMAL,n,blend.w));
	}
	if((blink && surface==3.) || (!blink && surface==5.)) VERTEX=vec3(0.);
	normal_world=normalize(MODEL_NORMAL_MATRIX*NORMAL);
	// Use a 7-degree portrait elevation, easing to the sheet's 5.84 degrees.
	// This rotates the 3D mesh about its feet; depth testing stays enabled.
	vec3 point=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	vec2 rel=vec2(point.y,point.z-hero.y);
	float pitch=radians(23.+1.16*detail);
	float s=sin(pitch),c=cos(pitch);
	vec2 rotated=mat2(vec2(c,-s),vec2(s,c))*rel;
	// Keep the real depth against the hound and architecture. Only the
	// projected silhouette changes. Clamp the toes just above the floor.
	vec2 view_axis=vec2(.5,.8660254);
	float depth=dot(rel-rotated,view_axis);
	vec2 offset=rotated-rel+view_axis*max(depth,.016-2.*rotated.x);
	mat3 basis=mat3(MODEL_MATRIX);
	VERTEX+=transpose(basis)*vec3(0.,offset)/dot(basis[0],basis[0]);
}
float soft_light(vec3 n,vec3 l){
	float d=dot(n,l);
	return .5*(d+sqrt(.13+d*d));
}
void fragment(){
	vec3 n=normalize(normal_world);
	if(n.z<0.) n=-n;
	float key=soft_light(n,vec3(-.46,.65,.60));
	float fill=soft_light(n,vec3(.74,.4,.54));
	float rim=soft_light(n,vec3(.18,.82,-.54));
	float edge=pow(clamp(1.-n.z,0.,1.),3.);
	bool hair=abs(surface-2.)<.1;
	bool skin=surface<1.5 && COLOR.g>.66;
	float ambient=hair?.39:(skin?.54:.29);
	float light=ambient+key*.505+fill*.36+rim*.26+edge*.07;
	float k=pow(clamp(dot(n,vec3(-.32,.506,.80)),0.,1.),hair?17.:10.);
	float shine=(hair?.035:(skin?.029:.009))*k+edge*(hair?.056:.024)*(.2+rim);
	vec3 pigment=pow(COLOR.rgb,vec3(2.2));
	vec3 color=surface>2.5?pigment*(.90+.12*key):pigment*light+vec3(.9,.84,1.)*shine;
	// Close shots use the soft light of the Blender portrait. Occlusion
	// is baked once per vertex and follows the skinned mesh in motion.
	if(detail>0.){
		float shade=COLOR.a;
		float soft=.43+key*.485+fill*.32+rim*.23;
		if(skin && surface<.5){
			// Contact shadow below the head and above the calves.
			soft*=1.-.175*smoothstep(.85,1.03,rest_height);
			soft*=1.-.21*smoothstep(.20,.315,rest_height)*(1.-smoothstep(.32,.39,rest_height));
		}
		if(hair) soft=.30+key*.59+fill*.412+rim*.255;
		vec3 studio=surface>2.5?pigment*(.95+.13*key):pigment*soft+vec3(1.,.92,1.)*shine*.75;
		if(skin) studio*=vec3(1.063,.974,1.01);
		studio*=1.-shade*(hair?.42:(skin?.65:.54));
		color=mix(color,studio,detail);
	}
	vec3 srgb=pow(max(color,vec3(.0)),vec3(1./2.2))+vec3(.94,.27,.085)*flash;
	ALBEDO=OUTPUT_IS_SRGB?srgb:pow(srgb,vec3(2.2));
}
