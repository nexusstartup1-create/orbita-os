"""Leggio usato davvero: mouse e tasti veri sulla finestra, poi si riaprono i PDF con pdftotext, pdfinfo e qpdf.   python3 -B prove/prova-leggio.py [parte…]
Parti: leggi pagine segni moduli salva.   FOTO=cartella fa le foto, SCURO=1 con i colori scuri.   (serve PySide6, pikepdf, poppler, qpdf)"""
import importlib.util, json, os, re, subprocess, sys, tempfile, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen"); os.environ["QT_QUICK_BACKEND"] = "software"; H = tempfile.mkdtemp(); os.environ.update(HOME=H, XDG_RUNTIME_DIR=H + "/run"); os.makedirs(H + "/run"); os.makedirs(H + "/bin"); os.makedirs(H + "/.config/orbita"); os.environ["PATH"] = H + "/bin:" + os.environ["PATH"]
for n in ("orbita-stampa", "gio", "orbita-file"): open(f"{H}/bin/{n}", "w").write(f'#!/bin/sh\nprintf "%s\\n" "{n} $*" >> {H}/chiamate\n'); os.chmod(f"{H}/bin/{n}", 0o755)
open(H + "/.config/orbita/tema-app", "w").write("scuro" if os.environ.get("SCURO") else "chiaro")
Q = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(Q, "../config/includes.chroot/usr/lib/orbita/app"); D = H + "/Documenti"; J = lambda n: os.path.join(D, n); FOTO = os.environ.get("FOTO"); PARTI = sys.argv[1:]
subprocess.run([sys.executable, "-B", Q + "/pdf-finti.py", D], check=True, stdout=subprocess.DEVNULL)
def porta(n, f): s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m = porta("app", A + "/orbita-app.py"); M = porta("leggio", A + "/leggio.py")
from PySide6.QtCore import QPoint, QPointF, Qt, QUrl, qInstallMessageHandler
from PySide6.QtTest import QTest
app = m.QGuiApplication([]); male = 0; w = e = None; K = Qt.Key; CT, SH, AL, NO = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.NoModifier
guai = []; qInstallMessageHandler(lambda t, c, x: (guai.append(x), os.environ.get("PARLA") and print(x, flush=True)) if ".qml" in x and "propagate" not in x else None)
def ok(t, c, extra=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {str(extra)[:500]}"), flush=True)
def gira(s=.06):
    f = time.time() + s
    while time.time() < f: app.processEvents(); time.sleep(.004)
def aspetta(c, t=12):
    f = time.time() + t
    while time.time() < f:
        app.processEvents()
        if c(): return True
        time.sleep(.004)
    return False
def js(x): return x.toVariant() if hasattr(x, "toVariant") else x
def apri(*arg):
    global s, leg, e, w
    if w: w = None; e = None; gira(.05)
    s = m.Sys(list(arg)); leg = M.Leggio(); e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); e.addImageProvider("leggio", leg.disegni); c = e.rootContext(); c.setContextProperty("Sys", s); c.setContextProperty("Leg", leg); e.load(QUrl.fromLocalFile(A + "/Leggio.qml"))
    if not e.rootObjects(): print("\n".join(guai)); sys.exit(1)
    w = e.rootObjects()[0]; w.requestActivate(); QTest.qWaitForWindowExposed(w); gira(.1)
def pronto(): r = aspetta(lambda: leg.stato == "pronto" and leg.lavora == ""); gira(.15); return r
def intera(): (w.setProperty("adatta", "intera"), w.riadatta(), gira(.2))          # tutta la pagina in vista, per cliccarci dappertutto
def finisci():
    global e, w
    w.setProperty("chiudi", True); w.close(); leg.chiudi(); gira(.05); w = None; e = None; gira(.05)          # prima se ne va la finestra, poi quello che le stava dietro
def P(n): return js(w.property(n))
def k(key, mod=NO, n=1):
    for _ in range(n): QTest.keyClick(w, key, mod); app.processEvents()
def t(x):
    for c in x: QTest.keyClick(w, c); app.processEvents()
