"""Scrivi, Fogli e Presenta: quello che sta tra l'interfaccia (Ufficio.qml) e il motore dei documenti (motore.py)."""
import ctypes as C, fcntl, getpass, hashlib, importlib.util, json, os, pwd, re, shutil, sys, tempfile, threading, time, urllib.parse
from collections import OrderedDict
from PySide6.QtCore import Property, QBuffer, QByteArray, QIODevice, QMimeData, QObject, QPointF, QRect, QRectF, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QGuiApplication, QImage, QInputMethodEvent, QPainter
from PySide6.QtQml import qmlRegisterType
from PySide6.QtQuick import QQuickImageProvider, QQuickItem, QQuickPaintedItem

QUI = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("motore", os.path.join(QUI, "motore.py")); motore = importlib.util.module_from_spec(_s); _s.loader.exec_module(motore)
HOME = os.path.expanduser("~"); CASA = os.path.join(HOME, ".local/share/orbita/ufficio"); PRIMA = os.path.join(CASA, "prima")
TIPI = {"scrivi": 0, "fogli": 1, "presenta": 2}
NUOVO = {"scrivi": "docx", "fogli": "xlsx", "presenta": "pptx"}
DI = {"scrivi": "docx doc odt fodt rtf txt dotx ott docm html", "fogli": "xlsx xls ods fods csv tsv xlsm xltx ots", "presenta": "pptx ppt odp fodp ppsx pps potx otp pptm"}
SALVA = {"docx", "doc", "odt", "fodt", "rtf", "txt", "xlsx", "xls", "ods", "fods", "csv", "tsv", "pptx", "ppt", "odp", "fodp"}      # gli altri si salvano accanto, nel formato nuovo
FILTRI = {"docx": "MS Word 2007 XML", "doc": "MS Word 97", "odt": "writer8", "xlsx": "Calc MS Excel 2007 XML", "xls": "MS Excel 97", "ods": "calc8", "pptx": "Impress MS PowerPoint 2007 XML", "odp": "impress8"}      # quelli che si possono chiudere con una password
TW = 256                                                         # lato di una tessera, in punti dello schermo
SHIFT, CTRL, ALT = 0x1000, 0x2000, 0x4000
K = Qt.Key
TASTI = {K.Key_Down: 1024, K.Key_Up: 1025, K.Key_Left: 1026, K.Key_Right: 1027, K.Key_Home: 1028, K.Key_End: 1029, K.Key_PageUp: 1030, K.Key_PageDown: 1031, K.Key_Return: 1280, K.Key_Enter: 1280, K.Key_Escape: 1281,
         K.Key_Tab: 1282, K.Key_Backtab: 1282, K.Key_Backspace: 1283, K.Key_Delete: 1286, K.Key_F2: 769, K.Key_F4: 771}
SCORCIATOIE = {"B": "Bold", "I": "Italic", "U": "Underline", "Z": "Undo", "Y": "Redo", "A": "SelectAll", "L": "LeftPara", "E": "CenterPara", "R": "RightPara", "J": "JustifyPara"}
MIO = "application/x-orbita-ufficio"


def tipo_di(p): e = os.path.splitext(p)[1][1:].lower(); return next((t for t, l in DI.items() if e in l.split()), "")
def url(p): return "file://" + urllib.parse.quote(p)
def numeri(t): return [int(x) for x in re.findall(r"-?\d+", t)]


class Strati(QQuickImageProvider):
    """le miniature delle diapositive e i fotogrammi della proiezione:  image://ufficio/NOME"""
    def __init__(s): super().__init__(QQuickImageProvider.ImageType.Image); s.d = {}
    def requestImage(s, n, size, want):
        i = s.d.get(n.split("?")[0]) or QImage(2, 2, QImage.Format.Format_ARGB32_Premultiplied); size.setWidth(i.width()); size.setHeight(i.height()); return i


