#version 300 es
// modalità Riposo: colori caldi e un poco più scuri (lo applica Hyprland a tutto lo schermo)
precision highp float;
in vec2 v_texcoord;
uniform sampler2D tex;
layout(location = 0) out vec4 fragColor;
void main() {
    vec4 p = texture(tex, v_texcoord);
    fragColor = vec4(p.rgb * vec3(0.98, 0.82, 0.60), p.a);
}
