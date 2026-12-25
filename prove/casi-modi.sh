# Prove delle modalità (SOLO=modi)
echo "— modalità —"
clic $(dock modo); aperto modi true; verifica "dock: la luna apre le modalità" $?; foto 17-modi
ipc chiudi; ipc modo riposo; for i in 1 2 3 4 5; do sleep 0.12; foto 18a-onda-$i; done; ipc modi; sleep 2; aperto modo '"riposo"' && aperto scuro true && chiamato "orbita-modo riposo"; verifica "modalità: Riposo accende il tema scuro" $?; foto 18-modi-riposo
ipc modo silenzio; sleep 0.5; notify-send -a Posta "In silenzio" "non deve comparire"; sleep 1; aperto isola false; verifica "modalità: in silenzio non avvisa" $?
notify-send -u critical -a Sistema "Batteria" "questa sì"; sleep 1; aperto isola true; verifica "modalità: quelle urgenti passano" $?
ipc modo lavoro; sleep 1; aperto modo '"lavoro"'; verifica "modalità: Concentrazione" $?; foto 19-modi-lavoro
ipc modo normale; sleep 1; aperto dnd false; verifica "modalità: si spegne" $?; vuoto
# il pannello: oggetti, opzioni, durata, notte (le posizioni le dice lui)
dove() { stato | jq -r ".modiDove[\"$1\"] | \"\(.[0]) \(.[1])\""; }
ipc tema chiaro; sleep 3.5; clic $(dock modo); foto 17b-modi-chiaro; clic $(dove cinema); aperto modo '"cinema"'; verifica "modalità: un clic sull'oggetto la accende" $?; sleep 3.5; aperto scuro true; verifica "modalità: Cinema è scura" $?; foto 20-modi-cinema; x1=$(dove notte); ipc modo gioco; sleep 0.8; [ "$x1" = "$(dove notte)" ]; verifica "modalità: il pannello resta fermo" $?; ipc modo cinema; sleep 3
clic $(dove scuro) 3.5; aperto scuro false && aperto modo '"cinema"' && jq -e '.cinema.scuro == false' ~/.config/orbita/modi.json >/dev/null; verifica "modalità: tolto il tema scuro torna chiaro e se lo ricorda" $?
clic $(dove caldo); aperto modoFx '"cinema caldo"' && chiamato "orbita-modo cinema caldo"; verifica "modalità: aggiunta la luce calda" $?
notify-send -u critical -a Prova Urgente; sleep 0.8; aperto isola false; verifica "modalità: Cinema ferma anche le urgenti" $?
clic $(dove ora); [ "$(stato | jq '.modoFino > 0')" = true ]; verifica "modalità: durata di un'ora" $?; foto 21-modi-cinema-ora
clic $(dove zitte); aperto dnd false && aperto modo '"cinema"'; verifica "modalità: senza silenzio le notifiche tornano" $?
clic $(dove gioco); aperto modoFx '"gioco leggero"'; verifica "modalità: Gioco toglie gli effetti" $?; foto 22-modi-gioco
clic $(dove gioco); aperto modo '""'; verifica "modalità: un altro clic la spegne" $?
clic $(dove notte); sleep 0.4; aperto notteOn true; verifica "modalità: silenzio di notte acceso" $?; clic $(dove piu); aperto notteDa 1365; verifica "modalità: l'ora della notte si cambia" $?; foto 23-modi-notte; ipc modo silenzio; sleep 1; for i in 1 2 3; do notify-send -a Posta "Messaggio $i" "in attesa"; done; sleep 1.5; foto 23b-modi-silenzio; ipc modo normale; sleep 0.5
clic $(dove notte); aperto notteOn false; verifica "modalità: silenzio di notte spento" $?; vuoto
# da sole: Cinema con un video a tutto schermo, Gioco con un gioco; e le pause di lavoro
ipc modoAuto mpv 2; aperto modo '""'; verifica "da sola: se non l'hai scelto non succede niente" $?
ipc modo cinema; sleep 0.5; clic $(dock modo); clic $(dove sola); jq -e '.cinema.auto' ~/.config/orbita/modi.json >/dev/null; verifica "da sola: scelta dal pannello" $?; foto 24-modi-sola; ipc modo normale; vuoto
ipc modoAuto mpv 1; aperto modo '""'; verifica "da sola: una finestra solo ingrandita non conta" $?
ipc modoAuto mpv 2; aperto modo '"cinema"'; verifica "da sola: il video accende Cinema" $?; ipc modoAuto kitty 0; aperto modo '""'; verifica "da sola: finito il video si spegne" $?
ipc modoAuto mpv 2; ipc modo normale; ipc modoAuto mpv 2; aperto modo '""'; verifica "da sola: spenta a mano resta spenta" $?; ipc modoAuto kitty 0
ipc modo lavoro; ipc modoAuto mpv 2; ipc modoAuto kitty 0; aperto modo '"lavoro"'; verifica "da sola: non tocca quella accesa da te" $?
ipc modoOpzione lavoro ciclo true; ipc modoFine; sleep 1.6; aperto pausa true && aperto modo '""'; verifica "lavoro: finito il tempo parte la pausa" $?
clic $(dock modo); foto 25-modi-pausa; ipc modoFine; sleep 1.6; aperto modo '"lavoro"' && aperto pausa false; verifica "lavoro: finita la pausa si riparte" $?; foto 26-modi-lavoro; ipc modoTempo 640; sleep 1.5; foto 26b-modi-torre
ipc modo normale; aperto pausa false; verifica "lavoro: spento a mano niente pausa" $?; vuoto
