"""Impagina usata davvero: mouse e tasti veri sulla finestra, poi si guardano il documento, il file e il PDF.
python3 -B prove/prova-impagina.py [CARTELLA delle foto] [mani|testo|file|fuori|foto]   (serve PySide6, i caratteri di Orbita installati e poppler; senza nomi le fa tutte)"""
import glob, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["QT_QUICK_BACKEND"] = "software"; H = tempfile.mkdtemp(); os.environ["HOME"] = H; os.environ["XDG_RUNTIME_DIR"] = H; os.makedirs(H + "/bin"); os.environ["PATH"] = H + "/bin:" + os.environ["PATH"]
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app"); A = os.path.realpath("/usr/lib/orbita/app" if os.path.exists("/usr/lib/orbita/app/Impagina.qml") else A); sys.path.insert(0, A)
def porta(n, f): s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m = porta("app", A + "/orbita-app.py"); I = porta("impagina", A + "/impagina.py"); M, C = I.M, I.C
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QColor, QImage, QKeyEvent, QMouseEvent
from PySide6.QtTest import QTest
app = m.QGuiApplication([]); male = bene = 0; K = Qt.Key; CT, SH, AL, NO = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.NoModifier; SX, DX = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton
FOTO = next((a for a in sys.argv[1:] if "/" in a), ""); PARTI = [a for a in sys.argv[1:] if "/" not in a] or ["mani", "testo", "file", "fuori", "foto"]; FOTO and os.makedirs(FOTO, exist_ok=True)
def ok(t, c, extra=""):
    global male, bene; male += not c; bene += bool(c); print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {extra}"), flush=True)
def gira(s=.05):
    f = time.time() + s
    while time.time() < f: app.processEvents(); time.sleep(.004)
def finche(f, s=15):
    e = time.time() + s
    while time.time() < e and not f(): app.processEvents(); time.sleep(.01)
    return f()
guai = []; TENUTI = []; qInstallMessageHandler(lambda t, c, x: (guai.append(x), print("   QML", x, flush=True)) if ".qml" in x and "propagate" not in x else None)
def apri(*arg):
    global s, imp, e, w, tela
    if "w" in globals(): w.setVisible(False); TENUTI.append((s, imp, e, w))      # la finestra di prima resta in memoria: buttarla farebbe solo rumore
    s = m.Sys(list(arg)); imp = I.Impagina(); imp.detti = []; imp.avviso.connect(imp.detti.append); e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); c = e.rootContext(); c.setContextProperty("Sys", s); c.setContextProperty("Imp", imp); e.load(QUrl.fromLocalFile(A + "/Impagina.qml"))
    if not e.rootObjects(): print("\n".join(guai)); sys.exit(1)
    w = e.rootObjects()[0]; w.setWidth(1366); w.setHeight(768); w.requestActivate(); QTest.qWaitForWindowExposed(w); gira(.3); tela = imp.tela
def figli(o): return [o] + [y for x in o.childItems() for y in figli(x)]
def vis(o):
    while o: 
        if not o.isVisible(): return False
        o = o.parentItem()
    return True
def cerca(x, k="text"): return [y for y in figli(w.contentItem()) if y.property(k) == x and vis(y)]
def punto(o, x=None, y=None): p = o.mapToItem(w.contentItem(), QPointF(o.width() / 2 if x is None else x, o.height() / 2 if y is None else y)); return QPoint(int(p.x()), int(p.y()))
def clic(p, tasto=SX, mod=NO): QTest.mouseMove(w, p); app.processEvents(); QTest.mouseClick(w, tasto, mod, p); gira(.03)
def su(x, n=-1, k="text"):
    gira(.06); L = cerca(x, k); assert L, f"non trovo «{x}»"; mostra(L[n]); clic(punto(L[n]))
def mostra(o):
    """fa scorrere il pannello finché la cosa si vede, come farebbe la rotella"""
    f = o
    while f and not (f.metaObject().className().startswith("QQuickFlickable") and f.property("contentHeight") > f.height()): f = f.parentItem()
    if f:
        y = o.mapToItem(f, QPointF(0, 0)).y()
        if y < 0 or y + o.height() > f.height(): f.setProperty("contentY", max(0, min(f.property("contentHeight") - f.height(), f.property("contentY") + y - f.height() / 2))); gira(.05)
