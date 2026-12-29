"""Traccia usata davvero: mouse e tasti veri sulla finestra, poi si guarda il disegno.   python3 -B prove/prova-traccia.py [CASO…] [--foto CARTELLA] [--scuro]   (serve PySide6 con QtTest)
casi: file forme penna trasforma livelli testo salva esporta estraneo peso foto   (senza niente: tutti tranne foto e peso)"""
import base64, gzip, importlib.util, json, math, os, sys, tempfile, time
AR = sys.argv[1:]; FOTO = AR[AR.index("--foto") + 1] if "--foto" in AR else ""; SCURO = "--scuro" in AR; CASI = [a for a in AR if not a.startswith("--") and a != FOTO] or ["file", "forme", "penna", "trasforma", "livelli", "testo", "salva", "esporta", "estraneo"]
H = tempfile.mkdtemp(); os.environ.update(QT_QPA_PLATFORM=os.environ.get("PIATTA", "offscreen"), QT_QUICK_BACKEND="software", QSG_RENDER_LOOP="basic", HOME=H, XDG_RUNTIME_DIR=H); os.makedirs(H + "/Immagini"); os.makedirs(H + "/.config/orbita"); open(H + "/.config/orbita/tema-app", "w").write("scuro" if SCURO else "chiaro")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); A = R + "/usr/lib/orbita/app"
def porta(n, f): s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m = porta("app", A + "/orbita-app.py"); app = m.QGuiApplication([]); import glob
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QFontDatabase, QImage, QColor, QWheelEvent
from PySide6.QtTest import QTest
for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True): QFontDatabase.addApplicationFont(f)
X = porta("traccia", A + "/traccia.py"); mo, sv = X.mo, X.sv; K = Qt.Key; CT, SH, AL, NO = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.NoModifier; SX = Qt.MouseButton.LeftButton
male = []; fatte = 0; guai = []
qInstallMessageHandler(lambda t, c, x: (guai.append(x), print("   qml:", x, flush=True)) if ("raccia" in x or "TypeError" in x or "ReferenceError" in x) and "propagate" not in x else None)
def ok(t, c, extra=""):
    global fatte; fatte += 1; c or male.append(t); print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {extra}"), flush=True)
def gira(s=.05):
    f = time.time() + s
    while time.time() < f: app.processEvents(); time.sleep(.003)
def aspetta(f, t=15):
    z = time.time() + t
    while time.time() < z and not f(): gira(.02)
    return f()
def figli(o): return [o] + [y for x in o.childItems() for y in figli(x)]
class F:
    """una finestra di Traccia"""
    def __init__(s, *arg, misura=None):
        s.sys = m.Sys(list(arg)); s.t = X.Traccia(); s.e = m.QQmlApplicationEngine(); s.e.addImageProvider("tema", m.Icons()); c = s.e.rootContext(); c.setContextProperty("Sys", s.sys); c.setContextProperty("Tra", s.t); s.avvisi = []; s.t.avviso.connect(lambda a, b: s.avvisi.append((a, b))); s.persi = []; s.t.persi.connect(s.persi.extend); s.usciti = []; s.t.esportato.connect(lambda l, d: s.usciti.append(list(l)))
        s.e.load(QUrl.fromLocalFile(A + "/Traccia.qml"))
        if not s.e.rootObjects(): sys.exit("non si apre")
        s.w = s.e.rootObjects()[0]; s.w.resize(*(misura or (1340, 860))); s.w.requestActivate(); QTest.qWaitForWindowExposed(s.w); gira(.2); s.tela = next(x for x in figli(s.w.contentItem()) if x.metaObject().className().startswith("Tela"))
    def P(s, x, y): v = s.tela.V().map(QPointF(x, y)); p = s.tela.mapToItem(s.w.contentItem(), v); return QPoint(round(p.x()), round(p.y()))       # punto del disegno → finestra
    def clic(s, x, y, mod=NO, tasto=SX): p = s.P(x, y); QTest.mouseMove(s.w, p); QTest.mouseClick(s.w, tasto, mod, p); gira(.03)
    def doppio(s, x, y): p = s.P(x, y); QTest.mouseDClick(s.w, SX, NO, p); gira(.04)
    def tira(s, a, b, mod=NO, passi=8, punti=None):
        a, z = (a, b) if isinstance(a, QPoint) else (s.P(*a), s.P(*b)); QTest.mouseMove(s.w, a); app.processEvents(); QTest.mousePress(s.w, SX, mod, a)
        for q in punti or [QPoint(round(a.x() + (z.x() - a.x()) * i / passi), round(a.y() + (z.y() - a.y()) * i / passi)) for i in range(1, passi + 1)]: s.muovi(q, mod)
        QTest.mouseRelease(s.w, SX, mod, z); gira(.03)
    def muovi(s, q, mod):
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtCore import QEvent
        app.sendEvent(s.w, QMouseEvent(QEvent.Type.MouseMove, QPointF(q), QPointF(q), Qt.MouseButton.NoButton, SX, mod)); gira(.008)
    def k(s, key, mod=NO, n=1):
        for _ in range(n): QTest.keyClick(s.w, key, mod); gira(.01)
    def scrivi(s, t):
        from PySide6.QtGui import QKeyEvent
        from PySide6.QtCore import QEvent
        for c in t: [app.sendEvent(s.w, QKeyEvent(q, 0, NO, c)) for q in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease)]; app.processEvents()
    def premi(s, nome, i=0):
        """clic vero su un pulsante, trovato per nome come fa un lettore di schermo"""
        l = [x for x in figli(s.w.contentItem()) if x.property("nome") == nome and x.metaObject().className().startswith("Tasto") and x.isVisible()]
        if len(l) <= i: ok(f"c'è il pulsante «{nome}»", False, [x.property("nome") for x in figli(s.w.contentItem()) if x.metaObject().className().startswith("Tasto") and x.isVisible()]); return
        x = l[i]; p = x.mapToItem(s.w.contentItem(), QPointF(x.width() / 2, x.height() / 2)); q = QPoint(round(p.x()), round(p.y())); QTest.mouseMove(s.w, q); QTest.mouseClick(s.w, SX, NO, q); gira(.05)
    def voce(s, nome):
        x = next((x for x in figli(s.w.contentItem()) if x.isVisible() and x.property("text") == nome), None)
        if x is None: ok(f"c'è la voce «{nome}»", False); return
        p = x.mapToItem(s.w.contentItem(), QPointF(10, x.height() / 2)); QTest.mouseClick(s.w, SX, NO, QPoint(round(p.x()), round(p.y()))); gira(.05)
    @property
    def ogg(s): return s.t.d["ogg"]
    def box(s, o=None): r = s.t.area([o or s.ogg[-1]]); return [round(v, 1) for v in (r.x(), r.y(), r.width(), r.height())]
    def nuovo(s, w=1080, h=1080, u="px"): s.t.nuovo(w, h, u); gira(.1)
    def foto(s, n): gira(.7); FOTO and (os.makedirs(FOTO, exist_ok=True), s.w.grabWindow().save(f"{FOTO}/{n}{'-scuro' if SCURO else ''}.png"))
    def px(s, x, y): i = mo.immagine_di(s.ogg, QRectF(0, 0, 1080, 1080), 1080, 1080, "#FFFFFF"); return i.pixelColor(x, y).name()
