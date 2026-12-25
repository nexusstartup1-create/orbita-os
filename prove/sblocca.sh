#!/bin/bash
# toglie il blocco schermo nella macchina di prova (password di prova) e ferma il blocco per inattività
D="$(dirname "$0")"; python3 "$D/ponte.py" fai -t 5 'pkill hypridle; echo'; python3 "$D/vm.py" "$1" tasti spc aspetta 1 tasti backspace scrivi orbita aspetta 1 tasti ret aspetta 3
