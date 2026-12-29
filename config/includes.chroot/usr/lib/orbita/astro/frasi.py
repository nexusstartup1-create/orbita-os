"""Dalle parole sentite al comando.   capisci(testo, app, lingua) → {"fai": …} oppure None
Il riconoscimento sbaglia qualche lettera ("Apricometa", "Aprifoly"): si confronta il suono, non le lettere, con i comandi che esistono.
Nel dubbio non si fa niente; quello che non torna indietro (spegnere, svuotare) chiede sempre conferma."""
import re, unicodedata

UN = {"it": "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove".split(),
      "en": "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()}
DE = {"it": "venti trenta quaranta cinquanta sessanta settanta ottanta novanta".split(), "en": "twenty thirty forty fifty sixty seventy eighty ninety".split()}


def _numeri():
    n = {"cento": 100, "hundred": 100}
    for l in ("it", "en"):
        for i, w in enumerate(UN[l]): n[w] = i
        for i, w in enumerate(DE[l]):
            d = (i + 2) * 10; n[w] = d
            for u in range(1, 10): n[(w[:-1] if l == "it" and u in (1, 8) else w) + UN[l][u]] = d + u
    return n


NUM = _numeri()
VIA = set("il lo la l i gli le un una the a an my per favore please orbita astro ehi hey puoi can you".split())


def parole(t):
    """minuscole, senza accenti né punteggiatura; i numeri a parole diventano cifre"""
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c)).replace("%", " per cento ")
    w = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", re.sub(r"[^a-z0-9#]+", " ", t)).split(); f = []      # "A20" → a 20
    for i, x in enumerate(w):
        if x == "cento" and f and f[-1] == "per": pass                # "al 30 per cento"
        elif x in NUM: x = str(NUM[x])
        elif x in ("un", "una", "one", "a", "an") and i + 1 < len(w) and w[i + 1] in ("minuto", "ora", "minute", "hour"): x = "1"
        if f and f[-1].isdigit() and x.isdigit() and int(f[-1]) % 10 == 0 and 20 <= int(f[-1]) <= 90 and 0 < int(x) < 10: f[-1] = str(int(f[-1]) + int(x)); continue      # twenty five
        f.append(x)
    return f


def suono(w):
    s = "".join("#" if x.isdigit() else x for x in w if x not in VIA)
    for a, b in (("sch", "sk"), ("sh", "S"), ("chi", "ki"), ("che", "ke"), ("ch", "k"), ("sce", "Se"), ("sci", "Si"), ("ce", "Ce"), ("ci", "Ci"), ("gh", "g"), ("ph", "f"), ("ck", "k"), ("c", "k"), ("q", "k"), ("x", "ks"), ("y", "i"), ("j", "i"), ("w", "u"), ("h", "")): s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)


def simile(a, b):
    """1 = uguali, 0 = niente in comune"""
    if not a or not b or abs(len(a) - len(b)) > max(len(a), len(b)) * .45: return 0
    r = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, r[0] = r[0], i
        for j, y in enumerate(b, 1): p, r[j] = r[j], min(r[j] + 1, r[j - 1] + 1, p + (x != y))
    return 1 - r[-1] / max(len(a), len(b))


