"""Il compositore di Impagina: dispone il testo nei riquadri collegati, disegna le pagine e fa i PDF.
Lo stesso codice fa lo schermo, le miniature e la stampa. Misure del documento in millimetri; qui dentro si conta in
decimi di punto (720 per pollice), così un'unità è proprio un puntino del PDF."""
import bisect, json, math, os, re
from PySide6.QtCore import QMarginsF, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetricsF, QImage, QImageReader, QPageSize, QPainter, QPainterPath, QPdfWriter, QPen, QPolygonF, QTextCharFormat,
                           QTextLayout, QTextOption, QTransform)
U = 720 / 25.4
AL = {"s": Qt.AlignmentFlag.AlignLeft, "c": Qt.AlignmentFlag.AlignHCenter, "d": Qt.AlignmentFlag.AlignRight, "g": Qt.AlignmentFlag.AlignJustify}
BASE = {"f": "Manrope", "t": 11.0, "p": 400, "i": False, "u": False, "h": 135, "al": "s", "c": "#131A26", "pr": 0.0, "do": 0.0, "ri": 0.0, "sp": 0.0, "cap": 0, "sil": False, "mai": False, "gu": False}
CAR = ("f", "t", "p", "i", "u", "c")                 # quello che può cambiare a metà di una riga; il resto è del paragrafo
PIX = 60e6                                           # oltre, una foto non si apre: è un file sbagliato o fatto apposta


def meta(t):
    """le posizioni di Qt contano le faccine per due: qui il testo è già diviso così"""
    return t if not t or max(t) < "\U00010000" else "".join(c if c < "\U00010000" else chr(0xD800 + (ord(c) - 0x10000 >> 10)) + chr(0xDC00 + (ord(c) - 0x10000 & 0x3FF)) for c in t)


# ── sillabe ── le regole dell'italiano e dello spagnolo stanno in poche righe; per le altre lingue servirebbero i vocabolari
VOC = set("aeiouàèéìíòóùúüAEIOUÀÈÉÌÍÒÓÙÚÜ"); SILLABE = ("it", "es"); LETT = re.compile(r"[^\W\d_]{5,}")
def sillabe(w, lin="it"):
    """dove si può andare a capo dentro una parola"""
    if w.isupper(): return []
    l = w.lower(); vo = [c in VOC and not (c == "u" and i and l[i - 1] == "q") for i, c in enumerate(l)]; out = []; i = 0; n = len(l)
    while i < n:
        if vo[i]: i += 1; continue
        j = i
        while j < n and not vo[j]: j += 1
        if i > 0 and j < n:
            k = l[i:j].rstrip("u") if l[i:j].endswith("qu") else l[i:j]
            if len(k) == 1: t = i
            else:
                a, b = k[0], k[1]; insieme = (a == "s" and a != b and lin == "it") or (b in "lr" and a in "bcdfgptv") or a + b in ("gn", "gl", "ch", "gh", "sc") or lin == "es" and a + b in ("ll", "rr", "ch")
                t = i if insieme and not (lin == "es" and a + b == "sc") else i + 1
                if lin == "es" and len(k) > 2 and k[1] == "s": t = i + 2
            if t >= 2 and n - t >= 3: out.append(t)
        i = j
    return out


def ombra(t, a, lin):
    """→ testo da comporre, con i trattini possibili, e per ogni posizione vera quella nel testo composto"""
    if a["mai"]: t = "".join(c.upper() if len(c.upper()) == 1 else c for c in t)
    if not a["sil"] or lin not in SILLABE: return t, None
    tagli = sorted({m.start() + k for m in LETT.finditer(t) for k in sillabe(m[0], lin)})
    if not tagli: return t, None
    out, m, q = [], [], 0
    for x in tagli: out += [t[q:x], "\u00AD"]; q = x
    out.append(t[q:]); n = 0
    for i in range(len(t) + 1):
        while n < len(tagli) and tagli[n] < i: n += 1
        m.append(i + n)
    return "".join(out), m


