# Il cursore di Astro in tutti i suoi stati, vicino ai bordi e in corsa, con un motore finto che fa quello che legge in /tmp/copione-cursore (SOLO=cursore, TEMA=scuro per la notte)
echo "— il cursore di Astro —"
cat > /tmp/astro <<'E2'
#!/usr/bin/python3 -u
import sys, os, threading, time
def copione():
    if not os.path.exists("/tmp/copione-cursore"): os.mkfifo("/tmp/copione-cursore")
    while True:
        for r in open("/tmp/copione-cursore"): print(r.strip(), flush=True)
threading.Thread(target=copione, daemon=True).start()
for r in sys.stdin:
    if r.strip() == "smetti": print('{"stato":"fermato"}', flush=True)
E2
rm -f /usr/local/bin/orbita-astro; install -m755 /tmp/astro /usr/local/bin/orbita-astro
for _ in $(seq 90); do [ -p /tmp/copione-cursore ] && break; sleep .2; done; sleep .4
T=${TEMA:-chiaro}; di() { printf '%s\n' "$1" > /tmp/copione-cursore; }
# va FA TESTO CON X Y [PASSO]
va() { di "{\"stato\":\"agisce\",\"fa\":\"$1\",\"testo\":\"$2\",\"con\":\"$3\",\"x\":${4:-null},\"y\":${5:-null},\"passo\":[${6:-}]}"; }
ag() { stato | jq -r '.agente[0]'; }
di '{"stato":"agisce","fa":"pensa","testo":"Penso","con":"","inizio":true}'; sleep .9; foto "k1-pensa-$T"; [ "$(ag)" = true ]; verifica "esce e pensa" $?
va clic "Clicco «%1»" "Conferma" $((W/2)) $((H/2)) 2,5; sleep .66; foto "k2-clic-$T"; sleep .12; foto "k3-onda-$T"; sleep 4.5; foto "k4-dopo-$T"
va scrive "Scrivo «%1»" "Ci vediamo domani" $((W/2-200)) $((H/2+80)) 3,5; sleep .8; foto "k5-scrive-$T"
va fa "Scorro la pagina" "" $((W/2)) $((H*55/100)) 4,5; sleep .8; foto "k6-fa-$T"
n=0; for p in "3 3 alto-sinistra" "$((W-3)) 3 alto-destra" "3 $((H-3)) basso-sinistra" "$((W-3)) $((H-3)) basso-destra" "$((W/2)) $((H-3)) basso" "$((W-3)) $((H/2)) destra" "$((W/2)) $((H-60)) quasi-basso"; do
  set -- $p; n=$((n+1)); va clic "Apro «%1»" "Un nome piuttosto lungo per vedere dove finisce la scritta" $1 $2 5,5; sleep 1.2; foto "k7-$n-$3-$T"; done
# il bersaglio cambia mentre è in viaggio
va clic "Clicco «%1»" "Uno" 200 200; sleep .22; va clic "Clicco «%1»" "Due" $((W-200)) 300; sleep .2; va clic "Clicco «%1»" "Tre" 300 $((H-250)); sleep .1; foto "k8-corsa-$T"; sleep .9; foto "k9-arrivo-$T"
ipc astro ferma; sleep 1.1; foto "k10-rientra-$T"; [ "$(ag)" = false ]; verifica "si ferma e rientra" $?
touch ~/.config/orbita/meno-movimento; sleep 2; di '{"stato":"agisce","fa":"pensa","testo":"Penso","con":"","inizio":true}'; sleep .2; va clic "Clicco «%1»" "Conferma" $((W/2)) $((H/2)); sleep .5; foto "k11-senza-movimento-$T"
[ "$(ag)" = true ]; verifica "con meno movimento lavora lo stesso" $?; rm -f ~/.config/orbita/meno-movimento; di '{"stato":"fermato"}'; sleep .8
