# L'intelligenza dentro la goccia, con il motore finto (SOLO=ai; /voce come per la voce)
echo "— ai —"
cp /prove/voce-finta.sh /usr/local/bin/pw-record; chmod +x /usr/local/bin/pw-record
mkdir -p ~/.local/share/orbita/astro/ai/motore; ln -sfn /voce/casa ~/.local/share/orbita/astro/voce; cp /prove/llama-finto.py ~/.local/share/orbita/astro/ai/motore/llama-server; touch ~/.local/share/orbita/astro/ai/pronta; echo '{"scheda":false}' > ~/.local/share/orbita/astro/ai/scelta
sed -i 's/^R = \[/R = [("appuntamento", "Gentile dottoressa, le scrivo per chiederle un appuntamento martedì prossimo. Resto in attesa di una sua conferma e la ringrazio. Cordiali saluti."), /' ~/.local/share/orbita/astro/ai/motore/llama-server
cp /voce/a/28-Alice.wav /tmp/parla.wav; ipc voce comandi; sleep 5.5; ipc voce lascia
for i in $(seq 60); do stato | jq -e '.voce[0]=="dice"' >/dev/null && break; sleep .1; done; sleep .25; foto 90-scrive; stato | jq -e '.voce[0]=="dice" and (.voce[4]|not)' >/dev/null; verifica "la risposta si vede mentre arriva" $?
sleep 2; foto 91-risposta; stato | jq -e '.voce[4] and (.voce[3]|endswith("saluti."))' >/dev/null; verifica "la risposta è intera" $?; stato | jq -c .voce
sed -i 's/("appuntamento", "[^"]*")/("appuntamento", " ".join(["Questa è una risposta lunga che deve stare dentro la goccia senza uscire dai bordi."] * 9))/' ~/.local/share/orbita/astro/ai/motore/llama-server; for p in $(grep -lz 'ai/motore/llama-server' /proc/[0-9]*/cmdline 2>/dev/null | grep -vE 'self|thread'); do p=${p%/cmdline}; kill "${p#/proc/}"; done; ipc voce chiudi; sleep 1
ipc voce comandi; sleep 5.5; ipc voce lascia; sleep 7; foto 92-lunga; stato | jq -e '.voce[0]=="dice" and .voce[4]' >/dev/null; verifica "la risposta lunga" $?
ipc voce chiudi; sleep .7; stato | jq -e '.voce[0]==""' >/dev/null; verifica "si chiude" $?
orbita-impostazioni voce >/dev/null 2>&1 & sleep 4; foto 94-impostazioni
