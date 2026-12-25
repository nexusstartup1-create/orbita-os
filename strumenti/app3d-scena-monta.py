"""Rimpicciolisce i disegni di app3d-scena.py e li mette in usr/lib/orbita/app/ui/3d/:  python3 strumenti/app3d-scena-monta.py CARTELLA"""
import os, sys
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app/ui/3d")
for n, w in (("base", 1800), ("braccio", 1800), ("arrivo", 1800), ("gigante", 512), ("satellite", 384), ("asteroide", 256)):
    f = os.path.join(sys.argv[1], n + ".png")
    if not os.path.exists(f): continue
    a = Image.open(f).convert("RGBA")
    if w < 1800: x0, y0, x1, y1 = a.getbbox(); l = max(x1 - x0, y1 - y0) + 8; cx, cy = (x0 + x1) // 2, (y0 + y1) // 2; a = a.crop((cx - l // 2, cy - l // 2, cx + l // 2, cy + l // 2))
    a = a.convert("RGBa").resize((w, a.height * w // a.width), Image.LANCZOS).convert("RGBA").quantize(256, Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG) if w < 1800 else a
    a.save(os.path.join(D, n + ".png"), optimize=True); print(n, a.size, os.path.getsize(os.path.join(D, n + ".png")) // 1024, "KB")
