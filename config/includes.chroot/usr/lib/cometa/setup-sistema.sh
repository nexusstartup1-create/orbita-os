#!/bin/sh
# Cometa, il browser di Orbita:
#  - aggiunge alla lista dei tracker quella di Peter Lowe (pgl.yoyo.org), se c'è rete
#  - lo rende il browser predefinito di sistema
set -e
L=/usr/lib/cometa/blocklist-extra.txt
if curl -fsSL --max-time 60 "https://pgl.yoyo.org/adservers/serverlist.php?hostformat=nohtml&showintro=0&mimetype=plaintext" -o "$L.tmp" \
   && [ "$(grep -c '\.' "$L.tmp")" -gt 500 ]; then
  { echo "# Lista di Peter Lowe (pgl.yoyo.org), scaricata il $(date +%F)"; grep -E '^[a-z0-9.-]+\.[a-z]{2,}$' "$L.tmp"; } > "$L"
  echo "[orbita] Cometa: $(grep -vc '^#' "$L") domini aggiunti alla lista dei tracker"
else
  echo "[orbita] avviso: lista tracker extra non scaricata, Cometa usa solo quella interna"
fi
rm -f "$L.tmp"
# browser predefinito
if command -v update-alternatives >/dev/null 2>&1; then
  update-alternatives --install /usr/bin/x-www-browser x-www-browser /usr/local/bin/cometa 250 || true
  update-alternatives --set x-www-browser /usr/local/bin/cometa || true
fi
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -f /usr/share/icons/hicolor || true
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database /usr/share/applications || true
exit 0
