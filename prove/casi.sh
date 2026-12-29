# Casi delle prove dei clic (li carica prova-clic.sh). Le posizioni del dock le dice la shell stessa.
CX=$((W/2)); vuoto() { clic 40 $((H/3)) 0.6; }
# spostare le icone della scrivania (SOLO=clic PARTE=scrivania: si prova da sola, circa un minuto)
scr() { qs -c orbita ipc call scrivania stato 2>/dev/null; }
casella() { scr | jq -c ".caselle[\"$1\"]"; }                          # dove sta un'icona
punto() { scr | jq -r ".griglia as \$g | \"\((\$g[0]+\$g[2]*($1+0.5))|floor) \((\$g[1]+\$g[3]*$2+48)|floor)\""; }   # il centro di una casella
sopra() { punto $(scr | jq -r ".caselle[\"$1\"]|\"\(.[0]) \(.[1])\""); }
premi() { m "vai $1 $2" "aspetta 150" "vai $(($1+1)) $2" "aspetta 100" giu "aspetta 80"; }
verso() { local i; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do m "vai $(($1+($3-$1)*i/12)) $(($2+($4-$2)*i/12))" "aspetta ${5:-16}"; done; }
scrivania() {
  echo "— scrivania —"; local D=$(xdg-user-dir DESKTOP) J=~/.config/orbita/scrivania.json a b p
  mkdir -p $D/Progetti $D/Foto; echo a > $D/lettera.txt; echo b > $D/conti.pdf; echo c > $D/canzone.mp3
  printf '{"Progetti":[8,1],"Foto":[10,1],"lettera.txt":[8,3],"conti.pdf":[10,3],"canzone.mp3":[11,3]}' > $J
  qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; foto 40-scrivania
  [ "$(casella Foto)" = "[10,1]" ]; verifica "scrivania: le icone stanno dove erano salvate" $?
  a=$(sopra lettera.txt); b=$(punto 6 4); premi $a; verso $a $b 45 & sleep 0.62; foto 41-in-volo; wait $!; sleep 0.4; foto 41-fermo
  [ "$(scr | jq -c .posti)" = "[[6,4]]" ]; verifica "scrivania: si vede dove cadrà" $?
  m su; for i in 1 2 3; do foto 41-posa-$i; done; sleep 1; [ "$(casella lettera.txt)" = "[6,4]" ] && [ "$(jq -c '."lettera.txt"' $J)" = "[6,4]" ]; verifica "scrivania: spostata e salvata" $?; foto 41-posata
  # chi occupa il posto si scosta
  a=$(sopra lettera.txt); b=$(sopra conti.pdf); premi $a; verso $a $b; sleep 0.45; for i in 1 2 3 4; do foto 42-si-scosta-$i; done; sleep 0.5; foto 42-scostata; m su; sleep 1
  [ "$(casella lettera.txt)" = "[10,3]" ] && [ "$(casella conti.pdf)" != "[10,3]" ] && [ "$(jq -c '."conti.pdf"' $J)" = "$(casella conti.pdf)" ]; verifica "scrivania: chi occupa il posto si scosta" $?
  # Esc: si esegue proprio il comando che la scrivania affida al tasto
  p=$(casella lettera.txt); : > /tmp/chiamate; a=$(sopra lettera.txt); b=$(punto 6 2); premi $a; verso $a $b; sleep 0.4
  $(sed -n 's/^hyprctl keyword bind ,Escape,exec,//p' /tmp/chiamate | tail -1); m "vai 640 420"; sleep 0.15; foto 43-annulla; sleep 0.8; m su; sleep 0.5
  [ "$(casella lettera.txt)" = "$p" ] && [ "$(jq -c '."lettera.txt"' $J)" = "$p" ] && [ "$(scr | jq -r .presa)" = "" ]; verifica "scrivania: Esc la riporta dov'era" $?
  chiamato "hyprctl keyword unbind ,Escape"; verifica "scrivania: Esc torna libero" $?
  # dentro una cartella
  a=$(sopra canzone.mp3); b=$(sopra Foto); premi $a; verso $a $b; sleep 1; foto 44-cartella; [ "$(scr | jq -r .sopra)" = Foto ]; verifica "scrivania: la cartella si apre" $?
  m su; sleep 0.05; foto 44-entra; foto 44-entra-2; foto 44-entra-3; sleep 1; [ -e $D/Foto/canzone.mp3 ] && [ ! -e $D/canzone.mp3 ]; verifica "scrivania: il file entra nella cartella" $?
  # nome già preso nella cartella: niente sovrascritto, l'icona ritorna
  echo nuova > $D/canzone.mp3; sleep 1; a=$(sopra canzone.mp3); b=$(sopra Foto); premi $a; verso $a $b; sleep 0.3; m su; sleep 2.4
  [ "$(cat $D/Foto/canzone.mp3)" = c ] && [ "$(cat $D/canzone.mp3)" = nuova ]; verifica "scrivania: nella cartella non si sovrascrive" $?; foto 44-ritorna
  # più icone insieme: riquadro di selezione, poi si trascina una di loro
  printf '{"Progetti":[8,1],"Foto":[10,1],"lettera.txt":[9,3],"conti.pdf":[10,3],"canzone.mp3":[12,5]}' > $J
  qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5
  a=$(punto 8 2); b=$(punto 11 4); premi $a; verso $a $b; sleep 1; foto 45-riquadro; m su; sleep 0.3
  [ "$(scr | jq -c '.scelti|sort')" = '["conti.pdf","lettera.txt"]' ]; verifica "scrivania: il riquadro ne sceglie due" $?
  a=$(sopra lettera.txt); b=$(punto 6 5); premi $a; verso $a $b 35 & sleep 0.6; foto 45-insieme; wait $!; sleep 0.3; foto 45-insieme-ferme; m su; sleep 1
  [ "$(casella lettera.txt) $(casella conti.pdf)" = "[6,5] [7,5]" ]; verifica "scrivania: due si muovono insieme" $?
  # rinomina e cestino come prima
  a=$(sopra Foto); m "vai $a" "aspetta 200" destro; sleep 0.8; foto 46-menu; clic $((${a% *}+60)) $((${a#* }+60)); foto 46-rinomina; clic $a; wtype -s 900 Ricordi -s 600 -k Return; sleep 1.2
  [ -d $D/Ricordi ] && [ "$(casella Ricordi)" = "[10,1]" ]; verifica "scrivania: rinomina senza spostarla" $?
  a=$(sopra lettera.txt); b=$(stato | jq -r '.cestinoRect|"\((.[0]+.[2]/2)|floor) \((.[1]+.[3]/2)|floor)"'); premi $a; verso $a $b; sleep 1; foto 47-cestino; m su; sleep 2.2
  [ ! -e $D/lettera.txt ] && [ -e ~/.local/share/Trash/files/lettera.txt ]; verifica "scrivania: sul cestino si butta" $?
  # Meno movimento: tutto subito, e si salva lo stesso
  touch ~/.config/orbita/meno-movimento; sleep 1; [ "$(scr | jq .fermo)" = true ]; verifica "scrivania: sente Meno movimento" $?
  a=$(sopra conti.pdf); b=$(punto 9 5); premi $a; verso $a $b; m su; sleep 1.2; foto 48-meno-movimento; [ "$(jq -c '."conti.pdf"' $J)" = "[9,5]" ]; verifica "scrivania: Meno movimento, spostata e salvata" $?
  rm -f ~/.config/orbita/meno-movimento; rm -rf $D/* ~/.local/share/Trash/files/lettera.txt ~/.local/share/Trash/info/lettera.txt.trashinfo; rm -f $J
}
[ "${PARTE:-}" = scrivania ] && { scrivania; return; }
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