def carattere(a):
    f = QFont(); f.setFamilies([a["f"], "Noto Sans", "Noto Color Emoji"]); f.setPixelSize(max(1, round(a["t"] * 10))); f.setWeight(QFont.Weight(int(max(100, min(900, a["p"]))) // 100 * 100)); f.setItalic(bool(a["i"])); f.setUnderline(bool(a["u"]))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if a["sp"]: f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + a["sp"])
    return f


def colore(d, c):
    if c and c[0] != "#": c = next((x["c"] for x in d["colori"] if x["id"] == c), "#131A26")
    return QColor(c) if c else QColor(0, 0, 0, 0)


def stile(d, p):
    """tutto quello che vale per un paragrafo: le basi, il suo stile, i suoi ritocchi"""
    s = next((x for x in d["stili"] if x["id"] == p.get("s")), None); return {**BASE, **(s or {}), **p.get("o", {})}


# ── forme ──
def sagoma(o, w, h, m=0.0):
    k = o.get("forma") or o["k"]; pa = QPainterPath(); r = QRectF(-m, -m, w + 2 * m, h + 2 * m)
    if k == "cerchio": pa.addEllipse(r)
    elif k == "triangolo": pa.addPolygon(QPolygonF([QPointF(w / 2, -m), QPointF(w + m, h + m), QPointF(-m, h + m), QPointF(w / 2, -m)]))
    elif k == "stella":
        n = int(o.get("punte", 5)); q = o.get("dentro", 45) / 100; pt = [QPointF(w / 2 + math.cos(-math.pi / 2 + math.pi * i / n) * (w / 2 + m) * (1 if i % 2 == 0 else q), h / 2 + math.sin(-math.pi / 2 + math.pi * i / n) * (h / 2 + m) * (1 if i % 2 == 0 else q)) for i in range(2 * n)]; pa.addPolygon(QPolygonF(pt + pt[:1]))
    else:
        g = min(o.get("rag", 0) * U + (m if o.get("rag") else 0), r.width() / 2, r.height() / 2); pa.addRoundedRect(r, g, g) if g > 0 else pa.addRect(r)
    return pa


def giro(o):
    """dal riquadro alla pagina"""
    t = QTransform(); w, h = o["w"] * U, o["h"] * U; t.translate(o["x"] * U + w / 2, o["y"] * U + h / 2); t.rotate(o.get("rot", 0)); t.translate(-w / 2, -h / 2); return t


def taglia(pol, y0, y1):
    """quanto occupa un ostacolo (una forma chiusa) fra due altezze: (sinistra, destra)"""
    xs = []; n = len(pol)
    for i in range(n):
        (ax, ay), (bx, by) = pol[i], pol[(i + 1) % n]
        if y0 <= ay <= y1: xs.append(ax)
        if ay != by:
            for y in (y0, y1):
                if min(ay, by) <= y <= max(ay, by): xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
    return (min(xs), max(xs)) if xs else None


class Riga:
    __slots__ = ("q", "x", "y", "w", "h", "b", "l", "lay", "par", "da", "m", "co", "cap", "gu", "ult")
    def fino(s): return min(s.l.textStart() + s.l.textLength(), len(s.lay.text()))
    def a(s, k): return s.l.cursorToX(max(0, min(k, s.fino())))[0]


class Flusso:
    """una storia composta: le righe riquadro per riquadro e dove il testo non ci sta più (resto = None se ci sta tutto)"""
    def __init__(s): s.righe = []; s.resto = None; s.inizi = []; s.fine = 0

    def di(s, q): return [r for r in s.righe if r.q == q]

    def cerca(s, pos):
        i = max(0, bisect.bisect_right(s.inizi, pos) - 1); L = [r for r in s.righe if r.par == i]
        if not L: return None, 0
        o = min(pos, s.fine) - s.inizi[i]; buona = L[0]              # la casella del QML può essere avanti di una lettera
        if L[0].m: o = min(o, len(L[0].m) - 1)
        for r in L:
            if r.cap is not None: 
                if o == 0: return r, None
                continue
            if r.l.textStart() <= (r.m[o] if r.m else o) - r.co or buona.cap is not None: buona = r
        r = buona; return r, (r.m[o] if r.m else o) - r.co

    def cursore(s, pos):
        """→ (riquadro, x, y, altezza) nelle unità del riquadro, o None se è nel testo che avanza"""
        if s.resto is not None and pos > s.resto: return None
        r, k = s.cerca(pos)
        if r is None: return None
        if k is None: return r.q, r.x, r.y, r.h
        return r.q, r.x + r.a(k), r.y, r.h

    def tocca(s, q, x, y):
        """un punto del riquadro → la posizione nella storia"""
        L = [r for r in s.righe if r.q == q and r.cap is None]
        if not L: return s.fine if not s.righe else (s.resto if s.resto is not None else s.fine)
        r = min(L, key=lambda r: (max(r.x - x, 0, x - r.x - r.w) * 3 + max(r.y - y, 0, y - r.y - r.h)))
        k = r.l.xToCursor(x - r.x) + r.co; return s.vera(r, k)

    def vera(s, r, k): return s.inizi[r.par] + (bisect.bisect_left(r.m, k) if r.m else k)

    def estremi(s, r):
        """le posizioni vere fra cui sta una riga"""
        a = r.l.textStart() + r.co; b = r.fino() + r.co; return s.vera(r, a), s.vera(r, b)


def componi(d, st, quadri, pagina=None):
    """st = la storia; quadri = [(riquadro, [ostacoli: forme nelle unità del riquadro])]; pagina = (numero, quante) per i segnaposto della pagina mastro"""
    F = Flusso(); t = st["t"]; pp = st["p"]; runs = st.get("r", []); lin = d.get("lin", "it")
    if pagina: t, pp, runs = numera(t, pp, runs, *pagina)
    posti = []                                                    # le colonne in fila: (riquadro, x, y, larghezza, fondo)
    for q, (o, _) in enumerate(quadri):
        w, h, pad, n, g = o["w"] * U, o["h"] * U, o.get("pad", 0) * U, max(1, int(o.get("col", 1))), o.get("gut", 5) * U; lw = (w - 2 * pad - (n - 1) * g) / n
        if lw > 20: posti += [(q, pad + i * (lw + g), pad, lw, h - pad) for i in range(n)]
    c = 0; y = posti[0][2] if posti else 0; pos = 0; primo = True; L = t.split("\n"); F.fine = len(t)
    for i, par in enumerate(L):
        F.inizi.append(pos)
        if F.resto is not None: pos += len(par) + 1; continue
        a = stile(d, pp[i] if i < len(pp) else {}); f = carattere(a); lh = a["t"] * 10 * a["h"] / 100; y += 0 if primo else a["pr"] * 10
        mie = [(max(x, pos) - pos, min(z, pos + len(par)) - pos, k) for x, z, k in runs if x < pos + len(par) and z > pos]
        cap = int(a["cap"]) if len(par) > 1 and par[0].strip() else 0; cc = 1 if cap > 1 else 0
        s, m = ombra(par, a, lin); co = cc; txt = s[cc:]; larg = 0
        lay = QTextLayout(txt, f); op = QTextOption(); op.setAlignment(AL.get(a["al"], AL["s"])); op.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere); op.setUseDesignMetrics(True)
        if "\t" in txt and c < len(posti): op.setTabs([QTextOption.Tab(posti[c][3] - 1 - a["ri"] * U, QTextOption.TabType.RightTab)])
        lay.setTextOption(op); fm = []; grandi = []
        for x, z, k in mie:
            x, z = (m[x], m[z]) if m else (x, z); x, z = max(0, x - co), z - co
            if z <= x: continue
            r = QTextLayout.FormatRange(); r.start, r.length = x, z - x; q = QTextCharFormat(); b = {**a, **k}
            q.setFont(carattere(b)); q.setForeground(QBrush(colore(d, b["c"]))); r.format = q; fm.append(r)
            if b["t"] > a["t"]: grandi.append((x, z, b["t"]))
        if fm: lay.setFormats(fm)
        lay.beginLayout(); nr = 0; finito = False; capy = None
        if cc:
            fc = carattere(a); r1 = QFontMetricsF(fc).capHeight() / fc.pixelSize(); k = mie[0][2] if mie and mie[0][0] == 0 else {}
            fc = carattere({**a, **{x: v for x, v in k.items() if x != "t"}}); fc.setPixelSize(max(1, round(((cap - 1) * lh + r1 * a["t"] * 10) / max(.3, QFontMetricsF(fc).capHeight() / fc.pixelSize())))); larg = QFontMetricsF(fc).horizontalAdvance(s[0]) + a["t"] * 1.6
        while not finito:
            # il primo posto libero: sotto, oppure nella colonna o nel riquadro dopo
            while True:
                if c >= len(posti): segs = None; break
                q, x0, _, lw, giu = posti[c]
                if y + lh * .92 > giu:
                    c += 1; y = posti[c][2] if c < len(posti) else 0; primo = True; continue
                segs = [(x0, x0 + lw)]
                for pol in quadri[q][1]:
                    k = taglia(pol, y + lh * .12, y + lh * .92)
                    if k: segs = [z for e0, e1 in segs for z in ((e0, min(e1, k[0])), (max(e0, k[1]), e1)) if z[1] - z[0] > 0]
                if len(segs) != 1 or segs[0][1] - segs[0][0] < lw - 1: segs = [z for z in segs if z[1] - z[0] >= min(lw * .5, max(a["t"] * 70, 110))]
                if segs: break
                y += max(4, lh / 6)
            if segs is None: F.resto = pos + (vera_(m, lay_fine(lay) + co) if nr else 0); break
            alta = lh
            for j, (e0, e1) in enumerate(segs):
                e0 += (a["ri"] * U if nr == 0 and j == 0 and not cc else 0) + (larg if cc and nr < cap and j == 0 else 0)
                if e1 - e0 < 20: continue
                l = lay.createLine()
                if not l.isValid(): finito = True; break
                l.setLineWidth(e1 - e0); r = Riga(); r.q, r.x, r.y, r.w, r.h, r.l, r.lay, r.par, r.da, r.m, r.co, r.cap, r.gu, r.ult = q, e0, y, e1 - e0, lh, l, lay, i, pos, m, co, None, None, False
                g = max((z for x, w_, z in grandi if x < l.textStart() + l.textLength() and w_ > l.textStart()), default=0)
                if g: r.h = g * 10 * a["h"] / 100; alta = max(alta, r.h)
                r.b = r.y + r.h * .5 + (g or a["t"]) * 3.4 - l.ascent()
                if a["gu"] and "\t" in (z := txt[l.textStart():l.textStart() + l.textLength()]): k = l.textStart() + z.index("\t"); r.gu = (l.cursorToX(k)[0], l.cursorToX(k + 1)[0], a)
                F.righe.append(r)
                if cc and nr == 0 and j == 0:
                    z = Riga(); z.q, z.x, z.y, z.w, z.h, z.b, z.l, z.lay, z.par, z.da, z.m, z.co, z.cap, z.gu, z.ult = q, e0 - larg, y, larg, lh * cap, y + (cap - 1) * lh + lh * .5 + a["t"] * 3.4, None, None, i, pos, m, 0, (fc, s[0], colore(d, {**a, **(mie[0][2] if mie and mie[0][0] == 0 else {})}["c"])), None, False; F.righe.append(z)
                if l.textStart() + l.textLength() >= len(txt): finito = True; break
            y += alta; nr += 1; primo = False
        lay.endLayout()
        if cc and F.resto is None and nr < cap: y += (cap - nr) * lh
        y += a["do"] * 10; pos += len(par) + 1
    # in mezzo o in fondo al riquadro
    for q, (o, _) in enumerate(quadri):
        if o.get("va", "a") == "a": continue
        R = F.di(q)
        if R:
            avanza = (o["h"] - o.get("pad", 0)) * U - max(r.y + r.h for r in R)
            if avanza > 0:
                for r in R: r.y += avanza * (.5 if o["va"] == "c" else 1); r.b += avanza * (.5 if o["va"] == "c" else 1)
    return F


def lay_fine(lay): n = lay.lineCount(); return lay.lineAt(n - 1).textStart() + lay.lineAt(n - 1).textLength() if n else 0
def vera_(m, k): return bisect.bisect_left(m, k) if m else k


def numera(t, pp, runs, n, tot):
    """{n} e {tot} diventano numeri: si spostano anche i pezzi colorati"""
    out, q, sp = "", 0, []
    for x in re.finditer(r"\{(n|tot)\}", t): v = str(n if x[1] == "n" else tot); out += t[q:x.start()] + v; q = x.end(); sp.append((x.end(), len(v) - len(x[0])))
    if not sp: return t, pp, runs
    f = lambda i: i + sum(k for e, k in sp if e <= i); return out + t[q:], pp, [[f(a), f(b), k] for a, b, k in runs]


def scrivi_righe(p, d, st, F, q, sel=None, tinta=None):
    if sel:
        for r in F.di(q):
            if r.cap is not None: continue
            a, b = F.estremi(r); x, z = max(a, sel[0]), min(b, sel[1])
            if x < z or (sel[0] <= a < sel[1]):
                o = lambda i: (r.m[i - F.inizi[r.par]] if r.m else i - F.inizi[r.par]) - r.co
                x0 = r.a(o(max(x, F.inizi[r.par] + r.co))); x1 = r.a(o(max(z, F.inizi[r.par] + r.co))); p.fillRect(QRectF(r.x + min(x0, x1), r.y, max(abs(x1 - x0), 12), r.h), tinta)
    for r in F.di(q):
        if r.cap is not None: p.setFont(r.cap[0]); p.setPen(r.cap[2]); p.drawText(QPointF(r.x, r.b), r.cap[1]); continue
        a = stile(d, st["p"][r.par] if r.par < len(st["p"]) else {}); p.setPen(colore(d, a["c"])); r.l.draw(p, QPointF(r.x, r.b))
        if r.gu:
            x0, x1, a = r.gu; b = r.b + r.l.ascent(); k = a["t"] * 4.2; x = math.ceil((r.x + x0 + k * .7) / k) * k; p.setBrush(colore(d, a["c"])); p.setPen(Qt.PenStyle.NoPen)
            while x < r.x + x1 - k * .7: p.drawEllipse(QPointF(x, b - a["t"] * .4), a["t"] * .42, a["t"] * .42); x += k
            p.setBrush(Qt.BrushStyle.NoBrush)


# ── foto ──
class Foto:
    """le immagini del documento: prende il file dalla cartella di lavoro e lo tiene già pronto alla misura che serve"""
    def __init__(s, cartella, lato=0): s.d, s.lato, s.c = cartella, lato, {}
    def percorso(s, n): return os.path.join(s.d, os.path.basename(n))
    def prendi(s, n):
        if n not in s.c:
            if not s.lato and len(s.c) > 3: s.c.pop(next(iter(s.c)))      # a piena misura se ne tengono poche: in stampa le pagine passano una volta sola
            s.c[n] = apri_foto(s.percorso(n), s.lato)
        return s.c[n]


def apri_foto(p, lato=0):
    r = QImageReader(p); r.setAutoTransform(True); r.setDecideFormatFromContent(True); z = r.size()
    if not z.isValid() or z.width() * z.height() > PIX or z.isEmpty(): return QImage()
    if bytes(r.format()).startswith(b"svg"): k = 2400 / max(z.width(), z.height()); r.setScaledSize((QSizeF(z) * k).toSize())
    elif lato and max(z.width(), z.height()) > lato: r.setScaledSize((QSizeF(z) * (lato / max(z.width(), z.height()))).toSize())
    return r.read()


def posa(o, iw, ih):
    """dove sta la foto dentro il suo riquadro (unità): riempie o ci sta tutta, ingrandita di z e spostata di px, py (da -1 a 1)"""
    w, h = o["w"] * U, o["h"] * U; k = (min if o.get("ad") == "dentro" else max)(w / iw, h / ih) * o.get("z", 1); a, b = iw * k, ih * k
    return QRectF((w - a) / 2 * (1 + o.get("px", 0)), (h - b) / 2 * (1 + o.get("py", 0)), a, b), k


# ── pagine ──
def catena(d, sid): return d["storie"][sid]["c"]
def coppia(d, i):
    """la pagina accanto (nei documenti ad ante affiancate la prima sta da sola a destra)"""
    if not d.get("fronte") or i == 0: return None
    j = i + 1 if i % 2 else i - 1; return j if j < len(d["pagine"]) else None
def sinistra(d, i): return bool(d.get("fronte")) and i % 2 == 1


def specchio(d, o):
    """la pagina mastro si scrive per la pagina destra: sulla sinistra è allo specchio"""
    o = dict(o); o["x"] = d["w"] - o["x"] - o["w"]; o["rot"] = -o.get("rot", 0); return o


class Compositore:
    """tiene le storie già composte e le rifà solo se è cambiato qualcosa che le tocca"""
    def __init__(s, d, foto): s.d, s.foto, s.c = d, foto, {}; s.indice()

    def indice(s):
        s.dove = {}
        for i, pg in enumerate(s.d["pagine"]):
            for o in pg["og"]: s.dove[o["id"]] = (i, o)
        for o in s.d["mastro"]: s.dove[o["id"]] = (-1, o)

    def nuovo(s, d): s.d = d; s.indice()

    def di_mastro(s, i):
        if not s.d["pagine"][i].get("m", True): return []
        return [specchio(s.d, o) for o in s.d["mastro"]] if sinistra(s.d, i) else s.d["mastro"]

    def ostacoli(s, o, i, mastro=False):
        """gli oggetti a cui il testo di o gira intorno. Una scritta che sta sopra, tutta dentro a una forma, è la sua didascalia: resta dov'è"""
        P = s.d["pagine"][i]["og"] if i >= 0 else []; L = s.d["mastro"] if i < 0 else P if mastro else s.di_mastro(i) + P; out = []; inv = None; visto = False; sc = lambda z: giro(z).mapRect(QRectF(0, 0, z["w"] * U, z["h"] * U))
        for x in L:
            if x["id"] == o["id"]: visto = True; continue
            if x.get("gira") is None or not visto and sc(x).contains(sc(o)): continue
            if inv is None: inv = giro(o).inverted()[0]
            t = giro(x) * inv; w, h = x["w"] * U, x["h"] * U; m = x["gira"] * U
            if x["k"] == "linea": pa = QPainterPath(); pa.addRect(QRectF(-m, -m, w + 2 * m, h + 2 * m))
            else: pa = sagoma(x, w, h, m)
            pol = t.map(pa).toFillPolygon(); out.append([(q.x(), q.y()) for q in pol])
        return out

    def storia(s, sid, pag=None):
        """pag: la pagina su cui sta scritta una storia della mastro"""
        st = s.d["storie"][sid]; Q = []
        for oid in st["c"]:
            if oid not in s.dove: continue
            i, o = s.dove[oid]
            if pag is not None and pag >= 0: o = specchio(s.d, o) if sinistra(s.d, pag) else o; i = pag
            Q.append((o, s.ostacoli(o, i, False) if o.get("k") == "testo" else []))
        num = (pag + s.d.get("pri", 1), len(s.d["pagine"])) if pag is not None and pag >= 0 else None
        ch = hash(json.dumps([st, [[o.get(k) for k in ("w", "h", "pad", "col", "gut", "va")] for o, _ in Q], [x for _, x in Q], s.d["stili"], s.d["colori"], s.d.get("lin"), num])); v = s.c.get((sid, pag))
        if not v or v[0] != ch:
            sp = st
            if num and sinistra(s.d, pag):      # allo specchio anche l'allineamento: il numero resta verso il bordo
                sp = {**st, "p": [{**p, "o": {**p.get("o", {}), "al": {"s": "d", "d": "s"}.get(a, a)}} for p in st["p"] for a in [stile(s.d, p)["al"]]]}
            v = s.c[(sid, pag)] = (ch, componi(s.d, sp, Q, num), sp)
        return v[1]

    def avanza(s, sid): return s.storia(sid).resto is not None

    def oggetto(s, p, o, pag, schermo, sel=None, tinta=None):
        w, h = o["w"] * U, o["h"] * U; k = o["k"]; p.save(); p.setTransform(giro(o), True)
        if o.get("op", 100) < 100: p.setOpacity(p.opacity() * o["op"] / 100)
        pen = QPen(colore(s.d, o.get("bc", "")), o.get("bs", 0) * 10) if o.get("bs") and o.get("bc") else None
        if pen:
            pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
            if o.get("tr"): pen.setDashPattern([.01, 2.4] if o["tr"] == "punti" else [4, 2.6]); pen.setCapStyle(Qt.PenCapStyle.RoundCap if o["tr"] == "punti" else Qt.PenCapStyle.FlatCap)
        if k == "linea":
            if pen: p.setPen(pen); p.drawLine(QPointF(0, h if o.get("su") else 0), QPointF(w, 0 if o.get("su") else h))
            p.restore(); return
        pa = sagoma(o, w, h)
        if o.get("c"): p.fillPath(pa, colore(s.d, o["c"]))
        if k == "foto":
            im = s.foto.prendi(o["img"]) if o.get("img") else None
            if im is not None and not im.isNull():
                r, _ = posa(o, im.width(), im.height()); p.save(); p.setClipPath(pa, Qt.ClipOperation.IntersectClip); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                if not schermo and im.hasAlphaChannel(): p.setRenderHint(QPainter.RenderHint.LosslessImageRendering)
                if schermo: im = s.ridotta(o["img"], im, r.width() * p.worldTransform().m11() if not o.get("rot") else 0)
                p.drawImage(r, im); p.restore()
            elif schermo: s.segnaposto(p, o, pa, w, h, im is not None)
        if pen: p.strokePath(pa, pen)
        if k == "testo":
            m = pag if o.get("_m") else None; F = s.storia(o["st"], m); st = s.c[(o["st"], m)][2]
            if o["id"] in s.d["storie"][o["st"]]["c"]: scrivi_righe(p, s.d, st, F, [x for x in s.d["storie"][o["st"]]["c"] if x in s.dove].index(o["id"]), sel, tinta)
        p.restore()

    def ridotta(s, n, im, w):
        """una foto grande disegnata piccola: prima si rimpicciolisce bene una volta, poi si riusa"""
        w = int(abs(w))
        if not w or im.width() < w * 1.6: return im
        g = 64
        while g < w: g = int(g * 1.5)
        k = (n, g); c = s.foto.__dict__.setdefault("rid", {})
        if k not in c:
            if len(c) > 60: c.clear()
            c[k] = im.scaledToWidth(min(g, im.width()), Qt.TransformationMode.SmoothTransformation)
        return c[k]

    def segnaposto(s, p, o, pa, w, h, rotta):
        p.fillPath(pa, QColor("#E3EAF4") if not rotta else QColor("#FBE3E3")); q = min(w, h) * .3
        if q > 60:
            p.save(); p.translate(w / 2, h / 2); p.scale(q / 24, q / 24); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#9DB0CC")); p.drawRoundedRect(QRectF(-12, -9, 24, 18), 3.4, 3.4); p.setBrush(QColor("#E3EAF4"))
            p.drawEllipse(QPointF(5.6, -3.6), 2.1, 2.1); p.drawPolygon(QPolygonF([QPointF(-9.4, 6.4), QPointF(-3.2, -2.2), QPointF(1.2, 3.2), QPointF(3.4, .8), QPointF(9.2, 6.4)])); p.restore()

    def pagina(s, p, i, schermo=True, sel=None, tinta=None, salta=()):
        """disegna una pagina intera a partire dal suo angolo; sel = (riquadro, da, a) il testo scelto"""
        D = s.d; v = coppia(D, i) if i >= 0 else None
        if v is not None:                    # quello che sporge dalla pagina accanto
            dx = (D["w"] if v > i else -D["w"]) * U; p.save(); p.translate(dx, 0)
            for o in D["pagine"][v]["og"]:
                b = giro(o).mapRect(QRectF(0, 0, o["w"] * U, o["h"] * U)).translated(dx, 0)
                if b.right() > 1 and b.left() < D["w"] * U - 1: s.oggetto(p, o, v, schermo)
            p.restore()
        for o in s.di_mastro(i) if i >= 0 else []: s.oggetto(p, {**o, "_m": True}, i, schermo)
        for o in D["pagine"][i]["og"] if i >= 0 else D["mastro"]:
            if o["id"] not in salta: s.oggetto(p, o, i, schermo, sel[1:] if sel and o["k"] == "testo" and sel[0] == o["st"] else None, tinta)


def immagine(d, foto, i, lato, comp=None, fondo="#FFFFFF"):
    """la pagina i come immagine, con il lato lungo dato"""
    k = lato / (max(d["w"], d["h"]) * U); im = QImage(max(1, round(d["w"] * U * k)), max(1, round(d["h"] * U * k)), QImage.Format.Format_ARGB32_Premultiplied); im.fill(QColor(fondo)); p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing | QPainter.RenderHint.SmoothPixmapTransform); p.scale(k, k); (comp or Compositore(d, foto)).pagina(p, i, False); p.end(); return im


