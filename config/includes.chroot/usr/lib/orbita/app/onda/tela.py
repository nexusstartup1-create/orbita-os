"""Il nastro di Onda: righello, tracce e pezzi con la loro forma d'onda.  Il documento è in onda.py; qui si disegna e si ascolta il mouse.
La vista: sx è il campione sul bordo sinistro, passo quanti campioni sta in un punto dello schermo, su lo scorrimento in verticale."""
import collections, math, sys

from PySide6.QtCore import Property, QObject, QPointF, QRectF, Qt, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtQml import qmlRegisterType
from PySide6.QtQuick import QQuickItem, QQuickPaintedItem

su = sys.modules["onda_suono"]; pz = sys.modules["onda_pezzi"]; HZ = su.HZ
TINTE = ("#2B74EA", "#D9690B", "#14875A", "#6D4BE0", "#C93A72", "#0C7F96")
RIGA, TESTA, ARIA = 32, 20, 4                                 # il righello, la fascia col nome del pezzo, lo spazio fra le tracce
SX, DX = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton; CT, SH, AL = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.AltModifier
PASSI = [x * k for k in (HZ / 10000, HZ / 1000, HZ / 100, HZ / 10) for x in (1, 2, 5)] + [HZ * x for x in (1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200)]


def ora(p, passo=HZ):
    """un punto del nastro come si legge su un orologio, fine quanto serve"""
    c = 0 if passo >= HZ else min(4, math.ceil(-math.log10(passo / HZ) - 1e-9)); k = 10 ** c; v = round(p / HZ * k); s, f = divmod(v, k); m, s = divmod(s, 60); h, m = divmod(m, 60)
    return (f"{h}:{m:02d}" if h else f"{m}") + f":{s:02d}" + (f",{f:0{c}d}" if c else "")


