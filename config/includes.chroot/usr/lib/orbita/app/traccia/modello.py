"""Le figure di Traccia: come sono fatte, quanto occupano, come si disegnano e come si trasformano.
Una figura è un dizionario (così si salva e si annulla senza conversioni):
  id, k = rett | ell | poli | stella | tracciato | testo | img | gruppo,  nome, vis, blocca, op,  m = matrice [a b c d e f] verso chi la contiene
  riemp = vernice | None,  cont = {p: vernice | None, w, tratto: [..], capo: 0..2, giunto: 0..2}
  vernice = {t: pieno, c, a} | {t: lin | rad, s: [[posto, colore, a]..], p: [x1 y1 x2 y2] nel riquadro 0..1, gm: matrice}
  tracciato: sub = [{ch: chiuso, n: [[x, y, maniglia prima x y, maniglia dopo x y, liscio]..]}], reg = 0 pari e dispari | 1 pieno
Le misure sono in punti dello schermo (96 per pollice), come nell'SVG."""
import base64, math, uuid

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPainterPathStroker, QPen, QRadialGradient, QTransform

UNO = [1, 0, 0, 1, 0, 0]
CAPI = [Qt.PenCapStyle.FlatCap, Qt.PenCapStyle.RoundCap, Qt.PenCapStyle.SquareCap]
GIUNTI = [Qt.PenJoinStyle.SvgMiterJoin, Qt.PenJoinStyle.RoundJoin, Qt.PenJoinStyle.BevelJoin]


def nid(): return uuid.uuid4().hex[:10]
def copia(o): return {k: copia(v) if v.__class__ in (dict, list) else v for k, v in o.items()} if o.__class__ is dict else [copia(v) if v.__class__ in (dict, list) else v for v in o]
def T(m): return QTransform(*map(float, m))
def M(t): return [t.m11(), t.m12(), t.m21(), t.m22(), t.dx(), t.dy()]
def diritta(t): return abs(t.m12()) < 1e-12 and abs(t.m21()) < 1e-12
def pieno(c, a=1.0): return {"t": "pieno", "c": c, "a": a}
def contorno(p=None, w=2.0): return {"p": p, "w": w, "tratto": [], "capo": 1, "giunto": 1}


def figura(k, **x):
    return {"id": nid(), "k": k, "nome": "", "vis": True, "blocca": False, "op": 1.0, "m": list(UNO), "riemp": None, "cont": contorno(), **x}


def tutte(l):
    for o in l:
        yield o
        if o["k"] == "gruppo": yield from tutte(o["figli"])


def rinomina(o):
    """una copia vuole nomi interni nuovi"""
    for x in tutte([o]): x["id"] = nid()
    return o


# ── forme ──
def _stondato(pts, r):
    """poligono con gli angoli arrotondati"""
    p, n = QPainterPath(), len(pts)
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]; la, lc = math.dist(a, b), math.dist(b, c)
        if min(la, lc) < 1e-6: continue
        co = max(-1, min(1, ((a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1])) / la / lc)); t = math.tan(math.acos(co) / 2)
        q = min(r / t if t > 1e-6 else 1e9, la / 2, lc / 2) if r > 0 else 0
        s = QPointF(b[0] + (a[0] - b[0]) * q / la, b[1] + (a[1] - b[1]) * q / la); e = QPointF(b[0] + (c[0] - b[0]) * q / lc, b[1] + (c[1] - b[1]) * q / lc)
        p.lineTo(s) if p.elementCount() else p.moveTo(s)
        if q: p.quadTo(QPointF(*b), e)
    p.closeSubpath(); return p


def _raggi(n, dentro=None):
    """vertici in un riquadro 0..1 riempito fino ai bordi"""
    k = n if dentro is None else n * 2
    v = [((1 if dentro is None or i % 2 == 0 else dentro) * math.sin(math.tau * i / k), -(1 if dentro is None or i % 2 == 0 else dentro) * math.cos(math.tau * i / k)) for i in range(k)]
    x0, x1, y0, y1 = min(x for x, _ in v), max(x for x, _ in v), min(y for _, y in v), max(y for _, y in v)
    return [((x - x0) / (x1 - x0), (y - y0) / (y1 - y0)) for x, y in v]


