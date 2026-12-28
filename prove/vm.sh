#!/bin/bash
# FW=file.fd: un altro firmware (quello con le chiavi Microsoft per Secure Boot è nel pacchetto qemu-efi-aarch64 di Debian).
# Accende la ISO arm64 di Orbita in una macchina virtuale senza finestra.  Uso: prove/vm.sh CARTELLA [altre opzioni di qemu]
V=$1; shift; cd "$(dirname "$0")/.."
exec qemu-system-aarch64 -M virt,highmem=on -accel hvf -cpu host -smp 4 -m 4096 \
  -drive if=pflash,format=raw,readonly=on,file=${FW:-/opt/homebrew/share/qemu/edk2-aarch64-code.fd} -drive if=pflash,format=raw,file=$V/vars.fd \
  -device virtio-gpu-pci,xres=1440,yres=900 -device qemu-xhci -device usb-kbd -device usb-tablet \
  -drive if=virtio,file=$V/disco.qcow2 -nic user,model=virtio-net-pci -device virtio-rng-pci \
  -audiodev none,id=a -device intel-hda -device hda-output,audiodev=a \
  -display none -serial file:$V/seriale.log -qmp unix:$V/qmp,server,nowait "$@"
