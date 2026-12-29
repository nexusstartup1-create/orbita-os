"""Il motore di Ritocca: da una pila di livelli all'immagine. Lo stesso codice fa l'anteprima (un pezzo, in piccolo) e la foto esportata (tutta, a fasce).
Uno stato è un dizionario che non si modifica mai: se ne fa un altro. I punti colorati stanno a parte, nelle Pezze.
  stato    {W, H, taglio: [x, y, w, h] | None, ang, livelli: [dal basso all'alto], att: numero del livello attivo, sel: QImage Alpha8 | None}
  livello  {id, v, tipo: foto|pennello|testo|segni|sfuma|regola, nome, vis, blocca, op, fus, m: [6 numeri], px, masc, mm, mon, reg, testo, segni, sfuma}"""
import ctypes, functools, itertools, json, math, re
from bisect import bisect_left

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QColorSpace, QFont, QFontMetricsF, QImage, QImageReader, QImageWriter, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient, QTransform

F = QImage.Format.Format_ARGB32_Premultiplied; A8 = QImage.Format.Format_Alpha8; G8 = QImage.Format.Format_Grayscale8; RGB = QImage.Format.Format_RGB32
M = lambda n: getattr(QPainter.CompositionMode, "CompositionMode_" + n)
LISCIO = Qt.TransformationMode.SmoothTransformation; LIBERO = Qt.AspectRatioMode.IgnoreAspectRatio
HINT = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing
FUSIONI = {"normale": "SourceOver", "moltiplica": "Multiply", "scolora": "Screen", "sovrapponi": "Overlay", "scurisci": "Darken", "schiarisci": "Lighten", "soffusa": "SoftLight", "decisa": "HardLight", "brucia": "ColorBurn", "schiarita": "ColorDodge", "somma": "Plus", "differenza": "Difference", "esclusione": "Exclusion"}
UNO = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
PUNTI_MAX = 120_000_000                                     # oltre non si apre: servirebbero troppi giga
numero = itertools.count(1)


def T(m): return QTransform(*m)
def lista(t): return [t.m11(), t.m12(), t.m21(), t.m22(), t.dx(), t.dy()]
def vuota(w, h, f=F): i = QImage(max(1, int(w)), max(1, int(h)), f); i.fill(0); return i
def scala(i, w, h): return i.scaled(max(1, round(w)), max(1, round(h)), LIBERO, LISCIO)
def livello(tipo, nome, **k): return dict(dict(id=0, v=next(numero), tipo=tipo, nome=nome, vis=True, blocca=False, op=1.0, fus="normale", m=UNO, px=None, masc=None, mm=UNO, mon=True, reg={}, testo={}, segni=[], sfuma={}), **k)
def altro(l, **k): return dict(l, v=next(numero), **k)


def dipingi(i, modo, *f, op=1.0):
    """apre il pennello su un'immagine, sceglie il modo, disegna le immagini date (in 0,0) e chiude"""
    p = QPainter(i); p.setCompositionMode(M(modo)); p.setOpacity(op)
    for x in f: p.drawImage(0, 0, x)
    p.end(); return i


# ── byte: senza numpy, le tabelle le fa bytes.translate ──
def bytes_di(i):
    """i byte di un'immagine a 8 bit, senza il riempitivo in fondo alle righe"""
    w, h, s = i.width(), i.height(), i.bytesPerLine(); b = bytes(i.constBits())
    return b if s == w else b"".join(b[y * s:y * s + w] for y in range(h))
def da_bytes(b, w, h, f=A8): return QImage(b, w, h, w, f).copy()
def tabella(i, t, f=A8): return da_bytes(bytes_di(i).translate(t), i.width(), i.height(), f)
ROVESCIO = bytes(range(255, -1, -1))


# ── colore ──
def lin(v): return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
def enc(v): return 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055
def alza(l, g): return g * l / (1 + (g - 1) * l)            # più o meno luce senza bruciare: il nero resta nero e il bianco bianco
XYZ = [[.412391, .357584, .180481], [.212639, .715169, .072192], [.019331, .119195, .950532]]; PESI = XYZ[1]


@functools.lru_cache(64)
def primari(s):
    """i tre colori primari avvicinati al grigio di s: passando da qui la saturazione la fa il gestore dei colori, in un giro solo"""
    b = [sum(r) for r in XYZ]; o = []
    for j in range(3):
        c = [s * XYZ[i][j] + (1 - s) * PESI[j] * b[i] for i in range(3)]; o.append(QPointF(c[0] / sum(c), c[1] / sum(c)))
    return o