def att(tip): gira(.06); su(next(y.property("tip") for y in figli(w.contentItem()) if str(y.property("tip") or "").startswith(tip) and vis(y)), 0, "tip")
def P(x, y, i=None): a, b = tela.schermo(imp.pag if i is None else i, x, y); return punto(tela, a, b)
def tira(a, z, mod=NO, passi=8):
    QTest.mouseMove(w, a); app.processEvents(); QTest.mousePress(w, SX, mod, a); app.processEvents()
    for i in range(1, passi + 1): q = QPointF(a.x() + (z.x() - a.x()) * i // passi, a.y() + (z.y() - a.y()) * i // passi); app.sendEvent(w, QMouseEvent(QEvent.Type.MouseMove, q, w.mapToGlobal(q), Qt.MouseButton.NoButton, SX, mod)); app.processEvents()
    QTest.mouseRelease(w, SX, mod, z); gira(.03)
def k(key, mod=NO, n=1):
    for _ in range(n): QTest.keyClick(w, key, mod); app.processEvents()
def t(x):
    for c in x:
        for q in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease): app.sendEvent(w, QKeyEvent(q, K.Key_Return if c == "\n" else ord(c.upper()) if ord(c) < 65536 else 0, SH if c.isupper() else NO, "\r" if c == "\n" else c))
    app.processEvents()
def scelta(f=""):
    """la finestra per scegliere la foto si è aperta da sola: si sceglie f, o si chiude"""
    from PySide6.QtCore import QMetaObject, QObject
    D = [x for x in w.findChildren(QObject) if x.metaObject().indexOfProperty("nameFilters") >= 0 and x.property("visible")]; ok("si apre la scelta della foto", len(D) > 0, len(D)); [QMetaObject.invokeMethod(x, "close") for x in D]; gira(.05); w.requestActivate(); gira(.05); f and imp.foto(f)
def og(i=None): return imp.d["pagine"][imp.pag if i is None else i]["og"]
def st(o): return imp.d["storie"][o["st"]]
def foto(n): FOTO and w.grabWindow().save(f"{FOTO}/{n}.png")
def vicino(a, b, q=.6): return abs(a - b) <= q
def immagine(n, w_, h_, c="#D2452F"): im = QImage(w_, h_, QImage.Format.Format_RGB32); im.fill(QColor(c)); im.save(f"{H}/{n}"); return f"{H}/{n}"

