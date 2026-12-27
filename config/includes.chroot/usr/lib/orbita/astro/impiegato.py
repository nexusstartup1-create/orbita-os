"""Come lavora Astro quando gli si dà un incarico d'ufficio.  Sempre le stesse fasi, come chi quel lavoro lo sa fare:
  1. il fascicolo   legge la voce, quelle collegate e qualche sito serio; mette da parte dati, tabelle e foto con la loro didascalia
  2. la scaletta    sceglie i capitoli che contano
  3. la stesura     ogni riga nasce da UNA frase numerata del fascicolo, e se lo ricorda
  4. la revisione   numeri, nomi e senso si confrontano con quella frase; quello che non torna si butta, e al suo posto va la frase vera
  5. la consegna    un file che si apre e si modifica, con le fonti, le note e gli autori delle foto
L'intelligenza sceglie e accorcia: i fatti non li mette mai lei.  Senza intelligenza si fa lo stesso, con le frasi così come sono."""
import concurrent.futures, datetime, os, re, tempfile, threading, time, urllib.parse

R = D = X = W = None                                                       # ricerca, diapositive, foglio, documento: li mette lavori.py
class Fermo(Exception): """l'ha fermato chi usa il computer"""
class Male(Exception): """(frase, con che cosa): non si può fare, e si sa perché"""


