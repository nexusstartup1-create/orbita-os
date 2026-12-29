#!/bin/bash
# La scrivania cade sei volte di fila: arriva la riserva, lo si dice nelle Impostazioni; e quando riparte il segno sparisce. (in orbita-prove-agente)
export HOME=$(mktemp -d) XDG_RUNTIME_DIR=$(mktemp -d) ORBITA_SENZA_PASSWORD=1; B=$HOME/b; mkdir -p $B $HOME/.config/quickshell/orbita; touch $HOME/.config/quickshell/orbita/shell.qml; m=0
v() { if [ "$2" = 0 ]; then echo "  BENE  $1"; else echo "  MALE  $1"; m=1; fi; }
for n in qs swaybg waybar swaync orbita-impostazioni orbita-microfono; do printf '#!/bin/sh\necho "%s $*" >> %s/chiamate\n' $n $HOME > $B/$n; done; echo 'exit 1' >> $B/qs; echo 'sleep 6' >> $B/swaync; chmod +x $B/*
export PATH=$B:$PATH; S=${1:-/p/config/includes.chroot/usr/local/bin/orbita-shell}; sh $S >/dev/null 2>&1
[ "$(grep -c '^qs' $HOME/chiamate)" = 6 ]; v "sei tentativi, poi basta" $?; [ -e $XDG_RUNTIME_DIR/orbita-riserva ]; v "resta il segno" $?
grep -qx "orbita-impostazioni cura" $HOME/chiamate; v "si apre «Qualcosa non va»" $?
python3 -B -c "import sys; sys.path.insert(0,'/p/config/includes.chroot/usr/lib/orbita'); import cura; sys.exit(not any(x['id']=='scrivania' and x['stato']=='bad' for x in cura.c_scrivania()))"; v "e lo dice" $?
printf '#!/bin/sh\n[ -e $XDG_RUNTIME_DIR/orbita-riserva ] && touch $HOME/ancora\nexec sleep 30\n' > $B/qs; (timeout 3 sh $S >/dev/null 2>&1); [ ! -e $XDG_RUNTIME_DIR/orbita-riserva ] && [ ! -e $HOME/ancora ]; v "quando riparte il segno sparisce" $?; exit $m
