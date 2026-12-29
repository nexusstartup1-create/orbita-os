"""Onda usata davvero: mouse e tasti veri sulla finestra, e l'audio misurato campione per campione.   python3 -B prove/prova-onda.py [CASO…] [--foto CARTELLA] [--scuro]
(serve PySide6 con QtTest, ffmpeg e QtMultimedia: immagine orbita-banco-media).  Casse e microfono qui sono finti: ricordano quello che arriva, o mandano un tono.
casi: suono apri monta dissolvi ascolta registra pulisci salva esporta strani peso foto   (senza niente: tutti tranne foto e peso)"""
import array, glob, importlib.util, json, math, os, random, struct, subprocess, sys, tempfile, time, wave, zipfile
AR = sys.argv[1:]; FOTO = AR[AR.index("--foto") + 1] if "--foto" in AR else ""; SCURO = "--scuro" in AR; CASI = [a for a in AR if not a.startswith("--") and a != FOTO] or ["suono", "apri", "monta", "dissolvi", "ascolta", "registra", "pulisci", "salva", "esporta", "strani"]
H = tempfile.mkdtemp(); os.environ.update(QT_QPA_PLATFORM=os.environ.get("PIATTA", "offscreen"), QT_QUICK_BACKEND="software", QSG_RENDER_LOOP="basic", HOME=H, XDG_RUNTIME_DIR=H); os.makedirs(H + "/Musica"); os.makedirs(H + "/.config/orbita"); open(H + "/.config/orbita/tema-app", "w").write("scuro" if SCURO else "chiaro")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); A = R + "/usr/lib/orbita/app"
def porta(n, f): s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m = porta("app", A + "/orbita-app.py"); app = m.QGuiApplication([])
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, QTimer, QUrl, qInstallMessageHandler
from PySide6.QtGui import QFontDatabase, QKeyEvent, QMouseEvent, QWheelEvent
from PySide6.QtTest import QTest
for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True): QFontDatabase.addApplicationFont(f)
X = porta("onda", A + "/onda.py"); su, pz, cs = X.su, X.pz, X.cs; HZ = 48000; K = Qt.Key; CT, SH, AL, NO = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.NoModifier; SX = Qt.MouseButton.LeftButton
male = []; fatte = 0; guai = []
qInstallMessageHandler(lambda t, c, x: (guai.append(x), print("   qml:", x, flush=True)) if ("nda" in x or "Error" in x or "qml" in x) and "propagate" not in x and "multimedia" not in x and not (F.chiude and "null" in x) else None)
def ok(t, c, extra=""):
    global fatte; fatte += 1; c or male.append(t); print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {extra}"), flush=True)
def gira(s=.05):
    f = time.time() + s
    while time.time() < f: app.processEvents(); time.sleep(.003)
def aspetta(f, t=30):
    z = time.time() + t
    while time.time() < z and not f(): gira(.02)
    return f()
def figli(o): return [o] + [y for x in o.childItems() for y in figli(x)]

# ── audio finto, ma misurabile ──
def tono(f, s, a=.5): return [a * math.sin(2 * math.pi * f * i / HZ) for i in range(round(s * HZ))]
def wav(p, *ch, hz=HZ):
    x = array.array("h", [round(max(-1, min(1, v)) * 32767) for t in zip(*ch) for v in t])
    with wave.open(p, "wb") as w: w.setnchannels(len(ch)); w.setsampwidth(2); w.setframerate(hz); w.writeframes(x.tobytes())
    return p
def leggi(p):
    """un file qualsiasi, riletto da ffmpeg da solo (non da Onda) → canali"""
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", p], capture_output=True).stdout)["streams"][0]; n = j["channels"]; x = array.array("f"); x.frombytes(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-"], capture_output=True).stdout); return [x[c::n] for c in range(n)], j
def rms(x): return math.sqrt(math.sumprod(x, x) / max(1, len(x)))
def db(x): return 20 * math.log10(max(x, 1e-9))
def quanto(x, f, hz=HZ):
    """quanto c'è della frequenza f (ampiezza del tono)"""
    s = c = 0.0
    for i, v in enumerate(x): s += v * math.sin(2 * math.pi * f * i / hz); c += v * math.cos(2 * math.pi * f * i / hz)
    return 2 * math.hypot(s, c) / len(x)
def freq(x, hz=HZ): z = [i for i in range(1, len(x)) if x[i - 1] < 0 <= x[i]]; return (len(z) - 1) * hz / (z[-1] - z[0])


class Orecchio(cs.Muta):
    """casse finte: il tempo passa, e quello che «suona» resta qui"""
    muta = False
    def __init__(s): super().__init__(); s.b = b""; s.v = 1; Orecchio.ultimo = s
    def scrivi(s, b, n): super().scrivi(b, n); s.b += b
    def volume(s, v): s.v = v
    def sentito(s): x = array.array("f"); x.frombytes(s.b); return x[0::2], x[1::2]
class Micro:
    """microfono finto: un tono da 440 Hz, o il silenzio"""
    cosa = "tono"; vivi = 0
    def __init__(s, chiave, can, arriva):
        if s.cosa == "manca": raise cs.NienteMicrofono("Non trovo nessun microfono. Collegane uno, o accendilo in Impostazioni › Audio, e riprova.")
        s.can, s.arriva, s.i = can, arriva, 0; s.t = QTimer(interval=20); s.t.timeout.connect(s.manda); s.cosa != "morto" and s.t.start(); Micro.vivi += 1
    def manda(s): n = 960; x = [round(.4 * 32767 * math.sin(2 * math.pi * 440 * (s.i + j) / HZ)) if s.cosa == "tono" else 0 for j in range(n)]; s.i += n; s.arriva(array.array("h", x if s.can == 1 else [v for w in x for v in (w, w)]))
    def ferma(s): s.t.stop(); Micro.vivi -= 1


