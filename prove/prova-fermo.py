"""«Meno movimento» nelle app: acceso azzera le quattro durate, spento le riporta, senza riavviare l'app.   python3 -B prove/prova-fermo.py   (serve PySide6)"""
import importlib.util, os, sys, tempfile, time
H = tempfile.mkdtemp(); A = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../config/includes.chroot/usr/lib/orbita/app"); os.makedirs(H + "/.config/orbita"); os.makedirs(H + "/run")
os.environ.update(HOME=H, XDG_RUNTIME_DIR=H + "/run", QT_QPA_PLATFORM="offscreen"); F = H + "/.config/orbita/meno-movimento"; sys.path.insert(0, A)
s = importlib.util.spec_from_file_location("orbita_app", A + "/orbita-app.py"); m = importlib.util.module_from_spec(s); sys.modules["orbita_app"] = m; s.loader.exec_module(m)
app = m.QGuiApplication([]); S = m.Sys([]); e = m.QQmlApplicationEngine(); e.rootContext().setContextProperty("Sys", S)
from PySide6.QtCore import QUrl
e.loadData(b'import QtQuick\nimport "ui"\nItem { property var d: [Ui.rapido, Ui.breve, Ui.medio, Ui.lungo] }', QUrl.fromLocalFile(A + "/x.qml")); o = e.rootObjects()[0]
def d(t=3, vuole=None):
    f = time.time() + t
    while time.time() < f:
        app.processEvents(); time.sleep(.02); v = o.property("d"); v = [int(x) for x in (v.toVariant() if hasattr(v, "toVariant") else v)]
        if v == vuole: break
    return v
male = 0
for nome, acceso, vuole in (("di partenza", 0, [90, 160, 240, 420]), ("acceso", 1, [0] * 4), ("rispento", 0, [90, 160, 240, 420])):
    open(F, "w").close() if acceso else os.path.exists(F) and os.remove(F)
    v = d(6, vuole); male += v != vuole; print("  ok " if v == vuole else "  MALE", nome, v)
sys.stdout.flush(); os._exit(bool(male))
