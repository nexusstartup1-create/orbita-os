#!/bin/bash
# Dentro il sistema di Orbita: toglie quello che serve solo alla chiavetta, mette quello che serve ai Mac.
set -euo pipefail
export NEEDRESTART_SUSPEND=1 DEBIAN_FRONTEND=noninteractive LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
for i in 1 2 3 4; do apt-get update -q && break; sleep 3; done
apt-get purge -y -q live-boot live-boot-initramfs-tools live-config live-config-systemd calamares calamares-settings-debian >/dev/null || true
rm -rf /etc/calamares /etc/live
# strumenti di avvio e kernel; l'audio dei Mac ha bisogno del guardiano degli altoparlanti (speakersafetyd)
apt-get install -y -q --no-install-recommends asahi-platform-core asahi-platform-nvram tiny-dfr
apt-get install -y -q --no-install-recommends linux-base/trixie-backports linux-image-asahi
apt-get install -y -q --no-install-recommends -t trixie-backports pipewire pipewire-pulse pipewire-alsa wireplumber asahi-audio speakersafetyd alsa-ucm-conf alsa-ucm-conf-asahi
apt-get install -y -q --no-install-recommends -t trixie-backports libgl1-mesa-dri mesa-vulkan-drivers libegl-mesa0 libgbm1
# il kernel generico non parte su questi Mac
K=$(dpkg-query -W -f='${Package}\n' 'linux-image-*' | grep -v asahi || true); [ -z "$K" ] || apt-get purge -y -q $K >/dev/null
apt-get install -y -q grub-efi-arm64 >/dev/null
apt-get autoremove -y -q --purge >/dev/null
# l'utente: la password la sceglie chi accende il Mac, nella configurazione iniziale
G=""; for g in sudo audio video render input netdev plugdev bluetooth docker wireshark; do getent group $g >/dev/null && G="$G,$g"; done
id orbita >/dev/null 2>&1 || useradd -m -u 1000 -s /bin/zsh -c "" -G "${G#,}" orbita
passwd -l root >/dev/null; usermod -p '!' orbita
mkdir -p /etc/orbita; : > /etc/orbita/primo-avvio
echo 'orbita ALL=(root) NOPASSWD: /usr/local/sbin/orbita-primo-avvio ""' > /etc/sudoers.d/orbita-primo-avvio; chmod 440 /etc/sudoers.d/orbita-primo-avvio; visudo -cq
echo orbita > /etc/hostname
printf '127.0.0.1\tlocalhost\n127.0.1.1\torbita\n::1\tlocalhost ip6-localhost ip6-loopback\nff02::1\tip6-allnodes\nff02::2\tip6-allrouters\n' > /etc/hosts
printf 'LANG=en_US.UTF-8\n' > /etc/default/locale; cp /etc/default/locale /etc/locale.conf 2>/dev/null || true
[ ! -f /usr/share/orbita/os-release ] || cp --remove-destination /usr/share/orbita/os-release /etc/os-release
systemctl enable speakersafetyd >/dev/null 2>&1 || true
update-initramfs -c -k all 2>/dev/null || update-initramfs -u -k all
apt-get clean; rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/* /var/log/*.log /root/.cache
echo "kernel: $(ls /lib/modules)"
dpkg-query -W -f='${Package} ${Version}\n' m1n1 u-boot-asahi asahi-scripts asahi-fix27 linux-image-asahi libgl1-mesa-dri asahi-audio speakersafetyd pipewire hyprland
