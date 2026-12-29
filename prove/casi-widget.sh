# widget della scrivania: orologio, calendario, post-it e cose da fare
echo "— widget —"
C_=~/.config/orbita; W_=$C_/widget.json; misure() { jq -c '[.widget[]|[.k,.t,.s]]' $W_; }
riparti() { qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep "${1:-6}"; }
scrivi() { printf '%s' "$1" > $W_; riparti; }
pezzo() { grim -t ppm -g "$2" /tmp/pezzo-$1; }      # un ritaglio dello schermo, e se due sono uguali (le scritte ridisegnate cambiano di un soffio)
uguali() { python3 -c "import sys; a,b=[open('/tmp/pezzo-'+x,'rb').read() for x in sys.argv[1:]]; n=sum(abs(x-y)>12 for x,y in zip(a,b)); print('  punti diversi:',n); sys.exit(len(a)!=len(b) or n>30)" $1 $2; }
fare() { python3 -c "import json,os,sys; L=[(v['testo'],v['fatto']) for v in json.load(open(os.path.expanduser('~/.config/orbita/dafare.json')))]; print(L); assert L==$1"; }
tasti() { sleep 0.4; wtype -s 700 "$1"; sleep 0.3; wtype -s 500 -k Return; sleep 0.5; }
ipc tema chiaro; vuoto
sleep 2; foto 20-widget

# ── post-it: il primo è quello di sempre (nota.txt) ──
clic 180 256; wtype -s 700 "Chiamare il dentista"; wtype -s 500 -k Return; wtype -s 700 "Perché no? È già lunedì"; sleep 1.5; cat $C_/nota.txt; echo; [ "$(cat $C_/nota.txt)" = "$(printf 'Chiamare il dentista\nPerché no? È già lunedì')" ]; verifica "post-it: si scrive e si salva" $?
wtype -s 700 " ultimo"; clic 466 219; grep -q ultimo $C_/nota.txt; verifica "post-it: uscendo si salva subito" $?
m "vai 271 240"; sleep 0.5; foto 21-postit-sopra; clic 271 202; [ "$(jq -c '.widget[]|select(.k=="nota")|[.n,.c]' $W_)" = '[0,1]' ]; verifica "post-it: cambia colore" $?
clic 295 202 1.2; wtype -s 700 "Seconda nota"; sleep 1.2; grep -q "Seconda nota" $C_/nota-2.txt && grep -q dentista $C_/nota.txt && [ "$(jq '[.widget[]|select(.k=="nota")]|length' $W_)" = 2 ]; verifica "post-it: un altro, e si scrive subito lì" $?; foto 21-postit-due
echo "Aggiunta da fuori" >> $C_/nota.txt; sleep 1; vuoto; foto 21-postit-fuori
riparti; foto 21-postit-riavvio; grep -q "Seconda nota" $C_/nota-2.txt && grep -q dentista $C_/nota.txt && [ "$(jq -c '[.widget[]|select(.k=="nota")|[.n,.c]]' $W_)" = '[[0,1],[1,0]]' ]; verifica "post-it: restano dopo il riavvio" $?
# toglierne uno non cancella quello che c'è scritto; rimettendolo torna
ipc widgets; sleep 1; clic 331 187 1; ipc widgets; sleep 0.6; [ "$(jq '[.widget[]|select(.k=="nota")]|length' $W_)" = 1 ] && grep -q "Seconda nota" $C_/nota-2.txt; verifica "post-it: tolto, il testo resta" $?
printf 'Chiamare il dentista\nPerché no? È già lunedì' > $C_/nota.txt

# ── da fare ──
rm -f $W_; riparti
clic 466 219; tasti "Comprare il pane"; tasti "Portare fuori il cane"; tasti "Pagare la bolletta"
fare "[('Pagare la bolletta',False),('Portare fuori il cane',False),('Comprare il pane',False)]"; verifica "da fare: si scrive" $?
clic 420 245 0.55; foto 22-dafare-spunta; sleep 1.4; fare "[('Portare fuori il cane',False),('Comprare il pane',False),('Pagare la bolletta',True)]"; verifica "da fare: la spunta manda in fondo" $?; foto 22-dafare-fondo
m "vai 420 245" "aspetta 200" giu "aspetta 500"; for y in 250 255 260 265 270 274; do m "vai 420 $y" "aspetta 50"; done; sleep 1.8; foto 22-dafare-porta; m su; sleep 0.8
fare "[('Comprare il pane',False),('Portare fuori il cane',False),('Pagare la bolletta',True)]"; verifica "da fare: tenendo premuto si riordina" $?
clic 573 245 0.8; foto 22-dafare-tolta; fare "[('Portare fuori il cane',False),('Pagare la bolletta',True)]"; verifica "da fare: la croce toglie" $?
clic 466 287 0.8; fare "[('Comprare il pane',False),('Portare fuori il cane',False),('Pagare la bolletta',True)]"; verifica "da fare: rimetti" $?
echo '[{"testo":"Detta ad Astro","fatto":false}]' > $C_/dafare.json; sleep 1; vuoto; foto 22-dafare-fuori; clic 420 245 1.2; fare "[('Detta ad Astro',True)]"; verifica "da fare: vede quello che scrivono gli altri" $?
echo '[]' > $C_/dafare.json; sleep 1; foto 22-dafare-vuoto
python3 -c "import json; json.dump([dict(testo=t,fatto=f) for t,f in [('Comprare il pane e il latte per la colazione di domani mattina',False),('Pagare la bolletta',False),('Scrivere a Marta',False),('Prenotare il treno',False),('Portare fuori il cane',True)]],open('$C_/dafare.json','w'))"

