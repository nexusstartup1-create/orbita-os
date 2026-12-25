#!/bin/bash
# Prepara una versione per tutti e la carica su GitHub.
#   aggiornamento/pubblica.sh VERSIONE          prepara i file in aggiornamento/pubblico/ e si ferma lì
#   aggiornamento/pubblica.sh VERSIONE carica   li carica come versione nuova (serve gh, e il commit già su GitHub)
# Le ISO orbita-os-VERSIONE-amd64.iso (PC) e -arm64.iso (macchine virtuali) nella cartella del progetto si dividono in parti: GitHub non accetta file oltre i 2 GB.
set -euo pipefail
cd "$(dirname "$0")/.."
V="${1:?versione}"; O=aggiornamento/pubblico; ISO="orbita-os-$V-amd64.iso"
if [ "${2:-}" != carica ]; then
  rm -rf "$O"; PUBBLICO=1 aggiornamento/prepara.sh "$V"
  if [ -f "$ISO" ]; then
    echo "Divido le ISO…"
    for i in "$ISO" "orbita-os-$V-arm64.iso"; do [ -f "$i" ] || { echo "Manca $i: la salto."; continue; }; split -b 1900m "$i" "$O/$i.part-"; shasum -a 256 "$i" >> "$O/SHA256SUMS"; done
  else echo "Senza $ISO: la versione aggiorna chi ha già Orbita, ma non si può installare da zero."; fi
  # i Mac con M1 e M2 (mac/costruisci.sh): solo se il pacchetto è di questa versione
  if grep -q " orbita-$V-mac.zip$" uscita-mac/SHA256SUMS-mac 2>/dev/null; then
    ln uscita-mac/orbita-"$V"-mac.zip.part-* uscita-mac/{SHA256SUMS-mac,installer_data.json,installa-mac.sh} "$O/"; MAC=1
  else echo "Senza il pacchetto per i Mac M1 e M2 (mac/costruisci.sh)."; fi
  { echo "## What is new"; echo; head -"${RIGHE:-6}" aggiornamento/novita.en.txt | sed 's/^\([^:]*\):/- **\1:**/'; echo
    echo "**PC or Intel Mac?** Download every \`amd64.iso.part-…\` file (the \`arm64\` ones are for virtual machines on Apple silicon) and follow the [install guide](https://github.com/nexusstartup1-create/orbita-os/blob/HEAD/docs/INSTALL.md)."
    [ -z "${MAC:-}" ] || { echo; echo "**Mac with M1 or M2?** Experimental: download \`installa-mac.sh\` and follow [these steps](https://github.com/nexusstartup1-create/orbita-os/blob/HEAD/docs/INSTALL.md#on-a-mac-with-an-m1-or-m2-chip)."; }
    echo; echo "**Already on Orbita?** Open *Updates*, or run \`orbita-aggiorna installa\`."; } > "$O/note.md"
  ls -lh "$O"; echo; echo "Pronto. Per pubblicarla:  aggiornamento/pubblica.sh $V carica"; exit 0
fi
[ -f "$O/versione.json" ] && grep -q "\"versione\": \"$V\"" "$O/versione.json" || { echo "Prima preparala: aggiornamento/pubblica.sh $V"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "Ci sono modifiche non salvate in git: prima fai commit e push."; exit 1; }
git fetch -q origin; [ "$(git rev-parse HEAD)" = "$(git rev-parse '@{u}')" ] || { echo "Il commit di adesso non è ancora su GitHub: prima fai push."; exit 1; }
F=(); for f in "$O"/*; do [ "$(basename "$f")" = note.md ] || F+=("$f"); done
gh release create "v$V" "${F[@]}" --target "$(git rev-parse HEAD)" --title "Orbita $V" --notes-file "$O/note.md" --latest
