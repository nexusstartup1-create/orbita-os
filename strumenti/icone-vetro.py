"""Icone delle app a strati di vetro smerigliato: simboli semplici e frontali su piastrelle tutte uguali.
   python3 strumenti/icone-vetro.py CARTELLA [nome…]      poi  python3 strumenti/icone-monta.py CARTELLA
Ogni strato sfoca davvero quello che ha dietro (come un vetro), poi ha tinta, filo di luce sul bordo e ombra. Disegna Chrome senza finestra."""
import math, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

def squircle(c=512, r=482, k=330, n=2.55):
    """lati dritti e angoli che curvano piano piano (k = quanto è grande l'angolo)"""
    p = []
    for q in range(4):
        for i in range(61):
            t = math.pi / 2 * i / 60; a, b = r - k + k * math.cos(t) ** (2 / n) if i < 60 else r - k, r - k + k * math.sin(t) ** (2 / n)
            x, y = ((a, b), (-b, a), (-a, -b), (b, -a))[q]; p.append("%.1f %.1f" % (c + x, c + y))
    return "M" + "L".join(p) + "Z"
def box(x, y, w, h, r, extra=""): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {extra}/>'
def dot(x, y, r, extra=""): return f'<circle cx="{x}" cy="{y}" r="{r}" {extra}/>'
def line(d, w, extra=""): return f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'
def soft(d, r): return f'<path d="{d}" stroke="#fff" stroke-width="{2*r}" stroke-linejoin="round"/>'          # poligono con gli angoli tondi

class Icon:
    def __init__(s, top, bottom, glow="#fff", glow_a=.35):
        s.defs, s.n = [], 0
        T = squircle()
        s.defs.append(f'<clipPath id="T"><path d="{T}"/></clipPath><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>'
            f'<radialGradient id="gl" cx=".32" cy=".05" r=".8"><stop offset="0" stop-color="{glow}" stop-opacity="{glow_a}"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>')
        s.defs.append(f'<g id="g0"><rect width="1024" height="1024" fill="url(#bg)"/><rect width="1024" height="1024" fill="url(#gl)"/></g>')
    def glass(s, shape, a, b=None, op=.8, blur=26, shadow=.28, rim=.95, knock="", depth=16):
        """shape = figure bianche; knock = buchi; a→b tinta dall'alto in basso; op = quanto copre"""
        s.n += 1; n = s.n; b = b or a
        body = f'<g fill="#fff" stroke="none">{shape}</g>' + (f'<g fill="#000" stroke="none">{knock.replace("#fff", "#000")}</g>' if knock else "")
        s.defs.append(f'<mask id="m{n}" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024">{body}</mask>'
            f'<linearGradient id="c{n}" gradientUnits="userSpaceOnUse" x1="0" y1="150" x2="0" y2="880"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>')
        white = f'<g mask="url(#m{n})"><rect width="1024" height="1024" fill="#fff"/></g>'
        s.defs.append(f'<g id="g{n}"><use href="#g{n-1}"/>'
            f'<g filter="url(#sh)" opacity="{shadow}" transform="translate(0 {depth})">{white}</g>'
            f'<g mask="url(#m{n})"><use href="#g{n-1}" filter="url(#b{blur})"/><rect width="1024" height="1024" fill="url(#c{n})" opacity="{op}"/><rect width="1024" height="1024" fill="url(#lift)"/></g>'
            f'<g filter="url(#rim)" opacity="{rim}">{white}</g></g>')
        return s
    def flat(s, shape, color, op=1):
        s.n += 1; n = s.n
        s.defs.append(f'<g id="g{n}"><use href="#g{n-1}"/><g fill="{color}" stroke="none" opacity="{op}">{shape.replace("#fff", color)}</g></g>'); return s
    def svg(s):
        F = "".join(f'<filter id="b{v}" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="{v}"/></filter>' for v in (14, 26, 40))
        F += ('<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feColorMatrix values="0 0 0 0 .01  0 0 0 0 .05  0 0 0 0 .2  0 0 0 1 0"/><feGaussianBlur stdDeviation="20"/></filter>'
              # filo di luce: sagoma meno sagoma spostata, in alto a sinistra forte e in basso a destra più tenue
              '<filter id="rim" x="0" y="0" width="100%" height="100%"><feOffset in="SourceAlpha" dx="4" dy="7" result="o1"/><feGaussianBlur in="o1" stdDeviation="2.4" result="o1"/><feComposite in="SourceGraphic" in2="o1" operator="out" result="r1"/>'
              '<feOffset in="SourceAlpha" dx="-3" dy="-5" result="o2"/><feGaussianBlur in="o2" stdDeviation="3" result="o2"/><feComposite in="SourceGraphic" in2="o2" operator="out" result="r2"/>'
              '<feComponentTransfer in="r2" result="r2"><feFuncA type="linear" slope=".6"/></feComponentTransfer><feMerge><feMergeNode in="r2"/><feMergeNode in="r1"/></feMerge></filter>'
              '<linearGradient id="lift" x1="0" y1="0" x2="0" y2="1"><stop offset=".1" stop-color="#fff" stop-opacity=".22"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        T = squircle()
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024"><defs>{F}{"".join(s.defs)}</defs>'
                f'<g clip-path="url(#T)"><use href="#g{s.n}"/></g><g filter="url(#rim)" opacity=".75"><path d="{T}" fill="#fff"/></g></svg>')

