"""Accessibilità: le app di Orbita usate solo con la tastiera, e quello che un lettore di schermo ne vede.   nel contenitore: python3 -B prove/prova-accesso.py"""
import os, sys, tempfile, time, importlib.util
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software"); H = tempfile.mkdtemp(); os.environ["HOME"] = H; os.environ["XDG_RUNTIME_DIR"] = H; os.makedirs(H + "/.config/orbita"); os.makedirs(H + "/bin"); os.environ["PATH"] = H + "/bin:" + os.environ["PATH"]
sys.path.insert(0, "/usr/lib/orbita/app"); s_ = importlib.util.spec_from_file_location("app", "/usr/lib/orbita/app/orbita-app.py"); m = importlib.util.module_from_spec(s_); s_.loader.exec_module(m)
from PySide6.QtCore import Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QAccessible
from PySide6.QtTest import QTest
import sistema
app = m.QGuiApplication([]); male = 0; guai = []; qInstallMessageHandler(lambda t, c, x: guai.append(x) if ".qml" in x and "propagate" not in x else None)
def ok(t, c, e=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {e}"), flush=True)
def gira(x=.15):
    f = time.time() + x
    while time.time() < f: app.processEvents(); time.sleep(.004)
B = '''import QtQuick
import "file:///usr/lib/orbita/app/ui"
Window { id: w; width: 700; height: 600; visible: true; property string fatto: ""; property bool acc: false; property alias chiedi: ask; property alias menu: mn; property alias campo: f
  Column { Btn { text: "Salva"; onClicked: w.fatto += "B" } IconBtn { icon: "plus"; tip: "Aggiungi"; onClicked: w.fatto += "I" }
    Line { width: 500; title: "Contrasto alto"; sub: "spiega"; Toggle { on: w.acc; onToggled: v => w.acc = v } }
    Line { width: 500; title: "Lingua"; Pick { menu: mn; value: 1; options: [[1, "uno"], [2, "due"]]; onPicked: v => w.fatto += "P" + v } }
    VoceLato { width: 200; testo: "Rete"; onClicked: w.fatto += "V" } Btn { text: "Spento"; enabled: false } Field { id: f; hint: "Cerca" } }
  Menu { id: mn } Ask { id: ask } }'''
open(H + "/b.qml", "w").write(B); S = m.Sys([]); e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", S); e.load(QUrl.fromLocalFile(H + "/b.qml"))
if not e.rootObjects(): print("\n".join(guai)); sys.exit(1)
w = e.rootObjects()[0]; w.requestActivate(); QTest.qWaitForWindowExposed(w); QAccessible.setActive(True); gira(); K = Qt.Key
e.globalObject().setProperty("w_", e.newQObject(w))
def J(x):
    r = e.evaluate(x); r.isError() and print("JS", r.toString()); return r.toVariant()
def k(x, mod=Qt.KeyboardModifier.NoModifier): QTest.keyClick(w, x, mod); gira(.03)
def qui():
    i = QAccessible.queryAccessibleInterface(w.activeFocusItem()) if w.activeFocusItem() else None; return (i.text(QAccessible.Text.Name), i.role()) if i else None
R = QAccessible.Role; giro = []
for _ in range(6): k(K.Key_Tab); giro.append(qui())
ok("Tab passa da tutto quello che si preme, e salta quello spento", giro == [("Salva", R.Button), ("Aggiungi", R.Button), ("Contrasto alto", R.CheckBox), ("Lingua, uno", R.ComboBox), ("Rete", R.PageTab), ("Cerca", R.EditableText)], giro)
for _ in range(5): k(K.Key_Tab, Qt.KeyboardModifier.ShiftModifier)
ok("Maiusc Tab torna indietro", qui() and qui()[0] == "Salva", qui()); k(K.Key_Space); k(K.Key_Tab); k(K.Key_Return); ok("Spazio e Invio premono", w.property("fatto") == "BI", w.property("fatto"))
k(K.Key_Tab); k(K.Key_Space); ok("l'interruttore cambia e lo dice", w.property("acc") and QAccessible.queryAccessibleInterface(w.activeFocusItem()).state().checked)
k(K.Key_Tab); k(K.Key_Space); k(K.Key_Down); k(K.Key_Down); k(K.Key_Return); ok("il menù si usa con le frecce", w.property("fatto") == "BIP2", w.property("fatto")); ok("e ridà il fuoco a chi l'aveva", qui() and qui()[0].startswith("Lingua"), qui())
k(K.Key_Space); k(K.Key_Escape); ok("Esc chiude il menù", not J("w_.menu.visible"))
J("w_.campo.text = 'parola'; w_.campo.input.forceActiveFocus(); w_.campo.input.selectAll(); w_.menu.show(10, 10, [])"); gira(); ok("aprire un menù non perde il testo selezionato", J("w_.campo.input.selectedText") == "parola", J("w_.campo.input.selectedText")); J("w_.menu.chiudi()")
w.setProperty("fatto", ""); J("w_.chiedi.show('Elimino?', 'Non si torna indietro', 'Elimina', null, () => { w_.fatto = 'SI'; })"); gira(); giro = []
for _ in range(4): k(K.Key_Tab); giro.append((qui() or ("?",))[0])
ok("in una domanda Tab resta fra i suoi pulsanti", sorted(set(giro)) == ["Annulla", "Elimina"], giro)
while (qui() or ("",))[0] != "Elimina" and len(giro) < 9: k(K.Key_Tab); giro.append(1)
k(K.Key_Space); ok("e si risponde da tastiera", w.property("fatto") == "SI")
ok("nessun errore nel QML", not guai, guai[:5])
# le scelte della pagina, con programmi finti
for n, t in (("hyprctl", 'echo "$@" >> $HOME/visto; echo "{\\"float\\": 1.25}"'), ("orbita-lettore", '[ "$1" = stato ] && exit 1; echo "lettore $1" >> $HOME/visto'), ("orbita-lente", 'echo "lente $1" >> $HOME/visto')): open(f"{H}/bin/{n}", "w").write("#!/bin/sh\n" + t + "\n"); os.chmod(f"{H}/bin/{n}", 0o755)
p = sistema.p_accesso(); ok("la pagina parte spenta", not (p["contrasto"] or p["fermo"] or p["lettore"]) and p["lente"] == 1.25, p); sistema.a_accesso("contrasto", True); sistema.a_accesso("fermo", True); sistema.a_accesso("lettore", True); sistema.a_accesso("lente", "piu"); p = sistema.p_accesso(); v = open(H + "/visto").read()
ok("contrasto e movimento restano", p["contrasto"] and p["fermo"] and "animations:enabled = false" in open(H + "/.config/hypr/impostazioni.conf").read(), p); ok("lettore e lente partono", "lettore acceso" in v and "lente piu" in v, v); gira(.4); ok("le app aperte cambiano subito", S.property("contrasto"))
sistema.a_accesso("fermo", False); ok("e si torna indietro", "animations" not in open(H + "/.config/hypr/impostazioni.conf").read())
print("RISULTATO accesso", "tutto bene" if not male else f"{male} da sistemare", flush=True); os._exit(bool(male))
