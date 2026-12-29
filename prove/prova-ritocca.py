"""Ritocca usata davvero: clic e tasti veri sulla finestra, poi si guardano i punti della foto.   python3 -B prove/prova-ritocca.py [PARTE…] [foto=CARTELLA] [scuro] [misura=1366x768]   (serve PySide6)
Parti: segna regola livelli selezioni pennelli progetto file tempi"""
import glob, importlib.util, json, math, os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["QT_QUICK_BACKEND"] = "software"; H = tempfile.mkdtemp(); os.environ["HOME"] = H; os.environ["XDG_RUNTIME_DIR"] = H; os.makedirs(H + "/.config/orbita")
ARG = sys.argv[1:]; USCITA = next((a[5:] for a in ARG if a.startswith("foto=")), ""); MIS = next((a[7:] for a in ARG if a.startswith("misura=")), "1240x800"); open(H + "/.config/orbita/tema-app", "w").write("scuro" if "scuro" in ARG else "chiaro"); PARTI = [a for a in ARG if "=" not in a and a != "scuro"]
R_ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot")); A = R_ + "/usr/lib/orbita/app"
def porta(n, f): s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m = porta("app", A + "/orbita-app.py"); fo = porta("foglio", A + "/foglio.py"); R = fo.R
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QColor, QFontDatabase, QImage, QLinearGradient, QPainter, QRadialGradient
from PySide6.QtTest import QTest
app = m.QGuiApplication([]); male = 0; K = Qt.Key; CT, SH, AL, NO = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.NoModifier; SX = Qt.MouseButton.LeftButton
for f in glob.glob(R_ + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True): QFontDatabase.addApplicationFont(f)
def ok(t, c, extra=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {extra}"), flush=True)
def gira(s=.06):
    f = time.time() + s
    while time.time() < f: app.processEvents(); time.sleep(.004)
guai = []; qInstallMessageHandler(lambda t, c, x: guai.append(x) if ".qml" in x and "propagate" not in x else None)


def paesaggio(w, h, f):
    """una foto finta ma credibile: cielo, colline, casa, e un puntino di sporco nel cielo"""
    i = QImage(w, h, QImage.Format.Format_RGB32); p = QPainter(i); p.setRenderHint(QPainter.RenderHint.Antialiasing); g = QLinearGradient(0, 0, 0, h * .7); g.setColorAt(0, QColor("#5E8FC4")); g.setColorAt(1, QColor("#E9CFA8")); p.fillRect(i.rect(), g); p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(w * .74, h * .3, h * .12); g.setColorAt(0, QColor("#FFF6DC")); g.setColorAt(.6, QColor("#FFE3A0")); g.setColorAt(1, QColor("#00FFE3A0")); p.setBrush(g); p.drawEllipse(QPointF(w * .74, h * .3), h * .12, h * .12)
    for k, (c, y, a, l) in enumerate((("#7C93A8", .55, .05, 2.2), ("#5D7C5A", .66, .06, 1.5), ("#3C5A38", .78, .05, 2.9), ("#22351F", .9, .03, 1.2))):
        q = R.QPainterPath(QPointF(0, h)); [q.lineTo(x, h * (y + a * math.sin(x / w * l * math.pi * 2 + k * 1.7) + .012 * math.sin(x / w * 40 + k))) for x in range(0, w + 8, max(1, w // 300))]; q.lineTo(w, h); p.setBrush(QColor(c)); p.drawPath(q)
    x, y, s = w * .24, h * .6, h * .17; p.setBrush(QColor("#E8E2D6")); p.drawRect(QRectF(x, y, s * 1.3, s)); p.setBrush(QColor("#B5482F")); p.drawPolygon(R.QPolygonF([QPointF(x - s * .12, y), QPointF(x + s * .65, y - s * .6), QPointF(x + s * 1.42, y)])); p.setBrush(QColor("#3B2A1E")); p.drawRect(QRectF(x + s * .5, y + s * .45, s * .3, s * .55)); p.setBrush(QColor("#F6C35A")); p.drawRect(QRectF(x + s * .12, y + s * .3, s * .24, s * .24)); p.setBrush(QColor("#30353D")); p.drawEllipse(QPointF(w * .45, h * .18), h * .009, h * .008); p.end(); i.save(f, None, 93); return f


class App:
    """una finestra aperta su un file"""
    def __init__(s, *f):
        s.s = m.Sys(list(f)); s.e = m.QQmlApplicationEngine(); s.e.addImageProvider("tema", m.Icons()); s.e.rootContext().setContextProperty("Sys", s.s); s.e.load(QUrl.fromLocalFile(A + "/Ritocca.qml"))
        if not s.e.rootObjects(): print("\n".join(guai)); sys.exit(1)
        s.w = s.e.rootObjects()[0]; s.w.setWidth(int(MIS.split("x")[0])); s.w.setHeight(int(MIS.split("x")[1])); s.w.requestActivate(); QTest.qWaitForWindowExposed(s.w); gira(.3); s.g = s.trova(s.w.contentItem(), lambda i: isinstance(i, fo.Foglio))
    def trova(s, i, f):
        if f(i): return i
        return next((r for c in i.childItems() if (r := s.trova(c, f)) is not None), None)
    def tutti(s, i, f, o=None):
        o = [] if o is None else o
        if not i.isVisible(): return o
        if f(i): o.append(i)
        for c in i.childItems(): s.tutti(c, f, o)
        return o
    def clicca(s, nome, quale=0, doppio=False):
        v = s.tutti(s.w.contentItem(), lambda i: (i.property("nome") == nome or i.property("text") == nome or i.property("testo") == nome) and i.width() > 0 and i.isEnabled())
        if len(v) <= quale: ok("c'è «%s»" % nome, False); return
        o = v[quale].parentItem()
        while o:                       # se sta più in basso nel pannello, ci si scorre
            if o.property("contentY") is not None and o.property("contentHeight") > o.height() + 1:
                y = v[quale].mapToItem(o.property("contentItem"), QPointF(0, 0)).y(); o.setProperty("contentY", max(0, min(o.property("contentHeight") - o.height(), y - 60))); gira(.05)
            if o.property("contentX") is not None and o.property("contentWidth") > o.width() + 1:
                x = v[quale].mapToItem(o.property("contentItem"), QPointF(0, 0)).x(); o.setProperty("contentX", max(0, min(o.property("contentWidth") - o.width(), x - 20))); gira(.05)
            o = o.parentItem()
        q = v[quale].mapToScene(QPointF(v[quale].width() / 2, v[quale].height() / 2)).toPoint(); QTest.mouseClick(s.w, SX, NO, q); gira(.12)
    def p(s, x, y):
        """da punti della tela alla finestra"""
        g = s.g; return g.mapToScene(QPointF((x - g.offX) * g.k + g.px, (y - g.offY) * g.k + g.py)).toPoint()
    def tira(s, *pts, mod=NO, n=8):
        q = [s.p(*x) for x in pts]; QTest.mousePress(s.w, SX, mod, q[0]); gira(.02)
        for a, b in zip(q, q[1:]):
            for i in range(1, n + 1): s._muovi(a + (b - a) * (i / n), mod)
        QTest.mouseRelease(s.w, SX, mod, q[-1]); gira(.12)
    def _muovi(s, q, mod):
        from PySide6.QtCore import QEvent
        from PySide6.QtGui import QMouseEvent
        if mod == NO: QTest.mouseMove(s.w, q); gira(.008); return          # come dal sistema: un evento mandato a mano fa perdere la presa a chi sta sopra
        app.sendEvent(s.w, QMouseEvent(QEvent.Type.MouseMove, QPointF(q), QPointF(q), SX, SX, mod)); gira(.008)
    def tocca(s, x, y, mod=NO): QTest.mouseClick(s.w, SX, mod, s.p(x, y)); gira(.15)
    def tasto(s, k, mod=NO, n=1):
        for _ in range(n): QTest.keyClick(s.w, k, mod); gira(.05)
    def scrivi(s, t):
        from PySide6.QtCore import QEvent
        from PySide6.QtGui import QKeyEvent
        for c in t:
            for q in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease): app.sendEvent(s.w, QKeyEvent(q, ord(c.upper()), NO, c))
        gira(.05)
    def attendi(s):
        for _ in range(900):
            gira(.03)
            if not s.g.occupato: return
    def foto(s, n):
        if USCITA: gira(.35); os.makedirs(USCITA, exist_ok=True); s.w.grabWindow().save(f"{USCITA}/{n}.png")
    def colore(s, x, y): return QColor(s.g.colore(x, y))
    def chiudi(s): s.w.close(); gira(.1); s.g.finisci()


def uguali(a, b): a, b = a.convertToFormat(R.RGB), b.convertToFormat(R.RGB); return a.size() == b.size() and bytes(a.constBits()) == bytes(b.constBits())
def vicino(a, b, t=12): return max(abs(a.red() - b.red()), abs(a.green() - b.green()), abs(a.blue() - b.blue())) <= t
F1 = paesaggio(1800, 1200, H + "/foto.png")
def parte(f):
    n = f.__name__
    if not PARTI or n in PARTI:
        print(n, flush=True); g = len(guai); f(); ok(n + ": nessun avviso dal QML", len(guai) == g, "\n".join(dict.fromkeys(guai[g:]))[:1500])


@parte
def segna():
    a = App(F1); g = a.g; ok("si apre pronta per la freccia", a.w.property("tool") == "freccia" and a.w.property("banco") == "segna"); a.tira((300, 300), (700, 500)); ok("una freccia con un trascinamento solo", len(g._marks) == 1 and vicino(a.colore(500, 400), QColor("#FF7A1A"))); a.foto("1-segna")
    a.tasto(K.Key_Q); a.tira((900, 300), (1200, 600)); a.tasto(K.Key_E); ok("l'evidenziatore parte giallo", QColor(a.w.property("ink")) == QColor("#FFC928")); a.tira((300, 900), (900, 900)); a.tasto(K.Key_P); ok("poi torna il colore di prima", QColor(a.w.property("ink")) == QColor("#FF7A1A")); a.tira((1300, 800), (1400, 900), (1500, 800)); ok("riquadro, evidenziatore e penna", len(g._marks) == 4)
    a.tasto(K.Key_T); a.tocca(1000, 200); a.scrivi("ciao mondo"); a.tasto(K.Key_Return); ok("una scritta con un clic", [l["testo"]["t"] for l in g.st["livelli"] if l["tipo"] == "testo"] == ["ciao mondo"], g.livelli); a.tocca(1040, 215); a.tasto(K.Key_End); a.scrivi("!"); a.tasto(K.Key_Return); ok("riscriverla toccandola", [l["testo"]["t"] for l in g.st["livelli"] if l["tipo"] == "testo"] == ["ciao mondo!"])
    c = a.colore(440, 850); a.tasto(K.Key_N); a.tira((400, 700), (800, 1000)); r = g.result(); v = {r.pixel(x, 852) for x in range(520, 531)}; ok("nascondi: resta solo il colore medio", len(v) <= 2, v)
    a.tasto(K.Key_R); a.tira((200, 100), (1600, 1100)); ok("ritaglia", max(abs(g.imgWidth - 1400), abs(g.imgHeight - 1000)) <= 1 / g.k + 1, (g.imgWidth, g.imgHeight)); a.foto("2-segnata")
    n = g.passo; a.tasto(K.Key_Z, CT); ok("annulla", g.imgWidth == 1800 and g.passo == n - 1); a.tasto(K.Key_Z, CT | SH); ok("ripeti", g.imgWidth == 1400)
    a.tasto(K.Key_S, CT); a.attendi(); q = H + "/foto ritoccata.png"; ok("Ctrl+S salva accanto", os.path.exists(q) and QImage(q).width() == 1400 and QImage(F1).width() == 1800); ok("il file è quello che si vede", uguali(QImage(q), g.result())); a.tasto(K.Key_C, CT); a.attendi(); ok("copia", app.clipboard().image().width() == 1400)
    a.tasto(K.Key_F); a.tira((500, 500), (800, 700)); a.chiudi(); b = App(F1); ok("lasciata a metà si ritrova", b.g.resumed and len(b.g._marks) >= 5); b.tasto(K.Key_Z, CT); ok("e si può ancora annullare", b.g.canUndo and b.g.imgWidth == 1400); b.chiudi()


@parte
def regola():
    f = paesaggio(1800, 1200, H + "/r.png"); a = App(f); g = a.g; prima = a.colore(300, 1100); cielo = a.colore(900, 60); a.clicca("Luce e colore"); a.foto("3-regola"); ok("si apre il pannello", a.w.property("banco") == "regola")
    c = a.trova(a.w.contentItem(), lambda i: i.property("k") == "ombre" and i.property("nome")); q = c.mapToScene(QPointF(0, 26)).toPoint(); w = int(c.width())
    QTest.mousePress(a.w, SX, NO, q + QPoint(w // 2, 0)); [a._muovi(q + QPoint(w // 2 + i * w // 25, 0), NO) for i in range(10)]; ok("mentre si trascina non è un passo", g.passo == 0 and g._da is not None); QTest.mouseRelease(a.w, SX, NO, q + QPoint(w // 2 + 9 * w // 25, 0)); gira(.3)
    d = a.colore(300, 1100); ok("ombre: il buio si apre, il cielo quasi no", d.lightness() > prima.lightness() + 15 and abs(a.colore(900, 60).lightness() - cielo.lightness()) < 14, (prima.name(), d.name(), cielo.name(), a.colore(900, 60).name())); ok("lasciato, è un passo solo", g.passo == 1); ok("la foto sotto non cambia", g.pezze["foto"].img == R.leggi(f)[0])
    g.undo()
    for k, v, t in (("luce", 50, lambda a, b: b.lightness() > a.lightness()), ("luce", -50, lambda a, b: b.lightness() < a.lightness()), ("calore", 60, lambda a, b: b.red() - b.blue() > a.red() - a.blue()), ("tinta", 60, lambda a, b: b.green() < a.green()), ("saturazione", 60, lambda a, b: b.hsvSaturation() > a.hsvSaturation()), ("saturazione", -100, lambda a, b: b.hsvSaturation() < 12), ("alteluci", -80, lambda a, b: b.lightness() < a.lightness()), ("bn", True, lambda a, b: b.red() == b.green() == b.blue())):
        x = a.colore(900, 300); g.regola(k, v, False); ok(f"{k} {v}", t(x, a.colore(900, 300)), (x.name(), a.colore(900, 300).name())); g.undo()
    g.regola("contrasto", 60, False); ok("contrasto: scuro più scuro, chiaro più chiaro", a.colore(300, 1150).lightness() < prima.lightness() and a.colore(1332, 360).lightness() >= 235); g.undo()
    gr = a.trova(a.w.contentItem(), lambda i: isinstance(i, fo.Grafico)); q = lambda x, y: gr.mapToScene(QPointF(x * gr.width(), (1 - y) * gr.height())).toPoint(); QTest.mousePress(a.w, SX, NO, q(.5, .5)); [a._muovi(q(.5 - i * .02, .5 + i * .02), NO) for i in range(9)]; QTest.mouseRelease(a.w, SX, NO, q(.34, .66)); gira(.3); cu = g.regolazioni["curve"]; ok("curva piegata col mouse", len(cu["t"]) == 3 and a.colore(900, 300).lightness() > QColor(cielo).lightness() - 60, cu)
    a.clicca("Migliora da sola"); ok("migliora da sola", g.regolazioni["luce"] != 0 or "t" in g.regolazioni["curve"]); [g.regola(k, v, False) for k, v in (("ombre", 45), ("saturazione", 25), ("nitidezza", 40))]; a.clicca("Prima e dopo"); a.foto("4-prima-dopo"); a.clicca("Prima e dopo")
    r = g.result(); s = fo.Foglio.result; z = R.scala(r, 180, 120); v = R.scala(g._cache[0], 180, 120); df = R.dipingi(QImage(z).convertToFormat(R.F), "Difference", v.convertToFormat(R.F)).convertToFormat(R.RGB); mx = sorted(b for i, b in enumerate(bytes(df.constBits())) if i % 4 < 3); ok("l'anteprima è come la foto esportata", mx[int(len(mx) * .97)] <= 10, (mx[len(mx) // 2], mx[int(len(mx) * .97)], mx[-1]))
    n = g.st["W"]; x = a.colore(60, 99); a.clicca("Ruota a destra"); ok("ruota", (g.imgWidth, g.imgHeight) == (1200, 1800) and vicino(a.colore(1100, 60), x), (a.colore(1100, 60).name(), x.name(), g.imgWidth)); a.clicca("Ruota a sinistra"); g.raddrizza(5, False); t = g.result(); ok("raddrizza senza angoli vuoti", g.imgWidth < 1800 and all(t.pixelColor(x, y).alpha() == 255 for x in (0, t.width() - 1) for y in (0, t.height() - 1)), g.imgWidth); g.raddrizza(0, False); ok("e torna intera", g.imgWidth == 1800 and n == 1800)
    a.tasto(K.Key_M); a.tira((100, 700), (900, 1150)); x, y = a.colore(400, 1100), a.colore(1500, 1100); a.clicca("Bianco e nero", 0); g.regola("bn", True, False); ok("con una selezione si regola solo lì", a.colore(400, 1100).hsvSaturation() == 0 and vicino(a.colore(1500, 1100), y, 1), (a.colore(400, 1100).name(), y.name(), a.colore(1500, 1100).name())); a.foto("5-regola-selezione"); a.chiudi()


@parte
def livelli():
    f = paesaggio(1800, 1200, H + "/l.png"); a = App(f); g = a.g; a.clicca("Componi"); i = QImage(600, 400, QImage.Format.Format_ARGB32); i.fill(QColor("#DB3F78")); i.save(H + "/rosa.png"); g.aggiungi(H + "/rosa.png"); gira(.2); ok("un'immagine sopra", vicino(a.colore(900, 600), QColor("#DB3F78"), 2) and g.attivo["nome"] == "rosa")
    a.tasto(K.Key_S); a.tira((900, 600), (500, 400)); ok("si sposta col mouse", vicino(a.colore(500, 400), QColor("#DB3F78"), 2) and not vicino(a.colore(1100, 700), QColor("#DB3F78"), 20)); c = g.cornice; a.tira(tuple(c[2]), (c[2][0] + 300, c[2][1] + 200)); d = g.cornice; ok("l'angolo ingrandisce tenendo le proporzioni", abs((d[1][0] - d[0][0]) / (d[2][1] - d[1][1]) - 1.5) < .01 and abs(d[1][0] - d[0][0] - 900) < 12, d); ok("annullare è un passo solo", (g.undo(), abs(g.cornice[1][0] - g.cornice[0][0] - 600) < 1)[1])
    s = a.p((c[0][0] + c[1][0]) / 2, c[0][1]) - QPoint(0, 30); cc = a.p((c[0][0] + c[1][0]) / 2, (c[0][1] + c[2][1]) / 2); r = cc.y() - s.y(); QTest.mousePress(a.w, SX, NO, s); [a._muovi(cc + QPoint(round(r * math.sin(t * .087)), -round(r * math.cos(t * .087))), NO) for t in range(1, 10)]; a.foto("6-trasforma"); QTest.mouseRelease(a.w, SX, NO, cc + QPoint(round(r * math.sin(.783)), -round(r * math.cos(.783)))); gira(.1); an = math.degrees(math.atan2(g.cornice[1][1] - g.cornice[0][1], g.cornice[1][0] - g.cornice[0][0])); ok("il pomello gira", 40 < an < 50, an)
    g.fusione("moltiplica"); ok("moltiplica scurisce", a.colore(500, 400).lightness() < QColor("#DB3F78").lightness()); g.fusione("normale"); g.opacita(.5, False); x = a.colore(500, 400); ok("opacità a metà", not vicino(x, QColor("#DB3F78"), 10) and x.red() > 150); g.opacita(1, False)
    tut = [f for f in R.FUSIONI if (g.fusione(f), g.result().isNull())[1]]; ok("tutti i metodi di fusione disegnano", not tut, tut); g.fusione("normale")
    a.clicca("Nascondi"); ok("nascondi col clic sull'occhio", not g.livelli[0]["vis"], g.livelli); a.clicca("Mostra"); ok("e riappare", g.livelli[0]["vis"])
    a.tasto(K.Key_T); a.tocca(1000, 200); a.scrivi("titolo"); a.tasto(K.Key_Return); ok("testo su un livello suo", g.livelli[0]["tipo"] == "testo"); a.foto("7-livelli"); g.ordina(g.livelli[0]["id"], -1); ok("ordine", g.livelli[1]["tipo"] == "testo"); n = len(g.livelli); a.clicca("Storia"); a.foto("8-storia"); g.vaiPasso(2); ok("storia: torna indietro", g.passo == 2); g.vaiPasso(99); ok("e avanti", len(g.livelli) == n and g.passo == len(g.passi)); a.clicca("Livelli")
    a.tasto(K.Key_Delete); ok("canc elimina il livello", len(g.livelli) == n - 1); g.scegli(1); g.svuota(); ok("lo sfondo bloccato non si tocca", any(l["id"] == 1 for l in g.livelli)); a.chiudi()


@parte
def selezioni():
    f = paesaggio(1800, 1200, H + "/s.png"); a = App(f); g = a.g; a.clicca("Componi"); al = lambda x, y: g.st["sel"].copy(x, y, 1, 1).convertToFormat(R.F).pixelColor(0, 0).alpha() if g.st["sel"] is not None else None
    a.tasto(K.Key_M); a.tira((200, 200), (600, 500)); ok("rettangolo", (al(400, 300), al(700, 300)) == (255, 0)); a.tira((800, 200), (1000, 500), mod=SH); ok("Maiusc aggiunge", (al(400, 300), al(900, 300)) == (255, 255)); a.tira((150, 150), (450, 550), mod=AL); ok("Alt toglie", (al(300, 300), al(500, 300)) == (0, 255)); a.tasto(K.Key_I, CT); ok("inverti", (al(300, 300), al(500, 300)) == (255, 0)); a.tasto(K.Key_D, CT); ok("deseleziona", not g.selezione); a.tasto(K.Key_Z, CT); ok("la selezione si annulla e torna", g.selezione); a.tasto(K.Key_D, CT)
    a.tasto(K.Key_O); a.tira((200, 200), (600, 600)); ok("ovale", (al(400, 400), al(210, 210)) == (255, 0)); a.tasto(K.Key_L); a.tira((900, 200), (1300, 200), (1100, 600)); ok("mano libera", (al(1100, 300), al(920, 500)) == (255, 0), (al(1100, 300), al(920, 500)))
    a.tasto(K.Key_B); a.tocca(540, 760); ok("per colore: la facciata sì, il cielo no", (al(560, 740), al(900, 100)) == (255, 0), (al(560, 740), al(900, 100))); a.foto("9-selezione"); g.sel("sfuma", 12); v = {al(x, 800) for x in range(395, 470)}; ok("sfuma il bordo", len(v) > 6, v); g.undo()
    b = a.colore(560, 740); a.clicca("Metti in un livello"); ok("in un livello a sé", g.attivo["tipo"] == "foto" and not g.selezione and g.livelli[0]["nome"].startswith("Ritaglio"), g.livelli); a.tasto(K.Key_S); a.tira((560, 740), (1200, 740)); ok("spostato, sotto c'è ancora la foto", vicino(a.colore(1200, 740), b, 4) and vicino(a.colore(560, 740), b, 2), (a.colore(1200, 740).name(), b.name()))
    a.tasto(K.Key_M); a.tira((1100, 700), (1300, 780)); a.tasto(K.Key_Delete); ok("canc svuota la selezione con una maschera", g.attivo["masc"] and not vicino(a.colore(1200, 740), b, 20)); a.foto("10-ritaglio"); a.chiudi()


@parte
def pennelli():
    f = paesaggio(1800, 1200, H + "/p.png"); a = App(f); g = a.g; a.clicca("Componi"); a.w.setProperty("raggio", 30); a.w.setProperty("durezza", 100); a.w.setProperty("ink", QColor("#EC4C4C")); a.tasto(K.Key_D); a.tira((300, 200), (900, 200)); ok("pennello su un livello nuovo", vicino(a.colore(600, 200), QColor("#EC4C4C"), 3) and g.attivo["tipo"] == "pennello", a.colore(600, 200).name()); a.tira((300, 300), (900, 300)); ok("il secondo colpo sta nello stesso livello", len(g.livelli) == 2 and vicino(a.colore(600, 300), QColor("#EC4C4C"), 3))
    v = [a.colore(600, y).name() for y in range(190, 211)]; ok("tratto pieno e continuo", len(set(v)) == 1, set(v)); a.tasto(K.Key_G); a.tira((600, 150), (600, 350)); ok("gomma", not vicino(a.colore(600, 200), QColor("#EC4C4C"), 30) and vicino(a.colore(400, 200), QColor("#EC4C4C"), 3)); a.tasto(K.Key_Z, CT); ok("annulla la gomma", vicino(a.colore(600, 200), QColor("#EC4C4C"), 3)); a.tasto(K.Key_Z, CT, 3); ok("annulla tutto: com'era", not g.passo and uguali(g.result(), QImage(f))); a.tasto(K.Key_Y, CT, 3); ok("ripeti tutto", not vicino(a.colore(600, 200), QColor("#EC4C4C"), 30) and vicino(a.colore(400, 200), QColor("#EC4C4C"), 3)); g.vaiPasso(0)
    x, y = 810, 216; s = a.colore(x, y); a.w.setProperty("raggio", 22); a.tasto(K.Key_C); a.foto("11-difetto"); a.tocca(x, y); d = a.colore(x, y); ok("cerotto: il puntino sparisce", vicino(d, a.colore(760, y), 9) and not vicino(s, d, 40), (s.name(), d.name(), a.colore(760, y).name())); ok("su un livello suo", g.livelli[0]["nome"] == "Difetti tolti"); a.foto("12-cerotto")
    g.scegli(1); a.w.setProperty("raggio", 60); a.tasto(K.Key_K); a.tocca(1500, 1000); ok("timbro senza sorgente: lo spiega", len(g.livelli) == 2); b = a.colore(560, 740); a.tocca(560, 740, mod=AL); a.tira((1400, 740), (1440, 740)); ok("timbro: copia la facciata", vicino(a.colore(1400, 740), b, 4), (a.colore(1400, 740).name(), b.name()))
    g.vaiPasso(0); a.tasto(K.Key_Z); a.tocca(560, 740); ok("secchiello: riempie la facciata e basta", vicino(a.colore(560, 740), QColor("#EC4C4C"), 3) and not vicino(a.colore(900, 100), QColor("#EC4C4C"), 40), a.colore(560, 740).name()); g.undo(); a.tasto(K.Key_U); a.tira((0, 600), (1799, 600)); ok("sfumatura: piena a sinistra, trasparente a destra", vicino(a.colore(4, 100), QColor("#EC4C4C"), 6) and vicino(a.colore(1795, 100), QColor(R.leggi(f)[0].pixelColor(1795, 100)), 6)); a.foto("13-sfumatura")
    g.maschera(); a.tasto(K.Key_G); a.w.setProperty("raggio", 80); a.tira((50, 900), (300, 900)); ok("la gomma nella maschera scopre la foto", g.suMaschera and vicino(a.colore(150, 900), QColor(R.leggi(f)[0].pixelColor(150, 900)), 4), a.colore(150, 900).name()); a.tasto(K.Key_D); a.tira((50, 900), (300, 900)); ok("il pennello la ricopre", not vicino(a.colore(150, 900), QColor(R.leggi(f)[0].pixelColor(150, 900)), 20)); a.foto("14-maschera")
    im = g.result(); st = json.dumps(g.livelli, default=str); a.chiudi(); b = App(f); ok("riaperta: livelli e pennellate uguali", b.g.resumed and uguali(b.g.result(), im), (b.g.resumed, len(b.g.livelli))); b.chiudi()


@parte
def progetto():
    f = paesaggio(1800, 1200, H + "/g.jpg"); a = App(f); g = a.g; a.clicca("Componi"); a.w.setProperty("raggio", 30); a.tasto(K.Key_D); a.tira((300, 200), (900, 400)); g.maschera(); g.scegli(1); g.regola("luce", 30, False); g.scrivi(-1, {"t": "Prova", "c": "#ffffff", "px": 90, "x": 900, "y": 300}); im = g.result(); a.tasto(K.Key_S, CT | SH); a.attendi(); q = H + "/g.ritocca"; ok("progetto salvato", os.path.exists(q) and g.progetto and not g.dirty); ok("continua a disegnare uguale", g.result() == im); a.tasto(K.Key_F); a.tira((900, 900), (1200, 1000)); a.tasto(K.Key_S, CT); a.attendi(); im = g.result(); n = len(g.livelli); a.chiudi()
    os.rename(f, H + "/altrove.jpg"); b = App(q); ok("riaperto senza la foto di partenza: uguale", b.g.aperta and not b.g.resumed and uguali(b.g.result(), im) and len(b.g.livelli) == n, (b.g.errore, len(b.g.livelli), n)); b.tasto(K.Key_F); b.tira((300, 900), (600, 1000)); im = b.g.result(); b.chiudi(); b = App(q); ok("il lavoro non salvato nel progetto si ritrova", b.g.resumed and uguali(b.g.result(), im)); b.tasto(K.Key_S, CT); b.attendi(); ok("e si salva", not b.g.dirty); b.chiudi()
    # file cattivi
    import zipfile
    def cattivo(n, **k):
        p = f"{H}/{n}.ritocca"
        with zipfile.ZipFile(q) as z, zipfile.ZipFile(p, "w") as o:
            for i in z.namelist(): d = z.read(i); o.writestr(i, k[i.split(".")[0]](d) if i.split(".")[0] in k else d)
        c = fo.Foglio(); r = c.open(p); c.finisci(); return r, c
    def muta(fn):
        def g(d): j = json.loads(d); fn(j); return json.dumps(j)
        return g
    ok("zip rotto", (open(H + "/x.ritocca", "wb").write(b"PK\3\4 niente"), fo.Foglio().open(H + "/x.ritocca"))[1] is False); ok("json rotto", cattivo("a", stato=lambda d: b"{")[0] is False); ok("tela smisurata", cattivo("b", stato=muta(lambda j: j["stato"].update(W=10**9)))[0] is False); ok("numeri assurdi", cattivo("c", stato=muta(lambda j: j["stato"]["livelli"][0].update(m=[1e999] * 6)))[0] is False); ok("nomi di file che scappano", cattivo("d", stato=muta(lambda j: j["pezze"].update(p7={"da": "../../foto.png", "o": [0, 0], "f": "c", "toppe": []})))[0] is False); ok("livello di tipo sconosciuto: si salta", cattivo("e", stato=muta(lambda j: j["stato"]["livelli"].append({"tipo": "boh"})))[0] is True)


@parte
def file():
    f = paesaggio(900, 600, H + "/e.png"); a = App(f); g = a.g; g.add({"k": "riquadro", "c": "#ff0000", "w": 6, "pts": [[100, 100], [300, 300]]}); a.tasto(K.Key_E, CT); a.foto("15-esporta"); a.clicca("WebP"); a.clicca("Esporta"); a.attendi(); q = H + "/e ritoccata.webp"; ok("WebP", os.path.exists(q) and open(q, "rb").read(12)[8:] == b"WEBP"); z, _ = R.leggi(q); ok("e si rilegge", z is not None and z.width() == 900 and vicino(z.pixelColor(200, 100), QColor("red"), 25), z and z.pixelColor(200, 100).name())
    g.esportaCome("jpg", 90, 450); a.attendi(); ok("JPG a metà misura", QImage(H + "/e ritoccata.jpg").width() == 450); g.esportaCome("jpg", 20, 0); a.attendi(); ok("qualità bassa, file più piccolo e nome libero", os.path.getsize(H + "/e ritoccata 2.jpg") < 60000); g.esportaCome("png", 90, 0); a.attendi(); ok("PNG", QImage(H + "/e ritoccata.png").width() == 900); a.chiudi()
    i = QImage(300, 200, QImage.Format.Format_ARGB32); i.fill(0); i.save(H + "/t.png"); t = fo.Foglio(); t.open(H + "/t.png"); t.add({"k": "riquadro", "c": "#ff0000", "w": 6, "pts": [[100, 50], [200, 150]]}); ok("la trasparenza resta nel PNG", QImage(t.save()).pixelColor(5, 5).alpha() == 0); t.finisci()
    b = fo.BOZZE; os.makedirs(b, exist_ok=True); v = fo.Foglio(); v._path = f; open(v._draft() + ".json", "w").write(json.dumps({"foto": v._id(), "segni": [{"k": "freccia", "c": "#ff0000", "w": 5, "pts": [[1, 1], [90, 90]], "t": ""}, {"k": "ritaglia", "c": "#ff0000", "w": 5, "pts": [[10, 10], [500, 400]]}]})); import shutil; shutil.rmtree(v._draft(), True); v = fo.Foglio(); ok("le bozze della versione di prima si riaprono", v.open(f) and v.resumed and v.imgWidth == 490 and len(v._marks) == 2, (v.resumed, v.imgWidth)); v.undo(); ok("e si annullano", v.imgWidth == 900); v.finisci()
    open(H + "/no.jpg", "w").write("non sono una foto"); a = App(H + "/no.jpg"); ok("un file che non è una foto: lo dice", a.w.property("bad") and not a.g.occupato); a.foto("16-non-si-apre"); a.chiudi(); a = App(); ok("senza file: chiede quale", a.w.property("bad")); a.tasto(K.Key_F); a.tasto(K.Key_Z, CT); a.tasto(K.Key_Delete); a.chiudi()


@parte
def tempi():
    f = paesaggio(6000, 4000, H + "/grande.jpg"); g = fo.Foglio(); g.setWidth(1400); g.setHeight(900); T = {}
    def t(n, fn): x = time.perf_counter(); fn(); T[n] = round((time.perf_counter() - x) * 1000); print(f"    {n:44}{T[n]:6} ms", flush=True)
    t("aprire 24 megapixel", lambda: g.open(f)); t("prima vista", g._disegna); [g.regola(k, v, False) for k, v in (("luce", 20), ("contrasto", 20), ("ombre", 40), ("alteluci", -30), ("saturazione", 20))]; g.regola("luce", 21, True); g._mosso = False; g._disegna(); g.regola("luce", 22, True); g._mosso = False; t("un movimento del cursore (5 regolazioni)", g._disegna); g.regola("nitidezza", 40, False); g.regola("luce", 23, True); g._mosso = False; g._disegna(); g.regola("luce", 24, True); g._mosso = False; t("lo stesso con la nitidezza", g._disegna); g.regola("luce", 24, False)
    ok("cursori fluidi (meno di 60 ms qui)", T["un movimento del cursore (5 regolazioni)"] < 60 and T["lo stesso con la nitidezza"] < 90, T); g.pennello("pennello", 1000, 1000, {"r": 80, "dur": .5, "op": 1, "c": "#ff0000"}); x = time.perf_counter(); [g.passa([[1000 + i * 30, 1000 + i * 10]]) for i in range(100)]; d = (time.perf_counter() - x) * 10; print(f"    un movimento del pennello{d:26.1f} ms"); ok("pennello fluido", d < 25, d); t("fine del colpo", g.alza); t("selezione per colore", lambda: g.bacchetta(100, 100, 30, True, "nuova")); g.sel("niente"); t("foto intera con tutto", g.result); t("salvare in JPG", lambda: g._scrivi(g.result(), H + "/o.jpg", "jpg", 95)); g.finisci()


print("\nTUTTO BENE" if not male else f"\n{male} MALE"); sys.stdout.flush(); os._exit(1 if male else 0)
