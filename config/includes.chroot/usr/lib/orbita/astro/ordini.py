"""Più ordini in una frase, e ordini dentro le app.   piano("apri calcolatrice e fammi due per tre", app, lingua, qui) → [passo, …]
Un passo è quello che torna frasi.capisci, oppure  ordine (con: cosa, dati: su che cosa, app: chi) · tasti (con: "ctrl+z") · scrivi (con: testo) · sito (con: indirizzo).
Se anche un solo pezzo non è chiaro il piano è vuoto: non si fa niente a metà."""
import importlib.util, os, re, unicodedata
from urllib.parse import quote

_s = importlib.util.spec_from_file_location("frasi", os.path.join(os.path.dirname(os.path.abspath(__file__)), "frasi.py")); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)
_s = importlib.util.spec_from_file_location("terminale", os.path.join(os.path.dirname(os.path.abspath(__file__)), "terminale.py")); T = importlib.util.module_from_spec(_s); _s.loader.exec_module(T)
parole, suono, simile = F.parole, F.suono, F.simile; TERM = T.TERM
CALC, NOTE, FILE, IMM, SCR, FOG, PRE, COM = ("orbita-calcolatrice", "orbita-note", "orbita-file", "orbita-immagini", "orbita-scrivi", "orbita-fogli", "orbita-presenta", "cometa")
UFFICIO = (SCR, FOG, PRE)


# ── numeri e conti ──
def _liscio(t): return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))


def _parola(w):
    """duecentocinquanta → 250, ventitremila → 23000; None se non è un numero"""
    if w in F.NUM: return F.NUM[w]
    if w == "mille": return 1000
    m = re.fullmatch(r"(.*?)(mille|mila)(.*)", w)
    if m:
        a = _parola(m[1]) if m[1] else 1 if m[2] == "mille" else None; b = _parola(m[3]) if m[3] else 0
        return a * 1000 + b if a and b is not None and b < 1000 and (a == 1 or m[2] == "mila") else None
    m = re.fullmatch(r"(.*?)cent(o?)(.*)", w)
    if m and w != "cent":
        a = _parola(m[1]) if m[1] else 1; b = (_parola(m[3]) if m[3] else 0) if m[2] else None
        if b is None: b = _parola(m[2] + m[3])
        if a and a < 10 and b is not None and b < 100: return a * 100 + b
    return None


GRANDI = {"mila": 1000, "thousand": 1000, "milione": 10**6, "milioni": 10**6, "million": 10**6, "miliardo": 10**9, "miliardi": 10**9, "billion": 10**9}


def _cifre(x, it):
    """1.500,5 all'italiana, 1,500.5 all'inglese → "1500,5" """
    mi, de = (".", ",") if it else (",", ".")
    if re.fullmatch(r"\d{1,3}(?:%s\d{3})+(?:%s\d+)?" % (re.escape(mi), re.escape(de)), x): x = x.replace(mi, "")
    return x.replace(".", ",") if x.count(".") + x.count(",") <= 1 else None


def _numero(t, i, it):
    """il numero che comincia alla parola i → (testo, dove finisce) oppure None"""
    tot = cur = 0; k = i; visto = False
    while k < len(t):
        x = t[k]
        if x[0].isdigit():
            if visto: break
            v = _cifre(x, it)
            if v is None: return None
            if "," in v:
                return (v, k + 1)
            cur = int(v); visto = True; k += 1; continue
        if x in GRANDI and visto: tot += (cur or 1) * GRANDI[x]; cur = 0; k += 1; continue
        if x == "hundred" and visto and 0 < cur < 10: cur *= 100; k += 1; continue
        if x == "and" and visto and cur and cur % 100 == 0 and k + 1 < len(t) and (_parola(t[k + 1]) or 0) in range(1, 100): k += 1; continue
        v = _parola(x)
        if v is None: break
        if visto and not (cur == 0 and tot or cur and cur % 100 == 0 and 0 < v < 100 or 20 <= cur % 100 and cur % 10 == 0 and 0 < v < 10): break
        cur += v; visto = True; k += 1
    if not visto: return None
    s = str(tot + cur)
    if k + 1 < len(t) and t[k] in ("virgola", "point", "comma"):
        d = ""; j = k + 1
        while j < len(t) and (t[j].isdigit() or _parola(t[j]) is not None) and (d == "" or len(str(_parola(t[j]) if not t[j].isdigit() else t[j])) == 1): d += t[j] if t[j].isdigit() else str(_parola(t[j])); j += 1
        if d: return s + "," + d, j
    if k + 1 < len(t) and (t[k], t[k + 1]) == ("e", "mezzo"): return s + ",5", k + 2
    if k + 2 < len(t) and t[k:k + 3] == ["and", "a", "half"]: return s + ",5", k + 3
    return s, k


