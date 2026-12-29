"""Il suono di Onda: leggere e scrivere i file (li apre ffmpeg, in un processo a parte e con dei limiti), i picchi da disegnare, i filtri e il mescolatore.
Ogni audio diventa un file di campioni a 48000 al secondo in AUDIO (ID.pcm): i tagli cadono sul campione giusto e l'originale non si tocca mai."""
import array, contextlib, hashlib, json, math, operator, os, re, shutil, subprocess, tempfile, threading, time

HZ = 48000; B, SU = 128, 8                                  # campioni per picco, e quanti picchi di un livello fanno quello sopra
CASA = os.path.expanduser("~"); STATO = os.path.join(CASA, ".local/state/orbita/onda"); AUDIO = os.path.join(STATO, "audio")
ORE = 4; POSTO = 400e6                                      # durata massima di un file, e spazio da lasciare libero sul disco
FORMATI = "wav,w64,mp3,flac,ogg,mov,matroska,aac,aiff,caf,asf"        # quelli che non possono richiamare altri file
TIPI = (".wav", ".mp3", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".aif", ".aiff", ".wma", ".mp4", ".mkv", ".webm", ".mov", ".caf", ".w64", ".mka")


class NonSiApre(Exception): pass
class Fermato(Exception): pass


def spazio(p, serve=0):
    if shutil.disk_usage(p).free < serve + POSTO: raise NonSiApre("Il disco è quasi pieno: libera un po' di spazio e riprova.")
def ff(*a, prog="ffmpeg"):
    """gli argomenti, uno per uno (mai una riga di comandi): niente tastiera, niente rete, al massimo 4 GB di memoria"""
    if not shutil.which(prog): raise NonSiApre("Manca ffmpeg, che serve ad aprire e salvare l'audio. Aggiorna Orbita e riprova.")
    return ["prlimit", f"--as={4 << 30}", "--core=0", prog, *(["-nostdin", "-hide_banner", "-y", "-threads", "2"] if prog == "ffmpeg" else ["-hide_banner"]), *a]
def crudo(f, can): return ["-f", "s16le" if f == "h" else "f32le", "-ar", str(HZ), "-ac", str(can)]
def entra(p, *prima): return ["-protocol_whitelist", "file,pipe", *prima, "-i", "file:" + p]      # «file:» davanti: un nome che comincia per «-» resta un nome


