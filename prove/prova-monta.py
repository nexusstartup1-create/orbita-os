"""Monta usata davvero: clic, trascinamenti e tasti veri sulla finestra, poi si guarda il progetto e il file esportato.
   python3 -B prove/prova-monta.py [CARTELLA_FOTO]   (servono PySide6 con QtMultimedia, ffmpeg e uno schermo, anche Xvfb)"""
import importlib.util, json, os, subprocess, sys, tempfile, time
H = tempfile.mkdtemp(); os.environ["HOME"] = H; os.environ["XDG_RUNTIME_DIR"] = H; os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic"); os.makedirs(H + "/bin"); os.environ["PATH"] = H + "/bin:" + os.environ["PATH"]
for n in ("orbita-file", "gio"): open(f"{H}/bin/{n}", "w").write(f'#!/bin/sh\necho {n} "$@" >> {H}/chiamate\n'); os.chmod(f"{H}/bin/{n}", 0o755)
QUI = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(QUI, "../config/includes.chroot/usr/lib/orbita/app"); FOTO = sys.argv[1] if len(sys.argv) > 1 else ""
def porta(n, f): s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
m = porta("app", A + "/orbita-app.py"); O = porta("monta", A + "/monta.py")
from PySide6.QtCore import QPoint, QPointF, Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
app = QGuiApplication([]); male = 0; K = Qt.Key; CT, SH, NO = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.NoModifier; SX, DX = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton
def ok(t, c, extra=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {str(extra)[:500]}"), flush=True)
guai = []; qInstallMessageHandler(lambda t, c, x: (guai.append(x), print("   qml:", x[:300], flush=True)) if ".qml" in x or "TypeError" in x else None)
def gira(s=.06):
    f = time.time() + s
    while time.time() < f: app.processEvents(); time.sleep(.003)
def aspetta(f, t=40):
    z = time.time() + t
    while time.time() < z:
        if f(): return True
        gira(.03)
    return False
class CasseFinte:
    """un'uscita audio con un orologio suo, più lento dell'1% di quello del computer: le immagini devono seguire lei"""
    tutte = []
    def __init__(s, v): s.n, s.t, s.v = 0, None, v; CasseFinte.tutte.append(s)
    def _via(s): return 0 if s.t is None else min(s.n, int((time.monotonic() - s.t) * .99 * 48000) * 4)
    def scrivi(s, b): k = max(0, min(len(b), 48000 - (s.n - s._via()))) // 4 * 4; s.t = s.t or time.monotonic(); s.n += k; return k
    def dentro(s): return s.n - s._via()
    def rotta(s): return False
    def volume(s, v): s.v = v
    def chiudi(s): pass
V = H + "/Video/girato"; os.makedirs(V)
def ff(*a): subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True)
def video(n, sec, W, HH, src, rumore):
    num = "geq=lum='if(lt(Y,20),16+219*mod(floor(N/pow(2,floor(X/20))),2),lum(X,Y))':cb='if(lt(Y,20),128,cb(X,Y))':cr='if(lt(Y,20),128,cr(X,Y))'"
    ff("-f", "lavfi", "-i", src.format(d=sec) + f",scale=320:180,format=yuv420p,{num},drawtext=text='%{{n}}':x=130:y=70:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.5,scale={W}:{HH}", "-f", "lavfi", "-i", rumore + f":d={sec}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", f"{V}/{n}")
video("Mare.mp4", 12, 640, 360, "gradients=s=320x180:r=30:c0=0x1C6FE0:c1=0x8FD3FF:x0=0:y0=0:x1=0:y1=180:d={d}:speed=0.02", "aevalsrc='0.4*sin(2*PI*220*t)*abs(sin(2*PI*0.4*t))':s=48000")
video("Montagna in 4K.mp4", 8, 1920, 1080, "gradients=s=320x180:r=30:c0=0x0E5B3A:c1=0xF2B35B:x0=0:y0=180:x1=320:y1=0:d={d}:speed=0.02", "aevalsrc='0.3*sin(2*PI*330*t)*abs(sin(2*PI*0.7*t))':s=48000")
ff("-f", "lavfi", "-i", "aevalsrc='0.3*sin(2*PI*(200+80*floor(mod(t*2,5)))*t)*exp(-3*mod(t*2,1))':s=48000:d=40", V + "/Canzone.mp3"); ff("-f", "lavfi", "-i", "gradients=s=1600x1200:c0=0xE0503A:c1=0xFFC86B:d=1", "-frames:v", "1", V + "/Tramonto.jpg")