SEGNI = sorted(((p.split(), s) for s, f in {
    "×": "moltiplicato per/moltiplicato/per/volte/x/*/×/times/multiplied by", "÷": "diviso per/diviso/fratto/÷/:/divided by/over", "/": "/",
    "+": "piu/+/plus", "−": "meno/-/−/–/minus", "%": "per cento/percento/%/percent/per cent", "²": "al quadrato/²/squared", "^3": "al cubo/cubed",
    "^": "elevato alla/elevato a/elevato/alla/^/to the power of/to the", "√": "radice quadrata di/radice quadrata/radice di/radice/√/the square root of/square root of/square root", "!": "fattoriale/factorial",
    "(": "aperta parentesi/apri parentesi/(/open parenthesis", ")": "chiusa parentesi/chiudi parentesi/)/close parenthesis", "π": "pi greco/pi/pigreco", "T": "tutto/il tutto/all that",
    "0,5×": "la meta di/meta di/half of", "2×": "il doppio di/doppio di/twice/double", "3×": "il triplo di/triplo di"}.items() for p in f.split("/") if p or s == "/"), key=lambda t: -len(t[0]))
SEGNI = [x for x in SEGNI if x[0]] + [(["/"], "÷")]
POTENZE = {"seconda": "2", "terza": "3", "quarta": "4", "quinta": "5", "sesta": "6", "settima": "7", "ottava": "8", "nona": "9", "decima": "10"}
CHIEDE = [x.split() for x in "quanto fa/quanto fanno/quanto e/quant'e/calcola/calcolami/fammi il conto/fammi/mi fai/fai/dimmi quanto fa/dimmi/fa/il conto/what is/what's/how much is/calculate/compute/do/tell me".split("/")]
CHIEDE = sorted(([_liscio(y) for y in x] for x in CHIEDE), key=len, reverse=True)


def conto(testo, lingua="it", qui=False):
    """"due più tre per quattro" → "2+3×4"; None se non è tutto un conto. Con un segno davanti ("più cinque") continua quello di prima: "…+5".
    qui: si sta usando la calcolatrice, quindi una parola storta davanti ("fanni 2x3") non conta"""
    t = re.findall(r"\d+(?:[.,]\d+)*|[a-z]+(?:'[a-z]+)?|[-+*×x/÷:=()^²%√−–]", _liscio(testo).replace("²", " al quadrato ") if "²" in testo else _liscio(testo)); it = lingua == "it"; via = True; chiede = False
    while via:
        via = False
        for c in CHIEDE:
            if t[:len(c)] == c: t = t[len(c):]; via = True; chiede = chiede or c not in (['fammi'], ['fai'], ['mi', 'fai'], ['do']); break
    if not chiede:                                                # "quanto sa due più tre", "quanto palla radice di nove"
        k = next((k for k in (2, 1) if len(t) > k and all(x.isalpha() for x in t[:k]) and max(simile(suono(t[:k]), suono(c)) for c in (["quanto", "fa"], ["what", "is"], ["calcola"], ["calculate"])) >= .7), 0)
        if not k and qui: k = next((i for i, x in enumerate(t[:4]) if _numero(t, i, it) or any(t[i:i + len(p)] == p for p, _ in SEGNI)), 0); k = k if all(x.isalpha() for x in t[:k]) and k <= 3 else 0
        t = t[k:]
    while t and (t[-1] in ("=", "uguale", "equals", "fa", "please") or t[-2:] == ["per", "favore"]): t = t[:-2] if t[-1] == "favore" else t[:-1]
    if not t or len(t) > 60: return None
    o = []; i = 0; vuole = True; aperte = 0; segni = 0; davanti = False       # vuole: adesso ci va un numero
    while i < len(t):
        n = _numero(t, i, it) if vuole else None
        if n: o.append(n[0]); i = n[1]; vuole = False; continue
        s = next(((p, s) for p, s in SEGNI if t[i:i + len(p)] == p), None)
        if not s:
            if t[i] in ("il", "la", "lo", "l", "the", "di", "of", "del", "dell", "a"):       # "il 20 per cento di 150"
                if t[i] in ("di", "of", "del", "dell") and o and o[-1] == "%" and not vuole: o.append("×"); vuole = True
                elif not vuole and t[i] not in ("il", "la", "the", "a", "l", "lo"): return None
                i += 1; continue
            return None
        p, s = s; i += len(p)
        if s == "T":
            if not o or vuole or aperte: return None
            o = ["("] + o + [")"]; continue
        if s in ("+", "×", "÷", "−"):
            segni += 1
            if vuole:
                if not o and i < len(t): davanti = True
                elif s != "−" or o[-1] not in ("×", "÷", "("): return None
            o.append(s); vuole = True
        elif s in ("%", "²", "^3", "!"):
            if vuole and not (not o and s != "%"): return None
            davanti = davanti or not o; o.append(s); segni += 1; vuole = False
        elif s == "^":
            if vuole and o: return None
            davanti = davanti or not o; segni += 1; o.append(s)
            if i < len(t) and t[i] in POTENZE: o.append(POTENZE[t[i]]); i += 1; vuole = False
            else: vuole = True
        elif s in ("√", "(", "0,5×", "2×", "3×"):
            if not vuole:
                if s != "(": return None
                o.append("×")
            o.append(s); segni += s != "("; aperte += s == "("; vuole = True
        elif s == ")":
            if vuole or not aperte: return None
            aperte -= 1; o.append(s)
        elif s == "π":
            if not vuole: return None
            o.append(s); segni += 1; vuole = False
    if vuole or not segni or aperte < 0: return None
    e = "".join(o) + ")" * aperte
    if davanti and not (chiede and e[0] == "−"): e = "…" + e
    return e if len(e) <= 36 and re.search(r"[\dπ²!]", e) else None


