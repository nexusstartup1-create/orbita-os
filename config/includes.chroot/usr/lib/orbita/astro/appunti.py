"""Gli appunti detti ad Astro: finiscono nelle pagine di Mente.
  «appunta: idea per il logo» · «aggiungi il latte alla pagina Spesa» · «cosa ho scritto sul viaggio?»
  capisci(testo, "it", casa, legge) → una funzione che lo fa e dice com'è andata, None se la frase parla d'altro"""
import re, time

_PER = r"^\W*(?:(?:ehi |hey |ok )?astro[ ,]+)?(?:per favore[ ,]+|please[ ,]+)?(?:mi |puoi |can you )?"
_PAG = _PER + r"(?:aggiungi|aggiungere|scrivi|scrivere|metti|mettere|appunta|segna|add|write|put)(?:mi)?\s+"
_A = re.compile(_PAG + r"(?P<x>.+?)\s+(?:alla|nella|sulla|in|to|on|in the|to the|on the)\s+(?:mia |my )?(?:pagina|page)\s+(?:(?:di|del|della|dei|delle|called|about)\s+)?[«\"“]?(?P<p>[^»\"”]+?)[»\"”]?\W*$", re.I | re.S)
_B = re.compile(_PAG + r"(?:alla|nella|sulla|to the|on the|in the)\s+(?:mia |my )?(?:pagina|page)\s+(?:(?:di|del|della|dei|delle|called|about)\s+)?[«\"“]?(?P<p>[^»\"”:,]+?)[»\"”]?\s*[:,]\s*(?P<x>.+)$", re.I | re.S)
_VOLO = re.compile(_PER + r"(?:(?:appunta(?:ti|mi)?|annota(?:ti|mi)?|prend(?:i|ere) (?:nota|un appunto|appunti)|segna(?:ti|mi)? (?:un['’ ]? ?idea|un appunto|questa idea)|(?:nuovo appunto|nuova idea|ho un['’ ]? ?idea)|jot down|take a note|write down|new note|note down)(?:\s*[:,]\s*|\s+(?:che |di |that |to |questo[: ]+|this[: ]+)?))(?P<x>.{2,})$", re.I | re.S)
_CHE = re.compile(_PER + r"(?:(?:che )?(?:cosa|cos['’]) ?(?:ho|avevo|c['’]è) scritto (?:nei miei appunti |nelle mie pagine |in mente )?(?:su|sul|sullo|sulla|sulle|sui|sugli|sull['’]|di|del|della|a proposito di|riguardo a)|(?:cerca|trova|guarda) (?:nei miei appunti|nei miei|nelle mie pagine|nelle pagine|in mente|negli appunti)|what (?:did|have) i (?:write|written|wrote) (?:about|on)|(?:search|look in|find in) my (?:notes|pages)(?: for)?)\s*[:,]?\s*(?P<x>.{2,}?)\W*$", re.I | re.S)


def _pagina(casa, S, nome):
    p = casa.per_titolo(nome)
    if p: return p
    k = S.radici(nome); v = [(min(S.quanto(x, S.radici(q["titolo"])) for x in k), -len(q["titolo"]), i, q) for i, q in enumerate(casa.elenco())] if k else []; v = max((x for x in v if x[0] >= .55), default=None)
    return v and v[3]


def capisci(testo, lingua, casa, legge, segreto=None):
    it = lingua == "it"; tt = lambda a, b: a if it else b; S = casa.S
    m = _A.match(testo) or _B.match(testo); v = None if m else _VOLO.match(testo); c = None if m or v else _CHE.match(testo)
    if c:
        def fai():
            if not legge: return tt("Per cercare fra le pagine devi prima lasciarmele leggere: Impostazioni, Astro, Memoria.", "To search your pages, first let me read them: Settings, Astro, Memory.")
            r = casa.pezzi(c["x"], 4)
            if not r: return tt("Nelle tue pagine non trovo niente su questo.", "I can't find anything about that in your pages.")
            d = {}
            for _, t, _, x in r: d.setdefault(t, []).append(x[:180])
            return " ".join(f"«{t}»: {'; '.join(x)}." for t, x in d.items())
        return fai
    if not m and not v: return None
    x = " ".join((m or v)["x"].split()).strip(" ,;:")[:1000]
    if not x: return None
    def fai():
        if segreto and segreto.search(x): return tt("Password, codici e carte non li scrivo: è più sicuro così.", "I don't write down passwords, codes or cards: it's safer that way.")
        y = x[0].upper() + x[1:]
        if m:
            p = _pagina(casa, S, m["p"].strip())
            if not p: return tt(f"Non trovo la pagina «{m['p'].strip()}».", f"I can't find the page “{m['p'].strip()}”.")
            casa.aggiungi(p["id"], y); return tt(f"Aggiunto a «{p['titolo']}».", f"Added to “{p['titolo']}”.")
        t = tt("Appunti al volo", "Quick notes"); p = casa.per_titolo(t); i = p["id"] if p else casa.crea(t, icona="f-scritto", colore="arancio")
        casa.aggiungi(i, y, time.strftime("%d/%m/%Y")); return tt(f"Scritto in «{t}».", f"Saved in “{t}”.")
    return fai
