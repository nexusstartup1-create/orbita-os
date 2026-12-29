"""Prova la schermata di blocco senza bloccare niente: le regole del file delle scelte (Blocco.js e sistema.py devono dire la stessa cosa),
dove finisce la password con ogni orario su ogni schermo, la copia delle foto, e la pagina di Impostazioni con il mouse e la tastiera.
python -B prove/prova-blocco.py [USCITA]   (serve PySide6 con QtTest)"""
import glob, importlib.util, json, os, re, sys, tempfile, time
QUI = os.path.dirname(os.path.abspath(__file__)); R = QUI + "/../config/includes.chroot"; A = R + "/usr/lib/orbita/app"; S = os.path.abspath(R + "/etc/skel/.config/quickshell/orbita")
OUT = sys.argv[1] if len(sys.argv) > 1 else ""
H = tempfile.mkdtemp(); C = H + "/.config/orbita"; os.makedirs(C); os.makedirs(H + "/.config/quickshell"); os.makedirs(H + "/run"); os.makedirs(H + "/bin"); os.symlink(S, H + "/.config/quickshell/orbita")
open(H + "/bin/qs", "w").write('#!/bin/sh\necho "$*" >> ' + H + "/chiamate\n"); os.chmod(H + "/bin/qs", 0o755)
os.environ.update(HOME=H, PATH=H + "/bin:" + os.environ["PATH"], XDG_RUNTIME_DIR=H + "/run", QT_QPA_PLATFORM="offscreen")
bene = male = 0


def ok(n, c, perche=""):
    global bene, male
    if c: bene += 1
    else: male += 1; print("MALE", n, perche)


def carica(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


m = carica("app", A + "/orbita-app.py")
from PySide6.QtCore import QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontInfo, QFontMetricsF, QImage
from PySide6.QtQml import QJSEngine
from PySide6.QtTest import QTest
app = m.QGuiApplication([])
for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True): QFontDatabase.addApplicationFont(f)
sis = carica("sistema", A + "/sistema.py")

# ── le regole ──
js = QJSEngine(); r = js.evaluate(open(S + "/Blocco.js").read().replace(".pragma library", "")); ok("Blocco.js si legge", not r.isError(), r.toString())
def J(e):
    v = js.evaluate(f"JSON.stringify({e})"); assert not v.isError(), v.toString(); return json.loads(v.toString())
F = sis.BLOCCO; ok("di fabbrica uguali", J("DI_FABBRICA") == F)
buone = {"ora": 2.5, "posto": "destra", "cifre": "alte", "colore": "rosa", "sfondo": "mia:blocco-foto-17.jpg", "data": False, "luna": False, "musica": False, "batteria": False}
strane = ["", "{", "null", "[]", "7", '"x"', "true", "[1,2]", json.dumps(buone), json.dumps(dict(buone, sfondo="scrivania")), '{"ora": "2"}', '{"ora": true}', '{"ora": 0}', '{"ora": -3}', '{"ora": 0.39}', '{"ora": 0.4}', '{"ora": 4}', '{"ora": 4.01}', '{"ora": 1e300}', '{"ora": null}', '{"ora": [2]}',
          '{"posto": "sopra"}', '{"posto": ["centro"]}', '{"cifre": "constructor"}', '{"colore": "__proto__"}', '{"colore": {"a": 1}}', '{"__proto__": {"data": false}}', '{"data": 0, "luna": "no", "musica": null}', '{"ora": 2, "pippo": 1}',
          *(json.dumps({"sfondo": x}) for x in ("mia:/etc/passwd", "mia:../blocco-foto-1.jpg", "mia:blocco-foto-1.png", "mia:blocco-foto-.jpg", "mia:blocco-foto-1.jpg\n", "mia:blocco-foto-1.jpg/..", "http://x/y.jpg", "mia:", 3, None)), '{"ora": 2}' + " " * 5000, "\0" * 50]
for t in strane:
    a = J(f"leggi({json.dumps(t)})"); b = sis.blocco_pulisci(sis.js(t, None) if len(t) <= 4000 else None); ok("stessa risposta: " + t[:60].strip(), a == b and set(a) == set(F), (a, b))