# ── ordini fissi delle app: (app, cosa, dati, frasi in italiano, frasi in inglese) ──  "" = in ogni finestra, con la tastiera
ORDINI = [
    (CALC, "azzera", "", "azzera/cancella tutto/cancella/azzera la calcolatrice", "clear/clear all/reset"),
    (NOTE, "elenco", "", "fai un elenco/elenco puntato", "make a list/bulleted list"),
    (FILE, "indietro", "", "torna indietro/indietro", "go back/back"),
    (FILE, "avanti", "", "vai avanti/avanti", "go forward/forward"),
    (FILE, "su", "", "cartella superiore/vai alla cartella superiore/sali di una cartella", "parent folder/go up one folder/go up"),
    (FILE, "nascosti", "", "mostra i file nascosti/nascondi i file nascosti", "show hidden files/hide hidden files"),
    (FILE, "ordina", "name", "ordina per nome/metti in ordine alfabetico", "sort by name"),
    (FILE, "ordina", "time", "ordina per data/metti prima i più recenti", "sort by date"),
    (FILE, "ordina", "size", "ordina per dimensione/ordina per grandezza", "sort by size"),
    (FILE, "vista", "", "mostra come elenco/mostra come griglia/cambia vista", "show as list/show as grid/change the view"),
    (IMM, "avanti", "", "prossima foto/foto successiva/avanti/foto dopo", "next picture/next photo/next"),
    (IMM, "indietro", "", "foto precedente/indietro/foto prima", "previous picture/previous photo/previous"),
    (IMM, "ruota", "", "ruota la foto/gira la foto/ruota", "rotate the picture/rotate the photo/rotate"),
    (IMM, "piu", "", "ingrandisci/ingrandisci la foto/zoom avanti", "zoom in/make it bigger"),
    (IMM, "meno", "", "rimpicciolisci/rimpicciolisci la foto/zoom indietro", "zoom out/make it smaller"),
    (IMM, "tutte", "", "mostra tutte le foto/torna alle foto", "show all photos/back to the photos"),
    (UFFICIO, "grassetto", "", "grassetto/metti in grassetto/metti il grassetto/togli il grassetto", "bold/make it bold"),
    (UFFICIO, "corsivo", "", "corsivo/metti in corsivo/metti il corsivo/togli il corsivo", "italic/make it italic"),
    (UFFICIO, "sottolineato", "", "sottolineato/sottolinea/metti il sottolineato/togli il sottolineato", "underline/underline it"),
    (UFFICIO, "pdf", "", "esporta in pdf/salva in pdf/fai un pdf/salva come pdf", "export to pdf/save as pdf/make a pdf"),
    (UFFICIO, "tutto", "", "seleziona tutto", "select all"),
    ((SCR, PRE), "centro", "", "centra il testo/allinea al centro/metti al centro", "center the text/align center"),
    ((SCR, PRE), "sinistra", "", "allinea a sinistra", "align left"),
    ((SCR, PRE), "destra", "", "allinea a destra", "align right"),
    (SCR, "giustifica", "", "giustifica/giustifica il testo", "justify/justify the text"),
    (SCR, "stile", "Title", "stile titolo/metti come titolo/fallo diventare un titolo", "title style/make it a title"),
    (SCR, "stile", "Heading 1", "stile capitolo/metti come capitolo", "heading style/make it a heading"),
    (SCR, "stile", "Text body", "stile testo/testo normale", "body text/normal text"),
    (SCR, "puntini", "", "elenco puntato/fai un elenco", "bulleted list/bullet list"),
    (SCR, "numeri", "", "elenco numerato", "numbered list"),
    (SCR, "pagina", "", "pagina nuova/nuova pagina/vai a pagina nuova", "new page/page break"),
    (SCR, "data", "", "metti la data di oggi/inserisci la data", "insert the date/insert today's date"),
    (FOG, "somma", "", "somma/fai la somma/fammi la somma", "sum/add them up"),
    (FOG, "foglio", "", "nuovo foglio/aggiungi un foglio", "new sheet/add a sheet"),
    (FOG, "giu", "", "riga sotto/cella sotto/vai giù", "next row/cell below/go down"),
    (FOG, "lato", "", "colonna dopo/cella accanto/cella a destra", "next column/next cell"),
    (FOG, "euro", "", "metti in euro/formato valuta", "currency format/make it currency"),
    (PRE, "nuova", "", "nuova diapositiva/aggiungi una diapositiva/crea una diapositiva", "new slide/add a slide"),
    (PRE, "duplica", "", "duplica la diapositiva/copia la diapositiva", "duplicate the slide/copy the slide"),
    (PRE, "dopo", "", "prossima diapositiva/diapositiva successiva/avanti", "next slide/next"),
    (PRE, "prima", "", "diapositiva precedente/indietro", "previous slide/back"),
    (PRE, "proietta", "", "avvia la presentazione/avvia alla presentazione/fai partire la presentazione/proietta", "start the presentation/start the slideshow/present"),
    (PRE, "ferma", "", "ferma la presentazione/chiudi la presentazione/esci dalla presentazione", "stop the presentation/end the slideshow"),
    (COM, "tasti", "ctrl+t", "nuova scheda/apri una nuova scheda/apri una scheda", "new tab/open a new tab"),
    (COM, "tasti", "ctrl+w", "chiudi la scheda/chiudi questa scheda", "close the tab/close this tab"),
    (COM, "tasti", "ctrl+shift+t", "riapri la scheda/riapri la scheda chiusa", "reopen the tab/reopen the closed tab"),
    (COM, "tasti", "ctrl+Tab", "prossima scheda/scheda successiva", "next tab"),
    (COM, "tasti", "ctrl+shift+Tab", "scheda precedente", "previous tab"),
    (COM, "tasti", "ctrl+r", "ricarica la pagina/ricarica/aggiorna la pagina", "reload the page/reload/refresh the page"),
    (COM, "tasti", "alt+Left", "torna indietro/pagina precedente/indietro", "go back/back/previous page"),
    (COM, "tasti", "alt+Right", "vai avanti/pagina successiva/avanti", "go forward/forward/next page"),
    (COM, "tasti", "End", "vai in fondo alla pagina/in fondo alla pagina/vai in fondo", "go to the bottom of the page/go to the bottom"),
    (COM, "tasti", "Home", "vai all'inizio della pagina/torna in cima/vai in cima alla pagina", "go to the top of the page/go to the top"),
    (COM, "video", "pausa", "metti in pausa il video/ferma il video/pausa il video", "pause the video/stop the video"),
    (COM, "video", "vai", "fai partire il video/avvia il video/riproduci il video/riprendi il video", "play the video/start the video/resume the video"),
    (COM, "tasti", "F11", "pagina a tutto schermo", "full screen page"),
    ("", "tasti", "ctrl+c", "copia/copia questo", "copy/copy this"),
    ("", "tasti", "ctrl+v", "incolla/incolla qui", "paste/paste it here"),
    ("", "tasti", "ctrl+x", "taglia", "cut"),
    ("", "tasti", "ctrl+z", "annulla/annulla l'ultima cosa/torna com'era", "undo/undo that"),
    ("", "tasti", "ctrl+shift+z", "ripeti/rifai", "redo"),
    ("", "tasti", "ctrl+s", "salva/salva il file/salva il documento", "save/save the file/save the document"),
    ("", "tasti", "ctrl+a", "seleziona tutto", "select all"),
    ("", "tasti", "ctrl+f", "cerca nella pagina/cerca nel testo", "find in the page/find in the text"),
    ("", "tasti", "Return", "premi invio/vai a capo/a capo", "press enter/new line"),
    ("", "tasti", "Escape", "premi esc", "press escape"),
    ("", "tasti", "Next", "scorri giù/vai in basso/scorri in basso", "scroll down/page down"),
    ("", "tasti", "Prior", "scorri su/vai in alto/scorri in alto", "scroll up/page up"),
    ("", "tasti", "ctrl+plus", "ingrandisci il testo/scritte più grandi", "zoom in/make the text bigger"),
    ("", "tasti", "ctrl+minus", "rimpicciolisci il testo/scritte più piccole", "zoom out/make the text smaller"),
]
DETTI = [((a,) if isinstance(a, str) else a, c, d, suono(parole(f)), f) for a, c, d, it, en in ORDINI for l in (it, en) for f in l.split("/")]

