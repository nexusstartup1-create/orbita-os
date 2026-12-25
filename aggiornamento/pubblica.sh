#!/bin/bash
# Prepara una versione per tutti e la carica su GitHub.
#   aggiornamento/pubblica.sh VERSIONE          prepara i file in aggiornamento/pubblico/ e si ferma lì
#   aggiornamento/pubblica.sh VERSIONE carica   li carica come versione nuova (serve gh, e il commit già su GitHub)
# Se nella cartella del progetto c'è orbita-os-VERSIONE-amd64.iso la divide in parti: GitHub non accetta file oltre i 2 GB.
set -euo pipefail
cd "$(dirname "$0")/.."
V="${1:?versione}"; O=aggiornamento/pubblico; ISO="orbita-os-$V-amd64.iso"
if [ "${2:-}" != carica ]; then
  rm -rf "$O"; PUBBLICO=1 aggiornamento/prepara.sh "$V"
  if [ -f "$ISO" ]; then
    echo "Divido la ISO…"; split -b 1900m "$ISO" "$O/$ISO.part-"
    shasum -a 256 "$ISO" > "$O/SHA256SUMS"
  else echo "Senza $ISO: la versione aggiorna chi ha già Orbita, ma non si può installare da zero."; fi
  { echo "## What is new"; echo; head -"${RIGHE:-6}" aggiornamento/novita.en.txt | sed 's/^\([^:]*\):/- **\1:**/'; echo
    echo "**New here?** Download every \`.part-…\` file and follow the [install guide](https://github.com/nexusstartup1-create/orbita-os/blob/HEAD/docs/INSTALL.md)."
    echo; echo "**Already on Orbita?** Open *Updates*, or run \`orbita-aggiorna installa\`."; } > "$O/note.md"
  ls -lh "$O"; echo; echo "Pronto. Per pubblicarla:  aggiornamento/pubblica.sh $V carica"; exit 0
fi
[ -f "$O/versione.json" ] && grep -q "\"versione\": \"$V\"" "$O/versione.json" || { echo "Prima preparala: aggiornamento/pubblica.sh $V"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "Ci sono modifiche non salvate in git: prima fai commit e push."; exit 1; }
git fetch -q origin; [ "$(git rev-parse HEAD)" = "$(git rev-parse '@{u}')" ] || { echo "Il commit di adesso non è ancora su GitHub: prima fai push."; exit 1; }
F=(); for f in "$O"/*; do [ "$(basename "$f")" = note.md ] || F+=("$f"); done
gh release create "v$V" "${F[@]}" --target "$(git rev-parse HEAD)" --title "Orbita $V" --notes-file "$O/note.md" --latest
