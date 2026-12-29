"""Mette al suo posto il disegno di onda3d.py: l'icona dell'app e l'oggetto della schermata iniziale.   python3 strumenti/onda-monta.py CARTELLA   (serve Pillow)"""
import base64, io, os, sys
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr"); im = Image.open(os.path.join(sys.argv[1], "onda.png")).convert("RGBA")
b = im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox(); im = im.crop(b); q = round(max(im.size) * 1.04); o = Image.new("RGBA", (q, q)); o.paste(im, ((q - im.width) // 2, (q - im.height) // 2))
def lato(l): return o.convert("RGBa").resize((l, l), Image.LANCZOS).convert("RGBA")
lato(512).save(os.path.join(R, "lib/orbita/app/ui/3d/onda.png"), optimize=True); b = io.BytesIO(); lato(256).save(b, "PNG", optimize=True)
open(os.path.join(R, "share/icons/hicolor/scalable/apps/orbita-onda.svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="256" height="256" viewBox="0 0 256 256"><image width="256" height="256" xlink:href="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '"/></svg>\n')
