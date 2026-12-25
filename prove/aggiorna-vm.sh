#!/bin/bash
# lancia l'aggiornamento nella macchina di prova come farebbe l'utente, e aspetta l'esito (al massimo 80 s)
P="$(dirname "$0")/ponte.py"
python3 "$P" fai -t 6 '(curl -fsSL http://10.0.2.2:8799/agg/installa.sh | SUDO_USER=prova SRV=http://10.0.2.2:8799/agg bash > /tmp/agg.log 2>&1; echo "uscita $?" >> /tmp/agg.log) & sleep 1'
for i in $(seq 16); do sleep 5; r=$(python3 "$P" fai -t 8 'tail -1 /tmp/agg.log'); case "$r" in uscita*) break;; esac; done
python3 "$P" fai -t 9 'grep -aE "==>|uscita|scrivania|rror|Fatto" /tmp/agg.log'
