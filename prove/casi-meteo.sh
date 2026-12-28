# Il meteo nel dock e nel suo pannello (SOLO=meteo). Il servizio è finto: orbita-meteo risponde da qui.
vuoto() { clic $((W-60)) $((H/3)) 0.6; }
sm() { rm -f /usr/local/bin/orbita-meteo; cat > /usr/local/bin/orbita-meteo; chmod +x /usr/local/bin/orbita-meteo; }
riavvia() { qs kill -c orbita; sleep 1; ( qs -c orbita >>/uscita/qs.log 2>&1 & ); sleep 5; }
python3 - <<'P'
import json, datetime
o = [2, 3, 61, 95, 71, 45]; g = [2, 61, 95, 3, 0, 71]; d = datetime.date.today()
json.dump({"stato": "ok", "citta": "Bergamo", "gradi": 7.4, "percepiti": 4.9, "umido": 71, "vento": 12.2, "codice": 2, "giorno": True,
  "ore": [{"ora": "%02d" % ((10 + i) % 24), "gradi": 7 + i / 2, "codice": o[i // 2 % 6], "giorno": i < 8, "pioggia": 0} for i in range(13)],
  "giorni": [{"data": str(d + datetime.timedelta(i)), "codice": g[i], "max": 9 + i % 3, "min": 1 - i % 4, "pioggia": [0, 80, 90, 10, 0, 65][i]} for i in range(6)]}, open("/tmp/meteo.json", "w"))
P
sm <<'F'
#!/bin/sh
echo "$@" >> /tmp/meteo.log
case "$1" in
cerca) echo '{"stato":"ok","citta":[{"nome":"Bergamo","dove":"Provincia di Bergamo, Italia","lat":45.7,"lon":9.67},{"nome":"Bergamo Alta","dove":"Lombardia, Italia","lat":45.7,"lon":9.66}]}' ;;
citta) touch /tmp/meteo-scelta; cat /tmp/meteo.json ;;
*) if [ -e /tmp/meteo-senza-rete ]; then echo '{"stato":"rete","citta":"Bergamo"}'; elif [ -e /tmp/meteo-scelta ]; then cat /tmp/meteo.json; else echo '{"stato":"senza"}'; fi ;;
esac
F
riavvia; foto 80-senza
clic $(dock meteo) 1; aperto sheet '"meteo"'; verifica "meteo: il clic apre il pannello" $?; foto 81-citta
wtype -s 300 bergamo & sleep 2.2; wait $!; grep -q '^cerca bergamo' /tmp/meteo.log; verifica "meteo: cerca la città scritta" $?; foto 82-trovate
wtype -s 300 -k Return & sleep 1.6; wait $!; grep -q '^citta Bergamo 45.7 9.67' /tmp/meteo.log; verifica "meteo: Invio sceglie la prima" $?; foto 83-pannello; sleep 0.4; foto 83-pannello-dopo
clic $(dock meteo) 1; aperto sheet '""'; verifica "meteo: il secondo clic chiude" $?; foto 84-dock
ipc tema scuro; sleep 3.5; ipc meteo; sleep 1; foto 85-notte; vuoto; aperto sheet '""'; verifica "meteo: un clic fuori chiude" $?; ipc tema chiaro
touch /tmp/meteo-senza-rete; riavvia; ipc meteo; sleep 1; foto 86-senza-rete; aperto sheet '"meteo"'; verifica "meteo: senza rete lo dice" $?; ipc chiudi
