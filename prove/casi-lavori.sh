# I lavori lunghi dentro la goccia, con un Astro finto che dice a che punto è (SOLO=lavori)
echo "— lavori —"
cat > /tmp/astro <<'P'
#!/usr/bin/python3 -u
import sys, json, threading, time
di = lambda **o: print(json.dumps(o), flush=True); stop = threading.Event()
def lavora():
    for i in range(1, 60):
        if stop.is_set(): di(stato="fermato"); return
        try: q = open("/tmp/fine").read().strip()
        except OSError: q = ""
        if q: open("/tmp/fine", "w").write(""); di(**json.loads(q)); return
        di(stato="lavora", che="presentazione", tema="napoleone", testo="Scrivo la diapositiva %1", con="3 di 8", quanto=.42, inizio=i == 1); time.sleep(.4)
for r in sys.stdin:
    r = r.strip()
    if r == "comandi": di(stato="ascolta", modo=r)
    elif r in ("fine", "libero"): stop.clear(); threading.Thread(target=lavora, daemon=True).start()
    elif r == "smetti": stop.set()
    elif r == "annulla": di(stato="via")
P
rm -f /usr/local/bin/orbita-astro; install -m755 /tmp/astro /usr/local/bin/orbita-astro
e() { stato | jq -r '.voce[0]'; }; via() { ipc voce chiudi; sleep .5; }
parti() { ipc voce comandi; sleep .8; ipc voce lascia; sleep 1.4; }
parti; foto 95-lavora; [ "$(e)" = lavora ]; verifica "si vede a che punto è" $?
ipc voce comandi; sleep 1.2; [ "$(e)" = ascolta ]; verifica "intanto si può parlare" $?
printf '{"stato":"pronto","che":"presentazione","tema":"Napoleone Bonaparte","file":"/x"}' > /tmp/fine; sleep 1; [ "$(e)" = ascolta ]; verifica "la fine non interrompe chi parla" $?
via; sleep .6; [ "$(e)" = pronto ]; verifica "appena libero lo dice" $?; sleep .6; foto 96-pronta; via
printf '{"stato":"pronto","che":"foglio","tema":"Popolazione delle regioni","file":"/x"}' > /tmp/fine2; parti; mv /tmp/fine2 /tmp/fine; sleep 1.6; foto 96-foglio; [ "$(e)" = pronto ]; verifica "un foglio pronto" $?; via
parti; clic $((W/2+235)) 47 1.2; [ "$(e)" = "" ]; verifica "Nascondi" $?
printf '{"stato":"pronto","che":"prompt","tema":"Pizzeria Brandi","file":"/x","dentro":true,"copiato":true}' > /tmp/fine; sleep 1.6; foto 97-prompt; [ "$(e)" = pronto ]; verifica "nascosto, ma alla fine torna" $?; via
parti; clic $((W/2+130)) 47 1.4; [ "$(e)" = "" ]; verifica "Annulla" $?
parti; [ "$(e)" = lavora ]; verifica "e si può ricominciare" $?
printf '{"stato":"errore","testo":"Non ho trovato abbastanza su «%%1»","con":"zorgblat","lavoro":true}' > /tmp/fine; sleep 1.4; foto 98-errore; [ "$(e)" = errore ]; verifica "se non trova niente lo dice" $?
