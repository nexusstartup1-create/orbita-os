# Configurazione iniziale, dal saluto alla scrivania (SOLO=primo)
echo "— configurazione iniziale —"
passo() { stato | jq -r .primo.passo; }
va() { clic $(stato | jq -r ".primo.$1 | map(floor) | join(\" \")") 1.1; }
printf '#!/bin/sh\necho "nmcli $*" >> /tmp/chiamate\ncase "$*" in *"IN-USE,SIGNAL,SECURITY"*) printf "*:88:WPA2:Casa\\n :61::Bar ospiti\\n :44:WPA2 WPA3:Vicino di sopra\\n :20:WPA2:Ufficio\\n";; *radio*) echo enabled;; esac\n' > /usr/local/bin/nmcli
[ "$(passo)" = ciao ]; verifica "si apre da sola col saluto" $?; foto 50-ciao; sleep 5; foto 50-ciao-2
va avanti; [ "$(passo)" = lingua ]; verifica "avanti: lingua" $?; foto 51-lingua
HC=$((H*7/10)); [ $HC -gt 660 ] && HC=660; [ $HC -lt 590 ] && HC=590; YC=$(((H*83/100-HC)/2))      # dov'è la scheda
C=$((W/2)); clic $C $((YC+256)) 0.6; wtype -d 60 "deut"; sleep 1; foto 52-lingua-cerca
clic $C $((YC+314)) 1.2; [ "$(stato | jq -r .lingua)" = de ]; verifica "cerco «deut» e scelgo il tedesco" $?; foto 53-tedesco
grep -q '^de' ~/.config/orbita/lingua; verifica "la scelta è salvata" $?
[ "$(cat ~/.config/orbita/tastiera)" = "de," ]; verifica "la tastiera la segue" $?
ipc lingua it; sleep 0.4; va avanti; [ "$(passo)" = tastiera ]; verifica "avanti: tastiera" $?; foto 54-tastiera
va avanti; sleep 1; [ "$(passo)" = wifi ]; verifica "avanti: rete" $?; foto 55-rete
va avanti; [ "$(passo)" = nome ]; verifica "avanti: nome" $?; sleep 0.5; wtype -M ctrl a -m ctrl; sleep 0.3; wtype -s 200 -d 60 "Sofia"; sleep 0.6; foto 56-nome
wtype -s 200 -k Return; sleep 1.1; [ "$(passo)" = lavoro ]; verifica "Invio nel nome: il lavoro, senza saltarlo" $?; [ "$(cat ~/.config/orbita/nome)" = Sofia ]; verifica "il nome è salvato" $?;
foto 57-lavoro; va lavoro; foto 57-lavoro-scelto; va avanti; [ "$(passo)" = aspetto ]; verifica "avanti: aspetto" $?; foto 57-aspetto
[ "$(cat ~/.config/orbita/mestiere)" = imprenditore ]; verifica "il lavoro è salvato" $?
va indietro; [ "$(passo)" = lavoro ]; verifica "indietro funziona" $?; va avanti; va avanti; [ "$(passo)" = fine ]; verifica "pronto" $?; sleep 1; foto 58-fine
wtype -s 300 -k Return; sleep 0.2; wtype -s 300 -k Return; sleep 1.6; [ -e ~/.config/orbita/configurato ] && [ "$(stato | jq -r .primo)" = null ]; verifica "Invio porta alla scrivania" $?; foto 59-scrivania
