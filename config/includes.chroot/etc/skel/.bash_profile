# Orbita OS: carica il profilo standard e, sul primo terminale, avvia la sessione grafica.
[ -f "$HOME/.profile" ] && . "$HOME/.profile"
# la lingua scelta in Orbita, anche per i programmi degli altri (la scrive orbita-lingua)
[ -r "$HOME/.config/orbita/lingua-sistema" ] && . "$HOME/.config/orbita/lingua-sistema"

if [ -z "${WAYLAND_DISPLAY:-}" ] && [ "$(tty)" = "/dev/tty1" ]; then
  # i messaggi vanno in un file: sullo schermo resta il logo finché non arriva Orbita
  mkdir -p "$HOME/.cache"
  if command -v start-hyprland >/dev/null 2>&1; then
    exec start-hyprland >"$HOME/.cache/hyprland-avvio.log" 2>&1
  else
    exec Hyprland >"$HOME/.cache/hyprland-avvio.log" 2>&1
  fi
fi
