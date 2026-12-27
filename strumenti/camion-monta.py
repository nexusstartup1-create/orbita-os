"""Prende i fotogrammi di camion3d.py, raddrizza la strada, li ritaglia e li mette in /usr/share/orbita/camion/ con le misure in Camion.js.
  python3 strumenti/camion-monta.py CARTELLA_FOTOGRAMMI      (serve Pillow)"""
import glob, json, os, sys
from PIL import Image

src = sys.argv[1]
Q = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/etc/skel/.config/quickshell/orbita")
out = os.path.join(Q, "../../../../../usr/share/orbita/camion"); os.makedirs(out, exist_ok=True)
m = json.load(open(os.path.join(src, "misure.json"))); sh, k = m["shear"], m["k"]


def straight(im, x0):
    a = im.convert("RGBa").transform(im.size, Image.Transform.AFFINE, (1, 0, 0, sh, 1, -sh * x0), Image.Resampling.BICUBIC)   # alfa premoltiplicato: niente bordi neri
    return a.convert("RGBA")


ref = m["road"][0]
fs = sorted(f for f in glob.glob(os.path.join(src, "[vrpe][0-9]*.png")))
ims = {os.path.basename(f): straight(Image.open(f), ref * k) for f in fs}
b = [min(i.getbbox()[0] for i in ims.values()), min(i.getbbox()[1] for i in ims.values()), max(i.getbbox()[2] for i in ims.values()), max(i.getbbox()[3] for i in ims.values())]
b = [b[0] // 8 * 8, b[1] // 8 * 8, -(-b[2] // 8) * 8, -(-b[3] // 8) * 8]
for f in glob.glob(os.path.join(out, "*.png")): os.remove(f)
def leggero(i):                                                    # 6 bit per colore e niente colore dove è trasparente: pesa quasi la metà e a occhio è uguale
    r, g, u, a = i.convert("RGBa").convert("RGBA").split(); f = lambda v: min(255, (v + 2) & ~3)
    return Image.merge("RGBA", [c.point(f) for c in (r, g, u)] + [a]).convert("RGBa").convert("RGBA")
for n, i in ims.items(): leggero(i.crop(b)).save(os.path.join(out, n), optimize=True)
fix = lambda p: [round(p[0] - b[0] / k, 1), round(p[1] - sh * (p[0] - ref) - b[1] / k, 1)]
d = {"w": (b[2] - b[0]) / k, "h": (b[3] - b[1]) / k, "bin": fix(m["bin"]), "road": fix(m["road"])[1], "nero": fix(m["nero"]), "sinistra": fix(m["sinistra"])[0], "destra": fix(m["destra"])[0], "passo": round(m["wheel"] * 1.25664, 2), **{x: m[x] for x in ("fps", "np", "ne", "nr", "scosse", "caduti", "botto")}, "cassone": fix(m["cassone"]), "lampi": [fix(p) for p in m["lampi"]], "fari": [fix(p) for p in m["fari"]]}
open(os.path.join(Q, "Camion.js"), "w").write("// misure dei fotogrammi in /usr/share/orbita/camion (le scrive strumenti/camion-monta.py)\n.pragma library\nvar M = " + json.dumps(d) + ";\n")
for n in ("pieno", "poco", "vuoto", "aperto"):
    if not os.path.exists(os.path.join(src, f"cestino-{n}.png")): continue      # non rifatti: restano quelli di prima
    im = Image.open(os.path.join(src, f"cestino-{n}.png")); im = straight(im, im.width / 2); im.save(os.path.join(Q, f"img/cestino-{n}.png"), optimize=True)
print(d, sum(os.path.getsize(f) for f in glob.glob(out + "/*.png")) / 1e6, "MB")
