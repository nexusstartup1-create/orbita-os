"""I titoli li disegna Qt in un PNG grande come il fotogramma: il testo non passa mai per la riga di comando di ffmpeg."""
import hashlib, json, os
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath

def carattere(fam, px, peso, spazio=0.):
    f = QFont(fam); f.setPixelSize(max(4, round(px))); f.setWeight(QFont.Weight(peso)); f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias); f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if spazio: f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + spazio)
    return f
def spezza(t, m, w):
    """va a capo dove dice chi scrive, e dove non ci sta più"""
    out = []
    for r in t.split("\n")[:12]:
        riga = ""
        for p in r.split(" "):
            q = p if not riga else riga + " " + p
            if riga and m.horizontalAdvance(q) > w: out.append(riga); riga = p
            else: riga = q
            while m.horizontalAdvance(riga) > w and len(riga) > 1:
                k = next((i for i in range(len(riga), 0, -1) if m.horizontalAdvance(riga[:i]) <= w), 1); out.append(riga[:k]); riga = riga[k:]
        out.append(riga)
    return out[:14]
def scritta(x, y, f, t): p = QPainterPath(); p.addText(x, y, f, t); p.setFillRule(Qt.FillRule.WindingFill); return p      # senza, dove i tratti di una lettera si incrociano resta un buco
def contrasto(c): return QColor("#101828") if c.lightnessF() > .55 else QColor("#FFFFFF")

def disegna(t, W, H):
    """tutte le misure vengono dal lato corto: in verticale e in orizzontale il titolo ha lo stesso peso.
    Si compone sempre come se il lato corto fosse 1080 e poi si scala: le righe vanno a capo nello stesso punto in anteprima e nel file esportato"""
    im = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied); im.fill(0); g = QPainter(im); g.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing); z = min(W, H) / 1080; g.scale(z, z); W, H = W / z, H / z
    u, c, st = min(W, H) / 100, QColor(t["colore"]), t["stile"]; k = u * t["misura"]; testo = t["testo"].strip("\n") or " "; largo = W * .84
    fam, px, peso, sp = {"grande": ("Space Grotesk", 12, 700, -2), "etichetta": ("Manrope", 5.4, 800, 0), "sottotitolo": ("Manrope", 5, 700, 0), "due-righe": ("Space Grotesk", 9, 700, -1), "macchina": ("JetBrains Mono", 5.6, 600, 0)}[st]
    f = carattere(fam, px * k, peso, sp); m = QFontMetricsF(f); righe = spezza(testo, m, largo); alt = m.height() * (1. if st == "grande" else 1.08); f2 = None
    if st == "due-righe":           # la prima riga è il nome, le altre dicono chi è
        prima, _, dopo = testo.partition("\n"); righe = spezza(prima, m, largo); f2 = carattere("Manrope", 4.4 * k, 600); m2 = QFontMetricsF(f2); sotto = spezza(dopo, m2, largo) if dopo else []
        h = alt * len(righe) + (m2.height() * 1.15 * len(sotto) + 1.5 * k if sotto else 0)
    else: h = alt * len(righe)
    y = {"alto": H * .09, "centro": (H - h) / 2, "basso": H * .91 - h}[t["dove"]]
    def ombra(p): g.fillPath(p.translated(0, .35 * k), QColor(0, 0, 0, 70)); g.fillPath(p, c)
    if st == "due-righe":
        x = W * .08; g.fillRect(QRectF(x, y + alt * .1, .9 * k, h - alt * .15), c); x += 3 * k
        for r in righe: p = scritta(x, y + m.ascent(), f, r); ombra(p); y += alt
        y += 1.5 * k
        for r in sotto: p = scritta(x, y + m2.ascent(), f2, r); ombra(p); y += m2.height() * 1.15
    else:
        for r in righe:
            w = m.horizontalAdvance(r); x = (W - w) / 2
            if st in ("etichetta", "sottotitolo", "macchina") and r.strip():
                q = QRectF(x - 2.4 * k, y - .5 * k, w + 4.8 * k, m.height() + 1. * k); fondo = c if st == "etichetta" else QColor(16, 24, 40, 235 if st == "macchina" else 190); b = QPainterPath(); b.addRoundedRect(q, *([1.1 * k] * 2 if st != "etichetta" else [q.height() / 2] * 2)); g.fillPath(b, fondo)
                p = scritta(x, y + m.ascent(), f, r); g.fillPath(p, contrasto(c) if st == "etichetta" else c)
            else: p = scritta(x, y + m.ascent(), f, r); ombra(p)
            y += alt + (1.6 * k if st in ("etichetta", "macchina") else 0)
    g.end(); return im

def png(t, W, H, dove):
    """il file del titolo, rifatto solo se è cambiato"""
    os.makedirs(dove, mode=0o700, exist_ok=True); f = os.path.join(dove, "t-" + hashlib.sha256(json.dumps([t, W, H, 2], sort_keys=True).encode()).hexdigest()[:24] + ".png")
    if not os.path.isfile(f):
        q = f"{f}.{os.getpid()}.parte"
        if not disegna(t, W, H).save(q, "PNG", 85): raise OSError("spazio")
        os.replace(q, f)
    return f
