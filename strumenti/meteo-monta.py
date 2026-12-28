"""Mette le icone del meteo in usr/lib/orbita/app/ui/3d/meteo: quelle intere (ferme) e i pezzi (per muoverle).
  python3 strumenti/meteo-monta.py CARTELLA_INTERE CARTELLA_PEZZI      (PySide6)"""
import os, sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app/ui/3d/meteo"); os.makedirs(D, exist_ok=True)
for c in sys.argv[1:3]:
    for f in sorted(os.listdir(c)):
        if f.endswith(".png"): QImage(os.path.join(c, f)).convertToFormat(QImage.Format_ARGB32_Premultiplied).scaled(288, 288, mode=Qt.SmoothTransformation).save(os.path.join(D, f))
print(len(os.listdir(D)), "disegni,", sum(os.path.getsize(os.path.join(D, x)) for x in os.listdir(D)) // 1024, "KB")