BLU = ("#53B4FF", "#1A5CF0"); NOTTE = ("#2B4C9E", "#0A1536"); BIANCO = ("#FFFFFF", "#D3E2F6"); ARANCIO = ("#FFC04D", "#F9780C"); CIELO = ("#9BE1FF", "#2F8CF7")
W, B, B2, N, O, O2, C = "#FFFFFF", "#3E9DFF", "#1450DC", "#132A66", "#FFA92E", "#F56A00", "#8FD6FF"
def ruota(t, n, f): return "".join(f.replace("ANG", str(i * 360 / n + t)) for i in range(n))

def file():
    i = Icon(*BLU)
    i.glass(box(196, 262, 380, 300, 62) + box(196, 322, 632, 420, 66), "#BFE2FF", "#7DBDFF", .75)
    i.glass(box(270, 300, 484, 300, 40), O, O2, .95)
    return i.glass(box(172, 432, 680, 350, 76), W, "#D9ECFF", .72, 40)
def terminale():
    i = Icon(*NOTTE, "#6FA8FF", .45)
    i.glass(line("M300 336L496 512L300 688", 104), W, "#BFDcFF", .86)
    return i.glass(line("M560 700H738", 96), O, O2, .92)
def cometa():
    i = Icon("#3A6BFF", "#0B1E6B", "#8FD6FF", .5)
    i.flat(dot(262, 262, 13) + dot(772, 760, 15) + dot(420, 196, 9) + dot(842, 560, 9), W, .8)
    i.glass(line("M222 802L560 464", 92), C, "#2F8CF7", .55)
    i.glass(line("M330 834L610 554", 70), W, C, .5)
    i.glass(line("M190 660L480 370", 58), W, C, .4)
    i.glass(dot(628, 396, 186), W, "#A9D4FF", .8, 40)
    return i.glass(f'<ellipse cx="628" cy="396" rx="286" ry="92" fill="none" stroke="#fff" stroke-width="40" transform="rotate(-28 628 396)"/>', O, O2, .95,
                   knock=f'<path d="M438 396A190 190 0 0 1 818 396Z" transform="rotate(-28 628 396)"/>')
def impostazioni():
    i = Icon("#8FA6C8", "#3B4D70")
    teeth = ruota(0, 12, '<rect x="466" y="150" width="92" height="160" rx="34" transform="rotate(ANG 512 512)"/>')
    i.glass(teeth + dot(512, 512, 296), W, "#C9DAF0", .82, knock=dot(512, 512, 196))
    i.glass(ruota(30, 3, '<rect x="478" y="270" width="68" height="250" rx="30" transform="rotate(ANG 512 512)"/>'), W, "#C9DAF0", .7)
    return i.glass(dot(512, 512, 92), O, O2, .95)
def negozio():
    i = Icon(*BIANCO)
    i.glass(line("M384 420V348A128 128 0 0 1 640 348V420", 52), "#2B6CF0", B2, .85)
    i.glass(soft("M268 420H756L792 772H232Z", 46), B, B2, .86, 40)
    return i.glass(line("M512 486V676M420 594L512 686L604 594", 66), W, "#E3F0FF", .95)
def immagini():
    i = Icon(*CIELO)
    i.glass(dot(694, 344, 104), "#FFD15C", O2, .95)
    i.glass(soft("M430 822L700 470L1080 960H330Z", 44), "#2F7BFF", "#0F3FC4", .8, 40)
    return i.glass(soft("M-60 960L330 404L700 960Z", 48), W, "#A9D4FF", .72, 40)
def note():
    i = Icon(*ARANCIO)
    i.glass(box(226, 196, 500, 632, 78), W, "#FFF0DC", .86)
    i.flat(line("M326 350H626M326 470H626M326 590H500", 38), "#F08A1E", .55)
    p = 'transform="rotate(45 640 610)"'
    i.glass(box(586, 330, 108, 400, 40, p) + f'<path d="M590 712H690L640 830Z" stroke="#fff" stroke-width="10" stroke-linejoin="round" {p}/>', B, B2, .9)
    return i.glass(box(586, 330, 108, 92, 40, p), W, "#DCEBFF", .9, shadow=.1)
def calcolatrice():
    i = Icon("#6B4630", "#24140C", "#FFC58A", .35)
    i.glass(box(212, 190, 600, 210, 58), "#C6F08A", "#79B93E", .92)
    px = 22; D = {"4": ("101", "101", "111", "001", "001"), "2": ("111", "001", "111", "100", "111")}
    i.flat("".join(f'<rect x="{560 + k * 100 + c * px}" y="{240 + r * px}" width="{px+.5}" height="{px+.5}"/>' for k, ch in enumerate("42") for r, row in enumerate(D[ch]) for c, v in enumerate(row) if v == "1"), "#21380F")
    f = lambda q: "".join(box(212 + c * 160, 446 + r * 134, 120, 104, 40) for r, c in q)
    i.glass(f([(r, c) for r in range(3) for c in range(3)]), W, "#E6D6C8", .82)
    return i.glass(f([(0, 3)]) + box(692, 580, 120, 238, 44), O, O2, .95)