class Nastro(QQuickPaintedItem):
    vistaCambiata = Signal(); ondaCambiata = Signal(); coloriCambiati = Signal(); menu = Signal(float, float); tastiCambiati = Signal()

    def __init__(self, parent=None):
        super().__init__(parent); self.setAcceptedMouseButtons(SX | DX); self.setAcceptHoverEvents(True); self.setActiveFocusOnTab(True); self.setAntialiasing(True); self.o = None; self._c = {}; self._sx, self._passo, self._su = 0.0, HZ / 60, 0.0; self.az = None; self.fantasma = None; self.riq = None; self.aggancio = None; self.sotto = None; self.onde = collections.OrderedDict(); self._era = 0; self.con_tasti = False
        self._tr = QTimer(self, singleShot=True, interval=50); self._tr.timeout.connect(self.update)

    # ── collegamenti ──
    def _mo(self, o):
        self.o = o
        for s in (o.fontiCambiate, o.vista): s.connect(self.update)
        o.cambiato.connect(self._cambiato); o.mosso.connect(self._mosso); o.aperto.connect(self.adatta); self.ondaCambiata.emit()
    onda = Property(QObject, lambda s: s.o, _mo, notify=ondaCambiata)
    def _mc(self, c): self._c = {k: QColor(v) if isinstance(v, str) and v[:1] == "#" else v for k, v in (c.toVariant() if hasattr(c, "toVariant") else c).items()}; self.update(); self.coloriCambiati.emit()
    colori = Property("QVariantMap", lambda s: s._c, _mc, notify=coloriCambiati)
    def _cambiato(self):
        d = self.o.durata()
        if d and not self._era: self.adatta()
        self._era = d; self.vista(self._sx); self.update()
    def _mosso(self):
        if self.o.reg and not self._tr.isActive(): self._tr.start()
        if (self.o.giro or self.o.reg) and not self.az:
            x = self.xDi(self.o._pos)
            if x > self.width() * .94 or x < 0: self.vista(self.o._pos - self.width() * .08 * self._passo)

    # ── vista ──
    def alta(self): n = max(1, len(self.o.tracce)); return max(104.0, min(168.0, (self.height() - RIGA) / n))
    altoTraccia = Property(float, lambda s: s.alta() if s.o else 104.0, notify=vistaCambiata); altoRighello = Property(int, lambda s: RIGA, constant=True)
    def vista(self, sx=None, passo=None, su_=None):
        if passo is not None: self._passo = max(.02, min(max(self.o.durata() * 1.5, 60 * HZ) / max(50, self.width()), passo))
        sx = self._sx if sx is None else sx; tetto = max(0, self.o.durata() + (self.o.reg["n"] if self.o.reg else 0) - self.width() * self._passo * .3, self.o._pos - self.width() * self._passo * .5); self._sx = round(max(0, min(tetto, sx)) / self._passo) * self._passo
        self._su = max(0.0, min(max(0.0, len(self.o.tracce) * self.alta() + RIGA - self.height()), self._su if su_ is None else su_)); self.update(); self.vistaCambiata.emit()
    sx = Property(float, lambda s: s._sx, lambda s, v: s.vista(v), notify=vistaCambiata); passo = Property(float, lambda s: s._passo, notify=vistaCambiata); giu = Property(float, lambda s: s._su, lambda s, v: s.vista(su_=v), notify=vistaCambiata)
    def geometryChange(self, a, b):
        super().geometryChange(a, b)
        if self.o and a.size() != b.size(): self.vista()
    @Slot(float, result=float)
    def xDi(self, p): return (p - self._sx) / self._passo
    def p(self, x): return self._sx + x * self._passo
    @Slot()
    def adatta(self): self._era = self.o.durata(); self.vista(0, (self._era * 1.06 or 20 * HZ) / max(100, self.width()))
    @Slot(float)
    def ingrandisci(self, k):
        """intorno al cursore, se si vede"""
        x = self.xDi(self.o._pos); self.zoom_a(k, x if 0 <= x <= self.width() else self.width() / 2)
    def zoom_a(self, k, x): p = self.p(x); self.vista(None, self._passo / k); self.vista(p - x * self._passo)
    @Slot()
    def mostraScelti(self):
        a, z = self.o.zona or (min((c["a"] for c in self.o.scelti()), default=0), max((pz.fine(c) for c in self.o.scelti()), default=0))
        if z > a: self.vista(None, (z - a) * 1.1 / max(100, self.width())); self.vista(a - (z - a) * .05)

    def riga(self, i): return RIGA + i * self.alta() - self._su
    def zona_di(self, i, c): y = self.riga(i); x = self.xDi(c["a"]); return QRectF(x, y + ARIA / 2, c["n"] / self._passo, self.alta() - ARIA)
    def sotto_a(self, x, y):
        """che cosa c'è lì: (cosa, traccia, pezzo)"""
        if y < RIGA:
            if self.o.zona:
                for k, v in enumerate(self.o.zona):
                    if abs(self.xDi(v) - x) < 6: return ("zsx", "zdx")[k], 0, None
            return "righello", 0, None
        i = int((y - RIGA + self._su) // self.alta())
        if i >= len(self.o.tracce): return "vuoto", len(self.o.tracce) - 1, None
        l = self.o.tracce[i]["pezzi"]; m = []
        for c in l:
            r = self.zona_di(i, c)
            if not (r.left() - 7 <= x <= r.right() + 7 and r.top() <= y <= r.bottom()): continue
            largo = r.width() > 34
            if largo and y < r.top() + TESTA + 2:
                if abs(r.left() + max(9, c["e"] / self._passo) - x) < 7: m.append((0, "e", c)); continue
                if abs(r.right() - max(9, c["u"] / self._passo) - x) < 7: m.append((0, "u", c)); continue
            if largo and abs(r.left() - x) < 6: m.append((1 + (x < r.left()), "sx", c))
            elif largo and abs(r.right() - x) < 6: m.append((1 + (x > r.right()), "dx", c))
            elif r.left() <= x <= r.right(): m.append((3 if c["id"] in self.o.sel else 4, "pezzo", c))
        if m: _, k, c = min(m, key=lambda v: v[0]); return k, i, c
        return "vuoto", i, None

    # ── disegno ──
    def paint(self, g):
        if not self.o or not self._c: return
        w, h, c = self.width(), self.height(), self._c; g.setRenderHint(QPainter.RenderHint.Antialiasing); g.fillRect(QRectF(0, 0, w, h), c["fondo"]); a = self.alta(); f = QFont("Manrope"); f.setPixelSize(11); f.setWeight(QFont.Weight.DemiBold); g.setFont(f); fm = QFontMetricsF(f)
        solo = any(t["solo"] for t in self.o.tracce); passo = next((q for q in PASSI if q / self._passo >= 84), PASSI[-1])
        g.save(); g.setClipRect(QRectF(0, RIGA, w, h - RIGA))
        for i, t in enumerate(self.o.tracce): g.fillRect(QRectF(0, self.riga(i) + ARIA / 2, w, a - ARIA), c["corsiaAttiva"] if i == self.o.att else c["corsia"])
        k = math.floor(self._sx / passo); g.setPen(QPen(c["riga"], 1)); tacche = []
        while (x := self.xDi(k * passo)) < w:
            if x > -80: tacche.append((x, k * passo)); g.drawLine(QPointF(round(x) + .5, RIGA), QPointF(round(x) + .5, h))
            k += 1
        for i, t in enumerate(self.o.tracce):
            y = self.riga(i)
            if y > h or y + a < RIGA: continue
            zitta = t["muto"] or (solo and not t["solo"])
            for q in t["pezzi"]:
                if not (self.fantasma and q["id"] in self.o.sel): self.pezzo(g, self.zona_di(i, q), q, t, zitta, w)
        if self.fantasma:
            dw, dt = self.fantasma
            for i, t in enumerate(self.o.tracce):
                for q in t["pezzi"]:
                    if q["id"] in self.o.sel: self.pezzo(g, self.zona_di(max(0, min(len(self.o.tracce) - 1, i + dt)), {**q, "a": q["a"] + dw}), {**q, "a": q["a"] + dw}, t, False, w)
        if r := self.o.reg: q = {"id": "", "m": "", "da": 0, "a": r["a"], "n": max(1, r["n"]), "vol": 0, "e": 0, "u": 0, "nome": c["registro"], "fx": None}; self.pezzo(g, self.zona_di(r["tr"], q), q, None, False, w, r["pi"])
        if self.o.zona:
            x0, x1 = (self.xDi(v) for v in self.o.zona); q = QColor(c["sole"]); q.setAlphaF(.16); g.fillRect(QRectF(x0, RIGA, x1 - x0, h), q); g.setPen(QPen(c["sole"], 1.5)); [g.drawLine(QPointF(x, RIGA), QPointF(x, h)) for x in (x0, x1)]
        if self.riq: q = QColor(c["accento"]); g.setPen(QPen(q, 1.5)); q.setAlphaF(.14); g.setBrush(q); g.drawRoundedRect(self.riq, 6, 6)
        if self.aggancio is not None: x = self.xDi(self.aggancio); g.setPen(QPen(c["sole"], 2)); g.drawLine(QPointF(x, RIGA), QPointF(x, h))
        g.restore()
        # il righello sta sopra a tutto
        g.fillRect(QRectF(0, 0, w, RIGA), c["carta"]); g.setPen(QPen(c["riga"], 1)); g.drawLine(QPointF(0, RIGA - .5), QPointF(w, RIGA - .5))
        if self.o.zona: x0, x1 = (self.xDi(v) for v in self.o.zona); g.setPen(Qt.PenStyle.NoPen); g.setBrush(c["sole"]); g.drawRoundedRect(QRectF(x0, 3, max(4, x1 - x0), 7), 3.5, 3.5)
        for x, v in tacche: g.setPen(QPen(c["riga"], 1)); g.drawLine(QPointF(round(x) + .5, RIGA - 8), QPointF(round(x) + .5, RIGA)); g.setPen(c["testo"]); s = ora(v, passo); g.drawText(QPointF(x + 5, RIGA - 9), s)

    def pezzo(self, g, r, q, t, zitta, w, reg=None):
        c = self._c
        if r.right() < -2 or r.left() > w + 2: return
        tinta = QColor(c["rosso"]) if reg else QColor(c["zitta"]) if zitta else QColor(TINTE[t["tinta"]]); scelto = q["id"] in self.o.sel; vis = QRectF(max(r.left(), -20), r.top(), 0, r.height()); vis.setRight(min(r.right(), w + 20)); tondo = min(9, r.width() / 2)
        pa = QPainterPath(); pa.addRoundedRect(vis, tondo, tondo); g.setPen(Qt.PenStyle.NoPen); g.setBrush(tinta); g.drawPath(pa); g.save(); g.setClipPath(pa, Qt.ClipOperation.IntersectClip); g.fillRect(QRectF(vis.left(), vis.top(), vis.width(), TESTA), tinta.darker(126))
        f = self.o.fonte(q) if not reg else None; can = f.can if f else reg.can if reg else 1; corpo = QRectF(r.left(), r.top() + TESTA + 2, r.width(), r.height() - TESTA - 5); alto = corpo.height() / can; x0, x1 = math.floor(max(0, r.left())), math.ceil(min(w, r.right()))
        if (f or reg) and x1 > x0:
            for k in range(can):
                m = corpo.top() + alto * (k + .5)
                g.setPen(QPen(QColor(255, 255, 255, 70), 1)); g.drawLine(QPointF(x0, m), QPointF(x1, m)); self.forma(g, f, reg, k, q, x0, x1, m, alto / 2 - 1)
        elif not reg: g.setPen(QColor(255, 255, 255, 220)); g.drawText(corpo.adjusted(8, 0, -8, 0).intersected(QRectF(0, 0, w, 1e5)), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, c["attesa"])
        # dissolvenze: l'ombra dice quanto manca al volume pieno
        for kk, lung in (("e", q["e"]), ("u", q["u"])):
            if not lung: continue
            la = lung / self._passo; p = QPainterPath(); y0, y1 = r.top() + TESTA, r.bottom(); s = r.left() if kk == "e" else r.right(); v = 1 if kk == "e" else -1; linea = QPainterPath()
            punti = [QPointF(s + v * la * j / 24, y1 - (y1 - y0) * su.forma(j / 24, q["c" + kk])) for j in range(25)]; p.moveTo(s, y0); [p.lineTo(z) for z in punti]; p.closeSubpath(); linea.addPolygon(QPolygonF(punti)); g.fillPath(p, QColor(8, 14, 30, 120)); g.setPen(QPen(QColor(255, 255, 255, 235), 1.6)); g.setBrush(Qt.BrushStyle.NoBrush); g.drawPath(linea)
        if r.width() > 34:
            g.setPen(QColor("white")); s = max(r.left(), 0) + 9; lar = min(r.right(), w) - s - 10; prima = 16 if r.left() >= 0 and not reg else 0
            nome = q["nome"] or self.o.d["audio"].get(q["m"], {}).get("nome", ""); nome = ("✦ " if q["fx"] else "") + nome + (f"  {q['vol']:+.1f} dB".replace(".", ",") if q["vol"] else "")
            if lar - prima > 20: g.drawText(QRectF(s + prima, r.top(), lar - prima - 12, TESTA), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, QFontMetricsF(g.font()).elidedText(nome, Qt.TextElideMode.ElideRight, lar - prima - 12))
        g.restore()
        if scelto: g.setBrush(Qt.BrushStyle.NoBrush); g.setPen(QPen(c["ink"], 2.5)); g.drawRoundedRect(vis.adjusted(1, 1, -1, -1), tondo, tondo)
        if r.width() > 34 and not reg and (scelto or self.sotto == q["id"]):
            g.setPen(QPen(tinta.darker(150), 1.5)); g.setBrush(QColor("white"))
            for x in (r.left() + max(9, q["e"] / self._passo), r.right() - max(9, q["u"] / self._passo)): g.drawEllipse(QPointF(x, r.top() + TESTA / 2), 5, 5)

    def forma(self, g, f, reg, k, q, x0, x1, m, h):
        """la forma d'onda di un canale, fra due punti dello schermo"""
        da = q["da"] + self._sx + x0 * self._passo - q["a"]; vol = su.lin(q["vol"]); g.setPen(Qt.PenStyle.NoPen); g.setBrush(QColor(255, 255, 255, 235)); y = lambda v: m - max(-1.0, min(1.0, v * vol)) * h
        if self._passo < 3 and f:                             # così vicino si vedono i campioni, uno per uno
            a = math.floor(da) - 1; x = f.canali(a, int((x1 - x0) * self._passo) + 4)[k]; pu = [QPointF(x0 + (a + j - da) / self._passo, y(v * f.k)) for j, v in enumerate(x)]
            g.setBrush(Qt.BrushStyle.NoBrush); g.setPen(QPen(QColor(255, 255, 255, 240), 1.6)); g.drawPolyline(QPolygonF(pu))
            if self._passo < .16: g.setPen(Qt.PenStyle.NoPen); g.setBrush(QColor("white")); [g.drawEllipse(z, 2.6, 2.6) for z in pu]
            return
        ch = (f.id if f else "", k, round(da, 3), x1 - x0, self._passo, vol, m, h)
        if not f or not (po := self.onde.get(ch)):
            l = (f.picchi if f else reg).colonne(f, k, da, self._passo, x1 - x0); su_ = [y(b) for _, b in l]; po = QPolygonF([QPointF(x0 + i, v - .5) for i, v in enumerate(su_)] + [QPointF(x0 + i, max(y(l[i][0]), su_[i]) + .5) for i in range(len(l) - 1, -1, -1)])
            if f: self.onde[ch] = po; len(self.onde) > 80 and self.onde.popitem(last=False)
        g.drawPolygon(po)

    # ── mouse ──
    def attacca(self, p, mio=(), soglia=9):
        """il bordo più vicino, se è a portata: (punto, trovato)"""
        if not self.o._aggancio: return p, None
        l = [0, self.o._pos, *(self.o.zona or ()), *(x for c in pz.tutti(self.o.tracce) if c["id"] not in mio for x in (c["a"], pz.fine(c)))]; v = min(l, key=lambda x: abs(x - p)); return (v, v) if abs(v - p) <= soglia * self._passo else (p, None)
    def hoverMoveEvent(self, e):
        k, i, c = self.sotto_a(e.position().x(), e.position().y()); n = c["id"] if c else None
        self.setCursor({"sx": Qt.CursorShape.SizeHorCursor, "dx": Qt.CursorShape.SizeHorCursor, "zsx": Qt.CursorShape.SizeHorCursor, "zdx": Qt.CursorShape.SizeHorCursor, "e": Qt.CursorShape.PointingHandCursor, "u": Qt.CursorShape.PointingHandCursor, "pezzo": Qt.CursorShape.OpenHandCursor}.get(k, Qt.CursorShape.ArrowCursor))
        if n != self.sotto: self.sotto = n; self.update()
    def hoverLeaveEvent(self, e): self.sotto = None; self.update()
    def mousePressEvent(self, e):
        self.forceActiveFocus(Qt.FocusReason.MouseFocusReason); self.tasti(False); x, y = e.position().x(), e.position().y(); k, i, c = self.sotto_a(x, y); o = self.o; e.accept()
        if k not in ("righello", "zsx", "zdx"): o.att = i
        if o.reg: return
        if e.button() == DX:
            if c and c["id"] not in o.sel: o.sel = {c["id"]}
            if not c and k == "vuoto": o.sel = set()
            o.cambiato.emit(); self.menu.emit(x, y); return
        ancora = e.modifiers() & (SH | CT); self.az = {"k": k, "x": x, "y": y, "i": i, "c": c, "va": False, "ancora": bool(ancora), "sel": set(o.sel)}
        if c:
            if ancora: o.sel = o.sel ^ {c["id"]}
            elif c["id"] not in o.sel: o.sel = {c["id"]}
            if k in ("sx", "dx", "e", "u"): self.az["era"] = pz.copia(c)
        elif k == "vuoto" and not ancora: o.sel = set()
        o.cambiato.emit()
    def mouseMoveEvent(self, e):
        a, o = self.az, self.o
        if not a: return
        x, y = e.position().x(), e.position().y(); k = a["k"]; libero = bool(e.modifiers() & AL)
        if not a["va"]:
            if abs(x - a["x"]) + abs(y - a["y"]) < 4: return
            a["va"] = True
            if "era" in a: o.segna()
            if k == "pezzo" and a["c"]["id"] not in o.sel: a["k"] = k = "niente"
            if k in ("righello", "zsx", "zdx"): a["fermo"] = {"righello": lambda: self.attacca(self.p(a["x"]))[0], "zsx": lambda: o.zona[1], "zdx": lambda: o.zona[0]}[k]()
        if x > self.width() - 14: self.vista(self._sx + 14 * self._passo)
        elif x < 14 and self._sx > 0: self.vista(self._sx - 14 * self._passo)
        c = a["c"]; self.aggancio = None; att = lambda p, mio=(): (p, None) if libero else self.attacca(p, mio); d = (x - a["x"]) * self._passo
        if k in ("righello", "zsx", "zdx"):
            p, self.aggancio = att(self.p(x)); p = max(0, int(p)); f = int(a["fermo"]); o.zona = (min(p, f), max(p, f)) if p != f else None; o.cambiato.emit()
        elif k == "vuoto":
            self.riq = QRectF(QPointF(a["x"], a["y"]), QPointF(x, y)).normalized(); o.sel = (a["sel"] if a["ancora"] else set()) | {q["id"] for i, t in enumerate(o.tracce) for q in t["pezzi"] if self.zona_di(i, q).intersects(self.riq)}; o.cambiato.emit()
        elif k == "pezzo":
            s = o.scelti(); m = min(q["a"] for q in s); z = pz.fine(c); w = int(max(-m, d)); (p1, t1), (p2, t2) = att(c["a"] + w, o.sel), att(z + w, o.sel)
            if t1 is not None and (t2 is None or abs(p1 - c["a"] - w) <= abs(p2 - z - w)): w, self.aggancio = p1 - c["a"], t1
            elif t2 is not None: w, self.aggancio = p2 - z, t2
            i = max(0, min(len(o.tracce) - 1, int((y - RIGA + self._su) // self.alta()))); self.fantasma = (int(max(-m, w)), i - a["i"])
        elif "era" in a:
            q = a["era"]; tot = o.lungo(q["m"]) or q["n"]; id_ = {c["id"]}
            if k == "sx": p, self.aggancio = att(q["a"] + d, id_); v = int(max(-q["da"], -q["a"], min(q["n"] - 32, p - q["a"]))); c.update(a=q["a"] + v, da=q["da"] + v, n=q["n"] - v)
            elif k == "dx": p, self.aggancio = att(pz.fine(q) + d, id_); c["n"] = int(max(32, min(tot - q["da"], p - q["a"])))
            elif k == "e": c.update(e=int(max(0, min(q["n"] - c["u"], q["e"] + d))), xe=False)
            else: c.update(u=int(max(0, min(q["n"] - c["e"], q["u"] - d))), xu=False)
            pz.stringi(c); o.cambiato.emit()
        self.update()
    def mouseReleaseEvent(self, e):
        a, o = self.az, self.o; self.az = None
        if not a: return
        x = e.position().x(); k = a["k"]
        if not a["va"]:
            if k == "righello" or k == "vuoto" or (k == "pezzo" and not a["ancora"]):
                if k != "pezzo" and o.zona: o.zona = None
                o.vai(self.p(x)); o.sel = {a["c"]["id"]} if a["c"] and not a["ancora"] else o.sel; o.cambiato.emit(); o.aggiorna()
        elif k == "pezzo" and self.fantasma:
            w, t = self.fantasma; self.fantasma = None
            if w or t: o.segna(); o._sposta(w, t); o.att = max(0, min(len(o.tracce) - 1, o.att + t)); o.fatto()
        elif "era" in a: [pz.sistema(t) for t in o.tracce]; o.fatto()
        elif k in ("righello", "zsx", "zdx"): o.zona and not o.giro and o.vai(o.zona[0]); o.aggiorna()
        self.fantasma = self.riq = self.aggancio = None; self.update()
    def lascia(self):
        """Esc a metà di un gesto: torna com'era"""
        a, self.az = self.az, None; self.fantasma = self.riq = self.aggancio = None
        if a and a["va"] and "era" in a: self.o.d, self.o.sel = self.o.prima.pop(); self.o.cambiato.emit(); self.o.storia.emit()
        self.update(); return bool(a and a["va"])
    def mouseUngrabEvent(self): self.lascia()
    def mouseDoubleClickEvent(self, e):
        k, _, c = self.sotto_a(e.position().x(), e.position().y())
        if c and k == "pezzo": self.o.zona = (c["a"], pz.fine(c)); self.o.cambiato.emit(); self.o.aggiorna()
    def wheelEvent(self, e):
        v, r = e.pixelDelta(), e.angleDelta(); dx, dy = (v.x(), v.y()) if not v.isNull() else (r.x() * .6, r.y() * .6)
        if e.modifiers() & CT: self.zoom_a(1.0035 ** dy, e.position().x())
        elif e.modifiers() & SH or abs(dx) > abs(dy) or len(self.o.tracce) * self.alta() + RIGA <= self.height() + 1: self.vista(self._sx - (dx or dy) * self._passo)
        else: self.vista(su_=self._su - dy)
        e.accept()

    # ── tasti ──
    def tasti(self, v):
        if v != self.con_tasti: self.con_tasti = v; self.tastiCambiati.emit()
    conTasti = Property(bool, lambda s: s.con_tasti and s.hasActiveFocus(), notify=tastiCambiati)
    def focusInEvent(self, e): self.tasti(e.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)); self.tastiCambiati.emit(); super().focusInEvent(e)
    def focusOutEvent(self, e): self.tastiCambiati.emit(); super().focusOutEvent(e)
    def keyPressEvent(self, e):
        k, m, o = e.key(), e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier, self.o; K = Qt.Key; v = {K.Key_Left: -1, K.Key_Right: 1, K.Key_Up: -1, K.Key_Down: 1}.get(k)
        if k == K.Key_Escape: self.lascia() or o.fai("niente")
        elif v and k in (K.Key_Left, K.Key_Right):
            if m & CT: o.passaA(v)
            elif m & AL: o.spingi(v * (HZ if m & SH else HZ // 100))
            else: o.vai(o._pos + v * max(1, round(self._passo * (60 if m & SH else 6)))); self.mostra()
        elif v and m & SH: o.spostaTraccia(o.tracce[o.att]["id"], v)
        elif v: o.att = max(0, min(len(o.tracce) - 1, o.att + v)); o.cambiato.emit(); y = self.riga(o.att); self.vista(su_=self._su + min(0, y - RIGA) + max(0, y + self.alta() - self.height()))
        else: e.ignore(); return
        e.accept()
    @Slot()
    def mostra(self):
        x = self.xDi(self.o._pos)
        if not 0 <= x <= self.width() - 4: self.vista(self.o._pos - self.width() * .3 * self._passo)


qmlRegisterType(Nastro, "Orbita.Onda", 1, 0, "Nastro")
