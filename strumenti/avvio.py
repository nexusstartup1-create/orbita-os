#!/usr/bin/env python3
"""Disegna le immagini dell'avvio dalla chiavetta (GRUB, isolinux) e dell'installatore.
Uso: python3 strumenti/avvio.py   (serve PySide6 e Pillow; dalla cartella del progetto)"""
import io, os, random
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PIL import Image, ImageDraw, ImageFont
from PySide6.QtCore import QBuffer, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QRadialGradient
from PySide6.QtSvg import QSvgRenderer

R = "config/includes.chroot"; MARCHIO = R + "/etc/calamares/branding/orbita/"; app = QGuiApplication([])

def logo(p, x, y, s): QSvgRenderer(R + "/usr/share/orbita/logo/orbita-logo-chiaro.svg").render(p, QRectF(x, y, s, s))

def cielo(w, h, alto=.10):
    i = QImage(w, h, QImage.Format_RGB32); p = QPainter(i); p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    g = QLinearGradient(0, 0, 0, h)
    for q, c in ((0, "#02030A"), (.6, "#081237"), (1, "#123A9E")): g.setColorAt(q, QColor(c))
    p.fillRect(i.rect(), g); p.setPen(Qt.NoPen); random.seed(7)
    for _ in range(150):
        p.setBrush(QColor(220, 232, 255, random.randint(40, 190))); r = random.random() * h / 900 + .4
        p.drawEllipse(QPointF(random.random() * w, random.random() * h * .75), r, r)
    raggio = max(w, h) * .95; cy = h * .9 + raggio; rg = QRadialGradient(w / 2, cy, raggio)
    rg.setColorAt(.94, QColor("#1E5BE8")); rg.setColorAt(1, QColor("#3D86FF")); p.setBrush(rg); p.drawEllipse(QPointF(w / 2, cy), raggio, raggio)
    s = h * .19; logo(p, w / 2 - s / 2, h * alto, s); p.end()
    b = QBuffer(); b.open(QBuffer.WriteOnly); i.save(b, "PNG"); im = Image.open(io.BytesIO(b.data().data())).convert("RGB")
    f = ImageFont.truetype(R + "/usr/share/fonts/truetype/orbita-bundled/orbita/SpaceGrotesk.ttf", round(h * .08)); f.set_variation_by_axes([700])
    ImageDraw.Draw(im).text((w / 2, h * (alto + .255)), "Orbita", "#F4F8FF", font=f, anchor="mm"); return im

def salva(im, f): im.save(f, optimize=True)

salva(cielo(1920, 1080), "config/bootloaders/grub-pc/splash.png")
salva(cielo(640, 480), "config/bootloaders/isolinux/splash.png")
salva(cielo(720, 405, alto=.2), MARCHIO + "benvenuto.png")
l = QImage(256, 256, QImage.Format_ARGB32); l.fill(0); p = QPainter(l); p.setRenderHint(QPainter.Antialiasing); logo(p, 8, 8, 240); p.end(); l.save(MARCHIO + "logo.png")
for n, src, taglio in ((1, "desktop", (0, 45, 1440, 855)), (2, "quick", None), (3, "modes", None)):
    a = Image.open(f"docs/img/{src}.webp").convert("RGB")
    if not taglio: h = int(a.width * 9 / 16); y = max(0, (a.height - h) // 2); taglio = (0, y, a.width, min(a.height, y + h))
    a.crop(taglio).resize((720, 405), Image.LANCZOS).save(f"{MARCHIO}{n}.jpg", quality=88)
