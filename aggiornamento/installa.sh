#!/bin/bash
# Aggiornamento di Orbita. Lo lancia il pannello Aggiornamenti (dopo aver controllato la firma), oppure a mano:
#   curl -fsSL https://github.com/nexusstartup1-create/orbita-os/releases/latest/download/installa.sh | sudo bash
# Prima di toccare qualcosa fa una copia della versione di adesso; se la shell nuova non parte la rimette (uscita 3).
set -euo pipefail
SRV="${SRV:-https://github.com/nexusstartup1-create/orbita-os/releases/latest/download}"
U="${SUDO_USER:-}"
[ "$(id -u)" = 0 ] || { echo "Serve sudo: curl -fsSL $SRV/installa.sh | sudo bash"; exit 1; }
[ -n "$U" ] && [ "$U" != root ] || { echo "Lancialo con sudo dal tuo utente, non da root."; exit 1; }
# è solo per chi ha già Orbita: su un altro Linux mancherebbe tutto il resto
[ -x /usr/local/bin/orbita-shell ] || { echo "Questo comando aggiorna Orbita OS, non lo installa. / This updates an existing Orbita OS, it does not install it."; exit 1; }
H=$(getent passwd "$U" | cut -d: -f6); UID_U=$(id -u "$U"); cfg="$H/.config"; K=/etc/skel/.config
say() { printf '\n\033[1;34m==>\033[0m %s\n' "$*"; }
asu() { runuser -u "$U" -- env HOME="$H" XDG_RUNTIME_DIR="/run/user/$UID_U" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$UID_U/bus" "$@" </dev/null; }
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_SUSPEND=1

main() {
say "1/6 Scarico e controllo il pacchetto"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
case "$SRV" in
  file://*) ;;                               # l'ha già controllato orbita-aggiorna-root: firma e impronta di ogni file
  *) curl -fsSL "$SRV/versione.json" -o "$T/v.json"; curl -fsSL "$SRV/versione.json.firma" -o "$T/v.firma"
     openssl dgst -sha256 -verify /etc/orbita/aggiornamenti.pub -signature "$T/v.firma" "$T/v.json" >/dev/null 2>&1 || { echo "La firma non è valida: non installo niente."; exit 1; } ;;
esac
curl -fsSL "$SRV/pacchetti.txt" -o "$T/pacchetti.txt"
[ ! -f "$T/v.json" ] || grep -q "\"pacchetti.txt\": \"$(sha256sum "$T/pacchetti.txt" | cut -d' ' -f1)\"" "$T/v.json" || { echo "Pacchetto rovinato, riprova."; exit 1; }
mkdir "$T/deb"; A=$(dpkg --print-architecture)
grep -E "^[0-9a-f]{64}  orbita-[a-z]+_[0-9.]+_($A|all)\.deb$" "$T/pacchetti.txt" > "$T/miei"
while read -r _ f; do curl -fsSL "$SRV/$f" -o "$T/deb/$f"; done < "$T/miei"
( cd "$T/deb" && sha256sum -c --quiet ../miei ) || { echo "Pacchetto rovinato, riprova."; exit 1; }

export ORBITA_PUNTO=no      # il punto lo si fa qui, una volta sola: apt non ne deve fare altri
[ ! -x /usr/local/sbin/orbita-punto ] || SUDO_USER="$U" /usr/local/sbin/orbita-punto crea "Prima dell'aggiornamento di Orbita" || echo "(niente punto di ripristino: si va avanti lo stesso)"

say "2/6 Installo i componenti che mancano"
need=""
for p in python3-pyside6.qtwebenginequick python3-pyside6.qtwebenginecore python3-pyside6.qtquick python3-pyside6.qtqml \
  python3-pyside6.qtgui python3-pyside6.qtcore python3-pyside6.qtnetwork qml6-module-qtwebengine qml6-module-qtqml-models \
  qml6-module-qtquick-dialogs qml6-module-qtquick-effects qml6-module-qtquick-shapes qml6-module-qtquick-layouts \
  qml6-module-qtquick-controls qml6-module-qtquick-templates qml6-module-qtquick-window qml6-module-qt-labs-folderlistmodel \
  qt6-svg-plugins qt6-image-formats-plugins curl plymouth plymouth-label qt5ct qt6ct rsync udisks2 openssl pkexec avahi-daemon libnss-mdns 7zip unzip \
  wl-clipboard wtype pipewire-bin grim slurp wf-recorder pciutils ntfs-3g exfatprogs dosfstools \
  tor tor-geoipdb bubblewrap snowflake-client obfs4proxy debsecan bind9-dnsutils systemd-zram-generator \
  fonts-noto-core fonts-noto-cjk locales-all \
  ffmpeg python3-pyside6.qtmultimedia qml6-module-qtmultimedia \
  libreoffice-writer-nogui libreoffice-calc-nogui libreoffice-impress-nogui libreoffice-math-nogui \
  libreoffice-uiconfig-writer libreoffice-uiconfig-calc libreoffice-uiconfig-impress libreoffice-uiconfig-draw \
  mesa-vulkan-drivers libvulkan1 libgomp1 libreoffice-uiconfig-math libreoffice-l10n-it hunspell-it hunspell-en-us hunspell-fr hunspell-es hunspell-de-de \
  hunspell-pt-br fonts-crosextra-carlito fonts-crosextra-caladea fonts-liberation \
  cups cups-client cups-filters cups-ipp-utils ipp-usb \
  poppler-utils python3-pikepdf \
  zoxide ripgrep fd-find git-delta direnv lazygit btop jq; do
  dpkg -s "$p" 2>/dev/null | grep -q '^Status: install ok installed' || need="$need $p"
done
if [ -n "$need" ]; then
  apt-get update -q </dev/null
  # shellcheck disable=SC2086
  apt-get install -y -q --no-install-recommends $need </dev/null
else echo "Ci sono già tutti."; fi
# per chi gioca: se uno non si può mettere (per esempio c'è già il pacchetto di Steam di Valve) si va avanti lo stesso
gio=""; for p in libsdl3-0 gamemode mangohud power-profiles-daemon steam-devices; do
  dpkg -s "$p" 2>/dev/null | grep -q '^Status: install ok installed' && continue
  [ "$p" = steam-devices ] && dpkg -s steam-launcher >/dev/null 2>&1 && continue
  [ "$p" = power-profiles-daemon ] && dpkg -s tlp >/dev/null 2>&1 && continue
  gio="$gio $p"
done
if [ -n "$gio" ]; then [ -n "$need" ] || apt-get update -q </dev/null || true; for p in $gio; do apt-get install -y -q --no-install-recommends --no-remove "$p" </dev/null || echo "($p non si è installato: lo puoi mettere dall'app Giochi)"; done; fi
# il tor di sistema non serve: la finestra Tor di Cometa ne avvia uno suo. Chi l'aveva già acceso lo tiene.
case " $need " in *" tor "*) systemctl disable --now tor >/dev/null 2>&1 || true;; esac
# il motore di Cometa: quello di Debian 13 è del 2024, nei backports c'è quello recente con le correzioni di sicurezza
if ! dpkg --compare-versions "$(dpkg-query -W -f='${Version}' libqt6webenginecore6 2>/dev/null || echo 0)" ge 6.10; then
  echo "Aggiorno il motore di Cometa…"
  grep -rqsE "^[^#]*trixie-backports" /etc/apt/sources.list /etc/apt/sources.list.d || echo "deb https://deb.debian.org/debian trixie-backports main" > /etc/apt/sources.list.d/orbita-backports.list
  { apt-get update -q && apt-get install -y -q --no-install-recommends -t trixie-backports libqt6webenginecore6 libqt6webenginequick6 libqt6webenginecore6-bin libqt6webengine6-data qml6-module-qtwebengine; } </dev/null \
    || echo "Il motore nuovo non si è scaricato: Cometa funziona con quello di prima, ci riprovo al prossimo aggiornamento."
