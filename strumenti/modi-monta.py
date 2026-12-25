"""Raddrizza il terreno dei disegni di modi3d.py (come camion-monta.py), li appoggia tutti sulla stessa linea e li mette in img/modi/ (320×320, base a 304)."""
import math, os, sys
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/etc/skel/.config/quickshell/orbita/img/modi"); os.makedirs(D, exist_ok=True)
SH = math.tan(math.radians(24)) * math.sin(math.radians(11))
for n in ("silenzio", "lavoro", "riposo", "cinema", "gioco"):
    m = Image.open(os.path.join(sys.argv[1], "modo-%s.png" % n)).convert("RGBa"); c = Image.new("RGBa", (m.width, m.height + 80)); c.paste(m, (0, 40))
    c = c.transform(c.size, Image.AFFINE, (1, 0, 0, SH, 1, -SH * m.width / 2), Image.BICUBIC).convert("RGBA")
    c = c.crop(c.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()); k = min(312 / c.width, 296 / c.height); c = c.convert("RGBa").resize((round(c.width * k), round(c.height * k)), Image.LANCZOS).convert("RGBA")
    o = Image.new("RGBA", (320, 320)); o.paste(c, ((320 - c.width) // 2, 304 - c.height)); o.save(os.path.join(D, n + ".png"), optimize=True)
