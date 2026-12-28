"""Si capisce se una frase è un compito da fare (e non una domanda, né un testo da scrivere)."""
import re
CHIEDE = re.compile(r"^(?:chi|cosa|che|qual\w*|quant\w+|perch[ée]|come|quando|dove|spiega\w*|racconta\w*|traduci\w*|dimmi (?:chi|cosa|perch|come|qual)|consiglia\w*|secondo te|who|what|why|how|when|where|which|explain|translate|tell me (?:who|what|why|how|about))\b", re.I)
SCRIVE = re.compile(r"^(?:scrivi|scrivimi|write)\b(?!.*\b(?:in|nel|nella|nell'|su|sul|into?|on)\s+(?:un |una |il |la |the |a )?(?:app|note|file|documento|foglio|cometa|browser|sito|pagina|campo|notes?|page|field)\b)", re.I)
FA = re.compile(r"^(?:apri\w*|vai|entra|cerca\w*|trova\w*|prendi|copia|sposta|rinomina|crea|metti|mettimi|togli|organizza|ordina|riordina|sistema|pulisci|compila|clicca|premi|scegli|imposta|cambia|attiva|disattiva|accendi|spegni|salva|scarica|confronta|controlla|guarda|leggi|riassumi|prepara|usa|fai|fammi|scrivi|aggiungi|segna|collega|converti|comprimi|estrai|conta|calcola|elimina|cancella|prenota|compra|manda|invia|rispondi|installa|gioca|"
                r"open|go|find|search|look|take|copy|move|rename|create|make|put|remove|organi[sz]e|sort|clean|fill|click|press|choose|set|change|turn|save|download|compare|check|read|summari[sz]e|prepare|use|do|write|add|convert|zip|extract|count|calculate|delete|book|buy|send|reply|install|play)\b", re.I)


def compito(t):
    t = re.sub(r"^(?:(?:ehi|hey|ciao|ok|senti|per favore|please|astro|puoi|potresti|can you|could you|mi|vorrei che tu|i want you to)[ ,]+)*", "", t.strip(), flags=re.I)
    return bool(FA.match(t)) and not CHIEDE.match(t) and not SCRIVE.match(t) and len(t.split()) >= 3


E_POI = re.compile(r"\b(?:e|poi|and|then)\s+(?:poi\s+)?(?:apri|leggi|manda|metti|sposta|copia|cancella|scrivi|dimmi|confronta|riassumi|salva|open|read|send|put|move|copy|write|tell|compare|save)(?:l[aoie]|ci|cel[aoie]|mi|me|melo|mela)?\b", re.I)


def altro(t, p):
    """un ordine solo, ma la frase chiede di più: «trova la bolletta e aprila», «crea una cartella Bollette nei Documenti»"""
    if len(p) != 1: return False
    if p[0]["fai"] in ("cerca", "web"): return bool(E_POI.search(str(p[0]["con"])))
    return p[0]["fai"] == "ordine" and (bool(E_POI.search(t)) or p[0]["con"] == "cartella" and len(t.split()) > 4)
