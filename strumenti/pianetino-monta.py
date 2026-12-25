"""Mette i disegni di pianetino3d.py in img/mondo: bagliore delle luci di notte, centro vuoto (non si vede mai), misure giuste.
   python3 strumenti/pianetino-monta.py CARTELLA"""
import os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter
A = sys.argv[1]; Q = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/etc/skel/.config/quickshell/orbita/img/mondo"); os.makedirs(Q, exist_ok=True)
for n in ("giorno", "notte"):
    im = Image.open(f"{A}/{n}.png").convert("RGBA"); L = im.width
    if n == "notte":                       # le finestre e i lampioni fanno alone
        r, g, b, a = im.split(); m = ImageChops.multiply(ImageChops.subtract(r, b).point(lambda v: min(255, int(max(0, v - 12) * 3))), g.point(lambda v: 255 if v > 150 else 0))
        sole = Image.new("RGBA", im.size, (255, 190, 90, 0)); al = Image.new("L", im.size)
        for k, f in ((L // 110, 1.5), (L // 38, 1.3)): al = ImageChops.add(al, m.filter(ImageFilter.GaussianBlur(k)).point(lambda v, f=f: min(150, int(v * f))))
        sole.putalpha(al); im = Image.alpha_composite(im, sole)
    d = Image.new("L", im.size, 255); q = L * .75 * .5 * .42; ImageDraw.Draw(d).ellipse((L / 2 - q, L / 2 - q, L / 2 + q, L / 2 + q), fill=0); im.putalpha(ImageChops.multiply(im.getchannel("A"), d))
    im.save(f"{Q}/{n}.png", optimize=True)
for n in ("lunetta", "oblo"): im = Image.open(f"{A}/{n}.png").convert("RGBA"); im = im.crop(im.getbbox()); im.resize((240, 240), Image.LANCZOS).save(f"{Q}/{n}.png", optimize=True)
import math, random                         # l'aria attorno al pianeta: un alone sfumato, con un filo di grana contro le righe
for n, c, f in (("alone-notte", (70, 140, 255), 120), ("alone-giorno", (255, 255, 255), 190)):
    L = 640; im = Image.new("L", (L, L)); px = im.load(); random.seed(1)
    for y in range(L):
        for x in range(L):
            d = math.hypot(x - L / 2 + .5, y - L / 2 + .5) / (L / 2) * 1.4
            if d < 1.4: t = max(0, 1 - max(0, d - 1) / .4); px[x, y] = int(f * t ** 2.6 + random.random())
    o = Image.new("RGBA", (L, L), c + (0,)); o.putalpha(im); o.save(f"{Q}/{n}.png", optimize=True)
