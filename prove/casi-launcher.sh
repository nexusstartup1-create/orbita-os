# il launcher con tante app: devono vedersi tutte (SOLO=launcher APP=58)
echo "— launcher pieno —"
L=(utilities-terminal firefox system-file-manager accessories-calculator preferences-system multimedia-player); for i in $(seq ${APP:-58}); do printf '[Desktop Entry]\nType=Application\nName=Programma %s\nExec=sh -c "echo finta%s >> /tmp/chiamate"\nIcon=%s\n' $i $i ${L[$((i%6))]} > ~/.local/share/applications/finta$i.desktop; done
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5
ipc launcher; sleep 1.6; foto 00-launcher; wtype -s 400 -k Down -s 250 -k Down -s 250 -k Down -s 250 -k Down -s 250 -k Return; sleep 1.2; grep -q finta /tmp/chiamate; verifica "con le frecce si arriva alle righe in basso e si apre" $?
ipc launcher; sleep 1; wtype -s 400 "programma 5"; sleep 1.2; foto 01-launcher-cerca; wtype -s 300 -k Escape; sleep 0.8; aperto launcher false; verifica "Esc chiude" $?
