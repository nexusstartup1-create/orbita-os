"""«Qualcosa non va»: controlla rete, audio, stampa, spazio, programmi e disco, e ripara quello che si può.
  orbita-cura            a parole      orbita-cura json      per le Impostazioni
  orbita-cura ripara ID [ID…]          orbita-cura rapporto  un testo da mandare a chi ti aiuta: niente nomi, reti o indirizzi
Ogni controllo guarda e basta. Ripara solo quello che sta nell'elenco RIPARA; quello che vuole l'amministratore passa da orbita-cura-root."""
import concurrent.futures, glob, http.client, json, os, re, shutil, socket, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: from lingua import T
except ImportError: T = lambda k, *a: re.sub(r"%(\d)", lambda m: str(a[int(m[1]) - 1]), k)

ENV = dict(os.environ, LC_ALL="C.UTF-8")
RADICE = os.environ.get("ORBITA_CURA_RADICE", "")          # solo per le prove: /proc e /sys finti
CASA = os.path.expanduser("~")
SITO = "deb.debian.org"                                    # lo stesso da cui arrivano gli aggiornamenti: nessun indirizzo in più


def sh(*c, t=12):
    try: r = subprocess.run(c, capture_output=True, text=True, timeout=t, env=ENV, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired: return 124, "", ""
    except OSError: return 127, "", ""


def leggi(p):
    try:
        with open(RADICE + p, encoding="utf-8", errors="replace") as f: return f.read()
    except OSError: return ""


def ci(c): return bool(shutil.which(c, path=ENV.get("PATH", "") + ":/usr/sbin:/sbin"))
def voce(id, stato, titolo, testo="", fai="", apre="", root=False): return {"id": id, "stato": stato, "titolo": titolo, "testo": testo, "fai": fai, "apre": apre, "root": root}
def bene(id, titolo): return [voce(id, "ok", titolo)]
def giga(n): return f"{n / 1e9:.1f}".replace(".", ",") + " GB"


# ── i controlli: ognuno torna una lista di voci, vuota se qui non riguarda ──
def esce():
    """→ "si" | "no" | "nomi" (i DNS non rispondono) | "porta" (la rete vuole che si entri da una pagina)"""
    try: socket.getaddrinfo(SITO, 80, type=socket.SOCK_STREAM)
    except OSError: return "nomi"
    try:
        c = http.client.HTTPConnection(SITO, timeout=5); c.request("HEAD", "/debian/"); r = c.getresponse(); dove = r.getheader("Location") or ""; c.close()
    except (OSError, http.client.HTTPException): return "no"
    return "porta" if r.status == 511 or (300 <= r.status < 400 and SITO not in dove) else "si"


def c_rete():
    if not ci("nmcli"): return []
    c, o, _ = sh("nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "dev")
    if c: return [voce("rete", "bad", T("La rete è ferma"), T("Il programma che la gestisce non risponde."), T("Riavvia la rete"), root=True)]
    dev = [l.split(":") for l in o.splitlines() if l.count(":") >= 2]; wifi = any(d[1] == "wifi" for d in dev)
    if not any(d[1] in ("ethernet", "wifi") and d[2] == "connected" for d in dev):
        if wifi and "disabled" in sh("nmcli", "radio", "wifi")[1]: return [voce("wifi", "bad", T("Il Wi-Fi è spento"), T("Senza Wi-Fi né cavo non c'è internet."), T("Accendi"))]
        return [voce("rete", "bad", T("Non sei collegato a nessuna rete"), T("Scegli la tua rete, oppure controlla il cavo."), T("Scegli la rete") if wifi else "", "rete" if wifi else "")]
    e = esce()
    if e == "si": return bene("rete", T("Internet funziona"))
    if e == "porta": return [voce("porta", "warn", T("Questa rete vuole che tu entri da una pagina"), T("Succede negli alberghi e nei bar: apri il browser e segui la pagina."), T("Apri la pagina"))]
    if e == "nomi": return [voce("nomi", "bad", T("Internet non risponde"), T("Sei collegato, ma i siti non si trovano. Rifaccio il collegamento."), T("Ricollega"))]
    return [voce("nomi", "bad", T("Sei collegato, ma internet non arriva"), T("Se non basta ricollegare, spegni e riaccendi il router."), T("Ricollega"))]


def c_audio():
    if not ci("pw-dump"): return []
    try: d = json.loads(sh("pw-dump", t=8)[1] or "x")
    except ValueError: return [voce("audio", "bad", T("L'audio è fermo"), T("Il programma che lo gestisce non risponde."), T("Riavvia l'audio"))]
    usc = [((o.get("info") or {}).get("props") or {}, o.get("info") or {}) for o in d if o.get("type", "").endswith("Node")]
    usc = [(p, i) for p, i in usc if p.get("media.class") == "Audio/Sink" and p.get("node.name") != "auto_null"]
    if not usc:
        if "CS8409" in "".join(leggi(p[len(RADICE):]) for p in glob.glob(RADICE + "/proc/asound/card*/codec#*")) and ci("orbita-audio-mac") and sh("orbita-audio-mac", "aggiornato")[0]:
            return [voce("audiomac", "bad", T("Mancano le casse del Mac"), T("Il loro driver va preparato di nuovo: ci vuole qualche minuto."), T("Prepara il driver"), root=True)]
        return [voce("audio", "bad", T("Non trovo casse né cuffie"), T("Riavvio l'audio. Se usi un cavo, controlla che sia ben inserito."), T("Riavvia l'audio"))]
    v = sh("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")[1]; n = re.search(r"([\d.]+)", v)
    if "MUTED" in v: return [voce("muto", "warn", T("L'audio è muto"), "", T("Riattiva"))]
    if n and float(n[1]) < .03: return [voce("muto", "warn", T("Il volume è a zero"), "", T("Alza il volume"))]
    return bene("audio", T("L'audio funziona"))


def c_stampa():
    if not ci("cupsd"): return [voce("stampa", "info", T("Per stampare manca un componente"), T("Serve solo se hai una stampante."), T("Installa"), root=True)]
    c, o, e = sh("lpstat", "-r")
    if c or "not running" in o: return [voce("stampaferma", "bad", T("La stampa è ferma"), T("Il programma che manda i fogli alla stampante non risponde."), T("Riavvia la stampa"), root=True)]
    ferme = re.findall(r"^printer (\S+) disabled", sh("lpstat", "-p")[1], re.M)
    if ferme: return [voce("stampaferma", "warn", T("La stampante «%1» è in pausa", ferme[0].replace("_", " ")), T("Controlla carta e inchiostro, poi falla ripartire."), T("Fai ripartire"), root=True)]
    if len(sh("lpstat", "-o")[1].splitlines()) > 3: return [voce("stampacoda", "warn", T("Ci sono fogli fermi in attesa"), T("Guarda se la stampante è accesa, oppure annullali."), T("Vedi la coda"), "stampa")]
    return bene("stampa", T("La stampa è pronta"))


def c_spazio():
    try: d = shutil.disk_usage(RADICE + "/")
    except OSError: return []
    if d.free > 10e9 and d.free > d.total * .07: return bene("spazio", T("C'è spazio sul disco: %1 liberi", giga(d.free)))
    return [voce("spazio", "bad" if d.free < 3e9 else "warn", T("Il disco è quasi pieno: restano %1", giga(d.free)), T("Tolgo solo copie di programmi già installati, registri vecchi e anteprime. I tuoi file e il cestino non si toccano."), T("Libera spazio"), root=True)]


def c_programmi():
    if not ci("dpkg"): return []
    if sh("dpkg", "--audit", t=20)[1].strip(): return [voce("programmi", "bad", T("Un'installazione è rimasta a metà"), T("Finché non si completa non si installa né si aggiorna niente."), T("Completa"), root=True)]
    return bene("programmi", T("I programmi sono installati bene"))


def c_servizi():
    if not os.path.isdir("/run/systemd/system") and not RADICE: return []
    n = [l.split()[0] for l in sh("systemctl", "--failed", "--plain", "--no-legend")[1].splitlines() if l.split()]
    n = [x for x in n if x.endswith(".service")]
    if not n: return bene("servizi", T("I servizi di sistema girano tutti"))
    return [voce("servizi", "warn", T("Un servizio di sistema si è fermato") if len(n) == 1 else T("%1 servizi di sistema si sono fermati", len(n)), ", ".join(x[:-8] for x in n[:4]), T("Falli ripartire"), root=True)]


def c_disco():
    """la salute che il disco racconta di sé (udisks la legge da solo): è l'avviso che salva i file"""
    try: o = json.loads(sh("busctl", "--json=short", "call", "org.freedesktop.UDisks2", "/org/freedesktop/UDisks2", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")[1])["data"][0]
    except (ValueError, KeyError, IndexError, TypeError): return []
    visto = False
    for x in o.values():
        nome = " ".join((x.get("org.freedesktop.UDisks2.Drive") or {}).get("Model", {}).get("data", "").split())
        a, n = x.get("org.freedesktop.UDisks2.Drive.Ata") or {}, x.get("org.freedesktop.UDisks2.NVMe.Controller") or {}
        visto = visto or bool((a.get("SmartUpdated") or {}).get("data") or (n.get("SmartUpdated") or {}).get("data"))
        if (a.get("SmartFailing") or {}).get("data") or (n.get("SmartCriticalWarning") or {}).get("data"):
            return [voce("disco", "bad", T("Il disco «%1» sta per rompersi", nome or "?"), T("Copia subito i tuoi file su un altro disco: è la cosa più importante di questa pagina."), T("Fai il backup"))]
        if ((a.get("SmartNumBadSectors") or {}).get("data") or 0) > 0:
            return [voce("disco", "warn", T("Il disco «%1» ha dei punti rovinati", nome or "?"), T("Può andare avanti a lungo, ma tieni un backup recente."), T("Fai il backup"))]
    return bene("disco", T("Il disco sta bene")) if visto else []


def c_lento():
    m = {k: int(v) for k, v in re.findall(r"^(\w+):\s+(\d+)", leggi("/proc/meminfo"), re.M)}; tot, lib = m.get("MemTotal", 0), m.get("MemAvailable", 0)
    out = []; righe = [l.split(None, 2) for l in sh("ps", "-eo", "rss=,pcpu=,comm=")[1].splitlines()]; righe = [r for r in righe if len(r) == 3]
    if tot and lib < tot * .08:
        g = {}
        for r, _, n in righe: g[n] = g.get(n, 0) + int(r)
        chi = max(g, key=g.get) if g else ""
        out.append(voce("lento", "warn", T("La memoria è quasi finita"), T("Chi ne usa di più è «%1». Chiudi quello che non ti serve.", chi) if chi else "", T("Apri il Monitor")))
    try: carico = float(leggi("/proc/loadavg").split()[1])
    except (IndexError, ValueError): carico = 0
    if carico > (os.cpu_count() or 1) * 1.5:
        chi = max(righe, key=lambda r: float(r[1]))[2] if righe else ""
        out.append(voce("lento", "warn", T("Il computer sta lavorando troppo"), T("Chi lavora di più è «%1».", chi) if chi else "", T("Apri il Monitor")))
    caldo = max((int(x) for p in glob.glob(RADICE + "/sys/class/thermal/thermal_zone*/temp") for x in [leggi(p[len(RADICE):]).strip()] if x.isdigit()), default=0)
    if caldo >= 95000: out.append(voce("caldo", "warn", T("Il computer è molto caldo: %1 °C", caldo // 1000), T("Per raffreddarsi va più piano. Libera le prese d'aria e chiudi i programmi pesanti.")))
    return out[:2] or bene("lento", T("Memoria e processore sono tranquilli"))


def c_ora():
    if not ci("timedatectl"): return []
    k = dict(l.split("=", 1) for l in sh("timedatectl", "show")[1].splitlines() if "=" in l)
    if k.get("NTP") == "no" and k.get("CanNTP") == "yes": return [voce("ora", "warn", T("L'orologio non si regola da solo"), T("Con l'ora sbagliata molti siti non si aprono."), T("Accendi"))]
    return []


def c_scrivania():
    if not os.path.exists(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "orbita-riserva")): return []
    return [voce("scrivania", "bad", T("La scrivania di Orbita non è partita"), T("Stai usando quella di riserva. Prova a farla ripartire; se non basta, torna a un punto di ripristino."), T("Riprova")),
            voce("punti", "warn", T("Torna a quando funzionava"), T("I tuoi documenti restano come sono."), T("Punti di ripristino"), "computer")]


CONTROLLI = [c_scrivania, c_disco, c_rete, c_audio, c_spazio, c_programmi, c_stampa, c_servizi, c_lento, c_ora]
PESO = {"bad": 0, "warn": 1, "info": 2, "ok": 3}


def controlla():
    def uno(c):
        try: return c()
        except Exception as x: print(c.__name__, repr(x), file=sys.stderr); return []       # un controllo rotto non nasconde gli altri
    with concurrent.futures.ThreadPoolExecutor(len(CONTROLLI)) as p: v = [x for l in p.map(uno, CONTROLLI) for x in l]
    return sorted(v, key=lambda x: PESO[x["stato"]])


# ── le riparazioni ──
def apri(*c): subprocess.Popen(c, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return True


def r_nomi():
    for l in sh("nmcli", "-t", "-f", "UUID,TYPE,ACTIVE", "con", "show")[1].splitlines():
        u, tipo, att = (l.split(":") + ["", ""])[:3]
        if att == "yes" and tipo in ("802-11-wireless", "802-3-ethernet"): return sh("nmcli", "con", "up", "uuid", u, t=45)[0] == 0
    return False


def r_audio(): r = sh("systemctl", "--user", "restart", "pipewire", "pipewire-pulse", "wireplumber", t=20)[0] == 0; time.sleep(2); return r
def r_muto(): sh("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"); n = re.search(r"([\d.]+)", sh("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")[1]); return float(n[1]) >= .1 if n and float(n[1]) >= .1 else sh("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "0.35")[0] == 0
def r_wifi(): r = sh("nmcli", "radio", "wifi", "on")[0] == 0; time.sleep(6); return r


def r_scrivania():
    try: os.remove(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "orbita-riserva"))
    except OSError: pass
    for x in ("waybar", "swaync"): sh("pkill", "-u", str(os.getuid()), "-x", x)
    return apri("orbita-shell")


def r_anteprime():
    """le miniature si rifanno da sole; il resto di ~/.cache può servire a chi l'ha messo"""
    d = os.path.join(CASA, ".cache", "thumbnails")
    if os.path.isdir(d) and not os.path.islink(d): shutil.rmtree(d, ignore_errors=True)


RIPARA = {"wifi": r_wifi, "nomi": r_nomi, "audio": r_audio, "muto": r_muto, "ora": lambda: sh("timedatectl", "set-ntp", "true", t=60)[0] == 0, "scrivania": r_scrivania,
          "porta": lambda: apri("cometa", "http://" + SITO + "/"), "lento": lambda: apri("orbita-monitor"), "disco": lambda: sh("qs", "-c", "orbita", "ipc", "call", "orbita", "backup")[0] == 0}
ROOT = {"rete", "audiomac", "stampa", "stampaferma", "spazio", "programmi", "servizi"}
DIR = "/usr/local/sbin/orbita-cura-root"


def ripara(ids):
    """→ {id: riuscito}. Quello da amministratore va tutto insieme: una password sola. None = password non data"""
    r = {}; root = [i for i in ids if i in ROOT]
    for i in ids:
        if i in RIPARA: r[i] = bool(RIPARA[i]())
    if root:
        if "spazio" in root: r_anteprime()
        c = sh("pkexec", DIR, *root, t=1800)
        fatti = set(re.findall(r"^fatto (\w+)$", c[1], re.M))
        for i in root: r[i] = None if c[0] in (126, 127) else i in fatti
    return r


def rapporto():
    """da mandare a chi aiuta: solo cosa funziona e cosa no, e che computer è"""
    m = re.search(r"model name\s*: (.+)", leggi("/proc/cpuinfo")); k = re.search(r"MemTotal:\s+(\d+)", leggi("/proc/meminfo"))
    righe = ["Orbita " + (leggi("/etc/orbita/versione").strip() or "?") + " · Linux " + os.uname().release + " " + os.uname().machine,
             " · ".join(x for x in (" ".join((leggi("/sys/class/dmi/id/sys_vendor") + " " + leggi("/sys/class/dmi/id/product_name")).split()), m[1].strip() if m else "", f"{int(k[1]) // 1048576 + 1} GB" if k else "") if x), ""]
    # niente nomi di stampanti, dischi o programmi: si tiene la frase senza quello che sta fra «»
    return "\n".join(righe + [{"ok": "✓ ", "info": "· ", "warn": "! ", "bad": "✗ "}[v["stato"]] + re.sub(r"«[^»]*»", "«…»", v["titolo"]) for v in controlla()])


def main():
    a = sys.argv[1:]
    if a[:1] == ["json"]: return print(json.dumps(controlla(), ensure_ascii=False))
    if a[:1] == ["rapporto"]: return print(rapporto())
    if a[:1] == ["ripara"] and a[1:]: r = ripara(a[1:]); print(json.dumps(r)); return sys.exit(0 if r and all(r.values()) else 1)
    if a: sys.exit(__doc__)
    for v in controlla(): print({"ok": "✓", "info": "·", "warn": "!", "bad": "✗"}[v["stato"]], v["titolo"] + (" — " + v["testo"] if v["testo"] and v["stato"] != "ok" else ""))


if __name__ == "__main__": main()
