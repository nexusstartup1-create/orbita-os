#!/usr/bin/env python3
"""Logo di Orbita (SVG, icona e pezzi per l'accensione): cometa-venv/bin/python -I strumenti/logo.py
Una O aperta (l'orbita), il pianeta al centro, la luna nell'apertura a 45 gradi. Griglia di 200."""
import math, os, random
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtGui import QImage, QPainter, QGuiApplication, QFontDatabase, QFont, QColor
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import QByteArray, QRectF, Qt
app = QGuiApplication([])
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot")
DEFS = '<defs><linearGradient id="p" x1=".25" y1="0" x2=".75" y2="1"><stop offset="0" stop-color="#7CC8FF"/><stop offset=".5" stop-color="#3D92FF"/><stop offset="1" stop-color="#1F6FF0"/></linearGradient><linearGradient id="n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2468E8"/><stop offset="1" stop-color="#0D2F8F"/></linearGradient></defs>'
pt = lambda a, r=70: (100 + r * math.cos(math.radians(a)), 100 + r * math.sin(math.radians(a)))
(x0, y0), (x1, y1), (mx, my) = pt(-15), pt(285), pt(-45)
ring = lambda ink: f'<path d="M{x0:.2f} {y0:.2f}A70 70 0 1 1 {x1:.2f} {y1:.2f}" fill="none" stroke="{ink}" stroke-width="19" stroke-linecap="round"/>'
planet = lambda f="url(#p)": f'<circle cx="100" cy="100" r="35" fill="{f}"/>'
moon = lambda f="#FF9A2E": f'<circle cx="{mx:.2f}" cy="{my:.2f}" r="16" fill="{f}"/>'
svg = lambda w, h, b, vb=None: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb or f"0 0 {w} {h}"}">{DEFS}{b}</svg>'
def write(path, s): os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w").write(s)
def png(path, w, h, s):
    im = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied); im.fill(0); p = QPainter(im); p.setRenderHint(QPainter.RenderHint.Antialiasing); QSvgRenderer(QByteArray(s.encode())).render(p, QRectF(0, 0, w, h)); p.end(); im.save(path)
# ── file ──
B = R + "/usr/share/orbita/logo"
write(B + "/orbita-logo.svg", svg(200, 200, ring("#0E1F4D") + planet() + moon()))
write(B + "/orbita-logo-chiaro.svg", svg(200, 200, ring("#FFFFFF") + planet() + moon()))
write(B + "/orbita-logo-piatto.svg", svg(200, 200, ring("#000") + planet("#000") + moon("#000")))
tile = '<rect x="8" y="8" width="184" height="184" rx="42" fill="url(#n)"/><g transform="translate(100 100) scale(.76) translate(-100 -100)">' + ring("#FFFFFF") + planet("#8CCBFF") + moon() + "</g>"
write(R + "/usr/share/icons/hicolor/scalable/apps/orbita-logo.svg", svg(200, 200, tile))
# ── accensione: gli stessi pezzi, 340 px di lato (1,7 volte la griglia) ──
T = R + "/usr/share/plymouth/themes/orbita/"
g = lambda b: svg(200, 200, b)
png(T + "orbita.png", 400, 400, g(ring("#FFFFFF"))); png(T + "pianeta.png", 160, 160, svg(80, 80, planet(), "60 60 80 80"))
png(T + "luna.png", 72, 72, svg(72, 72, moon(), f"{mx - 18} {my - 18} 36 36"))
png(T + "campo.png", 480, 84, svg(480, 84, '<rect x="2" y="2" width="476" height="80" rx="40" fill="#fff" fill-opacity=".1" stroke="#fff" stroke-opacity=".35" stroke-width="2"/>'))
png(T + "punto.png", 20, 20, svg(20, 20, '<circle cx="10" cy="10" r="7" fill="#fff"/>'))
random.seed(4); png(T + "stelle.png", 1920, 1080, svg(1920, 1080, "".join(f'<circle cx="{random.randrange(1920)}" cy="{random.randrange(1080)}" r="{random.choice((.8, .8, 1.1, 1.6))}" fill="#fff" fill-opacity="{random.uniform(.2, .75):.2f}"/>' for _ in range(130))))
# il nome, col carattere di Orbita
F = R + "/usr/share/fonts/truetype/orbita-bundled"
fam = [QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(os.path.join(d, f))) for d, _, fs in os.walk(F) for f in fs if "SpaceGrotesk" in f.replace(" ", "")]
assert fam, "manca Space Grotesk"
f = QFont("Space Grotesk"); f.setPixelSize(64); f.setWeight(QFont.Weight.DemiBold); f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1)
im = QImage(400, 100, QImage.Format.Format_ARGB32_Premultiplied); im.fill(0); p = QPainter(im); p.setRenderHint(QPainter.RenderHint.TextAntialiasing); p.setFont(f); p.setPen(QColor("white")); p.drawText(QRectF(0, 0, 400, 100), Qt.AlignmentFlag.AlignCenter, "Orbita"); p.end(); im.save(T + "nome.png")
