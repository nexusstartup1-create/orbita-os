# La goccia che diventa il notch dei MacBook (SOLO=notch; RIS=1512x982 schermo intero, RIS=1512x945 con la striscia spenta)
echo "— notch —"
P='{"stato":"lavora","che":"presentazione","tema":"napoleone","testo":"Scrivo la diapositiva %1","con":"3 di 8","quanto":0.42,"inizio":true}'
cat > /tmp/astro <<'E2'
#!/usr/bin/python3 -u
import sys, json, threading, time
di = lambda **o: print(json.dumps(o), flush=True)
def onda():
    for i in range(80): di(livello=.5 + .4 * (i % 5) / 5); time.sleep(.04)
for r in sys.stdin:
    r = r.strip()
    if r == "comandi": di(stato="ascolta", modo=r); threading.Thread(target=onda, daemon=True).start()
    elif r in ("fine", "libero"): di(stato="lavora", che="presentazione", tema="napoleone", testo="Scrivo la diapositiva %1", con="3 di 8", quanto=.42, inizio=True)
    elif r == "smetti": di(stato="dice", testo="perché il cielo è blu", dice="Il cielo è blu perché l'aria sparge la luce azzurra del Sole molto più di quella rossa.", finito=True)
E2
rm -f /usr/local/bin/orbita-astro; install -m755 /tmp/astro /usr/local/bin/orbita-astro
foto n0-riposo; ipc voce comandi; sleep .15; foto n1-apre; sleep 1; foto n1-ascolta; ipc voce lascia; sleep 1.3; foto n2-lavora
stato | jq -e '.voce[0]=="lavora"' >/dev/null; verifica "il notch si allarga" $?
clic $((W/2+150)) $((H*1000/W>640 ? 77 : 40)) 1; ipc voce chiudi; sleep .25; foto n3-chiude; sleep 1; foto n4-chiuso
notify-send -a Messaggi "Ada" "Ci vediamo alle otto?"; sleep 1.4; foto n5-notifica
