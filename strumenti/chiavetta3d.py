"""Chiavetta, disco esterno, scheda e presa per il pannello dei dischi (Drives.qml), nello stile del camion e delle modalità.
  blender -b -P strumenti/chiavetta3d.py -- USCITA [nome]    poi   python3 strumenti/chiavetta-monta.py USCITA
Tutti hanno la stessa inquadratura e lo spinotto alla stessa altezza: nel pannello scorrono in orizzontale ed entrano dietro la presa."""
import os
_p = os.path.dirname(os.path.abspath(__file__)); _m = open(os.path.join(_p, "modi3d.py")).read()
exec(_m[:_m.index("def silenzio():")].replace("__file__", "%r" % os.path.join(_p, "modi3d.py")))
CHI = WHAT if WHAT != "prova" else ""
WHITE = mat("bianco pulito", "F7F8FB", .28, coat=.8, bump=.02)
METAL = mat("spinotto", "C9D2DE", .3, metal=.55, coat=.6)
LED = mat("spia", "7FD0FF", .2, emit=1.4, coat=.8)


def spina(x0, x1, z0=20, z1=40, t=4.6):
    box(x0, x1, -t, t, z0, z1, METAL, bev=1.1)
    for z in (z0 + 5.4, z1 - 5.4): box(x1 - 13, x1 - 7.6, -t - .25, -t + 1, z - 2.3, z + 2.3, DARK, bev=.3)


def chiavetta():
    spina(26, 52)
    box(-46, 28, -8.5, 8.5, 14, 46, BLU, bev=5); box(20, 29.5, -9.1, 9.1, 13.4, 46.6, NAVY, bev=3)
    box(-34, 14, -9.6, -7.5, 19, 41, WHITE, bev=2); planet(-10, -9.8, 30, 6.4)
    torus((-50, 0, 30), 8.4, 2.6, ORANGE)
    disc(24.6, -10.4, -8, 30, 2.6, LED, .6)
    for x in (-40, -37.4): box(x, x + 1.1, -9, -7.5, 22, 38, NAVY, bev=.3)


def disco():
    spina(34, 52, 22, 38); box(20, 36, -7, 7, 19, 41, DARK, bev=2.4)
    rod((8, 0, 30), (22, 0, 30), 2.6, DARK); rod((4, 0, 30), (12, 0, 30), 4, NAVY, bev=1)
    box(-62, 6, -11, 11, 0, 60, BLU, bev=6); box(-56, 0, -12.2, -9.5, 6, 54, WHITE, bev=3.5); planet(-28, -12.4, 33, 10)
    disc(-6, -13, -11, 12.4, 1.9, LED, .5); box(-50, -30, -12.7, -11, 11, 13.6, ORANGE, bev=.8)


def scheda():
    prism([(-34, 4), (44, 4), (44, 47), (35, 56), (-34, 56)], -3.6, 3.6, NAVY, bev=1.6)
    box(-28, 20, -4.6, -2.6, 10, 50, WHITE, bev=1.8); box(-28, 20, -5, -3, 38, 50, BLU, bev=1.6); planet(-4, -4.8, 23.6, 6)
    for i in range(7): z = 9 + 5.6 * i; box(29, 41, -4.1, -2.8, z, z + 3.4, YELLOW, bev=.4)
    box(-20, -8, -4.4, 0, 54, 57.6, ORANGE, bev=.6)


def presa():
    box(-30, 34, -26, 26, -8, 68, WHITE, bev=7); box(-31, 35, -27, 27, -9, 9, BLU, bev=5); box(-31, -22, -27, 27, 6, 60, NAVY, bev=2.4)
    for z in (30, 36, 42, 48): box(-8, 20, -26.8, -24, z, z + 2.6, NAVY, bev=.8)
    disc(20, -27.4, -25, 18.5, 2.8, LED, .7); box(-10, 9, -27, -25, 17, 20.4, ORANGE, bev=1.2)
    bolts([(-14, 60), (26, 60), (26, 15), (-14, 15)], -26.2, 1.6)


FORME = {"chiavetta": chiavetta, "disco": disco, "scheda": scheda, "presa": presa}
if not CHI:
    for n in FORME: subprocess.run([bpy.app.binary_path, "-b", "-P", os.path.abspath(__file__), "--", OUT, n], check=True)
    sys.exit()
FORME[CHI](); view((0, 0, 30), 150, 150, 480 / 150); shot("usb-" + CHI); print("FATTO", CHI, flush=True)
