"""Quello che serve all'app Progetti. Il lavoro lo fa il comando «bottega», lo stesso del terminale."""
import importlib.machinery, importlib.util, os, shutil, subprocess, threading
from PySide6.QtCore import QObject, Signal, Slot

B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../local/bin/bottega")
_l = importlib.machinery.SourceFileLoader("bottega", B); _s = importlib.util.spec_from_loader("bottega", _l); _s.cached = None; bottega = importlib.util.module_from_spec(_s)
import sys
_n, sys.dont_write_bytecode = sys.dont_write_bytecode, True; _l.exec_module(bottega); sys.dont_write_bytecode = _n


class Officina(QObject):
    progetti = Signal("QVariantList"); porte = Signal("QVariantList"); attrezzi = Signal("QVariantList")
    creato = Signal(bool, str)           # riuscito, cartella oppure perché no
    _poi = Signal(object)

    def __init__(self):
        super().__init__(); self._poi.connect(lambda f: f()); self._corre = set()

    def _via(self, nome, f, segnale):
        """in sottofondo, una lettura per tipo alla volta"""
        if nome in self._corre: return
        self._corre.add(nome)
        def go():
            try: r = f()
            except (Exception, SystemExit): r = None
            def fine():
                self._corre.discard(nome)
                if r is not None: segnale.emit(r)
            try: self._poi.emit(fine)
            except RuntimeError: pass    # finestra già chiusa
        threading.Thread(target=go, daemon=True).start()

    @Slot()
    def leggi(self): self._via("p", bottega.tutti, self.progetti); self.leggiPorte()
    @Slot()
    def leggiPorte(self): self._via("a", lambda: [x for x in bottega.ascolto() if x["pid"]], self.porte)
    @Slot()
    def leggiAttrezzi(self): self._via("t", bottega.attrezzi, self.attrezzi)

    def _spawn(self, *a, d=None):
        try: subprocess.Popen(a, cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError: pass
    @Slot(str)
    def avvia(self, d): self._spawn("orbita-terminal", "--hold", "bottega", "avvia", d=d)
    @Slot(str)
    def prova(self, d): self._spawn("orbita-terminal", "--hold", "bottega", "prova", d=d)
    @Slot(str)
    def terminale(self, d): self._spawn("orbita-terminal", d=d)
    @Slot(str)
    def cartella(self, d): self._spawn("orbita-app", "file", d)
    @Slot(str)
    def editor(self, d):
        e = next((x for x in ("code", "codium", "code-oss", "zed") if shutil.which(x)), None)
        self._spawn(e, d) if e else self._spawn("orbita-terminal", "bottega", "apri", d=d)
    @Slot(int)
    def web(self, p): self._spawn("xdg-open", f"http://127.0.0.1:{int(p)}")
    @Slot(int)
    def ferma(self, p):
        self._via(f"f{p}", lambda: (subprocess.run([B, "libera", str(int(p)), "--si"], capture_output=True, stdin=subprocess.DEVNULL, timeout=15), bottega.ascolto())[1] and [x for x in bottega.ascolto() if x["pid"]], self.porte)
    @Slot(str)
    def installa(self, n):
        if n in bottega.ATTREZZI: self._spawn("orbita-terminal", "--hold", "bottega", "attrezzi", n)
    @Slot(str, str)
    def crea(self, tipo, nome):
        def go():
            if tipo not in bottega.TIPI: return
            if tipo == "react" and not shutil.which("npm"): r = (False, "Serve Node: installalo dalla pagina Attrezzi.")
            else:
                try: x = subprocess.run([B, "nuovo", tipo, nome], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180, env=dict(os.environ, NO_COLOR="1"))
                except (OSError, subprocess.TimeoutExpired): x = None
                r = (True, "") if x and x.returncode == 0 else (False, (x.stderr.strip().splitlines() or [""])[-1] if x else "")
            try: self._poi.emit(lambda: self.creato.emit(*r))
            except RuntimeError: pass
        threading.Thread(target=go, daemon=True).start()