# ── PDF ──
def pdf(d, cartella, dove, pagine, abb=0.0, segni=False, titolo="", avanti=lambda i: True):
    """→ "" se è andata. Il PDF ha i caratteri dentro e i riquadri giusti: rifilo (TrimBox), abbondanza (BleedBox), foglio (MediaBox)"""
    m = abb + (7 if segni else 0) if (abb or segni) else 0; W, H = d["w"] + 2 * m, d["h"] + 2 * m; tmp = f"{dove}.{os.getpid()}.tmp"
    w = QPdfWriter(tmp); w.setResolution(720); w.setCreator("Orbita · Impagina"); w.setTitle(titolo)
    w.setPageSize(QPageSize(QSizeF(W, H), QPageSize.Unit.Millimeter, "Orbita", QPageSize.SizeMatchPolicy.ExactMatch)); w.setPageMargins(QMarginsF(0, 0, 0, 0))
    p = QPainter()
    if not p.begin(w): return "disco"
    comp = Compositore(d, Foto(cartella)); ok = True
    for n, i in enumerate(pagine):
        if n: w.newPage()
        p.save(); p.translate(m * U, m * U); p.save(); p.setClipRect(QRectF(-abb * U, -abb * U, (d["w"] + 2 * abb) * U, (d["h"] + 2 * abb) * U)); comp.pagina(p, i, False); p.restore()
        if segni:
            p.setPen(QPen(QColor(0, 0, 0), 2.5)); a, b = (abb + 1.5) * U, (abb + 6) * U; X, Y = d["w"] * U, d["h"] * U
            for x, sx in ((0, -1), (X, 1)):
                for y, sy in ((0, -1), (Y, 1)): p.drawLine(QPointF(x + sx * a, y), QPointF(x + sx * b, y)); p.drawLine(QPointF(x, y + sy * a), QPointF(x, y + sy * b))
        p.restore()
        if not avanti(n + 1): ok = False; break
    fine = p.end()
    try:
        if not ok: os.remove(tmp); return "fermato"
        if not fine or not os.path.getsize(tmp): os.remove(tmp); return "disco"
        riquadri(tmp, W / 25.4 * 72, H / 25.4 * 72, m / 25.4 * 72, abb / 25.4 * 72)
        with open(tmp, "rb+") as f: os.fsync(f.fileno())
        os.replace(tmp, dove); return ""
    except OSError: return "disco"


