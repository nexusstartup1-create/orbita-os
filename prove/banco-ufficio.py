"""Il banco di prova di Scrivi, Fogli e Presenta: apre la finestra vera e la guida da qui.  Lo usa prova-ufficio.py (dentro il contenitore)."""
import importlib.util, os, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP = os.path.join(R, "config/includes.chroot/usr/lib/orbita/app")
from PySide6.QtCore import Q_ARG, QEvent, QMetaObject, QObject, QPoint, QPointF, QUrl, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine, QQmlProperty
from PySide6.QtTest import QTest

os.environ["QSG_RENDER_LOOP"] = "basic"          # come in orbita-app
app = QGuiApplication(["banco"])


def carica(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


oa = carica("orbita_app", APP + "/orbita-app.py")


class Banco:
    def __init__(s, nome, *file):
        s.sys = oa.Sys([]); s.sys.args = [os.path.abspath(f) for f in file]
        s.e = QQmlApplicationEngine(); s.err = []; s.e.warnings.connect(lambda v: [s.err.append(x.toString()) or print("QML", x.toString()) for x in v])
        s.e.addImageProvider("tema", oa.Icons()); m = carica("ufficio", APP + "/ufficio.py"); s.u = m.Ufficio(nome); s.uf = m
        c = s.e.rootContext(); c.setContextProperty("Sys", s.sys); c.setContextProperty("Uff", s.u); s.e.addImageProvider("ufficio", s.u.strati)
        s.e.load(QUrl.fromLocalFile(APP + "/Ufficio.qml"))
        if not s.e.rootObjects(): sys.exit("non parte")
        s.w = s.e.rootObjects()[0]; s.aspetta(lambda: s.w.isExposed(), 5); s.w.requestActivate(); s.aspetta(s.w.isActive, 3)

    def aspetta(s, f, t=20):
        fine = time.monotonic() + t
        while time.monotonic() < fine:
            app.processEvents(); 
            if f(): return True
            time.sleep(.005)
        return False
    def pausa(s, t=.5): s.aspetta(lambda: False, t)
    def pronto(s): return s.aspetta(lambda: s.u._pronto, 40) and s.calma()
    def calma(s):
        """il motore ha finito tutto quello che aveva da fare"""
        import threading
        for _ in range(2):
            e = threading.Event(); s.u.m.tessera("fine", e.set); s.aspetta(e.is_set, 30); s.pausa(.25)
        return True
    def foto(s, f): s.w.grabWindow().save(f)
    def scrivi(s, t):
        for c in t: QTest.keyClick(s.w, Qt.Key.Key_Return) if c == "\n" else QTest.keyClick(s.w, Qt.Key.Key_Tab) if c == "\t" else QTest.keyClick(s.w, c)
        app.processEvents()
    def tasto(s, k, m=Qt.KeyboardModifier.NoModifier): QTest.keyClick(s.w, k, m); app.processEvents()
    def clic(s, x, y, b=Qt.MouseButton.LeftButton): QTest.mouseMove(s.w, QPoint(x, y)); QTest.mouseClick(s.w, b, Qt.KeyboardModifier.NoModifier, QPoint(x, y)); app.processEvents()
    def lista(s, n):
        v = QQmlProperty.read(s.w, n); return v.toVariant() if hasattr(v, "toVariant") else v
    def punto(s, x, y):
        """da twip del documento a punto della finestra"""
        t = s.w.findChild(QObject, "tela"); q = lambda n: QQmlProperty.read(t, n); o = t.mapToScene(QPointF(0, 0)); return round(o.x() + q("ox") - q("sx") + x * q("k")), round(o.y() + q("oy") - q("sy") + y * q("k"))
    def trascina(s, a, b):
        QTest.mousePress(s.w, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(*a))
        for i in range(1, 9): QTest.mouseMove(s.w, QPoint(a[0] + (b[0] - a[0]) * i // 8, a[1] + (b[1] - a[1]) * i // 8)); s.pausa(.03)
        QTest.mouseRelease(s.w, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(*b)); app.processEvents()