# ordini con un pezzo libero in fondo: le parole con cui cominciano (il resto è di chi parla)
APERTI = [(c, [f.split() for f in t.split("/")]) for c, t in (
    ("nota", "scrivi una nota con scritto/scrivi una nota/scrivimi una nota/prendi una nota/prendi nota/crea una nota con scritto/crea una nota/nuova nota/fai una nota/fammi una nota/aggiungi una nota/segnati di/segnati/segnami/appuntati/appunta/write a note saying/write a note/take a note/make a note/new note/note down"),
    ("cartella", "crea una cartella che si chiama/crea una cartella chiamata/crea una cartella/crea la cartella/crea una nuova cartella/nuova cartella/fai una cartella/fammi una cartella/create a folder called/create a folder named/create a folder/make a folder called/make a folder/new folder"),
    ("sito", "vai sul sito di/vai sul sito/vai su/apri il sito di/apri il sito/apri/go to/open the site/open"),
    ("scrivi", "scrivi/scrivimi/scrivici/digita/write/type"))]
SITI = {"youtube": "youtube.com", "gmail": "mail.google.com", "wikipedia": "wikipedia.org", "github": "github.com", "google": "google.com", "netflix": "netflix.com", "amazon": "amazon.it", "facebook": "facebook.com", "instagram": "instagram.com", "whatsapp": "web.whatsapp.com", "reddit": "reddit.com", "linkedin": "linkedin.com", "spotify": "open.spotify.com", "twitch": "twitch.tv", "chatgpt": "chatgpt.com", "claude": "claude.ai"}


