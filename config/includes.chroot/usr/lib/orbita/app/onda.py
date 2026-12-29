"""Onda: registrare e montare l'audio.  Qui il progetto (comandi, annulla, salvataggi); il nastro è in onda/tela.py, i pezzi in onda/pezzi.py, campioni e filtri in onda/suono.py, casse e microfono in onda/casse.py.
Il progetto si salva da solo mentre si lavora in ~/.local/state/orbita/onda; il file .onda (uno zip con dentro anche l'audio) si scrive quando lo si chiede."""
import array, fcntl, hashlib, importlib.util, json, os, re, shutil, sys, threading, time, zipfile

from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot

QUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "onda")
def _pezzo(n):
    if (k := "onda_" + n) not in sys.modules: s = importlib.util.spec_from_file_location(k, os.path.join(QUI, n + ".py")); sys.modules[k] = m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return sys.modules[k]
su = _pezzo("suono"); pz = _pezzo("pezzi"); cs = _pezzo("casse"); HZ = su.HZ; BOZZE = su.STATO
MODELLI = {"voce": [(0, 0)], "podcast": [(0, -.15), (0, .15), (-14, 0)], "canzone": [(0, 0), (-3, -.25), (-3, .25), (-2, 0)], "vuoto": [(0, 0), (0, 0)]}
PESO = 12 << 30                                            # quanto audio può esserci in un file .onda


def js(v): return v.toVariant() if hasattr(v, "toVariant") else v
def scrivi(p, dati):
    """a parte e poi scambia: se va via la corrente resta quello di prima"""
    t = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(t, "wb") as f: f.write(dati); f.flush(); os.fsync(f.fileno())
        os.replace(t, p)
    except OSError:
        if os.path.exists(t): os.remove(t)
        raise
def libero(p):
    b, e = os.path.splitext(p); n = 2
    while os.path.lexists(p): p = f"{b} ({n}){e}"; n += 1
    return p
def timbro(p):
    try: s = os.stat(p); return [s.st_size, s.st_mtime_ns]
    except OSError: return None
def cancella(*pp):
    for p in pp:
        try: os.remove(p)
        except OSError: pass


