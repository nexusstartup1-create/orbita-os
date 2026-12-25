# Schermata di accesso: si blocca, dice di no alla password sbagliata, apre con quella giusta (SOLO=blocco)
echo "— schermata di accesso —"
echo 'root:prova-orbita' | chpasswd
printf 'auth required pam_unix.so\naccount required pam_unix.so\n' > /etc/pam.d/login
blocco() { stato | jq -r .blocco; }
scrivi() { clic $((W/2)) $((H*49/100)) 0.4; wtype -s 400 -d 30 "$1" -s 400 -k Return; }      # tutto insieme: sotto blocco sway dà la tastiera solo alla prima wtype
ipc lock; sleep 2; [ "$(blocco)" = true ]; verifica "si blocca" $?; foto 60-accesso
scrivi sbagliata & sleep 1.9; foto 62-controllo; wait $!; sleep 3; [ "$(blocco)" = true ]; verifica "password sbagliata: resta chiusa" $?; foto 63-errata
scrivi prova-orbita
for i in $(seq 40); do sleep 0.1; [ "$(blocco)" = false ] && break; done; [ "$(blocco)" = false ]; verifica "password giusta: si apre" $?; sleep 0.8; foto 64-aperta
