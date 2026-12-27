"""Prove del comando bottega e foto dell'app Progetti, in una casa finta.   python -I prove/prova-bottega.py [CARTELLA per le foto]   (serve PySide6)"""
import glob, importlib.util, json, os, shutil, subprocess, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; H = os.path.realpath(tempfile.mkdtemp()); R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); B = R + "/usr/local/bin/bottega"
os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", NO_COLOR="1", GIT_CONFIG_GLOBAL=H + "/g", GIT_CONFIG_SYSTEM="/dev/null"); bad = 0
open(H + "/g", "w").write("[user]\nname=Prova\nemail=prova@example.invalid\n")
def ok(n, c, d=""):
    global bad; bad += not c; print("  BENE " if c else "  MALE ", n, "" if c else str(d)[-300:])
def b(*a, cwd=H, inp=None): r = subprocess.run([sys.executable, "-I", B, *a], cwd=cwd, capture_output=True, text=True, input=inp, timeout=60); return r.returncode, r.stdout + r.stderr
P = lambda *x: os.path.join(H, "Progetti", *x)
for t in ("web", "python", "node", "c", "go", "rust", "gioco", "vuoto"): r = b("nuovo", t, f"prova {t}" if t == "web" else f"prova-{t}"); ok(f"nuovo {t}", r[0] == 0 and os.path.isdir(P(f"prova {t}" if t == "web" else f"prova-{t}", ".git")), r)
ok("nome già usato: rifiutato", b("nuovo", "c", "prova-c")[0] == 1); ok("nome con barre: rifiutato", b("nuovo", "c", "../x")[0] == 1 and not os.path.exists(H + "/x")); ok("tipo inventato: rifiutato", b("nuovo", "boh", "x")[0] == 1)
r = b("avvia", cwd=P("prova-python")); ok("avvia python", "Ciao, mondo!" in r[1], r); r = b("prova", cwd=P("prova-python")); ok("prova python", r[0] == 0 and "OK" in r[1], r)
if shutil.which("make") and shutil.which("cc"): r = b("avvia", cwd=P("prova-c")); ok("avvia c", "Ciao, mondo!" in r[1], r); r = b("prova", cwd=P("prova-c")); ok("prova c", "ok" in r[1], r)
if shutil.which("npm"): r = b("prova", cwd=P("prova-node")); ok("prova node", r[0] == 0, r)
if shutil.which("cargo"): r = b("prova", cwd=P("prova-rust")); ok("prova rust", r[0] == 0, r)
if shutil.which("go"): r = b("prova", cwd=P("prova-go")); ok("prova go", r[0] == 0, r)
r = b("avvia", cwd=H); ok("cartella qualunque: lo dice", r[0] == 1 and "Non capisco" in r[1], r)
subprocess.run("git add -A && git commit -qm 'Primo passo' && echo x >> main.py", shell=True, cwd=P("prova-python"))
l = json.loads(b("elenco", "--json")[1]); p = next(x for x in l if x["nome"] == "prova-python"); ok("elenco: tutti", len(l) == 8, l); ok("elenco: git", (p["ramo"], p["cambiati"], p["ultimo"], p["lingua"]) == ("main", 1, "Primo passo", "Python"), p)
ok("stato del progetto qui", "prova-python" in b(cwd=P("prova-python"))[1]); os.makedirs(P("prova-node", "node_modules", "a")); open(P("prova-node", "node_modules", "a", "x"), "wb").write(b"1" * 3_000_000)
r = b("pulisci"); ok("pulisci: senza un sì non tocca niente", "node_modules" in r[1] and os.path.isdir(P("prova-node", "node_modules")), r); ok("attrezzi", "node" in b("attrezzi")[1]); ok("aiuto", "bottega nuovo" in b("aiuto")[1])
# scaricare e farsi riconoscere: un finto git davanti a quello vero dice cosa gli arriva
os.makedirs(H + "/bin"); GV = shutil.which("git"); open(H + "/bin/git", "w").write(f'#!/bin/sh\nif [ "$1" = clone ]; then echo "$3" >> {H}/cloni; mkdir -p "$4"; case "$3" in *privato*) rmdir "$4"; exit 1;; esac; exit 0; fi\nexec {GV} "$@"\n'); os.chmod(H + "/bin/git", 0o755); os.environ["PATH"] = H + "/bin:" + os.environ["PATH"]
for u, nome, vero in (("tizio/mio-sito", "mio-sito", "https://github.com/tizio/mio-sito"), ("git@github.com:caio/app.git", "app", "git@github.com:caio/app.git"), ("github.com/sem/pronio", "pronio", "https://github.com/sem/pronio"), ("https://gitlab.com/a/b/cosa/", "cosa", "https://gitlab.com/a/b/cosa/")): r = b("clona", u); ok("clona " + u, r[0] == 0 and os.path.isdir(P(nome)) and vero in open(H + "/cloni").read().split("\n"), r)
n = open(H + "/cloni").read()
for u in ("ext::sh -c touch% /tmp/x", "--upload-pack=x", "file:///etc", "https://-x", "git@-oProxyCommand=x:y"): ok("rifiuta " + u, b("clona", u)[0] == 1)
# aperto con VS Code fuori da ~/Progetti: compare lo stesso
import sqlite3
os.makedirs(H + "/strano/posto mio"); os.makedirs(H + "/.config/Code/User/globalStorage"); q = sqlite3.connect(H + "/.config/Code/User/globalStorage/state.vscdb"); q.execute("create table ItemTable (key text, value blob)"); q.execute("insert into ItemTable values ('history.recentlyOpenedPathsList', ?)", (json.dumps({"entries": [{"folderUri": "file://" + H + "/strano/posto%20mio"}, {"folderUri": "vscode-remote://ssh/x"}, {"fileUri": "file:///etc/passwd"}, {"folderUri": "file:///non/esiste"}, {"folderUri": "file://" + H}]}),)); q.commit(); q.close()
v = [x["cartella"] for x in json.loads(b("elenco", "--json")[1])]; ok("i recenti di VS Code", sum("posto mio" in x for x in v) == 1 and H not in v and "/non/esiste" not in v, v)
ok("nessuno è arrivato a git", open(H + "/cloni").read() == n); ok("non sovrascrive", b("clona", "x/app")[0] == 1); ok("nome cattivo", b("clona", "x/y", "../z")[0] == 1); ok("privato: lo dice", "bottega chi" in b("clona", "x/privato")[1])
r = b("chi", "Ada Prova", "ada@example.invalid"); ok("chi: salva", r[0] == 0 and json.loads(b("chi", "--json")[1])["nome"] == "Ada Prova", r); ok("chi: posta sbagliata", b("chi", "Ada", "boh")[0] == 1)
if shutil.which("ssh-keygen"): r = b("chi", "chiave"); k = r[1]; ok("chiave creata", r[0] == 0 and k.startswith("ssh-ed25519 ") and os.stat(H + "/.ssh/id_ed25519").st_mode & 0o77 == 0 and "ada" not in k.lower(), r); ok("chiave: non la rifà", b("chi", "chiave")[1] == k)
else: print("  (ssh-keygen non c'è qui)")
if shutil.which("node"): ok("il gioco è scritto bene", subprocess.run(["node", "--check", P("prova-gioco", "gioco.js")]).returncode == 0)
if len(sys.argv) > 1:
    A = R + "/usr/lib/orbita/app"; sys.path.insert(0, A); sp = importlib.util.spec_from_file_location("app", A + "/orbita-app.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    from PySide6.QtCore import QUrl; from PySide6.QtGui import QFontDatabase
    import officina
    app = m.QGuiApplication([]); [QFontDatabase.addApplicationFont(f) for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True)]; os.makedirs(sys.argv[1], exist_ok=True)
    N = time.time(); X = lambda n, l, c, r, k, a, i, u, o, v="npm run dev", g=True: dict(nome=n, cartella=H + "/Progetti/" + n, lingua=l, colore=c, ramo=r, cambiati=k, avanti=a, indietro=i, ultimo=u, ora=int(N - o), avvia=v, git=g)
    L = [X("negozio-di-fiori", "Next.js", "#55C5F0", "carrello", 4, 2, 0, "Aggiunge il carrello", 600), X("stazione-meteo", "Python", "#4B8BD8", "main", 0, 0, 0, "Legge il sensore ogni minuto", 9000, "python main.py"), X("motore-fisico", "Rust", "#DE7A4A", "collisioni", 1, 0, 3, "Corregge i rimbalzi", 90000, "cargo run"), X("blog", "Web", "#FF7A2E", "main", 0, 0, 0, "Nuovo articolo", 400000, "python3"), X("firmware-lampada", "C / C++", "#6D8FC9", "main", 12, 0, 0, "Dissolvenza più dolce", 700000, "make run"), X("appunti-di-corso", "", "#8A96AC", "", 0, 0, 0, "", 900000, "", False)]
    for tema in ("chiaro", "scuro"):
        os.makedirs(m.CONF, exist_ok=True); open(m.CONF + "/tema-app", "w").write(tema)
        for pag in ("progetti", "porte", "attrezzi", "nuovo", "zero", "git", "clona", "kali"):
            s = m.Sys([pag]); e = m.QQmlApplicationEngine(); o = officina.Officina(); w1 = []; e.warnings.connect(lambda w: w1.extend(x.toString() for x in w)); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", s); e.rootContext().setContextProperty("Off", o); o.leggi = lambda: 0
            if pag == "progetti": o.leggiEditor = lambda: o.editori.emit(True)
            e.load(QUrl.fromLocalFile(A + "/Progetti.qml")); w = e.rootObjects()[0]; t = time.time(); pag == "clona" and w.findChild(m.QObject, "nuovo").apri("clona"); w.setProperty("porte", []); fatto = False
            while time.time() - t < (6 if pag == "kali" and not w.property("arnesi").toVariant() else 1.6):
                app.processEvents(); time.sleep(.01)
                if time.time() - t > 1 and not fatto: fatto = True; o.progetti.emit([] if pag == "zero" else L); o.porte.emit([dict(porta=3000, pid=9, programma="node", cartella=L[0]["cartella"], fuori=False), dict(porta=8000, pid=8, programma="python3", cartella=H + "/Progetti/altro", fuori=True)] if pag != "zero" else [])
            w.grabWindow().save(f"{sys.argv[1]}/{pag}-{tema}.png"); ok(f"finestra {pag} {tema}", not w1, w1); pag == "kali" and ok("elenco di Kali", len(w.property("arnesi").toVariant()) > 500); w.close(); del e
print("\nRisultato:", "tutto bene" if not bad else f"{bad} male"); shutil.rmtree(H, ignore_errors=True); sys.stdout.flush(); os._exit(bool(bad))
