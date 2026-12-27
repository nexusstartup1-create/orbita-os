#!/bin/bash
# Compila la ISO dentro un container Debian 13: funziona da macOS, Windows (WSL) o qualsiasi Linux con Docker.
# Su Mac con chip Apple la versione arm64 si costruisce senza emulazione (molto più veloce).
#
# La costruzione avviene in un volume Docker ("orbita-build-ARCH"), che è un vero file system Linux:
# il disco del Mac (APFS) non supporta i permessi e i file speciali che servono per creare il sistema.
# Alla fine nella cartella del progetto vengono copiati solo la ISO e il registro build.log.
set -euo pipefail
cd "$(dirname "$0")"

# Architettura: sui Mac con chip Apple si costruisce arm64 (veloce, e la VM non deve emulare).
#   ./build-docker.sh          → sceglie da solo (arm64 su Mac Apple, amd64 altrove)
#   ./build-docker.sh amd64    → ISO per PC Intel/AMD
#   ./build-docker.sh arm64    → ISO per VM su Mac Apple / macchine ARM
ARCH="${1:-}"
if [ -z "$ARCH" ]; then
  case "$(uname -m)" in arm64|aarch64) ARCH=arm64 ;; *) ARCH=amd64 ;; esac
fi
echo "[orbita] costruisco la ISO per $ARCH"

docker volume create "orbita-build-$ARCH" >/dev/null

docker run --rm --privileged --platform "linux/$ARCH" -e ARCH="$ARCH" \
  -v "$PWD":/orbita \
  -v "orbita-build-$ARCH":/build \
  debian:trixie \
  bash -c '
    set -e
    # Download più robusti: niente pipelining, niente cache dei proxy, 5 tentativi per file.
    cat > /etc/apt/apt.conf.d/99orbita <<EOF
Acquire::Retries "5";
Acquire::http::Pipeline-Depth "0";
Acquire::http::No-Cache "true";
Acquire::https::No-Cache "true";
EOF
    # 1) Prende ca-certificates (piccolo) in HTTP, riprovando se arriva rovinato.
    for i in 1 2 3 4 5; do
      apt-get update && apt-get install -y ca-certificates && break
      echo "[orbita] download rovinato, nuovo tentativo ($i/5)…"; apt-get clean; sleep 3
    done
    # 2) Da qui in poi tutto passa in HTTPS.
    sed -i "s|http://deb.debian.org|https://deb.debian.org|g" /etc/apt/sources.list.d/debian.sources
    for i in 1 2 3; do
      apt-get update && apt-get install -y live-build && break
      echo "[orbita] nuovo tentativo ($i/3)…"; apt-get clean; sleep 3
    done

    # 3) Copia il progetto nel volume Linux e costruisce lì.
    rm -rf /build/orbita
    mkdir -p /build/orbita
    cp -a /orbita/auto /orbita/config /orbita/build.sh /build/orbita/
    mkdir /build/orbita/pacchetti; find /orbita/pacchetti -mindepth 1 -maxdepth 1 ! -name archivio -exec cp -a {} /build/orbita/pacchetti/ \;
    cd /build/orbita
    status=0
    ./build.sh || status=$?

    # 4) Riporta nella cartella del Mac la ISO e il registro.
    cp -f build.log /orbita/ 2>/dev/null || true
    if [ -f "orbita-os-$(cat config/includes.chroot/etc/orbita/versione)-$ARCH.iso" ]; then
      cp -f "orbita-os-$(cat config/includes.chroot/etc/orbita/versione)-$ARCH.iso" /orbita/
      echo
      echo "[orbita] ISO copiata nella cartella del progetto: orbita-os-$(cat config/includes.chroot/etc/orbita/versione)-$ARCH.iso"
    fi
    exit $status
  '