def da_punti(sub, reg=1):
    p = QPainterPath(); p.setFillRule(Qt.FillRule.WindingFill if reg else Qt.FillRule.OddEvenFill)
    for s in sub:
        n = s["n"]
        if not n: continue
        p.moveTo(n[0][0], n[0][1])
        for a, b in zip(n, n[1:] + n[:1] if s["ch"] else n[1:]):
            if a[4] == a[0] and a[5] == a[1] and b[2] == b[0] and b[3] == b[1]: p.lineTo(b[0], b[1])
            else: p.cubicTo(a[4], a[5], b[2], b[3], b[0], b[1])
        if s["ch"]: p.closeSubpath()
        elif len(n) == 1: p.lineTo(n[0][0] + .001, n[0][1])
    return p


def a_punti(p):
    """QPainterPath → sub"""
    out, n, i, e = [], [], 0, p.elementCount()
    def fine():
        if len(n) > 2 and math.dist(n[0][:2], n[-1][:2]) < 1e-3: u = n.pop(); n[0][2:4] = u[2:4]; out.append({"ch": True, "n": [*n]})
        elif len(n) > 1: out.append({"ch": False, "n": [*n]})
        n.clear()
    while i < e:
        x = p.elementAt(i)
        if x.isMoveTo(): fine(); n.append([x.x, x.y] * 3 + [0])
        elif x.isLineTo():
            if math.dist(n[-1][:2], (x.x, x.y)) > 1e-4: n.append([x.x, x.y] * 3 + [0])
        else:
            y, z = p.elementAt(i + 1), p.elementAt(i + 2); i += 2
            if max(math.dist(n[-1][:2], (q.x, q.y)) for q in (x, y, z)) > 1e-4: n[-1][4:6] = [x.x, x.y]; n.append([z.x, z.y, y.x, y.y, z.x, z.y, 0])
        i += 1
    fine()
    for s in out:                          # liscio = le due maniglie stanno sulla stessa retta
        for q in s["n"]:
            a, b = (q[0] - q[2], q[1] - q[3]), (q[4] - q[0], q[5] - q[1]); la, lb = math.hypot(*a), math.hypot(*b)
            q[6] = int(la > 1e-3 and lb > 1e-3 and (a[0] * b[0] + a[1] * b[1]) / la / lb > .9995)
    return out


def carattere(o, px=100):
    f = QFont(o["font"]); f.setPixelSize(px); f.setWeight(QFont.Weight(max(1, min(1000, int(o["peso"]))))); f.setItalic(bool(o["corsivo"])); f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if o.get("spazio"): f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, o["spazio"] * px / max(.01, o["corpo"]))
    return f


def _testo(o):
    """l'origine è la linea di base della prima riga, dalla parte dell'allineamento"""
    f = carattere(o); fm = QFontMetricsF(f); p = QPainterPath(); p.setFillRule(Qt.FillRule.WindingFill); k = o["corpo"] / 100; y = 0.0; box = QRectF(); alt = fm.height() * o["inter"]
    for r in o["t"].split("\n"):
        w = fm.horizontalAdvance(r); x = -w * o["allinea"] / 2; p.addText(QPointF(x, y), f, r); box = box.united(QRectF(x, y - fm.ascent(), max(w, 1), fm.height())); y += alt
    t = QTransform.fromScale(k, k); return t.map(p), t.mapRect(box)


_imm = {}
def immagine(o):
    i = _imm.get(o["id"])
    if i is None or i[0] is not o["src"]:
        try: q = QImage.fromData(QByteArray(base64.b64decode(o["src"].split(",", 1)[1])))
        except (ValueError, IndexError): q = QImage()
        i = _imm[o["id"]] = (o["src"], q)
    return i[1]


_conti = {}                                # id → (figura, forma, riquadro): si rifanno solo quando la figura cambia
def tocca(o): [_conti.pop(x["id"], None) for x in tutte([o])]
def scorda(): _conti.clear()


