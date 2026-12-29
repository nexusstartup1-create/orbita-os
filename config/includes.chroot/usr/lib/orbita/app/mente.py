"""Mente, le pagine collegate: quello che il QML da solo non può fare (i file li conosce pagine.py)."""
import importlib.util, json, os, re, shutil, subprocess, sys, threading, time

from PySide6.QtCore import QFileSystemWatcher, QObject, Property, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QFont, QGuiApplication, QSyntaxHighlighter, QTextCharFormat
import shiboken6

QUI = os.path.dirname(os.path.abspath(__file__)); CONF = os.path.expanduser("~/.config/orbita")
def _porta(nome, strada):
    s = importlib.util.spec_from_file_location(nome, strada); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P = _porta("pagine", os.path.join(QUI, "pagine.py"))
LEGGE = os.path.join(CONF, "astro-legge-mente"); RICORDI = os.path.expanduser("~/.local/share/orbita/astro/memoria.db")
IMMAGINI = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg", ".avif")
DENTRO = [("grassetto", re.compile(r"(\*\*)(?=\S)(.+?)(?<=\S)(\*\*)")), ("corsivo", re.compile(r"(?<![\w*])([*_])(?=[^\s*_])([^*\n]+?)(?<=[^\s*_])(\1)(?![\w*])")), ("barrato", re.compile(r"(~~)(?=\S)(.+?)(~~)")),
          ("codice", re.compile(r"(`)([^`\n]+)(`)")), ("legame", re.compile(r"(\[\[)([^\[\]\n]+)(\]\])")), ("sito", re.compile(r"()(https?://[^\s<>\"]+[^\s<>\".,;:!?)\]])()"))]


class Veste(QSyntaxHighlighter):
    """grassetto, corsivo, codice e collegamenti si vedono mentre si scrive; i segni compaiono solo nel blocco dove c'è il cursore"""
    def __init__(s, doc, men): super().__init__(doc); s.men = men; s.vivo = False
    def highlightBlock(s, t):
        n = len(t)
        if not n: return
        f = [QTextCharFormat() for _ in range(n)]; tocco = [False] * n
        for che, r in DENTRO:
            for m in r.finditer(t):
                if any(tocco[m.start():m.end()]) and che != "corsivo": continue
                if che == "corsivo" and any(x and x != "g" for x in tocco[m.start():m.end()]): continue
                for i in range(m.start(2), m.end(2)):
                    q = f[i]; tocco[i] = "g" if che == "grassetto" else "x"
                    if che == "grassetto": q.setFontWeight(QFont.Weight.ExtraBold)
                    elif che == "corsivo": q.setFontItalic(True)
                    elif che == "barrato": q.setFontStrikeOut(True)
                    elif che == "codice": q.setFontFamilies(["JetBrains Mono"]); q.setForeground(QColor(s.men.tinta)); q.setBackground(QColor(s.men.velo))
                    else: q.setForeground(QColor(s.men.tinta)); q.setFontWeight(QFont.Weight.Bold); q.setFontUnderline(che == "sito")
                for g in (1, 3):
                    for i in range(m.start(g), m.end(g)):
                        tocco[i] = tocco[i] or "g"; q = f[i]
                        if s.vivo: q.setForeground(QColor(s.men.lieve)); q.setFontWeight(QFont.Weight.Normal)
                        else: q.setForeground(QColor(0, 0, 0, 0)); q.setProperty(QTextCharFormat.Property.FontPixelSize, 1)
        i = 0
        while i < n:
            j = i
            while j < n and f[j] == f[i]: j += 1
            if not f[i].isEmpty(): s.setFormat(i, j - i, f[i])
            i = j


