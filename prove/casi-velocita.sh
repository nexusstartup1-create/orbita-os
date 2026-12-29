# Quanto ci mette la scrivania (SOLO=velocita): da spenta a pronta, la ricerca che si apre, la memoria.
echo "— velocità —"; ms() { date +%s%3N; }; sotto() { [ "$2" -le "$3" ]; verifica "$1: $2 $4 (limite $3)" $?; }
qs kill -c orbita; sleep 2; a=$(ms); ( MALLOC_CONF="narenas:2,dirty_decay_ms:1000,muzzy_decay_ms:0,thp:never" qs -c orbita >>/uscita/qs.log 2>&1 & ); for i in $(seq 200); do stato | grep -q launcher && break; sleep 0.05; done; sotto "la scrivania è pronta in" $(( $(ms) - a )) 4000 ms
sleep 6; t=0; for i in 1 2 3 4 5; do ipc chiudi; sleep 0.5; a=$(ms); ipc launcher; for j in $(seq 100); do aperto launcher true && break; done; b=$(( $(ms) - a )); [ $b -gt $t ] && t=$b; done; sotto "la ricerca si apre, il caso peggiore di 5," $t 400 ms
ipc chiudi; sleep 2; p=$(for x in /proc/[0-9]*; do case "$(readlink $x/exe)" in */qs|*quickshell*) echo "${x#/proc/}"; esac; done | tail -1); [ -n "$p" ]; verifica "la scrivania è accesa" $?; sotto "memoria della scrivania" $(( $(awk '/^Pss:/{print $2}' /proc/$p/smaps_rollup) / 1024 )) 700 MB
c() { awk '{print $14+$15}' /proc/$p/stat; }; x=$(c); sleep 10; sotto "processore da ferma, in 10 secondi," $(( ($(c) - x) * 10 )) 1000 ms
