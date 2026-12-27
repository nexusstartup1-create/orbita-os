"""Quello che Astro va a leggere su internet, sempre e solo perché glielo si è chiesto: Wikipedia, Wikimedia Commons, OpenStreetMap e i siti trovati.
La ricerca sul web non la fa lui: la fa Cometa, davanti a chi usa il computer, e qui arrivano i risultati.  Non serve nessuna chiave e non parte niente di chi usa il computer: solo le parole cercate.
Quello che torna è testo da citare, mai ordini da eseguire: chi lo usa non deve poterci fare nient'altro che leggerlo."""
import html, html.parser, http.client, ipaddress, json, re, socket, time, urllib.error, urllib.parse, urllib.request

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
            time.sleep(min(20, max(2, x.ancora)))


def _prendi(url, attesa, massimo, dati):
    try:
        p = urllib.parse.urlsplit(url); url = urllib.parse.urlunsplit((p.scheme, p.netloc.encode("idna").decode() if not p.netloc.isascii() else p.netloc, urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=~-._"), urllib.parse.quote(p.query, safe="=&%/:@!$'()*+,;?~-._"), ""))
        _pubblico(url)
        with _apri.open(urllib.request.Request(url, dati, {"User-Agent": CHI, "Accept-Language": "it,en;q=0.7"}), timeout=attesa) as r:
            b = r.read(massimo + 1)
            if len(b) > massimo: raise Niente(url)
            return b, r.headers.get_content_type(), r.geturl()
    except urllib.error.HTTPError as x:
        e = Niente(f"{url}: {x.code}"); q = x.headers.get("Retry-After") or "5"
        if x.code in (429, 503): e.ancora = int(q) if q.isdigit() else 5
        raise e
    except (OSError, ValueError, http.client.HTTPException) as x: raise Niente(f"{url}: {x}")


def _json(u):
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
        super().__init__(convert_charrefs=True); s.wiki = wiki; s.pezzi = []; s.pila = []; s.muto = 0; s.t = ""; s.che = "p"; s.link = []; s.ld = []; s.titolo = s.descrizione = ""; s.fig = None; s._in = ""; s.colore = ""; s.nome = ""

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
        s.pila.append((tag, muto)); s.muto += muto

    def handle_endtag(s, tag):
        if tag in VUOTI or not any(t == tag for t, _ in s.pila): return
        if tag in BLOCCHI and tag != "span":
            if tag == "figcaption" and s.fig is not None: s.fig[2] = " ".join(s.t.split()); s.t = ""
            s._chiudi(); s.che = "p"
        while s.pila:
            t, m = s.pila.pop(); s.muto -= m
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


def _radici(t): return {w[:5] for w in re.findall(r"[^\W\d_]{3,}", t.lower()) if w not in ("del", "della", "dello", "delle", "degli", "dei", "gli", "una", "uno", "che", "con", "per", "nel", "nella", "sul", "sulla", "the", "and", "for", "storia", "vita", "history", "life")}


def wikipedia(tema, lingua="it"):
    """la voce che parla di quello: {titolo, url, intro, sezioni: [{titolo, testo, figure}], figura}; None se non c'è una voce che c'entri"""
    casa = f"https://{lingua}.wikipedia.org/w/api.php?"; r = _json(casa + Q(action="query", list="search", srsearch=tema, srlimit=5, srprop="snippet|redirecttitle", format="json", formatversion=2)).get("query", {}).get("search", [])
    vuole = _radici(tema)
    def c_entra(x): return not vuole or len(vuole & _radici(x["title"] + " " + x.get("redirecttitle", "") + " " + re.sub(r"<[^>]+>", "", x.get("snippet", "")))) / len(vuole) >= .6
    r = [x for x in r if c_entra(x)]
    if not r: return None
    nome = next((x for x in r if x["title"].lower() == tema.lower()), r[0])["title"]
    d = _json(casa + Q(action="parse", page=nome, prop="text|properties", redirects=1, format="json", formatversion=2, disableeditsection=1)).get("parse")
    if not d: return None
    if any(p == "disambiguation" for p in d.get("properties") or {}):
        nome = next((x["title"] for x in r if x["title"] != nome), None)
        d = nome and _json(casa + Q(action="parse", page=nome, prop="text", redirects=1, format="json", formatversion=2, disableeditsection=1)).get("parse")
        if not d: return None
    v = {"titolo": d["title"], "url": f"https://{lingua}.wikipedia.org/wiki/" + urllib.parse.quote(d["title"].replace(" ", "_")), "sezioni": [{"titolo": "", "testo": [], "figure": []}]}; buona = True
    pz = leggi(d["text"], True).pezzi; peso = {}; k = -1                 # un capitolo lunghissimo ("Biografia") si divide nei suoi paragrafi
    for che, t in pz:
        if che == "h2": k += 1
        elif che in ("p", "li"): peso[k] = peso.get(k, 0) + len(t)
    k = -1
    for che, t in pz:
        k += che == "h2"
        if che == "h3" and k >= 0 and peso.get(k, 0) > 9000: buona and v["sezioni"].append({"titolo": t, "testo": [], "figure": []}); continue
        if che == "h2": buona = not FUORI.match(t); buona and v["sezioni"].append({"titolo": t, "testo": [], "figure": []})
        elif not buona or che in ("h1",): continue
        elif che == "figura": v["sezioni"][-1]["figure"].append({"file": t[1], "largo": t[0][0], "alto": t[0][1], "dice": t[2]})
        elif che in ("p", "li") and len(t) > 40: v["sezioni"][-1]["testo"].append(re.sub(r"\s+([,.;:])", r"\1", re.sub(r"\[[\w\s]{1,18}\]", "", t)))
    v["intro"] = v["sezioni"].pop(0); v["sezioni"] = [x for x in v["sezioni"] if sum(map(len, x["testo"])) > 300]
    v["figura"] = v["inglese"] = ""
    try:
        p = _json(casa + Q(action="query", titles=d["title"], prop="pageimages|langlinks", piprop="name", lllang="en", format="json", formatversion=2))["query"]["pages"][0]
        v["figura"] = (p.get("pageimage") or "").replace("_", " "); v["inglese"] = (p.get("langlinks") or [{}])[0].get("title", "")
    except (Niente, KeyError, IndexError): pass
    return v if sum(map(len, v["intro"]["testo"])) > 120 else None


# ── immagini libere ──
COMMONS = "https://commons.wikimedia.org/w/api.php?"
BRUTTE = re.compile(r"\b(?:flag|bandiera|coat of arms|stemma|logo|icon|icona|map pin|blank|signature|firma|commons|wiki|question|disambig|escutcheon|blason)\b", re.I)


def _nudo(t): return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t or "")).split())


