"""Leggere e scrivere documenti veri per l'agente, senza aprire finestre.
  leggi("~/Documenti/preventivo.docx") → testo      Word, Excel, PowerPoint, OpenDocument, PDF, testo
  trova("contratto Verdi") → elenco dei file, dal più recente: guarda i nomi e poi dentro i documenti
  crea("Confronto.xlsx", "Voce | Rossi | Bianchi\\n…", cartella, lingua) → percorso      titoli con #, elenchi con -, tabelle con | . Non copre mai un file che c'è"""
import csv, importlib.util, io, os, re, subprocess, time, unicodedata, zipfile
from xml.etree import ElementTree as E

HOME = os.path.realpath(os.path.expanduser("~")); PESO = 60_000_000
TESTO = (".txt", ".md", ".csv", ".tsv", ".json", ".log", ".html", ".htm", ".xml", ".yaml", ".yml", ".ini", ".py", ".js", ".css", ".tex", ".srt", ".ics")


class No(Exception): """(perché in italiano, in inglese)"""
def _carica(n): s = importlib.util.spec_from_file_location("carte_" + n, os.path.join(os.path.dirname(os.path.abspath(__file__)), n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def _mio(p):
    """solo file della persona, mai quelli nascosti (chiavi, configurazioni), nemmeno passando da un collegamento"""
    p = os.path.realpath(os.path.join(HOME, os.path.expanduser(p.strip().strip("'\"«»")))); r = os.path.relpath(p, HOME)
    if r.startswith("..") and not p.startswith(("/media/", "/run/media/")) or any(x.startswith(".") for x in p.split("/") if x): raise No("quel file non è fra quelli che posso leggere", "that file is not one I may read")
    return p


def _nudo(e): return e.tag.rsplit("}", 1)[-1]
def _xml(z, n):
    if z.getinfo(n).file_size > PESO: raise No("il file è troppo grande", "the file is too big")
    b = z.read(n)
    if b"<!DOCTYPE" in b[:4000] or b"<!ENTITY" in b: raise No("il file non è fatto bene", "the file is malformed")
    return E.fromstring(b)


def _docx(z):
    r = []
    def par(p): return "".join(x.text or "" if _nudo(x) == "t" else "\t" if _nudo(x) == "tab" else "\n" if _nudo(x) == "br" else "" for x in p.iter())
    def giu(e):
        for x in e:
            n = _nudo(x)
            if n == "p": r.append(par(x))
            elif n == "tbl": r.extend(" | ".join(" ".join(par(p) for p in c.iter() if _nudo(p) == "p").strip() for c in t if _nudo(c) == "tc") for t in x if _nudo(t) == "tr")
            elif n in ("sdt", "sdtContent"): giu(x)
    giu(next(x for x in _xml(z, "word/document.xml") if _nudo(x) == "body")); return "\n".join(r)


def _xlsx(z):
    nn = z.namelist(); com = ["".join(t.text or "" for t in s.iter() if _nudo(t) == "t") for s in _xml(z, "xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in nn else []
    nomi = [s.get("name") for s in _xml(z, "xl/workbook.xml").iter() if _nudo(s) == "sheet"]; r = []
    for i, n in enumerate(sorted((x for x in nn if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", x)), key=lambda x: int(re.search(r"\d+", x)[0]))):
        r.append(f"[{nomi[i] if i < len(nomi) else i + 1}]")
        for riga in (x for x in _xml(z, n).iter() if _nudo(x) == "row"):
            v = {}
            for c in (x for x in riga if _nudo(x) == "c"):
                t = next(("".join(y.text or "" for y in x.iter() if _nudo(y) in ("v", "t")) for x in c if _nudo(x) in ("v", "is")), ""); col = 0
                for a in re.match(r"[A-Z]*", c.get("r") or "")[0]: col = col * 26 + ord(a) - 64
                if t: v[col or len(v) + 1] = com[int(t)] if c.get("t") == "s" and t.isdigit() and int(t) < len(com) else re.sub(r"^(-?\d+\.\d{4})\d+$", r"\1", t)
            if v: r.append(" | ".join(v.get(k, "") for k in range(1, min(max(v), 40) + 1)))
    return "\n".join(r)


def _pptx(z):
    r = []
    for i, n in enumerate(sorted((x for x in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", x)), key=lambda x: int(re.search(r"\d+", x)[0])), 1): r += [f"[{i}]"] + [t for p in _xml(z, n).iter() if _nudo(p) == "p" and (t := "".join(x.text or "" for x in p.iter() if _nudo(x) == "t").strip())]
    return "\n".join(r)


def leggi(p, massimo=12000):
    p = _mio(p); est = os.path.splitext(p)[1].lower()
    if not os.path.isfile(p): raise No("quel file non c'è", "there is no such file")
    if os.path.getsize(p) > PESO: raise No("il file è troppo grande", "the file is too big")
    try:
        if est == ".pdf": t = subprocess.run(["pdftotext", "-layout", "-l", "60", p, "-"], capture_output=True, timeout=40, stdin=subprocess.DEVNULL).stdout.decode(errors="replace")
        elif est in (".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp"):
            with zipfile.ZipFile(p) as z: t = {".docx": _docx, ".xlsx": _xlsx, ".pptx": _pptx}[est](z) if est[1:] in ("docx", "xlsx", "pptx") else "\n".join("".join(x.itertext()) for x in _xml(z, "content.xml").iter() if _nudo(x) in ("p", "h"))
        elif est in TESTO: t = open(p, encoding="utf-8", errors="replace").read(PESO // 20)
        else: raise No("questo tipo di file non lo so leggere", "I can't read this kind of file")
    except No: raise
    except (OSError, KeyError, StopIteration, ValueError, zipfile.BadZipFile, E.ParseError, subprocess.TimeoutExpired, RuntimeError): raise No("il file è rovinato o protetto", "the file is damaged or protected") from None
    t = re.sub(r"[ \t]{3,}", "  ", re.sub(r"\n{3,}", "\n\n", t)).strip(); return (t[:massimo] + (f"\n(… {len(t)} caratteri in tutto)" if len(t) > massimo else "")) or "(vuoto)"


_VUOTE = set("il lo la i gli le l un uno una di del dello della dei degli delle d da dal dalla in nel nella a al alla con per e o che mio mia miei mie file documento documenti cartella the of in my a an guarda guardami prendi trova cerca fammi dimmi mettili metti fai chi che cosa poi sono stato arrivati arrivate arrivato tabella domani oggi ricordami apri mandami look at get find make me tell then table tomorrow today remind please for and or file files document documents folder".split())
_TIPI = {"foto": (".jpg", ".jpeg", ".png", ".heic", ".webp"), "immagini": (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"), "video": (".mp4", ".mkv", ".mov", ".webm", ".avi"), "musica": (".mp3", ".flac", ".ogg", ".wav", ".m4a"),
         "fogli": (".xlsx", ".ods", ".csv", ".xls"), "presentazioni": (".pptx", ".odp", ".ppt"), "photos": (".jpg", ".jpeg", ".png", ".heic", ".webp"), "images": (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"), "music": (".mp3", ".flac", ".ogg", ".wav", ".m4a"), "sheets": (".xlsx", ".ods", ".csv", ".xls")}
def _piana(t): return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
def _radice(w): return w[:-1] if len(w) > 4 and w[-1] in "aeios" else w      # preventivo = preventivi


def trova(testo="", massimo=40, secondi=8):
    """sola lettura: file della persona, mai quelli nascosti. Prima per nome (anche della cartella), poi dentro i documenti"""
    fine = time.monotonic() + secondi; tt = []; w = [x for x in re.findall(r"[a-z0-9]+", _piana(re.sub(r"\*?\.(\w{2,4})\b", r" \1", testo))) if x not in _VUOTE]
    for d, dd, ff in os.walk(HOME):
        dd[:] = [x for x in dd if not x.startswith(".") and x not in ("node_modules", "__pycache__", "venv") and not os.path.islink(os.path.join(d, x))]
        for f in ff:
            if f.startswith(".") or f.endswith("~"): continue
            p = os.path.join(d, f)
            try: st = os.stat(p, follow_symlinks=False)
            except OSError: continue
            tt.append((st.st_mtime, st.st_size, p))
        if len(tt) > 60000 or time.monotonic() > fine: break
    tt.sort(reverse=True); est = tuple(e for x in w for e in _TIPI.get(x, ())); w = [_radice(x) for x in w if x not in _TIPI]
    if est: tt = [x for x in tt if x[2].lower().endswith(est)]
    def quante(p): n = _piana(os.path.relpath(p, HOME)); return sum(x in n for x in w)
    v = [(quante(x[2]), x) for x in tt] if w else [(0, x) for x in tt]; dentro = {}
    if w and max((k for k, _ in v), default=0) < len(w):                 # nei nomi non c'è tutto: si guarda dentro i documenti, dai più recenti
        for i, (k, x) in enumerate(v):
            if time.monotonic() > fine: break
            if x[1] > 5_000_000 or not x[2].lower().endswith((".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp", ".pdf", ".txt", ".md", ".csv")): continue
            try: t = _piana(leggi(x[2], 60000))
            except No: continue
            q = _piana(os.path.relpath(x[2], HOME)); n = sum(y in q or y in t for y in w)
            if n > k: v[i] = (n, x); dentro[x[2]] = True
    if w: top = max((k for k, _ in v), default=0); v = [y for y in v if top and y[0] == top]
    r = [f"{p.replace(HOME, '~', 1)}  ({time.strftime('%d/%m/%Y %H:%M', time.localtime(t))}, {f'{g / 1e6:.1f} MB' if g > 1e6 else f'{max(1, g // 1000)} kB'}{', nel testo' if p in dentro else ''})" for _, (t, g, p) in v[:massimo]]
    return "\n".join(r) + (f"\n(… altri {len(v) - massimo})" if len(v) > massimo else "") or "(nessun file)"


_NUM = re.compile(r"^[-+−]?(?:\d{1,3}(?:[. ]\d{3})+|\d+)(?:,\d+)?$|^[-+−]?\d+(?:\.\d+)?$|^[-+−]?\d{1,3}(?:,\d{3})+(?:\.\d+)?$")
def _numero(t, it=True):
    """→ (numero, stile) o None. «1.250,50 €» è un numero, «0123» e «12/3» no"""
    x = t.strip(); st = "euro" if "€" in x else "perc" if x.endswith("%") else ""; y = x.replace("€", "").replace("%", "").strip().replace("−", "-")
    if not _NUM.match(y) or re.match(r"^-?0\d", y): return None
    if it and re.match(r"^-?\d{1,3}(\.\d{3})+$", y): y = y.replace(".", "")
    elif it and "," in y and not re.match(r"^-?\d{1,3}(?:,\d{3})+\.\d+$", y): y = y.replace(".", "").replace(" ", "").replace(",", ".")
    else: y = y.replace(",", "").replace(" ", "")
    n = float(y); return (n / 100, "perc") if st == "perc" else (n, st or ("int" if n == int(n) and "." not in y else "dec"))


def _celle(r): return [re.sub(r"^=\s*(-?[\d.,]+\s*€?)$", r"\1", re.sub(r"\*\*|`", "", c).strip()) for c in r.strip().strip("|").split("|")]
def _righe(t):
    """una tabella scritta con | , con le virgole o con i tab"""
    v = [x for x in t.strip().split("\n") if x.strip()]
    if sum("|" in x for x in v) >= max(1, len(v) // 2): return [_celle(x) for x in v if "|" in x and not re.fullmatch(r"[\s|:-]+", x)]
    d = "\t" if any("\t" in x for x in v) else ";" if sum(x.count(";") for x in v) > sum(x.count(",") for x in v) else ","; return [[c.strip() for c in r] for r in csv.reader(io.StringIO("\n".join(v)), delimiter=d)]


def _foglio(dove, titolo, testo, it):
    X = _carica("foglio"); ff = []
    pezzi = re.split(r"(?m)^#+ +(.+)$", testo); gruppi = [(titolo, pezzi[0])] * bool(pezzi[0].strip()) + list(zip(pezzi[1::2], pezzi[2::2]))
    for nome, t in gruppi:
        r = _righe(t)
        if len(r) < 2: continue
        n = max(map(len, r)); r = [x + [""] * (n - len(x)) for x in r]; corpo = []
        for i, x in enumerate(r[1:], 5):
            fine = i == len(r) + 3 and re.match(r"(?:totale|somma|media|total|sum|average)\b", x[0], re.I); c = []
            for j, y in enumerate(x):
                k = _numero(y, it); f = re.fullmatch(r"=[\s*]*(SUM|SOMMA|AVERAGE|MEDIA|MAX|MIN)\b.*", y, re.I)
                da = next((q for q in range(1, j) if _numero(x[q], it)), j)
                if f and not fine and f[1].upper() in ("SUM", "SOMMA") and re.match(r"(?:totale|somma|total|sum)\b", r[0][j], re.I) and da < j:      # il totale di una riga: le voci alla sua sinistra
                    v = [z for q in range(da, j) if (z := _numero(x[q], it))]; val = sum(z[0] for z in v); x[j] = f"{val:.2f}" + (" €" if v[0][1] == "euro" else "")
                    c.append((f"=SUM({X.lettera(da)}{i}:{X.lettera(j - 1)}{i})", v[0][1], val)); continue
                if (f or fine and k and j) and len(r) > 3:                 # i totali si rifanno qui: così ricalcolano e sono giusti
                    v = [_numero(z[j], it) for z in r[1:(-1 if fine else i - 4)]]; v = [z for z in v if z]
                    if v: F = {"SOMMA": "SUM", "MEDIA": "AVERAGE"}.get((f or [0, "AVERAGE" if re.match("media|average", x[0], re.I) else "SUM"])[1].upper(), (f or [0, "SUM"])[1].upper()); val = {"SUM": sum, "AVERAGE": lambda q: sum(q) / len(q), "MAX": max, "MIN": min}[F]([z[0] for z in v]); c.append((f"={F}({X.lettera(j)}5:{X.lettera(j)}{i - 1})", "tot_" + v[0][1], val)); continue
                c.append((k[0], ("tot_" if fine else "") + k[1]) if k else (X.Testo(y), "tot_testo" if fine else "testo"))
            corpo.append(c)
        larghe = [min(46, max(11, max(len(x[j]) for x in r) + 4)) for j in range(n)]
        ff.append({"nome": nome, "larghe": larghe, "righe": [[(X.Testo(nome), "titolo")], [], [], [(X.Testo(y), "testa" if j == 0 else "testa_d" if len(r) > 1 and _numero(r[1][j], it) else "testa_s") for j, y in enumerate(r[0])], *corpo], "ferma": "A5", "filtro": f"A4:{X.lettera(n - 1)}{len(r) + 3 - bool(re.match(r'(?:totale|somma|media|total|sum|average)', r[-1][0], re.I))}", "alte": {1: 34}})
    if not ff: raise No("per un foglio serve una tabella: colonne divise da |", "a sheet needs a table: columns separated by |")
    X.scrivi(dove, titolo, ff)


def _documento(dove, titolo, testo, lingua):
    W = _carica("documento"); p = []; tab = []; netto = lambda x: re.sub(r"\*\*|__|`", "", x).strip()
    def chiudi():
        if tab: p.append(("tabella", next((y[1] for y in reversed(p) if y[0] == "h2"), titolo), [_celle(x) for x in tab if not re.fullmatch(r"[\s|:-]+", x)])); tab.clear()
    for x in testo.split("\n"):
        x = x.rstrip()
        if x.count("|") >= 2 or tab and "|" in x: tab.append(x); continue
        chiudi()
        if not x.strip() or re.fullmatch(r"\s*[-*_]{3,}\s*", x): continue
        if m := re.match(r"(#+) +(.+)", x):
            if len(m[1]) == 1 and not p and netto(m[2]).lower() == titolo.lower(): continue
            p.append(("h2", netto(m[2])))
        elif m := re.match(r"\s*(?:[-*•]|\d+[.)]) +(.+)", x):
            if p and p[-1][0] == "lista": p[-1][1].append(netto(m[1]))
            else: p.append(("lista", [netto(m[1])]))
        else: p.append(("p", netto(x)))
    chiudi(); W.scrivi(dove, titolo, "", p, lingua)


def crea(nome, testo, cartella, lingua="it"):
    if m := re.match(r"(.{1,90}?\.(?:docx|xlsx|csv|txt|md))\s*([|;\t].*)$", nome.strip(), re.I): nome, testo = m[1], m[2] + "\n" + testo   # il nome sulla stessa riga della tabella
    nome = nome.strip().strip("'\"«»|#* "); est = os.path.splitext(nome)[1].lower(); d = os.path.dirname(nome)
    if est not in (".docx", ".xlsx", ".csv", ".txt", ".md"): raise No("la prima riga deve essere solo il nome del file, che finisce con .docx, .xlsx, .csv, .txt o .md", "the first line must be only the file name, ending with .docx, .xlsx, .csv, .txt or .md")
    if not testo.strip(): raise No("manca il contenuto", "the content is missing")
    pezzi = d.split("/")                                     # «~/Desktop» su un computer in italiano è Scrivania, e viceversa
    if len(pezzi) > 1 and pezzi[0] == "~" and not os.path.isdir(os.path.join(HOME, pezzi[1])):
        for x in (("Desktop", "Scrivania"), ("Documents", "Documenti"), ("Downloads", "Scaricati"), ("Pictures", "Immagini")):
            if pezzi[1] in x and os.path.isdir(os.path.join(HOME, y := x[x[0] == pezzi[1]])): d = "/".join(["~", y] + pezzi[2:])
    cartella = _mio(d) if d else cartella; os.makedirs(cartella, exist_ok=True); b = re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", os.path.splitext(os.path.basename(nome))[0]).strip(" .")[:80] or "Astro"; p = os.path.join(cartella, b + est); i = 2
    while os.path.lexists(p): p = os.path.join(cartella, f"{b} {i}{est}"); i += 1
    m = re.match(r"\s*# +(.+)\n", testo); titolo = m[1].strip() if m else b
    if est == ".xlsx": _foglio(p, b, testo, lingua == "it")
    elif est == ".docx": _documento(p, titolo, testo, lingua)
    else:
        with open(p, "x", encoding="utf-8") as f: f.write(testo.rstrip() + "\n")
    return p
