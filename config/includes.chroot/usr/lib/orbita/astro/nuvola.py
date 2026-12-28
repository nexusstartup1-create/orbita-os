"""I cervelli online di Astro, spenti finché la persona non mette almeno una chiave sua. Una squadra: quando uno ha finito le richieste gratuite tocca al prossimo.
Escono dal computer la domanda o il compito, i ricordi che c'entrano e, mentre lavora nelle app, quello che c'è scritto nella finestra davanti (o la sua fotografia).
Ogni chiave va solo al suo servizio, sempre in https; senza https solo verso computer di casa. Dei quattro gratuiti si chiamano solo i modelli scritti qui: mai uno a pagamento per sbaglio.
File: ~/.config/orbita/astro.json (0600)  {"acceso": true, "servizi": {"groq": {"chiave": "…"}, …}}"""
import http.client, ipaddress, json, re, socket, ssl, threading, time
from urllib.parse import urlsplit

# nome, indirizzo, dove si prende la chiave, modelli dal migliore (V: vede le immagini). Liste controllate il 28 dicembre 2026
SERVIZI = {
    "groq": ("Groq", "https://api.groq.com/openai/v1", "https://console.groq.com/keys", ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"]),
    "sambanova": ("SambaNova", "https://api.sambanova.ai/v1", "https://cloud.sambanova.ai/apis", ["gpt-oss-120b", "gemma-4-31B-it"]),
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1", "https://openrouter.ai/settings/keys", ["z-ai/glm-5.3:free", "nvidia/nemotron-3.5-super-vl:free", "prime-intellect/intellect-4:free", "openrouter/free"]),
    "cerebras": ("Cerebras", "https://api.cerebras.ai/v1", "https://cloud.cerebras.ai", ["gpt-oss-120b", "qwen-3.8-27b", "inkling-2-small"]),      # non è gratis: 5 $ di prova, poi si paga. Per ultimo
}
VEDONO = {"nvidia/nemotron-3.5-super-vl:free"}
# il servizio di chi fa Orbita (site/api/astro.mjs): senza chiave, poche richieste al giorno divise fra tutti. Si usa solo se la persona l'ha acceso, e dopo le chiavi sue
ORBITA = "https://orbita-os-lac.vercel.app/api/astro"
CLAUDE = ("https://api.anthropic.com/v1/messages", "claude-sonnet-5-6")


class Male(Exception):
    """messaggio per la persona, e quello da mettere al posto di %1"""


class Finiti(Male):
    """nessuno può rispondere adesso: rete assente, o richieste gratuite finite. Tocca al cervello di casa"""
    rete = False


def leggi(f):
    """la configurazione, anche quella della 0.9.49 che aveva un servizio solo"""
    try: x = json.load(open(f))
    except (OSError, ValueError): x = {}
    if not isinstance(x, dict): x = {}
    if not isinstance(x.get("servizi"), dict):
        k = {a: x[a] for a in ("chiave", "indirizzo", "modello") if x.get(a)}; x = {"acceso": bool(x.get("acceso")), "servizi": {x.get("tipo") or "claude": k} if k else {}}
    return {"acceso": bool(x.get("acceso")), "servizi": {k: v for k, v in x["servizi"].items() if isinstance(v, dict) and (v.get("chiave") or k == "altro" and v.get("indirizzo")) and k in (*SERVIZI, "orbita", "claude", "altro")}}


def di_casa(h):
    if h == "localhost" or h.endswith(".local"): return True
    try: i = ipaddress.ip_address(h); return i.is_private or i.is_loopback
    except ValueError: return False


def _manda(url, testa, corpo, tempo=75):
    """→ (stato, intestazioni, risposta). OSError se la rete non c'è: ci si accorge in pochi secondi"""
    u = urlsplit(url)
    if u.scheme not in ("https", "http") or not u.hostname: raise Male("L'indirizzo del cervello online non è giusto", "")
    if u.scheme == "http" and not di_casa(u.hostname): raise Male("Serve un indirizzo che comincia con https", "")
    c = http.client.HTTPSConnection(u.hostname, u.port, timeout=6, context=ssl.create_default_context()) if u.scheme == "https" else http.client.HTTPConnection(u.hostname, u.port, timeout=6)
    try:
        c.connect(); c.sock.settimeout(tempo)
        c.request("POST", u.path or "/", json.dumps(corpo).encode(), {"Content-Type": "application/json", "User-Agent": "Astro/1.0", **testa}); r = c.getresponse(); return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read(4_000_000)
    except http.client.HTTPException as x: raise OSError(str(x)) from None
    finally: c.close()


def _secondi(t):
    """«7.66s», «2m59.5s», «12», «150ms» → secondi"""
    t = str(t or "").strip()
    if re.fullmatch(r"\d+(\.\d+)?", t): return float(t)
    u = {"h": 3600, "m": 60, "s": 1, "ms": .001}; p = re.findall(r"(\d+(?:\.\d+)?)(ms|h|m|s)", t); return sum(float(n) * u[k] for n, k in p) if p else 0


class Squadra:
    def __init__(s, conf):
        s.l = threading.Lock(); s.fermi = {}; s.senza = {}; s.ultimo = ""; s.posti = []
        c = conf.get("servizi", {}) if conf.get("acceso") else {}
        # prima i migliori di ciascuno, poi i secondi…: così le richieste gratuite si consumano insieme e non una lista per volta
        for n in range(4):
            for k, (_, base, _, mm) in SERVIZI.items():
                if k in c and n < len(mm): s.posti.append((k, mm[n], base + "/chat/completions", c[k]["chiave"]))
        if "altro" in c:
            b = c["altro"].get("indirizzo", "").rstrip("/"); s.posti.append(("altro", c["altro"].get("modello", ""), b if b.endswith("/chat/completions") else b + ("/chat/completions" if b.endswith("/v1") else "/v1/chat/completions"), c["altro"].get("chiave", "")))
        if "claude" in c: s.posti.append(("claude", c["claude"].get("modello") or CLAUDE[1], CLAUDE[0], c["claude"]["chiave"]))      # si paga: per ultimo
        if "orbita" in c: s.posti.append(("orbita", "condiviso", ORBITA, c["orbita"]["chiave"]))      # la "chiave" è un numero a caso, serve solo a contare le richieste di questo computer

    def liberi(s, foto=False):
        t = time.monotonic(); return [p for p in s.posti if s.fermi.get(p[:2], 0) <= t and s.fermi.get(p[0], 0) <= t and (not foto or p[1] in VEDONO or p[0] in ("altro", "claude"))]

    def vede(s): return bool(s.liberi(True))

    def _riposa(s, chi, quanto): s.fermi[chi] = time.monotonic() + quanto

    def _corpo(s, p, sistema, testo, schema, foto, quanto):
        chi, modello, _, chiave = p
        if chi == "orbita": return {}, {"sistema": sistema, "testo": testo, "schema": schema, "quanto": quanto, "computer": chiave}
        if chi == "claude":
            pezzi = ([{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": foto}}] if foto else []) + [{"type": "text", "text": testo}]
            return {"x-api-key": chiave, "anthropic-version": "2026-10-21"}, {"model": modello, "max_tokens": 6000, "system": sistema, "messages": [{"role": "user", "content": pezzi}], **({"output_config": {"format": {"type": "json_schema", "schema": schema}}} if schema else {})}
        pezzi = [{"type": "text", "text": testo}, {"type": "image_url", "image_url": {"url": "data:image/png;base64," + foto}}] if foto else testo; no = s.senza.get(p[:2], set())
        c = {"model": modello, "messages": [{"role": "system", "content": sistema + (" Rispondi solo con JSON valido." if schema and "schema" in no else "")}, {"role": "user", "content": pezzi}]}
        if chi != "altro": c["max_tokens" if chi in ("openrouter", "sambanova") else "max_completion_tokens"] = quanto
        if schema and "schema" not in no: c["response_format"] = {"type": "json_schema", "json_schema": {"name": "passo", "strict": chi != "sambanova", "schema": schema}}
        if "pensa" not in no:
            if "gpt-oss" in modello: c["reasoning_effort"] = "low"
            elif chi == "altro" and di_casa(urlsplit(p[2]).hostname or ""): c["reasoning_effort"] = "none"
        return {"Authorization": "Bearer " + chiave} if chiave else {}, c

    def chiedi(s, sistema, testo, schema=None, foto=None, ferma=lambda: False, quanto=2000, solo=None):
        """→ il testo scritto (JSON se c'è lo schema). Prova chi è libero, uno dopo l'altro; Finiti se non ne resta nessuno"""
        male = None; rete = 0; provati = 0
        for p in [x for x in s.liberi(bool(foto)) if solo in (None, x[0])]:
            for giro in range(3):
                if ferma(): return ""
                if s.fermi.get(p[0], 0) > time.monotonic(): break
                testa, corpo = s._corpo(p, sistema, testo, schema, foto, quanto); provati += 1
                try: st, h, b = _manda(p[2], testa, corpo)
                except OSError: rete += 1; s._riposa(p[0], 20); male = male or Male("Il cervello online non risponde: controlla internet", ""); break
                try: x = json.loads(b)
                except ValueError: x = {}
                if p[0] == "orbita" and st == 200 and isinstance(x, dict) and x.get("testo"): x = {"choices": [{"message": {"content": str(x["testo"])}}]}
                if st == 200 and isinstance(x, dict) and not x.get("error"):
                    try:
                        if p[0] == "claude": t = "".join(y.get("text", "") for y in x["content"] if y.get("type") == "text")
                        else: t = x["choices"][0]["message"].get("content") or ""
                    except (KeyError, IndexError, TypeError, AttributeError): t = ""
                    t = re.sub(r"<think>.*?</think>", "", t, flags=re.S).strip()
                    if t: s.ultimo = s._nome(p); return t
                    s._riposa(p[:2], 60); male = male or Male("Il cervello online ha risposto: %1", "?"); break
                e = x.get("error") if isinstance(x, dict) else ""; m = str(e.get("message") or "") if isinstance(e, dict) else str(e or "")
                if st == 200: st = int(e["code"]) if isinstance(e, dict) and str(e.get("code", "")).isdigit() else 502      # OpenRouter mette l'errore del modello dentro una risposta buona
                if st == 400 and giro < 2 and p[0] != "claude":      # non tutti conoscono gli schemi, o lo sforzo di ragionamento
                    no = s.senza.setdefault(p[:2], set()); manca = "pensa" if "reasoning_effort" in corpo and ("reason" in m.lower() or "schema" in no) else "schema" if "response_format" in corpo else ""
                    if manca: no.add(manca); continue
                if p[0] == "orbita" and st == 413: male = male or Male("La richiesta è troppo lunga per il cervello di Orbita", ""); break
                if p[0] == "orbita" and st in (404, 503): s._riposa(p[0], 1800); male = male or Male("Il cervello di Orbita adesso è spento", ""); break
                if st in (401, 403): s._riposa(p[0], 3600); male = Male("La chiave di %1 non è valida", s._nome(p)); break
                if st == 402: s._riposa(p[0], 3600); male = male or Male("%1 ha finito il credito gratuito", s._nome(p)); break
                if st == 429:
                    q = _secondi(h.get("retry-after")) or max(_secondi(h.get("x-ratelimit-reset-requests")) if h.get("x-ratelimit-remaining-requests") == "0" else 0, _secondi(h.get("x-ratelimit-reset-tokens")) if h.get("x-ratelimit-remaining-tokens") == "0" else 0)
                    if re.search(r"per[- _]day|daily|\((?:RPD|TPD)\)", m, re.I): q = max(q, 900)
                    s._riposa(p[0] if p[0] == "openrouter" and "free-models" in m else p[:2], min(max(q, 5), 6 * 3600) if q else 30); male = male or Male("%1 ha finito le richieste gratuite per ora", s._nome(p)); break
                s._riposa(p[:2], 3600 if st in (404, 410) else 60)
                male = male or (Male("Il cervello online non conosce il modello «%1»", p[1]) if st == 404 else Male("Il cervello online ha risposto: %1", (m or str(st))[:140])); break
        f = Finiti(*(male.args if male else ("Le richieste gratuite sono finite per ora", ""))); f.rete = bool(provati) and rete == provati; raise f

    def _nome(s, p): return SERVIZI[p[0]][0] if p[0] in SERVIZI else {"claude": "Claude", "orbita": "Orbita"}.get(p[0], p[1])

    def prossimo(s):
        """fra quanti secondi si libera qualcuno"""
        t = time.monotonic(); return min((max(0, s.fermi.get(p[:2], 0) - t, s.fermi.get(p[0], 0) - t) for p in s.posti), default=1e9)


def orbita_accesa():
    """il servizio condiviso c'è e risponde? (non manda niente di niente)"""
    u = urlsplit(ORBITA); c = http.client.HTTPSConnection(u.hostname, u.port, timeout=8, context=ssl.create_default_context()) if u.scheme == "https" else http.client.HTTPConnection(u.hostname, u.port, timeout=8)
    try: c.request("GET", u.path, headers={"User-Agent": "Astro/1.0"}); r = c.getresponse(); return r.status == 200 and json.loads(r.read(2000)).get("acceso") is True
    except (OSError, ValueError, AttributeError, http.client.HTTPException): return False
    finally: c.close()
