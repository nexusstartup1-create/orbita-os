#!/usr/bin/python3 -I
"""I comandi di sicurezza di Orbita. Un solo file: il nome con cui lo si chiama decide cosa fa (sono collegamenti in /usr/local/bin).
Regole: spiegano in parole semplici, non mandano niente fuori dal computer senza dirlo, e prima di cambiare qualcosa chiedono."""
import collections, concurrent.futures, getpass, glob, hashlib, io, ipaddress, json, math, os, pwd, re, secrets, shutil, signal, socket, stat, subprocess, sys, tempfile, time, unicodedata, zipfile
from urllib.parse import urljoin, urlsplit

HOME = os.path.expanduser("~")
STATE = os.path.join(os.environ.get("XDG_STATE_HOME") or HOME + "/.local/state", "orbita")
TTY = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
C = lambda c: (lambda t: f"\033[{c}m{t}\033[0m" if TTY else str(t))
BLU, CIEL, ARA, VER, ROS, GRI, FOR = C("1;38;2;110;170;255"), C("38;2;143;211;240"), C("38;2;255;160;60"), C("38;2;120;215;150"), C("38;2;255;120;110"), C("38;2;125;135;155"), C("1")
W = min(shutil.get_terminal_size((90, 24)).columns, 110)


# ── stampa ──
def clean(t):
    """nomi di file, siti e programmi li sceglie chiunque: niente comandi nascosti per il terminale"""
    return "".join(c if c.isprintable() else "�" for c in str(t))
def title(t, sub=""): print("\n  " + BLU(clean(t)) + (GRI("  " + clean(sub)) if sub else "") + "\n")
def row(kind, t, sub=""):
    m = {"ok": VER("●"), "warn": ARA("▲"), "bad": ROS("■"), "info": GRI("○")}[kind]
    print(f"  {m} {clean(t)}")
    if sub:
        for l in sub.split("\n"): print("    " + GRI(clean(l)))
def end(t=""): print(("\n  " + t if t else "") + "\n")
def die(t): print(f"\n  {ROS('■')} {clean(t)}\n", file=sys.stderr); sys.exit(1)
def ask(t):
    if not sys.stdin.isatty(): return False
    try: return input(f"  {ARA('?')} {t} {GRI('[s/N]')} ").strip().lower() in ("s", "si", "sì", "y")
    except EOFError: return False
def out(*c, t=20, inp=None):
    try:
        r = subprocess.run(c, capture_output=True, timeout=t, input=inp, env=dict(os.environ, LC_ALL="C.UTF-8")); return r.returncode, r.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired): return 127, ""
has = shutil.which
def short(p): return "~" + p[len(HOME):] if p == HOME or p.startswith(HOME + "/") else p
def size(n):
    for u in ("byte", "KB", "MB", "GB"):
        if n < 1000 or u == "GB": return f"{n:.0f} {u}" if u == "byte" or n >= 10 else f"{n:.1f} {u}".replace(".", ",")
        n /= 1000
def read(p, n=-1):
    try:
        with open(p, "rb") as f: return f.read(n)
    except OSError: return b""
