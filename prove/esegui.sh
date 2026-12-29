#!/bin/bash
# Lancia le prove dei clic sulla shell di Orbita, senza toccare il computer vero.  Uso: prove/esegui.sh [variabili]
cd "$(dirname "$0")/.." || exit 1
R=$PWD/config/includes.chroot
I="${IMMAGINE:-orbita-prove}"; docker image inspect "$I" >/dev/null 2>&1 || docker build -t "$I" prove || exit 1
U="${USCITA:-prove/uscita}"; mkdir -p "$U"; find "$U" -name '*.png' -delete
A=(); for v in "$@"; do A+=(-e "$v"); done
docker run --rm "${A[@]}" -v "$PWD/prove:/prove:ro" -v "$PWD/$U:/uscita" -v "$R/etc/skel:/skel:ro" -v "$R/usr/local/bin:/bin-orbita:ro" \
  -v "$R/usr/share/backgrounds/orbita:/usr/share/backgrounds/orbita:ro" -v "$R/usr/share/fonts/truetype/orbita-bundled:/usr/share/fonts/truetype/orbita-bundled:ro" \
  -v "$R/usr/share/icons/hicolor/scalable/apps:/usr/share/icons/hicolor/scalable/apps:ro" \
  -v "$R/usr/share/orbita/lingue:/usr/share/orbita/lingue:ro" -v "$R/usr/lib/orbita:/usr/lib/orbita:ro" \
  -v "$R/usr/share/orbita/al-posto-di.json:/usr/share/orbita/al-posto-di.json:ro" -v "$R/usr/share/orbita/camion:/usr/share/orbita/camion:ro" \
  ${VOCE:+-v "$VOCE:/voce" -v "$R/usr/share/applications:/desktop:ro"} \
  ${AGENTE:+-e ORBITA_ASTRO_DIARIO=/uscita/diario.txt -e QTWEBENGINE_DISABLE_SANDBOX=1 -e "QTWEBENGINE_CHROMIUM_FLAGS=--no-sandbox --disable-gpu" -v "$R/usr/lib/cometa:/usr/lib/cometa:ro" -v "$R/usr/share/applications:/desktop:ro" -v "$AGENTE:/agente"} \
  "$I" dbus-run-session -- bash /prove/prova-clic.sh 2>&1 | grep -v 'unknown child'
exit "${PIPESTATUS[0]}"
