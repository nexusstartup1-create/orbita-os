#!/bin/bash
# Dentro la macchina di prova (live): installa Orbita sul disco VIRTUALE /dev/vda, per provare riavvii e aggiornamenti.
set -ex
[ "$(systemd-detect-virt)" != none ] || exit 1
D=/dev/vda; [ "$(lsblk -dno SIZE $D | tr -d ' ')" = 24G ]
apt-get update -q; apt-get install -y -q gdisk dosfstools rsync
sgdisk -Z $D; sgdisk -n1:0:+300M -t1:ef00 -n2:0:0 -t2:8300 $D; udevadm settle
mkfs.vfat -F32 ${D}1; mkfs.ext4 -qF ${D}2
M=/mnt/orbita; mkdir -p $M /mnt/sq; mount ${D}2 $M; mount -o loop,ro /run/live/medium/live/filesystem.squashfs /mnt/sq
rsync -aHAX /mnt/sq/ $M/; mkdir -p $M/boot/efi; mount ${D}1 $M/boot/efi
printf 'UUID=%s / ext4 defaults 0 1\nUUID=%s /boot/efi vfat umask=0077 0 1\n' $(blkid -s UUID -o value ${D}2) $(blkid -s UUID -o value ${D}1) > $M/etc/fstab
for d in dev proc sys run; do mount --rbind /$d $M/$d; done
cp -L /etc/resolv.conf $M/etc/resolv.conf 2>/dev/null || true
cat > $M/tmp/dentro.sh <<'IN'
set -ex
export DEBIAN_FRONTEND=noninteractive PATH=/usr/sbin:/usr/bin:/sbin:/bin
echo orbita > /etc/hostname
useradd -m -u 1000 -s /bin/zsh -G sudo,audio,video,netdev,plugdev,docker prova
echo prova:prova-orbita | chpasswd
apt-get purge -y -q live-boot live-boot-initramfs-tools live-config live-config-systemd || true
apt-get update -q; apt-get install -y -q grub-efi-arm64
sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="quiet"/;s/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=1/' /etc/default/grub
update-initramfs -u -k all
grub-install --target=arm64-efi --efi-directory=/boot/efi --removable --no-nvram; update-grub
# solo prova: il ponte con il Mac parte da solo come root
printf '[Unit]\nAfter=network-online.target\n[Service]\nExecStart=/bin/bash -c "until curl -sf http://10.0.2.2:8799/giro -o /run/giro; do sleep 1; done; exec bash /run/giro"\nRestart=always\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/ponte.service
systemctl enable ponte
IN
chroot $M bash /tmp/dentro.sh; sync
echo INSTALLATO
