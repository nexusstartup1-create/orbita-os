# Scegliere le app del dock (SOLO=dock)
echo "— app del dock —"
fis() { stato | jq -r '.fissate | join(",")'; }; salvate() { jq -r '.app | join(",")' ~/.config/orbita/dock.json 2>/dev/null; }
tira() { m "vai $1 $2" "aspetta 150" giu "aspetta 120" "vai $(( ($1*2+$3)/3 )) $(( ($2*2+$4)/3 ))" "aspetta 120" "vai $(( ($1+$3*2)/3 )) $(( ($2+$4*2)/3 ))" "aspetta 120" "vai $3 $4" "aspetta 250"; [ -n "$5" ] && { sleep 0.8; foto $5; }; m su; sleep 0.9; }
destro() { m "vai $1 $2" "aspetta 150" destro; sleep 0.7; }
voce() { stato | jq -r ".menu[\"$1\"] | \"\(.[0]) \(.[1])\""; }
[ "$(fis)" = "Terminale,File,Cometa,VS Code,Negozio,Calcolatrice,Immagini,Note,Mente,Impostazioni,Password" ]; verifica "dock: all'inizio ci sono quelle di Orbita" $?
destro $(dock Password); foto 60-menu; stato | jq -e '.menu.fissa' >/dev/null; verifica "dock: il tasto destro apre il menu" $?
clic $(voce fissa) 0.8; ! fis | grep -q Password && ! salvate | grep -q keepassxc && [ -n "$(salvate)" ]; verifica "dock: togli dal dock, e si salva" $?
tira $(dock Terminale) $(dock Cometa) 61-sposta; [ "$(fis | cut -d, -f1-3)" = "File,Cometa,Terminale" ] && salvate | grep -q "^orbita-file,cometa,orbita-terminal"; verifica "dock: trascinando si cambia l'ordine" $?
: > /tmp/chiamate; sleep 1.7; clic $(dock File) 0.8; chiamato "orbita-apri orbita-file"; verifica "dock: dopo lo spostamento i clic funzionano" $?
read x y <<< "$(dock Note)"; tira $x $y $x $((y - 160)) 62-togli; ! fis | grep -q Note; verifica "dock: tirata in alto si toglie" $?
ipc dockScegli; sleep 1.2; foto 63-scegli; aperto dockScegli true; verifica "dock: pannello per scegliere" $?
wtype -s 300 calcol; sleep 0.5; wtype -s 200 -k Return; sleep 0.6; ! fis | grep -q Calcolatrice; verifica "dock: dal pannello si toglie" $?
wtype -s 300 -k Return; sleep 0.8; fis | grep -q "Calcolatrice$"; verifica "dock: e si rimette, in fondo" $?
wtype -s 300 -k Escape; sleep 0.8; aperto dockScegli false; verifica "dock: Esc chiude" $?
for i in $(seq 18); do printf '[Desktop Entry]\nType=Application\nName=App %s\nExec=true\nIcon=orbita-file\n' $i > ~/.local/share/applications/app$i.desktop; done
sleep 2; for i in $(seq 18); do ipc dockApp app$i true; done; sleep 2; foto 64-tante; [ "$(stato | jq '.fissate|length')" = 27 ] && [ "$(stato | jq '.dock["App 18"][0] < .dock.modo[0] - 30')" = true ]; verifica "dock: con tante app si stringe e non copre lo stato" $?
rm ~/.local/share/applications/app5.desktop; sleep 2; [ "$(stato | jq '.fissate|length')" = 26 ] && salvate | grep -q app5; verifica "dock: una disinstallata sparisce ma si ricorda" $?
ipc dockApp nonesiste true; sleep 0.3; ! salvate | grep -q nonesiste; verifica "dock: un'app che non c'è non entra" $?
# la parte destra: vassoio con modalità, stato e ora, poi il cestino. Con tante app resta tutto al suo posto e si preme
tocca() { clic $(dock $1); aperto $2 true; verifica "dock: $3" $?; ipc chiudi; sleep 0.5; }
tocca stato quick "con tante app lo stato si apre"; tocca modo modi "la luna apre le modalità"; tocca cestino trash "il cestino si apre"
read x y <<< "$(dock stato)"; clic $((x + 25)) $y; aperto quick true; verifica "dock: anche l'ora apre le impostazioni rapide" $?; ipc chiudi; sleep 0.5
clic $(dock cerca); aperto launcher true; verifica "dock: con tante app la ricerca si apre" $?; ipc chiudi; sleep 0.5
stato | jq -e '.dock as $d | ($d.cerca[0] > ([.fissate[] | $d[.][0]] | max) + 20) and ($d.cerca[0] < $d.modo[0] - 30) and ($d.modo[0] < $d.stato[0]) and ($d.stato[0] < $d.cestino[0])' >/dev/null; verifica "dock: app, ricerca, stato e cestino non si accavallano" $?