class Mente(QObject):
    cambiate = Signal()
    progettiLetti = Signal()                         # la lista dei progetti è cambiata: il Cervello la rilegge
    risposto = Signal(str, "QVariantList", str)      # chi l'ha chiesto, blocchi scritti da Astro, oppure cosa non va
    _poi = Signal(object)

    def __init__(s):
        super().__init__(); s.sys = None; s.tinta, s.lieve, s.velo = "#1F6BF0", "#9AA6B8", "#EEF3FA"; s._poi.connect(lambda f: f()); s.vesti_ = {}; s.scritti = {}; s.aperta = ""
        s.casa = None; s.occhio = QFileSystemWatcher(s); s.calma = QTimer(s, singleShot=True, interval=350); s.calma.timeout.connect(s.cambiate); s.occhio.directoryChanged.connect(lambda _: s.calma.start()); s.occhio.fileChanged.connect(lambda _: s.calma.start())

    def _casa(s):
        if not s.casa:
            sp = sys.modules.get("__main__"); xdg = getattr(sp, "xdg", None)
            s.casa = P.Casa(os.path.join(xdg("DOCUMENTS", "Documenti") if xdg else os.path.expanduser("~/Documenti"), "Mente"))
        return s.casa

    def _salva(s, p, testo):
        if not (s.sys.save(p, testo) if s.sys and os.path.isdir(os.path.dirname(p)) else s._casa().scrivi(p, testo) is None): raise OSError(p)

    # ── pagine ──
    @Slot(result=bool)
    def nuova_casa(s):
        """vero la prima volta: la cartella non c'è ancora"""
        return not os.path.isdir(s._casa().d)

    @Slot("QVariantList")
    def prepara(s, pagine):
        """le pagine di benvenuto: [[titolo, icona, colore, padre (titolo), testo markdown], …]"""
        c = s._casa(); os.makedirs(c.d, exist_ok=True); fatte = {}
        for t, icona, colore, padre, testo in pagine: fatte[t] = c.crea(t, fatte.get(padre, ""), icona, colore, P.leggi_blocchi(testo))
        s._guarda()

    def _guarda(s):
        d = s._casa().d
        if os.path.isdir(d) and d not in s.occhio.directories(): s.occhio.addPath(d)
        if s.aperta and os.path.isfile(s.aperta) and s.occhio.files() != [s.aperta]:      # la pagina aperta: chi la cambia senza sostituirla non muove la cartella
            if s.occhio.files(): s.occhio.removePaths(s.occhio.files())
            s.occhio.addPath(s.aperta)

    @Slot(result="QVariantList")
    def elenco(s): s._guarda(); return [{k: v for k, v in p.items() if k not in ("testo", "legami", "punti", "file")} for p in s._casa().elenco()]

    @Slot(str, result="QVariantMap")
    def apri(s, i):
        try: r = s._casa().apri(i)
        except OSError: r = None
        if not r: return {}
        p, d, bb, testo = r; tit = p["titolo"].lower(); s.scritti[i] = testo; s.aperta = p["path"]; s._guarda()
        return {**{k: v for k, v in p.items() if k not in ("testo", "punti")}, "blocchi": bb or [P.blocco()], "scrive": os.access(p["path"], os.W_OK),
                "arrivi": [{"id": q["id"], "titolo": q["titolo"], "icona": q["icona"]} for q in s._casa().elenco() if q["id"] != i and any(x.strip().lower() == tit for x in q["legami"])],
                "simili": [{"id": q["id"], "titolo": q["titolo"], "icona": q["icona"]} for q in s._casa().simili(i)]}

    @Slot(str, "QVariantList", result=str)
    def salva(s, i, blocchi):
        """→ "" se è andata, "cambiata" se nel frattempo il file l'ha toccato qualcun altro (la copia dell'altro resta fra le versioni)"""
        try:
            p, d, bb, sul_disco = s._casa().apri(i); d.setdefault("titolo", p["titolo"]); d["id"] = i; nuovo = P.scrivi(d, blocchi)
            if nuovo == sul_disco: s.scritti[i] = nuovo; return ""
            altri = i in s.scritti and s.scritti[i] != sul_disco and P.leggi(s.scritti[i])[1] != bb
            if altri and s.sys: s.sys.versione_subito(p["path"])
            s._salva(p["path"], nuovo); s.scritti[i] = nuovo; s._guarda(); return "cambiata" if altri else ""
        except (OSError, TypeError): return "Non riesco a salvare: il disco è pieno o il file è protetto."

    @Slot(str, result=bool)
    def altrove(s, i):
        """il file è cambiato fuori da questa finestra?"""
        try: r = s._casa().apri(i); return bool(r) and i in s.scritti and P.leggi(s.scritti[i])[1] != r[2]
        except OSError: return False

    @Slot(str, str, "QVariantList", str, str, result=str)
    def crea(s, titolo, padre, blocchi, icona, colore):
        try: os.makedirs(s._casa().d, exist_ok=True); return s._casa().crea(titolo, padre, icona or "f-scritto", colore or "blu", blocchi)
        except OSError: return ""

    @Slot(str, str, result=str)
    def rinomina(s, i, titolo):
        try: t, a, b = s._casa().rinomina(i, titolo, s._salva)
        except (OSError, TypeError): return ""
        if a != b and s.sys:
            x, y = s.sys._vdir(a), s.sys._vdir(b)
            if os.path.isdir(x) and not os.path.exists(y): os.rename(x, y)      # le versioni di prima seguono il nome nuovo
        r = s._casa().apri(i); s.scritti[i] = r[3] if r else ""; return t

    @Slot(str, "QVariantMap")
    def cambia(s, i, voci):
        try: s._casa().cambia(i, s._salva, **{k: v for k, v in voci.items() if k in ("icona", "colore", "preferita", "padre")}); r = s._casa().apri(i); s.scritti[i] = r[3]
        except (OSError, TypeError): pass
        s.calma.start()

    @Slot(str, str, int)
    def sposta(s, i, padre, posto):
        """mette la pagina dentro un'altra ("" = in cima), al posto dato fra le sorelle"""
        c = s._casa()
        if padre and padre in [p["id"] for p in c.sotto(i)]: return
        L = [p for p in c.elenco() if p["padre"] == padre and p["id"] != i]; posto = len(L) if posto < 0 else min(posto, len(L)); ids = [p["id"] for p in L]; ids.insert(posto, i); ora = {p["id"]: p for p in c.elenco()}
        try:
            for k, x in enumerate(ids):
                if ora[x]["ordine"] != k + 1 or x == i and ora[x]["padre"] != padre: c.cambia(x, s._salva, ordine=k + 1, **({"padre": padre} if x == i else {}))
            r = c.apri(i); s.scritti[i] = r[3]
        except (OSError, TypeError): pass
        s.cambiate.emit()

    @Slot(str, result=str)
    def duplica(s, i):
        try: p, d, bb, _ = s._casa().apri(i); return s._casa().crea(p["titolo"], p["padre"], p["icona"], p["colore"], bb)
        except (OSError, TypeError): return ""

    @Slot(str, result="QVariantList")
    def butta(s, i):
        """nel cestino, con le pagine dentro → [[strada, testo], …] per rimetterle"""
        via = []
        try:
            for p in s._casa().sotto(i):
                with open(p["path"], encoding="utf-8") as f: via.append([p["path"], f.read()])
        except OSError: return []
        s.sys.trash([p for p, _ in via]); s.calma.start(); return [x for x in via if not os.path.exists(x[0])]

    @Slot("QVariantList")
    def rimetti(s, via):
        for p, testo in via:
            if not os.path.exists(p): s._casa().scrivi(p, testo)
        s.cambiate.emit()

    @Slot(str, result="QVariantList")
    def cerca(s, w): return [{"id": p["id"], "titolo": p["titolo"], "icona": p["icona"], "padre": "", "riga": next((x.strip()[:110] for x in p["testo"].split("\n") if any(y in x.lower() for y in w.lower().split())), "")} for p in s._casa().cerca(w, 40)]

    @Slot(str, result=str)
    def per_titolo(s, t): p = s._casa().per_titolo(t); return p["id"] if p else ""

    @Slot(str, result="QVariantList")
    def leggi(s, testo): return P.leggi_blocchi(testo)

    @Slot("QVariantList", result=str)
    def markdown(s, bb): return P.scrivi_blocchi(bb)

    @Slot(str, result="QVariantList")
    def leggi_pagina(s, testo): return P.leggi(testo)[1] or [P.blocco()]

    # ── immagini ──
    @Slot(str, result=str)
    def immagine(s, f):
        """copia l'immagine accanto alle pagine: la cartella resta tutta insieme"""
        f = s.sys.path(f); d = os.path.join(s._casa().d, "Immagini")
        if not f.lower().endswith(IMMAGINI) or not os.path.isfile(f): return ""
        try:
            os.makedirs(d, exist_ok=True); b, e = os.path.splitext(re.sub(r"[<>\n]", "", os.path.basename(f))); q, k = os.path.join(d, b + e), 2
            while os.path.exists(q): q = os.path.join(d, f"{b} ({k}){e}"); k += 1
            shutil.copyfile(f, q); return "Immagini/" + os.path.basename(q)
        except OSError: return ""

    @Slot(result=str)
    def immagine_appunti(s):
        """l'immagine copiata, se c'è: diventa un file accanto alle pagine"""
        i = QGuiApplication.clipboard().image()
        if i.isNull(): return ""
        d = os.path.join(s._casa().d, "Immagini"); os.makedirs(d, exist_ok=True); n = time.strftime("Incollata %Y-%m-%d %H.%M.%S.png"); return "Immagini/" + n if i.save(os.path.join(d, n)) else ""

    @Slot(str, result=str)
    def url(s, dati):
        if re.match(r"https?:", dati): return ""      # niente si scarica da internet senza chiederlo
        p = os.path.normpath(os.path.join(s._casa().d, dati)); return s.sys.url(p) if dati and os.path.isfile(p) else ""

    @Slot(str)
    def sito(s, u):
        if re.match(r"https?://", u): subprocess.Popen(["gio", "open", u], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # ── testo che si veste ──
    @Slot("QVariant")
    def vesti(s, doc):
        d = doc.textDocument(); k = shiboken6.getCppPointer(d)[0]; s.vesti_[k] = Veste(d, s); d.destroyed.connect(lambda *_: s.vesti_.pop(k, None))

    @Slot("QVariant", bool)
    def vivo(s, doc, v):
        h = s.vesti_.get(shiboken6.getCppPointer(doc.textDocument())[0])
        if h and h.vivo != v: h.vivo = v; h.rehighlight()

    @Slot(str, str, str)
    def colori(s, tinta, lieve, velo):
        if (tinta, lieve, velo) != (s.tinta, s.lieve, s.velo):
            s.tinta, s.lieve, s.velo = tinta, lieve, velo
            for h in list(s.vesti_.values()): shiboken6.isValid(h) and h.rehighlight()

    # ── il cervello ──
    @Slot(result="QVariantList")
    def stelle(s):
        f = []
        if os.path.exists(RICORDI):
            try: m = _porta("ricordi", os.path.join(QUI, "..", "astro", "ricordi.py")).Memoria(RICORDI); f = m.fatti()[:80]; m.d.close()
            except Exception as x: print("mente:", repr(x), flush=True)      # noqa: senza ricordi il cervello si vede lo stesso
        try: G = s._prog(); pp = s.progetti if s.progetti is not None else G.ricordati(); s.progetti = pp; s._leggi_progetti(G)
        except Exception as x: print("progetti:", repr(x), flush=True); pp = []      # noqa: senza progetti resta tutto il resto
        return P.mappa(s._casa().elenco()[:600], f, pp)

    progetti = None; _pro = None; _cerca = False
    def _prog(s):
        if not s._pro: s._pro = _porta("progetti", os.path.join(QUI, "..", "astro", "progetti.py"))
        return s._pro

    def _leggi_progetti(s, G):
        """in sottofondo: la prima volta può volerci qualche secondo, intanto si vedono quelli dell'altra volta"""
        if s._cerca: return
        s._cerca = True; segni = lambda l: [(p["id"], p["ultimo"], p["ramo"], p["parla"]) for p in l]
        def va():
            try: l = G.leggi()
            except (Exception, SystemExit) as x: print("progetti:", repr(x), flush=True); l = None      # noqa
            def fine():
                s._cerca = False
                if l is not None and segni(l) != segni(s.progetti or []): s.progetti = l; s.progettiLetti.emit()
            try: s._poi.emit(fine)
            except RuntimeError: pass      # finestra già chiusa
        threading.Thread(target=va, daemon=True).start()

    @Slot(str)
    def apri_progetto(s, i):
        p = next((p for p in s.progetti or [] if p["id"] == i), None)
        if p: s._prog().apri(p["cartella"])

    @Slot(str, result=str)
    def pagina_progetto(s, i):
        """la pagina del progetto: se non c'è nasce già collegata"""
        p = next((p for p in s.progetti or [] if p["id"] == i), None)
        if not p: return ""
        q = s._casa().per_titolo(p["nome"])
        if q: return q["id"]
        return s.crea(p["nome"], "", [P.blocco("testo", p["parla"])] if p["parla"] else [], "razzo", "blu")

    @Slot(str, result="QVariantList")
    def scorda(s, i):
        """toglie un ricordo di Astro → la riga, per rimetterla con riporta()"""
        try: m = _porta("ricordi", os.path.join(QUI, "..", "astro", "ricordi.py")).Memoria(RICORDI); r = m.togli(int(i.lstrip("r"))); m.d.close(); return r or []
        except Exception as x: print("mente:", repr(x), flush=True); return []      # noqa

    @Slot("QVariantList")
    def riporta(s, r):
        try: m = _porta("ricordi", os.path.join(QUI, "..", "astro", "ricordi.py")).Memoria(RICORDI); m.rimetti([int(r[0]), r[1], r[2], int(r[3])]); m.d.close()
        except Exception as x: print("mente:", repr(x), flush=True)      # noqa

    # ── Astro ──
    legge = Property(bool, lambda s: os.path.exists(LEGGE), notify=cambiate)

    @Slot(bool)
    def lascia_leggere(s, v):
        try:
            if v: os.makedirs(CONF, exist_ok=True); open(LEGGE, "w").close()
            elif os.path.exists(LEGGE): os.unlink(LEGGE)
        except OSError: pass
        s.cambiate.emit()

    @Slot(str, str, str, str)
    def chiedi(s, chi, cosa, titolo, testo):
        """Astro scrive per la pagina: cosa vuole la persona, e il testo che c'è adesso"""
        def va():
            try: r = subprocess.run(["orbita-astro", "scrivi-pagina"], input=json.dumps({"cosa": cosa, "titolo": titolo, "testo": testo[-6000:]}), capture_output=True, text=True, timeout=240); x = json.loads(r.stdout.strip().split("\n")[-1])
            except (OSError, ValueError, subprocess.TimeoutExpired, IndexError): x = {"errore": "Astro non risponde: riprova."}
            bb = P.leggi_blocchi(str(x.get("testo") or "")); e = "" if bb else str(x.get("errore") or "Astro non risponde: riprova."); s._poi.emit(lambda: s.risposto.emit(chi, bb, e))
        threading.Thread(target=va, daemon=True).start()