ok("le buone restano", J(f"leggi({json.dumps(json.dumps(buone))})") == buone)

# ── le misure ── l'accesso intero (oblò, nome, campo, scritta dell'errore) sta sempre fra l'orario e la riga in basso
FW = {}
for n, w in (("piene", 700), ("sottili", 300), ("alte", 700)):
    c = J(f"CIFRE.{n}"); q = QFont(c["font"]); q.setPixelSize(1000); q.setWeight(QFont.Weight(w)); ok("carattere " + n, QFontInfo(q).family() == c["font"], QFontInfo(q).family()); mt = QFontMetricsF(q); FW[n] = max(mt.horizontalAdvance(str(i)) for i in range(10)) / 1000; ok("larghezza " + n, FW[n] <= c["larga"] + .001, FW[n])
massimi = {}
for W, Hh in ((1366, 768), (1920, 1080), (2560, 1440), (1280, 720), (1280, 800), (1440, 900), (1600, 900), (3440, 1440), (3840, 2160), (1080, 1920), (1024, 768), (2560, 1080)):
    for cifre in FW:
        for data in (True, False):
            for ora in (.4, .7, 1, 1.01, 1.2, 1.5, 2, 2.5, 3, 4):
                s = dict(F, ora=ora, cifre=cifre, data=data); p = J(f"misure({W},{Hh},{json.dumps(s)})"); u = p["u"]
                fine = p["accessoY"] + 118 * u + 39 * u + 33 * u + 58 + 20; nome = f"{W}x{Hh} {cifre} {ora} data={data}"
                ok(nome + ": non copre l'accesso", p["fondo"] <= p["accessoY"] + 1 or p["k"] <= 1, p)
                ok(nome + ": l'accesso sta sopra la riga in basso", fine <= Hh - 94, (fine, Hh)); ok(nome + ": sta nello schermo", p["su"] > 0 and p["larga"] <= W * .9 + 1, p); ok(nome + ": non supera quanto chiesto", p["k"] <= ora)
            massimi[f"{W}x{Hh} {cifre}"] = p["massimo"]
    p = J(f"misure({W},{Hh},DI_FABBRICA)"); u = p["u"]
    ok(f"{W}x{Hh}: di fabbrica com'era", (p["px"], round(p["su"], 3), round(p["accessoY"], 3), p["cima"], p["data"]) == (int(186 * u + .5), round(Hh * .075, 3), round(Hh * .335, 3), J(f"{Hh}*0.79"), int(23 * u + .5)) and abs(p["alta"] - p["px"] * 1.08) < .001, p)
print("  orario più grande possibile:", ", ".join(f"{k} {v:.2f}" for k, v in massimi.items() if k.split()[0] in ("1366x768", "1920x1080", "2560x1440")))