# siti in cui si può cercare direttamente: "cerca gatti su YouTube"
CERCA_IN = {"youtube": ("YouTube", "https://www.youtube.com/results?search_query="), "wikipedia": ("Wikipedia", "https://%s.wikipedia.org/w/index.php?search="), "amazon": ("Amazon", "https://www.amazon.it/s?k="), "maps": ("Google Maps", "https://www.google.com/maps/search/"),
            "mappe": ("Google Maps", "https://www.google.com/maps/search/"), "github": ("GitHub", "https://github.com/search?q="), "reddit": ("Reddit", "https://www.reddit.com/search/?q="), "spotify": ("Spotify", "https://open.spotify.com/search/"), "ebay": ("eBay", "https://www.ebay.it/sch/i.html?_nkw=")}
_SU = r"(?:su|sul|sulle|con|in|nel|dentro|on|with|using|in the|on the)"; _WEB = r"(?:cometa|come ?ta|internet|web|browser|rete|google|online)"
_FAI = r"(?:mi )?(?:fai|fammi|fare|fa|facciamo|avvia|lancia|esegui|do|make|run)(?: mi)? (?:una |a )?(?:nuova |veloce |quick )?(?:ricerca|search)"; _CERCA = r"(?:cerca|cercami|cercare|cerchi|trova|trovami|search for|search|look up|find)"
_DI = r"(?:di|su|sui|sugli|sulle|sulla|sullo|sul|per|riguardo a|riguardo|about|for|on)"