def spazio(s): return QColorSpace(QPointF(.3127, .3290), *primari(round(s, 4)), QColorSpace.TransferFunction.SRgb)


def curva(pts):
    """256 valori da 0 a 1 lungo i punti [x, y]: sale e scende senza ondeggiare (cubica monotona)"""
    p = sorted((min(1., max(0., float(x))), min(1., max(0., float(y)))) for x, y in pts); p = [q for i, q in enumerate(p) if not i or q[0] - p[i - 1][0] > 1e-4]
    if len(p) < 2: return [i / 255 for i in range(256)]
    d = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(p, p[1:])]; t = [d[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]; o = []; k = 0
    for i in range(256):
        x = i / 255
        if x <= p[0][0]: o.append(p[0][1]); continue
        if x >= p[-1][0]: o.append(p[-1][1]); continue
        while x > p[k + 1][0]: k += 1
        h = p[k + 1][0] - p[k][0]; u = (x - p[k][0]) / h
        o.append(min(1., max(0., (1 + 2 * u) * (1 - u) ** 2 * p[k][1] + u * (1 - u) ** 2 * h * t[k] + u * u * (3 - 2 * u) * p[k + 1][1] + u * u * (u - 1) * h * t[k + 1])))
    return o


CURSORI = ("luce", "contrasto", "ombre", "alteluci", "calore", "tinta", "saturazione", "nitidezza")
def neutra(r): return not r.get("bn") and not any(r.get(k) for k in CURSORI) and not r.get("curve")


@functools.lru_cache(96)
def trasformo(chiave, prima):
    """tutte le regolazioni di colore in una tabella per canale e una matrice.  prima: quanto schiarire (ombre) o scurire (alte luci) in partenza"""
    r = json.loads(chiave); v = lambda k: r.get(k, 0) / 100; g = 2 ** (v("luce") * 2.2); c = v("contrasto"); gp = 2 ** prima
    gan = [2 ** (v("calore") * .55), 2 ** (-v("tinta") * .4), 2 ** (-v("calore") * .55)]; n = sum(a * b for a, b in zip(gan, PESI)); gan = [x / n for x in gan]
    kk = 1 + 7 * max(c, 0); sg = lambda x: 1 / (1 + math.exp(-kk * (x - .5))); s0, s1 = sg(0), sg(1)
    cu = r.get("curve") or {}; tc = curva(cu["t"]) if cu.get("t") else None; o = []
    for ch, G in zip("rgb", gan):
        cc = curva(cu[ch]) if cu.get(ch) else None; q = []
        for i in range(256):
            x = enc(min(1, alza(alza(lin(i / 255), gp), g) * G))
            if c > 0: x += min(1, c * 1.6) * ((sg(x) - s0) / (s1 - s0) - x)
            elif c < 0: x = .5 + (x - .5) * (1 + c * .75)
            for t in (tc, cc):
                if t: f = min(1, max(0, x)) * 255; a = min(254, int(f)); x = t[a] + (t[a + 1] - t[a]) * (f - a)
            q.append(round(lin(min(1, max(0, x))) * 65535))
        o.append(q)
    s = .04 if r.get("bn") else max(.04, 1 + v("saturazione")); a = spazio(min(1, s)); a.setTransferFunctions(*o)
    return a.transformationToColorSpace(spazio(1 / max(1, s)))


def media(i, punti):
    """la media di un'immagine piena e delle sue copie spostate"""
    o = i.copy(); p = QPainter(o)
    for n, (x, y) in enumerate(punti, 2): p.setOpacity(1 / n); p.drawImage(x, y, i)
    p.end(); return o


GIRO = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]
def sfoca(i, r):
    """sfocatura larga di una maschera (Alpha8 o grigia): si rimpicciolisce, si fa la media, si riallarga"""
    if r < .4: return i
    f = i.format(); w, h = i.width(), i.height(); g = QImage(i.constBits(), w, h, i.bytesPerLine(), G8).copy().convertToFormat(RGB); k = max(1, r / 2)
    g = scala(g, w / k, h / k) if k > 1 else g
    for d in (1, 1) if r >= 2 else (1,): g = media(g, [(x * d, y * d) for x, y in GIRO])
    g = scala(g, w, h).convertToFormat(G8); return QImage(g.constBits(), w, h, g.bytesPerLine(), f).copy()