def mani():
    apri(); ok("si apre sulla pagina iniziale, cinque modelli e nove misure", not imp.aperto and len(cerca("Biglietto da visita")) == 1 and len(cerca("Su misura")) == 1); foto("inizio")
    su("A4"); ok("A4: si apre la finestrella", bool(cerca("Crea"))); foto("nuova"); su("Crea"); ok("pagina bianca 210 × 297", imp.aperto and (imp.d["w"], imp.d["h"]) == (210, 297) and og() == [], imp.d and imp.d["w"])
    k(K.Key_R); tira(P(20, 20), P(80, 60)); o = og()[0]; ok("R e si tira: un rettangolo dove si è tirato", o["k"] == "rett" and vicino(o["x"], 20) and vicino(o["w"], 60) and vicino(o["h"], 40), o); ok("e si torna alla freccia", imp.att == "scegli")
    tira(P(50, 40), P(90, 100)); ok("si sposta", vicino(o["x"], 60) and vicino(o["y"], 80), (o["x"], o["y"])); k(K.Key_Z, CT); o = og()[0]; ok("Ctrl+Z", vicino(o["x"], 20)); k(K.Key_Z, CT | SH); o = og()[0]; ok("Ctrl+Maiusc+Z", vicino(o["x"], 60))
    tira(P(90, 100), P(47, 100)); o = og()[0]; ok("si aggancia al margine (15 mm)", abs(o["x"] - 15) < .01, o["x"])
    tira(P(o["x"] + o["w"], o["y"] + o["h"]), P(120, 160)); o = og()[0]; ok("dall'angolo cambia misura", vicino(o["w"], 105) and vicino(o["y"] + o["h"], 160), (o["w"], o["h"]))
    x = o["x"]; k(K.Key_Right, n=3); ok("frecce: un millimetro", vicino(o["x"], x + 3, .01), o["x"]); y = o["y"]; k(K.Key_Down, SH); ok("con Maiusc dieci", vicino(o["y"], y + 10, .01), o["y"]); k(K.Key_D, CT); ok("Ctrl+D duplica", len(og()) == 2); k(K.Key_Delete); ok("Canc", len(og()) == 1)
    k(K.Key_C); tira(P(130, 180), P(170, 200), SH); c = og()[-1]; ok("cerchio, Maiusc lo fa tondo", c["k"] == "cerchio" and vicino(c["w"], c["h"], .01), c)
    k(K.Key_S); clic(P(30, 200)); z = og()[-1]; ok("un clic solo: misura già buona", z["k"] == "stella" and z["w"] > 50, z)
    k(K.Key_Escape); clic(P(2, 290)); k(K.Key_A, CT); ok("Ctrl+A", len(imp.sel) == 3, imp.sel); att("Allinea a sinistra"); foto("allinea"); ok("allinea a sinistra", len({round(q["x"], 2) for q in og()}) == 1, [q["x"] for q in og()]); att("Stesso spazio in vert"); L = sorted(og(), key=lambda q: q["y"]); g = [b["y"] - a["y"] - a["h"] for a, b in zip(L, L[1:])]; ok("stesso spazio in verticale", vicino(*g, .02), g)
    clic(P(2, 290)); tira(P(3, 270), P(200, 3)); ok("tirando sul vuoto si sceglie tutto quello che si tocca", len(imp.sel) == 3, imp.sel); clic(P(2, 290)); ok("clic sul vuoto: niente scelto", imp.sel == [])
    r = og()[0]; clic(P(r["x"] + 5, r["y"] + 5)); chi = imp.sel[0]; k(K.Key_L, CT); y = imp.scelti()[0]["y"]; k(K.Key_Down); ok("Ctrl+L blocca: non si muove più", imp.scelti()[0]["y"] == y and imp.scelti()[0].get("bl")); k(K.Key_L, CT)
    k(K.Key_Up, CT | SH); ok("davanti a tutto", og()[-1]["id"] == chi); k(K.Key_Down, CT | SH); ok("dietro a tutto", og()[0]["id"] == chi)
    k(K.Key_C, CT); k(K.Key_V, CT); ok("copia e incolla", len(og()) == 4 and imp.sel != [chi]); k(K.Key_Z, CT)
    a, b = punto(tela, 200, 10), P(100, 140); tira(a, b); ok("dal righello esce una guida", len(imp.d["pagine"][0]["go"]) == 1 and vicino(imp.d["pagine"][0]["go"][0], 140, 1), imp.d["pagine"][0])
    tira(P(3, imp.d["pagine"][0]["go"][0]), punto(tela, 200, 5)); ok("riportata sul righello sparisce", imp.d["pagine"][0]["go"] == [], imp.d["pagine"][0])
    foto("mani"); clic(punto(next(y for y in cerca("Pagina") if y.property("icon") == "plus"))); ok("si aggiunge una pagina e ci si va", imp.quante == 2 and imp.pag == 1); k(K.Key_T); tira(P(20, 20), P(100, 60)); t("Due"); k(K.Key_Escape)
    lv = next(y for y in figli(w.contentItem()) if y.metaObject().className().startswith("QQuickListView") and y.property("tiro") is not None); q = sorted((y for y in figli(lv) if y.metaObject().className().startswith("Mini") and y.property("pag") >= 0), key=lambda y: y.property("pag"))
    ids = [p["id"] for p in imp.d["pagine"]]; tira(punto(q[1]), punto(q[0], y=10), passi=14); ok("si trascina la miniatura: cambia l'ordine", [p["id"] for p in imp.d["pagine"]] == ids[::-1], (ids, [p["id"] for p in imp.d["pagine"]])); k(K.Key_Z, CT)
    clic(punto(q[0]) if vis(q[0]) else P(5, 5)); QTest.mouseClick(w, DX, NO, punto(sorted((y for y in figli(lv) if y.metaObject().className().startswith("Mini") and y.property("pag") >= 0), key=lambda y: y.property("pag"))[0])); gira(.1); su("Duplica"); ok("tasto destro, Duplica: la pagina con tutto dentro", imp.quante == 3 and len(og(1)) == len(og(0)), imp.quante)
    imp.scegli([]); su("Metti il numero su ogni pagina"); ok("numeri di pagina sulla mastro", any("{n}" in x["t"] for x in imp.d["storie"].values()) and len(imp.d["mastro"]) >= 1, imp.d["mastro"])
    b1 = QImage(M.immagine(imp.d, imp.arch, 0, 800)); b2 = QImage(M.immagine(imp.d, imp.arch, 1, 800)); ok("e in stampa si vedono, diversi", b1.copy(0, 740, 565, 60) != b2.copy(0, 740, 565, 60))
    w.setWidth(900); w.setHeight(560); gira(.2); foto("piccola"); ok("anche in una finestra piccola la pagina ci sta", 0 < tela.k * 297 < tela.height(), tela.k); w.setWidth(1366); w.setHeight(768); gira(.1)
    P0 = P(100, 100); z0 = tela.k; a = tela.carta(imp.pag, *[float(v) for v in (300, 300)]); tela.ingrandisci(2.0, 300.0, 300.0); b = tela.carta(imp.pag, 300.0, 300.0); ok("si ingrandisce attorno al mouse", vicino(a[0], b[0], .01) and vicino(tela.k, z0 * 2, .01)); k(K.Key_0, CT); ok("Ctrl+0 rimette tutto dentro", vicino(tela.k, z0, .01), tela.k)
    imp.chiudi()

