# Packages and archive

Orbita is Debian with its own packages on top, and its own signed archive for the parts that must match them.

## The packages

| Package | What it holds |
|---|---|
| `orbita-base` | System settings, the update engine, the archive key |
| `orbita-tema` | Icons, cursor, wallpapers, sounds, boot logo |
| `orbita-app` | Files, Notes, Settings and the others, plus the terminal commands |
| `orbita-cometa` | The browser |
| `orbita-shell` | The desktop, and the Hyprland plugin for window bars and the glass voice drop |
| `orbita-desktop` | No files: it brings the others together at the same version |

`pacchetti/fai.sh` makes them from `config/includes.chroot/`. Every file must belong to a package. If you add one that no rule covers, the script stops and tells you.

Which package owns a file, and has anything been changed?

```bash
dpkg -S /usr/local/bin/pianeta
```

```bash
dpkg -V orbita-app
```

## The base

`pacchetti/base.lista` holds the exact version and checksum of Hyprland, Quickshell and their libraries. They are Debian's own builds, taken from backports. `/etc/apt/preferences.d/orbita.pref` keeps them from changing until Orbita has been tested with a newer one, because the plugin only works with the Hyprland it was compiled for.

Everything else, kernel and security fixes included, still comes straight from Debian.

To move to newer versions:

1. `pacchetti/base.py cerca` shows what Debian has now.
2. `pacchetti/base.py nuova` rewrites the list.
3. If Hyprland changed, run `strumenti/barre/compila.sh` to rebuild the plugin.
4. Build an image and try it. Only then publish.

While the list stays still, so do its security fixes. A weekly check on GitHub (`.github/workflows/base.yml`) opens an issue when Debian has something newer.

## The archive

`pacchetti/archivio.sh` puts the packages and the base in one place, with an index signed by Orbita's key. `aggiornamento/pubblica.sh` uploads it to the `archivio` release on GitHub, which always has the same address.

The *Updates* window installs new versions of Orbita, because it sets the current one aside first. A plain `apt upgrade` leaves the `orbita-*` packages alone.

The private keys live outside the repository, in `~/.config/orbita-firma/`. Whoever loses them can no longer update the computers that already run Orbita, so keep a copy somewhere safe.