def ricerca(testo, lingua, qui):
    """"fai una ricerca su Cometa di ricette veloci", "cerca gatti su YouTube" → la ricerca, oppure None.  Dentro Cometa ogni "cerca" è sul web"""
    t = " ".join(re.sub(r"[?!.,;:]+(?=\s|$)", "", testo).split()); l = _liscio(t)
    if len(l) != len(t): return None
    W = lambda a, b: {"fai": "web", "con": t[a:b].strip(), "n": None, "frase": "", "conferma": False, "libero": True}
    siti = "|".join(CERCA_IN)
    for m in (re.fullmatch(rf"(?:{_FAI}|{_CERCA}) {_SU} ({siti}) (?:{_DI} )?(.+)", l), re.fullmatch(rf"(?:{_FAI} {_DI}|{_CERCA}) (.+?) {_SU} ({siti})", l)):
        if not m: continue
        a, b = (2, 1) if m.re.pattern.endswith("(.+)") else (1, 2); nome, u = CERCA_IN[m[b]]; x = t[m.start(a):m.end(a)]
        return {"fai": "sito", "con": (u % ("it" if lingua == "it" else "en") if "%s" in u else u) + quote(x, safe=""), "frase": f"{nome}: {x}", "n": None, "libero": True, "conferma": False}
    m = re.fullmatch(rf"{_FAI} {_SU} {_WEB}|{_CERCA} {_SU} {_WEB}", l)
    if m: return {"fai": "app", "con": "cometa.desktop", "app": COM, "n": None, "frase": "Cometa", "conferma": False, "vuota": True}      # non ha detto che cosa: gli si apre la ricerca
    m = re.fullmatch(rf"(?:{_FAI}|{_CERCA}) {_SU} {_WEB} (?:{_DI} )?(.+)", l) or re.fullmatch(rf"(?:{_FAI} {_DI}|{_CERCA}) (.+?) {_SU} {_WEB}", l)
    if not m: m = re.fullmatch(rf"{_FAI} {_DI} (.+)", l)
    if not m and qui == COM: m = re.fullmatch(rf"{_CERCA} (?!nella pagina|nel testo|in the page|in the text)(?:un |una |il |la |lo |the |a )?(.+)", l)
    return W(m.start(1), m.end(1)) if m else None


POSTO = {"primo": 1, "prima": 1, "first": 1, "secondo": 2, "seconda": 2, "second": 2, "terzo": 3, "terza": 3, "third": 3, "quarto": 4, "quarta": 4, "fourth": 4, "quinto": 5, "quinta": 5, "fifth": 5, "sesto": 6, "sixth": 6, "settimo": 7, "seventh": 7, "ottavo": 8, "eighth": 8, "nono": 9, "ninth": 9, "decimo": 10, "tenth": 10}


def nella_pagina(testo):
    """dentro Cometa: "apri il primo risultato" → ("risultato", "1"), "clicca su Accedi" → ("clicca", "Accedi")"""
    t = " ".join(re.sub(r"[?!.,;:]+(?=\s|$)", "", testo).split()); l = _liscio(t)
    if len(l) != len(t): return None
    v = r"(?:apri|clicca|clicca su|cliccami|premi|vai al|vai su|fai partire|metti|open|click|click on|play|go to)"
    m = re.fullmatch(rf"{v}(?: il| la| l'| sul| sulla| the)? ({'|'.join(POSTO)})(?: dei| delle)? ?(?:risultat[oi]|link|video|sito|pagina|notizia|result|site|page|articolo|article)", l)
    if m: return "risultato", str(POSTO[m[1]])
    m = re.fullmatch(r"(?:cerca|trova|find|search)(?: for)? (?:nella pagina|nel testo|in the page|in this page) (.+)|(?:cerca|trova|find|search)(?: for)? (.+) (?:nella pagina|nel testo|in the page|in this page)", l)
    if m: g = 1 if m[1] else 2; return "trova", t[m.start(g):m.end(g)]
    m = re.fullmatch(r"(?:clicca|cliccare|clicchi|schiaccia|premi|click|press)(?: su| sul| sulla| sullo| sull| on)?(?: the| il| la| lo)?(?: pulsante| tasto| bottone| link| scritta| button)? (.+)|apri il link (.+)|open the link (.+)", l)
    if m: g = next(i for i in (1, 2, 3) if m[i]); return "clicca", t[m.start(g):m.end(g)]


def _inizio(p, frasi):
    """quante parole di p sono l'inizio di una delle frasi (la più lunga che va bene)"""
    m = 0
    for f in frasi:
        k = len(f)
        if k <= m or k > len(p): continue
        a, b = [_liscio(x).strip(".,;:!?'’\"") for x in p[:k]], [_liscio(x) for x in f]
        if all(simile(suono(["#" + x]), suono(["#" + y])) >= (.99 if len(y) < 4 else .8) for x, y in zip(a, b)): m = k
    return m


def _pulito(p): return " ".join(p).strip(" ,;:")


def _cella(t):
    """"B 3", "b3", "bi tre" non serve: il riconoscimento scrive la lettera"""
    m = re.fullmatch(r"([a-z]{1,2}) ?(\d{1,5})", " ".join(parole(t))); return (m[1] + m[2]).upper() if m else ""


