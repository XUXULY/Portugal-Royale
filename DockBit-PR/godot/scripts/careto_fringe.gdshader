shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform vec4 tint : source_color = vec4(0.7,0.1,0.08,1.0);
uniform sampler2D fiber_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fiber_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 bend = vec3(0.0);
uniform float rough = 0.94;
void vertex() {
	// Each strand's UV2.x is its normalized length: zero at the sewn root.
	// World-acceleration-driven solver supplies local bend for each batch.
	float t = clamp(UV2.x,0.0,1.0);
	VERTEX += bend * t*t;
}
void fragment() {
	ALBEDO = tint.rgb * texture(fiber_color,UV).rgb;
	NORMAL_MAP = texture(fiber_normal,UV).rgb;
	NORMAL_MAP_DEPTH = 0.55;
	ROUGHNESS = rough;
	SPECULAR = 0.17;
}
