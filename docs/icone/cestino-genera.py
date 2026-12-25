import math, sys
out = sys.argv[1]
CX, TOP, BOT, RT, RB, ET, EB = 128, 64, 222, 84, 64, 17, 12   # centro, y alto/basso, raggi, schiacciamento ellissi
def R(y): return RT + (RB - RT) * (y - TOP) / (BOT - TOP)
def E(y): return ET + (EB - ET) * (y - TOP) / (BOT - TOP)
front = f"M{CX-RT},{TOP} L{CX-RB},{BOT} A{RB},{EB} 0 0 0 {CX+RB},{BOT} L{CX+RT},{TOP} A{RT},{ET} 0 0 1 {CX-RT},{TOP} Z"   # parte davanti: chiude sull'orlo davanti
body = f"M{CX-RT},{TOP} L{CX-RB},{BOT} A{RB},{EB} 0 0 0 {CX+RB},{BOT} L{CX+RT},{TOP} A{RT},{ET} 0 0 1 {CX-RT},{TOP} Z"
# fori della rete: righe e colonne che seguono la curva del cilindro
holes = []
y = TOP + 16
while y < BOT - 8:
    r, e = R(y), E(y)
    for k in range(-8, 9):
        th = math.radians(k * 10.5)
        x = CX + r * math.sin(th)
        yy = y + e * math.cos(th) * 0.92        # le righe si incurvano come l'orlo
        w = 3.1 * math.cos(th)
        if w < 0.7: continue
        holes.append(f'<rect x="{x-w:.2f}" y="{yy-3.3:.2f}" width="{2*w:.2f}" height="6.6" rx="{min(w,1.6):.2f}"/>')
    y += 10.5
holes = "\n".join(holes)

import random
def ball(cx, cy, r, seed):
    rnd = random.Random(seed)
    n = 12
    pts = []
    for i in range(n):
        a = i / n * 2 * math.pi + rnd.uniform(-0.15, 0.15)
        rr = r * rnd.uniform(0.82, 1.06)
        pts.append((cx + rr * math.cos(a), cy + rr * 0.92 * math.sin(a)))
    core = (cx - r * 0.12 + rnd.uniform(-3, 3), cy - r * 0.15 + rnd.uniform(-3, 3))
    out = []
    for i in range(n):
        p1, p2 = pts[i], pts[(i + 1) % n]
        mx, my = (p1[0] + p2[0]) / 2 - cx, (p1[1] + p2[1]) / 2 - cy
        # luce da in alto a sinistra: le facce rivolte lì sono chiare
        lit = (-mx * 0.6 - my * 0.8) / r
        lit += rnd.uniform(-0.35, 0.35)
        v = max(0, min(1, 0.62 + 0.38 * lit))
        g = int(150 + 105 * v)
        col = f"#{g:02X}{min(255, g + 3):02X}{min(255, g + 8):02X}"
        out.append(f'<path d="M{core[0]:.1f},{core[1]:.1f} L{p1[0]:.1f},{p1[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f} Z" fill="{col}" stroke="{col}" stroke-width="0.6" stroke-linejoin="round"/>')
    # pieghe secondarie
    for k in range(4):
        i = rnd.randrange(n)
        p1 = pts[i]
        out.append(f'<path d="M{core[0]:.1f},{core[1]:.1f} L{(core[0]+p1[0])/2 + rnd.uniform(-5,5):.1f},{(core[1]+p1[1])/2 + rnd.uniform(-5,5):.1f}" stroke="#9AA2AE" stroke-width="1" opacity="0.6"/>')
    outline = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<g><polygon points="{outline}" fill="#C9CED6" stroke="#8F97A3" stroke-width="1.2" stroke-linejoin="round"/>' + "".join(out) + "</g>"

def papers(inside):
    s = []
    # foglio piegato che spunta dietro
    s.append('<path d="M150,70 L160,24 L196,34 L186,74 Z" fill="#F7F8FA" stroke="#9BA3AF" stroke-width="1.2"/>')
    s.append('<path d="M160,24 L178,46 L196,34" fill="#E2E6EC" stroke="#9BA3AF" stroke-width="1"/>')
    s.append('<path d="M166,44 L184,48 M164,54 L182,58 M162,64 L176,66" stroke="#B8C0CC" stroke-width="1.4"/>')
    s.append(ball(102, 52, 26, 3))
    s.append(ball(140, 50, 23, 7))
    s.append(ball(80, 68, 17, 11))
    s.append(ball(122, 70, 18, 5))
    return "\n".join(s)

