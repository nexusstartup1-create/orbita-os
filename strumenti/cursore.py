#!/usr/bin/env python3
"""Cursore "Orbita": forme morbide disegnate da noi, scritte nel formato XCursor. Tre colori: blu, notte, bianco.
Servono Pillow e rsvg-convert (librsvg2-bin):  python3 strumenti/cursore.py CARTELLA_ICONE [anteprima.png]     (CARTELLA_ICONE = - : solo l'anteprima)
Scrive i temi Orbita, Orbita-notte e Orbita-bianco e le anteprime per Impostazioni. Con "sagoma" scrive il percorso della freccia, lo stesso di Cursore.qml (Astro).

Il disegno sta in un riquadro di 30 unità: alla grandezza 24 un'unità è un pixel. Le righe dritte si appoggiano ai pixel interi, a ogni grandezza."""
import io, math, os, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageChops, ImageFilter
SIZES = (24, 32, 36, 48, 64, 72, 96)            # 24 32 48 in Impostazioni; le altre sono le stesse sugli schermi a 1,5x, 2x e 3x
BOX = 30
F, PASSO = 24, 45                               # attesa: disegni in un giro e millesimi per disegno
EDGE = 1.45                                     # bordo, in unità
# tema, sopra, sotto, faccia in ombra, bordo, filo attorno al bordo (lo stacca dagli sfondi del suo stesso colore), distintivo, nome leggibile
STYLES = {"blu":    ("Orbita",        "#4FA8FF", "#1B66F0", "#0F45C4", "#FFFFFF", ("#0B1F4D", .34), "#12306F", "Orbita"),
          "notte":  ("Orbita-notte",  "#2C4274", "#101C3D", "#0A1229", "#FFFFFF", ("#0B1F4D", .34), "#1F7CF0", "Orbita notte"),
          "bianco": ("Orbita-bianco", "#FFFFFF", "#EAF1FC", "#C3D3EE", "#17326B", ("#FFFFFF", .42), "#1F7CF0", "Orbita bianco")}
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
def shape(parts, sopra="", edge=EDGE, tf="", col="EDGE", fill="url(#g)"):
    """una sagoma è fatta di pezzi ("p", percorso pieno) o ("s", tratto, spessore): prima tutti larghi (bordo), poi tutti pieni"""
    def lay(c, e):
        o = ""
        for q in parts:
            if q[0] == "p": o += f'<path d="{q[1]}" fill="{c}" stroke="{c}" stroke-width="{2 * e}" stroke-linejoin="round"/>'
            else: o += f'<path d="{q[1]}" fill="none" stroke="{c}" stroke-width="{q[2] + 2 * e}" stroke-linecap="{q[3] if len(q) > 3 else "round"}" stroke-linejoin="round"/>'
        return o
    return f'<g transform="{tf}">{lay(col, edge)}{lay(fill, 0)}{sopra}</g>'
def fili(l, w=.95): return "".join(f'<path d="{d}" fill="none" stroke="EDGE" stroke-width="{w}" stroke-linecap="round"/>' for d in l)

