#!/bin/bash
# aspetta (al massimo SEC secondi) che la macchina di prova risponda al ponte
for i in $(seq $(( ${1:-60} / 4 ))); do [ "$(python3 "$(dirname "$0")/ponte.py" fai -t 4 'echo su')" = su ] && { echo "pronta"; exit 0; }; done; echo "non risponde"; exit 1