def _conto(o):
    c = _conti.get(o["id"])
    if c and c[0] is o: return c
    k = o["k"]; box = None
    if k == "rett": p = QPainterPath(); r = min(max(0, o["r"]), o["w"] / 2, o["h"] / 2); p.addRoundedRect(0, 0, o["w"], o["h"], r, r) if r else p.addRect(0, 0, o["w"], o["h"]); box = QRectF(0, 0, o["w"], o["h"])
    elif k == "img": p = QPainterPath(); p.addRect(0, 0, o["w"], o["h"]); box = QRectF(0, 0, o["w"], o["h"])
    elif k == "ell": p = QPainterPath(); p.addEllipse(0, 0, o["w"], o["h"]); box = QRectF(0, 0, o["w"], o["h"])
    elif k in ("poli", "stella"): p = _stondato([(x * o["w"], y * o["h"]) for x, y in _raggi(o["lati"], o["dentro"] if k == "stella" else None)], o["r"]); box = QRectF(0, 0, o["w"], o["h"])
    elif k == "testo": p, box = _testo(o)
    elif k == "gruppo":
        p = QPainterPath(); box = QRectF()
        for f in o["figli"]: box = unisci(box, riquadro(f, T(f["m"])))
        if o.get("clip"): b = da_punti(o["clip"]["sub"], o["clip"]["reg"]).boundingRect(); box = box.intersected(b) if box.intersects(b) else b
    else: p = da_punti(o["sub"], o["reg"]); box = p.boundingRect()
    c = _conti[o["id"]] = (o, p, box); return c


def forma(o): return _conto(o)[1]
def misura(o): return _conto(o)[2]
def unisci(a, b):
    """come united, ma una riga dritta (alta zero) conta lo stesso"""
    if a.isNull() and not a.x() and not a.y(): return QRectF(b)
    x, y = min(a.x(), b.x()), min(a.y(), b.y()); return QRectF(x, y, max(a.right(), b.right()) - x, max(a.bottom(), b.bottom()) - y)


def riquadro(o, t):
    """quanto spazio occupa, con la trasformazione t"""
    if diritta(t): return t.mapRect(misura(o))
    if o["k"] == "gruppo":
        r = QRectF()
        for f in o["figli"]: r = unisci(r, riquadro(f, T(f["m"]) * t))
        if o.get("clip"): r = r.intersected(t.map(da_punti(o["clip"]["sub"], o["clip"]["reg"])).boundingRect())
        return r
    if o["k"] == "testo": return t.mapRect(misura(o))
    return t.map(forma(o)).boundingRect()


def bordo(o):
    """quanto sporge il contorno, al massimo"""
    if o["k"] == "gruppo": return max((bordo(f) * max(abs(v) for v in f["m"][:4]) * 1.42 for f in o["figli"]), default=0)
    c = o["cont"]; return c["w"] * (2.2 if c["giunto"] == 0 else .8) if c and c["p"] else 0


# ── disegno ──
def colore(c, a=1.0): q = QColor(c); q.setAlphaF(max(0, min(1, a))); return q


def pennello(v, box):
    if not v: return QBrush(Qt.BrushStyle.NoBrush)
    if v["t"] == "pieno": return QBrush(colore(v["c"], v["a"]))
    x1, y1, x2, y2 = v["p"]; g = QLinearGradient(x1, y1, x2, y2) if v["t"] == "lin" else QRadialGradient(x1, y1, max(1e-6, math.dist((x1, y1), (x2, y2))))
    u = -1
    for s, c, a in v["s"]: s = min(1, max(s, u + 1e-6)); u = s; g.setColorAt(s, colore(c, a))       # due tappe nello stesso posto sono un taglio netto
    b = QBrush(g); b.setTransform(T(v.get("gm") or UNO) * QTransform(max(box.width(), 1e-3), 0, 0, max(box.height(), 1e-3), box.x(), box.y())); return b


