#!/bin/sh
# I controller finti nascono nel kernel della macchina virtuale di Docker, non sul computer.  Uso: prove/prova-controller.sh
cd "$(dirname "$0")/.." || exit 1
I=orbita-controller; docker image inspect $I >/dev/null 2>&1 || printf 'FROM %s\nRUN apt-get update -q && apt-get install -y -q --no-install-recommends libsdl3-0\n' "${BASE:-orbita-ufficio-magro}" | docker build -q -t $I - || exit 1
docker run --rm --privileged -v /dev:/dev -v "$PWD:/w:ro" -e QT_QPA_PLATFORM=offscreen $I sh -c 'mkdir -p /run/host; echo docker > /run/host/container-manager; timeout 50 python3 -uB /w/prove/prova-giochi.py /tmp vero' || exit 1
exec docker run --rm --privileged -v /dev:/dev -v "$PWD:/w:ro" $I timeout 110 python3 -uB /w/prove/prova-controller.py
