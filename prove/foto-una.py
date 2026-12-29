"""Fotografa una schermata alla volta, con dati finti: mente, progetti, stampa, cometa, inizio (ufficio), calcolatrice.   python3 -B prove/foto-una.py USCITA NOME [scuro] [LxA]   (serve PySide6)"""
import glob, importlib.util, json, os, runpy, sys, tempfile, time
OUT, NOME, *ARG = sys.argv[1:]; dark = "scuro" in ARG; mis = next((a for a in ARG if "x" in a), ""); H = tempfile.mkdtemp(); R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot")); A = os.environ.get("APP_DIR") or R + "/usr/lib/orbita/app"
for d in ("/.config/orbita", "/run", "/bin", "/Documenti"): os.makedirs(H + d, exist_ok=True)
os.environ.update(HOME=H, XDG_RUNTIME_DIR=H + "/run", QT_QPA_PLATFORM=os.environ.get("PIATTA", "offscreen"), PATH=H + "/bin:" + os.environ["PATH"], QTWEBENGINE_DISABLE_SANDBOX="1", QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --disable-gpu"); os.makedirs(OUT, exist_ok=True)
for k, v in (("tema-app", "scuro" if dark else "chiaro"), ("tema", "scuro" if dark else "chiaro"), ("lingua", "it"), ("nome", "Prova")): open(f"{H}/.config/orbita/{k}", "w").write(v)
for n, t in (("lpstat", r'''case "$1" in -r) echo "scheduler is running";; -e) printf 'HP_LaserJet_MFP\nEPSON_ET_2850\n';; -d) echo "system default destination: HP_LaserJet_MFP";; esac'''), ("lpoptions", "echo 'PageSize/Media Size: *A4 A5 Letter'"), ("lp", ""), ("cupsd", "")): open(f"{H}/bin/{n}", "w").write("#!/bin/sh\n" + t + "\n"); os.chmod(f"{H}/bin/{n}", 0o755)
dove = f"{OUT}/{NOME}{'-scuro' if dark else ''}.png"
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtQuick import QQuickWindow      # senza, le finestre non si sanno fotografare
def caratteri(): [QFontDatabase.addApplicationFont(f) for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True)]
if NOME.startswith("cometa"):                # il programma vero: si fotografa e si chiude
    vero = QGuiApplication.exec
    def scatta(): w = max(QGuiApplication.topLevelWindows(), key=lambda w: w.width() * w.height()); w.grabWindow().save(dove); os._exit(0)
    def parti(*a): caratteri(); QTimer.singleShot(5000, scatta); return vero()
    QGuiApplication.exec = staticmethod(parti); sys.argv = ["cometa.py"] + (["--privata"] if dark else []); sys.path.insert(0, R + "/usr/lib/cometa"); runpy.run_path(R + "/usr/lib/cometa/cometa.py", run_name="__main__"); os._exit(1)
def porta(n, f): s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
sys.path.insert(0, A); m = porta("orbita_app", A + "/orbita-app.py"); app = m.QGuiApplication([]); caratteri(); guai = []
def gira(s):
    f = time.time() + s
    while time.time() < f: app.processEvents(); time.sleep(.01)
def apri(qml, arg=(), **c):
    s = m.Sys(list(arg)); e = m.QQmlApplicationEngine(); e.warnings.connect(lambda w: guai.extend(x.toString() for x in w)); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", s)
    for k, v in c.items(): e.rootContext().setContextProperty(k, v); k == "Uff" and e.addImageProvider("ufficio", v.strati); k == "Men" and setattr(v, "sys", s)
    e.load(QUrl.fromLocalFile(f"{A}/{qml}.qml")); w = e.rootObjects()[0]
    if mis: w.setWidth(int(mis.split("x")[0])); w.setHeight(int(mis.split("x")[1]))
    w.requestActivate(); w.tieni = (s, e, c); return w
if NOME == "progetti":
    o = porta("officina", A + "/officina.py").Officina(); o.leggi = lambda: 0; o.leggiEditor = lambda: o.editori.emit(True); N = int(time.time()); w = apri("Progetti", ["progetti"], Off=o); gira(1)
    X = lambda n, l, c, r, k, a, i, u, t: dict(nome=n, cartella=H + "/Progetti/" + n, lingua=l, colore=c, ramo=r, cambiati=k, avanti=a, indietro=i, ultimo=u, ora=N - t, avvia="npm run dev", git=True)
    o.progetti.emit([X("negozio-di-fiori", "Next.js", "#55C5F0", "carrello", 4, 2, 0, "Aggiunge il carrello", 600), X("stazione-meteo", "Python", "#4B8BD8", "main", 0, 0, 0, "Legge il sensore ogni minuto", 9000), X("motore-fisico", "Rust", "#DE7A4A", "collisioni", 1, 0, 3, "Corregge i rimbalzi", 90000)]); o.porte.emit([])
elif NOME == "stampa":
    f = H + "/Documenti/Lettera.txt"; open(f, "w").write("Cara nonna,\n\nti scrivo dal lago.\n" * 12); w = apri("Stampa", [f], Sta=porta("foglio_stampa", A + "/foglio_stampa.py").Stampa())
elif NOME in ("mente", "cervello"):
    os.makedirs(H + "/Documenti/Mente", exist_ok=True); M = porta("mente", A + "/mente.py").Mente(); w = apri("Mente", [], Men=M); gira(1); NOME == "cervello" and w.mostraCervello()
elif NOME.startswith("inizio-"): w = apri("Ufficio", [], Uff=porta("ufficio", A + "/ufficio.py").Ufficio(NOME[7:]))
elif NOME == 'idea-ripiano': w = apri('../../../../../../prove/idea-ripiano')
else: w = apri(m.APPS.get(NOME, NOME))
gira(2); w.grabWindow().save(dove); [print("QML", x) for x in guai[:8]]; os._exit(0)
