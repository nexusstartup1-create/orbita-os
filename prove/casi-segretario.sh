# Astro segretario: impegni e promemoria sulla scrivania, e il lavoro in Impostazioni (SOLO=segretario). Niente cervello: capisce da sé
echo "— segretario —"
detto() { sleep .4; for i in $(seq 50); do stato | jq -e '.voce[0]=="dice"' >/dev/null && break; sleep .1; done; sleep .3; stato | jq -r '.voce[3]'; }
printf '#!/bin/sh\necho "notify-send $*" >> /tmp/avvisi\nexec /usr/bin/notify-send "$@"\n' > /usr/local/bin/notify-send; chmod +x /usr/local/bin/notify-send
ipc astro "domani alle nove ricordami di chiamare Anna"; D=$(detto); echo "$D"; echo "$D" | grep -q "chiamare Anna"; verifica "promemoria" $?; foto s1-promemoria
ipc voce chiudi; sleep .5; ipc astro "ho una riunione con Rossi domani alle 15"; detto | grep -q Rossi; verifica "appuntamento" $?
ipc voce chiudi; sleep .5; ipc astro "che impegni ho domani?"; D=$(detto); echo "$D"; echo "$D" | grep -qi "Anna.*Rossi"; verifica "legge l'agenda" $?; foto s2-agenda; ipc voce chiudi
python3 - <<'P'
import json, os, time
p = os.path.expanduser("~/.config/orbita/agenda.json"); v = json.load(open(p)); v.append({**v[0], "id": 99, "quando": int(time.time()) + 1, "prima": 0, "detto": False, "cosa": "Spegnere il forno"}); json.dump(v, open(p + ".n", "w")); os.replace(p + ".n", p)
P
for i in $(seq 40); do grep -q forno /tmp/avvisi 2>/dev/null && break; sleep .5; done; grep -q forno /tmp/avvisi; verifica "avvisa quando è ora" $?; sleep .6; foto s3-avviso
sleep 16; [ "$(grep -c forno /tmp/avvisi)" = 1 ]; verifica "avvisa una volta sola" $?
echo "altro:Avvocato" > ~/.config/orbita/mestiere; orbita-impostazioni voce 2>&1 | tail -4 & sleep 5; foto s4-impostazioni
