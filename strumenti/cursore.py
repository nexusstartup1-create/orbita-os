#!/usr/bin/env python3
"""Cursore "Orbita": forme morbide disegnate da noi, scritte nel formato XCursor. Tre colori: blu, notte, bianco.
Serve PySide6 per disegnare gli SVG:  cometa-venv/bin/python -I strumenti/cursore.py CARTELLA_ICONE [anteprima.png]
Scrive i temi Orbita, Orbita-notte e Orbita-bianco."""
import math, os, struct, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PIL import Image, ImageFilter
from PySide6.QtGui import QImage, QPainter, QGuiApplication
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import QByteArray, QRectF
app = QGuiApplication([])
SIZES = (24, 32, 48, 64, 96)
BOX = 30                                        # lato del disegno: un po' d'aria in basso a destra per l'ombra
# nome: (tema, sopra, sotto, bordo, segni fra le dita, nome leggibile)
STYLES = {"blu": ("Orbita", "#6CC2FF", "#1C62EE", "#FFFFFF", "#0D3EB0", "Orbita"),
          "notte": ("Orbita-notte", "#33487A", "#0C1530", "#FFFFFF", "#060B1C", "Orbita notte"),
          "bianco": ("Orbita-bianco", "#FFFFFF", "#DDE8F8", "#17326B", "#8FA6D0", "Orbita bianco")}
EDGE = 1.55                                     # bordo, in unità del disegno
def rounded(pts):
    """poligono con gli angoli tondi: pts = (x, y, raggio)"""
    d, n = "", len(pts)
    for i, (x, y, r) in enumerate(pts):
        (ax, ay, _), (bx, by, _) = pts[i - 1], pts[(i + 1) % n]
        la, lb = math.hypot(ax - x, ay - y), math.hypot(bx - x, by - y); c = ((ax - x) * (bx - x) + (ay - y) * (by - y)) / la / lb
        t = min(r / math.tan(math.acos(max(-1, min(1, c))) / 2), la * .48, lb * .48); k = .62
        p, q = (x + (ax - x) / la * t, y + (ay - y) / la * t), (x + (bx - x) / lb * t, y + (by - y) / lb * t)
        d += f"{'M' if not i else 'L'}{p[0]:.3f} {p[1]:.3f} C{p[0] + (x - p[0]) * k:.3f} {p[1] + (y - p[1]) * k:.3f} {q[0] + (x - q[0]) * k:.3f} {q[1] + (y - q[1]) * k:.3f} {q[0]:.3f} {q[1]:.3f} "
    return d + "Z"
# una sagoma è fatta di pezzi ("p", percorso pieno) o ("s", tratto, spessore): prima si disegnano tutti larghi (bordo), poi tutti pieni
def shape(parts, marks="", tf=""):
    def lay(col, e): return "".join(f'<path d="{q[1]}" fill="{col}" stroke="{col}" stroke-width="{2 * e}" stroke-linejoin="round"/>' if q[0] == "p" else
                                    f'<path d="{q[1]}" fill="none" stroke="{col}" stroke-width="{q[2] + 2 * e}" stroke-linecap="round" stroke-linejoin="round"/>' for q in parts)
    return f'<g{f" transform=\"{tf}\"" if tf else ""}>{lay("EDGE", EDGE)}{lay("url(#g)", 0.02)}{marks}</g>'
ARROW = rounded([(4.4, 3.6, 1.5), (22.6, 11.5, 1.9), (13.6, 14.4, 1.3), (10.7, 23.4, 1.9)])
arrow = shape([("p", ARROW)])
def gaps(l): return "".join(f'<path d="{d}" fill="none" stroke="MARK" stroke-width=".85" stroke-linecap="round" opacity=".6"/>' for d in l)
hand = shape([("s", "M11.5 5.9 V16", 3.5), ("s", "M15 12 V17", 3.4), ("s", "M18.3 12.7 V18", 3.3), ("s", "M21.3 13.9 V18.4", 3), ("s", "M7 15.7 L11.2 20", 3.3),
              ("p", rounded([(9.8, 14.5, .6), (22.8, 15.5, .6), (22.8, 20.6, 3.4), (19.6, 25, 2.6), (13.2, 25, 3), (9.4, 19.6, 1)]))], gaps(["M13.3 13.2 V16.8", "M16.7 13.8 V17", "M19.9 14.8 V17.4"]))
