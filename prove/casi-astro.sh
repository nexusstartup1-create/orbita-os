# Il notch di Astro in tutti i suoi stati, con un motore finto (SOLO=astro)
echo "— il notch di Astro —"
cat > /tmp/astro <<'E2'
#!/usr/bin/python3 -u
import sys, json, threading, time, math
di = lambda **o: print(json.dumps(o), flush=True)
T = "Il cielo è blu perché l'aria sparge la luce azzurra del Sole molto più di quella rossa. Al tramonto la luce attraversa più aria, e agli occhi arriva quasi solo l'arancio."
def onda(n=90):
    for i in range(n): di(livello=.45 + .45 * abs(math.sin(i / 4))); time.sleep(.04)
def parla():
    w = T.split()
    for i in range(3, len(w), 3): di(stato="dice", testo="perché il cielo è blu", dice=" ".join(w[:i])); time.sleep(.09)
    di(stato="dice", testo="perché il cielo è blu", dice=T, finito=True); onda(200)
for r in sys.stdin:
    r = r.strip()
    if r == "comandi": di(stato="ascolta", modo=r); threading.Thread(target=onda, daemon=True).start()
    elif r in ("fine", "libero"): di(stato="penso")
    elif r.startswith("compito"): threading.Thread(target=parla, daemon=True).start()
    elif r == "si": di(stato="conferma", fai="spegni", cosa="spegni", testo="spegni il computer")
E2
rm -f /usr/local/bin/orbita-astro; install -m755 /tmp/astro /usr/local/bin/orbita-astro; pkill -f orbita-astro; sleep .5
hyprctl dispatch orbita:goccia notch 2>/dev/null | grep -q "^ok" && echo "   lo disegna il compositore" || echo "   lo disegna la shell (qui il plugin non c'è)"
ipc voce comandi; sleep .12; foto a0-spunta; sleep 1; foto a1-ascolta; sleep .3; foto a2-ascolta; ipc voce lascia; sleep .9; foto a3-pensa
ipc astro "perché il cielo è blu"; sleep .5; foto a4-scrive; sleep 2; foto a5-parla; stato | jq -e '.voce[0]=="dice"' >/dev/null; verifica "si allarga e parla" $?
ipc voce chiudi; sleep .12; foto a6-chiude; sleep 1; foto a7-chiuso; stato | jq -e '.voce[0]==""' >/dev/null; verifica "rientra" $?
