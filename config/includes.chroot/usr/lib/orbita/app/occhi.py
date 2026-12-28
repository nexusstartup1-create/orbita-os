"""Gli occhi e le mani di Astro dentro le app di Orbita: l'elenco di quello che c'è nella finestra (pulsanti, campi, scritte) e come usarlo.
Il mouse non si muove: il clic arriva alla finestra come se lo avesse fatto lui.
  occhi(finestra, "vedi", "") → JSON · occhi(finestra, "premi", "7") · occhi(finestra, "doppio", "7") · occhi(finestra, "riempi", '[7, "testo"]') · occhi(finestra, "scorri", "giu")"""
import json, time
from PySide6.QtCore import QEvent, QMetaObject, QPoint, QPointF, QRectF, Qt
from PySide6.QtQml import QQmlExpression, qmlContext
from PySide6.QtGui import QGuiApplication, QInputMethodEvent, QMouseEvent, QWheelEvent

_visti = {}                                      # numero → (oggetto, x, y)
CAMPI = ("QQuickTextInput", "QQuickTextEdit", "QQuickTextField", "QQuickTextArea")
SEGNI = ("tip", "hint", "nome", "name", "icon", "og", "title", "titolo", "text")


def _tipo(i):
    m = i.metaObject()
    while m:
        n = m.className().split("_QML")[0]
        if n in CAMPI: return "campo"
        if n == "QQuickMouseArea": return "area"
        if n == "QQuickText": return "testo"
        m = m.superClass()
    return ""


def _segreto(i):
    """è un campo per password? Se non si riesce a saperlo, sì"""
    if "Input" not in i.metaObject().className() and "Field" not in i.metaObject().className(): return False
    v = QQmlExpression(qmlContext(i), i, "echoMode").evaluate(); v = v[0] if isinstance(v, tuple) else v
    return v != 0


def _parola(i, k):
    try: v = i.property(k)
    except RuntimeError: return ""
    return " ".join(v.split()) if isinstance(v, str) else ""


def _scritte(i, quante=4):
    """le parole dentro un oggetto, dall'alto in basso"""
    v = []
    def giu(j):
        if len(v) >= quante or not j.isVisible() or j.opacity() < .05: return
        t = _tipo(j)
        if t == "testo" and (x := _parola(j, "text")) and x not in v: v.append(x)
        for k in j.childItems(): giu(k)
    giu(i); return " · ".join(v)


def _chiama(a):
    """il nome di un pulsante: quello che c'è scritto, o il segno che porta"""
    p = a
    for _ in range(3):
        if t := _scritte(p): return t[:90]
        for k in SEGNI:
            if (x := _parola(p, k)) and not x.startswith(("/", "file:", "qrc:")): return x[:60]
        for f in p.childItems():
            for k in ("name", "icon", "og"):
                if x := _parola(f, k): return x[:60]
        q = p.parentItem()
        if not q or q.width() * q.height() > 6 * max(1, a.width() * a.height()): break
        p = q
    return ""


def _guarda(w):
    _visti.clear(); W, H = w.width(), w.height(); tutto = []
    def giu(i, taglio):
        if not i.isVisible() or i.opacity() < .05 or not i.isEnabled(): return
        r = i.mapRectToScene(QRectF(0, 0, i.width(), i.height())) if i.width() > 0 and i.height() > 0 else None; t = _tipo(i)
        if i.clip() and r: taglio = taglio.intersected(r)
        if r and t:
            v = r.intersected(taglio)
            if v.width() >= 6 and v.height() >= 6 and v.height() >= r.height() * .4:
                c = v.center()
                if t == "campo":
                    cifre = _segreto(i)
                    suggerisce = (i.parentItem() and _parola(i.parentItem(), "hint")) or _parola(i, "placeholderText") or _scritte(i, 1)
                    tutto.append(["password" if cifre else "campo", suggerisce[:60], "" if cifre else _parola(i, "text")[:160], i, c, v]); return
                if t == "area" and v.width() * v.height() < W * H * .5 and (n := _chiama(i)): tutto.append(["pulsante", n, "", i, c, v])
                if t == "testo" and (x := _parola(i, "text")): tutto.append(["testo", x[:300], "", i, c, v])
        for k in sorted(i.childItems(), key=lambda k: k.z()): giu(k, taglio)
    giu(w.contentItem(), QRectF(0, 0, W, H))
    aree = [e for e in tutto if e[0] == "pulsante"]; esce = []; gia = set()
    for e in tutto:
        k, n, val, i, c, v = e
        if k == "testo" and any(n[:40] in a[1] and a[5].contains(c) for a in aree): continue      # è già il nome di un pulsante
        d = (k, n, round(c.x() / 8), round(c.y() / 8))
        if d in gia: continue
        gia.add(d); m = len(esce) + 1
        if k != "testo": _visti[m] = (i, c)
        esce.append({"i": m, "t": k, "n": n, "v": val, "x": round(c.x()), "y": round(c.y())})
    if hasattr(w, "astro"):                            # un'app disegnata a mano dice da sé dove sono i suoi tasti
        a = w.astro(); a = a.toVariant() if hasattr(a, "toVariant") else a
        for e in a or []:
            m = len(esce) + 1
            if e["t"] != "testo": _visti[m] = (w.contentItem(), QPointF(e["x"], e["y"]))
            esce.append({"i": m, "v": "", **e})
    return json.dumps(esce[:400], ensure_ascii=False)


def _clic(w, c, due=False):
    g = QPointF(w.mapToGlobal(QPoint(round(c.x()), round(c.y()))))
    def manda(t, b, bb): QGuiApplication.sendEvent(w, QMouseEvent(t, c, c, g, b, bb, Qt.KeyboardModifier.NoModifier))
    S, N = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
    manda(QEvent.Type.MouseMove, N, N); manda(QEvent.Type.MouseButtonPress, S, S); manda(QEvent.Type.MouseButtonRelease, S, N)
    if due: manda(QEvent.Type.MouseButtonPress, S, S); manda(QEvent.Type.MouseButtonDblClick, S, S); manda(QEvent.Type.MouseButtonRelease, S, N)


def occhi(w, cosa, dati):
    try:
        if cosa == "vedi": return _guarda(w)
        if cosa == "scorri":
            W, H = w.width(), w.height(); c = QPointF(W * .6, H * .6); d = -480 if dati != "su" else 480
            QGuiApplication.sendEvent(w, QWheelEvent(c, QPointF(w.mapToGlobal(QPoint(int(c.x()), int(c.y())))), QPoint(0, 0), QPoint(0, d), Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)); return ""
        n, t = json.loads(dati) if cosa == "riempi" else (int(dati), "")
        if n not in _visti: return None
        i, c = _visti[n]
        if not i.isVisible(): return None
        if cosa in ("premi", "doppio"): _clic(w, c, cosa == "doppio"); return ""
        if cosa == "riempi":
            if _segreto(i): return None                                            # una password la scrive solo la persona
            _clic(w, c); i.forceActiveFocus()
            if "Input" in i.metaObject().className() or "Field" in i.metaObject().className():
                QMetaObject.invokeMethod(i, "selectAll")
            x = QInputMethodEvent(); x.setCommitString(str(t)); QGuiApplication.sendEvent(i, x); return ""
    except (RuntimeError, ValueError, TypeError, AttributeError) as e:
        import sys; print("occhi:", repr(e), file=sys.stderr)
    return None