def affila(i, a, d):
    """nitidezza: si aggiunge la differenza dalla copia sfocata, quella in più e quella in meno a parte (8 bit non hanno il segno)"""
    b = i.convertToFormat(RGB); s = media(b, [(x * d, y * d) for x, y in GIRO])
    def meno(x, y): z = x.copy(); z.invertPixels(); dipingi(z, "Plus", y); z.invertPixels(); return z
    piu, giu = meno(b, s), meno(s, b); n = [min(1, a - k) for k in range(math.ceil(a))]
    for o in n: dipingi(b, "Plus", piu, op=o)
    b.invertPixels()
    for o in n: dipingi(b, "Plus", giu, op=o)
    b.invertPixels(); return dipingi(b.convertToFormat(F), "DestinationIn", i)


def regola(i, r, k, nebbia, dove):
    """una copia dell'immagine con le regolazioni r.  k: quanto è ingrandita · nebbia("ombre"|"alteluci"): dove agire, sfumato · dove: il rettangolo della tela intera"""
    if neutra(r): return i.copy()
    ch = json.dumps(r, sort_keys=True); o = i.colorTransformed(trasformo(ch, 0))
    for n, x in (("ombre", 1.9), ("alteluci", 1.9)):
        if r.get(n):
            t = i.colorTransformed(trasformo(ch, x * r[n] / 100)); p = QPainter(t); p.setRenderHints(HINT); p.setCompositionMode(M("DestinationIn")); p.drawImage(dove, nebbia(n)); p.end(); dipingi(o, "SourceAtop", t)
    if r.get("bn"): o = dipingi(o.convertToFormat(RGB).convertToFormat(G8).convertToFormat(F), "DestinationIn", o)
    if r.get("nitidezza"): o = affila(o, r["nitidezza"] / 100 * 2.2 * min(1, k), max(1, round(k)))
    return o


SOTTO = {"ombre": bytes(round(255 * max(0, 1 - i / 255 / .62) ** 1.1) for i in range(256)), "alteluci": bytes(round(255 * max(0, (i / 255 - .38) / .62) ** 1.1) for i in range(256))}


