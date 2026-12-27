"""Comandi del terminale a voce.   capisci(testo, lingua, dentro, F) → {"fai": "comando", "con": quello da lanciare, …} oppure None
Tre modi: detti a parole ("quanto spazio c'è sul disco"), per nome ("lancia il comando ls trattino la"), a caso ("lancia un comando casuale").
Quelli che guardano e basta partono subito; tutti gli altri, e quelli sentiti male, passano prima da una domanda con il comando scritto per intero."""
import re, unicodedata

TERM = "orbita-terminal"
TERMINALI = ("foot", "kitty", "alacritty", "xterm", "com.mitchellh.ghostty", "ghostty", "org.wezfurlong.wezterm", "org.kde.konsole", "org.gnome.terminal", "org.gnome.ptyxis", "orbita-terminal")
CASO = "?"                                                          # lo sceglie chi lo lancia, tra quelli che ci sono
A_CASO = ("fastfetch", "luna", "date", "uptime", "df -h", "free -h", "lscpu", "ls -la", "lsblk", "pianeta", "cruscotto")

# (comando, chiede prima?, frasi in italiano, frasi in inglese)
DETTI = [
    ("ls", 0, "mostra i file/elenca i file/fammi vedere i file/che file ci sono/lista dei file", "list the files/show the files/show me the files"),
    ("ls -la", 0, "mostra tutti i file/mostra anche i file nascosti/elenca tutti i file/mostra i file nascosti", "show all files/list all files/show hidden files"),
    ("pwd", 0, "dove sono/in che cartella sono/dimmi dove sono", "where am i/which folder am i in"),
    ("cd ..", 0, "torna indietro/torna alla cartella prima/cartella superiore/sali di una cartella", "go back/go up one folder/parent folder"),
    ("cd ~", 0, "vai alla home/torna alla home/vai nella cartella home", "go home/go to the home folder"),
    ("df -h", 0, "quanto spazio c'è/quanto spazio c'è sul disco/quanto spazio libero ho/spazio sul disco", "how much space is left/disk space/how much disk space is left"),
    ("free -h", 0, "quanta memoria c'è/quanta memoria ho/quanta memoria sto usando/quanta ram ho", "how much memory do i have/memory usage/how much ram do i have"),
    ("btop", 0, "mostra i processi/mostra i programmi aperti/apri il monitor di sistema/che programmi stanno girando", "show the processes/show running programs/system monitor"),
    ("uptime", 0, "da quanto è acceso il computer/da quanto è acceso", "how long has the computer been on/uptime"),
    ("ip -br a", 0, "mostra l'indirizzo ip/qual è il mio indirizzo ip/dimmi l'indirizzo ip/mostra gli indirizzi di rete", "show the ip address/what is my ip address"),
    ("ping -c 4 1.1.1.1", 0, "controlla la connessione/prova la connessione/funziona internet/fai un ping", "check the connection/test the connection/is the internet working"),
    ("fastfetch", 0, "mostra le informazioni del sistema/informazioni sul sistema/dimmi che computer è", "show system information/system info"),
    ("whoami", 0, "chi sono/come mi chiamo", "who am i"),
    ("date", 0, "mostra la data/che data è oggi", "show the date"),
    ("clear", 0, "pulisci lo schermo/pulisci il terminale/cancella lo schermo/svuota lo schermo", "clear the screen/clear the terminal"),
    ("history 20", 0, "mostra la cronologia/ultimi comandi/mostra gli ultimi comandi", "show the history/show the last commands"),
    ("git status", 0, "stato del progetto/mostra lo stato di git", "git status/show the project status"),
    ("orbita", 0, "mostra tutti i comandi/che comandi ci sono/elenco dei comandi", "show all commands/what commands are there"),
    ("pianeta", 0, "mostra il pianeta/fammi vedere il pianeta/fai partire il pianeta", "show the planet/show me the planet"),
    ("luna", 0, "mostra la luna/fammi vedere la luna", "show the moon/show me the moon"),
    ("cruscotto", 0, "mostra il cruscotto/apri il cruscotto", "show the dashboard/open the dashboard"),
    ("spazio", 0, "cosa occupa spazio/cosa occupa il disco/chi occupa spazio", "what is using the disk/what is taking up space"),
    ("scudo", 0, "come sta la sicurezza/controlla la sicurezza", "how safe is this computer/check the security"),
    ("sudo apt update && sudo apt upgrade", 1, "aggiorna i pacchetti/aggiorna i programmi/aggiorna il sistema", "update the packages/upgrade the packages/update the system"),
    (CASO, 0, "lancia un comando casuale/lancia un comando a caso/esegui un comando casuale/esegui un comando a caso/fai un comando a caso/un comando a caso/un comando casuale/lancia un comando qualsiasi/esegui un comando qualsiasi/scrivi un comando casuale/scrivi un comando a caso/fai partire un comando a caso/dai un comando a caso",
     "run a random command/launch a random command/any command/a random command"),
]
# con un pezzo libero in fondo
CARTELLA = "vai nella cartella/vai alla cartella/entra nella cartella/entra in/apri la cartella/spostati nella cartella/spostati in/go to the folder/go into the folder/enter the folder/open the folder"
NUOVA = "crea una cartella che si chiama/crea una cartella chiamata/crea una cartella/crea la cartella/crea una nuova cartella/fai una cartella/create a folder called/create a folder named/create a folder/make a folder"
INSTALLA = "installa il programma/installa l'app/installa/installami/install the app/install"
NOMI = "lancia il comando/lancia comando/lancia/lanciami/esegui il comando/esegui comando/esegui/eseguimi/fai partire il comando/dai il comando/digita il comando/scrivi il comando/avvia il comando/run the command/run/execute the command/execute/launch the command/launch/type the command"
ESPLICITI = {"comando", "command"}

