"""Prove del pianeta del terminale, dentro un terminale finto: python3 -I prove/prova-pianeta.py"""
import fcntl, importlib.machinery, importlib.util, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time
sys.dont_write_bytecode = True
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/config/includes.chroot/"
if not os.path.exists(D): D = "/"
B = D + "usr/local/bin/pianeta"; T = tempfile.mkdtemp(); bad = 0
def ok(n, c, o=""):
    global bad; bad += not c; print("  BENE " if c else "  MALE ", n, "" if c else repr(o)[-600:])
def load(n, p): l = importlib.machinery.SourceFileLoader(n, p); m = importlib.util.module_from_spec(importlib.util.spec_from_loader(n, l)); l.exec_module(m); return m
def term(cmd, keys, rows=30, cols=110, env={}, wait=0.7, early=b"", quiet=0.5):
    """apre cmd in un terminale, manda i tasti (byte, funzione o pausa) e ridà (uscita, testo)"""
    pid, fd = pty.fork()
    if not pid:
        os.environ.update({"TERM": "xterm-kitty", "XDG_CONFIG_HOME": T, "HOME": T, **env}); time.sleep(0.15); os.execvp(cmd[0], cmd)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0)); o = b""
    if early: os.write(fd, early)
    def pump(s):
        nonlocal o; end = time.time() + s
        while time.time() < end:
            if select.select([fd], [], [], 0.05)[0]:
                try: b = os.read(fd, 65536)
                except OSError: return
                if not b: return
                o += b
    pump(wait)
    for k in keys: k(fd, pid) if callable(k) else os.write(fd, k); pump(quiet)
    for _ in range(12):                                      # chi sta uscendo ha un attimo per finire
        p, st = os.waitpid(pid, os.WNOHANG)
        if p: break
        pump(0.05); time.sleep(0.05)
    if not p: os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0); st = None
    os.close(fd); return (None if st is None else os.waitstatus_to_exitcode(st)), o.decode("utf-8", "replace")
m = load("pianeta", B)
ok("nessun errore a ogni misura e in ogni momento", all(len(g := m.scene(w, h, t / 3)) == h and all(len(r) == w for r in g) for w, h in ((38, 13), (58, 17), (110, 40), (240, 70), (20, 8)) for t in range(0, 40, 3)))
ok("solo caratteri ASCII", all(c.isascii() and c.isprintable() for t in range(30) for r in m.scene(58, 17, t / 2) for c, *_ in r))
ok("si muove", m.scene(58, 17, 0) != m.scene(58, 17, 0.5)); t0 = time.perf_counter(); [m.lines(m.scene(58, 17, i)) for i in range(50)]; ms = (time.perf_counter() - t0) * 20; ok(f"leggero ({ms:.1f} ms a fotogramma)", ms < 12)
ok("mai più largo del terminale", all(m.wide(l) <= c for c in (40, 60, 80, 90, 110, 200) for l in m.compose(c, 24, 1, ["x" * 38] * 12, ["a", "b"])))
K = T + "/k"; G = [sys.executable, "-I", B, "--saluto"]; E = {"ORBITA_TASTI": K, "ORBITA_PROMPT": "riga1\nriga2$ "}
def got():
    try: r = open(K).read(); os.unlink(K); return r
    except OSError: return ""
