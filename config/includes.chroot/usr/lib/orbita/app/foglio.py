"""Il foglio di Ritocca: la foto con i suoi livelli, i passi fatti, la bozza che non si perde.
Disegna ritocca_motore.py (lo stesso per l'anteprima e per la foto esportata), dipinge ritocca_tratto.py; qui c'è quello che la persona fa."""
import hashlib, importlib.util, json, math, os, queue, re, shutil, sys, threading, time, zipfile
os.environ.setdefault("QSG_RENDER_LOOP", "basic")          # disegna Python: con il disegno in un filo a parte i due possono aspettarsi a vicenda per sempre

from PySide6.QtCore import Property, QPointF, QRect, QRectF, QSizeF, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QBrush, QColor, QFont, QGuiApplication, QImage, QPainter, QPainterPath, QPen, QPolygonF, QTransform
from PySide6.QtQml import qmlRegisterType
from PySide6.QtQuick import QQuickPaintedItem
try: from lingua import T
except ImportError: T = lambda k, *a: k


def _porta(n):
    s = importlib.util.spec_from_file_location(n, os.path.join(os.path.dirname(os.path.abspath(__file__)), n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
R = _porta("ritocca_motore"); Tratto = _porta("ritocca_tratto").Tratto
BOZZE = os.path.join(os.path.expanduser("~"), ".local/state/orbita/ritocca")     # ritocchi lasciati a metà
PESO = 700_000_000                                          # quanta memoria possono tenere i passi già fatti
SCAMPOLO = 1 << 30                                          # un progetto più grosso di così non si apre
nome_px = R.itertools.count(1)


def salva_pezzo(i, p):
    if i.format() == R.A8: i = QImage(i.constBits(), i.width(), i.height(), i.bytesPerLine(), R.G8).copy()
    t = p + ".tmp"
    if i.save(t, "PNG", 85): os.replace(t, p)


def carica_pezzo(p, masc):
    i = QImage(p, "PNG")
    if i.isNull() or i.width() * i.height() > R.PUNTI_MAX * 1.3: raise ValueError(p)
    if not masc: return i.convertToFormat(R.F)
    i = i.convertToFormat(R.G8); return QImage(i.constBits(), i.width(), i.height(), i.bytesPerLine(), R.A8).copy()


class Foglio(QQuickPaintedItem):
    changed = Signal(); provato = Signal(); dipinto = Signal(); vista = Signal(); avviso = Signal(str); fatto = Signal(str, str); avanza = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent); self._path = ""; self.pezze = {}; self.mo = R.Motore(self.pezze); self.st = None; self._da = None; self._storia = []; self._pos = 0; self._salvato = None; self._res = False; self._prog = ""; self._err = ""
        self._k = 1.0; self._p = [0.0, 0.0]; self._cache = None; self._prima = None; self._now = None; self._conf = -1.0; self._tr = None; self._presa = None; self._suma = False; self._occ = False; self._bordo = None; self._fonte = None; self._nasc = -1; self._lento = 0.0; self._ultima = None; self._mosso = False
        self._coda = queue.Queue(); self._filo = None; self._calma = QTimer(self, singleShot=True, interval=160); self._calma.timeout.connect(self._ferma)          # chi riceve un segnale deve avere @Slot: aggiunto dopo, su un oggetto nato nel QML, fa cadere tutto
        self._esito = None; self._quanto = 0.0; self._poi = QTimer(self, singleShot=True, interval=0); self._poi.timeout.connect(self._detto); self._guarda = QTimer(self, interval=40); self._guarda.timeout.connect(self._a_che_punto)
        self.setOpaquePainting(False); self.widthChanged.connect(self._dirty); self.heightChanged.connect(self._dirty)

    @Slot()
    def _dirty(self): self._cache = None; self.update()

    def _cambiato(self): self.changed.emit(); self.provato.emit()

    # ── aprire ──
    @Slot(str, result=bool)
    def open(self, p):
        self.finisci(); prog = p.lower().endswith(".ritocca"); self._prog = p if prog else ""; self._path = p; self.pezze.clear(); self.mo = R.Motore(self.pezze); self._res = False; self._err = ""; st = None
        try:
            if not os.path.isfile(p): self._err = "rotta"; return False
            st = self._resume()
            if not st:
                if prog: st = self._leggi_progetto(p)
                else:
                    i, self._err = R.leggi(p)
                    if i is None: return False
                    st = self._nuovo(i)
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, zipfile.BadZipFile, RuntimeError, NotImplementedError): self._err = "rotta"; return False
        if not self._res: self._storia = []; self._pos = 0; self._salvato = st
        self.st = st; self._da = None; self._tr = None; self._now = None; self._fonte = None; self._suma = False; self.adatta(); self._cambiato(); return True

    def _nuovo(self, i, liv=()):
        self.pezze["foto"] = R.Pezza(i, da="foto"); return {"W": i.width(), "H": i.height(), "taglio": None, "ang": 0.0, "tauto": False, "att": 1, "sel": None, "livelli": [R.livello("foto", T("Foto"), id=1, px="foto", blocca=True)] + list(liv)}
    errore = Property(str, lambda s: s._err, notify=changed)
    aperta = Property(bool, lambda s: s.st is not None, notify=changed)
    percorso = Property(str, lambda s: s._path, notify=changed)
    progetto = Property(bool, lambda s: bool(s._prog), notify=changed)

    # ── bozza: ogni passo si salva subito, a parte; se si chiude senza salvare la foto, riaprendola è ancora tutto lì ──
    resumed = Property(bool, lambda s: s._res, notify=changed)

    def _id(self): st = os.stat(self._path); return [os.path.realpath(self._path), st.st_size, int(st.st_mtime)]

    def _draft(self): return os.path.join(BOZZE, hashlib.sha256(os.path.realpath(self._path).encode()).hexdigest()[:20])

    def _resume(self):
        b = self._draft(); st = None
        try:
            for n in os.listdir(BOZZE):          # dopo tre mesi non servono più
                if os.path.getmtime(q := os.path.join(BOZZE, n)) < time.time() - 90 * 86400: shutil.rmtree(q, True) if os.path.isdir(q) else os.remove(q)
        except OSError: pass
        try:
            with open(b + "/stato.json", encoding="utf-8") as f: d = json.load(f)
            if d["foto"] == self._id(): st = self._da_disco(d, b); passi = [R.pulito(x, self.pezze) for x in d.get("passi", [])]; self._res = True
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError): st = None; self.pezze.clear()
        if st is None and not self._prog:
            try:                                 # le bozze di prima della 0.9.59: solo segni
                with open(b + ".json", encoding="utf-8") as f: d = json.load(f)
                if d["foto"] == self._id() and (v := R.segni_puliti(d["segni"])) and (i := R.leggi(self._path)[0]) is not None:
                    st = self._nuovo(i); passi = []; self._res = True
                    for m in v: passi.append(st); st = self._con_segno(st, m) or st
            except (OSError, ValueError, KeyError, TypeError, IndexError): st = None
        if st is None: self._res = False; return None
        n = passi + [st]; self._storia = [{"nome": T("Ritocco di prima"), "prima": a, "dopo": z, "toppe": []} for a, z in zip(n, n[1:])]; self._pos = len(self._storia); self._salvato = None; return st

    def _da_disco(self, d, b):
        """le pezze e lo stato da una cartella (bozza o progetto aperto)"""
        for n, v in list(d["pezze"].items())[:2000]:
            if n == "foto":
                q = b + "/foto" if self._prog else self._path; i, _ = R.leggi(q)
                if i is None: raise ValueError(q)
                z = R.Pezza(i, da="foto")
            else:
                f = R.A8 if v["f"] == "m" else R.F
                if not re.fullmatch(r"p\d+", n): raise ValueError(n)
                if v["da"] and not re.fullmatch(r"p[\d-]+\.png", v["da"]): raise ValueError(n)
                z = R.Pezza(carica_pezzo(f"{b}/{v['da']}", f == R.A8), [int(x) for x in v["o"]][:2], v["da"]) if v["da"] else R.Pezza(QImage())
                for q, x, y in v["toppe"][:5000]:
                    if not re.fullmatch(r"p[\d-]+\.png", q) or max(abs(x), abs(y)) > 60000: raise ValueError(q)
                    z.metti(int(x), int(y), carica_pezzo(f"{b}/{q}", f == R.A8)); z.toppe.append([q, x, y])
            self.pezze[n] = z
        st = R.pulito(d["stato"], self.pezze)
        while next(nome_px) <= max([int(x[1:]) for x in self.pezze if x != "foto"] + [0]) + 10000 * bool(self._res): pass
        return st

    def _elenco(self):
        return {n: {"da": z.da, "o": list(z.o) if z.da else [0, 0], "f": "m" if z.img.format() == R.A8 else "c", "toppe": z.toppe} for n, z in self.pezze.items()}

    @staticmethod
    def _semplice(st):
        """solo segni, scritte e ritagli: salvata la foto non resta altro da ricordare"""
        return all((l["tipo"] in ("segni", "testo") or l["px"] == "foto") and l["masc"] is None for l in st["livelli"])

    def _keep(self):
        if self.st is None or not self._path: return
        b = self._draft(); nudo = lambda st: dict(st, sel=None)
        if self.st is self._salvato or (not self._pos and not self._res):
            tutto = len(self.pezze) < 2 and not self._prog          # i pezzi dipinti servono ancora ai passi annullati, e a un progetto la sua foto
            def via():
                if tutto: shutil.rmtree(b, True)
                for q in (b + "/stato.json", b + ".json"):
                    if os.path.exists(q): os.remove(q)
            self._coda.put(via); self._avvia(); return
        passi = []
        for e in reversed(self._storia[:self._pos]):          # dopo aver riaperto si può ancora annullare, finché i passi non toccano i punti dipinti
            if e["toppe"] or len(passi) >= 25: break
            passi.insert(0, nudo(e["prima"]))
        try: t = json.dumps({"v": 2, "foto": self._id(), "stato": nudo(self.st), "passi": passi, "pezze": self._elenco()}, default=list)
        except (OSError, TypeError, ValueError): return
        def scrivi():
            os.makedirs(b, mode=0o700, exist_ok=True)
            with open(b + "/stato.tmp", "w", encoding="utf-8") as f: f.write(t)
            os.replace(b + "/stato.tmp", b + "/stato.json")
            if os.path.exists(b + ".json"): os.remove(b + ".json")
        self._coda.put(scrivi); self._avvia()

    def _avvia(self):
        """i file della bozza li scrive un filo a parte, in ordine; quelli piccoli si fanno subito"""
        if self._coda.qsize() == 1 and self._filo is None: self._lavora(); return
        if self._filo is None: self._filo = threading.Thread(target=self._lavora, args=(True,), daemon=True); self._filo.start()

    def _lavora(self, sempre=False):
        while True:
            try: f = self._coda.get(sempre)
            except queue.Empty: return
            try: f()
            except (OSError, ValueError): pass
            finally: self._coda.task_done()

    def _scrivi_px(self, i, n):
        b = self._draft(); i = QImage(i)
        def f(): os.makedirs(b, mode=0o700, exist_ok=True); salva_pezzo(i, f"{b}/{n}")
        self._coda.put(f)

    @Slot()
    def finisci(self):
        """aspetta che la bozza sia sul disco: si chiama prima di chiudere"""
        if self._filo: self._coda.join()

    # ── passi ──
    def _passo(self, nome, st, toppe=()):
        prima = self._da or self.st; self._da = None; self._storia = self._storia[:self._pos]; self._storia.append({"nome": nome, "prima": prima, "dopo": st, "toppe": list(toppe)}); self._pos += 1; self.st = st; self._pota(); self._keep(); self._dirty(); self._cambiato()

    def _vivo(self, st):
        """una prova mentre si trascina: si vede subito, diventa un passo solo alla fine"""
        self._da = self._da or self.st; self.st = st; self._muove(); self._dirty(); self.provato.emit()

    def _muove(self): self._mosso = True; self._calma.start()

    @Slot()
    def _ferma(self):
        self._mosso = False
        if self._cache and self._cache[4]: self._dirty()

    def _pota(self):
        """i passi più vecchi si dimenticano quando pesano troppo; le pezze che nessuno usa più se ne vanno"""
        peso = lambda e: sum(a.sizeInBytes() + z.sizeInBytes() for _, _, _, a, z in e["toppe"]) + (e["dopo"]["sel"].sizeInBytes() if e["dopo"]["sel"] is not None else 0)
        t = 0
        for i in range(len(self._storia) - 1, -1, -1):
            t += peso(self._storia[i])
            if (t > PESO and i < self._pos - 1) or len(self._storia) - i > 200: self._storia = self._storia[i + 1:]; self._pos -= i + 1; break
        vivi = {l[k] for e in self._storia for st in (e["prima"], e["dopo"]) for l in st["livelli"] for k in ("px", "masc")} | {l[k] for l in self.st["livelli"] for k in ("px", "masc")} | {"foto"}
        for n in [n for n in self.pezze if n not in vivi]: del self.pezze[n]

    @Slot()
    def undo(self):
        if self._da: self.st = self._da; self._da = None; self._dirty(); self._cambiato(); return
        if self._tr or not self._pos: return
        self._pos -= 1; e = self._storia[self._pos]
        for n, x, y, a, _ in reversed(e["toppe"]): self.pezze[n].metti(x, y, a)
        for n in {t[0] for t in e["toppe"]}: self.pezze[n].toppe = self.pezze[n].toppe[:-1]
        self.st = e["prima"]; self._keep(); self._dirty(); self._cambiato()

    @Slot()
    def redo(self):
        if self._da or self._tr or self._pos >= len(self._storia): return
        e = self._storia[self._pos]; self._pos += 1
        for n, x, y, _, z in e["toppe"]: self.pezze[n].metti(x, y, z)
        for n in {t[0] for t in e["toppe"]}: self.pezze[n].toppe = self.pezze[n].toppe + [e["file"]]
        self.st = e["dopo"]; self._keep(); self._dirty(); self._cambiato()

    @Slot(int)
    def vaiPasso(self, n):
        while self._pos > n and self._pos: self.undo()
        while self._pos < n and self._pos < len(self._storia): self.redo()
    canUndo = Property(bool, lambda s: s._pos > 0, notify=changed)
    canRedo = Property(bool, lambda s: s._pos < len(s._storia), notify=changed)
    dirty = Property(bool, lambda s: s.st is not s._salvato, notify=changed)
    passi = Property("QVariantList", lambda s: [e["nome"] for e in s._storia], notify=changed)
    passo = Property(int, lambda s: s._pos, notify=changed)

    # ── livelli ──
    def _i(self, n=None):
        n = self.st["att"] if n is None else n; return next((i for i, l in enumerate(self.st["livelli"]) if l["id"] == n), len(self.st["livelli"]) - 1)

    def _l(self): return self.st["livelli"][self._i()]

    def _con(self, i, st=None, **k): st = st or self.st; v = list(st["livelli"]); v[i] = R.altro(v[i], **k); return dict(st, livelli=v)

    def _metti(self, l, i=None, st=None):
        """un livello nuovo sopra quello attivo (o al posto i), e diventa lui l'attivo"""
        st = st or self.st; i = self._i() + 1 if i is None else i; l["id"] = max([x["id"] for x in st["livelli"]] + [0]) + 1; v = list(st["livelli"]); v.insert(i, l); return dict(st, livelli=v, att=l["id"])

    def _pezza(self, i, o=(0, 0)):
        n = f"p{next(nome_px)}"
        if i is None: self.pezze[n] = R.Pezza(QImage()); return n
        self.pezze[n] = R.Pezza(i, o, n + ".png"); self._scrivi_px(i, n + ".png"); return n

    def _marks_di(self, st): return [m for l in st["livelli"] for m in l["segni"]] + ([{"k": "ritaglia"}] if st["taglio"] else [])
    _marks = property(lambda s: s._marks_di(s.st))

    livelli = Property("QVariantList", lambda s: [{"id": l["id"], "tipo": l["tipo"], "nome": l["nome"], "vis": l["vis"], "blocca": l["blocca"], "op": l["op"], "fus": l["fus"], "masc": l["masc"] is not None, "mon": l["mon"], "v": l["v"], "att": l["id"] == s.st["att"]} for l in reversed(s.st["livelli"])] if s.st else [], notify=changed)
    attivo = Property("QVariantMap", lambda s: {k: s._l()[k] for k in ("id", "tipo", "nome", "vis", "blocca", "op", "fus", "mon", "testo", "sfuma")} | {"masc": s._l()["masc"] is not None} if s.st else {}, notify=changed)
    suMaschera = Property(bool, lambda s: bool(s.st) and s._suma and s._l()["masc"] is not None, notify=changed)

    @Slot(int)
    @Slot(int, bool)
    def scegli(self, n, masc=False):
        self._suma = masc
        if self.st["att"] != n:          # scegliere un livello non è un passo
            st = dict(self.st, att=n)
            if self._salvato is self.st: self._salvato = st
            if self._pos: self._storia[self._pos - 1]["dopo"] = st
            self.st = st
        self._cambiato(); self.update()

    @Slot(int, bool)
    def mostra(self, n, si): self._passo(T("Mostra livello") if si else T("Nascondi livello"), self._con(self._i(n), vis=si))

    @Slot(int, bool)
    def blocca(self, n, si): self._passo(T("Blocca livello") if si else T("Sblocca livello"), self._con(self._i(n), blocca=si))

    @Slot(int, str)
    def rinomina(self, n, t): self._passo(T("Rinomina livello"), self._con(self._i(n), nome=t[:120]))

    @Slot(float, bool)
    def opacita(self, v, vivo): (self._vivo if vivo else lambda st: self._passo(T("Opacità"), st))(self._con(self._i(), op=min(1., max(0., v))))

    @Slot(str)
    def fusione(self, f): self._passo(T("Metodo di fusione"), self._con(self._i(), fus=f if f in R.FUSIONI else "normale"))

    @Slot(int, int)
    def ordina(self, n, verso):
        """un posto più su (1) o più giù (-1)"""
        i = self._i(n); j = i + verso; v = list(self.st["livelli"])
        if 0 <= j < len(v): v[i], v[j] = v[j], v[i]; self._passo(T("Sposta livello"), dict(self.st, livelli=v))

    @Slot(int, int)
    def mettiA(self, n, posto):
        """dal trascinamento nell'elenco, che va dall'alto in basso"""
        v = list(self.st["livelli"]); l = v.pop(self._i(n)); j = max(0, min(len(v), len(v) - posto))
        v.insert(j, l)
        if [x["id"] for x in v] != [x["id"] for x in self.st["livelli"]]: self._passo(T("Sposta livello"), dict(self.st, livelli=v))

    @Slot()
    def duplica(self):
        l = self._l(); q = R.altro(l, nome=T("%1 copia").replace("%1", l["nome"]), blocca=False)
        for k in ("px", "masc"):
            if l[k]: z = self.pezze[l[k]]; q[k] = self._pezza(QImage(z.img), z.o) if not z.img.isNull() else self._pezza(None)
        self._passo(T("Duplica livello"), self._metti(q))

    @Slot()
    def elimina(self):
        if len(self.st["livelli"]) < 2: self.avviso.emit(T("Serve almeno un livello.")); return
        i = self._i()
        if self.st["livelli"][i]["blocca"]: self.avviso.emit(T("Questo livello è bloccato: aprilo dal lucchetto.")); return
        v = list(self.st["livelli"]); v.pop(i); self._suma = False; self._passo(T("Elimina livello"), dict(self.st, livelli=v, att=v[max(0, i - 1)]["id"]))

    @Slot()
    def nuovo(self): self._passo(T("Nuovo livello"), self._metti(R.livello("pennello", T("Pennello"), px=self._pezza(None))))

    @Slot(str)
    def aggiungi(self, p):
        """un'altra immagine sopra questa; se è più grande si rimpicciolisce per starci"""
        i, e = R.leggi(p if not p.startswith("file:") else QUrl(p).toLocalFile())
        if i is None: self.avviso.emit(T("Questa foto è troppo grande.") if e == "grande" else T("Questa foto non si apre.")); return
        self._incolla(i, os.path.splitext(os.path.basename(p))[0][:60])

    @Slot(result=bool)
    def incolla(self):
        i = QGuiApplication.clipboard().image()
        if i.isNull() or i.width() * i.height() > R.PUNTI_MAX: return False
        i = i.convertToFormat(R.F); i.setDevicePixelRatio(1); self._incolla(i, T("Incollata")); return True

    def _incolla(self, i, nome):
        a = self._area(); k = min(1, a.width() / i.width(), a.height() / i.height()); m = [k, 0., 0., k, round(a.x() + (a.width() - i.width() * k) / 2), round(a.y() + (a.height() - i.height() * k) / 2)]
        self._passo(T("Aggiungi immagine"), self._metti(R.livello("foto", nome, px=self._pezza(i), m=m), len(self.st["livelli"])))

    @Slot()
    def unisci(self):
        """una copia di tutto quello che si vede, in un livello nuovo in cima"""
        self._passo(T("Copia di tutto"), self._metti(R.livello("foto", T("Tutto insieme"), px=self._pezza(self.mo.intera(self.st, QRectF(0, 0, self.st["W"], self.st["H"])).convertToFormat(R.F))), len(self.st["livelli"])))

    # ── maschere ──
    def _piena(self, l):
        """una maschera che mostra tutto, grande come il livello"""
        if l["tipo"] in ("foto",): z = self.pezze[l["px"]]; i = R.vuota(z.img.width(), z.img.height(), R.A8); i.fill(255); return self._pezza(i, z.o), l["m"]
        i = R.vuota(self.st["W"], self.st["H"], R.A8); i.fill(255); return self._pezza(i), R.UNO

    @Slot()
    def maschera(self):
        """dalla selezione, o piena se non c'è"""
        s = self.st["sel"]; i = self._i()
        if s is not None: st = self._con(i, dict(self.st, sel=None), masc=self._pezza(s), mm=R.UNO, mon=True)
        else: n, m = self._piena(self._l()); st = self._con(i, masc=n, mm=m, mon=True)
        self._suma = True; self._passo(T("Aggiungi maschera"), st)

    @Slot()
    def togliMaschera(self): self._suma = False; self._passo(T("Togli maschera"), self._con(self._i(), masc=None, mm=R.UNO))

    @Slot(bool)
    def usaMaschera(self, si): self._passo(T("Maschera"), self._con(self._i(), mon=si))

    @Slot()
    def rovesciaMaschera(self):
        l = self._l(); z = self.pezze[l["masc"]]; self._passo(T("Rovescia maschera"), self._con(self._i(), masc=self._pezza(R.tabella(z.img, R.ROVESCIO), z.o)))

    # ── regolazioni ──
    def _qual_regola(self):
        """il livello di regolazione su cui lavorano i cursori: quello attivo, o quello di tutta la foto. None: se ne farà uno"""
        v = self.st["livelli"]; i = self._i()
        if self.st["sel"] is not None: return None
        if v[i]["tipo"] == "regola": return i
        return next((j for j in range(len(v) - 1, -1, -1) if v[j]["tipo"] == "regola" and v[j]["masc"] is None and v[j]["op"] == 1 and v[j]["fus"] == "normale" and v[j]["vis"] and not v[j]["blocca"]), None)

    def _regola_st(self, st=None):
        """(stato, posto) con la regolazione pronta: se manca nasce sotto a scritte e segni, e se c'è una selezione vale solo lì"""
        i = self._qual_regola()
        if i is not None: return self.st, i
        v = self.st["livelli"]; j = len(v)
        while j > 1 and v[j - 1]["tipo"] in ("segni", "testo"): j -= 1
        s = self.st["sel"]; l = R.livello("regola", T("Regolazione della selezione") if s is not None else T("Regolazione"), masc=self._pezza(s) if s is not None else None); return self._metti(l, j, dict(self.st, sel=None)), j

    @Slot(str, "QVariant", bool)
    def regola(self, k, v, vivo):
        if hasattr(v, "toVariant"): v = v.toVariant()
        st, i = self._regola_st(); r = dict(st["livelli"][i]["reg"])
        if k == "curve": v = {c: q for c, q in dict(v).items() if q and [list(x) for x in q] != [[0, 0], [1, 1]]}
        if v: r[k] = v
        else: r.pop(k, None)
        st = self._con(i, st, reg=r); self._vivo(st) if vivo else self._passo({"luce": T("Luce"), "contrasto": T("Contrasto"), "ombre": T("Ombre"), "alteluci": T("Alte luci"), "calore": T("Temperatura"), "tinta": T("Tinta"), "saturazione": T("Saturazione"), "nitidezza": T("Nitidezza"), "curve": T("Curve"), "bn": T("Bianco e nero")}.get(k, k), st)

    @Slot()
    def nuovaRegola(self):
        """una regolazione in più, sopra a quello che c'è; con una selezione vale solo lì"""
        v = self.st["livelli"]; j = len(v); s = self.st["sel"]
        while j > 1 and v[j - 1]["tipo"] in ("segni", "testo"): j -= 1
        self._suma = False; self._passo(T("Nuova regolazione"), self._metti(R.livello("regola", T("Regolazione della selezione") if s is not None else T("Regolazione"), masc=self._pezza(s) if s is not None else None), j, dict(self.st, sel=None)))

    @Slot()
    def azzera(self):
        i = self._qual_regola()
        if i is not None: self._passo(T("Azzera le regolazioni"), self._con(i, reg={}))

    @Slot()
    def daSola(self):
        """guarda la foto e propone luce, contrasto e colore: poi si cambia tutto a mano"""
        self._da = None; st, i = self._regola_st(); h = self._conta(self.mo.tela(st, self._area(), min(1, 256 / max(self._area().width(), self._area().height())), fino=i)); n = max(1, sum(h[0]))
        def quota(c, q):
            t = 0
            for x in range(256):
                t += c[x]
                if t >= q * n: return x
            return 255
        y = [sum(c[x] for c in h) for x in range(256)]; n3 = n; n = n * 3; lo, mid, hi = quota(y, .004), quota(y, .5), quota(y, .996); n = n3
        r = dict(st["livelli"][i]["reg"]); a, b = min(.2, lo / 255 * .85), max(.75, 1 - (255 - hi) / 255 * .85); r["curve"] = dict(r.get("curve", {}), t=[[a, 0], [b, 1]])
        m = min(1, max(0, (mid / 255 - a) / (b - a))); g = math.log2(max(.05, R.lin(.46)) / max(.01, R.lin(m))) if m else 1; r["luce"] = round(max(-35, min(45, g * 26))); r["ombre"] = 18 if quota(h[0], .25) < 50 else 0; r["saturazione"] = 8
        med = [sum(x * c[x] for x in range(256)) / n for c in h]; r["calore"] = round(max(-22, min(22, (med[2] - med[0]) * .35))); self._passo(T("Migliorata da sola"), self._con(i, st, reg={k: v for k, v in r.items() if v}))
    regolazioni = Property("QVariantMap", lambda s: dict({k: 0 for k in R.CURSORI}, bn=False, curve={}) | (s.st["livelli"][i]["reg"] if s.st and (i := s._qual_regola()) is not None else {}), notify=provato)
    dove = Property(str, lambda s: "" if not s.st or (i := s._qual_regola()) is None else s.st["livelli"][i]["nome"], notify=changed)

    @staticmethod
    def _conta(i):
        """quanti punti per ogni gradino di rosso, verde e blu"""
        from collections import Counter
        i = i.convertToFormat(R.RGB); b = bytes(i.constBits()); o = []
        for c in (2, 1, 0): k = Counter(b[c::4]); o.append([k.get(x, 0) for x in range(256)])
        return o

    # ── la parte di foto che resta dopo i ritagli; i segni sono sempre nei punti della tela intera ──
    def _area(self): return QRectF(*(self.st["taglio"] or (0, 0, self.st["W"], self.st["H"]))) if self.st else QRectF()
    imgWidth = Property(float, lambda s: s._area().width(), notify=changed)
    imgHeight = Property(float, lambda s: s._area().height(), notify=changed)
    offX = Property(float, lambda s: s._area().x(), notify=changed)
    offY = Property(float, lambda s: s._area().y(), notify=changed)
    ritagliata = Property(bool, lambda s: bool(s.st and s.st["taglio"]), notify=changed)
    angolo = Property(float, lambda s: s.st["ang"] if s.st else 0, notify=provato)

    def _gira(self, st, t, W, H):
        """tutta la tela passa da una trasformazione: nessun punto si perde"""
        v = [R.altro(l, m=R.lista(R.T(l["m"]) * t), mm=R.lista(R.T(l["mm"]) * t)) for l in st["livelli"]]; g = st["taglio"]; return dict(st, W=W, H=H, livelli=v, sel=None, taglio=list(t.mapRect(QRect(*g)).getRect()) if g else None)

    @Slot(int)
    def ruota(self, verso):
        W, H = self.st["W"], self.st["H"]; self._passo(T("Ruota"), self._gira(self.st, QTransform(0, 1, -1, 0, H, 0) if verso > 0 else QTransform(0, -1, 1, 0, 0, W), H, W)); self.adatta()

    @Slot(bool)
    def specchia(self, oriz):
        W, H = self.st["W"], self.st["H"]; st = self._gira(self.st, QTransform(-1, 0, 0, 1, W, 0) if oriz else QTransform(1, 0, 0, -1, 0, H), W, H); self._passo(T("Specchia"), dict(st, ang=-st["ang"]))

    @Slot(float, bool)
    def raddrizza(self, a, vivo):
        """gira di poco e tiene il rettangolo più grande senza angoli vuoti"""
        da = self._da or self.st; W, H = da["W"], da["H"]; t = QTransform().translate(W / 2, H / 2).rotate(a - da["ang"]).translate(-W / 2, -H / 2); v = da["taglio"]; st = self._gira(dict(da, taglio=None), t, W, H); s, c = abs(math.sin(math.radians(a))), abs(math.cos(math.radians(a)))
        g = None
        if a:
            lu, co = max(W, H), min(W, H)
            if co <= 2 * s * c * lu: x = co / 2; w, h = (x / s, x / c) if W >= H else (x / c, x / s)
            else: d = c * c - s * s; w, h = (W * c - H * s) / d, (H * c - W * s) / d
            g = QRect(math.ceil((W - w) / 2) + 1, math.ceil((H - h) / 2) + 1, max(1, int(w) - 3), max(1, int(h) - 3))
        if v and not da["tauto"]: g = QRect(*v).intersected(g) if g else QRect(*v)
        st = dict(st, ang=a, taglio=list(g.getRect()) if g else None, tauto=not v or da["tauto"]); self._vivo(st) if vivo else self._passo(T("Raddrizza"), st); self.adatta()

    @Slot()
    def tuttaLaFoto(self): self._passo(T("Togli il ritaglio"), dict(self.st, taglio=None, tauto=False)); self.adatta()

    # ── segni ──
    def _con_segno(self, st, m):
        if m["k"] == "ritaglia":
            a, b = QPointF(*map(float, m["pts"][0])), QPointF(*map(float, m["pts"][-1])); r = QRectF(a, b).normalized(); g = QRect(*(st["taglio"] or (0, 0, st["W"], st["H"]))).intersected(r.toAlignedRect())
            return None if min(r.width(), r.height()) < 8 or min(g.width(), g.height()) < 1 else dict(st, taglio=list(g.getRect()), tauto=False)
        v = st["livelli"]; i = next((j for j in range(len(v) - 1, 0, -1) if v[j]["tipo"] == "segni"), 0)
        if i and all(l["tipo"] in ("segni", "testo") for l in v[i:]) and v[i]["m"] == R.UNO and v[i]["vis"] and not v[i]["blocca"] and v[i]["masc"] is None: return dict(self._con(i, st, segni=v[i]["segni"] + [m]), att=v[i]["id"])
        return self._metti(R.livello("segni", T("Segni"), segni=[m]), len(v), st)

    @Slot("QVariantMap")
    def preview(self, m): self._now = {k: v.toVariant() if hasattr(v, "toVariant") else v for k, v in m.items()} if m else None; self.update()

    @Slot("QVariantMap")
    def add(self, m):
        self._now = None; m = {k: v.toVariant() if hasattr(v, "toVariant") else v for k, v in m.items()}; m["pts"] = [[float(x), float(y)] for x, y in m["pts"]]; st = self._con_segno(self.st, m)
        if not st: self.update(); return
        self._suma = False; self._passo({"ritaglia": T("Ritaglia"), "freccia": T("Freccia"), "riquadro": T("Riquadro"), "penna": T("Penna"), "evidenzia": T("Evidenzia"), "nascondi": T("Nascondi")}.get(m["k"], T("Segno")), st)
        if m["k"] == "ritaglia": self.adatta()

    # ── testo ──
    @Slot(int, "QVariantMap")
    def scrivi(self, n, d):
        """un livello di testo nuovo (n = -1: d ha anche x e y) o quello di prima cambiato; vuoto = se ne va"""
        self._nasc = -1; d = dict(d); x, y = float(d.pop("x", 0)), float(d.pop("y", 0)); d["t"] = str(d.get("t", ""))[:20000]
        if n < 0:
            if d["t"].strip(): self._passo(T("Testo"), self._metti(R.livello("testo", d["t"].strip().split("\n")[0][:40], testo=d, m=[1., 0., 0., 1., x, y]), len(self.st["livelli"])))
            else: self._dirty()
            return
        i = self._i(n); l = self.st["livelli"][i]
        if not d["t"].strip(): self.st = dict(self.st, att=n); self._dirty(); self.elimina()
        elif d["t"] != l["testo"]["t"] or any(l["testo"].get(k) != v for k, v in d.items()): self._passo(T("Testo"), self._con(i, testo=dict(l["testo"], **d), nome=d["t"].strip().split("\n")[0][:40]))
        else: self._dirty()

    @Slot("QVariantMap", bool)
    def stileTesto(self, d, vivo):
        l = self._l()
        if l["tipo"] == "testo": st = self._con(self._i(), testo=dict(l["testo"], **d)); self._vivo(st) if vivo else self._passo(T("Stile del testo"), st)

    @Slot("QVariantMap")
    def stileSfuma(self, d):
        l = self._l()
        if l["tipo"] == "sfuma": self._passo(T("Colore"), self._con(self._i(), sfuma=dict(l["sfuma"], **d)))

    @Slot(int)
    def nascosto(self, n): self._nasc = n; self._dirty()          # mentre si riscrive una scritta, quella sotto non si vede

    @Slot(float, float, result="QVariantMap")
    def testoIn(self, x, y):
        for l in reversed(self.st["livelli"]):
            if l["tipo"] == "testo" and l["vis"] and not l["blocca"] and (b := self._bordi(l)).isValid() and b.contains(R.T(l["m"]).inverted()[0].map(QPointF(x, y))): return {"id": l["id"], "x": l["m"][4], "y": l["m"][5], "k": math.hypot(l["m"][0], l["m"][1]), "testo": l["testo"]}
        return {}

    # ── spostare e trasformare ──
    def _bordi(self, l):
        t = l["tipo"]
        if t in ("foto", "pennello"):
            z = self.pezze[l["px"]]
            if t == "foto" or z.img.isNull(): return z.misura()
            if getattr(z, "_bv", 0) != z.ver: z._bb = QRectF(R.riquadro_pieno(z.img.convertToFormat(R.A8))).translated(*z.o); z._bv = z.ver
            return z._bb
        if t == "testo": d = l["testo"]; g = R.scritta(d["t"], d.get("fam", "Manrope"), d["px"], d.get("peso", 700), bool(d.get("cor")), d.get("all", "s")); return QRectF(0, 0, g[1], g[2])
        if t == "segni":
            r = QRectF()
            for m in l["segni"]:
                q = QPolygonF([QPointF(*p) for p in m["pts"]]).boundingRect(); w = m["w"]; q = q.adjusted(-w, -w, w, w)
                if m["k"] == "testo": q = QRectF(q.topLeft(), QSizeF(*R.scritta(m["t"], "Manrope", max(8, m["w"] * 6), 700, False, "s")[1:]))
                r = r.united(q)
            return r
        return QRectF()

    def _cornice(self):
        if not self.st: return []
        l = self._l(); b = self._bordi(l)
        return [[q.x(), q.y()] for q in (R.T(l["m"]).map(p) for p in (b.topLeft(), b.topRight(), b.bottomRight(), b.bottomLeft()))] if b.width() > 0 and l["vis"] else []
    cornice = Property("QVariantList", _cornice, notify=provato)

    @Slot(float, float, result=int)
    def tocca(self, x, y):
        """il livello che si vede in quel punto (bloccati e regolazioni non contano)"""
        for l in reversed(self.st["livelli"]):
            if not l["vis"] or l["blocca"] or l["tipo"] in ("regola", "sfuma"): continue
            q = R.T(l["m"]).inverted()[0].map(QPointF(x, y))
            if not self._bordi(l).contains(q): continue
            if l["tipo"] in ("foto", "pennello"):
                z = self.pezze[l["px"]]; a = QRect(int(q.x()) - z.o[0], int(q.y()) - z.o[1], 1, 1)
                if z.img.rect().contains(a) and z.img.pixelColor(a.topLeft()).alpha() < 12: continue
            if l["masc"] and l["mon"] and self.mo.maschera(l, QRectF(x, y, 1, 1), 1, 1, 1).pixelColor(0, 0).alpha() < 12: continue
            return l["id"]
        return -1

    @Slot(result=bool)
    def prendi(self):
        l = self._l()
        if l["blocca"]: self.avviso.emit(T("Questo livello è bloccato: aprilo dal lucchetto.")); return False
        b = self._bordi(l); self._presa = (l["m"], l["mm"], b) if b.width() > 0 or l["tipo"] == "sfuma" else None; return bool(self._presa)

    def _trasforma(self, d): m, mm, _ = self._presa; self._vivo(self._con(self._i(), m=R.lista(R.T(m) * d), mm=R.lista(R.T(mm) * d)))

    @Slot(float, float)
    def sposta(self, dx, dy): self._presa and self._trasforma(QTransform.fromTranslate(round(dx), round(dy)))

    @Slot(int, float, float, bool)
    def maniglia(self, n, x, y, libero):
        """0-3 gli angoli dall'alto a sinistra in senso orario, 4-7 i lati (su, destra, giù, sinistra). Gli angoli tengono le proporzioni, a meno di Maiusc"""
        if not self._presa: return
        m, _, b = self._presa; t = R.T(m); inv = t.inverted()[0]; q = inv.map(QPointF(x, y)); vx, vy = ((0, 0), (1, 0), (1, 1), (0, 1), (.5, 0), (1, .5), (.5, 1), (0, .5))[n]
        h = QPointF(b.x() + vx * b.width(), b.y() + vy * b.height()); a = QPointF(b.x() + (1 - vx) * b.width(), b.y() + (1 - vy) * b.height()); d = h - a; e = q - a
        sx = e.x() / d.x() if d.x() else 1; sy = e.y() / d.y() if d.y() else 1
        if n < 4 and not libero: sx = sy = (e.x() * d.x() + e.y() * d.y()) / (d.x() ** 2 + d.y() ** 2)
        lim = lambda s, l: math.copysign(max(abs(s), 4 / max(l, 1e-6)), s or 1)
        self._trasforma(inv * QTransform().translate(a.x(), a.y()).scale(lim(sx, b.width()), lim(sy, b.height())).translate(-a.x(), -a.y()) * t)

    @Slot(float, float, float, float, bool)
    def gira(self, x0, y0, x, y, scatti):
        if not self._presa: return
        m, _, b = self._presa; c = R.T(m).map(b.center()); a = math.degrees(math.atan2(y - c.y(), x - c.x()) - math.atan2(y0 - c.y(), x0 - c.x()))
        if scatti: a = round(a / 15) * 15
        self._trasforma(QTransform().translate(c.x(), c.y()).rotate(a).translate(-c.x(), -c.y()))

    @Slot()
    def lascia(self):
        if not self._da: self._presa = None; return
        st = self.st; i = self._i(); l = st["livelli"][i]; m = l["m"]
        if l["tipo"] == "segni" and m[:4] == [1, 0, 0, 1]: st = self._con(i, m=R.UNO, segni=[dict(s, pts=[[x + m[4], y + m[5]] for x, y in s["pts"]]) for s in l["segni"]])      # spostati e basta: ci si può segnare ancora
        self._presa = None; self._passo(T("Trasforma"), st)

    @Slot(float, float)
    def spinta(self, dx, dy):
        """le frecce della tastiera"""
        if self.prendi(): self.sposta(dx, dy); self.lascia()

    @Slot(result=bool)
    def stacca(self):
        """quello che è selezionato diventa un livello a sé: copiato se quello di prima è bloccato, tolto da lì se no"""
        return self._nuovo_da_sel(not self._l()["blocca"])

    @Slot(result=bool)
    def copiaSelezione(self): return self._nuovo_da_sel(False)

    def _nuovo_da_sel(self, taglia):
        s = self.st["sel"]; i = self._i(); l = self._l()
        if s is None or l["tipo"] == "regola": self.avviso.emit(T("Prima seleziona una parte della foto.")); return False
        r = R.riquadro_pieno(s)
        if r.isEmpty(): return False
        g = R.dipingi(self.mo.tela(self.st, QRectF(r), 1, solo=i), "DestinationIn", s.copy(r).convertToFormat(R.F)); q = R.livello("foto", T("Ritaglio di %1").replace("%1", l["nome"]), px=self._pezza(g), m=[1., 0., 0., 1., float(r.x()), float(r.y())]); st = self._svuotato(self.st, i) if taglia else self.st
        self._passo(T("Taglia in un livello") if taglia else T("Copia in un livello"), self._metti(q, i + 1, dict(st, sel=None))); return True

    def _svuotato(self, st, i):
        """il livello i senza la parte selezionata: lo fa la maschera, i suoi punti restano"""
        l = st["livelli"][i]; n, mm = (l["masc"], l["mm"]) if l["masc"] else self._piena(l); z = self.pezze[n]; g = QImage(z.img); p = QPainter(g); p.setRenderHints(R.HINT); p.setCompositionMode(R.M("DestinationOut")); p.translate(-z.o[0], -z.o[1]); p.setTransform(R.T(mm).inverted()[0], True); p.drawImage(0, 0, st["sel"]); p.end()
        return self._con(i, st, masc=self._pezza(g, z.o), mm=mm, mon=True)

    @Slot()
    def svuota(self):
        if self.st["sel"] is None: self.elimina(); return
        if self._l()["blocca"]: self.avviso.emit(T("Questo livello è bloccato: aprilo dal lucchetto.")); return
        self._passo(T("Cancella la selezione"), self._svuotato(self.st, self._i()))

    # ── selezioni ──
    selezione = Property(bool, lambda s: bool(s.st) and s.st["sel"] is not None, notify=changed)

    def _seleziona(self, i, come, nome):
        v = self.st["sel"]
        if v is not None and come == "piu": i = R.dipingi(QImage(v), "SourceOver", i)
        elif v is not None and come == "meno": i = R.dipingi(QImage(v), "DestinationOut", i)
        elif v is not None and come == "incrocio": i = R.dipingi(QImage(v), "DestinationIn", i)
        elif come in ("meno", "incrocio"): return
        self._bordo = None; self._passo(nome, dict(self.st, sel=None if R.riquadro_pieno(i).isEmpty() else i))

    @Slot(str, "QVariantList", str)
    def selForma(self, forma, pts, come):
        """rettangolo, ellisse o lazo"""
        q = [QPointF(float(x), float(y)) for x, y in pts]
        if len(q) < 2: return
        b = QRectF(q[0], q[-1]).normalized(); g = QPainterPath()
        if forma == "lazo": g.addPolygon(QPolygonF(q)); g.closeSubpath()
        elif min(b.width(), b.height()) < 1: return
        elif forma == "ellisse": g.addEllipse(b)
        else: g.addRect(QRectF(b.toRect()))
        i = R.vuota(self.st["W"], self.st["H"], R.A8); p = QPainter(i); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.fillPath(g, QColor("white")); p.end(); self._seleziona(i, come, T("Selezione"))

    @Slot(float, float, int, bool, str)
    def bacchetta(self, x, y, toll, vicini, come):
        if QRectF(0, 0, self.st["W"], self.st["H"]).contains(QPointF(x, y)): self._seleziona(R.bacchetta(self.mo, self.st, x, y, toll, vicini), come, T("Selezione per colore"))

    @Slot(str)
    @Slot(str, float)
    def sel(self, cosa, r=0):
        v = self.st["sel"]; self._bordo = None
        if cosa == "tutto": i = R.vuota(self.st["W"], self.st["H"], R.A8); i.fill(255); self._passo(T("Seleziona tutto"), dict(self.st, sel=i))
        elif v is None: return
        elif cosa == "niente": self._passo(T("Deseleziona"), dict(self.st, sel=None))
        elif cosa == "inverti": i = R.tabella(v, R.ROVESCIO); self._passo(T("Inverti la selezione"), dict(self.st, sel=None if R.riquadro_pieno(i).isEmpty() else i))
        elif cosa == "sfuma": self._passo(T("Sfuma la selezione"), dict(self.st, sel=R.sfoca(v, r)))

    # ── dipingere ──
    @Slot(str, float, float, "QVariantMap", result=bool)
    def pennello(self, che, x, y, o):
        """comincia un colpo.  che: pennello | gomma | timbro | cerotto · o: {r: raggio, dur, op, c: colore}"""
        l = self._l(); st = self.st; r, dur, op, c = float(o.get("r", 20)), float(o.get("dur", .8)), float(o.get("op", 1)), o.get("c", "#000000"); da = None; su = self._suma and l["masc"] is not None
        if che in ("timbro", "cerotto"):
            su = False
            if che == "timbro" and not self._fonte: self.avviso.emit(T("Prima scegli da dove copiare: Alt e un clic.")); return False
        if (su or che == "gomma") and l["blocca"]: self.avviso.emit(T("Questo livello è bloccato: aprilo dal lucchetto.")); return False
        if not l["vis"]: self.avviso.emit(T("Questo livello è nascosto.")); return False
        fin = self._i() + 1; prima = self.st
        if su or (che == "gomma" and l["tipo"] != "pennello"):
            if l["masc"] is None: n, m = self._piena(l); st = self._con(self._i(), masc=n, mm=m, mon=True)
            l = st["livelli"][self._i()]; pid, tm = l["masc"], R.T(l["mm"])
        elif che == "gomma": pid, tm = l["px"], R.T(l["m"])
        elif l["tipo"] == "pennello" and not l["blocca"] and (l["m"] == R.UNO or che == "pennello"): pid, tm = l["px"], R.T(l["m"])
        else: pid = self._pezza(None); st = self._metti(R.livello("pennello", T("Pennello") if che == "pennello" else T("Difetti tolti"), px=pid)); tm = QTransform()
        if che == "timbro": q = self._fonte; self._fonte = q if len(q) == 4 else (q[0], q[1], q[0] - x, q[1] - y); da = (prima, fin, round(self._fonte[2]), round(self._fonte[3]))
        elif che == "cerotto": da = (prima, fin, 0, 0); dur = min(dur, .6)
        self._da = prima; self.st = st; self.mo.vivo = True; self._bordo = None if st is not prima else self._bordo
        self._tr = Tratto(R, self.mo, st, pid, tm, r, dur, op, "#EC4C4C" if che == "cerotto" else c, che == "gomma", st["sel"], da, che == "cerotto"); self._tr.che = che; self._tr.nome = {"pennello": T("Pennello"), "gomma": T("Gomma"), "timbro": T("Timbro"), "cerotto": T("Cerotto")}[che]
        if st is not prima: self._cache = None
        self.passa([[x, y]]); return True

    @Slot("QVariantList")
    def passa(self, pts):
        if self._tr: self._zona(self._tr.vai([(float(x), float(y)) for x, y in pts]))

    @Slot()
    def alza(self):
        """fine del colpo: diventa un passo, e nella bozza ci va solo il pezzo cambiato"""
        t = self._tr
        if not t: return
        self._tr = None; self.mo.vivo = False
        if t.che == "cerotto" and not t.guarisci(self._area()): self.avviso.emit(T("Non trovo un pezzo pulito qui vicino: prova con il timbro."))
        v = t.fine(); z = self.pezze[t.pid]
        if not v: self.st = self._da; self._da = None; self._dirty(); self._cambiato(); return
        x, y = min(q[0] for q in v), min(q[1] for q in v); r = QRect(x, y, max(q[0] for q in v) + 256 - x, max(q[1] for q in v) + 256 - y).intersected(z.misura().toRect()); f = f"p{t.pid[1:]}-{next(nome_px)}.png"
        i = z.pezzo(r.x(), r.y(), r.width(), r.height()); self._scrivi_px(i.convertToFormat(R.A8) if t.masc else i, f); z.toppe = z.toppe + [[f, r.x(), r.y()]]
        self._passo(t.nome, self.st, [(t.pid, *q) for q in v]); self._storia[-1]["file"] = z.toppe[-1]

    @Slot(float, float)
    def fonte(self, x, y): self._fonte = (x, y); self._cambiato()
    fontePresa = Property("QVariantList", lambda s: list(s._fonte) if s._fonte else [], notify=changed)

    @Slot(float, float, str, int, bool)
    def secchiello(self, x, y, c, toll, vicini):
        """un livello di colore pieno, dove dice la selezione o il colore toccato"""
        s = self.st["sel"] if self.st["sel"] is not None else R.bacchetta(self.mo, self.st, x, y, toll, vicini); self._passo(T("Secchiello"), self._metti(R.livello("sfuma", T("Colore"), masc=self._pezza(s), sfuma={"forma": "piena", "a": [0, 0], "b": [0, 0], "c1": c, "c2": "#00000000"})))

    @Slot(str, "QVariantList", str, str)
    def sfumatura(self, forma, pts, c1, c2):
        """una sfumatura è un livello suo; sulle maschere invece ci si scrive dentro"""
        a, b = ([float(v) for v in q] for q in (pts[0], pts[-1])); l = self._l()
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 2: return
        d = {"forma": forma, "a": a, "b": b, "c1": c1, "c2": c2}; s = self.st["sel"]
        if self._suma and l["masc"] is not None:
            i = R.vuota(self.st["W"], self.st["H"], R.A8); p = QPainter(i); R.sfumatura(p, QRectF(i.rect()), dict(d, c1="#FFFFFFFF", c2="#00FFFFFF")); p.end()
            if s is not None: R.dipingi(i, "DestinationIn", s)
            self._passo(T("Sfumatura nella maschera"), self._con(self._i(), masc=self._pezza(i), mm=R.UNO, mon=True)); return
        self._passo(T("Sfumatura"), self._metti(R.livello("sfuma", T("Sfumatura"), masc=self._pezza(s) if s is not None else None, sfuma=d), st=dict(self.st, sel=None)))

    @Slot(float, float, result=str)
    def colore(self, x, y): return self.mo.tela(self.st, QRectF(int(x), int(y), 1, 1), 1).pixelColor(0, 0).name()

    # ── guardare ──
    k = Property(float, lambda s: s._k, notify=vista); px = Property(float, lambda s: s._p[0], notify=vista); py = Property(float, lambda s: s._p[1], notify=vista)
    margini = [28., 64., 28., 88.]

    @Slot(float, float, float, float)
    def aria(self, s, u, d, g): self.margini = [s, u, d, g]; self.adatta()

    @Slot()
    def adatta(self):
        a = self._area(); m = self.margini; w, h = self.width() - m[0] - m[2], self.height() - m[1] - m[3]
        if a.isEmpty() or w < 10 or h < 10: return
        self._k = min(w / a.width(), h / a.height(), 2); self._p = [m[0] + (w - a.width() * self._k) / 2, m[1] + (h - a.height() * self._k) / 2]; self._adattata = True; self._dirty(); self.vista.emit()

    @Slot(float, float, float)
    def zoom(self, f, x, y):
        """ingrandisce tenendo fermo il punto x, y della finestra"""
        a = self._area(); n = min(24, max(.02, min(1, 60 / max(a.width(), a.height(), 1)), self._k * f)); f = n / self._k; self._k = n; self._p = [x - (x - self._p[0]) * f, y - (y - self._p[1]) * f]; self._entro()

    @Slot(float, float)
    def scorri(self, dx, dy): self._p = [self._p[0] + dx, self._p[1] + dy]; self._entro()

    def _entro(self):
        a = self._area()
        for i, (l, t) in enumerate(((self.width(), a.width() * self._k), (self.height(), a.height() * self._k))): self._p[i] = min(l - 60, max(60 - t, self._p[i]))
        self._adattata = False; self._muove(); self._dirty(); self.vista.emit()
    adattata = Property(bool, lambda s: getattr(s, "_adattata", True), notify=vista)
    confronto = Property(float, lambda s: s._conf, lambda s, v: (setattr(s, "_conf", v), s.update()), notify=vista)

    def _dpr(self): return self.window().effectiveDevicePixelRatio() if self.window() else 1.0

    def _finestra(self):
        """(rettangolo in punti veri dello schermo, scala) della parte di foto che si vede"""
        a = self._area(); d = self._dpr(); K = self._k * d; ox, oy = round(self._p[0] * d), round(self._p[1] * d); x0, y0 = max(0, ox), max(0, oy); x1, y1 = min(round(self.width() * d), ox + max(1, math.ceil(a.width() * K - .01))), min(round(self.height() * d), oy + max(1, math.ceil(a.height() * K - .01))); return QRect(x0, y0, x1 - x0, y1 - y0), K, ox, oy

    def _stato_visto(self):
        if self._nasc < 0: return self.st
        return dict(self.st, livelli=[dict(l, vis=False) if l["id"] == self._nasc else l for l in self.st["livelli"]])

    def _disegna(self):
        r, K, ox, oy = self._finestra()
        if r.width() < 1 or r.height() < 1: return None
        a = self._area(); meta = self._mosso and self._lento > .034 and self._tr is None; q = K / 2 if meta else K; t = time.perf_counter()
        i = self.mo.tela(self._stato_visto(), QRectF(a.x() + (r.x() - ox) / K, a.y() + (r.y() - oy) / K, r.width() / K, r.height() / K), q, ricorda=self._i() if self._da else None); t = time.perf_counter() - t; self._lento = t * (4 if meta else 1); self._cache = (i, r, ox, oy, meta); self.tempo = t; self._ultima = i; self._poi.start(); return self._cache

    @Slot()
    def _detto(self): self.dipinto.emit()

    def _zona(self, z):
        """ridisegna solo un rettangolo della tela, sopra l'anteprima già fatta"""
        if z.isEmpty(): return
        if self._cache and not self._cache[4]:
            i, r, ox, oy, _ = self._cache; K = self._k * self._dpr(); a = self._area(); m = 3
            q = QRect(math.floor((z.x() - a.x()) * K) + ox - m, math.floor((z.y() - a.y()) * K) + oy - m, math.ceil(z.width() * K) + 2 * m + 1, math.ceil(z.height() * K) + 2 * m + 1).intersected(r)
            if not q.isEmpty(): R_ = self.mo.tela(self._stato_visto(), QRectF(a.x() + (q.x() - ox) / K, a.y() + (q.y() - oy) / K, q.width() / K, q.height() / K), K); p = QPainter(i); p.setCompositionMode(R.M("Source")); p.drawImage(q.topLeft() - r.topLeft(), R_); p.end()
        self.update()

    def paint(self, p):
        a = self._area()
        if a.isEmpty() or self.width() < 1: return
        c = self._cache or self._disegna()
        if not c: return
        i, r, ox, oy, _ = c; d = self._dpr(); p.save(); p.scale(1 / d, 1 / d); K = self._k * d; p.setClipRect(QRect(math.ceil(ox - .01), math.ceil(oy - .01), max(1, math.floor(ox + a.width() * K + .01) - math.ceil(ox - .01)), max(1, math.floor(oy + a.height() * K + .01) - math.ceil(oy - .01)))); p.setBrushOrigin(ox, oy); p.fillRect(r, scacchi()); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.drawImage(QRectF(r), i, QRectF(i.rect()))          # l'ultima riga, coperta a metà, farebbe vedere la scacchiera
        if 0 <= self._conf <= 1:
            b = self.st["livelli"][0]; ch = (r.getRect(), K, tuple(b["m"]), tuple(a.getRect()))
            if not self._prima or self._prima[0] != ch: self._prima = (ch, self.mo.tela(dict(self.st, livelli=[dict(b, masc=None, op=1., vis=True, fus="normale")]), QRectF(a.x() + (r.x() - ox) / K, a.y() + (r.y() - oy) / K, r.width() / K, r.height() / K), K))
            w = round(a.width() * K * self._conf) + ox - r.x()
            if w > 0: z = QRect(0, 0, min(w, r.width()), r.height()); p.drawImage(r.topLeft(), self._prima[1], z)
        if self.st["sel"] is not None:
            if not self._bordo or self._bordo[0] != (id(self.st["sel"]), r.getRect(), self._k): self._bordo = ((id(self.st["sel"]), r.getRect(), self._k), self._formica(r, ox, oy, self._k * d, a))
            p.drawImage(r.topLeft(), self._bordo[1])
        if self._now and self._now["k"] != "ritaglia":
            p.setRenderHints(R.HINT); p.translate(ox, oy); p.scale(self._k * d, self._k * d); p.translate(-a.topLeft()); R.segno(p, self._now, self.mo._quadri(self.st, len(self.st["livelli"]), QTransform()))
        p.restore()

    def _formica(self, r, ox, oy, K, a):
        """il contorno tratteggiato della selezione"""
        m = R.vuota(r.width(), r.height()); p = QPainter(m); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.translate(ox - r.x(), oy - r.y()); p.scale(K, K); p.translate(-a.topLeft()); p.drawImage(0, 0, self.st["sel"]); p.end()
        m = R.tabella(m.convertToFormat(R.A8), bytes(128) + b"\xff" * 128).convertToFormat(R.F); q = m.copy(); p = QPainter(q); p.setCompositionMode(R.M("DestinationIn"))
        for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)): p.drawImage(0, 0, m.copy(-x, -y, m.width(), m.height()))
        p.end(); R.dipingi(m, "DestinationOut", q); p = QPainter(m); p.setCompositionMode(R.M("SourceIn")); p.fillRect(m.rect(), strisce()); p.end(); return m

    # ── salvare ──
    def result(self): return self.mo.intera(self.st, self._area())

    def _libero(self, e):
        b = os.path.splitext(self._path)[0]; n = 1
        while os.path.lexists(p := f"{b} ritoccata{'' if n == 1 else f' {n}'}{e}"): n += 1
        return p

    @staticmethod
    def _scrivi(i, p, tipo, q):
        t = f"{p}.{os.getpid()}.tmp"
        try:
            if not R.scrivi_file(i, t, tipo, q): raise OSError
            os.replace(t, p); return p
        except OSError:
            if os.path.exists(t): os.remove(t)
            return ""

    def _tipo(self): e = os.path.splitext(self._path)[1]; return (e, {".png": "png", ".jpg": "jpg", ".jpeg": "jpg", ".webp": "webp"}[e.lower()]) if e.lower() in (".png", ".jpg", ".jpeg", ".webp") else (".png", "png")

    @Slot(result=str)
    def save(self):
        """accanto all'originale, che resta com'è: foto.png → foto ritoccata.png"""
        e, t = self._tipo(); p = self._scrivi(self.result(), self._libero(e), t, 95)
        if p: self._salvata()
        return p

    def _salvata(self):
        if self._semplice(self.st): self._salvato = self.st; self._res = False; self._keep()      # con livelli e regolazioni la bozza resta: nella foto salvata non ci sono più
        else: self._salvato = self.st if self._prog else self._salvato
        self._cambiato()
    occupato = Property(bool, lambda s: s._occ, notify=changed)

    def _lavoro(self, f):
        """i lavori lunghi in un filo a parte, su una copia dello stato; intanto la finestra resta viva"""
        if self._occ or self._tr: return
        self._occ = True; self._esito = None; self._quanto = 0.0; self._cambiato(); m = R.Motore({n: self._copia(z) for n, z in self.pezze.items()}); st = self.st
        def dice(v): self._quanto = v
        def vai():
            try: r = f(m, st, dice)
            except (OSError, ValueError, MemoryError, zipfile.BadZipFile) as x: print("ritocca:", x, file=sys.stderr); r = ("", "", None)
            self._esito = r
        threading.Thread(target=vai).start(); self._guarda.start()

    @Slot()
    def _a_che_punto(self):
        """lo chiede il filo della finestra, ogni tanto"""
        self.avanza.emit(self._quanto)
        if self._esito is not None: self._guarda.stop(); self._chiudi_lavoro()

    @staticmethod
    def _copia(z): q = R.Pezza(QImage(z.img), z.o, z.da); q.ver = z.ver; q._giu = list(z._giu); return q

    def _chiudi_lavoro(self):
        self._occ = False; p, che, i = self._esito; self._esito = None
        if che == "copia" and i is not None: QGuiApplication.clipboard().setImage(i)
        elif che == "foto" and p: self._salvata()
        elif che == "progetto" and p:
            if self._prog != p: v = self._draft(); self.finisci(); shutil.rmtree(v, True); self._path = self._prog = p; self._riscrivi()
            self._salvato = self.st; self._res = False; self._keep()
        self._cambiato(); self.fatto.emit(p, che)

    def _riscrivi(self):
        """da foto a progetto: la bozza cambia posto, i pezzi si riscrivono là"""
        for n, z in self.pezze.items():
            if n != "foto" and not z.img.isNull(): z.da = f"{n}-{next(nome_px)}.png"; z.toppe = []; self._scrivi_px(z.img, z.da)
        self._storia = []; self._pos = 0; b = self._draft(); p = self._path
        def f():
            os.makedirs(b, mode=0o700, exist_ok=True)
            with zipfile.ZipFile(p) as z, z.open("foto") as a, open(b + "/foto", "wb") as o: shutil.copyfileobj(a, o)
        self._coda.put(f); self._avvia()

    @Slot()
    def salvaFoto(self): e, t = self._tipo(); self.esporta(t, 95, 0, self._libero(e))

    @Slot(str, int, int)
    def esportaCome(self, tipo, q, largo): self.esporta(tipo, q, largo, self._libero("." + tipo))

    def esporta(self, tipo, q, largo, p):
        a = self._area(); k = min(largo / a.width(), math.sqrt(R.PUNTI_MAX / (a.width() * a.height()))) if largo > 0 else 1.0; self._lavoro(lambda m, st, dice: (self._scrivi(m.intera(st, a, k, lambda v: dice(v * .9)), p, tipo, q), "foto", None))

    @Slot()
    def copy(self): a = self._area(); self._lavoro(lambda m, st, dice: ("", "copia", m.intera(st, a, 1.0, dice)))

    @Slot(result=str)
    def nomeProgetto(self): return self._prog or self._libero(".ritocca").replace(" ritoccata", "")

    # ── progetto: uno zip con lo stato, i pezzi in PNG e la foto di partenza com'era ──
    @Slot()
    def salvaProgetto(self):
        p = self._prog
        if not p:
            b = os.path.splitext(self._path)[0]; n = 1
            while os.path.lexists(p := f"{b}{'' if n == 1 else f' {n}'}.ritocca"): n += 1
        orig = self._draft() + "/foto" if self._prog else self._path
        def f(m, st, dice):
            t = f"{p}.{os.getpid()}.tmp"; usati = {l[k] for l in st["livelli"] for k in ("px", "masc")} - {None, "foto"}; el = {"foto": {"da": "foto", "o": [0, 0], "f": "c", "toppe": []}}
            try:
                with zipfile.ZipFile(t, "w", zipfile.ZIP_STORED) as z:
                    z.write(orig, "foto")
                    for j, n in enumerate(sorted(usati)):
                        q = m.pezze[n]; el[n] = {"da": "" if q.img.isNull() else n + ".png", "o": list(q.o), "f": "m" if q.img.format() == R.A8 else "c", "toppe": []}
                        if not q.img.isNull(): salva_pezzo(q.img, t + ".png"); z.write(t + ".png", n + ".png"); os.remove(t + ".png")
                        dice((j + 1) / (len(usati) + 1))
                    z.writestr("stato.json", json.dumps({"v": 2, "stato": dict(st, sel=None), "pezze": el}, default=list))
                os.replace(t, p); return p, "progetto", None
            finally:
                for x in (t, t + ".png"):
                    if os.path.exists(x): os.remove(x)
        self._lavoro(f)

    def _leggi_progetto(self, p):
        b = self._draft(); shutil.rmtree(b, True); os.makedirs(b, mode=0o700)
        with zipfile.ZipFile(p) as z:
            v = [i for i in z.infolist() if re.fullmatch(r"foto|stato\.json|p\d+\.png", i.filename)]
            if len(v) > 2000 or sum(i.file_size for i in v) > SCAMPOLO: raise ValueError("troppo grande")
            for i in v:
                with z.open(i) as a, open(f"{b}/{i.filename}", "wb") as o: shutil.copyfileobj(a, o)
        with open(b + "/stato.json", encoding="utf-8") as f: d = json.load(f)
        st = self._da_disco(d, b); os.remove(b + "/stato.json"); return st