# ── la freccia: piegata come un aereo di carta, una faccia in luce e una in ombra ──
PUNTA, ALA, CODA, TACCA = (4.2, 3.2), (21.6, 12.1), (9.5, 23.3), (12.7, 14.4)
ARROW = rounded([(*PUNTA, 1.25), (*ALA, 1.7), (*TACCA, 1.2), (*CODA, 1.7)])
def _oltre(a, b, k): return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
OMBRA = "M{} {} L{} {} L{} 30 L-2 30 L-2 0Z".format(*_oltre(TACCA, PUNTA, 1.3), *_oltre(PUNTA, TACCA, 1.3), CODA[0] + 9)
def freccia(u=1): return shape([("p", ARROW)], f'<clipPath id="f"><path d="{ARROW}"/></clipPath><path d="{OMBRA}" fill="SCURA" clip-path="url(#f)"/>')
HOT = (4.6, 3.6)
def faccia():
    """la sola faccia in ombra come percorso chiuso: in QML non c'è il ritaglio"""
    import re
    n = [float(v) for v in re.findall(r"-?[\d.]+", ARROW)]; p = list(zip(n[::2], n[1::2])); m = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    def meta(q): a, b, c = m(q[0], q[1]), m(q[1], q[2]), m(q[2], q[3]); d, e = m(a, b), m(b, c); return a, d, m(d, e), e, c      # la curva tagliata a metà
    t, k = meta(p[0:4]), meta(p[8:12]); f = lambda *v: " ".join(f"{x:.3f} {y:.3f}" for x, y in v)
    return f"M{f(k[2])} C{f(k[3], k[4], p[11])} L{f(p[12])} C{f(*p[13:16])} L{f(p[0])} C{f(t[0], t[1], t[2])} Z"

# ── le righe dritte: spessori interi e bordi sui pixel ──
class Riga:
    def __init__(s, u, largo=1.9, bordo=1.25):
        s.u = u; s.n = max(2, round(largo * u)); s.w = s.n / u; s.e = max(1, round(bordo * u)) / u
        h = math.floor(14.5 * u); s.c = (h + (.5 if s.n % 2 else 0)) / u            # il centro, sul pixel attivo
    def px(s, v): return round(v * s.u) / s.u
def testo(u, tf=""):
    r = Riga(u); c, w = r.c, r.w; a, b = r.px(6), r.px(23); k = r.px(3)
    d = (f"M{c} {a + w} V{b - w}", f"M{c - k} {a + w / 2} H{c + k}", f"M{c - k} {b - w / 2} H{c + k}")
    return shape([("s", d[0], w, "butt"), ("s", d[1], w * .98), ("s", d[2], w * .98)], edge=r.e, tf=tf.format(c=c))
def mirino(u):
    r = Riga(u, 1.7); c, w = r.c, r.w; g, l = 4, 9.6
    return shape([("s", f"M{c} {c - l} V{c - g} M{c} {c + g} V{c + l} M{c - l} {c} H{c - g} M{c + g} {c} H{c + l}", w), ("s", f"M{c} {c} V{c + .01}", w * 1.15)], edge=r.e)
def cella(u):
    r = Riga(u, 3.6); c = r.c; return shape([("s", f"M{c} {c - 6.2} V{c + 6.2} M{c - 6.2} {c} H{c + 6.2}", r.w)], edge=r.e)
def testa(c, d, a, s=1.0):                      # punta di freccia morbida a distanza d dal centro, girata di a gradi
    pts = [(d, 0, .8), (d - 4.7 * s, -4.4 * s, 1), (d - 4.7 * s, 4.4 * s, 1)]; k, n = math.cos(math.radians(a)), math.sin(math.radians(a))
    return ("p", rounded([(c + x * k - y * n, c + x * n + y * k, r) for x, y, r in pts]))
def doppia(a):
    def f(u):
        r = Riga(u, 2.4); c = r.c; return shape([("s", f"M{c - 6.6} {c} H{c + 6.6}", r.w, "butt"), testa(c, 10.4, 0), testa(c, 10.4, 180)], edge=r.e, tf=f"rotate({a} {c} {c})")
    return f
def sposta(u):
    r = Riga(u, 2.2); c = r.c; return shape([("s", f"M{c} {c - 8} V{c + 8} M{c - 8} {c} H{c + 8}", r.w, "butt")] + [testa(c, 11.6, a, .88) for a in (0, 90, 180, 270)], edge=r.e)