@contextlib.contextmanager
def gira(a, tempo=1800, **k):
    """un processo che non resta mai in giro: finito il tempo, o uscendo prima, si chiude"""
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(a, stderr=err, **{"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, **k}); t = threading.Timer(tempo, p.kill); t.daemon = True; t.start()
        def detto(): err.seek(0); return err.read(400000).decode(errors="replace")
        p.detto = detto
        try: yield p
        finally:
            t.cancel()
            if p.poll() is None: p.kill()
            for f in (p.stdin, p.stdout):
                try: f and f.close()
                except OSError: pass
            p.wait()


def guarda(p):
    """che audio c'è dentro → (durata in secondi, canali, "h" 16 bit o "f" più fine)"""
    try: r = subprocess.run(ff("-v", "error", "-protocol_whitelist", "file,pipe", "-format_whitelist", FORMATI, "-select_streams", "a:0", "-show_entries", "stream=channels,sample_fmt,codec_name,duration,bits_per_raw_sample:format=duration", "-of", "json", "-i", "file:" + p, prog="ffprobe"), stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    except subprocess.TimeoutExpired: raise NonSiApre("Non riesco ad aprire questo file.") from None
    try: j = json.loads(r.stdout or b"{}")
    except ValueError: j = {}
    if not j.get("streams"): raise NonSiApre("Qui dentro non c'è audio, o il file è rovinato.")
    s = j["streams"][0]
    def num(v):
        try: return max(0.0, float(v))
        except (TypeError, ValueError): return 0.0
    d = num(s.get("duration")) or num(j.get("format", {}).get("duration"))
    if d > ORE * 3600: raise NonSiApre("Questo audio dura più di 4 ore: è troppo lungo per Onda.")
    fine = s.get("codec_name", "") in ("flac", "alac") or s.get("codec_name", "").startswith("pcm_"); return d, 1 if s.get("channels") == 1 else 2, "f" if fine and s.get("sample_fmt", "").rstrip("p") in ("s32", "flt", "dbl", "s64") else "h"


class Picchi:
    """il più basso e il più alto di ogni gruppetto di campioni, a più livelli: disegnare un'ora costa come disegnare un secondo"""
    def __init__(self, can): self.can = can; self.liv = [[(array.array("h"), array.array("h")) for _ in range(can)]]; self.r = None
    def aggiungi(self, x):
        """x: campioni intrecciati (array h o f)"""
        if self.r: self.r.extend(x); x = self.r
        g = B * self.can; z = len(x) // g * g; self._metti(x, 0, z); self.r = x[z:]
    def _metti(self, x, a, z):
        for c, (lo, hi) in enumerate(self.liv[0]):
            y = x[c:z:self.can] if self.can > 1 else x[a:z]
            if x.typecode == "f": y = array.array("h", [int(max(-1.0, min(1.0, v)) * 32767) for v in y])
            for i in range(0, len(y), B): q = y[i:i + B]; lo.append(min(q)); hi.append(max(q))
    def fine(self):
        if self.r: x, self.r = self.r, None; self._metti(x, 0, len(x))
        self.liv = self.liv[:1]
        while len(self.liv[-1][0][0]) > 512: self.liv.append([(array.array("h", [min(lo[i:i + SU]) for i in range(0, len(lo), SU)]), array.array("h", [max(hi[i:i + SU]) for i in range(0, len(hi), SU)])) for lo, hi in self.liv[-1]])
        return self
    def scrivi(self, p):
        with open(p, "wb") as f:
            for lo, hi in self.liv[0]: lo.tofile(f); hi.tofile(f)
    @classmethod
    def leggi(cls, p, can, n):
        s = cls(can); k = -(-n // B)
        with open(p, "rb") as f:
            for lo, hi in s.liv[0]: lo.fromfile(f, k); hi.fromfile(f, k)
        return s.fine()
    def massimo(self, da=0, n=None):
        """il punto più alto di un pezzo, da 0 a 1"""
        a = da // B; z = None if n is None else -(-(da + n) // B); return max((max(-min(lo[a:z], default=0), max(hi[a:z], default=0)) for lo, hi in self.liv[0]), default=0) / 32768
    def colonne(self, fonte, c, da, passo, quante):
        """per disegnare: quante coppie (basso, alto) da -1 a 1, una ogni «passo» campioni a partire da «da»"""
        c = min(c, self.can - 1); out = []
        if passo < B and fonte:                              # da vicino si guardano i campioni veri
            i0 = int(da); x = fonte.canali(i0, int(passo * quante) + 3)[c]; k = fonte.k
            for i in range(quante): a = int(da + i * passo) - i0; q = x[a:max(a + 1, int(da + (i + 1) * passo) - i0) + 1]; out.append((min(q) * k, max(q) * k) if q else (0, 0))
            return out
        l = 0
        while l + 1 < len(self.liv) and B * SU ** (l + 1) <= passo: l += 1
        g = B * SU ** l; lo, hi = self.liv[l][c]; k = 1 / 32768; f = len(lo)
        for i in range(quante):
            a = int((da + i * passo) / g); z = max(a + 1, math.ceil((da + (i + 1) * passo) / g))
            out.append((min(lo[a:z]) * k, max(hi[a:z]) * k) if 0 <= a < f else (0, 0))
        return out


class Fonte:
    """un audio pronto: i suoi campioni su disco, letti dove servono"""
    def __init__(self, i):
        with open(via(i, "json"), encoding="utf-8") as f: j = json.load(f)
        self.id, self.n, self.can, self.f = i, int(j["n"]), int(j["can"]), j["f"]; self.k = 1 / 32768 if self.f == "h" else 1.0; self.q = (2 if self.f == "h" else 4) * self.can
        if os.path.getsize(via(i, "pcm")) < self.n * self.q or self.n < 1: raise ValueError(i)
        self.picchi = Picchi.leggi(via(i, "pic"), self.can, self.n); self.fd = os.open(via(i, "pcm"), os.O_RDONLY)
    def __del__(self):
        if hasattr(self, "fd"): os.close(self.fd)
    def intrecciati(self, da, n):
        """fuori dal file c'è silenzio"""
        a, z = max(0, da), min(self.n, da + n); x = array.array(self.f); b = os.pread(self.fd, max(0, z - a) * self.q, a * self.q) if z > a else b""
        x.frombytes(bytes((a - da if z > a else 0) * self.q) + b[:len(b) // self.q * self.q]); m = n * self.can - len(x)
        if m > 0: x.frombytes(bytes(m * x.itemsize))
        return x
    def canali(self, da, n): x = self.intrecciati(da, n); return [x] if self.can == 1 else [x[0::2], x[1::2]]


def via(i, e): return os.path.join(AUDIO, f"{i}.{e}")
def pronta(i): return all(os.path.exists(via(i, e)) for e in ("json", "pic", "pcm"))
def butta(i):
    for e in ("json", "pic", "pcm", "tmp"):
        try: os.remove(via(i, e))
        except OSError: pass
def chiudi_fonte(i, p, n, can, f, **altro):
    """i campioni sono in ID.tmp: picchi e scheda, poi il nome vero.  La scheda per ultima: se c'è lei c'è tutto"""
    p.fine().scrivi(via(i, "pic")); os.replace(via(i, "tmp"), via(i, "pcm")); t = via(i, "json") + ".tmp"
    with open(t, "w", encoding="utf-8") as g: json.dump({"n": n, "can": can, "f": f, **altro}, g)
    os.replace(t, via(i, "json"))


def ricevi(a, i, can, f, previsti, avanza, fermo, esatti=None):
    """prende i campioni da ffmpeg, li scrive e intanto calcola i picchi"""
    os.makedirs(AUDIO, mode=0o700, exist_ok=True); q = (2 if f == "h" else 4) * can; tetto = ORE * 3600 * HZ * q; fatti = 0; pi = Picchi(can); resto = b""
    try:
        with gira(a, stdout=subprocess.PIPE) as p, open(via(i, "tmp"), "wb") as o:
            while b := p.stdout.read(1 << 18):
                if fermo(): raise Fermato()
                b = resto + b; z = len(b) // q * q; b, resto = b[:z], b[z:]
                if esatti: b = b[:max(0, esatti * q - fatti)]
                o.write(b); fatti += len(b); x = array.array(f); x.frombytes(b); pi.aggiungi(x); previsti and avanza(min(.99, fatti / q / previsti))
                if fatti > tetto: raise NonSiApre("Questo audio dura più di 4 ore: è troppo lungo per Onda.")
                if shutil.disk_usage(AUDIO).free < POSTO: raise NonSiApre("Il disco è quasi pieno: libera un po' di spazio e riprova.")
            p.wait(); e = p.returncode; d = p.detto()
            if esatti and fatti < esatti * q and fatti: x = array.array(f, bytes(esatti * q - fatti)); o.write(x.tobytes()); pi.aggiungi(x); fatti = esatti * q
        if fatti < q or (e and esatti): raise NonSiApre("Qui dentro non c'è audio, o il file è rovinato." if not esatti else "Il filtro non è riuscito.")
        chiudi_fonte(i, pi, fatti // q, can, f, rotto=bool(e and d)); return i
    except BaseException: butta(i); raise


def importa(p, i, avanza=lambda v: None, fermo=lambda: False):
    d, can, f = guarda(p); os.makedirs(AUDIO, mode=0o700, exist_ok=True); spazio(AUDIO, d * HZ * can * (2 if f == "h" else 4))
    return ricevi(ff("-v", "error", *entra(p, "-format_whitelist", FORMATI), "-map", "0:a:0", "-vn", "-sn", "-dn", "-t", str(ORE * 3600 + 1), *crudo(f, can), "pipe:1"), i, can, f, d * HZ, avanza, fermo)


# ── filtri ──
def db(v): return 20 * math.log10(v) if v > 1e-7 else -140.0
def lin(d): return 10 ** (d / 20)
def fondo(f, finestre=300, m=2400):
    """quanto è forte il fruscio: il livello dei momenti più quieti, in dB"""
    l = []
    for j in range(min(finestre, max(1, f.n // m))): x = f.canali(int(j * max(0, f.n - m) / max(1, min(finestre, f.n // m) - 1)), m)[0]; v = db(math.sqrt(math.sumprod(x, x) / m) * f.k); v > -100 and l.append(v)
    l.sort(); return l[len(l) // 12] if l else -80.0
BANDE = (100, 300, 1000, 3500, 8000)
def pulito(fx):
    """solo quello che c'è davvero, nei suoi limiti: due scelte uguali danno lo stesso nome"""
    if not isinstance(fx, dict): return None
    def num(v, a, z):
        try: v = float(v)
        except (TypeError, ValueError): return 0.0
        return round(max(a, min(z, v)), 2) if math.isfinite(v) else 0.0
    r = {k: v for k in ("fruscio", "voce") if (v := num(fx.get(k), 0, 1))}; e = [num(v, -12, 12) for v in fx["eq"][:5]] if isinstance(fx.get("eq"), list) else []
    if len(e) == 5 and any(e): r["eq"] = e
    if fx.get("podcast"): r["podcast"] = True
    return r or None
def nome_fx(m, fx): return m + "-" + hashlib.sha256(json.dumps(pulito(fx), sort_keys=True).encode()).hexdigest()[:12]
TARDI = 1200                                                # afftdn restituisce tutto 25 millesimi dopo: si toglie, o i pezzi puliti scivolano
def catena(fx, nf):
    l = []
    if s := fx.get("fruscio"): l += ["highpass=f=70", f"apad=pad_len={TARDI}", f"afftdn=nr={6 + 26 * s:.1f}:nf={max(-78, min(-22, nf + 3)):.1f}:tn=0", f"atrim=start_sample={TARDI}", "asetpts=N/SR/TB"]
    if s := fx.get("voce"): l += [f"acompressor=threshold={-22 - 6 * s:.1f}dB:ratio={1.5 + 2.5 * s:.2f}:attack=8:release=180:makeup=1", f"dynaudnorm=f=250:g=11:b=1:p=0.7:m={3 + 7 * s:.1f}"]
    if e := fx.get("eq"): l += [f"{n}={'f=%d:' % h if n != 'equalizer' else 'f=%d:t=o:w=1.5:' % h}g={g}" for n, h, g in zip(("bass", "equalizer", "equalizer", "equalizer", "treble"), BANDE, e) if g]
    return l
def forza(entrata, filtri=()):
    """quanto suona forte secondo la misura delle radio (EBU R128): LUFS, o None se è silenzio"""
    with gira(ff("-v", "info", "-nostats", *entrata, "-af", ",".join([*filtri, "ebur128=framelog=quiet"]), "-f", "null", "-")) as p: p.wait(); m = re.findall(r"\bI:\s+(-?[\d.]+) LUFS", p.detto())
    return float(m[-1]) if m and float(m[-1]) > -69 else None
PODCAST = -16.0
def al_punto(l): return [f"volume={max(-30, min(30, PODCAST - l)):.2f}dB", "alimiter=limit=0.84:attack=3:release=60:level=0:latency=1"] if l is not None else []
def filtra(m, fx, avanza=lambda v: None, fermo=lambda: False):
    """l'audio m passato nei filtri: un audio nuovo, lungo uguale.  L'originale resta"""
    f = Fonte(m); fx = pulito(fx); i = nome_fx(m, fx); spazio(AUDIO, f.n * f.q); d = entra(via(m, "pcm"), *crudo(f.f, f.can)); l = catena(fx, fondo(f) if fx.get("fruscio") or fx.get("voce") else -60)
    if fx.get("podcast"): l += al_punto(forza(d, l))
    if fermo(): raise Fermato()
    return ricevi(ff("-v", "error", *d, "-af", ",".join([*l, "alimiter=limit=1:level=0:latency=1", f"apad=whole_len={f.n}", f"atrim=end_sample={f.n}"]), *crudo(f.f, f.can), "pipe:1"), i, f.can, f.f, f.n, avanza, fermo, f.n)
def silenzi(i, da, n, minimo):
    """i momenti vuoti di un pezzo → [(inizio, fine)] in campioni dall'inizio del pezzo"""
    f = Fonte(i); so = max(-60, min(-24, fondo(f) + 14)); l = []; a = None
    with gira(ff("-v", "info", "-nostats", *entra(via(i, "pcm"), *crudo(f.f, f.can)), "-af", f"atrim=start_sample={da}:end_sample={da + n},asetpts=N/SR/TB,silencedetect=n={so:.1f}dB:d={minimo:.2f}", "-f", "null", "-")) as p: p.wait(); d = p.detto()
    for k, v in re.findall(r"silence_(start|end): (-?[\d.]+)", d):
        if k == "start": a = max(0, round(float(v) * HZ))
        elif a is not None: l.append((a, min(n, round(float(v) * HZ)))); a = None
    return l + ([(a, n)] if a is not None else [])


# ── mescolare ──
def forma(t, c):
    """la curva di una dissolvenza, t da 0 a 1: dritta, dolce, piena (due che si incrociano tengono la stessa forza)"""
    return t if c == 0 else (1 - math.cos(math.pi * t)) / 2 if c == 1 else math.sin(math.pi / 2 * t)
def involucro(p, m, n, e, ce, u, cu):
    """il volume di m campioni di un pezzo lungo n, dal campione p; None: tutto uguale"""
    if p >= e and p + m <= n - u: return None
    g = [1.0] * m
    if p < e: z = min(m, e - p); g[:z] = [forma((p + i) / e, ce) for i in range(z)]
    if p + m > n - u: a = max(0, n - u - p); g[a:] = [v * forma((n - p - i) / u, cu) for i, v in enumerate(g[a:], a)]
    return g


class Mescola:
    """quello che si suona, già deciso: [(volume sinistra, volume destra, [pezzi])], un pezzo = (inizio, lungo, da, Fonte, volume, entra, curva, esce, curva)"""
    def __init__(self, tracce): self.tracce = tracce; self.fine = max((p[0] + p[1] for t in tracce for p in t[2]), default=0)
    def blocco(self, pos, n):
        """n campioni dal punto pos → sinistra, destra, il più forte di ogni traccia"""
        L = R = None; forti = []
        for gl, gr, pezzi in self.tracce:
            l = r = None
            for a, lungo, da, f, g, e, ce, u, cu in pezzi:
                s, z = max(pos, a), min(pos + n, a + lungo)
                if s >= z: continue
                ch = f.canali(da + s - a, z - s); k = g * f.k; inv = involucro(s - a, z - s, lungo, e, ce, u, cu)
                if inv: ch = [list(map(operator.mul, c, inv)) for c in ch]
                kl, kr = k * gl, k * gr; x = [v * kl for v in ch[0]]; y = x if len(ch) == 1 and kl == kr else [v * kr for v in ch[-1]]
                if l is None and z - s == n: l, r = x, y; continue
                if l is None: l, r = [0.0] * n, [0.0] * n
                elif l is r: r = [*l]
                o, q = s - pos, z - pos; l[o:q] = map(operator.add, l[o:q], x); r[o:q] = map(operator.add, r[o:q], y)
            forti.append(max(max(l), -min(l), max(r), -min(r)) if l else 0.0)
            if l: L, R = (l, r) if L is None else (list(map(operator.add, L, l)), list(map(operator.add, R, r)))
        return (L, R, forti) if L is not None else ([0.0] * n, [0.0] * n, forti)


def intreccia(l, r, f="f"):
    if f == "h": l, r = ([int(max(-1.0, min(1.0, v)) * 32767) for v in x] for x in (l, r))
    o = array.array(f, bytes(len(l) * (4 if f == "h" else 8))); o[0::2] = array.array(f, l); o[1::2] = array.array(f, r); return o


CODEC = {"wav": lambda q: ["-c:a", {"16": "pcm_s16le", "24": "pcm_s24le"}.get(q, "pcm_s24le"), "-rf64", "auto", "-f", "wav"], "mp3": lambda q: ["-c:a", "libmp3lame", "-b:a", (q if q in ("128", "192", "320") else "192") + "k", "-f", "mp3"],
         "flac": lambda q: ["-c:a", "flac", *(["-sample_fmt", "s16"] if q == "16" else ["-sample_fmt", "s32", "-bits_per_raw_sample", "24"]), "-f", "flac"], "ogg": lambda q: ["-c:a", "libvorbis", "-q:a", {"128": "4", "192": "6", "320": "9"}.get(q, "6"), "-f", "ogg"]}
def esporta(me, da, a, p, tipo, q, hz=HZ, podcast=False, titolo="", avanza=lambda v: None, fermo=lambda: False):
    """mescola da «da» ad «a» e scrive p (che non esiste ancora).  Prima un file a parte accanto, poi il nome vero"""
    p = os.path.abspath(p); t = f"{p}.{os.getpid()}.tmp"; provv = None; n = a - da; spazio(os.path.dirname(p), n * (6 if tipo == "wav" else 2)); mas = 0.0
    fuori = ["-map_metadata", "-1", *(["-metadata", "title=" + titolo] if titolo else []), "-ar", str(44100 if hz == 44100 else HZ), *CODEC[tipo](q), "file:" + t]; pezzo = 4096
    def versa(o, k):
        nonlocal mas
        for i in range(da, a, pezzo):
            if fermo(): raise Fermato()
            l, r, f = me.blocco(i, min(pezzo, a - i)); mas = max(mas, max(l), -min(l), max(r), -min(r)); o.write(intreccia(l, r)); avanza(k * (i - da) / n)
    try:
        if podcast:
            os.makedirs(AUDIO, mode=0o700, exist_ok=True); spazio(AUDIO, n * 8); fd, provv = tempfile.mkstemp(".mix", dir=AUDIO)
            with open(fd, "wb") as o: versa(o, .8)
            e = entra(provv, *crudo("f", 2)); l = forza(e); avanza(.88)
            with gira(ff("-v", "error", *e, "-af", ",".join(al_punto(l) or ["anull"]), *fuori)) as s:
                while s.poll() is None:
                    if fermo(): raise Fermato()
                    time.sleep(.05)
                if s.returncode: raise OSError(s.detto()[-300:])
        else:
            with gira(ff("-v", "error", "-protocol_whitelist", "file,pipe", *crudo("f", 2), "-i", "pipe:0", "-af", "alimiter=limit=1:level=0:latency=1", *fuori), 4 * 3600, stdin=subprocess.PIPE) as s:
                try: versa(s.stdin, 1); s.stdin.close()
                except BrokenPipeError: pass
                s.wait()
                if s.returncode: raise OSError(s.detto()[-300:])
        os.replace(t, p); return mas
    finally:
        for x in (t, provv):
            if x and os.path.exists(x): os.remove(x)


def in_flac(i, p):
    """una registrazione, stretta senza perdere niente: è così che entra nel file .onda"""
    f = Fonte(i); t = p + ".tmp"
    with gira(ff("-v", "error", *entra(via(i, "pcm"), *crudo(f.f, f.can)), *CODEC["flac"]("16" if f.f == "h" else "24"), "file:" + t)) as s:
        s.wait()
        if s.returncode: raise OSError(s.detto()[-300:])
    os.replace(t, p)