# ── motivi per lo sfondo trasparente e per il contorno delle selezioni ──
def _motivo(n, f):
    i = R.vuota(n, n); [i.setPixelColor(x, y, QColor(f(x, y))) for x in range(n) for y in range(n)]; return i
_fatti = {}
def scacchi():
    if "s" not in _fatti: _fatti["s"] = QBrush(_motivo(20, lambda x, y: "#D8E0EA" if (x < 10) != (y < 10) else "#FFFFFF"))
    return _fatti["s"]
def strisce():
    if "t" not in _fatti: _fatti["t"] = QBrush(_motivo(10, lambda x, y: "#101828" if (x + y) % 10 < 5 else "#FFFFFF"))
    return _fatti["t"]


class Miniatura(QQuickPaintedItem):
    """un livello (o la sua maschera) in piccolo, per l'elenco"""
    cambia = Signal()
    def __init__(self, parent=None): super().__init__(parent); self._f = None; self._n = -1; self._m = False; self._v = None
    foglio = Property("QVariant", lambda s: s._f, lambda s, v: s._set("_f", v), notify=cambia)
    chi = Property(int, lambda s: s._n, lambda s, v: s._set("_n", v), notify=cambia)
    masc = Property(bool, lambda s: s._m, lambda s, v: s._set("_m", v), notify=cambia)
    segnale = Property("QVariant", lambda s: 0, lambda s, v: s.update(), notify=cambia)

    def _set(self, k, v): setattr(self, k, v); self.update()

    def paint(self, p):
        f = self._f
        if not f or not f.st: return
        i = next((j for j, l in enumerate(f.st["livelli"]) if l["id"] == self._n), None)
        if i is None: return
        l = f.st["livelli"][i]; a = f._area(); w, h = self.width(), self.height(); k = min(w / a.width(), h / a.height()); r = QRectF((w - a.width() * k) / 2, (h - a.height() * k) / 2, a.width() * k, a.height() * k); ch = (f.mo.firma(dict(f.st, livelli=[dict(l, vis=True)]), 1), a.getRect(), w)
        if not self._v or self._v[0] != ch:
            if self._m: z = f.mo.maschera(l, a, k * 2, max(1, round(a.width() * k * 2)), max(1, round(a.height() * k * 2))); g = QImage(z.size(), R.F); g.fill(QColor("#101828")); b = QImage(z.size(), R.F); b.fill(QColor("white")); R.dipingi(g, "SourceOver", R.dipingi(b, "DestinationIn", z))
            else: g = f.mo.tela(f.st, a, k * 2, solo=i) if l["tipo"] != "segni" else f.mo.tela(dict(f.st, livelli=[dict(l, segni=[dict(m, k="riquadro") if m["k"] == "nascondi" else m for m in l["segni"]])]), a, k * 2)
            self._v = (ch, g)
        p.setRenderHints(R.HINT); c = QPainterPath(); c.addRoundedRect(r, 4, 4); p.setClipPath(c); p.fillRect(r, scacchi()); p.drawImage(r, self._v[1])