vicini = lambda a, b, e=1.6: all(abs(x - y) <= e for x, y in zip(a, b))
def dorme(f): return aspetta(lambda: f.t._lavori == 0)

for caso in CASI:
    print("──", caso, flush=True)
    if caso == "file":         # senza finestra: quello che si scrive si rilegge uguale
        T1 = {"t": "lin", "s": [[0, "#ff0000", 1.0], [.4, "#00ff00", .5], [1, "#0000ff", 1.0]], "p": [0, 0, 1, 1], "gm": [1, 0, 0, 1, 0, 0]}; T2 = {"t": "rad", "s": [[0, "#ffffff", 1.0], [1, "#7652f0", 1.0]], "p": [.5, .5, 1, .5], "gm": [1, 0, 0, 1, 0, 0]}
        d = X.Traccia.vuoto(400, 300); d["tavole"].append({"id": "b", "nome": "Due & <tre>", "x": 460.0, "y": 0.0, "w": 100.0, "h": 100.0, "sfondo": ""}); d["guide"] = {"v": [10.0], "o": [20.5]}; f = mo.figura; N = lambda *p: [list(q) for q in p]
        d["ogg"] = [f("rett", nome="Riquadro", w=100.0, h=60.0, r=12.0, riemp=T1, m=[1, 0, 0, 1, 20, 20]), f("ell", w=80.0, h=50.0, riemp=T2, cont={"p": mo.pieno("#112233"), "w": 5.0, "tratto": [10, 6], "capo": 0, "giunto": 1}, m=mo.M(mo.QTransform(.8, .6, -.6, .8, 200, 30))), f("stella", w=70.0, h=70.0, r=4.0, lati=7, dentro=.6, riemp=mo.pieno("#ff8a1e", .5), m=[1, 0, 0, 1, 300, 20]),
            f("testo", t="Ciao <a> & \"b\"\nseconda  riga", font="Manrope", corpo=22.0, peso=700, corsivo=False, allinea=1, inter=1.2, spazio=1.0, riemp=mo.pieno("#101828"), m=[1, 0, 0, 1, 120, 150]),
            f("gruppo", cont=None, op=.5, vis=True, blocca=True, clip={"sub": [{"ch": True, "n": N([200, 150, 200, 150, 200, 150, 0], [300, 150, 300, 150, 300, 150, 0], [250, 250, 250, 250, 250, 250, 0])}], "reg": 1}, figli=[f("rett", w=100.0, h=100.0, r=0.0, riemp=mo.pieno("#14995a"), m=[1, 0, 0, 1, 200, 150])]),
            f("tracciato", vis=False, reg=0, sub=[{"ch": False, "n": N([10, 200, 10, 200, 40, 180, 0], [90, 260, 60, 280, 90, 260, 0])}], cont={"p": T1, "w": 4.0, "tratto": [], "capo": 2, "giunto": 2})]
        s = sv.scrivi(d); d2, no, mio = sv.leggi(s.encode()); s2 = sv.scrivi(d2); ok("scritto, riletto e riscritto: identico", s == s2 and mio and not no, [no, [(a, b) for a, b in zip(s.split("\n"), s2.split("\n")) if a != b][:2]]); mo.scorda()
        a, b = (mo.immagine_di(q["ogg"], QRectF(0, 0, 400, 300), 800, 600, "#FFFFFF") for q in (d, d2)); ok("stessa figura, punto per punto", max(max(abs(a.pixelColor(x, y).red() - b.pixelColor(x, y).red()), abs(a.pixelColor(x, y).blue() - b.pixelColor(x, y).blue())) for x in range(0, 800, 7) for y in range(0, 600, 7)) <= 2)
        ok("nomi, blocchi, tavole e guide", d2["ogg"][0]["nome"] == "Riquadro" and d2["ogg"][4]["blocca"] and not d2["ogg"][5]["vis"] and d2["tavole"][1]["nome"] == "Due & <tre>" and d2["tavole"][1]["sfondo"] == "" and d2["guide"]["o"] == [20.5]); ok("forme ancora vive", [o["k"] for o in d2["ogg"]] == ["rett", "ell", "stella", "testo", "gruppo", "tracciato"] and d2["ogg"][2]["lati"] == 7 and d2["ogg"][3]["t"] == d["ogg"][3]["t"], [o["k"] for o in d2["ogg"]])
        for c, p in (("rosso", "M10 10 h80 v80 h-80z"), ("arco", "M10 50a40 40 0 1 0 80 0 40 40 0 10-80 0z"), ("curve", "M10 80 C 40 10, 65 10, 95 80 S 150 150, 180 80 Q 10,20 5,5 T 9,9"), ("attaccati", "M.5.5L10-5e0-3 2")): ok(f"path: {c}", len(sv.tracciato(p)) >= 1)
        a = mo.da_punti(sv.tracciato("M10 50a40 40 0 1 0 80 0 40 40 0 10-80 0z")).boundingRect(); ok("arco: cerchio giusto", vicini((a.x(), a.y(), a.width(), a.height()), (10, 10, 80, 80), .1), a)
        for n in sorted(os.listdir(A + "/traccia/modelli")): d, no, _ = sv.leggi(open(A + "/traccia/modelli/" + n, "rb").read()); ok("modello " + n, d["ogg"] and not no, no)
        def rifiuta(x):
            try: sv.leggi(x); return False
            except sv.NonSiApre: return True
        ok("rifiuta: non SVG, rotto, entità a matrioska, troppo grande", all(map(rifiuta, (b"", b"ciao", b"<html/>", b"<svg xmlns='http://www.w3.org/2000/svg'><g>", b'<!DOCTYPE svg [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]><svg xmlns="http://www.w3.org/2000/svg"><text>&b;</text></svg>', b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg xmlns="http://www.w3.org/2000/svg"><text>&x;</text></svg>', b" " * (sv.PESO + 1), gzip.compress(b" " * (sv.PESO + 5))))))
        d, no, _ = sv.leggi(b"<svg xmlns='http://www.w3.org/2000/svg'>" + b"<g>" * 3000 + b"<rect width='9' height='9'/>" + b"</g>" * 3000 + b"</svg>"); ok("gruppi profondissimi: niente crolli, e si dice", any("profondi" in x[0] for x in no), no)
        p = [(50 + 40 * math.cos(i / 40), 50 + 40 * math.sin(i / 40)) for i in range(252)]; l = mo.liscia(p, 1); ok("matita: 252 punti → un cerchio chiuso di pochi punti", l[0]["ch"] and len(l[0]["n"]) <= 8, (l[0]["ch"], len(l[0]["n"]))); mo.scorda()

    if caso == "forme":
        f = F(); f.foto("inizio"); ok("si parte dalla schermata iniziale", f.t.inizio); f.nuovo(); ok("disegno nuovo", not f.t.inizio and len(f.t.d["tavole"]) == 1)
        f.k(K.Key_R); ok("tasto R: rettangolo", f.t._ar == "rett"); f.tira((100, 100), (400, 300)); ok("rettangolo trascinato", len(f.ogg) == 1 and vicini(f.box(), (100, 100, 300, 200), 3), f.box()); ok("poi torna a scegliere", f.t._ar == "scegli" and f.t.sel == [f.ogg[0]["id"]])
        f.premi("Ellisse"); f.tira((600, 100), (800, 250), SH); b = f.box(); ok("ellisse con Maiusc: cerchio", abs(b[2] - b[3]) < .2, b); f.k(K.Key_Y); f.tira((100, 500), (300, 700)); f.k(K.Key_S); f.tira((400, 500), (600, 700)); f.k(K.Key_L); f.tira((700, 500), (900, 560), SH); b = f.box(); ok("linea con Maiusc: dritta", b[3] < .1 and f.ogg[-1]["k"] == "tracciato", b)
        ok("cinque figure", [o["k"] for o in f.ogg] == ["rett", "ell", "poli", "stella", "tracciato"]); f.k(K.Key_R); f.clic(900, 900); ok("un clic solo: misura pronta", len(f.ogg) == 6 and f.box()[2] > 100, f.box())
        f.k(K.Key_Z, CT, 6); ok("annulla tutto", len(f.ogg) == 0, len(f.ogg)); f.k(K.Key_Z, CT | SH, 6); ok("ripeti tutto", len(f.ogg) == 6, len(f.ogg))
        f.clic(250, 200); ok("clic sceglie", f.t.sel == [f.ogg[0]["id"]]); f.premi("Riempimento, #1F7CF0"); f.foto("colori"); ok("tavolozza: un colore", (f.premi("#E2434A"), f.t.uno()["riemp"]["c"].lower() == "#e2434a")[1], f.t.uno()["riemp"]); f.premi("Sfumatura dritta"); ok("sfumatura", f.t.uno()["riemp"]["t"] == "lin", f.t.uno()["riemp"]); f.k(K.Key_Escape); ok("Esc chiude la tavolozza", not any(x.property("titolo") == "Riempimento" and x.isVisible() and x.property("tappa") is not None for x in figli(f.w.contentItem())))
        f.k(K.Key_B); c = f.P(500, 900); f.tira(c, c, punti=[QPoint(round(c.x() + i * 4), round(c.y() + 30 * math.sin(i / 6))) for i in range(60)]); n = sum(len(s["n"]) for s in f.ogg[-1]["sub"]); ok("matita: 60 punti diventano pochi", f.ogg[-1]["k"] == "tracciato" and 3 <= n <= 14, n); f.foto("forme"); f.t.chiudi()

    if caso == "penna":
        f = F(); f.nuovo(); f.k(K.Key_P); f.clic(200, 200); f.clic(500, 200); f.tira((500, 500), (400, 600)); ok("penna: tre punti, l'ultimo curvo", len(f.ogg[0]["sub"][0]["n"]) == 3 and f.ogg[0]["sub"][0]["n"][2][6] == 1, f.ogg[0]["sub"]); f.k(K.Key_Z, CT); ok("Ctrl+Z toglie l'ultimo punto", len(f.ogg[0]["sub"][0]["n"]) == 2)
        f.clic(500, 500); f.foto("penna"); f.clic(200, 200); ok("tornando al primo si chiude", f.ogg[0]["sub"][0]["ch"] and f.t.penna is None and len(f.ogg[0]["sub"][0]["n"]) == 3, f.ogg[0]["sub"])
        f.k(K.Key_A); f.clic(500, 200); ok("arnese punti: scelto uno", len(f.t.nodi) == 1, f.t.nodi); f.tira((500, 200), (620, 150)); n = f.ogg[0]["sub"][0]["n"][1]; ok("punto trascinato", vicini(n[:2], (620, 150), 4), n); f.premi("Morbido"); n = f.ogg[0]["sub"][0]["n"][1]; ok("punto morbido", n[6] == 1 and n[2:4] != n[:2]); a = [*n]
        f.tira((n[4], n[5]), (n[4] + 60, n[5])); n = f.ogg[0]["sub"][0]["n"][1]; g = abs((n[0] - n[2]) * (n[5] - n[1]) - (n[1] - n[3]) * (n[4] - n[0])) / math.dist(n[:2], n[2:4]) / math.dist(n[:2], n[4:6]); ok("maniglie sempre in fila", n[4:6] != a[4:6] and g < 1e-3, (a, n))
        c = len(f.ogg[0]["sub"][0]["n"]); f.doppio(200 + 150, 200 + 150); ok("doppio clic sulla linea: un punto in più", len(f.ogg[0]["sub"][0]["n"]) == c + 1, len(f.ogg[0]["sub"][0]["n"])); f.foto("punti"); f.k(K.Key_Delete); ok("Canc toglie il punto", len(f.ogg[0]["sub"][0]["n"]) == c and len(f.ogg) == 1)
        f.k(K.Key_V); f.k(K.Key_Escape); f.k(K.Key_P); f.clic(700, 700); f.clic(900, 700); f.k(K.Key_Return); ok("Invio: linea aperta", not f.ogg[1]["sub"][0]["ch"] and f.t._ar == "scegli"); f.k(K.Key_P); f.clic(900, 700); f.clic(900, 900); f.k(K.Key_Return); ok("riprende da un capo", len(f.ogg) == 2 and len(f.ogg[1]["sub"][0]["n"]) == 3, [len(o["sub"][0]["n"]) for o in f.ogg])
        f.k(K.Key_P); f.clic(50, 50); f.k(K.Key_Escape); ok("un punto solo non lascia niente", len(f.ogg) == 2, len(f.ogg)); f.t.chiudi()

    if caso == "trasforma":
        f = F(); f.nuovo(); f.k(K.Key_R); f.tira((100, 100), (300, 200)); f.t.metti("r", 20); f.t.metti("contp", mo.pieno("#101828")); f.t.metti("contw", 6)
        f.tira((200, 150), (400, 350)); ok("spostata", vicini(f.box(), (300, 300, 200, 100), 3), f.box()); f.tira((500, 400), (700, 420)); b = f.box(); ok("allargata da un angolo, contorno e angoli intatti", vicini(b, (300, 300, 400, 120), 4) and f.ogg[0]["r"] == 20 and f.ogg[0]["cont"]["w"] == 6, (b, f.ogg[0]["r"])); f.tira((b[0] + b[2], b[1] + b[3]), (b[0] + b[2] * .5, b[1] + b[3] * .5), SH); ok("con Maiusc tutto in proporzione", vicini(f.box()[2:], (200, 60), 4) and abs(f.ogg[0]["r"] - 10) < .4, (f.box(), f.ogg[0]["r"]))
        w, b = f.t.telaio(); g = X._pezzo("tela").giro(w * f.tela.V(), b); g = f.tela.mapToItem(f.w.contentItem(), g); c = f.box(); f.tira(QPoint(round(g.x()), round(g.y())), f.P(c[0] + 600, c[1] + c[3] / 2)); ok("girata di 90°", abs(f.t._stato()["giro"] - 90) < 2 and vicini(f.box()[2:], (60, 200), 4), (f.t._stato()["giro"], f.box()))
        f.t.metti("giro", 30); f.t.metti("w", 300); s = f.t._stato(); ok("dal pannello: giro 30, larga 300 e resta dritta", abs(s["giro"] - 30) < .01 and abs(s["w"] - 300) < .01 and f.ogg[0]["w"] > 299, s["w"]); f.k(K.Key_Right, SH); f.k(K.Key_Up); ok("frecce", abs(f.t._stato()["x"] - s["x"] - 10) < .01 and abs(f.t._stato()["y"] - s["y"] + 1) < .01)
        f.nuovo(); f.k(K.Key_R); f.tira((100, 100), (300, 300)); f.k(K.Key_R); f.tira((500, 500), (640, 620)); a = f.box(); p, q = f.P(570, 560), f.P(570, 200 + 63); f.tira(p, QPoint(p.x() + 60, q.y())); b = f.box(); ok("aggancio: un bordo o un centro cade su quelli dell'altra", min(abs(b[1] + b[3] * i - 100 - 200 * j) for i in (0, .5, 1) for j in (0, .5, 1)) < .06, b)
        n = len(f.ogg); f.tira((b[0] + 30, b[1] + 30), (b[0] + 30, 800), AL); ok("Alt trascina una copia", len(f.ogg) == n + 1 and vicini(f.box(f.ogg[1]), b, .1), len(f.ogg)); f.k(K.Key_A, CT); ok("Ctrl+A", len(f.t.sel) == 3); f.premi("Allinea a sinistra"); ok("allineate", len({f.box(o)[0] for o in f.ogg}) == 1, [f.box(o) for o in f.ogg]); f.k(K.Key_G, CT); ok("Ctrl+G", len(f.ogg) == 1 and f.ogg[0]["k"] == "gruppo"); f.foto("gruppo")
        b = f.box(); f.tira((b[0] + b[2], b[1] + b[3]), (b[0] + b[2] / 2, b[1] + b[3] / 2)); ok("gruppo rimpicciolito in proporzione", vicini(f.box()[2:], (b[2] / 2, b[3] / 2), 3), (b, f.box())); f.k(K.Key_G, CT | SH); ok("separato", len(f.ogg) == 3)
        f.nuovo(); f.k(K.Key_R); f.tira((100, 100), (400, 400)); f.k(K.Key_E); f.tira((300, 300), (600, 600), CT); f.k(K.Key_A, CT); ok("due scelte", len(f.t.sel) == 2)
        for x, dentro, fuori in (("Unisci", (550, 450), (120, 590)), ("Togli quelle sopra", (150, 150), (370, 370)), ("Tieni solo dove si toccano", (370, 370), (150, 150)), ("Togli dove si toccano", (150, 150), (380, 380))): f.premi(x); r = f.px(*dentro), f.px(*fuori); ok(x, len(f.ogg) == 1 and r[0] != "#ffffff" and r[1] == "#ffffff", r); f.k(K.Key_Z, CT); ok("   e si annulla", len(f.ogg) == 2); f.k(K.Key_A, CT)
        f.premi("Ritaglia con quella sopra"); ok("ritaglio", f.ogg[0].get("clip") and f.px(150, 150) == "#ffffff" and f.px(370, 370) != "#ffffff", f.ogg[0]["k"]); f.t.chiudi()

    if caso == "livelli":
        f = F(); f.nuovo()
        for i, k in enumerate((K.Key_R, K.Key_E, K.Key_S)): f.k(k); f.tira((100 + i * 250, 100), (300 + i * 250, 300))
        f.premi("Figure"); ok("elenco: la più alta in cima", [x["k"] for x in f.t._livelli()] == ["stella", "ell", "rett"]); f.foto("figure"); f.premi("Nascosta", 1); ok("occhio: nascosta", not f.ogg[1]["vis"]); f.premi("Bloccata", 2); ok("lucchetto: bloccata", f.ogg[0]["blocca"]); f.k(K.Key_Escape); f.clic(200, 200); ok("bloccata: il clic non la prende", f.t.sel == [], f.t.sel)
        L = next(x for x in figli(f.w.contentItem()) if x.metaObject().className().startswith("Livelli")); y = lambda i: (lambda p: QPoint(round(p.x()), round(p.y())))(L.mapToItem(f.w.contentItem(), QPointF(110, i * 36 + 18 + 8))); f.tira(y(0), y(2) + QPoint(0, 14)); ok("trascinata in fondo", [o["k"] for o in f.ogg] == ["stella", "rett", "ell"], [o["k"] for o in f.ogg])
        i = f.ogg[0]["id"]; f.t.scegli(i, False); f.t.scegli(f.ogg[2]["id"], True); f.k(K.Key_G, CT); ok("raggruppa dall'elenco", [o["k"] for o in f.ogg] == ["rett", "gruppo"], [o["k"] for o in f.ogg]); f.t.apriGruppo(f.ogg[1]["id"]); gira(); f.t.riordina(f.ogg[0]["id"], i, True); ok("trascinata dentro un gruppo", len(f.ogg) == 1 and len(f.ogg[0]["figli"]) == 3, f.ogg[0]["k"]); f.k(K.Key_Z, CT); ok("annulla: fuori di nuovo", len(f.ogg) == 2 and len(f.ogg[1]["figli"]) == 2)
        f.premi("Aspetto"); f.k(K.Key_Escape, n=3); b = f.box(f.t.trova(i)); f.clic(b[0] + b[2] / 2, b[1] + b[3] / 2); ok("clic prende il gruppo intero", f.t.sel == [f.ogg[1]["id"]], f.t.sel); f.doppio(b[0] + b[2] / 2, b[1] + b[3] / 2); ok("doppio clic entra", f.t.sel == [i] and f.t.dentro == [f.ogg[1]["id"]], (f.t.sel, f.t.dentro)); x = f.box(f.t.trova(i)); f.tira((b[0] + b[2] / 2, b[1] + b[3] / 2), (b[0] + b[2] / 2 + 50, b[1] + b[3] / 2 + 200)); ok("si muove solo lei", f.ogg[1]["figli"][0]["m"][5] > 200, f.ogg[1]["figli"][0]["m"]); f.k(K.Key_Escape); ok("Esc esce", f.t.dentro == []); f.t.chiudi()

    if caso == "testo":
        f = F(); f.nuovo(); f.k(K.Key_T); f.clic(200, 300); f.scrivi("Ciao mondo"); ok("le lettere non cambiano arnese", f.t._ar == "scegli"); f.foto("scrive"); f.k(K.Key_Return, CT); ok("testo scritto sulla tela", f.ogg and f.ogg[0]["t"] == "Ciao mondo", f.ogg and f.ogg[0]["t"]); f.t.metti("corpo", 120); f.t.metti("riemp", mo.pieno("#E2434A")); b = f.box(); f.foto("testo"); f.doppio(b[0] + 60, b[1] + b[3] / 2); f.k(K.Key_End); f.k(K.Key_Return); f.scrivi("ancora"); f.clic(1000, 1000); ok("doppio clic riapre; clic fuori chiude", f.ogg[0]["t"] == "Ciao mondo\nancora", f.ogg[0]["t"])
        f.k(K.Key_Escape); f.clic(b[0] + 60, b[1] + b[3] / 2); p = f.px(*[round(v) for v in (b[0] + 20, b[1] + b[3] * .5)]); a = mo.immagine_di(f.ogg, QRectF(0, 0, 1080, 1080), 540, 540, "#FFFFFF"); f.premi("Modifica i punti"); ok("testo in tracciato", f.ogg[0]["k"] == "tracciato" and f.t._ar == "nodi", f.ogg[0]["k"]); z = mo.immagine_di(f.ogg, QRectF(0, 0, 1080, 1080), 540, 540, "#FFFFFF"); ok("uguale a prima", sum(a.pixel(x, y) != z.pixel(x, y) for x in range(0, 540, 3) for y in range(0, 540, 3)) < 60, sum(a.pixel(x, y) != z.pixel(x, y) for x in range(0, 540, 3) for y in range(0, 540, 3)))
        f.k(K.Key_T); f.clic(500, 900); f.k(K.Key_Escape); ok("testo vuoto: non resta niente", len(f.ogg) == 1); f.t.chiudi()

    if caso == "salva":
        f = F(); f.nuovo(); f.k(K.Key_R); f.tira((100, 100), (300, 300)); ok("la bozza si tiene da sola", aspetta(lambda: os.path.exists(f"{X.BOZZE}/{f.t.bozza}.png"), 6)); l = f.t.lavori(); mia = [x for x in l if os.path.basename(x["path"]) == f.t.bozza + ".json"]; ok("è fra i lavori da riprendere", len(mia) == 1 and mia[0]["bozza"], l)
        g = F(l[0]["path"]); gira(.3); ok("la stessa bozza in un'altra finestra: una copia", g.t.bozza != f.t.bozza and len(g.ogg) == 1 and g.avvisi, g.avvisi); g.t.chiudi(); f.t.salva(H + "/Immagini/prova"); dorme(f); p = H + "/Immagini/prova.svg"; ok("salvato come SVG", os.path.exists(p) and not f.t.modificato and f.t.path == p, (os.listdir(H + "/Immagini"), f.avvisi)); ok("la bozza se ne va", not os.path.exists(f"{X.BOZZE}/{f.t.bozza}.json"))
        g.w.close(); f.w.requestActivate(); gira(.2); f.k(K.Key_E); f.tira((500, 500), (700, 700)); ok("   (seconda figura)", len(f.ogg) == 2); f.t.chiudi(); f.t.lucchetto.close(); g = F(p); gira(.4); ok("chiuso senza salvare: riaprendo il file c'è tutto", len(g.ogg) == 2 and g.t.modificato, len(g.ogg)); g.k(K.Key_S, CT); dorme(g); gira(.1); ok("Ctrl+S sullo stesso file", open(p).read().count("<ellipse") == 1 and len([x for x in os.listdir(H + "/Immagini") if x.startswith("prova")]) == 1, os.listdir(H + "/Immagini"))
        open(p, "a").write("<!-- altro -->"); g.t.sel = [g.ogg[0]["id"]]; g.k(K.Key_D, CT); g.k(K.Key_S, CT); dorme(g); ok("file cambiato da altri: non si sovrascrive", os.path.exists(H + "/Immagini/prova (2).svg") and "altro" in open(p).read(), os.listdir(H + "/Immagini")); g.t.chiudi()
        g.t.salva("/proc/no/x.svg"); dorme(g); ok("cartella protetta: si dice", any("Non riesco a salvare" in a for a, _ in g.avvisi), g.avvisi[-1:]); json.dump({"d": 3}, open(X.BOZZE + "/nrotta.json", "w")); g.t.apri(X.BOZZE + "/nrotta.json"); ok("bozza rovinata: si dice e si resta", g.ogg and "Non riesco ad aprire" in g.avvisi[-1][0], g.avvisi[-1:])

    if caso == "esporta":
        f = F(); f.t.modello("volantino", "Volantino"); gira(.2); f.k(K.Key_E, CT); f.foto("esporta"); f.premi("2×"); f.premi("256 px"); f.premi("Esporta", -1) if False else None; f.t.esporta({"tipo": "png", "cosa": "tavola", "misure": [1, 2, 256], "trasparente": False, "dove": H + "/Immagini", "nome": "vol/antino"}); dorme(f); gira(.1); l = f.usciti[-1]; ok("tre PNG", [QImage(x).height() for x in l] == [794, 1587, 256], [(x, QImage(x).size().toTuple()) for x in l]); FOTO and QImage(l[1]).save(FOTO + "/volantino.png")
        f.t.tavola("aggiungi", [321.3, 207.9]); f.t.esporta({"tipo": "pdf", "cosa": "tutte", "dove": H + "/Immagini", "nome": "due"}); dorme(f); gira(.1); b = open(f.usciti[-1][0], "rb").read(); import re; ok("PDF di due pagine, misure vere", b[:5] == b"%PDF-" and len(re.findall(rb"/Type\s*/Page\b", b)) == 2 and b"/MediaBox [0 0 4" in b, re.findall(rb"/MediaBox[^\n]*", b)); print("     ", re.findall(rb"/MediaBox[^\n\]]*", b), len(b) // 1024, "KB"); FOTO and open(FOTO + "/due.pdf", "wb").write(b)
        f.t.sel = [f.ogg[1]["id"]]; f.t.esporta({"tipo": "svg", "cosa": "scelte", "dove": H + "/Immagini", "nome": "pezzo"}); dorme(f); gira(.1); d, no, _ = sv.leggi(open(f.usciti[-1][0], "rb").read()); ok("SVG di una figura", len(d["ogg"]) == 1 and not no, no); f.t.esporta({"tipo": "png", "cosa": "tavola", "misure": [9.9, 100000], "dove": H + "/Immagini", "nome": "x"}); dorme(f); gira(.1); ok("misura assurda: si dice", "troppo grande" in f.avvisi[-1][0], f.avvisi[-1:]); ok("niente file a metà", not [x for x in os.listdir(H + "/Immagini") if x.endswith(".tmp")]); f.t.chiudi()

    if caso == "estraneo":
        g = QImage(20, 10, QImage.Format.Format_RGB32); g.fill(QColor("#ff0000")); g.save(H + "/r.png"); foto = base64.b64encode(open(H + "/r.png", "rb").read()).decode()
        s = f'''<?xml version="1.0"?><!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd" [<!ENTITY ns_svg "http://www.w3.org/2000/svg">]>
<svg xmlns="&ns_svg;" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 200 100" width="400"><style>.a{{fill:#14995a;stroke:none}} #b{{fill:rgb(100%,0%,0%)}} a:hover{{fill:red}}</style><script>alert(1)</script>
<defs><linearGradient id="g"><stop offset="0" stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><linearGradient id="g2" xlink:href="#g" gradientUnits="userSpaceOnUse" x1="100" y1="0" x2="200" y2="0"/><clipPath id="c"><circle cx="150" cy="75" r="20"/></clipPath><symbol id="s" viewBox="0 0 10 10"><rect width="10" height="10"/></symbol><filter id="f"/><marker id="m"/></defs>
<g transform="translate(10 10) scale(2)"><rect class="a" width="10" height="10"/><circle id="b" cx="20" cy="5" r="5"/></g><rect x="100" y="0" width="100" height="40" fill="url(#g2)"/><g clip-path="url(#c)"><rect x="100" y="50" width="100" height="50" fill="#ffb91f"/></g><use xlink:href="#s" x="10" y="60" width="20" height="20" fill="#7652f0"/>
<path d="M50 60h20v20h-20z" style="fill:none;stroke:#101828;stroke-width:2;filter:url(#f)" marker-end="url(#m)"/><image x="80" y="60" width="16" height="8" href="data:image/png;base64,{foto}"/><image href="https://example.com/x.png" width="9" height="9"/><image href="file:///etc/passwd" width="9" height="9"/><foreignObject/><text x="10" y="98" font-family="NonEsiste, serif" font-size="8">Ab<tspan fill="red">c</tspan></text><blob/></svg>'''
        p = H + "/Immagini/altro.svg"; open(p, "w").write(s); f = F(p); aspetta(lambda: f.persi, 8); gira(.3); f.foto("estraneo"); t = f.t.d["tavole"][0]; ok("misura dal viewBox", (t["w"], t["h"]) == (400, 200), (t["w"], t["h"])); i = mo.immagine_di(f.ogg, QRectF(0, 0, 400, 200), 400, 200, "#FFFFFF"); c = lambda x, y: i.pixelColor(x, y).name()
        ok("classi, id e trasformazioni", c(40, 40) == "#14995a" and c(100, 40) == "#ff0000", (c(40, 40), c(100, 40))); a, b = i.pixelColor(210, 40), i.pixelColor(390, 40); ok("sfumatura ereditata", a.red() > 230 and b.blue() > 230, (a.name(), b.name())); ok("ritaglio", c(300, 150) == "#ffb91f" and c(210, 110) == "#ffffff", (c(300, 150), c(210, 110))); ok("simbolo riusato", c(40, 140) == "#7652f0", c(40, 140)); ok("immagine dentro il file", c(176, 128) == "#ff0000", c(176, 128))
        k = {x[0]: x[2] for x in f.persi}; print("     ", k); ok("dice tutto quello che manca", all(any(q in x for x in k) for q in ("Programmi", "Filtri", "Punte", "fuori dal file", "pagina web", "stile complesse", "Caratteri", "sconosciuti")) and next(v for x, v in k.items() if "fuori" in x) == 2, k)
        f.premi("Va bene"); f.k(K.Key_S, CT); dorme(f); gira(.1); ok("l'originale non si tocca", open(p).read() == s and os.path.exists(H + "/Immagini/altro (Traccia).svg"), os.listdir(H + "/Immagini"))
        QTest.keyClick(f.w, K.Key_A, CT); f.k(K.Key_C, CT); n = len(f.ogg); f.k(K.Key_V, CT); ok("copia e incolla", len(f.ogg) == 2 * n, (n, len(f.ogg))); app.clipboard().setText('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><circle r="4" cx="4" cy="4"/></svg>'); f.k(K.Key_V, CT); ok("incolla un SVG copiato altrove", len(f.ogg) == 2 * n + 1 and f.ogg[-1]["k"] == "ell"); f.t.chiudi()

    if caso == "peso":
        import random; random.seed(3); f = F(); f.nuovo(2000, 2000)
        for n in (300, 3000):
            f.t.d["ogg"] = [mo.figura(random.choice(("rett", "ell", "stella")), m=[1, 0, 0, 1, random.random() * 1900, random.random() * 1900], w=60.0, h=60.0, r=6.0, lati=5, dentro=.5, riemp=mo.pieno(random.choice(("#1F7CF0", "#EA6A0C", "#14995A")), .8), cont=mo.contorno(mo.pieno("#101828"), 2)) for _ in range(n)]; f.t.sel = []; f.t.fatto(True); f.tela.adatta(); gira(.3)
            def tempi(azione, q=20):
                l = []
                for i in range(q): t = time.perf_counter(); azione(i); f.w.grabWindow(); l.append((time.perf_counter() - t) * 1000)
                return sorted(l)[q // 2]
            v = tempi(lambda i: None); a = tempi(lambda i: f.tela.sposta(7, 3)); z = tempi(lambda i: f.tela.zooma(1.02, 300, 300)); f.tela.adatta(); gira(.3); o = f.ogg[n // 2]; b = f.box(o); f.t.sel = [o["id"]]; f.t.segna(); f.tela.prepara_agganci({o["id"]}); f.tela.in_mano(); d = tempi(lambda i: f.t.sposta_di(2, 1)); f.tela.in_mano(False)
            print(f"      {n} figure: disegno intero {f.tela._lento:.0f} ms; per fotogramma (foto compresa, da ferma {v:.0f}): spostare la vista {a:.0f}, ingrandire {z:.0f}, trascinare una figura {d:.0f} ms"); ok(f"{n} figure: la vista si sposta sotto i 40 ms oltre la foto", a - v < 40, a - v)
        t = time.perf_counter(); s = sv.scrivi(f.t.d); t1 = time.perf_counter(); d, _, _ = sv.leggi(s.encode()); print(f"      3000 figure: scrivere {(t1 - t) * 1000:.0f} ms, leggere {(time.perf_counter() - t1) * 1000:.0f} ms, {len(s) // 1024} KB")

    if caso == "foto":
        for n, mis in (("grande", (1340, 860)), ("piccola", (1366 - 80, 768 - 160))):
            f = F(misura=mis); f.foto("inizio-" + n)
            for k in ("volantino", "etichetta") if n == "grande" else ("post",):
                f.t.modello(k, k); gira(.3); f.foto(k + "-" + n); f.t.sel = [f.ogg[0]["id"]]; f.t.cambiato.emit(); f.foto(k + "-scelta-" + n); x = next(o for o in f.ogg if o["k"] == "testo"); f.t.sel = [x["id"]]; f.t.cambiato.emit(); f.foto(k + "-testo-" + n)
            f.t.apriGruppo(next((o["id"] for o in f.ogg if o["k"] == "gruppo"), "")); f.w.setProperty("lato", "livelli"); f.t._mg("_griglia", True); f.foto("figure-" + n); f.w.setProperty("lato", "aspetto"); f.k(K.Key_F1); f.foto("tasti-" + n); f.k(K.Key_Escape); f.t.chiudi(); f.w.close()

ok("nessun errore nell'interfaccia", not guai, guai[:3])
print(f"RISULTATO  {fatte - len(male)} su {fatte}" + ("   MALE: " + "; ".join(male) if male else "")); sys.stdout.flush(); os._exit(bool(male))
