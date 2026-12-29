"""Traccia: disegno vettoriale.  Qui il documento (comandi, annulla, salvataggi); la tela è in traccia/tela.py, le figure in traccia/modello.py, i file in traccia/svg.py.
Il disegno si salva da solo mentre si lavora in ~/.local/state/orbita/traccia; il file SVG si scrive quando lo si chiede.
Per annullare si tengono fotografie dell'elenco: una figura non si cambia mai se una fotografia la usa, prima se ne fa una copia (mio)."""
import fcntl, hashlib, importlib.util, json, math, os, re, sys, threading, time

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF, QMimeData, QObject, Property, QPointF, QRectF, QSizeF, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QFontDatabase, QGuiApplication, QImage, QImageReader, QPageSize, QPainter, QPdfWriter, QTransform

QUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "traccia")
def _pezzo(n):
    if (k := "traccia_" + n) not in sys.modules: s = importlib.util.spec_from_file_location(k, os.path.join(QUI, n + ".py")); sys.modules[k] = m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return sys.modules[k]
mo = _pezzo("modello"); sv = _pezzo("svg"); T, M = mo.T, mo.M
CASA = os.path.expanduser("~"); BOZZE = os.path.join(CASA, ".local/state/orbita/traccia")
MISURE = {"icona": 512, "grande": 12000, "punti": 80e6}


def js(v): return v.toVariant() if hasattr(v, "toVariant") else v
def scrivi(p, dati):
    """a parte e poi scambia: se va via la corrente resta quello di prima"""
    t = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(t, "wb") as f: f.write(dati); f.flush(); os.fsync(f.fileno())
        try: os.chmod(t, os.stat(p).st_mode & 0o777)
        except OSError: pass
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