def riquadri(f, W, H, m, abb):
    """Qt arrotonda il foglio al punto intero e non segna il rifilo: si aggiungono in coda le pagine corrette, come prevede il formato"""
    with open(f, "rb") as x: b = x.read()
    pag = list(re.finditer(rb"(?<=\n)(\d+) 0 obj\n<<\n/Type /Page\n(.*?)endobj", b, re.S)); prima = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", b); coda = re.search(rb"trailer\s*<<(.*?)>>\s*startxref\s+\d+\s+%%EOF\s*$", b, re.S)
    if not pag or not prima or not coda: return
    out = b"" if b.endswith(b"\n") else b"\n"; tab = []
    for x in pag:
        c = re.search(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", x[2])
        if not c: return
        h = float(c[2]); q = lambda n, s: b"/%s [%s]" % (n, " ".join(f"{v:.4f}" for v in (s, h - H + s, W - s, h - s)).encode())
        corpo = re.sub(rb"/(Media|Trim|Bleed|Crop)Box \[[^\]]*\]\n?", b"", x[2]); tab.append((int(x[1]), len(b) + len(out)))
        out += x[1] + b" 0 obj\n<<\n/Type /Page\n" + b"\n".join((q(b"MediaBox", 0), q(b"BleedBox", m - abb), q(b"TrimBox", m))) + b"\n" + corpo + b"endobj\n"
    qui = len(b) + len(out); out += b"xref\n" + b"".join(b"%d 1\n%010d 00000 n \n" % (n, o) for n, o in sorted(tab)); out += b"trailer\n<<" + coda[1].rstrip() + b"\n/Prev " + prima[1] + b"\n>>\nstartxref\n%d\n%%%%EOF\n" % qui
    with open(f, "ab") as x: x.write(out)


# ── controllo prima di stampare ──
def controlla(d, comp, misure):
    """→ [{k, pag, id, v}]: quello che in stampa verrebbe male. misure = {foto: (larghezza, altezza)}"""
    out = []; visti = set()
    for i, pg in list(enumerate(d["pagine"])) + [(-1, {"og": d["mastro"]})]:
        for o in pg["og"]:
            x = {"pag": i, "id": o["id"], "v": 0}; b = giro(o).mapRect(QRectF(0, 0, o["w"] * U, o["h"] * U)); W, H = d["w"] * U, d["h"] * U
            if o["k"] == "testo":
                sid = o["st"]; st = d["storie"][sid]
                if not st["t"].strip():
                    if o["id"] == st["c"][0]: out.append({**x, "k": "vuoto"})
                elif sid not in visti:
                    visti.add(sid); F = comp.storia(sid)
                    if F.resto is not None: u = st["c"][-1]; out.append({"pag": comp.dove[u][0], "id": u, "k": "avanza", "v": len(st["t"][F.resto:].split())})
            if o["k"] == "foto":
                z = misure.get(o.get("img"))
                if not o.get("img"): out.append({**x, "k": "senzafoto"})
                elif not z: out.append({**x, "k": "rotta"})
                elif not o["img"].endswith(".svg"):
                    _, k = posa(o, *z); dpi = 720 / k
                    if dpi < 150: out.append({**x, "k": "sgranata", "v": round(dpi)})
            if b.right() < 0 or b.bottom() < 0 or b.left() > W or b.top() > H:
                if coppia(d, i) is None or b.bottom() < 0 or b.top() > H or not -W < b.center().x() < 2 * W: out.append({**x, "k": "fuori"})
            elif (o.get("c") or o.get("img")) and o["k"] != "testo" and i >= 0:       # arriva al bordo ma non lo supera: al taglio può restare un filo bianco
                e = 1.5 * U; j = coppia(d, i); lati = [abs(b.top()) < e, abs(b.bottom() - H) < e, abs(b.left()) < e and not (j is not None and j < i), abs(b.right() - W) < e and not (j is not None and j > i)]
                if any(lati) and d.get("abb", 0) > 0: out.append({**x, "k": "bordo"})
    return out
