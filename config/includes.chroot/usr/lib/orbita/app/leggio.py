"""Leggio: legge i PDF e ci lavora. Qui la parte della finestra: quali pagine disegnare, le parole, i segni, annulla e ripeti, la bozza.
Dentro i file ci mettono le mani solo programmi a parte (poppler e leggio/bottega.py): un PDF rotto o cattivo può far cadere loro, non la finestra."""
import array, bisect, collections, fcntl, hashlib, html, json, os, re, secrets, select, shutil, subprocess, sys, threading, time, unicodedata
from PySide6.QtCore import QObject, QPointF, Property, QTimer, QUrl, Qt, Signal, Slot
from PySide6.QtGui import QColor, QGuiApplication, QImage, QImageReader, QPainter, QPainterPath, QPen
from PySide6.QtQuick import QQuickImageProvider
try: from lingua import T
except ImportError:
    def T(k, *a):
        for i, v in enumerate(a): k = k.replace(f"%{i + 1}", str(v))
        return k
QUI = os.path.dirname(os.path.abspath(__file__)); HOME = os.path.expanduser("~")
STATO = os.path.join(HOME, ".local/state/orbita/leggio"); FIRME = os.path.join(HOME, ".local/share/orbita/leggio/firme")
CORTO = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or os.path.join(STATO, "corto"), "orbita-leggio")          # in memoria: sparisce spegnendo
MEMORIA, PIXEL, TROPPO = 240_000_000, 9_000_000, 2_000_000_000
LIMITI = ["prlimit", "--as=2500000000", "--cpu=30"]
FOTO = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".heic", ".avif")
PERCHE = {"password": T("Serve la password."), "rotto": T("Il file è rovinato o non è un PDF."), "vuoto": T("Dentro non c'è nemmeno una pagina."), "grande": T("È troppo grande per aprirlo qui."), "tempo": T("Ci mette troppo: il file è troppo pesante o rovinato."),
          "disco": T("Il disco è pieno o la cartella è protetta."), "verifica": T("Ho riletto il file appena fatto e non tornava: non ho toccato niente."), "nascondi": T("Non sono riuscito a togliere davvero quello che hai coperto, quindi non ho salvato."), "immagine": T("Questa immagine non si apre."), "firma": T("L'immagine della firma non c'è più: mettila di nuovo.")}


def piatta(t): return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)).casefold()
def privata(d): os.makedirs(d, mode=0o700, exist_ok=True); return d
def libero(p):
    if not os.path.lexists(p): return p
    b, e = os.path.splitext(p); i = 2
    while os.path.lexists(f"{b} ({i}){e}"): i += 1
    return f"{b} ({i}){e}"
def scrivi(p, t):
    try:
        with open(p + ".x", "w", encoding="utf-8") as f: f.write(t)
        os.chmod(p + ".x", 0o600); os.replace(p + ".x", p); return True
    except OSError: return False


