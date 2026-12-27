#!/bin/sh
# Compila gli shader della shell (.frag → .qsb) con gli strumenti di Qt di Debian 13, in un contenitore.
cd "$(dirname "$0")" || exit 1
docker run --rm -v "$PWD:/w" -w /w debian:trixie sh -c 'apt-get update -qq && apt-get install -y -qq --no-install-recommends qt6-shader-baker >/dev/null 2>&1; b=$(find /usr/lib -name qsb -type f | head -1)
for f in *.frag; do "$b" --glsl "100 es,120,150" --hlsl 50 --msl 12 -o "$f.qsb" "$f" || exit 1; done'
mv ./*.qsb ../../config/includes.chroot/etc/skel/.config/quickshell/orbita/img/