class F:
    """una finestra di Onda"""
    chiude = False        # mentre si smonta la finestra i pezzi di QML perdono la tela prima del resto
    def __init__(s, *arg, misura=None, vero=False):
        s.sys = m.Sys(list(arg)); s.t = X.Onda(); s.avvisi = []; s.t.avviso.connect(lambda a, b: s.avvisi.append((a, b))); s.usciti = []; s.t.esportato.connect(lambda p, n: s.usciti.append((p, n)))
        if not vero: s.t.uscita = Orecchio; s.t.microfono = Micro; s.t.ascolta_ingressi = lambda: [("mic", "Microfono di prova"), ("due", "Altro ingresso")]
        s.e = m.QQmlApplicationEngine(); s.e.addImageProvider("tema", m.Icons()); c = s.e.rootContext(); c.setContextProperty("Sys", s.sys); c.setContextProperty("Ond", s.t); s.e.load(QUrl.fromLocalFile(A + "/Onda.qml"))
        if not s.e.rootObjects(): sys.exit("non si apre")
        s.w = s.e.rootObjects()[0]; s.w.resize(*(misura or (1360, 860))); s.w.requestActivate(); QTest.qWaitForWindowExposed(s.w); gira(.2); s.n = next(x for x in figli(s.w.contentItem()) if x.metaObject().className().startswith("Nastro"))
    d = property(lambda s: s.t.d); tr = property(lambda s: s.t.tracce)
    def pezzi(s, i=0): return s.tr[i]["pezzi"]
    def P(s, p, i=0, y=.6):
        """un punto del nastro (in campioni, traccia, altezza da 0 a 1) → finestra.  i = -1: il righello"""
        q = s.n.mapToItem(s.w.contentItem(), QPointF(s.n.xDi(p), 16 if i < 0 else s.n.riga(i) + 2 + (s.n.alta() - 4) * y)); return QPoint(round(q.x()), round(q.y()))
    def clic(s, p, i=0, y=.6, mod=NO, tasto=SX): q = s.P(p, i, y); QTest.mouseMove(s.w, q); QTest.mouseClick(s.w, tasto, mod, q); gira(.03)
    def tira(s, a, b, mod=NO, passi=10, lascia=True):
        a, b = (x if isinstance(x, QPoint) else s.P(*x) for x in (a, b)); QTest.mouseMove(s.w, a); app.processEvents(); QTest.mousePress(s.w, SX, mod, a)
        for i in range(1, passi + 1): q = QPointF(round(a.x() + (b.x() - a.x()) * i / passi), round(a.y() + (b.y() - a.y()) * i / passi)); app.sendEvent(s.w, QMouseEvent(QEvent.Type.MouseMove, q, q, Qt.MouseButton.NoButton, SX, mod)); gira(.008)
        if lascia: QTest.mouseRelease(s.w, SX, mod, b); gira(.04)
    def k(s, key, mod=NO, n=1):
        for _ in range(n): QTest.keyClick(s.w, key, mod); gira(.02)
    def scrivi(s, t):
        for c in t: [app.sendEvent(s.w, QKeyEvent(q, 0, NO, c)) for q in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease)]; app.processEvents()
    def cerca(s, nome):
        from PySide6.QtQml import QQmlProperty
        return [x for x in figli(s.w.contentItem()) if x.isVisible() and x.isEnabled() and x.width() > 0 and (x.property("nome") == nome or x.property("text") == nome or x.property("title") == nome) and all(True for _ in ())]
    def premi(s, nome, i=0):
        """clic vero su quello che porta questo nome"""
        l = s.cerca(nome)
        if len(l) <= i and not l: return ok(f"c'è «{nome}»", False)
        x = l[i]; q = x.mapToItem(s.w.contentItem(), QPointF(x.width() / 2, x.height() / 2)).toPoint(); QTest.mouseMove(s.w, q); QTest.mouseClick(s.w, SX, NO, q); gira(.05); return True
    def foto(s, n): gira(.5); FOTO and (os.makedirs(FOTO, exist_ok=True), s.w.grabWindow().save(f"{FOTO}/{n}{'-scuro' if SCURO else ''}.png"))
    def dorme(s, t=60): r = aspetta(lambda: not s.t._in_corso() and not s.t._tf.isActive(), t); gira(.06); return r
    def metti(s, *pp, a=-1, tr=-1): s.t.importa(list(pp), a, tr); s.dorme(); gira(.05)
    def nuovo(s, k="vuoto"): s.t.modello(k, "", []); gira(.05)
    def mix(s, da, n): return s.t.piano().blocco(da, n)
    def via(s): F.chiude = True; s.t.chiudi(); s.w.setProperty("via", True); s.w.close(); s.e.deleteLater(); gira(.05); F.chiude = False