LUNGO = "La mattina presto il mercato si riempie di voci, cassette e biciclette appoggiate ai muri. Chi vende il pesce arriva per primo, chi vende i fiori se ne va per ultimo. "
def testo():
    apri(); imp.nuovo(148, 210, False, 1, [12, 12, 12, 12]); gira(.1); k(K.Key_T); tira(P(12, 12), P(136, 60)); o = og()[0]; ok("il riquadro di testo nasce pronto per scrivere", imp.edit == o["id"])
    t("Ciao mondo"); k(K.Key_Return); t("Seconda riga"); ok("si scrive, Invio fa un paragrafo", st(o)["t"] == "Ciao mondo\nSeconda riga" and len(st(o)["p"]) == 2, st(o)["t"])
    k(K.Key_Home); t("X"); ok("Inizio va a capo riga", st(o)["t"].split("\n")[1] == "XSeconda riga", st(o)["t"]); k(K.Key_Backspace); k(K.Key_Up); k(K.Key_End); t("!"); ok("Su e Fine seguono le righe disegnate", st(o)["t"].startswith("Ciao mondo!"), st(o)["t"])
    k(K.Key_Home); k(K.Key_End, SH); k(K.Key_B, CT); ok("Ctrl+B solo sul pezzo scelto", st(o)["r"] and st(o)["r"][0][:2] == [0, 11] and st(o)["r"][0][2].get("p") == 700, st(o)["r"]); t("Titolo"); ok("si scrive sopra la scelta", st(o)["t"].startswith("Titolo\n"), st(o)["t"]); k(K.Key_Z, CT, 2); ok("Ctrl+Z anche mentre si scrive", "Ciao" in st(imp.d["pagine"][0]["og"][0])["t"], st(og()[0])["t"])
    o = og()[0]; t("🙂è"); x = st(o)["t"]; ok("faccine e accenti", "è" in x and "\ud83d\ude42" in x, repr(x)); k(K.Key_Backspace, n=2); ok("si cancellano intere", "\ud83d" not in st(o)["t"] and "\ude42" not in st(o)["t"], repr(st(o)["t"]))
    k(K.Key_Escape); ok("Esc: si torna al riquadro", imp.edit == "" and imp.sel == [o["id"]]); imp.modifica(o["id"], 0, len(st(o)["t"])); imp.scritto(LUNGO * 6); gira(.05); k(K.Key_Escape); gira(.7); ok("il testo che non ci sta si sa", imp.info["avanza"] and any(g["k"] == "avanza" for g in imp.guai), imp.guai); foto("avanza")
    r = tela._porta(0, o, True).center(); clic(punto(tela, r.x(), r.y())); ok("clic sul quadratino rosso: testo in mano", imp.carico == o["id"]); tira(P(12, 80), P(70, 198)); ok("si tira un riquadro: il testo continua lì", len(st(o)["c"]) == 2 and len(og()) == 2, st(o)["c"]); gira(.05)
    F = imp.comp.storia(o["st"]); ok("righe in tutti e due", {x.q for x in F.righe} == {0, 1}); r = tela._porta(0, og()[1], True).center(); clic(punto(tela, r.x(), r.y())); tira(P(76, 80), P(136, 198)); ok("e poi in un terzo", len(st(o)["c"]) == 3, st(o)["c"]); F = imp.comp.storia(o["st"]); a = "".join(imp.d["storie"][o["st"]]["t"][x.da:x.da] for x in F.righe); ok("nessuna parola persa per strada", F.resto is None or F.resto > 700, F.resto); foto("collegati")
    imp.d["storie"][o["st"]]["t"]; imp.scegli([o["id"]]); imp.imposta("h", 20.0); n = [len(F.di(0)), len(imp.comp.storia(o["st"]).di(0))]; ok("si rimpicciolisce il primo: il testo scorre avanti", n[1] < n[0], n)
    imp.elimina(); ok("tolto un riquadro, il testo resta negli altri", len(st(og()[0])["c"]) == 2 and st(og()[0])["t"].startswith("La mattina"), st(og()[0])["c"])
    imp.scegli([og()[1]["id"]]); imp.modifica(og()[1]["id"]); imp.finisci(); v = imp.quante; imp.modifica(og()[0]["id"], 0, 0); imp.scritto(LUNGO * 40); imp.finisci(); imp.scegli([og()[1]["id"]]); imp.riempiPagine(); F = imp.comp.storia(og(0)[0]["st"]); ok("«Aggiungi le pagine che servono»", imp.quante > v and F.resto is None, (imp.quante, F.resto))
    # girare intorno, sillabe, capolettera, stili
    imp.nuovo(148, 210, False, 1, [12, 12, 12, 12]); gira(.1); k(K.Key_T); tira(P(12, 12), P(136, 198)); imp.scritto(LUNGO * 5); imp.finisci(); o = og()[0]; imp.scegli([o["id"]]); imp.testo("al", "g"); imp.testo("t", 13); a = len(imp.comp.storia(o["st"]).righe); k(K.Key_C); tira(P(50, 40), P(98, 88)); c = og()[-1]; ok("il cerchio sta sopra e il testo non lo sa", len(imp.comp.storia(o["st"]).righe) == a); imp.imposta("gira", 4); b = imp.comp.storia(o["st"]).righe; ok("«Il testo gli gira intorno»", len(b) > a + 4, (a, len(b)))
    U = M.U; dentro = [x for x in b if x.y / U + 12 < 84 and (x.y + x.h) / U + 12 > 44 and x.x / U + 12 < 74 < (x.x + x.w) / U + 12]; ok("nessuna riga passa sopra il cerchio", not dentro, [(x.x / U, x.y / U, x.w / U) for x in dentro]); foto("intorno")
    imp.scegli([o["id"]]); imp.testo("sil", True); F = imp.comp.storia(o["st"]); s1 = [x for x in F.righe if x.m]; ok("sillabe: parole spezzate a fine riga, il testo vero non cambia", s1 and "\u00ad" not in st(o)["t"], len(s1)); ok("sillabe giuste", [M.sillabe(x, "it") for x in ("mercato", "biciclette", "maestra")] == [[3], [2, 4], [3]])
    imp.testo("cap", 3); ok("capolettera di tre righe", any(x.cap for x in imp.comp.storia(o["st"]).righe))
    imp.stileNuovo("Articolo"); n = imp.d["stili"][-1]; ok("stile nuovo da questo testo", n["n"] == "Articolo" and n["t"] == 13 and st(o)["p"][0]["s"] == n["id"] and not st(o)["p"][0].get("o"), n); imp.testo("c", imp.colore("#C8321F")); imp.stileDaQui(n["id"]); ok("lo stile si aggiorna dal testo", imp.d["stili"][-1]["c"] == imp.d["colori"][-1]["id"] and imp.d["colori"][-1]["c"] == "#C8321F", imp.d["stili"][-1]); foto("stile")
    imp.nuovo(148, 210, False, 1, [12, 12, 12, 12]); k(K.Key_T); tira(P(12, 12), P(136, 60)); t("Pizza"); k(K.Key_Tab); t("8"); imp.testo("gu", True); r = imp.comp.storia(og()[0]["st"]).righe[0]; ok("Tab porta il prezzo a destra, con i puntini", r.gu and r.gu[1] - r.gu[0] > 2000, r.gu); imp.chiudi()

