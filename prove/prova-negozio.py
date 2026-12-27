"""Prova e fotografa Negozio e Monitor con un catalogo finto e un flatpak finto.   python -B prove/prova-negozio.py USCITA caso [scuro] [LxA]"""
import glob, gzip, importlib.util, os, shutil, sys, tempfile, time
OUT, CASO, *ARG = sys.argv[1:]; dark = "scuro" in ARG; mis = next((a for a in ARG if "x" in a), "")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); A = os.path.abspath(R + "/usr/lib/orbita/app")
H = tempfile.mkdtemp(); os.makedirs(H + "/.config/orbita"); os.makedirs(H + "/run"); os.makedirs(H + "/bin")
os.environ.update(HOME=H, QT_QPA_PLATFORM=os.environ.get("PIATTA", "offscreen"), XDG_RUNTIME_DIR=H + "/run", PATH=H + "/bin:" + os.environ["PATH"], XDG_CACHE_HOME=H + "/.cache")
open(H + "/.config/orbita/tema-app", "w").write("scuro" if dark else "chiaro"); open(H + "/.config/orbita/lingua", "w").write("it")
# catalogo: scritto come quello di Flathub (nomi con la lingua, descrizioni miste, fotografie, valori)
import platform
G = f"{H}/.local/share/flatpak/appstream/flathub/{platform.machine()}/active"; os.makedirs(G + "/icons/128x128")
IC = sorted(glob.glob(R + "/usr/share/icons/hicolor/scalable/apps/*.svg")); FINTE = [("org.blender.Blender", "Blender", "Crea in tre dimensioni", "Graphics"), ("com.spotify.Client", "Spotify", "Milioni di canzoni", "AudioVideo"), ("org.kde.krita", "Krita", "Dipingi al computer", "Graphics"), ("org.gimp.GIMP", "GIMP", "Ritocca le fotografie", "Graphics"),
    ("org.videolan.VLC", "VLC", "Riproduce qualsiasi video", "AudioVideo"), ("com.valvesoftware.Steam", "Steam", "I tuoi giochi, su ogni computer", "Game"), ("org.telegram.desktop", "Telegram", "Messaggi veloci", "Network"), ("net.supertuxkart.SuperTuxKart", "SuperTuxKart", "Corse con i go-kart", "Game"), ("org.stellarium.Stellarium", "Stellarium", "Il cielo di stanotte", "Education")]
FINTE += [(f"org.prova.App{i}", f"Applicazione {i}", "Una frase abbastanza lunga da finire su due righe, come capita con quelle vere", "Office" if i % 2 else "Game") for i in range(70)]
x = ['<?xml version="1.0"?><components version="0.14" origin="flathub">']
for i, n, f, c in FINTE:
    x.append(f'<component type="desktop-application"><id>{i}</id><name>{n}</name><name xml:lang="ru">Другое</name><summary>English words</summary><summary xml:lang="it">{f}</summary><description><p>Hello</p><p xml:lang="it">{n} serve a fare questo e quello.</p><ul><li>One</li></ul><ul xml:lang="it"><li>Primo punto</li></ul></description>'
             f'<developer id="d"><name>Autori di {n}</name></developer><icon type="cached" width="128" height="128">{i}.png</icon><categories><category>{c}</category></categories><project_license>GPL-3.0-or-later</project_license><url type="homepage">https://esempio.example</url>'
             f'<releases><release version="4.2" timestamp="1"/></releases><bundle type="flatpak" runtime="r">app/{i}/x86_64/stable</bundle><custom><value key="flathub::verification::verified">true</value></custom></component>')