grab = shape([("s", "M10.2 8.4 V17", 3.2), ("s", "M13.7 6.2 V17", 3.2), ("s", "M17.2 7 V17", 3.2), ("s", "M20.5 9.4 V17.6", 3), ("s", "M6 14.6 L10 19", 3.2),
              ("p", rounded([(8.6, 13, .6), (22, 13, .6), (22, 20, 3.4), (18.9, 24.6, 2.6), (12.6, 24.6, 3), (8.8, 18.9, 1)]))], gaps(["M11.95 9.8 V14.8", "M15.45 8.6 V14.8", "M18.9 10 V15"]))
fist = shape([("s", "M10.2 12.4 V17", 3.3), ("s", "M13.7 11.5 V17", 3.3), ("s", "M17.2 11.9 V17", 3.3), ("s", "M20.5 13 V17.6", 3), ("s", "M7.7 16 L10.4 19", 3.2),
              ("p", rounded([(8.6, 13.4, .6), (22, 13.8, .6), (22, 20, 3.4), (18.9, 24.2, 2.6), (12.6, 24.2, 3), (8.8, 18.9, 1)]))], gaps(["M11.95 12.8 V15.6", "M15.45 12.6 V15.6", "M18.9 13.4 V15.8"]))
def head(x, y, a, s=1.0):                       # punta di freccia morbida, rivolta a destra, ruotata di a gradi attorno al centro
    pts = [(x + 4.6 * s, y, 1.1), (x - .6 * s, y - 4.3 * s, 1.2), (x - .6 * s, y + 4.3 * s, 1.2)]; c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
    return ("p", rounded([(14 + (px - 14) * c - (py - 14) * n, 14 + (px - 14) * n + (py - 14) * c, r) for px, py, r in pts]))
def arrows(a): return shape([("s", "M9 14 H19", 2.7), head(19.4, 14, 0), head(19.4, 14, 180)], tf=f"rotate({a} 14 14)")
move = shape([("s", "M14 8.6 V19.4", 2.3), ("s", "M8.6 14 H19.4", 2.3)] + [head(20.2, 14, a, .8) for a in (0, 90, 180, 270)])
def arc(cx, cy, r, a, b): return f"M{cx + r * math.cos(a):.3f} {cy + r * math.sin(a):.3f} A{r} {r} 0 {int(b - a > math.pi)} 1 {cx + r * math.cos(b):.3f} {cy + r * math.sin(b):.3f}"
def ring(k, cx=14, cy=14, r=8.2):               # attesa: il logo, con la luna che gira nella sua apertura
    a = 2 * math.pi * k - math.pi / 4; g = .62; x, y = cx + r * math.cos(a), cy + r * math.sin(a); w = r * .27; e = EDGE if r > 6 else 1.2
    return (f'<path d="{arc(cx, cy, r, a + g, a + 2 * math.pi - g)}" fill="none" stroke="EDGE" stroke-width="{w + 2 * e}" stroke-linecap="round"/><circle cx="{x}" cy="{y}" r="{r * .235 + e}" fill="EDGE"/><circle cx="{cx}" cy="{cy}" r="{r * .45 + e * .8}" fill="EDGE"/>'
            f'<path d="{arc(cx, cy, r, a + g, a + 2 * math.pi - g)}" fill="none" stroke="url(#g)" stroke-width="{w}" stroke-linecap="round"/><circle cx="{cx}" cy="{cy}" r="{r * .45}" fill="url(#g)"/><circle cx="{x}" cy="{y}" r="{r * .235}" fill="#FF8A1E"/>')
