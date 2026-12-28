# Il telefono collegato e "Riporta i miei file" (SOLO=telefono), con i programmi veri: il telefono lo fa curl, il vecchio Mac è una cartella.
sm() { cat > "/usr/local/bin/$1"; chmod +x "/usr/local/bin/$1"; }
mkdir -p /etc/orbita ~/.config/orbita; : > /etc/orbita/telefono
V=/media/disco/VecchioMac; mkdir -p $V/Desktop $V/Documents/lavoro $V/Downloads $V/Gioco.app $V/Applications "$V/Desktop/Gioco.app"
echo tesi > $V/Documents/lavoro/tesi.txt; echo app > "$V/Desktop/Gioco.app/x"; head -c 300000000 /dev/urandom > $V/Downloads/film.mp4; for i in $(seq 60); do echo $i > "$V/Desktop/nota $i.txt"; done; : > $V/Documents/.assente.docx.icloud
sm notify-send <<'F'
#!/bin/sh
echo "$@" >> /tmp/avvisi.log
F
# quello del banco non lancia niente: qui serve che lanci
sm systemd-inhibit <<'F'
#!/bin/sh
while case "$1" in --*) true ;; *) false ;; esac; do shift; done; exec "$@"
F
ipc telefono; sleep 1.2; aperto sheet '"telefono"'; verifica "telefono: si apre il pannello" $?; foto 90-spento
# il pannello è in basso a destra: Accendi è l'ultimo pulsante a sinistra
clic $((W-420-24+20+50-0)) $((H-110)) 0.2; for i in $(seq 20); do [ -e ~/.config/orbita/telefono-acceso ] && break; sleep 0.3; done
[ -e ~/.config/orbita/telefono-acceso ]; verifica "telefono: Accendi lo accende" $?
[ -e ~/.config/orbita/telefono-acceso ] || { : > ~/.config/orbita/telefono-acceso; qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; ipc telefono; }
sleep 2.5; foto 91-codice
python3 -c "import urllib.request as u;u.urlopen('http://127.0.0.1:47800/')"; verifica "telefono: il servizio risponde" $?
# si accoppia un telefono senza passare dal codice: la chiave la scrive la prova
g=chiave-di-prova-lunga-abbastanza; python3 -c "import hashlib,json,os;json.dump([{'id':'aa','nome':'iPhone','chiave':hashlib.sha256('$g'.encode()).hexdigest()}],open(os.path.expanduser('~/.config/orbita/telefoni.json'),'w'))"
T() { python3 - "$g" "$@" <<'F'
import sys, urllib.request as u
g, m, v, *d = sys.argv[1:]
print(u.urlopen(u.Request("http://127.0.0.1:47800" + v, d[0].encode() if d else None, {"Cookie": "orbita=" + g, "X-Orbita": "1"}, method=m)).read().decode())
F
}
T GET /lista | grep -q cose; verifica "telefono: quello conosciuto entra" $?; sleep 1; foto 92-collegato
for i in 1 2 3; do T PUT "/su?nome=IMG_$i.jpg" foto$i >/dev/null; done; sleep 2.5
[ "$(find ~ -path '*Dal telefono*' -name 'IMG_*' | wc -l)" = 3 ]; verifica "telefono: le foto arrivano nella cartella" $?
[ "$(grep -c 'dal telefono' /tmp/avvisi.log)" = 1 ]; verifica "telefono: tre foto, un avviso solo" $?
T POST /testo 'ciao dal telefono' >/dev/null; sleep 1; [ "$(wl-paste -n)" = "ciao dal telefono" ]; verifica "telefono: il testo finisce negli appunti" $?
echo relazione > ~/relazione.pdf; ipc chiudi; orbita-telefono ~/relazione.pdf; sleep 1; T GET /lista | grep -q relazione.pdf; verifica "telefono: un file parte dal computer" $?; aperto sheet '"telefono"'; verifica "telefono: e il pannello lo mostra" $?; foto 93-manda
ipc tema scuro; sleep 3; foto 94-notte; ipc tema chiaro; sleep 1
# ── riporta ──
ipc riporta; sleep 2; aperto sheet '"riporta"'; verifica "riporta: si apre" $?; foto 95-dove
clic $((W-230)) $((H-240)) 0.2; sleep 1.5; foto 96-scegli; clic $((W-365)) $((H-110)) 0.1; sleep 0.4      # il disco, poi "Riporta"
foto 97-copia; for i in $(seq 30); do orbita-porta stato | grep -q fatto && break; sleep 0.5; done; sleep 1; foto 98-fatto
[ "$(find ~ -name tesi.txt -exec cat {} +)" = tesi ]; verifica "riporta: dal disco, i file sono al loro posto" $?; [ -z "$(find ~ -name Gioco.app)" ]; verifica "riporta: i programmi del Mac restano fuori" $?
clic $((W-287)) $((H-110)) 0.8; aperto sheet '""'; verifica "riporta: Fine chiude" $?
# dalla rete: l'altro computer è qui, ma si passa dal codice e dalla porta veri
mkdir -p /altro/Desktop /altro/Documents; echo rete > /altro/Documents/dalla-rete.txt; python3 -u /usr/local/bin/orbita-porta offri /altro > /tmp/offri.log 2>&1 & o=$!
for i in $(seq 30); do grep -q smettere /tmp/offri.log && break; sleep 0.3; done; c=$(grep -E '^ +[A-Z2-9]{4} [A-Z2-9]{4}$' /tmp/offri.log | tr -d ' ')
ipc riporta; sleep 1.2; clic $((W-230)) $((H-170)) 1; foto 95-rete; clic $((W-230)) $((H-225)) 0.4; wtype -s 400 -d 40 AAAABBBB; clic $((W-230)) $((H-168)) 0.3; wtype -s 400 -d 30 127.0.0.1; wtype -s 400 -k Return; sleep 2.5; foto 95-sbagliato
clic $((W-230)) $((H-225)) 0.3; wtype -s 300 -k End $(printf -- '-k BackSpace %.0s' $(seq 12)); wtype -s 300 -d 40 $c; wtype -s 400 -k Return; sleep 2.5; foto 95-trovato; clic $((W-365)) $((H-110)) 0.1; sleep 5; [ "$(find ~ -name dalla-rete.txt -exec cat {} +)" = rete ]; verifica "riporta: dalla rete, con il codice" $?; foto 95-arrivato; kill $o
ipc backup; sleep 1.2; foto 99-backup; ipc chiudi
