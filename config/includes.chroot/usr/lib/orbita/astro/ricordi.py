"""La memoria di Astro: quello che sa della persona (fatti) e tutto quello che si sono detti e hanno fatto (storia). Sta in un file di questo computer, che legge solo il suo proprietario.
A ogni richiesta si ripescano solo i ricordi che c'entrano. Password, codici e carte non entrano mai.
  M = Memoria(file); M.fatto("…"); M.annota("compito", domanda, risposta); M.contesto(frase, "it", 1200) → testo da dare al cervello"""
import os, re, sqlite3, threading, time

SEGRETO = re.compile(r"\b(?:password|passwd|pwd|parola d'ordine|parola chiave|passphrase|pin|cvv|cvc|iban|otp|codice (?:di sicurezza|segreto|della carta|di accesso|di sblocco|bancomat)|chiave (?:api|segreta|privata)|(?:api|secret|private) key|token|seed phrase)\b|\b(?:\d[ -]?){13,19}\b|\b[A-Z]{2}\d{2}[A-Z0-9 ]{11,30}\b|\b(?:sk|gsk|csk|ghp|xox[bp]|AKIA)[-_]?[A-Za-z0-9_-]{12,}|-----BEGIN", re.I)
RICORDA = re.compile(r"^(?:(?:ehi |hey |ok )?astro[ ,]+)?(?:ricordati|ricorda|ricordatelo|tieni a mente|tieni presente|non (?:ti )?dimenticare|memorizza|segnati|remember|keep in mind|don't forget)\b(?:[ ,:]+(?:che|that|di questo))?[ ,:]+(?P<x>.{3,})$", re.I | re.S)
PROMEMORIA = re.compile(r"^(?:di|to)\s+\w+", re.I)      # «ricordati di comprare il latte»: si tiene uguale, ma è una cosa da fare
COSA_SAI = re.compile(r"^\W*(?:(?:che )?cosa (?:sai|ti ricordi|ricordi)(?: (?:di|su) me)?|che (?:sai|ti ricordi) di me|ti ricordi di me|what do you (?:know|remember)(?: about me)?)\W*$", re.I)
DIMENTICA = re.compile(r"^\W*(?:dimentica(?:ti)?|scordati|forget)\b[ ,:]+(?:che |di |that |about )?(?P<x>.{2,})$", re.I | re.S)
TUTTO = re.compile(r"^(?:tutto|ogni cosa|tutto (?:quello|ciò) che sai.*|everything.*)\W*$", re.I)
# quello che si capisce senza chiedere a nessuno; la prima lettera: di queste ne resta una sola, la nuova prende il posto della vecchia
DA_SOLO = [("nome", r"\b(?i:mi chiamo|il mio nome è|my name is)\s+[A-ZÀ-Ý][\w'’-]*(?:\s+[A-ZÀ-Ý][\w'’-]*)?"), ("casa", r"\b(?:abito|vivo|i live)\s+(?:a|ad|in|at)\s+[^,.;!?]{2,50}"), ("lavoro", r"\b(?:lavoro come|faccio (?:il|la|l')|i work as)\s*[^,.;!?]{2,50}"),
            ("nato", r"\b(?:sono nat[oa]|compio gli anni|il mio compleanno è|my birthday is)\s+[^,.;!?]{2,50}"), ("", r"\b(?:sono (?:allergic[oa]|intollerante|vegetarian[oa]|vegan[oa]|celiac[oa])|i(?:'m| am) (?:allergic|vegetarian|vegan|celiac))\b[^,.;!?]{0,50}"),
            ("", r"\b(?:preferisco|mi piace|mi piacciono|non mi piace|non mi piacciono|odio|i prefer|i like|i hate)\s+[^,.;!?]{3,70}"), ("", r"\b(?:(?:il mio|la mia|mio|mia|i miei|le mie|my) [\w ]{2,24} (?:si chiama|si chiamano|è|sono|is|are) )[^,.;!?]{2,60}")]
