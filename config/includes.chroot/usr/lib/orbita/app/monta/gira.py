"""Far scorrere e far uscire: fotogramma fermo, anteprima ed esportazione. I lavori stanno in fili a parte; all'interfaccia arrivano solo segnali."""
import collections, fcntl, os, threading, time
from PySide6.QtCore import QObject, QTimer, Qt, Signal

HZ = 48000; BYTE = 4


def leggi_tutto(q, vista, vale):
    """riempie «vista» dall'uscita di ffmpeg; ritorna quanti byte sono arrivati davvero"""
    n = 0
    while n < len(vista) and vale():
        k = q.stdout.readinto(vista[n:])
        if not k: break
        n += k
    return n
def tubo(q):
    try: fcntl.fcntl(q.stdout.fileno(), 1031, 1 << 20)       # F_SETPIPE_SZ: un tubo largo, meno risvegli
    except OSError: pass
    return q


class Fermo(QObject):
    """un fotogramma solo. Se ne arrivano tanti di fila (si trascina la testina) si fa l'ultimo e si saltano quelli in mezzo"""
    pronto = Signal(int, object); _guasto = Signal(str)
    def __init__(s, M): super().__init__(); s.M, s.c, s.voglio, s.via = M, threading.Condition(), None, False; threading.Thread(target=s.gira, daemon=True).start()
    def chiedi(s, n, fai):
        with s.c: s.voglio = (n, fai); s.c.notify()
    def scorda(s):
        with s.c: s.voglio = None
    def chiudi(s):
        with s.c: s.via = True; s.c.notify()
    def gira(s):
        while True:
            with s.c:
                while not s.voglio and not s.via: s.c.wait()
                if s.via: return
                (n, fai), s.voglio = s.voglio, None
            try: s.pronto.emit(n, s.M.corri(fai(), 20))
            except (s.M.Guasto, OSError) as e: s.pronto.emit(n, None); s._guasto.emit(str(e))
            except s.M.Fermato: return