def divide(a):                                  # il confine fra due colonne o due righe: la riga ferma in mezzo e le punte ai lati
    def f(u):
        r = Riga(u, 2); c = r.c
        return shape([("s", f"M{c} {r.px(6)} V{2 * c - r.px(6)}", r.w), ("s", f"M{c - 7} {c} H{c - 4.4} M{c + 4.4} {c} H{c + 7}", r.w, "round"), testa(c, 11.3, 0, .82), testa(c, 11.3, 180, .82)], edge=r.e, tf=f"rotate({a} {c} {c})")
    return f

# ── le mani: dita staccate da un filo del colore del bordo ──
def indice(u=1): return shape([("s", "M12 5.6 V16", 3.7), ("s", "M15.8 12.6 V18", 3.6), ("s", "M19.4 13.4 V18", 3.6), ("s", "M22.6 14.9 V18.6", 3.1), ("s", "M7.2 15.6 L11.4 20.4", 3.5),
                             ("p", rounded([(10.2, 14.6, .4), (24.1, 15.6, .4), (24.1, 20.4, 3.6), (21.2, 25.6, 2.2), (13.4, 25.6, 2.6), (9.4, 20, 1)]))], fili(["M13.95 12.6 V17.4", "M17.6 13.4 V17.6", "M21.15 14.6 V17.8"]))
def aperta(u=1): return shape([("s", "M10.6 7.6 V17", 3.4), ("s", "M14.3 5.4 V17", 3.4), ("s", "M18 6.2 V17", 3.4), ("s", "M21.5 9 V17.6", 3.1), ("s", "M6 14.4 L10.4 19.8", 3.4),
                             ("p", rounded([(8.9, 13, .4), (23.05, 13, .4), (23.05, 19.6, 3.8), (20, 25, 2.2), (12.8, 25, 2.6), (8.9, 19.4, 1)]))], fili(["M12.45 6.6 V14.6", "M16.15 5.8 V14.6", "M19.85 7.8 V14.9"]))
def pugno(u=1): return shape([("s", "M10.6 12.4 V17", 3.4), ("s", "M14.3 11.4 V17", 3.4), ("s", "M18 11.8 V17", 3.4), ("s", "M21.5 13.2 V17.6", 3.1), ("s", "M7.6 17 L10.4 20", 3.4),
                            ("p", rounded([(8.9, 13.4, .4), (23.05, 14, .4), (23.05, 19.6, 3.8), (20, 25, 2.2), (12.8, 25, 2.6), (8.4, 19.4, 1)]))], fili(["M12.45 12 V15.8", "M16.15 11.6 V15.8", "M19.85 12.6 V16"]))

# ── attesa: il logo, con la luna che gira nella sua apertura ──
def anello(k, cx=14.5, cy=14.5, r=8.6):
    a = 2 * math.pi * k - math.pi / 4; g = .66; x, y = cx + r * math.cos(a), cy + r * math.sin(a); w = r * .29; e = 1.3 if r > 6 else 1.15; b, z = a + g, a + 2 * math.pi - g
    arco = f"M{cx + r * math.cos(b):.3f} {cy + r * math.sin(b):.3f} A{r} {r} 0 1 1 {cx + r * math.cos(z):.3f} {cy + r * math.sin(z):.3f}"
    return shape([("s", arco, w), ("s", f"M{cx} {cy} h.01", r * .84)], edge=e) + shape([("s", f"M{x:.3f} {y:.3f} h.01", r * .5)], edge=e * .9, fill="SEGNO")
def segno(d, col="SEGNO", w=1.75):              # il distintivo accanto alla freccia
    return lambda u: freccia() + f'<circle cx="21" cy="21.4" r="6.3" fill="ORLO"/><circle cx="21" cy="21.4" r="5" fill="{col}"/><path d="{d}" stroke="#fff" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