# come vengono scritti i comandi più usati quando si dicono a voce
VOCE = {"ls": "elle esse/l s/el es/elles/elle s/else", "cd": "ci di/c d/see dee", "pwd": "pi vu di/p w d/pi doppia vu di/pi doppio vu di", "df": "di effe/d f", "du": "di u/d u", "ps": "pi esse/p s", "ip": "i pi/i p", "rm": "erre emme/r m",
        "cp": "ci pi/c p", "mv": "emme vu/m v", "htop": "acca top/h top/eic top", "btop": "bi top/b top/bitop", "top": "top", "git": "ghit/gitt/get", "fastfetch": "fast fetch/fast fec/fastfec/fast fatch", "whoami": "who am i/uo ami/chi sono io",
        "uptime": "up time/ap taim", "cat": "ket", "clear": "clia/clir", "date": "deit", "echo": "eco", "python3": "python tre/python 3/python", "nano": "nano", "history": "histori", "uname": "u name/iu neim", "lscpu": "ls cpu/elle esse cpu", "free": "fri", "reboot": "riboot/ri boot/ribut/ribot"}
SEGNI = (("trattino basso", "_", 3), ("underscore", "_", 3), ("doppio trattino", "--", 1), ("trattino trattino", "--", 1), ("dash dash", "--", 1), ("double dash", "--", 1), ("trattino", "-", 1), ("dash", "-", 1), ("minus", "-", 1),
         ("barra", "/", 3), ("slash", "/", 3), ("tilde", "~", 1), ("chiocciola", "@", 3), ("due punti", ":", 3), ("colon", ":", 3), ("asterisco", "*", 3), ("asterisk", "*", 3), ("punto punto", "..", 0), ("dot dot", "..", 0), ("punto", ".", 3), ("dot", ".", 3), ("uguale", "=", 3),
         ("equals", "=", 3), ("pipe", "|", 0), ("maggiore di", ">", 0))        # 1 = si attacca a quello dopo, 3 = da tutte e due le parti

GUARDA = set("ls ll la eza pwd df du free ps uptime whoami lsblk lscpu lsusb lspci fastfetch btop htop top cat head tail wc tree clear date uname cal echo cd pianeta luna cruscotto spazio orbita scudo which file stat".split())
SOLI = {"ip": {"", "a", "addr", "-br a", "r", "route", "link"}, "history": {"", "20"}, "id": {""}, "hostname": {""}, "git": {"status", "log", "diff", "branch", "status -sb"}, "ping": {"-c 4 1.1.1.1"}, "python3": {"--version"}}


def tranquillo(c):
    """guarda e basta: niente sudo, niente che scriva, niente pezzi incollati insieme"""
    if re.search(r"[;|&<>`$(){}\\\n\"'!]", c): return False
    n, _, r = c.partition(" ")
    if n == "date" and r: return False
    return n in GUARDA or r in SOLI.get(n, ())


