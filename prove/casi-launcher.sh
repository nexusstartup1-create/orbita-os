# Il pannello della ricerca (SOLO=launcher APP=58): le app si vedono tutte, si cerca, si sceglie con la tastiera e col mouse
echo "— ricerca —"
L=(utilities-terminal firefox system-file-manager accessories-calculator preferences-system multimedia-player); for i in $(seq ${APP:-58}); do printf '[Desktop Entry]\nType=Application\nName=Programma %s\nExec=sh -c "echo finta%s >> /tmp/chiamate"\nIcon=%s\n' $i $i ${L[$((i%6))]} > ~/.local/share/applications/finta$i.desktop; done
mkdir -p ~/Documenti; touch ~/Documenti/bolletta-gas.pdf
printf '#!/bin/sh\necho "xdg-open $*" >> /tmp/chiamate\n' > /usr/local/bin/xdg-open; chmod +x /usr/local/bin/xdg-open
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); for i in $(seq 40); do sleep 0.5; [ "$(dock cerca 2>/dev/null)" != "null null" ] && [ -n "$(dock cerca 2>/dev/null)" ] && break; done; sleep 3
apri() { aperto launcher true || { ipc launcher; sleep 1; }; : > /tmp/chiamate; }
scrivi() { apri; wtype -s 300 -- "$1"; sleep "${2:-1.2}"; }
tasto() { wtype -s 250 -k "$1"; sleep 0.25; }
clic $(dock cerca); aperto launcher true; verifica "ricerca: il clic sulla barra la apre" $?
wtype -s 300 bolletta; sleep 1.3; : > /tmp/chiamate; wtype -s 200 -k Return; sleep 0.8; chiamato "xdg-open .*bolletta-gas.pdf"; verifica "ricerca: aperta col clic si scrive subito, e Invio apre il file" $?
clic $(dock cerca); clic $(dock cerca); aperto launcher false; verifica "ricerca: il secondo clic chiude" $?
apri; foto 00-launcher; for i in 1 2 3 4; do tasto Down; done; foto 00-launcher-frecce; tasto Return; sleep 0.8; grep -q finta /tmp/chiamate; verifica "con le frecce si arriva alle righe in basso e si apre" $?
apri; tasto Return; sleep 0.4; ! grep -qE "finta|orbita-(apri|terminal|file)|cometa" /tmp/chiamate && aperto launcher true; verifica "ricerca: Invio a campo vuoto non apre niente per sbaglio" $?; ipc chiudi; sleep 0.5
scrivi "programma 5"; foto 01-launcher-cerca; tasto Return; sleep 0.6; grep -qx finta5 /tmp/chiamate; verifica "ricerca: il primo è quello col nome giusto" $?
scrivi "programma 5"; tasto Down; tasto Return; sleep 0.6; grep -qx finta50 /tmp/chiamate; verifica "ricerca: freccia giù prende il secondo" $?
scrivi zzqx 1.6; foto 02-niente; ! chiamato "cometa" && ! chiamato "orbita-negozio" && aperto launcher true; verifica "ricerca: senza risultati non parte niente da solo" $?; tasto Return; sleep 0.6; chiamato "cometa --cerca zzqx"; verifica "ricerca: Invio sulla riga del web la cerca con Cometa" $?
apri; wtype -s 300 bolletta -k Return; sleep 2; chiamato "xdg-open .*bolletta-gas.pdf" && ! chiamato "cometa"; verifica "ricerca: Invio di corsa aspetta i file, non va sul web" $?
scrivi "> ls -la"; foto 03-comando; tasto Return; sleep 0.6; chiamato "orbita-terminal sh -c ls -la"; verifica "ricerca: > esegue nel terminale" $?
scrivi "~/Documenti"; tasto Return; sleep 0.6; chiamato "orbita-file /root/Documenti"; verifica "ricerca: ~ apre la cartella" $?
scrivi "programma 7"; wtype -s 300 -k Escape; sleep 0.8; aperto launcher false; verifica "Esc chiude" $?
apri; clic 60 10; aperto launcher false; verifica "ricerca: un clic fuori chiude" $?
# chi arriva da Windows o da Mac, e chi ha un problema
scrivi illustrator; tasto Return; sleep 0.6; chiamato "orbita-app traccia"; verifica "ricerca: Illustrator porta a Traccia" $?
scrivi photoshop; foto 04-photoshop; tasto Return; sleep 0.6; chiamato "orbita-app ritocca"; verifica "ricerca: Photoshop porta a Ritocca" $?
scrivi "gestione att"; tasto Return; sleep 0.6; chiamato "orbita-monitor"; verifica "ricerca: Gestione attività apre il Monitor" $?
scrivi fortnite; foto 05-fortnite; tasto Return; sleep 0.6; chiamato "cometa --cerca Fortnite Linux"; verifica "ricerca: Fortnite, si dice che non funziona" $?
scrivi stampante; tasto Return; sleep 0.6; chiamato "orbita-impostazioni stampa"; verifica "ricerca: stampante" $?
scrivi problema; tasto Return; sleep 0.6; chiamato "orbita-impostazioni cura"; verifica "ricerca: qualcosa non va" $?