def vicino(a, b, e): return abs(a - b) <= e
T1 = wav(H + "/Musica/tono.wav", tono(440, 4)); T2 = wav(H + "/Musica/alto.wav", tono(1000, 3, .3), tono(1500, 3, .3))
for caso in CASI:
    print("──", caso, flush=True); t0 = time.time(); Micro.cosa = "tono"
    if caso == "suono":        # senza finestra: leggere, mescolare
        for e, tol in (("mp3", .03), ("flac", 0), ("ogg", .04), ("m4a", .05), ("aiff", 0)):
            p = f"{H}/x.{e}"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", T1, p]); i = su.importa(p, "s" + e + "000000"); f = su.Fonte(i); x = f.canali(HZ, 9600)[0]; v = [q * f.k for q in x]
            ok(f"{e}: durata, frequenza e livello", vicino(f.n, 4 * HZ, 1100) and vicino(freq(v), 440, .5) and vicino(max(v), .5, .01 + tol), (f.n, freq(v), max(v)))
        p = H + "/44.wav"; wav(p, [.5 * math.sin(2 * math.pi * 1000 * i / 44100) for i in range(44100)], hz=44100); f = su.Fonte(su.importa(p, "s44")); ok("da 44100 a 48000: stessa durata e stessa nota", vicino(f.n, HZ, 2) and vicino(freq(f.canali(4800, 24000)[0]), 1000, .5), f.n)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=300:d=1", "-af", "volume=0.001", "-c:a", "pcm_s24le", H + "/24.wav"]); f = su.Fonte(su.importa(H + "/24.wav", "s24")); ok("i 24 bit restano fini", f.f == "f" and vicino(max(f.canali(0, 48000)[0]), .000125, .000002), max(f.canali(0, 48000)[0]))
        f = su.Fonte(su.importa(T2, "sst")); ok("stereo: ogni lato il suo", f.can == 2 and vicino(freq(f.canali(0, 48000)[0]), 1000, .5) and vicino(freq(f.canali(0, 48000)[1]), 1500, .5))
        random.seed(2); r = [random.uniform(-.9, .9) for _ in range(300000)]; f = su.Fonte(su.importa(wav(H + "/r.wav", r), "sr")); buoni = True
        for passo in (1.5, 7, 100, 128, 900, 5000, 40000):
            for i, (lo, hi) in enumerate(f.picchi.colonne(f, 0, 0, passo, min(200, int(300000 / passo)))):
                a, z = int(i * passo), max(int(i * passo) + 1, int((i + 1) * passo)); v = f.canali(a, z - a)[0]; buoni = buoni and lo <= min(v) * f.k + 1e-6 and hi >= max(v) * f.k - 1e-6
        ok("a ogni ingrandimento nessun picco sparisce", buoni); q = max(abs(v) for v in f.canali(100000, 100000)[0]) * f.k; ok("il massimo di un tratto", vicino(f.picchi.massimo(100096, 99904), q, .002), q)
        me = su.Mescola([(1, 1, [(1000, 5000, 20, f, .5, 0, 0, 0, 0)])]); l, r_, _ = me.blocco(0, 7000); v = f.canali(20, 5000)[0]; ok("un pezzo cade sul campione giusto", max(map(abs, l[:1000])) == 0 and max(map(abs, l[6000:])) == 0 and max(abs(a - b * f.k * .5) for a, b in zip(l[1000:6000], v)) < 1e-9)
        l2 = [x for i in range(0, 7000, 700) for x in me.blocco(i, 700)[0]]; ok("a blocchi o tutto insieme è uguale", max(abs(a - b) for a, b in zip(l, l2)) < 1e-12)
    if caso == "apri":
        f = F(); ok("si parte dalla schermata iniziale", f.t.inizio); f.foto("inizio-vuoto"); f.premi("Podcast a due"); ok("podcast: tre tracce col loro nome", [t["nome"] for t in f.tr] == ["Voce 1", "Voce 2", "Musica"] and f.tr[2]["vol"] == -14 and not f.t.inizio)
        f.metti(T1); c = f.pezzi()[0]; ok("il tono è sulla prima traccia, lungo quattro secondi", c["n"] == 4 * HZ and c["a"] == 0 and c["nome"] == "tono"); ok("la vista lo mostra tutto", vicino(f.n._passo * f.n.width() / HZ, 4.24, .1), f.n._passo)
        f.metti(T2, a=HZ, tr=1); ok("un altro sulla seconda, a un secondo", f.pezzi(1)[0]["a"] == HZ); f.metti(T2, a=0, tr=0); ok("dove è già occupato va su un'altra traccia", len(f.pezzi(2)) == 1, [len(t["pezzi"]) for t in f.tr])
        z = f.n._passo; q = f.P(2 * HZ); w = QWheelEvent(QPointF(q), QPointF(q), QPoint(), QPoint(0, 240), Qt.MouseButton.NoButton, CT, Qt.ScrollPhase.NoScrollPhase, False); app.sendEvent(f.w, w); gira(); ok("Ctrl e rotella: più vicino, fermo sotto al mouse", f.n._passo < z and vicino(f.P(2 * HZ).x(), q.x(), 2), (f.n._passo, f.P(2 * HZ), q))
        for _ in range(24): f.k(K.Key_Plus, CT)
        ok("fino ai singoli campioni", f.n._passo < .1, f.n._passo); f.foto("campioni"); f.k(K.Key_0, CT); ok("e di nuovo tutto", f.n._sx == 0 and f.n._passo > 100)
        f.k(K.Key_Z, CT, 3); ok("annulla: via i tre audio", not pz.tutti(f.tr)); f.k(K.Key_Y, CT, 3); ok("ripeti: di nuovo lì", len(pz.tutti(f.tr)) == 3); f.via()
    if caso == "monta":
        f = F(); f.nuovo(); f.metti(T1); f.clic(1.5 * HZ); p = f.t._pos; ok("un clic mette il cursore", vicino(p, 1.5 * HZ, f.n._passo) and len(f.t.sel) == 1, p); f.k(K.Key_S); l = f.pezzi(); ok("S divide proprio lì", len(l) == 2 and l[0]["n"] == p and l[1]["a"] == p and l[1]["da"] == p and l[0]["n"] + l[1]["n"] == 4 * HZ, [(c["a"], c["da"], c["n"]) for c in l])
        a = su.Fonte(l[0]["m"]).canali(0, 4 * HZ)[0]; ok("diviso, suona identico", max(abs(x - y / 32768) for x, y in zip(f.mix(0, 4 * HZ)[0], a)) < 1e-9)
        f.tira((3 * HZ, 0), (3 * HZ + 60 * f.n._passo, 1)); d = f.pezzi(1)[0]; ok("trascinato sulla traccia sotto, 60 punti più in là", len(f.pezzi()) == 1 and vicino(d["a"], p + 60 * f.n._passo, 2 * f.n._passo), d["a"])
        f.tira((d["a"] + HZ, 1), (HZ + 3 * f.n._passo, 1)); ok("la calamita lo attacca al bordo", f.pezzi(1)[0]["a"] in (0, p), f.pezzi(1)[0]["a"]); f.k(K.Key_Z, CT); f.k(K.Key_Z, CT); ok("due annulla", len(f.pezzi()) == 2)
        c = f.pezzi()[1]; n0, a0 = c["n"], c["a"]; f.clic(3 * HZ); f.tira((pz.fine(c), 0), (pz.fine(c) - 80 * f.n._passo, 0), AL); c = f.pezzi()[1]; ok("accorciato dal bordo destro", vicino(c["n"], n0 - 80 * f.n._passo, 2 * f.n._passo) and c["a"] == a0, c["n"]); f.tira((pz.fine(c), 0), (pz.fine(c) + 300 * f.n._passo, 0), AL); ok("riallungato si ferma dove finisce l'audio", f.pezzi()[1]["n"] == n0, f.pezzi()[1]["n"])
        f.clic(3 * HZ); f.tira((a0, 0), (a0 + 50 * f.n._passo, 0), AL); c = f.pezzi()[1]; ok("dal bordo sinistro resta fermo il suono", c["a"] > a0 and c["a"] == c["da"], (c["a"], c["da"])); x = f.mix(c["a"], 4800)[0]; ok("e si sente lo stesso punto", max(abs(u - v / 32768) for u, v in zip(x, su.Fonte(c["m"]).canali(c["a"], 4800)[0])) < 1e-9)
        f.k(K.Key_Z, CT); f.n.vista(0, 8 * HZ / f.n.width()); f.clic(.5 * HZ); f.k(K.Key_C, CT); f.clic(5 * HZ, 1); f.k(K.Key_V, CT); ok("copia e incolla sull'altra traccia, nel cursore", len(f.pezzi(1)) == 1 and vicino(f.pezzi(1)[0]["a"], 5 * HZ, f.n._passo), f.pezzi(1))
        f.k(K.Key_D, CT); l = f.pezzi(1); ok("duplica lo mette subito dopo", len(l) == 2 and l[1]["a"] == pz.fine(l[0])); f.k(K.Key_Delete); ok("Canc elimina", len(f.pezzi(1)) == 1)
        f.n.adatta(); f.tira((HZ, -1), (2 * HZ, -1), AL); ok("sul righello si sceglie un tratto", f.t.zona and vicino(f.t.zona[1] - f.t.zona[0], HZ, 3 * f.n._passo), f.t.zona); f.t.sel = {c["id"] for c in f.pezzi()}; z = f.t.zona; t = sum(c["n"] for c in f.pezzi()); f.k(K.Key_Delete, SH); l = f.pezzi(); ok("Maiusc Canc toglie il tratto e accosta", sum(c["n"] for c in l) == t - (z[1] - z[0]) and all(l[i + 1]["a"] == pz.fine(l[i]) for i in range(len(l) - 1)), [(c["a"], c["n"]) for c in l])
        x = f.mix(z[0], 480)[0]; ok("dopo il taglio c'è il campione giusto", vicino(x[0], su.Fonte(l[-1]["m"]).canali(z[1], 1)[0][0] / 32768, 1e-9)); f.foto("montaggio")
        f.premi("Muto, Traccia 1"); ok("muto con un clic", f.tr[0]["muto"] and max(map(abs, f.mix(0, 4800)[0])) == 0); f.premi("Muto, Traccia 1"); f.premi("Solo questa, Traccia 2"); ok("solo: le altre tacciono", max(map(abs, f.mix(0, 4800)[0])) == 0); f.premi("Solo questa, Traccia 2")
        i = f.tr[0]["id"]; f.t.traccia(i, "vol", -6); f.t.traccia(i, "bil", 1); a, b, _ = f.mix(4800, 4800); ok("volume -6 dB e tutto a destra", max(map(abs, a)) == 0 and vicino(db(max(b)), db(.5) - 6, .02), db(max(b))); f.k(K.Key_M); ok("M: muto dalla tastiera", f.tr[f.t.att]["muto"]); f.via()
    if caso == "dissolvi":
        f = F(); f.nuovo(); f.metti(wav(H + "/uno.wav", [.5] * (4 * HZ))); f.clic(HZ); c = f.pezzi()[0]; r = f.n.zona_di(0, c); a = f.n.mapToItem(f.w.contentItem(), QPointF(r.left() + 9, r.top() + 10)).toPoint(); w = 100
        f.tira(a, a + QPoint(w, 0)); c = f.pezzi()[0]; e = c["e"]; ok("il pallino trascinato fa entrare piano", vicino(e, w * f.n._passo, 3 * f.n._passo), e); x = f.mix(0, 2 * HZ)[0]; ok("curva dolce: zero, metà, pieno", x[0] == 0 and vicino(x[e // 2], .25, .001) and vicino(x[e], .5, .001) and all(x[i] <= x[i + 1] + 1e-9 for i in range(e - 1)), (x[0], x[e // 2], x[e]))
        f.premi("Dritta"); x = f.mix(0, 2 * HZ)[0]; ok("curva dritta", vicino(x[e // 4], .125, .001), x[e // 4]); f.t.metti("u", HZ); x = f.mix(3 * HZ, HZ)[0]; ok("esce in un secondo", vicino(x[0], .5, .001) and vicino(x[HZ // 2], .25, .001) and x[-1] < .001, (x[0], x[HZ // 2], x[-1])); f.foto("dissolvenze")
        f.nuovo(); f.metti(T1); f.t.vai(2 * HZ); f.k(K.Key_S); f.k(K.Key_X); l = f.pezzi(); ok("incrocia: un secondo a cavallo del taglio", len(l) == 2 and l[0]["n"] == 2.5 * HZ and l[1]["a"] == 1.5 * HZ and l[0]["u"] == l[1]["e"] == HZ, [(c["a"], c["n"], c["e"], c["u"]) for c in l])
        f.nuovo(); f.metti(T1); f.metti(T2, a=3 * HZ, tr=0); f.t.sel = {f.pezzi(1)[0]["id"]} if f.pezzi(1) else f.t.sel; ok("occupato: va sotto", len(f.pezzi(1)) == 1); f.tira((4 * HZ, 1), (4 * HZ, 0)); l = f.pezzi(); ok("posato sopra il bordo di un altro si incrociano da soli", len(l) == 2 and l[0]["u"] == l[1]["e"] > 0 and l[0]["cu"] == 2, [(c["a"], c["n"], c["e"], c["u"]) for c in l])
        a, z = l[1]["a"], pz.fine(l[0]); x = f.mix(a, z - a)[0]; k = (z - a) // 2; q = x[k - 2400:k + 2400]; ok("a metà incrocio i due toni hanno la stessa forza tenuta (0,707)", vicino(quanto(q, 440), .5 * .7071, .01) and vicino(quanto(q, 1000), .3 * .7071, .01), (quanto(q, 440), quanto(q, 1000)))
        f.n.adatta(); f.tira((4.5 * HZ, 0), (6.5 * HZ, 0)); l = f.pezzi(); ok("allontanati, l'incrocio sparisce", l[0]["u"] == 0 and l[1]["e"] == 0, l); f.via()
    if caso == "ascolta":
        f = F(); f.nuovo(); f.metti(T1); f.t.vai(HZ); q = f.t._pos; f.w.contentItem(); f.n.forceActiveFocus(); f.k(K.Key_Space); ok("Spazio: parte", f.t.giro is not None); t = time.time(); p0 = f.t._pos; gira(1.0); p1 = f.t._pos; dt = time.time() - t; ok("il cursore va a tempo", vicino((p1 - p0) / HZ, dt, .08), ((p1 - p0) / HZ, dt)); ok("i livelli dicono -6 dB", vicino(f.t.livello[0], -6, .3), f.t.livello)
        o = Orecchio.ultimo; x, y = o.sentito(); r = su.Fonte(f.pezzi()[0]["m"]).canali(q, len(x))[0]; ok("alle casse arrivano i campioni giusti, dal punto giusto", len(x) > HZ and max(abs(a - b / 32768) for a, b in zip(x, r)) < 1e-6 and x == y); f.foto("ascolto")
        n0 = len(x); f.t.traccia(f.tr[0]["id"], "vol", -20); gira(.6); x = o.sentito()[0]; ok("il volume si muove mentre suona", vicino(db(max(x[-4800:])), db(.5) - 20, .2), db(max(x[-4800:]))); f.t.annulla(); f.t.volume = .25; ok("il volume d'ascolto va alle casse", o.v == .25)
        f.k(K.Key_Space); ok("Spazio: si ferma", f.t.giro is None); f.t.zona = (HZ, HZ + 9600); f.t.ripete = True; f.t.suona(); gira(.8); x = Orecchio.ultimo.sentito()[0]; r = su.Fonte(f.pezzi()[0]["m"]).canali(HZ, 9600)[0]; ok("in tondo: il giro ricomincia senza buchi", len(x) > 19200 and max(abs(a - b / 32768) for a, b in zip(x[9600:19200], r)) < 1e-6 and HZ <= f.t._pos <= HZ + 9600, (len(x), f.t._pos)); f.t.ferma(); f.t.ripete = False; f.t.zona = None
        f.t.vai(3.7 * HZ); f.t.suona(); ok("alla fine si ferma da solo", aspetta(lambda: f.t.giro is None, 3) and vicino(f.t._pos, 4 * HZ, 2100), f.t._pos); n = [t for t in __import__("threading").enumerate() if "_prepara" in t.name]; f.via()
        f = F(vero=True); f.nuovo(); f.metti(T1); f.t.suona(); gira(.5); ok("senza casse vere: un messaggio, e il cursore va", any("casse" in a for a, _ in f.avvisi) and f.t._pos > .2 * HZ, (f.avvisi, f.t._pos)); f.via()
    if caso == "registra":
        f = F(); f.premi("Registra"); gira(.2); ok("Registra dalla prima schermata apre il microfono in prova", f.t.prova is not None and not f.t.inizio); gira(.2); ok("si vede il livello", vicino(f.t.livello[0], db(.4), .5), f.t.livello); f.foto("registra"); f.premi("Registra adesso"); gira(1.0); ok("sta registrando", f.t.reg and f.t.reg["n"] > .6 * HZ and Micro.vivi == 1); f.foto("registrando")
        b = [n for n in os.listdir(su.AUDIO) if n.endswith(".reg")]; ok("intanto è già sul disco", len(b) == 1 and os.path.getsize(su.AUDIO + "/" + b[0][:-3] + "tmp") > HZ); f.k(K.Key_R); c = f.pezzi()[0]; x = su.Fonte(c["m"]).canali(4800, 24000)[0]; ok("R ferma: il pezzo c'è, col tono giusto", f.t.reg is None and vicino(freq(x), 440, .5) and vicino(max(x) / 32768, .4, .001) and Micro.vivi == 0, (c["n"], freq(x)))
        q = f.t._pos; ok("il cursore è alla fine", q == pz.fine(c)); f.t.vai(0); f.k(K.Key_R); f.premi("Registra adesso"); gira(.5); ok("sopra a un pezzo: passa a una traccia libera, e intanto si sente il resto", f.t.reg and f.t.reg["tr"] == 1 and f.t.giro is not None); f.t.ferma(); ok("due tracce piene", len(f.pezzi()) == 1 and len(f.pezzi(1)) == 1); f.k(K.Key_Z, CT); ok("annulla toglie l'ultima registrazione", len(pz.tutti(f.tr)) == 1)
        # la corrente se ne va a metà
        f.t.incidi(False); gira(.6); b = f.t.bozza; n = f.t.reg["n"]; f.t.reg["f"].flush(); f.t.mic.ferma(); f.t.reg = None; f.t._tr.stop(); f.t.lucchetto.close(); f.t.lucchetto = None; f.t._scritto = False; f.t._tb.stop(); g = F(); g.t.apri(os.path.join(X.BOZZE, b + ".json")); g.dorme(); ok("dopo un guasto la registrazione a metà torna", len(pz.tutti(g.tr)) == 2 and any(c["n"] == n for c in pz.tutti(g.tr)) and any("a metà" in a for a, _ in g.avvisi), (n, g.avvisi, [c["n"] for c in pz.tutti(g.tr)])); g.via()
        Micro.cosa = "manca"; f = F(vero=False); f.t.ascolta_ingressi = lambda: []; f.nuovo("voce"); f.k(K.Key_R); gira(.2); ok("senza microfono: lo dice, e non si blocca", bool(f.cerca("Nessun microfono")) and bool(f.cerca("Riprova"))); f.foto("senza-microfono"); f.premi("Annulla", -1); f.t.incidi(); ok("e non resta niente a metà", f.t.reg is None and any("microfono" in a for a, _ in f.avvisi) and not [n for n in os.listdir(su.AUDIO) if n.endswith(".tmp")], (f.avvisi, os.listdir(su.AUDIO)))
        Micro.cosa = "morto"; f.t.incidi(); gira(4.3); ok("un microfono che non manda niente si ferma da solo, con un messaggio", f.t.reg is None and any("non manda" in a for a, _ in f.avvisi), f.avvisi); f.via()
        f = F(vero=True); f.nuovo("voce"); f.t.incidi(); ok("il microfono vero, che qui non c'è: messaggio", f.t.reg is None and any("microfono" in a for a, _ in f.avvisi), f.avvisi); f.via()
    if caso == "pulisci":
        random.seed(5); v = [((.4 if i < 4 * HZ else .06) * math.sin(2 * math.pi * 500 * i / HZ) if (i // HZ) % 2 == 0 else 0) + random.gauss(0, .006) for i in range(8 * HZ)]; f = F(); f.nuovo("voce"); f.metti(wav(H + "/Musica/voce.wav", v)); f.clic(.5 * HZ); f.premi("Pulisci"); L = lambda a: db(rms(f.mix(round(a * HZ), 9600)[0]))
        t0_, p0_, q0 = L(2.5), L(4.5), L(1.5); f.premi("Togli il fruscio", 0) if False else f.t.filtro("fruscio", .6); f.dorme(); ok("togli il fruscio: pausa giù di 15 dB, voce intatta", q0 - L(1.5) > 15 and vicino(L(2.5), t0_, 1), (q0, L(1.5), t0_, L(2.5))); ok("il progetto resta lungo uguale", f.t.durata() == 8 * HZ)
        a = f.mix(2 * HZ, 4800)[0]; f.premi("Originale"); b = f.mix(2 * HZ, 4800)[0]; ok("Originale: si sente l'originale", f.t.comePrima and vicino(L(1.5), q0, .01)); f.premi("Ripulito"); ok("Ripulito: si risente pulito", q0 - L(1.5) > 15); f.foto("pulisci")
        clic = wav(H + "/clic.wav", [.9 if i % 24000 == 12000 else 0 for i in range(3 * HZ)]); g = su.Fonte(su.filtra(su.importa(clic, "sclic"), {"fruscio": .3})); x = g.canali(0, 3 * HZ)[0]; i = max(range(HZ), key=lambda i: abs(x[i])); ok("i filtri non spostano il suono nel tempo", vicino(i, 12000, 3), i)
        f.k(K.Key_Z, CT); ok("annulla toglie il filtro", not f.pezzi()[0]["fx"]); f.t.filtro("voce", .8); f.dorme(); ok("livella la voce: da 16 dB di differenza a meno di 5", t0_ - p0_ > 16 and abs(L(2.5) - L(4.5)) < 5, (t0_, p0_, L(2.5), L(4.5))); f.t.filtro("niente", 0)
        f.t.filtro("eq", [0, -12, 0, 0, 0]); f.dorme(); a = L(2.5); f.t.filtro("eq", [0, 0, 6, 0, 0]); f.dorme(); ok("equalizzatore: abbassa e alza davvero", a < t0_ - 2 and L(2.5) > t0_ + 1, (t0_, a, L(2.5))); f.t.filtro("niente", 0)
        f.t.filtro("podcast", True); f.dorme(); c = f.pezzi()[0]; l = su.forza(su.entra(su.via(su.nome_fx(c["m"], c["fx"]), "pcm"), *su.crudo("h", 1))); ok("volume da podcast: -16 LUFS", vicino(l, -16, .6), l); f.t.filtro("niente", 0)
        f.premi("Taglia i silenzi"); f.dorme(); l = f.pezzi(); d = f.t.durata() / HZ; ok("taglia i silenzi: quattro voci accostate, restano 5 secondi e un po'", 4 <= len(l) <= 5 and vicino(d, 5.05, .15) and all(l[i + 1]["a"] == pz.fine(l[i]) for i in range(len(l) - 1)), (len(l), d)); ok("la seconda voce comincia dove deve", vicino(l[1]["da"], 2 * HZ - .15 * HZ, 600), l[1]["da"]); f.foto("silenzi"); f.k(K.Key_Z, CT); ok("e si torna indietro", len(f.pezzi()) == 1)
        o = open(H + "/Musica/voce.wav", "rb").read(); ok("l'originale non è stato toccato", len(o) == 8 * HZ * 2 + 44); f.via()
    if caso == "salva":
        f = F(); f.nuovo("podcast"); f.metti(T1); f.metti(T2, a=HZ, tr=1); f.t.incidi(False); gira(.4); f.t.ferma(); f.t.traccia(f.tr[0]["id"], "nome", "Perù & «Zoë»"); f.t.sel = {f.pezzi()[0]["id"]}; f.t.metti("e", 9600); f.t.metti("vol", -3); att = json.dumps(f.tr); mx = f.mix(0, 3 * HZ)
        gira(1.9); b = [n for n in os.listdir(X.BOZZE) if n.endswith(".json") and n != "recenti.json"]; ok("si è salvato da solo", f"{f.t.bozza}.json" in b); f.via(); g = F(); gira(.1); l = g.t.lavori(); ok("è fra i lavori da riprendere, col suo profilo", l and l[0]["bozza"] and max(l[0]["mini"]) > .3, l[:1]); g.foto("inizio"); g.t.apri(l[0]["path"]); g.dorme(); SI = lambda t: [{**x, 'pezzi': [{**c, 'id': ''} for c in x['pezzi']]} for x in t]; ok("ripreso identico", SI(g.tr) == SI(json.loads(att))); x = g.mix(0, 3 * HZ); ok("e suona identico", max(abs(a - b) for a, b in zip(x[0], mx[0])) < 1e-9)
        p = H + "/Musica/Puntata 1.onda"; g.t.salva(p); g.dorme(); ok("salvato", os.path.exists(p) and not g.t.modificato and not os.path.exists(l[0]["path"]), g.avvisi); z = zipfile.ZipFile(p); ok("dentro c'è l'audio: originali com'erano, registrazione in FLAC", sorted(os.path.splitext(n)[1] for n in z.namelist()) == [".flac", ".json", ".wav", ".wav"] and z.read("audio/001.wav") == open(T1, "rb").read(), z.namelist()); g.via()
        import shutil; shutil.rmtree(su.AUDIO); os.rename(T1, T1 + "x"); os.rename(T2, T2 + "x"); g = F(p); g.dorme(); ok("si riapre su un computer dove non c'è nient'altro", len(pz.tutti(g.tr)) == 3 and [t["nome"] for t in g.tr][0] == "Perù & «Zoë»", g.avvisi); x = g.mix(0, 3 * HZ); ok("e suona identico, campione per campione", max(abs(a - b) for q in (0, 1) for a, b in zip(x[q], mx[q])) < 1e-9)
        g.t.traccia(g.tr[1]["id"], "vol", -5); g.k(K.Key_S, CT); g.dorme(); ok("Ctrl S lo riscrive", not g.t.modificato and json.loads(zipfile.ZipFile(p).read("onda.json"))["tracce"][1]["vol"] == -5); h = F(); h.t.apri(p); h.dorme(); ok("aperto due volte: la seconda è una copia", h.t.file == "" and any("altra finestra" in a for a, _ in h.avvisi), h.avvisi); h.via(); g.via(); os.rename(T1 + "x", T1); os.rename(T2 + "x", T2)
        f = F(); f.nuovo("voce"); f.t.incidi(False); gira(.4); f.t.ferma(); m_ = f.pezzi()[0]["m"]; f.t.tieni(True); q = os.path.join(X.BOZZE, f.t.bozza + ".json"); f.via(); g = F(); g.t.scordalo(q); ok("un lavoro eliminato porta via anche la sua registrazione", not os.path.exists(q) and not glob.glob(su.AUDIO + "/" + m_ + "*"), os.listdir(su.AUDIO)); g.via()
    if caso == "esporta":
        f = F(); f.nuovo(); f.metti(T1); f.metti(T2, a=2 * HZ, tr=1); f.t.sel = {f.pezzi()[0]["id"]}; mx = f.mix(0, 5 * HZ); f.t.zona = None; D = H + "/uscite"; os.makedirs(D)
        def fuori(**k): n = len(f.usciti); f.t.esporta({"tipo": "wav", "q": "24", "hz": 48000, "podcast": False, "zona": False, "dove": D, "nome": "Prova", **k}); f.dorme(); len(f.usciti) > n or print(f.avvisi); return leggi(f.usciti[-1][0])
        for t, q, err in (("wav", "16", 4e-5), ("wav", "24", 1e-6), ("flac", "16", 4e-5), ("flac", "24", 1e-6)): c, j = fuori(tipo=t, q=q); ok(f"{t} {q} bit: lungo giusto e uguale al montaggio", c and len(c) == 2 and len(c[0]) == 5 * HZ and max(abs(a - b) for k in (0, 1) for a, b in zip(c[k], mx[k])) < err, c and (len(c[0]), max(abs(a - b) for a, b in zip(c[0], mx[0]))))
        for t in ("mp3", "ogg"): c, j = fuori(tipo=t, q="192"); x = c[0][HZ // 2:HZ]; ok(f"{t}: durata, nota e livello", vicino(len(c[0]), 5 * HZ, 1200) and vicino(freq(x), 440, .5) and vicino(quanto(x, 440), .5, .02) and vicino(quanto(c[1][int(4.2 * HZ):int(4.7 * HZ)], 1500), .3, .02), (len(c[0]), freq(x), quanto(x, 440)))
        c, j = fuori(tipo="mp3", hz=44100); ok("a 44100 per i CD", j["sample_rate"] == "44100" and vicino(freq(c[0][22050:44100], 44100), 440, .5)); ok("non ha sovrascritto niente", len(os.listdir(D)) == 7, os.listdir(D))
        c, j = fuori(podcast=True); l = su.forza(["-i", f.usciti[-1][0]]); ok("volume da podcast: -16 LUFS, senza distorcere", vicino(l, -16, .6) and max(max(x) for x in c) <= .9, (l, max(c[0]))); f.t.zona = (HZ, 2 * HZ); c, j = fuori(zona=True); ok("solo il tratto scelto", len(c[0]) == HZ and vicino(c[0][100], mx[0][HZ + 100], 1e-6)); f.t.zona = None
        f.t.metti("vol", 12); c, j = fuori(tipo="wav"); ok("troppo forte: trattenuto e detto", f.usciti[-1][1] == "forte" and max(max(x) for x in c) <= 1.0, (f.usciti[-1], max(c[0]))); f.t.annulla()
        f.k(K.Key_E, CT); f.foto("esporta"); gira(.1); f.k(K.Key_A, CT); f.scrivi("Dalla finestra"); f.t.uno = 0; f.premi("FLAC"); f.w.property("x"); next(x for x in figli(f.w.contentItem()) if x.metaObject().className().startswith("Esporta")).setProperty("dove", D); f.premi("Esporta", -1); f.dorme(); ok("dalla finestra, coi clic", os.path.exists(D + "/Dalla finestra.flac"), os.listdir(D))
        f.t.incolla = 0; [f.t._f_tutto(), f.t._f_copia()]; [f.t._f_incolla() for _ in range(12)]; f.t.metti('a', 1500 * HZ); n = len(os.listdir(D)); f.t.esporta({"tipo": "wav", "q": "24", "dove": D, "nome": "Lungo"}); aspetta(lambda: f.t.lavoro["quanto"] > .02, 10); f.foto("lavoro"); q = f.t.lavoro["quanto"]; f.t.fermaLavoro(); f.dorme(); ok("annullata a metà non lascia niente", .01 < q < 1 and len(os.listdir(D)) == n and any("fermata" in a for a, _ in f.avvisi), (q, os.listdir(D), f.avvisi)); f.via()
    if caso == "strani":
        f = F(); f.nuovo(); D = H + "/strani"; os.makedirs(D); os.chdir(D)
        p = D + "/-i pipe:0; $(touch ciao) «è».wav"; wav(p, tono(440, .5)); f.metti(p); ok("un nome che comincia per «-» e pieno di trappole", len(pz.tutti(f.tr)) == 1 and not os.path.exists(D + "/ciao"), f.avvisi); f.avvisi.clear()
        def no(n, dati, nome): open(D + "/" + n, "wb").write(dati); k = len(pz.tutti(f.tr)); f.t.apri(D + "/" + n); f.dorme(); ok(nome, len(pz.tutti(f.tr)) == k and len(f.avvisi) == 1, f.avvisi); f.avvisi.clear()
        no("testo.mp3", b"ciao " * 5000, "un testo che si spaccia per mp3"); no("vuoto.wav", b"", "un file vuoto"); no("lista.wav", b"ffconcat version 1.0\nfile '" + T1.encode() + b"'\n", "una lista che richiama altri file"); no("lista.mp3", b"#EXTM3U\n#EXT-X-TARGETDURATION:4\n#EXTINF:4,\n" + T1.encode() + b"\n#EXT-X-ENDLIST\n", "una lista che punta altrove (m3u8)")
        b = open(T1, "rb").read(); no("grande.wav", b"RIFF\xff\xff\xff\xffWAVEfmt \x10\0\0\0\x01\0\x01\0" + struct.pack("<IIHH", 1, 2, 2, 16) + b"data\xf0\xff\xff\x7f" + b"\0" * 2000000, "un wav che dichiara giorni di audio"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=s=64x64:d=1", D + "/muto.mp4"]); f.t.apri(D + "/muto.mp4"); f.dorme(); ok("un video senza audio", any("non c'è audio" in a for a, _ in f.avvisi), f.avvisi); f.avvisi.clear()
        no("rotto.onda", b"PK\x03\x04" + b"x" * 300, "un progetto rovinato")
        def progetto(n, j, **file):
            with zipfile.ZipFile(D + "/" + n, "w") as z: z.writestr("onda.json", json.dumps(j)); [z.writestr(k.replace("__", "/"), v) for k, v in file.items()]
            f.avvisi.clear(); f.t.apri(D + "/" + n); f.dorme()
        progetto("../../fuori.onda" if False else "strada.onda", {"audio": {"../../x": {"nome": "a", "n": 5, "file": "../../../evaso.wav"}}, "tracce": [{"pezzi": [{"m": "../../x", "a": -9, "n": 1e300, "da": "ciao", "vol": 1e9, "e": -4, "fx": {"fruscio": "rm -rf", "eq": [1, 2]}}, 7, None]}]}, **{"..__..__..__evaso.wav": b}); c = pz.tutti(f.tr); ok("un progetto con strade e numeri assurdi: rimesso in riga", len(c) == 1 and c[0]["a"] == 0 and c[0]["n"] == 4 * HZ and c[0]["vol"] == 24 and c[0]["fx"] is None and not glob.glob(H + "/**/evaso*", recursive=True), (c, f.avvisi))
        for j in ([], {"audio": 3}, {"audio": {}, "tracce": 5}, {"audio": {"a": {"file": "manca"}}, "tracce": []}): progetto("x.onda", j)
        ok("progetti senza senso: niente si rompe", True); f.nuovo(); f.metti(T1); n = len(pz.tutti(f.tr)); [f.t.fai(k) for k in ("incrocia", "incolla", "nonesiste", "dividi", "copia", "taglia")]; f.t.annulla(); f.t.sel = {f.pezzi()[0]["id"]}; f.t.metti("n", 1e12); f.t.metti("a", -5); f.t.vai(-10); f.t.vai(1e15); ok("comandi fuori posto e numeri enormi", f.pezzi()[0]["n"] == 4 * HZ and f.pezzi()[0]["a"] == 0 and f.t._pos == pz.LUNGO, f.pezzi())
        os.chdir("/"); ok("nessun ffmpeg rimasto in giro", subprocess.run(["pgrep", "-c", "ffmpeg"], capture_output=True).stdout.strip() in (b"0", b"")); f.via()
    if caso == "peso":         # un'ora di stereo, e tante tracce
        p = H + "/ora.wav"; subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anoisesrc=r=48000:a=0.3:d=3600", "-ac", "2", p]); f = F(); f.nuovo(); t = time.time(); f.t.importa([p]); g = 0
        while f.t._in_corso() or f.t._tf.isActive(): q = time.time(); gira(.01); g = max(g, time.time() - q)
        gira(.1)
        ok(f"un'ora di stereo pronta in {time.time() - t:.0f} s, finestra mai ferma più di {g * 1000:.0f} ms", len(pz.tutti(f.tr)) == 1 and g < .4)
        def dis(): q = time.time(); f.n.onde.clear(); f.w.grabWindow(); return (time.time() - q) * 1000
        l = {}
        for z in (0, 6, 12): f.n.adatta(); [f.n.ingrandisci(1.6) for _ in range(z)]; gira(.05); l[z] = round(dis())
        ok(f"disegnarla: ms {l}", max(l.values()) < 400); [f.t.importa([T1], i * HZ, i % 8) for i in range(8)]; f.dorme(); q = time.time(); [f.mix(i * 2048, 2048) for i in range(100)]; v = 100 * 2048 / HZ / (time.time() - q); ok(f"nove tracce insieme: {v:.0f} volte più veloce dell'ascolto", v > 3); f.via()
    if caso == "foto":
        random.seed(3); V = lambda s, a: [a * (.25 + .75 * abs(math.sin(i / HZ * 2.1)) ** 2) * (1 if (i / HZ * .55) % 1 < .82 else .02) * (math.sin(2 * math.pi * 170 * i / HZ + 2 * math.sin(i / 3000)) * .6 + random.gauss(0, .16)) for i in range(int(s * HZ))]; a, b = wav(H + "/Musica/Intervista Marta.wav", V(14, .8)), wav(H + "/Musica/Risposte Leo.wav", V(12, .7)); q = V(22, .5); c = wav(H + "/Musica/Sigla.wav", q, [v * .8 for v in q])
        for mis, n in (((1360, 860), "grande"), ((1366, 700), "piccola"), ((960, 600), "minima")):
            f = F(misura=mis); n == "grande" and f.foto("01-inizio"); f.premi("Podcast a due"); f.t.titolo = "Puntata 7"; f.t.storia.emit(); f.metti(a, a=0, tr=0); f.metti(b, a=9 * HZ, tr=1); f.metti(c, a=0, tr=2); f.t.vai(6 * HZ); f.t.att = 0; f.t.sel = {f.pezzi()[0]["id"]}; f.t.fai("dividi"); f.t._sposta(HZ, 0); f.t.fatto(); f.t.sel = {f.pezzi(2)[0]["id"]}; f.t.metti("e", 2 * HZ); f.t.metti("u", 3 * HZ); f.t.sel = {f.pezzi()[0]["id"]}; f.t.metti("u", HZ // 2); f.t.fatto(); f.n.adatta(); f.t.vai(8 * HZ); f.foto("02-nastro-" + n)
            if n != "grande": f.k(K.Key_R); f.foto("06-registra-" + n); f.k(K.Key_Escape); f.k(K.Key_E, CT); f.foto("07-esporta-" + n); f.k(K.Key_Escape); f.premi("Pulisci"); f.foto("08-pulisci-" + n); f.via(); continue
            f.premi("Pulisci"); f.t.filtro("fruscio", .6); f.t.filtro("eq", [3, 0, -2, 4, 1.5]); f.dorme(); f.foto("03-pulisci"); f.tira((2 * HZ, -1), (5 * HZ, -1)); f.t.sel = set(); f.t.cambiato.emit(); f.t.suona(); gira(.7); f.foto("04-ascolto"); f.t.ferma(); f.clic(3 * HZ, 1, tasto=Qt.MouseButton.RightButton); f.foto("05-menu"); f.k(K.Key_Escape); f.k(K.Key_F1); f.foto("09-tasti"); f.k(K.Key_Escape); f.via(); f = F(); f.foto("10-riprendi"); f.via()
    print(f"   ({time.time() - t0:.0f} s)", flush=True)
if guai: male.append("messaggi QML"); print("messaggi QML:", *dict.fromkeys(guai), sep="\n  ")
print(f"\n{fatte - len([x for x in male if x != 'messaggi QML'])} su {fatte} bene" + ("" if not male else "  —  male: " + "; ".join(male)), flush=True); os._exit(bool(male))