def uno(testo, app, lingua, qui, prima=None, stretto=False):
    """un ordine solo.  qui: l'app davanti;  prima: il passo di prima nella stessa frase"""
    testo = testo.strip(" ,;"); p = testo.split(); w = parole(testo)
    if not w: return None
    O = lambda a, c, d="", libero=False, frase="": {"fai": "ordine", "app": a, "con": c, "dati": d, "frase": frase or testo.strip(" .!?"), "libero": libero, "conferma": False}
    prima_app = prima.get("app") if prima else ""
    t = T.capisci(testo, lingua, qui == TERM or prima_app == TERM, F, _inizio)
    if t and not (t["libero"] and any(simile(suono(w[1:]), suono(parole(n))) >= .84 for x in app for n in x[:-1])): return t        # "lancia Cometa" è l'app, anche dal terminale
    r = ricerca(testo, lingua, qui)
    if r: return r
    if qui == COM and (r := nella_pagina(testo)): return O(COM, *r, libero=r[0] != "risultato")
    e = conto(testo, lingua)
    if e and (qui == CALC or e[0] != "…"): return O(CALC, "conto", e)
    j = " ".join(w)
    if qui == FOG:
        m = re.fullmatch(r"(?:vai (?:alla|nella|in)|seleziona(?: la)?|go to|select)(?: cella| cell)? ([a-z]{1,2} \d{1,5})", j)
        if m: return O(FOG, "cella", _cella(m[1]))
        m = re.fullmatch(r"(?:scrivi|metti|write|type|put) (.+?) (?:nella cella|nella|in cella|in cell|in|into) ([a-z]{1,2} \d{1,5})", j)
        if m:
            t = re.sub(r"\s+(?:nella cella|nella|in cella|in cell|in|into)\s+\S+(?:\s+\S+)?$", "", " ".join(p[1:]).rstrip(" .!?"), flags=re.I); n = _numero(parole(t), 0, lingua == "it") if re.fullmatch(r"[\w,.' ]+", t) else None
            return O(FOG, "metti", _cella(m[2]) + "\t" + (n[0] if n and n[1] == len(parole(t)) else t))
    if qui == SCR:
        m = re.fullmatch(r"(?:[a-z]+ ){0,3}(?:tabella|table)(?: con| da| di| with)? (\d{1,2})(?: righe| rows)?(?: per| e| x| by| and) (\d{1,2})(?: colonne| columns)?", j)
        if m and 0 < int(m[1]) <= 50 and 0 < int(m[2]) <= 20: return O(SCR, "tabella", f"{m[2]} {m[1]}")
    for c, frasi in APERTI:
        k = _inizio(p, frasi)
        if not k: continue
        r = _pulito(p[k:])
        if c in ("nota", "scrivi") and r.endswith(".") and not r.endswith("..") and not re.search(r"[.!?]\s", r): r = r[:-1]       # il punto in fondo lo mette il riconoscimento
        if c == "nota": return O(NOTE, "nota", r, bool(r))
        if c == "cartella": return O(FILE, "cartella", r.rstrip(".!?")[:80], bool(r))
        if c == "sito":
            s = r.lower().rstrip(".!?").replace(" punto ", ".").replace(" dot ", "."); s = re.sub(r"^(?:https?://)?", "", s)
            s = SITI.get(s.replace(" ", ""), s if re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,10}(?:/\S*)?", s) else "")
            nome = suono(parole(r))
            if s and not any(simile(nome, suono(parole(n))) >= .9 for x in app for n in x[:-1]): return {"fai": "sito", "con": "https://" + s, "frase": testo.rstrip(".!?"), "libero": False, "conferma": False}
            continue
        if c == "scrivi" and r:
            if prima and prima.get("app") == NOTE and prima["fai"] == "app": return O(NOTE, "nota", r, True)
            return {"fai": "scrivi", "con": r, "app": qui, "frase": r, "libero": True, "conferma": False}
    if prima and prima["fai"] == "app":                           # "apri Scrivi e Fogli"
        s = suono(w); x = next((x for x in app if any(simile(s, suono(parole(n))) >= .92 for n in x[:-1])), None)
        if x: return {"fai": "app", "con": x[-1], "n": None, "frase": x[0], "conferma": False, "app": os.path.basename(x[-1])[:-8]}
    mie = [(("ordine", a[0] if a[0] else "", c, d), f, frase) for a, c, d, f, frase in DETTI if qui in a or a == ("",)]
    mie.sort(key=lambda x: x[0][1] == "")                         # a pari merito vince quello dell'app
    c = F.capisci(testo, app, lingua, mie, .9 if stretto else 0)
    if c and c["fai"] == "ordine":
        _, a, cosa, dati = c["con"]
        return {"fai": "tasti", "con": dati, "frase": c["frase"], "conferma": False} if cosa == "tasti" else O(qui if a else "", cosa, dati, frase=c["frase"])
    if c:
        if c["fai"] == "app": c["app"] = os.path.basename(c["con"])[:-8]
        c["libero"] = c["fai"] in ("cerca", "web")
        if c["fai"] == "cerca" and qui == FILE: return O(FILE, "cerca", c["con"], True)
        return c
    if qui == CALC and (e := conto(testo, lingua, True)): return O(CALC, "conto", e)        # se non è nient'altro, e c'è un conto dentro
    k = _inizio(p, [["apri", "la", "cartella"], ["apri", "il", "file"], ["apri"], ["open", "the", "folder"], ["open"]]) if qui == FILE else 0
    return O(FILE, "apri", _pulito(p[k:]).rstrip(".!?")) if k and p[k:] and not TAGLI.search(" ".join(p[k:])) else None      # un nome solo: con una "e" in mezzo sono due ordini