# ── calendario ──
clic 466 106 0.35; foto 23-strappo; sleep 1; foto 23-strappato
pezzo a "330,40 276x138"; python3 -c "
import json,datetime as D
n=D.datetime.now(); t=lambda g,h,m: int((n.replace(hour=h,minute=m,second=0)+D.timedelta(g)).timestamp())
json.dump([dict(id=1,quando=t(0,23,58),cosa='Cena con Marta',prima=0,tutto=False,detto=False),dict(id=2,quando=t(1,9,0),cosa='Dentista',prima=0,tutto=False,detto=False),dict(id=3,quando=t(1,15,30),cosa='Portare la macchina dal meccanico',prima=0,tutto=False,detto=False)],open('$C_/agenda.json','w'))"
sleep 1.5; pezzo b "330,40 276x138"; ! uguali a b; verifica "calendario: l'impegno detto ad Astro compare da solo" $?; foto 23-impegno
scrivi '{"v":4,"lato":"sinistra","widget":[{"k":"calendario","t":2,"s":4},{"k":"calendario","t":1,"s":4},{"k":"dafare","t":1,"s":4},{"k":"nota","t":1,"s":4}]}'
R_="40,40 276x276"; fermo() { m "vai 900 500"; sleep 2; }; barra() { echo $(($1*36+60)); }      # i widget si posano; il centro della barra sotto una griglia alta $1 quarti
m "vai 178 140" "aspetta 500"; fermo; pezzo a "$R_"; clic 284 170; fermo; pezzo b "$R_"; ! uguali a b; verifica "calendario: mese dopo" $?; foto 23-mese-dopo
clic 178 140; fermo; pezzo b "$R_"; uguali a b; verifica "calendario: un clic e torna a oggi" $?
clic 72 170; clic 72 170; fermo; foto 23-mese-prima; clic 178 140; fermo
# il giorno dopo oggi: dove sta nel mese
read X_ Y_ M_ < <(python3 -c "
import datetime as D,calendar
o=D.date.today(); d=o+D.timedelta(1); f=d.replace(day=1).weekday(); g=calendar.monthrange(d.year,d.month)[1]; w=-(-(f+g)//7); ch=112/(w+1); i=f+d.day-1
print(round(60+(i%7+.5)*236/7), round(40+119+21+(i//7+1.5)*ch), int(d.month!=o.month))")
[ "$M_" = 1 ] && clic 284 170; clic $X_ $Y_; fermo; foto 23-domani; pezzo b "$R_"; ! uguali a b; verifica "calendario: si tocca un giorno" $?
clic 178 140 1

# ── ridimensionare: la maniglia nell'angolo in basso a destra ──
tira() { m "vai $1 $2" "aspetta 300" "vai $(($1+1)) $2" "aspetta 200" giu; for i in 1 2 3 4 5 6 7 8 9 10; do m "vai $(($1+($3-$1)*i/10)) $(($2+($4-$2)*i/10))" "aspetta 40"; done; sleep 1.2; [ -n "$5" ] && foto "$5"; m su; sleep 1.2; }
rm -f $W_; riparti
m "vai 312 168"; sleep 0.8; foto 29-maniglia
tira 312 168 450 234 29-tira; foto 29-grande; misure; [ "$(misure)" = '[["ora",0,6],["calendario",0,4],["nota",0,4],["dafare",0,4]]' ]; verifica "ridimensiona: l'orologio cresce al 150%" $?
riparti; [ "$(jq '.widget[0].s' $W_)" = 6 ]; verifica "ridimensiona: resta dopo il riavvio" $?; foto 29-riavvio
tira 450 234 180 150; misure; [ "$(jq -c '.widget[0]|[.t,.s]' $W_)" = '[1,4]' ]; verifica "ridimensiona: verso il quadrato cambia forma" $?; foto 29-quadrato
scrivi '{"v":4,"lato":"destra","widget":[{"k":"nota","t":0,"s":8},{"k":"calendario","t":2,"s":5},{"k":"dafare","t":1,"s":3},{"k":"ora","t":2,"s":3}]}'; foto 29-misti
G=$((W-40-564)); scrivi '{"v":4,"lato":"destra","widget":[{"k":"ora","t":0,"s":4}]}'; tira $((G+4)) 168 $((G-134)) 234 29-destra; misure; [ "$(jq -c '.widget[0]|[.t,.s]' $W_)" = '[0,6]' ]; verifica "ridimensiona: anche a destra dello schermo" $?; foto 29-destra-dopo

# ── chi aggiorna: i widget che non ci sono più spariscono, gli altri restano com'erano ──
printf 'Nota mia' > $C_/nota.txt; cp $C_/nota.txt /tmp/nota; cp $C_/dafare.json /tmp/dafare
# il pulsante «Lato» sta nella barra sotto la griglia: a sinistra 230, si preme, così il file si riscrive, e si guarda che cosa c'è
lato() { ipc widgets; sleep 1; foto "24-$1-modifica"; clic 230 "$2" 1; ipc widgets; sleep 0.5; misure; [ "$(misure)" = "$3" ] && [ "$(jq -r .lato $W_)" = destra ]; verifica "$1" $?; }
scrivi '{"lato":"sinistra","scuro":false,"widget":[{"k":"cpu","t":0},{"k":"memoria","t":0},{"k":"nota","t":1},{"k":"musica","t":0},{"k":"ora","t":0}]}'; foto 24-v1
lato "aggiornare da v1" $(barra 8) '[["nota",1,4],["ora",1,4]]'
scrivi '{"v":2,"lato":"sinistra","widget":[{"k":"calendario","t":1},{"k":"nota","t":1},{"k":"musica","t":1},{"k":"ora","t":1},{"k":"sicurezza","t":0},{"k":"rete","t":0}]}'; foto 24-v2
lato "aggiornare da v2" $(barra 12) '[["calendario",2,4],["nota",1,4],["ora",1,4]]'
scrivi '{"v":3,"lato":"sinistra","minuti":40,"widget":[{"k":"foto","t":0},{"k":"dafare","t":1},{"k":"luna","t":0},{"k":"calendario","t":1},{"k":"focus","t":0}]}'; foto 24-v3
lato "aggiornare da v3" $(barra 8) '[["dafare",1,4],["calendario",1,4]]'; [ "$(jq .minuti $W_)" = 40 ]; verifica "aggiornare: i minuti del modo Lavoro restano" $?
scrivi '{"v":4,"lato":"sinistra","minuti":25,"widget":[{"k":"luna","t":0,"s":4},{"k":"nota","t":0,"s":6},{"k":"computer","t":0,"s":8},{"k":"ora","t":1,"s":3},{"k":"disco","t":0,"s":4},{"k":"rete","t":0,"s":4},{"k":"sicurezza","t":0,"s":4},{"k":"dafare","t":0,"s":5}]}'; foto 24-v4
lato "aggiornare da v4" $(barra 11) '[["nota",0,6],["ora",1,3],["dafare",0,5]]'
cmp /tmp/nota $C_/nota.txt && cmp /tmp/dafare $C_/dafare.json; verifica "aggiornare: nota e cose da fare non toccate" $?
scrivi '{"v":3,"lato":"sinistra","minuti":25,"widget":[{"k":"ora","t":0},{"k":"luna","t":0},{"k":"focus","t":0},{"k":"nota","t":0},{"k":"calendario","t":0},{"k":"dafare","t":0},{"k":"computer","t":0},{"k":"disco","t":0}]}'; foto 24-da-043

# ── aggiungi widget ──
scrivi '{"v":4,"lato":"sinistra","widget":[{"k":"ora","t":0,"s":4}]}'
ipc widgets; sleep 1; clic 110 $(barra 4) 1; foto 25-aggiungi; clic 105 $(($(barra 4)+75)) 1; [ "$(misure)" = '[["ora",0,4],["calendario",0,4]]' ]; verifica "aggiungi widget: quelli che mancano" $?; foto 25-aggiunto; clic 331 43 1; [ "$(misure)" = '[["ora",0,4]]' ]; verifica "togli widget: si salva" $?; ipc widgets
rm -f $W_; riparti; ipc widgets; sleep 1; clic 110 $(barra 8) 1; foto 25-solo-postit; clic 105 $(($(barra 8)+75)) 1; [ "$(jq '[.widget[]|select(.k=="nota")]|length' $W_)" = 2 ]; verifica "aggiungi widget: un post-it in più c'è sempre" $?; ipc widgets
if [ "$H" -ge 1080 ]; then
scrivi '{"v":4,"lato":"sinistra","widget":[{"k":"ora","t":2,"s":8},{"k":"calendario","t":0,"s":8}]}'
ipc widgets; sleep 1; clic 110 $(barra 24) 1; foto 25-stretto; clic 105 $(($(barra 24)-75)) 1; foto 25-pieno; ipc widgets; [ "$(misure)" = '[["ora",2,8],["calendario",0,8]]' ]; verifica "aggiungi widget: se non c'è posto non rompe niente" $?
fi

# la scrivania di partenza, chiara e scura, e una cifra che cade
rm -f $W_; riparti; foto 27-partenza-chiaro; ipc tema scuro; sleep 2; foto 27-partenza-scuro; ipc tema chiaro; sleep 1
while [ $((10#$(date +%S))) -lt 58 ]; do sleep 0.3; done; for i in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24; do grim -g "20,20 300x150" /uscita/28-cifra-$i.png; sleep 0.06; done
