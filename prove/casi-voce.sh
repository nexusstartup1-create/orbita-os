# La voce, con il riconoscimento vero e registrazioni al posto del microfono (SOLO=voce; /voce ha motore, modello e a/*.wav)
echo "— voce —"
cp /prove/voce-finta.sh /usr/local/bin/pw-record; chmod +x /usr/local/bin/pw-record
for n in wpctl brightnessctl playerctl hyprctl loginctl systemctl systemd-run orbita-affianca orbita-screenshot; do rm -f /usr/local/bin/$n; printf '#!/bin/sh\necho "%s $*" >> /tmp/chiamate\n' $n > /usr/local/bin/$n; chmod +x /usr/local/bin/$n; done
mkdir -p /usr/share/applications; cp /desktop/*.desktop /usr/share/applications/ 2>/dev/null
ipc voce comandi; sleep 1.5; stato | jq -e '.voce[0]=="manca"' >/dev/null; verifica "senza il modello propone di installarlo" $?; foto 70-manca; ipc voce chiudi; sleep .5
mkdir -p ~/.local/share/orbita/astro; ln -s /voce/casa ~/.local/share/orbita/astro/voce
parla() { cp "/voce/a/$1.wav" /tmp/parla.wav; : > /tmp/chiamate; ipc voce "${2:-comandi}"; sleep "${3:-2.6}"; ipc voce lascia; for i in $(seq 40); do stato | jq -e '.voce[0]|IN("ascolta","penso")|not' >/dev/null && break; sleep .15; done; sleep .5; }
mostra() { sed 's/^/      /' /tmp/chiamate; stato | jq -c '.voce'; }
titolo() { stato | jq -r '.voce|"\(.[0]) \(.[1])"'; }
cp /voce/a/07-Alice.wav /tmp/parla.wav; : > /tmp/chiamate; ipc voce comandi; sleep 1.1; foto 71-ascolta; sleep 1.4; ipc voce lascia; sleep .12; foto 72-penso; t=$(date +%s%N); for i in $(seq 80); do stato | jq -e '.voce[0]|IN("ascolta","penso")|not' >/dev/null && break; sleep .1; done; echo "   prima risposta dopo $(( ($(date +%s%N)-t)/1000000 )) ms: $(stato | jq -c .voce)"; sleep .4
chiamato 'set-volume @DEFAULT_AUDIO_SINK@ 20%'; verifica "prima volta: volume a venti" $?; foto 73-volume
parla 03-Alice; chiamato 'orbita-apri .*-- gio launch .*cometa.desktop'; verifica "apri Cometa ($(titolo))" $?; foto 74-app
parla 04-Alice; chiamato 'hyprctl dispatch killactive'; verifica "chiudi la finestra" $?
parla 19-Alice; chiamato 'systemd-run .*--on-active=600 '; verifica "timer di dieci minuti" $?
parla 24-Eddy comandi 3.6; chiamato 'cometa --cerca .*istoranti a Milano'; verifica "cerca su internet ($(titolo))" $?; mostra
parla 14-Alice; sleep .6; aperto launcher true; verifica "cerca nei file apre il launcher" $?; foto 75-cerca; mostra; ipc chiudi
parla 20-Alice; titolo | grep -qE 'fatto [0-9]{2}:[0-9]{2}'; verifica "che ore sono ($(titolo))" $?; foto 76-ora
parla 22-Alice; stato | jq -e '.voce[0]=="conferma"' >/dev/null && ! chiamato poweroff; verifica "spegni: prima chiede" $?; foto 77-conferma
ipc voce chiudi; sleep .5; ! chiamato poweroff; verifica "spegni: annullato non spegne" $?
parla 22-Alice; clic $((W/2+166)) 47 1; chiamato 'systemctl poweroff'; verifica "spegni: con Sì spegne" $?
parla 28-Alice comandi 5.5; stato | jq -e '.voce[0]=="nonso"' >/dev/null && ! grep -vE "orbita-suono|orbita:vetro|orbita:goccia|^nmcli|is-active|^bluetoothctl show|activewindow" /tmp/chiamate; verifica "una frase qualsiasi non fa niente" $?; mostra; foto 78-nonso
rm -f /tmp/parla.wav; : > /tmp/chiamate; ipc voce comandi; sleep 1.5; ipc voce lascia; sleep 1; stato | jq -e '.voce[0]=="errore"' >/dev/null; verifica "microfono muto: lo dice ($(titolo))" $?
# dettatura dentro una finestra vera, tocco breve: finisce da sola
cat > /tmp/campo.qml <<'X'
import QtQuick
import Quickshell
import Quickshell.Io
ShellRoot { FloatingWindow { implicitWidth: 700; implicitHeight: 200; TextEdit { id: t; anchors.fill: parent; focus: true; font.pixelSize: 18; wrapMode: TextEdit.Wrap; onTextChanged: f.setText(text) } }
    FileView { id: f; path: "/tmp/dettato"; atomicWrites: false } }
X
qs -p /tmp/campo.qml >/dev/null 2>&1 & sleep 2.5
cp /voce/a/28-Alice.wav /tmp/parla.wav; printf 'roba mia' | wl-copy; ipc voce detta; sleep .1; ipc voce lascia; sleep 11; foto 79-dettato; grep -q 'le scrivo per chiederle un appuntamento martedì prossimo' /tmp/dettato; verifica "detta: scrive nella finestra ($(cat /tmp/dettato))" $?
[ "$(wl-paste -n)" = 'roba mia' ] && ! orbita-appunti lista | grep -q appuntamento; verifica "detta: gli appunti restano com'erano" $?
p=$(grep -lz 'servi' /proc/[0-9]*/cmdline 2>/dev/null | grep -vE "self|thread" | tail -1); [ -n "$p" ]; verifica "il motore resta pronto" $?; echo "   memoria: $(awk "/VmRSS/ {print int(\$2/1024)}" ${p%cmdline}status) MB"
