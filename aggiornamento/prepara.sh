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
S=$(mktemp -d); trap 'rm -rf "$S"' EXIT; mkdir -p "$O"
rsync -a --exclude __pycache__ --exclude .DS_Store --exclude vetro.frag $R/usr $R/etc "$S/"
# fuori dal pacchetto: Ross (tolto), le impostazioni di sicurezza scelte all'installazione, i file di benvenuto
( cd "$S" && rm -rf etc/mycroft etc/orbita/ross.json etc/systemd/user/{ovos*,ross*} usr/lib/orbita/ross usr/local/bin/orbita-{mani,assistente} \
  etc/skel/.config/ovos_persona etc/skel/Scrivania etc/skel/.zshrc etc/calamares etc/apt etc/NetworkManager etc/sysctl.d/99-orbita-hardening.conf )
[ -n "${PUBBLICO:-}" ] || { cat $R/etc/orbita/aggiornamenti.conf; printf '%s\n' ${SERVER:-"http://$(scutil --get LocalHostName).local:8765" "http://$IP:8765"}; } > "$S/etc/orbita/aggiornamenti.conf"
( cd "$S" && find . \( -type f -o -type l \) | sed 's|^\./||' | LC_ALL=C sort > "$S.elenco" )
COPYFILE_DISABLE=1 tar --no-xattrs --uid 0 --gid 0 -czf "$O/orbita.tar.gz" -C "$S" -T "$S.elenco"; rm -f "$S.elenco"
sha() { shasum -a 256 "$1" | cut -d' ' -f1; }
sha "$O/orbita.tar.gz" > "$O/orbita.tar.gz.sha256"
CASA="https://github.com/nexusstartup1-create/orbita-os/releases/latest/download"; [ -n "${PUBBLICO:-}" ] || CASA="http://$IP:8765"
sed "s|^SRV=.*|SRV=\"\${SRV:-$CASA}\"|" aggiornamento/installa.sh > "$O/installa.sh"; chmod 755 "$O/installa.sh"
python3 - "$V" "$O" <<'PY'
import hashlib, json, sys, datetime
v, o = sys.argv[1:]
righe = lambda n: [l.strip() for l in open(f"aggiornamento/{n}.txt", encoding="utf-8") if l.strip()]
h = lambda n: hashlib.sha256(open(f"{o}/{n}", "rb").read()).hexdigest()
json.dump({"versione": v, "data": datetime.date.today().isoformat(), "novita": righe("novita"), "novita_en": righe("novita.en"),
           "file": {n: h(n) for n in ("installa.sh", "orbita.tar.gz", "orbita.tar.gz.sha256")}}, open(f"{o}/versione.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
PY
openssl dgst -sha256 -sign "$KEY" -out "$O/versione.json.firma" "$O/versione.json"
openssl dgst -sha256 -verify $R/etc/orbita/aggiornamenti.pub -signature "$O/versione.json.firma" "$O/versione.json"
ls -lh "$O"
