#version 440
// Vetro sulle icone: dalla sagoma ricava lo spessore del bordo e ci fa scorrere la luce.
//   docker run … /usr/lib/qt6/bin/qsb --qt6 -o icona.frag.qsb icona.frag   (vedi strumenti/ombre/compila.sh)
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float px;        // un pixel dello schermo in coordinate dell'icona (1 / lato)
    float light;     // 0 = a riposo, 1 = mouse sopra
    float press;     // 0 → 1 mentre si preme
    float amount;    // quanta luce: meno per le icone che hanno già la loro
    vec2 lamp;       // da dove viene la luce (-1…1), segue il mouse
};
layout(binding = 1) uniform sampler2D src;
float a(vec2 p) { return texture(src, p).a; }
void main() {
    vec2 uv = qt_TexCoord0;
    // sagoma sfumata su due distanze: il gradiente è la pendenza del bordo di vetro
    vec2 g1 = vec2(0.0), g2 = vec2(0.0);
    float inner = 0.0;
    for (int i = 0; i < 12; i++) {
        float t = 6.2831853 * float(i) / 12.0; vec2 d = vec2(cos(t), sin(t));
        float s1 = a(uv + d * px * 1.3), s2 = a(uv + d * px * 3.4);
        g1 += d * s1; g2 += d * s2; inner += s2;
    }
    g1 /= 6.0; g2 /= 6.0; inner /= 12.0;
    float here = a(uv);
    vec2 n = -(g1 * 0.6 + g2 * 0.7);                              // verso l'esterno
    float edge = clamp(length(n), 0.0, 1.0);
    // rifrazione: vicino al bordo l'immagine si piega un poco verso dentro
    vec4 c = texture(src, uv - n * px * 1.5 * edge);
    c = mix(texture(src, uv), c, here * 0.8);
    vec2 l = normalize(lamp + vec2(0.0001));
    float d = edge > 0.02 ? dot(normalize(n), l) : 0.0;
    float rim = pow(max(d, 0.0), 1.6) * smoothstep(0.12, 0.75, edge);        // filo di luce dal lato della lampada
    float back = pow(max(-d, 0.0), 2.4) * smoothstep(0.2, 0.8, edge);        // riflesso opposto, più tenue
    float shade = max(-d, 0.0) * smoothstep(0.05, 0.6, edge) * (1.0 - back); // spessore in ombra
    vec2 q = uv - vec2(0.5) - l * vec2(0.20, 0.30);
    float gloss = smoothstep(0.62, 0.0, length(q * vec2(0.85, 1.25))) * 0.20;      // macchia di luce morbida
    float sheen = smoothstep(0.52, 0.47, uv.y + 0.10 * (uv.x - 0.5) * (uv.x - 0.5) * 4.0) * 0.07;
    float w = (rim * 0.85 + back * 0.32 + (gloss + sheen) * inner) * amount * (1.0 + 0.55 * light);
    vec3 rgb = c.rgb * (1.0 - 0.26 * shade * amount);
    rgb = rgb + (vec3(c.a) - rgb) * clamp(w, 0.0, 0.92);                      // alfa premoltiplicato
    rgb *= 1.0 - 0.2 * press;
    fragColor = vec4(rgb, c.a) * qt_Opacity;
}
