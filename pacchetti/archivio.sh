#!/bin/bash
# Fa l'archivio di Orbita in pacchetti/archivio/: la base bloccata più i pacchetti di Orbita, con indice e firma.
#   pacchetti/archivio.sh CARTELLA   dove sono i pacchetti orbita-*.deb già fatti
#   pacchetti/archivio.sh chiave     crea la chiave di firma, se non c'è
# La chiave privata sta FUORI dal progetto, accanto a quella degli aggiornamenti: ~/.config/orbita-firma/archivio.asc
set -euo pipefail
QUI="$(cd "$(dirname "$0")" && pwd)"; K="$HOME/.config/orbita-firma/archivio.asc"
if [ ! -f "$K" ]; then
  mkdir -p "$(dirname "$K")"; chmod 700 "$(dirname "$K")"
  (umask 077; "$QUI/contenitore.sh" -- sh -c 'export GNUPGHOME=$(mktemp -d); gpg -q --batch --passphrase "" --quick-gen-key "Orbita OS archivio" ed25519 sign never 2>/dev/null; gpg -q --armor --export-secret-keys' > "$K.nuova")
  grep -q "PRIVATE KEY" "$K.nuova"; mv "$K.nuova" "$K"
  echo "Creata la chiave per firmare l'archivio: $K (fanne una copia al sicuro)"
fi
pubblica() { "$QUI/contenitore.sh" -v "$K":/chiave:ro -- sh -c 'export GNUPGHOME=$(mktemp -d); gpg -q --batch --import /chiave 2>/dev/null; gpg -q --export'; }
[ -s "$QUI/orbita-archivio.gpg" ] || pubblica > "$QUI/orbita-archivio.gpg"
pubblica | cmp -s - "$QUI/orbita-archivio.gpg" || { echo "orbita-archivio.gpg non è di questa chiave: chi ha già Orbita rifiuterebbe l'archivio."; exit 1; }
[ "${1:-}" != chiave ] || exit 0
D="${1:?cartella dei pacchetti}"; O="$QUI/archivio"
python3 "$QUI/base.py" scarica
rm -rf "$O"; mkdir -p "$O"; ln "$QUI"/base/*.deb "$O/"; cp "$D"/orbita-*.deb "$O/"
"$QUI/contenitore.sh" -v "$O":/a -v "$K":/chiave:ro -- bash -ec '
  cd /a; export GNUPGHOME=$(mktemp -d); gpg -q --batch --import /chiave 2>/dev/null
  apt-ftparchive packages . | sed "s|^Filename: \./|Filename: |" > Packages; xz -k9 Packages; gzip -kn9 Packages
  apt-ftparchive -o APT::FTPArchive::Release::Origin=Orbita -o APT::FTPArchive::Release::Label=Orbita -o APT::FTPArchive::Release::Suite=stable \
    -o APT::FTPArchive::Release::Codename=orbita -o APT::FTPArchive::Release::Architectures="amd64 arm64" -o APT::FTPArchive::Release::Description="Orbita OS" release . > /tmp/Release
  mv /tmp/Release Release; gpg -q --batch --clearsign -o InRelease Release; gpg -q --batch --armor --detach-sign -o Release.gpg Release
  gpgv -q --keyring /orbita/pacchetti/orbita-archivio.gpg InRelease'
echo "Archivio pronto: $(ls "$O"/*.deb | wc -l | tr -d ' ') pacchetti, $(du -sh "$O" | cut -f1)"