# ── le foto ──
def scelte(): return json.loads(open(C + "/blocco").read())
def foto(): return sorted(f for f in os.listdir(C) if f.startswith("blocco-foto"))
i = QImage(6000, 3000, QImage.Format.Format_RGB32); i.fill(QColor("#C86432")); i.save(H + "/grande.jpg"); i.scaled(800, 600).save(H + "/piccola.png"); open(H + "/finta.jpg", "wb").write(os.urandom(5000)); open(H + "/vuota.png", "w").close()
t0 = open(H + "/grande.jpg", "rb").read(); open(H + "/tagliata.jpg", "wb").write(t0[:300])
ok("foto grande", not sis.a_blocco("foto", H + "/grande.jpg") and len(foto()) == 1 and scelte()["sfondo"] == "mia:" + foto()[0]); g = QImage(C + "/" + foto()[0]); ok("rimpicciolita", (g.width(), g.height()) == (3840, 1920), g.size())
prima = foto(); time.sleep(.01)
for x in ("finta.jpg", "vuota.png", "tagliata.jpg", "non-c-e.jpg", ""): ok("rifiuta " + x, "non va bene" in (sis.a_blocco("foto", H + "/" + x) or "") and foto() == prima and scelte()["sfondo"] == "mia:" + prima[0])
ok("png", not sis.a_blocco("foto", H + "/piccola.png") and len(foto()) == 1 and foto() != prima)
sis.a_blocco("salva", json.dumps(dict(scelte(), ora=2)), 10); ok("salva", scelte()["ora"] == 2 and len(foto()) == 1); sis.a_blocco("salva", json.dumps(F), 9); ok("un cambio vecchio non passa davanti", scelte()["ora"] == 2)
sis.a_blocco("salva", json.dumps(dict(F, sfondo="mia:blocco-foto-5.jpg")), 11); ok("foto che non esiste: non si sceglie", scelte()["sfondo"] == "mia:" + foto()[0])
os.remove(C + "/" + foto()[0]); ok("foto cancellata: pianetino", sis.p_blocco()["scelte"]["sfondo"] == "pianeta"); open(C + "/blocco", "wb").write(os.urandom(2000)); ok("file rotto: di fabbrica", sis.p_blocco()["scelte"] == F); os.remove(C + "/blocco"); ok("file che manca", sis.p_blocco()["scelte"] == F)

# ── la pagina ──
open(C + "/nome", "w").write("Prova\n"); avvisi = []
s = m.Sys([]); s.args = ["blocco"]; x = sis.Impostazioni(); e = m.QQmlApplicationEngine(); e.warnings.connect(lambda l: avvisi.extend(w.toString() for w in l)); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", s); e.rootContext().setContextProperty("Set", x)
e.load(QUrl.fromLocalFile(A + "/Impostazioni.qml")); w = e.rootObjects()[0]


def vai(sec):
    t = time.time()
    while time.time() - t < sec: app.processEvents(); time.sleep(.005)


def cerca(o, f):
    if f(o): return o
    for c in o.childItems():
        if (r := cerca(c, f)) is not None: return r
def tutti(o, f): return ([o] if f(o) else []) + [r for c in o.childItems() for r in tutti(c, f)]
def centro(o): return o.mapToScene(QPointF(o.width() / 2, o.height() / 2)).toPoint()
def clic(o): QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, centro(o)); vai(.35)
def scatta(n): vai(.5); OUT and w.grabWindow().save(f"{OUT}/{n}.png")


w.setHeight(1330); w.setWidth(1040); vai(2)
pg = cerca(w.contentItem(), lambda o: o.property("cambiata") is not None); ok("la pagina si apre", pg is not None)
P = lambda k: (lambda v: v.toVariant() if hasattr(v, "toVariant") else v)(pg.property("s"))[k]
ok("anteprima viva", pg.property("dentro") is True); ok("parte da quella di fabbrica", P("ora") == 1 and not pg.property("cambiata"))
OUT and os.makedirs(OUT, exist_ok=True); scatta("app-1-com-era")
MAX = pg.property("massimo")
def maniglie(): return [o for o in tutti(w.contentItem(), lambda o: o.property("modelData") is not None and o.width() == 30 and o.height() == 30 and o.isVisible())]
def tira(o, dx, dy, passi=12):
    p = centro(o); QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, p)
    for k in range(1, passi + 1): QTest.mouseMove(w, p + QPoint(round(dx * k / passi), round(dy * k / passi))); vai(.02)
    QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, p + QPoint(dx, dy)); vai(.35)