def penna(o):
    c = o["cont"]
    if not c or not c["p"] or c["w"] <= 0: return None
    q = QPen(pennello(c["p"], misura(o)), c["w"], Qt.PenStyle.SolidLine, CAPI[c["capo"]], GIUNTI[c["giunto"]]); q.setMiterLimit(4)
    if c["tratto"] and sum(c["tratto"]) > 0: d = [max(1e-3, x / c["w"]) for x in c["tratto"]]; q.setDashPattern(d * (2 if len(d) % 2 else 1))
    return q


BUONO = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform


def _figura(p, o, strati, vedi, salta):
    if o["k"] == "gruppo":
        if o.get("clip"): p.setClipPath(da_punti(o["clip"]["sub"], o["clip"]["reg"]), Qt.ClipOperation.IntersectClip)
        for f in o["figli"]: disegna(p, f, strati, None, salta)
    elif o["k"] == "img":
        i = immagine(o)
        if i.isNull(): p.setPen(QPen(QColor("#8896AC"), 0)); p.setBrush(QColor(136, 150, 172, 40)); p.drawRect(misura(o))
        else: p.drawImage(misura(o), i)
    else:
        q = penna(o); p.setBrush(pennello(o["riemp"], misura(o))); p.setPen(q or Qt.PenStyle.NoPen); p.drawPath(forma(o))


def disegna(p, o, strati=True, vedi=None, salta=""):
    """strati: la trasparenza di un gruppo vale per l'insieme, non per ogni pezzo (nel PDF non si può).  vedi: solo se tocca questo riquadro"""
    if not o["vis"] or o["op"] <= 0 or o["id"] == salta: return
    t = T(o["m"])
    if vedi is not None:
        b = bordo(o) * max(1, max(abs(v) for v in o["m"][:4]) * 1.42); r = t.mapRect(misura(o)).adjusted(-b - 1, -b - 1, b + 1, b + 1)
        if not r.intersects(vedi): return
    p.save(); p.setTransform(t, True)
    if o["op"] < 1:
        if strati and (o["k"] == "gruppo" or (o["riemp"] and o["cont"] and o["cont"]["p"])):
            d = p.deviceTransform(); b = bordo(o) + 1; r = d.mapRect(misura(o).adjusted(-b, -b, b, b)).toAlignedRect().intersected(p.viewport())
            if not r.isEmpty():
                i = QImage(r.size(), QImage.Format.Format_ARGB32_Premultiplied); i.fill(0); q = QPainter(i); q.setRenderHints(BUONO); q.translate(-r.x(), -r.y()); q.setTransform(d, True); _figura(q, o, strati, None, salta); q.end()
                p.resetTransform(); p.setOpacity(p.opacity() * o["op"]); p.drawImage(r.topLeft(), i)
            p.restore(); return
        p.setOpacity(p.opacity() * o["op"])
    _figura(p, o, strati, vedi, salta); p.restore()


def immagine_di(ogg, area, w, h, sfondo=None):
    i = QImage(max(1, w), max(1, h), QImage.Format.Format_ARGB32_Premultiplied); i.fill(QColor(sfondo) if sfondo else 0)
    p = QPainter(i); p.setRenderHints(BUONO); p.scale(w / area.width(), h / area.height()); p.translate(-area.x(), -area.y())
    for o in ogg: disegna(p, o, True, area)
    p.end(); return i


def tocco(o, t, q, raggio, dentro=True):
    """la figura è sotto il punto q?  raggio: quanto si può sbagliare.  dentro=False: conta solo quello che è dipinto"""
    if not o["vis"] or o["blocca"]: return False
    if o["k"] == "gruppo": return any(tocco(f, T(f["m"]) * t, q, raggio, dentro) for f in o["figli"])
    k = max(1e-9, math.sqrt(abs(t.determinant()))); w = o["cont"]["w"] if o["cont"] and o["cont"]["p"] else 0
    i, bene = t.inverted()
    if not bene: return False
    l = i.map(q); b = misura(o); s = w / 2 * 1.5 + raggio / k
    if not b.adjusted(-s, -s, s, s).contains(l): return False
    if o["k"] in ("testo", "img"): return True
    if (o["riemp"] or dentro) and forma(o).contains(l): return True
    st = QPainterPathStroker(); st.setWidth(w + 2 * raggio / k); return st.createStroke(forma(o)).contains(l)


