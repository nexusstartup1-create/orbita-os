"""Prova e fotografa l'app Giochi con raccolte finte.   python3 -uB prove/prova-giochi.py USCITA caso [scuro] [LxA]"""
import glob, importlib.util, json, os, shutil, sqlite3, struct, sys, tempfile, time
OUT, CASO, *ARG = sys.argv[1:]; dark = "scuro" in ARG; mis = next((a for a in ARG if "x" in a), "")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); A = os.path.abspath(R + "/usr/lib/orbita/app"); H = tempfile.mkdtemp()
for d in ("/.config/orbita", "/run", "/bin", "/.local/share/applications/wine/Programs"): os.makedirs(H + d)
os.environ.update(HOME=H, QT_QPA_PLATFORM=os.environ.get("PIATTA", "offscreen"), XDG_RUNTIME_DIR=H + "/run", PATH=H + "/bin:" + os.environ["PATH"])
open(H + "/.config/orbita/tema-app", "w").write("scuro" if dark else "chiaro"); open(H + "/.config/orbita/lingua", "w").write("it")
def scrivi(p, t): os.makedirs(os.path.dirname(H + p), exist_ok=True); open(H + p, "w").write(t)
for c in ("flatpak", "gio", "qs", "orbita-negozio", "gamemoderun", "mangohud", "orbita-windows", "pkexec"): scrivi("/bin/" + c, f'#!/bin/sh\necho "{c} $* [${{MANGOHUD:-}}]" >> {H}/chiamate\n'); os.chmod(H + "/bin/" + c, 0o755)
if CASO != "vuota":
    S = "/.var/app/com.valvesoftware.Steam/.local/share/Steam"; D2 = H + "/disco due"
    scrivi(S + "/steamapps/libraryfolders.vdf", f'"libraryfolders"\n{{ "0" {{ "path" "{H}{S}" }} "1" {{ "path" "{D2}" }} }}')
    for b, i, n, u in ((S, 10, "Isole di Vetro", 0), (S, 20, "Corsa Notturna", int(time.time()) - 90000), (S, 1628350, "Steam Linux Runtime 3.0", 0), ("/disco due", 30, "L'ultimo Faro", 0), ("/disco due", 40, "Regno di Carta", 0)): scrivi(f"{b}/steamapps/appmanifest_{i}.acf", f'"AppState"\n{{\n "appid" "{i}"\n "name" "{n}"\n "LastPlayed" "{u}"\n}}')
    sf = sorted(glob.glob(R + "/usr/share/backgrounds/**/*.jpg", recursive=True) + glob.glob(R + "/usr/share/backgrounds/**/*.png", recursive=True))
    for k, i in enumerate((10, 20)):
        if sf: os.makedirs(f"{H}{S}/appcache/librarycache/{i}", exist_ok=True); shutil.copy(sf[k % len(sf)], f"{H}{S}/appcache/librarycache/{i}/library_600x900.jpg")
    B = "/.var/app/com.heroicgameslauncher.hgl/config/heroic"; scrivi(B + "/legendaryConfig/legendary/installed.json", json.dumps({"Fenice": {"title": "Fenice", "is_dlc": False}, "Ext": {"title": "Mappa in più", "is_dlc": True}})); scrivi(B + "/gog_store/installed.json", json.dumps({"installed": [{"appName": "1207"}, {"appName": "x;rm"}]})); scrivi(B + "/store_cache/gog_library.json", json.dumps({"games": [{"app_name": "1207", "title": "Tre Lune"}]}))
    L = H + "/.var/app/net.lutris.Lutris/data/lutris"; os.makedirs(L); db = sqlite3.connect(L + "/pga.db"); db.execute("create table games(id integer, slug text, name text, installed int, lastplayed int)"); db.executemany("insert into games values(?,?,?,?,?)", [(1, "torre", "La Torre", 1, 5), (2, "no", "Non installato", 0, 0)]); db.commit(); db.close()
    E_ = lambda n, c="Game;", x="gioco", i="orbita-calcolatrice": f"[Desktop Entry]\nType=Application\nName={n}\nExec={x}\nIcon={i}\nCategories={c}\n"
    scrivi("/.local/share/applications/net.supertuxkart.SuperTuxKart.desktop", E_("SuperTuxKart")); scrivi("/.local/share/applications/scritto.desktop", E_("Editor", "Office;")); scrivi("/.local/share/applications/Collegamento.desktop", E_("Doppione", x="steam steam://rungameid/10")); scrivi("/.local/share/flatpak/exports/share/applications/org.prova.Scacchi.desktop", E_("Scacchi", "Game;BoardGame;", "flatpak run org.prova.Scacchi", "orbita-note"))
    scrivi("/.local/share/applications/wine/Programs/Labirinto.desktop", E_("Labirinto", "")); scrivi("/.local/share/applications/wine/Programs/Uninstall.desktop", E_("Uninstall Labirinto", "")); os.makedirs(H + "/.local/share/flatpak/app/com.valvesoftware.Steam")