def text(p): return read(p).decode("utf-8", "replace")
def load(n, d):
    try:
        with open(os.path.join(STATE, n), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return d
def store(n, v):
    os.makedirs(STATE, mode=0o700, exist_ok=True); p = os.path.join(STATE, n)
    fd = os.open(p + "~", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(v, f, ensure_ascii=False, indent=1)
    os.replace(p + "~", p)
def free(p):
    """un nome che non esiste ancora: niente si sovrascrive mai"""
    if not os.path.lexists(p): return p
    a, b = os.path.splitext(p); n = 2
    while os.path.lexists(f"{a} {n}{b}"): n += 1
    return f"{a} {n}{b}"


# ══════════════ scudo: come sta il computer ══════════════
def keys_private():
    for p in glob.glob(HOME + "/.ssh/*"):
        if os.path.isfile(p) and b"PRIVATE KEY" in read(p, 200): yield p
def disk_of(path):
    """(cifrato, è un SSD) per il disco che contiene il percorso"""
    src = out("findmnt", "-nvo", "SOURCE", "-T", path)[1].strip()
    t = out("lsblk", "-srno", "TYPE,ROTA", src)[1].split("\n") if src else []
    return any(x.startswith("crypt") for x in t), any(x.startswith("disk") and x.endswith(" 0") for x in t)
def checks():
    """ogni controllo: (peso, stato, titolo, spiegazione, comando che lo sistema o None, nome)"""
    r = []; add = lambda nome, *a: r.append((*a, nome))
    fw = "ENABLED=yes" in text("/etc/ufw/ufw.conf")
    add("firewall", 20, "ok" if fw else "bad", "Firewall acceso" if fw else "Firewall spento", "" if fw else "Chi è sulla tua rete può provare a entrare.", None if fw else ["sudo", "ufw", "enable"])
    up = [l for l in out("apt-get", "-s", "-o", "Debug::NoLocking=1", "dist-upgrade", t=40)[1].split("\n") if l.startswith("Inst ")]
    sec = [l.split()[1] for l in up if "Debian-Security" in l]
    try: age = (time.time() - max(os.path.getmtime(p) for p in glob.glob("/var/lib/apt/lists/*Release"))) / 86400
    except ValueError: age = 999
    fix = ["sudo", "sh", "-c", "apt-get update && apt-get dist-upgrade"]
    if sec: add("aggiornamenti", 20, "bad", f"{len(sec)} aggiornamenti di sicurezza da installare", ", ".join(sec[:6]) + ("…" if len(sec) > 6 else ""), fix)
    elif age > 10: add("aggiornamenti", 10, "warn", "Aggiornamenti non controllati da " + (f"{age:.0f} giorni" if age < 900 else "sempre"), "", fix)
    else: add("aggiornamenti", 20, "ok", "Nessun aggiornamento di sicurezza in attesa", "", None)
    auto = re.search(r'Unattended-Upgrade "1"', out("apt-config", "dump")[1])
    add("automatici", 5, "ok" if auto else "warn", "Le correzioni di sicurezza si installano da sole" if auto else "Le correzioni di sicurezza non si installano da sole", "", None if auto else ["sudo", "dpkg-reconfigure", "-plow", "unattended-upgrades"])
    if os.path.exists("/run/reboot-required"): add("riavvio", 8, "warn", "Serve un riavvio per completare gli aggiornamenti", "", None)
    enc, _ = disk_of("/")
    add("disco", 10, "ok" if enc else "warn", "Disco cifrato" if enc else "Disco non cifrato", "" if enc else "Chi ti ruba il computer può leggere i file. Si decide installando il sistema;\nintanto proteggi i file importanti con  cripta.", None)
    aa = text("/sys/module/apparmor/parameters/enabled").startswith("Y")
    add("apparmor", 8, "ok" if aa else "warn", "I programmi sono tenuti nei loro limiti (AppArmor)" if aa else "AppArmor spento", "", None)
    st = os.stat(HOME).st_mode
    add("cartella", 6, "ok" if not st & 0o007 else "warn", "La tua cartella è chiusa agli altri utenti" if not st & 0o007 else "Gli altri utenti del computer possono guardare nella tua cartella", "", None if not st & 0o007 else ["chmod", "o-rwx", HOME])
    ks = list(keys_private())
    if ks:
        loose = [k for k in ks if os.stat(k).st_mode & 0o077]
        if loose: add("chiavi", 10, "bad", "Chiavi SSH leggibili da altri", ", ".join(map(short, loose)), ["chmod", "600", *loose])
        nude = [k for k in ks if out("ssh-keygen", "-y", "-P", "", "-f", k)[0] == 0]
        if nude: add("chiavi", 6, "warn", "Chiavi SSH senza password", ", ".join(map(short, nude)) + "\nChi copia il file entra nei tuoi server.", ["ssh-keygen", "-p", "-f", nude[0]])
        if not loose and not nude: add("chiavi", 6, "ok", "Chiavi SSH protette", "", None)
    if out("systemctl", "is-active", "ssh")[1].strip() == "active":
        conf = "".join(map(text, ["/etc/ssh/sshd_config", *glob.glob("/etc/ssh/sshd_config.d/*.conf")]))
        pw = not re.search(r"(?mi)^\s*PasswordAuthentication\s+no", conf)
        add("ssh", 8, "warn" if pw else "ok", "Accesso da remoto (SSH) acceso" + (" anche con la sola password" if pw else ", solo con chiave"), "Se non ti serve, spegnilo." if pw else "", ["sudo", "systemctl", "disable", "--now", "ssh"] if pw else None)
    dk = set()
    for p in glob.glob("/proc/[0-9]*/cmdline"):
        q = read(p).decode("utf-8", "replace").split("\0")
        if q[0].endswith("docker-proxy") and "-host-ip" in q and "-host-port" in q and not q[q.index("-host-ip") + 1].startswith(("127.", "::1")): dk.add(q[q.index("-host-port") + 1])
    if dk: add("docker-porte", 10, "warn", f"Docker apre a tutta la rete: porta {', '.join(sorted(dk, key=int)[:8])}", "Docker scavalca il firewall. Se ti servono solo qui, pubblicale così:  127.0.0.1:PORTA:PORTA", None)
    ports = sorted({x["name"] or f"porta {x['port']}" for x in listening() if not x["local"] and x["port"] not in (68, 546, 5353) and str(x["port"]) not in dk and (x["name"] or x["proto"] == "tcp") and x["name"] != "avahi-daemon"})
    if ports: add("porte", 0 if fw else 8, "info" if fw else "warn", f"In ascolto sulla rete: {', '.join(ports[:6])}", "Il firewall ferma chi chiama da fuori, tranne sulle porte che hai aperto tu." if fw else "Senza firewall chiunque sulla rete li raggiunge.", None)
    db = [os.path.getmtime(p) for p in glob.glob("/var/lib/clamav/daily.*")]
    if db and time.time() - max(db) < 14 * 86400: add("antivirus", 5, "ok", "Antivirus aggiornato", "", None)
    elif has("freshclam"): add("antivirus", 5, "warn", "Elenco dei virus vecchio" if db else "Elenco dei virus mai scaricato", "", ["sudo", "freshclam"])
    miei = out("id", "-nG", pwd.getpwuid(os.getuid()).pw_name)[1].split()          # come sarà al prossimo accesso
    if "docker" in miei: add("docker", 10, "warn", "Puoi usare Docker senza password", "Comodo, ma un programma che gira col tuo nome può usarlo per diventare amministratore.", ["sudo", "gpasswd", "-d", pwd.getpwuid(os.getuid()).pw_name, "docker"])
    if "wireshark" in miei: add("wireshark", 4, "warn", "Puoi catturare il traffico di rete senza password", "Un programma che gira col tuo nome può leggere quello che passa sulla rete.", ["sudo", "gpasswd", "-d", pwd.getpwuid(os.getuid()).pw_name, "wireshark"])
    if os.path.exists("/etc/orbita/telefono") and not os.path.exists(HOME + "/.config/orbita/telefono-acceso"): add("telefono", 3, "warn", "La porta del telefono è aperta, ma il telefono è spento", "", ["sudo", "/usr/local/sbin/orbita-sicurezza-root", "telefono"])
    ch = sentinel_diff() if load("sentinella.json", None) else None
    if ch is None: add("guardia", 5, "warn", "La sentinella non sta guardando", "Ricorda com'è il sistema adesso e ti dice se qualcosa cambia di nascosto.", ["sentinella"])
    else: add("sentinella", 10, "warn" if ch else "ok", f"La sentinella ha notato {len(ch)} cambiamenti" if ch else "Nessun cambiamento sospetto (sentinella)", "Guardali con  sentinella" if ch else "", None)
    return r
def voto(r): return max(0, round(100 - sum(p if s == "bad" else p * .6 for p, s, *_ in r if s in ("bad", "warn"))))
def scudo(a):
    if a[:1] == ["json"]:          # per la pagina Sicurezza delle Impostazioni, che ha le sue parole in ogni lingua
        r = checks(); print(json.dumps({"voto": voto(r), "cose": [{"id": n, "stato": s, "quanti": int((re.findall(r"\d+", t) or [0])[0]), "cosa": clean(d.split("\n")[0]) if n in ("aggiornamenti", "chiavi") else clean(t.partition(": ")[2])} for _, s, t, d, _, n in r]})); return
    title("Scudo", "come sta la sicurezza di questo computer")
    r = checks(); v = voto(r)
    for w, s, t, d, f, _ in sorted(r, key=lambda x: ("bad", "warn", "info", "ok").index(x[1])):
        row(s, t, d)
        if f and "ripara" not in a and f != ["sentinella"]: print("    " + CIEL(" ".join(f if f[1] != "sh" else [f[0], "sh -c", repr(f[3])])))
    n = round(v / 100 * 30); k = VER if v >= 80 else ARA if v >= 55 else ROS
    print("\n  " + k("━" * n) + GRI("━" * (30 - n)) + "  " + k(FOR(f"{v}/100")))
    todo = [x for x in r if x[4]]
    if "ripara" in a:
        if not todo: return end("Non c'è niente che possa sistemare da solo.")
        print()
        for _, _, t, _, f, _ in todo:
            if ask(f"{t}. Lancio {CIEL(' '.join(f))} ?"): subprocess.run(f)
        return end("Rilancia  scudo  per vedere com'è adesso.")
    end((f"{BLU('scudo ripara')} sistema {f"{len(todo)} cose, chiedendoti prima di ognuna" if len(todo) > 1 else "quello che si può, chiedendoti prima"}.  " if todo else "") + f"{BLU('scudo comandi')} mostra gli altri comandi.")


# ══════════════ chi: chi parla con internet ══════════════
def ss(*a):
    r = []
    for l in out("ss", "-H", "-n", *a)[1].split("\n"):
        f = l.split()
        if len(f) < 6: continue
        m = re.search(r'\(\("([^"]+)",pid=(\d+)', l); lo, re_ = f[4], f[5]
        ip = lambda x: x.rpartition(":")[0].strip("[]").split("%")[0].removeprefix("::ffff:")
        r.append({"proto": f[0], "ip": ip(lo), "port": int(lo.rpartition(":")[2]) if lo.rpartition(":")[2].isdigit() else 0, "to": ip(re_), "tport": int(re_.rpartition(":")[2]) if re_.rpartition(":")[2].isdigit() else 0,
                  "name": m[1] if m else "", "pid": int(m[2]) if m else 0})
    return r
def listening():
    r = ss("-tulp")
    for x in r: x["local"] = x["ip"].startswith("127.") or x["ip"] == "::1"
    return r
def rdns(ip):
    try: return socket.gethostbyaddr(ip)[0]
    except OSError: return ""
def names(ips):
    ex = concurrent.futures.ThreadPoolExecutor(24); f = {ip: ex.submit(rdns, ip) for ip in ips}
    concurrent.futures.wait(f.values(), timeout=2.5); r = {ip: x.result() if x.done() else "" for ip, x in f.items()}; ex.shutdown(wait=False, cancel_futures=True); return r
def exe(pid):
    try: return os.readlink(f"/proc/{pid}/exe")
    except OSError: return ""
def odd(path):
    if path.endswith(" (deleted)"): return "il suo file non c'è più: aggiornato da poco (riaprilo) oppure nascosto"
    if path.startswith(("/tmp/", "/var/tmp/", "/dev/shm/")): return "gira da una cartella temporanea: i programmi seri non lo fanno"
    if path.startswith((HOME + "/Scaricati/", HOME + "/Downloads/")): return "gira direttamente dagli Scaricati"
    return ""
CLEAR = {21: "FTP", 23: "Telnet", 25: "posta", 80: "HTTP", 110: "posta POP3", 143: "posta IMAP"}
def ss_fix():
    """con un filtro di stato ss toglie la colonna dello stato: la si chiede senza filtro e si tolgono quelle in ascolto"""
    return [x for x in ss("-tupa") if x["tport"]]
def chi(a):
    raw = lambda: [dict(x, lan=ipaddress.ip_address(x["to"]).is_private) for x in ss_fix() if re.match(r"^[0-9a-f.:]+$", x["to"]) and not ipaddress.ip_address(x["to"]).is_loopback and x["tport"] != 67]
    if "dal-vivo" in a or "vivo" in a:
        title("Chi", "connessioni nuove, mentre nascono · Ctrl+C per uscire"); seen = {(x["pid"], x["to"], x["tport"]) for x in raw()}
        try:
            while True:
                new = [x for x in raw() if (x["pid"], x["to"], x["tport"]) not in seen]; seen |= {(x["pid"], x["to"], x["tport"]) for x in new}; n = names({x["to"] for x in new}) if new else {}
                for x in new:
                    o = odd(exe(x["pid"])) or ("non cifrata: " + CLEAR[x["tport"]] if x["tport"] in CLEAR else "")
                    print(f"  {GRI(time.strftime('%H:%M:%S'))}  {BLU(clean(x['name'] or 'sistema').ljust(18))} → {clean(n.get(x['to']) or x['to'])}{GRI(':' + str(x['tport']))}  {ARA(o) if o else ''}", flush=True)
                time.sleep(.7)
        except KeyboardInterrupt: return end()
    title("Chi", "i programmi che stanno parlando con la rete adesso"); cs = raw(); n = names({x["to"] for x in cs}); g = collections.defaultdict(list)
    for x in cs: g[(x["name"] or "di sistema", x["pid"])].append(x)
    warn = 0
    for (name, pid), l in sorted(g.items(), key=lambda t: -len(t[1])):
        o = odd(exe(pid)) if pid else ""; warn += bool(o); print(f"  {(ARA('▲') if o else VER('●'))} {FOR(clean(name))} {GRI(f'{len(l)} connessioni' if len(l) > 1 else '1 connessione')}{GRI('  ' + clean(short(exe(pid)))) if pid else ''}")
        if o: print("    " + ARA(o))
        for ip, port, lan in list(dict.fromkeys((x["to"], x["tport"], x["lan"]) for x in l))[:8]:
            c = port in CLEAR; warn += c; print(f"      {clean(n.get(ip) or ip)}{GRI(':' + str(port))}{GRI('  sulla tua rete') if lan else ''}{ARA('  non cifrata (' + CLEAR[port] + ')') if c else ''}")
    if not cs: row("ok", "Nessuno: in questo momento niente parla con la rete.")
    ls = [x for x in listening() if not x["local"]]
    if ls:
        print("\n  " + BLU("In attesa di chiamate da fuori"))
        for t in sorted({(x["name"] or "di sistema", x["proto"], x["port"]) for x in ls}): print(f"    {clean(t[0])} {GRI(f'{t[1]} {t[2]}')}")
    if any(not x["pid"] for x in cs + ls) and os.geteuid(): print("\n  " + GRI("«di sistema» sono i programmi di altri utenti: per i nomi  sudo chi"))
    end((ARA(f"{warn} cose da guardare.  ") if warn else "") + GRI("Per vederle nascere:  chi dal-vivo"))


# ══════════════ controlla: un file o un link, prima di aprirlo ══════════════
RUN = {"exe", "msi", "scr", "bat", "cmd", "com", "ps1", "vbs", "js", "jse", "wsf", "hta", "lnk", "jar", "sh", "bash", "run", "bin", "appimage", "desktop", "deb", "rpm", "py", "pl", "apk", "iso", "img", "dmg", "pkg"}
DOCS = {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "odt", "ods", "jpg", "jpeg", "png", "gif", "webp", "mp3", "mp4", "mov", "txt", "csv", "zip"}
BADCODE = ((r"(curl|wget)[^\n|;]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", "scarica qualcosa da internet e lo esegue subito"), (r"base64\s+(-d|--decode)|b64decode|fromCharCode|FromBase64String", "contiene codice nascosto in base64"),
           (r"/dev/tcp/|\bnc\b[^\n]*\s-e\b|socket\.socket[\s\S]{0,300}(subprocess|pty\.spawn)", "apre un canale verso un altro computer (comando a distanza)"), (r"rm\s+-[a-z]*r[a-z]*f?[a-z]*\s+(--no-preserve-root|/\s|/\*|~|\$HOME)", "cancella cartelle intere"),
           (r"\.ssh/|login\.keyring|logins\.json|Login Data|cookies\.sqlite|\.aws/credentials|wallet\.dat", "tocca chiavi, password o cookie salvati"), (r"crontab\b|/etc/cron|autostart|systemctl[^\n]*enable|\.(bash|zsh)rc|\.profile", "si mette in avvio automatico"),
           (r"chmod\s+(u\+s|\+s|[42]7)|setuid\(0|NOPASSWD", "cerca di ottenere permessi da amministratore"), (r"xmrig|stratum\+tcp|cryptonight", "sembra un programma che usa il computer per fare criptovalute"), (r"\bmkfs\.|dd\s[^\n]*of=/dev/(sd|nvme|vd)", "scrive direttamente sui dischi"),
           (r"(ufw|iptables)[^\n]*(disable|-F)|setenforce 0|history -c", "spegne protezioni o cancella le tracce"))
def hidden(n): return any(unicodedata.category(c) in ("Cf", "Cc") for c in n)
def code(t): return [d for p, d in BADCODE if re.search(p, t, re.I)]
def office(z, add):
    ns = z.namelist()
    if any(n.lower().endswith("vbaproject.bin") for n in ns): add("bad", "Contiene macro: programmi che partono aprendo il documento", "È il trucco più usato nelle email. Se ti chiede di «abilitare il contenuto», non farlo.")
    for n in [n for n in ns if n.endswith(".rels")][:60]:
        if z.getinfo(n).file_size < 2_000_000 and re.search(rb'(attachedTemplate|oleObject|frame)"[^>]*TargetMode="External"|TargetMode="External"[^>]*(attachedTemplate|oleObject|frame)"', z.read(n)): add("bad", "Scarica un pezzo da internet appena lo apri", ""); break
def inspect(p, av=True):
    """i risultati di un file: (gravità, titolo, spiegazione)"""
    r = []; add = lambda *x: r.append(x); n = os.path.basename(p); part = n.lower().split("."); ext = part[-1] if len(part) > 1 else ""; head = read(p, 4096); big = os.path.getsize(p)
    mime = out("file", "-b", "--mime-type", "--", p)[1].strip()
    if hidden(n): add("bad", "Il nome contiene caratteri invisibili", "Servono a far sembrare il file di un altro tipo.")
    if len(part) > 2 and part[-2] in DOCS and ext in RUN: add("bad", f"Si finge un .{part[-2]} ma è un .{ext}", "Doppia estensione: un trucco classico.")
    elf, pe = head[:4] == b"\x7fELF", head[:2] == b"MZ"
    if (elf or pe or head[:2] == b"#!") and ext in DOCS and ext != "txt": add("bad", f"Dice di essere .{ext}, ma è un programma", "")
    elif elf or pe: add("warn", "È un programma" + (" per Windows" if pe else ""), "Aprilo solo se sai chi lo ha fatto. Per provarlo chiuso a chiave:  gabbia FILE" if elf else "")
    if ext in ("pdf", "jpg", "jpeg", "png", "zip") and not (elf or pe):
        want = {"pdf": "pdf", "jpg": "jpeg", "jpeg": "jpeg", "png": "png", "zip": "zip"}[ext]
        if want not in mime and head: add("warn", f"L'estensione dice .{ext}, il contenuto dice {mime}", "")
    script = head[:2] == b"#!" or ext in ("sh", "bash", "py", "pl", "js", "ps1", "bat", "cmd", "vbs", "desktop") or mime in ("text/x-shellscript", "text/x-python")
    if script and big < 5_000_000:
        t = text(p); f = code(t)
        for d in f: add("bad" if re.search("scarica|canale|nascosto|criptovalute|cancella|dischi", d) else "warn", "Lo script " + d, "")
        if not f: add("info", "È uno script, senza niente di strano a prima vista", "Leggilo comunque prima di lanciarlo.")
        if ext == "desktop" and (m := re.search(r"(?m)^Exec=(.*)", t)): add("info", "Aprendolo lancia: " + m[1][:160], "")
    if mime == "application/pdf" and big < 200_000_000:
        d = read(p)
        if re.search(rb"/Launch\b", d): add("bad", "Il PDF prova a lanciare un programma", "")
        if re.search(rb"/(JavaScript|JS)\b", d): add("warn", "Il PDF contiene codice JavaScript", "Raro nei documenti normali.")
        if re.search(rb"/EmbeddedFiles?\b", d): add("warn", "Il PDF nasconde altri file al suo interno", "")
    if head[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(p) as z:
                i = z.infolist(); tot = sum(x.file_size for x in i); run = [x.filename for x in i if x.filename.lower().rsplit(".", 1)[-1] in RUN]
                if any(x.filename in ("[Content_Types].xml",) for x in i): office(z, add)
                elif run and ext not in ("jar", "apk"): add("warn", f"Dentro ci sono {len(run)} file eseguibili", ", ".join(run[:5]))
                if big and tot / big > 200 and tot > 1e9: add("bad", f"Bomba compressa: {size(big)} che diventano {size(tot)}", "Aprendola riempirebbe il disco.")
                if any(x.filename.startswith("/") or ".." in x.filename.split("/") for x in i): add("bad", "Cerca di scrivere file fuori dalla sua cartella", "")
                if any(x.flag_bits & 1 for x in i): add("warn", "È protetto da password: l'antivirus non può guardarci dentro", "Spesso si fa apposta. Diffida se la password era nella stessa email.")
        except (zipfile.BadZipFile, OSError, RuntimeError): add("warn", "L'archivio è rovinato", "")
    if head[:8] == bytes.fromhex("d0cf11e0a1b11ae1") and re.search(rb"V\0B\0A|_VBA_PROJECT|A\0u\0t\0o\0O\0p\0e\0n", read(p, 50_000_000)): add("bad", "Vecchio documento Office con macro", "Le macro sono programmi: non abilitarle.")
    if av:
        if not has("clamscan") or not glob.glob("/var/lib/clamav/*.c[lv]d"): add("info", "Antivirus non pronto: manca l'elenco dei virus", "sudo freshclam")
        else:
            if TTY: print("  " + GRI("cerco virus conosciuti…"), end="\r", flush=True)
            c, o = out("clamscan", "--no-summary", "--max-filesize=500M", "--max-scansize=1000M", "--", p, t=300)
            if TTY: print(" " * 40, end="\r")
            m = re.search(r": (.+) FOUND", o)
            add(*(("bad", "VIRUS: " + m[1], "Non aprirlo. Per eliminarlo:  distruggi FILE") if m else ("ok", "Nessun virus conosciuto", "") if c == 0 else ("info", "L'antivirus non è riuscito a leggerlo", "")))
    return mime, r
BRANDS = "paypal amazon apple google microsoft netflix facebook instagram whatsapp telegram spotify steampowered ebay subito postepay poste intesasanpaolo unicredit bancomat nexi satispay revolut agenziaentrate inps spid aruba libero dhl fedex brt binance coinbase metamask github dropbox linkedin".split()
SHORT = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly", "cutt.ly", "rebrand.ly", "shorturl.at", "rb.gy", "t.ly", "tiny.cc", "buff.ly", "s.id"}
TWO = {"co", "com", "gov", "org", "net", "ac", "edu"}
def base(h):
    p = h.split("."); return ".".join(p[-3:] if len(p) > 2 and len(p[-1]) == 2 and p[-2] in TWO else p[-2:])
def dist(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q, d[0] = d[0], i
        for j, y in enumerate(b, 1): q, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, q + (x != y))
    return d[-1]
def link(u):
    r = []; add = lambda *x: r.append(x)
    if "://" not in u: u = "https://" + u
    try: s = urlsplit(u); h = (s.hostname or "").rstrip("."); port = s.port
    except ValueError: return "", [("bad", "L'indirizzo non è scritto in modo valido", "")]
    if not h: return "", [("bad", "Non c'è nessun sito in questo indirizzo", "")]
    try: puny = h.encode("idna").decode()
    except UnicodeError: puny = h
    b = base(puny.lower()); main = b.split(".")[0]
    if s.scheme not in ("http", "https"): add("bad", f"Non è una pagina web: è «{s.scheme}»", "")
    if "@" in s.netloc: add("bad", f"Quello prima della @ è finto: il sito vero è {h}", "")
    if "xn--" in puny: add("bad", "Usa lettere di altri alfabeti che sembrano le nostre", f"Il nome vero è {puny}")
    try: ipaddress.ip_address(h); add("warn", "È un indirizzo numerico, non un nome", "I siti veri hanno un nome."); b = h; main = ""
    except ValueError: pass
    plain = main.translate(str.maketrans("0135$", "oless")).replace("rn", "m").replace("vv", "w")
    for w in BRANDS:
        if main == w: break
    else:
        near = next((w for w in BRANDS if main and (plain == w or (len(w) > 5 and dist(main, w) == 1))), None); sub = next((w for w in BRANDS if len(w) > 3 and re.search(rf"(^|[.-]){w}([.-]|$)", h.lower())), None)
        if near: add("bad", f"Imita «{near}», ma il sito vero è {b}", "Una lettera cambiata: è così che rubano le password.")
        elif sub: add("bad", f"Nomina «{sub}», ma il sito è {b}", "Conta solo la parte finale del nome: il resto lo scrive chi vuole.")
    if b in SHORT: add("warn", "Link accorciato: non si vede dove porta", f"controlla --segui {u}")
    if s.scheme == "http": add("warn", "Connessione non cifrata", "Non scriverci password o dati.")
    if h.count(".") > 4: add("warn", "Il nome è fatto di troppi pezzi", "")
    if port and port not in (80, 443): add("warn", f"Usa una porta insolita ({port})", "")
    e = s.path.lower().rsplit(".", 1)[-1]
    if "." in s.path and e in RUN: add("warn", f"Scarica un programma (.{e})", "")
    if h.rsplit(".", 1)[-1] in ("zip", "mov", "top", "xyz", "icu", "click", "tk", "ml", "gq", "cf", "buzz", "rest"): add("warn", f"Il finale .{h.rsplit('.', 1)[-1]} è molto usato per le truffe", "")
    return b, r
def follow(u):
    """i passaggi di un link, chiedendo solo le intestazioni; mai verso la rete di casa"""
    if "://" not in u: u = "https://" + u
    ch = [u]
    for _ in range(10):
        s = urlsplit(ch[-1])
        if s.scheme not in ("http", "https"): break
        try: addrs = {x[4][0] for x in socket.getaddrinfo(s.hostname, s.port or (443 if s.scheme == "https" else 80))}
        except OSError: break
        if any(not ipaddress.ip_address(x.split("%")[0]).is_global for x in addrs): break
        o = out("curl", "-sI", "--proto", "=http,https", "-m", "8", "-A", "Mozilla/5.0", "--", ch[-1], t=10)[1]; m = re.search(r"(?mi)^location:\s*(\S+)", o)
        if not m: break
        n = urljoin(ch[-1], m[1])
        if n in ch: break
        ch.append(n)
    return ch
def verdict(r):
    s = {x[0] for x in r}; print()
    if "bad" in s: print("  " + ROS(FOR("Non aprirlo.")))
    elif "warn" in s: print("  " + ARA(FOR("Con prudenza.")))
    else: print("  " + VER(FOR("Non vedo niente di strano.")) + GRI("  Nessun controllo è perfetto: conta anche chi te l'ha mandato."))
    return 2 if "bad" in s else 1 if "warn" in s else 0
def controlla(a):
    seg = "--segui" in a; a = [x for x in a if x != "--segui"]; worst = 0
    if not a: die("Cosa controllo?   controlla FILE     controlla https://…     controlla --segui LINK")
    for x in a:
        if os.path.isdir(x):
            title("Controlla", clean(short(os.path.abspath(x)))); fs = [os.path.join(d, f) for d, _, n in os.walk(x) for f in n]; fs = [f for f in fs if os.path.isfile(f) and not os.path.islink(f)]; bad = 0
            for f in fs[:5000]:
                for k, t, d in inspect(f, av=False)[1]:
                    if k == "bad": bad += 1; row("bad", os.path.relpath(f, x) + ": " + t)
            print("  " + GRI(f"cerco virus in {len(fs)} file…")); o = out("clamscan", "-ri", "--no-summary", "--", x, t=1800)[1]
            for m in re.finditer(r"(?m)^(.*): (.+) FOUND$", o): bad += 1; row("bad", os.path.relpath(m[1], x) + ": VIRUS " + m[2])
            if not bad: row("ok", f"{len(fs)} file, niente di pericoloso")
            worst = max(worst, 2 if bad else 0); end(); continue
        if os.path.isfile(x):
            mime, r = inspect(x); title("Controlla", clean(os.path.basename(x)))
            for t in r: row(*t)
            h = hashlib.sha256()
            with open(x, "rb") as f:
                while b := f.read(1 << 20): h.update(b)
            print("\n  " + GRI(f"{mime}  ·  {size(os.path.getsize(x))}\n  sha256 {h.hexdigest()}")); worst = max(worst, verdict(r)); end(); continue
        if "://" not in x and ("." not in x or "/" in x[:2]): die(f"Non trovo «{x}»")
        ch = follow(x) if seg else [x]; title("Controlla", "un link" + (", seguendolo" if seg else ", senza aprirlo"))
        for i, u in enumerate(ch): print("  " + GRI("→ " if i else "  ") + clean(u[:W - 6]))
        b, r = link(ch[-1]); print()
        if seg and not link(ch[0])[0] == b: row("info", f"Alla fine porta su {b}")
        elif b: print("  " + GRI("il sito è ") + FOR(clean(b)) + "\n")
        for t in r: row(*t)
        worst = max(worst, verdict(r)); end()
    sys.exit(worst)


# ══════════════ gabbia: provare un programma chiuso a chiave ══════════════
def gabbia(a):
    try: return _gabbia(a)
    finally:
        for d in glob.glob(HOME + f"/.cache/orbita-gabbia-{os.getpid()}-*"): subprocess.run(["chmod", "-R", "u+rwX", "--", d], capture_output=True); shutil.rmtree(d, ignore_errors=True)
def _gabbia(a):
    net = win = False
    while a and a[0] in ("--rete", "--finestre"): net |= a[0] == "--rete"; win |= a[0] == "--finestre"; a = a[1:]
    if not has("bwrap"): die("Manca bubblewrap:  sudo apt install bubblewrap")
    os.makedirs(HOME + "/.cache", exist_ok=True); IN = "/home/gabbia"
    for d in glob.glob(HOME + "/.cache/orbita-gabbia-*"):                         # stanze rimaste da una gabbia interrotta di colpo
        if not os.path.exists("/proc/" + os.path.basename(d).split("-")[2]): shutil.rmtree(d, ignore_errors=True)
    room = tempfile.mkdtemp(prefix=f"orbita-gabbia-{os.getpid()}-", dir=HOME + "/.cache")
    b = ["bwrap", "--unshare-all", "--die-with-parent", "--hostname", "gabbia", "--clearenv", "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/run", "--tmpfs", "/var", "--bind", room, IN, "--chdir", IN]
    for d in ("bin", "sbin", "lib", "lib64"):
        if os.path.islink("/" + d): b += ["--symlink", os.readlink("/" + d), "/" + d]
        elif os.path.isdir("/" + d): b += ["--ro-bind", "/" + d, "/" + d]
    if not sys.stdin.isatty() or text("/proc/sys/dev/tty/legacy_tiocsti").strip() != "0": b += ["--new-session"]
    env = {"HOME": IN, "USER": "gabbia", "PATH": "/usr/local/bin:/usr/bin:/bin:/usr/games", "TERM": os.environ.get("TERM", "xterm-256color"), "LANG": os.environ.get("LANG", "C.UTF-8"), "PS1": "gabbia $ ", "APPIMAGE_EXTRACT_AND_RUN": "1"}
    if net:
        b += ["--share-net"]; rc = os.path.realpath("/etc/resolv.conf")
        if rc != "/etc/resolv.conf" and os.path.exists(rc): b += ["--ro-bind", rc, rc]
    if win:
        w = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), os.environ.get("WAYLAND_DISPLAY", ""))
        if not stat.S_ISSOCK(os.stat(w).st_mode if os.path.exists(w) else 0): die("Le finestre si possono aprire solo dalla scrivania")
        b += ["--perms", "0700", "--dir", "/run/user", "--ro-bind", w, "/run/user/wayland-0"]; env |= {"XDG_RUNTIME_DIR": "/run/user", "WAYLAND_DISPLAY": "wayland-0", "QT_QPA_PLATFORM": "wayland", "GDK_BACKEND": "wayland", "LIBGL_ALWAYS_SOFTWARE": "1", "GSK_RENDERER": "cairo"}
    cmd, given = [], set()
    for i, x in enumerate(a):
        if os.path.exists(x) and not os.path.realpath(x).startswith(("/usr/", "/etc/", "/dev/", "/proc/")) and ("/" in x or not (i == 0 and has(x))):           # i file che nomini entrano, in sola lettura
            r = os.path.realpath(x); n = os.path.basename(r)
            if HOME.startswith(r.rstrip("/")): die("Non posso mettere nella gabbia tutta la tua cartella: scegline una più piccola")
            if n in given: die(f"Due file con lo stesso nome: {n}")
            given.add(n); b += ["--ro-bind", r, f"{IN}/{n}"]; h = read(r, 200)
            if i == 0 and os.path.isfile(r) and not os.access(r, os.X_OK):       # script o programma senza il permesso di partire
                if h[:2] == b"#!": cmd += h[2:].split(b"\n")[0].decode("utf-8", "replace").split()
                elif h[:4] == b"\x7fELF":
                    b = b[:-3]; os.makedirs(room, exist_ok=True); shutil.copy(r, f"{room}/{n}"); os.chmod(f"{room}/{n}", 0o700)
                else: die(f"«{n}» non è un programma. Per aprirlo con uno:  gabbia --finestre PROGRAMMA «{n}»")
            cmd.append(f"{IN}/{n}")
        else: cmd.append(x)
    for k, v in env.items(): b += ["--setenv", k, v]
    title("Gabbia", "senza internet" if not net else "con internet"); print("  " + GRI("Vede solo i programmi del sistema e i file che gli hai dato. La sua cartella sparisce alla fine.") + "\n", flush=True)
    for g in (signal.SIGTERM, signal.SIGHUP): signal.signal(g, lambda *_: sys.exit(143))      # finestra chiusa: si pulisce lo stesso
    signal.signal(signal.SIGINT, signal.SIG_IGN); c = subprocess.run(b + ["--"] + (cmd or ["bash", "--norc"]), preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL)).returncode
    made = [os.path.relpath(os.path.join(d, f), room) for d, _, n in os.walk(room) for f in n]; made = [m for m in made if m not in given]
    print()
    if made: row("warn" if any(re.search(r"autostart|\.(bash|zsh)rc|\.profile|systemd|\.ssh", m) for m in made) else "info", f"Ha creato {len(made)} file nella sua cartella finta", "\n".join(made[:12]) + ("\n…" if len(made) > 12 else ""))
    else: row("ok", "Non ha lasciato nessun file")
    end(GRI(f"uscita {c}")); return c


