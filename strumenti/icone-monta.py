"""Mette i disegni di icone3d.py nel tema: python3 strumenti/icone-monta.py CARTELLA   (serve Pillow)
Restano file .svg con lo stesso nome di prima (l'immagine è dentro): così aggiornare e tornare indietro sostituisce sempre l'icona giusta."""
import base64, glob, io, os, sys
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/share/icons/hicolor/scalable/apps")
for f in glob.glob(sys.argv[1] + "/*.png"):
    n = os.path.basename(f)[:-4]; n = n if n == "cometa" else "orbita-" + n
    im = Image.open(f).convert("RGBa").resize((256, 256), Image.Resampling.LANCZOS).convert("RGBA"); b = io.BytesIO(); im.save(b, "PNG", optimize=True)
    open(os.path.join(D, n + ".svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="256" height="256" viewBox="0 0 256 256">'
        '<image width="256" height="256" xlink:href="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '"/></svg>\n')