def _liscio(t): return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))


def battuto(t):
    """"LS trattino la barra home" → "ls -la /home" """
    w = [x for x in re.sub(r"[,;!?]+(?=\s|$)", "", t.strip().rstrip(".")).split()]; b = [_liscio(x) for x in w]; o = []; i = 0
    m = re.match(r"(?:sudo|sudu|pseudo)(?=[a-z]{3}|$)", b[0]) if b else None      # "sudoriboot": sudo e il comando, sentiti attaccati
    if m:
        r = battuto(" ".join(([w[0][m.end():]] if w[0][m.end():] else []) + w[1:])); return "sudo " + r if r else "sudo"
    n, c = next(((len(m.split()), c) for c, modi in VOCE.items() for m in sorted((c + "/" + modi).split("/"), key=len, reverse=True) if b[:len(m.split())] == m.split()), (0, ""))
    if n: o = [c]; i = n
    attacca = False
    while i < len(w):
        v = next(((len(k.split()), s, a) for k, s, a in SEGNI if b[i:i + len(k.split())] == k.split()), None)
        if not v:
            x = w[i] if o else w[i].lower() if w[i][:1].isalpha() else w[i]
            if attacca: o[-1] += x.lower() if o[-1].startswith("-") else x
            else: o.append(x.lower() if re.fullmatch(r"-[A-Za-z]+", x) else x)
            attacca = False; i += 1; continue
        n, s, a = v; i += n
        if a == 0: o.append(s); attacca = False; continue
        # si attacca alla parola prima, ma non al comando né a un'opzione: lì comincia un pezzo nuovo
        if attacca or (a == 3 and len(o) > 1 and not o[-1].startswith("-") and o[-1] not in ("|", ">")): o[-1] += s
        else: o.append(s)
        attacca = True
    return re.sub(r"^apt -get\b", "apt-get", " ".join(o))


def _virgolette(t): return t if re.fullmatch(r"[\w@%+=:,./~-]+", t) and not t.startswith("-") else "'" + t.replace("'", "'\\''") + "'"


DOVE = re.compile(r"[\s,]*\b(?:sul|nel|dal|col|al|su|in|on the|in the|from the|in)\s+termin[a-z]{1,4}\b[\s,.!?]*", re.I)


def capisci(testo, lingua, dentro, F, inizio):
    """dentro: il terminale è davanti, o l'ha appena aperto questa frase.   inizio: quante parole di testo sono l'inizio di una frase di quelle"""
    t = DOVE.sub(" ", testo).strip(" ,;"); detto = t != testo.strip(" ,;")
    if not t: return None
    R = lambda c, chiede, libero=False: {"fai": "comando", "con": c, "app": TERM, "frase": c, "n": None, "conferma": bool(chiede), "libero": libero}
    p = t.split(); s = F.suono(F.parole(t)); giu = [[x for x in f.split()] for f in NOMI.split("/")]
    k = inizio(p, giu); esplicito = k and _liscio(p[k - 1]).strip(".,:") in ESPLICITI
    voti = sorted(((F.simile(s, F.suono(F.parole(f))), c, q) for c, q, it, en in DETTI for f in (it + "/" + en).split("/") if dentro or detto or c == CASO), reverse=True, key=lambda x: x[0])
    if voti and voti[0][0] >= .84: return R(voti[0][1], voti[0][2])
    if not (dentro or detto or esplicito): return None
    if dentro or detto:
        for frasi, fa in ((NUOVA, lambda r: R("mkdir -p " + _virgolette(r), 0)), (CARTELLA, lambda r: R("cd " + _virgolette(r), 0)), (INSTALLA, lambda r: R("installa " + _virgolette(r.lower()), 1))):
            n = inizio(p, [f.split() for f in frasi.split("/")]); r = " ".join(p[n:]).strip(" .,;:!?") if n else ""
            if r: return dict(fa(r), libero=True)
    c = battuto(" ".join(p[k:])) if k else ""
    if not c and (dentro or detto):                                  # solo il nome: "ls", "df -h"
        c = battuto(t); c = c if tranquillo(c) and len(c.split()) <= 3 else ""
    if not c: return None
    r = R(c, not tranquillo(c), True); r["nome"] = c.split()[0]
    if r["nome"] == "sudo" and len(c.split()) > 1: r["nome"] = c.split()[1]
    return r