def menu(u): return freccia() + '<rect x="14.8" y="15.2" width="12.4" height="12.4" rx="3.6" fill="ORLO"/><rect x="16" y="16.4" width="10" height="10" rx="2.5" fill="SEGNO"/><path d="M18.4 19.5 H23.6 M18.4 21.5 H23.6 M18.4 23.5 H21.6" stroke="#fff" stroke-width="1" stroke-linecap="round"/>'
def lente(d):
    return lambda u: (f'<path d="M18.4 18.4 L23.4 23.4" stroke="EDGE" stroke-width="{3.8 + 2 * EDGE}" stroke-linecap="round"/><circle cx="12.5" cy="12.5" r="{7.9 + EDGE}" fill="EDGE"/><path d="M18.4 18.4 L23.4 23.4" stroke="url(#g)" stroke-width="3.8" stroke-linecap="round"/>'
                      f'<circle cx="12.5" cy="12.5" r="7.9" fill="url(#g)"/><circle cx="12.5" cy="12.5" r="VETRO" fill="#fff"/><path d="{d}" stroke="SEGNO" stroke-width="2" stroke-linecap="round" fill="none"/>')
def vietato(u):
    c = 14.5; r = 8.2; k = r * math.sqrt(.5); return shape([("s", f"M{c - r} {c} a{r} {r} 0 1 1 {2 * r} 0 a{r} {r} 0 1 1 {-2 * r} 0 M{c - k} {c - k} L{c + k} {c + k}", 3)], col="#FFFFFF", fill="url(#r)", edge=1.3)
