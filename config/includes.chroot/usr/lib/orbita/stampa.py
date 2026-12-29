"""Stampare in Orbita. Le stampanti le trova CUPS da solo (rete e USB, senza driver): qui si scelgono, si manda il foglio e si guarda la coda.
  orbita-stampa FILE            apre la finestra di stampa        orbita-stampa --elenco   le stampanti (JSON)"""
import glob, os, re, shutil, subprocess, sys, tempfile
ENV = dict(os.environ, LC_ALL="C.UTF-8")
UFFICIO = (".odt", ".ods", ".odp", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".rtf", ".csv")
FOTO = (".webp", ".heic", ".avif", ".bmp", ".svg", ".tif", ".tiff", ".ico")
DIRETTI = (".pdf", ".png", ".jpg", ".jpeg", ".gif", ".txt", ".md", ".log")
NOME = re.compile(r"^[A-Za-z0-9_][^\s/#'\"\\?]{0,126}$")        # un nome di coda come li accetta CUPS, mai un'opzione


def sh(*c, t=15):
    try: r = subprocess.run(c, capture_output=True, text=True, timeout=t, env=ENV, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired: return 124, "", ""
    except OSError: return 127, "", ""


def pronta(): return bool(shutil.which("lp")) and (os.path.exists("/usr/sbin/cupsd") or bool(shutil.which("cupsd")))


def elenco():
    """[{id, nome, scelta, ferma}]: quelle messe a mano e quelle che si annunciano da sole"""
    d = re.search(r"destination: (\S+)", sh("lpstat", "-d")[1]); d = d[1] if d else ""
    ids = list(dict.fromkeys(x.strip() for x in sh("lpstat", "-e", t=20)[1].splitlines() if NOME.match(x.strip())))
    ferme = set(re.findall(r"^printer (\S+) disabled", sh("lpstat", "-p")[1], re.M))
    return [{"id": x, "nome": x.replace("_", " "), "scelta": x == d or (not d and i == 0), "ferma": x in ferme} for i, x in enumerate(ids)]


def coda(): return [{"id": f[0], "nome": re.sub(r"-\d+$", "", f[0]).replace("_", " "), "peso": int(f[2]) if len(f) > 2 and f[2].isdigit() else 0} for l in sh("lpstat", "-o")[1].splitlines() if (f := l.split())]
def stato(): return {"pronta": pronta(), "stampanti": elenco() if pronta() else [], "coda": coda() if pronta() else []}
def scegli(p): return bool(NOME.match(p)) and sh("lpoptions", "-d", p)[0] == 0
def annulla(j): return bool(re.fullmatch(r"[A-Za-z0-9_][^\s/#'\"\\?]*-\d+", j)) and sh("cancel", j)[0] == 0


def pagine(t):
    """"1-3, 7" → "1-3,7"; "" = tutte; None = non va bene"""
    t = re.sub(r"\s+", "", t).replace(";", ",").replace("–", "-").strip(",")
    if not t: return ""
    if not re.fullmatch(r"\d{1,5}(-\d{1,5})?(,\d{1,5}(-\d{1,5})?)*", t): return None
    return t if all(int(a) >= 1 and (not b or int(b) >= int(a)) for a, _, b in (x.partition("-") for x in t.split(","))) else None


def prepara(f, d):
    """→ un file che CUPS sa stampare, oppure None"""
    e = os.path.splitext(f)[1].lower()
    if e in DIRETTI: return f
    if e in UFFICIO:
        s = shutil.which("soffice") or shutil.which("libreoffice") or next(iter(glob.glob("/usr/lib/libreoffice/program/soffice")), "")
        if s: sh(s, "-env:UserInstallation=file://" + d + "/profilo", "--headless", "--convert-to", "pdf", "--outdir", d, f, t=120)
        return next(iter(glob.glob(d + "/*.pdf")), None)
    if e in FOTO:
        from PySide6.QtGui import QImageReader
        r = QImageReader(f); r.setAutoTransform(True); i = r.read(); q = d + "/foto.png"; return q if not i.isNull() and i.save(q) else None
    try:
        with open(f, "rb") as h: b = h.read(4096)
        b.decode("utf-8"); return f if b and b"\0" not in b else None      # un testo con un'estensione qualunque
    except (OSError, UnicodeDecodeError): return None


def stampa(f, stampante="", copie=1, pag="", fronte=False, grigio=False):
    """→ "" se è partita, se no il motivo"""
    p = pagine(pag)
    if p is None: return "Le pagine non vanno bene: scrivi per esempio 1-3, 7."
    if stampante and not NOME.match(stampante): return "Questa stampante non c'è più."
    if not os.path.isfile(f): return "Il file non c'è più."
    d = tempfile.mkdtemp(prefix="orbita-stampa-", dir=os.environ.get("XDG_RUNTIME_DIR") or None)
    try:
        q = prepara(f, d)
        if not q: return "Questo tipo di file non si può stampare."
        c = ["lp", "-n", str(max(1, min(99, int(copie)))), "-t", os.path.basename(f)[:80], "-o", "fit-to-page"]
        if stampante: c += ["-d", stampante]
        if p: c += ["-o", "page-ranges=" + p]
        c += ["-o", "sides=" + ("two-sided-long-edge" if fronte else "one-sided")]
        if grigio: c += ["-o", "print-color-mode=monochrome"]
        return "" if sh(*c, "--", q, t=60)[0] == 0 else "La stampante non ha accettato il foglio. Controlla che sia accesa."
    finally: shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    import json
    if sys.argv[1:] == ["--elenco"]: print(json.dumps(stato(), ensure_ascii=False))
    else: sys.exit(__doc__)
