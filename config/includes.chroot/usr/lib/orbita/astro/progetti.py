"""I progetti della persona, per il Cervello di Mente e per Astro. Li trova il comando «bottega», lo stesso dell'app Progetti: qui si aggiunge di cosa parlano (il LEGGIMI).
  leggi() → la lista vera, può volerci qualche secondo     ricordati() → quella dell'ultima volta, subito
  capisci("a che punto è il sito?", "it") → una funzione che risponde, None se la frase parla d'altro.   Resta tutto sul computer: ai cervelli online non va niente."""
import hashlib, importlib.machinery, importlib.util, json, os, re, shutil, subprocess, sys, time

QUI = os.path.dirname(os.path.abspath(__file__)); BOTTEGA = os.path.join(QUI, "../../../local/bin/bottega")
CASA = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "orbita/progetti.json"); _b = [None]


def _porta(nome, f):
    l = importlib.machinery.SourceFileLoader(nome, f); m = importlib.util.module_from_spec(importlib.util.spec_from_loader(nome, l)); v, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try: l.exec_module(m)
    finally: sys.dont_write_bytecode = v
    return m


def bottega():
    if not _b[0]: _b[0] = _porta("bottega", BOTTEGA)
    return _b[0]


def leggimi(d):
    """le prime frasi del LEGGIMI, senza titolo, immagini, codice e segni"""
    try: n = next((x for x in sorted(os.listdir(d)) if re.fullmatch(r"(?:readme|leggimi)(?:\.(?:it|en))?(?:\.(?:md|txt|rst))?", x, re.I) and os.path.isfile(os.path.join(d, x))), None)
    except OSError: n = None
    if not n: return ""
    try:
        with open(os.path.join(d, n), encoding="utf-8", errors="replace") as f: t = f.read(20000)
    except OSError: return ""
    t = re.sub(r"```.*?(?:```|$)|<!--.*?-->|<[^>]+>|!\[[^\]]*\]\([^)]*\)", " ", t, flags=re.S); t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    r = [re.sub(r"[*_`]+", "", x).strip(" >-•\t") for x in t.split("\n") if x.strip() and not re.match(r"\s*(?:#|[=\-|:]{3,}|\||\[)", x)]
    return " ".join(x for x in r if len(x) > 2)[:600]


def ricordati():
    try:
        with open(CASA, encoding="utf-8") as f: x = json.load(f)
        return [p for p in x if isinstance(p, dict) and p.get("nome") and os.path.isdir(p.get("cartella", ""))]
    except (OSError, ValueError, TypeError): return []