# ══════════════ cripta / decripta ══════════════
def need_age():
    if not has("age"): die("Manca age:  sudo apt install age")
def cripta(a):
    need_age()
    if not a: die("Cosa cifro?   cripta FILE o CARTELLA")
    os.umask(0o077)
    for x in a:
        p = os.path.realpath(x)
        if not os.path.exists(p): die(f"Non trovo «{x}»")
        d = os.path.isdir(p); o = free(p + (".tar.age" if d else ".age")); tmp = o + ".parte"
        title("Cripta", clean(short(p))); print("  " + GRI("Scegli una password lunga. Se la dimentichi, nessuno può recuperare il file.\n  Lasciala vuota e te ne creo una io: scrivila da qualche parte.") + "\n", flush=True)
        try:
            if d:
                t = subprocess.Popen(["tar", "-C", os.path.dirname(p), "-cf", "-", "--", os.path.basename(p)], stdout=subprocess.PIPE); c = subprocess.run(["age", "-p", "-o", tmp], stdin=t.stdout).returncode; t.stdout.close(); c = t.wait() or c
            else: c = subprocess.run(["age", "-p", "-o", tmp, "--", p]).returncode
            if c or not os.path.exists(tmp): die("Non cifrato: l'originale non è stato toccato")
            os.rename(tmp, o)
        finally:
            if os.path.exists(tmp): os.remove(tmp)
        print(); row("ok", f"Fatto: {short(o)}  ({size(os.path.getsize(o))})", f"L'originale c'è ancora. Prova prima ad aprire la copia ( decripta «{os.path.basename(o)}» ),\npoi, se vuoi, eliminalo con  distruggi «{os.path.basename(p)}»"); end()
