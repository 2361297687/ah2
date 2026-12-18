shader_type spatial;
render_mode unshaded,cull_disabled;

uniform sampler2D grain : repeat_enable,filter_linear_mipmap;
uniform sampler2D stones : repeat_enable,filter_linear_mipmap;
uniform sampler2D soil : repeat_enable,filter_linear_mipmap;
uniform sampler2D shadows : repeat_disable, filter_linear;
uniform vec4 sources[22];
uniform vec2 hero;
uniform float facing;
uniform int kind;
uniform vec4 beasts[4];
uniform float flash;
varying vec3 point;
varying vec3 norm;
varying vec3 hot;
varying float finish;
varying vec3 local_p;

void vertex(){
	point=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	norm=normalize(MODEL_NORMAL_MATRIX*NORMAL);
	hot=vec3(0.);
	finish=COLOR.a;
	local_p=VERTEX;
	if (kind!=0) {
		vec3 L=normalize(vec3(-.54,.73,.36));
		vec3 c = pow(COLOR.rgb,vec3(.45455));
		float direct = max(0.,dot(norm,L));
		float sky=.5+.5*norm.y;
		float rim=pow(1.-abs(dot(norm,vec3(0.,.5,.866))),3.);
		vec3 light=vec3(.34,.36,.43)*sky+vec3(.24,.22,.207)+vec3(.62,.61,.59)*direct;
		float h=smoothstep(-.2,1.3,point.y);
		light *= .63+.37*h;
		if (kind==2){
			light*=1.07;
		}
		if (kind==3) light *= 1.26;
		for (int i=0;i<22;i++) {
			vec3 diff=sources[i].xyz-point;
			float d=dot(diff,diff);
			if (d>=33.) continue;
			float glow=(1.-d/33.)/(1.+d*.38);
			hot += vec3(1.,.43,.105)*glow*sources[i].w*(.94+.08*sin(TIME*9.+float(i)))*(.26+max(0.,dot(norm,normalize(diff))));
		}
		COLOR.rgb= c*(light+hot*2.5)+vec3(.08,.088,.1)*rim*sky;
		if(c.r>.96 && c.g>.25) COLOR.rgb=c*1.45;
	}
}

void fragment(){
	vec2 center=vec2(.5,.445);
	float dist=length((SCREEN_UV-center)*vec2(VIEWPORT_SIZE.x/VIEWPORT_SIZE.y,1.));
	vec2 p=point.xz;
	vec3 c;
	vec3 light=vec3(0.);
	if(kind==0) {
		vec3 n=texture(grain,p*.044).rgb-.5;
		vec2 road=p+1.38*n.xy;
		float avenue=min(abs(road.x-road.y),abs(road.x+road.y))*.707;
		avenue=mix(avenue,abs(p.x+.97*sin(p.y*.56)),smoothstep(6.,11.,p.y));
		float edge=min(avenue-2.4,length(road)-5.4);
		vec3 a=texture(soil,p*.126).rgb;
		vec2 uv=vec2(p.x-p.y,p.x+p.y)*.067;
		vec3 b=texture(stones,uv).rgb;
		float erosion=smoothstep(-1.75,.25,edge+(n.x+n.y)*1.16+a.r*2.);
		c=mix(b,a,erosion);
		float ao=texture(shadows,p/80.+.5).r;
		c*=ao*(.89+n.x*.41+n.z*.4)*vec3(.94,1.,1.06);
		vec2 rel=p-hero;
		float reach=length(rel);
		c*=1.+.22*exp(-.34*reach);
		vec2 v=rel-vec2(.4,-.276);
		float d=length(vec2(dot(v,vec2(.82,-.57))*.55,dot(v,vec2(.57,.82))*1.65));
		c*=.33+.67*smoothstep(.12,.52,min(d,reach));
		vec2 delta=rel-vec2(sin(facing),cos(facing))*.4;
		float f=length(delta);
		c+=vec3(.108,.086,.051)*exp(-.49*f);
		for(int i=0;i<22;i++){
			vec2 to=sources[i].xz-p;
			float d2=dot(to,to);
			float fire=sources[i].w*(.94+.07*sin(TIME*10.+float(i)))*max(0.,1.-d2/34.)/(1.+d2*.43);
			light+=fire*vec3(1.,.392,.085);
		}
		c+=light*(c*1.14+.108);
		if(p.y>23.) {
			for(int i=0;i<4;i++){
				vec2 offset=p-beasts[i].xy;
				float d=length(offset*vec2(1.,1.1));
				c*=1.-beasts[i].z*.81*(1.-smoothstep(.2,.96,d));
				c+=vec3(.87,.24,.053)*(1.-smoothstep(.014,.053,abs(d-.91)))*beasts[i].w;
			}
		}
	} else {
		vec3 t=texture(grain,(p+point.y*vec2(.38,.81))*.32).rgb-.5;
		c=COLOR.rgb*(.986+dot(t,vec3(.42,.31,.28)));
		// Vertex alpha encodes the finish, independent of the base pigment.
		if(finish<.4){
			vec3 eye=vec3(0.,.5,.866);
			vec3 n=normalize(norm);
			if(dot(n,eye)<0.) n=-n;
			float gold=step(.24,finish);
			vec3 alloy=mix(vec3(.75,.9,1.),vec3(1.,.68,.32),gold);
			float brightness=smoothstep(.07,.44,max(COLOR.r,COLOR.b));
			vec3 r=reflect(-eye,n);
			float fresnel=pow(1.-max(dot(eye,n),0.),3.);
			float sky=.16*smoothstep(.12,.47,r.y);
			float sun=.54*pow(max(dot(r,normalize(vec3(-.52,.76,.35))),0.),12.);
			float band=.29*exp(-12.*abs(r.y-.28));
			float fire=.32*pow(max(dot(r,normalize(vec3(.92,.33,-.17))),0.),6.);
			c=COLOR.rgb*(.78+.18*t.g)+(alloy*(sky+sun+band+.28*fresnel)+vec3(1.,.54,.18)*fire)*brightness;
		} else if(finish<.56){
			c=COLOR.rgb*(1.+.09*t.b);
		} else if(finish<.72){
			vec2 coords=vec2(local_p.x+local_p.z,local_p.y);
			vec3 timber=texture(grain,coords*vec2(1.8,.14)).rgb-.5;
			c=COLOR.rgb*(1.02+dot(timber,vec3(.47,.22,.17)));
		} else if(finish<.88){
			c*=1.+.37*t.r+.27*t.g;
		}
	}
	if(kind==3 || kind==2) c+=vec3(.94,.27,.085)*flash;
	float fog=smoothstep(.36,1.2,dist);
	float veil=texture(grain,p*.022+vec2(TIME*.002,0.)).r;
	c=mix(c,vec3(.244,.287,.31),fog*(.29+.34*veil));
	c*=1.0-.68*smoothstep(.27,1.06,dist);
	c+=vec3(.012,.016,.022)+vec3(.035,.044,.052)*smoothstep(.37,.78,veil)*smoothstep(.11,.54,dist);
	c=mix(c,vec3(.046,.051,.059),smoothstep(23.7,29.,max(abs(p.x),max(-p.y,p.y-22.))));
	ALBEDO=OUTPUT_IS_SRGB ? c : pow(c,vec3(2.2));
}
