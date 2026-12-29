"""Mette le foto una accanto all'altra.   python3 -B prove/affianca.py FOGLIO.png COLONNE LARGHEZZA foto…   (serve PIL)"""
import sys
from PIL import Image
f, n, l, *p = sys.argv[1:]; n, l = int(n), int(l); im = [Image.open(x).convert("RGB") for x in p]; im = [i.resize((l, round(i.height * l / i.width)), Image.LANCZOS) for i in im]
righe = [im[i:i + n] for i in range(0, len(im), n)]; alte = [max(i.height for i in r) for r in righe]; o = Image.new("RGB", (n * (l + 12) + 12, sum(alte) + 12 * (len(alte) + 1)), (120, 120, 128)); y = 12
for r, a in zip(righe, alte):
    for k, i in enumerate(r): o.paste(i, (12 + k * (l + 12), y))
    y += a + 12
o.save(f)