def decripta(a):
    need_age()
    if not a: die("Cosa apro?   decripta FILE.age")
    os.umask(0o077)
    for x in a:
        p = os.path.realpath(x)
        if not os.path.isfile(p): die(f"Non trovo «{x}»")
        if not re.match(rb"age-encryption\.org/|-----BEGIN AGE", read(p, 40)): die(f"«{x}» non è un file cifrato con  cripta")
        d = p.endswith(".tar.age"); b = p[:-4] if p.endswith(".age") else p + ".aperto"; tmp = tempfile.mkdtemp(prefix=".decripta-", dir=os.path.dirname(p))
        title("Decripta", clean(short(p)))
        try:
            if subprocess.run(["age", "-d", "-o", tmp + "/f", "--", p]).returncode: die("Password sbagliata, o file rovinato")
            if d:
                os.mkdir(tmp + "/d")
                if subprocess.run(["tar", "-C", tmp + "/d", "--no-same-owner", "-xf", tmp + "/f"]).returncode: die("L'archivio è rovinato")
                n = os.listdir(tmp + "/d"); src = tmp + "/d/" + n[0] if len(n) == 1 else tmp + "/d"; o = free(os.path.join(os.path.dirname(p), n[0]) if len(n) == 1 else b[:-4])
            else: src, o = tmp + "/f", free(b)
            os.rename(src, o)
        finally: shutil.rmtree(tmp, ignore_errors=True)
        print(); row("ok", "Aperto: " + short(o)); end()


# ══════════════ distruggi ══════════════
def distruggi(a):
    if not a: die("Cosa elimino per sempre?   distruggi FILE o CARTELLA")
    fs, ds, ln = [], [], []; prot = {"/", "/home", "/root", HOME, *(HOME + "/" + x for x in (".config", ".local", ".ssh", "Documenti", "Scrivania", "Immagini", "Scaricati", "Video", "Musica"))}
    for x in a:
        p = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(x))), os.path.basename(os.path.abspath(x)))
        if not os.path.lexists(p): die(f"Non trovo «{x}»")
        if p in prot or os.path.ismount(p) or not (p.startswith((HOME + "/", "/tmp/", "/media/", "/run/media/"))): die(f"«{short(p)}» è una cartella importante: non la distruggo")
        if os.path.islink(p): ln.append(p)
        elif os.path.isdir(p):
            for d, sub, n in os.walk(p):
                if d != p and os.path.ismount(d): die(f"Dentro c'è un altro disco ({short(d)}): prima scollegalo")
                ds.append(d)
                for f in n + [s for s in sub if os.path.islink(d + "/" + s)]: (ln if os.path.islink(d + "/" + f) else fs).append(d + "/" + f)
        else: fs.append(p)
    bad = [f for f in fs if not stat.S_ISREG(os.lstat(f).st_mode)]; fs = [f for f in fs if f not in set(bad)]
    title("Distruggi", "non passa dal cestino e non si torna indietro")
    for f in (fs + ln)[:10]: print("    " + clean(short(f)))
    if len(fs) + len(ln) > 10: print("    " + GRI(f"… e altri {len(fs) + len(ln) - 10}"))
    print(f"\n  {FOR(str(len(fs) + len(ln)))} file, {size(sum(os.path.getsize(f) for f in fs))}")
    if fs and disk_of(fs[0])[1]: print("  " + ARA("▲") + GRI(" È un disco SSD: può tenere copie che non si raggiungono. Per i segreti veri cifra il file dall'inizio."))
    print()
    if not sys.stdin.isatty(): die("Serve la tua conferma: lancialo da un terminale")
    try: r = input(f"  Per confermare scrivi {ROS('distruggi')}: ")
    except EOFError: r = ""
    if r.strip().lower() != "distruggi": return end("Annullato: non ho toccato niente.")
    ko = [f for f in fs if subprocess.run(["shred", "-f", "-u", "-z", "-n", "1", "--", f], capture_output=True).returncode]
    for f in ln + bad:
        try: os.remove(f)
        except OSError: ko.append(f)
    for d in sorted(ds, key=len, reverse=True):
        try: os.rmdir(d)
        except OSError: pass
    print(); row("bad" if ko else "ok", f"{len(ko)} file non eliminati" if ko else "Eliminati per sempre", "\n".join(map(short, ko[:8]))); end()


# ══════════════ pulisci: togliere i dati nascosti ══════════════
def pulisci(a):
    if not a: die("Cosa pulisco?   pulisci FOTO.jpg …")
    if not has("exiftool"): die("Manca exiftool:  sudo apt install libimage-exiftool-perl")
    for x in a:
        p = os.path.realpath(x)
        if not os.path.isfile(p): die(f"Non trovo «{x}»")
        b, e = os.path.splitext(p); e = e.lower(); o = free(f"{b}-pulito{e}"); title("Pulisci", clean(os.path.basename(p)))
        if e in (".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp"):
            try:
                with zipfile.ZipFile(p) as z, zipfile.ZipFile(o, "x", zipfile.ZIP_DEFLATED) as w:
                    who = set()
                    for i in z.infolist():
                        d = z.read(i)
                        if i.filename in ("docProps/core.xml", "docProps/app.xml", "meta.xml"):
                            who |= {t.decode("utf-8", "replace") for t in re.findall(rb"<(?:dc:creator|cp:lastModifiedBy|Company|meta:initial-creator)>([^<]+)<", d)}
                            d = re.sub(rb"(<(dc:creator|cp:lastModifiedBy|Company|Manager|dc:title|dc:subject|dc:description|cp:keywords|meta:initial-creator|dcterms:created|dcterms:modified|meta:creation-date|dc:date|cp:lastPrinted|meta:generator)(?: [^>]*)?>)[^<]*(</)", lambda m: m[1] + (b"2000-01-01T00:00:00Z" if b"date" in m[2] or b"dcterms" in m[2] or b"Printed" in m[2] else b"") + m[3], d)
                        w.writestr(zipfile.ZipInfo(i.filename), d, zipfile.ZIP_STORED if i.filename == "mimetype" else zipfile.ZIP_DEFLATED)
            except zipfile.BadZipFile: die("Il documento è rovinato")
            row("info", "Tolti autore, azienda e date" + (": " + ", ".join(sorted(who)) if who else "")); row("info", "Commenti e revisioni restano", "Se ce ne sono, toglili dal programma con cui l'hai scritto."); row("ok", "Copia pulita: " + short(o)); end(); continue
        try: m = json.loads(out("exiftool", "-j", "-G1", "-c", "%.5f", "--", p)[1])[0]
        except (ValueError, IndexError): m = {}
        g = lambda *k: next((str(v) for n, v in m.items() if n.split(":")[-1] in k and v), "")
        if e == ".pdf": die("Nei PDF i dati tolti si possono recuperare: esportalo di nuovo dal programma con cui l'hai fatto")
        if pos := g("GPSPosition"): row("bad", "Diceva dove è stata scattata: " + pos)
        for t, v in (("Fatta con", " ".join(dict.fromkeys((g("Make") + " " + g("Model")).split()))), ("Numero di serie", g("SerialNumber", "InternalSerialNumber", "LensSerialNumber")), ("Quando", g("DateTimeOriginal", "CreateDate")), ("Autore", g("Artist", "Author", "Creator", "By-line", "OwnerName")), ("Programma", g("Software", "CreatorTool"))):
            if v.strip(): row("warn", f"{t}: {v}")
        c, _ = out("exiftool", "-q", "-all=", "-tagsfromfile", "@", "-Orientation", "-ICC_Profile", "-o", o, "--", p, t=120)
        if c or not os.path.exists(o): die("Non so pulire questo tipo di file: funziona con foto, video e documenti Office")
        row("ok", "Copia pulita: " + short(o), "L'originale non è cambiato: manda in giro la copia."); end()


