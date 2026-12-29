"""La stanza chiusa dei comandi di Astro, i controlli di scudo in JSON, i verbi dell'aiutante di root. Va lanciata su un Orbita vero o in un contenitore con bubblewrap."""
import importlib.util, json, os, socket, subprocess, sys, tempfile
R = os.environ.get("R", ""); male = 0
def ok(n, v, x=""):
    global male; male += not v; print(("  BENE  " if v else "  MALE  ") + n, "" if v else x)
C = tempfile.mkdtemp(dir=os.path.expanduser("~")); os.environ["HOME"] = C; os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
def scrivi(p, t): os.makedirs(os.path.dirname(f"{C}/{p}"), exist_ok=True); open(f"{C}/{p}", "w").write(t)
scrivi(".config/orbita/astro.json", "gsk_FINTA"); scrivi(".ssh/id_ed25519", "PRIVATA"); scrivi(".bashrc", "# mio\n"); scrivi("Documenti/a.txt", "ciao"); scrivi(".config/user-dirs.dirs", 'XDG_DOCUMENTS_DIR="$HOME/Documenti"\n'); scrivi(".zsh_history", "SEGRETA")
sys.path.insert(0, R + "/usr/lib/orbita/astro"); p = importlib.util.spec_from_file_location("agente", R + "/usr/lib/orbita/astro/agente.py"); A = importlib.util.module_from_spec(p); p.loader.exec_module(A)
S = A.stanza(); ok("la stanza si apre", bool(S))
if S:
    d = lambda c: subprocess.run([*S, "bash", "-c", c], capture_output=True, text=True, cwd=C)
    ok("legge i documenti", d("cat ~/Documenti/a.txt").stdout == "ciao", d("cat ~/Documenti/a.txt").stderr); d("echo nuovo > ~/Documenti/b.txt; mkdir ~/Cartella"); ok("scrive nei documenti", os.path.exists(C + "/Documenti/b.txt") and os.path.isdir(C + "/Cartella"))
    ok("non vede chiavi e impostazioni", not any(x in d("cat ~/.config/orbita/astro.json ~/.ssh/* ~/.zsh_history; grep -r . ~/.config ~/.ssh").stdout for x in ("gsk_", "PRIVATA", "SEGRETA")))
    r = d("tar -cf t.tar ~ 2>/dev/null; cat t.tar"); ok("nemmeno mettendo via tutta la cartella", "gsk_FINTA" not in r.stdout and "PRIVATA" not in r.stdout)
    d("echo male >> ~/.bashrc; echo male > ~/.config/x"); ok("non tocca quello che parte da solo", open(C + "/.bashrc").read() == "# mio\n" and not os.path.exists(C + "/.config/x"))
    ok("le cartelle in italiano restano", "Documenti" in d("cat ~/.config/user-dirs.dirs").stdout)
    ok("sistema in sola lettura", d("touch /usr/x /etc/x").returncode != 0)
    s = socket.create_server(("127.0.0.1", 0)); q = s.getsockname()[1]; ok("senza rete", d(f"exec 3<>/dev/tcp/127.0.0.1/{q}").returncode != 0 and subprocess.run(["bash", "-c", f"exec 3<>/dev/tcp/127.0.0.1/{q}"]).returncode == 0)
    ok("niente scrivania", d("ls /run/user/$(id -u) 2>/dev/null").stdout.strip() == ""); ok("niente docker", d("docker ps").returncode != 0)
    import re
    g = A.Agente.__new__(A.Agente); g.ferma = lambda: False; g.tt = lambda i, e: i; r = g.lancia("rm Documenti/b.txt"); ok("il cestino funziona", not os.path.exists(C + "/Documenti/b.txt") and os.path.exists(C + "/.local/share/Trash/files/b.txt"), r)
    ok("quello che si approva gira fuori", "gsk_FINTA" in g.lancia("cat ~/.config/orbita/astro.json"))
j = json.loads(subprocess.run([R + "/usr/local/bin/scudo", "json"], capture_output=True, text=True).stdout or "{}"); ok("scudo in JSON", 0 <= j.get("voto", -1) <= 100 and {"firewall", "disco", "apparmor"} <= {c["id"] for c in j["cose"]}, str(j)[:300])
ok("scudo a parole", "/100" in subprocess.run([R + "/usr/local/bin/scudo"], capture_output=True, text=True).stdout)
if os.geteuid() == 0:
    for v in ("", "firewall; id", "../x", "docker"): ok(f"aiutante rifiuta {v!r}", subprocess.run([R + "/usr/local/sbin/orbita-sicurezza-root", v], env={"PATH": "/usr/bin"}, capture_output=True).returncode != 0)
import shutil; shutil.rmtree(C); print("RISULTATO sicurezza", "tutto bene" if not male else f"{male} male"); sys.exit(bool(male))
