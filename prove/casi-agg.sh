# Il pannello degli aggiornamenti in ogni momento: cerca, ultima versione, versione nuova, in volo, errore
A=/usr/local/bin/orbita-aggiorna; rm -f $A; mkdir -p /run/orbita-aggiorna; J=/run/orbita-aggiorna/stato.json
risponde() { printf '#!/bin/sh\n[ "$1" = controlla ] || { echo "aggiorna $1" >> /tmp/chiamate; exit; }\nsleep %s\ncat <<X\n%s\nX\n' "${2:-0}" "$1" > $A; chmod +x $A; }
lavora() { printf '{"fase":"%s","testo":"%s","passo":%s,"tot":6,"ora":%s}' "$1" "$2" "$3" "$(date +%s)" > $J.t; mv $J.t $J; }
qs kill -c orbita; sleep 1
echo '{"fase":"nulla","ora":0}' > $J
risponde '{"stato":"aggiornato","installata":"0.9.28","precedente":"0.9.27"}' 2; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5
ipc aggiornamenti; sleep 1.2; foto 70-cerca; sleep 2.2; aperto sheet '"updates"'; verifica "aggiornamenti: si apre" $?; foto 71-ultima; vuoto
risponde '{"stato":"nuovo","versione":"0.9.28","installata":"0.9.27","precedente":"0.9.26","novita_en":["Terminal: the star is now a real film, redrawn in characters","Notifications: stacked cards and 3D objects","Updates: a rocket that really takes off","Windows: they close much faster"],"novita":["Terminale: la stella ora è un sistema solare in 3D, con la telecamera che si muove","Notifiche: carte impilate e oggetti 3D al posto dei simboli","Aggiornamenti: un razzo che parte davvero","Finestre molto più pronte a chiudersi"]}'
ipc aggiornamenti; sleep 1.6; foto 72-nuova
x=$((W/2-500+48+90)); y=$((H/2+300-34-36-16-27))
: > /tmp/chiamate; clic $x $y 1; chiamato "aggiorna installa"; verifica "aggiornamenti: il pulsante installa" $?
sleep 0.8; foto 72-motori; lavora scarico "Scarico e controllo il pacchetto" 1; sleep 1.2; aperto sheet '"updates"'; verifica "aggiornamenti: si vede il volo" $?; foto 73-parte; sleep 1.5; foto 73-su; for n in 2 3 4 5; do lavora installo "Copio la versione nuova" $n; sleep 2.9; foto 74-volo-$n; done
risponde '{"stato":"aggiornato","installata":"0.9.28","precedente":"0.9.27"}'; lavora fatto "Fatto: hai Orbita 0.9.28." 6; sleep 3; foto 75-fatto
ipc tema scuro; sleep 3; ipc aggiornamenti; sleep 0.6; vuoto; ipc quick; sleep 1.5; foto 76-rapide-notte
notify-send -a Posta "Ciao" "Primo messaggio di prova"; notify-send -a Posta "Riunione alle 15" "Porta il computer"; notify-send -a Posta "Terza" "x"; notify-send -a Calendario "Dentista" "Domani alle 9"; sleep 1; foto 77-notifiche-notte; ipc tema chiaro; sleep 3; foto 78-notifiche
