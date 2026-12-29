# Mac con chip Apple appena installato: la configurazione chiede anche la password (SOLO=password ORBITA_SENZA_PASSWORD=1)
echo "— password al primo avvio —"
passo() { stato | jq -r .primo.passo; }
tutto() { wtype -s 200 $(printf -- "-k BackSpace %.0s" $(seq 24)); sleep 0.3; }
va() { clic $(stato | jq -r ".primo.$1 | map(floor) | join(\" \")") 1.1; }
printf '#!/bin/sh\n[ "$*" = "-n /usr/local/sbin/orbita-primo-avvio" ] || exit 9\ncat > /tmp/password-data\n[ ! -e /tmp/rotto ]\n' > /usr/local/bin/sudo; chmod +x /usr/local/bin/sudo
for p in lingua dove tastiera wifi nome; do va avanti; done; [ "$(passo)" = nome ]; verifica "si arriva al nome" $?
sleep 0.4; tutto; wtype -s 200 -d 60 "Sofia"; sleep 0.4; wtype -s 300 -k Return; sleep 1.2; [ "$(passo)" = lavoro ]; verifica "dopo il nome c'è il lavoro" $?; va avanti; [ "$(passo)" = password ]; verifica "e poi la password" $?; foto 60-password
wtype -s 200 -d 60 "abc"; va avanti; [ "$(passo)" = password ]; verifica "troppo corta: non va avanti" $?; foto 61-corta
tutto; wtype -s 200 -d 60 "stella 9:\\x"; wtype -s 300 -k Return; sleep 0.6; foto 61-invio; wtype -s 200 -d 60 "stella 8"; sleep 0.3; va avanti; [ "$(passo)" = password ] && [ ! -e /tmp/password-data ]; verifica "diverse: non va avanti" $?; foto 62-diverse
touch /tmp/rotto; tutto; wtype -s 200 -d 60 "stella 9:\\x"; va avanti; [ "$(passo)" = password ]; verifica "se il sistema dice di no resta qui" $?; foto 62-rifiutata; rm -f /tmp/rotto /tmp/password-data
va avanti; [ "$(passo)" = aspetto ]; verifica "uguali: avanti" $?; foto 63-aspetto
printf 'stella 9:\\x\nSofia\n' | cmp - /tmp/password-data; verifica "arrivano password e nome giusti" $?
grep -rq "stella 9" ~/.config /tmp/chiamate /uscita/qs.log; [ $? = 1 ]; verifica "la password non resta scritta da nessuna parte" $?
va avanti; wtype -s 300 -k Return; sleep 2; [ -e ~/.config/orbita/configurato ] && [ "$(stato | jq -r .primo)" = null ]; verifica "si arriva alla scrivania" $?; foto 64-scrivania