def ferme(f): return [f]
C_ = (14.5, 14.5)
# nome: (disegni, punto attivo in unità, nomi alternativi: Wayland, X11 e i numeri con cui i programmi vecchi chiamano le stesse forme)
C = {
 "default": (ferme(freccia), HOT, "left_ptr arrow top_left_arrow right_ptr draft_large draft_small X_cursor pirate center_ptr up-arrow wayland-cursor"),
 "pointer": (ferme(indice), (12, 4.6), "hand hand1 hand2 pointing_hand e29285e634086352946a0e7090d73106 9d800788f1b08800ae810202380a0822"),
 "text": (ferme(testo), C_, "xterm ibeam 048008013003cff3c00c801001200000"),
 "vertical-text": (ferme(lambda u: testo(u, "rotate(90 {c} {c})")), C_, ""),
 "wait": ([lambda u, i=i: anello(i / F) for i in range(F)], C_, "watch clock"),
 "progress": ([lambda u, i=i: freccia() + anello(i / F, 20.9, 21.2, 4.9) for i in range(F)], HOT, "left_ptr_watch half-busy 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599"),
 "crosshair": (ferme(mirino), C_, "cross tcross cross_reverse diamond_cross target dotbox draped_box icon pencil color-picker"),
 "cell": (ferme(cella), C_, "plus"),
 "move": (ferme(sposta), C_, "all-scroll fleur size_all all-resize 4498f0e0c1937ffe01fd06f973665830"),
 "ew-resize": (ferme(doppia(0)), C_, "e-resize w-resize sb_h_double_arrow left_side right_side size_hor h_double_arrow left_tee right_tee sb_left_arrow sb_right_arrow 028006030e0e7ebffc7f7070c0600140"),
 "ns-resize": (ferme(doppia(90)), C_, "n-resize s-resize sb_v_double_arrow top_side bottom_side size_ver v_double_arrow double_arrow top_tee bottom_tee sb_up_arrow sb_down_arrow 00008160000006810000408080010102"),
 "nwse-resize": (ferme(doppia(45)), C_, "nw-resize se-resize top_left_corner bottom_right_corner size_fdiag bd_double_arrow ul_angle lr_angle c7088f0f3e6c8088236ef8e1e3e70000"),
 "nesw-resize": (ferme(doppia(-45)), C_, "ne-resize sw-resize top_right_corner bottom_left_corner size_bdiag fd_double_arrow ur_angle ll_angle fcf1c3c7cd4491d801f1e1c78f100000"),
 "col-resize": (ferme(divide(0)), C_, "split_h 14fef782d02440884392942c11205230"),
 "row-resize": (ferme(divide(90)), C_, "split_v 2870a09082c103050810ffdffffe0204"),
 "grab": (ferme(aperta), C_, "openhand hand-grab 5aca4d189052212118709018842178c0"),
 "grabbing": (ferme(pugno), C_, "closedhand dnd-move dnd-none 208530c400c041818281048008011002 9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff"),
 "not-allowed": (ferme(vietato), C_, "forbidden crossed_circle circle 03b6e0fcb3499374a867c041f52298f0"),
 "no-drop": (ferme(segno("M19.1 19.5 L22.9 23.3 M22.9 19.5 L19.1 23.3", "url(#r)")), HOT, "dnd-no-drop dnd_no_drop"),
 "copy": (ferme(segno("M21 18.9 V23.9 M18.5 21.4 H23.5")), HOT, "dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8"),
 "alias": (ferme(segno("M19 23.4 L22.8 19.6 M19.8 19.4 H23 V22.6")), HOT, "link dnd-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3109214a4fbd64ab0fc8"),
 "help": (ferme(segno("M19.3 20 A1.7 1.7 0 1 1 21 21.8 V22 M21 24 V24.01", w=1.6)), HOT, "question_arrow whats_this left_ptr_help dnd-ask 5c6cd98b3f3ebcb1f9c7f1c204630408 d9ce0ab605698f320427677b458ad60b"),
 "zoom-in": (ferme(lente("M12.5 9.4 V15.6 M9.4 12.5 H15.6")), (12.5, 12.5), "f41c0e382c94c0958e07017e42b00462"),
 "zoom-out": (ferme(lente("M9.4 12.5 H15.6")), (12.5, 12.5), "f41c0e382c97c0938e07017e42800402"),
 "context-menu": (ferme(menu), HOT, ""),
}
def draw(f, px, st):
    _, top, low, scura, edge, (filo, fa), segno_, _ = STYLES[st]; u = px / BOX
    if f is vietato: filo, fa = STYLES["blu"][5]                                 # il divieto ha il bordo bianco in tutti e tre i colori
    corpo = f(u).replace("EDGE", edge).replace("ORLO", edge).replace("SCURA", scura).replace("SEGNO", segno_).replace("VETRO", "5.5" if st != "bianco" else "6.6")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 {BOX} {BOX}"><defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="8" y1="4" x2="17" y2="25"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{low}"/></linearGradient>'
           f'<linearGradient id="r" gradientUnits="userSpaceOnUse" x1="8" y1="5" x2="20" y2="24"><stop offset="0" stop-color="#F4564F"/><stop offset="1" stop-color="#D3202C"/></linearGradient></defs>{corpo}</svg>')
    im = Image.open(io.BytesIO(subprocess.run(["rsvg-convert", "-f", "png"], input=svg.encode(), stdout=subprocess.PIPE, check=True).stdout)).convert("RGBA"); a = im.getchannel("A")
    # il filo: la sagoma allargata di mezzo pixel o poco più, sotto a tutto; poi l'ombra, appena sotto
    grande = a.resize((px * 4, px * 4), Image.BICUBIC); raggio = max(2, round(.62 * u * 4)); largo = grande.filter(ImageFilter.GaussianBlur(raggio * .55)).point(lambda v: min(255, v * 4)).resize((px, px), Image.BOX)
    def velo(m, c, k): z = Image.new("RGBA", (px, px), c); z.putalpha(m.point(lambda v: int(v * k))); return z
    giu = Image.new("L", (px, px)); giu.paste(a, (0, max(1, round(.9 * u)))); r = velo(giu.filter(ImageFilter.GaussianBlur(.95 * u)), "#06102C", .36)
    return Image.alpha_composite(Image.alpha_composite(r, velo(largo, filo, fa)), im)
def raw(im):                                    # XCursor vuole BGRA già moltiplicato per la trasparenza
    r, g, b, a = im.split(); return Image.merge("RGBA", [ImageChops.multiply(c, a) for c in (b, g, r)] + [a]).tobytes()
