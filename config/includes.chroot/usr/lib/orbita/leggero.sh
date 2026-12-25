#!/bin/sh
# Servizi che si avviano solo quando servono. Si fa una volta sola: se poi li riaccendi, restano accesi.
[ -e /var/lib/orbita/leggero ] && exit 0
on() { systemctl is-enabled "$1" >/dev/null 2>&1; }
done=1
# Docker: parte al primo comando «docker» (ci pensa docker.socket). Se un contenitore deve ripartire da solo, resta com'è.
if on docker.service && on docker.socket; then
  if [ "$1" = nuovo ]; then systemctl disable docker.service containerd.service >/dev/null 2>&1
  elif ids=$(timeout 25 docker ps -aq 2>/dev/null); then
    # shellcheck disable=SC2086
    if [ -z "$ids" ] || ! timeout 25 docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' $ids 2>/dev/null | grep -qvx -e no -e ''; then
      systemctl disable docker.service containerd.service >/dev/null 2>&1
      [ -n "$(timeout 25 docker ps -q 2>/dev/null)" ] || systemctl stop docker.service containerd.service >/dev/null 2>&1
      systemctl start docker.socket >/dev/null 2>&1
      echo "Docker ora parte al primo comando docker, non all'accensione."
    else echo "Docker resta acceso: hai contenitori che ripartono da soli."; fi
  else done=0; fi                                   # Docker non risponde: ci si riprova al prossimo aggiornamento
fi
# Bluetooth: l'aiutante di blueman si sveglia da solo quando si apre la finestra (D-Bus)
if on blueman-mechanism.service; then systemctl disable blueman-mechanism.service >/dev/null 2>&1; [ "$1" = nuovo ] || systemctl stop blueman-mechanism.service >/dev/null 2>&1; fi
[ "$done" = 1 ] && mkdir -p /var/lib/orbita && : > /var/lib/orbita/leggero
exit 0
