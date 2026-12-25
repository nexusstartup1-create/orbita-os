#!/bin/bash
# Ricompila il plugin delle barre delle finestre.  Uso: strumenti/barre/compila.sh CARTELLA_SORGENTI
# La cartella contiene hyprland-plugins (v0.55.0 con orbita.patch), hyprutils 0.13.1, aquamarine 0.11.0, hyprgraphics 0.5.1.
S=$1; mkdir -p "$S/out"
una() { docker run --rm --platform linux/$1 -v "$S":/hp:ro -v "$S/out":/out debian:trixie bash -c "
echo 'deb http://deb.debian.org/debian trixie-backports main' > /etc/apt/sources.list.d/bp.list
apt-get update -qq >/dev/null 2>&1
apt-get install -y -qq -t trixie-backports hyprland-dev g++ pkg-config libpango1.0-dev libcairo2-dev >/dev/null 2>&1 || { echo installazione fallita; exit 1; }
cd /hp/hyprland-plugins/hyprbars
g++ -O2 -s -shared -fPIC -std=c++2b -Wno-c++11-narrowing --no-gnu-unique -I/hp/hyprutils/include -I/hp/aquamarine/include -I/hp/hyprgraphics/include \$(pkg-config --cflags pixman-1 libdrm hyprland libinput libudev wayland-server xkbcommon pangocairo) main.cpp barDeco.cpp BarPassElement.cpp vetro.cpp -o /out/hyprbars-$1.so && echo $1 pronto"; }
una arm64 & una amd64 & wait