# ── quello che si può dire davvero ──
def _numeri(t): return set(re.findall(r"\d+|[⁰¹²³⁴-⁹]+", re.sub(r"(?<=\d)[.  \u00a0](?=\d{3}\b)", "", t.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")))))
_ROM = re.compile(r"\b[IVXLC]{2,}\b")


def vero(riga, fonte):
    """i numeri e i nomi propri della riga ci sono tutti nella fonte?"""
    f = fonte.lower()
    if _numeri(riga) - _numeri(fonte) or set(_ROM.findall(riga)) - set(_ROM.findall(fonte)): return False
    nomi = [w for i, w in enumerate(re.findall(r"[^\W\d_]+", riga)) if i and w[0].isupper() and len(w) > 3]
    return all(w.lower()[:max(4, len(w) - 2)] in f for w in nomi)


_FRASE = re.compile(r"(?<!\bn\.)(?<!\bart\.)(?<!\bnn\.)(?<!\bpag\.)(?<!\bca\.)(?<!\bNo\.)(?<!\bSt\.)(?<!\bdott\.)(?<!\bsec\.)(?<=[a-zà-ÿ0-9»\")\]][.!?])\s+(?=[A-ZÀ-Ý«\"0-9])")
def frasi(t): return [x.strip() for x in _FRASE.split(t) if x.strip()]
_PIENE = lambda t: {w[:5] for w in re.findall(r"[^\W_]+", t.lower()) if len(w) > 3 or w.isdigit()}


def fedele(riga, testi, tema=""):
    """viene da una frase (o da due vicine) della pagina?  Se mescola pezzi lontani può dire una cosa falsa con parole vere"""
    q = _PIENE(riga) - _PIENE(tema); f = [_PIENE(x) for p in testi for x in frasi(p)]
    return not q or max((len(q & (a | b)) for a, b in zip(f, f[1:] + [set()])), default=0) / len(q) >= .74


_NO = re.compile(r"\b(?:non|mai|nessun\w*|senza|né|not|never|no|none|without|nor)\b|n't", re.I)
_APPESA = re.compile(r"^(?:e|ed|ma|però|inoltre|infatti|tuttavia|quindi|così|egli|ella|ess[oaei]|quest[oaei]|tale|tali|quest'|ciò|anche|qui|lì|and|but|however|moreover|he|she|it|they|la coppia|i due|le due|il primo|la prima|al suo|alla sua|nel suo|nella sua|il suo|la sua|i suoi|le sue|dal suo|his|her|its|their|this|these|that|those|here|thus|so)\b", re.I)


def leggibile(x, massimo=190):
    """una frase della pagina che si capisce anche da sola"""
    x = re.sub(r"\s*\([^()]{0,160}\)", "", x).strip(); x = re.sub(r"\s+([,.;:])", r"\1", x)
    return x if 40 <= len(x) <= massimo and x[-1] in ".!?" and x.count("«") == x.count("»") and x.count('"') % 2 == 0 and x.count("(") == x.count(")") and not orfana(x) else ""


def _corte(testi, quante=3, massimo=190):
    """senza intelligenza: le frasi della pagina così come sono, una per paragrafo"""
    v = []
    for p in testi:
        for x in map(lambda y: leggibile(y, massimo), frasi(p)):
            if x and x not in v: v.append(x); break
        if len(v) >= quante: break
    if v or not testi: return v
    t = testi[0][:massimo]; i = t.rfind(", "); return [t[:i] + "." if i > 60 else t.rsplit(" ", 1)[0] + "…"]


# ── 1. il fascicolo ──
def fascicolo(tema, lingua, cerca, passo, via, inglese=True):
    """{voce, siti, capitoli: [{titolo, testo: [(paragrafo, fonte)], figure}]}; una fonte è (nome, indirizzo)"""
    passo("Leggo di «%1»", tema, .03); v = None
    def quale(o):                                                               # una parola, tanti significati: quello a cui penserebbe chiunque
        r = inglese and inglese((f"Una persona chiede una presentazione su un argomento. Quale di queste voci intende quasi di sicuro? Di solito il significato più comune e più conosciuto. Rispondi SOLO con il numero." if lingua == "it" else "Someone asks for a presentation on a topic. Which of these entries do they almost certainly mean? Usually the most common, best known meaning. Answer ONLY with the number."),
                                tema + "\n" + "\n".join(f"{i}. {b}" for i, (_, b) in enumerate(o, 1)), 6) or ""
        m = re.search(r"\d+", r); return int(m[0]) - 1 if m and 0 < int(m[0]) <= len(o) else 0
    try:
        v = R.wikipedia(tema, lingua, quale)
        if not v and lingua != "en" and inglese: v = R.wikipedia(tema, "en", quale)          # si legge in inglese, si scrive nella lingua di chi chiede
    except R.Niente as x: caduta = x
    else: caduta = None
    if v:                                                                       # le didascalie della scheda finite in cima («An image of…»): la voce comincia dalla definizione
        w = v["intro"]["testo"]; r = R._radici(v["titolo"]); defin = lambda x: bool(re.search(r"\b(?:è|sono|fu|furono|era|erano|is|are|was|were)\b", frasi(x)[0]) if frasi(x) else False)
        k = next((i for i, x in enumerate(w[:5]) if defin(x) and r & R._radici(x[:160])), 0); w[:k] = [x for x in w[:k] if defin(x)]
    siti = []
    if cerca:
        passo("Confronto con altri siti", "", .07)
        try: siti = R.dai_siti(cerca(tema) or [], tema, 3, via)
        except R.Niente: pass
    if not v and not siti:
        if caduta: raise Male("Internet non risponde: riprova fra poco.", "")
        raise Male("Non ho trovato abbastanza su «%1»", tema)
    cap = []; it = lingua == "it"
    if v:
        base = lambda s: ("Wikipedia, " + v["titolo"] + (f" · {s['titolo']}" if s["titolo"] else ""), v["url"] + ("#" + urllib.parse.quote(s["titolo"].replace(" ", "_")) if s["titolo"] else ""))
        cap = [{"titolo": s["titolo"], "testo": [(p, base(s)) for p in s["testo"]], "figure": s["figure"], "dettaglio": s.get("dettaglio", [])} for s in [v["intro"]] + v["sezioni"]]
    else: v = {"titolo": tema[:1].upper() + tema[1:], "url": siti[0]["url"], "lingua": lingua, "figura": "", "inglese": "", "categoria": "", "scheda": [], "tabelle": [t for s in siti for t in s["tabelle"]], "quanto": 0, "solo_siti": True}
    if v.get("quanto", 1) < .67:                                            # la voce è più larga della domanda: quello che serve sta nei siti trovati
        vuole = R._radici(tema); extra = []
        for s in siti:
            p = [x for x in s["testo"] if len(R._radici(x) & vuole) >= min(2, len(vuole))]
            p = p if sum(map(len, p)) > 700 else s["testo"] if not cap else []
            if p: extra.append({"titolo": re.split(r"\s[|\-–—]\s", s["titolo"])[0] or s["nome"], "testo": [(x, (s["nome"], s["url"])) for x in p[:16]], "figure": [], "dettaglio": [], "sito": True})
        if not cap and extra: cap = [{**extra[0], "titolo": "", "testo": extra[0]["testo"][:4]}] + ([{**extra[0], "testo": extra[0]["testo"][4:]}] if len(extra[0]["testo"]) > 6 else []) + extra[1:]
        elif cap: cap[1:1] = extra
        if v.get("solo_siti") or extra: v = {**v, "titolo": tema[:1].upper() + tema[1:]}
    if not cap: raise Male("Non ho trovato abbastanza su «%1»", tema)
    v["pagina"] = v["titolo"]; t = re.sub(r"\s*\([^()]*\)$", "", v["titolo"])               # in copertina le parole di chi chiede: «Gatti», non «Felis silvestris catus»; «Calcio», non «Calcio (sport)»
    if not R._radici(t) & R._radici(tema): t = re.sub(r"^(?:il|lo|la|i|gli|le|the) |^l['’]", "", tema, flags=re.I)
    v["titolo"] = t[:1].upper() + t[1:]
    return {"voce": v, "siti": siti, "capitoli": cap, "tema": tema}


def approfondisci(cap, lingua, via, quante=4):
    """le voci che la pagina stessa indica per saperne di più: danno testo ai capitoli magri e foto a tutti"""
    n = 0
    for c in cap:
        if n >= quante or via(): break
        if not c["dettaglio"]: continue
        try: d = R.voce(c["dettaglio"][0], lingua)
        except R.Niente: break
        n += 1
        if not d: continue
        c["altre"] = ([{"file": d["figura"], "dice": "", "da": d["titolo"]}] if d["figura"] else []) + [f for s in [d["intro"]] + d["sezioni"][:4] for f in s["figure"][:3]]
        p = [(p, ("Wikipedia, " + d["titolo"], d["url"])) for p in d["intro"]["testo"][:3]]; c["tabelle"] = d["tabelle"]
        c["testo"] = p + c["testo"] if len(R._radici(c["titolo"]) & R._radici(d["titolo"])) else c["testo"] + p


def numerate(cap, massimo=3000):
    """le frasi del capitolo da cui si può partire: la prima di ogni paragrafo, poi le seconde… finché ci stanno, rimesse in fila.  [(frase, fonte)]"""
    p = [[(re.sub(r"\s+([,.;:])", r"\1", re.sub(r"\s*\([^()]{0,160}\)", "", x)), f) for x in frasi(t) if 35 < len(x) < 420 and not x[0].islower() and not _GUIDA.search(x)] for t, f in cap["testo"]]; v = []; tot = 0
    for k in range(12):
        for i, q in enumerate(p):
            if k < len(q) and tot + len(q[k][0]) <= massimo: v.append((i, k, q[k])); tot += len(q[k][0])
    return [x for _, _, x in sorted(v, key=lambda y: y[:2])]


# ── 3. la stesura ──
STILE = {"it": "Sei un impiegato d'ufficio molto preciso. Lavori SOLO con le frasi numerate che ti do: vengono da fonti controllate. Non aggiungi mai niente di tuo.",
         "en": "You are a very precise office worker. You work ONLY with the numbered sentences I give you: they come from checked sources. You never add anything of your own."}
SCEGLI = {"it": "Sei un insegnante che prepara una lezione. Dalle frasi numerate scegli le {n} indispensabili per capire l'argomento: definizioni, cause, svolte, risultati, numeri importanti. Scarta aneddoti, dettagli e citazioni. Rispondi SOLO con {n} numeri separati da virgole.",
          "en": "You are a teacher preparing a lesson. From the numbered sentences pick the {n} that are essential to understand the topic: definitions, causes, turning points, results, important figures. Skip anecdotes, details and quotes. Answer ONLY with {n} numbers separated by commas."}
DIA = {"it": STILE["it"] + """
Prepara una diapositiva. Prima riga: «TITOLO: » e 2-6 parole che dicono di cosa parla. Poi una riga per OGNI frase, fatta così: [numero della frase] testo.
Il testo riscrive quella frase in 8-18 parole: completo, con il soggetto detto per nome, con la data, il luogo o il numero se ci sono. Niente opinioni.
Esempio
2. La torre, alta 330 metri, fu costruita da Gustave Eiffel per l'Esposizione universale del 1889.
5. All'inizio molti artisti la criticarono aspramente, giudicandola inutile.
Risposta
TITOLO: La nascita della torre
[2] Gustave Eiffel costruì la torre, alta 330 metri, per l'Esposizione universale del 1889.
[5] All'inizio molti artisti criticarono aspramente la torre.""",
       "en": STILE["en"] + """
Prepare one slide. First line: "TITLE: " and 2-6 words saying what it is about. Then one line for EACH sentence, like this: [sentence number] text.
The text rewrites that sentence in 8-18 words: complete, naming its subject, with the date, place or figure if there is one. No opinions.
Example
2. The tower, 330 metres tall, was built by Gustave Eiffel for the 1889 World's Fair.
5. At first many artists criticised it harshly, calling it useless.
Answer
TITLE: The birth of the tower
[2] Gustave Eiffel built the tower, 330 metres tall, for the 1889 World's Fair.
[5] At first many artists criticised the tower harshly."""}
PROSA = {"it": STILE["it"] + """
Scrivi il capitolo di una relazione in bell'italiano, chiaro e scorrevole: una frase per OGNI frase numerata, nello stesso ordine. Ogni frase sta su una riga e comincia con il numero della frase da cui viene: [3] testo.
Ogni frase riscrive con parole tue UNA sola frase numerata, in 12-30 parole, con nomi, date e numeri identici e il soggetto chiaro. Niente titoli, elenchi o opinioni.""",
         "en": STILE["en"] + """
Write one chapter of a report, clear and flowing: one sentence for EACH numbered sentence, in the same order. Each sentence is on its own line and starts with the number of the sentence it comes from: [3] text.
Each sentence rewrites ONE numbered sentence in your own words, 12-30 words, with identical names, dates and figures. No headings, lists or opinions."""}
REVISIONE = {"it": "Sei un revisore severo. Per ogni coppia dimmi se la RIGA dice solo cose scritte nella FONTE, con gli stessi protagonisti e lo stesso senso. Rispondi solo con il numero e SI oppure NO, uno per riga.",
             "en": "You are a strict proofreader. For each pair tell me whether the LINE only says things written in the SOURCE, with the same people and the same meaning. Answer only with the number and YES or NO, one per line."}


_GUIDA = re.compile(r"guida completa|(?:in|di) quest[oa] (?:articolo|guida|pagina|post|approfondimento)|present[ei] (?:relazione|articolo|guida)|continua a leggere|leggi anche|scopri|clicca|in this (?:article|guide|post)|read more|click", re.I)      # parlano della pagina, non dell'argomento
_VERBI = re.compile(r"\b\w{2,}(?:ò|ì|arono|irono|erono|ettero|vano|sero|ed)\b", re.I)


def _di_troppo(t, fonte):
    """«La madre di Baracca cedette una Ferrari a Enzo Ferrari»: nella fonte Ferrari c'è una volta sola, ed è la persona.  Un nome non si può usare più volte che nella fonte, né mettergli davanti un articolo che la fonte non ha"""
    w = [x for x in re.findall(r"[^\W\d_]+", t) if x[0].isupper() and len(x) > 3]; f = fonte.lower()
    return any(w.count(x) > max(1, len(re.findall(rf"\b{re.escape(x.lower())}\b", f))) for x in set(w)) or any(not re.search(rf"\b{re.escape(m.lower())}\b", f) for m in re.findall(r"\b(?:una?|uno|an?) (?-i:[A-ZÀ-Ý])[^\W\d_]{3,}|\bun['’][A-ZÀ-Ý][^\W\d_]{3,}", t))


def _da_dove(t, n, fr, tema):
    """la frase da cui viene la riga: quella che dice lei, se torna; se no quella che le somiglia di più. None se non torna con nessuna"""
    q = _PIENE(t) - _PIENE(tema)
    def va(i):
        f = fr[i][0]; vicine = " ".join(x[0] for x in fr[max(0, i - 1):i + 1]) if _APPESA.match(f) else f; basso = vicine.lower()      # solo la sua frase; quella prima serve quando comincia con «egli», «questo»…
        capo = next((w for w in re.findall(r"[^\W\d_]{4,}", t)), "")                     # «le forze, comandate dall'arciduca, accettarono»: non ha accettato l'arciduca
        if capo and re.search(rf",\s*[^\W\d_]+[aeio]?\s+(?:da|dal|dall['’]|dallo|dalla|dai|dagli|dalle|by(?: the)?)\s*{re.escape(capo)}", f, re.I): return False
        return vero(t, vicine + " " + tema) and not _di_troppo(t, vicine) and (not q or len(q & _PIENE(vicine)) / len(q) >= .7) and all(x.lower()[:max(3, len(x) - 4)][:5] in basso for x in _VERBI.findall(t)) and bool(_NO.search(t)) <= bool(_NO.search(vicine)) and not (_NO.search(f) and not _NO.search(t) and len(q & _PIENE(f)) / max(1, len(_PIENE(f))) > .6)
    if n is not None and 0 < n <= len(fr) and va(n - 1): return n - 1
    k = max(range(len(fr)), key=lambda i: len(q & _PIENE(fr[i][0])), default=None)
    return k if k is not None and va(k) else None


_ORFANA = re.compile(r"^(?:fu|furono|era|erano|venne|vennero|è|sono|ebbe|fece|divenne|morì|nacque|was|were|became)\b|\b(?:in simili|quest'ultim[oa]|quest[ei] ultim[ei]|the latter)\b|"
                     r"^(?:la battaglia|l'offensiva|lo scontro|l'evento|gli eventi|il trattato|l'accordo|l'annessione|l'episodio|la vicenda|la decisione|l'opera|il progetto|l'attacco|la proposta|la legge|the (?:battle|event|treaty|offensive|attack|agreement|decision|proposal)) (?!d(?:i|el|ello|ella|ei|egli|elle|ell')\b|of\b|(?-i:[A-Z]))", re.I)


def orfana(t):
    """una frase che da sola non si capisce: «Quest'ultimo rimase inattuato», «La battaglia si concluse il 6 dicembre»"""
    return bool(_APPESA.match(t) or _ORFANA.search(t))


def scegli(chiedi, tema, nome, fr, n, via, lingua):
    """gli indici delle frasi che contano, nell'ordine della pagina.  Scegliere e scrivere insieme a un modello piccolo riesce male: prima una cosa, poi l'altra"""
    if len(fr) <= n or not chiedi: return list(range(len(fr)))[:n]
    corte = [i for i, x in enumerate(fr) if len(x[0]) <= 230 and not (orfana(x[0]) and len(fr) > n + 2)]; fr = [x if i in corte or len(corte) < n + 2 else ("…",) for i, x in enumerate(fr)]      # nelle frasi lunghissime un modello piccolo confonde chi ha fatto cosa
    r = chiedi(SCEGLI[lingua].replace("{n}", str(n)), (f"Argomento: {tema}. Capitolo: {nome}.\n\n" if lingua == "it" else f"Topic: {tema}. Chapter: {nome}.\n\n") + "\n".join(f"{i}. {x[0]}" for i, x in enumerate(fr, 1) if x[0] != "…"), 6 * n) or ""
    if via(): raise Fermo
    k = [int(x) - 1 for x in dict.fromkeys(re.findall(r"\d+", r)) if 0 < int(x) <= len(fr) and fr[int(x) - 1][0] != "…"][:n]
    for i in range(len(fr)):
        if len(k) >= min(n, 3): break
        if i not in k and fr[i][0] != "…": k.append(i)
    return sorted(k)


def scrivi_da(chiedi, consegna, tema, nome, fr, quanto, via, lingua, chi="", quali=None, massimo=240, minimo=18):
    """(titolo proposto, [(riga, indice della frase)]), già controllate"""
    if not chiedi or not fr: return "", []
    r = chiedi(consegna + (((" Il pubblico: " if lingua == "it" else " The audience: ") + chi + (": parole semplici." if lingua == "it" else ": simple words.")) if chi else ""),
               (f"Argomento: {tema}. Capitolo: {nome}.\n\n" if lingua == "it" else f"Topic: {tema}. Chapter: {nome}.\n\n") + "\n".join(f"{i}. {x[0]}" for i, x in enumerate(fr, 1) if quali is None or i - 1 in quali), quanto) or ""
    if via(): raise Fermo
    tit = ""; v = []
    for l in r.splitlines():
        l = l.strip(); m = re.match(r"(?:TITOLO|TITLE)\s*:\s*(.+)", l, re.I)
        if m: tit = m[1].strip(" .«»\"*"); continue
        m = re.match(r"(?:[-•*]\s*)?\[?(\d{1,3})\]?[.):]?\s*(.+)$", l); t = (m[2] if m else l).replace("**", "").strip(" -•"); t = re.sub(r"\s*\[\d+\]", "", t)
        if not minimo < len(t) < massimo or t[-1] not in ".!?": continue
        i = _da_dove(t, int(m[1]) if m else None, fr, tema + " " + nome)
        if i is not None and i not in [k for _, k in v] and t not in [x for x, _ in v]: v.append((t[:1].upper() + t[1:], i))
    if tit and not (3 < len(tit) < 60 and vero("x " + tit, " ".join(x[0] for x in fr) + " " + tema + " " + nome)): tit = ""
    v = rivedi(chiedi, v, fr, via, lingua); reggono = [x for k, x in enumerate(v) if not orfana(x[0]) or k and v[k - 1][1] == x[1] - 1]      # «Quest'ultimo…» resta solo subito dopo la sua frase
    return tit, reggono if len(reggono) >= min(2, len(v)) else v


def rivedi(chiedi, v, fr, via, lingua):
    """4. il revisore: rilegge ogni riga accanto alla sua frase"""
    if not v: return v
    a, b = ("FONTE", "RIGA") if lingua == "it" else ("SOURCE", "LINE")
    r = chiedi(REVISIONE[lingua], "\n".join(f"{n}. {a}: {(fr[i - 1][0] + ' ') if i and _APPESA.match(fr[i][0]) else ''}{fr[i][0]}\n   {b}: {t}" for n, (t, i) in enumerate(v, 1)), 8 * len(v) + 8) or ""
    if via(): raise Fermo
    no = {int(n) for n, x in re.findall(r"(\d+)\W{0,4}(NO|SI|SÌ|YES)\b", r, re.I) if x.upper() == "NO"}
    return [x for n, x in enumerate(v, 1) if n not in no] if len(no) < len(v) or len(v) < 3 else v[:2]


def completa(v, fr, quante):
    """se le righe buone sono poche si aggiungono frasi della fonte, com'è scritta, che dicono altro"""
    for i, (f, _) in enumerate(fr):
        if len(v) >= quante: break
        x = "" if orfana(f) else leggibile(f, 170)
        if x and i not in [k for _, k in v] and not any(len(_PIENE(x) & _PIENE(y)) >= .4 * min(len(_PIENE(x)), len(_PIENE(y)) or 1) for y, _ in v): v.append((x, i))
    return sorted(v, key=lambda y: y[1])


def conferme(riga, siti):
    """gli altri siti che dicono la stessa cosa, con gli stessi numeri"""
    n = _numeri(riga); q = _PIENE(riga)
    return [(s["nome"], s["url"]) for s in siti if n and q and any(n <= _numeri(x) and len(q & _PIENE(x)) >= len(q) * .5 for p in s["testo"] for x in frasi(p))]


# ── 2. la scaletta ──
def scaletta(chiedi, titolo, cap, n, lingua):
    """quali capitoli contano, nell'ordine della pagina"""
    utili = [c for c in cap if not re.match(r"(?:etimologia|il nome|nome|terminologia|origine del nome|toponim|etymology|name|terminology|onorificenze|discendenza|ascendenza|filmografia|influenza culturale|nella cultura|in popular culture)", c["titolo"], re.I)]; cap = utili if len(utili) >= min(n, 3) else cap
    if len(cap) <= n: return cap
    presi = [i for i, c in enumerate(cap) if c.get("sito")][:max(1, n // 2)]
    if chiedi:
        r = chiedi(f"Scegli i {n} capitoli più importanti per raccontare l'argomento dall'inizio alla fine a chi non lo conosce. Rispondi SOLO con {n} numeri separati da virgole." if lingua == "it" else f"Pick the {n} most important chapters to tell the whole topic from start to end to someone new to it. Answer ONLY with {n} numbers separated by commas.",
                   titolo + "\n" + "\n".join(f"{i}. {x['titolo']}" for i, x in enumerate(cap[:60], 1)), 60) or ""
        presi += [int(x) - 1 for x in re.findall(r"\d+", r) if 0 < int(x) <= len(cap)]
    presi = list(dict.fromkeys(presi))[:n]
    for i in sorted(range(len(cap)), key=lambda i: -min(6000, sum(len(p) for p, _ in cap[i]["testo"])) - 1500 * bool(cap[i]["figure"])):
        if len(presi) >= n: break
        if i not in presi: presi.append(i)
    return [cap[i] for i in sorted(presi)]


ANNO = re.compile(r"\b(\d{1,4}) (a\. ?C\.|BC)|\b(1\d{3}|20[0-4]\d)\b")
def _anno(t): m = ANNO.search(t); return (-int(m[1]) if m[1] else int(m[3])) if m else None
DATE = {"it": STILE["it"] + "\nPrepara una linea del tempo. Per OGNI frase numerata scrivi una riga fatta così: [numero della frase] che cosa accadde in quell'anno, in 5-12 parole, con il soggetto detto per nome e SENZA scrivere la data.",
        "en": STILE["en"] + "\nPrepare a timeline. For EACH numbered sentence write one line like this: [sentence number] what happened that year, in 5-12 words, naming its subject and WITHOUT the date."}


def _intero(t, anno):
    """«grazie al plebiscito del»: se tolto l'anno la riga resta appesa, l'anno ci torna"""
    return t + f" {abs(anno)}" if re.search(r"\s(?:di|del|dello|della|dell['’]|dal|dalla|nel|nella|al|in|a|il|la|e|of|the|in|by|to|and)$", t, re.I) else t


def linea(chiedi, tema, cap, via, lingua):
    """[(anno, che cosa, fonte)] se l'argomento è una storia; se no [].  L'anno lo mette il programma, non l'intelligenza"""
    q = R._radici(tema); anni = {}
    for c in cap:
        for p, f in c["testo"]:
            for x in frasi(p):
                m = ANNO.search(x[:90]); a = _anno(x); sua = bool(q & R._radici(x))
                if m and 40 < len(x) < 230 and len(ANNO.findall(x)) == 1 and not _APPESA.match(x) and (a not in anni or sua and not anni[a][0]): anni[a] = (sua, (re.sub(r"\s*\([^()]*\)", "", x), f, a, m[0]))
    fr = [x for sua, x in anni.values() if sua]; fr = fr if len(fr) > 8 else [x for _, x in anni.values()]
    if len(fr) < 9 or not chiedi: return []
    fr.sort(key=lambda x: x[2]); fr = fr if len(fr) <= 20 else [fr[round(i * (len(fr) - 1) / 19)] for i in range(20)]; f2 = [x[:2] for x in fr]
    k = scegli(chiedi, tema, "le date più importanti" if lingua == "it" else "the most important dates", f2, 6, via, lingua); _, v = scrivi_da(chiedi, DATE[lingua], tema, "", f2, 200, via, lingua, quali=k, massimo=120, minimo=12)
    v = [(re.sub(rf"^(?:Nel|In|Il|On|Dal)?\s*[^,:]{{0,16}}\b{abs(fr[i][2])}\b[,:]?\s*", "", re.sub(rf"[,\s]+(?:(?:il|l'|nel|in|on|dal|the)\s*)?(?:\d{{1,2}}(?:°|º)?\s+)?(?:(?!di\b|del\b)\w+\s+)?(?:del\s+)?{abs(fr[i][2])}\.?$", "", t)).rstrip("."), i) for t, i in v]; o = sorted(((fr[i][3], _intero(t[:1].upper() + t[1:], fr[i][2]), fr[i][1]) for t, i in v if len(t) > 10), key=lambda x: _anno(x[0])); return o[:6] if len(o) >= 4 else []


def dati_scheda(v):
    """le righe della scheda che dicono qualcosa a chi ascolta"""
    r = [(a, b) for a, b in v["scheda"] if not re.search(r"predecess|success|gruppo|\bcas\b|einecs|pubchem|drugbank|smiles|chebi|chembl|inchi|\bcodice\b|\bisin\b|\bisbn\b|prefisso|targa|controllat|nome completo|soprannom|didascal|immagine|precedut|seguit|casus|preceded|followed|native name|lingua originale|^(?:dominio|domain|kingdom|clad[eo]|(?:sotto|super|infra|sub)?(?:regno|phylum|classe|ordine|famiglia|sottofamiglia|trib[uù]|genere|specie|class|order|family|genus|species))$", a, re.I) and len(b) <= 74]
    return sorted(r, key=lambda x: not re.search(r"\d", x[1]))[:6] if len(r) >= 4 else []


def dati_grafico(tab, lingua, righe=8):
    """la prima tabella che si capisce anche disegnata: {tipo, titolo, nomi, serie, num}"""
    for t in tab:
        o = R.ordina_tabella(t, lingua); g = o and R.da_grafico(o)
        if not g or not o["titolo"] or not 4 <= len(o["righe"]) <= 400: continue
        n, k = g; r = [(x[n], x[k]) for x in o["righe"] if x[k] is not None and x[n] not in (None, "")]; c = o["colonne"][k]; anni = o["colonne"][n]["anno"]
        r = sorted(r)[-14:] if anni else sorted(r, key=lambda x: -x[1])[:righe]
        if len(r) < 4 or max(abs(x[1]) for x in r) == 0: continue
        tit = o["titolo"] if c["nome"].lower() in o["titolo"].lower() else f"{o['titolo']}: {c['nome'][:1].lower() + c['nome'][1:]}"
        return {"tipo": "linea" if anni and len(r) > 6 else "colonne" if anni else "barre", "titolo": tit[:80], "nomi": [str(int(x[0])) if anni else str(x[0])[:30] for x in r], "serie": [(c["nome"], [x[1] / (100 if c["perc"] else 1) for x in r])], "num": "0.0%" if c["perc"] else "#,##0" if all(x[1] == int(x[1]) for x in r) else "#,##0.0"}
    return None


# ── le foto: solo quelle che si sa che cosa mostrano ──
SEGNI = re.compile(r"\bISO[ _]?7010|\bicon|pictogram|\blogo\b|\bsign\b|\bflag|bandiera|coat[ _]of[ _]arms|stemma|symbol|question[ _]book|disambig|wiki|\blocator|location[ _]map|blank[ _]map", re.I)
_stessa = lambda n: re.sub(r"[\W_]+", "", re.sub(r"\.\w{3,4}$|[ _(-]+(?:crop(?:ped)?|max|res|hi-?res|edit(?:ed)?|restored|version|retouched|\d+px)\b", "", n.lower()))[:24]                      # la stessa opera caricata due volte


def scegli_foto(f, cap, testi):
    """(copertina, [una foto o None per capitolo]).  Prima quelle del capitolo, poi quelle della voce che lo approfondisce, poi quelle della pagina che parlano delle stesse cose; una foto a caso mai"""
    v = f["voce"]; tema = R._radici(v["titolo"] + " " + f["tema"]); anche = tema | R._radici(v["inglese"] or ""); C = []; dice = {}
    def metti(file, didasc, k, peso):
        if file and not SEGNI.search(file): C.append((file, k, peso - (0 if didasc or k is None or k < 0 else 2))); didasc and len(didasc) > len(dice.get(file, "")) and dice.__setitem__(file, didasc)
    metti(v["figura"], "", -1, 0)
    for k, c in enumerate(cap):
        for x in c["figure"][:8]: metti(x["file"], x["dice"], k, 3)
        for x in c.get("altre", [])[:6]: metti(x["file"], x["dice"] or x.get("da", ""), k, 2.4 if x["dice"] else 3.8)
    for c in f["capitoli"]:
        for x in c["figure"][:4]: metti(x["file"], x["dice"], None, .6)
    try: S = R.schede([x[0] for x in C][:80])
    except R.Niente: S = {}
    if sum(any(x[0] in S and x[1] == k for x in C) for k in range(len(cap))) < len(cap) * .8:        # poche: la raccolta di Commons e la voce inglese
        for prendi in ((lambda: R.della_categoria(v["categoria"])) if v["categoria"] else None, (lambda: R.cerca_immagini(v["inglese"] or v["titolo"], 12)) if not v.get("solo_siti") else (lambda: R.cerca_immagini(f["tema"], 10))):
            if not prendi: continue
            try: a = prendi()
            except R.Niente: continue
            for x in a:
                if x["nome"] not in S and not x["png"] and not SEGNI.search(x["nome"]): S[x["nome"]] = x; C.append((x["nome"], None, .5))
            if len(a) > 8: break
    if not S: return None, [None] * len(cap)
    for n in [n for n in S if len(dice.get(n, "")) < 12 and not R._radici(re.sub(r"[_\-.()\d]", " ", n)) & anche]: del S[n]      # né didascalia né nome dicono che c'entra: fuori
    for n, x in S.items(): x["didascalia"] = re.sub(r"\s+", " ", dice.get(n, "")).strip(); x["didascalia"] = x["didascalia"] if len(x["didascalia"]) <= 150 else x["didascalia"][:147].rsplit(" ", 1)[0].rstrip(" ,;:(") + "…"
    cop = S.get(v["figura"]) if not SEGNI.search(v["figura"] or "logo") else None
    if cop is None or cop["png"]:                                                # la voce non ha una foto sua: la più vicina al titolo, non la prima che capita
        buone = [n for n in S if not S[n]["png"] and S[n]["largo"] / S[n]["alto"] < 2]; titolo = R._radici(v["titolo"]) | R._radici(v["inglese"] or "")
        vicina = max(buone, key=lambda n: len(R._radici(dice.get(n, "") + " " + re.sub(r"[_\-.()\d]", " ", n)) & titolo), default=None)
        if vicina and R._radici(dice.get(vicina, "") + " " + re.sub(r"[_\-.()\d]", " ", vicina)) & titolo: cop = S[vicina]
    if cop is None or cop["png"]: cop = next((S[x[0]] for x in C if x[0] in S and not S[x[0]]["png"] and S[x[0]]["largo"] / S[x[0]]["alto"] < 2), cop)
    usate = {_stessa(cop["nome"])} if cop else set(); scelte = [None] * len(cap); voti = []
    for file, k, peso in C:
        if file not in S or cop is S[file]: continue
        q = R._radici(dice.get(file, "") + " " + re.sub(r"[_\-.()\d]", " ", file) + " " + ("" if dice.get(file) else S[file]["dice"][:160]))
        for j, t in enumerate(testi):
            if k is not None and k != j: continue
            in_comune = len((q & R._radici(t)) - tema); voti.append((peso + .5 * min(4, in_comune) - (1.1 if S[file]["png"] else 0) - (.8 if S[file]["largo"] / S[file]["alto"] > 2.3 else 0), k is None and not in_comune, j, file))
    for solo_certe in (True, False):
        for p, vaga, j, file in sorted(voti, key=lambda x: -x[0]):
            if scelte[j] or _stessa(file) in usate or solo_certe and vaga: continue
            scelte[j] = S[file]; usate.add(_stessa(file))
    return cop, scelte


def scarica(foto, tmp, via):
    basta = time.monotonic() + 60                                               # con la rete lenta meglio qualche foto in meno che un lavoro che non arriva
    def una(x):
        i, x = x
        if not x or x.get("file") or via() or time.monotonic() > basta: return
        p = os.path.join(tmp, str(i))
        try:
            b = R.prendi(x["url"], 20, 12_000_000)[0]
            if not (b[:3] == b"\xff\xd8\xff" or b[:4] == b"\x89PNG"): return
            with open(p, "wb") as o: o.write(b)
            x["png"] = b[:4] == b"\x89PNG"; x["file"] = p
        except (R.Niente, OSError): pass
    with concurrent.futures.ThreadPoolExecutor(3) as e: list(e.map(una, enumerate(foto)))
    return [x if x and x.get("file") else None for x in foto]


def _pagine(v):
    """le fonti senza ripetere la stessa pagina per ogni suo capitolo"""
    o = {}
    for a, u in v: o.setdefault(u.split("#")[0], a.split(" · ")[0])
    return [(a, u) for u, a in o.items()]


def crediti(foto, lingua):
    v = []
    for x in foto:
        if x: r = (f"{'Foto' if lingua == 'it' else 'Photo'}: {os.path.splitext(x['nome'])[0][:70]}, {x['autore']} ({x['licenza']}), Wikimedia Commons", x["pagina"]); r in v or v.append(r)
    return v


def nome_libero(cartella, nome, est):
    nome = re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", nome).strip(" .")[:80] or "Astro"; p = os.path.join(cartella, nome + est); i = 2
    while os.path.exists(p): p = os.path.join(cartella, f"{nome} {i}{est}"); i += 1
    return p


def _titolo(proposto, cap, tema):
    t = proposto or cap["titolo"] or tema
    if cap.get("sito") and not proposto and ":" in t: t = t.split(":", 1)[1].strip()                      # i titoli dei siti: «Bullismo: tipi e cause» → «Tipi e cause»
    if cap.get("sito") and len(t) > 48: t = re.split(r"[,;?!]", t)[0]
    return t[:1].upper() + t[1:]
def _passi(di, via):
    def passo(*a):
        if via(): raise Fermo
        di(*a)
    return passo


def _lavora(c, chiedi, di, via, lingua, cerca, quanti, consegna, quanto, righe, tetto, tante):
    """le fasi che presentazione e documento hanno in comune → (fascicolo, capitoli scritti [{titolo, righe: [(testo, frase, fonte)], altro}], capitoli)"""
    passo = _passi(di, via); f = fascicolo(c["con"], lingua, cerca, passo, via, chiedi); v = f["voce"]; it = lingua == "it"
    passo("Scelgo cosa raccontare", "", .13); resto = [x for x in f["capitoli"][1:]]; cap = [{**f["capitoli"][0], "titolo": ""}] + scaletta(chiedi, f["tema"], resto, quanti - 1, lingua)
    passo("Leggo le voci collegate", "", .17); approfondisci(cap[1:], v["lingua"], via); fatto = []
    for i, s in enumerate(cap):
        passo("Scrivo e controllo: %1", f"{i + 1} di {len(cap)}" if it else f"{i + 1} of {len(cap)}", .2 + .6 * i / len(cap)); fr = numerate(s, tetto)
        nome = s["titolo"] or ("In breve" if it else "In short"); k = scegli(chiedi, v["titolo"], nome if s["titolo"] else v["titolo"], fr, tante, via, lingua); k = k if s["titolo"] or 0 in k else [0] + k[:tante - 1]; t, r = scrivi_da(chiedi, consegna, v["titolo"], nome if s["titolo"] else v["titolo"], fr, quanto, via, lingua, c.get("chi", ""), k)
        if not s["titolo"] and 0 not in [i for _, i in r] and fr and leggibile(fr[0][0], 230): r.insert(0, (leggibile(fr[0][0], 230), 0))      # si comincia sempre dicendo che cos'è
        r = completa(r, fr, righe); r = r or [(x, 0) for x in _corte([p for p, _ in s["testo"]])]
        fatto.append({"titolo": _titolo(t if s["titolo"] else "", {**s, "titolo": nome}, v["titolo"]), "righe": [(x, fr[k][0] if fr else x, fr[k][1] if fr else s["testo"][0][1]) for x, k in r], "altro": [x[0] for j, x in enumerate(fr) if j not in [k for _, k in r]][:2], "fr": fr, "usate": [k for _, k in r]})
    ok = [i for i, x in enumerate(fatto) if x["righe"]]; return f, [fatto[i] for i in ok], [cap[i] for i in ok]


def ricorda(chiedi, titolo, fatto, via, lingua, n=3):
    """le cose da tenere a mente: vengono dall'introduzione, che è già il riassunto, senza ripetere la prima diapositiva"""
    a = fatto[0]; resto = [i for i in range(len(a["fr"])) if i not in a["usate"] and not orfana(a["fr"][i][0])]; v = []
    if chiedi and len(resto) >= n:
        fr = [a["fr"][i] for i in resto]; k = scegli(chiedi, titolo, titolo, fr, n, via, lingua); v = [t for t, _ in scrivi_da(chiedi, DIA[lingua], titolo, titolo, fr, 200, via, lingua, quali=k)[1]]
    tutte = [(t, None) for x in fatto[1:] for t, _, _ in x["righe"]]
    if chiedi and len(v) < n and len(tutte) > n: v += [t for t in (tutte[i][0] for i in scegli(chiedi, titolo, titolo, tutte, n - len(v), via, lingua)) if t not in v]
    for x in fatto[1:] + fatto[:1]:                                             # se no, la prima cosa di ogni capitolo
        if len(v) >= n: break
        for t, _, _ in x["righe"][:1]: t in v or v.append(t)
    return v[:n]


def presentazione(c, chiedi, di, via, cartella, lingua="it", cerca=None):
    passo = _passi(di, via); it = lingua == "it"; q = c.get("quante") or 0; n = max(2, q - (q >= 6) - (q >= 8)) if q else 6
    f, fatto, cap = _lavora(c, chiedi, di, via, lingua, cerca, n, DIA[lingua], 230, 3, 3000, 4); v = f["voce"]; siti = f["siti"]
    fatto = [{**x, "righe": x["righe"][:4]} for x in fatto]; passo("Metto in fila date e numeri", "", .8); extra = []
    sch = dati_scheda(v); gr = dati_grafico(v["tabelle"], v["lingua"]) if not c.get("chi") or "bambin" not in c["chi"] else None; li = linea(chiedi, v["titolo"], [x for x in f["capitoli"]], via, lingua) if not q or q >= 6 else []
    fv = [("Wikipedia, " + v["pagina"], v["url"])] if not v.get("solo_siti") else [(siti[0]["nome"], siti[0]["url"])]
    if li: extra.append({"tipo": "linea", "titolo": "Le date da sapere" if it else "Key dates", "date": [(a, t) for a, t, _ in li], "punti": [], "fonti": list(dict.fromkeys(x[2] for x in li))[:2], "note": "\n".join(f"{a}: {t}" for a, t, _ in li)})
    if gr: extra.append({"tipo": "grafico", "titolo": gr["titolo"], "grafico": gr, "punti": [], "fonti": fv, "note": "\n".join(f"{a}: {b:g}" for a, b in zip(gr["nomi"], gr["serie"][0][1]))})
    if sch: extra.append({"tipo": "scheda", "titolo": "La scheda" if it else "At a glance", "dati": sch, "punti": [], "fonti": fv, "note": "\n".join(f"{a}: {b}" for a, b in sch)})
    extra = extra[:1 if q else 3] if not q or q >= 6 else []
    passo("Cerco le immagini giuste", "", .86); cop, foto = scegli_foto(f, cap, [x["titolo"] + " " + " ".join(r[0] for r in x["righe"]) for x in fatto])
    with tempfile.TemporaryDirectory(prefix="astro-") as tmp:
        passo("Scarico le foto", "", .9); cop, *foto = scarica([cop] + foto, tmp, via); passo("Preparo le diapositive", "", .96); dia = []
        for x, g in zip(fatto, foto):
            fo = list(dict.fromkeys(r[2] for r in x["righe"])); cf = [y for r in x["righe"] for y in conferme(r[0], siti)]
            nota = ("DA DIRE, CON LE PAROLE DELLA FONTE\n" if it else "TALKING POINTS, IN THE SOURCE'S WORDS\n") + "\n".join("• " + r[1] for r in x["righe"]) + ("\n\n" + ("PER SAPERNE DI PIÙ\n" if it else "MORE\n") + "\n".join("• " + y for y in x["altro"]) if x["altro"] else "") + ("\n\n" + ("FONTI\n" if it else "SOURCES\n") + "\n".join(f"{a}: {b}" for a, b in dict.fromkeys(fo + cf)))
            dia.append({"titolo": x["titolo"], "punti": [r[0] for r in x["righe"]], "foto": g, "fonti": fo[:2] + [y for y in dict.fromkeys(cf) if y not in fo][:1], "note": nota})
        # la scheda dopo l'inizio, i numeri a metà, le date prima della fine
        for x in extra: dia.insert(1 if x["tipo"] == "scheda" else max(2, len(dia) // 2) if x["tipo"] == "grafico" else len(dia), x)
        if not q or q >= 8: p = ricorda(chiedi, v["titolo"], fatto, via, lingua); dia.append({"tipo": "ricorda", "titolo": "Da ricordare" if it else "To remember", "punti": p, "fonti": [], "note": "\n".join("• " + y for y in p)})
        tutte = _pagine([y for x in dia for y in x["fonti"]]); testi = [((a + (" (CC BY-SA 4.0)" if a.startswith("Wikipedia") else "")), u) for a, u in tutte] + [(s["nome"] + ": " + s["titolo"], s["url"]) for s in siti if s["url"] not in [u for _, u in tutte]]
        sotto = (_corte([re.sub(r"\s*\([^()]*\)", "", f["capitoli"][0]["testo"][0][0])], 1, 150) or [""])[0]
        os.makedirs(cartella, exist_ok=True); passo("Apro Presenta", "", .98)
        return D.scrivi(nome_libero(cartella, v["titolo"], ".pptx"), v["titolo"], sotto, dia, testi + crediti([cop] + foto, lingua), lingua, cop, c.get("stile") or D.adatto(f["capitoli"][0]["testo"][0][0]))


# ── Word ──
def documento(c, chiedi, di, via, cartella, lingua="it", cerca=None):
    if c.get("tipo") == "lettera": return lettera(c, chiedi, di, via, cartella, lingua)
    passo = _passi(di, via); it = lingua == "it"; q = c.get("quante") or 0
    f, fatto, cap = _lavora(c, chiedi, di, via, lingua, cerca, max(3, min(9, q + 1)) if q else 7, PROSA[lingua], 560, 7, 3600, 9); v = f["voce"]; siti = f["siti"]
    passo("Metto in fila date e numeri", "", .82); li = linea(chiedi, v["titolo"], f["capitoli"], via, lingua); sch = dati_scheda(v); punti = ricorda(chiedi, v["titolo"], fatto, via, lingua, 4)
    passo("Cerco le immagini giuste", "", .87); cop, foto = scegli_foto(f, cap, [x["titolo"] + " " + " ".join(r[0] for r in x["righe"]) for x in fatto]); fonti = []; oggi = datetime.date.today().strftime("%d/%m/%Y")
    def cita(a, u): (a, u) in fonti or fonti.append((a, u)); return (a, u)
    with tempfile.TemporaryDirectory(prefix="astro-") as tmp:
        passo("Scarico le foto", "", .91); cop, *foto = scarica([cop] + foto, tmp, via); passo("Impagino il documento", "", .96); P = [("indice",)] + ([("schede", "I dati principali" if it else "Key facts", sch[:6])] if sch else []) + [("sintesi", "In sintesi" if it else "Summary", punti)]
        for x in [cop] + foto:
            if x: x["dice"] = x.get("didascalia", "")
        if cop: cop["dice"] = ""
        for i, (x, g) in enumerate(zip(fatto, foto)):
            r = x["righe"]; blocchi = [r[:1]] + [r[k:k + 3] for k in range(1, len(r), 3)]                                                # la prima frase apre il capitolo, in grande
            if len(blocchi) > 2 and len(blocchi[-1]) == 1: blocchi[-2:] = [blocchi[-2] + blocchi[-1]]
            testi = [(" ".join(z[0] for z in b), [cita(*y) for y in dict.fromkeys([z[2] for z in b] + [y for z in b for y in conferme(z[0], siti)][:1])]) for b in blocchi if b]
            if len(testi) > 1: testi[0] = (testi[0][0], [y for y in testi[0][1] if y not in testi[1][1]])                                    # la stessa fonte due volte di fila: basta una nota
            P.append(("capitolo", v["titolo"] if i == 0 else x["titolo"], g, (g or {}).get("didascalia") or "", testi))
        if li: P += [("date", "Cronologia" if it else "Timeline", [(a, t) for a, t, _ in li])]; [cita(*x[2]) for x in li]
        t = next((o for o in (R.ordina_tabella(y, v["lingua"]) for y in v["tabelle"]) if o and R.da_grafico(o) and 3 <= len(o["righe"]) <= 40), None)
        if t:
            cifra = lambda y, k: "" if y is None else y if isinstance(y, str) else str(int(y)) if t["colonne"][k]["anno"] else (f"{y:,.0f}" if y == int(y) else f"{y:,.2f}").replace(",", "_").replace(".", "," if it else ".").replace("_", "." if it else ",")
            gr = dati_grafico(v["tabelle"], v["lingua"])
            P += [("h1", "I numeri" if it else "The figures")] + ([("grafico", gr)] if gr else []) + [("tabella", t["titolo"], [[z["nome"] for z in t["colonne"][:5]]] + [[cifra(y, k) for k, y in enumerate(z[:5])] for z in (t["righe"][-11:] if t["colonne"][0]["anno"] else t["righe"][:11] if gr else t["righe"][:20])], True), ("p", ("Fonte: " if it else "Source: ") + "Wikipedia, " + v["titolo"] + ".", [cita("Wikipedia, " + v["titolo"], v["url"])], True)]
        P += [("salto",), ("h1", "Fonti" if it else "Sources"), ("p", f"Consultate il {oggi}. I testi di Wikipedia hanno licenza CC BY-SA 4.0. Relazione preparata da Astro: rileggila prima di consegnarla." if it else f"Accessed on {oggi}. Wikipedia texts are licensed CC BY-SA 4.0. Report prepared by Astro: read it through before handing it in.", [], True), ("fonti", _pagine(fonti) + [(s["nome"] + ", " + s["titolo"], s["url"]) for s in siti if s["url"] not in [u for _, u in fonti]] + crediti([cop] + foto, lingua))]
        sotto = (_corte([re.sub(r"\s*\([^()]*\)", "", f["capitoli"][0]["testo"][0][0])], 1, 150) or [""])[0]; os.makedirs(cartella, exist_ok=True); passo("Apro Scrivi", "", .98)
        return W.scrivi(nome_libero(cartella, v["titolo"], ".docx"), v["titolo"], sotto, P, lingua, cop, {"relazione": "Relazione", "ricerca": "Ricerca", "tesina": "Tesina"}.get(c.get("nome", ""), "Relazione") if it else "Report", stile=c.get("stile") or D.adatto(f["capitoli"][0]["testo"][0][0]))


LETTERA = {"it": "Sei un impiegato che scrive lettere impeccabili in italiano formale. Scrivi la lettera chiesta, pronta da stampare, in 90-180 parole. Struttura, ogni parte su una riga: mittente, destinatario, luogo e data, «Oggetto: …», saluto, due o tre paragrafi, saluti finali, firma. Ogni dato che non conosci (nomi, indirizzi, date, numeri di contratto) scrivilo così: [DA COMPLETARE: che cosa]. Non inventare dati, leggi o articoli. Rispondi solo con la lettera.",
           "en": "You are an office worker who writes impeccable formal letters. Write the requested letter, ready to print, in 90-180 words. Structure, each part on its own line: sender, recipient, place and date, \"Subject: …\", greeting, two or three paragraphs, closing, signature. Write every detail you do not know (names, addresses, dates, contract numbers) as [TO FILL IN: what]. Do not invent data or laws. Answer only with the letter."}


def lettera(c, chiedi, di, via, cartella, lingua="it"):
    passo = _passi(di, via); it = lingua == "it"; passo("Scrivo la lettera", "", .3); t = (chiedi(LETTERA[lingua], c["con"], 520) if chiedi else "") or ""
    if via(): raise Fermo
    r = [x.strip().replace("**", "") for x in t.splitlines() if x.strip()]; d = "DA COMPLETARE" if it else "TO FILL IN"
    if len(r) < 5:
        r = [f"[{d}: nome e indirizzo di chi scrive]", f"[{d}: destinatario]", f"[{d}: luogo e data]", f"Oggetto: {c['con']}", "Gentile Signora, Egregio Signore,", f"con la presente [{d}: che cosa chiedi e perché].", "Resto a disposizione per ogni chiarimento.", "Cordiali saluti,", f"[{d}: firma]"] if it else [f"[{d}: your name and address]", f"[{d}: recipient]", f"[{d}: place and date]", f"Subject: {c['con']}", "Dear Sir or Madam,", f"I am writing to [{d}: what you ask and why].", "Please let me know if you need anything else.", "Yours faithfully,", f"[{d}: signature]"]
    r = [x if not re.search(r"\d{4,}", x) or _numeri(x) <= _numeri(c["con"]) else re.sub(r"\d[\d/.\- ]{3,}", f"[{d}]", x) for x in r]           # un numero che nessuno ha detto non si scrive
    P = [("h2", x) if re.match(r"(?:Oggetto|Subject)\s*:", x) else ("p", x) for x in r]; os.makedirs(cartella, exist_ok=True); passo("Apro Scrivi", "", .95)
    nome = ("Lettera " if it else "Letter ") + re.sub(r"^(?:di|del|della|per|al|alla|of|for|to|a|an) ", "", c["con"])[:50]; return W.scrivi(nome_libero(cartella, nome, ".docx"), "", "", P, lingua)


# ── Excel ──
EUR = re.compile(r"prezz|cost|import|euro|€|spes[ae]|entrat|uscit|incass|pag|total|price|amount|fee|budget|saldo", re.I)
_g = lambda n, t="testo", w=16, f="", s="": {"nome": n, "tipo": t, "largo": w, "formula": f, "scelte": s}
MODELLI = [  # (che cosa chiede, nome, spiegazione, colonne, righe già scritte, grafico (nomi, numeri) da un riepilogo per categoria)
    (r"spes[ae]|bilancio (?:di casa|familiare|personale)|budget|uscite|expenses|household", ("Spese", "Expenses"), ("Scrivi una riga per ogni spesa: totali, riepilogo e grafico si aggiornano da soli.", "One row per expense: totals, summary and chart update by themselves."),
     [_g(("Data", "Date"), "data", 13), _g(("Descrizione", "Description"), "testo", 30), _g(("Categoria", "Category"), "testo", 18, s=("Casa,Spesa,Trasporti,Salute,Svago,Altro", "Home,Groceries,Transport,Health,Leisure,Other")), _g(("Come hai pagato", "Paid with"), "testo", 18, s=("Contanti,Carta,Bonifico", "Cash,Card,Transfer")), _g(("Importo", "Amount"), "euro", 15)], (2, 4)),
    (r"preventivo|fattura|quote|invoice|estimate", ("Preventivo", "Quote"), ("Quantità, prezzo e IVA: il resto lo calcola il foglio.", "Quantity, price and VAT: the sheet does the rest."),
     [_g(("Voce", "Item"), "testo", 36), _g(("Quantità", "Quantity"), "dec", 12), _g(("Prezzo unitario", "Unit price"), "euro", 16), _g(("Sconto", "Discount"), "perc", 11), _g(("IVA", "VAT"), "perc", 10), _g(("Imponibile", "Net"), "euro", 16, '=IF(B{r}="","",B{r}*C{r}*(1-D{r}))'), _g(("Totale", "Total"), "euro", 16, '=IF(B{r}="","",F{r}*(1+E{r}))')], None),
    (r"\bore\b|turni|presenze|timesheet|hours|shifts", ("Ore di lavoro", "Working hours"), ("Entrata, uscita e pausa: ore e paga si calcolano da sole.", "Start, end and break: hours and pay are worked out for you."),
     [_g(("Data", "Date"), "data", 13), _g(("Persona", "Person"), "testo", 22), _g(("Entrata", "Start"), "ora", 11), _g(("Uscita", "End"), "ora", 11), _g(("Pausa (minuti)", "Break (min)"), "int", 14), _g(("Ore", "Hours"), "dec", 11, '=IF(OR(C{r}="",D{r}=""),"",MOD(D{r}-C{r},1)*24-E{r}/60)'), _g(("Paga oraria", "Hourly rate"), "euro", 14), _g(("Paga", "Pay"), "euro", 14, '=IF(F{r}="","",F{r}*G{r})')], (1, 5)),
    (r"magazzino|inventario|scorte|inventory|stock", ("Magazzino", "Inventory"), ("Entrate e uscite: la colonna Stato avvisa quando è ora di riordinare.", "Stock in and out: the Status column tells you when to reorder."),
     [_g(("Codice", "Code"), "testo", 13), _g(("Prodotto", "Product"), "testo", 30), _g(("Iniziali", "Opening"), "int", 11), _g(("Entrati", "In"), "int", 11), _g(("Usciti", "Out"), "int", 11), _g(("Rimasti", "Left"), "int", 11, '=IF(B{r}="","",C{r}+D{r}-E{r})'), _g(("Scorta minima", "Minimum"), "int", 14), _g(("Stato", "Status"), "testo", 15, ('=IF(B{r}="","",IF(F{r}<G{r},"Da riordinare","A posto"))', '=IF(B{r}="","",IF(F{r}<G{r},"Reorder","OK"))')), _g(("Prezzo", "Price"), "euro", 13), _g(("Valore", "Value"), "euro", 14, '=IF(B{r}="","",F{r}*I{r})')], None),
    (r"\bvoti\b|pagell|grades", ("Voti", "Grades"), ("Un voto per riga: le medie per materia sono nel riepilogo.", "One grade per row: averages by subject are in the summary."),
     [_g(("Data", "Date"), "data", 13), _g(("Materia", "Subject"), "testo", 20, s=("Italiano,Matematica,Storia,Inglese,Scienze,Arte,Altro", "English,Maths,History,Science,Art,Languages,Other")), _g(("Prova", "Test"), "testo", 26), _g(("Voto", "Grade"), "dec", 11)], (1, 3)),
]


def _riquadri(v, largo=2):
    """i numeri che contano, in fila: [(nome, formula o valore, tipo, risultato)] → (riga dei nomi, riga dei numeri, unioni) dalla riga 4; il primo è scuro"""
    n, c, u = [], [], []
    for i, (t, f, tp, ris) in enumerate(v):
        b = "forte_" if i == 0 else "kpi_"; n += [(t, "kpi_scuro" if i == 0 else "kpi")] * 1 + [("", "kpi_scuro" if i == 0 else "kpi")] * (largo - 1); c += [(f, b + tp, ris)] + [("", b + "testo")] * (largo - 1); a, z = X.lettera(i * largo), X.lettera(i * largo + largo - 1); u += [f"{a}4:{z}4", f"{a}5:{z}5"] if largo > 1 else []
    return n, c, u


def _modello(titolo, sotto, col, riepilogo, lingua, righe=60):
    """un foglio da riempire: numeri chiave in alto (così si può aggiungere sotto), scelte già pronte; poi il riepilogo per categoria e mese per mese"""
    k = 0 if lingua == "it" else 1; s = lambda x: x[k] if isinstance(x, tuple) else x; n = len(col); da, a = 8, 7 + righe; L = X.lettera; T = lambda x, y: y if k else x; voto = lambda c: bool(re.search(r"vot|grade", s(c["nome"]), re.I))
    media = lambda c: re.search(r"vot|grade|prezzo unit|unit price|oraria|rate|sconto|iva|vat|discount|scorta|minimum|prezzo$|price$", s(c["nome"]), re.I); et = [None] * n; tot = [None] * n; z = lambda i: f"{L(i)}{da}:{L(i)}{a}"
    chi = next((i for i, c in enumerate(col) if c["tipo"] == "testo" and not c["formula"] and c["largo"] >= 20), 0); et[0] = (T("Righe scritte", "Rows filled"), "kpi_scuro"); tot[0] = (f"=COUNTA({z(chi)})", "forte_int", 0); parole = []
    for i, c in enumerate(col):
        if i and c["tipo"] in ("euro", "dec", "int") and (voto(c) or not media(c)): et[i] = ((T("Media", "Average") if voto(c) else s(c["nome"]) + T(" in tutto", ", total")), "kpi"); tot[i] = ((f'=IF(COUNT({z(i)})=0,0,AVERAGE({z(i)}))' if voto(c) else f"=SUM({z(i)})"), "kpi_" + c["tipo"], 0)
        elif i and c["formula"] and re.search(r"riordinare|reorder", s(c["formula"]), re.I): p = T("Da riordinare", "Reorder"); et[i] = (p, "kpi"); tot[i] = (f'=COUNTIF({z(i)},"{p}")', "kpi_int", 0); parole += [(z(i), p, False), (z(i), T("A posto", "OK"), True)]
    R_ = [[(titolo, "titolo")], [(sotto + T(" In blu quello che scrivi tu, in nero quello che calcola il foglio.", " Blue is what you type, black is what the sheet works out."), "sotto")], [], et, tot, [], [(s(c["nome"]), "testa_s" if c["tipo"] in ("testo", "data") else "testa_d") for c in col]]
    for r in range(da, a + 1): R_.append([((s(c["formula"]).replace("{r}", str(r)), "testo" if c["tipo"] == "testo" else c["tipo"], None) if c["formula"] else ("", "entra_" + c["tipo"])) for c in col])
    v = {"nome": titolo, "larghe": [max(c["largo"], 16 if et[i] else 0) for i, c in enumerate(col)], "righe": R_, "ferma": f"A{da}", "filtro": f"A7:{L(n - 1)}{a}", "unite": [f"A1:{L(n - 1)}1", f"A2:{L(n - 1)}2"], "alte": {1: 40, 2: 34, 3: 8, 4: 22, 5: 34, 6: 12, 7: 30}, "scelte": [(z(i), s(c["scelte"])) for i, c in enumerate(col) if c["scelte"]], "parole": parole, "rosse": [z(i) for i, c in enumerate(col) if c["formula"] and c["tipo"] == "int"]}; fogli = [v]
    if riepilogo:
        g, m = riepilogo; q = "'" + X._pulito(titolo, set()) + "'!"; voci = s(col[g]["scelte"]).split(",") if col[g]["scelte"] else []; vm = voto(col[m]); tp = col[m]["tipo"]; nm = s(col[m]["nome"])
        if voci:
            Z = lambda i: f"{q}${L(i)}${da}:${L(i)}${a}"; zg, zm = Z(g), Z(m); f = lambda r: f'=IFERROR(AVERAGEIF({zg},A{r},{zm}),0)' if vm else f"=SUMIF({zg},A{r},{zm})"; p = 8; u = p + len(voci) - 1; tr = u + 1; gd = next((i for i, c in enumerate(col) if c["tipo"] == "data"), None)
            alta = f'=IF(MAX(B{p}:B{u})=0,"–",INDEX(A{p}:A{u},MATCH(MAX(B{p}:B{u}),B{p}:B{u},0)))'
            et, nu, un = _riquadri([(T("Media", "Average"), f"=IFERROR(AVERAGE({zm}),0)", tp, 0), (T("Quanti", "Count"), f"=COUNT({zm})", "int", 0), (T("Il più alto", "Highest"), f"=MAX({zm})", tp, 0), (T("Dove vai meglio", "Best"), alta, "testo", "–")] if vm else [(nm + T(" in tutto", ", total"), f"=B{tr}", tp, 0), (T("Quanti", "Count"), f"=COUNT({zm})", "int", 0), (T("In media", "Average"), f"=IFERROR(AVERAGE({zm}),0)", tp, 0), (T("La voce più alta", "Biggest item"), alta, "testo", "–")])
            righe = [[(titolo + T(": il riepilogo", ": summary"), "titolo")], [(T("Si aggiorna da solo mentre scrivi nell'altro foglio.", "It updates by itself while you fill in the other sheet."), "sotto")], [], et, nu, [], [(s(col[g]["nome"]), "testa_s"), (nm, "testa_d")] + ([] if vm else [(T("Quota", "Share"), "testa_d")])]
            righe += [[(x, "testo"), (f(p + i), tp, 0)] + ([] if vm else [(f"=IF($B${tr}=0,0,B{p + i}/$B${tr})", "perc", 0)]) for i, x in enumerate(voci)] + ([[]] if vm else [[(T("Totale", "Total"), "tot_testo"), (f"=SUM(B{p}:B{u})", "tot_" + tp, 0), (f"=SUM(C{p}:C{u})", "tot_perc", 0)]])
            num = "#,##0.0" if vm else "#,##0"; giu = max(tr + 1, 20); gr = [{"tipo": "barre", "titolo": nm + T(" per ", " by ") + s(col[g]["nome"]).lower(), "nomi": voci, "serie": [(nm, [0] * len(voci))], "rif": (f"A{p}:A{u}", [f"B{p}:B{u}"], ["B7"]), "da": (3, 6), "a": (8, giu), "num": num, "rientro": 180000}]; alte = {1: 40, 2: 24, 3: 8, 4: 22, 5: 36, 6: 12, 7: 30}
            if gd is not None and not vm:                                     # e l'anno, mese per mese
                righe += [[] for _ in range(giu + 1 - len(righe))]; y = giu + 2; ms = T("Gen Feb Mar Apr Mag Giu Lug Ago Set Ott Nov Dic", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(); zd = Z(gd)
                righe += [[(T("Mese per mese", "Month by month"), "sezione"), (datetime.date.today().year, "entra_intero")], [(T("Mese", "Month"), "testa_s"), (nm, "testa_d"), (T("Sul mese prima", "Vs. previous"), "testa_d")]] + [[(x, "testo"), (f'=SUMIFS({zm},{zd},">="&DATE($B${y},{i},1),{zd},"<"&DATE($B${y},{i + 1},1))', tp, 0), ("", "testo") if i == 1 else (f"=IF(OR(B{y + i}=0,B{y + 1 + i}=0),0,B{y + 1 + i}/B{y + i}-1)", "perc", 0)] for i, x in enumerate(ms, 1)]
                alte[y] = 30; alte[y + 1] = 30; gr.append({"tipo": "colonne", "titolo": nm + T(" mese per mese", " by month"), "nomi": ms, "serie": [(nm, [0] * 12)], "rif": (f"A{y + 2}:A{y + 13}", [f"B{y + 2}:B{y + 13}"], [f"B{y + 1}"]), "da": (3, y - 1), "a": (8, y + 13), "num": num, "rientro": 180000})
            fogli.append({"nome": T("Riepilogo", "Summary"), "una": True, "linguetta": X.NOTTE, "larghe": [18] * 8, "alte": alte, "unite": un, "righe": righe, "barre": [(f"B{p}:B{u}", 10)] if vm else [(f"C{p}:C{u}", 1)], "grafico": gr})
    return fogli


def _rata(g, lingua):
    """il piano di un mutuo o di un prestito, con i numeri detti a voce se ci sono"""
    it = lingua == "it"; t = re.sub(r"(?<=\d)\.(?=\d{3})", "", g.lower()).replace("mila", "000").replace(" 000", "000"); m = re.search(r"(\d{4,8})", t); cap = int(m[1]) if m else 100000; m = re.search(r"(\d{1,2}(?:[.,]\d+)?) ?(?:%|per ?cento|percent)", t); tas = float(m[1].replace(",", ".")) if m else 3.0; m = re.search(r"(\d{1,2}) (?:anni|years)", t); anni = max(1, min(40, int(m[1]))) if m else 20
    n = anni * 12; i = tas / 1200; rata = cap * i / (1 - (1 + i) ** -n) if i else cap / n; T = lambda a, b: a if it else b; P = "'" + T("Mese per mese", "Month by month") + "'!"; N = T("Quadro", "Overview"); Q = f"'{N}'!"; res = cap; mesi = []; fin = max(360, n)
    for k in range(1, fin + 1):
        q = 4 + k; pr = Q + "$B$8" if k == 1 else f"E{q - 1}"; ok = f"{k}<={Q}$B$10*12"
        if k <= n: inte = res * i; quota = rata - inte; res = max(0, res - quota); v = (round(rata, 2), round(inte, 2), round(quota, 2), round(res, 2))
        else: v = ("",) * 4
        mesi.append([(f'=IF({ok},{k},"")', "ordine", k if k <= n else ""), (f'=IF({ok},{Q}$A$5,"")', "euro", v[0]), (f'=IF({ok},{pr}*{Q}$B$9/12,"")', "euro", v[1]), (f'=IF({ok},B{q}-C{q},"")', "euro", v[2]), (f'=IF({ok},MAX(0,{pr}-D{q}),"")', "euro", v[3])])
    ann = []
    for y in range(1, fin // 12 + 1):
        a, b = 5 + (y - 1) * 12, 4 + y * 12; d = [x for x in mesi[(y - 1) * 12:y * 12] if x[0][2] != ""]; ok = f"{y}<=$B$10"; S = lambda j: round(sum(x[j][2] for x in d), 2) if d else ""
        ann.append([(f'=IF({ok},{y},"")', "ordine", y if d else ""), (f'=IF({ok},SUM({P}D{a}:D{b}),"")', "altro_euro", S(3)), (f'=IF({ok},SUM({P}C{a}:C{b}),"")', "altro_euro", S(2)), (f'=IF({ok},{P}E{b},"")', "altro_euro", d[-1][4][2] if d else "")])
    tot = rata * n; et, nu, un = _riquadri([(T("Rata al mese", "Monthly payment"), "=IF(B9=0,B8/(B10*12),-PMT(B9/12,B10*12,B8))", "euro", round(rata, 2)), (T("Interessi in tutto", "Total interest"), "=A5*B10*12-B8", "euro0", round(tot - cap, 2)), (T("Quanto restituisci", "You pay back"), "=A5*B10*12", "euro0", round(tot, 2)), (T("Interessi ogni 100 €", "Interest per €100"), "=C5/B8*100", "euro", round((tot - cap) / cap * 100, 2))])
    r = [[(T("Piano del mutuo", "Loan plan"), "titolo")], [(T("Cambia i tre numeri in blu: tutto si ricalcola. È un conto a rata fissa, non un'offerta della banca.", "Change the three blue figures and everything updates. Fixed-rate estimate, not a bank offer."), "sotto")], [], et, nu, [], [(T("I tuoi numeri", "Your figures"), "sezione")], [(T("Quanto chiedi", "Amount"), "etichetta"), (cap, "entra_euro0")], [(T("Tasso all'anno", "Yearly rate"), "etichetta"), (tas / 100, "entra_perc")], [(T("Anni", "Years"), "etichetta"), (anni, "entra_int")], [], [(x, h) for x, h in zip(T(("Anno", "Capitale", "Interessi", "Resta da pagare"), ("Year", "Principal", "Interest", "Balance")), ("testa_s", "testa_d", "testa_d", "testa_d"))]] + ann
    f = 12 + anni; nomi = [str(k) for k in range(1, anni + 1)]
    quadro = {"nome": N, "linguetta": X.NOTTE, "larghe": [20, 17, 17, 18, 17, 17, 17, 17], "righe": r, "una": True, "stampa": f"A1:H{max(f, 43)}", "unite": un, "alte": {1: 40, 2: 24, 3: 8, 4: 22, 5: 36, 6: 12, 7: 28, 12: 30}, "scelte": [], "grafico": [
        {"tipo": "impilate", "titolo": T("Che cosa paghi, anno per anno", "What you pay each year"), "nomi": nomi, "serie": [(T("Capitale", "Principal"), [x[1][2] for x in ann[:anni]]), (T("Interessi", "Interest"), [x[2][2] for x in ann[:anni]])], "rif": (f"A13:A{f}", [f"B13:B{f}", f"C13:C{f}"], ["B12", "C12"]), "da": (4, 6), "a": (8, 24), "rientro": 180000},
        {"tipo": "linea", "titolo": T("Quanto resta da pagare", "Balance"), "nomi": nomi, "serie": [(T("Resta da pagare", "Balance"), [x[3][2] for x in ann[:anni]])], "rif": (f"A13:A{f}", [f"D13:D{f}"], ["D12"]), "da": (4, 25), "a": (8, 43), "rientro": 180000}]}
    piano = {"nome": T("Mese per mese", "Month by month"), "larghe": [12, 18, 18, 18, 20], "righe": [[(T("Mese per mese", "Month by month"), "titolo")], [(T("Tutte le rate, una per riga. I numeri si cambiano nel Quadro.", "Every payment, one per row. Change the figures in the Overview."), "sotto")], [], [(x, "testa_d" if j else "testa_s") for j, x in enumerate(T(("Mese", "Rata", "Interessi", "Capitale", "Resta da pagare"), ("Month", "Payment", "Interest", "Principal", "Balance")))]] + mesi, "ferma": "A5", "stampa": f"A1:E{4 + n}", "alte": {1: 40, 2: 24, 3: 8, 4: 30}}
    return T("Piano del mutuo", "Loan plan"), [quadro, piano]


COLONNE = {"it": "Progetta un foglio di calcolo per la richiesta. Scrivi solo le colonne, da 4 a 8, una per riga: nome | tipo. I tipi possibili: testo, data, numero, euro, percentuale, scelta(opzione1/opzione2/opzione3). Nomi brevi. Nient'altro.\nEsempio per «gestire gli abbonati di una palestra»\nNome | testo\nIscritto dal | data\nAbbonamento | scelta(Mensile/Trimestrale/Annuale)\nQuota | euro",
           "en": "Design a spreadsheet for the request. Write only the columns, 4 to 8, one per line: name | type. Possible types: text, date, number, euro, percent, choice(option1/option2/option3). Short names. Nothing else.\nExample for \"manage gym members\"\nName | text\nMember since | date\nPlan | choice(Monthly/Quarterly/Yearly)\nFee | euro"}


def _colonne(chiedi, g, lingua):
    v = []; tipi = {"testo": ("testo", 24), "text": ("testo", 24), "data": ("data", 14), "date": ("data", 14), "numero": ("dec", 13), "number": ("dec", 13), "euro": ("euro", 15), "percentuale": ("perc", 13), "percent": ("perc", 13)}
    for l in (chiedi(COLONNE[lingua], g, 170) if chiedi else "").splitlines():
        m = re.match(r"\s*(?:[-•*]|\d+[.)])?\s*([^|:]{2,28}?)\s*\|\s*(\w+)\s*(?:\(([^)]*)\))?", l)
        if not m or m[1].lower() in [c["nome"].lower() for c in v] or len(v) >= 9: continue
        if m[2].lower() in ("scelta", "choice") and m[3]: o = [x.strip().replace(",", " ")[:24] for x in m[3].split("/") if x.strip()][:9]; v.append(_g(m[1].strip(), "testo", 17, s=",".join(o)))
        else: t = tipi.get(m[2].lower(), ("testo", 24)); v.append(_g(m[1].strip(), *t))
    if len(v) < 3: v = [_g(x, t, w) for x, t, w in ((("Data", "data", 14), ("Descrizione", "testo", 32), ("Note", "testo", 28), ("Quantità", "dec", 13), ("Importo", "euro", 15)) if lingua == "it" else (("Date", "data", 14), ("Description", "testo", 32), ("Notes", "testo", 28), ("Quantity", "dec", 13), ("Amount", "euro", 15)))]
    q = next((i for i, c in enumerate(v) if re.search(r"quantit|quantity|\bpezzi|\bnumero", c["nome"], re.I) and c["tipo"] == "dec"), None); p = next((i for i, c in enumerate(v) if re.search(r"prezzo|costo|price|cost", c["nome"], re.I) and c["tipo"] == "euro"), None)
    if q is not None and p is not None:
        t = next((i for i, c in enumerate(v) if re.match(r"total", c["nome"], re.I)), None); f = f'=IF(OR({X.lettera(q)}{{r}}="",{X.lettera(p)}{{r}}=""),"",{X.lettera(q)}{{r}}*{X.lettera(p)}{{r}})'
        if t is None: v.append(_g("Totale" if lingua == "it" else "Total", "euro", 15, f))
        else: v[t] = {**v[t], "tipo": "euro", "formula": f}
    c = next((i for i, x in enumerate(v) if x["scelte"]), None); m = next((i for i, x in reversed(list(enumerate(v))) if x["tipo"] == "euro"), None); return v, (c, m) if c is not None and m is not None else None


TITOLI = {"it": "In quali voci di Wikipedia in italiano si trova una tabella con questi dati? Scrivi da 3 a 4 titoli possibili, uno per riga, senza altro. Esempio per «le città più grandi d'Europa»:\nCittà dell'Unione europea per popolazione\nAree metropolitane d'Europa\nCittà d'Europa per popolazione",
          "en": "Which English Wikipedia articles contain a table with this data? Write 3 to 4 possible titles, one per line, nothing else. Example for \"the biggest cities in Europe\":\nList of European cities by population within city limits\nList of metropolitan areas in Europe\nList of cities in the European Union by population"}


def _tabelle_per(g, lingua, cerca, chiedi, passo, via):
    """le tabelle trovate su internet che rispondono, la migliore per prima: [(punti, tabella ordinata, nome della fonte, indirizzo)]"""
    vuole = R._radici(g); v = []
    def valuta(t, li, casa, nome, url, piu=0):
        s = len(vuole & R._radici(casa)) / max(1, len(R._radici(casa) | vuole))      # il titolo della pagina, senza parole in più
        for k, x in enumerate(t):
            o = R.ordina_tabella(x, li)
            if not o or not any(c["numeri"] and not c["ordine"] for c in o["colonne"]): continue
            parole = R._radici(casa + " " + o["titolo"] + " " + o["sezione"] + " " + " ".join(c["nome"] for c in o["colonne"])); in_col = R._radici(" ".join(c["nome"] for c in o["colonne"]))
            v.append((piu + s + 3 * len(vuole & parole) / max(1, len(vuole)) + .5 * len(vuole & in_col) + .5 * bool(R.da_grafico(o)) + .5 * (5 <= len(o["righe"]) <= 250) - .1 * k, o, nome, url))
    try:
        voci = [x["title"] for x in R.cerca_voci(g, lingua, 6)[:3]]; sue = set()
        for t in [x.strip(" -•*«»\"0123456789.") for x in (chiedi(TITOLI[lingua], g, 90) if chiedi else "").splitlines()][:4]:          # l'intelligenza propone dove guardare; i dati sono quelli della pagina
            if len(t) > 5: r = [x["title"] for x in R.cerca_voci(t, lingua, 2)[:2]]; voci += r; sue |= set(r)
        for k, x in enumerate(list(dict.fromkeys(voci))[:9]):
            if via(): raise Fermo
            passo("Cerco i dati: %1", x, .15 + .05 * k)
            try: d = R.voce(x, lingua)
            except R.Niente: continue
            if d: valuta(d["tabelle"], lingua, d["titolo"], "Wikipedia, " + d["titolo"], d["url"], .8 * (x in sue))
        if chiedi and lingua == "it" and max((x[0] for x in v), default=0) < 2.6:          # la voce inglese ha spesso l'elenco che manca a quella italiana
            for t in [x.strip(" -•*«»\"0123456789.") for x in (chiedi(TITOLI["en"], g, 90) or "").splitlines()][:3]:
                for x in [x["title"] for x in R.cerca_voci(t, "en", 2)[:1]] if len(t) > 5 else []:
                    passo("Cerco i dati: %1", x, .5)
                    try: d = R.voce(x, "en")
                    except R.Niente: continue
                    if d: valuta(d["tabelle"], "en", d["titolo"], "Wikipedia (inglese), " + d["titolo"], d["url"], 1.6)
    except R.Niente: pass
    if cerca and max((x[0] for x in v), default=0) < 3.4:
        passo("Confronto con altri siti", "", .55)
        try:
            for s in R.dai_siti(cerca(g) or [], g, 3, via): valuta(s["tabelle"], lingua, s["titolo"], s["nome"], s["url"])
        except R.Niente: pass
    v.sort(key=lambda x: -x[0]); v = [x for x in v if x[0] >= (1.5 if chiedi else 2.9)][:9]
    if chiedi and len(v) > 1:
        r = chiedi("Quale tabella risponde meglio alla richiesta? Rispondi SOLO con il suo numero, oppure 0 se nessuna c'entra." if lingua == "it" else "Which table best answers the request? Answer ONLY with its number, or 0 if none fits.", g + "\n" + "\n".join(f"{i}. {x[2]}, «{x[1]['titolo']}», {len(x[1]['righe'])} righe: " + ", ".join(f"{c['nome']} ({str(x[1]['righe'][min(2, len(x[1]['righe']) - 1)][j])[:18]})" for j, c in enumerate(x[1]["colonne"][:5])) for i, x in enumerate(v, 1)), 6) or ""
        m = re.search(r"\d", r); k = int(m[0]) if m else 1
        if k == 0: return [] if v[0][0] < 3.4 else v
        if 1 < k <= len(v) and v[k - 1][0] > v[0][0] - 1.6: v.insert(0, v.pop(k - 1))
    return v


_INSIEME = re.compile(r"^(?:mondo|totale?|terra intera|unione europea|media|world|total|overall|european union|average|sum)\b(?!\s+(?:di|of))|^italia$", re.I)      # le righe che sommano le altre falserebbero conti e grafico


def _dati(g, tr, lingua):
    """il foglio con i dati veri: ordinati, con i formati giusti, un riassunto con le formule e il grafico"""
    _, o, nome, url = tr; it = lingua == "it"; T = lambda a, b: a if it else b; L = X.lettera; col = o["colonne"][:10]; r = [x[:10] for x in o["righe"][:380] if not _INSIEME.match(str(x[0] or "")) and not (len(x) > 1 and _INSIEME.match(str(x[1] or "")))]; gg = R.da_grafico({"colonne": col, "righe": r}, R._radici(g)); anni = gg and col[gg[0]]["anno"]
    if gg and gg[0] != 0: z = [gg[0]] + [i for i in range(len(col)) if i != gg[0]]; col = [col[i] for i in z]; r = [[x[i] for i in z] for x in r]; gg = (0, z.index(gg[1]))
    if gg and (anni or len(r) > 10): r.sort(key=(lambda x: x[0] or 0) if anni else (lambda x: -(x[gg[1]] if x[gg[1]] is not None else -1e30)))
    k = [i for i in range(len(col)) if not col[i]["ordine"]]
    if len(k) > 7:                                                              # un foglio che si legge: nome, numeri, e i testi più corti
        lungo = lambda i: (i not in (gg or (0,)), not col[i]["numeri"], sum(len(str(x[i] or "")) for x in r)); k = sorted(sorted(k, key=lungo)[:7])
    r = [[X.Testo(x[i]) if isinstance(x[i], str) else x[i] for i in k] for x in r]; gg = (k.index(gg[0]), k.index(gg[1])) if gg else None; col = [col[i] for i in k]; n = len(col); tit = (g[:1].upper() + g[1:])[:70]
    def tipo(i): c = col[i]; return "perc" if c["perc"] else "intero" if c["anno"] else "int" if c["numeri"] and all(x[i] is None or x[i] == int(x[i]) for x in r) else "dec" if c["numeri"] else "testo"
    tp = [tipo(i) for i in range(n)]; fine = 5 + len(r); larghe = [max(12, min(38, max([len(col[i]["nome"]) * .75] + [len(f"{x[i]:,.0f}" if isinstance(x[i], float) else str(x[i] or "")) for x in r[:80]]) + 4)) for i in range(n)]
    val = lambda i, x: None if x is None else (x / 100 if tp[i] == "perc" else int(x) if tp[i] in ("int", "intero") else x) if col[i]["numeri"] else x
    F = {"nome": T("Dati", "Data"), "larghe": larghe, "ferma": "A6", "filtro": f"A5:{L(n - 1)}{fine}", "alte": {1: 38, 5: 34}, "righe": [[(tit, "titolo")], [(T(f"Fonte: {nome}{", tabella «" + o["titolo"][:60] + "»" if o["titolo"] else ""}, letta il {datetime.date.today():%d/%m/%Y}", f"Source: {nome}{', table "' + o["titolo"][:60] + '"' if o["titolo"] else ""}, read on {datetime.date.today():%d/%m/%Y}"), "nota")], [(url, "fonte")], [], [(c["nome"], "testa_d" if c["numeri"] and j else "testa_s") for j, c in enumerate(col)]] + [[(val(i, y), "ordine" if i == 0 and tp[0] == "intero" else tp[i]) if y not in (None, "") else ("", "testo") for i, y in enumerate(x)] for x in r]}; F["righe"][1] = [(F["righe"][1][0][0], "")]
    num = [i for i in range(n) if col[i]["numeri"] and not col[i]["anno"]][:5]
    if not num: return tit, [F]
    q = "'" + T("Dati", "Data") + "'!"; z = lambda i: f"{q}${L(i)}$6:${L(i)}${fine}"; somma = lambda i: (tp[i] == "int" or bool(re.search(r"superfic|area|import|spes|valor|euro|€|total|produz|export", col[i]["nome"], re.I))) and tp[i] != "perc" and not re.search(r"alt[ei]|altitud|height|elevat|\bet[àa]\b|\bage\b|temperat|\bvot[oi]|densit|velocit|speed|distan|lunghezz|length|profond|depth|punteggio|score", col[i]["nome"], re.I) and not re.search(r"densit|medi[ao]|per |/|indice|index|average|rate|tasso|raggio|temperatur|gravit|period|altitud", col[i]["nome"], re.I); b = gg[1] if gg else num[0]; F["barre"] = [(f"{L(b)}6:{L(b)}{fine}", 0)] if all(x[b] is None or x[b] >= 0 for x in r) else []
    if b not in num: num = [b] + num[:4]
    u = {i: [val(i, x[i]) for x in r if x[i] is not None] for i in num}; w = u[b]; di = lambda i, f: str(next(int(x[0]) if col[0]["anno"] and x[0] is not None else x[0] for x in r if val(i, x[i]) == f(u[i]))); chi = lambda i, f: f"INDEX({z(0)},MATCH({f}({z(i)}),{z(i)},0))"; nm = col[b]["nome"]; ha = b != 0 and (not col[0]["numeri"] or col[0]["anno"])
    est = lambda f, t: (f'="{t}"&": "&{chi(b, f)}', "kpi", f"{t}: {di(b, max if f == 'MAX' else min)}") if ha else (t, "kpi")
    et, nu, un = _riquadri([(T("Righe", "Rows"), f"=COUNTA({z(0)})", "int", len(r)), (nm + T(", in tutto", ", total"), f"=SUM({z(b)})", tp[b], sum(w)) if somma(b) else (nm + T(", in media", ", average"), f"=AVERAGE({z(b)})", "perc" if tp[b] == "perc" else "dec", sum(w) / len(w)), ("", f"=MAX({z(b)})", tp[b], max(w)), ("", f"=MIN({z(b)})", tp[b], min(w))]); et[4] = est("MAX", T("Il più alto", "Highest")); et[6] = est("MIN", T("Il più basso", "Lowest"))
    righe = [[(tit, "titolo")], [F["righe"][1][0]], [], et, nu, []]; S = {"nome": T("Quadro", "Overview"), "linguetta": X.NOTTE, "larghe": [20] + [18] * 7, "alte": {1: 40, 2: 24, 3: 8, 4: 22, 5: 36, 6: 12}, "unite": un, "righe": righe, "una": True}
    if gg:
        m = min(len(r), 20 if anni else 12); d0 = 6 + (len(r) - m if anni else 0); a = gg[0]; rr = r[d0 - 6:d0 - 6 + m]; alto = 26 if not anni and m > 8 else 24; righe += [[] for _ in range(alto - 6)]
        S["grafico"] = {"tipo": "linea" if anni else "barre", "titolo": (nm if anni else T("I primi {}: ", "Top {}: ").format(m) + nm[:1].lower() + nm[1:] if len(r) > m else nm), "nomi": [str(int(x[a])) if anni else str(x[a]) for x in rr], "serie": [(nm, [val(b, x[b]) for x in rr])], "rif": (f"{L(a)}{d0}:{L(a)}{d0 + m - 1}", [f"{L(b)}{d0}:{L(b)}{d0 + m - 1}"], [f"{L(b)}5"]), "foglio": 1, "da": (0, 6), "a": (8, alto - 1), "num": "0.0%" if tp[b] == "perc" else "#,##0" if tp[b] == "int" else "#,##0.0"}
    S["alte"][len(righe) + 1] = 28; S["alte"][len(righe) + 2] = 34
    righe += [[(T("Tutte le colonne", "Every column"), "sezione")], [("", "testa_s")] + [(col[i]["nome"], "testa_d") for i in num], [(T("Quanti", "Count"), "etichetta")] + [(f"=COUNT({z(i)})", "altro_int", len(u[i])) for i in num]]
    if any(somma(i) for i in num): righe.append([(T("Somma", "Sum"), "etichetta")] + [(f"=SUM({z(i)})", "altro_" + tp[i], sum(u[i])) if somma(i) else ("", "testo") for i in num])
    righe.append([(T("Media", "Average"), "etichetta")] + [(f"=AVERAGE({z(i)})", "altro_perc" if tp[i] == "perc" else "altro_dec", sum(u[i]) / len(u[i])) for i in num])
    for f, g_, t in ((max, "MAX", T("Il più alto", "Highest")), (min, "MIN", T("Il più basso", "Lowest"))):
        righe.append([(t, "etichetta")] + [(f"={g_}({z(i)})", "altro_" + tp[i], f(u[i])) for i in num])
        if ha: righe.append([(T("di chi è", "who") if not anni else T("in che anno", "which year"), "etichetta")] + [("=" + chi(i, g_), "detto", di(i, f)) for i in num])
    fogli = [S, F]
    return tit, fogli


def foglio(c, chiedi, di, via, cartella, lingua="it", cerca=None):
    passo = _passi(di, via); g = c["con"]; it = lingua == "it"; k = 0 if it else 1; passo("Capisco che foglio serve", "", .05); tit = fogli = None
    if re.search(r"\bmutuo\b|prestito|\brat[ae]\b|ammortamento|mortgage|\bloan\b", g, re.I): tit, fogli = _rata(g, lingua)
    da_tenere = re.search(r"^(?:per )?(?:gestire|tenere|calcolare|segnare|organizzare|controllare|registrare|pianificare|manage|track|plan|keep)\b|\b(?:mi[eoa]i?|nostr[aeio]|my|our)\b|\bdi casa\b", g, re.I) or c.get("per")
    if not fogli:
        for q, n, s, col, rie in MODELLI:
            if re.search(q, g, re.I) and (da_tenere or len(g.split()) <= 5) and not re.search(r"italia|mondo|paesi|europ|world|countries|governo|stato\b|militar", g, re.I): tit = n[k]; fogli = _modello(n[k], s[k], col, rie, lingua); break
    if not fogli and not da_tenere:
        t = _tabelle_per(g, lingua, cerca, chiedi, passo, via)
        if t: passo("Metto in ordine %1 righe", str(len(t[0][1]["righe"])), .75); tit, fogli = _dati(g, t[0], lingua)
        elif not chiedi or re.search(r"\bpiù\b|mondo|italia|europ|classific|elenco|lista|storia|\bdal \d|\banni\b|world|\bmost\b|est\b|ranking|list of", g, re.I): raise Male(          # chiede dati veri: un foglio vuoto sarebbe una presa in giro
            "Non ho trovato dati su «%1»", g)
    if not fogli:
        passo("Preparo le colonne", "", .5); col, rie = _colonne(chiedi, g, lingua); tit = re.sub(r"^(?:gestire|tenere|calcolare|segnare|organizzare|controllare|registrare|pianificare|manage|track|plan|keep)\s+(?:(?:il conto (?:di|del\w*)|i|il|lo|la|le|gli|l'|the|track of)\s+)?", "", g, flags=re.I); tit = (tit[:1].upper() + tit[1:])[:50]; fogli = _modello(tit, "Riempi le celle azzurre: i totali si aggiornano da soli." if it else "Fill in the blue cells: totals update by themselves.", col, rie, lingua)
    if via(): raise Fermo
    os.makedirs(cartella, exist_ok=True); passo("Apro Fogli", "", .96); return X.scrivi(nome_libero(cartella, tit, ".xlsx"), tit, fogli)
