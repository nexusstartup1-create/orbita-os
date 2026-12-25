# Chiavette e dischi (SOLO=dischi): orbita-dischi è finto e racconta quello che c'è in /tmp/dischi.json
mkdir -p "/tmp/usb/VACANZE"; cp /usr/share/orbita/*.png /tmp/usb/VACANZE/ 2>/dev/null
rm -f /usr/local/bin/orbita-dischi; cat > /usr/local/bin/orbita-dischi <<'X'
#!/bin/bash
echo "orbita-dischi $*" >> /tmp/chiamate; J=/tmp/dischi.json
s() { jq -c --arg d "$1" --arg s "$2" --arg m "$3" '.dischi |= map(if .disco==$d then .stato=$s | .parti[0].dove=$m else . end)' $J > $J~; mv $J~ $J; }
case $1 in
guarda) l=""; while :; do n=$(cat $J); [ "$n" != "$l" ] && { echo "$n"; l=$n; }; sleep 0.15; done ;;
monta) sleep 0.8; s $2 pronta /tmp/usb/VACANZE; echo '{"ok":true,"msg":""}' ;;
espelli) sleep 0.6; if [ -e /tmp/inuso ]; then echo '{"ok":false,"msg":"È in uso: chiudi Note e riprova."}'; else s $2 espulsa ""; echo '{"ok":true,"msg":""}'; fi ;;
contenuto) echo '{"byte":{"foto":9000000000,"video":6000000000,"documenti":500000000},"quanti":{"foto":1240,"video":18,"documenti":62},"file":1320,"tutto":true,"foto":[]}' ;;
esac
X
chmod +x /usr/local/bin/orbita-dischi
uno() { echo "{\"id\":\"$1-$2\",\"disco\":\"$1\",\"tipo\":\"$3\",\"nome\":\"$4\",\"marca\":\"SanDisk Ultra\",\"tot\":32000000000,\"stato\":\"$5\",\"ferma\":false,\"parti\":[{\"dev\":\"/dev/$1\",\"nome\":\"$4\",\"fs\":\"exfat\",\"dove\":\"\",\"tot\":32000000000,\"libero\":14000000000,\"sola\":false,\"stato\":\"$5\"}]}"; }
metti() { local IFS=,; echo "{\"dischi\":[$*],\"muta\":\"\"}" > /tmp/dischi.json~; mv /tmp/dischi.json~ /tmp/dischi.json; }
dsk() { [ "$(stato | jq -c ".disco[$1]")" = "$2" ]; }
echo "— dischi —"
metti; for p in /proc/[0-9]*; do tr '\0' ' ' < $p/cmdline 2>/dev/null | grep -q "python3.*orbita-dischi guarda" && kill ${p#/proc/}; done
sleep 9      # la shell riprova da sola ad ascoltare
[ "$(stato | jq -c .dischi)" = "[]" ]; verifica "dischi: niente collegato, niente in vista" $?
: > /tmp/chiamate; metti "$(uno sdb 1 chiavetta VACANZE chiusa)"; sleep 0.8; dsk 0 true; verifica "dischi: appena collegata compare il pannello" $?
sleep 1.6; chiamato "orbita-dischi monta sdb" && dsk 1 '"pronta"' && chiamato "orbita-suono collega"; verifica "dischi: si apre da sola, col suo suono" $?; foto 40-chiavetta
sleep 10; dsk 0 false; verifica "dischi: il pannello se ne va da solo" $?
clic $(dock disco0) 1; dsk 0 true && aperto quick false; verifica "dischi: il clic nel dock lo riapre" $?
: > /tmp/chiamate; touch /tmp/inuso; clic $((W-300)) $((H-131)) 1.6; dsk 3 '"È in uso: chiudi Note e riprova."'; verifica "dischi: se è in uso dice da chi" $?; foto 41-in-uso
rm /tmp/inuso; clic $((W-300)) $((H-131)) 1.6; dsk 1 '"espulsa"' && dsk 3 '""'; verifica "dischi: espelli" $?; foto 42-espulsa
: > /tmp/chiamate; sleep 1; ! grep -q "monta" /tmp/chiamate; verifica "dischi: quella espulsa non si riapre da sola" $?
metti; sleep 1; dsk 0 false; verifica "dischi: staccata dopo l'espulsione, sparisce in silenzio" $?
metti "$(uno sdb 2 chiavetta VACANZE chiusa)"; sleep 2.2; metti; sleep 0.8; dsk 1 '"via"'; verifica "dischi: strappata via, avvisa" $?
metti "$(uno sdb 3 disco Archivio chiusa)" "$(uno sdc 4 scheda Reflex chiusa)"; sleep 3.2; [ "$(stato | jq -c '[.dischi[][2]]')" = '["pronta","pronta"]' ]; verifica "dischi: due insieme, aperti tutti e due" $?; foto 43-due
metti "$(uno sdb 3 disco Archivio pronta)"; sleep 1; foto 44-disco
metti; sleep 10; : > /tmp/chiamate; metti "$(uno sda 5 scheda 'Lettore di schede' lettore)"; sleep 1.5; dsk 0 true && dsk 1 '"lettore"' && ! chiamato "orbita-dischi monta"; verifica "dischi: lettore senza scheda, si spiega e non prova ad aprirlo" $?; foto 45-lettore
metti "$(uno sda 6 scheda Reflex chiusa)"; sleep 2.5; dsk 0 true && dsk 1 '"pronta"'; verifica "dischi: messa la scheda si apre" $?
sleep 10; metti "$(uno sda 7 scheda 'Lettore di schede' lettore)"; sleep 1; dsk 1 '"via"'; verifica "dischi: scheda tolta dal lettore senza espellere, avvisa" $?
