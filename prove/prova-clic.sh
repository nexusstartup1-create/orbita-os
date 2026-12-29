#!/bin/bash
# Prove automatiche dei clic (gira dentro il contenitore orbita-prove, lo lancia prove/esegui.sh).
# Muove un mouse virtuale su dock, launcher, impostazioni, cestino e pannelli e controlla cosa succede.
export XDG_RUNTIME_DIR=/tmp/xdg HOME=/root WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1
mkdir -p $XDG_RUNTIME_DIR ~/.config/{sway,quickshell,orbita} ~/Scrivania ~/.local/share/applications; chmod 700 $XDG_RUNTIME_DIR
cp -r /skel/.config/quickshell/orbita ~/.config/quickshell/; cp -n /skel/.config/orbita/* ~/.config/orbita/ 2>/dev/null
[ "${PRIMO:-0}" = 1 ] || [ "${SOLO:-}" = primo ] || [ "${SOLO:-}" = password ] || touch ~/.config/orbita/configurato
printf '%s' "${TEMA:-chiaro}" > ~/.config/orbita/tema
printf 1 > $XDG_RUNTIME_DIR/orbita-avviato
[ "${SOLO:-}" = notch ] && echo si > ~/.config/orbita/notch
[ -n "${LINGUA:-}" ] && echo "$LINGUA" > ~/.config/orbita/lingua
echo "output HEADLESS-1 resolution ${RIS:-1440x900}" > ~/.config/sway/config
# programmi veri dove serve, finti (che si annotano la chiamata) per le app
for f in /bin-orbita/*; do ln -sf $f /usr/local/bin/$(basename $f); done
for n in orbita-apri orbita-suono cometa orbita-terminal orbita-file orbita-immagini orbita-note orbita-calcolatrice orbita-modo systemd-inhibit orbita-negozio orbita-monitor orbita-app orbita-impostazioni wf-recorder slurp pavucontrol nmcli bluetoothctl wpctl hyprctl orbita-powermenu; do
  rm -f /usr/local/bin/$n
  printf '#!/bin/sh\necho "%s $*" >> /tmp/chiamate\n' $n > /usr/local/bin/$n; chmod +x /usr/local/bin/$n
done
: > /tmp/chiamate
sway >/uscita/sway.log 2>&1 &
for i in $(seq 40); do ls $XDG_RUNTIME_DIR/wayland-? >/dev/null 2>&1 && break; sleep 0.25; done
export WAYLAND_DISPLAY=$(basename $(ls $XDG_RUNTIME_DIR/wayland-? | head -1))
export SWAYSOCK=$(ls $XDG_RUNTIME_DIR/sway-ipc.*.sock)
W=${RIS:-1440x900}; H=${W#*x}; W=${W%x*}
mkfifo /tmp/mouse; puntatore $W $H < /tmp/mouse & exec 9>/tmp/mouse
m() { printf '%s\n' "$@" >&9; }
clic() { m "vai $1 $2" "aspetta 120" "vai $(($1+1)) $2" "aspetta 120" clic; sleep "${3:-0.8}"; }
foto() { grim "/uscita/$1.png"; }
ipc() { qs -c orbita ipc call orbita "$@"; }
stato() { qs -c orbita ipc call orbita stato 2>/dev/null; }
dock() { stato | jq -r ".dock[\"$1\"] | \"\(.[0]) \(.[1])\""; }
ok=0; ko=0
verifica() { # nome, condizione gia' valutata (0 = bene)
  if [ "$2" = 0 ]; then ok=$((ok+1)); echo "  BENE  $1"; else ko=$((ko+1)); echo "  MALE  $1"; foto "MALE-$(echo "$1" | tr ' /' '--')"; fi; }
aperto() { stato | jq -e ".$1 == $2" >/dev/null; }
chiamato() { grep -q -- "$1" /tmp/chiamate; }
( qs -c orbita >/uscita/qs.log 2>&1 & )
for i in $(seq 60); do stato | grep -q launcher && break; sleep 0.5; done; stato | grep -q launcher || { echo 'La shell non parte:'; grep -E 'ERROR|caused by|WARN' /uscita/qs.log | head -20; exit 1; }; sleep 3
# SOLO=widget o SOLO=clic: soltanto una parte
[ "${SOLO:-clic}" = clic ] && . /prove/casi.sh
[ "${SOLO:-modi}" = modi ] && { vuoto() { clic 40 $((H/3)) 0.6; }; . /prove/casi-modi.sh; }
vuoto() { clic 900 500 0.6; }
[ "${SOLO:-widget}" = widget ] && . /prove/casi-widget.sh
[ "${SOLO:-}" = meteo ] && . /prove/casi-meteo.sh
[ "${SOLO:-}" = sfondi ] && . /prove/casi-sfondi.sh
[ "${SOLO:-}" = segretario ] && . /prove/casi-segretario.sh
[ "${SOLO:-}" = astro ] && . /prove/casi-astro.sh
[ "${SOLO:-}" = cursore ] && . /prove/casi-cursore.sh
[ "${SOLO:-}" = telefono ] && . /prove/casi-telefono.sh
[ "${SOLO:-nuovi}" = nuovi ] && . /prove/casi-nuovi.sh
[ "${SOLO:-dischi}" = dischi ] && . /prove/casi-dischi.sh
[ "${SOLO:-dock}" = dock ] && . /prove/casi-dock.sh
[ "${SOLO:-}" = pannello ] && . /prove/casi-pannello.sh
[ "${SOLO:-}" = launcher ] && . /prove/casi-launcher.sh
[ "${SOLO:-}" = velocita ] && . /prove/casi-velocita.sh
[ "${SOLO:-}" = primo ] && . /prove/casi-primo.sh
[ "${SOLO:-}" = password ] && . /prove/casi-password.sh
[ "${SOLO:-}" = blocco ] && . /prove/casi-blocco.sh
[ "${SOLO:-}" = agg ] && . /prove/casi-agg.sh
[ "${SOLO:-}" = avviso ] && . /prove/casi-avviso.sh
[ "${SOLO:-}" = voce ] && . /prove/casi-voce.sh
[ "${SOLO:-}" = ai ] && . /prove/casi-ai.sh
[ "${SOLO:-}" = lavori ] && . /prove/casi-lavori.sh
[ "${SOLO:-}" = agente ] && . /prove/casi-agente.sh
[ "${SOLO:-}" = notch ] && . /prove/casi-notch.sh
[ "${SOLO:-}" = incolla ] && . /prove/casi-incolla.sh
[ -n "${LINGUA:-}" ] && . /prove/casi-lingua.sh
[ "${SOLO:-}" = crash ] && . /prove/casi-crash.sh
echo; echo "Risultato: $ok bene, $ko male"
grep -E "TypeError|ReferenceError|Error:|is not a type|non-existent|Binding loop|Unable to assign" /uscita/qs.log | sort | uniq -c | sort -rn | head -20
[ $ko = 0 ]