x += ['<component type="runtime"><id>org.no.Runtime</id></component>', "</components>"]; gzip.open(G + "/appstream.xml.gz", "wt", encoding="utf-8").write("\n".join(x))
open(H + "/bin/flatpak", "w").write(r'''#!/bin/bash
S=$HOME/inst; touch $S; echo "$*" >> $HOME/chiamate
case "$1" in
 list) while read -r i; do [ -n "$i" ] && printf '%s\tuser\t120.4\xc2\xa0MB\tNome %s\n' "$i" "$i"; done < $S;;
 remote-ls) echo org.gimp.GIMP;;
 install) i=${@: -1}; [ "$i" = org.prova.App1 ] && { echo "error: Could not resolve host dl.flathub.org"; exit 1; }
   for k in 1 2; do for p in 5 40 80 100; do printf '\rInstalling %s/2… ███ %s%%  1,2 MB/s' $k $p; sleep .2; done; done; echo "$i" >> $S;;
 uninstall) i=${@: -1}; grep -v "^$i$" $S > $S.n; mv $S.n $S;;
 update) sleep .2;;
esac
'''); os.chmod(H + "/bin/flatpak", 0o755); open(H + "/inst", "w").write("org.gimp.GIMP\norg.videolan.VLC\n")
sp = importlib.util.spec_from_file_location("app", A + "/orbita-app.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
from PySide6.QtCore import QUrl, Qt, QMetaObject, qInstallMessageHandler
from PySide6.QtGui import QFontDatabase, QIcon, QPixmap, QGuiApplication
avvisi = []; qInstallMessageHandler(lambda t, c, s: avvisi.append(s) if "propagateSizeHints" not in s else None)
app = m.QGuiApplication([])
for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True): QFontDatabase.addApplicationFont(f)
shutil.copytree(R + "/usr/share/icons/hicolor", H + "/icone/hicolor"); QIcon.setThemeSearchPaths([H + "/icone"]); QIcon.setThemeName("hicolor")
import subprocess
ps = [QIcon(f).pixmap(128, 128) for f in IC]
if ps[0].isNull(): ps = [QPixmap(p) for p in sorted(glob.glob(A + "/ui/3d/*.png"))[::4]]
for k, (i, *_) in enumerate(FINTE): ps[k % len(ps)].save(f"{G}/icons/128x128/{i}.png")
nome = "monitor" if CASO.startswith("monitor") else "negozio"
sm = importlib.util.spec_from_file_location(nome, f"{A}/{nome}.py"); mod = importlib.util.module_from_spec(sm); sm.loader.exec_module(mod)
s = m.Sys([]); e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", s)
x = mod.Monitor() if nome == "monitor" else mod.Negozio(); e.rootContext().setContextProperty("Mon" if nome == "monitor" else "Neg", x)
e.load(QUrl.fromLocalFile(f"{A}/{nome.capitalize()}.qml"))
if not e.rootObjects(): print("NON SI APRE", *avvisi[:6], sep="\n"); os._exit(2)
w = e.rootObjects()[0]
if mis: w.setWidth(int(mis.split("x")[0])); w.setHeight(int(mis.split("x")[1]))
male = 0
def gira(t, fino=None):
    k = time.time()
    while time.time() - k < t and not (fino and fino()): app.processEvents(); time.sleep(.005)
    return bool(fino and fino())
def ok(n, c):
    global male
    if not c: male += 1; print("MALE", n)
