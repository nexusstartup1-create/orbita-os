"""Cometa: i preferiti presi da un altro browser e la stampa di una pagina vera.   python3 -B prove/prova-preferiti.py   (in orbita-prove-agente)"""
import json, os, sys, tempfile, time
H = tempfile.mkdtemp(); B = H + "/bin"; os.makedirs(B); os.makedirs(H + "/run", 0o700); C = os.path.dirname(os.path.abspath(__file__)) + "/../config/includes.chroot/usr/lib/cometa"
os.environ.update(HOME=H, XDG_CONFIG_HOME=H, XDG_DATA_HOME=H, XDG_CACHE_HOME=H, XDG_RUNTIME_DIR=H + "/run", PATH=B + ":" + os.environ["PATH"], QT_QPA_PLATFORM="offscreen", QTWEBENGINE_DISABLE_SANDBOX="1", QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --disable-gpu", QT_QUICK_BACKEND="software")
open(B + "/orbita-stampa", "w").write(f'#!/bin/sh\necho "$1" > {H}/stampato\n'); os.chmod(B + "/orbita-stampa", 0o755)
open(H + "/p.html", "w").write("<title>La mia / pagina</title><h1>Ciao</h1>"); sys.path.insert(0, C); sys.argv = ["cometa", "file://" + H + "/p.html"]
import cometa
from PySide6.QtCore import QTimer, Qt, QEvent
from PySide6.QtGui import QGuiApplication, QKeyEvent
male = 0; fatto = []
def ok(n, c, x=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + n, "" if c else x)
def oggetto():
    e = [o for o in QGuiApplication.instance().topLevelWindows() if o.isVisible()][0]; from PySide6.QtQml import QQmlEngine
    return e, QQmlEngine.contextForObject(e).contextProperty("cometa")
def uno():
    w, c = oggetto(); fatto.append(1); prima = len(c.favorites)
    open(H + "/a.html", "w").write('<!DOCTYPE NETSCAPE-Bookmark-file-1><DL><p><DT><H3>Barra</H3><DL><p><DT><A HREF="https://a.it/?x=1&amp;y=2" ADD_DATE="1" ICON="data:x">Uno &amp; <b>due</b></A>\n<DT><a href="https://a.it/?x=1&amp;y=2">doppio</a><DT><A HREF="javascript:alert(1)">cattivo</A><DT><A HREF="file:///etc/passwd">file</A></DL></DL>')
    ok("html: uno nuovo, doppi e indirizzi strani fuori", c.importFavorites("file://" + H + "/a.html") == 1 and c.favorites[-1]["url"] == "https://a.it/?x=1&y=2" and c.favorites[-1]["title"] == "Uno & due", str(c.favorites))
    json.dump({"roots": {"bookmark_bar": {"type": "folder", "children": [{"type": "url", "name": "B", "url": "https://b.it/"}, {"type": "folder", "children": [{"type": "url", "name": "C", "url": "https://c.it/"}]}]}}}, open(H + "/Bookmarks", "w"))
    ok("Chrome: anche nelle cartelle", c.importFavorites("file://" + H + "/Bookmarks") == 2); ok("seconda volta: niente doppi", c.importFavorites("file://" + H + "/Bookmarks") == 0)
    open(H + "/x.html", "w").write("{rotto"); ok("file sbagliato", c.importFavorites("file://" + H + "/x.html") == -1 and c.importFavorites("file:///non-esiste") == -1); ok("restano salvati e quelli di prima ci sono", len(c.favorites) == prima + 3)
    for t in (QEvent.KeyPress, QEvent.KeyRelease): QGuiApplication.postEvent(w, QKeyEvent(t, Qt.Key_P, Qt.ControlModifier, "\x10"))
    QTimer.singleShot(5000, due)
def due():
    p = open(H + "/stampato").read().strip() if os.path.exists(H + "/stampato") else ""; ok("Ctrl+P: la pagina arriva alla stampa", p == H + "/run/orbita-stampa/La mia pagina.pdf" and open(p, "rb").read(5) == b"%PDF-", p)
    print("RISULTATO preferiti e stampa:", "tutto bene" if not male else f"{male} male"); sys.stdout.flush(); os._exit(bool(male))
QTimer.singleShot(0, lambda: None) if QGuiApplication.instance() else None
import threading
vero = cometa.QGuiApplication.exec
def exec_(*a): QTimer.singleShot(6000, uno); return vero()
cometa.QGuiApplication.exec = staticmethod(exec_)
threading.Timer(60, lambda: (print("  MALE  tempo scaduto"), os._exit(1))).start(); cometa.main()
