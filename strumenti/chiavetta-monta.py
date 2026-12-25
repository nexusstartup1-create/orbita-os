"""Raddrizza i disegni di chiavetta3d.py e li mette in img/dischi/. Stessa tela per tutti (480×300): così restano allineati."""
import math, os, sys
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/etc/skel/.config/quickshell/orbita/img/dischi"); os.makedirs(D, exist_ok=True)
SH = math.tan(math.radians(24)) * math.sin(math.radians(11))
for n in ("chiavetta", "disco", "scheda", "presa"):
    m = Image.open(os.path.join(sys.argv[1], "usb-%s.png" % n)).convert("RGBa"); c = Image.new("RGBa", (m.width, m.height + 120)); c.paste(m, (0, 60))
    c = c.transform(c.size, Image.AFFINE, (1, 0, 0, SH, 1, -SH * m.width / 2), Image.BICUBIC); k = 480 / c.width; h = round(c.height * k)
    c = c.resize((480, h), Image.LANCZOS).convert("RGBA"); c = c.crop((0, (h - 300) // 2, 480, (h - 300) // 2 + 300)); c.save(os.path.join(D, n + ".png"), optimize=True); print(n, c.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
