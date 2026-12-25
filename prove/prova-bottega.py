"""Prove del comando bottega e foto dell'app Progetti, in una casa finta.   python -I prove/prova-bottega.py [CARTELLA per le foto]   (serve PySide6)"""
import glob, importlib.util, json, os, shutil, subprocess, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; H = os.path.realpath(tempfile.mkdtemp()); R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); B = R + "/usr/local/bin/bottega"
os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", NO_COLOR="1", GIT_CONFIG_GLOBAL=H + "/g", GIT_CONFIG_SYSTEM="/dev/null"); bad = 0
open(H + "/g", "w").write("[user]\nname=Prova\nemail=prova@example.invalid\n")
def ok(n, c, d=""):
    global bad; bad += not c; print("  BENE " if c else "  MALE ", n, "" if c else str(d)[-300:])
def b(*a, cwd=H, inp=None): r = subprocess.run([sys.executable, "-I", B, *a], cwd=cwd, capture_output=True, text=True, input=inp, timeout=60); return r.returncode, r.stdout + r.stderr
P = lambda *x: os.path.join(H, "Progetti", *x)
for t in ("web", "python", "node", "c", "go", "rust", "vuoto"): r = b("nuovo", t, f"prova {t}" if t == "web" else f"prova-{t}"); ok(f"nuovo {t}", r[0] == 0 and os.path.isdir(P(f"prova {t}" if t == "web" else f"prova-{t}", ".git")), r)
ok("nome già usato: rifiutato", b("nuovo", "c", "prova-c")[0] == 1); ok("nome con barre: rifiutato", b("nuovo", "c", "../x")[0] == 1 and not os.path.exists(H + "/x")); ok("tipo inventato: rifiutato", b("nuovo", "boh", "x")[0] == 1)
r = b("avvia", cwd=P("prova-python")); ok("avvia python", "Ciao, mondo!" in r[1], r); r = b("prova", cwd=P("prova-python")); ok("prova python", r[0] == 0 and "OK" in r[1], r)
if shutil.which("make") and shutil.which("cc"): r = b("avvia", cwd=P("prova-c")); ok("avvia c", "Ciao, mondo!" in r[1], r); r = b("prova", cwd=P("prova-c")); ok("prova c", "ok" in r[1], r)
if shutil.which("npm"): r = b("prova", cwd=P("prova-node")); ok("prova node", r[0] == 0, r)
if shutil.which("cargo"): r = b("prova", cwd=P("prova-rust")); ok("prova rust", r[0] == 0, r)
if shutil.which("go"): r = b("prova", cwd=P("prova-go")); ok("prova go", r[0] == 0, r)
r = b("avvia", cwd=H); ok("cartella qualunque: lo dice", r[0] == 1 and "Non capisco" in r[1], r)
subprocess.run("git add -A && git commit -qm 'Primo passo' && echo x >> main.py", shell=True, cwd=P("prova-python"))
l = json.loads(b("elenco", "--json")[1]); p = next(x for x in l if x["nome"] == "prova-python"); ok("elenco: tutti", len(l) == 7, l); ok("elenco: git", (p["ramo"], p["cambiati"], p["ultimo"], p["lingua"]) == ("main", 1, "Primo passo", "Python"), p)
ok("stato del progetto qui", "prova-python" in b(cwd=P("prova-python"))[1]); os.makedirs(P("prova-node", "node_modules", "a")); open(P("prova-node", "node_modules", "a", "x"), "wb").write(b"1" * 3_000_000)
r = b("pulisci"); ok("pulisci: senza un sì non tocca niente", "node_modules" in r[1] and os.path.isdir(P("prova-node", "node_modules")), r); ok("attrezzi", "node" in b("attrezzi")[1]); ok("aiuto", "bottega nuovo" in b("aiuto")[1])
if len(sys.argv) > 1:
    A = R + "/usr/lib/orbita/app"; sys.path.insert(0, A); sp = importlib.util.spec_from_file_location("app", A + "/orbita-app.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    from PySide6.QtCore import QUrl; from PySide6.QtGui import QFontDatabase
    import officina
    app = m.QGuiApplication([]); [QFontDatabase.addApplicationFont(f) for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True)]; os.makedirs(sys.argv[1], exist_ok=True)
    N = time.time(); X = lambda n, l, c, r, k, a, i, u, o, v="npm run dev", g=True: dict(nome=n, cartella=H + "/Progetti/" + n, lingua=l, colore=c, ramo=r, cambiati=k, avanti=a, indietro=i, ultimo=u, ora=int(N - o), avvia=v, git=g)
    L = [X("negozio-di-fiori", "Next.js", "#55C5F0", "carrello", 4, 2, 0, "Aggiunge il carrello", 600), X("stazione-meteo", "Python", "#4B8BD8", "main", 0, 0, 0, "Legge il sensore ogni minuto", 9000, "python main.py"), X("motore-fisico", "Rust", "#DE7A4A", "collisioni", 1, 0, 3, "Corregge i rimbalzi", 90000, "cargo run"), X("blog", "Web", "#FF7A2E", "main", 0, 0, 0, "Nuovo articolo", 400000, "python3"), X("firmware-lampada", "C / C++", "#6D8FC9", "main", 12, 0, 0, "Dissolvenza più dolce", 700000, "make run"), X("appunti-di-corso", "", "#8A96AC", "", 0, 0, 0, "", 900000, "", False)]
    for tema in ("chiaro", "scuro"):
        os.makedirs(m.CONF, exist_ok=True); open(m.CONF + "/tema-app", "w").write(tema)
        for pag in ("progetti", "porte", "attrezzi", "nuovo", "zero"):
            s = m.Sys([pag]); e = m.QQmlApplicationEngine(); o = officina.Officina(); w1 = []; e.warnings.connect(lambda w: w1.extend(x.toString() for x in w)); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", s); e.rootContext().setContextProperty("Off", o); o.leggi = lambda: 0
            e.load(QUrl.fromLocalFile(A + "/Progetti.qml")); w = e.rootObjects()[0]; t = time.time(); w.setProperty("porte", []); fatto = False
            while time.time() - t < 1.6:
                app.processEvents(); time.sleep(.01)
                if time.time() - t > 1 and not fatto: fatto = True; o.progetti.emit([] if pag == "zero" else L); o.porte.emit([dict(porta=3000, pid=9, programma="node", cartella=L[0]["cartella"], fuori=False), dict(porta=8000, pid=8, programma="python3", cartella=H + "/Progetti/altro", fuori=True)] if pag != "zero" else [])
            w.grabWindow().save(f"{sys.argv[1]}/{pag}-{tema}.png"); ok(f"finestra {pag} {tema}", not w1, w1); w.close(); del e
print("\nRisultato:", "tutto bene" if not bad else f"{bad} male"); shutil.rmtree(H, ignore_errors=True); sys.stdout.flush(); os._exit(bool(bad))