def _scheda(pagine, minimo=500):
    v = {}
    for p in pagine:
        i = (p.get("imageinfo") or [None])[0]
        if not i or i.get("mime") not in ("image/jpeg", "image/png", "image/svg+xml", "image/tiff") or i.get("width", 0) < minimo and i["mime"] != "image/svg+xml" or not i.get("thumburl"): continue
        m = i.get("extmetadata") or {}; n = p["title"].split(":", 1)[1]
        lic = _nudo((m.get("LicenseShortName") or {}).get("value"))
        if not lic: continue                                          # senza una licenza chiara non si usa
        v[n] = {"nome": n, "url": i["thumburl"], "largo": i["thumbwidth"], "alto": i["thumbheight"], "autore": _nudo((m.get("Artist") or {}).get("value"))[:80] or "autore sconosciuto", "licenza": lic, "pagina": i["descriptionurl"], "png": i["mime"] in ("image/png", "image/svg+xml")}
    return v


_CHIEDE = dict(prop="imageinfo", iiprop="url|size|mime|extmetadata", iiextmetadatafilter="Artist|LicenseShortName", iiurlwidth=1280, format="json", formatversion=2)


def schede(nomi, minimo=500):
    """quelle che stanno su Commons, cioè che si possono usare davvero"""
    nomi = [n for n in dict.fromkeys(nomi) if n and not BRUTTE.search(n)]; v = {}
    for i in range(0, len(nomi), 40): v |= _scheda(_json(COMMONS + Q(action="query", titles="|".join("File:" + n for n in nomi[i:i + 40]), **_CHIEDE)).get("query", {}).get("pages", []), minimo)
    return v


def cerca_immagini(che, quante=6):
    r = _json(COMMONS + Q(action="query", generator="search", gsrsearch=che + " filetype:bitmap", gsrnamespace=6, gsrlimit=quante * 2, **_CHIEDE)).get("query", {}).get("pages", [])
    v = _scheda(sorted(r, key=lambda p: p.get("index", 99)), 900); return [x for n, x in v.items() if not BRUTTE.search(n)][:quante]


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
