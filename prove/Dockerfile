# Desktop di prova di Orbita: sway senza schermo, Quickshell, mouse e tastiera virtuali
FROM debian:trixie
RUN apt-get update && apt-get install -y ca-certificates && sed -i 's|http://|https://|g' /etc/apt/sources.list.d/debian.sources \
 && echo "deb https://deb.debian.org/debian trixie-backports main" > /etc/apt/sources.list.d/bp.list && apt-get update \
 && apt-get install -y --no-install-recommends sway grim dbus fonts-inter fonts-jetbrains-mono fonts-noto-color-emoji papirus-icon-theme qt6-wayland locales kitty libnotify-bin \
 && apt-get install -y -t trixie-backports quickshell qml6-module-qtquick-shapes qml6-module-qtquick-effects qml6-module-qtquick-controls qml6-module-qtquick-layouts \
      qml6-module-qtquick-window qml6-module-qtqml-workerscript qml6-module-qtwebsockets qml6-module-qt-labs-folderlistmodel xdg-user-dirs \
 && sed -i 's/# it_IT.UTF-8/it_IT.UTF-8/' /etc/locale.gen && locale-gen && rm -rf /var/lib/apt/lists/*
ENV LANG=it_IT.UTF-8
RUN apt-get update -q && apt-get install -y -q --no-install-recommends gcc libc6-dev libwayland-dev libwayland-bin wtype jq python3 rsync libnotify-bin libglib2.0-bin wl-clipboard xcursor-themes adwaita-icon-theme fakeroot
COPY puntatore.c vp.xml /tmp/
RUN cd /tmp && wayland-scanner client-header vp.xml vp.h && wayland-scanner private-code vp.xml vp.c && gcc -o /usr/local/bin/puntatore puntatore.c vp.c -I. -lwayland-client
RUN apt-get update -q && apt-get install -y -q --no-install-recommends python3-dbus python3-gi && rm -rf /var/lib/apt/lists/*
# caratteri di tutte le scritture del mondo, per provare le lingue
RUN apt-get update -q && apt-get install -y -q --no-install-recommends fonts-noto-core fonts-noto-cjk && rm -rf /var/lib/apt/lists/*
