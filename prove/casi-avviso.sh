# L'avviso di una versione nuova sul computer (SOLO=avviso): esce da solo, una volta per versione, premendolo si apre il pannello, e parte anche per il telefono
A=/usr/local/bin/orbita-aggiorna; rm -f $A; printf '#!/bin/sh\necho x >> /tmp/giri\ncat /tmp/risposta\n' > $A; chmod +x $A; rm -f /usr/local/bin/orbita-telefono; printf '#!/bin/sh\n[ "$1" = avvisa ] && printf "%%s|" "$@" >> /tmp/tel\n' > /usr/local/bin/orbita-telefono; chmod +x /usr/local/bin/orbita-telefono
riparti() { qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 4; }
echo '{"stato":"irraggiungibile"}' > /tmp/risposta; riparti
echo '{"stato":"nuovo","versione":"0.9.51","installata":"0.9.50","novita":["Quando esce una versione nuova ti avvisano il computer e il telefono"],"novita_en":["Your computer and your phone tell you when there is a new version"]}' > /tmp/risposta
for i in $(seq 75); do [ -s /tmp/tel ] && break; sleep 1; done; sleep 1.2; foto av1-avviso; grep -q '^avvisa|0.9.51|.*0.9.51|.*telefono' /tmp/tel; verifica "avviso: esce da solo e va anche al telefono" $?
[ "$(cat ~/.config/orbita/aggiornamento-detto)" = 0.9.51 ]; verifica "avviso: segnato come detto" $?
clic $((W/2+158)) 41 1.2; aperto sheet '"updates"'; verifica "avviso: premendolo si apre il pannello" $?; foto av2-pannello