sp = importlib.util.spec_from_file_location("app", A + "/orbita-app.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
from PySide6.QtCore import QUrl, qInstallMessageHandler
from PySide6.QtGui import QFontDatabase, QIcon
avvisi = []; qInstallMessageHandler(lambda t, c, s: avvisi.append(s) if "propagateSizeHints" not in s else None); app = m.QGuiApplication([])
for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True): QFontDatabase.addApplicationFont(f)
shutil.copytree(R + "/usr/share/icons/hicolor", H + "/icone/hicolor"); QIcon.setThemeSearchPaths([H + "/icone"]); QIcon.setThemeName("hicolor")
sm = importlib.util.spec_from_file_location("giochi", A + "/giochi.py"); mod = importlib.util.module_from_spec(sm); sm.loader.exec_module(mod)
PADS = [{"js": "js9", "nome": "DualSense Wireless Controller", "carica": 72, "incarica": False, "filo": False, "id": 0, "noto": CASO != "controller-nuovo", "mio": False, "scritte": ["✕", "○", "□", "△"] if CASO != "controller-nuovo" else [""] * 4}]
if CASO.startswith("controller"): mod.pads = lambda: PADS if CASO != "controller-no" else []
s = m.Sys([]); e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", s); x = mod.Giochi(); e.rootContext().setContextProperty("Gio", x); e.load(QUrl.fromLocalFile(A + "/Giochi.qml"))
if not e.rootObjects(): print("NON SI APRE", *avvisi[:6], sep="\n"); os._exit(2)
w = e.rootObjects()[0]; male = 0
if mis: w.setWidth(int(mis.split("x")[0])); w.setHeight(int(mis.split("x")[1]))
def gira(t, fino=None):
    k = time.time()
    while time.time() - k < t and not (fino and fino()): app.processEvents(); time.sleep(.005)
    return bool(fino and fino())
def ok(n, c):
    global male
    if not c: male += 1; print("MALE", n)
def scatta(n): gira(.8); w.grabWindow().save(f"{OUT}/{n}{'-scuro' if dark else ''}{'-' + mis if mis else ''}.png")
chiamate = lambda: mod.leggi(H + "/chiamate")
ok("letta", gira(6, lambda: x.pronto)); ok("sistema", gira(6, lambda: "scheda" in x.sistema))
if CASO == "libreria":
    n = [g["nome"] for g in x.giochi]; ok("tutti e solo i giochi " + str(n), sorted(n) == sorted(["Isole di Vetro", "Corsa Notturna", "L'ultimo Faro", "Regno di Carta", "Fenice", "Tre Lune", "La Torre", "SuperTuxKart", "Scacchi"])); ok("prima il più recente", n[0] == "Corsa Notturna")
    ok("copertina", x.giochi[0]["copertina"].endswith("20/library_600x900.jpg")); ok("windows", [g["nome"] for g in x.daWindows] == ["Labirinto"]); ok("steam c'è", x.negozi[0]["ci"] and not x.negozi[1]["ci"]); scatta("libreria")
    x.aggiungi(x.daWindows[0]["id"], True); ok("aggiunto", "Labirinto" in [g["nome"] for g in x.giochi]); ok("si ricorda", x.daWindows[0]["id"] in json.load(open(mod.CONF))["aggiunti"])
    x.scegli("contatore", True)
    for i, atteso in (("steam:30", "flatpak run com.valvesoftware.Steam steam://rungameid/30 []"), ("heroic:1207", "heroic://launch/gog/1207"), ("lutris:1", "lutris:rungameid/1"), ("app:net.supertuxkart.SuperTuxKart", "gamemoderun gio launch"), ("app:org.prova.Scacchi", "\ngio launch"), ("win:Programs/Labirinto.desktop", "gamemoderun orbita-windows --avvia")): ok("parte " + i, x.avvia(i) and gira(3, lambda: atteso in chiamate()))
    ok("contatore solo dove si può", "SuperTuxKart.desktop [1]" in chiamate()); ok("mai inventati", not x.avvia("steam:999") and next(g for g in x.giochi if g["nome"] == "Labirinto")["ultima"] > time.time() - 60); ok("niente nomi strani", "rm" not in "".join(g["id"] for g in x.giochi))
    x.scegli("auto", False); ok("auto alla scrivania", gira(3, lambda: "modoOpzione gioco auto false" in chiamate())); x.negozio("net.lutris.Lutris"); ok("manda al Negozio", gira(3, lambda: "orbita-negozio app net.lutris.Lutris" in chiamate()))
    # con il controller: giù, destra, A
    gira(.2); w.requestActivate(); gira(.2); w.setProperty("partito", ""); w.muovi(0, 1); w.muovi(1, 0); ok("si sposta", w.property("scelto") == 1); scatta("scelto")
    w.setProperty("parole", "lune"); gira(.2); ok("cerca", len(w.property("visti").toVariant() if hasattr(w.property("visti"), "toVariant") else w.property("visti")) == 1)
