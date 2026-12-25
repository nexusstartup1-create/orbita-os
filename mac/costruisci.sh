#!/bin/bash
# Prepara Orbita per i Mac con chip M1 e M2, partendo dalla ISO arm64 (./build-docker.sh arm64).
#   mac/costruisci.sh            → uscita-mac/orbita-VERSIONE-mac.zip (in parti) + installer_data.json + SHA256SUMS-mac
# Il pacchetto è nel formato dell'installatore di Asahi Linux: ESP, /boot e radice. Lo scarica e lo avvia mac/installa-mac.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
V=$(cat config/includes.chroot/etc/orbita/versione); ISO="orbita-os-$V-arm64.iso"
[ -f "$ISO" ] || { echo "Manca $ISO: prima lancia ./build-docker.sh arm64" >&2; exit 1; }
O=uscita-mac; mkdir -p "$O"
# l'icona per il menu di avvio del Mac
if command -v iconutil >/dev/null; then
  T=$(mktemp -d); mkdir "$T/orbita.iconset"
  for s in 16 32 128 256 512; do
    sips -z $s $s mac/icona.png --out "$T/orbita.iconset/icon_${s}x$s.png" >/dev/null
    sips -z $((s*2)) $((s*2)) mac/icona.png --out "$T/orbita.iconset/icon_${s}x$s@2x.png" >/dev/null
  done
  iconutil -c icns "$T/orbita.iconset" -o mac/orbita.icns
fi
docker volume create orbita-mac >/dev/null
docker run --rm --privileged --platform linux/arm64 -e V="$V" -v "$PWD":/orbita:ro -v "$PWD/$O":/uscita -v orbita-mac:/b \
  debian:trixie bash /orbita/mac/dentro.sh
ls -lh "$O"
