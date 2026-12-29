"""Quello che serve alla finestra di stampa: parla con stampa.py in un filo a parte."""
import importlib.util, os, threading
try: from lingua import T
except ImportError: T = lambda k, *a: k
from PySide6.QtCore import QObject, Signal, Slot
_s = importlib.util.spec_from_file_location("stampa", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stampa.py")); S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
# i testi che stampa.py può rispondere, qui perché si traducano
RISPOSTE = [T("Le pagine non vanno bene: scrivi per esempio 1-3, 7."), T("Questa stampante non c'è più."), T("Il file non c'è più."), T("Questo tipo di file non si può stampare."), T("La stampante non ha accettato il foglio. Controlla che sia accesa.")]


class Stampa(QObject):
    letto = Signal("QVariantMap")
    fatto = Signal(str)                      # vuoto = partita

    @Slot()
    def leggi(s): threading.Thread(target=lambda: s.letto.emit(S.stato()), daemon=True).start()

    @Slot(str, str, int, str, bool, bool)
    def manda(s, f, p, n, pag, fronte, grigio): threading.Thread(target=lambda: s.fatto.emit(T(S.stampa(f, p, n, pag, fronte, grigio))), daemon=True).start()

    @Slot(str)
    def usato(s, f):
        """un file di passaggio (una pagina di Cometa, un documento aperto): finito, si butta. Solo se sta nella cartella di passaggio"""
        d = os.path.realpath(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/nessuna"), "orbita-stampa"))
        if os.path.realpath(f).startswith(d + os.sep):
            try: os.unlink(f)
            except OSError: pass