# ── trasformazioni ──
def _gira_vernici(o, prima, s):
    """specchiata o inclinata la forma, la sfumatura la segue"""
    dopo = misura(o); B = lambda b: QTransform(max(b.width(), 1e-3), 0, 0, max(b.height(), 1e-3), b.x(), b.y())
    for v in (o["riemp"], (o["cont"] or {}).get("p")):
        if v and v["t"] != "pieno": v["gm"] = M(T(v.get("gm") or UNO) * B(prima) * s * B(dopo).inverted()[0])


def muovi_punti(sub, t):
    for s in sub:
        for n in s["n"]:
            for i in (0, 2, 4): n[i], n[i + 1] = t.map(float(n[i]), float(n[i + 1]))


def assesta(o, esatto=False):
    """la matrice resta solo giro e spostamento: la misura entra nella forma, così contorni e angoli tondi non si deformano.
    esatto: si tocca solo quello che non cambia nemmeno di un filo l'aspetto (file scritti da altri)"""
    a, b, c, d, e, f = o["m"]; sx = math.hypot(a, b)
    if sx < 1e-9 or abs(a * d - b * c) < 1e-12: tocca(o); return
    r = QTransform(a / sx, b / sx, -b / sx, a / sx, e, f); s = QTransform(a, b, c, d, 0, 0) * QTransform(a / sx, -b / sx, b / sx, a / sx, 0, 0)       # prima s, poi il giro
    sx, sh, sy = s.m11(), s.m21(), s.m22(); pari = abs(sh) < 1e-6 * sx and abs(sx - abs(sy)) < 1e-4 * sx; storta = abs(sh) > 1e-6 * sx
    if (esatto and not pari and (o["k"] == "gruppo" or (o["cont"] and o["cont"]["p"]))) or (abs(sx - 1) < 1e-9 and abs(sy - 1) < 1e-9 and not storta): tocca(o); return
    k = o["k"]; g = QTransform()
    if o["k"] != "gruppo" and pari and o["cont"]: o["cont"]["w"] *= sx; o["cont"]["tratto"] = [x * sx for x in o["cont"]["tratto"]]
    if k in ("tracciato", "gruppo"):
        prima = misura(o)
        if k == "gruppo":
            if o.get("clip"): muovi_punti(o["clip"]["sub"], s)
            for x in o["figli"]: x["m"] = M(T(x["m"]) * s); assesta(x, esatto)
        else: muovi_punti(o["sub"], s)
        tocca(o)
        if k == "tracciato" and (storta or sy < 0): _gira_vernici(o, prima, s)
    elif k == "testo":
        if pari: o["corpo"] *= sx; o["spazio"] = o.get("spazio", 0) * sx; g = QTransform.fromScale(1, math.copysign(1, sy))
        else: g = s
    elif storta: g = s
    else:
        prima = QRectF(misura(o)); o["w"] *= sx; o["h"] *= abs(sy)
        if pari and "r" in o: o["r"] *= sx
        if sy < 0:
            if k in ("rett", "ell"): tocca(o); _gira_vernici(o, prima, QTransform.fromScale(sx, sy) * QTransform.fromTranslate(0, o["h"])); g = QTransform.fromTranslate(0, -o["h"])
            else: g = QTransform.fromScale(1, -1)
    o["m"] = M(g * r); tocca(o)


def in_tracciato(o):
    """una forma o un testo diventano punti da muovere"""
    if o["k"] in ("tracciato", "gruppo", "img"): return o
    box = QRectF(misura(o)); p = forma(o); x = {k: o[k] for k in ("id", "nome", "vis", "blocca", "op", "m", "riemp", "cont")}
    x = figura("tracciato", **x, sub=a_punti(p), reg=1); tocca(o); b = misura(x)
    if o["k"] == "testo": _da_a(x, box, b)
    return x