class Onda(QObject):
    cambiato = Signal(); struttura = Signal(); storia = Signal(); aperto = Signal(); inizioCambiato = Signal(); mosso = Signal(); suona_ = Signal(); lavoroCambiato = Signal(); livelli = Signal(); vista = Signal(); regCambiato = Signal(); fontiCambiate = Signal()
    avviso = Signal(str, str); esportato = Signal(str, str); chiediNome = Signal(); _poi = Signal(object)

    def __init__(self):
        super().__init__(); self._poi.connect(lambda f: f()); self.d = self.vuoto(); self.sel = set(); self.att = 0; self.zona = None; self._pos = 0; self.fonti = {}; self.memo = []; self._aggancio, self._ripeti, self._prima = True, False, False; self._vol = .8
        self.path, self.titolo, self.bozza, self.lucchetto, self._ts = "", "", "", None, None; self._sporco = self._scritto = False; self._via = threading.Lock(); self.prima, self.dopo, self._ch, self._tch = [], [], None, 0; self.inizio = True
        self.coda, self.ora, self._sveglia = [], None, threading.Condition(); self._filo = None; self._chiuso = False; self.giro = None; self.mic = None; self.reg = None; self.prova = None; self._liv = [0.0, 0.0, 0.0]; self._forti = []; self._ing = ""; self._can = 1; self._prog = 0; self._avvisato = False
        self.uscita = cs.casse; self.microfono = cs.Microfono; self.ascolta_ingressi = cs.ingressi
        self._tb = QTimer(self, singleShot=True, interval=1500); self._tb.timeout.connect(self.tieni); self._to = QTimer(self, interval=16); self._to.timeout.connect(self._passo); self._tf = QTimer(self, singleShot=True, interval=350); self._tf.timeout.connect(self._chiedi_filtri)
        self._tg = QTimer(self, singleShot=True, interval=5000); self._tg.timeout.connect(lambda: threading.Thread(target=self.spazza, daemon=True).start()); self._tg.start()

    @staticmethod
    def vuoto(): return {"audio": {}, "tracce": [pz.traccia(tinta=0)]}
    tracce = property(lambda s: s.d["tracce"])
    def scelti(self): return [c for t in self.tracce for c in t["pezzi"] if c["id"] in self.sel]
    def trova(self, i): return next(((t, c) for t in self.tracce for c in t["pezzi"] if c["id"] == i), (None, None))
    def lungo(self, m): a = self.d["audio"].get(m); return a["n"] if a else None
    def durata(self): return max((pz.fine(c) for c in pz.tutti(self.tracce)), default=0)

    # ── storia ──
    def segna(self, chiave=None):
        """prima di ogni cambiamento.  Con la stessa chiave, a breve distanza, è lo stesso gesto (un cursore che scorre)"""
        ora = time.monotonic()
        if chiave and chiave == self._ch and ora - self._tch < 1: self._tch = ora; return
        self._ch, self._tch = chiave, ora; self.prima.append((pz.copia(self.d), set(self.sel))); del self.prima[:-150]; self.dopo.clear()
    def fatto(self, struttura=False):
        ids = {c["id"] for c in pz.tutti(self.tracce)}; self.sel &= ids; self.att = max(0, min(self.att, len(self.tracce) - 1)); self._sporco = self._scritto = True; self._tb.start(); self.cambiato.emit(); self.storia.emit()
        if struttura: self.struttura.emit()
        self._tf.start(); self.aggiorna()
    def rimetti(self, da, a):
        if not da or self.reg: return
        a.append((pz.copia(self.d), set(self.sel))); self.d, self.sel = da.pop(); self._ch = None; self._carica(); self.fatto(True)
    @Slot()
    def annulla(self): self.rimetti(self.prima, self.dopo)
    @Slot()
    def ripeti(self): self.rimetti(self.dopo, self.prima)
    puoAnnullare = Property(bool, lambda s: bool(s.prima), notify=storia); puoRipetere = Property(bool, lambda s: bool(s.dopo), notify=storia); modificato = Property(bool, lambda s: s._sporco, notify=storia)
    nome = Property(str, lambda s: s.titolo or (os.path.splitext(os.path.basename(s.path))[0] if s.path else ""), notify=storia); file = Property(str, lambda s: s.path, notify=storia)
    def _mi(self, v):
        if v: self.ferma(); self.chiudi_prova(); self.tieni(True)
        self.inizio = v; self.inizioCambiato.emit()
    schermataIniziale = Property(bool, lambda s: s.inizio, _mi, notify=inizioCambiato)

    # ── quello che mostrano i pannelli ──
    def _stato(self):
        s = self.scelti(); r = {"n": len(s), "tracce": len(self.tracce), "pezzi": len(pz.tutti(self.tracce)), "durata": self.durata(), "att": self.att, "zona": list(self.zona) if self.zona else [], "memo": len(self.memo)}
        if s:
            c = s[0]; t = self.trova(c["id"])[0]; r.update({k: c[k] for k in ("id", "a", "vol", "e", "u", "ce", "cu")}, dura=c["n"], traccia=t["nome"], nome=c["nome"] or self.d["audio"].get(c["m"], {}).get("nome", ""), fx={"fruscio": 0, "voce": 0, "eq": [0] * 5, "podcast": False, **(c["fx"] or {})}, conFx=bool(c["fx"]), pronto=not c["fx"] or su.nome_fx(c["m"], c["fx"]) in self.fonti, vicini=self._vicini() is not None)
        return r
    stato = Property("QVariantMap", _stato, notify=cambiato)
    elenco = Property("QVariantList", lambda s: [{k: t[k] for k in ("id", "nome", "vol", "bil", "muto", "solo", "tinta")} for t in s.tracce], notify=struttura)
    attiva = Property(int, lambda s: s.att, lambda s, v: (setattr(s, "att", max(0, min(len(s.tracce) - 1, v))), s.cambiato.emit()), notify=cambiato)
    aggancio = Property(bool, lambda s: s._aggancio, lambda s, v: (setattr(s, "_aggancio", v), s.vista.emit()), notify=vista)
    def _mr(self, v): self._ripeti = v; self.vista.emit(); self.aggiorna()
    ripete = Property(bool, lambda s: s._ripeti, _mr, notify=vista)
    def _mp(self, v): self._prima = v; self.vista.emit(); self.fontiCambiate.emit(); self.aggiorna()
    comePrima = Property(bool, lambda s: s._prima, _mp, notify=vista)
    def _mv(self, v): self._vol = max(0.0, min(1.0, v)); self.giro and self.giro.u.volume(self._vol); self.vista.emit()
    volume = Property(float, lambda s: s._vol, _mv, notify=vista)

    # ── l'audio pronto ──
    def _carica(self):
        """apre quello che serve e c'è già; il resto lo rifà dall'originale"""
        for m, a in self.d["audio"].items():
            if m in self.fonti: continue
            try: self.fonti[m] = su.Fonte(m); self._usato(m)
            except (OSError, ValueError, KeyError, EOFError):
                if a.get("orig") and os.path.exists(a["orig"]) and not any(l["chi"] == m for l in self._in_corso()):
                    self.lavora("Leggo «%1»", a["nome"], lambda av, fe, m=m, a=a: su.importa(a["orig"], m, av, fe), lambda r, m=m: self._arrivata(m, r), m)
    def _arrivata(self, m, r):
        if not isinstance(r, Exception):
            try: self.fonti[m] = su.Fonte(m)
            except (OSError, ValueError, KeyError, EOFError): return
            self.fontiCambiate.emit(); self.cambiato.emit(); self.aggiorna()
    @staticmethod
    def _usato(m):
        """segna che serve ancora: spazza() lascia stare quello che si è usato negli ultimi tre giorni"""
        for e in ("pcm", "json", "pic", "src"):
            try: os.utime(su.via(m, e))
            except OSError: pass
    def fonte(self, c):
        """quella da sentire e da disegnare: passata nei filtri se è pronta, e se non si sta ascoltando com'era prima"""
        return (self.fonti.get(su.nome_fx(c["m"], c["fx"])) if c["fx"] and not self._prima else None) or self.fonti.get(c["m"])
    def _chiedi_filtri(self):
        """i filtri si calcolano quando ci si ferma: solo quelli di adesso, gli altri in coda si lasciano perdere"""
        serve = {su.nome_fx(c["m"], c["fx"]): c for c in pz.tutti(self.tracce) if c["fx"]}
        for l in self._in_corso():
            if l["fx"] and l["chi"] not in serve: self._togli_lavoro(l)
        for i, c in serve.items():
            if i in self.fonti or c["m"] not in self.fonti or any(l["chi"] == i for l in self._in_corso()): continue
            if su.pronta(i): self._arrivata(i, None); continue
            self.lavora("Preparo «%1»", c["nome"] or self.d["audio"][c["m"]]["nome"], lambda av, fe, c=pz.copia(c): su.filtra(c["m"], c["fx"], av, fe), lambda r, i=i: self._arrivata(i, r), i, True)

    # ── lavori lunghi, uno alla volta ──
    def _in_corso(self): return ([self.ora] if self.ora else []) + self.coda
    def lavora(self, testo, nome, f, poi, chi="", fx=False):
        """f(avanza, fermo) in un altro filo, poi(risultato o errore) di nuovo qui"""
        with self._sveglia: self.coda.append({"testo": testo, "nome": nome, "f": f, "poi": poi, "chi": chi, "fx": fx, "quanto": 0.0, "via": False}); self._sveglia.notify()
        if not self._filo: self._filo = threading.Thread(target=self._lavora, daemon=True); self._filo.start()
        self.lavoroCambiato.emit()
    def _lavora(self):
        while True:
            with self._sveglia:
                while not self.coda: self._sveglia.wait()
                l = self.ora = self.coda.pop(0)
            def avanza(v, l=l):
                if v - l["quanto"] > .01: l["quanto"] = v; self._poi.emit(self.lavoroCambiato.emit)
            try: r = l["f"](avanza, lambda l=l: l["via"] or self._chiuso)
            except (su.NonSiApre, su.Fermato, OSError) as e: r = e
            except Exception as e: print("onda:", repr(e), file=sys.stderr); r = OSError(str(e))          # noqa: un file strano non deve lasciare la finestra in attesa
            def fine(l=l, r=r):
                if self._chiuso: return
                if isinstance(r, su.NonSiApre): self.avviso.emit(str(r), "")
                elif isinstance(r, OSError): print("onda:", r, file=sys.stderr); self.avviso.emit("Non riesco a salvare: il disco è pieno o la cartella è protetta." if l["chi"] == "salva" else "Non ci sono riuscito: riprova, o prova con un altro file.", "")
                l["poi"](r); self.lavoroCambiato.emit()
            with self._sveglia: self.ora = None
            self._poi.emit(fine)
    def _togli_lavoro(self, l):
        l["via"] = True
        with self._sveglia:
            if l in self.coda: self.coda.remove(l)
        self.lavoroCambiato.emit()
    @Slot()
    def fermaLavoro(self):
        for l in self._in_corso():
            self._togli_lavoro(l)
            if l["fx"]:                                      # fermare un filtro è come toglierlo
                for c in pz.tutti(self.tracce):
                    if c["fx"] and su.nome_fx(c["m"], c["fx"]) == l["chi"]: c["fx"] = None
        self.fatto()
    occupato = Property(bool, lambda s: any(l["chi"] == "salva" for l in s._in_corso()), notify=lavoroCambiato)
    lavoro = Property("QVariantMap", lambda s: {"testo": (l := (s._in_corso() or [{"testo": "", "nome": "", "quanto": 0}])[0])["testo"], "nome": l["nome"], "quanto": l["quanto"], "altri": max(0, len(s._in_corso()) - 1)}, notify=lavoroCambiato)

    # ── ascoltare ──
    def piano(self):
        """il montaggio, pronto per il mescolatore"""
        solo = any(t["solo"] for t in self.tracce); out = []
        for i, t in enumerate(self.tracce):
            if t["muto"] or (solo and not t["solo"]): out.append((0.0, 0.0, [])); continue
            v, b = su.lin(t["vol"]) if t["vol"] > -60 else 0.0, t["bil"]
            out.append((v * min(1, 1 - b), v * min(1, 1 + b), [(c["a"], c["n"], c["da"], f, su.lin(c["vol"]), c["e"], c["ce"], c["u"], c["cu"]) for c in t["pezzi"] if (f := self.fonte(c))]))
        return su.Mescola(out)
    def _giro_di(self): return self.zona if self._ripeti and self.zona else (0, self.durata()) if self._ripeti and self.durata() else None
    def aggiorna(self):
        if self.giro: self.giro.cambia(self.piano(), None if self.reg else max(self.durata(), 1), None if self.reg else self._giro_di())
    def _passo(self):
        if not self.giro: return
        p, l, r, forti = self.giro.passo(); self._forti = forti
        if p != self._pos: self._pos = p; self.mosso.emit()
        self._livello(l, r)
        if self.giro.finito and not self.reg: self.ferma()
    def _livello(self, l, r): k = .82; self._liv = [max(l, self._liv[0] * k), max(r, self._liv[1] * k), max(l, r, self._liv[2])]; self.livelli.emit()
    livello = Property("QVariantList", lambda s: [round(su.db(max(v, 1e-6)), 1) for v in s._liv], notify=livelli); forti = Property("QVariantList", lambda s: s._forti, notify=livelli)
    @Slot()
    def scordaPicco(self): self._liv[2] = 0.0; self.livelli.emit()
    @Slot()
    def suona(self):
        if self.giro or self.reg: return self.ferma()
        d = self.durata()
        if not d: self.avviso.emit("Non c'è ancora niente da ascoltare.", ""); return
        g = self._giro_di(); p = g[0] if g and not g[0] <= self._pos < g[1] else 0 if self._pos >= d else self._pos; self._parti(p, d, g)
    def _parti(self, p, fine, giro):
        self.chiudi_prova(); u = self.uscita(); u.volume(self._vol); self._liv[2] = 0.0
        if u.muta and not self._avvisato: self._avvisato = True; self.avviso.emit("Non trovo casse né cuffie: il cursore va, ma non si sente niente.", "")
        self.giro = cs.Giro(u, self.piano(), p, fine, giro, su.intreccia); self._to.start(); self.suona_.emit()
    @Slot()
    def ferma(self):
        if self.reg: self.smetti(); return
        if not self.giro: return
        self.giro.ferma(); self.giro = None; self._to.stop(); self._forti = []; self._liv = [0.0, 0.0, self._liv[2]]; self.livelli.emit(); self.suona_.emit()
    inAscolto = Property(bool, lambda s: s.giro is not None and not s.reg, notify=suona_)
    def vai(self, p):
        p = max(0, min(pz.LUNGO, int(p)))
        if self.reg: return
        va = self.giro is not None; va and self.ferma(); self._pos = p; self.mosso.emit()
        if va: self.suona()
    @Slot(float)
    def vaiA(self, p): self.vai(p)
    @Slot(int)
    def salta(self, v):
        """al bordo di pezzo prima o dopo il cursore"""
        l = sorted({0, *(x for c in pz.tutti(self.tracce) for x in (c["a"], pz.fine(c)))}); q = [x for x in l if (x > self._pos if v > 0 else x < self._pos)]
        if q: self.vai(q[0] if v > 0 else q[-1])
    punto = Property(float, lambda s: float(s._pos), notify=mosso)

    # ── montare ──
    @Slot(str)
    def fai(self, cosa):
        if self.reg: return
        f = getattr(self, "_f_" + cosa, None)
        if f: f()
    def _f_dividi(self):
        """i pezzi scelti; se il cursore non ne tocca nessuno, quelli della traccia attiva"""
        p = self._pos; tocca = lambda c: c["a"] < p < pz.fine(c); ids = {c["id"] for c in self.scelti() if tocca(c)} or {c["id"] for c in self.tracce[self.att]["pezzi"] if tocca(c)}
        if not ids: self.avviso.emit("Metti il cursore sopra un pezzo, poi dividilo.", ""); return
        self.segna(); self.sel = {x for t in self.tracce for x in pz.taglia(t, p, ids)}; self.fatto()
    def _dove_zona(self): s = {id(t) for t in self.tracce for c in t["pezzi"] if c["id"] in self.sel}; return [t for t in self.tracce if id(t) in s] or self.tracce
    def _f_elimina(self, chiudi=False):
        if self.zona:
            a, b = self.zona; self.segna()
            for t in self._dove_zona(): pz.togli_zona(t, a, b); chiudi and pz.chiudi_spazio(t, a, b)
            self.zona = None
            if chiudi: self._pos = a; self.mosso.emit()
        elif self.sel:
            self.segna()
            for t in self.tracce:
                for c in sorted((c for c in t["pezzi"] if c["id"] in self.sel), key=lambda c: -c["a"]):
                    t["pezzi"].remove(c); chiudi and pz.chiudi_spazio(t, c["a"], pz.fine(c))
                pz.sistema(t)
            self.sel = set()
        else: return
        self.fatto()
    def _f_eliminaChiudi(self): self._f_elimina(True)
    def _f_copia(self):
        l = []
        if self.zona:
            a, b = self.zona; q = {id(t) for t in self._dove_zona()}
            for i, t in enumerate(self.tracce):
                if id(t) in q: x = pz.copia(t); pz.taglia(x, a); pz.taglia(x, b); l += [(i, c) for c in x["pezzi"] if c["a"] >= a and pz.fine(c) <= b]
        else: l = [(i, pz.copia(c)) for i, t in enumerate(self.tracce) for c in t["pezzi"] if c["id"] in self.sel]; a = min((c["a"] for _, c in l), default=0)
        if l: self.memo = [(i - l[0][0], c["a"] - a, c, self.d["audio"][c["m"]]) for i, c in l]; self.cambiato.emit()
        return bool(l)
    def _f_taglia(self):
        if self._f_copia(): self._f_elimina()
    def _f_incolla(self, dove=None):
        if not self.memo: return
        self.segna(); p = self._pos if dove is None else dove; self.sel = set(); z = p
        for i, a, c, au in self.memo:
            while self.att + i >= len(self.tracce): self.tracce.append(pz.traccia(tinta=len(self.tracce) % 6))
            c = {**pz.copia(c), "id": pz.nid(), "a": p + a}; self.d["audio"].setdefault(c["m"], au); pz.posa(self.tracce[max(0, self.att + i)], [c]); self.sel.add(c["id"]); z = max(z, pz.fine(c))
        self._carica(); self._pos = z; self.mosso.emit(); self.fatto(True)
    def _f_duplica(self):
        s = self.scelti()
        if not s: return
        self.segna(); w = max(pz.fine(c) for c in s) - min(c["a"] for c in s); nuovi = set()
        for t in self.tracce:
            for c in [c for c in t["pezzi"] if c["id"] in self.sel]: d = {**pz.copia(c), "id": pz.nid(), "a": c["a"] + w}; pz.posa(t, [d]); nuovi.add(d["id"])
        self.sel = nuovi; self.fatto()
    def _f_tutto(self): self.sel = {c["id"] for c in pz.tutti(self.tracce)}; self.zona = None; self.cambiato.emit()
    def _f_niente(self): self.sel = set(); self.zona = None; self.cambiato.emit(); self.aggiorna()
    def _vicini(self):
        """i due pezzi attaccati da incrociare: quelli scelti, o quello scelto e chi lo tocca dopo (o prima)"""
        s = self.scelti()
        if not s or len(s) > 2: return None
        t = self.trova(s[0]["id"])[0]; l = t["pezzi"]; tocca = lambda x, y: abs(pz.fine(x) - y["a"]) <= 2
        if len(s) == 2: s.sort(key=lambda c: c["a"]); return (t, *s) if s[1] in l and tocca(*s) else None
        return next(((t, x, y) for x, y in ((s[0], y) for y in l if y is not s[0]) if tocca(x, y)), None) or next(((t, x, s[0]) for x in l if x is not s[0] and tocca(x, s[0])), None)
    def _f_incrocia(self):
        v = self._vicini()
        if not v: self.avviso.emit("Scegli due pezzi attaccati, uno dopo l'altro sulla stessa traccia.", ""); return
        self.segna()
        if not pz.incrocia(*v, HZ, self.lungo): self.prima.pop(); self.storia.emit(); self.avviso.emit("Oltre il taglio non c'è altro audio da incrociare: accorcia un po' i due pezzi, o sovrapponili trascinandoli.", ""); return
        self.fatto()
    def _f_pieno(self):
        """porta il punto più forte a -1 dB"""
        l = [(c, f.picchi.massimo(c["da"], c["n"])) for c in self.scelti() if (f := self.fonte(c))]
        if l: self.segna(); [c.update(vol=round(max(-60, min(24, -1 - su.db(v))), 1)) for c, v in l if v > 0]; self.fatto()
    @Slot(str, "QVariant")
    def metti(self, k, v):
        """una proprietà dei pezzi scelti"""
        v = js(v); s = self.scelti()
        if not s or self.reg: return
        self.segna("metti" + k)
        for c in s:
            if k == "vol": c["vol"] = round(max(-60.0, min(24.0, float(v))), 1)
            elif k in ("e", "u"): c[k] = max(0, min(int(v), c["n"] - c["u" if k == "e" else "e"])); c["x" + k] = False
            elif k in ("ce", "cu"): c[k] = int(v)
            elif k == "nome": c["nome"] = str(v)[:120]
        if k == "a": w = max(0, int(v)) - s[0]["a"]; self._sposta(w, 0)
        if k == "n": s[0]["n"] = max(1, min(int(v), self.lungo(s[0]["m"]) - s[0]["da"]))
        for t in self.tracce: pz.sistema(t)
        self.fatto()
    def _sposta(self, w, su_giu):
        """sposta gli scelti di w campioni e di tante tracce; torna quanto si è potuto"""
        dove = [(i, c) for i, t in enumerate(self.tracce) for c in t["pezzi"] if c["id"] in self.sel]
        if not dove: return
        w = max(w, -min(c["a"] for _, c in dove)); g = max(-min(i for i, _ in dove), min(len(self.tracce) - 1 - max(i for i, _ in dove), su_giu))
        for i, c in dove: self.tracce[i]["pezzi"].remove(c)
        for t in self.tracce: pz.sistema(t)
        for i, c in dove: c["a"] += w; pz.posa(self.tracce[i + g], [c])
    @Slot(float)
    def spingi(self, w):
        if self.sel and not self.reg: self.segna("spingi"); self._sposta(int(w), 0); self.fatto()
    @Slot(int)
    def passaA(self, v):
        """sceglie il pezzo dopo (o prima) sulla traccia attiva"""
        l = self.tracce[self.att]["pezzi"]
        if not l: return
        q = next((i for i, c in enumerate(l) if c["id"] in self.sel), None); i = (0 if v > 0 else len(l) - 1) if q is None else max(0, min(len(l) - 1, q + v)); self.sel = {l[i]["id"]}; self.vai(l[i]["a"]); self.cambiato.emit()

    # ── pulire ──
    @Slot(str, "QVariant")
    def filtro(self, k, v):
        s = self.scelti()
        if not s or self.reg: return
        v = js(v); self.segna("fx" + k)
        for c in s: x = {**(c["fx"] or {}), k: v} if k != "niente" else None; c["fx"] = su.pulito(x)
        self._prima = False; self.vista.emit(); self.fatto()
    @Slot(float, float)
    def togliSilenzi(self, minimo, respiro):
        """dai pezzi scelti toglie i momenti vuoti più lunghi di «minimo» secondi, lasciandone un po' (respiro) per parte, e accosta quello che resta"""
        s = [(t["id"], c["id"], f.id, c["da"], c["n"]) for t in self.tracce for c in t["pezzi"] if c["id"] in self.sel and (f := self.fonte(c))]; r = int(respiro * HZ)
        if not s or self.reg: return
        def poi(x):
            if isinstance(x, Exception): return
            fatti = tolto = 0; prima = False
            for (_, ci, _, da, n), l in zip(s, x):
                t, c = self.trova(ci); z = [(a + (r if a else 0), b - (r if b < n else 0)) for a, b in l]; z = [(a, b) for a, b in z if b - a > HZ // 50]
                if not c or (c["da"], c["n"]) != (da, n) or not z or sum(b - a for a, b in z) >= n: continue
                if not prima: self.segna(); prima = True
                nati = {ci}
                for a, b in sorted(z, reverse=True):
                    p = c["a"] + a; e = p + b - a; nati |= set(pz.taglia(t, p, nati)); nati |= set(pz.taglia(t, e, nati))
                    t["pezzi"] = [q for q in t["pezzi"] if not (q["id"] in nati and q["a"] >= p and pz.fine(q) <= e)]; pz.chiudi_spazio(t, p, e); fatti += 1; tolto += b - a
                for q in t["pezzi"]:                          # un soffio di dissolvenza a ogni giunta, contro gli schiocchi
                    if q["id"] in nati: q["e"], q["u"] = max(q["e"], min(240, q["n"] // 4)), max(q["u"], min(240, q["n"] // 4))
                self.sel |= nati
            if fatti: self.fatto(); self.avviso.emit("Tolti %1 di silenzio", f"{tolto / HZ:.1f} s")
            else: self.avviso.emit("Non ho trovato silenzi da togliere.", "")
        self.lavora("Cerco i silenzi di «%1»", self._stato()["nome"], lambda av, fe: [su.silenzi(f, da, n, max(.1, minimo)) for _, _, f, da, n in s], poi, "silenzi")

    # ── tracce ──
    @Slot(str, str, "QVariant")
    def traccia(self, i, k, v):
        t = next((t for t in self.tracce if t["id"] == i), None); v = js(v)
        if not t: return
        self.segna("traccia" + i + k); t[k] = {"nome": lambda: str(v)[:60], "vol": lambda: round(max(-60.0, min(12.0, float(v))), 1), "bil": lambda: round(max(-1.0, min(1.0, float(v))), 2), "muto": lambda: bool(v), "solo": lambda: bool(v), "tinta": lambda: int(v) % 6}[k](); self.fatto(True)
    @Slot(str)
    def nuovaTraccia(self, nome=""): self.segna(); self.tracce.insert(self.att + 1, pz.traccia(nome, tinta=len(self.tracce) % 6)); self.att += 1; self.fatto(True)
    @Slot(str)
    def togliTraccia(self, i):
        if self.reg: return
        self.segna(); self.d["tracce"] = [t for t in self.tracce if t["id"] != i] or [pz.traccia()]; self.fatto(True)
    @Slot(str, int)
    def spostaTraccia(self, i, v):
        l = self.tracce; k = next((j for j, t in enumerate(l) if t["id"] == i), 0)
        if 0 <= k + v < len(l) and not self.reg: self.segna(); l.insert(k + v, l.pop(k)); self.att = k + v; self.fatto(True)

    # ── portare dentro l'audio ──
    @Slot("QVariantList")
    @Slot("QVariantList", float, int)
    def importa(self, pp, a=-1.0, tr=-1):
        """ogni file diventa un pezzo: sulla traccia indicata se c'è posto, se no su una nuova"""
        for n, p in enumerate(js(pp)):
            p = os.path.abspath(p); ts = timbro(p); nome = os.path.splitext(os.path.basename(p))[0][:120]
            if not ts or not os.path.isfile(p): self.avviso.emit("Non riesco ad aprire questo file.", ""); continue
            m = "a" + hashlib.sha256(f"{os.path.realpath(p)}|{ts}".encode()).hexdigest()[:20]; q = self._prog
            def poi(r, m=m, p=p, ts=ts, nome=nome, n=n, q=q):
                if isinstance(r, Exception) or self._prog != q: return      # intanto si è passati a un altro progetto
                self._arrivata(m, r)
                if m not in self.fonti: return
                au = {"nome": nome, "orig": p, "ts": ts, "est": os.path.splitext(p)[1].lower()[:6], "n": self.fonti[m].n}; self._metti_pezzo(m, au, self._pos if a < 0 else int(a), self.att if tr < 0 else tr + n, nome)
                with open(su.via(m, "json"), encoding="utf-8") as f: rotto = json.load(f).get("rotto")
                if rotto: self.avviso.emit("«%1» è rovinato in un punto: ho preso quello che si leggeva.", nome)
            if m in self.fonti or su.pronta(m): poi(None)
            else: self.lavora("Leggo «%1»", nome, lambda av, fe, p=p, m=m: su.importa(p, m, av, fe), poi, m)
    def _metti_pezzo(self, m, au, a, tr, nome):
        self.segna(); self.d["audio"][m] = au; tr = max(0, min(tr, len(self.tracce) - 1)); c = pz.pezzo(m, 0, a, au["n"], nome)
        if not pz.libera(self.tracce[tr], a, c["n"]):
            tr = next((i for i in range(tr + 1, len(self.tracce)) if not self.tracce[i]["pezzi"]), None)
            if tr is None: self.tracce.append(pz.traccia(tinta=len(self.tracce) % 6)); tr = len(self.tracce) - 1
        pz.posa(self.tracce[tr], [c]); self.att = tr; self.sel = {c["id"]}; self.zona = None; self.fatto(True); self.vista.emit(); return c

    # ── registrare ──
    @Slot(result="QVariantList")
    def ingressi(self): return [list(x) for x in self.ascolta_ingressi()]
    ingresso = Property(str, lambda s: s._ing, lambda s, v: (setattr(s, "_ing", v), s.regCambiato.emit(), s.prova and s.provaMicrofono()), notify=regCambiato)
    canali = Property(int, lambda s: s._can, lambda s, v: (setattr(s, "_can", 2 if v == 2 else 1), s.regCambiato.emit()), notify=regCambiato)
    registra = Property(bool, lambda s: s.reg is not None, notify=regCambiato); inProva = Property(bool, lambda s: s.prova is not None, notify=regCambiato)
    regInfo = Property("QVariantMap", lambda s: {"a": s.reg["a"], "n": s.reg["n"], "att": s.reg["tr"]} if s.reg else {}, notify=mosso)
    @Slot(result=bool)
    def provaMicrofono(self):
        """solo il livello, senza scrivere niente"""
        self.chiudi_prova()
        if self.reg: return False
        self.ferma()
        def arriva(x): v = max(max(x), -min(x)) / 32768; self._livello(v, v)
        try: self.prova = self.microfono(self._ing, 1, arriva)
        except cs.NienteMicrofono as e: self.avviso.emit(str(e), ""); return False
        self.regCambiato.emit(); return True
    @Slot()
    def chiudi_prova(self):
        if self.prova: self.prova.ferma(); self.prova = None; self._liv = [0.0] * 3; self.livelli.emit(); self.regCambiato.emit()
    @Slot(bool)
    def incidi(self, ascolta=True):
        """registra dal cursore in poi; con «ascolta» intanto suona quello che c'è già"""
        if self.reg: return self.smetti()
        self.ferma(); self.chiudi_prova()
        try:
            os.makedirs(su.AUDIO, mode=0o700, exist_ok=True); su.spazio(su.AUDIO, 60e6); i = "r" + pz.nid() + pz.nid(); t = self.tracce[self.att]
            if any(pz.fine(c) > self._pos for c in t["pezzi"]): j = next((j for j, x in enumerate(self.tracce) if not any(pz.fine(c) > self._pos for c in x["pezzi"])), None)      # sopra a qualcosa non si registra: si passa a una traccia libera
            else: j = self.att
            f = open(su.via(i, "tmp"), "wb", buffering=0); mic = None
            try: mic = self.microfono(self._ing, self._can, self._arriva)
            finally:
                if not mic: f.close(); cancella(su.via(i, "tmp"))
        except cs.NienteMicrofono as e: self.avviso.emit(str(e), ""); return
        except su.NonSiApre as e: self.avviso.emit(str(e), ""); return
        except OSError: self.avviso.emit("Non riesco a scrivere sul disco: è pieno o protetto.", ""); return
        self.segna()
        if j is None: self.tracce.append(pz.traccia(tinta=len(self.tracce) % 6)); j = len(self.tracce) - 1
        self.att = j; self.sel = set(); self.reg = {"id": i, "f": f, "a": self._pos, "n": 0, "tr": j, "can": self._can, "pi": su.Picchi(self._can), "t": time.monotonic(), "zitto": True, "detto": False, "suona": bool(ascolta and any(pz.fine(c) > self._pos for c in pz.tutti(self.tracce)))}; self.mic = mic
        scrivi(su.via(i, "reg"), json.dumps({"id": i, "can": self._can, "a": self._pos, "traccia": self.tracce[j]["id"], "bozza": self.bozza}).encode()); self._scritto = True; self.tieni(True)
        if self.reg["suona"]: self._parti(self._pos, None, None)
        self._tr = QTimer(self, interval=1000); self._tr.timeout.connect(self._veglia); self._tr.start(); self.struttura.emit(); self.cambiato.emit(); self.storia.emit(); self.regCambiato.emit(); self.suona_.emit()
    def _arriva(self, x):
        r = self.reg
        if not r: return
        try: r["f"].write(x.tobytes())
        except OSError: r["pieno"] = True; QTimer.singleShot(0, self.smetti); return
        r["pi"].aggiungi(x); r["n"] += len(x) // r["can"]; v = max(max(x), -min(x)); r["zitto"] = r["zitto"] and v < 20
        if not r["suona"]: self._pos = r["a"] + r["n"]
        self._livello(v / 32768, v / 32768); self.mosso.emit()
    def _veglia(self):
        r = self.reg
        if not r: return
        s = time.monotonic() - r["t"]
        if not r["n"] and s > 3: self.avviso.emit("Il microfono non manda niente: controlla che sia collegato e acceso.", ""); self.smetti()
        elif r["zitto"] and s > 4 and not r["detto"]: r["detto"] = True; self.avviso.emit("Non sento niente: il microfono è muto?", "")
        elif shutil.disk_usage(su.AUDIO).free < su.POSTO: r["pieno"] = True; self.smetti()
        elif r["n"] > su.ORE * 3600 * HZ: self.smetti()
    @Slot()
    def smetti(self):
        r, self.reg = self.reg, None
        if not r: return
        self._tr.stop(); self.mic.ferma(); self.mic = None; r["f"].close()
        if self.giro: self.ferma()
        if r["n"] < HZ // 20: cancella(su.via(r["id"], "tmp"), su.via(r["id"], "reg")); self.d, self.sel = self.prima.pop(); self.struttura.emit(); self.regCambiato.emit(); self.suona_.emit(); self.cambiato.emit(); self.storia.emit(); return
        self._chiudi_reg(r["id"], r["pi"], r["n"], r["can"], r["a"], self.tracce[r["tr"]]); self._pos = r["a"] + r["n"]; self._liv = [0.0, 0.0, self._liv[2]]; self.mosso.emit(); self.livelli.emit(); self.regCambiato.emit(); self.suona_.emit()
        if r.get("pieno"): self.avviso.emit("Il disco è quasi pieno: ho fermato la registrazione. Quello che c'era è salvo.", "")
    def _chiudi_reg(self, i, pi, n, can, a, t):
        su.chiudi_fonte(i, pi, n, can, "h"); self.fonti[i] = su.Fonte(i); nome = time.strftime("%H.%M"); self.d["audio"][i] = {"nome": nome, "orig": "", "ts": None, "est": ".flac", "n": n}; c = pz.pezzo(i, 0, a, n, nome); pz.posa(t, [c]); self.sel = {c["id"]}; self.fatto(True); self.tieni(True); cancella(su.via(i, "reg"))
    def _ripesca(self):
        """una registrazione interrotta (corrente, un guasto): quello che era già sul disco torna al suo posto"""
        try: nomi = [n for n in os.listdir(su.AUDIO) if n.endswith(".reg")]
        except OSError: return
        for n in nomi:
            try:
                with open(os.path.join(su.AUDIO, n), encoding="utf-8") as f: x = json.load(f)
                if x["bozza"] != self.bozza or x["id"] + ".reg" != n: continue
                can = 2 if x["can"] == 2 else 1; q = 2 * can; p = su.via(x["id"], "tmp"); tot = os.path.getsize(p) // q
                if tot < HZ // 20: cancella(p, os.path.join(su.AUDIO, n)); continue
                pi = su.Picchi(can)
                with open(p, "rb") as f:
                    while b := f.read(1 << 20): y = array.array("h"); y.frombytes(b[:len(b) // q * q]); pi.aggiungi(y)
                self._chiudi_reg(x["id"], pi, tot, can, (a := max(0, int(x["a"]))), self._dove_ripescare(x["traccia"], a, tot)); self.avviso.emit("Ho ritrovato una registrazione rimasta a metà: è al suo posto.", "")
            except (OSError, ValueError, KeyError, TypeError) as e: print("onda, ripesca:", repr(e), file=sys.stderr)

    def _dove_ripescare(self, i, a, n):
        t = next((t for t in self.tracce if t["id"] == i), None)
        if not t or not pz.libera(t, a, n): self.tracce.append(t := pz.traccia(tinta=len(self.tracce) % 6))
        return t

    # ── aprire, tenere, salvare ──
    def _bozza(self, i):
        """prende la bozza per sé: se è aperta in un'altra finestra se ne comincia una nuova"""
        os.makedirs(su.AUDIO, mode=0o700, exist_ok=True)
        if self.lucchetto: self.lucchetto.close(); self.lucchetto = None
        for x in (i, "n" + pz.nid()):
            f = open(os.path.join(BOZZE, x + ".lucchetto"), "w")
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); self.lucchetto, self.bozza = f, x; return x == i
            except OSError: f.close()
        return False
    def comincia(self, d, path="", titolo="", sporco=False, bozza="", ts=None):
        self.ferma(); self.chiudi_prova(); self._prog += 1; self.d = d; self.prima, self.dopo, self._ch = [], [], None; self.sel, self.zona, self.att, self._pos, self._prima = set(), None, 0, 0, False; self.fonti = {}; self.path, self.titolo, self._ts = path, titolo, ts or (timbro(path) if path else None)
        bene = self._bozza(bozza or (self.chiave(path) if path else "n" + pz.nid())); self._sporco = sporco; self._scritto = not bene
        if path: self.ricorda(path)
        self._carica(); self._tf.start(); self.inizio = False
        for s in (self.inizioCambiato, self.cambiato, self.struttura, self.storia, self.vista, self.mosso, self.fontiCambiate, self.aperto): s.emit()
        if not bene: self.path, self.titolo = "", titolo or os.path.splitext(os.path.basename(path))[0]; self.storia.emit(); self.avviso.emit("Questo progetto è già aperto in un'altra finestra: qui lavori su una copia.", "")
        else: self._ripesca()
        persi = [a["nome"] for m, a in d["audio"].items() if m not in self.fonti and not any(l["chi"] == m for l in self._in_corso())]
        if persi: self.avviso.emit("Non trovo più «%1»: al suo posto c'è silenzio.", persi[0])
    @staticmethod
    def chiave(p): return "f" + hashlib.sha256(os.path.realpath(p).encode()).hexdigest()[:20]
    @Slot(str, str, "QVariantList")
    def modello(self, k, titolo, nomi):
        self.tieni(True); nomi = js(nomi); self.comincia({"audio": {}, "tracce": [pz.traccia(nomi[i] if i < len(nomi) else "", v, b, i) for i, (v, b) in enumerate(MODELLI[k])]}, titolo=titolo)
    @Slot(str)
    def apri(self, p): self.apriTutti([p])
    @Slot("QVariantList")
    def apriTutti(self, pp):
        """un progetto si apre; un audio va in un progetto nuovo (o in quello aperto)"""
        pp = [os.path.abspath(p) for p in js(pp)]; pr = next((p for p in pp if p.lower().endswith(".onda") or os.path.dirname(p) == BOZZE), None)
        if self.reg: self.avviso.emit("Prima ferma la registrazione.", ""); return
        if not pr:
            if self.inizio: self.tieni(True); self.comincia(self.vuoto(), titolo=os.path.splitext(os.path.basename(pp[0]))[0][:120] if pp else "")
            self.importa(pp); return
        self.tieni(True)
        if os.path.dirname(pr) == BOZZE: return self._riprendi(pr)
        b = os.path.join(BOZZE, self.chiave(pr) + ".json")
        if os.path.exists(b):
            try:
                with open(b, encoding="utf-8") as f: x = json.load(f)
                if x["ts"] == timbro(pr): return self._riprendi(b, x)
                os.replace(b, os.path.join(BOZZE, f"n{pz.nid()}.json"))        # il file è cambiato da un'altra parte: la bozza resta fra i lavori da riprendere
            except (OSError, ValueError, KeyError): pass
        self.lavora("Apro «%1»", os.path.basename(pr), lambda av, fe: self._scarta(pr, av, fe), lambda r: None if isinstance(r, Exception) else self.comincia(r, pr), "apri")
    @staticmethod
    def _progetto(d, audio):
        t = pz.leggi(d.get("tracce") if isinstance(d, dict) else None, lambda m: audio[m]["n"] if m in audio else None); usati = {c["m"] for c in pz.tutti(t)}
        for c in pz.tutti(t): c["fx"] = su.pulito(c["fx"])
        return {"audio": {m: a for m, a in audio.items() if m in usati}, "tracce": t or [pz.traccia()]}
    def _scarta(self, p, av, fe):
        """legge un file .onda: i nomi scritti dentro non diventano mai posti sul disco"""
        try:
            with zipfile.ZipFile(p) as z:
                i = z.getinfo("onda.json")
                if i.file_size > 30e6: raise ValueError
                d = json.loads(z.read(i)); audio, nuovi = {}, {}; l = [(m, a) for m, a in d["audio"].items() if isinstance(a, dict)][:2000]; os.makedirs(su.AUDIO, mode=0o700, exist_ok=True); peso = sum(z.getinfo(a["file"]).file_size for _, a in l)
                if peso > PESO: raise su.NonSiApre("Questo progetto è troppo grande per Onda.")
                su.spazio(su.AUDIO, peso)
                for k, (m, a) in enumerate(l):
                    e = z.getinfo(a["file"]); est = os.path.splitext(a["file"])[1].lower(); est = est if est in su.TIPI else ".flac"; n = "z" + hashlib.sha256(f"{e.CRC}|{e.file_size}|{a.get('n')}".encode()).hexdigest()[:20]; o = su.via(n, "src"); resta = e.file_size
                    if not os.path.exists(o):
                        with z.open(e) as f, open(o + ".tmp", "wb") as g:
                            while resta > 0 and (b := f.read(min(resta, 1 << 20))):
                                if fe(): raise su.Fermato()
                                g.write(b); resta -= len(b)
                        os.replace(o + ".tmp", o)
                    if not su.pronta(n): su.importa(o, n, lambda v: av((k + v) / len(l)), fe)
                    with open(su.via(n, "json"), encoding="utf-8") as f: vero = json.load(f)["n"]
                    nuovi[m] = n; audio[n] = {"nome": str(a.get("nome") or "")[:120], "orig": o, "ts": timbro(o), "est": est, "n": vero}
                for t in d["tracce"]:
                    t["pezzi"] = [{**c, "m": nuovi.get(c.get("m"), "")} for c in t["pezzi"] if isinstance(c, dict)]
                return self._progetto(d, audio)
        except (zipfile.BadZipFile, KeyError, ValueError, TypeError, AttributeError, RuntimeError, NotImplementedError, EOFError, RecursionError): raise su.NonSiApre("Questo progetto non si apre: il file è rovinato o non è di Onda.") from None
    def _riprendi(self, b, x=None):
        try:
            if x is None:
                with open(b, encoding="utf-8") as f: x = json.load(f)
            d = self._progetto(x["d"], {m: a for m, a in x["d"]["audio"].items() if re.fullmatch(r"[a-z][0-9a-f]{8,40}", m) and isinstance(a["n"], int)})
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError): self.avviso.emit("Non riesco ad aprire questo file.", ""); return
        self.comincia(d, x.get("path", ""), x.get("titolo", ""), True, os.path.basename(b)[:-5], x.get("ts"))
    def _mini(self, k=48):
        """il profilo dell'audio, per l'elenco dei lavori"""
        d = max(1, self.durata()); l = [0.0] * k
        for c in pz.tutti(self.tracce):
            if f := self.fonti.get(c["m"]):
                for i in range(int(c["a"] * k / d), min(k, int(pz.fine(c) * k / d) + 1)): a, z = max(c["a"], i * d // k), min(pz.fine(c), (i + 1) * d // k); l[i] = max(l[i], f.picchi.massimo(c["da"] + a - c["a"], z - a) if z > a else 0)
        return [round(v, 2) for v in l]
    def _scrivi_bozza(self, d, b, testa):
        with self._via:
            try: scrivi(os.path.join(BOZZE, b + ".json"), json.dumps({**testa, "quando": time.time(), "d": d}, separators=(",", ":")).encode())
            except (OSError, TypeError, ValueError) as e: print("onda, bozza:", e, file=sys.stderr); self._poi.emit(lambda: self.avviso.emit("Il salvataggio automatico non riesce: il disco è pieno?", ""))
    @Slot()
    def tieni(self, subito=False):
        """il salvataggio automatico"""
        self._tb.stop()
        if not self._scritto or not self.bozza or not (pz.tutti(self.tracce) or self.path or self.reg): return
        self._scritto = False; a = (pz.copia(self.d), self.bozza, {"path": self.path, "ts": self._ts, "titolo": self.titolo, "durata": self.durata(), "mini": self._mini()})
        if subito: self._scrivi_bozza(*a)
        else: threading.Thread(target=self._scrivi_bozza, args=a).start()
    def chiudi(self):
        self.ferma(); self.chiudi_prova(); self.tieni(True); self._chiuso = True; self.spazza() if not self._tg.isActive() else None; f = time.time() + 2
        while self.ora and time.time() < f: time.sleep(.02)
        if self.lucchetto:
            if not os.path.exists(os.path.join(BOZZE, self.bozza + ".json")): cancella(self.lucchetto.name)
            self.lucchetto.close(); self.lucchetto = None
    def spazza(self):
        """butta l'audio che nessun lavoro da riprendere usa più (gli originali sono altrove, o dentro i file .onda)"""
        try:
            tieni = {m for _, a in self._tutte_bozze() for m in a["d"]["audio"]} | set(self.d["audio"]); vecchio = time.time() - 3 * 86400
            for n in os.listdir(su.AUDIO):
                p = os.path.join(su.AUDIO, n); i = re.split(r"[-.]", n)[0]
                if i not in tieni and not os.path.exists(su.via(i, "reg")) and os.path.getmtime(p) < vecchio: cancella(p)
        except (OSError, ValueError, KeyError, TypeError): pass
    @staticmethod
    def _tutte_bozze():
        try: nomi = [n for n in os.listdir(BOZZE) if n.endswith(".json") and n != "recenti.json"]
        except OSError: return
        for n in nomi:
            try:
                with open(os.path.join(BOZZE, n), encoding="utf-8") as f: yield os.path.join(BOZZE, n), json.load(f)
            except (OSError, ValueError): continue
    def ricorda(self, p):
        l = [p] + [x for x in self._recenti() if x != p]
        try: scrivi(os.path.join(BOZZE, "recenti.json"), json.dumps(l[:12]).encode())
        except OSError: pass
    @staticmethod
    def _recenti():
        try:
            with open(os.path.join(BOZZE, "recenti.json"), encoding="utf-8") as f: return [x for x in json.load(f) if isinstance(x, str)]
        except (OSError, ValueError): return []
    @Slot(result="QVariantList")
    def lavori(self):
        """i progetti da riprendere: quelli mai salvati e i file aperti da poco"""
        out, visti = [], set()
        for q, x in sorted(self._tutte_bozze(), key=lambda v: -os.path.getmtime(v[0]))[:24]:
            p = x.get("path", ""); visti.add(p); out.append({"path": q, "nome": os.path.splitext(os.path.basename(p))[0] or x.get("titolo", ""), "mini": x.get("mini") or [], "durata": x.get("durata") or 0, "quando": int(os.path.getmtime(q)), "bozza": True})
        for p in self._recenti():
            if p not in visti and os.path.exists(p): out.append({"path": p, "nome": os.path.splitext(os.path.basename(p))[0], **self._testata(p), "quando": int(os.path.getmtime(p)), "bozza": False})
        return out
    @staticmethod
    def _testata(p):
        try:
            with zipfile.ZipFile(p) as z: x = json.loads(z.comment or b"{}"); return {"mini": [min(1.0, max(0.0, float(v))) for v in x["mini"][:60]], "durata": float(x["durata"])}
        except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile): return {"mini": [], "durata": 0}
    @Slot(str)
    def scordalo(self, p):
        """toglie un lavoro dall'elenco (il file .onda, se c'è, non si tocca)"""
        if os.path.dirname(p) == BOZZE:
            if p == os.path.join(BOZZE, self.bozza + ".json"): self.d = self.vuoto(); self.prima, self.dopo, self._scritto, self._sporco = [], [], False, False; self.struttura.emit(); self.cambiato.emit(); self.storia.emit()
            else: cancella(p[:-5] + ".lucchetto")
            b = dict(self._tutte_bozze()); mie = set(b.pop(p, {}).get("d", {}).get("audio", {})); cancella(p)
            for m in mie - {m for x in b.values() for m in x["d"]["audio"]} - set(self.d["audio"]):         # le registrazioni buttate spariscono davvero, subito
                if m[:1] == "r": self.fonti.pop(m, None); su.butta(m); cancella(su.via(m, "src"))
        try: scrivi(os.path.join(BOZZE, "recenti.json"), json.dumps([x for x in self._recenti() if x != p]).encode())
        except OSError: pass
    @Slot(str)
    def salva(self, p=""):
        """p vuoto: dove sta già.  Dentro il file va anche l'audio: gli originali come sono, le registrazioni in FLAC"""
        nota = "Salvato come «%1»"
        if self.reg: self.avviso.emit("Prima ferma la registrazione.", ""); return
        if not p:
            if not self.path: self.chiediNome.emit(); return
            p = self.path
            if self._ts and timbro(p) not in (None, self._ts): p = libero(p); nota = "Il file era cambiato da un'altra parte: salvato come «%1»"
        elif not p.lower().endswith(".onda"): p = libero(p + ".onda")
        p = os.path.realpath(p); usati = {c["m"] for c in pz.tutti(self.tracce)}; d = pz.copia({**self.d, "audio": {m: a for m, a in self.d["audio"].items() if m in usati}}); testa = {"durata": self.durata(), "mini": self._mini()}; vecchia = self.bozza; prima = json.dumps(self.d["tracce"])
        def va(av, fe):
            t = f"{p}.{os.getpid()}.tmp"; l = {}
            try:
                with zipfile.ZipFile(t, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
                    for k, (m, a) in enumerate(d["audio"].items()):
                        if fe(): raise su.Fermato()
                        o, est = a["orig"], a["est"]
                        if not o or timbro(o) != a["ts"]:              # una registrazione, o l'originale non c'è più com'era
                            o, est = su.via(m, "src"), ".flac"
                            if not os.path.exists(o): su.in_flac(m, o)
                        f = f"audio/{k + 1:03d}{est if est in su.TIPI else '.flac'}"; z.write(o, f); l[m] = {"nome": a["nome"], "n": a["n"], "file": f}; av((k + 1) / len(d["audio"]))
                    z.writestr("onda.json", json.dumps({"onda": 1, "campioni": HZ, "audio": l, "tracce": d["tracce"]}, ensure_ascii=False)); z.comment = json.dumps(testa).encode()
                with open(t, "rb") as f: os.fsync(f.fileno())
                os.replace(t, p); return timbro(p)
            finally: cancella(t)
        def poi(r):
            if isinstance(r, Exception): return
            self.path, self.titolo, self._ts = p, "", r; self.ricorda(p); k = self.chiave(p)
            if k != vecchia: self._bozza(k)
            with self._via: cancella(*(os.path.join(BOZZE, b + ".json") for b in {vecchia, self.bozza}))
            if json.dumps(self.d["tracce"]) == prima: self._sporco = self._scritto = False
            else: self._scritto = True; self._tb.start()
            self.storia.emit(); self.avviso.emit(nota, os.path.basename(p))
        self.lavora("Salvo «%1»", os.path.basename(p), va, poi, "salva")
    @Slot(result=str)
    def cartella(self):
        if self.path: return os.path.dirname(self.path)
        try:
            with open(os.path.join(su.CASA, ".config/user-dirs.dirs"), encoding="utf-8") as f: m = re.search(r'^XDG_MUSIC_DIR="(.*)"', f.read(), re.M); p = m[1].replace("$HOME", su.CASA) if m else ""
        except OSError: p = ""
        p = p if p.rstrip("/") not in ("", su.CASA) else os.path.join(su.CASA, "Musica"); return p if os.path.isdir(p) else su.CASA

    @Slot("QVariantMap")
    def esporta(self, m):
        """m: {tipo: wav | mp3 | flac | ogg, q, hz, podcast, zona, dove, nome}.  Non sovrascrive mai niente"""
        nome = re.sub(r'[/\\:*?"<>|\x00-\x1f]', " ", str(m.get("nome") or "")).strip(" .")[:120] or "audio"; dove, tipo = m["dove"], m["tipo"]; da, a = self.zona if m.get("zona") and self.zona else (0, self.durata()); prima, self._prima = self._prima, False
        me = self.piano(); self._prima = prima; manca = any(c["fx"] and su.nome_fx(c["m"], c["fx"]) not in self.fonti for c in pz.tutti(self.tracce))
        if manca: self.avviso.emit("Sto ancora preparando i filtri: aspetta che finiscano, poi esporta.", ""); return
        if a <= da: self.avviso.emit("Non c'è ancora niente da esportare.", ""); return
        p = libero(os.path.join(dove, nome + "." + tipo))
        def poi(r):
            if not isinstance(r, Exception): self.esportato.emit(p, "forte" if r > 1.0 and not m.get("podcast") else "")
            elif isinstance(r, su.Fermato): self.avviso.emit("Esportazione fermata: non ho lasciato niente a metà.", "")
        self.lavora("Esporto «%1»", os.path.basename(p), lambda av, fe: su.esporta(me, da, a, p, tipo, str(m.get("q") or ""), int(m.get("hz") or HZ), bool(m.get("podcast")), nome, av, fe), poi, "salva")


_pezzo("tela")
