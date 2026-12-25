"""Raddrizza i disegni di oggetti3d.py (la camera inclinata li schiaccia), sfuma il bordo dell'ombra e li mette in quickshell/orbita/img/oggetti/."""
import math, os, sys
from PIL import Image, ImageChops
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/etc/skel/.config/quickshell/orbita/img/oggetti"); os.makedirs(D, exist_ok=True)
for n in sorted(os.listdir(sys.argv[1])):
    if not n.endswith(".png"): continue
    m = Image.open(os.path.join(sys.argv[1], n)).convert("RGBA"); w = m.width // 3 * 2; h = round(m.height / math.cos(math.radians(20)) / 3) * 2
    r, g, b, a = m.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA").split()
    # l'ombra (nera e trasparente) più leggera del disegno: sul tema chiaro si nota molto
    lum = Image.merge("RGB", (r, g, b)).convert("L"); omb = ImageChops.multiply(lum.point(lambda v: 255 if v < 14 else 0), a.point(lambda v: 255 if v < 225 else 0))
    a = Image.composite(a.point(lambda v: round(v * .62)), a, omb)
    # l'ombra svanisce piano verso il margine (48 px), il disegno solo sull'ultimo filo
    f = Image.new("L", (w, h)); ombra = Image.new("L", (w, h)); px = f.load(); po = ombra.load()
    for y in range(h):
        for x in range(w):
            q = min(x, w - 1 - x) / 48; k = min(y, h - 1 - y) / 48
            t = max(0, 1 - math.hypot(max(0, 1 - q), max(0, 1 - k))); po[x, y] = int(255 * t * t * (3 - 2 * t)); px[x, y] = min(255, int(min(q, k) * 48 * 255 / 6))
    f = Image.composite(ombra, f, omb)
    Image.merge("RGBA", (r, g, b, ImageChops.multiply(a.point(lambda v: max(0, round((v - 12) * 255 / 243))), f))).save(os.path.join(D, n), optimize=True)
print(sum(os.path.getsize(os.path.join(D, n)) for n in os.listdir(D)) // 1024, "KB")