def _da_a(o, prima, dopo):
    B = lambda b: QTransform(max(b.width(), 1e-3), 0, 0, max(b.height(), 1e-3), b.x(), b.y())
    for v in (o["riemp"], (o["cont"] or {}).get("p")):
        if v and v["t"] != "pieno": v["gm"] = M(T(v.get("gm") or UNO) * B(prima) * B(dopo).inverted()[0])


def sagoma(o, t):
    """tutto quello che la figura riempie, in un tracciato solo"""
    if o["k"] == "gruppo":
        p = QPainterPath(); p.setFillRule(Qt.FillRule.WindingFill)
        for f in o["figli"]:
            if f["vis"]: p = p.united(sagoma(f, T(f["m"]) * t))
        if o.get("clip"): p = p.intersected(t.map(da_punti(o["clip"]["sub"], o["clip"]["reg"])))
        return p
    p = forma(o)
    if not o["riemp"] and o["cont"] and o["cont"]["p"]: p = striscia(o)
    return t.map(p)


def striscia(o):
    """il contorno come forma piena"""
    c = o["cont"]; s = QPainterPathStroker(); s.setWidth(c["w"]); s.setCapStyle(CAPI[c["capo"]]); s.setJoinStyle(GIUNTI[c["giunto"]]); s.setMiterLimit(4); s.setCurveThreshold(.05)
    if c["tratto"] and sum(c["tratto"]) > 0: d = [max(1e-3, x / c["w"]) for x in c["tratto"]]; s.setDashPattern(d * (2 if len(d) % 2 else 1))
    p = s.createStroke(forma(o)); p.setFillRule(Qt.FillRule.WindingFill); return p.simplified()


def combina(ps, come):
    p = ps[0]
    for q in ps[1:]: p = p.united(q) if come == "unisci" else p.subtracted(q) if come == "sottrai" else p.intersected(q) if come == "interseca" else p.united(q).subtracted(p.intersected(q))
    return p


# ── matita: molti punti → poche curve (Schneider, «Fitting digitized curves») ──
def _bez(b, t): u = 1 - t; k = (u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t); return sum(k[i] * b[i][0] for i in range(4)), sum(k[i] * b[i][1] for i in range(4))
def _versore(a, b): d = math.dist(a, b) or 1; return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def _curva(p, u, t1, t2):
    a, z = p[0], p[-1]; c00 = c01 = c11 = x0 = x1 = 0
    for q, t in zip(p, u):
        s = 1 - t; b0, b1, b2, b3 = s * s * s, 3 * s * s * t, 3 * s * t * t, t * t * t; a1 = (t1[0] * b1, t1[1] * b1); a2 = (t2[0] * b2, t2[1] * b2)
        c00 += a1[0] ** 2 + a1[1] ** 2; c01 += a1[0] * a2[0] + a1[1] * a2[1]; c11 += a2[0] ** 2 + a2[1] ** 2
        r = (q[0] - a[0] * (b0 + b1) - z[0] * (b2 + b3), q[1] - a[1] * (b0 + b1) - z[1] * (b2 + b3)); x0 += a1[0] * r[0] + a1[1] * r[1]; x1 += a2[0] * r[0] + a2[1] * r[1]
    det = c00 * c11 - c01 * c01; l = math.dist(a, z); k1, k2 = ((x0 * c11 - x1 * c01) / det, (c00 * x1 - c01 * x0) / det) if abs(det) > 1e-12 else (0, 0)
    if k1 < 1e-6 * l or k2 < 1e-6 * l or max(k1, k2) > 3 * l + 1e-9 + sum(math.dist(x, y) for x, y in zip(p, p[1:])): k1 = k2 = l / 3
    return [a, (a[0] + t1[0] * k1, a[1] + t1[1] * k1), (z[0] + t2[0] * k2, z[1] + t2[1] * k2), z]


