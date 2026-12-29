"""La memoria di Astro: quello che sa della persona (fatti) e tutto quello che si sono detti e hanno fatto (storia). Sta in un file di questo computer, che legge solo il suo proprietario.
A ogni richiesta si ripescano solo i ricordi che c'entrano. Password, codici e carte non entrano mai.
  M = Memoria(file); M.fatto("…"); M.annota("compito", domanda, risposta); M.contesto(frase, "it", 1200) → testo da dare al cervello"""
import importlib.util, os, re, sqlite3, threading, time

SEGRETO = re.compile(r"\b(?:password|passwd|pwd|parola d'ordine|parola chiave|passphrase|pin|cvv|cvc|iban|otp|codice (?:di sicurezza|segreto|della carta|di accesso|di sblocco|bancomat)|chiave (?:api|segreta|privata)|(?:api|secret|private) key|token|seed phrase)\b|\b(?:\d[ -]?){13,19}\b|\b[A-Z]{2}\d{2}[A-Z0-9 ]{11,30}\b|\b(?:sk|gsk|csk|ghp|xox[bp]|AKIA)[-_]?[A-Za-z0-9_-]{12,}|-----BEGIN", re.I)
RICORDA = re.compile(r"^(?:(?:ehi |hey |ok )?astro[ ,]+)?(?:ricordati|ricorda|ricordatelo|tieni a mente|tieni presente|non (?:ti )?dimenticare|memorizza|segnati|remember|keep in mind|don't forget)\b(?:[ ,:]+(?:che|that|di questo))?[ ,:]+(?P<x>.{3,})$", re.I | re.S)
PROMEMORIA = re.compile(r"^(?:di|to)\s+\w+", re.I)      # «ricordati di comprare il latte»: si tiene uguale, ma è una cosa da fare
COSA_SAI = re.compile(r"^\W*(?:(?:che )?cosa (?:sai|ti ricordi|ricordi)(?: (?:di|su) me)?|che (?:sai|ti ricordi) di me|ti ricordi di me|what do you (?:know|remember)(?: about me)?)\W*$", re.I)
DIMENTICA = re.compile(r"^\W*(?:dimentica(?:ti)?|scordati|forget)\b[ ,:]+(?:che |di |that |about )?(?P<x>.{2,})$", re.I | re.S)
TUTTO = re.compile(r"^(?:tutto|ogni cosa|tutto (?:quello|ciò) che sai.*|everything.*)\W*$", re.I)
# quello che si capisce senza chiedere a nessuno; la prima lettera: di queste ne resta una sola, la nuova prende il posto della vecchia
DA_SOLO = [("nome", r"\b(?i:mi chiamo|il mio nome è|my name is)\s+[A-ZÀ-Ý][\w'’-]*(?:\s+[A-ZÀ-Ý][\w'’-]*)?"), ("casa", r"\b(?:abito|vivo|i live)\s+(?:a|ad|in|at)\s+[^,.;!?]{2,50}"), ("lavoro", r"\b(?:lavoro come|i work as|faccio (?:il|la|l')(?=\s*\w+(?:ista|iere|iera|aio|aia|tore|trice|ore|ico|ica|ante|ente|ogo|oga|aro|uoco|uoca|ino|ina|gegnere|vocato|vocata|etto|etta)\b))\s*[^,.;!?]{2,50}"),
            ("nato", r"\b(?:sono nat[oa]|compio gli anni|il mio compleanno è|my birthday is)\s+[^,.;!?]{2,50}"), ("", r"\b(?:sono (?:allergic[oa]|intollerante|vegetarian[oa]|vegan[oa]|celiac[oa])|i(?:'m| am) (?:allergic|vegetarian|vegan|celiac))\b[^,.;!?]{0,50}"),
            ("", r"\b(?:preferisco|mi piace|mi piacciono|non mi piace|non mi piacciono|odio|i prefer|i like|i hate)\s+[^,.;!?]{3,70}"), ("", r"\b(?:(?:il mio|la mia|mio|mia|i miei|le mie|my) [\w ]{2,24} (?:si chiama|si chiamano|è|sono|is|are) )[^,.;!?]{2,60}")]