class Anteprima(QObject):
    """Un ffmpeg per le immagini e uno per il suono, a misura di anteprima. Comanda il suono: si mostra il fotogramma che corrisponde
    a quello che sta uscendo dalle casse, e se il computer resta indietro si saltano fotogrammi, mai il suono. Se proprio non ce la fa,
    le immagini ripartono più avanti e più piccole."""
    quadro = Signal(int, object); posizione = Signal(int); finita = Signal(); errore = Signal(str)
    def __init__(s, M, G, P, casse=None):
        super().__init__(); s.M, s.G, s.P, s.casse = M, G, P, casse; s.va = False; s.gen = 0; s.c = threading.Condition(); s.vq, s.aq = collections.deque(), collections.deque(); s.volume = 1.; s.uscita = None; s.persi = s.mostrati = 0; s.vgen = s.livello = s.salti = 0
        s.t = QTimer(s); s.t.setTimerType(Qt.TimerType.PreciseTimer); s.t.setInterval(7); s.t.timeout.connect(s.passo)

    def parti(s, p, t, fine, W, H, F):
        s.ferma(); s.gen += 1; g = s.gen; s.livello = max(0, s.livello - (not s.salti)); s.salti = 0; s.p, s.t0, s.fine, s.F, s.piena = p, t, fine, F, (W, H); s.fps = s.P.fps(p); s.vfin = s.afin = False; s.partito = None; s.scritti = 0; s.est = 0.; s.ora = t; s.persi = s.mostrati = 0; s.nato = s.salto = time.monotonic(); s.resto = b""
        s.vq.clear(); s.aq.clear(); s.va = True; s.muto = False
        s._immagini(t); threading.Thread(target=s.suono, args=(g, p, F), daemon=True).start()
        s.uscita = s.apri_casse(); s.t.start()
    def _immagini(s, t):
        s.vgen += 1; s.W, s.H = (int(x * (1, .67, .5)[s.livello] / 2) * 2 for x in s.piena); threading.Thread(target=s.immagini, args=(s.gen, s.vgen, s.p, s.F, t), daemon=True).start()
    def apri_casse(s):
        try: return (s.casse or Casse)(s.volume)
        except Exception: return None                      # nessuna uscita audio: si va con l'orologio
    def metti_volume(s, v):
        s.volume = v
        if s.uscita: s.uscita.volume(v)
    def ferma(s):
        if not s.va: return
        s.va = False; s.gen += 1; s.t.stop()
        with s.c: s.vq.clear(); s.aq.clear(); s.c.notify_all()
        if s.uscita: s.uscita.chiudi(); s.uscita = None

    # ── fili che leggono ──
    def corsa(s, vale, blocchi, fai, coda, pieno, cadenza):
        """legge un tratto dopo l'altro; il prossimo ffmpeg parte un po' prima che finisca questo, così il passaggio non si sente"""
        pronti = collections.deque(); blocchi = iter(blocchi); aperti = []
        def apri():
            b = next(blocchi, None)
            if b: q = tubo(s.M.lancia(fai(*b))); aperti.append(q); pronti.append((b, q))
        # chi legge resta fermo sul tubo: per smettere subito si spegne ffmpeg da fuori
        def guardia():
            with s.c:
                while vale() and not chiuso: s.c.wait(.5)
            for q in list(aperti):
                if q.poll() is None: q.kill()
        chiuso = []; threading.Thread(target=guardia, daemon=True).start()
        try:
            apri()
            while pronti and vale():
                (t, n), q = pronti.popleft(); fatti = 0; tot = n * cadenza[0]
                while fatti < tot and vale():
                    z = min(cadenza[1], tot - fatti); b = bytearray(z); k = leggi_tutto(q, memoryview(b), vale)
                    if not vale(): return
                    if k < z and coda is s.vq:             # un file rovinato: si tiene l'ultima immagine buona
                        if not fatti and (e := s.M.errore(q)): s.errore.emit(e)
                        b = s.ultimo if s.ultimo else bytearray(b"\x10" * (s.W * s.H) + b"\x80" * (s.W * s.H // 2))
                    elif coda is s.vq: s.ultimo = b
                    with s.c:
                        while vale() and len(coda) >= pieno: s.c.wait(.5)
                        if not vale(): return
                        coda.append((t + fatti // cadenza[0], b))
                    fatti += z
                    if not pronti and (tot - fatti) <= cadenza[2]: apri()
                s.M.spegni(q)
            if vale():
                if coda is s.vq: s.vfin = True
                else: s.afin = True
        except (s.M.Guasto, s.M.Fermato, OSError, ValueError) as e:
            if vale(): s.vfin = s.afin = True; s.errore.emit(str(e))
        finally:
            chiuso.append(1)
            for q in aperti: s.M.spegni(q)
    def immagini(s, g, v, p, F, t0):
        s.ultimo = None; W, H = s.W, s.H; Q = W * H * 3 // 2
        s.corsa(lambda: s.gen == g and s.vgen == v, s.G.tratti(s.P, p, t0, s.fine, round(20 * s.fps)), lambda t, n: s.G.video(s.P, p, t, n, W, H, F, 2), s.vq, 20, (Q, Q, Q * round(2 * s.fps)))
    def suono(s, g, p, F):
        def tratti():
            for t, n in s.G.tratti(s.P, p, s.t0, s.fine, round(40 * s.fps), 16): a, b = s.G.campione(p, t), s.G.campione(p, t + n); yield a, b - a
        s.corsa(lambda: s.gen == g, tratti(), lambda a, n: s.G.audio(s.P, p, a, n, F), s.aq, 40, (BYTE, 9600, HZ * BYTE * 3))

    # ── il passo dell'interfaccia ──
    def passo(s):
        if not s.va: return
        ora = time.monotonic()
        if s.partito is None:                             # si parte quando ci sono immagini e suono
            if ora - s.nato < 6 and (not s.vq and not s.vfin or len(s.aq) < 3 and not s.afin): return
            s.partito = s.prima = ora
        if s.uscita:
            while s.aq or s.resto:
                if not s.resto:
                    s.resto = bytes(s.aq.popleft()[1])
                    with s.c: s.c.notify_all()
                k = s.uscita.scrivi(s.resto)
                if k <= 0: break
                s.scritti += k; s.resto = s.resto[k:]
            if s.uscita.rotta(): s.uscita.chiudi(); s.uscita = None
        dt = ora - s.prima; s.prima = ora
        if s.uscita and not (s.afin and not s.aq and not s.resto and s.uscita.dentro() <= 0):
            vero = (s.scritti - s.uscita.dentro()) / BYTE / HZ; s.est += dt; e = vero - s.est; s.est = vero if abs(e) > .12 else s.est + e * .12        # l'orologio delle casse va a scatti: si liscia
        else:
            if s.vq or s.vfin: s.est += dt
            if not s.uscita and s.aq:                     # senza casse il suono si butta via a tempo
                with s.c:
                    while s.aq and s.aq[0][0] / HZ - s.t0 / s.fps < s.est: s.aq.popleft()
                    s.c.notify_all()
        n = s.t0 + int(max(0., s.est) * s.fps + 1e-6); f = None
        with s.c:
            while s.vq and s.vq[0][0] <= n:
                if f: s.persi += 1
                f = s.vq.popleft()
            if f: s.c.notify_all()
        if f: s.mostrati += 1; s.quadro.emit(f[0], f[1]); s.ora = f[0]; s.posizione.emit(f[0])
        elif not s.vfin and n - s.ora > .7 * s.fps and ora - s.salto > 2.5 and s.fine - n > s.fps:
            s.salto = ora; s.salti += 1; s.livello = min(2, s.livello + 1)
            with s.c: s.vgen += 1; s.vq.clear(); s.c.notify_all()
            s._immagini(n + round(.5 * s.fps))
        if n >= s.fine: s.ferma(); s.posizione.emit(s.fine); s.finita.emit()


class Casse:
    """l'uscita audio del sistema"""
    def __init__(s, v):
        from PySide6.QtMultimedia import QAudio, QAudioFormat, QAudioSink, QMediaDevices
        d = QMediaDevices.defaultAudioOutput()
        if d.isNull(): raise OSError("niente casse")
        f = QAudioFormat(); f.setSampleRate(HZ); f.setChannelCount(2); f.setSampleFormat(QAudioFormat.SampleFormat.Int16); s.Q = QAudio
        s.k = QAudioSink(d, f); s.k.setBufferSize(HZ * BYTE // 4); s.k.setVolume(v); s.io = s.k.start()
        if s.k.error() != QAudio.Error.NoError or not s.io: raise OSError("casse occupate")
    def scrivi(s, b): n = min(len(b), s.k.bytesFree()) // BYTE * BYTE; return s.io.write(b[:n]) if n > 0 else 0
    def dentro(s): return max(0, s.k.bufferSize() - s.k.bytesFree())
    def rotta(s): return s.k.error() in (s.Q.Error.FatalError, s.Q.Error.IOError, s.Q.Error.OpenError)
    def volume(s, v): s.k.setVolume(v)
    def chiudi(s): s.k.reset(); s.k.stop()


# ── esportare ──
# nome: (lato corto, forma, estensione, video, suono, Mbit al secondo da mettere in conto)
_709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
def _x264(crf, tetto, preset): return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-maxrate", f"{tetto}M", "-bufsize", f"{tetto * 2}M", "-profile:v", "high", "-pix_fmt", "yuv420p", *_709, "-movflags", "+faststart", "-f", "mp4"]
USCITE = {"web": (1080, "", ".mp4", _x264(21, 12, "fast"), ["-c:a", "aac", "-b:a", "192k"], 6), "telefono": (1080, "9:16", ".mp4", _x264(21, 12, "fast"), ["-c:a", "aac", "-b:a", "192k"], 6), "leggero": (720, "", ".mp4", _x264(25, 4, "fast"), ["-c:a", "aac", "-b:a", "128k"], 2.5),
          "piena": (0, "", ".mp4", _x264(16, 80, "medium"), ["-c:a", "aac", "-b:a", "320k"], 35), "webm": (1080, "", ".webm", ["-c:v", "libvpx-vp9", "-crf", "31", "-b:v", "0", "-row-mt", "1", "-deadline", "good", "-cpu-used", "5", "-tile-columns", "2", "-g", "240", "-pix_fmt", "yuv420p", *_709, "-f", "webm"], ["-c:a", "libopus", "-b:a", "160k"], 5),
          "suono": (0, "", ".m4a", None, ["-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-f", "ipod"], .3)}
def lato_uscita(p, che):
    """la piena qualità è la misura del video più grande che c'è dentro (almeno 1080, al massimo 4K)"""
    c = USCITE[che][0]; usati = {c["m"] for c in p["pezzi"]}
    return c or max(1080, min(2160, max((min(m["w"], m["h"]) for i, m in p["media"].items() if i in usati and m["tipo"] == "video"), default=1080)))
def progetto_per(p, che):
    """in un'altra forma le immagini riempiono il quadro, se la persona non le ha già sistemate a mano"""
    f = USCITE[che][1]
    if not f or f == p["forma"]: return p
    return {**p, "forma": f, "pezzi": [{**c, "riempi": True} if c["m"] and c["zoom"] == 1 and not c["x"] and not c["y"] and not c["rot"] else c for c in p["pezzi"]]}
def stima(P, p, che): return int(P.durata(p) / P.fps(p) * USCITE[che][5] * 125000)


class Esporta(QObject):
    avanti = Signal(float, float); fatto = Signal(str, str); guasto = Signal(str)
    def __init__(s, M, G, P): super().__init__(); s.M, s.G, s.P = M, G, P; s.stop = threading.Event(); s.va = False
    def parti(s, p, che, dove, F):
        s.stop.clear(); s.va = True; threading.Thread(target=s.lavora, args=(p, che, dove, F), daemon=True).start()
    def annulla(s): s.stop.set()
    def lavora(s, p, che, dove, F):
        M, G, P = s.M, s.G, s.P; p = progetto_per(p, che); _, _, est, vid, aud, _ = USCITE[che]; N = P.durata(p); fps = P.fps(p); W, H = G.misure(P, p, lato_uscita(p, che)); enc = None; attivi = []; parte = None
        pcm = os.path.join(M.CACHE, f"suono-{os.getpid()}.pcm"); s.segno = time.monotonic(); vivo = threading.Event()
        def guardia():                                    # niente si muove da due minuti: qualcosa è rotto
            while not vivo.wait(.3):
                fermo = time.monotonic() - s.segno > 120
                if s.stop.is_set() or fermo:
                    s.lento = fermo
                    for q in list(attivi):
                        if q.poll() is None: q.kill()
        def spazio():
            if M.liberi(os.path.dirname(dove)) < 2e8 or M.liberi(M.CACHE) < 1e8: raise M.Guasto("spazio")
        s.lento = False; threading.Thread(target=guardia, daemon=True).start()
        try:
            os.makedirs(os.path.dirname(dove), exist_ok=True); os.makedirs(M.CACHE, mode=0o700, exist_ok=True); parte = os.path.join(os.path.dirname(dove), f".{os.path.basename(dove)[:180]}.{os.getpid()}.parte")
            if M.liberi(os.path.dirname(dove)) < stima(P, p, che) * 1.3 + 3e8 or M.liberi(M.CACHE) < N / fps * HZ * BYTE + 2e8: raise M.Guasto("spazio")
            if not N: raise M.Guasto("vuoto")
            mancati = set(); peso_a = .06 if vid else .9
            with open(pcm, "wb") as f:                    # prima tutto il suono, al campione
                for t, n in G.tratti(P, p, 0, N, round(60 * fps), 16):
                    a, b = G.campione(p, t), G.campione(p, t + n); q = M.lancia(G.audio(P, p, a, b - a, F)); attivi.append(q); serve = (b - a) * BYTE; avuti = 0; buf = memoryview(bytearray(1 << 18))
                    while avuti < serve and not s.stop.is_set():
                        k = q.stdout.readinto(buf[:min(len(buf), serve - avuti)])
                        if not k: break
                        f.write(buf[:k]); avuti += k; s.segno = time.monotonic()
                    if s.stop.is_set(): raise M.Fermato()
                    if avuti < serve:
                        if avuti == 0 and (e := M.errore(q)): raise M.Guasto(e)
                        f.write(bytes(serve - avuti)); mancati.add(t)
                    attivi.remove(q); M.spegni(q); spazio(); s.avanti.emit((t + n) / N * peso_a, -1.)
            ing = (["-f", "rawvideo", "-pix_fmt", "yuv420p", "-video_size", f"{W}x{H}", "-framerate", f"{p['fps'][0]}/{p['fps'][1]}", "-i", "pipe:0"] if vid else []) + ["-f", "s16le", "-ar", str(HZ), "-ac", "2", "-i", M.file(pcm)]
            mappa = ["-map", "0:v", "-map", "1:a", *vid[:-2]] if vid else ["-map", "0:a"]
            enc = M.lancia([*M.SOLO, *ing, *mappa, *aud, *(vid[-2:] if vid else []), M.file(parte)], stdin=-1 if vid else None, stdout=-3); attivi.append(enc)
            if vid:
                Q = W * H * 3 // 2; buf = bytearray(Q); mv = memoryview(buf); fatti = 0; inizio = time.monotonic(); mostra = 0.; ultimo = None
                for t, n in G.tratti(P, p, 0, N, round(30 * fps), 12):
                    q = tubo(M.lancia(G.video(P, p, t, n, W, H, F))); attivi.append(q)
                    for i in range(n):
                        k = leggi_tutto(q, mv, lambda: not s.stop.is_set())
                        if s.stop.is_set(): raise M.Fermato()
                        if k < Q:                         # il file ha un buco: si tiene l'ultima immagine e lo si dice alla fine
                            if s.lento: raise M.Guasto("troppo lento")
                            if i == 0 and (e := M.errore(q)) and ultimo is None: raise M.Guasto(e)
                            mancati.add(t + i); mv[:] = ultimo or b"\x10" * (W * H) + b"\x80" * (Q - W * H)
                        elif i == n - 1 or not fatti % 30: ultimo = bytes(buf)
                        enc.stdin.write(mv); fatti += 1; ora = s.segno = time.monotonic()
                        if ora - mostra > .25:
                            mostra = ora; r = (ora - inizio) / fatti * (N - fatti); s.avanti.emit(peso_a + (.98 - peso_a) * fatti / N, r if ora - inizio > 2 else -1.)
                            spazio()
                    attivi.remove(q); M.spegni(q)
                enc.stdin.close()
            s.segno = time.monotonic()
            while enc.poll() is None:
                if s.stop.wait(.1): raise M.Fermato()
                if vid is None: s.segno = time.monotonic()
            if s.stop.is_set(): raise M.Fermato()
            if enc.returncode: raise M.Guasto(M.errore(enc) or "ffmpeg")
            f = P_libero(dove); os.replace(parte, f); parte = None; s.va = False; s.avanti.emit(1., 0.); s.fatto.emit(f, str(len(mancati)) if mancati else "")
        except M.Fermato: s.va = False; s.guasto.emit("annullato")
        except BrokenPipeError: s.va = False; s.guasto.emit("annullato" if s.stop.is_set() else (M.errore(enc) if enc else "") or "ffmpeg")
        except (M.Guasto, OSError, ValueError) as e: s.va = False; s.guasto.emit("annullato" if s.stop.is_set() else "spazio" if getattr(e, "errno", 0) == 28 else str(e))
        finally:
            vivo.set()
            for q in attivi: M.spegni(q)
            for f in (pcm, parte):
                try: f and os.unlink(f)
                except OSError: pass


def P_libero(p):
    b, e = os.path.splitext(p); i = 2
    while os.path.lexists(p): p = f"{b} ({i}){e}"; i += 1
    return p
