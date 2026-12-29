#!/bin/bash
# Fa i pacchetti di Orbita da config/includes.chroot. Serve dpkg-deb: gira in Debian, o nel contenitore (contenitore.sh).
#   pacchetti/fai.sh USCITA [ALTRI]   ALTRI = cartella con file da mettere al posto di quelli del progetto
# Ogni file deve appartenere a un pacchetto: se qui sotto non c'è una regola che lo riguarda, ci si ferma.
set -euo pipefail
QUI="$(cd "$(dirname "$0")" && pwd)"; R="$QUI/../config/includes.chroot"; O="${1:?cartella di uscita}"; ALTRI="${2:-}"
V=$(cat "$R/etc/orbita/versione"); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p "$O"; O="$(cd "$O" && pwd)"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(date +%s)}"
TUTTI="orbita-base orbita-tema orbita-app orbita-cometa orbita-shell"

mkdir "$T/tutto"
tar -C "$R" --exclude __pycache__ --exclude .DS_Store --exclude vetro.frag --exclude './etc/calamares' -cf - . | tar -C "$T/tutto" --no-same-owner -xf -
[ -z "$ALTRI" ] || cp -r "$ALTRI/." "$T/tutto/"
cd "$T/tutto"
# plymouthd.conf è di Debian: Orbita ne porta una copia e la mette a posto quando si configura
mv etc/plymouth/plymouthd.conf usr/share/orbita/plymouthd.conf; rmdir etc/plymouth
install -Dm644 "$QUI/orbita.pref" etc/apt/preferences.d/orbita.pref
install -Dm644 "$QUI/orbita.sources" usr/share/orbita/orbita.sources
install -Dm644 "$QUI/orbita-archivio.gpg" usr/share/keyrings/orbita-archivio.gpg