fi

say "3/6 Metto da parte la versione di adesso"
mkdir -p "$T/x"; dpkg-deb -x "$T"/deb/orbita-base_*.deb "$T/x"
SUDO_USER="$U" python3 -I "$T/x/usr/local/sbin/orbita-aggiorna-root" fotografa "$T"/deb/*.deb

say "4/6 Copio la versione nuova"
# i file che Orbita aveva già messo passano ai pacchetti; le impostazioni di sicurezza cambiate da te restano
if ! apt-get install -y -q --reinstall --no-install-recommends --allow-downgrades -o Dpkg::Options::=--force-confold "$T"/deb/*.deb </dev/null; then
  echo "I pacchetti non si sono installati: rimetto la versione di prima."
  python3 -I "$T/x/usr/local/sbin/orbita-aggiorna-root" indietro || true
  exit 1
fi
# tenuti da parte per poter tornare a questa versione
mkdir -p /var/lib/orbita/pacchetti; find /var/lib/orbita/pacchetti -name '*.deb' -delete; cp "$T"/deb/*.deb /var/lib/orbita/pacchetti/
/usr/local/sbin/orbita-archivio || echo "L'archivio di Orbita non risponde ancora: si collega da solo quando risponde."
sync   # sul disco subito: se manca la corrente adesso non restano file vuoti
# nel sistema
fc-cache -f /usr/share/fonts/truetype/orbita-bundled >/dev/null 2>&1 || true
gtk-update-icon-cache -q -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
update-desktop-database -q >/dev/null 2>&1 || true
update-mime-database /usr/share/mime >/dev/null 2>&1 || true
update-alternatives --install /usr/share/icons/default/index.theme x-cursor-theme /usr/share/icons/Orbita/cursor.theme 95 >/dev/null 2>&1 || true
systemctl daemon-reload 2>/dev/null || true
systemctl start orbita-archivio.timer >/dev/null 2>&1 || true
sysctl -q --system >/dev/null 2>&1 || true
# gli utenti che si aggiungono da adesso in poi non ricevono docker e wireshark, che valgono quanto la password di amministratore
sed -i -E '/^EXTRA_GROUPS=/{s/ ?\b(docker|wireshark)\b//g}' /etc/adduser.conf 2>/dev/null || true
systemd-tmpfiles --create --boot /etc/tmpfiles.d/orbita-memoria.conf >/dev/null 2>&1 || true
systemctl start systemd-zram-setup@zram0.service >/dev/null 2>&1 || true
sh /usr/lib/orbita/leggero.sh || true
# Ross è stato tolto, ma i suoi programmi (ascolto dal microfono compreso) partivano ancora a ogni accesso
if [ -e /etc/systemd/user/ovos.target ] || [ -e /etc/systemd/user/ross-cervello.service ]; then
  echo "Spengo i programmi vocali di Ross, che erano rimasti accesi."
  systemctl --global disable ovos.target ross-cervello.service >/dev/null 2>&1 || true
  asu systemctl --user stop ovos.target ovos-listener.service ovos-skills.service ovos-audio.service ovos-messagebus.service ross-cervello.service >/dev/null 2>&1 || true
  rm -f /etc/systemd/user/ovos.target /etc/systemd/user/ovos-{listener,skills,audio,messagebus}.service /etc/systemd/user/ross-cervello.service
  rm -f /etc/systemd/user/*.wants/ovos* /etc/systemd/user/*.wants/ross*
  asu systemctl --user daemon-reload >/dev/null 2>&1 || true
fi
sh /usr/lib/cometa/setup-sistema.sh || echo "(lista dei tracker non aggiornata: ci riprovo la prossima volta)"
# nella cartella dell'utente: la shell si prepara tutta da parte, lo scambio è al passo 6
stamp=$(date +%Y%m%d-%H%M%S)
QS='qs|quickshell'                           # dopo un crash Quickshell si rilancia col nome intero
QS_ON=0; pgrep -u "$U" -x "$QS" >/dev/null 2>&1 && QS_ON=1
# Tutto quello che sta nella cartella dell'utente lo fa l'utente, non root: se lì dentro qualcuno ha messo un collegamento verso
# un file di sistema, root lo seguirebbe e lo leggerebbe o lo riscriverebbe al posto suo.
in_casa() {
set -e
cfg="$HOME/.config"; K=/etc/skel/.config; stamp=$1
mkdir -p "$cfg/quickshell" "$cfg/hypr" "$cfg/gtk-3.0" "$cfg/gtk-4.0" "$cfg/qt5ct" "$cfg/qt6ct" "$cfg/orbita" "$cfg/kitty"
rm -rf "$cfg/quickshell/orbita.nuova" "$cfg/quickshell/orbita.vecchia"
cp -r "$K/quickshell/orbita" "$cfg/quickshell/orbita.nuova"
for f in personale.conf impostazioni.conf; do [ -f "$cfg/hypr/$f" ] || cp "$K/hypr/$f" "$cfg/hypr/$f"; done
for f in hypr/hyprland.conf hypr/hyprlock.conf gtk-3.0/settings.ini gtk-4.0/settings.ini gtk-3.0/gtk.css gtk-4.0/gtk.css qt5ct/qt5ct.conf qt6ct/qt6ct.conf; do
  if ! cmp -s "$K/$f" "$cfg/$f"; then
    if [ "$f" = hypr/hyprland.conf ] && [ -f "$cfg/$f" ]; then cp -p "$cfg/$f" "$cfg/$f.prima-del-$stamp" || true; fi
    rm -f "$cfg/$f.nuovo"; cp "$K/$f" "$cfg/$f.nuovo"; mv "$cfg/$f.nuovo" "$cfg/$f"
  fi
done
# le password con i colori di Orbita, solo a chi non le ha mai aperte
[ -e "$cfg/keepassxc" ] || cp -r "$K/keepassxc" "$cfg/keepassxc" || true
rm -f "$cfg/kitty/tab_bar.py"; cp "$K/kitty/tab_bar.py" "$cfg/kitty/tab_bar.py" 2>/dev/null || true
# i colori nuovi del terminale, solo a chi non ha mai cambiato quei file
for f in kitty/kitty.conf foot/foot.ini; do
  case "$(sha256sum "$cfg/$f" 2>/dev/null | cut -c1-16)" in 9cb33e288800be87|b2a028689a459ec1|de4d4d490c11e8a8) cp -p "$cfg/$f" "$cfg/$f.prima-del-$stamp"; cp "$K/$f" "$cfg/$f";; esac
done
# all'accensione niente testo prima della schermata di blocco (si cambia solo la riga che avvia Hyprland)
for f in .zprofile .bash_profile; do
  if [ -f "$HOME/$f" ]; then sed -i -E 's|^( *exec (start-hyprland\|Hyprland))$|\1 >"$HOME/.cache/hyprland-avvio.log" 2>\&1|' "$HOME/$f"; fi
done
python3 -I /usr/lib/orbita/benvenuto.py "$HOME/.zshrc" /usr/lib/orbita/benvenuto.zsh || true
mkdir -p "$HOME/.cache"; [ -e "$HOME/.hushlogin" ] || : > "$HOME/.hushlogin"
rm -f "$cfg/orbita/tema-app"                 # così orbita-tema rimette chiaro/scuro e colore d'accento
}
# resti di root lasciati da versioni vecchie: tornano dell'utente, senza seguire collegamenti
# si lavora sulle cartelle già aperte: un programma dell'utente non può scambiarle con un collegamento mentre root le percorre
python3 -I - "$cfg" "$UID_U" "$(id -g "$U")" <<'PY' || true
import os, sys
cfg, u, g = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
F = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
def giu(fd):
    for n in os.listdir(fd):
        s = os.lstat(n, dir_fd=fd); cartella = (s.st_mode & 0o170000) == 0o040000
        if s.st_uid == 0 and (cartella or s.st_nlink == 1): os.chown(n, u, g, dir_fd=fd, follow_symlinks=False)
        if cartella:
            try: d = os.open(n, F, dir_fd=fd)
            except OSError: continue
            try: giu(d)
            finally: os.close(d)
try: c = os.open(cfg, F)
except OSError: sys.exit()
if os.fstat(c).st_uid == u:
    for n in ("quickshell", "hypr", "gtk-3.0", "gtk-4.0", "qt5ct", "qt6ct", "orbita", "kitty"):
        try: d = os.open(n, F, dir_fd=c)
        except OSError: continue
        if os.fstat(d).st_uid in (0, u): os.fchown(d, u, g); giu(d)
        os.close(d)
PY
asu bash -c "$(declare -f in_casa); in_casa \"\$1\"" casa "$stamp"
for a in file immagini note programmi mac impagina ritocca onda; do     # i tipi di file aperti dalle app di Orbita
  # shellcheck disable=SC2046
  asu xdg-mime default orbita-$a.desktop $(sed -n 's/^MimeType=//p' /usr/share/applications/orbita-$a.desktop | tr ';' ' ') 2>/dev/null || true
done
asu xdg-mime default cometa.desktop x-scheme-handler/http x-scheme-handler/https text/html application/xhtml+xml 2>/dev/null || true
SIG=$(ls -t "/run/user/$UID_U/hypr" 2>/dev/null | head -1 || true)
if [ -n "$SIG" ]; then
  asu env HYPRLAND_INSTANCE_SIGNATURE="$SIG" orbita-tema >/dev/null 2>&1 || true
  # prima un altro tema: con lo stesso nome Hyprland terrebbe in memoria i disegni vecchi
  asu env HYPRLAND_INSTANCE_SIGNATURE="$SIG" hyprctl setcursor Adwaita 24 >/dev/null 2>&1 || true
  asu env HYPRLAND_INSTANCE_SIGNATURE="$SIG" orbita-cursore >/dev/null 2>&1 || true
  asu systemctl --user daemon-reload >/dev/null 2>&1 || true
  asu systemctl --user start orbita-backup.timer >/dev/null 2>&1 || true
fi

say "5/6 Preparo l'avvio con il logo"
if command -v plymouth-set-default-theme >/dev/null 2>&1; then plymouth-set-default-theme orbita >/dev/null 2>&1 || true; fi
if command -v update-initramfs >/dev/null 2>&1 && ! update-initramfs -u >/dev/null 2>&1; then
  echo "Il logo all'avvio non si è potuto preparare: resta l'avvio di prima."
  sed -i 's/ splash / /' /etc/default/grub.d/orbita-silenzioso.cfg 2>/dev/null || true
fi
if command -v update-grub >/dev/null 2>&1; then update-grub >/dev/null 2>&1 || true; fi
# audio dei Mac (chip Cirrus CS8409): il driver va ricompilato quando cambia il kernel o il driver stesso
if grep -qs "Codec: Cirrus Logic CS8409" /proc/asound/card*/codec#* && grep -qs "Subsystem Id: 0x106b" /proc/asound/card*/codec#* \
   && ! orbita-audio-mac aggiornato; then
  echo "Compilo il driver audio dei Mac (qualche minuto)…"
  orbita-audio-mac </dev/null && AUDIO=1 || echo "Il driver audio non si è compilato: il resto funziona lo stesso."
