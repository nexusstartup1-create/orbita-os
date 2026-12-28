#!/bin/bash
# Dentro la macchina di prova (live): divide il disco VIRTUALE da 64 GB come fa Windows 11, con file di prova. Niente Windows vero.
set -e
[ "$(systemd-detect-virt)" != none ] || exit 1; D=/dev/vda; [ "$(lsblk -dno SIZE $D | tr -d ' ')" = 64G ]
sfdisk -q $D <<'P'
label: gpt
size=100M, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B, name="EFI system partition"
size=16M, type=E3C9E316-0B5C-4DB8-817D-F92DF00215AE, name="Microsoft reserved partition"
size=62G, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, name="Basic data partition"
size=700M, type=DE94BBA4-06D1-4D40-A16A-BFD50179D6AC
P
udevadm settle; mkfs.vfat -F32 -n SYSTEM ${D}1 >/dev/null; mkntfs -q -Q -L Windows ${D}3; mkntfs -q -Q -L Ripristino ${D}4
mkdir -p /tmp/e /tmp/c; mount ${D}1 /tmp/e; mkdir -p /tmp/e/EFI/Microsoft/Boot /tmp/e/EFI/Boot
E=$(find /run/live/medium/EFI -iname 'boot*.efi' | head -1); cp "$E" /tmp/e/EFI/Microsoft/Boot/bootmgfw.efi; cp "$E" /tmp/e/EFI/Boot/bootaa64.efi; echo finto > /tmp/e/EFI/Microsoft/Boot/BCD
ntfs-3g ${D}3 /tmp/c; mkdir -p /tmp/c/Windows/System32 /tmp/c/Users/prova/Documents; echo x > /tmp/c/Windows/System32/winload.efi; head -c 200000000 /dev/urandom > /tmp/c/Users/prova/Documents/tesi.bin
(cd /tmp/c/Users/prova/Documents; sha256sum tesi.bin > impronta.txt); umount /tmp/c /tmp/e; sync; lsblk -o NAME,SIZE,FSTYPE,LABEL $D
