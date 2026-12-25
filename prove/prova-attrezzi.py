"""Prove degli attrezzi del terminale: python3 -I prove/prova-attrezzi.py   (cruscotto e i tasti solo su Linux)"""
import calendar, importlib.util, io, json, os, pty, re, select, subprocess, sys, tarfile, tempfile, time, zipfile, fcntl, struct, termios
sys.dont_write_bytecode = True; D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/config/includes.chroot/"; D = D if os.path.exists(D) else "/"
F = D + "usr/lib/orbita/attrezzi.py"; sp = importlib.util.spec_from_file_location("attrezzi", F); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); T = tempfile.mkdtemp(); os.chdir(T); bad = 0
B = T + "/bin"; os.mkdir(B); [os.symlink("/bin/true", f"{B}/{n}") for n in os.listdir(D + "usr/local/bin")]; os.environ["PATH"] += ":" + B      # il menu mostra solo i comandi installati
E = dict(os.environ, XDG_CONFIG_HOME=T + "/c", NO_COLOR="1", TERM="xterm-256color")
def ok(n, c, o=""):
    global bad; bad += not c; print("  BENE " if c else "  MALE ", n, "" if c else repr(o)[-700:], flush=True)
def R(*a): r = subprocess.run([sys.executable, "-I", F, *a], capture_output=True, text=True, env=E, stdin=subprocess.DEVNULL, timeout=60); return r.returncode, r.stdout + r.stderr
def tty(a, tasti, righe=34, colonne=120, attesa=1.0):
    pid, fd = pty.fork()
    if not pid: time.sleep(.15); os.execve(sys.executable, [sys.executable, "-I", F, *a], {k: v for k, v in E.items() if k != "NO_COLOR"})
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", righe, colonne, 0, 0)); o = b""
    def pompa(s):
        nonlocal o; f = time.time() + s
        while time.time() < f:
            if select.select([fd], [], [], .05)[0]:
                try: b = os.read(fd, 65536)
                except OSError: return
                if not b: return
                o += b
    pompa(attesa)
    for k in tasti: os.write(fd, k); pompa(.45)
    for _ in range(30):
        p, st = os.waitpid(pid, os.WNOHANG)
        if p: break
        pompa(.05); time.sleep(.03)
    if not p: os.kill(pid, 9); os.waitpid(pid, 0); st = None
    return None if st is None else os.waitstatus_to_exitcode(st), o.decode("utf-8", "replace")
piano = lambda o: re.sub(r"\033\[[0-9;?]*[A-Za-z]", "", o)
def quadri(o, c): return [f.split("\033[?2026l")[0] for f in o.split("\033[?2026h")[1:]]
def largo_ok(o, c): return all(len(piano(l)) <= c for f in quadri(o, c) for l in f.replace("\r\r\n", "\r\n").split("\r\n"))
# luna: istanti veri (UTC)
U = lambda *a: calendar.timegm((*a, 0, 0, 0, 0))
for n, g, x in (("eclissi dell'8 aprile 2024", 360 - 1e-6, U(2024, 4, 8, 18, 21)), ("luna piena del 13 gennaio 2025", 180, U(2025, 1, 13, 22, 27)), ("luna piena del 24 dicembre 2026", 180, U(2026, 12, 24, 1, 28)), ("luna nuova del 20 luglio 1963", 360 - 1e-6, U(1963, 7, 20, 20, 43))):
    d = (m.prossima(x - 5 * 86400, g) - x) / 3600; ok(f"{n} ({d:+.1f} ore)", abs(d) < 1.5, d)
c, o = R("luna"); ok("luna", c == 0 and "illuminata al" in o and "Luna piena" in o, o); c, o = R("luna", "20/7/1969"); ok("luna di un altro giorno: allo sbarco era una falce crescente", c == 0 and "Falce crescente" in o, o); c, o = R("luna", "31/2"); ok("luna: data che non esiste", c == 1 and "Traceback" not in o, o)
ok("durate", [m.durata(x) for x in ("25", "1h30m", "90s", "2:05", "1:00:00", "5min", "ciao", "")] == [1500, 5400, 90, 125, 3600, 300, 0, 0])
# cose da fare
c, o = R("dafare"); ok("dafare: vuota", c == 0 and "niente" in o, o); R("dafare", "compra", "il", "pane"); c, o = R("dafare", "chiama Anna"); L = json.load(open("c/orbita/dafare.json")); ok("dafare: aggiunge in cima, nel file del widget", [x["testo"] for x in L] == ["chiama Anna", "compra il pane"], L)
R("dafare", "fatto", "2"); L = json.load(open("c/orbita/dafare.json")); ok("dafare: spunta", L[1]["fatto"] and not L[0]["fatto"], L); R("dafare", "pulisci"); c, o = R("dafare", "togli", "9"); L = json.load(open("c/orbita/dafare.json")); ok("dafare: pulisce, e un numero sbagliato non fa danni", len(L) == 1 and c == 1, (L, o))
open("c/orbita/dafare.json", "w").write("{rotto"); c, o = R("dafare", "x"); ok("dafare: un file rovinato non si tocca", c == 1 and open("c/orbita/dafare.json").read() == "{rotto", o)
# archivi
os.makedirs("doc/sotto/vuota"); open("doc/a.txt", "w").write("ciao" * 4000); open("doc/sotto/è b.txt", "w").write("b")
for f in ("doc.zip", "d.tar.gz", "d.tar.xz"):
    c, o = R("comprimi", "doc", f); ok(f"comprimi in {f}", c == 0 and os.path.exists(f) and not [x for x in os.listdir(".") if x.endswith(".parte")], o)
    c, o = R("estrai", f); d = sorted(x for x in os.listdir(".") if x.startswith("doc ")); ok(f"estrai {f}: cartella nuova, tutto uguale", c == 0 and d and open(d[-1] + "/a.txt").read() == "ciao" * 4000 and open(d[-1] + "/sotto/è b.txt").read() == "b" and os.path.isdir(d[-1] + "/sotto/vuota"), (o, d)); [subprocess.run(["rm", "-r", x]) for x in d]