# ── i punti colorati di un livello o di una maschera ──
class Pezza:
    """un'immagine con le sue copie più piccole, già pronte per quando si guarda da lontano.  o: dove comincia (il pennello la fa crescere mentre dipinge)"""
    def __init__(s, img, o=(0, 0), da=""): s.img = img; s.o = tuple(o); s.da = da; s.toppe = []; s.ver = next(numero); s._giu = []

    def misura(s): return QRectF(*s.o, s.img.width(), s.img.height()) if not s.img.isNull() else QRectF()

    def piccola(s, k):
        """la copia giusta per disegnare a scala k: mai meno punti di quelli che servono"""
        n = 0
        while k < .5 and n < 9: k *= 2; n += 1
        g = s._giu
        while len(g) < n:
            i = g[-1] if g else s.img
            if min(i.width(), i.height()) < 4: break
            g.append(scala(i, i.width() / 2, i.height() / 2))
        n = min(n, len(g)); return g[n - 1] if n else s.img

    def metti(s, x, y, i):
        """scrive un rettangolo (coordinate del livello) e rifà solo quel pezzo delle copie piccole"""
        s.cresci(QRect(x, y, i.width(), i.height())); q = QPainter(s.img); q.setCompositionMode(M("Source")); q.drawImage(x - s.o[0], y - s.o[1], i); q.end()
        s.tocca(QRect(x - s.o[0], y - s.o[1], i.width(), i.height()))

    def tocca(s, r):
        s.ver = next(numero); su = s.img
        for g in s._giu:
            fx, fy = su.width() / g.width(), su.height() / g.height(); r = QRect(int(r.x() / fx) - 1, int(r.y() / fy) - 1, int(r.width() / fx) + 3, int(r.height() / fy) + 3).intersected(g.rect())
            q = QPainter(g); q.setCompositionMode(M("Source")); q.drawImage(r.topLeft(), scala(su.copy(QRectF(r.x() * fx, r.y() * fy, r.width() * fx, r.height() * fy).toAlignedRect()), r.width(), r.height())); q.end(); su = g

    def cresci(s, r):
        if s.img.isNull(): d = QRect()
        else:
            d = QRect(*s.o, s.img.width(), s.img.height())
            if d.contains(r): return
        x0, y0 = (v // 512 * 512 for v in (r.x(), r.y())); x1, y1 = (-(-v // 512) * 512 for v in (r.x() + r.width(), r.y() + r.height())); n = d.united(QRect(x0, y0, x1 - x0, y1 - y0))
        i = vuota(n.width(), n.height(), F if s.img.isNull() else s.img.format())
        if not s.img.isNull(): q = QPainter(i); q.setCompositionMode(M("Source")); q.drawImage(d.x() - n.x(), d.y() - n.y(), s.img); q.end()
        s.img = i; s.o = (n.x(), n.y()); s._giu = []; s.ver = next(numero)

    def pezzo(s, x, y, w, h):
        i = vuota(w, h); p = QPainter(i); p.drawImage(s.o[0] - x, s.o[1] - y, s.img); p.end(); return i


# ── scritte e segni ──
@functools.lru_cache(128)
def scritta(t, fam, px, peso, cor, all_):
    """(contorno delle lettere, larghezza, altezza) di un testo che parte da 0,0"""
    f = QFont(fam); f.setPixelSize(max(8, round(px))); f.setWeight(QFont.Weight(peso)); f.setItalic(cor); fm = QFontMetricsF(f); r = t.split("\n"); w = max(fm.horizontalAdvance(l) for l in r); p = QPainterPath(); y = fm.ascent()
    for l in r: p.addText((w - fm.horizontalAdvance(l)) * {"s": 0, "c": .5, "d": 1}.get(all_, 0), y, f, l); y += fm.height()
    return p, max(w, 4), fm.height() * len(r)


def scrivi(p, d):
    """una scritta con il filo chiaro o scuro intorno, che si legge su tutto"""
    c = QColor(d["c"]); w = d["px"] / 6; g = scritta(d["t"], d.get("fam", "Manrope"), d["px"], d.get("peso", 700), bool(d.get("cor")), d.get("all", "s"))[0]
    if d.get("bordo", True): p.strokePath(g, QPen(QColor(10, 18, 40, 150) if c.lightnessF() > .6 else QColor(255, 255, 255, 215), max(2, w * .9), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.fillPath(g, c)


def segno(p, m, quadri):
    """un segno, in punti della foto.  m: {k, c: colore, w: spessore, pts: [[x, y]…], t: testo} · quadri(rettangolo) dipinge i quadrettoni che nascondono"""
    c, w, a = QColor(m["c"]), float(m["w"]), [QPointF(float(x), float(y)) for x, y in m["pts"]]
    if not a: return
    b = a[-1]; box = QRectF(a[0], b).normalized(); k = m["k"]
    p.setPen(QPen(c, w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); p.setBrush(Qt.BrushStyle.NoBrush)
    if k in ("penna", "evidenzia"):
        g = QPainterPath(a[0])
        for q, r in zip(a, a[1:]): g.quadTo(q, (q + r) / 2)
        g.lineTo(b)
        if k == "evidenzia": p.save(); p.setCompositionMode(M("Multiply")); p.setPen(QPen(c.lighter(135), w * 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.RoundJoin)); p.drawPath(g); p.restore()
        else: p.drawPath(g)
    elif k == "riquadro": p.drawRoundedRect(box, w * 1.5, w * 1.5)
    elif k == "freccia":
        d = b - a[0]; n = math.hypot(d.x(), d.y())
        if n < 2: return
        u = d / n; h = min(max(w * 4.2, 12), n * .6); s = QPointF(-u.y(), u.x()); e = b - u * h
        p.drawLine(a[0], e); p.setBrush(c); p.drawPolygon(QPolygonF([b, e + s * h * .52, e - s * h * .52]))
    elif k == "testo": p.save(); p.translate(a[0]); scrivi(p, {"t": str(m.get("t", "")), "c": m["c"], "px": max(8, w * 6)}); p.restore()
    elif k == "nascondi": quadri(p, box)


def sfumatura(p, r, d):
    """riempie r di un colore pieno o di una sfumatura.  d: {forma: piena|dritta|tonda, a, b: punti, c1, c2: colori #AARRGGBB}"""
    if d["forma"] == "piena": p.fillRect(r, QColor(d["c1"])); return
    a, b = QPointF(*d["a"]), QPointF(*d["b"]); g = QLinearGradient(a, b) if d["forma"] == "dritta" else QRadialGradient(a, max(1, math.hypot(b.x() - a.x(), b.y() - a.y())))
    g.setColorAt(0, QColor(d["c1"])); g.setColorAt(1, QColor(d["c2"])); g.setInterpolationMode(g.InterpolationMode.ComponentInterpolation); p.fillRect(r, g)


class Motore:
    """disegna uno stato. Ricorda i pezzi che costano e non sono cambiati"""
    def __init__(s, pezze): s.pezze = pezze; s.vivo = False; s._neb = {}; s._qua = {}; s._sotto = None

    def firma(s, st, n): return tuple((l["v"],) + tuple(s.pezze[l[k]].ver for k in ("px", "masc") if l[k] in s.pezze) for l in st["livelli"][:n] if l["vis"])

    def _nebbia(s, st, i):
        """quanto è chiara la foto sotto il livello i, zona per zona e senza dettagli: dice a ombre e alte luci dove lavorare"""
        l = st["livelli"][i]; f = s.firma(st, i); c = s._neb.get(l["id"])
        if not c or (c[0] != f and not s.vivo):
            g = s.tela(st, QRectF(0, 0, st["W"], st["H"]), min(1, 256 / max(st["W"], st["H"])), fino=i).convertToFormat(RGB).convertToFormat(G8); g = sfoca(g, 5); c = s._neb[l["id"]] = (f, {n: tabella(g, t) for n, t in SOTTO.items()})
        return lambda n: c[1][n]

    def _quadri(s, st, i, tm):
        """quadrettoni grandi, e di ognuno resta solo il colore medio: sotto non si legge più niente"""
        def f(p, box):
            g = tm.mapRect(box).toAlignedRect().intersected(QRect(0, 0, st["W"], st["H"])); q = max(14, round(max(st["W"], st["H"]) / 90))
            if g.width() < 2 or g.height() < 2: return
            ch = (s.firma(st, i), g.getRect()); t = s._qua.get(ch)
            if t is None:
                if len(s._qua) > 40: s._qua.clear()
                t = s._qua[ch] = scala(s.tela(st, QRectF(g), min(1, 4 / q), fino=i), max(1, g.width() // q), max(1, g.height() // q))
            p.save(); z = QPainterPath(); z.addPolygon(tm.map(QPolygonF(box))); z.closeSubpath(); inv, si = tm.inverted(); p.setTransform(inv, True)
            if tm.m12() or tm.m21(): p.setClipPath(z)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False); p.setRenderHint(QPainter.RenderHint.Antialiasing, False); p.drawImage(QRectF(g), t, QRectF(t.rect())); p.restore()
        return f

    def _pezza(s, p, n, k):
        z = s.pezze.get(n)
        if not z or z.img.isNull(): return
        t = p.transform(); i = z.piccola(math.sqrt(abs(t.determinant()))); p.drawImage(z.misura(), i, QRectF(i.rect()))

    def _solo(s, p, st, i, l, k):
        """quello che c'è in un livello, sul pennello già messo nelle coordinate della tela"""
        t = l["tipo"]; p.setRenderHints(HINT, True)
        if t == "sfuma": p.setTransform(T(l["m"]), True); inv, _ = T(l["m"]).inverted(); sfumatura(p, inv.mapRect(QRectF(0, 0, st["W"], st["H"])), l["sfuma"]); return
        p.setTransform(T(l["m"]), True)
        if t in ("foto", "pennello"):
            if p.transform().m12() == 0 and p.transform().m11() >= 3: p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)      # da vicino si vedono i punti
            s._pezza(p, l["px"], k)
        elif t == "testo": scrivi(p, l["testo"])
        elif t == "segni":
            qu = s._quadri(st, i, T(l["m"]))
            for m in sorted(l["segni"], key=lambda m: m["k"] != "nascondi"): segno(p, m, qu)      # prima quello che si nasconde: si può scrivere sopra ai quadrettoni

    def maschera(s, l, area, k, w, h):
        i = vuota(w, h); p = QPainter(i); p.setRenderHints(HINT); p.scale(k, k); p.translate(-area.topLeft()); p.setTransform(T(l["mm"]), True); s._pezza(p, l["masc"], k); p.end(); return i

    def tela(s, st, area, k, fino=None, solo=None, ricorda=None):
        """il rettangolo area della tela, a scala k.  fino: solo i livelli sotto a quello · solo: un livello e basta · ricorda: tieni da parte quello che sta sotto a questo livello"""
        ll = st["livelli"]; ii = [solo] if solo is not None else range(len(ll) if fino is None else fino); w, h = max(1, round(area.width() * k)), max(1, round(area.height() * k))
        if any(ll[i]["vis"] and ll[i]["reg"].get("nitidezza") for i in ii if ll[i]["tipo"] == "regola") and not getattr(s, "_orlo", False):      # la nitidezza guarda i punti vicini: un orlo in più, poi si taglia
            m = 2 + round(k); x, y = min(m, int(area.x() * k)), min(m, int(area.y() * k)); d, g = min(m, int((st["W"] - area.right()) * k)), min(m, int((st["H"] - area.bottom()) * k)); s._orlo = True
            try: o = s.tela(st, area.adjusted(-x / k, -y / k, max(0, d) / k, max(0, g) / k), k, fino, solo, ricorda)
            finally: s._orlo = False
            return o.copy(x, y, w, h)
        c = None; da = 0
        if ricorda is not None:
            ch = (s.firma(st, ricorda), area.getRect(), k)
            if s._sotto and s._sotto[0] == ch: c = s._sotto[1].copy(); da = ricorda
        if c is None: c = vuota(w, h)
        for i in ii:
            if i < da: continue
            if i == ricorda and da == 0: s._sotto = (ch, c.copy())
            l = ll[i]
            if not l["vis"] and solo is None: continue
            masc = l["masc"] in s.pezze and l["mon"]; op = l["op"]; fus = FUSIONI[l["fus"]]; reg = l["tipo"] == "regola"; seg = l["tipo"] == "segni"
            if reg and neutra(l["reg"]): continue
            if not (reg or masc or (seg and (op < 1 or fus != "SourceOver")) or (l["tipo"] == "testo" and op < 1)):
                p = QPainter(c); p.setOpacity(op); p.setCompositionMode(M(fus)); p.scale(k, k); p.translate(-area.topLeft()); s._solo(p, st, i, l, k); p.end(); continue
            if reg:
                n = s._nebbia(st, i) if l["reg"].get("ombre") or l["reg"].get("alteluci") else None
                t = regola(c, l["reg"], k, n, QRectF(-area.x() * k, -area.y() * k, st["W"] * k, st["H"] * k))
                if not masc and op == 1 and fus == "SourceOver": c = t; continue
            else: t = c.copy() if seg else vuota(w, h); p = QPainter(t); p.scale(k, k); p.translate(-area.topLeft()); s._solo(p, st, i, l, k); p.end()      # i segni guardano quello che hanno sotto (evidenziatore, quadrettoni)
            if masc: dipingi(t, "DestinationIn", s.maschera(l, area, k, w, h))
            dipingi(c, fus, t, op=op)
        return c

    def intera(s, st, area, k=1.0, avviso=None):
        """tutta l'immagine a piena misura, una fascia alla volta: poca memoria e l'app resta sveglia"""
        w, h = max(1, round(area.width() * k)), max(1, round(area.height() * k)); o = QImage(w, h, F); o.fill(0); f = max(32, 1_000_000 // w); p = QPainter(o); p.setCompositionMode(M("Source"))
        for y in range(0, h, f):
            n = min(f, h - y); p.drawImage(0, y, s.tela(st, QRectF(area.x(), area.y() + y / k, w / k, n / k), k))
            if avviso: avviso((y + n) / h)
        p.end(); o.setColorSpace(QColorSpace(QColorSpace.NamedColorSpace.SRgb)); return o


# ── selezioni ──
def simili(i, c, t):
    """0xFF dove il colore somiglia a c, 0 altrove"""
    i = i.convertToFormat(RGB); b = bytes(i.constBits()); v = None          # l'immagine deve avere un nome: se sparisce, i suoi byte non valgono più
    for n, x in enumerate((c.blue(), c.green(), c.red())):
        q = int.from_bytes(b[n::4].translate(bytes(255 if abs(k - x) <= t else 0 for k in range(256))), "little"); v = q if v is None else v & q
    return v.to_bytes(i.width() * i.height(), "little")


def attaccati(b, w, h, x, y):
    """di quei punti, solo quelli che toccano x, y: a strisce, riga per riga"""
    o = bytearray(w * h); righe = {}
    def riga(y):
        if y not in righe: r = [m.span() for m in re.finditer(b"\xff+", b[y * w:y * w + w])]; righe[y] = ([a for a, _ in r], r, bytearray(len(r)))
        return righe[y]
    def tocca(y, a, z):
        ini, r, v = riga(y); n = max(0, bisect_left(ini, a) - 1)
        while n < len(r) and r[n][0] < z:
            if r[n][1] > a and not v[n]: v[n] = 1; o[y * w + r[n][0]:y * w + r[n][1]] = b"\xff" * (r[n][1] - r[n][0]); da.append((y, *r[n]))
            n += 1
    da = []; tocca(y, x, x + 1)
    while da:
        y, a, z = da.pop()
        if y: tocca(y - 1, max(0, a - 1), z + 1)
        if y < h - 1: tocca(y + 1, max(0, a - 1), z + 1)
    return bytes(o)


def bacchetta(mo, st, x, y, toll, vicini):
    """la maschera (Alpha8, grande come la tela) dei punti dal colore simile a quello in x, y. Che cosa è attaccato si decide in piccolo, i bordi in grande"""
    W, H = st["W"], st["H"]; k = min(1, math.sqrt(900_000 / (W * H))); tutto = QRectF(0, 0, W, H); s = mo.tela(st, tutto, k); a, b = min(s.width() - 1, int(x * k)), min(s.height() - 1, int(y * k)); q = scala(s.copy(a - 1, b - 1, 3, 3), 1, 1).pixelColor(0, 0) if 0 < a < s.width() - 1 and 0 < b < s.height() - 1 else s.pixelColor(a, b)
    if vicini:
        v = bytearray(simili(s, q, toll)); v[b * s.width() + a] = 255; m = da_bytes(attaccati(bytes(v), s.width(), s.height(), a, b), s.width(), s.height())
        if k == 1: return sfoca(m, .6)
        m = m.convertToFormat(F); p = QPainter(m); z = m.copy()
        for d in (1, 2): [p.drawImage(dx * d, dy * d, z) for dx, dy in GIRO]
        p.end(); m = scala(m, W, H)
    k = min(1, math.sqrt(8_000_000 / (W * H))); w, h = round(W * k), round(H * k); o = vuota(w, h, A8); p = QPainter(o); f = max(32, 1_500_000 // w)      # le foto enormi a otto milioni di punti: il bordo cambia di mezzo punto, il tempo di quattro volte
    for r in range(0, h, f): n = min(f, h - r); p.drawImage(0, r, da_bytes(simili(mo.tela(st, QRectF(0, r / k, w / k, n / k), k), q, toll), w, n))
    p.end(); o = sfoca(o, .6); o = scala(o, W, H).convertToFormat(A8) if k < 1 else o; return dipingi(o, "DestinationIn", m) if vicini else o


def riquadro_pieno(a):
    """il rettangolo più piccolo che contiene la parte non vuota di una maschera"""
    w, h = a.width(), a.height(); k = max(1, max(w, h) // 512); g = scala(a, -(-w // k), -(-h // k)).convertToFormat(A8) if k > 1 else a; b = bytes_di(g); gw, gh = g.width(), g.height(); zero = bytes(gw)
    r = [y for y in range(gh) if b[y * gw:y * gw + gw] != zero]
    if not r: return QRect()
    c = [x for x in range(gw) if any(b[x::gw])]; fx, fy = w / gw, h / gh
    return QRectF((c[0] - 1) * fx, (r[0] - 1) * fy, (c[-1] - c[0] + 3) * fx, (r[-1] - r[0] + 3) * fy).toAlignedRect().intersected(a.rect())


# ── leggere e scrivere i file ──
def _webp():
    for n in ("libwebp.so.7", "libwebp.dylib"):
        try: return ctypes.CDLL(n)
        except OSError: pass


def leggi(p):
    """la foto dritta, in sRGB.  → (immagine | None, che cosa non va)"""
    QImageReader.setAllocationLimit(1024); r = QImageReader(p); r.setAutoTransform(True); r.setDecideFormatFromContent(True); z = r.size()
    if z.isValid() and z.width() * z.height() > PUNTI_MAX: return None, "grande"
    i = r.read()
    if i.isNull() and (l := _webp()):
        try:
            with open(p, "rb") as f: b = f.read(200_000_001)
            w, h = ctypes.c_int(), ctypes.c_int()
            if b[8:12] == b"WEBP" and l.WebPGetInfo(b, ctypes.c_size_t(len(b)), ctypes.byref(w), ctypes.byref(h)):
                if w.value * h.value > PUNTI_MAX: return None, "grande"
                l.WebPDecodeBGRA.restype = ctypes.c_void_p; q = l.WebPDecodeBGRA(b, ctypes.c_size_t(len(b)), ctypes.byref(w), ctypes.byref(h))
                if q: i = QImage(ctypes.string_at(q, w.value * h.value * 4), w.value, h.value, w.value * 4, QImage.Format.Format_ARGB32).copy(); l.WebPFree(ctypes.c_void_p(q))
        except OSError: pass
    if i.isNull(): return None, "rotta"
    if i.width() * i.height() > PUNTI_MAX: return None, "grande"
    c = i.colorSpace(); s = QColorSpace(QColorSpace.NamedColorSpace.SRgb)
    if c.isValid() and c != s: i.convertToColorSpace(s)
    i = i.convertToFormat(F); i.setDevicePixelRatio(1); return i, ""


def scrivi_file(i, p, tipo, q):
    """salva in png, jpg o webp.  → riuscito"""
    if tipo == "jpg":          # niente trasparenza: sotto ci va il bianco
        b = QImage(i.size(), RGB); b.fill(0xFFFFFFFF); b.setColorSpace(i.colorSpace()); return dipingi(b, "SourceOver", i).save(p, "JPG", q)
    if tipo == "png": return i.save(p, "PNG", 70)
    if b"webp" in [bytes(x) for x in QImageWriter.supportedImageFormats()]: return i.save(p, "WEBP", q)
    l = _webp()
    if not l or max(i.width(), i.height()) > 16383: return False
    a = i.convertToFormat(QImage.Format.Format_ARGB32); o = ctypes.c_void_p(); b = bytes(a.constBits()); l.WebPEncodeBGRA.restype = ctypes.c_size_t
    n = l.WebPEncodeBGRA(b, a.width(), a.height(), a.bytesPerLine(), ctypes.c_float(q), ctypes.byref(o))
    if not n: return False
    try:
        with open(p, "wb") as f: f.write(ctypes.string_at(o, n))
        return True
    except OSError: return False
    finally: l.WebPFree(o)


def pulito(d, pezze):
    """uno stato letto da un file: si tiene solo quello che si conosce, coi numeri nei limiti. Se non torna, ValueError"""
    def n(x, a=-1e6, b=1e6):
        x = float(x)
        if not math.isfinite(x): raise ValueError
        return min(b, max(a, x))
    def t(x, k=200): return str(x)[:k]
    def pt(x): return [n(x[0]), n(x[1])]
    def mat(x): x = [n(v) for v in x]; return x if len(x) == 6 and abs(x[0] * x[3] - x[1] * x[2]) > 1e-9 else UNO
    def col(x): c = QColor(t(x, 9)); return c.name(QColor.NameFormat.HexArgb) if c.isValid() else "#FF000000"
    def cur(x): return {k: [[n(a, 0, 1), n(b, 0, 1)] for a, b in v[:16]] for k, v in x.items() if k in "trgb" and v}
    W, H = int(n(d["W"], 1, 1e12)), int(n(d["H"], 1, 1e12)); liv = []
    if W * H > PUNTI_MAX * 1.3 or max(W, H) > 60000: raise ValueError
    for l in d["livelli"][:200]:
        if l["tipo"] not in ("foto", "pennello", "testo", "segni", "sfuma", "regola"): continue
        r = l.get("reg") or {}; x = l.get("testo") or {}; s = l.get("sfuma") or {}
        if l["tipo"] in ("foto", "pennello") and l.get("px") not in pezze: raise ValueError
        liv.append(livello(l["tipo"], t(l["nome"]), id=int(n(l["id"], 0)), vis=bool(l["vis"]), blocca=bool(l["blocca"]), op=n(l["op"], 0, 1), fus=l["fus"] if l["fus"] in FUSIONI else "normale", m=mat(l["m"]), mm=mat(l["mm"]), mon=bool(l["mon"]), px=l.get("px"), masc=l["masc"] if l.get("masc") in pezze else None,
            reg=dict({k: n(r[k], -100, 100) for k in CURSORI if r.get(k)}, **({"bn": True} if r.get("bn") else {}), **({"curve": c} if (c := cur(r.get("curve") or {})) else {})),
            testo=dict(t=t(x["t"], 20000), c=col(x["c"]), px=n(x["px"], 8, 5000), fam=t(x.get("fam", "Manrope"), 60), peso=int(n(x.get("peso", 700), 100, 900)), cor=bool(x.get("cor")), all=t(x.get("all", "s"), 1), bordo=bool(x.get("bordo", True))) if l["tipo"] == "testo" else {},
            sfuma=dict(forma=s["forma"] if s["forma"] in ("piena", "dritta", "tonda") else "piena", a=pt(s.get("a", [0, 0])), b=pt(s.get("b", [0, 0])), c1=col(s["c1"]), c2=col(s.get("c2", "#00000000"))) if l["tipo"] == "sfuma" else {},
            segni=segni_puliti(l.get("segni") or [])))
    if not liv: raise ValueError
    g = d.get("taglio"); g = [int(n(v)) for v in g] if g and len(g) == 4 else None
    if g and (g[2] < 1 or g[3] < 1 or not QRect(0, 0, W, H).contains(QRect(*g))): g = None
    return {"W": W, "H": H, "taglio": g, "ang": n(d.get("ang", 0), -45, 45), "tauto": bool(d.get("tauto")), "livelli": liv, "att": int(n(d.get("att", 0))), "sel": None}


def segni_puliti(v):
    o = []
    for m in v[:5000]:
        if m["k"] in ("penna", "evidenzia", "riquadro", "freccia", "testo", "nascondi", "ritaglia"):
            p = [[float(a), float(b)] for a, b in m["pts"][:20000]]
            if p and all(math.isfinite(x) and abs(x) < 1e6 for q in p for x in q): o.append({"k": m["k"], "c": str(m["c"])[:9], "w": min(5000., max(.1, float(m["w"]))), "pts": p, "t": str(m.get("t", ""))[:20000]})
    return o
