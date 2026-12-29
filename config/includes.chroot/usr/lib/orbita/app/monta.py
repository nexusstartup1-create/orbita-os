"""Monta: il video che si monta. Qui c'è quello che la finestra (Monta.qml) può chiedere; il lavoro vero è in monta/:
progetto.py (tracce e pezzi), media.py (ffmpeg e file), grafo.py (dal progetto a ffmpeg), titoli.py, gira.py (anteprima ed esportazione)."""
import copy, fcntl, hashlib, importlib.util, json, os, queue, re, subprocess, sys, threading, time
from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, Property, QSize, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtMultimedia import QVideoFrame, QVideoFrameFormat, QVideoSink      # prima che la finestra passi lo schermo: se no PySide non sa che cos'è

QUI = os.path.dirname(os.path.abspath(__file__))
def _porta(n): s = importlib.util.spec_from_file_location("monta_" + n, os.path.join(QUI, "monta", n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P, M, G, TI, R = (_porta(n) for n in ("progetto", "media", "grafo", "titoli", "gira"))
STATO = os.path.expanduser("~/.local/state/orbita/app/monta.json")
SUONI = (".mp3", ".wav", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".aif", ".aiff", ".wma", ".amr", ".caf", ".ac3", ".ape", ".wv")
FILM = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mpg", ".mpeg", ".mts", ".m2ts", ".ts", ".wmv", ".flv", ".3gp", ".ogv", ".dv", ".mxf", ".gif", ".vob")


def video_dir():
    try:
        for r in open(os.path.expanduser("~/.config/user-dirs.dirs"), encoding="utf-8"):
            if m := re.match(r'XDG_VIDEOS_DIR="(.+)"', r): return m[1].replace("$HOME", os.path.expanduser("~"))
    except OSError: pass
    return os.path.expanduser("~/Video")
def js(x): return x.toVariant() if hasattr(x, "toVariant") else x


class Pezzi(QAbstractListModel):
    """i pezzi per la finestra: cambia solo quello che è cambiato, così niente sfarfalla e chi si sta trascinando resta vivo"""
    def __init__(s): super().__init__(); s.L = []
    def rowCount(s, _=QModelIndex()): return len(s.L)
    def roleNames(s): return {256: b"c"}
    def data(s, i, r=256): return s.L[i.row()] if r == 256 and 0 <= i.row() < len(s.L) else None
    def metti(s, nuovi):
        ids = {c["id"] for c in nuovi}
        for i in range(len(s.L) - 1, -1, -1):
            if s.L[i]["id"] not in ids: s.beginRemoveRows(QModelIndex(), i, i); del s.L[i]; s.endRemoveRows()
        dove = {c["id"]: i for i, c in enumerate(s.L)}
        for c in nuovi:
            i = dove.get(c["id"])
            if i is None: s.beginInsertRows(QModelIndex(), len(s.L), len(s.L)); s.L.append(copy.deepcopy(c)); s.endInsertRows()
            elif s.L[i] != c: s.L[i] = copy.deepcopy(c); s.dataChanged.emit(s.index(i), s.index(i), [256])


class Onde(QQuickImageProvider):
    """image://onda/MATERIALE/PIXEL_AL_SECONDO/QUALE/ALTEZZA/COLORE: un tassello largo 256 dell'onda"""
    def __init__(s): super().__init__(QQuickImageProvider.ImageType.Image); s.dati = {}
    def requestImage(s, che, size, want):
        im = QImage(256, 1, QImage.Format.Format_ARGB32_Premultiplied)
        try:
            i, pps, n, h, col = che.split("/"); pps, n, h = float(pps), int(n), max(4, min(400, int(h))); d = s.dati.get(i) or b""; im = QImage(256, h, QImage.Format.Format_ARGB32_Premultiplied); im.fill(0); g = QPainter(im); c = QColor("#" + col); k = M.PICCHI / pps
            for x in range(256):
                a = (n * 256 + x) * k; t = d[int(a):max(int(a) + 1, int(a + k))]
                if not t: continue
                v = max(1, round((max(t) / 255) ** .7 * (h - 2))); g.fillRect(x, (h - v) // 2, 1, v, c)
            g.end()
        except (ValueError, ZeroDivisionError): im.fill(0)
        if size is not None and hasattr(size, "setWidth"): size.setWidth(im.width()); size.setHeight(im.height())
        return im


class Monta(QObject):
    cambiato = Signal(); mediaCambiati = Signal(); oraCambiata = Signal(); vaCambiato = Signal(); uscitaCambiata = Signal(); lavoriCambiati = Signal(); statoCambiato = Signal()
    detto = Signal(str, str)                  # (che cosa, dettaglio): la finestra lo dice con parole sue
    scelti = Signal("QVariantList")           # pezzi appena nati, da selezionare
    _dopo = Signal(object)

    def __init__(s, casse=None):
        super().__init__(); s.p = P.nuovo(); s.path = ""; s.modello = Pezzi(); s.onde = Onde(); s.F, s.FE = G.Fonti(M, TI), G.Fonti(M, TI, True); s._ora = 0; s.passato, s.futuro, s.prima = [], [], None; s.sporco = False; s.aperto = False; s.blocco = None; s.salvato = ""
        s.argomenti = []; s.info = {}; s.appunti = []; s.lav = {}; s.uscita = {"va": False, "k": 0., "resta": -1., "esito": "", "file": ""}; s.sink = s.sink2 = None; s.visto = None; s.chieste = {}; s.giro = 0; s.ferma_lavori = threading.Event(); s.mancano = set(); s._volume = 1.
        s._dopo.connect(lambda f: f()); s.code = {"svelti": queue.PriorityQueue(), "lenti": queue.PriorityQueue()}; s.conta = 0
        for q in s.code.values(): threading.Thread(target=s._lavora, args=(q,), daemon=True).start()
        s.fermo, s.fermo2 = R.Fermo(M), R.Fermo(M); s.fermo.pronto.connect(s._fermo); s.fermo2.pronto.connect(s._fermo2)
        s.ant = R.Anteprima(M, G, P, casse); s.ant.quadro.connect(s._quadro); s.ant.posizione.connect(s._posizione); s.ant.finita.connect(s._finita); s.ant.errore.connect(lambda e: s.detto.emit("guasto", e[:300]))
        s.esp = R.Esporta(M, G, P); s.esp.avanti.connect(lambda k, r: s._uscita(k=k, resta=r)); s.esp.fatto.connect(lambda f, x: s._uscita(va=False, esito="fatto" + (":" + x if x else ""), file=f)); s.esp.guasto.connect(lambda e: s._uscita(va=False, esito="annullato" if e == "annullato" else "spazio" if e == "spazio" else "guasto:" + e[:300]))
        s.t_salva = QTimer(s, singleShot=True, interval=1200); s.t_salva.timeout.connect(lambda: s.salva()); s.t_vai = QTimer(s, singleShot=True, interval=300); s.t_vai.timeout.connect(lambda: s._gioca() if s.ant.va else None)
        QTimer.singleShot(4000, lambda: threading.Thread(target=M.pulizia, args=({M.chiave(m["path"]) for m in s.p["media"].values() if os.path.isfile(m["path"])} | {"titoli"},), daemon=True).start())

    # ── quello che la finestra vede ──
    pezzi = Property(QObject, lambda s: s.modello, constant=True)
    elenco = Property("QVariantList", lambda s: s.modello.L, notify=cambiato)
    tracce = Property("QVariantList", lambda s: s.p["tracce"], notify=cambiato)
    forma = Property(str, lambda s: s.p["forma"], notify=cambiato)
    fps = Property(float, lambda s: P.fps(s.p), notify=cambiato)
    durata = Property(int, lambda s: P.durata(s.p), notify=cambiato)
    puoAnnulla = Property(bool, lambda s: bool(s.passato), notify=cambiato)
    puoRipetere = Property(bool, lambda s: bool(s.futuro), notify=cambiato)
    incollabile = Property(bool, lambda s: bool(s.appunti), notify=cambiato)
    attivo = Property(bool, lambda s: s.aperto, notify=statoCambiato)
    nome = Property(str, lambda s: os.path.basename(s.path)[:-6] if s.path else "", notify=statoCambiato)
    percorso = Property(str, lambda s: s.path, notify=statoCambiato)
    stato = Property(str, lambda s: s.salvato, notify=statoCambiato)
    ora = Property(int, lambda s: s._ora, notify=oraCambiata)
    va = Property(bool, lambda s: s.ant.va, notify=vaCambiato)
    fuori = Property("QVariantMap", lambda s: s.uscita, notify=uscitaCambiata)
    lavori = Property("QVariantList", lambda s: [{"nome": n, "k": k} for n, k in s.lav.values()], notify=lavoriCambiati)
    volume = Property(float, lambda s: s._volume, notify=vaCambiato)
    @Slot(float)
    def metti_volume(s, v): s._volume = max(0., min(1., v)); s.ant.metti_volume(s._volume); s.vaCambiato.emit()
    def _mat(s):
        usati = {c["m"] for c in s.p["pezzi"]}
        return [{"id": i, "nome": m["nome"], "tipo": m["tipo"], "dur": m["dur"], "w": m["w"], "h": m["h"], "suono": m["suono"], "ritmo": m["ritmo"][0] / m["ritmo"][1], "path": m["path"], "usato": i in usati, "manca": i in s.mancano, **{"min": 0, "nmin": 1, "dove": "", "onda": False, "leggera": 1., **s.info.get(i, {})}} for i, m in s.p["media"].items()]
    materiali = Property("QVariantList", _mat, notify=mediaCambiati)

    # ── lavori in sottofondo ──
    def _lavora(s, q):
        while True:
            _, _, f = q.get()
            if f is None: return
            try: f()
            except M.Fermato: return
            except Exception as e: s.detto.emit("guasto", str(e)[:300])
    def _metti(s, coda, peso, f): s.conta += 1; s.code[coda].put((peso, s.conta, f))
    def _di(s, i, **k): s._dopo.emit(lambda: (s.info.setdefault(i, {}).update(k), s.mediaCambiati.emit()))
    def _lav(s, i, nome, k):
        def f():
            if k is None: s.lav.pop(i, None)
            else: s.lav[i] = (nome, k)
            s.lavoriCambiati.emit()
        s._dopo.emit(f)
    def _prepara(s, i):
        m = copy.deepcopy(s.p["media"][i])
        if i in s.info or not os.path.isfile(m["path"]): return
        s.info[i] = {}; M.usata(m["path"]); d = os.path.join(M.CACHE, M.chiave(m["path"])); fermo = s.ferma_lavori; pes = M.pesante(m) and not M.leggera(m)
        def vista(solo=None):
            n = M.quante(m) if solo is None else solo
            if not fermo.is_set(): (M.fai_miniature(m, fermo, lambda k: s._di(i, min=k, nmin=M.quante(m), dove=QUrl.fromLocalFile(d).toString())))
        def onda():
            f = M.fai_onda(m, fermo); s.onde.dati[i] = open(f, "rb").read(); s._di(i, onda=True)
        def leggera():
            ult = [0.]
            def dice(k):
                if time.monotonic() - ult[0] > .4: ult[0] = time.monotonic(); s._lav(i, m["nome"], k); s._di(i, leggera=k * .99)
            s._di(i, leggera=0.)
            try: M.fai_leggera(m, fermo, dice); s._di(i, leggera=1.); s._dopo.emit(s._rinfresca); s._metti("svelti", 3, vista)
            except M.Guasto as e: s._di(i, leggera=-1.); s.detto.emit("spazio-leggera" if str(e) == "spazio" else "senza-leggera", m["nome"]); s._metti("svelti", 3, vista)
            finally: s._lav(i, "", None)
        def prima():                          # subito una miniatura, le altre quando c'è la copia leggera
            uno = {**m, "dur": .5}; M.fai_miniature(uno, fermo, lambda k: s._di(i, min=1, nmin=M.quante(m), dove=QUrl.fromLocalFile(d).toString()))
        if m["tipo"] != "audio": s._metti("svelti", 1, prima if pes else vista)
        if m["suono"]: s._metti("svelti", 2, onda)
        if pes: s._di(i, leggera=0.); s._metti("lenti", m["dur"], leggera)

    # ── cambiare il progetto ──
    def _fatto(s, rinfresca=True):
        s.modello.metti(s.p["pezzi"]); s.sporco = True; s.t_salva.start(); s.cambiato.emit(); s.mediaCambiati.emit()
        if rinfresca: s._rinfresca()
    def _segna(s): s._chiudi_tocco(); s.passato.append(json.dumps(s.p)); del s.passato[:-150]; s.futuro.clear()
    def _chiudi_tocco(s):
        if s.prima is not None:
            if s.prima != json.dumps(s.p): s.passato.append(s.prima); del s.passato[:-150]; s.futuro.clear()
            s.prima = None
    def _torna(s, da, a):
        s._chiudi_tocco()
        if not da: return
        a.append(json.dumps(s.p)); vie = {i: m["path"] for i, m in s.p["media"].items()}; s.p = json.loads(da.pop())
        for i, m in s.p["media"].items(): m["path"] = vie.get(i, m["path"]); s._prepara(i)
        s._controlla(); s._fatto()
    @Slot()
    def annulla(s): s._chiudi_tocco(); s._torna(s.passato, s.futuro)
    @Slot()
    def ripeti(s): s._torna(s.futuro, s.passato)
    def _chiusa(s, tr): t = P.traccia(s.p, tr); return not t or bool(t.get("chiusa"))
    def _presi(s, ids): L = set(js(ids)); return sorted((c for c in s.p["pezzi"] if c["id"] in L and not s._chiusa(c["tr"])), key=lambda c: c["a"])
    def _va_bene(s, c, tr):
        t = P.traccia(s.p, tr); m = s.p["media"].get(c["m"])
        return bool(t) and not t.get("chiusa") and (t["t"] == "v" and (not m or m["tipo"] != "audio") or t["t"] == "a" and bool(m) and m["tipo"] == "audio") or bool(t) and not t.get("chiusa") and t["t"] == "a" and bool(m) and m["tipo"] == "video" and P.traccia(s.p, c["tr"] or "")["t"] == "a"

    @Slot(str, str, int)
    def aggiungi(s, mid, tr, a):
        """un materiale sulla linea del tempo. a<0: in fondo; traccia vuota: la prima adatta"""
        if mid not in s.p["media"]: return
        s._segna(); c = s._nuovo_pezzo(mid, tr, a); s._fatto(); s.scelti.emit([c["id"]])
    def _nuovo_pezzo(s, mid, tr, a):
        m = s.p["media"][mid]; tipo = "a" if m["tipo"] == "audio" else "v"; n = max(1, int(m["dur"] * P.fps(s.p) + .02)) if m["tipo"] != "foto" else round(4 * P.fps(s.p)); c = P.pezzo(m=mid, n=n); t = P.traccia(s.p, tr)
        if not t or t["t"] != tipo or t.get("chiusa"):
            base = [x["id"] for x in s.p["tracce"] if x["t"] == tipo and not x.get("chiusa")]; tr = (base[-1] if tipo == "v" else base[0]) if base else P.traccia_nuova(s.p, tipo)
        if a < 0: a = max((P.fine(x) for x in P.su(s.p, tr)), default=0) if tipo == "v" else 0; a = a if tipo == "v" else max((P.fine(x) for x in P.su(s.p, tr)), default=0)
        s.p["pezzi"].append(c); c["tr"] = tr; P.posa(s.p, c, tr, a); return c
    @Slot(str, int)
    def titolo(s, stile, a):
        s._segna(); a = max(0, a); n = round(3 * P.fps(s.p)); tr = s._sopra(a, n); c = P.pezzo(tr=tr, a=a, n=n, fin=round(P.fps(s.p) * .3), fout=round(P.fps(s.p) * .3), titolo={**P.TITOLO, "stile": stile if stile in P.STILI else "grande", "dove": {"sottotitolo": "basso", "due-righe": "basso"}.get(stile, "centro"), "testo": {"due-righe": "Nome Cognome\nChi è, in due parole", "sottotitolo": "Scrivi qui il sottotitolo"}.get(stile, "Il tuo titolo")})
        s.p["pezzi"].append(c); s._fatto(); s.scelti.emit([c["id"]])
    def _sopra(s, a, n):
        """una traccia video libera sopra quella di base"""
        V = [t for t in s.p["tracce"] if t["t"] == "v"]
        for t in V[-2::-1]:
            if not t.get("chiusa") and not any(x["a"] < a + n and P.fine(x) > a for x in P.su(s.p, t["id"])): return t["id"]
        return P.traccia_nuova(s.p, "v")
    @Slot("QVariantList", str, int)
    def sposta(s, ids, tr, delta):
        """sposta i pezzi di «delta» fotogrammi; se è uno solo può cambiare traccia («+v», «+a»: una nuova)"""
        L = s._presi(ids)
        if not L: return
        s._segna()
        if len(L) == 1:
            c = L[0]; nuova = tr in ("+v", "+a")
            if nuova: q = P.traccia_nuova(s.p, tr[1]); ok_ = s._va_bene(c, q); s.p["tracce"] = s.p["tracce"] if ok_ else [t for t in s.p["tracce"] if t["id"] != q]; tr = q if ok_ else c["tr"]
            P.posa(s.p, c, tr if s._va_bene(c, tr) else c["tr"], c["a"] + delta)
        else:
            delta = max(delta, -L[0]["a"]); mossi = {c["id"] for c in L}; mete = [(c, c["a"] + delta) for c in L]
            if any(x["a"] < P.fine(c) + delta and P.fine(x) > a for c, a in mete for x in s.p["pezzi"] if x["tr"] == c["tr"] and x["id"] not in mossi):
                for c, a in mete: c["a"] = 10 ** 9
                for c, a in mete: P.posa(s.p, c, c["tr"], a)
            else:
                for c, a in mete: c["a"] = a
        s._fatto()
    @Slot(str, str, int)
    def bordo(s, i, lato, t):
        c = P.trova(s.p, i)
        if c and not s._chiusa(c["tr"]): s._segna(); P.bordo(s.p, c, lato, t); s._fatto()
    @Slot("QVariantList", int)
    def dividi(s, ids, t):
        """taglia i pezzi scelti che stanno sotto la testina; se non ce n'è nessuno, tutti quelli che ci stanno"""
        qui = [c for c in s.p["pezzi"] if c["a"] < t < P.fine(c) and not s._chiusa(c["tr"])]; mie = [c for c in qui if c["id"] in js(ids)] or qui
        if not mie: return
        s._segna(); nati = [P.dividi(s.p, c, t)["id"] for c in mie]; s._fatto(False); s.scelti.emit(nati)
    @Slot("QVariantList", bool)
    def elimina(s, ids, chiudi):
        if s._presi(ids): s._segna(); P.elimina(s.p, set(js(ids)), chiudi); s._fatto()
    @Slot("QVariantList")
    def duplica(s, ids):
        L = s._presi(ids)
        if not L: return
        s._segna(); nati = []; lungo = max(P.fine(c) for c in L) - L[0]["a"]
        for c in L: d = copy.deepcopy(c); d["id"] = P.nid(); d["pas"] = ""; d["pasn"] = 0; s.p["pezzi"].append(d); nati.append(d); d["a"] = 10 ** 9
        for c, d in zip(L, nati): P.posa(s.p, d, c["tr"], P.fine(c) if len(L) == 1 else c["a"] + lungo)
        s._fatto(); s.scelti.emit([d["id"] for d in nati])
    @Slot("QVariantList")
    def copia(s, ids): s.appunti = copy.deepcopy([c for c in s.p["pezzi"] if c["id"] in js(ids)]) or s.appunti; s.cambiato.emit()
    @Slot(int)
    def incolla(s, t):
        L = [c for c in sorted(s.appunti, key=lambda c: c["a"]) if not c["m"] or c["m"] in s.p["media"]]
        if not L: return
        s._segna(); nati = []; a0 = L[0]["a"]
        for c in L:
            d = copy.deepcopy(c); d["id"] = P.nid(); tr = d["tr"] if P.traccia(s.p, d["tr"]) and not s._chiusa(d["tr"]) else P.libera(s.p, "a" if c["m"] and s.p["media"][c["m"]]["tipo"] == "audio" else "v", t, d["n"]); d["a"] = 10 ** 9; s.p["pezzi"].append(d); P.posa(s.p, d, tr, t + c["a"] - a0); nati.append(d["id"])
        s._fatto(); s.scelti.emit(nati)
    @Slot("QVariantList", "QVariantMap", bool)
    def cambia(s, ids, che, finale):
        """una o più proprietà. Finché si trascina un cursore è un passo solo da annullare"""
        L = s._presi(ids); che = js(che)
        if not L: return
        if s.prima is None: s.prima = json.dumps(s.p)
        for c in L:
            for k, v in che.items():
                if k in P.NUMERI and k != "vel":
                    d, lo, hi = P.NUMERI[k]; v = P._n(v, d, lo, hi, isinstance(d, int)); c[k] = min(v, c["n"]) if k in ("fin", "fout") else v
                elif k in P.SINO: c[k] = bool(v)
                elif k == "vel": P.velocita(s.p, c, P._n(v, 1., .1, 10.))
                elif k == "titolo" and c["titolo"]: c["titolo"] = {**c["titolo"], **{a: b for a, b in js(v).items() if a in P.TITOLO}}
                elif k == "pas" and v in P.PASSAGGI: c["pas"] = v; c["pasn"] = (c["pasn"] or round(P.fps(s.p) * .6)) if v else 0
        if finale: s._chiudi_tocco()
        s._fatto()
    @Slot()
    def fineTocco(s): s._chiudi_tocco(); s.cambiato.emit()
    @Slot(str, result="QVariantMap")
    def confini(s, i):
        """fin dove si possono trascinare i bordi"""
        c = P.trova(s.p, i)
        if not c: return {}
        d = copy.deepcopy(s.p); a, b = P.trova(d, i), None; P.bordo(d, a, "sx", 0); d2 = copy.deepcopy(s.p); b = P.trova(d2, i); P.bordo(d2, b, "dx", P.MAXF); pr, _ = P.attaccati(s.p, c); return {"sx": a["a"], "dx": P.fine(b), "attaccato": bool(pr)}
    @Slot("QVariantList", result="QVariantList")
    def bordi(s, tranne): L = js(tranne); return sorted({0} | {x for c in s.p["pezzi"] if c["id"] not in L for x in (c["a"], P.fine(c))})
    @Slot(str, int, result="QVariantList")
    def buco(s, tr, t): return list(P.buco(s.p, tr, t) or [])
    @Slot(str, int)
    def chiudiBuco(s, tr, t):
        b = P.buco(s.p, tr, t)
        if b and not s._chiusa(tr): s._segna(); P.chiudi(s.p, tr, *b); s._fatto()
    @Slot(str)
    def separa(s, i):
        """il suono di un video diventa un pezzo a sé"""
        c = P.trova(s.p, i); m = c and s.p["media"].get(c["m"])
        if not m or m["tipo"] != "video" or not m["suono"] or c["muto"] or P.traccia(s.p, c["tr"])["t"] != "v": return
        s._segna(); d = copy.deepcopy(c); d["id"] = P.nid(); d["pas"] = ""; d["pasn"] = 0; d["tr"] = P.libera(s.p, "a", c["a"], c["n"]); c["muto"] = True; s.p["pezzi"].append(d); s._fatto(); s.scelti.emit([d["id"]])
    @Slot(str, str, bool)
    def traccia(s, i, k, v):
        t = P.traccia(s.p, i)
        if t and k in ("muta", "nascosta", "chiusa"): s._segna(); t.pop(k, None); t.update({k: True} if v else {}); s._fatto()
    @Slot(str)
    def aggiungiTraccia(s, tipo): s._segna(); P.traccia_nuova(s.p, tipo); s._fatto(False)
    @Slot(str)
    def togliTraccia(s, i):
        t = P.traccia(s.p, i)
        if t and sum(x["t"] == t["t"] for x in s.p["tracce"]) > 1: s._segna(); s.p["tracce"].remove(t); s.p["pezzi"] = [c for c in s.p["pezzi"] if c["tr"] != i]; s._fatto()
    @Slot(str)
    def metti_forma(s, f):
        if f in P.FORME and f != s.p["forma"]: s._segna(); s.p["forma"] = f; s._fatto()
    ritmi = Property("QVariantList", lambda s: [f"{r[0] / r[1]:.5g}" for r in P.RITMI], constant=True)
    ritmo = Property(int, lambda s: next((i for i, r in enumerate(P.RITMI) if list(r) == s.p["fps"]), 4), notify=cambiato)
    @Slot(int)
    def metti_ritmo(s, i):
        if 0 <= i < len(P.RITMI) and list(P.RITMI[i]) != s.p["fps"]: t = s._ora / P.fps(s.p); s._segna(); P.cambia_ritmo(s.p, P.RITMI[i]); s._ora = round(t * P.fps(s.p)); s._fatto(); s.oraCambiata.emit()

    # ── materiali ──
    @Slot("QVariantList", str, int)
    def importa(s, files, tr, a):
        """file scelti o lasciati cadere; a≥0 finiscono anche sulla linea del tempo, uno dopo l'altro"""
        L = []
        for f in js(files):
            f = str(f.toString() if hasattr(f, "toString") else f); f = QUrl(f).toLocalFile() if f.startswith("file:") else f
            if os.path.isdir(f): L += sorted(os.path.join(f, x) for x in os.listdir(f)[:2000] if x.lower().endswith(FILM + SUONI + M.FOTO))[:300]
            elif f: L.append(f)
        if not L: return
        def fai():
            ok, no = [], []
            for f in L:
                if s.ferma_lavori.is_set(): return
                try: ok.append(M.guarda(f))
                except (M.Guasto, OSError): no.append(os.path.basename(f))
            s._dopo.emit(lambda: s._entrati(ok, no, tr, a))
        s._metti("svelti", 0, fai)
    def _entrati(s, ok, no, tr, a):
        if ok:
            s._segna()
            if not s.p["pezzi"] and not s.p["media"] and (v := next((m for m in ok if m["tipo"] == "video"), None)):       # il primo video decide forma e fotogrammi
                f = v["ritmo"][0] / v["ritmo"][1]; s.p["fps"] = P.ritmo_vicino(f / 2 if f > 45 else f); k = v["w"] / max(1, v["h"]); s.p["forma"] = "9:16" if k < .7 else "4:5" if k < .9 else "1:1" if k < 1.15 else "4:3" if k < 1.45 else "16:9"
            nati = []
            for m in ok:
                i = next((x for x, y in s.p["media"].items() if y["path"] == m["path"] and y["peso"] == m["peso"]), None)
                if not i: i = P.nid(); s.p["media"][i] = m; s._prepara(i)
                if a >= 0: c = s._nuovo_pezzo(i, tr, a if m["tipo"] != "audio" or P.traccia(s.p, tr) else 0); nati.append(c["id"]); a = P.fine(c) if m["tipo"] != "audio" or len(ok) == sum(x["tipo"] == "audio" for x in ok) else a
            s._fatto()
            if nati: s.scelti.emit(nati)
        if no: s.detto.emit("non-entrati", ", ".join(no[:4]) + ("…" if len(no) > 4 else ""))
    @Slot(str)
    def togliMateriale(s, i):
        if i in s.p["media"]: s._segna(); s.p["pezzi"] = [c for c in s.p["pezzi"] if c["m"] != i]; del s.p["media"][i]; s._fatto()
    def _controlla(s): s.mancano = {i for i, m in s.p["media"].items() if not os.path.isfile(m["path"])}; s.mediaCambiati.emit()
    manca = Property("QVariantList", lambda s: [{"id": i, "nome": s.p["media"][i]["nome"], "path": s.p["media"][i]["path"]} for i in s.p["media"] if i in s.mancano], notify=mediaCambiati)
    @Slot(str, str)
    def ritrova(s, i, f):
        """un file spostato: la persona dice dov'è. Se accanto ci sono anche altri che mancano, si riprendono da soli"""
        f = QUrl(f).toLocalFile() if f.startswith("file:") else f
        if i not in s.p["media"]: return
        def fai():
            trovati, d = {}, f if os.path.isdir(f) else os.path.dirname(f); cerco = {k: dict(s.p["media"][k]) for k in list(s.mancano) if k in s.p["media"]}
            def prova(k, q):
                try: m = M.guarda(q); v = cerco[k]; return m if m["tipo"] == v["tipo"] and (m["tipo"] == "foto" or m["dur"] >= v["dur"] - .1) and (not v["suono"] or m["suono"]) else None
                except (M.Guasto, OSError): return None
            if os.path.isfile(f) and i in cerco and (m := prova(i, f)): trovati[i] = m
            giri = 0
            for base, sotto, nomi in os.walk(d):
                giri += 1; sotto[:] = [x for x in sotto if not x.startswith(".")]
                if giri > 3000: break
                for k, v in cerco.items():
                    if k not in trovati and v["nome"] in nomi and os.path.getsize(q := os.path.join(base, v["nome"])) == v["peso"] and (m := prova(k, q)): trovati[k] = m
                if len(trovati) == len(cerco) or os.path.isfile(f): break
            def dopo():
                for k, m in trovati.items():
                    if k in s.p["media"]: s.p["media"][k] = m; s.info.pop(k, None); s.mancano.discard(k); s._prepara(k)
                s._fatto(); s.detto.emit("ritrovati" if trovati else "non-ritrovato", str(len(trovati)))
            s._dopo.emit(dopo)
        s._metti("svelti", 0, fai)

    # ── guardare ──
    def _motore(s):
        """il progetto come lo vede ffmpeg: al posto di un file che manca c'è un cartello"""
        p = {**s.p, "pezzi": copy.deepcopy(s.p["pezzi"]), "tracce": copy.deepcopy(s.p["tracce"]), "media": copy.deepcopy(s.p["media"])}
        if s.mancano:
            for c in p["pezzi"]:
                if c["m"] in s.mancano: c.update(titolo={**P.TITOLO, "stile": "etichetta", "testo": s.p["media"][c["m"]]["nome"]}, m="") if P.traccia(p, c["tr"])["t"] == "v" else c.update(muto=True)
        return p
    def _misure(s): return G.misure(P, s.p, 540)
    @Slot(QObject)
    def schermo(s, sink): s.sink = sink; s._rinfresca()
    @Slot(QObject)
    def schermoUscita(s, sink): s.sink2 = sink
    def _rinfresca(s):
        if s.ant.va: s.t_vai.start(); return
        s.giro += 1; t = min(s._ora, max(0, P.durata(s.p) - 1)); p = s._motore(); W, H = s._misure(); s.chieste[s.giro] = (t, W, H); s.chieste = {k: v for k, v in s.chieste.items() if k > s.giro - 50}; s.fermo.chiedi(s.giro, lambda: G.video(P, p, t, 1, W, H, s.F, 1))
    def _fermo(s, g, b):
        q = s.chieste.pop(g, None); s.chieste = {k: v for k, v in s.chieste.items() if k > g}
        if b and q and not s.ant.va and len(b) == q[1] * q[2] * 3 // 2: s._mostra(s.sink, b, q[1], q[2]); s.visto = (q[0], b, q[1], q[2])
    def _fermo2(s, g, b):
        q = s.chieste2 if hasattr(s, "chieste2") else None
        if b and q and q[0] == g and len(b) == q[1] * q[2] * 3 // 2: s._mostra(s.sink2, b, q[1], q[2])
    def _quadro(s, n, b): s._mostra(s.sink, b, s.ant.W, s.ant.H); s.visto = (n, b, s.ant.W, s.ant.H)
    def _mostra(s, sink, b, W, H):
        if sink is None: return
        V = QVideoFrameFormat; f = V(QSize(W, H), V.PixelFormat.Format_YUV420P); f.setColorSpace(V.ColorSpace.ColorSpace_BT709); f.setColorTransfer(V.ColorTransfer.ColorTransfer_BT709); f.setColorRange(V.ColorRange.ColorRange_Video); q = QVideoFrame(f)
        if not q.map(QVideoFrame.MapMode.WriteOnly): return
        v = memoryview(b); o = 0
        for i, (w, h) in enumerate(((W, H), (W // 2, H // 2), (W // 2, H // 2))):
            d, l = q.bits(i), q.bytesPerLine(i)
            if l == w: d[:w * h] = v[o:o + w * h]
            else:
                for y in range(h): d[y * l:y * l + w] = v[o + y * w:o + y * w + w]
            o += w * h
        q.unmap(); sink.setVideoFrame(q)
    def _gioca(s): W, H = s._misure(); s.ant.parti(s._motore(), min(s._ora, max(0, P.durata(s.p) - 1)), P.durata(s.p), W, H, s.F)
    @Slot()
    def gioca(s):
        if s.ant.va: s.ant.ferma(); s.vaCambiato.emit(); s._rinfresca(); return
        if not P.durata(s.p): return
        if s._ora >= P.durata(s.p) - 1: s._ora = 0; s.oraCambiata.emit()
        s.fermo.scorda(); s.chieste.clear(); s._gioca(); s.vaCambiato.emit()
    @Slot()
    def comincia(s):
        """quello che si è chiesto aprendo l'app: un montaggio, o dei file da montare"""
        L = [a for a in s.argomenti if os.path.exists(a)]
        if L and L[0].endswith(".monta"): s.apri(L[0])
        elif L: s.nuovo(); s.importa(L, "", 0)
    @Slot()
    def ferma(s):
        if s.ant.va: s.gioca()
    def _posizione(s, n):
        if n != s._ora: s._ora = n; s.oraCambiata.emit()
    def _finita(s): s.vaCambiato.emit(); s._rinfresca()
    @Slot(int)
    def vai(s, t):
        t = max(0, min(P.durata(s.p), t))
        if t == s._ora: return
        s._ora = t; s.oraCambiata.emit(); s._rinfresca()

    # ── disco ──
    def _ricorda(s):
        try: g = json.load(open(STATO, encoding="utf-8"))
        except (OSError, ValueError): g = {}
        return g if isinstance(g, dict) else {}
    @Slot(result="QVariantList")
    def recenti(s):
        out = []
        for r in s._ricorda().get("recenti", [])[:12]:
            if isinstance(r, dict) and os.path.isfile(str(r.get("path"))): im = str(r.get("img", "")); out.append({"path": r["path"], "nome": os.path.basename(r["path"])[:-6], "dur": float(r.get("dur", 0)), "img": QUrl.fromLocalFile(im).toString() if os.path.isfile(im) else "", "quando": int(os.path.getmtime(r["path"]))})
        return out
    def _segna_recente(s):
        g = s._ricorda(); im = next((os.path.join(M.CACHE, M.chiave(s.p["media"][c["m"]]["path"]), "m00.jpg") for c in sorted(s.p["pezzi"], key=lambda c: c["a"]) if c["m"] and c["m"] not in s.mancano and s.p["media"][c["m"]]["tipo"] != "audio" and os.path.isfile(s.p["media"][c["m"]]["path"])), "")
        g["recenti"] = [{"path": s.path, "dur": P.durata(s.p) / P.fps(s.p), "img": im}] + [r for r in g.get("recenti", []) if isinstance(r, dict) and r.get("path") != s.path][:11]
        try: os.makedirs(os.path.dirname(STATO), mode=0o700, exist_ok=True); open(STATO + ".parte", "w", encoding="utf-8").write(json.dumps(g, ensure_ascii=False)); os.replace(STATO + ".parte", STATO)
        except OSError: pass
    def _prendi(s, path):
        """un progetto sta in una finestra sola: due che salvano si cancellerebbero il lavoro a vicenda"""
        os.makedirs(M.CACHE, mode=0o700, exist_ok=True); f = open(os.path.join(M.CACHE, "b-" + hashlib.sha256(os.path.realpath(path).encode()).hexdigest()[:20]), "w")
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: f.close(); return False
        if s.blocco: s.blocco.close()
        s.blocco = f; return True
    def _comincia(s, p, path):
        if s.ant.va: s.ant.ferma()
        s.p, s.path = p, path; s.passato, s.futuro, s.prima = [], [], None; s._ora = 0; s.info = {}; s.onde.dati = {}; s.aperto = True; s.salvato = "salvato"; s._controlla()
        for i in p["media"]: s._prepara(i)
        s.modello.metti([]); s.modello.metti(p["pezzi"]); s.sporco = False; s.cambiato.emit(); s.mediaCambiati.emit(); s.statoCambiato.emit(); s.oraCambiata.emit(); s.vaCambiato.emit(); s._rinfresca()
        if s.mancano: s.detto.emit("mancano", str(len(s.mancano)))
    @Slot()
    @Slot(str)
    def nuovo(s, nome=""):
        s.salva(); nome = re.sub(r"[/\0]", "-", nome).strip(". ")[:120] or time.strftime("Montaggio %Y-%m-%d"); d = os.path.join(video_dir(), "Montaggi"); f = R.P_libero(os.path.join(d, nome + ".monta"))
        s._prendi(f); s._comincia(P.nuovo(), f)
    @Slot(str, result=bool)
    def apri(s, path):
        path = os.path.abspath(QUrl(path).toLocalFile() if path.startswith("file:") else path); s.salva()
        if path == s.path and s.aperto: return True
        try: p = P.leggi(path)
        except (OSError, ValueError, RecursionError) as e: s.detto.emit("non-si-apre", "nuova" if "nuova" in str(e) else os.path.basename(path)); return False
        if not s._prendi(path): s.detto.emit("gia-aperto", os.path.basename(path)); return False
        try: d = os.path.expanduser("~/.local/share/orbita/monta"); os.makedirs(d, mode=0o700, exist_ok=True); b = open(path, "rb").read(); open(os.path.join(d, hashlib.sha256(path.encode()).hexdigest()[:20] + ".monta"), "wb").write(b)        # com'era all'apertura
        except OSError: pass
        s._comincia(p, path); s._segna_recente(); return True
    @Slot(result=bool)
    def salva(s):
        if not s.sporco or not s.path: return True
        s.t_salva.stop()
        try: P.scrivi(s.path, s.p)
        except OSError: s.salvato = "guasto"; s.statoCambiato.emit(); s.detto.emit("non-salvo", ""); s.t_salva.start(15000); return False
        s.t_salva.setInterval(1200); s.sporco = False; s.salvato = "salvato"; s._segna_recente(); s.statoCambiato.emit(); return True
    @Slot(str, result=bool)
    def rinomina(s, nome):
        nome = re.sub(r"[/\0]", "-", nome).strip(". ")[:120]
        if not nome or not s.path or nome == os.path.basename(s.path)[:-6]: return False
        f = R.P_libero(os.path.join(os.path.dirname(s.path), nome + ".monta")); s.salva(); era = s.path
        try:
            if os.path.exists(era): os.rename(era, f)
        except OSError: return False
        s._prendi(f); s.path = f; s._segna_recente(); s.statoCambiato.emit(); return True
    @Slot()
    def chiudiProgetto(s): s.salva(); s.ant.ferma(); s.aperto = False; s.path = ""; s.p = P.nuovo(); s.modello.metti([]); s.sporco = False; s.blocco = s.blocco and s.blocco.close(); s.statoCambiato.emit(); s.cambiato.emit(); s.vaCambiato.emit()

    # ── esportare ──
    def _uscita(s, **k): s.uscita = {**s.uscita, **k}; s.uscitaCambiata.emit()
    @Slot(str, str, result="QVariantMap")
    def preparaUscita(s, che, cartella):
        """dove finirebbe, quanto grande, se ci sta; e intanto fa vedere com'è"""
        d = (QUrl(cartella).toLocalFile() if cartella.startswith("file:") else cartella) or video_dir(); p = R.progetto_per(s.p, che); W, H = G.misure(P, p, R.lato_uscita(p, che)); f = R.P_libero(os.path.join(d, s.nome + (" verticale" if che == "telefono" else "") + R.USCITE[che][2])); st = R.stima(P, p, che)
        if R.USCITE[che][3]: q = R.progetto_per(s._motore(), che); w, h = G.misure(P, q, 540); s.giro += 1; g = s.giro; s.chieste2 = (g, w, h); t = min(s._ora, max(0, P.durata(s.p) - 1)); s.fermo2.chiedi(g, lambda: G.video(P, q, t, 1, w, h, s.F, 1))
        return {"file": f, "cartella": d, "w": W, "h": H, "peso": st, "ci_sta": M.liberi(d) > st * 1.3 + 3e8, "video": bool(R.USCITE[che][3]), "manca": any(c["m"] in s.mancano for c in s.p["pezzi"])}
    @Slot(str, str)
    def esporta(s, che, file):
        if s.uscita["va"] or che not in R.USCITE or not P.durata(s.p): return
        s.ferma(); s._controlla()
        if any(c["m"] in s.mancano for c in s.p["pezzi"]): s.detto.emit("mancano", str(len(s.mancano))); return
        s.salva(); s._uscita(va=True, k=0., resta=-1., esito="", file=""); s.esp.parti(copy.deepcopy(s.p), che, file, s.FE)
    @Slot()
    def scordaUscita(s):
        if not s.uscita["va"]: s._uscita(esito="", file="", k=0., resta=-1.)
    @Slot()
    def annullaUscita(s): s.esp.annulla()
    @Slot(str)
    def mostra(s, f):
        try: subprocess.Popen(["gio", "open", f], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError: pass

    def chiudi(s):
        s.salva(); s.ferma_lavori.set(); s.ant.ferma(); s.esp.annulla(); t0 = time.monotonic()
        while s.esp.va and time.monotonic() - t0 < 3: time.sleep(.02)
        s.fermo.chiudi(); s.fermo2.chiudi(); M.spegni_tutti()