# ══════════════ sentinella: cosa è cambiato di nascosto ══════════════
def watch():
    s = {}
    def f(g, p, exe_=False):
        try: st = os.lstat(p)
        except OSError: return
        if stat.S_ISLNK(st.st_mode): s[g + "|" + p] = "→ " + os.readlink(p)
        elif stat.S_ISREG(st.st_mode): d = read(p); s[g + "|" + p] = hashlib.sha256(d).hexdigest() if d or not st.st_size else f"{st.st_size} {int(st.st_mtime)}"
    def tree(g, d):
        for r, _, n in os.walk(d):
            for x in n: f(g, r + "/" + x)
    for d in (HOME + "/.config/autostart", "/etc/xdg/autostart", HOME + "/.config/systemd/user", "/etc/systemd/system", "/etc/systemd/user"): tree("avvio", d)
    for p in glob.glob(HOME + "/.config/hypr/*.conf"):                            # delle impostazioni della scrivania contano solo le righe che lanciano qualcosa
        l = sorted(x.strip() for x in text(p).split("\n") if re.match(r"\s*(exec|source|plugin)", x))
        if l: s["avvio|" + p] = hashlib.sha256("\n".join(l).encode()).hexdigest()
    for d in ("/etc/cron.d", "/etc/cron.daily", "/etc/cron.hourly", "/etc/cron.weekly", "/etc/cron.monthly"): tree("orari", d)
    f("orari", "/etc/crontab"); c = out("crontab", "-l")[1]
    if c.strip(): s["orari|i tuoi lavori a orario (crontab)"] = hashlib.sha256(c.encode()).hexdigest()
    for n in (".zshrc", ".zprofile", ".zshenv", ".bashrc", ".bash_profile", ".profile", ".pam_environment"): f("terminale", HOME + "/" + n)
    f("terminale", "/etc/profile"); tree("terminale", "/etc/profile.d"); tree("terminale", HOME + "/.local/bin")
    for n in ("authorized_keys", "config"): f("accesso", HOME + "/.ssh/" + n)
    tree("accesso", "/etc/ssh/sshd_config.d"); f("accesso", "/etc/ssh/sshd_config"); tree("permessi", "/etc/polkit-1/rules.d"); tree("permessi", "/etc/pam.d"); f("permessi", "/etc/ld.so.preload")
    try:
        for n in os.listdir("/etc/sudoers.d"): s["permessi|/etc/sudoers.d/" + n] = str(int(os.stat("/etc/sudoers.d/" + n).st_mtime))
    except OSError: pass
    f("rete", "/etc/hosts"); f("rete", "/etc/nsswitch.conf"); tree("programmi", "/etc/apt/sources.list.d"); tree("programmi", "/etc/apt/trusted.gpg.d"); f("programmi", "/etc/apt/sources.list"); tree("programmi", "/usr/local/bin"); tree("programmi", "/usr/local/sbin")
    for l in text("/etc/passwd").split("\n"):
        q = l.split(":")
        if len(q) > 6: s[f"utenti|utente {q[0]}"] = f"{q[2]} {q[6]}"
    for l in text("/etc/group").split("\n"):
        q = l.split(":")
        if len(q) > 3 and q[0] in ("sudo", "docker", "adm", "disk", "shadow"): s[f"utenti|chi è nel gruppo {q[0]}"] = q[3]
    for t in ("/usr", HOME):                                                     # programmi che girano come amministratore (setuid)
        for d, sub, n in os.walk(t):
            if t == "/usr" and d == "/usr/share": sub[:] = []; continue
            if t == HOME: sub[:] = [x for x in sub if x not in ("node_modules", ".cache", ".git", "Trash")]
            for x in n:
                try: st = os.lstat(d + "/" + x)
                except OSError: continue
                if stat.S_ISREG(st.st_mode) and st.st_mode & 0o6000: s[f"admin|{d}/{x}"] = oct(st.st_mode & 0o7777) + f" {st.st_uid}"
    return s
WHY = {"avvio": "parte da solo all'accensione", "orari": "parte da solo a certi orari", "terminale": "si esegue ogni volta che apri un terminale", "accesso": "decide chi può entrare nel computer", "permessi": "decide chi può fare l'amministratore", "rete": "può mandarti su siti finti", "programmi": "da dove arrivano i programmi", "utenti": "account e poteri", "admin": "programma che gira coi poteri di amministratore"}
def sentinel_diff():
    old = load("sentinella.json", {}).get("cose", {}); new = watch()
    return [("nuovo" if k not in old else "sparito" if k not in new else "cambiato", k) for k in sorted(set(old) | set(new)) if old.get(k) != new.get(k)]
UNIT = HOME + "/.config/systemd/user/orbita-sentinella."
def sentinella(a):
    v = text("/etc/orbita/versione").strip(); a = a[0] if a else ""
    def remember(): s = watch(); store("sentinella.json", {"quando": time.time(), "orbita": v, "cose": s}); return len(s)
    if a == "ogni-giorno":
        os.makedirs(os.path.dirname(UNIT), exist_ok=True)
        with open(UNIT + "service", "w") as f: f.write("[Unit]\nDescription=La sentinella di Orbita\n[Service]\nType=oneshot\nNice=15\nExecStart=/usr/local/bin/sentinella avvisa\n")
        with open(UNIT + "timer", "w") as f: f.write("[Unit]\nDescription=La sentinella di Orbita, una volta al giorno\n[Timer]\nOnCalendar=daily\nPersistent=true\nRandomizedDelaySec=10m\n[Install]\nWantedBy=timers.target\n")
        subprocess.run(["systemctl", "--user", "daemon-reload"]); c = subprocess.run(["systemctl", "--user", "enable", "--now", "orbita-sentinella.timer"], capture_output=True).returncode; o = load("sentinella.json", None)
        if o:                                                                     # le sue due righe non devono allarmarla
            n = watch(); o["cose"].update({k: x for k, x in n.items() if "orbita-sentinella" in k or k.endswith("timers.target.wants")}); store("sentinella.json", o)
        else: remember()
        title("Sentinella"); row("bad" if c else "ok", "Non riesco ad accenderla" if c else "Controlla ogni giorno, e se cambia qualcosa ti manda una notifica", "Per smettere:  sentinella basta"); return end()
    if a == "basta":
        subprocess.run(["systemctl", "--user", "disable", "--now", "orbita-sentinella.timer"], capture_output=True)
        for e in ("service", "timer"):
            if os.path.exists(UNIT + e): os.remove(UNIT + e)
        o = load("sentinella.json", None)
        if o: o["cose"] = {k: x for k, x in o["cose"].items() if "orbita-sentinella" not in k}; store("sentinella.json", o)
        title("Sentinella"); row("info", "Non controlla più da sola. Puoi sempre lanciarla tu."); return end()
    old = load("sentinella.json", None)
    if a == "pulita": sys.exit(0 if old and not sentinel_diff() else 1)          # la chiede la pagina Sicurezza prima di sistemare qualcosa
    if a == "avvisa":
        if not old: remember(); return
        d = sentinel_diff()
        if d and old.get("avvisato") != d: subprocess.run(["notify-send", "-u", "critical", "-a", "Sentinella", "-i", "security-high", f"{len(d)} cambiamenti nel sistema" if len(d) > 1 else "Un cambiamento nel sistema", "Apri il terminale e scrivi  sentinella"]); old["avvisato"] = d; store("sentinella.json", old)
        return
    title("Sentinella", "avvio automatico, accessi, permessi, programmi")
    if a == "ok" or not old:
        n = remember(); row("ok", f"Memorizzate {n} cose com'erano adesso" if a == "ok" else f"Da adesso tengo d'occhio {n} cose", "Rilancia  sentinella  quando vuoi: ti dico cosa è cambiato.\nPer farlo da sola ogni giorno:  sentinella ogni-giorno"); return end()
    d = sentinel_diff(); g = collections.defaultdict(list)
    for how, k in d: g[k.split("|")[0]].append((how, k.split("|", 1)[1]))
    print("  " + GRI("rispetto a " + time.strftime("%d/%m/%Y alle %H:%M", time.localtime(old["quando"]))) + "\n")
    if not d: row("ok", "Non è cambiato niente"); return end()
    if v != old.get("orbita"): print("  " + GRI(f"Nel frattempo Orbita è passato da {old.get('orbita')} a {v}: molti di questi cambiamenti vengono da lì.") + "\n")
    for k, l in g.items():
        print("  " + BLU(WHY[k]))
        for how, p in l[:15]: print(f"    {(ARA if how != 'sparito' else GRI)(how.ljust(9))} {clean(short(p))}")
        if len(l) > 15: print("    " + GRI(f"… e altri {len(l) - 15}"))
    end(f"Li riconosci tutti?  {BLU('sentinella ok')}  li accetta. Se no, guarda il file con  cat")


# ══════════════ rete ══════════════
def vendor(mac):
    if int(mac[1], 16) & 2: return "indirizzo casuale"
    k = mac.replace(":", "").upper()[:6]
    for l in text("/usr/share/nmap/nmap-mac-prefixes").split("\n"):
        if l.startswith(k): return l[7:]
    return ""
def rete(a):
    title("Rete", "la connessione che stai usando"); r = json.loads(out("ip", "-j", "-4", "route", "show", "default")[1] or "[]")
    if not r: row("bad", "Non sei connesso"); return end()
    gw, dev = r[0].get("gateway", ""), r[0]["dev"]; nm = [l for l in out("nmcli", "-t", "-f", "ACTIVE,SSID,SECURITY", "dev", "wifi", "list", "--rescan", "no")[1].split("\n") if l.startswith("yes:")]
    name = "cavo"
    if nm:
        ssid, sec = re.split(r"(?<!\\):", nm[0])[1:3]; name = "wifi " + ssid
        if not sec: row("bad", f"Wi-Fi «{ssid}» senza password", "Chi è vicino può vedere con quali siti parli. Usa una VPN, ed evita i siti senza lucchetto.")
        elif "WPA2" not in sec and "WPA3" not in sec: row("bad", f"Wi-Fi «{ssid}» con protezione vecchia ({sec})", "Si forza in pochi minuti: cambiala nel router in WPA2 o WPA3.")
        else: row("ok", f"Wi-Fi «{ssid}» protetto ({sec})")
    else: row("ok", f"Collegato con {dev}")
    ne = [x for x in json.loads(out("ip", "-j", "-4", "neigh")[1] or "[]") if x.get("lladdr") and "FAILED" not in x.get("state", [])]; mac = next((x["lladdr"] for x in ne if x["dst"] == gw), ""); mem = load("reti.json", {}); k = mem.setdefault(name, {})
    twin = [x["dst"] for x in ne if x["lladdr"] == mac and x["dst"] != gw]
    if mac and k.get("router") not in (None, mac): row("bad", "Il router non è quello di sempre", f"Prima era {k['router']}, adesso {mac}.\nSe non hai cambiato router, qualcuno potrebbe essersi messo in mezzo.")
    elif mac: row("ok", "Il router è quello di sempre" if k.get("router") else "Router memorizzato", f"{gw}  {mac}  {vendor(mac)}")
    if twin: row("warn", "Un altro indirizzo risponde come se fosse il router: " + ", ".join(twin), "Può essere il router stesso con due indirizzi, o qualcuno che lo imita.")
    if mac and (not k.get("router") or "ok" in a): k["router"] = mac; store("reti.json", mem)
    dns = re.findall(r"(?m)^nameserver\s+(\S+)", text("/etc/resolv.conf")); known = {"1.1.1.1": "Cloudflare", "1.0.0.1": "Cloudflare", "8.8.8.8": "Google", "8.8.4.4": "Google", "9.9.9.9": "Quad9", gw: "il tuo router"}
    row("info", "I nomi dei siti li chiedi a " + ", ".join(dict.fromkeys(known.get(d, d) for d in dns)) if dns else "Nessun DNS impostato")
    vpn = out("nmcli", "-t", "-f", "NAME,TYPE", "con", "show", "--active")[1]; vpn = [l.split(":")[0] for l in vpn.split("\n") if re.search(r":(vpn|wireguard)$", l)]
    row("ok" if vpn else "info", "VPN accesa: " + vpn[0] if vpn else "VPN spenta")
    if "vicini" not in a: return end(f"{BLU('rete vicini')} mostra chi altro è collegato a questa rete. Fallo solo a casa tua.")
    me = next((x for i in json.loads(out("ip", "-j", "-4", "addr", "show", "dev", dev)[1] or "[]") for x in i["addr_info"]), None); net = ipaddress.ip_network(f"{me['local']}/{max(me['prefixlen'], 24)}", False)
    if not net.is_private: die("Questa non è una rete di casa: non la esploro")
    print("\n  " + BLU("Collegati a questa rete"), flush=True)
    def ping(ip):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)                       # basta un pacchetto vuoto: il sistema chiede da solo «chi è?»
        try: s.sendto(b"", (str(ip), 9))
        except OSError: pass
        finally: s.close()
    for i, ip in enumerate(net.hosts()):
        ping(ip)
        if i % 32 == 31: time.sleep(.12)
    time.sleep(1.5); ne = [x for x in json.loads(out("ip", "-j", "-4", "neigh", "show", "dev", dev)[1] or "[]") if x.get("lladdr") and not {"FAILED", "INCOMPLETE"} & set(x.get("state", []))]; seen = k.setdefault("visti", {}); first = not seen; n = names({x["dst"] for x in ne})
    for x in sorted(ne, key=lambda x: ipaddress.ip_address(x["dst"])):
        nu = x["lladdr"] not in seen and not first; seen[x["lladdr"]] = time.time(); print(f"    {(ARA('nuovo') if nu else '     ')} {x['dst']:<15} {GRI(x['lladdr'])}  {clean(n.get(x['dst']) or '')} {GRI(vendor(x['lladdr']) + (' · router' if x['dst'] == gw else ''))}")
    print(f"          {me['local']:<15} {GRI('questo computer')}"); store("reti.json", mem); end(GRI("La prossima volta segno come «nuovo» chi non c'era." if first else ""))


