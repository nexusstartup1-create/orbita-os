"""Capire se due frasi parlano della stessa cosa, senza intelligenza artificiale e senza scaricare niente: radici, parole che si somigliano, errori di battitura.
  radici(t) → insieme di radici     voto(domanda, testo) → quanto c'entrano (0 = niente)     Peso(testi) dà più peso alle parole rare
Lo usano la memoria (ricordi.py) e le pagine di Mente (pagine.py)."""
import functools, math, re, unicodedata

# ogni riga: parole che nella vita di tutti i giorni indicano la stessa cosa
GRUPPI = """casa abitare abito abiti abita vivere vivo vivi vive appartamento residenza indirizzo home live house address
lavoro lavorare mestiere professione impiego ufficio job work
cane cani cagnolino cagnolina cucciolo dog puppy
gatto gatta gattino micio cat kitten
moglie sposa wife marito sposo husband
compagno compagna fidanzato fidanzata ragazzo ragazza partner boyfriend girlfriend
figlio figlia figli figlie bambino bambina bimbo bimba son daughter child children kid
mamma madre mother mum mom
papà padre babbo father dad
fratello fratelli brother
sorella sorelle sister
auto automobile macchina vettura car
moto motocicletta scooter motorbike
dente denti dentista dentist tooth teeth
medico dottore dottoressa doctor
medicina medicine farmaco farmaci pastiglia pastiglie pillola farmacia medication
allergia allergico allergica intollerante intolleranza celiaco celiaca allergic allergy
mangiare mangio cibo pranzo cena cenare pranzare ristorante trattoria cucina cucinare eat food dinner lunch restaurant
volare volo aereo aeroporto fly flight plane
treno stazione ferrovia train
viaggio viaggiare vacanza vacanze ferie gita trip travel holiday vacation
palestra allenarsi alleno allenamento ginnastica gym workout training
sport corsa correre running
scuola liceo elementari elementare asilo università studiare studio lezione school university study
soldi denaro prezzo costo costare costa pagare pagamento spesa spese budget money price cost pay
bolletta bollette fattura fatture bill invoice
compleanno nato nata nascita birthday born
regalo regali regalare gift present
libro libri leggere lettura romanzo book read
film cinema serie movie
musica canzone canzoni cantante band concerto music song
telefono cellulare smartphone numero phone
computer pc portatile laptop
riunione incontro appuntamento meeting appointment
idea idee spunto spunti ideas
collega colleghi colleague
capo responsabile direttore boss manager
amico amica amici amiche friend
colore colori colour color
vestito vestiti abbigliamento taglia clothes size
piace piacciono preferisco preferito preferita adoro like prefer favourite favorite love
password""".split("\n")
VUOTE = set("""il lo la i gli le un uno una di a da in con su per tra fra e ed o ma che chi cosa cose come quando dove è sono sei siamo ho hai ha hanno abbiamo mi ti si ci vi me te mio mia miei mie tuo tua tuoi tue suo sua suoi sue nostro nostra loro del dello della dei degli delle dell al allo alla ai agli alle all dal dalla dai dalle nel nello nella nei nelle sul sulla sui sulle
    questo questa questi queste quello quella quelli quelle quel più anche se perché quanto quanta quanti quante quale quali qual puoi fammi dimmi poi era già stato stata essere avere molto tutto tutti ogni così ecco dell'altro
    the an of to for and or but what who whom how when where which why is are was were am you my your me it its do does did can could this that these those with from at on by have has had be been will would should about not non""".split())


def nudo(t): return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))


@functools.lru_cache(20000)
def radice(w):
    """«cani» e «cane» → «can»; «allergia» e «allergico» → «allerg»"""
    w = nudo(w)
    if any(c.isdigit() for c in w): return w
    if len(w) > 3 and w.endswith("s") and w[-2] not in "aious": w = w[:-1]
    if len(w) > 6: w = re.sub(r"(?:ing|ed)$", "", w)
    r = re.sub(r"[aeiou]+$", "", w) if len(w) > 3 else w
    r = re.sub(r"h$", "", r)
    if len(r) > 5: r = re.sub(r"(?:amente|issim|ament|iment|azion|izion|ic|at|ut|it|and|end|ar|er|ir|an|on)$", lambda m: "" if m.start() >= 4 else m[0], r); r = re.sub(r"[aeiou]+$", "", r)
    return r if len(r) >= 2 else w


LEGGERE = {radice(w) for w in "chiamo chiama chiamano nome name called call faccio fai fa fare facciamo fatto do devo deve voglio vorrei vuole posso può sapere so sai dico detto dire mettere metto vado va andare andiamo oggi bello buono nuovo nuova new good want need parla parlare tempo volta giorno anno".split()}      # dicono poco: contano poco
GRUPPO = {}
for _n, _r in enumerate(GRUPPI):
    for _w in _r.split(): GRUPPO.setdefault(radice(_w), _n)
_VUOTE = {nudo(w) for w in VUOTE}


@functools.lru_cache(40000)
def radici(t): return frozenset(radice(w) for w in re.findall(r"[^\W_]{2,}", nudo(t).replace("’", "'")) if w not in _VUOTE)


def nega(t): return bool(re.search(r"\b(?:non|not|never|mai|don't|doesn't|no longer)\b", t.lower().replace("’", "'")))


def vicine(a, b):
    """una lettera sbagliata, mancante, in più o scambiata"""
    if min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1 or a[0] != b[0] or a.isdigit() or b.isdigit(): return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:] or (a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:])


def quanto(x, dentro):
    """quanto la radice x c'è in un insieme di radici"""
    if x in dentro: return 1.0
    g = GRUPPO.get(x)
    if g is not None and any(GRUPPO.get(y) == g for y in dentro): return .75
    return .55 if any(vicine(x, y) for y in dentro) else 0.0


class Peso:
    """le parole che stanno dappertutto contano poco, quelle rare molto"""
    def __init__(s, insiemi):
        s.n = 0; s.d = {}
        for r in insiemi:
            s.n += 1
            for x in {("g", GRUPPO[y]) if y in GRUPPO else y for y in r}: s.d[x] = s.d.get(x, 0) + 1
    def __call__(s, x): return (.15 if x in LEGGERE else 1) * math.log(1 + (s.n + 1) / (1 + s.d.get(("g", GRUPPO[x]) if x in GRUPPO else x, 0)))


def voto(domanda, dentro, peso=lambda x: .15 if x in LEGGERE else 1): return sum(peso(x) * quanto(x, dentro) for x in domanda)


def espandi(r):
    """le parole da cercare in un indice per prefisso: la radice e quelle del suo gruppo"""
    g = GRUPPO.get(r); return {r} | ({radice(w) for w in GRUPPI[g].split()} if g is not None else set())