s = m.Sys([]); M = O.Monta(CasseFinte); e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); e.addImageProvider("onda", M.onde); c = e.rootContext(); c.setContextProperty("Sys", s); c.setContextProperty("Mnt", M); e.load(QUrl.fromLocalFile(A + "/Monta.qml"))
if not e.rootObjects(): print("\n".join(guai)); sys.exit(1)
w = e.rootObjects()[0]; w.requestActivate(); QTest.qWaitForWindowExposed(w); gira(.5)
def figli(o): return [o] + [y for x in o.childItems() for y in figli(x)]
def cerca(f): return [x for x in figli(w.contentItem()) if x.isVisible() and f(x)]
def nome_di(x):
    if x.property("ruolo") is not None: return str(x.property("nome") or "")
    d = x.property("modelData"); d = d.toVariant() if hasattr(d, "toVariant") else d
    return d[0] if isinstance(d, list) and len(d) > 2 and callable(getattr(d[2], "call", None)) else ""          # una voce del menu
def tasto(n):
    L = cerca(lambda x: nome_di(x) == n or nome_di(x).endswith(", " + n)); return L[-1] if L else None
def in_vista(o):          # se sta più in basso in un elenco che scorre, si scorre
    p = o.parentItem()
    while p is not None:
        if p.property("contentY") is not None and p.property("contentHeight") is not None:
            y = o.mapToItem(p, QPointF(0, 0)).y()
            if y < 0 or y + o.height() > p.height(): p.setProperty("contentY", max(0, min(p.property("contentHeight") - p.height(), p.property("contentY") + y - p.height() / 2))); gira(.1)
        p = p.parentItem()
    return o
def centro(o, x=.5, y=.5): p = o.mapToItem(w.contentItem(), QPointF(o.width() * x, o.height() * y)); return QPoint(int(p.x()), int(p.y()))
def clic(p, b=SX, mod=NO): QTest.mouseMove(w, p); gira(.03); QTest.mouseClick(w, b, mod, p); gira(.12)
def premi(n):
    o = tasto(n)
    if o is None: ok(f"c'è il tasto «{n}»", False); return
    clic(centro(in_vista(o)))