# (azione, argomento, frasi in italiano, frasi in inglese).   # sta per un numero, / separa i modi di dirlo
FRASI = [
    ("volume", "su", "alza il volume/volume più alto/aumenta il volume/più forte", "turn up the volume/volume up/louder"),
    ("volume", "giu", "abbassa il volume/volume più basso/diminuisci il volume/più piano", "turn down the volume/volume down/quieter"),
    ("volume", "#", "volume a #/metti il volume a #/volume al # per cento/metti il volume al # per cento/alza il volume al # per cento/abbassa il volume al # per cento/alza il volume a #/abbassa il volume a #", "set the volume to #/volume to #/set the volume to # percent/volume # percent"),
    ("volume", "zitto", "togli l'audio/muto/silenzia l'audio/spegni l'audio", "mute/mute the sound/turn off the sound"),
    ("volume", "parla", "rimetti l'audio/riattiva l'audio/accendi l'audio", "unmute/turn on the sound"),
    ("luce", "su", "aumenta la luminosità/alza la luminosità/schermo più chiaro", "brightness up/increase the brightness/turn up the brightness"),
    ("luce", "giu", "abbassa la luminosità/diminuisci la luminosità/schermo più scuro", "brightness down/decrease the brightness/turn down the brightness"),
    ("luce", "#", "luminosità a #/metti la luminosità a #/luminosità al # per cento/metti la luminosità al # per cento", "set the brightness to #/brightness to #/set the brightness to # percent"),
    ("finestra", "chiudi", "chiudi la finestra/chiudi questa finestra/chiudi il programma/chiudi l'app", "close the window/close this window/close the app"),
    ("finestra", "riduci", "riduci la finestra/riduci a icona/nascondi la finestra", "minimize the window/minimize/hide the window"),
    ("finestra", "sinistra", "finestra a sinistra/sposta la finestra a sinistra/metti la finestra a sinistra", "window to the left/move the window left/move the window to the left"),
    ("finestra", "destra", "finestra a destra/sposta la finestra a destra/metti la finestra a destra", "window to the right/move the window right/move the window to the right"),
    ("finestra", "su", "ingrandisci la finestra/ingrandisci/massimizza la finestra", "maximize the window/maximize"),
    ("finestra", "giu", "rimetti la finestra com'era/ripristina la finestra", "restore the window"),
    ("finestra", "pieno", "schermo intero/metti a schermo intero/tutto schermo/esci da schermo intero", "full screen/make it full screen/exit full screen"),
    ("scrivania", "#", "scrivania #/vai alla scrivania #/spazio #/vai allo spazio #", "desktop #/go to desktop #/workspace #/go to workspace #"),
    ("scrivania", "r+1", "prossima scrivania/scrivania dopo/scrivania successiva", "next desktop/next workspace"),
    ("scrivania", "r-1", "scrivania precedente/scrivania prima", "previous desktop/previous workspace"),
    ("modo", "silenzio", "non disturbare/attiva non disturbare/modalità silenzio/modalità non disturbare", "do not disturb/turn on do not disturb/silent mode"),
    ("modo", "lavoro", "modalità lavoro/modalità concentrazione/attiva concentrazione", "focus mode/work mode/turn on focus"),
    ("modo", "riposo", "modalità riposo/modalità notte/attiva riposo", "sleep mode/night mode/rest mode"),
    ("modo", "cinema", "modalità cinema/modalità film", "movie mode/cinema mode"),
    ("modo", "gioco", "modalità gioco/modalità giochi", "game mode/gaming mode"),
    ("modo", "normale", "modalità normale/togli la modalità/spegni la modalità/disattiva non disturbare/togli non disturbare", "normal mode/turn off do not disturb/turn off the mode"),
    ("tema", "scuro", "tema scuro/metti il tema scuro/attiva il tema scuro", "dark theme/dark mode/turn on dark mode"),
    ("tema", "chiaro", "tema chiaro/metti il tema chiaro/attiva il tema chiaro", "light theme/light mode/turn on light mode"),
    ("tema", "auto", "tema automatico/metti il tema automatico", "automatic theme"),
    ("foto", "full", "fai uno screenshot/screenshot/fai una foto dello schermo/fotografa lo schermo", "take a screenshot/screenshot"),
    ("foto", "video", "registra lo schermo/ferma la registrazione/comincia a registrare", "record the screen/stop recording/start recording"),
    ("blocca", "", "blocca lo schermo/blocca il computer/blocca", "lock the screen/lock the computer/lock"),
    ("musica", "play-pause", "metti in pausa/pausa/metti in pausa la musica/ferma la musica/riprendi la musica/fai partire la musica", "pause/pause the music/stop the music/play the music/resume the music"),
    ("musica", "next", "prossima canzone/canzone successiva/canzone dopo/salta la canzone", "next song/next track/skip this song"),
    ("musica", "previous", "canzone precedente/canzone prima/torna alla canzone prima", "previous song/previous track"),
    ("ora", "", "che ore sono/che ora è/dimmi l'ora", "what time is it/tell me the time"),
    ("giorno", "", "che giorno è/che giorno è oggi/quanti ne abbiamo oggi", "what day is it/what day is it today/what's the date"),
    ("timer", "#m", "timer di # minuti/timer # minuti/metti un timer di # minuti/avvisami tra # minuti/timer di # minuto/avvisami tra # minuto", "timer for # minutes/# minute timer/set a timer for # minutes/set a # minute timer/remind me in # minutes"),
    ("timer", "#s", "timer di # secondi/metti un timer di # secondi", "timer for # seconds/set a timer for # seconds"),
    ("timer", "#o", "timer di # ore/timer di # ora/metti un timer di # ore/metti un timer di # ora/avvisami tra # ora/avvisami tra # ore", "timer for # hours/timer for # hour/set a timer for # hour"),
    ("timer", "30m", "timer di mezz'ora/avvisami tra mezz'ora/metti un timer di mezz'ora", "timer for half an hour/set a timer for half an hour"),
    ("mostra", "quick", "impostazioni rapide/apri le impostazioni rapide", "quick settings/open quick settings"),
    ("mostra", "overview", "mostra le finestre/mostrami tutte le finestre/panoramica", "show the windows/show all windows/overview"),
    ("mostra", "launcher", "mostra le app/mostrami tutte le app/apri il menu", "show the apps/show all apps/open the menu"),
    ("mostra", "appunti", "mostra gli appunti copiati/cosa ho copiato", "show the clipboard/what did I copy"),
    ("mostra", "aggiornamenti", "cerca aggiornamenti/ci sono aggiornamenti/aggiorna il sistema", "check for updates/update the system"),
    ("impostazioni", "", "apri le impostazioni/impostazioni", "open settings/settings"),
    ("impostazioni", "rete", "impostazioni di rete/impostazioni wifi/apri le impostazioni wifi/apri le impostazioni di rete", "wifi settings/network settings/open wifi settings"),
    ("impostazioni", "bluetooth", "impostazioni bluetooth/apri le impostazioni bluetooth", "bluetooth settings/open bluetooth settings"),
    ("impostazioni", "audio", "impostazioni audio/apri le impostazioni audio", "sound settings/open sound settings"),
    ("impostazioni", "schermo", "impostazioni dello schermo/apri le impostazioni dello schermo", "display settings/open display settings"),
    ("impostazioni", "voce", "cosa posso dire/cosa sai fare/aiuto/quali comandi ci sono", "what can I say/help/what can you do"),
    ("impostazioni", "stampa", "impostazioni della stampante/apri le stampanti/la stampante non funziona/non riesco a stampare/la stampante non stampa", "printer settings/open printers/the printer doesn't work/I can't print"),
    ("impostazioni", "cura", "qualcosa non va/c'è un problema/non funziona internet/internet non funziona/non va internet/non si sente niente/non si sente l'audio/l'audio non funziona/il computer è lento/perché è lento/perché il computer è lento/libera spazio/il disco è pieno/ripara il computer/controlla il computer", "something is wrong/there is a problem/the internet doesn't work/internet is not working/there is no sound/the sound doesn't work/the computer is slow/why is it slow/why is the computer slow/free up space/the disk is full/repair the computer/check the computer"),
    ("cartella", "DOCUMENTS", "apri i documenti/apri la cartella documenti", "open documents/open the documents folder"),
    ("cartella", "DOWNLOAD", "apri gli scaricati/apri la cartella scaricati/apri i download", "open downloads/open the downloads folder"),
    ("cartella", "PICTURES", "apri la cartella immagini/apri la cartella delle foto", "open pictures/open the pictures folder"),
    ("cartella", "MUSIC", "apri la cartella musica", "open the music folder"),
    ("cartella", "VIDEOS", "apri la cartella video", "open the videos folder"),
    ("cestino", "apri", "apri il cestino/mostra il cestino", "open the trash/show the trash"),
    ("cestino", "svuota", "svuota il cestino", "empty the trash/empty the bin"),
    ("spegni", "sospendi", "sospendi il computer/metti in sospensione/vai a dormire", "suspend the computer/go to sleep/put the computer to sleep"),
    ("spegni", "spegni", "spegni il computer/spegni tutto/spegniti", "shut down the computer/shut down/turn off the computer"),
    ("spegni", "riavvia", "riavvia il computer/riavvia/riavviati", "restart the computer/restart/reboot the computer"),
]
CONFERMA = {("cestino", "svuota"), ("spegni", "spegni"), ("spegni", "riavvia")}
APRI = {"it": ("apri", "avvia", "lancia"), "en": ("open", "launch", "start")}
CERCA = ("cerca", "cercami", "trova", "trovami", "search", "find")
WEB = ("internet", "web", "google", "online", "rete")
FERMI = set("su sul sulla in on for per di nel nella con il la lo i gli le un una the a an mi me".split())
TESTI = {l: [(a, x, suono(parole(f)), f) for a, x, it, en in FRASI for f in (it if l == "it" else en).split("/")] for l in ("it", "en")}


