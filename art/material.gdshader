shader_type spatial;
render_mode unshaded,cull_disabled;

uniform sampler2D grain : repeat_enable,filter_linear_mipmap;
uniform sampler2D stones : repeat_enable,filter_linear_mipmap;
uniform sampler2D soil : repeat_enable,filter_linear_mipmap;
uniform sampler2D shadows : repeat_disable, filter_linear;
uniform sampler2D horizon : repeat_enable,filter_linear;
uniform vec4 sources[22];
uniform vec2 hero;
uniform float facing;
uniform float detail;
uniform int kind;
uniform vec4 beasts[4];
uniform float flash;
varying vec3 point;
varying vec3 norm;
varying vec3 hot;
varying float finish;
varying vec3 local_p;

void vertex(){
	// Blender's U offset identifies wall hangings and free standards.
	// Keep the pole still, and move the furthest edge the most.
	if(kind==1 && UV.x>1.5){
		float loose=step(3.5,UV.x);
		float u=UV.x-2.-2.*loose;
		float depth=clamp(UV.y,0.,1.);
		vec3 base=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
		float phase=dot(base.xz,vec2(.38,.27));
		float ripple=TIME*4.6-phase-5.6*depth-1.7*u;
		float wind=sin(TIME*2.43-phase-2.9*depth);
		float flap=sin(ripple);
		float curve=depth*depth;
		float side=(.115+.076*wind+.041*flap)*curve;
		float outflow=depth*(.074+.052*wind+.052*flap);
		VERTEX.x+=side*(.68+.98*loose);
		VERTEX.y+=curve*(.055+.038*flap+.045*wind);
		VERTEX.z+=outflow*(1.+loose);
		NORMAL=normalize(NORMAL+vec3(.22*depth*cos(ripple),.18*depth*wind,0.));
	}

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
		if (kind==3) light *= 1.26;
		if(kind==1){
			// Broad sky fill and a warm key light for the painted daylight palette.
			light=vec3(.463,.412,.419)+vec3(.245,.288,.31)*sky+
				vec3(.466,.455,.347)*direct;
			light*=.79+.21*h;
			// Bright planes on top, cooler contact colour on the shaded side.
			light+=vec3(.072,.069,.003)*smoothstep(.72,1.,direct);
			if(c.g>c.r*1.07 && c.g>c.b*1.1) {
				light+=vec3(.07,.081,.011)*sky;
			}
		}
		for (int i=0;i<22;i++) {
			vec3 diff=sources[i].xyz-point;
			float d=dot(diff,diff);
			if (d>=33.) continue;
			float glow=(1.-d/33.)/(1.+d*.38);
			hot += vec3(1.,.43,.105)*glow*sources[i].w*(.94+.08*sin(TIME*9.+float(i)))*(.26+max(0.,dot(norm,normalize(diff))));
		}
		COLOR.rgb=c*(light+hot*2.5)+vec3(.08,.088,.1)*rim*sky;
		if(kind==3 && c.r>.96 && c.g>.25) COLOR.rgb=c*1.45;
	}
}

