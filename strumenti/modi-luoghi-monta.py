"""Ritaglia i plastici di modi-luoghi.py: palco (416×260), quadrato per l'annuncio (250×250) e cartolina del pannello (78×108), con gli angoli tondi."""
import os, sys
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/etc/skel/.config/quickshell/orbita/img/modi")
def tondi(m, r):
    a = Image.new("L", (m.width * 4, m.height * 4)); ImageDraw.Draw(a).rounded_rectangle((0, 0, a.width - 1, a.height - 1), r * 4, 255); m.putalpha(a.resize(m.size, Image.LANCZOS)); return m
for n, cx in (("silenzio", 322), ("lavoro", 322), ("gioco", 262), ("cinema", 322), ("riposo", 196)):
    p = os.path.join(sys.argv[1], n + ".png")
    if not os.path.exists(p): continue
    m = Image.open(p).convert("RGB"); k = m.width / 416
    def taglia(l, w, h, r, nome):
        c = min(cx if n != "riposo" or l < 200 else 158, 416 - l / 2);      # Riposo: la luna è già sul camper
        q = m.crop((round((c - l / 2) * k), 0, round((c + l / 2) * k), m.height)).resize((w, h), Image.LANCZOS); tondi(q, r).save(os.path.join(D, nome), optimize=True)
    tondi(m.resize((832, 520), Image.LANCZOS), 44).save(os.path.join(D, "luogo-%s.png" % n), optimize=True)
    taglia(260, 500, 500, 92, "quadro-%s.png" % n); taglia(260 * 78 / 108, 156, 216, 36, "carta-%s.png" % n)
for n in ("piano", "busta"):
    p = os.path.join(sys.argv[1], n + ".png")
    if os.path.exists(p): m = Image.open(p); m.convert("RGBa").resize((m.width * 2 // 3, m.height * 2 // 3), Image.LANCZOS).convert("RGBA").save(os.path.join(D, n + ".png"), optimize=True)