c, o = term(G, [b"l"], env=E); ok("animazione, poi il primo tasto resta", c == 0 and o.count("\033[?2026h") > 5 and "riga2$" in o and o.count("\033[?1049l") == 1 and got() == "l", o[-300:])
c, o = term(G, ["è".encode()], env=E); ok("lettera accentata intera", got() == "è"); c, o = term(G, [b"\033[A"], env=E); ok("freccia: esce senza scrivere niente", c == 0 and got() == "")
c, o = term(G, [b"\033[200~ls\nrm x\n\033[201~"], env=E); ok("incolla: tutto insieme, niente eseguito", c == 0 and got() == "ls\nrm x\n"); c, o = term(G, [b"\033[O", b"\033[I"], env=E); ok("cambiare finestra non lo chiude", c is None)
n = lambda k, w=0.6: term(G, k, env=E, wait=w)[1].count("\033[?2026h")
a, b, d = n([b"\033[O"], 0.7), n([b"\033[O", b""], 0.7), n([b"\033[O", b"\033[I"], 0.7); ok("un'altra finestra davanti: fermo; di nuovo davanti: riparte", b <= a + 2 and d >= a + 4, (a, b, d))
c, o = term(G, [b"\x04"], env=E); ok("Ctrl+D chiude", c == 4, c); c, o = term(G, [b"\x03"], env=E); ok("Ctrl+C esce pulito", c == 0 and "Traceback" not in o, o)
def small(fd, pid): fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 18, 50, 0, 0)); os.kill(pid, signal.SIGWINCH)
c, o = term(G, [small, b"x"], env=E); ok("finestra ridimensionata", c == 0 and got() == "x" and "Traceback" not in o, o[-300:]); c, o = term(G, [], rows=10, env=E); ok("finestra minuscola: solo i dati", c == 0 and "2026h" not in o and "Kernel" in o, o)
subprocess.run([sys.executable, "-I", B, "spento"], env={**os.environ, "XDG_CONFIG_HOME": T}, stdout=subprocess.DEVNULL); c, o = term(G, [], env=E); ok("spento: solo i dati", c == 0 and "2026h" not in o and "Kernel" in o, o)
subprocess.run([sys.executable, "-I", B, "acceso"], env={**os.environ, "XDG_CONFIG_HOME": T}, stdout=subprocess.DEVNULL); c, o = term([sys.executable, "-I", B], [b"q"]); ok("a tutto schermo", c == 0 and "2026h" in o and "Kernel" not in o)
c, o = term([sys.executable, "-I", B], [b"\033[C", b"\033OA", b"+", b"-"]); ok("a tutto schermo le frecce, + e - muovono la telecamera", c is None and "avvicina" in o and "Traceback" not in o, o[-300:])
g0 = m.scene(58, 17, 5, riempi=True); m.muovi(b"\033[C"); g1 = m.scene(58, 17, 5, riempi=True); m.muovi(b"\033OD"); ok("le frecce cambiano scena, e si torna indietro", g1 != g0 and m.scene(58, 17, 5, riempi=True) == g0 and not m.muovi(b"x"))
m.muovi(b"+"); ok("più vicino è diverso", m.scene(58, 17, 5, riempi=True) != g0); m.muovi(b"-"); m.VISTA.update(zoom=1.0)
ok("ogni scena, misura, zoom e istante, fino alla giunta: nessun errore e tutto pieno", all((m.VISTA.update(scena=q, zoom=z, y=v) or len(g := m.scene(w, h, t, riempi=True)) == h and all(len(r) == w for r in g)) for q in range(len(m.SCENE)) for z, v in ((1, 0), (2.6, 0.5), (1.5, -0.5)) for w, h in ((60, 20), (190, 53), (300, 40), (50, 60)) for t in (0.2, 1.3, 11.98, 18.01, 500))); m.VISTA.update(scena=0, zoom=1.0, y=0.0)
m.VISTA["scena"] = 1; g = m.scene(190, 53, 6, riempi=True); buio = m.Film.aperti["alba", "grande"].colori[1][1][1]; stelle = dict(m._geo["v"][5]); m._geo["v"][5].clear(); senza = m.scene(190, 53, 6, riempi=True); m._geo.clear(); m.VISTA["scena"] = 0
pieni = [(a, b) for r, q in zip(g, senza) for a, b in zip(r, q) if b[2] == buio]; ok("le stelle non bucano il lato notturno del pianeta", len(pieni) > 800 and len(stelle) > 50 and g != senza and all(a == b for a, b in pieni), len(pieni))
# .zshrc di chi ha già Orbita
w = load("benvenuto", D + "usr/lib/orbita/benvenuto.py"); sk = open(D + "usr/lib/orbita/benvenuto.zsh").read()
old = "alias mio=ls\n# benvenuto (solo nella prima finestra della sessione)\nif [[ -o interactive ]] && [[ -z \"$ORBITA_GREETED\" ]] && command -v fastfetch >/dev/null; then\n  export ORBITA_GREETED=1\n  fastfetch\n  echo \"x\"\nfi\n\nexport PATH=$HOME/.local/bin:$PATH\n"
n = w.swap(old, sk); ok("zshrc: cambia solo il benvenuto", n and n.startswith("alias mio=ls\n# benvenuto: il") and n.endswith("fi\n\nexport PATH=$HOME/.local/bin:$PATH\n") and "ORBITA_GREETED" not in n, n); ok("zshrc: la seconda volta non fa niente", w.swap(n, sk) is None); ok("zshrc: benvenuto tolto dall'utente, resta tolto", w.swap("alias a=b\n", sk) is None)
ok("skel uguale al blocco", not os.path.exists(D + "etc/skel/.zshrc") or D == "/" or open(D + "etc/skel/.zshrc").read().endswith(sk))
if shutil.which("zsh"):
    Z = T + "/z"; os.makedirs(Z + "/bin"); os.symlink(B, Z + "/bin/pianeta"); open(Z + "/.zshrc", "w").write("autoload -Uz vcs_info\nPROMPT='pronto> '\n" + sk); e = {"ZDOTDIR": Z, "PATH": Z + "/bin:" + os.environ["PATH"]}
    c, o = term(["zsh", "-d"], [b"e", b"cho ci''ao\r", b"exit 3\r"], env=e, wait=1.5); ok("zsh: si scrive e il comando parte intero", c == 3 and "\nciao" in o.replace("\r", ""), o[-500:])
    c, o = term(["zsh", "-d"], [b"echo ve''loce\r", b"exit 5\r"], env=e, wait=1.5); ok("zsh: scritto tutto in un colpo", c == 5 and "\nveloce" in o.replace("\r", ""), o[-500:])
    c, o = term(["zsh", "-d"], [b"\x04"], env=e, wait=1.5); ok("zsh: Ctrl+D chiude il terminale", c is not None, o[-300:]); r = subprocess.run(["zsh", "-dic", "echo fatto"], env={**os.environ, **e}, capture_output=True, text=True, stdin=subprocess.DEVNULL); ok("zsh -c: niente pianeta", "fatto" in r.stdout and "2026h" not in r.stdout, r.stdout)
shutil.rmtree(T); print(f"Risultato: {bad} male" if bad else "Risultato: tutto bene")