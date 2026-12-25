"""Ritaglia le pose di razzo-giro.py tutte uguali: razzo-dritto.png, razzo-caldo.png e il foglio razzo-giro.png (8 × 6)."""
import glob, os, sys
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app/ui/3d"); U = sys.argv[1]
x0, y0, x1, y1 = Image.open(f"{U}/freddo.png").getchannel("A").point(lambda v: 255 if v > 120 else 0).getbbox()
lato = max(x1 - x0, y1 - y0) * 1.1 / 1024; cx, cy = (x0 + x1) / 2048, (y0 + y1) / 2048
def pezzo(n, l):
    m = Image.open(f"{U}/{n}.png").convert("RGBA").convert("RGBa"); w = m.width
    return m.resize((l, l), Image.LANCZOS, box=((cx - lato / 2) * w, (cy - lato / 2) * w, (cx + lato / 2) * w, (cy + lato / 2) * w)).convert("RGBA")
pezzo("freddo", 512).save(f"{D}/razzo-dritto.png", optimize=True); pezzo("caldo", 512).save(f"{D}/razzo-caldo.png", optimize=True)
L = 384; f = Image.new("RGBA", (L * 8, L * 6))
for i in range(48): f.paste(pezzo("g%02d" % i, L), (i % 8 * L, i // 8 * L))
f.save(f"{D}/razzo-giro.png", optimize=True)
for n in ("razzo-dritto", "razzo-caldo", "razzo-giro"): print(n, os.path.getsize(f"{D}/{n}.png") // 1024, "KB")