class Grafico(QQuickPaintedItem):
    """l'istogramma, con sopra la curva da piegare"""
    cambia = Signal()
    def __init__(self, parent=None): super().__init__(parent); self._f = None; self._c = "t"; self._p = []; self._h = None; self._cc = [QColor("#1F7CF0"), QColor("#DFE8F3")]
    foglio = Property("QVariant", lambda s: s._f, lambda s, v: (setattr(s, "_f", v), v and v.dipinto.connect(s._nuovo), s._nuovo()), notify=cambia)
    canale = Property(str, lambda s: s._c, lambda s, v: (setattr(s, "_c", v), s.update()), notify=cambia)
    punti = Property("QVariantList", lambda s: s._p, lambda s, v: (setattr(s, "_p", v.toVariant() if hasattr(v, "toVariant") else v), s.update()), notify=cambia)
    colori = Property("QVariantList", lambda s: s._cc, lambda s, v: (setattr(s, "_cc", [QColor(x) for x in v]), s.update()), notify=cambia)
    @Slot()
    def _nuovo(self): self._h = None; self.update()

    def paint(self, p):
        f = self._f; w, h = self.width(), self.height(); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(self._cc[1], 1)); [p.drawLine(QPointF(w * i / 4, 0), QPointF(w * i / 4, h)) for i in (1, 2, 3)]; [p.drawLine(QPointF(0, h * i / 4), QPointF(w, h * i / 4)) for i in (1, 2, 3)]
        if f and f.st and f._ultima:
            if not self._h: i = f._ultima; self._h = f._conta(R.scala(i, min(220, i.width()), min(220, i.height())))
            v = [[sum(c[x:x + 4]) for x in range(0, 256, 4)] for c in self._h]; m = max(1, sorted(max(c) for c in v)[1], max(max(c[1:-1]) for c in v)); p.setPen(Qt.PenStyle.NoPen)
            for c, q in zip(v, ("#EC4C4C", "#19B36B", "#1F7CF0")):
                if self._c != "t" and q != {"r": "#EC4C4C", "g": "#19B36B", "b": "#1F7CF0"}[self._c]: continue
                g = QPainterPath(QPointF(0, h)); [g.lineTo(x * w / 63, h - min(1, y / m) * h * .94) for x, y in enumerate(c)]; g.lineTo(w, h); q = QColor(q); q.setAlpha(105); p.setBrush(q); p.drawPath(g)
        if self._p:
            y = R.curva(self._p); g = QPainterPath(QPointF(0, h - y[0] * h)); [g.lineTo(i * w / 255, h - y[i] * h) for i in range(1, 256)]; p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(self._cc[0], 2.4)); p.drawPath(g)


qmlRegisterType(Foglio, "Orbita", 1, 0, "Foglio")
qmlRegisterType(Miniatura, "Orbita", 1, 0, "Miniatura")
qmlRegisterType(Grafico, "Orbita", 1, 0, "Grafico")