def badge(s): return arrow + f'<circle cx="20.8" cy="21" r="5.9" fill="EDGE"/><circle cx="20.8" cy="21" r="4.7" fill="#FF8A1E"/><path d="{s}" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
def lens(s): return ('<path d="M18 18 L23 23" stroke="EDGE" stroke-width="6.6" stroke-linecap="round"/><circle cx="12.4" cy="12.4" r="9.3" fill="EDGE"/><path d="M18 18 L23 23" stroke="url(#g)" stroke-width="3.5" stroke-linecap="round"/>'
                     f'<circle cx="12.4" cy="12.4" r="7.75" fill="url(#g)"/><circle cx="12.4" cy="12.4" r="5.6" fill="#fff"/><path d="{s}" stroke="#FF8A1E" stroke-width="1.9" stroke-linecap="round" fill="none"/>')
F = 24
# nome: (disegni, punto attivo in unità del disegno, nomi alternativi)
C = {
 "default": ([arrow], (4.9, 4.1), "left_ptr arrow top_left_arrow"),
 "pointer": ([hand], (11.5, 4.6), "hand hand1 hand2 pointing_hand e29285e634086352946a0e7090d73106"),
 "text": ([shape([("s", "M14 6.6 V21.4 M11.2 5.6 C12.8 5.6 14 6 14 7.4 C14 6 15.2 5.6 16.8 5.6 M11.2 22.4 C12.8 22.4 14 22 14 20.6 C14 22 15.2 22.4 16.8 22.4", 1.75)])], (14, 14), "xterm ibeam vertical-text"),
 "wait": ([ring(i / F) for i in range(F)], (14, 14), "watch"),
 "progress": ([arrow + ring(i / F, 20.8, 20.8, 4.7) for i in range(F)], (4.9, 4.1), "left_ptr_watch half-busy"),
 "crosshair": ([shape([("s", "M14 4.6 V10 M14 18 V23.4 M4.6 14 H10 M18 14 H23.4", 1.9), ("s", "M14 14 V14.01", 2.2)])], (14, 14), "cross tcross cell plus"),
 "move": ([move], (14, 14), "all-scroll fleur size_all all-resize"),
 "ew-resize": ([arrows(0)], (14, 14), "e-resize w-resize col-resize sb_h_double_arrow left_side right_side size_hor h_double_arrow split_h"),
 "ns-resize": ([arrows(90)], (14, 14), "n-resize s-resize row-resize sb_v_double_arrow top_side bottom_side size_ver v_double_arrow split_v"),
 "nwse-resize": ([arrows(45)], (14, 14), "nw-resize se-resize top_left_corner bottom_right_corner size_fdiag"),
 "nesw-resize": ([arrows(-45)], (14, 14), "ne-resize sw-resize top_right_corner bottom_left_corner size_bdiag"),
 "grab": ([grab], (14, 14), "openhand hand-grab"),
 "grabbing": ([fist], (14, 14), "closedhand dnd-move dnd-none"),
 "not-allowed": (['<circle cx="14" cy="14" r="8.2" fill="none" stroke="EDGE" stroke-width="6"/><path d="M8.6 8.6 L19.4 19.4" stroke="EDGE" stroke-width="6"/><circle cx="14" cy="14" r="8.2" fill="none" stroke="url(#r)" stroke-width="3"/><path d="M8.6 8.6 L19.4 19.4" stroke="url(#r)" stroke-width="3"/>'], (14, 14), "no-drop forbidden crossed_circle dnd-no-drop"),
 "copy": ([badge("M20.8 18.6 V23.4 M18.4 21 H23.2")], (4.9, 4.1), "dnd-copy dnd-ask"),
 "alias": ([badge("M18.8 23 L22.6 19.2 M19.6 19 H22.8 V22.2")], (4.9, 4.1), "link dnd-link"),
 "help": ([badge("M19.3 19.7 A1.55 1.55 0 1 1 20.8 21.4 V21.7 M20.8 23.4 V23.41")], (4.9, 4.1), "question_arrow whats_this left_ptr_help"),
 "zoom-in": ([lens("M12.4 9 V15.8 M9 12.4 H15.8")], (12.4, 12.4), ""),
 "zoom-out": ([lens("M9 12.4 H15.8")], (12.4, 12.4), ""),
 "context-menu": ([badge("M18.6 19.6 H23 M18.6 22.4 H23")], (4.9, 4.1), ""),
}
# il volume: la freccia è piegata come un aereo di carta (una faccia in luce, una in ombra), le mani prendono luce da in alto a sinistra
PIEGA = rounded([(4.4, 3.6, .1), (13.6, 14.4, .1), (10.7, 23.4, .1), (2, 24, .1)])
CRESTA = '<path d="M4.9 4.2 L13.55 14.3" stroke="#fff" stroke-width=".7" stroke-linecap="round" opacity=".55"/>'
def svg(corpo, px, extra=""):
    im = QImage(px, px, QImage.Format.Format_RGBA8888); im.fill(0); p = QPainter(im); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(QByteArray(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BOX} {BOX}"><defs>{extra}</defs>{corpo}</svg>'.encode())).render(p, QRectF(0, 0, px, px)); p.end()
    return Image.frombytes("RGBA", (px, px), bytes(im.constBits())[: px * px * 4])
def volume(body, px, st):
    """ombre e luci, solo dentro la parte colorata"""
    from PIL import ImageChops
    if body.startswith(arrow):
        o = {"blu": ("#0B35A8", .62), "notte": ("#030817", .6), "bianco": ("#8FAAD8", .62)}[st]
        l = svg(f'<path d="{PIEGA}" fill="{o[0]}" opacity="{o[1]}"/>' + CRESTA, px); m = svg(f'<path d="{ARROW}" fill="#fff"/>', px)
    elif body in (hand, grab, fist, move):
        l = svg('<rect width="30" height="30" fill="url(#v)"/>', px, '<linearGradient id="v" gradientUnits="userSpaceOnUse" x1="8" y1="5" x2="21" y2="25"><stop offset="0" stop-color="#fff" stop-opacity=".42"/><stop offset=".42" stop-color="#fff" stop-opacity="0"/><stop offset=".6" stop-color="#04103A" stop-opacity="0"/><stop offset="1" stop-color="#04103A" stop-opacity=".38"/></linearGradient>')
        m = svg(body.replace("EDGE", "none").replace("url(#g)", "#fff").replace("MARK", "none"), px)
    else: return None
    l.putalpha(ImageChops.multiply(l.getchannel("A"), m.getchannel("A"))); return l
def draw(body, px, st):
    ombre = volume(body, px, st)
    _, top, low, edge, mark, _ = STYLES[st]; body = body.replace("EDGE", edge).replace("MARK", mark)
    im = QImage(px, px, QImage.Format.Format_RGBA8888); im.fill(0)
    p = QPainter(im); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BOX} {BOX}"><defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="7" y1="3" x2="19" y2="25"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{low}"/></linearGradient>'
           f'<linearGradient id="r" gradientUnits="userSpaceOnUse" x1="8" y1="5" x2="20" y2="23"><stop offset="0" stop-color="#FF6B62"/><stop offset="1" stop-color="#D9252F"/></linearGradient></defs>{body}</svg>')
    QSvgRenderer(QByteArray(svg.encode())).render(p, QRectF(0, 0, px, px)); p.end()
    top_ = Image.frombytes("RGBA", (px, px), bytes(im.constBits())[: px * px * 4])
    if ombre:                                   # sotto ai distintivi (copia, aiuto…) la freccia sì, il distintivo no
        if body.startswith(arrow) and body != arrow.replace("EDGE", edge).replace("MARK", mark):
            from PIL import ImageChops
            k = svg('<circle cx="20.8" cy="20.9" r="6.1" fill="#fff"/>', px).getchannel("A"); ombre.putalpha(ImageChops.multiply(ombre.getchannel("A"), ImageChops.invert(k)))
        top_ = Image.alpha_composite(top_, ombre)
    u = px / BOX; a = Image.new("L", (px, px)); a.paste(top_.getchannel("A"), (0, round(1.0 * u)))         # ombra vera, sfumata
    sh = Image.new("RGBA", (px, px), (6, 16, 44, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(1.0 * u)).point(lambda v: int(v * .42)))
    return Image.alpha_composite(sh, top_)