def capisci(testo, app=(), lingua="it", altre=(), almeno=0):
    """app: [(nome, altro nome, …, id)].  → {"fai": azione, "con": argomento, "n": numero, "frase": quella capita, "conferma": bool}
    altre: [((azione, …), suono, frase)] degli ordini dell'app davanti: a parità valgono più di quelle di sempre"""
    w = parole(testo); s = suono(w)
    if len(s) < 3: return None
    lin = ("it", "en") if lingua == "it" else ("en", "it"); num = [int(x) for x in w if x.isdigit()]
    nuove = {f for _, f, _ in altre}
    dati = [(k[0], k, f, frase) for k, f, frase in altre] + [t for l in lin for t in TESTI[l] if t[2] not in nuove] + [("app", a[-1], suono(parole(v + " " + n)), n) for a in app for n in a[:-1] for l in lin for v in APRI[l][:2] if parole(n)]
    # "cerca …": quello che viene dopo è libero
    if len(w) > 1 and max(simile(suono(w[:1]), suono([c])) for c in CERCA) >= .8 and not any(simile(s, d[2]) > .85 for d in dati if d[0] == "mostra"):
        r = w[1:]; web = any(x in WEB for x in r[:3])
        while r and (r[0] in FERMI or r[0] in WEB): r = r[1:]
        if web or len(r) > 1:
            while r and (r[-1] in WEB or r[-1] in ("su", "in", "sul", "on", "the")): web = web or r[-1] in WEB; r = r[:-1]
        if r: return {"fai": "web" if web else "cerca", "con": _pezzo(testo, r), "frase": "", "conferma": False}
    voti = {}
    for a, x, f, frase in dati:
        if len(num) > 1 or ("#" in f) != bool(num): continue            # il numero ci vuole, e uno solo; se avanza un numero non è quella frase
        v = simile(s, f)
        if v > voti.get((a, x), (0,))[0]: voti[a, x] = (v, frase, len(f))
    if not voti: return None
    o = sorted(voti.items(), key=lambda t: -t[1][0]); (a, x), (v, frase, lungo) = o[0]; poi = o[1][1][0] if len(o) > 1 else 0
    minimo = .84 if almeno and a == "app" else max(almeno, .86) if (a, x) in CONFERMA or almeno else .84 if lungo < 8 else .74 if lungo < 13 else .72
    if v < minimo or (v < .97 and v - poi < .06): return None
    n = num[0] if "#" in x and num else None
    if a in ("volume", "luce") and n is not None and n > 100: return None
    return {"fai": a, "con": x, "n": n, "frase": frase, "conferma": (a, x) in CONFERMA}


def _pezzo(testo, r):
    """le parole da cercare come sono state dette, con accenti e maiuscole"""
    t = re.findall(r"[^\W_]+(?:['’.\-][^\W_]+)*", testo); k = [" ".join(parole(x)) for x in t]
    for i in range(len(t)):
        for j in range(len(t), i, -1):
            if " ".join(x for x in k[i:j] if x) == " ".join(r): return " ".join(t[i:j])
    return " ".join(r)