if CASO == "vuota": ok("vuota", x.giochi == []); scatta("vuota")
if CASO == "prestazioni": w.setProperty("pagina", "prestazioni"); scatta("prestazioni")
if CASO == "vero":       # dal kernel alla pagina: serve prova-controller.sh, che ha i privilegi
    d = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "prova-controller.py")).read(); g = {"fcntl": __import__("fcntl"), "os": os, "struct": struct}; exec(d[d.index("class Finto"):d.index("def gira")], g)
    U = (0, 255, 128); fin = g["Finto"]("DualSense Wireless Controller", 5, 0x54c, 0xce6, 0x8100, range(0x130, 0x13f), {0: U, 1: U, 2: (0, 255, 0), 3: U, 4: U, 5: (0, 255, 0), 16: (-1, 1, 0), 17: (-1, 1, 0)}); val = lambda k: (lambda t: t.toVariant() if hasattr(t, "toVariant") else t)(w.property("tasti")).get(k, 0)
    x.attiva(True); ok("compare", gira(4, lambda: len(x.pad) == 1)); ok("ha un nome e i simboli", x.pad[0]["nome"] == "PS5 Controller" and x.pad[0]["scritte"][0] == "✕"); fin.ev(1, 0x130, 1); fin.ev(3, 0, 255); ok("arriva alla pagina", gira(1, lambda: val("a") == 1 and val("lx") > .9))
    fin.ev(1, 0x130, 0); fin.ev(3, 0, 128); ok("si spegne", gira(1, lambda: not val("a"))); w.setProperty("pagina", "controller"); x.insegna(x.pad[0]["id"]); ok("comincia la lezione", gira(1, lambda: w.property("impara") is True)); x.smetti(); ok("si annulla", gira(1, lambda: w.property("impara") is False)); fin.via(); ok("sparisce", gira(4, lambda: x.pad == []))
if CASO.startswith("controller"):
    w.setProperty("pagina", "controller"); p = mod.Pad.__new__(mod.Pad); mod.QObject.__init__(p); p.v = {}; p.assi = [0, 1, 2, 3, 4, 5, 16, 17]; p.tasti = [0x130, 0x131, 0x133, 0x134, 0x136, 0x137, 0x13a, 0x13b, 0x13c, 0x13d, 0x13e]; p.nomi = dict(mod.ASSI)
    ev = lambda t, n, v: struct.pack("<IhBB", 1, v, t, n); p.capisci(ev(0x81, 0, 0) + ev(1, 0, 1) + ev(2, 0, 20000) + ev(2, 1, -26000) + ev(2, 5, 32767) + ev(2, 7, -32767) + ev(2, 3, 900) + ev(1, 60, 1) + b"xx")
    ok("capisce i tasti " + str(p.v), p.v["a"] == 1 and p.v["lx"] > .6 and p.v["ly"] < -.7 and p.v["zr"] == 1 and p.v["cy"] == -1 and p.v["rx"] == 0 and len(p.v) == 6)
    if CASO == "controller": x.premuti.emit(p.v)
    if CASO == "controller-lezione": x._sdl.passo = {"i": 0, "n": 11}; x.lezioneCambiata.emit(); gira(.3)
    scatta(CASO)
v = [a for a in avvisi if ".qml" in a and "Cannot open" not in a]; ok("avvisi " + " | ".join(v[:6]), not v)
print("RISULTATO", CASO, "tutto bene" if not male else f"{male} da sistemare"); os._exit(bool(male))
