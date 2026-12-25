"""Prove delle app di Orbita (conti della calcolatrice, file, note) in una cartella finta.   python -I prove/prova-app.py   (serve PySide6)"""
import importlib.util, os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; H = tempfile.mkdtemp(); os.environ["HOME"] = H
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app")
sp = importlib.util.spec_from_file_location("app", A + "/orbita-app.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
from PySide6.QtCore import QMetaObject, Q_ARG, Qt, QUrl
app = m.QGuiApplication([]); bad = 0


def ok(n, c):
    global bad; bad += not c; print("  BENE " if c else "  MALE ", n)


def wait(f, s=6):
    t = time.time()
    while not f() and time.time() - t < s: app.processEvents(); time.sleep(.01)
    return f()


# calcolatrice
s = m.Sys([]); e = m.QQmlApplicationEngine(); e.rootContext().setContextProperty("Sys", s); e.load(QUrl.fromLocalFile(A + "/Calcolatrice.qml")); w = e.rootObjects()[0]
KEYS = lambda t: [k for k in t.replace("AC", "\0")]
for src, want in (("12+34×5=", "182"), ("0,1+0,2=", "0,3"), ("200+10%=", "220"), ("50×10%=", "5"), ("9÷0=", "ERRORE"), ("√144=", "12"), ("2×−3=", "−6"), ("7−−=", "ERRORE"), ("5+×3=", "15"),
                  ("1÷3=", "0,333333333333"), ("8−3−2=", "3"), ("2+3=+4=", "9"), ("9=5", "5"), ("999999999×999999999=", "999999998000000000"), (",5+,5=", "1"), ("12⌫3=", "13")):
    w.setProperty("expr", ""); w.setProperty("line", ""); w.setProperty("done", False); w.setProperty("bad", False)
    for k in KEYS(src): w.press(k)
    got = w.property("expr"); ok(f"{src} → {got}", got == want or (want.startswith("9999999980") and got.startswith("9,99999998e")))
w.setProperty("expr", ""); [w.press(k) for k in ("()", "2", "+", "3", "()", "×", "4", "=")]; ok("(2+3)×4 = 20", w.property("expr") == "20")
# cassetto scientifico
for src, want in (("SIN 3 0", "0,5"), ("COS 9 0", "0"), ("TAN 9 0", "ERRORE"), ("2 XY 1 0", "1024"), ("− 3 X²", "−9"), ("5 N!", "120"), ("LOG 1 0 0 0", "3"), ("2 π", "6,28318530718"), ("8 1/X", "0,125"), ("2 XY 3 XY 2", "512"), ("5 X² 2", "50"), ("LN 0", "ERRORE")):
    w.press("AC"); [w.press(k) for k in src.split()]; w.press("="); ok(f"{src} → {w.property('expr')}", w.property("expr") == want)
w.press("AC"); [w.press(k) for k in "GRD SIN π ÷ 2 =".split()]; ok("radianti: sin(π÷2) = 1", w.property("expr") == "1"); w.press("GRD")
w.press("AC"); w.press("9"); w.press("SIN"); w.press("⌫"); ok("⌫ toglie tutta la funzione", w.property("expr") == "9"); w.press("AC")
# scontrino, anteprima, memoria
T = lambda: (lambda t: t.toVariant() if hasattr(t, "toVariant") else t)(w.property("tape"))
K = lambda *k: [w.press(x) for x in k]
n = len(T()); K("AC", "6", "×", "7", "="); ok("scontrino: stampa il conto", len(T()) == n + 1 and dict(T()[-1]) == {"e": "6×7=", "r": "42"})
K("AC", "9", "÷", "0", "="); ok("scontrino: gli errori no", len(T()) == n + 1)
K("AC", "8", "+", "2"); ok("anteprima mentre si scrive", w.property("preview") == "=10")
K("+"); ok("anteprima: niente se il conto è a metà", w.property("preview") == "")
w.reuse("42"); ok("riprende un risultato nel conto", w.property("expr") == "8+2+42"); K("="); w.reuse("−6"); ok("dopo = lo sostituisce", w.property("expr") == "−6")
K("AC", "5", "M+", "AC", "MR"); ok("memoria", w.property("expr") == "5"); K("MC"); ok("MC la svuota", w.property("memory") == 0)
for _ in range(60): K("AC", "1", "+", "1", "=")
ok("scontrino: tiene gli ultimi 40", len(T()) == 40)
# file
msgs = []; s.finished.connect(msgs.append); J = lambda *p: os.path.join(H, *p)
os.makedirs(J("a", "dentro")); os.makedirs(J("b")); open(J("a", "x.txt"), "w").write("uno"); open(J("a", "dentro", "y.txt"), "w").write("y"); open(J("b", "x.txt"), "w").write("altro")
idle = lambda: s._busy == ""
s.transfer([J("a", "x.txt")], J("b"), False); wait(idle); ok("copia: non sovrascrive", open(J("b", "x.txt")).read() == "altro" and open(J("b", "x (2).txt")).read() == "uno")
s.transfer([J("a", "dentro")], J("b"), True); wait(idle); ok("sposta una cartella", os.path.exists(J("b", "dentro", "y.txt")) and not os.path.exists(J("a", "dentro")))
s.transfer([J("b")], J("b", "dentro"), True); app.processEvents(); ok("cartella dentro sé stessa: rifiutata", os.path.exists(J("b")) and "sé stessa" in msgs[-1])
s.transfer([J("b", "x.txt")], J("b"), True); app.processEvents(); ok("spostare dove sta già: niente", os.path.exists(J("b", "x.txt")))
ok("rinomina: nome occupato", s.rename(J("b", "x.txt"), "x (2).txt") == "" and os.path.exists(J("b", "x.txt")))
ok("rinomina: niente barre", s.rename(J("b", "x.txt"), "../z") == "")
ok("rinomina", s.rename(J("b", "x.txt"), "è à.txt") == J("b", "è à.txt"))
got = []; s.listed.connect(lambda l: got.append(l)); s.list(J("b"), False); ok("elenco", {x["name"] for x in got[-1]} == {"dentro", "x (2).txt", "è à.txt"})
got.clear(); s.find(H, "y.tx"); wait(lambda: got); ok("cerca nelle sottocartelle", got and [x["name"] for x in got[-1]] == ["y.txt"])
import zipfile
with zipfile.ZipFile(J("z.zip"), "w") as z: z.writestr("c/d.txt", "ok")
s.extract(J("z.zip")); wait(idle); ok("estrae uno zip", os.path.exists(J("z", "c", "d.txt")))
open(J("rotto.zip"), "w").write("no"); s.extract(J("rotto.zip")); wait(idle); ok("zip rotto: lo dice e pulisce", not os.path.exists(J("rotto")) and "archivio" in msgs[-1])
# note
# pagina iniziale di File e mosaico di Immagini
os.makedirs(J("Documenti", "sotto"), exist_ok=True); os.makedirs(J("Immagini"), exist_ok=True); open(J("Documenti", "vecchio.txt"), "w").write("v"); os.utime(J("Documenti", "vecchio.txt"), (5, 5)); open(J("Documenti", "sotto", "nuovo.txt"), "w").write("n"); open(J("Documenti", ".nascosto"), "w").write("x")
rec = []; s.recentReady.connect(lambda l: rec.append([x["name"] for x in l])); s.recent(); wait(lambda: rec); ok("recenti: dal più nuovo, senza nascosti", rec and rec[-1].index("nuovo.txt") < rec[-1].index("vecchio.txt") and ".nascosto" not in rec[-1])
ok("conta gli elementi di una cartella", s.count(J("Documenti")) == 2 and s.count(J("non-esiste")) == 0); ok("spazio sul disco", 0 < s.space()[0] <= s.space()[1])
from PySide6.QtGui import QImage
for n, w_, h_ in (("larga.png", 300, 100), ("alta.png", 100, 200)): QImage(w_, h_, QImage.Format.Format_RGB32).save(J("Immagini", n))
alb = []; s.albumReady.connect(lambda d, l: alb.append({os.path.basename(x["path"]): x["k"] for x in l})); s.album(J("Immagini")); wait(lambda: len(alb) > 1); ok("album: le proporzioni vere", alb[-1] == {"larga.png": 3, "alta.png": .5})
time.sleep(.2); alb.clear(); s.album(J("Immagini")); wait(lambda: alb); ok("album: le misure si ricordano", alb and alb[0] == {"larga.png": 3, "alta.png": .5})
ei = m.QQmlApplicationEngine(); ei.addImageProvider("tema", m.Icons()); ei.rootContext().setContextProperty("Sys", s); s.args = [J("Immagini")]; ei.load(QUrl.fromLocalFile(A + "/Immagini.qml")); wi = ei.rootObjects()[0]
R_ = lambda: (lambda t: t.toVariant() if hasattr(t, "toVariant") else t)(wi.property("righe"))
wait(lambda: len(wi.property("dati").toVariant() if hasattr(wi.property("dati"), "toVariant") else wi.property("dati")) == 2); f_ = [x for r in R_() for x in r.get("foto", [])]; ok("mosaico: tutte le foto, un titolo per giorno", sorted(x["i"] for x in f_) == [0, 1] and [r["giorno"] for r in R_() if "giorno" in r] == ["Oggi"]); wi.close(); s.args = []
p = s.newNote(); ok("nota: si salva", s.save(p, "Titolo\nriga ò") and s.notes()[0]["title"] == "Titolo")
os.chmod(J("a", "x.txt"), 0o640); os.symlink(J("a", "x.txt"), J("link.txt")); s.save(J("link.txt"), "due"); ok("salvare tiene collegamento e permessi", os.path.islink(J("link.txt")) and open(J("a", "x.txt")).read() == "due" and os.stat(J("a", "x.txt")).st_mode & 0o777 == 0o640)
open(J("bin"), "wb").write(b"\xff\xfe\x00\x81"); ok("file non di testo: rifiutato", not s.load(J("bin"))["ok"])
# impostazioni: come si leggono le risposte dei comandi
sp = importlib.util.spec_from_file_location("sistema", A + "/sistema.py"); z = importlib.util.module_from_spec(sp); sp.loader.exec_module(z)
w = z.wifi_list(" :Casa:40:WPA2\n*:Casa:82:WPA2\n :Bar\\: ospiti:61:\n ::90:WPA2\n :Ufficio:20:WPA2 802.1X\n", {"Casa": 1})
ok("wifi: attiva per prima, senza doppioni né nascoste", [(n["ssid"], n["active"], n["secure"], n["firm"]) for n in w] == [("Casa", True, True, False), ("Bar: ospiti", False, False, False), ("Ufficio", False, True, True)])
ok("schermo: solo ingrandimenti che vengono interi", z.scales(1920, 1080) == [1, 1.2, 1.25, 1.333333, 1.5, 1.6, 1.666667] and 2 in z.scales(2880, 1800))
ok("schermo: regola per Hyprland", z.rule("DP-1", {"w": 1920.0, "h": 1080.0, "hz": 59.95, "scale": 1.25, "turn": 1.0}) == "DP-1,1920x1080@59.95,auto,1.25,transform,1")
ok("schermo: frequenze dalla più alta", z.modes(["1280x720@60.00Hz", "1920x1080@60.00Hz", "1920x1080@144.00Hz"])[0] == {"w": 1920, "h": 1080, "hz": [144.0, 60.0], "scales": z.scales(1920, 1080)})
z.a_tastiera("layout", "it", "mac"); z.a_tastiera("sensitivity", 0.35); z.a_tastiera("kb_layout", "it\nexec = rm"); z.a_schermo("keep", "DP-1", {"w": 1920, "h": 1080, "hz": 60, "scale": 1, "turn": 0})
c = open(z.HYPR).read(); ok("impostazioni: file per Hyprland, senza intrusi", all(x in c for x in ("input:kb_layout = it\n", "input:kb_variant = mac\n", "input:sensitivity = 0.35\n", "monitor = DP-1,1920x1080@60,auto,1\n")) and "rm" not in c)
fake = "import getpass,sys\na=getpass.getpass('Current password: ')\nif a!='vecchia': print('Authentication token manipulation error'); sys.exit(10)\nb=getpass.getpass('New password: ')\nif len(b)<8: print('BAD PASSWORD: too short'); sys.exit(10)\nsys.exit(getpass.getpass('Retype new password: ')!=b)"
f = lambda o, n: z.passwd(o, n, (sys.executable, "-c", fake))
ok("password: cambia", f("vecchia", "nuova-lunga") == ""); ok("password: attuale sbagliata", "attuale" in f("no", "nuova-lunga")); ok("password: troppo corta", "semplice" in f("vecchia", "abc"))
# chiavette e dischi: cosa si mostra e cosa no
import importlib.machinery
ld = importlib.machinery.SourceFileLoader("dischi", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/local/bin/orbita-dischi")); sp = importlib.util.spec_from_loader("dischi", ld); di = importlib.util.module_from_spec(sp); ld.exec_module(di)
D = lambda n, kids=(), **k: dict({"name": n, "type": "disk", "size": 32 * 10**9, "children": list(kids)}, **k)
C = lambda n, fs=None, **k: dict({"name": n, "type": "part", "size": 10**9, "fstype": fs, "uuid": n}, **k)
T = lambda *l, out=(): di.tree(l, seq=lambda n: "7", out=out, space=False)
EFI = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
ok("dischi: il disco del sistema non compare, nemmeno su USB", T(D("sda", [C("sda1", "vfat", mountpoint="/boot/efi"), C("sda2", "ext4", mountpoint="/")], tran="usb"), D("nvme0n1", [C("nvme0n1p1", "ntfs")], tran="nvme", hotplug=True)) == [])
x = T(D("sdb", [C("sdb1", "vfat", parttype=EFI, label="EFI"), C("sdb2", "exfat", label="Musica")], tran="usb", rm=True))[0]
ok("dischi: la parte di servizio EFI non si vede", (x["nome"], x["tipo"], x["stato"], len(x["parti"])) == ("Musica", "chiavetta", "chiusa", 1))
x = T(D("sdb", [C("sdb1", "iso9660", label="Debian"), C("sdb2", "vfat", parttype="0xef")], fstype="iso9660", label="Debian", uuid="u", tran="usb", rm=True))[0]
ok("dischi: chiavetta fatta da una ISO, una volta sola", [v["dev"] for v in x["parti"]] == ["/dev/sdb"])
ok("dischi: senza partizioni", T(D("sdb", fstype="vfat", label="FOTO", tran="usb", rm=True))[0]["nome"] == "FOTO")
ok("dischi: vuota, Mac e protetta si dicono", [T(D("sdb", k, tran="usb", rm=True))[0]["stato"] for k in ([], [C("sdb1", "apfs")], [C("sdb1", "BitLocker")])] == ["vuota", "mac", "protetta"])
R = lambda n, **k: D(n, **dict(dict(size=0, tran="usb", rm=True, vendor="Generic ", model="USB  SD Reader", hctl="1:0:0:0"), **k))
ok("dischi: lettore senza scheda si vede e si spiega", [(d["stato"], d["tipo"], d["nome"], d["marca"]) for d in T(R("sda"))] == [("lettore", "scheda", "Lettore di schede", "USB SD Reader")])
ok("dischi: quattro fessure vuote contano una", len(T(*[R("sd" + c, hctl="1:0:0:%d" % i) for i, c in enumerate("abcd")])) == 1)
ok("dischi: con una scheda dentro le altre fessure spariscono", [d["disco"] for d in T(R("sda"), R("sdb", size=8 * 10**9, children=[C("sdb1", "vfat")], hctl="1:0:0:1"))] == ["sdb"])
ok("dischi: il lettore vuoto resta lo stesso", len({di.tree([R("sda")], seq=lambda n, q=q: q, space=False)[0]["id"] for q in "78"}) == 1)
ok("dischi: vuoti non USB non compaiono", T(R("sr0", tran="sata")) == [])
ok("dischi: scheda, disco esterno", [T(d)[0]["tipo"] for d in (D("mmcblk0", [C("mmcblk0p1", "exfat")]), D("sdb", tran="usb", model="SD Card Reader", rm=True), D("sdb", [C("sdb1", "ntfs")], tran="usb"))] == ["scheda", "scheda", "disco"])
ok("dischi: espulsa resta espulsa finché non si stacca", T(D("sdb", [C("sdb1", "vfat")], tran="usb", rm=True), out=["sdb-7"])[0]["stato"] == "espulsa" and T(D("sdb", [C("sdb1", "vfat")], tran="usb", rm=True), out=["sdb-6"])[0]["stato"] == "chiusa")
# ritocca
sp = importlib.util.spec_from_file_location("foglio", A + "/foglio.py"); fo = importlib.util.module_from_spec(sp); sp.loader.exec_module(fo)
im = fo.QImage(400, 300, fo.QImage.Format.Format_RGB32); im.fill(0xffffffff); [im.setPixel(x, y, 0xff000000) for x in range(200) for y in range(300) if x % 2]; im.save(J("f.png")); g = fo.Foglio(); g.open(J("f.png"))
M = lambda k, *p, t="": g.add({"k": k, "c": "#ff0000", "w": 4, "pts": [list(q) for q in p], "t": t})
M("nascondi", (0, 0), (200, 300)); M("riquadro", (250, 50), (350, 150)); r = g.result()
ok("ritocca: nascondi cancella davvero", 100 < fo.QColor(r.pixel(101, 100)).red() < 155 and r.pixel(100, 100) == r.pixel(101, 100)); ok("ritocca: riquadro", fo.QColor(r.pixel(300, 50)) == fo.QColor("red"))
M("ritaglia", (240, 40), (360, 160)); M("ritaglia", (0, 0), (3, 3)); q = g.save(); r = fo.QImage(q)
ok("ritocca: ritaglia e salva a parte", (r.width(), r.height()) == (120, 120) and os.path.basename(q) == "f ritoccata.png" and fo.QImage(J("f.png")).width() == 400 and not g.dirty)
ok("ritocca: non sovrascrive", os.path.basename(g.save()) == "f ritoccata 2.png"); g.undo(); ok("ritocca: annulla il ritaglio", g.imgWidth == 400 and g.dirty)
open(J("crlf.txt"), "wb").write(b"a\r\nb\r\n"); r = s.load(J("crlf.txt")); s.save(J("crlf.txt"), r["text"]); ok("non cambia gli a capo", open(J("crlf.txt"), "rb").read() == b"a\r\nb\r\n")
# elenchi nelle note: a capo continua, un punto vuoto chiude, il pulsante mette e toglie
from PySide6.QtTest import QTest
from PySide6.QtQuick import QQuickItem
nl = s.newNote(); s.save(nl, "Spesa\n- pane"); s.remember("note", nl); en = m.QQmlApplicationEngine(); en.rootContext().setContextProperty("Sys", s); en.load(QUrl.fromLocalFile(A + "/Note.qml")); wn = en.rootObjects()[0]
def cerca(x):
    if x.property("cursorPosition") is not None and x.property("text") == "Spesa\n- pane": return x
    return next((r for c in x.childItems() if (r := cerca(c))), None)
te = cerca(wn.contentItem()); te.forceActiveFocus(); te.setProperty("cursorPosition", 12)
inv = lambda: QTest.keyClick(wn, Qt.Key.Key_Return); inv(); ok("note: a capo continua l'elenco", te.property("text") == "Spesa\n- pane\n- "); inv(); ok("note: il punto vuoto lo chiude", te.property("text") == "Spesa\n- pane\n")
te.setProperty("cursorPosition", 9); wn.elenco(); ok("note: il pulsante toglie il punto", te.property("text") == "Spesa\npane\n"); wn.elenco(); ok("note: e lo rimette", te.property("text") == "Spesa\n- pane\n"); wn.close(); os.remove(nl)
# ── si salva tutto da solo ──
s.remember("calcolatrice", "")        # riparte da zero: quella di prima può essersi già salvata da sola
e1 = m.QQmlApplicationEngine(); e1.rootContext().setContextProperty("Sys", s); e1.load(QUrl.fromLocalFile(A + "/Calcolatrice.qml")); w = e1.rootObjects()[0]
K("AC", "2", "+", "2", "="); K("AC", "7", "+"); n = len(T()); w.keep(); e2 = m.QQmlApplicationEngine(); e2.rootContext().setContextProperty("Sys", s); e2.load(QUrl.fromLocalFile(A + "/Calcolatrice.qml")); w2 = e2.rootObjects()[0]; w = w2
ok("calcolatrice: riparte da dov'era", w2.property("expr") == "7+" and w2.property("tape").toVariant() == [{"e": "2+2=", "r": "4"}])
v = J("vers.txt"); open(v, "w").write("prima stesura"); s.save(v, "prima stesura, seconda"); s.save(v, "terza"); vs = s.versions(v)
ok("versioni: tiene com'era", [x["text"] for x in vs] == ["prima stesura"]); s.save(v, "lungo " * 30); s.save(v, "x"); ok("versioni: subito, se sparisce più di metà", s.versions(v)[0]["text"] == "lungo " * 30)
ok("versioni: solo mie", os.stat(m.VERS).st_mode & 0o077 == 0); os.remove(v); ok("salvare un file nuovo", s.save(v, "ok") and open(v).read() == "ok")
g.open(J("f.png")); k0 = len(g._marks); M("riquadro", (10, 10), (50, 50)); g2 = fo.Foglio(); g2.open(J("f.png")); ok("ritocca: la bozza si ritrova", g2.resumed and len(g2._marks) == k0 + 1 and g2.dirty)
g2.save(); g3 = fo.Foglio(); g3.open(J("f.png")); ok("ritocca: salvata la foto, la bozza sparisce", not g3.resumed and not g3._marks)
M("riquadro", (10, 10), (60, 60)); i_ = fo.QImage(40, 40, fo.QImage.Format.Format_RGB32); i_.fill(0); i_.save(J("f.png")); g4 = fo.Foglio(); g4.open(J("f.png")); ok("ritocca: foto cambiata, niente bozza vecchia", not g4._marks)
nn = s.newNote(); s.save(nn, "Ultima"); p = J("Documenti", "Note", "zz.txt"); s.save(p, "Vecchia"); os.utime(p, (1, 1)); s.remember("note", p); e3 = m.QQmlApplicationEngine(); e3.rootContext().setContextProperty("Sys", s); e3.load(QUrl.fromLocalFile(A + "/Note.qml")); ok("note: riapre l'ultima guardata", e3.rootObjects()[0].property("path") == p)
# sessione: comando di ogni finestra e posizioni
import importlib.machinery, json; se = importlib.machinery.SourceFileLoader("se", A + "/../../../local/bin/orbita-sessione").load_module()
os.makedirs(J("run", "orbita-app")); se.RUN = J("run"); open(J("run", "orbita-app", "12"), "w").write(J("a")); os.makedirs(J(".local/share/applications"), exist_ok=True)
open(J(".local/share/applications/org.prova.Uno.desktop"), "w").write("[Desktop Entry]\nName=Uno\nStartupWMClass=UnoWin\nExec=uno --a %U\n[Desktop Action x]\nExec=no\n"); se.HOME = H
W = lambda c, pid=1, **k: dict({"class": c, "pid": pid, "at": [100, 80], "size": [700, 500], "workspace": {"id": 1, "name": "1"}, "focusHistoryID": 0, "fullscreen": 0, "address": "0x" + c + str(pid)}, **k)
ok("sessione: File torna nella sua cartella", se.command(W("orbita-file", 12)) == (["orbita-app", "file", J("a")], H)); ok("sessione: programma dal suo .desktop", se.command(W("UnoWin"))[0] == ["uno", "--a"])
ok("sessione: finestrelle no", se.command(W("pavucontrol")) is None and se.command(W("setup.exe")) is None and se.command(W("mai-visto")) is None)
finestre = [W("orbita-file", 12), W("UnoWin", 3), W("UnoWin", 3, address="0xb"), W("orbita-note", 5, workspace={"id": -98, "name": "special:ridotte"})]
se.ask = lambda q: finestre if q == "clients" else [{"x": 0, "y": 0, "width": 1920, "height": 1080, "scale": 1}]
l = se.look(); ok("sessione: elenco", len(l) == 3 and [x["ridotta"] for x in l if x["classe"] == "orbita-note"] == [True]); se.STATE = J("st"); se.FILE = J("st", "s.json"); se.save(l); ok("sessione: si salva e si rilegge", se.load() == l and os.stat(se.FILE).st_mode & 0o077 == 0)
c = []; se.hypr = lambda q: c.append(q) or ""; se.place(dict(l[0], x=5000, y=20, w=3000, h=400), "0x1", {"x": 0, "y": 0, "width": 1920, "height": 1080, "scale": 1}); ok("sessione: non finisce fuori dallo schermo", "exact 1900 400" in c[0] and "exact 1760 34" in c[1])
open(se.FILE, "w").write("{rotto"); ok("sessione: file rovinato, si riparte da zero", se.load() == [])
print("Risultato:", "tutto bene" if not bad else f"{bad} male"); sys.stdout.flush(); os._exit(bad > 0)
