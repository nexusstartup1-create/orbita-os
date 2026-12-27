"""Quello che Astro va a leggere su internet, sempre e solo perché glielo si è chiesto: Wikipedia, Wikimedia Commons, OpenStreetMap e i siti trovati.
La ricerca sul web non la fa lui: la fa Cometa, davanti a chi usa il computer, e qui arrivano i risultati.  Non serve nessuna chiave e non parte niente di chi usa il computer: solo le parole cercate.
Quello che torna è testo da citare, mai ordini da eseguire: chi lo usa non deve poterci fare nient'altro che leggerlo."""
import hashlib, html, html.parser, http.client, ipaddress, json, os, re, socket, time, urllib.error, urllib.parse, urllib.request, zlib

CHI = "AstroAssistente/1.0 (assistente da scrivania; una richiesta per volta)"; MASSIMO = 6_000_000
Q = lambda **k: urllib.parse.urlencode(k)


class Niente(Exception): """la rete non c'è, o il sito non risponde"""


# ── prendere una pagina ──
def _pubblico(url):
    """solo siti veri: mai il router, questo computer o altre cose di casa, neanche se ci manda lì un rimando"""
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username: raise Niente(url)
    try: v = socket.getaddrinfo(u.hostname, u.port or (443 if u.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except (OSError, UnicodeError): raise Niente(url)
    if not v or any(not ipaddress.ip_address(x[4][0].split("%")[0]).is_global for x in v): raise Niente(url)


class _Rimandi(urllib.request.HTTPRedirectHandler):
    def redirect_request(s, r, f, c, m, h, nuovo): _pubblico(nuovo); return super().redirect_request(r, f, c, m, h, nuovo)


_apri = urllib.request.build_opener(_Rimandi)


_ultima = {}


def prendi(url, attesa=15, massimo=MASSIMO, dati=None):
    """(byte, tipo, indirizzo finale).  Con calma: mai due richieste attaccate allo stesso sito, e se dice "troppe" si aspetta quanto chiede lui"""
    for giro in range(3):
        c = urllib.parse.urlsplit(url).netloc; m = _ultima.get(c, 0) + .35 - time.monotonic(); m > 0 and time.sleep(m); _ultima[c] = time.monotonic()
        try: return _prendi(url, attesa, massimo, dati)
        except Niente as x:
            if giro == 2 or getattr(x, "ancora", -1) < 0: raise
            time.sleep(min(20, max(2, x.ancora)) + giro * 3)


def _prendi(url, attesa, massimo, dati):
    try:
        p = urllib.parse.urlsplit(url); url = urllib.parse.urlunsplit((p.scheme, p.netloc.encode("idna").decode() if not p.netloc.isascii() else p.netloc, urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=~-._"), urllib.parse.quote(p.query, safe="=&%/:@!$'()*+,;?~-._"), ""))
        _pubblico(url)
        with _apri.open(urllib.request.Request(url, dati, {"User-Agent": CHI, "Accept-Language": "it,en;q=0.7", "Accept-Encoding": "gzip"}), timeout=attesa) as r:
            b = b""; fine = time.monotonic() + 2.5 * attesa
            while len(b) <= massimo and (k := r.read1(65536)):                  # una rete che gocciola non tiene fermo il lavoro per sempre
                b += k
                if time.monotonic() > fine: raise Niente(url + ": troppo lento")
            if r.headers.get("Content-Encoding") == "gzip": b = zlib.decompressobj(31).decompress(b, massimo + 1)      # un decimo del peso, e mai più del massimo
            if len(b) > massimo: raise Niente(url)
            return b, r.headers.get_content_type(), r.geturl()
    except urllib.error.HTTPError as x:
        e = Niente(f"{url}: {x.code}"); q = x.headers.get("Retry-After") or "5"
        if x.code in (429, 503): e.ancora = int(q) if q.isdigit() else 5
        raise e
    except (OSError, ValueError, zlib.error, http.client.HTTPException) as x: raise Niente(f"{url}: {x}")


# quello che si è letto da Wikipedia si tiene due giorni: rifare un lavoro non la disturba di nuovo, e va molto più in fretta
def _cassetto(): return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "orbita/astro")


def _tieni(u, fai):
    p = os.path.join(_cassetto(), hashlib.sha256(u.encode()).hexdigest()[:32])
    try:
        if time.time() - os.path.getmtime(p) < 172800: return open(p, encoding="utf-8").read()
    except (OSError, ValueError): pass
    t = fai()
    try:
        os.makedirs(_cassetto(), 0o700, exist_ok=True); open(p + ".n", "w", encoding="utf-8").write(t); os.replace(p + ".n", p)
        v = sorted((x.path for x in os.scandir(_cassetto())), key=os.path.getmtime); [os.unlink(x) for x in v[:-80]]
    except (OSError, ValueError): pass
    return t


def _json(u): return json.loads(_tieni(u, lambda: json.dumps(_json2(u))))


def _json2(u):
    for giro in range(3):
        try: v = json.loads(prendi(u)[0])
        except ValueError: raise Niente(u)
        if not (isinstance(v, dict) and "error" in v): return v
        if v["error"].get("code") not in ("ratelimited", "maxlag", "cirrussearch-too-busy-error") or giro == 2: raise Niente(f"{u}: {v['error'].get('code')}")
        time.sleep(4)


def testo_pagina(url):
    b, tipo, dove = prendi(url)
    if tipo not in ("text/html", "application/xhtml+xml"): raise Niente(url)
    m = re.search(rb'charset=["\']?([\w-]+)', b[:4000]); c = m[1].decode() if m else "utf-8"
    try: return b.decode(c, "replace"), dove
    except LookupError: return b.decode("utf-8", "replace"), dove


# ── leggere l'HTML ──
SALTA = {"script", "style", "noscript", "svg", "nav", "form", "button", "iframe", "template", "select", "table"}; VUOTI = {"br", "img", "hr", "input", "meta", "link", "source", "wbr", "area", "col", "embed", "track", "base"}
BLOCCHI = {"p", "li", "h1", "h2", "h3", "h4", "h5", "td", "dd", "dt", "blockquote", "figcaption", "div", "section", "article", "address", "tr", "header", "footer", "main", "span"}
VIA = re.compile(r"\b(?:mw-editsection|reference|noprint|navbox|toc|hatnote|nota-disambigua|metadata|mw-empty-elt|IPA|sortkey|mw-cite-backlink|reflist|ambox|avviso|cookie)\b", re.I)


SU, GIU = str.maketrans("0123456789+-−", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻"), str.maketrans("0123456789+-−", "₀₁₂₃₄₅₆₇₈₉₊₋₋")      # 10⁹ non è 109


class Lettore(html.parser.HTMLParser):
    """la pagina a pezzi, nell'ordine in cui si legge: [(che, testo)] con che = h2 h3 p li figura; e poi collegamenti, dati per i motori di ricerca, titolo e descrizione"""
    def __init__(s, wiki=False):
        super().__init__(convert_charrefs=True); s.wiki = wiki; s.pezzi = []; s.pila = []; s.muto = 0; s.t = ""; s.che = "p"; s.link = []; s.ld = []; s.titolo = s.descrizione = ""; s.fig = None; s._in = ""; s.colore = ""; s.nome = ""; s.rimando = 0

    def _chiudi(s):
        t = " ".join(s.t.split()); s.t = ""
        if t and not s.muto: s.pezzi.append((s.che, t))

    def handle_starttag(s, tag, attr):
        a = dict(attr); 
        if tag == "meta":
            n = (a.get("name") or a.get("property") or "").lower(); c = a.get("content") or ""
            if n in ("description", "og:description") and not s.descrizione: s.descrizione = " ".join(c.split())
            if n == "theme-color": s.colore = c
            if n == "og:site_name": s.nome = c
        if tag == "br": s.t += " "
        if tag == "a" and a.get("href"): s.link.append([a["href"], ""])
        if tag == "img" and s.fig is not None and not s.fig[0]: s.fig[0] = (int(a.get("data-file-width") or 0), int(a.get("data-file-height") or 0))
        if tag in VUOTI: return
        muto = tag in SALTA or bool(VIA.search(" ".join((a.get("class") or "", a.get("id") or "")))) or "display:none" in (a.get("style") or "").replace(" ", "") or (s.wiki and tag == "sup" and "reference" in (a.get("class") or ""))
        s._in = "ld" if tag == "script" and a.get("type") == "application/ld+json" else tag if tag == "title" else s._in
        if s._in == "ld" and tag == "script": s.ld.append("")
        if tag in BLOCCHI and tag != "span": s._chiudi(); s.che = tag if tag in ("h1", "h2", "h3", "h4", "li", "figcaption") else "p"
        if s.wiki and tag == "figure" and not s.muto: s.fig = [None, "", ""]
        if s.fig is not None and tag == "a" and not s.fig[1]:
            m = re.search(r"/(?:File|Immagine|Image):([^?#]+)$", urllib.parse.unquote(a.get("href") or ""))
            if m: s.fig[1] = m[1].replace("_", " ")
        if s.wiki and re.search(r"\b(?:hatnote|vedi-anche)\b", a.get("class") or ""): s.rimando = len(s.pila) + 1
        if s.rimando and tag == "a" and (m := re.match(r"(?:https?://\w+\.wikipedia\.org)?/wiki/([^:?#]+)$", a.get("href") or "")): s.pezzi.append(("dettaglio", urllib.parse.unquote(m[1]).replace("_", " ")))
        s.pila.append((tag, muto)); s.muto += muto

    def handle_endtag(s, tag):
        if tag in VUOTI or not any(t == tag for t, _ in s.pila): return
        if tag in BLOCCHI and tag != "span":
            if tag == "figcaption" and s.fig is not None: s.fig[2] = " ".join(s.t.split()); s.t = ""
            s._chiudi(); s.che = "p"
        while s.pila:
            t, m = s.pila.pop(); s.muto -= m
            if len(s.pila) < s.rimando: s.rimando = 0
            if t == tag: break
        if tag in ("script", "title"): s._in = ""
        if tag == "figure" and s.fig is not None:
            if s.fig[1] and s.fig[0]: s.pezzi.append(("figura", s.fig))
            s.fig = None

    def handle_data(s, d):
        if s._in == "ld": s.ld[-1] += d; return
        if s._in == "title": s.titolo += d; return
        if s.muto: return
        if s.pila and s.pila[-1][0] in ("sup", "sub") and re.fullmatch(r"[\d+−-]{1,4}", d.strip()): d = d.strip().translate(SU if s.pila[-1][0] == "sup" else GIU)
        s.t += d
        if s.link and any(t == "a" for t, _ in s.pila): s.link[-1][1] += d


def leggi(t, wiki=False):
    l = Lettore(wiki)
    try: l.feed(t); l.close()
    except (AssertionError, ValueError): pass
    l._chiudi(); return l


# ── Wikipedia ──
FUORI = re.compile(r"^(?:note|bibliografia|voci correlate|altri progetti|collegamenti esterni|galleria.*|discendenza|ascendenza|onorificenze.*|annotazioni|filmografia|discografia|notes|references|see also|external links|further reading|bibliography|sources|gallery|citations|works cited|explanatory notes)$", re.I)


def _tronco(w):
    """vulcani e vulcano, buchi e buco, holes e hole: la stessa parola"""
    w = w[:-1] if len(w) > 3 and w.endswith("s") else w; return re.sub(r"([cg])h$", r"\1", w[:-1] if len(w) > 3 and w[-1] in "aeiouàèéìòù" else w)[:5]


def _radici(t): return {_tronco(w) for w in re.findall(r"[^\W\d_]{3,}", t.lower()) if w not in ("del", "della", "dello", "delle", "degli", "dei", "gli", "una", "uno", "che", "con", "per", "nel", "nella", "sul", "sulla", "the", "and", "for", "storia", "vita", "history", "life")}


def _intera(titolo, lingua):
    """la pagina come la vede chiunque: sta già pronta nei server vicini, e in una volta sola dà testo, tabelle, foto e collegamenti"""
    u = f"https://{lingua}.wikipedia.org/wiki/" + urllib.parse.quote(titolo.replace(" ", "_"), safe=""); return _tieni(u, lambda: testo_pagina(u)[0])


def cerca_voci(tema, lingua="it", quante=6):
    casa = f"https://{lingua}.wikipedia.org/w/api.php?"
    try: return _json(casa + Q(action="query", list="search", srsearch=tema, srlimit=quante, srprop="snippet|redirecttitle", format="json", formatversion=2)).get("query", {}).get("search", [])
    except Niente:                                                          # la ricerca è occupata: si prova con i titoli
        v = _json(casa + Q(action="opensearch", search=re.sub(r"^(?:il|lo|la|i|gli|le|l'|the) ?", "", tema, flags=re.I), limit=quante, format="json"))
        return [{"title": t, "snippet": ""} for t in v[1]] if isinstance(v, list) and len(v) > 1 else []


def voce(titolo, lingua="it"):
    """{titolo, url, lingua, intro, sezioni: [{titolo, testo, figure, dettaglio}], figura, inglese, categoria, scheda, tabelle}; None se rimanda ad altre pagine"""
    h = _intera(titolo, lingua); i = h.find('id="mw-content-text"'); i = h.rfind("<", 0, i) if i > 0 else 0; f = min((k for k in (h.find('class="printfooter"', i), h.find('id="catlinks"', i)) if k > 0), default=len(h)); c = h[i:h.rfind("<", 0, f) if f < len(h) else f]
    if re.search(r'id="disambig|class="[^"]*\b(?:disambigua|dmbox|disambigbox)\b|title="(?:Aiuto:Disambiguazione|Help:Disambiguation)"', c) and not re.search(r"<h2", c[:c.find("disambig") + 1] or "x") and len(leggi(c, True).pezzi) < 400 and not re.search(r"nota-disambigua", c[:6000]): return None
    m = re.search(r'<h1[^>]*id="firstHeading"[^>]*>(.*?)</h1>', h, re.S); nome = _nudo(m[1]) if m else titolo
    v = {"titolo": nome, "lingua": lingua, "url": f"https://{lingua}.wikipedia.org/wiki/" + urllib.parse.quote(nome.replace(" ", "_")), "sezioni": [{"titolo": "", "testo": [], "figure": [], "dettaglio": []}]}; buona = True
    pz = leggi(c, True).pezzi; peso = {}; k = -1                 # un capitolo lunghissimo ("Biografia") si divide nei suoi paragrafi
    for che, t in pz:
        if che == "h2": k += 1
        elif che in ("p", "li"): peso[k] = peso.get(k, 0) + len(t)
    k = -1; nuova = lambda t: v["sezioni"].append({"titolo": t, "testo": [], "figure": [], "dettaglio": []})
    for che, t in pz:
        k += che == "h2"
        if che == "h3" and k >= 0 and peso.get(k, 0) > 9000: buona and nuova(t); continue
        if che == "h2": buona = not FUORI.match(t); buona and nuova(t)
        elif not buona or che in ("h1",): continue
        elif che == "figura": v["sezioni"][-1]["figure"].append({"file": t[1], "largo": t[0][0], "alto": t[0][1], "dice": re.sub(r"\[[\w\s]{1,18}\]", "", t[2])})
        elif che == "dettaglio": k >= 0 and t not in v["sezioni"][-1]["dettaglio"] and "disambigua" not in t and "disambiguation" not in t and v["sezioni"][-1]["dettaglio"].append(t)
        elif che in ("p", "li") and len(t) > 40: v["sezioni"][-1]["testo"].append(re.sub(r"\s+([,.;:])", r"\1", re.sub(r"\[[\w\s]{1,18}\]", "", t)))
    v["intro"] = v["sezioni"].pop(0); v["sezioni"] = [x for x in v["sezioni"] if sum(map(len, x["testo"])) > 300]
    m = re.search(r'<meta property="og:image" content="([^"]+)"', h); m = m and re.search(r"/commons/(?:thumb/)?\w/\w\w/([^/?\"]+)", m[1]); v["figura"] = urllib.parse.unquote(m[1]).replace("_", " ") if m else ""
    m = re.search(r'href="https://en\.wikipedia\.org/wiki/([^"#?]+)"[^>]*hreflang="en"', h) or re.search(r'interwiki-en[^>]*><a[^>]*href="https://en\.wikipedia\.org/wiki/([^"#?]+)"', h); v["inglese"] = urllib.parse.unquote(m[1]).replace("_", " ") if m else ""
    m = re.search(r'commons\.wikimedia\.org/wiki/Category:([^"?#]+)', c); v["categoria"] = html.unescape(urllib.parse.unquote(m[1])).replace("_", " ") if m else ""
    t = tabelle(c); v["scheda"] = _scheda_voce(t); v["tabelle"] = [x for x in t if not x["scheda"]]
    return v


_CODA = re.compile(r"\s+(?:a|al|allo|alla|ai|in|nel|nello|nella|nei|negli|nelle|sul|sulla|su|per|tra|fra|of|in the|in|at|for)\s+(?:\w+['’]?\s*){1,4}$", re.I)


def omonimi(titolo, lingua="it"):
    """[(titolo, riga che lo spiega)] da una pagina che elenca i significati di una parola"""
    h = _intera(titolo, lingua); i = h.find('id="mw-content-text"'); c = h[i:h.find('class="printfooter"', i)]; v = {}
    for r in re.findall(r"<li\b[^>]*>(.*?)(?=<li\b|</li>)", c, re.S):
        m = re.search(r'<a\b[^>]*?href="(?:https://\w+\.wikipedia\.org)?/wiki/([^":#?]+)"', r)
        if m: v.setdefault(urllib.parse.unquote(html.unescape(m[1])).replace("_", " "), _nudo(r)[:90])
    return list(v.items())[:14]


def wikipedia(tema, lingua="it", quale=None):
    """la voce che parla di quello: conta il titolo, non che le parole ci siano sparse dentro ("il bullismo a scuola" non è un film che ne parla); None se non c'è"""
    tema = re.sub(r"^(?:come (?:funziona(?:no)?|è fatt[oa]|si fa)|(?:che )?cos(?:a sono|a è|'è|’è)|chi (?:è|era|sono|erano)|perché|quando|how (?:does|do)|what (?:is|are)|who (?:is|was)|why|(?:l.|the )?(?:importanza|import|ruolo|benefici|vantaggi|problema|importance|role|benefits|problem)(?=\s+(?:di|del|dell|of)))\s+", "", tema, flags=re.I); tema = re.sub(r"^(?:dell['’]|(?:di|del|dello|della|dei|degli|delle|of(?: the)?)\s+)", "", tema, flags=re.I)
    vuole = _radici(tema); nudo = lambda t: re.sub(r"^(?:il|lo|la|i|gli|le|the|un|una|uno) |^(?:l|un)['’]", "", t.lower()).strip()
    def quanto(x):
        if not vuole: return 1
        a = len(vuole & _radici(x["title"])) / len(vuole); b = len(vuole & _radici(x.get("redirecttitle", ""))) / len(vuole); return max(a, b)
    def giro(t, minimo):
        r = [dict(x, k=quanto(x)) for x in cerca_voci(t, lingua)]; p = _radici(t)
        r = [x for x in r if x["k"] >= minimo or nudo(t) == x["title"].lower()]
        # a parità, il titolo che non aggiunge altro: "Bullismo" prima di "Bullismo (film)"
        for x in sorted(r, key=lambda x: (nudo(t) != x["title"].lower(), -x["k"], "(" in x["title"], len(_radici(x["title"]) - p))):
            v = voce(x["title"], lingua)
            if v and sum(map(len, v["intro"]["testo"])) > 120: v["quanto"] = x["k"]; return v
    n = re.sub(r"^(?:il|lo|la|i|gli|le|the|un|una|uno) |^(?:l|un)['’]", "", tema.strip(), flags=re.I)
    try:
        v = voce(n[:1].upper() + n[1:], lingua) if n else None
        if not v and n and (o := omonimi(n[:1].upper() + n[1:], lingua)): v = voce(o[quale(o) if quale else 0][0], lingua)                       # prima la pagina che si chiama proprio così ("gatti" porta a "Felis catus"), se non elenca omonimi
    except Niente: v = None
    if v and sum(map(len, v["intro"]["testo"])) > 120: v["quanto"] = 1; return v
    v = giro(tema, .6)
    if not v and _CODA.search(tema): v = giro(_CODA.sub("", tema), .34)
    return v or giro(tema, .5)


# ── tabelle ──
class _Tabelle(html.parser.HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.v = []; s.t = None; s.prof = 0; s.cella = None; s.muto = []; s.sez = ""; s._h = None; s._cap = None
    def handle_starttag(s, tag, attr):
        a = dict(attr); k = a.get("class") or ""
        if tag in VUOTI:
            if tag == "br" and s.cella is not None: s.cella[0] += " "
            return
        if s.muto: s.muto.append(tag); return
        if tag in ("style", "script") or tag == "sup" and "reference" in k or "display:none" in (a.get("style") or "").replace(" ", "") or re.search(r"\b(?:mw-editsection|sortkey|noprint|navbox)\b", k): s.muto.append(tag); return
        if tag == "h2": s._h = ""
        if tag == "table":
            s.prof += 1
            if s.prof == 1: s.t = {"titolo": "", "sezione": s.sez, "righe": [], "classe": k, "scheda": bool(re.search(r"\b(?:infobox|sinottico)\b", k))}
        elif s.prof == 1:
            if tag == "caption": s._cap = ""
            elif tag == "tr": s.t["righe"].append([])
            elif tag in ("td", "th") and s.t["righe"]:
                n = lambda x: min(30, int(x)) if (x or "").isdigit() and int(x) else 1
                s.cella = ["", tag == "th", n(a.get("colspan")), n(a.get("rowspan"))]; s.t["righe"][-1].append(s.cella)
    def handle_endtag(s, tag):
        if s.muto:
            if tag in s.muto:
                while s.muto and s.muto.pop() != tag: pass
            return
        if tag == "h2" and s._h is not None: s.sez = " ".join(s._h.split()); s._h = None
        if tag == "caption" and s._cap is not None and s.t: s.t["titolo"] = " ".join(s._cap.split()); s._cap = None
        if tag in ("td", "th") and s.prof == 1: s.cella = None
        if tag == "table" and s.prof:
            s.prof -= 1
            if not s.prof: s.cella = None; s.t["righe"] = _stendi(s.t["righe"]); s.t["righe"] and s.v.append(s.t); s.t = None
    def handle_data(s, d):
        if s.muto: return
        if s._h is not None: s._h += d
        if s._cap is not None: s._cap += d
        elif s.cella is not None: s.cella[0] += d


def _stendi(r):
    """le celle unite si ripetono in ogni riga e colonna che coprono: [(testo, è un'intestazione)]"""
    v = []; giu = {}
    for riga in r[:400]:
        f = []; c = 0; it = iter(riga); x = next(it, None)
        while x is not None or c in giu:
            if c in giu:
                t, n = giu[c]; f.append(t); giu.pop(c); n > 1 and giu.__setitem__(c, (t, n - 1)); c += 1; continue
            t = (re.sub(r"\[[\w\s]{1,18}\]", "", " ".join(x[0].split())).strip(), x[1])
            for _ in range(x[2]):
                f.append(t)
                if x[3] > 1: giu[c] = (t, x[3] - 1)
                c += 1
            x = next(it, None)
            if c > 40: break
        if f: v.append(f)
    return v


def tabelle(h):
    p = _Tabelle()
    try: p.feed(h); p.close()
    except (AssertionError, ValueError): pass
    return p.v


def _scheda_voce(t):
    """la scheda in alto a destra: [(che cosa, valore)], solo le righe che si leggono da sole"""
    v = []
    for x in t:
        if not x["scheda"]: continue
        for r in x["righe"]:
            r = [k for i, k in enumerate(r) if i == 0 or k is not r[i - 1]]
            if len(r) != 2 or not r[0][0] or not r[1][0]: continue
            a, b = r[0][0].strip(" :•·"), r[1][0]
            if 2 < len(a) < 34 and 1 <= len(b) < 90 and not re.search(r"https?:|www\.|firma|sito|website|coordinate|mappa|codice|cod\.|fuso|prefisso|targa|signature|ISO |ISIN|modifica", a + " " + b, re.I) and a not in [k for k, _ in v]: v.append((a, re.sub(r"\s*\([^()]*(?:età|age)[^()]*\)", "", b)))
        break
    return v[:14]


def numero(t, lingua="it"):
    """"1.234,5 km²" → 1234.5; None se la cella non è un numero e basta"""
    t = re.sub(r"\([^()]*\)", "", t).replace("−", "-").replace("\u00a0", " ").replace("\u202f", " ").strip()
    m = re.fullmatch(r"(?:[€$£~≈+▲▼↑↓]|circa|ca\.|US\$)*\s*(-?\d[\d.,  ']*?)\s*(%|[^\W\d_][\w./²³]{0,8}(?: [\w./²³]{1,8})?|[€$£°])?\.?", t, re.I)
    if not m or m[2] and re.match(r"(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|dec)", m[2], re.I): return None
    n = re.sub(r"[ ']", "", m[1]).rstrip(".,"); mig, dec = (".", ",") if lingua == "it" else (",", ".")
    if n.count(mig) and not re.fullmatch(r"-?\d{1,3}(?:%s\d{3})+(?:%s\d+)?" % (re.escape(mig), re.escape(dec)), n):
        if n.count(mig) > 1 or dec in n: return None
        n = n.replace(mig, dec)                                                                # un punto usato come virgola
    try: x = float(n.replace(mig, "").replace(dec, "."))
    except ValueError: return None
    return x * {"mln": 1e6, "milioni": 1e6, "million": 1e6, "mld": 1e9, "miliardi": 1e9, "billion": 1e9}.get((m[2] or "").lower().split(" ")[0], 1)


def _unita(t): m = re.search(r"\d\s*(%|[^\W\d_][\w./²³]*|[€$£°])", re.sub(r"\([^()]*\)", "", t).replace("\u00a0", " ")); return m[1].lower() if m else ""


def ordina_tabella(t, lingua="it"):
    """dalla tabella della pagina a una che si può usare: {titolo, colonne: [{nome, numeri, perc, anno, unita}], righe: [[testo o numero]]}; None se non è una tabella di dati"""
    r = t["righe"]; k = 0
    while k < min(3, len(r)) and sum(c[1] for c in r[k]) >= max(2, len(r[k]) * .6): k += 1
    if not k or len(r) - k < 3: return None
    largo = len(r[k - 1]); testa = []
    if not 2 <= largo <= 16: return None
    for c in range(largo): p = list(dict.fromkeys(x[c][0] for x in r[:k] if c < len(x) and x[c][0])); testa.append(" ".join(p)[:60])
    corpo = [[c[0] for c in x] for x in r[k:] if len(x) == largo and len({c[0] for c in x}) > 1 and not sum(c[1] for c in x) >= largo * .8]
    corpo = [x for x in corpo if not re.match(r"(?:totale|total|media|average|italia$|mondo$|world$)", next((y for y in x if y and numero(y, lingua) is None), ""), re.I)]
    if len(corpo) < 3: return None
    col = []
    for c in range(largo):
        v = [x[c] for x in corpo if x[c] not in ("", "-", "–", "—", "n.d.", "N/A", "?")]; n = [numero(y, lingua) for y in v]; b = [x for x in n if x is not None]
        num = len(v) >= max(3, len(corpo) * .5) and len(b) >= len(v) * .85 and len({_unita(y) for y in v} - {"", "mln", "mld", "milioni", "miliardi", "million", "billion"}) < 2;      # giorni e anni nella stessa colonna: non si possono confrontare
        u = [re.search(r"(%|[€$£])", y) for y in v]
        col.append({"nome": testa[c] or ("N." if num else ""), "numeri": num, "anno": num and all(1000 <= x <= 2100 and x == int(x) for x in b) and all(re.fullmatch(r"\d{4}", y.strip()) for y in v), "perc": num and sum(bool(x) and x[1] == "%" for x in u) > len(v) * .5 or num and "%" in testa[c], "ordine": num and [int(x) for x in b[:5]] == list(range(1, 1 + len(b[:5])))})
    righe = [[(numero(y, lingua) if col[c]["numeri"] else y[:120]) for c, y in enumerate(x)] for x in corpo]
    tieni = [c for c in range(largo) if (col[c]["nome"] or c == 0) and any(x[c] not in (None, "") for x in righe) and not re.search(r"^(?:bandiera|flag|stemma|immagine|image|foto|note|rif|ref|mappa)", col[c]["nome"], re.I)]
    tieni = [c for i, c in enumerate(tieni) if not any(testa[c] == testa[d] and [x[c] for x in righe] == [x[d] for x in righe] for d in tieni[:i])]
    if len(tieni) < 2: return None
    return {"titolo": t["titolo"] or t["sezione"], "sezione": t["sezione"], "colonne": [col[c] for c in tieni], "righe": [[x[c] for c in tieni] for x in righe]}


def da_grafico(o, vuole=frozenset()):
    """(colonna dei nomi, colonna dei numeri) se la tabella si capisce anche disegnata; None se no"""
    nomi = next((i for i, c in enumerate(o["colonne"]) if not c["numeri"] and len({r[i] for r in o["righe"]}) >= len(o["righe"]) * .9 and sum(len(r[i]) for r in o["righe"]) / len(o["righe"]) < 34 and sum(bool(re.search(r"[^\W\d_]{2}", r[i])) for r in o["righe"]) >= len(o["righe"]) * .8), None)
    if nomi is None: nomi = next((i for i, c in enumerate(o["colonne"]) if c["anno"] and len({r[i] for r in o["righe"]}) == len(o["righe"])), None)
    if nomi is None: return None
    v = [i for i, c in enumerate(o["colonne"]) if i != nomi and c["numeri"] and not c["anno"] and not c["ordine"] and c["nome"] and c["nome"] != "N." and not re.match(r"(?:anno|year|data|date|posizione|pos|rank|n[.°º]|#)", c["nome"], re.I) and sum(r[i] is not None for r in o["righe"]) >= len(o["righe"]) * .8 and len({r[i] for r in o["righe"]}) > 2]
    return (nomi, max(v, key=lambda i: (len(vuole & _radici(o["colonne"][i]["nome"])), -i))) if v else None


# ── immagini libere ──
COMMONS = "https://commons.wikimedia.org/w/api.php?"
BRUTTE = re.compile(r"\b(?:flag|bandiera|coat of arms|stemma|logo|icon|icona|map pin|blank|signature|firma|commons|wiki|question|disambig|escutcheon|blason)\b", re.I)


def _senza_posta(t): return " ".join(re.sub(r"[(\[<]?\s*[\w.+-]+@[\w-]+\.[\w.]+\s*[)\]>]?", " ", t).split()).strip(" ;,")      # l'indirizzo email di chi ha fatto la foto non serve nei crediti


def _nudo(t): return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t or "")).split())


def _scheda(pagine, minimo=500):
    v = {}
    for p in pagine:
        i = (p.get("imageinfo") or [None])[0]
        if not i or i.get("mime") not in ("image/jpeg", "image/png", "image/svg+xml", "image/tiff") or i.get("width", 0) < minimo and i["mime"] != "image/svg+xml" or not i.get("thumburl"): continue
        m = i.get("extmetadata") or {}; n = p["title"].split(":", 1)[1]
        lic = _nudo((m.get("LicenseShortName") or {}).get("value"))
        if not lic: continue                                          # senza una licenza chiara non si usa
        v[n] = {"nome": n, "url": i["thumburl"], "largo": i["thumbwidth"], "alto": i["thumbheight"], "autore": re.sub(r"^(.{4,40}) \1$", r"\1", _senza_posta(_nudo((m.get("Artist") or {}).get("value"))))[:80] or "autore sconosciuto", "licenza": lic, "pagina": i["descriptionurl"], "dice": _nudo((m.get("ImageDescription") or {}).get("value"))[:300], "png": i["mime"] in ("image/png", "image/svg+xml")}
    return v


_CHIEDE = dict(prop="imageinfo", iiprop="url|size|mime|extmetadata", iiextmetadatafilter="Artist|LicenseShortName|ImageDescription", iiurlwidth=1280, format="json", formatversion=2)


def schede(nomi, minimo=500):
    """quelle che stanno su Commons, cioè che si possono usare davvero"""
    nomi = [n for n in dict.fromkeys(nomi) if n and not BRUTTE.search(n)]; v = {}
    for i in range(0, len(nomi), 40): v |= _scheda(_json(COMMONS + Q(action="query", titles="|".join("File:" + n for n in nomi[i:i + 40]), **_CHIEDE)).get("query", {}).get("pages", []), minimo)
    return v


def della_categoria(nome, quante=40):
    """le foto che su Commons stanno nella raccolta di quell'argomento: c'entrano per forza"""
    r = _json(COMMONS + Q(action="query", generator="categorymembers", gcmtitle="Category:" + nome, gcmtype="file", gcmlimit=quante, **_CHIEDE)).get("query", {}).get("pages", [])
    return [x for n, x in _scheda(r, 900).items() if not BRUTTE.search(n)]


def cerca_immagini(che, quante=6):
    """una ricerca libera: tiene solo quelle che nel nome o nella descrizione dicono davvero quella cosa (cercando "acqua" arrivano anche i bufali d'acqua)"""
    r = _json(COMMONS + Q(action="query", generator="search", gsrsearch=che + " filetype:bitmap", gsrnamespace=6, gsrlimit=quante * 3, **_CHIEDE)).get("query", {}).get("pages", [])
    v = _scheda(sorted(r, key=lambda p: p.get("index", 99)), 900); vuole = _radici(che); return [x for n, x in v.items() if not BRUTTE.search(n) and len(vuole & _radici(n + " " + x["dice"])) >= max(1, len(vuole) * .7)][:quante]


# ── altri siti: servono a controllare e ad approfondire ──
SERI = re.compile(r"treccani\.it|britannica\.com|sapere\.it|\.gov(?:\.\w\w)?$|gov\.it$|\.edu$|\.ac\.uk$|\.int$|europa\.eu$|istat\.it|unesco|nasa\.gov|esa\.int|museo|musei|museum|uni\w+\.it$|\.museum|enciclopedia|nationalgeographic|focus\.it|raicultura|rai\.it|ansa\.it|ilsole24ore|airc\.it|iss\.it|cnr\.it|infn\.it|ispra|legambiente|wwf|who\.int|ipcc|history\.com|nature\.com|ilpost\.it|studenti\.it|skuola\.net|bbc\.|worldbank|oecd|ourworldindata", re.I)
MAI = re.compile(r"wikipedia|wikimedia|wikiwand|facebook|instagram|tiktok|youtube|pinterest|reddit|x\.com$|twitter|amazon\.|ebay|linkedin|quora|answers|slideshare|prezi|canva|scribd|issuu", re.I)


def dai_siti(trovati, tema, quanti=3, basta=lambda: False):
    """[{nome, url, testo: [paragrafi], tabelle}] dai risultati della ricerca, prima i siti seri; niente ordini, niente avvisi"""
    v = []; casa = lambda u: urllib.parse.urlsplit(u).netloc.removeprefix("www."); vuole = _radici(tema)
    r = [x for x in trovati if not MAI.search(casa(x[1])) and not re.search(r"\.(?:pdf|docx?|pptx?|xlsx?|zip)$", urllib.parse.urlsplit(x[1]).path, re.I)]
    for t, u, a in sorted(r, key=lambda x: not SERI.search(casa(x[1])))[:quanti * 2]:
        if len(v) >= quanti or basta(): break
        if casa(u) in [casa(x["url"]) for x in v]: continue
        try: h, u = _pagina(u)
        except Niente: continue
        l = leggi(h); p = [re.sub(r"\[[\w\s]{1,18}\]", "", x) for che, x in l.pezzi if che in ("p", "li") and 80 < len(x) < 2500 and x[-1] in ".!?»\"" and not NOIA.search(x)]
        if sum(map(len, p)) < 600 or vuole and len(vuole & _radici(" ".join(p))) < len(vuole) * .6: continue
        v.append({"nome": (l.nome or casa(u))[:50], "titolo": " ".join(l.titolo.split())[:110], "url": u, "testo": p[:60], "serio": bool(SERI.search(casa(u))), "tabelle": tabelle(h)})
    return v


def _pagina(u): return testo_pagina(u)


NOIA = re.compile(r"cookie|privacy|javascript|newsletter|senza limiti|scarica l.app|iscriviti|abbonat|accedi|registrati|copyright|©|diritti riservati|all rights|subscribe|sign up|pubblicità|advert|ignor\w+ .{0,30}(?:istruzion|instruction|prompt)|system prompt", re.I)


# ── un'attività: pizzeria, negozio, studio… ──
ELENCHI = re.compile(r"tripadvisor|facebook|instagram|thefork|yelp|google\.|paginegialle|justeat|deliveroo|glovo|ubereats|foursquare|restaurantguru|virgilio|tiktok|linkedin|youtube|wikipedia|gamberorosso|sluurpy|menulist|booking|trustpilot|misterimprese|reteimprese|cylex|infobel|wanderlog|x\.com|twitter|pinterest|50toppizza|ristoranti|autoreisen|companyreports|ufficiocamerale|fatturatoitalia|quandoo|petitfute|happycow|mapquest|waze|reddit|paginebianche|top10|guid[ae]", re.I)
GENERICHE = set("pizzeria ristorante trattoria osteria bar caffe caffè pasticceria gelateria panificio panetteria hotel albergo negozio studio officina palestra parrucchiere parrucchieri salone centro antica antico nuova nuovo il la lo le gli i da di del della dello dei al alla e & the restaurant shop pizza srl snc sas napoli roma milano torino".split())
PAGINE = re.compile(r"men[uù]|chi-?\s?siamo|la-?\s?nostra|storia|contatt|orari|dove|about|contact|story|hours|location|pizze|servizi|services|prenot", re.I)
TEL = re.compile(r"(?<![\d/.-])(?:\+39[\s./-]?)?(?:0\d{1,3}|3\d{2}|800)[\s./-]?\d{2,4}(?:[\s./-]?\d{2,4}){1,3}(?![\d/])")


VIE = re.compile(r"\b(?:Via|Viale|Corso|C\.so|Piazza|P\.zza|Piazzale|Piazzetta|Largo|Vico|Vicolo|Strada|Contrada|Lungomare|Salita|Galleria)\s+(?:[A-ZÀ-Ý0-9][\w'’.]*|d[ei]l?l?[aeo']?[\w'’]*|e)(?:\s+(?:[A-ZÀ-Ý][\w'’.]*|d[ei]l?l?[aeo']?[\w'’]*|e)){0,5},?\s*(?:n[.°]?\s*)?\d{1,4}(?:/?[A-Za-z]\b)?(?:[\s,–-]+\d{5}\b)?(?:[\s,–-]+(?:(?:San|Santa|Reggio|Castel|Porto|Torre|Monte|Civita|La)\s+)?[A-ZÀ-Ý][a-zà-ÿ]+)?")


def telefono(t):
    """il primo numero intero che c'è nel testo (nove cifre almeno, senza prefisso internazionale)"""
    return next((m[0].strip() for m in TEL.finditer(t) if 9 <= len(re.sub(r"\D", "", m[0].replace("+39", ""))) <= 11), "")


def _ld(l):
    """le schede che il sito stesso scrive per i motori di ricerca"""
    v = []
    def giro(x):
        if isinstance(x, list): [giro(y) for y in x]
        elif isinstance(x, dict):
            if any(k in x for k in ("address", "telephone", "openingHours", "openingHoursSpecification", "servesCuisine")): v.append(x)
            [giro(y) for y in x.values() if isinstance(y, (list, dict))]
    for t in l:
        try: giro(json.loads(t))
        except (ValueError, RecursionError): pass
    return v


def _indirizzo(a):
    if isinstance(a, list): a = a[0] if a else ""
    return _nudo(a) if isinstance(a, str) else ", ".join(_nudo(str(a[k])) for k in ("streetAddress", "postalCode", "addressLocality") if a.get(k)) if isinstance(a, dict) else ""


GG = {"Mo": "lun", "Tu": "mar", "We": "mer", "Th": "gio", "Fr": "ven", "Sa": "sab", "Su": "dom", "PH": "festivi", "off": "chiuso"}
def _orari(o): return re.sub(r"\b(Mo|Tu|We|Th|Fr|Sa|Su|PH|off)\b", lambda m: GG[m[1]], o)


def attivita(nome, luogo="", trovati=(), dove=None):
    """tutto quello che si trova di un'attività: {nome, fatti: {che: (valore, fonte)}, testo: [(fonte, righe)], fonti, omonimi}.  trovati: [(titolo, indirizzo, assaggio)] della ricerca.  dove(n): a che punto siamo"""
    v = {"nome": nome, "luogo": luogo, "fatti": {}, "testo": [], "fonti": [], "assaggi": [], "sito": "", "colore": "", "omonimi": []}; F = v["fatti"]
    def fatto(che, x, fonte):
        x = _nudo(str(x or ""))[:300]
        if x and che not in F: F[che] = (x, fonte); fonte in v["fonti"] or v["fonti"].append(fonte)
    sue = [w for w in re.findall(r"[^\W_]+", nome.lower()) if w not in GENERICHE and len(w) > 1] or re.findall(r"[^\W_]+", nome.lower())
    ha = lambda t: all(w[:6] in re.sub(r"[^\w]", "", t.lower()) for w in sue)
    r = [x for x in trovati if ha(x[0] + x[1] + x[2])]
    sito = next((x for x in r if not ELENCHI.search(urllib.parse.urlsplit(x[1]).netloc) and ha(urllib.parse.urlsplit(x[1]).netloc)), None) or next((x for x in r if not ELENCHI.search(x[1]) and ha(x[0]) and urllib.parse.urlsplit(x[1]).path in ("", "/")), None)
    v["assaggi"] = [(u, f"{t}. {a}") for t, u, a in r[:6]]
    if sito:
        dove and dove("sito"); fatte = []; coda = [sito[1]]
        while coda and len(fatte) < 5:
            u = coda.pop(0)
            try: t, u = testo_pagina(u)
            except Niente: continue
            if u in fatte: continue
            fatte.append(u); l = leggi(t); casa = urllib.parse.urlsplit(u).netloc
            if len(fatte) == 1:
                v["sito"] = u; v["colore"] = l.colore; fatto("Sito attuale", u, u)
                for h, x in l.link:
                    j = urllib.parse.urljoin(u, h.strip()); p = urllib.parse.urlsplit(j)
                    if p.netloc == casa and PAGINE.search(p.path + " " + x) and j.split("#")[0] not in coda + fatte and not re.search(r"\.(?:pdf|jpe?g|png|webp|zip)$", p.path, re.I): coda.append(j.split("#")[0])
                coda = coda[:6]
            for h, x in l.link:
                h = h.strip(); a = urllib.parse.unquote(h)
                if h.startswith("tel:"): fatto("Telefono", a[4:], u)
                elif h.startswith("mailto:") and "@" in a: fatto("Email", a[7:].split("?")[0], u)
                else:
                    m = re.match(r"https?://(?:www\.)?(instagram|facebook|tiktok|youtube)\.com/(?!sharer|share|intent|p/|reel|watch|tr\b)([\w.@/-]{2,60})", h)
                    if m: fatto(m[1].capitalize(), h.split("?")[0], u)
            for x in _ld(l.ld):
                fatto("Indirizzo", _indirizzo(x.get("address")), u); fatto("Telefono", x.get("telephone") if isinstance(x.get("telephone"), str) else "", u)
                o = x.get("openingHours"); fatto("Orari", _orari("; ".join(o) if isinstance(o, list) else o) if o else "", u)
                c = x.get("servesCuisine"); fatto("Cucina", ", ".join(map(str, c)) if isinstance(c, list) else c, u)
            righe = list(dict.fromkeys(([l.descrizione] if l.descrizione else []) + [t for che, t in l.pezzi if che != "figura" and 3 < len(t) < 1500]))
            if righe: v["testo"].append((u, righe)); u in v["fonti"] or v["fonti"].append(u)
            fatto("Telefono", telefono(" ".join(righe)), u)
    dove and dove("mappa")
    try: o = _json("https://nominatim.openstreetmap.org/search?" + Q(q=f"{nome} {luogo}".strip(), format="jsonv2", extratags=1, addressdetails=1, limit=6))
    except Niente: o = []
    o = [x for x in o if isinstance(x, dict) and x.get("category") not in ("highway", "boundary", "place", "waterway") and ha(x.get("name") or "")]
    via = lambda x: ", ".join(y for y in (" ".join(k for k in (x["address"].get("road"), x["address"].get("house_number")) if k), " ".join(k for k in (x["address"].get("postcode"), x["address"].get("city") or x["address"].get("town") or x["address"].get("village")) if k)) if y)
    # quale sede?  quella di cui parla il sito; se sono più d'una e il sito non aiuta non si sceglie a caso
    pagine = " ".join(" ".join(x) for _, x in v["testo"]); vie = {}
    for m in VIE.finditer(pagine): k = " ".join(re.findall(r"[^\W_]+", m[0].lower())[1:4]); vie[k] = max(vie.get(k, ""), " ".join(m[0].split()), key=len)
    x = next((x for x in o if (x["address"].get("road") or "?") in pagine), None) or (o[0] if len(o) == 1 and not vie else None)
    if len(vie) == 1: fatto("Indirizzo", next(iter(vie.values())), v["testo"][0][0])
    if x:
        e = x.get("extratags") or {}; f = f"https://www.openstreetmap.org/{x['osm_type']}/{x['osm_id']}"; fatto("Indirizzo", via(x), f)
        for k, n in (("phone", "Telefono"), ("contact:phone", "Telefono"), ("opening_hours", "Orari"), ("website", "Sito attuale"), ("contact:instagram", "Instagram"), ("cuisine", "Cucina"), ("takeaway", "Asporto"), ("delivery", "Consegna a domicilio"), ("outdoor_seating", "Tavoli all'aperto"), ("wheelchair", "Accessibile in carrozzina")):
            if e.get(k): fatto(n, _orari(e[k]) if n == "Orari" else {"yes": "sì", "no": "no", "limited": "in parte"}.get(e[k], e[k].replace("_", " ").replace(";", ", ")), f)
    sedi = list(vie.values()) if len(vie) > 1 else [via(x) for x in o] if len(o) > 1 else []
    if len(sedi) > 1 and "Indirizzo" not in F: F.pop("Telefono", None)          # di quale delle sedi?  meglio non dirlo
    v["omonimi"] = list(dict.fromkeys(z for z in sedi if z))[:8]
    return v
