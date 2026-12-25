#!/bin/bash
# Compila la ISO di Orbita OS. Va eseguito come root su Debian 13 (o dentro il container di build-docker.sh).
set -euo pipefail
cd "$(dirname "$0")"

if [ "$(id -u)" -ne 0 ]; then
  echo "Serve root: esegui  sudo ./build.sh" >&2
  exit 1
fi

if ! command -v lb >/dev/null 2>&1; then
  apt-get update
  apt-get install -y live-build
fi

chmod +x auto/config config/hooks/normal/*.hook.chroot config/includes.chroot/usr/local/bin/* 2>/dev/null || true

lb clean --purge || true
export ARCH="${ARCH:-amd64}"
lb config
lb build 2>&1 | tee build.log

ISO=$(ls -1 ./*.iso 2>/dev/null | head -n1 || true)
if [ -n "$ISO" ]; then
  mv "$ISO" orbita-os-$(cat config/includes.chroot/etc/orbita/versione)-${ARCH:-amd64}.iso
  echo
  echo "Fatto: $(pwd)/orbita-os-$(cat config/includes.chroot/etc/orbita/versione)-${ARCH:-amd64}.iso"
else
  echo "La ISO non è stata creata: guarda build.log" >&2
  exit 1
fi
