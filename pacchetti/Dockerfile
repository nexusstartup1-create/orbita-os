# Il necessario per fare i pacchetti di Orbita e firmarne l'archivio
FROM debian:trixie
RUN apt-get update -q && apt-get install -y -q --no-install-recommends gnupg gpgv apt-utils xz-utils && rm -rf /var/lib/apt/lists/*
