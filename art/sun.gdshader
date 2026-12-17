shader_type spatial;
render_mode unshaded, cull_disabled;
uniform bool cutout = false;

// Blender stores linear vertex colours. Light each facet before interpolation.
void vertex() {
	vec3 n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	float day = max(dot(n, normalize(vec3(0.0, 0.85, 0.52))), 0.0);
	vec3 tint = mix(vec3(0.74,0.78,0.88), vec3(1.06,1.045,1.0), day);
	vec3 paint = pow(max(COLOR.rgb, vec3(0.0)), vec3(0.4545)) * tint;
	paint += vec3(0.038,0.018,0.04) * (1.0-day);
	COLOR.rgb = OUTPUT_IS_SRGB ? paint : pow(paint, vec3(2.2));
}
void fragment() {
	if (cutout) {
		float d = length((SCREEN_UV - vec2(0.5))*VIEWPORT_SIZE/VIEWPORT_SIZE.y);
		if (d < 0.135) { discard; }
	}
	ALBEDO = COLOR.rgb;
}