def inner():
    # carta in fondo al cestino, in ombra: si vede solo dai fori
    return ('<path d="M62,118 C70,98 102,96 116,108 C130,94 164,98 176,116 C196,118 198,156 188,182 '
            'C172,208 88,210 70,186 C56,166 54,138 62,118 Z" fill="url(#cartaDentro)"/>'
            '<path d="M82,128 L100,148 L92,170 M130,112 L138,142 L126,162 M160,126 L174,152" fill="none" '
            'stroke="#5F6773" stroke-width="2" opacity="0.7"/>')

def svg(full):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs>
  <linearGradient id="metallo" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#7C8391"/><stop offset="0.12" stop-color="#B7BDC7"/>
    <stop offset="0.3" stop-color="#F4F6F9"/><stop offset="0.42" stop-color="#DDE1E7"/>
    <stop offset="0.7" stop-color="#C3C8D0"/><stop offset="0.9" stop-color="#9097A3"/><stop offset="1" stop-color="#6C7380"/>
  </linearGradient>
  <linearGradient id="dentro" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#2E333C"/><stop offset="0.5" stop-color="#4C525D"/><stop offset="1" stop-color="#2A2E36"/>
  </linearGradient>
  <linearGradient id="fondo" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#1D2128"/><stop offset="1" stop-color="#3A404A"/>
  </linearGradient>
  <linearGradient id="orlo" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#8A919D"/><stop offset="0.28" stop-color="#FFFFFF"/>
    <stop offset="0.55" stop-color="#D2D7DE"/><stop offset="1" stop-color="#7A818D"/>
  </linearGradient>
  <linearGradient id="carta" x1="0" y1="0" x2="0.4" y2="1">
    <stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#D4D9E1"/>
  </linearGradient>
  <linearGradient id="cartaDentro" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#C4CAD3"/><stop offset="1" stop-color="#7E8693"/>
  </linearGradient>
  <linearGradient id="ombraV" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#000" stop-opacity="0.28"/><stop offset="0.25" stop-color="#000" stop-opacity="0"/>
    <stop offset="0.8" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.22"/>
  </linearGradient>
  <linearGradient id="riflesso" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.5" stop-color="#fff" stop-opacity="0.55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <mask id="rete" maskUnits="userSpaceOnUse" x="0" y="0" width="256" height="256">
    <path d="{front}" fill="#fff"/>
    <g fill="#000">{holes}</g>
  </mask>
  <filter id="sfoca" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
</defs>
<ellipse cx="{CX}" cy="{BOT+10}" rx="{RB+16}" ry="11" fill="#000" opacity="0.45" filter="url(#sfoca)"/>
<!-- interno: parete dietro e fondo -->
<path d="{body}" fill="url(#dentro)"/>
<ellipse cx="{CX}" cy="{BOT}" rx="{RB-3}" ry="{EB-2}" fill="url(#fondo)"/>
<!-- bocca del cestino -->
<ellipse cx="{CX}" cy="{TOP}" rx="{RT}" ry="{ET}" fill="#23272F"/>
<path d="M{CX-RT},{TOP} A{RT},{ET} 0 0 1 {CX+RT},{TOP}" fill="none" stroke="url(#orlo)" stroke-width="7"/>
{inner() if full else ""}
{papers(True) if full else ""}
<!-- rete davanti -->
<g mask="url(#rete)">
  <path d="{front}" fill="url(#metallo)"/>
  <path d="{front}" fill="url(#ombraV)"/>
  <rect x="{CX-50}" y="{TOP}" width="34" height="{BOT-TOP+10}" fill="url(#riflesso)" opacity="0.8"/>
</g>
<!-- cerchio in basso e orlo davanti -->
<path d="M{CX-RB},{BOT} A{RB},{EB} 0 0 0 {CX+RB},{BOT}" fill="none" stroke="url(#orlo)" stroke-width="6"/>
<path d="M{CX-RT},{TOP} A{RT},{ET} 0 0 0 {CX+RT},{TOP}" fill="none" stroke="url(#orlo)" stroke-width="8"/>
<path d="M{CX-RT+10},{TOP+8} A{RT-6},{ET-4} 0 0 0 {CX},{TOP+ET+1}" fill="none" stroke="#fff" stroke-width="2" opacity="0.8"/>
</svg>'''
open(out + "/cestino-vuoto.svg", "w").write(svg(False))
open(out + "/cestino-pieno.svg", "w").write(svg(True))
