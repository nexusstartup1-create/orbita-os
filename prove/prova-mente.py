"""Mente usata davvero: tasti e mouse veri sulla finestra, poi si guarda il file.   python3 -B prove/prova-mente.py   (serve PySide6)"""
import glob, importlib.util, json, os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["QT_QUICK_BACKEND"] = "software"; H = tempfile.mkdtemp(); os.environ["HOME"] = H; os.environ["XDG_RUNTIME_DIR"] = H; os.makedirs(H + "/bin"); os.environ["PATH"] = H + "/bin:" + os.environ["PATH"]
open(H + "/bin/gio", "w").write('#!/bin/sh\nshift 2\nmkdir -p "$HOME/cestino"\nmv "$@" "$HOME/cestino/"\n'); open(H + "/bin/orbita-astro", "w").write('#!/bin/sh\ncat > "$HOME/chiesto"\nprintf "%s" \'{"testo": "## Piano\\n\\n- uno\\n- due"}\'\n'); [os.chmod(f"{H}/bin/{n}", 0o755) for n in ("gio", "orbita-astro")]
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app"); A = "/usr/lib/orbita/app" if os.path.exists("/usr/lib/orbita/app/Mente.qml") else A
def porta(n, f): s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m = porta("app", A + "/orbita-app.py"); M = porta("mente", A + "/mente.py")
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QImage, QKeyEvent
from PySide6.QtTest import QTest
app = m.QGuiApplication([]); male = 0; K = Qt.Key; CT, SH, AL, NO = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.NoModifier
def ok(t, c, extra=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {extra}"), flush=True)
def gira(s=.06):
    f = time.time() + s
    while time.time() < f: app.processEvents(); time.sleep(.004)
def js(x): return x.toVariant() if hasattr(x, "toVariant") else x
guai = []; from PySide6.QtCore import qInstallMessageHandler
qInstallMessageHandler(lambda t, c, x: (guai.append(x), os.environ.get("PARLA") and print(x, flush=True)) if ".qml" in x and "propagate" not in x else None)
def apri(*arg):
    s = m.Sys(list(arg)); men = M.Mente(); men.sys = s; e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); c = e.rootContext(); c.setContextProperty("Sys", s); c.setContextProperty("Men", men); e.load(QUrl.fromLocalFile(A + "/Mente.qml"))
    if not e.rootObjects(): print("\n".join(guai)); sys.exit(1)
    w = e.rootObjects()[0]; w.requestActivate(); QTest.qWaitForWindowExposed(w); gira(.2); return s, men, e, w
D = H + "/Documenti/Mente"; s, men, e, w = apri()
def t(x):
    for c in x:
        for q in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease): app.sendEvent(w, QKeyEvent(q, ord(c.upper()), SH if c.isupper() else NO, c))
        app.processEvents()
def k(key, mod=NO, n=1):
    for _ in range(n): QTest.keyClick(w, key, mod); app.processEvents()
