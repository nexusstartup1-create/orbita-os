"""«Qualcosa non va» e la stampa, con guasti e programmi finti.   python3 -B prove/prova-cura.py   (in orbita-prove-agente, come root)"""
import importlib.util, json, os, shutil, subprocess, sys, tempfile
Q = os.path.dirname(os.path.abspath(__file__)); L = Q + "/../config/includes.chroot/usr/lib/orbita"; S = Q + "/../config/includes.chroot/usr/local/sbin/orbita-cura-root"
H = tempfile.mkdtemp(); B = H + "/bin"; F = H + "/finto"; os.makedirs(B); os.makedirs(F + "/proc"); os.makedirs(F + "/sys/class/thermal/thermal_zone0"); os.makedirs(H + "/run")
os.environ.update(HOME=H, PATH=B + ":/usr/bin:/bin", XDG_RUNTIME_DIR=H + "/run", ORBITA_CURA_RADICE=F, ORBITA_LINGUE="/nessuna"); male = 0
def carica(n): s = importlib.util.spec_from_file_location(n, f"{L}/{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def ok(n, c, x=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + n, "" if c else x)
def finto(n, t): open(f"{B}/{n}", "w").write("#!/bin/sh\necho \"" + n + " $*\" >> " + H + "/chiamate\n" + t + "\n"); os.chmod(f"{B}/{n}", 0o755)
def chiamate(): t = open(H + "/chiamate").read() if os.path.exists(H + "/chiamate") else ""; open(H + "/chiamate", "w").close(); return t
def scrivi(p, t): open(F + p, "w").write(t)
C = carica("cura"); D = shutil.disk_usage
def sano():
    finto("nmcli", 'case "$*" in *DEVICE*) echo wlan0:wifi:connected;; "radio wifi") echo enabled;; *UUID*) echo u-1:802-11-wireless:yes;; esac')
    finto("pw-dump", """echo '[{"type":"PipeWire:Interface:Node","info":{"props":{"media.class":"Audio/Sink","node.name":"casse"}}}]'"""); finto("wpctl", 'echo "Volume: 0.40"')
    finto("cupsd", ""); finto("lp", ""); finto("lpstat", 'case "$1" in -r) echo "scheduler is running";; -e) echo HP_LaserJet;; -d) echo "system default destination: HP_LaserJet";; esac')
    finto("dpkg", ""); finto("systemctl", ""); finto("busctl", """echo '{"data":[{"/d":{"org.freedesktop.UDisks2.Drive":{"Model":{"data":"APPLE SSD"}},"org.freedesktop.UDisks2.Drive.Ata":{"SmartFailing":{"data":false},"SmartUpdated":{"data":1}}}}]}'""")
    finto("timedatectl", 'printf "NTP=yes\\nCanNTP=yes\\n"'); finto("ps", 'printf "900000 3.0 cometa\\n200 0.0 sh\\n"')
    scrivi("/proc/meminfo", "MemTotal: 16000000 kB\nMemAvailable: 9000000 kB\n"); scrivi("/proc/loadavg", "0.1 0.1 0.1 1/1 1"); scrivi("/sys/class/thermal/thermal_zone0/temp", "50000\n")
    C.esce = lambda: "si"; C.shutil.disk_usage = lambda p: D("/")._replace(total=500 * 10**9, free=200 * 10**9)
def guasti(): return {v["id"]: v for v in C.controlla() if v["stato"] in ("bad", "warn")}
sano(); ok("tutto sano: nessun allarme", not guasti(), str(guasti())); ok("tutto sano: controlla le otto cose", len(C.controlla()) == 8, str([v["id"] for v in C.controlla()]))
def caso(nome, atteso, fai): sano(); fai(); g = guasti(); ok(nome, set(g) == {atteso}, str(g)); return g.get(atteso, {})
caso("Wi-Fi spento", "wifi", lambda: finto("nmcli", 'case "$*" in *DEVICE*) echo wlan0:wifi:unavailable;; "radio wifi") echo disabled;; esac'))
caso("gestore di rete fermo", "rete", lambda: finto("nmcli", "exit 8"))
for e, i in (("nomi", "nomi"), ("no", "nomi"), ("porta", "porta")): caso("collegato ma " + e, i, lambda: setattr(C, "esce", lambda: e))
caso("audio fermo", "audio", lambda: finto("pw-dump", "exit 1")); caso("nessuna uscita audio", "audio", lambda: finto("pw-dump", "echo '[]'"))
caso("solo l'uscita finta", "audio", lambda: finto("pw-dump", """echo '[{"type":"PipeWire:Interface:Node","info":{"props":{"media.class":"Audio/Sink","node.name":"auto_null"}}}]'"""))
caso("audio muto", "muto", lambda: finto("wpctl", 'echo "Volume: 0.40 [MUTED]"'))
v = caso("disco che si rompe", "disco", lambda: finto("busctl", """echo '{"data":[{"/d":{"org.freedesktop.UDisks2.Drive":{"Model":{"data":"APPLE SSD"}},"org.freedesktop.UDisks2.Drive.Ata":{"SmartFailing":{"data":true}}}}]}'""")); ok("  e viene prima di tutto", v.get("stato") == "bad" and "APPLE SSD" in v["titolo"])
caso("disco pieno", "spazio", lambda: setattr(C.shutil, "disk_usage", lambda p: D("/")._replace(total=500 * 10**9, free=2 * 10**9)))
caso("installazione a metà", "programmi", lambda: finto("dpkg", "echo rotto")); caso("stampante in pausa", "stampaferma", lambda: finto("lpstat", 'case "$1" in -r) echo "scheduler is running";; -p) echo "printer HP disabled since oggi";; esac'))
caso("servizio caduto", "servizi", lambda: finto("systemctl", 'echo "pippo.service loaded failed failed Pippo"')) if os.path.isdir("/run/systemd/system") or C.RADICE else None
v = caso("memoria finita", "lento", lambda: scrivi("/proc/meminfo", "MemTotal: 16000000 kB\nMemAvailable: 500000 kB\n")); ok("  e dice chi è", "cometa" in v.get("testo", ""))
caso("troppo caldo", "caldo", lambda: scrivi("/sys/class/thermal/thermal_zone0/temp", "99000\n")); caso("orologio fermo", "ora", lambda: finto("timedatectl", 'printf "NTP=no\\nCanNTP=yes\\n"'))
sano(); C.c_rete_ = C.c_rete; C.CONTROLLI[2] = lambda: 1 / 0; ok("un controllo rotto non nasconde gli altri", len(C.controlla()) == 7); C.CONTROLLI[2] = C.c_rete
# riparazioni: una password sola, e chi la nega non è un errore
sano(); chiamate(); finto("pkexec", 'shift; for v in "$@"; do [ $v = programmi ] || echo "fatto $v"; done; exit 1'); r = C.ripara(["muto", "spazio", "programmi"]); c = chiamate()
ok("insieme, con una password sola", r == {"muto": True, "spazio": True, "programmi": False} and c.count("pkexec") == 1, str(r) + c)
finto("pkexec", "exit 126"); ok("password negata", C.ripara(["spazio"]) == {"spazio": None}); chiamate(); C.ripara(["../x", "rm"]); ok("quello che non conosce non lo fa", chiamate() == "")
os.makedirs(H + "/.cache/thumbnails/a"); os.makedirs(H + "/.cache/altro"); C.r_anteprime(); ok("toglie solo le anteprime", os.listdir(H + "/.cache") == ["altro"])
sano(); finto("lpstat", 'case "$1" in -r) echo "scheduler is running";; -p) echo "printer Stampante_di_Anna disabled";; esac'); t = C.rapporto(); ok("il rapporto non dice nomi", "Anna" not in t and "in pausa" in t, t)
# l'aiutante da amministratore: solo i suoi verbi
for v in ([], ["spazio; id"], ["../x"], ["spazio", "altro"]): ok(f"aiutante rifiuta {v}", subprocess.run(["sh", S, *v], capture_output=True).returncode != 0)
# ── stampa ──
P = carica("stampa"); sano(); f = H + "/a b.pdf"; open(f, "wb").write(b"%PDF-1.4"); chiamate()
ok("elenco", P.elenco() == [{"id": "HP_LaserJet", "nome": "HP LaserJet", "scelta": True, "ferma": False}], str(P.elenco())); chiamate()
r = P.stampa(f, "HP_LaserJet", 2, "1-3, 7", True, True); c = chiamate(); ok("stampa", r == "" and all(x in c for x in ("-n 2", "-d HP_LaserJet", "page-ranges=1-3,7", "two-sided-long-edge", "monochrome", f"-- {f}")), c)
ok("pagine", [P.pagine(x) for x in ("", "2", "1–4;6", "3-1", "0", "a", "1 -o x")] == ["", "2", "1-4,6", None, None, None, None])
ok("nomi storti rifiutati", P.stampa(f, "-o x") != "" and not P.scegli("-x") and not P.annulla("a; rm-1") and chiamate() == "")
open(H + "/x.bin", "wb").write(b"\0\1\2"); ok("un file che non si stampa", "non si può" in P.stampa(H + "/x.bin")); ok("un file che non c'è", "non c'è" in P.stampa(H + "/no.pdf"))
from PySide6.QtGui import QImage
i = QImage(20, 20, QImage.Format_RGB32); i.fill(0xff0000); i.save(H + "/f.bmp"); chiamate(); ok("una foto si converte", P.stampa(H + "/f.bmp") == "" and "foto.png" in chiamate())
ok("non lascia file in giro", not [x for x in os.listdir(H + "/run") if x.startswith("orbita-stampa")]); finto("lp", "exit 1"); ok("stampante che rifiuta", "accesa" in P.stampa(f))
shutil.rmtree(H); print("RISULTATO cura e stampa:", "tutto bene" if not male else f"{male} male"); sys.exit(bool(male))
