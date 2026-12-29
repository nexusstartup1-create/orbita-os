# Configurazione iniziale, dal saluto alla scrivania (SOLO=primo)
echo "— configurazione iniziale —"
lavora() { P=$(grep -lxE 'qs|quickshell|.quickshell.*' /proc/[0-9]*/comm 2>/dev/null | sed 's|/comm||' | while read -r p; do echo "$(awk '{print $14+$15}' $p/stat) ${p#/proc/}"; done | sort -rn | head -1 | cut -d' ' -f2); a=$(awk '{print $14+$15}' /proc/$P/stat); sleep 4; b=$(awk '{print $14+$15}' /proc/$P/stat); echo "  $1: $(((b-a)*100/4/$(getconf CLK_TCK)))% di un processore"; }
passo() { stato | jq -r .primo.passo; }
va() { clic $(stato | jq -r ".primo.$1 | map(floor) | join(\" \")") 1.1; }
printf '#!/bin/sh\necho "nmcli $*" >> /tmp/chiamate\ncase "$*" in *"IN-USE,SIGNAL,SECURITY"*) printf "*:88:WPA2:Casa\\n :61::Bar ospiti\\n :44:WPA2 WPA3:Vicino di sopra\\n :20:WPA2:Ufficio\\n";; *radio*) echo enabled;; esac\n' > /usr/local/bin/nmcli
[ "$(passo)" = ciao ]; verifica "si apre da sola col saluto" $?; foto 50-ciao; sleep 5; foto 50-ciao-2
[ -n "${LENTO:-}" ] && { lavora "il saluto, che c'era già"; }
va avanti; [ "$(passo)" = lingua ]; verifica "avanti: lingua" $?; foto 51-lingua
HC=$((H*7/10)); [ $HC -gt 660 ] && HC=660; [ $HC -lt 590 ] && HC=590; YC=$(((H*83/100-HC)/2))      # dov'è la scheda
C=$((W/2)); clic $C $((YC+256)) 0.6; wtype -d 60 "deut"; sleep 1; foto 52-lingua-cerca
clic $C $((YC+314)) 1.2; [ "$(stato | jq -r .lingua)" = de ]; verifica "cerco «deut» e scelgo il tedesco" $?; foto 53-tedesco
grep -q '^de' ~/.config/orbita/lingua; verifica "la scelta è salvata" $?
[ "$(cat ~/.config/orbita/tastiera)" = "de," ]; verifica "la tastiera la segue" $?
ipc lingua it; sleep 0.4
# ── dove abiti: il mappamondo ──
dove() { stato | jq -r ".primo.dove.$1"; }
pto() { stato | jq -r ".primo.dove.$1 | map(floor) | .[0:2] | join(\" \")"; }
fermo() { sleep 0.5; for i in $(seq 40); do [ "$(dove vola)" = false ] && break; sleep 0.1; done; sleep "${1:-0.8}"; }
svuota() { wtype -s 200 -M ctrl a -m ctrl; sleep 0.1; wtype -s 200 -k BackSpace; sleep 0.2; }
paese() { clic $(pto cerca) 0.3; wtype -s 200 -d 40 "$1"; sleep 0.4; clic $(pto riga) "${2:-0.1}"; }      # cerca e tocca il primo
printf '#!/bin/sh\n[ -e /tmp/libero ]\n' > /usr/local/bin/pkcheck; printf '#!/bin/sh\necho "timedatectl $*" >> /tmp/chiamate\n' > /usr/local/bin/timedatectl; chmod +x /usr/local/bin/pkcheck /usr/local/bin/timedatectl
touch /tmp/libero
lavora "schermata della lingua, ferma"
va avanti; [ "$(passo)" = dove ]; verifica "avanti: dove abiti" $?; sleep 1; foto 53a-globo; lavora "globo che gira piano"; foto 53b-globo-gira
[ "$(dove paese)" = "" ] && [ "$(dove zoom)" = 1 ]; verifica "all'inizio nessun paese e globo intero" $?
[ "$(dove 'primi[0]')" = IT ]; verifica "in cima il paese della lingua" $?
va avanti; [ "$(passo)" = tastiera ] && [ ! -e ~/.config/orbita/paese ]; verifica "avanti senza scegliere: niente salvato" $?; va indietro; [ "$(passo)" = dove ]; verifica "indietro: di nuovo il globo" $?
paese ital; for i in 1 2 3 4; do foto 53c-italia-volo-$i; sleep 0.12; done; fermo 1; foto 53d-italia; lavora "fermo sull'Italia, col segnaposto che batte"
[ -n "${LENTO:-}" ] && { sleep 22; lavora "l'Italia dopo mezzo minuto"; foto 53d-italia-quieta; }
[ "$(dove paese)" = IT ] && [ "$(dove luogo)" = Europe/Rome ]; verifica "Italia, con Roma" $?
Z=$(dove zoom); clic $(pto riga) 0.1; [ "$(dove vola)" = false ] && [ "$(dove zoom)" = "$Z" ]; verifica "la stessa di nuovo: niente salti" $?
paese japan; sleep 0.1; for i in 1 2 3 4 5; do foto 53e-giappone-volo-$i; sleep 0.12; done; fermo 1; [ "$(dove paese)" = JP ]; verifica "cerco in inglese: Giappone" $?; foto 53f-giappone; sleep 0.7; foto 53f-giappone-2
va avanti; [ "$(cat ~/.config/orbita/paese)" = "JP Asia/Tokyo" ]; verifica "il paese è salvato" $?; chiamato "timedatectl --no-ask-password set-timezone Asia/Tokyo"; verifica "l'orario si cambia senza password" $?
va indietro; [ "$(dove vola)" = false ] && [ "$(dove paese)" = JP ]; verifica "indietro: resta il Giappone, fermo" $?
rm /tmp/libero
paese "stati uniti"; fermo 1; [ "$(dove citta)" = true ]; verifica "Stati Uniti: chiede la città" $?; foto 53g-usa; for l in de ar ja; do ipc lingua $l; sleep 0.8; foto 53m-citta-$l; done; ipc lingua it; sleep 0.4
R=($(pto riga)); clic ${R[0]} $((R[1]+52)) 0.1; fermo 1; [ "$(dove luogo)" = America/Chicago ]; verifica "scelgo Chicago" $?; foto 53h-chicago; m "vai ${R[0]} $((R[1]+100))" "rotella 30"; sleep 0.6; clic ${R[0]} $((R[1]+$((H>860?300:210)))) 0.1; fermo 1; echo "  in fondo all'elenco: $(dove luogo)"; foto 53h-fondo
clic $(pto cerca) 0.5; [ "$(dove citta)" = false ] && [ "$(dove paese)" = US ]; verifica "dal nome del paese si torna all'elenco" $?
for q in "russ RU" "bras BR" "austral AU" "malta MT" "singap SG" "san mar SM" "antart AQ" "fig FJ" "franc FR" "canad CA" "new z NZ" "svizz CH" "kosov XK"; do n=${q% *}; c=${q##* }; [ "$(dove citta)" = true ] && clic $(pto cerca) 0.4; paese "$n"; fermo 1; [ "$(dove paese)" = $c ]; verifica "$n: $c" $?; foto 53i-$c; done
foto 53j; clic $(pto cerca) 0.2; svuota; wtype -s 200 -d 40 "norveg"; sleep 0.3; wtype -s 200 -k Return; sleep 0.3; [ "$(passo)" = dove ] && [ "$(dove paese)" = NO ]; verifica "Invio nella ricerca sceglie senza andare avanti" $?; fermo 1; foto 53k-NO
echo "  un fotogramma del globo: $(dove ms) ms; nell'ultimo volo $(dove fps) al secondo"
clic $(pto cerca) 0.2; svuota; wtype -s 200 -d 40 "zzz"; sleep 0.4; foto 53l-niente; svuota; for l in de ar ja; do ipc lingua $l; sleep 0.8; foto 53m-paesi-$l; done; ipc lingua it; sleep 0.4
wtype -s 200 -k Return; sleep 1.1; [ "$(passo)" = tastiera ]; verifica "avanti: tastiera" $?; foto 54-tastiera
[ "$(cat ~/.config/orbita/paese)" = "NO Europe/Oslo" ]; verifica "salvata l'ultima scelta" $?
va avanti; sleep 1; [ "$(passo)" = wifi ]; verifica "avanti: rete" $?; foto 55-rete
va avanti; [ "$(passo)" = nome ]; verifica "avanti: nome" $?; sleep 0.5; wtype -M ctrl a -m ctrl; sleep 0.3; wtype -s 200 -d 60 "Sofia"; sleep 0.6; foto 56-nome
wtype -s 200 -k Return; sleep 1.1; [ "$(passo)" = lavoro ]; verifica "Invio nel nome: il lavoro, senza saltarlo" $?; [ "$(cat ~/.config/orbita/nome)" = Sofia ]; verifica "il nome è salvato" $?;
foto 57-lavoro; va lavoro; foto 57-lavoro-scelto; va avanti; [ "$(passo)" = aspetto ]; verifica "avanti: aspetto" $?; foto 57-aspetto
[ "$(cat ~/.config/orbita/mestiere)" = imprenditore ]; verifica "il lavoro è salvato" $?
va indietro; [ "$(passo)" = lavoro ]; verifica "indietro funziona" $?; va avanti; va avanti; [ "$(passo)" = fine ]; verifica "pronto" $?; sleep 1; foto 58-fine
wtype -s 300 -k Return; sleep 0.2; wtype -s 300 -k Return; sleep 1.6; [ -e ~/.config/orbita/configurato ] && [ "$(stato | jq -r .primo)" = null ]; verifica "Invio porta alla scrivania" $?; foto 59-scrivania
