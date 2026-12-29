"""La tela di Traccia: disegna le figure e trasforma mouse e tasti in lavoro.  Tela = le figure, Sopra = righelli, guide, maniglie (leggero, si rifà a ogni movimento).
Se il disegno è pesante la vista si sposta riusando l'immagine già fatta, e mentre si trascina si rifanno solo le figure in mano."""
import math, sys, time

from PySide6.QtCore import Property, QLineF, QObject, QPointF, QRectF, Qt, QTimer, Signal, Slot
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QTransform
from PySide6.QtQml import qmlRegisterType
from PySide6.QtQuick import QQuickItem, QQuickPaintedItem

mo = sys.modules["traccia_modello"]; T, M = mo.T, mo.M
SX, DX, MZ = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton
SH, CT, AL = Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.AltModifier
FORME = ("rett", "ell", "poli", "stella", "linea"); RIGA = 22; VICINO = 7
# maniglie: posto nel riquadro (0..1) e cursore
MAN = [(0, 0), (.5, 0), (1, 0), (1, .5), (1, 1), (.5, 1), (0, 1), (0, .5)]


class Tela(QQuickPaintedItem):
    vistaCambiata = Signal(); traCambiato = Signal(); coloriCambiati = Signal(); menu = Signal(float, float); tastiCambiati = Signal()

    def __init__(self, parent=None):
        super().__init__(parent); self.setActiveFocusOnTab(True); self.setAcceptedMouseButtons(SX | DX | MZ); self.setAcceptHoverEvents(True); self.setFlag(QQuickItem.Flag.ItemAcceptsDrops, True); self.setOpaquePainting(True); self.setFlag(QQuickItem.Flag.ItemClipsChildrenToShape, True)
        self.t = None; self.z, self.ox, self.oy = 1.0, 0.0, 0.0; self._img = None; self._come = None; self._lento = 0; self._fondo = QColor("#DDE5F0"); self.az = None; self.agganci = []; self.sopra = None; self._scrive = ""; self.spazio = False; self.qui = QPointF(0, 0); self._mai = True; self._dove = {}; self._tasti = False; self.bande = None
        self._fino = QTimer(self, singleShot=True, interval=90); self._fino.timeout.connect(self._rifai); self.widthChanged.connect(self._largo); self.heightChanged.connect(self._largo)

    def _largo(self):
        if self._mai and self.t and self.width() > 80 and self.height() > 80 and self.t.inizio is False: self.adatta()
        self._dillo()
    def _mt(self, t):
        self.t = t; t.cambiato.connect(self.update); t.aperto.connect(self.adatta); self.traCambiato.emit()
    tra = Property(QObject, lambda s: s.t, _mt, notify=traCambiato)
    def _mf(self, c): self._fondo = QColor(c); self._img = None; self.coloriCambiati.emit(); self.update()
    fondo = Property(QColor, lambda s: s._fondo, _mf, notify=coloriCambiati)
    zoom = Property(float, lambda s: s.z, notify=vistaCambiata)
    def _ms(self, i):
        if i != self._scrive: self._scrive = i; self._img = None; self.update()
    scrive = Property(str, lambda s: s._scrive, _ms, notify=traCambiato)        # il testo che si sta scrivendo: lo mostra il QML

    # ── vista ──
    def V(self): return QTransform(self.z, 0, 0, self.z, self.ox, self.oy)
    def mondo(self, p): return QPointF((p.x() - self.ox) / self.z, (p.y() - self.oy) / self.z)
    def _dillo(self):
        if self.t: self.t.centro = self.mondo(QPointF(self.width() / 2, self.height() / 2))
        self.vistaCambiata.emit(); self.update()

    @Slot(float, float, float)
    def zooma(self, k, x, y):
        z = max(.02, min(64, self.z * k)); k = z / self.z; self.ox = x - (x - self.ox) * k; self.oy = y - (y - self.oy) * k; self.z = z; self._dillo()
    @Slot(float)
    def zoomAl(self, k): self.zooma(k / self.z, self.width() / 2, self.height() / 2)
    @Slot(float, float)
    def sposta(self, dx, dy): self.ox += dx; self.oy += dy; self._dillo()

    @Slot()
    def adatta(self):
        r = QRectF()
        for t in self.t.d["tavole"]: r = r.united(QRectF(t["x"], t["y"], t["w"], t["h"]))
        self._mai = self.width() < 80; self._centra(r)
    @Slot()
    def adattaScelte(self): a = self.t.area(); self._centra(a) if self.t.sel and (a.width() or a.height()) else self.adatta()
    def _centra(self, r):
        if self.width() < 80 or r.isNull(): return
        g = RIGA if self.t._righelli else 0; w, h = self.width() - g - 72, self.height() - g - 84; self.z = max(.02, min(16, w / max(r.width(), 1), h / max(r.height(), 1))); self.ox = g + 36 + (w - r.width() * self.z) / 2 - r.x() * self.z; self.oy = g + 46 + (h - r.height() * self.z) / 2 - r.y() * self.z; self._dillo()

    @Slot(str, result="QVariantList")
    def postoTesto(self, i):
        """dove sta un testo sulla tela, per scriverci sopra: matrice, corpo, carattere…"""
        g = self.t.strada(i); o = self.t.trova(i)
        if g is None or not o: return []
        d, self.t.dentro = self.t.dentro, g; c = self.t.lista()[1]; self.t.dentro = d; return M(T(o["m"]) * c * self.V())

    # ── disegno ──
    def _rifai(self): self._img = None; self.update()

    def _figure(self, img, k, ox, oy, ogg, sfondo, zona=None):
        """ogg sull'immagine; k = punti veri per punto del disegno"""
        p = QPainter(img); p.setRenderHints(mo.BUONO)
        if zona is not None: p.setClipRect(zona)
        z = QRectF(zona if zona is not None else img.rect()); vedi = QRectF((z.x() - ox) / k, (z.y() - oy) / k, z.width() / k, z.height() / k)
        if sfondo:
            p.fillRect(z, self._fondo)
            for t in self.t.d["tavole"]:
                r = QRectF(t["x"] * k + ox, t["y"] * k + oy, t["w"] * k, t["h"] * k).toAlignedRect()
                if t["sfondo"]: p.fillRect(r, QColor(t["sfondo"]))
                else: p.fillRect(r, QColor("#FFFFFF")); p.setBrushOrigin(r.topLeft()); p.fillRect(r, quadretti()); p.setBrushOrigin(0, 0)
        p.translate(ox, oy); p.scale(k, k)
        x0, y0, x1, y1 = vedi.left(), vedi.top(), vedi.right(), vedi.bottom(); D = self._dove; C = mo._conti
        for o in ogg:                                   # dove sta ognuna si ricorda: con migliaia di figure la maggior parte si salta senza far conti
            d = D.get(o["id"])
            if not d or d[0] is not C.get(o["id"]) or d[1] != o["m"]:
                t = T(o["m"]); r = t.mapRect(mo.misura(o)); b = mo.bordo(o) * max(1, max(map(abs, o["m"][:4])) * 1.42) + 1; d = D[o["id"]] = (C[o["id"]], [*o["m"]], r.left() - b, r.top() - b, r.right() + b, r.bottom() + b)
            if d[2] < x1 and d[4] > x0 and d[3] < y1 and d[5] > y0: mo.disegna(p, o, True, None, self._scrive)
        if len(D) > 2 * len(self.t.d["ogg"]) + 200: D.clear()
        p.end()

    def paint(self, p):
        if not self.t or self.width() < 2: return
        d = self.window().effectiveDevicePixelRatio() if self.window() else 1; w, h = max(1, round(self.width() * d)), max(1, round(self.height() * d)); k = self.z * d; ox, oy = round(self.ox * d), round(self.oy * d); ora = (self.t.ver, w, h); q = self._come; F = QImage.Format.Format_RGB32; tutto = QRectF(0, 0, self.width(), self.height())
        if self._img is not None and q and q[0] == ora:
            if q[1:] == (k, ox, oy): p.drawImage(tutto, self._img); return
            if self._lento > 14:
                n = QImage(w, h, F); dx, dy = ox - q[2], oy - q[3]
                if q[1] == k and abs(dx) < w and abs(dy) < h:          # spostata: si tiene quello che c'è e si fa solo la striscia nuova
                    r = QPainter(n); r.drawImage(dx, dy, self._img); r.end(); R = mo.QRectF
                    if dx: self._figure(n, k, ox, oy, self.t.d["ogg"], True, R(0 if dx > 0 else w + dx, 0, abs(dx), h).toRect())
                    if dy: self._figure(n, k, ox, oy, self.t.d["ogg"], True, R(0, 0 if dy > 0 else h + dy, w, abs(dy)).toRect())
                    self._img, self._come = n, (ora, k, ox, oy); p.drawImage(tutto, n)
                else:                                                  # ingrandita: subito sfocata, un attimo dopo nitida
                    c = k / q[1]; p.fillRect(tutto, self._fondo); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.drawImage(QRectF((ox - q[2] * c) / d, (oy - q[3] * c) / d, w * c / d, h * c / d), self._img); self._fino.start()
                return
        i = QImage(w, h, F); via = time.perf_counter(); b = self.bande
        if b and b["come"] == (w, h, k, ox, oy):
            r = QPainter(i); r.drawImage(0, 0, b["giu"]); r.end(); self._figure(i, k, ox, oy, self.t.d["ogg"][b["da"]:b["a"]], False)
            if b["su"]: r = QPainter(i); r.drawImage(0, 0, b["su"]); r.end()
        elif b:
            o = self.t.d["ogg"]; g = QImage(w, h, F); self._figure(g, k, ox, oy, o[:b["da"]], True); s = None
            if b["a"] < len(o): s = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied); s.fill(0); self._figure(s, k, ox, oy, o[b["a"]:], False)
            b.update(giu=g, su=s, come=(w, h, k, ox, oy)); return self.paint(p)
        else: self._figure(i, k, ox, oy, self.t.d["ogg"], True); self._lento = (time.perf_counter() - via) * 1000
        self._img, self._come = i, (ora, k, ox, oy); p.drawImage(tutto, i)

    def in_mano(self, si=True):
        """mentre si trascina in un disegno pesante: fermo quello che sta sotto e sopra"""
        self.bande = None
        if si and self._lento > 14 and self.t.sel:
            s = {self.t.dentro[0]} if self.t.dentro else set(self.t.sel); i = [j for j, o in enumerate(self.t.d["ogg"]) if o["id"] in s]
            if i and i[-1] - i[0] < 400: self.bande = {"da": i[0], "a": i[-1] + 1, "come": None}
        if not si: self._img = None

    # ── agganci ──
    def prepara_agganci(self, senza=()):
        self.mire = ([], []); t = self.t
        if not t._aggancio: return
        v = self.V().inverted()[0].mapRect(QRectF(0, 0, self.width(), self.height())); c = t.lista()[1]; n = 0
        def una(r):
            for a, (x, y, s, e) in enumerate(((r.x(), r.width(), r.top(), r.bottom()), (r.y(), r.height(), r.left(), r.right()))): self.mire[a].extend(((x, s, e), (x + y / 2, s, e), (x + y, s, e)))
        for q in t.d["tavole"]: una(QRectF(q["x"], q["y"], q["w"], q["h"]))
        for g in t.d["guide"]["v"]: self.mire[0].append((g, None, None))
        for g in t.d["guide"]["o"]: self.mire[1].append((g, None, None))
        for o in reversed(t.lista()[0]):
            if n > 400: break
            if o["id"] in senza or not o["vis"]: continue
            r = mo.riquadro(o, T(o["m"]) * c)
            if r.intersects(v): una(r); n += 1

    def aggancia(self, xs, ys, mod=Qt.KeyboardModifier.NoModifier):
        """di quanto spostarsi perché un bordo o un centro cada su un altro.  Ctrl: niente agganci"""
        self.agganci = []; out = [0, 0]
        if not self.t._aggancio or mod & CT: return QPointF(0, 0)
        for a, val in enumerate((xs, ys)):
            m = VICINO / self.z; scelta = None
            for x in val:
                for y, s, e in self.mire[a]:
                    if abs(y - x) < m - 1e-9: m = abs(y - x); scelta = (y - x, y)
            if scelta: out[a] = scelta[0]; self.agganci += [(a, y, s, e) for y, s, e in self.mire[a] if abs(y - scelta[1]) < 1e-6][:12]
            elif self.t._griglia and val: g = self.t.d["passo"]; out[a] = min((round(x / g) * g - x for x in val[:1] + val[2:]), key=abs)
            elif val and self.z < 8: g = 96 / 50.8 if self.t.d["unita"] == "mm" else 1; out[a] = round(val[0] / g) * g - val[0]       # misure tonde: un punto, o mezzo millimetro
        return QPointF(*out)

    def punto(self, p, mod): d = self.aggancia([p.x()], [p.y()], mod); return p + d

    # ── cosa c'è sotto ──
    def sotto(self, p):
        l, c = self.t.lista(); q = self.mondo(p); r = 4 / self.z
        for dentro in (False, True):
            for o in reversed(l):
                if mo.tocco(o, T(o["m"]) * c, q, r, dentro): return o["id"]
        return ""

    def maniglia(self, p):
        """→ (tipo, numero) della maniglia sotto il mouse"""
        t = self.t.telaio()
        if not t or self.t._ar != "scegli": return None
        o = self.t.uno()
        if o and o["blocca"]: return None
        w, b = t[0] * self.V(), t[1]; g = giro(w, b); v = QLineF(g, p).length()
        if v < 9: return "ruota", 0
        if o and o["k"] == "rett" and (r := raggio(w, o)) is not None and QLineF(r, p).length() < 7: return "raggio", 0
        if o and o["k"] == "testo": quali = (0, 2, 4, 6)
        else: quali = range(8)
        L = QLineF(w.map(b.topLeft()), w.map(b.topRight())).length(), QLineF(w.map(b.topLeft()), w.map(b.bottomLeft())).length()
        for i in sorted(quali, key=lambda i: i % 2):
            x, y = MAN[i]
            if i % 2 and L[0 if i in (1, 5) else 1] < 34: continue
            if max(abs((q := w.map(QPointF(b.x() + b.width() * x, b.y() + b.height() * y)) - p).x()), abs(q.y())) < 7: return "scala", i
        return None

    def nodo(self, p):
        """→ (tracciato, punto, parte) con parte 0 il punto, 1 la maniglia prima, 2 quella dopo"""
        o = self.t.uno()
        if not o or o["k"] != "tracciato": return None
        w = T(o["m"]) * self.t.lista()[1] * self.V(); d, r = 8, None
        for a, b in self.t.nodi:
            n = o["sub"][a]["n"][b]
            for k in (1, 2):
                if n[2 * k:2 * k + 2] != n[:2] and (v := QLineF(w.map(QPointF(*n[2 * k:2 * k + 2])), p).length()) < d: d, r = v, (a, b, k)
        for a, s in enumerate(o["sub"]):
            for b, n in enumerate(s["n"]):
                if (v := QLineF(w.map(QPointF(n[0], n[1])), p).length()) < d: d, r = v, (a, b, 0)
        return r

    def sfuma(self):
        """i due capi della sfumatura, sulla tela"""
        o = self.t.uno(); v = o and o["riemp"]
        if not v or v["t"] == "pieno": return None
        b = mo.misura(o); w = T(v.get("gm") or mo.UNO) * QTransform(max(b.width(), 1e-3), 0, 0, max(b.height(), 1e-3), b.x(), b.y()) * T(o["m"]) * self.t.lista()[1]; return w.map(QPointF(*v["p"][:2])), w.map(QPointF(*v["p"][2:]))

    # ── mouse ──
    def hoverMoveEvent(self, e):
        p = e.position(); self.qui = p; t = self.t; a = t._ar; c = Qt.CursorShape.ArrowCursor
        if self.spazio or a == "mano": c = Qt.CursorShape.OpenHandCursor
        elif t._righelli and (p.x() < RIGA) != (p.y() < RIGA): c = Qt.CursorShape.SplitHCursor if p.x() < RIGA else Qt.CursorShape.SplitVCursor
        elif a == "scegli":
            m = self.maniglia(p)
            if m: c = Qt.CursorShape.PointingHandCursor if m[0] != "scala" else self.cursore(m[1])
            elif g := self.guida(p): c = Qt.CursorShape.SplitHCursor if g[0] == "v" else Qt.CursorShape.SplitVCursor
        elif a == "testo": c = Qt.CursorShape.IBeamCursor
        elif a == "nodi": c = Qt.CursorShape.PointingHandCursor if self.nodo(p) else Qt.CursorShape.ArrowCursor
        else: c = Qt.CursorShape.CrossCursor
        if self.cursor().shape() != c: self.setCursor(c)
        if self.sopra and (t.penna or t._righelli): self.sopra.update()

    def cursore(self, i):
        f, b = self.t.telaio(); w = f * self.V(); x, y = MAN[i]; q = w.map(QPointF(b.x() + b.width() * x, b.y() + b.height() * y)) - w.map(b.center()); g = math.degrees(math.atan2(q.y(), q.x())) % 180 if i % 2 else (45 if q.x() * q.y() > 0 else 135)
        return [Qt.CursorShape.SizeHorCursor, Qt.CursorShape.SizeFDiagCursor, Qt.CursorShape.SizeVerCursor, Qt.CursorShape.SizeBDiagCursor][round(g / 45) % 4]

    def guida(self, p):
        for k, v in (("v", p.x()), ("o", p.y())):
            for i, g in enumerate(self.t.d["guide"][k]):
                if abs(g * self.z + (self.ox if k == "v" else self.oy) - v) < 4: return k, i

    def tavola_sotto(self, p):
        for i, t in reversed(list(enumerate(self.t.d["tavole"]))):
            r = QRectF(t["x"] * self.z + self.ox, t["y"] * self.z + self.oy, t["w"] * self.z, t["h"] * self.z)
            for j, (x, y) in enumerate(MAN):
                if i == self.t.tav and abs(r.x() + r.width() * x - p.x()) < 8 and abs(r.y() + r.height() * y - p.y()) < 8: return i, j
            if r.adjusted(0, -22, 0, 0).contains(p): return i, None

    def mousePressEvent(self, e):
        self.forceActiveFocus(Qt.FocusReason.MouseFocusReason); p, m, t = e.position(), e.modifiers(), self.t; q = self.mondo(p); a = t._ar; e.accept(); self.agganci = []
        if self.az: return
        if e.button() == MZ or self.spazio or (a == "mano" and e.button() == SX): self.az = {"t": "mano", "p": p}; self.setCursor(Qt.CursorShape.ClosedHandCursor); return
        if e.button() == DX:
            if a in ("scegli", "nodi"):
                i = self.sotto(p)
                if i not in t.sel: t.sel = [i] if i else []; t.nodi = set(); t.cambiato.emit()
            self.menu.emit(p.x(), p.y()); return
        A = self.az = {"t": "", "p": p, "q": q, "mosso": False}
        if t._righelli and (p.x() < RIGA) != (p.y() < RIGA): k = "v" if p.x() < RIGA else "o"; t.segna(); t.d["guide"][k].append(q.x() if k == "v" else q.y()); A.update(t="guida", k=k, i=len(t.d["guide"][k]) - 1); return
        if a == "scegli": self._premi_scegli(p, q, m, A)
        elif a == "nodi": self._premi_nodi(p, q, m, A)
        elif a in FORME: self.prepara_agganci(); A.update(t="crea", k=a, q=self.punto(q, m))
        elif a == "matita": A.update(t="matita", pts=[(q.x(), q.y())])
        elif a == "penna": self._premi_penna(p, q, m, A)
        elif a == "testo":
            i = self.sotto(p); o = t.trova(i) if i else None
            if not o or o["k"] != "testo": t.segna(); o = t.testo_nuovo(q); t.aggiungi(o)
            t.sel = [o["id"]]; self.az = None; t._marn("scegli"); t.cambiato.emit(); t.scriviTesto.emit(o["id"])
        elif a == "contagocce":
            i = self.sotto(p); o = next((x for x in mo.tutte([t.trova(i)]) if x["k"] not in ("gruppo", "img")), None) if i else None; self.az = None
            if o:
                if t.sel and i not in t.sel: t._vesti("riemp", o["riemp"]); t._ch = "gocce"; [t._vesti(k, v) for k, v in (("contp", o["cont"]["p"]), ("contw", o["cont"]["w"]))]
                else: t.stile = {"riemp": mo.copia(o["riemp"]) if o["riemp"] else None, "cont": mo.copia(o["cont"])}; t.cambiato.emit()
                t._marn("scegli")
        elif a == "sfuma":
            o = t.uno()
            if not o or o["k"] in ("gruppo", "img"): i = self.sotto(p); self.az = None; t.sel = [i] if i else []; t.cambiato.emit(); return
            s = self.sfuma(); A.update(t="sfuma", capo=None)
            if s:
                for j in (1, 0):
                    if QLineF(self.V().map(s[j]), p).length() < 10: A["capo"] = j
        elif a == "tavola":
            r = self.tavola_sotto(p); self.az = None
            if r: self.prepara_agganci(); t.tav = r[0]; v = dict(t.d["tavole"][r[0]]); self.az = {**A, "t": "tavola", "man": r[1], "v": v, "con": [o["id"] for o in t.d["ogg"] if QRectF(v["x"], v["y"], v["w"], v["h"]).contains(mo.riquadro(o, T(o["m"])).center())] if r[1] is None else []}; t.cambiato.emit()
        self._ridi()

    def _ridi(self): self.sopra and self.sopra.update()

    def _premi_scegli(self, p, q, m, A):
        t = self.t; h = self.maniglia(p)
        if h:
            f, b = t.telaio(); s = t.scelti(); A.update(t=h[0], man=h[1], f=f, b=b, orig=[mo.copia(o) for o in s], c=t.lista()[1]); self.prepara_agganci(set(t.sel)); return
        i = self.sotto(p)
        if not i and t.dentro:
            d, s = t.dentro, t.sel; t.dentro = []; i = self.sotto(p)
            if i == d[0]: t.dentro = d; i = ""
            else: t.sel = []
        if not i and (g := self.guida(p)): t.segna(); A.update(t="guida", k=g[0], i=g[1]); return
        if not i: A.update(t="cornice", gia=[*t.sel] if m & SH else []); t.sel = [*A["gia"]]; t.cambiato.emit(); return
        if m & SH: t.sel = [x for x in t.sel if x != i] if i in t.sel else t.sel + [i]
        elif i not in t.sel: t.sel = [i]
        t.cambiato.emit()
        if t.sel: A.update(t="sposta")

    def _premi_nodi(self, p, q, m, A):
        t = self.t; n = self.nodo(p)
        if n:
            if n[2]: A.update(t="maniglia", n=n); return
            if m & SH: t.nodi = t.nodi ^ {n[:2]}
            elif n[:2] not in t.nodi: t.nodi = {n[:2]}
            A.update(t="nodi"); t.cambiato.emit(); return
        i = self.sotto(p)
        if i and i not in t.sel: t.sel = [i]; t.nodi = set(); t.cambiato.emit(); A.update(t="sposta"); return
        A.update(t="cornice", nodi=True, gia=set(t.nodi) if m & SH else set()); t.nodi = set(A["gia"]); t.cambiato.emit()

    def _premi_penna(self, p, q, m, A):
        t = self.t; self.prepara_agganci()
        if not t.penna:
            o = t.uno()                                                 # riprende da un capo di una linea aperta
            if o and o["k"] == "tracciato":
                w = T(o["m"]) * t.lista()[1] * self.V()
                for a, s in enumerate(o["sub"]):
                    for b in (0, len(s["n"]) - 1):
                        if not s["ch"] and QLineF(w.map(QPointF(*s["n"][b][:2])), p).length() < 9:
                            t.segna(); (o,), _, _ = t.mio(); s = o["sub"].pop(a); o["sub"].append(s); t.penna = o["id"]
                            if b == 0: s["n"] = [[n[0], n[1], n[4], n[5], n[2], n[3], n[6]] for n in reversed(s["n"])]
                            t.mossi([o]); A.update(t="penna", nuovo=False); t.fatto(); return
            q = self.punto(q, m); t.segna(); c = mo.copia(t.stile["cont"])
            if not c["p"]: c["p"] = mo.pieno("#101828")
            o = mo.figura("tracciato", riemp=None, cont=c, sub=[{"ch": False, "n": [[q.x(), q.y()] * 3 + [0]]}], reg=1); t.aggiungi(o)
            t.penna = o["id"]; A.update(t="penna", nuovo=True); t.fatto(True); return
        o = t.trova(t.penna); s = o["sub"][-1]; w = T(o["m"]) * t.lista()[1]
        if len(s["n"]) > 1 and QLineF((w * self.V()).map(QPointF(*s["n"][0][:2])), p).length() < 9: (o,), _, _ = t.mio([t.penna]); o["sub"][-1]["ch"] = True; t.mossi([o]); A.update(t="penna", nuovo=False, chiude=True); t.fatto(); return
        q = self._dritto(w.map(QPointF(*s["n"][-1][:2])), q) if m & SH else self.punto(q, m); l = w.inverted()[0].map(q); (o,), _, _ = t.mio([t.penna]); o["sub"][-1]["n"].append([l.x(), l.y()] * 3 + [0]); t.mossi([o]); A.update(t="penna", nuovo=True); t.fatto()

    @staticmethod
    def _dritto(a, b):
        d = b - a; g = round(math.atan2(d.y(), d.x()) / (math.pi / 4)) * math.pi / 4; l = d.x() * math.cos(g) + d.y() * math.sin(g); return a + QPointF(math.cos(g) * l, math.sin(g) * l)

    def mouseMoveEvent(self, e):
        A, p, m, t = self.az, e.position(), e.modifiers(), self.t; self.qui = p
        if not A: return
        if A["t"] == "mano": self.sposta(p.x() - A["p"].x(), p.y() - A["p"].y()); A["p"] = p; return
        if not A["mosso"] and QLineF(p, A["p"]).length() < 3: return
        primo = not A["mosso"]; A["mosso"] = True; q = self.mondo(p); f = getattr(self, "_muovi_" + A["t"], None)
        if f: f(A, p, q, m, primo)
        self._ridi()

    def _muovi_guida(self, A, p, q, m, primo): self.t.d["guide"][A["k"]][A["i"]] = round(q.x() if A["k"] == "v" else q.y(), 0 if self.z < 4 else 1); self.t.cambiato.emit()

    def _muovi_cornice(self, A, p, q, m, primo):
        t = self.t; r = A["r"] = QRectF(A["q"], q).normalized(); l, c = t.lista()
        if A.get("nodi"):
            o = t.uno()
            if o and o["k"] == "tracciato": w = T(o["m"]) * c; t.nodi = A["gia"] | {(a, b) for a, s in enumerate(o["sub"]) for b, n in enumerate(s["n"]) if r.contains(w.map(QPointF(n[0], n[1])))}
        else:
            def dentro(o): b = mo.riquadro(o, T(o["m"]) * c); return r.contains(b.center()) and r.adjusted(-1e-6, -1e-6, 1e-6, 1e-6).intersects(b.adjusted(-1e-6, -1e-6, 1e-6, 1e-6)) or r.contains(b)
            s = [o["id"] for o in l if o["vis"] and not o["blocca"] and dentro(o)]; t.sel = A["gia"] + [x for x in s if x not in A["gia"]]
        t.cambiato.emit()

    def _muovi_sposta(self, A, p, q, m, primo):
        t = self.t
        if primo:
            t.segna(); t._f_duplica(0, 0) if m & AL else None; A["da"] = {o["id"]: [*o["m"]] for o in t.scelti()}; A["r"] = t.area(); A["c"] = t.lista()[1].inverted()[0]; self.prepara_agganci(set(t.sel)); self.in_mano(); t.struttura.emit() if m & AL else None
        d = q - A["q"]
        if m & SH: d = QPointF(d.x(), 0) if abs(d.x()) > abs(d.y()) else QPointF(0, d.y())
        r = A["r"].translated(d); g = self.aggancia([r.left(), r.center().x(), r.right()], [r.top(), r.center().y(), r.bottom()], m); d += QPointF(0 if m & SH and not d.x() else g.x(), 0 if m & SH and not d.y() else g.y()); i = A["c"]; k = i.map(d) - i.map(QPointF(0, 0)); ogg, _, _ = t.mio()
        for o in ogg: a = A["da"][o["id"]]; o["m"][4], o["m"][5] = a[4] + k.x(), a[5] + k.y()
        t.mossi(); t.fatto()

    def _da_capo(self, A):
        """le figure in mano com'erano all'inizio del gesto"""
        ogg, c, _ = self.t.mio()
        for o, v in zip(ogg, A["orig"]): o.clear(); o.update(mo.copia(v))
        return ogg, c

    def _muovi_scala(self, A, p, q, m, primo):
        t = self.t
        if primo: t.segna(); self.in_mano()
        f, b = A["f"], A["b"]; x, y = MAN[A["man"]]; uno = A["orig"][0]; ang = A["man"] % 2 == 0; prop = ang and ((len(A["orig"]) > 1 or uno["k"] in ("gruppo", "img", "testo")) != bool(m & SH)); mezzo = bool(m & AL)
        if mo.diritta(f): q = q + self.aggancia([q.x()] if x != .5 else [], [q.y()] if y != .5 else [], m)
        l = f.inverted()[0].map(q); a = b.center() if mezzo else QPointF(b.x() + b.width() * (1 - x), b.y() + b.height() * (1 - y)); h = QPointF(b.x() + b.width() * x, b.y() + b.height() * y); D = lambda n, d: n / d if abs(d) > 1e-6 else 1
        sx = D(l.x() - a.x(), h.x() - a.x()) if x != .5 else 1; sy = D(l.y() - a.y(), h.y() - a.y()) if y != .5 else 1
        if prop: k = max(abs(sx), abs(sy)); sx, sy = math.copysign(k, sx), math.copysign(k, sy)
        elif not ang and m & SH: sx = sy = sx if x != .5 else sy
        K = lambda s: math.copysign(max(abs(s), 1e-3), s); w = f.inverted()[0] * QTransform.fromTranslate(-a.x(), -a.y()) * QTransform.fromScale(K(sx), K(sy)) * QTransform.fromTranslate(a.x(), a.y()) * f; ogg, c = self._da_capo(A); t.applica(w, ogg, c); t.fatto()

    def _muovi_ruota(self, A, p, q, m, primo):
        t = self.t
        if primo: t.segna(); self.in_mano()
        c0 = A["f"].map(A["b"].center()); su = A["f"].map(QPointF(A["b"].center().x(), A["b"].y())) - c0 if A["b"].height() > 1e-6 else QPointF(0, -1); g0 = math.degrees(math.atan2(A["f"].m12(), A["f"].m11())); d = q - c0; g = math.degrees(math.atan2(d.y(), d.x()) - math.atan2(su.y(), su.x()))
        v = g0 + g; s = 15 if m & SH else 90
        if m & SH or abs(v - round(v / 90) * 90) < 1.5: v = round(v / s) * s
        w = QTransform.fromTranslate(-c0.x(), -c0.y()); r = QTransform(); r.rotate(v - g0); A["gradi"] = (v + 180) % 360 - 180; ogg, c = self._da_capo(A); t.applica(w * r * QTransform.fromTranslate(c0.x(), c0.y()), ogg, c); t.fatto()

    def _muovi_raggio(self, A, p, q, m, primo):
        t = self.t
        if primo: t.segna()
        l = A["f"].inverted()[0].map(q); (o,), _, _ = t.mio(); o["r"] = max(0, min(o["w"] / 2, o["h"] / 2, max(l.x(), l.y()))); t.mossi([o]); t.fatto()

    def _muovi_crea(self, A, p, q, m, primo):
        t = self.t
        if primo: t.segna(); A["id"] = None
        a = A["q"]; q = self._dritto(a, q) if m & SH and A["k"] == "linea" else self.punto(q, m); w, h = q.x() - a.x(), q.y() - a.y()
        if m & SH and A["k"] != "linea": k = max(abs(w), abs(h)); w, h = math.copysign(k, w), math.copysign(k, h)
        if A["id"]: _, _, l = t.mio([A["id"]]); l[:] = [o for o in l if o["id"] != A["id"]]
        o = self.nuova(A["k"], QPointF(a.x() - w, a.y() - h) if m & AL else a, QPointF(a.x() + w, a.y() + h))
        if A["id"]: o["id"] = A["id"]
        A["id"] = o["id"]; t.aggiungi(o); t.fatto(primo)

    def nuova(self, k, a, b):
        t = self.t; s = mo.copia(t.stile)
        if k == "linea":
            if not s["cont"]["p"]: s["cont"]["p"] = mo.pieno("#101828")
            return mo.figura("tracciato", riemp=None, cont=s["cont"], sub=[{"ch": False, "n": [[a.x(), a.y()] * 3 + [0], [b.x(), b.y()] * 3 + [0]]}], reg=1)
        if not s["riemp"] and not s["cont"]["p"]: s["riemp"] = mo.pieno("#1F7CF0")
        r = QRectF(a, b).normalized(); x = {"rett": {"r": 0.0}, "ell": {}, "poli": {"r": 0.0, "lati": t.lati["poli"]}, "stella": {"r": 0.0, "lati": t.lati["stella"], "dentro": .5}}[k]; return mo.figura(k, m=[1, 0, 0, 1, r.x(), r.y()], w=max(.5, r.width()), h=max(.5, r.height()), **x, **s)

    def _muovi_matita(self, A, p, q, m, primo): A["pts"].append((q.x(), q.y()))

    def _muovi_penna(self, A, p, q, m, primo):
        t = self.t; o = t.trova(t.penna)
        if not o: return
        (o,), c, _ = t.mio([t.penna]); w = T(o["m"]) * c; s = o["sub"][-1]; n = s["n"][0 if A.get("chiude") else -1]
        if m & SH: q = self._dritto(w.map(QPointF(n[0], n[1])), q)
        l = w.inverted()[0].map(q)
        if A.get("chiude"): n[2:4] = [2 * n[0] - l.x(), 2 * n[1] - l.y()]
        else:
            n[4:6] = [l.x(), l.y()]
            if A["nuovo"] and not m & AL: n[2:4] = [2 * n[0] - l.x(), 2 * n[1] - l.y()]; n[6] = 1
        t.mossi([o]); t.fatto()

    def _muovi_nodi(self, A, p, q, m, primo):
        t = self.t
        if primo: t.segna(); A["orig"] = [mo.copia(t.uno())]; self.prepara_agganci(set(t.sel)); self.in_mano()
        ogg, c = self._da_capo(A); o = ogg[0]; w = T(o["m"]) * c; d = q - A["q"]; n0 = o["sub"][min(t.nodi)[0]]["n"][min(t.nodi)[1]] if t.nodi else None
        if m & SH: d = QPointF(d.x(), 0) if abs(d.x()) > abs(d.y()) else QPointF(0, d.y())
        if n0:
            v = w.map(QPointF(n0[0], n0[1])) + d
            for s in o["sub"]:
                for i, n in enumerate(s["n"]):
                    if len(t.nodi) == 1 and n is not n0 and self.t._aggancio: z = w.map(QPointF(n[0], n[1])); primo and (self.mire[0].append((z.x(), z.y(), z.y())), self.mire[1].append((z.y(), z.x(), z.x())))
            d += self.aggancia([v.x()], [v.y()], m)
        i = w.inverted()[0]; k = i.map(d) - i.map(QPointF(0, 0))
        for a, b in t.nodi: n = o["sub"][a]["n"][b]; n[:6] = [n[0] + k.x(), n[1] + k.y(), n[2] + k.x(), n[3] + k.y(), n[4] + k.x(), n[5] + k.y()]
        t.mossi([o]); t.fatto()

    def _muovi_maniglia(self, A, p, q, m, primo):
        t = self.t
        if primo: t.segna()
        (o,), c, _ = t.mio(); a, b, k = A["n"]; n = o["sub"][a]["n"][b]; w = T(o["m"]) * c
        if m & SH: q = self._dritto(w.map(QPointF(n[0], n[1])), q)
        l = w.inverted()[0].map(q); n[2 * k:2 * k + 2] = [l.x(), l.y()]
        if m & AL: n[6] = 0
        if n[6]:                                                        # punto morbido: l'altra maniglia resta in fila, lunga com'era
            j = 3 - k; g = math.dist(n[:2], n[2 * j:2 * j + 2]); v = math.dist(n[:2], (l.x(), l.y())) or 1; n[2 * j:2 * j + 2] = [n[0] - (l.x() - n[0]) / v * g, n[1] - (l.y() - n[1]) / v * g]
        t.mossi([o]); t.fatto()

    def _muovi_sfuma(self, A, p, q, m, primo):
        t = self.t; o = t.uno()
        if primo: t.segna(); s = self.sfuma(); A["ab"] = list(s) if s and A["capo"] is not None else [A["q"], q]
        A["ab"][1 if A["capo"] is None else A["capo"]] = q; (o,), c, _ = t.mio(); b = mo.misura(o); i = (QTransform(max(b.width(), 1e-3), 0, 0, max(b.height(), 1e-3), b.x(), b.y()) * T(o["m"]) * c).inverted()[0]; v = o["riemp"]
        if not v or v["t"] == "pieno": x = v or mo.pieno("#1F7CF0"); v = {"t": "lin", "s": [[0, x["c"], x["a"]], [1, QColor(x["c"]).lighter(165).name(), x["a"]]]}
        a, z = A["ab"]
        if v["t"] == "rad":                                             # resta un cerchio anche in una forma larga e bassa
            r = QLineF(a, z).length(); o["riemp"] = {**v, "p": [0, 0, 1, 0], "gm": M(QTransform(r, 0, 0, r, a.x(), a.y()) * i)}
        else: d = z - a; o["riemp"] = {**v, "p": [0, 0, 1, 0], "gm": M(QTransform(d.x(), d.y(), -d.y(), d.x(), a.x(), a.y()) * i)}
        t.mossi([o]); t.fatto()

    def _muovi_tavola(self, A, p, q, m, primo):
        t = self.t
        if primo: t.segna(); A["da"] = {o["id"]: [*o["m"]] for o in t.d["ogg"] if o["id"] in set(A["con"])}
        v, k = A["v"], t.d["tavole"][t.tav]; d = q - A["q"]
        if A["man"] is None:
            s = {(v["x"] + a * v["w"]) for a in (0, .5, 1)}, {(v["y"] + a * v["h"]) for a in (0, .5, 1)}; mie = self.mire; self.mire = tuple([y for y in mie[a] if y[0] not in s[a]] for a in (0, 1)) if primo else mie
            d += self.aggancia([v["x"] + d.x(), v["x"] + v["w"] / 2 + d.x(), v["x"] + v["w"] + d.x()], [v["y"] + d.y(), v["y"] + v["h"] / 2 + d.y(), v["y"] + v["h"] + d.y()], m); k["x"], k["y"] = v["x"] + d.x(), v["y"] + d.y(); g, t.dentro = t.dentro, []
            for o in t.mio(A["con"])[0]: a = A["da"][o["id"]]; o["m"][4], o["m"][5] = a[4] + d.x(), a[5] + d.y()
            t.dentro = g
        else:
            x, y = MAN[A["man"]]; R = lambda n: round(n)
            if x == 0: k["x"] = R(min(v["x"] + d.x(), v["x"] + v["w"] - 1)); k["w"] = v["x"] + v["w"] - k["x"]
            elif x == 1: k["w"] = max(1, R(v["w"] + d.x()))
            if y == 0: k["y"] = R(min(v["y"] + d.y(), v["y"] + v["h"] - 1)); k["h"] = v["y"] + v["h"] - k["y"]
            elif y == 1: k["h"] = max(1, R(v["h"] + d.y()))
        t.fatto(primo)

    def mouseReleaseEvent(self, e):
        A, self.az = self.az, None; t = self.t; self.agganci = []
        if not A: return
        p, m = e.position(), e.modifiers(); q = self.mondo(p); k = A["t"]; self.in_mano(False)
        if k == "mano": self.unsetCursor()
        elif k == "guida":
            g = t.d["guide"][A["k"]]
            if (p.x() if A["k"] == "v" else p.y()) < RIGA and t._righelli: g.pop(A["i"])
            t.fatto()
        elif k == "crea":
            if not A["mosso"]:
                t.segna(); w = t.d["tavole"][t.tav]; l = max(8, round(min(w["w"], w["h"]) / 5)); a = A["q"]; o = self.nuova(A["k"], a, a + QPointF(l, 0 if A["k"] == "linea" else l)); t.aggiungi(o)
            t._marn("scegli"); t.fatto(True)
        elif k == "matita" and len(A["pts"]) > 2:
            s = mo.liscia(A["pts"], 2.2 / self.z)
            if s:
                t.segna(); c = mo.copia(t.stile["cont"])
                if not c["p"]: c["p"] = mo.pieno("#101828")
                c.update(capo=1, giunto=1); t.aggiungi(mo.figura("tracciato", riemp=None, cont=c, sub=s, reg=1)); t.fatto(True)
        elif k == "penna" and A.get("chiude"): t.finisci_penna(); t._marn("scegli")
        elif k == "sposta" and not A["mosso"] and not m & SH and len(t.sel) > 1: t.sel = [i] if (i := self.sotto(p)) else t.sel; t.cambiato.emit()
        elif k in ("sposta", "scala", "ruota", "tavola", "nodi") and A["mosso"]: t._ch = None; t.struttura.emit() if k == "tavola" else None
        self.update(); self._ridi()
    def mouseUngrabEvent(self): self.az = None; self.agganci = []; self.in_mano(False); self.update()

    def mouseDoubleClickEvent(self, e):
        t = self.t; p = e.position()
        if t.penna: t.finisci_penna(); t._marn("scegli"); return
        if e.button() != SX: return
        if t._ar == "tavola" or t._ar in FORME: return self.mousePressEvent(e)
        i = self.sotto(p); o = t.trova(i) if i else None
        if t._ar == "nodi" and o and o["k"] == "tracciato" and i in t.sel:
            if (n := self.nodo(p)) and not n[2]: t.nodi = {n[:2]}; t._nodo("angolo" if o["sub"][n[0]]["n"][n[1]][6] or o["sub"][n[0]]["n"][n[1]][2:4] != o["sub"][n[0]]["n"][n[1]][:2] else "liscio"); return
            self.aggiungi_nodo(o, p); return
        if not o or t._ar != "scegli": return
        if o["k"] == "gruppo": t.dentro = t.dentro + [i]; t.aperti.add(i); t.sel = [j] if (j := self.sotto(p)) else []; t.struttura.emit(); t.cambiato.emit()
        elif o["k"] == "testo": t.scriviTesto.emit(i)
        elif o["k"] == "tracciato": t._marn("nodi")
        elif o["k"] != "img": t.avviso.emit("Per muovere i punti di questa forma premi «Modifica i punti».", "")

    def aggiungi_nodo(self, o, p):
        """un punto in più dove si è fatto doppio clic"""
        w = T(o["m"]) * self.t.lista()[1] * self.V(); d, r = 10, None
        for a, s in enumerate(o["sub"]):
            n = s["n"]
            for b in range(len(n) if s["ch"] else len(n) - 1):
                x, y = n[b], n[(b + 1) % len(n)]; c = [(w.map(QPointF(*q)).x(), w.map(QPointF(*q)).y()) for q in (x[:2], x[4:6], y[2:4], y[:2])]
                for i in range(1, 40):
                    z = mo._bez(c, i / 40)
                    if (v := math.dist(z, (p.x(), p.y()))) < d: d, r = v, (a, b, i / 40)
        if not r: return
        self.t.segna(); (o,), _, _ = self.t.mio(); a, b, i = r; n = o["sub"][a]["n"]
        if n[b][4:6] == n[b][:2] and n[(b + 1) % len(n)][2:4] == n[(b + 1) % len(n)][:2]: i = 3 * i * i - 2 * i ** 3        # su un tratto dritto _bez non va a passo costante
        n.insert(b + 1, mo.spezza(n[b], n[(b + 1) % len(n)], i)); self.t.nodi = {(a, b + 1)}; self.t.mossi([o]); self.t.fatto()

    def wheelEvent(self, e):
        d, a, p = e.pixelDelta(), e.angleDelta(), e.position(); e.accept(); x, y = (d.x(), d.y()) if not d.isNull() else (a.x() / 2, a.y() / 2)
        if e.modifiers() & CT: self.zooma(math.exp((y or x) * (.01 if not d.isNull() else .0035)), p.x(), p.y())
        elif e.modifiers() & SH and not x: self.sposta(y, 0)
        else: self.sposta(x, y)

    # ── tasti ──  (le lettere degli arnesi stanno nel QML)
    def keyPressEvent(self, e):
        K, k, t = Qt.Key, e.key(), self.t; v = {K.Key_Left: (-1, 0), K.Key_Right: (1, 0), K.Key_Up: (0, -1), K.Key_Down: (0, 1)}.get(k)
        if v and not e.modifiers() & (CT | AL): s = 10 if e.modifiers() & SH else 1; t.sposta_di(v[0] * s, v[1] * s) if t.sel else self.sposta(-v[0] * 40 * s, -v[1] * 40 * s)
        elif k in (K.Key_Delete, K.Key_Backspace): t.togli_punto() if t.penna else t.fai("elimina")
        elif k == K.Key_Escape: t.esci()
        elif k in (K.Key_Return, K.Key_Enter):
            o = t.uno()
            if t.penna: t.finisci_penna(); t._marn("scegli")
            elif o and o["k"] == "testo": t.scriviTesto.emit(o["id"])
            elif o and o["k"] == "gruppo": t.dentro = t.dentro + [o["id"]]; t.aperti.add(o["id"]); t.sel = [o["figli"][-1]["id"]]; t.struttura.emit(); t.cambiato.emit()
            elif o and o["k"] == "tracciato": t._marn("nodi")
        elif k == K.Key_Space:
            if not e.isAutoRepeat(): self.spazio = True; self.setCursor(Qt.CursorShape.OpenHandCursor)
        elif k in (K.Key_PageDown, K.Key_PageUp) and not e.modifiers(): t.vicino(-1 if k == K.Key_PageDown else 1)
        else: e.ignore(); return
        e.accept()
    def keyReleaseEvent(self, e):
        if e.key() == Qt.Key.Key_Space and not e.isAutoRepeat(): self.spazio = False; self.unsetCursor()
        else: e.ignore()
    def focusOutEvent(self, e): self.spazio = False; self._mk(False)
    def focusInEvent(self, e): self._mk(e.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason))
    def _mk(self, v): self._tasti = v; self.tastiCambiati.emit()
    conTasti = Property(bool, lambda s: s._tasti, notify=tastiCambiati)          # ci si è arrivati con Tab: si vede il bordo

    def dragEnterEvent(self, e): e.setAccepted(e.mimeData().hasUrls() or e.mimeData().hasImage())
    def dropEvent(self, e):
        c, self.t.centro = self.t.centro, self.mondo(e.position())
        for u in e.mimeData().urls()[:10]: u.isLocalFile() and self.t.immagineDa(u.toLocalFile())
        self.t.centro = c; e.accept()


