"""Le miniature dei modelli di Impagina, disegnate dal compositore vero.   python3 -B strumenti/impagina-modelli.py [CARTELLA per vedere tutte le pagine]   (serve PySide6, e i caratteri di Orbita installati)"""
import importlib.util, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); Q = R + "/usr/lib/orbita/app/impagina"
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QImage
app = QGuiApplication([])
def pezzo(n): s = importlib.util.spec_from_file_location(n, f"{Q}/{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
M, C, MOD = pezzo("motore"), pezzo("carte"), pezzo("modelli")
for n in MOD.NOMI:
    t = tempfile.mkdtemp(); d = C.sano(MOD.fai(n, lambda f: C.metti_foto(f"{Q}/foto/{f}", t)), M.meta); F = M.Foto(t); c = M.Compositore(d, F); mis = {x: (M.apri_foto(f"{t}/{x}").width(), M.apri_foto(f"{t}/{x}").height()) for x in C.usate(d)}
    M.immagine(d, F, 0, 1240, c).scaled(620, 620, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB32).save(f"{Q}/foto/m-{n}.jpg", None, 88)
    if sys.argv[1:]: [M.immagine(d, F, i, 1100, c).save(f"{sys.argv[1]}/{n}-{i + 1}.png") for i in range(len(d["pagine"]))]
    print(n, [(g["k"], g["pag"], g["id"], g["v"]) for g in M.controlla(d, c, mis)])
