#!/bin/bash
# Prepara il pacchetto di aggiornamento da includes.chroot, lo firma e lo mette in aggiornamento/pronto/.
#   aggiornamento/prepara.sh VERSIONE             per la rete di casa, servito da servi.py (le novità si leggono da novita.txt)
#   PUBBLICO=1 aggiornamento/prepara.sh VERSIONE  per tutti, da caricare su GitHub (lo fa pubblica.sh)
# La chiave privata sta FUORI dal progetto, in ~/.config/orbita-firma/chiave.pem: chi ce l'ha può firmare aggiornamenti.
set -euo pipefail
cd "$(dirname "$0")/.."
# l'indirizzo di questo Mac cambia quando il router vuole: prima il nome, che resta, poi l'indirizzo di adesso
if [ -z "${PUBBLICO:-}" ]; then IP="$(ipconfig getifaddr en0 || ipconfig getifaddr en1)"; fi
V="${1:?versione}"; R=config/includes.chroot; O="${OUT:-aggiornamento/${PUBBLICO:+pubblico}}"; [ "$O" != aggiornamento/ ] || O=aggiornamento/pronto; KEY="$HOME/.config/orbita-firma/chiave.pem"
if [ ! -f "$KEY" ]; then
  mkdir -p "$(dirname "$KEY")"; chmod 700 "$(dirname "$KEY")"
  (umask 077; openssl ecparam -name prime256v1 -genkey -noout -out "$KEY")
  echo "Creata la chiave per firmare gli aggiornamenti: $KEY (fanne una copia al sicuro)"
fi
openssl ec -in "$KEY" -pubout -out $R/etc/orbita/aggiornamenti.pub 2>/dev/null
echo "$V" > $R/etc/orbita/versione
S=$(mktemp -d); trap 'rm -rf "$S"' EXIT; mkdir -p "$O"; O="$(cd "$O" && pwd)"
pacchetti/archivio.sh chiave
if [ -z "${PUBBLICO:-}" ]; then            # quello di casa sa anche l'indirizzo di questo Mac
  mkdir -p "$S/etc/orbita"
  { cat $R/etc/orbita/aggiornamenti.conf; printf '%s\n' ${SERVER:-"http://$(scutil --get LocalHostName).local:8765" "http://$IP:8765"}; } > "$S/etc/orbita/aggiornamenti.conf"
fi
find "$O" -maxdepth 1 \( -name 'orbita-*.deb' -o -name 'orbita.tar.gz*' \) -delete
pacchetti/contenitore.sh -v "$O":/uscita -v "$S":/altri:ro -- /orbita/pacchetti/fai.sh /uscita /altri
( cd "$O" && shasum -a 256 orbita-*.deb > pacchetti.txt )
CASA="https://github.com/nexusstartup1-create/orbita-os/releases/latest/download"; [ -n "${PUBBLICO:-}" ] || CASA="http://$IP:8765"
sed "s|^SRV=.*|SRV=\"\${SRV:-$CASA}\"|" aggiornamento/installa.sh > "$O/installa.sh"; chmod 755 "$O/installa.sh"
python3 - "$V" "$O" <<'PY'
import glob, hashlib, json, os, sys, datetime
v, o = sys.argv[1:]
righe = lambda n: [l.strip() for l in open(f"aggiornamento/{n}.txt", encoding="utf-8") if l.strip()]
h = lambda n: hashlib.sha256(open(f"{o}/{n}", "rb").read()).hexdigest()
json.dump({"versione": v, "data": datetime.date.today().isoformat(), "novita": righe("novita"), "novita_en": righe("novita.en"),
           "file": {n: h(n) for n in ["installa.sh", "pacchetti.txt", *sorted(os.path.basename(p) for p in glob.glob(f"{o}/orbita-*.deb"))]}}, open(f"{o}/versione.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
PY
openssl dgst -sha256 -sign "$KEY" -out "$O/versione.json.firma" "$O/versione.json"
openssl dgst -sha256 -verify $R/etc/orbita/aggiornamenti.pub -signature "$O/versione.json.firma" "$O/versione.json"
ls -lh "$O"
