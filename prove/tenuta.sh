#!/bin/bash
# Prova di tenuta, nella macchina di prova (come root): apre e chiude pannelli e app molte volte e guarda memoria, cadute e file aperti.
#   tenuta.sh [SECONDI] [pannelli]      con "pannelli" niente app: serve a cercare perdite di memoria nella scrivania
U=$(id -un 1000); QS=$(pgrep -u $U -x qs | head -1); while read -r -d '' v; do case $v in WAYLAND_DISPLAY=*|XDG_*|HYPRLAND_*|DBUS_*|HOME=*|LANG=*|PATH=*|DISPLAY=*|QT_*) A+=("$v");; esac; done < /proc/$QS/environ
u() { runuser -u $U -- env -i "${A[@]}" "$@"; }; ipc() { u timeout 4 qs -c orbita ipc call orbita "$@" >/dev/null 2>&1; }
mem() { awk '/^Pss:/{print int($2/1024)}' /proc/$1/smaps_rollup; }; HY=$(pgrep -u $U -x Hyprland | head -1)
P=($(u qs -c orbita ipc show | sed -n 's/^ *function \(launcher\|quick\|overview\|modi\|aggiornamenti\|backup\)().*/\1/p'))
echo "pannelli: ${P[*]}"; for x in "${P[@]}"; do ipc $x; sleep .4; ipc $x; done; sleep 3   # la prima volta carica tutto: si misura da qui
echo "inizio  scrivania $(mem $QS) MB, file $(ls /proc/$QS/fd | wc -l) · compositore $(mem $HY) MB, file $(ls /proc/$HY/fd | wc -l)"; fine=$((SECONDS + ${1:-60})); g=0; a=0; m=0
if [ "${2:-}" = pannelli ]; then
  for x in "${P[@]}"; do for k in 1 2 3; do b=$(mem $QS); for i in $(seq 8); do ipc $x; sleep .25; ipc $x; sleep .15; done; sleep 1; echo "$x, 8 volte: $b → $(mem $QS) MB"; done; done; exit
fi
while [ $SECONDS -lt $fine ]; do
  for x in "${P[@]}"; do ipc $x; sleep .1; ipc $x; done; g=$((g + 1))
  for x in note calcolatrice impostazioni file mente; do
    u python3 -I /usr/lib/orbita/app/orbita-app.py $x >/dev/null 2>/tmp/err & for k in 1 2 3 4 5 6 7 8; do sleep .5; [ "$(u hyprctl -j clients | grep -c '"class": "orbita')" = 0 ] || break; done; w=$(u hyprctl -j clients | grep -c '"class": "orbita') ; [ "$w" -gt 0 ] && a=$((a + 1)) || { m=$((m + 1)); echo "non si è aperta: $x"; tail -2 /tmp/err; }
    for c in $(u hyprctl -j clients | sed -n 's/.*"address": "\(0x[0-9a-f]*\)".*/\1/p'); do u hyprctl dispatch closewindow address:$c >/dev/null; done; sleep .3; [ $SECONDS -lt $fine ] || break
  done
done; sleep 4
echo "fine    scrivania $(mem $QS) MB, file $(ls /proc/$QS/fd | wc -l) · compositore $(mem $HY) MB, file $(ls /proc/$HY/fd | wc -l)"
echo "giri $g, app aperte $a, non aperte $m · cadute: $(coredumpctl list --no-legend 2>/dev/null | wc -l) · scrivania $([ -d /proc/$QS ] && echo viva || echo CADUTA) · rimaste: $(pgrep -fc 'orbita-app.py [a-z]')"