VUOTE = set("il lo la i gli le un uno una di a da in con su per tra fra e o ma che chi cosa come quando dove è sono sei ho hai ha mi ti si ci vi me te mio mia tuo tua suo del della dei delle al alla nel nella questo questa quello quella non più anche se perché quanto quale puoi fammi dimmi the a an of to in on for and or but what who how when where is are i you my your me it do does can this that".split())
TEMI = {"nome": "nome", "casa": "casa", "lavoro": "lavoro", "nato": "compleanno"}
SETTIMANA = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"); WEEK = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"); MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")


def _senso():
    s = importlib.util.spec_from_file_location("senso", os.path.join(os.path.dirname(os.path.abspath(__file__)), "senso.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
S = _senso()


def tema(t):
    """«abito a Genova» è la casa, «mia moglie si chiama Elena» è la moglie: di queste cose ce n'è una sola"""
    for che, r in DA_SOLO:
        m = che and re.match(r, t, 0 if che == "nome" else re.I)
        if m: return che
    m = re.match(r"(?:mia |il mio |la mia |mio |my )(moglie|marito|mamma|madre|padre|papà|wife|husband|mother|father) (?:si chiama|is called) |(?:il mio |la mia |my )(.{2,24}? (?:preferit[oa])|favou?rite .{2,24}?) (?:è|sono|is|are) ", t, re.I)
    return "mio " + " ".join(sorted(S.radici(m[1] or m[2]))) if m else ""


def giorni(frase, adesso=None):
    """(da, a) in secondi, se la frase dice quando; se no None"""
    f = S.nudo(frase); t = time.localtime(adesso); g = lambda k: int(time.mktime((t.tm_year, t.tm_mon, t.tm_mday + k, 0, 0, 0, 0, 0, -1))); mese = lambda a, m: int(time.mktime((a, m, 1, 0, 0, 0, 0, 0, -1)))
    c = lambda r: re.search(rf"\b(?:{r})\b", f)
    if c("l'altro ieri|ieri l'altro|avantieri"): return g(-2), g(-1)
    if c("ieri|yesterday"): return g(-1), g(0)
    if c("oggi|stamattina|today"): return g(0), g(1)
    m = c(r"(\d{1,3}) (?:giorni fa|days ago)")
    if m: return g(-int(m[1])), g(1 - int(m[1]))
    if c("settimana scorsa|scorsa settimana|last week"): return g(-t.tm_wday - 7), g(-t.tm_wday)
    if c("questa settimana|this week"): return g(-t.tm_wday), g(1)
    if c("mese scorso|scorso mese|last month"): return mese(t.tm_year, t.tm_mon - 1), mese(t.tm_year, t.tm_mon)
    m = c(rf"(\d{{1,2}}) (?:di )?({'|'.join(MESI + MONTHS)})") or c(rf"()(?:a|in|di|last) ({'|'.join(MESI + MONTHS)})")
    if m:
        k = (MESI.index(m[2]) if m[2] in MESI else MONTHS.index(m[2])) + 1; a = t.tm_year - (k > t.tm_mon)
        if not m[1]: return mese(a, k), mese(a, k + 1)
        d = int(m[1]); a = t.tm_year - ((k, d) > (t.tm_mon, t.tm_mday)); return int(time.mktime((a, k, d, 0, 0, 0, 0, 0, -1))), int(time.mktime((a, k, d + 1, 0, 0, 0, 0, 0, -1)))
    m = c(rf"({'|'.join(SETTIMANA + WEEK)})")
    if m and re.search(r"\b(?:ho|hai|abbiamo|avevo|avevi|scors[oa]|did|last|asked|said)\b", f): k = (t.tm_wday - (SETTIMANA + WEEK).index(m[1]) % 7 - 1) % 7 + 1; return g(-k), g(1 - k)      # l'ultimo passato, solo se si parla di ieri e non di domani


def parole(t): return [w for w in re.findall(r"[^\W_]{2,}", t.lower()) if w not in VUOTE][:24]


class Memoria:
    def __init__(s, f):
        s.l = threading.RLock(); os.makedirs(os.path.dirname(f), exist_ok=True)
        if not os.path.exists(f): os.close(os.open(f, os.O_CREAT | os.O_WRONLY, 0o600))
        s.d = sqlite3.connect(f, check_same_thread=False, timeout=5, isolation_level=None); s.d.execute("PRAGMA secure_delete=ON")
        s.d.executescript("""CREATE TABLE IF NOT EXISTS fatti(id INTEGER PRIMARY KEY, che TEXT, testo TEXT, quando INTEGER);
            CREATE TABLE IF NOT EXISTS storia(id INTEGER PRIMARY KEY, che TEXT, domanda TEXT, risposta TEXT, quando INTEGER);
            CREATE VIRTUAL TABLE IF NOT EXISTS indice USING fts5(testo, tokenize='unicode61 remove_diacritics 2');""")

    def fatti(s):
        with s.l: return [{"id": i, "testo": t, "quando": q} for i, t, q in s.d.execute("SELECT id, testo, quando FROM fatti ORDER BY id DESC")]

    def quante(s):
        with s.l: return s.d.execute("SELECT count(*) FROM storia").fetchone()[0]

    def fatto(s, testo, che=""):
        """→ True se è entrato (o c'era già)"""
        t = " ".join(testo.split()).strip(" .,;:!")[:300]
        if len(t) < 3 or SEGRETO.search(t): return False
        t = t[0].upper() + t[1:]; p = S.radici(t); che = che or tema(t)
        with s.l:
            for f in s.fatti():
                v = S.radici(f["testo"]); stesso = S.nega(f["testo"]) == S.nega(t)
                if f["testo"].lower() == t.lower() or stesso and p and p <= v: return True      # lo sapeva già
                if v and (v < p if stesso else v == p): s.togli(f["id"])      # la stessa cosa detta meglio, oppure ha cambiato idea
            if che: s.d.execute("DELETE FROM fatti WHERE che=?", (che,))
            s.d.execute("INSERT INTO fatti(che, testo, quando) VALUES(?,?,?)", (che, t, int(time.time())))
        return True

    def impara(s, frase):
        """i fatti che la persona dice di sé, senza che debba chiedere di ricordarli"""
        if frase.rstrip().endswith("?"): return
        for che, r in DA_SOLO:
            m = re.search(r, frase, 0 if che == "nome" else re.I)      # i nomi si riconoscono dalla maiuscola
            if m: s.fatto(m[0], che)

    def annota(s, che, domanda, risposta=""):
        d, r = " ".join(domanda.split())[:1000], " ".join(risposta.split())[:1500]
        if not d or SEGRETO.search(d): return
        if SEGRETO.search(r): r = ""
        with s.l:
            i = s.d.execute("INSERT INTO storia(che, domanda, risposta, quando) VALUES(?,?,?,?)", (che, d, r, int(time.time()))).lastrowid; s.d.execute("INSERT INTO indice(rowid, testo) VALUES(?,?)", (i, d + " " + r))

    def togli(s, i):
        """→ la riga tolta, per poterla rimettere"""
        with s.l: r = s.d.execute("SELECT id, che, testo, quando FROM fatti WHERE id=?", (int(i),)).fetchone(); s.d.execute("DELETE FROM fatti WHERE id=?", (int(i),)); return list(r) if r else None

    def rimetti(s, r):
        with s.l: s.d.execute("INSERT OR IGNORE INTO fatti(id, che, testo, quando) VALUES(?,?,?,?)", tuple(r))

    def dimentica(s, x):
        """→ quanti fatti ha tolto. Se ne vanno anche le conversazioni con tutte quelle parole. Qui niente sinonimi: cancellare di troppo non si rimedia"""
        p = S.radici(x) - S.LEGGERE or S.radici(x); n = 0
        if not p: return 0
        with s.l:
            for f in s.fatti():
                if p <= S.radici(f["testo"]): s.togli(f["id"]); n += 1
            for i, d, r in s.d.execute("SELECT id, domanda, risposta FROM storia").fetchall():
                if p <= S.radici(d) | S.radici(r): s.d.execute("DELETE FROM storia WHERE id=?", (i,)); s.d.execute("DELETE FROM indice WHERE rowid=?", (i,)); n += 1
        return n

    def svuota(s):
        with s.l: s.d.executescript("DELETE FROM fatti; DELETE FROM storia; DELETE FROM indice; VACUUM;")

    def cerca(s, frase, quanti=4):
        """gli scambi passati che c'entrano; con un giorno («ieri», «lunedì», «la settimana scorsa», «il 12 marzo»), quelli di allora"""
        with s.l:
            g = giorni(frase); r = []; p = S.radici(frase); campi = "s.id, s.che, s.domanda, s.risposta, s.quando"
            if g: r = s.d.execute(f"SELECT {campi} FROM storia s WHERE quando>=? AND quando<? ORDER BY id DESC LIMIT 200", g).fetchall()
            t = {w for x in p if x not in S.LEGGERE for w in S.espandi(x)}
            if t and not g: r = s.d.execute(f"SELECT {campi} FROM indice JOIN storia s ON s.id=indice.rowid WHERE indice MATCH ? ORDER BY bm25(indice) LIMIT 40", (" OR ".join(f'"{w}"' + ("*" if len(w) > 3 else "") for w in sorted(t)[:80]),)).fetchall()
        k = {x[0]: S.voto(p, S.radici(x[2]) | S.radici(x[3])) for x in r}
        return sorted(r, key=lambda x: (-k[x[0]], -x[0]))[:quanti * 2 if g else quanti]

    def contesto(s, frase, lingua="it", spazio=1200):
        """quello che serve ricordare per questa frase, in poche righe; "" se niente"""
        it = lingua == "it"; p = S.radici(frase); ff = s.fatti(); r = []; n = 0; peso = S.Peso([S.radici(f["testo"]) for f in ff])
        with s.l: temi = {i: c for i, c in s.d.execute("SELECT id, che FROM fatti")}
        def conta(f): k = S.radici(f["testo"]) | ({S.radice(TEMI[temi[f["id"]]])} if temi.get(f["id"]) in TEMI else set()); v = S.voto(p, k, peso); return v * 1.35 if temi.get(f['id']) in TEMI else v      # «dove abito» è casa sua, non quella del fratello
        voti = {f["id"]: conta(f) for f in ff}; ff.sort(key=lambda f: (-voti[f["id"]], temi.get(f["id"], "") == ""))      # prima quelli che c'entrano, poi chi è la persona, poi i più nuovi
        with s.l: ora = s.d.execute("SELECT id, che, domanda, risposta, quando FROM storia WHERE quando>? ORDER BY id DESC LIMIT 3", (int(time.time()) - 1800,)).fetchall()[::-1]
        def metti(t, tetto):
            nonlocal n
            if n + len(t) <= tetto: r.append(t); n += len(t) + 1; return True
        for f in ff[:30]: metti(f"- {f['testo']} ({time.strftime('%d/%m/%Y', time.localtime(f['quando']))})", spazio * (.55 if voti[f['id']] > .4 else .35))      # con la data: «il mese prossimo» invecchia
        def riga(x, q): return f"- {time.strftime('%d/%m %H:%M', time.localtime(x[4]))} " + ("ha chiesto: " if it else "asked: ") + x[2][:q] + ((" → " + x[3][:q]) if x[3] else "")
        visti = {x[0] for x in ora}
        for x in s.cerca(frase): x[0] in visti or metti(riga(x, max(120, spazio // 6)), spazio * .8)
        for x in ora: metti(riga(x, max(120, spazio // 6)), spazio)
        return "\n".join(r)