def tira(a, z, mod=NO, passi=14):
    QTest.mouseMove(w, a); gira(.03); QTest.mousePress(w, SX, mod, a); gira(.03)
    for i in range(1, passi + 1): QTest.mouseMove(w, QPoint(a.x() + (z.x() - a.x()) * i // passi, a.y() + (z.y() - a.y()) * i // passi)); gira(.02)
    QTest.mouseRelease(w, SX, mod, z); gira(.15)
def k(key, mod=NO, n=1):
    for _ in range(n): QTest.keyClick(w, key, mod); gira(.04)
def foto(n):
    if FOTO: gira(.4); w.grabWindow().save(f"{FOTO}/{n}.png")
def P(): return sorted(M.p["pezzi"], key=lambda c: (c["tr"], c["a"]))
def V1(): return O.P.su(M.p, "v1")
def pezzo(i): return next(x for x in cerca(lambda x: x.metaObject().className().startswith("Pezzo")) if (x.property("c").toVariant() if hasattr(x.property("c"), "toVariant") else x.property("c"))["id"] == i)
linea = next(x for x in figli(w.contentItem()) if x.metaObject().className().startswith("Linea"))
def punto(f, tr):          # un fotogramma su una traccia, in punti della finestra
    y = 6; T = M.p["tracce"]
    for t in T:
        if t["id"] == tr: break
        y += (46 if t["t"] == "a" else 58) + 4
    q = linea.property("piano").mapToItem(w.contentItem(), QPointF(f * linea.property("pf"), y + 30)); return QPoint(int(q.x()), int(q.y()))
def numero():              # il numero scritto nel fotogramma che si vede adesso
    n, b, W, HH = M.visto; y = int(HH * .05); return sum((b[y * W + int((j + .5) * W / 16)] > 120) << j for j in range(14))
def si_vede(t=15): return aspetta(lambda: M.visto and M.visto[0] == min(M._ora, max(0, O.P.durata(M.p) - 1)) and not M.ant.va and not M.chieste, t)

ok("all'inizio: niente montaggio aperto", not M.aperto); foto("inizio-vuoto"); premi("Nuovo montaggio"); ok("nuovo: nasce un montaggio", M.aperto and M.path.startswith(H + "/Video/Montaggi/Montaggio "), M.path); foto("vuoto")
from PySide6.QtCore import QMimeData
from PySide6.QtGui import QDropEvent, QDragEnterEvent, QDragMoveEvent
tenuti = []
def lascia(files, p):
    d = QMimeData(); tenuti.append(d); d.setUrls([QUrl.fromLocalFile(f) for f in files]); B, X = Qt.MouseButton.LeftButton, Qt.DropAction.CopyAction
    app.sendEvent(w, QDragEnterEvent(p, X, d, B, NO)); gira(.05); app.sendEvent(w, QDragMoveEvent(p, X, d, B, NO)); gira(.05); app.sendEvent(w, QDropEvent(QPointF(p), X, d, B, NO)); gira(.1)
lascia([V + "/Mare.mp4", V + "/Montagna in 4K.mp4", V + "/Canzone.mp3", V + "/Tramonto.jpg", "/etc/hostname"], centro(linea, .5, .6)) if False else lascia([V + "/Mare.mp4", V + "/Montagna in 4K.mp4", V + "/Canzone.mp3", V + "/Tramonto.jpg", "/etc/hostname"], QPoint(100, 300))
ok("file lasciati cadere: quattro dentro, uno rifiutato", aspetta(lambda: len(M.p["media"]) == 4), M.p["media"].keys()); ok("il primo video decide fotogrammi e forma", M.p["fps"] == [30, 1] and M.p["forma"] == "16:9")
mid = {x["nome"].split(".")[0]: i for i, x in M.p["media"].items()}; ok("miniature e onda arrivano da sole", aspetta(lambda: all(M.info.get(i, {}).get("min", 0) > 0 for n, i in mid.items() if n != "Canzone") and M.info[mid["Canzone"]].get("onda")), M.info)
ok("il video pesante ha la copia leggera", aspetta(lambda: M.info[mid["Montagna in 4K"]].get("leggera") == 1. and M.info[mid["Montagna in 4K"]].get("min") >= 4, 90), M.info)
def scheda(n): return next(x for x in cerca(lambda x: x.property("modelData") is not None and x.metaObject().className().startswith("QQuickItem") and x.width() < 200) if (lambda d: isinstance(d, dict) and d.get("nome", "").startswith(n))(x.property("modelData").toVariant() if hasattr(x.property("modelData"), "toVariant") else x.property("modelData")))
tira(centro(scheda("Mare"), .5, .3), punto(0, "v1")); ok("trascinato dal riquadro alla linea del tempo", [(c["a"], c["n"], c["tr"]) for c in P()] == [(0, 360, "v1")], P())
o = scheda("Montagna"); QTest.mouseDClick(w, SX, NO, centro(o, .5, .3)); gira(.2); ok("doppio clic: in coda", [(c["a"], c["n"]) for c in V1()] == [(0, 360), (360, 240)], V1())
tira(centro(scheda("Canzone"), .5, .3), punto(0, "a1") + QPoint(3, 0)); ok("la musica sulla traccia audio, agganciata all'inizio", [(c["a"], c["tr"]) for c in P() if c["m"] == mid["Canzone"]] == [(0, "a1")], P())
k(K.Key_0, CT); foto("montaggio-base")
# testina, frecce, fotogramma giusto
r = punto(100, "v1"); rig = linea.mapToItem(w.contentItem(), QPointF(0, 58)); clic(QPoint(r.x(), int(rig.y()))); ok("clic sul righello: la testina va lì", abs(M._ora - 100) <= 1 / linea.property("pf") + 1, M._ora); M.vai(100); ok("si vede proprio il fotogramma 100", si_vede() and numero() == 100, M.visto and (M.visto[0], numero())); k(K.Key_Right); ok("freccia destra: il 101", si_vede() and numero() == 101, numero()); k(K.Key_Right, SH); ok("Maiusc+freccia: un secondo", M._ora == 131)
# dividere e accorciare
k(K.Key_Escape); M.vai(120); k(K.Key_S); L = V1(); ok("S divide sotto la testina", [(c["a"], c["n"], c["da"]) for c in L[:2]] == [(0, 120, 0.), (120, 240, 120.)], L); ok("a1 è stata tagliata pure lei (niente era scelto)", len(O.P.su(M.p, "a1")) == 2); k(K.Key_Z, CT); ok("Ctrl+Z torna indietro", len(V1()) == 2 and len(O.P.su(M.p, "a1")) == 1); k(K.Key_Z, CT | SH); ok("Ctrl+Maiusc+Z rifà", len(V1()) == 3); k(K.Key_Z, CT)
clic(centro(pezzo(V1()[0]["id"]))); ok("clic sul pezzo: scelto", w.property("sel").toVariant() == [V1()[0]["id"]] if hasattr(w.property("sel"), "toVariant") else w.property("sel") == [V1()[0]["id"]]); M.vai(120); premi("Dividi"); ok("il tasto Dividi taglia solo il pezzo scelto", len(V1()) == 3 and len(O.P.su(M.p, "a1")) == 1)
pf = linea.property("pf"); c0 = V1()[0]; z = pezzo(c0["id"]); a = centro(z); a = QPoint(int(z.mapToItem(w.contentItem(), QPointF(z.width() - 3, 0)).x()), a.y()); tira(a, a - QPoint(int(40 * pf), 0)); n = V1()[0]["n"]; ok("trascinato il bordo destro: più corto di circa 40 fotogrammi", abs(n - 80) <= 3 / pf + 2, n); foto("accorciato")
b = V1()[1]; clic(QPoint(punto(n + 15, "v1").x(), punto(0, "v1").y()), DX); gira(.2); premi("Chiudi questo buco"); ok("tasto destro sul vuoto: buco chiuso", V1()[1]["a"] == n, V1())
b = V1()[1]; clic(centro(pezzo(b["id"]))); k(K.Key_Delete); ok("Canc: via il pezzo, e gli altri si avvicinano", len(V1()) == 2 and V1()[1]["a"] == V1()[0]["n"], V1())
clic(centro(pezzo(V1()[0]["id"]))); k(K.Key_D, CT); L = V1(); ok("Ctrl+D: doppione attaccato dopo", len(L) == 3 and L[1]["a"] == L[0]["n"] and L[1]["da"] == L[0]["da"] and L[2]["a"] == 2 * L[0]["n"], L)
d = V1()[2]; q = centro(pezzo(d["id"])); tira(q, QPoint(int(punto(0, "v1").x() + 4), q.y())); ok("trascinato davanti a tutti", V1()[0]["id"] == d["id"] or V1()[1]["id"] == d["id"], V1()); ok("nessuno sopra un altro", all(O.P.fine(x) <= y["a"] for x, y in zip(V1(), V1()[1:])), V1())
i0 = V1()[-1]["id"]; q = centro(pezzo(i0)); tira(q, QPoint(q.x(), punto(0, "v2").y())); ok("portato sulla traccia sopra", O.P.trova(M.p, i0)["tr"] == "v2", O.P.trova(M.p, i0)); k(K.Key_Z, CT)
# scheda a destra: cursori e scelte
x = V1()[0]["id"]; clic(centro(pezzo(x))); premi("Riempi"); prim = O.P.trova(M.p, x); 
def cursore(n): return next(o for o in cerca(lambda o: o.property("solito") is not None) if o.property("nome") == n)
o = cursore("Grandezza"); prima = len(M.passato); tira(centro(o, .24, .7), centro(o, .6, .7)); ok("cursore Grandezza: cambia, ed è un passo solo da annullare", O.P.trova(M.p, x)["zoom"] > 1.6 and len(M.passato) == prima + 1, (O.P.trova(M.p, x)["zoom"], len(M.passato) - prima)); foto("quadro")
o = cursore("Rotazione"); o.forceActiveFocus(); k(K.Key_Right, n=3); ok("lo stesso cursore con la tastiera", O.P.trova(M.p, x)["rot"] == 3., O.P.trova(M.p, x)["rot"]); premi("Com'era"); ok("Com'era rimette a posto", O.P.trova(M.p, x)["zoom"] == 1.)
premi("Colore"); premi("Bianco e nero"); ok("colore: bianco e nero", O.P.trova(M.p, x)["sat"] == -1. and si_vede()); foto("colore"); k(K.Key_Z, CT)
y = V1()[1]["id"]; clic(centro(pezzo(y))); premi("Tempo"); premi("Sfuma"); ok("passaggio: sfuma dal pezzo prima", O.P.trova(M.p, y)["pas"] == "dissolvi" and O.P.trova(M.p, y)["pasn"] == 18); mus = O.P.su(M.p, "a1")[0]["id"]; clic(centro(pezzo(mus), .1)); premi("Suono"); premi("Si abbassa quando si parla"); ok("musica che si abbassa", O.P.trova(M.p, mus)["sotto"])
# sull'immagine, menu del pezzo, forma in piedi
clic(centro(pezzo(x))); si_vede(); vo = next(o for o in cerca(lambda o: o.metaObject().className().startswith("QQuickVideoOutput"))); a = centro(vo); tira(a, a + QPoint(80, 40)); ok("trascinato sull'immagine: il pezzo si sposta nel quadro", .05 < O.P.trova(M.p, x)["x"] < .3 and .03 < O.P.trova(M.p, x)["y"] < .3, (O.P.trova(M.p, x)["x"], O.P.trova(M.p, x)["y"])); k(K.Key_Z, CT); ok("e un annulla solo lo rimette", O.P.trova(M.p, x)["x"] == 0)
nd = len(M.p["pezzi"]); clic(centro(pezzo(x)), DX); premi("Stacca il suono"); ok("tasto destro: suono staccato su una traccia audio", len(M.p["pezzi"]) == nd + 1 and O.P.trova(M.p, x)["muto"], len(M.p["pezzi"])); k(K.Key_Z, CT); k(K.Key_Escape)
premi("9:16"); si_vede(); ok("forma in piedi: anche l'anteprima", M.p["forma"] == "9:16" and M.visto[2] < M.visto[3], M.visto[2:]); foto("in-piedi"); k(K.Key_Z, CT)
# titolo
M.vai(20); w.contentItem().forceActiveFocus(); k(K.Key_T); t = next((c for c in M.p["pezzi"] if c["titolo"]), None); ok("T: un titolo sopra il video", t and t["tr"] == "v2" and t["a"] == 20, t); te = next(o for o in cerca(lambda o: o.metaObject().className().startswith("QQuickTextEdit"))); clic(centro(te)); k(K.Key_A, CT); [QTest.keyClick(w, ch) for ch in "estate 24"]; gira(.2); ok("si scrive il testo, e S o Spazio scrivono e basta", O.P.trova(M.p, t["id"])["titolo"]["testo"] == "estate 24" and len(V1()) == 3, O.P.trova(M.p, t["id"])["titolo"]); premi("Etichetta"); ok("stile", O.P.trova(M.p, t["id"])["titolo"]["stile"] == "etichetta"); M.vai(50); si_vede(); foto("titolo")
# scorrere
k(K.Key_Escape); w.property("contentItem"); M.vai(0); si_vede(); linea.forceActiveFocus(); visti = []; M.ant.quadro.connect(lambda n, b: visti.append((n, time.monotonic(), M.ant.uscita and (M.ant.scritti - M.ant.uscita.dentro()) / 4 / 48000))); t0 = time.time(); k(K.Key_Space); ok("Spazio: parte", M.ant.va); aspetta(lambda: visti, 10); ok(f"primo fotogramma dopo {time.time() - t0:.2f} s", visti); z = time.time(); PROF = os.environ.get("PROF") and __import__("cProfile").Profile(); PROF and PROF.enable(); gira(5); PROF and (PROF.disable(), __import__("pstats").Stats(PROF).sort_stats("tottime").print_stats(14)); z = time.time() - z; mostrati, persi = len(visti), M.ant.persi; k(K.Key_Space); nn = [v[0] for v in visti]; sc = [abs(n / 30 - a) for n, _, a in visti if a is not None][10:]
ok(f"in {z:.1f} secondi {mostrati} fotogrammi mostrati e {persi} saltati", mostrati > z * 24 and nn == sorted(set(nn))); ok(f"immagini a tempo con le casse, anche se il loro orologio va più piano (scarto massimo {max(sc) * 1000:.0f} ms)", max(sc) < .08, max(sc)); ok("Spazio di nuovo: ferma, e il fotogramma è quello della testina", not M.ant.va and si_vede())
# un computer che non ce la fa: le immagini arrivano troppo piano (15 al secondo), il suono non si ferma e l'immagine non resta indietro
vero = O.R.leggi_tutto
def piano(q, v, vale): len(v) > 90000 * (1 if M.ant.livello else .1) and M.ant.livello < 2 and len(v) != 9600 and time.sleep(.11); return vero(q, v, vale)
O.R.leggi_tutto = piano; M.vai(0); visti.clear(); k(K.Key_Space); gira(9); rit = [a - n / 30 for n, _, a in visti[-30:] if a is not None]; foto("lento"); k(K.Key_Space); ok(f"computer lento: {M.ant.salti} salti, poi di nuovo a tempo (ritardo {max(rit) * 1000:.0f} ms, immagini {M.ant.W}x{M.ant.H})", M.ant.salti >= 1 and max(rit) < .2, (rit[-5:], M.ant.salti)); O.R.leggi_tutto = vero; M.vai(0)
# salvataggio, chiusura, riapertura, file spostato
ok("si salva da solo", aspetta(lambda: not M.sporco, 5) and json.load(open(M.path))["pezzi"] == M.p["pezzi"]); f = M.path; M2 = O.Monta(CasseFinte); ok("lo stesso montaggio non si apre due volte", M2.apri(f) is False); M2.chiudi.__func__ and M2.fermo.chiudi()
O.M.finito = False; prima = json.dumps(M.p["pezzi"]); premi("Tutti i montaggi"); ok("torna all'inizio", not M.aperto); foto("inizio"); os.rename(V, H + "/Video/spostato"); r = M.recenti(); ok("fra i recenti", r and r[0]["path"] == f, r); premi(os.path.basename(f)[:-6]); ok("riaperto uguale, e dice che mancano dei file", M.aperto and json.dumps(M.p["pezzi"]) == prima and len(M.mancano) == 4, M.mancano); si_vede(); foto("mancano")
M.ritrova(next(iter(M.mancano)), H + "/Video/spostato/" + M.p["media"][next(iter(M.mancano))]["nome"]); aspetta(lambda: not M.mancano, 10); ok("indicato uno, si ritrovano tutti", not M.mancano, M.mancano)
# esportare
k(K.Key_E, CT); gira(1.5); foto("esporta"); premi("Leggero"); gira(.4); D = O.P.durata(M.p); premi("Esporta"); ok("l'esportazione parte e dice a che punto è", aspetta(lambda: M.uscita["va"] and M.uscita["k"] > .1, 30), M.uscita); foto("esportando"); premi("Annulla"); ok("Annulla: si ferma", aspetta(lambda: M.uscita["esito"] == "annullato" and not [x for x in os.listdir(H + "/Video") if "parte" in x], 5), (M.uscita, os.listdir(H + "/Video"))); premi("Riprova"); premi("Esporta"); ok("e riprovando finisce", aspetta(lambda: M.uscita["file"], 100), M.uscita); foto("esportato"); u = O.M.guarda(M.uscita["file"]); ok("il file è lungo quanto il montaggio", abs(u["dur"] - D / 30) < .05 and (u["w"], u["h"]) == (1280, 720), (u["dur"], D / 30)); k(K.Key_Escape); gira(.2); premi("Chiudi") if tasto("Chiudi") else None
# scuro e finestra piccola
if FOTO:
    os.makedirs(H + "/.config/orbita", exist_ok=True); open(H + "/.config/orbita/tema-app", "w").write("scuro"); s._theme(); w.resize(1366, 728); clic(centro(pezzo(V1()[0]["id"]))); foto("scuro"); w.resize(900, 580); foto("piccola")
ok("nessun lamento dal QML", not guai, guai[:4]); print("\nTUTTO BENE" if not male else f"\n{male} MALE"); sys.stdout.flush(); M.chiudi(); ok("chiusa: nessun ffmpeg rimasto", not O.M.vivi, O.M.vivi); os._exit(bool(male))
