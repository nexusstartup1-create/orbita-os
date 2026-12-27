"""Il sistema ascolta l'uscita sbagliata (silenzio perfetto): la voce deve passare da sola al microfono giusto e sentire lo stesso"""
import importlib.machinery, importlib.util, os, sys, tempfile, time
d = tempfile.mkdtemp(); os.environ["XDG_RUNTIME_DIR"] = d; os.environ["PATH"] = d + ":" + os.environ["PATH"]
def file(n, t): open(d + "/" + n, "w").write(t); os.chmod(d + "/" + n, 0o755)
file("pw-record", f'''#!/usr/bin/python3 -I
import sys, time
t = "--target" in sys.argv and sys.argv[sys.argv.index("--target") + 1]
open({d!r} + "/chiamate", "a").write(str(t) + "\\n")
while True: sys.stdout.buffer.write((b"\\x00\\x10" if t == "interno" else b"\\0\\0") * 1600); sys.stdout.buffer.flush(); time.sleep(.1)
''')
file("orbita-microfono", f'#!/bin/sh\nsleep .3; printf interno > {d}/orbita-microfono.x; mv {d}/orbita-microfono.x {d}/$NOME\n')
os.environ["NOME"] = "scelto"
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/local/bin/orbita-astro"); sys.path.insert(0, os.path.join(os.path.dirname(p), "../../lib/orbita"))
l = importlib.machinery.SourceFileLoader("voce", p); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("voce", l)); sys.dont_write_bytecode = True; l.exec_module(m)
m.Microfono.quale = lambda s: open(d + "/scelto").read() if os.path.exists(d + "/scelto") else ""
male = 0
def verifica(n, ok):
    global male; print("ok   " if ok else "MALE ", n); male += not ok
v = []; mic = m.Microfono(v.append); mic.apri(); time.sleep(.7); verifica("prima è muto", v and max(v) == 0)
mic.cerca(); time.sleep(.6); verifica("dopo sente", max(x or 0 for x in v) > .1); verifica("nessuna fine per errore", None not in v)
a = mic.chiudi(); verifica("registrazione unica, col parlato dentro", len(a) > 1600 * 8 and max(a) > 1000)
time.sleep(.3); verifica("nessuna registrazione rimasta aperta", os.system(f"pgrep -f {d}/[p]w-record >/dev/null") != 0)
v.clear(); mic.apri(); time.sleep(.5); mic.chiudi(); verifica("la volta dopo parte già da quello giusto", max(x or 0 for x in v) > .1 and open(d + "/chiamate").read().split() == ["False", "interno", "interno"])
os.unlink(d + "/scelto"); mic.apri(); time.sleep(.2); mic.chiudi(); mic.cerca(); time.sleep(.3); verifica("se ha già smesso non riapre", mic.p is None and os.system(f"pgrep -f {d}/[p]w-record >/dev/null") != 0)
print("Risultato:", male, "male"); sys.exit(male > 0)
