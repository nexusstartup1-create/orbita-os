#!/bin/bash
# Compila la ISO di Orbita OS. Va eseguito come root su Debian 13 (o dentro il container di build-docker.sh).
set -euo pipefail
cd "$(dirname "$0")"

if [ "$(id -u)" -ne 0 ]; then
  echo "Serve root: esegui  sudo ./build.sh" >&2
  exit 1
fi

export ARCH="${ARCH:-amd64}"
V=$(cat config/includes.chroot/etc/orbita/versione); QUI="$PWD"
if ! command -v lb >/dev/null 2>&1 || ! command -v python3 >/dev/null 2>&1; then
  apt-get update
  apt-get install -y live-build python3 ca-certificates xz-utils
fi

# Si costruisce in una copia (iso/): lì i file di Orbita diventano pacchetti, e il progetto resta com'è.
mkdir -p iso; ( cd iso; [ ! -d config ] || lb clean --purge || true )
rm -rf "$QUI/iso/auto" "$QUI/iso/config"; cp -a auto config iso/
python3 pacchetti/base.py scarica
D="$QUI/iso/config/includes.chroot"; mkdir -p "$QUI/iso/file"; mv "$D/etc/calamares" "$QUI/iso/file/"
rm -rf "$QUI/iso/config/includes.chroot"; mkdir -p "$D/etc" "$D/root/pacchetti-orbita"
mv "$QUI/iso/file/calamares" "$D/etc/calamares"; rmdir "$QUI/iso/file"      # l'installatore serve solo nella ISO: resta fuori dai pacchetti
pacchetti/fai.sh "$QUI/iso/pacchetti"
cp iso/pacchetti/orbita-*_"$V"_all.deb "iso/pacchetti/orbita-shell_${V}_$ARCH.deb" pacchetti/base/*_"$ARCH".deb "$D/root/pacchetti-orbita/"
cd iso; chmod +x auto/config config/hooks/normal/*.hook.chroot

# blocchi grandi, e sui PC il filtro per il codice x86: la ISO pesa meno senza togliere niente
export MKSQUASHFS_OPTIONS="-b 1M"; [ "$ARCH" != amd64 ] || MKSQUASHFS_OPTIONS="$MKSQUASHFS_OPTIONS -Xbcj x86"
lb config
lb build 2>&1 | tee "$QUI/build.log"

ISO=$(ls -1 ./*.iso 2>/dev/null | head -n1 || true)
if [ -n "$ISO" ]; then
  mv "$ISO" "$QUI/orbita-os-$V-$ARCH.iso"
  echo
  echo "Fatto: $QUI/orbita-os-$V-$ARCH.iso"
else
  echo "La ISO non è stata creata: guarda build.log" >&2
  exit 1
fi
