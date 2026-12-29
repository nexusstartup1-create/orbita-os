"""Impagina: il documento, le mani (mouse e tastiera) e i file. Il testo e le pagine li compone impagina/motore.py, i file li legge impagina/carte.py.
Ogni cosa che si fa è un passo che si può annullare; il lavoro sta sempre su disco anche se manca la corrente."""
import glob, importlib.util, json, math, os, re, shutil, subprocess, threading, time, uuid
os.environ["QSG_RENDER_LOOP"] = "basic"      # le pagine le disegna Python: con il disegno in un filo a parte i due possono aspettarsi a vicenda
from PySide6.QtCore import QBuffer, QByteArray, QMimeData, QObject, QPointF, QRectF, Property, QTimer, QUrl, Qt, Signal, Slot
from PySide6.QtGui import QColor, QFontDatabase, QGuiApplication, QImage, QImageReader, QPainter, QPen, QPolygonF
from PySide6.QtQml import qmlRegisterType
from PySide6.QtQuick import QQuickPaintedItem
try: from lingua import T, codice
except ImportError: T = lambda k, *a: k; codice = lambda: "it"
QUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "impagina")
def _pezzo(n): s = importlib.util.spec_from_file_location("impagina_" + n, os.path.join(QUI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
M, C, MOD = _pezzo("motore"), _pezzo("carte"), _pezzo("modelli"); U = M.U
HOME = os.path.expanduser("~"); STATO = os.path.join(HOME, ".local/state/orbita/impagina"); LAVORI = os.path.join(STATO, "lavori"); MINI = os.path.join(STATO, "miniature"); RECENTI = os.path.join(STATO, "recenti.json")
TIPO = "application/x-orbita-impagina"; RIG = 22; IO = None


def documenti():
    try: m = re.search(r'^XDG_DOCUMENTS_DIR="(.*)"', open(os.path.join(HOME, ".config/user-dirs.dirs"), encoding="utf-8").read(), re.M)
    except OSError: m = None
    return os.path.join(m[1].replace("$HOME", HOME) if m else os.path.join(HOME, "Documenti"), "Impagina")


def libero(p):
    b, e = os.path.splitext(p); n = 2
    while os.path.lexists(p): p = f"{b} ({n}){e}"; n += 1
    return p


def copia(x): return json.loads(json.dumps(x))


def cambia_testo(st, nuovo):
    """il testo è cambiato: gli stili dei paragrafi e i pezzi colorati seguono le parole a cui stavano attaccati"""
    v = st["t"]
    if v == nuovo: return None
    n = min(len(v), len(nuovo)); a = 0
    while a < n and v[a] == nuovo[a]: a += 1
    b = 0
    while b < n - a and v[len(v) - 1 - b] == nuovo[len(nuovo) - 1 - b]: b += 1
    via, dentro = v[a:len(v) - b], nuovo[a:len(nuovo) - b]; i = v.count("\n", 0, a); k = via.count("\n"); P = st["p"]
    if a == 0 and k and not dentro and i + k < len(P): del P[i:i + k]          # tolti dei paragrafi interi dall'inizio: resta com'era quello dopo
    else: del P[i + 1:i + 1 + k]
    P[i + 1:i + 1] = [copia(P[i]) for _ in range(dentro.count("\n"))]
    z = a + len(via); d = len(dentro) - len(via); R = []
    for x, y, q in st["r"]:
        if y <= a: y = y + len(dentro) if y == a and x < a and not dentro.startswith("\n") else y
        elif x >= z: x += d; y += d
        else: x, y = (x if x <= a else a + len(dentro)), (y + d if y >= z else a + (len(dentro) if x <= a else 0))
        if y > x: R.append([x, y, q])
    st["t"] = nuovo; st["r"] = unisci(R); return a, len(dentro)


def unisci(R):
    out = []
    for x, y, q in sorted(R, key=lambda r: r[0]):
        if not q or x >= y: continue
        if out and out[-1][1] == x and out[-1][2] == q: out[-1][1] = y
        else: out.append([x, y, q])
    return out


def tingi(st, a, b, k, v):
    """un attributo del carattere su un pezzo di testo"""
    tagli = sorted({a, b, *(x for r in st["r"] for x in r[:2] if a < x < b)}); R = [];
    for x, y, q in st["r"]:
        if x < a: R.append([x, min(y, a), q])
        if y > b: R.append([max(x, b), y, q])
    for x, y in zip(tagli, tagli[1:]): R.append([x, y, {**next((q for p, z, q in st["r"] if p <= x and z >= y), {}), k: v}])
    st["r"] = unisci(R)


def saldo(vuoto):
    """un errore dentro a una proprietà letta dal QML chiuderebbe il programma: si tiene l'ultimo valore buono"""
    def fatta(f):
        u = [vuoto]
        def g(s):
            try: u[0] = f(s)
            except Exception: import traceback; traceback.print_exc()
            return u[0]
        return g
    return fatta


class FotoSchermo(M.Foto):
    """per lo schermo: le foto si aprono in un filo a parte e intanto c'è il segnaposto"""
    def __init__(s, cartella, pronta): super().__init__(cartella, 1800); s.pronta, s.corsa, s.lucc = pronta, set(), threading.Lock()
    def prendi(s, n):
        if n in s.c: return s.c[n]
        with s.lucc:
            if n in s.corsa: return None
            s.corsa.add(n)
        def go(): im = M.apri_foto(s.percorso(n), s.lato); s.c[n] = im; s.corsa.discard(n); s.pronta()
        threading.Thread(target=go, daemon=True).start(); return None


class Impagina(QObject):
    cambiato = Signal(); scelto = Signal(); vista = Signal(); stato = Signal(); avviso = Signal(str); entra = Signal(str, int, int); esce = Signal(); fatto = Signal("QVariantMap"); avanti = Signal(float); recentiPronti = Signal("QVariantList"); _poi = Signal(object); chiesto = Signal(str)

    def __init__(s):
        super().__init__(); global IO; IO = s
        s.d = None; s.perc = ""; s.lav = ""; s.sel = []; s.pag = 0; s.mastro = False; s.edit = ""; s.sa = s.sb = 0; s.taglio = False; s.carico = ""; s.att = "scegli"; s.pulito = False; s.guide = True; s.aggancia = True
        s.su, s.giu, s.tag, s.quando = [], [], "", 0; s.rev = s.rev_file = s.rev_bozza = 0; s.comp = None; s.arch = None; s._mis = {}; s._stato = ""; s.tela = None; s.lucc = threading.Lock(); s._ferma = False; s.fili = []; s._visto = -1; s._guai = []
        s.t_bozza = QTimer(s, singleShot=True, interval=700); s.t_bozza.timeout.connect(s.bozza); s.t_file = QTimer(s, singleShot=True, interval=3500); s.t_file.timeout.connect(s.salva)
        s.t_guai = QTimer(s, singleShot=True, interval=500); s.t_guai.timeout.connect(s._guarda); s._poi.connect(lambda f: f())
        for d in (LAVORI, MINI): os.makedirs(d, mode=0o700, exist_ok=True)

    # ── quello che vede il QML ──
    aperto = Property(bool, lambda s: s.d is not None, notify=stato)
    nome = Property(str, lambda s: os.path.splitext(os.path.basename(s.perc))[0], notify=stato)
    percorso = Property(str, lambda s: s.perc, notify=stato)
    statoFile = Property(str, lambda s: s._stato, notify=stato)
    puoAnnulla = Property(bool, lambda s: bool(s.su), notify=cambiato)
    puoRipeti = Property(bool, lambda s: bool(s.giu), notify=cambiato)
    quante = Property(int, lambda s: len(s.d["pagine"]) if s.d else 0, notify=cambiato)
    pagina = Property(int, lambda s: s.pag, notify=vista)
    suMastro = Property(bool, lambda s: s.mastro, notify=vista)
    attrezzo = Property(str, lambda s: s.att, notify=vista)
    carica = Property(bool, lambda s: s.carico != "", notify=vista)
    scrivendo = Property(bool, lambda s: s.edit != "", notify=vista)
    ritaglia = Property(bool, lambda s: s.taglio, notify=vista)
    soloPagina = Property(bool, lambda s: s.pulito, notify=vista)
    mostraGuide = Property(bool, lambda s: s.guide, notify=vista)
    calamita = Property(bool, lambda s: s.aggancia, notify=vista)
    guai = Property("QVariantList", lambda s: s._guai, notify=stato)

    @saldo({})
    def _doc(s):
        if not s.d: return {}
        d = s.d; f = next((k for k, v in C.FMT.items() if v in ((d["w"], d["h"]), (d["h"], d["w"]))), "misura")
        return {**{k: d[k] for k in ("w", "h", "fronte", "marg", "colonne", "gut", "abb", "lin", "pri", "colori")}, "stili": [{**M.BASE, **x, "hex": M.colore(d, x.get("c", "")).name()} for x in d["stili"]], "formato": f, "sillabe": d["lin"] in M.SILLABE, "conMastro": [p["m"] for p in d["pagine"]]}
    doc = Property("QVariantMap", _doc, notify=cambiato)

    @saldo({"n": 0})
    def _info(s):
        L = s.scelti(); out = {"n": len(L), "k": "", "ids": [o["id"] for o in L], "scrivi": s.edit != ""}
        if not L: return out
        o = L[0]; ks = {x["k"] for x in L}; b = s.cornice(L)
        out.update({"k": o["k"] if len(ks) == 1 else "misto", "bl": all(x.get("bl") for x in L), "x": b.x(), "y": b.y(), "w": b.width(), "h": b.height()}); out.update({k: o.get(k, C.NUM[k][2]) for k in ("op", "col", "gut", "pad", "bs", "rag", "z", "rot", "punte", "dentro")})
        out.update({k: o.get(k, v[0]) for k, v in C.SCELTE.items()}); out.update({k: o.get(k, "") for k in ("c", "bc")}); out["gira"] = o.get("gira") if o.get("gira") is not None else -1; out["hex"], out["bhex"] = M.colore(s.d, out["c"]).name() if out["c"] else "", M.colore(s.d, out["bc"]).name() if out["bc"] else ""
        if len(L) == 1: out.update({k: o[k] for k in ("x", "y", "w", "h")})
        if o["k"] == "testo":
            st = s.d["storie"][o["st"]]; a, stili = s._attr(o["st"]); F = s.comp.storia(o["st"])
            out.update({"par": a, "stile": stili, "anello": st["c"].index(o["id"]) + 1, "anelli": len(st["c"]), "avanza": F.resto is not None, "parole": len(st["t"].split()), "tratto": s.edit != "" and s.sa != s.sb, "phex": M.colore(s.d, a["c"]).name(), "ritocchi": any(p.get("o") for p in s._par(o["st"]))})
        if o["k"] == "foto" and o.get("img"):
            m = s.misura(o["img"])
            if m: _, k = M.posa(o, *m); out["dpi"] = round(720 / k); out["pixel"] = f"{m[0]} × {m[1]}"
        return out
    info = Property("QVariantMap", _info, notify=scelto)

    def _guarda(s):
        if s.d: s._guai = [{**g, "testo": s.dillo(g)} for g in M.controlla(s.d, s.comp, {n: s.misura(n) for n in C.usate(s.d)})]; s.stato.emit()

    def dillo(s, g):
        k, v = g["k"], g["v"]
        return {"vuoto": lambda: T("Riquadro di testo vuoto"), "avanza": lambda: T("Testo che non ci sta: restano fuori %1 parole", str(v)) if v != 1 else T("Testo che non ci sta: resta fuori una parola"), "senzafoto": lambda: T("Riquadro senza foto"), "rotta": lambda: T("Questa foto non si legge più"),
                "sgranata": lambda: T("Foto poco definita: %1 punti per pollice, ne servono almeno 150", str(v)), "fuori": lambda: T("Oggetto fuori dalla pagina: non si stampa"), "bordo": lambda: T("Arriva al bordo ma non all’abbondanza: al taglio può restare un filo bianco")}[k]()

    # ── passi ──
    def foglio(s): return json.dumps(s.d)

    def _mosso(s, scelta=True):
        s.rev += 1; s.comp.nuovo(s.d); s.sel = [i for i in s.sel if i in s.comp.dove]; s.pag = max(0, min(s.pag, len(s.d["pagine"]) - 1)); s.t_bozza.start(); s.t_file.start(); s.t_guai.start()
        if s._stato != "salvo": s._stato = "salvo"; s.stato.emit()
        s.cambiato.emit(); scelta and s.scelto.emit(); s.vista.emit()

    def fai(s, f, tag=""):
        """un passo: f cambia il documento. Con lo stesso tag, i cambi ravvicinati (un cursore che scorre, le lettere scritte) sono un passo solo"""
        prima = s.foglio(); r = f(); s.passo(prima, tag); return r

    def passo(s, prima, tag=""):
        if prima == s.foglio(): return False
        t = time.monotonic()
        if not (tag and tag == s.tag and t - s.quando < 1.2 and s.su): s.su.append(prima); s.su = s.su[-200:]
        while len(s.su) > 5 and sum(map(len, s.su)) > 60e6: s.su.pop(0)
        s.tag, s.quando = tag, t; s.giu = []; s._mosso(); return True

    def _torna(s, da, a):
        if not da: return
        a.append(s.foglio()); s.metti(json.loads(da.pop())); s.tag = ""; s.taglio = False; s._mosso()
        if s.edit:
            o = s.comp.dove.get(s.edit)
            if o and o[1]["k"] == "testo": t = s.d["storie"][o[1]["st"]]["t"]; s.sa = s.sb = min(s.sb, len(t)); s.entra.emit(t, s.sa, s.sb)
            else: s.finisci()

    def metti(s, d):
        for st in d["storie"].values(): st["t"] = M.meta(st["t"])
        s.d = d
    @Slot()
    def annulla(s): s._torna(s.su, s.giu)
    @Slot()
    def ripeti(s): s._torna(s.giu, s.su)

    def nid(s, p="o"): n = s.d["n"]; s.d["n"] = n + 1; return f"{p}{n}"
    def lista(s): return s.d["mastro"] if s.mastro else s.d["pagine"][s.pag]["og"]
    def liste(s): return [p["og"] for p in s.d["pagine"]] + [s.d["mastro"]]
    def scelti(s): return [s.comp.dove[i][1] for i in s.sel if i in s.comp.dove] if s.d else []
    def liberi(s): return [o for o in s.scelti() if not o.get("bl")]
    def dovepag(s, i): return s.comp.dove[i][0]
    def cornice(s, L):
        r = QRectF()
        for o in L: b = M.giro(o).mapRect(QRectF(0, 0, o["w"] * U, o["h"] * U)); r = r.united(QRectF(b.x() / U, b.y() / U, max(.01, b.width() / U), max(.01, b.height() / U)))
        return r
    def misura(s, n):
        if n not in s._mis:
            r = QImageReader(os.path.join(s.arch.d, n)); r.setDecideFormatFromContent(True); z = r.size(); t = r.transformation().value & 4; s._mis[n] = ((z.height(), z.width()) if t else (z.width(), z.height())) if z.isValid() and not z.isEmpty() and z.width() * z.height() <= M.PIX else None
        return s._mis[n]

    # ── file ──
    def _apri(s, d, perc, lav, salvo):
        s.metti(d); s.perc, s.lav = perc, lav; s.arch = FotoSchermo(os.path.join(lav, "foto"), lambda: s._poi.emit(s._foto)); s.comp = M.Compositore(s.d, s.arch); s._mis = {}; s.sel = []; s.pag = 0; s.mastro = False; s.edit = ""; s.carico = ""; s.att = "scegli"; s.taglio = False
        s.su, s.giu, s.tag = [], [], ""; s.inizio = s.foglio(); s.rev = s.rev_bozza = 1; s.rev_file = 1 if salvo else 0; s._stato = ""; s.pulito = False
        with open(os.path.join(lav, "pid"), "w") as f: f.write(str(os.getpid()))
        with open(os.path.join(lav, "percorso"), "w", encoding="utf-8") as f: f.write(perc)
        s.stato.emit(); s.cambiato.emit(); s.scelto.emit(); s.vista.emit(); s.t_guai.start()
        if s.tela: s.tela.adatta()

    def _foto(s):
        if s.d: s.arch.rev = getattr(s.arch, "rev", 0) + 1; s.cambiato.emit(); s.scelto.emit()

    def _lavoro(s): p = os.path.join(LAVORI, uuid.uuid4().hex[:16]); os.makedirs(os.path.join(p, "foto"), mode=0o700); return p

    @staticmethod
    def _leggi(p):
        try: return open(p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError): return ""

    @Slot(float, float, bool, int, "QVariantList")
    def nuovo(s, w, h, fronte, col, marg):
        s.chiudi_doc(); l = codice()[:2]; d = C.sano({**C.vuoto(w, h, marg, col, fronte, l)}, M.meta); s._apri(d, libero(os.path.join(documenti(), T("Senza titolo") + ".impagina")), s._lavoro(), True)

    @Slot(str)
    def modello(s, n):
        s.chiudi_doc(); lav = s._lavoro(); d = C.sano(MOD.fai(n, lambda f: C.metti_foto(os.path.join(QUI, "foto", f), os.path.join(lav, "foto"))), M.meta); s._apri(d, libero(os.path.join(documenti(), T(MOD.NOMI[n]) + ".impagina")), lav, True)

    @Slot(str, result=bool)
    def apri(s, p):
        p = os.path.realpath(QUrl(p).toLocalFile() if p.startswith("file:") else p); ripresa = ""
        for q in glob.glob(LAVORI + "/*/percorso"):
            if s._leggi(q) != p: continue
            l = os.path.dirname(q)
            if (pid := s._leggi(l + "/pid")) != str(os.getpid()) and C.vivo(pid) and "orbita-app" in s._leggi(f"/proc/{pid}/cmdline"): s.avviso.emit(T("Questo documento è già aperto in un’altra finestra.")); return False
            if l == s.lav: return True
            if os.path.exists(l + "/progetto.json") and (not os.path.exists(p) or os.path.getmtime(l + "/progetto.json") > os.path.getmtime(p)): ripresa = l
            else: shutil.rmtree(l, ignore_errors=True)
        s.chiudi_doc()
        if ripresa:
            try: d = C.sano(json.loads(s._leggi(ripresa + "/progetto.json")), M.meta); s._apri(d, p, ripresa, False); s.t_file.start(); s.avviso.emit(T("Ho ripreso il lavoro da dove era rimasto.")); return True
            except (ValueError, C.Rotto): pass
        lav = s._lavoro()
        try: d = C.leggi(p, os.path.join(lav, "foto"), M.meta)
        except (C.Rotto, OSError): shutil.rmtree(lav, ignore_errors=True); s.avviso.emit(T("Questo documento non si apre: il file è rovinato o non è di Impagina.")); return False
        s._apri(d, p, lav, True); s.ricorda(); return True

    @Slot()
    def bozza(s):
        if not s.d or s.rev_bozza == s.rev: return
        try: C.scrivi(os.path.join(s.lav, "progetto.json"), s.foglio().encode()); s.rev_bozza = s.rev
        except OSError: s.guasto()

    def guasto(s): s._stato = "male"; s.stato.emit(); s.avviso.emit(T("Non riesco a salvare: il disco è pieno o la cartella è protetta."))

    @Slot()
    def salva(s, aspetta=False):
        """il file vero, in un filo a parte: le foto possono pesare tanto"""
        if not s.d or s.rev_file == s.rev: return
        s.bozza(); rev, testo, p, lav = s.rev, s.foglio(), s.perc, s.lav; prima = not s._visto == p
        def go():
            with s.lucc:
                if s.rev_file > rev and s.lav == lav: return
                try:
                    if prima and os.path.exists(p): s.tieni(p)
                    d = json.loads(testo); im = M.immagine(d, M.Foto(os.path.join(lav, "foto"), 900), 0, 480); b = QByteArray(); q = QBuffer(b); q.open(QBuffer.OpenModeFlag.WriteOnly); im.save(q, "PNG"); C.salva(p, testo, d, os.path.join(lav, "foto"), bytes(b)); im.save(s.mini(p), "PNG"); male = False
                except (OSError, ValueError): male = True
            def poi():
                if s.lav != lav: return
                if male: s.guasto(); return
                s._visto = p; s.rev_file = max(rev, s.rev_file); s._stato = "salvato" if s.rev_file == s.rev else "salvo"; s.stato.emit(); s.ricorda()
            if aspetta: poi()
            else: s._poi.emit(poi)
        if aspetta: go()
        else: h = threading.Thread(target=go); s.fili = [x for x in s.fili if x.is_alive()] + [h]; h.start()

    def tieni(s, p):
        """com'era prima di questa volta: se ne tengono dieci, in ~/.local/state/orbita/impagina/prima"""
        d = os.path.join(STATO, "prima"); os.makedirs(d, mode=0o700, exist_ok=True); shutil.copy2(p, os.path.join(d, time.strftime("%Y-%m-%d %H.%M.%S ") + os.path.basename(p)))
        for x in sorted(os.listdir(d))[:-10]: os.remove(os.path.join(d, x))

    def mini(s, p): import hashlib; return os.path.join(MINI, hashlib.sha256(p.encode()).hexdigest()[:20] + ".png")

    @staticmethod
    def _elenco():
        try: L = json.loads(Impagina._leggi(RECENTI)); return [x for x in L if isinstance(x, str)]
        except ValueError: return []
    def ricorda(s):
        try: C.scrivi(RECENTI, json.dumps([s.perc] + [x for x in s._elenco() if x != s.perc][:23]).encode())
        except OSError: pass

    @Slot()
    def recenti(s):
        def go():
            L = s._elenco(); out = []
            for q in glob.glob(LAVORI + "/*/percorso"):          # rimasti a metà senza un file: si ritrovano qui
                l = os.path.dirname(q); p = s._leggi(q)
                if l != s.lav and os.path.exists(l + "/progetto.json") and not C.vivo(s._leggi(l + "/pid")) and p not in L: L.insert(0, p)
            L += [p for p in glob.glob(glob.escape(documenti()) + "/*.impagina") if p not in L]
            for p in L[:24]:
                f = s.mini(p); c = os.path.exists(p)
                if c and not os.path.exists(f) and (b := C.miniatura(p)):
                    im = QImage.fromData(b); im.isNull() or im.width() * im.height() > 4e6 or im.save(f, "PNG")
                if c or any(s._leggi(q) == p for q in glob.glob(LAVORI + "/*/percorso")): out.append({"percorso": p, "nome": os.path.splitext(os.path.basename(p))[0], "tempo": int(os.path.getmtime(p)) if c else int(time.time()), "foto": QUrl.fromLocalFile(f).toString() + f"?{int(os.path.getmtime(f))}" if os.path.exists(f) else ""})
            s._poi.emit(lambda: s.recentiPronti.emit(out))
        threading.Thread(target=go, daemon=True).start()

    @Slot(str)
    def rinomina(s, n):
        n = re.sub(r'[/\\\x00-\x1f]', " ", n).strip(" .")[:120]
        if not n or n == s.nome: return s.stato.emit()
        [h.join() for h in s.fili]; q = libero(os.path.join(os.path.dirname(s.perc), n + ".impagina"))
        try:
            if os.path.exists(s.perc): os.rename(s.perc, q)
            C.scrivi(os.path.join(s.lav, "percorso"), q.encode()); L = [x for x in s._elenco() if x != s.perc]; C.scrivi(RECENTI, json.dumps(L).encode())
            if s._visto == s.perc: s._visto = q
            s.perc = q
            if os.path.exists(q): s.ricorda()
        except OSError: s.avviso.emit(T("Non riesco a cambiare il nome."))
        s.stato.emit()

    def chiudi_doc(s):
        if not s.d: return
        s.finisci(); [t.stop() for t in (s.t_bozza, s.t_file, s.t_guai)]; [h.join() for h in s.fili]; s.fili = []
        if s.rev_file != s.rev: s.salva(True)
        if s.rev_file == s.rev: shutil.rmtree(s.lav, ignore_errors=True)       # tutto nel file: la cartella di lavoro non serve più
        s.d = None; s.comp = None; s.lav = ""; s._guai = []; s.stato.emit()
    @Slot()
    def chiudi(s): s._ferma = True; s.chiudi_doc()
    @Slot()
    def comEra(s):
        if s.d and s.inizio != s.foglio(): p = s.foglio(); s.finisci(); s.metti(json.loads(s.inizio)); s.passo(p)

    # ── pagine ──
    @Slot(int)
    def vai(s, i):
        s.finisci(); s.mastro = i < 0; s.pag = max(0, min(i, len(s.d["pagine"]) - 1)) if i >= 0 else s.pag; s.scegli([]); s.vista.emit()
        if s.tela: s.tela.mostra(i)

    def _nuova_pag(s): n = s.d.get("pid", len(s.d["pagine"]) + 1); s.d["pid"] = n + 1; return {"id": f"p{n}", "og": [], "m": True, "gv": [], "go": []}
    @Slot()
    def aggiungiPagina(s): s.finisci(); s.mastro = False; i = s.pag + 1; s.fai(lambda: s.d["pagine"].insert(i, s._nuova_pag())); s.vai(i)
    @Slot(int)
    def duplicaPagina(s, i):
        s.finisci()
        def f(): v = s.d["pagine"][i]; n = {**s._nuova_pag(), "m": v["m"], "gv": list(v["gv"]), "go": list(v["go"])}; s.d["pagine"].insert(i + 1, n); n["og"] += s.gemelli(v["og"])
        s.fai(f); s.vai(i + 1)
    @Slot(int)
    def togliPagina(s, i):
        if len(s.d["pagine"]) < 2: return
        s.finisci()
        def f():
            for o in list(s.d["pagine"][i]["og"]): s._via(s.d["pagine"][i]["og"], o)
            del s.d["pagine"][i]
        s.fai(f); s.vai(min(i, len(s.d["pagine"]) - 1))
    @Slot(int, int)
    def spostaPagina(s, a, b):
        n = len(s.d["pagine"]); b = max(0, min(b, n - 1))
        if a == b or not 0 <= a < n: return
        s.finisci(); s.fai(lambda: s.d["pagine"].insert(b, s.d["pagine"].pop(a))); s.vai(b)
    @Slot(int)
    def mastroSiNo(s, i): p = s.d["pagine"][i]; s.fai(lambda: p.update(m=not p["m"]))
    @Slot()
    def numeri(s):
        """il numero di pagina in basso, dalla parte del bordo esterno"""
        d = s.d; s.finisci()
        def f(): i, t = s.nid(), s.nid("t"); d["storie"][t] = {"t": "{n}", "p": [{"s": d["stili"][-1]["id"], "o": {"al": "d" if d["fronte"] else "c", "t": 9}}], "r": [], "c": [i]}; w = 30; d["mastro"].append({"id": i, "k": "testo", "x": d["w"] - d["marg"][3] - w if d["fronte"] else (d["w"] - w) / 2, "y": d["h"] - max(d["marg"][1] * .62, 6), "w": w, "h": 6, "st": t})
        s.fai(f); s.vai(-1); s.scegli([d["mastro"][-1]["id"]])

    @Slot(str, "QVariant")
    def documento(s, k, v):
        d = s.d; v = v.toVariant() if hasattr(v, "toVariant") else v
        def f():
            if k == "formato":
                w, h = C.FMT[v] if isinstance(v, str) else v; d["w"], d["h"] = C.num(w, (10, 2000, 210)), C.num(h, (10, 2000, 297)); m = min(d["w"], d["h"]) * .3; d["marg"] = [min(x, m) for x in d["marg"]]
            elif k == "gira": d["w"], d["h"] = d["h"], d["w"]
            elif k in ("w", "h"): d[k] = C.num(v, (10, 2000, d[k]))
            elif k.startswith("marg"): d["marg"][int(k[4])] = C.num(v, (0, (d["h"] if int(k[4]) < 2 else d["w"]) * .45, 15))
            elif k == "fronte": d[k] = bool(v)
            elif k == "colonne": d[k] = int(C.num(v, (1, 12, 1)))
            elif k in ("gut", "abb"): d[k] = C.num(v, (0, 30, 3))
            elif k == "pri": d[k] = int(C.num(v, (0, 9999, 1)))
        s.fai(f, "doc" + k)
        if k in ("formato", "gira", "fronte") and s.tela: s.tela.adatta()

    # ── colori e stili ──
    @Slot(str, result=str)
    def colore(s, c): s.fai(lambda: s.d["colori"].append({"id": s.nid("c"), "n": c.upper(), "c": c.upper()})); return s.d["colori"][-1]["id"]
    @Slot(str, str)
    def cambiaColore(s, i, c):
        x = next((x for x in s.d["colori"] if x["id"] == i), None)
        if x and C.COL.fullmatch(c): s.fai(lambda: x.update(c=c.upper(), n=c.upper() if x["n"].startswith("#") else x["n"]), "col" + i)
    @Slot(str)
    def togliColore(s, i):
        """chi lo usava tiene la stessa tinta"""
        x = next((x for x in s.d["colori"] if x["id"] == i), None)
        if not x or len(s.d["colori"]) < 2: return
        def f():
            s.d["colori"].remove(x)
            for q in [o for L in s.liste() for o in L] + s.d["stili"] + [y for st in s.d["storie"].values() for y in [p["o"] for p in st["p"]] + [r[2] for r in st["r"]]]:
                for k in ("c", "bc"):
                    if q.get(k) == i: q[k] = x["c"]
        s.fai(f)

    def _par(s, sid):
        """i paragrafi toccati: quelli della scelta, o tutti se il riquadro è solo selezionato"""
        st = s.d["storie"][sid]
        if not s.edit: return st["p"]
        a, b = min(s.sa, s.sb), max(s.sa, s.sb); return st["p"][st["t"].count("\n", 0, a):st["t"].count("\n", 0, b) + 1]

    def _attr(s, sid):
        P = s._par(sid) or [{}]; a = M.stile(s.d, P[0]); st = s.d["storie"][sid]
        if s.edit: i = min(s.sa, s.sb); a = {**a, **next((q for x, y, q in st["r"] if (x <= i < y if s.sa != s.sb else x < i <= y)), {})}
        L = {p.get("s") for p in P}; return a, L.pop() if len(L) == 1 else ""

    def _storie(s): return list(dict.fromkeys(o["st"] for o in s.scelti() if o["k"] == "testo"))

    @Slot(str, "QVariant")
    def testo(s, k, v):
        a = C.testata({k: v}); L = s._storie()
        if not a or not L: return
        v = a[k]
        def f():
            for sid in L:
                st = s.d["storie"][sid]
                if s.edit and s.sa != s.sb and k in M.CAR: tingi(st, min(s.sa, s.sb), max(s.sa, s.sb), k, v); continue
                for p in s._par(sid): p["o"][k] = v
                if k in M.CAR:
                    if not s.edit: st["r"] = unisci([[x, y, {z: w for z, w in q.items() if z != k}] for x, y, q in st["r"]])
        s.fai(f, "testo" + k)

    @Slot(str)
    def stile(s, i):
        if not any(x["id"] == i for x in s.d["stili"]): return
        def f():
            for sid in s._storie():
                for p in s._par(sid): p["s"] = i; p["o"] = {}
        s.fai(f)
    @Slot(str)
    def stileNuovo(s, n):
        L = s._storie()
        if not L or not n.strip(): return
        def f(): i = s.nid("s"); a, _ = s._attr(L[0]); s.d["stili"].append({**a, "id": i, "n": n.strip()[:60]}); s.d["stili"][-1].pop("hex", 0); [(p.update(s=i), p.update(o={})) for p in s._par(L[0])]
        s.fai(f)
    @Slot(str)
    def stileDaQui(s, i):
        """lo stile diventa come il testo scelto: cambiano tutti i paragrafi che lo usano"""
        L = s._storie(); x = next((x for x in s.d["stili"] if x["id"] == i), None)
        if L and x: s.fai(lambda: (x.update(s._attr(L[0])[0]), [p.update(o={}) for p in s._par(L[0])]))
    @Slot(str, str)
    def stileNome(s, i, n):
        x = next((x for x in s.d["stili"] if x["id"] == i), None)
        if x and n.strip(): s.fai(lambda: x.update(n=n.strip()[:60]))
    @Slot(str)
    def stileVia(s, i):
        if len(s.d["stili"]) < 2: return
        def f():
            x = next(x for x in s.d["stili"] if x["id"] == i); s.d["stili"].remove(x); v = {k: w for k, w in x.items() if k not in ("id", "n")}
            for st in s.d["storie"].values():
                for p in st["p"]:
                    if p["s"] == i: p["s"] = s.d["stili"][0]["id"]; p["o"] = {**M.BASE, **v, **p["o"]}
        s.fai(f)

    # ── oggetti ──
    @Slot(str, "QVariant")
    def imposta(s, k, v):
        v = v.toVariant() if hasattr(v, "toVariant") else v; L = s.scelti() if k in ("bl", "op") else s.liberi()
        if not L: return
        def f():
            if k in ("x", "y") and len(L) > 1: b = s.cornice(L); dz = C.num(v, C.NUM[k]) - (b.x() if k == "x" else b.y()); [o.update({k: round(o[k] + dz, 3)}) for o in L]; return
            for o in L:
                if k in C.NUM: o[k] = max(.5, C.num(v, C.NUM[k])) if k == "w" or k == "h" and o["k"] != "linea" else C.num(v, C.NUM[k])
                elif k in C.SCELTE: o[k] = v
                elif k in ("c", "bc"):
                    o[k] = C.tinta(v)
                    if k == "bc" and v and not o.get("bs"): o["bs"] = 1
                elif k == "bl": o.pop("bl", 0); v and o.update(bl=True)
                elif k == "gira": o.pop("gira", 0); float(v) >= 0 and o.update(gira=C.num(v, (0, 200, 3)))
        s.fai(f, "og" + k)

    def crea(s, k, x, y, w, h, **altro):
        i = s.nid(); o = {"id": i, "k": k, "x": round(x, 3), "y": round(y, 3), "w": round(w, 3), "h": round(h, 3), **altro}
        if k == "testo": t = s.nid("t"); st = next((z["id"] for z in s.d["stili"] if z["n"] == "Testo"), s.d["stili"][0]["id"]); s.d["storie"][t] = {"t": "", "p": [{"s": st, "o": {}}], "r": [], "c": [i]}; o["st"] = t
        elif k == "foto": o.setdefault("img", ""); o["ad"] = "riempi"
        elif k == "linea": o.update(bc=s.d["colori"][0]["id"], bs=1)
        else: o["c"] = s.d["colori"][min(1, len(s.d["colori"]) - 1)]["id"]
        s.lista().append(o); return o

    def gemelli(s, L):
        """copie con nomi nuovi; il testo di una catena copiata a metà viene tutto"""
        out = []; st = {}
        for o in copia(L):
            o["id"] = s.nid()
            if o["k"] == "testo":
                v = o["st"]
                if v not in st: st[v] = s.nid("t"); s.d["storie"][st[v]] = {**copia(s.d["storie"][v]), "c": []}
                o["st"] = st[v]; s.d["storie"][st[v]]["c"].append(o["id"])
            out.append(o)
        return out

    def _via(s, L, o):
        L.remove(o)
        if o["k"] == "testo":
            c = s.d["storie"][o["st"]]["c"]; c.remove(o["id"])
            if not c: del s.d["storie"][o["st"]]

    def scegli(s, ids):
        s.sel = [i for i in ids if i in s.comp.dove]
        if s.taglio: s.taglio = False
        s.scelto.emit(); s.vista.emit()
    @Slot()
    def tutto(s): s.finisci(); s.scegli([o["id"] for o in s.lista()])
    @Slot(str, int)
    def mostraOggetto(s, i, p):
        if i in s.comp.dove: s.vai(p); s.scegli([i])
    @Slot()
    def elimina(s):
        L = s.liberi()
        if L: s.finisci(); s.fai(lambda: [s._via(q, o) for o in L for q in s.liste() if o in q])
        elif s.sel: s.avviso.emit(T("È bloccato: sbloccalo prima di toglierlo."))
    @Slot()
    def duplica(s):
        L = [o for o in s.lista() if o["id"] in s.sel]
        if not L: return
        s.finisci()
        def f():
            n = s.gemelli(L)
            for o in n: o["x"] += 5; o["y"] += 5; o.pop("bl", 0)
            s.lista().extend(n); return n
        n = s.fai(f); s.scegli([o["id"] for o in n])
    @Slot(str)
    def ordine(s, come):
        L = s.lista(); S = [o for o in L if o["id"] in s.sel]
        if not S: return
        def f():
            if come in ("cima", "fondo"): R = [o for o in L if o not in S]; L[:] = R + S if come == "cima" else S + R
            else:
                idx = range(len(L) - 2, -1, -1) if come == "su" else range(1, len(L)); k = 1 if come == "su" else -1
                for i in idx:
                    if L[i] in S and L[i + k] not in S: L[i], L[i + k] = L[i + k], L[i]
        s.fai(f)
    @Slot(str)
    def allinea(s, come):
        """più oggetti fra loro; uno solo, con i margini della pagina"""
        L = s.liberi(); d = s.d
        if not L: return
        m = d["marg"]; g = s.cornice(L) if len(L) > 1 else QRectF(m[2], m[0], d["w"] - m[2] - m[3], d["h"] - m[0] - m[1])
        if len(L) == 1 and not s.mastro and M.sinistra(d, s.dovepag(L[0]["id"])): g.moveLeft(m[3])
        def f():
            for o in L:
                b = s.cornice([o]); dx = {"sx": g.left() - b.left(), "cx": g.center().x() - b.center().x(), "dx": g.right() - b.right()}.get(come, 0); dy = {"su": g.top() - b.top(), "cy": g.center().y() - b.center().y(), "giu": g.bottom() - b.bottom()}.get(come, 0); o["x"] = round(o["x"] + dx, 3); o["y"] = round(o["y"] + dy, 3)
        s.fai(f)
    @Slot(str)
    def distribuisci(s, asse):
        """lo stesso spazio fra uno e l'altro"""
        L = [(s.cornice([o]), o) for o in s.liberi()]
        if len(L) < 3: return
        a, z, k = (QRectF.left, QRectF.width, "x") if asse == "x" else (QRectF.top, QRectF.height, "y"); L.sort(key=lambda t: a(t[0])); tot = a(L[-1][0]) + z(L[-1][0]) - a(L[0][0]); sp = (tot - sum(z(b) for b, _ in L)) / (len(L) - 1); q = a(L[0][0])
        def f():
            nonlocal q
            for b, o in L: o[k] = round(o[k] + q - a(b), 3); q += z(b) + sp
        s.fai(f)
    @Slot(float, float)
    def sposta(s, dx, dy):
        L = s.liberi(); L and s.fai(lambda: [o.update(x=round(o["x"] + dx, 3), y=round(o["y"] + dy, 3)) for o in L], "freccia")

    @Slot(bool)
    def copia(s, taglia):
        L = [o for o in s.lista() if o["id"] in s.sel]
        if not L: return
        q = QMimeData(); q.setData(TIPO, json.dumps({"lav": s.lav, "og": L, "storie": {o["st"]: s.d["storie"][o["st"]] for o in L if o["k"] == "testo"}}).encode()); t = "\n".join(s.d["storie"][x]["t"] for x in dict.fromkeys(o["st"] for o in L if o["k"] == "testo"))
        if t: q.setText(t)
        QGuiApplication.clipboard().setMimeData(q)
        if taglia: s.elimina()
    @Slot()
    def incolla(s):
        q = QGuiApplication.clipboard().mimeData()
        if not q: return
        if q.hasFormat(TIPO):
            try: x = json.loads(bytes(q.data(TIPO))[:20_000_000]); d = C.sano({**{k: s.d[k] for k in ("w", "h", "colori", "stili")}, "pagine": [{"og": x["og"]}], "storie": {k: {**v, "c": [o["id"] for o in x["og"] if o.get("st") == k]} for k, v in x["storie"].items()}}, M.meta)
            except (ValueError, KeyError, TypeError, AttributeError, C.Rotto): return
            for o in d["pagine"][0]["og"]:
                if o.get("img") and not os.path.exists(os.path.join(s.arch.d, o["img"])):
                    f = os.path.join(LAVORI, os.path.basename(str(x.get("lav", ""))), "foto", o["img"]); o["img"] = o["img"] if os.path.exists(f) and C.metti_foto(f, s.arch.d) == o["img"] else ""
            def f(): s.d["storie"].update({"_" + k: v for k, v in d["storie"].items()}); L = [{**o, **({"st": "_" + o["st"]} if o["k"] == "testo" else {})} for o in d["pagine"][0]["og"]]; n = s.gemelli(L); [s.d["storie"].pop("_" + k) for k in d["storie"]]; qui = {(o["x"], o["y"]) for o in s.lista()}; k = 5 if any((o["x"], o["y"]) in qui for o in n) else 0; [o.update(x=o["x"] + k, y=o["y"] + k) for o in n]; s.lista().extend(n); return n
            s.scegli([o["id"] for o in s.fai(f)])
        elif q.hasImage() and not q.hasUrls():
            im = QImage(q.imageData())
            if not im.isNull(): p = os.path.join(s.lav, "incollata.png"); im.save(p, "PNG"); s.foto_in(p, None, None); os.remove(p)
        elif q.hasUrls(): [s.foto_in(u.toLocalFile(), None, None) for u in q.urls()[:20] if u.isLocalFile()]
        elif q.hasText() and q.text().strip():
            d = s.d; m = d["marg"]; t = M.meta(q.text().replace("\r\n", "\n")[:500_000])
            def f(): o = s.crea("testo", m[2], m[0], d["w"] - m[2] - m[3], (d["h"] - m[0] - m[1]) / 2); cambia_testo(d["storie"][o["st"]], t); return o
            s.scegli([s.fai(f)["id"]])

    def foto_in(s, f, x, y):
        """una foto: nel riquadro scelto o sotto il mouse, altrimenti in uno nuovo"""
        try: n = C.metti_foto(f, s.arch.d)
        except OSError: n = ""
        if not n or not s.misura(n): s.avviso.emit(T("Questa foto non si apre.")); return
        w, h = s.misura(n); L = [o for o in s.liberi() if o["k"] == "foto"]; d = s.d
        if x is not None: L = [o for o in reversed(s.lista()) if o["k"] == "foto" and not o.get("bl") and s.cornice([o]).contains(QPointF(x, y))][:1]
        elif len(L) > 1 or L and L[0].get("img"): L = []
        def g():
            if L: L[0].update(img=n, px=0, py=0, z=1); return L[0]
            k = min((d["w"] - d["marg"][2] - d["marg"][3]) / w, (d["h"] - d["marg"][0] - d["marg"][1]) * .5 / h); a, b = w * k, h * k; return s.crea("foto", (x if x is not None else d["w"] / 2) - a / 2, (y if y is not None else d["h"] / 2) - b / 2, a, b, img=n)
        s.scegli([s.fai(g)["id"]])
    @Slot(str)
    def foto(s, f):
        """dal pannello: riempie il riquadro scelto, anche se una foto c'era già"""
        f = QUrl(f).toLocalFile() if f.startswith("file:") else f; L = [o for o in s.liberi() if o["k"] == "foto"]
        if len(L) != 1: return s.foto_in(f, None, None)
        try: n = C.metti_foto(f, s.arch.d)
        except OSError: n = ""
        if not n or not s.misura(n): s.avviso.emit(T("Questa foto non si apre.")); return
        s.fai(lambda: L[0].update(img=n, px=0, py=0, z=1)); s.scegli([L[0]["id"]])
    @Slot()
    def riquadroSuFoto(s):
        """il riquadro prende le proporzioni della foto: si vede tutta"""
        o = s.liberi()[0] if len(s.liberi()) == 1 else None
        if o and o.get("img") and s.misura(o["img"]): w, h = s.misura(o["img"]); s.fai(lambda: o.update(h=round(o["w"] * h / w, 3), z=1, px=0, py=0))

    @Slot()
    def spostaDentro(s):
        L = s.liberi()
        if len(L) == 1 and L[0].get("img"): s.taglio = True; s.vista.emit()
    @Slot()
    def lascia_tutto(s): s.scegli([])

    # ── testo collegato ──
    @Slot()
    def collega(s):
        o = s.scelti()[:1]
        if o and o[0]["k"] == "testo": s.finisci(); s.carico = o[0]["id"]; s.att = "scegli"; s.vista.emit()
    @Slot()
    def scollega(s):
        """da qui in poi il testo non scorre più: i riquadri dopo restano vuoti"""
        o = s.scelti()[0]; st = s.d["storie"][o["st"]]; i = st["c"].index(o["id"]) + 1
        if i >= len(st["c"]): return
        def f():
            for x in st["c"][i:]: t = s.nid("t"); s.d["storie"][t] = {"t": "", "p": [copia(st["p"][-1])], "r": [], "c": [x]}; s.comp.dove[x][1]["st"] = t
            del st["c"][i:]
        s.fai(f)
    def aggancia_testo(s, a, b):
        """b diventa il seguito di a; se b aveva già un testo suo, si accoda"""
        da, verso = s.comp.dove[a][1], s.comp.dove[b][1]; S = s.d["storie"]; x, y = S[da["st"]], S[verso["st"]]
        if da["st"] == verso["st"]: s.avviso.emit(T("Questi riquadri sono già collegati.")); return
        def f():
            i = x["c"].index(a) + 1
            if y["t"].strip(): n = len(x["t"]) + 1; x["t"] += "\n" + y["t"]; x["p"] += y["p"]; x["r"] += [[p + n, q + n, k] for p, q, k in y["r"]]
            x["c"][i:i] = y["c"]; v = verso["st"]
            for o in y["c"]: s.comp.dove[o][1]["st"] = da["st"]
            del S[v]
        s.fai(f); s.scegli([b])
    @Slot()
    def riempiPagine(s):
        """aggiunge pagine, ognuna con un riquadro dentro i margini, finché il testo ci sta tutto"""
        o = s.scelti()[0]; sid = o["st"]; d = s.d; s.finisci()
        def f():
            i = max(s.dovepag(x) for x in d["storie"][sid]["c"])
            for _ in range(200):
                if not s.comp.avanza(sid): break
                i += 1; d["pagine"].insert(i, s._nuova_pag()); m = d["marg"]; n = s.nid(); sx = M.sinistra(d, i); d["pagine"][i]["og"].append({"id": n, "k": "testo", "x": m[3] if sx else m[2], "y": m[0], "w": d["w"] - m[2] - m[3], "h": d["h"] - m[0] - m[1], "st": sid, "col": max(d["colonne"], 1), "gut": d["gut"]}); d["storie"][sid]["c"].append(n); s.comp.nuovo(d)
        s.fai(f)

    # ── scrivere ── la tastiera la tiene una casella nascosta nel QML; qui il testo segue
    def modifica(s, i, a=None, b=None):
        o = s.comp.dove[i][1]
        if o.get("bl"): s.avviso.emit(T("È bloccato: sbloccalo per scriverci.")); return
        s.edit = i; s.sel = [i]; t = s.d["storie"][o["st"]]["t"]; s.sa = len(t) if a is None else a; s.sb = s.sa if b is None else b; s.taglio = False; s.vista.emit(); s.entra.emit(t, s.sa, s.sb); s.scelto.emit()
    @Slot()
    def scriviQui(s):
        if len(s.sel) == 1 and s.scelti()[0]["k"] == "testo": s.modifica(s.sel[0])
    @Slot()
    def finisci(s):
        if s.carico: s.carico = ""
        if s.taglio: s.taglio = False
        if s.edit: s.edit = ""; s.esce.emit(); s.scelto.emit()
        s.vista.emit()
    @Slot(str)
    def scritto(s, t):
        if not s.edit or s.edit not in s.comp.dove: return
        st = s.d["storie"][s.comp.dove[s.edit][1]["st"]]; t = M.meta(t)
        if st["t"] != t: s.fai(lambda: cambia_testo(st, t), "scrivi" + s.edit)
    @Slot(int, int)
    def cursore(s, a, b):
        if s.edit and (a, b) != (s.sa, s.sb): s.sa, s.sb = a, b; s.scelto.emit(); s.vista.emit()

    def _flusso(s): return s.comp.storia(s.comp.dove[s.edit][1]["st"])
    @Slot(int, str, result=int)
    def riga(s, pos, dove):
        """dove va il cursore con le frecce su e giù, Inizio e Fine: lo sa solo chi ha composto le righe"""
        F = s._flusso(); r, k = F.cerca(pos); R = [x for x in F.righe if x.cap is None]
        if r is None or not R: return pos
        if r.cap is not None: r = next((x for x in R if x.par == r.par), R[0]); k = 0
        if dove in ("inizio", "fine"):
            a, b = F.estremi(r)
            if dove == "inizio": return F.inizi[r.par] if r.co and a == F.inizi[r.par] + 1 else a
            t = s.d["storie"][s.comp.dove[s.edit][1]["st"]]["t"]; return b - 1 if b > a and b < len(t) and t[b - 1] == " " else b
        i = R.index(r); x = r.x + r.a(k or 0); j = i + (1 if dove == "giu" else -1)
        while 0 <= j < len(R) and R[j].q == r.q and abs(R[j].y - r.y) < 1: j += 1 if dove == "giu" else -1
        if not 0 <= j < len(R): return pos if dove == "su" and i else (F.fine if dove == "giu" else 0)
        z = min((q for q in R if q.q == R[j].q and abs(q.y - R[j].y) < 1), key=lambda q: max(q.x - x, 0, x - q.x - q.w)); return F.vera(z, z.l.xToCursor(x - z.x) + z.co)

    @saldo([0.0] * 4)
    def _punto(s):
        if not s.edit or not s.tela or s.edit not in s.comp.dove: return [0.0] * 4
        o = s.comp.dove[s.edit][1]; c = s._flusso().cursore(s.sb)
        if not c: return [0.0] * 4
        q = s.d["storie"][o["st"]]["c"][c[0]]; i, o = s.comp.dove[q]
        if s.mastro != (i < 0): return [0.0] * 4
        g = M.giro(o); a = s.tela.schermo(i, *[v / U for v in g.map(QPointF(c[1], c[2] + c[3] * .08)).toTuple()]); return [float(v) for v in (a[0], a[1], o.get("rot", 0), c[3] * .84 / U * s.tela.k)]
    punto = Property("QVariantList", _punto, notify=vista)          # il cursore che lampeggia: x, y, inclinazione, altezza

    # ── viste ──
    @Slot(str)
    def prendi(s, a):
        if s.edit or s.carico or s.taglio: s.finisci()
        s.att = a; s.vista.emit()
    @Slot(str)
    def mostra(s, k):
        if k == "pulito": s.pulito = not s.pulito
        elif k == "guide": s.guide = not s.guide
        elif k == "calamita": s.aggancia = not s.aggancia
        s.vista.emit()
    @Slot()
    def senzaGuide(s): p = s.d["pagine"][s.pag]; s.fai(lambda: p.update(gv=[], go=[]))

    caratteri = Property("QVariantList", lambda s: s._car(), constant=True)
    def _car(s):
        if not hasattr(s, "_fam"): BUONI = ["Manrope", "Space Grotesk", "Breip", "Bebas Neue", "Noto Serif Display", "Noto Serif", "Inter", "Inter Display", "Caladea", "Carlito", "JetBrains Mono", "Liberation Sans", "Liberation Serif"]; L = [f for f in QFontDatabase.families() if not QFontDatabase.isPrivateFamily(f) and "Emoji" not in f and not f.startswith("Noto Sans ") and QFontDatabase.isSmoothlyScalable(f)]; s._fam = [f for f in BUONI if f in L] + sorted(f for f in L if f not in BUONI)
        return s._fam
    modelli = Property("QVariantList", lambda s: [{"id": k, "nome": T(v), "foto": QUrl.fromLocalFile(os.path.join(QUI, "foto", f"m-{k}.jpg")).toString()} for k, v in MOD.NOMI.items()], constant=True)
    formati = Property("QVariantMap", lambda s: {k: list(v) for k, v in C.FMT.items()}, constant=True)

    # ── fuori ──
    def _pagine(s, t):
        """"1-3, 7" → [0, 1, 2, 6]; vuoto = tutte; None se non si capisce"""
        n = len(s.d["pagine"]); out = []
        if not t.strip(): return list(range(n))
        for x in t.replace(" ", "").split(","):
            z = re.fullmatch(r"(\d+)(?:-(\d+))?", x)
            if not z: return None
            a, b = int(z[1]), int(z[2] or z[1])
            if not 1 <= a <= b <= n: return None
            out += range(a - 1, b)
        return list(dict.fromkeys(out))
    @Slot(str, str, bool, bool, int)
    def esporta(s, come, pagine, abb, segni, dpi):
        """come: pdf | png | stampa"""
        s.finisci(); P = s._pagine(pagine)
        if P is None: s.fatto.emit({"male": T("Le pagine non vanno bene: scrivi per esempio 1-3, 7.")}); return
        d, cart, nome = json.loads(s.foglio()), s.arch.d, s.nome; [st.update(t=M.meta(st["t"])) for st in d["storie"].values()]; base = os.path.dirname(s.perc); s._ferma = False
        def avanti(n): s._poi.emit(lambda: s.avanti.emit(n / len(P))); time.sleep(.002); return not s._ferma
        def go():
            try:
                os.makedirs(base, exist_ok=True)
                if come == "png":
                    comp = M.Compositore(d, M.Foto(cart)); q = os.path.join(base, nome + ".png") if len(P) == 1 else libero(os.path.join(base, nome + " PNG")); q = libero(q) if len(P) == 1 else q; len(P) > 1 and os.makedirs(q); e = ""; lato = max(d["w"], d["h"]) / 25.4 * dpi
                    if lato * min(d["w"], d["h"]) / 25.4 * dpi > 200e6: raise MemoryError
                    for n, i in enumerate(P):
                        im = M.immagine(d, None, i, lato, comp); im.setDotsPerMeterX(round(dpi / .0254)); im.setDotsPerMeterY(round(dpi / .0254)); f = q if len(P) == 1 else os.path.join(q, f"{nome} {i + 1:02}.png")
                        if im.isNull() or not im.save(f, "PNG"): e = "disco"; break
                        if not avanti(n + 1): e = "fermato"; break
                else:
                    if come == "stampa": c = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or STATO, "orbita-stampa"); os.makedirs(c, mode=0o700, exist_ok=True); q = libero(os.path.join(c, nome + ".pdf"))
                    else: q = libero(os.path.join(base, nome + ".pdf"))
                    e = M.pdf(d, cart, q, P, d["abb"] if abb else 0, segni, nome, avanti)
            except MemoryError: e = "troppo"
            except OSError: e = "disco"
            r = {"file": q if not e else "", "come": come, "male": {"": "", "disco": T("Non riesco a salvare: il disco è pieno o la cartella è protetta."), "fermato": T("Fermato."), "troppo": T("A questa misura l’immagine è troppo grande: scegli meno punti.")}[e]}
            s._poi.emit(lambda: s._uscito(r))
        h = threading.Thread(target=go, daemon=True); h.start()
    def _uscito(s, r):
        if r["file"] and r["come"] == "stampa":
            try: subprocess.Popen(["orbita-stampa", r["file"]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            except OSError: r["male"] = T("La stampa non è disponibile.")
        s.fatto.emit(r)
    @Slot()
    def ferma(s): s._ferma = True


class Tavolo(QQuickPaintedItem):
    """le pagine sul tavolo, con le maniglie, le guide e i righelli"""
    puntaCambiata = Signal(); zoomCambiato = Signal(); menu = Signal(float, float)

    def __init__(s, padre=None):
        super().__init__(padre); s.k = 2.0; s.ox = s.oy = 60.0; s.t = None; s.linee = []; s.cache = {}; s._punta = "freccia"; s._col = {"accento": "#1F7CF0", "tavolo": "#E6EDF6", "riga": "#C3CEDD", "scuro": "#5E6B80", "carta": "#FFFFFF"}; s.adattata = True; s.sopra = ""
        s.setAntialiasing(True)
        if IO: IO.tela = s; IO.cambiato.connect(s.update); IO.scelto.connect(s.update); IO.vista.connect(s.update)

    punta = Property(str, lambda s: s._punta, notify=puntaCambiata)
    zoom = Property(float, lambda s: s.k * 25.4 / 96, notify=zoomCambiato)
    @Slot("QVariantMap")
    def colori(s, m): s._col.update(m); s.update()

    # ── dove stanno le pagine ──
    def posto(s, i):
        d = IO.d; g = max(d["h"] * .07, 9)
        if i < 0: return 0.0, 0.0
        if d["fronte"]: return (d["w"] if i % 2 == 0 else 0.0), ((i + 1) // 2) * (d["h"] + g)
        return 0.0, i * (d["h"] + g)
    def elenco(s): return [-1] if IO.mastro else range(len(IO.d["pagine"]))
    def schermo(s, i, x, y): X, Y = s.posto(i); return (X + x) * s.k + s.ox, (Y + y) * s.k + s.oy
    def carta(s, i, x, y): X, Y = s.posto(i); return (x - s.ox) / s.k - X, (y - s.oy) / s.k - Y
    def sotto(s, x, y):
        """la pagina sotto il mouse, o la più vicina"""
        d = IO.d; m = None
        for i in s.elenco():
            a, b = s.carta(i, x, y); q = max(-a, 0, a - d["w"]) + max(-b, 0, b - d["h"])
            if m is None or q < m[0]: m = (q, i)
            if q == 0: break
        return m[1]

    @Slot()
    def adatta(s):
        """la pagina (o le due pagine accanto) tutta nella finestra"""
        if not IO.d or s.width() < 50: return
        d = IO.d; w = s.quadro(IO.pag if not IO.mastro else -1)[1]; s.k = max(.05, min(30, min((s.width() - RIG - 64) / w, (s.height() - RIG - 56) / d["h"]))); s.adattata = True; s._centra(IO.pag if not IO.mastro else -1); s.zoomCambiato.emit(); s.vedi()
    def quadro(s, i): d = IO.d; c = M.coppia(d, i) if i >= 0 else None; return (s.posto(i)[0], d["w"]) if c is None else (0.0, d["w"] * 2)
    def _centra(s, i):
        d = IO.d; X, w = s.quadro(i); _, Y = s.posto(i); s.ox = RIG + (s.width() - RIG - w * s.k) / 2 - X * s.k; h = d["h"] * s.k; s.oy = RIG + max(24, (s.height() - RIG - h) / 2) - Y * s.k
    def mostra(s, i): s.adatta() if s.adattata else (s._centra(i), s.vedi())
    @Slot(float, float, float)
    def ingrandisci(s, k, x, y):
        if not IO.d: return
        if x < 0: x, y = s.width() / 2, s.height() / 2
        n = max(.05, min(60, s.k * k)); f = n / s.k; s.ox = x - (x - s.ox) * f; s.oy = y - (y - s.oy) * f; s.k = n; s.adattata = False; s.limita(); s.zoomCambiato.emit(); s.vedi()
    @Slot(float)
    def scala(s, z): s.ingrandisci(z * 96 / 25.4 / s.k, -1, -1)
    @Slot(float, float)
    def scorri(s, dx, dy):
        if not IO.d: return
        s.ox += dx; s.oy += dy; s.limita(); i = s.sotto(s.width() / 2, s.height() / 2)
        if not IO.mastro and i != IO.pag and not IO.edit and not IO.sel and not s.t: IO.pag = i
        s.vedi()
    def limita(s):
        d = IO.d; L = s.elenco(); X, Y = (d["w"] * (2 if d["fronte"] and not IO.mastro and len(L) > 1 else 1)) * s.k, (s.posto(L[-1])[1] + d["h"]) * s.k; m = 80
        s.ox = max(m - X, min(s.width() - m, s.ox)); s.oy = max(m + RIG - Y, min(s.height() - m, s.oy))
    def vedi(s): IO.vista.emit(); s.update()
    def geometryChange(s, n, v):
        super().geometryChange(n, v)
        if IO and IO.d and n.size() != v.size(): s.adatta() if s.adattata else s.vedi()

    # ── disegno ──
    def firma(s, i, sel):
        d = IO.d; c = IO.comp; L = d["pagine"][i]["og"] if i >= 0 else d["mastro"]; v = M.coppia(d, i) if i >= 0 else None; A = L + (d["pagine"][v]["og"] if v is not None else [])
        F = [id(c.storia(o["st"])) for o in A if o["k"] == "testo"] + ([id(c.storia(o["st"], i)) for o in d["mastro"] if o["k"] == "testo"] if i >= 0 else [])
        return hash(json.dumps([L, A if v is not None else 0, d["mastro"], d["pagine"][i]["m"] if i >= 0 else 0, d["w"], d["h"], d["colori"], d["stili"], F, getattr(IO.arch, "rev", 0), sel]))
    def disegno(s, i, kpx, sel=None):
        """la pagina già disegnata a questa misura (kpx punti per millimetro)"""
        d = IO.d; f = s.firma(i, sel); c = s.cache.get((i, kpx < 1)); m = d["abb"]
        if c and c[0] == f and c[1] == kpx: return c[2]
        im = QImage(max(1, round(d["w"] * kpx)), max(1, round(d["h"] * kpx)), QImage.Format.Format_ARGB32_Premultiplied); im.fill(Qt.GlobalColor.white); p = QPainter(im); s._pagina(p, i, kpx, sel); p.end()
        if len(s.cache) > 400: s.cache.clear()
        s.cache[(i, kpx < 1)] = (f, kpx, im); return im
    def _pagina(s, p, i, kpx, sel):
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing | QPainter.RenderHint.SmoothPixmapTransform); p.scale(kpx / U, kpx / U); IO.comp.pagina(p, i, True, sel, QColor(s._col["accento"]).lighter(165))

    def paint(s, p):
        c = s._col; p.fillRect(QRectF(0, 0, s.width(), s.height()), QColor(c["tavolo"]))
        if not IO.d: return
        d = IO.d; dpr = s.window().effectiveDevicePixelRatio() if s.window() else 1; k = s.k; acc = QColor(c["accento"]); schermo = QRectF(0, 0, s.width(), s.height()); p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        for i in s.elenco():
            x, y = s.schermo(i, 0, 0); r = QRectF(round(x), round(y), round(d["w"] * k), round(d["h"] * k))
            if not r.adjusted(-60, -60, 60, 60).intersects(schermo): s.cache.pop((i, False), None); continue
            p.setPen(Qt.PenStyle.NoPen)
            for e in range(5): p.setBrush(QColor(10, 25, 60, 9)); p.drawRoundedRect(r.adjusted(-e * 1.6, -e * 1.2 + 3, e * 1.6, e * 1.8 + 3), 4, 4)
            sel = None
            if IO.edit and IO.sa != IO.sb: sel = [IO.comp.dove[IO.edit][1]["st"], min(IO.sa, IO.sb), max(IO.sa, IO.sb)]
            if r.width() * r.height() * dpr * dpr < 9e6: p.drawImage(r, s.disegno(i, k * dpr, sel))
            else: p.save(); p.setClipRect(r.intersected(schermo)); p.fillRect(r, QColor("#FFFFFF")); p.translate(x, y); s._pagina(p, i, k, sel); p.restore()
            if not IO.pulito: s._sopra(p, i, x, y, r)
        s._maniglie(p, acc); s._nuovo(p, acc)
        p.setPen(QPen(QColor("#FF7A1A"), 1.2))
        for i, v, z in s.linee: x, y = s.schermo(i, z if v else 0, 0 if v else z); p.drawLine(QPointF(x, y - 10), QPointF(x, y + d["h"] * k + 10)) if v else p.drawLine(QPointF(x - 10, y), QPointF(x + d["w"] * k + 10, y))
        if not IO.pulito: s._righelli(p)

    def _sopra(s, p, i, x, y, r):
        d = IO.d; k = s.k; m = d["marg"]; p.setBrush(Qt.BrushStyle.NoBrush)
        if IO.guide:
            a, b = (m[3], m[2]) if i >= 0 and M.sinistra(d, i) else (m[2], m[3]); p.setPen(QPen(QColor(120, 160, 225, 150), 1)); p.drawRect(QRectF(x + a * k, y + m[0] * k, (d["w"] - a - b) * k, (d["h"] - m[0] - m[1]) * k)); n = d["colonne"]
            if n > 1:
                w = (d["w"] - a - b - (n - 1) * d["gut"]) / n; p.setPen(QPen(QColor(120, 160, 225, 110), 1))
                for j in range(1, n):
                    for z in (a + j * w + (j - 1) * d["gut"], a + j * (w + d["gut"])): p.drawLine(QPointF(x + z * k, y + m[0] * k), QPointF(x + z * k, y + (d["h"] - m[1]) * k))
            if d["abb"]: p.setPen(QPen(QColor(236, 76, 76, 90), 1)); e = d["abb"] * k; p.drawRect(r.adjusted(-e, -e, e, e))
            if i >= 0:
                p.setPen(QPen(QColor(25, 179, 107, 210), 1)); g = d["pagine"][i]; [p.drawLine(QPointF(x + z * k, y - 14), QPointF(x + z * k, y + d["h"] * k + 14)) for z in g["gv"]]; [p.drawLine(QPointF(x - 14, y + z * k), QPointF(x + d["w"] * k + 14, y + z * k)) for z in g["go"]]
        for o in d["pagine"][i]["og"] if i >= 0 else d["mastro"]:
            if o["k"] not in ("testo", "foto") and o["id"] != s.sopra: continue
            p.save(); p.translate(x, y); p.scale(k / U, k / U); p.setTransform(M.giro(o), True); q = QPen(QColor(s._col["accento"]) if o["id"] == s.sopra else QColor(90, 130, 200, 90), 1.4 if o["id"] == s.sopra else 1); q.setCosmetic(True); p.setPen(q); p.drawRect(QRectF(0, 0, o["w"] * U, o["h"] * U)); p.restore()
            if o["k"] == "testo" and o["id"] == d["storie"][o["st"]]["c"][-1] and IO.comp.avanza(o["st"]) and o["id"] not in IO.sel: a = s._porta(i, o, True); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#EC4C4C")); p.drawRoundedRect(a, 4, 4); p.setPen(QPen(QColor("white"), 2)); z = a.center(); p.drawLine(z + QPointF(-4, 0), z + QPointF(4, 0)); p.drawLine(z + QPointF(0, -4), z + QPointF(0, 4))

    def _porta(s, i, o, fuori):
        """il quadratino da cui il testo esce (in basso a destra) o entra (in alto a sinistra)"""
        c = M.giro(o).map(QPointF(o["w"] * U, o["h"] * U) if fuori else QPointF(0, 0)); x, y = s.schermo(i, c.x() / U, c.y() / U); return QRectF(x - 24, y + 5, 16, 16) if fuori else QRectF(x + 8, y - 21, 16, 16)

    def _manici(s, i, o):
        """→ [(hx, hy, punto)] e il pomello per girare"""
        g = M.giro(o); w, h = o["w"] * U, o["h"] * U; f = lambda a, b: QPointF(*s.schermo(i, *[v / U for v in g.map(QPointF(a, b)).toTuple()])); L = [(a, b, f(w / 2 + a * w / 2, h / 2 + b * h / 2)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
        if o["w"] * s.k < 44: L = [q for q in L if q[0]]
        if o["h"] * s.k < 44: L = [q for q in L if q[1] or o["w"] * s.k >= 44 and q[0]]
        r = math.radians(o.get("rot", 0)); c = f(w / 2, 0); return L, c + QPointF(math.sin(r) * 26, -math.cos(r) * 26)

    def _maniglie(s, p, acc):
        S = IO.scelti()
        for o in S:
            i = IO.dovepag(o["id"])
            if (i < 0) != IO.mastro: continue
            x, y = s.schermo(i, 0, 0); p.save(); p.translate(x, y); p.scale(s.k / U, s.k / U); p.setTransform(M.giro(o), True); q = QPen(QColor("#8A96A8") if o.get("bl") else QColor("#FF7A1A") if IO.taglio else acc, 1.8); q.setCosmetic(True); p.setPen(q); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRect(QRectF(0, 0, o["w"] * U, o["h"] * U)); p.restore()
            if o["k"] == "testo" and not IO.pulito: s._filo(p, o, acc)
        if len(S) != 1 or S[0].get("bl") or IO.edit or IO.pulito: return
        o = S[0]; i = IO.dovepag(o["id"])
        if (i < 0) != IO.mastro: return
        L, g = s._manici(i, o); p.setPen(QPen(acc, 1.6)); p.setBrush(QColor("white"))
        if not IO.taglio: p.drawEllipse(g, 5.5, 5.5)
        for a, b, c in L: p.drawRoundedRect(QRectF(c.x() - 4.5, c.y() - 4.5, 9, 9), 3, 3)

    def _filo(s, p, o, acc):
        """da dove arriva il testo e dove va"""
        st = IO.d["storie"][o["st"]]; c = st["c"]; j = c.index(o["id"]); i = IO.dovepag(o["id"]); av = IO.comp.avanza(o["st"]) and j == len(c) - 1
        if len(c) > 1:
            q = QPen(QColor(acc.red(), acc.green(), acc.blue(), 150), 1.4); q.setDashPattern([4, 3]); p.setPen(q)
            for a, b in zip(c, c[1:]):
                x, y = IO.comp.dove[a], IO.comp.dove[b]; z = s._porta(x[0], x[1], True).center(), s._porta(y[0], y[1], False).center(); p.drawLine(*z)
        for fuori in (False, True):
            if not fuori and j == 0: continue
            r = s._porta(i, o, fuori); p.setPen(QPen(QColor("#EC4C4C") if fuori and av else acc, 1.5)); p.setBrush(QColor("#EC4C4C") if fuori and av else QColor("white")); p.drawRoundedRect(r, 4, 4); z = r.center(); p.setPen(QPen(QColor("white") if fuori and av else acc, 2))
            if fuori and (av or j == len(c) - 1): p.drawLine(z + QPointF(-4, 0), z + QPointF(4, 0)); p.drawLine(z + QPointF(0, -4), z + QPointF(0, 4))
            else: p.drawPolyline(QPolygonF([z + QPointF(-2, -4), z + QPointF(2.5, 0), z + QPointF(-2, 4)]))

    def _nuovo(s, p, acc):
        t = s.t
        if t and t["fai"] in ("crea", "zona") and t.get("a"):
            x0, y0, x1, y1 = t["x"], t["y"], *t["a"]; r = QRectF(QPointF(x0, y0), QPointF(x1, y1)).normalized(); p.setPen(QPen(acc, 1.4)); p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 28))
            if t["fai"] == "crea" and IO.att == "linea": p.drawLine(QPointF(x0, y0), QPointF(x1, y1))
            elif t["fai"] == "crea" and IO.att == "cerchio": p.drawEllipse(r)
            else: p.drawRect(r)
        if t and t["fai"] in ("crea", "tira", "muovi", "gira") and t.get("dice"): s._dice(p, t["dice"], *t["a"])

    def _dice(s, p, testo, x, y):
        f = p.font(); f.setFamily("Manrope"); f.setPixelSize(12); f.setBold(True); p.setFont(f); w = p.fontMetrics().horizontalAdvance(testo) + 16; r = QRectF(min(x + 16, s.width() - w - 6), min(y + 18, s.height() - 30), w, 24); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#1C2430")); p.drawRoundedRect(r, 8, 8); p.setPen(QColor("white")); p.drawText(r, Qt.AlignmentFlag.AlignCenter, testo)

    def _righelli(s, p):
        c = s._col; p.fillRect(QRectF(0, 0, s.width(), RIG), QColor(c["carta"])); p.fillRect(QRectF(0, 0, RIG, s.height()), QColor(c["carta"])); i = -1 if IO.mastro else IO.pag; x0, y0 = s.schermo(i, 0, 0); d = IO.d
        passo = next((q for q in (1, 2, 5, 10, 20, 50, 100, 200, 500) if q * s.k >= 52), 1000); fino = passo / 5 if passo > 1 else 1; f = p.font(); f.setFamily("Manrope"); f.setPixelSize(9); p.setFont(f)
        a = QColor(s._col["accento"]); a.setAlpha(34); p.fillRect(QRectF(x0, 0, d["w"] * s.k, RIG), a); p.fillRect(QRectF(0, y0, RIG, d["h"] * s.k), a)
        for vert, o, L in ((False, x0, s.width()), (True, y0, s.height())):
            n = math.ceil((RIG - o) / s.k / fino); p.setPen(QPen(QColor(c["scuro"]), 1))
            while (z := o + n * fino * s.k) < L:
                g = abs(n * fino / passo - round(n * fino / passo)) < .01; e = 9 if g else 4
                if vert:
                    p.drawLine(QPointF(RIG - e, z), QPointF(RIG, z))
                    if g: p.save(); p.translate(9, z - 2); p.rotate(-90); p.drawText(QPointF(0, 0), str(round(n * fino))); p.restore()
                else:
                    p.drawLine(QPointF(z, RIG - e), QPointF(z, RIG)); g and p.drawText(QPointF(z + 3, 10), str(round(n * fino)))
                n += 1
        p.fillRect(QRectF(0, 0, RIG, RIG), QColor(c["carta"])); p.setPen(QPen(QColor(c["riga"]), 1)); p.drawLine(QPointF(0, RIG), QPointF(s.width(), RIG)); p.drawLine(QPointF(RIG, 0), QPointF(RIG, s.height()))

    # ── mouse ──
    def dentro(s, o, i, x, y, e=0):
        a, b = s.carta(i, x, y); q = M.giro(o).inverted()[0].map(QPointF(a * U, b * U)); e = e / s.k * U
        if o["k"] == "linea": w, h = o["w"] * U, o["h"] * U; y0, y1 = (h, 0) if o.get("su") else (0, h); L = math.hypot(w, y1 - y0) or 1; t = max(0, min(1, (q.x() * w + (q.y() - y0) * (y1 - y0)) / L / L)); return math.hypot(q.x() - t * w, q.y() - y0 - t * (y1 - y0)) < 6 / s.k * U
        return -e <= q.x() <= o["w"] * U + e and -e <= q.y() <= o["h"] * U + e
    def colpito(s, x, y, tipo=None):
        for i in [s.sotto(x, y)] + [j for j in s.elenco()]:
            for o in reversed(IO.d["pagine"][i]["og"] if i >= 0 else IO.d["mastro"]):
                if (not tipo or o["k"] == tipo) and s.dentro(o, i, x, y, 3 if min(o["w"], o["h"]) * s.k < 8 else 0): return i, o
        return None

    def _cosa(s, x, y):
        """→ (che cosa c'è sotto il mouse, dati)"""
        if not IO.pulito and (x < RIG or y < RIG): return "righello", x < RIG
        if IO.carico: return "carico", None
        if IO.att == "mano": return "mano", None
        if IO.att != "scegli": return "crea", None
        S = IO.scelti()
        if len(S) == 1 and not S[0].get("bl") and not IO.pulito:
            o = S[0]; i = IO.dovepag(o["id"])
            if (i < 0) == IO.mastro:
                if o["k"] == "testo" and s._porta(i, o, True).adjusted(-3, -3, 3, 3).contains(x, y): return "porta", o
                if not IO.edit:
                    L, g = s._manici(i, o)
                    if not IO.taglio and math.hypot(g.x() - x, g.y() - y) < 11: return "gira", o
                    for a, b, c in L:
                        if abs(c.x() - x) < 9 and abs(c.y() - y) < 9: return "tira", (o, a, b)
        if IO.edit:
            st = IO.d["storie"][IO.comp.dove[IO.edit][1]["st"]]
            for q in st["c"]:
                i, o = IO.comp.dove[q]
                if (i < 0) == IO.mastro and s.dentro(o, i, x, y): return "testo", (i, o)
        c = s.colpito(x, y)
        if IO.taglio and c and c[1]["id"] in IO.sel: return "foto", c
        scelto = next((o for o in S if (IO.dovepag(o["id"]) < 0) == IO.mastro and s.dentro(o, IO.dovepag(o["id"]), x, y)), None)
        if scelto and (not c or c[1]["id"] not in IO.sel): c = (IO.dovepag(scelto["id"]), scelto)          # quello già scelto si tiene anche se sopra c'è altro
        if IO.guide and not IO.pulito and not IO.mastro and not (c and c[1]["id"] in IO.sel):
            i = s.sotto(x, y); a, b = s.carta(i, x, y); g = IO.d["pagine"][i]
            for k, v in (("gv", a), ("go", b)):
                for j, z in enumerate(g[k]):
                    if abs(z - v) * s.k < 4: return "guida", (i, k, j)
        return ("oggetto", c) if c else ("vuoto", None)

    @Slot(float, float, int, int)
    def premi(s, x, y, tasto, mod):
        if not IO.d: return
        q, v = s._cosa(x, y); mai = bool(mod & Qt.KeyboardModifier.ShiftModifier.value); ctrl = bool(mod & Qt.KeyboardModifier.ControlModifier.value); alt = bool(mod & Qt.KeyboardModifier.AltModifier.value); s.linee = []; prima = IO.foglio()
        if tasto == 4 or q == "mano": s.t = {"fai": "mano", "x": x, "y": y}; s._cursore("pugno"); return
        if tasto == 2:
            if q == "oggetto" and v[1]["id"] not in IO.sel: IO.finisci(); IO.pag = v[0] if v[0] >= 0 else IO.pag; IO.scegli([v[1]["id"]])
            elif q == "vuoto": IO.finisci(); IO.scegli([])
            s.menu.emit(x, y); return
        base = {"x": x, "y": y, "prima": prima, "a": (x, y)}
        if q != "testo" and IO.edit and q != "porta": IO.finisci()
        if q in ("vuoto", "crea", "oggetto") and not IO.mastro: IO.pag = s.sotto(x, y) if q != "oggetto" else v[0]
        if q == "righello":
            if IO.mastro: return
            i = IO.pag = s.sotto(max(x, RIG + 1), max(y, RIG + 1)); s.t = {**base, "fai": "guida", "pag": i, "k": "gv" if v else "go", "z": None}
        elif q == "carico":
            c = s.colpito(x, y, "testo")
            if c and c[1]["id"] != IO.carico and not c[1].get("bl"): a = IO.carico; IO.carico = ""; IO.aggancia_testo(a, c[1]["id"])
            else: IO.pag = s.sotto(x, y) if not IO.mastro else IO.pag; s.t = {**base, "fai": "crea", "carico": IO.carico}
        elif q == "crea": s.t = {**base, "fai": "crea"}; IO.scegli([])
        elif q == "porta":
            IO.finisci(); IO.carico = v["id"]; IO.vista.emit()
        elif q == "gira": i = IO.dovepag(v["id"]); c = s.schermo(i, v["x"] + v["w"] / 2, v["y"] + v["h"] / 2); s.t = {**base, "fai": "gira", "o": v, "c": c, "da": math.degrees(math.atan2(y - c[1], x - c[0])) - v.get("rot", 0)}
        elif q == "tira": o, a, b = v; s.t = {**base, "fai": "tira", "o": o, "h": (a, b), "v": copia(o), "pag": IO.dovepag(o["id"]), "rif": s._mire(IO.dovepag(o["id"]), [o["id"]])}
        elif q == "testo":
            i, o = v; F = IO._flusso(); pos = s._posizione(i, o, F, x, y); s.t = {**base, "fai": "testo", "da": IO.sa if mai else pos}; IO.sa, IO.sb = s.t["da"], pos; IO.entra.emit(IO.d["storie"][o["st"]]["t"], IO.sa, IO.sb); IO.scelto.emit(); IO.vista.emit()
        elif q == "foto": i, o = v; s.t = {**base, "fai": "foto", "o": o, "p": (o.get("px", 0), o.get("py", 0))}
        elif q == "guida": s.t = {**base, "fai": "guida", "pag": v[0], "k": v[1], "z": IO.d["pagine"][v[0]][v[1]].pop(v[2])}
        elif q == "oggetto":
            i, o = v; gia = o["id"] in IO.sel
            if mai or ctrl: IO.scegli([z for z in IO.sel if z != o["id"]] if gia else IO.sel + [o["id"]]); s.t = None if gia else {**base, "fai": "attendi"}; 
            elif not gia: IO.scegli([o["id"]])
            if s.t is None and mai and gia: return
            L = IO.liberi(); s.t = {**base, "fai": "muovi", "L": L, "v": [(z["x"], z["y"]) for z in L], "pag": i, "gia": gia and len(IO.sel) == 1, "id": o["id"], "alt": alt, "via": False}
        else:
            if not mai: IO.scegli([])
            s.t = {**base, "fai": "zona", "tieni": list(IO.sel)}
        s.vedi()

    def _posizione(s, i, o, F, x, y): a, b = s.carta(i, x, y); q = M.giro(o).inverted()[0].map(QPointF(a * U, b * U)); return F.tocca(IO.d["storie"][o["st"]]["c"].index(o["id"]), q.x(), q.y())

    def _mire(s, i, salta):
        """a cosa ci si aggancia: bordi e centro della pagina, margini, colonne, guide, gli altri oggetti"""
        d = IO.d; m = d["marg"]; a, b = (m[3], m[2]) if i >= 0 and M.sinistra(d, i) else (m[2], m[3]); X = {0, d["w"], d["w"] / 2, a, d["w"] - b, -d["abb"], d["w"] + d["abb"]}; Y = {0, d["h"], d["h"] / 2, m[0], d["h"] - m[1], -d["abb"], d["h"] + d["abb"]}; n = d["colonne"]; w = (d["w"] - a - b - (n - 1) * d["gut"]) / n
        for j in range(1, n): X |= {a + j * w + (j - 1) * d["gut"], a + j * (w + d["gut"])}
        if i >= 0: X |= set(d["pagine"][i]["gv"]); Y |= set(d["pagine"][i]["go"])
        for o in d["pagine"][i]["og"] if i >= 0 else d["mastro"]:
            if o["id"] not in salta: r = IO.cornice([o]); X |= {r.left(), r.right(), r.center().x()}; Y |= {r.top(), r.bottom(), r.center().y()}
        return sorted(X), sorted(Y)
    def _presa(s, vals, mire):
        """→ (quanto spostare, la linea) o (0, None)"""
        m = min(((abs(z - v), z - v, z) for v in vals for z in mire), default=(9e9, 0, None)); return (m[1], m[2]) if m[0] * s.k < 6 else (0, None)

    @Slot(float, float, int, bool)
    def muovi(s, x, y, mod, premuto):
        if not IO.d: return
        if not premuto or not s.t:
            q, v = s._cosa(x, y); n = {"righello": "guidav" if v else "guidao", "carico": "carico", "mano": "mano", "crea": "croce", "porta": "dito", "gira": "gira", "testo": "testo", "foto": "mano", "oggetto": "sposta", "vuoto": "freccia"}.get(q, "freccia")
            if q == "tira": o, a, b = v; g = (math.degrees(math.atan2(b, a)) + o.get("rot", 0)) % 180; n = "tirao" if g < 22 or g > 158 else "tirad" if g < 68 else "tirav" if g < 112 else "tiras"
            if q == "guida": n = "guidav" if v[1] == "gv" else "guidao"
            s._cursore(n); z = v[1]["id"] if q == "oggetto" and v[1]["id"] not in IO.sel else ""
            if z != s.sopra: s.sopra = z; s.update()
            return
        t = s.t; mai = bool(mod & Qt.KeyboardModifier.ShiftModifier.value); ctrl = bool(mod & Qt.KeyboardModifier.ControlModifier.value); f = t["fai"]; aggancia = IO.aggancia and not ctrl; t["a"] = (x, y); s.linee = []
        if f == "mano": s.scorri(x - t["x"], y - t["y"]); t["x"], t["y"] = x, y; return
        if f == "testo":
            for q in IO.d["storie"][IO.comp.dove[IO.edit][1]["st"]]["c"]:
                i, o = IO.comp.dove[q]
                if (i < 0) == IO.mastro and s.dentro(o, i, x, y): break
            else: i, o = IO.comp.dove[IO.edit]
            IO.sa, IO.sb = t["da"], s._posizione(i, o, IO._flusso(), x, y); IO.scelto.emit(); IO.vista.emit(); return
        if f == "muovi":
            if not t["via"] and math.hypot(x - t["x"], y - t["y"]) < 4: return
            if not t["L"]: return
            if not t["via"]:
                t["via"] = True
                if t["alt"]:              # Alt: si porta via una copia
                    n = IO.gemelli(t["L"]); IO.lista().extend(n); IO.comp.indice(); IO.sel = [o["id"] for o in n]; t["L"] = n
                t["rif"] = s._mire(t["pag"], [o["id"] for o in t["L"]]); t["b"] = IO.cornice(t["L"])
            dx, dy = (x - t["x"]) / s.k, (y - t["y"]) / s.k
            if mai: dx, dy = (dx, 0) if abs(dx) > abs(dy) else (0, dy)
            if aggancia:
                b = t["b"].translated(dx, dy); X, Y = t["rif"]; a, l = s._presa((b.left(), b.center().x(), b.right()), X)
                if not (mai and dx == 0): dx += a; l is None or s.linee.append((t["pag"], True, l))
                a, l = s._presa((b.top(), b.center().y(), b.bottom()), Y)
                if not (mai and dy == 0): dy += a; l is None or s.linee.append((t["pag"], False, l))
            for o, (a, b) in zip(t["L"], t["v"]): o["x"], o["y"] = round(a + dx, 3), round(b + dy, 3)
            c = IO.cornice(t["L"]); t["dice"] = f"{c.x():.1f} · {c.y():.1f} mm"
        elif f == "tira": s._tira(t, x, y, mai, aggancia)
        elif f == "gira":
            g = math.degrees(math.atan2(y - t["c"][1], x - t["c"][0])) - t["da"]; g = round(g / 15) * 15 if mai else round(g) if abs(g - round(g / 45) * 45) > 2 else round(g / 45) * 45; g = (g + 180) % 360 - 180; t["o"]["rot"] = g; t["dice"] = f"{g:.0f}°"
        elif f == "foto":
            o = t["o"]; im = IO.misura(o["img"]) if o.get("img") else None
            if im:
                r, _ = M.posa(o, *im); r_ = math.radians(-o.get("rot", 0)); dx, dy = x - t["x"], y - t["y"]; dx, dy = (dx * math.cos(r_) - dy * math.sin(r_)) / s.k * U, (dx * math.sin(r_) + dy * math.cos(r_)) / s.k * U
                for k, e, q, p0 in (("px", (o["w"] * U - r.width()) / 2, dx, t["p"][0]), ("py", (o["h"] * U - r.height()) / 2, dy, t["p"][1])):
                    if abs(e) > 1: o[k] = round(max(-1, min(1, p0 + q / e)), 4)
        elif f == "guida":
            a, b = s.carta(t["pag"], x, y); t["z"] = round(a if t["k"] == "gv" else b, 1); X = s._mire(t["pag"], [])[0 if t["k"] == "gv" else 1] if aggancia else []; e, l = s._presa((t["z"],), X); t["z"] = round(t["z"] + e, 2); s.linee = [(t["pag"], t["k"] == "gv", t["z"])]
        elif f == "crea" or f == "zona":
            if f == "crea":
                i = -1 if IO.mastro else IO.pag
                if aggancia:
                    t.setdefault("rif", s._mire(i, [])); a, b = s.carta(i, x, y); X, Y = t["rif"]; e, l = s._presa((a,), X); g, m = s._presa((b,), Y); x += e * s.k; y += g * s.k; s.linee = [(i, v, z) for v, z in ((True, l), (False, m)) if z is not None]
                    if "ancora" not in t: a, b = s.carta(i, t["x"], t["y"]); t["x"] += s._presa((a,), X)[0] * s.k; t["y"] += s._presa((b,), Y)[0] * s.k; t["ancora"] = True
                if mai:
                    if IO.att == "linea": x, y = (x, t["y"]) if abs(x - t["x"]) > abs(y - t["y"]) else (t["x"], y)
                    else: z = max(abs(x - t["x"]), abs(y - t["y"])); x, y = t["x"] + math.copysign(z, x - t["x"]), t["y"] + math.copysign(z, y - t["y"])
                t["a"] = (x, y); t["dice"] = f"{abs(x - t['x']) / s.k:.1f} × {abs(y - t['y']) / s.k:.1f} mm"
            else:
                r = QRectF(QPointF(t["x"], t["y"]), QPointF(x, y)).normalized(); L = [o["id"] for i in s.elenco() if i == (IO.pag if i >= 0 else -1) for o in (IO.d["pagine"][i]["og"] if i >= 0 else IO.d["mastro"]) for b in [IO.cornice([o])] if r.intersects(QRectF(QPointF(*s.schermo(i, b.left(), b.top())), QPointF(*s.schermo(i, b.right(), b.bottom()))))]; L = t["tieni"] + [z for z in L if z not in t["tieni"]]
                if L != IO.sel: IO.scegli(L)
        if f in ("muovi", "tira", "gira", "foto"): IO.scelto.emit(); IO.vista.emit()
        s.update()

    def _tira(s, t, x, y, mai, aggancia):
        o, v = t["o"], t["v"]; hx, hy = t["h"]; i = t["pag"]; px, py = s.carta(i, x, y); r = math.radians(v.get("rot", 0)); co, si = math.cos(r), math.sin(r); w, h = v["w"], v["h"]; cx, cy = v["x"] + w / 2, v["y"] + h / 2
        if aggancia and not v.get("rot"):
            X, Y = t["rif"]
            if hx: e, l = s._presa((px,), X); px += e; l is None or s.linee.append((i, True, l))
            if hy: e, l = s._presa((py,), Y); py += e; l is None or s.linee.append((i, False, l))
        ax, ay = cx - co * hx * w / 2 + si * hy * h / 2, cy - si * hx * w / 2 - co * hy * h / 2; dx, dy = px - ax, py - ay; lx, ly = co * dx + si * dy, -si * dx + co * dy; mn = 0 if o["k"] == "linea" else 1
        nw = max(1, hx * lx) if hx else w; nh = max(mn, hy * ly) if hy else h
        if mai and hx and hy and w and h: q = max(nw / w, nh / h); nw, nh = w * q, h * q
        cx, cy = ax + co * hx * nw / 2 - si * hy * nh / 2, ay + si * hx * nw / 2 + co * hy * nh / 2; o.update(x=round(cx - nw / 2, 3), y=round(cy - nh / 2, 3), w=round(nw, 3), h=round(nh, 3)); t["dice"] = f"{nw:.1f} × {nh:.1f} mm"

    @Slot(float, float)
    def lascia(s, x, y):
        t, s.t = s.t, None; s.linee = []
        if not t or not IO.d: return
        f = t["fai"]
        if f == "muovi":
            if t["via"]: s._cambia_pagina(t["L"]); IO.passo(t["prima"])
            elif t["gia"] and IO.comp.dove[t["id"]][1]["k"] == "testo" and not IO.comp.dove[t["id"]][1].get("bl"): i, o = IO.comp.dove[t["id"]]; IO.modifica(o["id"]); p = s._posizione(i, o, IO._flusso(), x, y); IO.modifica(o["id"], p, p)
        elif f in ("tira", "gira", "foto"): IO.passo(t["prima"])
        elif f == "guida":
            d = IO.d; fuori = t["z"] is None or not (0 <= t["z"] <= (d["w"] if t["k"] == "gv" else d["h"])) or x < RIG and t["k"] == "gv" or y < RIG and t["k"] == "go"
            if not fuori: d["pagine"][t["pag"]][t["k"]].append(t["z"])
            IO.passo(t["prima"])
        elif f == "crea":
            i = -1 if IO.mastro else IO.pag; a, b = s.carta(i, t["x"], t["y"]); c, e = s.carta(i, *t["a"]); clic = math.hypot(t["a"][0] - t["x"], t["a"][1] - t["y"]) < 6; att = IO.att if not t.get("carico") else "testo"; m = min(IO.d["w"], IO.d["h"])
            r = QRectF(a, b, m * .5, m * .5 if att == "foto" else m * .18 if att == "testo" else 0 if att == "linea" else m * .5) if clic else QRectF(QPointF(a, b), QPointF(c, e)).normalized(); altro = {"su": True} if att == "linea" and not clic and (c - a) * (e - b) < 0 else {}
            def g(): return IO.crea(att, r.x(), r.y(), max(r.width(), .5 if att != "linea" else .1), max(r.height(), 0 if att == "linea" else .5), **altro)
            if t.get("carico"):
                p = IO.foglio(); o = g(); IO.comp.indice(); q = IO.carico; IO.carico = ""; IO.aggancia_testo(q, o["id"]); IO.su[-1:] = [p]
            else:
                o = IO.fai(g); IO.att = "scegli"; IO.scegli([o["id"]])
                if att == "testo": IO.modifica(o["id"])
                elif att == "foto": IO.chiesto.emit("foto")
        s.vedi()

    def _cambia_pagina(s, L):
        """portati su un'altra pagina, diventano suoi"""
        if IO.mastro: return
        for o in L:
            i = IO.dovepag(o["id"]); b = IO.cornice([o]).center(); x, y = s.schermo(i, b.x(), b.y()); j = s.sotto(x, y)
            if j != i: X, Y = s.posto(i); A, B = s.posto(j); IO.d["pagine"][i]["og"].remove(o); o["x"] = round(o["x"] + X - A, 3); o["y"] = round(o["y"] + Y - B, 3); IO.d["pagine"][j]["og"].append(o); IO.pag = j

    @Slot(float, float)
    def doppio(s, x, y):
        s.t = None
        if not IO.d or IO.att != "scegli" or IO.carico: return
        if IO.edit:           # due clic nel testo: la parola
            q, v = s._cosa(x, y)
            if q != "testo": return
            t = IO.d["storie"][v[1]["st"]]["t"]; p = s._posizione(*v, IO._flusso(), x, y); a = b = p
            while a > 0 and (t[a - 1].isalnum() or t[a - 1] == "’"): a -= 1
            while b < len(t) and (t[b].isalnum() or t[b] == "’"): b += 1
            IO.modifica(IO.edit, a, b); return
        c = s.colpito(x, y)
        if not c:
            if not IO.mastro:      # un oggetto della pagina mastro: si va a cambiarlo lì
                i = s.sotto(x, y)
                if any(s.dentro(o, i, x, y) for o in IO.comp.di_mastro(i)): IO.vai(-1)
            return
        i, o = c
        if o["k"] == "testo": IO.scegli([o["id"]]); IO.modifica(o["id"]); p = s._posizione(i, o, IO._flusso(), x, y); IO.modifica(o["id"], p, p)
        elif o["k"] == "foto" and not o.get("bl"):
            IO.scegli([o["id"]])
            if o.get("img"): IO.taglio = True; IO.vista.emit()
            else: IO.chiesto.emit("foto")

    @Slot(str, float, float)
    def lasciaFoto(s, f, x, y): i = s.sotto(x, y); IO.finisci(); IO.pag = i if i >= 0 else IO.pag; IO.foto_in(QUrl(f).toLocalFile() if f.startswith("file:") else f, *s.carta(i, x, y))
    def _cursore(s, n):
        if n != s._punta: s._punta = n; s.puntaCambiata.emit()


class Mini(QQuickPaintedItem):
    """la miniatura di una pagina (-1 = la mastro)"""
    pCambiata = Signal()
    def __init__(s, padre=None): super().__init__(padre); s._p = 0; IO and IO.cambiato.connect(s.update)
    def _set(s, v): s._p = v; s.pCambiata.emit(); s.update()
    pag = Property(int, lambda s: s._p, _set, notify=pCambiata)
    def paint(s, p):
        if not IO.d or not IO.tela or s._p >= len(IO.d["pagine"]) or s.width() < 2: return
        dpr = s.window().effectiveDevicePixelRatio() if s.window() else 1; p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.drawImage(QRectF(0, 0, s.width(), s.height()), IO.tela.disegno(s._p, min(.99, s.width() * dpr / IO.d["w"])))


qmlRegisterType(Tavolo, "OrbitaImpagina", 1, 0, "Tavolo"); qmlRegisterType(Mini, "OrbitaImpagina", 1, 0, "Mini")
