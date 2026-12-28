#!/bin/bash
# Lo scambio di un punto di ripristino, con la corrente che manca a ogni singolo passo.
#   docker run --rm -v "$PWD":/w:ro orbita-ufficio-magro bash /w/prove/prova-punto.sh
S=/w/config/includes.chroot/etc/initramfs-tools/scripts/local-bottom/orbita-punto; T=$(mktemp -d); mkdir $T/bin; N=1700000000; male=0
# programmi finti: contano, e al passo K "staccano la corrente" (prima di fare quel passo)
for c in mv ln rm cp mkdir; do printf '#!/bin/sh\nk=$(cat %s/conto); k=$((k+1)); echo $k > %s/conto; [ $k -lt $(cat %s/taglio) ] || { kill -9 $PPID; exit 1; }\nexec /bin/%s "$@"\n' $T $T $T $c > $T/bin/$c; done
printf '#!/bin/sh\n' > $T/bin/mount; cp $T/bin/mount $T/bin/sync; chmod +x $T/bin/*
sed "s#/proc/cmdline#$T/cmdline#" $S > $T/script
monta() {   # adesso = "nuovo" e rotto, il punto = "vecchio"
  rm -rf "${T:?}/r"; R=$T/r; P=$R/var/lib/orbita/punti/$N; mkdir -p $R/{usr/lib,opt,etc/NetworkManager/system-connections,var/lib/dpkg,boot/grub} $P/albero/{usr/lib,opt,etc/NetworkManager/system-connections,var/lib/dpkg} $P/{boot,avvio}
  for d in usr/lib opt etc var/lib/dpkg; do echo nuovo > $R/$d/f; echo vecchio > $P/albero/$d/f; done
  echo pw-nuova > $R/etc/shadow; echo pw-vecchia > $P/albero/etc/shadow; echo casa > $R/etc/NetworkManager/system-connections/casa
  echo cfg > $R/boot/grub/grub.cfg; echo k2 > $R/boot/vmlinuz-2; echo i2 > $R/boot/initrd.img-2; echo k1 > $R/boot/vmlinuz-1; ln $R/boot/vmlinuz-1 $P/boot/; echo i1 > $P/boot/initrd.img-1
  printf 'usr\nopt\netc\nvar/lib/dpkg\n' > $P/cartelle; : > $P/pronto; }
giusto() { local d
  for d in usr/lib opt etc var/lib/dpkg; do [ "$(cat $R/$d/f)" = vecchio ] && [ "$(cat $P/albero/$d/f)" = nuovo ] || return 1; done
  [ "$(cat $R/etc/shadow)" = pw-nuova ] && [ -f $R/etc/NetworkManager/system-connections/casa ] && [ -f $R/boot/grub/grub.cfg ] || return 2
  [ "$(cd $R/boot; echo vm* in*)" = "vmlinuz-1 initrd.img-1" ] && [ "$(cd $P/boot; echo vm* in*)" = "vmlinuz-1 vmlinuz-2 initrd.img-2" ] || return 3
  [ ! -e $R/var/lib/orbita/punti/in-corso ] && [ "$(cat $R/var/lib/orbita/punti/appena-fatto)" = $N ] && ! find $R -name '*.via' | grep -q . || return 4; }
va() { echo 0 > $T/conto; echo $1 > $T/taglio; echo "ro $2" > $T/cmdline; rootmnt=$T/r PATH=$T/bin:$PATH sh $T/script >/dev/null 2>&1; }
{ monta; va 9999 "orbita.punto=$N"; giusto; r=$?; tot=$(cat $T/conto); echo "senza interruzioni: $r ($tot passi)"; [ $r = 0 ] || male=1
for k in $(seq $tot); do for poi in "orbita.punto=$N" ""; do
  monta; va $k "orbita.punto=$N"
  # riaccensione: dal punto (come fa il menu) o normale. Se si era fermato prima di cominciare, quella normale non deve fare niente
  if [ -z "$poi" ] && [ ! -e $R/var/lib/orbita/punti/in-corso ] && [ ! -e $R/var/lib/orbita/punti/appena-fatto ]; then va 9999 ""; [ "$(cat $R/usr/lib/f)" = nuovo ] || { echo "MALE: passo $k, è partito da solo"; male=1; }; continue; fi
  [ -e $R/var/lib/orbita/punti/appena-fatto ] && [ ! -e $R/var/lib/orbita/punti/in-corso ] && { giusto || { echo "MALE: passo $k finito male"; male=1; }; continue; }
  va 9999 "$poi"; giusto; r=$?; [ $r = 0 ] || { echo "MALE: interrotto al passo $k, riacceso con «$poi»: $r"; male=1; }
done; done
monta; va 9999 "orbita.punto=$N"; rm $R/var/lib/orbita/punti/appena-fatto; va 9999 "orbita.punto=$N"; [ "$(cat $R/usr/lib/f)$(cat $R/boot/vmlinuz-2)" = nuovok2 ] && echo "e si può cambiare idea" || { echo "MALE: non torna avanti"; male=1; }
monta; va 9999 ""; [ "$(cat $R/usr/lib/f)" = nuovo ] || { echo "MALE: tocca il sistema senza che nessuno lo chieda"; male=1; }; }  2>/dev/null
[ $male = 0 ] && echo "RISULTATO punto tutto bene" || { echo "RISULTATO punto da sistemare"; exit 1; }