def raw(im):                                    # XCursor vuole BGRA già moltiplicato per la trasparenza
    from PIL import ImageChops
    r, g, b, a = im.split(); return Image.merge("RGBA", [ImageChops.multiply(c, a) for c in (b, g, r)] + [a]).tobytes()
def theme(st, base):
    d = os.path.join(base, STYLES[st][0]); out = os.path.join(d, "cursors"); os.makedirs(out, exist_ok=True)
    for name, (frames, hot, alt) in C.items():
        chunks = []
        for s in SIZES:
            px = round(s * BOX / 24)
            for b in frames:
                chunks.append((s, struct.pack("<IIIIIIIII", 36, 0xFFFD0002, s, 1, px, px, round(hot[0] * px / BOX), round(hot[1] * px / BOX), 45 if len(frames) > 1 else 0) + raw(draw(b, px, st))))
        off = 16 + 12 * len(chunks); toc = b""
        for s, c in chunks: toc += struct.pack("<III", 0xFFFD0002, s, off); off += len(c)
        with open(os.path.join(out, name), "wb") as f: f.write(struct.pack("<4sIII", b"Xcur", 16, 0x10000, len(chunks)) + toc + b"".join(c for _, c in chunks))
        for a in alt.split():
            q = os.path.join(out, a)
            if os.path.lexists(q): os.remove(q)
            os.symlink(name, q)
    with open(os.path.join(d, "index.theme"), "w") as f: f.write(f"[Icon Theme]\nName={STYLES[st][5]}\nComment=Cursore di Orbita\n")     # niente Inherits: Hyprland legge i temi in ordine alfabetico e Adwaita coprirebbe il nostro
    with open(os.path.join(d, "cursor.theme"), "w") as f: f.write(f"[Icon Theme]\nName={STYLES[st][5]}\nInherits={STYLES[st][0]}\n")
    prev = os.path.join(base, "..", "orbita", "cursori"); os.makedirs(prev, exist_ok=True)
    for n in ("default", "pointer"): draw(C[n][0][0], 168, st).save(os.path.join(prev, f"{st}-{n}.png"))      # anteprime per Impostazioni
if __name__ == "__main__":
    if sys.argv[1] != "-":
        for st in STYLES: theme(st, sys.argv[1])
    if len(sys.argv) > 2:
        im = Image.new("RGBA", (1140, 1260))
        for k, st in enumerate(STYLES):
            for h, bg in enumerate(("#E4EDF8", "#141B2A")):
                im.paste(bg, (h * 570, k * 420, h * 570 + 570, k * 420 + 420))
                for i, (n, v) in enumerate(C.items()):
                    q = draw(v[0][len(v[0]) // 5], 84, st); im.alpha_composite(q, (h * 570 + 8 + i % 6 * 93, k * 420 + 8 + i // 6 * 92))
                    q = draw(v[0][len(v[0]) // 5], 28, st); im.alpha_composite(q, (h * 570 + 12 + i * 31, k * 420 + 340))
        im.save(sys.argv[2])
