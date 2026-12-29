# Il pannello delle impostazioni rapide (SOLO=pannello). Qui non c'è né PipeWire né uno schermo da regolare: al loro posto
# due casse e due microfoni finti, scritti in QML, e un brightnessctl finto che si ricorda il valore.
echo "— pannello —"
ipc quick; sleep 1.5; foto 69-senza-audio; qs -c orbita ipc call pannello stato | jq -e '.volume == -1 and .uscita == "Nessuna uscita audio"' >/dev/null; verifica "pannello: senza casse lo dice, e non si rompe" $?
qs kill -c orbita >/dev/null 2>&1; sleep 1; D=~/.config/quickshell/orbita; mkdir -p $D/finto
cat > $D/finto/Pipewire.qml <<'Q'
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
Singleton {
    id: p
    IpcHandler { target: "finto"; function volume(v: int): void { p.defaultAudioSink.audio.volume = v / 100; } }
    component Voce: QtObject { property bool muted: false; property real volume: 0.5 }
    component Nodo: QtObject { property string description; property string nickname; property string name; property bool isSink: true; property bool isStream: false; property var audio: Voce {} }
    property Nodo casse: Nodo { description: "Built-in Audio Analog Stereo"; name: "alsa_output.pci" }
    property Nodo cuffie: Nodo { description: "WH-1000XM4"; name: "bluez_output.38" }
    property Nodo hdmi: Nodo { description: "Built-in Audio Digital Stereo (HDMI)"; name: "alsa_output.hdmi" }
    property Nodo mic: Nodo { description: "Built-in Audio Analog Stereo"; name: "alsa_input.pci"; isSink: false }
    property Nodo micUsb: Nodo { description: "Blue Yeti"; name: "alsa_input.usb"; isSink: false }
    property Nodo app: Nodo { description: "Cometa"; name: "cometa"; isStream: true }
    property var nodes: ({ values: [casse, cuffie, hdmi, mic, micUsb, app] })
    property var defaultAudioSink: casse
    property var defaultAudioSource: mic
    property var preferredDefaultAudioSink: null
    property var preferredDefaultAudioSource: null
    onPreferredDefaultAudioSinkChanged: defaultAudioSink = preferredDefaultAudioSink
    onPreferredDefaultAudioSourceChanged: defaultAudioSource = preferredDefaultAudioSource
}
Q
printf 'import QtQuick\nQtObject { property var objects: [] }\n' > $D/finto/PwObjectTracker.qml
sed -i 's/^import Quickshell.Services.Pipewire.*/import "finto"/' $D/QuickSettings.qml $D/Shelf.qml
echo 40 > /tmp/luce; printf '#!/bin/sh\ncase "$*" in *-m*) echo "finto,backlight,40,$(cat /tmp/luce)%%,100";; *) for a; do :; done; echo "${a%%%%}" > /tmp/luce; echo x >> /tmp/luce-volte;; esac\n' > /usr/local/bin/brightnessctl; chmod +x /usr/local/bin/brightnessctl
( qs -c orbita >/uscita/qs.log 2>&1 & ); for i in $(seq 60); do stato | grep -q launcher && break; sleep 0.5; done; sleep 3
pan() { qs -c orbita ipc call pannello stato 2>/dev/null; }
dov() { pan | jq -r ".dove[\"$1\"] | \"\(.[0]) \(.[1])\""; }; largo() { pan | jq -r ".dove[\"$1\"][2]"; }
sta() { pan | jq -e "$1" >/dev/null; }
sul() { read x y <<< "$(dov $1)"; l=$(largo $1); echo "$((x - l/2 + $2)) $y"; }      # un punto del cursore, da sinistra
apri() { sta .volume; ipc chiudi; sleep 0.4; clic $(dock stato) 2; }
apri; aperto quick true; verifica "pannello: si apre dallo stato" $?; foto 70-chiaro
sta '.contenuto > 300 and .contenuto <= .massimo'; verifica "pannello: ci sta tutto senza scorrere ($(pan | jq -c '[.contenuto,.massimo]'))" $?
wtype -s 300 -k Right; sleep 0.8; sta '.volume == 55'; verifica "volume: appena aperto, le frecce lo regolano" $?
wtype -s 200 -k Prior; sleep 0.8; sta '.volume == 75'; verifica "volume: Pag su, 20 in più" $?
read x y <<< "$(sul volume 150)"; m "vai $x $y" "aspetta 100" giu "aspetta 100" "vai $((x-20)) $y" "aspetta 80" "vai $((x-50)) $y" "aspetta 500"; sleep 0.9; foto 71-trascina; m su; sleep 0.8; v=$(pan | jq .volume); [ "$v" -gt 5 ] && [ "$v" -lt 40 ]; verifica "volume: trascinando si abbassa ($v)" $?
m "rotella -1" "aspetta 200" "rotella -1"; sleep 0.8; w=$(pan | jq .volume); [ "$w" -gt "$v" ]; verifica "volume: la rotellina lo alza ($v → $w)" $?
clic $(sul volume 22); sta '.muto'; verifica "volume: un clic sull'altoparlante lo zittisce" $?; foto 72-muto
clic $(sul volume 22); sta '(.muto | not) and .volume == '$w; verifica "volume: un altro clic e torna com'era" $?
# il cursore segue i cambi fatti da altri anche dopo averlo trascinato (prima si staccava)
qs -c orbita ipc call finto volume 80; sleep 0.8; foto 73-da-fuori; sta '.volume == 80' && [ "$(pan | jq .volumeVisto)" = 80 ]; verifica "volume: cambiato da fuori, il cursore lo segue" $?
read x y <<< "$(sul luce 200)"; m "vai $x $y" "aspetta 100" giu "vai $((x+20)) $y" "vai $((x+40)) $y" "vai $((x+60)) $y" "vai $((x+80)) $y" su; sleep 1; [ "$(cat /tmp/luce)" = "$(pan | jq .luce)" ] && [ "$(cat /tmp/luce)" -gt 60 ]; verifica "luminosità: trascinando arriva l'ultimo valore ($(cat /tmp/luce)%, $(wc -l < /tmp/luce-volte) comandi)" $?
p=$(dov volume); clic $(dov scegli) 1; sta .scegli; verifica "audio: si apre la scelta" $?; foto 74-audio
[ "$(dov volume)" = "$p" ]; verifica "audio: il volume non si sposta" $?
clic $(dov uscita1); sta '.uscita == "WH-1000XM4"'; verifica "audio: si passa alle cuffie" $?
clic $(dov ingresso1); sta '.microfono == "Blue Yeti"'; verifica "audio: si cambia microfono" $?
clic $(sul livelloMic 22); sta '.micOn | not'; verifica "audio: il microfono si spegne da qui" $?; foto 75-audio-cambiato
wtype -s 200 -k Escape; sleep 0.6; sta '.scegli | not' && aperto quick true; verifica "audio: Esc torna alle impostazioni" $?
clic $(dov microfono); sta .micOn; verifica "interruttori: microfono" $?
clic $(dov campana); aperto dnd true; verifica "interruttori: non disturbare" $?; clic $(dov campana); aperto dnd false; verifica "interruttori: e si spegne" $?
clic $(dov musica); aperto suoni false; verifica "interruttori: suoni" $?; clic $(dov musica)
: > /tmp/chiamate; clic $(dov wifi); chiamato "nmcli radio wifi"; verifica "connessioni: Wi-Fi" $?; clic $(dov bluetooth); chiamato "bluetoothctl power"; verifica "connessioni: Bluetooth" $?
clic $(dov tema-scuro) 3; aperto scuro true && aperto tema '"scuro"'; verifica "tema: scuro con un clic" $?; foto 76-scuro; clic $(dov scegli) 1; foto 77-audio-scuro; clic $(dov scegli)
clic $(dov tema-auto) 2; aperto tema '"auto"'; verifica "tema: automatico con un clic" $?
clic $(dov tema-chiaro) 3; aperto scuro false && aperto tema '"chiaro"'; verifica "tema: chiaro con un clic" $?
apri; wtype -s 300 -k Tab -s 150 -k Tab -s 150 -k Tab -s 150 -k Return -s 4000 & sleep 3.5; foto 78-tastiera; wait $!; aperto tema '"scuro"'; verifica "tastiera: Tab fino a Scuro e Invio" $?; ipc tema chiaro; sleep 3
clic $(dov notte); aperto notteOn true; verifica "notifiche: silenzio di notte" $?; foto 79-notte; clic $(dov notte)
for i in 1 2 3; do notify-send -a Posta "Messaggio $i" "Ci vediamo alle cinque"; done; notify-send -a Agenda "Riunione" "Tra dieci minuti"; sleep 6; foto 80-notifiche; [ "$(stato | jq .notifiche)" = 4 ]; verifica "notifiche: ci sono" $?
porta() { apri; : > /tmp/chiamate; clic $(dov $1) 1; eval "$2"; verifica "porte: $1" $?; }
porta impostazioni 'chiamato "orbita-impostazioni"'; porta wifiDettagli 'chiamato "orbita-impostazioni rete"'; porta bluetoothDettagli 'chiamato "orbita-impostazioni bluetooth"'; porta spegni 'chiamato orbita-powermenu'
porta finestre 'aperto overview true'; porta razzo 'aperto sheet "\"updates\""'; porta disco 'aperto sheet "\"backup\""'; porta telefono 'aperto sheet "\"telefono\""'; porta scatola 'aperto sheet "\"riporta\""'
apri; clic $(dov scegli) 1; : > /tmp/chiamate; clic $(dov altreAudio) 1; chiamato "orbita-impostazioni audio"; verifica "porte: altre impostazioni dell'audio" $?
apri; wtype -s 300 -k Escape; sleep 0.6; aperto quick false; verifica "pannello: Esc chiude" $?
apri; wtype -s 400 $(for i in $(seq 20); do echo -k Tab -s 60; done) -s 2500 & sleep 4; foto 81-ultimo; wait $!; : > /tmp/chiamate; wtype -s 200 -k Return; sleep 1; aperto sheet '"riporta"'; verifica "tastiera: Tab arriva fino all'ultima voce" $?
# fermo: con il pannello aperto e nessuno che tocca, la shell non deve lavorare
apri; m "vai 700 300"; sleep 4; t() { cat /proc/[0-9]*/stat 2>/dev/null | sed 's/(.*)/x/' | awk '{s+=$14+$15} END{print s}'; }; a=$(t); sleep 5; b=$(t); ipc chiudi; sleep 3; c=$(t); sleep 5; d=$(t); [ $((b-a)) -lt 25 ]; verifica "pannello: aperto e fermo non consuma" $?; echo "  processore in 5 s: aperto $((b-a)) centesimi, chiuso $((d-c))"
