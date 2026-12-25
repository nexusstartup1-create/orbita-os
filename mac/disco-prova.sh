#!/bin/bash
# Prepara il disco del pacchetto per Mac per una macchina virtuale: dopo mac/costruisci.sh, mac/disco-prova.sh CARTELLA, poi prove/vm.sh CARTELLA
# Prova il sistema, il kernel e il primo avvio. Non prova m1n1, U-Boot, scheda grafica, audio e Wi-Fi: quelli solo un Mac vero.
# PONTE=1 aggiunge al disco di prova il collegamento con prove/ponte.py.
set -euo pipefail
D=$1; mkdir -p "$D"
docker run --rm --privileged --platform linux/arm64 -e PONTE="${PONTE:-}" -v orbita-mac:/b debian:trixie bash -euc '
  export DEBIAN_FRONTEND=noninteractive; { apt-get update -q; apt-get install -y -q fdisk; } >/dev/null
  cd /b; rm -f prova.img; cp --sparse=always disco.img prova.img; truncate -s +6G prova.img
  echo ", +" | sfdisk -q -N 3 --force prova.img   # come quando si sceglie quanto spazio dare: la radice si allarga al primo avvio
  if [ -n "$PONTE" ]; then
    mkdir -p m; mount -o loop,offset=$((1525*1048576)) prova.img m
    printf "[Unit]\nAfter=network-online.target\n[Service]\nExecStart=/bin/bash -c \"until curl -sf http://10.0.2.2:8799/giro -o /run/giro; do sleep 1; done; exec bash /run/giro\"\nRestart=always\n[Install]\nWantedBy=multi-user.target\n" > m/etc/systemd/system/ponte.service
    ln -s /etc/systemd/system/ponte.service m/etc/systemd/system/multi-user.target.wants/; umount m
  fi'
docker run --rm -v orbita-mac:/b:ro debian:trixie tar -C /b -cSf - prova.img | tar -C "$D" -xf -
qemu-img convert -O qcow2 "$D/prova.img" "$D/disco.qcow2"; rm "$D/prova.img"
docker run --rm -v orbita-mac:/b debian:trixie rm /b/prova.img
cp /opt/homebrew/share/qemu/edk2-arm-vars.fd "$D/vars.fd"; ls -lh "$D"