def giro(w, b):
    """la maniglia per girare: sopra il lato di sopra"""
    c, a = w.map(b.center()), w.map(QPointF(b.center().x(), b.y())); d = a - c; l = math.hypot(d.x(), d.y())
    if l < 1: x = w.map(QPointF(b.x(), b.y())) - w.map(QPointF(b.x() + 1, b.y())); d = QPointF(-x.y(), x.x()); l = math.hypot(d.x(), d.y()) or 1
    return a + d / l * 24


def raggio(w, o):
    l = min(o["w"], o["h"])
    if QLineF(w.map(QPointF(0, 0)), w.map(QPointF(l, 0))).length() < 44: return None
    k = math.hypot(w.m11(), w.m12()) or 1; r = max(min(o["r"], l / 2), min(13 / k, l / 2)); return w.map(QPointF(r, r))


_q = None
def quadretti():
    global _q
    if _q is None: _q = QPixmap(16, 16); _q.fill(QColor("#FFFFFF")); p = QPainter(_q); p.fillRect(0, 0, 8, 8, QColor("#E4E9F1")); p.fillRect(8, 8, 8, 8, QColor("#E4E9F1")); p.end()
    return _q


class Sopra(QQuickPaintedItem):
    cambiata = Signal()

    def __init__(self, parent=None):
        super().__init__(parent); self.a = None; self._c = {"accento": "#1F7CF0", "carta": "#FFFFFF", "testo": "#4B5668", "riga": "#DFE8F3", "scuro": False}; self.setAntialiasing(True); self.nomi = {}
    def _mt(self, a): self.a = a; a.sopra = self; a.vistaCambiata.connect(self.update); a.traCambiato.connect(self._lega); self._lega(); self.cambiata.emit()
    def _lega(self):
        if self.a.t and not getattr(self, "_l", False): self._l = True; self.a.t.cambiato.connect(self.update); self.a.t.vista.connect(self.update)
    tela = Property(QObject, lambda s: s.a, _mt, notify=cambiata)
    def _mc(self, c): self._c = c.toVariant() if hasattr(c, "toVariant") else c; self.update(); self.cambiata.emit()
    colori = Property("QVariantMap", lambda s: s._c, _mc, notify=cambiata)

    def paint(self, p):
        a = self.a; t = a and a.t
        if not t or self.width() < 2: return
        C = self._c; acc = QColor(C["accento"]); A = a.az or {}; V = a.V(); W, H = self.width(), self.height(); p.setRenderHint(QPainter.RenderHint.Antialiasing); f = QFont("Manrope"); f.setPixelSize(11); f.setWeight(QFont.Weight.DemiBold); p.setFont(f)
        def penna(c, w=1.0, s=Qt.PenStyle.SolidLine): p.setPen(QPen(c, w, s))
        # tavole: nome e bordo; la griglia sta solo sopra
        for i, v in enumerate(t.d["tavole"]):
            r = V.mapRect(QRectF(v["x"], v["y"], v["w"], v["h"])); qui = i == t.tav and t._ar == "tavola"
            if not r.adjusted(0, -24, 0, 0).intersects(QRectF(0, 0, W, H)): continue
            if t._griglia: self._griglia(p, r, v, V, acc)
            p.setBrush(Qt.BrushStyle.NoBrush); penna(acc if qui else QColor(20, 40, 80, 60) if not C["scuro"] else QColor(255, 255, 255, 40), 2 if qui else 1); p.drawRect(r)
            penna(acc if i == t.tav and len(t.d["tavole"]) > 1 else QColor(C["testo"])); p.drawText(QRectF(r.x(), r.y() - 21, max(60, r.width()), 16), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, QFontMetricsF(f).elidedText(v["nome"] or f"{C.get('tavola', '')} {i + 1}", Qt.TextElideMode.ElideRight, max(60, r.width())))
            if qui: [self._man(p, QPointF(r.x() + r.width() * x, r.y() + r.height() * y), acc) for x, y in MAN]
        gu = QColor("#E8590C")
        for g in t.d["guide"]["v"]: penna(gu, 1); x = round(g * a.z + a.ox) + .5; p.drawLine(QPointF(x, 0), QPointF(x, H))
        for g in t.d["guide"]["o"]: penna(gu, 1); y = round(g * a.z + a.oy) + .5; p.drawLine(QPointF(0, y), QPointF(W, y))
        if not a._scrive: self._scelte(p, t, a, A, V, acc, penna)
        if A.get("t") == "cornice" and A.get("r"): penna(acc, 1); p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 34)); p.drawRect(V.mapRect(A["r"]))
        if A.get("t") == "matita" and len(A["pts"]) > 1: penna(acc, 2); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPolyline(QPolygonF([V.map(QPointF(*q)) for q in A["pts"]]))
        if A.get("t") == "sfuma" or t._ar == "sfuma":
            if s := a.sfuma(): x, y = map(V.map, s); penna(QColor(255, 255, 255, 220), 4); p.drawLine(x, y); penna(acc, 2); p.drawLine(x, y); [self._man(p, q, acc, True) for q in (x, y)]
        # agganci: una riga da una figura all'altra
        r = t.area() if a.agganci and t.sel else None; penna(QColor("#DB3F78"), 1)
        for k, v, s, e in a.agganci:
            if s is None: s = e = (r.center().y() if k == 0 else r.center().x()) if r else 0
            lo, hi = (min(s, r.top() if k == 0 else r.left()), max(e, r.bottom() if k == 0 else r.right())) if r else (s, e); p.drawLine(V.map(QPointF(v, lo) if k == 0 else QPointF(lo, v)), V.map(QPointF(v, hi) if k == 0 else QPointF(hi, v)))
        if A.get("mosso") and A.get("t") in ("crea", "scala", "ruota", "tavola") and (t.sel or A["t"] == "tavola"):
            u = 25.4 / 96 if t.d["unita"] == "mm" else 1; g, b = t.telaio() or (None, None); q = t.d["tavole"][t.tav]
            s = f"{A['gradi']:.0f}°" if A["t"] == "ruota" and "gradi" in A else f"{q['w'] * u:.0f} × {q['h'] * u:.0f}" if A["t"] == "tavola" else f"{b.width() * math.hypot(g.m11(), g.m12()) * u:.{int(u < 1)}f} × {b.height() * math.hypot(g.m21(), g.m22()) * u:.{int(u < 1)}f}" if g else ""
            if s: w = QFontMetricsF(f).horizontalAdvance(s) + 16; r = QRectF(min(a.qui.x() + 14, W - w - 4), min(a.qui.y() + 18, H - 26), w, 22); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#1C2430")); p.drawRoundedRect(r, 8, 8); penna(QColor("#FFFFFF")); p.drawText(r, Qt.AlignmentFlag.AlignCenter, s)
        if t._righelli: self._righelli(p, t, a, W, H, C, penna)

    @staticmethod
    def _man(p, q, c, tondo=False, piena=False, l=4.5):
        p.setPen(QPen(c, 1.5)); p.setBrush(c if piena else QColor("#FFFFFF")); r = QRectF(q.x() - l, q.y() - l, 2 * l, 2 * l); p.drawEllipse(r) if tondo else p.drawRoundedRect(r, 2, 2)

    def _griglia(self, p, r, v, V, acc):
        g = self.a.t.d["passo"]; k = 1
        while g * k * self.a.z < 7: k *= 5 if k in (1, 10, 100, 1000) else 2
        g *= k; s = r.intersected(QRectF(0, 0, self.width(), self.height())); q = self.a.mondo; a, b = q(s.topLeft()), q(s.bottomRight())
        for forte in (False, True):
            p.setPen(QPen(QColor(acc.red(), acc.green(), acc.blue(), 70 if forte else 34), 1)); l = []
            for i in range(math.ceil(a.x() / g), math.floor(b.x() / g) + 1):
                if (i % 5 == 0) == forte: x = round(i * g * self.a.z + self.a.ox) + .5; l.append(QLineF(x, s.top(), x, s.bottom()))
            for i in range(math.ceil(a.y() / g), math.floor(b.y() / g) + 1):
                if (i % 5 == 0) == forte: y = round(i * g * self.a.z + self.a.oy) + .5; l.append(QLineF(s.left(), y, s.right(), y))
            p.drawLines(l)

    def _scelte(self, p, t, a, A, V, acc, penna):
        l, c = t.lista(); s = t.scelti(); no = Qt.BrushStyle.NoBrush; p.setBrush(no)
        if t.dentro and (g := t.trova(t.dentro[-1])): d, t.dentro = t.dentro, t.dentro[:-1]; w = T(g["m"]) * t.lista()[1] * V; t.dentro = d; penna(QColor(acc.red(), acc.green(), acc.blue(), 130), 1, Qt.PenStyle.DashLine); p.drawPolygon(w.map(QPolygonF(mo.misura(g).adjusted(-3 / a.z, -3 / a.z, 3 / a.z, 3 / a.z))))
        if t._ar in ("nodi", "penna") and (len(s) == 1 and s[0]["k"] == "tracciato"):
            o = s[0]; w = T(o["m"]) * c * V; penna(acc, 1.2); p.drawPath(w.map(mo.forma(o))); P = lambda n, i: w.map(QPointF(n[i], n[i + 1])); vivi = t.nodi or ({(len(o["sub"]) - 1, len(o["sub"][-1]["n"]) - 1)} if t.penna else set())
            for i, j in vivi:
                if j < len(o["sub"][i]["n"]):
                    n = o["sub"][i]["n"][j]
                    for k in (2, 4):
                        if n[k:k + 2] != n[:2]: penna(acc, 1); p.drawLine(P(n, 0), P(n, k)); self._man(p, P(n, k), acc, True, l=3.5)
            for i, x in enumerate(o["sub"]):
                for j, n in enumerate(x["n"]):
                    q = P(n, 0)
                    if -9 < q.x() < self.width() + 9 and -9 < q.y() < self.height() + 9: self._man(p, q, acc, bool(n[6]), (i, j) in vivi, 4)
            if t.penna and not A and (n := o["sub"][-1]["n"]):
                h = QPainterPath(P(n[-1], 0)); h.cubicTo(P(n[-1], 4), a.qui, a.qui); penna(QColor(acc.red(), acc.green(), acc.blue(), 150), 1.2); p.setBrush(no); p.drawPath(h)
                if len(n) > 1 and QLineF(P(n[0], 0), a.qui).length() < 9: penna(acc, 2); p.drawEllipse(P(n[0], 0), 8, 8)
            return
        if not s: return
        penna(acc, 1)
        if len(s) <= 300:
            for o in s:
                w = T(o["m"]) * c * V
                if o["k"] in ("gruppo", "testo", "img") or len(s) > 40: p.drawPolygon(w.map(QPolygonF(mo.misura(o)))) if len(s) > 1 else None
                else: p.drawPath(w.map(mo.forma(o)))
        f, b = t.telaio(); w = f * V; q = w.map(QPolygonF(b)); penna(acc, 1.4); p.drawPolygon(q)
        if t._ar != "scegli" or A.get("t") in ("sposta", "crea") and A.get("mosso"): return
        if len(s) == 1 and s[0]["blocca"]: return
        g = giro(w, b); m = w.map(QPointF(b.center().x(), b.y())); penna(acc, 1); p.drawLine(m, g); self._man(p, g, acc, True, l=5); L = QLineF(w.map(b.topLeft()), w.map(b.topRight())).length(), QLineF(w.map(b.topLeft()), w.map(b.bottomLeft())).length()
        for i, (x, y) in enumerate(MAN):
            if i % 2 and (L[0 if i in (1, 5) else 1] < 34 or (len(s) == 1 and s[0]["k"] == "testo")): continue
            self._man(p, w.map(QPointF(b.x() + b.width() * x, b.y() + b.height() * y)), acc)
        if len(s) == 1 and s[0]["k"] == "rett" and (r := raggio(w, s[0])) is not None: self._man(p, r, acc, True, True, 4)

    def _righelli(self, p, t, a, W, H, C, penna):
        u = 96 / 25.4 if t.d["unita"] == "mm" else 1; z = a.z * u; g = 10.0 ** math.floor(math.log10(60 / z)); g *= next(k for k in (1, 2, 5, 10) if g * k * z >= 50); carta, testo = QColor(C["carta"]), QColor(C["testo"]); fili = QColor(testo); fili.setAlpha(110)
        r = V = None; s = t.area() if t.sel else None; f = QFont("Manrope"); f.setPixelSize(9); f.setWeight(QFont.Weight.DemiBold); p.setFont(f); p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for oriz in (True, False):
            o, L = (a.ox, W) if oriz else (a.oy, H); p.fillRect(QRectF(0, 0, W, RIGA) if oriz else QRectF(0, 0, RIGA, H), carta)
            if s:
                i, j = (s.left(), s.right()) if oriz else (s.top(), s.bottom()); i, j = i * a.z + o, j * a.z + o; k = QColor(C["accento"]); k.setAlpha(46); p.fillRect(QRectF(i, 0, j - i, RIGA) if oriz else QRectF(0, i, RIGA, j - i), k)
            n = math.floor((RIGA - o) / z / g * 5)
            while (x := n * g / 5 * z + o) < L:
                if x >= RIGA:
                    penna(fili); l = 9 if n % 5 == 0 else 4; x = round(x); p.drawLine(x, RIGA - l, x, RIGA) if oriz else p.drawLine(RIGA - l, x, RIGA, x)
                    if n % 5 == 0:
                        v = f"{n * g / 5:g}"; penna(testo)
                        if oriz: p.drawText(QPointF(x + 3, 10), v)
                        else: p.save(); p.translate(10, x - 3); p.rotate(-90); p.drawText(QPointF(0, 0), v); p.restore()
                n += 1
            penna(QColor(C["accento"])); q = a.qui.x() if oriz else a.qui.y(); p.drawLine(q, 0, q, RIGA) if oriz else p.drawLine(0, q, RIGA, q); penna(QColor(C["riga"])); p.drawLine(0, RIGA, W, RIGA) if oriz else p.drawLine(RIGA, 0, RIGA, H)
        p.fillRect(QRectF(0, 0, RIGA, RIGA), carta); penna(testo); f.setPixelSize(8); p.setFont(f); p.drawText(QRectF(0, 0, RIGA, RIGA), Qt.AlignmentFlag.AlignCenter, t.d["unita"])