def scatta(n): gira(.6); w.grabWindow().save(f"{OUT}/{n}{'-scuro' if dark else ''}{'-' + mis if mis else ''}.png")
if nome == "negozio":
    ok("catalogo", gira(12, lambda: x.stato == "pronto")); ok("quante", len(x._app) == len(FINTE)); ok("installate", gira(5, lambda: set(x.installate) == {"org.gimp.GIMP", "org.videolan.VLC"})); ok("nuove", gira(5, lambda: x.nuove == ["org.gimp.GIMP"]))
    b = x.una("org.blender.Blender"); ok("lingua", b["frase"] == "Crea in tre dimensioni" and b["testo"] == "Blender serve a fare questo e quello.\n\n• Primo punto"); ok("chi", b["chi"] == "Autori di Blender" and b["vera"] and b["libera"] and b["versione"] == "4.2")
    ok("cerca", x.cerca("vlc", "", 9)[0]["id"] == "org.videolan.VLC" and x.cerca("canzoni", "", 9)[0]["nome"] == "Spotify" and x.cerca("zzz", "", 9) == [] and all("giochi" in a["reparti"] for a in x.cerca("", "giochi", 99)))
    ok("avanza", mod.avanza("Installing 1/2… 40%", 0) == .2 and mod.avanza("Installing 2/2… 50%", .2) == .75 and mod.avanza("bo", .3) == .3)
    sf = sorted(glob.glob(R + "/usr/share/**/*.jpg", recursive=True) + glob.glob(R + "/usr/share/backgrounds/**/*.png", recursive=True))
    V = os.environ.get("VERI")
    if V:
        import json, re
        ORD = {k: n for n, k in enumerate(mod.NOTE)}; x._app = sorted(({"id": d["id"], "nome": d["nome"], "frase": d["frase"], "chi": d["chi"], "icona": f"{V}/{d['id']}.png", "foto": [f"file://{V}/{f}" for f in d["foto"]], "versione": d["ver"], "sito": "https://esempio.example", "vera": d["vera"],
            "testo": re.sub(r"<[^>]+>", "", re.sub(r"\s+", " ", d["testo"]).replace("</p>", "\n\n").replace("<li>", "• ").replace("</li>", "\n")).strip(),
            "libera": "ropriet" not in d["lic"] and "LicenseRef" not in d["lic"], "parole": "", "reparti": [k for k, v in mod.REPARTI.items() if set(d["cat"]) & v]} for d in json.load(open(V + "/app.json"))), key=lambda a: ORD.get(a["id"], 999))
        x._stato = "carico"; x.cambiato.emit(); x._stato = "pronto"; x.cambiato.emit()
    elif sf:
        for n, a in enumerate(x._app): a["foto"] = ["file://" + sf[(n + j) % len(sf)] for j in range(4)]
        x._stato = "carico"; x.cambiato.emit(); x._stato = "pronto"; x.cambiato.emit()
    if CASO == "prima": scatta("prima")
    if CASO == "reparto": w.vai("giochi"); scatta("reparto"); w.setProperty("quante", 96)
    if CASO == "scheda": w.setProperty("scheda", x.una("org.kde.krita")); scatta("scheda")
    if CASO == "mie": w.vai("mie"); scatta("mie")
    if CASO == "cerca": w.chiede("cerca zzz"); scatta("cerca")
    if CASO == "installa":
        fin = []; av = []; x.finito.connect(lambda *a: fin.append(a)); x.lavora.connect(lambda *a: av.append(a))
        x.fai("installa", "com.spotify.Client"); x.fai("installa", "org.kde.krita"); x.fai("installa", "com.spotify.Client"); gira(.3); w.vai("casa"); scatta("installa")
        ok("due in fila", gira(8, lambda: len(fin) == 2)); ok("esiti", fin == [("com.spotify.Client", "installa", ""), ("org.kde.krita", "installa", "")]); q = [a[1] for a in av if a[0] == "com.spotify.Client"]; ok("sale", q == sorted(q) and .3 < max(q) <= .99); ok("c'è", "org.kde.krita" in x.installate)
        x.fai("togli", "org.kde.krita"); ok("tolta", gira(5, lambda: len(fin) == 3) and "org.kde.krita" not in x.installate)
        x.fai("aggiorna", "org.gimp.GIMP"); ok("aggiornata", gira(5, lambda: len(fin) == 4) and x.nuove == [])
        x.fai("installa", "org.prova.App3"); gira(.3); x.ferma("org.prova.App3"); ok("fermata", gira(5, lambda: len(fin) == 5) and fin[-1][2] == "fermato")
        x.fai("installa", "org.prova.App1"); ok("rete", gira(5, lambda: len(fin) == 6) and fin[-1][2] == "rete"); scatta("errore")
        x.fai("installa", "--system; rm"); x.fai("rompi", "org.kde.krita"); gira(.4); ok("nomi strani", "rm" not in open(H + "/chiamate").read().split() and "rompi" not in open(H + "/chiamate").read())
else:
    p = subprocess.Popen(["bash", "-c", "exec -a carico python3 -c 'import time\nt=time.time()\nwhile time.time()-t<40: pass'"]); f = subprocess.Popen(["sleep", "61"])
    ok("letto", gira(4, lambda: x.ora.get("memTot", 0) > 1e8)); gira(4.5); d = x.ora; ok("numeri", 0 < d["cpu"] <= 1 and 0 < d["mem"] < 1 and len(d["nuclei"]) == os.cpu_count() and d["discoTot"] > d["disco"] > 0); a = x.app; ok("il più attivo", a[0]["cpu"] > .5 / os.cpu_count()); print("in cima:", a[0]["nome"], round(a[0]["cpu"], 2))
    if CASO == "monitor":
        scatta("monitor"); w.setProperty("per", "mem"); gira(.3); a = x.app; ok("per memoria", a[0]["mem"] >= a[-1]["mem"])
        z = next(b for b in a if any(k.startswith(f"{f.pid}:") for k in b["pid"])); ok("sleep trovato", z["nome"] == "sleep"); mio = z["mio"]; ok("chiude", x.termina(z["id"], False) == mio and (f.wait(3) != 0 if mio else True)); ok("niente a caso", not x.termina("Sistema", True) and not x.termina("non esiste", True))
        t = time.process_time(); [x.leggi() for _ in range(20)]; print("un'occhiata costa", round((time.process_time() - t) * 50, 1), "ms")
    else: scatta(CASO)
    p.kill(); f.poll() is None and f.kill()
v = [a for a in avvisi if ".qml" in a and "Cannot open" not in a]; ok("avvisi " + " | ".join(v[:6]), not v)
print("RISULTATO", CASO, "tutto bene" if not male else f"{male} da sistemare"); os._exit(bool(male))