# ══════════════ password ══════════════
def nuova():
    A = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        p = "-".join("".join(secrets.choice(A) for _ in range(5)) for _ in range(4))
        if re.search("[a-z]", p) and re.search("[A-Z]", p) and re.search("[0-9]", p): break
    q = "-".join("".join(secrets.choice("bcdfglmnprstvz") + secrets.choice("aeiou") for _ in range(3)).capitalize() for _ in range(4)) + str(secrets.randbelow(90) + 10); return p, q
def bits(p):
    n = sum(k for r, k in ((r"[a-z]", 26), (r"[A-Z]", 26), (r"\d", 10), (r"[^a-zA-Z0-9]", 33)) if re.search(r, p)); u = len(set(p)); e = len(p) * math.log2(n or 1)
    if re.fullmatch(r"[A-Za-zàèéìòù]+[\d]{0,4}[!.?@#$]?", p): e = min(e, 14 + 3.2 * max(0, len(p) - 6))                   # parola + numero: la prima cosa che si prova
    return min(e, u * 6.5)
def leaked(p):
    """quante volte compare nei furti conosciuti; -1 se non si può sapere. Escono solo i primi 5 caratteri dell'impronta, mai la password"""
    h = hashlib.sha1(p.encode()).hexdigest().upper(); c, o = out("curl", "-sf", "-m", "10", "-H", "Add-Padding: true", "https://api.pwnedpasswords.com/range/" + h[:5], t=12)
    return -1 if c else next((int(l.split(":")[1]) for l in o.split() if l.startswith(h[5:] + ":")), 0)
def password(a):
    if a and a[0] == "nuova":
        title("Password", "create adesso, sul tuo computer"); p, q = nuova(); print(f"    {FOR(p)}   {GRI('la più forte: da tenere in KeePassXC')}\n    {FOR(q)}   {GRI('si legge e si ricorda')}"); return end(GRI("Usane una diversa per ogni sito."))
    if a: die("password  la prova     password nuova  ne crea una")
    title("Password", "è forte? è già stata rubata?"); print("  " + GRI("Escono dal computer solo 5 caratteri della sua impronta: la password no, mai (haveibeenpwned.com).") + "\n")
    p = getpass.getpass("  Scrivila (non si vede): ") if sys.stdin.isatty() else sys.stdin.readline().rstrip("\n")
    if not p: return end()
    print(); b = bits(p); n = leaked(p); t = 2 ** b / 2 / 1e10
    lung = "subito" if t < 60 else f"{t / 60:.0f} minuti" if t < 5400 else f"{t / 3600:.0f} ore" if t < 172800 else f"{t / 86400:.0f} giorni" if t < 6e7 else f"{t / 3.15e7:.0f} anni" if t < 3e10 else "più di mille anni"
    row("bad" if n > 0 else "info" if n < 0 else "ok", f"È nei furti di password {n:,} volte: cambiala ovunque la usi".replace(",", ".", 1) if n > 0 else "Non riesco a controllare i furti: sei senza internet?" if n < 0 else "Non compare nei furti conosciuti")
    row("bad" if b < 45 else "warn" if b < 65 else "ok", f"Per indovinarla: {lung}", "Stima, con un computer molto potente." + (" Meglio più lunga che più strana:  password nuova" if b < 65 else "")); end()


# ══════════════ panico ══════════════
def panico(a):
    """il Bluetooth resta acceso apposta: con una tastiera senza fili non si potrebbe più sbloccare lo schermo"""
    if a and a[0] == "fine":
        c = subprocess.run(["nmcli", "networking", "on"]).returncode; title("Panico finito"); row("bad" if c else "ok", "Rete non riaccesa:  nmcli networking on" if c else "Rete riaccesa: in qualche secondo si ricollega"); return end()
    c = subprocess.run(["nmcli", "networking", "off"], capture_output=True).returncode                 # prima di tutto si stacca la rete
    l = out("qs", "-c", "orbita", "ipc", "call", "orbita", "lock", t=2)[0] == 0 or out("loginctl", "lock-session", t=3)[0] == 0
    ps = [subprocess.Popen(x, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL) for x in (["wl-copy", "--clear"], ["orbita-appunti", "svuota"], ["sudo", "-K"], ["ssh-add", "-D"], ["gpgconf", "--kill", "gpg-agent"]) if has(x[0])]; end_ = time.time() + 3
    for p in ps:
        try: p.wait(max(.1, end_ - time.time()))
        except subprocess.TimeoutExpired: p.kill()
    title("Panico"); row("bad" if c else "ok", "NON sono riuscito a staccare la rete: stacca il cavo o spegni il Wi-Fi" if c else "Rete staccata, cavo e Wi-Fi"); row("ok" if l else "bad", "Schermo bloccato" if l else "NON sono riuscito a bloccare lo schermo:  Super+L"); row("ok", "Appunti svuotati, chiavi dimenticate", "Quando è tutto a posto:  panico fine"); end()

# ══════════════ segreti ══════════════
SECR = [(n, re.compile(p)) for n, p in (("chiave privata", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY"), ("chiave Anthropic", r"\bsk-ant-[\w-]{20,}"), ("chiave OpenAI", r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}"), ("chiave AWS", r"\bAKIA[0-9A-Z]{16}\b"), ("accesso GitHub", r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{50,})"),
        ("chiave Google", r"\bAIza[\w-]{35}"), ("accesso Slack", r"\bxox[abprs]-[\w-]{20,}"), ("chiave Stripe", r"\b[sr]k_live_[A-Za-z0-9]{20,}"), ("bot Telegram", r"\b\d{8,10}:AA[\w-]{33}\b"), ("password in un indirizzo", r"\b[a-z][a-z0-9+]{2,12}://[^\s:/@'\"]{1,60}:([^\s:/@'\"${<]{4,})@"),
        ("password scritta in chiaro", r"(?i)\b[\w-]*(?:password|passwd|secret|api_?key|token)\b[\"']?\s*[=:]\s*[\"']?([^\s\"'$<{(,;]{8,})"))]
def segreti(a):
    root = os.path.realpath(a[0]) if a else HOME
    if not os.path.exists(root): die(f"Non trovo «{a[0]}»")
    title("Segreti", "chiavi e password lasciate in chiaro in " + short(root)); SKIP = {"node_modules", ".git", ".cache", "Trash", "venv", ".venv", "__pycache__", "site-packages", ".cargo", ".rustup", ".npm", "flatpak", "go", "Code", "containers", "bottles", "Steam"}
    hit, n, git = [], 0, {}
    def look(p):
        nonlocal n; b = os.path.basename(p)
        try: st = os.lstat(p)
        except OSError: return
        if not stat.S_ISREG(st.st_mode) or not 0 < st.st_size < 2_000_000: return
        d = read(p)
        if b"\0" in d[:2048]: return
        n += 1; conf = b.startswith(".env") or b.endswith((".env", ".ini", ".conf", ".cfg", ".properties", ".toml", ".yml", ".yaml")) or b.endswith("_history") or b in ("credentials", ".netrc", ".pgpass", ".npmrc")
        for i, l in enumerate(d.decode("utf-8", "replace").split("\n"), 1):
            if len(l) > 4000: continue
            for name, r in SECR:
                if name == "password scritta in chiaro" and not conf: continue
                m = r.search(l)
                if not m: continue
                v = m[1] if m.groups() else m[0]
                if re.search(r"(?i)example|esempio|changeme|your[_-]|xxxx|placeholder|\*\*\*|^(true|false|null|none|required|password)$", v): break
                if name == "chiave privata" and os.path.dirname(p) == HOME + "/.ssh": break            # quella sta al suo posto: ci pensa scudo
                hit.append((p, i, name, "" if name == "chiave privata" else v[:4] + "…" + f" ({len(v)} caratteri)", st.st_mode)); break
    if os.path.isfile(root): look(root)
    else:
        for d, sub, fs in os.walk(root):
            sub[:] = [s for s in sub if s not in SKIP and not os.path.ismount(os.path.join(d, s))]
            for x in fs: look(os.path.join(d, x))
            if TTY and n % 200 < 3: print("  " + GRI(f"{n} file guardati…"), end="\r", flush=True)
    if TTY: print(" " * 50, end="\r")
    by = collections.defaultdict(list)
    for h in hit: by[h[0]].append(h)
    for p, l in list(by.items())[:40]:
        notes = []; d = os.path.dirname(p)
        if l[0][4] & 0o044 and not os.stat(HOME).st_mode & 0o005 == 0: notes.append("lo possono leggere anche gli altri utenti:  chmod 600")
        if d not in git: git[d] = out("git", "-C", d, "rev-parse", "--is-inside-work-tree", t=5)[1].strip() == "true"
        if git[d]:
            if out("git", "-C", d, "ls-files", "--error-unmatch", "--", p, t=5)[0] == 0: notes.append("è dentro git: chi vede il progetto vede il segreto. Cambialo e toglilo dal progetto")
            elif out("git", "-C", d, "check-ignore", "-q", "--", p, t=5)[0]: notes.append("non è in .gitignore: rischi di pubblicarlo per sbaglio")
        row("bad" if any("dentro git" in x for x in notes) else "warn", short(p), "\n".join([f"riga {x[1]}: {x[2]}  {x[3]}" for x in l[:4]] + ([f"… e altri {len(l) - 4}"] if len(l) > 4 else []) + notes))
    if not hit: row("ok", f"{n} file guardati, niente in chiaro")
    else: print("\n  " + GRI(f"{len(by)} file su {n}. I segreti veri tienili in KeePassXC, o cifra il file con  cripta"))
    end()