class Bottega:
    """una richiesta alla volta; se si pianta o cade si ricomincia con una nuova"""
    def __init__(s): s.p = None; s.uno = threading.Lock(); s.chiusa = False
    def chiedi(s, cosa, t=60, **k):
        with s.uno:
            if s.chiusa: return {"ok": False, "perche": "tempo"}
            if s.p is None or s.p.poll() is not None:
                try: s.p = subprocess.Popen(["prlimit", "--as=5000000000", sys.executable, "-I", "-B", os.path.join(QUI, "leggio", "bottega.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None if os.environ.get("PARLA") else subprocess.DEVNULL)
                except OSError: return {"ok": False, "perche": "rotto"}
            try:
                s.p.stdin.write(json.dumps({"cosa": cosa, **k}).encode() + b"\n"); s.p.stdin.flush(); b = b""; fine = time.monotonic() + t; f = s.p.stdout.fileno()
                while not b.endswith(b"\n"):
                    if not select.select([f], [], [], max(0, fine - time.monotonic()))[0]: s.via(); return {"ok": False, "perche": "tempo"}
                    x = os.read(f, 1 << 20)
                    if not x: s.via(); return {"ok": False, "perche": "rotto"}
                    b += x
                return json.loads(b)
            except (OSError, ValueError): s.via(); return {"ok": False, "perche": "rotto"}
    def via(s):
        p, s.p = s.p, None
        if p:
            p.kill(); p.wait()
            for f in (p.stdin, p.stdout):
                try: f.close()
                except OSError: pass
    def chiudi(s):
        s.chiusa = True; p = s.p
        if p: p.kill()


class Disegni(QQuickImageProvider):
    """le pagine già disegnate, con un tetto alla memoria"""
    def __init__(s): super().__init__(QQuickImageProvider.ImageType.Image); s.c = collections.OrderedDict(); s.peso = 0; s.uno = threading.Lock(); s.vivi = ()
    def metti(s, k, i):
        with s.uno:
            s.togli_(k); s.c[k] = i; s.peso += i.sizeInBytes()
            for v in list(s.c):
                if s.peso <= MEMORIA: break
                if v != k and v not in s.vivi: s.togli_(v)
    def togli_(s, k):
        i = s.c.pop(k, None)
        if i is not None: s.peso -= i.sizeInBytes()
    def ce(s, k):
        with s.uno:
            if k in s.c: s.c.move_to_end(k); return True
        return False
    def vuota(s):
        with s.uno: s.c.clear(); s.peso = 0
    def requestImage(s, k, size, req):
        with s.uno: i = s.c.get(k)
        i = i if i is not None else QImage(1, 1, QImage.Format.Format_RGB32)
        if size is not None: size.setWidth(i.width()); size.setHeight(i.height())
        return i


class Parole:
    """il testo di una pagina: parole, riquadri, righe; in poco posto"""
    __slots__ = ("t", "r", "l", "piatto", "da")
    def __init__(s, xml):
        s.t, s.r, s.l = [], array.array("f"), array.array("I"); n = 0
        for m in re.finditer(r'<(line|word) xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(?:([^<]*)</word>)?', xml):
            if m[1] == "line": n += 1; continue
            x0, y0, x1, y1 = (float(m[i]) for i in range(2, 6))
            if len(s.t) < 60000 and abs(x0) < 1e6 and abs(y0) < 1e6: s.t.append(html.unescape(m[6] or "")); s.r.extend((x0, y0, x1 - x0, y1 - y0)); s.l.append(n)
        s.da = array.array("I"); p, k = [], 0
        for w in s.t: s.da.append(k); q = piatta(w); p.append(q); k += len(q) + 1
        s.piatto = " ".join(p)
    def zone(s, a, b):
        """i riquadri, riga per riga, delle lettere da a (compresa) a b (esclusa) del testo piatto"""
        i = bisect.bisect_right(s.da, a) - 1; out = []; riga = None
        while i < len(s.t) and s.da[i] < b:
            n = max(1, (s.da[i + 1] - 1 if i + 1 < len(s.da) else len(s.piatto)) - s.da[i]); x, y, w, h = s.r[i * 4:i * 4 + 4]; q0, q1 = max(0, a - s.da[i]) / n, min(1, (b - s.da[i]) / n); r = [x + w * q0, y, w * (q1 - q0), h] if w >= h * .5 or n == 1 else [x, y, w, h]
            if riga == s.l[i] and out: o = out[-1]; x1, y1 = max(o[0] + o[2], r[0] + r[2]), max(o[1] + o[3], r[1] + r[3]); o[0], o[1] = min(o[0], r[0]), min(o[1], r[1]); o[2], o[3] = x1 - o[0], y1 - o[1]
            else: out.append(r); riga = s.l[i]
            i += 1
        return out


class Leggio(QObject):
    cambiato = Signal(); aperto = Signal(); visto = Signal(str, bool); testoPronto = Signal(int, int); trovatiPronti = Signal(str, bool, int); lavoro = Signal()
    salvato = Signal(str, "QVariantMap"); fatto = Signal(str, str); errore = Signal(str, str); copiato = Signal(int); aggiunte = Signal(int, int); _poi = Signal(object)

    def __init__(s):
        super().__init__(); s._poi.connect(lambda f: f()); s.disegni = Disegni(); s.bot = Bottega(); s._stato = "vuoto"; s._perche = ""; s._lavora = ""; s.fine = False; s.fd = None; s.lucchetto = None; s.azzera()
        s.coda = threading.Condition(); s.voglio = []; s.incorso = {}
        for _ in range(3 if (os.cpu_count() or 2) > 4 else 2): threading.Thread(target=s.disegna, daemon=True).start()
        s.tb = QTimer(s, singleShot=True, interval=900); s.tb.timeout.connect(s.bozza)

    def azzera(s):
        s.file = ""; s.sorg = []; s.pag = []; s.mod = {}; s.storia = []; s.passo = s.salvo = 0; s.info = {}; s.pw = ""; s.cart = ""; s.testi = {}; s.tcerca = None; s.rotte = set(); s.ripreso = False; s.nf = (0, 0); s.effimero = False; s.gen = object()

    # ── aprire ──
    @Property(str, notify=aperto)
    def stato(s): return s._stato
    @Property(str, notify=aperto)
    def perche(s): return s._perche
    @Property(str, notify=aperto)
    def percorso(s): return s.file
    @Property("QVariantMap", notify=aperto)
    def dati(s): return s.info
    @Property(str, notify=lavoro)
    def lavora(s): return s._lavora
    def occupa(s, t): s._lavora = t; s.lavoro.emit()

    def impronta(s, f):
        try: x = os.stat(f); return (x.st_size, x.st_mtime_ns)
        except OSError: return (0, 0)

    @Slot(str)
    @Slot(str, str)
    def apri(s, f, pw=""):
        f = QUrl(f).toLocalFile() if f.startswith("file:") else os.path.abspath(f)
        s.lascia(); s.file = f; s._stato = "apro"; s._perche = ""; s.aperto.emit(); s.cambiato.emit(); g = s.gen
        try:
            if os.path.getsize(f) > TROPPO: raise OverflowError
            if not os.path.isfile(f): raise OSError
            s.fd = os.open(f, os.O_RDONLY | os.O_CLOEXEC); s.nf = s.impronta(f)
        except OverflowError: s._stato = "rotto"; s._perche = PERCHE["grande"]; s.aperto.emit(); return
        except PermissionError: s._stato = "rotto"; s._perche = T("Non hai il permesso di aprire questo file."); s.aperto.emit(); return
        except OSError: s._stato = "rotto"; s._perche = T("Il file non c'è più."); s.aperto.emit(); return
        # il file resta tenuto aperto: se un altro programma lo sostituisce, qui si continua a leggere quello di prima
        via = f"/proc/{os.getpid()}/fd/{s.fd}"; via = via if os.path.exists(via) else f
        nome = hashlib.sha256(os.path.realpath(f).encode()).hexdigest()[:20]; s.effimero = bool(pw); s.cart = os.path.join(CORTO if pw else STATO, nome if not pw else secrets.token_hex(8)); privata(s.cart)
        try: s.lucchetto = os.open(os.path.join(s.cart, "chiuso"), os.O_CREAT | os.O_RDWR | os.O_CLOEXEC, 0o600); fcntl.flock(s.lucchetto, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: s.molla(); s.effimero = True; s.cart = privata(os.path.join(CORTO, secrets.token_hex(8)))          # già aperto in un'altra finestra: niente bozza in due
        def go():
            r = s.bot.chiedi("apri", 60, file=via, password=pw, base=s.cart); s._poi.emit(lambda: s.arrivato(r, via, pw) if g is s.gen else None)
        threading.Thread(target=go, daemon=True).start()

    def arrivato(s, r, via, pw):
        if not r["ok"]:
            s._stato = "password" if r["perche"] == "password" else "rotto"; s._perche = (T("Non è questa: riprova.") if pw else "") if s._stato == "password" else PERCHE.get(r["perche"], PERCHE["rotto"]); s.aperto.emit(); return
        s.pw = pw; s.info = {k: r[k] for k in ("indice", "cifrato", "modifica", "copia", "stampa", "firmato", "xfa", "calcoli", "allegati")}; s.info["campi"] = len(r["campi"]); s.sorg = [s.sorgente(r.get("base") or via, r)]
        s.pag = [{"id": f"0.{i}", "s": 0, "n": i, "g": 0, "w": w, "h": h, "segni": [{**x, "id": secrets.token_hex(5)} for x in r["segni"].get(str(i), [])]} for i, (w, h) in enumerate(r["pagine"])]
        s.storia = [(s.pag, s.mod)]; s.passo = 0; s.salvo = 0; s._stato = "pronto"; s.riprendi(); s.cambiato.emit(); s.aperto.emit()          # prima le pagine: chi sente «aperto» le vuole già lì

    def sorgente(s, via, r):
        d = {"via": via, "campi": {}, "link": {}}
        for c in r["campi"]: d["campi"].setdefault(c["p"], []).append(c)
        for p, *x in r["link"]: d["link"].setdefault(p, []).append(x)
        return d

    def molla(s):
        if s.lucchetto is not None: os.close(s.lucchetto); s.lucchetto = None
    def lascia(s):
        """si chiude il documento di adesso; resta solo la bozza, se c'è qualcosa di non salvato"""
        s.tb.stop(); s.sporco and s.bozza()
        with s.coda:
            s.voglio = []
            for p in s.incorso.values(): p and p.kill()
        if s.cart and (s.effimero or not s.sporco): shutil.rmtree(s.cart, ignore_errors=True)
        s.molla()
        if s.fd is not None: os.close(s.fd); s.fd = None
        s.disegni.vuota(); s.azzera()
    @Slot()
    def chiudi(s):
        s.lascia(); s.fine = True; s.bot.chiudi()
        with s.coda: s.coda.notify_all()

    # ── bozza ──
    def bozza(s):
        if s.effimero or not s.cart or s._stato != "pronto": return
        f = os.path.join(s.cart, "bozza.json")
        if s.sporco: scrivi(f, json.dumps({"file": s.file, "nf": s.nf, "pag": s.pag, "mod": s.mod, "sorg": [{**x, "via": ""} if i == 0 else x for i, x in enumerate(s.sorg)][1:]}))
        else:
            try: os.unlink(f)
            except OSError: pass
    def riprendi(s):
        for d in os.listdir(STATO) if os.path.isdir(STATO) else []:          # bozze di tre mesi fa: basta
            p = os.path.join(STATO, d)
            try:
                if os.path.isdir(p) and p != s.cart and time.time() - os.path.getmtime(p) > 90 * 86400: shutil.rmtree(p, ignore_errors=True)
            except OSError: pass
        if s.effimero: return
        try:
            with open(os.path.join(s.cart, "bozza.json"), encoding="utf-8") as f: b = json.load(f)
            so = [{**x, "campi": {int(k): v for k, v in x["campi"].items()}, "link": {int(k): v for k, v in x["link"].items()}} for x in b["sorg"]]
            if tuple(b["nf"]) != s.nf or not s.info["modifica"] or not b["pag"] or any(not os.path.exists(x["via"]) for x in so) or any(p["s"] == 0 and not 0 <= p["n"] < len(s.pag) for p in b["pag"]): return
            s.sorg += so; s.pag = b["pag"]; s.mod = b["mod"]; s.storia.append((s.pag, s.mod)); s.passo = 1; s.ripreso = True
        except (OSError, ValueError, KeyError, TypeError): pass
    @Property(bool, notify=aperto)
    def ritrovata(s): return s.ripreso
    @Property(bool, notify=aperto)
    def tiene(s): return not s.effimero
    @Slot()
    def scarta(s):
        """chiudere senza tenere niente"""
        s.passo = s.salvo = 0; s.storia = s.storia[:1]
        if s.storia: s.pag, s.mod = s.storia[0]
        s.bozza(); s.cambiato.emit()

    # ── com'è adesso ──
    @Property(str, notify=cambiato)
    def pagine(s): return json.dumps([{k: p[k] for k in ("id", "s", "n", "g", "w", "h")} for p in s.pag])          # testo e non elenco: il QML rileggerebbe l'elenco intero a ogni sguardo
    @Property(bool, notify=cambiato)
    def sporco(s): return s.passo != s.salvo
    @Property(bool, notify=cambiato)
    def puoAnnulla(s): return s.passo > 0
    @Property(bool, notify=cambiato)
    def puoRipeti(s): return s.passo < len(s.storia) - 1
    @Property(int, notify=cambiato)
    def coperte(s): return sum(any(x["k"] == "nascondi" for x in p["segni"]) for p in s.pag)
    @Slot(int, result="QVariantList")
    def segni(s, i): return s.pag[i]["segni"] if 0 <= i < len(s.pag) else []
    @Slot(result="QVariantList")
    def tuttiSegni(s): return [{"p": i, "id": x["id"], "k": x["k"], "c": x.get("c", ""), "t": x.get("t", "")[:160]} for i, p in enumerate(s.pag) for x in p["segni"]][:3000]
    @Slot(int, result="QVariantList")
    def campi(s, i):
        if not 0 <= i < len(s.pag): return []
        p = s.pag[i]; return [{**c, "v": s.mod.get(f"{p['s']}|{c['nome']}", c["v"])} for c in s.sorg[p["s"]]["campi"].get(p["n"], [])]
    @Slot(int, result="QVariantList")
    def link(s, i):
        """[riquadro, indirizzo, pagina di adesso o -1, altezza]"""
        if not 0 <= i < len(s.pag): return []
        p = s.pag[i]; return [[r, u, s.dov_e(p["s"], n) if not u else -1, y] for r, u, n, y in s.sorg[p["s"]]["link"].get(p["n"], [])]
    @Slot(int, int, result=int)
    def dov_e(s, so, n): return next((i for i, p in enumerate(s.pag) if p["s"] == so and p["n"] == n), -1)

    def segna(s, pag=None, mod=None):
        if not s.info.get("modifica"): return
        s.pag = s.pag if pag is None else pag; s.mod = s.mod if mod is None else mod
        if s.salvo > s.passo: s.salvo = -1
        s.storia = s.storia[:s.passo + 1] + [(s.pag, s.mod)]; s.passo += 1
        if len(s.storia) > 200: s.storia.pop(1); s.passo -= 1; s.salvo = s.salvo - 1 if s.salvo > 1 else s.salvo if s.salvo == 0 else -1
        s.tb.start(); s.cambiato.emit()
    def vai(s, d):
        if 0 <= s.passo + d < len(s.storia): s.passo += d; s.pag, s.mod = s.storia[s.passo]; s.tb.start(); s.cambiato.emit()
    @Slot()
    def annulla(s): s.vai(-1)
    @Slot()
    def ripeti(s): s.vai(1)

    # ── pagine ──
    @Slot("QVariantList", int)
    def gira(s, ii, g): q = {int(i) for i in ii}; s.segna([{**p, "g": (p["g"] + g) % 360} if i in q else p for i, p in enumerate(s.pag)])
    @Slot("QVariantList", result=bool)
    def togli(s, ii):
        q = {int(i) for i in ii}; r = [p for i, p in enumerate(s.pag) if i not in q]
        if not r or len(r) == len(s.pag): return False
        s.segna(r); return True
    @Slot("QVariantList", int, result=int)
    def sposta(s, ii, dove):
        """le pagine scelte finiscono prima di quella che adesso è al posto «dove»; → dove sono arrivate"""
        q = sorted({int(i) for i in ii if 0 <= int(i) < len(s.pag)}); dove = max(0, min(len(s.pag), dove)); su = sum(i < dove for i in q); m = [s.pag[i] for i in q]; r = [p for i, p in enumerate(s.pag) if i not in set(q)]; a = dove - su; r[a:a] = m
        if [p["id"] for p in r] != [p["id"] for p in s.pag]: s.segna(r)
        return a

    @Slot("QVariantList", int)
    def aggiungi(s, ff, dove):
        """altri PDF e immagini: si copiano nella cartella di lavoro, così la bozza regge anche se li spostano"""
        if s._lavora or not s.info.get("modifica"): return
        s.occupa(T("Aggiungo…")); g = s.gen; cart = s.cart; ff = [QUrl(str(f)).toLocalFile() if str(f).startswith("file:") else str(f) for f in ff][:200]
        def go():
            nuovi, male = [], []
            for f in ff:
                q = os.path.join(cart, secrets.token_hex(6) + ".pdf"); n = os.path.basename(f)
                try:
                    if os.path.getsize(f) > TROPPO: male.append(f"{n}: {PERCHE['grande']}"); continue
                    if f.lower().endswith(FOTO): r = s.bot.chiedi("foto", 60, file=f, esci=q); r.update(campi=[], link=[])
                    else:
                        shutil.copyfile(f, q); os.chmod(q, 0o600); r = s.bot.chiedi("apri", 60, file=q)
                        if r["ok"] and (r["cifrato"] or not r["modifica"]): r = {"ok": False, "perche": "password"}
                except OSError: r = {"ok": False, "perche": "disco"}
                if r["ok"]: nuovi.append(s.sorgente(q, r) | {"mis": r["pagine"]})
                else:
                    male.append(f"{n}: " + (T("è protetto. Aprilo da solo e togli la password, poi aggiungilo.") if r["perche"] == "password" else PERCHE.get(r["perche"], PERCHE["rotto"])))
                    try: os.unlink(q)
                    except OSError: pass
            def ora():
                if g is not s.gen: return
                s.occupa(""); pp = []
                for x in nuovi: m = x.pop("mis"); k = len(s.sorg); s.sorg.append(x); pp += [{"id": f"{k}.{i}", "s": k, "n": i, "g": 0, "w": w, "h": h, "segni": []} for i, (w, h) in enumerate(m)]
                if pp: a = max(0, min(len(s.pag), dove)); s.segna(s.pag[:a] + pp + s.pag[a:]); s.aggiunte.emit(a, len(pp))
                if male: s.errore.emit(T("Non ho aggiunto tutto"), "\n".join(male[:6]))
            s._poi.emit(ora)
        threading.Thread(target=go, daemon=True).start()

    # ── segni e moduli ──
    def con(s, i, f): return [{**p, "segni": f(p["segni"])} if j == i else p for j, p in enumerate(s.pag)]
    @Slot(int, "QVariantMap", result=str)
    def aggiungiSegno(s, i, m):
        if not 0 <= i < len(s.pag) or not s.info.get("modifica"): return ""
        m = {**m, "id": secrets.token_hex(5)}; s.segna(s.con(i, lambda v: v + [m])); return m["id"]
    @Slot(int, str, "QVariantMap")
    def cambiaSegno(s, i, d, m): s.segna(s.con(i, lambda v: [{**x, **m} if x["id"] == d else x for x in v]))
    @Slot(int, str)
    def togliSegno(s, i, d):
        if any(x["id"] == d for x in s.segni(i)): s.segna(s.con(i, lambda v: [x for x in v if x["id"] != d]))
    @Slot("QVariantList", str, str)
    def segnaTrovati(s, tt, k, c):
        """tutti i risultati della ricerca in un colpo: evidenziati, o da nascondere"""
        per = {}
        for t in tt: per.setdefault(t["id"], []).extend(t["rr"])
        def f(p):
            r = per.get(p["id"])
            if not r: return p
            return {**p, "segni": p["segni"] + ([{"id": secrets.token_hex(5), "k": k, "x": x, "y": y, "w": w, "h": h} for x, y, w, h in r] if k == "nascondi" else [{"id": secrets.token_hex(5), "k": k, "c": c, "rr": r}])}
        if per: s.segna([f(p) for p in s.pag])
    @Slot(int, str, str)
    def compila(s, i, nome, v):
        k = f"{s.pag[i]['s']}|{nome}"; c = next((c for c in s.campi(i) if c["nome"] == nome), None)
        if c and c["v"] != v: s.segna(mod={**s.mod, k: v})

    # ── firma: un disegno o una foto, mai una firma digitale ──
    @Slot("QVariantList", float, float, result=str)
    def firmaDisegnata(s, tratti, w, h):
        k = 1400 / max(w, 1); i = QImage(1400, max(1, round(h * k)), QImage.Format.Format_ARGB32); i.fill(0); p = QPainter(i); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(QPen(QColor("#12245E"), 3.4 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        for t in tratti:
            t = [QPointF(a[0] * k, a[1] * k) for a in t]
            if not t: continue
            if len(t) < 3: p.drawPolyline(t if len(t) > 1 else t * 2); continue
            c = QPainterPath(t[0])
            for a, b in zip(t[1:], t[2:]): c.quadTo(a, (a + b) / 2)
            c.lineTo(t[-1]); p.drawPath(c)
        p.end(); return s.posa(i)
    @Slot(str, result=str)
    def firmaDaFoto(s, f):
        """una firma fotografata su un foglio: il bianco diventa trasparente"""
        r = QImageReader(QUrl(f).toLocalFile() if f.startswith("file:") else f); r.setAutoTransform(True); i = r.read()
        if i.isNull(): return ""
        i = i.scaled(1600, 1600, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation) if max(i.width(), i.height()) > 1600 else i
        i = i.convertToFormat(QImage.Format.Format_ARGB32)
        if not (i.hasAlphaChannel() and i.pixelColor(0, 0).alpha() < 20):
            g = i.convertToFormat(QImage.Format.Format_Grayscale8); b = bytes(g.constBits()); chiaro = sorted(b[::max(1, len(b) // 4000)])[-max(1, min(len(b), 4000) // 4)]; tab = bytes(max(0, min(255, int((chiaro * .86 - v) * 255 / max(1, chiaro * .5)))) for v in range(256))
            i.setAlphaChannel(QImage(b.translate(tab), g.width(), g.height(), g.bytesPerLine(), QImage.Format.Format_Grayscale8).copy())
        return s.posa(i)
    def posa(s, i):
        """toglie il vuoto intorno e mette da parte → il nome del file"""
        a = i.convertToFormat(QImage.Format.Format_Alpha8); w, h, l = a.width(), a.height(), a.bytesPerLine(); b = bytes(a.constBits()); righe = [y for y in range(h) if max(b[y * l:y * l + w]) > 40]
        if not righe: return ""
        col = [x for x in range(w) if max(b[x::l]) > 40]; x0, x1, y0, y1 = max(0, col[0] - 6), min(w, col[-1] + 7), max(0, righe[0] - 6), min(h, righe[-1] + 7); n = f"firma-{secrets.token_hex(6)}.png"; i.copy(x0, y0, x1 - x0, y1 - y0).save(os.path.join(s.cart, n)); os.chmod(os.path.join(s.cart, n), 0o600); return n
    @Slot(str, result=str)
    def figura(s, n): return QUrl.fromLocalFile(os.path.join(s.cart, os.path.basename(n))).toString()
    @Slot(str, result=float)
    def forma(s, n): z = QImageReader(os.path.join(s.cart, os.path.basename(n))).size(); return z.height() / z.width() if z.width() > 0 else .4
    @Slot(str)
    def ricordaFirma(s, n):
        try: privata(FIRME); shutil.copyfile(os.path.join(s.cart, os.path.basename(n)), q := os.path.join(FIRME, os.path.basename(n))); os.chmod(q, 0o600)
        except OSError: pass
    @Slot(result="QVariantList")
    def firme(s): return [{"nome": n, "url": QUrl.fromLocalFile(os.path.join(FIRME, n)).toString()} for n in sorted(os.listdir(FIRME)) if n.endswith(".png")] if os.path.isdir(FIRME) else []
    @Slot(str, result=str)
    def usaFirma(s, n):
        try: shutil.copyfile(os.path.join(FIRME, os.path.basename(n)), os.path.join(s.cart, os.path.basename(n))); return os.path.basename(n)
        except OSError: return ""
    @Slot(str)
    def dimenticaFirma(s, n):
        try: os.unlink(os.path.join(FIRME, os.path.basename(n)))
        except OSError: pass

    # ── disegnare le pagine: solo quelle che servono, nell'ordine in cui servono ──
    @Slot("QVariantList")
    def chiedi(s, kk):
        kk = [str(k) for k in kk]; s.disegni.vivi = frozenset(kk)
        with s.coda:
            s.voglio = [k for k in kk if k not in s.rotte and not s.disegni.ce(k)]
            for k, p in s.incorso.items():
                if k not in s.disegni.vivi and p: p.kill()
            s.coda.notify_all()
    @Slot(str, result=bool)
    def ce(s, k): return s.disegni.ce(k)
    @Slot(str, result=bool)
    def rotta(s, k): return k in s.rotte
    def disegna(s):
        while True:
            with s.coda:
                while not s.fine and not (k := next((k for k in s.voglio if k not in s.incorso), None)): s.coda.wait()
                if s.fine: return
                s.incorso[k] = None; g = s.gen; m = [int(float(x)) for x in k.split(".")]; f = s.sorg[m[0]]["via"] if m[0] < len(s.sorg) else ""
            i = QImage(); morto = False
            try:
                p = subprocess.Popen([*LIMITI, "pdftoppm", "-q", "-cropbox", "-f", str(m[1] + 1), "-l", str(m[1] + 1), "-scale-to-x", str(m[2]), "-scale-to-y", str(m[3]), *(["-x", str(m[4]), "-y", str(m[5]), "-W", str(m[6]), "-H", str(m[7])] if len(m) == 8 else []), f], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                with s.coda: s.incorso[k] = p
                try: b = p.communicate(timeout=25)[0]
                except subprocess.TimeoutExpired: p.kill(); b = p.communicate()[0][:0]
                morto = p.returncode == -9 and k not in s.disegni.vivi
                if b: i = QImage.fromData(b, "PPM")
            except (OSError, ValueError, IndexError): pass
            with s.coda:
                s.incorso.pop(k, None); s.voglio = [x for x in s.voglio if x != k]
                if g is not s.gen or morto: continue
                if i.isNull(): s.rotte.add(k)
                else: s.disegni.metti(k, i)
            s.visto.emit(k, not i.isNull())

    # ── il testo ──
    def leggi_testo(s, so, n, m=1):
        """legge le parole di m pagine di fila e le tiene"""
        via = s.sorg[so]["via"]; g = s.gen
        try: x = subprocess.run([*LIMITI, "pdftotext", "-q", "-bbox-layout", "-cropbox", "-f", str(n + 1), "-l", str(n + m), via, "-"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.TimeoutExpired): x = ""
        pp = x.split("<page ")[1:]
        for i in range(m):
            q = Parole(pp[i] if i < len(pp) else "")
            if g is s.gen: s.testi[(so, n + i)] = q
    @Slot(int, result="QVariantList")
    def parole(s, i):
        """le parole di una pagina, come [x, y, l, a, riga]; se non ci sono ancora arrivano un attimo dopo con testoPronto"""
        if not 0 <= i < len(s.pag): return []
        p = s.pag[i]; k = (p["s"], p["n"]); t = s.testi.get(k)
        if t is None:
            def go(): s.leggi_testo(*k); s.testoPronto.emit(*k)
            s.testi[k] = False; threading.Thread(target=go, daemon=True).start()
        return [[*t.r[j * 4:j * 4 + 4], t.l[j]] for j in range(len(t.t))] if t else []
    def frase(s, i, a, b):
        p = s.pag[i]; k = (p["s"], p["n"]); t = s.testi.get(k)
        if not t: s.leggi_testo(*k); t = s.testi.get(k)
        r = []; riga = None
        for j in range(max(0, a), min(len(t.t), b + 1) if b >= 0 else len(t.t)): r += [("" if riga is None else " " if t.l[j] == riga else "\n") + t.t[j]]; riga = t.l[j]
        return unicodedata.normalize("NFC", "".join(r)).replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ﬀ", "ff")
    @Slot(int, int, int, int)
    def copia(s, p0, a, p1, b):
        if not s.info.get("copia"): s.errore.emit(T("Il testo non si può copiare"), T("Chi ha fatto questo PDF lo ha vietato. Serve la password del proprietario.")); return
        def go(): t = "\n".join(s.frase(i, a if i == p0 else 0, b if i == p1 else -1) for i in range(p0, min(p1, p0 + 400) + 1)); s._poi.emit(lambda: (QGuiApplication.clipboard().setText(t), s.copiato.emit(len(t.split()))))
        threading.Thread(target=go, daemon=True).start()

    @Slot(str)
    def cerca(s, che):
        """i risultati arrivano a mano a mano: trovatiPronti(elenco, finito, pagine lette)"""
        s.tcerca = io = object(); q = " ".join(piatta(che).split())
        if not q: s.trovatiPronti.emit("[]", True, 0); return
        def go():
            out = []; pp = s.pag; ultimo = time.monotonic(); detti = 0
            for j, p in enumerate(pp):
                if s.tcerca is not io: return
                k = (p["s"], p["n"])
                if not s.testi.get(k):
                    m = 1
                    while m < 25 and j + m < len(pp) and (pp[j + m]["s"], pp[j + m]["n"]) == (k[0], k[1] + m) and not s.testi.get((k[0], k[1] + m)): m += 1
                    s.leggi_testo(*k, m)
                t = s.testi.get(k); a = t.piatto.find(q) if t else -1
                while a >= 0 and len(out) < 5000: out.append({"id": p["id"], "rr": [[round(v, 1) for v in r] for r in t.zone(a, a + len(q))]}); a = t.piatto.find(q, a + len(q))
                if out and (detti == 0 or time.monotonic() - ultimo > 1) and s.tcerca is io: ultimo = time.monotonic(); detti = 1; s.trovatiPronti.emit(json.dumps(out), False, j + 1)
            if s.tcerca is io: s.trovatiPronti.emit(json.dumps(out), True, len(pp))
        threading.Thread(target=go, daemon=True).start()

    # ── salvare ──
    def richiesta(s, pp=None, **k):
        r = {"sorgenti": [x["via"] for x in s.sorg], "pagine": [{"s": p["s"], "n": p["n"], "g": p["g"], "segni": p["segni"]} for p in (pp or s.pag)], "moduli": s.mod, "cartella": s.cart, **k}
        if s.info.get("cifrato") and s.pw and "cifra" not in k: r["chiave"] = s.pw; r["sorgenti"][0] = f"/proc/{os.getpid()}/fd/{s.fd}"
        return r
    @Slot(str, result=str)
    def proponi(s, coda):
        """un nome libero accanto all'originale, o nei Documenti se lì non si può scrivere"""
        d, n = os.path.split(s.file); b, _ = os.path.splitext(n)
        if not os.access(d, os.W_OK): d = os.path.join(HOME, "Documenti"); d = d if os.path.isdir(d) else HOME
        return libero(os.path.join(d, f"{b}{coda}.pdf"))
    @Slot(result=bool)
    def cambiatoFuori(s): return s.impronta(s.file) != s.nf
    @Slot(result=bool)
    def sostituibile(s): return os.path.isfile(s.file) and os.access(s.file, os.W_OK) and os.access(os.path.dirname(s.file), os.W_OK)

    @Slot(str, "QVariantMap")
    def salva(s, dove, come):
        """come: {leggero: poco|medio|tanto, password: "…" (vuota = toglila)}"""
        if s._lavora or s._stato != "pronto": return
        dove = QUrl(dove).toLocalFile() if dove.startswith("file:") else dove; dove = dove if dove.lower().endswith(".pdf") else dove + ".pdf"; k = {}
        if "leggero" in come: k["leggero"] = come["leggero"]
        nuova = come.get("password")
        if nuova is not None: k["cifra"] = {"padrone": nuova, "apre": nuova} if nuova else None
        s.occupa(T("Salvo…")); g = s.gen; prima = s.nf[0]; vero = os.path.realpath(dove); tmp = os.path.join(os.path.dirname(vero), f".{os.path.basename(vero)}.orbita-{os.getpid()}")
        def go():
            r = s.bot.chiedi("componi", 600, **s.richiesta(esci=tmp, **k))
            if r["ok"]:
                try:
                    with open(tmp, "rb") as f: os.fsync(f.fileno())
                    if os.path.exists(vero): shutil.copymode(vero, tmp)
                    os.replace(tmp, vero)
                except OSError: r = {"ok": False, "perche": "disco"}
            if not r["ok"]:
                try: os.unlink(tmp)
                except OSError: pass
            def ora():
                if g is not s.gen: return
                s.occupa("")
                if not r["ok"]: s.errore.emit(T("Non ho salvato"), PERCHE.get(r["perche"], PERCHE["rotto"])); return
                s.salvo = s.passo; s.cambiato.emit(); s.salvato.emit(dove, {**r, "prima": prima, "password": nuova if nuova is not None else s.pw})
            s._poi.emit(ora)
        threading.Thread(target=go, daemon=True).start()

    def altrove(s, lavori, dico, poi):
        """più file in una volta: [(pagine, dove)]"""
        if s._lavora: return
        s.occupa(dico); g = s.gen
        def go():
            r = {"ok": True}; fatti = []
            for pp, f in lavori:
                r = s.bot.chiedi("componi", 300, **s.richiesta(pp, esci=f, solo=True))
                if not r["ok"]: break
                fatti.append(f)
            def ora():
                if g is not s.gen: return
                s.occupa("")
                if r["ok"]: poi(fatti)
                else: s.errore.emit(T("Non ho finito"), PERCHE.get(r["perche"], PERCHE["rotto"]))
            s._poi.emit(ora)
        threading.Thread(target=go, daemon=True).start()
    @Slot("QVariantList")
    def estrai(s, ii):
        q = sorted(int(i) for i in ii); n = str(q[0] + 1) if len(q) == 1 else f"{q[0] + 1}-{q[-1] + 1}" if q[-1] - q[0] == len(q) - 1 else T("scelte"); f = s.proponi(" – " + (T("pagina %1", n) if len(q) == 1 else T("pagine %1", n)))
        s.altrove([([s.pag[i] for i in q], f)], T("Estraggo…"), lambda ff: s.fatto.emit("estratto", ff[0]))
    @Slot(int)
    def dividi(s, ogni):
        ogni = max(1, ogni, -(-len(s.pag) // 500)); b = os.path.splitext(os.path.basename(s.file))[0]; d = s.proponi(" – " + T("diviso"))[:-4]; k = 1; base = d
        while os.path.exists(d): k += 1; d = f"{base} ({k})"
        try: os.mkdir(d)
        except OSError: s.errore.emit(T("Non ho finito"), PERCHE["disco"]); return
        parti = [s.pag[i:i + ogni] for i in range(0, len(s.pag), ogni)]; z = len(str(len(parti))); s.altrove([(p, os.path.join(d, f"{b} {str(i + 1).zfill(z)}.pdf")) for i, p in enumerate(parti)], T("Divido…"), lambda ff: s.fatto.emit("diviso", d))
    @Slot()
    def stampa(s):
        if not s.sporco and not s.info.get("cifrato"): s.lancia("orbita-stampa", s.file); return
        d = privata(os.path.join(os.environ.get("XDG_RUNTIME_DIR") or CORTO, "orbita-stampa")); f = libero(os.path.join(d, os.path.basename(s.file))); k = {"cifra": None} if s.info.get("cifrato") else {}
        if s._lavora: return
        s.occupa(T("Preparo la stampa…"))
        def go(): r = s.bot.chiedi("componi", 300, **s.richiesta(esci=f, **k)); s._poi.emit(lambda: (s.occupa(""), s.lancia("orbita-stampa", f) if r["ok"] else s.errore.emit(T("Non riesco a stampare"), PERCHE.get(r["perche"], PERCHE["rotto"]))))
        threading.Thread(target=go, daemon=True).start()
    def lancia(s, *c):
        try: subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError: s.errore.emit(T("Non riesco ad aprirlo"), "")
    @Slot(str)
    def apriFuori(s, u):
        """un indirizzo, dopo che la persona lo ha letto e ha detto sì: solo pagine web e posta"""
        if re.match(r"(https?://|mailto:)[^\s\x00-\x1f]+$", u, re.I): s.lancia("gio", "open", u)
    @Slot(str)
    def mostra(s, f): s.lancia("orbita-file", f if os.path.isdir(f) else os.path.dirname(f))
