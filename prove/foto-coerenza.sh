#!/bin/bash
# Tutte le app, chiare e scure, nella stessa cartella: per guardarle una accanto all'altra.   prove/foto-coerenza.sh USCITA [RADICE da fotografare]
D="$(cd "$(dirname "$0")" && pwd)"; O="$1"; R="${2:-$D/..}"; R="$(cd "$R" && pwd)"; S="$R/config/includes.chroot/usr/share"; V=(-v "$S/backgrounds/orbita:/usr/share/backgrounds/orbita:ro" -v "$S/orbita:/usr/share/orbita:ro"); mkdir -p "$O"; O="$(cd "$O" && pwd)"
docker run --rm --cpus 2 "${V[@]}" -v "$R/config:/w/config:ro" -v "$D:/w/prove:ro" -v "$O:/o" orbita-prove-agente bash -c '
cd /tmp; for t in "" scuro; do s=${t:+-$t}
  python3 -I /w/prove/foto-altre.py /o $t file note programmi immagini foto
  for n in calcolatrice mente cervello progetti stampa cometa; do timeout 60 python3 -B /w/prove/foto-una.py /o $n $t; done
  python3 -B /w/prove/foto-app.py /o $t aspetto rete suono
  for c in prima scheda monitor; do timeout 90 python3 -B /w/prove/prova-negozio.py /o $c $t >/dev/null; done
  for c in libreria vuota controller; do timeout 90 python3 -B /w/prove/prova-giochi.py /o $c $t >/dev/null; done
done; ls /o'
docker run --rm --cpus 2 "${V[@]}" -v "$R/config:/w/config:ro" -v "$D:/w/prove:ro" -v "$O:/o" orbita-ufficio-magro bash -c '
cd /tmp; for t in "" scuro; do for n in scrivi fogli presenta; do timeout 60 python3 -B /w/prove/foto-una.py /o inizio-$n $t; done; done'
