#!/bin/bash
# Prove del .zshrc di Orbita: aggiornamento di quello vecchio, prompt con git, tempi.   prove/prova-terminale.sh   (casa finta)
# gira nella macchina di prova (lì ci sono zsh, git e fzf):  curl …/prova.tgz | tar xz -C /tmp/r; bash prova-terminale.sh
R=${R:-/tmp/r}; export HOME=$(mktemp -d) LANG=C.UTF-8 TERM=xterm-256color R; cd "$HOME" || exit
n=0; ok() { if [ "$2" = 0 ]; then echo "  BENE  $1"; else echo "  MALE  $1"; n=$((n+1)); fi; }
Z=$R/etc/skel/.zshrc
up() { python3 -I $R/usr/lib/orbita/benvenuto.py ~/.zshrc $R/usr/lib/orbita/benvenuto.zsh; }
# un .zshrc di prima: senza la riga nuova, con una cosa dell'utente in fondo
python3 - <<'P'
import os
s = open(os.environ["R"] + "/etc/skel/.zshrc").read(); a = s.index("# le aggiunte di Orbita"); b = s.index("# benvenuto")
s = (s[:a] + s[b:]).replace("source /usr/share/orbita/terminale/avvio.zsh\n", "autoload -Uz compinit && compinit -d ~/.cache/zcompdump\n"); open(".zshrc", "w").write(s + "\nalias mio='echo mio'\n")
P
cp .zshrc vecchio; up; ok "quello vecchio si aggiorna" $?
[ "$(grep -c 'source /usr/share/orbita/terminale/orbita.zsh' .zshrc)" = 1 ] && grep -q avvio.zsh .zshrc && ! grep -q 'compinit -d ~' .zshrc; ok "una riga sola, completamento veloce" $?
grep -q "alias mio" .zshrc && cmp -s vecchio .zshrc.prima-del-pianeta; ok "le cose dell'utente restano, con la copia di prima" $?
cp .zshrc a; up; cmp -s a .zshrc; ok "la seconda volta non cambia niente" $?
sed -i '/terminale\/orbita.zsh/d' .zshrc; cp .zshrc a; up; cmp -s a .zshrc; ok "se la riga viene tolta non torna" $?
printf 'export X=1\n' > altro; cp altro .zshrc; rm -f .config/orbita/terminale-aggiunto; up; cmp -s altro .zshrc; ok "un .zshrc tutto dell'utente non si tocca" $?
cp $Z .zshrc; git config --global user.name p; git config --global user.email p@example.invalid; git config --global init.defaultBranch main; git init -q r; cd r; echo a > a; git add a; git commit -qm uno; echo b > b
python3 -I - <<'P'
import os, pty, re, select, sys, time
os.environ.pop("ORBITA_X", None); pid, fd = pty.fork()
if pid == 0: os.environ["TERM_PROGRAM"] = "vscode"; os.execvp("zsh", ["zsh", "-i"])
import fcntl, termios, struct; fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 140, 0, 0))
buf = ""; bad = 0
def leggi(s):
    global buf; t = time.time(); r = ""
    while time.time() - t < s:
        if select.select([fd], [], [], .05)[0]:
            try: r += os.read(fd, 65536).decode(errors="replace")
            except OSError: break
    r = re.sub(r"\x1b\][^\x07]*\x07|\x1b\[[0-9;?=>]*[a-zA-Z]|\x1b[=>]", "", r); return r
def w(t, s=1.2): os.write(fd, t.encode()); return leggi(s)
def ok(n, c, d=""):
    global bad; bad += not c; print("  BENE " if c else "  MALE ", n, "" if c else repr(d[-400:]), flush=True)
r = leggi(3); ok("nel prompt ramo e file cambiati", "main" in r and "●1" in r, r); ok("nessun errore all'avvio", not re.search(r"command not found|parse error|can't change|no such|bad ", r), r)
r = w("git add b\r"); r = w("git commit -qm due\r", 1.5); ok("dopo il commit il pallino sparisce", "●1" not in r.split("╭─")[-1], r)
r = w("sleep 2.2\r", 3.4); ok("dice quanto è durato", "2s" in r, r); r = w("false\r"); ok("dice se è andato male", "✗ 1" in r, r)
r = w("echo uno\r"); ok("la riga vecchia si accorcia", "❯ echo uno" in r, r); ok("la luna sulla riga", "●╌" in r or "━●" in r, r)
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 50, 0, 0)); import signal; os.kill(pid, signal.SIGWINCH); r = leggi(1); r = w("echo due\r"); ok("finestra stretta", all(len(x) <= 50 for x in r.replace("\r", "\n").split("\n")), r)
r = w("cd /\r"); ok("fuori dal progetto niente ramo", "main" not in r, r)
r = w("mkcd ~/n/m; pwd\r"); ok("mkcd", "/n/m" in r.split("pwd")[-1], r); r = w("echo ciao\r"); r = w("\x1b\x1b"); ok("Esc Esc mette sudo", "sudo echo ciao" in r.replace("\x08", ""), r)
os.write(fd, b"\x15exit\r"); time.sleep(.3); sys.exit(bad)
P
n=$((n+$?)); for i in 1 2 3 4 5; do t=$(date +%s%N); TERM_PROGRAM=vscode zsh -ic exit > /dev/null 2>&1; echo "  zsh: $((($(date +%s%N)-t)/1000000)) ms"; done
echo; [ $n = 0 ] && echo "Risultato: tutto bene" || echo "Risultato: $n male"; exit $n
