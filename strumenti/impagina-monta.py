"""Mette al loro posto i disegni di impagina3d.py: l'icona dell'app, l'oggetto delle schermate e le foto dei modelli.   python3 strumenti/impagina-monta.py CARTELLA   (serve Pillow)"""
import base64, io, os, sys
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr"); D = sys.argv[1]
def rifila(im, m=.02):
    b = im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox(); im = im.crop(b); w, h = im.size; k = int(max(w, h) * m); o = Image.new("RGBA", (w + 2 * k, h + 2 * k)); o.paste(im, (k, k)); return o
def quadro(im, l):
    w, h = im.size; q = max(w, h); o = Image.new("RGBA", (q, q)); o.paste(im, ((q - w) // 2, (q - h) // 2)); return o.convert("RGBa").resize((l, l), Image.LANCZOS).convert("RGBA")
for n in ("icona", "natura", "popcorn", "gelato", "casa", "scala"):
    f = os.path.join(D, n + ".png")
    if not os.path.exists(f): continue
    im = Image.open(f)
    if n == "icona":
        im = rifila(im.convert("RGBA"), .015); im.putalpha(im.getchannel("A")); quadro(im, 512).save(os.path.join(R, "lib/orbita/app/ui/3d/impagina.png"), optimize=True); b = io.BytesIO(); quadro(im, 256).save(b, "PNG", optimize=True)
        open(os.path.join(R, "share/icons/hicolor/scalable/apps/orbita-impagina.svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="256" height="256" viewBox="0 0 256 256"><image width="256" height="256" xlink:href="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '"/></svg>\n')
    elif n in ("casa", "scala"): im.convert("RGB").save(os.path.join(R, "lib/orbita/app/impagina/foto", n + ".jpg"), quality=88, optimize=True, dpi=(180, 180))
    else: im = rifila(im.convert("RGBA")); im.thumbnail((1300, 1300), Image.LANCZOS); im.save(os.path.join(R, "lib/orbita/app/impagina/foto", n + ".png"), optimize=True)