def clic(p, mod=NO, tasto=Qt.MouseButton.LeftButton): QTest.mouseMove(w, p); app.processEvents(); QTest.mouseClick(w, tasto, mod, p); gira(.05)
def doppio(p): clic(p); QTest.mouseDClick(w, Qt.MouseButton.LeftButton, NO, p); gira(.05)
def tira(a, z, passi=14):
    QTest.mouseMove(w, a); app.processEvents(); QTest.mousePress(w, Qt.MouseButton.LeftButton, NO, a); app.processEvents()
    for i in range(1, passi + 1): QTest.mouseMove(w, QPoint(a.x() + (z.x() - a.x()) * i // passi, a.y() + (z.y() - a.y()) * i // passi)); gira(.01)
    QTest.mouseRelease(w, Qt.MouseButton.LeftButton, NO, z); gira(.08)
def figli(o): return [o] + [y for x in o.childItems() for y in figli(x)]
def centro(o, x=None, y=None): p = o.mapToItem(w.contentItem(), QPointF(o.width() / 2 if x is None else x, o.height() / 2 if y is None else y)); return QPoint(round(p.x()), round(p.y()))
def tasto(nome):
    """il pulsante che un lettore di schermo chiamerebbe così"""
    v = [y for y in figli(w.contentItem()) if y.property("nome") == nome and y.metaObject().className().startswith("Tasto") and y.isVisible()]
    if not v: raise SystemExit(f"non trovo il pulsante «{nome}»")
    return v[-1]
def premi(nome): clic(centro(tasto(nome))); gira(.08)
def testi(x): return [y for y in figli(w.contentItem()) if y.property("text") == x and y.isVisible()]
def scelta(x): clic(centro(testi(x)[-1])); gira(.08)
def foglio(i): return js(w.foglio(i))
def sul(i, x, y): f = foglio(i); q = f.property("k"); return centro(f, x * q, y * q)
def parola(i, x):
    """dove sta una parola, letta con pdftotext"""
    p = leg.pag[i]; T = leg.testi[(p["s"], p["n"])]; j = next(j for j, v in enumerate(T.t) if v.startswith(x)); return T.r[j * 4], T.r[j * 4 + 1], T.r[j * 4 + 2], T.r[j * 4 + 3]
def sulla(i, x, q=.5): a, b, c, d = parola(i, x); return sul(i, a + c * q, b + d / 2)
def sh(*c): r = subprocess.run(c, capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
def testo(f, n=None): return sh("pdftotext", "-layout", *(["-f", str(n), "-l", str(n)] if n else []), f, "-")[1]
def sano(f): return sh("qpdf", "--check", f)[0] == 0
def foto(n): FOTO and (gira(.35), w.grabWindow().save(f"{FOTO}/{n}{'-scuro' if os.environ.get('SCURO') else ''}.png"))
def disegnata(i): return aspetta(lambda: foglio(i) and foglio(i).property("vista") == foglio(i).property("chiave") != "")
def vuoi(p): return not PARTI or p in PARTI

if vuoi("leggi"):
    t0 = time.time(); apri(J("lungo.pdf")); aspetta(lambda: leg.stato == "pronto"); t1 = time.time() - t0; disegnata(0); t2 = time.time() - t0; ok(f"500 pagine: aperto in {t1:.2f} s, prima pagina nitida in {t2:.2f} s", t2 < 3); gira(.4); foto("leggi")
    ok("con un indice lungo si vede subito l'indice", P("scheda") == "indice" and testi("Parte 1")); premi("Parte 5"); ok("clic sull'indice porta lì", P("qui") == 100, P("qui"))
    k(K.Key_End); ok("Fine: ultima pagina", P("qui") == 499, P("qui")); k(K.Key_Home); ok("Inizio", P("qui") == 0); k(K.Key_PageDown, n=3); ok("Pag giù scorre", P("qui") >= 1, P("qui")); disegnata(P("qui"))
    fl = [x for x in figli(w.contentItem()) if x.metaObject().className().startswith("QQuickFlickable") and x.property("contentHeight") > 100000][0]; peggio = 0; t0 = time.time()
    for i in range(150): a = time.time(); fl.setProperty("contentY", 1000 + i * 2600); app.processEvents(); peggio = max(peggio, time.time() - a)
    ok(f"scorre 390.000 punti di fila: passo peggiore {peggio * 1000:.0f} ms", peggio < .12); q = P("qui"); a = time.time(); ok(f"dopo la corsa la pagina {q + 1} è nitida in {(disegnata(q), time.time() - a)[1]:.2f} s", time.time() - a < 2)
    ok(f"disegni in memoria: {leg.disegni.peso / 1e6:.0f} MB su {M.MEMORIA / 1e6:.0f}", leg.disegni.peso <= M.MEMORIA)
    k(K.Key_Home); k(K.Key_F, CT); t("segnalibro numero 137"); a = time.time(); aspetta(lambda: len(P("trovati")) and not P("cercando")); ok(f"cerca in 500 pagine in {time.time() - a:.2f} s e ci va", len(P("trovati")) == 1 and P("qui") == 136, (len(P("trovati")), P("qui"))); disegnata(136); foto("cerca")
    k(K.Key_A, CT); t("PERCHE"); aspetta(lambda: len(P("trovati")) > 100 and not P("cercando")); n = len(P("trovati")); a0 = P("trovato"); k(K.Key_Return); ok(f"senza accenti e maiuscole: {n} risultati, Invio passa al prossimo", n > 1000 and P("trovato") == a0 + 1, (n, a0, P("trovato"))); k(K.Key_Escape); ok("Esc chiude la ricerca", not P("trovati") and not testi("PERCHE"))
    k(K.Key_Home); gira(.3); aspetta(lambda: leg.testi.get((0, 0))); a, b = sulla(0, "Segnalibro", .1), sulla(0, "relazione", .9); tira(a, b); s.copy(""); k(K.Key_C, CT); aspetta(lambda: s.paste()); ok("trascina e Ctrl+C: il testo", s.paste() == "Segnalibro numero 1 della relazione", repr(s.paste())); foto("selezione"); doppio(sulla(0, "Segnalibro")); s.copy(""); k(K.Key_C, CT); aspetta(lambda: s.paste()); ok("doppio clic: una parola", s.paste() == "Segnalibro", repr(s.paste())); k(K.Key_Escape)
    clic(sul(0, 100, 45)); gira(.1); ok("collegamento interno: pagina 10", P("qui") == 9, P("qui")); k(K.Key_Left, AL); ok("Alt+sinistra torna", P("qui") == 0); clic(sul(0, 100, 107)); gira(.1); ok("collegamento esterno: prima mostra l'indirizzo", bool(testi("https://example.org/regolamento")) and not os.path.exists(H + "/chiamate")); foto("collegamento"); scelta("Apri"); aspetta(lambda: os.path.exists(H + "/chiamate"), 3); ok("e solo dopo il sì lo apre", open(H + "/chiamate").read() == "gio open https://example.org/regolamento\n")
    clic(sul(0, 100, 141)); ok("il collegamento che lancia un programma non fa niente", open(H + "/chiamate").read().count("\n") == 1 and not testi("Apri"))
    z = P("zoom"); k(K.Key_Plus, CT, 3); ok("Ctrl+più ingrandisce", P("zoom") > z * 1.6); w.ingrandisci(5.5, 300, 300); gira(.2); ok("a 550% si disegna nitido solo quello che si vede", aspetta(lambda: P("lente") and leg.disegni.ce(P("lente")["k"])), P("lente")); foto("grande"); k(K.Key_0, CT); ok("Ctrl+0 torna largo", P("adatta") == "largo")
    w.vai(222, 0); gira(.2); w.piena(True); gira(.3); disegnata(P("qui")); ok("schermo intero sulla stessa pagina", P("pieno") and P("qui") == 222, P("qui")); foto("intero"); k(K.Key_Right); ok("freccia: pagina dopo", P("qui") == 223); k(K.Key_Escape); gira(.3); ok("Esc esce", not P("pieno")); q = P("qui"); w.close(); gira(.1); leg.chiudi()
    apri(J("lungo.pdf")); pronto(); ok("riaprendo si torna dov'eri", P("qui") == q, (P("qui"), q)); finisci()
    for n in ("rumore.pdf", "finto.pdf", "vuoto.pdf", "niente.pdf"): apri(J(n)); aspetta(lambda: leg.stato == "rotto", 5); ok(f"{n}: spiegato ({leg.perche})", leg.stato == "rotto" and leg.perche); foto("rotto") if n == "finto.pdf" else 0; finisci()
    apri(J("enorme.pdf")); pronto(); gira(1); ok("misure assurde: la finestra resta in piedi", len(P("pagine")) == 3); finisci()
    apri(J("protetto.pdf")); aspetta(lambda: leg.stato == "password"); t("sbagliata"); k(K.Key_Return); aspetta(lambda: leg.perche != "", 5); ok("password sbagliata: lo dice", leg.perche == "Non è questa: riprova."); foto("password"); t("padrone-1"); k(K.Key_Return); ok("password giusta", pronto()); ok("niente password né testo in chiaro nella cartella di casa", not sh("grep", "-rl", "padrone-1", H + "/.local")[1].strip() and not [f for d, _, ff in os.walk(H + "/.local") for f in ff if f.endswith(".pdf")]); cart = leg.cart
    c = [open(f"/proc/{p}/cmdline").read() for p in os.listdir("/proc") if p.isdigit() and os.path.exists(f"/proc/{p}/cmdline")]; ok("né fra gli argomenti dei processi", not any("padrone-1" in x for x in c)); finisci(); ok("chiudendo, la copia in chiaro sparisce", not os.path.exists(cart))
    apri(); ok("senza file: i recenti", bool(testi("lungo.pdf"))); foto("vuoto"); premi("breve.pdf") if testi("breve.pdf") else premi("lungo.pdf"); ok("un clic riapre", pronto()); finisci()

if vuoi("pagine"):
    apri(J("breve.pdf")); pronto(); premi("Tutte le pagine"); gira(.5); foto("tavolo"); g = [x for x in figli(w.contentItem()) if x.metaObject().className().startswith("QQuickGridView")][0]
    def cella(i): return [x for x in figli(g) if x.property("chiave") and x.property("index") == i][0]
    def ordine(): return [p["n"] for p in leg.pag]
    c = cella(3); tira(centro(c), centro(cella(1), 12), 20); ok("trascina la quarta prima della seconda", ordine() == [0, 3, 1, 2], ordine()); k(K.Key_Z, CT); ok("annulla", ordine() == [0, 1, 2, 3], ordine()); k(K.Key_Z, CT | SH); ok("ripeti", ordine() == [0, 3, 1, 2])
    clic(centro(cella(0))); clic(centro(cella(1)), CT); k(K.Key_Right, AL); ok("Ctrl+clic e Alt+freccia: due insieme", ordine() == [1, 0, 3, 2], ordine()); premi("Ruota a destra"); ok("ruota le scelte", [p["g"] for p in leg.pag] == [0, 90, 90, 0]); foto("tavolo-girate"); clic(centro(cella(3))); k(K.Key_Delete); ok("Canc toglie", ordine() == [1, 0, 3], ordine()); k(K.Key_A, CT); k(K.Key_Delete); ok("non si può restare senza pagine", len(leg.pag) == 3)
    clic(centro(cella(0))); leg.aggiungi([J("foto.jpg"), J("modulo.pdf"), J("protetto.pdf")], 1); aspetta(lambda: leg.lavora == ""); gira(.5); ok("aggiunge foto e PDF dove si vuole", [(p["s"], p["n"]) for p in leg.pag] == [(0, 1), (1, 0), (2, 0), (2, 1), (0, 0), (0, 3)], [(p["s"], p["n"]) for p in leg.pag]); ok("quello protetto lo spiega", any("protetto" in str(x.property("text")) for x in figli(w.contentItem()) if x.isVisible())); foto("aggiunte"); scelta("Va bene")
    clic(centro(cella(1))); clic(centro(cella(2)), CT); premi("Estrai in un nuovo PDF"); aspetta(lambda: leg.lavora == ""); f = J("breve – pagine 2-3.pdf"); ok("estrae due pagine", os.path.exists(f) and sano(f) and "Domanda di iscrizione" in testo(f) and "STIPENDIO" not in testo(f), os.listdir(D)); gira(.1); scelta("Annulla")
    premi("Dividi in più file"); premi("Più"); foto("dividi"); scelta("Dividi"); aspetta(lambda: leg.lavora == ""); d = J("breve – diviso"); ok("divide ogni due pagine", os.path.isdir(d) and len(os.listdir(d)) == 3 and all(sano(f"{d}/{x}") for x in os.listdir(d)), os.path.isdir(d) and os.listdir(d)); gira(.1); scelta("Annulla")
    leg.bozza(); st = [(p["s"], p["n"], p["g"]) for p in leg.pag]; w.setProperty("chiudi", True); w.close(); leg.chiudi(); apri(J("breve.pdf")); pronto(); ok("chiuso senza salvare: riaprendo le modifiche ci sono, con le pagine aggiunte", [(p["s"], p["n"], p["g"]) for p in leg.pag] == st and leg.sporco, leg.pag[:2]); gira(.3); foto("ritrovata"); ok("il file non è stato toccato", testo(J("breve.pdf")).count("Capitolo") == 4)
    k(K.Key_S, CT); gira(.1); foto("salva"); f = J("breve – modificato.pdf"); premi("Salva una copia"); aspetta(lambda: os.path.exists(f)); pronto(); ok("salva una copia con dentro tutto", sano(f) and "Pages:           6" in sh("pdfinfo", f)[1] and leg.percorso == f and not leg.sporco, sh("pdfinfo", f)); ok("niente bozza, niente avanzi", not os.path.exists(os.path.join(leg.cart, "bozza.json")) and not [x for x in os.listdir(D) if x.startswith(".")]); finisci()

if vuoi("segni"):
    apri(J("breve.pdf")); pronto(); aspetta(lambda: leg.testi.get((0, 0))); intera(); disegnata(0)
    k("e"); tira(sulla(0, "Segnalibro", .1), sulla(0, "relazione", .9)); ok("evidenzia seguendo le parole", [x["k"] for x in leg.segni(0)] == ["evidenzia"] and len(leg.segni(0)[0]["rr"]) == 1, leg.segni(0)); a, b = sul(0, 200, 380), sul(0, 330, 420); k("f"); tira(a, b); k("p"); tira(sul(0, 420, 300), sul(0, 520, 340)); k("t"); clic(sul(0, 300, 640)); t("Controllare questa parte"); k(K.Key_Return); ok("freccia, penna, testo", [x["k"] for x in leg.segni(0)] == ["evidenzia", "freccia", "penna", "testo"], leg.segni(0)); ok("dopo il testo si torna alla freccia normale", P("attrezzo") == "mano")
    k("n"); clic(sul(0, 440, 160)); gira(.1); t("Chiedere a Luca"); foto("nota"); premi("Fatto"); k("u"); tira(sulla(0, "Codice", .1), sulla(0, "fiscale", .9)); ok("nota e sottolinea", [x["k"] for x in leg.segni(0)][-2:] == ["nota", "sottolinea"], leg.segni(0)); k("v"); disegnata(0); foto("segni")
    q = leg.segni(0)[3]; tira(sul(0, q["x"] + 20, q["y"] + 8), sul(0, q["x"] - 60, q["y"] + 68)); r = leg.segni(0)[3]; ok("si sposta trascinando", abs(r["x"] - q["x"] + 80) < 2 and abs(r["y"] - q["y"] - 60) < 2, (q, r)); doppio(sul(0, r["x"] + 20, r["y"] + 8)); k(K.Key_End); t(" oggi"); k(K.Key_Return); ok("doppio clic: si riscrive", leg.segni(0)[3]["t"] == "Controllare questa parte oggi", leg.segni(0)[3]); clic(sul(0, 265, 400)); k(K.Key_Delete); ok("clic sulla freccia e Canc", "freccia" not in [x["k"] for x in leg.segni(0)], leg.segni(0)); k(K.Key_Z, CT); ok("e torna", "freccia" in [x["k"] for x in leg.segni(0)])
    k("g"); gira(.1); c = [x for x in figli(w.contentItem()) if x.width() > 300 and abs(x.height() - 170) < 1 and x.isVisible()][0]; [tira(centro(c, 60 + i * 60, 110 - i % 2 * 60), centro(c, 110 + i * 60, 50 + i % 2 * 70), 6) for i in range(4)]; ok("nella firma c'è scritto che non è una firma digitale", bool(testi("È solo l'immagine della tua firma: non è una firma digitale con valore legale."))); foto("firma"); premi("Usa questa"); clic(sul(0, 380, 700)); ok("la firma sta sulla pagina", leg.segni(0)[-1]["k"] == "firma", leg.segni(0)[-1]); n = leg.firmaDaFoto(J("alta.png")); ok("anche da una foto", n.endswith(".png"))
    premi("Note e segni"); gira(.2); foto("elenco"); ok("l'elenco dei segni", len(testi("Chiedere a Luca")) >= 1)
    leg.gira([1], 90); gira(.2); w.vai(1, 0); gira(.3); disegnata(1); k("t"); clic(centro(foglio(1), 200, 200)); t("dritto"); k(K.Key_Return); k("v"); gira(.2); foto("girata"); ok("su una pagina girata si scrive dritto", leg.segni(1)[0]["g"] == 270, leg.segni(1))
    k(K.Key_S, CT); gira(.1); f = J("breve – modificato.pdf"); premi("Salva una copia"); aspetta(lambda: os.path.exists(f)); pronto(); import pikepdf
    with pikepdf.open(f) as z: v = [str(x.Subtype) for x in z.pages[0].Annots]; ok("nel file sono annotazioni vere", v == ["/Highlight", "/Line", "/Ink", "/FreeText", "/Text", "/Underline", "/Stamp"], v)
    ok("file sano e testo leggibile", sano(f) and "Controllare questa parte oggi" in testo(f) and "dritto" in testo(f, 2), sh("qpdf", "--check", f)); ok("riaperti, si possono ancora spostare", len(leg.segni(0)) == 7); FOTO and sh("pdftoppm", "-r", "80", "-png", "-f", "1", "-l", "2", f, FOTO + "/poppler-segni"); finisci()

if vuoi("moduli"):
    apri(J("modulo.pdf")); pronto(); intera(); disegnata(0); gira(.2); foto("modulo"); X = lambda n: next(tuple(c["r"]) for c in leg.campi(0) if c["nome"] == n); C = lambda n: sul(0, X(n)[0] + X(n)[2] / 2, X(n)[1] + X(n)[3] / 2)
    clic(C("nome")); t("Lucia Bianchi"); k(K.Key_Tab); t("Prima riga"); k(K.Key_Return); t("seconda"); k(K.Key_Tab); k(K.Key_Space); gira(.1); ok("si compila con la tastiera: Tab passa al prossimo, Spazio spunta", leg.mod == {"0|nome": "Lucia Bianchi", "0|note": "Prima riga\nseconda", "0|accetto": "Si"}, leg.mod)
    clic(C("corso")); gira(.1); scelta("Scherma"); r = [c for c in leg.campi(0) if c["nome"] == "turno"][1]["r"]; clic(sul(0, r[0] + 7, r[1] + 7)); ok("elenco e scelta singola", leg.mod.get("0|corso") == "s" and leg.mod.get("0|turno") == "P", leg.mod); clic(C("firma")); gira(.1); c = [x for x in figli(w.contentItem()) if x.width() > 300 and abs(x.height() - 170) < 1 and x.isVisible()][0]; tira(centro(c, 60, 110), centro(c, 260, 60)); premi("Usa questa"); gira(.2); ok("«Firma qui» mette la firma nel suo posto", leg.segni(0) and leg.segni(0)[0]["k"] == "firma"); foto("modulo-pieno")
    n0 = leg.passo; k(K.Key_Z, CT); ok("annulla vale anche nei campi", not leg.segni(0)); k(K.Key_Z, CT | SH); k(K.Key_P, CT); aspetta(lambda: leg.lavora == ""); aspetta(lambda: os.path.exists(H + "/chiamate") and "orbita-stampa" in open(H + "/chiamate").read(), 3); c = open(H + "/chiamate").read().splitlines()[-1] if os.path.exists(H + "/chiamate") else ""; ok("stampa quello che si vede, senza salvarlo", c.startswith("orbita-stampa " + H + "/run/orbita-stampa/") and "Lucia Bianchi" in testo(c[14:]) and "Lucia" not in testo(J("modulo.pdf")), c)
    k(K.Key_S, CT); gira(.1); premi("Sostituisci l'originale"); aspetta(lambda: "Lucia" in testo(J("modulo.pdf")), 10); pronto(); ok("sostituisce l'originale solo scegliendolo", sano(J("modulo.pdf")) and "Lucia Bianchi" in testo(J("modulo.pdf")) and "Scherma" in testo(J("modulo.pdf"))); finisci()

if vuoi("salva"):
    apri(J("breve.pdf")); pronto(); aspetta(lambda: leg.testi.get((0, 0))); intera(); disegnata(0); k("x"); a, b = sulla(0, "RSSMRA80A01H501U", .02), sulla(0, "Rossi", .98); tira(a, b); gira(.1); ok("copre le parole", leg.segni(0) and leg.segni(0)[0]["k"] == "nascondi", leg.segni(0)); foto("nascondi"); k("v")
    k(K.Key_F, CT); t("telefono"); aspetta(lambda: P("trovati") and not P("cercando")); n = len(leg.segni(0)); premi("Altro"); gira(.1); foto("altro"); scelta("Nascondi tutti i risultati"); ok("copre anche tutti i risultati di una ricerca", len(leg.segni(0)) == n + 1, leg.segni(0)); k(K.Key_Escape)
    k(K.Key_S, CT); gira(.1); foto("salva-nascosto"); f = J("breve – oscurato.pdf"); premi("Salva una copia"); aspetta(lambda: os.path.exists(f)); pronto(); g = H + "/crudo.pdf"; sh("qpdf", "--qdf", "--object-streams=disable", "--stream-data=uncompress", f, g); c = open(g, "rb").read(); ok("nel file non c'è più, nemmeno scompattandolo", sano(f) and testo(f, 1).strip() == "" and b"RSSMRA80A01H501U" not in c and b"Rossi" not in c and b"telefono" not in c, testo(f, 1)); disegnata(0); foto("oscurato"); ok("e la copia aperta adesso è quella", leg.percorso == f and not leg.segni(0)); finisci()
    apri(J("pesante.pdf")); pronto(); premi("Altro"); gira(.1); scelta("Riduci il peso…"); gira(.1); foto("peso"); f = J("pesante – leggero.pdf"); a = os.path.getsize(J("pesante.pdf")); premi("Più che puoi"); aspetta(lambda: os.path.exists(f)); pronto(); ok(f"riduce il peso: {a // 1000} → {os.path.getsize(f) // 1000} kB", os.path.getsize(f) < a * .7 and sano(f))
    premi("Altro"); gira(.1); scelta("Metti una password…"); gira(.1); t("sole-mare-9"); k(K.Key_Return); t("sole-mare-9"); foto("chiave"); k(K.Key_Return); f = J("pesante – leggero – protetto.pdf"); aspetta(lambda: os.path.exists(f)); pronto(); ok("mette la password e resta aperto", sh("pdfinfo", f)[0] != 0 and leg.percorso == f and leg.dati["cifrato"]); premi("Altro"); gira(.1); scelta("Togli la password…"); gira(.1); premi("Salva una copia"); f = J("pesante – leggero – protetto – senza password.pdf"); aspetta(lambda: os.path.exists(f)); pronto(); ok("e la toglie", sh("pdfinfo", f)[0] == 0 and not leg.dati["cifrato"]); finisci()
    apri(J("breve.pdf")); pronto(); leg.gira([0], 90); w.close(); gira(.15); ok("chiudendo con modifiche chiede", w.isVisible() and bool(testi("Ci sono modifiche non salvate"))); foto("chiudi"); premi("Finisco dopo"); gira(.1); ok("«Finisco dopo» chiude e tiene la bozza", not w.isVisible()); leg.chiudi(); apri(J("breve.pdf")); pronto(); ok("e riaprendo c'è", leg.pag[0]["g"] == 90); w.close(); gira(.1); premi("Butta le modifiche"); leg.chiudi(); apri(J("breve.pdf")); pronto(); ok("«Butta» le butta", leg.pag[0]["g"] == 0 and not leg.sporco)
    w.setWidth(640); w.setHeight(440); gira(.5); foto("piccola"); w.setWidth(1366); w.setHeight(700); gira(.5); disegnata(0); foto("1366"); finisci()
    apri(J("bloccato.pdf")); pronto(); k("e"); ok("bloccato: gli attrezzi non ci sono", P("attrezzo") == "mano" and not leg.info["modifica"]); foto("bloccato"); finisci()

g = [x for x in dict.fromkeys(guai)]; ok("nessun avviso dal QML", not g, "\n".join(g[:8])); print("\nTUTTO BENE" if not male else f"\n{male} COSE NON VANNO", flush=True); os._exit(bool(male))
