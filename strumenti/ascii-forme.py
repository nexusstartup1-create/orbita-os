"""Quanto inchiostro ha ogni carattere in ciascuno dei 6 riquadri (2×3) della sua cella: è la tabella FORME di usr/local/bin/pianeta.   python3 strumenti/ascii-forme.py FONT"""
import sys
from PIL import Image, ImageDraw, ImageFont
f = ImageFont.truetype(sys.argv[1], 60); W = round(f.getlength("M")); a, d = f.getmetrics(); H = a + d; out = {}
for c in " .,:'`\"-~_=+*^/\\|()<>%#@":
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).text((0, 0), c, 255, font=f); q = [m.crop((x * W // 2, y * H // 3, (x + 1) * W // 2, (y + 1) * H // 3)) for y in range(3) for x in range(2)]
    out[c] = [sum(z.getdata()) / 255 / (z.width * z.height) for z in q]
top = max(sum(v) / 6 for v in out.values()); print("FORME = {" + ", ".join(f"{c!r}: ({', '.join(str(min(9, round(9 * x / top / 1.15))) for x in v)})" for c, v in out.items()) + "}")
