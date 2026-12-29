# Schermata di accesso: si blocca, dice di no alla password sbagliata, apre con quella giusta (SOLO=blocco)
# Poi con le scelte di Impostazioni: orario al minimo e al massimo, foto, foto che manca, file rotto. PARTE=2 la seconda metà.
# PARTE=3 con RIS=1920x1080 e IMMAGINE=orbita-prove-agente: la pagina vera di Impostazioni, poi la schermata che le ubbidisce.
echo "— schermata di accesso —"
echo 'root:prova-orbita' | chpasswd
printf 'auth required pam_unix.so\naccount required pam_unix.so\n' > /etc/pam.d/login
blocco() { stato | jq -r .blocco; }
B=~/.config/orbita/blocco
# dove sta il campo della password con le scelte di adesso: lo dice Blocco.js, lo stesso della schermata vera
mkdir -p /tmp/mis; cp /skel/.config/quickshell/orbita/Blocco.js /tmp/mis/
campo() {
  cat > /tmp/mis/shell.qml <<Q
import QtQuick
import Quickshell
import Quickshell.Io
import "Blocco.js" as B
ShellRoot { FileView { id: f; path: "$B"; blockLoading: true; printErrors: false }
  Component.onCompleted: { const m = B.misure($W, $H, B.leggi(f.text())); console.log("CAMPO", Math.round(m.accessoY + 189 * m.u + 6), Math.round(m.k * 100)); Qt.quit(); } }
Q
  timeout 8 qs -p /tmp/mis/shell.qml 2>&1 | grep -o 'CAMPO [0-9]* [0-9]*' | head -1 | cut -d' ' -f2,3; }
scrivi() { clic $((W/2 - 40)) $Y 0.4; wtype -s 400 -d 30 "$1" -s 400 -k Return; }      # tutto insieme: sotto blocco sway dà la tastiera solo alla prima wtype
apre() { for i in $(seq 40); do sleep 0.1; [ "$(blocco)" = false ] && return 0; done; return 1; }
giro() { # nome, foto: blocca, password sbagliata, password giusta
  read -r Y K < <(campo); echo "  · $1: password a $Y su $H, orario $K%"
  ipc lock; sleep 2.5; [ "$(blocco)" = true ]; verifica "$1: si blocca" $?; foto "$2"
  scrivi sbagliata; sleep 3; [ "$(blocco)" = true ]; verifica "$1: password sbagliata, resta chiusa" $?; [ -n "${3:-}" ] && foto "$2-errata"
  scrivi prova-orbita; apre; verifica "$1: password giusta, si apre" $?; sleep 0.8; }
if [ "${PARTE:-1}" = 1 ]; then
rm -f $B; read -r Y K < <(campo)
ipc lock; sleep 2; [ "$(blocco)" = true ]; verifica "si blocca" $?; foto 60-accesso
scrivi sbagliata & sleep 1.9; foto 62-controllo; wait $!; sleep 3; [ "$(blocco)" = true ]; verifica "password sbagliata: resta chiusa" $?; foto 63-errata
scrivi prova-orbita; apre; verifica "password giusta: si apre" $?; sleep 0.8; foto 64-aperta
# il file prima non c'era: la schermata lo deve vedere lo stesso
echo '{"ora": 4, "cifre": "piene"}' > $B.nuovo; mv $B.nuovo $B; giro "orario al massimo" 65-massimo errata
echo '{"ora": 0.4, "posto": "sinistra", "cifre": "sottili", "colore": "arancio", "luna": false}' > $B.nuovo; mv $B.nuovo $B; giro "orario al minimo" 66-minimo
elif [ "$PARTE" = 3 ]; then
rm -f $B
swaymsg 'for_window [app_id="orbita-impostazioni"] floating enable, border none, resize set 1040 740, move position 440 120' >/dev/null
python3 -B /usr/lib/orbita/app/orbita-app.py impostazioni blocco > /uscita/app.log 2>&1 & A=$!
sleep 6; foto 73-pagina
tira() { m "vai $1 $2" "aspetta 300" "vai $(($1+1)) $2" "aspetta 200" giu; for i in 1 2 3 4 5 6 7 8 9 10; do m "vai $(($1+($3-$1)*i/10)) $(($2+($4-$2)*i/10))" "aspetta 40"; done; sleep 1.2; [ -n "$5" ] && foto "$5"; m su; sleep 1.2; }
tira 1179 449 1259 479 74-tirando
jq -e '.ora > 1.5 and .ora < 2.5' $B >/dev/null; verifica "tirando l'angolo nell'anteprima cresce ($(jq .ora $B 2>/dev/null))" $?
foto 75-tirato; sleep 0.3; giro "come nell'anteprima" 76-vera
sleep 1; m "vai 1100 700" "aspetta 100"; for i in $(seq 8); do m "rotella 3" "aspetta 80"; done; sleep 1; foto 77-sfondi
kill $A; grep -E "Blocco|Error" /uscita/app.log | head; ! grep -q "Blocco" /uscita/app.log; verifica "nessun errore dalla pagina" $?
else
cp /usr/share/backgrounds/orbita/lama-giorno.jpg ~/.config/orbita/blocco-foto-1.jpg
echo '{"ora": 4, "cifre": "alte", "colore": "rosa", "sfondo": "mia:blocco-foto-1.jpg"}' > $B; giro "con una foto" 67-foto errata
rm ~/.config/orbita/blocco-foto-1.jpg; giro "foto cancellata" 68-senza-foto
echo '{"sfondo": "mia:blocco-foto-2.jpg", "ora": 1.6, "posto": "destra", "colore": "verde"}' > $B; head -c 40000 /dev/urandom > ~/.config/orbita/blocco-foto-2.jpg; giro "foto rotta" 69-foto-rotta
echo '{"sfondo": "scrivania", "data": false}' > $B; giro "sfondo della scrivania" 70-scrivania
head -c 3000 /dev/urandom > $B; giro "file rotto" 71-file-rotto
echo '{"ora": 1e300, "posto": 7, "cifre": ["alte"], "colore": "__proto__", "sfondo": "mia:../../../etc/passwd", "data": "no", "luna": null}' > $B; giro "valori assurdi" 72-assurdi
# mentre è bloccato le scelte cambiano sotto: non deve cadere né aprirsi
read -r Y K < <(campo); ipc lock; sleep 1.5
for x in '{"ora":3,"sfondo":"scrivania"}' '[]' '{"ora":0.4,"cifre":"alte","luna":false}' 'null' '{"ora":2,"posto":"destra"}' '{}'; do echo "$x" > $B; sleep 0.35; done; rm -f $B; sleep 1
[ "$(blocco)" = true ]; verifica "scelte cambiate da bloccato: resta chiusa" $?; echo '{}' > $B
scrivi prova-orbita; apre; verifica "e si apre con la password" $?
fi
stato | grep -q launcher; verifica "la shell è in piedi" $?
