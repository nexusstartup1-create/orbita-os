#version 440
// La fiamma del razzo degli aggiornamenti: morbida come i disegni 3D, col bordo che si muove e l'alone attorno.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float t;         // secondi
    float forza;     // 0 spenta · 1 in viaggio · di più durante una spinta
    float alone;     // quanta luce attorno
    float terra;     // quanto è lontano il suolo: lì la fiamma si apre e non passa oltre
};
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
float nube(vec2 p) { return n(p) * 0.6 + n(p * 2.1 + 7.3) * 0.28 + n(p * 4.3 + 1.7) * 0.12; }
void main() {
    // il riquadro è largo 2 e alto 2 lati di razzo; l'ugello sta a metà in largo e a 0.4 dall'alto
    vec2 p = vec2((qt_TexCoord0.x - 0.5) * 2.0, qt_TexCoord0.y * 2.0 - 0.4);
    float intera = 0.78 * forza + 0.02, lungo = min(intera, terra), corta = 1.0 - lungo / intera, v = p.y / lungo;
    float soffio = nube(vec2(p.x * 7.0, p.y * 6.0 - t * 7.5)) - 0.5, onda = nube(vec2(3.0, p.y * 3.2 - t * 4.2)) - 0.5;
    float x = abs(p.x + onda * 0.13 * v * forza);
    // larga appena sotto l'ugello, poi a punta
    float k = clamp(v, 0.0, 1.0);
    float largo = (0.072 + 0.075 * sin(3.14159 * min(1.0, k * 1.5 + 0.08)) * (1.0 - k)) * (1.0 - pow(k, 2.3)) * min(1.0, 0.55 + 0.45 * forza);
    largo = mix(largo, 0.075 + 0.30 * pow(k, 4.0), smoothstep(0.0, 0.45, corta));       // contro il suolo si allarga
    float d = largo + soffio * 0.075 * k - x;
    float corpo = smoothstep(-0.004, 0.013, d) * smoothstep(-0.012, 0.012, p.y) * (1.0 - smoothstep(0.90, 1.06, v)) * step(0.01, forza);
    float caldo = clamp(d / max(largo, 0.02), 0.0, 1.0) * 1.12 - k * 0.72 + soffio * 0.30;
    vec3 c = mix(vec3(0.98, 0.34, 0.07), vec3(1.0, 0.56, 0.12), smoothstep(-0.55, 0.02, caldo));
    c = mix(c, vec3(1.0, 0.80, 0.30), smoothstep(0.04, 0.36, caldo));
    c = mix(c, vec3(1.0, 0.97, 0.84), smoothstep(0.40, 0.74, caldo));
    // l'alone, senza gradini: un po' di grana li scioglie
    vec2 g = vec2(p.x, max(0.0, abs(p.y - lungo * 0.42) - lungo * 0.30));
    float r = length(g), luce = (exp(-r * 6.0) * 0.55 + exp(-r * 2.9) * 0.20) * alone * min(1.0, forza);
    vec2 b = min(qt_TexCoord0, 1.0 - qt_TexCoord0);
    luce *= smoothstep(0.0, 0.22, min(b.x, b.y)); luce += (h(gl_FragCoord.xy) - 0.5) / 255.0 * step(0.004, luce);
    vec4 o = vec4(vec3(1.0, 0.52, 0.18) * luce, luce * 0.55);
    o = o * (1.0 - corpo) + vec4(c, 1.0) * corpo;
    fragColor = o * qt_Opacity;
}
