#version 440
// Vetro liquido: lo sfondo si vede quasi nitido al centro e si piega verso i bordi come
// attraverso una lente spessa (rifrazione + leggera dispersione dei colori), con il filo
// di luce sul bordo. Sorgente: lo sfondo, più grande della forma di "pad" px per lato.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 size;      // misura della forma, px
    float radius;   // raggio degli angoli, px
    float bezel;    // larghezza del bordo che rifrange, px
    float strength; // spostamento massimo sul bordo, px
    float frost;    // sfocatura, px
    float tint;     // quanto schiarire (0..1)
    float pad;      // margine della sorgente, px
};
layout(binding = 1) uniform sampler2D src;

float sdBox(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

vec3 tap(vec2 uv, vec2 o, float ca) {
    return vec3(texture(src, uv + o * (1.0 + ca)).r,
                texture(src, uv + o).g,
                texture(src, uv + o * (1.0 - ca)).b);
}

void main() {
    vec2 hs = size * 0.5;
    vec2 p = qt_TexCoord0 * size - hs;
    float d = sdBox(p, hs, radius);              // < 0 dentro
    float a = 1.0 - smoothstep(-0.75, 0.75, d);  // bordo antialiasato
    if (a <= 0.0) { fragColor = vec4(0.0); return; }

    vec2 n = normalize(vec2(sdBox(p + vec2(1, 0), hs, radius) - sdBox(p - vec2(1, 0), hs, radius),
                            sdBox(p + vec2(0, 1), hs, radius) - sdBox(p - vec2(0, 1), hs, radius)) + 1e-5);
    // profilo della lente: piatto al centro, curvo verso il bordo
    float t = clamp(1.0 + d / bezel, 0.0, 1.0);
    float bend = t * t * (3.0 - 2.0 * t);
    bend = bend * bend;

    vec2 srcSize = size + 2.0 * pad;
    vec2 uv = (p + hs + pad) / srcSize;
    vec2 off = n * bend * strength / srcSize;    // sul bordo si vede lo sfondo che sta appena fuori
    float ca = 0.18 * bend;                      // dispersione solo dove la lente curva
    vec2 f = vec2(frost) / srcSize;

    vec3 col = tap(uv, off, ca) * 0.28
             + (tap(uv + vec2( f.x, 0.0), off, ca) + tap(uv + vec2(-f.x, 0.0), off, ca)
              + tap(uv + vec2(0.0,  f.y), off, ca) + tap(uv + vec2(0.0, -f.y), off, ca)) * 0.12
             + (tap(uv + f, off, ca) + tap(uv - f, off, ca)
              + tap(uv + vec2(f.x, -f.y), off, ca) + tap(uv + vec2(-f.x, f.y), off, ca)) * 0.06;

    col = mix(col, vec3(1.0), tint);
    // luce: dall'alto a sinistra, riflesso più debole in basso a destra
    float key = max(dot(n, normalize(vec2(-0.55, -0.85))), 0.0);
    float back = max(dot(n, normalize(vec2(0.55, 0.85))), 0.0);
    float rim = 1.0 - smoothstep(0.0, 1.6, -d);  // filo sottile sul bordo
    col += rim * (0.75 * key + 0.30 * back);
    col += bend * (0.10 * key + 0.04 * back);    // l'interno del bordo si accende appena

    fragColor = vec4(col * a, a) * qt_Opacity;
}
