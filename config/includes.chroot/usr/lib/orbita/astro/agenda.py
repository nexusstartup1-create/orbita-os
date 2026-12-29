"""L'agenda di Astro: appuntamenti, promemoria e la lista delle cose da fare (la stessa del foglietto sulla scrivania).
  capisci("ricordami di chiamare Marco domani alle 9", "it") → una funzione che lo fa e torna la risposta, None se la frase parla d'altro
  giornata(lingua) → impegni e cose da fare, per il cervello · avvisa(manda) → manda gli avvisi arrivati all'ora loro
File: ~/.config/orbita/agenda.json  [{"id", "quando": secondi, "cosa", "prima": minuti, "tutto": giorno intero, "detto": avvisato}]"""
import contextlib, fcntl, json, os, re, time

CONF = os.path.expanduser("~/.config/orbita"); FILE = CONF + "/agenda.json"; FARE = CONF + "/dafare.json"
G = {"it": "lunedì martedì mercoledì giovedì venerdì sabato domenica".split(), "en": "monday tuesday wednesday thursday friday saturday sunday".split()}
M = {"it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), "en": "january february march april may june july august september october november december".split()}
NUM = {k: i for i, l in enumerate("zero;un uno una one a an;due two;tre three;quattro four;cinque five;sei six;sette seven;otto eight;nove nine;dieci ten;undici eleven;dodici twelve;tredici thirteen;quattordici fourteen;quindici fifteen;sedici sixteen;diciassette seventeen;diciotto eighteen;diciannove nineteen;venti twenty;ventuno;ventidue;ventitre".split(";")) for k in l.split()}
_n = lambda x: int(x) if x.isdigit() else NUM.get(x.lower().replace("é", "e"))
_NU = r"(?:\d{1,3}|" + "|".join(sorted(NUM, key=len, reverse=True)) + r"|ventitré|trenta|thirty)"
_GI = "|".join(x.replace("ì", "[ìi]") for x in G["it"][:5]) + "|sabato|domenica|" + "|".join(G["en"]); _ME = "|".join(M["it"] + M["en"])


# ── i file ──
def _leggi(f):
    try: x = json.load(open(f, encoding="utf-8"))
    except FileNotFoundError: return []
    return [y for y in x if isinstance(y, dict)] if isinstance(x, list) else []


def _scrivi(f, x):
    os.makedirs(os.path.dirname(f), exist_ok=True); t = f"{f}.{os.getpid()}"
    with open(t, "w", encoding="utf-8") as o: json.dump(x, o, ensure_ascii=False, indent=1)
    os.replace(t, f)


@contextlib.contextmanager
def _solo():
    """uno alla volta: la voce e gli avvisi scrivono lo stesso file"""
    os.makedirs(CONF, exist_ok=True)
    with open(CONF + "/.agenda", "w") as l: fcntl.flock(l, fcntl.LOCK_EX); yield


def impegni(): return sorted((x for x in _leggi(FILE) if isinstance(x.get("quando"), (int, float)) and x.get("cosa")), key=lambda x: x["quando"])
def dafare(): return [str(x.get("testo", "")) for x in _leggi(FARE) if x.get("testo") and not x.get("fatto")]


def metti(quando, cosa, prima=0, tutto=False):
    with _solo():
        if gia := next((y for y in impegni() if y["quando"] == int(quando) and y["cosa"].lower() == cosa[:160].lower() and not y.get("detto")), None): return gia     # detto due volte, segnato una
        v = impegni(); x = {"id": max((y.get("id", 0) for y in v), default=0) + 1, "quando": int(quando), "cosa": cosa[:160], "prima": prima, "tutto": tutto, "detto": False}
        _scrivi(FILE, [y for y in v if y["quando"] > time.time() - 90 * 86400] + [x]); return x


def togli(i):
    with _solo(): _scrivi(FILE, [y for y in impegni() if y.get("id") != i])


def da_fare(cosa):
    L = _leggi(FARE); L.insert(0, {"testo": cosa[:120], "fatto": False}); _scrivi(FARE, L)


def avvisa(manda, ora=None):
    """manda(titolo, testo, in ritardo). Quelli passati a computer spento si dicono lo stesso, se sono di oggi"""
    ora = ora or time.time(); n = 0
    with _solo():
        v = impegni()
        for x in v:
            if not x.get("detto") and x["quando"] + (28800 if x.get("tutto") else 0) - x.get("prima", 0) * 60 <= ora:      # quelli di tutto il giorno alle otto
                x["detto"] = True; n += 1
                if x["quando"] > ora - (43200 if not x.get("tutto") else 86400): manda(x["cosa"], "" if x.get("tutto") else time.strftime("%H:%M", time.localtime(x["quando"])), not x.get("tutto") and ora - x["quando"] > 600)
        if n: _scrivi(FILE, v)
    return n


# ── quando ──
def _giorno(t, piu): x = time.localtime(t); return time.mktime((x.tm_year, x.tm_mon, x.tm_mday + piu, 0, 0, 0, 0, 0, -1))
_ORA = re.compile(rf"\s*\b(?:(?:per |verso )?(?:alle|all['’]|a|ore|dalle|at|by|around)\s*(?:ore )?)(?P<h>{_NU})(?:[:.](?P<m>[0-5]\d)|\s+e\s+(?P<p>mezz[ao]|un quarto|tre quarti|{_NU}))?\s*(?P<ap>am|pm|a\.m\.|p\.m\.)?(?P<di> (?:di|del|della) (?:mattina|mattino|pomeriggio|sera|notte)| in the (?:morning|afternoon|evening))?(?![\w%€$]|\s*(?:euro|persone|people|clienti|copie))", re.I)
_MEZZO = re.compile(r"\s*\b(?:a |at )?(?P<x>mezzogiorno|mezzanotte|noon|midnight)\b", re.I)
_FRA = re.compile(rf"\s*\b(?:fra|tra|in)\s+(?:(?P<n>{_NU}|mezz['’ ]?|half an)\s*(?P<u>minut[oi]|or[ae]|giorn[oi]|settiman[ae]|mes[ei]|minutes?|hours?|days?|weeks?|months?))\b", re.I)
_REL = re.compile(r"\s*\b(?:per |di |entro |for |by )?(?P<x>dopodomani|domani|oggi|stasera|stamattina|questo pomeriggio|stanotte|the day after tomorrow|tomorrow|today|tonight|this (?:morning|afternoon|evening))\b(?P<f> (?:mattina|pomeriggio|sera|morning|afternoon|evening))?", re.I)
_SETT = re.compile(rf"\s*\b(?:per |di |entro |il |on |for |by |questo |this )*(?P<pr>next )?(?P<g>{_GI})\b(?P<po> prossim[oa])?(?P<f> (?:mattina|pomeriggio|sera|morning|afternoon|evening))?", re.I)
_DATA = re.compile(rf"\s*\b(?:per |entro |on |by )*(?:il |l['’]|the )?(?:(?P<d>\d{{1,2}}|primo)(?:°|st|nd|rd|th)?\s+(?:di |of )?(?P<me>{_ME})|(?P<me2>{_ME})\s+(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?|(?P<d3>\d{{1,2}})/(?P<m3>\d{{1,2}}))(?:[ /](?P<a>20\d\d))?\b", re.I)
_PARTE = {"mattina": 9, "stamattina": 9, "morning": 9, "pomeriggio": 15, "afternoon": 15, "sera": 20, "stasera": 20, "evening": 20, "tonight": 20, "stanotte": 23}


def quando(t, ora=None):
    """→ (secondi, giorno intero, la frase senza il quando) oppure None. Se l'ora di oggi è passata si intende la prossima volta"""
    ora = ora or time.time(); g = h = None; mi = 0; parte = None
    m = _FRA.search(t)
    if m:
        n = .5 if m["n"].lower().startswith(("mezz", "half")) else _n(m["n"]) or 30; u = m["u"].lower(); t = (t[:m.start()] + t[m.end():]).strip()
        if u.startswith(("min", "or", "hour")): return ora + n * (60 if u.startswith("min") else 3600), False, t
        g = _giorno(ora, round(n * (1 if u.startswith(("gior", "day")) else 7 if u.startswith(("sett", "week")) else 30)))
    else:
        m = _DATA.search(t)
        if m:
            x = time.localtime(ora); d = 1 if (m["d"] or "").lower() == "primo" else int(m["d"] or m["d2"] or m["d3"]); me = int(m["m3"]) if m["m3"] else next(L.index((m["me"] or m["me2"]).lower()) + 1 for L in M.values() if (m["me"] or m["me2"]).lower() in L)
            if not (1 <= me <= 12 and 1 <= d <= 31): return None
            a = int(m["a"] or x.tm_year); g = time.mktime((a, me, d, 0, 0, 0, 0, 0, -1))
            if time.localtime(g).tm_mday != d: return None                   # il 31 di un mese che ne ha 30
            if not m["a"] and g < _giorno(ora, 0): g = time.mktime((a + 1, me, d, 0, 0, 0, 0, 0, -1))
            t = (t[:m.start()] + t[m.end():]).strip()
        elif m := _REL.search(t):
            x = m["x"].lower(); g = _giorno(ora, 2 if x in ("dopodomani", "the day after tomorrow") else 1 if x in ("domani", "tomorrow") else 0); parte = next((v for k, v in _PARTE.items() if k in ((m["f"] or "") + " " + x).lower().split()), None); t = (t[:m.start()] + t[m.end():]).strip()
        elif m := _SETT.search(t):
            k = m["g"].lower().replace("di", "dì") if m["g"].lower().endswith("di") else m["g"].lower(); k = next(L.index(k) for L in G.values() if k in L); piu = (k - time.localtime(ora).tm_wday) % 7
            if piu == 0 or m["pr"]: piu = piu or 7
            g = _giorno(ora, piu); parte = next((v for q, v in _PARTE.items() if q in (m["f"] or "").lower().split()), None); t = (t[:m.start()] + t[m.end():]).strip()
    m = _MEZZO.search(t) or _ORA.search(t)
    if m and "x" in m.re.groupindex: h = 0 if m["x"].lower() in ("mezzanotte", "midnight") else 12
    elif m:
        h = _n(m["h"]); p = (m["p"] or "").lower(); mi = int(m["m"] or 0) or (30 if p.startswith("mezz") else 15 if p == "un quarto" else 45 if p == "tre quarti" else 30 if p == "trenta" else (_n(p) or 0) if p else 0)
        if h is None or h > 24: h = m = None
        else:
            d = ((m["ap"] or "") + (m["di"] or "")).lower(); h %= 24
            if h < 12 and (d.startswith("p") or re.search("pomeriggio|sera|afternoon|evening", d) or (not d and (parte or 0) >= 15)): h += 12
            elif h == 12 and d.startswith("a"): h = 0
            elif not d and parte is None and not m["m"] and 1 <= h <= 6: h += 12      # «alle 3» vuol dire il pomeriggio
    if m and h is not None: t = (t[:m.start()] + t[m.end():]).strip()
    if g is None and h is None: return None
    t = re.sub(r"\s{2,}", " ", t).strip(" ,.;:")
    if h is None and parte: h = parte
    if h is None: return g, True, t
    q = (g if g is not None else _giorno(ora, 0)) + h * 3600 + mi * 60
    if g is None and q <= ora: q += 86400
    return q, False, t


def dillo(q, tutto, lingua="it", ora=None):
    """«domani alle 9», «venerdì 2 gennaio alle 15:30»"""
    ora = ora or time.time(); it = lingua == "it"; x = time.localtime(q); d = round((_giorno(q, 0) - _giorno(ora, 0)) / 86400)
    g = ("oggi" if it else "today") if d == 0 else ("domani" if it else "tomorrow") if d == 1 else f"{G['it' if it else 'en'][x.tm_wday]} {x.tm_mday} {M['it' if it else 'en'][x.tm_mon - 1]}" if it else f"{G['en'][x.tm_wday].title()} {x.tm_mday} {M['en'][x.tm_mon - 1].title()}"
    if tutto: return g
    o = f"{x.tm_hour}" + (f":{x.tm_min:02d}" if x.tm_min else ""); return g + (f" all'{o}" if it and x.tm_hour == 1 else f" alle {o}" if it else f" at {x.tm_hour}:{x.tm_min:02d}")


# ── capire ──
_PER = r"^\W*(?:(?:ehi|hey|ok|senti|per favore|please|astro|puoi|potresti|mi|dovresti|can you|could you)[ ,]+)*"
_RIC = re.compile(_PER + r"(?:ricorda(?:mi|rmi|telo|ti)?|avvisa(?:mi|rmi)|fammi ricordare|promemoria|metti(?:mi)? un promemoria|remind me|set a reminder)\b[ ,:]*(?:(?:di|che (?:devo|dobbiamo|ho)|per|to|that i (?:have to|need to)|about|for)\s+)?(?P<x>.*)$", re.I | re.S)
_APP = re.compile(_PER + r"(?:(?:segna(?:mi|re)?|metti(?:mi)?|aggiungi(?:mi)?|fissa(?:mi|re)?|crea(?:mi)?|inserisci|programma(?:mi)?|mettere|add|schedule|book in|put|create|note)\s+(?:in agenda |in calendario |nell'agenda |to my calendar )?)?(?:(?:un|una|il|la|l['’]|che ho|an?|the|my)\s*)?(?P<x>(?:nuov[oa] )?(?P<k>appuntamento|riunione|incontro|call|chiamata|colloquio|visita(?! (?:il |la )?(?:sito|pagina|www))|scadenza|consegna|esame|impegno|evento|cena|pranzo|appointment|meeting|deadline|exam|event|interview|dinner|lunch)\b.*)$", re.I | re.S)
_HO = re.compile(_PER + r"(?:ho|avrò|abbiamo|c['’]è|i have|there is|there's)\s+(?:(?:un|una|il|la|l['’]|an?|the)\s*)(?P<x>(?P<k>appuntamento|riunione|incontro|call|colloquio|visita|scadenza|consegna|esame|cena|pranzo|dentista|medico|dottore|commercialista|avvocato|parrucchiere|palestra|volo|treno|lezione|appointment|meeting|deadline|exam|interview|dinner|lunch|dentist|doctor|haircut|flight|train|class)\b.*)$", re.I | re.S)
_FARE = re.compile(_PER + r"(?:(?:aggiungi|metti|segna|scrivi|inserisci|add|put)(?:mi)?\s+(?P<x>.+?)\s+(?:alle|nelle|tra le|fra le|alla lista (?:delle)?|nella lista (?:delle)?|to (?:my|the)|on (?:my|the))\s*(?:cose da fare|to-?do(?: list)?|lista)|(?:devo|dobbiamo) ricordarmi di (?P<y>.+))\W*$", re.I | re.S)
_CHE = re.compile(_PER + r"(?:(?:che|quali|quanti|what|which|any)\s+(?:altri )?(?:impegni|appuntamenti|riunioni|scadenze|appointments|meetings|events|deadlines)\b|(?:che )?(?:cosa|cos['’]) ?(?:ho|c['’]è|devo fare|abbiamo)\b(?! (?:fatto|detto|scritto|mangiato|comprato|visto|aperto))(?=.*\b(?:oggi|domani|dopodomani|stasera|agenda|settimana|in programma|lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica)\b)|(?:dimmi|leggimi|fammi vedere|mostrami|qual è)\s+(?:(?:la mia|i miei|gli|l['’]|il)\s*)?(?:agenda|impegni|appuntamenti|programma)\b|(?:com['’]è|come è) (?:la mia |messa la )?(?:giornata|settimana|agenda)|what(?:'s| is| do i have) (?:on )?(?:my )?(?:agenda|schedule|calendar|today|tomorrow|this week)|do i have (?:any|something))", re.I)
_BUON = re.compile(r"^\W*(?:buongiorno|buondì|good morning|(?:fammi |dammi )?il punto della (?:giornata|situazione)|(?:come|cosa) (?:si )?comincia(?:mo)?(?: oggi)?|(?:my )?(?:daily|morning) brief(?:ing)?)(?:[ ,]+astro)?\W*$", re.I)
_VIA = re.compile(_PER + r"(?:cancella|togli|annulla|elimina|disdici|cancel|delete|remove)(?:mi)?\s+(?:(?:il|la|lo|l['’]|gli|i|le|my|the)\s*)?(?P<x>(?:appuntament\w+|riunion\w+|incontr\w+|call|colloquio|visita|scadenza|consegna|esame|promemoria|impegn\w+|evento|cena|pranzo|appointment|meeting|reminder|event|dinner|lunch)\b.*)$", re.I | re.S)
_SPO = re.compile(_PER + r"(?:sposta|rimanda|anticipa|posticipa|move|reschedule|postpone)(?:mi)?\s+(?:(?:il|la|lo|l['’]|my|the)\s*)?(?P<x>(?:appuntamento|riunione|incontro|call|colloquio|visita|scadenza|consegna|esame|promemoria|impegno|evento|cena|pranzo|appointment|meeting|reminder|event|dinner|lunch)\b.*?)\s+(?:a|al|alle|all['’]|per|to|until)\b(?P<q>.*)$", re.I | re.S)
_POCHE = set("il lo la i gli le un uno una di a da in con su per del della dei delle al alla allo l d the of with for to my appuntamento riunione incontro impegno evento promemoria appointment meeting event reminder".split())
_par = lambda t: {w for w in re.findall(r"[^\W_]+", t.lower()) if w not in _POCHE}


def _trova(t, ora):
    """l'impegno di cui si parla, fra quelli che devono ancora arrivare → (impegno | None, quanti ci somigliano)"""
    v = [x for x in impegni() if x["quando"] > ora - 3600]; q = quando(t, ora); p = _par(q[2] if q else t); k = re.findall(r"[^\W_]+", t.lower())[:1]
    if q: v = [x for x in v if _giorno(x["quando"], 0) == _giorno(q[0], 0) and (q[1] or x["quando"] == q[0])]
    s = [(len(p & _par(x["cosa"])) * 2 + (k[0] in x["cosa"].lower()), x) for x in v]; s = [y for y in s if y[0] >= (2 if p else 1)] or ([(1, x) for x in v] if q and not p else [])
    m = max((y[0] for y in s), default=0); s = [y[1] for y in s if y[0] == m]; return (s[0] if len(s) == 1 else None), len(s)


def _elenco(da, a, lingua, ora):
    it = lingua == "it"; v = [x for x in impegni() if da <= x["quando"] < a]
    return "; ".join(f"{dillo(x['quando'], x.get('tutto'), lingua, ora)}, {x['cosa']}" for x in v[:12]) + ((f" e altri {len(v) - 12}" if it else f" and {len(v) - 12} more") if len(v) > 12 else "")


def capisci(testo, lingua="it", ora=None):
    ora = ora or time.time(); it = lingua == "it"; tt = lambda a, b: a if it else b; t = testo.strip().rstrip(".!")
    if _BUON.match(t): return lambda: giornata(lingua, ora, True)
    if _CHE.match(t):
        if re.search(r"settimana|week", t, re.I): da, a, n = ora, _giorno(ora, 8), tt("nei prossimi sette giorni", "in the next seven days")
        else: q = quando(t.rstrip("?"), ora); da = max(_giorno(q[0], 0), ora - 3600) if q else ora; a = _giorno(q[0], 1) if q else _giorno(ora, 30); n = dillo(q[0], True, lingua, ora) if q else tt("nei prossimi trenta giorni", "in the next thirty days")
        def dice():
            e = _elenco(da, a, lingua, ora); f = dafare() if da < _giorno(ora, 1) else []
            r = tt(f"Ecco gli impegni: {e}.", f"Here is what you have: {e}.") if e else tt(f"Non hai impegni {n}.", f"You have nothing {n}.")
            return r + ((tt(" Da fare: ", " To do: ") + ", ".join(f[:6]) + ".") if f else "")
        return dice
    if m := _SPO.match(t):
        q = quando("a " + m["q"].strip() if re.match(r"\s*(?:le |l['’])?\d", m["q"]) else ("alle " + m["q"].strip() if re.search(r"\s(?:alle|all['’])\s*$", t[:m.start("q")] + " ") else m["q"]), ora)
        if not q: return None
        def sposta():
            x, n = _trova(m["x"], ora)
            if not x: return tt("Ce n'è più d'uno: dimmi quale.", "There is more than one: tell me which.") if n else tt("Non trovo questo impegno in agenda.", "I can't find that in your calendar.")
            d = time.localtime(x["quando"]); w = q[0] if not q[1] else q[0] + (0 if x.get("tutto") else d.tm_hour * 3600 + d.tm_min * 60)      # solo il giorno: l'ora resta quella
            if not q[1] and not re.search(rf"{_GI}|{_ME}|doman|oggi|tomorrow|today|/|\bfra\b|\btra\b|\bin\b", m["q"], re.I): y = time.localtime(q[0]); w = _giorno(x["quando"], 0) + y.tm_hour * 3600 + y.tm_min * 60      # solo l'ora: il giorno resta quello
            togli(x["id"]); metti(w, x["cosa"], x.get("prima", 0), x.get("tutto") and q[1]); return tt(f"Spostato: {x['cosa']}, {dillo(w, x.get('tutto') and q[1], lingua, ora)}.", f"Moved: {x['cosa']}, {dillo(w, x.get('tutto') and q[1], lingua, ora)}.")
        return sposta
    if m := _VIA.match(t):
        def leva():
            x, n = _trova(m["x"], ora)
            if not x: return tt("Ce n'è più d'uno: dimmi quale.", "There is more than one: tell me which.") if n else tt("Non trovo questo impegno in agenda.", "I can't find that in your calendar.")
            togli(x["id"]); return tt(f"Tolto dall'agenda: {x['cosa']}, {dillo(x['quando'], x.get('tutto'), lingua, ora)}.", f"Removed: {x['cosa']}, {dillo(x['quando'], x.get('tutto'), lingua, ora)}.")
        return leva
    if m := _FARE.match(t):
        c = (m["x"] or m["y"]).strip(); return lambda: (da_fare(c[0].upper() + c[1:]), tt(f"Aggiunto alle cose da fare: {c}.", f"Added to your to-do list: {c}."))[1]
    if (c := re.match(r"\W*(?P<q>(?:oggi|domani|dopodomani|stasera|stamattina|(?:il )?(?:lun|mar|merc|giov|ven)[a-z]*dì|sabato|domenica|tra|fra|alle|il \d+|tomorrow|today|tonight|on|at|in|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b.{0,40}?)[ ,]+(?P<r>(?:ricorda(?:mi|rmi)|ho|abbiamo|c['’]è|segna(?:mi)?|metti(?:mi)?|fissa(?:mi)?|remind me|i have|schedule|add)\b.*)$", t, re.I | re.S)) and quando(c["q"], ora): t = c["r"].rstrip(" .!?") + " " + c["q"]      # «domani alle 9 ricordami di…»
    if c := re.search(r"[ ,.;]+(?:e )?(?:ricordamelo|me lo ricordi|fammelo ricordare|non farmelo (?:scordare|dimenticare)|remind me|don't let me forget)\W*$", t, re.I): t = "ricordami di " + re.sub(r"\b(?:devo|dobbiamo|dovrei|ho da|i (?:have|need) to)\s+", "", t[:c.start()], count=1, flags=re.I)
    r = _RIC.match(t); m = r or _APP.match(t) or _HO.match(t)
    if not m or t.endswith("?"): return None
    x = m["x"].strip(); q = quando(x, ora); mente = r and re.match(r"\W*(?:(?:ehi|hey|ok|astro)[ ,]+)*ricorda(?:ti)?\b(?!\s+di\b)", t, re.I)
    if mente and not (q and re.search(r"\b(?:devo|dobbiamo|ho|abbiamo|c['’]è)\b", x, re.I)): return None      # «ricorda che sono allergico» è un ricordo, non un promemoria
    if not q:
        if not r or len(x) < 3 or re.match(r"(?:che|chi|cosa|come|quando|dove|perch\w+|qual\w*|what|who|how|when|where|why)\b", x, re.I): return None
        return lambda: (da_fare(x[0].upper() + x[1:]), tt(f"L'ho messo fra le cose da fare: {x}. Se mi dici quando, ti avviso.", f"I put it on your to-do list: {x}. Tell me when and I'll remind you."))[1]
    c = re.sub(r"^(?:di|(?:che )?(?:devo|dobbiamo|ho|abbiamo|c['’]è)|to|that i have to)\s+(?:(?:il|la|un|una)\s+)?", "", q[2], flags=re.I).strip(" ,") or (m["k"] if not r else tt("Promemoria", "Reminder"))
    if q[0] < ora - 60 and not q[1]: return lambda: tt("Quell'ora è già passata: dimmi un altro momento.", "That time has already passed: give me another one.")
    prima = 0 if r or q[1] else 15
    def segna():
        w = q[0] + (32400 if q[1] and r else 0); tutto = q[1] and not r      # un promemoria senza ora suona alle nove
        if w < ora: w = ora + 60
        doppio = next((y for y in impegni() if not tutto and not y.get("tutto") and not r and abs(y["quando"] - w) < 1800 and y.get("prima")), None); metti(w, c[0].upper() + c[1:], prima, tutto)
        s = tt(f"Va bene, {dillo(w, tutto, lingua, ora)} ti ricordo: {c}.", f"Okay, I'll remind you {dillo(w, tutto, lingua, ora)}: {c}.") if r else tt(f"Segnato: {c}, {dillo(w, tutto, lingua, ora)}." + ("" if tutto else " Ti avviso un quarto d'ora prima."), f"Noted: {c}, {dillo(w, tutto, lingua, ora)}." + ("" if tutto else " I'll remind you fifteen minutes before."))
        return s + (tt(f" Attenzione: a quell'ora hai già {doppio['cosa']}.", f" Careful: you already have {doppio['cosa']} at that time.") if doppio else "")
    return segna


def giornata(lingua="it", ora=None, a_voce=False):
    """a_voce: detta alla persona; se no in righe, per il cervello"""
    ora = ora or time.time(); it = lingua == "it"; tt = lambda a, b: a if it else b; f = dafare(); o = _elenco(_giorno(ora, 0) if not a_voce else ora - 1800, _giorno(ora, 1), lingua, ora); d = _elenco(_giorno(ora, 1), _giorno(ora, 2), lingua, ora)
    if not a_voce:
        s = _elenco(_giorno(ora, 2), _giorno(ora, 8), lingua, ora); r = [tt("Oggi: ", "Today: ") + o] * bool(o) + [tt("Domani: ", "Tomorrow: ") + d] * bool(d) + [tt("Più avanti: ", "Later: ") + s] * bool(s) + [tt("Da fare: ", "To do: ") + ", ".join(f[:12])] * bool(f)
        return "\n".join("- " + x for x in r)
    h = time.localtime(ora).tm_hour; r = tt("Buongiorno. " if h < 14 else "Eccoci. ", "Good morning. " if h < 12 else "Here we are. ")
    r += (tt("In agenda: ", "On your calendar: ") + o + ". ") if o else tt("Oggi l'agenda è libera. ", "Your calendar is clear today. ")
    if f: r += tt(f"Da fare {'resta' if len(f) == 1 else 'restano'} ", "Still to do: ") + ", ".join(f[:4]) + (tt(f" e altre {len(f) - 4}", f" and {len(f) - 4} more") if len(f) > 4 else "") + ". "
    return (r + ((tt("Domani: ", "Tomorrow: ") + re.sub(r"\b(?:domani|tomorrow) (?=alle|all'|at)", "", d) + ".") if d else "")).strip()