def cattura():
    i = Icon("#4B86FF", "#1231A8", "#8FD6FF", .5)
    i.glass(box(366, 246, 292, 180, 62), "#CFE6FF", "#9CC8FF", .8)
    i.glass(box(164, 328, 696, 454, 112), W, "#CFE4FF", .76, 40)
    i.glass(dot(512, 556, 164), "#2459D8", "#0B1E6B", .88)
    i.glass(dot(512, 556, 92), C, B, .85)
    return i.glass(dot(752, 428, 34), O, O2, 1, shadow=.12)
def aggiornamenti():
    i = Icon(*BIANCO)
    def arc(col, t):
        i.glass(line("M268 512A244 244 0 0 1 684.5 339.5", 86, f'transform="rotate({t} 512 512)"') + f'<g transform="rotate({t} 512 512)">{soft("M772 226V436H562Z", 26)}</g>', *col, .88)
    arc((B, B2), 0); arc((O, O2), 180); return i
def appunti():
    i = Icon(*CIELO)
    i.glass(box(228, 214, 568, 632, 92), W, "#D5E9FF", .74, 40)
    i.glass(box(372, 158, 280, 128, 56), "#2F7BFF", B2, .92)
    i.glass("".join(dot(340, y, 38) for y in (420, 552, 684)), O, O2, .95, shadow=.12)
    return i.flat("".join(box(424, y - 21, w, 42, 21) for y, w in ((420, 270), (552, 270), (684, 170))), "#1F5FE0", .7)
def backup():
    i = Icon(*NOTTE, "#6FA8FF", .45); r = lambda y: soft(f"M512 {y-128}L782 {y}L512 {y+128}L242 {y}Z", 44)
    i.glass(r(680), O, O2, .92); i.glass(r(530), "#4FA8FF", "#2163EE", .74); return i.glass(r(380), W, "#CFE4FF", .74)
def programmi():
    i = Icon(*BIANCO)
    i.glass(box(172, 226, 680, 572, 96), "#5DB4FF", B2, .84, 40)
    i.glass(box(172, 226, 680, 150, 0), W, "#DCEBFF", .5, shadow=0, rim=0, knock='<path fill-rule="evenodd" d="M0 0H1024V1024H0ZM268 226H756A96 96 0 0 1 852 322V798H172V322A96 96 0 0 1 268 226Z"/>')
    i.flat(dot(268, 302, 25) + dot(346, 302, 25), W, .95); i.glass(dot(752, 302, 30), O, O2, 1, shadow=.1)
    return i.glass(soft("M440 482V696L630 589Z", 36), W, "#E3F0FF", .94)
def mac():
    i = Icon("#7F8FB3", "#2A3553")
    i.glass(box(204, 168, 616, 688, 116), W, "#C6D4EA", .74, 40)
    i.glass(dot(512, 448, 214), "#5DB4FF", B2, .84); i.glass(dot(512, 448, 66), W, "#DCEBFF", .94)
    return i.glass(line("M330 762H560", 40) + dot(694, 762, 34), O, O2, .95, shadow=.12)
def piastrella():
    return Icon("#FFFFFF", "#DFE8F4")          # sotto le app degli altri, che hanno icone di ogni forma
def ritocca():
    i = Icon(*BIANCO)
    i.glass(dot(396, 408, 196), "#5DB4FF", "#1F6FF0", .8); i.glass(dot(400, 640, 178), O, O2, .8, 40); i.glass(dot(590, 566, 168), "#2C4FC0", N, .62, 40)
    t = 'transform="rotate(42 640 480)"'
    i.glass(box(588, 80, 104, 470, 52, t), "#3B62C9", N, .92)
    return i.glass(f'<path d="M588 560H692C716 640 690 720 640 776C590 720 564 640 588 560Z" {t}/>', O, O2, .95)

ALL = dict(file=file, terminale=terminale, cometa=cometa, impostazioni=impostazioni, negozio=negozio, immagini=immagini, note=note, calcolatrice=calcolatrice,
           cattura=cattura, aggiornamenti=aggiornamenti, appunti=appunti, backup=backup, programmi=programmi, mac=mac, ritocca=ritocca, piastrella=piastrella)
def render(n, out):
    with tempfile.TemporaryDirectory() as t:
        h = os.path.join(t, "i.html"); open(h, "w").write(f'<!doctype html><style>*{{margin:0}}svg{{display:block}}</style>{ALL[n]().svg()}')
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={t}/p", "--default-background-color=00000000", "--hide-scrollbars", "--window-size=1024,1024", f"--screenshot={out}/{n}.png", "file://" + h], capture_output=True, timeout=60)
if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    with ThreadPoolExecutor(4) as p: list(p.map(lambda n: render(n, out), sys.argv[2:] or list(ALL)))
