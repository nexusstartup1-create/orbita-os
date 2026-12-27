#!/bin/bash
# Lancia un comando nel contenitore dei pacchetti, con il progetto in /orbita.
#   pacchetti/contenitore.sh [opzioni di docker run] -- comando…
set -euo pipefail
QUI="$(cd "$(dirname "$0")" && pwd)"; A=()
while [ "${1:-}" != -- ]; do A+=("$1"); shift; done; shift
docker image inspect orbita-pacchetti >/dev/null 2>&1 || docker build -q -t orbita-pacchetti - < "$QUI/Dockerfile" >/dev/null
exec docker run --rm -v "$QUI/..":/orbita:ro ${A[@]+"${A[@]}"} orbita-pacchetti "$@"