c, o = R("comprimi", "doc"); ok("comprimi: non copre quello che c'è", c == 0 and os.path.exists("doc 2.zip"), o)
with zipfile.ZipFile("sciolto.zip", "w") as z: z.writestr("uno.txt", "1"); z.writestr("due.txt", "2")
c, o = R("estrai", "sciolto.zip"); ok("file sciolti: finiscono in una cartella", sorted(os.listdir("sciolto")) == ["due.txt", "uno.txt"], o)
with zipfile.ZipFile("furbo.zip", "w") as z: z.writestr("../../fuori.txt", "x")
with tarfile.open("furbo.tar", "w") as t: i = tarfile.TarInfo("../fuori.txt"); i.size = 1; t.addfile(i, io.BytesIO(b"x"))
R("estrai", "furbo.zip"); c, o = R("estrai", "furbo.tar"); ok("archivi furbi: niente esce dalla cartella", not os.path.exists("../fuori.txt") and not os.path.exists("../../fuori.txt") and c == 1 and not [x for x in os.listdir(".") if "estrazione" in x], o)
open("rotto.zip", "wb").write(b"PK\3\4niente"); c, o = R("estrai", "rotto.zip"); ok("archivio rovinato: lo dice e pulisce", c == 1 and "Traceback" not in o and not [x for x in os.listdir(".") if "estrazione" in x], o)
# spazio
os.makedirs("s/grande"); open("s/grande/x", "wb").write(b"x" * 3_000_000); open("s/piccolo", "wb").write(b"x" * 200_000); os.symlink("/", "s/tutto"); os.link("s/grande/x", "s/grande/y")
L = m.pesa(T + "/s"); ok("spazio: pesi giusti, collegamenti non contati due volte", L[0][1] == "grande" and 2.9e6 < L[0][0] < 3.3e6 and L[1][1] == "piccolo", L); c, o = R("spazio", "s"); ok("spazio: elenco", c == 0 and "grande/" in o, o)
import random; random.seed(3); bene = True
for _ in range(300):
    w, h, p = random.randint(5, 200), random.randint(3, 60), sorted((random.random() ** 6 * 1e9 for _ in range(random.randint(1, 41))), reverse=True); tela = {}
    for x, y, a, b in m.riquadri(p, 0, 0, w, h):
        for q in range(max(0, a)):
            for z in range(max(0, b)): bene &= (x + q, y + z) not in tela and x + q < w and y + z < h; tela[x + q, y + z] = 1
    bene &= len(tela) == w * h
ok("spazio: i riquadri riempiono tutto senza accavallarsi", bene)
c, o = tty(["spazio", "s"], [b"\033[C", b"\r", b"\x7f", b"q"]); ok("spazio: si entra, si torna, si esce", c == 0 and "grande/" in piano(o) and largo_ok(o, 120) and o.count("\033[?1049l") == 1 and "Traceback" not in o, (c, "grande/" in piano(o), largo_ok(o, 120), o.count("\033[?1049l"), [l[:60] for f in quadri(o, 120) for l in map(piano, f.split("\r\n")) if len(l) > 120][:3]))
# orbita
c, o = R("orbita"); ok("orbita: elenco", c == 0 and "Sicurezza" in o and "cruscotto" in o or not os.path.exists("/usr/lib/orbita/scudo"), o)
c, o = tty(["orbita", "--scegli"], [b"l", b"u", b"n", b"a", b"\r"]); ok("orbita: si cerca e si sceglie", c == 0 and piano(o).strip().endswith("luna") and largo_ok(o, 120), piano(o)[-300:]); c, o = tty(["orbita", "--scegli"], [b"\033"]); ok("orbita: Esc non sceglie niente", c == 1, c)
c, o = tty(["orbita", "--scegli"], [b"\033[B"] * 24 + [b"\033"], 18, 60); ok("orbita: finestra piccola, scorre", c == 1 and largo_ok(o, 60), piano(o)[-300:])
# timer
c, o = tty(["timer", "2s", "prova"], [b"", b"", b"", b"", b"", b"x"]); ok("timer: finisce da solo", c == 0 and "prova" in piano(o) and largo_ok(o, 120), (c, piano(o)[-200:])); c, o = tty(["timer", "9"], [b" ", b" ", b"+", b"q"]); ok("timer: pausa, un minuto in più, esci", c == 1 and "In pausa" in piano(o) and "Traceback" not in o, c)
c, o = R("timer", "boh"); ok("timer: durata sbagliata", c == 1, o)
if sys.platform.startswith("linux"):
    for r, k in ((34, 120), (24, 80), (60, 220), (10, 40)): c, o = tty(["cruscotto"], [b"\033[B", b"q"], r, k, 1.8); ok(f"cruscotto {k}×{r}", c == 0 and "Traceback" not in o and largo_ok(o, k) and all(f.count("\r\n") < r for f in quadri(o, k)), piano(o)[-500:])
    v = subprocess.Popen(["sh", "-c", "while :; do :; done"]); time.sleep(.5); c, o = tty(["cruscotto"], [b"t", b"n", b"q"], attesa=2.6); ok("cruscotto: chiede prima di chiudere, e un altro tasto annulla", v.poll() is None and "Chiudo" in piano(o), piano(o)[-200:]); v.kill()
import shutil; os.chdir("/"); shutil.rmtree(T); print(f"Risultato: {bad} male" if bad else "Risultato: tutto bene")