class Ufficio(QObject):
    cambiato = Signal(); statoCambiato = Signal(); paginaCambiata = Signal(); cursoreCambiato = Signal(); selezioneCambiata = Signal(); partiCambiate = Signal(); oggettoCambiato = Signal(); foglioCambiato = Signal()
    salvatoCambiato = Signal(); tessereCambiate = Signal(); commentiCambiati = Signal(); strutturaPronta = Signal("QVariantList"); contati = Signal(int, int); miniaturaPronta = Signal(int, int); fotogramma = Signal(int, str)
    dici = Signal(str); chiedePassword = Signal(bool); menuTesto = Signal("QVariantList"); trovato = Signal(bool, int); aperto = Signal(str); motorePronto = Signal(bool)
    _avviso = Signal(int, str); _poi = Signal(object); _tess = Signal(object, object); _pw = Signal(int, str)
    uno_solo = None

    def __init__(s, nome="scrivi", foto=None):
        super().__init__(); Ufficio.uno_solo = s; s._nome, s.strati = nome, Strati(); s._perc = s._tit = ""; s._pronto = s._apre = False
        s._stato, s._dim, s._pag, s._cur, s._vis, s._sel, s._ogg = {}, [0, 0], [], [0, 0, 0, 0], False, [], {}
        s._parti, s._parte, s._passo, s.dpr, s._cella, s._area, s._ind, s._form, s._auto = [], 0, 3840, 1.0, [0, 0, 0, 0, 0, 0], [], "A1", "", []
        s._salv, s._gen, s._scritto, s._durata, s._mt, s._bozza, s._ultimo = "", 0, 0, .1, 0, "", 0.0
        s._stili = {}; s.cache, s.vive, s._ver, s._geo, s._com, s._ant, s._attesa = OrderedDict(), set(), {}, None, [], {}, None
        s._avviso.connect(s._arriva); s._poi.connect(lambda f: f()); s._tess.connect(s._tessera); s._pw.connect(lambda t, u: (setattr(s, "_attesa", u), s.chiedePassword.emit(t == 21)))
        s.m = motore.Motore(_profilo(), s._avviso.emit, s._pw.emit, _io())
        s._tsal = QTimer(s, singleShot=True); s._tsal.timeout.connect(s.salva)
        s._tstr = QTimer(s, singleShot=True, interval=900); s._tstr.timeout.connect(s.struttura)
        s._tmin = QTimer(s, singleShot=True, interval=350); s._tmin.timeout.connect(s._miniature)
        s._tst = QTimer(s, singleShot=True, interval=30); s._tst.timeout.connect(s.statoCambiato.emit)

    # ── quello che vede il QML ──
    nome = Property(str, lambda s: s._nome, constant=True)
    c_e = Property(bool, lambda s: bool(motore.DOVE), notify=motorePronto)
    pronto = Property(bool, lambda s: s._pronto, notify=cambiato)
    apre = Property(bool, lambda s: s._apre, notify=cambiato)
    titolo = Property(str, lambda s: s._tit, notify=cambiato)
    percorso = Property(str, lambda s: s._perc, notify=cambiato)
    stato = Property("QVariantMap", lambda s: s._stato, notify=statoCambiato)
    larga = Property(int, lambda s: s._dim[0], notify=paginaCambiata)
    alta = Property(int, lambda s: s._dim[1], notify=paginaCambiata)
    pagine = Property("QVariantList", lambda s: s._pag, notify=paginaCambiata)
    cursore = Property("QVariantList", lambda s: s._cur, notify=cursoreCambiato)
    cursoreVisibile = Property(bool, lambda s: s._vis, notify=cursoreCambiato)
    selezione = Property("QVariantList", lambda s: s._sel, notify=selezioneCambiata)
    oggetto = Property("QVariantMap", lambda s: s._ogg, notify=oggettoCambiato)
    parti = Property("QVariantList", lambda s: s._parti, notify=partiCambiate)
    parte = Property(int, lambda s: s._parte, notify=partiCambiate)
    cella = Property("QVariantList", lambda s: s._cella, notify=foglioCambiato)
    area = Property("QVariantList", lambda s: s._area, notify=foglioCambiato)
    maniglia = Property("QVariantList", lambda s: s._auto, notify=foglioCambiato)
    indirizzo = Property(str, lambda s: s._ind, notify=foglioCambiato)
    formula = Property(str, lambda s: s._form, notify=foglioCambiato)
    commenti = Property("QVariantList", lambda s: s._com, notify=commentiCambiati)
    salvataggio = Property(str, lambda s: s._salv, notify=salvatoCambiato)              # "", "scrivo", "fatto", "errore"
    passo = Property(int, lambda s: s._passo, notify=tessereCambiate)                    # twip in una tessera: 3840 = 100%
    lato = Property(int, lambda s: TW, constant=True)

    # ── aprire ──
    @Slot()
    def scalda(s): s.m.fai(s.m.accendi)

    @Slot(result="QVariantList")
    def recenti(s):
        try: l = json.load(open(CASA + "/recenti.json", encoding="utf-8"))
        except (OSError, ValueError): l = []
        out = []
        for x in l:
            if x.get("t") == s._nome and os.path.exists(x.get("p", "")):
                mini = CASA + "/mini/" + hashlib.sha256(x["p"].encode()).hexdigest()[:24] + ".png"
                out.append({"percorso": x["p"], "nome": os.path.splitext(os.path.basename(x["p"]))[0], "tempo": int(os.path.getmtime(x["p"])), "dove": os.path.basename(os.path.dirname(x["p"])), "foto": url(mini) + f"?{int(os.path.getmtime(mini))}" if os.path.exists(mini) else ""})
        return out[:18]

    def _ricorda(s, p):
        try: l = json.load(open(CASA + "/recenti.json", encoding="utf-8"))
        except (OSError, ValueError): l = []
        l = [{"p": p, "t": s._nome}] + [x for x in l if x.get("p") != p]
        os.makedirs(CASA, exist_ok=True, mode=0o700); t = CASA + f"/recenti.{os.getpid()}"
        with open(t, "w", encoding="utf-8") as f: json.dump(l[:90], f)
        os.replace(t, CASA + "/recenti.json")

    @Slot(result="QVariantList")
    def modelli(s):
        for l in (s._lingua()[:2], "en"):
            d = os.path.join(QUI, "ufficio/modelli", l)
            try: v = json.load(open(d + "/elenco.json", encoding="utf-8"))
            except (OSError, ValueError): continue
            return [{**x, "file": f"{d}/{x['file']}", "foto": url(f"{d}/{x['file']}.jpg")} for x in v if x["tipo"] == s._nome]
        return []

    def _lingua(s): l = sys.modules.get("lingua"); return l.voce(l.codice())[2] if l else "it_IT"

    @Slot(str, bool)
    def apri(s, p, nuovo=False):
        """nuovo: p è un modello (o niente); il file nasce alla prima modifica"""
        if s._pronto and s._salv in ("scrivo", "errore"): s.salva()                      # quello di prima non si perde
        s._apre, s._pronto = True, False; s._chiave_doc = s._prova = ""; s._csv = None; s._scritto = 0; s.cache.clear(); s._ogg, s._sel, s._com, s._geo = {}, [], [], None
        for t in s.vive: t.img = t._k = None
        s._tsal.stop(); s.oggettoCambiato.emit(); s.selezioneCambiata.emit(); s.commentiCambiati.emit(); s._perc = "" if nuovo else p; s._modello = p if nuovo else ""
        s._tit = "" if nuovo else os.path.splitext(os.path.basename(p))[0]; s.cambiato.emit()
        lingua = s._lingua().replace("_", "-")
        if nuovo and not p: u = "private:factory/" + {"scrivi": "swriter", "fogli": "scalc", "presenta": "simpress"}[s._nome]
        else: u = url(p)
        tabella = p.lower().endswith((".csv", ".tsv"))

        def go():
            v = u
            # si apre una copia tutta sua: niente file di blocco accanto ai tuoi, e quelli in sola lettura si modificano lo stesso (si salvano altrove)
            if p and not tabella:
                d = os.path.join(CASA, f"aperto.{os.getpid()}"); shutil.rmtree(d, ignore_errors=True); q = os.path.join(d, os.path.basename(p))
                try: os.makedirs(d, mode=0o700); shutil.copyfile(p, q); v = url(q)
                except OSError: pass
            if tabella:
                s._csv = _forma_csv(p); q = os.path.join(CASA, f"csv.{os.getpid()}.ods"); s.m.accendi(); s.m.macro("ApriCsv", p, q, f"{s._csv[0]},34,{s._csv[1]},1,,0,false,true,false"); v = url(q)
            e = s.m.apri(v, lingua)
            if tabella and os.path.exists(q): os.unlink(q)
            if e: return s._poi.emit(lambda: s._male(e))
            t = s.m.d("getDocumentType", C.c_int)
            if t == 1: s.m.uno("SpellOnline", {"SpellOnline": ("boolean", False)})
            nomi = {}
            if t == 0:
                f = os.path.join(CASA, f"stili.{os.getpid()}"); s.m.macro("Stili", f)
                try: nomi = dict(x.split("\t", 1) for x in open(f, encoding="utf-8").read().splitlines()); os.unlink(f)
                except (OSError, ValueError): pass
            if t == 2 and p.lower().endswith((".odp", ".fodp", ".otp")): s.m.macro("Stacca")
            if nuovo and not p: s.m.macro("Vuoto", _T("Foglio %1", 1))
            s.m.macro("Pulito"); info = s._leggi(); s._poi.emit(lambda: (setattr(s, "_stili", nomi), s._apri2(info, t)))
        s.m.fai(go)

    @staticmethod
    def delicato(p):
        """cose che si vedono ma che solo Office sa modificare: → l'avviso da dare aprendo, "" se non ce ne sono"""
        import zipfile
        try:
            with zipfile.ZipFile(p) as z:
                n = z.namelist()
                if any("/diagrams/data" in x for x in n): return "In questo file c'è uno SmartArt: si vede, ma salvando può diventare un disegno fisso. Com'era prima resta da parte."
                if any(x.startswith(("xl/slicers/", "xl/timelines/")) for x in n): return "In questo file ci sono filtri a pulsante di Excel: salvando si perdono, i dati restano. Com'era prima resta da parte."
                if any(x in n for x in ("xl/connections.xml", "xl/model/item.data")): return "Questo file prende dati da fuori: qui vedi gli ultimi salvati, non si aggiornano da soli."
                if "word/document.xml" in n and z.getinfo("word/document.xml").file_size < 20_000_000 and re.search(rb"<w:sdtContent>\s*<w:p[ >]", (t := z.read("word/document.xml"))) and b"<w:dropDownList" in t: return "In questo modulo ci sono menu a tendina: salvando possono semplificarsi. Com'era prima resta da parte."
        except (OSError, zipfile.BadZipFile, KeyError, RuntimeError): pass
        return ""

    def _male(s, e): s._apre = False; s.cambiato.emit(); s.aperto.emit(e)

    def _apri2(s, info, t):
        s._nome = {0: "scrivi", 1: "fogli", 2: "presenta"}.get(t, s._nome); s._metti(info); s._apre, s._pronto = False, True; s._salv = "fatto" if s._perc else ""
        if s._perc and (d := s.delicato(s._perc)): QTimer.singleShot(900, lambda: s.dici.emit(d))
        s._mt = os.path.getmtime(s._perc) if s._perc else 0
        if s._perc: s._ricorda(s._perc)
        s.cambiato.emit(); s.salvatoCambiato.emit(); s.aperto.emit(""); s._zoom()
        if s._nome == "scrivi": s._tstr.start()
        if s._nome == "presenta": s._tmin.start()
        if s._nome == "fogli": s._geometria()

    def _leggi(s):
        """misure, pagine e parti: gira nel filo del motore"""
        d = s.m.d; n = d("getParts", C.c_int); dim = s.m.misure(); r = {"dim": dim, "n": n, "parte": d("getPart", C.c_int)}
        if s._nome == "scrivi" or d("getDocumentType", C.c_int) == 0:
            v = numeri(d.testo("getPartPageRectangles")); r["pag"] = [v[i:i + 4] for i in range(0, len(v) - 3, 4)]; r["parte"] = 0
        else:
            r["pag"] = [[0, 0, *dim]]; r["parti"] = []
            for i in range(n):
                try: inf = json.loads(d.testo("getPartInfo", C.c_int(i)) or "{}")
                except ValueError: inf = {}
                r["parti"].append({"nome": d.testo("getPartName", C.c_int(i)), "visibile": str(inf.get("visible", "1")) != "0", "id": str(inf.get("hash", i)), "colore": inf.get("tabbgcolor", inf.get("tabColor", -1))})
        return r

    def _metti(s, r):
        s._dim, s._pag = list(r["dim"]), r["pag"]; s.paginaCambiata.emit()
        if "parti" in r:
            cambia = r["parte"] != s._parte or r["parti"] != s._parti
            s._parti, s._parte = r["parti"], r["parte"]
            if cambia: s.partiCambiate.emit(); s._ricontrolla()

    def _rileggi(s): s.m.fai(lambda: (lambda r: s._poi.emit(lambda: s._metti(r)))(s._leggi()))

    @Slot(str)
    def password(s, t):
        """gira fuori dal filo del motore, che è fermo ad aspettare proprio lei"""
        u, s._attesa = s._attesa, None; s._chiave_doc = t or ""
        if u: s.m.k("setDocumentPassword", None, motore.B(u), motore.B(t) if t else None)

    # ── avvisi dal motore (arrivano già nel filo dell'interfaccia) ──
    def _arriva(s, t, p):
        if t == 0: return s._sporco(p)
        if t == 8:
            k, _, v = p.partition("=")
            if p.startswith("{"):
                try: j = json.loads(p); k, v = j.get("commandName", ""), str(j.get("state", ""))
                except ValueError: return
            k = k.replace(".uno:", ""); s._stato = {**s._stato, k: v}
            if k in ("Undo", "ModifiedStatus") and v == "true" and k == "ModifiedStatus": s._toccato()
            return s._tst.start() if not s._tst.isActive() else None
        if t in (1, 24):
            if p.startswith("{"):
                try: p = json.loads(p).get("rectangle", "")
                except ValueError: return
            n = numeri(p)
            if len(n) >= 4: s._cur = n[:4]; s.cursoreCambiato.emit()
        elif t == 5: s._vis = p == "true"; s.cursoreCambiato.emit()
        elif t == 2: s._sel = [n for n in (numeri(r) for r in p.split(";")) if len(n) == 4 and n[2] > 0]; s.selezioneCambiata.emit()
        elif t == 6:
            if p.startswith("EMPTY") or not p.strip(): s._ogg = {}
            else:
                n = numeri(p.split("{")[0]); s._ogg = {"x": n[0], "y": n[1], "w": n[2], "h": n[3], "angolo": n[4] if len(n) > 4 else 0, "tabella": False}
            s.oggettoCambiato.emit()
        elif t == 13: s._rileggi(); s._tmin.start() if s._nome == "presenta" else None
        elif t == 14: s._rileggi()
        elif t == 17:
            n = numeri(p); s._cella = n[:6] if len(n) >= 6 else [0, 0, 0, 0, -1, -1]; s.foglioCambiato.emit()
        elif t == 19: s._form = p if not p.startswith("{") else str(json.loads(p).get("formula", p)); s.foglioCambiato.emit()
        elif t == 34: s._ind = p.strip(); s.foglioCambiato.emit()
        elif t == 42: s._area = numeri(p)[:4] if "EMPTY" not in p else []; s.foglioCambiato.emit()
        elif t == 43: s._auto = numeri(p)[:4] if "EMPTY" not in p else []; s.foglioCambiato.emit()
        elif t in (33, 50): s._geometria()
        elif t == 23: s._menu(p)
        elif t == 32: s._leggi_commenti()
        elif t == 12: s.trovato.emit(False, 0)
        elif t == 15:
            try: s.trovato.emit(True, len(json.loads(p).get("searchResultSelection", [])))
            except ValueError: s.trovato.emit(True, 1)
        elif t == 22 and '"kind": "error"' in p.replace('":"', '": "'): s.dici.emit("Questo comando qui non si può usare.")
        elif t == 7:
            u = p if not p.startswith("{") else str(json.loads(p).get("link", ""))
            if re.match(r"(https?|mailto):", u): self_open(u)
        elif t == 36:                                             # le finestre di LibreOffice non si vedono mai: si chiudono
            try: j = json.loads(p)
            except ValueError: return
            if j.get("action") == "created" and j.get("type") in ("dialog", "messagebox", "child_window"): s.m.fai(lambda: s.m.d("postWindow", None, C.c_uint(int(j["id"])), C.c_int(0), None))

    # ── tessere ──
    def _chiave(s, c, r): return (s._parte if s._nome != "scrivi" else 0, s._passo, c, r)

    def _sporco(s, p):
        if s._nome == "presenta": s._tmin.start()
        n = numeri(p)
        if p.startswith("EMPTY") or len(n) < 4: tocca = lambda k: True
        else:
            x, y, w, h = n[:4]; parte = n[4] if len(n) > 4 and s._nome != "scrivi" else None
            tocca = lambda k: (parte is None or k[0] == parte) and k[2] * k[1] < x + w and (k[2] + 1) * k[1] > x and k[3] * k[1] < y + h and (k[3] + 1) * k[1] > y
        for k in list(s.cache):
            if tocca(k): s.cache[k][1] = False
        for t in s.vive:
            k = t.chiave()
            if t.isVisible() and tocca(k): s._vuoi(k)

    def _vuoi(s, k):
        px = round(TW * s.dpr); parte, passo, c, r = k

        def go():
            if not s.m.d or passo != s._passo: return
            b = s.m.dipingi(None, px, px, c * passo, r * passo, passo, passo)
            i = QImage(b, px, px, px * 4, QImage.Format.Format_ARGB32_Premultiplied).copy(); s._tess.emit(k, i)
        s.m.tessera(k, go)

    def _tessera(s, k, i):
        s.cache[k] = [i, True]; s.cache.move_to_end(k)
        while len(s.cache) > 260: s.cache.popitem(last=False)
        for t in s.vive:
            if t.chiave() == k: t.img = i; t.update()

    def _ricontrolla(s):
        vive = {t.chiave() for t in s.vive}; s.m.dimentica(lambda k: k in vive or isinstance(k, str))
        for t in s.vive: t.cerca()

    @Slot(float, float)
    def zoom(s, z, dpr):
        p = max(3840 // 5, min(3840 * 4, round(3840 / max(.05, z))))
        if p == s._passo and dpr == s.dpr: return
        s._passo, s.dpr = p, dpr
        if dpr: s.tessereCambiate.emit(); s._zoom(); s._ricontrolla()

    def _zoom(s):
        px = round(TW * s.dpr); p = s._passo
        s.m.fai(lambda: s.m.d and s.m.d("setClientZoom", None, C.c_int(px), C.c_int(px), C.c_int(p), C.c_int(p)))

    @Slot(int, int, int, int)
    def vedo(s, x, y, w, h): s.m.fai(lambda: s.m.d and s.m.d("setClientVisibleArea", None, C.c_int(x), C.c_int(y), C.c_int(w), C.c_int(h)))

    # ── mano: mouse, tasti, comandi ──
    _coda = ""                                                       # l'ultimo carattere scritto, finché il cursore resta lì

    @Slot(int, int, int, int, int, int)
    def mouse(s, tipo, x, y, volte, tasto, mod):
        if tipo == 0: s._coda = ""
        m = (SHIFT if mod & 0x02000000 else 0) | (CTRL if mod & 0x04000000 else 0) | (ALT if mod & 0x08000000 else 0)
        s.m.fai(lambda: s.m.d and (s.m.quiete(2), setattr(s.m, "mano", 1), s.m.d("postMouseEvent", None, C.c_int(tipo), C.c_int(x), C.c_int(y), C.c_int(volte), C.c_int({1: 1, 2: 4, 4: 2}.get(tasto, tasto)), C.c_int(m))))

    def tasto(s, ch, cod):
        s._coda = chr(ch) if ch >= 32 and not cod & 0x6000 else ""
        if ch >= 32 or ch in (8, 13) or cod & 0xfff == 1286: s._toccato()      # senza aspettare che lo dica il motore: chi chiude subito dopo non perde niente
        def go():
            s.m.quiete(2); s.m.mano = 1 if ch >= 32 and not cod & 0x6000 else 2
            if s.m.d: s.m.d("postKeyEvent", None, C.c_int(0), C.c_int(ch), C.c_int(cod)); s.m.d("postKeyEvent", None, C.c_int(1), C.c_int(ch), C.c_int(cod))
        s.m.fai(go)

    def testo(s, t, fine=True):
        if t: s._toccato(); s._coda = t[-1]
        """testo composto (accenti morti, cinese, emoji): intero e non un tasto alla volta"""
        def go():
            s.m.quiete(2); s.m.mano = 1
            if s.m.d: s.m.d("postWindowExtTextInputEvent", None, C.c_uint(0), C.c_int(0), motore.B(t)); fine and s.m.d("postWindowExtTextInputEvent", None, C.c_uint(0), C.c_int(1), motore.B(t))
        s.m.fai(go)

    @Slot()
    def somma(s):
        """la formula proposta si conferma da sé: a voce non c'è nessuno che preme Invio"""
        s.uno("AutoSum"); s.tasto(13, TASTI[K.Key_Return])

    @Slot(str)
    def detta(s, t):
        """testo detto a voce: va dove c'è il cursore, staccato dalla parola prima"""
        if s._coda and not s._coda.isspace() and s._coda not in "([«“'’" and t[:1] not in ".,;:!?)]»”": t = " " + t
        s._toccato(); s.uno("InsertText", {"Text": ("string", t)}); s._coda = t[-1:]

    @Slot(str)
    @Slot(str, "QVariantMap")
    def uno(s, cmd, a=None):
        a = {k: tuple(v) for k, v in (a or {}).items()}; s.m.fai(lambda: s.m.uno(cmd, a))
        if cmd not in ("Bold", "Italic", "Underline", "Strikeout", "FontColor", "Color", "FontHeight", "CharFontName", "CharBackColor", "StyleApply"): s._coda = ""
        if cmd in ("Undo", "Redo"): s._toccato()                     # tornando al punto salvato il motore dice «niente di nuovo», ma il file sul disco è un altro
        if cmd in ("InsertPage", "DuplicatePage", "DeletePage", "Insert", "Remove", "Name", "Move", "AssignLayout"): QTimer.singleShot(120, s._rileggi)

    @Slot(str)
    def stile(s, n): s.macro("Stile", [n])
    stileOra = Property(str, lambda s: (lambda v: next((k for k, x in s._stili.items() if x == v), v))(str(s._stato.get("StyleApply", "")).split(";")[0]), notify=statoCambiato)

    @Slot(int, int)
    def tabella(s, c, r):
        s.uno("InsertTable", {"Columns": ("long", c), "Rows": ("long", r)})
        if s._nome == "scrivi": s.macro("TabellaTesto", [])

    @Slot(str, "QVariantList")
    def macro(s, nome, a):
        a = [int(x) if isinstance(x, float) and x == int(x) else x for x in a]
        s.m.fai(lambda: s.m.macro(nome, *a)); s._toccato()

    @Slot(int)
    def vaiParte(s, n):
        if n == s._parte or not 0 <= n < len(s._parti): return
        def go(): s.m.d("setPart", None, C.c_int(n)); r = s._leggi(); s._poi.emit(lambda: (s._metti(r), s._geometria()))
        s._sel, s._ogg = [], {}; s.selezioneCambiata.emit(); s.oggettoCambiato.emit(); s.m.fai(go)

    @Slot(int, int)
    def spostaParte(s, da, a):
        """la diapositiva «da» va al posto «a» (contati adesso)"""
        a = a - 1 if a > da else a; n = abs(a - da)
        if not n: return
        s.vaiParte(da); ultimo = len(s._parti) - 1
        for c in ["MovePageFirst"] if a == 0 else ["MovePageLast"] if a == ultimo else ["MovePageUp" if a < da else "MovePageDown"] * n: s.uno(c)
        s.m.fai(lambda: (time.sleep(.05), s._poi.emit(s._rileggi))); s._tmin.start()

    @Slot(int, int, int)
    def afferra(s, tipo, x, y): s.m.fai(lambda: s.m.d("setGraphicSelection", None, C.c_int(tipo), C.c_int(x), C.c_int(y)))

    @Slot(int, int, int)
    def seleziona(s, tipo, x, y): s.m.fai(lambda: s.m.d("setTextSelection", None, C.c_int(tipo), C.c_int(x), C.c_int(y)))

    @Slot(str, bool, str, int)
    def cerca(s, cosa, indietro, sost, modo):
        a = {"SearchItem.SearchString": ("string", cosa), "SearchItem.Backward": ("boolean", indietro), "SearchItem.Command": ("long", modo), "SearchItem.ReplaceString": ("string", sost)}
        s.m.fai(lambda: s.m.uno("ExecuteSearch", a))

    # appunti: dentro Orbita passa tutto, fuori testo e HTML
    @Slot(bool)
    def copia(s, taglia=False):
        def go():
            d = s.m.d; h, t = d.testo("getTextSelection", motore.B("text/html"), None), d.testo("getTextSelection", motore.B("text/plain;charset=utf-8"), None); s.m.uno("Cut" if taglia else "Copy")
            def su():
                q = QMimeData(); q.setData(MIO, str(os.getpid()).encode())
                if t: q.setText(t)
                if h: q.setHtml(h)
                QGuiApplication.clipboard().setMimeData(q)
            s._poi.emit(su)
        s.m.fai(go)

    @Slot(bool)
    def incolla(s, solo_testo=False):
        q = QGuiApplication.clipboard().mimeData()
        if q is None: return
        if not solo_testo and bytes(q.data(MIO)) == str(os.getpid()).encode(): return s.uno("Paste")
        if not solo_testo and q.hasImage():
            b = QBuffer(); b.open(QIODevice.OpenModeFlag.WriteOnly); QGuiApplication.clipboard().image().save(b, "PNG"); tipo, dati = "image/png", bytes(b.data())
        elif not solo_testo and q.hasHtml() and s._nome != "presenta": tipo, dati = "text/html", q.html().encode()
        elif q.hasText(): tipo, dati = "text/plain;charset=utf-8", q.text().encode()
        else: return
        s.m.fai(lambda: s.m.d("paste", C.c_bool, motore.B(tipo), C.c_char_p(dati), C.c_size_t(len(dati)))); s._toccato()

    @Slot(str)
    def immagine(s, p): s.uno("InsertGraphic", {"FileName": ("string", url(p))}); s._toccato()

    # ── foto dentro le forme: si taglia al centro con le proporzioni dell'oggetto, così non si schiaccia mai ──
    @Slot(str)
    def fotoDentro(s, p): s._nellaforma(p, "")
    @Slot(str)
    def ritaglia(s, forma): s._nellaforma("", forma)
    def _nellaforma(s, p, forma):
        r = s._ogg.get("w", 0) / max(1, s._ogg.get("h", 0))
        if not r: return
        def go():
            import tempfile
            from PySide6.QtGui import QImage, QImageReader
            with tempfile.TemporaryDirectory(prefix="orbita-foto") as d:
                f = p
                if not f:                                    # la foto che c'è già; una forma senza foto cambia solo sagoma
                    f = d + "/ora.png"; s.m.macro("EstraiFoto", f)
                    if not os.path.exists(f) or not os.path.getsize(f): s.m.macro("Vesti", "forma", forma); return
                l = QImageReader(f); l.setAutoTransform(True); i = l.read()
                if i.isNull(): return
                if max(i.width(), i.height()) > 2600: i = i.scaled(2600, 2600, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                w, h = i.width(), i.height(); a, b = (round(h * r), h) if w / h > r else (w, round(w / r)); i = i.copy((w - a) // 2, (h - b) // 2, max(1, a), max(1, b))
                t = d + ("/foto.png" if i.hasAlphaChannel() else "/foto.jpg"); i.save(t, None, 90); s.m.macro("FotoIn", t, forma, os.path.splitext(os.path.basename(p))[0] if p else "")
        s.m.fai(go); s._toccato()

    @Slot(result=str)
    def stileDelFile(s):
        """lo stile grafico di un documento fatto qui o da Astro: lo dice il carattere dei titoli"""
        import zipfile
        try:
            with zipfile.ZipFile(s._perc or s._modello) as z: t = b"".join(z.read(n)[:400000] for n in z.namelist() if n in ("ppt/theme/theme1.xml", "ppt/slides/slide1.xml", "word/styles.xml", "word/document.xml")).decode("utf-8", "replace")
        except (OSError, zipfile.BadZipFile, KeyError): return ""
        return next((k for k, c in (("manifesto", "Bebas Neue"), ("rivista", "Noto Serif Display"), ("notte", "Inter Display"), ("orbita", "Space Grotesk")) if c in t), "")

    # ── menu del tasto destro: dal motore si prende solo quello che serve, con le nostre parole ──
    def _menu(s, p):
        try: j = json.loads(p)
        except ValueError: return
        out = []
        def giu(v):
            for x in v.get("menu", []):
                c = x.get("command", "")
                if x.get("type") == "menu": giu(x)
                elif c and x.get("enabled") != "false": out.append([c, x.get("text", "").replace("~", "")])
        giu(j); s.menuTesto.emit(out)

    # ── fogli: righe e colonne ──
    def _geometria(s):
        if s._nome != "fogli": return
        def go():
            try: j = json.loads(s.m.d.testo("getCommandValues", motore.B(".uno:SheetGeometryData?columns=1&rows=1&sizes=1&hidden=1&filtered=1&groups=0")) or "{}")
            except ValueError: return
            def tratti(d):
                nasc = [(int(a), int(b)) for a, b in (x.split(":")[:2] for x in d.get("hidden", "0:0").split()) if b.isdigit()]
                out, pos, da = [], 0, 0
                for x in d.get("sizes", "").split():
                    m, f = (int(q) for q in x.split(":")[:2]); out.append((da, f, m, pos)); pos += (f - da + 1) * m; da = f + 1
                return out, nasc
            g = {"c": tratti(j.get("columns", {})), "r": tratti(j.get("rows", {}))}
            def su(): s._geo = g; s.foglioCambiato.emit()
            s._poi.emit(su)
        s.m.fai(go)

    @Slot(bool, int, int, result="QVariantList")
    def righello(s, colonne, da, a):
        """le colonne (o le righe) che si vedono fra due punti: numero, inizio, larghezza"""
        if not s._geo: return []
        out = []
        for i0, i1, m, pos in s._geo["c" if colonne else "r"][0]:
            if m <= 0 or pos > a: continue
            if pos + (i1 - i0 + 1) * m < da: continue
            i = max(i0, i0 + (da - pos) // m)
            while i <= i1 and pos + (i - i0) * m <= a and len(out) < 400: out.append([i, pos + (i - i0) * m, m]); i += 1
        return out

    # ── struttura, commenti, miniature ──
    @Slot()
    def struttura(s):
        if s._nome != "scrivi": return
        def go():
            f = os.path.join(CASA, f"titoli.{os.getpid()}"); s.m.macro("Struttura", f)
            try: v = [x.split("\t", 2) for x in open(f, encoding="utf-8", errors="replace").read().splitlines()]; os.unlink(f)
            except OSError: v = []
            r = [{"livello": int(a), "n": int(b), "testo": c} for a, b, c in (x for x in v if len(x) == 3) if a != "-1"]; q = [x[1:] for x in v if x[0] == "-1"]; s._poi.emit(lambda: (s.strutturaPronta.emit(r), q and s.contati.emit(int(q[0][0]), int(q[0][1]))))
        s.m.fai(go)

    def _leggi_commenti(s):
        def go():
            try: v = json.loads(s.m.d.testo("getCommandValues", motore.B(".uno:ViewAnnotations")) or "{}").get("comments", [])
            except ValueError: v = []
            r = [{"id": str(x.get("id")), "autore": x.get("author", ""), "testo": re.sub("<[^>]+>", " ", x.get("text") or x.get("html", "")).strip(), "quando": x.get("dateTime", "")[:16].replace("T", " "), "risolto": str(x.get("resolved")) == "true", "padre": str(x.get("parentId", x.get("parent", "0"))), "dove": numeri(str(x.get("anchorPos", "")))} for x in v]
            def su(): s._com = r; s.commentiCambiati.emit()
            s._poi.emit(su)
        s.m.fai(go)

    def _miniature(s):
        if s._nome != "presenta": return
        for n in range(len(s._parti)): s._miniatura(n)

    def _miniatura(s, n):
        def go():
            w, h = s.m.misure()
            if n >= s.m.d("getParts", C.c_int) or w < 1: return
            tieni = s._ogg and not s._vis and n != s._parte      # dipingere un'altra diapositiva fa perdere al motore l'oggetto scelto: glielo si ridà
            if tieni: s.m.macro("Ricorda")
            pw = round(200 * max(1, s.dpr)); ph = round(pw * h / w); b = s.m.dipingi(n, pw, ph, 0, 0, w, h)
            if tieni: s.m.macro("Ritorna")
            i = QImage(b, pw, ph, pw * 4, QImage.Format.Format_ARGB32_Premultiplied).copy()
            f = QImage(i.size(), QImage.Format.Format_RGB32); f.fill(Qt.GlobalColor.white); q = QPainter(f); q.drawImage(0, 0, i); q.end()
            def su(): s.strati.d[f"mini{n}"] = f; s._ver[n] = s._ver.get(n, 0) + 1; s.miniaturaPronta.emit(n, s._ver[n])
            s._poi.emit(su)
        s.m.tessera(f"mini{n}", go)

    @Slot(int, int, int)
    def proietta(s, n, w, h):
        """prepara la diapositiva n per lo schermo intero"""
        def go():
            st, entra, cambio = s.m.diapositiva(n, w, h)
            if not st: return
            img = lambda b, a, c: QImage(b, a, c, a * 4, QImage.Format.Format_ARGB32_Premultiplied); pezzi = []; f = QImage(st[0][1], st[0][2], QImage.Format.Format_RGB32); f.fill(Qt.GlobalColor.white); q = None
            for b, a, c, chi, dove in st:
                e = entra.get(chi)
                if e:                                    # un pezzo che entra: solo il suo rettangolo, così lo schermo muove poca roba
                    if q: q.end(); q = None
                    i = img(b, a, c); r = QRect(int(dove[0] * a) - 40, int(dove[1] * c) - 40, int(dove[2] * a) + 81, int(dove[3] * c) + 81).intersected(i.rect()) if dove else i.rect(); pezzi.append((i.copy(r), r, e)); f = None; continue
                if f is None: f = QImage(a, c, QImage.Format.Format_ARGB32_Premultiplied); f.fill(Qt.GlobalColor.transparent)
                if q is None: q = QPainter(f); pezzi.append((f, QRect(0, 0, a, c), None))
                q.drawImage(0, 0, img(b, a, c))
            if q: q.end()
            L, A = st[0][1], st[0][2]
            def su():
                k = f"schermo{n}"; s._ver[k] = s._ver.get(k, 0) + 1; v = []
                for x in [x for x in s.strati.d if x.startswith("schermo") and abs(int(x[7:].split("_")[0]) - n) not in (1, 2)]: s.strati.d.pop(x)      # restano solo quelle vicine: a tutto schermo pesano
                for j, (i, r, e) in enumerate(pezzi):
                    s.strati.d[f"{k}_{j}"] = i; v.append({"u": f"image://ufficio/{k}_{j}?{s._ver[k]}", "x": r.x() / L, "y": r.y() / A, "w": r.width() / L, "h": r.height() / A, **(e or {"clic": -1, "dopo": 0, "dura": 0, "come": "", "verso": ""})})
                s.fotogramma.emit(n, json.dumps({"forma": L / A, "cambio": cambio, "passi": max([x["clic"] for x in v] + [0]), "strati": v}))
            s._poi.emit(su)
        s.m.fai(go)

    appuntiPronti = Signal(int, str)
    @Slot(int)
    def appunti(s, n):
        def go():
            f = os.path.join(CASA, f"appunti.{os.getpid()}"); s.m.macro("LeggiAppunti", n, f)
            try: t = open(f, encoding="utf-8").read().replace("\r", "\n"); os.unlink(f)
            except OSError: t = ""
            s._poi.emit(lambda: s.appuntiPronti.emit(n, t))
        s.m.fai(go)

    # ── salvare: da solo, a parte e poi scambiato, così se manca la corrente resta il file di prima ──
    def _toccato(s):
        if not s._pronto: return
        s._gen += 1; s._ultimo = time.monotonic()
        if s._salv != "scrivo": s._salv = "scrivo"; s.salvatoCambiato.emit()
        s._tsal.start(int(max(1800, min(20000, s._durata * 12000)))); s._tstr.start()

    def _documenti(s):
        try: r = re.search(r'XDG_DOCUMENTS_DIR="([^"]+)"', open(HOME + "/.config/user-dirs.dirs", encoding="utf-8").read()); d = r[1].replace("$HOME", HOME)
        except (OSError, TypeError): d = os.path.join(HOME, "Documenti")
        os.makedirs(d, exist_ok=True); return d

    @Slot()
    def salva(s):
        if not s._pronto or s._salv == "fatto": return
        s._tsal.stop()
        if not s._perc:
            b = s._tit or next((x["nome"] for x in s.modelli() if x["file"] == s._modello), "") or _T({"scrivi": "Documento", "fogli": "Foglio", "presenta": "Presentazione"}[s._nome]); s._perc = _libero(os.path.join(s._documenti(), re.sub(r"[/\0]", "-", b) + "." + NUOVO[s._nome])); s._nuovo()
        elif os.path.splitext(s._perc)[1][1:].lower() not in SALVA:
            s._perc = _libero(os.path.splitext(s._perc)[0] + "." + NUOVO[s._nome]); s._nuovo(); s.dici.emit("Salvo in un file nuovo accanto: questo formato si può solo leggere.")
        elif os.path.exists(s._perc) and not (os.access(s._perc, os.W_OK) and os.access(os.path.dirname(s._perc), os.W_OK)):
            s._perc = _libero(os.path.join(s._documenti(), os.path.basename(s._perc))); s._nuovo(); s.dici.emit("Qui si può solo leggere: salvo la tua copia in Documenti.")
        elif s._mt and os.path.exists(s._perc) and abs(os.path.getmtime(s._perc) - s._mt) > 1:
            b, e = os.path.splitext(s._perc); s._perc = _libero(b + " (mia copia)" + e); s._nuovo(); s.dici.emit("Il file è stato cambiato da un altro programma: salvo una copia tutta tua.")
        s._scrivi(s._perc, s._gen)

    def _nuovo(s): s._mt = 0; s._tit = os.path.splitext(os.path.basename(s._perc))[0]; s.cambiato.emit(); s._ricorda(s._perc)

    def _scrivi(s, p, gen):
        e = os.path.splitext(p)[1][1:].lower(); primo = not s._scritto and os.path.exists(p); s._scritto += 1

        def go():
            s.m.quiete(); t0 = time.monotonic(); ok = False; vero = os.path.realpath(p); tmp = os.path.join(os.path.dirname(vero), f".orbita-{os.getpid()}.{e}")
            try:
                if primo:                                         # com'era prima di toccarlo
                    os.makedirs(PRIMA, exist_ok=True, mode=0o700); shutil.copy2(vero, os.path.join(PRIMA, hashlib.sha256(vero.encode()).hexdigest()[:20] + "." + e))
                if s._chiave_doc and e in FILTRI: s.m.macro("SalvaChiuso", tmp, FILTRI[e], s._chiave_doc); ok = os.path.exists(tmp) and _chiuso(tmp, e)      # mai in chiaro al posto di uno protetto
                else: ok = not s._chiave_doc and s.m.salva(tmp, "csv" if e == "tsv" else e, "%d,34,%d,1,,0,false,true,false" % (s._csv or (44, 76)) if e in ("csv", "tsv") else "") and os.path.getsize(tmp) > 0
                if ok:
                    with open(tmp, "rb+") as f: os.fsync(f.fileno())
                    if os.path.exists(vero): shutil.copymode(vero, tmp)
                    os.replace(tmp, vero); s.m.macro("Pulito")
            except OSError: ok = False
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
            mini = s._foto(vero) if ok and not s._chiave_doc else None
            def su():
                s._durata = time.monotonic() - t0
                if ok: s._mt = os.path.getmtime(vero)
                if ok and s._gen == gen: s._salv = "fatto"
                elif ok: s._tsal.start(1800)
                else: s._salv = "errore"
                s.salvatoCambiato.emit()
            s._poi.emit(su)
        s.m.fai(go)

    def _foto(s, p):
        """la miniatura per la pagina iniziale"""
        try:
            d = CASA + "/mini"; os.makedirs(d, exist_ok=True); w, h = s.m.misure()
            if s._nome == "scrivi": v = numeri(s.m.d.testo("getPartPageRectangles"))[:4]; x, y, w, h = v if len(v) == 4 else (0, 0, w, h)
            elif s._nome == "fogli": x, y, w, h = 0, 0, 9600, 7200
            else: x = y = 0
            pw = 360; ph = round(pw * h / w); b = s.m.dipingi(0 if s._nome == "presenta" else None, pw, ph, x, y, w, h)
            f = QImage(pw, ph, QImage.Format.Format_RGB32); f.fill(Qt.GlobalColor.white); q = QPainter(f); q.drawImage(0, 0, QImage(b, pw, ph, pw * 4, QImage.Format.Format_ARGB32_Premultiplied)); q.end()
            f.save(d + "/" + hashlib.sha256(p.encode()).hexdigest()[:24] + ".png")
        except (OSError, ZeroDivisionError, ValueError): pass

    @Slot(result=bool)
    def ceraPrima(s): return bool(s._perc) and os.path.exists(os.path.join(PRIMA, hashlib.sha256(os.path.realpath(s._perc).encode()).hexdigest()[:20] + os.path.splitext(s._perc)[1].lower()))

    @Slot(result=str)
    def apriPrima(s):
        """la copia di com'era, messa accanto al file: non si sovrascrive niente"""
        b, e = os.path.splitext(s._perc); a = os.path.join(PRIMA, hashlib.sha256(os.path.realpath(s._perc).encode()).hexdigest()[:20] + e.lower()); q = _libero(b + " (com'era)" + e)
        try: shutil.copy2(a, q); return q
        except OSError: return ""

    @Slot(str, result=bool)
    def rinomina(s, n):
        n = re.sub(r"[/\0]", "-", n.strip()).lstrip(".")
        if not n or n == s._tit: return False
        if s._perc:
            q = os.path.join(os.path.dirname(s._perc), n + os.path.splitext(s._perc)[1])
            if os.path.lexists(q): s.dici.emit("C'è già un file con questo nome."); return False
            s.m.fai(lambda: None)
            try: os.rename(s._perc, q)
            except OSError: s.dici.emit("Non puoi rinominare questo elemento."); return False
            s._perc = q; s._ricorda(q)
        s._tit = n; s.cambiato.emit(); return True

    @Slot(str)
    def esporta(s, e):
        """una copia in un altro formato, accanto al file"""
        base = os.path.splitext(s._perc)[0] if s._perc else os.path.join(s._documenti(), s._tit or "Documento"); q = _libero(base + "." + e)
        def go(): ok = s.m.salva(q, e, "" if e != "csv" else "44,34,76,1,,0,false,true,false"); s._poi.emit(lambda: s.esportato.emit(q if ok and os.path.exists(q) else ""))
        s.m.fai(go)
    esportato = Signal(str)

    @Slot()
    def stampa(s):
        """il documento com'è adesso, in un PDF di passaggio in memoria: la finestra di stampa lo butta quando si chiude"""
        d = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "orbita-stampa"); os.makedirs(d, mode=0o700, exist_ok=True)
        q = _libero(os.path.join(d, (os.path.splitext(os.path.basename(s._perc))[0] if s._perc else s._tit or "Documento").replace("/", "-") + ".pdf"))
        def go(): ok = s.m.salva(q, "pdf", ""); s._poi.emit(lambda: s.daStampare.emit(q if ok and os.path.exists(q) else ""))
        s.m.fai(go)
    daStampare = Signal(str)

    def chiudi(s):
        """alla chiusura: aspetta che l'ultimo salvataggio sia finito"""
        e = threading.Event(); s.m.fai(e.set); e.wait(20); time.sleep(.05); QGuiApplication.processEvents()      # le modifiche fatte un attimo fa
        if s._pronto and s._salv in ("scrivo", "errore"): s.salva()
        e = threading.Event(); s.m.fai(e.set); e.wait(60); QGuiApplication.processEvents(); shutil.rmtree(os.path.join(CASA, f"aperto.{os.getpid()}"), ignore_errors=True)


def self_open(u):
    import subprocess
    try: subprocess.Popen(["xdg-open", u], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError: pass


def _io():
    """il nome che firma i commenti"""
    try: u = pwd.getpwuid(os.getuid()); return u.pw_gecos.split(",")[0].strip() or u.pw_name
    except KeyError: return getpass.getuser()


def _T(t, *a): l = sys.modules.get("lingua"); return l.T(t, *a) if l else t.replace("%1", str(a[0]) if a else "")


def _profilo():
    """ogni finestra aperta ha la sua cartella del motore: in due nella stessa si guastano le impostazioni e LibreOffice cade"""
    os.makedirs(CASA, exist_ok=True, mode=0o700); i = 0
    while True:
        f = open(f"{CASA}/profilo.{i}.usato", "w")
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); _profilo.tieni = f; return f"{CASA}/profilo.{i}"      # il blocco se ne va da solo con il programma
        except OSError: f.close(); i += 1


def _libero(p):
    """un nome che non usa nessuno, nemmeno un'altra finestra che sta per salvare"""
    b, e = os.path.splitext(p); i = 2
    while os.path.lexists(p) or not _prendi(p): p = f"{b} ({i}){e}"; i += 1
    return p


def _prendi(p):
    d = CASA + "/nomi"; os.makedirs(d, exist_ok=True, mode=0o700); f = os.path.join(d, hashlib.sha256(p.encode()).hexdigest()[:24])
    with open(d + "/usato", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        try: di = open(f).read()
        except OSError: di = ""
        if di and di != str(os.getpid()) and os.path.exists("/proc/" + di): return False
        with open(f, "w") as o: o.write(str(os.getpid()))
    return True


def _forma_csv(p):
    """→ (separatore, codifica) come li vuole LibreOffice"""
    try:
        with open(p, "rb") as f: b = f.read(65536)
    except OSError: return 44, 76
    try: t, c = b.decode("utf-8" if len(b) < 65536 else "utf-8", "strict" if len(b) < 65536 else "ignore"), 76
    except UnicodeDecodeError: t, c = b.decode("cp1252", "replace"), 1
    righe = [re.sub(r'"[^"]*"', "", x) for x in t.splitlines()[:20] if x.strip()]
    voti = {x: (min(r.count(x) for r in righe), sum(r.count(x) for r in righe)) for x in ";\t,|"} if righe else {}
    return ord(max(voti, key=voti.get) if any(v[1] for v in voti.values()) else ","), c


def _chiuso(p, e):
    """il file salvato è davvero cifrato?"""
    with open(p, "rb") as f: t = f.read(8)
    if e in ("odt", "ods", "odp"):
        import zipfile
        try: return b"encryption-data" in zipfile.ZipFile(p).read("META-INF/manifest.xml")
        except (KeyError, OSError, zipfile.BadZipFile): return False
    return t == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


class Tessera(QQuickPaintedItem):
    """un quadrato di pagina: chiede il suo disegno e lo tiene finché non ne arriva uno più nuovo"""
    def __init__(s, padre=None): super().__init__(padre); s._c = s._r = -1; s.img = None; s._k = None; s.setOpaquePainting(False); s.u = Ufficio.uno_solo; s.u.vive.add(s); s.visibleChanged.connect(s.cerca); s.destroyed.connect(lambda *_, u=s.u, t=s: u.vive.discard(t))
    def chiave(s): return s.u._chiave(s._c, s._r)
    def cerca(s):
        if s._c < 0 or s._r < 0 or not s.u._pronto: return
        if s._c * s.u._passo >= s.u._dim[0] or s._r * s.u._passo >= s.u._dim[1]: s._k = s.img = None; return
        k = s.chiave(); v = s.u.cache.get(k)
        if k != s._k: s._k = k; s.img = v[0] if v else None; s.update()
        if not v or not v[1]: s.u._vuoi(k)
    def _met(s, n, v):
        if getattr(s, n) != v: setattr(s, n, v); s.spostata.emit(); s.cerca()
    spostata = Signal()
    colonna = Property(int, lambda s: s._c, lambda s, v: s._met("_c", v), notify=spostata)
    riga = Property(int, lambda s: s._r, lambda s, v: s._met("_r", v), notify=spostata)
    def paint(s, q):
        if s.img is not None: q.drawImage(QRectF(0, 0, s.width(), s.height()), s.img, QRectF(s.img.rect()))


class Tastiera(QQuickItem):
    """riceve tasti e testo composto per il documento"""
    premuto = Signal(int, int); scritto = Signal()
    def __init__(s, padre=None): super().__init__(padre); s.setFlag(QQuickItem.Flag.ItemAcceptsInputMethod, True); s.setFlag(QQuickItem.Flag.ItemIsFocusScope, False); s.u = Ufficio.uno_solo; s._r = QRectF(); s._comp = False
    def _punto(s, v): s._r = v; s.updateInputMethod(Qt.InputMethodQuery.ImCursorRectangle)
    puntoCambiato = Signal(); punto = Property(QRectF, lambda s: s._r, _punto, notify=puntoCambiato)
    def keyPressEvent(s, e):
        k, m, t, u = e.key(), e.modifiers(), e.text(), s.u; ctrl, shift = bool(m & Qt.KeyboardModifier.ControlModifier), bool(m & Qt.KeyboardModifier.ShiftModifier); alt = bool(m & Qt.KeyboardModifier.AltModifier)
        e.accept(); cod = (SHIFT if shift else 0) | (CTRL if ctrl else 0) | (ALT if alt else 0)
        if ctrl and not alt and K.Key_A <= k <= K.Key_Z:
            l = chr(k)
            if l == "Z" and shift: u.uno("Redo")
            elif l in "CX" and not shift: u.copia(l == "X")
            elif l == "V": u.incolla(shift)
            elif l in SCORCIATOIE and not shift: u.uno(SCORCIATOIE[l])
            else: e.ignore()
            return
        if k in TASTI:
            u.tasto({K.Key_Return: 13, K.Key_Enter: 13, K.Key_Tab: 9, K.Key_Backtab: 9, K.Key_Backspace: 8, K.Key_Escape: 27}.get(k, 0), TASTI[k] | cod | (SHIFT if k == K.Key_Backtab else 0)); s.premuto.emit(int(k), int(cod)); return
        if t and t.isprintable() and (not ctrl or alt):
            if len(t) == 1 and ord(t) < 0x10000: u.tasto(ord(t), 1284 if t == " " else 0)
            else: u.testo(t)
            s.scritto.emit(); return
        e.ignore()
    def inputMethodEvent(s, e):
        if e.commitString(): s.u.testo(e.commitString()); s._comp = False; s.scritto.emit()
        elif e.preeditString() or s._comp: s.u.testo(e.preeditString(), False); s._comp = bool(e.preeditString())
        e.accept()
    def inputMethodQuery(s, q):
        if q == Qt.InputMethodQuery.ImEnabled: return True
        if q == Qt.InputMethodQuery.ImCursorRectangle: return s._r
        return super().inputMethodQuery(q)


qmlRegisterType(Tessera, "Orbita.Ufficio", 1, 0, "Tessera"); qmlRegisterType(Tastiera, "Orbita.Ufficio", 1, 0, "Tastiera")
