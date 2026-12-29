# Appunti, cattura, miniatura e impostazioni (li carica prova-clic.sh con SOLO=nuovi)
echo "— appunti —"
orbita-appunti svuota; sleep 0.3
lista() { orbita-appunti lista; }
printf 'prima cosa copiata' | wl-copy; sleep 0.7; printf '#1F7CF0' | wl-copy; sleep 0.7; seq 1 30 | wl-copy; sleep 0.7
grim -g "0,0 400x260" /tmp/pezzo.png; wl-copy -t image/png < /tmp/pezzo.png; sleep 0.9
printf 'file:///root/Documenti/bolletta%%20luce.pdf\r\n' | wl-copy -t text/uri-list; sleep 0.7
[ "$(lista | jq -c '[.[].tipo]')" = '["file","immagine","testo","testo","testo"]' ]; verifica "appunti: ricorda testo, immagini e file" $?
lista | jq -e '.[0].mostra=="bolletta luce.pdf"' >/dev/null; verifica "appunti: i file hanno il loro nome" $?
printf 'prima cosa copiata' | wl-copy; sleep 0.7; [ "$(lista | jq length)" = 5 ] && lista | jq -e '.[0].mostra=="prima cosa copiata"' >/dev/null; verifica "appunti: niente doppioni" $?
[ "$(stat -c %a $XDG_RUNTIME_DIR/orbita-appunti)" = 700 ]; verifica "appunti: li legge solo l'utente" $?
ipc appunti; sleep 1.2; aperto appunti true && aperto copiati 5; verifica "appunti: il pannello si apre con tutto" $?; foto 30-appunti
wtype -s 500 bollet; sleep 0.6; foto 31-appunti-cerca; : > /tmp/chiamate; wtype -s 400 -k Return; sleep 1.2
aperto appunti false && [ "$(wl-paste -n -t text/uri-list | tr -d '\r\n')" = 'file:///root/Documenti/bolletta%20luce.pdf' ]; verifica "appunti: cerca e Invio lo rimette" $?
id=$(lista | jq -r '.[]|select(.mostra=="#1F7CF0").id'); orbita-appunti fissa $id; orbita-appunti svuota; [ "$(lista | jq -c '[.[]|[.mostra,.fisso]]')" = '[["#1F7CF0",true]]' ]; verifica "appunti: svuota tiene quelli fissati" $?
orbita-appunti usa $id; sleep 0.7; [ "$(wl-paste -n)" = '#1F7CF0' ] && [ "$(lista | jq length)" = 1 ]; verifica "appunti: riusare quello fissato non lo raddoppia" $?
orbita-appunti togli $id; [ "$(lista | jq length)" = 0 ]; verifica "appunti: togli" $?
echo "— cattura —"
ipc cattura; sleep 1; aperto cattura true; verifica "cattura: la barra si apre" $?; foto 32-cattura
printf '#!/bin/sh\necho "120,80 500x300"\n' > /usr/local/bin/slurp
wtype -s 400 1; sleep 2.2; f=$(stato | jq -r .foto); [ -s "$f" ] && aperto cattura false; verifica "cattura: foto di una zona" $?; foto 33-miniatura
[ "$(wl-paste --list-types | head -1)" = image/png ] && lista | jq -e '.[0].tipo=="immagine"' >/dev/null; verifica "cattura: la foto è negli appunti" $?
: > /tmp/chiamate; clic 120 $((H-160)); chiamato "orbita-app ritocca $f"; verifica "miniatura: un clic apre Ritocca" $?; sleep 0.8; aperto foto '""'; verifica "miniatura: poi se ne va" $?
orbita-screenshot full; sleep 1; f2=$(stato | jq -r .foto); [ "$(file -b "$f2" 2>/dev/null | grep -o "$W x $H")" = "$W x $H" ] || python3 -c "import struct,sys;d=open(sys.argv[1],'rb').read(24);sys.exit(struct.unpack('>II',d[16:24])!=($W,$H))" "$f2"; verifica "cattura: schermo intero" $?
sleep 9; aperto foto '""' && [ -s "$f2" ]; verifica "miniatura: va via da sola, la foto resta" $?
cat > /usr/local/bin/wf-recorder <<'X'
#!/bin/bash
echo "wf-recorder $*" >> /tmp/chiamate; while [ $# -gt 1 ]; do shift; done; trap 'echo video > "$1"; exit 0' INT; while :; do sleep 0.1; done
X
: > /tmp/chiamate; (orbita-screenshot video zona audio &); sleep 1.6; aperto registra true && chiamato "wf-recorder -y -g 120,80 500x300"; verifica "video: comincia e il dock lo dice" $?; foto 34-registra
clic $(dock registra) 1.5; aperto registra false && stato | jq -e '.foto|test("Registrazione.*mp4$")' >/dev/null; verifica "video: il pulsante rosso ferma e salva" $?; foto 35-video
echo "— impostazioni —"
: > /tmp/chiamate; clic $(dock Impostazioni); chiamato "orbita-impostazioni"; verifica "dock: Impostazioni" $?
ipc accento viola; sleep 0.8; aperto accento '"viola"' && [ "$(cat ~/.config/orbita/accento)" = viola ]; verifica "impostazioni: cambia il colore" $?; ipc accento blu
ipc suoni false; sleep 0.5; aperto suoni false && [ -e ~/.config/orbita/suoni-spenti ]; verifica "impostazioni: spegne i suoni" $?; ipc suoni true
ipc nome Luna; sleep 0.3; aperto nome '"Luna"'; verifica "impostazioni: cambia il nome" $?
ipc quick; sleep 1; foto 36-rapide; ipc quick