# dove si può spezzare: 3 = "e poi" (anche dopo un testo libero), 2 = "e" o virgola, 1 = davanti a un verbo
FORTE = r"(?:[,.;]\s*)?\b(?:e poi|e dopo|poi|dopodich[eé]|and then|then|and after that)\b"
VERBI = r"(?:lancia|esegui|clicca|run|fammi|fai|calcola|quanto fa|scrivi|apri|chiudi|metti|crea|cerca|alza|abbassa|incolla|open|close|write|type|calculate|what is|search|paste)\b"
TAGLI = re.compile(rf"\s*{FORTE}[,]?\s+|\s*[,;.]\s+(?:(?:e|and)\s+)?|\s+(?:e|è|ed|and)\s+|\s+(?={VERBI})|\s+(?=(?:[a-z]+\s)?[a-z]{{0,6}}\d)", re.I)


def dopo(c, qui):
    """l'app che sta davanti dopo aver fatto c"""
    return c.get("app") or qui if c["fai"] in ("app", "ordine", "comando") else COM if c["fai"] in ("web", "sito") else FILE if c["fai"] == "cartella" else "orbita-impostazioni" if c["fai"] == "impostazioni" else "" if c["fai"] == "finestra" and c["con"] == "chiudi" else qui


def piano(testo, app=(), lingua="it", qui=""):
    testo = re.sub(r"\bin ?coll?a\b(?!\s+\w)", "incolla", testo, flags=re.I)
    testo = re.sub(r"\b(apri|aprimi|avvia|chiudi|open|close)\s*,\s*", r"\1 ", " ".join(testo.split()).strip(), flags=re.I)       # "Apri, Scrivi": la virgola è del riconoscimento
    testo = re.sub(r"\bcome\s?ta[i]?\b", "Cometa", testo, flags=re.I)
    if re.fullmatch("|".join(T.TERMINALI), qui.lower()): qui = TERM
    t = [(0, 0, 3)]
    for m in TAGLI.finditer(testo):
        if m.start() == 0 or m.end() >= len(testo): continue
        g = m.group(); t.append((m.start(), m.end(), 3 if re.search(FORTE, g, re.I) else 2 if g.strip() else 1))
    t.append((len(testo), len(testo), 3)); n = len(t) - 1
    if n > 14: t = [x for x in t if x[2] == 3]; n = len(t) - 1
    pezzo = lambda i, j: testo[t[i][1]:t[j][0]]; gia = {}

    def va(i, qui, prima):
        if i == n: return []
        k = (i, qui, prima and prima["fai"], prima and prima.get("app"))
        if k not in gia: gia[k] = _va(i, qui, prima)
        return gia[k]

    def _va(i, qui, prima):
        c = uno(pezzo(i, n), app, lingua, qui, prima, stretto=n > 1)
        if c and not c.get("libero"): return [c]
        if c:                                                     # testo libero: prende tutto, a meno che dopo un "poi" ci sia un altro ordine chiaro
            for j in range(i + 1, n):
                if t[j][2] < (2 if c["fai"] in ("cerca", "web") or c.get("con") == "cartella" else 3): continue
                a = uno(pezzo(i, j), app, lingua, qui, prima); r = a and va(j, dopo(a, qui), a)
                if r: return [a] + r
            return [c]
        for j in range(n - 1, i, -1):
            a = uno(pezzo(i, j), app, lingua, qui, prima, stretto=True)
            if not a or (a.get("libero") and t[j][2] < 2): continue
            r = va(j, dopo(a, qui), a)
            if r: return [a] + r
        return None
    r = va(0, qui, None) or []
    if len(r) == 1 and n > 1: r = [uno(testo, app, lingua, qui)] if uno(testo, app, lingua, qui) else r
    return r if len(r) <= 8 else []
