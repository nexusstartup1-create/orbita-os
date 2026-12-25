"""Il foglio di Ritocca: disegna la foto con i segni sopra. Lo stesso codice fa l'anteprima e l'immagine salvata."""
import hashlib, json, math, os, time

from PySide6.QtCore import Property, QPointF, QRectF, QRect, QSizeF, Qt, Signal, Slot
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QGuiApplication, QImage, QImageReader, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtQml import qmlRegisterType
from PySide6.QtQuick import QQuickPaintedItem


def draw(p, img, m):
    """un segno, in punti della foto.  m: {k, c: colore, w: spessore, pts: [[x, y]…], t: testo}"""
    c, w, a = QColor(m["c"]), float(m["w"]), [QPointF(float(x), float(y)) for x, y in m["pts"]]
    if not a: return
    b = a[-1]; box = QRectF(a[0], b).normalized(); k = m["k"]
    pen = QPen(c, w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin); p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
    if k in ("penna", "evidenzia"):
        path = QPainterPath(a[0])
        for q, r in zip(a, a[1:]): path.quadTo(q, (q + r) / 2)
        path.lineTo(b)
        if k == "evidenzia":
            c.setAlpha(255); p.save(); p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            pen = QPen(c.lighter(135), w * 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.RoundJoin); p.setPen(pen); p.drawPath(path); p.restore()
        else: p.drawPath(path)
    elif k == "riquadro": p.drawRoundedRect(box, w * 1.5, w * 1.5)
    elif k == "freccia":
        d = b - a[0]; n = math.hypot(d.x(), d.y())
        if n < 2: return
        u = d / n; h = min(max(w * 4.2, 12), n * .6); s = QPointF(-u.y(), u.x()); e = b - u * h
        p.drawLine(a[0], e); p.setBrush(c); p.drawPolygon(QPolygonF([b, e + s * h * .52, e - s * h * .52]))
    elif k == "testo":
        f = QFont("Manrope"); f.setPixelSize(max(8, round(w * 6))); f.setWeight(QFont.Weight.Bold); fm = QFontMetricsF(f); y = a[0].y() + fm.ascent()
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        for l in str(m.get("t", "")).split("\n"):
            path = QPainterPath(); path.addText(a[0].x(), y, f, l); y += fm.height()
            light = c.lightnessF() > .6; p.strokePath(path, QPen(QColor(10, 18, 40, 150) if light else QColor(255, 255, 255, 215), max(2, w * .9), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); p.fillPath(path, c)
    elif k == "nascondi":
        # quadrettoni grandi, e di ognuno resta solo il colore medio: sotto non si legge più niente
        r = box.toAlignedRect().intersected(img.rect()); q = max(14, round(max(img.width(), img.height()) / 90))
        if r.width() < 2 or r.height() < 2: return
        t = img.copy(r).scaled(max(1, r.width() // q), max(1, r.height() // q), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False); p.drawImage(QRectF(r), t, QRectF(t.rect())); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)


BOZZE = os.path.join(os.path.expanduser("~"), ".local/state/orbita/ritocca")     # ritocchi lasciati a metà


class Foglio(QQuickPaintedItem):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent); self._img = QImage(); self._path = ""; self._marks = []; self._redo = []; self._now = None; self._saved = 0; self._crop = QRectF(); self._cache = None
        self.setAntialiasing(True); self.widthChanged.connect(self._dirty); self.heightChanged.connect(self._dirty)

    def _dirty(self): self._cache = None; self.update()

    @Slot(str, result=bool)
    def open(self, p):
        r = QImageReader(p); r.setAutoTransform(True); i = r.read()
        if i.isNull(): return False
        self._img = i.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied); self._img.setDevicePixelRatio(1); self._path = p; self._marks = []; self._redo = []; self._saved = 0; self._crop = QRectF(self._img.rect()); self._resume(); self._dirty(); self.changed.emit(); return True

    # ── bozza: ogni segno si salva subito, a parte; se si chiude senza salvare la foto, riaprendola ci sono ancora ──
    resumed = Property(bool, lambda s: getattr(s, "_res", False), notify=changed)

    def _id(self):
        st = os.stat(self._path); return [os.path.realpath(self._path), st.st_size, int(st.st_mtime)]

    def _draft(self): return os.path.join(BOZZE, hashlib.sha256(os.path.realpath(self._path).encode()).hexdigest()[:20] + ".json")

    def _resume(self):
        self._res = False
        try:
            with open(self._draft(), encoding="utf-8") as f: d = json.load(f)
            if d["foto"] == self._id() and d["segni"]: self._marks = d["segni"]; self._res = True
            for n in os.listdir(BOZZE):          # dopo tre mesi non servono più
                if os.path.getmtime(q := os.path.join(BOZZE, n)) < time.time() - 90 * 86400: os.remove(q)
        except (OSError, ValueError, KeyError, TypeError): pass

    def _keep(self):
        try:
            if len(self._marks) == self._saved or not self._marks:
                if os.path.exists(self._draft()): os.remove(self._draft())
                return
            os.makedirs(BOZZE, mode=0o700, exist_ok=True); t = self._draft() + ".tmp"
            with open(t, "w", encoding="utf-8") as f: json.dump({"foto": self._id(), "segni": self._marks}, f, default=list)
            os.replace(t, self._draft())
        except (OSError, TypeError, ValueError): pass

    # la parte di foto che resta dopo i ritagli; i segni sono sempre nei punti della foto intera
    def _area(self):
        r = QRectF(self._img.rect())
        for m in self._marks:
            if m["k"] == "ritaglia": r = r.intersected(QRectF(QPointF(*map(float, m["pts"][0])), QPointF(*map(float, m["pts"][-1]))).normalized())
        return QRectF(r.toAlignedRect().intersected(self._img.rect()))
    imgWidth = Property(float, lambda s: s._area().width(), notify=changed)
    imgHeight = Property(float, lambda s: s._area().height(), notify=changed)
    offX = Property(float, lambda s: s._area().x(), notify=changed)
    offY = Property(float, lambda s: s._area().y(), notify=changed)
    canUndo = Property(bool, lambda s: bool(s._marks), notify=changed)
    canRedo = Property(bool, lambda s: bool(s._redo), notify=changed)
    dirty = Property(bool, lambda s: len(s._marks) != s._saved, notify=changed)

    def _render(self, p, marks):
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        # prima quello che si nasconde, poi il resto: si può scrivere sopra ai quadrettoni
        for m in sorted(marks, key=lambda m: m["k"] != "nascondi"):
            if m["k"] != "ritaglia": draw(p, self._img, m)

    def _paint_all(self, p, marks, base):
        if base: p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.drawImage(0, 0, self._img)
        self._render(p, marks)

    def paint(self, p):
        a = self._area()
        if a.isEmpty() or self.width() < 1: return
        k = self.width() / a.width(); d = self.window().effectiveDevicePixelRatio() if self.window() else 1
        if self._cache is None:        # foto e segni già fatti: si ridisegnano solo quando cambiano, non a ogni movimento
            c = QImage(max(1, round(self.width() * d)), max(1, round(self.height() * d)), QImage.Format.Format_ARGB32_Premultiplied); c.fill(0)
            q = QPainter(c); q.scale(k * d, k * d); q.translate(-a.topLeft()); self._paint_all(q, self._marks, True); q.end(); self._cache = c
        p.drawImage(QRectF(0, 0, self.width(), self.height()), self._cache)
        if self._now and self._now["k"] != "ritaglia": p.scale(k, k); p.translate(-a.topLeft()); self._render(p, [self._now])

    @Slot("QVariantMap")
    def preview(self, m): self._now = m or None; self.update()

    @Slot("QVariantMap")
    def add(self, m):
        self._now = None
        if m["k"] == "ritaglia" and min(abs(m["pts"][0][0] - m["pts"][-1][0]), abs(m["pts"][0][1] - m["pts"][-1][1])) < 8: self.update(); return
        self._marks.append(m); self._redo = []; self._saved = -1 if self._saved > len(self._marks) - 1 else self._saved; self._keep(); self._dirty(); self.changed.emit()

    @Slot()
    def undo(self):
        if self._marks: self._redo.append(self._marks.pop()); self._keep(); self._dirty(); self.changed.emit()

    @Slot()
    def redo(self):
        if self._redo: self._marks.append(self._redo.pop()); self._keep(); self._dirty(); self.changed.emit()

    def result(self):
        a = self._area().toRect(); o = QImage(a.size(), QImage.Format.Format_ARGB32_Premultiplied); o.fill(0)
        q = QPainter(o); q.translate(-a.x(), -a.y()); self._paint_all(q, self._marks, True); q.end(); return o

    @Slot(result=str)
    def save(self):
        """accanto all'originale, che resta com'è: foto.png → foto ritoccata.png"""
        b, e = os.path.splitext(self._path); e = e if e.lower() in (".png", ".jpg", ".jpeg", ".webp") else ".png"; n = 1
        while os.path.lexists(p := f"{b} ritoccata{'' if n == 1 else f' {n}'}{e}"): n += 1
        o = self.result()
        if e.lower() in (".jpg", ".jpeg"): o = o.convertToFormat(QImage.Format.Format_RGB32)
        if not o.save(p, None, 95): return ""
        self._saved = len(self._marks); self._keep(); self.changed.emit(); return p

    @Slot()
    def copy(self): QGuiApplication.clipboard().setImage(self.result())


qmlRegisterType(Foglio, "Orbita", 1, 0, "Foglio")
