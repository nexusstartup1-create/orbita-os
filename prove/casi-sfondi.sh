# Gli sfondi: quello di partenza, il cambio, la scelta salvata, l'immagine che manca (SOLO=sfondi; TEMA=scuro per la notte)
echo "— sfondi —"; F=~/.config/orbita/sfondo; G=/usr/share/backgrounds/orbita
di_nuovo() { qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 4; }
scatta() { foto $1; grim -s 0.1 -t ppm /tmp/$1.ppm; }
diverse() { python3 -c 'import sys; a,b=(open(f"/tmp/{x}.ppm","rb").read()[20:] for x in sys.argv[1:]); d=sum(abs(x-y) for x,y in zip(a,b))/len(a); print("   differenza", round(d,1)); sys.exit(d<3)' $1 $2; }
[ ! -e $F ]; verifica "chi non ha scelto non ha niente di salvato" $?; scatta sf-partenza
for n in incontro lama segno orbita orizzonti; do ipc sfondo $n; sleep 2; scatta sf-$n; [ "$(cat $F)" = $n ]; verifica "$n si sceglie e si salva" $?; done
for c in "partenza orbita" "orizzonti incontro" "incontro lama" "lama orbita" "segno lama"; do set -- $c; diverse sf-$1 sf-$2; verifica "$1 e $2 si vedono diversi" $?; done
diverse sf-partenza sf-orizzonti; [ $? != 0 ]; verifica "quello di partenza è Orizzonti" $?
ipc sfondo ../../etc/passwd; sleep .3; [ "$(cat $F)" = orizzonti ]; verifica "un nome inventato non passa" $?
printf orbita > $F; di_nuovo; scatta sf-tenuto; diverse sf-tenuto sf-orizzonti; verifica "chi aveva scelto quello animato lo tiene" $?
printf 'mia:/tmp/non-esiste.jpg' > $F; di_nuovo; scatta sf-manca; diverse sf-manca sf-tenuto; [ $? != 0 ]; verifica "se l'immagine manca resta il disegno" $?
rm -f $F