def file():
    apri(); f = immagine("mare.png", 1200, 800); imp.nuovo(100, 100, False, 1, [5, 5, 5, 5]); gira(.05); k(K.Key_F); tira(P(10, 10), P(60, 60)); scelta(f); o = og()[0]; ok("foto nel riquadro", o["k"] == "foto" and o["img"] and imp.info["pixel"] == "1200 × 800", imp.info); ok("punti per pollice", vicino(imp.info["dpi"], 406, 2), imp.info["dpi"]); os.remove(f)
    imp.imposta("ad", "dentro"); r, _ = M.posa(o, 1200, 800); ok("tutta dentro", vicino(r.width() / M.U, 50, .1)); imp.imposta("ad", "riempi"); clic(P(35, 35)); q = P(35, 35); QTest.mouseDClick(w, SX, NO, q); gira(.05); ok("doppio clic: si sposta dentro il riquadro", imp.taglio); tira(P(35, 35), P(45, 35)); ok("la foto scorre", o.get("px", 0) != 0 and o["x"] == 10 or og()[0].get("px"), o); k(K.Key_Escape); ok("Esc ed è finita", not imp.taglio)
    imp.rinomina("La mia prova"); imp.salva(); finche(lambda: imp._stato == "salvato"); p = imp.perc; ok("salvato con il suo nome", os.path.basename(p) == "La mia prova.impagina" and os.path.exists(p), p); z = zipfile.ZipFile(p); ok("dentro ci sono la foto e la miniatura", any(n.startswith("immagini/") for n in z.namelist()) and "anteprima.png" in z.namelist(), z.namelist())
    k(K.Key_R); tira(P(65, 65), P(90, 90)); ok("salva da sola", finche(lambda: imp._stato == "salvato", 9)); imp.chiudi(); gira(.1); ok("chiuso, niente avanzi", not glob.glob(I.LAVORI + "/*"), glob.glob(I.LAVORI + "/*"))
    apri(p); ok("si riapre uguale, con la foto", imp.aperto and len(og()) == 2 and imp.misura(og()[0]["img"]) == (1200, 800)); k(K.Key_C); tira(P(65, 10), P(90, 35)); imp.bozza(); d1 = json.dumps(imp.d["pagine"]); lav = imp.lav; copia = H + "/copia"; shutil.copytree(lav, copia)
    imp.d = None; imp.t_file.stop(); imp.t_bozza.stop(); open(lav + "/pid", "w").write("999999"); os.utime(p, (time.time() - 99,) * 2); apri(p); ok("dopo un blocco si riprende da dove si era", len(og()) == 3 and "ripreso" in " ".join(imp.detti), (len(og()), imp.detti)); imp.salva(); finche(lambda: imp._stato == "salvato"); su("Tutti i documenti", 0, "tip"); finche(lambda: cerca("La mia prova")); ok("nella pagina iniziale c'è fra i recenti", len(cerca("La mia prova")) == 1 and not imp.aperto); foto("recenti"); su("La mia prova"); ok("un clic la riapre", imp.aperto and len(og()) == 3); imp.chiudi()
    cattivi = {"vuoto": b"", "testo": b"ciao", "zip senza progetto": None, "json rotto": b"{{{", "numeri pazzi": json.dumps({"v": 1, "w": 1e99, "h": -4, "pagine": [{"og": [{"k": "rett", "x": "a", "w": float("inf")}, 7, {"k": "boh"}]}], "storie": 5}).encode(), "percorso cattivo": json.dumps({"v": 1, "w": 100, "h": 100, "pagine": [{"og": [{"id": "o1", "k": "foto", "x": 1, "y": 1, "w": 9, "h": 9, "img": "../../../etc/passwd"}]}]}).encode()}
    for n, b in cattivi.items():
        q = f"{H}/{n}.impagina"
        if n in ("vuoto", "testo"): open(q, "wb").write(b)
        else:
            with zipfile.ZipFile(q, "w") as z: z.writestr("altro" if b is None else "progetto.json", b or b"")
        try: r = imp.apri(q); ok(f"file cattivo ({n}): {'aperto ripulito' if r else 'rifiutato con garbo'}", not r and not imp.aperto or 0 < imp.d["w"] <= 2000 and all(o.get("img", "") == "" for o in og()), imp.d)
        except Exception as x: ok(f"file cattivo ({n})", False, repr(x))
        imp.chiudi()
    with zipfile.ZipFile(H + "/bomba.impagina", "w", zipfile.ZIP_DEFLATED) as z: z.writestr("progetto.json", b" " * 200_000_000)
    ok("un file gonfiato apposta non passa", imp.apri(H + "/bomba.impagina") is False)