di_chi() {
  case "$1" in
    usr/lib/orbita/hyprbars/hyprbars-*.so) echo orbita-shell:${1##*-} ;;
    etc/skel/*|usr/lib/orbita/hyprbars/*|usr/share/orbita/lingue/*) echo orbita-shell ;;
    usr/lib/cometa/*|usr/share/cometa/*|usr/local/bin/cometa|usr/share/applications/cometa.desktop) echo orbita-cometa ;;
    usr/local/bin/orbita-aggiorna|usr/local/sbin/*|usr/share/polkit-1/*|usr/share/keyrings/*|usr/share/orbita/orbita.sources) echo orbita-base ;;
    etc/xdg/kitty/*|usr/lib/orbita/*|usr/share/applications/*|usr/local/share/*|usr/share/orbita/terminale/*) echo orbita-app ;;
    usr/share/orbita/kali.tsv|usr/share/mime/packages/*) echo orbita-app ;;
    usr/local/bin/orbita-*) echo orbita-shell ;;
    usr/local/bin/*) echo orbita-app ;;
    usr/share/icons/*|usr/share/fonts/*|usr/share/sounds/*|usr/share/backgrounds/*|usr/share/plymouth/*|usr/share/orbita/*) echo orbita-tema ;;
    etc/*) echo orbita-base ;;
    *) echo "" ;;
  esac
}
find . \( -type f -o -type l \) | sed 's|^\./||' | LC_ALL=C sort > "$T/elenco"
while IFS= read -r f; do
  p=$(di_chi "$f"); [ -n "$p" ] || { echo "Nessun pacchetto per: $f (aggiungi una regola in pacchetti/fai.sh)" >&2; exit 1; }
  case "$p" in *:*) p="${p%.so}"; a="${p#*:}"; printf '%s\n' "$f" >> "$T/orbita-shell.$a" ;; *) printf '%s\n' "$f" >> "$T/$p.file" ;; esac
done < "$T/elenco"

fatto() {   # nome, architettura, elenco dei file…
  local n="$1" a="$2" d="$T/d/$1-$2"; shift 2
  mkdir -p "$d/DEBIAN" "$d/usr/share/doc/$n"
  [ $# = 0 ] || cat "$@" | tar -C "$T/tutto" -cf - -T - | tar -C "$d" -xf -
  install -m644 "$QUI/copyright" "$d/usr/share/doc/$n/copyright"
  find "$d" -type d -exec chmod 755 {} +
  find "$d" -type f ! -path '*/DEBIAN/*' -perm /111 -exec chmod 755 {} +; find "$d" -type f ! -perm /111 -exec chmod 644 {} +
  for b in "$d/usr/local/bin" "$d/usr/local/sbin"; do [ ! -d "$b" ] || find "$b" -type f -exec chmod 755 {} +; done
  local altri; altri=$(echo "$TUTTI" | tr ' ' '\n' | grep -vx "$n" | paste -sd, | sed 's/,/, /g')
  { printf 'Package: %s\nVersion: %s\nArchitecture: %s\nMaintainer: Orbita OS <nexusstartup1-create@users.noreply.github.com>\n' "$n" "$V" "$a"
    printf 'Section: x11\nPriority: optional\nHomepage: https://github.com/nexusstartup1-create/orbita-os\n'
    printf 'Installed-Size: %s\n' "$(du -sk --exclude=DEBIAN "$d" | cut -f1)"
    # un file può passare da un pacchetto di Orbita all'altro senza litigi
    [ "$n" = orbita-desktop ] || printf 'Replaces: %s\n' "$altri"
    sed "s/@V@/$V/g" "$QUI/$n.control"; } > "$d/DEBIAN/control"
  [ ! -f "$QUI/$n.postinst" ] || install -m755 "$QUI/$n.postinst" "$d/DEBIAN/postinst"
  # le impostazioni di sicurezza che l'utente può aver cambiato: gli aggiornamenti non le toccano
  : > "$T/conf.$n.$a"; for f in etc/sysctl.d/99-orbita-hardening.conf etc/NetworkManager/conf.d/99-orbita-privacy.conf etc/apt/apt.conf.d/99orbita-retries; do [ ! -f "$d/$f" ] || echo "/$f" >> "$T/conf.$n.$a"; done
  [ ! -s "$T/conf.$n.$a" ] || install -m644 "$T/conf.$n.$a" "$d/DEBIAN/conffiles"
  ( cd "$d" && find . -type f ! -path './DEBIAN/*' -printf '%P\0' | LC_ALL=C sort -z | xargs -0r md5sum > DEBIAN/md5sums )
  dpkg-deb --root-owner-group -Zxz -z6 --build "$d" "$O/${n}_${V}_$a.deb" >/dev/null
}
for n in orbita-base orbita-tema orbita-app orbita-cometa; do fatto $n all "$T/$n.file" & done
for a in amd64 arm64; do fatto orbita-shell $a "$T/orbita-shell.file" "$T/orbita-shell.$a" & done
fatto orbita-desktop all
for j in $(jobs -p); do wait "$j"; done
ls -l "$O"/orbita-*_"$V"_*.deb | awk '{print $5, $NF}' | sed 's|/.*/||'
# controllo: ogni file del progetto deve essere arrivato in un pacchetto
for d in "$O"/orbita-*_"$V"_*.deb; do dpkg-deb --fsys-tarfile "$d" | tar -t | sed 's|^\./||' | grep -v '/$'; done | LC_ALL=C sort -u > "$T/arrivati"
( cd "$R" && find . \( -type f -o -type l \) ! -path '*/__pycache__/*' ! -name .DS_Store ! -name vetro.frag ! -path './etc/calamares/*' ! -path ./etc/plymouth/plymouthd.conf | sed 's|^\./||' | LC_ALL=C sort ) > "$T/attesi"
manca=$(LC_ALL=C comm -23 "$T/attesi" "$T/arrivati"); [ -z "$manca" ] || { echo "Rimasti fuori dai pacchetti:" >&2; echo "$manca" >&2; exit 1; }
