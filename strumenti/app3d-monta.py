"""Rifinisce i disegni di app3d.py: ombra leggera che svanisce, ritaglio uguale per tutti, 256 px. Li mette in usr/lib/orbita/app/ui/3d/."""
import os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app/ui/3d"); os.makedirs(D, exist_ok=True)
L = 256; GRANDI = {"razzo-dritto.png", "gioco.png", "meta.png", "pedana.png", "u-scrivi.png", "u-fogli.png", "u-presenta.png"}      # quelli della scena degli aggiornamenti si vedono grandi
for n in sorted(os.listdir(sys.argv[1])):
    if not n.endswith(".png"): continue
    m = Image.open(os.path.join(sys.argv[1], n)).convert("RGBA"); r, g, b, a = m.split(); w, h = m.size
    lum = Image.merge("RGB", (r, g, b)).convert("L")
    omb = ImageChops.multiply(lum.point(lambda v: 255 if v < 5 else 0), a.point(lambda v: 255)); pieno = Image.composite(Image.new("L", m.size, 0), a, omb)
    if n == "gioco.png":      # le fessure nere attorno ai tasti sono sue, non ombra: è ombra solo quello che si raggiunge da fuori
        fuori = pieno.point(lambda v: 255 if v > 0 else 0); ImageDraw.floodfill(fuori, (0, 0), 128); buchi = fuori.point(lambda v: 255 if v == 0 else 0); pieno = Image.composite(a, pieno, buchi); omb = Image.composite(Image.new("L", m.size, 0), omb, buchi)
    x0, y0, x1, y1 = pieno.point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.MedianFilter(5)).getbbox()
    # l'ombra sta vicino all'oggetto: più ci si allontana più sparisce
    vic = pieno.resize((w // 8, h // 8), Image.BOX).filter(ImageFilter.GaussianBlur(5)).resize((w, h), Image.BICUBIC).point(lambda v: min(255, int(v * 1.5)))
    o = ImageChops.multiply(ImageChops.multiply(a, omb), vic).filter(ImageFilter.GaussianBlur(w / 170)).point(lambda v: int(v * .5))
    if n == "gioco.png":      # si vede anche molto grande: l'ombra deve finire prima del ritaglio
        lt = max(x1 - x0, y1 - y0) * 1.1; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; o = ImageChops.multiply(o, (lambda z: (ImageDraw.Draw(z).rectangle((mx - lt * .41, my - lt * .41, mx + lt * .41, my + lt * .41), fill=255), z)[1])(Image.new("L", m.size, 0)).filter(ImageFilter.GaussianBlur(lt * .035)))
    f = Image.merge("RGBA", (Image.new("L", m.size, 12), Image.new("L", m.size, 28), Image.new("L", m.size, 80), o)); c = Image.merge("RGBA", (*(k.point(lambda v: min(255, int(v * 1.05))) for k in (r, g, b)), pieno)); f.alpha_composite(c)
    if n.startswith(("cartella", "f-")): lato = w * .94; cx, cy = w * .5, h * .5       # stessa misura fra loro
    elif n.startswith("b-"): lato = w * .8; cx, cy = w * .5, h * .5                       # gli stati della stessa icona non devono saltare
    else: lato = max(x1 - x0, y1 - y0) * 1.1; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    q = (int(cx - lato / 2), int(cy - lato / 2)); q = (*q, int(q[0] + lato), int(q[1] + lato))
    f.crop(q).convert("RGBa").resize((96, 96) if n.startswith("b-") else (L * 2, L * 2) if n in GRANDI else (L, L), Image.LANCZOS).convert("RGBA").save(os.path.join(D, n), optimize=True)
print(len(os.listdir(D)), "disegni,", sum(os.path.getsize(os.path.join(D, x)) for x in os.listdir(D)) // 1024, "KB")