def _adatta(p, t1, t2, err, out):
    pila = [(p, t1, t2)]
    while pila:
        p, t1, t2 = pila.pop()
        if len(p) == 2: d = math.dist(*p) / 3; out.append([p[0], (p[0][0] + t1[0] * d, p[0][1] + t1[1] * d), (p[1][0] + t2[0] * d, p[1][1] + t2[1] * d), p[1]]); continue
        u = [0]
        for a, b in zip(p, p[1:]): u.append(u[-1] + math.dist(a, b))
        u = [x / u[-1] for x in u]
        for giro in range(5):
            b = _curva(p, u, t1, t2); e, k = max((math.dist(_bez(b, t), q), i) for i, (q, t) in enumerate(zip(p, u)))
            if e < err or e > err * 6: break
            for i, q in enumerate(p):       # un passo di Newton: il punto della curva più vicino
                t = u[i]; x, y = _bez(b, t); d1 = [((b[j + 1][0] - b[j][0]) * 3, (b[j + 1][1] - b[j][1]) * 3) for j in range(3)]; d2 = [((d1[j + 1][0] - d1[j][0]) * 2, (d1[j + 1][1] - d1[j][1]) * 2) for j in range(2)]; s = 1 - t
                v = tuple(s * s * d1[0][h] + 2 * s * t * d1[1][h] + t * t * d1[2][h] for h in (0, 1)); w = tuple(s * d2[0][h] + t * d2[1][h] for h in (0, 1)); n = (x - q[0]) * v[0] + (y - q[1]) * v[1]; m = v[0] ** 2 + v[1] ** 2 + (x - q[0]) * w[0] + (y - q[1]) * w[1]
                if abs(m) > 1e-12: u[i] = min(1, max(0, t - n / m))
        if e < err: out.append(b); continue
        k = min(max(1, k), len(p) - 2); c = _versore(p[k + 1], p[k - 1]) if math.dist(p[k + 1], p[k - 1]) > 1e-9 else _versore(p[k], p[k - 1])
        pila += [(p[k:], (-c[0], -c[1]), t2), (p[:k + 1], t1, c)]


def liscia(pts, err):
    """i punti della matita → una linea con pochi punti morbidi; se finisce dove è cominciata si chiude"""
    p = [pts[0]]
    for q in pts[1:]:
        if math.dist(p[-1], q) > err * .4: p.append(q)
    if len(p) < 2: return None
    lungo = sum(math.dist(a, b) for a, b in zip(p, p[1:])); ch = len(p) > 6 and math.dist(p[0], p[-1]) < min(err * 7, lungo * .2)
    if ch: p[-1] = p[0]
    # gli angoli vivi restano angoli
    tagli = [0]
    for i in range(2, len(p) - 2):
        a, b = _versore(p[i - 2], p[i]), _versore(p[i], p[i + 2])
        if a[0] * b[0] + a[1] * b[1] < .2 and i - tagli[-1] > 3: tagli.append(i)
    tagli.append(len(p) - 1); out = []
    for i, j in zip(tagli, tagli[1:]): q = p[i:j + 1]; k = min(3, len(q) - 1); _adatta(q, _versore(q[0], q[k]), _versore(q[-1], q[-1 - k]), err, out)
    n = [[*out[0][0], *out[0][0], *out[0][1], 0]]
    for a, b in zip(out, out[1:] + [None]): n.append([*a[3], *a[2], *(b[1] if b else a[3]), 0])
    if ch: u = n.pop(); n[0][2:4] = u[2:4]
    return a_punti(da_punti([{"ch": ch, "n": n}]))


def spezza(a, b, t):
    """il punto a metà del tratto a→b: cambia le maniglie dei due e torna quello nuovo"""
    p = [a[0:2], a[4:6], b[2:4], b[0:2]]; L = lambda u, v: [u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t]
    dritto = p[0] == p[1] and p[2] == p[3]; q = L(p[0], p[1]), L(p[1], p[2]), L(p[2], p[3]); r = L(q[0], q[1]), L(q[1], q[2]); m = L(*r)
    if dritto: m = L(p[0], p[3]); return m * 3 + [0]
    a[4:6] = q[0]; b[2:4] = q[2]; return m + r[0] + r[1] + [1]