# ══════════════ analisi ══════════════
def sito(a):
    """come è protetto un sito: solo visite normali, come fa un browser"""
    import http.client, ssl
    if not a: return helpme(next(c for c in CMDS if c[0] == "sito"))
    u = urlsplit(a[0] if "://" in a[0] else "https://" + a[0]); h = (u.hostname or "").encode("idna").decode() if u.hostname else ""
    if not re.fullmatch(r"[A-Za-z0-9.-]+\.[A-Za-z0-9-]{2,}|localhost", h): die(f"«{a[0]}» non è un sito")
    title("Sito", h); pts, got = 0, 0
    def mark(k, w, t, sub=""):
        nonlocal pts, got; pts += w; got += w if k == "ok" else w / 2 if k == "warn" else 0; row(k, t, sub)
    port = u.port or 443
    try:
        with socket.create_connection((h, port), 8) as c, ssl.create_default_context().wrap_socket(c, server_hostname=h) as t: v, cert = t.version(), t.getpeercert()
        days = int((ssl.cert_time_to_seconds(cert["notAfter"]) - time.time()) / 86400); who = dict(x[0] for x in cert["issuer"]).get("organizationName", "?")
        mark("ok" if days > 14 else "warn", 20, f"Certificato valido, scade tra {days} giorni", f"rilasciato da {who} · {v}")
    except ssl.SSLCertVerificationError as x: mark("bad", 20, "Il certificato non è valido", {10: "È scaduto.", 18: "Se l'è fatto da solo.", 62: "È di un altro sito."}.get(x.verify_code, x.verify_message))
    except (OSError, ssl.SSLError) as x: mark("bad", 20, "Non risponde in modo cifrato", str(x)[:120])
    old = []
    for n, tv in (("1.0", ssl.TLSVersion.TLSv1), ("1.1", ssl.TLSVersion.TLSv1_1)):
        try:
            import warnings; warnings.simplefilter("ignore"); x = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); x.check_hostname = False; x.verify_mode = ssl.CERT_NONE; x.set_ciphers("ALL:@SECLEVEL=0"); x.minimum_version = x.maximum_version = tv
            with socket.create_connection((h, port), 5) as c, x.wrap_socket(c, server_hostname=h): old.append(n)
        except (OSError, ValueError): pass
    mark("warn" if old else "ok", 10, "Accetta ancora TLS " + " e ".join(old) if old else "Niente cifrature vecchie", "Sono superate: si spengono nella configurazione del server." if old else "")
    def get(cls, prt, path="/"):
        c = cls(h, prt, timeout=8); c.request("GET", path, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Orbita-sito/1", "Accept": "text/html,*/*"}); r = c.getresponse(); return r.status, r.getheaders(), r.read(200_000)
    try:
        st, hd, _ = get(http.client.HTTPConnection, 80); loc = dict((k.lower(), v) for k, v in hd).get("location", "")
        mark("ok" if loc.startswith("https://") else "bad", 10, "Chi arriva senza cifratura viene portato su https" if loc.startswith("https://") else "Si può usare anche senza cifratura", "" if loc.startswith("https://") else "Serve un rinvio fisso da http a https.")
    except (OSError, http.client.HTTPException): row("info", "Sulla porta 80 non risponde: va bene così")
    try: st, hd, body = get(lambda *x, **k: http.client.HTTPSConnection(*x, context=ssl._create_unverified_context(), **k), port, u.path or "/")
    except (OSError, http.client.HTTPException) as x: row("bad", "La pagina non si apre", str(x)[:120]); return end()
    H = collections.defaultdict(list); [H[k.lower()].append(v) for k, v in hd]; csp = " ".join(H["content-security-policy"])
    if 300 <= st < 400 and H["location"]: row("info", "Porta a " + H["location"][0][:100], "Le intestazioni qui sotto sono di questa risposta: prova anche quell'indirizzo.")
    age = int((re.search(r"max-age=(\d+)", " ".join(H["strict-transport-security"]), re.I) or [0, 0])[1])
    for k, w, yes, no, sub in ((age >= 15552000, 15, "I browser lo aprono solo cifrato (HSTS)", "Manca HSTS, o dura poco", "Strict-Transport-Security: max-age=31536000"),
        (bool(csp) and "'unsafe-inline'" not in (re.search(r"script-src[^;]*", csp) or re.search(r"default-src[^;]*", csp) or [""])[0], 15, "Limita gli script che possono girare (CSP)", "Content-Security-Policy debole" if csp else "Non limita gli script (manca CSP)", "È la difesa più utile se qualcuno riesce a infilare codice in una pagina."),
        ("frame-ancestors" in csp or bool(H["x-frame-options"]), 10, "Non si può nascondere dentro un altro sito", "Un altro sito può incorniciarlo", "X-Frame-Options: DENY"),
        ("nosniff" in " ".join(H["x-content-type-options"]).lower(), 5, "I file vengono trattati per quello che sono", "Manca X-Content-Type-Options", "X-Content-Type-Options: nosniff"), (bool(H["referrer-policy"]), 5, "Controlla cosa dice agli altri siti", "Manca Referrer-Policy", "Referrer-Policy: strict-origin-when-cross-origin")):
        mark("ok" if k else "warn", w, yes if k else no, "" if k else sub)
    weak = [c.split("=")[0] for c in H["set-cookie"] if not re.search(r";\s*secure", c, re.I) or not re.search(r";\s*httponly", c, re.I)]
    if H["set-cookie"]: mark("warn" if weak else "ok", 10, "Cookie senza tutte le protezioni: " + ", ".join(weak[:6]) if weak else "I cookie sono protetti", "Quelli dell'accesso devono avere Secure e HttpOnly." if weak else "")
    tell = [f"{k}: {v[0][:60]}" for k, v in H.items() if k in ("server", "x-powered-by", "x-aspnet-version", "x-generator") and re.search(r"\d", v[0])]
    if tell: mark("warn", 5, "Racconta che versioni usa", "\n".join(tell))
    if has("dig"):
        q = lambda n, t: out("dig", "+short", "+time=3", "+tries=1", n, t, t=8)[1]; d = h.removeprefix("www."); mx = q(d, "MX")
        if mx.strip() and mx.strip() != "0 .":
            spf, dm = "v=spf1" in q(d, "TXT").lower(), re.search(r"p=(\w+)", q("_dmarc." + d, "TXT"))
            good = spf and dm and dm[1].lower() != "none"; mark("ok" if good else "warn", 10, "Le email non si possono falsificare facilmente" if good else "Qualcuno può mandare email a suo nome", "" if good else " · ".join(x for x in ("manca SPF" if not spf else "", "manca DMARC" if not dm else "DMARC guarda ma non blocca" if dm[1].lower() == "none" else "") if x))
    g = round(100 * got / max(1, pts)); end(FOR(f"Voto {g} su 100") + GRI("  Se il sito è tuo, sopra c'è già scritto cosa aggiungere."))


def entropy(d): n = len(d) or 1; return -sum(c / n * math.log2(c / n) for c in collections.Counter(d).values())
POWERS = (("Si collega a internet", r"\b(connect|socket|gethostbyname|getaddrinfo|WSAStartup|InternetOpen\w*|URLDownloadToFile\w*|WinHttp\w+|curl_easy_\w+)\b"), ("Lancia altri programmi", r"\b(execve|execl?vp?|posix_spawn|system|popen|CreateProcess\w*|ShellExecute\w*|WinExec)\b"),
          ("Entra nella memoria di altri programmi", r"\b(ptrace|process_vm_writev|WriteProcessMemory|CreateRemoteThread\w*|VirtualAllocEx|NtUnmapViewOfSection)\b"), ("Legge la tastiera o lo schermo", r"\b(SetWindowsHookEx\w*|GetAsyncKeyState|GetKeyState|BitBlt|XRecord\w+|/dev/input)\b"),
          ("Si avvia da solo all'accensione", r"(CurrentVersion\\Run|/etc/cron|\.config/autostart|/etc/systemd/system|LaunchAgents|schtasks)"), ("Usa cifratura", r"\b(CryptEncrypt|BCryptEncrypt|EVP_EncryptInit\w*|AES_\w*encrypt)\b"), ("Controlla se qualcuno lo sta studiando", r"\b(IsDebuggerPresent|CheckRemoteDebuggerPresent|TracerPid)\b"))
def autopsia(a):
    """guarda dentro un file senza mai aprirlo né eseguirlo"""
    if not a: return helpme(next(c for c in CMDS if c[0] == "autopsia"))
    p = os.path.realpath(a[0])
    if not os.path.isfile(p): die(f"Non trovo il file «{a[0]}»")
    n = os.path.getsize(p); d = read(p, 64_000_000); title("Autopsia", os.path.basename(p) + " · non viene eseguito")
    row("info", out("file", "-b", "--", p)[1].strip()[:200] or "Tipo sconosciuto", f"{size(n)} · cambiato il {time.strftime('%d/%m/%Y %H:%M', time.localtime(os.path.getmtime(p)))}")
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    row("info", "Impronta SHA-256", h.hexdigest())
    prog = d[:4] == b"\x7fELF" or d[:2] == b"MZ"; e = entropy(d[:8_000_000])
    if prog: row("warn" if e > 7.2 else "ok", f"{'Compresso o cifrato' if e > 7.2 else 'Contenuto leggibile'} (disordine {e:.1f} su 8)".replace(".", ","), "Molti programmi lo fanno per pesare meno, ma è anche il modo di nascondere cosa c'è dentro." if e > 7.2 else "")
    words = [w.decode("ascii") for w in re.findall(rb"[\x20-\x7e]{6,400}", d)] + [w.decode("utf-16le", "ignore") for w in re.findall(rb"(?:[\x20-\x7e]\0){6,400}", d)]; t = "\n".join(words)
    if d[:4] == b"\x7fELF":
        libs = re.findall(r"\(NEEDED\).*\[(.+?)\]", out("readelf", "-dW", p)[1]); libs and row("info", "Si appoggia a " + ", ".join(libs[:10]))
    if prog or d[:2] == b"#!":
        found = [(k, list(dict.fromkeys(m[0] for m in re.finditer(r, t)))[:5]) for k, r in POWERS]; found = [(k, l) for k, l in found if l]
        if found: print("\n  " + BLU("Cosa sa fare"))
        for k, l in found: row("warn" if k[:2] in ("En", "Le", "Si") and "internet" not in k or "studiando" in k else "info", k, ", ".join(l))
    urls = list(dict.fromkeys(m.rstrip(".,;)'\"") for m in re.findall(r"https?://[\w.-]+(?::\d+)?(?:/[^\s\"'<>\\]*)?", t))); urls = [x for x in urls if not re.search(r"//(www\.)?(w3\.org|schemas\.|purl\.org|ns\.adobe\.com|example\.|gnu\.org)", x)]
    ips = [x for x in dict.fromkeys(re.findall(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])", t)) if all(int(o) < 256 for o in x.split(".")) and ipaddress.ip_address(x).is_global and not x.endswith(".0")]
    if urls or ips: print("\n  " + BLU("Indirizzi scritti dentro"))
    for x in (urls[:12] + ips[:8]): print("    " + clean(x[:W - 6]))
    if len(urls) > 12: print("    " + GRI(f"… e altri {len(urls) - 12}"))
    end(GRI(f"Questi sono indizi, non una condanna. Per il giudizio:  controlla {clean(shlex_q(a[0]))}   ·  per provarlo al sicuro:  gabbia"))
def shlex_q(x): import shlex; return shlex.quote(x)


def registro(a):
    """cosa è successo sul computer: accessi, sudo, blocchi del firewall, chiavette"""
    days = int(a[0]) if a and a[0].isdigit() and 0 < int(a[0]) < 366 else 7
    title("Registro", f"gli ultimi {days} giorni" if days > 1 else "oggi"); base = ["journalctl", "--no-pager", "-o", "json", "--output-fields=MESSAGE,_COMM,SYSLOG_IDENTIFIER,_TRANSPORT", "--since", f"-{days}d"]
    if out("journalctl", "--no-pager", "-n", "1", "_TRANSPORT=kernel")[1].strip() in ("", "-- No entries --"):
        if not sys.stdin.isatty(): die("Il registro del sistema lo legge solo l'amministratore: lancialo nel terminale")
        row("info", "Per leggere il registro di tutto il sistema serve la tua password"); base.insert(0, "sudo")
        if subprocess.run(["sudo", "-v"]).returncode: die("Senza password non posso leggerlo")
    ev = []
    for q in (["_TRANSPORT=kernel"], ["SYSLOG_IDENTIFIER=sshd", "+", "SYSLOG_IDENTIFIER=sshd-session", "+", "SYSLOG_IDENTIFIER=sudo", "+", "SYSLOG_IDENTIFIER=su", "+", "SYSLOG_IDENTIFIER=login", "+", "SYSLOG_IDENTIFIER=useradd", "+", "SYSLOG_IDENTIFIER=usermod", "+", "SYSLOG_IDENTIFIER=pkexec"]):
        r = subprocess.run(base + q, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        for l in r.stdout.decode("utf-8", "replace").splitlines():
            try: j = json.loads(l); m = j.get("MESSAGE"); isinstance(m, str) and ev.append((int(j["__REALTIME_TIMESTAMP"]) / 1e6, j.get("SYSLOG_IDENTIFIER") or "", m))
            except (ValueError, KeyError): pass
    when = lambda t: time.strftime("%d/%m %H:%M", time.localtime(t))
    def group(name, none, pat, kind, key, idn=None, top=6):
        hits = collections.OrderedDict()
        for t, i, m in ev:
            if idn and not re.fullmatch(idn, i): continue
            x = re.search(pat, m)
            if x: k = key(x); c = hits.get(k, (0, 0)); hits[k] = (c[0] + 1, t)
        if not hits: return row("ok", none)
        row(kind, f"{name}: {sum(c for c, _ in hits.values())}", "\n".join(f"{when(t)}  {k}" + (f"  ({c} volte)" if c > 1 else "") for k, (c, t) in sorted(hits.items(), key=lambda x: -x[1][1])[:top]))
    group("Tentativi di entrare da fuori falliti", "Nessuno ha provato a entrare da fuori", r"Failed password for (?:invalid user )?(\S+) from (\S+)|Invalid user (\S+) from (\S+)", "warn", lambda x: f"«{x[1] or x[3]}» da {x[2] or x[4]}", "sshd.*")
    group("Accessi da fuori riusciti", "Nessun accesso da fuori", r"Accepted (\S+) for (\S+) from (\S+)", "info", lambda x: f"{x[2]} da {x[3]}", "sshd.*")
    group("Password sbagliate su questo computer", "Nessuna password sbagliata", r"authentication failure;.*?(?:ruser=(\S*)).*?(?:user=(\S+))?$|(\d+) incorrect password", "warn", lambda x: f"utente {x[2] or x[1] or '?'}", "sudo|su|login|pkexec")
    group("Comandi da amministratore", "Nessun comando da amministratore", r"(\S+) : .*?COMMAND=(.+)", "info", lambda x: f"{x[1]}: {os.path.basename(x[2].split(' ')[0])}{x[2][len(x[2].split(' ')[0]):][:60]}", "sudo", 5)
    group("Utenti creati o cambiati", "Nessun utente nuovo", r"new user: name=([^,]+)|add '([^']+)' to group '([^']+)'", "warn", lambda x: f"nuovo utente {x[1]}" if x[1] else f"{x[2]} aggiunto a {x[3]}", "useradd|usermod")
    group("Collegamenti fermati dal firewall", "Il firewall non ha dovuto fermare niente", r"\[UFW BLOCK\].*?SRC=(\S+).*?PROTO=(\S+)(?:.*?DPT=(\d+))?", "info", lambda x: f"da {x[1]}" + (f" verso la porta {x[3]}" if x[3] else ""), top=5)
    group("Chiavette e dispositivi USB collegati", "Nessun dispositivo USB nuovo", r"usb \S+: Product: (?!.*(?:Host Controller|Hub))(.+)", "info", lambda x: x[1][:60])
    end(GRI("registro 30  guarda gli ultimi 30 giorni."))


def falle(a):
    """programmi installati con falle conosciute (dati di Debian)"""
    title("Falle conosciute", "nei programmi installati")
    if not has("debsecan"): die("Manca debsecan:  sudo apt install debsecan")
    print("  " + GRI("Scarico l'elenco dal sito di Debian. I tuoi programmi non vengono mandati a nessuno."), flush=True)
    suite = (re.search(r"VERSION_CODENAME=(\w+)", text("/etc/os-release")) or [0, "trixie"])[1]
    r = subprocess.run(["debsecan", "--suite", suite, "--format", "simple"], capture_output=True, text=True, timeout=120); f = subprocess.run(["debsecan", "--suite", suite, "--only-fixed", "--format", "detail"], capture_output=True, text=True, timeout=120)
    if r.returncode or f.returncode: die("L'elenco non si scarica: controlla internet e riprova")
    pk = collections.defaultdict(set); far = set(); cur = ""
    for l in f.stdout.split("\n"):
        m = re.match(r"(CVE-\S+|TEMP-\S+)(.*)", l); cur = m[1] if m else cur
        if m and "remote" in m[2]: far.add(m[1])
        m = re.match(r"\s+installed: (\S+)", l)
        if m: pk[m[1]].add(cur)
    wait = {l.split()[1] for l in r.stdout.split("\n") if l.strip()} - set(pk)
    if not pk: row("ok", "Niente da riparare: hai già tutte le correzioni uscite")
    else:
        n = len(set().union(*pk.values())); row("bad" if far else "warn", f"{n} falle con la correzione già pronta, in {len(pk)} programmi", f"{len(far)} si possono usare da internet." if far else "Nessuna si può usare da internet.")
        for k, v in sorted(pk.items(), key=lambda x: (-len(x[1] & far), -len(x[1])))[:12]: print(f"    {k:<32} {GRI(', '.join(sorted(v)[:3]) + (' …' if len(v) > 3 else ''))}")
        print("\n  " + "Per chiuderle:  " + CIEL("sudo apt update && sudo apt full-upgrade"))
    if wait: row("info", f"Altri {len(wait)} programmi hanno falle che Debian sta ancora valutando", "Quasi sempre sono poco gravi. Arriveranno con gli aggiornamenti normali.")
    end()


def traffico(a):
    """i siti con cui parla questo computer, mentre succede"""
    if not has("tshark"): die("Manca tshark:  sudo apt install tshark")
    bad = {l.split()[-1].lower() for f in ("blocklist.txt", "blocklist-extra.txt") for l in text("/usr/lib/cometa/" + f).split("\n") if l.strip() and l[0] != "#"}
    track = lambda n: any(".".join(n.split(".")[i:]) in bad for i in range(n.count(".")))
    title("Traffico", "i siti con cui parla questo computer · Ctrl+C per finire"); print("  " + GRI("Solo quello di questo computer, non degli altri. Serve la tua password. Non si vede cosa vi dite, solo con chi.") + "\n", flush=True)
    # -p: niente modalità promiscua, quindi solo i pacchetti nostri
    p = subprocess.Popen(["sudo", "tshark", "-l", "-n", "-p", "-Q", "-i", "any", "-f", "udp port 53 or tcp port 443 or udp port 443 or tcp port 80", "-Y", "(dns.flags.response == 0) or tls.handshake.extensions_server_name or http.host", "-T", "fields", "-e", "dns.qry.name", "-e", "tls.handshake.extensions_server_name", "-e", "http.host"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    seen, clear = collections.Counter(), set()
    try:
        for l in p.stdout:
            q, s_, h = (l.rstrip("\n").split("\t") + ["", "", ""])[:3]
            for n, plain in ((q, 0), (s_, 0), (h, 1)):
                n = n.split(",")[0].lower().rstrip(".")
                if "." not in n or n.endswith((".arpa", ".local")): continue
                seen[n] += 1; new = seen[n] == 1 or plain and n not in clear
                if plain: clear.add(n)
                if new: print(f"  {GRI(time.strftime('%H:%M:%S'))}  {ARA('spia   ') if track(n) else ROS('chiaro ') if plain else '       '} {clean(n)}", flush=True)
    except KeyboardInterrupt: pass
    finally: p.poll() is None and p.terminate()
    t = [n for n in seen if track(n)]
    if not seen: return end("Non ho visto niente." if p.returncode in (0, None, -15, 130, 255) else "Non è partito: serve la password di amministratore.")
    print("\n"); row("info", f"{len(seen)} siti in tutto"); row("warn" if t else "ok", f"{len(t)} servono a tracciarti" if t else "Nessuno serve a tracciarti", ", ".join(t[:8]))
    if clear: row("bad", "Senza cifratura: " + ", ".join(sorted(clear)[:8]), "Chi è sulla tua rete può leggere tutto quello che vi dite.")
    end(GRI("Per sapere quale programma parla con chi:  chi dal-vivo"))


RISKY = {"telnet": "Telnet manda la password in chiaro. Spegnilo.", "ftp": "FTP manda la password in chiaro. Usa SFTP.", "vnc": "Schermo comandabile da lontano: serve una password forte.", "ms-wbt-server": "Desktop remoto di Windows: tienilo spento se non lo usi.", "microsoft-ds": "Cartelle condivise: controlla chi può entrare.",
         "netbios-ssn": "Condivisione vecchia di Windows: si può spegnere.", "upnp": "UPnP apre porte da solo: spegnilo nel router.", "redis": "Archivio di dati, di solito senza password.", "mongodb": "Archivio di dati, di solito senza password.", "mysql": "Archivio di dati: non dovrebbe rispondere in rete.", "postgresql": "Archivio di dati: non dovrebbe rispondere in rete.", "rtsp": "Video di una telecamera: controlla che chieda la password."}
def esamina(a):
    """le porte aperte di un TUO dispositivo in casa"""
    if not a: return helpme(next(c for c in CMDS if c[0] == "esamina"))
    if not has("nmap"): die("Manca nmap:  sudo apt install nmap")
    try: ip = ipaddress.ip_address(socket.gethostbyname(a[0]))
    except (OSError, ValueError): die(f"Non trovo «{a[0]}» nella rete")
    nets = [ipaddress.ip_network(f"{x['local']}/{x['prefixlen']}", False) for i in json.loads(out("ip", "-j", "-4", "addr")[1] or "[]") for x in i["addr_info"]]
    if not ip.is_private or not any(ip in n for n in nets): die("Esamino solo dispositivi della tua rete di casa. Per un sito c'è  sito NOME")
    mine = any(str(ip) == x["local"] for i in json.loads(out("ip", "-j", "-4", "addr")[1] or "[]") for x in i["addr_info"])
    title("Esamina", str(ip))
    if not mine and not ask("È un dispositivo tuo, o hai il permesso di chi lo possiede?"): return end("Allora mi fermo: serve sempre il permesso.")
    print("  " + GRI("Guardo le mille porte più usate, ci vuole circa un minuto…"), end="\r", flush=True)
    x = out("nmap", "-sT", "-sV", "--version-light", "-Pn", "-n", "--top-ports", "1000", "--host-timeout", "170s", "-oX", "-", str(ip), t=180)[1]; print(" " * 70, end="\r")
    import xml.etree.ElementTree as E
    try: ports = [(p.get("portid"), p.find("service")) for p in E.fromstring(x).iter("port") if p.find("state").get("state") == "open"]
    except E.ParseError: die("L'esame non è riuscito: riprova")
    if not ports: row("ok", "Nessuna porta aperta", "Da questa rete non si entra da nessuna parte.")
    for n, sv in ports:
        g = lambda k: (sv.get(k) or "") if sv is not None else ""; w = RISKY.get(g("name")); row("warn" if w else "info", f"Porta {n}: {g('name') or 'sconosciuta'}", "\n".join(y for y in (" ".join((g("product"), g("version"))).strip(), w) if y))
    end(GRI("Una porta aperta non è un errore: chiudi quelle che non ti servono.") if ports else "")


CMDS = (("scudo", scudo, "come sta la sicurezza, con un voto e come sistemarla", "scudo ripara"), ("chi", chi, "quali programmi stanno parlando con internet, e con chi", "chi dal-vivo"), ("rete", rete, "il Wi-Fi è sicuro? il router è quello vero? chi altro c'è?", "rete vicini"),
        ("controlla", controlla, "un file o un link prima di aprirlo: virus, trucchi, siti finti", "controlla fattura.pdf.exe"), ("gabbia", gabbia, "prova un programma senza internet e senza i tuoi file", "gabbia ./programma"), ("sentinella", sentinella, "ti dice se qualcosa è cambiato di nascosto nel sistema", "sentinella ogni-giorno"),
        ("segreti", segreti, "trova password e chiavi lasciate in chiaro nei tuoi file", "segreti ~/progetti"), ("password", password, "è forte? è già stata rubata? O te ne crea una nuova", "password nuova"), ("cripta", cripta, "chiude un file o una cartella con una password", "cripta Documenti/tasse"), ("decripta", decripta, "lo riapre", "decripta tasse.tar.age"),
        ("pulisci", pulisci, "toglie da foto e documenti posizione, autore e date", "pulisci foto.jpg"), ("distruggi", distruggi, "elimina un file per sempre, senza cestino", "distruggi vecchio.pdf"), ("panico", panico, "stacca la rete, svuota gli appunti e blocca lo schermo", "panico fine"),
        ("sito", sito, "come è protetto un sito, con un voto e cosa sistemare", "sito miosito.it"), ("esamina", esamina, "quali porte ha aperte un tuo dispositivo in casa", "esamina 192.168.1.1"), ("traffico", traffico, "i siti con cui parla il computer, mentre succede", "traffico"),
        ("autopsia", autopsia, "guarda dentro un file sospetto senza eseguirlo", "autopsia programma.exe"), ("falle", falle, "programmi installati con falle conosciute", "falle"), ("registro", registro, "accessi, password sbagliate, blocchi, chiavette collegate", "registro 30"))
def helpme(one=None):
    if one: title(one[0].capitalize(), one[2]); print("    " + CIEL(one[0]) + "\n    " + CIEL(one[3])); return end()
    title("I comandi di sicurezza di Orbita")
    for n, _, d, e in CMDS: print(f"  {BLU(n.ljust(11))} {d}\n  {' ' * 11} {GRI(e)}")
    end(GRI("Funzionano tutti sul tuo computer: niente viene mandato fuori senza dirtelo. Esamina solo cose tue."))
def main():
    n = os.path.basename(sys.argv[0]).removesuffix(".py"); a = sys.argv[1:]; me = next((c for c in CMDS if c[0] == n), CMDS[0])
    if a and a[0] in ("-h", "--help", "aiuto"): return helpme(me if me[0] != "scudo" else None)
    if me[0] == "scudo" and a and a[0] == "comandi": return helpme()
    return me[1](a)
if __name__ == "__main__":
    try: sys.exit(main())
    except KeyboardInterrupt: print("\n"); sys.exit(130)
    except BrokenPipeError: os.dup2(os.open(os.devnull, os.O_WRONLY), 1); sys.exit(0)
