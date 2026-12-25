#!/bin/bash
# Parte di mac/costruisci.sh che gira nel contenitore Debian.
set -euo pipefail
passo() { printf '\n[orbita-mac] %s\n' "$*"; }
export DEBIAN_FRONTEND=noninteractive LC_ALL=C
printf 'Acquire::Retries "5";\nAcquire::http::Pipeline-Depth "0";\nAcquire::http::No-Cache "true";\n' > /etc/apt/apt.conf.d/99orbita
for i in 1 2 3 4; do apt-get update -q && apt-get install -y -q ca-certificates squashfs-tools dosfstools e2fsprogs fdisk rsync zip python3 >/dev/null && break; apt-get clean; sleep 3; done
R=/b/radice; ISO=/orbita/orbita-os-$V-arm64.iso; I=/orbita/config/includes.chroot

smonta() { for d in run sys proc dev/pts dev; do umount -l "$R/$d" 2>/dev/null || true; done; }
fine() { smonta; umount -l /b/m/boot/efi /b/m/boot /b/m 2>/dev/null || true; for l in ${LOOP:-}; do losetup -d "$l" 2>/dev/null || true; done; }
trap fine EXIT

passo "1/6 Apro la ISO"
smonta; rm -rf /b/radice /b/esp /b/m /b/*.img /b/*.zip; mkdir -p /b/iso /b/m
mount -o loop,ro "$ISO" /b/iso; unsquashfs -q -n -d "$R" /b/iso/live/filesystem.squashfs; umount /b/iso
# i file di Orbita com'è adesso nel progetto, anche se la ISO è di prima
rsync -rlptK --chown=root:root --exclude /etc/calamares --exclude __pycache__ --exclude .DS_Store "$I/" "$R/"
find "$R/usr/local/bin" "$R/usr/local/sbin" -type f -exec chmod 755 {} +

passo "2/6 Kernel, avvio e driver per i chip Apple"
install -Dm644 /orbita/mac/bananas.gpg "$R/etc/apt/keyrings/bananas-archive-keyring.gpg"
install -m644 /orbita/mac/apple.sources "$R/etc/apt/sources.list.d/orbita-apple.sources"
install -m644 /orbita/mac/apple.pref "$R/etc/apt/preferences.d/orbita-apple.pref"
install -m644 /orbita/mac/debian.sources "$R/etc/apt/sources.list.d/debian.sources"
rm -f "$R"/etc/apt/sources.list.d/*.list "$R/etc/apt/sources.list"; : > "$R/etc/apt/sources.list"
cp -L /etc/resolv.conf "$R/etc/resolv.conf.build"; rm -f "$R/etc/resolv.conf"; mv "$R/etc/resolv.conf.build" "$R/etc/resolv.conf"
for d in dev proc sys run; do mount --rbind "/$d" "$R/$d"; mount --make-rslave "$R/$d"; done
printf '#!/bin/sh\nexit 101\n' > "$R/usr/sbin/policy-rc.d"; chmod 755 "$R/usr/sbin/policy-rc.d"
install -m755 /orbita/mac/chroot.sh "$R/root/chroot.sh"
chroot "$R" /root/chroot.sh
rm -f "$R/usr/sbin/policy-rc.d" "$R/root/chroot.sh"

passo "3/6 m1n1 e U-Boot"
mkdir -p /b/esp/m1n1
N=$(ls "$R"/usr/lib/linux-image-*asahi*/apple/{t8103,t8112,t600?,t602?}-*.dtb | wc -l); echo "$N modelli di Mac con M1 e M2"; [ "$N" -ge 20 ]
# la stessa ricetta degli aggiornamenti del kernel
chroot "$R" update-m1n1 /root/boot.bin; mv "$R/root/boot.bin" /b/esp/m1n1/boot.bin; [ "$(stat -c%s /b/esp/m1n1/boot.bin)" -gt 6000000 ]

