# Casi delle prove dei clic (li carica prova-clic.sh). Le posizioni del dock le dice la shell stessa.
CX=$((W/2)); vuoto() { clic 40 $((H/3)) 0.6; }
foto 01-scrivania
stato | jq -c '{dock,scuro}'
echo "— dock —"
n0=$(wc -l < /tmp/chiamate)
for a in File Cometa Terminale; do
  : > /tmp/chiamate; clic $(dock $a) 0.9; [ -s /tmp/chiamate ]; verifica "dock: clic su $a lancia qualcosa" $?
done
clic $(dock cerca); aperto launcher true; verifica "dock: la barra di ricerca apre il launcher" $?
foto 02-launcher
echo "— launcher —"
# scrive nel launcher, fotografa, preme Invio (una sola tastiera per volta: aprirne due perde dei tasti)
cerca() { aperto launcher true || { ipc launcher; sleep 0.8; }; : > /tmp/chiamate; wtype -s 500 "$1" -s 2300 -k Return & sleep 2.3; foto "$2"; wait $!; sleep 0.8; }
cerca "12,5*4" 03-calcolo
[ "$(wl-paste -n 2>/dev/null)" = 50 ]; verifica "launcher: 12,5*4 copia 50" $?
aperto launcher false; verifica "launcher: Invio chiude" $?
mkdir -p ~/Documenti/relazioni; touch ~/Documenti/relazioni/relazione-finale.txt
cerca relazion 04-file; chiamato "orbita-file .*relazioni"; verifica "launcher: trova e apre una cartella" $?
cerca "volume 40" 04b-volume; chiamato "wpctl set-volume.*40%" && chiamato "orbita-suono volume"; verifica "launcher: volume 40" $?
cerca "tema scuro" 05-impostazione; sleep 3; aperto scuro true; verifica "launcher: tema scuro" $?
foto 06-scrivania-notte
ipc launcher; sleep 0.8; wtype -s 500 a -s 900 -k Escape & sleep 1.2; foto 07-launcher-notte; wait $!; sleep 0.5; aperto launcher false; verifica "launcher: Esc chiude" $?
echo "— impostazioni rapide e notifiche —"
notify-send -a Posta "Ciao" "Primo messaggio di prova"; notify-send -a Posta "Riunione alle 15" "Porta il computer"; notify-send -a Calendario "Dentista" "Domani alle 9"; sleep 1.2
aperto notifiche 3; verifica "notifiche: tre nello storico" $?; foto 08-isola
sleep 7; clic $(dock stato); aperto quick true; verifica "dock: lo stato apre le impostazioni" $?
foto 09-impostazioni-notte
ipc tema chiaro; sleep 3.5; aperto scuro false; verifica "tema: torna chiaro" $?; foto 10-impostazioni
clic $(dock stato); aperto quick false; verifica "dock: secondo clic chiude" $?
vuoto
echo "— cestino —"
for i in 1 2 3; do echo x > ~/Documenti/da-buttare-$i.txt; done
orbita-cestino butta ~/Documenti/da-buttare-*.txt; sleep 2; aperto cestino 3; verifica "cestino: ne conta tre senza aspettare" $?
clic $(dock cestino); aperto trash true; verifica "cestino: il clic lo apre" $?; foto 11-cestino
# svuota: arriva il camion e il cestino si svuota davvero (il pulsante lo cerca il lettore di posizioni della prova)
ipc svuota; sleep 1.2; aperto camion true; verifica "cestino: arriva il camion" $?
T0=$(date +%s); for i in $(seq 40); do sleep 0.5; case $i in 1|3|5|7|9|11|13|15|17|19) foto 12-camion-$i;; esac; aperto camion false && break; done; echo "  (camion: $(($(date +%s)-T0)) s)"
aperto camion false; verifica "cestino: il camion se ne va" $?
sleep 1; aperto cestino 0 && [ -z "$(ls -A ~/.local/share/Trash/files 2>/dev/null)" ]; verifica "cestino: svuotato davvero" $?
chiamato "orbita-suono camion"; verifica "suoni: camion" $?
echo "— pannelli —"
ipc aggiornamenti; sleep 1.5; aperto sheet '"updates"'; verifica "aggiornamenti: si apre" $?; foto 13-aggiornamenti
ipc backup; sleep 1.5; aperto sheet '"backup"'; verifica "backup: si apre" $?; foto 14-backup
vuoto; aperto sheet '""'; verifica "pannelli: un clic fuori li chiude" $?
ipc tema scuro; sleep 3; ipc aggiornamenti; sleep 1; foto 15-aggiornamenti-notte; vuoto
clic $(dock stato); foto 16-impostazioni-gruppi; sleep 0.2
n=$(stato | jq .dnd); [ "$n" = false ]; verifica "stato: non disturbare spento" $?
vuoto
