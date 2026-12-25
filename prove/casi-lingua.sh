# La scrivania in un'altra lingua (LINGUA=xx): solo foto, da guardare
echo "— lingua $LINGUA —"
[ "$(stato | jq -r .lingua)" = "$LINGUA" ]; verifica "parte in $LINGUA" $?
foto l0-scrivania; ipc quick; sleep 1.2; foto l1-rapide; ipc quick; sleep 0.8; ipc launcher; sleep 1.2; foto l2-launcher; ipc launcher; sleep 0.8
notify-send -a Focus "Tempo finito" "Pausa di 5 minuti, poi si riparte."; sleep 1.2; foto l3-notifica
ipc modi; sleep 1.2; foto l4-modi; ipc modi; sleep 0.8; ipc setup; sleep 2; stato | jq -r '.primo.avanti | map(floor) | join(" ")' | { read x y; clic $x $y 1.2; }; foto l5-primo
