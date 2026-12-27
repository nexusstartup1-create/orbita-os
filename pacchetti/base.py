#!/usr/bin/env python3
"""La base di Orbita: i pacchetti di Debian (Hyprland, Quickshell e le loro librerie) fermi alle versioni provate.

  pacchetti/base.py scarica   scarica in pacchetti/base/ i file elencati in base.lista e ne controlla l'impronta
  pacchetti/base.py cerca     dice se in Debian ci sono versioni più nuove, senza cambiare niente (esce con 3 se ce ne sono)
  pacchetti/base.py nuova     riscrive base.lista con le versioni di oggi: dopo vanno PROVATE (il plugin delle
                              barre e del vetro va ricompilato con strumenti/barre/compila.sh se cambia hyprland)"""
import concurrent.futures, datetime, hashlib, lzma, os, sys, urllib.request

QUI = os.path.dirname(os.path.abspath(__file__)); LISTA = QUI + "/base.lista"; DOVE = QUI + "/base"
DEBIAN = "https://deb.debian.org/debian"; FOTO = "https://snapshot.debian.org/archive/debian"
ARCH = ("amd64", "arm64")
# la scrivania: chi la disegna, chi la blocca, e le librerie che cambiano insieme a lei
NOMI = """hyprland hyprland-guiutils hyprlock hypridle hyprpolkitagent xdg-desktop-portal-hyprland quickshell
qml6-module-org-hyprland-style libcpptrace1 libudis86-0 libxkbcommon0 libxkbcommon-x11-0 libxkbregistry0""".split()
FAMIGLIE = ("libhypr", "libaquamarine")   # anche quando cambiano numero nel nome


def prendi(url, secs=120):
    r = urllib.request.Request(url, headers={"User-Agent": "orbita-base"})
    with urllib.request.urlopen(r, timeout=secs) as f:
        return f.read()


def oggi():
    """→ righe (arch, nome, versione, impronta, grandezza, percorso) dai backports di adesso"""
    out = []
    for a in ARCH:
        testo = lzma.decompress(prendi(f"{DEBIAN}/dists/trixie-backports/main/binary-{a}/Packages.xz")).decode()
        tutti = {}
        for blocco in testo.split("\n\n"):
            d = dict(r.split(": ", 1) for r in blocco.splitlines() if ": " in r and r[0] != " ")
            if d:
                tutti[d["Package"]] = d
        # si parte dai nomi e si seguono solo le librerie della famiglia di cui c'è davvero bisogno
        coda, presi = [n for n in NOMI if n in tutti], {}
        while coda:
            n = coda.pop()
            if n in presi:
                continue
            presi[n] = tutti[n]
            for x in (tutti[n].get("Pre-Depends", "") + "," + tutti[n].get("Depends", "")).replace("|", ",").split(","):
                x = x.strip().split(" ")[0].split(":")[0]
                if x in tutti and x.startswith(FAMIGLIE):
                    coda.append(x)
        mancano = [n for n in NOMI if n not in presi]
        if mancano:
            print(f"avviso: per {a} non ci sono {' '.join(mancano)}", file=sys.stderr)
        out += [(a, n, d["Version"], d["SHA256"], d["Size"], d["Filename"]) for n, d in presi.items()]
    return sorted(out)


def lista():
    with open(LISTA, encoding="utf-8") as f:
        r = f.read().splitlines()
    quando = next(x.split()[-1] for x in r if x.startswith("# fotografia"))
    return quando, [tuple(x.split()) for x in r if x and x[0] != "#"]


def buono(p, sha):
    if not os.path.exists(p):
        return False
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest() == sha


def nome_file(riga):
    # niente "~" né "+" nei nomi: GitHub li cambia
    return os.path.basename(riga[5]).replace("~", ".").replace("+", ".")


def uno(quando, riga):
    p = f"{DOVE}/{nome_file(riga)}"
    if buono(p, riga[3]):
        return
    errore = None
    for u in (DEBIAN, f"{FOTO}/{quando}") * 2:   # Debian tiene solo l'ultima versione, l'archivio storico le tiene tutte
        try:
            dati = prendi(f"{u}/{riga[5]}")
        except OSError as e:
            errore = e
            continue
        if hashlib.sha256(dati).hexdigest() == riga[3]:
            with open(p + ".parte", "wb") as f:
                f.write(dati)
            os.replace(p + ".parte", p)
            return
        errore = "impronta diversa"
    raise SystemExit(f"{riga[1]} ({riga[0]}): {errore}")


def scarica():
    quando, righe = lista(); os.makedirs(DOVE, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda r: uno(quando, r), righe))
    giusti = {nome_file(r) for r in righe}
    for f in os.listdir(DOVE):                    # restano solo le versioni della lista
        if f.endswith((".deb", ".parte")) and f not in giusti:
            os.remove(f"{DOVE}/{f}")
    print(f"Base: {len(righe)} pacchetti, impronte giuste.")


def main():
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "scarica":
        scarica()
    elif c == "nuova":
        righe = oggi(); t = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        with open(LISTA, "w", encoding="utf-8") as f:
            f.write("# La base di Orbita: versioni provate e impronte. Si riscrive con: pacchetti/base.py nuova\n"
                    f"# fotografia {t}\n# arch nome versione sha256 grandezza percorso\n")
            f.writelines(" ".join(r) + "\n" for r in righe)
        print(f"Scritta base.lista: {len(righe)} pacchetti. Adesso provala prima di pubblicare.")
    elif c == "cerca":
        qui = {r[:2]: r[2] for r in lista()[1]}; la = {r[:2]: r[2] for r in oggi()}
        diverse = [(k, qui.get(k, "-"), la.get(k, "-")) for k in sorted({*qui, *la}) if qui.get(k) != la.get(k)]
        for (a, n), x, y in diverse:
            print(f"{a:6} {n:34} {x} -> {y}")
        print("La base è quella di oggi." if not diverse else "Le versioni nuove arrivano a chi usa Orbita solo se rifai la lista.")
        sys.exit(3 if diverse else 0)
    else:
        sys.exit(__doc__)


main()
