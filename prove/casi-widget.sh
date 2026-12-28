# widget della scrivania (oggetti in 3D)
echo "— widget —"
ipc tema chiaro; vuoto
sleep 2; foto 20-widget
clic 180 256; wtype -s 300 "Chiamare il dentista"; wtype -k Return; wtype "Perché no? È già lunedì"; sleep 1.5; grep -q dentista ~/.config/orbita/nota.txt; verifica "foglietto: si scrive e si salva" $?; cat ~/.config/orbita/nota.txt; echo
printf "Chiamare il dentista\nPerché no? È già lunedì" > ~/.config/orbita/nota.txt
clic 466 106; sleep 0.35; foto 22-widget-strappo; sleep 1; foto 22-widget-strappato
clic 438 219; sleep 0.5; wtype -s 900 "Comprare il pane"; sleep 0.4; wtype -s 900 -k Return; sleep 0.4; wtype -s 900 "Portare fuori il cane"; sleep 0.4; wtype -s 900 -k Return; sleep 1; clic 438 270; clic 573 247 0.6
sleep 0.5; python3 -c "import json,os; L=json.load(open(os.path.expanduser('~/.config/orbita/dafare.json'))); assert L==[{'testo':'Comprare il pane','fatto':True}], L"; verifica "da fare: si scrive, si spunta, si toglie" $?; foto 22-widget-dafare
ipc tema scuro; sleep 2; foto 23-widget-notte
# ridimensionare: la maniglia nell'angolo in basso a destra
W_=~/.config/orbita/widget.json; misure() { jq -c '[.widget[]|[.k,.t,.s]]' $W_; }
tira() { m "vai $1 $2" "aspetta 300" "vai $(($1+1)) $2" "aspetta 200" giu; for i in 1 2 3 4 5 6 7 8 9 10; do m "vai $(($1+($3-$1)*i/10)) $(($2+($4-$2)*i/10))" "aspetta 40"; done; sleep 1.2; [ -n "$5" ] && foto "$5"; m su; sleep 1.2; }
ipc tema chiaro; sleep 1
m "vai 312 168"; sleep 0.8; foto 29-maniglia
tira 312 168 450 234 29-tira; foto 29-grande; misure; [ "$(misure)" = '[["ora",0,6],["calendario",0,4],["nota",0,4],["dafare",0,4]]' ]; verifica "ridimensiona: l'orologio cresce al 150%" $?
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; [ "$(jq '.widget[0].s' $W_)" = 6 ]; verifica "ridimensiona: resta dopo il riavvio" $?; foto 29-riavvio
tira 450 234 180 150; misure; [ "$(jq -c '.widget[0]|[.t,.s]' $W_)" = '[1,4]' ]; verifica "ridimensiona: verso il quadrato cambia forma" $?; foto 29-quadrato
printf '%s' '{"v":4,"lato":"destra","widget":[{"k":"nota","t":0,"s":8},{"k":"calendario","t":2,"s":5},{"k":"dafare","t":1,"s":3},{"k":"ora","t":2,"s":3}]}' > $W_
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; foto 29-misti
printf '%s' '{"v":4,"lato":"destra","widget":[{"k":"ora","t":0,"s":4},{"k":"focus","t":0,"s":4}]}' > $W_
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; tira 840 168 702 234 29-destra; misure; [ "$(jq -c '.widget[0]|[.t,.s]' $W_)" = '[0,6]' ]; verifica "ridimensiona: anche a destra dello schermo" $?; foto 29-destra-dopo
printf '%s' '{"v":3,"lato":"sinistra","minuti":25,"widget":[{"k":"ora","t":0},{"k":"luna","t":0},{"k":"focus","t":0},{"k":"nota","t":0},{"k":"calendario","t":0},{"k":"dafare","t":0},{"k":"computer","t":0},{"k":"disco","t":0}]}' > $W_
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; foto 29-da-043
printf '%s' '{"v":4,"lato":"sinistra","widget":[{"k":"ora","t":0,"s":4},{"k":"focus","t":0,"s":4}]}' > $W_
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; clic 394 106; sleep 2.2; foto 22-widget-timer; aperto dnd true; verifica "timer: parte e accende il silenzio" $?; clic 394 106
printf '%s' '{"v":2,"lato":"sinistra","widget":[{"k":"calendario","t":1},{"k":"nota","t":1},{"k":"musica","t":1},{"k":"ora","t":1},{"k":"sicurezza","t":0},{"k":"rete","t":0}]}' > ~/.config/orbita/widget.json
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 6; foto 24-widget-altri
printf '%s' '{"v":3,"lato":"sinistra","widget":[{"k":"foto","t":0},{"k":"musica","t":0},{"k":"dafare","t":1},{"k":"calendario","t":1},{"k":"luna","t":0}]}' > ~/.config/orbita/widget.json
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 6; foto 24-widget-nuovi
ipc widgets; sleep 1; clic 120 640 1.2; foto 25-widget-modifica; ipc widgets
printf '%s' '{"lato":"sinistra","scuro":false,"widget":[{"k":"cpu","t":0},{"k":"memoria","t":0},{"k":"ora","t":0},{"k":"musica","t":0}]}' > ~/.config/orbita/widget.json
qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; foto 26-widget-convertiti
# la scrivania di partenza e una cifra che cade
rm -f ~/.config/orbita/widget.json; qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; foto 27-widget-partenza
while [ $((10#$(date +%S))) -lt 58 ]; do sleep 0.3; done; for i in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24; do grim -g "20,20 300x150" /uscita/28-cifra-$i.png; sleep 0.06; done