passo "4/6 Partizioni"
smonta
MB=$((1024*1024)); USATI=$(du -sm --exclude=./boot "$R" | cut -f1); RM=$(( (USATI*112/100 + 700 + 15)/16*16 )); echo "sistema: $USATI MB, radice: $RM MB"
# un disco intero, com'è sul Mac: GRUB non riconosce le partizioni sciolte
D=/b/disco.img; rm -f $D; truncate -s $(((1+500+1024+RM+1)*MB)) $D
printf 'label: gpt\nstart=1MiB, size=500MiB, type=U\nsize=1024MiB, type=L\nsize=%dMiB, type=L\n' "$RM" | sfdisk -q $D
LD=$(losetup -fP --show $D); LOOP=$LD; for n in 1 2 3; do F=/sys/block/${LD#/dev/}/${LD#/dev/}p$n/dev; for t in $(seq 20); do [ -e "$F" ] && break; sleep 0.2; done; [ -b "${LD}p$n" ] || mknod "${LD}p$n" b $(tr : ' ' < "$F"); done
LE=${LD}p1; LB=${LD}p2; LR=${LD}p3
mkfs.vfat -F32 -n ORBITA_EFI $LE >/dev/null; mkfs.ext4 -qF -L orbita-boot $LB; mkfs.ext4 -qF -L orbita $LR
UE=$(blkid -s UUID -o value "$LE"); UB=$(blkid -s UUID -o value "$LB"); UR=$(blkid -s UUID -o value "$LR")
M=/b/m; mount "$LR" $M; mkdir -p $M/boot; mount "$LB" $M/boot; mkdir -p $M/boot/efi; mount "$LE" $M/boot/efi
rsync -aHAX --exclude "/boot/*" "$R/" $M/; rsync -aAX "$R/boot/" $M/boot/   # due dischi: i collegamenti rigidi non passano
cat > $M/etc/fstab <<F
UUID=$UR / ext4 defaults,x-systemd.growfs 0 1
UUID=$UB /boot ext4 defaults 0 2
UUID=$UE /boot/efi vfat umask=0077 0 1
F
for d in dev proc sys; do mount --rbind /$d $M/$d; mount --make-rslave $M/$d; done
# grub-mkconfig vuole i collegamenti di udev, che qui non c'è
mkdir -p /dev/disk/by-uuid; ln -sf "$LR" "/dev/disk/by-uuid/$UR"; ln -sf "$LB" "/dev/disk/by-uuid/$UB"
chroot $M grub-install --target=arm64-efi --efi-directory=/boot/efi --removable --no-nvram --no-uefi-secure-boot
chroot $M update-grub
rm -f "/dev/disk/by-uuid/$UR" "/dev/disk/by-uuid/$UB"; sed -i "s/ --hint[^ ]*//g; s/set root=.hd[0-9].*//" $M/boot/grub/grub.cfg
grep -q "root=UUID=$UR" $M/boot/grub/grub.cfg; ! grep -q "root=/dev/loop" $M/boot/grub/grub.cfg
for d in sys proc dev; do umount -l $M/$d; done
mkdir -p /b/esp; cp -r $M/boot/efi/. /b/esp/; [ -f /b/esp/EFI/BOOT/BOOTAA64.EFI ]
rm -f $M/etc/resolv.conf; ln -s ../run/NetworkManager/resolv.conf $M/etc/resolv.conf
: > $M/etc/machine-id; rm -f $M/var/lib/dbus/machine-id $M/etc/ssh/ssh_host_*
sync; umount $M/boot/efi $M/boot $M
e2fsck -fp $LB || [ $? -le 1 ]; e2fsck -fp $LR || [ $? -le 1 ]; sync
for l in $LOOP; do losetup -d "$l"; done; LOOP=
dd if=$D of=/b/esp.img bs=1M skip=1 count=500 conv=sparse status=none; dd if=$D of=/b/boot.img bs=1M skip=501 count=1024 conv=sparse status=none
dd if=$D of=/b/root.img bs=1M skip=1525 count=$RM conv=sparse status=none; truncate -s $((RM*MB)) /b/root.img; truncate -s $((1024*MB)) /b/boot.img; truncate -s $((500*MB)) /b/esp.img

passo "5/6 Pacchetto"
cd /b; cp /orbita/mac/orbita.icns .; Z=orbita-$V-mac.zip
zip -q -6 -r "$Z" orbita.icns esp boot.img root.img
python3 -I /orbita/mac/dati.py "$V" "$Z" "$UE" /b > /uscita/installer_data.json

passo "6/6 Parti e impronte"
rm -f /uscita/orbita-*-mac.zip.part-* /uscita/SHA256SUMS-mac
sha256sum "$Z" > /uscita/SHA256SUMS-mac
split -b 1900M "$Z" "/uscita/$Z.part-"
sed "s/@VERSIONE@/$V/" /orbita/mac/installa-mac.sh > /uscita/installa-mac.sh
( cd /uscita; sha256sum installer_data.json >> SHA256SUMS-mac; chmod 644 ./*; cat SHA256SUMS-mac )
