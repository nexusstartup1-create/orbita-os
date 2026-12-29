"""Icone delle app di Orbita: forme libere e grandi, senza piastrella, piene di colore che sfuma, con strati di vetro davanti.
   python3 strumenti/icone-misto.py CARTELLA [nome…]      poi  python3 strumenti/icone-monta.py CARTELLA
Ogni strato di vetro sfoca davvero quello che ha dietro. La sagoma esterna è sempre colorata, così si legge sul dock chiaro e su quello scuro.
Disegna Chrome senza finestra."""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

def box(x, y, w, h, r, extra=""): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {extra}/>'
def dot(x, y, r, extra=""): return f'<circle cx="{x}" cy="{y}" r="{r}" {extra}/>'
def line(d, w, extra=""): return f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'
def soft(d, r, extra=""): return f'<path d="{d}" stroke="#fff" stroke-width="{2*r}" stroke-linejoin="round" {extra}/>'
def giro(n, f, t=0): return "".join(f.replace("ANG", str(t + i * 360 / n)) for i in range(n))
def stops(cs): return "".join(f'<stop offset="{i/(len(cs)-1):.3f}" stop-color="{c}"/>' for i, c in enumerate(cs))

class Icon:
    def __init__(s): s.defs, s.n, s.under = ['<g id="g0"/>'], 0, ""
    def add(s, shape, colors, op=1, glow=(), blur=30, shadow=.34, rim=.8, knock="", dir=(180, 100, 840, 930), depth=18):
        """colors = sfumatura da un angolo all'altro; glow = macchie di colore (x, y, raggio, colore) che si fondono; op < 1 = vetro"""
        s.n += 1; n = s.n; cs = [colors, colors] if isinstance(colors, str) else colors
        body = f'<g fill="#fff">{shape}</g>' + (f'<g fill="#000">{knock.replace("#fff", "#000")}</g>' if knock else "")
        M = 'maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024"'; R = '<rect width="1024" height="1024" '
        s.defs.append(f'<mask id="m{n}" {M}>{body}</mask><mask id="u{n}" {M}><g fill="#fff">{s.under}</g></mask>'
            f'<linearGradient id="c{n}" gradientUnits="userSpaceOnUse" x1="{dir[0]}" y1="{dir[1]}" x2="{dir[2]}" y2="{dir[3]}">{stops(cs)}</linearGradient>'
            + "".join(f'<radialGradient id="w{n}_{k}" gradientUnits="userSpaceOnUse" cx="{x}" cy="{y}" r="{r}"><stop offset="0" stop-color="{c}"/><stop offset=".45" stop-color="{c}" stop-opacity=".6"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for k, (x, y, r, c) in enumerate(glow)))
        white = f'<g mask="url(#m{n})">{R}fill="#fff"/></g>'
        s.defs.append(f'<g id="g{n}"><use href="#g{n-1}"/>'
            + (f'<g mask="url(#u{n})"><g filter="url(#sh)" opacity="{shadow}" transform="translate(0 {depth})">{white}</g></g>' if s.under and shadow else "")
            + f'<g mask="url(#m{n})">' + (f'<use href="#g{n-1}" filter="url(#b)"/>' if op < 1 else "")
            + f'<g opacity="{op}">{R}fill="url(#c{n})"/>' + "".join(f'{R}fill="url(#w{n}_{k})"/>' for k in range(len(glow))) + '</g></g>'
            + f'<g filter="url(#rim)" opacity="{rim}">{white}</g></g>')
        s.under += "" if knock else shape; return s          # dove si vedono le ombre degli strati dopo: mai fuori dalla sagoma
    def svg(s):
        F = ('<filter id="b" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="30"/></filter>'
             '<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feColorMatrix values="0 0 0 0 .01  0 0 0 0 .06  0 0 0 0 .3  0 0 0 1 0"/><feGaussianBlur stdDeviation="22"/></filter>'
             '<filter id="rim" x="0" y="0" width="100%" height="100%"><feOffset in="SourceAlpha" dx="5" dy="8" result="o1"/><feGaussianBlur in="o1" stdDeviation="3.4" result="o1"/><feComposite in="SourceGraphic" in2="o1" operator="out" result="r1"/>'
             '<feOffset in="SourceAlpha" dx="-3" dy="-5" result="o2"/><feGaussianBlur in="o2" stdDeviation="4" result="o2"/><feComposite in="SourceGraphic" in2="o2" operator="out" result="r2"/>'
             '<feComponentTransfer in="r2" result="r2"><feFuncA type="linear" slope=".4"/></feComponentTransfer><feMerge><feMergeNode in="r2"/><feMergeNode in="r1"/></feMerge></filter>')
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024"><defs>{F}{"".join(s.defs)}</defs><use href="#g{s.n}"/></svg>'

BLU = ["#5CC8FF", "#2A86FF", "#1747DB"]; NOTTE = ["#3F74E8", "#1B3A9C", "#0C1B57"]; SOLE = ["#FFD84A", "#FFA01F", "#F9600E"]; ACQUA = ["#A6F0FF", "#4CC3FF", "#1E7BFF"]; BIANCO = ["#FFFFFF", "#F2F8FF", "#CFE4FF"]
VIVO = "#19D3FF"; CORALLO = "#FF5A3C"; GIALLO = "#FFE066"

def file():
    i = Icon()
    i.add(soft("M130 210H400L480 290H894V760H130Z", 66), ["#2F8BFF", "#1550E0", "#0E37B4"])
    i.add(box(170, 236, 684, 420, 62), SOLE, glow=[(800, 260, 380, CORALLO)])
    return i.add(box(62, 400, 900, 486, 108), ["#C4EEFF", "#5DB8FF", "#1E7BFF"], .9, glow=[(860, 860, 460, "#2A5BFF"), (160, 440, 320, "#E3F8FF")])
def impostazioni():
    i = Icon()
    i.add(giro(8, '<rect x="412" y="54" width="200" height="300" rx="78" transform="rotate(ANG 512 512)"/>') + dot(512, 512, 366), ["#8FB4E8", "#4D78C8", "#24418F"], glow=[(240, 200, 420, "#BFE3FF"), (820, 840, 380, "#1F3FB0")])
    i.add(dot(512, 512, 244), BIANCO, .84)
    return i.add(dot(512, 512, 138), SOLE, dir=(400, 380, 620, 640))
def negozio():
    i = Icon()
    i.add(line("M330 430V310A182 182 0 0 1 694 310V430", 84), SOLE, dir=(320, 130, 700, 440))
    i.add(soft("M190 400H834L884 850H140Z", 84), BLU, glow=[(200, 380, 380, VIVO), (840, 880, 420, "#3B2FD9")])
    return i.add(line("M512 480V734M380 616L512 748L644 616", 92), BIANCO)
def immagini():
    i = Icon()
    i.add(box(210, 90, 720, 700, 150, 'transform="rotate(9 570 440)"'), SOLE, glow=[(880, 200, 360, CORALLO)])
    B = box(70, 190, 800, 740, 164); i.add(B, ACQUA, glow=[(200, 260, 420, "#D9FAFF")])
    i.add(dot(640, 384, 90), ["#FFF3B0", "#FFC22E"], shadow=.2, dir=(560, 300, 720, 470))
    q = '<path fill-rule="evenodd" d="M-200 -200H1224V1224H-200ZM234 190H706A164 164 0 0 1 870 354V766A164 164 0 0 1 706 930H234A164 164 0 0 1 70 766V354A164 164 0 0 1 234 190Z"/>'
    i.add(soft("M430 960L650 610L1000 1060H400Z", 50), ["#2A86FF", "#1747DB"], knock=q)
    return i.add(soft("M20 960L330 540L700 1060H0Z", 56), BIANCO, .8, knock=q)
def note():
    i = Icon()
    i.add(soft("M240 130H560L770 340V894H240Z", 80), SOLE, glow=[(260, 140, 380, GIALLO), (760, 900, 420, CORALLO)])
    i.add(soft("M590 110L790 310H660A70 70 0 0 1 590 240Z", 44), ["#FFF6CF", "#FFD36B"], .9, dir=(580, 100, 800, 320))
    i.add(line("M300 480H600M300 620H520M300 760H430", 58), BIANCO, .96, shadow=.12, rim=.3)
    t = 'transform="rotate(42 720 660)"'
    return i.add(box(650, 370, 140, 400, 64, t) + soft("M672 720H768L720 880Z", 22, t), BLU, .94, glow=[(860, 500, 200, VIVO)], dir=(860, 480, 560, 860))
def aggiornamenti():
    i = Icon()
    def arc(col, t, glow): i.add(line("M156 540A356 356 0 0 1 740 242", 136, f'transform="rotate({t} 512 512)"') + soft("M870 110V424H556Z", 44, f'transform="rotate({t} 512 512)"'), col, glow=glow)
    arc(BLU, 0, [(160, 520, 260, "#2B3FE0"), (840, 160, 320, VIVO)]); arc(SOLE, 180, [(860, 520, 260, GIALLO), (170, 880, 320, CORALLO)]); return i
def appunti():
    i = Icon()
    i.add(box(132, 126, 760, 846, 160), BLU, glow=[(200, 200, 420, VIVO), (840, 920, 420, "#3B2FD9")])
    i.add(box(216, 226, 592, 662, 96), BIANCO, .9); i.add(box(332, 52, 360, 200, 92), SOLE, dir=(330, 50, 700, 260))
    i.add("".join(dot(332, y, 44) for y in (420, 566, 712)), SOLE, shadow=.1, dir=(280, 380, 380, 760))
    return i.add("".join(box(426, y - 28, w, 56, 28) for y, w in ((420, 292), (566, 292), (712, 180))), ["#3E9DFF", "#1747DB"], shadow=0, rim=.3)
def backup():
    i = Icon(); r = lambda y: soft(f"M512 {y-176}L886 {y}L512 {y+176}L138 {y}Z", 64)
    i.add(r(734), SOLE, glow=[(840, 760, 340, CORALLO)]); i.add(r(526), BLU, .9, glow=[(200, 520, 320, "#3B2FD9")]); return i.add(r(312), ["#D8FAFF", "#7FDCFF", "#3E9DFF"], .86)
def telefono():
    i = Icon()
    i.add(box(242, 48, 540, 928, 150), BLU, glow=[(300, 120, 420, VIVO), (760, 920, 420, "#3B2FD9")]); i.add(box(306, 112, 412, 800, 92), BIANCO, .92, shadow=.14)
    i.add(box(442, 152, 140, 36, 18), ["#3E9DFF", "#1747DB"], shadow=0, rim=.2); i.add(line("M512 340V610M394 502L512 620L630 502", 78), SOLE, shadow=.2, dir=(390, 330, 640, 640))
    return i.add(box(392, 736, 240, 60, 30), ["#3E9DFF", "#1747DB"], shadow=.08, rim=.3)
def programmi():
    i = Icon()
    i.add(box(56, 130, 912, 764, 172), BLU, glow=[(200, 900, 480, VIVO), (900, 200, 420, "#3B2FD9")])
    q = '<path d="M0 340H1024V1024H0Z"/>'
    i.add(box(56, 130, 912, 764, 172), BIANCO, .62, shadow=0, knock=q, rim=.5)
    i.add(dot(196, 238, 38) + dot(312, 238, 38), BIANCO, shadow=.12); i.add(dot(828, 238, 46), SOLE, shadow=.15, dir=(780, 190, 880, 290))
    return i.add(soft("M424 500V738L640 619Z", 54), BIANCO)
def mac():
    i = Icon()
    i.add(box(132, 50, 760, 924, 176), ["#A9BEDF", "#6480B4", "#2C4078"], glow=[(220, 130, 420, "#D5E8FF")])
    i.add(dot(512, 402, 276), BLU, glow=[(380, 260, 300, VIVO), (700, 620, 300, "#3B2FD9")]); i.add(dot(512, 402, 92), BIANCO)
    return i.add(line("M266 834H560", 66) + dot(746, 834, 50), SOLE, shadow=.2, dir=(230, 800, 800, 870))
def ritocca():
    i = Icon()
    i.add(dot(330, 350, 264), BLU, glow=[(220, 220, 260, VIVO)]); i.add(dot(344, 690, 250), SOLE, .9, glow=[(260, 840, 280, CORALLO)]); i.add(dot(610, 584, 236), ["#7B6BFF", "#4A3BE0", "#2B1FA8"], .8)
    t = 'transform="rotate(42 690 430)"'
    i.add(box(616, 30, 148, 470, 72, t), ["#2A56D8", "#0C1B57"], dir=(900, 100, 600, 520)); i.add(box(616, 440, 148, 84, 20, t), BIANCO, shadow=.1)
    return i.add(f'<path d="M616 536H764C800 650 760 750 690 832C620 750 580 650 616 536Z" {t}/>', SOLE, dir=(660, 480, 480, 740))
PRATO = ["#5FE3A1", "#1DB56C", "#0A7A48"]
def scrivi():
    i = Icon()
    i.add(soft("M230 130H590L800 340V894H230Z", 84), BLU, glow=[(230, 160, 420, VIVO), (820, 920, 420, "#3B2FD9")])
    i.add(soft("M620 106L824 310H690A70 70 0 0 1 620 240Z", 44), ["#E9FBFF", "#8FD6FF"], .92, dir=(610, 100, 830, 320))
    i.add(line("M318 664L482 292L646 664M382 540H582", 82), BIANCO, .98)
    return i.add(line("M306 830H660", 72), SOLE, shadow=.2, dir=(280, 800, 700, 860))
def fogli():
    i = Icon()
    i.add(box(70, 120, 884, 784, 168), PRATO, glow=[(180, 180, 440, "#B4F5C8"), (900, 900, 460, "#066B5A")])
    i.add("".join(box(x, y, 226, 146, 44) for y in (356, 528, 700) for x in (142, 399, 656) if (x, y) not in ((399, 528), (656, 700))), BIANCO, .9, shadow=.2)
    i.add(box(399, 528, 226, 146, 44), SOLE, shadow=.26, dir=(400, 520, 620, 690)); i.add(box(656, 700, 226, 146, 44), ["#D2FBE1", "#7BE3A9"], .9, shadow=.2, dir=(656, 700, 882, 846))
    return i.add(box(142, 192, 420, 92, 46), BIANCO, .98, shadow=.14)
def presenta():
    i = Icon()
    i.add(line("M512 700L330 930M512 700L694 930M512 60V200", 84), ["#8FB4E8", "#4D78C8", "#24418F"], dir=(300, 100, 720, 940))
    i.add(box(56, 146, 912, 624, 150), SOLE, glow=[(160, 180, 420, GIALLO), (900, 780, 440, CORALLO)])
    i.add('<path d="M392 268A190 190 0 1 0 582 458H392Z"/>', BIANCO, .94, shadow=.24)
    i.add('<path d="M436 226A188 188 0 0 1 624 414H466A30 30 0 0 1 436 384Z"/>', BLU, shadow=.24, dir=(430, 220, 630, 420))
    return i.add(line("M734 376H836M734 494H836M734 612H790", 58), BIANCO, .96, shadow=.12, rim=.3)
def monitor():
    i = Icon()
    i.add(dot(512, 512, 440), ["#2F6BF0", "#1238B4", "#0A1C66"], glow=[(260, 220, 380, "#3FA0FF"), (820, 860, 380, "#0A1450")])
    i.add('<path fill-rule="evenodd" d="M512 150A362 362 0 1 1 511 150ZM512 244A268 268 0 1 0 513 244Z"/>', BIANCO, .3, shadow=0, rim=.4)
    i.add(line("M512 197A315 315 0 1 1 214 410", 94), ACQUA, .96, glow=[(230, 420, 260, "#EAFBFF")])
    i.add(line("M330 540H420L480 410L560 640L612 520H694", 58), BIANCO, shadow=.2)
    return i.add(dot(214, 410, 86), SOLE, dir=(130, 330, 300, 500))
def giochi():
    i = Icon()
    i.add('<path d="M196 226C214 190 330 188 348 226Z"/><path d="M676 226C694 188 810 190 828 226Z"/>', ["#3A4568", "#1B2238"])
    i.add('<path d="M190 236C250 206 320 212 372 222L652 222C704 212 774 206 834 236C900 300 948 520 962 690C970 800 930 856 880 852C820 846 790 760 752 696C726 656 690 644 640 644L384 644C334 644 298 656 272 696C234 760 204 846 144 852C94 856 54 800 62 690C76 520 124 300 190 236Z"/>', ["#FFFFFF", "#E3EBF8", "#B4C5E2"], glow=[(300, 260, 380, "#FFFFFF"), (820, 820, 340, "#9FB4D8")])
    i.add('<path d="M352 440C300 470 292 560 262 640C236 706 200 790 176 846C214 822 246 740 272 696C298 656 334 644 384 644L640 644C690 644 726 656 752 696C778 740 810 822 848 846C824 790 788 706 762 640C732 560 724 470 672 440Z"/>', ["#36415F", "#1B2238", "#10162A"], shadow=.2)
    i.add('<path d="M342 224L682 224L656 452Q650 470 630 470L394 470Q374 470 368 452Z"/>', ["#5FB4FF", "#1F6BF2"], shadow=.2)
    i.add('<path d="M372 220L652 220L632 442Q628 458 610 458L414 458Q396 458 392 442Z"/>', ["#FFFFFF", "#DCE6F6"], shadow=.12)
    i.add(line("M222 330V442M166 386H278", 50), ["#C9D7EE", "#93A9CF"], shadow=.16)
    i.add(dot(802, 326, 29) + dot(802, 446, 29) + dot(742, 386, 29) + dot(862, 386, 29), ["#C9D7EE", "#93A9CF"], shadow=.16)
    i.add(dot(402, 556, 66) + dot(622, 556, 66), ["#4A567C", "#262F4C"], shadow=.3)
    return i.add(dot(512, 556, 22), SOLE, dir=(490, 530, 535, 580))
def password():
    i = Icon()
    i.add(line("M322 470V330A190 190 0 0 1 702 330V470", 96), ["#DDE9FA", "#9DB8E6", "#5E7FC4"], dir=(320, 130, 720, 480))
    i.add(box(150, 420, 724, 510, 150), BLU, glow=[(230, 460, 380, VIVO), (820, 900, 420, "#3B2FD9")])
    i.add(dot(512, 626, 92), SOLE, dir=(430, 540, 600, 720))
    return i.add(soft("M512 690L540 810H484Z", 26), SOLE, shadow=.2, dir=(470, 700, 560, 830))

def mente():         # l'anello di luce del cervello, due orbite e le sue stelle
    i = Icon()
    i.add(dot(512, 512, 446), ["#33479C", "#131C52", "#070B26"], glow=[(300, 210, 420, "#5B7DFF"), (820, 860, 400, "#0A0F33")])
    i.add('<g fill="none" stroke="#fff" stroke-width="13"><ellipse cx="512" cy="512" rx="404" ry="150" transform="rotate(-16 512 512)"/><ellipse cx="512" cy="512" rx="330" ry="104" transform="rotate(-16 512 512)"/></g>', "#9FB6FF", .5, shadow=0, rim=0)
    i.add('<path fill-rule="evenodd" d="M512 306A206 206 0 1 1 511 306ZM512 388A124 124 0 1 0 513 388Z"/>', ["#FFFFFF", "#FFF1DA", "#FFC987"], shadow=.5, dir=(380, 300, 650, 730))
    i.add('<path d="M196 604C330 556 420 548 512 530C604 512 700 478 828 420C716 520 610 560 512 574C410 588 310 606 196 604Z"/>', ["#FFFFFF", "#FFF4E2"], shadow=.3, rim=.3)
    i.add(dot(236, 372, 46), ACQUA, shadow=.3, dir=(190, 330, 280, 420))
    i.add(dot(770, 690, 60), SOLE, shadow=.3, dir=(710, 630, 830, 750))
    return i.add(dot(690, 232, 30), BIANCO, shadow=.3)

ALL = dict(mente=mente, giochi=giochi, monitor=monitor, password=password, file=file, impostazioni=impostazioni, negozio=negozio, immagini=immagini, note=note, 
           aggiornamenti=aggiornamenti, appunti=appunti, backup=backup, telefono=telefono, programmi=programmi, mac=mac, ritocca=ritocca, scrivi=scrivi, fogli=fogli, presenta=presenta)
def render(n, out):
    with tempfile.TemporaryDirectory() as t:
        h = os.path.join(t, "i.html"); open(h, "w").write(f'<!doctype html><style>*{{margin:0}}svg{{display:block}}</style>{ALL[n]().svg()}')
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={t}/p", "--default-background-color=00000000", "--hide-scrollbars", "--window-size=1024,1024", f"--screenshot={out}/{n}.png", "file://" + h], capture_output=True, timeout=60)
if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    # queste sono oggetti 3D opachi: le disegna icone3d.py, scelti dall'utente
    for n in ("terminale", "cattura", "calcolatrice", "cometa", "leggio"):
        if not sys.argv[2:]: shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icone-fisse", n + ".png"), out)
    with ThreadPoolExecutor(5) as p: list(p.map(lambda n: render(n, out), sys.argv[2:] or list(ALL)))