// Distances are in world metres and remain fixed as the camera zooms.
float pool_distance(vec2 p) {
	vec2 q=vec2(max(0.,abs(p.x)-4.47),p.y+10.94);
	return length(q)-1.40;
}
vec3 water(vec2 p,float bank) {
	vec2 w=vec2(p.x*.58,p.y);
	float ripple=texture(grain,w*.19+vec2(.019,.014)*TIME).r-.5;
	float line=sin(w.y*15.+TIME*1.5+ripple*6.9+1.6*sin(w.x*3.+TIME*.6));
	float glint=smoothstep(.929,1.,line)*smoothstep(.008,.134,ripple);
	vec3 base=mix(vec3(.075,.602,.91),vec3(.22,.84,.865),.9*exp(-.47*bank));
	float shore=1.-smoothstep(.038,.129,abs(bank-.215+.46*ripple));
	return base+vec3(.23,.106,.051)*ripple+vec3(.69,.84,.93)*(.53*glint+.61*shore);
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
		// Keep the southern path connected as it bends away from the plaza.
		float south=abs(p.x+.67*sin(p.y*.56));
		avenue=min(avenue+smoothstep(8.,14.,p.y)*4.,south+max(0.,-p.y));
		avenue=max(avenue,max(abs(p.x),-p.y)-18.);
		float edge=min(avenue-1.69,length(road)-4.01);
		edge=min(edge,max(abs(p.x+.16*sin(.87*p.y))-1.27,p.y+1.));
		edge=max(edge,p.y-33.72+.106*p.x*p.x+5.1*n.x);
		vec3 a=texture(soil,p*.126).rgb;
		vec2 uv=vec2(p.x-p.y,p.x+p.y)*.067;
		vec3 b=texture(stones,uv).rgb;
		float erosion=smoothstep(-.3,.32,edge+1.21*(n.x+n.y)+(a.r-.5)*1.32);
		c=mix(b,a,erosion);
		// A tiled sun and petals set into the centre of the square.
		float radius=length(p);
		if(radius<3.88){
			float angle=atan(p.y,p.x+.0001);
			float petal=1.88+.46*cos(8.*angle);
			float inlay=min(abs(radius-3.55)-.14,abs(radius-2.92)-.045);
			inlay=min(inlay,min(abs(radius-petal)-.063,abs(radius-1.)-.075));
			float line=1.-smoothstep(.0,.05,inlay);
			vec3 border=mix(vec3(.91,.65,.29),vec3(.37,.71,.66),step(3.2,radius));
			c=mix(c,b*border*1.18,line*.89);
			c*=1.-.164*(1.-smoothstep(.0,.048,abs(inlay-.022)));
		}
		float ao=texture(shadows,p/80.+.5).r;
		c*=ao*(1.+n.x*.41+n.z*.4)*vec3(.99,1.,1.02);
		float outer=max(abs(p.x)-23.43,abs(p.y)-23.65);
		outer=min(outer,max(abs(p.x)-12.67,max(p.y-44.72,23.-p.y)));
		// Islands support the outlying orchard and the house beyond the gate.
		vec2 island=p-vec2(16.94,29.1);
		outer=min(outer,length(island)-5.25);
		outer=min(outer,max(abs(p.x)-26.,abs(p.y)-22.));
		outer=min(outer,max(abs(p.x)-13.57,max(p.y-44.62,26.-p.y)));
		float bank=max(outer+.31*sin(p.y*.79)+n.r,-pool_distance(p));
		if(bank>0.){
			c=water(p,bank);
			if(p.y< -26.){
				float coast=-p.y-26.75;
				vec2 sky_uv=vec2(p.x/58.+.5,clamp(1.-coast*.091,.005,.996));
				vec3 vista=mix(vec3(.091,.622,.976),texture(horizon,sky_uv).rgb,smoothstep(.016,.104,sky_uv.y));
				c=mix(c,vista,smoothstep(-.14,.11,coast+.21*sin(p.x*1.33)));
			}
		}
		vec2 rel=p-hero;
		float reach=length(rel);
		c*=1.+.045*exp(-.34*reach);
		vec2 v=rel-vec2(.4,-.276);
		float d=length(vec2(dot(v,vec2(.82,-.57))*.55,dot(v,vec2(.57,.82))*1.65));
		c*=.33+.67*smoothstep(.12,.52,min(d,reach));
		vec2 delta=rel-vec2(sin(facing),cos(facing))*.4;
		float f=length(delta);
		c+=vec3(.025,.021,.012)*exp(-.49*f);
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
		} else if(finish<.96){
			// Long bark plates and narrow fissures, bending with knots.
			vec2 axis=vec2(local_p.x+.82*local_p.z,local_p.y);
			vec3 knot=texture(grain,axis*vec2(.34,.15)).rgb-.5;
			vec2 uv=axis*vec2(1.44,.135)+vec2(.24*knot.r+.052*knot.g,0.);
			vec3 ridges=texture(grain,uv).rgb;
			float split=1.-smoothstep(.21,.45,ridges.g+.23*knot.r);
			float moss=smoothstep(.46,.68,ridges.r+knot.r*.37)*(1.-smoothstep(.5,1.72,point.y));
			c*=clamp(1.12+.56*knot.g+.61*(ridges.r-.5)+.47*(ridges.b-.5)-.53*split,.39,1.66);
			c=mix(c,c*vec3(.89,1.29,.76),moss);
		}
		if(kind==1 && UV.x>1.5){
			// Woven spear-and-sun badge, sampled on the deforming cloth.
			float x=abs(UV.x-2.5-2.*step(3.5,UV.x));
			float v=UV.y;
			float diamond=abs(x+.94*abs(v-.409)-.237);
			float outline=abs(x+.94*abs(v-.409)-.293);
			float spear=max(x-.027*(1.18-v),abs(v-.455)-.326);
			float wing=abs(x+.94*abs(v-.395)-.128);
			float bands=min(abs(x-.421)-.021,abs(x-.364)-.006);
			float stamp=min(min(diamond-.029,outline-.007),min(spear,wing-.012));
			float seam=min(bands,abs(v-.952)-.01);
			float a=clamp(fwidth(UV.x)*.47,.002,.04);
			float gild=1.-smoothstep(-a,a,min(seam,stamp));
			float folds=.77+.24*cos(x*16.+v*2.5+.38*sin(TIME*4.6-v*6.));
			float value=clamp(COLOR.r*1.31+.51,.68,1.8);
			vec3 silk=mix(vec3(.048,.501,.548),vec3(1.,.834,.347),gild);
			c=silk*value*folds*(1.+.21*t.r+.125*t.b);
		}
	}
	if(kind==1 && abs(p.x)<1.61 && abs(p.y+10.94)<2.3 && point.y<.03){
		// The bridge deck sits just above the water plane.
		vec2 delta=(p-hero)*vec2(1.25,1.85);
		c*=.39+.61*smoothstep(.12,.716,length(delta));
	}
	if(kind==3) c+=vec3(.94,.27,.085)*flash;
	// Only distant scenery receives the daylight haze.
	float mist=smoothstep(22.6,34.5,max(abs(p.x),max(-p.y,p.y-22.)));
	c=mix(c,vec3(.78,.93,1.),.13*mist);
	c*=1.-.075*smoothstep(.37,1.15,dist);
	// Reduce contrast in the enlarged paving behind the character.
	if((kind==0 || kind==1) && detail>0.){
		vec2 rel=p-hero;
		float contact=exp(-dot(rel*vec2(3.4,5.4),rel*vec2(3.4,5.4)));
		float floor_fade=1.-smoothstep(.10,.52,point.y);
		c=mix(c,vec3(.537,.741,.632)*(1.-.7*contact),detail*.93*floor_fade);
	}
	ALBEDO=OUTPUT_IS_SRGB ? c : pow(c,vec3(2.2));
}