class Miniatura(QQuickPaintedItem):
    """un modello in piccolo"""
    cambiata = Signal()
    def __init__(self, parent=None): super().__init__(parent); self.m = ""; self.d = None; self._mis = (1, 1); self.setAntialiasing(True)
    def _mm(self, m):
        self.m = m; import os; sv = sys.modules["traccia_svg"]
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelli", os.path.basename(m) + ".svg"), "rb") as f: self.d = sv.leggi(f.read())[0]
        t = self.d["tavole"][0]; self._mis = (t["w"], t["h"]); self.cambiata.emit(); self.update()
    modello = Property(str, lambda s: s.m, _mm, notify=cambiata); proporzione = Property(float, lambda s: s._mis[0] / s._mis[1], notify=cambiata)
    def paint(self, p):
        if not self.d: return
        t = self.d["tavole"][0]; r = p.device().devicePixelRatio() * abs(p.worldTransform().m11() or 1); w, h = self.width(), self.height(); k = w / t["w"]
        im = QImage(max(1, math.ceil(w * r)), max(1, math.ceil(h * r)), QImage.Format.Format_ARGB32_Premultiplied); im.setDevicePixelRatio(r); im.fill(QColor(t["sfondo"] or "#FFFFFF"))
        q = QPainter(im); q.setRenderHints(mo.BUONO); q.scale(k, k); q.translate(-t["x"], -t["y"])
        for o in self.d["ogg"]: mo.disegna(q, o, False)
        q.end(); p.setRenderHints(mo.BUONO); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(im)); p.drawRoundedRect(QRectF(0, 0, w, h), 12, 12)


for n, c in (("Tela", Tela), ("Sopra", Sopra), ("Miniatura", Miniatura)): qmlRegisterType(c, "Orbita.Traccia", 1, 0, n)