class Traccia(QObject):
    cambiato = Signal(); struttura = Signal(); vista = Signal(); storia = Signal(); aperto = Signal(); arneseCambiato = Signal(); inizioCambiato = Signal(); fermo = Signal()
    avviso = Signal(str, str); persi = Signal("QVariantList"); scriviTesto = Signal(str); esportato = Signal("QVariantList", str); chiediNome = Signal(); _poi = Signal(object)

    def __init__(self):
        super().__init__(); self._poi.connect(lambda f: f()); self.d = self.vuoto(); self.sel, self.dentro, self.nodi, self.aperti = [], [], set(), set(); self._ar = "scegli"; self.ver = 0; self.tav = 0
        self.stile = {"riemp": mo.pieno("#1F7CF0"), "cont": mo.contorno()}; self.lati = {"poli": 6, "stella": 5}; self._griglia, self._aggancio, self._righelli = False, True, True
        self.path, self.titolo, self.bozza, self.lucchetto, self.mio_file, self._ts = "", "", "", None, True, None; self._sporco = self._scritto = False; self._via = threading.Lock(); self._lavori = 0
        self._zero(); self._tb = QTimer(self, singleShot=True, interval=1500); self._tb.timeout.connect(self.tieni); self.inizio = True; self._copie = ("", 0, None); self._ultimo = 0; self.penna = None

    @staticmethod
    def vuoto(w=1080.0, h=1080.0, unita="px", sfondo="#FFFFFF"): return {"tavole": [{"id": mo.nid(), "nome": "", "x": 0.0, "y": 0.0, "w": float(w), "h": float(h), "sfondo": sfondo}], "ogg": [], "guide": {"v": [], "o": []}, "passo": 10.0, "unita": unita}
    def _zero(self): self.prima, self.dopo, self._miei, self._ch, self._tch = [], [], set(), None, 0

    # ── trovare e toccare le figure ──
    def lista(self):
        """le figure in cui si sta lavorando (tutte, o quelle del gruppo aperto) e la matrice di chi le contiene"""
        l, t = self.d["ogg"], QTransform()
        for i, g in enumerate(self.dentro):
            o = next((x for x in l if x["id"] == g and x["k"] == "gruppo"), None)
            if not o: self.dentro = self.dentro[:i]; break
            t = T(o["m"]) * t; l = o["figli"]
        return l, t

    def scelti(self): s = set(self.sel); return [o for o in self.lista()[0] if o["id"] in s] if s else []
    def uno(self): s = self.scelti(); return s[0] if len(s) == 1 else None

    def nostre(self, su):
        su = su - self._miei
        if su:
            l = self.d["ogg"]
            for i, o in enumerate(l):
                if o["id"] in su: l[i] = mo.copia(o)
            self._miei |= su

    def mio(self, ids=None):
        """le figure da cambiare, ormai solo nostre → (figure, matrice di chi le contiene, elenco)"""
        s = set(self.sel if ids is None else ids); self.nostre({self.dentro[0]} if self.dentro else s)
        l, t = self.lista(); return [o for o in l if o["id"] in s], t, l

    def mossi(self, ogg=()):
        for o in ogg: mo.tocca(o)
        for g in self.dentro: mo._conti.pop(g, None)

    def strada(self, i, l=None, su=()):
        for o in self.d["ogg"] if l is None else l:
            if o["id"] == i: return [*su]
            if o["k"] == "gruppo" and (r := self.strada(i, o["figli"], (*su, o["id"]))) is not None: return r

    # ── storia ──
    def foto(self):
        self._miei.clear(); d = self.d; return {"tavole": mo.copia(d["tavole"]), "ogg": [*d["ogg"]], "guide": mo.copia(d["guide"]), "passo": d["passo"], "unita": d["unita"]}

    def segna(self, chiave=None):
        """prima di ogni cambiamento.  Con la stessa chiave, a breve distanza, è lo stesso gesto (un cursore che scorre)"""
        ora = time.monotonic()
        if chiave and chiave == self._ch and ora - self._tch < 1: self._tch = ora; return
        self._ch, self._tch = chiave, ora; self.prima.append((self.foto(), [*self.sel], [*self.dentro])); del self.prima[:-200]; self.dopo.clear()

    def fatto(self, struttura=False):
        self.ver += 1; self._sporco = self._scritto = True; self._tb.start(); self.cambiato.emit(); self.storia.emit()
        if struttura: self.struttura.emit()

    def rimetti(self, da, a):
        if not da: return
        a.append((self.foto(), [*self.sel], [*self.dentro])); f, s, g = da.pop(); self.d = {**f, "ogg": [*f["ogg"]], "tavole": mo.copia(f["tavole"]), "guide": mo.copia(f["guide"])}; self._miei.clear(); mo.scorda(); self._ch = None
        self.dentro = g; self.lista(); c = {o["id"] for o in self.lista()[0]}; self.sel = [x for x in s if x in c]; self.nodi = set(); self.tav = min(self.tav, len(self.d["tavole"]) - 1); self.fatto(True)

    @Slot()
    def annulla(self):
        if self.penna: self.togli_punto(); return
        self.rimetti(self.prima, self.dopo)
    @Slot()
    def ripeti(self): self.finisci_penna(); self.rimetti(self.dopo, self.prima)
    puoAnnullare = Property(bool, lambda s: bool(s.prima), notify=storia); puoRipetere = Property(bool, lambda s: bool(s.dopo), notify=storia)
    modificato = Property(bool, lambda s: s._sporco, notify=storia); nome = Property(str, lambda s: s.titolo or (os.path.basename(s.path) if s.path else ""), notify=storia); file = Property(str, lambda s: s.path, notify=storia)
    occupato = Property(bool, lambda s: s._lavori > 0, notify=fermo)

    # ── arnesi e aiuti ──
    def _marn(self, a):
        if a == self._ar: return
        self.finisci_penna(); self._ar = a; self.nodi = set(); self.arneseCambiato.emit(); self.cambiato.emit()
    arnese = Property(str, lambda s: s._ar, _marn, notify=arneseCambiato)
    def _mg(self, n, v): setattr(self, n, v); self.vista.emit(); self.cambiato.emit()
    griglia = Property(bool, lambda s: s._griglia, lambda s, v: s._mg("_griglia", v), notify=vista); aggancio = Property(bool, lambda s: s._aggancio, lambda s, v: s._mg("_aggancio", v), notify=vista); righelli = Property(bool, lambda s: s._righelli, lambda s, v: s._mg("_righelli", v), notify=vista)
    def _mi(self, v): self.inizio = v; self.inizioCambiato.emit()
    schermataIniziale = Property(bool, lambda s: s.inizio, _mi, notify=inizioCambiato)

    # ── quello che mostra il pannello ──
    def telaio(self):
        """il riquadro con le maniglie: matrice e misura.  Una sola figura: gira con lei"""
        l, c = self.lista(); s = self.scelti()
        if not s: return None
        if len(s) == 1: return T(s[0]["m"]) * c, QRectF(mo.misura(s[0]))
        r = QRectF()
        for o in s: r = mo.unisci(r, mo.riquadro(o, T(o["m"]) * c))
        return QTransform(), r

    def area(self, ogg=None):
        c = self.lista()[1]; r = QRectF()
        for o in self.scelti() if ogg is None else ogg: r = mo.unisci(r, mo.riquadro(o, T(o["m"]) * c))
        return r

    def _stato(self):
        s = self.scelti(); d = self.d; t = d["tavole"][self.tav]; r = {"n": len(s), "k": "", "unita": d["unita"], "passo": d["passo"], "tavola": t, "nTavole": len(d["tavole"]), "iTavola": self.tav, "dentro": len(self.dentro), "nodi": len(self.nodi), "lati": self.lati, "ogg": len(d["ogg"])}
        if not s: return {**r, **mo.copia(self.stile)}
        o = s[0]; a = self.area(); f, b = self.telaio(); k = {x["k"] for x in s}; v = next((x for x in mo.tutte(s) if x["k"] not in ("gruppo", "img")), None)
        r.update(k=o["k"] if len(k) == 1 else "misto", x=a.x(), y=a.y(), w=b.width() * math.hypot(f.m11(), f.m12()), h=b.height() * math.hypot(f.m21(), f.m22()), giro=round(math.degrees(math.atan2(f.m12(), f.m11())), 2) + 0.0, op=o["op"], blocca=o["blocca"], id=o["id"], nome=o["nome"], vernici=v is not None, clip=bool(o.get("clip")))
        if v: r.update(riemp=v["riemp"], cont=v["cont"])
        for q in ("r", "lati", "dentro", "t", "font", "corpo", "peso", "corsivo", "allinea", "inter", "spazio"):
            if q in o: r["f_" + q] = o[q]
        if o["k"] == "tracciato": r["punti"] = sum(len(x["n"]) for x in o["sub"]); r["chiuso"] = all(x["ch"] for x in o["sub"])
        return mo.copia(r)
    stato = Property("QVariantMap", _stato, notify=cambiato); selezione = Property("QVariantList", lambda s: s.sel, notify=cambiato)

    def _livelli(self):
        out = []
        def giu(l, n):
            for o in reversed(l):
                out.append({"id": o["id"], "k": o["k"], "nome": o["nome"] or (o["t"].strip().split("\n")[0][:40] if o["k"] == "testo" else ""), "liv": n, "vis": o["vis"], "blocca": o["blocca"], "aperto": o["id"] in self.aperti, "clip": bool(o.get("clip")), "tinta": (o["riemp"] or (o["cont"] or {}).get("p") or {}).get("c", "") if o["k"] != "gruppo" else ""})
                if o["k"] == "gruppo" and o["id"] in self.aperti: giu(o["figli"], n + 1)
        giu(self.d["ogg"], 0); return out
    livelli = Property("QVariantList", _livelli, notify=struttura)

    def _tinte(self):
        c = {}
        for o in mo.tutte(self.d["ogg"][:3000]):
            for v in (o["riemp"], (o["cont"] or {}).get("p")):
                for q in ([v["c"]] if v and v["t"] == "pieno" else [x[1] for x in v["s"]] if v else []): c[q.upper()] = c.get(q.upper(), 0) + 1
        return sorted(c, key=lambda q: -c[q])[:16]
    tinte = Property("QVariantList", _tinte, notify=struttura)

    @Slot(result="QStringList")
    def caratteri(self):
        """quelli di Orbita per primi, poi gli altri; via le varianti di Noto per le singole scritture"""
        p = [x for x in ("Manrope", "Space Grotesk", "JetBrains Mono", "Inter") if x in (f := QFontDatabase.families())]
        return p + [x for x in f if x not in p and not x.startswith((".", "Noto Sans ", "Noto Serif ")) and not re.search(r"Symbols|Emoji|Dingbats|JetBrains Mono |Inter ", x)] + [x for x in ("Noto Sans", "Noto Serif") if x in f and x not in p]

    @Slot(str, result=str)
    def testoDi(self, i): o = self.trova(i); return o["t"] if o and o["k"] == "testo" else ""
    def trova(self, i): return next((o for o in mo.tutte(self.d["ogg"]) if o["id"] == i), None)

    # ── scegliere ──
    @Slot(str, bool)
    def scegli(self, i, ancora=False):
        """dall'elenco: entra da solo nel gruppo giusto"""
        self.finisci_penna(); g = self.strada(i)
        if g is None: return
        if ancora and g == self.dentro: self.sel = [x for x in self.sel if x != i] if i in self.sel else self.sel + [i]
        else: self.dentro, self.sel = g, [i]
        self.nodi = set(); self.cambiato.emit()
    @Slot()
    def tutto(self):
        o = self.uno()
        if self._ar == "nodi" and o and o["k"] == "tracciato": self.nodi = {(i, j) for i, s in enumerate(o["sub"]) for j in range(len(s["n"]))}
        else: self.sel = [o["id"] for o in self.lista()[0] if o["vis"] and not o["blocca"]]
        self.cambiato.emit()
    @Slot(int)
    def vicino(self, v):
        """figura prima o dopo, per chi usa la tastiera"""
        l = [o["id"] for o in self.lista()[0] if o["vis"] and not o["blocca"]]
        if l: i = l.index(self.sel[-1]) + v if self.sel and self.sel[-1] in l else (0 if v > 0 else -1); self.sel = [l[i % len(l)]]; self.nodi = set(); self.cambiato.emit()
    @Slot()
    def esci(self):
        if self.penna: self.finisci_penna()
        elif self.nodi: self.nodi = set()
        elif self._ar != "scegli": self._marn("scegli"); return
        elif self.dentro: self.sel = [self.dentro.pop()]
        else: self.sel = []
        self.cambiato.emit()
    @Slot(str)
    def apriGruppo(self, i): self.aperti ^= {i}; self.struttura.emit()

    # ── cambiare ──
    def applica(self, w, ogg, c):
        """w: trasformazione nelle coordinate della tela"""
        i = c.inverted()[0]
        for o in ogg: o["m"] = M(T(o["m"]) * c * w * i); mo.assesta(o)
        self.mossi(ogg)

    @Slot(str, "QVariant")
    def metti(self, k, v):
        """una proprietà per tutte le figure scelte"""
        v = js(v); s = self.sel
        if k in ("riemp", "contp", "contw", "tratto", "capo", "giunto"): return self._vesti(k, v)
        if not s: return
        if k in ("x", "y", "w", "h", "giro"):
            v = float(v)
            if not math.isfinite(v): return
            f, b = self.telaio(); a = self.area(); st = self._stato(); self.segna(k); ogg, c, _ = self.mio()
            if k == "x": w = QTransform.fromTranslate(v - a.x(), 0)
            elif k == "y": w = QTransform.fromTranslate(0, v - a.y())
            elif k == "giro": p = f.map(b.center()); w = QTransform(); w.translate(p.x(), p.y()); w.rotate(v - st["giro"]); w.translate(-p.x(), -p.y())
            else:
                ora = st[k]
                if ora < 1e-6 or v < .01: return
                z = v / ora; q = QTransform.fromTranslate(-b.x(), -b.y()) * QTransform.fromScale(z if k == "w" else 1, z if k == "h" else 1) * QTransform.fromTranslate(b.x(), b.y()); w = f.inverted()[0] * q * f
            self.applica(w, ogg, c); return self.fatto()
        if k == "nodo": return self._nodo(v)
        self.segna(k if k in ("op", "r", "lati", "dentro", "corpo", "inter", "spazio", "peso") else None); ogg, _, _ = self.mio(); LIM = {"op": (0, 1), "r": (0, 1e5), "lati": (3, 60), "dentro": (.05, 1), "corpo": (1, 5000), "inter": (.3, 5), "spazio": (-500, 1000), "peso": (100, 900), "allinea": (0, 2)}
        for o in ogg:
            for x in mo.tutte([o]) if k in ("font", "peso", "corpo") else [o]:
                if k in x: x[k] = (int if k in ("lati", "allinea", "peso") else float)(max(LIM[k][0], min(LIM[k][1], v))) if k in LIM else v
        if k == "lati" and ogg: self.lati[ogg[0]["k"]] = int(v)
        self.mossi(ogg); self.fatto(k in ("nome", "vis", "blocca"))

    def _vesti(self, k, v):
        def su(x):
            if k == "riemp": x["riemp"] = mo.copia(v) if v else None; return
            c = x["cont"] = mo.copia(x["cont"]) if x["cont"] else mo.contorno()
            if k == "contp": c["p"] = mo.copia(v) if v else None
            elif k == "contw": c["w"] = max(.05, min(5000, float(v)))
            elif k == "tratto": c["tratto"] = [float(q) for q in v]
            else: c[k] = int(v)
        su(self.stile)
        if self.sel:
            self.segna(k); ogg, _, _ = self.mio()
            for x in mo.tutte(ogg):
                if x["k"] not in ("gruppo", "img"): su(x)
            self.mossi(ogg); self.fatto(k in ("riemp", "contp"))
        else: self.cambiato.emit()

    @Slot(str, str, "QVariant")
    def mettiA(self, i, k, v):
        """vis, blocca e nome dall'elenco, senza sceglierla"""
        g = self.strada(i)
        if g is None or k not in ("vis", "blocca", "nome"): return
        self.segna(); d, self.dentro = self.dentro, g; ogg, _, _ = self.mio([i]); ogg[0][k] = js(v); self.mossi(ogg); self.dentro = d
        if k != "nome" and i in self.sel and (k == "vis") != bool(v): self.sel = [x for x in self.sel if x != i]
        self.fatto(True)

    @Slot(str, str)
    def mettiTesto(self, i, t):
        g = self.strada(i)
        if g is None: return
        o = self.trova(i)
        if o["t"] == t and t.strip(): return
        if o["t"]: self.segna()
        self.dentro = g; ogg, _, l = self.mio([i])
        if t.strip(): ogg[0]["t"] = t[:20000]; self.mossi(ogg); self.sel = [i]
        else:
            l.remove(ogg[0]); self.sel = []
            if not o["t"] and self.prima: self.prima.pop()
        self.fatto(True)

    def aggiungi(self, o, dove=True):
        """dentro il gruppo aperto, sopra a tutto; le coordinate arrivano già della tela"""
        _, c, l = self.mio([]); o["m"] = M(T(o["m"]) * c.inverted()[0]); mo.assesta(o); l.append(o); self._miei.add(o["id"]); self.mossi()
        if dove: self.sel = [o["id"]]

    @Slot(str)
    def fai(self, cosa):
        """i comandi dei menu e dei tasti"""
        if cosa not in ("incolla",) and not self.sel: return
        if cosa in ("copia", "taglia"):
            self.copia_su()
            if cosa == "copia": return
            cosa = "elimina"
        if cosa == "elimina" and self.nodi: return self._nodo("togli")
        if cosa == "incolla": return self.incolla()
        s = self.scelti(); f = getattr(self, "_f_" + cosa, None)
        if not f or not s: return
        n = len(self.prima); self.segna()
        if f() is False: self.prima = self.prima[:n]; self.storia.emit(); return
        self.nodi = set(); self.mossi(); self.fatto(True)

    def _f_elimina(self): _, _, l = self.mio([]); s = set(self.sel); l[:] = [o for o in l if o["id"] not in s]; self.sel = []
    def _f_duplica(self, dx=10, dy=10):
        _, c, l = self.mio([]); n = [mo.rinomina(mo.copia(o)) for o in self.scelti()]; i = max(l.index(o) for o in self.scelti()) + 1; l[i:i] = n; self._miei |= {o["id"] for o in n}
        if dx or dy: self.applica(QTransform.fromTranslate(dx, dy), n, c)
        self.sel = [o["id"] for o in n]
    def _ordine(self, f): _, _, l = self.mio([]); s = set(self.sel); f(l, s)
    def _f_cima(self): self._ordine(lambda l, s: l.sort(key=lambda o: o["id"] in s))
    def _f_fondo(self): self._ordine(lambda l, s: l.sort(key=lambda o: o["id"] not in s))
    def _passo(self, v):
        def f(l, s):
            for i in range(len(l) - 2, -1, -1) if v > 0 else range(1, len(l)):
                if l[i]["id"] in s and l[i + v]["id"] not in s: l[i], l[i + v] = l[i + v], l[i]
        self._ordine(f)
    def _f_su(self): self._passo(1)
    def _f_giu(self): self._passo(-1)

    def _sostituisci(self, nuove):
        """al posto delle figure scelte, dove stava la più alta"""
        _, _, l = self.mio([]); s = set(self.sel); i = max(j for j, o in enumerate(l) if o["id"] in s) + 1 - len(s); l[:] = [o for o in l if o["id"] not in s]; l[i:i] = nuove; self.sel = [o["id"] for o in nuove]; self._miei |= {*self.sel}
    def _f_raggruppa(self):
        if len(self.sel) < 2: return False
        self._sostituisci([mo.figura("gruppo", cont=None, figli=[mo.copia(o) for o in self.scelti()], clip=None)])
    def _f_separa(self):
        out = []
        for g in self.scelti():
            if g["k"] != "gruppo": out.append(g); continue
            f = [mo.copia(x) for x in g["figli"]]
            if g.get("clip"): f.append(mo.figura("tracciato", nome=g["nome"], sub=mo.copia(g["clip"]["sub"]), reg=g["clip"]["reg"], cont=mo.contorno(None)))
            for x in f: x["m"] = M(T(x["m"]) * T(g["m"])); x["op"] *= g["op"]; mo.assesta(x)
            out += f
        if all(g["k"] != "gruppo" for g in self.scelti()): return False
        self._sostituisci(out)
    def _f_ritaglia(self):
        s = self.scelti()
        if len(s) < 2: return False
        p = mo.sagoma({**s[-1], "riemp": s[-1]["riemp"] or mo.pieno("#000000")}, T(s[-1]["m"]))
        if p.isEmpty(): return False
        self._sostituisci([mo.figura("gruppo", cont=None, figli=[mo.copia(o) for o in s[:-1]], clip={"sub": mo.a_punti(p), "reg": p.fillRule().value})])

    def _forme(self, come):
        s = [o for o in self.scelti() if o["k"] != "img"]
        if len(s) < 2: return False
        p = mo.combina([mo.sagoma(o, T(o["m"])) for o in s], come); sub = mo.a_punti(p)
        if not sub: self.avviso.emit("Non resta niente: queste forme non si toccano.", ""); return False
        b = next((x for x in mo.tutte(s) if x["k"] not in ("gruppo", "img")), None); riemp, cont = b["riemp"], b["cont"]
        if not riemp: riemp, cont = cont["p"], mo.contorno()
        self.sel = [o["id"] for o in s]; self._sostituisci([mo.figura("tracciato", nome=s[0]["nome"], op=s[0]["op"], riemp=mo.copia(riemp) if riemp else mo.pieno("#1F7CF0"), cont=mo.copia(cont), sub=sub, reg=p.fillRule().value)])
    def _f_unisci(self): return self._forme("unisci")
    def _f_sottrai(self): return self._forme("sottrai")
    def _f_interseca(self): return self._forme("interseca")
    def _f_escludi(self): return self._forme("escludi")

    def _f_punti(self):
        ogg, _, l = self.mio(); fatti = 0
        for o in ogg:
            if o["k"] not in ("tracciato", "gruppo", "img"): l[l.index(o)] = mo.in_tracciato(o); fatti += 1
        if len(ogg) == 1 and ogg[0]["k"] != "gruppo": self._marn("nodi")
        return None if fatti else False
    def _f_contornoPieno(self):
        ogg, _, l = self.mio(); fatti = 0
        for o in ogg:
            c = o["cont"]
            if o["k"] in ("gruppo", "img") or not c or not c["p"]: continue
            p = mo.striscia(o); x = mo.figura("tracciato", nome=o["nome"], op=o["op"], m=[*o["m"]], riemp=mo.copia(c["p"]), sub=mo.a_punti(p), reg=1); i = l.index(o); fatti += 1
            if x["riemp"]["t"] != "pieno": mo._da_a(x, mo.misura(o), mo.misura(x))
            if o["riemp"]: o["cont"]["p"] = None; l.insert(i + 1, x); self._miei.add(x["id"])
            else: l[i] = x; self._miei.add(x["id"]); self.sel = [x["id"] if q == o["id"] else q for q in self.sel]
        if not fatti: return False
        self.mossi(ogg)

    def _specchia(self, x, y):
        ogg, c, _ = self.mio(); p = self.area().center(); self.applica(QTransform.fromTranslate(-p.x(), -p.y()) * QTransform.fromScale(x, y) * QTransform.fromTranslate(p.x(), p.y()), ogg, c)
    def _f_specchiaO(self): self._specchia(-1, 1)
    def _f_specchiaV(self): self._specchia(1, -1)

    @Slot(str)
    def allinea(self, dove):
        """più figure: fra loro.  Una sola: con la sua tavola"""
        s = self.scelti()
        if not s: return
        self.segna(); ogg, c, _ = self.mio(); q = [(o, self.area([o])) for o in ogg]; tutto = self.area(ogg)
        if len(ogg) == 1: t = self.tavola_di(tutto); tutto = QRectF(t["x"], t["y"], t["w"], t["h"])
        if dove in ("spazioO", "spazioV"):
            if len(q) < 3: self.prima.pop(); self.storia.emit(); return
            o = dove == "spazioO"; q.sort(key=lambda z: z[1].center().x() if o else z[1].center().y()); L = (lambda r: r.width()) if o else (lambda r: r.height()); vuoto = (L(tutto) - sum(L(r) for _, r in q)) / (len(q) - 1); a = tutto.x() if o else tutto.y()
            for x, r in q: d = a - (r.x() if o else r.y()); self.applica(QTransform.fromTranslate(d if o else 0, 0 if o else d), [x], c); a += L(r) + vuoto
        else:
            for x, r in q:
                dx = {"sinistra": tutto.left() - r.left(), "centro": tutto.center().x() - r.center().x(), "destra": tutto.right() - r.right()}.get(dove, 0); dy = {"alto": tutto.top() - r.top(), "mezzo": tutto.center().y() - r.center().y(), "basso": tutto.bottom() - r.bottom()}.get(dove, 0)
                self.applica(QTransform.fromTranslate(dx, dy), [x], c)
        self.fatto()

    def sposta_di(self, dx, dy):
        if not self.sel: return
        self.segna("frecce"); o = self.uno()
        if self.nodi and o:
            ogg, c, _ = self.mio(); i = (T(ogg[0]["m"]) * c).inverted()[0]; p = i.map(QPointF(dx, dy)) - i.map(QPointF(0, 0))
            for a, b in self.nodi: n = ogg[0]["sub"][a]["n"][b]; n[:6] = [n[0] + p.x(), n[1] + p.y(), n[2] + p.x(), n[3] + p.y(), n[4] + p.x(), n[5] + p.y()]
            self.mossi(ogg)
        else: ogg, c, _ = self.mio(); self.applica(QTransform.fromTranslate(dx, dy), ogg, c)
        self.fatto()

    @Slot(str, str, bool)
    def riordina(self, i, vicino, sopra):
        """trascinata nell'elenco, anche dentro o fuori da un gruppo"""
        a, b = self.strada(i), self.strada(vicino)
        if a is None or b is None or i == vicino or i in b: return
        self.segna(); self.nostre({(a or [i])[0], (b or [i])[0]}); self.dentro = a; l1, c1 = self.lista(); self.mossi(); o = next(x for x in l1 if x["id"] == i); l1.remove(o)
        self.dentro = b; l2, c2 = self.lista(); k = next(j for j, x in enumerate(l2) if x["id"] == vicino); l2.insert(k + 1 if sopra else k, o); o["m"] = M(T(o["m"]) * c1 * c2.inverted()[0]); mo.assesta(o); self._miei.add(o["id"]); self.mossi()
        self.togli_vuoti(); self.dentro = self.strada(i) or []; self.sel = [i]; self.fatto(True)

    def togli_vuoti(self):
        def giu(l): l[:] = [o for o in l if o["k"] != "gruppo" or (giu(o["figli"]) or o["figli"])]
        l = self.d["ogg"]
        for i, o in enumerate(l):
            if o["k"] == "gruppo" and any(x["k"] == "gruppo" and not x["figli"] for x in mo.tutte([o])) and o["id"] not in self._miei: l[i] = mo.copia(o); self._miei.add(o["id"])
        giu(l)

    # ── punti ──
    def _nodo(self, cosa):
        o = self.uno()
        if not o or o["k"] != "tracciato" or not self.nodi: return
        self.segna(); (o,), _, l = self.mio(); per = {}
        for a, b in self.nodi: per.setdefault(a, set()).add(b)
        if cosa == "togli":
            for a, b in per.items(): o["sub"][a]["n"] = [n for i, n in enumerate(o["sub"][a]["n"]) if i not in b]
            o["sub"] = [s for s in o["sub"] if len(s["n"]) > 1]; self.nodi = set()
            if not o["sub"]: l.remove(o); self.sel = []
        elif cosa in ("chiudi", "apri"):
            for a, b in per.items():
                s = o["sub"][a]
                if cosa == "apri" and s["ch"]: i = min(b); s["n"] = s["n"][i:] + s["n"][:i] + [[*s["n"][i]]]; s["ch"] = False
                elif cosa == "chiudi": s["ch"] = True
            self.nodi = set()
        else:
            for a, b in per.items():
                s = o["sub"][a]; q = s["n"]
                for i in b:
                    n = q[i]
                    if cosa == "angolo": n[2:7] = [n[0], n[1], n[0], n[1], 0]
                    else:
                        p = q[i - 1] if i or s["ch"] else q[i]; d = q[(i + 1) % len(q)] if i < len(q) - 1 or s["ch"] else q[i]; v = (d[0] - p[0], d[1] - p[1]); g = math.hypot(*v) or 1
                        r1, r2 = math.dist(n[:2], p[:2]) / 3, math.dist(n[:2], d[:2]) / 3; n[2:7] = [n[0] - v[0] / g * r1, n[1] - v[1] / g * r1, n[0] + v[0] / g * r2, n[1] + v[1] / g * r2, 1]
        self.mossi([o]); self.fatto(True)

    def togli_punto(self):
        """annulla mentre si disegna con la penna: un punto alla volta"""
        ogg, _, l = self.mio([self.penna]); o = ogg[0] if ogg else None
        if o and len(o["sub"][-1]["n"]) > 1: o["sub"][-1]["n"].pop(); self.mossi(ogg); self.fatto()
        else: self.finisci_penna()

    def finisci_penna(self):
        if not self.penna: return
        i, self.penna = self.penna, None; o = self.trova(i)
        if o and len(o["sub"][-1]["n"]) < 2:
            _, _, l = self.mio([]); l[:] = [x for x in l if x["id"] != i]; self.sel = []
            if self.prima: self.prima.pop()
        self.fatto(True)

    # ── tavole e guide ──
    def tavola_di(self, r): c = r.center(); return next((t for t in self.d["tavole"] if QRectF(t["x"], t["y"], t["w"], t["h"]).contains(c)), self.d["tavole"][self.tav])
    @Slot(str, "QVariant")
    def tavola(self, cosa, v=None):
        v = js(v); l = self.d["tavole"]
        if cosa == "vai": self.tav = max(0, min(len(l) - 1, int(v))); self.cambiato.emit(); return
        if cosa == "togli" and len(l) < 2: return
        self.segna("tavola-" + cosa if cosa in ("w", "h", "nome", "x", "y") else None); t = l[self.tav]
        if cosa in ("aggiungi", "copia"):
            x = max(q["x"] + q["w"] for q in l) + 60; n = {**t, "id": mo.nid(), "x": x, "y": t["y"], "nome": ""}
            if cosa == "copia":
                r = QRectF(t["x"], t["y"], t["w"], t["h"]); self.dentro = []; k = [mo.rinomina(mo.copia(o)) for o in self.d["ogg"] if r.contains(self.area([o]).center())]; self.d["ogg"] += k; self._miei |= {o["id"] for o in k}; self.applica(QTransform.fromTranslate(x - t["x"], 0), k, QTransform())
            elif isinstance(v, (list, tuple)): n.update(w=float(v[0]), h=float(v[1]))
            l.append(n); self.tav = len(l) - 1; self.sel = []
        elif cosa == "togli": l.pop(self.tav); self.tav = max(0, self.tav - 1)
        elif cosa == "misura": t["w"], t["h"] = float(v[0]), float(v[1])
        elif cosa in ("w", "h"): t[cosa] = max(1, min(sv.LARGO, float(v)))
        elif cosa in ("nome", "sfondo"): t[cosa] = str(v)
        self.fatto(True); self.aperto.emit() if cosa in ("aggiungi", "copia", "togli", "misura") else None
    tavole = Property("QVariantList", lambda s: mo.copia(s.d["tavole"]), notify=struttura)
    @Slot(str, "QVariant")
    def foglio(self, k, v):
        if k == "unita" and v in ("px", "mm"): self.d["unita"] = v
        elif k == "passo": self.d["passo"] = max(.5, min(1000, float(v)))
        elif k == "guide": self.segna(); self.d["guide"] = {"v": [], "o": []}
        self.fatto()

    # ── appunti ──
    def copia_su(self):
        a = self.area().adjusted(-2, -2, 2, 2); _, c = self.lista(); s = [mo.copia(o) for o in self.scelti()]
        for o in s: o["m"] = M(T(o["m"]) * c); mo.tocca(o)
        t = sv.scrivi({**self.d, "unita": "px"}, s, a); mo.scorda(); m = QMimeData(); m.setText(t); m.setData("image/svg+xml", QByteArray(t.encode())); QGuiApplication.clipboard().setMimeData(m); self._copie = (t, 0, a.topLeft())

    def incolla(self):
        m = QGuiApplication.clipboard().mimeData(); c = getattr(self, "centro", None) or QPointF(0, 0)
        if not m: return
        t = bytes(m.data("image/svg+xml")).decode("utf-8", "replace") if m.hasFormat("image/svg+xml") else m.text() if m.hasText() else ""
        if t.lstrip().startswith(("<svg", "<?xml", "<!DOCTYPE svg")):
            try: d, no, _ = sv.leggi(t.encode())
            except sv.NonSiApre as e: self.avviso.emit(str(e), ""); return
            if not d["ogg"]: return
            mo.scorda(); self.segna(); r = QRectF(); [r := mo.unisci(r, mo.riquadro(o, T(o["m"]))) for o in d["ogg"]]
            if t == self._copie[0]: n = self._copie[1] + 1; self._copie = (t, n, self._copie[2]); p = self._copie[2] + QPointF(10 * n, 10 * n)
            else: p = c - r.center()
            for o in d["ogg"]: o["m"] = M(T(mo.rinomina(o)["m"]) * QTransform.fromTranslate(p.x(), p.y())); self.aggiungi(o, False)
            self.sel = [o["id"] for o in d["ogg"]]; self.fatto(True); no and self.persi.emit(no)
        elif m.hasImage(): self.metti_immagine(QImage(m.imageData()), c)
        elif m.hasUrls():
            for u in m.urls()[:10]: u.isLocalFile() and self.immagineDa(u.toLocalFile())
        elif t.strip():
            self.segna(); self.aggiungi(self.testo_nuovo(c, t.strip()[:20000])); self.fatto(True)

    def testo_nuovo(self, p, t=""): r = self.stile["riemp"]; return mo.figura("testo", m=[1, 0, 0, 1, p.x(), p.y()], t=t, font="Manrope", corpo=48.0, peso=700, corsivo=False, allinea=0, inter=1.0, spazio=0.0, riemp=mo.copia(r) if r else mo.pieno("#101828"))

    def metti_immagine(self, i, c):
        if i.isNull(): self.avviso.emit("Questa foto non si apre.", ""); return
        if max(i.width(), i.height()) > 4000: i = i.scaled(4000, 4000, mo.Qt.AspectRatioMode.KeepAspectRatio, mo.Qt.TransformationMode.SmoothTransformation)
        b = QByteArray(); q = QBuffer(b); q.open(QIODevice.OpenModeFlag.WriteOnly); tr = i.hasAlphaChannel(); i.save(q, "PNG" if tr else "JPG", -1 if tr else 92); src = f"data:image/{'png' if tr else 'jpeg'};base64," + bytes(b.toBase64()).decode()
        t = self.d["tavole"][self.tav]; k = min(1, t["w"] * .8 / i.width(), t["h"] * .8 / i.height()); w, h = i.width() * k, i.height() * k; self.segna(); self.aggiungi(mo.figura("img", m=[1, 0, 0, 1, c.x() - w / 2, c.y() - h / 2], cont=None, w=w, h=h, src=src)); self.fatto(True)

    @Slot(str)
    def immagineDa(self, p):
        """una foto dentro il disegno (il file resta com'è), o un altro SVG"""
        if p.lower().endswith((".svg", ".svgz")):
            try:
                if os.path.getsize(p) > sv.PESO: raise sv.NonSiApre("Il file è troppo grande per Traccia.")
                with open(p, "rb") as f: d, no, _ = sv.leggi(f.read())
            except (OSError, sv.NonSiApre) as e: self.avviso.emit(str(e) if isinstance(e, sv.NonSiApre) else "Non riesco ad aprire questo file.", ""); return
            mo.scorda(); self.segna(); c = getattr(self, "centro", QPointF(0, 0)); g = mo.figura("gruppo", nome=os.path.splitext(os.path.basename(p))[0][:80], cont=None, figli=d["ogg"], clip=None); r = mo.misura(g); g["m"] = [1, 0, 0, 1, c.x() - r.center().x(), c.y() - r.center().y()]; self.aggiungi(g); self.fatto(True); no and self.persi.emit(no); return
        r = QImageReader(p); r.setAutoTransform(True); z = r.size()
        if z.width() * z.height() > 100e6: self.avviso.emit("La foto è troppo grande.", ""); return
        self.metti_immagine(r.read(), getattr(self, "centro", QPointF(0, 0)))

    # ── file ──
    def lavora(self, f, poi):
        """f in un altro filo, poi(risultato) di nuovo qui"""
        self._lavori += 1; self.fermo.emit()
        def va():
            try: r = f()
            except (OSError, sv.NonSiApre) as e: r = e
            except Exception as e: print("traccia:", repr(e), file=sys.stderr); r = OSError(str(e))          # noqa: un file strano non deve lasciare la finestra in attesa
            def fine(): self._lavori -= 1; self.fermo.emit(); poi(r)
            self._poi.emit(fine)
        threading.Thread(target=va, daemon=True).start()

    def _bozza(self, i):
        """prende la bozza per sé: se è aperta in un'altra finestra se ne comincia una nuova"""
        os.makedirs(BOZZE, mode=0o700, exist_ok=True)
        if self.lucchetto: self.lucchetto.close(); self.lucchetto = None
        for x in (i, "n" + mo.nid()):
            f = open(os.path.join(BOZZE, x + ".lucchetto"), "w")
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); self.lucchetto, self.bozza = f, x; return x == i
            except OSError: f.close()
        return False

    def comincia(self, d, path="", titolo="", mio=True, sporco=False, bozza=""):
        self.d = d; self._zero(); mo.scorda(); mo._imm.clear(); self.sel, self.dentro, self.nodi, self.aperti = [], [], set(), set(); self.penna = None; self.tav = 0; self.path, self.titolo, self.mio_file = path, titolo, mio; self._ts = timbro(path) if path else None; self._ar = "scegli"
        bene = self._bozza(bozza or (self.chiave(path) if path else "n" + mo.nid())); self.ver += 1; self._sporco = sporco; self._scritto = not bene
        if path: self.ricorda(path)
        self._mi(False); self.arneseCambiato.emit(); self.cambiato.emit(); self.struttura.emit(); self.storia.emit(); self.aperto.emit()
        if not bene: self.avviso.emit("Questo disegno è già aperto in un'altra finestra: qui lavori su una copia.", ""); self.path, self.titolo = "", titolo or os.path.splitext(os.path.basename(path))[0]; self.storia.emit()

    @staticmethod
    def chiave(p): return "f" + hashlib.sha256(os.path.realpath(p).encode()).hexdigest()[:20]

    @Slot(float, float, str)
    def nuovo(self, w, h, unita): self.tieni(True); self.comincia(self.vuoto(max(1, min(sv.LARGO, w)), max(1, min(sv.LARGO, h)), unita))
    @Slot(str, str)
    def modello(self, n, titolo):
        self.tieni(True)
        with open(os.path.join(QUI, "modelli", os.path.basename(n) + ".svg"), "rb") as f: d, _, _ = sv.leggi(f.read())
        self.comincia(d, titolo=titolo)

    @Slot(str)
    def apri(self, p):
        self.tieni(True); p = os.path.abspath(p)
        if os.path.dirname(p) == BOZZE and p.endswith(".json"): return self._riprendi(p)
        b = os.path.join(BOZZE, self.chiave(p) + ".json")
        if os.path.exists(b):
            try:
                with open(b, encoding="utf-8") as f: x = json.load(f)
                if x["ts"] == timbro(p): return self._riprendi(b, x)
                os.replace(b, os.path.join(BOZZE, f"n{mo.nid()}.json"))         # il file è cambiato da un'altra parte: la bozza resta fra i lavori da riprendere
            except (OSError, ValueError, KeyError): pass
        def leggi():
            if os.path.getsize(p) > sv.PESO: raise sv.NonSiApre("Il file è troppo grande per Traccia.")
            with open(p, "rb") as f: return sv.leggi(f.read())
        def poi(r):
            if isinstance(r, Exception): self.avviso.emit(str(r) if isinstance(r, sv.NonSiApre) else "Non riesco ad aprire questo file.", ""); return
            self.comincia(r[0], p, mio=r[2]); r[1] and self.persi.emit(r[1])
        self.lavora(leggi, poi)

    def _riprendi(self, b, x=None):
        try:
            if x is None:
                with open(b, encoding="utf-8") as f: x = json.load(f)
            d = x["d"]; d["tavole"][0]["w"], d["ogg"], d["guide"]["v"], d["passo"], d["unita"]
        except (OSError, ValueError, KeyError, IndexError, TypeError): self.avviso.emit("Non riesco ad aprire questo file.", ""); return
        self.comincia(d, x.get("path", ""), x.get("titolo", ""), x.get("mio", True), True, os.path.basename(b)[:-5]); self._ts = x.get("ts")

    def _scrivi_bozza(self, f, b, testa, tav):
        with self._via:
            try:
                scrivi(os.path.join(BOZZE, b + ".json"), json.dumps({**testa, "quando": time.time(), "d": f}, separators=(",", ":")).encode()); self._copertina(f, b)
            except (OSError, TypeError, ValueError) as e: print("traccia, bozza:", e, file=sys.stderr); self._poi.emit(lambda: self.avviso.emit("Il salvataggio automatico non riesce: il disco è pieno?", ""))

    @staticmethod
    def _copertina(f, b):
        t = f["tavole"][0]; k = min(480 / t["w"], 360 / t["h"]); i = mo.immagine_di(f["ogg"], QRectF(t["x"], t["y"], t["w"], t["h"]), round(t["w"] * k), round(t["h"] * k), t["sfondo"]); q = os.path.join(BOZZE, b + ".png"); i.save(q + ".tmp", "PNG"); os.replace(q + ".tmp", q)

    @Slot()
    def tieni(self, subito=False):
        """il salvataggio automatico"""
        self._tb.stop()
        if not self._scritto or not self.bozza or not (self.d["ogg"] or self.path or len(self.prima)): return
        self._scritto = False; a = (self.foto(), self.bozza, {"path": self.path, "ts": self._ts, "titolo": self.titolo, "mio": self.mio_file}, self.tav)
        if subito: self._scrivi_bozza(*a)
        else: threading.Thread(target=self._scrivi_bozza, args=a).start()

    def chiudi(self):
        self.finisci_penna(); self.tieni(True)
        if self.lucchetto and not os.path.exists(os.path.join(BOZZE, self.bozza + ".json")): os.remove(self.lucchetto.name)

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
        """i disegni da riprendere: bozze mai salvate e file aperti da poco"""
        out, visti = [], set()
        try: nomi = [n[:-5] for n in os.listdir(BOZZE) if n.endswith(".json") and n != "recenti.json"]
        except OSError: nomi = []
        for b in sorted(nomi, key=lambda n: -os.path.getmtime(os.path.join(BOZZE, n + ".json")))[:24]:
            q = os.path.join(BOZZE, b + ".json")
            try:
                with open(q, encoding="utf-8") as f: x = f.read(6000)
                p, t = (json.loads(m[1]) if (m := re.search(r'"%s":("(?:[^"\\]|\\.)*")' % k, x[:x.find('"d":')])) else "" for k in ("path", "titolo"))
            except (OSError, ValueError): continue
            visti.add(p); out.append({"path": q, "nome": os.path.basename(p) or t, "foto": os.path.join(BOZZE, b + ".png") if os.path.exists(os.path.join(BOZZE, b + ".png")) else "", "quando": int(os.path.getmtime(q)), "bozza": True})
        for p in self._recenti():
            if p not in visti and os.path.exists(p): c = os.path.join(BOZZE, self.chiave(p) + ".png"); out.append({"path": p, "nome": os.path.basename(p), "foto": c if os.path.exists(c) else "", "quando": int(os.path.getmtime(p)), "bozza": False})
        return out
    @Slot(str)
    def scordalo(self, p):
        """toglie una bozza dall'elenco (il file SVG, se c'è, non si tocca)"""
        if os.path.dirname(p) == BOZZE:
            for e in (".json", ".png", ".lucchetto"):
                try: os.remove(p[:-5] + e)
                except OSError: pass
        try: scrivi(os.path.join(BOZZE, "recenti.json"), json.dumps([x for x in self._recenti() if x != p]).encode())
        except OSError: pass

    @Slot(str)
    def salva(self, p=""):
        """p vuoto: dove sta già.  Un SVG fatto da un altro programma non si sovrascrive: accanto nasce la copia di Traccia"""
        self.finisci_penna(); nota = "Salvato come «%1»"
        if not p:
            if not self.path: self.chiediNome.emit(); return
            p = self.path
            if not self.mio_file: p = libero(os.path.splitext(p)[0] + " (Traccia).svg"); nota = "L'originale resta com'è: salvato come «%1»"
            elif self._ts and timbro(p) not in (None, self._ts): p = libero(p); nota = "Il file era cambiato da un'altra parte: salvato come «%1»"
        elif not p.lower().endswith(".svg"): p = libero(p + ".svg")
        p = os.path.realpath(p); f = self.foto(); v = self.ver; vecchia = self.bozza
        def va(): scrivi(p, sv.scrivi(f).encode()); return timbro(p)
        def poi(r):
            if isinstance(r, Exception): self.avviso.emit("Non riesco a salvare: il disco è pieno o la cartella è protetta.", ""); return
            self.path, self.titolo, self.mio_file, self._ts = p, "", True, r; self.ricorda(p); k = self.chiave(p)
            if k != vecchia: self._bozza(k)
            with self._via:
                for b in {vecchia, self.bozza}:
                    try: os.remove(os.path.join(BOZZE, b + ".json"))
                    except OSError: pass
                try: self._copertina(f, k)
                except OSError: pass
            if v == self.ver: self._sporco = self._scritto = False
            else: self._scritto = True; self._tb.start()
            self.storia.emit(); self.avviso.emit(nota, os.path.basename(p))
        self.lavora(va, poi)

    @Slot(result=str)
    def cartella(self):
        if self.path: return os.path.dirname(self.path)
        try:
            with open(os.path.join(CASA, ".config/user-dirs.dirs"), encoding="utf-8") as f: m = re.search(r'^XDG_PICTURES_DIR="(.*)"', f.read(), re.M); p = m[1].replace("$HOME", CASA) if m else ""
        except OSError: p = ""
        p = p if p.rstrip("/") not in ("", CASA) else os.path.join(CASA, "Immagini"); return p if os.path.isdir(p) else CASA

    @Slot("QVariantMap")
    def esporta(self, m):
        """m: {tipo: png | pdf | svg, cosa: tavola | tutte | scelte, misure: [per quanto, o larghezza se > 10], trasparente, dove, nome}"""
        self.finisci_penna(); f = self.foto(); nome = re.sub(r'[/\\:*?"<>|\x00-\x1f]', " ", str(m.get("nome") or "")).strip(" .")[:120] or "disegno"; dove = m["dove"]; tipo, trasp = m["tipo"], bool(m.get("trasparente")); mis = [float(x) for x in m.get("misure") or [1]]; _, c = self.lista()
        if m["cosa"] == "scelte" and self.sel:
            ogg = [mo.copia(o) for o in self.scelti()]; b = max(mo.bordo(o) for o in ogg)
            for o in ogg: o["m"] = M(T(o["m"]) * c); mo.rinomina(o)
            zone = [(nome, self.area().adjusted(-b, -b, b, b), None, ogg)]
        else: zone = [(nome + (f" {t['nome'] or i + 1}" if m["cosa"] == "tutte" and len(f["tavole"]) > 1 else ""), QRectF(t["x"], t["y"], t["w"], t["h"]), t["sfondo"], f["ogg"]) for i, t in enumerate(f["tavole"]) if m["cosa"] == "tutte" or i == self.tav]
        def va():
            fatti = []
            if tipo == "pdf":
                p = libero(os.path.join(dove, nome + ".pdf")); q = p + ".tmp"; w = QPdfWriter(q); w.setResolution(600); w.setTitle(nome); w.setCreator("Orbita Traccia"); w.setPageMargins(QMarginsF(0, 0, 0, 0)); pt = None
                for _, r, s, ogg in zone:
                    w.setPageSize(QPageSize(QSizeF(r.width() * .75, r.height() * .75), QPageSize.Unit.Point, "", QPageSize.SizeMatchPolicy.ExactMatch)); w.setPageMargins(QMarginsF(0, 0, 0, 0))
                    if pt is None: pt = QPainter(w)
                    else: w.newPage()
                    if not pt.isActive(): raise OSError("pdf")
                    pt.save(); pt.setRenderHints(mo.BUONO); pt.scale(600 / 96, 600 / 96); pt.translate(-r.x(), -r.y()); pt.setClipRect(r)
                    if s: pt.fillRect(r, QColor(s))
                    for o in ogg: mo.disegna(pt, o, False, r)
                    pt.restore()
                pt.end(); os.replace(q, p); return [p]
            for n, r, s, ogg in zone:
                if tipo == "svg": p = libero(os.path.join(dove, n + ".svg")); scrivi(p, sv.scrivi({**f, "tavole": [{**f["tavole"][0], "x": r.x(), "y": r.y(), "w": r.width(), "h": r.height()}]}, ogg, r).encode()); fatti.append(p); continue
                for x in mis:
                    k = x if x <= 10 else x / max(r.width(), r.height()); w, h = max(1, round(r.width() * k)), max(1, round(r.height() * k))
                    if max(w, h) > MISURE["grande"] or w * h > MISURE["punti"]: raise sv.NonSiApre("L'immagine sarebbe troppo grande: scegli una misura più piccola.")
                    i = mo.immagine_di(ogg, r, w, h, None if trasp else s or None); p = libero(os.path.join(dove, n + (f" {w}×{h}" if len(mis) > 1 or x != 1 else "") + ".png")); q = p + ".tmp"
                    if not i.save(q, "PNG"): raise OSError("png")
                    os.replace(q, p); fatti.append(p)
            return fatti
        def poi(r):
            if isinstance(r, Exception): self.avviso.emit(str(r) if isinstance(r, sv.NonSiApre) else "Non riesco a salvare: il disco è pieno o la cartella è protetta.", "")
            else: self.esportato.emit(r, dove)
        self.lavora(va, poi)


_pezzo("tela")