ok("quattro maniglie", len(maniglie()) == 4, len(maniglie()))
su = maniglie()[3]; prima = centro(su); tira(su, 30, 11); a = P("ora"); ok("tirando un angolo cresce", a > 1.1 and scelte()["ora"] == a, a); ok("l'angolo segue il mouse", abs(centro(maniglie()[3]).x() - prima.x() - 30) <= 4, centro(maniglie()[3]).x() - prima.x())
tira(maniglie()[3], -60, -22); ok("verso l'interno cala", P("ora") < a, P("ora")); tira(maniglie()[0], -900, -500); ok("fuori dall'anteprima si ferma al massimo", abs(P("ora") - MAX) < .011, (P("ora"), MAX)); scatta("app-2-massimo")
tira(maniglie()[1], -900, 500); ok("al minimo", P("ora") == .4, P("ora")); scatta("app-3-minimo")
cur = cerca(w.contentItem(), lambda o: o.property("maximumValue") is not None and o.property("stepSize") is not None); cur.forceActiveFocus(); vai(.1)
QTest.keyClick(w, Qt.Key_Right); vai(.3); ok("freccia a destra", P("ora") == .45 and scelte()["ora"] == .45, P("ora")); QTest.keyClick(w, Qt.Key_End); vai(.3); ok("Fine", P("ora") == pg.property("massimo")); QTest.keyClick(w, Qt.Key_Home); vai(.3); ok("Inizio", P("ora") == .4)
for _ in range(20): QTest.keyClick(w, Qt.Key_Up)
vai(.9); ok("tasti in fretta: resta l'ultimo", P("ora") == 1.4 == scelte()["ora"], (P("ora"), scelte()["ora"]))
p = cur.mapToScene(QPointF(cur.width() * .8, 14)).toPoint(); QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, p); vai(.35); ok("cursore con il mouse", P("ora") > 1.4 or P("ora") == MAX, P("ora"))
def btn(t): return cerca(w.contentItem(), lambda o: o.property("text") == t and o.property("main") is not None and o.isVisible())
def di(v): return cerca(w.contentItem(), lambda o: o.property("modelData") is not None and o.property("on") is not None and (lambda q: isinstance(q, list) and q[:1] == [v])(o.property("modelData").toVariant() if hasattr(o.property("modelData"), "toVariant") else o.property("modelData")))
clic(btn("A sinistra")); ok("a sinistra", scelte()["posto"] == "sinistra"); ok("a sinistra solo gli angoli liberi", len(maniglie()) == 2, len(maniglie())); g = P("ora"); tira(maniglie()[1], -40, -16); ok("si tira anche a sinistra", P("ora") < g)
clic(btn("A destra")); ok("a destra", scelte()["posto"] == "destra")
for v, k in (("alte", "cifre"), ("rosa", "colore")): clic(di(v)); ok(v, scelte()[k] == v, scelte())
i.save(H + "/mia.jpg"); w.act("foto", [H + "/mia.jpg"], "", ""); vai(1.6); ok("la foto arriva nella pagina", str(P("sfondo")).startswith("mia:"), P("sfondo")); scatta("app-4-foto")
view = cerca(w.contentItem(), lambda o: o.property("contentY") is not None and o.x() > 200 and o.height() > 400); view.setProperty("contentY", max(0, view.property("contentHeight") - view.height())); vai(.3)
for n in range(4): tg = tutti(pg, lambda o: o.width() == 46 and o.height() == 28 and o.property("on") is not None)[n]; clic(tg)
ok("cosa mostrare: tutto spento", not any(scelte()[k] for k in ("data", "luna", "musica", "batteria")), scelte()); scatta("app-5-basso")
clic(btn("Blocca lo schermo")); ok("prova: chiede il blocco", "ipc call orbita lock" in open(H + "/chiamate").read()); vai(.8)
clic(btn("Rimetti com'era")); ok("rimette com'era", scelte() == F and foto() == [] and not pg.property("cambiata"), (scelte(), foto()))
vai(1); ok("e ci resta", P("ora") == 1 and P("data") is True)
campo = cerca(w.contentItem(), lambda o: o.property("hint") == "Cerca")
for parola in ("blocco", "orario", "orologio"):
    w.go("rete"); vai(.4); campo.setProperty("text", parola); vai(.2); campo.accepted.emit(); vai(.5); ok("si trova cercando " + parola, w.property("page") == "blocco", w.property("page"))
brutti = [a for a in avvisi if re.search(r"Blocco|OraBlocco|Mondo|Stelle", a)]; ok("nessun avviso QML", not brutti, brutti[:4])
print("RISULTATO blocco:", bene, "bene,", male, "male"); sys.stdout.flush(); os._exit(bool(male))