fi

# l'app tenuta pronta in memoria è ancora quella di prima: la prossima che si apre dev'essere quella nuova
pkill -u "$U" -f 'orbita/app/orbita-app\.py --pronta' 2>/dev/null || true
say "6/6 Riavvio la scrivania e controllo che parta"
[ -z "$SIG" ] || asu env HYPRLAND_INSTANCE_SIGNATURE="$SIG" timeout 20 orbita-barre rinnova >/dev/null 2>&1 || true      # barre e vetro nuovi, a sessione aperta
scambia() {
  # la copia è in /var/lib/orbita/precedente
  asu sh -ec 'cd "$HOME/.config/quickshell"; [ ! -d orbita ] || mv orbita orbita.vecchia; mv orbita.nuova orbita; rm -rf orbita.vecchia'
}
if [ "$QS_ON" = 1 ]; then
  WD=$(basename "$(ls -t /run/user/$UID_U/wayland-? 2>/dev/null | head -1)")
  # schermo bloccato proprio adesso: la scrivania nuova deve riprendere il blocco
  if asu env WAYLAND_DISPLAY="$WD" timeout 3 qs -c orbita ipc call orbita stato 2>/dev/null | grep -q '"blocco":true'; then
    printf 0 | asu tee "/run/user/$UID_U/orbita-avviato" >/dev/null || true
  fi
  # la scrivania vecchia si ferma PRIMA dello scambio: se vede cambiare i suoi file si ricarica da sola e può cadere
  trap 'pkill -CONT -u "$U" -x "$QS" 2>/dev/null; rm -rf "$T"' EXIT
  pkill -STOP -u "$U" -x "$QS" 2>/dev/null || true
  scambia
  pkill -KILL -u "$U" -x "$QS" 2>/dev/null || true
  ok=0; WD=$(basename "$(ls -t /run/user/$UID_U/wayland-? 2>/dev/null | head -1)")
  for _ in $(seq 40); do
    sleep 1
    if asu env WAYLAND_DISPLAY="$WD" timeout 3 qs -c orbita ipc call orbita stato 2>/dev/null | grep -q '"launcher"'; then ok=1; break; fi
  done
  if [ "$ok" = 0 ]; then
    echo "La scrivania nuova non è partita: rimetto la versione di prima."
    python3 -I "$T/x/usr/local/sbin/orbita-aggiorna-root" indietro || true
    exit 3
  fi
  echo "La scrivania nuova è partita."
else scambia; fi
# il primo punto di ripristino, adesso che l'accensione sa rimetterlo e la scrivania è partita
[ -s /var/lib/orbita/punti.json ] && grep -q '"id"' /var/lib/orbita/punti.json || SUDO_USER="$U" /usr/local/sbin/orbita-punto crea "Orbita appena aggiornato" || true
sync
echo "Fatto: Orbita $(cat /etc/orbita/versione). Riavvia quando vuoi per vedere il logo all'avvio e il cursore nuovo ovunque."
[ -z "${AUDIO:-}" ] || echo "RIAVVIA per accendere il driver audio nuovo."
}
main "$@"
