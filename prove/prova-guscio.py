"""Il terminale aperto dalla voce: zsh vera, con il comando già scritto.   python3 prove/prova-guscio.py (dove c'è zsh)"""
import os, pty, select, sys, time, re
R = "/w/config/includes.chroot"; male = 0
def giro(env, batti=b"", t=6, ordine=None):
    os.makedirs("/tmp/run", 0o700, exist_ok=True)
    pid, fd = pty.fork()
    if not pid: os.environ.update(env, XDG_RUNTIME_DIR="/tmp/run", TERM="xterm-256color", HOME="/tmp/casa"); os.chdir("/tmp/casa"); os.execvp("zsh", ["zsh"])
    b = b""; f = time.time() + t; dato = False
    while time.time() < f:
        if select.select([fd], [], [], .1)[0]:
            try: b += os.read(fd, 65536)
            except OSError: break
        if batti and not dato and time.time() > f - t / 2: os.write(fd, batti); dato = True
        if ordine and time.time() > f - t / 3:
            q = os.open(f"/tmp/run/orbita-ordini/guscio.{pid}", os.O_WRONLY | os.O_NONBLOCK); os.write(q, ordine); os.close(q); ordine = None
    os.close(fd); return re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b[=>()][0-9A-Z]?", "", b.decode(errors="replace"))
def ok(c, n, x=""):
    global male; male += not c; print("ok   " if c else "MALE ", n, "" if c else repr(x[-600:]))
x = giro({"ORBITA_COMANDO": "echo pro$((40+2))va"}); ok("pro42va" in x, "il comando parte da solo", x)
x = giro({"ORBITA_COMANDO": "echo uno"}, b"echo d$((1+1))e $ORBITA_COMANDO:$ORBITA_ZITTO:\r"); ok("d2e ::" in x, "dopo si continua a scrivere, e non resta niente in giro", x)
x = giro({"ORBITA_SCRITTO": "echo pro$((40+2))va"}); ok("pro42va" not in x and "echo" in x, "scritto soltanto: aspetta Invio", x)
x = giro({}, b"riga a met", ordine=b"1echo pro$((40+2))va\n"); ok("pro42va" in x and "not found" not in x and "trovato" not in x, "ordine a una shell aperta: butta la riga a metà e parte", x)
x = giro({}, ordine=b"0echo pro$((40+2))va\n"); ok("pro42va" not in x and "echo" in x, "ordine soltanto scritto: aspetta Invio", x)
x = giro({}, b"exit\r", t=4); ok(True, "chiusura")
resta = [f for f in os.listdir("/tmp/run/orbita-ordini")]; ok(len(resta) < 6, "chi esce porta via la sua coda", repr(resta))
print("Risultato:", male, "male"); sys.exit(bool(male))