def bb(): return js(w.blocchi())
def b(): return [(x["t"], x["x"]) for x in bb()]
def P(n): return w.property(n)
def campo(i): return next(x for x in figli(w.el(i)) if x.metaObject().className().startswith("QQuickTextEdit"))
def punto(o, x=None, y=None): p = o.mapToItem(w.contentItem(), QPointF(o.width() / 2 if x is None else x, o.height() / 2 if y is None else y)); return QPoint(int(p.x()), int(p.y()))
def clic(p, tasto=Qt.MouseButton.LeftButton, mod=NO): QTest.mouseMove(w, p); app.processEvents(); QTest.mouseClick(w, tasto, mod, p); gira(.05)
def tira(a, z):
    QTest.mouseMove(w, a); app.processEvents(); QTest.mousePress(w, Qt.MouseButton.LeftButton, NO, a); app.processEvents()
    for i in range(1, 13): QTest.mouseMove(w, QPoint(a.x() + (z.x() - a.x()) * i // 12, a.y() + (z.y() - a.y()) * i // 12)); gira(.012)
    QTest.mouseRelease(w, Qt.MouseButton.LeftButton, NO, z); gira(.08)
def figli(o): return [o] + [y for x in o.childItems() for y in figli(x)]
def testi(o, x): return [y for y in figli(o) if y.property("text") == x and y.isVisible()]
def disco(titolo): return open(f"{D}/{titolo}.md", encoding="utf-8").read()
def salva(): w.salva(); gira(.05)
def pulita(x=""):
    w.nuova("", men.leggi(x) if x else [], "Prova", "", ""); gira(.05); return js(P("pag"))["titolo"]

ok("prima volta: tre pagine di benvenuto", sorted(os.listdir(D)) == ["Comincia da qui.md", "Idee.md", "Progetti.md"] and P("titoloVisto") == "Comincia da qui", os.listdir(D))
k(K.Key_N, CT); gira(); t("Viaggio"); k(K.Key_Return); t("Il volo"); k(K.Key_Return); t("- uno"); k(K.Key_Return); t("due"); k(K.Key_Return); k(K.Key_Return); t("fine")
ok("Ctrl+N, titolo, Invio, «- » fa l'elenco, Invio vuoto lo chiude", b() == [("testo", "Il volo"), ("punto", "uno"), ("punto", "due"), ("testo", "fine")], b())
gira(1.8); ok("salvata da sola, con il nome giusto", os.path.exists(D + "/Viaggio.md") and "- uno\n- due" in disco("Viaggio"), os.listdir(D))
k(K.Key_Home); k(K.Key_Backspace); ok("Backspace all'inizio unisce al blocco sopra", b()[-1] == ("punto", "duefine") and campo(2).property("cursorPosition") == 3, b())
k(K.Key_Return); ok("Invio in mezzo divide", b()[-2:] == [("punto", "due"), ("punto", "fine")], b()); k(K.Key_Tab); ok("Tab rientra", bb()[3]["liv"] == 1); k(K.Key_Tab); ok("non più di un gradino", bb()[3]["liv"] == 1); k(K.Key_Backtab); ok("Maiusc+Tab torna", bb()[3]["liv"] == 0)
k(K.Key_Backspace); ok("Backspace: da punto a testo", b()[3] == ("testo", "fine"), b())
for x, y in (("# ", "h1"), ("## ", "h2"), ("### ", "h3"), ("1. ", "numero"), ("[] ", "fare"), ("> ", "cita"), (">> ", "piega"), ("!! ", "avviso"), ("```", "codice")):
    pulita(); t(x + "ab"); ok(f"«{x.strip()}» → {y}", b() == [(y, "ab")], b())
pulita(); t("---"); ok("«---» → linea, e si scrive sotto", [x[0] for x in b()] == ["riga", "testo"] and P("fuoco") == 1, b()); k(K.Key_Backspace); ok("Backspace toglie la linea", b() == [("testo", "")], b())
pulita(); t("/tab"); gira(); k(K.Key_Return); gira(); ok("«/tab» Invio → tabella", b()[0][0] == "tabella", b()); t("Nome"); k(K.Key_Tab); t("Voto"); k(K.Key_Tab, n=2); t("Ada"); r = json.loads(bb()[0]["dati"]); ok("celle con Tab", r[0][:2] == ["Nome", "Voto"] and r[1][0] == "Ada", r)
k(K.Key_Tab, n=5); k(K.Key_Tab); t("x"); r = json.loads(bb()[0]["dati"]); ok("Tab in fondo aggiunge una riga", len(r) == 4 and r[3][0] == "x", r); k(K.Key_Z, CT); k(K.Key_Z, CT); ok("annulla vale anche dentro la tabella", json.loads(bb()[0]["dati"]) != r); gira(.3); salva(); ok("tabella nel file", "| Nome | Voto |" in open(js(P("pag"))["path"]).read())
pulita(); t("ciao /cit"); k(K.Key_Return); ok("«/» a metà riga tiene il testo", b() == [("cita", "ciao ")], b()); pulita(); t("a/b e http://x"); ok("una barra normale non apre niente", b() == [("testo", "a/b e http://x")] and P("fuoco") == 0)
pulita(); t("/zzz"); k(K.Key_Return); ok("menù senza risultati: Invio va a capo", b() == [("testo", "/zzz"), ("testo", "")], b())
pulita(); t("vedi [[viag"); k(K.Key_Return); ok("«[[» completa il titolo", b() == [("testo", "vedi [[Viaggio]]")], b()); t(" e [[Mare"); k(K.Key_Return); salva()
f = campo(0); r = f.property("text"); q = None
from PySide6.QtCore import QMetaObject, Q_ARG, Q_RETURN_ARG, QRectF
def rett(f, i): return QMetaObject.invokeMethod(f, "positionToRectangle", Qt.ConnectionType.DirectConnection, Q_RETURN_ARG(QRectF), Q_ARG(int, i))
w.vai(0, 0); gira(); q = rett(f, r.index("Viaggio") + 3); da = P("cur"); clic(punto(f, q.x(), q.y() + q.height() / 2)); ok("clic sul collegamento apre la pagina", P("titoloVisto") == "Viaggio", P("titoloVisto"))
ok("in fondo c'è chi porta qui", any(x["id"] == da for x in js(P("pag"))["arrivi"])); k(K.Key_Left, AL); ok("Alt+sinistra torna", P("cur") == da)
f = campo(0); q = rett(f, r.index("Mare") + 2); clic(punto(f, q.x(), q.y() + q.height() / 2)); ok("collegamento a una pagina che non c'è: nasce, dentro questa", P("titoloVisto") == "Mare" and js(P("pag"))["padre"] == da, P("titoloVisto"))
w.apri(da, False); vecchio = js(P("pag"))["titolo"]
i = men.per_titolo("Viaggio"); w.apri(i, False); tt = next(x for x in figli(w.contentItem()) if x.property("text") == "Viaggio" and x.property("font") and x.property("font").pixelSize() == 40); clic(punto(tt)); k(K.Key_A, CT); t("Lisbona"); k(K.Key_Down); gira()
ok("rinominare sistema file e collegamenti", os.path.exists(D + "/Lisbona.md") and not os.path.exists(D + "/Viaggio.md") and "[[Lisbona]]" in open(men.apri(da)["path"]).read(), os.listdir(D))
# annulla, ripeti, incolla
pulita(); t("uno"); k(K.Key_Return); t("due"); gira(.6); a = b(); k(K.Key_Return); t("tre"); k(K.Key_Z, CT, 2); ok("annulla", b() == a, b()); k(K.Key_Z, CT | SH, 2); ok("ripeti", b() == a + [("testo", "tre")], b()); k(K.Key_Z, CT, 30); ok("annulla fino in fondo senza rompersi", len(b()) >= 1)
pulita(); t("prima dopo"); [k(K.Key_Left) for _ in range(4)]; s.copy("# Titolo\n\n- a\n- b\n\n| x | y |\n|---|---|\n| 1 | 2 |"); k(K.Key_V, CT); ok("incolla markdown su più righe, a metà testo", [x[0] for x in b()] == ["testo", "h1", "punto", "punto", "tabella", "testo"] and b()[0][1] == "prima " and b()[-1][1] == "dopo", b())
pulita(); t("x"); s.copy("ciao"); k(K.Key_V, CT); ok("incolla una riga nel testo", b() == [("testo", "xciao")], b())
im = QImage(40, 30, QImage.Format.Format_RGB32); im.fill(0xff3366); app.clipboard().setImage(im); k(K.Key_Return); k(K.Key_V, CT); gira(.2); ok("incolla un'immagine: file accanto alle pagine", b()[1][0] == "img" and len(glob.glob(D + "/Immagini/*.png")) == 1, b())
# grassetto e barretta
pulita(); t("molto bello"); k(K.Key_Left, SH, 5); k(K.Key_B, CT); ok("Ctrl+B", b()[0][1] == "molto **bello**", b()); k(K.Key_B, CT); ok("Ctrl+B lo toglie", b()[0][1] == "molto bello", b()); gira(.1)
I = [x for x in testi(w.contentItem(), "I")]; ok("la barretta compare sulla selezione", len(I) == 1); I and clic(punto(I[0])); ok("barretta: corsivo", b()[0][1] == "molto *bello*", b())
# più blocchi
def quattro(): pulita("uno\n\ndue\n\ntre\n\nquattro"); gira(.1)
quattro(); w.vai(1, 0); k(K.Key_Escape); k(K.Key_Down, SH); ok("Esc sceglie il blocco, Maiusc+giù allarga", (P("sa"), P("sb")) == (1, 2)); k(K.Key_C, CT); ok("copia i blocchi", s.paste().strip() == "due\n\ntre", repr(s.paste())); k(K.Key_Delete); ok("Canc li toglie", [x[1] for x in b()] == ["uno", "quattro"], b()); k(K.Key_Z, CT); ok("e tornano", len(b()) == 4)
w.vai(0, 0); k(K.Key_A, CT); k(K.Key_A, CT); ok("Ctrl+A due volte: tutta la pagina", (P("sa"), P("sb")) == (0, 3)); w.vai(0, 0); k(K.Key_Down, AL); ok("Alt+giù sposta il blocco", [x[1] for x in b()] == ["due", "uno", "tre", "quattro"], b())
quattro(); a, z = campo(0), campo(2); tira(punto(a, 4), punto(z, 20)); ok("trascinando il mouse si scelgono più blocchi", (P("sa"), P("sb")) == (0, 2), (P("sa"), P("sb")))
# maniglia
quattro(); x0 = w.el(0); QTest.mouseMove(w, punto(x0, 30)); gira(.1); p = punto(x0, -22, 14); tira(p, QPoint(p.x(), punto(w.el(3), 0).y() + 12)); ok("maniglia: trascina in fondo", [x[1] for x in b()] == ["due", "tre", "quattro", "uno"], b())
QTest.mouseMove(w, punto(w.el(0), 30)); gira(.1); clic(punto(w.el(0), -22, 14)); v = testi(w.contentItem(), "Duplica"); ok("maniglia: clic apre il menù", bool(v)); v and clic(punto(v[0])); ok("duplica", [x[1] for x in b()] == ["due", "due", "tre", "quattro", "uno"], b())
# piega, spunta, numeri
pulita("▾ capo\n\n  dentro\n\ndopo"); gira(.1); clic(punto(w.el(0), 12, 16)); ok("la piega chiude quello che ha dentro", not w.el(1).isVisible() and w.el(2).isVisible()); w.vai(0, -1); k(K.Key_Down); ok("le frecce saltano il nascosto", P("fuoco") == 2, P("fuoco"))
pulita("- [ ] latte"); gira(.1); clic(punto(w.el(0), 12, 14)); salva(); ok("spunta", "- [x] latte" in open(js(P("pag"))["path"]).read()); pulita("1. a\n1. b\n  1. c\n1. d"); ok("numeri", js(P("num")) == [1, 2, 1, 3], js(P("num")))
# bacheca
pulita(); t("/bach"); k(K.Key_Return); gira(.15); g = testi(w.contentItem(), "Aggiungi"); ok("bacheca con tre colonne", len(g) == 3); clic(punto(g[0])); gira(.1); t("biglietti"); k(K.Key_Return); gira(.1); t("valigia"); gira(.1)
c = lambda: [x["schede"] for x in json.loads(bb()[0]["dati"])]; ok("schede con Invio", c() == [["biglietti", "valigia"], [], []], c()); w.accanto(0, 1); gira(.1)
a = testi(w.contentItem(), "biglietti"); g = testi(w.contentItem(), "Aggiungi"); tira(punto(a[-1]), punto(g[1])); ok("scheda trascinata nella colonna accanto", c() == [["valigia"], ["biglietti"], []], c()); k(K.Key_Z, CT); ok("annulla", c()[0] == ["biglietti", "valigia"], c()); salva(); ok("bacheca nel file", "```bacheca\n## Da fare\n- biglietti" in open(js(P("pag"))["path"]).read())
# albero
A_, B_ = men.per_titolo("Idee"), men.per_titolo("Progetti"); w.apri(A_, False); gira(.1); a = [x for x in testi(w.contentItem(), "Idee") if x.property("font").pixelSize() == 14]; z = [x for x in testi(w.contentItem(), "Progetti") if x.property("font").pixelSize() == 14]
tira(punto(a[0]), punto(z[0])); gira(.4); ok("trascinare una pagina dentro un'altra", men.apri(A_)["padre"] == B_, men.apri(A_)["padre"]); w.preferisci(next(x for x in js(P("pagine")) if x["id"] == A_)); ok("preferiti", men.apri(A_)["preferita"] and testi(w.contentItem(), "Preferiti") != [])
n = len(os.listdir(D)); w.butta(B_); gira(.5); ok("nel cestino con le pagine dentro", len(os.listdir(D)) == n - 2 and P("cur") not in (A_, B_)); v = testi(w.contentItem(), "Annulla"); ok("«Annulla» compare", bool(v)); v and clic(punto(v[0])); gira(.5); ok("e rimette tutto", len(os.listdir(D)) == n and men.apri(A_)["padre"] == B_)
# fuori da qui
pulita("ciao"); p = js(P("pag"))["path"]; x = open(p).read(); gira(.5); open(p, "w").write(x.replace("ciao", "ciao da fuori")); gira(1); ok("un file cambiato fuori si ricarica", b() == [("testo", "ciao da fuori")], b())
w.vai(0, -1); t("!"); x = open(p).read(); open(p, "w").write(x + "\naltro\n"); salva(); ok("cambiata qua e là: resta la mia, l'altra è fra le versioni", b()[0][1].endswith("!") and any("altro" in v["text"] for v in s.versions(p)), s.versions(p))
# Astro
pulita("ciao"); w.apriAstro(0); gira(.1); t("fai un piano"); k(K.Key_Return); gira(1); ok("Astro scrive sotto", b() == [("testo", "ciao"), ("h2", "Piano"), ("punto", "uno"), ("punto", "due")], b()); q = json.load(open(H + "/chiesto")); ok("e riceve la pagina", q["cosa"] == "fai un piano" and "ciao" in q["testo"], q); k(K.Key_Z, CT); ok("annulla lo toglie", b() == [("testo", "ciao")], b())
# pagine che parlano della stessa cosa e ricordi di Astro da dimenticare
R_ = porta("ricordi", A + "/../astro/ricordi.py"); os.makedirs(os.path.dirname(M.RICORDI), exist_ok=True); m_ = R_.Memoria(M.RICORDI); m_.fatto("Il volo per Lisbona parte la mattina presto"); m_.fatto("Sono allergico alle noci"); m_.d.close()
z1 = men.crea("Viaggio a Lisbona", "", men.leggi("Volo ad aprile, albergo vicino al castello"), "", ""); z2 = men.crea("Vacanze", "", men.leggi("Lisbona o Porto? Albergo economico, volo e castello"), "", ""); w.apri(z1, False); gira(.6)
ok("in fondo c'è la pagina che ne parla", [x["id"] for x in js(js(P("pag"))["simili"])][:1] == [z2], js(P("pag"))); FO = os.environ.get("FOTO"); FO and w.grabWindow().save(FO + "/mente-simili.png")
w.mostraCervello(); gira(.8); cv = next(x for x in figli(w.contentItem()) if x.metaObject().className().startswith("Cervello")); st = js(cv.property("stelle")); k_ = next(i for i, x in enumerate(st) if x["tipo"] == "ricordo" and "noci" in x["titolo"]); cv.scegli(k_); gira(1.2); FO and w.grabWindow().save(FO + "/cervello-ricordo.png")
nn = lambda: [x["titolo"] for x in js(cv.property("stelle")) if x["tipo"] == "ricordo"]; cv.scorda(); gira(.5); ok("il ricordo si dimentica", nn() == ["Il volo per Lisbona parte la mattina presto"], nn()); FO and w.grabWindow().save(FO + "/cervello-annulla.png")
t_ = next(x for x in figli(w.contentItem()) if x.metaObject().className().startswith("QQuickText") and x.property("text") == "Annulla" and x.isVisible() and x.property("font").pixelSize() == 14); p_ = t_.mapToScene(QPointF(20, 8)); QTest.mouseClick(w, Qt.MouseButton.LeftButton, NO, QPoint(int(p_.x()), int(p_.y()))); gira(.5); ok("e con Annulla torna", len(nn()) == 2, nn()); cv.chiudi.emit(); gira(.2); os.unlink(M.RICORDI)
# i progetti nel Cervello
import subprocess
def progetto_(n, leggimi, *file):
    d = H + "/Progetti/" + n; os.makedirs(d + ("/.git" if n == "gioco-spazio" and not __import__("shutil").which("git") else "")); open(d + "/README.md", "w").write(leggimi); [open(d + "/" + x, "w").close() for x in file]; g = lambda *a: subprocess.run(["git", "-c", "user.name=P", "-c", "user.email=p@example.invalid", *a], cwd=d, capture_output=True)
    if __import__("shutil").which("git") and g("init", "-b", "main").returncode == 0: g("add", "-A"); g("commit", "-m", "Primo passo"); return True
gi = progetto_("sito-pizzeria", "# Sito\n\n![logo](x.png)\nIl sito della pizzeria con **menu** e prenotazioni.\n```\nnpm run x\n```", "index.html"); progetto_("gioco-spazio", "# Gioco\nUna navicella che schiva i meteoriti.", "main.py"); progetto_("CalcoloTasse", "", "main.py")
zp = men.crea("Idee cliente", "", men.leggi("Rifare la home del sito pizzeria entro marzo"), "", ""); w.apri(zp, False); gira(.2); w.mostraCervello(); gira(.2)
for _ in range(60):
    if cv.property("progetti"): break
    gira(.2)
sl = lambda: js(cv.property("stelle")); pj = {x["titolo"]: (i, x) for i, x in enumerate(sl()) if x["tipo"] == "progetto"}
ok("nel Cervello ci sono tutti i progetti", set(pj) == {"sito-pizzeria", "gioco-spazio", "CalcoloTasse"}, set(pj)); i_, x_ = pj["sito-pizzeria"]
ok("con la descrizione, senza codice né immagini", x_["punti"][0] == "Il sito della pizzeria con menu e prenotazioni.", x_["punti"]); ok("l'ultimo passo", not gi or "Primo passo" in x_["punti"], x_["punti"]); ok("collegato alla pagina che lo nomina", zp in [sl()[int(l[0])]["id"] for l in x_["legami"]], x_["legami"])
cv.scegli(i_); gira(1.4); FO and w.grabWindow().save(FO + "/cervello-progetto.png"); cv.rileggi(); gira(.2); ok("rileggendo resta scelta la stessa", sl()[cv.property("scelta")]["titolo"] == "sito-pizzeria")
open(H + "/bin/orbita-app", "w").write('#!/bin/sh\necho "$*" > "$HOME/aperto"\n'); os.chmod(H + "/bin/orbita-app", 0o755)
def premi(testo):
    b_ = next(x for x in figli(w.contentItem()) if x.metaObject().className().startswith("QQuickText") and x.property("text") == testo and x.isVisible()); q_ = b_.mapToScene(QPointF(10, 6)); QTest.mouseClick(w, Qt.MouseButton.LeftButton, NO, QPoint(int(q_.x()), int(q_.y()))); gira(.6)
premi("Apri il progetto"); ok("si apre il progetto", os.path.exists(H + "/aperto") and open(H + "/aperto").read().strip() == "file " + H + "/Progetti/sito-pizzeria")
n_ = len(js(P("pagine"))); premi("Pagina del progetto"); ok("nasce la sua pagina, col testo", P("titoloVisto") == "sito-pizzeria" and "prenotazioni" in b()[0][1], (P("titoloVisto"), b()[:1])); k1 = P("cur")
w.mostraCervello(); gira(.4); cv.scegli(next(i for i, x in enumerate(sl()) if x["tipo"] == "progetto" and x["titolo"] == "sito-pizzeria")); gira(1.2); premi("Pagina del progetto"); ok("la seconda volta si riapre quella", P("cur") == k1); ok("pagina e progetto collegati", any(x["tipo"] == "progetto" and k1 in [sl()[int(l[0])]["id"] for l in x["legami"]] for x in sl()))
# cervello, versioni di prima, permesso ad Astro
pulita("Vedi [[Idee]]"); salva(); u = P("cur"); w.mostraCervello(); gira(.6); ce = next((x for x in figli(w.contentItem()) if x.metaObject().className().startswith("Cervello")), None); ok("il Cervello si apre", bool(ce) and ce.isVisible())
if ce:
    ss = js(ce.property("stelle")); ok("una stella per pagina, più i ricordi", len([x for x in ss if x.get("tipo", "pagina") == "pagina"]) >= len(js(P("pagine"))), (len(ss), len(js(P("pagine"))))); ce.apriPagina.emit(A_); gira(.2); ok("dal Cervello alla pagina", P("cur") == A_ and not ce.isVisible())
    w.mostraCervello(); gira(.2); ok("e si riapre", ce.isVisible()); ce.chiudi.emit(); gira(.1); ok("e si chiude", not ce.isVisible())
w.apri(u, False); gira(.1); v0 = len(s.versions(js(P("pag"))["path"])); ve = next(x for x in figli(w.contentItem()) if x.metaObject().indexOfMethod("giorno(QVariant)") >= 0); ve.apri(); gira(.1); ok("versioni di prima: si apre", ve.isVisible())
r = testi(w.contentItem(), "Rimetti questa"); (v0 and r) and clic(punto(r[0])); gira(.1); ok("versioni di prima: rimette", not v0 or (not ve.isVisible() and bb())); ve.setProperty("visible", False)
if men.property("legge"): men.lascia_leggere(False)
w.leggere(); gira(.1); v = testi(w.contentItem(), "Sì, può leggerle"); ok("prima di leggere Astro chiede", bool(v) and not men.property("legge")); v and clic(punto(v[0])); gira(.1); ok("con il sì legge", men.property("legge")); w.leggere(); gira(.1); ok("e si toglie subito", not men.property("legge"))
for n in range(4): w.nuova("", [], "", "", ""); w.usaModello(n); gira(.1); salva()
ok("quattro modelli", P("titoloVisto") == "Lista della spesa" and len(b()) == 3, b()); w.voce("nota", "comprare il latte"); ok("a voce", P("titoloVisto") == "comprare il latte" and b()[0][1] == "Comprare il latte", b())
w.nuova("", men.leggi("\n\n".join(["testo **uno** " * 12] * 300)), "Lunga", "", ""); a = time.time(); w.vai(150, -1); [t("abcdefghij") for _ in range(3)]; a = (time.time() - a) / 30; ok(f"300 blocchi: {a * 1000:.0f} ms a lettera", a < .06); a = time.time(); w.apri(men.per_titolo("Idee"), False); w.apri(men.per_titolo("Lunga"), False); ok(f"si aprono in {time.time() - a:.1f} s", time.time() - a < 6)
u = P("cur"); w.close(); gira(.2); del e; s, men, e, w = apri(); ok("riaperta dov'era", P("cur") == u and P("titoloVisto") == "Lunga" and "abcdefghij" in b()[150][1])
guai = [x for x in dict.fromkeys(guai) if "anello" not in x]; ok("nessun errore nel QML", not guai, "\n".join(guai[:12]))
print("RISULTATO mente", "tutto bene" if not male else f"{male} da sistemare", flush=True); os._exit(bool(male))