def fuori():
    apri(); L = dict((x["id"], x) for x in imp.modelli); ok("i cinque modelli", list(L) == ["menu", "locandina", "volantino", "rivista", "biglietto"])
    for n in L:
        imp.modello(n); gira(.7); ok(f"modello «{n}»: niente da correggere, solo la foto è leggera" if imp.guai else f"modello «{n}»: niente da correggere", all(g["k"] == "sgranata" for g in imp.guai), imp.guai)
    imp.modello("rivista"); gira(.7); k(K.Key_E, CT); ok("Ctrl+E apre «Esporta»", bool(cerca("Per la tipografia"))); foto("esporta"); esiti = []; imp.fatto.connect(esiti.append); su("Esporta"); finche(lambda: esiti, 40); r = esiti[-1]; ok("PDF fatto, con com'è andata", r.get("file", "").endswith(".pdf") and not r.get("male"), r); gira(.1); foto("esportato"); f = r["file"]
    box = {a: [float(x) for x in b.split()] for a, b in re.findall(r"(\w+Box):\s+([-\d. ]+)", subprocess.run(["pdfinfo", "-box", f], capture_output=True, text=True).stdout)}; T_, B = box["TrimBox"], box["BleedBox"]; mm = 72 / 25.4; ok("rifilo esatto 210 × 297 (un centesimo di punto)", abs(T_[2] - T_[0] - 210 * mm) < .02 and abs(T_[3] - T_[1] - 297 * mm) < .02, T_); ok("abbondanza di 3 mm esatti", all(abs(abs(a - b) - 3 * mm) < .02 for a, b in zip(T_, B)), (T_, B))
    ft = subprocess.run(["pdffonts", f], capture_output=True, text=True).stdout.splitlines()[2:]; ok(f"{len(ft)} caratteri, tutti dentro", ft and all(re.search(r"\byes\s+(yes|no)\s+yes\b", x) for x in ft), ft)
    x = subprocess.run(["pdftotext", f, "-"], capture_output=True, text=True).stdout; ok("il testo del PDF è testo vero", "Elogio" in x and "scala" in x); ok("quattro pagine", "Pages:           4" in subprocess.run(["pdfinfo", f], capture_output=True, text=True).stdout)
    subprocess.run(["pdftoppm", "-r", "72", "-png", "-f", "2", "-l", "2", f, H + "/p"]); im = QImage(glob.glob(H + "/p*.png")[0]); s2 = M.immagine(imp.d, imp.arch, 1, im.height()); ok("la pagina due è a colori", QColor(im.pixel(im.width() // 2, 60)).blue() > 150)
    k(K.Key_Escape); gira(.05); ok("Esc chiude", not cerca("Per la tipografia")); n = len(esiti); imp.esporta("pdf", "2-3", False, False, 150); finche(lambda: len(esiti) > n, 40); q = subprocess.run(["pdfinfo", "-box", esiti[-1]["file"]], capture_output=True, text=True).stdout; ok("solo le pagine 2-3, senza segni", "Pages:           2" in q and esiti[-1]["file"] != f, q)
    m1 = [float(x) for x in re.search(r"MediaBox:\s+([-\d. ]+)", q)[1].split()]; ok("il foglio è grande quanto la pagina", abs(m1[2] - m1[0] - 210 * mm) < .02 and abs(m1[3] - m1[1] - 297 * mm) < .02, m1)
    n = len(esiti); imp.esporta("png", "", False, False, 96); finche(lambda: len(esiti) > n, 40); r = esiti[-1]; G = glob.glob(os.path.dirname(r.get("file", "/x/")) + "/**/*.png", recursive=True); ok("PNG: uno per pagina, 96 punti per pollice", not r.get("male") and any(QImage(g).width() in (793, 794) for g in G), (r, G)); n = len(esiti); imp.esporta("pdf", "9-12", False, False, 150); finche(lambda: len(esiti) > n, 5); ok("pagine che non ci sono: lo dice", esiti[n:] and esiti[-1].get("male") or imp.detti, esiti[n:])
    open(H + "/bin/orbita-stampa", "w").write('#!/bin/sh\necho "$@" > "$HOME/stampa"\n'); os.chmod(H + "/bin/orbita-stampa", 0o755); n = len(esiti); imp.esporta("stampa", "1", False, False, 150); finche(lambda: os.path.exists(H + "/stampa"), 20); gira(.2); x = open(H + "/stampa").read().strip() if os.path.exists(H + "/stampa") else ""; ok("la stampa di Orbita si apre con il PDF", x.endswith(".pdf") and os.path.exists(x), x)
    imp.nuovo(100, 100, False, 1, [5, 5, 5, 5]); k(K.Key_T); tira(P(10, 10), P(60, 30)); k(K.Key_Escape); k(K.Key_F); tira(P(10, 40), P(90, 95)); scelta(immagine("piccola.png", 200, 150)); k(K.Key_F); tira(P(70, 5), P(95, 30)); scelta(); k(K.Key_R); imp.scegli([]); tira(P(0, 32), P(100, 38)); gira(.8); c = {g["k"] for g in imp.guai}; ok("si accorge di: vuoto, foto sgranata, senza foto, bordo senza abbondanza", {"vuoto", "sgranata", "senzafoto", "bordo"} <= c, c); w.setProperty("x", 0); k(K.Key_E, CT); foto("guai"); su(next(g["testo"] for g in imp.guai if g["k"] == "senzafoto")); ok("un clic sull'avviso porta lì", len(imp.sel) == 1 and imp.scelti()[0]["k"] == "foto" and not imp.scelti()[0].get("img"), imp.sel); imp.chiudi()

def foto_(): 
    for scuro in (False, True):
        os.makedirs(H + "/.config/orbita", exist_ok=True); open(H + "/.config/orbita/tema-app", "w").write("scuro" if scuro else "chiaro"); apri(); n = "-scuro" if scuro else ""; gira(.6); foto("casa" + n); imp.modello("rivista"); imp.vai(1); gira(.8); imp.scegli([og()[-1]["id"]]); gira(.2); foto("rivista" + n); imp.modello("volantino"); gira(.6); imp.scegli([next(o["id"] for o in og() if o["k"] == "foto")]); gira(.2); foto("volantino" + n); imp.modello("menu"); gira(.6); foto("menu" + n); imp.chiudi()
for q in PARTI:
    print(q.upper(), flush=True)
    try: (foto_ if q == "foto" else globals()[q])()
    except Exception: import traceback; ok(q + " arriva in fondo", False, traceback.format_exc())
ok("nessun errore dal QML", not guai, len(guai)); print(f"{bene} bene, {male} male"); sys.stdout.flush(); os._exit(bool(male))