def ritaglia(ims, px, hx, hy):
    """via l'aria attorno, uguale per tutti i disegni di un giro. I lati restano multipli di 12 (di 4 i piccoli): così si dividono per la scala dello schermo, altrimenti certi programmi si chiudono"""
    bb = [i.getchannel("A").point(lambda v: 255 if v > 2 else 0).getbbox() for i in ims]; x, y = min(min(b[0] for b in bb), hx), min(min(b[1] for b in bb), hy); w, h = max(b[2] for b in bb) - x, max(b[3] for b in bb) - y
    m = 12 if px >= 60 else 4; w, h = -(-w // m) * m, -(-h // m) * m; return [i.crop((x, y, x + w, y + h)) for i in ims], hx - x, hy - y
def theme(st, base, giro):
    d = os.path.join(base, STYLES[st][0]); out = os.path.join(d, "cursors"); os.makedirs(out, exist_ok=True)
    for v in os.listdir(out): os.remove(os.path.join(out, v))
    for name, (frames, hot, alt) in C.items():
        chunks = []
        for s in SIZES:
            px = s * BOX // 24; ims, hx, hy = ritaglia(list(giro.map(lambda f: draw(f, px, st), frames)), px, math.floor(hot[0] * px / BOX), math.floor(hot[1] * px / BOX))
            for im in ims: chunks.append((s, struct.pack("<IIIIIIIII", 36, 0xFFFD0002, s, 1, im.width, im.height, hx, hy, PASSO if len(frames) > 1 else 0) + raw(im)))
        off = 16 + 12 * len(chunks); toc = b""
        for s, c in chunks: toc += struct.pack("<III", 0xFFFD0002, s, off); off += len(c)
        with open(os.path.join(out, name), "wb") as f: f.write(struct.pack("<4sIII", b"Xcur", 16, 0x10000, len(chunks)) + toc + b"".join(c for _, c in chunks))
        for a in alt.split(): os.symlink(name, os.path.join(out, a))
    with open(os.path.join(d, "index.theme"), "w") as f: f.write(f"[Icon Theme]\nName={STYLES[st][-1]}\nComment=Cursore di Orbita\n")     # niente Inherits: Hyprland legge i temi in ordine alfabetico e Adwaita coprirebbe il nostro
    with open(os.path.join(d, "cursor.theme"), "w") as f: f.write(f"[Icon Theme]\nName={STYLES[st][-1]}\nInherits={STYLES[st][0]}\n")
    prev = os.path.join(base, "..", "orbita", "cursori"); os.makedirs(prev, exist_ok=True)
    for n in ("default", "pointer"): draw(C[n][0][0], 168, st).save(os.path.join(prev, f"{st}-{n}.png"))      # anteprime per Impostazioni
if __name__ == "__main__":
    if sys.argv[1:] == ["sagoma"]: print(ARROW); print(faccia()); sys.exit()
    with ThreadPoolExecutor(4) as giro:
        if sys.argv[1] != "-":
            for st in STYLES: theme(st, sys.argv[1], giro)
        if len(sys.argv) > 2:
            im = Image.new("RGBA", (1140, 1500))
            for k, st in enumerate(STYLES):
                for h, bg in enumerate(("#E4EDF8", "#141B2A")):
                    im.paste(bg, (h * 570, k * 500, h * 570 + 570, k * 500 + 500))
                    for i, (n, v) in enumerate(C.items()):
                        q = draw(v[0][len(v[0]) // 5], 84, st); im.alpha_composite(q, (h * 570 + 8 + i % 6 * 93, k * 500 + 8 + i // 6 * 86))
                        q = draw(v[0][len(v[0]) // 5], 30, st); im.alpha_composite(q, (h * 570 + 12 + i % 17 * 32, k * 500 + 442 + i // 17 * 28 - 0))
            im.save(sys.argv[2])