VUOTE = set("il lo la i gli le un uno una di a da in con su per tra fra e o ma che chi cosa come quando dove è sono sei ho hai ha mi ti si ci vi me te mio mia tuo tua suo del della dei delle al alla nel nella questo questa quello quella non più anche se perché quanto quale puoi fammi dimmi the a an of to in on for and or but what who how when where is are i you my your me it do does can this that".split())
GIORNI = {"ieri": 1, "yesterday": 1, "oggi": 0, "today": 0, "stamattina": 0, "l'altro ieri": 2}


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
        t = t[0].upper() + t[1:]; p = set(parole(t))
        with s.l:
            for f in s.fatti():
                v = set(parole(f["testo"]))
                if f["testo"].lower() == t.lower() or p and p <= v: return True      # lo sapeva già
                if v and v < p: s.togli(f["id"])                                    # la stessa cosa, detta meglio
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
        with s.l: s.d.execute("DELETE FROM fatti WHERE id=?", (int(i),))

    def dimentica(s, x):
        """→ quanti fatti ha tolto. Se ne vanno anche le conversazioni con tutte quelle parole"""
        p = set(parole(x)); n = 0
        if not p: return 0
        with s.l:
            for f in s.fatti():
                if p <= set(parole(f["testo"])): s.togli(f["id"]); n += 1
            for i, d, r in s.d.execute("SELECT id, domanda, risposta FROM storia").fetchall():
                if p <= set(parole(d)) | set(parole(r)): s.d.execute("DELETE FROM storia WHERE id=?", (i,)); s.d.execute("DELETE FROM indice WHERE rowid=?", (i,)); n += 1
        return n

    def svuota(s):
        with s.l: s.d.executescript("DELETE FROM fatti; DELETE FROM storia; DELETE FROM indice; VACUUM;")

    def cerca(s, frase, quanti=4):
        """gli scambi passati che c'entrano; con «ieri» o «oggi», quelli di quel giorno"""
        with s.l:
            g = next((n for k, n in GIORNI.items() if re.search(rf"\b{k}\b", frase, re.I)), None); r = []
            if g is not None:
                t = time.localtime(); a = int(time.mktime((t.tm_year, t.tm_mon, t.tm_mday - g, 0, 0, 0, 0, 0, -1))); b = int(time.mktime((t.tm_year, t.tm_mon, t.tm_mday - g + 1, 0, 0, 0, 0, 0, -1)))
                r = s.d.execute("SELECT id, che, domanda, risposta, quando FROM storia WHERE quando>=? AND quando<? ORDER BY id DESC LIMIT ?", (a, b, quanti * 2)).fetchall()
            p = parole(frase)
            if p: r += s.d.execute("SELECT s.id, s.che, s.domanda, s.risposta, s.quando FROM indice JOIN storia s ON s.id=indice.rowid WHERE indice MATCH ? ORDER BY bm25(indice) LIMIT ?", (" OR ".join(f'"{w}"' + ("*" if len(w) > 4 else "") for w in p), quanti)).fetchall()
            return list({x[0]: x for x in r}.values())[:quanti * 2 if g is not None else quanti]

    def contesto(s, frase, lingua="it", spazio=1200):
        """quello che serve ricordare per questa frase, in poche righe; "" se niente"""
        it = lingua == "it"; p = set(parole(frase)); ff = s.fatti(); r = []; n = 0
        ff.sort(key=lambda f: -len(p & set(parole(f["testo"]))))      # prima quelli che c'entrano, poi i più nuovi
        with s.l: ora = s.d.execute("SELECT id, che, domanda, risposta, quando FROM storia WHERE quando>? ORDER BY id DESC LIMIT 3", (int(time.time()) - 1800,)).fetchall()[::-1]
        def metti(t, tetto):
            nonlocal n
            if n + len(t) <= tetto: r.append(t); n += len(t) + 1; return True
        for f in ff[:30]: metti(f"- {f['testo']} ({time.strftime('%d/%m/%Y', time.localtime(f['quando']))})", spazio * .5)      # con la data: «il mese prossimo» invecchia
        def riga(x, q): return f"- {time.strftime('%d/%m %H:%M', time.localtime(x[4]))} " + ("ha chiesto: " if it else "asked: ") + x[2][:q] + ((" → " + x[3][:q]) if x[3] else "")
        visti = {x[0] for x in ora}
        for x in s.cerca(frase): x[0] in visti or metti(riga(x, max(120, spazio // 6)), spazio * .8)
        for x in ora: metti(riga(x, max(120, spazio // 6)), spazio)
        return "\n".join(r)
