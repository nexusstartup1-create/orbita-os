"""Fotografa File, Note, Programmi, Immagini e Calcolatrice con dati finti.   python -I prove/foto-altre.py USCITA [scuro] [lingua=xx] [app…]   (serve PySide6)"""
import glob, importlib.util, json, os, shutil, sys, tempfile, time
OUT, *ARG = sys.argv[1:]; dark = "scuro" in ARG; lang = next((a[7:] for a in ARG if a.startswith("lingua=")), ""); only = [a for a in ARG if a != "scuro" and "=" not in a]
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); A = R + "/usr/lib/orbita/app"
if len(only) != 1:       # una app per processo, tutte insieme
    import subprocess
    ps = [subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), OUT, *[a for a in ARG if a == "scuro" or "=" in a], n]) for n in only or ("file", "home", "note", "testo", "programmi", "motore", "immagini", "foto")]
    sys.exit(max(p.wait() for p in ps))
H = tempfile.mkdtemp(); os.makedirs(H + "/.config/orbita"); os.makedirs(H + "/run")
os.environ.update(HOME=H, QT_QPA_PLATFORM=os.environ.get("PIATTA", "offscreen"), XDG_RUNTIME_DIR=H + "/run")
open(H + "/.config/orbita/tema-app", "w").write("scuro" if dark else "chiaro"); open(H + "/.config/orbita/lingua", "w").write(lang)
for d in ("Scrivania", "Documenti", "Immagini", "Musica", "Scaricati", "Video", "Documenti/Università", "Documenti/Bollette", "Documenti/Viaggi"): os.makedirs(f"{H}/{d}", exist_ok=True)
for n, t in (("Lista della spesa", "Pane, latte e uova\nIl caffè buono\nPile per il telecomando"), ("Idee per il viaggio", "Lisbona a maggio, quattro giorni\n\nTreno o aereo?"), ("Ricette", "Torta di mele della nonna\n\n3 mele, 200 g di farina")): open(f"{H}/Documenti/{n}.txt", "w").write(t)
for n in ("Preventivo.pdf", "Conti 2026.ods", "Musica.mp3"): open(f"{H}/Documenti/{n}", "w").write("x" * 4000)
for i, f in enumerate(sorted(glob.glob(R + "/usr/share/backgrounds/orbita/*.jpg"))[:6]): shutil.copy(f, f"{H}/Immagini/Foto {i + 1}.jpg")
shutil.copy(sorted(glob.glob(R + "/usr/share/backgrounds/orbita/*.jpg"))[0], H + "/Documenti/Panorama.jpg")
sp = importlib.util.spec_from_file_location("app", A + "/orbita-app.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
from PySide6.QtCore import QUrl
from PySide6.QtGui import QFontDatabase
app = m.QGuiApplication([])
for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True): QFontDatabase.addApplicationFont(f)
os.makedirs(H + "/Documenti/Note")
for i, (a, g) in enumerate((("Weekend al lago\n\nPartiamo venerdì dopo le sei. Portare la tenda grande e i giochi.\n\nDa comprare:\n- carbonella\n- acqua\n- crema solare", 0), ("Libri da leggere\nLe città invisibili\nIl nome della rosa", 0), ("Riunione di lunedì\nParlare del nuovo sito e delle foto", 1), ("Lista della spesa\nPane, latte, uova", 3), ("Ricetta della torta\n3 mele, 200 g di farina", 30))):
    open(f"{H}/Documenti/Note/n{i}.txt", "w").write(a); os.utime(f"{H}/Documenti/Note/n{i}.txt", (time.time() - g * 86400 - i * 60,) * 2)
n = only[0]; arg = {"file": [H + "/Documenti"], "testo": [H + "/Documenti/Idee per il viaggio.txt"], "foto": [H + "/Immagini/Foto 2.jpg"]}.get(n, [])
s = m.Sys(arg); e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", s)
e.load(QUrl.fromLocalFile(f"{A}/{m.APPS[{"testo": "note", "foto": "immagini", "motore": "programmi", "home": "file"}.get(n, n)]}.qml")); w = e.rootObjects()[0]; t = time.time()
if n == "programmi": app.processEvents(); time.sleep(.3); app.processEvents(); s.programsReady.emit({"pronto": True, "programmi": [{"nome": x, "icona": "", "file": x} for x in ("Notepad++", "7-Zip", "IrfanView")]})
if n == "motore": app.processEvents(); time.sleep(.3); app.processEvents(); s.programsReady.emit({"pronto": True, "programmi": []})
while time.time() - t < 2.5: app.processEvents(); time.sleep(.01)
os.makedirs(OUT, exist_ok=True); w.grabWindow().save(f"{OUT}/{n}{'-scuro' if dark else ''}{'-' + lang if lang else ''}.png"); os._exit(0)