def leggi():
    l = [{**p, "id": "p" + hashlib.sha256(p["cartella"].encode()).hexdigest()[:10], "parla": leggimi(p["cartella"])} for p in bottega().tutti()[:200]]
    try:
        os.makedirs(os.path.dirname(CASA), exist_ok=True); t = f"{CASA}.{os.getpid()}"
        with os.fdopen(os.open(t, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f: json.dump(l, f, ensure_ascii=False)
        os.replace(t, CASA)
    except OSError: pass
    return l


def apri(d):
    """nell'editor se c'è, se no la cartella"""
    if not os.path.isdir(d): return False
    e = next((x for x in ("code", "codium", "code-oss", "zed") if shutil.which(x)), None)
    try: subprocess.Popen([e, d] if e else ["orbita-app", "file", d], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); return True
    except OSError: return False


_PER = r"^\W*(?:(?:ehi |hey |ok )?astro[ ,]+)?(?:per favore[ ,]+|please[ ,]+)?(?:mi |puoi |can you )?"
_TUTTI = re.compile(_PER + r"(?:(?:quali|che|quanti) progetti (?:ho|sto (?:facendo|seguendo)|ci sono)|(?:a )?(?:quali|che) progetti sto (?:lavorando|seguendo)|(?:dimmi|elencami|mostrami|dammi) (?:tutti )?i (?:miei )?progetti|(?:i )?miei progetti|(?:what|which) projects (?:do i have|am i working on)|(?:list|show)(?: me)?(?: all)? my projects|my projects)\W*$", re.I)
_PUNTO = re.compile(_PER + r"(?:(?:a che punto (?:è|sono|sta|siamo)|come (?:va|sta|procede)|dimmi (?:qualcosa )?(?:del|di)|parlami del|cos['’]è|che cos['’]è|cosa sai del)\s*(?:con )?(?:il |del |la |di )?(?:mio )?progetto|(?:how is|how's|what is|what's|tell me about) (?:the |my )?project)\s+[«\"“]?(?P<x>.+?)[»\"”]?(?: going)?\W*$", re.I)
_APRI = re.compile(_PER + r"(?:apri(?:mi)?|open)\s+(?:il |the |my )?(?:mio )?(?:progetto|project)\s+[«\"“]?(?P<x>.+?)[»\"”]?\W*$", re.I)


def _nome(t): return re.sub(r"[\W_]+", " ", re.sub(r"(?<=[a-zà-ÿ])(?=[A-Z])", " ", t)).strip().lower()


def quale(x, l, S):
    """il progetto che la persona ha nominato, anche detto a voce («orbita os» per orbita-os-0.5)"""
    n = _nome(x); k = S.radici(n)
    for f in (lambda p: _nome(p["nome"]) == n, lambda p: _nome(p["nome"]).startswith(n) or _nome(p["nome"]).replace(" ", "") == n.replace(" ", "")):
        r = next((p for p in l if f(p)), None)
        if r: return r
    w = n.split(); r = next((p for p in l if all(any(y == z or S.vicine(y, z) for z in _nome(p["nome"]).split()) for y in w)), None) if w else None      # una lettera sbagliata
    if r: return r
    v = [(min(S.quanto(y, S.radici(_nome(p["nome"]))) for y in k), -i, p) for i, p in enumerate(l)] if k else []; m = max(v, key=lambda z: z[:2], default=None)
    return m[2] if m and m[0] >= .55 else None


def quando(t, it):
    g = (time.time() - t) / 86400
    return ("oggi" if it else "today") if g < 1 else ("ieri" if it else "yesterday") if g < 2 else f"{int(g)} giorni fa" if it and g < 60 else f"{int(g)} days ago" if g < 60 else time.strftime("%d/%m/%Y", time.localtime(t))


def capisci(testo, lingua, S, apre=apri):
    it = lingua == "it"; tt = lambda a, b: a if it else b; a, p, o = _TUTTI.match(testo), _PUNTO.match(testo), _APRI.match(testo)
    if not (a or p or o): return None
    def fai():
        l = leggi()
        if not l: return tt("Non trovo ancora nessun progetto.", "I can't find any projects yet.")
        if a:
            r = "; ".join(f"{x['nome']} ({quando(x['ora'], it)})" for x in l[:6]); n = len(l)
            return tt(f"Hai {n} progetti. Gli ultimi: {r}." if n > 1 else f"Hai un progetto: {r}.", f"You have {n} projects. The latest: {r}." if n > 1 else f"You have one project: {r}.")
        x = quale((p or o)["x"], l, S)
        if not x: return tt(f"Non trovo il progetto «{(p or o)['x']}».", f"I can't find the project “{(p or o)['x']}”.")
        if o: return tt(f"Apro {x['nome']}.", f"Opening {x['nome']}.") if apre(x["cartella"]) else tt("Non riesco ad aprirlo.", "I can't open it.")
        r = [f"{x['nome']}" + (f", {x['lingua']}" if x["lingua"] else "") + "."]
        if x["parla"]: r.append((x["parla"] if len(x["parla"]) <= 180 else x["parla"][:180].rsplit(" ", 1)[0]).rstrip(".,;: ") + ".")
        r.append(tt(f"Toccato {quando(x['ora'], it)}.", f"Last touched {quando(x['ora'], it)}."))
        if x["ultimo"]: r.append(tt(f"Ultimo passo: {x['ultimo']}.", f"Last commit: {x['ultimo']}."))
        if x["cambiati"]: r.append(tt("C'è un file cambiato non ancora salvato in git." if x["cambiati"] == 1 else f"Ci sono {x['cambiati']} file cambiati non ancora salvati in git.", f"Files changed but not committed: {x['cambiati']}."))
        return " ".join(r)
    return fai
