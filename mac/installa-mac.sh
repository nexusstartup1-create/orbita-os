#!/bin/bash
# Orbita OS sui Mac con chip M1 e M2, accanto a macOS / next to macOS.
# Scarica Orbita, controlla che sia integra e apre l'installatore di Asahi Linux, che chiede quanto spazio usare.
# Prima di quella domanda sul disco non cambia niente.
set -euo pipefail
V="@VERSIONE@"
SRV="${SRV:-https://github.com/nexusstartup1-create/orbita-os/releases/download/v$V}"
main() {
case "${LANG:-}${LC_ALL:-}$(defaults read -g AppleLocale 2>/dev/null || true)" in *it_*) it=1 ;; *) it= ;; esac
di() { if [ -n "$it" ]; then echo "$1"; else echo "$2"; fi; }
stop() { echo; di "$1" "$2" >&2; exit 1; }
[ "$(uname -s)" = Darwin ] || stop "Si lancia dal Terminale di macOS." "Run this from the macOS Terminal."
CHIP=$(sysctl -n machdep.cpu.brand_string)
case "$CHIP" in
  "Apple M1"*|"Apple M2"*) ;;
  Apple*) stop "Orbita per ora funziona sui Mac con M1 e M2. Questo ha un $CHIP." "Orbita runs on M1 and M2 Macs for now. This one has an $CHIP." ;;
  *) stop "Questo Mac ha un chip Intel: usa la ISO normale." "This is an Intel Mac: use the regular ISO." ;;
esac
[ "$(id -u)" != 0 ] || stop "Lancialo senza sudo: la password la chiede dopo." "Run it without sudo: it asks for your password later."
D="$HOME/Library/Caches/orbita-mac"; mkdir -p "$D/os"; cd "$D"; Z="orbita-$V-mac.zip"
LIBERI=$(df -g "$HOME" | awk 'NR==2{print $4}')
[ "$LIBERI" -ge 65 ] || stop "Servono almeno 65 GB liberi, ne hai $LIBERI." "You need at least 65 GB free, you have $LIBERI."
echo; di "Orbita OS $V su $CHIP" "Orbita OS $V on $CHIP"
di "Hai un backup? L'installatore restringe macOS per fare posto. Non lo cancella, ma un backup serve sempre." \
   "Do you have a backup? The installer shrinks macOS to make room. It doesn't erase it, but always have a backup."
if [ -n "$it" ]; then printf "Scrivi si per continuare: "; else printf "Type yes to continue: "; fi
read -r r </dev/tty; case "$r" in si|sì|Si|Sì|SI|s|yes|y|Yes) ;; *) exit 0 ;; esac

curl -fsSL "$SRV/SHA256SUMS-mac" -o SHA256SUMS-mac; curl -fsSL "$SRV/installer_data.json" -o installer_data.json
grep ' installer_data.json$' SHA256SUMS-mac | shasum -a 256 -c - >/dev/null || stop "Un file è arrivato rovinato, riprova." "A file arrived damaged, try again."
ok() { [ -f "os/$Z" ] && ( cd os && grep " $Z\$" ../SHA256SUMS-mac | shasum -a 256 -c - >/dev/null 2>&1 ); }
if ! ok; then
  di "Scarico Orbita (circa 3 GB)…" "Downloading Orbita (about 3 GB)…"
  : > "os/$Z.nuovo"
  for p in aa ab ac ad; do
    c=$(curl -sIL -o /dev/null -w '%{http_code}' "$SRV/$Z.part-$p"); if [ "$c" = 404 ] && [ "$p" != aa ]; then break; fi
    # riprende da dove era rimasto; se quel pezzo c'era già tutto, il server risponde con un errore e lo si riscarica
    curl -fL -C - --retry 5 --progress-bar "$SRV/$Z.part-$p" -o "$Z.part-$p" || curl -fL --retry 5 --progress-bar "$SRV/$Z.part-$p" -o "$Z.part-$p"
    cat "$Z.part-$p" >> "os/$Z.nuovo"
  done
  mv "os/$Z.nuovo" "os/$Z"; rm -f "$Z".part-*
  ok || { rm -f "os/$Z"; stop "Il download è arrivato rovinato, riprova." "The download arrived damaged, try again."; }
fi

# l'installatore di Asahi Linux, dal loro sito
I=https://cdn.asahilinux.org/installer; A=$(curl -fsSL "$I/latest"); case "$A" in v[0-9]*) ;; *) stop "Il sito di Asahi non risponde, riprova più tardi." "Asahi's site isn't answering, try again later." ;; esac
rm -rf installatore; mkdir installatore; cd installatore
curl -fL --progress-bar "$I/installer-$A.tar.gz" -o i.tgz; tar xf i.tgz; cp ../installer_data.json .
echo; di "Ora si apre l'installatore di Asahi (in inglese). Scegli «Resize» per fare posto, poi «Install an OS» e Orbita OS." \
         "The Asahi installer opens now. Pick \"Resize\" to make room, then \"Install an OS\" and Orbita OS."
di "Alla fine leggi bene le istruzioni: il Mac va spento e riacceso tenendo premuto il tasto di accensione." \
   "Read the last screen carefully: shut the Mac down, then turn it on holding the power button."
export REPO_BASE="$D" INSTALLER_BASE="$I" INSTALLER_DATA="$D/installer_data.json" DISTRO="Orbita OS" LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
exec caffeinate -dis sudo -E ./install.sh </dev/tty
}
main "$@"
